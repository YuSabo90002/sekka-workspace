# Archive — 003-stability-and-ci

Milestone: stability-and-ci
Shipped: 2026-11-28
Final verdict: all criteria met; project verify passed
Waves: 2  Tasks: 4 done / 4 total  Review cycles used: 1/1
Carried forward: none

## Success criteria at ship

| Criterion | Verdict | Evidence |
|-----------|---------|----------|
| `test_CtrlJで変換した後に打つとauxUpに日本語のガイドが出る` が落ちた原因を特定して task の Log と修正のコミットに記録し、それを直す。直したあとは、E2E 全体を2つの worktree で同時に回すことを3回くり返してすべて通り、さらにこのテストを単独で20回くり返して毎回通る。 | met | .project/tasks/T001-suppress-im-information.md（## Log）; e2e/conftest.py（`_write_profile` の追加 +18 行）; e2e/test_fcitx5_im_information.py; .project/review/wave-1.cycle1.md — T001/AC3〜AC6・SC1 |
| ルート CI（`.github/workflows/ci.yml`）に `python3 -m pytest -p no:cacheprovider tools/tests` を回すジョブがあり、pull_request と master への push の両方で走り、テストが1件でも落ちればジョブが失敗する。checkout は履歴をすべて取り込む（`fetch-depth: 0`）。履歴が足りない checkout では、commitlint のテストは skip で黙って通らず失敗する。 | met | .github/workflows/ci.yml:3-7, :76-91; tools/tests/test_commitlint.py:88-103, :192-213, :237; .project/tasks/T002-tools-tests-ci.md（Log「Verify 実行 pass（test_commitlint.py 44 passed、skip なし。tools/tests 全体 60 passed）」）; .project/build/verify-ledger.jsonl（commit 449c57c、`60 passed in 0.78s`）; .project/research/SYNTHESIS.md D4・Q2 |
| モノレポのローカルタグ `v0.7.0` が無い。search space はモノレポのローカルのタグ、check は `git tag -l v0.7.0`、absent result は出力が空。公開2リポジトリの `v0.7.0`（`git ls-remote --tags libsekka-public` と `fcitx5-sekka-public` で見える）と、ローカルの `v0.1.0`〜`v0.6.0` は変わらない。 | met | .project/tasks/T003-remove-local-v0-7-0-tag.md（Context・Log の前後の `show-ref`）; .project/review/wave-1.cycle1.md — T003 |
| project Verify（`tools/tests`・cargo test・`cargo clippy --all-targets -- -D warnings`・`cargo fmt --check`・ctest・`e2e/` の pytest）が、レビュー対象 HEAD ですべて通る。 | met | .project/review/final-gap-1.md; .project/build/verify-ledger.jsonl — 449c57c3d95467d9da103c91536b17b3c7df08b4 |

## Contents

- build/evidence.json
- build/verify-ledger.jsonl
- intent/INTENT.md
- plan/PLAN.md
- research/DOCS-AUDIT.md
- research/RESEARCH.md
- research/SYNTHESIS.md
- research/evidence-codebase.md
- research/evidence-pitfalls.md
- research/evidence-stack.md
- review/FINAL.md
- review/final-gap-1.md
- review/wave-1.cycle1.md
- review/wave-2.cycle1.md
- tasks/T001-suppress-im-information.md
- tasks/T002-tools-tests-ci.md
- tasks/T003-remove-local-v0-7-0-tag.md
- tasks/T004-e2e-ci-job.md

## Notes

- none
