"""Ctrl-J の直後の Ctrl-U・Ctrl-I・Ctrl-K と、選び直しのスペース・`q`（M008、SC1・SC2・
SC6・E1〜E5・E9・N1・N2・N9）の隔離DBus E2E。

- SC1: Ctrl-J で第1候補を置いた直後（確定表示、候補ウインドウは閉じている）の Ctrl-U は
  ひらがなの候補に、Ctrl-I・Ctrl-K はカタカナの候補に、候補ウインドウを開かずに表示を
  替える。何も確定せず、アプリには何も渡らない。次のキーで替わった語が確定する。
- SC2: 選び直しの間のスペースと `q` は特別なキーでなくなった。スペースは選んでいる候補に
  空白を付けて確定し、`q` は選んでいる候補を確定して次のローマ字になる。
- SC6: 単語登録のポップアップのいちばん内側の段でも SC1 と同じに動く。
- Ctrl-L（半角英字）・Ctrl-E（全角英字）も、Ctrl-J の直後に Ctrl-U・Ctrl-I・Ctrl-K と同じく
  表示を替える（選び直しの間と同じキー）。
- Ctrl-U・Ctrl-I・Ctrl-K・Ctrl-L・Ctrl-E は、Ctrl-J を経ずにローマ字を打っている途中でも、
  Ctrl-J とそのキーを続けて打ったのと同じ確定表示にする。その種類の候補が無ければ何もしない。

候補はフル辞書（SKK-JISYO.L 由来）の固定の版で確かめた（2026-11-28 の
`inspect-candidates`: `Kanji` → 漢字、生成候補 かんじ・カンジ。`123` の候補は
１２３・123・一二三・百二十三で、ひらがな・カタカナが無い）。学習の無い隔離プロファイル
（テストごとに新しい隔離HOME）で起動する。フル辞書が無いときは `fulldict_db` が skip する
（`SEKKA_E2E_REQUIRE_FULLDICT=1` の下では fail になり、黙って抜けない）。

観測点は隔離DBus上の Sekka 側の出力（UpdateFormattedPreedit・UpdateClientSideUI・
CommitString・ForwardKey）だけである。実デスクトップの fcitx5 には触れない
（`sekka_session_factory` が隔離HOME・隔離DBusで起動する）。
"""

from __future__ import annotations

import pytest

from dbus_helpers import (
    CONTROL,
    KEYSYM,
    SEKKA_ADDON_URI,
    candidates_from_client_side_ui,
    drain_all,
    process_key,
    send_text,
    set_config,
)


def _コミット列(step) -> list:
    """drain_all の結果から CommitString のボディ列だけを取り出す。"""
    return [sig.body for sig in step.get("CommitString", [])]


def _テキスト(segments) -> str:
    """`a(si)` のテキスト部分を連結する。"""
    return "".join(text for text, _flag in segments)


def _preedit(step):
    """UpdateFormattedPreedit があれば最後の preedit のテキストを、無ければ None を返す。"""
    signals = step.get("UpdateFormattedPreedit")
    if not signals:
        return None
    return _テキスト(signals[-1].body[0])


def _候補(step):
    """UpdateClientSideUI があれば最後の署名の (候補ページ, カーソル) を、無ければ None を返す。"""
    signals = step.get("UpdateClientSideUI")
    if not signals:
        return None
    return candidates_from_client_side_ui(signals[-1])


def _panel(step):
    """UpdateClientSideUI があれば最後の署名から
    `(単語の文字列, auxUp の文字列, 候補ページ)` を返し、無ければ None を返す。"""
    signals = step.get("UpdateClientSideUI")
    if not signals:
        return None
    sig = signals[-1]
    candidates, _cursor = candidates_from_client_side_ui(sig)
    return (_テキスト(sig.body[0]), _テキスト(sig.body[2]), candidates)


def _打つ(session, keysym, state=0):
    """1キーを打って drain_all した結果を返し、キューをクリアする。"""
    handled = process_key(session.conn, session.addr, keysym, state=state)
    step = drain_all(session.conn, session.queue, settle=0.1)
    session.queue.clear()
    return handled, step


