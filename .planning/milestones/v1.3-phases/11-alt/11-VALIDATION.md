---
phase: "11"
slug: "alt"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: validated
nyquist_compliant: true
wave_0_complete: true
created: "2026-09-29"
validated: "2026-10-01"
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
| **Estimated runtime** | ~120 seconds（3層。2026-10-01 実測: E2E 119.4s、cargo・ctest は各1秒未満） |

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
| 11-01-T1 | 11-01 | 1 | ALT-01 / ALT-02 | — | N/A | unit + ctest + e2e | `(cd libsekka && cargo test --lib alt)` / `ctest --test-dir fcitx5-sekka/build -R Alt` / `(cd e2e && pytest test_alt_passthrough.py -k 空のときのAlt印字キー)` | ✅ | ✅ green |
| 11-02-T1 | 11-02 | 2 | ALT-01 / ALT-02 | — | N/A | unit + e2e | `(cd libsekka && cargo test --lib alt)` / `(cd e2e && pytest test_alt_passthrough.py -k "ローマ字入力中 or 確定表示中 or 候補ウインドウ中 or 学習")` | ✅ | ✅ green |
| 11-03-T1 | 11-03 | 3 | ALT-03 | — | N/A | unit + e2e | `(cd libsekka && cargo test --lib -- alt_shift alt_printable_ascii_boundaries)` / `(cd e2e && pytest test_alt_passthrough.py -k "AltShift or キーリピート")` | ✅ | ✅ green |
| 11-03-T2 | 11-03 | 3 | ALT-03 | — | N/A | unit + e2e | `(cd libsekka && cargo test --lib with_alt)` / `(cd e2e && pytest test_alt_passthrough.py -k "文字でないキー or 重なった or 離した")` | ✅ | ✅ green |
| 11-04-T1 | 11-04 | 4 | TEST-04 | — | N/A | e2e + full suite | 3層フルスイート（`test_alt_passthrough.py` 31ケース + 無改変の `test_word_registration.py`） | ✅ | ✅ green |
| 11-05-T1〜T3 | 11-05 | 5 | TEST-05 | — | N/A | manual | — （Manual-Only 参照。`11-D189-UAT.md` 判定 PASS） | ✅ | ✅ manual pass |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [x] `e2e/test_alt_passthrough.py` — ALT-01〜03 の主要フロー（新規、31ケース）
- [x] Alt 修飾ビット（`1 << 3`）を E2E から送る手段（テスト内定数 `ALT`。`dbus_helpers.py` は不変）
- [x] `libsekka/src/capi.rs::a_printable_symbol_with_ctrl_alt_or_super_commits_and_forwards` の分割・改修（11-01 で `…_with_ctrl_or_super_commits_and_forwards_even_with_alt` / `…_with_alt_alone_is_appended_without_alt_and_not_forwarded` に分割）

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Hyprland 実機での D-189 の6項目（Vim `dd` / `3dd` / `:w` / `j` リピート、確定表示中 `Alt+d`、gedit 登録→再変換） | TEST-05 | 実コンポジタ・実アプリ（Alacritty / gedit）への届き方とキーリリースの影響（研究の A2）は隔離 DBus では観測できない | `09-D156-UAT.md` / `10-D170-UAT.md` と同じ手順（実 fcitx5 停止 → 隔離 fcitx5 起動 → その後にアプリ起動、`/proc/*/exe` で判定、検証後に実 fcitx5 を再開）。結果は `11-D189-UAT.md`（V1〜V6 全て ok、判定 PASS） |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 120s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** approved 2026-10-01

---

## Validation Audit 2026-10-01

| Metric | Count |
|--------|-------|
| Gaps found | 0 |
| Resolved | 0 |
| Escalated | 0 |

要件の対応: ALT-01 / ALT-02 / ALT-03 / TEST-04 は COVERED（自動）、TEST-05 は設計上の Manual-Only（UAT 判定 PASS）。

HEAD（`a05177c`）で3層を再実行: `cargo test` lib 408 / bin 19 passed、ctest 76/76、`pytest e2e` 189 passed / 1 xfailed（Phase 03.1 から strict で残る既存の `test_脱落_Henkaでは変換が上位5件に含まれる`）、119.40s。
