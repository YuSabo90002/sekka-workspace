---
phase: "11"
slug: "alt"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-09-29"
---

# Phase 11 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | 3層: `cargo test`（Rust unit）/ `ctest`（GTest, C++）/ `pytest`（隔離 DBus E2E） |
| **Config file** | `libsekka/Cargo.toml`、`fcitx5-sekka/CMakeLists.txt`（`ENABLE_TEST=ON`）、`e2e/pytest.ini` |
| **Quick run command** | `(cd libsekka && cargo test)` |
| **Full suite command** | `(cd libsekka && cargo test) && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest)` |
| **Estimated runtime** | ~90 seconds（3層。Phase 3 時点で約72秒） |

---

## Sampling Rate

- **After every task commit:** Run `(cd libsekka && cargo test)`
- **After every plan wave:** Run the full 3-layer suite
- **Before `/gsd-verify-work`:** Full suite must be green（TEST-04 の必須条件）
- **Max feedback latency:** 120 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 11-XX-XX | TBD | TBD | ALT-01 / ALT-02 | — | N/A | unit + e2e | `(cd libsekka && cargo test)` / `(cd e2e && pytest test_alt_passthrough.py)` | ❌ W0 | ⬜ pending |
| 11-XX-XX | TBD | TBD | ALT-03 | — | N/A | unit + e2e | `(cd libsekka && cargo test)` / `(cd e2e && pytest test_alt_passthrough.py)` | ❌ W0 | ⬜ pending |
| 11-XX-XX | TBD | TBD | TEST-04 | — | N/A | full suite | 3層フルスイート | ✅（`test_word_registration.py` 流用）＋ ❌ W0 | ⬜ pending |

*Task IDs are filled in by the planner/executor once PLAN.md files exist.*

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `e2e/test_alt_passthrough.py` — ALT-01〜03 の主要フロー（新規）
- [ ] Alt 修飾ビット（`1 << 3`）を E2E から送る手段（`dbus_helpers.py` の定数、またはテスト内定数）
- [ ] `libsekka/src/capi.rs::a_printable_symbol_with_ctrl_alt_or_super_commits_and_forwards` の分割・改修（Alt だけ挙動が分かれるため、実装と同時に直さないと第1層が赤になる）

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Hyprland 実機での D-189 の6項目（Vim `dd` / `3dd` / `:w` / `j` リピート、確定表示中 `Alt+d`、gedit 登録→再変換） | TEST-05 | 実コンポジタ・実アプリ（Alacritty / gedit）への届き方とキーリリースの影響（研究の A2）は隔離 DBus では観測できない | `09-D156-UAT.md` / `10-D170-UAT.md` と同じ手順（実 fcitx5 停止 → 隔離 fcitx5 起動 → その後にアプリ起動、`/proc/*/exe` で判定、検証後に実 fcitx5 を再開） |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 120s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
