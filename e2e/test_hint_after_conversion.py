"""変換した後のヒント（M021、fcitx5-sekka issue #4、ddskk の skk-hint の▼の `;`）の隔離 DBus E2E。

Ctrl-J の後の2つの状態（第1候補を置いた状態・選び直しの状態）でヒントのキー（既定 `;`）を
押すと、表示中の語を確定せずに元のローマ字へ戻してヒントのキーを足す（案A）。そこから先は
変換前のヒント（M012、`e2e/test_hint_narrowing.py`）と同じに動く。ヒントを打っている途中の
Esc・Ctrl-G は `;` を押す前の表示に戻り（2-ii）、BackSpace は1文字ずつ消す（2-a）。

INTENT の SC1〜SC5 と端のケース（E1〜E9）を、PLAN の Surface contract の Walkthrough 1〜5 の
とおりに、隔離した fcitx5 にキーと設定の変更を DBus で送って確かめる。観測点は
UpdateFormattedPreedit（プリエディット）・UpdateClientSideUI（候補ウィンドウと auxUp の
ガイド）・CommitString（アプリに確定した文字列）・ForwardKey（アプリへ渡したキー）だけである。

辞書はフル辞書（`fulldict_db`、SKK-JISYO.L 由来）。SKK-JISYO.L では
かんどう /感動/勘当/完動/間道/官道/貫道/、あいだ /間/相田/…/、わ /和/輪/…/、へいわ /平和/。
テストごとに新しい隔離 HOME で起動するので、ユーザー辞書は空から始まる。フル辞書が無いときは
`fulldict_db` が skip する（`SEKKA_E2E_REQUIRE_FULLDICT=1` の下では fail になる）。

補助は `test_hint_narrowing.py` から import せず、このファイルに置く。打鍵列は文字列で書き、
`^` は Ctrl-J を表す（`Kandou^;aida^` = `Kandou` Ctrl-J `;aida` Ctrl-J）。
"""

from __future__ import annotations

from typing import List, Optional

import pytest
from jeepney import new_method_call

from dbus_helpers import (
    CAPS_FOR_E2E,
    CONTROL,
    KEYSYM,
    SEKKA_ADDON_URI,
    candidates_from_client_side_ui,
    drain_all,
    process_key,
    release_key,
    set_config,
)

RETURN = KEYSYM["Return"]
BACKSPACE = KEYSYM["BackSpace"]
ESCAPE = KEYSYM["Escape"]

#: dbus_helpers.KEYSYM に無い記号。X11 keysym は印字可能 ASCII 域で code point と一致する。
_記号 = {"/": 0x2F, ">": 0x3E}

#: 1つの候補の列を集めるときに読むページの上限（無限ループの防止）。
_ページの上限 = 1000

#: `CapabilityFlag::ClientUnfocusCommit`（bit 5）。立てないと FocusOut で fcitx5 本体が
#: client preedit（`Kandou;ai`）を自分で確定してしまい、実 Wayland の振る舞いと違う
#: （`e2e/test_sands_sticky.py` と同じ）。このファイルのセッションはすべて立てる。
_CAP_CLIENT_UNFOCUS_COMMIT = 1 << 5


# --- 補助 ------------------------------------------------------------------


def _session(sekka_session_factory, dict_db):
    """実 Wayland と同じく `ClientUnfocusCommit` を立てたセッション。候補を見比べるときは
    FocusOut で何も確定せずに捨てる（`_捨てる`）ので、学習で候補の順が変わらない。"""
    session = sekka_session_factory(dict_path=dict_db)
    session.conn.send_and_get_reply(
        new_method_call(
            session.addr,
            "SetCapability",
            "t",
            (CAPS_FOR_E2E | _CAP_CLIENT_UNFOCUS_COMMIT,),
        )
    )
    drain_all(session.conn, session.queue, settle=0.1)
    session.queue.clear()
    return session


def _観測(session):
    step = drain_all(session.conn, session.queue, settle=0.1)
    session.queue.clear()
    return step


def _設定(session, **values) -> None:
    """設定を変えて、設定の反映で出たシグナルを捨てる。"""
    set_config(session.conn, SEKKA_ADDON_URI, {k: ("s", v) for k, v in values.items()})
    _観測(session)


def _keysym(ch: str) -> int:
    return _記号.get(ch, KEYSYM.get(ch, 0))


def _押す(session, keysym: int, state: int = 0) -> bool:
    handled = process_key(session.conn, session.addr, keysym, state=state)
    release_key(session.conn, session.addr, keysym, state=state)
    return handled


