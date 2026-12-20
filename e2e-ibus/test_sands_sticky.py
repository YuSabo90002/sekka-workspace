"""SandS と sticky shift（M031）の隔離した IBus の E2E。

fcitx5 版の `e2e/test_sands_sticky.py` と同じ期待を、押し・離しを InputContext に直接送って確かめる。
観測点はハーネスの `events` の `("forward", keyval, keycode, state)`（InputContext の
`ForwardKeyEvent`）・`("reply", handled)`・`("commit", text)`・`("preedit", text, cursor, visible)`
と、候補表の `ui_events`。

fcitx5 版との写し方:
- fcitx5 版の ForwardKey の Space（SandS の Space の単打）は、IBus では離しの後の `ForwardKeyEvent` の
  押しと離しの1回ずつ（keyval 0x20・送った Space の keycode 57・FORWARD のビット、離しに RELEASE）。
- fcitx5 版の ForwardKey の Enter・Escape など（押しで転送を求められたキー）は、IBus ではその押しの
  返答 FALSE（キーをアプリへ渡す）で、`ForwardKeyEvent` は出ない。
- fcitx5 版の `SetConfig` は、隔離した `$XDG_CONFIG_HOME/ibus-sekka/config.json` を `write_config` で書き、
  `focus_out`・`focus_in` で次のフォーカスに移すこと（キーの設定は次のフォーカスから効く）。
- 辞書は fcitx5 版と同じ `e2e/fixtures/uppercase-rescue-dict.skk`（かんじ → 漢字、候補は1つ）。

送り返したキーはもう一度エンジンに入れない（クライアントが戻さないことは手確認で見る）。
INTENT の edge の E1・E2 は `test_M031_E1_`・`test_M031_E2_` で縛る。写した fcitx5 版のテストは
fcitx5 版の名前の番号（SC1〜SC5・E1〜E15）を残す。
"""

from __future__ import annotations

from typing import List, Optional

import pytest

from conftest import write_config
from ibus_helpers import (
    CONTROL_MASK,
    FORWARD_MASK,
    KEYVAL_BACKSPACE,
    KEYVAL_ESCAPE,
    KEYVAL_RETURN,
    KEYVAL_SEMICOLON,
    KEYVAL_SPACE,
    RELEASE_MASK,
    SHIFT_MASK,
    keycode_of,
)

SPACE_KEYCODE = 57

pytestmark = pytest.mark.e2e_ibus

#: `keycode_of` が知らない、テストで打つ数字・記号の evdev の keycode。
_EXTRA_KEYCODES = {ord("1"): 2, ord("."): 52}


# --- 補助 ------------------------------------------------------------------


def _forwards(events):
    return [e for e in events if e[0] == "forward"]


def _keycode(keyval: int) -> int:
    return _EXTRA_KEYCODES.get(keyval) or keycode_of(keyval)


def _押す(session, keyval: int, state: int = 0) -> bool:
    return session.process_key(keyval, _keycode(keyval), state)


def _離す(session, keyval: int, state: int = 0) -> bool:
    return session.process_key(keyval, _keycode(keyval), state | RELEASE_MASK)


def _打つ(session, text: str) -> None:
    """文字列を1文字ずつ押して離す（英大文字は Shift 付き）。押しはすべて TRUE のはず。"""
    for ch in text:
        state = SHIFT_MASK if ch.isupper() else 0
        assert _押す(session, ord(ch), state) is True, f"{ch!r} の押しが消費されていない: {session.events}"
        _離す(session, ord(ch), state)


def _ctrl_j(session) -> bool:
    pressed = _押す(session, ord("j"), CONTROL_MASK)
    _離す(session, ord("j"), CONTROL_MASK)
    return pressed


def _enter(session) -> None:
    """Enter を押して離す。確定した Enter 自体はアプリへ渡る（押しの返答 FALSE。fcitx5 版の Enter の転送に当たる）。"""
    assert _押す(session, KEYVAL_RETURN) is False, f"Enter はアプリへ渡すはず: {session.events}"
    _離す(session, KEYVAL_RETURN)


def _観測(session) -> list:
    """ここまでに届いた事象を返し、記録を空にする。"""
    session.wait_for(0.05)
    step = list(session.events)
    session.clear_events()
    return step


