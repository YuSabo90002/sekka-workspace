"""E4（held-out）: キーの離し（`RELEASE_MASK`）で、文字の入力・変換・確定が2度起きない。

裁定: 「キーの離し（`IBUS_RELEASE_MASK`）で変換や確定が2度起きない。`Kanji` + Ctrl-J の押しと
離しで、変換は1回」。
"""

import pytest

from ibus_helpers import CONTROL_MASK, KEYVAL_RETURN, RELEASE_MASK, SHIFT_MASK, keycode_of

pytestmark = pytest.mark.e2e_ibus


def _last_preedit(events):
    preedits = [e for e in events if e[0] == "preedit"]
    assert preedits, f"プリエディットが届いていない: {events}"
    return preedits[-1]


def test_押しと離しで文字は1度だけ入り変換と確定も1度だけ(ibus_sekka):
    # 各文字の押しと離しの後で、文字は2度入らない。
    typed = ""
    for ch in "Kanji":
        state = SHIFT_MASK if ch.isupper() else 0
        keyval = ord(ch)
        ibus_sekka.process_key(keyval, keycode_of(keyval), state)
        typed += ch
        assert _last_preedit(ibus_sekka.events)[1] == typed
        ibus_sekka.clear_events()
        released = ibus_sekka.process_key(keyval, keycode_of(keyval), state | RELEASE_MASK)
        assert released is False
        assert ibus_sekka.events == [("reply", False)]
    assert typed == "Kanji"

    # Ctrl-J の押しで変換のプリエディット 漢字 が1回出る。
    ibus_sekka.clear_events()
    pressed = ibus_sekka.process_key(ord("j"), keycode_of(ord("j")), CONTROL_MASK)
    assert pressed is True
    preedits = [e for e in ibus_sekka.events if e[0] == "preedit"]
    assert [p[1] for p in preedits] == ["漢字"], ibus_sekka.events
    assert [e for e in ibus_sekka.events if e[0] == "commit"] == []

    # Ctrl-J の離しでは何も出ず、返答 False（変換は1回）。
    ibus_sekka.clear_events()
    released = ibus_sekka.process_key(ord("j"), keycode_of(ord("j")), CONTROL_MASK | RELEASE_MASK)
    assert released is False
    assert ibus_sekka.events == [("reply", False)]

    # 続く Enter の押しと離しで、漢字 の確定は1回だけ。
    ibus_sekka.clear_events()
    ibus_sekka.tap(KEYVAL_RETURN, keycode_of(KEYVAL_RETURN))
    assert [e for e in ibus_sekka.events if e[0] == "commit"] == [("commit", "漢字")]
