"""候補ウィンドウ（選び直し）のラベル・ページ送り・Enter・並び（M013）の隔離 DBus E2E。

SC1〜SC4 と端のケース（E1〜E9）・禁止事項（N1・N8・N9）を、隔離した fcitx5 にキーと
設定の変更を DBus で送って確かめる。観測点は UpdateFormattedPreedit（プリエディット）・
UpdateClientSideUI（候補ウィンドウのラベル・候補・選択位置・layoutHint・前後のページの
有無、単語登録の単語欄）・CommitString（アプリに確定した文字列）・ForwardKey（アプリへ
渡したキー）だけである。

辞書はフル辞書（`fulldict_db`、SKK-JISYO.L 由来）。`Kanji` の候補は2ページ以上、
`Kou` の候補はたくさんのページになる。接頭辞の `chou>` の候補（超・長と生成候補の6件、あいまい検索は使わない）は1ページに
収まり、ヒントで絞り込んだ `Kou;ku` の候補は2ページ以上になる（SKK-JISYO.L の こう の候補のうち、く の
候補の字を持つものが 11 件ある）。テストごとに新しい隔離 HOME で起動するので、ユーザー
辞書は空から始まる。フル辞書が無いときは `fulldict_db` が skip する
（`SEKKA_E2E_REQUIRE_FULLDICT=1` の下では fail になり、黙って抜けない）。

設定は `Controller1.SetConfig` で変える（`e2e/test_hint_narrowing.py` と同じ方法）。
`SelectionKeys` は文字列で、ここでは `asdfjkl`（既定）か `1234567890`（記号を含む値は `e2e/test_selection_keys_symbols.py`）、`CandidateLayout` は `Vertical`
（既定）か `Horizontal`。layoutHint は fcitx5 の `CandidateLayoutHint`
（NotSet=0・Vertical=1・Horizontal=2）。
"""

from __future__ import annotations

from typing import List, Optional, Tuple

import pytest
from jeepney import HeaderFields, new_method_call

from test_hint_narrowing import _ヒントの字
from dbus_helpers import (
    CONTROL,
    KEYSYM,
    SEKKA_ADDON_URI,
    SHIFT,
    drain_all,
    get_config,
    process_key,
    release_key,
    set_config,
)

RETURN = KEYSYM["Return"]
ESCAPE = KEYSYM["Escape"]
HOME_ROW = "asdfjkl"
DIGITS = "1234567890"
VERTICAL = 1
HORIZONTAL = 2

#: ヒントのキー `;` は dbus_helpers.KEYSYM にある。ページを集めるときの上限。
_ページの上限 = 200


# --- 補助 ------------------------------------------------------------------


class _観測結果:
    """1つの操作の後に届いたシグナル。`order` は CommitString・ForwardKey の届いた順。"""

    def __init__(self, classified, order):
        self.classified = classified
        self.order = order

    def get(self, member, default=None):
        return self.classified.get(member, default)


def _session(sekka_session_factory, dict_db):
    session = sekka_session_factory(dict_path=dict_db)
    drain_all(session.conn, session.queue, settle=0.1)
    session.queue.clear()
    return session


def _観測(session) -> _観測結果:
    classified = drain_all(session.conn, session.queue, settle=0.1)
    order = [
        (sig.header.fields.get(HeaderFields.member), sig.body)
        for sig in session.queue
        if sig.header.fields.get(HeaderFields.member) in ("CommitString", "ForwardKey")
    ]
    session.queue.clear()
    return _観測結果(classified, order)


def _設定(session, **values) -> None:
    """設定を変えて、設定の反映で出たシグナルを捨てる。"""
    set_config(session.conn, SEKKA_ADDON_URI, {k: ("s", v) for k, v in values.items()})
    _観測(session)


def _押す(session, keysym: int, state: int = 0) -> bool:
    handled = process_key(session.conn, session.addr, keysym, state=state)
    release_key(session.conn, session.addr, keysym, state=state)
    return handled


def _キー(session, keysym: int, state: int = 0) -> _観測結果:
    _押す(session, keysym, state)
    return _観測(session)


def _打つ(session, text: str) -> _観測結果:
    for ch in text:
        assert _押す(session, KEYSYM.get(ch, ord(ch))) is True, f"{ch!r} の押しが消費されていない"
    return _観測(session)


def _ctrl(session, letter: str) -> _観測結果:
    return _キー(session, KEYSYM[letter], CONTROL)


