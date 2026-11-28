---
id: T001
title: capi.rs の needless_bool を直し、開発環境と CI の Rust を rust-toolchain.toml の 1.100.1 にそろえる
wave: 1
deps: []
status: pending
agent: null
base: null
worktree: null
task_branch: null
files:
  - libsekka/src/capi.rs
  - rust-toolchain.toml
  - flake.nix
  - flake.lock
  - .github/workflows/ci.yml
  - libsekka/.github/workflows/ci.yml
---

# T001 — capi.rs の needless_bool を直し、開発環境と CI の Rust を rust-toolchain.toml の 1.100.1 にそろえる

## Context

PR #8 と master `893f742` の CI で、`libsekka (Rust)` ジョブ（`.github/workflows/ci.yml:18` の `dtolnay/rust-toolchain@stable`、rustc 1.100.1）の clippy が `libsekka/src/capi.rs:525-528`（`would_forward_outside_registration` の末尾 `if keysym == 0xFF08 || is_printable_ascii(keysym) { return false; } true`）を `clippy::needless_bool` として止めた。手元の開発環境（`flake.nix:18-24` の fenix `latest`、`flake.lock` で 1.96.0-nightly 2026-03-14）では出ない。1.100 の clippy で落ちるのはこの1件だけで、ほかの target と `cargo fmt --check` は 1.100 で通る（evidence-codebase.md）。公開 libsekka の CI（`libsekka/.github/workflows/ci.yml:15`・`:32`）も `@stable`。`rust-toolchain.toml` は無い。ユーザーの裁定「1-7: 全部 recommended」と「E1-E4, N1-N5: 全部 recommended   approve」（INTENT）で、その1行を直し、リポジトリの根の `rust-toolchain.toml`（1.100.1）で開発環境と CI の Rust をそろえる。

## Approach

- `capi.rs:525-528` を `!(keysym == 0xFF08 || is_printable_ascii(keysym))` を返す1つの式にする。挙動は変えない。`#[allow]` で抑えない（N1）。
- リポジトリの根に `rust-toolchain.toml` を足す: `[toolchain] channel = "1.100.1"`、`components = ["clippy", "rustfmt", "rust-src"]`（rust-src は今の開発環境が持っているので残す）。`libsekka/` の中には置かない（N3）。
- `flake.nix` の `rustToolchain` を、このファイルから作る形にする（fenix の `fromToolchainFile`。sha256 は実際に取ってきた値を書く）。cargo-c・cbindgen ほかの開発環境の中身は変えない。`flake.lock` は必要なら更新してよいが、fenix 以外の入力を不用意に動かさない（動いたら Log に書く）。ネットワークが無くて取ってこられないときは `NEEDS-ORCHESTRATOR:` で止める。コメントの「fenix nightly」は事実に合わせて直す。
- `.github/workflows/ci.yml` の `libsekka` ジョブと `libsekka/.github/workflows/ci.yml` の2つのジョブの `dtolnay/rust-toolchain@stable` を、1.100.1 を使う形（例: `dtolnay/rust-toolchain@master` に `toolchain: 1.100.1`、または `dtolnay/rust-toolchain@1.100.1`）にし、clippy・rustfmt を入れる（`rust` ジョブ）。版は `rust-toolchain.toml` と同じ `1.100.1`（E1・E2）。Arch の pacman のジョブ（ルートの `fcitx5-sekka` ジョブ、`.github/ci/e2e.sh`、`fcitx5-sekka/.github/workflows/ci.yml`）は変えない（N2）。
- 1.100.1 の開発環境で project Verify（PLAN.md）を通す。新しい警告が出たら、抑えずに直す。直すのが files の外なら `NEEDS-ORCHESTRATOR:` で止める（N4）。
- 検証の安全（N5）: E2E は `e2e/conftest.py` の隔離ハーネスだけ。`dbus-run-session` を使わない、`~/.config/fcitx5` に書かない。

## Interface contract

- None

## Intent coverage

- SC1
- SC2
- SC3
- SC4

## Acceptance criteria

1. SC1（N1）: `capi.rs` の `would_forward_outside_registration` の末尾が `!(keysym == 0xFF08 || is_printable_ascii(keysym))` の1つの式で、`#[allow(clippy::needless_bool)]` が無い。既存のテストの期待値は変わらない。
2. SC2（E1・N3）: リポジトリの根の `rust-toolchain.toml` が `channel = "1.100.1"` と clippy・rustfmt を持ち、`libsekka/rust-toolchain.toml` は無い。`nix develop --command rustc --version` が `rustc 1.100.1` を返す。
3. SC3（E2・N2）: `.github/workflows/ci.yml` の libsekka ジョブと `libsekka/.github/workflows/ci.yml` の2つのジョブに `rust-toolchain@stable` が無く、1.100.1 を使う。Arch のジョブと `.github/ci/e2e.sh`・`fcitx5-sekka/.github/workflows/ci.yml` は変わらない。
4. SC4: project Verify（PLAN.md の Project verify、1.100.1 の開発環境の中）が、この task の base と差分の上で exit 0 で通る。

## Verify

```bash
grep -qF '!(keysym == 0xFF08 || is_printable_ascii(keysym))' libsekka/src/capi.rs && ! grep -qF 'needless_bool' libsekka/src/capi.rs && test -f rust-toolchain.toml && grep -qE '^channel = "1\.100\.1"$' rust-toolchain.toml && grep -qF 'clippy' rust-toolchain.toml && grep -qF 'rustfmt' rust-toolchain.toml && ! ls libsekka | grep -qx 'rust-toolchain.toml' && ! grep -qF 'rust-toolchain@stable' .github/workflows/ci.yml && ! grep -qF 'rust-toolchain@stable' libsekka/.github/workflows/ci.yml && grep -qF '1.100.1' .github/workflows/ci.yml && test "$(grep -cF '1.100.1' libsekka/.github/workflows/ci.yml)" -ge 2 && grep -qF 'toolchain' flake.nix && nix develop --command rustc --version | grep -qF 'rustc 1.100.1' && nix develop --command bash -c 'export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-T001-pin)'
```

Heavy: yes

## Log

- 2026-11-28 — created by orchestrator (quick lane)
