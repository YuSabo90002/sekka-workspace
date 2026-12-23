"""単語登録（Ctrl-R、M031 の SC1・E3・E4・N1）: 隔離した ibus-daemon を通ったプリエディットと補助の文字（aux）を読む。

期待は fcitx5 版の E2E（`e2e/test_word_registration.py`）と `fcitx5-sekka/docs/usage.md` の単語登録の文から
写した。fcitx5 版の2つの表示（アプリの入力位置の client preedit と、パネルの preedit・auxUp）は、IBus では
次のように写る（INTENT の Constraints「登録の表示」、fcitx5 版がアプリにプリエディットが無いときに使う並び）。

- パネルの preedit（組み立て中の単語）→ `events` の `preedit`。今打っている区切り（`[区切りの始まり, カーソル)`）
  だけに下線（type 1・single）が付き、語のほかの部分には属性が無い。カーソルは文字（コードポイント）単位。
- client preedit の読みと auxUp のプロンプト → aux の `読み + " " + プロンプト`。トップの段は「せっか 登録 」、
  入れ子では libsekka のプロンプト（内側の段の読み＋「登録 」）が読みの後ろに付く（「せっか せき 登録 」）。
  fcitx5 版でアプリにプリエディットが無いときの auxUp（`test_入力位置のプリエディットに対応しないアプリでは
  読みと単語をまとめてポップアップに出す` の「せっか 登録 」）と同じ組み立て。
- 登録していないときの client preedit → `events` の `preedit`（全体に下線）。fcitx5 の空の auxUp は、IBus では
  隠れた aux で None。CommitString → `commit`。ForwardKey → `ProcessKeyEvent` の返答が偽（アプリへ渡す）。

E4（語を組み立てずに Enter、Esc・Ctrl-G・フォーカスの移動）: 何も確定も登録もされない。空の Enter は
fcitx5 版と同じく（libsekka の判断のまま）登録に留まり、続く Esc で登録の前の表示に戻る。Esc・Ctrl-G は
登録の前のプリエディットと aux に戻し、フォーカスの移動は何も確定せずに空の表示で終わる。

エンジンの再起動をまたいで登録が残ることはここでは確かめない（エンジンは SIGTERM・SIGINT でユーザー辞書を
保存して終わり（M032 T002）、残ることは `e2e-ibus/test_sigterm_save.py` が確かめる）。各テストの終わりに、エンジンを含む
daemon のログに打鍵・読み・語・プロンプトが無いこと（N1）を確かめる。
"""

from __future__ import annotations

from typing import List, Optional, Tuple

import pytest

from ibus_helpers import (
    CONTROL_MASK,
    KEYVAL_BACKSPACE,
    KEYVAL_ESCAPE,
    KEYVAL_RETURN,
    IBusSession,
    keycode_of,
)

pytestmark = pytest.mark.e2e_ibus

# fcitx5 版の `_REGISTRATION_DICT_SKK` と同じ見出し（石火・石の例）。
_REGISTRATION_DICT_SKK = """;; M031 の登録 E2E 専用。fcitx5 版の登録 E2E と同じ見出し。
せっか /赤化/
せき /石/席/
か /火/
いし /石/
"""

# 下線（IBUS_ATTR_TYPE_UNDERLINE = 1）の single（IBUS_ATTR_UNDERLINE_SINGLE = 1）。
_UNDERLINE = 1
_SINGLE = 1

#: ← の keyval と evdev の keycode。
_KEYVAL_LEFT = 0xFF51
_KEYCODE_LEFT = 105

# ログに出てはならない中身（打ったローマ字、読み・語・プロンプト・確定の文）。
_SECRETS = ["Seki", "Ishi", "せっか", "せき", "赤化", "石火", "登録", "か*く", "しら*べる", "かん*じ"]


@pytest.fixture()
def registration_session(ibus_sekka_factory, dict_from_skk) -> IBusSession:
    """登録の辞書をマスター辞書にした、エンジン Sekka を選んだ IBusSession。"""
    return ibus_sekka_factory(dict_from_skk("registration", _REGISTRATION_DICT_SKK))


# --- 打鍵と観測 ---------------------------------------------------------------


def _打つ(session: IBusSession, keyval: int, state: int = 0, keycode: Optional[int] = None) -> bool:
    """記録を空にしてから1キーの押しと離しを送り、押しの返答を返す。"""
    session.clear_events()
    pressed, _released = session.tap(keyval, keycode if keycode is not None else keycode_of(keyval), state)
    return pressed


def _ctrl(session: IBusSession, letter: str) -> bool:
    """Ctrl と英小文字1つを打つ。"""
    return _打つ(session, ord(letter), CONTROL_MASK)


