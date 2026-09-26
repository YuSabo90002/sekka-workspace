---
phase: 05-fcitx5
verified: 2026-09-26T16:30:00Z
status: human_needed
score: 6/6 must-haves verified
covered_files:
  - ".planning/PROJECT.md"
  - ".planning/REQUIREMENTS.md"
  - ".planning/ROADMAP.md"
  - ".planning/codebase/CONCERNS.md"
  - ".planning/phases/05-fcitx5/05-01-PLAN.md"
  - ".planning/phases/05-fcitx5/05-01-SUMMARY.md"
  - ".planning/phases/05-fcitx5/05-02-PLAN.md"
  - ".planning/phases/05-fcitx5/05-02-SUMMARY.md"
  - ".planning/phases/05-fcitx5/05-03-PLAN.md"
  - ".planning/phases/05-fcitx5/05-03-SUMMARY.md"
  - ".planning/phases/05-fcitx5/05-04-PLAN.md"
  - ".planning/phases/05-fcitx5/05-04-SUMMARY.md"
  - ".planning/phases/05-fcitx5/05-05-PLAN.md"
  - ".planning/phases/05-fcitx5/05-05-SUMMARY.md"
  - ".planning/phases/05-fcitx5/05-06-PLAN.md"
  - ".planning/phases/05-fcitx5/05-06-SUMMARY.md"
  - ".planning/phases/05-fcitx5/05-REVIEW-FIX.md"
  - ".planning/phases/05-fcitx5/05-REVIEW.md"
  - ".planning/todos/completed/merge-candidate-learn-pair-asymmetry.md"
  - ".planning/todos/completed/rss-20mb-constraint-interpretation-for-full-dictionary.md"
  - "e2e/conftest.py"
  - "e2e/dbus_helpers.py"
  - "e2e/test_addon_registration.py"
  - "e2e/test_candidate_ui.py"
  - "e2e/test_config_dictionary_path.py"
  - "e2e/test_config_trigger_key.py"
  - "e2e/test_dict_error_notification.py"
  - "e2e/test_startup_timing.py"
  - "fcitx5-sekka/CMakeLists.txt"
  - "fcitx5-sekka/src/CMakeLists.txt"
  - "fcitx5-sekka/src/sekka-addon.conf.in.in"
  - "fcitx5-sekka/src/sekka.conf.in"
  - "fcitx5-sekka/src/sekka.cpp"
  - "fcitx5-sekka/src/sekka.h"
  - "fcitx5-sekka/src/sekkacandidatelist.cpp"
  - "fcitx5-sekka/src/sekkacandidatelist.h"
  - "fcitx5-sekka/src/sekkaconfig.h"
  - "fcitx5-sekka/test/CMakeLists.txt"
  - "fcitx5-sekka/test/candidate_list_test.cpp"
  - "libsekka/src/capi.rs"
  - "libsekka/src/context.rs"
  - "libsekka/src/fuzzy.rs"
  - "specs/001-fcitx5-sekka-impl/contracts/libsekka-capi.md"
  - "specs/001-fcitx5-sekka-impl/data-model.md"
  - "specs/001-fcitx5-sekka-impl/spec.md"
covered_digest: "v1:sha256:408a3562ac5ada7bae963954f10ec0776340534b4c3ebdfc5890812fa3ebc342"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: gaps_found
  previous_score: 5/6
  gaps_closed:
    - "検証で発見した不具合はすべて修正され、上記1〜5が再検証済みである（成功基準6） — WR-01/WR-02/WR-03 fixed (commits 3ea2037/14392f3/82eaa55), a regression (CR-01) introduced by the WR-02 fix was found and fixed (6dd1c77), the fix's own regression test was strengthened and empirically proven to discriminate the bug (8b301b5), and a third review confirms 0 critical / 0 warning."
  gaps_remaining: []
  regressions: []
