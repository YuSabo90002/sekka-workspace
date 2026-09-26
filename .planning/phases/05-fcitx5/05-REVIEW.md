---
phase: 05-fcitx5
reviewed: 2026-09-26T00:00:00Z
depth: standard
files_reviewed: 24
files_reviewed_list:
  - e2e/conftest.py
  - e2e/dbus_helpers.py
  - e2e/test_addon_registration.py
  - e2e/test_candidate_ui.py
  - e2e/test_config_dictionary_path.py
  - e2e/test_config_trigger_key.py
  - e2e/test_dict_error_notification.py
  - e2e/test_startup_timing.py
  - fcitx5-sekka/CMakeLists.txt
  - fcitx5-sekka/src/CMakeLists.txt
  - fcitx5-sekka/src/sekka-addon.conf.in.in
  - fcitx5-sekka/src/sekka.conf.in
  - fcitx5-sekka/src/sekka.cpp
  - fcitx5-sekka/src/sekka.h
  - fcitx5-sekka/src/sekkacandidatelist.cpp
  - fcitx5-sekka/src/sekkacandidatelist.h
  - fcitx5-sekka/src/sekkaconfig.h
  - fcitx5-sekka/test/CMakeLists.txt
  - fcitx5-sekka/test/basic_test.cpp
  - fcitx5-sekka/test/candidate_list_test.cpp
  - libsekka/src/capi.rs
  - libsekka/src/context.rs
  - specs/001-fcitx5-sekka-impl/contracts/libsekka-capi.md
  - specs/001-fcitx5-sekka-impl/data-model.md
  - specs/001-fcitx5-sekka-impl/spec.md
findings:
  critical: 0
  warning: 3
  info: 1
  total: 4
status: issues_found
---

# Phase 5: Code Review Report

**Reviewed:** 2026-09-26T00:00:00Z
**Depth:** standard
**Files Reviewed:** 24
**Status:** issues_found

## Summary

Reviewed the libsekka C ABI changes (`sekka_context_trigger`, removal of the literal
Ctrl-J special case from `dispatch_input`, config setter removal), the C++ side
(`SekkaEngine`/`SekkaState`/`SekkaCandidateList`, `getConfig`/`setConfig`,
`notifyDictionaryError`, the writable-master-dictionary refusal), and the Phase 5 E2E
suite, plus the C ABI contract/spec docs, at standard depth.

The core mechanisms called out for special scrutiny hold up well:

- `SekkaCandidateWord::select()` → `SekkaCandidateList::selectAt()` correctly follows
  a "delete-this"-style discipline: `onSelect_()` is invoked last, and no code after
  it touches `this`/`owner_`/any member, so the click-confirm callback replacing the
  candidate list mid-call (via `InputPanel::setCandidateList()`) is safe even without
  relying on the `shared_ptr`-keeps-it-alive assumption the comments call out.
- `notifyDictionaryError()` is null-safe (`notifications()` can return `nullptr` and
  is checked), never puts reading/word/candidate text in the notification body (only
  path + failure-kind strings), and is reachable from all three `DictError` kinds
  plus the writable-path refusal and the user-dictionary-load-failure path.
- The writable-master-dictionary refusal (`::access(dictPath.c_str(), W_OK) == 0`)
  is unchanged and still runs before `sekka_file_dict_new_with_error`, so a
  user-writable configured path is still rejected even though the path is now
  attacker/user-configurable via `Controller1.SetConfig`.
- `capi.rs`/`context.rs` FFI null-handling, `catch_unwind` coverage, and the
  Selecting/Input state machine (including the new `sekka_context_trigger()` split)
  are consistent with their own doc comments and are covered by extensive unit
  tests exercising both the Rust and C ABI layers.

Four smaller issues were found: one stale piece of contract documentation, one real
notification-dedup gap that can suppress a legitimately new failure notification, one
defensive-coding inconsistency in `reloadDictionaries()`, and one test-coverage gap
around the click-select reentrancy scenario the code comments explicitly design for.

## Warnings

### WR-01: `libsekka-capi.md`'s key-event contract section is stale after D-108/D-110

**File:** `specs/001-fcitx5-sekka-impl/contracts/libsekka-capi.md:72-90`
**Issue:** The "キーイベント処理" section documents Ctrl-J's three state-dependent
meanings (stage first candidate / enter reselect / next candidate) as if this is
still `sekka_context_process_key_event`'s own contract — i.e., as if calling it with
a literal Ctrl+j keysym+Ctrl-modifier still triggers conversion. That is no longer
true: per `capi.rs`'s own comment on `dispatch_input` ("かつてはCtrl-Jをここで
ハードコードして...委譲していたが...この関数に渡ってくる時点で、そのキーはトリガー
ではないと確定している"), the literal-Ctrl-J special case was *removed* from
`dispatch_input`. Calling `sekka_context_process_key_event` directly with Ctrl+j now
falls into the generic "else" branch (`commit_raw_romaji` + forward), not the
staging behavior described in the doc. The staging/reselect/next-candidate behavior
for the *default* trigger key is now reachable only via the separate
`sekka_context_trigger()` function (documented correctly, but separately, in the
"設定" section at line 298). A reader of the "キーイベント処理" section in isolation
(e.g., an integrator writing a new frontend against this ABI, not fcitx5-sekka)
would implement Ctrl-J handling incorrectly by calling
`sekka_context_process_key_event` alone and never invoking `sekka_context_trigger()`.
**Fix:** Rewrite lines 72-90 to state plainly that
`sekka_context_process_key_event` no longer special-cases any literal keysym for
triggering; that all three state-dependent behaviors currently attributed to
"Ctrl-J" only happen through `sekka_context_trigger()`, whose caller must itself
decide (via `Key::checkKeyList`) which physical key currently means "trigger"; and
cross-reference the "設定" section instead of duplicating (now-incorrect) semantics
here.