def _テキスト(segments) -> str:
    return "".join(text for text, _flag in segments)


def _preedit(step) -> Optional[str]:
    signals = step.get("UpdateFormattedPreedit")
    if not signals:
        return None
    return _テキスト(signals[-1].body[0])


def _パネル(step):
    """最後の、パネル全体を載せた UpdateClientSideUI（body が9要素）。無ければ None。"""
    signals = [sig for sig in step.get("UpdateClientSideUI", []) if len(sig.body) >= 9]
    return signals[-1] if signals else None


class _ページ:
    def __init__(self, signal):
        body = signal.body
        self.labels = [label for label, _text in body[4]]
        self.candidates = [text for _label, text in body[4]]
        self.cursor = body[5]
        self.layout = body[6]
        self.has_prev = bool(body[7])
        self.has_next = bool(body[8])
        self.preedit = _テキスト(body[0])

    @property
    def selected(self) -> Optional[str]:
        if 0 <= self.cursor < len(self.candidates):
            return self.candidates[self.cursor]
        return None

    def __repr__(self):
        return (
            f"_ページ(labels={self.labels!r}, candidates={self.candidates!r}, "
            f"cursor={self.cursor}, layout={self.layout}, prev={self.has_prev}, "
            f"next={self.has_next})"
        )


def _ページを読む(step) -> Optional[_ページ]:
    signal = _パネル(step)
    if signal is None:
        return None
    page = _ページ(signal)
    return page if page.candidates else None


def _確定列(step) -> List[str]:
    return [sig.body[0] for sig in step.get("CommitString", [])]


def _転送列(step) -> List[Tuple[int, int]]:
    return [(sig.body[0], sig.body[1]) for sig in step.get("ForwardKey", [])]


def _リセット(session) -> None:
    session.conn.send_and_get_reply(new_method_call(session.addr, "Reset", "", ()))
    _観測(session)


def _開く(session, text: str) -> Tuple[str, _ページ]:
    """`text` を打って Ctrl-J で第1候補を置き、もう一度の Ctrl-J で候補ウィンドウを開く。
    (第1候補, 開いたページ) を返す。"""
    _打つ(session, text)
    staged = _preedit(_ctrl(session, "j"))
    assert staged, f"{text} + Ctrl-J で第1候補が出ない"
    page = _ページを読む(_ctrl(session, "j"))
    assert page is not None, f"{text} の候補ウィンドウが開かない"
    return staged, page


def _全ページ(session, first: _ページ) -> List[List[str]]:
    """開いた直後のページ `first` から Ctrl-N で1ページずつ進め、最初のページに戻るまでの
    ページの列を返す（読んだ後は最初のページにいる）。"""
    pages = [first.candidates]
    for _ in range(_ページの上限):
        page = _ページを読む(_ctrl(session, "n"))
        assert page is not None, "Ctrl-N の後に候補ウィンドウが無い"
        assert page.cursor == 0, f"Ctrl-N の後にページの先頭を選んでいない: {page}"
        if page.candidates == pages[0] and not page.has_prev:
            return pages
        pages.append(page.candidates)
    pytest.fail(f"候補のページが {_ページの上限} を超えた")


# --- SC1: 候補ウィンドウの Enter・Ctrl-M ----------------------------------------


@pytest.mark.e2e
@pytest.mark.fulldict
@pytest.mark.parametrize(
    "keysym, state",
    [pytest.param(RETURN, 0, id="Enter"), pytest.param(KEYSYM["m"], CONTROL, id="Ctrl-M")],
)
def test_SC1_候補ウィンドウのEnterとCtrl_Mは選んでいる候補を確定してキーを渡し第1候補の表示中と同じ形(
    fulldict_db, sekka_session_factory, keysym, state
):
    s = _session(sekka_session_factory, fulldict_db)
    # 第1候補の表示中のキー（今と同じ）。
    _打つ(s, "Kanji")
    assert _preedit(_ctrl(s, "j")) == "漢字"
    staged = _キー(s, keysym, state)
    assert _確定列(staged) == ["漢字"], f"第1候補の表示中の確定: {_確定列(staged)}"
    assert len(_転送列(staged)) == 1, f"第1候補の表示中の転送: {_転送列(staged)}"

    # 候補ウィンドウ（Kanji Ctrl-J Ctrl-J）のキー。
    _staged, page = _開く(s, "Kanji")
    assert page.selected == "漢字"
    window = _キー(s, keysym, state)
    # N8: 改行だけを送って候補を捨てない。確定してから同じキーを渡す。
    assert window.order == staged.order, (
        f"候補ウィンドウのキーの確定と転送が第1候補の表示中と違う: {window.order} / {staged.order}"
    )
    assert [m for m, _b in window.order] == ["CommitString", "ForwardKey"]
    assert _ページを読む(window) is None, "確定の後も候補ウィンドウが開いている"
    assert _preedit(window) in (None, ""), f"確定の後のプリエディット: {_preedit(window)!r}"


