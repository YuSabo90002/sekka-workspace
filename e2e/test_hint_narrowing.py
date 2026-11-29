"""ヒントによる候補の絞り込み（M012、fcitx5-sekka issue #3、ddskk の skk-hint）の隔離 DBus E2E。

SC1〜SC5 と端のケース（E1〜E14）を、隔離した fcitx5 にキーと設定の変更を DBus で送って
確かめる。観測点は UpdateFormattedPreedit（プリエディット）・UpdateClientSideUI（候補
ウィンドウと auxUp のガイド）・CommitString（アプリに確定した文字列）だけである。

辞書はフル辞書（`fulldict_db`、SKK-JISYO.L 由来）。SKK-JISYO.L では
かんどう /感動/勘当/完動/間道/官道/貫道/、あいだ /間/相田/愛田/藍田/会田/合田/英田/、
わ /和/輪/環/話/羽/…/、へいわ /平和/。ヒントの読みの候補の字の集合は、テストが
SKK-JISYO.L の元の行から作る（注釈 `;…` は除く）。テストごとに新しい隔離 HOME で起動するので、
ユーザー辞書は空から始まる。フル辞書が無いときは `fulldict_db` が skip する
（`SEKKA_E2E_REQUIRE_FULLDICT=1` の下では fail になり、黙って抜けない）。

候補ウィンドウは1ページ7件（既定の選ぶキー `asdfjkl`、M013）なので、候補の全体は
選び直しで Ctrl-N を1回ずつ押して次のページへ進みながら、1ページずつ読んで集める
（`_全候補_から`）。

設定は `Controller1.SetConfig` で変える（`e2e/test_sands_sticky.py` と同じ方法）。
`HintKey`・`StickyShiftKey` はキーの文字列（`("s", "semicolon")`、空は `("s", "")`）。
設定の反映は既存の経路（`reloadConfig`）を通るので、打っている途中のローマ字はそのときに
確定する（M010 までと同じ）。
"""

from __future__ import annotations

from typing import List, Optional, Set

import pytest
from jeepney import new_method_call

from conftest import _find_skkjisyo
from dbus_helpers import (
    CONTROL,
    KEYSYM,
    SEKKA_ADDON_URI,
    candidates_from_client_side_ui,
    config_option_types,
    drain_all,
    get_config,
    process_key,
    release_key,
    set_config,
)

RETURN = KEYSYM["Return"]
BACKSPACE = KEYSYM["BackSpace"]
ESCAPE = KEYSYM["Escape"]

#: dbus_helpers.KEYSYM に無い記号。X11 keysym は印字可能 ASCII 域で code point と一致する。
_記号 = {"/": 0x2F, ">": 0x3E, "+": 0x2B}

#: 1つの候補の列を集めるときに読むページの上限（無限ループの防止）。
_ページの上限 = 1000


# --- 補助 ------------------------------------------------------------------


def _session(sekka_session_factory, dict_db):
    session = sekka_session_factory(dict_path=dict_db)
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


def _打つ(session, text: str):
    """文字列を1文字ずつ押して離し、最後に観測した結果を返す。"""
    for ch in text:
        assert _押す(session, _keysym(ch)) is True, f"{ch!r} の押しが消費されていない"
    return _観測(session)


def _ctrl(session, letter: str):
    _押す(session, KEYSYM[letter], state=CONTROL)
    return _観測(session)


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


def _確定列(step) -> List[str]:
    return [sig.body[0] for sig in step.get("CommitString", [])]


def _メソッド(session, name: str):
    session.conn.send_and_get_reply(new_method_call(session.addr, name, "", ()))
    return _観測(session)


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

    1ページ（7件）ずつ読む。Ctrl-N を1回押すと次のページの先頭に移るので（M013）、
    次のページが無くなるまで繰り返す。ウィンドウが開いていなければ空の列。読んだ後は
    Esc で第1候補に戻す。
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


def _変換する(session, text: str) -> _変換:
    """`text` を打ち、Ctrl-J で第1候補を置き、もう一度の Ctrl-J で開いた候補の全体を読み、
    Esc で第1候補に戻して Enter で確定する。プリエディット・第1候補・候補・確定する文字列を返す。

    確定するのは第1候補なので、学習で候補の順は変わらない。
    """
    typed = _preedit(_打つ(session, text))
    staged = _preedit(_ctrl(session, "j"))
    candidates = _全候補_から(session, _ctrl(session, "j"))
    _押す(session, RETURN)
    commit = _確定列(_観測(session))
    _メソッド(session, "Reset")
    return _変換(typed, staged, candidates, commit)


