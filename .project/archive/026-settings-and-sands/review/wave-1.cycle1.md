# Review — wave 1, cycle 1

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 6

Inspection mode: immutable patch. Each task was judged from `git show` of its proven landing commit in the review sidecar at d584af2. Identity: the parents of 145c8a6, c8e9a92, 3ea183c and 54167ed are the recorded bases or `build:` ledger commits that touch only `.project/` (a2c2ffd, e970ff5, ac9fb52). The parent of 41c1d31 is its base f69aeb3. The parent of 1a25348 is 8be26f8, and `git diff --stat f69aeb3 8be26f8 -- libsekka` is empty, so the T001 patch blobs at base equal the landing blobs. Verify evidence comes from the orchestrator's isolated runs: `.project/build/verify-ledger.jsonl` (T002, T003, T004, T005, T012: result pass, exit 0) and `.git/gsd-path/dispatch/gsd-path-M026/T001/attempt-1/verify.json` (exit 0, stdout ends `ok`). T001 has no ledger row. Windows evidence comes from the Windows CI run 48827292243 at ac9fb52 (`windows-sekka (Rust, Windows)` job success); its job log was read with `gh run view --log`.

## T001 — libsekka の C ABI にキーの文字列（fcitx5 の書き方）を (keysym, modifiers) に読む関数と、離しの時点の素通しを文字の確定に替える設定（既定は off）を足し、capi.rs の単体テストと日英の README とヘッダの確かめを付ける: pass

- ✅ T001/AC1 — The isolated Verify (exit 0) lists and passes `capi::tests::e9_reads_keys_written_the_fcitx5_way`, `e9_reading_keeps_the_case_as_written_and_normalizes_to_one_key`, `e9_unreadable_strings_return_0_and_write_nothing` and `e9_every_keysym_of_the_windows_key_mapping_reads_back_from_its_name` (4, at least 3 required). In the 1a25348 tests: `Control+j` reads as (0x6A, CTRL), `Control+J` as (0x4A, CTRL) with an equal `normalize_key`, `return` and `control+j` read as None, and every keysym of the table reads back. E9 held-out: pass.
- ✅ T001/AC2 — `process_release` in `libsekka/src/capi.rs` (1a25348, `SpaceTap` arm) clears `forward_key` and calls `commit_alt_passthrough_char(' ')` only when `release_forward_as_text` is on. The press path is untouched, the field defaults to false in `sekka_context_new`, and it is copied into the `query_key_event` fork. The Verify passes the 5 `e6_` tests: off keeps the forward, on commits one space even after auto-repeat, a key while Space is held gives no space, a tap with a preedit gives the off result with the forward turned into a space, and press forwards are unchanged. The E6 held-out libsekka part passes.
- ✅ T001/AC3 — Both READMEs (ja/en) document the two functions with the same content (diff read). `tests/c/header_check.c` calls both functions. The Verify ran cinstall, the `cc -fsyntax-only` header check, the installed-header grep, fmt, host and x86_64-pc-windows-msvc clippy and `cargo test`, and ended with `ok`. The diff of capi.rs changes no existing test expectation. `git diff --stat 06c39c3 d584af2 -- fcitx5-sekka e2e` is empty (N6).
- ✅ T001/IF1 — `sekka_key_from_string(text: *const c_char, out_keysym: *mut u32, out_modifiers: *mut u32) -> c_int` and `sekka_context_set_release_forward_as_text(ctx: *mut SekkaContextFfi, enabled: c_int) -> c_int` match the contract signatures. Both use `catch_unwind` and return 0 for NULL. They are added only, and no existing signature changed.

Warnings (non-blocking):
- none

## T002 — 設定ファイル %APPDATA%\Sekka\config.json を読み・確かめ・書く crate sekka-config を作り、サーバが起動で設定を読んで全 context に当て（離しの時点の素通しを文字の確定に替える設定は必ず on）、設定の読み込みの単体テストと SandS・sticky・変換キーの打鍵列のサーバの統合テストを足す: pass

