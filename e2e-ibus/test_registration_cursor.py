"""単語登録中のカーソル（M031 の SC1）: 隔離した ibus-daemon を通ったプリエディットのカーソルと下線を読む。

期待は fcitx5 版の E2E（`e2e/test_registration_cursor.py`）から写した。fcitx5 版のポップアップの単語と
カーソル（UTF-8 のバイト位置）は、IBus ではプリエディットの文と cursor_pos（文字＝コードポイントの数）に
写る。下線は今打っている区切り（`[区切りの始まり, カーソル)`）だけで、何も打っていなければ属性なし。
fcitx5 版の ForwardKey（登録していないときのカーソルキー）は、IBus では `ProcessKeyEvent` の返答が偽
（アプリへ渡す）に写る。

`+`・`#` は GTK と同じく Shift を付けた keyval と keycode で打つ。←・→・Home・End・Delete（テンキーを
含む）の keycode は evdev の値。
"""

from __future__ import annotations

from typing import List, Optional, Tuple

import pytest

from ibus_helpers import (
    CONTROL_MASK,
    KEYVAL_BACKSPACE,
    KEYVAL_ESCAPE,
    KEYVAL_RETURN,
    SHIFT_MASK,
    IBusSession,
    keycode_of,
)

pytestmark = pytest.mark.e2e_ibus

# fcitx5 版の `_CURSOR_DICT_SKK` と同じ見出し（石火・石の例と、多バイト文字の語）。
_CURSOR_DICT_SKK = """;; M031 の登録カーソル E2E 専用。fcitx5 版と同じ見出し。
せっか /赤化/
せき /石/席/
か /火/
いし /石/
にほんご /日本語/
かな /かな/
きごう /＃/
えがお /😀/
"""

# (keyval, evdev の keycode, 名前)
KEY_LEFT = (0xFF51, 105, "Left")
KEY_RIGHT = (0xFF53, 106, "Right")
KEY_HOME = (0xFF50, 102, "Home")
KEY_END = (0xFF57, 107, "End")
KEY_DELETE = (0xFFFF, 111, "Delete")
KEY_KP_LEFT = (0xFF96, 75, "KP_Left")
KEY_KP_RIGHT = (0xFF98, 77, "KP_Right")
KEY_KP_HOME = (0xFF95, 71, "KP_Home")
KEY_KP_END = (0xFF9C, 79, "KP_End")
KEY_KP_DELETE = (0xFF9F, 83, "KP_Delete")
KEY_BACKSPACE = (KEYVAL_BACKSPACE, keycode_of(KEYVAL_BACKSPACE), "BackSpace")
#: `+`（Shift と `=` の keycode 13）・`#`（Shift と `3` の keycode 4）。
KEY_PLUS = (ord("+"), 13, "+")
KEY_HASH = (ord("#"), 4, "#")

#: 登録中にカーソルを動かす・消すキー（修飾なし）。
_カーソルキー = [KEY_LEFT, KEY_RIGHT, KEY_HOME, KEY_END, KEY_DELETE]

_UNDERLINE = 1
_SINGLE = 1


@pytest.fixture()
def cursor_session(ibus_sekka_factory, dict_from_skk) -> IBusSession:
    """カーソルの辞書をマスター辞書にした、エンジン Sekka を選んだ IBusSession。"""
    return ibus_sekka_factory(dict_from_skk("registration-cursor", _CURSOR_DICT_SKK))


def _押す(session: IBusSession, key: Tuple[int, int, str]) -> bool:
    """記録を空にしてから `key` の押しと離しを送り、押しの返答を返す。`+`・`#` は Shift を付ける。"""
    keyval, keycode, _name = key
    state = SHIFT_MASK if key in (KEY_PLUS, KEY_HASH) else 0
    session.clear_events()
    pressed, _released = session.tap(keyval, keycode, state)
    return pressed


