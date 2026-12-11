---
id: T003
title: 設定のダイアログの exe の土台（crate sekka-settings、embed-resource の .rc のダイアログリソースと DialogBoxParamW、非 Windows の分岐）を作り、Linux の cargo test・clippy と Windows の CI のビルド・C ランタイムの import の検査・リソースの有無のテストで通ることを確かめる
wave: 1
deps: []
status: done
agent: build_T003
base: f69aeb3d4a8dab868a5e7d7560db667c66372d78
worktree: null
task_branch: null
files:
  - windows-sekka/Cargo.toml
  - windows-sekka/Cargo.lock
  - windows-sekka/settings/Cargo.toml
  - windows-sekka/settings/build.rs
  - windows-sekka/settings/settings.rc
  - windows-sekka/settings/sekka-settings.exe.manifest
  - windows-sekka/settings/src/main.rs
  - windows-sekka/settings/tests/resource.rs
  - .github/workflows/ci.yml
---

# T003 — 設定のダイアログの exe の土台と embed-resource のビルドを確かめる

## Context

program SYNTHESIS「設定ファイルと設定のダイアログ」で、設定のダイアログは Rust の別の exe で、`embed-resource` の `.rc` のダイアログリソースと `DialogBoxParamW` で作ると決めた。workspace に設定の exe は無く、`embed-resource` は Cargo.lock に無い。既存の GUI の exe（`windows-sekka/imm-probe`）はウィンドウクラスを自前で登録する形で、ダイアログリソースの前例は無い（evidence-codebase.md § 設定のダイアログの土台は無く、embed-resource も未導入）。`embed-resource` は build script で MSVC の `rc.exe`（または llvm-rc）を呼ぶので、Linux の `cargo test --workspace` と、手元の `cargo clippy --target x86_64-pc-windows-msvc`（CLAUDE.md の手元の確かめ、project Verify）で build script が通るかが INTENT の Risk。SYNTHESIS「For the planner」は早い wave でこれを Linux と Windows の CI の両方で確かめることを求める。この task は土台だけを作り、8項目の編集・捕捉・保存・読み直しは wave 2 の T008 が足す。

## Approach

- crate `sekka-settings` を `windows-sekka/settings/` に作り、workspace の members に `"settings"` を足す（Interface contract）。bin の名前は `sekka-settings`。依存は `[target.'cfg(windows)'.dependencies]` の `windows`（workspace の版、要る features を足す）、`[build-dependencies]` の `embed-resource`、Windows のテストに要るもの。`windows-sekka/imm-probe` の型（`#![cfg_attr(windows, windows_subsystem = "windows")]`、`#[cfg(windows)]` の本体と非 Windows の `main`）に倣う。非 Windows の `main` は「sekka-settings runs on Windows only」を出して失敗で終わる。
- `build.rs` は、ターゲットが Windows のとき（`CARGO_CFG_TARGET_OS`）だけ `embed_resource::compile("settings.rc", ...)` を呼ぶ。ホストが Windows でない（Linux で `--target x86_64-pc-windows-msvc` の clippy をするとき）は resource のコンパイラが無いので、埋め込みをせずに通す形にする（clippy はリンクしない）。Windows のホストで埋め込みに失敗したら build を失敗させる（黙ってリソースの無い exe を作らない）。ホスト・ターゲットの見分け方と embed-resource の API（版ごとの戻り値）は coder が確かめて選ぶ。`cargo:rerun-if-changed` で `.rc` とマニフェストを見る。
- `settings.rc` はダイアログリソース（id `100`、Interface contract）を1つ持つ。この task では土台として、タイトル「Sekka の設定」、説明の静的テキスト、`保存`（IDOK）と `閉じる`（IDCANCEL）のボタンがあればよい（8項目のコントロールは T008 が足す）。日本語の文字列を正しく出すため、`.rc` の文字コードとコードページの指定（`#pragma code_page(65001)` など）を rc.exe が読める形にする。common controls v6 のマニフェスト（`sekka-settings.exe.manifest`）を `.rc` から埋め込んでよい（DPI の宣言は TIP の要件で、この exe には当てはまらない）。
- `windows-sekka/settings/src/main.rs` の Windows の本体は `DialogBoxParamW` で id 100 のダイアログを出し、IDOK・IDCANCEL・閉じるで `EndDialog` する。`unsafe` は Win32 の FFI の呼び出しの境界だけで、各ブロックの直前に `// SAFETY:`（憲章 原則 I）。ダイアログの手続きのパニックは外へ出さない（`catch_unwind` などで包む）。この exe は何もファイルに書かない（保存は T008）。
- `windows-sekka/settings/tests/resource.rs`（`#[cfg(windows)]`）: `env!("CARGO_BIN_EXE_sekka-settings")` の exe を `LoadLibraryExW(..., LOAD_LIBRARY_AS_DATAFILE)` などで開き、`FindResourceW` で `RT_DIALOG` の id 100 が見つかることを確かめる（埋め込みが黙って抜けた exe を CI で落とす）。Linux ではテストが0件でよい。
- `.github/workflows/ci.yml` の `windows-sekka` ジョブ: C ランタイムの import の検査の引数に `sekka-settings.exe`（release のビルドの出力） を足す（`+crt-static` は `windows-sekka/.cargo/config.toml` が全 bin に当てる）。ジョブ冒頭のコメントに設定のダイアログのことを足す。x64 の artifact は今の `target/release/*.exe` で入るので変えない。i686 ではビルドしない（ダイアログは 64 ビットの exe だけ）。ほかのジョブ・ステップは変えない。
- `windows-sekka/Cargo.lock` は `embed-resource` とその依存の分だけ増える。`--locked` で通ること。オフラインの Verify のため、coder は一度ネットワークありで lock を作り、`~/.cargo` の registry に crate を落としておく。
- TIP・サーバ・プロトコル・libsekka は触らない。

