---
id: T011
title: build-repair — テスト用ホストの性能の記録（--perf）の打鍵（Activate の時計の下の最初の K、Kanji、20語×3周、Ctrl-J の 23 回、Enter）を、spike で通った SendInput の道で送る（測るものと [PERF] の行の形は変えない）
wave: 1
deps: [T010]
status: done
agent: build_T011
base: acc92d6db779383a0928b55fdbc98a5c6ed00479
worktree: null
task_branch: null
files:
  - windows-sekka/tsf-testhost/src/host/mod.rs
  - windows-sekka/tsf-testhost/src/perf.rs
---

# T011 — 性能の記録の打鍵を SendInput の道にする（build-repair）

## Context

T010 の land の後の Windows の CI の run 48927210386（sha 8beede4）の `windows-sekka-tsf` ジョブは `[TSF-HOST] perf server-ready ms=106.477 probes=1` の後に `[PERF] fail Shift-K went to the application instead of the TIP (no answer from the server?) (server_alive=yes hello=ok foreground_sink=sekka)` を出した。作者の WinBoat の仮想環境（Windows 26200、setup.exe で入れた TIP）でも同じ artifact の `--perf` が `server-ready ms=58.591 probes=1` の後に同じ `[PERF] fail` を出した。同じ仮想環境の spike（引数なし）では、`ITfKeystrokeMgr` の `TestKeyDown`・`KeyDown` に `SetKeyboardState` で打鍵を渡す `run 1..5` がすべて `fail Shift-K went to the application instead of the TIP`、`SendInput` でメッセージループを通す `sendinput 1..3`（`windows-sekka/tsf-testhost/src/host/mod.rs` の `Tsf::run_sendinput`・`type_script_sendinput`・`send_input`）がすべて `ok`（ok=3 fail=5）。作者は TIP の知らせのポップアップも見た（TIP がサーバにつながらないと判断して入れた版のサーバを起こし、ホストが起こしたサーバは run 2 から `server_alive=no`）。実のアプリ（メモ帳・Notepad++）では変換できる（手順書の W1-6・W1-7 は 合）。サーバの準備（T010 の `ServerReady`）の後でも直の道は落ちるので、落ちるのは打鍵の渡し方で、サーバの準備ではない。

利用者の裁定（原文）:「(1) build-repair で T011（--perf の打鍵を SendInput に変える）を wave 1 に足す」。

今の `--perf`（T003・T010 が land した `windows-sekka/tsf-testhost/src/host/mod.rs` の `impl Tsf` の `measure`・`first_key`・`convert`・`ctrl_j_latency`・`type_letters`）は、打鍵をすべて `Tsf::send`・`Tsf::send_with`（`ITfKeystrokeMgr` に直に渡し、`KeyDown` の戻り値で TIP が食べたかを見る）で送る。`send_input` は修飾キーを押した後と本体のキーの後と修飾キーを離した後に毎回 `SETTLE`（100ms）だけメッセージループを回す。

憲章 IV の Windows の起動時間は「辞書サーバが動いている状態で、`ITfTextInputProcessor::Activate`から入力できる状態まで（パイプの接続を含む）」、遅延は「Ctrl-Jの`KeyDown`からcompositionの更新まで」。INTENT N6（judgment）: 計測の数値を良く見せるために測る範囲を黙って狭めない。E11（held-out）: 行の形を計測コードの単体テストで縛り、記録の行が出なかった run は同じコミットで再実行する（3 回続けて出なければ止めて作者に聞く）。

## Approach