def _確定列(step) -> List[str]:
    return [e[1] for e in step if e[0] == "commit"]


def _preedit(step) -> Optional[str]:
    preedits = [e for e in step if e[0] == "preedit"]
    if not preedits:
        return None
    return preedits[-1][1]


def _リセット(session) -> None:
    session.reset()
    session.clear_events()


def _設定(iso, config: dict) -> None:
    """設定ファイルを書き、フォーカスを外して戻して（次のフォーカス）効かせ、記録を空にする。"""
    write_config(iso.env, config)
    iso.session.focus_out()
    iso.session.focus_in()
    iso.session.clear_events()


def _assert_forwarded_space_once(step) -> None:
    """step の forward が、Space の押しと離しのちょうど1回ずつ（この順）であること。"""
    forwards = _forwards(step)
    assert len(forwards) == 2, f"forward が押し1・離し1でない: {step}"
    press, release = forwards
    assert press[1:3] == (KEYVAL_SPACE, SPACE_KEYCODE), f"押しの forward: {press}"
    assert press[3] & FORWARD_MASK and not press[3] & RELEASE_MASK, f"押しの state: {press[3]:#x}"
    assert release[1:3] == (KEYVAL_SPACE, SPACE_KEYCODE), f"離しの forward: {release}"
    assert release[3] & FORWARD_MASK and release[3] & RELEASE_MASK, f"離しの state: {release[3]:#x}"


# --- 歩く骨組み（T002） ---------------------------------------------------------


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


# --- INTENT の edge（E1・E2） ---------------------------------------------------


def test_M031_E1_SandSのSpaceの単打は押しと離しを1回ずつ送り返し押したままの英字は大文字でSpaceを送らない(
    ibus_env_factory, master_dict_db
):
    iso = ibus_env_factory(master_dict_db, config={"SandS": True})
    s = iso.session

    # 単打: 押しと離しの間にほかのキーを挟まない。
    assert _押す(s, KEYVAL_SPACE) is True
    assert _離す(s, KEYVAL_SPACE) is True
    step = _観測(s)
    _assert_forwarded_space_once(step)
    assert _確定列(step) == [], f"Space の単打で確定の文が出た: {step}"

    # オートリピートの押しが重なっても、離しの後の forward は押し1・離し1のまま。
    for _ in range(4):
        assert _押す(s, KEYVAL_SPACE) is True
    step = _観測(s)
    assert _forwards(step) == [], f"押している間に forward が出た: {step}"
    assert _離す(s, KEYVAL_SPACE) is True
    step = _観測(s)
    _assert_forwarded_space_once(step)
    assert _確定列(step) == []

    # Space を押したまま英字を打つと大文字になり、離しても Space は送らない。
    assert _押す(s, KEYVAL_SPACE) is True
    assert _押す(s, ord("k")) is True
    _離す(s, ord("k"))
    assert _離す(s, KEYVAL_SPACE) is True, "使った Space の離しは食べる"
    step = _観測(s)
    assert _preedit(step) == "K", f"Space を押している間の k が K になっていない: {step}"
    assert _forwards(step) == [] and _確定列(step) == [], f"Space を送ってはいけない: {step}"


def test_M031_E2_離しの順が押しの順と違っても英字の押しの時点でSpaceが押されているかで決まる(
    ibus_env_factory, master_dict_db
):
    iso = ibus_env_factory(master_dict_db, config={"SandS": True})
    s = iso.session

    # 英字より先に Space を離す（fcitx5 版の test_E2_ と同じ打鍵）。
    _押す(s, ord("a"))
    _離す(s, ord("a"))
    _押す(s, KEYVAL_SPACE)
    _押す(s, ord("b"))
    assert _離す(s, KEYVAL_SPACE) is True
    _離す(s, ord("b"))
    step = _観測(s)
    assert _preedit(step) == "aB", f"重なった打鍵（Space が先に離れる）が aB にならない: {step}"
    assert _確定列(step) == [] and _forwards(step) == [], f"Space を出してはいけない: {step}"
    _リセット(s)

    # Space より先に英字を離す（fcitx5 版の test_SC1_ と同じ離しの順）。
    _押す(s, ord("a"))
    _離す(s, ord("a"))
    _押す(s, KEYVAL_SPACE)
    _押す(s, ord("b"))
    _離す(s, ord("b"))
    assert _離す(s, KEYVAL_SPACE) is True
    step = _観測(s)
    assert _preedit(step) == "aB", f"重なった打鍵（英字が先に離れる）が aB にならない: {step}"
    assert _確定列(step) == [] and _forwards(step) == [], f"Space を出してはいけない: {step}"


