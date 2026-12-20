"""SC5・E5・N5: 何も打っていないときの Sekka が使わないキーは、食べずにアプリへ渡す。

Ctrl-A・Enter・BackSpace・Ctrl-J（Ctrl-J は fcitx5 版と同じく、何も打っていなければ素通し）。
"""

import pytest

from ibus_helpers import CONTROL_MASK, KEYVAL_BACKSPACE, KEYVAL_RETURN, keycode_of

pytestmark = pytest.mark.e2e_ibus

PASSTHROUGH_KEYS = [
    pytest.param(ord("a"), CONTROL_MASK, id="Ctrl-A"),
    pytest.param(KEYVAL_RETURN, 0, id="Enter"),
    pytest.param(KEYVAL_BACKSPACE, 0, id="BackSpace"),
    pytest.param(ord("j"), CONTROL_MASK, id="Ctrl-J"),
]


def _assert_nothing_shown(events):
    assert [e for e in events if e[0] == "commit"] == [], events
    assert [e for e in events if e[0] == "preedit" and (e[1] or e[3])] == [], events


@pytest.mark.parametrize(("keyval", "state"), PASSTHROUGH_KEYS)
def test_何も打っていないときのキーは素通しで状態も壊れない(ibus_sekka, keyval, state):
    pressed, released = ibus_sekka.tap(keyval, keycode_of(keyval), state)
    # N5: 返答 False でアプリへ渡る（黙って食べない）。
    assert (pressed, released) == (False, False)
    _assert_nothing_shown(ibus_sekka.events)

    # 素通しの後も、普通に変換できる。
    ibus_sekka.clear_events()
    ibus_sekka.type_text("Kanji")
    ibus_sekka.tap(ord("j"), keycode_of(ord("j")), CONTROL_MASK)
    preedits = [e for e in ibus_sekka.events if e[0] == "preedit"]
    assert preedits and preedits[-1][1:] == ("漢字", 2, True), ibus_sekka.events


def test_何も打っていないときの4つのキーを続けて打っても素通し(ibus_sekka):
    for param in PASSTHROUGH_KEYS:
        keyval, state = param.values
        assert ibus_sekka.tap(keyval, keycode_of(keyval), state) == (False, False)
    _assert_nothing_shown(ibus_sekka.events)
