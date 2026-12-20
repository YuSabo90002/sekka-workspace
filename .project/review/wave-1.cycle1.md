# Review — wave 1, cycle 1

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 4

Inspection mode: immutable patch. The supplied sidecar is the combined checkout at the review base 6dd8c372adc4faeccfe1d0a1745c1e4ca4dd0cac (report-write authority only). Identity proofs:
- T001: landing 868e4d3's parent is 6e8f3c6 (a `.project/build/verify-ledger.jsonl`-only ledger commit), not the recorded base 3b431fc; `git diff --stat 3b431fc 6e8f3c6 -- ibus-sekka/src` is empty, so the patch's resulting blobs at base equal the landing blobs for the declared files.
- T004: landing 99c8ce7's parent = recorded base 3b431fc.
- T002: landing 671ba48's parent = recorded base 868e4d3.
- T003: landing dec03ed's parent = recorded base 0120bfe; 0120bfe differs from 671ba48 only in `.project/build/verify-ledger.jsonl`.
- Combined checkout: `git diff --stat dec03ed 6dd8c37` touches only `.project/STATE.md` and `.project/build/verify-ledger.jsonl`, so every product file judged from the checkout has the same blob as the last landing that touched it.
- Verify evidence: the orchestrator Verify entry (`pass, exit 0`) in each task Log, cross-checked with the recorded execution output: `.project/build/verify-ledger.jsonl` for T002/T003/T004 and `.git/gsd-path/dispatch/gsd-path-M030/T001/manual-2026-12-20T104755+0000/verify.json` for T001 (read-only). No task Verify or project Verify was re-run.

## T001 — ibus-sekka のエンジンに、libsekka の今のページの候補・ラベルを UpdateLookupTable に、Ctrl-X のプロンプトとリアルタイムガイドを UpdateAuxiliaryText に写す表示を足し、ヒント ; と選択キー asdfjkl を設定する: pass

- ✅ T001/AC1 — `ibus-sekka/src/ibus_text.rs` `lookup_table_has_the_ibus_signature_and_values` asserts `value_signature()` == `(sa{sv}uubbiavav)`, type name `IBusLookupTable`, empty dict, 7, cursor 1, true, false, 1, candidates and labels `"a. "`/`"s. "` with the trailing space; `empty_lookup_table_keeps_the_same_shape`; `engine.rs:945` `no_page_is_an_empty_hidden_lookup_table` asserts `visible == false`. T001 verify.json: `test result: ok. 43 passed; 0 failed`, exit 0.
- ✅ T001/AC2 — `engine.rs:181` `AuxText::from_prompt_and_guide` (prompt wins, visible = non-empty); tests `the_prompt_comes_before_the_guide` (engine.rs:970, including the both-empty → visible false case) and `the_guide_is_shown_only_as_the_auxiliary_text` (engine.rs:995: guide not in preedit, not in commits). Covered by the same 43 passed.
- ✅ T001/AC3 — `engine.rs:371-410` `emit` sends CommitText → UpdatePreeditText → UpdateLookupTable → UpdateAuxiliaryText, visibility explicit, no `Show*`/`Hide*` signal is declared (signals at engine.rs:700-728). `process_key`/`focus_out`/`reset` build the view with `current_view(ctx)` after the state change (engine.rs:336-367); `FocusOut`/`Disable` → `drop_state`, `Reset` → `reset` (engine.rs:609-629). `factory.rs` `create_engine` calls `configure(&mut ctx)` for every context (`;` 0x3b no modifiers, `asdfjkl`). Test `the_hint_key_is_taken_by_a_configured_context` (engine.rs:1017) shows `Kanji;` in the preedit and Ctrl-J giving `かんじ` vs `かんじ;` for an unconfigured context.
- ✅ T001/AC4 — every `unsafe` in `ibus-sekka/src` is in `sekka_ffi.rs` (grep of other files: none), each new block preceded by `// SAFETY:`; `sekka_free_candidate_list` frees only the strings (libsekka/src/capi.rs:2451-2465), so passing the Rust-owned `slots` back is sound. All `eprintln!` in ibus-sekka (engine.rs:70,73,377,393,402,408,416,432,529,749,752; main.rs) print fixed text, paths or codes only (N1). `page_up`/`page_down`/`cursor_up`/`cursor_down`/`candidate_clicked` are empty bodies (engine.rs:651-663).
- ✅ T001/AC5 — T001 orchestrator Verify (sidecar task-t001-verify) exit 0 under `set -e`: fmt, clippy `-D warnings`, cargo test 43 passed, release build, 5 greps, `git diff --quiet ed0b3af -- libsekka/src e2e`, e2e-ibus `60 passed`.
- ✅ T001/IF1 — `ibus_text.rs` `ibus_lookup_table` builds `("IBusLookupTable", {}, page_size, cursor_pos, cursor_visible, round, orientation, av, av)` with each element an attribute-less `ibus_text()` variant.
- ✅ T001/IF2 — `engine.rs:231-250` `current_page`: count > 0 and page_start ≥ 0, `candidates(start, page_candidate_count)`, `page_label(0..len)` verbatim, cursor = `candidate_index - start`; `Lookup::from_page` fixes 7/true/false/1/visible true. `the_shown_page_becomes_the_lookup_table_with_asdfjkl_labels` (engine.rs:1037) checks it against libsekka.
- ✅ T001/IF3 — `Lookup::from_page(None)` gives 7, 0, true, false, 1, empty, visible false (engine.rs:149-166, test at 945).
- ✅ T001/IF4 — `current_aux` (engine.rs:254-262): purge prompt, else live guide; visible = non-empty. The timer path (T003) sends the settled guide through the same `AuxText::from_prompt_and_guide`.
- ✅ T001/IF5 — order and timing as in AC3; a key libsekka does not consume sends nothing (`KeyOutcome::pass`).
- ✅ T001/IF6 — `configure` in `factory.rs` `CreateEngine` (hint `;` via `sekka_context_set_hint_key_with_modifiers`, `asdfjkl` via `sekka_context_set_selection_keys_v2`); a refusal is logged without text and does not panic.

