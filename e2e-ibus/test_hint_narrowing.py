"""ヒントによる候補の絞り込み（M012、ddskk の skk-hint、M030 の SC1）: 隔離した ibus-daemon を通った候補表を読む。

期待は fcitx5 版の E2E（`e2e/test_hint_narrowing.py`）から、同じ打鍵列と同じ期待で写した。fcitx5 の観測点との
対応: UpdateClientSideUI の auxUp → `aux_state()`、候補 → `lookup_state()` の `candidates`・`cursor_pos`、
client preedit → `events` の `preedit`、CommitString → `commit`。

辞書はフル辞書（`fulldict_db`、SKK-JISYO.L 由来）。SKK-JISYO.L では
かんどう /感動/勘当/完動/間道/官道/貫道/、あいだ /間/相田/愛田/藍田/会田/合田/英田/、
わ /和/輪/環/話/羽/…/、へいわ /平和/。ヒントの読みの候補の字の集合は、テストが SKK-JISYO.L の元の行から
作る（注釈 `;…` は除く）。テストごとに新しい隔離 HOME で起こすので、ユーザー辞書は空から始まる。

候補表は1ページ7件（選択キー `asdfjkl`）。IBusLookupTable には「次のページがあるか」が無いので、候補の全体は
選び直しで Ctrl-N を1回ずつ押し、7件に満たないページか、最初のページへ戻った（libsekka は最後のページの
次で最初のページへ回る）ところで止めて集める（`_全候補_から`）。

写さないもの（M031 の設定）: HintKey を空・別のキーにする SC3 の比べ方・SC5・E12・E14、StickyShiftKey の E13、
選び直し中の Ctrl-R の単語登録。SC3 の働かない入力は、HintKey を空にしたときとの比べ方の代わりに、絞り込まない
こと（第1候補が 間道 でなく、候補がヒントの字で絞ったものでない）を確かめる。

各テストの終わりに、エンジンを含む daemon のログに打鍵・候補・確定の文が無いこと（N1）と、ガイドが `commit` に
入らないこと（N5）を確かめる。
"""

from __future__ import annotations

from typing import List, Optional, Set, Tuple

import pytest

from conftest import expected_skkjisyo_sha256, find_skkjisyo, skkjisyo_candidates
from ibus_helpers import (
    CONTROL_MASK,
    KEYVAL_BACKSPACE,
    KEYVAL_ESCAPE,
    KEYVAL_RETURN,
    SHIFT_MASK,
    IBusSession,
    LookupTable,
    keycode_of,
)

pytestmark = pytest.mark.e2e_ibus

#: 1ページの候補の数（選択キー `asdfjkl`）。
_PAGE = 7
#: 1つの候補の列を集めるときに読むページの上限（無限ループの防止）。
_ページの上限 = 1000

#: `type_text` が打てない文字の (keyval, evdev の keycode, state)。
_ほかのキー = {
    "1": (0x31, 2, 0),
    "2": (0x32, 3, 0),
    "3": (0x33, 4, 0),
    "4": (0x34, 5, 0),
    ">": (0x3E, 52, SHIFT_MASK),
}

# ログに出てはならない中身（打ったローマ字と、候補・確定の語）。
_SECRETS = ["Kandou", "aida", "heiwa", "間道", "感動", "かんどう", "平和"]


# --- 補助 ------------------------------------------------------------------


class _観測:
    """1つの操作（1つ以上の打鍵）の後に見えているもの。"""

    def __init__(self, s: IBusSession, ev0: int, handled: List[bool]) -> None:
        events = s.events[ev0:]
        self.handled = handled
        self.commits = [e[1] for e in events if e[0] == "commit"]
        preedits = [e for e in events if e[0] == "preedit"]
        self.preedit: Optional[str] = preedits[-1][1] if preedits else None
        self.lookup: Optional[LookupTable] = s.lookup_state()
        self.aux: Optional[str] = s.aux_state()


