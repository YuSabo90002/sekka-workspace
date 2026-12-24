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

# dbus_helpers.KEYSYM に無いキーシンボル（02-05-PLAN.md Flagged assumptions）。
KEY_TAB = 0xFF09
KEY_RIGHT = 0xFF53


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


def _assert_common_invariants(step):
    """D-48: 全テスト共通の不変条件を1箇所で確認する。

    - 確定表示状態（候補ウィンドウが出る場合）の候補は常に0件
    - `DeleteSurroundingText` は一度も届かない（01.2 D-18で撤去済み）
    """
    assert "DeleteSurroundingText" not in step, (
        f"DeleteSurroundingTextが届いた（01.2 D-18への退行）: {step.get('DeleteSurroundingText')}"
    )
    if "UpdateClientSideUI" in step:
        candidates, _cursor = candidates_from_client_side_ui(step["UpdateClientSideUI"][-1])
        assert candidates == [], f"確定表示状態で候補ウィンドウが出ている: {candidates}"


def _enter_committed_display(conn, addr, queue, romaji="Nihongo", expected_preedit="日本語"):
    """ローマ字入力 → Ctrl-Jで確定表示状態に入る（D-47）。

    入場直後にD-48の共通不変条件（候補0件・DeleteSurroundingText不到着）を
    検証してからキューをクリアする。
    """
    assert all(send_text(conn, addr, romaji)), f"{romaji} の全キーが handled=True であるべき"
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True

    step = drain_all(conn, queue, settle=0.1)
    assert step["UpdateFormattedPreedit"][-1].body[0] == [(expected_preedit, 0)], (
        "Ctrl-J直後のプリエディットが期待値と不一致"
    )
    assert "CommitString" not in step, "Ctrl-J直後にCommitStringが出てはいけない（D-47、遅延コミット）"
    _assert_common_invariants(step)
    queue.clear()


# --- A. ページ送り（3本） ---------------------------------------------------

# M008: Space は次候補のキーでなくなった（選んでいる候補に空白を付けて確定する）。
# その挙動は `e2e/test_staged_kana_switch.py` が固定する。
# M013: 選び直し中の Ctrl-J・Ctrl-N は次のページ、Ctrl-P は前のページの先頭へ移る
# （1つずつの移動ではなくなった）。ミニ辞書の Nihongo の候補は1ページ（7件以下）に
# 収まるので、ここでは「1ページだけのときは同じページの先頭を選ぶ」（M013 の E1）を
# 確かめる。複数ページの送りは `e2e/test_candidate_paging.py` が固定する。
NEXT_CANDIDATE_KEYS = [
    pytest.param("j", CONTROL, id="Ctrl-J"),
    pytest.param("n", CONTROL, id="Ctrl-N"),
]


@pytest.mark.e2e
@pytest.mark.parametrize("key_name, mod", NEXT_CANDIDATE_KEYS)
def test_選び直しモードで次ページキーは1ページだけなら同じページの先頭を選ぶ(sekka_session, key_name, mod):
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    # Arrange: 選び直しモードへ入る（D-06）。入場直後のcursorは常に0。
    candidates, cursor = _enter_selecting_mode(conn, addr, queue)
    assert cursor == 0
    assert 2 <= len(candidates) <= 7, f"1ページに収まる候補を前提にしている: {candidates}"

    # Act: 次ページキー（Ctrl-J / Ctrl-N のいずれか）。
    assert process_key(conn, addr, KEYSYM[key_name], state=mod) is True

    # Assert: 同じページの先頭を選んだまま。何も確定・転送しない。
    step = drain_all(conn, queue, settle=0.1)
    new_candidates, new_cursor = candidates_from_client_side_ui(step["UpdateClientSideUI"][-1])
    assert new_candidates == candidates, "候補列自体は変わらないはず"
    assert new_cursor == 0, f"{key_name}: 1ページだけなのに先頭以外を選んだ"
    assert step["UpdateFormattedPreedit"][-1].body[0] == [(candidates[0], 0)]
    assert "CommitString" not in step and "ForwardKey" not in step


