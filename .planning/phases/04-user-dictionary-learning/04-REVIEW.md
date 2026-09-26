---
phase: 04-user-dictionary-learning
reviewed: 2026-09-26T00:00:00Z
depth: standard
files_reviewed: 15
files_reviewed_list:
  - e2e/conftest.py
  - e2e/fixtures/learning-dict.skk
  - e2e/pytest.ini
  - e2e/test_learning_persistence.py
  - fcitx5-sekka/src/sekka.cpp
  - fcitx5-sekka/src/sekka.h
  - fcitx5-sekka/test/CMakeLists.txt
  - fcitx5-sekka/test/save_test.cpp
  - libsekka/bin/sekka-dict-tool.rs
  - libsekka/src/capi.rs
  - libsekka/src/context.rs
  - libsekka/src/dictionary/immutable_dict.rs
  - libsekka/src/dictionary/mod.rs
  - libsekka/src/dictionary/user_dict.rs
  - specs/001-fcitx5-sekka-impl/contracts/libsekka-capi.md
  - specs/001-fcitx5-sekka-impl/spec.md
findings:
  critical: 0
  warning: 1
  info: 2
  total: 3
status: issues_found
---

# Phase 4: Code Review Report

**Reviewed:** 2026-09-26T00:00:00Z
**Depth:** standard
**Files Reviewed:** 15
**Status:** issues_found

## Summary

Reviewed the phase's actual diff (confirmed via `git diff 37533da8^..HEAD` against the seven touched source files; the 8 remaining required-reading files were read for cross-file context and are unmodified in this phase). The two invariants the phase plan called out as load-bearing were both verified directly against the code:

1. **`fetch_and_update` closure never returns bare `None` on deserialization/serialization failure.** Confirmed in `user_dict.rs:150-181` — both failure branches return `old.map(|b| b.to_vec())`, which is `Some(unchanged bytes)` whenever `old` was `Some` (the only case where a real key exists to protect). This matches the doc comment's claim and the dedicated regression test (`record_selectionは壊れた値のキーを削除せずエラーを返す`, line 591).
2. **The `roman_index`/`symspell_index` hooks fire once, after CAS success, and only when there was no serialization error.** Confirmed: hooks are placed after the `?`-propagating `fetch_and_update` call and after the `if let Some(e) = serialize_error { return Err(e); }` early return (`user_dict.rs:185-203`).

The C ABI boundary (`sekka_dictionary_save`, `sekka_context_save_dictionaries` in `capi.rs`) follows the same `catch_unwind` + NULL-check discipline as neighboring FFI entry points, and the hand-written forward declarations in `sekka.h:66-67` match `capi.rs`'s signatures exactly (`int sekka_dictionary_save(SekkaDictionaryFfi *dict)` / `int sekka_context_save_dictionaries(SekkaContextFfi *ctx)`), so the `02.1-REVIEW WR-04` header-drift failure class did not recur here. `SekkaEngine::save()` correctly guards `!userDict_` before calling into Rust, and its warning log (`sekka.cpp:263`) carries only the path and the numeric code, never dictionary content, consistent with the project's never-log-user-content invariant. `sekka-dict-tool dump` is read-only (only calls `UserDict::open` + `Dictionary::prefix_search`) and is only reachable via the explicit `dump` CLI subcommand — it is not invoked from any other code path.

One real, if narrow, correctness defect was found in the CAS retry path of `record_selection` (see WR-01). Two minor documentation/message-quality items are listed under Info.

## Warnings

### WR-01: `record_selection`'s error flag survives across `fetch_and_update` CAS retries, so a later successful retry can still report failure

**File:** `libsekka/src/dictionary/user_dict.rs:146-183`
**Issue:** `serialize_error` is declared once, outside the closure, and captured by unique/mutable borrow:

```rust
let mut serialize_error: Option<DictError> = None;

self.db
    .fetch_and_update(reading.as_bytes(), |old: Option<&[u8]>| {
        ...
        Err(e) => {
            serialize_error = Some(DictError::SerializationError(e.to_string()));
            return old.map(|b| b.to_vec());
        }
        ...
    })
    .map_err(DictError::BackendError)?;

if let Some(e) = serialize_error {
    return Err(e);
}
```

`sled::Tree::fetch_and_update` (confirmed against the vendored `sled-0.34.7/src/tree.rs:715-738` actually used by this crate — `Cargo.toml` pins `sled = "0.34"`) calls the closure in a `loop` on every CAS conflict, passing it the freshest `old` value each time, until `compare_and_swap` finally succeeds:

```rust
loop {
    let tmp = current.as_ref().map(AsRef::as_ref);
    let next = f(tmp);
    match self.compare_and_swap(key_ref, tmp, next)? {
        Ok(()) => return Ok(current),
        Err(CompareAndSwapError { current: cur, .. }) => { current = cur; }
    }
}
```

Because `serialize_error` is the *same* variable across every loop iteration and is never reset to `None` at the top of the closure body, the following sequence produces a false failure even though the persisted data is correct:

1. Attempt 1 runs against a value that happens to fail `serde_json::from_slice` (e.g. transient corruption, or a concurrent writer mid-way through an unrelated schema migration) → `serialize_error = Some(e)`, closure returns the unchanged bytes.
2. That CAS attempt loses the race to a concurrent writer (`compare_and_swap` fails because another thread wrote first).
3. `fetch_and_update` retries the closure with the *new* `old` (now valid, written by the other thread) → deserialization and re-serialization succeed cleanly this time, and the CAS for attempt 2 succeeds.
4. `record_selection` still returns `Err(e)` from the stale `serialize_error` set in attempt 1, even though the actual stored value is correct and the increment for this call was never lost.

