"""文字種の切り替え（M030、SC1）: Ctrl-J の直後・打っている途中・選び直し中の Ctrl-A/U/I/K/L/E。

期待は fcitx5 版の E2E（`e2e/test_staged_kana_switch.py` の SC1・Ctrl-L/E・打っている途中の行と、
`e2e/test_key_operations.py` の直接切替）から、同じ打鍵列と同じ期待で写した。観測点の対応は
`test_candidate_paging.py` と同じ（`ForwardKey` は `ProcessKeyEvent` の返答が False、候補ウィンドウが
閉じているのは `lookup_state()` が None）。

候補はフル辞書（SKK-JISYO.L 由来）: `Kanji` → 漢字、生成候補 かんじ・カンジ。`123` の候補は
１２３・123・一二三・百二十三で、ひらがな・カタカナが無い。選び直し中の直接切替は、fcitx5 版と
同じミニ辞書（`libsekka/tests/fixtures/mini-dict.skk`）の `Nihongo` で見る。

写さなかった fcitx5 版のテスト（task の Log にも並べる）:
- `test_登録のポップアップでもCtrlJの直後の…`・`test_入れ子の登録では…`・
  `test_登録中に内側に何も無いときの…`: 単語登録（Ctrl-R）は M031。
- `test_変換キーをスペースにすると…`: 変換キーの設定は M031。
- 選び直しの間のスペースと `q`（SC2）は `test_reselect_and_cancel.py` に写した。
"""

from __future__ import annotations

import pathlib

import pytest

from ibus_helpers import KEYVAL_BACKSPACE, KEYVAL_RETURN, KEYVAL_SPACE
from test_candidate_paging import assert_hidden, assert_page_shape, drive, 開く  # noqa: F401（drive は fixture）

pytestmark = pytest.mark.e2e_ibus

_MINI_DICT = pathlib.Path(__file__).resolve().parents[1] / "libsekka" / "tests" / "fixtures" / "mini-dict.skk"


@pytest.fixture(scope="session")
def mini_dict(dict_from_skk) -> pathlib.Path:
    return dict_from_skk("mini-dict", _MINI_DICT.read_text(encoding="utf-8"))


def _何も出ない(step, what: str) -> None:
    """確定せず、キーはアプリへ渡らない。"""
    assert step.commits == [], f"{what}: 確定した: {step.commits}"
    assert step.reply is True, f"{what}: アプリへ渡った"


def _第1候補にする(d, romaji: str = "Kanji", expected: str = "漢字") -> None:
    d.打つ(romaji)
    step = d.ctrl("j")
    _何も出ない(step, f"{romaji} C-j")
    assert step.preedit == expected, f"{romaji} C-j の実測: {step.preedit!r}"
    assert_hidden(step, f"{romaji} C-j")


def _切り替える(d, letter: str, expected: str, what: str):
    """Ctrl-<letter> を打ち、消費され、何も確定・転送せず、候補表を開かずに、表示が expected になることを確かめる。"""
    step = d.ctrl(letter)
    _何も出ない(step, what)
    assert_hidden(step, what)
    assert step.preedit == expected, f"{what}: 表示の実測: {step.preedit!r}"
    return step.preedit


# --- Ctrl-J の直後の Ctrl-U・Ctrl-I・Ctrl-K・Ctrl-L・Ctrl-E ------------------------------------


def test_CtrlJの直後のCtrlUとCtrlKでひらがなとカタカナに替わりスペースでカンジが確定する(fulldict_db, drive):
    """打鍵列: `K a n j i C-j C-u C-k Space`。"""
    d = drive(fulldict_db)
    _第1候補にする(d)
    _切り替える(d, "u", "かんじ", "C-u")
    _切り替える(d, "k", "カンジ", "C-k")
    step = d.押す(KEYVAL_SPACE)
    assert step.reply is True
    assert step.commits == ["カンジ "], f"実測: {step}"


def test_CtrlJの直後のCtrlIもカタカナに替わり次の文字キーで確定する(fulldict_db, drive):
    """打鍵列: `K a n j i C-j C-i d`。"""
    d = drive(fulldict_db)
    _第1候補にする(d)
    _切り替える(d, "i", "カンジ", "C-i")
    step = d.文字("d")
    assert step.reply is True
    assert step.commits == ["カンジ"], f"実測: {step}"
    assert step.preedit == "d", f"実測: {step.preedit!r}"


