# Review — wave 2, cycle 1

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 5

Inspection mode: immutable patch. The supplied sidecar is the combined checkout at the review base b8aa5371d35804feb5345d7b25d1322a76d8b434 (report-write authority only). All five tasks record base 53b7765be81d133550d86151e7097a2ef77b786c (one parallel round); landing was serial, so for most tasks `commit^` is not the base and identity is proven by the blob form instead. Identity proofs (all `git diff --quiet`, exit 0):
- T008: landing 83f84d1's parent = recorded base 53b7765 (direct). `83f84d1` vs HEAD on `.specify/memory/constitution.md`: identical.
- T005: base 53b7765 vs `0b79221^` (25dcba7, ledger-only) on `e2e-ibus/test_sands_sticky.py`: identical, so the landing blob = base + patch; `0b79221` vs HEAD: identical.
- T006: base vs `477efd8^` and `477efd8` vs HEAD on `e2e-ibus/test_config.py`: identical.
- T004: base vs `d030c12^` and `d030c12` vs HEAD on `ibus-sekka/src/{engine,sekka_ffi,ibus_text}.rs`, `e2e-ibus/test_word_registration.py`, `e2e-ibus/test_registration_cursor.py`: identical.
- T007: base vs `b671b4d^` and `b671b4d` vs HEAD on `ibus-sekka/docs/{manual-check,usage}.md`, `tools/tests/test_ibus_{manual_check,usage}.py`: identical.
- After b671b4d only b8aa537 (`.project/STATE.md`, 1 line) follows. `git diff 53b7765 HEAD -- libsekka e2e fcitx5-sekka windows-sekka .github` is empty.
- Verify evidence: the orchestrator Verify entries (`pass, exit 0`) in each task Log, with full recorded output in `.project/build/verify-ledger.jsonl` (T008) and in the dispatch evidence `verify.json` files that the T004–T007 Log entries point to (read-only): T004 exit 0, `86 passed` (cargo test), `35 passed` (the two registration files), `277 passed` (e2e-ibus), regression Verify of T001 and T003 exit 0; T005 exit 0, `24 passed`, `264 passed`, regression T002 exit 0; T006 exit 0, `34 passed`, `271 passed`, regression T002 exit 0; T007 exit 0, `43 passed`, tools/tests `449 passed`; T008 exit 0. No task Verify or project Verify was re-run. Read-only checks only: `git show`/`git diff`, greps, `gh run view 50644445740`.

## T004 — 単語登録の表示（プリエディット＝組み立て中の語と区切りの下線・カーソル、候補の上の1行＝読みとプロンプト）をエンジンに足し、fcitx5 版と同じ期待の登録の E2E を足す: pass