- ✅ T002/AC1 — `windows-sekka/config/src/lib.rs` defines the contract API, and the Verify passes the `e13_` tests (5), the `e14_` tests (3 config tests), the `e15_` tests (4) and `start_reads_the_settings_saved_before_in_process`. The same tests pass on Windows in Windows CI run 48827292243 at ac9fb52 (`windows-sekka (Rust, Windows)` job success). The only filesystem calls in config/src are a read, `create_dir_all`, a temp-file write, `rename` and `remove_file`, and there is no print or log (N2). E13/E14/E15 held-out: pass.
- ✅ T002/AC2 — `Session::apply` (`server/src/session.rs`) applies `TriggerKey` through `parse_key` and `sekka_context_set_trigger_keys`. The `trigger_key_in_process`, `e1_empty_trigger_keys_in_process`, `e1_unreadable_trigger_keys_in_process` (the notice names `TriggerKey`), `e2_two_trigger_keys_in_process`, `e2_sticky_over_hint_in_process` and `e2_trigger_and_selection_key_in_process` tests pass in the Verify, and their `over_the_pipe` versions pass on Windows. E1/E2 held-out: pass.
- ✅ T002/AC3 — `apply` always calls `sekka_context_set_release_forward_as_text(self.ctx, 1)`. `e6_sands` asserts that a tap release gives `Verdict::Eat` with `eaten`, `!forward` and `commit == " "`, that a held Space with 3 presses commits one space, that Space+Enter, Space+`1` and Space+`;` give no space, that a tap with a preedit gives the commit and then one space, and that Tab and Enter with a preedit still forward. It passes in the process (Verify) and over the pipe (Windows). E6 held-out (server part): pass. Outside tsf-testhost, `git grep SendInput\|keybd_event` in windows-sekka finds nothing (N4).
- ✅ T002/AC4 — `e8_sticky_shift` covers `;kanji` + Ctrl-J giving 漢字, `;;` giving the preedit `;` and Enter committing one `;` (N8), and BackSpace after `;` cancelling only the sticky key. `e8_sticky_over_the_default_hint_key` passes in the Verify, and `e8_sticky_shift_over_the_pipe` passes on Windows. E8 held-out: pass.
- ✅ T002/AC5 — `server/tests/settings.rs` has a `#[cfg(windows)] mod pipe` with 12 tests over the pipe, including `selection_digits` (10 per page, digit labels) and `hint_off`. All pass in Windows CI run 48827292243 at ac9fb52 (`windows-sekka (Rust, Windows)` job success). The existing sessions, candidates, registration and `tip/tests/client.rs` tests pass, and the only change to `client.rs` is one `settings:` field. The Verify ran fmt, host, x86_64 and i686 clippy and `cargo test --workspace`, with exit 0 and no `FAILED`.
- ✅ T002/IF1 — The contract names the T001 functions. T002 calls `capi::sekka_key_from_string` in `parse_key` (config/src/lib.rs:326) and `sekka_context_set_release_forward_as_text` in `Session::apply`. Every `unsafe` block in config/src and session.rs has a `// SAFETY:` comment and wraps only a libsekka C ABI call.
- ✅ T002/IF2 — The workspace members gain `config` and keep `settings` (145c8a6 Cargo.toml), and no other member changed.
- ✅ T002/IF3 — The crate `sekka-settings`, defined by T003, is unchanged by 145c8a6: there is no diff under `windows-sekka/settings`. Its evidence is under T003.
- ✅ T002/IF4 — The crate `sekka-config` (`windows-sekka/config`) builds the lib `sekka_config`, which the server's Cargo.toml depends on.
- ✅ T002/IF5 — The CI import check covers `target/release/sekka-settings.exe` (41c1d31 ci.yml, and the Windows CI run 48827292243 log line `target/release/sekka-settings.exe imports:`), and 145c8a6 does not touch ci.yml.
- ✅ T002/IF6 — The `sekka-config` API is in config/src/lib.rs: `FILE_NAME`, `default_path`, `SelectionKeys`, `CandidateLayout`, `Settings` with fcitx5-sekka defaults, `Item::json_name`, `Loaded` with `notice`, `load`, `parse_key`, `check`, `to_json` and `save`. The JSON shape and load rules are held by the passing `e13_`, `e14_`, `e15_` and `check_` config tests.
- ✅ T002/IF7 — `ServerConfig.settings: Option<PathBuf>` and `--settings PATH` are in cli.rs, and the cli test parses them. The server loads the settings at start and applies them to each context, with `master_dict` and `user_dict` taking precedence over `DictionaryPath` (`start_reads_the_settings_saved_before`). The `Hello` notice carries `Loaded::notice` (`owner::tests::invalid_settings_are_told_in_hello_with_the_dictionaries ... ok` on Windows). By the contract text, `dictionary_open_delay` and `ReloadSettings` are T006's (wave 2).

