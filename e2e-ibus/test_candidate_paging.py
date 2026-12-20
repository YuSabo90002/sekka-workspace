"""候補表のラベル・ページ送り・Enter（M030、SC1・E1・E2・E3）: 隔離した ibus-daemon を通った候補表を読む。

期待は fcitx5 版の E2E（`e2e/test_candidate_paging.py`）から、同じ打鍵列と同じ期待で写した。
観測点の対応: fcitx5 の `UpdateClientSideUI` の候補・選択の位置・ラベル → `lookup_state()` の
`candidates`・`cursor_pos`・`labels`、client preedit → `events` の `preedit`、`CommitString` →
`commit`、`ForwardKey`（アプリへ渡したキー）→ `ProcessKeyEvent` の返答が False。fcitx5 版で
候補ウィンドウが閉じているとき（第1候補の表示中など）は `lookup_state()` が None。

辞書はフル辞書（`fulldict_db`、SKK-JISYO.L 由来）。`Kanji` の候補は3ページ以上、接頭辞の
`chou>` の候補（超・長と生成候補の6件）は1ページに収まり、ヒントで絞り込んだ `Kou;ku` の候補は
2ページ以上になる。候補が1つだけの形（E2）は、`dict_from_skk` の小さな辞書（かんじ /漢字/幹事/、
じ /字/）でヒントの `Kanji;ji` が 漢字 だけに絞られる読みで見る。

写さなかった fcitx5 版のテスト（task の Log にも並べる）:
- `test_SC1_E6_単語登録の候補ウィンドウでは…`: 単語登録（Ctrl-R）は M031。
- `test_SC2_数字の設定では1ページ10件で…`・`test_SC4_GetConfigに2つの項目があり…`・
  `test_SC4_E9_並びと選ぶキーは再起動せずに…`: 選択キー・並びの設定は M031。

このファイルの補助（`_打つ`・`_押す`・`_ctrl`・`_開く`・`_全ページ` など）は、
`test_reselect_and_cancel.py`・`test_kana_switch.py` も import して使う。各テストの後に、
エンジンを含む daemon のログに打ったローマ字・候補・確定の文が無いこと（N1）を確かめる。
"""

from __future__ import annotations

import dataclasses
from typing import Callable, Iterator, List, Optional, Set

import pytest

from ibus_helpers import (
    CONTROL_MASK,
    KEYVAL_ESCAPE,
    KEYVAL_RETURN,
    SHIFT_MASK,
    IBusSession,
    LookupTable,
    keycode_of,
)

pytestmark = pytest.mark.e2e_ibus

#: 選択キー `asdfjkl` のラベル（IBusText の本文そのまま。末尾の空白を含む）。
LABELS = ("a. ", "s. ", "d. ", "f. ", "j. ", "k. ", "l. ")
HOME_ROW = "asdfjkl"
#: IBus の向き（IBusOrientation）の縦。
ORIENTATION_VERTICAL = 1
#: ページを集めるときの上限。
_ページの上限 = 200
#: 「届かないこと」を見る長さ（秒）。キーが素通しになったときに、表示の信号が来ないことを見る。
_素通しの待ち = 0.3

#: `ibus_helpers.keycode_of` に無い、テストで打つ文字の (keyval, evdev の keycode, state)。
_ほかのキー = {
    ">": (0x3E, 52, SHIFT_MASK),
    ".": (0x2E, 52, 0),
    "1": (0x31, 2, 0),
    "2": (0x32, 3, 0),
    "3": (0x33, 4, 0),
}

#: 候補が1つだけの形（E2）を見る小さな辞書。
SINGLE_DICT_SKK = """;; 候補が1つだけの候補表の形を見る（e2e-ibus/test_candidate_paging.py）。
かんじ /漢字/幹事/
じ /字/
"""

