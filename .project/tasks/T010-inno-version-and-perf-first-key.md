---
id: T010
title: build-repair — ルート CI の Inno Setup の版の確かめを実際に入った版で行い（6.5.4 でなければ落とす）、性能の記録（--perf）では、テスト用ホストが起こしたサーバがフル辞書で打鍵に答えられるようになってから Activate の時計を始める
wave: 1
deps: [T002, T003]
status: pending
agent: null
base: null
worktree: null
task_branch: null
files:
  - .github/workflows/ci.yml
  - tools/tests/test_windows_installer.py
  - windows-sekka/tsf-testhost/src/host/mod.rs
  - windows-sekka/tsf-testhost/src/perf.rs
---

# T010 — Inno Setup の版の確かめと、性能の記録のサーバの準備（build-repair）

## Context

wave 1 の T001〜T004 の land の後の Windows の CI の run 48923743527（使い捨てのブランチ `wip/m027-ci` の a20baef、https://github.com/YuSabo90002/sekka-workspace/actions/runs/48923743527）で、2つが落ちた。利用者の裁定（原文）:「(1) build-repair で T010（Inno Setup の版の確かめ方と性能の計測の最初の打鍵）を wave 1 に足し、T005 を T010 の後にする」。

1. ジョブ `windows-sekka (Rust, Windows)` の段 `Install Inno Setup`: choco は InnoSetup v6.5.4 を `C:\Program Files (x86)\Inno Setup 6` に入れたが、版の確かめが `Inno Setup 0.0.0.0 (C:\Program Files (x86)\Inno Setup 6\ISCC.exe)` と出して `Inno Setup is 0.0.0.0, not 6.5.4` で throw した。T002 が書いた段は `(Get-Item $iscc).VersionInfo.ProductVersion` で版を読むが、ISCC.exe のファイルの版の情報は 0.0.0.0 である。setup.exe は作られず、artifact `windows-sekka-setup` が無いので、作者の先行確認（T005）ができない。
2. ジョブ `windows-sekka TSF test host (spike, not a gate)` の段 `Record the performance with the full dictionary`（`target\release\sekka-tsf-testhost.exe --perf --master-dict "$dict"`）: 約 0.5 秒で `[PERF] fail Shift-K went to the application instead of the TIP (no answer from the server?) (server_alive=yes hello=ok foreground_sink=sekka)` を出した。原因の仮説（coder がコードで確かめる）: フル辞書（約 37MB）のサーバで、Activate の直後の最初の打鍵のサーバへの問い合わせが TIP の打鍵の上限（`windows-sekka/tip/src/client.rs` の `KEY_BUDGET` = 100ms）を超え、TIP がキーを素通しした（LESSONS 024: 上限のある1本の列に重い仕事を積むと最初の打鍵が上限を超える）。サーバは `await_hello` に Hello を返す前に `Owner::open` で辞書を開き終えている（`windows-sekka/server/src/owner.rs`）ので、辞書を開く待ちそのものではなく、最初の文脈の作成か最初の引き（mmap の読み込み）か TIP の接続のどれかが候補。同じジョブの段 `Run the TSF test host` の `ActivateProfile ... 0x80004005` は M023 からの既知の失敗で、この task とは関係ない。

サーバの側の既存の合図: `windows-sekka/server/src/owner.rs` の `Server::start` は owner スレッドが設定を読み辞書を開き終えてから戻り、パイプはその後に作られる（doc コメント「So a server that can be reached ... can also answer」）。テスト用ホストの `start_perf_server` はすでに `await_hello`（Hello に notice なしで答えるまで、`SERVER_START` = 15 秒）を待っている。run 48923743527 は `hello=ok` の後に落ちたので、Hello だけでは「最初の打鍵に上限内で答えられる」ことの合図にならない（最初の文脈の作成か最初の引きの mmap の読み込みが残っている、と見る。coder がコードで確かめる）。

測り方は T003 が land した `windows-sekka/tsf-testhost/src/host/mod.rs` の `Tsf::measure` と `Tsf::first_key`: Sekka 無しの `WorkingSetSize` → 時計を始める → `activate_profile` → `first_key`（`K` を送り、preedit に入るまでの時間が Activate の値）→ 20語×3周 → メモリ → Ctrl-J の 23 回。`first_key` は最初の `K` が素通しされると直ちに失敗にする。