# --- SC1・SC2: SandS ---------------------------------------------------------


def test_SC1_SandSでSpaceを押している間のkが大文字になり漢字に変換して確定できる(ibus_env_factory, master_dict_db):
    iso = ibus_env_factory(master_dict_db, config={"SandS": True})
    s = iso.session

    assert _押す(s, KEYVAL_SPACE) is True, "SandS の Space の押しは消費して保留するはず"
    assert _押す(s, ord("k")) is True
    _離す(s, ord("k"))
    assert _離す(s, KEYVAL_SPACE) is True, "使った Space の離しは消費するはず"
    step = _観測(s)
    assert _preedit(step) == "K", f"Space を押している間の k が K になっていない: {step}"
    assert _確定列(step) == [] and _forwards(step) == [], "Space を出してはいけない"

    _打つ(s, "anji")
    assert _ctrl_j(s) is True
    step = _観測(s)
    assert _preedit(step) == "漢字", f"Kanji + Ctrl-J が漢字にならない: {step}"

    _enter(s)
    step = _観測(s)
    assert _確定列(step) == ["漢字"], f"漢字が確定していない: {step}"


def test_SC2_SandSでもSpaceの単独の押し離しはSpaceが1つでオートリピートでも増えない(ibus_env_factory, master_dict_db):
    iso = ibus_env_factory(master_dict_db)
    s = iso.session

    # SandS OFF の Space 1つの結果を基準にする。
    _打つ(s, "ka")
    _観測(s)
    assert _押す(s, KEYVAL_SPACE) is True
    _離す(s, KEYVAL_SPACE)
    expected_commits = _確定列(_観測(s))
    assert expected_commits, "SandS OFF の ka + Space は確定するはず"

    _設定(iso, {"SandS": True})

    # ローマ字の後の Space: 押しとオートリピートの押しでは何も出ず、離しで1つ出る。
    _打つ(s, "ka")
    _観測(s)
    for _ in range(4):
        assert _押す(s, KEYVAL_SPACE) is True
    step = _観測(s)
    assert _確定列(step) == [] and _forwards(step) == [], f"押している間は何も出さないはず: {step}"
    assert _離す(s, KEYVAL_SPACE) is True
    step = _観測(s)
    assert _確定列(step) == expected_commits, f"SandS ON の Space の単独の押し離しが OFF の Space と違う: {step}"
    assert _forwards(step) == [], "ローマ字の後の Space は送り返さないはず"

    # 空のときの Space: OFF ならアプリへ素通しする Space を、離しで1つだけ送り返す。
    for _ in range(4):
        assert _押す(s, KEYVAL_SPACE) is True
    step = _観測(s)
    assert _forwards(step) == [], "押している間は送り返さないはず"
    assert _離す(s, KEYVAL_SPACE) is True
    step = _観測(s)
    _assert_forwarded_space_once(step)
    assert _確定列(step) == []


# --- SC3: sticky shift ------------------------------------------------------


def test_SC3_stickyのキーをセミコロンにするとkanjiが漢字になりセミコロン2つでセミコロンが1つ入る(
    ibus_env_factory, master_dict_db
):
    iso = ibus_env_factory(master_dict_db, config={"StickyShiftKey": "semicolon"})
    s = iso.session

    _打つ(s, ";kanji")
    assert _ctrl_j(s) is True
    step = _観測(s)
    assert _preedit(step) == "漢字", f"; k a n j i + Ctrl-J が漢字にならない: {step}"
    _enter(s)
    assert _確定列(_観測(s)) == ["漢字"]

    _打つ(s, ";;")
    step = _観測(s)
    assert _preedit(step) == ";", f"; ; で ; が1つにならない: {step}"
    _enter(s)
    assert _確定列(_観測(s)) == [";"]


