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

#: fcitx5 の `KeyState::Super`。`sekka.cpp` がこれを libsekka の Super のビットに変える。
SUPER = 1 << 6

#: 文字でないキーの X11 keysym（`dbus_helpers.KEYSYM` に無いもの）。
KEY_TAB = 0xFF09
KEY_RIGHT = 0xFF53
KEY_F1 = 0xFFBE


def _コミット列(step) -> list:
    """drain_all の結果から CommitString のボディ列だけを取り出す。"""
    return [sig.body for sig in step.get("CommitString", [])]


def _転送列(step) -> list:
    """drain_all の結果から ForwardKey のボディ列だけを取り出す（無ければ空リスト）。"""
    return [sig.body for sig in step.get("ForwardKey", [])]


def _テキスト(segments) -> str:
    """`a(si)`（UpdateFormattedPreedit の body[0]）のテキスト部分を連結する。"""
    return "".join(text for text, _flag in segments)


def _client_preedit(step):
    """UpdateFormattedPreedit があれば最後の body[0]（`a(si)` のセグメント列）、
    無ければ None を返す。"""
    signals = step.get("UpdateFormattedPreedit")
    if not signals:
        return None
    return signals[-1].body[0]


def _panel(step):
    """UpdateClientSideUI があれば最後の署名から
    `(_テキスト(body[0]), _テキスト(body[2]), candidates_from_client_side_ui(sig)[0])`
    を返し、無ければ None を返す。"""
    signals = step.get("UpdateClientSideUI")
    if not signals:
        return None
    sig = signals[-1]
    body = sig.body
    candidates, _selected = candidates_from_client_side_ui(sig)
    return (_テキスト(body[0]), _テキスト(body[2]), candidates)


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
def test_Alt印字キーで確定した候補は学習される(sekka_session_factory, fulldict_db):
    """D-185 / D-12: `Kanji C-j C-j C-n Alt+d` → 「X d」（X は2ページ目の先頭の候補）。
    続く `Kanji C-j` の第1候補は X。

    Alt の経路も D-12 の flush（学習の唯一の出口）を通るので、Alt を押して確定した候補も
    今までどおり学習される。M013: C-n は次のページの先頭へ移るので、第1候補以外を確定せずに
    選ぶために、候補が2ページ以上あるフル辞書の Kanji の2ページ目の先頭を使う。
    """
    session = sekka_session_factory(dict_path=fulldict_db)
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
    assert cursor == 0, f"C-n で次のページの先頭を選ぶはず: cursor={cursor}（候補列 {candidates}）"
    selected = candidates[cursor]
    assert selected != "漢字", f"2ページ目の先頭が第1候補と同じ: {candidates}"
    queue.clear()

    assert process_key(conn, addr, KEYSYM["d"], state=ALT) is True
    step = drain_all(conn, queue, settle=0.1)
    assert _コミット列(step) == [(selected + "d",)], (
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
    assert preedit == selected, (
        f"Alt で確定した{selected}が学習されて第1候補になるはず（D-12）: 実測 {preedit}"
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


# --- D-187: Alt＋文字でないキー（確定してから Alt 付きのまま転送、空なら未消費） ---

#: D-187 の6キー。id は ASCII。
_非文字キー = [
    pytest.param(KEYSYM["Return"], id="Enter"),
    pytest.param(KEYSYM["Escape"], id="Esc"),
    pytest.param(KEYSYM["BackSpace"], id="BackSpace"),
    pytest.param(KEY_TAB, id="Tab"),
    pytest.param(KEY_RIGHT, id="Right"),
    pytest.param(KEY_F1, id="F1"),
]


@pytest.mark.e2e
@pytest.mark.parametrize("keysym", _非文字キー)
def test_Altと文字でないキーは確定してからAlt付きのまま転送する(sekka_session, keysym):
    """D-187（N1）: `Kanj` → `Alt+<文字でないキー>` で「Kanj」を確定し、そのキーを Alt 付きのまま
    ちょうど1回転送する（ForwardKey の keysym がそのキー、states に Alt、isRelease は False）。

    Alt＋文字でないキーを捨てたり（N2）、制御文字をテキストにしたり（N3）しない。
    Alt を押したままの Enter は端末では `ESC CR` になるが、この代償は承知済みで E2E の対象外
    （D-162 から変わらない動き）。
    """
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    assert all(send_text(conn, addr, "Kanj")), "Kanj の全キーが handled=True であるべき"
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    assert process_key(conn, addr, keysym, state=ALT) is True, (
        f"preedit があれば Alt＋文字でないキーを消費して転送するべき（D-187）: keysym={keysym:#x}"
    )

    step = drain_all(conn, queue, settle=0.1)
    assert _コミット列(step) == [("Kanj",)], (
        f"ローマ字が確定していない（D-187）: 実測 {_コミット列(step)}"
    )
    forwards = _転送列(step)
    assert len(forwards) == 1, f"ForwardKey がちょうど1つのはず（D-187）: 実測 {forwards}"
    fwd_keysym, fwd_states, fwd_release = forwards[0]
    assert fwd_keysym == keysym, f"転送された keysym が違う: 実測 {fwd_keysym:#x}"
    assert fwd_states & ALT, f"Alt のビットが落ちている（D-187）: states={fwd_states:#x}"
    assert fwd_release is False, "転送するのは press のはず"


@pytest.mark.e2e
@pytest.mark.parametrize("keysym", _非文字キー)
def test_空のときのAltと文字でないキーは消費されない(sekka_session, keysym):
    """D-187: 空の状態の `Alt+<文字でないキー>` は未消費（handled=False）で、
    CommitString も ForwardKey も出ない。アプリへはそのまま届く。"""
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    assert process_key(conn, addr, keysym, state=ALT) is False, (
        f"空のときの Alt＋文字でないキーは未消費のはず（D-187）: keysym={keysym:#x}"
    )

    step = drain_all(conn, queue, settle=0.1)
    assert _コミット列(step) == [], f"確定が出てはいけない: {_コミット列(step)}"
    assert _転送列(step) == [], f"転送が出てはいけない（未消費でアプリへ届く）: {_転送列(step)}"


# --- D-188: Ctrl / Super が重なった Alt＋印字キーは Alt を外さない ---

_重なった修飾 = [
    pytest.param(CONTROL | ALT, id="CtrlAlt"),
    pytest.param(SUPER | ALT, id="SuperAlt"),
]


@pytest.mark.e2e
@pytest.mark.parametrize("state", _重なった修飾)
def test_CtrlやSuperが重なったAlt印字キーは確定してから修飾キー付きのまま転送する(
    sekka_session, state
):
    """D-188: `k` → `Ctrl+Alt+d` / `Super+Alt+d` で「k」を確定し、`d` を修飾キー付きのまま
    ちょうど1回転送する（states に Ctrl か Super と Alt の全ビットが残る）。Alt だけを
    外して確定・転送することはしない（D-184）。
    """
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    assert process_key(conn, addr, KEYSYM["k"]) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    assert process_key(conn, addr, KEYSYM["d"], state=state) is True, (
        f"preedit があれば消費して確定し転送するべき（D-188）: state={state:#x}"
    )

    step = drain_all(conn, queue, settle=0.1)
    assert _コミット列(step) == [("k",)], (
        f"ローマ字だけが確定するはず（d を足してはいけない、D-188）: 実測 {_コミット列(step)}"
    )
    forwards = _転送列(step)
    assert len(forwards) == 1, f"ForwardKey がちょうど1つのはず（D-188）: 実測 {forwards}"
    fwd_keysym, fwd_states, _release = forwards[0]
    assert fwd_keysym == KEYSYM["d"], f"転送された keysym が違う: 実測 {fwd_keysym:#x}"
    assert fwd_states & state == state, (
        f"修飾キーのビットが落ちている（D-188）: 期待 {state:#x} 実測 {fwd_states:#x}"
    )


@pytest.mark.e2e
@pytest.mark.parametrize("state", _重なった修飾)
def test_空のときのCtrlやSuperが重なったAlt印字キーは消費されない(sekka_session, state):
    """D-188: 空の状態の `Ctrl+Alt+d` / `Super+Alt+d` は未消費で、CommitString も ForwardKey も無い。"""
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    assert process_key(conn, addr, KEYSYM["d"], state=state) is False, (
        f"空のときの Ctrl/Super が重なった Alt＋キーは未消費のはず（D-188）: state={state:#x}"
    )

    step = drain_all(conn, queue, settle=0.1)
    assert _コミット列(step) == [], f"確定が出てはいけない: {_コミット列(step)}"
    assert _転送列(step) == [], f"転送が出てはいけない: {_転送列(step)}"


# --- キーを離したイベント（Claude's Discretion） ---


@pytest.mark.e2e
def test_消費したAlt印字キーを離したイベントは消費しない(sekka_session):
    """Claude's Discretion: 消費した `Alt+d` の press のあとの release は今までどおり未消費で、
    CommitString も ForwardKey も出さない。

    Sekka は Phase 1 から release を見ない。D-158 の記号の確定以来、消費した press の release
    は fcitx5 コアが仮想キーボードへ送っており、release 専用の処理は足さない（研究の結論）。
    Wayland で孤立した release がアプリの見た目に影響しないかは 11-05 の実機 UAT で確かめる。
    """
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    assert process_key(conn, addr, KEYSYM["d"], state=ALT) is True
    step = drain_all(conn, queue, settle=0.1)
    assert _コミット列(step) == [("d",)], f"press で「d」が確定するはず: 実測 {_コミット列(step)}"
    queue.clear()

    assert process_key(conn, addr, KEYSYM["d"], state=ALT, is_release=True) is False, (
        "消費した press の release は未消費のはず"
    )
    step = drain_all(conn, queue, settle=0.1)
    assert _コミット列(step) == [], f"release で確定が出てはいけない: {_コミット列(step)}"
    assert _転送列(step) == [], f"release で転送が出てはいけない: {_転送列(step)}"


# --- TEST-04: 単語登録との組み合わせ（登録中の Alt は何もしない、D-185 表の5行目 / D-177） ---


@pytest.mark.e2e
def test_登録中のAlt印字キーは何もせず登録した語の確定表示ではAltを外して連結する(
    sekka_session_factory, learning_dict_db
):
    """打鍵列: `N i h o n g o C-j C-r K a n j i C-j`、`Alt+d`・`Alt+Shift+d`・`Alt+Shift+;`・
    `Alt+3`、`C-j s Enter`、`N i h o n g o C-j`、`Alt+d`、`Alt+d`。

    D-185 表の5行目 / D-177: 登録中の Alt＋キーは単語欄にもアプリにも何も出さず、内側の確定表示
    も確定しない（続く C-j の候補列の先頭が「漢字」のまま）。続けて `s Enter`（M013: ラベルの
    `s` で2番目の「幹事」を単語に入れ、Enter で登録を終える）で「幹事」だけが
    確定して登録され（REG-03）、`Nihongo C-j` の preedit が幹事になる（REG-07）。そこで
    `Alt+d` → 「幹事d」（D-185 表の3行目）、登録が終わったあとの空の `Alt+d` → 「d」。
    TEST-04: 単語登録と Alt 素通しの両方の流れを1本でつなぐ。
    """
    session = sekka_session_factory(dict_path=learning_dict_db)
    conn = session.conn
    addr = session.addr
    queue = session.queue

    def 打つ(keysym, state=0):
        handled = process_key(conn, addr, keysym, state=state)
        step = drain_all(conn, queue, settle=0.1)
        queue.clear()
        return handled, step

    def 文字列を打つ(text):
        results = send_text(conn, addr, text)
        assert all(results), f"{text} の打鍵がすべて処理されませんでした: {results}"
        step = drain_all(conn, queue, settle=0.1)
        queue.clear()
        return step

    # (1) 登録に入る。
    文字列を打つ("Nihongo")
    handled, _step = 打つ(KEYSYM["j"], CONTROL)
    assert handled is True
    handled, step = 打つ(KEYSYM["r"], CONTROL)
    assert handled is True, "Ctrl-R で登録に入るはず"
    assert _コミット列(step) == [] and _転送列(step) == [], (
        f"登録に入っただけでは何も出ないはず: {_コミット列(step)} {_転送列(step)}"
    )

    # (2) 単語欄に「漢字」を確定表示で入れる。
    文字列を打つ("Kanji")
    handled, step = 打つ(KEYSYM["j"], CONTROL)
    assert handled is True
    panel = _panel(step)
    if panel is not None:
        assert panel[0] == "漢字", f"単語欄の確定表示が漢字のはず: 実測 {panel}"

    # (3) 登録中の Alt の4キーは何もしない（D-177 / D-185 表の5行目）。
    for keysym, state in [
        (KEYSYM["d"], ALT),
        (KEYSYM["D"], SHIFT | ALT),
        (KEYSYM[":"], SHIFT | ALT),
        (KEYSYM["3"], ALT),
    ]:
        handled, step = 打つ(keysym, state)
        label = f"keysym={keysym:#x} state={state:#x}"
        assert handled is True, f"登録中の Alt＋キーは消費するべき（D-177）: {label}"
        assert _コミット列(step) == [], (
            f"{label}: CommitString が出てはいけない（D-177）: {_コミット列(step)}"
        )
        assert _転送列(step) == [], (
            f"{label}: ForwardKey が出てはいけない（D-177）: {_転送列(step)}"
        )
        panel = _panel(step)
        if panel is not None:
            assert panel[0] == "漢字", f"{label}: 単語欄が漢字のままのはず: 実測 {panel}"

    # (4) 内側の確定表示が確定されずに残っている: C-j の候補列の先頭は漢字。ラベルの s で
    # 2番目の幹事を単語に入れる（M013）。
    handled, step = 打つ(KEYSYM["j"], CONTROL)
    assert handled is True
    panel = _panel(step)
    assert panel is not None, "C-j で候補ウインドウが開くはず"
    assert panel[2] and panel[2][0] == "漢字", (
        f"内側の確定表示が確定されず残っていれば候補列の先頭は漢字: 実測 {panel[2]}"
    )

    assert panel[2][1] == "幹事", f"2番目の候補が幹事のはず: 実測 {panel[2]}"
    handled, step = 打つ(KEYSYM["s"])
    assert handled is True
    assert _コミット列(step) == [] and _転送列(step) == [], (
        f"登録中のラベルのキーはアプリに何も出さないはず: {_コミット列(step)} {_転送列(step)}"
    )
    panel = _panel(step)
    if panel is not None:
        assert panel[0] == "幹事", f"ラベルの s で単語欄が幹事になるはず: 実測 {panel}"

    # (5) Enter で「幹事」だけが確定して登録される（REG-03）。
    handled, step = 打つ(KEYSYM["Return"])
    assert handled is True
    assert _コミット列(step) == [("幹事",)], (
        f"登録の確定で「幹事」だけが CommitString に出るはず（REG-03）: 実測 {_コミット列(step)}"
    )
    assert _転送列(step) == [], f"ForwardKey が出てはいけない: {_転送列(step)}"

    # (6) 登録した語が次の変換の第1候補になる（REG-07）。
    文字列を打つ("Nihongo")
    handled, step = 打つ(KEYSYM["j"], CONTROL)
    assert handled is True
    preedit = _client_preedit(step)
    assert preedit is not None, "Ctrl-J で preedit が更新されるはず"
    assert _テキスト(preedit) == "幹事", (
        f"登録した幹事が第1候補になるはず（REG-07）: 実測 {_テキスト(preedit)}"
    )

    # (7) 登録した語の確定表示で Alt+d → 「幹事d」（D-185 表の3行目）。
    handled, step = 打つ(KEYSYM["d"], ALT)
    assert handled is True
    assert _コミット列(step) == [("幹事d",)], (
        f"確定した語と Alt を外した文字が1回で確定していない（D-185）: 実測 {_コミット列(step)}"
    )
    assert _転送列(step) == [], f"ForwardKey が出てはいけない: {_転送列(step)}"

    # (8) 登録が終わったあと、空の Alt+d も素通しで「d」。
    handled, step = 打つ(KEYSYM["d"], ALT)
    assert handled is True
    assert _コミット列(step) == [("d",)], (
        f"登録後の空の Alt+d は「d」を確定するはず（D-185）: 実測 {_コミット列(step)}"
    )
    assert _転送列(step) == [], f"ForwardKey が出てはいけない: {_転送列(step)}"