@pytest.mark.e2e
@pytest.mark.fulldict
def test_SC1_ローマ字の入力中のEnterは今と同じくローマ字を確定して渡す(
    fulldict_db, sekka_session_factory
):
    s = _session(sekka_session_factory, fulldict_db)
    _打つ(s, "Kanji")
    step = _キー(s, RETURN)
    assert _確定列(step) == ["Kanji"], f"実測: {_確定列(step)}"
    assert len(_転送列(step)) == 1


@pytest.mark.e2e
@pytest.mark.fulldict
@pytest.mark.parametrize("how", ["ラベル", "Enter"])
def test_E5_ラベルやEnterで確定した後のCtrl_Jは選び直しを始めない(
    fulldict_db, sekka_session_factory, how
):
    s = _session(sekka_session_factory, fulldict_db)
    _staged, page = _開く(s, "Kanji")
    if how == "ラベル":
        step = _キー(s, KEYSYM["s"])
        assert _確定列(step) == [page.candidates[1]]
    else:
        step = _キー(s, RETURN)
        assert _確定列(step) == ["漢字"]
    step = _ctrl(s, "j")
    assert _ページを読む(step) is None, f"確定した語の選び直しが始まった: {_ページを読む(step)}"
    assert _確定列(step) == [], f"確定した語が二度確定した: {_確定列(step)}"


@pytest.mark.e2e
@pytest.mark.fulldict
def test_SC1_E6_単語登録の候補ウィンドウではラベルで単語に入りEnterで登録を終える(
    fulldict_db, sekka_session_factory
):
    """打鍵列: `Kanji Ctrl-J Ctrl-R Kanji Ctrl-J Ctrl-J d Kanji Ctrl-J Ctrl-J Enter`、続けて
    `Kanji Ctrl-J`。ラベルの `d` で3番目の候補が単語に入り（アプリへは何も出ない）、
    続けて開いた候補ウィンドウの Enter は選んでいる候補を単語に入れて登録を終える（今と同じ）。
    """
    s = _session(sekka_session_factory, fulldict_db)
    _打つ(s, "Kanji")
    _ctrl(s, "j")
    step = _ctrl(s, "r")
    assert _確定列(step) == []

    _打つ(s, "Kanji")
    _ctrl(s, "j")
    page = _ページを読む(_ctrl(s, "j"))
    assert page is not None and page.labels[: len(page.candidates)] == [
        f"{k}. " for k in HOME_ROW[: len(page.candidates)]
    ], f"単語登録の候補ウィンドウのラベル: {page}"
    third = page.candidates[2]
    step = _キー(s, KEYSYM["d"])
    assert _確定列(step) == [] and _転送列(step) == [], "登録中のラベルでアプリへ何か出た"
    panel = _パネル(step)
    assert panel is not None and _テキスト(panel.body[0]) == third, (
        f"ラベルの d で選んだ候補が単語に入っていない: {panel and panel.body[0]}"
    )

    _打つ(s, "Kanji")
    _ctrl(s, "j")
    page = _ページを読む(_ctrl(s, "j"))
    assert page is not None and page.cursor == 0
    # 選んでいるのは先頭の候補（直前のラベルの確定で学習した語が先頭になりうる）。
    selected = page.selected
    step = _キー(s, RETURN)
    word = third + selected
    assert _確定列(step) == [word], f"登録の確定: {_確定列(step)}"
    assert _転送列(step) == [], "登録を終える Enter が転送された"

    _打つ(s, "Kanji")
    assert _preedit(_ctrl(s, "j")) == word, "登録した語が第1候補にならない"


# --- SC2: ラベルと選ぶキー -----------------------------------------------------


