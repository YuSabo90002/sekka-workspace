"""学習したあいまい一致の候補が、読みの完全一致の候補を追い越さないことを
検証するE2E（RANK-01 / RANK-02、D-149、D-145）。

**D-144 の比較順（`group_rank` → 段 → `last_selected`（最後に選んだ通し番号。D-191、Phase 12）→ `tier` → `score`）を、
隔離 fcitx5 の全層（`libsekka` → C ABI → fcitx5 アドオン → DBus）を通して
固定する。** `Moto`→元 を学習したあとも、`Ato` の第1候補は完全一致の 後
のままであること（RANK-01）と、`Moto` の第1候補は学習どおり元になること
（RANK-02、完全一致の中では学習が効く）の両方を、既定の `pytest`
（`workflow.test_command` の3層目、D-80）に収集される形で確認する。

`e2e/test_key_operations.py`（181-215行）が固定しているとおり、選び直し
モードの取消キー（Ctrl-G / q / Esc）は確定表示状態へ戻すだけで、次のキーで
その候補が確定・学習される。つまりE2Eで「読むだけで学習させない」手段は
無い。そのため本テストは読む順番を次のとおりに抑える: `Moto` を学習
（`_学習を1回記録して候補列を返す`）→ `Moto` を読んで 元 を確定
（`_選び直しを確定する`。元 の再学習だけが増える）→ `Ato` を読む
（`_第1候補を読む`、読むだけでコミットしない）。

本ファイルの3つの補助関数は `e2e/test_learning_persistence.py` の
`_学習を1回記録する` / `_第1候補を読む`（70-145行）を手本にこのファイルへ
書き写したもので、あちらの関数は import も変更もしない（D-149）。
"""

from __future__ import annotations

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


def _学習を1回記録して候補列を返す(conn, addr, queue, romaji: str, 語: str) -> list[str]:
    """指定ローマ字を入力し、候補列の中から `語` を選んで確定する（学習を
    1回記録する）。選び直しモードに入った直後（カーソルを動かす前）に読んだ
    候補列を返す。

    送信列は `e2e/test_learning_persistence.py` の `_学習を1回記録する` と
    同じ（`send_text` → Ctrl-J → Ctrl-J → `語` の位置まで Ctrl-J → `Return`
    → `Escape` → `CommitString` が `(語,)` であることを assert）。
    """
    assert all(send_text(conn, addr, romaji)), f"{romaji} の全キーが handled=True であるべき"
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    sig = drain_until(conn, queue, "UpdateClientSideUI")
    candidates, cursor = candidates_from_client_side_ui(sig)
    queue.clear()
    初期候補列 = list(candidates)

    assert 語 in candidates, f"{語} が候補列に無い: {candidates}"
    target_index = candidates.index(語)

    steps = 0
    while cursor != target_index and steps <= len(candidates):
        assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
        sig = drain_until(conn, queue, "UpdateClientSideUI")
        candidates, cursor = candidates_from_client_side_ui(sig)
        queue.clear()
        steps += 1
    assert cursor == target_index, (
        f"候補 {語}（index={target_index}）へ到達できなかった: cursor={cursor}, "
        f"candidates={candidates}"
    )

    assert process_key(conn, addr, KEYSYM["Return"], state=0) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    assert process_key(conn, addr, KEYSYM["Escape"], state=0) is True
    step = drain_all(conn, queue, settle=0.1)
    assert step["CommitString"][-1].body == (語,), (
        f"コミット文字列が {語} と不一致: {step.get('CommitString')}"
    )
    queue.clear()

    return 初期候補列


