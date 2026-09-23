---
last_mapped_commit: 6c714f3eea0aecbf9957ffceb2987dabdd43867b
last_mapped_at: 2026-09-19
---
# Codebase Structure

**Analysis Date:** 2026-09-19

## Directory Layout

```
sekka-fcitx5/
├── libsekka/                        # Rust library: Japanese input conversion engine
│   ├── Cargo.toml                  # Package manifest, dependencies (sled, strsim, serde)
│   ├── cbindgen.toml               # C header generation config
│   ├── rustfmt.toml                # Rust formatter settings
│   ├── clippy.toml                 # Linter config
│   ├── src/
│   │   ├── lib.rs                  # Module declarations
│   │   ├── context.rs              # SekkaContext state machine (main entry point)
│   │   ├── romaji.rs               # Romanization: roma → hiragana
│   │   ├── conversion.rs           # Conversion mode analysis (uppercase patterns)
│   │   ├── candidate.rs            # Candidate generation, sorting, ranking
│   │   ├── fuzzy.rs                # Fuzzy search with Jaro-Winkler similarity
│   │   ├── capi.rs                 # C FFI bindings (panic-safe)
│   │   └── dictionary/
│   │       ├── mod.rs              # Dictionary trait, DictEntry, DictError
│   │       ├── file_dict.rs        # Read-only file-based dictionary (sled backend)
│   │       └── user_dict.rs        # Read-write user dictionary (frequency tracking)
│   ├── bin/
│   │   └── sekka-dict-tool.rs      # CLI tool for dictionary management
│   ├── benches/
│   │   └── conversion_bench.rs     # Conversion performance benchmarks (Criterion)
│   └── c_tests/                    # C FFI integration tests
│
├── fcitx5-sekka/                    # C++ fcitx5 plugin
│   ├── CMakeLists.txt              # CMake build config (links to libsekka via pkg-config)
│   ├── src/
│   │   ├── CMakeLists.txt          # Source build targets
│   │   ├── sekka.h                 # Main engine class (SekkaEngine, SekkaState)
│   │   ├── sekka.cpp               # Implementation
│   │   ├── sekkacandidatelist.h    # Candidate list UI widget
│   │   ├── sekkacandidatelist.cpp  # Implementation
│   │   └── sekkaconfig.h           # Configuration management
│   ├── test/
│   │   ├── CMakeLists.txt          # Test build config
│   │   ├── main.cpp                # Test runner
│   │   └── basic_test.cpp          # Basic integration tests (Google Test)
│   ├── build/                      # CMake build output (generated)
│   └── data/
│       └── dictionary_list.in      # Dictionary paths config (installed to pkgdata)
│
├── specs/
│   └── 001-fcitx5-sekka-impl/     # Feature specification and checklists
│
├── e2e/                              # Isolated-fcitx5 E2E test harness (pytest, added Phase 2)
│   ├── pytest.ini                  # Markers (e2e/slow/fulldict), addopts = -ra
│   ├── conftest.py                 # Isolated dbus-daemon + headless fcitx5 fixtures (mini/full dict)
│   ├── dbus_helpers.py             # DBus signal drain/observe helpers, latency measurement
│   ├── fixtures/                   # Mini SKK dictionary sources (UTF-8 / EUC-JP)
│   └── test_*.py                   # Test modules (conversion flow, fuzzy search, dict errors,
│                                    #   no-network audit, full-dict latency, key operations, …)
│
├── .sekka-prefix/                  # Local libsekka install prefix (dev)
├── .planning/
│   └── codebase/                   # This documentation
├── flake.nix                        # Nix dev environment (Rust + CMake + fcitx5)
├── .envrc                           # direnv config (loads flake.nix)
├── CLAUDE.md                        # Project guidelines
└── .gitignore                       # Git ignore rules (target/, build/, .sekka-prefix/)
```

## Directory Purposes