- ✅ T004/AC1 — `e2e-ibus/test_word_registration.py` `test_石火を登録してアプリへ確定し次の変換で第1候補になる`: C-r gives preedit `("", 0, False, [])` and aux `せっか 登録 `; Enter commits exactly `["石火"]` with no forward; the next `Sekka C-j` gives `石火` first with `赤化` still in the table. `test_M031_E3_送り仮名付きの登録は読みが星印付きで語幹を登録する` (aux `か*く 登録 `, commit `石く`, `KaKi` → `石き`) and `test_M031_E3_フル辞書の送り仮名付きの変換から入った登録の読みは星印付き[ShiraBeru/kanJi]` (aux `しら*べる 登録 ` / `かん*じ 登録 `). In the recorded `35 passed`.
- ✅ T004/AC2 — `test_M031_E3_再帰登録で石を登録してから石火を登録する`: 2nd C-r aux `せっか せき 登録 `, inner Enter commits nothing and returns to `せっか 登録 ` with word `石`, outer Enter commits `石火`. `test_M031_E3_再帰登録の内側の取消は外側のCtrlRの直前に戻る`: inner Esc → `せっか 登録 ` + `石`, outer Esc → the pre-C-r view. Deviation judged: the nested aux is `reading + " " + prompt` = `せっか` + ` ` + libsekka's `せき 登録 `. This is exactly fcitx5's no-client-preedit composition (`fcitx5-sekka/src/sekka.cpp` `auxUpText.append(reading + " " + prompt)`), which the user ruling 「登録の表示」 names as the model (「fcitx5 版がアプリにプリエディットが無いときに使う並びと同じ」); libsekka's prompt appears verbatim, so E3's 「libsekka のプロンプト（例 `せき 登録 `）のとおり」 holds, and the composition is IF9's formula unchanged. The Log records which step's reading `get_registration_reading` returns (`libsekka/src/context.rs` `registration_reading`/`registration_prompt`, confirmed).
- ✅ T004/AC3 — `test_M031_E4_EscとCtrlGの取消は…[Esc/Ctrl-G]` (preedit+aux equal the pre-C-r snapshot, nothing committed or forwarded, next first candidate still `赤化`), `test_M031_E4_語を組み立てずにEnterしても何も確定も登録もせず登録に留まる`, `test_M031_E4_登録中のフォーカスの移動は何も出さずに終わり登録もしない` (FocusOut: no commit, every preedit empty, aux None; `赤化` still first). Deviation judged: empty Enter stays in registration (aux `せっか 登録 `) and the following Esc restores the pre-C-r view. This is libsekka's decision and matches fcitx5's `test_単語欄が空のEnterは何もしない`; E4's "nothing registered" holds and N2 forbids the engine deciding otherwise.
- ✅ T004/AC4 — `test_登録中の単語は打っている途中と変換中の部分だけに下線が付く` (`Seki` → `_下線(0,4)`, `石` → `(0,1)`, `石Bi` cursor 3 → `(1,3)`, `石火` → `(1,2)`, after Left Left → no attrs cursor 0, `Ka石火` → `(0,2)`); `e2e-ibus/test_registration_cursor.py` (arrows/Home/End, edge keys, multibyte, cursor keys pass through when not registering) in `35 passed`. Unit tests `a_registered_word_is_underlined_only_from_the_segment_to_the_cursor`, `a_registered_word_has_no_underline_without_a_segment` (-1, after cursor, equal, empty word hidden), `registering_shows_the_word_and_the_reading_with_the_prompt`, `ibus_text.rs` `a_span_underlines_only_its_characters`, `no_span_or_an_empty_span_has_no_attributes`, `the_whole_underline_spans_every_character` — in `86 passed`. Deviation judged: `preedit_ibus_text` was replaced by `preedit_ibus_text_with_underline` + `whole_underline`; outside registration `Preedit::from_sekka` still sets the whole span, so M030's underline E2E stays green (277 passed).
- ✅ T004/AC5 — new `unsafe` only in `sekka_ffi.rs` (`is_registering`, `registration_reading`, `registration_prompt`, `registration_segment_start`), each block preceded by `// SAFETY:`; none added in engine.rs/ibus_text.rs. No `eprintln!`/`println!` added (N1); each registration E2E ends with `_ログに中身が無い` over the daemon log. Verify exit 0: fmt, clippy `-D warnings`, `86 passed`, release build, greps, `git diff --quiet f495727 -- libsekka/src e2e`, `277 passed`; Log carries the nested-aux finding.
- ✅ T004/IF1, T004/IF2, T004/IF3, T004/IF4, T004/IF5, T004/IF6 — the E2E uses `ibus_sekka_factory`, `dict_from_skk`, `fulldict_db`, `events` (including `("forward", …)` via `_送り返し`), `preedit_attrs`, `aux_state`, `lookup_state` as T002 defined; no harness file changed.
- ✅ T004/IF7 — `current_aux` now fills (1) with `registration_line(ctx)` (engine.rs), ahead of the purge prompt, notice and guide; `free` stays false while registering so notices are held; `guide_step` returns `Keep` while `is_registering()`; the timer `fire` returns unless `is_registering()` is `Some(false)`. Emission order and no `Show*`/`Hide*` unchanged.
- ✅ T004/IF8 — `current_preedit` → `Preedit::registering(text, cursor, segment)`: cursor via `cursor_chars`, underline `[start, cursor)` only when segment ≥ 0 and start < cursor, other characters without attributes, mode still `PREEDIT_MODE_CLEAR`.
- ✅ T004/IF9 — `registration_line`: `format!("{reading} {prompt}")`, sent through `AuxText` without attributes; empty outside registration.
- ✅ T004/IF10 — the lookup table is still built from `current_page` in the same view (`test_登録中の候補ウィンドウは同時に出てEscはウィンドウだけを閉じる`); after Enter/Esc/Ctrl-G/FocusOut the view comes from libsekka's state (E4 tests above).

