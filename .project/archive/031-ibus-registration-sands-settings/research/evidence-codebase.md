# Evidence — codebase

Repo root: /home/yuta/Documents/sekka-fcitx5
Scanned: 2026-12-20 (sidecar at f495727ba6cb8c947ed31b0c5448623a5ed7b9c9, M031 inspection focused on ibus-sekka)
Checks run: `cargo test --locked --offline` in sidecar `ibus-sekka/` → not run: `cargo` is not on PATH outside the Nix dev shell (`timeout: failed to run command 'cargo'`); `ibus-daemon` also absent outside the dev shell. All findings below are static (file reads, `grep`, `git log`). Build/test status is `unverifiable` in this inspection; CI on master after PR #64 is the last recorded evidence.

## Map

- **Stack**: Rust 2021 for `libsekka/` (v0.19.0, `crate-type = ["cdylib","staticlib","rlib"]`), `ibus-sekka/` (v0.1.0; deps `sekka` git tag v0.19.0, `zbus = 5` with only `async-io`, `async-io 2`, `async-executor 1`; no serde/config crate), `windows-sekka/` (workspace, `sekka-config` uses serde_json). C++ fcitx5 addon `fcitx5-sekka/` (CMake, GoogleTest). Python pytest + jeepney for `e2e/` and `e2e-ibus/` (pytest-xdist). Nix flake dev shell supplies cargo, ibus, dbus-daemon.
- **Entry points**: `ibus-sekka/src/main.rs` → binary `ibus-engine-sekka --ibus` (started by ibus-daemon via `ibus-sekka/data/sekka.xml.in`, `@ENGINE_EXEC@` substituted). It opens dictionaries, connects to the IBus bus (`bus.rs` finds the address), serves `org.freedesktop.IBus.Factory` at `/org/freedesktop/IBus/Factory` (`factory.rs`), takes `org.freedesktop.IBus.Sekka`, runs until the connection closes, then saves/closes dictionaries. fcitx5: `fcitx5-sekka/src/sekka.cpp` (`SekkaState::keyEvent`, `SekkaEngine::reloadConfig`). E2E: `e2e-ibus/conftest.py` (`start_isolated_ibus`), `e2e-ibus/ibus_helpers.py` (`IBusSession`).
- **Architecture**: ibus-sekka is a thin D-Bus shell. `factory.rs::create_engine` makes one libsekka `Context` per engine object, calls `engine::configure` (hard-coded hint key `;` and selection keys `asdfjkl`), attaches the shared `Dictionaries`. `engine.rs::process_key` maps (keyval, keycode, state) through `sekka_keysym_from_ibus_key` (libsekka; releases flagged from `1<<30`) and `sekka_context_handle_key`, then emits CommitText, then the whole view (UpdatePreeditText, UpdateLookupTable, UpdateAuxiliaryText) every time. Aux text = Ctrl-X purge prompt else live guide; a one-shot timer on the executor updates the guide. All key decisions live in libsekka; ibus-sekka only translates results (`sekka_ffi.rs` holds every `unsafe`).
- **Conventions**: English doc comments on every item in public subtrees, `// SAFETY:` before each unsafe block (only in `sekka_ffi.rs`), panics caught (`with_ctx` → `catch_unwind`, ProcessKeyEvent answers false), logs to stderr only and never contain typed text/preedit/candidates/prompts (`main.rs` module doc). Pure functions (`process_key`, `current_view`, `guide_step`, `dict_path` with injected env) unit-tested in-file. E2E files Japanese-named tests (`test_KanjiとCtrlJで…`), one fresh isolated dbus-daemon + ibus-daemon per test. Commits: `T###:` task subjects in Japanese, `build:`/`ship:`/`plan:` pipeline subjects.
- **Maturity**: M029 (walking skeleton) and M030 (lookup table, labels, paging, aux guide, Ctrl-X) shipped and integrated (PR #64 → f495727). 17 e2e-ibus test files cover conversion table, candidates, paging, hints, Ctrl-X, preedit cursor/underline, focus/reset, release, passthrough, isolation invariants. No e2e-ibus test for registration, SandS, sticky shift, config, or dictionary-failure notification. Manual check doc `ibus-sekka/docs/manual-check.md` exists with M029/M030 rows.
- **Recent activity**: last 60 non-merge commits touch `.project` (156 files), `windows-sekka` (57), `fcitx5-sekka` (37), `ibus-sekka` (28), `libsekka` (24), `e2e-ibus` (24). The last ~25 commits are M029/M030 (ibus-sekka engine, e2e-ibus harness, CI jobs `ibus-sekka` and `e2e-ibus` in `.github/workflows/ci.yml:470,503`).

## Finding: libsekka already has every C ABI function M031 needs; ibus-sekka wraps none of them yet

- **Claim**: libsekka exports `sekka_context_set_sands`, `sekka_context_set_sticky_key`, `sekka_context_set_trigger_keys`, `sekka_key_from_string`, `sekka_context_set_release_forward_as_text`, `sekka_context_is_registering`, `sekka_context_get_registration_reading`, `sekka_context_get_registration_prompt`, `sekka_context_get_registration_segment_start`; `ibus-sekka/src/sekka_ffi.rs` wraps none of them (it wraps only hint key, selection keys v2, handle_key, preedit, candidates/pages/labels, guides, purge prompt, dictionaries).
- **Source**: `libsekka/src/capi.rs:2202,2229,2256,1653,2661,3246,3285,3377,3427`; `grep -n "sekka_[a-z_]*" ibus-sekka/src/sekka_ffi.rs`
- **Confidence**: high
- **Why it matters here**: M031 likely needs no new C ABI (constitution forbids changing existing shapes; new functions only). Work is wrapping + wiring in ibus-sekka, so a libsekka version bump may not be required — unless research finds a missing decision (e.g., IBus-specific registration layout).

## Finding: releases already reach libsekka, but a SandS Space tap would be lost today

- **Claim**: `process_key` passes releases to `sekka_context_handle_key` (via `sekka_keysym_from_ibus_key`'s `is_release`), and answers `handled = !take_forward_key()`. For a SandS Space tap libsekka eats the press and, on the release, consumes it with a forward request meaning "deliver a Space press and release" (`capi.rs` doc of `sekka_context_handle_key`). fcitx5 does that with two `ic_.forwardKey(space)` calls (`fcitx5-sekka/src/sekka.cpp:160-169`). ibus-sekka has no `ForwardKeyEvent` signal (grep finds none) and would just return false on the release, so the application gets a lone Space release and no Space. windows-sekka solves the same problem with `sekka_context_set_release_forward_as_text(ctx, 1)` (commit `" "` instead; `windows-sekka/server/src/session.rs:115`).
- **Source**: `ibus-sekka/src/engine.rs:336-351`; `libsekka/src/capi.rs:2594-2613, 3400-3440`; `fcitx5-sekka/src/sekka.cpp:160-169`
- **Confidence**: high
- **Why it matters here**: SandS needs an explicit decision: emit IBus `ForwardKeyEvent` (Space press+release, closest to fcitx5) or commit `" "` via release-forward-as-text (Windows' choice; testable through CommitText but differs in terminals/apps that treat a key differently from text). The e2e helper `_move_signals` records no ForwardKeyEvent either (`e2e-ibus/ibus_helpers.py:389-415`), so the harness must learn it if the first option is taken. The fcitx5 e2e `e2e/test_sands_sticky.py:6,108,193` asserts exactly one forwarded Space press — a "same result as fcitx5" criterion has to define what equals that in IBus.

## Finding: SandS and sticky shift are off in every IBus context and nothing can turn them on

- **Claim**: `engine::configure` sets only the hint key (`HINT_KEYSYM = 0x3b`) and selection keys (`SELECTION_KEYS = "asdfjkl"`); a new libsekka context starts with SandS off and no sticky key (`capi.rs:3246` doc). There is no settings source at all in ibus-sekka.
- **Source**: `ibus-sekka/src/engine.rs:53-75`; `ibus-sekka/src/factory.rs:60-70`
- **Confidence**: high
- **Why it matters here**: SandS/sticky E2E rows (SC1) cannot pass until the config work (SC2) lands or a test-only switch exists — the two scope items are coupled. Plan order: config source first, or tests feed a config file in the isolated `XDG_CONFIG_HOME`.

## Finding: page size and candidate layout are compile-time constants

- **Claim**: `PAGE_SIZE = SELECTION_KEYS.len()` is a `const`, used by `Lookup::from_page` (`page_size: PAGE_SIZE`); orientation is fixed `IBUS_ORIENTATION_VERTICAL`. A unit test asserts `PAGE_SIZE == 7`.
- **Source**: `ibus-sekka/src/engine.rs:57-64,149-160,963-966`
- **Confidence**: high
- **Why it matters here**: making `SelectionKeys`/`CandidateLayout` configurable (fcitx5-sekka has both, `fcitx5-sekka/src/sekkaconfig.h:83-99`) requires threading per-engine settings into the pure view code and rewriting those tests; it is not just a `configure` change.

## Finding: word registration partly runs in IBus already but its reading and prompt are never shown

- **Claim**: Ctrl-R reaches libsekka through `handle_key`, so registration starts; while registering, `sekka_context_get_preedit` returns the word being assembled, which ibus-sekka shows as the preedit. The reading (`get_registration_reading`), the prompt (`get_registration_prompt`, e.g. "<reading>登録 ") and the segment underline (`get_registration_segment_start`) are not read, and aux shows purge prompt or guide only. The manual check doc says so explicitly: "Ctrl-R（単語登録）は M031 まで使わない（登録のプロンプトをまだ IBus に出さないので、押しても画面に何も出ない）".
- **Source**: `ibus-sekka/src/engine.rs:252-271`; `ibus-sekka/docs/manual-check.md` (intro paragraph); `libsekka/src/capi.rs:2229-2290`
- **Confidence**: high (code path) / medium (exact on-screen behavior, not run)
- **Why it matters here**: fcitx5 uses three surfaces (client preedit = underlined reading; auxUp = prompt; panel preedit = word with segment underline and cursor; `fcitx5-sekka/src/sekka.cpp:351-435`), with a fallback folding reading into auxUp when the client lacks preedit. IBus offers one preedit, one aux text, one lookup table. The roadmap's "単語の行とプロンプトの2行を IBus の表示に写す" needs a concrete mapping decision (e.g., preedit = word with segment underline; aux = prompt; reading where?). windows-sekka faced the same and carries `Registration { reading, prompt, word, cursor, segment }` to its own window (`windows-sekka/server/src/session.rs:270-300`) — a precedent for the data shape, not for IBus display. Candidate window during registration: `attachCandidateList` is called in the registration panel too; ibus-sekka's `current_page` is state-agnostic, so it likely already works (unverified).

## Finding: dictionary failure is silent to the user today

- **Claim**: `open_dictionaries` logs `warning: cannot open the {kind} dictionary … continuing without it` / `no {kind} dictionary found` to stderr and continues; nothing reaches the user. ibus-sekka has no notification code (grep `Notification|notify` in `ibus-sekka/src` → nothing). The engine keeps handling keys with no dictionary (preedit appears; conversion finds nothing), so the failure is silent rather than a pure passthrough.
- **Source**: `ibus-sekka/src/main.rs:40-75`; `ibus-sekka/src/sekka_ffi.rs:340-400` (`DictOpen::{Opened,NoPath,Failed(code)}`)
- **Confidence**: high
- **Why it matters here**: SC3 ("打鍵が黙って素通しにならず、利用者に知らせが出る") needs a new channel. `DictOpen` already distinguishes no-path vs failed-with-code, enough for a message. fcitx5's precedent: `notifyDictionaryErrors` with dedup slots (`fcitx5-sekka/src/sekka.h:397-489`); windows-sekka: one-shot popup per state change. Dictionaries open once in `main` before the bus connects, so a notification must be sent after a session bus/notification channel is available, and probably once (not per engine).

## Finding: the isolated E2E harness gives the engine a private session bus and isolated XDG dirs, with IBus config disabled

- **Claim**: `build_daemon_env` sets `DBUS_SESSION_BUS_ADDRESS` to the test's own dbus-daemon (no servicedir), isolated `HOME`/`XDG_CONFIG_HOME`/`XDG_DATA_HOME`, `GSETTINGS_BACKEND=memory`; `build_daemon_argv` passes `--config=disable`; the isolation gate `assert_ibus_isolation` allows only a fixed env key set (`_ALLOWED_ENV`). The engine inherits this env (it runs in the daemon's process group).
- **Source**: `e2e-ibus/conftest.py:52-100,208-240`
- **Confidence**: high
- **Why it matters here**: (a) a config file under `$XDG_CONFIG_HOME` is trivially testable per test; GSettings needs schema install and works only with the memory backend here, and IBus's own config service is disabled — supports the roadmap risk about GSettings+Nix. (b) `org.freedesktop.Notifications` on the session bus is testable by registering a fake server on the private bus — `e2e/test_dict_error_notification.py` already has a jeepney `FakeNotificationDaemon` pattern, but `e2e-ibus/conftest.py` docstring says it imports nothing from `e2e/`, so it must be copied. (c) Adding any env var (e.g. a config path override) means editing `_ALLOWED_ENV` and the isolation tests in `test_isolation_invariants.py`. (d) A dictionary-failure test needs a fixture that starts the engine with a missing/broken master dict; `start_isolated_ibus(master_dict)` takes a path, so feasible.

## Finding: ibus-sekka depends on libsekka by git tag, overridden locally by a root cargo patch

- **Claim**: `ibus-sekka/Cargo.toml` declares `sekka = { git = ".../libsekka", tag = "v0.19.0" }`; the root `.cargo/config.toml` `[patch."https://github.com/YuSabo90002/libsekka"] sekka = { path = "libsekka" }` swaps in the monorepo copy. CI runs `cargo … --locked`.
- **Source**: `ibus-sekka/Cargo.toml:14`; `.cargo/config.toml`; `.github/workflows/ci.yml:470-480`
- **Confidence**: high
- **Why it matters here**: inside the monorepo any libsekka change is picked up immediately, but the public mirror (M032) builds against the tag — if M031 adds C ABI, the tag/version must move before ibus-sekka is published. New crates (e.g., serde/toml for a config file, zbus features for a session connection) require updating `ibus-sekka/Cargo.lock` because CI uses `--locked`.

## Finding: settings precedent — Windows mirrors fcitx5's eight settings in a JSON file and applies them through the C ABI

- **Claim**: `windows-sekka/config` reads `%APPDATA%\Sekka\config.json` with "the eight settings of fcitx5-sekka, with the same names and the same defaults", validates keys via `sekka_key_from_string` and throwaway contexts, and `session.rs::apply` calls set_trigger_keys, set_sands, set_sticky_key, set_hint_key_with_modifiers, set_selection_keys_v2, set_release_forward_as_text. fcitx5's items: DictionaryPath, UserDictionaryPath, TriggerKey (KeyList, default Control+j), SandS, StickyShiftKey, HintKey, SelectionKeys, CandidateLayout.
- **Source**: `windows-sekka/config/src/lib.rs:1-60`; `windows-sekka/server/src/session.rs:80-116`; `fcitx5-sekka/src/sekkaconfig.h:32-99`
- **Confidence**: high
- **Why it matters here**: research has a proven pattern to copy (file + `sekka_key_from_string`); `sekka-config` is Windows-specific (APPDATA path) and lives in another public subtree, so ibus-sekka cannot depend on it without crossing mirror boundaries. Key strings in fcitx5 form (`Control+j`) are parseable today by libsekka.

## Finding: trigger key is libsekka's default only; no reload path exists

- **Claim**: ibus-sekka never calls `sekka_context_set_trigger_keys`, so the trigger is libsekka's built-in Ctrl+j. Settings are applied only at `CreateEngine`; there is no reload hook (fcitx5 has `reloadConfig` re-applying to every context and re-opening dictionaries, `fcitx5-sekka/src/sekka.cpp:526-540`).
- **Source**: `ibus-sekka/src/factory.rs:55-70`; `libsekka/src/capi.rs:2661` doc ("A new context has Ctrl+j alone")
- **Confidence**: high
- **Why it matters here**: SC2 "設定で変えた変換キーが効く" — define should say whether "効く" means after restarting the engine / re-creating the engine, or live reload (file watch / IBus property / signal). Engines are created per input context on demand, so reading config at CreateEngine gives "next focus/next engine" semantics cheaply.

## Finding: user dictionary path is shared with fcitx5-sekka

- **Claim**: `USER_DICT_RELATIVE = "fcitx5/sekka/user-dict.db"`, i.e. ibus-sekka writes registered words into fcitx5-sekka's user dictionary; the master dictionary is `ibus-sekka/master-dict.db`.
- **Source**: `ibus-sekka/src/dict_path.rs:7-20`
- **Confidence**: high
- **Why it matters here**: registration in IBus writes the same store fcitx5 uses. If config adds `UserDictionaryPath`/`DictionaryPath` like fcitx5, the default must stay this path. Durability: user dict saved only at exit in `main`, but libsekka's sled store flushes every 500 ms (per `fcitx5-sekka/src/sekka.cpp:562-567` comment), so registered words survive a kill.

## Apparent intent

- ibus-sekka is converging on feature parity with fcitx5-sekka while keeping all decisions in libsekka and ibus-sekka a pure translator — based on module docs in `engine.rs`, constitution's responsibility table, and M029/M030 commits mirroring fcitx5 E2E rows.
- Settings will likely follow the Windows precedent (file with fcitx5's names/defaults, keys parsed by libsekka) rather than GSettings — inference from the harness (`--config=disable`, memory GSettings backend) and the Windows config crate.
- The constitution reserves "エラーの伝え方（通知の具体の手段）" for an M031 amendment (constitution III, IBus section), so M031 likely includes a constitution edit — inference.

## Open questions for define

- SandS tap in IBus: forward a real Space key (`ForwardKeyEvent`, like fcitx5) or commit text `" "` (`set_release_forward_as_text`, like Windows)? Which counts as "the same result as fcitx5" for SC1?
- Registration display mapping: which IBus surface shows the reading, the prompt, and the word being assembled (one preedit + one aux line available)? Should the reading be folded into aux like fcitx5's no-client-preedit fallback?
- Which settings are in scope: all eight fcitx5 items (incl. DictionaryPath, UserDictionaryPath, SelectionKeys, CandidateLayout) or only key-related ones? Must the IBus config share names/defaults with fcitx5/Windows?
- When must a changed setting take effect: on engine restart, on next CreateEngine, or live?
- Error notification: only dictionary open failures (master missing/failed, user failed), or also rejected settings (fcitx5 notifies rejected SelectionKeys)? Once per process or per state change? Is a desktop notification acceptable when no notification server exists (must there be a fallback, e.g. aux text)?
- Does M031 include the constitution amendment for IBus error reporting (III), and who approves it (governance requires unanimous maintainer approval)?

## Blocked areas

- Build, unit tests, clippy and e2e-ibus — `cargo`, `ibus-daemon`, `dbus-daemon` are only in the Nix dev shell, which was not entered; results are unverifiable here.
- Real IBus behavior (whether apps deliver key releases for SandS; how ibus-daemon routes `ForwardKeyEvent`; panel rendering of aux + lookup during registration) — requires a running IBus desktop; not inspected.
