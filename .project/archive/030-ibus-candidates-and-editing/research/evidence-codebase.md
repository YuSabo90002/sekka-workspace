# Evidence — codebase

Repo root: /home/yuta/Documents/sekka-fcitx5
Scanned: 2026-12-20 (Audited HEAD ed0b3afb12b25ebfccf20524ea0cbdee026aba71, milestone M030 ibus-candidates-and-editing)
Checks run (all in the verify sidecar, via `nix develop --command`):
- `cd ibus-sekka && cargo test --locked` → 33 passed, 0 failed
- `cd ibus-sekka && cargo build --release --locked` → ok; `cd libsekka && cargo build --release --bin sekka-dict-tool` → ok
- `cd e2e-ibus && python3 -m pytest -p no:cacheprovider -n auto -q` → 60 passed in 1.56s (29 test functions, parametrized)
- Not run: fcitx5-sekka ctest, `e2e/` pytest, libsekka `cargo test`, windows-sekka (not needed to map M030; static evidence only)

## Map

- **Stack**: Monorepo. `libsekka/` Rust crate `sekka` 0.19.0 (C ABI via cbindgen/cargo-c, 58 `extern "C"` fns in `libsekka/src/capi.rs`). `fcitx5-sekka/` C++ (CMake, fcitx5 5.1.16 in dev shell). `windows-sekka/` Rust workspace 0.6.0 (8 crates). `ibus-sekka/` Rust bin crate 0.1.0, deps `zbus 5` (async-io, no default features) + `async-io 2` + `sekka` (`ibus-sekka/Cargo.toml:14-17`). Rust 1.100.1 pinned (`rust-toolchain.toml`); IBus 1.5.33 headers in the dev shell. E2E: Python pytest + jeepney (`e2e-ibus/`), pytest-xdist.
- **Entry points**: `ibus-engine-sekka --ibus` (`ibus-sekka/src/main.rs:89`) started by ibus-daemon from component `ibus-sekka/data/sekka.xml.in`; factory at `/org/freedesktop/IBus/Factory` (`src/factory.rs:148`) creates `/org/freedesktop/IBus/Engine/<n>` objects. fcitx5: `FCITX_ADDON_FACTORY_V2(sekka, …)` (`fcitx5-sekka/src/sekka.cpp:917`), per-IC `SekkaState::keyEvent` (`sekka.cpp:78`).
- **Architecture**: libsekka owns every key decision (`sekka_context_handle_key`) and all display content (preedit, candidates, pages, labels, guide, purge/registration prompts, guide change deadline). Frontends only translate keys in and mirror results out. ibus-sekka: `engine.rs` pure functions (`process_key`, `focus_out`, `reset`) → `KeyOutcome {commits, preedit, handled}` → zbus signals `CommitText` / `UpdatePreeditText` (`engine.rs:107-169`). Only `sekka_ffi.rs` has `unsafe`. One `Mutex<Context>` per engine object; `#[interface(spawn = false)]` serializes calls (`engine.rs:206-211`). Dictionaries opened once per process and shared (`main.rs:109`).
- **Conventions**: English doc comments on every item in public subtrees; `// SAFETY:` before every unsafe block (`sekka_ffi.rs` throughout); pure functions separated from DBus glue so unit tests run without a bus (`engine.rs:8-13`, `bus.rs:1-13`); panics caught via `with_ctx` → `ProcessKeyEvent` returns false (`engine.rs:186-196,221`); logs never contain typed text (`main.rs:16-17`). E2E tests/comments in Japanese, one isolated dbus-daemon+ibus-daemon per test. Commits: `T###:` / `build:` / `ship:` (GSD Path) and Conventional Commits, Japanese subjects (`git log`).
- **Maturity**: IBus engine = M029 walking skeleton: typing, Ctrl-J conversion, commit, passthrough, focus/reset, preedit underline. All green locally (above). Everything about candidates/aux text/timers is absent (stubs). fcitx5-sekka and windows-sekka are mature, full-feature frontends.
- **Recent activity**: last ~25 commits (2026-12-19..20) are M029 (T001–T007: charter 6.5.0, `sekka_keysym_from_ibus_key`, ibus-sekka, e2e-ibus, manual check, preedit underline). Before that: always-on realtime guide (#57, fce3788), Ctrl-X purge (#55, 3f0cb54), v0.19.0 bump. Since 2026-12-01 file touches: `.project` 1084, windows-sekka 370, fcitx5-sekka 139, libsekka 119, ibus-sekka 16, e2e-ibus 13.

## Finding: ibus-sekka already routes every M030 key into libsekka; only the display side is missing

- **Claim**: `process_key` passes every key (Ctrl-U/I/K/L/E, Esc, Ctrl-G, label keys, Ctrl-N/P, Ctrl-X, `;`) to `sekka_context_handle_key` and mirrors only commits + preedit. The libsekka state machine therefore already enters reselection, kana switch, purge, hint, and even Ctrl-R registration in IBus today — but no candidate list, aux text, or prompt is ever sent. M030 is mainly "mirror more of libsekka's state", not new key logic.
- **Source**: `ibus-sekka/src/engine.rs:115-128`; `ibus-sekka/src/sekka_ffi.rs` wraps only `handle_key`, `take_forward_key`, `poll_output`, `get_preedit`, `get_preedit_cursor_pos`, `reset`, `finalize_for_reset`, `set_dictionaries`, `keysym_from_ibus_key`, dict open/save/free.
- **Confidence**: high
- **Why it matters here**: Planner should not plan key-handling logic in ibus-sekka (constitution: decisions live in libsekka). Side effect today: Ctrl-R (M031 scope) and Ctrl-X are reachable in IBus with invisible prompts — a "silent" state until M030/M031 land.

## Finding: The C ABI M030 needs already exists and is consumed by two frontends

- **Claim**: Every function M030 needs is in libsekka v0.19.0: candidates/pages (`get_candidate_count`, `get_candidates`, `get_candidate_index`, `get_page_start`, `get_page_candidate_count`, `get_page_count`, `get_current_page`, `get_page_label`, `next_page`/`prev_page`/`select_page`, `select_candidate`, `confirm_candidate`, `free_candidate_list`), guide (`get_live_guide`, `get_settled_guide`, `live_guide_change_ms`, `guide_remaining_ms`), `get_purge_prompt`, `set_hint_key_with_modifiers`, `set_selection_keys_v2`. No libsekka change appears required.
- **Source**: `libsekka/src/capi.rs:1989-2480, 3013-3240, 3325`; fcitx5 use in `fcitx5-sekka/src/sekkacandidatelist.cpp` (`loadCandidates`, `selectAt`, `prevCandidate`/`nextCandidate`) and `sekka.cpp:213-349`; Rust precedent of safe wrappers for the same set in `windows-sekka/server/src/session.rs` (450 lines, calls guide/purge/page/label/candidate fns, `:376` `live_guide_change_ms`).
- **Confidence**: high
- **Why it matters here**: Constitution forbids changing existing ABI shapes; M030 can stay frontend-only. `windows-sekka/server/src/session.rs` is the closest Rust template for the new `sekka_ffi.rs` wrappers.

## Finding: Hints are OFF in ibus-sekka because libsekka's default hint key is 0

- **Claim**: `sekka_context_new` sets `hint_keysym: 0` ("A new context starts as if called with 0" = hints off). fcitx5's `;` default comes from fcitx5 config (`HintKey` default `semicolon`), applied by `applyKeyOptions`. ibus-sekka never calls `set_hint_key*` or `set_selection_keys*`, so `Kandou;aida` + Ctrl-J does not narrow in IBus today. Selection keys default to `asdfjkl` inside libsekka, so labels already match fcitx5's default.
- **Source**: `libsekka/src/capi.rs:943-956, 1058-1070, 1121`; `fcitx5-sekka/src/sekkaconfig.h:75-76`; `fcitx5-sekka/src/sekka.cpp:839-866`; absence in `ibus-sekka/src/*.rs`.
- **Confidence**: high
- **Why it matters here**: SC1 (hint rows same as fcitx5) fails unless M030 sets the hint key (fixed `;` until M031's settings). Settings are M031 scope, so M030 must hard-code fcitx5's defaults — needs a define ruling on whether that is acceptable.

## Finding: The guide/purge display and the 0.4 s timer have a fcitx5 reference implementation; IBus needs an async timer outside method calls

- **Claim**: fcitx5 shows purge prompt first else live guide in auxUp (`sekka.cpp:259-266`), tracks `guideHeld_ = live_guide_change_ms > 0`, and `syncGuideTimer()` arms a one-shot event-loop timer from `live_guide_change_ms`, re-arming if it fires early (`sekka.cpp:303-349`; `guideTimerDelayUsec` in `sekka.h:261`). Settle time is `GUIDE_SETTLE = 400ms` in libsekka (`libsekka/src/context.rs:580`). ibus-sekka has no timer and emits signals only from inside `ProcessKeyEvent`/`Reset`/`FocusOut` handlers via the call's `SignalEmitter` (`engine.rs:147-169, 214-244`); the main loop is `async_io::block_on(serve(...))` (`main.rs:110`).
- **Source**: as cited.
- **Confidence**: high (facts); the needed mechanism (spawning an `async_io::Timer` task that locks the engine's context and emits `UpdateAuxiliaryText` on the connection, cancelled on next key/reset/focus-out/destroy) is inference.
- **Why it matters here**: SC2 requires time-driven redraw. This is the one genuinely new runtime pattern in ibus-sekka (signals not tied to an incoming call, concurrency with `spawn = false` interface methods and the `Mutex<Context>`). Roadmap risk #2 confirmed.

## Finding: The E2E harness cannot observe lookup tables or aux text yet

- **Claim**: `IBusSession` sets only `CAP_PREEDIT_TEXT | CAP_FOCUS` and records only `CommitText` and `UpdatePreeditText[WithMode]`; the daemon runs with `--panel=disable`. In IBus the daemon forwards an engine's `UpdateLookupTable`/`UpdateAuxiliaryText` to the client only when the client has `IBUS_CAP_LOOKUP_TABLE` (1<<2) / `IBUS_CAP_AUXILIARY_TEXT` (1<<1); otherwise to the panel, which is disabled here.
- **Source**: `e2e-ibus/ibus_helpers.py:36-37, 130, 229-243`; `e2e-ibus/conftest.py:223-232`; cap bits in `/nix/store/…-ibus-1.5.33-dev/include/ibus-1.0/ibustypes.h:119-121`. Daemon forwarding rule is from IBus `bus/inputcontext.c` knowledge, not re-read here.
- **Confidence**: high (harness facts); medium (daemon forwarding rule — verify in research).
- **Why it matters here**: Every SC1/SC2 E2E needs harness work: set the two caps, decode `IBusLookupTable` `(sa{sv}uubbiavav)` and `IBusText` aux text, and record `Show/HideLookupTable`, `UpdateAuxiliaryText`, `Show/HideAuxiliaryText`. Also needs a wait-for-signal helper for the 0.4 s timer (fcitx5 `e2e/test_realtime_guide.py` is the model).

## Finding: fcitx5's E2E for these rows mostly uses the full SKK-JISYO.L, which e2e-ibus CI does not have

- **Claim**: fcitx5 `test_candidate_paging.py` (16 tests), `test_hint_narrowing.py` (17), `test_hint_after_conversion.py` (16), `test_staged_kana_switch.py` (19), `test_selection_keys_symbols.py` use `fulldict_db` (SKK-JISYO.L, SHA256-checked, skip-or-fail via `SEKKA_E2E_REQUIRE_FULLDICT`). `test_purge_candidate.py` and `test_realtime_guide.py` build small inline dictionaries (`purge_dict_db`, `guide_dict_db`); `test_candidate_ui.py` uses `mini_dict_db`. e2e-ibus has a single session fixture from `e2e/fixtures/uppercase-rescue-dict.skk`, and `.github/ci/e2e-ibus.sh` (archlinux container) neither fetches nor caches SKK-JISYO.L (the fcitx5 `e2e` job does, `ci.yml:112-118`).
- **Source**: counts from `grep` over `e2e/test_*.py`; `e2e/conftest.py:323-386, 541-585`; `e2e-ibus/conftest.py:40-46, 416-425`; `.github/ci/e2e-ibus.sh`.
- **Confidence**: high
- **Why it matters here**: "Same result as fcitx5 E2E" (SC1) either needs SKK-JISYO.L in the e2e-ibus job (cache + SHA check, adds CI time/network) or small purpose-built fixture dictionaries reproducing the same expectations. A planner choice the define/research should settle.

## Finding: ibus-sekka builds against local libsekka only through the root `.cargo/config.toml` patch

- **Claim**: `ibus-sekka/Cargo.toml` names `sekka` by git tag v0.19.0; the root `.cargo/config.toml` `[patch."https://github.com/YuSabo90002/libsekka"] sekka = { path = "libsekka" }` swaps it for the checkout, and the CI `ibus-sekka` job asserts that (`ci.yml` "Check that [patch] uses the local libsekka").
- **Source**: `ibus-sekka/Cargo.toml:15`; `.cargo/config.toml`; `.github/workflows/ci.yml:470-500`.
- **Confidence**: high
- **Why it matters here**: If M030 does need any libsekka change, the monorepo build picks it up, but the eventual public ibus-sekka mirror (M032) would need a new libsekka release. Staying on the existing ABI avoids that.

## Finding: Many IBus engine methods M030 depends on are empty stubs

- **Claim**: `page_up`, `page_down`, `cursor_up`, `cursor_down`, `candidate_clicked`, `set_capabilities`, `focus_in`, `enable` accept and do nothing; the engine emits no `UpdateLookupTable`, `UpdateAuxiliaryText`, `Show/HideLookupTable` signals (only `commit_text` and `update_preedit_text` are declared).
- **Source**: `ibus-sekka/src/engine.rs:246-299, 314-327`.
- **Confidence**: high
- **Why it matters here**: Panel clicks and panel page arrows map to these methods (fcitx5's `SekkaCandidateWord::select` → `selectAt` = `select_candidate` + `confirm_candidate`; `prevCandidate`/`nextCandidate` in `sekkacandidatelist.cpp`). SC3 (labels/pages visible, label keys select) works without them, but clicks in the GNOME/IBus panel would be dead unless wired.

## Finding: libsekka paginates; IBusLookupTable also paginates — a mapping decision is needed

- **Claim**: libsekka exposes the current page (`page_start`, `page_candidate_count`, `page_count`, `current_page`, per-page labels like `"a. "`) and fcitx5 shows only that page plus page-count arrows (`sekkacandidatelist.cpp` `loadCandidates`, `hasPrev`). `IBusLookupTable` carries `page_size`, `cursor_pos`, `cursor_visible`, `round`, `orientation`, candidates and labels, and the panel paginates by `page_size` itself.
- **Source**: `fcitx5-sekka/src/sekkacandidatelist.cpp`; `libsekka/src/capi.rs:3013-3150` (label doc at `:3102`).
- **Confidence**: medium (IBus panel behaviour from IBus API knowledge, not exercised here)
- **Why it matters here**: Either send only the current page (page_size = page count, panel shows no page arrows) or send all candidates with libsekka's page size and keep cursor in sync. Label strings from libsekka include `". "`; panels may add their own punctuation. Roadmap risk #1 (panel differences) is real and only the manual check (SC3) can confirm.

## Finding: e2e-ibus CI uses archlinux's rolling `rust`, not the pinned 1.100.1

- **Claim**: `.github/ci/e2e-ibus.sh` installs `rust` from pacman and builds there; the `ibus-sekka` job uses `dtolnay/rust-toolchain` 1.100.1.
- **Source**: `.github/ci/e2e-ibus.sh` (pacman line); `.github/workflows/ci.yml:479-482`.
- **Confidence**: high
- **Why it matters here**: Low risk, but new code could build in one job and not the other if it relies on a newer/older toolchain feature.

## Apparent intent

- ibus-sekka is meant to become a feature-parity peer of fcitx5-sekka, with each M030/M031 feature landing as "thin mirror of libsekka + E2E row copied from fcitx5's expectations" — based on ROADMAP M030 SC1 wording and M029's engine design (`engine.rs:8-13`).
- The windows-sekka server session is the de facto Rust pattern for a non-fcitx5 frontend consuming candidate/guide/purge APIs (inference from `windows-sekka/server/src/session.rs` call set matching what M030 needs).

## Open questions for define

- Until M031 settings exist, should ibus-sekka hard-code fcitx5's defaults (hint key `;`, selection keys `asdfjkl`, vertical layout), or is any of these to stay off?
- E2E dictionary: add SKK-JISYO.L (cached, SHA-checked) to the e2e-ibus CI job to mirror fcitx5's full-dict tests, or write small fixture dictionaries that reproduce the same expectations?
- Lookup table shape: current page only (matching libsekka paging and fcitx5's window), or the full list with IBus-side paging?
- Where do the realtime guide and Ctrl-X prompt go: `UpdateAuxiliaryText` (closest to fcitx5 auxUp) vs. lookup-table label/preedit? (ROADMAP open question [RESEARCH].)
- Should panel mouse actions (`CandidateClicked`, `PageUp/PageDown`, `CursorUp/CursorDown`) be in M030 scope, given SC3 only names label keys?
- Ctrl-R reaches libsekka's registration mode today with no visible prompt in IBus; acceptable until M031, or should M030 suppress/show it?

## Blocked areas

- `.project/archive/` — excluded by brief (and read-only guard); M029 SYNTHESIS/MANIFEST carry-forwards not re-read.
- Real IBus panel behaviour (GNOME Shell / ibus-ui-gtk3 rendering of labels, aux text, page arrows) — not testable in the isolated harness (`--panel=disable`); only the manual check can confirm.
- fcitx5-sekka ctest, `e2e/`, libsekka tests — not run (not needed for this map).