Warnings (non-blocking):
- none

## T003 — 設定のダイアログの exe の土台（crate sekka-settings、embed-resource の .rc のダイアログリソースと DialogBoxParamW、非 Windows の分岐）を作り、Linux の cargo test・clippy と Windows の CI のビルド・C ランタイムの import の検査・リソースの有無のテストで通ることを確かめる: pass

- ✅ T003/AC1 — The members include `settings`. `build.rs` embeds `settings.rc` with `embed_resource::compile(...).manifest_required()` only when the target is Windows and the host is Windows, and it panics on failure. The `.rc` has `IDD_SETTINGS DIALOGEX` with id 100. `main.rs` calls `DialogBoxParamW`, the non-Windows `main` prints a message and fails, and each `unsafe` block has a `// SAFETY:` comment. The Linux Verify (fmt, host, x86_64 and i686 clippy, `cargo test --workspace`, `cargo build -p sekka-settings`, CI YAML assertions) exited 0 with `ci ok` and `ok`. In Windows CI run 48827292243 at ac9fb52 (`windows-sekka (Rust, Windows)` job success): `the_executable_holds_the_settings_dialog ... ok`, and the import check lists `target/release/sekka-settings.exe imports:` with only system DLLs and no VCRUNTIME. The ci.yml diff only adds the exe to the import-check argument list and adds comments.
- ✅ T003/IF1 — 41c1d31 adds `settings` to the workspace members, and the Verify asserts that the six existing members remain.
- ✅ T003/IF2 — The crate `sekka-settings` (`windows-sekka/settings`) builds the bin `sekka-settings`. Its build script embeds `settings.rc` with `embed-resource`, and `const IDD_SETTINGS: u16 = 100` matches `#define IDD_SETTINGS 100` in the `.rc`. On a non-Windows host, `main` prints `sekka-settings runs on Windows only` and exits with failure.
- ✅ T003/IF3 — The crate `sekka-config` is added by T002 (145c8a6), which comes after this task in the layer order. T003 does not touch it. Its evidence is under T002/IF4.
- ✅ T003/IF4 — The ci.yml import check now takes `target/release/sekka-settings.exe`, and the Windows CI run 48827292243 log lists its imports with no VCRUNTIME. The `windows-sekka-x64` artifact path `target/release/*.exe` is unchanged (asserted by the Verify).

Warnings (non-blocking):
- The Japanese text in `settings.rc` is a UI resource string, not a code comment, so it does not break the rule that code comments in public subtrees are in English.

## T004 — 手順書に、手で config.json に SandS を書いてメモ帳と Edge で Space のタップ・押したままの英字を確かめる「M026 の SandS の先行確認」の表と記録欄を足す: pass

- ✅ T004/AC1 — `windows-sekka/docs/manual-check.md` has `## M026 の SandS の先行確認`. Before the table it gives the preparation: all 3 binaries from one run, a PowerShell `Set-Content` of `{"SandS": true}` to `$env:APPDATA\Sekka\config.json`, a restart of `sekka-server.exe` and the steps to revert, followed by the `その時の第1候補` note. Rows `M026-W1-1` to `M026-W1-7` cover Notepad and Edge, and their expectations match the `e6_sands` key sequences in `server/tests/settings.rs`. `### M026 の先行確認の記録` is present. The recorded Verify (pass, `ok`) checked that the M023–M025 sections and the 前提の記録 match base 06c39c3.
- ✅ T004/IF1 — The table has the columns `| id | 手順 | 期待 | 合否 | 備考 |` and 7 ids. The record has the six fields in the contract order.

Warnings (non-blocking):
- none

## T005 — 作者が wave 1 の Windows の CI の artifact で打った「M026 の SandS の先行確認」の結果を、手順書の合否・備考の列と「M026 の先行確認の記録」欄に書き写す（否があれば否のまま書いて止まる）: pass

