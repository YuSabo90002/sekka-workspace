"""D-51の記号・数字の入力形分岐（分岐3/分岐4/分岐6）と、混在バッファが記号分岐へ
落ちること（D-23/D-26）を固定するE2Eテスト。

02-CONTEXT.md D-47のとおり、Ctrl-Jは第1候補をpreeditに置くだけでCommitStringは
出さない（遅延コミット）。本ファイルでは第1候補と候補0件（D-48）をCtrl-J直後に
確認したうえで、さらに再Ctrl-Jで選び直しモードへ入り候補列を取り出す
（`candidates_from_client_side_ui`）。

D-49のとおり候補列は全件ゴールデン固定しない。ただし`2023`（分岐3）の
ちょうど4件は01.3-UAT / D-51が明示的に要求する例外として等値で検証する。

libsekka/src/context.rs:
- `build_number_candidates`（分岐3）: 辞書を引かず`#1`（全角）/素の数字/`#2`
  （各桁漢数字）/`#3`（位取り漢数字）のちょうど4件を並べ替えなしで返す
- `build_number_prefixed_candidates`（分岐4）: `#`置換後の読みで辞書引きし、
  `substitute_sharp_markers`で数字列を位取り漢数字へ戻したのち、全角/半角
  英字候補を末尾に足す
- `build_symbol_candidates`（分岐6）: 完全一致辞書引きの結果を辞書格納順の
  まま返し（並べ替えなし）、末尾に全角/半角英字候補を足す。ひらがな/カタカナ
  候補もあいまい検索も行わない（D-23）
"""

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

# ひらがなブロック（U+3041-U+309F）。混在バッファのテストで
# 「ひらがな候補が1件も含まれていない」ことを機械的に判定するために使う。
_HIRAGANA_RANGE = range(0x3041, 0x30A0)


def _contains_hiragana(text: str) -> bool:
    return any(ord(ch) in _HIRAGANA_RANGE for ch in text)


def _convert_and_check_committed(conn, addr, queue, romaji, expected_first_preedit):
    """ローマ字を送りCtrl-Jで確定表示状態に入る。D-47/D-48の共通不変条件
    （プリエディットが期待の第1候補、CommitString未達、候補0件）を確認して
    キューをクリアする。
    """
    assert all(send_text(conn, addr, romaji)), f"{romaji} の全キーが handled=True であるべき"
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step = drain_all(conn, queue, settle=0.1)
    assert step["UpdateFormattedPreedit"][-1].body[0] == [(expected_first_preedit, 0)], (
        f"{romaji}: Ctrl-J直後のプリエディットが期待値と不一致"
    )
    assert "CommitString" not in step, f"{romaji}: Ctrl-J直後にCommitStringが出てはいけない（D-47）"
    candidates, _cursor = candidates_from_client_side_ui(step["UpdateClientSideUI"][-1])
    assert candidates == [], f"{romaji}: 確定表示状態で候補ウィンドウが出ている: {candidates}"
    queue.clear()


def _enter_reselect(conn, addr, queue):
    """確定表示状態から再Ctrl-Jで選び直しモードへ入り、候補列とカーソルを返す
    （D-06/D-09。begin_reselectは選択位置を進めないのでcursorは常に0）。
    """
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    sig = drain_until(conn, queue, "UpdateClientSideUI")
    candidates, cursor = candidates_from_client_side_ui(sig)
    queue.clear()
    return candidates, cursor


# --- A. 分岐6（記号）: `.` / `,` ------------------------------------------


@pytest.mark.e2e
def test_記号ピリオドの候補が本家順で先頭4件並ぶ(sekka_session):
    """`.` は分岐6（記号）。ミニ辞書の `.` エントリ（完全一致のみ、並べ替え
    なし）の順がそのまま候補列の先頭に出る（D-51、01.3-UATテスト1と同じ並び）。
    """
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    _convert_and_check_committed(conn, addr, queue, ".", "．")

    candidates, cursor = _enter_reselect(conn, addr, queue)
    assert cursor == 0
    assert candidates[:4] == ["．", "・", "。", "…"], (
        f"先頭4件が期待の並びと不一致: {candidates[:4]}"
    )


@pytest.mark.e2e
def test_記号カンマの候補が本家順で先頭2件並ぶ(sekka_session):
    """`,` も分岐6（記号）。先頭2件が `，` `、` の順であることを確認する。"""
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    _convert_and_check_committed(conn, addr, queue, ",", "，")

    candidates, cursor = _enter_reselect(conn, addr, queue)
    assert cursor == 0
    assert candidates[:2] == ["，", "、"], f"先頭2件が期待の並びと不一致: {candidates[:2]}"


# --- B. 分岐3（数字のみ） ---------------------------------------------------