def _文字列を打つ(session, text):
    """文字列を1文字ずつ打つ。すべて handled=True であることを確認し、
    drain_all した結果を返してキューをクリアする。"""
    results = send_text(session.conn, session.addr, text)
    assert all(results), f"{text} の打鍵がすべて処理されませんでした: {results}"
    step = drain_all(session.conn, session.queue, settle=0.1)
    session.queue.clear()
    return step


def _ctrl(session, letter):
    """Ctrl＋英字を1つ打つ。handled と drain_all の結果を返す。"""
    return _打つ(session, KEYSYM[letter], state=CONTROL)


def _何も出ない(step, what):
    """CommitString も ForwardKey も出ていないことを確かめる。"""
    assert _コミット列(step) == [], f"{what}: CommitStringが出てはいけない: {_コミット列(step)}"
    assert "ForwardKey" not in step, f"{what}: ForwardKeyが出てはいけない"


def _ウインドウは閉じている(step, what):
    """UpdateClientSideUI が来ていれば候補が0件であることを確かめる。"""
    shown = _候補(step)
    if shown is not None:
        assert shown[0] == [], f"{what}: 候補ウインドウが開いている: {shown[0]}"


def _確定表示にする(session, romaji="Kanji", expected="漢字"):
    """`romaji C-j` で第1候補を確定表示にする。"""
    _文字列を打つ(session, romaji)
    handled, step = _ctrl(session, "j")
    assert handled is True
    _何も出ない(step, f"{romaji} C-j")
    assert _preedit(step) == expected, f"{romaji} C-j の実測: {_preedit(step)!r}"


def _切り替える(session, letter, expected, what):
    """確定表示で Ctrl-<letter> を打ち、消費され、何も確定・転送せず、候補ウインドウを
    開かずに、表示が expected になる（変わらないときは preedit の信号が来なくてもよい）
    ことを確かめる。"""
    handled, step = _ctrl(session, letter)
    assert handled is True, f"{what}: 消費されるはず"
    _何も出ない(step, what)
    _ウインドウは閉じている(step, what)
    preedit = _preedit(step)
    assert preedit in (None, expected), f"{what}: 表示の実測: {preedit!r}"
    return preedit


# --- SC1: 確定表示の Ctrl-U・Ctrl-I・Ctrl-K -----------------------------------------


@pytest.mark.e2e
@pytest.mark.fulldict
def test_CtrlJの直後のCtrlUとCtrlKでひらがなとカタカナに替わりスペースでカンジが確定する(
    sekka_session_factory, fulldict_db
):
    """打鍵列: `K a n j i C-j C-u C-k Space`（SC1 の例）。

    Ctrl-U で「かんじ」、Ctrl-K で「カンジ」に替わる。どちらも候補ウインドウを開かず、
    何も確定せず、アプリにも何も渡らない。続くスペースで「カンジ 」が1回で確定する。
    """
    session = sekka_session_factory(dict_path=fulldict_db)
    _確定表示にする(session)

    assert _切り替える(session, "u", "かんじ", "C-u") == "かんじ"
    assert _切り替える(session, "k", "カンジ", "C-k") == "カンジ"

    handled, step = _打つ(session, KEYSYM["space"])
    assert handled is True
    assert _コミット列(step) == [("カンジ ",)], f"実測: {_コミット列(step)}"
    assert "ForwardKey" not in step


@pytest.mark.e2e
@pytest.mark.fulldict
def test_CtrlJの直後のCtrlIもカタカナに替わり次の文字キーで確定する(
    sekka_session_factory, fulldict_db
):
    """打鍵列: `K a n j i C-j C-i d`（SC1）。

    Ctrl-I は Ctrl-K と同じくカタカナに替わる。次の文字キーで替わった語が確定し、
    その文字が次のローマ字になる。
    """
    session = sekka_session_factory(dict_path=fulldict_db)
    _確定表示にする(session)

    assert _切り替える(session, "i", "カンジ", "C-i") == "カンジ"

    handled, step = _打つ(session, KEYSYM["d"])
    assert handled is True
    assert _コミット列(step) == [("カンジ",)], f"実測: {_コミット列(step)}"
    assert "ForwardKey" not in step
    assert _preedit(step) == "d", f"実測: {_preedit(step)!r}"