def _key_of(ch: str) -> Tuple[int, int, int]:
    if ch in _ほかのキー:
        return _ほかのキー[ch]
    keyval = ord(ch)
    return keyval, keycode_of(keyval), SHIFT_MASK if ch.isupper() else 0


def _押す(s: IBusSession, keyval: int, state: int = 0, keycode: Optional[int] = None) -> _観測:
    """1キーを押して離し、表示（エンジンが最後に送る aux）が届くまで待つ。"""
    ev0, ui0 = len(s.events), len(s.ui_events)
    pressed, _released = s.tap(keyval, keycode_of(keyval) if keycode is None else keycode, state)
    assert s.wait_until(lambda x: any(e[0] == "aux" for e in x.ui_events[ui0:])), (
        f"表示が届かない: {s.ui_events[ui0:]}"
    )
    return _観測(s, ev0, [pressed])


def _打つ(s: IBusSession, keys: str) -> _観測:
    """打鍵列を1つずつ押して離し（全部 handled）、全体の観測を返す。`^` は Ctrl-J。"""
    ev0 = len(s.events)
    handled = []
    for ch in keys:
        if ch == "^":
            obs = _押す(s, ord("j"), CONTROL_MASK)
        else:
            keyval, keycode, state = _key_of(ch)
            obs = _押す(s, keyval, state, keycode)
        assert obs.handled == [True], f"{keys} の {ch!r} が処理されなかった"
        handled += obs.handled
    return _観測(s, ev0, handled)


def _ctrl(s: IBusSession, letter: str) -> _観測:
    return _押す(s, ord(letter), CONTROL_MASK)


def _選んでいる候補(obs: _観測) -> Optional[str]:
    table = obs.lookup
    if table is None or not 0 <= table.cursor_pos < len(table.candidates):
        return None
    return table.candidates[table.cursor_pos]


def _ページ(obs: _観測) -> Optional[List[str]]:
    return list(obs.lookup.candidates) if obs.lookup is not None else None


def _全候補_から(s: IBusSession, obs: _観測) -> List[str]:
    """選び直しを開いた直後の観測 `obs` から、候補の全体を返す。

    1ページ（7件）ずつ Ctrl-N で次のページへ進みながら読み、7件に満たないページか、最初のページへ
    戻ったところで止める。読んだ後は Esc で第1候補に戻す。候補表が開いていなければ空の列。
    """
    table = obs.lookup
    if table is None or not table.candidates:
        return []
    first = table.candidates
    result: List[str] = []
    for _ in range(_ページの上限):
        assert table.cursor_pos == 0, f"ページの先頭を選んでいない: {table}"
        result.extend(table.candidates)
        if len(table.candidates) < _PAGE:
            break
        table = _ctrl(s, "n").lookup
        assert table is not None and table.candidates, "Ctrl-N の後に候補表が無い"
        if table.candidates == first:
            break
    else:
        pytest.fail(f"候補のページが {_ページの上限} を超えた")
    _押す(s, KEYVAL_ESCAPE)
    return result


class _変換:
    """`text` + Ctrl-J の結果。"""

    def __init__(self, typed, staged, candidates, commit):
        self.typed = typed
        self.staged = staged
        self.candidates = candidates
        self.commit = commit

    def __eq__(self, other):
        return (self.typed, self.staged, self.candidates, self.commit) == (
            other.typed,
            other.staged,
            other.candidates,
            other.commit,
        )

    def __repr__(self):
        return (
            f"_変換(typed={self.typed!r}, staged={self.staged!r}, "
            f"candidates={self.candidates!r}, commit={self.commit!r})"
        )


def _変換する(s: IBusSession, text: str) -> _変換:
    """`text` を打ち、Ctrl-J で第1候補を置き、もう一度の Ctrl-J で開いた候補の全体を読み、
    Esc で第1候補に戻して Enter で確定する。確定するのは第1候補なので、学習で候補の順は変わらない。
    """
    typed = _打つ(s, text).preedit
    staged = _ctrl(s, "j").preedit
    candidates = _全候補_から(s, _ctrl(s, "j"))
    commit = _押す(s, KEYVAL_RETURN).commits
    s.reset()
    return _変換(typed, staged, candidates, commit)