#: `Kanji` のフル辞書（SKK-JISYO.L の pin の版）での最初のページ。学習の無い隔離 HOME での
#: libsekka の順（fcitx5 版の E2E と同じく先頭は 漢字）。
KANJI_FIRST_PAGE = ("漢字", "幹事", "監事", "感じ", "寛治", "莞爾", "完爾")


# --- 補助 ------------------------------------------------------------------


@dataclasses.dataclass
class 結果:
    """1つの操作の後に届いたもの。

    `reply` は押しの返答（False はアプリへキーが渡った）。`preedit` はこの操作で届いた最後の
    プリエディットの本文（届かなければ None）。`lookup` は操作の後に見えている候補表、
    `lookup_visible` はこの操作で届いた最後の `UpdateLookupTable` の visible（届かなければ None）。
    """

    reply: bool
    commits: List[str]
    preedit: Optional[str]
    lookup: Optional[LookupTable]
    lookup_visible: Optional[bool]

    @property
    def selected(self) -> Optional[str]:
        if self.lookup is None:
            return None
        if 0 <= self.lookup.cursor_pos < len(self.lookup.candidates):
            return self.lookup.candidates[self.lookup.cursor_pos]
        return None


class 運転:
    """1つの IBusSession を打鍵ごとに動かし、ログの検査（N1）に使う中身を覚える。"""

    def __init__(self, session: IBusSession) -> None:
        self.s = session
        self._secrets: Set[str] = set()

    def remember(self, *texts: str) -> None:
        for text in texts:
            # 1〜3 文字の英字（`a`・`ka` など）はログの英語の文に偶然あるので数えない。
            if text and (len(text) >= 4 or (not text.isascii() and len(text) >= 2)):
                self._secrets.add(text)

    def _結果(self, reply: bool) -> 結果:
        s = self.s
        commits = [e[1] for e in s.events if e[0] == "commit"]
        preedits = [e[1] for e in s.events if e[0] == "preedit"]
        lookups = [e for e in s.ui_events if e[0] == "lookup"]
        lookup = s.lookup_state()
        self.remember(*commits, *preedits)
        if lookup is not None:
            self.remember(*lookup.candidates)
        return 結果(
            reply=reply,
            commits=commits,
            preedit=preedits[-1] if preedits else None,
            lookup=lookup,
            lookup_visible=lookups[-1][2] if lookups else None,
        )

    def _待つ(self, views: int, reply: bool, view: Optional[bool], what: str) -> None:
        """表示（UpdateLookupTable と、その後の UpdateAuxiliaryText）が `views` 個届くまで待つ。

        `view` が None なら、返答が True のとき届くのを待ち、False のときは届かないことを見る。
        """
        expect = reply if view is None else view
        if expect:
            assert self.s.wait_until(lambda x: _表示の数(x) >= views), (
                f"{what}: 表示が届かない: {self.s.events} {self.s.ui_events}"
            )
        else:
            self.s.wait_for(_素通しの待ち)
            assert self.s.ui_events == [] and all(e[0] == "reply" for e in self.s.events), (
                f"{what}: 素通しのはずが何か届いた: {self.s.events} {self.s.ui_events}"
            )

    def 押す(self, keyval: int, state: int = 0, *, view: Optional[bool] = None, keycode: Optional[int] = None) -> 結果:
        """1つのキーを押して離し、届いたものを返す。"""
        self.s.clear_events()
        code = keycode_of(keyval) if keycode is None else keycode
        reply, _released = self.s.tap(keyval, code, state)
        self._待つ(1, reply, view, f"keyval {keyval:#x} state {state:#x}")
        return self._結果(reply)

    def 文字(self, ch: str, *, view: Optional[bool] = None) -> 結果:
        """1文字（英字・`;`・`/` と `_ほかのキー` の文字）を GTK と同じ keyval・state で押す。"""
        if ch in _ほかのキー:
            keyval, keycode, state = _ほかのキー[ch]
            return self.押す(keyval, state, view=view, keycode=keycode)
        return self.押す(ord(ch), SHIFT_MASK if ch.isupper() else 0, view=view)

    def 打つ(self, text: str) -> 結果:
        """文字列を1文字ずつ打つ。どの押しも消費されることを確かめ、全体で届いたものを返す。"""
        self.remember(text)
        self.s.clear_events()
        replies = []
        for i, ch in enumerate(text):
            if ch in _ほかのキー:
                keyval, keycode, state = _ほかのキー[ch]
            else:
                keyval, keycode, state = ord(ch), keycode_of(ord(ch)), SHIFT_MASK if ch.isupper() else 0
            reply, _released = self.s.tap(keyval, keycode, state)
            replies.append(reply)
            assert self.s.wait_until(lambda x, n=i + 1: _表示の数(x) >= n), (
                f"{text} の {ch!r} の表示が届かない: {self.s.ui_events}"
            )
        assert replies == [True] * len(text), f"{text} の押しが消費されていない: {replies}"
        return self._結果(True)

    def ctrl(self, letter: str, *, view: Optional[bool] = None) -> 結果:
        return self.押す(ord(letter), CONTROL_MASK, view=view)

    def enter(self, *, view: Optional[bool] = None) -> 結果:
        return self.押す(KEYVAL_RETURN, view=view)

    def esc(self, *, view: Optional[bool] = None) -> 結果:
        return self.押す(KEYVAL_ESCAPE, view=view)

    def ログに中身が無い(self) -> None:
        """N1: エンジンを含む daemon のログに、打ったローマ字・候補・プリエディット・確定の文が無い。"""
        log = self.s.daemon_log.read_text(encoding="utf-8", errors="replace")
        leaked = sorted(secret for secret in self._secrets if secret in log)
        assert leaked == [], f"ログに打鍵か候補か確定の中身が出ている: {leaked}"
        assert "panic" not in log, f"エンジンがパニックを捕捉した:\n{log}"