憲章 IV の Windows の起動時間は（orchestrator が憲章と照らした訂正: 時計の前にサーバの準備を待つのは測る範囲を狭めることではなく、定義の前提である）「辞書サーバが動いている状態で、`ITfTextInputProcessor::Activate` から入力できる状態まで（パイプの接続を含む）」。INTENT N6（judgment）: 計測の数値を良く見せるために測る範囲を黙って狭めない（辞書の mmap を外す・遅い回を捨てる）。E11（held-out、T003 の `e11_` のテスト）: 行の形を計測コードの単体テストで縛り、記録の行が出なかった run は同じコミットで再実行する。

## Approach


- まず原因をコードで確かめ、Log に書く: サーバが辞書を開き終える時期と合図（`windows-sekka/server/src/owner.rs` の `Server::start`、`windows-sekka/server/src/main.rs`）、最初の文脈の作成と最初の打鍵の処理（`windows-sekka/server/src/owner.rs`）、TIP が Activate とフォーカスでサーバにつなぐ時期と打鍵の上限（`windows-sekka/tip/src/client.rs` の `KEY_BUDGET`・`windows-sekka/tip/src/launch.rs`）、テスト用ホストの順（`windows-sekka/tsf-testhost/src/host/mod.rs`）。どれが 100ms を超えうるかを、読んだ行を挙げて書く。
- Inno Setup の版（ci.yml の段 `Install Inno Setup`）: 版を ISCC.exe のファイルの版の情報（`VersionInfo`）で読むのをやめ、実際に入った版を読む。読み方は、アンインストールのレジストリの項目（`Inno Setup 6_is1` の `DisplayVersion`、64 ビットの Windows では WOW6432Node の下）か、`ISCC.exe` を動かしたときの最初の行の版のどちらか。読んだ版を `Write-Output` でログに出し、`$env:INNO_SETUP_VERSION`（6.5.4）と一致しなければ throw する（版を読めなかったときも throw する。黙って通さない）。choco の行と `INNO_SETUP_VERSION` の固定の1か所は変えない。setup.exe を作る段は変えない。
- `tools/tests/test_windows_installer.py` の `test_ci_installs_pinned_inno_setup` を新しい読み方に合わせる（`VersionInfo` を使わない、`DisplayVersion` か `ISCC.exe` の出力のどちらかを読む、`$env:INNO_SETUP_VERSION` と比べて throw する、ログに出す）。ほかのテストの期待は変えない。
- 性能の記録のサーバの準備（憲章 IV「辞書サーバが動いている状態で」、SYNTHESIS「メモリと起動時間の測り方と上限」の「サーバが動いている前提で」）: `measure` で Sekka 無しの `WorkingSetSize` を取る前、Activate の時計を始める前に、テスト用ホストが起こしたサーバがフル辞書で打鍵に答えられるようになるまで待つ（上限 30 秒）。既存の合図（Hello に notice なしで答える）がコードの上で「辞書を開き終え、最初の打鍵に上限内で答えられる」ことまで意味するならそれを使い、意味しない（上の確かめで最初の文脈の作成や最初の引きが残る）なら、TIP の接続とは別の、ホスト自身のパイプの接続で準備の確かめ（例: 自分の文脈に `ProcessKey` を1つ送って `KEY_BUDGET` 以内に答えが返るまで繰り返し、終わったら `Reset` して接続を閉じる）を行う。測る TIP の接続・文脈には触れない。30 秒で準備ができなければ `[PERF] fail <理由>` で終わる。
- サーバの起動から準備ができるまでの時間（と確かめの回数）は、`perf.rs` の純粋な関数が作る行 `[TSF-HOST] perf server-ready ms=<x.xxx> probes=<n>` で、`[PERF]` の3行の前に必ず1行出す（記録だけ、上限なし。`[PERF]` の行の形は変えない。T008・T009 は `[PERF]` の行だけを読む）。
- Activate の時計は準備の後にしか始められない形にする: `perf.rs` に、準備ができたことを表す値（例: `ServerReady`、準備を待つ関数だけが作る）を受け取って初めて始まる時計（例: `ActivateClock::start(&ServerReady)`）を置き、`measure` の `let started = Instant::now();` をそれに置き換える。時計の値は時計を始めてから最初の `K` が preedit に入るまでで、準備の時間を含まない。
- 準備の後でも最初の `K` が素通しされたら、今のとおり `[PERF] fail ... went to the application instead of the TIP ...` で終わる（送り直しの繰り返しは置かない。遅い回を捨てない、N6）。原因が製品の側（起動直後の最初の打鍵が実際に素通しされる）だと分かったら、Log と task の報告に書く（wave review と orchestrator に回す。TIP・サーバを直すのはこの task ではない、files の外）。
- `perf.rs` の単体テスト（Linux でも走る）: 名前は `e11_` で始め、(a) `e11_server_ready_` で始まるテストで行 `[TSF-HOST] perf server-ready ms=<x.xxx> probes=<n>` の形（`ms=0.000 probes=0`、123.456ms と 3 回）を、(b) `e11_activate_clock_` で始まるテストで「時計は準備の値なしには始まらず、始まった時刻は準備ができた時刻より前にならない（時計の値に準備の時間が入らない）」を縛る。T003 の `e11_` のテストの期待は変えない。
- ci.yml の `windows-sekka-tsf` ジョブの段は変えない（合否に入らない `continue-on-error: true`、`needs: master-dict`、`--perf --master-dict`）。
- コメントは英語。`unsafe` を足さない。

