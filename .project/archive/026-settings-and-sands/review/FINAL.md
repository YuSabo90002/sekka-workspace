# Final Review — sekka-fcitx5 M026 settings-and-sands

<!-- Final integration reviewer. Surface walkthroughs are performed by the author in the
     Windows 11 / x64 VM (WinBoat); this review judges them from the transcribed record in
     windows-sekka/docs/manual-check.md (「M026 の SandS の先行確認」「M026 の確認の表」
     「M026 の先行確認の記録」「M026 の記録」), as PLAN.md's Surface contract comment directs.
     Held-out test evidence: the project Verify ledger entry for 5dab87d (exit 0, result pass,
     .project/build/verify-ledger.jsonl, gap view .project/review/final-gap-1.md) and the
     Windows CI run 48906802794 (head 058801b, conclusion success; every change after 058801b
     is documentation / .project only — `git diff --stat 058801b HEAD` lists only .project/,
     .specify/memory/constitution.md, CLAUDE.md, windows-sekka/docs/{manual-check,settings}.md). -->

Reviewed HEAD: 5dab87dfa65799cae1f165b5b92f8653df24f704
Overall verdict: pass

## Success criteria

### SC1 — 設定のダイアログで変換キーを Ctrl-J から別のキー（例: Ctrl-O）に変えて保存すると、メモ帳を開き直さずに次の打鍵から `Kanji` + 新しいキー → 漢字 になり、Ctrl-J では変換されない。辞書のパスを変えて保存したときも次の打鍵から新しい辞書で変換し、開けないパスのときは前の辞書のまま変換を続けて利用者に知らせる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残す。

- **Verdict**: met
- **Surface**: 設定のダイアログ
- **Check**: Author's walkthrough of the 設定のダイアログ surface (PLAN Surface contract steps 2–4) in the Win11 VM with the artifacts of CI run 48906802794, transcribed to manual-check.md rows M026-SC1-1, M026-SC1-2 (E2), M026-E3, M026-SC1-3, M026-SC1-4, M026-N7 and 「M026 の記録」; re-read by this reviewer. Held-out tests re-read from recorded output: E1 `e1_empty_trigger_keys_*`/`e1_unreadable_trigger_keys_*`, E2 `e2_two_trigger_keys_*`/`e2_sticky_over_hint_*`/`e2_trigger_and_selection_key_*`, E3 `e3_reload_while_typing_*`, E4 `e4_dictionary_path_*`/`e4_keys_do_not_wait_for_a_dictionary_being_opened_in_process`. N7 judged by reading `windows-sekka/settings/src/capture.rs`.
- **Observed**: Dialog changed trigger key to `Control+o`, saved, and in the still-open Notepad `Kanji` + Ctrl-O → 第1候補, Ctrl-J did not convert (M026-SC1-1 合); two keys both convert (M026-SC1-2 合, E2); dictionary path change keeps converting and the server released the old file (M026-SC1-3 合); unopenable path keeps the previous dictionary and shows the one-line popup once (M026-SC1-4 合). Record: 日付 2026-12-12, ビルド 26200.10248, run 48906802794, 20 rows 合 (E7 record-only). E1: `e1_empty_trigger_keys_in_process`/`e1_unreadable_trigger_keys_in_process ... ok` (ledger 5dab87d) and `pipe::e1_empty_trigger_keys_over_the_pipe`/`pipe::e1_unreadable_trigger_keys_over_the_pipe ... ok` (Windows CI); E2: `e2_two_trigger_keys_*`, `e2_sticky_over_hint_*`, `e2_trigger_and_selection_key_*` ok in both; E3: `e3_reload_while_typing_in_process ... ok` and `pipe::e3_reload_while_typing_over_the_pipe ... ok` — the manual row M026-E3 was passed by user ruling 2026-12-12 「(1)」 because the TIP ends the composition on focus-out (expectation corrected; preedit retention proven by the e3_ test); E4: `e4_dictionary_path_in_process`, `e4_keys_do_not_wait_for_a_dictionary_being_opened_in_process`, `pipe::e4_dictionary_path_over_the_pipe ... ok`. N7: `capture.rs:103 is_reserved` refuses any Super/LWIN/RWIN key and Alt+Tab with the message 「このキーは Windows が先に使うので設定できません…」 (capture.rs:81), unit tests at capture.rs:213–226; manual row M026-N7 合 (Win+J taken by the OS, not added; ruling 2026-12-12 「(1)」), so an OS-reserved key is never silently saved.
- **Reference**: windows-sekka/docs/manual-check.md:628–634, 720–731; .project/build/verify-ledger.jsonl (commit 5dab87d); gh run 48906802794 job "windows-sekka (Rust, Windows)"; windows-sekka/settings/src/capture.rs:81,103–108
- **Finding**: none
- **Fix direction**: none