human_verification:
  - test: "実 fcitx5-configtool（GUIツール）を起動し、入力メソッド選択画面にSekkaが一覧表示され、追加・切り替え操作ができることを目視する。"
    expected: "Sekkaが一覧に現れ、歯車アイコン（Configurable）から設定画面を開け、追加した入力メソッドとして切り替えて日本語入力ができる。"
    why_human: >
      本フェーズのどのプランも fcitx5-configtool 自体を起動していない。実測
      されたのは configtool が内部で叩く D-Bus 面（AvailableInputMethods の
      Configurable=True / GetAddonsV2 / 両URIの GetConfig）のみである。
      configtool はこの D-Bus インタフェース以外に入力メソッド一覧を取得する
      経路を持たないため、登録メカニズムの正しさとしては強い状況証拠だが、
      GUIの実際の描画・クリック操作・テーマ反映はコードからは見えない。
      前回検証（gaps_found, 5/6）から状況は変わっていない。
---

# Phase 5: fcitx5統合・設定検証 Verification Report

**Phase Goal:** Sekkaがfcitx5の入力メソッドとして正しく登録・表示され、設定画面から辞書パスとトリガーキーを変更でき、標準UIと一貫した操作感で起動を遅延させない
**Verified:** 2026-09-26T16:30:00Z
**Status:** human_needed
**Re-verification:** Yes — after gap closure (previous verdict: gaps_found, 5/6, gap was success criterion 6)

## Goal Achievement

This is a re-verification. Success criteria 1-5 were re-established from scratch (not
inherited) since the previous verification's own instructions require independent
confirmation; criterion 6 — the item that changed — received the deepest scrutiny.

### Observable Truths (ROADMAP.md §Phase 5 Success Criteria)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | `fcitx5-configtool`の入力メソッド選択画面にSekkaが表示され、追加・切り替えができる（FR-008） | ? UNCERTAIN (needs human) | D-Bus registration surface independently re-run: `e2e/test_addon_registration.py` (5/5) confirms `AvailableInputMethods()`'s `sekka` row has `Configurable=True`, `sekka.conf.in` has no stale `Icon=` line, `GetAddonsV2()`'s `sekka` row carries a `core` dependency, both `fcitx://config/im/sekka` and `fcitx://config/addon/sekka` return identical option sets, and the list is stable before/after a config round-trip. This is the entire D-Bus surface configtool consumes — but no plan in this phase (05-01 through 05-06) ever launched `fcitx5-configtool` itself. Unchanged since the previous verification pass; see Human Verification. |
| 2 | 候補ウィンドウ・プリエディットがfcitx5標準API（InputContext、CandidateList）を通じてUI表示され、デスクトップテーマに従い、他入力メソッドと同じ操作感（FR-006, SC-005） | ✓ VERIFIED | Code: `sekkacandidatelist.h/.cpp` implements `CandidateList`/`CursorMovableCandidateList`/`PageableCandidateList` with empty labels and `layoutHint() → Vertical`; `sekka.cpp` wires it via `ic_.inputPanel().setCandidateList()`/`setClientPreedit()`/`updatePreedit()`. Independently re-run: `e2e/test_candidate_ui.py` (4/4 — preedit/candidates arrive only via standard `InputContext1` signals, labels all `""`, layoutHint Vertical, number keys during reselect commit-and-insert). Unit: `ctest -R SelectCommitsTheClickedCandidateNotTheFirst` (1/1, part of the 31/31 full re-run below). Human: `05-06-SUMMARY.md`'s real-Wayland UAT (theme-following, empty labels, correct click-select) unaffected by the intervening fixes — no code this pass touched (`sekka.cpp` notification path, `sekka.h` dedup fields, the capi.md doc) is on this truth's path. Paging (>10 candidates) remains honestly recorded as unobserved (mini-dict yields only 7) — preserved from the prior pass, not upgraded. |
| 3 | 設定画面から辞書パス・トリガーキーを変更でき、再起動なしに反映（変換挙動が変わるところまで）（FR-004, FR-007, SC-004, D-106） | ✓ VERIFIED | Code: `SekkaEngine::setConfig()` unchanged by this pass's fixes (they touched only the dictionary-error-notification code path within the same `reloadDictionaries()`/`openDictionaries()` chain, not the config-apply or trigger-key logic). Independently re-run: `e2e/test_config_dictionary_path.py` (4/4) and `e2e/test_config_trigger_key.py` (6/6) both pass unchanged. |
| 4 | Sekkaの起動時間がfcitx5全体の起動を遅延させない（sekka有効/無効の中央値差で判定）（SC-006, D-118/D-119） | ✓ VERIFIED | Independently re-run `e2e/test_startup_timing.py` (3/3): `OnDemand=True` confirmed via direct `/proc/<pid>/maps` observation; sekka-enabled vs. sekka-disabled median name-claim time differs by **-0.003ms** (threshold ≤10ms) over 5 samples/side. First-activation cost 0.287ms, RSS 27152kB — recorded, not gated (D-119). |
| 5 | 辞書ロード失敗をfcitx5のnotificationsアドオンでユーザーに伝達（FR-009, D-105） | ✓ VERIFIED | Code: `SekkaEngine::notifyDictionaryError()` (`sekka.cpp:382-399`) now takes a `std::string &dedupSlot` parameter; each of the 6 call sites in `openDictionaries()` passes its own domain's slot (`lastNotifiedMasterDictError_` for the 5 master-dict sites, `lastNotifiedUserDictError_` for the 1 user-dict site — read individually, confirmed at `sekka.cpp:419,439,447,456,464,505`), and each domain's success branch clears only its own slot (`:476`, `:516`) — this is the CR-01 fix, verified by direct code reading, not taken from the review's word. Independently re-run: `e2e/test_dict_error_notification.py`, now 6/6 (was 4/4 before this pass — iteration 1 added `test_修正を挟んだ後の同一失敗の再発が通知される`, iteration 2 added `test_無関係な設定変更を挟んでも同一失敗は再通知されない`, both pass). The new test's discriminating power was independently significant: 05-REVIEW-FIX.md documents stashing the CR-01 fix, rebuilding, and observing the new test fail (3 notifications instead of 1) before restoring and observing it pass — this verifier did not repeat that stash/restore experiment (the fix is confirmed present in the committed code by direct reading and the test currently passes against it), but the fixer's own before/after numbers are internally consistent with the code as read. Human: `05-06-SUMMARY.md`'s real-desktop notification render, still correctly caveated as a **replay** of 05-05's `Notify` arguments (unaffected by this pass — preserved verbatim, not upgraded). |
| 6 | 検証で発見した不具合はすべて修正され、上記1〜5が再検証済みである | ✓ VERIFIED | See "Criterion 6 — Judgement Call" below. All three originally-found defects (WR-01 stale doc, WR-02 missing dedup-clear, WR-03 missing null-check) are fixed and confirmed present in the current code by direct reading. A regression (CR-01) introduced by the WR-02 fix itself was caught by re-review, fixed, and the regression test that should have caught it originally was strengthened and empirically proven (via stash/rebuild/observe-fail, then restore/observe-pass) to actually discriminate the bug class. The current `05-REVIEW.md` (iteration 3, HEAD `0c008c3`) reports 0 critical / 0 warning / 1 info. Criteria 1-5 above were independently re-verified in this same pass, not merely inherited. The one remaining Info item (IN-01) is judged, with reasoning given below, not to be a "不具合" this criterion requires fixed. |