def _表示の数(session: IBusSession) -> int:
    """`ui_events` の中の、UpdateAuxiliaryText が後に続いた UpdateLookupTable の数（1回の表示の書き出しの数）。"""
    count = 0
    pending = False
    for event in session.ui_events:
        if event[0] == "lookup":
            pending = True
        elif event[0] == "aux" and pending:
            count += 1
            pending = False
    return count


@pytest.fixture()
def drive(ibus_sekka_factory) -> Iterator[Callable[[object], 運転]]:
    """マスター辞書を渡すと、その辞書の隔離した IBus の一式を動かす `運転` を返す関数。

    テストの後に、daemon のログに中身が無いこと（N1）を確かめる。
    """
    made: List[運転] = []

    def start(master_dict) -> 運転:
        d = 運転(ibus_sekka_factory(master_dict))
        made.append(d)
        return d

    yield start
    for d in made:
        d.ログに中身が無い()


def assert_page_shape(page: Optional[LookupTable], what: str = "") -> LookupTable:
    """E3: 候補表が libsekka の今のページの形（7件まで、ラベルは先頭からその数、page_size 7、縦）。"""
    assert page is not None, f"{what}: 候補表が見えない"
    assert 1 <= len(page.candidates) <= 7, f"{what}: {page}"
    assert page.labels == LABELS[: len(page.candidates)], f"{what}: ラベル: {page}"
    assert page.page_size == 7, f"{what}: {page}"
    assert page.orientation == ORIENTATION_VERTICAL, f"{what}: {page}"
    assert page.cursor_visible is True and page.round is False, f"{what}: {page}"
    return page


def assert_hidden(step: 結果, what: str) -> None:
    """E2: 候補表が見えず、この操作で届いた最後の UpdateLookupTable の visible が False。"""
    assert step.lookup is None, f"{what}: 候補表が見える: {step.lookup}"
    assert step.lookup_visible is False, f"{what}: 最後の UpdateLookupTable の visible: {step.lookup_visible}"


