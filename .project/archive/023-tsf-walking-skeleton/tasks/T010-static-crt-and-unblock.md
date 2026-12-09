---
id: T010
title: windows-sekka の C ランタイムを静的にリンクし、CI で動的な CRT の import を落とし、手順書に Unblock-File と SmartScreen の注記を足す
wave: 5
deps: [T004, T005, T006, T008]
status: done
agent: build_T010
base: 35b8f21aaa9bdf382a730566e93c72a7766404ad
worktree: null
task_branch: null
files:
  - windows-sekka/.cargo/config.toml
  - .github/workflows/ci.yml
  - tools/tests/test_public_workflows.py
  - windows-sekka/docs/manual-check.md
---

# T010 — windows-sekka の C ランタイムを静的にリンクし、CI で動的な CRT の import を落とし、手順書に Unblock-File と SmartScreen の注記を足す

## Context

final review（Reviewed HEAD 1917fe22a881ab8565488a99227e99c5f8fca450）の patch。この task は PATCH-FINDINGS.md の **P002**（final-gap-3.md）・**P003**（FINAL.md SC2）をまとめて直す。2つは同じ原因（CI がビルドした `sekka_tip.dll`・`sekka-server.exe` が MSVC の C ランタイムを動的にリンクし、再頒布可能パッケージの無い新しい Windows 11 で `regsvr32` が失敗する）と同じファイル（cargo の設定・`ci.yml`・手順書）に帰着するので1つの task にした。利用者の裁定は verbatim で「最終レビューを始めて。crt-static は (a)」— (a) は C ランタイムを静的にリンクする案。署名は範囲外（INTENT Scope out「公開ミラー・リリース・署名…（M006）」、program SYNTHESIS 決定「署名」: 最初は未署名で出し、SmartScreen の警告と回避の手順を書く）で、SmartScreen の警告は accept risk。手順書 `windows-sekka/docs/manual-check.md` はこの task だけが変える（T009 は触らない）ので、P001 の Fix direction (1) が求める修飾の読み取りの比較の記録欄もこの task が足す。

各 finding の Evidence（verbatim）:

- **P002**（`.project/review/final-gap-3.md`、Risk: CI がビルドした sekka_tip.dll と sekka-server.exe（artifact windows-sekka-x64）を、手順書の準備どおりに新しい Windows 11 x64 に置いて regsvr32 で登録し、起動できること）: CI がビルドした sekka_tip.dll と sekka-server.exe は MSVC の C ランタイム（`VCRUNTIME140.dll` と `api-ms-win-crt-*.dll`）を動的にリンクしている。そのため、手順書の準備どおりに新しい Windows 11 x64 に置くと `regsvr32` が「指定されたモジュールが見つかりません」で失敗する。作者の実環境で再現し、再頒布可能パッケージを入れると成功したことで原因が確かめられた。リポジトリには crt-static の設定も、CI で import を確かめる段も、手順書に再頒布可能パッケージの前提も無く、SC2 の「手順書どおり登録すると」は成り立たない。あわせて、未署名で Mark of the Web 付きの sekka-server.exe は SmartScreen に止められるが、手順書には `Unblock-File` の段が無い（A8 は記録欄だけ）。署名そのものは範囲外で、警告は accept risk。
- **P003**（`.project/review/FINAL.md`、SC2）: 手順書どおりでは新しい Windows で登録が失敗する（gap 3 blocked）。E2・N5 の手確認の記録も無い。

P002 の Fix direction（要約）: `[target.x86_64-pc-windows-msvc] rustflags = ["-C", "target-feature=+crt-static"]` を足す（公開ミラーの単独ビルドでも効かせるなら `windows-sekka/.cargo/config.toml` に）。CI の `windows-sekka` ジョブで release ビルドの後・upload の前に、release ビルドの `sekka_tip.dll` と `sekka-server.exe` の import を調べ、`VCRUNTIME*` か `api-ms-win-crt-*` があれば失敗させる段を足す。手順書の準備 2 か 4 に `Unblock-File`（`Get-ChildItem "C:\Program Files\Sekka" | Unblock-File`）を足し、未署名のため SmartScreen の警告が出うることを1行で注記する（署名は M006）。新しい VM で準備 1〜5 をやり直し、再頒布可能パッケージを入れずに `regsvr32` が通ることを記録欄に残す（作者の操作）。

## Approach