def _第1候補(session, text: str) -> Optional[str]:
    _打つ(session, text)
    staged = _preedit(_ctrl(session, "j"))
    _メソッド(session, "Reset")
    return staged


def _ヒントの字(reading: str) -> Set[str]:
    """SKK-JISYO.L の `reading` の行の候補（注釈を除く）に含まれる字の集合。"""
    source = _find_skkjisyo()
    assert source is not None, "SKK-JISYO.L が見つからない"
    text = source.read_bytes().decode("euc_jis_2004", errors="replace")
    prefix = reading + " /"
    for line in text.splitlines():
        if line.startswith(prefix):
            words = [w.split(";")[0] for w in line[len(prefix) :].split("/") if w]
            return {ch for word in words for ch in word}
    pytest.fail(f"SKK-JISYO.L に {reading} の行が無い")


def _絞る(candidates: List[str], chars: Set[str]) -> List[str]:
    return [c for c in candidates if set(c) & chars]


# --- SC1: 絞り込み ------------------------------------------------------------


@pytest.mark.e2e
def test_SC1_Kandou_aidaの第1候補は間道で候補はKandouの候補をあいだの字で絞ったもの(
    fulldict_db, sekka_session_factory
):
    """E5・E7: 残る候補は `Kandou` + Ctrl-J の候補のうち、あいだの候補の字を1文字でも持つ
    ものだけで、順はそのまま、新しい候補は加わらない。"""
    s = _session(sekka_session_factory, fulldict_db)
    body = _変換する(s, "Kandou")
    chars = _ヒントの字("あいだ")
    expected = _絞る(body.candidates, chars)
    assert "間道" in expected, f"Kandou の候補に間道が無い: {body.candidates}"

    hinted = _変換する(s, "Kandou;aida")
    assert hinted.staged == "間道", f"Kandou;aida + Ctrl-J の第1候補が間道でない: {hinted}"
    assert hinted.candidates == expected, (
        f"絞り込んだ候補が規則と違う: {hinted.candidates}（期待: {expected}、"
        f"Kandou の候補: {body.candidates}）"
    )
    assert hinted.commit == ["間道"], f"間道が確定していない: {hinted.commit}"


@pytest.mark.e2e
def test_SC1_Wa_heiwaの第1候補は和でヒントの候補の字をすべて見る(
    fulldict_db, sekka_session_factory
):
    """E7: ヒントの候補「平和」の字（平・和）のどれかを持つ候補だけが残る。"""
    s = _session(sekka_session_factory, fulldict_db)
    body = _変換する(s, "Wa")
    expected = _絞る(body.candidates, _ヒントの字("へいわ"))
    hinted = _変換する(s, "Wa;heiwa")
    assert hinted.staged == "和", f"Wa;heiwa + Ctrl-J の第1候補が和でない: {hinted}"
    assert hinted.candidates == expected, (
        f"絞り込んだ候補が規則と違う: {hinted.candidates}（期待: {expected}）"
    )


@pytest.mark.e2e
def test_E4_ヒントのローマ字は大文字と小文字を区別しない(fulldict_db, sekka_session_factory):
    s = _session(sekka_session_factory, fulldict_db)
    lower = _変換する(s, "Kandou;aida")
    upper = _変換する(s, "Kandou;Aida")
    assert upper.staged == lower.staged == "間道"
    assert upper.candidates == lower.candidates, (
        f"Kandou;Aida と Kandou;aida の候補が違う: {upper.candidates} / {lower.candidates}"
    )


@pytest.mark.e2e
def test_E3_区切りが2つあるときは最初の区切りで分けヒントの見出しが無いので本体の候補(
    fulldict_db, sekka_session_factory
):
    s = _session(sekka_session_factory, fulldict_db)
    body = _変換する(s, "Kandou")
    hinted = _変換する(s, "Kandou;ai;da")
    assert hinted.staged == body.staged
    assert hinted.candidates == body.candidates, (
        f"Kandou;ai;da の候補が Kandou と違う: {hinted.candidates} / {body.candidates}"
    )


