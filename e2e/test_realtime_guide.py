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
from jeepney import new_method_call

from conftest import convert_skk_dictionary
from dbus_helpers import (
    CAP_CLIENT_SIDE_INPUT_PANEL,
    CONTROL,
    KEYSYM,
    candidates_from_client_side_ui,
    drain_all,
    process_key,
    send_text,
)

# dbus_helpers.KEYSYM に無いキーシンボル。X11 keysym は印字可能ASCII域で
# code point と一致する（`test_slash_separator.py` と同じ前提）。
KEY_SLASH = 0x2F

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


def _候補(step):
    """UpdateClientSideUI があれば最後の署名の候補文字列のリスト、無ければ None
    を返す。"""
    signals = step.get("UpdateClientSideUI")
    if not signals:
        return None
    return candidates_from_client_side_ui(signals[-1])[0]


def _panel_preedit(step):
    """UpdateClientSideUI があれば最後の署名の preedit（body[0]）のテキストを連結して
    返し、無ければ None を返す（Preedit capability の無いクライアントの入力位置）。"""
    signals = step.get("UpdateClientSideUI")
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


# --- D-232 の各行・GUIDE-04 ---------------------------------------------------


@pytest.mark.e2e
def test_第1候補の表示中と選び直し中はガイドが出ない(
    sekka_session_factory, guide_dict_db
):
    """打鍵列: `Ctrl-J` `N i h o n g o` `Ctrl-J` `Ctrl-J` `Enter` `E i g o`（D-232 /
    GUIDE-04）。

    素通しの Ctrl-J で窓が開く。`Nihongo` で `[日本語]`。変換した後の第1候補の表示中
    と、もう一度 Ctrl-J の選び直し中は auxUp が空。選び直しを Enter で決めた後に
    `Eigo` を打つと `[英語]` に戻る（窓は開いたまま）。
    """
    session = sekka_session_factory(dict_path=guide_dict_db)

    _打つ(session, KEYSYM["j"], state=CONTROL)

    step = _文字列を打つ(session, "Nihongo")
    assert _aux(step) == "[日本語]", f"実測 {_aux(step)!r}"

    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is True
    assert _preedit(step) == [("日本語", 0)], f"実測 {_preedit(step)}"
    assert _aux(step) == "", f"第1候補の表示中に出ている: 実測 {_aux(step)!r}"

    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is True
    assert _候補(step), f"選び直しの候補が出ていない: 実測 {_候補(step)}"
    assert _aux(step) == "", f"選び直し中に出ている: 実測 {_aux(step)!r}"

    handled, step = _打つ(session, KEYSYM["Return"])
    assert handled is True

    step = _文字列を打つ(session, "Eigo")
    assert _aux(step) == "[英語]", f"実測 {_aux(step)!r}"


@pytest.mark.e2e
def test_単語登録中は登録のプロンプトが出てガイドは出ない(
    sekka_session_factory, guide_dict_db
):
    """打鍵列: `Ctrl-J` `N i h o n g o` `Ctrl-J` `Ctrl-R` `E i g o` `Ctrl-J`（D-232 /
    D-170）。

    単語登録中の auxUp は `登録 ` のまま。登録の中で打ってもその中で Ctrl-J を押して
    もガイドの `[…]` は出ない（外側の段も内側の段も）。
    """
    session = sekka_session_factory(dict_path=guide_dict_db)

    _打つ(session, KEYSYM["j"], state=CONTROL)
    _文字列を打つ(session, "Nihongo")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is True

    handled, step = _打つ(session, KEYSYM["r"], state=CONTROL)
    assert handled is True
    assert _aux(step) == "登録 ", f"実測 {_aux(step)!r}"

    step = _文字列を打つ(session, "Eigo")
    assert _aux(step) == "登録 ", f"登録の中で打ったときの auxUp: 実測 {_aux(step)!r}"

    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is True
    assert _aux(step) == "登録 ", f"登録の中の Ctrl-J の auxUp: 実測 {_aux(step)!r}"