def 開く(d: 運転, text: str) -> tuple:
    """`text` を打って Ctrl-J で第1候補を置き、もう一度の Ctrl-J で候補表を開く。

    (第1候補, 開いたページの結果) を返す。
    """
    d.打つ(text)
    staged = d.ctrl("j")
    assert staged.reply is True and staged.preedit, f"{text} + Ctrl-J で第1候補が出ない: {staged}"
    assert_hidden(staged, f"{text} の第1候補の表示中")
    opened = d.ctrl("j")
    assert opened.reply is True and opened.commits == [], f"{text} の候補表を開く Ctrl-J: {opened}"
    assert_page_shape(opened.lookup, f"{text} の候補表")
    assert opened.lookup.cursor_pos == 0, f"開いた直後に先頭を選んでいない: {opened.lookup}"
    return staged.preedit, opened


def 全ページ(d: 運転, first: LookupTable) -> List[tuple]:
    """開いた直後のページ `first` から Ctrl-N で1ページずつ進め、最初のページに戻るまでのページの列を返す。

    読んだ後は最初のページにいる。
    """
    pages = [first.candidates]
    for _ in range(_ページの上限):
        step = d.ctrl("n")
        page = assert_page_shape(step.lookup, "Ctrl-N の後")
        assert page.cursor_pos == 0, f"Ctrl-N の後にページの先頭を選んでいない: {page}"
        assert step.commits == [] and step.reply is True
        if page.candidates == pages[0]:
            return pages
        pages.append(page.candidates)
    pytest.fail(f"候補のページが {_ページの上限} を超えた")


# --- SC1: 候補表の Enter・Ctrl-M -----------------------------------------------


@pytest.mark.parametrize(
    "keyval, state", [pytest.param(KEYVAL_RETURN, 0, id="Enter"), pytest.param(ord("m"), CONTROL_MASK, id="Ctrl-M")]
)
def test_SC1_候補表のEnterとCtrlMは選んでいる候補を確定してキーを渡し第1候補の表示中と同じ形(
    fulldict_db, drive, keyval, state
):
    d = drive(fulldict_db)
    # 第1候補の表示中のキー（今と同じ）。
    d.打つ("Kanji")
    assert d.ctrl("j").preedit == "漢字"
    staged = d.押す(keyval, state, view=True)
    assert staged.commits == ["漢字"], f"第1候補の表示中の確定: {staged}"
    assert staged.reply is False, f"第1候補の表示中にキーが渡っていない: {staged}"

    # 候補表（Kanji Ctrl-J Ctrl-J）のキー。
    _staged, opened = 開く(d, "Kanji")
    assert opened.selected == "漢字"
    window = d.押す(keyval, state, view=True)
    # 改行だけを送って候補を捨てない。確定してから同じキーを渡す。
    assert window.commits == staged.commits and window.reply is staged.reply, (window, staged)
    assert_hidden(window, "確定の後")
    assert window.preedit == "", f"確定の後のプリエディット: {window.preedit!r}"


def test_SC1_ローマ字の入力中のEnterは今と同じくローマ字を確定して渡す(fulldict_db, drive):
    d = drive(fulldict_db)
    d.打つ("Kanji")
    step = d.enter(view=True)
    assert step.commits == ["Kanji"], f"実測: {step}"
    assert step.reply is False


@pytest.mark.parametrize("how", ["ラベル", "Enter"])
def test_E5_ラベルやEnterで確定した後のCtrlJは選び直しを始めない(fulldict_db, drive, how):
    d = drive(fulldict_db)
    _staged, opened = 開く(d, "Kanji")
    if how == "ラベル":
        step = d.文字("s")
        assert step.commits == [opened.lookup.candidates[1]] and step.reply is True
    else:
        step = d.enter(view=True)
        assert step.commits == ["漢字"]
    assert_hidden(step, f"{how}で確定した後")
    step = d.ctrl("j")
    assert step.lookup is None, f"確定した語の選び直しが始まった: {step.lookup}"
    assert step.commits == [], f"確定した語が二度確定した: {step.commits}"