def _ctrl(session: IBusSession, letter: str) -> bool:
    session.clear_events()
    pressed, _released = session.tap(ord(letter), keycode_of(ord(letter)), CONTROL_MASK)
    return pressed


def _文字列を打つ(session: IBusSession, text: str) -> None:
    session.clear_events()
    replies = session.type_text(text)
    assert all(replies), f"{text} の打鍵がすべて食べられていない: {replies}"


def _確定(session: IBusSession) -> List[str]:
    return [e[1] for e in session.events if e[0] == "commit"]


def _何も出ない(session: IBusSession, what: str) -> None:
    assert _確定(session) == [], f"{what}: 確定してはいけない: {_確定(session)}"
    forwards = [e for e in session.events if e[0] == "forward"]
    assert forwards == [], f"{what}: キーを送り返してはいけない: {forwards}"


def _プリエディット(session: IBusSession) -> Tuple[str, int, List[Tuple[int, int, int, int]]]:
    """最後に届いたプリエディットの `(文, カーソル, 属性の列)`。"""
    preedits = [e for e in session.events if e[0] == "preedit"]
    assert preedits, f"プリエディットが届いていない: {session.events}"
    _kind, text, cursor, _visible = preedits[-1]
    return text, cursor, session.preedit_attrs[-1]


def _キーを打って語とカーソルを確かめる(
    session: IBusSession, key: Tuple[int, int, str], word: str, cursor: int, what: str
) -> None:
    """1キーを打ち、食べられてアプリへ何も出ず、語とカーソル（文字単位）が期待どおりで、打っている途中の
    部分が無いので下線も無いことを確かめる。"""
    assert _押す(session, key) is True, what
    _何も出ない(session, what)
    assert _プリエディット(session) == (word, cursor, []), f"{what}: 実測: {_プリエディット(session)}"


def _登録を始める(session: IBusSession) -> Tuple[tuple, Optional[str]]:
    """`S e k k a C-j C-r` で読み「せっか」の登録を始め、C-r の前の `(プリエディット, aux)` を返す。"""
    _文字列を打つ(session, "Sekka")
    assert _ctrl(session, "j")
    before = (_プリエディット(session), session.aux_state())
    assert _ctrl(session, "r")
    _何も出ない(session, "C-r")
    assert _プリエディット(session) == ("", 0, [])
    assert session.aux_state() == "せっか 登録 "
    return before


def _変換して語に入れる(session: IBusSession, romaji: str, word: str, cursor: int) -> None:
    """`romaji C-j + BackSpace`: `+` が変換の結果をカーソルの位置へ確定させ、BackSpace がその `+` を消す。"""
    _文字列を打つ(session, romaji)
    assert _ctrl(session, "j")
    _何も出ない(session, f"{romaji} C-j")
    assert _押す(session, KEY_PLUS)
    _何も出ない(session, f"{romaji} C-j +")
    _キーを打って語とカーソルを確かめる(session, KEY_BACKSPACE, word, cursor, f"{romaji} C-j + BackSpace")