@pytest.mark.e2e
def test_スラッシュの保留中は後ろのローマ字だけについて出る(
    sekka_session_factory, guide_dict_db
):
    """打鍵列: `L i n u x` `/` `Ctrl-J` `N i h o n g o` `Space` `Z` `/` `/`（D-232 /
    D-221a / D-230 の4行目）。

    素通しの Ctrl-J は打たずに始める。`Linux` の時点では窓が閉じていて auxUp は空。
    `/` で「Linux」が確定して `/` が保留される。保留の `/` だけのときの Ctrl-J
    （D-221a: 消費して何も変えない）でも窓が開き、続く `Nihongo` で `[日本語]`
    （保留の `/` を1つ外した残りについて出る）。確定した後の `Z` `/` `/` では
    保留の `/` だけなので auxUp は空。
    """
    session = sekka_session_factory(dict_path=guide_dict_db)

    step = _文字列を打つ(session, "Linux")
    assert _aux(step) == "", f"実測 {_aux(step)!r}"

    handled, step = _打つ(session, KEY_SLASH)
    assert handled is True
    assert _コミット列(step) == [("Linux",)], f"実測 {_コミット列(step)}"
    assert _aux(step) == "", f"実測 {_aux(step)!r}"

    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is True
    assert _コミット列(step) == [], f"実測 {_コミット列(step)}"
    assert _aux(step) in (None, ""), f"実測 {_aux(step)!r}"

    step = _文字列を打つ(session, "Nihongo")
    assert _aux(step) == "[日本語]", f"実測 {_aux(step)!r}"

    handled, step = _打つ(session, KEYSYM["space"])
    assert handled is True

    step = _文字列を打つ(session, "Z")
    handled, step = _打つ(session, KEY_SLASH)
    assert handled is True
    assert _aux(step) == "", f"実測 {_aux(step)!r}"
    handled, step = _打つ(session, KEY_SLASH)
    assert handled is True
    assert _aux(step) == "", f"実測 {_aux(step)!r}"


@pytest.mark.e2e
def test_打つたびとBackSpaceでガイドが更新され小文字のnihongoはにほんごになる(
    sekka_session_factory, guide_dict_db
):
    """打鍵列: `Ctrl-J` `n i h o n g o` `BackSpace` `o`（GUIDE-01 / D-232）。

    素通しの Ctrl-J で窓が開く。小文字の `nihongo` は1打ごとに `[` で始まり `]` で終わる
    auxUp が届き、最後は `[にほんご]`（全小文字はひらがなが第1候補）。BackSpace で
    `[にほんご]` と違うものに変わり、`o` で `[にほんご]` に戻る。
    """
    session = sekka_session_factory(dict_path=guide_dict_db)

    _打つ(session, KEYSYM["j"], state=CONTROL)

    aux = None
    for ch in "nihongo":
        handled, step = _打つ(session, KEYSYM[ch])
        assert handled is True
        aux = _aux(step)
        assert aux is not None and aux.startswith("[") and aux.endswith("]"), (
            f"`{ch}` の打鍵で auxUp が括弧つきで届いていない: 実測 {aux!r}"
        )
    assert aux == "[にほんご]", f"実測 {aux!r}"

    handled, step = _打つ(session, KEYSYM["BackSpace"])
    assert handled is True
    aux = _aux(step)
    assert aux is not None and aux.startswith("[") and aux.endswith("]"), (
        f"BackSpace の後の auxUp: 実測 {aux!r}"
    )
    assert aux != "[にほんご]", f"BackSpace で更新されていない: 実測 {aux!r}"

    handled, step = _打つ(session, KEYSYM["o"])
    assert handled is True
    assert _aux(step) == "[にほんご]", f"実測 {_aux(step)!r}"


@pytest.mark.e2e
def test_Preeditを持たないクライアントでもauxUpにガイドが出る(
    sekka_session_factory, guide_dict_db
):
    """打鍵列: `Ctrl-J` `N i h o n g o`（Preedit capability を外す。研究 Pitfall 6）。

    auxUp は preedit と独立なので、Preedit のビットが無くても出る。入力位置の
    preedit は UpdateFormattedPreedit ではなくポップアップの body[0] に出る。
    """
    session = sekka_session_factory(dict_path=guide_dict_db)

    # Preedit のビットだけを外す（ClientSideInputPanel はそのまま）。
    session.conn.send_and_get_reply(
        new_method_call(
            session.addr, "SetCapability", "t", (CAP_CLIENT_SIDE_INPUT_PANEL,)
        )
    )
    session.queue.clear()

    _打つ(session, KEYSYM["j"], state=CONTROL)

    step = _文字列を打つ(session, "Nihongo")
    assert _panel_preedit(step) == "Nihongo", f"実測 {_panel_preedit(step)!r}"
    assert _aux(step) == "[日本語]", f"実測 {_aux(step)!r}"
    assert _preedit(step) is None, f"UpdateFormattedPreedit が来ている: {_preedit(step)}"
