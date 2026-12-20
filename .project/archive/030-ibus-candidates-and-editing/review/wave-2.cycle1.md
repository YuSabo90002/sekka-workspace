# Review — wave 2, cycle 1

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 3

Inspection mode: immutable patch. The supplied sidecar is the combined checkout at the review base 09537e94b88496c58e965c5ab2383a88a21b29f8 (report-write authority only). Identity proofs (recorded base of all three tasks: 7768fa29262f5888365b74ba042686625376b3eb, parallel round, serial landing):
- T007: landing e68cace's parent = recorded base 7768fa2.
- T006: landing e706596's parent is 023d601; `git diff --stat e68cace 023d601` touches only `.project/build/verify-ledger.jsonl`, and `git diff --stat 7768fa2 023d601 -- e2e-ibus` is empty, so the T006 patch's resulting blobs at base equal the landing blobs for its declared files.
- T005: landing 2e5f6c3's parent is e706596; `git diff --stat 7768fa2 e706596 -- e2e-ibus/test_candidate_paging.py e2e-ibus/test_reselect_and_cancel.py e2e-ibus/test_kana_switch.py ibus-sekka/src` is empty, so the T005 patch applies to base with identical result.
- Combined checkout: `git diff --stat 2e5f6c3 09537e9` touches only `.project/STATE.md`, so every product file judged from the checkout has the blob of the landing that last touched it. `git diff --stat 7768fa2 09537e9 -- . ':(exclude).project'` lists exactly the 15 product files of T005–T007 and nothing under `ibus-sekka/`, `e2e/`, `libsekka/src` or `e2e-ibus/conftest.py`/`ibus_helpers.py`.
- Verify evidence: the orchestrator Verify entries (`pass, exit 0`, sidecars task-t005/t006/t007-verify) in each task Log; T005's Log also records the regression Verify of T001 and T003 (both exit 0, e2e-ibus `167 passed`). T007 cross-checked with `.project/build/verify-ledger.jsonl` (commit e68cace, result pass). No task Verify or project Verify was re-run.
- CI: root CI run 50622897917 on draft PR #63 (`wip/m030-ci`, head 2e5f6c3 = T005 landing, contains all of wave 2) re-read with `gh run view`: all 12 jobs ✓, e2e-ibus job 156204315893 ✓; STATE Log records `[GUIDE-E5]` 0.402/0.402.

## T005 — e2e-ibus に候補・ページ送り・ラベル・選び直し・取消・文字種の切り替えの行を fcitx5 版の E2E と同じ期待で足し（E1・E2・E3 を含む）、見つかったエンジンの不具合を直す: pass