## Interface contract

- setup.exe（T002 が定義し、T004・T007・T008 が使う）: `windows-sekka/installer/sekka.iss` から作る `sekka-<windows-sekka の版>-setup.exe`（いまは `sekka-0.1.0-setup.exe`）、artifact `windows-sekka-setup`。配置は `{app}` = `{commonpf64}\Sekka`（`C:\Program Files\Sekka`。`sekka_tip.dll`・`sekka-server.exe`・`sekka-settings.exe`・`master-dict.db`・`LICENSE`・`DICTIONARY`）と、x86 の TIP の `{commonpf32}\Sekka`（`C:\Program Files (x86)\Sekka`。`sekka_tip.dll`）。HKLM の Run の値の名前は `Sekka`。スタートメニューの項目の名前は「Sekka の設定」。T004・T008 の手順書がこの名前を書く。
- 記録の行（T003 が定義し、T008 の手順書の「M027 の性能の記録」の欄と T009 の書き写しが読む）。値は 10 進、KiB は バイト ÷ 1024 の整数、ms は小数 3 桁、`tip_delta_kib`・`sum_kib` は負もありうる:
  ```
  [PERF] memory server_working_set_kib=<n> server_private_usage_kib=<n> host_without_sekka_kib=<n> host_with_sekka_kib=<n> tip_delta_kib=<n> sum_kib=<n> limit_kib=45000
  [PERF] activate ms=<x.xxx> limit_ms=200
  [PERF] latency count=23 dropped=3 median_ms=<x.xxx> max_ms=<x.xxx> limit_ms=100
  ```
  `tip_delta_kib = host_with_sekka_kib - host_without_sekka_kib`、`sum_kib = server_working_set_kib + tip_delta_kib`。判定（T009）: `sum_kib <= 45000`（45MB、MB は 1000 KiB と数える、Linux の `e2e/test_rss_budget.py` と同じ）、`activate ms <= 200`、`median_ms < 100` かつ `max_ms < 100`（E10）。測れなかったときは `[PERF] fail <理由>`。

## Intent coverage

- SC6
- SC8

## Acceptance criteria


1. SC8: ルート CI の `windows-sekka` ジョブの段 `Install Inno Setup` が、ISCC.exe のファイルの版の情報（`VersionInfo`）でなく、アンインストールのレジストリの `DisplayVersion` か `ISCC.exe` の出力から実際に入った版を読んでログに出し、`$env:INNO_SETUP_VERSION`（6.5.4）と一致しないとき・読めないときに throw する。`tools/tests/test_windows_installer.py` の `test_ci_installs_pinned_inno_setup` がこれを縛り、通る。Windows での証拠は、land の後の Windows の CI の run の `windows-sekka` ジョブで、この段が 6.5.4 を出して通り、artifact `windows-sekka-setup` に `sekka-0.1.0-setup.exe` が上がること（wave review が run のログで見る）。
2. SC6（E11 held-out、N6 judgment、憲章 IV の前提「辞書サーバが動いている状態で」）: `sekka-tsf-testhost.exe --perf` が、Sekka 無しの `WorkingSetSize` を取る前・Activate の時計を始める前に、起こしたサーバがフル辞書で打鍵に答えられるようになるまで待ち（上限 30 秒、TIP の接続には触れない）、その時間を `[TSF-HOST] perf server-ready ms=<x.xxx> probes=<n>` の行で `[PERF]` の行の前に出す。Activate の時計は準備の値を受け取って初めて始まり（`perf.rs` の `e11_activate_clock_` で始まるテストが縛る）、準備の後に最初の `K` が素通しされたら送り直さず `[PERF] fail` で終わる。`[PERF]` の3行の形は変わらない。`e11_server_ready_` で始まるテストが行の形を縛り、T003 の `e11_` のテストが通る。原因の確かめ（読んだ行）が Log にある。Windows での証拠は、land の後の Windows の CI の run の `windows-sekka-tsf` ジョブのログに `[TSF-HOST] perf server-ready` の行と `[PERF]` の3行が出ること（出なければ E11 のとおり同じコミットで再実行する。wave review が run のログで見る）。