@pytest.mark.e2e
@pytest.mark.fulldict
def test_SC2_既定は中段のラベルで1ページ7件でラベルのキーはその位置の候補を確定し改行しない(
    fulldict_db, sekka_session_factory
):
    s = _session(sekka_session_factory, fulldict_db)
    _staged, page = _開く(s, "Kanji")
    assert page.labels == [f"{k}. " for k in HOME_ROW], f"ラベル: {page}"
    assert len(page.candidates) == 7 and page.has_next, f"1ページ7件でない: {page}"
    assert page.cursor == 0
    step = _キー(s, KEYSYM["d"])
    assert _確定列(step) == [page.candidates[2]], f"d の確定: {_確定列(step)}"
    assert _転送列(step) == [], "ラベルのキーで改行（転送）が入った"
    assert _ページを読む(step) is None


@pytest.mark.e2e
@pytest.mark.fulldict
def test_SC2_次のページでもラベルのキーは表示中のページの位置の候補を確定する(
    fulldict_db, sekka_session_factory
):
    s = _session(sekka_session_factory, fulldict_db)
    _staged, first = _開く(s, "Kanji")
    page = _ページを読む(_ctrl(s, "n"))
    assert page is not None and page.candidates != first.candidates
    step = _キー(s, KEYSYM["a"])
    assert _確定列(step) == [page.candidates[0]], f"実測: {_確定列(step)}"


@pytest.mark.e2e
@pytest.mark.fulldict
def test_E2_候補の無い位置のラベルのキーは何もしない(fulldict_db, sekka_session_factory):
    s = _session(sekka_session_factory, fulldict_db)
    _staged, page = _開く(s, "chou>")
    assert len(page.candidates) < 7, f"最後のページに空きのある前提が崩れた: {page}"
    assert not page.has_next and not page.has_prev
    step = _キー(s, KEYSYM["l"])
    assert _確定列(step) == [] and _転送列(step) == [], "候補の無いラベルで何か出た"
    after = _ページを読む(step)
    assert after is None or after.candidates == page.candidates
    # まだ候補ウィンドウのまま: ラベルの a で先頭が確定する。
    assert _確定列(_キー(s, KEYSYM["a"])) == [page.candidates[0]]


@pytest.mark.e2e
@pytest.mark.fulldict
@pytest.mark.parametrize(
    "keysym, state, romaji",
    [
        pytest.param(KEYSYM["A"], SHIFT, "A", id="E3_大文字A"),
        pytest.param(KEYSYM["g"], 0, "g", id="E4_ラベルでないg"),
        pytest.param(KEYSYM["1"], 0, "1", id="E4_中段のときの数字1"),
    ],
)
def test_E3_E4_ラベルでないキーは今と同じく選んでいる候補を確定して次の入力になる(
    fulldict_db, sekka_session_factory, keysym, state, romaji
):
    """選んでいる候補を確定してから次の入力になる（第1候補の表示中に同じキーを押したときと
    同じ確定と次の入力）。"""
    s = _session(sekka_session_factory, fulldict_db)
    _打つ(s, "Kanji")
    _ctrl(s, "j")
    staged = _キー(s, keysym, state)
    _リセット(s)

    _staged, page = _開く(s, "Kanji")
    window = _キー(s, keysym, state)
    assert _確定列(window) == ["漢字"] == _確定列(staged), (
        f"ラベルでないキーの確定: {_確定列(window)} / 第1候補の表示中 {_確定列(staged)}"
    )
    assert _転送列(window) == _転送列(staged) == []
    assert _preedit(window) == _preedit(staged), (
        f"次の入力: {_preedit(window)!r} / 第1候補の表示中 {_preedit(staged)!r}"
    )
    assert _preedit(window), f"{romaji} が次の入力になっていない: {_preedit(window)!r}"


@pytest.mark.e2e
@pytest.mark.fulldict
def test_SC2_数字の設定では1ページ10件で数字のラベルが付き3で3番目を確定する(
    fulldict_db, sekka_session_factory
):
    s = _session(sekka_session_factory, fulldict_db)
    _設定(s, SelectionKeys=DIGITS)
    _staged, page = _開く(s, "Kanji")
    assert page.labels == [f"{k}. " for k in DIGITS], f"ラベル: {page}"
    assert len(page.candidates) == 10, f"1ページ10件でない: {page}"
    step = _キー(s, KEYSYM["3"])
    assert _確定列(step) == [page.candidates[2]], f"3 の確定: {_確定列(step)}"
    assert _転送列(step) == []

    # 数字のときの英字（E4）はラベルでなく、選んでいる候補を確定して次の入力になる。
    _staged, page = _開く(s, "Kanji")
    step = _キー(s, KEYSYM["a"])
    assert _確定列(step) == [page.selected], f"数字のときの a: {_確定列(step)}"
    assert _preedit(step) == "a", f"数字のときの a の次の入力: {_preedit(step)!r}"


