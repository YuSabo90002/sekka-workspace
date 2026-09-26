---
phase: 04-user-dictionary-learning
verified: 2026-09-26T01:02:59Z
status: passed
score: 4/4 must-haves verified
covered_files:
  - ".planning/REQUIREMENTS.md"
  - ".planning/codebase/CONCERNS.md"
  - ".planning/phases/04-user-dictionary-learning/04-01-PLAN.md"
  - ".planning/phases/04-user-dictionary-learning/04-01-SUMMARY.md"
  - ".planning/phases/04-user-dictionary-learning/04-02-PLAN.md"
  - ".planning/phases/04-user-dictionary-learning/04-02-SUMMARY.md"
  - ".planning/phases/04-user-dictionary-learning/04-03-PLAN.md"
  - ".planning/phases/04-user-dictionary-learning/04-03-SUMMARY.md"
  - ".planning/phases/04-user-dictionary-learning/04-04-PLAN.md"
  - ".planning/phases/04-user-dictionary-learning/04-04-SUMMARY.md"
  - ".planning/phases/04-user-dictionary-learning/04-05-PLAN.md"
  - ".planning/phases/04-user-dictionary-learning/04-05-SUMMARY.md"
  - ".planning/phases/04-user-dictionary-learning/04-CONTEXT.md"
  - ".planning/phases/04-user-dictionary-learning/04-REQUIREMENTS-BEFORE-COMPLETE.md"
  - ".planning/phases/04-user-dictionary-learning/04-REQUIREMENTS-GUARD.md"
  - ".planning/phases/04-user-dictionary-learning/04-REVIEW.md"
  - ".planning/phases/04-user-dictionary-learning/04-SAVE-TIMING.md"
  - ".planning/phases/04-user-dictionary-learning/04-VALIDATION.md"
  - "e2e/conftest.py"
  - "e2e/fixtures/learning-dict.skk"
  - "e2e/pytest.ini"
  - "e2e/test_learning_persistence.py"
  - "fcitx5-sekka/src/sekka.cpp"
  - "fcitx5-sekka/src/sekka.h"
  - "fcitx5-sekka/test/CMakeLists.txt"
  - "fcitx5-sekka/test/save_test.cpp"
  - "libsekka/bin/sekka-dict-tool.rs"
  - "libsekka/src/capi.rs"
  - "libsekka/src/context.rs"
  - "libsekka/src/dictionary/immutable_dict.rs"
  - "libsekka/src/dictionary/mod.rs"
  - "libsekka/src/dictionary/user_dict.rs"
  - "specs/001-fcitx5-sekka-impl/contracts/libsekka-capi.md"
  - "specs/001-fcitx5-sekka-impl/spec.md"
covered_digest: "v1:sha256:42bc4b8d43b682fe2b3bce68b223f411f57c35172e62731af84d8b15db5dd4af"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: gaps_found
  previous_score: 3/4
  gaps_closed:
    - "SC4: 04-REVIEW.md WR-01 (record_selection's serialize_error leaked across fetch_and_update CAS retries) — fixed by commit 31074bb, confirmed live in libsekka/src/dictionary/user_dict.rs"
  gaps_remaining: []
  regressions: []
---

# Phase 4: ユーザー辞書・学習機能検証 Verification Report

