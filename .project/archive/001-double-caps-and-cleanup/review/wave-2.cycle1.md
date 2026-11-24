# Review — wave 2, cycle 1

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 2

Inspection mode: reconstructed product. Review sidecar at 7f807ae2c786040ae64cfc7fc8a405e524b1646f (bound branch gsd-path/M001). Identities checked: `c9cfe7a^` = 93c5a47e5a5d54abc0a3aaefef6ad86f3270dca8 = T004 `base`; `73c8844^` = b6522dbb7d177fcfb58b78f68a789f49ad09baed = T005 `base`. Between each landing and 7f807ae only `.project/build/verify-ledger.jsonl` changed (`git diff c9cfe7a b6522db --stat`, `git diff 73c8844 7f807ae --stat`), so the sidecar's product files equal the landed blobs. Verify evidence: orchestrator Verify Log entries and receipts `.git/gsd-path/dispatch/gsd-path-M001/T004/manual-2026-11-24T161536+0000/verify.json` and `.../T005/manual-2026-11-24T161959+0000/verify.json` (both `exit_code = 0`, `regressions = []`, run in verify sidecars at the recorded bases). No Verify was re-run by this reviewer.

## T004 — 空候補の分岐で保留中の / が確定に入る挙動を単体テストで固定し、GUIDE-05 に最大値の assert を足して project Verify を通す: pass

- ✅ T004/AC1 — `libsekka/src/context.rs:2272` `#[test] fn empty_candidates_branch_keeps_the_held_slash_in_committed_output` inside `mod tests`; it sets `romaji_buffer = "kanji"`, empty candidates, calls `stage_built_candidates(true, String::new())` and asserts `poll_output() == Some("/kanji")` by equality, plus `last_commit` None, empty preedit/buffer, `candidate_index == -1`, state Input. The refactor (diff `c9cfe7a`, context.rs:1316-1372) moves the second half of `convert_and_stage` verbatim into a private `fn stage_built_candidates(&mut self, held_slash: bool, reading: String)` (no `pub`, no capi change; `git show c9cfe7a --stat` touches only context.rs among libsekka files): same order of `self.candidates = candidates`, `mem::take` of the buffer, `raw_romaji.insert(0, '/')` before the branch, identical empty/non-empty branches and cleanup; `convert_and_stage` still returns `true` after the call and its early returns are untouched. Red-on-removal proof recorded in the Log (removing `raw_romaji.insert(0, '/')` gives `left: Some("kanji") right: Some("/kanji")` FAILED); the equality assert on `"/kanji"` makes that structurally necessary. Receipt stdout: `test context::tests::empty_candidates_branch_keeps_the_held_slash_in_committed_output ... ok`, `test result: ok. 460 passed; 0 failed; 1 ignored`.
- ✅ T004/AC2 — `e2e/test_realtime_guide.py:812-815` adds `assert max_ms < LATENCY_BUDGET_MS, (…)` inside the existing `for label, median_ms, max_ms in …` loop, strict `<` (E7: exactly 100ms fails). Docstring (:741-742) and loop comment (:806-807) now say pass/fail uses both median and max. Diff shows no change to `LATENCY_BUDGET_MS = 100.0`, `GUIDE05_ROUNDS`, `GUIDE05_WARMUP`, markers or the measurement steps; the median assert is kept unchanged. Receipt: `test_realtime_guide.py ................` all passed.
- ✅ T004/AC3 — Receipt (exit 0, `SEKKA_E2E_REQUIRE_FULLDICT=1` in the task Verify): cargo test all targets `ok` (460/21/14/3/18/1 passed, 1 ignored), clippy `-D warnings` and `fmt --check` completed (command chained with `&&`, exit 0), `100% tests passed, 0 tests failed out of 85` (ctest), pytest `239 passed, 1 xfailed`, the single XFAIL being the strict `test_fuzzy_search.py::test_脱落_Henkaでは変換が上位5件に含まれる`; no SKIPPED in the summary.
- ✅ T004/AC4 — N3: the only test edits are an added assert and an added unit test; no expected value, marker, xfail or skip was removed or weakened (diff `c9cfe7a` on both files contains only additions plus docstring/comment rewording).
- ✅ T004/IF1 — consumed, not changed: `e2e/conftest.py` is not in the diff; `_skip_or_fail_without_fulldict` (conftest.py:337) is used by `fulldict_db` (:523/:535) and `cmake_master_dict` (:585), and the receipt shows the fulldict tests ran (no SKIPPED) under `SEKKA_E2E_REQUIRE_FULLDICT=1`.

Warnings (non-blocking):
- The receipt stderr/Log tail ends at clippy's `Finished` line because cargo writes to stderr; the pytest and ctest summaries are in the receipt stdout. Not a defect.
- The comment above `build_candidate_list` in `convert_and_stage` ("kept only for the non-empty-candidates branch below") now refers to code that sits in `stage_built_candidates`. It is still accurate, and the new method's doc comment explains the split.

