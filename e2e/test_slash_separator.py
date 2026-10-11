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
from jeepney import new_method_call

from conftest import convert_skk_dictionary
from dbus_helpers import (
    CAPS_FOR_E2E,
    CONTROL,
    KEYSYM,
    drain_all,
    process_key,
    send_text,
)

# dbus_helpers.KEYSYM に無いキーシンボル。X11 keysym は印字可能ASCII域で
# code point と一致する（dbus_helpers.py の KEYSYM 定義と同じ前提）。
KEY_SLASH = 0x2F

#: `CapabilityFlag::ClientUnfocusCommit`（capabilityflags.h、bit 5）。実 Wayland
#: 環境ではこのビットが常に立ち、fcitx5 本体の「フォーカスアウト時に client
#: preedit をサーバー側で CommitString する」既定動作（`SekkaState::reset` より前
#: に走る）が無効になる。立てずに FocusOut を送ると、Sekka 自身の判断（保留の
#: `/`・後ろのローマ字・変換結果を確定しない、D-14 / D-225）が fcitx5 本体の
#: 確定に隠れて検査できない。FocusOut を送るテストだけでこのビットを追加で立てる
#: （`e2e/test_word_registration.py` と同じ。`dbus_helpers.CAPS_FOR_E2E` は変えない）。
_CAP_CLIENT_UNFOCUS_COMMIT = 1 << 5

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


def _panel_preedit(step):
    """UpdateClientSideUI があれば最後の署名の preedit（body[0]）のテキストを連結して
    返し、無ければ None を返す（単語登録中の「登録する語」の欄）。"""
    signals = step.get("UpdateClientSideUI")
    if not signals:
        return None
    return _テキスト(signals[-1].body[0])


def _メソッドを呼ぶ(session, method_name):
    """`InputContext1` の引数無しメソッド（`FocusOut` / `FocusIn` / `Reset`）を呼び、
    drain_all した結果を返してキューをクリアする（`e2e/test_word_registration.py`
    と同じ形。D-225）。"""
    session.conn.send_and_get_reply(new_method_call(session.addr, method_name, "", ()))
    step = drain_all(session.conn, session.queue, settle=0.1)
    session.queue.clear()
    return step


def _打つ(session, keysym, state=0):
    """1キーを打って drain_all した結果を返し、キューをクリアする。"""
    handled = process_key(session.conn, session.addr, keysym, state=state)
    step = drain_all(session.conn, session.queue, settle=0.1)
    session.queue.clear()
    return handled, step


def _文字列を打って数える(session, text):
    """文字列を1文字ずつ打つ。すべて handled=True であることを確認し、
    drain_all した結果と、実際に消費された（handled=True だった）打鍵数を返す。
    キューはクリアする。打鍵数は send_text が返した結果を数えた実測値で、
    文字列の長さからの推定ではない（D-224 の打鍵数の検証に使う）。"""
    results = send_text(session.conn, session.addr, text)
    assert all(results), f"{text} の打鍵がすべて処理されませんでした: {results}"
    step = drain_all(session.conn, session.queue, settle=0.1)
    session.queue.clear()
    return step, sum(1 for r in results if r)


