---
phase: "8"
slug: "candidate-ranking"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: validated
nyquist_compliant: true
wave_0_complete: true
created: "2026-09-27"
---

# Phase 8 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | cargo test（`libsekka`）/ CTest + GoogleTest（`fcitx5-sekka`、本フェーズは変更なし）/ pytest（`e2e/`） |
| **Config file** | `libsekka/Cargo.toml`、`e2e/pytest.ini`（どちらも変更不要） |
| **Quick run command** | `(cd libsekka && cargo test)` |
| **Full suite command** | `(cd libsekka && cargo test) && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest)` |
| **Estimated runtime** | ~90 seconds（3層合計。Quick は数秒〜十数秒） |

---

## Sampling Rate

- **After every task commit:** Run `(cd libsekka && cargo test)`
- **After every plan wave:** Run the full suite command
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 90 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 8-01-01 | 08-01 | 1 | RANK-01 / RANK-02（D-144 / D-148 / D-149） | — | N/A | unit + e2e | `(cd libsekka && cargo test context::tests::a_fuzzy_candidate_learned_under_another_reading_never_outranks_exact_matches)` / `(cd e2e && pytest -v test_candidate_ranking.py)` | ✅ | ✅ green |
| 8-01-02 | 08-01 | 1 | RANK-01 / RANK-02（D-145 / D-146） | — | N/A | unit | `(cd libsekka && cargo test candidate::tests::)`（`match_stage_maps_…`・`an_unlearned_exact_match_outranks_learned_fuzzy_candidates`・`a_learned_exact_match_outranks_unlearned_exact_matches`・`a_learned_tier_2_candidate_outranks_an_unlearned_tier_1_candidate`・`unlearned_fuzzy_candidates_keep_tier_1_before_tier_2`・`a_learned_fuzzy_candidate_leads_the_fuzzy_stage_behind_every_exact_match`） | ✅ | ✅ green |
| 8-02-01 | 08-02 | 2 | RANK-01 / RANK-02（D-147） | — | N/A | unit | `(cd libsekka && cargo test context::tests::merge_candidate_)` / `(cd libsekka && cargo test learning_a_word_under_a_neighbouring_reading_does_not_lift_it_among_exact_matches)` | ✅ | ✅ green |
| 8-02-02 | 08-02 | 2 | RANK-02（退行なし、D-150 / D-151） | — | N/A | full gate | `(cd libsekka && cargo clippy --all-targets -- -D warnings && cargo test) && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest)` | ✅ | ✅ green |
| 8-03-01 | 08-03 | 3 | RANK-01（D-153、文書） | — | N/A | doc-grep | 08-03-PLAN.md Task 1 `<automated>`（PROJECT.md Key Decisions の行数+1・必須語句） | ✅ | ✅ green |
| 8-03-02 | 08-03 | 3 | RANK-02（D-154、文書） | — | N/A | doc-grep | 08-03-PLAN.md Task 2 `<automated>`（RANK-F1 と todo の訂正、RANK-01/02 行の無改変） | ✅ | ✅ green |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

**注記（WR-02 以降の stale な構造チェック）:** 08-02 Task 1 の2つ目の `<automated>` にある `! grep -qE 'learn_pair[[:space:]]*='`（`merge_candidate` 内に `learn_pair` 代入が無いこと）は、コードレビュー修正 aff1e34（WR-02: 完全一致が曖昧一致の後に来た場合に `learn_pair` も置き換える）で意図的に成り立たなくなった。挙動は `merge_candidate_takes_the_exact_match_frequency_and_tier_when_an_exact_match_arrives_after_a_fuzzy_one` の `learn_pair` の assert で固定されており、テストの欠落ではない。

---

## Wave 0 Requirements

- [x] `libsekka/src/candidate.rs` — RANK-01 / D-146 の回帰テスト
- [x] `libsekka/src/context.rs` — D-147 の `merge_candidate` テストと、`Moto`→元→`Ato` の context レベルのテスト
- [x] `e2e/fixtures/` — あと・もと だけの新しいミニ辞書（D-149）
- [x] `e2e/` — 新しい E2E テストファイル（D-149）

*既存の3層テストゲートがそのまま使える。新設するのはテストだけ。*

---

## Manual-Only Verifications

*All phase behaviors have automated verification.*

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 90s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** approved 2026-09-27

---

## Validation Audit 2026-09-27

| Metric | Count |
|--------|-------|
| Gaps found | 0 |
| Resolved | 0 |
| Escalated | 0 |

実行結果: `cargo test` 330 + 19 passed / clippy `-D warnings` clean / ctest 70/70 / E2E 126 passed, 1 xfailed（`test_candidate_ranking.py` PASSED）。