@pytest.mark.e2e
def test_E10_選び直しのCtrl_JとCtrl_NとCtrl_Pとラベルは絞り込んだ候補の中で働きEscとCtrl_Gは第1候補に戻る(
    fulldict_db, sekka_session_factory
):
    s = _session(sekka_session_factory, fulldict_db)
    body = _変換する(s, "Wa")
    expected = _絞る(body.candidates, _ヒントの字("へいわ"))
    assert len(expected) >= 2, f"選び直しを確かめるには候補が2つ以上要る: {expected}"
    assert len(expected) > 14, f"3ページ以上ある前提が崩れた: {len(expected)} 件"

    _打つ(s, "Wa;heiwa")
    assert _preedit(_ctrl(s, "j")) == "和"
    step = _ctrl(s, "j")
    page = _ページ(step)
    assert page is not None and page[0] == expected[:7], (
        f"候補ウィンドウが絞り込んだ候補の1ページ目でない: {page}"
    )
    assert _選んでいる候補(step) == expected[0]
    # M013: Ctrl-J・Ctrl-N は次のページ、Ctrl-P は前のページの先頭へ移り、
    # 絞り込んだ候補の外へ出ない。
    for key, start in (("j", 7), ("n", 14), ("p", 7)):
        step = _ctrl(s, key)
        page = _ページ(step)
        assert page is not None and page[0] == expected[start : start + 7], (
            f"Ctrl-{key} で絞り込んだ候補のページへ移らない: {page}"
        )
        assert _選んでいる候補(step) == expected[start]
        assert _確定列(step) == []
    # Esc で絞り込んだ第1候補に戻る。
    _押す(s, ESCAPE)
    assert _preedit(_観測(s)) == "和", "Esc で絞り込んだ第1候補に戻らない"
    # Ctrl-G も同じ。
    _ctrl(s, "j")
    _ctrl(s, "j")
    assert _preedit(_ctrl(s, "g")) == "和", "Ctrl-G で絞り込んだ第1候補に戻らない"
    # ラベルの s で絞り込んだ2番目の候補を確定する。
    _ctrl(s, "j")
    _押す(s, KEYSYM["s"])
    assert _確定列(_観測(s)) == [expected[1]]


# --- SC2: 0件のとき ------------------------------------------------------------


@pytest.mark.e2e
@pytest.mark.parametrize(
    "text",
    [
        "Kandou;heiwa",  # E8: ヒントの候補はあるが重なる字が無い
        "Kandou;xyz",  # E9: ヒントの読みの見出しが辞書に無い
        "Kandou;",  # E1: ヒントが空
        "Kandou;aid",  # E6: ヒントのローマ字が打ちかけ
    ],
)
def test_SC2_絞り込みが0件のときは英字の候補も含めてKandouと同じ候補(
    fulldict_db, sekka_session_factory, text
):
    s = _session(sekka_session_factory, fulldict_db)
    body = _変換する(s, "Kandou")
    hinted = _変換する(s, text)
    assert hinted.typed == text, f"打っている途中のプリエディットが打ったとおりでない: {hinted}"
    assert hinted.staged == body.staged, f"{text} の第1候補が Kandou と違う: {hinted.staged}"
    assert hinted.candidates == body.candidates, (
        f"{text} の候補が Kandou + Ctrl-J と違う: {hinted.candidates} / {body.candidates}"
    )
    assert "Kandou" in hinted.candidates, f"英字の候補が Kandou でない: {hinted.candidates}"
    assert hinted.commit == body.commit


# --- SC3: 働かない入力は HintKey が空のときと同じ ------------------------------------


_SC3_入力 = ["kandou;aida", "OkonaU;aida", "kanJi;aida", "12;34", "K;aida"]


@pytest.mark.e2e
def test_SC3_絞り込みが働かない入力はHintKeyを空にしたときと同じ(
    fulldict_db, sekka_session_factory
):
    """E2: 先頭が小文字・送り仮名あり・数字で始まる・本体の読みにかなが無い入力。"""
    s = _session(sekka_session_factory, fulldict_db)
    with_hint = {text: _変換する(s, text) for text in _SC3_入力}
    _設定(s, HintKey="")
    without_hint = {text: _変換する(s, text) for text in _SC3_入力}
    for text in _SC3_入力:
        assert with_hint[text] == without_hint[text], (
            f"{text} の結果が HintKey を空にしたときと違う: "
            f"{with_hint[text]} / {without_hint[text]}"
        )


