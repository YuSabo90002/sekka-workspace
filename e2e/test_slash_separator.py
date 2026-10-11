"""スラッシュ区切り（Phase 15、SLASH-01〜05、TEST-07）の隔離DBus E2E（トレーサー）。

D-228: このファイルは Phase 15 が新しく作る E2E で、`e2e/conftest.py` と
`e2e/dbus_helpers.py` は import だけして変えない。観測点は隔離DBus上の Sekka 側の
出力（何を CommitString したか、ForwardKey を出したか、preedit がどう変わったか）
だけである。実機の fcitx5 には触れない（`sekka_session_factory` が隔離HOME・
隔離DBusで起動する）。

`/` は `dbus_helpers.KEYSYM` に無いので、ここで `KEY_SLASH` を定義する
（`send_text` は `KEYSYM.get(ch, ord(ch))` なので `/` も文字列に混ぜて打てる）。

日本語に変換する行は `Nihongo`／`Eigo`（先頭大文字）で打つ。全小文字の入力は
ひらがなが第1候補になる v1.0 からの仕様で、このフェーズでは変えない
（要件の文面の `nihongo` は、打鍵数が同じ `Nihongo` として読む）。
"""

import pytest

from conftest import convert_skk_dictionary
from dbus_helpers import (
    CONTROL,
    KEYSYM,
    drain_all,
    process_key,
    send_text,
)

# dbus_helpers.KEYSYM に無いキーシンボル。X11 keysym は印字可能ASCII域で
# code point と一致する（dbus_helpers.py の KEYSYM 定義と同じ前提）。
KEY_SLASH = 0x2F

# Phase 15 のスラッシュ区切り E2E 専用。既存の E2E 用辞書は使わず、中身も変えない。
_DICT_SKK = """;; Phase 15 のスラッシュ区切り E2E 専用。
にほんご /日本語/
えいご /英語/
"""


@pytest.fixture(scope="module")
def slash_dict_db(sekka_dict_tool, tmp_path_factory):
    """`_DICT_SKK` を変換した辞書DBのパスを返す。"""
    out_dir = tmp_path_factory.mktemp("slash-dict")
    src = out_dir / "slash-dict.skk"
    src.write_text(_DICT_SKK, encoding="utf-8")
    return convert_skk_dictionary(sekka_dict_tool, src, out_dir / "slash-dict.db")


def _コミット列(step) -> list:
    """drain_all の結果から CommitString のボディ列だけを取り出す。"""
    return [sig.body for sig in step.get("CommitString", [])]


def _テキスト(segments) -> str:
    """`a(si)` のテキスト部分を連結する。"""
    return "".join(text for text, _flag in segments)


def _preedit(step):
    """UpdateFormattedPreedit があれば最後の body[0]（`a(si)` のセグメント列）、
    無ければ None を返す。"""
    signals = step.get("UpdateFormattedPreedit")
    if not signals:
        return None
    return signals[-1].body[0]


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


# --- トレーサー: `Linux / Nihongo Ctrl-J` → 「Linux日本語」（SLASH-01） --------


@pytest.mark.e2e
def test_Linuxの後のスラッシュで左を確定し後ろのNihongoだけを日本語に変換する(
    sekka_session_factory, slash_dict_db
):
    """打鍵列: `L i n u x / N i h o n g o Ctrl-J`（14打、D-220/D-221/D-224 の1行目）。

    `/` の時点で左の「Linux」は変換されずに1回で確定し、preedit は `/` になる。
    後ろの `Nihongo` は preedit に `/Nihongo` と積まれ、Ctrl-J で先頭の `/` を
    1つ外した残りだけが「日本語」に変換される。続く空白で「日本語 」が確定する。
    """
    session = sekka_session_factory(dict_path=slash_dict_db)
    handled_count = 0

    step = _文字列を打つ(session, "Linux")
    handled_count += 5
    assert _コミット列(step) == []

    handled, step = _打つ(session, KEY_SLASH)
    assert handled is True
    handled_count += 1
    assert _コミット列(step) == [("Linux",)], (
        f"`/` の時点で「Linux」が1回で確定していない（D-220）: 実測 {_コミット列(step)}"
    )
    assert "ForwardKey" not in step, (
        f"`/` が転送されてはいけない（D-220）: {step.get('ForwardKey')}"
    )
    assert _preedit(step) == [("/", 0)], f"保留の `/` が preedit に出ていない: 実測 {_preedit(step)}"

    step = _文字列を打つ(session, "Nihongo")
    handled_count += 7
    assert _コミット列(step) == []
    assert _preedit(step) == [("/Nihongo", 0)], f"実測 {_preedit(step)}"

    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is True
    handled_count += 1
    assert _コミット列(step) == [], f"Ctrl-J で確定してはいけない: {_コミット列(step)}"
    assert _preedit(step) == [("日本語", 0)], (
        f"先頭の `/` を外した残りだけが変換されていない（D-221）: 実測 {_preedit(step)}"
    )
    assert handled_count == 14, f"消費した打鍵数が14でない（D-224）: {handled_count}"

    handled, step = _打つ(session, KEYSYM["space"])
    assert handled is True
    assert _コミット列(step) == [("日本語 ",)], f"実測 {_コミット列(step)}"
    assert "ForwardKey" not in step