@pytest.mark.e2e
@pytest.mark.fulldict
def test_同じ切り替えのくり返しは何も変えずひらがなとカタカナは行き来できる(
    sekka_session_factory, fulldict_db
):
    """打鍵列: `K a n j i C-j C-u C-u C-k C-k C-u Enter`（E3）。

    Ctrl-U の2回目は何も変えない。Ctrl-U の後の Ctrl-K はカタカナに、Ctrl-K の後の
    Ctrl-U はひらがなに替わる。どのキーでも何も確定しない。最後の Enter で、そのとき
    表示している「かんじ」が1回だけ確定する。
    """
    session = sekka_session_factory(dict_path=fulldict_db)
    _確定表示にする(session)

    assert _切り替える(session, "u", "かんじ", "C-u 1回目") == "かんじ"
    _切り替える(session, "u", "かんじ", "C-u 2回目")
    assert _切り替える(session, "k", "カンジ", "C-u の後の C-k") == "カンジ"
    _切り替える(session, "k", "カンジ", "C-k 2回目")
    assert _切り替える(session, "u", "かんじ", "C-k の後の C-u") == "かんじ"

    handled, step = _打つ(session, KEYSYM["Return"])
    assert handled is True
    assert _コミット列(step) == [("かんじ",)], f"実測: {_コミット列(step)}"


@pytest.mark.e2e
@pytest.mark.fulldict
def test_切り替えた後のCtrlJは切り替えた候補を選んだ状態で選び直しを始める(
    sekka_session_factory, fulldict_db
):
    """打鍵列: `K a n j i C-j C-k C-j`（E1）。

    切り替えた後の Ctrl-J は選び直しを始め、候補ウインドウは「カンジ」を選んだ状態で開く。
    """
    session = sekka_session_factory(dict_path=fulldict_db)
    _確定表示にする(session)
    _切り替える(session, "k", "カンジ", "C-k")

    handled, step = _ctrl(session, "j")
    assert handled is True
    _何も出ない(step, "C-k の後の C-j")
    shown = _候補(step)
    assert shown is not None, "候補ウインドウの信号が来ていない"
    candidates, cursor = shown
    assert candidates, "候補ウインドウが開いていない"
    assert candidates[cursor] == "カンジ", f"選んでいる候補の実測: {candidates[cursor]!r}"
    assert _preedit(step) in (None, "カンジ"), f"実測: {_preedit(step)!r}"


@pytest.mark.e2e
@pytest.mark.fulldict
def test_切り替えた後のBackSpaceは元のローマ字に戻して最後の1文字を消す(
    sekka_session_factory, fulldict_db
):
    """打鍵列: `K a n j i C-j C-k BackSpace`（E2、D-160）。

    切り替えた後の BackSpace は、今の確定表示と同じく元のローマ字に戻して最後の1文字を
    消す。何も確定しない。
    """
    session = sekka_session_factory(dict_path=fulldict_db)
    _確定表示にする(session)
    _切り替える(session, "k", "カンジ", "C-k")

    handled, step = _打つ(session, KEYSYM["BackSpace"])
    assert handled is True
    _何も出ない(step, "C-k の後の BackSpace")
    assert _preedit(step) == "Kanj", f"実測: {_preedit(step)!r}"


@pytest.mark.e2e
@pytest.mark.fulldict
def test_目当ての種類の候補が無ければ切り替えは何も変えない(sekka_session_factory, fulldict_db):
    """打鍵列: `1 2 3 C-j C-u C-i C-k Enter`（E4）。

    `123` の候補（１２３・123・一二三・百二十三）にはひらがな・カタカナが無い。Ctrl-U・
    Ctrl-I・Ctrl-K は消費されるが、何も変えず、確定せず、アプリにも渡らない。続く Enter で
    元の「１２３」が確定する。
    """
    session = sekka_session_factory(dict_path=fulldict_db)
    _確定表示にする(session, romaji="123", expected="１２３")

    for letter in ("u", "i", "k"):
        _切り替える(session, letter, "１２３", f"C-{letter}")

    handled, step = _打つ(session, KEYSYM["Return"])
    assert handled is True
    assert _コミット列(step) == [("１２３",)], f"実測: {_コミット列(step)}"


