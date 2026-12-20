"""変換した後のヒント（M021、ddskk の skk-hint の▼の `;`、M030 の SC1）: 隔離した ibus-daemon を通った表示を読む。

Ctrl-J の後の2つの状態（第1候補を置いた状態・選び直しの状態）でヒントのキー `;` を押すと、表示中の語を
確定せずに元のローマ字へ戻してヒントのキーを足す。そこから先は変換前のヒント（`test_hint_narrowing.py`）と
同じに動く。ヒントを打っている途中の Esc・Ctrl-G は `;` を押す前の表示に戻り、BackSpace は1文字ずつ消す。

期待は fcitx5 版の E2E（`e2e/test_hint_after_conversion.py`）から、同じ打鍵列と同じ期待で写した。fcitx5 の
観測点との対応: auxUp → `aux_state()`、候補 → `lookup_state()`、client preedit → `events` の `preedit`、
CommitString → `commit`、ForwardKey（アプリへ渡したキー）→ `ProcessKeyEvent` の押しの返答が偽。
fcitx5 版の `_捨てる`（FocusOut と FocusIn で何も確定せずに捨てる）は、IBus の FocusOut・FocusIn で同じに行う
（エンジンは本当のフォーカスの喪失で何も確定しない）。

辞書はフル辞書（`fulldict_db`、SKK-JISYO.L 由来）。打鍵列は文字列で書き、`^` は Ctrl-J を表す
（`Kandou^;aida^` = `Kandou` Ctrl-J `;aida` Ctrl-J）。補助は `test_hint_narrowing.py` から import せず、
このファイルに置く。

写さないもの（M031 の設定・単語登録）: ヒントを付けられない本体の `;` の HintKey を空にしたときとの比べ方
（`;` で表示中の語が確定して `;` から次の入力になることは直接確かめる）、StickyShiftKey を `;` にする SC4、
選び直しの Ctrl-R の単語登録の SC5。

各テストの終わりに、エンジンを含む daemon のログに打鍵・候補・確定の文が無いこと（N1）と、ガイドが `commit` に
入らないこと（N5）を確かめる。
"""

from __future__ import annotations

from typing import List, Optional, Tuple

import pytest

