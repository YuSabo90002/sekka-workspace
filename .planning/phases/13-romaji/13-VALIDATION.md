---
phase: "13"
slug: "romaji"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: validated
nyquist_compliant: true
wave_0_complete: true
created: "2026-10-03"
---

# Phase 13 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.
> 出典: `13-RESEARCH.md` の `## Validation Architecture`。

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | 3 層: `cargo test`（Rust 単体、lib 438 件 passed・1 ignored ＋ bin 21 件）／ `ctest`（GTest、76 件）／ `pytest`（隔離 DBus E2E、196 passed・1 xfailed） |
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
| 13-01-01 | 13-01 | 1 | ROMA-02 | — | N/A | unit + E2E（tracer） | `(cd libsekka && cargo test v_row_outputs_use_u3046_u309b)` ／ `(cd libsekka && cargo test candidate::tests::)`（`spaced_voiced_mark_after_u_becomes_a_single_vu_in_katakana`・`vaiorin_typed_through_the_context_reaches_the_katakana_candidate`）／ `(cd e2e && pytest test_romaji_rules.py -k Vaiorin)` | ✅ | ✅ green |
| 13-01-01 | 13-01 | 1 | ROMA-06 | — | N/A | unit | `(cd libsekka && cargo test legacy_rules_keep_their_outputs_except_wi_and_we)` ／ `(cd libsekka && cargo test every_rule_input_is_unique_so_rule_map_never_drops_a_rule)` | ✅ | ✅ green |
| 13-01-02 | 13-01 | 1 | ROMA-01 | — | N/A | unit | `(cd libsekka && cargo test ye_youon_spellings_produce_small_e_youon)` | ✅ | ✅ green |
| 13-01-02 | 13-01 | 1 | ROMA-03 | — | N/A | unit | `(cd libsekka && cargo test w_series_rules_and_the_new_spellings_of_wi_and_we)` | ✅ | ✅ green |
| 13-01-02 | 13-01 | 1 | ROMA-04 | — | N/A | unit | `(cd libsekka && cargo test yi_series_produces_small_i_youon)` ／ `(cd libsekka && cargo test thu_dhu_produce_teyu_and_deyu)` | ✅ | ✅ green |
| 13-01-02 | 13-01 | 1 | ROMA-05 | — | N/A | unit | `(cd libsekka && cargo test l_small_lya_lyu_lyo_lwa_produce_small_kana)` | ✅ | ✅ green |
| 13-01-02 | 13-01 | 1 | ROMA-06 / TEST-06 | — | N/A | unit | `(cd libsekka && cargo test rules_left_out_keep_their_current_output)` ／ `sokuon_reaches_the_new_rules_through_the_generic_rule` ／ `words_spelled_with_the_new_rules_convert_as_intended` | ✅ | ✅ green |
| 13-01-03 | 13-01 | 1 | TEST-06 | — | N/A | unit | `(cd libsekka && cargo test newly_spellable_lowercase_words_move_from_symbol_to_hiragana_convertible)` ／ `(cd libsekka && cargo test okurigana_boundary_splits_a_new_rule_into_stem_and_okuri)` | ✅ | ✅ green |
| 13-02-01 | 13-02 | 2 | ROMA-01 / TEST-06 | — | N/A | E2E | `(cd e2e && pytest test_romaji_rules.py)`（`tye`・`java`・`vim`） | ✅ | ✅ green |
| 13-02-02 | 13-02 | 2 | ROMA-03 / TEST-06 | — | N/A | 文書 + 3 層フル | Task 2 の automated verify（README の節と差分の境界）／ `build_command` → Full suite command | ✅ | ✅ green |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [x] `libsekka/src/romaji.rs` の `mod tests` — 旧 151 規則のスナップショット（変更前の表から生成）・`wi`/`we` の変更・入力綴りの一意性・3 形（小文字／先頭大文字／語中大文字）・コードポイント・規則グループ別のテスト
- [x] `libsekka/src/candidate.rs` の `mod tests` — 「う゛」→「ヴ」合成、`Vaiorin` のカタカナ候補
- [x] `libsekka/src/conversion.rs` の `mod tests` — D-212 の Symbol→HiraganaConvertible の移動と `vim` が Symbol のまま
- [x] `e2e/test_romaji_rules.py` — 新規（`tye`、`Vaiorin`、`java`、`vim`）。`e2e/conftest.py` は触らない
- [x] Framework install: 不要（既存）

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| （なし） | — | — | — |

*All phase behaviors have automated verification.*

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 120s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** approved 2026-10-03

---

## Validation Audit 2026-10-03

| Metric | Count |
|--------|-------|
| Gaps found | 0 |
| Resolved | 0 |
| Escalated | 0 |

- 要件 7 件（ROMA-01〜06・TEST-06）すべて COVERED。SUMMARY の coverage が参照する単体テスト 15 本と E2E 4 本の実在を確認。
- 実行結果: `build_command` 成功 → `cargo test` lib 438 passed・1 ignored ＋ bin 21 passed（うち `cargo test romaji` 68 passed）／ `ctest` 76/76 ／ `pytest test_romaji_rules.py` 4 passed ／ E2E 全体 196 passed・1 xfailed（xfail は Phase 03.1 由来の strict xfail で本フェーズと無関係）。
- 持ち越し（ギャップ扱いしない）: `xyi`/`lyi`/`vyi` の副作用の未固定（REVIEW IN-03、ROMA-F 系へ）。計画どおりの意図的な不固定で、Phase 13 の要件外。