@pytest.mark.e2e
@pytest.mark.fulldict
def test_CtrlJの直後のCtrlAは今までどおり確定してアプリへ渡す(sekka_session_factory, fulldict_db):
    """打鍵列: `K a n j i C-j C-a`（N1）。

    Ctrl-J の直後の Ctrl-A は変わらず、表示中の「漢字」を確定してからキーをアプリへ渡す
    （D-12）。
    """
    session = sekka_session_factory(dict_path=fulldict_db)
    _確定表示にする(session)

    handled, step = _ctrl(session, "a")
    assert handled is True
    assert _コミット列(step) == [("漢字",)], f"C-a: 実測 {_コミット列(step)}"
    assert "ForwardKey" in step, "C-a: アプリへ渡っていない"


@pytest.mark.e2e
@pytest.mark.fulldict
@pytest.mark.parametrize(("letter", "expected"), [("l", "Kanji"), ("e", "Ｋａｎｊｉ")])
def test_CtrlJの直後のCtrlLとCtrlEで半角英字と全角英字に替わりEnterで確定する(
    sekka_session_factory, fulldict_db, letter, expected
):
    """打鍵列: `K a n j i C-j C-l Enter`（`C-e` も）。

    Ctrl-L は半角英字の候補に、Ctrl-E は全角英字の候補に、候補ウインドウを開かずに表示を
    替える。何も確定せず、アプリへも渡らない。Enter で替わった語が確定する。
    """
    session = sekka_session_factory(dict_path=fulldict_db)
    _確定表示にする(session)

    assert _切り替える(session, letter, expected, f"C-{letter}") == expected

    handled, step = _打つ(session, KEYSYM["Return"])
    assert handled is True
    assert _コミット列(step) == [(expected,)], f"実測: {_コミット列(step)}"


# --- Ctrl-J を経ずに、打っている途中のローマ字で -----------------------------------


@pytest.mark.e2e
@pytest.mark.fulldict
@pytest.mark.parametrize(
    ("letter", "expected"),
    [
        ("u", "かんじ"),
        ("i", "カンジ"),
        ("k", "カンジ"),
        ("l", "Kanji"),
        ("e", "Ｋａｎｊｉ"),
    ],
)
def test_打っている途中のローマ字がCtrlJを経ずにその種類の候補になりEnterで確定する(
    sekka_session_factory, fulldict_db, letter, expected
):
    """打鍵列: `K a n j i C-i Enter`（`C-u`・`C-k`・`C-l`・`C-e` も）。

    Ctrl-J を打たずに、ローマ字のプリエディットから直接その種類の候補を確定表示にする
    （`K a n j i C-j C-i` と同じ）。何も確定せず、アプリへも渡らず、候補ウインドウは
    開かない。Enter で語が確定し、Enter はアプリへ渡る。
    """
    session = sekka_session_factory(dict_path=fulldict_db)
    step = _文字列を打つ(session, "Kanji")
    assert _preedit(step) == "Kanji"

    handled, step = _ctrl(session, letter)
    assert handled is True
    _何も出ない(step, f"C-{letter}")
    _ウインドウは閉じている(step, f"C-{letter}")
    assert _preedit(step) == expected, f"C-{letter} の実測: {_preedit(step)!r}"

    handled, step = _打つ(session, KEYSYM["Return"])
    assert handled is True
    assert _コミット列(step) == [(expected,)], f"実測: {_コミット列(step)}"
    assert "ForwardKey" in step, "Enter がアプリへ渡っていない"


