"""SC5 / SC-001（フル辞書でのCtrl-J E2E遅延）の実測テスト。

D-69: SC-001は本来フル辞書での要件であり、Phase 2の`e2e/test_latency.py`が
測ったミニ辞書での結果だけでは満たしたことにならない。マスター辞書は
SKK-JISYO.L由来175,789キー・21MBの単一ファイルであり、あいまい検索の
候補数や辞書引きのコストがミニ辞書とは1〜2桁異なる。

D-86: 測る語は既存`test_latency.py`との連続性がある`Nihongo`に加え、
フル辞書で最も重くあいまい検索の候補が最多の`Kanji`（Rust層実測で
192µs/19候補 対 1.32ms/54候補、18倍の開き）も含める。SC-001は最悪ケースで
満たさないと意味がない。**閾値は語ごとに変えない**。

計測区間は02-CONTEXT.md `### Claude's Discretion` 第1項の指定どおり、
Ctrl-Jの`ProcessKeyEvent`送信から`UpdateFormattedPreedit`受信までとする
（`measure_ctrl_j_latency`をそのまま使い、区間を作り直さない。Phase 2の
測定値と比較可能な状態を保つため）。

既存`e2e/test_latency.py`（ミニ辞書、23回試行・3回破棄）は**書き換えず**、
本ファイルを別ファイルとして新設する（D-67: ミニ辞書とフル辞書を使い分ける。
D-77: ミニ辞書E2Eの期待値は動かさない）。
"""

from __future__ import annotations

import statistics

import pytest

from dbus_helpers import KEYSYM, drain_all, measure_ctrl_j_latency, process_key, send_text

#: 既存 e2e/test_latency.py と同じ値（測定形式はそのまま踏襲し、辞書だけ
#: フル辞書に差し替える）。ウォームアップ3回破棄の根拠は書き換える:
#: 旧根拠の「sledページキャッシュのウォームアップ」はsledが消えた今では
#: 成立しない。新しい根拠は「21MBのmmapのページフォルトを定常状態の計測
#: から除くため」。コールド初回そのものは別の独立したテスト（D-85）が測る。
TOTAL_ROUNDS = 23
WARMUP_ROUNDS = 3
LATENCY_BUDGET_MS = 100.0


@pytest.mark.e2e
@pytest.mark.slow
@pytest.mark.fulldict
@pytest.mark.parametrize("word", ["Nihongo", "Kanji"])
def test_フル辞書でCtrl_JのE2E遅延が中央値と最大値ともに100ms未満である(
    sekka_session_factory, fulldict_db, word
):
    session = sekka_session_factory(dict_path=fulldict_db)
    conn = session.conn
    addr = session.addr
    queue = session.queue

    samples: list[float] = []

    for round_index in range(TOTAL_ROUNDS):
        # Arrange: 各回とも同じ初期状態（空のローマ字バッファ）から測る
        # （状態をまたいだ計測にならないよう毎回そろえる）。ローマ字の
        # 入力自体は計測対象外なので、Ctrl-J送信前にキューを空にしておく
        # （前段の残留シグナルをdrain_untilが即座に拾って計測が0msに
        # 張り付く事故を避ける）。
        assert all(send_text(conn, addr, word)), f"{word} の入力が失敗した"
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

    # 成功時も中央値・最大値・最小値を標準出力へ出す（-sなしでは失敗時の
    # メッセージで見える。SUMMARYにも実測値を転記する）。
    print(
        f"[SC5] フル辞書 {word} Ctrl-J遅延: 中央値={median_ms:.3f}ms "
        f"最大値={max_ms:.3f}ms 最小値={min_ms:.3f}ms samples={len(samples)}"
    )

    assert median_ms < LATENCY_BUDGET_MS and max_ms < LATENCY_BUDGET_MS, (
        f"SC5違反（{word}）: 中央値={median_ms:.3f}ms 最大値={max_ms:.3f}ms "
        f"（両方とも{LATENCY_BUDGET_MS}ms未満であるべき）。全{len(samples)}サンプル: {samples}"
    )