@pytest.mark.e2e
def test_選び直しモードでCtrl_Pは1ページだけなら同じページの先頭を選ぶ(sekka_session):
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    candidates, cursor = _enter_selecting_mode(conn, addr, queue)
    assert cursor == 0

    # Act: 前ページ = Ctrl-P。
    assert process_key(conn, addr, KEYSYM["p"], state=CONTROL) is True

    step = drain_all(conn, queue, settle=0.1)
    back_candidates, back_cursor = candidates_from_client_side_ui(step["UpdateClientSideUI"][-1])
    assert back_candidates == candidates
    assert back_cursor == 0, "Ctrl-Pで1ページだけのときに先頭以外を選んだ"
    assert step["UpdateFormattedPreedit"][-1].body[0] == [(back_candidates[0], 0)]
    assert "CommitString" not in step and "ForwardKey" not in step


# --- B. 確定と取消（3本） ---------------------------------------------------

CONFIRM_KEYS = [
    pytest.param("Return", 0, id="Enter"),
    pytest.param("m", CONTROL, id="Ctrl-M"),
]


@pytest.mark.e2e
@pytest.mark.parametrize("key_name, mod", CONFIRM_KEYS)
def test_選び直しモードの確定キーが候補を確定してキーを転送する(sekka_session, key_name, mod):
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    # Arrange: 選び直しモードへ入る。
    candidates, cursor = _enter_selecting_mode(conn, addr, queue)
    selected_text = candidates[cursor]

    # Act: 確定キー（Enter / Ctrl-M）。
    assert process_key(conn, addr, KEYSYM[key_name], state=mod) is True

    # Assert（M013 の SC1）: 選んでいる候補がその場で CommitString として届き、
    # 続けてキー（改行）が ForwardKey で届く。候補ウィンドウは閉じ、プリエディットは空。
    step2 = drain_all(conn, queue, settle=0.1)
    assert step2["CommitString"][-1].body == (selected_text,), (
        f"{key_name}: 確定キーで選んだ候補がコミットされていない"
    )
    assert step2.get("ForwardKey"), f"{key_name}: 確定キーが転送されていない"
    assert step2["UpdateFormattedPreedit"][-1].body[0] == []
    candidates2, _cursor2 = candidates_from_client_side_ui(step2["UpdateClientSideUI"][-1])
    assert candidates2 == [], "確定後は候補ウィンドウが出ないはず（D-48）"


