---
id: T001
title: capi.rs の needless_bool を直し、開発環境と CI の Rust を rust-toolchain.toml の 1.100.1 にそろえる
wave: 1
deps: []
status: done
agent: build_T001
base: e26044ac3a65b9be453b2afd1aa2ba41945e3d3a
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
- 2026-11-28 — build_T001: 実装を終えた。`capi.rs` の末尾を `!(keysym == 0xFF08 || is_printable_ascii(keysym))` の1式にした（`#[allow]` なし）。根に `rust-toolchain.toml`（`channel = "1.100.1"`、components clippy・rustfmt・rust-src）を足した。`flake.nix` の `rustToolchain` を `fenixPkgs.fromToolchainFile { file = ./rust-toolchain.toml; sha256 = "sha256-W3A3rtdDaQW5yOvFr5JVTfngRUCKKUqPCPIW/3aH0nM="; }` にし、コメントを直した（sha256 は fake hash で一度ビルドして報告された値）。`flake.lock` は変えていない（入力は動いていない）。CI の2ファイル3か所は `dtolnay/rust-toolchain@master` に `toolchain: 1.100.1` にした（`dtolnay/rust-toolchain` に `1.100.1` ブランチは無く、`1.100` だけがあると `git ls-remote` で確かめたため、E2 の「`1.100` ではない」を守るためにこの形にした）。clippy・rustfmt の components はそのまま。Arch のジョブ・`.github/ci/e2e.sh`・`fcitx5-sekka/.github/workflows/ci.yml` は変えていない。
- 2026-11-28 — build_T001: 予備の確認（Verify ではない）: 同じ fenix rev・同じ toolchain ファイルで scratch に作った toolchain（`rustc 1.100.1 (20ddd0171 2026-11-25)`、`clippy 0.1.100`、`rustfmt 1.11.0-stable`）で、`libsekka` の `cargo fmt --check` 通過、`cargo clippy --offline --all-targets -- -D warnings` 警告なしで通過、`cargo test --offline` lib 500 passed ほか全通過。1.100.1 で新しい警告は出ていない。
- 2026-11-28 — build_T001: Verify の `nix develop --command rustc --version` が `error: Path 'rust-toolchain.toml' in the repository "/home/yuta/Documents/sekka-fcitx5" is not tracked by Git.` で失敗する。flake は Git に載ったファイルしか見えず、新しい `rust-toolchain.toml` が untracked のため。coder は Git を触れないので Verify をここで止めた。
- NEEDS-ORCHESTRATOR: 新しい `rust-toolchain.toml` を flake から見えるようにするため、Verify の前に orchestrator が `git add -N rust-toolchain.toml`（intent-to-add）か `git add rust-toolchain.toml` をしてよいか、またはその後に orchestrator が自分で Verify を走らせるか — readings: (a) orchestrator が `git add -N rust-toolchain.toml` をしてから coder を再 dispatch し Verify を走らせる、(b) orchestrator が landing の分離検証（base + patch、ファイルが index に載る）で Verify を走らせ、それを証拠にする、(c) coder に `git add -N` を許す裁定を Log に書く
- Orchestrator answer: (b)。primary の作業ツリーでは新しい `rust-toolchain.toml` が未追跡なので flake から見えないが、orchestrator の隔離 Verify は sidecar に task の tree を index ごと再現する（`isolation.py` の `reproduce_verify_sidecar` が `git read-tree -u --reset <tree>` を使う）ので、flake はそのファイルを読める。task の Verify はそこで走らせ、それを証拠とする。coder は Git の状態に触れない（coder 契約のまま） — PLAN Wave 1、T001 Verify。
- 2026-11-28 — orchestrator Verify (sidecar gsd-path-verify/task-t001-verify): pass, exit 0; output tail:
  ```
      Checking memmap2 v0.9.11
      Checking getrandom v0.4.2
      Checking is-terminal v0.4.17
      Checking parking_lot v0.11.2
      Checking rayon v1.11.0
      Checking regex-automata v0.4.14
      Checking sled v0.34.7
      Checking criterion-plot v0.5.0
      Checking clap v4.6.0
      Checking serde v1.0.228
      Checking serde_json v1.0.149
      Checking tempfile v3.27.0
      Checking regex v1.12.3
      Checking tinytemplate v1.2.1
      Checking sekka v0.7.2 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t001-verify/libsekka)
      Checking half v2.7.1
      Checking ciborium-ll v0.2.2
      Checking ciborium v0.2.2
      Checking criterion v0.5.1
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 2.82s
  ```