Contract violations (blocking):
- none — changed paths are `libsekka/src/context.rs`, `e2e/test_realtime_guide.py` and the task file. In the task file, only `status`/`agent`/`base` changed and Log lines were appended.

## T005 — 隔離 fcitx5 で RSS を測るテストを入れ、その実測と裁定どおりに憲章のコメント言語・unsafe・RSS を書き直す: pass

- ✅ T005/AC1 — `e2e/test_rss_budget.py` (new, Japanese) prints `[RSS]` lines with VmRSS・VmHWM・RssAnon・RssFile (`_read_status`) and a smaps breakdown libsekka.so・sekka.so・辞書 (`_read_mappings`, Rss only, no Private_Dirty) for Sekka無し/FocusIn後 and Sekka+フル辞書 FocusIn後・最初のCtrl-J後・20語x3周後（定常）, plus the steady-state difference line. Markers: `test_Sekkaとフル辞書…` carries `e2e`・`fulldict`・`record_only`; the baseline test carries `e2e`・`record_only` (it uses `mini_dict_db` and no full dictionary). Orchestrator receipt stdout (`SEKKA_E2E_REQUIRE_FULLDICT=1`, `-s`): all five `[RSS]` points printed, e.g. `[RSS] 差（定常のVmRSS − Sekka無しのVmRSS）= 61508kB − 21432kB = 40076kB（40.1MB）`, `2 passed in 18.46s`, no skip.
- ✅ T005/AC2 — N11: the test only reads `/proc/{session.proc.pid}` of the fcitx5 started by `sekka_session_factory` (conftest isolation: own dbus-daemon, isolated HOME/XDG_* checked at conftest.py:113-128, DISPLAY/WAYLAND_DISPLAY unset). `grep` finds `dbus-run-session`/`.config/fcitx5` only in the docstring that forbids them, and no `pgrep`. The test writes no files.
- ✅ T005/AC3 — (a) constitution.md:39-41: documents, `e2e/` tests and comments, and monorepo commit messages are Japanese; comments inside the public subtrees (`libsekka/`・`fcitx5-sekka/`) are English. The old sentence 「コード内のコメント、およびコミットメッセージは日本語で作成しなければならない」 is gone (also gated by the Verify `! grep -qF`). (b) constitution.md:91-94 names `libsekka/src/dictionary/immutable_dict.rs`'s `Mmap::map` as the sole exception, on condition of a preceding `// SAFETY:` comment; that comment exists at immutable_dict.rs:49-62, directly before `unsafe { Mmap::map(&file) }` at :63. (c) constitution.md:179-190: the limit is 45MB for the Sekka increment, with metric (VmRSS difference with and without Sekka, isolated fcitx5), measurement point (full dictionary steady state after 20 words x 3 rounds), baseline (`enable_addons=("keyboard","dbus","dbusfrontend")`, after FocusIn), breakdown (anon + code ~7MB, dictionary mmap ~33MB, reclaimable file-backed) and test `e2e/test_rss_budget.py`. Task Log records three runs of `[RSS]` lines (40576 / 40792 / 40496 kB) and the calculation max 40.8MB → 5MB round-up → 45MB (>20MB, so rewritten). The orchestrator's authoritative run on the landed content gives 40.1MB, which also rounds up to 45MB. D2 (b) metric honored; DOCS-AUDIT User rulings rows 21, 22 and the comment-language row (all assigned T005) satisfied. Version 4.0.0 → 5.0.0, Last Amended 2026-11-25.
- ✅ T005/AC4 — `git show 73c8844 -- .specify/memory/constitution.md`: hunks only in the sync-impact header (allowed), the basic-policy language paragraph, the principle I `unsafe` bullet, the principle IV memory bullet and the Version/Last Amended footer line that follows from the bump. Project structure, FFI rules, workflow and quality-gate sections are untouched. `libsekka/` does not appear in the commit (`immutable_dict.rs` unchanged).
- ✅ T005/IF1 — consumed, not changed: `fulldict_db` comes from conftest (not in the diff) and ran without skip under `SEKKA_E2E_REQUIRE_FULLDICT=1` (`2 passed`).
- ✅ Post-Verify constitution edit — the coder's own Verify preceded its last RSS-note edit, but the orchestrator Verify receipt `T005/manual-2026-11-24T161959+0000/verify.json` (base b6522db, sidecar task-t005-verify, exit 0) ran the full Verify, including all seven constitution/immutable_dict `grep` gates, against the landed content. The landed text (blob equal to 73c8844) is what this review judged.