def test_登録中の矢印とHomeEndでカーソルが動き入力と削除はカーソルの位置で行う(cursor_session):
    """打鍵列 `S e k k a C-j C-r K a C-j + BS Left Right Home S e k i C-j + End BS Left Left Delete Right Home # # BS
    Delete`。← と → は1文字ずつ、Home と End は先頭と末尾へ動く。打ったローマ字と変換の結果、印字可能文字は
    カーソルの位置に入り、カーソルはその後ろに移る。どのキーもアプリへは何も出さない。"""
    s = cursor_session
    _登録を始める(s)

    _変換して語に入れる(s, "Ka", "火", 1)
    _キーを打って語とカーソルを確かめる(s, KEY_LEFT, "火", 0, "Left")
    _キーを打って語とカーソルを確かめる(s, KEY_RIGHT, "火", 1, "Right")
    _キーを打って語とカーソルを確かめる(s, KEY_HOME, "火", 0, "Home")

    # 打ちかけのローマ字はカーソルの位置に出て、カーソルはその後ろ、下線はその4文字だけ。
    _文字列を打つ(s, "Seki")
    _何も出ない(s, "Seki")
    assert _プリエディット(s) == ("Seki火", 4, [(_UNDERLINE, _SINGLE, 0, 4)])

    # 変換の候補もカーソルの位置に出る。
    assert _ctrl(s, "j")
    _何も出ない(s, "Seki C-j")
    assert _プリエディット(s) == ("石火", 1, [(_UNDERLINE, _SINGLE, 0, 1)])

    _キーを打って語とカーソルを確かめる(s, KEY_PLUS, "石+火", 2, "+")
    _キーを打って語とカーソルを確かめる(s, KEY_END, "石+火", 3, "End")
    _キーを打って語とカーソルを確かめる(s, KEY_BACKSPACE, "石+", 2, "末尾のBackSpace")
    _キーを打って語とカーソルを確かめる(s, KEY_LEFT, "石+", 1, "Left")
    _キーを打って語とカーソルを確かめる(s, KEY_LEFT, "石+", 0, "Left")
    _キーを打って語とカーソルを確かめる(s, KEY_DELETE, "+", 0, "先頭のDelete")
    _キーを打って語とカーソルを確かめる(s, KEY_RIGHT, "+", 1, "Right")

    _キーを打って語とカーソルを確かめる(s, KEY_HOME, "+", 0, "Home")
    _キーを打って語とカーソルを確かめる(s, KEY_HASH, "#+", 1, "#")
    _キーを打って語とカーソルを確かめる(s, KEY_HASH, "##+", 2, "#")
    _キーを打って語とカーソルを確かめる(s, KEY_BACKSPACE, "#+", 1, "途中のBackSpace")
    _キーを打って語とカーソルを確かめる(s, KEY_DELETE, "#", 1, "途中のDelete")


def test_登録中の語の端と空の語ではカーソルキーが何も変えない(cursor_session):
    """空の語での ←/→/Home/End/Delete/BackSpace、末尾での →・Delete・End のくり返し、先頭での ←・BackSpace・
    Home のくり返しは、語もカーソルも変えず、アプリへ何も出さない。aux の読みも変わらない。"""
    s = cursor_session
    _登録を始める(s)

    for key in _カーソルキー + [KEY_BACKSPACE]:
        assert _押す(s, key) is True, key[2]
        _何も出ない(s, f"空の語で{key[2]}")
        assert _プリエディット(s) == ("", 0, []), f"空の語で{key[2]}"

    _変換して語に入れる(s, "Seki", "石", 1)
    _キーを打って語とカーソルを確かめる(s, KEY_PLUS, "石+", 2, "+")

    for key, what in [
        (KEY_RIGHT, "末尾のRight"),
        (KEY_DELETE, "末尾のDelete"),
        (KEY_END, "末尾のEnd"),
        (KEY_END, "End のくり返し"),
    ]:
        _キーを打って語とカーソルを確かめる(s, key, "石+", 2, what)

    _キーを打って語とカーソルを確かめる(s, KEY_HOME, "石+", 0, "Home")

    for key, what in [
        (KEY_HOME, "Home のくり返し"),
        (KEY_LEFT, "先頭のLeft"),
        (KEY_BACKSPACE, "先頭のBackSpace"),
    ]:
        _キーを打って語とカーソルを確かめる(s, key, "石+", 0, what)

    assert s.aux_state() == "せっか 登録 "