This means callers (ultimately `SekkaContext::flush_last_commit` per FR-012) can be told the record failed when it actually succeeded, which is misleading for any future error surfacing (D-65/Phase 5 notifications) and makes the function's own success/failure contract unreliable under contention on a previously-corrupted key. It does not lose data (the invariant the plan called out), but it violates the weaker invariant that a returned `Err` should mean "did not happen."
**Fix:** Reset the flag at the top of every closure invocation instead of only initializing it once outside the closure:

```rust
self.db
    .fetch_and_update(reading.as_bytes(), |old: Option<&[u8]>| {
        serialize_error = None; // reset every attempt, not just once
        let mut entries: Vec<DictEntry> = match old {
            ...
```

**Status: RESOLVED** (2026-09-26, gap-closure follow-up `04-GAP-WR01`, commit `31074bb`).

Applied exactly the fix proposed above — `serialize_error = None;` as the first statement inside
the `fetch_and_update` closure in `record_selection` (`libsekka/src/dictionary/user_dict.rs`).
Verified: `cargo test` (libsekka) 313 + 19 passed / 0 failed (no regression from the pre-fix
baseline), `cargo clippy -- -D warnings` clean, `cargo fmt --check` clean, `ctest` 26/26, e2e
`pytest` 88 passed + 1 xfailed (unchanged pre-existing Phase 03.1 xfail, still xfailed not
xpassed). The two invariants this warning explicitly protected were re-verified unchanged: both
error branches still return `old.map(|b| b.to_vec())` (never bare `None`), and the
`roman_index`/`symspell_index` hooks still fire exactly once after CAS success.

No deterministic regression test was added for the exact interleaving this warning describes
(an early closure invocation reads unparseable bytes and loses its CAS race, while a later
invocation reads valid bytes and wins) — reproducing that specific sequence requires a genuine
thread race with no synchronization seam available in `record_selection` without adding a
test-only hook to production code, and a sleep/timing-based test would be flaky (see
`gsd-core/references/tdd.md`'s Error Handling section and the precedent set by
`04-04-SUMMARY.md`'s TDD Gate Compliance section for reporting this kind of situation honestly
rather than fabricating a RED). The existing `record_selectionは壊れた値のキーを削除せずエラーを返す`
(data-loss invariant: corrupt value still yields `Err`, and the original bytes are left
unchanged on disk) and `record_selectionは8スレッド各100回で頻度がちょうど800になる` (lost-update
regression, 8 threads × 100 each = exactly 800) tests already cover the deterministic, meaningful
properties available here, and both were re-run and still pass after this fix. See
`04-02-SUMMARY.md`'s follow-up note and `.planning/STATE.md`'s Phase 04 decision log for the full
record.

## Info

### IN-01: `sekka_user_dict_new` swallows the underlying `DictError` on open failure

**File:** `libsekka/src/capi.rs` (in the `sekka_user_dict_new` implementation, alongside `sekka_file_dict_new_with_error`)
**Issue:** `sekka_file_dict_new_with_error` has a rich `out_error` parameter that surfaces `DictError::NotFound` / `CorruptFormat` / etc. via `dict_error_code`, which `openDictionaries()` in `sekka.cpp` uses to log a specific reason (not found / unreadable / corrupt). `sekka_user_dict_new` has no such parameter — `UserDict::open` failure (e.g. sled's non-blocking exclusive-lock failure when fcitx5 is already running against the same path, or a permissions problem) always collapses to a bare NULL, and `sekka.cpp:358` can only log "ユーザー辞書のロードに失敗しました: <path>" with no distinguishing code. This is a pre-existing asymmetry (not newly introduced by this phase, since the master-dict error-detail path already existed before Phase 4), but Phase 4 is exactly the phase that made user-dictionary reliability observable end-to-end (D-102), so it's worth flagging that the equivalent observability was not extended to the user-dict open path.
**Fix:** Add a `sekka_user_dict_new_with_error` variant (mirroring `sekka_file_dict_new_with_error`) if user-dict open failures need to be distinguished from generic failures in a future phase; not required for this phase's stated scope (save observability), so this is informational only.

### IN-02: `sekka-dict-tool dump`'s lock-contention hint is not derived from the actual `DictError` returned by `UserDict::open`

**File:** `libsekka/bin/sekka-dict-tool.rs:72-88`
**Issue:** `dump()` always appends `"（fcitx5がこのファイルを使用中の可能性があります。終了後に再試行してください）"` whenever `UserDict::open` fails, regardless of the actual reason (lock contention, permission denied, disk error, corrupted sled files, etc.). The comment above the function acknowledges this is deliberate ("その場で終了する（呼び出し元でのエラーハンドリングを重ねない）") and the corresponding E2E test (`test_fcitx5起動中のダンプはロック競合で失敗する`) only asserts that the string `"fcitx5"` appears in stderr for the one case it actually exercises (genuine lock contention), so this isn't a functional bug — but the fixed hint text will also be shown, somewhat misleadingly, for unrelated I/O errors (e.g. a permissions problem on `~/.local/share/fcitx5/sekka/user-dict.db` with fcitx5 not running at all).
**Fix:** Consider gating the hint on the specific sled lock-related error variant (or at minimum wording it as "…の可能性があります" rather than a flat statement) if this tool sees use outside of the E2E harness. Low priority — the tool is a diagnostic aid, not part of the input path, and the misleading case is rare in practice.

---

_Reviewed: 2026-09-26T00:00:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