# --- SC4: 既定（両方 OFF）は今と同じ -------------------------------------------


def test_SC4_既定ではSpaceの長押しとセミコロンが今と同じ(ibus_env_factory, master_dict_db):
    iso = ibus_env_factory(master_dict_db)
    s = iso.session

    # Space の長押し: 押しのたびに今と同じく処理し、離しは素通しする。
    _打つ(s, "ka")
    _観測(s)
    assert _押す(s, KEYVAL_SPACE) is True, "ローマ字の後の Space は今と同じく消費するはず"
    assert _確定列(_観測(s)), "ローマ字の後の Space は確定するはず（D-158）"
    for _ in range(3):
        _押す(s, KEYVAL_SPACE)
    repeated = _観測(s)
    assert _確定列(repeated) == [], f"空の Space は確定に足さないはず: {repeated}"
    assert _forwards(repeated) == [], f"既定で forward が出た: {repeated}"
    assert _離す(s, KEYVAL_SPACE) is False, "既定では離しを消費しないはず"
    after = _観測(s)
    assert _確定列(after) == [] and _forwards(after) == []

    # ; はローマ字の文字のまま。
    _打つ(s, ";k")
    step = _観測(s)
    assert _preedit(step) == ";k", f"既定の ; がローマ字の文字のままでない: {step}"


# --- SC5: 設定（IBus では設定ファイルと次のフォーカス） ---------------------------------


def test_SC5_SandSとStickyShiftKeyは既定でOFFと空で設定ファイルを変えると次のフォーカスから効く(
    ibus_env_factory, master_dict_db
):
    iso = ibus_env_factory(master_dict_db)
    s = iso.session

    def _sands_kanji() -> Optional[str]:
        _押す(s, KEYVAL_SPACE)
        _押す(s, ord("k"))
        _離す(s, KEYVAL_SPACE)
        _打つ(s, "anji")
        _ctrl_j(s)
        result = _preedit(_観測(s))
        _リセット(s)
        return result

    def _sticky_kanji() -> Optional[str]:
        _打つ(s, ";kanji")
        _ctrl_j(s)
        result = _preedit(_観測(s))
        _リセット(s)
        return result

    assert _sands_kanji() != "漢字", "SandS OFF で漢字になってはいけない"
    assert _sticky_kanji() != "漢字", "sticky shift OFF で漢字になってはいけない"

    _設定(iso, {"SandS": True})
    assert _sands_kanji() == "漢字", "SandS を ON にしても次のフォーカスから効かない"

    _設定(iso, {"SandS": True, "StickyShiftKey": "semicolon"})
    assert _sticky_kanji() == "漢字", "StickyShiftKey を設定しても次のフォーカスから効かない"

    _設定(iso, {"SandS": False, "StickyShiftKey": ""})
    assert _sands_kanji() != "漢字", "SandS を OFF に戻しても効いたまま"
    assert _sticky_kanji() != "漢字", "StickyShiftKey を空に戻しても効いたまま"


def test_E13_StickyShiftKeyに英字を設定してもstickyは効かず今と同じ入力になる(ibus_env_factory, master_dict_db):
    iso = ibus_env_factory(master_dict_db, config={"StickyShiftKey": "a"})
    s = iso.session

    _打つ(s, "aka")
    step = _観測(s)
    assert _preedit(step) == "aka", f"英字 a を sticky として扱ってしまっている: {step}"


# --- fcitx5 版の held-out: SandS の端（E1〜E7） -------------------------------------