def _第1候補(s: IBusSession, text: str) -> Optional[str]:
    _打つ(s, text)
    staged = _ctrl(s, "j").preedit
    s.reset()
    return staged


def _ヒントの字(reading: str) -> Set[str]:
    """SKK-JISYO.L の `reading` の行の候補（注釈を除く）に含まれる字の集合。"""
    source = find_skkjisyo(skkjisyo_candidates(), expected_skkjisyo_sha256())
    text = source.read_bytes().decode("euc_jis_2004", errors="replace")
    prefix = reading + " /"
    for line in text.splitlines():
        if line.startswith(prefix):
            words = [w.split(";")[0] for w in line[len(prefix) :].split("/") if w]
            return {ch for word in words for ch in word}
    pytest.fail(f"SKK-JISYO.L に {reading} の行が無い")


def _絞る(candidates: List[str], chars: Set[str]) -> List[str]:
    return [c for c in candidates if set(c) & chars]


def _ログに中身が無くガイドを確定しない(s: IBusSession) -> None:
    """N1: daemon のログに中身が無い。N5: ガイドの文が commit に入らない。"""
    log = s.daemon_log.read_text(encoding="utf-8", errors="replace")
    leaked = [x for x in _SECRETS if x in log]
    assert leaked == [], f"ログに打鍵か候補の中身が出ている: {leaked}"
    commits = [e[1] for e in s.events if e[0] == "commit"]
    for text in commits:
        assert not (text.startswith("[") and text.endswith("]")), f"ガイドが確定した: {commits}"


@pytest.fixture()
def s(fulldict_db, ibus_sekka_factory) -> IBusSession:
    session = ibus_sekka_factory(fulldict_db)
    yield session
    _ログに中身が無くガイドを確定しない(session)


# --- SC1: 絞り込み ------------------------------------------------------------


def test_SC1_Kandou_aidaの第1候補は間道で候補はKandouの候補をあいだの字で絞ったもの(s):
    """E5・E7: 残る候補は `Kandou` + Ctrl-J の候補のうち、あいだの候補の字を1文字でも持つ
    ものだけで、順はそのまま、新しい候補は加わらない。"""
    body = _変換する(s, "Kandou")
    expected = _絞る(body.candidates, _ヒントの字("あいだ"))
    assert "間道" in expected, f"Kandou の候補に間道が無い: {body.candidates}"

    hinted = _変換する(s, "Kandou;aida")
    assert hinted.staged == "間道", f"Kandou;aida + Ctrl-J の第1候補が間道でない: {hinted}"
    assert hinted.candidates == expected, (
        f"絞り込んだ候補が規則と違う: {hinted.candidates}（期待: {expected}、"
        f"Kandou の候補: {body.candidates}）"
    )
    assert hinted.commit == ["間道"], f"間道が確定していない: {hinted.commit}"


def test_SC1_Wa_heiwaの第1候補は和でヒントの候補の字をすべて見る(s):
    """E7: ヒントの候補「平和」の字（平・和）のどれかを持つ候補だけが残る。"""
    body = _変換する(s, "Wa")
    expected = _絞る(body.candidates, _ヒントの字("へいわ"))
    hinted = _変換する(s, "Wa;heiwa")
    assert hinted.staged == "和", f"Wa;heiwa + Ctrl-J の第1候補が和でない: {hinted}"
    assert hinted.candidates == expected, (
        f"絞り込んだ候補が規則と違う: {hinted.candidates}（期待: {expected}）"
    )