## Interface contract

- windows-sekka の workspace（T003 が "settings" を、T002 が "config" を members に足す。ほかの members と依存は変えない）:
  - crate `sekka-settings`（`windows-sekka/settings`、bin `sekka-settings`、`sekka-settings.exe`）。build script は `embed-resource` で `settings.rc` を埋め込み、ダイアログのリソースの id は `100`（Rust の定数 `IDD_SETTINGS: u16 = 100`）。Windows 以外では `main` は Windows でだけ動くと出して失敗で終わる。
  - crate `sekka-config`（`windows-sekka/config`、lib `sekka_config`）。
  - CI の `windows-sekka` ジョブの C ランタイムの import の検査が `sekka-settings.exe`（release のビルドの出力） も調べ、artifact `windows-sekka-x64` の `target/release/*.exe` に入る。

## Intent coverage

- SC6

## Acceptance criteria

1. SC6（設定のダイアログの exe のビルドの分）: workspace の members に `settings` があり、`sekka-settings` の build script が `embed-resource` で `settings.rc`（id 100 のダイアログリソース）を Windows のターゲットでだけ埋め込み、`windows-sekka/settings/src/` の Windows の本体が `DialogBoxParamW` でそのダイアログを出す。Linux で windows-sekka の `cargo fmt --all --check`・ホストと `x86_64-pc-windows-msvc` の `cargo clippy --workspace --all-targets -- -D warnings`・i686 の TIP の clippy・`cargo test --workspace` が緑。Windows の CI の `windows-sekka` ジョブで、`sekka-settings.exe` がビルドされ、`windows-sekka/settings/tests/resource.rs` が埋め込まれた `RT_DIALOG` の id 100 を見つけ、C ランタイムの import の検査が `sekka-settings.exe`（release のビルドの出力） も調べて通り、x64 の artifact に入る（緑は Windows の CI の run が証拠）。既存の CI のステップ（i686 のビルドと clippy、ほかのバイナリの import の検査、artifact）は変わらない。

## Verify

```bash
set -e; export LC_ALL=C; test -f windows-sekka/settings/build.rs && grep -qF 'embed_resource' windows-sekka/settings/build.rs && grep -rqF 'DialogBoxParamW' windows-sekka/settings/src && grep -qE '^[[:space:]]*(100|IDD_SETTINGS)[[:space:]]+DIALOG(EX)?([[:space:]]|$)' windows-sekka/settings/settings.rc && grep -qF 'FindResourceW' windows-sekka/settings/tests/resource.rs && grep -qF 'CARGO_BIN_EXE_sekka-settings' windows-sekka/settings/tests/resource.rs && grep -qF 'name = "embed-resource"' windows-sekka/Cargo.lock && nix develop --command bash -c 'set -euo pipefail; export CARGO_NET_OFFLINE=true; python3 - <<"PY"
import tomllib, yaml
ws = tomllib.load(open("windows-sekka/Cargo.toml", "rb"))["workspace"]["members"]
assert "settings" in ws, ws
for m in ("imm-probe", "protocol", "server", "testsupport", "tip", "tsf-testhost"):
    assert m in ws, m
pkg = tomllib.load(open("windows-sekka/settings/Cargo.toml", "rb"))
assert pkg["package"]["name"] == "sekka-settings", pkg["package"]
assert "embed-resource" in pkg.get("build-dependencies", {}), "embed-resource is not a build dependency"
job = yaml.safe_load(open(".github/workflows/ci.yml"))["jobs"]["windows-sekka"]
runs = [s.get("run", "") for s in job["steps"]]
imp = [r for r in runs if "VCRUNTIME" in r]
assert imp, "no import check"
for need in ("target/release/sekka-settings.exe", "target/release/sekka_tip.dll", "target/release/sekka-server.exe", "target/i686-pc-windows-msvc/release/sekka_tip.dll", "target/i686-pc-windows-msvc/release/sekka-imm-probe.exe"):
    assert need in imp[0], "import check misses " + need
assert any("clippy" in r and "-p sekka-tip" in r and "i686-pc-windows-msvc" in r for r in runs), "x86 TIP clippy lost"
ups = [s for s in job["steps"] if "upload-artifact" in s.get("uses", "")]
x64 = [s for s in ups if s["with"]["name"] == "windows-sekka-x64"]
assert x64 and "target/release/*.exe" in x64[0]["with"]["path"], "x64 artifact lost the exes"
assert any(s["with"]["name"] == "windows-sekka-x86" for s in ups), "x86 artifact lost"
print("ci ok")
PY
cd windows-sekka; cargo fmt --all --check; cargo clippy --offline --locked --workspace --all-targets -- -D warnings; cargo clippy --offline --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings; cargo clippy --offline --locked -p sekka-tip --lib --target i686-pc-windows-msvc -- -D warnings; cargo test --offline --locked --workspace; cargo build --offline --locked -p sekka-settings; echo ok'
```
<!-- embed-resource の埋め込みとリソースの有無（tests/resource.rs）、sekka-settings.exe の C ランタイムの import の検査の合否は Windows の CI でだけ出る。手元では build script が Linux のホストで通ること（ホストと x86_64-pc-windows-msvc の clippy、cargo test --workspace、bin のビルド）と CI の定義を確かめる。dev shell の python3 には pyyaml がある。 -->