def _preedit_は空(step) -> bool:
    """preedit が空であること（UpdateFormattedPreedit が無いか、空文字）。
    何も変わらないキーの後は信号が無いことがある（Pitfall 9）。"""
    segments = _preedit(step)
    return segments is None or _テキスト(segments) == ""


# --- Task 1: D-224 の2〜9行・D-221a・SLASH-02・SLASH-04・再選択中の `/` --------


@pytest.mark.e2e
def test_後ろが空の保留へのCtrlJは消費して何も変えない(
    sekka_session_factory, slash_dict_db
):
    """打鍵列: `L i n u x / Ctrl-J N i h o n g o Ctrl-J`（D-221a）。

    `/` の後ろが空のまま Ctrl-J を打つと、変換するものが無いので消費して何も
    しない（アプリへ Ctrl-J が届かない）。CommitString も ForwardKey も無く、
    preedit は変わらない。続く `Nihongo` Ctrl-J で preedit は「日本語」になる。
    """
    session = sekka_session_factory(dict_path=slash_dict_db)

    _文字列を打つ(session, "Linux")
    handled, step = _打つ(session, KEY_SLASH)
    assert handled is True
    assert _コミット列(step) == [("Linux",)]

    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is True, "Ctrl-J は消費されてアプリへ届かない（D-221a）"
    assert _コミット列(step) == [], f"実測 {_コミット列(step)}"
    assert "ForwardKey" not in step, f"実測 {step.get('ForwardKey')}"
    preedit = _preedit(step)
    assert preedit is None or preedit == [("/", 0)], f"preedit が変わった: 実測 {preedit}"

    step = _文字列を打つ(session, "Nihongo")
    assert _preedit(step) == [("/Nihongo", 0)], f"実測 {_preedit(step)}"
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is True
    assert _preedit(step) == [("日本語", 0)], f"実測 {_preedit(step)}"
    assert _コミット列(step) == []


@pytest.mark.e2e
def test_二つ目のスラッシュは保留を文字として確定し新しく保留する(
    sekka_session_factory, slash_dict_db
):
    """打鍵列: `Z / / N i h o n g o Ctrl-J`（11打、SLASH-03 / D-224 の2行目）。

    1つ目の `/` で「Z」を確定して `/` を保留し、2つ目の `/` で保留していた `/`
    を文字として確定して新しい `/` を保留する。CommitString の列は「Z」「/」、
    Ctrl-J の後の preedit は「日本語」。
    """
    session = sekka_session_factory(dict_path=slash_dict_db)
    handled_count = 0

    step = _文字列を打つ(session, "Z//Nihongo")
    handled_count += 10
    assert _コミット列(step) == [("Z",), ("/",)], f"実測 {_コミット列(step)}"
    assert "ForwardKey" not in step

    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is True
    handled_count += 1
    assert _コミット列(step) == [], f"実測 {_コミット列(step)}"
    assert _preedit(step) == [("日本語", 0)], f"実測 {_preedit(step)}"
    assert handled_count == 11, f"消費した打鍵数が11でない（D-224）: {handled_count}"


