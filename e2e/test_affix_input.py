"""接頭辞・接尾辞の `>`（M005、SC1〜SC4・E1〜E8・N1・N2）の隔離DBus E2E。

`>` はローマ字のバッファにためて、Ctrl-J のときだけ読みの一部として辞書を引く
（SKK の `>` の流儀）。Ctrl-J を押さなければ、打った文字のまま確定する。あわせて、
`>` を含む読み（接頭辞 `ちょう>`・接尾辞 `>てき` など）にしか無い語が、普通の変換の
あいまい検索（SymSpell・Jaro-Winkler）に混ざらないこと、`>` 付きの読みで学習されない
ことを、フル辞書（SKK-JISYO.L 由来）で確かめる。

観測点は隔離DBus上の Sekka 側の出力（CommitString・ForwardKey・preedit・候補列）と、
fcitx5 を終えた後の `sekka-dict-tool dump` によるユーザー辞書の中身だけである。
実デスクトップの fcitx5 には触れない（`sekka_session_factory` が隔離HOME・隔離DBusで
起動する）。フル辞書が無いときは `fulldict_db` が skip する（`SEKKA_E2E_REQUIRE_FULLDICT=1`
の下では fail になり、黙って抜けない）。

`>` は `dbus_helpers.KEYSYM` に無いので `KEY_GREATER` を定義する（X11 keysym は印字可能
ASCII 域で code point と一致する。`send_text` は `KEYSYM.get(ch, ord(ch))` なので、`>` も
文字列に混ぜて打てる）。
"""

from __future__ import annotations

import pytest

from conftest import _terminate_process
from dbus_helpers import (
    CONTROL,
    KEYSYM,
    candidates_from_client_side_ui,
    drain_all,
    drain_until,
    process_key,
    send_text,
)
from test_learning_persistence import _ダンプする

KEY_GREATER = 0x3E
KEY_SLASH = 0x2F
#: 全角の「＞」（U+FF1E）。fcitx5 は BMP の文字を `0x1000000 | code point` の keysym で送る。
KEY_FULLWIDTH_GREATER = 0x100FF1E

#: 候補ウィンドウの1ページの件数（`fcitx5-sekka/src/sekkacandidatelist.h` の `pageSize_`）。
PAGE_SIZE = 10

#: `>` を含む読み（`>むけ`・`>ぐみ`・`>`・`>>` など）にしか無い語（INTENT C2、D-89 の実測）。
_接辞にしか無い語 = {
    "muke": {"向け"},
    "gumi": {"組み"},
    "me": {"〉", "＞", "》", "≫"},
}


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


def _打つ(session, keysym, state=0):
    """1キーを打って drain_all した結果を返し、キューをクリアする。"""
    handled = process_key(session.conn, session.addr, keysym, state=state)
    step = drain_all(session.conn, session.queue, settle=0.1)
    session.queue.clear()
    return handled, step


def _文字列を打つ(session, text):
    """文字列を1文字ずつ打つ。すべて handled=True であることを確かめ、drain_all した
    結果を返してキューをクリアする。"""
    results = send_text(session.conn, session.addr, text)
    assert all(results), f"{text} の打鍵がすべて処理されませんでした: {results}"
    step = drain_all(session.conn, session.queue, settle=0.1)
    session.queue.clear()
    return step


def _ctrl_j(session):
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is True, "Ctrl-J は消費されるはず"
    return step


def _選び直しに入る(session):
    """確定表示中に Ctrl-J を打って選び直しに入り、(候補ページ, カーソル) を返す。"""
    assert process_key(session.conn, session.addr, KEYSYM["j"], state=CONTROL) is True
    sig = drain_until(session.conn, session.queue, "UpdateClientSideUI")
    session.queue.clear()
    return candidates_from_client_side_ui(sig)


def _一歩動かす(session, key: str):
    """選び直し中に Ctrl-N（次のページ）か Ctrl-P（前のページ）を打ち、(候補ページ,
    ページ内カーソル, 前のページがあるか) を返す（M013: 送りはページ単位）。"""
    assert process_key(session.conn, session.addr, KEYSYM[key], state=CONTROL) is True
    sig = drain_until(session.conn, session.queue, "UpdateClientSideUI")
    session.queue.clear()
    texts, cursor = candidates_from_client_side_ui(sig)
    has_prev = sig.body[7]
    return texts, cursor, has_prev


