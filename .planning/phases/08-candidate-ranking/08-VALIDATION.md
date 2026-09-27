---
phase: "8"
slug: "candidate-ranking"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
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

（プラン確定後に planner / validate-phase が Task ID を埋める。要件 → テストの対応は 08-RESEARCH.md §Validation Architecture を参照）

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 8-TBD | TBD | TBD | RANK-01 | — | N/A | unit | `(cd libsekka && cargo test candidate::)` | ❌ W0 | ⬜ pending |
| 8-TBD | TBD | TBD | RANK-01 (D-147) | — | N/A | unit | `(cd libsekka && cargo test context::)` | ❌ W0 | ⬜ pending |
| 8-TBD | TBD | TBD | RANK-01 / RANK-02 | — | N/A | e2e | `(cd e2e && pytest -k <新規E2E>)` | ❌ W0 | ⬜ pending |
| 8-TBD | TBD | TBD | RANK-02（退行なし） | — | N/A | unit | `(cd libsekka && cargo test)` | ✅ | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `libsekka/src/candidate.rs` — RANK-01 / D-146 の回帰テスト
- [ ] `libsekka/src/context.rs` — D-147 の `merge_candidate` テストと、`Moto`→元→`Ato` の context レベルのテスト
- [ ] `e2e/fixtures/` — あと・もと だけの新しいミニ辞書（D-149）
- [ ] `e2e/` — 新しい E2E テストファイル（D-149）

*既存の3層テストゲートがそのまま使える。新設するのはテストだけ。*

---

## Manual-Only Verifications

*All phase behaviors have automated verification.*

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 90s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
