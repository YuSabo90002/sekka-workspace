---
phase: "10"
slug: "word-registration"
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 1
block_on: high
register_authored_at_plan_time: true
created: "2026-09-29"
---

# Phase 10 — Security

> Per-phase security contract: threat register, accepted risks, and audit trail.
> Register merged from the `<threat_model>` blocks of 10-01..10-06-PLAN.md. No `## Threat Flags` in any SUMMARY.md.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| Key event → `sekka_context_process_key_event` → registration routing | Keys during registration must not leak to the frozen outer context or to the app | Keystrokes, in-progress reading/word (user input) |
| libsekka registration → user dictionary (sled) | Write target must be the ReadWrite dict, CAS-protected, via the index hooks | Reading/word pairs (user data, persisted) |
| Candidate click (C++ `SekkaCandidateList`) → C ABI | A click during registration must not commit to the app | Candidate text |
| Recursive registration step → outer step's word field / app | Inner Enter must feed the outer word field, not the app | In-progress word |
| Focus loss / explicit reset / IM switch → `SekkaState::reset` → app | Focus target may be another app; only the visible reading may be committed on explicit reset | Reading, in-progress word, pre-C-r candidate |
| Config reload → sled user dictionary | Inner steps must not keep the dict `Arc` alive | File lock |
| Tests → isolation harness → fcitx5 | E2E launches fcitx5 only via `sekka_session_factory` / `sekka_restart_session_factory` | Session bus, config dir |
| Tests → `sekka-dict-tool dump` → user dictionary | Must run after fcitx5 exits (sled lock) | Dictionary rows |
| UAT scripts → real desktop / UAT records → repo | Isolation must hold; records contain only fixed examples | Config, observed display |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation (evidence) | Status |
|-----------|----------|-----------|----------|-------------|------------------------|--------|
| T-10-01-01 | Information Disclosure | Inner commits leak to app during registration | high | mitigate | `absorb_registration_output` (libsekka/src/context.rs, capi.rs); `handle_registration_key` consumes all keys, `debug_assert!(!discarded_forward)` (capi.rs:451-); E2E in e2e/test_word_registration.py | closed |
| T-10-01-02 | Tampering | Registration writes to read-only master dict | medium | mitigate | Trait default `record_registration` → `Err(DictError::ReadOnlyViolation)` (dictionary/mod.rs:183); test `read_only_dictionaries_refuse_record_registration` | closed |
| T-10-01-03 | Tampering | Lost update / corrupted-value deletion in registration CAS | medium | mitigate | Single `update_entries_atomically` via `fetch_and_update` shared by `record_selection`/`record_registration` (dictionary/user_dict.rs:122-) | closed |
| T-10-01-04 | Tampering | Write bypasses index hooks (REG-08) | medium | mitigate | Roman/SymSpell index hooks only inside the shared helper (user_dict.rs:181,184); `Rinakusu` tests in context.rs and E2E | closed |
| T-10-01-05 | Tampering | Keys/triggers reach frozen outer context | medium | mitigate | Registration check before `route_key`; routing to `active_mut()` only (context.rs `fn active_mut`, capi.rs); `flush_last_commit` guard | closed |
| T-10-01-06 | Information Disclosure | Reading/word logged | low | mitigate | No `FCITX_*` log statement on registration paths in fcitx5-sekka/src/sekka.cpp; libsekka has no logging | closed |
| T-10-01-07 | Tampering | E2E touches real fcitx5 / session bus | high | mitigate | test_word_registration.py uses only the factories (48 refs); its sole `subprocess.run` is `sekka-dict-tool dump`; e2e/conftest.py, dbus_helpers.py unchanged since Phase 7/8 | closed |
| T-10-01-08 | Repudiation | Tests green while vacuous | medium | mitigate | red-evidence/10-01-task1-e2e-red.txt | closed |
| T-10-01-SC | Tampering | npm/pip/cargo installs | low | accept | No new packages (10-RESEARCH.md Package Legitimacy Audit) | closed |
| T-10-02-01 | Tampering | Unregistrable reading (okurigana / ASCII remainder) pollutes okuri-ari keys | medium | mitigate | `is_registrable_reading` (context.rs) with context tests (D-169) | closed |
| T-10-02-02 | Tampering | Cancel learns/commits pre-C-r or inner candidates | high | mitigate | `cancel_registration` only drops the step, no flush (context.rs:780-791); `cancel_registration_restores_the_commit_display_exactly` + E2E | closed |
| T-10-02-03 | Tampering | Empty word registered (REG-05) | medium | mitigate | `finish_registration` checks `session.draft.is_empty()` (context.rs:~733); context/capi/E2E tests | closed |
| T-10-02-04 | Information Disclosure | Candidate click during registration commits to app | high | mitigate | `sekka_context_confirm_candidate` targets `active_mut()` + `absorb_registration_output` (capi.rs); fcitx5-sekka/test/registration_test.cpp | closed |
| T-10-02-05 | Tampering | E2E touches real fcitx5 / session bus | high | mitigate | Same evidence as T-10-01-07 | closed |
| T-10-02-SC | Tampering | npm/pip/cargo installs | low | accept | No new packages | closed |
| T-10-03-01 | Information Disclosure | Tab/arrows/modified keys commit inner and forward to app | high | mitigate | `would_forward_outside_registration` (capi.rs:391) consumed at capi.rs:488 without touching inner; capi tests + E2E | closed |
| T-10-03-02 | Tampering | `is_selecting_table_key` drifts from `handle_selecting_key` | medium | mitigate | Exhaustive test `selecting_table_predicate_agrees_with_handle_selecting_key` (capi.rs) | closed |
| T-10-03-03 | Tampering | BackSpace trims reading / cancels / reaches app (D-175) | medium | mitigate | Consumed as no-op when word field empty in `handle_registration_key`; capi + E2E tests | closed |
| T-10-03-04 | Information Disclosure | Inner-step Enter commits to app | high | mitigate | Leaf-branching `finish_registration` + bottom-up `absorb_registration_output` (context.rs, capi.rs); context/capi/E2E poll-NULL tests | closed |
| T-10-03-05 | Denial of Service | Unbounded recursion depth (D-171) | low | accept | See Accepted Risks Log | closed |
| T-10-03-06 | Tampering | E2E touches real fcitx5 / session bus | high | mitigate | Same evidence as T-10-01-07 | closed |
| T-10-03-SC | Tampering | npm/pip/cargo installs | low | accept | No new packages | closed |
| T-10-04-01 | Information Disclosure | Focus loss commits registration state to another app | high | mitigate | `SekkaState::reset(false)` calls only `sekka_context_reset` (fcitx5-sekka/src/sekka.cpp:167-197); `reset()` drops all steps; capi + E2E (FocusOut) | closed |
| T-10-04-02 | Information Disclosure | Explicit reset / IM switch commits in-progress word or pre-C-r candidate | high | mitigate | `finalize_for_reset` emits only outermost reading (context.rs, capi.rs, sekka.cpp); context (nested)/capi/ctest registration_test.cpp/E2E | closed |
| T-10-04-03 | Denial of Service | Inner step keeps dict `Arc`, blocks reload | medium | mitigate | `reset()` sets `registration = None`; `Arc::strong_count` test in context.rs + reopen-same-path capi test | closed |
| T-10-04-04 | Tampering | Reset rewiring changes non-registration D-14/D-15 behavior | medium | mitigate | `finalize_for_reset_outside_registration_matches_finalize_staged` (context.rs); focus_policy_test.cpp unchanged | closed |
| T-10-04-05 | Tampering | E2E touches real fcitx5 / session bus | high | mitigate | Same evidence as T-10-01-07 (DBus calls only on the fixture connection) | closed |
| T-10-04-SC | Tampering | npm/pip/cargo installs | low | accept | No new packages | closed |
| T-10-05-01 | Tampering | Re-registration creates duplicates (REG-06) | medium | mitigate | Dump-based E2E asserts one row, frequency 2 (test_word_registration.py) | closed |
| T-10-05-02 | Denial of Service | Registration lost on SIGKILL right after | medium | mitigate | `dict.save()` right after successful registration (context.rs:~750); SIGKILL E2E in test_word_registration.py | closed |
| T-10-05-03 | Repudiation | Dump during running fcitx5 fails with lock contention | low | mitigate | `_terminate_process` before dump; precondition in `_ダンプする` docstring (test_word_registration.py) | closed |
| T-10-05-04 | Tampering | E2E touches real fcitx5 / session bus | high | mitigate | Only `sekka_session_factory` / `sekka_restart_session_factory`; shared helpers unchanged | closed |
| T-10-05-SC | Tampering | npm/pip/cargo installs | low | accept | No new packages | closed |
| T-10-06-01 | Tampering | Non-isolated fcitx5 rewrites `~/.config/fcitx5` | high | mitigate | Phase 9 `uat/` scripts reused (10-06-SUMMARY.md, `SEKKA_UAT_DIR=/tmp/sekka-uat-p10`); common.sh enforces /tmp and outside real HOME | closed |
| T-10-06-02 | Information Disclosure | UAT records contain private input | low | accept | See Accepted Risks Log | closed |
| T-10-06-SC | Tampering | npm/pip/cargo installs | low | accept | No new packages | closed |

