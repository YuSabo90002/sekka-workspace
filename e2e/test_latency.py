"""SC2（E2E遅延100ms以下）の実測テスト。

計測区間は02-CONTEXT.md `### Claude's Discretion` 第1項の指定どおり、
Ctrl-Jの`ProcessKeyEvent`送信から`UpdateFormattedPreedit`受信までとする。
`CommitString`／`UpdateClientSideUI`受信までの区間は遅延コミットでは
成立しないため採用しない（Ctrl-J直後は`CommitString`が出ないため）。

02-RESEARCH.mdの実測（3.13ms〜3.42ms、5回試行）に対し、閾値100msには
2桁の余裕がある。合否は中央値と最大値の両方が100ms未満であることで判定する。
"""

from __future__ import annotations

import statistics

import pytest

from dbus_helpers import KEYSYM, drain_all, measure_ctrl_j_latency, process_key, send_text

#: 時間・メモリを測るので、ほかのテストと並列に走らせない（pytest.ini の serial）。
pytestmark = pytest.mark.serial

#: 02-RESEARCH.md `### SC2（100ms以下）の計測` 節の推奨どおり: 最初の3回を
#: sledページキャッシュのウォームアップとして捨て、残り20サンプルを集計対象にする。
TOTAL_ROUNDS = 23
WARMUP_ROUNDS = 3
LATENCY_BUDGET_MS = 100.0


@pytest.mark.e2e
@pytest.mark.slow
def test_ctrl_jのE2E遅延が中央値と最大値ともに100ms未満である(sekka_session):
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    samples: list[float] = []

    for round_index in range(TOTAL_ROUNDS):
        # Arrange: 各回とも同じ初期状態（空のローマ字バッファ）から測る
        # （状態をまたいだ計測にならないよう毎回そろえる）。ローマ字の
        # 入力自体は計測対象外なので、Ctrl-J送信前にキューを空にしておく。
        assert all(send_text(conn, addr, "Nihongo")), "Nihongo の入力が失敗した"
        drain_all(conn, queue, settle=0.1)
        queue.clear()

        # Act + measure: Ctrl-Jの`ProcessKeyEvent`送信から`UpdateFormattedPreedit`
        # 受信までを計測する（02-CONTEXT.md Claude's Discretion第1項）。
        latency_ms = measure_ctrl_j_latency(conn, addr, queue)
        if round_index >= WARMUP_ROUNDS:
            samples.append(latency_ms)

        # Cleanup: 次の回に備えてバッファを空にする。dでコミットを発火させてから
        # （D-12: Ctrl-J以外のキー=コミットして転送）、BackSpaceでdを消す。
        drain_all(conn, queue, settle=0.1)
        queue.clear()
        assert process_key(conn, addr, KEYSYM["d"]) is True
        drain_all(conn, queue, settle=0.1)
        queue.clear()
        assert process_key(conn, addr, KEYSYM["BackSpace"]) is True
        drain_all(conn, queue, settle=0.1)
        queue.clear()

    assert len(samples) == TOTAL_ROUNDS - WARMUP_ROUNDS, (
        f"集計対象のサンプル数が期待と異なる: {len(samples)} 件"
    )

    median_ms = statistics.median(samples)
    max_ms = max(samples)
    min_ms = min(samples)

    # 成功時も中央値・最大値を標準出力へ出す（`-s`なしでは失敗時のメッセージで
    # 見える。SUMMARYにも実測値を残す）。
    print(
        f"[SC2] Ctrl-J遅延: 中央値={median_ms:.3f}ms 最大値={max_ms:.3f}ms "
        f"最小値={min_ms:.3f}ms samples={len(samples)}"
    )

    assert median_ms < LATENCY_BUDGET_MS and max_ms < LATENCY_BUDGET_MS, (
        f"SC2違反: 中央値={median_ms:.3f}ms 最大値={max_ms:.3f}ms "
        f"（両方とも{LATENCY_BUDGET_MS}ms未満であるべき）。全{len(samples)}サンプル: {samples}"
    )
