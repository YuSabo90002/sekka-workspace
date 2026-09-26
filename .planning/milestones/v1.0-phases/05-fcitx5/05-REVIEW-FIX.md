---
phase: 05-fcitx5
fixed_at: 2026-09-26T07:16:18Z
review_path: .planning/phases/05-fcitx5/05-REVIEW.md
iteration: 2
findings_in_scope: 3
fixed: 3
skipped: 0
status: all_fixed
---

# Phase 05: Code Review Fix Report

**Fixed at:** 2026-09-26T07:16:18Z
**Source review:** .planning/phases/05-fcitx5/05-REVIEW.md
**Iteration:** 2

**Summary:**
- Findings in scope (`critical_warning`): 3 (CR-01, WR-01, WR-02)
- Fixed: 3
- Skipped: 0
- Out of scope (untouched, left open): IN-01

This is a fix-of-a-fix. Iteration 1 (commit `82eaa55`) fixed the original WR-02 finding
("dedup key never cleared on successful reload") by clearing a single shared
`lastNotifiedDictError_` field on both dictionary-load success paths. The re-review found this
introduced CR-01: since `openDictionaries()` has two independent failure domains (master dict,
user dict), a success in one domain silently erased the dedup protecting a still-failing other
domain. This iteration fixes the structural defect (per-domain dedup state) rather than moving
the single clear around, and strengthens the regression test so it actually catches the class of
bug iteration 1 introduced.

## Fixed Issues

### CR-01: Shared dedup key lets one dictionary's success erase the other's failure dedup, reintroducing notification spam

**Files modified:** `fcitx5-sekka/src/sekka.h`, `fcitx5-sekka/src/sekka.cpp`
**Commit:** `6dd1c77`
**Applied fix:** Replaced the single shared `lastNotifiedDictError_` field with two independent
fields, `lastNotifiedMasterDictError_` and `lastNotifiedUserDictError_`. `notifyDictionaryError()`
now takes a `std::string &dedupSlot` parameter instead of touching a member field directly; each
of the master-dict and user-dict call sites in `openDictionaries()` passes its own domain's slot,
and each domain's success branch clears only its own slot. This preserves both required
properties: repeated identical failures of the *same* dictionary still dedup against each other,
and a failure recurring after an intervening success of that *same* dictionary is re-notified
(the original WR-02 goal) — without a success in one domain being able to suppress or resurrect
the dedup state of the other, unrelated domain. Doc comments in `sekka.h` (member declarations)
and `sekka.cpp` (`notifyDictionaryError()`'s header comment) were rewritten to describe the
per-domain state accurately; no comment still describes a single shared key.

Verified: full addon rebuild via cargo build + cargo cinstall + cmake build/install, then
`ctest --test-dir fcitx5-sekka/build` — 31/31 passed (baseline maintained).

### WR-01: Selecting-state table still attributes trigger-routed Ctrl-J behavior to the section it was just carved out of

**File modified:** `specs/001-fcitx5-sekka-impl/contracts/libsekka-capi.md`
**Commit:** `b1b71b9`
**Applied fix:** Annotated the 選び直し中（Selecting状態）table's "次の候補" row so the literal
`Ctrl-J` entry notes it is the default `triggerKey`, routed via `sekka_context_trigger()` (not
`sekka_context_process_key_event`), and that changing `triggerKey` moves non-trigger Ctrl-J to the
Input-state table's other-non-character-key row — matching the wording already used in the
corrected prose above and in the 設定 section. Doc-only change; no build/test impact (markdown has
no syntax checker available in this repo — Tier 1 re-read confirmed the table row renders as a
well-formed single-cell entry with no broken pipe/row structure).

### WR-02: New regression test cannot distinguish a correct fix from the shared-dedup-key regression (CR-01)

**File modified:** `e2e/test_dict_error_notification.py`
**Commit:** `8b301b5`
**Applied fix:** Added
`test_無関係な設定変更を挟んでも同一失敗は再通知されない`. Unlike the iteration-1 test (whose
fixture's user dict succeeds on every call, so it can't isolate the master-dict-recovery signal
from a shared-key implementation), this test holds the master dict broken with the *same* path and
*same* failure body across two `SetConfig` calls that only change `TriggerKey` (never
`DictionaryPath`), then asserts exactly one `Notify` total. Because `SekkaEngine::setConfig()`
unconditionally routes through `reloadConfig()` -> `reloadDictionaries()` -> `openDictionaries()`
regardless of which field changed, this exercises exactly the CR-01 scenario: an unrelated config
change re-runs both dictionary domains, the user dict succeeds every time (default path, fresh
`$HOME`), and the master dict fails identically every time.

**Coverage claim actually verified, not assumed:** per the task's build/test instructions, I
stashed the CR-01 production fix (swapped `sekka.cpp`/`sekka.h` back to the iteration-1 shared-key
content via `git show f38d2bf:...`), rebuilt and reinstalled the addon, and ran the new test alone:

```
FAILED test_dict_error_notification.py::test_無関係な設定変更を挟んでも同一失敗は再通知されない
AssertionError: ...（実測: 3件）
assert 3 == 1
```

It failed as expected (3 notifications instead of 1) against the iteration-1 shared-key code. I
then restored the CR-01-fixed `sekka.cpp`/`sekka.h` (verified byte-identical to the committed fix
via `git diff`), rebuilt/reinstalled again, and re-ran the full suite — the new test passes and no
other test regressed.

Full verification after restoring the fix:
- `cargo test` (libsekka): 319 passed + 19 passed (baseline maintained)
- `ctest --test-dir fcitx5-sekka/build`: 31/31 passed (baseline maintained)
- `pytest` (e2e): 116 passed + 1 xfailed (baseline 115 passed + 1 xfailed, +1 is exactly the new
  regression test; the deliberate strict xfail `test_脱落_Henkaでは変換が上位5件に含まれる`
  remained xfailed, neither passing nor failing)

## Out of Scope

### IN-01: Click-select regression tests never exercise a callback that destroys/replaces the candidate list

**File:** `fcitx5-sekka/test/candidate_list_test.cpp:67-97`
**Status:** Left untouched — Info severity, out of `critical_warning` fix scope per this run's
configuration. Remains an open finding for a future review/fix pass.

---

_Fixed: 2026-09-26T07:16:18Z_
_Fixer: Claude (gsd-code-fixer)_
_Iteration: 2_