Heavy: yes

## Log

- 2026-12-12 — created by planner
- 2026-12-12 — build_T003: crate `sekka-settings`（`windows-sekka/settings`、bin `sekka-settings`、定数 `IDD_SETTINGS: u16 = 100`）を作り、workspace の members に `settings` を足した。build.rs はターゲットが Windows かつホストが Windows のときだけ `embed_resource::compile("settings.rc", NONE).manifest_required()` を呼び、失敗（NotAttempted を含む）なら panic で build を落とす。ホストが Windows でないとき（Linux での msvc の clippy）は埋め込みをしない。`settings.rc` は UTF-8＋`#pragma code_page(65001)`、`LANGUAGE LANG_NEUTRAL, SUBLANG_NEUTRAL`、common controls v6 のマニフェスト（DPI の宣言なし、asInvoker）と `IDD_SETTINGS DIALOGEX`（タイトル「Sekka の設定」、説明の LTEXT、保存＝IDOK・閉じる＝IDCANCEL）。main.rs は `DialogBoxParamW` で出し、IDOK・IDCANCEL・WM_CLOSE で `EndDialog`、手続きは `catch_unwind`、-1 は MessageBoxW で知らせて失敗。非 Windows は「sekka-settings runs on Windows only」で失敗。tests/resource.rs（`#![cfg(windows)]`）は `LoadLibraryExW(AS_DATAFILE|AS_IMAGE_RESOURCE)` と `FindResourceW(RT_DIALOG, 100)`。ci.yml は冒頭コメントと C ランタイムの import の検査に `target/release/sekka-settings.exe` を足しただけ。Cargo.lock は embed-resource 3.0.12 とその依存（cc・toml・vswhom・winreg など）と sekka-settings の分だけ増えた。Verify（dispatch_driver verify）: pass（ci ok、fmt・ホスト／x86_64-msvc／i686 TIP の clippy・cargo test --workspace・bin のビルドすべて緑）。埋め込み・resource.rs・import の検査の合否は Windows の CI で未確認。
- 2026-12-11 — orchestrator Verify (sidecar gsd-path-verify/task-t003-verify): pass, exit 0; output tail:
  ```
     Compiling sekka-server v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t003-verify/windows-sekka/server)
      Finished `test` profile [unoptimized + debuginfo] target(s) in 3.53s
       Running unittests src/main.rs (target/debug/build/sekka-imm-probe/522908e9cb110b15/out/sekka_imm_probe-522908e9cb110b15)
       Running unittests src/lib.rs (target/debug/build/sekka-protocol/e8f16109216e55ed/out/sekka_protocol-e8f16109216e55ed)
       Running unittests src/lib.rs (target/debug/build/sekka-server/b93377d8359411c0/out/sekka_server-b93377d8359411c0)
       Running unittests src/main.rs (target/debug/build/sekka-server/ce21b5ea0f65d247/out/sekka_server-ce21b5ea0f65d247)
       Running tests/appcontainer.rs (target/debug/build/sekka-server/3ece1507933ebc28/out/appcontainer-3ece1507933ebc28)
       Running tests/candidates.rs (target/debug/build/sekka-server/e2dc3f051ca2e3d4/out/candidates-e2dc3f051ca2e3d4)
       Running tests/registration.rs (target/debug/build/sekka-server/24e7214df0103e79/out/registration-24e7214df0103e79)
       Running tests/sessions.rs (target/debug/build/sekka-server/c8bac56583b5d591/out/sessions-c8bac56583b5d591)
       Running unittests src/main.rs (target/debug/build/sekka-settings/ebef264f51f9674c/out/sekka_settings-ebef264f51f9674c)
       Running tests/resource.rs (target/debug/build/sekka-settings/f134cf19f9e1f18e/out/resource-f134cf19f9e1f18e)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/410fa98acb1fbab4/out/sekka_tip-410fa98acb1fbab4)
       Running tests/client.rs (target/debug/build/sekka-tip/1d39c2774b5401cc/out/client-1d39c2774b5401cc)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_tip
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.02s
  ```
