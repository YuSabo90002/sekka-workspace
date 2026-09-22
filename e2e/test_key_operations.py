"""選び直しモードのキーマップ（D-09）を固定するE2Eテスト。

02-CONTEXT.md D-47/D-48のとおり、判定は「アプリに実際に届いた文字列」＝
`CommitString`の中身と`ForwardKey`の有無で行う。候補の具体的な文字列は
`candidates_from_client_side_ui`で取り出した候補列のindexを介して検証し、
候補列全件のハードコードはしない（D-49の粒度）。

選び直しモードへは常に `Nihongo` → Ctrl-J（確定表示状態）→ 再Ctrl-J で入る。
`begin_reselect`は選択インデックスを進めないため（libsekka/src/context.rs）、
入場直後のcursorは常に0（第1候補=日本語）である。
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


# --- 共通ヘルパー ---------------------------------------------------------


def _enter_selecting_mode(conn, addr, queue, romaji="Nihongo"):
    """ローマ字入力 → Ctrl-J（確定表示状態）→ 再Ctrl-Jで選び直しモードへ入る
    （D-06/D-09）。候補列と選択位置（常に0）を返し、キューはクリア済みにする。
    """
    assert all(send_text(conn, addr, romaji)), f"{romaji} の全キーが handled=True であるべき"
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    sig = drain_until(conn, queue, "UpdateClientSideUI")
    candidates, cursor = candidates_from_client_side_ui(sig)
    queue.clear()
    return candidates, cursor


def _enter_committed_display(conn, addr, queue, romaji="Nihongo", expected_preedit="日本語"):
    """ローマ字入力 → Ctrl-Jで確定表示状態に入る（D-47）。

    入場直後にD-48条件1（候補0件）とCtrl-J直後のCommitString不在（遅延コミット）
    を検証してからキューをクリアする。
    """
    assert all(send_text(conn, addr, romaji)), f"{romaji} の全キーが handled=True であるべき"
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True

    step = drain_all(conn, queue, settle=0.1)
    assert step["UpdateFormattedPreedit"][-1].body[0] == [(expected_preedit, 0)], (
        "Ctrl-J直後のプリエディットが期待値と不一致"
    )
    assert "CommitString" not in step, "Ctrl-J直後にCommitStringが出てはいけない（D-47、遅延コミット）"
    candidates, _cursor = candidates_from_client_side_ui(step["UpdateClientSideUI"][-1])
    assert candidates == [], f"確定表示状態で候補が出ている（D-48）: {candidates}"
    queue.clear()


# --- A. 候補移動（3本） -----------------------------------------------------

NEXT_CANDIDATE_KEYS = [
    pytest.param("j", CONTROL, id="Ctrl-J"),
    pytest.param("n", CONTROL, id="Ctrl-N"),
    pytest.param("space", 0, id="Space"),
]


@pytest.mark.e2e
@pytest.mark.parametrize("key_name, mod", NEXT_CANDIDATE_KEYS)
def test_選び直しモードで次候補キーが選択位置を1つ進める(sekka_session, key_name, mod):
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    # Arrange: 選び直しモードへ入る（D-06）。begin_reselectは選択位置を
    # 進めないので、入場直後のcursorは常に0（D-09読み下し）。
    candidates, cursor = _enter_selecting_mode(conn, addr, queue)
    assert cursor == 0

    # Act: 次候補キー（Ctrl-J / Ctrl-N / Space のいずれか）。
    assert process_key(conn, addr, KEYSYM[key_name], state=mod) is True

    # Assert: 選択位置が1つ進み、プリエディットが候補列の該当indexの
    # 文字列と一致する（D-49: ハードコードした候補列ではなくindexで書く）。
    step = drain_all(conn, queue, settle=0.1)
    new_candidates, new_cursor = candidates_from_client_side_ui(step["UpdateClientSideUI"][-1])
    assert new_candidates == candidates, "候補列自体は変わらないはず"
    assert new_cursor == cursor + 1, f"{key_name}: 選択位置が1つ進んでいない"
    assert step["UpdateFormattedPreedit"][-1].body[0] == [(candidates[new_cursor], 0)]


@pytest.mark.e2e
def test_選び直しモードでCtrl_Pが選択位置を1つ戻す(sekka_session):
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    # Arrange: 選び直しモードへ入り、次候補で1つ進めておく。
    candidates, cursor = _enter_selecting_mode(conn, addr, queue)
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step1 = drain_all(conn, queue, settle=0.1)
    _, advanced_cursor = candidates_from_client_side_ui(step1["UpdateClientSideUI"][-1])
    assert advanced_cursor == cursor + 1
    queue.clear()

    # Act: 前候補 = Ctrl-P。
    assert process_key(conn, addr, KEYSYM["p"], state=CONTROL) is True

    # Assert: 選択位置とプリエディットが元（cursor）に戻る。
    step2 = drain_all(conn, queue, settle=0.1)
    back_candidates, back_cursor = candidates_from_client_side_ui(step2["UpdateClientSideUI"][-1])
    assert back_cursor == cursor, "Ctrl-Pで選択位置が1つ戻っていない"
    assert step2["UpdateFormattedPreedit"][-1].body[0] == [(back_candidates[back_cursor], 0)]


# --- B. 確定と取消（3本） ---------------------------------------------------

CONFIRM_KEYS = [
    pytest.param("Return", 0, id="Enter"),
    pytest.param("m", CONTROL, id="Ctrl-M"),
]


@pytest.mark.e2e
@pytest.mark.parametrize("key_name, mod", CONFIRM_KEYS)
def test_選び直しモードの確定キーが候補を確定表示状態へ戻す(sekka_session, key_name, mod):
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    # Arrange: 選び直しモードへ入り、次候補へ1つ進める。
    candidates, cursor = _enter_selecting_mode(conn, addr, queue)
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step1 = drain_all(conn, queue, settle=0.1)
    _, advanced_cursor = candidates_from_client_side_ui(step1["UpdateClientSideUI"][-1])
    selected_text = candidates[advanced_cursor]
    queue.clear()

    # Act: 確定キー（Enter / Ctrl-M）。
    assert process_key(conn, addr, KEYSYM[key_name], state=mod) is True

    # Assert: プリエディットが選んだ候補のまま確定表示状態へ戻る。この時点で
    # CommitStringもForwardKey（改行）も出ない（01.3-UAT 4b の本家準拠挙動）。
    step2 = drain_all(conn, queue, settle=0.1)
    assert "CommitString" not in step2, f"{key_name}: 確定キーでCommitStringが即座に出てはいけない"
    assert "ForwardKey" not in step2, f"{key_name}: 確定キーでForwardKey（改行）が出てはいけない"
    assert step2["UpdateFormattedPreedit"][-1].body[0] == [(selected_text, 0)]
    candidates2, _cursor2 = candidates_from_client_side_ui(step2["UpdateClientSideUI"][-1])
    assert candidates2 == [], "確定後は候補ウィンドウが出ないはず（D-48）"
    queue.clear()

    # Act 2: 続けて1キー（d）を送ると選んだ候補がCommitStringとして届く。
    assert process_key(conn, addr, KEYSYM["d"]) is True
    step3 = drain_all(conn, queue, settle=0.1)
    assert step3["CommitString"][-1].body == (selected_text,), (
        f"{key_name}: 続く1キーで選んだ候補がコミットされていない"
    )


CANCEL_KEYS = [
    pytest.param("g", CONTROL, id="Ctrl-G"),
    pytest.param("q", 0, id="q"),
    pytest.param("Escape", 0, id="Esc"),
]


@pytest.mark.e2e
@pytest.mark.parametrize("key_name, mod", CANCEL_KEYS)
def test_選び直しモードの取消キーが元の第1候補に戻す(sekka_session, key_name, mod):
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    # Arrange: 選び直しモードへ入り（第1候補=candidates[cursor]を記録）、
    # 次候補へ1つ進めておく。
    candidates, cursor = _enter_selecting_mode(conn, addr, queue)
    first_candidate = candidates[cursor]
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    # Act: 取消キー（Ctrl-G / q / Esc のいずれか）。
    assert process_key(conn, addr, KEYSYM[key_name], state=mod) is True

    # Assert: プリエディットが元の第1候補に戻る。削除も再コミットも起きない
    # （CommitString/DeleteSurroundingTextはいずれも届かない）。
    step = drain_all(conn, queue, settle=0.1)
    assert "CommitString" not in step, f"{key_name}: 取消でCommitStringが出てはいけない"
    assert "DeleteSurroundingText" not in step, (
        f"{key_name}: 取消でDeleteSurroundingTextが出てはいけない（削除は起きない）"
    )
    assert step["UpdateFormattedPreedit"][-1].body[0] == [(first_candidate, 0)], (
        f"{key_name}: プリエディットが元の第1候補に戻っていない"
    )


# --- C. 直接切替（1本、parametrizeで6キー） ---------------------------------

DIRECT_SWITCH_CASES = [
    pytest.param("a", CONTROL, "日本語", id="Ctrl-A_漢字"),
    pytest.param("u", CONTROL, "にほんご", id="Ctrl-U_ひらがな"),
    pytest.param("i", CONTROL, "ニホンゴ", id="Ctrl-I_カタカナ"),
    pytest.param("k", CONTROL, "ニホンゴ", id="Ctrl-K_カタカナ"),
    pytest.param("l", CONTROL, "Nihongo", id="Ctrl-L_半角英字"),
    pytest.param("e", CONTROL, "Ｎｉｈｏｎｇｏ", id="Ctrl-E_全角英字"),
]


@pytest.mark.e2e
@pytest.mark.parametrize("key_name, mod, expected_preedit", DIRECT_SWITCH_CASES)
def test_選び直しモードの直接切替キーが対応する種別の候補へ切り替える(
    sekka_session, key_name, mod, expected_preedit
):
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    # Arrange: 選び直しモードへ入る。
    _enter_selecting_mode(conn, addr, queue)

    # Act: 直接切替キー。
    assert process_key(conn, addr, KEYSYM[key_name], state=mod) is True

    # Assert: プリエディットがその種別の文字列になる。
    step = drain_all(conn, queue, settle=0.1)
    assert step["UpdateFormattedPreedit"][-1].body[0] == [(expected_preedit, 0)], (
        f"{key_name}: 直接切替の結果が期待値と不一致"
    )


# --- D. その他のキーと「確定直後のみ」（2本） -------------------------------


@pytest.mark.e2e
def test_選び直しモードでその他のキーは選択中の候補を確定してから新しい入力になる(sekka_session):
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    # Arrange: 選び直しモードへ入り、次候補へ1つ進める。
    candidates, cursor = _enter_selecting_mode(conn, addr, queue)
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step1 = drain_all(conn, queue, settle=0.1)
    _, advanced_cursor = candidates_from_client_side_ui(step1["UpdateClientSideUI"][-1])
    selected_text = candidates[advanced_cursor]
    queue.clear()

    # Act: その他のキー（D-09のキー表に無い文字キー、例 d）。
    assert process_key(conn, addr, KEYSYM["d"]) is True

    # Assert: 選択中の候補がCommitStringとして届き、ForwardKeyは出ず、
    # dが新しいローマ字入力の1文字目になる。
    step2 = drain_all(conn, queue, settle=0.1)
    assert step2["CommitString"][-1].body == (selected_text,)
    assert "ForwardKey" not in step2, "その他のキー（文字キー）はForwardKeyされない"
    assert step2["UpdateFormattedPreedit"][-1].body[0] == [("d", 0)]


@pytest.mark.e2e
def test_確定発火後の再Ctrl_Jは直前語の選び直しを始めない(sekka_session):
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    # Arrange: 確定表示状態に入る。
    _enter_committed_display(conn, addr, queue)

    # Act 1: 非文字キー（Enter）でコミットを発火させる。ローマ字バッファは
    # 空のまま残るので、続くCtrl-Jは「選び直し」にも「新規変換」にも
    # 入る条件（last_commit / romaji_buffer 非空）を満たさない。
    assert process_key(conn, addr, KEYSYM["Return"]) is True
    step1 = drain_all(conn, queue, settle=0.1)
    assert step1["CommitString"][-1].body == ("日本語",)
    queue.clear()

    # Act 2 / Assert: 再度Ctrl-Jを押しても、直前に確定した語の選び直しは
    # 始まらない（01.1 D-06）。消費されず（unconsumed）、候補ウィンドウも
    # 一切出ない。
    consumed = process_key(conn, addr, KEYSYM["j"], state=CONTROL)
    assert consumed is False, "確定発火後の再Ctrl-Jは消費されないはず（01.1 D-06）"
    step2 = drain_all(conn, queue, settle=0.1)
    assert "UpdateClientSideUI" not in step2, "候補ウィンドウが出てはいけない（01.1 D-06）"