### WR-02: Dictionary-error notification dedup can silently suppress a genuinely new occurrence of an identical failure

**File:** `fcitx5-sekka/src/sekka.cpp:369-384`, `fcitx5-sekka/src/sekka.h:204-206`
**Issue:** `notifyDictionaryError()` dedups on `lastNotifiedDictError_ = path + "\n"
+ body`, and this field is only ever *written* when a notification is actually sent
— it is never cleared when `openDictionaries()` subsequently succeeds. Sequence that
reproduces the bug:
1. `DictionaryPath` is set to a bad path P → `openDictionaries()` fails →
   `notifyDictionaryError(P, body)` fires and sets `lastNotifiedDictError_ = "P\nbody"`.
2. User fixes `DictionaryPath` to a good path → `reloadDictionaries()` →
   `openDictionaries()` succeeds → no notification, and `lastNotifiedDictError_` is
   **not** reset.
3. User later sets `DictionaryPath` back to the same bad path P (e.g. reverting, or
   simply re-triggering the same misconfiguration) → `openDictionaries()` fails with
   the identical `(path, body)` pair → `notifyDictionaryError()` computes the same
   key, finds it equal to the stale `lastNotifiedDictError_` from step 1, and
   **silently swallows the notification** even though this is a fresh, independent
   failure the user needs to see.//
The doc comment's stated intent ("重複抑制は「直前と同一の(パス, 本文)の組」に限る
…reloadDictionaries()が同じ設定で何度も呼ばれても通知が積み上がらないようにする")
is about not re-notifying for *repeated calls with unchanged, still-broken config*
— it does not intend to suppress a failure that recurs after an intervening
successful reload. None of the three tests in `e2e/test_dict_error_notification.py`
cover this recur-after-fix scenario, so the gap is untested.
**Fix:** Clear `lastNotifiedDictError_` (e.g., `lastNotifiedDictError_.clear();`) on
every successful dictionary load path in `openDictionaries()` (both the masterDict_
success branch and the userDict_ success branch), so a subsequent identical failure
after an intervening success is treated as new.

### WR-03: `reloadDictionaries()` skips the null-check pattern used everywhere else `propertyFor` is dereferenced

**File:** `fcitx5-sekka/src/sekka.cpp:342-353`
**Issue:** Every other call site that obtains a `SekkaState*` via
`ic->propertyFor(&factory_)` in this file (`activate`, `deactivate`, `keyEvent`,
`reset`) defensively checks `if (state) { ... }` before dereferencing. In
`reloadDictionaries()`, the two `icManager.foreach(...)` lambdas call
`state->reset(true)` and `ic->propertyFor(&factory_)->context()` without any null
check:
```cpp
icManager.foreach([this](InputContext *ic) {
    auto *state = ic->propertyFor(&factory_);
    state->reset(true);                                   // no null check
    sekka_context_set_dictionaries(state->context(), nullptr, 0);
    return true;
});
...
icManager.foreach([this](InputContext *ic) {
    applyDictionaries(ic->propertyFor(&factory_)->context()); // no null check
    return true;
});
```
In the current design `factory_`'s callback always returns a valid pointer
(`new SekkaState(...)`, never `nullptr`), so this is unlikely to crash in practice.
But the inconsistency is a real robustness gap: if a future fcitx5 core version, or
an input context created through a path that bypasses the usual activation flow,
ever causes `propertyFor` to return `nullptr` here, this is the one call site that
will dereference it unconditionally and crash the whole fcitx5 process (this
function runs for *every* input context whenever dictionaries are reloaded, i.e.
on every settings save).
**Fix:** Match the defensive style used elsewhere:
```cpp
icManager.foreach([this](InputContext *ic) {
    auto *state = ic->propertyFor(&factory_);
    if (!state) {
        return true;
    }
    state->reset(true);
    sekka_context_set_dictionaries(state->context(), nullptr, 0);
    return true;
});
```
and similarly for the second `foreach`.

## Info

### IN-01: The click-select reentrancy safety net is documented but not exercised by any test

**File:** `fcitx5-sekka/test/candidate_list_test.cpp:67-85`, `fcitx5-sekka/src/sekkacandidatelist.cpp:92-113`
**Issue:** `SekkaCandidateList::selectAt()`'s comment explicitly documents that the
code is written to be safe even if `onSelect_()` causes the *current* candidate list
object to be destroyed mid-call (i.e., it does not rely on
`InputPanel::candidateList()`'s `shared_ptr` keeping the object alive). This is
exactly the scenario that occurs in production: `SekkaState`'s real `onSelect_`
(`[this] { checkAndCommit(); updatePreedit(); }`) calls `updatePreedit()`, which can
call `ic_.inputPanel().setCandidateList(std::make_unique<SekkaCandidateList>(...))`,
replacing (and potentially destroying) the very list object whose `selectAt()` is
currently executing. `SekkaCandidateListTest.SelectCommitsTheClickedCandidateNotTheFirst`
and `SelectWithoutCallbackDoesNotCrash`, however, only pass trivial callbacks
(`[&calls] { ++calls; }` and none at all) that never touch or replace the
`SekkaCandidateList` under test. So the one test file for this class never actually
constructs the destroy-self-during-select scenario the production code and its
comments are designed to survive; the guarantee is currently verified only by
manual reasoning about the code, not by a regression test.
**Fix:** Add a unit test whose `onSelect_` callback itself constructs a *new*
`SekkaCandidateList` over the same `ctx_` and drops the old one (simulating what
`updatePreedit()` does), ideally run under ASan/UBSan in CI, to give this safety
property automated coverage instead of relying solely on code comments.

---

_Reviewed: 2026-09-26T00:00:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