@pytest.mark.e2e
@pytest.mark.fulldict
def test_打っている途中のCtrlIの後のCtrlJはカタカナを選んで候補ウインドウを開く(
    sekka_session_factory, fulldict_db
):
    """打鍵列: `K a n j i C-i C-j`。

    Ctrl-I の後の Ctrl-J は、Ctrl-J の後の Ctrl-I の後と同じく、カタカナを選んだ状態で
    候補ウインドウを開く。
    """
    session = sekka_session_factory(dict_path=fulldict_db)
    _文字列を打つ(session, "Kanji")
    _ctrl(session, "i")
    handled, step = _ctrl(session, "j")
    assert handled is True
    _何も出ない(step, "C-i の後の C-j")
    shown = _候補(step)
    assert shown is not None and shown[0], "候補ウインドウが開いていない"
    candidates, cursor = shown
    assert candidates[cursor] == "カンジ", f"選んでいる候補の実測: {candidates[cursor]!r}"


@pytest.mark.e2e
@pytest.mark.fulldict
def test_打っている途中のCtrlIの後のBackSpaceはローマ字に戻す(sekka_session_factory, fulldict_db):
    """打鍵列: `K a n j i C-i BackSpace`。

    BackSpace は、Ctrl-J の後と同じく、最後の1文字を消したローマ字に戻す（D-160）。
    """
    session = sekka_session_factory(dict_path=fulldict_db)
    _文字列を打つ(session, "Kanji")
    _ctrl(session, "i")
    handled, step = _打つ(session, KEYSYM["BackSpace"])
    assert handled is True
    _何も出ない(step, "C-i の後の BackSpace")
    assert _preedit(step) == "Kanj", f"実測: {_preedit(step)!r}"


@pytest.mark.e2e
@pytest.mark.fulldict
def test_打っている途中でもその種類の候補が無ければCtrlIは何もしない(
    sekka_session_factory, fulldict_db
):
    """打鍵列: `1 2 3 C-u C-i C-k Enter`。

    `123` の候補にはひらがな・カタカナが無い。Ctrl-U・Ctrl-I・Ctrl-K は消費されるが、
    ローマ字は打ったまま残り、何も確定せず、アプリにも渡らない。Enter で `123` がそのまま
    確定する。
    """
    session = sekka_session_factory(dict_path=fulldict_db)
    _文字列を打つ(session, "123")
    for letter in ("u", "i", "k"):
        handled, step = _ctrl(session, letter)
        assert handled is True, f"C-{letter}: 消費されるはず"
        _何も出ない(step, f"C-{letter}")
        assert _preedit(step) in (None, "123"), f"C-{letter} の実測: {_preedit(step)!r}"

    handled, step = _打つ(session, KEYSYM["Return"])
    assert handled is True
    assert _コミット列(step) == [("123",)], f"実測: {_コミット列(step)}"


# --- SC2: 選び直しの間のスペースと q -------------------------------------------------


def _選び直しに入る(session):
    """`K a n j i C-j C-j` で選び直しに入る。候補ウインドウは「漢字」を選んでいる。"""
    _確定表示にする(session)
    handled, step = _ctrl(session, "j")
    assert handled is True
    _何も出ない(step, "選び直しの C-j")
    shown = _候補(step)
    assert shown is not None and shown[0], "候補ウインドウが開いていない"
    candidates, cursor = shown
    assert candidates[cursor] == "漢字", f"選んでいる候補の実測: {candidates[cursor]!r}"
    return candidates, cursor


@pytest.mark.e2e
@pytest.mark.fulldict
def test_選び直しの間のスペースは選んでいる候補に空白を付けて確定する(
    sekka_session_factory, fulldict_db
):
    """打鍵列: `K a n j i C-j C-j Space`（SC2 の例）。

    スペースは次の候補へ進まず、選んでいる「漢字」の後ろに空白を付けて「漢字 」が1回で
    確定する。アプリへキーは渡らず、候補ウインドウは閉じる。
    """
    session = sekka_session_factory(dict_path=fulldict_db)
    _選び直しに入る(session)

    handled, step = _打つ(session, KEYSYM["space"])
    assert handled is True
    assert _コミット列(step) == [("漢字 ",)], f"実測: {_コミット列(step)}"
    assert "ForwardKey" not in step
    _ウインドウは閉じている(step, "Space")
    assert _preedit(step) in (None, ""), f"実測: {_preedit(step)!r}"


