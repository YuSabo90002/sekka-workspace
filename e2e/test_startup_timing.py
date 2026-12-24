"""SC-006（モジュールの起動時間が十分に短く、fcitx5の起動を遅延させない）のE2E。

D-118 の2本立て:
① `sekka-addon.conf.in.in:7` の `OnDemand=True` により、21MBのマスター辞書を
  mmap する `SekkaEngine` のコンストラクタが fcitx5 起動時ではなく**アドオンが
  初めて要求されたとき**（このプロセスでは最初の `FocusIn`）に走ることを、
  `/proc/<pid>/maps` の直接観測で固定する。SC-006の本質（21MBの辞書mmapが
  起動経路に乗っていない）を時間ではなく構造として示す唯一の手段である。
② 辞書mmapのコスト（初回アクティベート時間）を起動時間とは別に測って記録する
  （合否には使わない）。

D-119: 合否は絶対値ではなく sekka ありなしの起動時間差で取る。マシン性能に
依存する絶対閾値は置かない。

D-120: `_rss_breakdown`（`e2e/test_full_dict_latency.py` の記録専用ヘルパー）を
そのまま再利用し、Phase 5でも測って記録する（`.planning/PROJECT.md` の
RSS上限制約は本フェーズで取り下げたが、計測自体は続ける）。
"""

from __future__ import annotations

import statistics
import time
from pathlib import Path

import pytest
from jeepney.io.blocking import open_dbus_connection
from jeepney.wrappers import new_method_call

from conftest import _terminate_process
from dbus_helpers import (
    CAPS_FOR_E2E,
    create_input_context,
    drain_all,
    ic_addr,
    match_rule_for,
    measure_ctrl_j_latency,
    send_text,
)
from test_full_dict_latency import _rss_breakdown

#: 時間・メモリを測るので、ほかのテストと並列に走らせない（pytest.ini の serial）。
pytestmark = pytest.mark.serial

#: D-119: sekka を含む/含まない起動を各何回測るか。
STARTUP_TRIALS = 5


@pytest.mark.e2e
@pytest.mark.slow
def test_名乗った瞬間にsekkaアドオンがまだロードされていない(
    fcitx5_launcher, mini_dict_db, isolated_env
):
    """D-118①: `org.fcitx.Fcitx5` が名乗った瞬間の `/proc/<pid>/maps` に
    `sekka.so` もマスター辞書のパスも現れないこと、`FocusIn` 後には両方
    現れることを直接観測する。

    `sekka_session_factory` ではなく `fcitx5_launcher` を直接使う
    （セッション組み立て = `FocusIn` の**前**に maps を読む必要があるため）。
    """
    proc, _log_path = fcitx5_launcher(dict_path=mini_dict_db)

    # 名乗った瞬間（fcitx5_launcher は内部で名乗りを待ってから戻る）。
    maps_path = Path(f"/proc/{proc.pid}/maps")
    maps_just_named = maps_path.read_text(errors="replace")
    sekka_so_present_at_start = "sekka.so" in maps_just_named
    dict_present_at_start = str(mini_dict_db) in maps_just_named

    assert not sekka_so_present_at_start, (
        "OnDemand=True違反: 名乗った瞬間に sekka.so がすでにメモリマップに"
        "現れている（アドオンが起動時にロードされている）"
    )
    assert not dict_present_at_start, (
        "OnDemand=True違反: 名乗った瞬間にマスター辞書がすでにメモリマップに"
        "現れている（辞書が起動時にmmapされている）"
    )

    # FocusIn を送って初回アクティベートを起こす。
    conn = open_dbus_connection(bus=isolated_env["DBUS_SESSION_BUS_ADDRESS"])
    try:
        ic_path = create_input_context(conn, "sekka-e2e-test")
        addr = ic_addr(ic_path)
        rule = match_rule_for(ic_path)
        with conn.filter(rule, bufsize=64):
            conn.send_and_get_reply(new_method_call(addr, "SetCapability", "t", (CAPS_FOR_E2E,)))
            conn.send_and_get_reply(new_method_call(addr, "FocusIn", "", ()))
    finally:
        conn.close()

    maps_after_focusin = maps_path.read_text(errors="replace")
    sekka_so_present_after = "sekka.so" in maps_after_focusin
    dict_present_after = str(mini_dict_db) in maps_after_focusin

    print(
        f"[SC-006] maps直後: sekka.so={sekka_so_present_at_start} "
        f"辞書={dict_present_at_start} / FocusIn後: sekka.so={sekka_so_present_after} "
        f"辞書={dict_present_after}"
    )

    assert sekka_so_present_after, (
        "FocusIn後にsekka.soがメモリマップに現れていない（アドオンがロード"
        "されていない。SetCapability/FocusInの経路自体が壊れている可能性がある）"
    )
    assert dict_present_after, (
        "FocusIn後にマスター辞書がメモリマップに現れていない"
    )