def _文字列を打つ(session, text):
    """文字列を1文字ずつ打つ。すべて handled=True であることを確認し、
    drain_all した結果を返してキューをクリアする。"""
    step, _consumed = _文字列を打って数える(session, text)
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

    step, consumed = _文字列を打って数える(session, "Linux")
    handled_count += consumed
    assert _コミット列(step) == []

    handled, step = _打つ(session, KEY_SLASH)
    assert handled is True
    handled_count += int(handled)
    assert _コミット列(step) == [("Linux",)], (
        f"`/` の時点で「Linux」が1回で確定していない（D-220）: 実測 {_コミット列(step)}"
    )
    assert "ForwardKey" not in step, (
        f"`/` が転送されてはいけない（D-220）: {step.get('ForwardKey')}"
    )
    assert _preedit(step) == [("/", 0)], f"保留の `/` が preedit に出ていない: 実測 {_preedit(step)}"

    step, consumed = _文字列を打って数える(session, "Nihongo")
    handled_count += consumed
    assert _コミット列(step) == []
    assert _preedit(step) == [("/Nihongo", 0)], f"実測 {_preedit(step)}"

    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is True
    handled_count += int(handled)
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

    step, consumed = _文字列を打って数える(session, "Z//Nihongo")
    handled_count += consumed
    assert _コミット列(step) == [("Z",), ("/",)], f"実測 {_コミット列(step)}"
    assert "ForwardKey" not in step

    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is True
    handled_count += int(handled)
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

    step, handled_count = _文字列を打って数える(session, "https://example.com")
    handled, step_last = _打つ(session, KEYSYM["space"])
    assert handled is True
    handled_count += int(handled)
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

    step, consumed = _文字列を打って数える(session, "Nihongo")
    handled_count += consumed
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is True
    handled_count += int(handled)

    handled, step = _打つ(session, KEY_SLASH)
    assert handled is True
    handled_count += int(handled)
    assert _コミット列(step) == [("日本語/",)], f"実測 {_コミット列(step)}"
    assert "ForwardKey" not in step
    assert _preedit_は空(step), f"保留になっている: 実測 {_preedit(step)}"

    step, consumed = _文字列を打って数える(session, "Eigo")
    handled_count += consumed
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is True
    handled_count += int(handled)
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

    step, consumed = _文字列を打って数える(session, "a/b/c")
    handled_count += consumed
    assert _コミット列(step) == [("a",), ("/b",)], f"実測 {_コミット列(step)}"

    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is True
    handled_count += int(handled)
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


# --- Task 2: SLASH-05（D-222・D-161・D-222a・D-225・D-226・D-227） ------------


@pytest.mark.e2e
def test_保留から変換した後のBackSpaceはスラッシュごと戻る(
    sekka_session_factory, slash_dict_db
):
    """打鍵列: `L i n u x / N i h o n g i Ctrl-J BackSpace o Ctrl-J Space`
    （D-222 / D-161。BackSpace までと `o` Ctrl-J で17打）。

    保留から変換した後の BackSpace は消費され、CommitString も ForwardKey も
    出さず、変換前のローマ字に `/` ごと戻って1字削る（preedit `/Nihong`）。
    続く `o` Ctrl-J で preedit は「日本語」になり、空白で「日本語 」が確定する。
    """
    session = sekka_session_factory(dict_path=slash_dict_db)
    handled_count = 0

    step, consumed = _文字列を打って数える(session, "Linux/Nihongi")
    handled_count += consumed
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is True
    handled_count += int(handled)

    handled, step = _打つ(session, KEYSYM["BackSpace"])
    assert handled is True, "BackSpace が消費されなかった（D-222）"
    handled_count += int(handled)
    assert _コミット列(step) == [], f"実測 {_コミット列(step)}"
    assert "ForwardKey" not in step, f"実測 {step.get('ForwardKey')}"
    assert _preedit(step) == [("/Nihong", 0)], f"`/` ごと戻っていない: 実測 {_preedit(step)}"

    step, consumed = _文字列を打って数える(session, "o")
    handled_count += consumed
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is True
    handled_count += int(handled)
    assert handled_count == 17, f"消費した打鍵数が17でない（D-224）: {handled_count}"
    assert _preedit(step) == [("日本語", 0)], f"実測 {_preedit(step)}"

    handled, step = _打つ(session, KEYSYM["space"])
    assert handled is True
    assert _コミット列(step) == [("日本語 ",)], f"実測 {_コミット列(step)}"
    assert "ForwardKey" not in step


@pytest.mark.e2e
def test_選び直し中のBackSpaceもスラッシュごと戻る(
    sekka_session_factory, slash_dict_db
):
    """打鍵列: `L i n u x / N i h o n g i Ctrl-J Ctrl-J BackSpace`（D-161 / D-222）。

    Ctrl-J を2回（候補を選び直す状態）打った後の BackSpace も、CommitString・
    ForwardKey なしで消費され、`/` ごと元のローマ字に戻って1字削る（preedit
    `/Nihong`）。
    """
    session = sekka_session_factory(dict_path=slash_dict_db)

    _文字列を打つ(session, "Linux/Nihongi")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is True
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is True

    handled, step = _打つ(session, KEYSYM["BackSpace"])
    assert handled is True, "選び直し中の BackSpace が消費されなかった（D-161）"
    assert _コミット列(step) == [], f"実測 {_コミット列(step)}"
    assert "ForwardKey" not in step, f"実測 {step.get('ForwardKey')}"
    assert _preedit(step) == [("/Nihong", 0)], f"`/` ごと戻っていない: 実測 {_preedit(step)}"


