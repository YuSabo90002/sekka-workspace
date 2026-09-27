"""変換後のBackSpaceを「元のローマ字に戻して1文字削る」に統一するE2Eテスト
（D-160 / D-161 / COMMIT-03）。

D-160: 確定表示中のBackSpaceは、その語を変換する前のローマ字を preedit
（ローマ字バッファ）に戻し、末尾1文字を削る。確定しない（CommitStringが出ない）、
アプリへ何も送らない（ForwardKeyが出ない）。

D-161: 候補ウインドウ表示中（選び直し中）のBackSpaceも同じ規則に揃える。ウインドウ
を閉じ、元のローマ字に戻して末尾1文字を削る。選び直しの取り消し（Esc/q/Ctrl-G）は
これまでどおり別の意味を持つ（このファイルでは固定しない、test_key_operations.py
が担当）。

このファイルが固定するのは隔離DBus上のSekka側の出力（何をCommitStringしたか、
ForwardKeyを出したか、UpdateClientSideUIの候補列がどうなったか）だけである。
Wayland実機での確認は09-04の手動UATが受け持ち、ここが緑であることを実機で直った
根拠にはしない（D-157）。
"""

import pytest

from dbus_helpers import (
    CONTROL,
    KEYSYM,
    candidates_from_client_side_ui,
    drain_all,
    process_key,
    send_text,
)


def _コミット列(step) -> list:
    """drain_all の結果から CommitString のボディ列だけを取り出す。"""
    return [sig.body for sig in step.get("CommitString", [])]


def _preedit(step):
    """drain_all の結果から UpdateFormattedPreedit の最後の body[0] を取り出す。"""
    return step["UpdateFormattedPreedit"][-1].body[0]


@pytest.mark.e2e
def test_確定表示状態のBackSpaceはローマ字に戻って1文字削り何も送らない(sekka_session):
    """打鍵列: `N i h o n g o Ctrl-J BackSpace o Ctrl-J Return`（D-160/D-162）。

    Ctrl-Jで確定表示（「日本語」）に入った直後のBackSpaceは、確定せず、元の
    ローマ字「Nihongo」から1文字削った「Nihong」をpreeditへ戻す。続けて `o` を
    打ち直してCtrl-Jすれば普通に「日本語」へ変換できる（読みの打ち間違いを直す
    経路、CONTEXT.md D-160）。そのあとのEnterは普通に確定＋転送する（D-162）。
    """
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    assert all(send_text(conn, addr, "Nihongo")), "Nihongo の全キーが handled=True であるべき"
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step = drain_all(conn, queue, settle=0.1)
    assert _preedit(step) == [("日本語", 0)]
    assert "CommitString" not in step
    queue.clear()

    assert process_key(conn, addr, KEYSYM["BackSpace"]) is True
    step = drain_all(conn, queue, settle=0.1)
    assert "CommitString" not in step, (
        f"BackSpaceで確定してはいけない（D-160）: {step.get('CommitString')}"
    )
    assert "ForwardKey" not in step, (
        f"BackSpaceが転送されてはいけない（D-160）: {step.get('ForwardKey')}"
    )
    assert _preedit(step) == [("Nihong", 0)], (
        f"元のローマ字に戻って1文字削られていない（D-160）: 実測 {_preedit(step)}"
    )
    queue.clear()

    assert process_key(conn, addr, KEYSYM["o"]) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step = drain_all(conn, queue, settle=0.1)
    assert "CommitString" not in step, "打ち直し後のCtrl-Jで確定してはいけない（遅延コミット）"
    assert _preedit(step) == [("日本語", 0)], (
        f"打ち直し後の変換結果が「日本語」でない: 実測 {_preedit(step)}"
    )
    queue.clear()

    assert process_key(conn, addr, KEYSYM["Return"]) is True
    step = drain_all(conn, queue, settle=0.1)
    assert _コミット列(step) == [("日本語",)], (
        f"Enterで「日本語」が1回で確定していない（D-162）: 実測 {_コミット列(step)}"
    )
    assert "ForwardKey" in step, "確定後のEnterは転送されるはず（D-162）"