@pytest.mark.e2e
@pytest.mark.fulldict
def test_N1_候補ウィンドウの外の英字と数字とCtrl_NとCtrl_PとEnterは今と同じ(
    fulldict_db, sekka_session_factory
):
    s = _session(sekka_session_factory, fulldict_db)
    # ローマ字の入力中の a・1 はバッファに入る。
    step = _打つ(s, "ka")
    assert _preedit(step) == "ka" and _確定列(step) == []
    step = _打つ(s, "1")
    assert _確定列(step) == [] and (_preedit(step) or "").startswith("ka"), (
        f"実測: {_preedit(step)!r}"
    )
    _リセット(s)

    # 第1候補の表示中の a はその語を確定して次のローマ字になる。
    _打つ(s, "Kanji")
    _ctrl(s, "j")
    step = _キー(s, KEYSYM["a"])
    assert _確定列(step) == ["漢字"] and _preedit(step) == "a"
    _リセット(s)

    # 第1候補の表示中の Ctrl-N・Ctrl-P はその語を確定してからアプリへ渡す。
    for letter in ("n", "p"):
        _打つ(s, "Kanji")
        _ctrl(s, "j")
        step = _ctrl(s, letter)
        assert _確定列(step) == ["漢字"], f"Ctrl-{letter}: {_確定列(step)}"
        assert len(_転送列(step)) == 1, f"Ctrl-{letter} が渡っていない"
        assert _ページを読む(step) is None

    # 何も無いときの Ctrl-N・Ctrl-P・Enter は消費しない。
    for keysym, state in ((KEYSYM["n"], CONTROL), (KEYSYM["p"], CONTROL), (RETURN, 0)):
        assert _押す(s, keysym, state) is False
        _観測(s)


# --- SC3: ページ送り -----------------------------------------------------------


@pytest.mark.e2e
@pytest.mark.fulldict
def test_SC3_Ctrl_JとCtrl_Nは次のページの先頭でCtrl_Pは前のページの先頭で端は反対の端(
    fulldict_db, sekka_session_factory
):
    s = _session(sekka_session_factory, fulldict_db)
    _staged, first = _開く(s, "Kanji")
    pages = _全ページ(s, first)
    assert len(pages) >= 3, f"Kanji のページが3つ未満: {len(pages)}"
    assert all(len(p) == 7 for p in pages[:-1]), "最後でないページが7件でない"

    # 開いたときは1ページ目の先頭。Ctrl-J・Ctrl-N で次のページの先頭へ。
    for letter, index in (("j", 1), ("n", 2), ("p", 1), ("p", 0)):
        step = _ctrl(s, letter)
        page = _ページを読む(step)
        assert page is not None and page.candidates == pages[index], (
            f"Ctrl-{letter} の後のページが {index} 番目でない: {page}"
        )
        assert page.cursor == 0 and page.labels == [f"{k}. " for k in HOME_ROW[: len(page.candidates)]]
        assert _preedit(step) == pages[index][0], f"プリエディットがページの先頭でない: {_preedit(step)!r}"
        # N9: ページを移っても何も確定・転送しない。
        assert _確定列(step) == [] and _転送列(step) == []

    # 最初のページの前は最後のページ、最後のページの次は最初のページ。
    page = _ページを読む(_ctrl(s, "p"))
    assert page is not None and page.candidates == pages[-1] and page.cursor == 0
    page = _ページを読む(_ctrl(s, "j"))
    assert page is not None and page.candidates == pages[0] and page.cursor == 0


@pytest.mark.e2e
@pytest.mark.fulldict
def test_E1_1ページしかないときの次と前は同じページの先頭(fulldict_db, sekka_session_factory):
    s = _session(sekka_session_factory, fulldict_db)
    _staged, page = _開く(s, "chou>")
    assert not page.has_next and not page.has_prev, f"1ページの前提が崩れた: {page}"
    for letter in ("j", "n", "p"):
        step = _ctrl(s, letter)
        after = _ページを読む(step)
        assert after is not None and after.candidates == page.candidates and after.cursor == 0
        assert _確定列(step) == [] and _転送列(step) == []


