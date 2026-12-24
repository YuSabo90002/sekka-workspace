"""D-51の記号・数字の入力形分岐（分岐3/分岐4/分岐6）と、記号の混ざる入力の変換を固定する
E2Eテスト。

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
- `build_symbols_only_candidates`: `.` のような記号の規則だけの入力。記号をかなとして
  先頭に置き、その記号を読みとする辞書の候補、全角/半角英字候補を続ける
- `build_symbol_candidates`（分岐6）: かなにできない文字が混ざる入力（`3.14` など）。
  完全一致辞書引きの結果と全角/半角英字候補だけを返す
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


# --- A. 記号の規則だけの入力: `.` / `,` / `[` -------------------------------


@pytest.mark.e2e
@pytest.mark.parametrize(
    ("romaji", "expected"),
    [(".", ["。", "．", "."]), (",", ["、", "，", ","])],
)
def test_句読点はかなとして扱われ辞書の記号の候補は出ない(sekka_session, romaji, expected):
    """ミニ辞書には読み `.` の `．/・/。/…` と読み `,` の `，/、` があるが、読みは
    「。」「、」になるので引かない（・ と … は `z,` と `z.` で打つ）。
    """
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    _convert_and_check_committed(conn, addr, queue, romaji, expected[0])

    candidates, cursor = _enter_reselect(conn, addr, queue)
    assert cursor == 0
    assert candidates == expected, f"候補の並びが期待値と不一致: {candidates}"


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


# --- D. 記号の混ざる入力 -----------------------------------------------------


@pytest.mark.e2e
def test_末尾に句点のあるかなの入力はかなに変換される(sekka_session):
    """`nihongodesu.` の `.` はローマ字と同じ扱いなので、全体がかなになる。"""
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    _convert_and_check_committed(conn, addr, queue, "nihongodesu.", "にほんごです。")

    candidates, _cursor = _enter_reselect(conn, addr, queue)
    assert candidates[1] == "ニホンゴデス。", f"カタカナの候補が2番目に無い: {candidates}"


@pytest.mark.e2e
def test_かなにできない文字が混ざる入力の記号は変わらない(sekka_session):
    """`3.14` は数字を含みローマ字だけで変換できないので分岐6になり、かなの候補は出ない。"""
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    _convert_and_check_committed(conn, addr, queue, "3.14", "３．１４")

    candidates, _cursor = _enter_reselect(conn, addr, queue)
    assert candidates == ["３．１４", "3.14"], f"候補の並びが期待値と不一致: {candidates}"