def _候補をすべて集める(session, romaji: str) -> list:
    """`romaji` を打って Ctrl-J・Ctrl-J で選び直しに入り、Ctrl-N で1ページずつ進めて
    候補列の全件を集める（M013: 候補ウィンドウは1ページ7件で、Ctrl-N は次のページの
    先頭へ移る）。

    最後のページの次は最初のページに戻る。戻ったことは「前のページが無い」ことで判定する。
    集め終わると選択は先頭にあり、選び直しのまま返す（何も確定しない）。
    """
    _文字列を打つ(session, romaji)
    _ctrl_j(session)
    texts, cursor = _選び直しに入る(session)
    assert cursor == 0, f"{romaji}: 選び直しに入った直後のカーソルが0でない: {cursor}"
    collected = list(texts)
    for _ in range(5000):
        texts, cursor, has_prev = _一歩動かす(session, "n")
        assert cursor == 0, f"{romaji}: Ctrl-N の後にページの先頭を選んでいない: {cursor}"
        if not has_prev:
            return collected
        collected.extend(texts)
    pytest.fail(f"{romaji}: 5000ページ進めても先頭に戻らなかった")


def _候補を選んで確定する(session, romaji: str, 語: str) -> None:
    """`romaji` を変換し、選び直しで `語` のあるページまで Ctrl-P で戻り（先頭から最後の
    ページへ回り込む）、`語` のラベルのキー（既定の選ぶキー `asdfjkl`）で確定する
    （M013）。CommitString が「語」であることを確かめる。"""
    _文字列を打つ(session, romaji)
    _ctrl_j(session)
    texts, cursor = _選び直しに入る(session)
    for _ in range(5000):
        if 語 in texts:
            break
        texts, cursor, _has_prev = _一歩動かす(session, "p")
    else:
        pytest.fail(f"{romaji}: 候補 {語} に辿り着けなかった")

    handled, step = _打つ(session, KEYSYM["asdfjkl"[texts.index(語)]])
    assert handled is True
    assert _コミット列(step) == [(語,)], f"{romaji}: 実測 {_コミット列(step)}"


def _ユーザー辞書を開いて起動する(sekka_session_factory, fulldict_db, isolated_home, name):
    user_dict_path = isolated_home / ".local" / "share" / "sekka" / f"user-dict-{name}.db"
    session = sekka_session_factory(dict_path=fulldict_db, user_dict_path=user_dict_path)
    return session, user_dict_path


# --- SC1: 接頭辞 `chou>` Ctrl-J -----------------------------------------------


@pytest.mark.e2e
@pytest.mark.fulldict
@pytest.mark.ダンプ
def test_接頭辞_chouとCtrlJで超が出て次の語で確定しちょうの読みで学習される(
    sekka_session_factory, fulldict_db, sekka_dict_tool, isolated_home
):
    """打鍵列: `c h o u > Ctrl-J Ctrl-J a`、続けて `k`（SC1）。

    `>` はバッファにたまり（preedit `chou>`）、Ctrl-J で読み `ちょう>` の第1候補「超」が
    表示される。選び直しの候補列は `ちょう>` の完全一致（超・長）と D-05 の生成候補だけで、
    あいまい検索の候補は無い。ラベルの `a` で「超」が確定し（M013）、次の語の `k` が
    ローマ字になる。fcitx5 を終えた後の
    ユーザー辞書に（ちょう>, 超）が記録されている。
    """
    session, user_dict_path = _ユーザー辞書を開いて起動する(
        sekka_session_factory, fulldict_db, isolated_home, "affix-prefix"
    )

    step = _文字列を打つ(session, "chou>")
    assert _コミット列(step) == [], f"`>` で確定してはいけない: {_コミット列(step)}"
    assert "ForwardKey" not in step, f"`>` がアプリへ渡ってはいけない: {step.get('ForwardKey')}"
    assert _preedit(step) == "chou>", f"実測 {_preedit(step)}"

    step = _ctrl_j(session)
    assert _preedit(step) == "超", f"`chou>` の第1候補が「超」でない: 実測 {_preedit(step)}"
    assert _コミット列(step) == []

    texts, cursor = _選び直しに入る(session)
    assert cursor == 0
    assert texts == ["超", "長", "ちょう>", "チョウ>", "ｃｈｏｕ＞", "chou>"], (
        f"`ちょう>` の候補が完全一致と生成候補だけでない（あいまい検索が混ざった疑い）: {texts}"
    )
    handled, step = _打つ(session, KEYSYM["a"])
    assert handled is True
    assert _コミット列(step) == [("超",)], f"ラベルの a で「超」が確定しない: {_コミット列(step)}"

    handled, step = _打つ(session, KEYSYM["k"])
    assert handled is True
    assert _コミット列(step) == [], f"実測 {_コミット列(step)}"
    assert _preedit(step) == "k", f"実測 {_preedit(step)}"

    _terminate_process(session.proc, name="fcitx5-affix-prefix", log_path=session.log_path)
    rows = _ダンプする(sekka_dict_tool, user_dict_path)
    print(f"[接頭辞ダンプ] {rows}")
    assert [(r, w) for r, w, _n in rows] == [("ちょう>", "超")], (
        f"学習が（ちょう>, 超）の1行だけでない。ダンプ全行:\n{rows}"
    )


