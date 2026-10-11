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
