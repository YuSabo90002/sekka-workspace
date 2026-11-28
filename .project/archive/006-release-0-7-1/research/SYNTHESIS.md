# Synthesis

<!-- Quick lane（INTENT.md「Lane: quick」）: research と decide は飛ばした。INTENT.md と
     evidence-codebase.md が既に決めていることだけを Settled として写す。新しい決定は置かない。 -->

## Settled

- 版 — 両サブツリーとも 0.7.1。表記は5か所（`libsekka/Cargo.toml:3`、`libsekka/Cargo.lock` の sekka の項目、`fcitx5-sekka/CMakeLists.txt:2` の `project()`、`:28` の `# GITHUB_ACTION_BUILD_SEKKA_VERSION=`、metainfo の `<releases>` の先頭）。README・CHANGELOG に版の記載は無い（INTENT SC1、evidence-codebase.md）
- metainfo — `<release version="0.7.1" date="…"/>` を先頭に足し、日付は版を上げるコミットの日付、`<description>` は付けない。既存の行は残す（INTENT SC1・E1、ユーザーの裁定「1-6: 全部 recommended」の Q2 (a)）
- 下限 — `pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.1)`（`fcitx5-sekka/CMakeLists.txt:29`）を `sekka>=0.7.1` にする（INTENT SC2・E2、Q3 (a)）
- 範囲外 — 公開 push・`v0.7.1` タグ・origin の `mirror/*`・GitHub Release・metainfo の変更点・挙動と C ABI の変更（INTENT Scope: out、Q1・Q2・Q5 (a)、N1）
- 前例 — M002 T002 が同じ5か所を 0.6.0 → 0.7.0 にした（`.project/archive/002-release-0-7-0-prep/`）
- 検証の安全・言語・project Verify — M005 と同じ（INTENT Constraints・N3・SC3）

## Decisions

- None

## For the planner

- **Wave-1 blockers**: なし（quick lane、未決なし）
- **Walking skeleton**: 1つの wave に1つの task。T001 が版の5か所と下限を変え、project Verify を通す（SC1〜SC3）。
- **Pitfalls → tasks**: `Cargo.lock` を手で書き換えて他のパッケージの版まで変える → T001（sekka の項目だけ、`cargo build --offline` で lock がずれないこと）。古い release 行を消す・書き換える → T001（E1）。下限を `0.7` や `0.7.0` にする → T001（E2）。

## User rulings

- 「1-6: 全部 recommended」（2026-11-28、define）
- 「E1-E3, N1-N3: 全部 recommended   approve」（2026-11-28、define）

## Still unknown

- なし
