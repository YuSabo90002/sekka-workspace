"""E6（held-out）: プリエディットがあるままのフォーカスの喪失と reset は fcitx5 版と同じ。

裁定: 「本当にフォーカスが外れたときは何も確定せずに消し、`reset` のときは確定してから消す」。
"""

import pytest

from ibus_helpers import CONTROL_MASK, keycode_of

pytestmark = pytest.mark.e2e_ibus


def _last_preedit(events):
    preedits = [e for e in events if e[0] == "preedit"]
    assert preedits, f"プリエディットが届いていない: {events}"
    return preedits[-1]


def _convert_kanji(session):
    session.type_text("Kanji")
    session.tap(ord("j"), keycode_of(ord("j")), CONTROL_MASK)
    assert _last_preedit(session.events)[1:] == ("漢字", 2, True)
    session.clear_events()


def test_フォーカスが外れると確定せずに状態を捨てる(ibus_sekka):
    _convert_kanji(ibus_sekka)

    ibus_sekka.focus_out()
    assert [e for e in ibus_sekka.events if e[0] == "commit"] == [], ibus_sekka.events

    ibus_sekka.focus_in()
    ibus_sekka.clear_events()
    ibus_sekka.type_text("a")
    # 前の 漢字 は残らない。
    assert _last_preedit(ibus_sekka.events)[1:] == ("a", 1, True)
    assert [e for e in ibus_sekka.events if e[0] == "commit"] == []


def test_resetは確定してからプリエディットを消す(ibus_sekka):
    _convert_kanji(ibus_sekka)

    ibus_sekka.reset()
    events = ibus_sekka.events
    assert [e for e in events if e[0] == "commit"] == [("commit", "漢字")], events
    commit_at = events.index(("commit", "漢字"))
    later_preedits = [e for e in events[commit_at:] if e[0] == "preedit"]
    assert later_preedits, f"確定の後にプリエディットが消されていない: {events}"
    assert (later_preedits[-1][1], later_preedits[-1][3]) == ("", False)