def _文字列を打つ(session: IBusSession, text: str) -> None:
    """記録を空にしてから英字を1文字ずつ打つ。どの押しも食べられる。"""
    session.clear_events()
    replies = session.type_text(text)
    assert all(replies), f"{text} の打鍵がすべて食べられていない: {replies}"


def _確定(session: IBusSession) -> List[str]:
    return [e[1] for e in session.events if e[0] == "commit"]


def _送り返し(session: IBusSession) -> List[tuple]:
    return [e for e in session.events if e[0] == "forward"]


def _プリエディット(session: IBusSession) -> Tuple[str, int, bool, List[Tuple[int, int, int, int]]]:
    """最後に届いたプリエディットの `(文, カーソル, visible, 属性の列)`。"""
    preedits = [e for e in session.events if e[0] == "preedit"]
    assert preedits, f"プリエディットが届いていない: {session.events}"
    assert len(session.preedit_attrs) == len(preedits)
    _kind, text, cursor, visible = preedits[-1]
    return text, cursor, visible, session.preedit_attrs[-1]


def _語(session: IBusSession) -> str:
    return _プリエディット(session)[0]


def _下線(start: int, end: int) -> List[Tuple[int, int, int, int]]:
    return [(_UNDERLINE, _SINGLE, start, end)]


def _候補(session: IBusSession) -> Tuple[str, ...]:
    table = session.lookup_state()
    return table.candidates if table is not None else ()


def _何も出ない(session: IBusSession, what: str) -> None:
    assert _確定(session) == [], f"{what}: 確定してはいけない: {_確定(session)}"
    assert _送り返し(session) == [], f"{what}: キーを送り返してはいけない: {_送り返し(session)}"


def _第1候補(session: IBusSession, romaji: str) -> str:
    """`romaji` を打って Ctrl-J を押し、第1候補（プリエディット）を返す（表示はそのまま）。"""
    _文字列を打つ(session, romaji)
    assert _ctrl(session, "j")
    return _語(session)


def _登録を始める(session: IBusSession, romaji: str = "Sekka") -> Tuple[tuple, Optional[str]]:
    """`romaji C-j` の後の `(プリエディット, aux)` を控えてから `C-r` で登録に入り、控えを返す。"""
    _文字列を打つ(session, romaji)
    assert _ctrl(session, "j")
    before = (_プリエディット(session), session.aux_state())
    assert _ctrl(session, "r")
    _何も出ない(session, "C-r")
    return before


def _ログに中身が無い(session: IBusSession) -> None:
    """N1: エンジンを含む daemon のログに、打鍵・読み・語・プロンプト・確定の中身が無い。"""
    log = session.daemon_log.read_text(encoding="utf-8", errors="replace")
    leaked = [s for s in _SECRETS if s in log]
    assert leaked == [], f"ログに入力の中身が出ている: {leaked}"


# --- テスト -------------------------------------------------------------------


def test_石火を登録してアプリへ確定し次の変換で第1候補になる(registration_session):
    """打鍵列: `S e k k a C-j C-r S e k i C-j K a C-j Enter`、続けて `S e k k a C-j C-j`。

    C-r で語が空のプリエディット（隠れる）と aux「せっか 登録 」になり、組み立て中の語がプリエディットに出る。
    Enter の前までは何も確定も送り返しもせず、Enter で「石火」だけが1回確定する（返答は真）。次の変換で
    「石火」が第1候補になり、候補表に「赤化」も残る。
    """
    s = registration_session
    _文字列を打つ(s, "Sekka")
    assert _ctrl(s, "j")
    assert _語(s) == "赤化"

    assert _ctrl(s, "r")
    _何も出ない(s, "C-r")
    assert _プリエディット(s) == ("", 0, False, [])
    assert s.aux_state() == "せっか 登録 "
    assert s.lookup_state() is None

    _文字列を打つ(s, "Seki")
    _何も出ない(s, "Seki")
    assert _ctrl(s, "j")
    _何も出ない(s, "Seki C-j")
    assert _プリエディット(s) == ("石", 1, True, _下線(0, 1))
    assert s.aux_state() == "せっか 登録 "

    _文字列を打つ(s, "Ka")
    _何も出ない(s, "Ka")
    assert _語(s) == "石Ka"
    assert _ctrl(s, "j")
    _何も出ない(s, "Ka C-j")
    assert _語(s) == "石火"

    assert _打つ(s, KEYVAL_RETURN) is True
    assert _確定(s) == ["石火"]
    assert _送り返し(s) == []
    assert _プリエディット(s)[0] == ""
    assert s.aux_state() is None

    _文字列を打つ(s, "Sekka")
    assert _ctrl(s, "j")
    assert _語(s) == "石火"
    assert _ctrl(s, "j")
    candidates = _候補(s)
    assert candidates[:1] == ("石火",), f"実測の候補: {candidates}"
    assert "赤化" in candidates
    _ログに中身が無い(s)


