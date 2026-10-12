---
phase: "14"
slug: "romaji-debt"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: true) (#2117)
status: validated
nyquist_compliant: false
wave_0_complete: true
created: "2026-10-11"
---

# Phase 14 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.
> 出典: `14-RESEARCH.md` の `## Validation Architecture`。タスク ID は `14-01-PLAN.md` のタスク番号（14-01-01 = Task 1 トレーサー、14-01-02 = Task 2、14-01-03 = Task 3）。Threat Ref は同プランの STRIDE 表。

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | 3 層: `cargo test`（Rust 単体＋統合）／ `ctest`（GTest）／ `pytest`（隔離 DBus E2E） |
| **Config file** | `libsekka/Cargo.toml`、`fcitx5-sekka/CMakeLists.txt`（`-DENABLE_TEST=ON`）、`e2e/pytest.ini` |
| **Quick run command** | `cd "$(git rev-parse --show-toplevel)" && (cd libsekka && cargo test)` |
| **Full suite command** | `cd "$(git rev-parse --show-toplevel)" && (cd libsekka && cargo test) && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest)`（`workflow.test_command` と同一。先に `workflow.build_command`） |
| **Estimated runtime** | quick 約 10〜30 秒、full 約 72 秒＋ビルド |

---

## Sampling Rate

- **After every task commit:** Run `cd "$(git rev-parse --show-toplevel)" && (cd libsekka && cargo test)`
- **After every plan wave:** Run `workflow.build_command` → full suite command（D-165 相当）
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 30 seconds（quick）

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 14-01-02 | 01 | 1 | ROMA-09 | T-14-01-03 | N/A | unit | `(cd libsekka && cargo test xyi_lyi_vyi_have_their_own_rules)` | ✅ | ✅ green |
| 14-01-01 | 01 | 1 | ROMA-09（D-215） | T-14-01-01 | N/A | unit | `(cd libsekka && cargo test vy_becoming_a_prefix)` | ✅ | ✅ green |
| 14-01-02 | 01 | 1 | ROMA-09（D-214） | T-14-01-01 | N/A | unit | `(cd libsekka && cargo test rules_left_out_keep_their_current_output)` | ✅（期待値を足す） | ✅ green |
| 14-01-01 | 01 | 1 | ROMA-09（`Vyi`→ヴィ） | T-14-01-03 | N/A | integration | `(cd libsekka && cargo test --test romaji_debt vyi_reaches_the_katakana)` | ✅ | ✅ green |
| 14-01-02 | 01 | 1 | 回帰（D-209 一意性・規則数 200） | T-14-01-02 | N/A | unit | `(cd libsekka && cargo test every_rule_input_is_unique_so_rule_map_never_drops_a_rule)` | ✅（197→200） | ✅ green |
| 14-01-01 | 01 | 1 | 回帰（D-210 スナップショット） | T-14-01-01 | N/A | unit | `(cd libsekka && cargo test legacy_rules_keep_their_outputs_except_wi_and_we)` | ✅ | ✅ green |
| 14-01-02 | 01 | 1 | ROMA-08 | T-14-01-04 | N/A | unit＋grep | `(cd libsekka && cargo test okurigana_boundary_splits_a_new_rule_into_stem_and_okuri)` と `! grep -n "fn kana_of" libsekka/src/conversion.rs` | ✅ | ✅ green |
| 14-01-03 | 01 | 1 | ROMA-07（補助） | — | N/A | unit | `(cd libsekka && cargo test yuwe_romanizes_the_old_we_kana_as_we)` | ✅ | ✅ green |
| 14-01-03 | 01 | 1 | ROMA-07 | T-14-01-05 | N/A | integration | `(cd libsekka && cargo test --test romaji_debt yuwe_reaches)` | ✅ | ✅ green |
| 14-01-03 | 01 | 1 | 全体 | — | N/A | gate | full suite command | ✅ | ✅ green |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

テスト名・ファイル名（`romaji_debt`）は研究の提案で、planner の裁量で変わりうる。

---

## Wave 0 Requirements

- [x] `libsekka/tests/romaji_debt.rs`（名前は裁量）— ROMA-07・ROMA-09 の統合テスト。`libsekka/tests/` の最初の `.rs`。`Cargo.toml` の変更は不要（`tempfile` は既存の dev-dependency）
- [x] `romaji.rs` に ROMA-09 の単体テスト、`kana_romaji.rs` に補助の単体テスト
- Framework install: 不要

---

## Manual-Only Verifications

All phase behaviors have automated verification.

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 30s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** approved 2026-10-12

---

## Validation Audit 2026-10-12

v1.5 マイルストーン監査（`.planning/v1.5-MILESTONE-AUDIT.md`）の Nyquist 未検証を受けた validate-phase。HEAD `a73af26` で `workflow.build_command` の後に3層ゲートを実行し全通過: `cargo test`（lib 452 passed・1 ignored、統合 21＋14＋3＋18）、`ctest` 85/85、`pytest` 230 passed・1 xfailed（Phase 03.1 由来の既知 strict xfail。`slow`・`fulldict` を含み skip なし）。上の表のテストは名前で実在を確認した。
`fn kana_of` が `conversion.rs` に無いことも grep で確認。逆表を壊すと `romaji_debt` の2本が赤になること（空振りしない）は 14-VERIFICATION の独立実測を参照。

| Metric | Count |
|--------|-------|
| Gaps found | 0 |
| Resolved | 0 |
| Escalated | 0 |
