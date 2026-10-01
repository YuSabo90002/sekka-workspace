---
phase: 11-alt
reviewed: 2026-10-01T00:00:00Z
depth: standard
files_reviewed: 5
files_reviewed_list:
  - e2e/test_alt_passthrough.py
  - fcitx5-sekka/src/sekka.cpp
  - fcitx5-sekka/test/basic_test.cpp
  - libsekka/src/capi.rs
  - libsekka/src/context.rs
findings:
  critical: 0
  warning: 2
  info: 3
  total: 5
status: issues_found
---

# Phase 11: Code Review Report

**Reviewed:** 2026-10-01
**Depth:** standard
**Files Reviewed:** 5
**Status:** issues_found

## Summary

Reviewed the Alt+printable-key passthrough (D-185..D-188): the `rawKey().sym()` keysym selection in `sekka.cpp`, the `alt_only` branch in `dispatch_input`, `SekkaContext::commit_alt_passthrough_char`, and the Rust, C++ and E2E tests.

I traced these paths and found them correct:

- Idle: consumed and committed alone.
- Romaji buffer: appended to the buffer, one CommitString.
- Commit display: the D-12 flush runs first and the character is appended to the flushed word.
- Candidate window: `route_key` confirms, then `dispatch_input` appends the character.
- Registration: `would_forward_outside_registration` swallows Alt before the inner step sees the key (D-177).
- Ctrl/Super combined with Alt: stays on the commit-and-forward path (D-188).
- Non-ASCII keysyms (outside 0x20..=0x7E) with Alt fall through to the commit-and-forward path.

`commit_alt_passthrough_char` ignores the return value of `commit_raw_romaji`, as `commit_with_trailing_char` does, and the invariant that `committed_output` is empty at the start of a key event holds.

No correctness or security defects. The remaining concerns are:

- the modifier mask in the keysym-selection condition is incomplete;
- the central C++ decision has no unit-level pin;
- some comments and function names went stale.

## Warnings

### WR-01: Keysym selection and the Alt-only decision ignore Meta/Hyper modifier state

**File:** `fcitx5-sekka/src/sekka.cpp:95-117` (consumer: `libsekka/src/capi.rs:299`)
**Issue:** Only Ctrl, Alt and Super are translated into the `modifiers` bitmask. `libsekka` therefore decides "Alt held, nothing else" (`alt_only`) from a mask that cannot see `KeyState::Meta`, `KeyState::Hyper` or other modifier bits. A press such as Alt+Hyper+d, or Alt+Meta+d on a layout that maps those, is treated as plain Alt+d. It is consumed, and the character `d` is committed with every other modifier stripped and no forward. D-188 says a key combined with another modifier must keep the commit-and-forward behaviour so that the application's own shortcut still receives the whole chord. D-188 names only Ctrl and Super, but its stated intent is that Alt is stripped only when nothing else is held, and Hyper/Meta chords are plausible for window-manager-style bindings. The same gap exists for the Phase 9 D-158 branch (`!ctrl && !other`), so this is consistent with prior behaviour, but D-185 raises the cost: Alt chords used to pass through unconsumed when idle, and now they are swallowed and turned into text.
**Fix:** Either widen the mask check in C++ (and treat any other chord modifier as a non-Alt-only key), for example:
```cpp
const auto altOnlyStates = key.states() & ~KeyStates{KeyState::Shift, KeyState::CapsLock,
                                                      KeyState::NumLock};
if (altOnlyStates == KeyStates{KeyState::Alt}) {
    keysym = event.rawKey().sym();
}
```
and pass a catch-all "other modifier" bit (for example `0x80` for Hyper/Meta) to libsekka so `alt_only` excludes it. Or record explicitly in 11-CONTEXT.md that Hyper/Meta chords are deliberately treated as Alt-only.

### WR-02: The central C++ decision (rawKey vs normalized keysym) has no unit test; only the DBus E2E guards it

**File:** `fcitx5-sekka/test/basic_test.cpp:326-370`, `fcitx5-sekka/src/sekka.cpp:115-117`
**Issue:** The `ctest` layer calls `sekka_context_process_key_event` directly with an already-lowercase keysym, so it never exercises the fcitx5 `KeyEvent` -> `rawKey().sym()` selection, which is the one piece of logic in the phase that decides whether Vim gets `dd` or `DD`. The only guard is `e2e/test_alt_passthrough.py`, which needs the isolated fcitx5 and DBus. If that layer is skipped or unavailable (the project memory notes the E2E gate was added late), a regression such as dropping the `if` or changing it to `key.sym()` still passes `cargo test` and `ctest` and silently uppercases every Alt+letter. `basic_test.cpp` also gives the false impression of covering the keysym rule: its comments say "fcitx5-sekka passes the unnormalized keysym" but nothing asserts it.
**Fix:** Extract the selection into a small pure function (for example `uint32_t effectiveKeysym(const KeyEvent&)` or a function over `(Key rawKey, Key key)`) and unit-test it in `basic_test.cpp` with `Key(FcitxKey_d, KeyState::Alt)` and `Key(FcitxKey_d, KeyState::Ctrl | KeyState::Alt)`. Alternatively state in the E2E docstring that this test is the sole regression guard for the keysym choice, and make sure the E2E layer is in the default gate.

## Info

### IN-01: Contradictory leftover wording in the `dispatch_input` "Anything else" comment

**File:** `libsekka/src/capi.rs:355-362`
**Issue:** The new comment ends with "Earlier description: commit the romaji as it is and forward the key too (D-03). Since D-158 (Phase 9), the only keys that reach this branch are ...". It splices the old comment onto the new one, so the same fact appears twice and the "Earlier description" fragment reads as if it were a quotation. It also states the rule for which keys reach this branch twice with slightly different wording.
**Fix:** Collapse to one description, for example: "Anything else: a non-character key (Alt or not, D-187) or a key held with Ctrl or Super (Alt or not, D-188). Commit the romaji as it is and forward the key (D-03); D-166: history is kept."

### IN-02: `would_forward_outside_registration` name and doc are now inaccurate for Alt

**File:** `libsekka/src/capi.rs:410-448`
**Issue:** The function returns `true` for every Alt/Super key, but since Phase 11 an Alt-only printable key is no longer forwarded outside registration; it is committed as text. The function name and the first doc paragraph ("would be committed and forwarded to the application") are false for that case, and the appended paragraph only half-corrects it. `is_selecting_table_key` and the exhaustive agreement test depend on this naming, so the mismatch will mislead future changes.
**Fix:** Rename (for example to `is_swallowed_during_registration`) or restate the contract as "keys the registration mode must not hand to the inner step", folding the D-185 note into the main paragraph.

### IN-03: A test comment cites the wrong decision

**File:** `libsekka/src/capi.rs` (test `alt_printable_ascii_boundaries_decide_between_committing_and_forwarding`, comment "D-186 (Claude's Discretion): the printable range ...")
**Issue:** The printable-range choice is "Claude's Discretion" in 11-CONTEXT.md, not part of D-186, which is about Alt+Shift. The mislabelled decision ID makes traceability searches for D-186 land in the wrong test.
**Fix:** Change the label to "D-185 (Claude's Discretion: printable range)".

---

_Reviewed: 2026-10-01_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
