# Archive — 006-release-0-7-1

Milestone: release-0-7-1
Shipped: 2026-11-28
Final verdict: all criteria met; project verify passed
Waves: 1  Tasks: 1 done / 1 total  Review cycles used: 1
Carried forward: none

## Success criteria at ship

| Criterion | Verdict | Evidence |
|-----------|---------|----------|
| 版の5か所が 0.7.1 にそろう: `libsekka/Cargo.toml` の `version = "0.7.1"`、`libsekka/Cargo.lock` の sekka の項目、`fcitx5-sekka/CMakeLists.txt` の `project(fcitx5-sekka VERSION 0.7.1 ...)` と `# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.7.1`、`fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in` の `<releases>` の先頭に足した `<release version="0.7.1" date="…"/>`（日付は版を上げるコミットの日付、`<description>` は付けない）。既存の release 行（0.7.0〜0.1.0）はそのまま残る。`libsekka/`・`fcitx5-sekka/` の追跡ファイルで `0.7.0` を含むのは metainfo の過去の release 行だけになる。 | met | .project/review/wave-1.cycle1.md — SC1 |
| `fcitx5-sekka/CMakeLists.txt` の `pkg_check_modules` が `sekka>=0.7.1` を求め、`cargo cinstall` した libsekka 0.7.1 に対して fcitx5-sekka の configure とビルドが通る。 | met | .project/review/wave-1.cycle1.md — SC2 |
| project Verify（tools/tests・cargo build/cinstall/test・clippy・fmt・cmake・ctest・`e2e/` の pytest）が、レビュー対象 HEAD ですべて通る。 | met | .project/review/wave-1.cycle1.md — SC3 |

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
- tasks/T001-version-0-7-1.md

## Notes

- none
