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


# --- Task 3: 確定表示中・選び直し中・確定するものが無いとき（D-158/D-165） ------


@pytest.mark.e2e
def test_確定表示状態の記号キーは確定語に連結して1回で確定し転送しない(sekka_session):
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    assert all(send_text(conn, addr, "Nihongo")), "Nihongo の全キーが handled=True であるべき"
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    assert process_key(conn, addr, KEY_PARENLEFT) is True

    step = drain_all(conn, queue, settle=0.1)
    assert _コミット列(step) == [("日本語(",)], (
        f"「日本語(」が1回で確定していない（D-158）: 実測 {_コミット列(step)}"
    )
    assert "ForwardKey" not in step, (
        f"( が転送されてはいけない（D-158）: {step.get('ForwardKey')}"
    )


@pytest.mark.e2e
def test_確定表示状態のSpaceは確定語に連結して1回で確定し転送しない(sekka_session):
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    assert all(send_text(conn, addr, "Nihongo")), "Nihongo の全キーが handled=True であるべき"
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    assert process_key(conn, addr, KEYSYM["space"]) is True

    step = drain_all(conn, queue, settle=0.1)
    assert _コミット列(step) == [("日本語 ",)], (
        f"「日本語 」が1回で確定していない（D-158）: 実測 {_コミット列(step)}"
    )
    assert "ForwardKey" not in step, (
        f"Space が転送されてはいけない（D-158）: {step.get('ForwardKey')}"
    )


@pytest.mark.e2e
def test_選び直し中の記号キーは選択中の候補を確定して連結し転送しない(sekka_session):
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    assert all(send_text(conn, addr, "Nihongo")), "Nihongo の全キーが handled=True であるべき"
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    # 再度Ctrl-Jで選び直しモードへ入る。cursor 0の候補（控える）へ`(`を連結する。
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    sig = drain_until(conn, queue, "UpdateClientSideUI")
    candidates, cursor = candidates_from_client_side_ui(sig)
    selected = candidates[cursor]
    queue.clear()

    assert process_key(conn, addr, KEY_PARENLEFT) is True

    step = drain_all(conn, queue, settle=0.1)
    expected = selected + "("
    assert _コミット列(step) == [(expected,)], (
        f"選択中の候補への連結が1回で確定していない（D-158）: 実測 {_コミット列(step)}"
    )
    assert "ForwardKey" not in step, (
        f"( が転送されてはいけない（D-158）: {step.get('ForwardKey')}"
    )
    if "UpdateClientSideUI" in step:
        candidates2, _cursor2 = candidates_from_client_side_ui(step["UpdateClientSideUI"][-1])
        assert candidates2 == [], "選び直し確定後は候補ウインドウが閉じるはず"


@pytest.mark.e2e
def test_確定するものが無いときの記号キーは消費されずアプリへ届く(sekka_session):
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    assert process_key(conn, addr, KEY_PLUS) is False

    step = drain_all(conn, queue, settle=0.1)
    assert "CommitString" not in step, (
        f"確定するものが無いのにCommitStringが出た: {step.get('CommitString')}"
    )
    assert "ForwardKey" not in step, (
        f"確定するものが無いのにForwardKeyが出た: {step.get('ForwardKey')}"
    )