@pytest.mark.parametrize(
    "keyval, state",
    [(KEYVAL_ESCAPE, 0), (ord("g"), CONTROL_MASK)],
    ids=["Esc", "Ctrl-G"],
)
def test_M031_E4_EscとCtrlGの取消は登録の前の表示に戻り何も確定も登録もしない(registration_session, keyval, state):
    """打鍵列: `S e k k a C-j C-r S e k i C-j K a` の後に Esc か Ctrl-G。

    プリエディット（赤化、全体に下線）と aux が C-r の前と同じに戻り、何も確定も送り返しもしない。
    続く Enter は外側の第1候補の表示を今までどおり確定してアプリへ渡し、次の変換の第1候補は赤化のまま。
    """
    s = registration_session
    before = _登録を始める(s)
    assert before[0] == ("赤化", 2, True, _下線(0, 2))

    _文字列を打つ(s, "Seki")
    assert _ctrl(s, "j")
    _文字列を打つ(s, "Ka")
    assert _語(s) == "石Ka"

    assert _打つ(s, keyval, state) is True
    _何も出ない(s, "取消")
    assert (_プリエディット(s), s.aux_state()) == before

    assert _打つ(s, KEYVAL_RETURN) is False
    assert _確定(s) == ["赤化"]

    assert _第1候補(s, "Sekka") == "赤化"
    _ログに中身が無い(s)


def test_M031_E4_語を組み立てずにEnterしても何も確定も登録もせず登録に留まる(registration_session):
    """打鍵列: `S e k k a C-j C-r Enter Esc`、続けて `S e k k a C-j`。

    語が空のままの Enter は食べられるだけで、何も確定・送り返し・登録をせず、登録に留まる（プリエディットは
    空、aux は「せっか 登録 」のまま。fcitx5 版の `test_単語欄が空のEnterは何もしない` と同じ）。続く Esc で
    C-r の前のプリエディットと aux に戻り、次の変換の第1候補は赤化のまま。
    """
    s = registration_session
    before = _登録を始める(s)

    assert _打つ(s, KEYVAL_RETURN) is True
    _何も出ない(s, "空の Enter")
    assert _プリエディット(s)[:3] == ("", 0, False)
    assert s.aux_state() == "せっか 登録 "

    assert _打つ(s, KEYVAL_ESCAPE) is True
    _何も出ない(s, "Esc")
    assert (_プリエディット(s), s.aux_state()) == before

    assert _打つ(s, KEYVAL_RETURN) is False
    assert _確定(s) == ["赤化"]
    assert _第1候補(s, "Sekka") == "赤化"
    _ログに中身が無い(s)


def test_M031_E4_登録中のフォーカスの移動は何も出さずに終わり登録もしない(registration_session):
    """打鍵列: `S e k k a C-j C-r S e k i C-j K a` の後に FocusOut、FocusIn。

    FocusOut で何も確定も送り返しもせず、プリエディットと aux は空で終わる。戻った後のふつうの変換の
    第1候補は赤化のままで（何も登録されていない）、もう一度の C-r で登録も使える。
    """
    s = registration_session
    _登録を始める(s)
    _文字列を打つ(s, "Seki")
    assert _ctrl(s, "j")
    _文字列を打つ(s, "Ka")
    assert _語(s) == "石Ka"

    s.clear_events()
    s.focus_out()
    _何も出ない(s, "FocusOut")
    preedits = [e for e in s.events if e[0] == "preedit"]
    assert preedits, f"FocusOut でプリエディットが届いていない: {s.events}"
    assert all(text == "" for _k, text, _c, _v in preedits), f"実測: {preedits}"
    assert s.aux_state() is None

    s.focus_in()
    _文字列を打つ(s, "Sekka")
    assert _ctrl(s, "j")
    assert _語(s) == "赤化"
    assert _ctrl(s, "r")
    assert s.aux_state() == "せっか 登録 "
    assert _打つ(s, KEYVAL_ESCAPE) is True
    assert _語(s) == "赤化"
    _ログに中身が無い(s)


