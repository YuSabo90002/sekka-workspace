"""印字できるキー（記号全般とスペース）を確定と同時に連結して確定するE2Eテスト
（D-158 / COMMIT-01）。

このファイルが固定するのは隔離DBus上のSekka側の出力（何をCommitStringしたか、
ForwardKeyを出したか）だけである。Wayland実機での確認は09-04の手動UATが受け持ち、
ここが緑であることを実機で直った根拠にはしない（D-157）。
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

# dbus_helpers.KEYSYM に無いキーシンボル。X11 keysym は印字可能ASCII域で
# code point と一致する（dbus_helpers.py の KEYSYM 定義と同じ前提）。
KEY_PLUS = 0x2B
KEY_PARENLEFT = 0x28


def _コミット列(step) -> list:
    """drain_all の結果から CommitString のボディ列だけを取り出す。"""
    return [sig.body for sig in step.get("CommitString", [])]


# --- トレーサー: `C t r l +` → 「Ctrl+」を1回で確定・転送なし（COMMIT-01） -----


@pytest.mark.e2e
def test_ローマ字入力中の記号キーはローマ字に連結して1回で確定し転送しない(sekka_session):
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    assert all(send_text(conn, addr, "Ctrl")), "Ctrl の全キーが handled=True であるべき"
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    assert process_key(conn, addr, KEY_PLUS) is True

    step = drain_all(conn, queue, settle=0.1)
    assert _コミット列(step) == [("Ctrl+",)], (
        f"「Ctrl+」が1回で確定していない（D-158）: 実測 {_コミット列(step)}"
    )
    assert "ForwardKey" not in step, (
        f"+ が転送されてはいけない（D-158）: {step.get('ForwardKey')}"
    )
    if "UpdateFormattedPreedit" in step:
        assert step["UpdateFormattedPreedit"][-1].body[0] == []
