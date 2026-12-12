---
id: T003
title: TSF のテスト用ホストに、フル辞書の定常状態での性能の記録の行 [PERF]（サーバの WorkingSetSize・PrivateUsage と TIP の増分、Activate から入力できるまで、Ctrl-J の KeyDown から composition の更新まで）を足し、合否に入らない windows-sekka-tsf ジョブで出す
wave: 1
deps: [T001, T002]
status: done
agent: build_T003
base: 6a2bb0bd643cbcfa2ee46d577a68f95c035c888f
worktree: null
task_branch: null
files:
  - windows-sekka/tsf-testhost/src/perf.rs
  - windows-sekka/tsf-testhost/src/main.rs
  - windows-sekka/tsf-testhost/src/script.rs
  - windows-sekka/tsf-testhost/src/host/mod.rs
  - windows-sekka/tsf-testhost/src/host/store.rs
  - windows-sekka/tsf-testhost/Cargo.toml
  - .github/workflows/ci.yml
---

# T003 — 性能の記録の行

## Context

SYNTHESIS「メモリと起動時間の測り方と上限」（憲章 IV の Windows の数値、M027 で計測する）: サーバの `GetProcessMemoryInfo` の `WorkingSetSize`・`PrivateUsage`、テスト用ホストの Sekka 有り無しの `WorkingSetSize` の差（TIP の増分）、サーバ起動済みでの `ITfTextInputProcessor::Activate` から入力できるまで（パイプの接続を含む、`QueryPerformanceCounter`）、Ctrl-J の `KeyDown` から composition の更新まで 23 回で先頭 3 回を捨てた中央値と最大値。フル辞書の定常状態（20語×3周の変換の後）で、記録専用の行に出す。上限は「サーバの Working Set + TIP の増分」45MB 以下・Activate 200ms 以下・遅延 100ms 未満。記録の行は合否に入らない `windows-sekka-tsf` ジョブ（`continue-on-error: true` の spike）に出す（INTENT Q2 (a)）。TSF のテスト用ホスト `windows-sekka/tsf-testhost`（`windows-sekka/tsf-testhost/src/main.rs`・`windows-sekka/tsf-testhost/src/script.rs`〔純粋な部分、Linux でも単体テストが走る〕・`windows-sekka/tsf-testhost/src/host/mod.rs`〔小さな辞書を書いてサーバを起こし、TSF のスレッドで `ITfKeystrokeMgr` で打鍵を流す〕・`windows-sekka/tsf-testhost/src/host/store.rs`〔テキストストア〕）は今、`[TSF-HOST]` の行を出すだけで、性能の計測は無い。Linux の前例は `e2e/test_rss_budget.py`（`[RSS]` の行、記録専用、MB は 1000 KiB と数える）。T001 が artifact `sekka-master-dict`（フル辞書）とジョブ `master-dict` を用意する。

## Approach

- 新しいモード: `sekka-tsf-testhost.exe --perf --master-dict <PATH>`。引数なしの今の動き（小さな辞書・`[TSF-HOST]` の run と sendinput と summary、終了コード）は変えない。`--perf` は指定の辞書でサーバ（ホストのフォルダの `sekka-server.exe`、利用者辞書は一時フォルダ）を起こして入力できるようにした後で計る。
- 測り方（N6、judgment: 「記録の行が `WorkingSetSize` と `PrivateUsage` の生の値と、23 回のうち先頭 3 回だけを捨てた中央値と最大値を出していることを最終レビューがコードで確かめる」）:
  - Sekka 無しの基準: Sekka のプロファイルを Activate する前のホスト自身の `WorkingSetSize`。
  - 定常状態: 20語の変換（大文字を含むローマ字 + Ctrl-J + Enter）を 3 周。20語は `script.rs` に置く（`e2e/test_rss_budget.py` の語を写してよい）。
  - その後に、サーバのプロセス（ホストが起こした子のハンドル）とホスト自身の `GetProcessMemoryInfo`（`PROCESS_MEMORY_COUNTERS_EX` の `WorkingSetSize`・`PrivateUsage`）を取る。TIP の増分 = 定常のホストの `WorkingSetSize` − 基準。和 = サーバの `WorkingSetSize` + TIP の増分。辞書の mmap を外す・遅い回を捨てるなど、測る範囲を黙って狭めない。
  - Activate: サーバが動いている状態で、プロファイルの Activate を呼ぶ直前から、最初の打鍵（`K`）がプリエディットに入ったと分かるまで（パイプの接続を含む）を `Instant`（Windows では QueryPerformanceCounter）で測る。
  - 遅延: `Kanji` を打った後の Ctrl-J の `KeyDown` を `ITfKeystrokeMgr` に渡す直前から、テキストストアが composition の更新（文書の変化）を受けるまで。23 回測り、先頭 3 回だけを捨てた 20 回の中央値と最大値。各回の後は Enter か Esc でプリエディットを空にする。
