"""SandS と sticky shift（M010、Issue #1）の隔離 DBus E2E テスト。

SC1〜SC5 と held-out の端のケース（E1〜E12・E14・E15）を、隔離した fcitx5 に
押し・離し・フォーカスアウト・設定の変更を DBus で送って確かめる。観測点は
CommitString（アプリに確定した文字列）・UpdateFormattedPreedit（プリエディット）・
ForwardKey（アプリへ転送したキー。body は keysym・states・isRelease の組）。

設定は `Controller1.SetConfig` で変える（`e2e/test_config_trigger_key.py` と同じ方法）。
`SandS` は真偽（`("s", "True")`）、`StickyShiftKey` はキーの文字列（`("s", "semicolon")`）。
辞書は既存の `uppercase_rescue_dict_db`（かんじ → 漢字、候補は1つ）を使う。

実機（Wayland の仮想キーボード、オートリピートの送り方）での届き方は ship 前の手での
確認が受け持ち、ここでは DBus から押しと離しを直接送る。
"""

from __future__ import annotations

from typing import List, Optional

import pytest
from jeepney import new_method_call

from dbus_helpers import (
    CAPS_FOR_E2E,
    CONTROL,
    KEYSYM,
    SEKKA_ADDON_URI,
    SHIFT,
    candidates_from_client_side_ui,
    config_option_types,
    drain_all,
    get_config,
    process_key,
    release_key,
    set_config,
)

SPACE = KEYSYM["space"]
SEMICOLON = KEYSYM[";"]
RETURN = KEYSYM["Return"]
BACKSPACE = KEYSYM["BackSpace"]
ESCAPE = KEYSYM["Escape"]

#: `CapabilityFlag::ClientUnfocusCommit`（bit 5）。立てないと FocusOut で fcitx5 本体が
#: client preedit を自分で確定してしまい、Sekka 自身が何も確定しないことを確かめられない
#: （`e2e/test_slash_separator.py` と同じ）。FocusOut を送るテストだけで立てる。
_CAP_CLIENT_UNFOCUS_COMMIT = 1 << 5


# --- 補助 ------------------------------------------------------------------


def _session(sekka_session_factory, dict_db, *, unfocus_commit: bool = False):
    session = sekka_session_factory(dict_path=dict_db)
    if unfocus_commit:
        session.conn.send_and_get_reply(
            new_method_call(
                session.addr,
                "SetCapability",
                "t",
                (CAPS_FOR_E2E | _CAP_CLIENT_UNFOCUS_COMMIT,),
            )
        )
    drain_all(session.conn, session.queue, settle=0.1)
    session.queue.clear()
    return session


def _設定(session, **values) -> None:
    """設定を変えて、設定の反映で出たシグナルを捨てる。"""
    raw = {}
    for name, value in values.items():
        if isinstance(value, bool):
            raw[name] = ("s", "True" if value else "False")
        else:
            raw[name] = ("s", value)
    set_config(session.conn, SEKKA_ADDON_URI, raw)
    drain_all(session.conn, session.queue, settle=0.1)
    session.queue.clear()


def _押す(session, keysym: int, state: int = 0) -> bool:
    return process_key(session.conn, session.addr, keysym, state=state)


def _離す(session, keysym: int, state: int = 0) -> bool:
    return release_key(session.conn, session.addr, keysym, state=state)


def _打つ(session, text: str) -> None:
    """文字列を1文字ずつ押して離す。押しはすべて handled=True のはず。"""
    for ch in text:
        assert _押す(session, KEYSYM[ch]) is True, f"{ch!r} の押しが消費されていない"
        _離す(session, KEYSYM[ch])


def _観測(session):
    step = drain_all(session.conn, session.queue, settle=0.1)
    session.queue.clear()
    return step


def _確定列(step) -> List[str]:
    return [sig.body[0] for sig in step.get("CommitString", [])]


def _転送列(step) -> list:
    return [sig.body for sig in step.get("ForwardKey", [])]


def _preedit(step) -> Optional[str]:
    signals = step.get("UpdateFormattedPreedit")
    if not signals:
        return None
    return "".join(text for text, _flag in signals[-1].body[0])


def _メソッド(session, name: str):
    session.conn.send_and_get_reply(new_method_call(session.addr, name, "", ()))
    return _観測(session)


def _ctrl_j(session) -> bool:
    return _押す(session, KEYSYM["j"], state=CONTROL)