@pytest.mark.e2e
@pytest.mark.fulldict
def test_選び直しの間のqは選んでいる候補を確定して次のローマ字になる(
    sekka_session_factory, fulldict_db
):
    """打鍵列: `K a n j i C-j C-j C-n q`（SC2）。

    `q` は取り消しでなくなった。選んでいる候補（Ctrl-N で進めた2ページ目の先頭、M013）が
    確定し、`q` が
    次の入力のローマ字になる。アプリへキーは渡らず、候補ウインドウは閉じる。
    """
    session = sekka_session_factory(dict_path=fulldict_db)
    candidates, cursor = _選び直しに入る(session)

    handled, step = _ctrl(session, "n")
    assert handled is True
    shown = _候補(step)
    assert shown is not None
    assert shown[1] == 0 and shown[0] != candidates, f"C-n で次のページの先頭へ移っていない: {shown}"
    selected = shown[0][shown[1]]
    assert selected != "漢字"

    handled, step = _打つ(session, KEYSYM["q"])
    assert handled is True
    assert _コミット列(step) == [(selected,)], f"実測: {_コミット列(step)}"
    assert "ForwardKey" not in step
    _ウインドウは閉じている(step, "q")
    assert _preedit(step) == "q", f"実測: {_preedit(step)!r}"


@pytest.mark.e2e
@pytest.mark.fulldict
def test_選び直しのほかのキーは今までどおり動く(sekka_session_factory, fulldict_db):
    """打鍵列: `K a n j i C-j C-j C-j C-n C-p Esc C-j C-g C-j C-k Enter`（N2）。

    次のページは Ctrl-J・Ctrl-N、前のページは Ctrl-P（M013: 送りはページ単位）、取り消しは
    Esc・Ctrl-G で今までどおりできる。選び直しの Ctrl-K はカタカナの候補を選び、Enter で
    確定してアプリへ Enter を渡す（M013 の SC1）。
    """
    session = sekka_session_factory(dict_path=fulldict_db)
    candidates, cursor = _選び直しに入る(session)

    pages = []
    for letter in ("j", "n", "p"):
        handled, step = _ctrl(session, letter)
        assert handled is True
        _何も出ない(step, f"C-{letter}")
        shown = _候補(step)
        assert shown is not None
        assert shown[1] == 0, f"C-{letter}: ページの先頭を選んでいない: {shown[1]}"
        pages.append(shown[0])
    assert pages[0] != candidates, f"C-j で次のページへ移っていない: {pages[0]}"
    assert pages[2] == pages[0], f"C-p で前のページへ戻っていない: {pages}"

    handled, step = _打つ(session, KEYSYM["Escape"])
    assert handled is True
    _何も出ない(step, "Esc")
    _ウインドウは閉じている(step, "Esc")
    assert _preedit(step) == "漢字", f"Esc の実測: {_preedit(step)!r}"

    handled, step = _ctrl(session, "j")
    assert handled is True
    handled, step = _ctrl(session, "n")
    assert handled is True
    handled, step = _ctrl(session, "g")
    assert handled is True
    _何も出ない(step, "C-g")
    _ウインドウは閉じている(step, "C-g")
    assert _preedit(step) == "漢字", f"C-g の実測: {_preedit(step)!r}"

    handled, step = _ctrl(session, "j")
    assert handled is True
    handled, step = _ctrl(session, "k")
    assert handled is True
    _何も出ない(step, "選び直しの C-k")
    assert _preedit(step) == "カンジ", f"選び直しの C-k の実測: {_preedit(step)!r}"

    handled, step = _打つ(session, KEYSYM["Return"])
    assert handled is True
    assert _コミット列(step) == [("カンジ",)], f"選び直しの Enter の実測: {_コミット列(step)}"
    assert step.get("ForwardKey"), "選び直しの Enter が転送されていない"
    _ウインドウは閉じている(step, "選び直しの Enter")