def test_E4_ヒントのローマ字は大文字と小文字を区別しない(s):
    lower = _変換する(s, "Kandou;aida")
    upper = _変換する(s, "Kandou;Aida")
    assert upper.staged == lower.staged == "間道"
    assert upper.candidates == lower.candidates, (
        f"Kandou;Aida と Kandou;aida の候補が違う: {upper.candidates} / {lower.candidates}"
    )


def test_E3_区切りが2つあるときは最初の区切りで分けヒントの見出しが無いので本体の候補(s):
    body = _変換する(s, "Kandou")
    hinted = _変換する(s, "Kandou;ai;da")
    assert hinted.staged == body.staged
    assert hinted.candidates == body.candidates, (
        f"Kandou;ai;da の候補が Kandou と違う: {hinted.candidates} / {body.candidates}"
    )


def test_E10_選び直しのCtrl_JとCtrl_NとCtrl_Pとラベルは絞り込んだ候補の中で働きEscとCtrl_Gは第1候補に戻る(s):
    body = _変換する(s, "Wa")
    expected = _絞る(body.candidates, _ヒントの字("へいわ"))
    assert len(expected) >= 2, f"選び直しを確かめるには候補が2つ以上要る: {expected}"
    assert len(expected) > 14, f"3ページ以上ある前提が崩れた: {len(expected)} 件"

    _打つ(s, "Wa;heiwa")
    assert _ctrl(s, "j").preedit == "和"
    obs = _ctrl(s, "j")
    assert _ページ(obs) == expected[:7], f"候補表が絞り込んだ候補の1ページ目でない: {_ページ(obs)}"
    assert _選んでいる候補(obs) == expected[0]
    # Ctrl-J・Ctrl-N は次のページ、Ctrl-P は前のページの先頭へ移り、絞り込んだ候補の外へ出ない。
    for key, start in (("j", 7), ("n", 14), ("p", 7)):
        obs = _ctrl(s, key)
        assert _ページ(obs) == expected[start : start + 7], (
            f"Ctrl-{key} で絞り込んだ候補のページへ移らない: {_ページ(obs)}"
        )
        assert _選んでいる候補(obs) == expected[start]
        assert obs.commits == []
    # Esc で絞り込んだ第1候補に戻る。
    assert _押す(s, KEYVAL_ESCAPE).preedit == "和", "Esc で絞り込んだ第1候補に戻らない"
    # Ctrl-G も同じ。
    _ctrl(s, "j")
    _ctrl(s, "j")
    assert _ctrl(s, "g").preedit == "和", "Ctrl-G で絞り込んだ第1候補に戻らない"
    # ラベルの s で絞り込んだ2番目の候補を確定する。
    _ctrl(s, "j")
    assert _押す(s, ord("s")).commits == [expected[1]]


# --- SC2: 0件のとき ------------------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        "Kandou;heiwa",  # E8: ヒントの候補はあるが重なる字が無い
        "Kandou;xyz",  # E9: ヒントの読みの見出しが辞書に無い
        "Kandou;",  # E1: ヒントが空
        "Kandou;aid",  # E6: ヒントのローマ字が打ちかけ
    ],
)
def test_SC2_絞り込みが0件のときは英字の候補も含めてKandouと同じ候補(s, text):
    body = _変換する(s, "Kandou")
    hinted = _変換する(s, text)
    assert hinted.typed == text, f"打っている途中のプリエディットが打ったとおりでない: {hinted}"
    assert hinted.staged == body.staged, f"{text} の第1候補が Kandou と違う: {hinted.staged}"
    assert hinted.candidates == body.candidates, (
        f"{text} の候補が Kandou + Ctrl-J と違う: {hinted.candidates} / {body.candidates}"
    )
    assert "Kandou" in hinted.candidates, f"英字の候補が Kandou でない: {hinted.candidates}"
    assert hinted.commit == body.commit


# --- SC3: 働かない入力 ------------------------------------------------------------