def _打つ(session, keys: str):
    """打鍵列を1つずつ押して離し、最後に観測した結果を返す。`^` は Ctrl-J。"""
    for ch in keys:
        if ch == "^":
            assert _押す(session, KEYSYM["j"], state=CONTROL) is True, "Ctrl-J が消費されていない"
        else:
            assert _押す(session, _keysym(ch)) is True, f"{ch!r} の押しが消費されていない"
    return _観測(session)


def _ctrl(session, letter: str):
    _押す(session, KEYSYM[letter], state=CONTROL)
    return _観測(session)


def _キー(session, keysym: int):
    """1つのキーを押して離し、(消費したか, 観測) を返す。"""
    handled = _押す(session, keysym)
    return handled, _観測(session)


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


def _aux(step) -> Optional[str]:
    signal = _パネル(step)
    if signal is None:
        return None
    return _テキスト(signal.body[2])


def _ページ(step):
    """最後のパネルの (候補のページ, カーソル, 次のページがあるか)。"""
    signal = _パネル(step)
    if signal is None:
        return None
    page, cursor = candidates_from_client_side_ui(signal)
    return page, cursor, bool(signal.body[8])


def _ウィンドウが閉じている(step) -> bool:
    """観測の中で最後に描いたパネルに候補が無い（パネルを描き直していなければ真）。"""
    page = _ページ(step)
    return page is None or not page[0]


def _確定列(step) -> List[str]:
    return [sig.body[0] for sig in step.get("CommitString", [])]


def _転送列(step) -> list:
    return list(step.get("ForwardKey", []))


def _メソッド(session, name: str):
    session.conn.send_and_get_reply(new_method_call(session.addr, name, "", ()))
    return _観測(session)


def _捨てる(session) -> None:
    """FocusOut と FocusIn で、何も確定せず（学習もせず）に入力を捨てる（D-14）。"""
    step = _メソッド(session, "FocusOut")
    assert _確定列(step) == [], f"FocusOut で確定した: {_確定列(step)}"
    _メソッド(session, "FocusIn")


def _選んでいる候補(step) -> Optional[str]:
    page = _ページ(step)
    if page is None:
        return None
    candidates, cursor, _has_next = page
    if not candidates or not 0 <= cursor < len(candidates):
        return None
    return candidates[cursor]


def _全候補_から(session, step) -> List[str]:
    """選び直しを開いた直後の観測 `step` から、候補の全体を返す。

    1ページ（7件）ずつ Ctrl-N で次のページへ進みながら読む（M013）。読んだ後は Esc で
    第1候補に戻す。ウィンドウが開いていなければ空の列。
    """
    page = _ページ(step)
    if page is None or not page[0]:
        return []
    result: List[str] = []
    for _ in range(_ページの上限):
        candidates, cursor, has_next = page
        assert cursor == 0, f"ページの先頭を選んでいない: {cursor} {candidates}"
        result.extend(candidates)
        if not has_next:
            break
        _押す(session, KEYSYM["n"], state=CONTROL)
        page = _ページ(_観測(session))
        assert page is not None and page[0], "Ctrl-N の後に候補ウィンドウが無い"
    else:
        pytest.fail(f"候補のページが {_ページの上限} を超えた")
    _押す(session, ESCAPE)
    _観測(session)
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


def _変換する(session, keys: str) -> _変換:
    """`keys`（`^` は Ctrl-J、最後の Ctrl-J は付けない）を打ち、Ctrl-J で第1候補を置き、
    もう一度の Ctrl-J で開いた候補の全体を読み、何も確定せずに捨てる（学習しない）。
    """
    step = _打つ(session, keys)
    typed = _preedit(step)
    commit = _確定列(step)
    step = _ctrl(session, "j")
    staged = _preedit(step)
    commit += _確定列(step)
    candidates = _全候補_から(session, _ctrl(session, "j"))
    _捨てる(session)
    return _変換(typed, staged, candidates, commit)


def _第1候補(session, text: str) -> Optional[str]:
    _打つ(session, text)
    staged = _preedit(_ctrl(session, "j"))
    _捨てる(session)
    return staged


def _出力(session, keys: str):
    """打鍵列 `keys` を1キーずつ打ち、各キーの後の (確定した文字列の列, プリエディット) と、
    最後に Enter を押したときの確定を返す。最後に Reset する。"""
    result = []
    for ch in keys:
        step = _打つ(session, ch)
        result.append((ch, _確定列(step), _preedit(step)))
    _押す(session, RETURN)
    result.append(("Enter", _確定列(_観測(session)), None))
    _メソッド(session, "Reset")
    return result