- `--perf` の打鍵（最初の `K`、`Kanji` の残り、20語×3周の各語と Ctrl-J と Enter、Ctrl-J の 23 回の前の `Kanji` と Ctrl-J と Enter）を、すべて `SendInput` でメッセージループを通す送り手（名前は `perf_send`、`impl Tsf` か自由関数）で送る。`measure` から呼ばれる `--perf` の関数は `Tsf::send`・`Tsf::send_with` を呼ばない。spike（引数なし）の `run`・`type_script`・`run_sendinput`・`type_script_sendinput` と `send_input` は変えない（spike の比べ合わせ、A7 の記録を保つ）。
- 送る列は `perf.rs` の純粋な関数 `pub fn perf_key_sequence(vk: u16, shift: bool, ctrl: bool) -> Vec<(u16, bool)>`（`(仮想キー, 離すか)` の列: 修飾キーを押す〔Shift は `VK_LSHIFT` 0xA0、Ctrl は `VK_LCONTROL` 0xA2〕→ キーを押す → キーを離す → 修飾キーを押した逆の順に離す）が作り、`perf_send` はそれを1回の `SendInput` に入れる（修飾キーと本体の間に固定の `SETTLE` の待ちを入れない。固定の待ちを Activate や遅延の値に足さないため）。入らなかったとき（`SendInput` の数が合わない）は `environment: ...` の理由で `[PERF] fail`。
- `measure` の前（Activate の時計を始める前、Sekka 無しの `WorkingSetSize` を取る前でもよい）に、ホストの窓を前に出してキーボードのフォーカスを渡す（今の `bring_to_front` を使う）。前に出せなければ `[PERF] fail environment: ...`。`ServerReady` の待ちと `ActivateClock::start(&ServerReady)`（T010）、`host_without_sekka` → 時計 → `activate_profile` → 最初の `K` の順は変えない。
- TIP が食べたかの判断は、`KeyDown` の戻り値が無いので文書の状態で行う: 文字は、送った後に `wait_for`（`PERF_KEY_TIMEOUT`）の間に preedit の文字の数が増え composition が開いていること。増えなければ今の文言で `[PERF] fail <キー> went to the application instead of the TIP (no answer from the server?)`（送り直さない。遅い回を捨てない、N6）。Ctrl-J は今の `check_after_ctrl_j`、Enter は今の `check_after_enter`。
- Activate の値: 時計を始めてから最初の `K` が preedit に入ったのを見た時刻まで（今と同じ）。遅延: Ctrl-J の列を `SendInput` に入れる直前の時刻から、テキストストアが最初に文書の変化を見た時刻（`changed_at`）まで（入れる直前に `clear_changed` する）。23 回のうち先頭 3 回だけを捨てる（`latency_line`、変えない）。測るものを減らさない（N6）。
- 直の道が落ちる理由をコードで読めたら Log に書く（必須ではない。例: `SetKeyboardState` の修飾キーの状態と TIP の読み方、TIP の打鍵の上限と接続）。TIP・サーバは直さない（files の外）。TIP が入れた版のサーバを起こしてホストのサーバが落ちる件も、見えたら Log に書いて報告する。
- `perf.rs` の単体テスト（Linux でも走る）: 名前は `e11_perf_keys_` で始め、`perf_key_sequence` の列（修飾なしの `K`〔0x4B〕は押す・離すの2つ、Shift 付きの `K` は 0xA0 押す → 0x4B 押す → 0x4B 離す → 0xA0 離す、Ctrl-J は 0xA2 押す → 0x4A 押す → 0x4A 離す → 0xA2 離す）を縛る。T003・T010 の `e11_` のテストの期待は変えない。
- コメントは英語。`unsafe` は Win32 の呼び出しだけで直前に `// SAFETY:`。

## Interface contract

- 記録の行（T003 が定義し、T008 の手順書の「M027 の性能の記録」の欄と T009 の書き写しが読む）。値は 10 進、KiB は バイト ÷ 1024 の整数、ms は小数 3 桁、`tip_delta_kib`・`sum_kib` は負もありうる:
  ```
  [PERF] memory server_working_set_kib=<n> server_private_usage_kib=<n> host_without_sekka_kib=<n> host_with_sekka_kib=<n> tip_delta_kib=<n> sum_kib=<n> limit_kib=45000
  [PERF] activate ms=<x.xxx> limit_ms=200
  [PERF] latency count=23 dropped=3 median_ms=<x.xxx> max_ms=<x.xxx> limit_ms=100
  ```
  `tip_delta_kib = host_with_sekka_kib - host_without_sekka_kib`、`sum_kib = server_working_set_kib + tip_delta_kib`。判定（T009）: `sum_kib <= 45000`（45MB、MB は 1000 KiB と数える、Linux の `e2e/test_rss_budget.py` と同じ）、`activate ms <= 200`、`median_ms < 100` かつ `max_ms < 100`（E10）。測れなかったときは `[PERF] fail <理由>`。