#: 打ちかけ・変換の表示・候補の選択中に押すカーソルキー（テンキーを含む）と、その後の (語, カーソル)。
#: fcitx5 版の `_確定してから動く期待値` のバイト位置を文字の数に直した値。
_確定してから動く期待値 = [
    (KEY_LEFT, [("+Ka#", 2), ("+K石a#", 2), ("+K石石a#", 2)]),
    (KEY_KP_LEFT, [("+Ka#", 2), ("+K石a#", 2), ("+K石石a#", 2)]),
    (KEY_RIGHT, [("+Ka#", 4), ("+Ka#石", 5), ("+Ka#石石", 6)]),
    (KEY_KP_RIGHT, [("+Ka#", 4), ("+Ka#石", 5), ("+Ka#石石", 6)]),
    (KEY_HOME, [("+Ka#", 0), ("石+Ka#", 0), ("石石+Ka#", 0)]),
    (KEY_KP_HOME, [("+Ka#", 0), ("石+Ka#", 0), ("石石+Ka#", 0)]),
    (KEY_END, [("+Ka#", 4), ("+Ka#石", 5), ("+Ka#石石", 6)]),
    (KEY_KP_END, [("+Ka#", 4), ("+Ka#石", 5), ("+Ka#石石", 6)]),
    (KEY_DELETE, [("+Ka", 3), ("+Ka石", 4), ("+Ka石石", 5)]),
    (KEY_KP_DELETE, [("+Ka", 3), ("+Ka石", 4), ("+Ka石石", 5)]),
]


@pytest.mark.parametrize(
    "key, expected",
    _確定してから動く期待値,
    ids=[key[2] for key, _e in _確定してから動く期待値],
)
def test_登録中の打ちかけや変換中のカーソルキーは先に確定してから動く(cursor_session, key, expected):
    """語 `+#` の途中（カーソル1）で、ローマ字の打ちかけ（`K a`）・変換の表示（`S e k i C-j` の石）・候補の
    選択中（`S e k i C-j C-j` で開いた候補表の石）のそれぞれでカーソルキーを押す。まず次の字を打ったときと
    同じものがカーソルの位置に確定し、続けてそのキーが動く。アプリへは何も出ず、最後の Enter で見えている
    語どおりに確定する。"""
    s = cursor_session
    _登録を始める(s)

    _キーを打って語とカーソルを確かめる(s, KEY_PLUS, "+", 1, "+")
    _キーを打って語とカーソルを確かめる(s, KEY_HASH, "+#", 2, "#")
    _キーを打って語とカーソルを確かめる(s, KEY_LEFT, "+#", 1, "Left")

    _文字列を打つ(s, "Ka")
    _何も出ない(s, "Ka")
    assert _プリエディット(s) == ("+Ka#", 3, [(_UNDERLINE, _SINGLE, 1, 3)])
    word, cursor = expected[0]
    _キーを打って語とカーソルを確かめる(s, key, word, cursor, f"打ちかけ中の{key[2]}")

    _文字列を打つ(s, "Seki")
    assert _ctrl(s, "j")
    _何も出ない(s, "Seki C-j")
    word, cursor = expected[1]
    _キーを打って語とカーソルを確かめる(s, key, word, cursor, f"変換の表示中の{key[2]}")

    _文字列を打つ(s, "Seki")
    assert _ctrl(s, "j")
    assert _ctrl(s, "j")
    table = s.lookup_state()
    assert table is not None and table.candidates[:2] == ("石", "席"), f"実測: {table}"
    assert table.cursor_pos == 0
    assert s.aux_state() == "せっか 登録 "
    word, cursor = expected[2]
    _キーを打って語とカーソルを確かめる(s, key, word, cursor, f"候補の選択中の{key[2]}")
    assert s.lookup_state() is None, f"{key[2]}: 候補表は閉じているはず"
    assert s.aux_state() == "せっか 登録 ", "登録は続いているはず"

    s.clear_events()
    assert s.key(KEYVAL_RETURN) is True
    assert _確定(s) == [word]