# --- SC2: ラベルと選ぶキー -----------------------------------------------------


def test_SC2_既定は中段のラベルで1ページ7件でラベルのキーはその位置の候補を確定し改行しない(fulldict_db, drive):
    d = drive(fulldict_db)
    _staged, opened = 開く(d, "Kanji")
    page = opened.lookup
    assert page.labels == LABELS and len(page.candidates) == 7, f"ラベル: {page}"
    assert page.cursor_pos == 0
    step = d.文字("d")
    assert step.commits == [page.candidates[2]], f"d の確定: {step}"
    assert step.reply is True, "ラベルのキーがアプリへ渡った（改行などが入りうる）"
    assert_hidden(step, "ラベルで確定した後")


def test_SC2_次のページでもラベルのキーは表示中のページの位置の候補を確定する(fulldict_db, drive):
    d = drive(fulldict_db)
    _staged, opened = 開く(d, "Kanji")
    page = assert_page_shape(d.ctrl("n").lookup, "Ctrl-N の後")
    assert page.candidates != opened.lookup.candidates
    step = d.文字("a")
    assert step.commits == [page.candidates[0]], f"実測: {step}"
    assert step.reply is True, "ラベルのキーがアプリへ渡った"
    assert_hidden(step, "次のページのラベルで確定した後")


def test_E2_候補の無い位置のラベルのキーは何もしない(fulldict_db, drive):
    d = drive(fulldict_db)
    _staged, opened = 開く(d, "chou>")
    page = opened.lookup
    assert len(page.candidates) < 7, f"最後のページに空きのある前提が崩れた: {page}"
    step = d.文字("l")
    assert step.commits == [] and step.reply is True, f"候補の無いラベルで何か出た: {step}"
    assert step.lookup is None or step.lookup.candidates == page.candidates
    # まだ候補表のまま: ラベルの a で先頭が確定する。
    assert d.文字("a").commits == [page.candidates[0]]


@pytest.mark.parametrize(
    "ch", [pytest.param("A", id="E3_大文字A"), pytest.param("g", id="E4_ラベルでないg"), pytest.param("1", id="E4_数字1")]
)
def test_E3_E4_ラベルでないキーは今と同じく選んでいる候補を確定して次の入力になる(fulldict_db, drive, ch):
    """選んでいる候補を確定してから次の入力になる（第1候補の表示中に同じキーを押したときと同じ確定と次の入力）。"""
    d = drive(fulldict_db)
    d.打つ("Kanji")
    d.ctrl("j")
    staged = d.文字(ch)
    d.s.reset()

    _staged, _opened = 開く(d, "Kanji")
    window = d.文字(ch)
    assert window.commits == ["漢字"] == staged.commits, f"ラベルでないキーの確定: {window} / {staged}"
    assert window.reply is staged.reply is True
    assert window.preedit == staged.preedit, f"次の入力: {window.preedit!r} / {staged.preedit!r}"
    assert window.preedit, f"{ch} が次の入力になっていない: {window.preedit!r}"
    assert_hidden(window, "ラベルでないキーの後")


