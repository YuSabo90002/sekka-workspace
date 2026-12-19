"""E2（held-out）: プリエディットのカーソルは、libsekka のバイトの位置を IBus の文字の位置に直した値。

裁定: 「`Kanji` + Ctrl-J の後のカーソルは 2（漢字 の後ろ）、`kanj` の途中は 4」。
"""

import pytest

from ibus_helpers import CONTROL_MASK, keycode_of

pytestmark = pytest.mark.e2e_ibus


def _last_preedit(events):
    preedits = [e for e in events if e[0] == "preedit"]
    assert preedits, f"プリエディットが届いていない: {events}"
    return preedits[-1]


def test_kanjの途中のカーソルは4(ibus_sekka):
    ibus_sekka.type_text("kanj")
    text, cursor, visible = _last_preedit(ibus_sekka.events)[1:]
    # 打ったローマ字がそのままプリエディットに出て、カーソルは末尾の文字の位置 4。
    assert (text, cursor, visible) == ("kanj", 4, True)


def test_KanjiとCtrlJの後のカーソルは漢字の後ろの2(ibus_sekka):
    ibus_sekka.type_text("Kanji")
    ibus_sekka.tap(ord("j"), keycode_of(ord("j")), CONTROL_MASK)
    text, cursor, visible = _last_preedit(ibus_sekka.events)[1:]
    # libsekka のバイトの位置 6 を文字の位置 2 に直す。
    assert (text, cursor, visible) == ("漢字", 2, True)