@pytest.mark.e2e
@pytest.mark.fulldict
def test_接頭辞のCtrlJのくり返しはちょうの候補ウィンドウのページを送る(
    sekka_session_factory, fulldict_db
):
    """打鍵列: `c h o u > Ctrl-J Ctrl-J Ctrl-J s`（E6）。

    1回目で「超」、2回目で選び直しに入り（カーソルは先頭の「超」）、3回目は次のページの
    先頭を選ぶ（M013）。`ちょう>` の候補は1ページに収まるので「超」のまま。普通の変換と
    同じ仕組みで、`ちょう>` の候補の中で働き、ラベルの `s` で2番目の「長」が確定する。
    """
    session = sekka_session_factory(dict_path=fulldict_db)
    _文字列を打つ(session, "chou>")
    assert _preedit(_ctrl_j(session)) == "超"
    texts, cursor = _選び直しに入る(session)
    assert texts[cursor] == "超", f"実測 {texts}, cursor={cursor}"
    assert len(texts) <= 7, f"1ページに収まる前提が崩れた: {texts}"
    step = _ctrl_j(session)
    assert _preedit(step) == "超", f"3回目の Ctrl-J で同じページの先頭にならない: 実測 {_preedit(step)}"
    assert _コミット列(step) == []
    handled, step = _打つ(session, KEYSYM["s"])
    assert handled is True
    assert _コミット列(step) == [("長",)], f"ラベルの s で「長」が確定しない: {_コミット列(step)}"


@pytest.mark.e2e
@pytest.mark.fulldict
def test_nの直後のマークはんになりかんの読みで引く(sekka_session_factory, fulldict_db):
    """打鍵列: `k a n > Ctrl-J Ctrl-J`（E2）。

    `n` は記号の前と同じく「ん」になり、読み `かん>` の候補（第1候補「間」）が出る。
    候補列に生成候補の「かん>」「カン>」があることで、読みが `かん>` だと確かめる。
    """
    session = sekka_session_factory(dict_path=fulldict_db)
    _文字列を打つ(session, "kan>")
    assert _preedit(_ctrl_j(session)) == "間"
    texts, _cursor = _選び直しに入る(session)
    assert texts[0] == "間", f"実測 {texts}"
    assert "かん>" in texts and "カン>" in texts, f"読みが `かん>` でない: {texts}"


@pytest.mark.e2e
@pytest.mark.fulldict
def test_マークだけのCtrlJはマークの読みを引く(sekka_session_factory, fulldict_db):
    """打鍵列: `> Ctrl-J`（E1）。

    バッファが `>` だけのときの Ctrl-J は、読み `>` を辞書で引く（第1候補「〉」）。
    """
    session = sekka_session_factory(dict_path=fulldict_db)
    handled, step = _打つ(session, KEY_GREATER)
    assert handled is True
    assert _preedit(step) == ">"
    assert _preedit(_ctrl_j(session)) == "〉"
    texts, _cursor = _選び直しに入る(session)
    assert texts[:2] == ["〉", "＞"], f"実測 {texts}"