### SC2 — 設定のダイアログで SandS を ON にすると、メモ帳と Edge で、スペースを押したまま `k` → スペースを離す → `anji` + Ctrl-J → 漢字、スペースだけを押して離す → 空白が1つ入る（押しっぱなしのリピートでも1つ）、が fcitx5-sekka の README の SandS の節と同じ結果になる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残す。

- **Verdict**: met
- **Surface**: Win11 仮想環境のメモ帳
- **Check**: Author's walkthrough of the Win11 仮想環境のメモ帳 surface (step 1) and the Edge SandS row, transcribed to manual-check.md rows M026-SC2-1, M026-SC2-2, M026-SC2-3, M026-E6, M026-E7 and the early check M026-W1-1..7 (run 48827292243, after T012); re-read by this reviewer. Held-out: E6 `capi::tests::e6_*` and `e6_sands_*`; E7 `e7_sands_tap_commits_without_giving_back_in_cuas`. N4 judged by `grep -rn 'SendInput\|keybd_event' windows-sekka`.
- **Observed**: Dialog SandS ON + save; Notepad Space-held `k` → `K`, `anji` + Ctrl-J → 第1候補 (M026-SC2-1 合); tap → one space, held repeat → one space (M026-SC2-2 合); Edge same results, no scroll (M026-SC2-3 合); early check W1-1..7 all 合 on run 48827292243 (head ac9fb52). E6: ledger `capi::tests::e6_on_commits_one_space_for_a_tap_even_after_auto_repeat`, `e6_press_forwards_are_unchanged_when_on`, `e6_off_keeps_the_release_forward_of_a_space_tap`, `e6_a_key_pressed_while_space_is_held_gives_no_space_either_way`, `e6_sands_in_process ... ok`, Windows CI `pipe::e6_sands_over_the_pipe ... ok`; manual M026-E6 合. E7: `e7_sands_tap_commits_without_giving_back_in_cuas ... ok` (ledger and Windows CI); manual M026-E7 record-only: 「各テストの期待値の通り」 (pass/fail deferred to M027 per INTENT E7). N4: SendInput appears only in `windows-sekka/tsf-testhost/` (the non-gate test host, unchanged since base 06c39c3); none in tip/server/settings/config, so no key injection in the product.
- **Reference**: windows-sekka/docs/manual-check.md:589–595, 636–640, 708–731; .project/build/verify-ledger.jsonl (5dab87d); gh run 48906802794; libsekka/src/capi.rs (process_release, `release_forward_as_text`)
- **Finding**: none
- **Fix direction**: none

### SC3 — 設定のダイアログで sticky shift のキーを設定すると、メモ帳と Edge で、そのキー → `kanji` + Ctrl-J → 漢字、そのキーを2回 → そのキーの文字が1つ入る、が fcitx5-sekka の README の sticky shift の節と同じ結果になる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残す。

- **Verdict**: met
- **Surface**: Win11 仮想環境の Edge
- **Check**: Author's walkthrough of the Win11 仮想環境の Edge surface (steps 1–2), transcribed to manual-check.md rows M026-SC3-1 (Notepad), M026-SC3-2 (Edge), M026-E8; re-read by this reviewer. Held-out: E8 `e8_sticky_shift_*`/`e8_sticky_over_the_default_hint_key_*`; E9 `capi::tests::e9_*`.
- **Observed**: Sticky key `;` captured as `semicolon` and saved; `;` `kanji` + Ctrl-J → `Kanji` → 第1候補; `;` twice → one `;` (M026-SC3-1 合, M026-SC3-2 合 in Edge); BackSpace after `;` only cancels sticky, sticky beats hint (M026-E8 合). E8: `e8_sticky_shift_in_process`, `e8_sticky_over_the_default_hint_key_in_process ... ok` (ledger), `pipe::e8_sticky_shift_over_the_pipe ... ok` (Windows CI). E9: `capi::tests::e9_reads_keys_written_the_fcitx5_way`, `e9_reading_keeps_the_case_as_written_and_normalizes_to_one_key`, `e9_unreadable_strings_return_0_and_write_nothing`, `e9_every_keysym_of_the_windows_key_mapping_reads_back_from_its_name ... ok` (ledger 5dab87d).
- **Reference**: windows-sekka/docs/manual-check.md:641–643, 720–731; .project/build/verify-ledger.jsonl (5dab87d); gh run 48906802794
- **Finding**: none
- **Fix direction**: none

