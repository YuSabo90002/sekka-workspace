"""選び直しと取消（M030、SC1）: 隔離した ibus-daemon で、選び直しの間と第1候補の表示中のキーを確かめる。

期待は fcitx5 版の E2E（`e2e/test_key_operations.py`・`e2e/test_staged_kana_switch.py` の選び直しの
スペースと `q`・`e2e/test_candidate_ui.py`）から、同じ打鍵列と同じ期待で写した。観測点の対応は
`test_candidate_paging.py` と同じ（`ForwardKey` は `ProcessKeyEvent` の返答が False）。

辞書: `test_key_operations.py`・`test_candidate_ui.py` が使う fcitx5 版のミニ辞書（`mini_dict_db`
の元の `libsekka/tests/fixtures/mini-dict.skk`）を `dict_from_skk` で同じに変換したものと、
`test_staged_kana_switch.py` が使うフル辞書（`fulldict_db`）。

写さなかった fcitx5 版のテスト（task の Log にも並べる）:
- `test_key_operations.py` の `test_確定表示状態のヒントのキーは確定せず元のローマ字にセミコロンを足す`:
  ヒントの行は T006（`e2e-ibus/test_hint_*.py`）が持つ。
- `test_key_operations.py` の `_assert_common_invariants` の `DeleteSurroundingText` の検査: IBus の
  エンジンは周りの文字を消す信号を持たず、`events` にも記録の種類が無い。
- `test_candidate_ui.py` の `test_候補ウィンドウのレイアウトヒントがVerticalである`: 縦（orientation 1）は
  `test_candidate_paging.py` の `assert_page_shape` が全ページで確かめる。
- `test_staged_kana_switch.py` の `test_変換キーをスペースにすると…`: 変換キーの設定は M031。
"""

from __future__ import annotations

import pathlib

import pytest

from ibus_helpers import CONTROL_MASK, KEYVAL_BACKSPACE, KEYVAL_ESCAPE, KEYVAL_RETURN, KEYVAL_SPACE, SHIFT_MASK
from test_candidate_paging import assert_hidden, assert_page_shape, drive, 開く  # noqa: F401（drive は fixture）

pytestmark = pytest.mark.e2e_ibus

_MINI_DICT = pathlib.Path(__file__).resolve().parents[1] / "libsekka" / "tests" / "fixtures" / "mini-dict.skk"

KEYVAL_TAB = 0xFF09
KEYVAL_RIGHT = 0xFF53

#: 選び直しの間と第1候補の表示中に押す、英字以外のキーの (keyval, evdev の keycode, state)。US 配列で
#: GTK が IBus に渡すのと同じ組（記号の Shift を含む）。
_記号 = {
    "1": (0x31, 2, 0),
    "2": (0x32, 3, 0),
    ".": (0x2E, 52, 0),
    ",": (0x2C, 51, 0),
    "@": (0x40, 3, SHIFT_MASK),
    ":": (0x3A, 39, SHIFT_MASK),
    "!": (0x21, 2, SHIFT_MASK),
    "[": (0x5B, 26, 0),
    "]": (0x5D, 27, 0),
    "?": (0x3F, 53, SHIFT_MASK),
    "'": (0x27, 40, 0),
    "-": (0x2D, 12, 0),
}


@pytest.fixture(scope="session")
def mini_dict(dict_from_skk) -> pathlib.Path:
    return dict_from_skk("mini-dict", _MINI_DICT.read_text(encoding="utf-8"))


def _記号を押す(d, ch: str):
    keyval, keycode, state = _記号[ch]
    return d.押す(keyval, state, keycode=keycode)


def _選び直しに入る(d, romaji: str = "Nihongo", expected: str = "日本語"):
    """ローマ字 → Ctrl-J（第1候補の表示中）→ もう一度の Ctrl-J で選び直しに入る。開いたページを返す。"""
    staged, opened = 開く(d, romaji)
    assert staged == expected, f"{romaji} の第1候補: {staged!r}"
    page = opened.lookup
    assert page.cursor_pos == 0 and page.candidates[0] == expected, page
    return page


def _第1候補にする(d, romaji: str = "Nihongo", expected: str = "日本語") -> None:
    d.打つ(romaji)
    step = d.ctrl("j")
    assert step.reply is True and step.preedit == expected and step.commits == [], step
    assert_hidden(step, f"{romaji} の第1候補の表示中")


# --- 1ページだけのときのページ送り（test_key_operations.py の A） -----------------------------------


@pytest.mark.parametrize("letter", ["j", "n", "p"])
def test_選び直しで1ページだけならCtrlJとCtrlNとCtrlPは同じページの先頭を選ぶ(mini_dict, drive, letter):
    d = drive(mini_dict)
    page = _選び直しに入る(d)
    assert 2 <= len(page.candidates) <= 7, f"1ページに収まる候補を前提にしている: {page}"

    step = d.ctrl(letter)
    after = assert_page_shape(step.lookup, f"Ctrl-{letter} の後")
    assert after.candidates == page.candidates, "候補の列は変わらないはず"
    assert after.cursor_pos == 0, f"Ctrl-{letter}: 1ページだけなのに先頭以外を選んだ"
    assert step.preedit == page.candidates[0]
    assert step.commits == [] and step.reply is True


