"""Alt 素通し（ALT-01〜03、D-185〜D-188）の隔離 DBus E2E テスト。

観測点は CommitString（何を確定したか）と ForwardKey（何を転送したか。body は
keysym・states・isRelease の組）。キーは実際のクライアントと同じく、Alt を押していても
英字は小文字の keyval で送る。fcitx5 の `KeyEvent::key()` は Shift 以外の修飾キーが付いた
英小文字を大文字に正規化するので、ここで小文字が確定することが、アドオンが正規化前の
keysym を使っている証拠になる。

Wayland の実機での届き方（仮想キーボード、キーを離したイベント、キーリピート）と
Alacritty 上の Vim での効き方は 11-05 の実機 UAT が受け持ち、ここが緑であることを
実機で動く根拠にはしない。
"""

import pytest

from dbus_helpers import (
    CONTROL,
    KEYSYM,
    candidates_from_client_side_ui,
    drain_all,
    drain_until,
    process_key,
    send_text,
)

#: fcitx5 の `KeyState::Alt`（Mod1）と同じ値。`sekka.cpp` がこれを libsekka の Alt の
#: ビットに変える。`dbus_helpers.CONTROL` と同じ扱いだが、Alt を使うのはこのファイル
#: だけなので共通ヘルパーは変えずにここに置く。
ALT = 1 << 3

#: fcitx5 の `KeyState::Shift`。Sekka は Shift を libsekka に渡さない（keysym に効いている）が、
#: 実際のクライアントと同じ state を送る。
SHIFT = 1 << 0

#: fcitx5 の `KeyState::Repeat`。Wayland のキーリピートの press に付く。
REPEAT = 1 << 31


def _コミット列(step) -> list:
    """drain_all の結果から CommitString のボディ列だけを取り出す。"""
    return [sig.body for sig in step.get("CommitString", [])]


def _転送列(step) -> list:
    """drain_all の結果から ForwardKey のボディ列だけを取り出す（無ければ空リスト）。"""
    return [sig.body for sig in step.get("ForwardKey", [])]


def _テキスト(segments) -> str:
    """`a(si)`（UpdateFormattedPreedit の body[0]）のテキスト部分を連結する。"""
    return "".join(text for text, _flag in segments)


# --- トレーサー: 空のときの `Alt+d` → 「d」を確定し転送しない（D-185 表の1行目） ---


@pytest.mark.e2e
def test_空のときのAlt印字キーはAltを外した文字を確定し転送しない(sekka_session):
    """D-185 表の1行目: preedit が空のときも Alt+印字キーを消費して確定する。

    未消費にするとアプリに Alt 付きのままキーが届くため。送るキーは keyval `d`・state Alt。
    """
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    assert process_key(conn, addr, KEYSYM["d"], state=ALT) is True, (
        "空のときも Alt+印字キーを消費するべき（D-185）"
    )

    step = drain_all(conn, queue, settle=0.1)
    assert _コミット列(step) == [("d",)], (
        f"Alt を外した小文字の「d」が1回で確定していない（D-185）: 実測 {_コミット列(step)}"
        "（「D」なら正規化後の大文字の keysym を確定している）"
    )
    assert _転送列(step) == [], (
        f"確定した文字と Alt 付きのキーが二重にアプリへ届いてはいけない（D-185）: {_転送列(step)}"
    )


# --- expansion: preedit に内容が残っている状態の `Alt+印字キー`（D-185 表の2〜4行目） ---


@pytest.mark.e2e
def test_ローマ字入力中のAlt印字キーはローマ字に連結して1回で確定する(sekka_session):
    """D-185 表の2行目: `Kanj` → `Alt+d` で「Kanjd」を1回で確定し、転送しない。

    ローマ字入力中の Alt 付きキーは今まで「ローマ字を確定してから Alt 付きのキーを
    転送」だった（D-03）。D-155 の二重出力を避けるため、1回の CommitString にまとめる。
    """
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    assert all(send_text(conn, addr, "Kanj")), "Kanj の全キーが handled=True であるべき"
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    assert process_key(conn, addr, KEYSYM["d"], state=ALT) is True

    step = drain_all(conn, queue, settle=0.1)
    assert _コミット列(step) == [("Kanjd",)], (
        f"ローマ字と Alt を外した文字が1回で確定していない（D-185）: 実測 {_コミット列(step)}"
    )
    assert _転送列(step) == [], (
        f"確定した文字列と Alt 付きのキーが二重に届いてはいけない（D-185）: {_転送列(step)}"
    )
    if "UpdateFormattedPreedit" in step:
        last = step["UpdateFormattedPreedit"][-1].body[0]
        assert _テキスト(last) == "", f"確定後の preedit は空のはず: 実測 {last}"


