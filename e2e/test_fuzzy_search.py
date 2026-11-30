"""SC-007（FR-011）のあいまい検索を、フル辞書を載せた隔離fcitx5の**実機**で
検証するE2E（03-02-PLAN.md）。

合否の本体（本家kiyoka/sekkaのJaro-Winklerテストベクタ・かな→正準ヘボンの
テストベクタ）はPhase 2.1が`cargo test`へ移植して完全一致で固定済み（D-68）。
このファイルの役割はそこに乗らない実機側の1点――「代表的なタイプミスが
実機で意図した語に戻れること」の確認――だけであり、D-83が定めた6類型を
代表として拾う。

粒度はD-84のとおりベクタの性質で2段に分ける:
- 誤りが明らかな綴り（`Nihogno` / `Kanzi` / `Nihonngo` / `Konnitiha`）は
  Ctrl-J直後のプリエディット第1候補の**等値**判定で固める
- 正しい語になりうる綴り（`Henka` / `Shizengengos`）は第1候補を縛らない
  （第1候補を縛ると選び直しの打鍵数が増える方向の修正を呼び込むため、
  D-89止まる条件③）。`Shizengengos`は再Ctrl-Jで入る選び直しモードの
  候補列の**上位5件**に期待語が含まれることで固める。`Henka`も同じ判定を
  1文字も変えずに残してあるが、Phase 03.1でSymSpell第2層が追加された結果、
  `変換`が本家準拠のtier順序（D-96）のもとtier1ブロック内で候補数膨張
  （270件中rank262）に埋もれて赤に転じたため、`xfail(strict=True)`を付けて
  赤いまま残していた（D-82 / `Konnitiha`と同じ扱い）。判定を弱めなかったのは、
  このテストが守るのが「`変換`が存在すること」ではなく「選び直しで`変換`へ
  到達する**打鍵数**が実用的な範囲に収まること」だからである（D-84 /
  D-89止まる条件③）。M014でlibsekkaのtier1の中の並べ方を「末尾に1かな足した
  キーを先 → ヘボン式のローマ字どうしの編集距離」の順に変え、`変換`が上位5件に
  戻ったので、`xfail`の印と理由だけを外した（判定は1文字も変えていない）。
  候補が消えていないこと自体（D-89止まる条件①）は、選び直しの候補ウィンドウを
  全ページ送って`変換`が実在することを確認する別テストで固める
  （`.planning/phases/03.1-symspell-2/03.1-04-SUMMARY.md`「Henkaの変換埋没」節。
  M014の4語の順位と候補の多重集合は`e2e/test_fuzzy_reselect_order.py`）

`Konnitiha`（訓令式）はPhase 3では`xfail(strict=True)`として赤いまま残って
いた（D-82）。03-05 Task 1の本家調査で判明した理由: 本家はJW層
（`sekka-jarowinkler.el`）に加えてSymSpell層（`sekka-symspell.el`、かなキー
同士の編集距離≤1）を並行して呼んでおり、`Konnitiha`のかな変換結果
「こんいちは」は辞書キー「こんにちは」から編集距離1なので本家では
SymSpell層が拾っている。我々はD-58でSymSpellをDeferredとしたためこの
安全網を持たず、JW単独（`jaro_winkler_similarity("konnitiha","konnichiha")`
= 0.9333...）では閾値0.94に届かなかった。03-05 Task 2で人間はSymSpell
第2層をDeferredから引き上げる方針（④）を選んだが、スコープが検証フェーズを
大きく超えるため実装は独立したPhase 3.1へ切り出された。Phase 3.1
（03.1-01〜03.1-05）でSymSpell第2層（本家`sekka-symspell.el`の移植）が
`libsekka/src/context.rs`の`lookup_dictionary`に入り、`Konnitiha`はこの語彙
に対して本家`sekka-symspell-search`の経路4（クエリの削除バリアントが索引に
ヒット）で拾われるようになった。「こんいちは」と「こんにちは」はいずれも
5文字で差は`に`→`い`の置換のため、共有される削除バリアント「こんちは」
1本を介して索引にヒットする。この解消を受け、`xfail`マーカーは本プラン
（03.1-05）で外した。

期待値はすべて`.planning/phases/03-dictionary-fuzzy-search/03-CONTEXT.md`
§Ⅰの実測（Rust層、`ImmutableFileDict` + `SekkaContext`）を出発点にしている
が、E2E（fcitx5経由）の観測とは経路が違うため、実行して得た値が表と
食い違う場合はSUMMARYにどちらの層で差が出たかを記録する。表に合わせて
E2Eの期待値を弱めることはしない。
"""