# --- SC4: 表示と読み ------------------------------------------------------------


@pytest.mark.e2e
def test_SC4_打っている途中は打ったとおりでガイドは絞り込んだ第1候補(
    fulldict_db, sekka_session_factory
):
    s = _session(sekka_session_factory, fulldict_db)
    assert _preedit(_打つ(s, "Kandou;aida")) == "Kandou;aida"
    assert _preedit(_ctrl(s, "j")) == "間道"
    # Ctrl-J の後に打つと、置いた語が確定し、ガイドは今のローマ字を絞り込んだ第1候補。
    step = _打つ(s, "Kandou;aida")
    assert _確定列(step) == ["間道"]
    assert _preedit(step) == "Kandou;aida"
    assert _aux(step) == "[間道]", f"ガイドが [間道] でない: {_aux(step)!r}"


@pytest.mark.e2e
def test_SC4_絞り込んだ候補を確定してもヒントの読みとつながった読みは学習しない(
    fulldict_db, sekka_session_factory
):
    """N3: 学習は本体の読み「かんどう」だけを使う。"""
    s = _session(sekka_session_factory, fulldict_db)
    aida_before = _第1候補(s, "Aida")
    joined_before = _第1候補(s, "Kandouaida")
    kandou_before = _第1候補(s, "Kandou")
    assert kandou_before != "間道", "前提: Kandou の第1候補は間道でない"

    _打つ(s, "Kandou;aida")
    assert _preedit(_ctrl(s, "j")) == "間道"
    _押す(s, RETURN)
    assert _確定列(_観測(s)) == ["間道"]

    assert _第1候補(s, "Aida") == aida_before, "ヒントの読みの候補の順が変わった"
    assert _第1候補(s, "Kandouaida") == joined_before, "つながった読みの候補の順が変わった"
    assert _第1候補(s, "Kandou") == "間道", "本体の読み「かんどう」で学習していない"


@pytest.mark.e2e
def test_SC4_Ctrl_J直後のCtrl_UとCtrl_Kは本体の読み(fulldict_db, sekka_session_factory):
    s = _session(sekka_session_factory, fulldict_db)
    _打つ(s, "Kandou;aida")
    assert _preedit(_ctrl(s, "j")) == "間道"
    assert _preedit(_ctrl(s, "u")) == "かんどう"
    assert _preedit(_ctrl(s, "k")) == "カンドウ"
    _押す(s, RETURN)
    assert _確定列(_観測(s)) == ["カンドウ"]

    _打つ(s, "Kandou;aida")
    assert _preedit(_ctrl(s, "j")) == "間道"
    assert _preedit(_ctrl(s, "i")) == "カンドウ"


@pytest.mark.e2e
def test_SC4_選び直し中のCtrl_Rの単語登録の読みは本体の読み(fulldict_db, sekka_session_factory):
    s = _session(sekka_session_factory, fulldict_db)
    _打つ(s, "Kandou;aida")
    _ctrl(s, "j")
    _ctrl(s, "j")
    step = _ctrl(s, "r")
    assert _preedit(step) == "かんどう", f"登録の読みが本体の読みでない: {_preedit(step)!r}"
    assert _aux(step) == "登録 ", f"単語登録に入っていない: {_aux(step)!r}"
    _押す(s, ESCAPE)
    _観測(s)


@pytest.mark.e2e
def test_SC4_選び直し中のCtrl_Lは打ったとおりの英字(fulldict_db, sekka_session_factory):
    s = _session(sekka_session_factory, fulldict_db)
    _打つ(s, "Kandou;aida")
    _ctrl(s, "j")
    _ctrl(s, "j")
    assert _preedit(_ctrl(s, "l")) == "Kandou;aida"
    _押す(s, RETURN)
    _押す(s, RETURN)
    assert "Kandou;aida" in _確定列(_観測(s))


@pytest.mark.e2e
def test_E11_選び直し中のBackSpaceはローマ字の最後の1文字を消す(
    fulldict_db, sekka_session_factory
):
    s = _session(sekka_session_factory, fulldict_db)
    _打つ(s, "Kandou;aida")
    _ctrl(s, "j")
    _ctrl(s, "j")
    _押す(s, BACKSPACE)
    step = _観測(s)
    assert _preedit(step) == "Kandou;aid", f"BackSpace で Kandou;aid に戻らない: {_preedit(step)}"
    assert _確定列(step) == []


