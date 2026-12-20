"""候補ウィンドウの歩く骨組み（M030）: 隔離した ibus-daemon を通った候補表を読む。

`Kanji` + Ctrl-J で第1候補（候補表は出ない）→ もう一度 Ctrl-J で候補表（libsekka の今の
ページ、ラベル `a. `〜`l. `、縦）→ Ctrl-N で次のページ → ラベルのキー `a` でそのページの先頭の
候補を確定し、候補表が隠れる。

辞書はフル辞書（`fulldict_db`、SKK-JISYO.L 由来）。期待は fcitx5 版の E2E
（`e2e/test_candidate_paging.py`）の同じ辞書の期待から写した: `Kanji` の候補は2ページ以上で、
最初のページの先頭は 漢字、1ページは7件、ラベルは中段の `asdfjkl`。
"""

from typing import List

import pytest

from ibus_helpers import CONTROL_MASK, IBusSession, LookupTable

pytestmark = pytest.mark.e2e_ibus

#: 選択キー `asdfjkl` のラベル（IBusText の本文そのまま。末尾の空白を含む）。
LABELS = ("a. ", "s. ", "d. ", "f. ", "j. ", "k. ", "l. ")
#: IBus の向き（IBusOrientation）の縦。
ORIENTATION_VERTICAL = 1


def _ctrl(session: IBusSession, letter: str) -> bool:
    return session.key(ord(letter), CONTROL_MASK)


def _lookup_arrived(session: IBusSession) -> bool:
    """clear_events の後に、エンジンから UpdateLookupTable が1つ以上届いたか。"""
    return any(e[0] == "lookup" for e in session.ui_events)


def _commits(session: IBusSession) -> List[str]:
    return [e[1] for e in session.events if e[0] == "commit"]


def _assert_page_shape(table: LookupTable) -> None:
    assert table.page_size == 7, table
    assert table.orientation == ORIENTATION_VERTICAL, table
    assert table.cursor_visible is True, table
    assert table.round is False, table
    assert table.cursor_pos == 0, table
    assert table.labels == LABELS, table
    assert len(table.candidates) == 7, table


def test_Kanjiの候補表を開きCtrlNで次のページへ送りラベルaで確定すると候補表が隠れる(
    fulldict_db, ibus_sekka_factory
):
    s = ibus_sekka_factory(fulldict_db)
    assert s.type_text("Kanji") == [True] * 5

    # 1回目の Ctrl-J: 第1候補の表示中。候補表は出ない（届いた Update が見えないことを確かめる）。
    s.clear_events()
    assert _ctrl(s, "j") is True
    assert s.wait_until(_lookup_arrived), f"UpdateLookupTable が届かない: {s.ui_events}"
    assert s.lookup_state() is None, f"第1候補の表示中に候補表が見える: {s.ui_events}"
    preedits = [e for e in s.events if e[0] == "preedit"]
    assert preedits and preedits[-1][1] == "漢字", f"第1候補が 漢字 でない: {s.events}"

    # 2回目の Ctrl-J: 候補表が libsekka の今のページ（1ページ目）で見える。
    s.clear_events()
    assert _ctrl(s, "j") is True
    assert s.wait_until(lambda x: x.lookup_state() is not None), f"候補表が見えない: {s.ui_events}"
    first = s.lookup_state()
    _assert_page_shape(first)
    assert first.candidates[0] == "漢字", first
    assert _commits(s) == [], f"候補表を開いただけで確定した: {s.events}"

    # Ctrl-N: 次のページ。候補が入れ替わり、ラベルとカーソルの形は同じ。
    s.clear_events()
    assert _ctrl(s, "n") is True
    assert s.wait_until(
        lambda x: x.lookup_state() is not None and x.lookup_state().candidates != first.candidates
    ), f"Ctrl-N で次のページにならない: {s.ui_events}"
    second = s.lookup_state()
    assert second.page_size == 7 and second.cursor_pos == 0, second
    assert second.labels == LABELS[: len(second.candidates)], second
    assert second.orientation == ORIENTATION_VERTICAL and second.cursor_visible is True, second
    assert not set(second.candidates) & set(first.candidates), (first, second)
    assert _commits(s) == [], f"ページを送っただけで確定した: {s.events}"

    # ラベルのキー a: そのページの先頭の候補を確定し、候補表が隠れる。キーはアプリへ渡さない。
    s.clear_events()
    assert s.key(ord("a")) is True, "ラベルのキーがアプリへ渡った（改行などが入りうる）"
    assert s.wait_until(lambda x: _commits(x) and _lookup_arrived(x)), f"確定が届かない: {s.events}"
    assert _commits(s) == [second.candidates[0]], f"確定: {s.events}"
    assert s.lookup_state() is None, f"確定した後も候補表が見える: {s.ui_events}"