@pytest.mark.e2e
def test_確定表示中のAlt印字キーは確定語に連結して1回で確定する(sekka_session):
    """D-185 表の3行目: `Nihongo C-j`（確定表示）→ `Alt+d` で「日本語d」を1回で確定。

    D-12 の flush が語を確定し、Alt の分岐が文字を足す。転送はしない。
    """
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    assert all(send_text(conn, addr, "Nihongo")), "Nihongo の全キーが handled=True であるべき"
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    assert process_key(conn, addr, KEYSYM["d"], state=ALT) is True

    step = drain_all(conn, queue, settle=0.1)
    assert _コミット列(step) == [("日本語d",)], (
        f"確定語と Alt を外した文字が1回で確定していない（D-185）: 実測 {_コミット列(step)}"
    )
    assert _転送列(step) == [], (
        f"確定した文字列と Alt 付きのキーが二重に届いてはいけない（D-185）: {_転送列(step)}"
    )


@pytest.mark.e2e
@pytest.mark.parametrize(
    "keysym, ch",
    [
        pytest.param(KEYSYM["d"], "d", id="d"),
        pytest.param(KEYSYM["space"], " ", id="space"),
        pytest.param(KEYSYM["n"], "n", id="n"),
        pytest.param(KEYSYM["q"], "q", id="q"),
        pytest.param(KEYSYM["j"], "j", id="j"),
    ],
)
def test_候補ウインドウ中のAlt印字キーは選んでいる候補に連結して1回で確定する(
    sekka_session, keysym, ch
):
    """D-185 表の4行目と D-09 の表のキー: `Nihongo C-j C-j`（候補ウインドウ）→ `Alt+<key>`。

    Space・n・q・j は Alt なしなら D-09 の表（次候補・閉じる・次候補など）に当たるが、
    Alt が付けば `handle_selecting_key` は false を返し、`route_key` が候補を確定して
    `dispatch_input` へ回す。選んでいる候補にその文字が足されて1回で確定し、転送されず、
    候補ウインドウは閉じる。
    """
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    assert all(send_text(conn, addr, "Nihongo")), "Nihongo の全キーが handled=True であるべき"
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    sig = drain_until(conn, queue, "UpdateClientSideUI")
    candidates, cursor = candidates_from_client_side_ui(sig)
    assert candidates, "2回目の Ctrl-J で候補ウインドウが開くはず"
    selected = candidates[cursor]
    queue.clear()

    assert process_key(conn, addr, keysym, state=ALT) is True

    step = drain_all(conn, queue, settle=0.1)
    assert _コミット列(step) == [(selected + ch,)], (
        f"選んでいる候補（{selected}）と Alt を外した文字が1回で確定していない（D-185）: "
        f"実測 {_コミット列(step)}"
    )
    assert _転送列(step) == [], (
        f"確定した文字列と Alt 付きのキーが二重に届いてはいけない（D-185）: {_転送列(step)}"
    )
    if "UpdateClientSideUI" in step:
        after, _cursor = candidates_from_client_side_ui(step["UpdateClientSideUI"][-1])
        assert after == [], f"確定後は候補ウインドウが閉じるはず: 実測 {after}"