@pytest.mark.parametrize("text", ["kandou;aida", "OkonaU;aida", "kanJi;aida", "12;34", "K;aida"])
def test_SC3_絞り込みが働かない入力は絞り込まない(s, text):
    """E2: 先頭が小文字・送り仮名あり・数字で始まる・本体の読みにかなが無い入力。

    fcitx5 版は HintKey を空にしたときと比べる（設定は M031）。ここでは、打ったとおりに表示し、
    `;` の後をヒントとして使わない（第1候補が 間道 でなく、候補表に ヒントの字で絞った 間道 だけが残らない）
    ことを確かめる。
    """
    result = _変換する(s, text)
    assert result.typed == text, f"打っている途中のプリエディットが打ったとおりでない: {result}"
    assert result.staged != "間道", f"{text} で絞り込んだ: {result}"
    assert result.candidates != ["間道"], f"{text} で絞り込んだ: {result}"


# --- SC4: 表示と読み ------------------------------------------------------------


def test_SC4_打っている途中は打ったとおりでガイドは絞り込んだ第1候補(s):
    assert _打つ(s, "Kandou;aida").preedit == "Kandou;aida"
    assert _ctrl(s, "j").preedit == "間道"
    # Ctrl-J の後に打つと、置いた語が確定し、ガイドは今のローマ字を絞り込んだ第1候補。
    obs = _打つ(s, "Kandou;aida")
    assert obs.commits == ["間道"]
    assert obs.preedit == "Kandou;aida"
    assert obs.aux == "[間道]", f"ガイドが [間道] でない: {obs.aux!r}"


def test_SC4_絞り込んだ候補を確定してもヒントの読みとつながった読みは学習しない(s):
    """N3: 学習は本体の読み「かんどう」だけを使う。"""
    aida_before = _第1候補(s, "Aida")
    joined_before = _第1候補(s, "Kandouaida")
    kandou_before = _第1候補(s, "Kandou")
    assert kandou_before != "間道", "前提: Kandou の第1候補は間道でない"

    _打つ(s, "Kandou;aida")
    assert _ctrl(s, "j").preedit == "間道"
    assert _押す(s, KEYVAL_RETURN).commits == ["間道"]

    assert _第1候補(s, "Aida") == aida_before, "ヒントの読みの候補の順が変わった"
    assert _第1候補(s, "Kandouaida") == joined_before, "つながった読みの候補の順が変わった"
    assert _第1候補(s, "Kandou") == "間道", "本体の読み「かんどう」で学習していない"


def test_SC4_Ctrl_J直後のCtrl_UとCtrl_Kは本体の読み(s):
    _打つ(s, "Kandou;aida")
    assert _ctrl(s, "j").preedit == "間道"
    assert _ctrl(s, "u").preedit == "かんどう"
    assert _ctrl(s, "k").preedit == "カンドウ"
    assert _押す(s, KEYVAL_RETURN).commits == ["カンドウ"]

    _打つ(s, "Kandou;aida")
    assert _ctrl(s, "j").preedit == "間道"
    assert _ctrl(s, "i").preedit == "カンドウ"


def test_SC4_選び直し中のCtrl_Lは打ったとおりの英字(s):
    _打つ(s, "Kandou;aida")
    _ctrl(s, "j")
    _ctrl(s, "j")
    assert _ctrl(s, "l").preedit == "Kandou;aida"
    commits = _押す(s, KEYVAL_RETURN).commits
    if "Kandou;aida" not in commits:
        commits += _押す(s, KEYVAL_RETURN).commits
    assert "Kandou;aida" in commits, f"実測: {commits}"


def test_E11_選び直し中のBackSpaceはローマ字の最後の1文字を消す(s):
    _打つ(s, "Kandou;aida")
    _ctrl(s, "j")
    _ctrl(s, "j")
    obs = _押す(s, KEYVAL_BACKSPACE)
    assert obs.preedit == "Kandou;aid", f"BackSpace で Kandou;aid に戻らない: {obs.preedit}"
    assert obs.commits == []
    assert obs.lookup is None, f"候補表が閉じない: {obs.lookup}"