def test_登録中の候補ウィンドウは同時に出てEscはウィンドウだけを閉じる(registration_session):
    """打鍵列: `S e k k a C-j C-r S e k i C-j C-j Esc Esc`。

    登録中の内側の候補ウィンドウは aux「せっか 登録 」と同時に候補表に出る（石・席）。1回目の Esc は
    候補表だけを閉じて登録に留まり（語は石）、2回目の Esc で登録の前（赤化）に戻る。
    """
    s = registration_session
    before = _登録を始める(s)
    _文字列を打つ(s, "Seki")
    assert _ctrl(s, "j")
    assert _ctrl(s, "j")
    candidates = _候補(s)
    assert candidates[:1] == ("石",) and "席" in candidates, f"実測: {candidates}"
    assert s.aux_state() == "せっか 登録 "

    assert _打つ(s, KEYVAL_ESCAPE) is True
    _何も出ない(s, "1回目の Esc")
    assert s.lookup_state() is None
    assert s.aux_state() == "せっか 登録 "
    assert _語(s) == "石"

    assert _打つ(s, KEYVAL_ESCAPE) is True
    _何も出ない(s, "2回目の Esc")
    assert (_プリエディット(s), s.aux_state()) == before
    _ログに中身が無い(s)


def test_M031_E3_送り仮名付きの登録は読みが星印付きで語幹を登録する(registration_session):
    """打鍵列: `K a K u C-j C-r I s h i C-j k u C-j Enter`、続けて `K a K i C-j Enter`。

    fcitx5 版の `test_送り仮名つきの入力では語幹を登録し同じ子音の活用で第1候補になる` と同じ: 読みは
    「か*く」で aux は「か*く 登録 」。アプリへは「石く」が1回確定し、同じ子音の `KaKi` は「石き」が第1候補。
    """
    s = registration_session
    _登録を始める(s, "KaKu")
    assert s.aux_state() == "か*く 登録 "

    _文字列を打つ(s, "Ishi")
    assert _ctrl(s, "j")
    _文字列を打つ(s, "ku")
    assert _ctrl(s, "j")
    _何も出ない(s, "内側の変換")
    assert s.aux_state() == "か*く 登録 "

    assert _打つ(s, KEYVAL_RETURN) is True
    assert _確定(s) == ["石く"]
    assert _送り返し(s) == []

    _文字列を打つ(s, "KaKi")
    assert _ctrl(s, "j")
    assert _語(s) == "石き"
    assert _打つ(s, KEYVAL_RETURN) is False
    assert _確定(s) == ["石き"]
    _ログに中身が無い(s)


@pytest.mark.parametrize(
    "romaji, reading",
    [("ShiraBeru", "しら*べる"), ("kanJi", "かん*じ")],
    ids=["ShiraBeru", "kanJi"],
)
def test_M031_E3_フル辞書の送り仮名付きの変換から入った登録の読みは星印付き(
    ibus_sekka_factory, fulldict_db, romaji, reading
):
    """`fcitx5-sekka/docs/usage.md` の `ShiraBeru`・`kanJi`: Ctrl-J の後の Ctrl-R で登録に入り、aux は
    語幹と送り仮名を `*` でつないだ読み＋「 登録 」。Esc で登録の前の表示に戻る。"""
    s = ibus_sekka_factory(fulldict_db)
    before = _登録を始める(s, romaji)
    assert s.aux_state() == f"{reading} 登録 "
    assert _プリエディット(s) == ("", 0, False, [])
    assert _打つ(s, KEYVAL_ESCAPE) is True
    _何も出ない(s, "Esc")
    assert (_プリエディット(s), s.aux_state()) == before


def test_M031_E3_再帰登録で石を登録してから石火を登録する(registration_session):
    """打鍵列: `S e k k a C-j C-r S e k i C-j C-r I s h i C-j Enter K a C-j Enter`、続けて `S e k k a C-j`。

    2段目の C-r で aux は読み「せっか」に libsekka のプロンプト「せき 登録 」が付いた「せっか せき 登録 」、
    語は空になる。内側の Enter は何も確定せず外側の段に戻り（aux「せっか 登録 」、語は石）、外側の Enter で
    「石火」だけが確定する。次の変換で「石火」が第1候補。
    """
    s = registration_session
    _登録を始める(s)
    _文字列を打つ(s, "Seki")
    assert _ctrl(s, "j")
    assert _語(s) == "石"

    assert _ctrl(s, "r")
    _何も出ない(s, "2段目の C-r")
    assert s.aux_state() == "せっか せき 登録 "
    assert _プリエディット(s) == ("", 0, False, [])

    _文字列を打つ(s, "Ishi")
    assert _ctrl(s, "j")
    assert _語(s) == "石"
    assert s.aux_state() == "せっか せき 登録 "

    assert _打つ(s, KEYVAL_RETURN) is True
    _何も出ない(s, "内側の Enter")
    assert s.aux_state() == "せっか 登録 "
    assert _語(s) == "石"

    _文字列を打つ(s, "Ka")
    assert _ctrl(s, "j")
    assert _語(s) == "石火"

    assert _打つ(s, KEYVAL_RETURN) is True
    assert _確定(s) == ["石火"]
    assert _送り返し(s) == []

    _文字列を打つ(s, "Sekka")
    assert _ctrl(s, "j")
    assert _語(s) == "石火"
    _ログに中身が無い(s)