**Score:** 6/6 truths verified (0 present, behavior-unverified)

### Criterion 6 — Judgement Call (IN-01)

`05-REVIEW.md`'s frontmatter reads `status: issues_found` with `critical: 0, warning: 0, info: 1`
— the one remaining finding, IN-01, is a documented, carried-forward Info item:
`fcitx5-sekka/test/candidate_list_test.cpp:67-97`'s click-select tests never exercise a callback
that destroys/replaces the candidate list, which is the exact scenario
`SekkaCandidateList::selectAt()`'s safety comments (`sekkacandidatelist.cpp:99-106`) are written to
protect against. It survived three independent review passes unchanged and was explicitly out of
the `critical_warning` fix scope both times a fix ran.

**Ruling: criterion 6 does not require IN-01 to be closed before the phase passes.** Reasoning:

1. **IN-01 is not a defect ("不具合").** All three review iterations, independently, classified it
   as Info — the review's own severity taxonomy (critical / warning / info) distinguishes actual
   malfunctions from advisory findings, and the reviewer explicitly states the safety property
   *is* correct — "verified only by code reasoning and manual comment review, not by a regression
   test." This is a missing-test / future-regression-risk finding about code that is currently
   correct, not a report of code that currently misbehaves. "検証で発見した不具合はすべて修正され"
   (all defects found during verification are fixed) reads naturally as binding on things that are
   actually broken; IN-01 names nothing that is broken today.