def _ヒントのキーで戻る(session, before: str, *, expect_window: bool = False):
    """`before` の後に `;` を押し、戻ったことの共通の観測を確かめる（N1・N2）。"""
    step = _打つ(session, before)
    if expect_window:
        page = _ページ(step)
        assert page is not None and page[0], f"{before} で候補ウィンドウが開いていない"
    handled, step = _キー(session, KEYSYM[";"])
    assert handled is True, "; が消費されていない"
    assert _確定列(step) == [], f"{before} の後の ; で確定した: {_確定列(step)}"
    assert _転送列(step) == [], f"{before} の後の ; でキーを渡した"
    assert _preedit(step) == "Kandou;", f"{before} の後の ; で Kandou; に戻らない: {_preedit(step)!r}"
    assert _ウィンドウが閉じている(step), f"{before} の後の ; で候補ウィンドウが閉じない: {_ページ(step)}"
    return step


# --- SC1: 第1候補の表示からのヒント（Walkthrough 1） -------------------------------


@pytest.mark.e2e
def test_SC1_Kandouを変換した後のセミコロンとaidaで間道になり候補は変換前のヒントと同じ(
    fulldict_db, sekka_session_factory
):
    """N1: `;` で感動は確定せず、`Kandou;` に戻る。候補ウィンドウ（並びとページ）は
    `Kandou;aida` + Ctrl-J + Ctrl-J と同じ。"""
    s = _session(sekka_session_factory, fulldict_db)
    before = _変換する(s, "Kandou;aida")
    assert before.staged == "間道", f"前提: Kandou;aida + Ctrl-J が間道でない: {before}"

    step = _打つ(s, "Kandou^")
    assert _preedit(step) == "感動"
    _ヒントのキーで戻る(s, "")
    step = _打つ(s, "aida")
    assert _確定列(step) == []
    assert _preedit(step) == "Kandou;aida"
    step = _ctrl(s, "j")
    assert _preedit(step) == "間道", f"Ctrl-J の第1候補が間道でない: {_preedit(step)!r}"
    assert _確定列(step) == []
    step = _ctrl(s, "j")
    page = _ページ(step)
    assert page is not None and page[0] == before.candidates[:7], (
        f"候補ウィンドウの1ページ目が Kandou;aida と違う: {page}（期待: {before.candidates[:7]}）"
    )
    after = _全候補_から(s, step)
    assert after == before.candidates, (
        f"変換した後のヒントの候補が Kandou;aida と違う: {after} / {before.candidates}"
    )
    _押す(s, RETURN)
    assert _確定列(_観測(s)) == ["間道"], "確定したのは間道だけのはず"


@pytest.mark.e2e
def test_SC1_Waを変換した後のセミコロンとheiwaで和になる(fulldict_db, sekka_session_factory):
    s = _session(sekka_session_factory, fulldict_db)
    before = _変換する(s, "Wa;heiwa")
    after = _変換する(s, "Wa^;heiwa")
    assert after.typed == "Wa;heiwa", f"打っている途中のプリエディットが Wa;heiwa でない: {after}"
    assert after.staged == "和", f"Wa Ctrl-J ;heiwa Ctrl-J の第1候補が和でない: {after}"
    assert after.candidates == before.candidates
    assert after.commit == [], f"何も確定しないはず: {after.commit}"


@pytest.mark.e2e
def test_E1_変換した後のヒントのローマ字は大文字と小文字を区別しない(
    fulldict_db, sekka_session_factory
):
    s = _session(sekka_session_factory, fulldict_db)
    lower = _変換する(s, "Kandou^;aida")
    upper = _変換する(s, "Kandou^;Aida")
    assert upper.typed == "Kandou;Aida"
    assert upper.staged == lower.staged == "間道", f"{upper} / {lower}"
    assert upper.candidates == lower.candidates
    assert upper.commit == []