@pytest.mark.e2e
def test_httpsの後のスラッシュ二つは20打で文字として出る(
    sekka_session_factory, slash_dict_db
):
    """打鍵列: `h t t p s : / / e x a m p l e . c o m Space`（20打、
    SLASH-03 / D-224 の4行目）。

    `/` は2回とも保留になり、後ろの文字・空白で文字として確定する。
    CommitString の列は「https:」「/」「/example.com 」で、ForwardKey は無い。
    """
    session = sekka_session_factory(dict_path=slash_dict_db)

    step = _文字列を打つ(session, "https://example.com")
    handled_count = 19
    handled, step_last = _打つ(session, KEYSYM["space"])
    assert handled is True
    handled_count += 1
    assert handled_count == 20, f"消費した打鍵数が20でない（D-224）: {handled_count}"
    commits = _コミット列(step) + _コミット列(step_last)
    assert commits == [("https:",), ("/",), ("/example.com ",)], f"実測 {commits}"
    assert "ForwardKey" not in step
    assert "ForwardKey" not in step_last


@pytest.mark.e2e
def test_変換直後のスラッシュは確定に連結され保留にならない(
    sekka_session_factory, slash_dict_db
):
    """打鍵列: `N i h o n g o Ctrl-J / E i g o Ctrl-J`（14打、
    SLASH-04 / D-224 の3行目）。

    変換直後（候補を表示した状態）の `/` は「日本語/」の1回の CommitString に
    なり、保留にならない（D-158 の連結）。続く `Eigo` Ctrl-J で preedit は「英語」。
    """
    session = sekka_session_factory(dict_path=slash_dict_db)
    handled_count = 0

    _文字列を打つ(session, "Nihongo")
    handled_count += 7
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is True
    handled_count += 1

    handled, step = _打つ(session, KEY_SLASH)
    assert handled is True
    handled_count += 1
    assert _コミット列(step) == [("日本語/",)], f"実測 {_コミット列(step)}"
    assert "ForwardKey" not in step
    assert _preedit_は空(step), f"保留になっている: 実測 {_preedit(step)}"

    _文字列を打つ(session, "Eigo")
    handled_count += 4
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is True
    handled_count += 1
    assert _preedit(step) == [("英語", 0)], f"実測 {_preedit(step)}"
    assert handled_count == 14, f"消費した打鍵数が14でない（D-224）: {handled_count}"


@pytest.mark.e2e
def test_行頭のスラッシュ二つはどちらもアプリへ素通しする(
    sekka_session_factory, slash_dict_db
):
    """打鍵列: `/ /`（何も打たずに行頭で。SLASH-04 / D-224 の5行目）。

    ローマ字バッファが空のときの `/` は従来どおり消費されず（handled=False）、
    アプリが自分で受け取る。CommitString も ForwardKey も出ない。
    """
    session = sekka_session_factory(dict_path=slash_dict_db)

    for n in (1, 2):
        handled, step = _打つ(session, KEY_SLASH)
        assert handled is False, f"{n}回目の `/` が消費された（D-224 の5行目）"
        assert _コミット列(step) == [], f"実測 {_コミット列(step)}"
        assert "ForwardKey" not in step, f"実測 {step.get('ForwardKey')}"


@pytest.mark.e2e
def test_CtrlJは直前のスラッシュ一つだけを捨てる(
    sekka_session_factory, slash_dict_db
):
    """打鍵列: `a / b / c Ctrl-J`（6打、D-221 / D-224 の6行目、研究 Pitfall 5）。

    `a` `/b` が確定し、変換されるのは直前の `/` を1つ外した `c` だけ。その
    preedit（P1）は `/` も `b` も含まない。BackSpace で preedit は `/`（`/c` から
    1字消えただけで、確定も学習もしない）、`c` Ctrl-J で P1 に戻る。
    """
    session = sekka_session_factory(dict_path=slash_dict_db)
    handled_count = 0

    step = _文字列を打つ(session, "a/b/c")
    handled_count += 5
    assert _コミット列(step) == [("a",), ("/b",)], f"実測 {_コミット列(step)}"

    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is True
    handled_count += 1
    assert handled_count == 6, f"消費した打鍵数が6でない（D-224）: {handled_count}"
    assert _コミット列(step) == [], f"実測 {_コミット列(step)}"
    p1 = _preedit(step)
    assert p1, f"preedit が空: 実測 {p1}"
    p1_text = _テキスト(p1)
    assert "/" not in p1_text and "b" not in p1_text, (
        f"`c` だけが変換されていない（P1 = {p1_text!r}）"
    )

    handled, step = _打つ(session, KEYSYM["BackSpace"])
    assert handled is True
    assert _コミット列(step) == [], f"実測 {_コミット列(step)}"
    assert _preedit(step) == [("/", 0)], f"実測 {_preedit(step)}"

    handled, step = _打つ(session, KEYSYM["c"])
    assert handled is True
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is True
    assert _preedit(step) == p1, (
        f"BackSpace の後の `c` Ctrl-J が P1 {p1_text!r} と違う: 実測 {_preedit(step)}"
    )


