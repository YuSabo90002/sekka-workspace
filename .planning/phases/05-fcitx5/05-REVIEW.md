---
phase: 05-fcitx5
reviewed: 2026-09-26T00:00:00Z
depth: standard
files_reviewed: 4
files_reviewed_list:
  - e2e/test_dict_error_notification.py
  - fcitx5-sekka/src/sekka.cpp
  - fcitx5-sekka/src/sekka.h
  - specs/001-fcitx5-sekka-impl/contracts/libsekka-capi.md
findings:
  critical: 1
  warning: 2
  info: 1
  total: 4
status: issues_found
---

# Phase 05: Code Review Report (incremental re-review)

**Reviewed:** 2026-09-26T00:00:00Z
**Depth:** standard
**Files Reviewed:** 4
**Status:** issues_found

## Summary

This is an incremental re-review scoped to the four files changed since commit `d65a4c6`
(diff base), which is exactly the fix commit set for the previous review's three WARNING
findings (WR-01/WR-02/WR-03). Two of the three fixes are correct and complete:

- **WR-03** (`fcitx5-sekka/src/sekka.cpp`, `reloadDictionaries()` null-check guards) is a clean,
  correct fix. Both `icManager.foreach` lambdas now guard `propertyFor(&factory_)` with
  `if (state)`, matching every other call site in the file. Behavior when `state` is non-null is
  byte-for-byte unchanged; behavior when `state` is null (previously a guaranteed crash) is now a
  safe no-op for that input context. No new issue introduced.

- **WR-01** (`specs/001-fcitx5-sekka-impl/contracts/libsekka-capi.md`) correctly removes the
  stale claim that `sekka_context_process_key_event` hardcodes Ctrl-J, and correctly
  cross-references the "設定" section for `sekka_context_trigger()`'s state-dependent semantics.
  However, the untouched "選び直し中（Selecting状態）" table two sections later still lists
  literal `Ctrl-J` as one of the "次の候補" keys without any note that this is actually the
  *trigger key's effective behavior* (routed via the separate `sekka_context_trigger()` entry
  point, and conditional on the user not having reconfigured `triggerKey` away from its Ctrl-J
  default) rather than something `sekka_context_process_key_event` itself does. This is a
  genuine (if narrower) instance of the same under-specification WR-01 was meant to close — see
  WR-01 below (renumbered in this report; the original WR-01 is fixed).

