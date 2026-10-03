---
phase: "13"
slug: "romaji"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-10-03"
---

# Phase 13 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.
> 出典: `13-RESEARCH.md` の `## Validation Architecture`。

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | 3 層: `cargo test`（Rust 単体、lib 423 件 passed・1 ignored ＋ bin 21 件が現状緑）／ `ctest`（GTest、76 件）／ `pytest`（隔離 DBus E2E、193 件収集） |
| **Config file** | `libsekka/Cargo.toml`、`fcitx5-sekka/CMakeLists.txt`（`-DENABLE_TEST=ON`）、`e2e/pytest.ini` |
| **Quick run command** | `cd "$(git rev-parse --show-toplevel)" && (cd libsekka && cargo test romaji)` |
| **Full suite command** | `cd "$(git rev-parse --show-toplevel)" && (cd libsekka && cargo test) && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest)`（`workflow.test_command` と同一） |
| **E2E の前提** | 先に `.planning/config.json` の `workflow.build_command` を実行（`.sekka-prefix` の `libsekka.so` / `sekka.so` を更新。`sekka_addon_fresh` が古い `.so` を弾く） |
| **Estimated runtime** | quick 数秒／full 約 75 秒＋ビルド |

---

## Sampling Rate

- **After every task commit:** Run `cd "$(git rev-parse --show-toplevel)" && (cd libsekka && cargo test)`
- **After every plan wave:** `build_command` → Full suite command（D-165 相当）
- **Before `/gsd-verify-work`:** Full suite must be green（VERIFICATION は `code-review --fix` の後）
- **Max feedback latency:** 120 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 13-xx | TBD | TBD | ROMA-01 | — | N/A | unit | `(cd libsekka && cargo test romaji::tests::ye_)` | ❌ W0 | ⬜ pending |
| 13-xx | TBD | TBD | ROMA-02 | — | N/A | unit + E2E | `(cd libsekka && cargo test romaji::tests::v_row)` ／ `(cd libsekka && cargo test candidate::tests::)` ／ `(cd e2e && pytest test_romaji_rules.py -k Vaiorin)` | ❌ W0 | ⬜ pending |
| 13-xx | TBD | TBD | ROMA-03 | — | N/A | unit | `(cd libsekka && cargo test romaji::tests::w_series)` | ❌ W0 | ⬜ pending |
| 13-xx | TBD | TBD | ROMA-04 | — | N/A | unit | `(cd libsekka && cargo test romaji::tests::yi_series)` ／ `(cd libsekka && cargo test romaji::tests::thu_dhu)` | ❌ W0 | ⬜ pending |
| 13-xx | TBD | TBD | ROMA-05 | — | N/A | unit | `(cd libsekka && cargo test romaji::tests::l_small)` | ❌ W0 | ⬜ pending |
| 13-xx | TBD | TBD | ROMA-06 | — | N/A | unit | `(cd libsekka && cargo test romaji::tests::legacy_rules)` ／ `(cd libsekka && cargo test romaji::tests::every_rule_input_is_unique)` ／ `(cd libsekka && cargo test conversion::tests::)` | ❌ W0 | ⬜ pending |
| 13-xx | TBD | TBD | TEST-06 | — | N/A | 3 層フル | `build_command` → Full suite command ／ `(cd e2e && pytest test_romaji_rules.py)` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `libsekka/src/romaji.rs` の `mod tests` — 旧 151 規則のスナップショット（変更前の表から生成）・`wi`/`we` の変更・入力綴りの一意性・3 形（小文字／先頭大文字／語中大文字）・コードポイント・規則グループ別のテスト
- [ ] `libsekka/src/candidate.rs` の `mod tests` — 「う゛」→「ヴ」合成、`Vaiorin` のカタカナ候補
- [ ] `libsekka/src/conversion.rs` の `mod tests` — D-212 の Symbol→HiraganaConvertible の移動と `vim` が Symbol のまま
- [ ] `e2e/test_romaji_rules.py` — 新規（`tye`、`Vaiorin`、`java`、`vim`）。`e2e/conftest.py` は触らない
- [ ] Framework install: 不要（既存）

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| （なし） | — | — | — |

*All phase behaviors have automated verification.*

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 120s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