Warnings (non-blocking):
- none

Contract violations (blocking):
- none (commit touches the 5 declared files plus the task file; task-file change is `status`/`agent`/`base` and appended Log entries)

## T005 — SandS と sticky shift の行を、fcitx5 版の e2e/test_sands_sticky.py と同じ期待で e2e-ibus に足す（単打の送り返し・離しの順・sticky のキー）: pass

- ✅ T005/AC1 — `e2e-ibus/test_sands_sticky.py` `test_SC1_SandSでSpaceを押している間のkが大文字になり漢字に変換して確定できる`: preedit `K`, no commit or forward on the Space release, `anji` + Ctrl-J → `漢字`, Enter commits `["漢字"]` (same as fcitx5's `test_SC1_`). In `24 passed`.
- ✅ T005/AC2 — `test_M031_E1_SandSのSpaceの単打は…`: `_assert_forwarded_space_once` checks exactly two forwards, `(0x20, 57)`, FORWARD set and RELEASE clear on the first, both set on the second; no commit; autorepeat presses add nothing until the release; Space held + `k` → `K` with 0 forwards and no commit.
- ✅ T005/AC3 — `test_M031_E2_離しの順が押しの順と違っても…`: both release orders give preedit `aB`, no commit, 0 forwards (fcitx5 `test_E2_` expectation); `test_SC3_stickyのキーをセミコロンにすると…` (`;kanji` → `漢字`, `;;` → `;`) and fcitx5's `test_E8_`–`test_E14_` sticky rows. All in `24 passed`.
- ✅ T005/AC4 — whole e2e-ibus `264 passed`; commit 0b79221 touches only `e2e-ibus/test_sands_sticky.py` and the task file; `git diff --quiet f495727 -- e2e libsekka/src` in Verify. The Log lists the unmapped rows and reasons. Deviations judged: (1) Enter/Escape press answering FALSE where fcitx5 returns True + ForwardKey is IBus's way of handing the key to the app (same as the existing `test_conversion_table.py`), not a behaviour difference the user sees; (2) the `GetConfig` type/description half of `test_SC5_` is fcitx5 configuration-framework metadata that IBus has no counterpart for, and the 8 items/defaults are T006's scope; `ClientUnfocusCommit` is an fcitx5-only setup step; (3) E15 is ported with the same result, and the Log states that IBus cannot apply a setting change apart from a focus change. None of these narrows SC1's listed outcomes (commit text, Space forwarded once, shifted letters).
- ✅ T005/IF1, T005/IF2, T005/IF3, T005/IF4 — settings written only through `config=`/`write_config` + `focus_out`/`focus_in` (`_設定`), with the T001 names and file location.
- ✅ T005/IF5 — forward shape `(0x20, release keycode, 1<<25)` then `(…, (1<<25)|(1<<30))`, release answered TRUE, press-forward answered FALSE, as asserted above.
- ✅ T005/IF6, T005/IF7, T005/IF8, T005/IF9, T005/IF10, T005/IF11 — uses `("forward", …)` events, `ibus_env_factory(master_dict, config=…)` and `write_config` as defined; no harness change.

Warnings (non-blocking):
- none

Contract violations (blocking):
- none (commit touches the declared file plus the task file; task-file change is frontmatter fields and appended Log)

## T006 — IBus 版の設定ファイルの8項目・既定値・誤り・効く時期を、fcitx5 版の設定の E2E と同じ期待で e2e-ibus に足す: pass

- ✅ T006/AC1 — `e2e-ibus/test_config.py` `test_SC2_TriggerKey…`, `…HintKey…` (colon narrows, `;` does not), `…SelectionKeys…` (`hjkl;` → page_size 5, labels `h. `…, `k`/`;` pick), `…CandidateLayout…[Horizontal/Vertical]` (orientation 0/1), `…SandS…`, `…StickyShiftKey…`, `…DictionaryPath…`, `…UserDictionaryPath…` (sled `db` at the written path, none at the default). In `34 passed`.
- ✅ T006/AC2 — `test_M031_E5_設定ファイルが無い空のときは8項目すべて既定値で知らせは出ない[無い/0バイト/空白だけ]`: Ctrl-J converts and Ctrl+Space does not, `;` narrows, page_size 7 + `DEFAULT_LABELS` + vertical, Space press FALSE, no sticky, default user dictionary `db` exists, `_assert_no_notice` (no Notify, no aux notice), file bytes unchanged, no isolated `fcitx5` config dir.
- ✅ T006/AC3 — `test_M031_E6_キーの書き方の誤りは…` (`Control+nosuchkey`), `…選択キーにできない文字…[大文字/スペース/重なり]`, `…CandidateLayoutの知らない値…` (`Diagonal`): only that item falls back, the others written apply, one `Sekka: 設定に誤りがあります` with the item name in the body plus the aux notice (`_assert_config_notice`); `…JSONとして読めない設定は8項目すべて既定値で同じ知らせ[JSONでない/オブジェクトでない/UTF-8でない]`; `…型の誤り…` (body names SandS and TriggerKey, not StickyShiftKey).
- ✅ T006/AC4 — `test_M031_E7_打っている途中に書き換えても…` (mid-input rewrite: Ctrl-J still converts that input, table stays 7/default labels, reset does not re-read, next focus switches to Ctrl+Space and page_size 5); `…DictionaryPath…再起動から効く` and `…UserDictionaryPath…再起動から効く` (focus in/out twice keeps the old dictionary or location, `restart_engine()` switches). Note judged: after restart, "old dictionary no longer used" is checked with `Kandou` (old dictionary only, never typed) because `Kanji` was committed earlier and may be learned in the user dictionary. The custom-dictionary word `Tesuto` → `手簀斗` proves the new dictionary is used. This is a sound test design and keeps E7's check.
- ✅ T006/AC5 — whole e2e-ibus `271 passed`; commit 477efd8 touches only `e2e-ibus/test_config.py` and the task file.
- ✅ T006/IF1, T006/IF2, T006/IF3, T006/IF4 — tests write the 8 names/types per the contract, including BOM, unknown names (`test_SC2_BOM付きと知らない項目…`), 0-byte/blank, unreadable and rejected forms; key items on next focus, dictionary paths on restart.
- ✅ T006/IF5 — page_size = `SelectionKeys` length (7 default, 5 for `hjkl;`), orientation 1/0, labels from libsekka.
- ✅ T006/IF6, T006/IF7, T006/IF8, T006/IF9, T006/IF10, T006/IF11 — uses `ibus_env_factory`, `config=`, `notifications="reply"`, `restart_engine()`, `config_file`/`write_config`, `FakeNotificationDaemon.wait_for_count`/`notifications` as defined; no harness change.
- ✅ T006/IF12, T006/IF13, T006/IF14, T006/IF15, T006/IF16 — summary `Sekka: 設定に誤りがあります`, body with Rejected names and no values, aux `設定に誤りがあります` on the next press, and one notice per state (each E6 case asserts a single notification).

Warnings (non-blocking):
- none (the wave-1 warning about SIGTERM in `restart_engine()` does not affect T006: E7 checks the `db` file's presence and conversions, not words saved across the restart)

Contract violations (blocking):
- none (commit touches the declared file plus the task file; task-file change is frontmatter fields and appended Log)

## T007 — 手確認の手順書に M031 の行（単語登録・設定の変換キー・SandS・マスター辞書を外したときの通知）と記録欄・作者の返答の形を足し、IBus 版の使い方の文書に設定の項目と効く時期を書く: pass

- ✅ T007/AC1 — `ibus-sekka/docs/manual-check.md` rows `M031-RG-1` (aux `せっか 登録 `, the word in the preedit with only the current segment underlined, `Ka` then `蚊` only, cursor at the end, Enter commits with no newline, the next `Sekka` Ctrl-J gives the registered word), `M031-RG-2` (Esc and Ctrl-G return to the pre-C-r view, nothing enters the document), `M031-SS-1` (Space held + `k` → `K`, no space on release, Ctrl+Space converts), `M031-SS-2` (each tap gives exactly one space; "more than one / loops / stops" is 否). Expectations are written as "the first candidate at that time". The header note now says 「M031 から Ctrl-R（単語登録）を打つ」, and `M030-ED-5` keeps its record with an M030-era parenthetical added (the Approach authorized this). The Log has the check against SYNTHESIS, T001/T003/T004 contracts, fcitx5 `usage.md`/`e2e/test_word_registration.py`, and a libsekka C ABI run on SKK-JISYO.L from `/tmp`. Deviations judged: example word `石蚊` (the full dictionary's first candidates joined, not in the dictionary, so the registration's effect is visible) instead of the E2E's `石火` follows the same Surface contract walkthrough; JSON/terminal commands typed after switching to US with Super+Space is needed because Sekka would otherwise consume capitals and `"`.
- ✅ T007/AC2 — `M031-CF-1`: `$HOME/.config/ibus-sekka/config.json` with `{"TriggerKey": ["Control+space"], "SandS": true}`, no effect on save alone, effective after switching windows, Ctrl+Space converts and Ctrl-J does not, no notice. `ibus-sekka/docs/usage.md` gives the location (with XDG fallback), the 8 names/types/defaults (match T001's contract), when each applies (6 key items on next focus, 2 dictionary paths after `ibus restart`), rejected-value handling, the four notice sentences, and the IBus display for registration/SandS. `tools/tests/test_ibus_usage.py` (7 tests) in `43 passed`.
- ✅ T007/AC3 — `M031-NT-1`: `DictionaryPath` `/nonexistent/master-dict.db`, `ibus restart`, the GNOME notification `Sekka: マスター辞書が見つかりません` once, the same aux line on the first key, typing not stopped, no repeat after refocus, no typed text in either, and the restore step (back to the CF-1 JSON, `ibus restart`, `Nihongo` + Ctrl+Space → 日本語). Deviation judged: the Surface contract says 「変換しても漢字にならない」, but `Kanji` learned in RG/SS rows still converts from the user dictionary with no master dictionary (coder checked this against libsekka). Judging with the unlearned `Nihongo` guide `[にほんご]` (not `[日本語]`) keeps the observable "the master dictionary is missing". The row's success state (one notification, aux line, typing not stopped, no repeat) is unchanged, so this is a correction of an expectation that could not hold, not a weakening.
- ✅ T007/AC4 — `### M031 の記録` with all 12 items as separate lines (the 2 before-install items and the 3 uninstall items each on their own line), empty values, `#### 作者の返答の形` fenced `text` block with the 6 `id: 合否= / 備考=` lines plus the items, the timing (after all product tasks land, before final review), and posting to both the manual and the `wip/m031-ci` / milestone PR comments. No step touches host input-method settings (N5): the only `.config` paths are the VM's `~/.config/ibus-sekka/config.json`, and the doc says the disk image deletion removes it.
- ✅ T007/AC5 — Verify exit 0: target files `43 passed`, `tools/tests` `449 passed`. `test_no_host_input_method_settings` change judged: the literal bans on `~/.config/ibus`/`.config/ibus` were replaced by `re.search(r"\.config/ibus(?!-sekka\b)", text)`, which still fails on `.config/ibus`, `~/.config/ibus`, `.config/ibus/…` and any other `.config/ibus` suffix. It exempts only the distinct directory `.config/ibus-sekka` (the VM's own settings file, which INTENT N3/N5 allow). `.config/fcitx5`, `dconf`, `gsettings`, `--replace`, `dbus-run-session` and `nixos-rebuild switch` remain banned. This does not weaken the N5 host-safety check.
- ✅ T007/IF1, T007/IF2, T007/IF3, T007/IF4 — usage.md and CF-1/NT-1 carry the location, the 8 items/defaults, the error handling and when each item applies.
- ✅ T007/IF5, T007/IF6, T007/IF7, T007/IF8, T007/IF9 — the four fixed sentences with `Sekka: `, one notification per kind, the aux line joined by ` / ` until the preedit empties, once per state, and the timing are copied into usage.md and NT-1.
- ✅ T007/IF10, T007/IF11, T007/IF12 — RG-1/RG-2 and usage.md describe the word in the preedit with the `[segment, cursor)` underline and cursor, the aux `読み 登録 `, and the view after Enter/Esc/Ctrl-G.
- ✅ T007/IF13, T007/IF14, T007/IF15 — the 6 rows in order after the M030 rows, 5 columns, 合否/備考 empty; the `### M031 の記録` items; the `#### 作者の返答の形` block.

Warnings (non-blocking):
- `ibus-sekka/docs/usage.md` links to `../../fcitx5-sekka/docs/usage.md`, which resolves in the monorepo but not in a standalone ibus-sekka public mirror. Publishing is M032's scope; the link should be rewritten there.

Contract violations (blocking):
- none (commit touches the 4 declared files plus the task file; task-file change is frontmatter fields and appended Log)

## T008 — 憲章 III の IBus の節に、エラーの伝え方（通知の手段・知らせる範囲・通知が届かないときの代わり）を書き、版を 6.6.0（MINOR）に上げる: pass

- ✅ T008/AC1 — `.specify/memory/constitution.md` III IBus section: scope (master missing/unopenable, user dictionary unopenable including when fcitx5-sekka holds it, settings unreadable/rejected) with MUST; means (session-bus `org.freedesktop.Notifications` `Notify` on a connection separate from the IBus bus, MUST NOT wait for a reply or block keys/startup, no IBus `SendMessage`); fallback (aux `UpdateAuxiliaryText` short notice on the first key, MUST); once until the state changes (MUST NOT repeat); notice text holds only kind and remedy, no keys/preedit/dictionary contents (MUST NOT). The pending sentence 「M031の改訂で足す」 is gone (Verify grep).
- ✅ T008/AC2 — footer `**Version**: 6.6.0 | **Ratified**: 2026-03-03 | **Last Amended**: 2026-12-21`; the sync report reads `6.5.0 → 6.6.0（MINOR: …）`. The Verify's Python comparison (strip header comment, the III IBus section and the version line, compare to f495727) passed with exit 0 (ledger entry for 83f84d1, result pass). Text is Japanese, as the constitution requires.
- ✅ T008/IF1 — Interface contract is `None`; no other task depends on it.

Warnings (non-blocking):
- none

Contract violations (blocking):
- none (commit touches the declared file plus the task file; task-file change is frontmatter fields and appended Log)

## Intent coverage

### SC1 — 隔離した ibus-daemon の E2E で、fcitx5-sekka の `docs/usage.md` の単語登録（Ctrl-R、送り仮名付き、入れ子、登録中の カーソルと下線、Enter・Esc・Ctrl-G・フォーカスの移動）・SandS・sticky shift の行が、fcitx5 版の E2E と同じ結果になる （確定の文、登録した語が次の変換の第1候補になること、SandS の Space の単打で Space のキーが1回だけアプリへ送り返される こと、Shift の効いた文字）。登録中の表示は、プリエディットが組み立て中の語（今打っている区切りに下線、カーソル付き）、 候補の上の1行（補助の文字）が「読み 登録 」（入れ子では libsekka のプロンプトのとおり）。: pass
- ✅ Registration (T004): `test_word_registration.py` and `test_registration_cursor.py` `35 passed`; commit text, next-first-candidate, okurigana `*` readings, nesting, cursor/underline `[segment, cursor)`, Enter/Esc/Ctrl-G/FocusOut, all through an isolated ibus-daemon. The aux is `読み 登録 `, and in nesting it is the reading followed by libsekka's prompt verbatim (fcitx5's no-preedit composition, per the user ruling 「登録の表示」). SandS/sticky (T005): `test_sands_sticky.py` `24 passed` with fcitx5's `test_SC1_`–`test_SC5_`/`test_E1_`–`test_E15_` ported. Whole suite `277 passed` at the last wave-2 land; CI e2e-ibus job 156271742826 success.
- ✅ E1 (held-out, `e2e-ibus/test_sands_sticky.py`): `test_M031_E1_SandSのSpaceの単打は押しと離しを1回ずつ送り返し押したままの英字は大文字でSpaceを送らない` — in T005 Verify `24 passed`, exit 0.
- ✅ E2 (held-out, `e2e-ibus/test_sands_sticky.py`): `test_M031_E2_離しの順が押しの順と違っても英字の押しの時点でSpaceが押されているかで決まる` — in T005 Verify `24 passed`, exit 0.
- ✅ E3 (held-out, `e2e-ibus/test_word_registration.py`): `test_M031_E3_送り仮名付きの登録は…`, `test_M031_E3_フル辞書の送り仮名付きの変換から入った登録の読みは星印付き[ShiraBeru/kanJi]`, `test_M031_E3_再帰登録で石を登録してから石火を登録する`, `test_M031_E3_再帰登録の内側の取消は外側のCtrlRの直前に戻る` — in T004 Verify `35 passed`, exit 0.
- ✅ E4 (held-out, `e2e-ibus/test_word_registration.py`): `test_M031_E4_EscとCtrlGの取消は…[Esc/Ctrl-G]`, `test_M031_E4_語を組み立てずにEnterしても…`, `test_M031_E4_登録中のフォーカスの移動は何も出さずに終わり登録もしない` — in T004 Verify `35 passed`, exit 0.
- ✅ N1 (judgment): T004 adds no log statement; the engine module doc now lists registration reading/word among things never logged; every registration E2E asserts the daemon log holds none of the typed/registered strings.
- ✅ N2 (judgment): the engine only reads `is_registering`/`registration_reading`/`registration_prompt`/`registration_segment_start`/`preedit`/`preedit_cursor_pos` and copies them. Start, steps, commit, cancel, the empty-Enter behaviour and SandS/sticky decisions all come from libsekka's return values; T005 changes no engine code.

### SC2 — 隔離した ibus-daemon の E2E で、IBus 版の設定ファイルに書いた fcitx5 版と同じ8項目（`DictionaryPath`・ `UserDictionaryPath`・`TriggerKey`・`SandS`・`StickyShiftKey`・`HintKey`・`SelectionKeys`・`CandidateLayout`、名前と 既定値は fcitx5 版・Windows 版と同じ）が効く: 変えた変換キーで変換でき、キーの設定は次にフォーカスしたときから、 辞書の場所2つはエンジンの再起動から効く。設定ファイルが無ければ既定値で動く。: pass
- ✅ T006 `test_config.py` `34 passed` (each of the 8 items takes effect, key items from the next focus, dictionary paths from `restart_engine()`, defaults without a file); whole suite `271 passed`; CI e2e-ibus success. T007 adds the `M031-CF-1` row and `ibus-sekka/docs/usage.md` (`test_ibus_usage.py` green). The author's walkthrough record for the "IBus 版の設定" surface is T009's (wave 3), not judged here.
- ✅ E5 (held-out, `e2e-ibus/test_config.py`): `test_M031_E5_設定ファイルが無い空のときは8項目すべて既定値で知らせは出ない[無い/0バイト/空白だけ]` — in T006 Verify `34 passed`, exit 0.
- ✅ E6 (held-out, `e2e-ibus/test_config.py`): the five `test_M031_E6_…` tests (key syntax, selection characters, unknown layout, unreadable JSON, wrong type) — in T006 Verify `34 passed`, exit 0.
- ✅ E7 (held-out, `e2e-ibus/test_config.py`): `test_M031_E7_打っている途中に書き換えても…`, `test_M031_E7_DictionaryPath…`, `test_M031_E7_UserDictionaryPath…` — in T006 Verify `34 passed`, exit 0.
- ✅ N3 (judgment): T006 writes settings only through `config=`/`write_config` under the isolated `XDG_CONFIG_HOME`, and asserts that no isolated `fcitx5` config dir is created (`_assert_no_fcitx5_config`). No wave-2 diff adds `os.environ`, `expanduser`, `Path.home`, `dbus-run-session` or `--replace` to e2e-ibus (grep). The manual rows touch only the VM's `~/.config/ibus-sekka/`.

### SC3 — 隔離した ibus-daemon の E2E で、マスター辞書が無い・開けない、ユーザー辞書を開けない、設定に受け付けない値がある とき、打鍵が黙って素通しにならず、`org.freedesktop.Notifications` の通知が1回送られ、最初の打鍵で候補の上の1行に 短い知らせが出る。同じ知らせは状態が変わるまで繰り返さない。: pass
- ✅ Wave-2 portion (T007/AC3): `M031-NT-1` row with the notification, aux line, no repeat and restore step; usage.md's notice table. The E2E for SC3 is T003's (wave 1, judged pass in wave-1.cycle1): `test_dict_error_notification.py` `7 passed`. It stays green in wave 2 inside the whole-suite runs (`264`/`271`/`277 passed`, T004 regression Verify of T003 exit 0) and CI e2e-ibus 156271742826. The T004 engine change keeps notices held while registering (`free` false) and is covered by the T003 regression run.
- ✅ E8 (held-out, `e2e-ibus/test_dict_error_notification.py`): `test_M031_E8_…` ×2 PASSED in the T003 Verify (wave 1); green in T004's regression Verify of T003 (`277 passed`, exit 0).
- ✅ E9 (held-out, `e2e-ibus/test_dict_error_notification.py`): `test_M031_E9_…[黙る/持ち主なし]` PASSED in the T003 Verify; green in T004's regression Verify of T003.
- ✅ E10 (held-out, `e2e-ibus/test_dict_error_notification.py`): `test_M031_E10_…` PASSED in the T003 Verify; green in T004's regression Verify of T003.
- ✅ N4 (judgment): NT-1 and usage.md state that notices hold only kind and remedy, with no typed text, once per state; T006's E6 tests assert a single notification per error state and the body names items, not values.

### SC4 — IBus が既定のデスクトップの仮想環境で、作者がテキストエディタで単語登録（Ctrl-R で語を組み立てて Enter、登録中の 下線が見える）と SandS（Space を押しながらの大文字、Space の単打で空白）を確かめ、設定ファイルで変えた変換キーが 効くこと（IBus 版の設定）と、マスター辞書を外したときにデスクトップの通知が出ること（デスクトップの通知）を 確かめる。: pass
- ✅ Wave-2 portion only (T007/AC1, AC4): the manual has the M031 rows RG-1, RG-2, CF-1, SS-1, SS-2, NT-1, the empty record section, and the author's reply form, and their expectations match PLAN's Surface contract walkthroughs (with the justified NT-1/RG-1 adjustments above). The author's run and record (E11, held-out in `tools/tests/test_ibus_manual_check.py`) belong to T009 in wave 3 and are not judged here.
- ✅ N5 (judgment): no step touches host `~/.config/ibus`, `~/.config/fcitx5` or dconf. The before-install and uninstall items are kept on separate lines, the VM settings file goes away with the disk image, and `test_no_host_input_method_settings` still bans `.config/ibus` (only `.config/ibus-sekka` is allowed).

### SC6 — 憲章 III の IBus の節に、エラーの伝え方（通知の手段・知らせる範囲・通知が届かないときの代わり）が書かれ、憲章の版が MINOR で上がる。: pass
- ✅ T008/AC1–AC2: the III IBus section has means, scope and fallback as MUST/MUST NOT; version 6.5.0 → 6.6.0 (MINOR) with the sync report; Verify exit 0. E13 is dismissed.
- ✅ N7 (judgment): the Verify's normalized comparison against f495727 proves no change outside the III IBus section, the version line and the header comment. The fcitx5-sekka and windows-sekka rules and the other principles are unchanged.

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye: SC4 and the surface walkthroughs for SC2 and SC3 pass here only for the wave-2 deliverables (the manual rows, record section and reply form). The author's VM run and its record (E11) are T009's in wave 3 and need the author's PR comment first. `ibus-sekka/docs/usage.md` links to `../../fcitx5-sekka/docs/usage.md`, which will not resolve in the ibus-sekka public mirror; fix it in M032. CI evidence: run 50644445740 (head b671b4d, all of wave 2) success, all 12 jobs ✓ (re-read with `gh run view`), including e2e-ibus 156271742826 and ibus-sekka 156271742907.