def test_フル辞書で語を変換してから左で手前に戻り日本を入れると日本語が登録される(ibus_sekka_factory, fulldict_db):
    """読み「せっか」の登録中に `G o C-j`（語）`Left` `N i h o n C-j`（日本）`Enter`。← で「語」が確定して
    カーソルがその手前に動き、「日本」がそこに入って「日本語」が登録・確定され、次の `S e k k a C-j` で
    第1候補になる。"""
    s = ibus_sekka_factory(fulldict_db)
    _登録を始める(s)

    _文字列を打つ(s, "Go")
    assert _ctrl(s, "j")
    _何も出ない(s, "Go C-j")
    assert _プリエディット(s)[:2] == ("語", 1)

    _キーを打って語とカーソルを確かめる(s, KEY_LEFT, "語", 0, "Left")

    _文字列を打つ(s, "Nihon")
    assert _ctrl(s, "j")
    _何も出ない(s, "Nihon C-j")
    assert _プリエディット(s) == ("日本語", 2, [(_UNDERLINE, _SINGLE, 0, 2)])

    s.clear_events()
    assert s.key(KEYVAL_RETURN) is True
    assert _確定(s) == ["日本語"]

    _文字列を打つ(s, "Sekka")
    assert _ctrl(s, "j")
    assert _プリエディット(s)[0] == "日本語"


@pytest.mark.parametrize(
    "keyval, state",
    [(KEYVAL_ESCAPE, 0), (ord("g"), CONTROL_MASK)],
    ids=["Esc", "Ctrl-G"],
)
def test_カーソルを動かしたあとの取り消しは登録の前の表示に戻る(cursor_session, keyval, state):
    """カーソルを動かして途中に入れたあとでも、Esc・Ctrl-G で登録をやめると、何も確定せず登録の前の
    プリエディット（赤化）と aux に戻る。"""
    s = cursor_session
    before = _登録を始める(s)

    _変換して語に入れる(s, "Ka", "火", 1)
    _キーを打って語とカーソルを確かめる(s, KEY_LEFT, "火", 0, "Left")
    _キーを打って語とカーソルを確かめる(s, KEY_PLUS, "+火", 1, "+")

    s.clear_events()
    pressed, _released = s.tap(keyval, keycode_of(keyval), state)
    assert pressed is True
    _何も出ない(s, "取り消し")
    assert (_プリエディット(s), s.aux_state()) == before
    assert before[0][0] == "赤化"


def test_再帰登録で内側の語が外側の段のカーソルの位置に入る(cursor_session):
    """打鍵列 `S e k k a C-j C-r K a C-j + BS Home S e k i C-j C-r I s h i C-j Enter Enter`。内側の段は自分の
    カーソル（0から）を持ち、内側で登録を終えた「石」は外側の段のカーソルの位置に入って、外側のカーソルは
    その後ろに移る。外側の Enter で「石火」だけが確定する。"""
    s = cursor_session
    _登録を始める(s)

    _変換して語に入れる(s, "Ka", "火", 1)
    _キーを打って語とカーソルを確かめる(s, KEY_HOME, "火", 0, "Home")

    _文字列を打つ(s, "Seki")
    assert _ctrl(s, "j")
    assert _ctrl(s, "r")
    _何も出ない(s, "2段目の C-r")
    assert s.aux_state() == "せっか せき 登録 "
    assert _プリエディット(s) == ("", 0, [])

    _文字列を打つ(s, "Ishi")
    assert _ctrl(s, "j")
    assert _プリエディット(s)[0] == "石"

    s.clear_events()
    assert s.key(KEYVAL_RETURN) is True
    _何も出ない(s, "内側の Enter")
    assert s.aux_state() == "せっか 登録 "
    assert _プリエディット(s) == ("石火", 1, [])

    s.clear_events()
    assert s.key(KEYVAL_RETURN) is True
    assert _確定(s) == ["石火"]