@pytest.mark.e2e
def test_保留のスラッシュだけが残るときのBackSpaceは消費してプリエディットを空にする(
    sekka_session_factory, slash_dict_db
):
    """打鍵列: `L i n u x / BackSpace BackSpace`（D-222a）。

    `/` だけが保留されているときの BackSpace は消費され、preedit を空にする
    （CommitString・ForwardKey なし）。確定済みの「Linux」をアプリから取り返す
    ことはしない。次の BackSpace は消費されず、アプリへ届く。
    """
    session = sekka_session_factory(dict_path=slash_dict_db)

    _文字列を打つ(session, "Linux")
    handled, step = _打つ(session, KEY_SLASH)
    assert handled is True
    assert _コミット列(step) == [("Linux",)], f"実測 {_コミット列(step)}"
    assert _preedit(step) == [("/", 0)], f"実測 {_preedit(step)}"

    handled, step = _打つ(session, KEYSYM["BackSpace"])
    assert handled is True, "保留の `/` への BackSpace が消費されなかった（D-222a）"
    assert _コミット列(step) == [], f"実測 {_コミット列(step)}"
    assert "ForwardKey" not in step, f"実測 {step.get('ForwardKey')}"
    assert _preedit_は空(step), f"preedit が空になっていない: 実測 {_preedit(step)}"

    handled, step = _打つ(session, KEYSYM["BackSpace"])
    assert handled is False, "次の BackSpace はアプリへ届くはず（D-222a）"


@pytest.mark.e2e
def test_フォーカス喪失では確定済みの左だけが残る(
    sekka_session_factory, slash_dict_db
):
    """打鍵列: `L i n u x / n i h` → FocusOut → FocusIn → Space、
    `L i n u x / N i h o n g o Ctrl-J` → FocusOut（D-225、研究 Pitfall 2）。

    実 Wayland が立てる `ClientUnfocusCommit` を立てたセッションで、フォーカス
    喪失は保留の `/`・後ろのローマ字・変換結果のどれも確定せず（CommitString も
    ForwardKey も無い）、確定済みの左「Linux」だけが残る。FocusIn の後の空白は
    消費されない（`/nih` が残っていない）。G-01.1-4 の回避（D-14）。
    """
    session = sekka_session_factory(dict_path=slash_dict_db)
    session.conn.send_and_get_reply(
        new_method_call(
            session.addr,
            "SetCapability",
            "t",
            (CAPS_FOR_E2E | _CAP_CLIENT_UNFOCUS_COMMIT,),
        )
    )

    step = _文字列を打つ(session, "Linux/nih")
    assert _コミット列(step) == [("Linux",)], f"実測 {_コミット列(step)}"

    step = _メソッドを呼ぶ(session, "FocusOut")
    assert _コミット列(step) == [], f"FocusOut で CommitString が出てはいけない: {_コミット列(step)}"
    assert "ForwardKey" not in step, "FocusOut で ForwardKey が出てはいけない"

    _メソッドを呼ぶ(session, "FocusIn")
    handled, step = _打つ(session, KEYSYM["space"])
    assert handled is False, "FocusIn の後の空白は消費されない（`/nih` が残っていない）"
    assert _コミット列(step) == [], f"実測 {_コミット列(step)}"

    step = _文字列を打つ(session, "Linux/Nihongo")
    assert _コミット列(step) == [("Linux",)], f"実測 {_コミット列(step)}"
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is True
    assert _preedit(step) == [("日本語", 0)], f"実測 {_preedit(step)}"

    step = _メソッドを呼ぶ(session, "FocusOut")
    assert _コミット列(step) == [], f"FocusOut で変換結果を確定してはいけない: {_コミット列(step)}"
    assert "ForwardKey" not in step, "FocusOut で ForwardKey が出てはいけない"


