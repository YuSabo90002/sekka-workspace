"""SandS と sticky shift（M031）の隔離した IBus の E2E。

いまは歩く骨組みだけ: 設定ファイルの `SandS: true` を読んだエンジンが、Space の単打（ほかのキーを
挟まずに押して離す）を `ForwardKeyEvent` で押しと離しの1回ずつアプリへ送り返し、離しに TRUE で
答えること（E1 の土台）と、既定（設定ファイルなし）では Space を素通しすることを確かめる。
観測点はハーネスの `events` の `("forward", keyval, keycode, state)`（InputContext の
`ForwardKeyEvent`）・`("reply", handled)`・`("commit", text)`。

fcitx5 版の `e2e/test_sands_sticky.py` と同じ期待を、押し・離しを InputContext に直接送って確かめる。
"""

from __future__ import annotations

import pytest

from ibus_helpers import FORWARD_MASK, KEYVAL_SPACE, RELEASE_MASK, keycode_of

SPACE_KEYCODE = 57

pytestmark = pytest.mark.e2e_ibus


def _forwards(events):
    return [e for e in events if e[0] == "forward"]


def test_SandSでSpaceを単打すると押しと離しを1回ずつ送り返し離しにTRUEで答える(ibus_env_factory, master_dict_db):
    iso = ibus_env_factory(master_dict_db, config={"SandS": True})
    session = iso.session
    assert keycode_of(KEYVAL_SPACE) == SPACE_KEYCODE

    pressed = session.process_key(KEYVAL_SPACE, SPACE_KEYCODE, 0)
    released = session.process_key(KEYVAL_SPACE, SPACE_KEYCODE, RELEASE_MASK)

    assert pressed is True, f"SandS の Space の押しは食べる: {session.events}"
    assert released is True, f"送り返した離しは TRUE で答える（離しが2つ届かない）: {session.events}"
    forwards = _forwards(session.events)
    assert len(forwards) == 2, f"forward がちょうど2つでない: {session.events}"
    press, release = forwards
    assert press[1:3] == (KEYVAL_SPACE, SPACE_KEYCODE)
    assert press[3] & FORWARD_MASK and not press[3] & RELEASE_MASK, f"押しの state: {press[3]:#x}"
    assert release[1:3] == (KEYVAL_SPACE, SPACE_KEYCODE)
    assert release[3] & FORWARD_MASK and release[3] & RELEASE_MASK, f"離しの state: {release[3]:#x}"
    # 2つの forward は、離しの返答より前に（押しの返答より後に）届いている。
    release_reply = len(session.events) - 1
    assert session.events[release_reply] == ("reply", True)
    assert all(session.events.index(f) < release_reply for f in forwards)
    assert session.events.index(press) > session.events.index(("reply", True))
    assert not [e for e in session.events if e[0] == "commit"], f"確定の文が出た: {session.events}"


def test_既定ではSpaceの押しを素通ししforwardを出さない(ibus_env_factory, master_dict_db):
    iso = ibus_env_factory(master_dict_db)
    session = iso.session

    pressed = session.process_key(KEYVAL_SPACE, SPACE_KEYCODE, 0)
    session.process_key(KEYVAL_SPACE, SPACE_KEYCODE, RELEASE_MASK)
    session.wait_for(0.3)

    assert pressed is False, f"既定では Space の押しを素通しする: {session.events}"
    assert _forwards(session.events) == [], f"既定で forward が出た: {session.events}"
    assert not [e for e in session.events if e[0] == "commit"]