# --- SC1・SC2: SandS ---------------------------------------------------------


@pytest.mark.e2e
def test_SC1_SandSでSpaceを押している間のkが大文字になり漢字に変換して確定できる(
    uppercase_rescue_dict_db, sekka_session_factory
):
    s = _session(sekka_session_factory, uppercase_rescue_dict_db)
    _設定(s, SandS=True)

    assert _押す(s, SPACE) is True, "SandS の Space の押しは消費して保留するはず"
    assert _押す(s, KEYSYM["k"]) is True
    _離す(s, KEYSYM["k"])
    assert _離す(s, SPACE) is True, "使った Space の離しは消費するはず"
    step = _観測(s)
    assert _preedit(step) == "K", f"Space を押している間の k が K になっていない: {_preedit(step)}"
    assert _確定列(step) == [] and _転送列(step) == [], "Space を出してはいけない"

    _打つ(s, "anji")
    assert _ctrl_j(s) is True
    step = _観測(s)
    assert _preedit(step) == "漢字", f"Kanji + Ctrl-J が漢字にならない: {_preedit(step)}"

    assert _押す(s, RETURN) is True
    step = _観測(s)
    assert _確定列(step) == ["漢字"], f"漢字が確定していない: {_確定列(step)}"


@pytest.mark.e2e
def test_SC2_SandSでもSpaceの単独の押し離しはSpaceが1つでオートリピートでも増えない(
    uppercase_rescue_dict_db, sekka_session_factory
):
    s = _session(sekka_session_factory, uppercase_rescue_dict_db)

    # SandS OFF の Space 1つの結果を基準にする。
    _打つ(s, "ka")
    _観測(s)
    assert _押す(s, SPACE) is True
    _離す(s, SPACE)
    expected = _観測(s)
    expected_commits = _確定列(expected)
    assert expected_commits, "SandS OFF の ka + Space は確定するはず"

    _設定(s, SandS=True)

    # ローマ字の後の Space: 押しとオートリピートの押しでは何も出ず、離しで1つ出る。
    _打つ(s, "ka")
    _観測(s)
    for _ in range(4):
        assert _押す(s, SPACE) is True
    step = _観測(s)
    assert _確定列(step) == [] and _転送列(step) == [], "押している間は何も出さないはず"
    assert _離す(s, SPACE) is True
    step = _観測(s)
    assert _確定列(step) == expected_commits, (
        f"SandS ON の Space の単独の押し離しが OFF の Space と違う: {_確定列(step)}"
    )
    assert _転送列(step) == [], "ローマ字の後の Space は転送しないはず"

    # 空のときの Space: OFF ならアプリへ素通しする Space を、離しで1つだけ転送する。
    for _ in range(4):
        assert _押す(s, SPACE) is True
    step = _観測(s)
    assert _転送列(step) == [], "押している間は転送しないはず"
    assert _離す(s, SPACE) is True
    step = _観測(s)
    forwards = _転送列(step)
    presses = [f for f in forwards if f[0] == SPACE and f[2] is False]
    assert len(presses) == 1, f"Space の押しの転送がちょうど1つのはず: {forwards}"
    assert _確定列(step) == []


# --- SC3: sticky shift ------------------------------------------------------


@pytest.mark.e2e
def test_SC3_stickyのキーをセミコロンにするとkanjiが漢字になりセミコロン2つでセミコロンが1つ入る(
    uppercase_rescue_dict_db, sekka_session_factory
):
    s = _session(sekka_session_factory, uppercase_rescue_dict_db)
    _設定(s, StickyShiftKey="semicolon")

    _打つ(s, ";kanji")
    assert _ctrl_j(s) is True
    step = _観測(s)
    assert _preedit(step) == "漢字", f"; k a n j i + Ctrl-J が漢字にならない: {_preedit(step)}"
    assert _押す(s, RETURN) is True
    assert _確定列(_観測(s)) == ["漢字"]

    _打つ(s, ";;")
    step = _観測(s)
    assert _preedit(step) == ";", f"; ; で ; が1つにならない: {_preedit(step)}"
    assert _押す(s, RETURN) is True
    assert _確定列(_観測(s)) == [";"]


# --- SC4: 既定（両方 OFF）は今と同じ -------------------------------------------