def test_多バイト文字を混ぜた語でカーソルと文が崩れない(cursor_session):
    """カーソルは Unicode のコードポイント単位で動き、cursor_pos はその位置までの文字の数。漢字・かな・
    全角記号（＃）・絵文字（😀、UTF-8 で4バイト）を混ぜた語で、移動・挿入・BackSpace・Delete の後の文と
    カーソルを確かめ、最後に Enter で見えている語どおりに確定する（fcitx5 版の E3 の行と同じ打鍵）。"""
    s = cursor_session
    _登録を始める(s)

    for romaji, word in [("Nihongo", "日本語"), ("Kana", "かな"), ("Kigou", "＃"), ("Egao", "😀")]:
        _文字列を打つ(s, romaji)
        assert _ctrl(s, "j")
        _何も出ない(s, f"{romaji} C-j")
        assert _プリエディット(s)[0].endswith(word), f"{romaji}: 実測: {_プリエディット(s)}"
    _キーを打って語とカーソルを確かめる(s, KEY_PLUS, "日本語かな＃😀+", 8, "+")
    _キーを打って語とカーソルを確かめる(s, KEY_BACKSPACE, "日本語かな＃😀", 7, "BackSpace")

    for key, word, cursor, what in [
        (KEY_LEFT, "日本語かな＃😀", 6, "絵文字の前へLeft"),
        (KEY_LEFT, "日本語かな＃😀", 5, "全角記号の前へLeft"),
        (KEY_DELETE, "日本語かな😀", 5, "全角記号をDelete"),
        (KEY_BACKSPACE, "日本語か😀", 4, "かなをBackSpace"),
        (KEY_HOME, "日本語か😀", 0, "Home"),
        (KEY_RIGHT, "日本語か😀", 1, "Right"),
        (KEY_RIGHT, "日本語か😀", 2, "Right"),
    ]:
        _キーを打って語とカーソルを確かめる(s, key, word, cursor, what)

    # 絵文字を途中に入れる。変換の表示中のカーソルは候補の後ろで、下線はその1文字。
    _文字列を打つ(s, "Egao")
    assert _ctrl(s, "j")
    assert _プリエディット(s) == ("日本😀語か😀", 3, [(_UNDERLINE, _SINGLE, 2, 3)])
    _キーを打って語とカーソルを確かめる(s, KEY_PLUS, "日本😀+語か😀", 4, "+")
    _キーを打って語とカーソルを確かめる(s, KEY_BACKSPACE, "日本😀語か😀", 3, "BackSpace")

    for key, word, cursor, what in [
        (KEY_LEFT, "日本😀語か😀", 2, "絵文字の前へLeft"),
        (KEY_RIGHT, "日本😀語か😀", 3, "絵文字の後ろへRight"),
        (KEY_END, "日本😀語か😀", 6, "End"),
        (KEY_LEFT, "日本😀語か😀", 5, "末尾の絵文字の前へLeft"),
        (KEY_BACKSPACE, "日本😀語😀", 4, "かなをBackSpace"),
        (KEY_DELETE, "日本😀語", 4, "末尾の絵文字をDelete"),
    ]:
        _キーを打って語とカーソルを確かめる(s, key, word, cursor, what)

    s.clear_events()
    assert s.key(KEYVAL_RETURN) is True
    assert _確定(s) == ["日本😀語"]


@pytest.mark.parametrize("key", _カーソルキー, ids=[key[2] for key in _カーソルキー])
def test_登録していないときのカーソルキーは今までどおりアプリに渡る(cursor_session, key):
    """登録していないとき、第1候補の表示中に ←/→/Home/End/Delete を押すと、今までどおり候補を確定してから
    そのキーをアプリへ渡す（返答は偽）。"""
    s = cursor_session
    _文字列を打つ(s, "Sekka")
    assert _ctrl(s, "j")
    assert _確定(s) == []

    assert _押す(s, key) is False, key[2]
    assert _確定(s) == ["赤化"], f"{key[2]}: 実測: {_確定(s)}"
