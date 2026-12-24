"""リアルタイムガイド（Phase 16、GUIDE-01〜05、TEST-08。常時表示に改めた）の隔離DBus E2E。

D-233: このファイルは Phase 16 が新しく作る E2E で、`e2e/conftest.py` と
`e2e/dbus_helpers.py` は import だけして変えない（補助はこのファイルに置く。
`test_word_registration.py` の前例）。観測点は隔離DBus上の Sekka 側の出力で、
UpdateClientSideUI の body[2]（auxUp、リアルタイムガイドの置き場所）、
UpdateFormattedPreedit（アプリの入力位置の preedit）、CommitString の3つ。
実機の fcitx5 には触れない（`sekka_session_factory` が隔離HOME・隔離DBusで
起動する）。

ガイドに窓は無く、ローマ字を打てば Ctrl-J を押す前から出る。子音を打ちかけている
間は直前のガイドを保ち、打たずに約400ms たつと、いま Ctrl-J を押したら出るもの
（英字のままなら何も出さない）に変わる。日本語に変換する行は `Nihongo`／`Eigo`
（先頭大文字）で打つ（全小文字の入力はひらがなが第1候補になる v1.0 からの仕様）。
"""

import statistics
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
    drain_until,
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

# リアルタイムガイド E2E 専用。既存の E2E 用辞書は使わず、中身も変えない。
# `th` は SKK-JISYO.L にある英字の見出しの項目（th /θ;theta/…）の代わりで、子音を
# 打ちかけて止まったときに、いま Ctrl-J を押したら出るもの（θ）が出ることを見る。
_DICT_SKK = """;; リアルタイムガイド E2E 専用。
にほんご /日本語/
えいご /英語/
th /θ/
"""


#: GUIDE-05 の計測: 1語あたりの回数と、捨てる先頭の回数。予算は
#: `test_full_dict_latency.py` の SC-001 と同じ値で、語ごとに変えない（D-86）。
GUIDE05_ROUNDS = 12
GUIDE05_WARMUP = 2
LATENCY_BUDGET_MS = 100.0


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


def _変わるまで待つ(session, 基準時刻, 上限):
    """打鍵なしで `UpdateClientSideUI` が届くまで待ち、`(基準時刻からの秒数, auxUp の
    テキスト)` を返す。`上限` 秒（基準時刻から）までに届かなければ `(None, None)`。

    打鍵なしの再描画は C++ の1回きりのタイマーが出す。`drain_all` は信号が途切れると
    戻るので使わず、`recv_messages` を締切まで自前で回す。
    """
    end = 基準時刻 + 上限
    while time.monotonic() < end:
        try:
            session.conn.recv_messages(timeout=0.05)
        except TimeoutError:
            continue
        for sig in list(session.queue):
            if sig.header.fields.get(HeaderFields.member) == "UpdateClientSideUI":
                session.queue.clear()
                return time.monotonic() - 基準時刻, _テキスト(sig.body[2])
        session.queue.clear()
    return None, None


def _往復ミリ秒(session, keysym, state=0):
    """1キーの往復の `(handled, ミリ秒, auxUp のテキスト)` を返す。

    区間は ProcessKeyEvent の送信から、auxUp を載せる `UpdateClientSideUI` の受信
    まで（研究の実測と同じ区間。Ctrl-J の区間は `test_full_dict_latency.py` の
    `measure_ctrl_j_latency` が受け持つ）。計測の前にキューを空にして、前の信号を
    拾って 0ms に張り付く事故を避ける。
    """
    session.queue.clear()
    t0 = time.perf_counter()
    handled = process_key(session.conn, session.addr, keysym, state=state)
    sig = drain_until(session.conn, session.queue, "UpdateClientSideUI", timeout=2.0)
    ms = (time.perf_counter() - t0) * 1000.0
    return handled, ms, _テキスト(sig.body[2])


# --- トレーサー: Ctrl-J を押す前から `Nihongo` → auxUp に `[日本語]` -------------