from __future__ import annotations

from typing import List

import pytest

from dbus_helpers import (
    CONTROL,
    KEYSYM,
    candidates_from_client_side_ui,
    drain_all,
    drain_until,
    process_key,
    send_text,
)


def _ctrl_j_preedit(session, text: str) -> str:
    """`text`の全キーを送りCtrl-Jを押して、プリエディット第1候補の文字列を
    返す（D-84第1段の共通手順）。

    Ctrl-J直後にCommitStringが出ていないこと（D-47: あいまい検索経路でも
    遅延コミットは変わらない）も合わせて確認する。
    """
    conn, addr, queue = session.conn, session.addr, session.queue
    assert all(send_text(conn, addr, text)), f"{text} の全キーが handled=True であるべき"
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True

    step = drain_all(conn, queue, settle=0.1)
    assert "CommitString" not in step, (
        f"{text}: Ctrl-J直後にCommitStringが出てはいけない（D-47）"
    )

    body = step["UpdateFormattedPreedit"][-1].body[0]
    assert len(body) == 1, f"{text}: プリエディットのセグメント数が1でない: {body}"
    return body[0][0]


# --- D-84第1段: 誤りが明らかな綴り（第1候補の等値判定） --------------------


@pytest.mark.e2e
@pytest.mark.fulldict
@pytest.mark.slow
def test_転置_Nihognoの第1候補が日本語になる(sekka_session_factory, fulldict_db):
    """03-CONTEXT.md §Ⅰの実測（95µs / 7候補 / 先頭 日本語）。Phase 2.1以前は
    `二歩`が第1候補だった（§Ⅰの対比表、4.0ms / 二歩 / 6候補）。
    """
    session = sekka_session_factory(dict_path=fulldict_db)
    assert _ctrl_j_preedit(session, "Nihogno") == "日本語"


@pytest.mark.e2e
@pytest.mark.fulldict
@pytest.mark.slow
def test_訓令式_Kanziの第1候補が漢字になる(sekka_session_factory, fulldict_db):
    """これが通るのは`zi`/`ji`が長さの変わらない1文字差だからにすぎない
    （D-82）。`Konnitiha`のように長さが変わる訓令式の差はJW 0.94に届かない。
    """
    session = sekka_session_factory(dict_path=fulldict_db)
    assert _ctrl_j_preedit(session, "Kanzi") == "漢字"


@pytest.mark.e2e
@pytest.mark.fulldict
@pytest.mark.slow
def test_撥音重複_Nihonngoの第1候補が日本語になる(sekka_session_factory, fulldict_db):
    """03-CONTEXT.md §Ⅰの実測（98µs / 6候補 / 先頭 日本語）。"""
    session = sekka_session_factory(dict_path=fulldict_db)
    assert _ctrl_j_preedit(session, "Nihonngo") == "日本語"


@pytest.mark.e2e
@pytest.mark.fulldict
@pytest.mark.slow
def test_訓令式_Konnitihaの第1候補が今日はになる(sekka_session_factory, fulldict_db):
    """D-82が見つけていた赤いベクタが実機で緑になったことを固定する。

    原因はJWの調整不足ではなく、D-58でSymSpell第2層をDeferredにした設計
    判断そのものだった（`jaro_winkler_similarity("konnitiha","konnichiha")`
    の実測値は0.9333...で閾値0.94に届かない）。Phase 03.1でかなキー同士の
    編集距離1を引くSymSpell第2層（本家`sekka-symspell.el`の移植）が入り
    解消した。「こんいちは」→「こんにちは」が拾われる経路は本家
    `sekka-symspell-search`の経路4（クエリの削除バリアントが索引にヒット）
    である。両者はいずれも5文字で差は`に`→`い`の置換のため、共有される
    削除バリアント「こんちは」1本を介して索引にヒットする。
    """
    session = sekka_session_factory(dict_path=fulldict_db)
    assert _ctrl_j_preedit(session, "Konnitiha") == "今日は"