@pytest.mark.e2e
def test_E2_スラッシュで区切った本体はLinuxを確定したまま残りのスラッシュとNihongoにセミコロンを足す(
    fulldict_db, sekka_session_factory
):
    s = _session(sekka_session_factory, fulldict_db)
    step = _打つ(s, "Linux/Nihongo^")
    assert _確定列(step) == ["Linux"], f"Linux が確定していない: {_確定列(step)}"
    assert _preedit(step) == "日本語"

    handled, step = _キー(s, KEYSYM[";"])
    assert handled is True
    assert _確定列(step) == [], f"; で何か確定した: {_確定列(step)}"
    assert _preedit(step) == "/Nihongo;", f"; で /Nihongo; に戻らない: {_preedit(step)!r}"

    # Esc で `;` を押す前の 日本語 に戻る。Linux は確定済みのまま、もう一度は出ない。
    _押す(s, ESCAPE)
    step = _観測(s)
    assert _preedit(step) == "日本語"
    assert _確定列(step) == []
    # ヒントが空なら本体だけで変換し、`/` は消えたまま。
    step = _打つ(s, ";^")
    assert _preedit(step) == "日本語"
    _押す(s, RETURN)
    assert _確定列(_観測(s)) == ["日本語"], "/ を残さず 日本語 だけが確定するはず"


# --- SC2: 選び直しからのヒント（Walkthrough 2） -----------------------------------


@pytest.mark.e2e
@pytest.mark.parametrize(
    "before, moves",
    [
        pytest.param("Kandou^^", "", id="開いた直後"),
        pytest.param("Kandou^^", "n", id="Ctrl-Nでページを移った後"),
        pytest.param("Kandou^", "kj", id="Ctrl-Kでカタカナを選んでから開いた"),
    ],
)
def test_SC2_選び直しからのセミコロンでウィンドウが閉じaidaはラベルでなくローマ字になり間道になる(
    fulldict_db, sekka_session_factory, before, moves
):
    """N2・E3・E4: 選んでいた候補（先頭・次のページの先頭・カタカナ）は確定しない。
    `a` `d` はラベル（既定 `asdfjkl`）だが、`;` の後はローマ字になる。"""
    s = _session(sekka_session_factory, fulldict_db)
    _打つ(s, before)
    step = None
    for letter in moves:
        step = _ctrl(s, letter)
    if moves:
        page = _ページ(step)
        assert page is not None and page[0], f"{moves} の後に候補ウィンドウが無い"
        assert _選んでいる候補(step) != "感動", f"前提: 先頭でない候補を選んでいるはず: {page}"
    _ヒントのキーで戻る(s, "")
    for ch, expected in zip("aida", ("Kandou;a", "Kandou;ai", "Kandou;aid", "Kandou;aida")):
        handled, step = _キー(s, _keysym(ch))
        assert handled is True
        assert _確定列(step) == [], f"{ch} で確定した（ラベルとして働いた）: {_確定列(step)}"
        assert _preedit(step) == expected, f"{ch} の後のプリエディットが {expected} でない"
        assert _ウィンドウが閉じている(step)
    step = _ctrl(s, "j")
    assert _preedit(step) == "間道"
    assert _確定列(step) == []
    assert _ウィンドウが閉じている(step), "Ctrl-J で候補ウィンドウが開いた"


@pytest.mark.e2e
@pytest.mark.parametrize("switch", ["u", "i", "k"])
def test_E3_Ctrl_J直後にCtrl_UIKで替えた後のセミコロンも元のローマ字に戻る(
    fulldict_db, sekka_session_factory, switch
):
    s = _session(sekka_session_factory, fulldict_db)
    _打つ(s, "Kandou^")
    shown = _preedit(_ctrl(s, switch))
    assert shown in ("かんどう", "カンドウ"), f"Ctrl-{switch} の表示: {shown!r}"
    _ヒントのキーで戻る(s, "")
    step = _打つ(s, "aida^")
    assert _preedit(step) == "間道"
    assert _確定列(step) == [], f"替えた表示が確定した: {_確定列(step)}"


# --- SC3: 取消（Walkthrough 3） -------------------------------------------------