*Status: open · closed · open — below high threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above workflow.security_block_on count toward threats_open*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

---

## Accepted Risks Log

| Risk ID | Threat Ref | Rationale | Accepted By | Date |
|---------|------------|-----------|-------------|------|
| AR-10-01 | T-10-01-SC, T-10-02-SC, T-10-03-SC, T-10-04-SC, T-10-05-SC, T-10-06-SC | No new npm/pip/cargo packages in this phase (10-RESEARCH.md Package Legitimacy Audit: none) | plan-time (10-0x-PLAN.md) | 2026-09-29 |
| AR-10-02 | T-10-03-05 | Each extra registration step needs a commit display plus a C-r keystroke; depth grows only by typing and stack use is linear in depth (a few levels in practice) | plan-time (10-03-PLAN.md) | 2026-09-29 |
| AR-10-03 | T-10-06-02 | UAT keystrokes are fixed examples (にほんご・かんじ); only ok/ng and observed display are recorded | plan-time (10-06-PLAN.md) | 2026-09-29 |

*Accepted risks do not resurface in future audit runs.*

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-09-29 | 36 | 36 | 0 | /gsd-secure-phase (orchestrator, L1 grep-depth; auditor skipped per short-circuit: threats_open 0, plan-time register, ASVS 1) |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-09-29
