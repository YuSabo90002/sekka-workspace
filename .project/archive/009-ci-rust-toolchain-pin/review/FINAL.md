# Final Review — reused full wave

Reviewed HEAD: 8736b7d3f002ed9b1718f709a65dbd7528028426
Overall verdict: pass
Source review: .project/review/wave-1.cycle1.md
Source commit: 2941345598d31aa33c346818909eaa2117536b99

## Success criteria

### SC1 — `libsekka/src/capi.rs` の `would_forward_outside_registration` の末尾（今の 525-528 行の `if keysym == 0xFF08 || is_printable_ascii(keysym) { return false; } true`）が、同じ真偽を返す1つの式（`!(keysym == 0xFF08 || is_printable_ascii(keysym))`）になる。`#[allow(...)]` で抑えない。既存の単体テスト・E2E の期待値は変わらない。

- **Verdict**: met
- **Check**: none
- **Observed**: `capi.rs:525` が指定どおりの1式で、真偽は元の if/return と同じ。`#[allow(...)]` 無し。テストファイルは差分に無く、receipt で cargo test・ctest 86/86・E2E 293 passed + 1 xfailed（M008 と同数）。N1（criterion SC1）: 挙動の変更も `#[allow(clippy::needless_bool)]` も無い。E3 は dismissed。
- **Reference**: .project/review/wave-1.cycle1.md — SC1
- **Finding**: none
- **Fix direction**: none

### SC2 — リポジトリの根に `rust-toolchain.toml` があり、`channel = "1.100.1"` と、clippy・rustfmt を含む components を持つ。`flake.nix` の開発環境の Rust はこのファイルから作られ（fenix の `fromToolchainFile` など）、`nix develop -c rustc --version` が `rustc 1.100.1` を、`nix develop -c cargo clippy --version` が同じ版の clippy を返す。`libsekka/` の中には `rust-toolchain.toml` を置かない。

- **Verdict**: met
- **Check**: none
- **Observed**: 根の `rust-toolchain.toml` が `channel = "1.100.1"` と clippy・rustfmt（と rust-src）を持ち、`flake.nix:18-22` が `fromToolchainFile` でこのファイルから Rust を作る。receipt で `rustc 1.100.1 (20ddd0171 2026-11-25)`、Verify の `nix develop --command rustc --version | grep -qF 'rustc 1.100.1'` が通った。clippy の版は同じ toolchain ファイルから作られ（task Log の予備確認で `clippy 0.1.100`）、receipt の clippy `-D warnings` 通過。E1（criterion SC2）: `rust-toolchain.toml`・CI の2つの YAML の3か所すべてが同じ文字列 `1.100.1`。N3（criterion SC2）: `libsekka/rust-toolchain.toml` は無い。
- **Reference**: .project/review/wave-1.cycle1.md — SC2
- **Finding**: none
- **Fix direction**: none

### SC3 — ルートの CI の `libsekka (Rust)` ジョブと、公開 libsekka の CI（`libsekka/.github/workflows/ci.yml`）の Rust を入れる手順がどちらも 1.100.1 を使い（`@stable` でない）、clippy と rustfmt を入れる。Arch の pacman で `rust` を入れるジョブ（ルートの `fcitx5-sekka`、`.github/ci/e2e.sh`、`fcitx5-sekka/.github/workflows/ci.yml`）は変えない。

- **Verdict**: met
- **Check**: none
- **Observed**: ルートの libsekka ジョブと公開 libsekka の CI の2ジョブがいずれも `dtolnay/rust-toolchain@master` + `toolchain: 1.100.1` で、`@stable` は無い。clippy・rustfmt はルートの libsekka ジョブと公開側の lint ジョブで入る。E2（criterion SC3）: 版の文字列は `1.100.1` ちょうどで、`stable`・`1.100` ではない（`@master` は action に `1.100.1` の ref が無いための形、task Log）。N2（criterion SC3）: Arch の pacman ジョブ・`.github/ci/e2e.sh`・`fcitx5-sekka/.github/workflows/ci.yml` は不変。
- **Reference**: .project/review/wave-1.cycle1.md — SC3
- **Finding**: none
- **Fix direction**: none

### SC4 — project Verify（tools/tests・cargo build/cinstall/test・`cargo clippy --all-targets -- -D warnings`・`cargo fmt --check`・cmake・ctest・`e2e/` の pytest）が、1.100.1 の開発環境で、レビュー対象 HEAD ですべて通る。

- **Verdict**: met
- **Check**: none
- **Observed**: receipt（exit 0、1.100.1 の開発環境）で、Project verify と同じコマンド連鎖（tools/tests 60 passed、cargo build/cinstall/test lib 500 passed、clippy `--all-targets -D warnings`、`cargo fmt --check`、cmake・ctest 86/86、E2E 293 passed + 1 xfailed）が通った。製品ファイルは 50dab2a とレビュー対象 HEAD 2941345 で同一。N4（judgment）: 差分にテストの期待値の変更・xfail・skip・`#[allow]` の追加は無く、テストのファイル自体が差分に無い。1.100.1 で新しい警告は出ず（clippy `-D warnings` 通過）、抑えも無い。N5（judgment）: `e2e/` は差分に無く、E2E は `e2e/conftest.py` の隔離ハーネスだけを通る。`dbus-run-session` は `e2e/conftest.py:101` などのコメントと不変条件のテストにしか現れない。E4 は dismissed。
- **Reference**: .project/review/wave-1.cycle1.md — SC4
- **Finding**: none
- **Fix direction**: none