### SC4 — 設定のダイアログで選択キーを数字に、候補の配置を横に変えると、次の候補ウィンドウから1ページ10件・数字のラベル・横並びになり、横並びでも候補をクリックで選べる。ヒントのキーを空にするとヒントの絞り込みが効かなくなる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残す。

- **Verdict**: met
- **Surface**: Win11 仮想環境のメモ帳
- **Check**: Author's walkthrough of the Win11 仮想環境のメモ帳 surface (step 2), transcribed to manual-check.md rows M026-SC4-1, M026-SC4-2; re-read by this reviewer. Held-out: E11 `candidate_layout::tests::e11_*`. N1 judged by reading `windows-sekka/tip/src/tsf/popup.rs` candidate_rows and grepping tip/src for sort/retain/filter on candidates.
- **Observed**: Selection keys `1234567890` + 横: one-row window, labels `1.`〜`0.`, 10 per page, `2` selects, click selects, click between candidates / on page counter does nothing (M026-SC4-1 合); empty hint key → `Kandou;aida` + Ctrl-J not narrowed (M026-SC4-2 合). E11: `e11_horizontal_point_in_a_candidate_gives_its_index`, `e11_horizontal_gap_counter_padding_and_outside_select_nothing`, `e11_horizontal_later_page_gives_absolute_indexes`, `e11_horizontal_under_header_lines_after_the_header`, `e11_vertical_matches_the_old_lookup_by_y ... ok` (ledger and Windows CI). N1: popup.rs:394–410 maps `page.candidates.iter().enumerate()` with `page.labels.get(position)` in the server's order for both layouts; no sort/retain/filter over candidates in tip/src (only Option::take/filter elsewhere); the manual row records 「候補の並びは縦のときと同じ（libsekka の順のまま、並べ替え・省きが無い）」 合.
- **Reference**: windows-sekka/docs/manual-check.md:644–645; windows-sekka/tip/src/tsf/popup.rs:18,383–410; windows-sekka/tip/src/candidate_layout.rs; .project/build/verify-ledger.jsonl (5dab87d)
- **Finding**: none
- **Fix direction**: none

### SC5 — 設定ファイルが無い状態では fcitx5-sekka と同じ既定値で動き、ダイアログで保存すると `%APPDATA%\Sekka\config.json` ができる。ダイアログは不正な値を保存しない。手で書いた不正な値（読めないキーの文字列・範囲外の選択肢・壊れた JSON）は、その項目（壊れた JSON は全項目）が既定値に戻され、接続中の TIP が次の打鍵で入力位置の近くのポップアップに日本語の1行で1回知らせる（同じ知らせは直すまで繰り返さない）。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残す。