def test_同じ切り替えのくり返しは何も変えずひらがなとカタカナは行き来できる(fulldict_db, drive):
    """打鍵列: `K a n j i C-j C-u C-u C-k C-k C-u Enter`。"""
    d = drive(fulldict_db)
    _第1候補にする(d)
    _切り替える(d, "u", "かんじ", "C-u 1回目")
    _切り替える(d, "u", "かんじ", "C-u 2回目")
    _切り替える(d, "k", "カンジ", "C-u の後の C-k")
    _切り替える(d, "k", "カンジ", "C-k 2回目")
    _切り替える(d, "u", "かんじ", "C-k の後の C-u")
    step = d.enter(view=True)
    assert step.commits == ["かんじ"], f"実測: {step}"
    assert step.reply is False, "Enter がアプリへ渡っていない"


def test_切り替えた後のCtrlJは切り替えた候補を選んだ状態で選び直しを始める(fulldict_db, drive):
    """打鍵列: `K a n j i C-j C-k C-j`。"""
    d = drive(fulldict_db)
    _第1候補にする(d)
    _切り替える(d, "k", "カンジ", "C-k")
    step = d.ctrl("j")
    _何も出ない(step, "C-k の後の C-j")
    assert_page_shape(step.lookup, "C-k の後の C-j")
    assert step.selected == "カンジ", f"選んでいる候補の実測: {step.lookup}"
    assert step.preedit in (None, "カンジ"), f"実測: {step.preedit!r}"


def test_切り替えた後のBackSpaceは元のローマ字に戻して最後の1文字を消す(fulldict_db, drive):
    """打鍵列: `K a n j i C-j C-k BackSpace`。"""
    d = drive(fulldict_db)
    _第1候補にする(d)
    _切り替える(d, "k", "カンジ", "C-k")
    step = d.押す(KEYVAL_BACKSPACE)
    _何も出ない(step, "C-k の後の BackSpace")
    assert step.preedit == "Kanj", f"実測: {step.preedit!r}"
    assert_hidden(step, "C-k の後の BackSpace")


def test_目当ての種類の候補が無ければ切り替えは何も変えない(fulldict_db, drive):
    """打鍵列: `1 2 3 C-j C-u C-i C-k Enter`。"""
    d = drive(fulldict_db)
    _第1候補にする(d, romaji="123", expected="１２３")
    for letter in ("u", "i", "k"):
        step = d.ctrl(letter)
        _何も出ない(step, f"C-{letter}")
        assert_hidden(step, f"C-{letter}")
        assert step.preedit == "１２３", f"C-{letter} の実測: {step.preedit!r}"
    step = d.enter(view=True)
    assert step.commits == ["１２３"], f"実測: {step}"


def test_CtrlJの直後のCtrlAは今までどおり確定してアプリへ渡す(fulldict_db, drive):
    """打鍵列: `K a n j i C-j C-a`。"""
    d = drive(fulldict_db)
    _第1候補にする(d)
    step = d.ctrl("a", view=True)
    assert step.commits == ["漢字"], f"C-a: 実測 {step}"
    assert step.reply is False, "C-a: アプリへ渡っていない"
    assert_hidden(step, "C-a の後")


@pytest.mark.parametrize(("letter", "expected"), [("l", "Kanji"), ("e", "Ｋａｎｊｉ")])
def test_CtrlJの直後のCtrlLとCtrlEで半角英字と全角英字に替わりEnterで確定する(fulldict_db, drive, letter, expected):
    """打鍵列: `K a n j i C-j C-l Enter`（`C-e` も）。"""
    d = drive(fulldict_db)
    _第1候補にする(d)
    _切り替える(d, letter, expected, f"C-{letter}")
    step = d.enter(view=True)
    assert step.commits == [expected], f"実測: {step}"


# --- Ctrl-J を経ずに、打っている途中のローマ字で -----------------------------------