2. **Every item that *was* an actual defect has been fixed and re-confirmed**, including one this
   verifier did not expect going in: the WR-02 fix itself introduced a new blocker (CR-01), which
   was caught by the project's own re-review discipline, fixed, and the regression test that should
   have caught it was hardened and its discriminating power empirically demonstrated (not merely
   asserted) via a stash/rebuild/observe-fail/restore/observe-pass cycle recorded in
   05-REVIEW-FIX.md. That is a materially higher bar than "all defects fixed" — it's "all defects
   fixed, including one the fixer created and caught itself."
3. **This is not a silent drop.** IN-01 is reported here, in the Anti-Patterns table below, and
   remains visible in `05-REVIEW.md`'s Info section for any future review pass — it was never
   hidden, only correctly scoped as advisory rather than blocking.

This is a judgement call and a reasonable human reviewer could weigh IN-01 differently (e.g.,
"a use-after-free-shaped hole in test coverage on FFI-adjacent code is worth closing before
shipping regardless of severity label"). It is recorded explicitly, not left implicit, so that
call can be revisited.

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `fcitx5-sekka/src/sekka.h` | Per-domain dedup fields (`lastNotifiedMasterDictError_`/`lastNotifiedUserDictError_`), no shared `lastNotifiedDictError_` | ✓ VERIFIED | Lines 214, 221; `grep -rn lastNotifiedDictError_` (old shared name) returns zero source hits |
| `fcitx5-sekka/src/sekka.cpp` | `notifyDictionaryError(std::string &dedupSlot, ...)`, 6 call sites each passing their own domain's slot, per-domain clears | ✓ VERIFIED | Signature at 382; call sites at 419/439/447/456/464/505; clears at 476 (master) and 516 (user) |
| `e2e/test_dict_error_notification.py` | 6 tests incl. the CR-01-discriminating regression test | ✓ VERIFIED | 6/6 collected and passing, independently re-run |
| `specs/001-fcitx5-sekka-impl/contracts/libsekka-capi.md` | Selecting-state table's Ctrl-J row correctly attributes trigger-routed behavior | ✓ VERIFIED | Line 89 annotated; full-doc grep for `Ctrl-J`/`Ctrl+J` finds no remaining stale attribution |
| `fcitx5-sekka/src/sekka.cpp` (reloadDictionaries) | Both `icManager.foreach` lambdas null-check `propertyFor()` | ✓ VERIFIED | Both lambdas read directly; both have `if (state) { ... }` |
| `fcitx5-sekka/test/candidate_list_test.cpp` | (IN-01, informational only — not required to change) | ℹ️ Unchanged | Still no test destroying/replacing the list from inside a callback; confirmed by direct read, matches review's claim |
| `05-REVIEW.md` | Iteration-3 report, 0 critical / 0 warning | ✓ VERIFIED | Frontmatter `findings: {critical: 0, warning: 0, info: 1}`, HEAD commit `0c008c3` |
| `05-REVIEW-FIX.md` | Iteration-2 fix report documenting CR-01/WR-01/WR-02 fixes and empirical test-discrimination check | ✓ VERIFIED | `status: all_fixed`, fixed: 3, commit `4421bca` |

### Key Link Verification

| From | To | Via | Status |
|------|-----|-----|--------|
| `sekka.cpp::openDictionaries` (5 master-dict call sites) | `sekka.cpp::notifyDictionaryError` | `lastNotifiedMasterDictError_` passed by reference | ✓ WIRED |
| `sekka.cpp::openDictionaries` (1 user-dict call site) | `sekka.cpp::notifyDictionaryError` | `lastNotifiedUserDictError_` passed by reference | ✓ WIRED |
| `sekka.cpp::openDictionaries` success branches | dedup-slot `.clear()` | each domain clears only its own member | ✓ WIRED |
| `e2e/test_dict_error_notification.py::test_無関係な設定変更を挟んでも同一失敗は再通知されない` | CR-01 regression | 2× `SetConfig` (TriggerKey only) with a persisting master-dict failure, asserts exactly 1 `Notify` | ✓ WIRED |

### Behavioral Spot-Checks (independently re-run by this verifier, not sourced from SUMMARY/REVIEW claims)

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| C++ unit suite, full | `ctest --test-dir fcitx5-sekka/build` | 31/31 passed | ✓ PASS |
| Trigger-key state machine (D-109/D-110) | `cargo test --lib "capi::tests::修飾キー単独では確定表示状態が無効にならない" -- --exact` | 1 passed | ✓ PASS |
| Rust unit suite, full | `cargo test` (in `libsekka/`) | 319 passed + 19 passed + 0 doctest | ✓ PASS (matches claimed baseline exactly) |
| Dict-error notification suite incl. new CR-01 regression test | `pytest e2e/test_dict_error_notification.py -v` | 6 passed | ✓ PASS |
| Addon registration / candidate UI / config-path / config-trigger | `pytest e2e/test_addon_registration.py e2e/test_candidate_ui.py e2e/test_config_dictionary_path.py e2e/test_config_trigger_key.py -q` | 19 passed | ✓ PASS |
| OnDemand + startup-time diff (SC-006) | `pytest e2e/test_startup_timing.py -v -s` | 3 passed; diff = **-0.003ms** | ✓ PASS |
| Full e2e suite (run once, per constraint) | `pytest e2e/ -q` | 116 passed, 1 xfailed | ✓ PASS (matches claimed baseline exactly; xfail is the pre-existing accepted Phase 03.1 strict xfail, confirmed still `x`, not `X`) |
| No debt markers introduced | `grep -nE "TBD\|FIXME\|XXX\|TODO\|HACK\|PLACEHOLDER"` on the 4 files this pass touched | no output | ✓ PASS |
| No stray uncommitted changes outside `.claude/` scaffolding | `git status --short` / `git diff --stat d65a4c6..HEAD` | only the 3 review-report docs + `sekka.cpp`/`sekka.h`/`test_dict_error_notification.py`/`libsekka-capi.md` changed | ✓ PASS |

### Requirements Coverage

| Requirement | Source Plan(s) | Description | Status | Evidence |
|-------------|-----------------|--------------|--------|----------|
| FR-004 | 05-02, 05-06 | 辞書ファイルパスの設定をfcitx5設定フレームワーク経由で提供 | ✓ SATISFIED | `setConfig`/`getConfig` + `test_config_dictionary_path.py` (4/4, unaffected by this pass) |
| FR-006 | 05-03, 05-06 | fcitx5標準API経由のUI表示 | ✓ SATISFIED | `sekkacandidatelist.*` + `test_candidate_ui.py` (4/4) + Wayland UAT |
| FR-007 | 05-01, 05-06 | トリガーキーの変更可能性 | ✓ SATISFIED | `checkKeyList` + `sekka_context_trigger` + `test_config_trigger_key.py` (6/6) |
| FR-008 | 05-02, 05-04, 05-06 | fcitx5モジュールとして正しく登録 | ✓ SATISFIED (D-Bus layer); GUI layer — see human verification | `.conf.in` files + `test_addon_registration.py` (5/5) |
| FR-009 | 05-05, 05-06 | 辞書ロードエラーの通知機構での伝達 | ✓ SATISFIED | `notifyDictionaryError` per-domain dedup + `test_dict_error_notification.py` (6/6, now including the CR-01 regression test) |

`.planning/REQUIREMENTS.md` (lines 20, 33-36, 68, 75-78) Status column for all five IDs remains
`Pending` and is byte-identical to the pre-phase commit `64fe8fe` — confirmed by direct read, not
assumed. This is deliberate: the project's documented history (four recorded recurrences of
`phase.complete` erroneously writing these back to `Complete`) means the only durable defense is
detection-and-revert by the orchestrator around `phase.complete`, not withholding a `requirements:`
declaration from PLAN frontmatter (already tried and shown not to work). This verifier did **not**
edit REQUIREMENTS.md. No orphaned requirements: every ID the ROADMAP maps to Phase 5
(FR-004/006/007/008/009) is declared in at least one plan's frontmatter (05-01 through 05-06), and
no plan declares an ID absent from the ROADMAP's Phase 5 mapping.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| `fcitx5-sekka/test/candidate_list_test.cpp` | 67-97 | IN-01: click-select tests never exercise a callback that destroys/replaces the candidate list, the exact scenario `selectAt()`'s safety comments are designed around | ℹ️ Info | Carried forward across 3 reviews, judged sound by code reasoning but unprotected by regression test; ruled non-blocking for criterion 6 (see Judgement Call above). Recommended follow-up, not required: add an ASan/UBSan-run test where the callback destroys/replaces the list. |