- 行の形と集計は新しい純粋なモジュール `windows-sekka/tsf-testhost/src/perf.rs` に置き（`main.rs` に `mod perf;`、非 Windows では `script` と同じく `#[cfg_attr(not(windows), allow(dead_code))]`）、Linux でも走る単体テスト（名前は `e11_` で始め、3つ以上）で縛る: 3つの行の文字列が Interface contract のとおり、和と増分の計算、23 個の値から先頭 3 個だけを捨てた中央値（偶数個は真ん中の2つの平均）と最大値（捨てた 3 個に最大があっても使わない、残りの最大を使う）、値の個数が 23 でなければ行を作らない（Err）。計測の Win32 の部分（`GetProcessMemoryInfo`・時間の取り方）は `host/` に置く。`unsafe` は Win32 の呼び出しだけで直前に `// SAFETY:`（憲章 I）。
- 測れなかったとき（サーバが起きない・プロファイルが Activate できない・変換が起きない）は `[PERF] fail <理由>` を1行出して 0 以外で終わる。上限を超えたかどうかで終了コードを変えない（記録専用。判定は人が行う、E10・T009）。
- `windows-sekka/tsf-testhost/Cargo.toml` の `windows` に要る feature（`Win32_System_ProcessStatus`・`Win32_System_Threading` など）を足す（`Cargo.lock` は変わらない）。
- ルート CI の `windows-sekka-tsf` ジョブ: `needs: master-dict` を足し、`actions/download-artifact@v4` で `sekka-master-dict` を `windows-sekka/target/master-dict/` に取り、今の「Run the TSF test host」の段の後に `target\release\sekka-tsf-testhost.exe --perf --master-dict <その絶対パス>` の段（`timeout-minutes` 付き）を足す。`continue-on-error: true` と既存の段（ビルド・登録・今のテスト用ホスト・`if: always()` の登録の解除）は残す（INTENT Scope: out「TSF のテスト用ホストを合否に入れること」）。ジョブのコメントに `[PERF]` の行が記録専用であることを英語で書く。ほかのジョブは変えない。
- 計測の値をファイル・ネットワークに出さない。標準出力の `[PERF]` の行だけ。

## Interface contract


- 記録の行（T003 が定義し、T008 の手順書の「M027 の性能の記録」の欄と T009 の書き写しが読む）。値は 10 進、KiB は バイト ÷ 1024 の整数、ms は小数 3 桁、`tip_delta_kib`・`sum_kib` は負もありうる:
  ```
  [PERF] memory server_working_set_kib=<n> server_private_usage_kib=<n> host_without_sekka_kib=<n> host_with_sekka_kib=<n> tip_delta_kib=<n> sum_kib=<n> limit_kib=45000
  [PERF] activate ms=<x.xxx> limit_ms=200
  [PERF] latency count=23 dropped=3 median_ms=<x.xxx> max_ms=<x.xxx> limit_ms=100
  ```
  `tip_delta_kib = host_with_sekka_kib - host_without_sekka_kib`、`sum_kib = server_working_set_kib + tip_delta_kib`。判定（T009）: `sum_kib <= 45000`（45MB、MB は 1000 KiB と数える、Linux の `e2e/test_rss_budget.py` と同じ）、`activate ms <= 200`、`median_ms < 100` かつ `max_ms < 100`（E10）。測れなかったときは `[PERF] fail <理由>`。