# --- 確定と取消（test_key_operations.py の B） ---------------------------------------------------


@pytest.mark.parametrize(
    "keyval, state", [pytest.param(KEYVAL_RETURN, 0, id="Enter"), pytest.param(ord("m"), CONTROL_MASK, id="Ctrl-M")]
)
def test_選び直しの確定キーは選んでいる候補を確定してキーを渡す(mini_dict, drive, keyval, state):
    d = drive(mini_dict)
    page = _選び直しに入る(d)
    step = d.押す(keyval, state, view=True)
    assert step.commits == [page.candidates[page.cursor_pos]], f"確定キーで選んだ候補が確定しない: {step}"
    assert step.reply is False, "確定キーがアプリへ渡っていない"
    assert step.preedit == ""
    assert_hidden(step, "確定の後")


@pytest.mark.parametrize("cancel", ["Ctrl-G", "Esc"])
def test_選び直しの取消キーは元の第1候補に戻す(mini_dict, drive, cancel):
    d = drive(mini_dict)
    page = _選び直しに入る(d)
    d.ctrl("j")
    step = d.esc() if cancel == "Esc" else d.ctrl("g")
    assert step.commits == [], f"{cancel}: 取消で確定した: {step}"
    assert step.reply is True
    assert step.preedit == page.candidates[0], f"{cancel}: 元の第1候補に戻っていない: {step.preedit!r}"
    assert_hidden(step, f"{cancel} の後")


@pytest.mark.parametrize("cancel", ["Esc", "Ctrl-G"])
def test_ページを移った後の取消キーも選び直しを始める前の候補に戻る(fulldict_db, drive, cancel):
    d = drive(fulldict_db)
    page = _選び直しに入る(d, "Kanji", "漢字")
    moved = d.ctrl("n").lookup
    assert moved is not None and moved.candidates != page.candidates
    d.ctrl("n")
    step = d.esc() if cancel == "Esc" else d.ctrl("g")
    assert step.preedit == "漢字" and step.commits == [] and step.reply is True, step
    assert_hidden(step, f"{cancel} の後")
    # 取り消した後の Ctrl-J は、もう一度最初のページから選び直しを始める。
    again = d.ctrl("j")
    assert again.lookup is not None and again.lookup.candidates == page.candidates, again


# --- 表に無いキーと「確定の直後」（test_key_operations.py の D・test_candidate_ui.py） ----------------


@pytest.mark.parametrize("ch", ["g", "q", "2"])
def test_選び直しの表に無いキーは選んでいる候補を確定してから新しい入力になる(mini_dict, drive, ch):
    """`g`（ラベルに使わない英字）・`q`（取消のキーでない）・`2`（番号で選ばない）。"""
    d = drive(mini_dict)
    page = _選び直しに入る(d)
    step = _記号を押す(d, ch) if ch in _記号 else d.文字(ch)
    assert step.commits == [page.candidates[page.cursor_pos]], f"{ch}: 実測 {step}"
    if len(page.candidates) > 1:
        assert step.commits != [page.candidates[1]], f"{ch}: 2番目の候補が確定した（番号で選んだ）"
    assert step.reply is True, f"{ch}: アプリへ渡った"
    assert step.preedit == ch, f"{ch} が新しい入力の1文字目になっていない: {step.preedit!r}"
    assert_hidden(step, f"{ch} の後")


def test_選び直しの大文字は選んでいる候補を確定して新しい入力になる(fulldict_db, drive):
    d = drive(fulldict_db)
    _選び直しに入る(d, "Kanji", "漢字")
    step = d.文字("A")
    assert step.commits == ["漢字"] and step.reply is True, step
    assert step.preedit, f"A が次の入力になっていない: {step.preedit!r}"
    assert_hidden(step, "大文字の後")


def test_選び直しの間のスペースは選んでいる候補に空白を付けて確定する(fulldict_db, drive):
    """打鍵列: `K a n j i C-j C-j Space`（`e2e/test_staged_kana_switch.py` の SC2）。"""
    d = drive(fulldict_db)
    _選び直しに入る(d, "Kanji", "漢字")
    step = d.押す(KEYVAL_SPACE)
    assert step.reply is True
    assert step.commits == ["漢字 "], f"実測: {step}"
    assert step.preedit == ""
    assert_hidden(step, "Space の後")