@pytest.mark.e2e
def test_CtrlJを押す前からauxUpに日本語のガイドが出る(
    sekka_session_factory, guide_dict_db
):
    """打鍵列: `N i h o n g o` `Ctrl-J` `E i g o`（GUIDE-01 / D-232、窓は無い）。

    起動して最初に `Nihongo` と打った時点で、auxUp は Ctrl-J と同じ第1候補を括弧で
    包んだ `[日本語]`。Ctrl-J（変換、第1候補の表示中）では auxUp が空。続けて `Eigo`
    と打つと「日本語」が1回確定して、auxUp は `[英語]`。
    """
    session = sekka_session_factory(dict_path=guide_dict_db)

    step = _文字列を打つ(session, "Nihongo")
    assert _コミット列(step) == []
    assert _preedit(step) == [("Nihongo", 0)], f"実測 {_preedit(step)}"
    assert _aux(step) == "[日本語]", (
        f"Ctrl-J を押す前のガイドが auxUp に出ていない: 実測 {_aux(step)!r}"
    )

    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is True
    assert _preedit(step) == [("日本語", 0)], f"実測 {_preedit(step)}"
    assert _aux(step) == "", (
        f"第1候補の表示中に auxUp が出ている（D-232）: 実測 {_aux(step)!r}"
    )

    step = _文字列を打つ(session, "Eigo")
    assert _コミット列(step) == [("日本語",)], f"実測 {_コミット列(step)}"
    assert _aux(step) == "[英語]", f"実測 {_aux(step)!r}"


# --- D-232 の各行・GUIDE-04 ---------------------------------------------------


@pytest.mark.e2e
def test_第1候補の表示中と選び直し中はガイドが出ない(
    sekka_session_factory, guide_dict_db
):
    """打鍵列: `N i h o n g o` `Ctrl-J` `Ctrl-J` `Enter` `E i g o`（D-232 / GUIDE-04）。

    `Nihongo` で `[日本語]`。変換した後の第1候補の表示中と、もう一度 Ctrl-J の
    選び直し中は auxUp が空。選び直しを Enter で決めた後に `Eigo` を打つと `[英語]`。
    """
    session = sekka_session_factory(dict_path=guide_dict_db)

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
    """打鍵列: `N i h o n g o` `Ctrl-J` `Ctrl-R` `E i g o` `Ctrl-J`（D-232 / D-170）。

    単語登録中の auxUp は `登録 ` のまま。登録の中で打ってもその中で Ctrl-J を押して
    もガイドの `[…]` は出ない（外側の段も内側の段も）。
    """
    session = sekka_session_factory(dict_path=guide_dict_db)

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
    """打鍵列: `L i n u x` `/` `N i h o n g o` `Space` `Z` `/` `/`（D-232 / D-221a）。

    `/` で「Linux」が確定して `/` が保留される。保留の `/` だけのときは auxUp が空、
    続く `Nihongo` で `[日本語]`（保留の `/` を1つ外した残りについて出る）。確定した
    後の `Z` `/` `/` では保留の `/` だけなので auxUp は空。
    """
    session = sekka_session_factory(dict_path=guide_dict_db)

    _文字列を打つ(session, "Linux")

    handled, step = _打つ(session, KEY_SLASH)
    assert handled is True
    assert _コミット列(step) == [("Linux",)], f"実測 {_コミット列(step)}"
    assert _aux(step) == "", f"実測 {_aux(step)!r}"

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
def test_子音を打ちかけている間は直前のガイドを保つ(
    sekka_session_factory, guide_dict_db
):
    """打鍵列: `n i h o n g o` `BackSpace` `o`（GUIDE-01 / D-232）。

    続けて打つ間、子音を打ちかけた打鍵（`h`・`g`）では直前のガイドが残り、全角の
    英字に化けない: `[ん]` `[に]` `[に]` `[にほ]` `[にほん]` `[にほん]` `[にほんご]`。
    BackSpace で `nihong` に戻ると `[にほん]`、`o` で `[にほんご]` に戻る。
    """
    session = sekka_session_factory(dict_path=guide_dict_db)

    expected = ["[ん]", "[に]", "[に]", "[にほ]", "[にほん]", "[にほん]", "[にほんご]"]
    actual = []
    for ch in "nihongo":
        handled, step = _打つ(session, KEYSYM[ch])
        assert handled is True
        actual.append(_aux(step))
    assert actual == expected, f"実測 {actual}"

    handled, step = _打つ(session, KEYSYM["BackSpace"])
    assert handled is True
    assert _aux(step) == "[にほん]", f"BackSpace の後の auxUp: 実測 {_aux(step)!r}"

    handled, step = _打つ(session, KEYSYM["o"])
    assert handled is True
    assert _aux(step) == "[にほんご]", f"実測 {_aux(step)!r}"