**Phase Goal:** ユーザーが選択した変換候補の頻度が学習され、fcitx5を再起動しても優先候補として表示され続ける
**Verified:** 2026-09-26T01:02:59Z
**Status:** passed
**Re-verification:** Yes — after gap closure (WR-01 fix, commits `31074bb` + `2d29d6d`)

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | SC1 — 同じ読みに対し繰り返し選択した候補が、以降の変換で優先的に上位表示される（FR-012） | ✓ VERIFIED | Regression check (quick, not full re-litigation): `libsekka/src/candidate.rs` `sort_candidates` still sorts by `group_rank` then `frequency` (descending) before tier/score — read live, unchanged since prior run. Live-run `pytest -k "SIGTERM再起動後も保持される or fcitx5_rによる置き換え後も保持される"` → both PASS (re-run this session). Real-Wayland human UAT for this exact flow was already performed and reported `pass` (orchestrator fact) — not re-requested. |
| 2 | SC2 — 選択頻度データがユーザー辞書ファイルに実際にディスクへ永続化される（file-level, D-101） | ✓ VERIFIED | Live-run `pytest -k "学習した頻度がユーザー辞書ファイルの中身として残る"` → PASS this session. Confirms file-content evidence via `sekka-dict-tool dump` against on-disk `user-dict.db`, independent of candidate-order (D-101 conflation trap avoided — separate test, separate assertion). |
| 3 | SC3 — fcitx5を再起動（`fcitx5 -r`）した後も学習済みの優先順位が保持されている（FR-013） | ✓ VERIFIED | Live-run of both graceful-path E2E tests (`SIGTERM再起動後も保持される`, `fcitx5_rによる置き換え後も保持される`) passes this session. `SekkaEngine::save()` (`fcitx5-sekka/src/sekka.cpp:255-267`) read live and unchanged: guards `!userDict_`, calls `sekka_dictionary_save(userDict_)`, logs only path+code on failure (D-102), never blocks input (D-35). Comment block re-confirms the durability is honestly attributed to sled's pre-existing default flush (`flush_every_ms=500`, Drop flush) per D-98, not newly invented by `save()`. `ctest -R SekkaSaveTest` re-run live this session: 5/5 pass. Real-Wayland human UAT already performed and reported `pass`, corroborated by an orchestrator-captured isolated-HOME dictionary dump (`かんj/感/1`, `かんじ/幹事/3`) — not re-requested. |
| 4 | SC4 — 検証で発見した不具合はすべて修正され、上記1〜3が再検証済みである | ✓ VERIFIED | The prior run's single gap (`04-REVIEW.md` WR-01) is closed. See "WR-01 Closure Assessment" below for the full reasoning on why this closure is accepted without a new deterministic race test. SC1-SC3 above are independently re-verified live in this same session, not merely carried forward from the prior report's claims. |

**Score:** 4/4 truths verified (0 present, behavior-unverified)

### WR-01 Closure Assessment (SC4 detail)

**What changed:** `libsekka/src/dictionary/user_dict.rs`'s `record_selection` now executes `serialize_error = None;` as the unconditional first statement inside the `fetch_and_update` closure (confirmed by reading the current file — the statement precedes the `match old { ... }` deserialization branch with no intervening logic). Previously the flag was declared once outside the closure and never reset per retry.

**Why this closure is accepted as a real fix, not just a documented shrug:**

1. **The fix is provable by control-flow reading, not just plausible.** `sled::Tree::fetch_and_update`'s loop (confirmed against the vendored `sled-0.34.7` source in the prior review, re-confirmed unchanged this session) calls the closure, attempts `compare_and_swap`, and **returns immediately on success** — otherwise it loops with fresh data and calls the closure again. This means the *last* closure invocation before `fetch_and_update` returns is, by construction, always the one whose result was actually committed. Since `serialize_error = None` is now the unconditional first statement of every invocation, the value read after `fetch_and_update` returns can only ever reflect the outcome of that final, committed invocation — no earlier (losing) invocation's stale error can survive. This is a deterministic, single-thread-local control-flow guarantee; establishing it does not actually require reproducing a specific cross-thread race, unlike the class of bugs where a synchronization test would add real evidence.
2. **The invariant the original defect protected (no data loss) is unchanged and re-verified live.** Both failure branches inside the closure still `return old.map(|b| b.to_vec())` — never a bare `None` (which sled would treat as a delete). Confirmed by reading the current file.
3. **The two pre-existing, deterministic regression tests still pass live this session** (`cargo test --lib record_selection`, re-run in this verification): `record_selectionは壊れた値のキーを削除せずエラーを返す` (data-loss invariant) and `record_selectionは8スレッド各100回で頻度がちょうど800になる` (lost-update regression, 8×100=800 exactly) — both `ok`, matching the pre-fix baseline count.
4. **The decision not to add a new test for the exact interleaving is honestly disclosed, not silently omitted**, and is consistent with this project's own established norm for reporting an unachievable deterministic RED rather than fabricating one or shipping a flaky timing test (`04-04-SUMMARY.md`'s TDD Gate Compliance / Unexpected-Green precedent; `04-REVIEW.md` WR-01's own "Status: RESOLVED" note states this reasoning explicitly). Given point 1 above, this is not a gap in coverage so much as a case where the correctness argument does not depend on reproducing the race at all.
5. **`04-REVIEW.md` now carries `Status: RESOLVED` for WR-01** with the correct commit reference (`31074bb`), and `04-02-SUMMARY.md`, `.planning/STATE.md` all consistently record the same fix and the same honest non-fabrication rationale — no document overclaims a new regression test that doesn't exist.