# M008: `q` は取り消しのキーでなくなった（選んでいる候補を確定し、`q` が次の
# ローマ字になる）。その挙動は `e2e/test_staged_kana_switch.py` が固定する。
CANCEL_KEYS = [
    pytest.param("g", CONTROL, id="Ctrl-G"),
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

    # Act: 取消キー（Ctrl-G / Esc のいずれか）。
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

    # Arrange: 選び直しモードへ入る。M013: 1つずつ進むキーが無くなったので、
    # 選んでいるのは第1候補のまま。
    candidates, cursor = _enter_selecting_mode(conn, addr, queue)
    selected_text = candidates[cursor]

    # Act: その他のキー（D-09のキー表に無い文字キー）。M013: `d` は既定の選ぶキー
    # （ラベル）になったので、ラベルに使わない `g` にする。
    assert process_key(conn, addr, KEYSYM["g"]) is True

    # Assert: 選択中の候補がCommitStringとして届き、ForwardKeyは出ず、
    # gが新しいローマ字入力の1文字目になる。
    step2 = drain_all(conn, queue, settle=0.1)
    assert step2["CommitString"][-1].body == (selected_text,)
    assert "ForwardKey" not in step2, "その他のキー（文字キー）はForwardKeyされない"
    assert step2["UpdateFormattedPreedit"][-1].body[0] == [("g", 0)]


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


# ===========================================================================
# Task 2: 確定表示状態のキー種別と単一コミットの不変条件（D-12/D-28）
# ===========================================================================

# --- A. 非文字キーはコミットに続けて転送される（1本、parametrizeで4キー） ----
# Space は D-158（Phase 9）でローマ字/確定語に連結して確定し転送しなくなった
# ため、このparamから外し `e2e/test_printable_key_commit.py` へ移した。

NON_CHAR_KEYS = [
    pytest.param(KEYSYM["Return"], 0, id="Enter"),
    pytest.param(KEYSYM["Escape"], 0, id="Esc"),
    pytest.param(KEY_TAB, 0, id="Tab"),
    pytest.param(KEY_RIGHT, 0, id="RightArrow"),
]


@pytest.mark.e2e
@pytest.mark.parametrize("keysym, mod", NON_CHAR_KEYS)
def test_確定表示状態の非文字キーはコミットに続けて転送される(sekka_session, keysym, mod):
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    # Arrange: 確定表示状態に入る（D-47/D-48）。
    _enter_committed_display(conn, addr, queue)

    # Act: 非文字キー。
    assert process_key(conn, addr, keysym, state=mod) is True

    # Assert: CommitStringのボディが「日本語」（1回だけ）、同じキーの
    # ForwardKeyが届く、コミット後のプリエディットが空になる。
    step = drain_all(conn, queue, settle=0.1)
    _assert_common_invariants(step)

    assert step["CommitString"][-1].body == ("日本語",)
    assert len(step.get("CommitString", [])) == 1, f"keysym={keysym:#x}: CommitStringは1回だけ届くはず"
    assert "ForwardKey" in step, f"keysym={keysym:#x}: ForwardKeyが届いていない"
    if "UpdateFormattedPreedit" in step:
        assert step["UpdateFormattedPreedit"][-1].body[0] == [], (
            f"keysym={keysym:#x}: コミット後のプリエディットは空になるはず"
        )


# --- B. 文字キーは転送されず新しい入力の1文字目になる（1本、parametrizeで12キー） ---
# M021: `;`（既定のヒントのキー `HintKey`）は、ヒントを付けられる本体（`Nihongo`）の
# 第1候補の表示では日本語を確定せず、元のローマ字に戻して `;` を足す。そのため `;` は
# この表から外し、下の別のテストで確かめる。

CHAR_KEYS = [
    pytest.param("d", id="英字d"),
    pytest.param("1", id="数字1"),
    pytest.param(".", id="記号ピリオド"),
    pytest.param(",", id="記号カンマ"),
    pytest.param("@", id="記号アットマーク"),
    pytest.param(":", id="記号コロン"),
    pytest.param("!", id="記号感嘆符"),
    pytest.param("[", id="記号左角括弧"),
    pytest.param("]", id="記号右角括弧"),
    pytest.param("?", id="記号疑問符"),
    pytest.param("'", id="記号アポストロフィ"),
    pytest.param("-", id="記号ハイフン"),
    pytest.param("(", id="記号左丸括弧"),
    pytest.param("*", id="記号アスタリスク"),
]


@pytest.mark.e2e
@pytest.mark.parametrize("ch", CHAR_KEYS)
def test_確定表示状態の文字キーは転送されず新しい入力の1文字目になる(sekka_session, ch):
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    # Arrange: 確定表示状態に入る（D-47/D-48）。
    _enter_committed_display(conn, addr, queue)

    # Act: 文字キー（英字・数字・記号）。
    assert process_key(conn, addr, ord(ch)) is True

    # Assert: CommitStringのボディが「日本語」（1回だけ）、ForwardKeyは
    # 届かない、コミット直後のプリエディットが押したキーの1文字になる。
    step = drain_all(conn, queue, settle=0.1)
    _assert_common_invariants(step)

    assert step["CommitString"][-1].body == ("日本語",)
    assert len(step.get("CommitString", [])) == 1, f"{ch!r}: CommitStringは1回だけ届くはず"
    assert "ForwardKey" not in step, f"{ch!r}: ForwardKeyが届いてはいけない"
    assert step["UpdateFormattedPreedit"][-1].body[0] == [(ch, 0)], (
        f"{ch!r}: コミット直後のプリエディットが押したキーの1文字になっていない"
    )


@pytest.mark.e2e
def test_確定表示状態のヒントのキーは確定せず元のローマ字にセミコロンを足す(sekka_session):
    """M021（SC1・N1）: `Nihongo` Ctrl-J の後の `;` は、日本語を確定せず、ForwardKey も
    出さず、プリエディットが `Nihongo;` になる。"""
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    # Arrange: 確定表示状態に入る（D-47/D-48）。
    _enter_committed_display(conn, addr, queue)

    # Act: ヒントのキー（既定 `;`）。
    assert process_key(conn, addr, KEYSYM[";"]) is True

    # Assert: CommitString も ForwardKey も届かず、プリエディットが元のローマ字と `;`。
    step = drain_all(conn, queue, settle=0.1)
    _assert_common_invariants(step)

    assert "CommitString" not in step, f"; で確定した: {step.get('CommitString')}"
    assert "ForwardKey" not in step, "; で ForwardKey が届いてはいけない"
    assert step["UpdateFormattedPreedit"][-1].body[0] == [("Nihongo;", 0)], (
        "; の後のプリエディットが Nihongo; になっていない"
    )


# --- C. 同じ語が2回コミットされない（1本、D-12の単一フラッシュ点） -----------


@pytest.mark.e2e
def test_確定表示状態から複数キーを送っても日本語は通算1回しかコミットされない(sekka_session):
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    # Arrange: 確定表示状態に入る。
    _enter_committed_display(conn, addr, queue)

    # Act 1: 非文字キー（Space）でコミットを発火させる。D-158（Phase 9）で
    # Spaceは確定語に連結して確定し転送しなくなったため、CommitStringの
    # ボディは末尾スペース付きの「日本語 」で届く。
    assert process_key(conn, addr, KEYSYM["space"]) is True
    step1 = drain_all(conn, queue, settle=0.1)
    assert step1["CommitString"][-1].body == ("日本語 ",), (
        "Space連結後のCommitStringが「日本語 」になっていない（D-158）"
    )
    queue.clear()

    # Act 2/3: さらに別のキーを2つ送る（新しいローマ字入力）。
    assert process_key(conn, addr, KEYSYM["a"]) is True
    step2 = drain_all(conn, queue, settle=0.1)
    queue.clear()
    assert process_key(conn, addr, KEYSYM["b"]) is True
    step3 = drain_all(conn, queue, settle=0.1)

    # Assert: 「日本語」を含むCommitStringが到着するのは通算1回だけ（D-12の
    # 単一フラッシュ点。同じ語が2回届く退行を機械的に検出する。D-158で
    # ボディが完全一致「日本語」ではなくなったため startswith で数える）。
    all_commits = (
        step1.get("CommitString", [])
        + step2.get("CommitString", [])
        + step3.get("CommitString", [])
    )
    nihongo_count = sum(1 for sig in all_commits if sig.body[0].startswith("日本語"))
    assert nihongo_count == 1, f"「日本語」は通算1回だけ届くはず: {nihongo_count}回届いた"


# --- D. ローマ字入力中のSpace（1本、D-158） ----------------------------------
# D-158（Phase 9）でSpaceはローマ字に連結して確定し転送しなくなったため、
# このテストは `test_ローマ字入力中の非文字キーはローマ字のまま確定して転送する`
# から改名した。ローマ字入力中の非文字キーの転送（D-03/D-162）は引き続き
# `e2e/test_edge_cases.py` の `test_未変換ローマ字がEscで非文字キー転送されそのまま確定する`
# が固定する。


@pytest.mark.e2e
def test_ローマ字入力中のSpaceはローマ字に連結して確定し転送しない(sekka_session):
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    # Arrange: Ctrl-Jを押さずにローマ字を打った状態（Input状態、変換前）。
    assert all(send_text(conn, addr, "nihongo"))
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    # Act: Space（D-158の印字できるキー）。
    assert process_key(conn, addr, KEYSYM["space"]) is True

    # Assert: CommitStringのボディがローマ字に連結された「nihongo 」で届き、
    # Spaceは転送されない（D-158）。
    step = drain_all(conn, queue, settle=0.1)
    _assert_common_invariants(step)

    assert step["CommitString"][-1].body == ("nihongo ",)
    assert "ForwardKey" not in step, "Spaceが転送されてはいけない（D-158）"