@pytest.mark.e2e
def test_SC4_既定ではSpaceの長押しとセミコロンが今と同じ(
    uppercase_rescue_dict_db, sekka_session_factory
):
    s = _session(sekka_session_factory, uppercase_rescue_dict_db)

    # Space の長押し: 押しのたびに今と同じく処理し、離しは素通しする。
    _打つ(s, "ka")
    _観測(s)
    assert _押す(s, SPACE) is True, "ローマ字の後の Space は今と同じく消費するはず"
    first = _確定列(_観測(s))
    assert first, "ローマ字の後の Space は確定するはず（D-158）"
    for _ in range(3):
        _押す(s, SPACE)
    repeated = _観測(s)
    assert _確定列(repeated) == [], "空の Space は確定に足さないはず"
    assert len(_転送列(repeated)) == 0 or all(
        f[0] == SPACE for f in _転送列(repeated)
    )
    assert _離す(s, SPACE) is False, "既定では離しを消費しないはず"
    after = _観測(s)
    assert _確定列(after) == [] and _転送列(after) == []

    # ; はローマ字の文字のまま。
    _打つ(s, ";k")
    step = _観測(s)
    assert _preedit(step) == ";k", f"既定の ; がローマ字の文字のままでない: {_preedit(step)}"


# --- SC5: 設定 ---------------------------------------------------------------


@pytest.mark.e2e
def test_SC5_設定にSandSとStickyShiftKeyが出て既定はOFFと空で変えるとすぐ効く(
    uppercase_rescue_dict_db, sekka_session_factory
):
    s = _session(sekka_session_factory, uppercase_rescue_dict_db)

    value, desc = get_config(s.conn, SEKKA_ADDON_URI)
    types = config_option_types(desc)
    assert types.get("SandS") == "Boolean", f"SandS の型が違う: {types}"
    assert types.get("StickyShiftKey") == "Key", f"StickyShiftKey の型が違う: {types}"
    assert value[1]["SandS"] == ("s", "False"), f"SandS の既定が OFF でない: {value[1]}"
    assert value[1]["StickyShiftKey"] == ("s", ""), f"StickyShiftKey の既定が空でない: {value[1]}"

    def _sands_kanji() -> Optional[str]:
        _押す(s, SPACE)
        _押す(s, KEYSYM["k"])
        _離す(s, SPACE)
        _打つ(s, "anji")
        _ctrl_j(s)
        result = _preedit(_観測(s))
        _メソッド(s, "Reset")
        return result

    def _sticky_kanji() -> Optional[str]:
        _打つ(s, ";kanji")
        _ctrl_j(s)
        result = _preedit(_観測(s))
        _メソッド(s, "Reset")
        return result

    assert _sands_kanji() != "漢字", "SandS OFF で漢字になってはいけない"
    assert _sticky_kanji() != "漢字", "sticky shift OFF で漢字になってはいけない"

    _設定(s, SandS=True)
    assert _sands_kanji() == "漢字", "SandS を ON にしても再起動なしで効かない"

    _設定(s, StickyShiftKey="semicolon")
    assert _sticky_kanji() == "漢字", "StickyShiftKey を設定しても再起動なしで効かない"

    _設定(s, SandS=False, StickyShiftKey="")
    assert _sands_kanji() != "漢字", "SandS を OFF に戻しても効いたまま"
    assert _sticky_kanji() != "漢字", "StickyShiftKey を空に戻しても効いたまま"


@pytest.mark.e2e
def test_E13_StickyShiftKeyに英字を設定してもstickyは効かず今と同じ入力になる(
    uppercase_rescue_dict_db, sekka_session_factory
):
    s = _session(sekka_session_factory, uppercase_rescue_dict_db)
    _設定(s, StickyShiftKey="a")

    _打つ(s, "aka")
    step = _観測(s)
    assert _preedit(step) == "aka", f"英字 a を sticky として扱ってしまっている: {_preedit(step)}"


# --- held-out: SandS の端（E1〜E7） ----------------------------------------------


