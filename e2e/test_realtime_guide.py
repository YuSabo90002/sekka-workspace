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

import time

import pytest
from jeepney import HeaderFields, new_method_call

from conftest import convert_skk_dictionary
from dbus_helpers import (
    CAP_CLIENT_SIDE_INPUT_PANEL,
    CAPS_FOR_E2E,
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

#: `CapabilityFlag::ClientUnfocusCommit`（capabilityflags.h、bit 5）。実 Wayland 環境
#: ではこのビットが必須 capability として常に立ち、fcitx5 コア自身の「フォーカスアウト
#: 時に clientPreedit をサーバー側で CommitString する」既定動作を無効化する。立てずに
#: FocusOut を送ると、実環境では起こらない確定を E2E が再現してしまう。
#: `test_word_registration.py` の同名の定数と同じ値で、FocusOut を送るテストだけが
#: `CAPS_FOR_E2E` に足して使う（他のテストモジュールからは import しない）。
_CAP_CLIENT_UNFOCUS_COMMIT = 1 << 5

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


def _メソッドを呼ぶ(session, method_name):
    """`InputContext1` の引数無しメソッド（`FocusOut` / `FocusIn` / `Reset`）を呼び、
    drain_all した結果を返してキューをクリアする（`test_word_registration.py` と同じ形）。"""
    session.conn.send_and_get_reply(new_method_call(session.addr, method_name, "", ()))
    step = drain_all(session.conn, session.queue, settle=0.1)
    session.queue.clear()
    return step


def _消えるまで待つ(session, 基準時刻, 上限):
    """打鍵なしで `UpdateClientSideUI`（auxUp が空）が届くまでの、基準時刻からの秒数
    を返す。`上限` 秒（基準時刻から）までに届かなければ None。

    `drain_all` の `hard_timeout`（5秒）では31秒を待てないので、`recv_messages` を
    締切まで自前で回す（研究 Pitfall 7）。auxUp が空でない信号（ガイドが残っている）
    は読み捨てて待ち続ける。
    """
    end = 基準時刻 + 上限
    while time.monotonic() < end:
        try:
            session.conn.recv_messages(timeout=0.2)
        except TimeoutError:
            continue
        for sig in list(session.queue):
            if (
                sig.header.fields.get(HeaderFields.member) == "UpdateClientSideUI"
                and _テキスト(sig.body[2]) == ""
            ):
                session.queue.clear()
                return time.monotonic() - 基準時刻
        session.queue.clear()
    return None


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


# --- 止める（GUIDE-03、D-231）と D-230 の延長 --------------------------------


@pytest.mark.e2e
def test_バッファがあるときのCtrlGは確定と転送を変えずにガイドを止める(
    sekka_session_factory, guide_dict_db
):
    """打鍵列: `Ctrl-J` `N i h o n g o` `Ctrl-G` `E i g o` `Ctrl-J` `N i h o n g o`
    （D-231 / D-03 / GUIDE-03）。

    バッファがあるときの Ctrl-G は従来どおり「Nihongo」を確定してキーを転送し
    （D-03）、そのうえでガイドを止める。続けて打っても auxUp は空のまま、次の
    Ctrl-J の後は再び出る。
    """
    session = sekka_session_factory(dict_path=guide_dict_db)

    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is False

    step = _文字列を打つ(session, "Nihongo")
    assert _aux(step) == "[日本語]", f"実測 {_aux(step)!r}"

    handled, step = _打つ(session, KEYSYM["g"], state=CONTROL)
    assert handled is True
    assert _コミット列(step) == [("Nihongo",)], f"実測 {_コミット列(step)}"
    assert step.get("ForwardKey"), "Ctrl-G の転送（D-03）が出ていない"
    assert _aux(step) == "", f"Ctrl-G の後も auxUp が残っている: 実測 {_aux(step)!r}"

    step = _文字列を打つ(session, "Eigo")
    assert _aux(step) == "", f"止めた後に打ったら出ている: 実測 {_aux(step)!r}"

    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is True

    step = _文字列を打つ(session, "Nihongo")
    assert _aux(step) == "[日本語]", f"次の Ctrl-J の後に戻っていない: 実測 {_aux(step)!r}"


@pytest.mark.e2e
def test_選び直し中のCtrlGは取り消してガイドを止める(
    sekka_session_factory, guide_dict_db
):
    """打鍵列: `Ctrl-J` `N i h o n g o` `Ctrl-J` `Ctrl-J` `Ctrl-G` `E i g o`
    （D-231 / D-09）。

    選び直し中の Ctrl-G は従来どおり取り消すだけ（確定も転送もしない）で、ガイドを
    止める。続けて `Eigo` を打つと「日本語」が確定して、auxUp は空。
    """
    session = sekka_session_factory(dict_path=guide_dict_db)

    _打つ(session, KEYSYM["j"], state=CONTROL)
    _文字列を打つ(session, "Nihongo")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is True
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is True
    assert _候補(step), f"選び直しの候補が出ていない: 実測 {_候補(step)}"

    handled, step = _打つ(session, KEYSYM["g"], state=CONTROL)
    assert handled is True
    assert _コミット列(step) == [], f"取消なのに確定が出ている: {_コミット列(step)}"
    assert "ForwardKey" not in step, "取消なのに転送が出ている"

    step = _文字列を打つ(session, "Eigo")
    assert _コミット列(step) == [("日本語",)], f"実測 {_コミット列(step)}"
    assert _aux(step) == "", f"止めた後に打ったら出ている: 実測 {_aux(step)!r}"


@pytest.mark.e2e
def test_単語登録中のCtrlGは段を取り消してガイドを止める(
    sekka_session_factory, guide_dict_db
):
    """打鍵列: `Ctrl-J` `N i h o n g o` `Ctrl-J` `Ctrl-R` `Ctrl-G` `E i g o`
    （D-231 / D-174）。

    登録中の Ctrl-G は従来どおり段を取り消して登録から抜け（確定も転送もしない）、
    ガイドを止める。続けて `Eigo` を打つと「日本語」が確定して、auxUp は空。
    """
    session = sekka_session_factory(dict_path=guide_dict_db)

    _打つ(session, KEYSYM["j"], state=CONTROL)
    _文字列を打つ(session, "Nihongo")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is True

    handled, step = _打つ(session, KEYSYM["r"], state=CONTROL)
    assert handled is True
    assert _aux(step) == "登録 ", f"実測 {_aux(step)!r}"

    handled, step = _打つ(session, KEYSYM["g"], state=CONTROL)
    assert handled is True
    assert _コミット列(step) == [], f"取消なのに確定が出ている: {_コミット列(step)}"
    assert "ForwardKey" not in step, "取消なのに転送が出ている"

    step = _文字列を打つ(session, "Eigo")
    assert _コミット列(step) == [("日本語",)], f"実測 {_コミット列(step)}"
    assert _aux(step) == "", f"止めた後に打ったら出ている: 実測 {_aux(step)!r}"


@pytest.mark.e2e
def test_何も無いときのCtrlJとCtrlGは素通しのまま窓を開けて閉じる(
    sekka_session_factory, guide_dict_db
):
    """打鍵列: `Ctrl-J` `N i h o n g o` `Enter` `Ctrl-G` `N i h o n g o`
    （D-230 の3行目 / D-231）。

    何も無いときの Ctrl-J は素通し（handled=False）のまま窓を開ける。`Nihongo` を
    Enter で確定して転送した（D-03）後、何も無いときの Ctrl-G も素通し
    （handled=False、確定も転送も無い）のまま窓を閉じる。
    """
    session = sekka_session_factory(dict_path=guide_dict_db)

    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is False

    step = _文字列を打つ(session, "Nihongo")
    assert _aux(step) == "[日本語]", f"素通しの Ctrl-J で窓が開いていない: {_aux(step)!r}"

    handled, step = _打つ(session, KEYSYM["Return"])
    assert handled is True
    assert _コミット列(step) == [("Nihongo",)], f"実測 {_コミット列(step)}"
    assert step.get("ForwardKey"), "Enter の転送（D-03）が出ていない"

    handled, step = _打つ(session, KEYSYM["g"], state=CONTROL)
    assert handled is False
    assert _コミット列(step) == [], f"実測 {_コミット列(step)}"
    assert "ForwardKey" not in step

    step = _文字列を打つ(session, "Nihongo")
    assert _aux(step) == "", f"Ctrl-G の後に出ている: 実測 {_aux(step)!r}"


@pytest.mark.e2e
def test_フォーカス喪失でガイドが止まる(sekka_session_factory, guide_dict_db):
    """打鍵列: `Ctrl-J` `N i h o n g o` `FocusOut` `FocusIn` `E i g o`
    （D-231 / D-14 / G-01.1-4）。

    実 Wayland と同じく `ClientUnfocusCommit` を立てる。FocusOut は何も確定せず
    （CommitString が出ない）、窓を閉じる。FocusIn の後に打っても auxUp は空。
    """
    session = sekka_session_factory(dict_path=guide_dict_db)
    session.conn.send_and_get_reply(
        new_method_call(
            session.addr,
            "SetCapability",
            "t",
            (CAPS_FOR_E2E | _CAP_CLIENT_UNFOCUS_COMMIT,),
        )
    )
    session.queue.clear()

    _打つ(session, KEYSYM["j"], state=CONTROL)
    step = _文字列を打つ(session, "Nihongo")
    assert _aux(step) == "[日本語]", f"実測 {_aux(step)!r}"

    step = _メソッドを呼ぶ(session, "FocusOut")
    assert _コミット列(step) == [], f"FocusOut で確定が出ている: {_コミット列(step)}"

    _メソッドを呼ぶ(session, "FocusIn")

    step = _文字列を打つ(session, "Eigo")
    assert _aux(step) == "", f"FocusOut の後に出ている: 実測 {_aux(step)!r}"


@pytest.mark.e2e
def test_明示リセットでガイドが止まる(sekka_session_factory, guide_dict_db):
    """打鍵列: `Ctrl-J` `N i h o n g o` `Reset` `E i g o`（D-231 / D-15）。

    明示の Reset（IM 切替と同じ経路）の後に打っても auxUp は空。
    """
    session = sekka_session_factory(dict_path=guide_dict_db)

    _打つ(session, KEYSYM["j"], state=CONTROL)
    step = _文字列を打つ(session, "Nihongo")
    assert _aux(step) == "[日本語]", f"実測 {_aux(step)!r}"

    _メソッドを呼ぶ(session, "Reset")

    step = _文字列を打つ(session, "Eigo")
    assert _aux(step) == "", f"Reset の後に出ている: 実測 {_aux(step)!r}"


@pytest.mark.e2e
def test_選び直しのCtrlJで窓が開きEscとqでは止まらない(
    sekka_session_factory, guide_dict_db
):
    """打鍵列: `Ctrl-J` `N i h o n g o` `Ctrl-J` `Ctrl-J` `Ctrl-G` `Ctrl-J` `Esc`
    `E i g o` `Ctrl-J` `Ctrl-J` `q` `N i h o n g o`（D-230 の2行目 / D-231 の止めない行）。

    Ctrl-G で窓を閉じた後、選び直しに入る Ctrl-J（handled=True、候補が出る）で窓が
    開く。選び直しを Esc で取り消しても、`q` で取り消しても窓は閉じず、続けて打つと
    ガイドが出る。
    """
    session = sekka_session_factory(dict_path=guide_dict_db)

    _打つ(session, KEYSYM["j"], state=CONTROL)
    _文字列を打つ(session, "Nihongo")
    _打つ(session, KEYSYM["j"], state=CONTROL)
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is True

    handled, step = _打つ(session, KEYSYM["g"], state=CONTROL)
    assert handled is True

    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is True
    assert _候補(step), f"選び直しの候補が出ていない: 実測 {_候補(step)}"

    handled, step = _打つ(session, KEYSYM["Escape"])
    assert handled is True

    step = _文字列を打つ(session, "Eigo")
    assert _コミット列(step) == [("日本語",)], f"実測 {_コミット列(step)}"
    assert _aux(step) == "[英語]", f"Esc で窓が閉じている: 実測 {_aux(step)!r}"

    _打つ(session, KEYSYM["j"], state=CONTROL)
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is True
    handled, step = _打つ(session, KEYSYM["q"])
    assert handled is True

    step = _文字列を打つ(session, "Nihongo")
    assert _aux(step) == "[日本語]", f"q で窓が閉じている: 実測 {_aux(step)!r}"


@pytest.mark.e2e
@pytest.mark.slow
def test_最後のCtrlJから30秒の時点で打鍵なしにガイドが消える(
    sekka_session_factory, guide_dict_db
):
    """打鍵列: `Ctrl-J` （25秒待つ）`N i h o n g o` （打鍵なしで待つ）`o`
    （D-229 / D-230 の3行目 / D-233）。

    バッファが空のときの Ctrl-J は素通し（handled=False）のまま窓を開ける。その
    25秒後に `Nihongo` と打つと auxUp は `[日本語]`。そのまま打たずに待つと、
    最後の Ctrl-J から30秒の時点で auxUp が空の UpdateClientSideUI が届く（C++ の
    1回きりのタイマー）。その後に `o` を打っても auxUp は空のまま。

    実時間で待つ唯一の1本（D-233）。ほかの E2E は30秒に届かない。
    """
    session = sekka_session_factory(dict_path=guide_dict_db)

    t0 = time.monotonic()
    handled, _step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is False

    time.sleep(max(0.0, t0 + 25.0 - time.monotonic()))
    step = _文字列を打つ(session, "Nihongo")
    assert _aux(step) == "[日本語]", f"実測 {_aux(step)!r}"

    elapsed = _消えるまで待つ(session, t0, 31.5)
    if elapsed is not None:
        print(f"[D-229] 打鍵なしの消去: Ctrl-J から {elapsed:.3f} 秒")
    assert elapsed is not None and 29.5 <= elapsed <= 31.0, (
        f"最後の Ctrl-J から30秒の時点で打鍵なしに消えていない（D-229）: 実測 {elapsed}"
    )

    handled, step = _打つ(session, KEYSYM["o"])
    assert handled is True
    assert _aux(step) == "", f"30秒の後に打ったら出ている: 実測 {_aux(step)!r}"