- **Verdict**: met
- **Surface**: 設定のダイアログ
- **Check**: Author's walkthrough of the 設定のダイアログ surface (steps 1, 4), transcribed to manual-check.md rows M026-SC5-1..4; re-read by this reviewer. Held-out: E13 `e13_*`, E14 `e14_*`, E15 `e15_*` (windows-sekka/config/tests/config.rs). N2 judged by grepping config/server/settings/tip src for println/eprintln/log/OutputDebugString/fs::write/File::create/network; N5 by `grep sekka.config windows-sekka/tip/Cargo.toml` and grepping tip/src for config.json/APPDATA/Reg* calls.
- **Observed**: No config.json → dialog shows fcitx5-sekka defaults (Control+j, SandS off, sticky なし, hint semicolon, asdfjkl, 縦), conversion works (M026-SC5-1 合); save creates `%APPDATA%\Sekka\config.json` with the 8 names (M026-SC5-2 合); empty trigger list refused with message, file unchanged (M026-SC5-3 合); hand-written `Ctrl+;`/`qwerty` → those items default, popup 「Sekka: 設定（config.json）の HintKey・SelectionKeys が正しくないので既定値を使っています」 once; broken JSON → all defaults, popup once, not repeated (M026-SC5-4 合). E13: `e13_a_missing_file_gives_the_defaults_untold`, `e13_an_empty_or_broken_file_is_unreadable_and_told`, `e13_a_missing_item_takes_its_default_untold`, `e13_an_invalid_item_alone_takes_its_default_and_is_told ... ok`; E14: `e14_a_file_with_a_bom_is_read`, `e14_paths_with_japanese_and_spaces_are_kept_as_they_are`, `e14_unknown_names_are_ignored_untold ... ok`; E15: `e15_a_reader_sees_a_whole_file_while_another_thread_saves`, `e15_the_later_save_wins`, `e15_a_save_leaves_no_temporary_file_and_loads_back ... ok` (ledger 5dab87d). N2: only stdout outputs are `eprintln!` "runs on Windows only" in the non-Windows main stubs (server/src/main.rs:41, settings/src/main.rs:24); file writes are config.json via temp + rename (config/src/lib.rs:448–457); other fs::write hits are inside `#[cfg(test)]` modules; no logging or network crates/calls. N5: tip/Cargo.toml has no sekka-config dependency; tip/src has no config.json/APPDATA reference; its only registry code is the unchanged COM registration in tip/src/register.rs (no diff vs base 06c39c3); layout and notices arrive via protocol v4 (`CandidatePage.layout`, `Output.notice`).
- **Reference**: windows-sekka/docs/manual-check.md:626–627, 633, 635; windows-sekka/config/src/lib.rs:394–457; windows-sekka/config/tests/config.rs; .project/build/verify-ledger.jsonl (5dab87d)
- **Finding**: none
- **Fix direction**: none

### SC6 — `capi.rs` の単体テストがキーの文字列の読み取りと、離しの時点の転送を文字の確定に替える設定を確かめ、Windows の CI のジョブ（設定の読み込み・読み直し・不正な値・SandS・sticky shift の打鍵列を含むサーバの統合テスト）と Linux の既存の CI のジョブ（fcitx5-sekka の GoogleTest と E2E を含む）が緑のまま。

- **Verdict**: met
- **Check**: `gh run view 48906802794 --json headSha,conclusion,jobs`; `gh run view 48906802794 --log` (grep for windows-sekka server integration tests); project Verify ledger entry for 5dab87d (not re-run); `git diff --stat 06c39c3e0ca17d9d744107247870c05b4a1c1427 HEAD -- fcitx5-sekka e2e libsekka`; `grep -rn 'release_forward\|key_from_string' fcitx5-sekka`.
- **Observed**: capi.rs unit tests `e9_*` (key strings) and `e6_*` (release forward as text) ok in ledger 5dab87d. Run 48906802794 (head 058801b, conclusion success): libsekka (Rust, Windows), windows-sekka (Rust, Windows), libsekka (Rust), fcitx5-sekka (C++), e2e (isolated fcitx5), nix, commitlint, tools tests all success; TSF test host spike failure is not a gate (INTENT Constraints). Windows server integration over the real pipe: `pipe::e1_*`, `pipe::e2_*`, `pipe::e3_reload_while_typing_over_the_pipe`, `pipe::e4_dictionary_path_over_the_pipe`, `pipe::e6_sands_over_the_pipe`, `pipe::e8_sticky_shift_over_the_pipe`, `pipe::e16_previous_version_is_refused_over_the_pipe ... ok`. Commits after 058801b change only docs/.project. Project Verify at 5dab87d exit 0 incl. ctest and `398 passed` E2E (final-gap-1.md pass). E16: `e16_previous_version_is_refused_in_process ... ok` (ledger), `pipe::e16_previous_version_is_refused_over_the_pipe ... ok` (Windows CI), TIP side `e14_version_error_passes_keys_and_tells_once ... ok`, manual M026-E16 合. N6: no diff under fcitx5-sekka/ or e2e/ since base 06c39c3 (project Verify ends with `git diff --quiet 06c39c3… -- fcitx5-sekka e2e`); libsekka diff only adds `sekka_key_from_string` and `sekka_context_set_release_forward_as_text`, `release_forward_as_text: false` in `sekka_context_new`; fcitx5-sekka never calls either.
- **Reference**: gh run 48906802794; .project/build/verify-ledger.jsonl (5dab87d); .project/review/final-gap-1.md; libsekka/src/capi.rs (`sekka_context_new`, `sekka_key_from_string`, `sekka_context_set_release_forward_as_text`)
- **Finding**: none
- **Fix direction**: none