@pytest.mark.e2e
def test_子音で止まると打鍵なしで英字のままのガイドが消える(
    sekka_session_factory, guide_dict_db
):
    """打鍵列: `n i h o n g o h` （打鍵なしで待つ）。

    `h` を打った直後は `[にほんご]` が残る。打たずに待つと、いま Ctrl-J を押したら
    出るもの（`ｎｉｈｏｎｇｏｈ`、英字のまま）になるので、最後の打鍵から約400ms で
    auxUp が空の UpdateClientSideUI が届く（C++ の1回きりのタイマー）。
    """
    session = sekka_session_factory(dict_path=guide_dict_db)

    _文字列を打つ(session, "nihongo")
    session.queue.clear()
    t0 = time.monotonic()
    process_key(session.conn, session.addr, KEYSYM["h"])
    elapsed, aux = _変わるまで待つ(session, t0, 1.0)
    assert aux == "[にほんご]", f"h の直後に直前のガイドが残っていない: 実測 {aux!r}"

    elapsed, aux = _変わるまで待つ(session, t0, 2.0)
    if elapsed is not None:
        print(f"[GUIDE] 子音で止まってから消えるまで: {elapsed:.3f} 秒")
    assert aux == "", f"止まっても消えていない: 実測 {aux!r}"
    assert elapsed is not None and 0.35 <= elapsed <= 1.0, f"実測 {elapsed}"


@pytest.mark.e2e
def test_子音で止まると打鍵なしでCtrlJの結果が出る(
    sekka_session_factory, guide_dict_db
):
    """打鍵列: `t h` （打鍵なしで待つ）。

    `th` は子音だけなので、打っている間は何も出ない（θ を見せない）。打たずに待つと、
    いま Ctrl-J を押したら出るもの（辞書の `th` の `θ`）が `[θ]` で出る。
    """
    session = sekka_session_factory(dict_path=guide_dict_db)

    step = _文字列を打つ(session, "t")
    assert _aux(step) == "", f"実測 {_aux(step)!r}"
    t0 = time.monotonic()
    process_key(session.conn, session.addr, KEYSYM["h"])
    elapsed, aux = _変わるまで待つ(session, t0, 1.0)
    assert aux == "", f"th を打った直後に出ている: 実測 {aux!r}"

    elapsed, aux = _変わるまで待つ(session, t0, 2.0)
    assert aux == "[θ]", f"止まっても Ctrl-J の結果が出ない: 実測 {aux!r}"
    assert elapsed is not None and 0.35 <= elapsed <= 1.0, f"実測 {elapsed}"