@pytest.mark.e2e
def test_E1_Spaceを押している間の英字以外はShiftなしで処理し離してもSpaceを出さない(
    uppercase_rescue_dict_db, sekka_session_factory
):
    s = _session(sekka_session_factory, uppercase_rescue_dict_db)
    _設定(s, SandS=True)

    # 数字・記号
    _押す(s, SPACE)
    _打つ(s, "1.")
    assert _離す(s, SPACE) is True
    step = _観測(s)
    assert _preedit(step) == "1.", f"数字・記号が Shift なしで入っていない: {_preedit(step)}"
    assert _確定列(step) == [] and _転送列(step) == [], "Space を出してはいけない"
    _メソッド(s, "Reset")

    # Enter: ローマ字を確定して転送する（今と同じ）。Space は出さない。
    _打つ(s, "ka")
    _観測(s)
    _押す(s, SPACE)
    assert _押す(s, RETURN) is True
    step = _観測(s)
    assert _確定列(step) == ["ka"], f"Enter で ka が確定していない: {_確定列(step)}"
    assert [f[0] for f in _転送列(step)] == [RETURN]
    assert _離す(s, SPACE) is True
    step = _観測(s)
    assert _確定列(step) == [] and _転送列(step) == [], "Enter の後の Space の離しで何か出た"

    # BackSpace
    _打つ(s, "ka")
    _観測(s)
    _押す(s, SPACE)
    assert _押す(s, BACKSPACE) is True
    assert _preedit(_観測(s)) == "k"
    assert _離す(s, SPACE) is True
    step = _観測(s)
    assert _確定列(step) == [] and _転送列(step) == []
    _メソッド(s, "Reset")

    # Ctrl-J
    _打つ(s, "Kanji")
    _観測(s)
    _押す(s, SPACE)
    assert _ctrl_j(s) is True
    assert _preedit(_観測(s)) == "漢字"
    assert _離す(s, SPACE) is True
    step = _観測(s)
    assert _確定列(step) == [] and _転送列(step) == [], "Ctrl-J の後の Space の離しで何か出た"
    assert _preedit(step) in (None, "漢字")


@pytest.mark.e2e
def test_E2_押しが重なる打鍵は英字の押しの時点でSpaceが押されているかで決まる(
    uppercase_rescue_dict_db, sekka_session_factory
):
    s = _session(sekka_session_factory, uppercase_rescue_dict_db)
    _設定(s, SandS=True)

    _押す(s, KEYSYM["a"])
    _離す(s, KEYSYM["a"])
    _押す(s, SPACE)
    _押す(s, KEYSYM["b"])
    _離す(s, SPACE)
    _離す(s, KEYSYM["b"])
    step = _観測(s)
    assert _preedit(step) == "aB", f"重なった打鍵が aB にならない: {_preedit(step)}"
    assert _確定列(step) == [] and _転送列(step) == []


@pytest.mark.e2e
def test_E3_候補ウィンドウを開いている間のSandSはShift英字またはSpaceと同じ(
    uppercase_rescue_dict_db, sekka_session_factory
):
    s = _session(sekka_session_factory, uppercase_rescue_dict_db)
    _設定(s, SandS=True)

    def _選び直しを開く():
        _打つ(s, "Kanji")
        _ctrl_j(s)
        _ctrl_j(s)
        step = _観測(s)
        candidates, _cursor = candidates_from_client_side_ui(step["UpdateClientSideUI"][-1])
        assert "漢字" in candidates, f"候補ウィンドウが開いていない: {candidates}"

    # Space の単独の押し離し = Space（選んでいる候補の後ろに空白を付けて確定する）。
    _選び直しを開く()
    _押す(s, SPACE)
    assert _確定列(_観測(s)) == [], "押しの時点では確定しないはず"
    assert _離す(s, SPACE) is True
    assert _確定列(_観測(s)) == ["漢字 "]

    # 押している間の英字 = Shift+英字（候補を確定して次の入力の K になる）。
    _選び直しを開く()
    _押す(s, SPACE)
    _押す(s, KEYSYM["k"])
    _離す(s, SPACE)
    step = _観測(s)
    assert _確定列(step) == ["漢字"], f"候補が確定していない: {_確定列(step)}"
    assert _preedit(step) == "K", f"次の入力が K になっていない: {_preedit(step)}"


@pytest.mark.e2e
def test_E4_変換キーがSpaceでSandSもONなら単独の押し離しで変換し押している間の英字は大文字(
    uppercase_rescue_dict_db, sekka_session_factory
):
    s = _session(sekka_session_factory, uppercase_rescue_dict_db)
    set_config(
        s.conn,
        SEKKA_ADDON_URI,
        {"TriggerKey": ("a{sv}", {"0": ("s", "space")}), "SandS": ("s", "True")},
    )
    drain_all(s.conn, s.queue, settle=0.1)
    s.queue.clear()

    _押す(s, SPACE)
    _押す(s, KEYSYM["k"])
    _離す(s, SPACE)
    _打つ(s, "anji")
    step = _観測(s)
    assert _preedit(step) == "Kanji"

    assert _押す(s, SPACE) is True
    assert _preedit(_観測(s)) in (None, "Kanji"), "押しの時点では変換しないはず"
    assert _離す(s, SPACE) is True
    step = _観測(s)
    assert _preedit(step) == "漢字", f"Space の離しで変換していない: {_preedit(step)}"
    assert _確定列(step) == [] and _転送列(step) == []


