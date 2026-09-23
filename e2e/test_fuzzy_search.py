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
- 正しい語になりうる綴り（`Henka` / `Shizengengos`）は第1候補を縛らず、
  再Ctrl-Jで入る選び直しモードの候補列の**上位5件**に期待語が含まれることで
  固める（第1候補を縛ると選び直しの打鍵数が増える方向の修正を呼び込むため、
  D-89止まる条件③）

`Konnitiha`（訓令式）だけは`xfail(strict=True)`として**赤いまま**残す
（D-82）。索引側は正準ヘボン1本なのに入力側（`libsekka/src/romaji.rs`）は
訓令式を含む複数の綴りを受け付けるため、`ti`/`chi`のように長さが変わる差は
JW 0.94に届かない。

03-05 Task 1の本家調査で判明した理由: 本家はJW層（`sekka-jarowinkler.el`）に
加えてSymSpell層（`sekka-symspell.el`、かなキー同士の編集距離≤1）を並行して
呼んでおり、`Konnitiha`のかな変換結果「こんいちは」は辞書キー「こんにちは」
から編集距離1なので本家ではSymSpell層が拾っている。我々はD-58でSymSpellを
Deferredとしたためこの安全網を持たず、JW単独では閾値に届かない。03-05
Task 2で人間はSymSpell第2層をDeferredから引き上げる方針（④）を選んだが、
スコープが本フェーズ（検証フェーズ）を大きく超えるため実装は独立した
Phase 3.1へ切り出された。この1本はPhase 3.1でSymSpellが実装されるまで
`xfail(strict=True)`のまま残る（`skip`にはしない――skipは「測っていない」
の意味になり、本家非準拠のまま放置しているという事実の記録にならない）。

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
@pytest.mark.xfail(
    strict=True,
    reason=(
        "D-82/03-05 Task1実測: jaro_winkler_similarity(\"konnitiha\","
        "\"konnichiha\")=0.9333...が閾値0.94に届かない（JW単独では届かない）。"
        "本家はJW層に加えてSymSpell層（sekka-symspell.el、かなキー編集距離"
        "≤1）を並行して呼び、「こんいちは」→「こんにちは」をSymSpellで拾って"
        "いる。我々はD-58でSymSpellをDeferredとしたためこの安全網を持たない。"
        "Task2で人間はSymSpell第2層の引き上げ（④）を選んだが、スコープが"
        "本フェーズを超えるためPhase 3.1へ切り出した（03-05 Task3）。"
        "Phase 3.1でSymSpellが実装されるまで赤いまま残す。"
    ),
)
def test_訓令式_Konnitihaの第1候補が今日はになる(sekka_session_factory, fulldict_db):
    """D-82が見つけた赤いベクタ。03-05 Task1の本家調査で、本家はSymSpell
    第2層（D-58でDeferred）でこの語を拾っていることが判明した。人間は
    Task2でSymSpell引き上げ（④）を選んだが、実装はPhase 3.1へ切り出した。
    strict=Trueは維持する――Phase 3.1の実装でXPASSしたらこのテストが
    失敗して気づける仕掛けのまま残す。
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


# --- D-84第2段: 正しい語になりうる綴り（上位5件の包含判定） -----------------


@pytest.mark.e2e
@pytest.mark.fulldict
@pytest.mark.slow
def test_脱落_Henkaでは変換が上位5件に含まれる(sekka_session_factory, fulldict_db):
    """`Henka`→変化 は本当は正しい振る舞いである。第1候補で縛ると、選び直しの
    打鍵数が増える方向へ修正を呼び込む（D-84 / D-89止まる条件③、Phase 01.2
    からの申し送り）。03-CONTEXT.md §Ⅰの実測では変換は4番目。
    """
    session = sekka_session_factory(dict_path=fulldict_db)
    texts = _reselect_candidates(session, "Henka")
    assert texts, "選び直しモードの候補列が空だった（UpdateClientSideUIが届いていない可能性）"
    assert "変換" in texts[:5], f"上位5件に変換が含まれない: {texts[:5]}"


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