- crt-static の設定は `windows-sekka/.cargo/config.toml`（新規）に置く: `[target.x86_64-pc-windows-msvc]` の `rustflags = ["-C", "target-feature=+crt-static"]`。理由: windows-sekka は公開ミラーで単独でビルドされ（ルートの `.cargo/config.toml` はどの公開サブツリーにも入らない）、モノレポの中で `windows-sekka/` から cargo を走らせてもこのファイルとルートの `[patch]` の両方が読まれる。ルートの `.cargo/config.toml` は変えない（`[patch]` だけのまま）。target で絞るので、Linux の libsekka・fcitx5-sekka・windows-sekka のホストのビルドとテストには効かない。`[build]` の `rustflags` や環境変数 `RUSTFLAGS` を使わない（target の表を上書きしてしまう）。ファイルの先頭に英語のコメント（理由: 新しい Windows には VC++ の再頒布可能パッケージが無い）。
- `.github/workflows/ci.yml` の `windows-sekka` ジョブで、`Build (release)` の後・`Upload the Windows binaries` の前に段（name に `C runtime` を含める）を足す: release ビルドの `sekka_tip.dll` と release ビルドの `sekka-server.exe` の import の一覧（`dumpbin /dependents`、または windows-latest にある `objdump -p` など、ランナーで確実に動くもの）を出し、大文字小文字を無視して `VCRUNTIME` か `api-ms-win-crt-` を import していたら 0 以外で終わる。ファイルが無いときも失敗にする。一覧はログに残す。他の段・他のジョブ・`on:`・job の並びは変えない（T002・T004・T006 の Verify が base の6つの job と `on:`、`windows-sekka` の既存の段の中身、job の並びを見ている）。`windows-sekka-tsf` ジョブの release ビルドも同じ `windows-sekka/.cargo/config.toml` で static になるが、そのジョブは変えない。
- `tools/tests/test_public_workflows.py` に、ルート ci.yml の `windows-sekka` ジョブにこの段があり、`Build (release)` より後・upload より前に並び、run に `VCRUNTIME` と `api-ms-win-crt` と `sekka_tip.dll` と `sekka-server.exe` が出ることを確かめるテスト（名前 `test_root_ci_windows_sekka_rejects_dynamic_crt`）を足す。`test_root_ci_jobs` の並びは変えない（job を足さない）。既存のテストは変えない。
- 手順書 `windows-sekka/docs/manual-check.md`:
  - 準備 2 または 4 に、展開して置いたファイルに `Unblock-File` をかける手順（PowerShell の `Get-ChildItem "C:\Program Files\Sekka" | Unblock-File`）を足し、未署名のため SmartScreen（と Defender）の警告が出うること、署名は後の milestone（M006）であることを1行で注記する。VC++ の再頒布可能パッケージは要らない（C ランタイムを静的にリンクしている）ことも書き、確かめは再頒布可能パッケージを入れていない新しい VM で行うことを書く。
  - 記録欄に `- VC++ 再頒布可能パッケージを入れていないこと（確かめた方法）:` の行を足す（P002 の「再頒布可能パッケージを入れずに regsvr32 が通ることを記録欄に残す」の欄）。
  - 前提の記録の表に行 `A9` を足す: 前提「TIP の修飾の読み取り（`GetKeyState`・`GetKeyboardState`・`GetAsyncKeyState`）がメモ帳の中で Ctrl を正しく返す」、確かめ方「Ctrl を押したメモ帳での3つの値の比較と、`windows-sekka-tsf` ジョブの `[TSF-HOST] diag` の行、確認の表の SC3-1〜SC3-4・SC5-3」。結果などの欄は空（作者が書く。P001 の Fix direction (1) の記録の場所）。
  - 既存の行（SC・E・N・A1〜A8）の id と中身、他の節は変えない（T005・T006 の Verify は行の id と語を見ている。作者の記入は作者の操作）。
- `libsekka/`・`fcitx5-sekka/`・`e2e/`・`windows-sekka` の Rust のソースと `Cargo.toml`・`Cargo.lock`・ルートの `.cargo/config.toml` は触らない。署名・インストーラは足さない（範囲外）。

## Interface contract

- None

## Intent coverage

- SC2

## Acceptance criteria