**libsekka/**

- Purpose: Pure Rust library providing Japanese input conversion logic
- Contains: State machine, romanization, dictionary access, candidate ranking
- Key outputs: Static library (`libsekka.a`), dynamic library (`libsekka.so`), C header (`sekka.h`)
- Language: Rust (2021 edition)
- External deps: sled (key-value store), strsim (string similarity), serde (serialization)

**libsekka/src/**

- Purpose: Core library implementation
- Module layout (see "Module Organization" below)

**libsekka/dictionary/**

- Purpose: Abstract dictionary interface and implementations
- FileDict: Reads serialized sled database; immutable master entries
- UserDict: Persistent user entries with frequency tracking; read-write with transaction safety

**fcitx5-sekka/**

- Purpose: fcitx5 input method plugin integrating libsekka
- Contains: fcitx5 engine class, key event routing, preedit/candidate UI binding
- Key outputs: Shared library (`libsekka-fcitx5.so`)
- Language: C++ 20
- External deps: fcitx5-core, fcitx5-utils, libsekka C ABI

**fcitx5-sekka/src/**

- Purpose: Plugin implementation (InputMethodEngineV2)
- SekkaEngine: Lifecycle management, dictionary loading, configuration
- SekkaState: Per-context state (wraps libsekka SekkaContextFfi), key event dispatch
- SekkaCandidateList: UI widget for candidate presentation

**fcitx5-sekka/test/**

- Purpose: Integration tests using Google Test framework
- Coverage: Key event handling, candidate list generation, UI updates
- Run: `cmake --build build --target test` (if ENABLE_TEST=ON)

**specs/**

- Purpose: Feature specifications, acceptance criteria, task checklists
- 001-fcitx5-sekka-impl: Main implementation phase spec
- Non-executable documentation

**e2e/**

- Purpose: Real-process E2E verification against an isolated fcitx5 (own dbus-daemon, own HOME/XDG_*, no Wayland/X11) — never touches the developer's real desktop fcitx5 (see `PROJECT.md` §Context「検証環境の制約」)
- Contains: `conftest.py`/`dbus_helpers.py` fixtures (mini-dict and full-dict sessions), `pytest.ini` marker definitions, `test_*.py` modules covering conversion flow, key operations, fuzzy search, dictionary load/error, network isolation, and full-dictionary latency
- Language: Python (pytest), driving the addon over `org.fcitx.Fcitx.InputContext1` via jeepney
- Run: `cd e2e && pytest -ra` (full, includes `fulldict`-marked tests) or `pytest -m "not fulldict" -ra` (mini-dict subset only); wired into `workflow.test_command` as the third gate layer since Phase 3 (D-80)
- Added: Phase 2 (02-02-PLAN.md); extended through Phase 2.1 and Phase 3

**.sekka-prefix/**

- Purpose: Local installation directory for libsekka (development workflow)
- Created by: `cargo cinstall --prefix=.sekka-prefix`
- Used by: fcitx5-sekka's CMake build (via PKG_CONFIG_PATH)
- Committed: No (in .gitignore)

## Key File Locations

**Entry Points:**

| File | Purpose |
|------|---------|
| `libsekka/src/context.rs:SekkaContext::process_key()` | Romanized character input handler |
| `fcitx5-sekka/src/sekka.cpp:SekkaState::keyEvent()` | fcitx5 key event dispatch |
| `libsekka/src/capi.rs:sekka_context_new()` | Context allocation (FFI boundary) |
| `fcitx5-sekka/src/sekka.cpp:SekkaEngine::activate()` | Input method activation hook |

**Configuration:**

| File | Purpose |
|------|---------|
| `fcitx5-sekka/src/sekkaconfig.h` | Configuration struct definitions |
| `fcitx5-sekka/src/sekka.cpp:SekkaEngine constructor` | Config file parsing (`conf/sekka.conf`) |
| `libsekka/Cargo.toml` | Rust dependency versions, C API metadata |

**Core Logic:**

| File | Purpose |
|------|---------|
| `libsekka/src/context.rs` | State machine, conversion pipeline |
| `libsekka/src/romaji.rs` | Romanization syllable completion |
| `libsekka/src/conversion.rs` | Uppercase pattern analysis, mode detection |
| `libsekka/src/dictionary/mod.rs` | Dictionary interface, entry structures |
| `libsekka/src/candidate.rs` | Ranking, sorting, kind-based priority |
| `libsekka/src/fuzzy.rs` | Jaro-Winkler similarity scoring |

**Testing:**

| File | Purpose |
|------|---------|
| `fcitx5-sekka/test/basic_test.cpp` | Integration test suite (GTest) |
| `libsekka/benches/conversion_bench.rs` | Performance benchmarks (Criterion) |
| `libsekka/c_tests/` | C FFI contract tests |

**Utilities:**

| File | Purpose |
|------|---------|
| `libsekka/bin/sekka-dict-tool.rs` | CLI: dictionary inspection, format conversion |
| `flake.nix` | Development environment (Rust, CMake, fcitx5) |
| `.envrc` | direnv integration (auto-loads flake.nix) |

## Naming Conventions

**Files:**

- Rust files: `snake_case.rs` (e.g., `romaji.rs`, `context.rs`, `dictionary.rs`)
- C++ files: `lowercase.cpp` / `lowercase.h` (e.g., `sekka.cpp`, `sekkacandidatelist.h`)
- Module grouping: `mod.rs` for trait/interface definitions; `implementation_name.rs` for concrete types
- Cargo workspace: Single workspace in repo root (libsekka only; fcitx5-sekka is CMake-based)

**Directories:**

- Rust modules: `lowercase` (e.g., `src/dictionary/`)
- C++ subdirectories: By component (e.g., `fcitx5-sekka/src/`, `fcitx5-sekka/test/`)
- Build output: `target/` (Rust), `build/` (CMake); never committed

**Functions:**

- Rust: `snake_case` (e.g., `process_key`, `trigger_conversion`, `sort_candidates`)
- C FFI: `snake_case` with module prefix (e.g., `sekka_context_new`, `sekka_context_process_key_event`)
- C++: `camelCase` methods (e.g., `SekkaEngine::activate`, `SekkaState::keyEvent`), `snake_case` free functions

**Types:**

- Rust: `PascalCase` (e.g., `SekkaContext`, `Candidate`, `ConversionMode`)
- C FFI opaque types: `PascalCase` + `Ffi` suffix (e.g., `SekkaContextFfi`, `SekkaDictionaryFfi`)
- C++: `PascalCase` (e.g., `SekkaEngine`, `SekkaState`)

**Variables:**

- Rust: `snake_case` (e.g., `romaji_buffer`, `candidate_index`, `dictionaries`)
- C++: `snake_case` (e.g., `ic_`, `ctx_`, `engine_`); member fields use trailing underscore

## Where to Add New Code

**New Feature (Kanji Conversion Strategy):**

- Primary code: `libsekka/src/conversion.rs` (extend ConversionMode enum and analyze_input logic) or `libsekka/src/candidate.rs` (modify filtering rules)
- Tests: `libsekka/c_tests/` for FFI-level tests, `fcitx5-sekka/test/` for integration tests
- Config: `fcitx5-sekka/src/sekkaconfig.h` if user-tunable parameters needed

**New Dictionary Format:**

- Implementation: Create `libsekka/src/dictionary/new_format.rs` implementing the `Dictionary` trait
- Registration: Add variant to factory in `libsekka/src/capi.rs:sekka_file_dict_new()` or similar
- Tests: `libsekka/c_tests/` to verify FFI interface

**New Romanization Rule:**

- Implementation: `libsekka/src/romaji.rs:build_romaji_rules()` function (append rule to rules vector)
- Tests: Add test case to conversion_bench.rs or new test module

**UI Enhancement (Candidate Display):**

- Implementation: `fcitx5-sekka/src/sekkacandidatelist.cpp`
- Tests: `fcitx5-sekka/test/basic_test.cpp` with mock candidate data

**New Utility Tool:**

- Implementation: Create `libsekka/bin/new-tool.rs` (or add mode to sekka-dict-tool.rs)
- Build: Add `[[bin]]` entry to `libsekka/Cargo.toml`

**New Performance Benchmark:**

- Implementation: `libsekka/benches/feature_bench.rs` (use Criterion framework)
- Build: Add `[[bench]]` entry to `libsekka/Cargo.toml`

## Special Directories

**target/ (libsekka):**

- Purpose: Rust build artifacts (debug, release, test binaries)
- Generated: Yes (by `cargo build`)
- Committed: No (in .gitignore)
- Size: ~500MB+ (includes all dependencies and build intermediates)

**build/ (fcitx5-sekka):**

- Purpose: CMake build output (object files, final binaries)
- Generated: Yes (by `cmake --build`)
- Committed: No (in .gitignore)
- Cleanup: `rm -rf build/` to force clean rebuild

**.sekka-prefix/:**

- Purpose: Local libsekka installation for development (installed headers, libs, pkg-config)
- Generated: Yes (by `cargo cinstall`)
- Committed: No (in .gitignore)
- Used by: fcitx5-sekka CMake build via PKG_CONFIG_PATH
- Cleanup: Safe to delete; rebuild with `cargo cinstall --prefix=.sekka-prefix`

**.specify/ (Specify template output):**

- Purpose: Generated specification files, tracking, checklists
- Generated: Yes (by Specify CLI)
- Committed: No (in .gitignore)

**.claude/ (GSD tooling, this agent's configs):**

- Purpose: Claude Code / GSD configuration, memory, command definitions
- Generated: Partially (some auto-generated, some user-created)
- Committed: No (in .gitignore, tooling only)
- Note: Out of scope for project architecture analysis

## Module Organization

**libsekka/src/lib.rs:**

```rust
pub mod candidate;
pub mod capi;
pub mod context;
pub mod conversion;
pub mod dictionary;
pub mod fuzzy;
pub mod romaji;
```

All modules re-exported; typical consumer uses `sekka::context::SekkaContext` or via C FFI.

**libsekka/src/dictionary/mod.rs exports:**

```rust
pub use file_dict::FileDict;
pub use user_dict::UserDict;
pub trait Dictionary { ... }
pub enum DictError { ... }
pub struct DictEntry { ... }
```

**libsekka/src/capi.rs exports:**

```c
// Opaque types
pub struct SekkaContextFfi { ... }
pub struct SekkaDictionaryFfi { ... }

// Functions
pub extern "C" fn sekka_context_new() -> *mut SekkaContextFfi;
pub extern "C" fn sekka_context_process_key_event(...) -> c_int;
pub extern "C" fn sekka_context_get_candidates(...) -> c_int;
// ... plus cleanup functions for memory safety
```

---

*Structure analysis: 2026-09-19*