@pytest.mark.e2e
def test_空白とEnterとEscで保留したスラッシュが文字として出る(
    sekka_session_factory, slash_dict_db
):
    """打鍵列（同じセッションで順に）: `a n d / o r Space`（7打）、
    `u s r / b i n Enter`（8打）、`L i n u x / n i h Esc`（SLASH-02 /
    D-224 の7・8行目）。

    保留した `/` は後ろのローマ字と一緒に文字として確定し、Enter・Esc は
    ForwardKey も出す。空白は ForwardKey を出さない。
    """
    session = sekka_session_factory(dict_path=slash_dict_db)

    step = _文字列を打つ(session, "and/or")
    handled, step_last = _打つ(session, KEYSYM["space"])
    assert handled is True
    commits = _コミット列(step) + _コミット列(step_last)
    assert commits == [("and",), ("/or ",)], f"実測 {commits}"
    assert "ForwardKey" not in step and "ForwardKey" not in step_last

    step = _文字列を打つ(session, "usr/bin")
    handled, step_last = _打つ(session, KEYSYM["Return"])
    assert handled is True
    commits = _コミット列(step) + _コミット列(step_last)
    assert commits == [("usr",), ("/bin",)], f"実測 {commits}"
    assert "ForwardKey" in step_last, "Enter は ForwardKey も出す"

    step = _文字列を打つ(session, "Linux/nih")
    handled, step_last = _打つ(session, KEYSYM["Escape"])
    assert handled is True
    commits = _コミット列(step) + _コミット列(step_last)
    assert commits == [("Linux",), ("/nih",)], f"実測 {commits}"
    assert "ForwardKey" in step_last, "Esc は ForwardKey も出す"


@pytest.mark.e2e
def test_andorZcの11打で最後のスラッシュが保留に残る(
    sekka_session_factory, slash_dict_db
):
    """打鍵列: `a n d / o r / Z / c /`（11打、SLASH-02 / D-224 の9行目）。

    `/` ごとに左を確定し、最後の `/` だけが保留に残る。CommitString の列は
    「and」「/or」「/Z」「/c」、最後の preedit は `/`、ForwardKey は無い。
    """
    session = sekka_session_factory(dict_path=slash_dict_db)

    results = send_text(session.conn, session.addr, "and/or/Z/c/")
    assert len(results) == 11 and all(results), f"打鍵数が11でない（D-224）: {results}"
    step = drain_all(session.conn, session.queue, settle=0.1)
    session.queue.clear()
    assert _コミット列(step) == [("and",), ("/or",), ("/Z",), ("/c",)], f"実測 {_コミット列(step)}"
    assert _preedit(step) == [("/", 0)], f"実測 {_preedit(step)}"
    assert "ForwardKey" not in step


@pytest.mark.e2e
def test_選び直し中のスラッシュは候補を確定して文字として出る(
    sekka_session_factory, slash_dict_db
):
    """打鍵列: `L i n u x / N i h o n g o Ctrl-J Ctrl-J / E i g o Ctrl-J`
    （D-220 の再選択中、SLASH-04）。

    Ctrl-J を2回打つと候補を選び直す状態になる。この状態の `/` は消費され、
    選んだ候補を「日本語/」の1回の CommitString で確定する。ForwardKey は無く、
    保留にもならない。続く `Eigo` Ctrl-J で preedit は「英語」。
    """
    session = sekka_session_factory(dict_path=slash_dict_db)

    _文字列を打つ(session, "Linux/Nihongo")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is True
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is True

    handled, step = _打つ(session, KEY_SLASH)
    assert handled is True, "選び直し中の `/` が消費されなかった"
    assert _コミット列(step) == [("日本語/",)], f"実測 {_コミット列(step)}"
    assert "ForwardKey" not in step, f"実測 {step.get('ForwardKey')}"
    assert _preedit_は空(step), f"保留になっている: 実測 {_preedit(step)}"

    _文字列を打つ(session, "Eigo")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is True
    assert _preedit(step) == [("英語", 0)], f"実測 {_preedit(step)}"