@pytest.mark.e2e
def test_E5_Spaceを押している間のフォーカスアウトとリセットで押している状態を捨てる(
    uppercase_rescue_dict_db, sekka_session_factory
):
    s = _session(sekka_session_factory, uppercase_rescue_dict_db, unfocus_commit=True)
    _設定(s, SandS=True)

    _押す(s, SPACE)
    _観測(s)
    step = _メソッド(s, "FocusOut")
    assert _確定列(step) == [] and _転送列(step) == []
    _メソッド(s, "FocusIn")
    assert _離す(s, SPACE) is False, "フォーカスアウト後の Space の離しは無視するはず"
    step = _観測(s)
    assert _確定列(step) == [] and _転送列(step) == []

    _押す(s, SPACE)
    _観測(s)
    _メソッド(s, "Reset")
    assert _離す(s, SPACE) is False, "リセット後の Space の離しは無視するはず"
    step = _観測(s)
    assert _確定列(step) == [] and _転送列(step) == []

    # 押している状態は残っていない: 次の k は小文字。
    _打つ(s, "k")
    assert _preedit(_観測(s)) == "k"


@pytest.mark.e2e
def test_E6_押しを見ていないSpaceの離しは素通しする(
    uppercase_rescue_dict_db, sekka_session_factory
):
    s = _session(sekka_session_factory, uppercase_rescue_dict_db)
    _設定(s, SandS=True)

    assert _離す(s, SPACE) is False
    step = _観測(s)
    assert _確定列(step) == [] and _転送列(step) == []


@pytest.mark.e2e
def test_E7_修飾キーと一緒に押したSpaceはSandSの対象外(
    uppercase_rescue_dict_db, sekka_session_factory
):
    s = _session(sekka_session_factory, uppercase_rescue_dict_db)
    _設定(s, SandS=True)

    for modifier in (SHIFT, CONTROL):
        _押す(s, SPACE, state=modifier)
        _押す(s, KEYSYM["k"])
        step = _観測(s)
        assert _preedit(step) is not None and _preedit(step).endswith("k"), (
            f"修飾キー {modifier:#x} 付きの Space で k に Shift が掛かった: {_preedit(step)}"
        )
        assert _離す(s, SPACE, state=modifier) is False, "保留していない Space の離しは素通し"
        _メソッド(s, "Reset")


# --- held-out: sticky shift の端（E8〜E12・E14） ---------------------------------


@pytest.mark.e2e
def test_E8_セミコロンの次の数字や記号はセミコロンを入れてから通常どおり(
    uppercase_rescue_dict_db, sekka_session_factory
):
    s = _session(sekka_session_factory, uppercase_rescue_dict_db)
    _設定(s, StickyShiftKey="semicolon")

    _打つ(s, "ka;1")
    assert _preedit(_観測(s)) == "ka;1"
    _メソッド(s, "Reset")
    _打つ(s, "ka;.")
    assert _preedit(_観測(s)) == "ka;."


@pytest.mark.e2e
def test_E9_セミコロンの次のBackSpaceはstickyを取り消すだけで何も消さない(
    uppercase_rescue_dict_db, sekka_session_factory
):
    s = _session(sekka_session_factory, uppercase_rescue_dict_db)
    _設定(s, StickyShiftKey="semicolon")

    _打つ(s, "ka;")
    assert _preedit(_観測(s)) == "ka;"
    assert _押す(s, BACKSPACE) is True
    step = _観測(s)
    assert _preedit(step) == "ka", f"BackSpace で何か消えた: {_preedit(step)}"
    assert _確定列(step) == [] and _転送列(step) == []
    _打つ(s, "k")
    assert _preedit(_観測(s)) == "kak", "取り消した後の k に Shift が掛かった"


