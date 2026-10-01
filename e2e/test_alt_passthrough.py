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

from dbus_helpers import KEYSYM, drain_all, process_key

#: fcitx5 の `KeyState::Alt`（Mod1）と同じ値。`sekka.cpp` がこれを libsekka の Alt の
#: ビットに変える。`dbus_helpers.CONTROL` と同じ扱いだが、Alt を使うのはこのファイル
#: だけなので共通ヘルパーは変えずにここに置く。
ALT = 1 << 3


def _コミット列(step) -> list:
    """drain_all の結果から CommitString のボディ列だけを取り出す。"""
    return [sig.body for sig in step.get("CommitString", [])]


def _転送列(step) -> list:
    """drain_all の結果から ForwardKey のボディ列だけを取り出す（無ければ空リスト）。"""
    return [sig.body for sig in step.get("ForwardKey", [])]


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