@pytest.mark.parametrize(
    ("letter", "expected"),
    [("u", "かんじ"), ("i", "カンジ"), ("k", "カンジ"), ("l", "Kanji"), ("e", "Ｋａｎｊｉ")],
)
def test_打っている途中のローマ字がCtrlJを経ずにその種類の候補になりEnterで確定する(fulldict_db, drive, letter, expected):
    """打鍵列: `K a n j i C-i Enter`（`C-u`・`C-k`・`C-l`・`C-e` も）。"""
    d = drive(fulldict_db)
    assert d.打つ("Kanji").preedit == "Kanji"
    _切り替える(d, letter, expected, f"C-{letter}")
    step = d.enter(view=True)
    assert step.commits == [expected], f"実測: {step}"
    assert step.reply is False, "Enter がアプリへ渡っていない"


def test_打っている途中のCtrlIの後のCtrlJはカタカナを選んで候補表を開く(fulldict_db, drive):
    """打鍵列: `K a n j i C-i C-j`。"""
    d = drive(fulldict_db)
    d.打つ("Kanji")
    d.ctrl("i")
    step = d.ctrl("j")
    _何も出ない(step, "C-i の後の C-j")
    assert_page_shape(step.lookup, "C-i の後の C-j")
    assert step.selected == "カンジ", f"選んでいる候補の実測: {step.lookup}"


def test_打っている途中のCtrlIの後のBackSpaceはローマ字に戻す(fulldict_db, drive):
    """打鍵列: `K a n j i C-i BackSpace`。"""
    d = drive(fulldict_db)
    d.打つ("Kanji")
    d.ctrl("i")
    step = d.押す(KEYVAL_BACKSPACE)
    _何も出ない(step, "C-i の後の BackSpace")
    assert step.preedit == "Kanj", f"実測: {step.preedit!r}"


def test_打っている途中でもその種類の候補が無ければCtrlIは何もしない(fulldict_db, drive):
    """打鍵列: `1 2 3 C-u C-i C-k Enter`。"""
    d = drive(fulldict_db)
    d.打つ("123")
    for letter in ("u", "i", "k"):
        step = d.ctrl(letter)
        _何も出ない(step, f"C-{letter}")
        assert step.preedit in (None, "123"), f"C-{letter} の実測: {step.preedit!r}"
        assert step.lookup is None
    step = d.enter(view=True)
    assert step.commits == ["123"], f"実測: {step}"


# --- 選び直し中の Ctrl-A/U/I/K/L/E（test_key_operations.py の C） ---------------------------


@pytest.mark.parametrize(
    ("letter", "expected"),
    [
        pytest.param("a", "日本語", id="Ctrl-A_漢字"),
        pytest.param("u", "にほんご", id="Ctrl-U_ひらがな"),
        pytest.param("i", "ニホンゴ", id="Ctrl-I_カタカナ"),
        pytest.param("k", "ニホンゴ", id="Ctrl-K_カタカナ"),
        pytest.param("l", "Nihongo", id="Ctrl-L_半角英字"),
        pytest.param("e", "Ｎｉｈｏｎｇｏ", id="Ctrl-E_全角英字"),
    ],
)
def test_選び直し中の直接切替キーは対応する種類の候補へ切り替える(mini_dict, drive, letter, expected):
    d = drive(mini_dict)
    _staged, opened = 開く(d, "Nihongo")
    step = d.ctrl(letter)
    assert step.reply is True and step.commits == [], step
    assert step.preedit == expected, f"C-{letter}: 直接切替の結果: {step.preedit!r}"
    if step.lookup is not None:
        # 候補表が開いたままなら、選んでいる候補が切り替えた語（libsekka の今のページのまま）。
        assert_page_shape(step.lookup, f"C-{letter} の後")
        assert step.selected == expected, step.lookup


def test_選び直し中のCtrlKでカタカナを選びEnterで確定してアプリへ渡す(fulldict_db, drive):
    """打鍵列: `K a n j i C-j C-j C-k Enter`（`e2e/test_staged_kana_switch.py` の N2 の後半）。"""
    d = drive(fulldict_db)
    開く(d, "Kanji")
    step = d.ctrl("k")
    _何も出ない(step, "選び直しの C-k")
    assert step.preedit == "カンジ", f"選び直しの C-k の実測: {step.preedit!r}"
    step = d.押す(KEYVAL_RETURN, view=True)
    assert step.commits == ["カンジ"], f"選び直しの Enter の実測: {step}"
    assert step.reply is False, "選び直しの Enter がアプリへ渡っていない"
    assert_hidden(step, "選び直しの Enter")