@pytest.mark.e2e
def test_E10_セミコロンの次の文字にならないキーはセミコロンを入れてから通常どおり(
    uppercase_rescue_dict_db, sekka_session_factory
):
    s = _session(sekka_session_factory, uppercase_rescue_dict_db)
    _設定(s, StickyShiftKey="semicolon")

    for key in (RETURN, ESCAPE):
        _打つ(s, "ka;")
        _観測(s)
        assert _押す(s, key) is True
        step = _観測(s)
        assert _確定列(step) == ["ka;"], f"{key:#x}: ; を入れてから確定していない: {_確定列(step)}"
        assert [f[0] for f in _転送列(step)] == [key], f"{key:#x} が転送されていない"

    # Ctrl-J: ; を入れてから変換する（; がローマ字の文字のときの Kanji; + Ctrl-J と同じ）。
    _打つ(s, "Kanji;")
    _ctrl_j(s)
    with_sticky = _preedit(_観測(s))
    _メソッド(s, "Reset")
    _設定(s, StickyShiftKey="")
    _打つ(s, "Kanji;")
    _ctrl_j(s)
    without_sticky = _preedit(_観測(s))
    assert with_sticky == without_sticky, (
        f"; の次の Ctrl-J が ; を入れてからの変換と違う: {with_sticky} != {without_sticky}"
    )


@pytest.mark.e2e
def test_E11_セミコロンを押した直後はプリエディットにセミコロンを仮に表示し次の英字で大文字に置き換える(
    uppercase_rescue_dict_db, sekka_session_factory
):
    s = _session(sekka_session_factory, uppercase_rescue_dict_db)
    _設定(s, StickyShiftKey="semicolon")

    _打つ(s, ";")
    step = _観測(s)
    assert _preedit(step) == ";"
    assert _確定列(step) == []
    _打つ(s, "k")
    assert _preedit(_観測(s)) == "K"


@pytest.mark.e2e
def test_E12_セミコロンの後のフォーカスアウトでstickyを捨て何も確定しない(
    uppercase_rescue_dict_db, sekka_session_factory
):
    s = _session(sekka_session_factory, uppercase_rescue_dict_db, unfocus_commit=True)
    _設定(s, StickyShiftKey="semicolon")

    _打つ(s, ";")
    _観測(s)
    step = _メソッド(s, "FocusOut")
    assert _確定列(step) == [], f"FocusOut で何か確定した: {_確定列(step)}"
    _メソッド(s, "FocusIn")
    _打つ(s, "k")
    assert _preedit(_観測(s)) == "k", "フォーカスアウト後も sticky が残っている"


@pytest.mark.e2e
def test_E14_stickyとSandSが両方ONでセミコロンの後にSpaceを押してkはKが1つ(
    uppercase_rescue_dict_db, sekka_session_factory
):
    s = _session(sekka_session_factory, uppercase_rescue_dict_db)
    _設定(s, SandS=True, StickyShiftKey="semicolon")

    _押す(s, SEMICOLON)
    _押す(s, SPACE)
    _押す(s, KEYSYM["k"])
    _離す(s, SPACE)
    step = _観測(s)
    assert _preedit(step) == "K", f"; Space k が K 1つにならない: {_preedit(step)}"
    _打つ(s, "k")
    assert _preedit(_観測(s)) == "Kk", "sticky が消費されていない"


# --- held-out: 設定の変更（E15） -----------------------------------------------


@pytest.mark.e2e
def test_E15_キーを押している最中に設定が変わると押している状態とstickyを捨てる(
    uppercase_rescue_dict_db, sekka_session_factory
):
    s = _session(sekka_session_factory, uppercase_rescue_dict_db)
    _設定(s, SandS=True, StickyShiftKey="semicolon")

    _押す(s, SPACE)
    _観測(s)
    _設定(s, SandS=True)
    assert _離す(s, SPACE) is False, "設定の反映後の Space の離しは無視するはず"
    step = _観測(s)
    assert _確定列(step) == [] and _転送列(step) == []
    _打つ(s, "k")
    assert _preedit(_観測(s)) == "k"
    _メソッド(s, "Reset")

    _打つ(s, ";")
    _観測(s)
    set_config(s.conn, SEKKA_ADDON_URI, {"StickyShiftKey": ("s", "semicolon")})
    step = _観測(s)
    assert ";" not in "".join(_確定列(step)), f"設定の反映で sticky の ; が確定した: {_確定列(step)}"
    _打つ(s, "k")
    assert _preedit(_観測(s)) == "k", "設定の反映後も sticky が残っている"
