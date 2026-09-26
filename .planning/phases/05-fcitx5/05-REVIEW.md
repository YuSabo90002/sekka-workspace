---
phase: 05-fcitx5
reviewed: 2026-09-26T07:20:22Z
depth: standard
files_reviewed: 4
files_reviewed_list:
  - e2e/test_dict_error_notification.py
  - fcitx5-sekka/src/sekka.cpp
  - fcitx5-sekka/src/sekka.h
  - specs/001-fcitx5-sekka-impl/contracts/libsekka-capi.md
findings:
  critical: 0
  warning: 0
  info: 1
  total: 1
status: issues_found
---

# Phase 5: Code Review Report (iteration 3 — verifying iteration-2 fixes)

**Reviewed:** 2026-09-26T07:20:22Z
**Depth:** standard
**Files Reviewed:** 4
**Status:** issues_found (one carried-forward Info item; no new defects)

## Summary

This is the third review pass on Phase 5, judging the three iteration-2 fixes (commits
`6dd1c77`, `b1b71b9`, `8b301b5`) against `f38d2bf` (the prior re-review). All three fixes were
traced against the actual control flow rather than accepted at face value, given that iteration
1's fix for the same WR-02 finding had introduced a BLOCKER (CR-01).

**CR-01 (dedup-state split) — verified correct and complete.** Every one of the 6
`notifyDictionaryError()` call sites in `openDictionaries()` was checked individually:
- 5 master-dict call sites (writable-path refusal + the 4 `SekkaDictError` switch arms) all pass
  `lastNotifiedMasterDictError_`.
- The 1 user-dict failure call site passes `lastNotifiedUserDictError_`.
- The master-dict success branch clears only `lastNotifiedMasterDictError_` (`sekka.cpp:476`); the
  user-dict success branch clears only `lastNotifiedUserDictError_` (`sekka.cpp:516`). Neither
  branch touches the other domain's slot.
- `dedupSlot` is a `std::string &` bound to a class member with the same lifetime as the
  `SekkaEngine` object it's called on; no dangling or aliasing is possible since the two members
  are distinct storage.
- Both required properties hold: a same-dictionary failure recurring after that same dictionary's
  success re-notifies (original WR-02 property, still exercised unmodified by
  `test_修正を挟んだ後の同一失敗の再発が通知される`), and an unrelated domain's success no longer
  erases a persisting failure's dedup state (new CR-01 property).
- Doc comments in both `sekka.h` (member declarations) and `sekka.cpp` (`notifyDictionaryError()`
  header comment, `openDictionaries()` success-branch comments) were rewritten consistently; no
  remaining comment describes a single shared key. `grep` confirms zero remaining references to
  the old `lastNotifiedDictError_` field name in source (only in two historical/explanatory
  docstring mentions in the new e2e test, which correctly refer to it as the *prior* iteration's
  field name for context, not as current code).

**WR-01 (contract doc annotation) — verified consistent.** The Selecting-state table's `Ctrl-J`
row now correctly attributes the behavior to `sekka_context_trigger()` and cross-references the
prose section (`libsekka-capi.md:72`) and the `設定` section's `sekka_context_trigger`
documentation (`:274-292`). A full-document grep for `Ctrl-J`/`Ctrl+J` turns up no other row or
section that still attributes trigger behavior to `sekka_context_process_key_event`. Markdown
table structure verified intact (row splits into the same field count as the header row).

**WR-02 (regression test) — verified sound.** The new
`test_無関係な設定変更を挟んでも同一失敗は再通知されない`:
- Actually exercises the CR-01 scenario: `dict_path` is a nonexistent path (persisting master-dict
  failure), the user dict is left at its default path under a fresh per-test `$HOME`
  (`isolated_home`, `sekka_session_factory`'s `user_dict_path=None` default), which succeeds on
  every `openDictionaries()` call, and only `TriggerKey` (never `DictionaryPath`) is changed across
  two `SetConfig` calls — a domain-crossing scenario the iteration-1 test structurally cannot
  reach (confirmed: the iteration-1 test's body is byte-identical in the diff; it was not
  weakened).
- Synchronization is sound: `SetConfig`'s D-Bus reply (via `send_and_get_reply`) only arrives after
  `SekkaEngine::setConfig()` — including the synchronous `reloadConfig() -> reloadDictionaries() ->
  openDictionaries()` chain and any `notifyDictionaryError()` call — has completed, so by the time
  the trailing `get_config()` round-trip returns, any `Notify` call an incorrect implementation
  would have made is already on the wire. The subsequent `time.sleep(0.3)` is a settle delay for
  the fake daemon's polling thread to drain its socket, matching the same-style settle sleeps used
  elsewhere in this test file and its siblings (e.g. `drain_all(..., settle=0.1)`), not a
  correctness-load-bearing race.
- The assertion (`len(notifications) == 1`) is exactly as strong as the test name and docstring
  claim, not weaker.
- The 05-REVIEW-FIX.md record documents an actual before/after empirical check (stashed the CR-01
  fix, rebuilt, observed 3 notifications; restored the fix, rebuilt, observed 1), and the reported
  numbers are internally consistent with what the test's assertions would produce in each case.

No new defects were introduced by any of the three fixes, and no previously-fixed property was
regressed. The one item below is carried forward unchanged from the prior review — it was never
in this iteration's fix scope, and re-confirmation against the current file shows it is still
true.

## Info

### IN-01: Click-select regression tests never exercise a callback that destroys/replaces the candidate list

**File:** `fcitx5-sekka/test/candidate_list_test.cpp:67-97`
**Issue:** `SekkaCandidateList::selectAt()` (`fcitx5-sekka/src/sekkacandidatelist.cpp:92-108`) is
explicitly written to be safe even if `onSelect_()` replaces or destroys the current candidate
list object — the comment at `sekkacandidatelist.cpp:99-106` states the callback "must be called
last, exactly once, and the method must not touch its own members after it returns," specifically
because the callback can reach `InputPanel::setCandidateList()` and swap out the list. The only
tests that pass a real callback (`SelectCommitsTheClickedCandidateNotTheFirst`,
`SelectWithoutCallbackDoesNotCrash`) use a lambda that only increments a counter or is `nullptr`;
none replace/destroy the list from within the callback. The safety property this code is
deliberately designed around is therefore verified only by code reasoning and manual comment
review, not by a regression test — a future refactor of `selectAt()` that touches `this` after
calling `onSelect_()` (e.g. moving the `sekka_context_confirm_candidate` call below it, or adding
a trailing log statement referencing a member) would compile, pass every current test, and still
be a use-after-free once `onSelect_` actually swaps the list out from under it.
**Fix:** Add a test where the callback itself calls `list.candidate(other_index).select(nullptr)`
or otherwise causes `SekkaCandidateList` to be destroyed/replaced from inside the callback (e.g.
have the callback `reset()` a `std::unique_ptr<SekkaCandidateList>` that owns `list`), then confirm
the outer `selectAt()` frame does not crash or reference freed memory after the callback returns
(run under ASan/UBSan in CI if not already).

---

_Reviewed: 2026-09-26T07:20:22Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
