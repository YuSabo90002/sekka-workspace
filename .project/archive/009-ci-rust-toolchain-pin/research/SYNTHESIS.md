# Synthesis

<!-- Quick lane（INTENT.md「Lane: quick」）: research と decide は飛ばした。INTENT.md と
     evidence-codebase.md が既に決めていることだけを Settled として写す。新しい決定は置かない。 -->

## Settled

- clippy の直し — `libsekka/src/capi.rs:525-528` を `!(keysym == 0xFF08 || is_printable_ascii(keysym))` の1つの式にする。`#[allow]` で抑えない（INTENT SC1・N1、ユーザーの裁定「1-7: 全部 recommended」の Q1 (a)）
- 版 — リポジトリの根の `rust-toolchain.toml` に `channel = "1.100.1"`（clippy・rustfmt を含む）。`flake.nix` の Rust はこのファイルから作る（fenix の `fromToolchainFile` など）。`libsekka/` には置かない（INTENT SC2・E1・N3、Q2 (a)・Q3 (a)）
- CI — ルートの `libsekka (Rust)` ジョブ（`.github/workflows/ci.yml:18`）と公開 libsekka の CI（`libsekka/.github/workflows/ci.yml:15`・`:32`）の `dtolnay/rust-toolchain@stable` を 1.100.1 にする。Arch の pacman のジョブは変えない（INTENT SC3・E2・N2、Q3 (a)・Q4 (a)）
- 今の版 — 手元は fenix `latest`（`flake.nix:18-24`、`flake.lock` で 1.96.0-nightly 2026-03-14）。`rust-toolchain.toml`・`rust-version` は無く、`clippy.toml` に `msrv = "1.70.0"` だけ。1.100 の clippy で落ちるのは `capi.rs:525` の1件だけ（evidence-codebase.md）
- 範囲外 — `msrv`・`rust-version`、版の文字列、公開ミラーへの push（INTENT Scope: out、Q5 (a)・Q6 (a)）
- 検証の安全・言語・project Verify — M008 と同じ。ただし project Verify は 1.100.1 の開発環境（`nix develop`）の中で流す（INTENT SC4・N4・N5）

## Decisions

- None

## For the planner

- **Wave-1 blockers**: なし（quick lane、未決なし）
- **Walking skeleton**: 1つの wave に1つの task。T001 が `capi.rs` の1行・`rust-toolchain.toml`・`flake.nix`/`flake.lock`・CI の2つの YAML を変え、1.100.1 の開発環境で project Verify を通す（SC1〜SC4）。
- **Pitfalls → tasks**: PATH にある古い nightly の cargo で Verify を流して版の違いを見逃す → T001（Verify で `nix develop` の rustc が 1.100.1 であることを確かめ、その中で project Verify を流す）。1.100.1 で新しく出た警告を抑えて通す → T001（N4）。`rust-toolchain.toml` を `libsekka/` に置く → T001（N3）。

## User rulings

- 「1-7: 全部 recommended」（2026-11-28、define）
- 「E1-E4, N1-N5: 全部 recommended   approve」（2026-11-28、define）

## Still unknown

- なし