@pytest.mark.e2e
def test_明示リセットでは保留のローマ字を出さず変換結果は確定する(
    sekka_session_factory, slash_dict_db
):
    """打鍵列: `L i n u x / n i h` → Reset、`L i n u x / N i h o n g o Ctrl-J`
    → Reset（D-225、研究 Pitfall 3）。

    明示リセット（IM 切替と同じ `finalize_for_reset` の経路）は、変換前の
    `/nih` を捨てて何も出さず、変換した後は表示中の「日本語」を1回だけ確定する。
    ForwardKey は出ない。
    """
    session = sekka_session_factory(dict_path=slash_dict_db)

    step = _文字列を打つ(session, "Linux/nih")
    assert _コミット列(step) == [("Linux",)], f"実測 {_コミット列(step)}"

    step = _メソッドを呼ぶ(session, "Reset")
    assert _コミット列(step) == [], f"保留のローマ字を確定してはいけない: {_コミット列(step)}"
    assert "ForwardKey" not in step

    step = _文字列を打つ(session, "Linux/Nihongo")
    assert _コミット列(step) == [("Linux",)], f"実測 {_コミット列(step)}"
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is True

    step = _メソッドを呼ぶ(session, "Reset")
    assert _コミット列(step) == [("日本語",)], f"実測 {_コミット列(step)}"
    assert "ForwardKey" not in step


@pytest.mark.e2e
def test_保留から変換した後のCtrlRは読みにスラッシュを含めない(
    sekka_session_factory, slash_dict_db
):
    """打鍵列: `L i n u x / N i h o n g o Ctrl-J Ctrl-R`（D-226）。

    単語登録の読みに `/` は入らない。Ctrl-R は消費され、client preedit
    のテキストは「にほんご」、CommitString は出ない。
    """
    session = sekka_session_factory(dict_path=slash_dict_db)

    step = _文字列を打つ(session, "Linux/Nihongo")
    assert _コミット列(step) == [("Linux",)], f"実測 {_コミット列(step)}"
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is True

    handled, step = _打つ(session, KEYSYM["r"], state=CONTROL)
    assert handled is True, "Ctrl-R が消費されなかった（D-226）"
    assert _コミット列(step) == [], f"実測 {_コミット列(step)}"
    preedit = _preedit(step)
    assert preedit is not None, "client preedit が出ていない"
    assert _テキスト(preedit) == "にほんご", f"読みに `/` が混ざった: 実測 {preedit}"


@pytest.mark.e2e
def test_変換前の保留中のCtrlRはそのまま確定してCtrlRを転送する(
    sekka_session_factory, slash_dict_db
):
    """打鍵列: `L i n u x / n i h Ctrl-R`（D-226）。

    変換前の Ctrl-R は従来の経路（D-03 / D-162）のまま、保留の `/` と後ろの
    ローマ字を文字として確定し（「/nih」）、Ctrl-R を ForwardKey で転送する。
    """
    session = sekka_session_factory(dict_path=slash_dict_db)

    _文字列を打つ(session, "Linux/nih")
    handled, step = _打つ(session, KEYSYM["r"], state=CONTROL)
    assert handled is True
    assert _コミット列(step) == [("/nih",)], f"実測 {_コミット列(step)}"
    assert "ForwardKey" in step, "Ctrl-R が転送されていない"


@pytest.mark.e2e
def test_登録中もスラッシュで区切ってTCPIPを登録できる(
    sekka_session_factory, slash_dict_db
):
    """打鍵列: `N i h o n g o Ctrl-J Ctrl-R T C P / I P Enter`（D-227、
    研究 Pitfall 7）。

    単語登録の語の欄では `/` は区切りでなく語の一部になる。`TCP/IP`（6打）が
    すべて消費され、語の欄が「TCP/IP」になり、Enter で CommitString「TCP/IP」の
    1回だけが出る（ForwardKey なし）。
    """
    session = sekka_session_factory(dict_path=slash_dict_db)

    _文字列を打つ(session, "Nihongo")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is True
    handled, step = _打つ(session, KEYSYM["r"], state=CONTROL)
    assert handled is True

    step = _文字列を打つ(session, "TCP/IP")
    assert _panel_preedit(step) == "TCP/IP", f"実測 {_panel_preedit(step)}"
    assert _コミット列(step) == [], f"実測 {_コミット列(step)}"

    handled, step = _打つ(session, KEYSYM["Return"])
    assert handled is True
    assert _コミット列(step) == [("TCP/IP",)], f"実測 {_コミット列(step)}"
    assert "ForwardKey" not in step, f"実測 {step.get('ForwardKey')}"