**Verdict:** SC4 is accepted as fully closed. This is not a behavior-dependent truth requiring a runtime race reproduction for VERIFIED status — the specific ordering guarantee it depends on (serialize_error reflects only the last/winning closure invocation) is established by the loop's return-on-success control flow, which is deterministic and provable by direct code reading, not contingent on scheduling luck.

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `libsekka/src/dictionary/mod.rs` | `Dictionary::save()` default impl | ✓ VERIFIED | Unchanged since prior run; regression-checked (file present, referenced by `ImmutableFileDict`). |
| `libsekka/src/dictionary/user_dict.rs` | CAS-atomic `record_selection` + `save()` override, WR-01 fixed | ✓ VERIFIED | `fetch_and_update`-based CAS present and wired; `serialize_error = None;` now first statement in closure (line ~162); `save()` delegates to `UserDict::save`. Read live this session. |
| `libsekka/src/context.rs` | `SekkaContext::save_dictionaries()` | ✓ VERIFIED | Unchanged since prior run; regression-checked. |
| `libsekka/src/capi.rs` | `sekka_context_save_dictionaries` + `sekka_dictionary_save` | ✓ VERIFIED | Unchanged since prior run; regression-checked. |
| `libsekka/bin/sekka-dict-tool.rs` | `dump` subcommand | ✓ VERIFIED | Unchanged since prior run. |
| `fcitx5-sekka/src/sekka.h` / `sekka.cpp` | `SekkaEngine::save()` override | ✓ VERIFIED | Read live this session (`sekka.cpp:255-267`); unchanged. |
| `fcitx5-sekka/test/save_test.cpp` | GoogleTest for save C ABI | ✓ VERIFIED | `ctest -R SekkaSaveTest` re-run live this session: 5/5 pass. |
| `e2e/test_learning_persistence.py` | SC2/SC3 acceptance E2E | ✓ VERIFIED | All three acceptance-tier tests re-run live this session: 3 passed. |
| `04-REVIEW.md` | WR-01 marked resolved with commit ref | ✓ VERIFIED | `Status: RESOLVED (2026-09-26, ... commit 31074bb)` confirmed present and matches the actual diff. |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `fcitx5-sekka/src/sekka.cpp` (`SekkaEngine::save`) | `libsekka/src/capi.rs` (`sekka_dictionary_save`) | hand-written C ABI forward decl | ✓ WIRED | Unchanged since prior run; not touched by the gap-closure fix. |
| `e2e/test_learning_persistence.py` | `libsekka/src/dictionary/user_dict.rs` (`record_selection`) | `flush_last_commit` → `record_selection` → sled → restart → `lookup` → `sort_candidates` | ✓ WIRED (behaviorally exercised) | Re-confirmed live this session via the 3 passing acceptance tests. |
| `libsekka/src/context.rs` (`flush_last_commit`) | `libsekka/src/dictionary/user_dict.rs` (`record_selection`) return value | `let _ = dict.record_selection(...)` | ⚠️ NOTED (unchanged) | Result still intentionally discarded (D-35). This remains why WR-01's false-negative `Err` had zero observable production effect even before the fix — it does not change the acceptance of the fix, only its severity context. |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| record_selection CAS atomicity + WR-01 fix (data-loss invariant + 8×100 lost-update regression) | `cargo test --lib record_selection` (libsekka) | 7/7 passed, run live this session | ✓ PASS |
| C++ save contract | `ctest -R SekkaSaveTest` (fcitx5-sekka/build) | 5/5 passed, run live this session | ✓ PASS |
| Full C++ suite (regression check for the fix's blast radius) | `ctest` (fcitx5-sekka/build) | 26/26 passed, run live this session | ✓ PASS |
| SC2 file-content + SC3 graceful-restart E2E | `pytest -k "SIGTERM再起動後も保持される or fcitx5_rによる置き換え後も保持される or 学習した頻度がユーザー辞書ファイルの中身として残る"` (e2e) | 3 passed, 86 deselected, run live this session | ✓ PASS |
| Full e2e suite (regression check + pre-existing xfail must stay xfailed) | `pytest -q` (e2e) | 88 passed, 1 xfailed, run live this session — the 1 xfailed is `test_脱落_Henkaでは変換が上位5件に含まれる` (pre-existing Phase 03.1 `xfail(strict=True)`), confirmed still `XFAIL` not `XPASS` | ✓ PASS |
| Debt-marker scan on all phase-touched files | `grep -nE "TBD\|FIXME\|XXX\|TODO\|HACK\|PLACEHOLDER"` across `git diff --name-only 66376b4..HEAD -- libsekka fcitx5-sekka e2e` | no matches, run live this session | ✓ PASS |
| REQUIREMENTS.md two-phase-requirement guard | `sha256sum .planning/REQUIREMENTS.md` | `d50743dc...` — unchanged from pre-phase value, run live this session; FR-012/FR-013 checkbox lines still unchecked, Status cells still `Pending` | ✓ PASS (no premature write-back) |

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|--------------|--------|----------|
| FR-012 | 04-02, 04-05 | ユーザーの候補選択をユーザー辞書に記録し、選択頻度の高い候補を優先提示する | ✓ SATISFIED | Recording + CAS-atomic increment + ordering all re-verified live this session. `.planning/REQUIREMENTS.md` correctly left `Pending` — process-correctness confirmed, not a functional gap (D-42). |
| FR-013 | 04-01, 04-02, 04-03, 04-04, 04-05 | ユーザー辞書はファイルに永続化し、fcitx5再起動後も学習データを保持する | ✓ SATISFIED | File-level (SC2) and order-level (SC3) persistence both re-verified live this session. |

No orphaned requirements: REQUIREMENTS.md's traceability table maps only FR-012/FR-013 to Phase 4, and both are declared across the five plans' frontmatter.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| `libsekka/bin/sekka-dict-tool.rs` | 72-88 (`dump`) | Fixed lock-contention hint text regardless of actual `DictError` cause (04-REVIEW.md IN-01/IN-02) | ℹ️ Info | Unchanged, pre-existing, deliberately not fixed — Info severity per the phase's own review, diagnostic-tool-only, not on the input path. Not phase-blocking. |
| `libsekka/src/capi.rs` (`sekka_user_dict_new`) | — (04-REVIEW.md IN-01) | User-dict open failures collapse to bare NULL without distinguishing error code | ℹ️ Info | Unchanged, pre-existing asymmetry, informational only per the phase's own review. Not phase-blocking. |

No `TBD`/`FIXME`/`XXX`/`TODO`/`HACK`/`PLACEHOLDER` markers found in any file touched by this phase (verified live this session). IN-01 and IN-02 remain open by design — Info-severity message-quality items, correctly not claimed as fixed anywhere in the phase's documentation.

### Human Verification Required

None. The real-Wayland visual UAT for SC1/SC3 was already performed by the human (`pass`, no bugs), independently corroborated by an orchestrator-captured isolated-HOME dictionary dump — not re-requested per instruction. SC4's WR-01 closure is a code-correctness judgment resolvable by direct control-flow reading (see "WR-01 Closure Assessment" above) and does not require human observation.

### Gaps Summary

No gaps remain. The prior run's sole gap (SC4, blocked on `04-REVIEW.md` WR-01) is closed: the one-line structural fix (`serialize_error = None;` as the first statement in the `fetch_and_update` closure) is present in the current code, is provably correct by control-flow analysis of `fetch_and_update`'s return-on-success loop (no race reproduction needed to establish this particular guarantee), leaves the original data-loss invariant unchanged, and is confirmed by two pre-existing deterministic regression tests re-run live and passing. SC1-SC3 were independently re-verified live in this session (not merely carried forward from the prior report) and remain unaffected by the fix. `04-REVIEW.md`, `04-02-SUMMARY.md`, and `.planning/STATE.md` consistently and honestly record the fix and its limitations (no fabricated race test). IN-01/IN-02 remain open by design (Info severity) and are correctly not claimed as fixed anywhere. REQUIREMENTS.md's two-phase-requirement guard held (checksum unchanged, FR-012/FR-013 still `Pending`).

---

_Verified: 2026-09-26T01:02:59Z_
_Verifier: Claude (gsd-verifier)_