1. （SC2、P002・P003）`windows-sekka/.cargo/config.toml` の `[target.x86_64-pc-windows-msvc]` の `rustflags` が `["-C", "target-feature=+crt-static"]` を含み、`[build]` の rustflags は無い。ルートの `.cargo/config.toml` は変わらない。CI の `windows-sekka` ジョブに、release ビルドの後・artifact の upload の前で、`sekka_tip.dll` と `sekka-server.exe` が `VCRUNTIME*` か `api-ms-win-crt-*` を import していたら失敗する段がある（`tools/tests/test_public_workflows.py::test_root_ci_windows_sekka_rejects_dynamic_crt` が縛る）。手順書の準備に `Unblock-File` の手順と SmartScreen の注記と再頒布可能パッケージが要らないことがあり、記録欄に再頒布可能パッケージを入れていないことの欄がある。新しい VM での SC2-1〜SC2-3・E2・N5 の取り直しは作者の手確認（記録欄、PR に貼る）が証拠で、CRT の import の段の合否は PR の CI の `windows-sekka` ジョブのログが証拠。
2. 手順書の前提の記録に行 `A9`（修飾の読み取りの比較）がある。既存の行 SC2-1〜SC6-3・E2・E7・N5・A1〜A8 は残る。
3. ルート ci.yml の job の並び・`on:`・base の6つの job・`windows-sekka` の既存の段・`windows-sekka-tsf` は変わらず、`python3 -m pytest tools/tests/test_public_workflows.py` が通る。`windows-sekka` の `cargo clippy --target x86_64-pc-windows-msvc` が新しい設定で通る。

## Verify

```bash
set -e
export LC_ALL=C && G=windows-sekka/docs/manual-check.md && C=windows-sekka/.cargo/config.toml && test -f "$C" && git diff --quiet 1917fe22a881ab8565488a99227e99c5f8fca450 -- .cargo/config.toml windows-sekka/Cargo.lock windows-sekka/Cargo.toml && for k in 'Unblock-File' 'SmartScreen' '再頒布可能パッケージ' 'M006'; do grep -qF "$k" "$G" || { echo "manual-check lacks $k"; exit 1; }; done && for id in SC2-1 SC2-2 SC2-3 E2 N5 SC3-1 SC3-4 SC5-3 E7 A1 A8 A9; do grep -qE "^\| $id \|" "$G" || { echo "manual-check lacks row $id"; exit 1; }; done && grep -qF 'test_root_ci_windows_sekka_rejects_dynamic_crt' tools/tests/test_public_workflows.py && nix develop --command python3 -c "
import tomllib, yaml
cfg = tomllib.load(open('windows-sekka/.cargo/config.toml', 'rb'))
flags = cfg['target']['x86_64-pc-windows-msvc']['rustflags']
assert any(flags[i] == '-C' and flags[i + 1] == 'target-feature=+crt-static' for i in range(len(flags) - 1)), flags
assert 'rustflags' not in cfg.get('build', {}), cfg
job = yaml.safe_load(open('.github/workflows/ci.yml', encoding='utf-8'))['jobs']['windows-sekka']
steps = job['steps']
names = [s.get('name', '') for s in steps]
rel = names.index('Build (release)')
up = next(i for i, s in enumerate(steps) if s.get('uses', '').startswith('actions/upload-artifact@'))
crt = [i for i, s in enumerate(steps) if 'VCRUNTIME' in s.get('run', '') and 'api-ms-win-crt' in s.get('run', '')]
assert crt and all(rel < i < up for i in crt), (rel, crt, up)
run = steps[crt[0]]['run']
assert 'sekka_tip.dll' in run and 'sekka-server.exe' in run, run
" && nix develop --command bash -c 'set -euo pipefail; export CARGO_NET_OFFLINE=true; python3 -m pytest -p no:cacheprovider -q tools/tests/test_public_workflows.py; cd windows-sekka; cargo clippy --offline --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings'
```
<!-- 修正を飛ばすと windows-sekka/.cargo/config.toml・CRT の段・テスト・手順書の語と A9 のどれかが無く落ちる。import の段が本当に動的な CRT を拾うか、static で import が消えたかは Linux では見られず、PR の CI の windows-sekka ジョブのログが証拠。 -->

Heavy: yes

## Log