## Intent coverage

- SC6

## Acceptance criteria

1. SC6（E11 held-out、N6 judgment）: `sekka-tsf-testhost.exe --perf` の打鍵（最初の `K`、`Kanji`、20語×3周、Ctrl-J の 23 回、Enter）がすべて `perf_send`（`perf.rs` の `perf_key_sequence` の列を1回の `SendInput` に入れ、メッセージループを通す）で送られ、`measure` から呼ばれる関数に `self.send(`・`self.send_with(` が無い。ホストの窓は時計の前に前に出る。T010 のサーバの準備の待ちと `ActivateClock::start(&ServerReady)` の順、Activate と遅延の測る範囲、`[PERF]` の3行の形は変わらない。文字が preedit に入らなければ送り直さず `[PERF] fail ... went to the application instead of the TIP ...`。`perf.rs` に `e11_perf_keys_` で始まるテストが1つ以上あり、T003・T010 の `e11_` のテストが通る。spike の `run`・`run_sendinput` の道は変わらない。Windows での証拠は、land の後の Windows の CI の run の `windows-sekka-tsf` ジョブのログに `[TSF-HOST] perf server-ready` の行と `[PERF]` の3行が出ること（出なければ E11 のとおり同じコミットで再実行し、3 回続けて出なければ止めて作者に聞く。wave review が run のログで見る）。

## Verify

```bash
set -e; export LC_ALL=C; P=windows-sekka/tsf-testhost/src/perf.rs ; H=windows-sekka/tsf-testhost/src/host/mod.rs ; test -f "$P"; test -f "$H"; grep -qE 'pub fn perf_key_sequence\(' "$P"; grep -qE 'fn perf_send\(' "$H"; grep -qE 'ActivateClock::start\(' "$H"; grep -qF '[TSF-HOST] perf server-ready ms=' "$P"; for k in '[PERF] memory' '[PERF] activate' '[PERF] latency' 'limit_kib=45000' 'dropped=3'; do grep -qF -- "$k" "$P" || { echo "perf.rs lacks $k"; exit 1; }; done; python3 - "$H" <<'PY'
import re, sys
src = open(sys.argv[1], encoding="utf-8").read()
start = src.index("fn measure(&self")
end = src.index("fn wait_for(", start)
perf = src[start:end]
assert "self.send(" not in perf and "self.send_with(" not in perf and ".send_with(" not in perf, "the --perf keys still go through ITfKeystrokeMgr directly"
assert "perf_send(" in perf, "the --perf keys do not use perf_send"
assert "ActivateClock::start(ready)" in perf or "ActivateClock::start(&" in perf, "the clock no longer waits for ServerReady"
spike = src[src.index("fn type_script(&self"):src.index("fn bring_to_front(")]
assert "self.send(stroke)" in spike and "send_input(stroke)" in spike, "the spike routes changed"
print("routes ok")
PY
nix develop --command bash -c 'set -euo pipefail; export CARGO_NET_OFFLINE=true; cd windows-sekka; cargo fmt --all --check; cargo clippy --offline --locked --workspace --all-targets -- -D warnings; cargo clippy --offline --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings; cargo test --offline --locked -p sekka-tsf-testhost; L="$(cargo test --offline --locked -p sekka-tsf-testhost -- --list 2>/dev/null)"; n="$(printf "%s\n" "$L" | grep -cE "(^|::)e11_perf_keys_[A-Za-z0-9_]*: test$" || true)"; [ "$n" -ge 1 ] || { echo "expected an e11_perf_keys_ test, got $n"; exit 1; }; m="$(printf "%s\n" "$L" | grep -cE "(^|::)e11_[A-Za-z0-9_]*: test$" || true)"; [ "$m" -ge 11 ] || { echo "expected the 10 earlier e11_ tests plus the new one, got $m"; exit 1; }; echo ok'
```

