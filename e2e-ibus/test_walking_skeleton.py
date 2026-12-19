"""歩く骨組み: 隔離した ibus-daemon でエンジン Sekka を選び、`Kanji` + Ctrl-J → 漢字、Enter で確定。"""

import pytest

from ibus_helpers import CONTROL_MASK, KEYVAL_RETURN, keycode_of

pytestmark = pytest.mark.e2e_ibus


def test_エンジンSekkaが選ばれている(ibus_sekka):
    assert ibus_sekka.global_engine_name() == "sekka"
    assert ibus_sekka.events == []


def test_KanjiとCtrlJで漢字になりEnterで確定が返答より先に届く(ibus_sekka):
    replies = ibus_sekka.type_text("Kanji")
    assert replies == [True] * 5

    pressed, _released = ibus_sekka.tap(ord("j"), keycode_of(ord("j")), CONTROL_MASK)
    assert pressed is True
    preedits = [e for e in ibus_sekka.events if e[0] == "preedit"]
    assert preedits, f"プリエディットが届いていない: {ibus_sekka.events}"
    assert preedits[-1] == ("preedit", "漢字", 2, True)

    ibus_sekka.clear_events()
    pressed, _released = ibus_sekka.tap(KEYVAL_RETURN, keycode_of(KEYVAL_RETURN))
    # 第1候補の表示中の Enter は 漢字 を確定し、Enter 自体はアプリへ渡す（返答 False）。
    assert pressed is False
    events = ibus_sekka.events
    assert ("commit", "漢字") in events, f"確定が届いていない: {events}"
    commit_at = events.index(("commit", "漢字"))
    reply_at = events.index(("reply", False))
    assert commit_at < reply_at, f"確定が返答 False より後に届いた: {events}"
    assert [e for e in events if e[0] == "commit"] == [("commit", "漢字")]