Warnings (non-blocking):
- none

Contract violations (blocking):
- none (commit touches only the 5 declared files plus the task file; task-file change is `status`/`agent`/`base` and appended Log entries)

## T002 — e2e-ibus のハーネスを候補表と補助の文字が観測できる形に作り替え、フル辞書の fixture と歩く骨組みの E2E（候補表 → ページ送り → ラベルで確定）を通し、CI の e2e-ibus ジョブにフル辞書の取得とキャッシュを足す: pass

- ✅ T002/AC1 — `e2e-ibus/ibus_helpers.py` adds the constants, `keycode_of` entries (Escape 1, space 57, `;` 39, `/` 53), frozen `LookupTable`, `check_capabilities`, `capabilities`, `ui_events`, `lookup_state`, `aux_state`, `key`, `type_text` with `;`/`/`, `wait_until`, `wait_for`; the `events`/`preedit_attrs` paths are unchanged (diff only adds `ui_events` branches and the `clear()`). `conftest.py` adds `fulldict_db`, `dict_from_skk`, `ibus_sekka_factory`, existing fixtures keep their names (`master_dict_db` now via shared `_convert_dict`). Ledger stdout for 671ba48: whole e2e-ibus `70 passed` (60 old + new).
- ✅ T002/AC2 — `test_isolation_invariants.py` checks the capability values, rejection of missing bits, the live session capability `PREEDIT|AUX|LOOKUP|FOCUS`, candidate order (env → nix store sorted → CMake build), skipping a wrong-SHA candidate, and `pytest.fail` (not skip) when none match. Ledger: targeted run `45 passed`.
- ✅ T002/AC3 — `e2e-ibus/test_candidate_window.py` (fulldict_db): first Ctrl-J → `lookup_state() is None` after an Update arrives; second Ctrl-J → page_size 7, orientation 1, cursor_visible true, round false, cursor_pos 0, labels `a. `…`l. `, 7 candidates, first `漢字`; Ctrl-N → disjoint next page; `a` → commit of that page's first candidate and table hidden. Included in the `45 passed` (`-n auto`) and in CI.
- ✅ T002/AC4 — `.github/workflows/ci.yml` e2e-ibus: key step `bash .github/ci/e2e-ibus.sh --skkjisyo-sha256` → `actions/cache@v4` path `.e2e-ibus-ci/SKK-JISYO.L`, key `e2e-ibus-skkjisyo-l-<sha>`; `.github/ci/e2e-ibus.sh` reads COMMIT/SHA256 from `fcitx5-sekka/cmake/FetchSkkJisyo.cmake`, downloads, `sha256sum -c`, runs with `SEKKA_SKKJISYO_SOURCE` and `-n auto`. The Verify's YAML check (other jobs equal to ed0b3af) and `git diff --quiet ed0b3af -- e2e .github/ci/e2e.sh` passed (exit 0); `tools/tests/test_public_workflows.py` `40 passed`.
- ✅ T002/AC5 — root CI run 50617252745 (draft PR #63, head 984702d = T003 landing + `.project` ledger only), attempt 3 conclusion success, all 12 jobs ✓ (`gh run view`); e2e-ibus attempts 1/2/3 (jobs 156186719559, 156190152050, 156190953988) each success at head 984702d with `88 passed` in the job log (re-read via the jobs log API).
- ✅ T002/IF1, T002/IF2, T002/IF3, T002/IF4, T002/IF5, T002/IF6 — T001's signal shapes are what the harness decodes: `_lookup_table` reads `(sa{sv}uubbiavav)` fields 2–8 and `_ibus_text` each element; the walking-skeleton E2E observes page_size 7, cursor 0, true, false, 1, labels `a. `…`l. `, hidden empty table after commit (aux, send order and configure bullets are consumed unchanged; `asdfjkl` shows as the labels).
- ✅ T002/IF7 — constants `CAP_*` 1/2/4/8 and `KEYVAL_ESCAPE`/`SPACE`/`SEMICOLON`/`SLASH` as listed (ibus_helpers.py diff; `test_能力の値はIBusの定義どおり`).
- ✅ T002/IF8 — `keycode_of`: Escape 1, space 57, `;` 39, `/` 53 added to `_SPECIAL_KEYCODES`.
- ✅ T002/IF9 — `LookupTable` frozen dataclass with the 7 listed fields, labels unstripped.
- ✅ T002/IF10 — `start()` sets `capabilities = SESSION_CAPABILITIES`, calls `check_capabilities` (raises `IBusError`) before `SetCapabilities`.
- ✅ T002/IF11 — `ui_events` element forms `lookup`/`lookup-show`/`lookup-hide`/`aux`/`aux-show`/`aux-hide`; `events` forms unchanged; `clear_events()` clears it.
- ✅ T002/IF12 — `lookup_state()` replays the last Update plus later show/hide, None when hidden or never received.
- ✅ T002/IF13 — `aux_state()` likewise for aux.
- ✅ T002/IF14 — `key()` taps with `keycode_of(keyval)` and returns the press reply.
- ✅ T002/IF15 — `type_text()` accepts ASCII letters plus `;`/`/`, Shift for upper case.
- ✅ T002/IF16 — `wait_until(predicate, timeout=3.0)` returns True once the predicate holds, False at the deadline.
- ✅ T002/IF17 — `wait_for(seconds)` receives for exactly that time then moves signals.
- ✅ T002/IF18 — `fulldict_db` (session, SHA from FetchSkkJisyo.cmake, env → nix store → CMake build, `pytest.fail`).
- ✅ T002/IF19 — `dict_from_skk` (session, per-name conversion cache).
- ✅ T002/IF20 — `ibus_sekka_factory` (ExitStack, daemon log attached to the node, events and ui_events cleared, stopped at teardown).
- ✅ T002/IF21 — `ibus_sekka`, `isolated_ibus`, `isolated_ibus_factory`, `master_dict_db` keep name and meaning (M029 tests still pass, 70 passed).

Warnings (non-blocking):
- The orchestrator Verify "output tail" in the T002/T003 task Logs shows only cargo build lines; the pytest summaries were confirmed from the full recorded stdout in `.project/build/verify-ledger.jsonl`.

Contract violations (blocking):
- none (commit touches only the 7 declared files plus the task file; task-file change is frontmatter fields and appended Log)

## T003 — ibus-sekka にリアルタイムガイドの時計（async-executor の executor、世代の番号、InterfaceRef の書き込みロックの下での照合）を足し、子音の打ちかけで止まると約 0.4 秒で切り替わるガイドと E5・E6 の E2E を通す: pass

- ✅ T003/AC1 — `e2e-ibus/test_realtime_guide.py`: `test_CtrlJを押す前からauxに日本語のガイドが出る` (`Nihongo` → `[日本語]`, hidden on first candidate, `Eigo` → `[英語]`), `test_全小文字では…` (`[にほんご]`), `test_第1候補の表示中と選び直し中はガイドが出ない`, `test_子音を打ちかけている間は直前のガイドを保つ` (`[ん] [に] [に] [にほ] [にほん] [にほん] [にほんご]`), Ctrl-G / reselect-cancel / FocusOut / reset tests (lines 300-380). Ledger stdout for dec03ed: whole e2e-ibus `88 passed` under `-n auto`.
- ✅ T003/AC2 — E5: `E5_MIN = 0.35`, `E5_MAX = 1.0` (lines 52-53), t0 taken before the key is sent (line 118), `[GUIDE-E5] elapsed=` printed (lines 260, 284). Recorded output: 3 isolated `-n auto` runs, six values all `0.402`; coder Log min 0.401 / max 0.402 (n=16); CI e2e-ibus attempts 0.402/0.402, 0.401/0.402, 0.401/0.401 (re-read from job logs).
- ✅ T003/AC3 — E6: `test_時計が鳴る前の操作の後に古いガイドが届かない` parametrized over Enter, Esc, Ctrl-G, next key, reset (line 411; op sent before the deadline, then `wait_for(E6_WAIT)` > 1 s and no `[θ]`), and `test_時計が鳴る前のフォーカスの喪失の後に古いガイドが届かない` (FocusOut → FocusIn, line 427). In the 88 passed.
- ✅ T003/AC4 — `main.rs` creates `Arc<Executor>` and runs `serve` inside `executor.run`; `GuideClock` (engine.rs:441-478) holds generation + `Option<Task>`; `fire` (engine.rs:485-503) looks the interface up, takes `get_mut().await`, compares the generation, then sends only `UpdateAuxiliaryText` and never touches the context (N3); methods never await their own InterfaceRef (they get `&mut self` and only `advance`/`arm`). After `Destroy`, `interface()` fails and `fire` returns; E2E `test_Destroyの後に時計が鳴ってもエンジンは落ちない` (line 455) in the 88 passed. `grep -rnwE "400|0\.4" ibus-sekka/src` finds nothing (re-checked); the wait is `live_guide_change_ms` only. Added logs are fixed strings (engine.rs:432) (N1); E2E `_ログに中身が無い` asserts no secrets and no `panic` in the daemon log.
- ✅ T003/AC5 — `ibus-sekka/Cargo.toml` has `async-executor = "1"` (Cargo.lock adds one dependency line). Orchestrator Verify exit 0 under `set -eo pipefail`: `nix build .#ibus-sekka-dev`, fmt, clippy, `test result: ok. 49 passed`, release build, e2e-ibus `88 passed`.
- ✅ T003/IF1 — table shape unchanged from T001 (no change to `ibus_lookup_table` in dec03ed).
- ✅ T003/IF2 — current-page table unchanged (`current_page`/`Lookup::from_page` untouched by dec03ed).
- ✅ T003/IF3 — no-candidate table unchanged.
- ✅ T003/IF4 — aux = prompt, else live guide; on timer fire the settled guide via `AuxText::from_prompt_and_guide(String::new(), text)` (engine.rs:501); no timer while a prompt is shown (`guide_step`, engine.rs:301-303).
- ✅ T003/IF5 — still no `Show*`/`Hide*`; the method's view order is kept and the timer adds only an `UpdateAuxiliaryText` afterwards.
- ✅ T003/IF6 — `configure` still called in `CreateEngine` (factory.rs).
- ✅ T003/IF7, T003/IF8, T003/IF9, T003/IF10, T003/IF11, T003/IF12, T003/IF13, T003/IF14, T003/IF15, T003/IF16, T003/IF17 — `test_realtime_guide.py` uses the T002 helper API as defined (constants, `keycode_of`, capabilities via the session, `ui_events` through `_aux_texts`, `lookup_state`, `aux_state`, `key`/`tap`, `type_text`, `wait_until`, `wait_for`); no harness file changed by dec03ed.
- ✅ T003/IF18, T003/IF19, T003/IF20, T003/IF21 — fixtures used as defined (`guide_session` builds on `dict_from_skk` + `ibus_sekka_factory`); `fulldict_db` and the existing fixtures unchanged; whole suite `88 passed`.

Warnings (non-blocking):
- E5 spread is narrow (0.401–0.402 s) on both local and CI runners; bounds 0.35–1.0 hold with wide margin. Recorded per PLAN Dependency notes.

Contract violations (blocking):
- none (commit touches only the 7 declared files plus the task file; task-file change is frontmatter fields and appended Log)

## T004 — 手確認の手順書に M030 の行（候補ウィンドウ・ラベル・ページ・ガイド・Ctrl-X）と記録欄を SYNTHESIS の表示の決定と突き合わせて足し、M029 の 2026-12-20 の記録と PR: pass

- ✅ T004/AC1 — `ibus-sekka/docs/manual-check.md` rows `M030-CW-1` (vertical, current page only, up to 7, labels `a. `…`l. `, first candidate selected, no paging arrows, relative "その時の第1候補") and `M030-CW-2` starting with `E7:` (Ctrl-N swaps candidates and labels, Ctrl-P back, Esc closes). Matches PLAN Surface contract "IBus の候補ウィンドウ" and SYNTHESIS display decisions (display note above the table).
- ✅ T004/AC2 — rows `M030-ED-1`…`M030-ED-5`: `a` and `l` commit with no newline (E8), guide `[…]` on the line above the candidates, kept during a consonant and switching after about 0.4 s, Ctrl-X prompt `削除 その時の第1候補（かんじ）を辞書から消す？（Enter: 消す／Esc: やめる）` (matches `e2e/test_purge_candidate.py:36`), Esc leaves nothing in the document (N5), Ctrl-R not used until M031. OSK note and learning note present. Log records the SYNTHESIS decisions and libsekka texts cross-checked.
- ✅ T004/AC3 — `### M030 の記録` with the 10 contract items, empty values; text says the record goes to the table and to the `wip/m030-ci` draft PR (and milestone PR) comments, typed after all product tasks land and before final review. No step changes host input-method settings (N4; only `pgrep` observation in the VM).
- ✅ T004/AC4 — M029 record filled: input source `US`, framework `pgrep` result with `ibus-with-plugins-1.5.33 … --panel disable`, fcitx none; SC4-2 redo 2026-12-20 / 8230e7a / 合; removal result; PR URL `…/pull/62#issuecomment-7884548615`; `未（PR は ship の後に作る）` removed.
- ✅ T004/AC5 — orchestrator Verify exit 0: `test_ibus_manual_check.py` `27 passed`, `tools/tests` `432 passed`, all greps (URL, 8230e7a, 7 row ids, `### M030 の記録`, absence of the stale text).
- ✅ T004/IF1 — the 7 `M030-` rows follow the M029 rows in `## 確認の表` with the same 5 columns; 合否 and 備考 empty.
- ✅ T004/IF2 — `### M030 の記録` under `## 記録欄` with each listed item on its own line, empty.

Warnings (non-blocking):
- `M030-ED-3` uses only Ctrl-G to clear, while PLAN's Surface contract walkthrough says "Esc（または Ctrl-G）". The Log justifies it from `fcitx5-sekka/docs/usage.md` (Esc during romaji commits the romaji and passes Esc); the "or" in the plan allows this reading.

Contract violations (blocking):
- none (commit touches only the 2 declared files plus the task file; task-file change is frontmatter fields and appended Log)

## Intent coverage

### SC2 — 隔離した ibus-daemon の E2E で、リアルタイムガイドが打鍵のたびに Ctrl-J で出る第1候補を示し、子音の打ちかけでは前の ガイドを保ち、約 0.4 秒止まると切り替わる。: pass
- ✅ T003/AC1–AC3 E2E in `e2e-ibus/test_realtime_guide.py` through an isolated ibus-daemon: guide equals Ctrl-J's first candidate per key (`[日本語]`, `[にほんご]`), kept during consonants, switches with no key. Isolated Verify `88 passed`; CI e2e-ibus ×3 success.
- ✅ E5 (held-out, `e2e-ibus/test_realtime_guide.py`): bounds `0.35 ≤ elapsed ≤ 1.0` in the test; recorded `[GUIDE-E5]` values 0.402 ×6 (orchestrator Verify), CI 0.401–0.402 across 3 attempts.
- ✅ E6 (held-out, `e2e-ibus/test_realtime_guide.py`): Enter/Esc/Ctrl-G/next key/reset and FocusOut→FocusIn before the timer, then > 1 s wait with no stale `[θ]`; in the 88 passed. Coder Log also records that removing the generation check fails these 6 tests plus one E5 test (mutation check).
- ✅ N3 (judgment): `fire` (engine.rs:485-503) only sends `UpdateAuxiliaryText` under the write lock and never touches the context, commits or the preedit; E2E checks only aux arrives after the timer.

### SC3 — IBus が既定のデスクトップの候補ウィンドウに、libsekka の今のページの候補がラベル付きで出て、ページ送りで次のページに 変わる。: pass
- ✅ Wave-1 portion only (T004/AC1): the walkthrough rows `M030-CW-1`/`M030-CW-2` (E7) and the record fields exist and match the Surface contract; the engine side (T001) sends the current page with labels, proven through ibus-daemon by `test_candidate_window.py`. The author's desktop observation (E7 evidence) belongs to T008 (wave 3) and is not judged here.
- ✅ N4 (judgment): the manual-check procedure runs in the NixOS VM and has no step touching the author's real input-method settings; it keeps "入れる前の設定" and the removal steps.

### SC4 — IBus が既定のデスクトップのテキストエディタで、ラベルのキーで選んだ候補が確定し、リアルタイムガイドと Ctrl-X の確認の プロンプトが見える。: pass
- ✅ Wave-1 portion only (T004/AC2): rows `M030-ED-1`…`M030-ED-5` (E8 for `a`/`l`) with expectations matching libsekka's guide and purge-prompt texts; the label commit is proven through ibus-daemon by `test_candidate_window.py`, the guide by `test_realtime_guide.py`. The author's desktop observation (E8 evidence) belongs to T008 (wave 3) and is not judged here.
- ✅ N5 (judgment): `CommitText` is sent only for `ctx.take_commits()` (engine.rs:343-346, 362-366, 372-379); guide and prompt go only to aux; unit test `the_guide_is_shown_only_as_the_auxiliary_text` confirms it.

### SC5 — ルート CI のジョブ（e2e-ibus を含む）がすべて緑のまま。: pass
- ✅ Root CI run 50617252745 on draft PR #63 (`wip/m030-ci`, head 984702d = T003 landing + `.project` ledger), attempt 3 conclusion success with all 12 jobs ✓; e2e-ibus jobs 156186719559 / 156190152050 / 156190953988 (attempts 1–3) each success with `88 passed` (re-read with `gh run view` and the jobs log API). E9/N6 are dismissed.
- ✅ N1 (judgment, SC1 prohibition checked because the wave's engine code adds logs): every `eprintln!` in `ibus-sekka/src` prints fixed text, paths or codes; no candidate, guide, prompt, preedit or commit text.

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye: SC3/SC4 pass here only for the wave-1 deliverables (manual-check rows, engine display); the author's VM observations (E7/E8) still have to be recorded by T008 in wave 3. `M030-ED-3` clears with Ctrl-G only (justified against usage.md).