@pytest.mark.e2e
@pytest.mark.fulldict
def test_接頭辞を変換した直後のBackSpaceはchouに戻る(sekka_session_factory, fulldict_db):
    """打鍵列: `c h o u > Ctrl-J BackSpace`、続けて `> Ctrl-J`（E8、C2）。

    D-160 のとおり元のローマ字 `chou>` に戻して最後の1文字を消し、preedit は `chou`
    になる。何も確定しない。続けて `>` Ctrl-J を打てば、また「超」になる。
    """
    session = sekka_session_factory(dict_path=fulldict_db)
    _文字列を打つ(session, "chou>")
    assert _preedit(_ctrl_j(session)) == "超"

    handled, step = _打つ(session, KEYSYM["BackSpace"])
    assert handled is True
    assert _preedit(step) == "chou", f"BackSpace の後が `chou` でない（D-160）: 実測 {_preedit(step)}"
    assert _コミット列(step) == []
    assert "ForwardKey" not in step

    handled, step = _打つ(session, KEY_GREATER)
    assert handled is True
    assert _preedit(step) == "chou>"
    assert _preedit(_ctrl_j(session)) == "超"


@pytest.mark.e2e
@pytest.mark.fulldict
def test_真ん中にマークがある読みは全体を1つの読みとして引き生成候補を出す(
    sekka_session_factory, fulldict_db
):
    """打鍵列: `c h o u > k o u s o k u Ctrl-J Ctrl-J`（SC1）。

    バッファ全体を1つの読み `ちょう>こうそく` として引く。辞書に無いので、知らない語と
    同じく D-05 の生成候補（ひらがな・カタカナ・全角・ローマ字のまま）だけが出る。
    あいまい検索の候補は1つも無い（`>` を含む読みにはかけない）。
    """
    session = sekka_session_factory(dict_path=fulldict_db)
    _文字列を打つ(session, "chou>kousoku")
    assert _preedit(_ctrl_j(session)) == "ちょう>こうそく"
    texts, _cursor = _選び直しに入る(session)
    assert texts == ["ちょう>こうそく", "チョウ>コウソク", "ｃｈｏｕ＞ｋｏｕｓｏｋｕ", "chou>kousoku"], (
        f"生成候補だけでない（つなげた変換やあいまい検索が混ざった疑い）: {texts}"
    )


# --- SC2: 接尾辞 `Nihon` Ctrl-J `>teki` Ctrl-J ----------------------------------


@pytest.mark.e2e
@pytest.mark.fulldict
@pytest.mark.ダンプ
def test_接尾辞_日本の直後のマークで日本が確定し学習されtekiで的が出る(
    sekka_session_factory, fulldict_db, sekka_dict_tool, isolated_home
):
    """打鍵列: `N i h o n Ctrl-J > t e k i Ctrl-J Space`（SC2・E4）。

    「日本」の表示中に `>` を打つと、D-12 のとおり「日本」が確定して学習され、`>` が
    バッファにたまる。`teki` Ctrl-J で読み `>てき` の第1候補「的」が表示され、空白で
    「的 」が確定する。ユーザー辞書には（にほん, 日本）と（>てき, 的）が記録される。
    """
    session, user_dict_path = _ユーザー辞書を開いて起動する(
        sekka_session_factory, fulldict_db, isolated_home, "affix-suffix"
    )

    _文字列を打つ(session, "Nihon")
    assert _preedit(_ctrl_j(session)) == "日本"

    handled, step = _打つ(session, KEY_GREATER)
    assert handled is True
    assert _コミット列(step) == [("日本",)], f"`>` で「日本」が確定しない（E4）: {_コミット列(step)}"
    assert "ForwardKey" not in step
    assert _preedit(step) == ">", f"実測 {_preedit(step)}"

    step = _文字列を打つ(session, "teki")
    assert _preedit(step) == ">teki", f"実測 {_preedit(step)}"
    step = _ctrl_j(session)
    assert _preedit(step) == "的", f"`>teki` の第1候補が「的」でない: 実測 {_preedit(step)}"
    assert _コミット列(step) == []

    handled, step = _打つ(session, KEYSYM["space"])
    assert handled is True
    assert _コミット列(step) == [("的 ",)], f"実測 {_コミット列(step)}"

    _terminate_process(session.proc, name="fcitx5-affix-suffix", log_path=session.log_path)
    rows = _ダンプする(sekka_dict_tool, user_dict_path)
    print(f"[接尾辞ダンプ] {rows}")
    assert sorted((r, w) for r, w, _n in rows) == sorted([("にほん", "日本"), (">てき", "的")]), (
        f"学習が（にほん, 日本）と（>てき, 的）の2行でない。ダンプ全行:\n{rows}"
    )