- ✅ T005/AC1 — `e2e-ibus/test_candidate_paging.py:419` `test_SC3_E1_E3_…`: Kanji (fulldict) pages read with Ctrl-N, Ctrl-J/Ctrl-N → next page head, Ctrl-P → previous page head, cursor_pos 0, preedit = page head, nothing committed; E1 at :442-453 first page Ctrl-P → last page (labels `LABELS[:len]`), last page Ctrl-J and Ctrl-N → first page; one-page word `chou>` (:456) Ctrl-J/N/P stay on the same page head — same keystrokes and expectations as `e2e/test_candidate_paging.py:451,481`. Label key commits the candidate at that position without newline on page 1 (`d`, :331) and on page 2 (`a`, :343), reply True. Verify exit 0 (coder: 3 files 79 passed).
- ✅ T005/AC2 — `test_E2_ローマ字の間と第1候補の表示中と確定と取消の後は候補表を出さない` (:498) asserts capability bit `1 << 2` first, then `assert_hidden` (lookup_state None and last `lookup` visible False) per romaji key, on first-candidate display, after label and Enter commits, after Esc and Ctrl-G; `test_E2_候補が1つだけの候補表…` (:522, `dict_from_skk` mini dict, `Kanji;ji`) asserts candidates `("漢字",)`, labels `("a. ",)`, page_size 7, cursor 0.
- ✅ T005/AC3 — :423 first page equals `KANJI_FIRST_PAGE` (libsekka order, same head 漢字 as fcitx5's E2E); :427-430 non-last pages have 7, adjacent pages share no candidate; `assert_page_shape` (:227) checks labels `LABELS[:n]`, page_size 7, orientation 1 on every page.
- ✅ T005/AC4 — `e2e-ibus/test_reselect_and_cancel.py` (Enter/Ctrl-M :104, Esc/Ctrl-G :115 and after page moves :127, keys not in the table g/q/2/A/Space/q-on-page-2 :145-190, BackSpace :192, Ctrl-J after commit :201, first-candidate keys :224-262, empty-position label in `test_candidate_paging.py:354`) and `e2e-ibus/test_kana_switch.py` (Ctrl-J then Ctrl-U/I/K/L/E/A, mid-typing, during reselection with the same parametrization `日本語/にほんご/ニホンゴ/ニホンゴ/Nihongo/Ｎｉｈｏｎｇｏ` as `e2e/test_key_operations.py:213`) follow the fcitx5 test names one-to-one. Uncopied tests listed with reasons (Ctrl-R/M031, selection-key/layout settings M031, conversion-key setting M031, hint row → T006, `DeleteSurroundingText` absent in IBus, vertical covered by `assert_page_shape`) in the task Log and module docstrings. N1 log check runs in the `drive` fixture teardown (:209-224, `ログに中身が無い`).
- ✅ T005/AC5 — orchestrator Verify exit 0 under `set -e`: ibus-sekka fmt/clippy/`cargo test` (49)/release build, `git diff --quiet ed0b3af -- e2e libsekka/src`, the 3 files and whole e2e-ibus `-n auto` (`167 passed` in the regression runs). No engine change (no `ibus-sekka/src` path in 2e5f6c3), so no regression unit test is required; `e2e-ibus/conftest.py`/`ibus_helpers.py` untouched.
- ✅ T005/IF1, T005/IF2, T005/IF3, T005/IF4, T005/IF5, T005/IF6 — the tests consume T001's signal shapes unchanged (page_size 7, cursor 0, cursor_visible true, round false, orientation 1, labels `a. `…; hidden empty table visible False; `_表示の数` waits for the UpdateLookupTable → UpdateAuxiliaryText order); hint `;` and `asdfjkl` are what the tests type.
- ✅ T005/IF7, T005/IF8, T005/IF9, T005/IF10, T005/IF11, T005/IF12, T005/IF13, T005/IF14, T005/IF15, T005/IF16, T005/IF17, T005/IF18, T005/IF19, T005/IF20, T005/IF21 — harness API used as specified (`LookupTable`, `capabilities`, `ui_events`, `lookup_state`, `key`/`tap`, `wait_until`, `wait_for`, `fulldict_db`, `dict_from_skk`, `ibus_sekka_factory`); missing key codes (`>`, `.`, digits, symbols) are defined inside the test files, not in `ibus_helpers.py`.

Warnings (non-blocking):
- Commit subject (task title) says "見つかったエンジンの不具合を直す" but no engine bug was found and no `ibus-sekka/src` file changed (Log entry 2 states this); the diff matches the Log, not the subject.
- The orchestrator Verify tail for T005 shows only compile lines; pass rests on exit 0 under `set -e` plus the regression runs' `167 passed`.

Contract violations (blocking):
- none (commit touches the 3 declared test files plus the task file; task-file change is `status`/`agent`/`base` and appended Log entries; the probe file `e2e-ibus/test_zz_probe.py` is not in the commit)

## T006 — e2e-ibus にヒントによる候補の絞り込み（変換する前と後）と Ctrl-X の辞書の項目の削除（確認のプロンプト、送り仮名付きの E4）の行を fcitx5 版の E2E と同じ期待で足す: pass

- ✅ T006/AC1 — `e2e-ibus/test_hint_narrowing.py` copies every non-settings test of `e2e/test_hint_narrowing.py` under the same names (SC1 Kandou;aida/Wa;heiwa, E4 case, E3 two separators, E10 reselection/cancel, SC2 zero matches, SC4 guide/no learning/Ctrl-U・K/Ctrl-L, E11 BackSpace). SC3 "働かない入力" uses the same five inputs but checks "typed as-is, not narrowed" instead of "equal to HintKey empty" — the comparison partner is a HintKey setting, which the task Approach excludes (「設定でヒントのキーを変える・空にする（HintKey、M031）」) and INTENT fixes the hint key to `;` (Constraints, 2026-12-20). Verify exit 0 (coder: 3 files 54 passed).
- ✅ T006/AC2 — `e2e-ibus/test_hint_after_conversion.py` mirrors `e2e/test_hint_after_conversion.py` name-for-name except the StickyShiftKey and Ctrl-R tests; Log lists the uncopied tests (HintKey, StickyShiftKey, Ctrl-R, all M031) with reasons; `;` after a non-hintable body still checks the direct commit-and-continue behaviour.
- ✅ T006/AC3 — `e2e-ibus/test_purge_candidate.py:125`: prompt `削除 漢字（かんじ）を辞書から消す？（Enter: 消す／Esc: やめる）`, Return → preedit 感じ, nothing committed or passed, aux `…を辞書から消した`, next Ctrl-J table without 漢字 and aux cleared, Ctrl-X in the table → `削除 消す候補のキーを押す（Esc: やめる）`, `s` → 幹事 prompt, Esc keeps table and 幹事; guide `[漢字]` before Ctrl-X then prompt replaces it (prompt over guide); non-dictionary word (:185), mid-romaji (:206) and nothing-converted (:218) Ctrl-X behave as before. Log records why the restart check is replaced by a same-session reconversion (harness recreates HOME per test).
- ✅ T006/AC4 — `test_E4_…` (:228, `かんj /感/`): aux equals `削除 感じ（かん*）を辞書から消す？（Enter: 消す／Esc: やめる）` and code-point list equality; the AC text itself uses half-width `Enter: `/`Esc: `, matching libsekka and `fcitx5-sekka/docs/usage.md`, so the Approach's `：` was a notation slip (recorded in Log), not a contract change. Verify's `grep -qF "（かん*）を辞書から消す？"` passed.
- ✅ T006/AC5 — N1/N5 checks run after every test (`s` fixture teardown in both hint files :221-224, `_ログに中身が無くプロンプトを確定しない` in purge tests): daemon log free of romaji/candidates/prompt text, no commit containing `削除 ` or a bracketed guide. Verify exit 0 including whole e2e-ibus `-n auto` (coder: 142 passed) and `git diff --quiet ed0b3af -- e2e libsekka/src`; commit touches no ibus-sekka, conftest, ibus_helpers or e2e path.
- ✅ T006/IF1, T006/IF2, T006/IF3, T006/IF4, T006/IF5, T006/IF6 — tests rely on T001's display contract (prompt wins over guide in aux, empty → hidden → `aux_state()` None, label table shape) and the `;`/`asdfjkl` configuration.
- ✅ T006/IF7, T006/IF8, T006/IF9, T006/IF10, T006/IF11, T006/IF12, T006/IF13, T006/IF14, T006/IF15, T006/IF16, T006/IF17, T006/IF18, T006/IF19, T006/IF20, T006/IF21 — harness API (`aux_state`, `lookup_state`, `key`, `wait_until`, `wait_for`, `fulldict_db`, `dict_from_skk`, `ibus_sekka_factory`) used unchanged.

Warnings (non-blocking):
- `test_SC3_絞り込みが働かない入力は絞り込まない` is weaker than fcitx5's equality with HintKey off (e.g. `12;34` passes the "not 間道" assertions trivially; the `typed == text` assertion is the substantive part). Re-strengthen to an equality comparison when M031 adds the HintKey setting.
- T006 orchestrator Verify tail shows only the final compile line; pass rests on exit 0 under `set -e`.

Contract violations (blocking):
- none (3 declared test files plus task-file frontmatter `status`/`agent`/`base` and appended Log)

## T007 — 文書の監査の fix-doc（1〜4・9・13〜16）を直す — CLAUDE.md の英語コメントの規則に ibus-sekka、release-notes の README 参照、usage の Ctrl-X の送り仮名の例、Windows の settings.md の CI artifact: pass

- ✅ T007/AC1 — `CLAUDE.md:90` now lists `` `ibus-sekka/` `` among the English-comment public subtrees; no other line changed.
- ✅ T007/AC2 — `fcitx5-sekka/.github/release-notes.md:44` and `libsekka/.github/release-notes.md:37` drop "described in the README"/"see the README" and point to `docs/build.md` / `docs/install.md` with public-mirror URLs to the `.en.md` files (release notes are English); `fcitx5-sekka/docs/{build,install}.en.md` and `libsekka/docs/{build,install}.en.md` exist and install.en.md has a "Nix and NixOS" section.
- ✅ T007/AC3 — `fcitx5-sekka/docs/usage.md:153`, `usage.en.md:186`, `windows-sekka/docs/usage.md:113`, `usage.en.md:137-138` show `感じ（かん*）`; `grep -rn "感（かん"` over both docs directories finds nothing. Japanese and English pairs say the same (word with okurigana + stem with `*`).
- ✅ T007/AC4 — `windows-sekka/docs/settings.md:48-50` / `settings.en.md:53-56` no longer mention `windows-sekka-x64` or the artifact; both describe opening "Sekka の設定" from the Start menu after setup.exe (`C:\Program Files\Sekka\sekka-settings.exe`) and keep the developer link to manual-check.md preparation 10・11; the pair is content-equivalent.
- ✅ T007/AC5 — orchestrator Verify exit 0: all greps plus the four named tool tests and `tools/tests` `433 passed` (ledger entry for e68cace: pass).

Warnings (non-blocking):
- none

Contract violations (blocking):
- none (9 declared doc files plus task-file frontmatter and appended Log; DOCS-AUDIT 10〜12 (accept-drift) files untouched)

## Intent coverage

### SC1 — 隔離した ibus-daemon の E2E で、fcitx5-sekka の `docs/usage.md` の操作表のうち候補・ページ送り・ラベル・選び直し・ 文字種の切り替え・取消・ヒント・Ctrl-X の行が、fcitx5 版と同じ結果になる（候補表の中身・ページ・ラベル、プリエディット、 確定の文字、確認のプロンプトの文）。: pass
- ✅ T005 (candidates, paging, labels, reselection, cancel, kana switching) and T006 (hint before/after conversion, Ctrl-X) copy the fcitx5 E2E keystrokes and expectations into `e2e-ibus/` through the isolated harness (`ibus_sekka_factory`, own dbus-daemon/ibus-daemon per test, `-n auto`); orchestrator Verify exit 0 for both (e2e-ibus 167 passed at T005), CI e2e-ibus job 156204315893 ✓ on head 2e5f6c3. Uncopied tests are only settings/Ctrl-R (M031, INTENT Scope: out) and process restart, each logged.
- ✅ E1 (held-out, `e2e-ibus/test_candidate_paging.py`): `test_SC3_E1_E3_…` first-page Ctrl-P → last page, last-page Ctrl-J/Ctrl-N → first page with labels and cursor; `test_E1_1ページしかないとき…` same page head; in the passing T005 Verify and CI run.
- ✅ E2 (held-out, `e2e-ibus/test_candidate_paging.py`): `test_E2_ローマ字の間と…` hidden table (None + last visible False) after romaji, first-candidate display, commit, cancel with capability bit asserted; `test_E2_候補が1つだけ…` one candidate, label `a. `, page_size 7.
- ✅ E3 (held-out, `e2e-ibus/test_candidate_paging.py`): first page equals libsekka's order `漢字, 幹事, 監事, 感じ, 寛治, 莞爾, 完爾`, ≤ 7 per page, labels from the head, no neighbour-page candidates.
- ✅ E4 (held-out, `e2e-ibus/test_purge_candidate.py`): `test_E4_…` whole prompt `削除 感じ（かん*）を辞書から消す？（Enter: 消す／Esc: やめる）` equal code point by code point; in the passing T006 Verify and CI.
- ✅ N1 (judgment): wave 2 changes no `ibus-sekka/` file (`git diff --stat 7768fa2 09537e9 -- ibus-sekka` empty), so the wave-1 reading of every `eprintln!` (fixed text, paths, codes only) stands; every new test additionally asserts the daemon log (engine stderr included) contains no typed romaji, candidates, prompt or commit text.
- ✅ N2 (judgment): no engine change in wave 2; the E3 test pins libsekka's order and the per-page slice, and hint/purge tests check narrowed and post-purge tables equal what libsekka returns (order preserved, `test_hint_narrowing.py` SC1 checks Kandou's candidates filtered in order with nothing added).

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye: T005 commit subject claims an engine fix that did not happen (no engine change). T006's SC3 "働かない入力" test only checks "not narrowed" because the fcitx5 comparison needs the HintKey setting (M031); strengthen it in M031.