@pytest.mark.e2e
def test_選び直し中のBackSpaceはウインドウを閉じてローマ字に戻り何も送らない(sekka_session):
    """打鍵列: `N i h o n g o Ctrl-J Ctrl-J BackSpace o Ctrl-J`（D-161）。

    選び直しモード（候補ウインドウ表示中）のBackSpaceは、ウインドウを閉じ、元の
    ローマ字「Nihongo」から1文字削った「Nihong」に戻す。確定も転送もしない。
    """
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    assert all(send_text(conn, addr, "Nihongo")), "Nihongo の全キーが handled=True であるべき"
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step = drain_all(conn, queue, settle=0.1)
    assert "UpdateClientSideUI" in step, "選び直しモードで候補ウインドウが出るはず"
    candidates, _cursor = candidates_from_client_side_ui(step["UpdateClientSideUI"][-1])
    assert len(candidates) >= 1
    queue.clear()

    assert process_key(conn, addr, KEYSYM["BackSpace"]) is True
    step = drain_all(conn, queue, settle=0.1)
    assert "CommitString" not in step, (
        f"BackSpaceで確定してはいけない（D-161）: {step.get('CommitString')}"
    )
    assert "ForwardKey" not in step, (
        f"BackSpaceが転送されてはいけない（D-161）: {step.get('ForwardKey')}"
    )
    assert "UpdateClientSideUI" in step, "候補ウインドウが閉じたことをUpdateClientSideUIで示すはず"
    candidates2, _cursor2 = candidates_from_client_side_ui(step["UpdateClientSideUI"][-1])
    assert candidates2 == [], f"候補ウインドウが閉じていない（D-161）: {candidates2}"
    assert _preedit(step) == [("Nihong", 0)], (
        f"元のローマ字に戻って1文字削られていない（D-161）: 実測 {_preedit(step)}"
    )
    queue.clear()

    assert process_key(conn, addr, KEYSYM["o"]) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step = drain_all(conn, queue, settle=0.1)
    assert _preedit(step) == [("日本語", 0)], (
        f"打ち直し後の変換結果が「日本語」でない: 実測 {_preedit(step)}"
    )


@pytest.mark.e2e
def test_選び直しで確定表示にした語のBackSpaceも元のローマ字に戻る(sekka_session):
    """打鍵列: `N i h o n g o Ctrl-J Ctrl-J Ctrl-N Return BackSpace`（D-160/D-161）。

    選び直しでCtrl-Nにより2番目の候補（にほんご）へ移動し、Enterで確定表示に
    戻した語のBackSpaceも、選び直しに入る前と同じ元のローマ字「Nihongo」に戻る
    （`LastCommit.raw_romaji`をconfirmが引き継ぐ、D-160）。
    """
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    assert all(send_text(conn, addr, "Nihongo")), "Nihongo の全キーが handled=True であるべき"
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    assert process_key(conn, addr, KEYSYM["n"], state=CONTROL) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    assert process_key(conn, addr, KEYSYM["Return"]) is True
    step = drain_all(conn, queue, settle=0.1)
    assert "CommitString" not in step, "選び直しのEnterは確定表示に戻るだけで確定しない（revised D-08）"
    queue.clear()

    assert process_key(conn, addr, KEYSYM["BackSpace"]) is True
    step = drain_all(conn, queue, settle=0.1)
    assert "CommitString" not in step, (
        f"BackSpaceで確定してはいけない（D-160）: {step.get('CommitString')}"
    )
    assert "ForwardKey" not in step, (
        f"BackSpaceが転送されてはいけない（D-160）: {step.get('ForwardKey')}"
    )
    assert _preedit(step) == [("Nihong", 0)], (
        f"選び直しで確定表示にした語のBackSpaceが元のローマ字に戻っていない（D-160）: "
        f"実測 {_preedit(step)}"
    )


@pytest.mark.e2e
def test_変換後のBackSpaceを押し続けるとローマ字を削り切ったあとはアプリへ届く(sekka_session):
    """打鍵列: `k a Ctrl-J BackSpace BackSpace BackSpace`（D-160）。

    確定表示中にBackSpaceを押し続けると、ローマ字を削り切ったあとのBackSpaceは
    未消費になり（`ProcessKeyEvent`がFalse）、普通のBackSpaceとしてアプリへ届く。
    それまでの全ステップでCommitStringもForwardKeyも出ない。
    """
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    assert all(send_text(conn, addr, "ka")), "ka の全キーが handled=True であるべき"
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step = drain_all(conn, queue, settle=0.1)
    assert "CommitString" not in step
    queue.clear()

    assert process_key(conn, addr, KEYSYM["BackSpace"]) is True
    step = drain_all(conn, queue, settle=0.1)
    assert "CommitString" not in step
    assert "ForwardKey" not in step
    assert _preedit(step) == [("k", 0)], f"実測 {_preedit(step)}"
    queue.clear()

    assert process_key(conn, addr, KEYSYM["BackSpace"]) is True
    step = drain_all(conn, queue, settle=0.1)
    assert "CommitString" not in step
    assert "ForwardKey" not in step
    if "UpdateFormattedPreedit" in step:
        assert _preedit(step) == [], f"実測 {_preedit(step)}"
    queue.clear()

    assert process_key(conn, addr, KEYSYM["BackSpace"]) is False, (
        "ローマ字を削り切ったあとのBackSpaceは未消費でアプリへ届くはず（D-160）"
    )
    step = drain_all(conn, queue, settle=0.1)
    assert "CommitString" not in step
    assert "ForwardKey" not in step
