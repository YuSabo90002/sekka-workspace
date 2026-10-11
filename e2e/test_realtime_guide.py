"""リアルタイムガイド（Phase 16、GUIDE-01〜05、TEST-08）の隔離DBus E2E（トレーサー）。

D-233: このファイルは Phase 16 が新しく作る E2E で、`e2e/conftest.py` と
`e2e/dbus_helpers.py` は import だけして変えない（補助はこのファイルに置く。
`test_word_registration.py` の前例）。観測点は隔離DBus上の Sekka 側の出力で、
UpdateClientSideUI の body[2]（auxUp、リアルタイムガイドの置き場所）、
UpdateFormattedPreedit（アプリの入力位置の preedit）、CommitString の3つ。
実機の fcitx5 には触れない（`sekka_session_factory` が隔離HOME・隔離DBusで
起動する）。

各テストは `sekka_session_factory` が起動した fcitx5 に繋ぐので、30秒の窓は
そのテストの最初のトリガー（Ctrl-J）から始まる。通常のテストは30秒に届かない。
日本語に変換する行は `Nihongo`／`Eigo`（先頭大文字）で打つ（全小文字の入力は
ひらがなが第1候補になる v1.0 からの仕様）。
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

# Phase 16 のリアルタイムガイド E2E 専用。既存の E2E 用辞書は使わず、中身も変えない。
_DICT_SKK = """;; Phase 16 のリアルタイムガイド E2E 専用。
にほんご /日本語/
えいご /英語/
"""


@pytest.fixture(scope="module")
def guide_dict_db(sekka_dict_tool, tmp_path_factory):
    """`_DICT_SKK` を変換した辞書DBのパスを返す。"""
    out_dir = tmp_path_factory.mktemp("guide-dict")
    src = out_dir / "guide-dict.skk"
    src.write_text(_DICT_SKK, encoding="utf-8")
    return convert_skk_dictionary(sekka_dict_tool, src, out_dir / "guide-dict.db")


def _コミット列(step) -> list:
    """drain_all の結果から CommitString のボディ列だけを取り出す。"""
    return [sig.body for sig in step.get("CommitString", [])]


def _テキスト(segments) -> str:
    """`a(si)` のテキスト部分を連結する。"""
    return "".join(text for text, _flag in segments)


def _aux(step):
    """UpdateClientSideUI があれば最後の署名の auxUp（body[2]）のテキストを連結した
    文字列、無ければ None を返す。「信号が無い」と「空に消えた」を区別するため、
    期待値は `""` と等値で書く。"""
    signals = step.get("UpdateClientSideUI")
    if not signals:
        return None
    return _テキスト(signals[-1].body[2])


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


# --- トレーサー: `Nihongo Ctrl-J Nihongo` → auxUp に `[日本語]`（GUIDE-01） ------


@pytest.mark.e2e
def test_CtrlJで変換した後に打つとauxUpに日本語のガイドが出る(
    sekka_session_factory, guide_dict_db
):
    """打鍵列: `N i h o n g o` `Ctrl-J` `N i h o n g o`（GUIDE-01 / GUIDE-02 / D-230 /
    D-232）。

    まだ Ctrl-J を押していない間は auxUp が空。Ctrl-J（変換、第1候補の表示中）で
    窓が開くが、第1候補の表示中は auxUp が空のまま。続けて `Nihongo` と打つと
    「日本語」が1回確定して、preedit は `Nihongo`、auxUp は Ctrl-J と同じ第1候補を
    括弧で包んだ `[日本語]` になる。
    """
    session = sekka_session_factory(dict_path=guide_dict_db)

    step = _文字列を打つ(session, "Nihongo")
    assert _コミット列(step) == []
    assert _aux(step) == "", (
        f"まだトリガーしていないのに auxUp が出ている（GUIDE-02）: 実測 {_aux(step)!r}"
    )

    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is True
    assert _preedit(step) == [("日本語", 0)], f"実測 {_preedit(step)}"
    assert _aux(step) == "", (
        f"第1候補の表示中に auxUp が出ている（D-232）: 実測 {_aux(step)!r}"
    )

    step = _文字列を打つ(session, "Nihongo")
    assert _コミット列(step) == [("日本語",)], f"実測 {_コミット列(step)}"
    assert _preedit(step) == [("Nihongo", 0)], f"実測 {_preedit(step)}"
    assert _aux(step) == "[日本語]", (
        f"Ctrl-J の後に打ったローマ字のガイドが auxUp に出ていない（GUIDE-01）: 実測 {_aux(step)!r}"
    )