@pytest.mark.e2e
@pytest.mark.slow
def test_sekkaを有効にしても起動時間の中央値差が許容内である(fcitx5_launcher, mini_dict_db):
    """D-118① / D-119: sekka を `--enable` に含める場合と含めない場合で
    `org.fcitx.Fcitx5` が名乗るまでの時間を測り、中央値の差が 10.0ms 以下
    であることを assert する。

    `fcitx5_launcher` を1テスト内でN回呼ぶ（回数制限は `sekka_session_factory`
    側の `called` フラグにあり、launcher自身には無い。
    `sekka_restart_session_factory` が複数回呼ぶ先例）。`log_name` は
    呼び出しごとに変える（同じ名前だと `open(..., "wb")` で前のログを
    切り詰める）。

    測定のたびに `_terminate_process` で明示的にプロセスを終了させる
    （同じ隔離バスに複数のfcitx5が同時に居ると2回目以降が名乗れないため。
    `extra_args=("-r",)` での置き換えは選ばなかった — `-r` はD-Bus名の
    非同期監視で旧プロセスを終わらせるため、次の回の開始前に旧プロセスが
    完全終了している保証が `_terminate_process` の同期 wait より弱い）。
    """
    with_sekka = ("sekka", "keyboard", "dbus", "dbusfrontend")
    without_sekka = ("keyboard", "dbus", "dbusfrontend")

    samples_with: list[float] = []
    samples_without: list[float] = []

    for trial in range(STARTUP_TRIALS):
        # sekka あり群・なし群を交互に測る（測定中のマシン負荷の変化が
        # 片方の群に偏らないようにするため。plan-phaseの実測も交互だった）。
        for label, enable_addons, samples in (
            ("with", with_sekka, samples_with),
            ("without", without_sekka, samples_without),
        ):
            t0 = time.perf_counter()
            proc, log_path = fcitx5_launcher(
                dict_path=mini_dict_db,
                enable_addons=enable_addons,
                poll_interval=0.001,
                log_name=f"fcitx5-timing-{label}-{trial}.log",
            )
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            samples.append(elapsed_ms)
            # 次の回に同じ隔離バス上へ別のfcitx5が名乗ろうとする前に、
            # 今回のプロセスを完全終了させる。
            _terminate_process(proc, name=f"fcitx5-timing-{label}-{trial}", log_path=log_path)

    assert len(samples_with) == STARTUP_TRIALS
    assert len(samples_without) == STARTUP_TRIALS

    median_with = statistics.median(samples_with)
    median_without = statistics.median(samples_without)
    diff_ms = median_with - median_without

    print(
        f"[SC-006] sekkaなし中央値={median_without:.3f}ms "
        f"sekkaあり中央値={median_with:.3f}ms 差={diff_ms:.3f}ms "
        f"サンプル(なし)={samples_without} サンプル(あり)={samples_with}"
    )

    # 許容差 10.0ms の根拠: plan-phase が同じ隔離手順で N=7 の実測を取り、
    # 中央値差 -0.1ms・両群のばらつきが 6.8〜9.4ms（幅2.6ms）だった。10msは
    # 観測されたノイズ幅の約4倍であり、`OnDemand=True` が壊れて辞書mmapが
    # 起動経路に乗った場合（フル辞書なら数十ms以上）は確実に超える値である。
    # **この閾値をテストが通るまで広げてはならない** — 超えたら原因を調べる
    # （must_haves.prohibitions）。
    assert diff_ms <= 10.0, (
        f"SC-006違反: sekkaあり中央値-sekkaなし中央値={diff_ms:.3f}ms は "
        "10.0ms以下であるべき。OnDemand=Trueが効いていないか、"
        "計測手順自体が壊れている可能性がある（閾値は広げず原因を調べること）"
    )


@pytest.mark.e2e
@pytest.mark.slow
@pytest.mark.record_only
def test_初回アクティベート時間とRSS内訳を記録する(sekka_session_factory, mini_dict_db):
    """D-118② / D-120: 初回アクティベート時間（`FocusIn` 後、最初のトリガーの
    `UpdateFormattedPreedit` 到着まで）と、fcitx5プロセスのRSS内訳を記録する。

    D-119（合否は差で取る）とD-120（RSSは測って記録に止める。制約自体は
    `.planning/PROJECT.md` から取り下げた）により、このテストは**記録専用**
    である（`assert` を書かない）。既定トリガーが `Control+j` のままである
    ことに依存するので、`measure_ctrl_j_latency` をそのまま使える
    （05-01が既定を変えていない）。
    """
    session = sekka_session_factory(dict_path=mini_dict_db)

    # sekka_session_factory は FocusIn までを済ませて queue をクリア済みの
    # 状態を返す。ローマ字バッファが空のままではトリガーが変換対象を持たず
    # UpdateFormattedPreedit が届かないため、mini-dict.skk に完全一致する
    # "Nihongo"（にほんご→日本語）を先に入力する（e2e/test_full_dict_latency.py の
    # 起動後最初のCtrl-J遅延テストと同じ形）。これがこのプロセスにおける
    # 最初のトリガーである。
    send_text(session.conn, session.addr, "Nihongo")
    drain_all(session.conn, session.queue, settle=0.1)
    session.queue.clear()

    activation_ms = measure_ctrl_j_latency(session.conn, session.addr, session.queue)
    # 先頭に改行を1つ置く: `pytest -s -q` は直前のテスト結果のドットを
    # 改行無しで出力するため、それに直接連結されて行頭アンカーの grep
    # （`^\[D-118②\] `）が壊れるのを防ぐ。
    print(f"\n[D-118②] 初回アクティベート={activation_ms:.3f}ms")

    # sekka_session_factory は常に proc（fcitx5_launcher の戻り値）を返す
    # （SekkaSession.proc が None のままなのは sekka_session フィクスチャ経由の
    # 場合だけであり、ここでは sekka_session_factory を使っている）。
    breakdown = _rss_breakdown(session.proc.pid)
    if breakdown:
        rss_kb = breakdown.get("rss_kb")
        file_backed_kb = breakdown.get("file_backed_kb")
        anonymous_kb = breakdown.get("anonymous_kb")
        print(
            f"[D-120] fcitx5 RSS={rss_kb}kB "
            f"(file-backed={file_backed_kb}kB / anonymous={anonymous_kb}kB)"
        )
    else:
        print("[D-120] fcitx5 RSSの取得に失敗した（記録専用のため、テストは継続する）")