- ✅ T005/AC1 — All 7 rows read `合`. The record has the date 2026-12-12, the build 26200.10248, and the run URL `actions/runs/48827292243` (after T012, not 48816601269). Each field has a value, and the first failed check is noted under 気づいたこと. The recorded Verify (python check, `ok`) confirms the earlier sections are unchanged. The Windows CI run 48827292243 at ac9fb52 (`windows-sekka (Rust, Windows)` job success) matches the cited run: head ac9fb52, which contains T012's 3ea183c.
- ✅ T005/IF1 — It fills the T004-defined columns 合否 and 備考 and the record fields, without changing the table shape.

Warnings (non-blocking):
- The value of `config.json の書き方` is `報告なし`, because the author's report did not include it. The field is filled, so this is a reasonable reading of the criterion. A human may still want the PowerShell output on record before T011.

## T012 — TIP がキーの離しにも押しと同じ文字（ch・ch_plain）を載せるようにし、離しの文字を求めるときの走査コードの選び方を純粋な関数に出して単体テストで縛り、TSF の集め方どおりの SandS の Space の離しを実のサーバに流す回帰テストを足す: pass

- ✅ T012/AC1 — The new `windows-sekka/tip/src/key_event.rs` has `translation_scan` (returns the scan code without the key-up bit) and `key_input`, and `tsf/keys.rs` now delegates to it with a `ToUnicodeEx` closure. `0x8000` no longer appears in keys.rs; the Verify grep passed. The unit tests `release_asks_with_the_scan_code_of_the_press`, `release_of_space_carries_the_space` and `release_keeps_the_extended_bit_and_the_modifiers` pass on Windows in Windows CI run 48827292243 at ac9fb52 (`windows-sekka (Rust, Windows)` job success), and the Verify asserts that they exist and runs `cargo test -p sekka-tip`.
- ✅ T012/AC2 — `sands_release_ends_the_shift_in_process` and `sands_release_of_a_tap_commits_one_space_in_process` pass in Windows CI run 48827292243 at ac9fb52 (`windows-sekka (Rust, Windows)` job success), and the Verify ran them with exit 0. The task Log records that both fail with the old `0x8000` scan code (temporarily reintroduced, then reverted and checked with `cmp`).
- ✅ T012/AC3 — `git diff --stat 142c0ee 3ea183c -- libsekka fcitx5-sekka e2e windows-sekka/tip/src/replay.rs windows-sekka/tip/src/transitory.rs windows-sekka/server` is empty. The Verify ran fmt, Linux, x86_64 and i686 clippy, all sekka-tip tests and `cargo test -p sekka-server --test settings e6_` (`test e6_sands_in_process ... ok`).
- ✅ T012/IF1 — The Interface contract is `None`, and no shared shape changed: `KeyInput` keeps its fields.

Warnings (non-blocking):
- none

## Intent coverage

### SC1 — 設定のダイアログで変換キーを Ctrl-J から別のキー（例: Ctrl-O）に変えて保存すると、メモ帳を開き直さずに次の打鍵から `Kanji` + 新しいキー → 漢字 になり、Ctrl-J では変換されない。辞書のパスを変えて保存したときも次の打鍵から新しい辞書で変換し、開けないパスのときは前の辞書のまま変換を続けて利用者に知らせる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残す。: pass
- ✅ The wave 1 slice (T002/AC2) passes: the server reads `TriggerKey` at start, Ctrl-O converts and Ctrl-J does not (`trigger_key`), held-out E1 (`e1_*` notice naming `TriggerKey`, default Ctrl-J) and E2 (`e2_*`) pass in the process and over the pipe on Windows (Windows CI run 48827292243 at ac9fb52 (`windows-sekka (Rust, Windows)` job success)). The dialog, reload and dictionary reopen (E3, E4, N7) and the author's record are owned by T006, T008, T009 and T011 in wave 2 under PLAN Intent coverage, and are judged there and at final review.