## Log

- 2026-12-12 — created by planner (build-repair, run 48927210386)
- 2026-12-12 — build_T011: `perf.rs` に純粋な `perf_key_sequence`（Shift 0xA0 → Ctrl 0xA2 → キー押す → 離す → 修飾キーを逆順に離す）と `e11_perf_keys_` のテスト4つを足した。`host/mod.rs` の `--perf` は `measure` の頭で `bring_to_front`（Sekka 無しの WorkingSetSize と時計の前）、打鍵はすべて自由関数 `perf_send`（列を1回の `SendInput` に入れる、`SETTLE` なし、数が合わなければ `inject` の `environment: ...`）。文字は `send_letter` が preedit の文字数の増加と composition を `wait_for` で待ち、来なければ送り直さず `... went to the application instead of the TIP (no answer from the server?)`。Ctrl-J は文書が `EXPECTED` になるのを待って `check_after_ctrl_j`、Enter は composition が閉じるのを待って `check_after_enter`。遅延は `clear_changed` → 時刻 → `perf_send(CTRL_J)` → `changed_at`。`ServerReady` → `ActivateClock::start(ready)` → `activate_profile` → 最初の `K` の順、`latency_line`、spike の `run`・`run_sendinput`・`send_input`・`send`・`send_with` は変えていない。
- 2026-12-12 — build_T011: 直の道が落ちる理由はコードからは確定できない。読めたこと: TIP（`tip/src/tsf/keys.rs` の `collect`）は修飾キーを `GetKeyState` で読み、それがスレッドのキーボード状態を入力キューに合わせ直すので、`SetKeyboardState` だけで置いた Shift・Ctrl はメッセージを通さない直の道では TIP に届かない可能性がある。ただ `fail` の文言は TestKeyDown/KeyDown が食べなかったこと（`tip/src/tsf/mod.rs` の `test_key` は client が無いと `unwrap_or(false)`）なので、TIP がホストのサーバにつながらなかった（入れた版のサーバを起こした件、run 2 からの `server_alive=no`）のが主因の可能性もある。TIP・サーバは files の外なので直していない。
- 2026-12-12 — build_T011: Verify（dispatch_driver verify）pass（routes ok、fmt・clippy 両ターゲット、23 テスト通過、e11_ 14 件・e11_perf_keys_ 4 件、ok）。Windows での証拠は land 後の CI の windows-sekka-tsf ジョブ。
- 2026-12-12 — orchestrator Verify (sidecar gsd-path-verify/task-t011-verify): pass, exit 0; output tail:
  ```
     Compiling windows-implement v0.60.2
     Compiling windows-interface v0.59.3
     Compiling sekka-settings v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t011-verify/windows-sekka/settings)
      Checking windows-core v0.62.2
      Checking windows-numerics v0.3.1
      Checking windows-future v0.3.2
      Checking windows-collections v0.3.2
      Checking windows v0.62.2
      Checking sekka v0.14.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t011-verify/libsekka)
      Checking sekka-config v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t011-verify/windows-sekka/config)
      Checking sekka-protocol v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t011-verify/windows-sekka/protocol)
      Checking sekka-imm-probe v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t011-verify/windows-sekka/imm-probe)
      Checking sekka-server v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t011-verify/windows-sekka/server)
      Checking sekka-tip v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t011-verify/windows-sekka/tip)
      Checking sekka-testsupport v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t011-verify/windows-sekka/testsupport)
      Checking sekka-tsf-testhost v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t011-verify/windows-sekka/tsf-testhost)
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 10.83s
     Compiling sekka-tsf-testhost v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t011-verify/windows-sekka/tsf-testhost)
      Finished `test` profile [unoptimized + debuginfo] target(s) in 0.22s
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
  ```
