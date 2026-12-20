"""E3（held-out）: Ctrl 付きの英字の keyval は、大小・CapsLock・NumLock によらず fcitx5 版と同じキーになる。

裁定: 「IBus が渡す Ctrl 付きの英字の keyval は、小文字でも大文字でも（Shift・CapsLock の有無で
変わっても）fcitx5 版と同じキーとして libsekka に渡す。`j`+Ctrl と `J`+Ctrl+Shift の扱いは
fcitx5 版の `normalize()` 後と同じ」。`J`+Ctrl+Shift は fcitx5 版でも Shift 付きの Ctrl-J で、
変換キーではない（打ったローマ字を確定してキーをアプリへ渡す）。
"""

import pytest

from ibus_helpers import CONTROL_MASK, LOCK_MASK, MOD2_MASK, SHIFT_MASK, keycode_of

pytestmark = pytest.mark.e2e_ibus


def _last_preedit(events):
    preedits = [e for e in events if e[0] == "preedit"]
    assert preedits, f"プリエディットが届いていない: {events}"
    return preedits[-1]


@pytest.mark.parametrize(
    ("keyval", "state"),
    [
        pytest.param(ord("j"), CONTROL_MASK, id="小文字のjとCtrl"),
        pytest.param(ord("J"), CONTROL_MASK | LOCK_MASK, id="CapsLockで大文字のJとCtrl"),
        pytest.param(ord("j"), CONTROL_MASK | MOD2_MASK, id="NumLock付きのCtrl-J"),
    ],
)
def test_Ctrl付きのjは大小とロックによらず変換キーになる(ibus_sekka, keyval, state):
    ibus_sekka.type_text("Kanji")
    ibus_sekka.clear_events()

    pressed, released = ibus_sekka.tap(keyval, keycode_of(keyval), state)
    assert pressed is True
    assert released is False
    text, _cursor, visible = _last_preedit(ibus_sekka.events)[1:]
    assert (text, visible) == ("漢字", True)
    assert [e for e in ibus_sekka.events if e[0] == "commit"] == []


def test_ShiftとCtrl付きのJはfcitx5版と同じく変換せずKanjiを確定する(ibus_sekka):
    ibus_sekka.type_text("Kanji")
    ibus_sekka.clear_events()

    pressed = ibus_sekka.process_key(ord("J"), keycode_of(ord("J")), CONTROL_MASK | SHIFT_MASK)
    # 変換キーではないので、打ったローマ字を確定してキー自体はアプリへ渡す（返答 False）。
    assert pressed is False
    events = ibus_sekka.events
    assert [e for e in events if e[0] == "commit"] == [("commit", "Kanji")], events
    assert events.index(("commit", "Kanji")) < events.index(("reply", False)), events
    assert all(e[1] != "漢字" for e in events if e[0] == "preedit"), events
    text, _cursor, visible = _last_preedit(events)[1:]
    assert (text, visible) == ("", False)
