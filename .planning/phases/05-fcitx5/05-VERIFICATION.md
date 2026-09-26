---
phase: 05-fcitx5
verified: 2026-09-26T06:42:58Z
status: gaps_found
score: 5/6 must-haves verified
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
covered_digest: "v1:sha256:71f65a644ca7345582c234ee757fd1669f91588289a4a3b08bfc182e8585655f"
behavior_unverified: 0
overrides_applied: 0
gaps:
  - truth: "検証で発見した不具合はすべて修正され、上記1〜5が再検証済みである（成功基準6）"
    status: failed
    reason: >
      05-REVIEW.md (committed at d65a4c6, the branch's HEAD) reports status
      issues_found with 3 warnings, 0 critical, 1 info. No commit after
      d65a4c6 exists on this branch, and none of the three warnings' fixes
      are present in the current code — independently confirmed by reading
      the flagged lines. Success criterion 6 requires ALL discovered defects
      to be fixed and 1-5 re-verified; this has not happened.
    artifacts:
      - path: "fcitx5-sekka/src/sekka.cpp"
        issue: >
          WR-02: notifyDictionaryError()'s dedup key (lastNotifiedDictError_)
          is set on every notification send but never cleared on a
          subsequent successful dictionary load, so a failure that recurs
          after an intervening fix is silently swallowed. Confirmed still
          present: sekka.cpp:369-384 has no `.clear()` call anywhere in the
          success paths of openDictionaries()/reloadDictionaries().
      - path: "fcitx5-sekka/src/sekka.cpp"
        issue: >
          WR-03: the two icManager.foreach lambdas in reloadDictionaries()
          (sekka.cpp:342-353) dereference `ic->propertyFor(&factory_)`
          without the null-check every other call site in this file uses.
          Confirmed still present verbatim.
      - path: "specs/001-fcitx5-sekka-impl/contracts/libsekka-capi.md"
        issue: >
          WR-01: the "キーイベント処理" section (lines ~72-90) still
          describes Ctrl-J's three state-dependent meanings as if
          sekka_context_process_key_event itself special-cases the literal
          keysym, which is no longer true post-D-108/D-110 (only the
          separately-documented sekka_context_trigger() carries that
          behavior now). Confirmed still present verbatim; only the
          "設定" section (a different section) was updated by 05-06.
    missing:
      - "Fix or explicitly accept (via VERIFICATION.md override) WR-02's notification-dedup gap in fcitx5-sekka/src/sekka.cpp."
      - "Fix or explicitly accept WR-03's missing null-check in SekkaEngine::reloadDictionaries()."
      - "Fix or explicitly accept WR-01's stale キーイベント処理 section in specs/001-fcitx5-sekka-impl/contracts/libsekka-capi.md."
      - "Re-verify success criteria 1-5 once the above are resolved (or overridden), per the literal wording of success criterion 6."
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
---

# Phase 5: fcitx5統合・設定検証 Verification Report

**Phase Goal:** Sekkaがfcitx5の入力メソッドとして正しく登録・表示され、設定画面から辞書パスとトリガーキーを変更でき、標準UIと一貫した操作感で起動を遅延させない
**Verified:** 2026-09-26T06:42:58Z
**Status:** gaps_found
**Re-verification:** No — initial verification

## Goal Achievement

### Observable Truths (ROADMAP.md §Phase 5 Success Criteria)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | `fcitx5-configtool`の入力メソッド選択画面にSekkaが表示され、追加・切り替えができる（FR-008） | ? UNCERTAIN (needs human) | D-Bus registration surface fully verified programmatically and independently re-run: `e2e/test_addon_registration.py` (5/5 tests pass) confirms `AvailableInputMethods()`'s `sekka` row has `Configurable=True` (was `False`), icon field is no longer the nonexistent `fcitx-sekka` (`sekka.conf.in` has no `Icon=` line at all), `GetAddonsV2()`'s `sekka` row carries a `core` dependency, and both `fcitx://config/im/sekka` and `fcitx://config/addon/sekka` return identical option sets. This is the *entire* D-Bus surface configtool consumes to build its list — but no plan actually launched `fcitx5-configtool` itself, so the GUI-level claim ("表示され、追加・切り替えができる") is unverified. See Human Verification. |
| 2 | 候補ウィンドウ・プリエディットがfcitx5標準API（InputContext、CandidateList）を通じてUI表示され、デスクトップテーマに従い、他入力メソッドと同じ操作感（FR-006, SC-005） | ✓ VERIFIED | Code: `sekkacandidatelist.h/.cpp` implements `CandidateList`/`CursorMovableCandidateList`/`PageableCandidateList` with empty labels (`Text("")`) and `layoutHint() → CandidateLayoutHint::Vertical`; `sekka.cpp:148-189` wires it via `ic_.inputPanel().setCandidateList()`/`setClientPreedit()`/`updatePreedit()` — no Sekka-specific channel. Automated: `e2e/test_candidate_ui.py` (4/4, independently re-run) confirms preedit/candidates arrive only via `UpdateFormattedPreedit`/`UpdateClientSideUI`/`CommitString`, labels are all `""`, layoutHint is `1` (Vertical), and number keys during reselect commit-and-insert rather than number-select. Unit: `ctest -R SelectCommitsTheClickedCandidateNotTheFirst` passes (absolute-index click-confirm, independently re-run). Human: `05-06-SUMMARY.md` records a real-Wayland visual UAT (theme-following, empty labels, selection highlight, consistent feel) that passed with the 2nd candidate's mouse-click confirming `幹事` (not `漢字`) — the shared_ptr-lifetime backstop this depended on was exercised for real and held. Candidate-window *paging* (>10 items) was honestly recorded as unobserved (mini-dict yields only 7) — this is pre-existing, unchanged behavior, not a new claim, and the plan's own acceptance criteria only required the observation to be *recorded*, not made. |
| 3 | 設定画面から辞書パス・トリガーキーを変更でき、再起動なしに反映（変換挙動が変わるところまで）（FR-004, FR-007, SC-004, D-106） | ✓ VERIFIED | Code: `SekkaEngine::setConfig()` (`sekka.cpp:293-301`) loads into `config_` and calls the existing `reloadConfig()`→`reloadDictionaries()` path (commits pending input via `reset(true)` before swapping, per D-15). Trigger-key matching (`sekka.cpp:95-107`) uses `Key::checkKeyList` against `config().triggerKey.value()` (normalized on both sides) before falling through to `sekka_context_process_key_event`. Automated, independently re-run: `e2e/test_config_dictionary_path.py` (4/4 — GetConfig/SetConfig round-trip, new dictionary's word appears in candidates, in-flight word committed before swap, writable-path rejection doesn't block input) and `e2e/test_config_trigger_key.py` (6/6 — new trigger converts / old Ctrl-J doesn't / next-candidate follows the new key / a plain-buffer key like `space` still triggers / empty KeyList never triggers / duplicate-or-reordered KeyList entries behave identically). Rust: `cargo test capi::tests::修飾キー単独では確定表示状態が無効にならない` passes (trigger state machine). `FuzzyThreshold` confirmed removed from `sekkaconfig.h`; `fuzzy.rs`'s `FuzzySearchConfig::default().threshold == 0.94` confirmed retained. |
| 4 | Sekkaの起動時間がfcitx5全体の起動を遅延させない（sekka有効/無効の中央値差で判定）（SC-006, D-118/D-119） | ✓ VERIFIED | Independently re-run `e2e/test_startup_timing.py` (3/3): direct `/proc/<pid>/maps` observation confirms `sekka.so` and the dictionary are absent immediately after `org.fcitx.Fcitx5` claims its name and present after the first `FocusIn` (`OnDemand=True` proven, not asserted); the sekka-enabled vs. sekka-disabled median name-claim time differs by **0.021ms** (threshold is ≤10ms) over 5 samples each side, measured at 1ms-poll granularity — reproduces the plan-phase measurement (~6.8-7ms both groups) almost exactly. First-activation mmap cost (0.316ms) and RSS breakdown (27184kB, file-backed 11488kB / anonymous 15696kB) are recorded, not gated (per D-119: no absolute threshold). |
| 5 | 辞書ロード失敗をfcitx5のnotificationsアドオンでユーザーに伝達（FR-009, D-105） | ✓ VERIFIED | Code: `SekkaEngine::notifyDictionaryError()` (`sekka.cpp:369-384`) is null-safe against a missing `notifications` optional dependency (`sekka.h:202` `FCITX_ADDON_DEPENDENCY_LOADER`), calls `INotifications::sendNotification` with only the dictionary path and failure-kind string (no reading/word/candidate text), and is reached from all three `D-64` dict-error kinds, the writable-path refusal, and user-dictionary load failure. `sekka-addon.conf.in.in` declares `[Addon/OptionalDependencies] 0=notifications`. Automated, independently re-run: `e2e/test_dict_error_notification.py` (4/4 — missing-master-dict fires `Notify` with path+"見つかりません"/dialog-error icon; writable-path-rejection also notifies; notification body never contains typed romaji/kana/candidates; input keeps working with no notification daemon present). Human: `05-06-SUMMARY.md` documents a real-desktop notification render, honestly caveated as a **replay** of 05-05's byte-identical `Notify` arguments sent directly to the real session bus (fcitx5 itself did not emit that particular notification on the real bus in this UAT) — content-level verification is equivalent, trigger-path verification for the real bus is not claimed and the SUMMARY does not claim it is. |
| 6 | 検証で発見した不具合はすべて修正され、上記1〜5が再検証済みである | ✗ FAILED | `05-REVIEW.md` (committed, HEAD of branch) reports `status: issues_found`, 0 critical / 3 warning / 1 info. Independently confirmed all three warnings are **still present, unfixed**, in the current code (no commit exists after the review): WR-02's notification-dedup bug (`lastNotifiedDictError_` never cleared on a successful reload, so a failure recurring after an intervening fix is silently suppressed), WR-03's missing null-check in `reloadDictionaries()`'s two `icManager.foreach` lambdas, and WR-01's stale "キーイベント処理" section in the C ABI contract doc. See Gaps Summary. |

**Score:** 5/6 truths verified (0 present, behavior-unverified)

### Decision Coverage

`gsd_run query check.decision-coverage-verify` against `05-CONTEXT.md`: **17/17 trackable decisions honored** by shipped artifacts. No warnings.

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `libsekka/src/capi.rs` | `sekka_context_trigger()` present, old setter stubs gone | ✓ VERIFIED | Function defined at line 976; `sekka_context_set_trigger_key`/`sekka_context_set_fuzzy_threshold` grep for zero hits anywhere in the tree |
| `fcitx5-sekka/src/sekka.h` | `getConfig()`/`setConfig()` overrides, notifications loader | ✓ VERIFIED | Lines 148/154/202 |
| `fcitx5-sekka/src/sekka.cpp` | `setConfig()`, `checkKeyList` trigger branch, `notifyDictionaryError()` | ✓ VERIFIED | Lines 95-107, 293-301, 369-384 |
| `fcitx5-sekka/src/sekkaconfig.h` | `DictionaryPath`/`UserDictionaryPath`/`TriggerKey` only, no `FuzzyThreshold` | ✓ VERIFIED | Full file read; 3 options only |
| `fcitx5-sekka/src/sekkacandidatelist.h/.cpp` | Empty labels, absolute-index `selectAt()` | ✓ VERIFIED | `label()` returns `Text("")`; `selectAt(absoluteIndex)` calls `sekka_context_select_candidate(ctx_, absoluteIndex)` then `sekka_context_confirm_candidate` |
| `fcitx5-sekka/src/sekka.conf.in` | `Configurable=True`, no nonexistent icon | ✓ VERIFIED | Full file read; no `Icon=` line |
| `fcitx5-sekka/src/sekka-addon.conf.in.in` | `[Addon/Dependencies] core`, `[Addon/OptionalDependencies] notifications` | ✓ VERIFIED | Full file read |
| `fcitx5-sekka/CMakeLists.txt` | No stale `dictionary_list.in` install rule; notifications `find_package` | ✓ VERIFIED | `fcitx5-sekka/data/dictionary_list.in` no longer exists on disk; `find_package(Fcitx5ModuleNotifications REQUIRED)` present |
| `e2e/test_*.py` (6 files) | FR-004/006/007/008/009 E2E coverage | ✓ VERIFIED | All 6 files exist; 23/23 tests independently re-run and pass |
| `e2e/conftest.py` | `enable_addons` parameter on `fcitx5_launcher`/`sekka_session_factory` | ✓ VERIFIED | Lines 729, 913; default unchanged (`sekka`,`keyboard`,`dbus`,`dbusfrontend`) |
| `.planning/ROADMAP.md` | FR-009 in Phase 5 Requirements row + success criterion 5 | ✓ VERIFIED | `**Requirements**: FR-004, FR-006, FR-007, FR-008, FR-009`; criterion 5 present |
| `.planning/REQUIREMENTS.md` | "Note on FR-009" rewritten as history, ban lifted, recurrence record kept | ✓ VERIFIED | Lines 92-110 |
| `.planning/codebase/CONCERNS.md` | Configuration APIs item marked resolved | ✓ VERIFIED | Line 30 "解消済み" |
| `libsekka/src/context.rs` | `merge_candidate` doc comment on `learn_pair` first-wins rule | ✓ VERIFIED | Lines 74-77 |
| `specs/.../libsekka-capi.md` §設定 | Documents `sekka_context_trigger()`, not the deleted setters | ✓ VERIFIED (partially stale elsewhere — see WR-01) | Line 298 |

### Key Link Verification

| From | To | Via | Status |
|------|-----|-----|--------|
| `sekka.cpp::keyEvent` | `capi.rs::sekka_context_trigger` | `key.normalize().checkKeyList(normalizedTriggerKeys)` gate | ✓ WIRED |
| `sekka.cpp::setConfig` | `sekka.cpp::reloadConfig`/`reloadDictionaries` | direct call chain | ✓ WIRED |
| `sekka.cpp::updatePreedit` | `sekkacandidatelist.cpp::SekkaCandidateList` | `make_unique<SekkaCandidateList>(ctx_, callback)` | ✓ WIRED |
| `sekkacandidatelist.cpp::selectAt` | `capi.rs::sekka_context_select_candidate`/`confirm_candidate` | direct FFI call, absolute index | ✓ WIRED |
| `sekka.cpp::openDictionaries` (all failure branches) | `sekka.cpp::notifyDictionaryError` | direct call, null-safe on `notifications()` | ✓ WIRED |
| `e2e/test_*.py` | `e2e/conftest.py`/`e2e/dbus_helpers.py` | shared fixtures, no per-test D-Bus reimplementation | ✓ WIRED |
| `.planning/ROADMAP.md` | `.planning/REQUIREMENTS.md` | FR-009 added to both Requirements row and Note-on-FR-009 unban | ✓ WIRED |

### Behavioral Spot-Checks (independently re-run by this verifier, not sourced from SUMMARY claims)

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Trigger-key state machine (D-109/D-110) | `cargo test --lib capi::tests::修飾キー単独では確定表示状態が無効にならない -- --exact` | 1 passed | ✓ PASS |
| Click-confirm uses absolute index, not page index (D-116) | `ctest -R SelectCommitsTheClickedCandidateNotTheFirst` | 1 passed | ✓ PASS |
| OnDemand + startup-time diff (SC-006) | `pytest e2e/test_startup_timing.py -v -s` | 3 passed; diff=0.021ms | ✓ PASS |
| Config trigger-key / dictionary-path / addon-registration / candidate-UI / dict-error-notification | `pytest e2e/test_config_trigger_key.py test_config_dictionary_path.py test_addon_registration.py test_candidate_ui.py test_dict_error_notification.py -v` | 23 passed | ✓ PASS |
| Full pytest collection matches suite-run claim | `pytest --collect-only -q` | 115 collected (114 pass + 1 known xfail claimed) | ✓ PASS (consistent) |

### Requirements Coverage

| Requirement | Source Plan(s) | Description | Status | Evidence |
|-------------|-----------------|--------------|--------|----------|
| FR-004 | 05-02, 05-06 | 辞書ファイルパスの設定をfcitx5設定フレームワーク経由で提供 | ✓ SATISFIED | `setConfig`/`getConfig` + `test_config_dictionary_path.py` |
| FR-006 | 05-03, 05-06 | fcitx5標準API経由のUI表示 | ✓ SATISFIED | `sekkacandidatelist.*` + `test_candidate_ui.py` + Wayland UAT |
| FR-007 | 05-01, 05-06 | トリガーキーの変更可能性 | ✓ SATISFIED | `checkKeyList` + `sekka_context_trigger` + `test_config_trigger_key.py` |
| FR-008 | 05-02, 05-04, 05-06 | fcitx5モジュールとして正しく登録 | ✓ SATISFIED (D-Bus layer); GUI layer — see human verification | `.conf.in` files + `test_addon_registration.py` |
| FR-009 | 05-05, 05-06 | 辞書ロードエラーの通知機構での伝達 | ✓ SATISFIED | `notifyDictionaryError` + `test_dict_error_notification.py` |

`.planning/REQUIREMENTS.md` Status column for all five IDs remains `Pending` — this is confirmed intentional and byte-identical to the phase-start commit (`64fe8fe`); no plan invoked `requirements.mark-complete`, per the documented history of erroneous write-backs (REQUIREMENTS.md "Note on FR-009" and its 4 recurrence records). This verifier did **not** edit REQUIREMENTS.md. No orphaned requirements: every ID the ROADMAP maps to Phase 5 (FR-004/006/007/008/009) is declared in at least one plan's frontmatter, and no plan declares an ID absent from the ROADMAP's Phase 5 mapping.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| `fcitx5-sekka/src/sekka.cpp` | 369-384 | Notification dedup never resets on successful reload (WR-02) | 🛑 Blocker | A real, recurring dict-load failure after an intervening fix is silently un-notified — contradicts FR-009's intent |
| `fcitx5-sekka/src/sekka.cpp` | 342-353 | Missing null-check on `propertyFor()` in `reloadDictionaries()`, inconsistent with every other call site in the file (WR-03) | ⚠️ Warning | Currently unreachable (factory never returns null) but a latent crash-the-whole-daemon risk on every settings save |
| `specs/001-fcitx5-sekka-impl/contracts/libsekka-capi.md` | ~72-90 | Stale "キーイベント処理" section describes removed literal-Ctrl-J special case (WR-01) | ⚠️ Warning | Public C ABI contract doc is factually wrong for any integrator other than fcitx5-sekka itself |

No `TBD`/`FIXME`/`XXX`/`TODO`/`HACK`/`PLACEHOLDER` markers found in any of the 24 files this phase touched. No stub patterns (`return null`/hardcoded empty data flowing to render) found.

### Human Verification Required

1. **fcitx5-configtool GUI display and switch**
   - **Test:** Launch the real `fcitx5-configtool` (or the KCM equivalent) against a running fcitx5 instance with sekka's `.conf` files installed. Open the input-method selection screen.
   - **Expected:** Sekka appears in the available/current input-method list, can be added, and switching to it lets you type Japanese; the gear/configure icon opens a settings dialog.
   - **Why human:** No plan in this phase launched `fcitx5-configtool` itself — only the D-Bus surface it consumes (`AvailableInputMethods`, `GetAddonsV2`, `GetConfig` on both URIs) was exercised. That surface is architecturally the *only* channel configtool has to build this screen (strong circumstantial evidence the GUI will work), but the actual rendering, click flow, and icon/theme presentation are not visible from code or D-Bus traces.

## Gaps Summary

Five of the six ROADMAP success criteria for Phase 5 are solidly implemented and verified — independently re-run automated tests (23 Phase-5-specific E2E tests + 1 Rust unit test + 1 C++ unit test + full 115-test E2E collection consistency check) all pass, and the two truths carrying a documented human-verification component (candidate UI theming/feel, and dictionary-error notification rendering) were genuinely walked through on a real Wayland session per `05-06-SUMMARY.md`, with their few remaining honesty caveats (paging unobserved, notification triggered via byte-identical replay rather than a live fcitx5-detected failure) explicitly and non-deceptively recorded rather than glossed over.

The blocking gap is success criterion 6 itself: **"検証で発見した不具合はすべて修正され、上記1〜5が再検証済みである."** The phase's own code-review step (`05-REVIEW.md`, committed as the branch's current HEAD) found three real issues — a notification-suppression bug (WR-02), a defensive-coding gap that could crash the whole fcitx5 daemon under a currently-unreached but plausible future condition (WR-03), and a factually incorrect section of the public C ABI contract documentation (WR-01) — and none of the three has a corresponding fix commit. `05-REVIEW.md`'s own frontmatter status is `issues_found`, not `resolved`. This is not a matter of interpretation: the criterion is explicit that *all* discovered defects must be fixed, and this verifier independently re-read every flagged line and confirmed each issue is still present in the code exactly as described.

This does not mean criteria 1-5 are false — they hold, and are itemized above with independently-reproduced evidence. It means the phase cannot honestly be marked `passed` while its own review sits at `issues_found` with zero follow-up commits. The separate, smaller gap — SC1's literal "fcitx5-configtool画面に表示" claim never having had `fcitx5-configtool` itself run against it — is recorded as a human-verification item rather than a hard fail, since the underlying D-Bus mechanism configtool depends on is fully and independently verified.

**Suggested path to close:** either (a) land a small follow-up plan that fixes WR-01/WR-02/WR-03 and re-confirms criteria 1-5 still hold (the fixes are narrow — a `.clear()` call, a null-check, and a doc-section rewrite — none touch the verified behavior), or (b) if the team judges these three specific warnings acceptable to ship with, add explicit `overrides:` entries to this VERIFICATION.md's frontmatter naming each one and the reasoning, and re-run verification.

---

_Verified: 2026-09-26T06:42:58Z_
_Verifier: Claude (gsd-verifier)_