Warnings (non-blocking):
- `test_Sekkaとフル辞書…` depends on module state written by the earlier baseline test (`_baseline`). If pytest selects `-m fulldict` alone, the baseline test is deselected and the second test fails its `"VmRSS" in _baseline` assert. Its own message tells the reader to run the file on its own, and the Verify/project Verify run everything in definition order, so no criterion is defeated. Possible later hardening: measure the baseline inside the same test, or skip with an explicit reason.
- The constitution cites "2026-11-25の実測は差40.5〜40.8MB（3回）". The orchestrator run measured 40.1MB, just outside that stated range, but well under the 45MB limit. This is informational only.

Contract violations (blocking):
- none — changed paths are `e2e/test_rss_budget.py`, `.specify/memory/constitution.md` and the task file. In the task file, only `status`/`agent`/`base` changed and Log lines were appended.

## Intent coverage

### SC6 — 文書の修正（DOCS-AUDIT の fix-doc 裁定）が反映されている: README（日英、両サブツリー該当分）のビルド手順が開始ディレクトリを明示し cwd が一貫している／libsekka README（日英）の辞書規模がこの milestone で再生成して測った値になっている／`PUBLISHING.md` の理由が `.project/`（GSD Path）を名指しし、`.project/` が公開ミラーに出ないことを書いている／ルートの `CLAUDE.md` が実際の構成・コマンドと憲章の `@` import になっている／憲章（`.specify/memory/constitution.md`）が「公開サブツリー（`libsekka/`・`fcitx5-sekka/`）内のコメントは英語、それ以外は日本語」、`immutable_dict.rs` の mmap を `unsafe` の例外（`// SAFETY:` コメント必須、その箇所に実在）、RSS の上限を隔離 fcitx5 での実測に基づく値（実測が 20MB 以下なら 20MB のまま）として記している。: pass
- ✅ This wave owns the constitution part (PLAN.md Intent coverage SC6 → T005/AC3). In the sidecar, constitution.md has the comment-language rule (:39-41), the `immutable_dict.rs` mmap `unsafe` exception that requires `// SAFETY:` (:91-94), with the comment present at immutable_dict.rs:49-62, and the 45MB limit (:179-190) derived from isolated-fcitx5 measurements (40.5–40.8MB in three coder runs, 40.1MB in the orchestrator run, all > 20MB, 5MB round-up). See T005/AC3. The README, PUBLISHING.md and CLAUDE.md parts passed in wave-1.cycle1.md (T002/AC3, T003/AC2); wave 2 did not touch those files.

### SC8 — B1: 候補が空の防御分岐（`convert_and_stage`、`ac0d4a6`）でも保留中の `/` が確定文字列に入る現行挙動を、crate 内部の単体テストが固定している（その挙動を消すと赤になる）。: pass
- ✅ `empty_candidates_branch_keeps_the_held_slash_in_committed_output` (context.rs:2272) is a crate-internal `#[cfg(test)]` test. It asserts `Some("/kanji")` by equality and passed in the receipt. Removing the `/` restore turns it red, as recorded in the Log. The behaviour-preserving private extraction is confirmed by the diff (T004/AC1). E14 dismissed; N9 dismissed.

### SC9 — B3: GUIDE-05 の E2E が、中央値に加えて最大値も 100ms 未満（ちょうど 100ms は不合格）であることを assert している。: pass
- ✅ `assert max_ms < LATENCY_BUDGET_MS` is in the loop for both ガイド無し and ガイド有り (test_realtime_guide.py:812-815). The strict `<` satisfies E7 (criterion SC9). The threshold is still 100.0, the sample counts and markers did not change, and the median assert is kept, so N3 (judgment) shows no weakening. The test passed in the receipt with full dictionary required.

### SC10 — project Verify（`cargo test`、`cargo clippy --all-targets -- -D warnings`、`cargo fmt --check`、ctest、`e2e/` の pytest）が、レビュー対象 HEAD ですべて通る。: pass
- ✅ T004's isolated Verify, which has the same shape as project Verify, passed at base 93c5a47 plus the T004 patch. Cargo test, clippy `-D warnings`, fmt, ctest 85/85 and pytest 239 passed with 1 strict xfail all passed, with no SKIPPED. T005 then added only `e2e/test_rss_budget.py` and a doc file on top of T004, and that test passed in T005's receipt (`2 passed`). The PLAN.md project Verify at the final review HEAD runs once at ship through `prepare-final`, as AGENTS.md requires. N11 (judgment) was observed: T004 and T005 start E2E and RSS runs only through conftest's `sekka_session_factory`, conftest is unchanged in this wave, and neither diff contains `dbus-run-session`, a `pgrep` of the desktop fcitx5, or a write under `~/.config/fcitx5`. E15 dismissed.

## Fixed since last cycle

- n/a (cycle 1)

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye: `test_rss_budget.py` depends on test order through `_baseline`, so `-m fulldict` run alone fails. The constitution's quoted 3-run range (40.5–40.8MB) does not include the orchestrator's 40.1MB run, but the limit of 45MB is unaffected. SC10 at the final HEAD is confirmed at ship by the project Verify.