@pytest.mark.e2e
@pytest.mark.fulldict
@pytest.mark.slow
def test_変換キーをスペースにすると選び直しのスペースは次のページへ進む(
    sekka_session_factory, fulldict_db
):
    """打鍵列: TriggerKey=space にして `K a n j i Space Space Space`（E5）。

    変換キーの判定が先なので、変換キーをスペースにしているときは、スペースで変換し、
    選び直しを始め、次のページの先頭へ進む（M013: 送りはページ単位）。何も確定しない。
    """
    session = sekka_session_factory(dict_path=fulldict_db)
    set_config(
        session.conn,
        SEKKA_ADDON_URI,
        {"TriggerKey": ("a{sv}", {"0": ("s", "space")})},
    )
    session.queue.clear()

    _文字列を打つ(session, "Kanji")
    handled, step = _打つ(session, KEYSYM["space"])
    assert handled is True
    _何も出ない(step, "変換の Space")
    assert _preedit(step) == "漢字", f"実測: {_preedit(step)!r}"

    handled, step = _打つ(session, KEYSYM["space"])
    assert handled is True
    _何も出ない(step, "選び直しの Space")
    shown = _候補(step)
    assert shown is not None and shown[0], "候補ウインドウが開いていない"
    first_page = shown[0]

    handled, step = _打つ(session, KEYSYM["space"])
    assert handled is True
    _何も出ない(step, "次のページの Space")
    shown = _候補(step)
    assert shown is not None
    assert shown[1] == 0 and shown[0] != first_page, f"Space で次のページへ進んでいない: {shown}"


# --- SC6: 単語登録のポップアップの中 -------------------------------------------------


def _登録を始める(session):
    """`S e k k a C-j C-r` で読み「せっか」の登録を始める。単語は空。"""
    _確定表示にする(session, romaji="Sekka", expected="石化")
    handled, step = _ctrl(session, "r")
    assert handled is True
    _何も出ない(step, "C-r")
    panel = _panel(step)
    assert panel is not None
    assert panel[0] == "", f"実測: {panel[0]!r}"
    assert panel[1] == "登録 ", f"実測: {panel[1]!r}"


def _登録中に切り替える(session, letter, word, aux, what):
    """登録中に Ctrl-<letter> を打ち、消費され、アプリへ何も出ず、候補ウインドウは開かず、
    ポップアップの単語が word、auxUp が aux であることを確かめる。"""
    handled, step = _ctrl(session, letter)
    assert handled is True, f"{what}: 消費されるはず"
    _何も出ない(step, what)
    panel = _panel(step)
    assert panel is not None, f"{what}: UpdateClientSideUI が届いていない"
    assert panel[0] == word, f"{what}: 単語の実測: {panel[0]!r}"
    assert panel[1] == aux, f"{what}: auxUp の実測: {panel[1]!r}"
    assert panel[2] == [], f"{what}: 候補ウインドウが開いている: {panel[2]}"


@pytest.mark.e2e
@pytest.mark.fulldict
def test_登録のポップアップでもCtrlJの直後のCtrlUとCtrlKで表示が替わり次のキーで単語に入る(
    sekka_session_factory, fulldict_db
):
    """打鍵列: `S e k k a C-j C-r K a n j i C-j C-u C-k + BackSpace Enter`（SC6）。

    いちばん内側の段の確定表示「漢字」が、Ctrl-U で「かんじ」、Ctrl-K で「カンジ」に替わる。
    候補ウインドウは開かず、アプリへは何も出ない。次のキー（`+`）で「カンジ」が単語の
    カーソルの位置に入り（その後ろに `+`）、BackSpace で `+` を消すと単語は「カンジ」。
    Enter で「カンジ」がアプリへ確定する。
    """
    session = sekka_session_factory(dict_path=fulldict_db)
    _登録を始める(session)

    _文字列を打つ(session, "Kanji")
    handled, step = _ctrl(session, "j")
    assert handled is True
    _何も出ない(step, "登録中の C-j")
    panel = _panel(step)
    assert panel is not None
    assert panel[0] == "漢字", f"実測: {panel[0]!r}"

    _登録中に切り替える(session, "u", "かんじ", "登録 ", "登録中の C-u")
    _登録中に切り替える(session, "k", "カンジ", "登録 ", "登録中の C-k")

    handled, step = _打つ(session, ord("+"))
    assert handled is True
    _何も出ない(step, "登録中の +")
    panel = _panel(step)
    assert panel is not None
    assert panel[0] == "カンジ+", f"実測: {panel[0]!r}"

    handled, step = _打つ(session, KEYSYM["BackSpace"])
    assert handled is True
    _何も出ない(step, "登録中の BackSpace")
    panel = _panel(step)
    assert panel is not None
    assert panel[0] == "カンジ", f"実測: {panel[0]!r}"

    handled, step = _打つ(session, KEYSYM["Return"])
    assert handled is True
    assert _コミット列(step) == [("カンジ",)], f"実測: {_コミット列(step)}"
    assert "ForwardKey" not in step