def _reselect_candidates(session, text: str) -> List[str]:
    """`text`の全キーを送り1回目のCtrl-Jで確定表示状態に入り（D-48: 候補が
    0件であることを確認）、続けて2回目のCtrl-Jで選び直しモードへ入って
    候補列のテキスト一覧を返す（D-84第2段の共通手順）。
    """
    conn, addr, queue = session.conn, session.addr, session.queue
    assert all(send_text(conn, addr, text)), f"{text} の全キーが handled=True であるべき"

    # 1回目のCtrl-J: 確定表示状態。この時点のUpdateClientSideUIがあれば
    # 候補は0件であるはず（D-48）。
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step1 = drain_all(conn, queue, settle=0.1)
    if "UpdateClientSideUI" in step1:
        candidates0, _cursor0 = candidates_from_client_side_ui(
            step1["UpdateClientSideUI"][-1]
        )
        assert candidates0 == [], (
            f"{text}: 確定表示状態で候補ウィンドウの候補が0件でない（D-48）: {candidates0}"
        )
    queue.clear()

    # 2回目のCtrl-J: 選び直しモードに入り候補列が届く。
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step2 = drain_all(conn, queue, settle=0.1)
    texts, _cursor = candidates_from_client_side_ui(step2["UpdateClientSideUI"][-1])
    return texts


# --- D-84第2段: 正しい語になりうる綴り（`Shizengengos`・`Henka`は上位5件の包含判定、
# `Henka`はあわせて候補列内での到達可能性判定） --------------------------------


@pytest.mark.e2e
@pytest.mark.fulldict
@pytest.mark.slow
def test_脱落_Henkaでは変換が上位5件に含まれる(sekka_session_factory, fulldict_db):
    """`Henka`→変化 は本当は正しい振る舞いである。第1候補で縛ると、選び直しの
    打鍵数が増える方向へ修正を呼び込む（D-84 / D-89止まる条件③、Phase 01.2
    からの申し送り）。03-CONTEXT.md §Ⅰの実測では変換は4番目。

    Phase 03.1のSymSpell第2層導入で赤に転じた。判定は当時のまま1文字も変えず、
    xfailマーカーと理由のみを足してある（03.1-05-PLAN.md「表に合わせてE2Eの
    期待値を弱めない」／T-03.1-05-01）。
    """
    session = sekka_session_factory(dict_path=fulldict_db)
    texts = _reselect_candidates(session, "Henka")
    assert texts, "選び直しモードの候補列が空だった（UpdateClientSideUIが届いていない可能性）"
    assert "変換" in texts[:5], f"上位5件に変換が含まれない: {texts[:5]}"


