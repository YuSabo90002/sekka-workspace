# Review — wave 1, cycle 1

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 4

Inspection mode: reconstructed product (verify sidecar at review base 36a3dfb6f25e365c9c9c24dd304a749c30a10aa0). Each task judged on `git diff <base> <commit>` restricted to its declared files plus the orchestrator's recorded isolated Verify (task Log + `.git/gsd-path/dispatch/gsd-path-M023/T00N/*/verify.json`). No task Verify or project Verify was re-run. Windows CI and VM evidence is assigned by PLAN.md 「証拠の出どころ」 to the PR CI and the author's VM; its absence is not counted as a failure.

## T001 — 憲章を 6.2.0 に改訂し（windows-sekka の規約・Windows のゲート・DOCS-AUDIT: pass

- ✅ T001/AC1 — recorded Verify T001 exit 0 (verify.json 2026-12-07T211938Z, base 4d2cfc8). Diff: `.specify/memory/constitution.md` has `**Version**: 6.2.0`, the `└── windows-sekka/` tree line, `tools/` line with `bump_version.py` (#1), gate table header `| ゲート | libsekka | fcitx5-sekka | windows-sekka |` plus a Windows row with `windows-latest`, 原則 III Windows block (`ITfCandidateListUIElement`, owned window, DPI, EVENT_OBJECT_IME_*; error popup), 原則 I windows-sekka `unsafe` scope with `// SAFETY:`, 原則 IV `WorkingSetSize`/`PrivateUsage` with 45MB・200ms・100ms, FFI 境界規約 「新しい関数として足すだけ」, 開発ワークフロー ブランチ保護 sentence (#3).
- ✅ T001/AC2 — `CLAUDE.md` diff adds the `| windows-sekka/ |` row; `tools/` row now names `bump_version.py` and `commitlint.py` (#4); `@.specify/memory/constitution.md` first line untouched; Verify grep passed.
- ✅ T001/AC3 — diff leaves the 5ms・1ms sentences and every fcitx5-sekka rule unchanged (only additions; old gate rows kept as columns). `git show --stat e6cf4f8` touches only `.specify/memory/constitution.md`, `CLAUDE.md` and the T001 task file; no `windows-sekka/` path.
- ✅ T001/AC4 — out-of-task items: `.project/research/DOCS-AUDIT.md` User rulings rows #1・#3・#4 show Planned `T001` (lines 643–646 at review base); the PR approval comment is an author action assigned by PLAN.md 「作者の操作でだけ満たせるもの」 and is not yet available by design.
- ✅ T001/IF1 — 原則 III 「エラーの伝え方」 paragraph reproduces the Interface contract: triggers (connect failure, timeout, disconnect, `Response::Hello` `notice`), owned popup with `WS_EX_TOOLWINDOW | WS_EX_TOPMOST | WS_EX_NOACTIVATE`, one Japanese line ~5 s, once per state change, keys passed through, no silent pass-through, no file/log/network output.

Warnings (non-blocking):
- The orchestrator Verify Log line is dated 2026-12-07 (UTC) while the coder line is 2026-12-08 (JST); cosmetic only.
- The task's YAML `title:` value is cut at ` #1` (YAML comment), so the parsed title ends at `DOCS-AUDIT`; the heading above uses the parsed value. Quote titles containing ` #` in future task files.

Contract violations (blocking):
- none (task file changes are limited to `status`, `agent`, `base` and appended Log lines)

## T002 — libsekka を Windows に対応させる（Windows のターゲット、is_lock_contention の ERROR_LOCK_VIOLATION、ルート CI の libsekka-windows ジョブ）: pass

- ✅ T002/AC1 — `rust-toolchain.toml` diff adds only `targets = ["x86_64-pc-windows-msvc"]`, channel stays `1.100.1`; recorded Verify (exit 0) ran `test -d "$(rustc --print sysroot)/lib/rustlib/x86_64-pc-windows-msvc/lib"` and `cargo clippy --offline --target x86_64-pc-windows-msvc --lib --bins --tests -- -D warnings` under `set -euo pipefail`.
- ✅ T002/AC2 — `.github/workflows/ci.yml` appends `libsekka-windows` (`windows-latest`, working-directory `libsekka`, fmt / `clippy --all-targets -- -D warnings` / `build --release` / `test --all`, no `continue-on-error`); recorded Verify's YAML check asserted `on:` and the six base jobs equal to 205d4f2; tools pytest 87 passed. Windows green is PR-CI evidence per plan.
- ✅ T002/AC3 — `user_dict.rs` splits `is_lock_contention_message`: Linux condition unchanged (prefix + `WouldBlock`), `Os { code: 33,` accepted only inside `#[cfg(windows)]` (safe std only); the three existing lock-wait tests are untouched and not cfg-gated; `is_lock_contention_accepts_the_windows_lock_violation` is `#[cfg(windows)]` and compiled by the Windows-target clippy; `sekka-dict-tool.rs` `open_raw` uses the same rule.
- ✅ T002/AC4 — recorded Verify: `cargo fmt --check`, clippy, `user_dict` 40 passed / 1 ignored, `sekka-dict-tool` 21 passed, `git diff --quiet 205d4f2 -- fcitx5-sekka e2e`; commit stat has no `libsekka/src/capi.rs`.
- ✅ T002/IF1 — job order after T002 is `libsekka, fcitx5-sekka, commitlint, tools-tests, e2e, nix, libsekka-windows` and `test_root_ci_jobs` expects the same list.

Warnings (non-blocking):
- `flake.nix` and `immutable_dict.rs` were declared but unchanged; the coder logged the static review finding no Windows-only fix needed. Real proof is the PR CI `libsekka-windows` job.

Contract violations (blocking):
- none

## T003 — libsekka の C ABI に変換キーの集合の設定・変換キーの判定込みの入口・状態を変えない問い合わせ・Windows のキーの写像を足す: pass

- ✅ T003/AC1 — recorded Verify (exit 0, 2026-12-07T213125Z): lib tests 607 passed / 1 ignored, including `query_matches_production_for_every_key_in_every_state` (11 states incl. 「staged before the D-12 flush」/「after the D-12 flush」, about 120 keys, press and release; asserts all three verdicts are reached), `query_matches_production_before_and_after_the_d12_flush`, `windows_key_map_vk_0x21_to_0x2e_never_become_symbols` and four more `windows_key_map_*`, `trigger_keys_*` (6), `handle_key_*` (2). All five name prefixes found by the Verify's list check.
- ✅ T003/AC2 — `query_leaves_state_unchanged_in_every_state` (queries interleaved vs not, full KabiSeen equality), `query_leaves_state_unchanged_and_learns_nothing` (candidate order before/after query, and real Enter does learn 感じ), `query_leaves_state_unchanged_for_registration_enter` passed. Implementation: `query_key_event` forks via `SekkaContext::fork_without_learning` with `NoLearningDictionary` overriding every write method of the `Dictionary` trait (`record_selection`, `save`); the original `ctx` is only borrowed `&`.
- ✅ T003/AC3 — constants `SEKKA_KEY_PASS/EAT/COMMIT_AND_FORWARD` = 0/1/2 and the four `#[no_mangle] pub unsafe extern "C"` functions present with the contracted signatures; Verify's regex check found all 33 base signatures unchanged and `cargo cinstall` header contains all 7 names.
- ✅ T003/AC4 — `handle_key_event` order: lone modifier → 0, release → `process_key_event(…, true)`, SandS unmodified Space → press path, normalized trigger match → `trigger_key_event`, else press path with raw keysym/modifiers; existing `sekka_context_process_key_event`/`sekka_context_trigger` bodies only extracted into `process_key_event`/`trigger_key_event` with identical logic. `normalize_key` in `key_map.rs` folds case like `Key::normalize()`; `handle_key_follows_the_fcitx5_order_for_every_key_in_every_state` and `trigger_keys_default_is_ctrl_j_in_either_case` passed.
- ✅ T003/AC5 — recorded Verify ran `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings`, `cargo test` green and `git diff --quiet 205d4f2 -- fcitx5-sekka e2e`; the `capi.rs` diff changes no existing test (the only test hunk appends at the end of `mod tests`).
- ✅ T003/IF1 — signatures in `libsekka/src/capi.rs` match the repaired contract exactly (`*mut`/`*const SekkaContextFfi`, `u32` keysym/modifiers, `c_int` is_release, flattened `*const u32` + `usize` for trigger keys, 8-argument windows mapper).
- ✅ T003/IF2 — the 意味 section is implemented by the four functions below (IF3–IF6), each doc-commented in English with `# Safety` in `capi.rs`.
- ✅ T003/IF3 — `sekka_context_set_trigger_keys` returns 0 for NULL ctx, `count > 16`, NULL keys with `count > 0` (set unchanged; `trigger_keys_rejects_bad_arguments_and_keeps_the_set` passed), default `(0x6A, 0x4)` (`trigger_keys_default_is_ctrl_j_in_either_case`), propagates unmodified-Space membership via `KeyState::set_space_is_trigger` (`trigger_keys_with_space_make_a_sands_tap_convert`).
- ✅ T003/IF4 — `sekka_context_handle_key` returns 1/0 from `handle_key_event`, NULL/panic → 0 (`handle_key_ignores_lone_modifiers_and_null`); output, forward and preedit stay on the existing getters.
- ✅ T003/IF5 — `sekka_context_query_key` maps 0 / 1+no-forward / 1+forward to PASS/EAT/COMMIT_AND_FORWARD, NULL → PASS (`query_matches_production_on_a_null_context`), state untouched (T003/AC2).
- ✅ T003/IF6 — `sekka_keysym_from_windows_key` wraps the pure `key_map::keysym_from_windows_key` (no OS API), writes `out_*` only on success, returns 0 for NULL outputs or no keysym (`windows_key_map_keys_without_a_keysym_and_null_outputs`).

Warnings (non-blocking):
- Verify reliability (brief item 3): the Verify's `printf "%s\n" "$L" | grep -qE …` under `set -o pipefail` can exit 141 when `grep -q` closes the pipe before `printf` finishes the ~46 KB list. The coder's first run failed this way (`missing test windows_key_map_`); the orchestrator's landing run passed. This fails closed (it can produce a false failure, never a false pass), and no criterion is defeated, so it is not a finding against T003. The same idiom appears in T004's Verify. Recommend replacing with `grep -qE … <<<"$L"` in future plans (a LESSONS candidate).
- `#[allow(clippy::arc_with_non_send_sync)]` on `fork_without_learning` carries an inline reason as the constitution requires.

Contract violations (blocking):
- none

## T004 — windows-sekka を新設し、x64 の辞書サーバ（libsekka を rlib でリンク・所有スレッド・利用者ごとの SDDL 付きパイプ）とプロトコル、[patch]、ルート CI の windows-sekka ジョブ（打鍵表と AppContainer の接続）を作る: pass

- ✅ T004/AC1 — `ci.yml` appends `windows-sekka` after `libsekka-windows`: `windows-latest`, working-directory `windows-sekka`, fmt, `clippy --workspace --all-targets --locked -- -D warnings`, a `cargo metadata --locked` step asserting `sekka` source null and manifest `../libsekka/Cargo.toml`, debug and release `build --workspace --locked` before `test --workspace --locked -- --show-output`, `upload-artifact@v4`, no `continue-on-error`. The test set includes `keystroke_table_over_the_pipe` / `e14_connections_stay_apart_over_the_pipe` (`#[cfg(windows)]`, sessions.rs) and `appcontainer_client_reaches_the_server` (appcontainer.rs). Recorded Verify (exit 0) checked `on:` and base jobs unchanged, and local `cargo metadata --offline --locked` gives `sekka` source None with real path `libsekka/Cargo.toml`. Windows green is PR-CI evidence per plan.
- ✅ T004/AC2 — `e14_connections_stay_apart_in_process` passed in the recorded Verify (two connections typing in turns equal their solo runs; preedits 漢字 and 行う). The pipe variant is `#[cfg(windows)]` and compiled under the Windows-target clippy.
- ✅ T004/AC3 — `keystroke_table_in_process` passed: rows kanji/Kanji/kanJi/OkonaU/KAnji → かんじ/漢字/感じ/行う/漢字 after Ctrl-J, cursor at the end, then Enter gives `Output { eaten: true, forward: true, commit: <word>, preedit: "" }`.
- ✅ T004/AC4 — `pipe_sddl` = `D:P(A;;GA;;;SY)(A;;GA;;;BA)(A;;GA;;;<user>)(A;;GRGW;;;AC)S:(ML;;NW;;;LW)` (`protocol/src/lib.rs:214`); `sddl_allows_only_system_admins_the_user_and_app_containers`, `sddl_has_the_low_mandatory_label`, `sddl_never_names_users_everyone_or_authenticated_users` passed.
- ✅ T004/AC5 — `windows = "=0.62.2"` in `[workspace.dependencies]`, `windows-sekka/Cargo.lock` committed, workspace license `GPL-3.0-or-later` inherited by members; Verify grep found no non-`capi` `sekka::` use in `server/src` and no `TcpStream|TcpListener|UdpSocket`.
- ✅ T004/AC6 — recorded Verify: `cargo fmt --all --check`, clippy host and `--target x86_64-pc-windows-msvc`, `cargo test --workspace` (protocol 7, server lib 9, sessions 5 passed), `libsekka` `cargo build` + `cargo test --no-run` under the root `.cargo/config.toml`, tools pytest 38 passed.
- ✅ T004/AC7 — `testsupport/src/main.rs:157` prints `[SPIKE] child-token appcontainer={…} integrity=0x{…}` (error variant at :159); CI runs tests with `--show-output` so the line reaches the log (record only).
- ✅ T004/IF1 — job order is now `…, nix, libsekka-windows, windows-sekka` and `test_root_ci_jobs` matches.
- ✅ T004/IF2, T004/IF3, T004/IF4, T004/IF5, T004/IF6, T004/IF7 — the server consumes the T003 capi surface as contracted (`session.rs` maps `SEKKA_KEY_EAT`/`SEKKA_KEY_COMMIT_AND_FORWARD`/else→`Verdict::Pass`, uses `sekka_keysym_from_windows_key`, `sekka_context_query_key`, `sekka_context_handle_key`); signatures and semantics verified under T003/IF1–IF6.
- ✅ T004/IF8 — `sekka-protocol` exposes `PROTOCOL_VERSION = 1`, `KeyInput` (7 public fields), `Request {Hello, TestKey, ProcessKey, Reset}`, `Verdict {Pass, Eat, CommitThenForward}`, `Output` (eaten, forward, commit, preedit, cursor), `Response {Hello{version, notice}, Verdict, Output, Error}`, encode/decode fns, `CallError {Timeout, Disconnected, Protocol}`, `Transport`, `Endpoint {pipe_name, instance_name}` + `for_user`, `pipe_sddl`, and `#[cfg(windows)]` `current_user_sid` / `PipeClient::connect` / `impl Transport for PipeClient`.
- ✅ T004/IF9 — `ServerConfig` derives `Default` with `master_dict`, `user_dict`, `reply_delay`; `Server::start`/`connect_in_process`/`shutdown`; `InProcessConnection: Transport` with Drop closing. Brief item 2 (test exe location): the contract says tests look for `sekka-server.exe` in `current_exe()`'s parent's parent (`target/<profile>/`). Cargo 1.100.1 places test exes under `target/<profile>/build/<pkg>/<hash>/out/`, so the coder's `tests/common/mod.rs:191` `target_dir()` searches `current_exe()`'s ancestors for the folder holding `sekka-server.exe` and falls back to the parent's parent. This still resolves to `target/<profile>/`, which is what the contract intends. The CI builds the same profile before testing, and `target_dir_holds_the_server_exe` passed on Linux. Accepted as satisfying the contract.

Warnings (non-blocking):
- T005 consumes the same `sekka-server.exe` lookup. Its contract text should say "the `target/<profile>/` folder that holds the exe" instead of "parent's parent", or use `env!("CARGO_BIN_EXE_sekka-server")` where the test is in the same package.
- The Verify test-name loop uses the same `printf | grep -q` under pipefail as T003 (fails closed).
- All `unsafe` sites in `windows-sekka` have a `// SAFETY:` comment within the preceding lines, and there is no `unsafe impl`. Whether each unsafe block is limited to the FFI boundary (N1/N2 judgment) is left to final review.

Contract violations (blocking):
- none (all changed paths are inside declared `files`; task file changes are orchestrator fields + appended Log)

## Intent coverage

### SC1 — 改訂した憲章 6.2.0 が milestone の PR に入り、windows-sekka の列を持つ品質ゲートの表と自前の候補ウィンドウの条件付きの許可を含み、DOCS-AUDIT #1・#3・#4 が直っている。PR の履歴で憲章のコミットが `windows-sekka/` に触れる最初のコミットより前にあり、改訂へのメンテナ全員の承認が PR に記録されている（メンテナは作者ひとりなので、作者が PR のコメントに承認を書く）。DOCS-AUDIT の User rulings の #1・#3・#4 の Planned が埋まる。: pass
- ✅ Constitution 6.2.0 content, gate table with the windows-sekka column, conditional own candidate window, #1/#3/#4 fixes: see T001/AC1–AC3. E1 (criterion SC1): `git log --reverse --format='%h %s' -- .specify/memory/constitution.md windows-sekka` lists e6cf4f8 (T001) before 36a3dfb (T004, first `windows-sekka/` commit). DOCS-AUDIT rows #1・#3・#4 Planned = `T001`. N4 (criterion SC1): the approval comment on the PR is an author action that PLAN.md assigns to the PR, and no PR exists yet. It stays open for final review and is not a wave-1 failure.

### SC7 — `capi.rs` の単体テストが、問い合わせ関数と本番の結果の一致と、キーの写像の表を確かめ、Linux と Windows の `cargo test` で緑。: pass
- ✅ Linux: T003 recorded Verify `cargo test` 607 passed with the `query_matches_production_*` and `windows_key_map_*` tests. E12 (criterion SC7): `windows_key_map_vk_0x21_to_0x2e_never_become_symbols` passed. E13 (criterion SC7): the every-key × every-state test covers the states before and after the D-12 flush, plus the dedicated D-12 test. N8 (criterion SC7): the `query_leaves_state_unchanged_*` tests passed. Windows `cargo test` is assigned to the PR CI `libsekka-windows` job, which T002 added. It is not yet run, by design.

### SC8 — ルート CI に libsekka の Windows のジョブと windows-sekka の Windows のジョブ（打鍵表を流すサーバの統合テストと、AppContainer の中のクライアントからの接続を含む）が加わって緑で、windows-sekka が `[patch]` で手元の libsekka を使ってビルドされている。: pass
- ✅ `libsekka-windows` (T002/AC2) and `windows-sekka` (T004/AC1) jobs exist, without `continue-on-error`. The windows-sekka test set contains the pipe key-table test and the AppContainer test. `[patch]` is proven locally: `cargo metadata` shows source None and manifest `libsekka/Cargo.toml`, and the CI job asserts the same. E14 (held-out): `e14_connections_stay_apart_in_process` passed in T004's recorded Verify. The real-pipe variant and N2 are compiled for the Windows target, and the `sddl_*` tests passed. "緑" on `windows-latest` is PR-CI evidence per PLAN.md 「証拠の出どころ」. It is not yet available, by design.

### SC9 — Linux の既存の CI のジョブ（cargo fmt・clippy・test、fcitx5-sekka のビルドと GoogleTest、E2E、commitlint）が緑のままで、`e2e/` と fcitx5-sekka のテストの期待値を書き換えていない。: pass
- ✅ T003 recorded Verify: `git diff --quiet 205d4f2 -- fcitx5-sekka e2e` passed, and libsekka fmt, clippy and test are green. At the review base, `git diff --stat 205d4f2 36a3dfb -- e2e fcitx5-sekka` is empty. N9 (criterion SC9): no existing test expectation was changed. The capi.rs test diff only appends, and T002 left the three lock tests unchanged. The six base CI jobs and `on:` are byte-equal to 205d4f2 (YAML checks in the T002 and T004 Verify). Green on the full Linux CI is evidence from the project Verify and the PR CI.

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye:
  - T003 and T004 Verify commands use `printf "%s\n" "$L" | grep -q` under `set -o pipefail`. This can fail spuriously with SIGPIPE (it fails closed, and it did on T003's first coder run). Fix the idiom in later task Verifies such as T005 and T006 (for example `grep -qE … <<<"$L"`), and consider a LESSONS entry.
  - Update T005's contract wording on finding `sekka-server.exe` to match how cargo 1.100.1 lays out test exes. T004 searches the ancestors of `current_exe()`.
  - Still open, by design: the PR CI must be green on `libsekka-windows` and `windows-sekka` (SC7 on Windows, SC8), and the author must approve the constitution in a PR comment (SC1/N4). Both are expected after the draft PR (PLAN 利用者の裁定 1).