@pytest.mark.e2e
def test_数字のみの入力が本家4件固定で並ぶ(sekka_session):
    """`2023` は分岐3（数字のみ）。辞書は一切引かず、本家と同じ4件固定
    （`＃1`全角/素の数字/`＃2`各桁漢数字/`＃3`位取り漢数字）が並べ替えなしで
    出る。件数ちょうどの検証はD-51が明示的に要求する例外（D-49の「全件固定
    しない」の適用外）。
    """
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    _convert_and_check_committed(conn, addr, queue, "2023", "２０２３")

    candidates, cursor = _enter_reselect(conn, addr, queue)
    assert cursor == 0
    assert len(candidates) == 4, f"候補数がちょうど4件でない: {candidates}"
    assert candidates == ["２０２３", "2023", "二〇二三", "二千二十三"], (
        f"候補の並びが期待値と不一致: {candidates}"
    )


# --- C. 分岐4（数字始まり） -------------------------------------------------


@pytest.mark.e2e
def test_数字始まりの入力が位取り漢数字に変換される(sekka_session):
    """`2023nen` は分岐4（数字始まり）。数字部分を`#`に置換した読み`#ねん`で
    ミニ辞書の `#ねん` → `#3年` を引き、`substitute_sharp_markers`が`#3`を
    位取り漢数字へ置換して `二千二十三年` になる。
    """
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    _convert_and_check_committed(conn, addr, queue, "2023nen", "二千二十三年")


@pytest.mark.e2e
def test_数字始まりの候補に置換し残しのシャープが無い(sekka_session):
    """`2023nen` の選び直し候補列のどれにも `#` が残っていないことを確認する
    （`substitute_sharp_markers`が`#`の個数と数字列の個数が合わない候補を
    捨て損ねていないかの検証。D-51）。
    """
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    _convert_and_check_committed(conn, addr, queue, "2023nen", "二千二十三年")

    candidates, cursor = _enter_reselect(conn, addr, queue)
    assert cursor == 0
    for cand in candidates:
        assert "#" not in cand, f"置換し残しの#が候補に残っている: {cand!r} (候補列全体: {candidates})"


@pytest.mark.e2e
def test_大文字入りの入力は途中の数字も変換する(sekka_session):
    """`Dai3kai` はミニ辞書の `だい#かい` → `#1`・`#3` に打った数字を入れて `第３回`・`第三回` を出す。
    `#1` のような印は候補に残らない。
    """
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    _convert_and_check_committed(conn, addr, queue, "Dai3kai", "第３回")

    candidates, cursor = _enter_reselect(conn, addr, queue)
    assert cursor == 0
    assert candidates[:2] == ["第３回", "第三回"], f"先頭2件が期待の並びと不一致: {candidates}"
    assert not any("#" in cand for cand in candidates), f"候補に#が残っている: {candidates}"


@pytest.mark.e2e
def test_数字の無い入力に数字の印の候補が出ない(sekka_session):
    """`Sla` はあいまい検索でミニ辞書の `s#` → `昭和#0年` に当たるが、入れる数字が無いので出さない。"""
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    assert all(send_text(conn, addr, "Sla")), "全キーが handled=True であるべき"
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()
    candidates, _cursor = _enter_reselect(conn, addr, queue)
    assert candidates, "候補が1件も出ていない"
    assert not any("#" in cand for cand in candidates), f"候補に#が残っている: {candidates}"


# --- D. 混在バッファが記号分岐へ落ちる（D-23/D-26） -------------------------


@pytest.mark.e2e
def test_混在バッファがひらがな候補を出さず記号分岐へ落ちる(sekka_session):
    """`nihongodesu.` は末尾に `.` を含むため `is_strictly_convertible` が
    falseになり、分岐6（記号）へ落ちる。分岐6は完全一致辞書引きのみで
    ひらがな/カタカナ候補もあいまい検索も行わない（D-23）ため、候補列に
    ひらがな候補（`にほんごです。` のようなかな文字列）が1件も含まれない。
    """
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    assert all(send_text(conn, addr, "nihongodesu.")), "全キーが handled=True であるべき"
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step = drain_all(conn, queue, settle=0.1)
    assert "CommitString" not in step, "Ctrl-J直後にCommitStringが出てはいけない（D-47）"
    candidates0, _cursor0 = candidates_from_client_side_ui(step["UpdateClientSideUI"][-1])
    assert candidates0 == [], f"確定表示状態で候補ウィンドウが出ている: {candidates0}"
    queue.clear()

    candidates, cursor = _enter_reselect(conn, addr, queue)
    assert cursor == 0
    for cand in candidates:
        assert not _contains_hiragana(cand), (
            f"ひらがな候補が混入している（D-23/D-26への退行）: {cand!r} (候補列全体: {candidates})"
        )