@pytest.mark.e2e
def test_Alt印字キーで確定した候補は学習される(sekka_session_factory, learning_dict_db):
    """D-185 / D-12: `Kanji C-j C-j C-n Alt+d` → 「幹事d」。続く `Kanji C-j` の第1候補は幹事。

    Alt の経路も D-12 の flush（学習の唯一の出口）を通るので、Alt を押して確定した候補も
    今までどおり学習される。
    """
    session = sekka_session_factory(dict_path=learning_dict_db)
    conn = session.conn
    addr = session.addr
    queue = session.queue

    assert all(send_text(conn, addr, "Kanji")), "Kanji の全キーが handled=True であるべき"
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    assert process_key(conn, addr, KEYSYM["n"], state=CONTROL) is True
    sig = drain_until(conn, queue, "UpdateClientSideUI")
    candidates, cursor = candidates_from_client_side_ui(sig)
    assert candidates[cursor] == "幹事", (
        f"C-n で選んでいる候補が幹事のはず: 実測 {candidates[cursor]}（候補列 {candidates}）"
    )
    queue.clear()

    assert process_key(conn, addr, KEYSYM["d"], state=ALT) is True
    step = drain_all(conn, queue, settle=0.1)
    assert _コミット列(step) == [("幹事d",)], (
        f"選んでいる候補と Alt を外した文字が1回で確定していない（D-185）: 実測 {_コミット列(step)}"
    )
    assert _転送列(step) == [], (
        f"確定した文字列と Alt 付きのキーが二重に届いてはいけない（D-185）: {_転送列(step)}"
    )
    queue.clear()

    assert all(send_text(conn, addr, "Kanji")), "Kanji の全キーが handled=True であるべき"
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step = drain_all(conn, queue, settle=0.1)
    assert "UpdateFormattedPreedit" in step, "Ctrl-J で preedit が更新されるはず"
    preedit = _テキスト(step["UpdateFormattedPreedit"][-1].body[0])
    assert preedit == "幹事", (
        f"Alt で確定した幹事が学習されて第1候補になるはず（D-12）: 実測 {preedit}"
    )


# --- D-186: Alt+Shift と数字・記号、キーリピート（印字キーの側の境界） ---


@pytest.mark.e2e
@pytest.mark.parametrize(
    "keysym, state, expected",
    [
        pytest.param(KEYSYM["D"], SHIFT | ALT, "D", id="AltShift_D"),
        pytest.param(KEYSYM[":"], SHIFT | ALT, ":", id="AltShift_colon"),
        pytest.param(KEYSYM["3"], ALT, "3", id="Alt_3"),
    ],
)
def test_AltShiftや数字のAlt印字キーはそのままの文字を確定する(
    sekka_session, keysym, state, expected
):
    """D-186: `Alt+Shift+d`（keyval `D`）は「D」、`Alt+Shift+;`（keyval `colon`）は「:」、
    `Alt+3` は「3」を、空の状態で1回確定し、転送しない。

    数字も `:` もローマ字の文字だが、Alt が付けばローマ字のバッファには入らない。
    Shift は keysym にすでに効いているので外さない（S1）。Alt 付きのまま転送もしない（S3）。
    """
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    assert process_key(conn, addr, keysym, state=state) is True, (
        f"空のときも Alt+印字キーを消費するべき（D-186）: keysym={keysym:#x} state={state:#x}"
    )

    step = drain_all(conn, queue, settle=0.1)
    assert _コミット列(step) == [(expected,)], (
        f"Shift を効かせた文字「{expected}」が1回で確定していない（D-186）: 実測 {_コミット列(step)}"
    )
    assert _転送列(step) == [], (
        f"確定した文字と Alt 付きのキーが二重にアプリへ届いてはいけない（D-186）: {_転送列(step)}"
    )


@pytest.mark.e2e
def test_Alt印字キーのキーリピートは押すたびに確定する(sekka_session):
    """D-189 の項目4の自動版: `Alt+j` の press を1回、続けて `Repeat` 付きで2回送る。

    どの press も「j」を1回ずつ確定し、転送しない。Repeat を見るのは fcitx5 の keyboard
    エンジンだけなので、Sekka にはそのまま届く。実機でのリピートの見え方は 11-05 の UAT。
    """
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    for label, state in [("1回目", ALT), ("リピート1", ALT | REPEAT), ("リピート2", ALT | REPEAT)]:
        assert process_key(conn, addr, KEYSYM["j"], state=state) is True, (
            f"{label}の Alt+j を消費するべき: state={state:#x}"
        )
        step = drain_all(conn, queue, settle=0.1)
        assert _コミット列(step) == [("j",)], (
            f"{label}で「j」が1回確定していない（D-189 項目4）: 実測 {_コミット列(step)}"
        )
        assert _転送列(step) == [], (
            f"{label}で ForwardKey が出てはいけない: {_転送列(step)}"
        )
        queue.clear()