def test_E1_Spaceを押している間の英字以外はShiftなしで処理し離してもSpaceを出さない(ibus_env_factory, master_dict_db):
    iso = ibus_env_factory(master_dict_db, config={"SandS": True})
    s = iso.session

    # 数字・記号
    _押す(s, KEYVAL_SPACE)
    _打つ(s, "1.")
    assert _離す(s, KEYVAL_SPACE) is True
    step = _観測(s)
    assert _preedit(step) == "1.", f"数字・記号が Shift なしで入っていない: {step}"
    assert _確定列(step) == [] and _forwards(step) == [], "Space を出してはいけない"
    _リセット(s)

    # Enter: ローマ字を確定してアプリへ渡す（今と同じ。IBus では押しの返答 FALSE）。Space は出さない。
    _打つ(s, "ka")
    _観測(s)
    _押す(s, KEYVAL_SPACE)
    assert _押す(s, KEYVAL_RETURN) is False, "Enter はアプリへ渡すはず"
    step = _観測(s)
    assert _確定列(step) == ["ka"], f"Enter で ka が確定していない: {step}"
    assert _forwards(step) == []
    assert _離す(s, KEYVAL_SPACE) is True
    step = _観測(s)
    assert _確定列(step) == [] and _forwards(step) == [], f"Enter の後の Space の離しで何か出た: {step}"

    # BackSpace
    _打つ(s, "ka")
    _観測(s)
    _押す(s, KEYVAL_SPACE)
    assert _押す(s, KEYVAL_BACKSPACE) is True
    assert _preedit(_観測(s)) == "k"
    assert _離す(s, KEYVAL_SPACE) is True
    step = _観測(s)
    assert _確定列(step) == [] and _forwards(step) == []
    _リセット(s)

    # Ctrl-J
    _打つ(s, "Kanji")
    _観測(s)
    _押す(s, KEYVAL_SPACE)
    assert _ctrl_j(s) is True
    assert _preedit(_観測(s)) == "漢字"
    assert _離す(s, KEYVAL_SPACE) is True
    step = _観測(s)
    assert _確定列(step) == [] and _forwards(step) == [], f"Ctrl-J の後の Space の離しで何か出た: {step}"
    assert _preedit(step) in (None, "漢字")


def test_E2_押しが重なる打鍵は英字の押しの時点でSpaceが押されているかで決まる(ibus_env_factory, master_dict_db):
    iso = ibus_env_factory(master_dict_db, config={"SandS": True})
    s = iso.session

    _押す(s, ord("a"))
    _離す(s, ord("a"))
    _押す(s, KEYVAL_SPACE)
    _押す(s, ord("b"))
    _離す(s, KEYVAL_SPACE)
    _離す(s, ord("b"))
    step = _観測(s)
    assert _preedit(step) == "aB", f"重なった打鍵が aB にならない: {step}"
    assert _確定列(step) == [] and _forwards(step) == []


def test_E3_候補ウィンドウを開いている間のSandSはShift英字またはSpaceと同じ(ibus_env_factory, master_dict_db):
    iso = ibus_env_factory(master_dict_db, config={"SandS": True})
    s = iso.session

    def _選び直しを開く():
        _打つ(s, "Kanji")
        _ctrl_j(s)
        _ctrl_j(s)
        s.wait_for(0.05)
        table = s.lookup_state()
        assert table is not None and "漢字" in table.candidates, f"候補表が開いていない: {s.ui_events}"
        _観測(s)

    # Space の単独の押し離し = Space（選んでいる候補の後ろに空白を付けて確定する）。
    _選び直しを開く()
    _押す(s, KEYVAL_SPACE)
    assert _確定列(_観測(s)) == [], "押しの時点では確定しないはず"
    assert _離す(s, KEYVAL_SPACE) is True
    step = _観測(s)
    assert _確定列(step) == ["漢字 "], f"候補の後ろに空白を付けて確定していない: {step}"
    assert _forwards(step) == []

    # 押している間の英字 = Shift+英字（候補を確定して次の入力の K になる）。
    _選び直しを開く()
    _押す(s, KEYVAL_SPACE)
    _押す(s, ord("k"))
    _離す(s, KEYVAL_SPACE)
    step = _観測(s)
    assert _確定列(step) == ["漢字"], f"候補が確定していない: {step}"
    assert _preedit(step) == "K", f"次の入力が K になっていない: {step}"


def test_E4_変換キーがSpaceでSandSもONなら単独の押し離しで変換し押している間の英字は大文字(
    ibus_env_factory, master_dict_db
):
    iso = ibus_env_factory(master_dict_db, config={"TriggerKey": ["space"], "SandS": True})
    s = iso.session

    _押す(s, KEYVAL_SPACE)
    _押す(s, ord("k"))
    _離す(s, KEYVAL_SPACE)
    _打つ(s, "anji")
    step = _観測(s)
    assert _preedit(step) == "Kanji", f"Space を押している間の k が K にならない: {step}"

    assert _押す(s, KEYVAL_SPACE) is True
    assert _preedit(_観測(s)) in (None, "Kanji"), "押しの時点では変換しないはず"
    assert _離す(s, KEYVAL_SPACE) is True
    step = _観測(s)
    assert _preedit(step) == "漢字", f"Space の離しで変換していない: {step}"
    assert _確定列(step) == [] and _forwards(step) == []