@pytest.mark.e2e
@pytest.mark.fulldict
def test_入れ子の登録ではいちばん内側の段の表示だけが替わる(sekka_session_factory, fulldict_db):
    """打鍵列: `S e k k a C-j C-r K a n j i C-j C-r N i h o n g o C-j C-k Esc`（E9）。

    入れ子の登録で、いちばん内側の段の確定表示「日本語」だけが Ctrl-K で「ニホンゴ」に
    替わる。外側の段（「かんじ」の登録の読み・「漢字」の確定表示）は変わらない。内側の段を
    Esc で取り消すと、外側の段は Ctrl-R の直前と同じ「漢字」のまま戻る。
    """
    session = sekka_session_factory(dict_path=fulldict_db)
    _登録を始める(session)

    _文字列を打つ(session, "Kanji")
    handled, step = _ctrl(session, "j")
    assert handled is True
    handled, step = _ctrl(session, "r")
    assert handled is True
    _何も出ない(step, "2段目の C-r")
    panel = _panel(step)
    assert panel is not None
    nested_aux = panel[1]
    assert nested_aux == "かんじ 登録 ", f"実測: {nested_aux!r}"

    _文字列を打つ(session, "Nihongo")
    handled, step = _ctrl(session, "j")
    assert handled is True
    panel = _panel(step)
    assert panel is not None
    assert panel[0] == "日本語", f"実測: {panel[0]!r}"

    _登録中に切り替える(session, "k", "ニホンゴ", nested_aux, "入れ子の C-k")

    handled, step = _打つ(session, KEYSYM["Escape"])
    assert handled is True
    _何も出ない(step, "入れ子の Esc")
    panel = _panel(step)
    assert panel is not None
    assert panel[0] == "漢字", f"外側の段が変わった: 実測 {panel[0]!r}"
    assert panel[1] == "登録 ", f"実測: {panel[1]!r}"


@pytest.mark.e2e
@pytest.mark.fulldict
def test_登録中に内側に何も無いときのCtrlUとCtrlIとCtrlKとCtrlLとCtrlEは何もしない(
    sekka_session_factory, fulldict_db
):
    """打鍵列: `S e k k a C-j C-r C-u C-i C-k C-l C-e K a C-k`（N9）。

    内側に確定表示もローマ字も無いときの Ctrl-U・Ctrl-I・Ctrl-K・Ctrl-L・Ctrl-E は、
    今までどおり消費して何もしない（D-177）。単語も内側の状態も変わらない。ローマ字を
    打ちかけなら、登録の外と同じく、その段で直接その種類の候補になる。
    """
    session = sekka_session_factory(dict_path=fulldict_db)
    _登録を始める(session)

    for letter in ("u", "i", "k", "l", "e"):
        handled, step = _ctrl(session, letter)
        assert handled is True, f"空の C-{letter}"
        _何も出ない(step, f"空の C-{letter}")
        panel = _panel(step)
        if panel is not None:
            assert panel[0] == "", f"空の C-{letter}: 実測 {panel[0]!r}"

    _文字列を打つ(session, "Ka")
    _登録中に切り替える(session, "k", "カ", "登録 ", "打ちかけの C-k")