- 2026-12-08 — created by planner (final-review patch mode, findings P002・P003)
- 2026-12-08 — build_T010: `windows-sekka/.cargo/config.toml` を新設（`[target.x86_64-pc-windows-msvc] rustflags = ["-C", "target-feature=+crt-static"]`、`[build]` なし、ルートの `.cargo/config.toml` は不変）。ci.yml の `windows-sekka` ジョブの `Build (release)` と `Test` の間（upload より前）に段「Check that the release binaries do not import the C runtime DLLs」を足した（bash＋python で PE の import 表と delay-load の import 表を読み、一覧をログに出し、`VCRUNTIME*`・`api-ms-win-crt-*`（大文字小文字を無視）があるか、ファイルが無ければ 0 以外で終わる。dumpbin に頼らない）。同じスクリプトを Linux で CI の artifact（`/home/yuta/sekka-win-test/artifact/` の sekka_tip.dll・sekka-server.exe、動的 CRT）に当て、両方を拾って rc=1、ファイルが無いときも rc=1 を確かめた。static でビルドしたものが通ることは Linux では見られず、PR の CI の windows-sekka ジョブのログが証拠。`test_root_ci_windows_sekka_rejects_dynamic_crt` を追加。手順書の準備 2 に再頒布可能パッケージが要らないこと、準備 4 に `Unblock-File` と SmartScreen・Defender の注記（署名は M006）、記録欄に再頒布可能パッケージの行、前提の記録に A9 を足した。Verify（dispatch_driver verify）: pass（pytest 39 passed、cargo clippy --target x86_64-pc-windows-msvc 通過）。
- 2026-12-08 — orchestrator Verify (sidecar gsd-path-verify/task-t010-verify): pass, exit 0; output tail:
  ```
     Compiling syn v2.0.119
     Compiling syn v3.0.10
      Checking fs2 v0.4.3
      Checking parking_lot v0.11.2
      Checking sled v0.34.7
     Compiling serde_derive v1.0.229
     Compiling windows-interface v0.59.3
     Compiling windows-implement v0.60.2
      Checking windows-core v0.62.2
      Checking windows-future v0.3.2
      Checking windows-numerics v0.3.1
      Checking windows-collections v0.3.2
      Checking windows v0.62.2
      Checking sekka v0.13.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t010-verify/libsekka)
      Checking sekka-protocol v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t010-verify/windows-sekka/protocol)
      Checking sekka-server v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t010-verify/windows-sekka/server)
      Checking sekka-tip v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t010-verify/windows-sekka/tip)
      Checking sekka-testsupport v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t010-verify/windows-sekka/testsupport)
      Checking sekka-tsf-testhost v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t010-verify/windows-sekka/tsf-testhost)
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 5.66s
  ```
- 2026-12-08 — orchestrator regression Verify of T002 (sidecar gsd-path-verify/task-t010-verify): pass, exit 0; output tail:
  ```
      Checking plotters v0.3.7
      Checking regex-automata v0.4.14
      Checking criterion-plot v0.5.0
      Checking fs2 v0.4.3
      Checking parking_lot v0.11.2
      Checking clap v4.6.0
      Checking sled v0.34.7
      Checking regex v1.12.3
     Compiling serde_derive v1.0.228
     Compiling zerocopy-derive v0.8.42
     Compiling multiversion-macros v0.9.0
      Checking multiversion v0.9.0
      Checking tinytemplate v1.2.1
      Checking sekka v0.13.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t010-verify/libsekka)
      Checking half v2.7.1
      Checking ciborium-ll v0.2.2
      Checking ciborium v0.2.2
      Checking criterion v0.5.1
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 4.53s
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t010-verify' is dirty
  ```
- 2026-12-08 — orchestrator regression Verify of T004 (sidecar gsd-path-verify/task-t010-verify): pass, exit 0; output tail:
  ```
       Running tests/client.rs (target/debug/build/sekka-tip/f3c99d07ebf7378c/out/client-f3c99d07ebf7378c)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_tip
     Compiling serde_core v1.0.228
     Compiling serde v1.0.228
     Compiling syn v2.0.117
     Compiling serde_derive v1.0.228
     Compiling serde_json v1.0.149
     Compiling sekka v0.13.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t010-verify/libsekka)
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 1.97s
     Compiling sekka v0.13.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t010-verify/libsekka)
      Finished `test` profile [unoptimized + debuginfo] target(s) in 0.20s
    Executable unittests src/lib.rs (target/debug/build/sekka/527ee6841fd4ebc9/out/sekka-527ee6841fd4ebc9)
    Executable unittests bin/sekka-dict-tool.rs (target/debug/build/sekka/8f1a9af0e269fbf7/out/sekka_dict_tool-8f1a9af0e269fbf7)
    Executable tests/realtime_guide.rs (target/debug/build/sekka/74d59772dfec7c22/out/realtime_guide-74d59772dfec7c22)
    Executable tests/romaji_debt.rs (target/debug/build/sekka/ca6bada1239c5c12/out/romaji_debt-ca6bada1239c5c12)
    Executable tests/slash_separator.rs (target/debug/build/sekka/0b33801f2fbc85c1/out/slash_separator-0b33801f2fbc85c1)
    Executable tests/uppercase_rescue.rs (target/debug/build/sekka/e4228529aa108e47/out/uppercase_rescue-e4228529aa108e47)
  ```