def test_E5_Spaceを押している間のフォーカスアウトとリセットで押している状態を捨てる(ibus_env_factory, master_dict_db):
    iso = ibus_env_factory(master_dict_db, config={"SandS": True})
    s = iso.session

    _押す(s, KEYVAL_SPACE)
    _観測(s)
    s.focus_out()
    step = _観測(s)
    assert _確定列(step) == [] and _forwards(step) == [], f"フォーカスアウトで何か出た: {step}"
    s.focus_in()
    _観測(s)
    assert _離す(s, KEYVAL_SPACE) is False, "フォーカスアウト後の Space の離しは無視するはず"
    step = _観測(s)
    assert _確定列(step) == [] and _forwards(step) == []

    _押す(s, KEYVAL_SPACE)
    _観測(s)
    s.reset()
    _観測(s)
    assert _離す(s, KEYVAL_SPACE) is False, "リセット後の Space の離しは無視するはず"
    step = _観測(s)
    assert _確定列(step) == [] and _forwards(step) == []

    # 押している状態は残っていない: 次の k は小文字。
    _打つ(s, "k")
    assert _preedit(_観測(s)) == "k"


def test_E6_押しを見ていないSpaceの離しは素通しする(ibus_env_factory, master_dict_db):
    iso = ibus_env_factory(master_dict_db, config={"SandS": True})
    s = iso.session

    assert _離す(s, KEYVAL_SPACE) is False
    step = _観測(s)
    assert _確定列(step) == [] and _forwards(step) == []


def test_E7_修飾キーと一緒に押したSpaceはSandSの対象外(ibus_env_factory, master_dict_db):
    iso = ibus_env_factory(master_dict_db, config={"SandS": True})
    s = iso.session

    for modifier in (SHIFT_MASK, CONTROL_MASK):
        _押す(s, KEYVAL_SPACE, modifier)
        _押す(s, ord("k"))
        step = _観測(s)
        preedit = _preedit(step)
        assert preedit is not None and preedit.endswith("k"), (
            f"修飾キー {modifier:#x} 付きの Space で k に Shift が掛かった: {step}"
        )
        assert _離す(s, KEYVAL_SPACE, modifier) is False, "保留していない Space の離しは素通し"
        assert _forwards(_観測(s)) == []
        _リセット(s)


# --- fcitx5 版の held-out: sticky shift の端（E8〜E12・E14） ------------------------------


def test_E8_セミコロンの次の数字や記号はセミコロンを入れてから通常どおり(ibus_env_factory, master_dict_db):
    iso = ibus_env_factory(master_dict_db, config={"StickyShiftKey": "semicolon"})
    s = iso.session

    _打つ(s, "ka;1")
    assert _preedit(_観測(s)) == "ka;1"
    _リセット(s)
    _打つ(s, "ka;.")
    assert _preedit(_観測(s)) == "ka;."


def test_E9_セミコロンの次のBackSpaceはstickyを取り消すだけで何も消さない(ibus_env_factory, master_dict_db):
    iso = ibus_env_factory(master_dict_db, config={"StickyShiftKey": "semicolon"})
    s = iso.session

    _打つ(s, "ka;")
    assert _preedit(_観測(s)) == "ka;"
    assert _押す(s, KEYVAL_BACKSPACE) is True
    step = _観測(s)
    assert _preedit(step) == "ka", f"BackSpace で何か消えた: {step}"
    assert _確定列(step) == [] and _forwards(step) == []
    _打つ(s, "k")
    assert _preedit(_観測(s)) == "kak", "取り消した後の k に Shift が掛かった"