- マスター辞書の artifact（T001 が定義し、T002・T003 が使う）: ルート CI のジョブ `master-dict`（ubuntu-latest）が artifact `sekka-master-dict` を上げ、その根に `master-dict.db` がある。Windows のジョブ（`windows-sekka`・`windows-sekka-tsf`）は `needs: master-dict` と `actions/download-artifact@v4`（`name: sekka-master-dict`）で取り、`windows-sekka/target/master-dict/` の下に `master-dict.db` として置く（`windows-sekka` ジョブの iscc はここから同梱する）。

## Intent coverage

- SC6

## Acceptance criteria

1. SC6（E11 held-out、ruling「`windows-sekka-tsf` ジョブは合否に入らず不安定でありうる。記録の行が出なかった run は同じコミットで再実行し、行が出た run で判定する。3 回続けて出なければ止めて作者に聞く。行の形（`[PERF]` などの接頭辞、項目名、単位）を計測コードの単体テストで縛る」）: `windows-sekka/tsf-testhost/src/perf.rs` の単体テスト `e11_*`（3つ以上、Linux でも走る）が3つの `[PERF]` の行の形（接頭辞・項目名・単位・上限）と、和と増分の計算、23 回のうち先頭 3 回だけを捨てた中央値と最大値（N6）を縛り、緑。
2. SC6: `sekka-tsf-testhost.exe --perf --master-dict <PATH>` がフル辞書の定常状態（20語×3周）の後に、サーバの `WorkingSetSize`・`PrivateUsage`（`GetProcessMemoryInfo` の生の値）、Sekka 有り無しのホストの `WorkingSetSize`、Activate から入力できるまで、Ctrl-J の `KeyDown` から composition の更新までを測って3つの行を出す。`windows-sekka-tsf` ジョブが `needs: master-dict` で辞書を取り、その段を走らせ、`continue-on-error: true` のまま。引数なしの今の動きは変わらない。

## Verify

```bash
set -e; export LC_ALL=C; P=windows-sekka/tsf-testhost/src/perf.rs ; test -f "$P"; for k in '[PERF] memory' '[PERF] activate' '[PERF] latency' 'limit_kib=45000' 'limit_ms=200' 'limit_ms=100' 'server_private_usage_kib' 'tip_delta_kib' 'dropped=3'; do grep -qF -- "$k" "$P" || { echo "perf.rs lacks $k"; exit 1; }; done; grep -rqF 'GetProcessMemoryInfo' windows-sekka/tsf-testhost/src ; grep -rqF 'PrivateUsage' windows-sekka/tsf-testhost/src ; grep -qE '^[[:space:]]*(pub[[:space:]]+)?mod perf;' windows-sekka/tsf-testhost/src/main.rs ; grep -rqF -- '--perf' windows-sekka/tsf-testhost/src ; nix develop --command bash -c 'set -euo pipefail; export CARGO_NET_OFFLINE=true; python3 - <<"PY"
import yaml
jobs = yaml.safe_load(open(".github/workflows/ci.yml"))["jobs"]
job = jobs["windows-sekka-tsf"]
assert job.get("continue-on-error") is True, "the TSF job must stay out of the gate"
needs = job.get("needs") or []
needs = [needs] if isinstance(needs, str) else needs
assert "master-dict" in needs, needs
steps = job["steps"]
assert any("download-artifact" in s.get("uses", "") and s.get("with", {}).get("name") == "sekka-master-dict" for s in steps), "no master dictionary download"
runs = [s.get("run", "") for s in steps]
assert any("sekka-tsf-testhost" in r and "--perf" in r and "--master-dict" in r for r in runs), "no perf step"
assert any("sekka-tsf-testhost" in r and "--perf" not in r for r in runs), "the plain test host step is gone"
print("ci ok")
PY
cd windows-sekka; cargo fmt --all --check; cargo clippy --offline --locked --workspace --all-targets -- -D warnings; cargo clippy --offline --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings; cargo test --offline --locked --workspace; L="$(cargo test --offline --locked -p sekka-tsf-testhost -- --list 2>/dev/null)"; n="$(printf "%s\n" "$L" | grep -cE "(^|::)e11_[A-Za-z0-9_]*: test$" || true)"; [ "$n" -ge 3 ] || { echo "expected at least 3 e11_ tests, got $n"; exit 1; }; echo ok'
```
<!-- 手元では行の形と集計の単体テスト（E11・N6）、Windows のターゲットの clippy、CI の定義を確かめる。実の値（SC6）は Windows の CI の windows-sekka-tsf ジョブのログの [PERF] の行が証拠で、T009 が書き写して上限と比べる。 -->