## Verify

```bash
set -e; export LC_ALL=C; P=windows-sekka/tsf-testhost/src/perf.rs ; H=windows-sekka/tsf-testhost/src/host/mod.rs ; T=tools/tests/test_windows_installer.py ; test -f "$P"; test -f "$H"; test -f "$T"; grep -qF '[TSF-HOST] perf server-ready ms=' "$P"; grep -qF 'probes=' "$P"; grep -qE 'ActivateClock::start\(' "$H"; grep -qE 'ServerReady' "$H"; ! grep -qE 'let[[:space:]]+started[[:space:]]*=[[:space:]]*Instant::now\(\)' "$H"; grep -qF 'went to the application instead of the TIP' "$H"; for k in '[PERF] memory' '[PERF] activate' '[PERF] latency' 'limit_kib=45000' 'dropped=3'; do grep -qF -- "$k" "$P" || { echo "perf.rs lacks $k"; exit 1; }; done; nix develop --command bash -c 'set -euo pipefail; export CARGO_NET_OFFLINE=true; python3 - <<"PY"
import re, yaml
job = yaml.safe_load(open(".github/workflows/ci.yml"))["jobs"]["windows-sekka"]
assert str(job["env"]["INNO_SETUP_VERSION"]) == "6.5.4", job["env"]
names = [s.get("name", "") for s in job["steps"]]
run = job["steps"][names.index("Install Inno Setup")]["run"]
assert "VersionInfo" not in run, "the version must not come from the ISCC.exe file version (0.0.0.0)"
assert "DisplayVersion" in run or re.search(r"&\s*\$iscc", run), "no real version read (DisplayVersion or the ISCC.exe output)"
assert "$env:INNO_SETUP_VERSION" in run.split("choco install", 1)[1].split("\n", 1)[1], "the read version is not compared"
assert "throw" in run and "Write-Output" in run
tsf = yaml.safe_load(open(".github/workflows/ci.yml"))["jobs"]["windows-sekka-tsf"]
assert tsf.get("continue-on-error") is True
assert any("--perf" in s.get("run", "") and "--master-dict" in s.get("run", "") for s in tsf["steps"])
print("ci ok")
PY
python3 -m pytest -p no:cacheprovider -q tools/tests/test_windows_installer.py
cd windows-sekka; cargo fmt --all --check; cargo clippy --offline --locked --workspace --all-targets -- -D warnings; cargo clippy --offline --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings; cargo test --offline --locked -p sekka-tsf-testhost; L="$(cargo test --offline --locked -p sekka-tsf-testhost -- --list 2>/dev/null)"; for pre in e11_server_ready_ e11_activate_clock_; do n="$(printf "%s\n" "$L" | grep -cE "(^|::)${pre}[A-Za-z0-9_]*: test$" || true)"; [ "$n" -ge 1 ] || { echo "expected a ${pre} test, got $n"; exit 1; }; done; m="$(printf "%s\n" "$L" | grep -cE "(^|::)e11_[A-Za-z0-9_]*: test$" || true)"; [ "$m" -ge 9 ] || { echo "expected T003 e11_ tests plus the two new ones, got $m"; exit 1; }; echo ok'
```

## Log

- 2026-12-12 — created by planner (build-repair, run 48923743527)
- 2026-12-12 — planner: orchestrator の憲章 IV との照合で (b) を訂正（送り直しをやめ、Activate の時計の前にサーバの準備を待つ）