- **WR-02** (`fcitx5-sekka/src/sekka.cpp` + `sekka.h`, dedup-clear-on-success) fixes the reported
  scenario (same dict, fail → fix → re-fail must re-notify) but does so by clearing a **single
  shared** `lastNotifiedDictError_` field from *either* the master-dict success branch *or* the
  user-dict success branch. Because these are two independent failure domains, a success in one
  now silently wipes out the dedup state protecting a *persisting* failure in the other. In the
  realistic default configuration (fresh/empty `$HOME`, default user-dict path — which is exactly
  what every e2e fixture in this repo sets up, including the new regression test's own fixture),
  the user dictionary succeeds on essentially every `openDictionaries()` call. That means a
  persistently broken master dictionary path will now re-send the identical notification on
  *every* subsequent `reloadConfig()` (i.e. every `Controller1.SetConfig` / config-tool "Apply",
  even for settings unrelated to the dictionary path), because the master failure's dedup key gets
  cleared by the user dict's unconditional success a few lines later inside the same
  `openDictionaries()` call. This directly reintroduces the "must not spam" requirement violation
  the dedup mechanism exists to prevent — see CR-01 below.

## Critical Issues

### CR-01: Shared dedup key lets one dictionary's success erase the other's failure dedup, reintroducing notification spam

**File:** `fcitx5-sekka/src/sekka.cpp:463-468`, `fcitx5-sekka/src/sekka.cpp:497-504`, `fcitx5-sekka/src/sekka.cpp:377-392`; declaration at `fcitx5-sekka/src/sekka.h:204-208`

**Issue:**

`openDictionaries()` has two independent failure/success domains (master dict, user dict), but
`notifyDictionaryError()`'s dedup state is a single field, `lastNotifiedDictError_`, shared across
both. The WR-02 fix added an unconditional clear on *each* domain's own success branch:

```cpp
// master dict success (sekka.cpp:463-468)
} else {
    // 05-REVIEW WR-02: ロード成功時に重複抑制状態をクリアする。
    lastNotifiedDictError_.clear();
}
...
// user dict success (sekka.cpp:497-504)
} else {
    userDictPath_ = userDictPath;
    // 05-REVIEW WR-02: ロード成功時に重複抑制状態をクリアする（マスター辞書側と同じ理由）。
    lastNotifiedDictError_.clear();
}
```

Trace a realistic sequence with a persistently broken master dict path and the default (always
succeeds in a fresh `$HOME`) user dict path:

1. `openDictionaries()` call N: master dict block runs first — fails, calls
   `notifyDictionaryError(masterPath, masterBody)`, which sends the notification and sets
   `lastNotifiedDictError_ = "masterPath\nmasterBody"`.
2. In the *same* call, the user dict block runs next — succeeds (default path, fresh dir, sled
   create-if-missing) — and unconditionally executes `lastNotifiedDictError_.clear()`, wiping out
   the key that was just set one code path earlier.
3. `openDictionaries()` call N+1 (triggered by *any* subsequent `reloadConfig()` — e.g. any
   `Controller1.SetConfig` call, even one that only changes an unrelated setting, or a config-tool
   "Apply" click): master dict fails again with the *identical* `(path, body)`. The comparison in
   `notifyDictionaryError()` is `key == lastNotifiedDictError_`, but `lastNotifiedDictError_` is
   now `""` (cleared in step 2), so the identical failure is **not deduped** — the notification
   fires again.

This repeats on every subsequent reload for as long as the master dict remains broken and the
user dict keeps succeeding (the common case), which is exactly the "repeated failures of the SAME
path with the SAME body must not spam the user" behavior the dedup mechanism exists to guarantee
(explicitly the pre-existing contract restated in the very docstring this commit touched: "重複抑制は
「直前と同一の(パス, 本文)の組」に限る。reloadDictionaries()が同じ設定で何度も呼ばれても通知が積み
上がらないようにする"). The fix as written breaks that guarantee whenever the two dict domains'
success/failure status differ across a reload, which is the normal case, not an edge case.

The new regression test (`e2e/test_dict_error_notification.py::test_修正を挟んだ後の同一失敗の再発が通知される`)
does not catch this because its own fixture setup has the user dict succeed on every single
`openDictionaries()` call in the sequence (steps 1/3/4), so the test would pass identically even
if the master-dict branch's own `lastNotifiedDictError_.clear()` were deleted entirely — the
user-dict branch's clear alone is sufficient to make the test's assertions pass. The test cannot
distinguish "correctly fixed" from "shared key that also breaks cross-domain dedup," which is
exactly the current state of the code.

**Fix:** Track dedup state per dictionary domain instead of one shared field, e.g.:

```cpp
// sekka.h
std::string lastNotifiedMasterDictError_;
std::string lastNotifiedUserDictError_;
```

```cpp
// sekka.cpp — pass which domain each call belongs to (or just inline two
// small dedup checks instead of routing both domains through one shared
// notifyDictionaryError()/lastNotifiedDictError_ pair).
void SekkaEngine::notifyDictionaryError(std::string &dedupSlot,
                                         const std::string &path,
                                         const std::string &body) {
    auto key = path + "\n" + body;
    if (key == dedupSlot) {
        return;
    }
    auto *n = notifications();
    if (!n) {
        return;
    }
    n->call<fcitx::INotifications::sendNotification>(...);
    dedupSlot = key;
}
```

with each call site passing `lastNotifiedMasterDictError_` or `lastNotifiedUserDictError_`
respectively, and each success branch clearing only its own domain's slot. This preserves the
WR-02 goal (recurrence after an intervening fix of *that same* dict is re-notified) without
letting the other dict's unrelated success suppress or resurrect the wrong domain's dedup state.

## Warnings

### WR-01: Selecting-state table still attributes trigger-routed Ctrl-J behavior to the section it was just carved out of

**File:** `specs/001-fcitx5-sekka-impl/contracts/libsekka-capi.md:85-98`

**Issue:** The rewritten paragraph immediately above (lines 72) now correctly states that
`sekka_context_process_key_event` hardcodes no keysym as a trigger, and that all of the trigger's
state-dependent meanings — including "選び直し中なら次候補へ進む" — are `sekka_context_trigger()`'s
contract. A few lines later, under the same "状態別のキー解釈" heading, the 選び直し中 table's "次の候補"
row still lists `Ctrl-J` alongside `Ctrl-N` / `Space` with no annotation:

```
| 次の候補 | Ctrl-J / Ctrl-N / Space |
```

As written this is ambiguous/misleading on two counts: (1) it doesn't indicate that — under the
default trigger config — a literal Ctrl-J keypress in Selecting state never reaches
`sekka_context_process_key_event` at all (it's intercepted by the C++-side `checkKeyList` and
routed to `sekka_context_trigger()` per the `sekka.cpp:95-107` logic, unconditionally, regardless
of libsekka's internal state); (2) it doesn't state that this row's inclusion of Ctrl-J is
conditional on the user's `triggerKey` config still containing Ctrl-J — if a user reassigns
`triggerKey` away from Ctrl-J, whether literal Ctrl-J still does anything in Selecting state (and
if so, via which entry point) is left unspecified by this document.

**Fix:** Add a footnote/parenthetical to the Selecting-state table's "次の候補" row analogous to the
one added to the Input-state table's "それ以外の非文字キー" row, e.g.: "Ctrl-J は既定の`triggerKey`で
あり、一致する限り`sekka_context_trigger()`経由で本動作になる（`sekka_context_process_key_event`は
関与しない）。`triggerKey`を変更した場合の非トリガー時Ctrl-Jの扱いは本表の他の非文字キー行に従う。"

### WR-02: New regression test cannot distinguish a correct fix from the shared-dedup-key regression (CR-01)

**File:** `e2e/test_dict_error_notification.py:374-418`

**Issue:** `test_修正を挟んだ後の同一失敗の再発が通知される` asserts that a second `Notify` arrives after
fixing then re-breaking the master dict path, which is the one thing it's named for. But because
its fixture's user dictionary succeeds on every `openDictionaries()` call in the sequence
(isolated fresh `$HOME`, default user-dict path, per `e2e/conftest.py:663`), the test would also
pass with an implementation where only the *user*-dict-success branch clears
`lastNotifiedDictError_` and the master-dict-success branch's clear were removed entirely — i.e.
it is not actually exercising "recovery of the master dict specifically" as an isolated variable.
It therefore provides false confidence and does not catch CR-01.

**Fix:** Add an assertion (or a second test) that holds the master dict broken across two
`SetConfig` calls that only touch an unrelated setting (not `DictionaryPath`) and asserts exactly
one `Notify` — i.e., prove the *unchanged* master failure does not re-fire merely because the user
dict succeeded again in between. That test will fail against the current code and should pass
once CR-01 is fixed with per-domain dedup keys.

## Info

### IN-01: Click-select regression tests never exercise a callback that destroys/replaces the candidate list (carried forward, still open)

**File:** `fcitx5-sekka/test/candidate_list_test.cpp:67-97`

**Issue:** Carried forward unresolved from the previous (25-file) review; out of scope for the
WR-01/WR-02/WR-03 fix commits, so it remains open. Re-confirmed against the current file: this
finding is still accurate. `SekkaCandidateList::selectAt()` (`fcitx5-sekka/src/sekkacandidatelist.cpp:92-110`)
carries an explicit safety comment establishing that its `onSelect_` callback may replace the
candidate list itself (via `InputPanel::setCandidateList()`), and that the implementation is
deliberately written to not touch `this` after invoking the callback, specifically because it does
not want to rely on the `shared_ptr` keeping the object alive. That guarantee is currently verified
only by code reasoning/comments, not by a test: both click-select tests in this file
(`SelectCommitsTheClickedCandidateNotTheFirst` and `SelectWithoutCallbackDoesNotCrash`,
lines 67-97) use callbacks that either just increment a counter or do nothing — neither replaces
or frees the `SekkaCandidateList` instance from within the callback, so the actual hazard the
comment is defending against is never exercised by CI.

**Fix:** Add a test whose `onSelect` callback constructs a new `SekkaCandidateList` (or otherwise
drops the current one) on the same `ctx`, then asserts `selectAt()` returns without touching freed
memory (e.g. run under ASan/valgrind in CI, or at minimum assert no crash and that the new list's
state is what's expected afterward) — mirroring the production call site in
`fcitx5-sekka/src/sekka.cpp:179-185`, where `updatePreedit()`'s callback does exactly this
(`ic_.inputPanel().setCandidateList(std::make_unique<SekkaCandidateList>(...))`).

---

_Reviewed: 2026-09-26T00:00:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
