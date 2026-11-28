# Review — wave 1, cycle 1

Reviewed HEAD: 2941345598d31aa33c346818909eaa2117536b99
Review scope: final

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 1

検査の方式: Reconstructed product。sidecar は 2941345 の clean checkout。landing 50dab2a の親は task の base e26044a と一致（`git rev-parse 50dab2a^`）。50dab2a と 2941345 の間の差は `.project/build/verify-ledger.jsonl` の1行だけで、製品ファイル（`libsekka`・`rust-toolchain.toml`・`flake.nix`・`flake.lock`・`.github`・`e2e`・`fcitx5-sekka`）は `git diff --quiet 50dab2a HEAD` で同一。Verify の証拠は orchestrator の隔離 Verify の receipt `/home/yuta/Documents/sekka-fcitx5/.git/gsd-path/dispatch/gsd-path-M009/T001/manual-2026-11-28T131602+0000/verify.json`（exit_code 0、base e26044a、regressions []）と task Log の記録。Verify・Project verify は再実行していない。

## T001 — capi.rs の needless_bool を直し、開発環境と CI の Rust を rust-toolchain.toml の 1.100.1 にそろえる: pass

- ✅ T001/AC1 — `libsekka/src/capi.rs:525` が `!(keysym == 0xFF08 || is_printable_ascii(keysym))` の1式。差分は `if … { return false; } true` の4行をこの1行に置き換えただけ（`git show 50dab2a -- libsekka/src/capi.rs`、+1/−4）で、真偽は同じ（条件が真なら false、偽なら true）。`capi.rs` に `allow(clippy` も `needless_bool` も無い。テストのファイルは差分に無く、期待値は不変。receipt で cargo test lib `500 passed; 0 failed; 1 ignored`、clippy `--all-targets -D warnings` を含む連鎖が exit 0。
- ✅ T001/AC2 — 根の `rust-toolchain.toml:1-3` が `[toolchain]`・`channel = "1.100.1"`・`components = ["clippy", "rustfmt", "rust-src"]`。`libsekka/rust-toolchain.toml` は無い（`ls` で No such file）。`flake.nix:18-22` が `fenixPkgs.fromToolchainFile { file = ./rust-toolchain.toml; sha256 = …; }`、開発環境のほかの入力（cargo-c・rust-cbindgen ほか）は不変で、`flake.lock` は e26044a→50dab2a で不変。receipt の stdout に `Rust:   rustc 1.100.1 (20ddd0171 2026-11-25)`、Verify の `nix develop --command rustc --version | grep -qF 'rustc 1.100.1'` を含む連鎖が exit 0。
- ✅ T001/AC3 — `.github/workflows/ci.yml:18-21` と `libsekka/.github/workflows/ci.yml:15-18`・`:33-35` の3か所がすべて `dtolnay/rust-toolchain@master` + `toolchain: 1.100.1`。`@stable` は両ファイルに無い。clippy・rustfmt の components は以前あった2か所（ルートの libsekka ジョブ、公開側の1つ目のジョブ）に残り、公開側の cinstall ジョブは以前も components が無い。Arch の pacman ジョブ（`.github/workflows/ci.yml:35-` と `:99-`）は差分に無く、`.github/ci/e2e.sh`・`fcitx5-sekka/.github/workflows/ci.yml` も e26044a→50dab2a で不変（`git diff --quiet` 成功）。
- ✅ T001/AC4 — receipt（base e26044a + task の patch を index ごと再現した sidecar）で Project verify と同じ連鎖を含む task Verify が exit 0: tools/tests `60 passed`、cargo test lib `500 passed`、clippy・fmt 通過、ctest `100% tests passed, 0 tests failed out of 86`、E2E `293 passed, 1 xfailed`（xfail は既存の `test_fuzzy_search.py` のもので、INTENT の Current state の 293 passed + 1 xfailed と同じ）。

Warnings (non-blocking):
- ルートの CI の libsekka ジョブは `working-directory: libsekka` で動くので、rustup は親の根の `rust-toolchain.toml` も拾う。版は同じ 1.100.1 で、components に `rust-src` が足されるだけなので契約に反しない。Arch のジョブの pacman の `rust` は rustup ではないので、このファイルを読まない（`.github/workflows/ci.yml:41-48`）。
- receipt の stderr の `warning: Git tree '…/task-t001-verify' is dirty` はビルド生成物によるもので、証拠を損なわない。
- その他: なし（テストの無効化・失敗できない Verify は無い）。

Contract violations (blocking):
- なし。変更パスは task の files（`libsekka/src/capi.rs`・`rust-toolchain.toml`・`flake.nix`・`.github/workflows/ci.yml`・`libsekka/.github/workflows/ci.yml`）と task ファイルだけ。task ファイルの変更は `status`・`agent`・`base` と Log の追記だけで、契約本文は不変。