- 2026-12-08 — orchestrator regression Verify of T005 (sidecar gsd-path-verify/task-t010-verify): pass, exit 0; output tail:
  ```
  running 0 tests
  
  test result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
  
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t010-verify' is dirty
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.02s
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.02s
      Finished `test` profile [unoptimized + debuginfo] target(s) in 0.02s
       Running unittests src/lib.rs (target/debug/build/sekka-protocol/e8f16109216e55ed/out/sekka_protocol-e8f16109216e55ed)
       Running unittests src/lib.rs (target/debug/build/sekka-server/5b8f112b867221d3/out/sekka_server-5b8f112b867221d3)
       Running unittests src/main.rs (target/debug/build/sekka-server/b7cc585983291752/out/sekka_server-b7cc585983291752)
       Running tests/appcontainer.rs (target/debug/build/sekka-server/cb34ce11ebc2594f/out/appcontainer-cb34ce11ebc2594f)
       Running tests/sessions.rs (target/debug/build/sekka-server/f2a5f124bb8e910e/out/sessions-f2a5f124bb8e910e)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/3cd737869d0e0a4d/out/sekka_tip-3cd737869d0e0a4d)
       Running tests/client.rs (target/debug/build/sekka-tip/f3c99d07ebf7378c/out/client-f3c99d07ebf7378c)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_tip
  ```
- 2026-12-08 — orchestrator regression Verify of T006 (sidecar gsd-path-verify/task-t010-verify): pass, exit 0; output tail:
  ```
  
  .......................................                                  [100%]
  39 passed in 0.11s
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t010-verify' is dirty
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t010-verify' is dirty
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.02s
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.02s
      Finished `test` profile [unoptimized + debuginfo] target(s) in 0.02s
       Running unittests src/lib.rs (target/debug/build/sekka-protocol/e8f16109216e55ed/out/sekka_protocol-e8f16109216e55ed)
       Running unittests src/lib.rs (target/debug/build/sekka-server/5b8f112b867221d3/out/sekka_server-5b8f112b867221d3)
       Running unittests src/main.rs (target/debug/build/sekka-server/b7cc585983291752/out/sekka_server-b7cc585983291752)
       Running tests/appcontainer.rs (target/debug/build/sekka-server/cb34ce11ebc2594f/out/appcontainer-cb34ce11ebc2594f)
       Running tests/sessions.rs (target/debug/build/sekka-server/f2a5f124bb8e910e/out/sessions-f2a5f124bb8e910e)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/3cd737869d0e0a4d/out/sekka_tip-3cd737869d0e0a4d)
       Running tests/client.rs (target/debug/build/sekka-tip/f3c99d07ebf7378c/out/client-f3c99d07ebf7378c)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_tip
  ```
- 2026-12-08 — orchestrator regression Verify of T008 (sidecar gsd-path-verify/task-t010-verify): pass, exit 0; output tail:
  ```
  running 0 tests
  
  test result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
  
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t010-verify' is dirty
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.02s
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.02s
      Finished `test` profile [unoptimized + debuginfo] target(s) in 0.02s
       Running unittests src/lib.rs (target/debug/build/sekka-protocol/e8f16109216e55ed/out/sekka_protocol-e8f16109216e55ed)
       Running unittests src/lib.rs (target/debug/build/sekka-server/5b8f112b867221d3/out/sekka_server-5b8f112b867221d3)
       Running unittests src/main.rs (target/debug/build/sekka-server/b7cc585983291752/out/sekka_server-b7cc585983291752)
       Running tests/appcontainer.rs (target/debug/build/sekka-server/cb34ce11ebc2594f/out/appcontainer-cb34ce11ebc2594f)
       Running tests/sessions.rs (target/debug/build/sekka-server/f2a5f124bb8e910e/out/sessions-f2a5f124bb8e910e)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/3cd737869d0e0a4d/out/sekka_tip-3cd737869d0e0a4d)
       Running tests/client.rs (target/debug/build/sekka-tip/f3c99d07ebf7378c/out/client-f3c99d07ebf7378c)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_tip
  ```