@pytest.mark.e2e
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
    fulldict_db, sekka_session_factory, before, moves, shown, cancel
):
    """N3・E5: `Kandou;ai` は文字のまま確定しない。戻った後の Esc は第1候補の表示の Esc と
    同じ（表示中の語を確定して Esc を渡す）。"""
    s = _session(sekka_session_factory, fulldict_db)
    _打つ(s, before)
    for letter in moves:
        _ctrl(s, letter)
    _ヒントのキーで戻る(s, "")
    assert _preedit(_打つ(s, "ai")) == "Kandou;ai"

    if cancel == "Esc":
        handled, step = _キー(s, ESCAPE)
    else:
        handled = _押す(s, KEYSYM["g"], state=CONTROL)
        step = _観測(s)
    assert handled is True, f"{cancel} が消費されていない"
    assert _preedit(step) == shown, f"{cancel} で {shown} に戻らない: {_preedit(step)!r}"
    assert _確定列(step) == [], f"{cancel} で確定した: {_確定列(step)}"
    assert _転送列(step) == [], f"{cancel} でキーを渡した"
    assert _ウィンドウが閉じている(step)

    # 戻った後の Esc は、第1候補の表示の Esc と同じ。
    handled, step = _キー(s, ESCAPE)
    assert _確定列(step) == [shown], f"戻った後の Esc の確定が {shown} でない: {_確定列(step)}"
    assert len(_転送列(step)) == 1, "戻った後の Esc は Esc を渡すはず"
    assert _preedit(step) in (None, "")


@pytest.mark.e2e
def test_E6_BackSpaceは1文字ずつ消しセミコロンを消した後のEscはローマ字のまま確定して渡す(
    fulldict_db, sekka_session_factory
):
    s = _session(sekka_session_factory, fulldict_db)
    _打つ(s, "Kandou^;ai")
    for expected in ("Kandou;a", "Kandou;", "Kandou"):
        handled, step = _キー(s, BACKSPACE)
        assert handled is True
        assert _preedit(step) == expected, f"BackSpace の後が {expected} でない: {_preedit(step)!r}"
        assert _確定列(step) == []
        assert _転送列(step) == []

    handled, step = _キー(s, ESCAPE)
    assert _確定列(step) == ["Kandou"], f"; を消した後の Esc は Kandou を確定するはず: {_確定列(step)}"
    assert len(_転送列(step)) == 1, "; を消した後の Esc は Esc を渡すはず"


# --- SC4: 0件と働く範囲（Walkthrough 4） -------------------------------------------


@pytest.mark.e2e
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
def test_SC4_変換した後の絞り込みが0件のときはKandouと同じ候補(
    fulldict_db, sekka_session_factory, hint
):
    """E7・E8"""
    s = _session(sekka_session_factory, fulldict_db)
    body = _変換する(s, "Kandou")
    after = _変換する(s, "Kandou^" + hint)
    assert after.typed == "Kandou" + hint, f"打っている途中のプリエディットが打ったとおりでない: {after}"
    assert after.staged == body.staged == "感動", f"{after} / {body}"
    assert after.candidates == body.candidates, (
        f"Kandou Ctrl-J {hint} の候補が Kandou と違う: {after.candidates} / {body.candidates}"
    )
    assert after.commit == body.commit == []


@pytest.mark.e2e
@pytest.mark.parametrize(
    "keys",
    [
        pytest.param("kandou^;aida^", id="先頭が小文字"),
        pytest.param("OkonaU^;aida^", id="送り仮名あり"),
        pytest.param("Nihon^>teki^;aida^", id="接尾辞"),
    ],
)
def test_SC4_ヒントを付けられない本体を変換した後のセミコロンは今と同じに表示中の語を確定する(
    fulldict_db, sekka_session_factory, keys
):
    """N4: base（5b3afa7）と同じ出力。base の振る舞いは HintKey を空にしたときと同じなので、
    それと1キーずつ比べ、`;` で表示中の語が確定していることを直接も見る。"""
    s = _session(sekka_session_factory, fulldict_db)
    with_hint = _出力(s, keys)
    _設定(s, HintKey="")
    without_hint = _出力(s, keys)
    assert with_hint == without_hint, f"HintKey を空にしたときと違う: {with_hint} / {without_hint}"

    semi = keys.index(";")
    shown = with_hint[semi - 1][2]
    _ch, commit, preedit = with_hint[semi]
    assert shown and commit == [shown], f"; で表示中の語 {shown!r} が確定していない: {commit}"
    assert preedit == ";", f"; から次の入力にならない: {preedit!r}"


@pytest.mark.e2e
def test_SC4_StickyShiftKeyがセミコロンのときはsticky_shiftを優先し今と同じ(
    fulldict_db, sekka_session_factory
):
    """N4: `StickyShiftKey` を `HintKey` と同じ `;` にしたときの出力は、HintKey を空に
    したとき（base の振る舞い）と同じで、間道にならない。"""
    s = _session(sekka_session_factory, fulldict_db)
    _設定(s, StickyShiftKey="semicolon", HintKey="")
    sticky_only = _出力(s, "Kandou^;aida^")
    _設定(s, HintKey="semicolon")
    both = _出力(s, "Kandou^;aida^")
    assert both == sticky_only, f"sticky と同じキーで変換した後のヒントが働いた: {both} / {sticky_only}"
    assert "間道" not in [preedit for _ch, _commit, preedit in both]
    assert any("感動" in commit for _ch, commit, _preedit in both), f"感動が確定していない: {both}"


