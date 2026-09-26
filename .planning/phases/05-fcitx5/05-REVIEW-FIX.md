---
phase: 05-fcitx5
fixed_at: 2026-09-26T06:59:55Z
review_path: .planning/phases/05-fcitx5/05-REVIEW.md
iteration: 1
findings_in_scope: 3
fixed: 3
skipped: 0
status: all_fixed
---

# Phase 5: Code Review Fix Report

**Fixed at:** 2026-09-26T06:59:55Z
**Source review:** .planning/phases/05-fcitx5/05-REVIEW.md
**Iteration:** 1

**Summary:**
- Findings in scope: 3 (WR-01, WR-02, WR-03; scope = `critical_warning`)
- Fixed: 3
- Skipped: 0
- Out of scope (not attempted): IN-01 (Info tier, excluded by `fix_scope`)

**Verification environment:** sequential mode, no worktree isolation — all edits, builds,
and test runs happened directly in the main checkout at
`/home/yuta/Documents/sekka-fcitx5` on branch `gsd/phase-05-fcitx5`. Numbers below are
reproducible from that same tree at the commits listed.

**Full-suite verification (after all three fixes applied):**
- `cargo test` (libsekka): 319 passed + 19 passed (sekka-dict-tool), 0 failed — matches baseline
- `ctest` (fcitx5-sekka): 31/31 passed — matches baseline
- `pytest` (e2e): 115 passed, 1 xfailed — baseline was 114 passed + 1 xfailed; the +1 is the
  new WR-02 regression test added below. The one pre-existing strict xfail
  (`test_脱落_Henkaでは変換が上位5件に含まれる`) remained xfailed, not pass/fail, as required.

## Fixed Issues

### WR-01: `libsekka-capi.md`'s key-event contract section is stale after D-108/D-110

**Files modified:** `specs/001-fcitx5-sekka-impl/contracts/libsekka-capi.md`
**Commit:** `3ea2037`
**Applied fix:** Rewrote the "キーイベント処理" section's Ctrl-J prose block
(previously lines 72-77) and the two now-stale Ctrl-J rows in the Input-state table
(previously lines 87-88). The new text states plainly that
`sekka_context_process_key_event` no longer special-cases any literal keysym for
triggering, that trigger-key matching now happens in C++ via `Key::checkKeyList`
against the user-configurable `SekkaConfig::triggerKey`, and that all three
state-dependent trigger behaviors live only in `sekka_context_trigger()` — with a
cross-reference to the existing "設定" section instead of re-describing its
semantics. Reused the exact phrasing already present in the "設定" section
(변환を開始し／選び直しを開始し／次候補へ進む) rather than inventing new wording,
per the task's guidance. Left the Selecting-state table (lines 92-105, outside the
reviewer's cited 72-90 range) untouched since it was not the subject of the finding
and does not contradict the new text. This is documentation-only; no build/test
impact, verified by re-reading the file and checking code-fence balance (14, even).

### WR-02: Dictionary-error notification dedup can silently suppress a genuinely new occurrence of an identical failure

**Files modified:** `fcitx5-sekka/src/sekka.cpp`, `fcitx5-sekka/src/sekka.h`,
`e2e/test_dict_error_notification.py`
**Commit:** `82eaa55`
**Applied fix:** Added `lastNotifiedDictError_.clear();` on both success paths in
`openDictionaries()` — the `masterDict_` success branch (the `else` of
`if (!masterDict_)`) and the `userDict_` success branch (the existing `else` that
sets `userDictPath_`). Updated the doc comments on `notifyDictionaryError()` and the
`lastNotifiedDictError_` field declaration in `sekka.h` to describe the new
clear-on-success behavior, so future readers don't reintroduce the same gap.
Dedup for repeated failures of the *same* unfixed config is preserved — only a
successful load resets the key.

Added a new E2E regression test,
`test_修正を挟んだ後の同一失敗の再発が通知される` in
`e2e/test_dict_error_notification.py`: it drives `Controller1.SetConfig` to set a
missing `DictionaryPath` (first failure/notify), then a valid path (success), then
the same missing path again (recurrence), and asserts a *second* `Notify` arrives.
Extended `FakeNotificationDaemon` with a `threading.Condition`-based
`wait_for_notify_count()` (no fixed-sleep polling, consistent with the file's
existing style) to support waiting for a specific notification count.

**Verified the test actually catches the bug** (not a false positive): temporarily
reverted the WR-02/WR-03 source changes via `git stash`, rebuilt/reinstalled the
addon, and ran only the new test — it failed with
`TimeoutError: 10秒以内にNotifyが2件届かなかった（実測: 1件）`, exactly reproducing
the finding. Restored the fix (`git stash pop`), rebuilt/reinstalled, and reran —
the full suite (cargo/ctest/pytest) passed at the baseline + 1 new test.

### WR-03: `reloadDictionaries()` skips the null-check pattern used everywhere else `propertyFor` is dereferenced

**Files modified:** `fcitx5-sekka/src/sekka.cpp`
**Commit:** `14392f3`
**Applied fix:** Added `if (state) { ... }` guards around both `icManager.foreach`
lambda bodies in `reloadDictionaries()`, matching the exact style already used by
`activate`, `deactivate`, `keyEvent`, and `reset` in the same file (positive
`if (state) { ... }` wrapping the body, not an early-return `if (!state) return;`
as the review's illustrative snippet showed — chose the file's actual established
convention over the review's snippet per the task instructions). The second lambda
now also captures `state` into a local before calling `applyDictionaries`, since the
prior code called `propertyFor` and dereferenced its result in the same expression.
Behavior when `state` is non-null is unchanged. Verified via `ctest` (31/31 passed
both in this intermediate commit state and in the final combined state).

## Out of Scope

### IN-01: The click-select reentrancy safety net is documented but not exercised by any test

Not attempted — `IN-01` is an Info-tier finding and `fix_scope` for this run was
`critical_warning` (CR-*/BL-*/WR-* only). Left untouched per the task's explicit
instruction. See `05-REVIEW.md` for the finding detail if a future `fix_scope: all`
run should pick it up.

---

_Fixed: 2026-09-26T06:59:55Z_
_Fixer: Claude (gsd-code-fixer)_
_Iteration: 1_