No `TBD`/`FIXME`/`XXX`/`TODO`/`HACK`/`PLACEHOLDER` markers found in any file this pass touched
(`sekka.cpp`, `sekka.h`, `test_dict_error_notification.py`, `libsekka-capi.md`). No stub patterns
found. No critical or warning findings remain — both WR-01/WR-02/WR-03 and the WR-02-fix's own
CR-01 regression are confirmed fixed by direct code reading, not by trusting the review's or
fix report's narration.

### Human Verification Required

1. **fcitx5-configtool GUI display and switch**
   - **Test:** Launch the real `fcitx5-configtool` (or the KCM equivalent) against a running fcitx5 instance with sekka's `.conf` files installed. Open the input-method selection screen.
   - **Expected:** Sekka appears in the available/current input-method list, can be added, and switching to it lets you type Japanese; the gear/configure icon opens a settings dialog.
   - **Why human:** No plan in this phase (05-01 through 05-06, including the two subsequent fix iterations) ever launched `fcitx5-configtool` itself — only the D-Bus surface it consumes (`AvailableInputMethods`, `GetAddonsV2`, `GetConfig` on both URIs) was exercised. That surface is architecturally the only channel configtool has to build this screen, but the actual rendering, click flow, and icon/theme presentation are not visible from code or D-Bus traces. Unchanged from the previous verification pass — nothing in this pass's fix scope touched addon registration or configtool.