def test_N1_候補表の外の英字と数字とCtrlNとCtrlPとEnterは今と同じ(fulldict_db, drive):
    d = drive(fulldict_db)
    # ローマ字の入力中の a・1 はバッファに入る。
    step = d.打つ("ka")
    assert step.preedit == "ka" and step.commits == []
    step = d.文字("1")
    assert step.commits == [] and (step.preedit or "").startswith("ka"), f"実測: {step.preedit!r}"
    d.s.reset()

    # 第1候補の表示中の a はその語を確定して次のローマ字になる。
    d.打つ("Kanji")
    d.ctrl("j")
    step = d.文字("a")
    assert step.commits == ["漢字"] and step.preedit == "a"
    d.s.reset()

    # 第1候補の表示中の Ctrl-N・Ctrl-P はその語を確定してからアプリへ渡す。
    for letter in ("n", "p"):
        d.打つ("Kanji")
        d.ctrl("j")
        step = d.ctrl(letter, view=True)
        assert step.commits == ["漢字"], f"Ctrl-{letter}: {step}"
        assert step.reply is False, f"Ctrl-{letter} が渡っていない"
        assert_hidden(step, f"Ctrl-{letter} の後")

    # 何も無いときの Ctrl-N・Ctrl-P・Enter は消費しない（何も送らない）。
    for keyval, state in ((ord("n"), CONTROL_MASK), (ord("p"), CONTROL_MASK), (KEYVAL_RETURN, 0)):
        assert d.押す(keyval, state, view=False).reply is False


# --- SC3・E1・E3: ページ送り --------------------------------------------------------


def test_SC3_E1_E3_CtrlJとCtrlNは次のページの先頭でCtrlPは前のページの先頭で端は反対の端(fulldict_db, drive):
    d = drive(fulldict_db)
    _staged, opened = 開く(d, "Kanji")
    # E3: 最初のページは libsekka の順のまま（並べ替え・絞り込みをしない）。
    assert opened.lookup.candidates == KANJI_FIRST_PAGE, f"最初のページ: {opened.lookup}"
    assert opened.preedit in (None, "漢字")
    pages = 全ページ(d, opened.lookup)
    assert len(pages) >= 3, f"Kanji のページが3つ未満: {len(pages)}"
    assert all(len(p) == 7 for p in pages[:-1]), "最後でないページが7件でない"
    # E3: 前後のページの候補を含まない（今のページだけ）。
    for before, after in zip(pages, pages[1:]):
        assert not set(before) & set(after), f"隣のページの候補が混じっている: {before} / {after}"

    # 開いたときは1ページ目の先頭。Ctrl-J・Ctrl-N で次のページの先頭へ、Ctrl-P で前のページの先頭へ。
    for letter, index in (("j", 1), ("n", 2), ("p", 1), ("p", 0)):
        step = d.ctrl(letter)
        page = assert_page_shape(step.lookup, f"Ctrl-{letter} の後")
        assert page.candidates == pages[index], f"Ctrl-{letter} の後のページが {index} 番目でない: {page}"
        assert page.cursor_pos == 0, page
        assert step.preedit == pages[index][0], f"プリエディットがページの先頭でない: {step.preedit!r}"
        # ページを移っても何も確定せず、キーはアプリへ渡らない。
        assert step.commits == [] and step.reply is True

    # E1: 最初のページの前は最後のページ、最後のページの次は最初のページ（Ctrl-J でも Ctrl-N でも）。
    for letter in ("j", "n"):
        step = d.ctrl("p")
        page = assert_page_shape(step.lookup, "最初のページの Ctrl-P")
        assert page.candidates == pages[-1] and page.cursor_pos == 0, f"最初のページの前: {page}"
        assert page.labels == LABELS[: len(pages[-1])], page
        assert step.preedit == pages[-1][0] and step.commits == [] and step.reply is True
        step = d.ctrl(letter)
        page = assert_page_shape(step.lookup, f"最後のページの Ctrl-{letter}")
        assert page.candidates == pages[0] and page.cursor_pos == 0, f"最後のページの次: {page}"
        assert page.labels == LABELS
        assert step.preedit == pages[0][0] and step.commits == [] and step.reply is True


def test_E1_1ページしかないときの次と前は同じページの先頭(fulldict_db, drive):
    d = drive(fulldict_db)
    _staged, opened = 開く(d, "chou>")
    page = opened.lookup
    for letter in ("j", "n", "p"):
        step = d.ctrl(letter)
        after = assert_page_shape(step.lookup, f"Ctrl-{letter} の後")
        assert after.candidates == page.candidates and after.cursor_pos == 0, after
        assert after.labels == page.labels
        assert step.commits == [] and step.reply is True


