# Archive — 009-ci-rust-toolchain-pin

Milestone: ci-rust-toolchain-pin
Shipped: 2026-11-28
Final verdict: all criteria met; project verify passed
Waves: 1  Tasks: 1 done / 1 total  Review cycles used: 1
Carried forward: none

## Success criteria at ship

| Criterion | Verdict | Evidence |
|-----------|---------|----------|
| `libsekka/src/capi.rs` の `would_forward_outside_registration` の末尾（今の 525-528 行の `if keysym == 0xFF08 \|\| is_printable_ascii(keysym) { return false; } true`）が、同じ真偽を返す1つの式（`!(keysym == 0xFF08 \|\| is_printable_ascii(keysym))`）になる。`#[allow(...)]` で抑えない。既存の単体テスト・E2E の期待値は変わらない。 | met | .project/review/wave-1.cycle1.md — SC1 |
| リポジトリの根に `rust-toolchain.toml` があり、`channel = "1.100.1"` と、clippy・rustfmt を含む components を持つ。`flake.nix` の開発環境の Rust はこのファイルから作られ（fenix の `fromToolchainFile` など）、`nix develop -c rustc --version` が `rustc 1.100.1` を、`nix develop -c cargo clippy --version` が同じ版の clippy を返す。`libsekka/` の中には `rust-toolchain.toml` を置かない。 | met | .project/review/wave-1.cycle1.md — SC2 |
| ルートの CI の `libsekka (Rust)` ジョブと、公開 libsekka の CI（`libsekka/.github/workflows/ci.yml`）の Rust を入れる手順がどちらも 1.100.1 を使い（`@stable` でない）、clippy と rustfmt を入れる。Arch の pacman で `rust` を入れるジョブ（ルートの `fcitx5-sekka`、`.github/ci/e2e.sh`、`fcitx5-sekka/.github/workflows/ci.yml`）は変えない。 | met | .project/review/wave-1.cycle1.md — SC3 |
| project Verify（tools/tests・cargo build/cinstall/test・`cargo clippy --all-targets -- -D warnings`・`cargo fmt --check`・cmake・ctest・`e2e/` の pytest）が、1.100.1 の開発環境で、レビュー対象 HEAD ですべて通る。 | met | .project/review/wave-1.cycle1.md — SC4 |

## Contents

- build/evidence.json
- build/verify-ledger.jsonl
- intent/INTENT.md
- plan/PLAN.md
- research/DOCS-AUDIT.md
- research/SYNTHESIS.md
- research/evidence-codebase.md
- review/FINAL.md
- review/final-gap-1.md
- review/wave-1.cycle1.md
- tasks/T001-clippy-fix-and-toolchain-pin.md

## Notes

- none