## Gaps Summary

No gaps remain. The single blocking gap from the previous verification — success criterion 6
("検証で発見した不具合はすべて修正され") — is now satisfied: `05-REVIEW.md` reads 0 critical / 0
warning after two fix iterations, and this verifier independently confirmed, by reading the
current source rather than trusting the review's narration, that (a) the per-domain dedup fields
exist and are used correctly across all 6 `notifyDictionaryError()` call sites, (b) both
`reloadDictionaries()` lambdas null-check `propertyFor()`, and (c) the contract doc's Selecting-state
table no longer misattributes trigger-routed Ctrl-J behavior. The regression (CR-01) that iteration
1's own fix introduced was caught, fixed, and its regression test's discriminating power was
empirically demonstrated rather than merely asserted. Criteria 1-5 were independently
re-established (not inherited) in this same pass: full re-runs of the C++ (31/31), Rust (319+19),
and E2E (116 passed + 1 accepted xfail) suites all match the claimed baselines exactly, plus
targeted re-runs of every phase-5-specific test file.

The phase is not marked `passed` for two reasons, both carried forward honestly rather than
resolved by fiat:

1. **Criterion 1's literal GUI claim** ("`fcitx5-configtool`の入力メソッド選択画面にSekkaが表示され")
   has never had `fcitx5-configtool` itself launched against it in any plan across the whole phase.
   The underlying D-Bus mechanism is thoroughly and independently verified, which is strong
   circumstantial evidence, but the GUI-level claim itself remains unobserved. This routes to
   human verification, not a fail, since the only channel configtool has to build that screen is
   fully exercised.
2. **IN-01** (a missing regression test for a currently-correct safety property in
   `sekkacandidatelist.cpp`) remains open, carried across three review iterations and out of the
   fix scope both times a fix ran. This verifier's judgement (argued explicitly above) is that it
   is not a "不具合" criterion 6 requires closed, since the underlying code was verified sound and
   the finding is advisory, not a report of a malfunction — but this is a judgement call, not a
   fact, and is surfaced rather than silently dropped so a human can override it if they weigh it
   differently.

Two honesty caveats from `05-06-SUMMARY.md`'s human Wayland UAT are preserved, not upgraded, by
this pass: candidate-window paging (>10 candidates) was not observed (mini-dict yields only 7
candidates), and the dictionary-error notification's real-desktop rendering was verified by replay
of 05-05's exact `Notify` arguments rather than by fcitx5 itself emitting that notification on the
real session bus during the UAT.

---

_Verified: 2026-09-26T16:30:00Z_
_Verifier: Claude (gsd-verifier)_