Heavy: yes

## Log

- 2026-12-12 — created by planner
- 2026-12-12 — build_T003: `perf.rs`（`--perf --master-dict` の引数、`[PERF] memory/activate/latency/fail` の行、KiB = バイト ÷ 1024、増分と和、23 個から先頭 3 個だけを捨てた中央値（偶数は真ん中2つの平均）と最大値、23 個でなければ Err。単体テスト `e11_*` 7 つ）を足し、`main.rs` に `mod perf;` と引数の振り分け（引数なしは今の動きのまま）。`host/mod.rs` に `perf_main`: 指定の辞書でサーバを子プロセス（`Command`、CREATE_NO_WINDOW、利用者辞書は一時フォルダ）で起こし、TSF を起こした後・プロファイルの Activate の前にホストの `WorkingSetSize`、Activate の直前から `K` がプリエディット（composition）に入るまで、20語（`script.rs` の `WORDS`、e2e と同じ）×3周の変換、サーバ（子のハンドル）とホストの `GetProcessMemoryInfo`（`PROCESS_MEMORY_COUNTERS_EX` の生の `WorkingSetSize`・`PrivateUsage`）、`Kanji` の後の Ctrl-J を `ITfKeystrokeMgr::KeyDown` に渡す直前から `store.rs` の `Document` が最初の文書の変化を記録するまでを 23 回（各回 Enter で確定）。測れなければ `[PERF] fail <理由>` で 0 以外、上限では終了コードを変えない。Cargo.toml に `Win32_System_ProcessStatus`・`Win32_System_Threading`（Cargo.lock 不変）。ci.yml の `windows-sekka-tsf` に `needs: master-dict`・辞書の download・`--perf` の段（`if: !cancelled() && 登録が成功`、`timeout-minutes: 10`、今のテスト用ホストが落ちても走る）とコメント、`continue-on-error: true` と既存の段はそのまま。Verify（dispatch_driver verify）: pass（exit 0）。tools/tests 233 passed。Windows の実の値は CI の run が証拠。
- 2026-12-12 — orchestrator Verify (sidecar gsd-path-verify/task-t003-verify): pass, exit 0; output tail:
  ```
       Running tests/appcontainer.rs (target/debug/build/sekka-server/a38ea6df82b34ce6/out/appcontainer-a38ea6df82b34ce6)
       Running tests/candidates.rs (target/debug/build/sekka-server/87edd450b3b97dda/out/candidates-87edd450b3b97dda)
       Running tests/full_dict.rs (target/debug/build/sekka-server/534d4805635d4ef3/out/full_dict-534d4805635d4ef3)
       Running tests/registration.rs (target/debug/build/sekka-server/e2c115bb69900857/out/registration-e2c115bb69900857)
       Running tests/reload.rs (target/debug/build/sekka-server/cd12c86924bdf2f0/out/reload-cd12c86924bdf2f0)
       Running tests/sessions.rs (target/debug/build/sekka-server/31f7200a793fd698/out/sessions-31f7200a793fd698)
       Running tests/settings.rs (target/debug/build/sekka-server/eed67b8d0f8734cf/out/settings-eed67b8d0f8734cf)
       Running unittests src/lib.rs (target/debug/build/sekka-settings/8a7238ab8b03d5f8/out/sekka_settings-8a7238ab8b03d5f8)
       Running unittests src/main.rs (target/debug/build/sekka-settings/a6cdc26ce4ffc692/out/sekka_settings-a6cdc26ce4ffc692)
       Running tests/keyname.rs (target/debug/build/sekka-settings/904f19b1c656ec98/out/keyname-904f19b1c656ec98)
       Running tests/resource.rs (target/debug/build/sekka-settings/65bb2cfb1c62ee6b/out/resource-65bb2cfb1c62ee6b)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/24eda44bf2991a6a/out/sekka_tip-24eda44bf2991a6a)
       Running tests/client.rs (target/debug/build/sekka-tip/aacab609fd99bfab/out/client-aacab609fd99bfab)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_config
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_settings
     Doc-tests sekka_tip
  ```