def test_M031_E3_再帰登録の内側の取消は外側のCtrlRの直前に戻る(registration_session):
    """打鍵列: `S e k k a C-j C-r S e k i C-j C-r I s h i Esc Esc`。

    内側の段の Esc はその段だけを取り消し、外側の C-r の直前（語は石、aux「せっか 登録 」）に戻る。
    2回目の Esc で登録の前（赤化）に戻る。どこでも何も確定・送り返しをしない。
    """
    s = registration_session
    before = _登録を始める(s)
    _文字列を打つ(s, "Seki")
    assert _ctrl(s, "j")
    outer = (_プリエディット(s), s.aux_state())
    assert outer == (("石", 1, True, _下線(0, 1)), "せっか 登録 ")

    assert _ctrl(s, "r")
    assert s.aux_state() == "せっか せき 登録 "
    _文字列を打つ(s, "Ishi")
    _何も出ない(s, "Ishi")

    assert _打つ(s, KEYVAL_ESCAPE) is True
    _何も出ない(s, "内側の Esc")
    assert s.aux_state() == "せっか 登録 "
    assert _語(s) == "石"

    assert _打つ(s, KEYVAL_ESCAPE) is True
    _何も出ない(s, "外側の Esc")
    assert (_プリエディット(s), s.aux_state()) == before
    _ログに中身が無い(s)


def test_登録中の単語は打っている途中と変換中の部分だけに下線が付く(registration_session):
    """打鍵列: `S e k k a C-j C-r S e k i C-j B i C-j Left Left K a`。

    fcitx5 版と同じく、組み立て中の語のうち、いちばん内側の段が打っている途中か変換中の部分だけに
    下線が付き、組み立て済みの部分には付かない。範囲とカーソルは文字単位。
    """
    s = registration_session
    _登録を始める(s)

    _文字列を打つ(s, "Seki")
    assert _プリエディット(s) == ("Seki", 4, True, _下線(0, 4))

    assert _ctrl(s, "j")
    assert _プリエディット(s) == ("石", 1, True, _下線(0, 1))

    _文字列を打つ(s, "Bi")
    assert _プリエディット(s) == ("石Bi", 3, True, _下線(1, 3))

    assert _ctrl(s, "j")
    assert _プリエディット(s) == ("石火", 2, True, _下線(1, 2))

    # ← で「火」を語に入れてからカーソルが動き、打っている途中の部分は無い。
    assert _打つ(s, _KEYVAL_LEFT, keycode=_KEYCODE_LEFT) is True
    assert _打つ(s, _KEYVAL_LEFT, keycode=_KEYCODE_LEFT) is True
    _何も出ない(s, "Left")
    assert _プリエディット(s) == ("石火", 0, True, [])

    _文字列を打つ(s, "Ka")
    assert _プリエディット(s) == ("Ka石火", 2, True, _下線(0, 2))
    assert s.aux_state() == "せっか 登録 "
    _ログに中身が無い(s)


def test_登録中のBackSpaceは打ちかけを消してから語の末尾を消す(registration_session):
    """打鍵列: `S e k k a C-j C-r S e k i C-j K a BackSpace BackSpace BackSpace`。

    打ちかけの `Ka` を1文字ずつ消し（下線は残りの打ちかけだけ）、内側が空になると語の末尾（石）を消す。
    """
    s = registration_session
    _登録を始める(s)
    _文字列を打つ(s, "Seki")
    assert _ctrl(s, "j")
    _文字列を打つ(s, "Ka")
    assert _プリエディット(s) == ("石Ka", 3, True, _下線(1, 3))

    assert _打つ(s, KEYVAL_BACKSPACE) is True
    assert _プリエディット(s) == ("石K", 2, True, _下線(1, 2))
    assert _打つ(s, KEYVAL_BACKSPACE) is True
    assert _プリエディット(s) == ("石", 1, True, [])
    assert _打つ(s, KEYVAL_BACKSPACE) is True
    _何も出ない(s, "BackSpace")
    assert _プリエディット(s)[:3] == ("", 0, False)
    assert s.aux_state() == "せっか 登録 "
    _ログに中身が無い(s)