## Intent coverage

### SC1 — `libsekka/src/capi.rs` の `would_forward_outside_registration` の末尾（今の 525-528 行の `if keysym == 0xFF08 || is_printable_ascii(keysym) { return false; } true`）が、同じ真偽を返す1つの式（`!(keysym == 0xFF08 || is_printable_ascii(keysym))`）になる。`#[allow(...)]` で抑えない。既存の単体テスト・E2E の期待値は変わらない。: pass
- ✅ `capi.rs:525` が指定どおりの1式で、真偽は元の if/return と同じ。`#[allow(...)]` 無し。テストファイルは差分に無く、receipt で cargo test・ctest 86/86・E2E 293 passed + 1 xfailed（M008 と同数）。N1（criterion SC1）: 挙動の変更も `#[allow(clippy::needless_bool)]` も無い。E3 は dismissed。

### SC2 — リポジトリの根に `rust-toolchain.toml` があり、`channel = "1.100.1"` と、clippy・rustfmt を含む components を持つ。`flake.nix` の開発環境の Rust はこのファイルから作られ（fenix の `fromToolchainFile` など）、`nix develop -c rustc --version` が `rustc 1.100.1` を、`nix develop -c cargo clippy --version` が同じ版の clippy を返す。`libsekka/` の中には `rust-toolchain.toml` を置かない。: pass
- ✅ 根の `rust-toolchain.toml` が `channel = "1.100.1"` と clippy・rustfmt（と rust-src）を持ち、`flake.nix:18-22` が `fromToolchainFile` でこのファイルから Rust を作る。receipt で `rustc 1.100.1 (20ddd0171 2026-11-25)`、Verify の `nix develop --command rustc --version | grep -qF 'rustc 1.100.1'` が通った。clippy の版は同じ toolchain ファイルから作られ（task Log の予備確認で `clippy 0.1.100`）、receipt の clippy `-D warnings` 通過。E1（criterion SC2）: `rust-toolchain.toml`・CI の2つの YAML の3か所すべてが同じ文字列 `1.100.1`。N3（criterion SC2）: `libsekka/rust-toolchain.toml` は無い。

### SC3 — ルートの CI の `libsekka (Rust)` ジョブと、公開 libsekka の CI（`libsekka/.github/workflows/ci.yml`）の Rust を入れる手順がどちらも 1.100.1 を使い（`@stable` でない）、clippy と rustfmt を入れる。Arch の pacman で `rust` を入れるジョブ（ルートの `fcitx5-sekka`、`.github/ci/e2e.sh`、`fcitx5-sekka/.github/workflows/ci.yml`）は変えない。: pass
- ✅ ルートの libsekka ジョブと公開 libsekka の CI の2ジョブがいずれも `dtolnay/rust-toolchain@master` + `toolchain: 1.100.1` で、`@stable` は無い。clippy・rustfmt はルートの libsekka ジョブと公開側の lint ジョブで入る。E2（criterion SC3）: 版の文字列は `1.100.1` ちょうどで、`stable`・`1.100` ではない（`@master` は action に `1.100.1` の ref が無いための形、task Log）。N2（criterion SC3）: Arch の pacman ジョブ・`.github/ci/e2e.sh`・`fcitx5-sekka/.github/workflows/ci.yml` は不変。

### SC4 — project Verify（tools/tests・cargo build/cinstall/test・`cargo clippy --all-targets -- -D warnings`・`cargo fmt --check`・cmake・ctest・`e2e/` の pytest）が、1.100.1 の開発環境で、レビュー対象 HEAD ですべて通る。: pass
- ✅ receipt（exit 0、1.100.1 の開発環境）で、Project verify と同じコマンド連鎖（tools/tests 60 passed、cargo build/cinstall/test lib 500 passed、clippy `--all-targets -D warnings`、`cargo fmt --check`、cmake・ctest 86/86、E2E 293 passed + 1 xfailed）が通った。製品ファイルは 50dab2a とレビュー対象 HEAD 2941345 で同一。N4（judgment）: 差分にテストの期待値の変更・xfail・skip・`#[allow]` の追加は無く、テストのファイル自体が差分に無い。1.100.1 で新しい警告は出ず（clippy `-D warnings` 通過）、抑えも無い。N5（judgment）: `e2e/` は差分に無く、E2E は `e2e/conftest.py` の隔離ハーネスだけを通る。`dbus-run-session` は `e2e/conftest.py:101` などのコメントと不変条件のテストにしか現れない。E4 は dismissed。

## Fixed since last cycle

- なし（cycle 1）

## Summary for orchestrator

- blocked findings: なし
- repeat offenders: なし
- warnings worth a human eye: ルートの libsekka ジョブ（`working-directory: libsekka`）でも rustup が根の `rust-toolchain.toml` を拾う。版は同じで無害。
