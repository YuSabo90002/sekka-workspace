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

D-85: 上記のウォーム定常測定に加え、fcitx5起動後**最初の1回**のCtrl-J遅延を
独立したテストで測る。既存の「最初の3回をウォームアップとして破棄」という
設計の根拠は旧辞書バックエンド（sled）のページキャッシュだったが、sledは
マスター辞書からは既に撤去されている（D-61）。現在のバックエンドは21MBの
読み取り専用mmap（`libsekka/src/dictionary/immutable_dict.rs`の
`ImmutableFileDict::open`）であり、`mmap`はページをまだ読み込まないため、
実際のページフォルトは最初の辞書引きで発生し、ログイン直後の1回に集中する。
ウォームアップとして3回捨てる既存の形式では、この1回は構造的に見えない。

D-87: フル辞書E2Eのついでに、fcitx5プロセスのRSSとその内訳
（file-backed分 / anonymous分）を測って記録に残す。ただし**Phase 3の
成功基準には加えない**（RSSに対するassertは置かない）。マスター辞書は
21MBをmmapするが、mmapはファイルバックドなので触ったページ分しかRSSに
乗らず、メモリ圧迫時には回収される。RSS 20MB以下はSC-006系の制約で
ROADMAP Phase 3のSuccess Criteriaには入っていないため、記録に止める
（測定コードは残るので、後から合否判定へ昇格できる）。
"""

from __future__ import annotations

import re
import statistics
from pathlib import Path

import pytest

from dbus_helpers import KEYSYM, drain_all, measure_ctrl_j_latency, process_key, send_text

#: 時間・メモリを測るので、ほかのテストと並列に走らせない（pytest.ini の serial）。
pytestmark = pytest.mark.serial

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


def _rss_breakdown(pid: int) -> dict[str, int]:
    """`/proc/<pid>/smaps_rollup` からfcitx5プロセスのRSS内訳（kB単位）を
    読む（D-87、記録専用。合否判定には使わない）。

    `Rss:` / `Anonymous:` の行を取り出し、file-backed分は`Rss - Anonymous`
    として算出する。`smaps_rollup` が無い環境（古いカーネル等）では
    `/proc/<pid>/status` の `VmRSS:` へフォールバックし、その場合は内訳
    （file-backed/anonymousの separate な値）を持たない`rss_kb`のみの
    辞書を返す。どちらも読めなかった場合も例外にはせず空の辞書を返す
    （RSSは合否ではないので、取得失敗だけでテストを落とさない）。
    """
    smaps_path = Path(f"/proc/{pid}/smaps_rollup")
    try:
        if smaps_path.is_file():
            text = smaps_path.read_text(encoding="utf-8", errors="replace")
            rss_match = re.search(r"^Rss:\s+(\d+)\s+kB", text, re.MULTILINE)
            anon_match = re.search(r"^Anonymous:\s+(\d+)\s+kB", text, re.MULTILINE)
            if rss_match and anon_match:
                rss_kb = int(rss_match.group(1))
                anonymous_kb = int(anon_match.group(1))
                return {
                    "rss_kb": rss_kb,
                    "anonymous_kb": anonymous_kb,
                    "file_backed_kb": rss_kb - anonymous_kb,
                }
        # フォールバック: smaps_rollupが無い、または期待した行が無かった場合。
        status_path = Path(f"/proc/{pid}/status")
        if status_path.is_file():
            text = status_path.read_text(encoding="utf-8", errors="replace")
            vmrss_match = re.search(r"^VmRSS:\s+(\d+)\s+kB", text, re.MULTILINE)
            if vmrss_match:
                print(
                    "[D-87] smaps_rollupが読めなかったため status の VmRSS へ"
                    "フォールバックした（内訳=取得不可）"
                )
                return {"rss_kb": int(vmrss_match.group(1))}
    except OSError as exc:
        print(f"[D-87] RSSの取得に失敗した（記録専用のため継続する）: {exc}")
    return {}


@pytest.mark.e2e
@pytest.mark.slow
@pytest.mark.fulldict
def test_フル辞書での起動後最初のCtrl_J遅延が100ms未満である(
    sekka_session_factory, fulldict_db
):
    """D-85: fcitx5起動後、その入力コンテキストで最初に送るCtrl-Jの遅延を
    1回だけ計測する。

    「起動後の最初の1回」の定義（Claude's Discretion）: fcitx5プロセス起動
    → `FocusIn`完了 → そのプロセスで最初のCtrl-J、とする。辞書は
    `SekkaEngine::openDictionaries`が起動時にmmapするが、mmapはページを
    まだ読み込まないので、実際のページフォルトは最初の辞書引きで発生する。
    ユーザーがログイン後に最初に打つ1回がそれである。

    閾値（Claude's Discretion）: SC-001と同じ100ms（`LATENCY_BUDGET_MS`）を
    採る。D-85が「100msを超えるならそれ自体がSC6の対象の不具合である」と
    定めているため、別の緩い閾値を作ると超過が不具合として現れなくなる。

    `sekka_session_factory`は1テストにつき1回しか呼べないため、このテストは
    ウォーム定常テストとセッションを共有せず自前のfcitx5プロセスを持つ。
    これがコールド計測の前提そのものである。
    """
    session = sekka_session_factory(dict_path=fulldict_db)
    conn = session.conn
    addr = session.addr
    queue = session.queue

    # sekka_session_factoryはFocusInまでを済ませてqueueをクリア済みの状態を
    # 返す（変換を伴う操作は一切していない）。ここでのsend_text以外の操作を
    # 挟まないことで、このプロセスにおける最初の辞書引きをそのまま計測する。
    assert all(send_text(conn, addr, "Nihongo")), "Nihongo の入力が失敗した"
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    cold_ms = measure_ctrl_j_latency(conn, addr, queue)

    print(f"[SC5-cold] 起動後初回Ctrl-J遅延={cold_ms:.3f}ms")

    assert cold_ms < LATENCY_BUDGET_MS, (
        f"SC5-cold違反: 起動後初回Ctrl-J遅延={cold_ms:.3f}ms は "
        f"{LATENCY_BUDGET_MS}ms未満であるべき。この値はユーザーがログイン後に"
        "最初に打つ1回の遅延である"
    )

    # D-87: RSSと内訳を記録する（合否にはしない）。マスター辞書は21MBを
    # mmapするが、mmapはファイルバックドなので触ったページ分しかRSSに乗らず、
    # メモリ圧迫時には回収される。RSS 20MBはSC-006系の制約でROADMAP Phase 3
    # のSuccess Criteriaに入っていないため、記録に止める。
    assert session.proc is not None, "sekka_session_factory は proc を返すはず"
    breakdown = _rss_breakdown(session.proc.pid)
    if breakdown:
        rss_kb = breakdown.get("rss_kb")
        file_backed_kb = breakdown.get("file_backed_kb")
        anonymous_kb = breakdown.get("anonymous_kb")
        print(
            f"[D-87] fcitx5 RSS={rss_kb}kB "
            f"(file-backed={file_backed_kb}kB / anonymous={anonymous_kb}kB)"
        )
    else:
        print("[D-87] fcitx5 RSSの取得に失敗した（記録専用のため、テストは継続する）")