@pytest.mark.e2e
@pytest.mark.fulldict
@pytest.mark.slow
def test_埋没_Henkaでは変換が候補列から消えていない(sekka_session_factory, fulldict_db):
    """`Henka`→変化 は本当は正しい振る舞いである（不変）。第1候補で縛ると、
    選び直しの打鍵数が増える方向へ修正を呼び込む（D-84 / D-89止まる条件③、
    Phase 01.2からの申し送り）ため、ここでは第1候補が 変化 のままであることだけを見る。

    **このテストが守る不変条件（D-89止まる条件①）は「`変換`が消えていないこと」である。**
    Phase 03.1でSymSpell第2層が入った結果、`Henka`の候補列は14件→270件に膨らみ、
    `変換`はtier1（SymSpell、距離1）として rank262（0始まり）に沈んだ
    （03.1-04-SUMMARY.md「Henkaの変換埋没」節）。そのころは rank262 を含むページだけを
    見ていた。M014でtier1の中の並べ方を「末尾に1かな足したキーを先 → ヘボン式の
    ローマ字どうしの編集距離」の順に変え、`変換`は前へ移った（上位5件の判定は
    `test_脱落_Henkaでは変換が上位5件に含まれる`）。位置が並べ方で動くので、ここでは
    位置を固定せず、選び直しの候補ウィンドウを全ページ送って集めた候補列に`変換`が
    実在することを確かめる（`変換`が辞書から消える・tierの割り当てが壊れる等の回帰を
    検出する）。位置と件数は記録として出力する。
    """
    session = sekka_session_factory(dict_path=fulldict_db)
    conn, addr, queue = session.conn, session.addr, session.queue

    assert all(send_text(conn, addr, "Henka")), "Henka の全キーが handled=True であるべき"

    # 1回目のCtrl-J: 確定表示状態。第1候補「変化」が不変であることを
    # ついでに確認する（D-84が禁じる「第1候補が動く」回帰の検出）。
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step0 = drain_all(conn, queue, settle=0.1)
    assert step0["UpdateFormattedPreedit"][-1].body[0] == [("変化", 0)], (
        "Henkaの第1候補が「変化」から変わった（D-84が禁じる回帰）"
    )
    queue.clear()

    # 2回目のCtrl-J: 選び直しモードへ入る（begin_reselectは選択位置を
    # 進めないため、入場直後のカーソルは常に0）。
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    sig = drain_until(conn, queue, "UpdateClientSideUI")
    queue.clear()
    texts, cursor = candidates_from_client_side_ui(sig)
    assert cursor == 0, f"選び直しモード入場直後のカーソルが0でない: {cursor}"
    collected: List[str] = list(texts)

    # M013: 候補ウィンドウは選ぶキーの数（既定 7）ずつのページに分かれ、選び直し中の
    # Ctrl-N は次のページの先頭へ移り、最後のページの次は最初のページに戻る
    # （fcitx5-sekka/src/sekkacandidatelist.cpp）。戻ったことは「前のページが無い」
    # （UpdateClientSideUI の hasPrev が偽）ことで判定する。フィルタキューは bufsize=64 で
    # 先着順に上限まで溜めるだけなので（conftest.pyのconn.filter）、1ページごとに
    # `drain_until`で消費してから次へ進む。
    for _ in range(1000):
        assert process_key(conn, addr, KEYSYM["n"], state=CONTROL) is True
        sig = drain_until(conn, queue, "UpdateClientSideUI")
        queue.clear()
        texts, cursor = candidates_from_client_side_ui(sig)
        assert cursor == 0, f"Ctrl-N の後にページの先頭を選んでいない（実際={cursor}）"
        if not sig.body[7]:
            break
        collected.extend(texts)
    else:
        pytest.fail("1000ページ送っても最初のページに戻らなかった")

    assert collected[0] == "変化", f"候補列の先頭が「変化」でない: {collected[:7]}"
    assert "変換" in collected, f"候補列（{len(collected)}件）に変換が見つからない"
    print(f"[Henka] 変換 の位置 {collected.index('変換')}、候補 {len(collected)} 件")


@pytest.mark.e2e
@pytest.mark.fulldict
@pytest.mark.slow
def test_途中停止_Shizengengosでは自然言語処理が上位5件に含まれる(
    sekka_session_factory, fulldict_db
):
    """入力が途中で止まっただけで綴りとしては正しい。03-CONTEXT.md §Ⅰの
    実測では自然言語処理は2番目。
    """
    session = sekka_session_factory(dict_path=fulldict_db)
    texts = _reselect_candidates(session, "Shizengengos")
    assert texts, "選び直しモードの候補列が空だった（UpdateClientSideUIが届いていない可能性）"
    assert "自然言語処理" in texts[:5], f"上位5件に自然言語処理が含まれない: {texts[:5]}"