@pytest.mark.parametrize("cancel", ["Esc", "Ctrl-G"])
def test_E7_E2_ページを移った後のEscとCtrlGは選び直しを始める前の候補に戻り候補表を隠す(fulldict_db, drive, cancel):
    d = drive(fulldict_db)
    staged, _opened = 開く(d, "Kanji")
    d.ctrl("n")
    d.ctrl("n")
    step = d.esc() if cancel == "Esc" else d.ctrl("g")
    assert step.preedit == staged, f"{cancel} で始める前の候補に戻らない: {step.preedit!r}"
    assert step.commits == [] and step.reply is True
    assert_hidden(step, f"{cancel} の後")


def test_E8_ヒントで絞り込んだ候補はページに分かれる(fulldict_db, drive):
    """`Kou;ku` の候補は、こうの候補のうち く の候補の字を持つものだけで、7件ずつのページに分かれる。"""
    d = drive(fulldict_db)
    _staged, opened = 開く(d, "Kou;ku")
    first = opened.lookup
    assert len(first.candidates) == 7, f"絞り込んだ候補が2ページ以上でない: {first}"
    pages = 全ページ(d, first)
    assert len(pages) >= 2
    assert all(len(p) == 7 for p in pages[:-1]), f"最後でないページが7件でない: {pages}"
    # ページの先頭を選んだまま、ラベルで2ページ目の候補を確定できる。
    page = d.ctrl("n").lookup
    assert page is not None and page.candidates == pages[1]
    assert d.文字("s").commits == [pages[1][1]]


# --- E2: 候補の無い状態・候補が1つだけのとき -----------------------------------------------


def test_E2_ローマ字の間と第1候補の表示中と確定と取消の後は候補表を出さない(fulldict_db, drive):
    d = drive(fulldict_db)
    # 能力に候補表のビットが入っている（入っていなければ「出ないこと」が偽の合格になる）。
    assert d.s.capabilities & (1 << 2), f"capabilities: {d.s.capabilities:#x}"

    for ch in "Kanji":
        assert_hidden(d.文字(ch), f"ローマ字の {ch} を打っている間")
    assert_hidden(d.ctrl("j"), "第1候補の表示中")

    # ラベルで確定した後・Enter で確定した後。
    assert_page_shape(d.ctrl("j").lookup, "候補表")
    assert_hidden(d.文字("a"), "ラベルで確定した後")
    開く(d, "Kanji")
    assert_hidden(d.enter(view=True), "Enter で確定した後")

    # Esc・Ctrl-G で取り消した後（第1候補の表示に戻る）。
    for cancel in ("Esc", "Ctrl-G"):
        d.s.reset()
        開く(d, "Kanji")
        step = d.esc() if cancel == "Esc" else d.ctrl("g")
        assert step.preedit == "漢字"
        assert_hidden(step, f"{cancel} で取り消した後")


def test_E2_候補が1つだけの候補表は候補1つとラベルa1つとpage_size7(dict_from_skk, drive):
    d = drive(dict_from_skk("single-candidate", SINGLE_DICT_SKK))
    staged, opened = 開く(d, "Kanji;ji")
    assert staged == "漢字"
    page = opened.lookup
    assert page.candidates == ("漢字",), f"候補が1つだけの前提が崩れた: {page}"
    assert page.labels == ("a. ",) and page.page_size == 7 and page.cursor_pos == 0, page
    # 1ページだけなので、送っても同じページの先頭のまま。
    for letter in ("j", "n", "p"):
        after = assert_page_shape(d.ctrl(letter).lookup, f"Ctrl-{letter} の後")
        assert after == page, after
    step = d.文字("a")
    assert step.commits == ["漢字"] and step.reply is True
    assert_hidden(step, "1つだけの候補を確定した後")