# --- SC5: 設定 -------------------------------------------------------------------


@pytest.mark.e2e
def test_SC5_設定にHintKeyが出て既定はセミコロンで変えると再起動なしで効く(
    fulldict_db, sekka_session_factory
):
    s = _session(sekka_session_factory, fulldict_db)
    value, desc = get_config(s.conn, SEKKA_ADDON_URI)
    assert config_option_types(desc).get("HintKey") == "Key"
    assert value[1]["HintKey"] == ("s", "semicolon"), f"HintKey の既定が ; でない: {value[1]}"

    _設定(s, HintKey="")
    off_semicolon = _変換する(s, "Kandou;aida")
    off_colon = _変換する(s, "Kandou:aida")
    assert off_semicolon.staged != "間道"

    _設定(s, HintKey="colon")
    assert _変換する(s, "Kandou:aida").staged == "間道", "HintKey を colon にしても効かない"
    assert _変換する(s, "Kandou;aida") == off_semicolon, "colon のときに ; で絞り込んだ"

    _設定(s, HintKey="semicolon")
    assert _変換する(s, "Kandou;aida").staged == "間道", "HintKey を ; に戻しても効かない"
    assert _変換する(s, "Kandou:aida") == off_colon, "; のときに : で絞り込んだ"


@pytest.mark.e2e
@pytest.mark.parametrize(
    "key, ch",
    [("a", "a"), ("1", "1"), ("minus", "-"), ("slash", "/"), ("greater", ">")],
)
def test_E12_選べないキーのときは絞り込まずHintKeyを空にしたときと同じ(
    fulldict_db, sekka_session_factory, key, ch
):
    s = _session(sekka_session_factory, fulldict_db)
    text = f"Kandou{ch}aida"
    _設定(s, HintKey="")
    expected = {t: _変換する(s, t) for t in (text, "Kandou;aida")}
    _設定(s, HintKey=key)
    for t, result in expected.items():
        assert _変換する(s, t) == result, f"HintKey={key} の {t} が空のときと違う"


@pytest.mark.e2e
def test_E13_StickyShiftKeyと同じキーならstickyを優先し絞り込まない(
    fulldict_db, sekka_session_factory
):
    """N8: 既定の HintKey（;）は StickyShiftKey=semicolon の sticky shift を奪わない。"""
    s = _session(sekka_session_factory, fulldict_db)
    kanji = _第1候補(s, "Kanji")
    assert kanji == "漢字"
    _設定(s, StickyShiftKey="semicolon", HintKey="")
    sticky_only = _変換する(s, "Kandou;aida")
    _設定(s, HintKey="semicolon")
    assert _第1候補(s, ";kanji") == "漢字", "sticky shift の ; が効かない"
    both = _変換する(s, "Kandou;aida")
    assert both == sticky_only, f"sticky と同じキーで絞り込んだ: {both} / {sticky_only}"
    assert both.staged != "間道"


@pytest.mark.e2e
def test_E14_打っている途中で変えたらCtrl_Jを押したときの設定を使う(
    fulldict_db, sekka_session_factory
):
    """設定の反映は既存の経路で打っている途中のローマ字を確定する（変換はしない）。
    その後の Ctrl-J は新しい設定で変換する。"""
    s = _session(sekka_session_factory, fulldict_db)
    _設定(s, HintKey="")
    off = _変換する(s, "Kandou;aida")
    _設定(s, HintKey="semicolon")

    # ; のときに打ち、Ctrl-J の前に空にする。
    _打つ(s, "Kandou;aida")
    set_config(s.conn, SEKKA_ADDON_URI, {"HintKey": ("s", "")})
    step = _観測(s)
    assert "間道" not in "".join(_確定列(step)), f"前の設定で変換した: {_確定列(step)}"
    assert _変換する(s, "Kandou;aida") == off

    # 空のときに打ち、Ctrl-J の前に ; にする。
    _打つ(s, "Kandou;aida")
    set_config(s.conn, SEKKA_ADDON_URI, {"HintKey": ("s", "semicolon")})
    _観測(s)
    assert _変換する(s, "Kandou;aida").staged == "間道"