def test_選び直しの間のqは次のページで選んでいる候補を確定して次のローマ字になる(fulldict_db, drive):
    """打鍵列: `K a n j i C-j C-j C-n q`（`e2e/test_staged_kana_switch.py` の SC2）。"""
    d = drive(fulldict_db)
    page = _選び直しに入る(d, "Kanji", "漢字")
    moved = d.ctrl("n")
    assert moved.lookup is not None and moved.lookup.cursor_pos == 0 and moved.lookup.candidates != page.candidates
    selected = moved.selected
    assert selected != "漢字"
    step = d.文字("q")
    assert step.commits == [selected] and step.reply is True, step
    assert step.preedit == "q"
    assert_hidden(step, "q の後")


def test_選び直しのBackSpaceは元のローマ字に戻して最後の1文字を消す(fulldict_db, drive):
    d = drive(fulldict_db)
    _選び直しに入る(d, "Kanji", "漢字")
    step = d.押す(KEYVAL_BACKSPACE)
    assert step.reply is True and step.commits == [], step
    assert step.preedit == "Kanj", f"実測: {step.preedit!r}"
    assert_hidden(step, "BackSpace の後")


def test_確定の後のCtrlJは直前の語の選び直しを始めない(mini_dict, drive):
    d = drive(mini_dict)
    _第1候補にする(d)
    step = d.enter(view=True)
    assert step.commits == ["日本語"]
    # ローマ字は空のままなので、続く Ctrl-J は消費されず、候補表も出ない。
    step = d.ctrl("j")
    assert step.reply is False, "確定の後の Ctrl-J が消費された"
    assert step.lookup is None and step.commits == []


# --- 第1候補の表示中のキー（test_key_operations.py の Task 2） ------------------------------------


@pytest.mark.parametrize(
    "keyval, keycode",
    [
        pytest.param(KEYVAL_RETURN, None, id="Enter"),
        pytest.param(KEYVAL_ESCAPE, None, id="Esc"),
        pytest.param(KEYVAL_TAB, 15, id="Tab"),
        pytest.param(KEYVAL_RIGHT, 106, id="RightArrow"),
    ],
)
def test_第1候補の表示中の文字でないキーは確定に続けてアプリへ渡す(mini_dict, drive, keyval, keycode):
    d = drive(mini_dict)
    _第1候補にする(d)
    step = d.押す(keyval, keycode=keycode, view=True)
    assert step.commits == ["日本語"], f"確定は1回だけ: {step}"
    assert step.reply is False, "アプリへ渡っていない"
    assert step.preedit == ""
    assert_hidden(step, "確定の後")


@pytest.mark.parametrize("ch", ["d", "1", ".", ",", "@", ":", "!", "[", "]", "?", "'", "-"])
def test_第1候補の表示中の文字キーは渡さず新しい入力の1文字目になる(mini_dict, drive, ch):
    d = drive(mini_dict)
    _第1候補にする(d)
    step = _記号を押す(d, ch) if ch in _記号 else d.文字(ch)
    assert step.commits == ["日本語"], f"{ch!r}: 確定は1回だけ: {step}"
    assert step.reply is True, f"{ch!r}: アプリへ渡った"
    assert step.preedit == ch, f"{ch!r}: 確定の直後のプリエディットが押したキーの1文字でない: {step.preedit!r}"
    assert_hidden(step, f"{ch!r} の後")


def test_第1候補の表示中から続けて打っても日本語は1回だけ確定する(mini_dict, drive):
    d = drive(mini_dict)
    _第1候補にする(d)
    commits = d.押す(KEYVAL_SPACE).commits
    assert commits == ["日本語 "], f"スペースは確定の語に空白を付ける: {commits}"
    commits += d.文字("a").commits
    commits += d.文字("b").commits
    assert sum(1 for c in commits if c.startswith("日本語")) == 1, commits


def test_ローマ字の入力中のスペースはローマ字に連結して確定し渡さない(mini_dict, drive):
    d = drive(mini_dict)
    d.打つ("nihongo")
    step = d.押す(KEYVAL_SPACE)
    assert step.commits == ["nihongo "] and step.reply is True, step
    assert_hidden(step, "スペースの後")


def test_変換から選び直しを経てEnterで確定するまで候補表と表示の信号だけが届く(mini_dict, drive):
    """`e2e/test_candidate_ui.py` の標準の信号だけで届くこと・ラベルが既定の選ぶキーであることの写し。"""
    d = drive(mini_dict)
    _第1候補にする(d)
    page = assert_page_shape(d.ctrl("j").lookup, "選び直しの候補表")
    assert len(page.candidates) >= 2 and page.cursor_pos == 0
    step = d.enter(view=True)
    assert step.commits == ["日本語"] and step.reply is False
    kinds = {e[0] for e in d.s.ui_events}
    assert kinds <= {"lookup", "aux"}, f"Update 以外の候補表・補助の文字の信号が届いた: {kinds}"
    assert {e[0] for e in d.s.events} <= {"commit", "preedit", "reply"}, d.s.events