### SC2 — 設定のダイアログで SandS を ON にすると、メモ帳と Edge で、スペースを押したまま `k` → スペースを離す → `anji` + Ctrl-J → 漢字、スペースだけを押して離す → 空白が1つ入る（押しっぱなしのリピートでも1つ）、が fcitx5-sekka の README の SandS の節と同じ結果になる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残す。: pass
- ✅ The wave 1 slice passes. libsekka holds E6 (5 `e6_` capi tests, T001). The server always turns the forward on and holds E6 in its key sequences (`e6_sands`, T002). The TIP release now carries its character (T012 `release_*` and `sands_release_*`). The author's early check in Notepad and Edge (7 rows `合`, 2026-12-12, run 48827292243) shows a Space tap giving one space and Space+k giving an uppercase K in both apps (T004, T005). E5 (criterion) is covered by the auto-repeat assertions. N4: outside tsf-testhost, windows-sekka has no `SendInput` or `keybd_event`. The dialog toggle, E7 and the final record belong to T007, T009 and T011.

### SC3 — 設定のダイアログで sticky shift のキーを設定すると、メモ帳と Edge で、そのキー → `kanji` + Ctrl-J → 漢字、そのキーを2回 → そのキーの文字が1つ入る、が fcitx5-sekka の README の sticky shift の節と同じ結果になる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残す。: pass
- ✅ The wave 1 slice passes: held-out E9 (4 `e9_` capi tests, T001) and E8 (`e8_sticky_shift` and `e8_sticky_over_the_default_hint_key`, T002, in the process and over the pipe). N8 (criterion): pressing `;` twice gives one `;` committed by Enter. The dialog key capture and the walkthrough in Notepad and Edge belong to T008, T009 and T011.

### SC5 — 設定ファイルが無い状態では fcitx5-sekka と同じ既定値で動き、ダイアログで保存すると `%APPDATA%\Sekka\config.json` ができる。ダイアログは不正な値を保存しない。手で書いた不正な値（読めないキーの文字列・範囲外の選択肢・壊れた JSON）は、その項目（壊れた JSON は全項目）が既定値に戻され、接続中の TIP が次の打鍵で入力位置の近くのポップアップに日本語の1行で1回知らせる（同じ知らせは直すまで繰り返さない）。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残す。: pass
- ✅ The wave 1 slice (T002/AC1) passes: held-out E13 (missing file gives the defaults with no notice; empty or broken JSON is unreadable and told; one invalid item takes its default and is told), E14 (BOM, Japanese and space in paths, unknown names ignored) and E15 (temp file and rename, the later save wins, a reader sees whole files, and `start_` reads at start), in the Verify and on Windows. The `Hello` notice carries `Loaded::notice`. N2: sekka-config writes only the temp file and `config.json`, with no log or print. N5: `windows-sekka/tip/src` and tip/Cargo.toml do not reference `sekka_config`, `config.json` or the registry. The in-session TIP popup, the dialog validation and the record belong to T006, T007, T008, T009 and T011.

### SC6 — `capi.rs` の単体テストがキーの文字列の読み取りと、離しの時点の転送を文字の確定に替える設定を確かめ、Windows の CI のジョブ（設定の読み込み・読み直し・不正な値・SandS・sticky shift の打鍵列を含むサーバの統合テスト）と Linux の既存の CI のジョブ（fcitx5-sekka の GoogleTest と E2E を含む）が緑のまま。: pass
- ✅ The capi.rs `e9_` and `e6_` tests pass (T001 Verify). In Windows CI run 48827292243 at ac9fb52 (`windows-sekka (Rust, Windows)` job success), the jobs `windows-sekka (Rust, Windows)`, `libsekka (Rust, Windows)`, `libsekka (Rust)`, `fcitx5-sekka (C++)`, `e2e (isolated fcitx5)`, `nix`, `tools tests` and `Commit Message Lint` succeed; only the `TSF test host (spike, not a gate)` job fails. The server integration tests for settings load, invalid values, SandS and sticky shift run there (`pipe::*` in settings.rs, T002). The settings exe builds with no CRT import (T003). N6: `fcitx5-sekka/` and `e2e/` have no diff from 06c39c3 to d584af2, and the new libsekka setting is off by default. The reload integration tests and E16 belong to T006.

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye: the T005 record field `config.json の書き方` reads `報告なし`, because the author's report did not include it. T001's landing has no row in `.project/build/verify-ledger.jsonl` (5 rows for 6 tasks); its isolated Verify evidence is in `.git/gsd-path/dispatch/gsd-path-M026/T001/attempt-1/verify.json` (exit 0) and in the task Log. The TSF test host spike job still fails; it is not a gate.