@pytest.mark.e2e
def test_Preeditを持たないクライアントでもauxUpにガイドが出る(
    sekka_session_factory, guide_dict_db
):
    """打鍵列: `N i h o n g o`（Preedit capability を外す。研究 Pitfall 6）。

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

    step = _文字列を打つ(session, "Nihongo")
    assert _panel_preedit(step) == "Nihongo", f"実測 {_panel_preedit(step)!r}"
    assert _aux(step) == "[日本語]", f"実測 {_aux(step)!r}"
    assert _preedit(step) is None, f"UpdateFormattedPreedit が来ている: {_preedit(step)}"


# --- 止める操作の後も、次に打てばまた出る ---------------------------------------


@pytest.mark.e2e
def test_バッファがあるときのCtrlGは確定と転送を変えずガイドを消す(
    sekka_session_factory, guide_dict_db
):
    """打鍵列: `N i h o n g o` `Ctrl-G` `E i g o`（D-03）。

    バッファがあるときの Ctrl-G は従来どおり「Nihongo」を確定してキーを転送し
    （D-03）、打ったものが無くなるのでガイドも消える。続けて打つとまた出る。
    """
    session = sekka_session_factory(dict_path=guide_dict_db)

    step = _文字列を打つ(session, "Nihongo")
    assert _aux(step) == "[日本語]", f"実測 {_aux(step)!r}"

    handled, step = _打つ(session, KEYSYM["g"], state=CONTROL)
    assert handled is True
    assert _コミット列(step) == [("Nihongo",)], f"実測 {_コミット列(step)}"
    assert step.get("ForwardKey"), "Ctrl-G の転送（D-03）が出ていない"
    assert _aux(step) == "", f"Ctrl-G の後も auxUp が残っている: 実測 {_aux(step)!r}"

    step = _文字列を打つ(session, "Eigo")
    assert _aux(step) == "[英語]", f"Ctrl-G の後に打っても出ない: 実測 {_aux(step)!r}"


@pytest.mark.e2e
def test_選び直しや単語登録をCtrlGで取り消した後も打てばガイドが出る(
    sekka_session_factory, guide_dict_db
):
    """打鍵列: `N i h o n g o` `Ctrl-J` `Ctrl-J` `Ctrl-G` `E i g o`、続けて
    `Ctrl-J` `Ctrl-R` `Ctrl-G` `N i h o n g o`（D-09 / D-174）。

    選び直し中・登録中の Ctrl-G は従来どおり取り消すだけ（確定も転送もしない）。
    続けて打つと、前の変換結果が確定して、auxUp は打ったもののガイドになる。
    """
    session = sekka_session_factory(dict_path=guide_dict_db)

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
    assert _aux(step) == "[英語]", f"実測 {_aux(step)!r}"

    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is True
    handled, step = _打つ(session, KEYSYM["r"], state=CONTROL)
    assert handled is True
    assert _aux(step) == "登録 ", f"実測 {_aux(step)!r}"

    handled, step = _打つ(session, KEYSYM["g"], state=CONTROL)
    assert handled is True
    assert _コミット列(step) == [], f"取消なのに確定が出ている: {_コミット列(step)}"

    step = _文字列を打つ(session, "Nihongo")
    assert _コミット列(step) == [("英語",)], f"実測 {_コミット列(step)}"
    assert _aux(step) == "[日本語]", f"実測 {_aux(step)!r}"


@pytest.mark.e2e
def test_何も無いときのCtrlJとCtrlGは素通しのまま(
    sekka_session_factory, guide_dict_db
):
    """打鍵列: `Ctrl-J` `Ctrl-G` `N i h o n g o`（D-03）。

    何も無いときの Ctrl-J と Ctrl-G は素通し（handled=False、確定も転送も無い）。
    ガイドの出方は変わらず、続けて打てば出る。
    """
    session = sekka_session_factory(dict_path=guide_dict_db)

    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is False
    handled, step = _打つ(session, KEYSYM["g"], state=CONTROL)
    assert handled is False
    assert _コミット列(step) == [], f"実測 {_コミット列(step)}"
    assert "ForwardKey" not in step

    step = _文字列を打つ(session, "Nihongo")
    assert _aux(step) == "[日本語]", f"実測 {_aux(step)!r}"


@pytest.mark.e2e
def test_フォーカス喪失でガイドが消え戻ってから打てば出る(
    sekka_session_factory, guide_dict_db
):
    """打鍵列: `N i h o n g o` `FocusOut` `FocusIn` `E i g o`（D-14 / G-01.1-4）。

    実 Wayland と同じく `ClientUnfocusCommit` を立てる。FocusOut は何も確定せず
    （CommitString が出ない）、auxUp を空にする（FocusIn の前に見る）。FocusIn の後に
    打つとガイドが出る。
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

    step = _文字列を打つ(session, "Nihongo")
    assert _aux(step) == "[日本語]", f"実測 {_aux(step)!r}"

    step = _メソッドを呼ぶ(session, "FocusOut")
    assert _コミット列(step) == [], f"FocusOut で確定が出ている: {_コミット列(step)}"
    assert _aux(step) == "", f"FocusOut の直後にガイドが残っている: 実測 {_aux(step)!r}"

    _メソッドを呼ぶ(session, "FocusIn")

    step = _文字列を打つ(session, "Eigo")
    assert _aux(step) == "[英語]", f"FocusIn の後に打っても出ない: 実測 {_aux(step)!r}"