@pytest.mark.e2e
@pytest.mark.fulldict
def test_何も無いところのマークはアプリに渡さずためて空白でそのまま確定する(
    sekka_session_factory, fulldict_db
):
    """打鍵列: `> Space`（E3・SC3）。

    `>` は消費されてアプリへ渡らず（ForwardKey も CommitString も無い）、preedit に
    たまる。続く空白で `> ` が確定する（見える結果は今と同じ）。
    """
    session = sekka_session_factory(dict_path=fulldict_db)
    handled, step = _打つ(session, KEY_GREATER)
    assert handled is True, "`>` は消費されるはず（E3）"
    assert _コミット列(step) == []
    assert "ForwardKey" not in step, f"`>` がアプリへ渡った: {step.get('ForwardKey')}"
    assert _preedit(step) == ">"

    handled, step = _打つ(session, KEYSYM["space"])
    assert handled is True
    assert _コミット列(step) == [("> ",)], f"実測 {_コミット列(step)}"
    assert "ForwardKey" not in step


# --- SC3: Ctrl-J を押さないとき（N1・N2・E5） -------------------------------------


@pytest.mark.e2e
@pytest.mark.fulldict
def test_CtrlJを押さなければマークを含む入力は打った文字のまま確定する(
    sekka_session_factory, fulldict_db
):
    """打鍵列: `a > b Space`、続けて `c h o u > Space`（SC3・N1）。

    Ctrl-J を押さなければ、`>` を含む入力は打った文字のまま `a>b ` と `chou> ` が確定する。
    """
    session = sekka_session_factory(dict_path=fulldict_db)
    step = _文字列を打つ(session, "a>b")
    assert _コミット列(step) == []
    assert _preedit(step) == "a>b"
    handled, step = _打つ(session, KEYSYM["space"])
    assert handled is True
    assert _コミット列(step) == [("a>b ",)], f"実測 {_コミット列(step)}"

    _文字列を打つ(session, "chou>")
    handled, step = _打つ(session, KEYSYM["space"])
    assert handled is True
    assert _コミット列(step) == [("chou> ",)], f"実測 {_コミット列(step)}"


@pytest.mark.e2e
@pytest.mark.fulldict
def test_区切りのスラッシュとほかの記号の扱いは変わらない(sekka_session_factory, fulldict_db):
    """打鍵列: `L i n u x / N i h o n g o Ctrl-J Space`、続けて `a <`（N2）。

    区切りの `/`（D-220）は前の「Linux」を確定して `/` を保留し、Ctrl-J でその `/` を外して
    「日本語」に変換する。ほかの記号（D-158）は今と同じく確定の後ろに付けて出す。
    """
    session = sekka_session_factory(dict_path=fulldict_db)
    _文字列を打つ(session, "Linux")
    handled, step = _打つ(session, KEY_SLASH)
    assert handled is True
    assert _コミット列(step) == [("Linux",)]
    assert _preedit(step) == "/"
    _文字列を打つ(session, "Nihongo")
    assert _preedit(_ctrl_j(session)) == "日本語"
    handled, step = _打つ(session, KEYSYM["space"])
    assert _コミット列(step) == [("日本語 ",)], f"実測 {_コミット列(step)}"

    # `>` の隣の `<` は印ではなく、ローマ字の後ろでは確定の後ろに付けて出す（D-158）。
    _文字列を打つ(session, "a")
    handled, step = _打つ(session, ord("<"))
    assert handled is True
    assert _コミット列(step) == [("a<",)], f"D-158 の記号の扱いが変わった: 実測 {_コミット列(step)}"
    assert _preedit(step) in (None, "")