def _第1候補を読む(conn, addr, queue, romaji: str) -> tuple[str, list[str]]:
    """指定ローマ字を変換し、第1候補文字列と候補列を読み取る。

    `e2e/test_learning_persistence.py` の `_第1候補を読む` と同じ送信列
    （送信列: `send_text(romaji)` → Ctrl-J（確定表示状態。
    `UpdateFormattedPreedit` の第1候補文字列を取る）→ 再Ctrl-J（選び直し
    モード。候補列を取る）。**読み取りのあとは何もコミットしない**
    （余計な学習を足さないため）。
    """
    assert all(send_text(conn, addr, romaji)), f"{romaji} の全キーが handled=True であるべき"
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step = drain_all(conn, queue, settle=0.1)
    first_candidate = step["UpdateFormattedPreedit"][-1].body[0][0][0]
    queue.clear()

    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    sig = drain_until(conn, queue, "UpdateClientSideUI")
    candidates, _cursor = candidates_from_client_side_ui(sig)
    queue.clear()

    return first_candidate, candidates


def _選び直しを確定する(conn, addr, queue, 語: str) -> None:
    """`_第1候補を読む` のあとの選び直しモード（カーソルは index 0）から、
    表示中の第1候補をそのまま確定する。

    送信列: `Return`（state=0。確定表示状態へ戻す）→ `Escape`（state=0。
    コミット＋転送を発火させる）。`CommitString` の最後が `(語,)` である
    ことを assert する。
    """
    assert process_key(conn, addr, KEYSYM["Return"], state=0) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    assert process_key(conn, addr, KEYSYM["Escape"], state=0) is True
    step = drain_all(conn, queue, settle=0.1)
    assert step["CommitString"][-1].body == (語,), (
        f"コミット文字列が {語} と不一致: {step.get('CommitString')}"
    )
    queue.clear()


@pytest.mark.e2e
def test_Motoで元を学習してもAtoの第1候補は後でMotoの第1候補は元になる(
    sekka_session_factory, ranking_dict_db
):
    """RANK-01 / RANK-02 / D-149。

    手順:
    1. `ranking_dict_db`（`あと /後/跡/`、`もと /基/元/`）で fcitx5 を起動する。
    2. `Moto` を打って 元 を選び直して確定する（学習を1回記録する）。学習前の
       候補列の先頭2件が `[基, 元]` であること（D-149: もと の学習前の第1候補
       は元にならない）を確かめる。
    3. `Moto` を読み、第1候補が元であること（RANK-02: 完全一致の中では
       学習が効く）を確かめる。
    4. 選び直しモードから元を確定する（読んだだけで済ませられないため、
       元の再学習だけが増える。`e2e/test_key_operations.py` 181-215行）。
    5. `Ato` を読み、第1候補が後であること（RANK-01: 学習したあいまい候補
       （元）は完全一致の候補（後）を追い越さない）と、候補列の先頭4件が
       `[後, 跡, 元, 基]` であること（D-145: 学習した元は完全一致の後ろ・
       曖昧段の先頭に残り、候補列から消えない）を確かめる。

    fcitx5 は `sekka_session_factory` 経由でだけ起動する（自前でプロセスや
    バスを起こさない）。
    """
    session = sekka_session_factory(dict_path=ranking_dict_db)
    conn = session.conn
    addr = session.addr
    queue = session.queue

    学習前 = _学習を1回記録して候補列を返す(conn, addr, queue, "Moto", "元")
    assert 学習前[:2] == ["基", "元"], (
        f"学習前の Moto の候補列先頭2件が [基, 元] ではない: {学習前}"
    )

    first, _候補列 = _第1候補を読む(conn, addr, queue, "Moto")
    assert first == "元", f"Moto の第1候補が 元 ではない（RANK-02）: first={first!r}"

    _選び直しを確定する(conn, addr, queue, "元")

    first, 候補列 = _第1候補を読む(conn, addr, queue, "Ato")
    assert first == "後", (
        f"Ato の第1候補が 後 ではない（RANK-01）: first={first!r} 候補列={候補列}"
    )
    assert 候補列[:4] == ["後", "跡", "元", "基"], (
        f"Ato の候補列先頭4件が [後, 跡, 元, 基] ではない（D-145）: {候補列}"
    )