from ibus_helpers import (
    CONTROL_MASK,
    KEYVAL_BACKSPACE,
    KEYVAL_ESCAPE,
    KEYVAL_RETURN,
    KEYVAL_SEMICOLON,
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
_ほかのキー = {">": (0x3E, 52, SHIFT_MASK)}

# ログに出てはならない中身（打ったローマ字と、候補・確定の語）。
_SECRETS = ["Kandou", "aida", "heiwa", "Nihongo", "間道", "感動", "かんどう", "日本語"]


# --- 補助 ------------------------------------------------------------------


class _観測:
    """1つの操作（1つ以上の打鍵、またはメソッド）の後に見えているもの。"""

    def __init__(self, s: IBusSession, ev0: int, handled: List[bool]) -> None:
        events = s.events[ev0:]
        self.handled = handled
        self.commits = [e[1] for e in events if e[0] == "commit"]
        preedits = [e for e in events if e[0] == "preedit"]
        self.preedit: Optional[str] = preedits[-1][1] if preedits else None
        self.lookup: Optional[LookupTable] = s.lookup_state()
        self.aux: Optional[str] = s.aux_state()

    @property
    def window_closed(self) -> bool:
        return self.lookup is None or not self.lookup.candidates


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


def _reset(s: IBusSession) -> _観測:
    ev0 = len(s.events)
    s.reset()
    return _観測(s, ev0, [])


def _捨てる(s: IBusSession) -> None:
    """FocusOut と FocusIn で、何も確定せず（学習もせず）に入力を捨てる。"""
    ev0 = len(s.events)
    s.focus_out()
    commits = [e[1] for e in s.events[ev0:] if e[0] == "commit"]
    assert commits == [], f"FocusOut で確定した: {commits}"
    s.focus_in()


def _選んでいる候補(obs: _観測) -> Optional[str]:
    table = obs.lookup
    if table is None or not 0 <= table.cursor_pos < len(table.candidates):
        return None
    return table.candidates[table.cursor_pos]


def _全候補_から(s: IBusSession, obs: _観測) -> List[str]:
    """選び直しを開いた直後の観測 `obs` から、候補の全体を返す。

    1ページ（7件）ずつ Ctrl-N で次のページへ進みながら読み、7件に満たないページか、最初のページへ
    戻ったところで止める（IBusLookupTable には「次のページがあるか」が無い）。読んだ後は Esc で第1候補に
    戻す。候補表が開いていなければ空の列。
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
    """打鍵列 `keys` + Ctrl-J の結果: Ctrl-J の前のプリエディット、第1候補、もう一度の
    Ctrl-J で開いた候補の全体、それまでに確定した文字列の列。"""

    def __init__(self, typed, staged, candidates, commit):
        self.typed = typed
        self.staged = staged
        self.candidates = candidates
        self.commit = commit

    def __repr__(self):
        return (
            f"_変換(typed={self.typed!r}, staged={self.staged!r}, "
            f"candidates={self.candidates!r}, commit={self.commit!r})"
        )


def _変換する(s: IBusSession, keys: str) -> _変換:
    """`keys`（`^` は Ctrl-J、最後の Ctrl-J は付けない）を打ち、Ctrl-J で第1候補を置き、
    もう一度の Ctrl-J で開いた候補の全体を読み、何も確定せずに捨てる（学習しない）。
    """
    obs = _打つ(s, keys)
    typed = obs.preedit
    commit = obs.commits
    obs = _ctrl(s, "j")
    staged = obs.preedit
    commit += obs.commits
    candidates = _全候補_から(s, _ctrl(s, "j"))
    _捨てる(s)
    return _変換(typed, staged, candidates, commit)


def _第1候補(s: IBusSession, text: str) -> Optional[str]:
    _打つ(s, text)
    staged = _ctrl(s, "j").preedit
    _捨てる(s)
    return staged


def _出力(s: IBusSession, keys: str):
    """打鍵列 `keys` を1キーずつ打ち、各キーの後の (確定した文字列の列, プリエディット) と、
    最後に Enter を押したときの確定を返す。最後に Reset する。"""
    result = []
    for ch in keys:
        obs = _打つ(s, ch)
        result.append((ch, obs.commits, obs.preedit))
    result.append(("Enter", _押す(s, KEYVAL_RETURN).commits, None))
    s.reset()
    return result


def _ヒントのキーで戻る(s: IBusSession, before: str, *, expect_window: bool = False) -> _観測:
    """`before` の後に `;` を押し、戻ったことの共通の観測を確かめる（N1・N2）。"""
    obs = _打つ(s, before)
    if expect_window:
        assert not obs.window_closed, f"{before} で候補表が開いていない"
    obs = _押す(s, KEYVAL_SEMICOLON)
    assert obs.handled == [True], "; が消費されていない（アプリへ渡した）"
    assert obs.commits == [], f"{before} の後の ; で確定した: {obs.commits}"
    assert obs.preedit == "Kandou;", f"{before} の後の ; で Kandou; に戻らない: {obs.preedit!r}"
    assert obs.window_closed, f"{before} の後の ; で候補表が閉じない: {obs.lookup}"
    return obs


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


# --- SC1: 第1候補の表示からのヒント -------------------------------------------


def test_SC1_Kandouを変換した後のセミコロンとaidaで間道になり候補は変換前のヒントと同じ(s):
    """N1: `;` で感動は確定せず、`Kandou;` に戻る。候補表（並びとページ）は
    `Kandou;aida` + Ctrl-J + Ctrl-J と同じ。"""
    before = _変換する(s, "Kandou;aida")
    assert before.staged == "間道", f"前提: Kandou;aida + Ctrl-J が間道でない: {before}"

    assert _打つ(s, "Kandou^").preedit == "感動"
    _ヒントのキーで戻る(s, "")
    obs = _打つ(s, "aida")
    assert obs.commits == []
    assert obs.preedit == "Kandou;aida"
    obs = _ctrl(s, "j")
    assert obs.preedit == "間道", f"Ctrl-J の第1候補が間道でない: {obs.preedit!r}"
    assert obs.commits == []
    obs = _ctrl(s, "j")
    assert obs.lookup is not None and list(obs.lookup.candidates) == before.candidates[:7], (
        f"候補表の1ページ目が Kandou;aida と違う: {obs.lookup}（期待: {before.candidates[:7]}）"
    )
    after = _全候補_から(s, obs)
    assert after == before.candidates, (
        f"変換した後のヒントの候補が Kandou;aida と違う: {after} / {before.candidates}"
    )
    assert _押す(s, KEYVAL_RETURN).commits == ["間道"], "確定したのは間道だけのはず"


def test_SC1_Waを変換した後のセミコロンとheiwaで和になる(s):
    before = _変換する(s, "Wa;heiwa")
    after = _変換する(s, "Wa^;heiwa")
    assert after.typed == "Wa;heiwa", f"打っている途中のプリエディットが Wa;heiwa でない: {after}"
    assert after.staged == "和", f"Wa Ctrl-J ;heiwa Ctrl-J の第1候補が和でない: {after}"
    assert after.candidates == before.candidates
    assert after.commit == [], f"何も確定しないはず: {after.commit}"


def test_E1_変換した後のヒントのローマ字は大文字と小文字を区別しない(s):
    lower = _変換する(s, "Kandou^;aida")
    upper = _変換する(s, "Kandou^;Aida")
    assert upper.typed == "Kandou;Aida"
    assert upper.staged == lower.staged == "間道", f"{upper} / {lower}"
    assert upper.candidates == lower.candidates
    assert upper.commit == []


def test_E2_スラッシュで区切った本体はLinuxを確定したまま残りのスラッシュとNihongoにセミコロンを足す(s):
    obs = _打つ(s, "Linux/Nihongo^")
    assert obs.commits == ["Linux"], f"Linux が確定していない: {obs.commits}"
    assert obs.preedit == "日本語"

    obs = _押す(s, KEYVAL_SEMICOLON)
    assert obs.handled == [True]
    assert obs.commits == [], f"; で何か確定した: {obs.commits}"
    assert obs.preedit == "/Nihongo;", f"; で /Nihongo; に戻らない: {obs.preedit!r}"

    # Esc で `;` を押す前の 日本語 に戻る。Linux は確定済みのまま、もう一度は出ない。
    obs = _押す(s, KEYVAL_ESCAPE)
    assert obs.preedit == "日本語"
    assert obs.commits == []
    # ヒントが空なら本体だけで変換し、`/` は消えたまま。
    assert _打つ(s, ";^").preedit == "日本語"
    assert _押す(s, KEYVAL_RETURN).commits == ["日本語"], "/ を残さず 日本語 だけが確定するはず"


# --- SC2: 選び直しからのヒント -----------------------------------------------


@pytest.mark.parametrize(
    "before, moves",
    [
        pytest.param("Kandou^^", "", id="開いた直後"),
        pytest.param("Kandou^^", "n", id="Ctrl-Nでページを移った後"),
        pytest.param("Kandou^", "kj", id="Ctrl-Kでカタカナを選んでから開いた"),
    ],
)
def test_SC2_選び直しからのセミコロンでウィンドウが閉じaidaはラベルでなくローマ字になり間道になる(
    s, before, moves
):
    """N2・E3・E4: 選んでいた候補（先頭・次のページの先頭・カタカナ）は確定しない。
    `a` `d` はラベル（`asdfjkl`）だが、`;` の後はローマ字になる。"""
    obs = _打つ(s, before)
    for letter in moves:
        obs = _ctrl(s, letter)
    assert not obs.window_closed, f"{before} {moves} の後に候補表が無い"
    if moves:
        assert _選んでいる候補(obs) != "感動", f"前提: 先頭でない候補を選んでいるはず: {obs.lookup}"
    _ヒントのキーで戻る(s, "")
    for ch, expected in zip("aida", ("Kandou;a", "Kandou;ai", "Kandou;aid", "Kandou;aida")):
        obs = _押す(s, ord(ch))
        assert obs.handled == [True]
        assert obs.commits == [], f"{ch} で確定した（ラベルとして働いた）: {obs.commits}"
        assert obs.preedit == expected, f"{ch} の後のプリエディットが {expected} でない"
        assert obs.window_closed
    obs = _ctrl(s, "j")
    assert obs.preedit == "間道"
    assert obs.commits == []
    assert obs.window_closed, "Ctrl-J で候補表が開いた"


@pytest.mark.parametrize("switch", ["u", "i", "k"])
def test_E3_Ctrl_J直後にCtrl_UIKで替えた後のセミコロンも元のローマ字に戻る(s, switch):
    _打つ(s, "Kandou^")
    shown = _ctrl(s, switch).preedit
    assert shown in ("かんどう", "カンドウ"), f"Ctrl-{switch} の表示: {shown!r}"
    _ヒントのキーで戻る(s, "")
    obs = _打つ(s, "aida^")
    assert obs.preedit == "間道"
    assert obs.commits == [], f"替えた表示が確定した: {obs.commits}"


# --- SC3: 取消 ---------------------------------------------------------------


@pytest.mark.parametrize(
    "before, moves, shown",
    [
        pytest.param("Kandou^", "", "感動", id="第1候補の表示から"),
        pytest.param("Kandou^^", "n", "感動", id="選び直しのページを移った後から"),
        pytest.param("Kandou^", "k", "カンドウ", id="Ctrl-Kで替えた後から"),
    ],
)
@pytest.mark.parametrize("cancel", ["Esc", "Ctrl-G"])
def test_SC3_ヒントを打っている途中のEscとCtrl_Gはセミコロンを押す前の表示に戻り何も確定せず渡さない(
    s, before, moves, shown, cancel
):
    """N3・E5: `Kandou;ai` は文字のまま確定しない。戻った後の Esc は第1候補の表示の Esc と
    同じ（表示中の語を確定して Esc を渡す）。"""
    _打つ(s, before)
    for letter in moves:
        _ctrl(s, letter)
    _ヒントのキーで戻る(s, "")
    assert _打つ(s, "ai").preedit == "Kandou;ai"

    obs = _押す(s, KEYVAL_ESCAPE) if cancel == "Esc" else _ctrl(s, "g")
    assert obs.handled == [True], f"{cancel} が消費されていない（アプリへ渡した）"
    assert obs.preedit == shown, f"{cancel} で {shown} に戻らない: {obs.preedit!r}"
    assert obs.commits == [], f"{cancel} で確定した: {obs.commits}"
    assert obs.window_closed

    # 戻った後の Esc は、第1候補の表示の Esc と同じ。
    obs = _押す(s, KEYVAL_ESCAPE)
    assert obs.commits == [shown], f"戻った後の Esc の確定が {shown} でない: {obs.commits}"
    assert obs.handled == [False], "戻った後の Esc は Esc を渡すはず"
    assert obs.preedit in (None, "")


def test_E6_BackSpaceは1文字ずつ消しセミコロンを消した後のEscはローマ字のまま確定して渡す(s):
    _打つ(s, "Kandou^;ai")
    for expected in ("Kandou;a", "Kandou;", "Kandou"):
        obs = _押す(s, KEYVAL_BACKSPACE)
        assert obs.handled == [True]
        assert obs.preedit == expected, f"BackSpace の後が {expected} でない: {obs.preedit!r}"
        assert obs.commits == []

    obs = _押す(s, KEYVAL_ESCAPE)
    assert obs.commits == ["Kandou"], f"; を消した後の Esc は Kandou を確定するはず: {obs.commits}"
    assert obs.handled == [False], "; を消した後の Esc は Esc を渡すはず"


# --- SC4: 0件と働く範囲 ------------------------------------------------------


@pytest.mark.parametrize(
    "hint",
    [
        pytest.param(";heiwa", id="重なる字が無い"),
        pytest.param(";xyzq", id="見出しが無い"),
        pytest.param(";", id="ヒントが空"),
        pytest.param(";aid", id="打ちかけ"),
        pytest.param(";ai;da", id="区切りがもう1つ"),
    ],
)
def test_SC4_変換した後の絞り込みが0件のときはKandouと同じ候補(s, hint):
    """E7・E8"""
    body = _変換する(s, "Kandou")
    after = _変換する(s, "Kandou^" + hint)
    assert after.typed == "Kandou" + hint, f"打っている途中のプリエディットが打ったとおりでない: {after}"
    assert after.staged == body.staged == "感動", f"{after} / {body}"
    assert after.candidates == body.candidates, (
        f"Kandou Ctrl-J {hint} の候補が Kandou と違う: {after.candidates} / {body.candidates}"
    )
    assert after.commit == body.commit == []


@pytest.mark.parametrize(
    "keys",
    [
        pytest.param("kandou^;aida^", id="先頭が小文字"),
        pytest.param("OkonaU^;aida^", id="送り仮名あり"),
        pytest.param("Nihon^>teki^;aida^", id="接尾辞"),
    ],
)
def test_SC4_ヒントを付けられない本体を変換した後のセミコロンは今と同じに表示中の語を確定する(s, keys):
    """N4: `;` で表示中の語が確定し、`;` から次の入力になる（fcitx5 版の HintKey を空にしたときとの
    比べ方は設定が要るので M031）。"""
    out = _出力(s, keys)
    semi = keys.index(";")
    shown = out[semi - 1][2]
    _ch, commit, preedit = out[semi]
    assert shown and commit == [shown], f"; で表示中の語 {shown!r} が確定していない: {out}"
    assert preedit == ";", f"; から次の入力にならない: {preedit!r}"
    assert "間道" not in [p for _c, _commits, p in out], f"絞り込みが働いた: {out}"


# --- SC5: 表示・学習・フォーカス ----------------------------------------------


def test_SC5_打っている途中は打ったとおりでガイドは絞り込んだ第1候補(s):
    _打つ(s, "Kandou^")
    obs = _打つ(s, ";aida")
    assert obs.preedit == "Kandou;aida"
    assert obs.commits == []
    assert obs.aux == "[間道]", f"ガイドが [間道] でない: {obs.aux!r}"


def test_SC5_変換した後のヒントで確定してもヒントの読みとつながった読みは学習しない(s):
    """N5: 学習は本体の読み「かんどう」だけを使う。"""
    aida_before = _第1候補(s, "Aida")
    joined_before = _第1候補(s, "Kandouaida")
    assert _第1候補(s, "Kandou") != "間道", "前提: Kandou の第1候補は間道でない"

    obs = _打つ(s, "Kandou^;aida^")
    assert obs.preedit == "間道"
    assert obs.commits == []
    assert _押す(s, KEYVAL_RETURN).commits == ["間道"]

    assert _第1候補(s, "Aida") == aida_before, "ヒントの読みの候補の順が変わった"
    assert _第1候補(s, "Kandouaida") == joined_before, "つながった読みの候補の順が変わった"
    assert _第1候補(s, "Kandou") == "間道", "本体の読み「かんどう」で学習していない"


@pytest.mark.parametrize(
    "before, moves",
    [
        pytest.param("Kandou^", "", id="第1候補の表示から"),
        pytest.param("Kandou^^", "n", id="選び直しから"),
    ],
)
def test_E9_ヒントを打っている途中のリセットはセミコロンを押す前の表示を確定する(s, before, moves):
    """確定を伴うリセットでは、`;` を押す前の表示（感動）を確定する。`Kandou;ai` は出さない。"""
    _打つ(s, before)
    for letter in moves:
        _ctrl(s, letter)
    _打つ(s, ";ai")
    obs = _reset(s)
    assert obs.commits == ["感動"], f"リセットで感動が確定していない: {obs.commits}"
    # 後に何も残っていない。
    obs = _打つ(s, "a")
    assert obs.commits == []
    assert obs.preedit == "a"


def test_E9_ヒントを打っている途中で別のアプリへフォーカスが移ると何も出さない(s):
    """本当のフォーカスの喪失は、第1候補の表示のときと同じく何も確定しない。
    `Kandou;ai` を文字のまま出すこともない。"""
    _打つ(s, "Kandou^;ai")
    _捨てる(s)
    obs = _打つ(s, "a")
    assert obs.commits == []
    assert obs.preedit == "a"
