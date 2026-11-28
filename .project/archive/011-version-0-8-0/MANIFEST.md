# Archive — 011-version-0-8-0

Milestone: version-0-8-0
Shipped: 2026-11-29
Final verdict: all criteria met; project verify passed
Waves: 1  Tasks: 1 done / 1 total  Review cycles used: 1
Carried forward: none

## Success criteria at ship

| Criterion | Verdict | Evidence |
|-----------|---------|----------|
| libsekka の版が 0.8.0 になる: `libsekka/Cargo.toml` の `[package]` の `version = "0.8.0"`、`libsekka/Cargo.lock` の `name = "sekka"` の項の `version = "0.8.0"`。開発環境で `cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib` の後、`pkg-config --modversion sekka` が `0.8.0` を返し、`$SEKKA_PREFIX/lib/libsekka.so.0.8.0` があってその SONAME が `libsekka.so.0.8` である。 | met | .project/review/wave-1.cycle1.md — SC1 |
| fcitx5-sekka の版の3か所が 0.8.0 になる: `fcitx5-sekka/CMakeLists.txt` の `project(fcitx5-sekka VERSION 0.8.0 LANGUAGES CXX)`、`# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.8.0`（行の形は変えない）、`pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.8.0)`。`fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in` の `<releases>` の先頭に `<release version="0.8.0" date="<YYYY-MM-DD>"/>` が1行増え、日付は版上げの task が bound branch に land した日（ユーザーの裁定「取り込む日」）。既存の `<release>` 行（0.7.2〜0.1.0）は1文字も変わらない。 | met | .project/review/wave-1.cycle1.md — SC2 |
| 0.8.0 で cinstall した libsekka に対して fcitx5-sekka をビルド・install すると、install した `sekka.so` の `NEEDED` に `libsekka.so.0.8` があり、`libsekka.so.0.7` は無い。 | met | .project/review/wave-1.cycle1.md — SC3 |
| 差分は SC1・SC2 の4ファイル（`libsekka/Cargo.toml`・`libsekka/Cargo.lock`・`fcitx5-sekka/CMakeLists.txt`・metainfo）と task ファイルだけで、`Cargo.lock` の変化は `sekka` の版の1行だけ。project Verify（M010 と同じコマンド: tools/tests・cargo build/cinstall/test・clippy・fmt・cmake・ctest・`e2e/` の pytest）がレビュー対象 HEAD ですべて通る。 | met | .project/review/wave-1.cycle1.md — SC4 |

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
- tasks/T001-version-0-8-0.md

## Notes

- none