def test_E10_セミコロンの次の文字にならないキーはセミコロンを入れてから通常どおり(ibus_env_factory, master_dict_db):
    iso = ibus_env_factory(master_dict_db, config={"StickyShiftKey": "semicolon"})
    s = iso.session

    for key in (KEYVAL_RETURN, KEYVAL_ESCAPE):
        _打つ(s, "ka;")
        _観測(s)
        assert _押す(s, key) is False, f"{key:#x} はアプリへ渡すはず"
        step = _観測(s)
        assert _確定列(step) == ["ka;"], f"{key:#x}: ; を入れてから確定していない: {step}"
        assert _forwards(step) == []
        _離す(s, key)
        _観測(s)

    # Ctrl-J: ; を入れてから変換する（; がローマ字の文字のときの Kanji; + Ctrl-J と同じ）。
    _打つ(s, "Kanji;")
    _ctrl_j(s)
    with_sticky = _preedit(_観測(s))
    _リセット(s)
    _設定(iso, {"StickyShiftKey": ""})
    _打つ(s, "Kanji;")
    _ctrl_j(s)
    without_sticky = _preedit(_観測(s))
    assert with_sticky == without_sticky, (
        f"; の次の Ctrl-J が ; を入れてからの変換と違う: {with_sticky} != {without_sticky}"
    )


def test_E11_セミコロンを押した直後はプリエディットにセミコロンを仮に表示し次の英字で大文字に置き換える(
    ibus_env_factory, master_dict_db
):
    iso = ibus_env_factory(master_dict_db, config={"StickyShiftKey": "semicolon"})
    s = iso.session

    _打つ(s, ";")
    step = _観測(s)
    assert _preedit(step) == ";"
    assert _確定列(step) == []
    _打つ(s, "k")
    assert _preedit(_観測(s)) == "K"


def test_E12_セミコロンの後のフォーカスアウトでstickyを捨て何も確定しない(ibus_env_factory, master_dict_db):
    iso = ibus_env_factory(master_dict_db, config={"StickyShiftKey": "semicolon"})
    s = iso.session

    _打つ(s, ";")
    _観測(s)
    s.focus_out()
    step = _観測(s)
    assert _確定列(step) == [], f"FocusOut で何か確定した: {step}"
    s.focus_in()
    _観測(s)
    _打つ(s, "k")
    assert _preedit(_観測(s)) == "k", "フォーカスアウト後も sticky が残っている"


def test_E14_stickyとSandSが両方ONでセミコロンの後にSpaceを押してkはKが1つ(ibus_env_factory, master_dict_db):
    iso = ibus_env_factory(master_dict_db, config={"SandS": True, "StickyShiftKey": "semicolon"})
    s = iso.session

    _押す(s, KEYVAL_SEMICOLON)
    _押す(s, KEYVAL_SPACE)
    _押す(s, ord("k"))
    _離す(s, KEYVAL_SPACE)
    step = _観測(s)
    assert _preedit(step) == "K", f"; Space k が K 1つにならない: {step}"
    _打つ(s, "k")
    assert _preedit(_観測(s)) == "Kk", "sticky が消費されていない"


# --- fcitx5 版の held-out: 設定の変更（E15） ------------------------------------------


def test_E15_キーを押している最中に設定を変えると次のフォーカスで押している状態とstickyを捨てる(
    ibus_env_factory, master_dict_db
):
    iso = ibus_env_factory(master_dict_db, config={"SandS": True, "StickyShiftKey": "semicolon"})
    s = iso.session

    _押す(s, KEYVAL_SPACE)
    _観測(s)
    _設定(iso, {"SandS": True})
    assert _離す(s, KEYVAL_SPACE) is False, "設定の反映後の Space の離しは無視するはず"
    step = _観測(s)
    assert _確定列(step) == [] and _forwards(step) == []
    _打つ(s, "k")
    assert _preedit(_観測(s)) == "k"
    _リセット(s)

    _設定(iso, {"SandS": True, "StickyShiftKey": "semicolon"})
    _打つ(s, ";")
    _観測(s)
    write_config(iso.env, {"SandS": False, "StickyShiftKey": "semicolon"})
    s.focus_out()
    s.focus_in()
    step = _観測(s)
    assert ";" not in "".join(_確定列(step)), f"設定の反映で sticky の ; が確定した: {step}"
    _打つ(s, "k")
    assert _preedit(_観測(s)) == "k", "設定の反映後も sticky が残っている"
