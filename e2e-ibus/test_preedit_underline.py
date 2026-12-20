"""SC4（SYNTHESIS の User rulings R2）: プリエディットの IBusText に下線の属性がちょうど1つ付く。

決定: 「プリエディットの IBusText には、全体（0 からプリエディットの文字（コードポイント）の数まで）に
下線（single）の IBusAttribute（`(sa{sv}uuuu)`）を1つ付ける。確定の IBusText と空のプリエディットは
属性なし」。属性は `(type, value, start_index, end_index)` の組で読み、下線は type 1・single は value 1。
各テストの後に、daemon のログに打ったローマ字と変換した語が無いこと（N2）も確かめる。
"""

import pytest

from ibus_helpers import CONTROL_MASK, KEYVAL_RETURN, keycode_of

pytestmark = pytest.mark.e2e_ibus

# 下線（IBUS_ATTR_TYPE_UNDERLINE = 1）の single（IBUS_ATTR_UNDERLINE_SINGLE = 1）。
_UNDERLINE = 1
_SINGLE = 1

# ログに出てはならない中身（打ったローマ字と、変換・確定した語）。
_SECRETS = ["kanj", "Kanji", "漢字"]


def _last_preedit_with_attrs(session):
    """最後に届いたプリエディットの事象と、その属性の列を返す。"""
    preedits = [e for e in session.events if e[0] == "preedit"]
    assert preedits, f"プリエディットが届いていない: {session.events}"
    assert len(session.preedit_attrs) == len(preedits), (
        f"属性の記録の数がプリエディットの事象の数と違う: {session.preedit_attrs} {preedits}"
    )
    return preedits[-1], session.preedit_attrs[-1]


def _press_ctrl_j(session):
    return session.tap(ord("j"), keycode_of(ord("j")), CONTROL_MASK)


def _assert_log_has_no_content(session):
    """N2: エンジンを含む daemon のログに、打鍵・プリエディット・確定の中身が無い。"""
    log = session.daemon_log.read_text(encoding="utf-8", errors="replace")
    leaked = [s for s in _SECRETS if s in log]
    assert leaked == [], f"ログに打鍵か変換の中身が出ている: {leaked}"


def test_打ったローマ字のプリエディットは0から文字数4まで下線が1つ(ibus_sekka):
    ibus_sekka.type_text("kanj")
    preedit, attrs = _last_preedit_with_attrs(ibus_sekka)
    assert preedit[1:] == ("kanj", 4, True)
    assert attrs == [(_UNDERLINE, _SINGLE, 0, 4)]

    _assert_log_has_no_content(ibus_sekka)


def test_CtrlJで変換したプリエディットは0から文字数2まで下線が1つ(ibus_sekka):
    ibus_sekka.type_text("Kanji")
    _press_ctrl_j(ibus_sekka)
    preedit, attrs = _last_preedit_with_attrs(ibus_sekka)
    assert preedit[1:] == ("漢字", 2, True)
    # 範囲はバイトの数（6）でなく文字の数（2）。
    assert attrs == [(_UNDERLINE, _SINGLE, 0, 2)]

    _assert_log_has_no_content(ibus_sekka)


def test_Enterで確定した後の空のプリエディットは属性なし(ibus_sekka):
    ibus_sekka.type_text("Kanji")
    _press_ctrl_j(ibus_sekka)
    ibus_sekka.clear_events()

    pressed = ibus_sekka.process_key(KEYVAL_RETURN, keycode_of(KEYVAL_RETURN), 0)
    assert pressed is False
    assert [e for e in ibus_sekka.events if e[0] == "commit"] == [("commit", "漢字")]
    preedit, attrs = _last_preedit_with_attrs(ibus_sekka)
    assert (preedit[1], preedit[3]) == ("", False)
    assert attrs == []

    _assert_log_has_no_content(ibus_sekka)