@pytest.mark.e2e
@pytest.mark.fulldict
def test_全角のマークは印として扱わない(sekka_session_factory, fulldict_db):
    """打鍵列: `a ＞`（E5）。

    全角の「＞」はバッファにためず、今と同じく `a` を確定してキーをアプリへ渡す。
    """
    session = sekka_session_factory(dict_path=fulldict_db)
    _文字列を打つ(session, "a")
    handled, step = _打つ(session, KEY_FULLWIDTH_GREATER)
    assert handled is True
    assert _コミット列(step) == [("a",)], f"実測 {_コミット列(step)}"
    assert "ForwardKey" in step, "全角の「＞」はアプリへ渡るはず（E5）"
    preedit = _preedit(step)
    assert preedit is None or preedit == "", f"全角の「＞」がためられた: 実測 {preedit}"


# --- SC4・E7（held-out、C2）: 普通の変換に混ざらない -----------------------------


@pytest.mark.e2e
@pytest.mark.fulldict
@pytest.mark.slow
@pytest.mark.ダンプ
def test_E7_接辞の読みにしか無い語は普通の変換に出ず学習の読みにマークが入らない(
    sekka_session_factory, fulldict_db, sekka_dict_tool, isolated_home
):
    """E7 の隠しテスト（SC4、INTENT C2）。

    フル辞書で `muke`・`gumi`・`me` を変換し、選び直しの候補列の全件（SymSpell・
    Jaro-Winkler の候補を含む）に、`>` を含む読みにしか無い語（向け・組み・〉＞》≫）が
    1つも無いことを確かめる。続けて `ano` の「彼の」と `me` の「牝」を選んで確定する。
    この2語は `>` の無い見出し（`かの`・`めす`）にもあり、普通のあいまい検索で出てよいが、
    学習の読みは `かの`・`めす` で、`>` を含まない。fcitx5 を終えた後のユーザー辞書に、
    `>` を含む読みは1つも無い。
    """
    session, user_dict_path = _ユーザー辞書を開いて起動する(
        sekka_session_factory, fulldict_db, isolated_home, "affix-e7"
    )

    for romaji, 出てはいけない語 in _接辞にしか無い語.items():
        texts = _候補をすべて集める(session, romaji)
        print(f"[E7] {romaji}: 候補 {len(texts)} 件")
        assert texts, f"{romaji}: 候補列が空"
        混入 = sorted(出てはいけない語 & set(texts))
        assert 混入 == [], (
            f"{romaji}: `>` を含む読みにしか無い語が普通の変換に出た: {混入}"
        )
        # 選び直しの BackSpace は元のローマ字から最後の1文字を消した形に戻す（D-161）。
        # 残りも BackSpace で消して、何も確定せずに捨てる（学習を足さない）。
        for _ in romaji:
            handled, step = _打つ(session, KEYSYM["BackSpace"])
            assert handled is True
            assert _コミット列(step) == [], f"{romaji}: 捨てたはずが確定した: {_コミット列(step)}"
        preedit = _preedit(step)
        assert preedit is None or preedit == "", f"{romaji}: 捨てた後の preedit が空でない: {preedit}"

    _候補を選んで確定する(session, "ano", "彼の")
    _候補を選んで確定する(session, "me", "牝")

    _terminate_process(session.proc, name="fcitx5-affix-e7", log_path=session.log_path)
    rows = _ダンプする(sekka_dict_tool, user_dict_path)
    print(f"[E7ダンプ] {rows}")
    readings_with_marker = [row for row in rows if ">" in row[0]]
    assert readings_with_marker == [], (
        f"普通の変換の後のユーザー辞書に `>` を含む読みがある: {readings_with_marker}。"
        f"ダンプ全行:\n{rows}"
    )
    assert sorted((r, w) for r, w, _n in rows) == sorted([("かの", "彼の"), ("めす", "牝")]), (
        f"学習が（かの, 彼の）と（めす, 牝）の2行でない。ダンプ全行:\n{rows}"
    )