@pytest.mark.e2e
@pytest.mark.fulldict
@pytest.mark.parametrize("cancel", ["Esc", "Ctrl-G"])
def test_E7_ページを移った後のEscとCtrl_Gは選び直しを始める前の候補に戻る(
    fulldict_db, sekka_session_factory, cancel
):
    s = _session(sekka_session_factory, fulldict_db)
    staged, _first = _開く(s, "Kanji")
    _ctrl(s, "n")
    _ctrl(s, "n")
    step = _キー(s, ESCAPE) if cancel == "Esc" else _ctrl(s, "g")
    assert _preedit(step) == staged, f"{cancel} で始める前の候補に戻らない: {_preedit(step)!r}"
    assert _確定列(step) == [] and _転送列(step) == []
    assert _ページを読む(step) is None


@pytest.mark.e2e
@pytest.mark.fulldict
def test_E8_ヒントで絞り込んだ候補はページに分かれる(fulldict_db, sekka_session_factory):
    """`Kou;ku` の候補は、こうの候補のうち く の候補の字を持つものだけで、7件ずつの
    ページに分かれる。"""
    s = _session(sekka_session_factory, fulldict_db)
    _staged, first = _開く(s, "Kou;ku")
    assert len(first.candidates) == 7 and first.has_next, f"絞り込んだ候補が2ページ以上でない: {first}"
    pages = _全ページ(s, first)
    assert len(pages) >= 2
    assert all(len(p) == 7 for p in pages[:-1]), f"最後でないページが7件でない: {pages}"
    chars = _ヒントの字("く")
    narrowed = [c for p in pages for c in p]
    assert all(set(c) & chars for c in narrowed), f"く の字を持たない候補がある: {narrowed}"
    # ページの先頭を選んだまま、ラベルで2ページ目の候補を確定できる。
    page = _ページを読む(_ctrl(s, "n"))
    assert page is not None and page.candidates == pages[1]
    assert _確定列(_キー(s, KEYSYM["s"])) == [pages[1][1]]


# --- SC4: 並びと設定 -----------------------------------------------------------


@pytest.mark.e2e
@pytest.mark.fulldict
def test_SC4_GetConfigに2つの項目があり既定は中段と縦(fulldict_db, sekka_session_factory):
    s = _session(sekka_session_factory, fulldict_db)
    value, desc = get_config(s.conn, SEKKA_ADDON_URI)
    assert value[1]["SelectionKeys"] == ("s", HOME_ROW), f"実測: {value[1].get('SelectionKeys')}"
    assert value[1]["CandidateLayout"] == ("s", "Vertical"), (
        f"実測: {value[1].get('CandidateLayout')}"
    )
    options = {opt[0]: opt for _group, opts in desc for opt in opts}
    assert "SelectionKeys" in options and "CandidateLayout" in options, f"desc: {list(options)}"
    assert options["SelectionKeys"][3] == ("s", HOME_ROW)
    assert options["CandidateLayout"][3] == ("s", "Vertical")


@pytest.mark.e2e
@pytest.mark.fulldict
def test_SC4_E9_並びと選ぶキーは再起動せずに次に開く候補ウィンドウから効く(
    fulldict_db, sekka_session_factory
):
    s = _session(sekka_session_factory, fulldict_db)
    _staged, page = _開く(s, "Kanji")
    assert page.layout == VERTICAL, f"既定の並びが縦でない: {page.layout}"
    assert len(page.candidates) == 7

    # 候補ウィンドウを開いている間に変える（E9）。
    _設定(s, CandidateLayout="Horizontal", SelectionKeys=DIGITS)
    _リセット(s)
    _staged, page = _開く(s, "Kanji")
    assert page.layout == HORIZONTAL, f"横にした並びが効いていない: {page.layout}"
    assert page.labels == [f"{k}. " for k in DIGITS] and len(page.candidates) == 10, f"{page}"

    _設定(s, CandidateLayout="Vertical", SelectionKeys=HOME_ROW)
    _リセット(s)
    _staged, page = _開く(s, "Kanji")
    assert page.layout == VERTICAL
    assert page.labels == [f"{k}. " for k in HOME_ROW] and len(page.candidates) == 7
