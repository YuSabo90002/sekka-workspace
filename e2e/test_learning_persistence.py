"""再起動をまたいで学習（選択頻度）が保持されるかを検証するE2E（FR-012/FR-013、
D-98/D-99/D-100/D-101）。

**D-98（保存タイミングは実測を見てから決める）:** 本ファイルのベースライン
テスト2本（`test_ベースライン_*`）は**実装前の状態**を測るためのものである。
`libsekka/` と `fcitx5-sekka/` は本プランで1行も変更していない
（`04-01-PLAN.md` の acceptance_criteria が `git diff` で機械的に固定する）。
したがってこの2本は「学習が残ったか否か」を assert しない——残っていても
残っていなくてもベースラインの実測として有効である。合否を決める SC3 の
テストは 04-04 が追加する。

**D-99（自動E2Eを本体とし、実GUI UATを1回加える）:** ここに書くのは自動E2E側
（`test_command` の3層目）。実Waylandでの目視UATは別途1回、実機で行う。

**D-100（gracefulは合否、SIGKILLは記録のみ）:** 本ファイルが扱うのは
`fcitx5 -r`（置き換え）とSIGTERM→終了待ち→再起動の2経路のみで、どちらも
graceful shutdown である。SIGKILL は別テスト（本フェーズの後続プラン）で
記録するだけで合否に含めない。

**SC2とSC3は別の主張である:** SC2（`user-dict.db`の中身に頻度が実際に
書かれているか）はファイルレベルの主張で、`sekka-dict-tool dump`（D-101。
04-03で追加）による検証を要する。SC3（再起動後も候補順に反映されるか）は
本ファイルが見る順序レベルの主張であり、両者は別の観測点である。片方だけで
もう片方を代替できない。

両テストとも `@pytest.mark.record_only`（D-87/D-100）を付ける。合否は
2つの起動プロセスがハーネスとして正しく動いたこと（学習の記録操作が
すべて成功したこと、2回目のプロセスが生きていること、再起動後の候補列が
取得できたこと）だけで判定し、`[D-98ベースライン]` の1行を実測結果として
print する。
"""

from __future__ import annotations

from pathlib import Path

import pytest

from conftest import _terminate_process
from dbus_helpers import (
    CONTROL,
    KEYSYM,
    candidates_from_client_side_ui,
    drain_all,
    drain_until,
    process_key,
    send_text,
)

_KANJI_ROMAJI = "Kanji"
_KANJI_WORD = "幹事"


def _学習を1回記録する(conn, addr, queue, romaji: str, 語: str) -> None:
    """指定ローマ字を入力し、候補列の中から `語` を選んで確定する（学習を
    1回記録する）。

    送信列: `send_text(romaji)` → Ctrl-J（確定表示状態）→ Ctrl-J（選び直し
    モード）→ `candidates_from_client_side_ui` で得た候補列の中から `語` の
    位置までCtrl-Jで進める（ループ上限は候補数）→ `KEYSYM["Return"]` で
    確定表示状態へ戻す → `KEYSYM["Escape"]` でコミットを発火させる。
    `Escape` は確定表示状態でコミット＋転送を行いプリエディットを空に戻す
    （`test_key_operations.py` の `NON_CHAR_KEYS` が固定している挙動）。
    """
    assert all(send_text(conn, addr, romaji)), f"{romaji} の全キーが handled=True であるべき"
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    sig = drain_until(conn, queue, "UpdateClientSideUI")
    candidates, cursor = candidates_from_client_side_ui(sig)
    queue.clear()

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


def _第1候補を読む(conn, addr, queue, romaji: str) -> tuple[str, list[str]]:
    """指定ローマ字を変換し、第1候補文字列と候補列を読み取る。

    送信列: `send_text(romaji)` → Ctrl-J（確定表示状態。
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


@pytest.mark.e2e
@pytest.mark.record_only
def test_ベースライン_SIGTERM再起動後の学習の残存を記録する(
    sekka_restart_session_factory, learning_dict_db, isolated_home: Path
):
    user_dict_path = isolated_home / ".local" / "share" / "sekka" / "user-dict-restart.db"

    session1 = sekka_restart_session_factory(
        dict_path=learning_dict_db,
        user_dict_path=user_dict_path,
        log_name="fcitx5-1.log",
    )
    for _ in range(3):
        _学習を1回記録する(session1.conn, session1.addr, session1.queue, _KANJI_ROMAJI, _KANJI_WORD)

    _terminate_process(session1.proc, name="fcitx5-restart-1", log_path=session1.log_path)

    session2 = sekka_restart_session_factory(
        dict_path=learning_dict_db,
        user_dict_path=user_dict_path,
        log_name="fcitx5-2.log",
    )
    assert session2.proc.poll() is None, "再起動後のfcitx5プロセスが生きているべき"

    first_candidate, candidates = _第1候補を読む(
        session2.conn, session2.addr, session2.queue, _KANJI_ROMAJI
    )
    assert candidates, "再起動後の候補列が空であってはいけない"
    assert _KANJI_WORD in candidates, f"{_KANJI_WORD} が再起動後の候補列に無い: {candidates}"

    学習残存 = "あり" if first_candidate == _KANJI_WORD else "なし"
    候補列表示 = ",".join(candidates[:6])
    print(
        f"[D-98ベースライン] 経路=SIGTERM 再起動後の第1候補={first_candidate} "
        f"学習残存={学習残存} 候補列={候補列表示}"
    )


@pytest.mark.e2e
@pytest.mark.record_only
def test_ベースライン_fcitx5_rによる置き換え後の学習の残存を記録する(
    sekka_restart_session_factory, learning_dict_db, isolated_home: Path
):
    user_dict_path = isolated_home / ".local" / "share" / "sekka" / "user-dict-restart.db"

    session1 = sekka_restart_session_factory(
        dict_path=learning_dict_db,
        user_dict_path=user_dict_path,
        log_name="fcitx5-1.log",
    )
    for _ in range(3):
        _学習を1回記録する(session1.conn, session1.addr, session1.queue, _KANJI_ROMAJI, _KANJI_WORD)

    # 1回目のプロセスは明示的に終了させない。`-r` が自発的に終了させる経路を
    # 測る（RESEARCH.md「fcitx5のsave/unloadフック経路」節）。
    session2 = sekka_restart_session_factory(
        dict_path=learning_dict_db,
        user_dict_path=user_dict_path,
        extra_args=("-r",),
        log_name="fcitx5-2.log",
        wait_for_exit=session1.proc,
    )
    assert session2.proc.poll() is None, "置き換え後のfcitx5プロセスが生きているべき"

    first_candidate, candidates = _第1候補を読む(
        session2.conn, session2.addr, session2.queue, _KANJI_ROMAJI
    )
    assert candidates, "再起動後の候補列が空であってはいけない"
    assert _KANJI_WORD in candidates, f"{_KANJI_WORD} が再起動後の候補列に無い: {candidates}"

    学習残存 = "あり" if first_candidate == _KANJI_WORD else "なし"
    候補列表示 = ",".join(candidates[:6])
    print(
        f"[D-98ベースライン] 経路=replace 再起動後の第1候補={first_candidate} "
        f"学習残存={学習残存} 候補列={候補列表示}"
    )