# --- SC5: 表示・学習・フォーカス（Walkthrough 5） ------------------------------------


@pytest.mark.e2e
def test_SC5_打っている途中は打ったとおりでガイドは絞り込んだ第1候補(
    fulldict_db, sekka_session_factory
):
    s = _session(sekka_session_factory, fulldict_db)
    _打つ(s, "Kandou^")
    step = _打つ(s, ";aida")
    assert _preedit(step) == "Kandou;aida"
    assert _確定列(step) == []
    assert _aux(step) == "[間道]", f"ガイドが [間道] でない: {_aux(step)!r}"


@pytest.mark.e2e
def test_SC5_変換した後のヒントで確定してもヒントの読みとつながった読みは学習しない(
    fulldict_db, sekka_session_factory
):
    """N5: 学習は本体の読み「かんどう」だけを使う。"""
    s = _session(sekka_session_factory, fulldict_db)
    aida_before = _第1候補(s, "Aida")
    joined_before = _第1候補(s, "Kandouaida")
    assert _第1候補(s, "Kandou") != "間道", "前提: Kandou の第1候補は間道でない"

    step = _打つ(s, "Kandou^;aida^")
    assert _preedit(step) == "間道"
    assert _確定列(step) == []
    _押す(s, RETURN)
    assert _確定列(_観測(s)) == ["間道"]

    assert _第1候補(s, "Aida") == aida_before, "ヒントの読みの候補の順が変わった"
    assert _第1候補(s, "Kandouaida") == joined_before, "つながった読みの候補の順が変わった"
    assert _第1候補(s, "Kandou") == "間道", "本体の読み「かんどう」で学習していない"


@pytest.mark.e2e
def test_SC5_変換した後のヒントの選び直しのCtrl_Rの単語登録の読みは本体の読み(
    fulldict_db, sekka_session_factory
):
    s = _session(sekka_session_factory, fulldict_db)
    _打つ(s, "Kandou^;aida^^")
    step = _ctrl(s, "r")
    assert _preedit(step) == "かんどう", f"登録の読みが本体の読みでない: {_preedit(step)!r}"
    assert _aux(step) == "登録 ", f"単語登録に入っていない: {_aux(step)!r}"
    _押す(s, ESCAPE)
    _観測(s)


@pytest.mark.e2e
@pytest.mark.parametrize(
    "before, moves",
    [
        pytest.param("Kandou^", "", id="第1候補の表示から"),
        pytest.param("Kandou^^", "n", id="選び直しから"),
    ],
)
def test_E9_ヒントを打っている途中のリセットはセミコロンを押す前の表示を確定する(
    fulldict_db, sekka_session_factory, before, moves
):
    """確定を伴うリセット（同じアプリの中で入力位置が変わる・入力メソッドの切り替え、
    D-15）では、`;` を押す前の表示（感動）を確定する。`Kandou;ai` は出さない。"""
    s = _session(sekka_session_factory, fulldict_db)
    _打つ(s, before)
    for letter in moves:
        _ctrl(s, letter)
    _打つ(s, ";ai")
    step = _メソッド(s, "Reset")
    assert _確定列(step) == ["感動"], f"リセットで感動が確定していない: {_確定列(step)}"
    assert _転送列(step) == []
    # 後に何も残っていない。
    step = _打つ(s, "a")
    assert _確定列(step) == []
    assert _preedit(step) == "a"


@pytest.mark.e2e
def test_E9_ヒントを打っている途中で別のアプリへフォーカスが移ると何も出さない(
    fulldict_db, sekka_session_factory
):
    """本当のフォーカスの喪失（D-14）は、第1候補の表示のときと同じく何も確定しない。
    `Kandou;ai` を文字のまま出すこともない。"""
    s = _session(sekka_session_factory, fulldict_db)
    _打つ(s, "Kandou^;ai")
    step = _メソッド(s, "FocusOut")
    assert _確定列(step) == [], f"FocusOut で確定した: {_確定列(step)}"
    assert _転送列(step) == []
    _メソッド(s, "FocusIn")
    step = _打つ(s, "a")
    assert _確定列(step) == []
    assert _preedit(step) == "a"