@pytest.mark.e2e
def test_明示リセットの後も打てばガイドが出る(sekka_session_factory, guide_dict_db):
    """打鍵列: `N i h o n g o` `Reset` `E i g o`（D-15）。

    明示の Reset（IM 切替と同じ経路）の後に打つとガイドが出る。
    """
    session = sekka_session_factory(dict_path=guide_dict_db)

    step = _文字列を打つ(session, "Nihongo")
    assert _aux(step) == "[日本語]", f"実測 {_aux(step)!r}"

    _メソッドを呼ぶ(session, "Reset")

    step = _文字列を打つ(session, "Eigo")
    assert _aux(step) == "[英語]", f"Reset の後に打っても出ない: 実測 {_aux(step)!r}"


@pytest.mark.e2e
@pytest.mark.slow
@pytest.mark.serial
@pytest.mark.fulldict
def test_フル辞書で打鍵ごとの応答の遅れを記録する(sekka_session_factory, fulldict_db):
    """GUIDE-05 / D-232: フル辞書で、ガイドを出しながらの1打鍵の往復を測って記録する。

    `Nihongo`・`Kanji`・`kyouhaiitenkidesune` のそれぞれで、1語を `GUIDE05_ROUNDS` 回
    打ち、各文字の往復（`_往復ミリ秒`）のうち先頭 `GUIDE05_WARMUP` 回を捨てた分の
    中央値と最大値を `[GUIDE-05]` の行に出し、中央値と最大値の両方が `LATENCY_BUDGET_MS`
    未満であることを確かめる（ちょうど 100ms は不合格、E7 / SC9）。ガイドは常に出る
    ので、測ったことを最後の auxUp が `[` で始まることで確かめる。
    SKK-JISYO.L が無い環境では `fulldict_db` が skip し、GUIDE-05 は満たされない。
    """
    session = sekka_session_factory(dict_path=fulldict_db)

    for word in ("Nihongo", "Kanji", "kyouhaiitenkidesune"):
        samples = []
        for round_index in range(GUIDE05_ROUNDS):
            last_aux = None
            for ch in word:
                handled, ms, last_aux = _往復ミリ秒(session, KEYSYM[ch])
                assert handled is True, f"{word} の {ch!r} が処理されなかった"
                if round_index >= GUIDE05_WARMUP:
                    samples.append(ms)
            assert last_aux.startswith("["), (
                f"ガイドが auxUp に出ていない（{word}）: 実測 {last_aux!r}"
            )
            for _ in word:
                handled, _ms, _aux_text = _往復ミリ秒(session, KEYSYM["BackSpace"])
                assert handled is True

        median_ms = statistics.median(samples)
        max_ms = max(samples)
        print(
            f"[GUIDE-05] フル辞書 {word} 1打鍵の往復: "
            f"中央値={median_ms:.3f}ms 最大値={max_ms:.3f}ms n={len(samples)}"
        )
        # 合否は中央値と最大値の両方で決める（SC9）。比較は未満で、ちょうど 100ms は
        # 不合格（E7）。
        assert median_ms < LATENCY_BUDGET_MS, (
            f"GUIDE-05 違反（{word}）: 中央値={median_ms:.3f}ms 最大値={max_ms:.3f}ms"
        )
        assert max_ms < LATENCY_BUDGET_MS, (
            f"GUIDE-05 違反（{word}）: 中央値={median_ms:.3f}ms 最大値={max_ms:.3f}ms"
        )
