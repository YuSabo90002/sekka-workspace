# Docs Audit

Repo root: /home/yuta/Documents/sekka-fcitx5
Audited: 2026-11-11
Audited HEAD: af0ddd732b159f8b96dac93bb66358e61adcce95
Alignment mode: no

## Summary

| Verdict | Count |
|---------|-------|
| verified | 67 |
| stale | 17 |
| aspirational | 0 |
| unverifiable | 5 |
| descriptive docs (no testable claims) | 452 |

Worst drift: the GSD Core codebase map (.planning/codebase/*, 2026-09-19) and spec-kit plan still describe a sled-backed `file_dict.rs` master dictionary that was deleted on 2026-09-23 in favor of the mmap ImmutableFileDict.

## Doc: fcitx5-sekka/README.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "Reselection keys Ctrl-A / Ctrl-U / Ctrl-I・Ctrl-K / Ctrl-L / Ctrl-E, Ctrl-G cancel" | feature | verified | libsekka/src/capi.rs:146-182 ctrl_letter branches for j/n/p/m/g/a/u/i/k/l/e/r |
| "no numeric selection labels on candidates" | feature | verified | fcitx5-sekka/src/sekkacandidatelist.cpp:63-70 labels_ filled with empty Text |
| "wi/we produce うぃ/うぇ; ゐ/ゑ via yi / wyi / wye" | feature | verified | libsekka/src/romaji.rs:359-360, 507-509 |
| "realtime guide shown for 30 seconds after Ctrl-J" | feature | verified | libsekka/src/context.rs:337 GUIDE_WINDOW = Duration::from_secs(30); context.rs:1021; cargo test --offline (sidecar libsekka/) → lib 452 passed/1 ignored, bin 21, tests/realtime_guide 14, romaji_debt 3, slash_separator 18; exit 0 |
| "fcitx5 5.1.13 or later required" | config | verified | fcitx5-sekka/CMakeLists.txt:17 find_package(Fcitx5Core 5.1.13 REQUIRED) |
| "CMake 3.13+, C++20, gettext, GoogleTest only with -DENABLE_TEST=ON" | config | verified | fcitx5-sekka/CMakeLists.txt:1,4,24,41-42 |
| "notifications addon is optional" | integration | verified | fcitx5-sekka/src/sekka-addon.conf.in.in:13-14 [Addon/OptionalDependencies] 0=notifications |
| "cmake -S . -B build -DENABLE_TEST=ON; cmake --build build; ctest" | command | verified | cmake -S . -B <scratch> -DENABLE_TEST=ON && cmake --build && ctest (sidecar fcitx5-sekka/) → 100% tests passed, 0 failed out of 85 (linked against installed libsekka 0.5.0 found by pkg-config) |
| "cd build && ctest then sudo cmake --install build" | command | stale | README ja lines 74-75: after `cd build` the next line resolves `build` as build/build; also block starts with `cd libsekka` then `cmake -S .` (lines 65-72) without returning to fcitx5-sekka/ |
| "-DSEKKA_BUILD_DICT=ON off by default; installs master-dict.db 0444 into FCITX_INSTALL_PKGDATADIR/sekka" | config | verified | fcitx5-sekka/CMakeLists.txt:57, 110-112 PERMISSIONS OWNER_READ GROUP_READ WORLD_READ |
| "-DSEKKA_DICT_TOOL and -DSEKKA_SKKJISYO_SOURCE options" | config | verified | fcitx5-sekka/CMakeLists.txt:68; cmake/FetchSkkJisyo.cmake:36-46 |
| "dictionary search via StandardPaths PkgData, writable dictionaries refused" | feature | verified | fcitx5-sekka/src/sekkadictpath.cpp:35,50,95-96,200 |
| "not-found notification lists first 3 locations plus remaining count" | feature | verified | fcitx5-sekka/src/sekkadictpath.h:158 kMaxShownSearchLocations = 3; sekka.cpp:711-726 |
| "v1.0 default /usr/share/fcitx5/sekka/master-dict.db treated as empty, config not rewritten" | config | verified | fcitx5-sekka/src/sekkaconfig.h kLegacyDefaultDictionaryPath + applyLegacyDictionaryPathDefault |
| "settings: dictionary path empty, user dictionary path empty, conversion key Control+j" | config | verified | fcitx5-sekka/src/sekkaconfig.h FCITX_CONFIGURATION DictionaryPath/UserDictionaryPath defaults "", TriggerKey Key("Control+j") |
| "license GPL-3.0-or-later" | structure | verified | fcitx5-sekka/LICENSE present; SPDX headers in fcitx5-sekka/src/*.h |

## Doc: fcitx5-sekka/README.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "Reselection keys Ctrl-A / Ctrl-U / Ctrl-I・Ctrl-K / Ctrl-L / Ctrl-E, Ctrl-G cancel" | feature | verified | libsekka/src/capi.rs:146-182 ctrl_letter branches for j/n/p/m/g/a/u/i/k/l/e/r |
| "no numeric selection labels on candidates" | feature | verified | fcitx5-sekka/src/sekkacandidatelist.cpp:63-70 labels_ filled with empty Text |
| "wi/we produce うぃ/うぇ; ゐ/ゑ via yi / wyi / wye" | feature | verified | libsekka/src/romaji.rs:359-360, 507-509 |
| "realtime guide shown for 30 seconds after Ctrl-J" | feature | verified | libsekka/src/context.rs:337 GUIDE_WINDOW = Duration::from_secs(30); context.rs:1021; cargo test --offline (sidecar libsekka/) → lib 452 passed/1 ignored, bin 21, tests/realtime_guide 14, romaji_debt 3, slash_separator 18; exit 0 |
| "fcitx5 5.1.13 or later required" | config | verified | fcitx5-sekka/CMakeLists.txt:17 find_package(Fcitx5Core 5.1.13 REQUIRED) |
| "CMake 3.13+, C++20, gettext, GoogleTest only with -DENABLE_TEST=ON" | config | verified | fcitx5-sekka/CMakeLists.txt:1,4,24,41-42 |
| "notifications addon is optional" | integration | verified | fcitx5-sekka/src/sekka-addon.conf.in.in:13-14 [Addon/OptionalDependencies] 0=notifications |
| "cmake -S . -B build -DENABLE_TEST=ON; cmake --build build; ctest" | command | verified | cmake -S . -B <scratch> -DENABLE_TEST=ON && cmake --build && ctest (sidecar fcitx5-sekka/) → 100% tests passed, 0 failed out of 85 (linked against installed libsekka 0.5.0 found by pkg-config) |
| "cd build && ctest then sudo cmake --install build" | command | stale | README en lines 82-83: after `cd build` the next line resolves `build` as build/build; also block starts with `cd libsekka` then `cmake -S .` (lines 73-80) without returning to fcitx5-sekka/ |
| "-DSEKKA_BUILD_DICT=ON off by default; installs master-dict.db 0444 into FCITX_INSTALL_PKGDATADIR/sekka" | config | verified | fcitx5-sekka/CMakeLists.txt:57, 110-112 PERMISSIONS OWNER_READ GROUP_READ WORLD_READ |
| "-DSEKKA_DICT_TOOL and -DSEKKA_SKKJISYO_SOURCE options" | config | verified | fcitx5-sekka/CMakeLists.txt:68; cmake/FetchSkkJisyo.cmake:36-46 |
| "dictionary search via StandardPaths PkgData, writable dictionaries refused" | feature | verified | fcitx5-sekka/src/sekkadictpath.cpp:35,50,95-96,200 |
| "not-found notification lists first 3 locations plus remaining count" | feature | verified | fcitx5-sekka/src/sekkadictpath.h:158 kMaxShownSearchLocations = 3; sekka.cpp:711-726 |
| "v1.0 default /usr/share/fcitx5/sekka/master-dict.db treated as empty, config not rewritten" | config | verified | fcitx5-sekka/src/sekkaconfig.h kLegacyDefaultDictionaryPath + applyLegacyDictionaryPathDefault |
| "settings: dictionary path empty, user dictionary path empty, conversion key Control+j" | config | verified | fcitx5-sekka/src/sekkaconfig.h FCITX_CONFIGURATION DictionaryPath/UserDictionaryPath defaults "", TriggerKey Key("Control+j") |
| "license GPL-3.0-or-later" | structure | verified | fcitx5-sekka/LICENSE present; SPDX headers in fcitx5-sekka/src/*.h |

## Doc: libsekka/README.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "numeric input 2023 → ２０２３ / 2023 / 二〇二三 / 二千二十三; 2023nen → 二千二十三年" | feature | verified | libsekka/src/context.rs:3755, 3810, 3846 tests; cargo test --offline (sidecar libsekka/) → lib 452 passed/1 ignored, bin 21, tests/realtime_guide 14, romaji_debt 3, slash_separator 18; exit 0 |
| "fuzzy stage 4 Jaro-Winkler threshold 0.94" | feature | verified | libsekka/src/fuzzy.rs:13,29 |
| "immutable master dictionary FORMAT_VERSION = 2, mmap" | structure | verified | libsekka/src/dictionary/dict_format.rs:68; immutable_dict.rs:63 Mmap::map |
| "SKK-JISYO.L whole: 175,789 keys / about 21.7 MB" | status | unverifiable | README ja Structure section; needs fetching SKK-JISYO.L (network) and running sekka-dict-tool convert |
| "user dictionary uses sled" | integration | verified | libsekka/Cargo.toml:22 sled = "0.34"; libsekka/src/dictionary/user_dict.rs |
| "cargo build --release / cargo test" | command | verified | cargo test --offline (sidecar libsekka/) → lib 452 passed/1 ignored, bin 21, tests/realtime_guide 14, romaji_debt 3, slash_separator 18; exit 0 |
| "sekka-dict-tool convert <in> --output <out>; dump <user-dict>" | command | verified | libsekka/bin/sekka-dict-tool.rs:12,34-40 usage text |
| "generated master-dict.db is 0444" | feature | verified | libsekka/bin/sekka-dict-tool.rs:340 set_permissions 0o444; test at :790 |
| "ported files carry SPDX headers crediting Kiyoka Nishiyama" | structure | verified | head -5 of libsekka/src/{kana_romaji,fuzzy,roman_index,symspell,candidate,conversion}.rs each contain 'Kiyoka' |
| "license GPL-3.0-or-later" | config | verified | libsekka/Cargo.toml:6 license = "GPL-3.0-or-later"; libsekka/LICENSE present |

## Doc: libsekka/README.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "numeric input 2023 → ２０２３ / 2023 / 二〇二三 / 二千二十三; 2023nen → 二千二十三年" | feature | verified | libsekka/src/context.rs:3755, 3810, 3846 tests; cargo test --offline (sidecar libsekka/) → lib 452 passed/1 ignored, bin 21, tests/realtime_guide 14, romaji_debt 3, slash_separator 18; exit 0 |
| "fuzzy stage 4 Jaro-Winkler threshold 0.94" | feature | verified | libsekka/src/fuzzy.rs:13,29 |
| "immutable master dictionary FORMAT_VERSION = 2, mmap" | structure | verified | libsekka/src/dictionary/dict_format.rs:68; immutable_dict.rs:63 Mmap::map |
| "SKK-JISYO.L whole: 175,789 keys / about 21.7 MB" | status | unverifiable | README en Structure section; needs fetching SKK-JISYO.L (network) and running sekka-dict-tool convert |
| "user dictionary uses sled" | integration | verified | libsekka/Cargo.toml:22 sled = "0.34"; libsekka/src/dictionary/user_dict.rs |
| "cargo build --release / cargo test" | command | verified | cargo test --offline (sidecar libsekka/) → lib 452 passed/1 ignored, bin 21, tests/realtime_guide 14, romaji_debt 3, slash_separator 18; exit 0 |
| "sekka-dict-tool convert <in> --output <out>; dump <user-dict>" | command | verified | libsekka/bin/sekka-dict-tool.rs:12,34-40 usage text |
| "generated master-dict.db is 0444" | feature | verified | libsekka/bin/sekka-dict-tool.rs:340 set_permissions 0o444; test at :790 |
| "ported files carry SPDX headers crediting Kiyoka Nishiyama" | structure | verified | head -5 of libsekka/src/{kana_romaji,fuzzy,roman_index,symspell,candidate,conversion}.rs each contain 'Kiyoka' |
| "license GPL-3.0-or-later" | config | verified | libsekka/Cargo.toml:6 license = "GPL-3.0-or-later"; libsekka/LICENSE present |

## Doc: PUBLISHING.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "origin is sekka-workspace; public mirrors libsekka and fcitx5-sekka" | integration | verified | git remote -v → origin github.com/YuSabo90002/sekka-workspace, libsekka-public, fcitx5-sekka-public |
| "local branches pub/libsekka, pub/fcitx5-sekka and tags mirror/<name> exist" | structure | verified | git show-ref → refs/heads/pub/{libsekka,fcitx5-sekka}, refs/tags/mirror/{libsekka,fcitx5-sekka} at dbff5fa |
| "tools/mirror.sh <prefix> [--push]" | command | verified | tools/mirror.sh:4-5,19-27 usage and pub/ mirror/ refs (not executed: would mutate branches/push) |
| "fcitx5-sekka CI references libsekka v<version> tag from GITHUB_ACTION_BUILD_SEKKA_VERSION" | integration | verified | fcitx5-sekka/CMakeLists.txt:28 =0.6.0; git ls-remote --tags libsekka-public → refs/tags/v0.6.0 |
| "GSD はコードと `.planning/` を1コミットで進める前提" | integration | stale | PUBLISHING.md:15-17; HEAD af0ddd7 switched workflow to GSD Path (.project/), .planning/ kept only as migration source |

## Doc: CLAUDE.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "Project Structure: src/ tests/" | structure | stale | CLAUDE.md:11-14; repo top level has libsekka/, fcitx5-sekka/, e2e/, specs/ and no src/ or tests/ (git ls-files) |

## Doc: .planning/PROJECT.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "cargo test lib 452 + bin 21 + integration 35, ctest 85" | status | verified | cargo test --offline (sidecar libsekka/) → lib 452 passed/1 ignored, bin 21, tests/realtime_guide 14, romaji_debt 3, slash_separator 18; exit 0; cmake -S . -B <scratch> -DENABLE_TEST=ON && cmake --build && ctest (sidecar fcitx5-sekka/) → 100% tests passed, 0 failed out of 85 (linked against installed libsekka 0.5.0 found by pkg-config) |
| "fcitx5-sekka C++ src/ 1,247 lines / headers 806; E2E Python 11,155 lines" | status | verified | cat fcitx5-sekka/src/*.cpp \| wc -l → 1247; *.h → 806; git ls-files e2e/*.py \| wc -l → 11155 |
| "libsekka Rust src/ 19,548行" | status | stale | PROJECT.md:15; cat $(git ls-files 'libsekka/src/*.rs') \| wc -l → 19552 (post-v1.5 cargo fmt commit f20aa46) |
| "pytest 230 passed + 1 xfailed" | status | unverifiable | PROJECT.md:15; E2E needs isolated fcitx5/dbus harness, not run per user constraint |
| "sekka_context_set_trigger_key / set_fuzzy_threshold deleted (D-110/D-112)" | structure | verified | grep set_trigger_key\|fuzzy_threshold libsekka/src/capi.rs → no match |
| "fcitx5 lower bound 5.1.13" | config | verified | fcitx5-sekka/CMakeLists.txt:17 |

## Doc: .planning/STATE.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "milestone v1.5 complete, state_head 50b9c89" | status | verified | git cat-file --batch-check → 50b9c89 commit; tag v1.5 exists |
| "次 milestone の計画待ち（/gsd-new-milestone）" | status | stale | .planning/STATE.md:26; HEAD af0ddd7 replaced GSD Core with GSD Path; .claude/gsd-core absent |

## Doc: .planning/ROADMAP.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "milestones v1.0-v1.5 shipped with archives milestones/v1.x-ROADMAP.md" | status | verified | ls .planning/milestones → v1.0..v1.5 ROADMAP/REQUIREMENTS/MILESTONE-AUDIT and v1.x-phases; git tag -l 'v1*' → v1.0..v1.5 |

## Doc: .planning/MILESTONES.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "Git ranges per milestone (3d27f24→50b9c89 ... be547c1→c37755a)" | status | verified | git cat-file --batch-check on all 12 hashes → all commits |

## Doc: .planning/WINDOWS.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "window 2 (e2e/test_fuzzy_search.py Konnitiha xfail) status open" | status | stale | .planning/WINDOWS.md row 2; e2e/test_fuzzy_search.py:40-45 says xfail removed in 03.1-05; todo moved to .planning/todos/done/symspell-second-layer-for-kunreisiki-fuzzy-match.md |

## Doc: .planning/codebase/ARCHITECTURE.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "FileDict read-only master dictionary backed by sled in file_dict.rs" | structure | stale | ARCHITECTURE.md:79; libsekka/src/dictionary/file_dict.rs absent at HEAD (deleted in 5715e5f, 2026-09-23); master dict is ImmutableFileDict (libsekka/src/dictionary/immutable_dict.rs); Analysis Date 2026-09-19 |

## Doc: .planning/codebase/STRUCTURE.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "dictionary/file_dict.rs read-only file-based dictionary (sled backend)" | structure | stale | STRUCTURE.md:28,91,304; libsekka/src/dictionary/file_dict.rs absent at HEAD (deleted in 5715e5f, 2026-09-23); master dict is ImmutableFileDict (libsekka/src/dictionary/immutable_dict.rs); Analysis Date 2026-09-19 |
| "e2e/ pytest harness with pytest.ini markers" | structure | verified | e2e/pytest.ini and 30 e2e/test_*.py tracked |

## Doc: .planning/codebase/CONVENTIONS.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "example code from libsekka/src/dictionary/file_dict.rs; pub mod file_dict" | structure | stale | CONVENTIONS.md:13,83,234; libsekka/src/dictionary/file_dict.rs absent at HEAD (deleted in 5715e5f, 2026-09-23); master dict is ImmutableFileDict (libsekka/src/dictionary/immutable_dict.rs); Analysis Date 2026-09-19 |

## Doc: .planning/codebase/TESTING.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "file_dict.rs contains #[cfg(test)] tests" | structure | stale | TESTING.md:76,123; libsekka/src/dictionary/file_dict.rs absent at HEAD (deleted in 5715e5f, 2026-09-23); master dict is ImmutableFileDict (libsekka/src/dictionary/immutable_dict.rs); Analysis Date 2026-09-19 |

## Doc: .planning/codebase/CONCERNS.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "concerns located in libsekka/src/dictionary/file_dict.rs" | structure | stale | CONCERNS.md:56,132,141; libsekka/src/dictionary/file_dict.rs absent at HEAD (deleted in 5715e5f, 2026-09-23); master dict is ImmutableFileDict (libsekka/src/dictionary/immutable_dict.rs); Analysis Date 2026-09-19 |

## Doc: .planning/codebase/INTEGRATIONS.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "fcitx5-sekka/data/dictionary_list.in dictionary list manifest" | structure | stale | INTEGRATIONS.md:30,98; no fcitx5-sekka/data/ in git ls-files |

## Doc: .planning/codebase/STACK.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "sled 0.34 embedded key-value database" | integration | verified | libsekka/Cargo.toml:22 |

## Doc: .planning/todos/pending/2026-09-27-restore-worktree-isolation-despite-missing-origin-remote.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "worktree isolation blocked by missing origin remote; files under .claude/gsd-core/" | status | stale | todo frontmatter files list; git remote -v shows origin (sekka-workspace); .claude/gsd-core absent at HEAD af0ddd7 |

## Doc: specs/001-fcitx5-sekka-impl/plan.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "libsekka/src/dictionary/file_dict.rs and fcitx5-sekka/data/dictionary_list.in in layout; sled storage" | structure | stale | plan.md:17-18,76,101; libsekka/src/dictionary/file_dict.rs absent at HEAD (deleted in 5715e5f, 2026-09-23); master dict is ImmutableFileDict (libsekka/src/dictionary/immutable_dict.rs); no fcitx5-sekka/data/ |

## Doc: specs/001-fcitx5-sekka-impl/tasks.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "54/54 tasks checked [x]" | status | verified | grep -c '- [x]' → 54; '- [ ]' → 0 |
| "[x] T042 C ABI sekka_context_set_trigger_key, sekka_context_set_fuzzy_threshold" | status | stale | tasks.md:124; functions absent from libsekka/src/capi.rs (deleted, PROJECT.md:137 D-110/D-112); T017 file_dict.rs also absent |

## Doc: specs/001-fcitx5-sekka-impl/contracts/libsekka-capi.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "C ABI functions listed in the contract" | integration | verified | all 24 sekka_* names in the contract appear as extern "C" fns in libsekka/src/capi.rs (comm -23 empty) |

## Doc: specs/001-fcitx5-sekka-impl/data-model.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "master dict immutable mmap ImmutableFileDict, user dict sled::Db" | structure | verified | data-model.md:120; libsekka/src/dictionary/immutable_dict.rs:63; user_dict.rs |

## Doc: specs/001-fcitx5-sekka-impl/quickstart.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "cargo run --bin sekka-dict-tool -- convert <SKK-JISYO.L> --output" | command | verified | libsekka/bin/sekka-dict-tool.rs:12 usage matches |
| "cargo test / ctest" | command | verified | cargo test --offline (sidecar libsekka/) → lib 452 passed/1 ignored, bin 21, tests/realtime_guide 14, romaji_debt 3, slash_separator 18; exit 0; cmake -S . -B <scratch> -DENABLE_TEST=ON && cmake --build && ctest (sidecar fcitx5-sekka/) → 100% tests passed, 0 failed out of 85 (linked against installed libsekka 0.5.0 found by pkg-config) |
| "fcitx5 -r then fcitx5-configtool to enable Sekka" | command | unverifiable | quickstart.md:83-86; would restart the user's desktop fcitx5 (forbidden by user constraint) |

## Doc: .specify/memory/constitution.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "cargo clippy warning-free; cargo fmt --check" | command | verified | cargo clippy --offline --all-targets (sidecar libsekka) → 0 warnings; cargo fmt --check → exit 0 |
| "unsafe blocks limited to capi.rs" | structure | stale | constitution.md:93-94; libsekka/src/dictionary/immutable_dict.rs:63 `unsafe { Mmap::map(&file) }` outside capi.rs (exception clause requires PR review, not recorded in repo) |
| "RSS of libsekka + fcitx5-sekka at most 20MB" | status | unverifiable | constitution.md:178-179; needs a running fcitx5 with full dictionary (master dict alone ~21.7MB mmapped per libsekka/README.md) |

## Descriptive docs

Scope: archived GSD Core history (.planning/milestones/**, debug/resolved, todos/completed and todos/done, research, intel, RETROSPECTIVE, INGEST-CONFLICTS) records past plans, reviews, and measurements whose claims are historical rather than current product claims; GSD Path contract files (AGENTS.md, WORKFLOW.md, .claude/CLAUDE.md) and spec-kit tooling (.claude/commands/speckit.*, .specify/templates/*) describe installed dependencies, not this product. The remaining spec-kit spec.md, research.md, and checklists are original requirement records without current-state claims.

- .claude/CLAUDE.md
- .claude/commands/speckit.analyze.md
- .claude/commands/speckit.checklist.md
- .claude/commands/speckit.clarify.md
- .claude/commands/speckit.constitution.md
- .claude/commands/speckit.implement.md
- .claude/commands/speckit.plan.md
- .claude/commands/speckit.specify.md
- .claude/commands/speckit.tasks.md
- .claude/commands/speckit.taskstoissues.md
- .planning/INGEST-CONFLICTS.md
- .planning/RETROSPECTIVE.md
- .planning/debug/resolved/g-01.1-2-backspace-fallback.md
- .planning/debug/resolved/g-01.1-4-focus-commit-wrong-ic.md
- .planning/debug/resolved/g-01.1-6a-candidate-dedup.md
- .planning/debug/resolved/g-01.1-6b-kanji-ranking.md
- .planning/intel/SYNTHESIS.md
- .planning/intel/constraints.md
- .planning/intel/context.md
- .planning/intel/decisions.md
- .planning/intel/requirements.md
- .planning/milestones/v1.0-MILESTONE-AUDIT.md
- .planning/milestones/v1.0-REQUIREMENTS.md
- .planning/milestones/v1.0-ROADMAP.md
- .planning/milestones/v1.0-phases/01.1-original-sekka-operation-model/01.1-01-PLAN.md
- .planning/milestones/v1.0-phases/01.1-original-sekka-operation-model/01.1-01-SUMMARY.md
- .planning/milestones/v1.0-phases/01.1-original-sekka-operation-model/01.1-02-PLAN.md
- .planning/milestones/v1.0-phases/01.1-original-sekka-operation-model/01.1-02-SUMMARY.md
- .planning/milestones/v1.0-phases/01.1-original-sekka-operation-model/01.1-03-PLAN.md
- .planning/milestones/v1.0-phases/01.1-original-sekka-operation-model/01.1-03-SUMMARY.md
- .planning/milestones/v1.0-phases/01.1-original-sekka-operation-model/01.1-04-PLAN.md
- .planning/milestones/v1.0-phases/01.1-original-sekka-operation-model/01.1-04-SUMMARY.md
- .planning/milestones/v1.0-phases/01.1-original-sekka-operation-model/01.1-05-PLAN.md
- .planning/milestones/v1.0-phases/01.1-original-sekka-operation-model/01.1-05-SUMMARY.md
- .planning/milestones/v1.0-phases/01.1-original-sekka-operation-model/01.1-CONTEXT.md
- .planning/milestones/v1.0-phases/01.1-original-sekka-operation-model/01.1-DISCUSSION-LOG.md
- .planning/milestones/v1.0-phases/01.1-original-sekka-operation-model/01.1-PATTERNS.md
- .planning/milestones/v1.0-phases/01.1-original-sekka-operation-model/01.1-RESEARCH.md
- .planning/milestones/v1.0-phases/01.1-original-sekka-operation-model/01.1-REVIEW.md
- .planning/milestones/v1.0-phases/01.1-original-sekka-operation-model/01.1-UAT.md
- .planning/milestones/v1.0-phases/01.1-original-sekka-operation-model/01.1-VALIDATION.md
- .planning/milestones/v1.0-phases/01.1-original-sekka-operation-model/01.1-VERIFICATION.md
- .planning/milestones/v1.0-phases/01.2-reselection-redesign/01.2-01-PLAN.md
- .planning/milestones/v1.0-phases/01.2-reselection-redesign/01.2-01-SUMMARY.md
- .planning/milestones/v1.0-phases/01.2-reselection-redesign/01.2-02-PLAN.md
- .planning/milestones/v1.0-phases/01.2-reselection-redesign/01.2-02-SUMMARY.md
- .planning/milestones/v1.0-phases/01.2-reselection-redesign/01.2-03-PLAN.md
- .planning/milestones/v1.0-phases/01.2-reselection-redesign/01.2-03-SUMMARY.md
- .planning/milestones/v1.0-phases/01.2-reselection-redesign/01.2-04-PLAN.md
- .planning/milestones/v1.0-phases/01.2-reselection-redesign/01.2-04-SUMMARY.md
- .planning/milestones/v1.0-phases/01.2-reselection-redesign/01.2-05-PLAN.md
- .planning/milestones/v1.0-phases/01.2-reselection-redesign/01.2-05-SUMMARY.md
- .planning/milestones/v1.0-phases/01.2-reselection-redesign/01.2-CONTEXT.md
- .planning/milestones/v1.0-phases/01.2-reselection-redesign/01.2-DISCUSSION-LOG.md
- .planning/milestones/v1.0-phases/01.2-reselection-redesign/01.2-PATTERNS.md
- .planning/milestones/v1.0-phases/01.2-reselection-redesign/01.2-RESEARCH.md
- .planning/milestones/v1.0-phases/01.2-reselection-redesign/01.2-REVIEW.md
- .planning/milestones/v1.0-phases/01.2-reselection-redesign/01.2-VALIDATION.md
- .planning/milestones/v1.0-phases/01.2-reselection-redesign/01.2-VERIFICATION.md
- .planning/milestones/v1.0-phases/01.2-reselection-redesign/reference-01.1-06-PLAN.superseded.md
- .planning/milestones/v1.0-phases/01.3-ascii-punctuation-conversion/01.3-01-PLAN.md
- .planning/milestones/v1.0-phases/01.3-ascii-punctuation-conversion/01.3-01-SUMMARY.md
- .planning/milestones/v1.0-phases/01.3-ascii-punctuation-conversion/01.3-02-PLAN.md
- .planning/milestones/v1.0-phases/01.3-ascii-punctuation-conversion/01.3-02-SUMMARY.md
- .planning/milestones/v1.0-phases/01.3-ascii-punctuation-conversion/01.3-03-PLAN.md
- .planning/milestones/v1.0-phases/01.3-ascii-punctuation-conversion/01.3-03-SUMMARY.md
- .planning/milestones/v1.0-phases/01.3-ascii-punctuation-conversion/01.3-CONTEXT.md
- .planning/milestones/v1.0-phases/01.3-ascii-punctuation-conversion/01.3-DISCUSSION-LOG.md
- .planning/milestones/v1.0-phases/01.3-ascii-punctuation-conversion/01.3-PATTERNS.md
- .planning/milestones/v1.0-phases/01.3-ascii-punctuation-conversion/01.3-RESEARCH.md
- .planning/milestones/v1.0-phases/01.3-ascii-punctuation-conversion/01.3-REVIEW-FIX.md
- .planning/milestones/v1.0-phases/01.3-ascii-punctuation-conversion/01.3-REVIEW.md
- .planning/milestones/v1.0-phases/01.3-ascii-punctuation-conversion/01.3-UAT.md
- .planning/milestones/v1.0-phases/01.3-ascii-punctuation-conversion/01.3-VALIDATION.md
- .planning/milestones/v1.0-phases/01.3-ascii-punctuation-conversion/01.3-VERIFICATION.md
- .planning/milestones/v1.0-phases/01.4-learning-wiring/01.4-01-PLAN.md
- .planning/milestones/v1.0-phases/01.4-learning-wiring/01.4-01-SUMMARY.md
- .planning/milestones/v1.0-phases/01.4-learning-wiring/01.4-02-PLAN.md
- .planning/milestones/v1.0-phases/01.4-learning-wiring/01.4-02-SUMMARY.md
- .planning/milestones/v1.0-phases/01.4-learning-wiring/01.4-03-PLAN.md
- .planning/milestones/v1.0-phases/01.4-learning-wiring/01.4-03-SUMMARY.md
- .planning/milestones/v1.0-phases/01.4-learning-wiring/01.4-04-PLAN.md
- .planning/milestones/v1.0-phases/01.4-learning-wiring/01.4-04-SUMMARY.md
- .planning/milestones/v1.0-phases/01.4-learning-wiring/01.4-CONTEXT.md
- .planning/milestones/v1.0-phases/01.4-learning-wiring/01.4-DISCUSSION-LOG.md
- .planning/milestones/v1.0-phases/01.4-learning-wiring/01.4-PATTERNS.md
- .planning/milestones/v1.0-phases/01.4-learning-wiring/01.4-RESEARCH.md
- .planning/milestones/v1.0-phases/01.4-learning-wiring/01.4-REVIEW.md
- .planning/milestones/v1.0-phases/01.4-learning-wiring/01.4-SECURITY.md
- .planning/milestones/v1.0-phases/01.4-learning-wiring/01.4-UAT.md
- .planning/milestones/v1.0-phases/01.4-learning-wiring/01.4-VALIDATION.md
- .planning/milestones/v1.0-phases/01.4-learning-wiring/01.4-VERIFICATION.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-01-PLAN.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-01-SUMMARY.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-02-PLAN.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-02-SUMMARY.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-03-PLAN.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-03-SUMMARY.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-04-PLAN.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-04-SUMMARY.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-05-PLAN.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-05-SUMMARY.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-06-PLAN.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-06-SUMMARY.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-07-PLAN.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-07-SUMMARY.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-CONTEXT.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-DISCUSSION-LOG.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-PATTERNS.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-RESEARCH.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-REVIEW-FIX.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-REVIEW.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-SECURITY.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-VALIDATION.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-VERIFICATION.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/deferred-items.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-01-PLAN.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-01-SUMMARY.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-02-PLAN.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-02-SUMMARY.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-03-PLAN.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-03-SUMMARY.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-04-PLAN.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-04-SUMMARY.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-05-PLAN.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-05-SUMMARY.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-06-PLAN.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-06-SUMMARY.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-CONTEXT.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-DISCUSSION-LOG.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-PATTERNS.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-RESEARCH.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-REVIEW-FIX.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-REVIEW.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-SECURITY.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-UAT.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-VALIDATION.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-VERIFICATION.md
- .planning/milestones/v1.0-phases/03-dictionary-fuzzy-search/03-01-PLAN.md
- .planning/milestones/v1.0-phases/03-dictionary-fuzzy-search/03-01-SUMMARY.md
- .planning/milestones/v1.0-phases/03-dictionary-fuzzy-search/03-02-PLAN.md
- .planning/milestones/v1.0-phases/03-dictionary-fuzzy-search/03-02-SUMMARY.md
- .planning/milestones/v1.0-phases/03-dictionary-fuzzy-search/03-03-PLAN.md
- .planning/milestones/v1.0-phases/03-dictionary-fuzzy-search/03-03-SUMMARY.md
- .planning/milestones/v1.0-phases/03-dictionary-fuzzy-search/03-04-PLAN.md
- .planning/milestones/v1.0-phases/03-dictionary-fuzzy-search/03-04-SUMMARY.md
- .planning/milestones/v1.0-phases/03-dictionary-fuzzy-search/03-05-PLAN.md
- .planning/milestones/v1.0-phases/03-dictionary-fuzzy-search/03-05-SUMMARY.md
- .planning/milestones/v1.0-phases/03-dictionary-fuzzy-search/03-06-PLAN.md
- .planning/milestones/v1.0-phases/03-dictionary-fuzzy-search/03-06-SUMMARY.md
- .planning/milestones/v1.0-phases/03-dictionary-fuzzy-search/03-CONTEXT.md
- .planning/milestones/v1.0-phases/03-dictionary-fuzzy-search/03-DISCUSSION-LOG.md
- .planning/milestones/v1.0-phases/03-dictionary-fuzzy-search/03-PATTERNS.md
- .planning/milestones/v1.0-phases/03-dictionary-fuzzy-search/03-REVIEW.md
- .planning/milestones/v1.0-phases/03-dictionary-fuzzy-search/03-VERIFICATION.md
- .planning/milestones/v1.0-phases/03.1-symspell-2/03.1-01-PLAN.md
- .planning/milestones/v1.0-phases/03.1-symspell-2/03.1-01-SUMMARY.md
- .planning/milestones/v1.0-phases/03.1-symspell-2/03.1-02-PLAN.md
- .planning/milestones/v1.0-phases/03.1-symspell-2/03.1-02-SUMMARY.md
- .planning/milestones/v1.0-phases/03.1-symspell-2/03.1-03-PLAN.md
- .planning/milestones/v1.0-phases/03.1-symspell-2/03.1-03-SUMMARY.md
- .planning/milestones/v1.0-phases/03.1-symspell-2/03.1-04-PLAN.md
- .planning/milestones/v1.0-phases/03.1-symspell-2/03.1-04-SUMMARY.md
- .planning/milestones/v1.0-phases/03.1-symspell-2/03.1-05-PLAN.md
- .planning/milestones/v1.0-phases/03.1-symspell-2/03.1-05-SUMMARY.md
- .planning/milestones/v1.0-phases/03.1-symspell-2/03.1-CONTEXT.md
- .planning/milestones/v1.0-phases/03.1-symspell-2/03.1-DISCUSSION-LOG.md
- .planning/milestones/v1.0-phases/03.1-symspell-2/03.1-PATTERNS.md
- .planning/milestones/v1.0-phases/03.1-symspell-2/03.1-RESEARCH.md
- .planning/milestones/v1.0-phases/03.1-symspell-2/03.1-REVIEW.md
- .planning/milestones/v1.0-phases/03.1-symspell-2/03.1-SECURITY.md
- .planning/milestones/v1.0-phases/03.1-symspell-2/03.1-VALIDATION.md
- .planning/milestones/v1.0-phases/03.1-symspell-2/03.1-VERIFICATION.md
- .planning/milestones/v1.0-phases/04-user-dictionary-learning/04-01-PLAN.md
- .planning/milestones/v1.0-phases/04-user-dictionary-learning/04-01-SUMMARY.md
- .planning/milestones/v1.0-phases/04-user-dictionary-learning/04-02-PLAN.md
- .planning/milestones/v1.0-phases/04-user-dictionary-learning/04-02-SUMMARY.md
- .planning/milestones/v1.0-phases/04-user-dictionary-learning/04-03-PLAN.md
- .planning/milestones/v1.0-phases/04-user-dictionary-learning/04-03-SUMMARY.md
- .planning/milestones/v1.0-phases/04-user-dictionary-learning/04-04-PLAN.md
- .planning/milestones/v1.0-phases/04-user-dictionary-learning/04-04-SUMMARY.md
- .planning/milestones/v1.0-phases/04-user-dictionary-learning/04-05-PLAN.md
- .planning/milestones/v1.0-phases/04-user-dictionary-learning/04-05-SUMMARY.md
- .planning/milestones/v1.0-phases/04-user-dictionary-learning/04-CONTEXT.md
- .planning/milestones/v1.0-phases/04-user-dictionary-learning/04-DISCUSSION-LOG.md
- .planning/milestones/v1.0-phases/04-user-dictionary-learning/04-PATTERNS.md
- .planning/milestones/v1.0-phases/04-user-dictionary-learning/04-REQUIREMENTS-BEFORE-COMPLETE.md
- .planning/milestones/v1.0-phases/04-user-dictionary-learning/04-REQUIREMENTS-GUARD.md
- .planning/milestones/v1.0-phases/04-user-dictionary-learning/04-RESEARCH.md
- .planning/milestones/v1.0-phases/04-user-dictionary-learning/04-REVIEW.md
- .planning/milestones/v1.0-phases/04-user-dictionary-learning/04-SAVE-TIMING.md
- .planning/milestones/v1.0-phases/04-user-dictionary-learning/04-VALIDATION.md
- .planning/milestones/v1.0-phases/04-user-dictionary-learning/04-VERIFICATION.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-01-PLAN.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-01-SUMMARY.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-02-PLAN.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-02-SUMMARY.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-03-PLAN.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-03-SUMMARY.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-04-PLAN.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-04-SUMMARY.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-05-PLAN.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-05-SUMMARY.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-06-PLAN.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-06-SUMMARY.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-CONTEXT.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-DISCUSSION-LOG.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-PATTERNS.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-RESEARCH.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-REVIEW-FIX.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-REVIEW.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-SECURITY.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-UAT.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-VALIDATION.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-VERIFICATION.md
- .planning/milestones/v1.1-MILESTONE-AUDIT.md
- .planning/milestones/v1.1-REQUIREMENTS.md
- .planning/milestones/v1.1-ROADMAP.md
- .planning/milestones/v1.1-phases/06-standardpaths/06-01-PLAN.md
- .planning/milestones/v1.1-phases/06-standardpaths/06-01-SUMMARY.md
- .planning/milestones/v1.1-phases/06-standardpaths/06-02-PLAN.md
- .planning/milestones/v1.1-phases/06-standardpaths/06-02-SUMMARY.md
- .planning/milestones/v1.1-phases/06-standardpaths/06-03-PLAN.md
- .planning/milestones/v1.1-phases/06-standardpaths/06-03-SUMMARY.md
- .planning/milestones/v1.1-phases/06-standardpaths/06-04-PLAN.md
- .planning/milestones/v1.1-phases/06-standardpaths/06-04-SUMMARY.md
- .planning/milestones/v1.1-phases/06-standardpaths/06-05-PLAN.md
- .planning/milestones/v1.1-phases/06-standardpaths/06-05-SUMMARY.md
- .planning/milestones/v1.1-phases/06-standardpaths/06-CONTEXT.md
- .planning/milestones/v1.1-phases/06-standardpaths/06-DISCUSSION-LOG.md
- .planning/milestones/v1.1-phases/06-standardpaths/06-PATTERNS.md
- .planning/milestones/v1.1-phases/06-standardpaths/06-RESEARCH.md
- .planning/milestones/v1.1-phases/06-standardpaths/06-REVIEW.md
- .planning/milestones/v1.1-phases/06-standardpaths/06-SECURITY.md
- .planning/milestones/v1.1-phases/06-standardpaths/06-UAT.md
- .planning/milestones/v1.1-phases/06-standardpaths/06-VALIDATION.md
- .planning/milestones/v1.1-phases/06-standardpaths/06-VERIFICATION.md
- .planning/milestones/v1.1-phases/06-standardpaths/COVERAGE.md
- .planning/milestones/v1.1-phases/07-verification-docs/07-01-PLAN.md
- .planning/milestones/v1.1-phases/07-verification-docs/07-01-SUMMARY.md
- .planning/milestones/v1.1-phases/07-verification-docs/07-02-PLAN.md
- .planning/milestones/v1.1-phases/07-verification-docs/07-02-SUMMARY.md
- .planning/milestones/v1.1-phases/07-verification-docs/07-03-PLAN.md
- .planning/milestones/v1.1-phases/07-verification-docs/07-03-SUMMARY.md
- .planning/milestones/v1.1-phases/07-verification-docs/07-04-PLAN.md
- .planning/milestones/v1.1-phases/07-verification-docs/07-04-SUMMARY.md
- .planning/milestones/v1.1-phases/07-verification-docs/07-CONTEXT.md
- .planning/milestones/v1.1-phases/07-verification-docs/07-DISCUSSION-LOG.md
- .planning/milestones/v1.1-phases/07-verification-docs/07-PATTERNS.md
- .planning/milestones/v1.1-phases/07-verification-docs/07-RESEARCH.md
- .planning/milestones/v1.1-phases/07-verification-docs/07-REVIEW.md
- .planning/milestones/v1.1-phases/07-verification-docs/07-SECURITY.md
- .planning/milestones/v1.1-phases/07-verification-docs/07-UAT.md
- .planning/milestones/v1.1-phases/07-verification-docs/07-VALIDATION.md
- .planning/milestones/v1.1-phases/07-verification-docs/07-VERIFICATION.md
- .planning/milestones/v1.2-MILESTONE-AUDIT.md
- .planning/milestones/v1.2-REQUIREMENTS.md
- .planning/milestones/v1.2-ROADMAP.md
- .planning/milestones/v1.2-phases/08-candidate-ranking/08-01-PLAN.md
- .planning/milestones/v1.2-phases/08-candidate-ranking/08-01-SUMMARY.md
- .planning/milestones/v1.2-phases/08-candidate-ranking/08-02-PLAN.md
- .planning/milestones/v1.2-phases/08-candidate-ranking/08-02-SUMMARY.md
- .planning/milestones/v1.2-phases/08-candidate-ranking/08-03-PLAN.md
- .planning/milestones/v1.2-phases/08-candidate-ranking/08-03-SUMMARY.md
- .planning/milestones/v1.2-phases/08-candidate-ranking/08-CONTEXT.md
- .planning/milestones/v1.2-phases/08-candidate-ranking/08-DISCUSSION-LOG.md
- .planning/milestones/v1.2-phases/08-candidate-ranking/08-PATTERNS.md
- .planning/milestones/v1.2-phases/08-candidate-ranking/08-RESEARCH.md
- .planning/milestones/v1.2-phases/08-candidate-ranking/08-REVIEW-FIX.md
- .planning/milestones/v1.2-phases/08-candidate-ranking/08-REVIEW.md
- .planning/milestones/v1.2-phases/08-candidate-ranking/08-SECURITY.md
- .planning/milestones/v1.2-phases/08-candidate-ranking/08-UAT.md
- .planning/milestones/v1.2-phases/08-candidate-ranking/08-VALIDATION.md
- .planning/milestones/v1.2-phases/08-candidate-ranking/08-VERIFICATION.md
- .planning/milestones/v1.2-phases/09-backspace/09-01-PLAN.md
- .planning/milestones/v1.2-phases/09-backspace/09-01-SUMMARY.md
- .planning/milestones/v1.2-phases/09-backspace/09-02-PLAN.md
- .planning/milestones/v1.2-phases/09-backspace/09-02-SUMMARY.md
- .planning/milestones/v1.2-phases/09-backspace/09-03-PLAN.md
- .planning/milestones/v1.2-phases/09-backspace/09-03-SUMMARY.md
- .planning/milestones/v1.2-phases/09-backspace/09-04-PLAN.md
- .planning/milestones/v1.2-phases/09-backspace/09-04-SUMMARY.md
- .planning/milestones/v1.2-phases/09-backspace/09-CONTEXT.md
- .planning/milestones/v1.2-phases/09-backspace/09-D155-LOG.md
- .planning/milestones/v1.2-phases/09-backspace/09-D156-UAT.md
- .planning/milestones/v1.2-phases/09-backspace/09-DISCUSSION-LOG.md
- .planning/milestones/v1.2-phases/09-backspace/09-PATTERNS.md
- .planning/milestones/v1.2-phases/09-backspace/09-RESEARCH.md
- .planning/milestones/v1.2-phases/09-backspace/09-REVIEW.md
- .planning/milestones/v1.2-phases/09-backspace/09-SECURITY.md
- .planning/milestones/v1.2-phases/09-backspace/09-UAT.md
- .planning/milestones/v1.2-phases/09-backspace/09-VALIDATION.md
- .planning/milestones/v1.2-phases/09-backspace/09-VERIFICATION.md
- .planning/milestones/v1.2-phases/09-backspace/uat/README.md
- .planning/milestones/v1.3-MILESTONE-AUDIT.md
- .planning/milestones/v1.3-REQUIREMENTS.md
- .planning/milestones/v1.3-ROADMAP.md
- .planning/milestones/v1.3-phases/10-word-registration/10-01-PLAN.md
- .planning/milestones/v1.3-phases/10-word-registration/10-01-SUMMARY.md
- .planning/milestones/v1.3-phases/10-word-registration/10-02-PLAN.md
- .planning/milestones/v1.3-phases/10-word-registration/10-02-SUMMARY.md
- .planning/milestones/v1.3-phases/10-word-registration/10-03-PLAN.md
- .planning/milestones/v1.3-phases/10-word-registration/10-03-SUMMARY.md
- .planning/milestones/v1.3-phases/10-word-registration/10-04-PLAN.md
- .planning/milestones/v1.3-phases/10-word-registration/10-04-SUMMARY.md
- .planning/milestones/v1.3-phases/10-word-registration/10-05-PLAN.md
- .planning/milestones/v1.3-phases/10-word-registration/10-05-SUMMARY.md
- .planning/milestones/v1.3-phases/10-word-registration/10-06-PLAN.md
- .planning/milestones/v1.3-phases/10-word-registration/10-06-SUMMARY.md
- .planning/milestones/v1.3-phases/10-word-registration/10-CONTEXT.md
- .planning/milestones/v1.3-phases/10-word-registration/10-D170-UAT.md
- .planning/milestones/v1.3-phases/10-word-registration/10-DISCUSSION-LOG.md
- .planning/milestones/v1.3-phases/10-word-registration/10-PATTERNS.md
- .planning/milestones/v1.3-phases/10-word-registration/10-RESEARCH.md
- .planning/milestones/v1.3-phases/10-word-registration/10-REVIEW.md
- .planning/milestones/v1.3-phases/10-word-registration/10-SECURITY.md
- .planning/milestones/v1.3-phases/10-word-registration/10-VALIDATION.md
- .planning/milestones/v1.3-phases/10-word-registration/10-VERIFICATION.md
- .planning/milestones/v1.3-phases/11-alt/11-01-PLAN.md
- .planning/milestones/v1.3-phases/11-alt/11-01-SUMMARY.md
- .planning/milestones/v1.3-phases/11-alt/11-02-PLAN.md
- .planning/milestones/v1.3-phases/11-alt/11-02-SUMMARY.md
- .planning/milestones/v1.3-phases/11-alt/11-03-PLAN.md
- .planning/milestones/v1.3-phases/11-alt/11-03-SUMMARY.md
- .planning/milestones/v1.3-phases/11-alt/11-04-PLAN.md
- .planning/milestones/v1.3-phases/11-alt/11-04-SUMMARY.md
- .planning/milestones/v1.3-phases/11-alt/11-05-PLAN.md
- .planning/milestones/v1.3-phases/11-alt/11-05-SUMMARY.md
- .planning/milestones/v1.3-phases/11-alt/11-CONTEXT.md
- .planning/milestones/v1.3-phases/11-alt/11-D189-UAT.md
- .planning/milestones/v1.3-phases/11-alt/11-DISCUSSION-LOG.md
- .planning/milestones/v1.3-phases/11-alt/11-PATTERNS.md
- .planning/milestones/v1.3-phases/11-alt/11-RESEARCH.md
- .planning/milestones/v1.3-phases/11-alt/11-REVIEW.md
- .planning/milestones/v1.3-phases/11-alt/11-SECURITY.md
- .planning/milestones/v1.3-phases/11-alt/11-VALIDATION.md
- .planning/milestones/v1.3-phases/11-alt/11-VERIFICATION.md
- .planning/milestones/v1.4-MILESTONE-AUDIT.md
- .planning/milestones/v1.4-REQUIREMENTS.md
- .planning/milestones/v1.4-ROADMAP.md
- .planning/milestones/v1.4-phases/12-mru/12-01-PLAN.md
- .planning/milestones/v1.4-phases/12-mru/12-01-SUMMARY.md
- .planning/milestones/v1.4-phases/12-mru/12-02-PLAN.md
- .planning/milestones/v1.4-phases/12-mru/12-02-SUMMARY.md
- .planning/milestones/v1.4-phases/12-mru/12-03-PLAN.md
- .planning/milestones/v1.4-phases/12-mru/12-03-SUMMARY.md
- .planning/milestones/v1.4-phases/12-mru/12-04-PLAN.md
- .planning/milestones/v1.4-phases/12-mru/12-04-SUMMARY.md
- .planning/milestones/v1.4-phases/12-mru/12-05-PLAN.md
- .planning/milestones/v1.4-phases/12-mru/12-05-SUMMARY.md
- .planning/milestones/v1.4-phases/12-mru/12-06-PLAN.md
- .planning/milestones/v1.4-phases/12-mru/12-06-SUMMARY.md
- .planning/milestones/v1.4-phases/12-mru/12-CONTEXT.md
- .planning/milestones/v1.4-phases/12-mru/12-DISCUSSION-LOG.md
- .planning/milestones/v1.4-phases/12-mru/12-PATTERNS.md
- .planning/milestones/v1.4-phases/12-mru/12-RESEARCH.md
- .planning/milestones/v1.4-phases/12-mru/12-REVIEW-FIX.md
- .planning/milestones/v1.4-phases/12-mru/12-REVIEW.md
- .planning/milestones/v1.4-phases/12-mru/12-SECURITY.md
- .planning/milestones/v1.4-phases/12-mru/12-UAT.md
- .planning/milestones/v1.4-phases/12-mru/12-VALIDATION.md
- .planning/milestones/v1.4-phases/12-mru/12-VERIFICATION.md
- .planning/milestones/v1.4-phases/13-romaji/13-01-PLAN.md
- .planning/milestones/v1.4-phases/13-romaji/13-01-SUMMARY.md
- .planning/milestones/v1.4-phases/13-romaji/13-02-PLAN.md
- .planning/milestones/v1.4-phases/13-romaji/13-02-SUMMARY.md
- .planning/milestones/v1.4-phases/13-romaji/13-CONTEXT.md
- .planning/milestones/v1.4-phases/13-romaji/13-DISCUSSION-LOG.md
- .planning/milestones/v1.4-phases/13-romaji/13-PATTERNS.md
- .planning/milestones/v1.4-phases/13-romaji/13-RESEARCH.md
- .planning/milestones/v1.4-phases/13-romaji/13-REVIEW-FIX.md
- .planning/milestones/v1.4-phases/13-romaji/13-REVIEW.md
- .planning/milestones/v1.4-phases/13-romaji/13-SECURITY.md
- .planning/milestones/v1.4-phases/13-romaji/13-VALIDATION.md
- .planning/milestones/v1.4-phases/13-romaji/13-VERIFICATION.md
- .planning/milestones/v1.5-MILESTONE-AUDIT.md
- .planning/milestones/v1.5-REQUIREMENTS.md
- .planning/milestones/v1.5-ROADMAP.md
- .planning/milestones/v1.5-phases/14-romaji-debt/14-01-PLAN.md
- .planning/milestones/v1.5-phases/14-romaji-debt/14-01-SUMMARY.md
- .planning/milestones/v1.5-phases/14-romaji-debt/14-CONTEXT.md
- .planning/milestones/v1.5-phases/14-romaji-debt/14-DISCUSSION-LOG.md
- .planning/milestones/v1.5-phases/14-romaji-debt/14-PATTERNS.md
- .planning/milestones/v1.5-phases/14-romaji-debt/14-RESEARCH.md
- .planning/milestones/v1.5-phases/14-romaji-debt/14-REVIEW.md
- .planning/milestones/v1.5-phases/14-romaji-debt/14-SECURITY.md
- .planning/milestones/v1.5-phases/14-romaji-debt/14-VALIDATION.md
- .planning/milestones/v1.5-phases/14-romaji-debt/14-VERIFICATION.md
- .planning/milestones/v1.5-phases/15-slash-separator/15-01-PLAN.md
- .planning/milestones/v1.5-phases/15-slash-separator/15-01-SUMMARY.md
- .planning/milestones/v1.5-phases/15-slash-separator/15-02-PLAN.md
- .planning/milestones/v1.5-phases/15-slash-separator/15-02-SUMMARY.md
- .planning/milestones/v1.5-phases/15-slash-separator/15-CONTEXT.md
- .planning/milestones/v1.5-phases/15-slash-separator/15-DISCUSSION-LOG.md
- .planning/milestones/v1.5-phases/15-slash-separator/15-PATTERNS.md
- .planning/milestones/v1.5-phases/15-slash-separator/15-RESEARCH.md
- .planning/milestones/v1.5-phases/15-slash-separator/15-REVIEW-FIX.md
- .planning/milestones/v1.5-phases/15-slash-separator/15-REVIEW.md
- .planning/milestones/v1.5-phases/15-slash-separator/15-SECURITY.md
- .planning/milestones/v1.5-phases/15-slash-separator/15-VALIDATION.md
- .planning/milestones/v1.5-phases/15-slash-separator/15-VERIFICATION.md
- .planning/milestones/v1.5-phases/16-realtime-guide/16-01-PLAN.md
- .planning/milestones/v1.5-phases/16-realtime-guide/16-01-SUMMARY.md
- .planning/milestones/v1.5-phases/16-realtime-guide/16-02-PLAN.md
- .planning/milestones/v1.5-phases/16-realtime-guide/16-02-SUMMARY.md
- .planning/milestones/v1.5-phases/16-realtime-guide/16-03-PLAN.md
- .planning/milestones/v1.5-phases/16-realtime-guide/16-03-SUMMARY.md
- .planning/milestones/v1.5-phases/16-realtime-guide/16-04-PLAN.md
- .planning/milestones/v1.5-phases/16-realtime-guide/16-04-SUMMARY.md
- .planning/milestones/v1.5-phases/16-realtime-guide/16-CONTEXT.md
- .planning/milestones/v1.5-phases/16-realtime-guide/16-DISCUSSION-LOG.md
- .planning/milestones/v1.5-phases/16-realtime-guide/16-PATTERNS.md
- .planning/milestones/v1.5-phases/16-realtime-guide/16-RESEARCH.md
- .planning/milestones/v1.5-phases/16-realtime-guide/16-REVIEW-FIX.md
- .planning/milestones/v1.5-phases/16-realtime-guide/16-REVIEW.md
- .planning/milestones/v1.5-phases/16-realtime-guide/16-SECURITY.md
- .planning/milestones/v1.5-phases/16-realtime-guide/16-UAT.md
- .planning/milestones/v1.5-phases/16-realtime-guide/16-VALIDATION.md
- .planning/milestones/v1.5-phases/16-realtime-guide/16-VERIFICATION.md
- .planning/research/ARCHITECTURE.md
- .planning/research/FEATURES.md
- .planning/research/PITFALLS.md
- .planning/research/STACK.md
- .planning/research/SUMMARY.md
- .planning/todos/completed/2026-09-27-add-user-word-registration.md
- .planning/todos/completed/2026-09-27-pass-through-alt-modified-keys-as-plain-keys-for-vim.md
- .planning/todos/completed/2026-09-28-switch-learning-to-mru.md
- .planning/todos/completed/2026-09-29-add-missing-ye-romaji-rules-such-as-tye-to-che.md
- .planning/todos/completed/get-candidates-count-mismatch.md
- .planning/todos/completed/merge-candidate-learn-pair-asymmetry.md
- .planning/todos/completed/record-selection-lost-update.md
- .planning/todos/completed/rss-20mb-constraint-interpretation-for-full-dictionary.md
- .planning/todos/done/2026-09-27-backspace-during-candidate-window-discards-preedit-and-leaks.md
- .planning/todos/done/2026-09-27-check-fuzzy-learned-candidate-outranking-exact-reading.md
- .planning/todos/done/e2e-fcitx5-launch-logic-duplicated.md
- .planning/todos/done/punctuation-kutouten-conversion.md
- .planning/todos/done/reload-dictionaries-drops-pending.md
- .planning/todos/done/select-candidate-unbounded-loop.md
- .planning/todos/done/symspell-second-layer-for-kunreisiki-fuzzy-match.md
- .planning/todos/pending/2026-09-27-claude-code-chat-loses-commit-before-forwarded-key.md
- .planning/todos/pending/2026-09-27-decide-learning-unit-for-retyped-misspelling.md
- .specify/templates/agent-file-template.md
- .specify/templates/checklist-template.md
- .specify/templates/constitution-template.md
- .specify/templates/plan-template.md
- .specify/templates/spec-template.md
- .specify/templates/tasks-template.md
- AGENTS.md
- WORKFLOW.md
- specs/001-fcitx5-sekka-impl/checklists/requirements.md
- specs/001-fcitx5-sekka-impl/research.md
- specs/001-fcitx5-sekka-impl/spec.md

## Alignment (alignment mode only)

- **INTENT success criteria**: n/a (alignment mode no)
- **Done tasks**: n/a
- **SYNTHESIS decisions**: n/a
- **STATE vs frontmatter**: n/a

## User rulings

| Queue # | Ruling | User's words | Planned |
|---------|--------|--------------|---------|
| 1 | fix-doc | 「P1-P2, E1-E8, N1-N4: 全部 recommended」（2026-11-25） — P2(a): ビルド手順の cwd を一貫させる | T002 |
| 2 | fix-doc | 「P1-P2, E1-E8, N1-N4: 全部 recommended」（2026-11-25） — P2(a): 同上（英語版） | T002 |
| 7 | accept-drift | 「P1-P2, E1-E8, N1-N4: 全部 recommended」（2026-11-25） — P1(a): `.planning/` は凍結した履歴 | n/a (accept-drift) |
| 8 | accept-drift | 「P1-P2, E1-E8, N1-N4: 全部 recommended」（2026-11-25） — P1(a): `.planning/` は凍結。E2E の件数は ship の実行記録に残す | n/a (accept-drift) |
| 3 | fix-doc | 「R1-R7: 全部 recommended」（2026-11-24） — R2(a): build 時に辞書を再生成して実測し数値を更新 | T002 |
| 4 | fix-doc | 「R1-R7: 全部 recommended」（2026-11-24） — R2(a): 同上（英語版） | T002 |
| 5 | fix-doc | 「R1-R7: 全部 recommended」（2026-11-24） — R3(a): 理由を `.project/` に書き換え、`.project/` はミラーに出ないことを明記 | T003 |
| 6 | fix-doc | 「R1-R7: 全部 recommended」（2026-11-24） — R1(a): ルート CLAUDE.md を実構成・コマンド・憲章の @import に書き換え | T003 |
| 9 | accept-drift | 「R1-R7: 全部 recommended」（2026-11-24） — R1(a): `.planning/` は凍結した履歴 | n/a (accept-drift) |
| 10 | accept-drift | 「R1-R7: 全部 recommended」（2026-11-24） — R1(a): `.planning/` は凍結した履歴 | n/a (accept-drift) |
| 11 | fix-doc | 「R1-R7: 全部 recommended」（2026-11-24） — R1(a): `.planning/codebase/` を削除 | T003 |
| 12 | fix-doc | 「R1-R7: 全部 recommended」（2026-11-24） — R1(a): `.planning/codebase/` を削除 | T003 |
| 13 | fix-doc | 「R1-R7: 全部 recommended」（2026-11-24） — R1(a): `.planning/codebase/` を削除 | T003 |
| 14 | fix-doc | 「R1-R7: 全部 recommended」（2026-11-24） — R1(a): `.planning/codebase/` を削除 | T003 |
| 15 | fix-doc | 「R1-R7: 全部 recommended」（2026-11-24） — R1(a): `.planning/codebase/` を削除 | T003 |
| 16 | fix-doc | 「R1-R7: 全部 recommended」（2026-11-24） — R1(a): `.planning/codebase/` を削除 | T003 |
| 17 | fix-doc | 「R1-R7: 全部 recommended」（2026-11-24） — R1(a): todo を閉じる | T003 |
| 18 | accept-drift | 「R1-R7: 全部 recommended」（2026-11-24） — R1(a): `specs/` は凍結した履歴 | n/a (accept-drift) |
| 19 | accept-drift | 「R1-R7: 全部 recommended」（2026-11-24） — R1(a): `specs/` は凍結した履歴 | n/a (accept-drift) |
| 20 | accept-drift | 「R1-R7: 全部 recommended」（2026-11-24） — R1(a): `specs/` は凍結した履歴 | n/a (accept-drift) |
| 21 | fix-doc | 「R1-R7: 全部 recommended」（2026-11-24） — R4(a): mmap の unsafe（immutable_dict.rs）を例外として憲章に記し、`// SAFETY:` を条件にする | T005 |
| 22 | fix-doc | 「R1-R7: 全部 recommended」（2026-11-24） — R4(a): E2E 時に隔離 fcitx5 で RSS を実測し、超過なら上限を実測に合わせて書き直す | T005 |
| — (evidence-codebase: コメント言語) | fix-doc | 「憲章を公開サブツリーは英語に直す（fix-doc）」（2026-11-24） | T005 |

## Remediation queue

| # | Doc | Claim | Verdict | Class | Suggested action |
|---|-----|-------|---------|-------|------------------|
| 1 | fcitx5-sekka/README.md | "cd build && ctest then sudo cmake --install build" | stale | fix-doc | Make the build snippet cwd-consistent (subshell or `cd ..`, and state the starting directory) |
| 2 | fcitx5-sekka/README.en.md | "cd build && ctest then sudo cmake --install build" | stale | fix-doc | Make the build snippet cwd-consistent (subshell or `cd ..`, and state the starting directory) |
| 3 | libsekka/README.md | "SKK-JISYO.L whole: 175,789 keys / about 21.7 MB" | unverifiable | NEEDS-USER | Confirm by building the dictionary with -DSEKKA_BUILD_DICT=ON, or accept as historical measurement |
| 4 | libsekka/README.en.md | "SKK-JISYO.L whole: 175,789 keys / about 21.7 MB" | unverifiable | NEEDS-USER | Confirm by building the dictionary with -DSEKKA_BUILD_DICT=ON, or accept as historical measurement |
| 5 | PUBLISHING.md | "GSD はコードと `.planning/` を1コミットで進める前提" | stale | NEEDS-USER | Decide whether the rationale should name .project/ (GSD Path) and whether .project/ is also excluded from mirrors |
| 6 | CLAUDE.md | "Project Structure: src/ tests/" | stale | fix-doc | Regenerate or replace the spec-kit placeholder with the real layout |
| 7 | .planning/PROJECT.md | "libsekka Rust src/ 19,548行" | stale | fix-doc | Update the line count or mark it as the v1.5-close figure |
| 8 | .planning/PROJECT.md | "pytest 230 passed + 1 xfailed" | unverifiable | NEEDS-USER | Run the e2e/ suite in the isolated harness to confirm |
| 9 | .planning/STATE.md | "次 milestone の計画待ち（/gsd-new-milestone）" | stale | NEEDS-USER | Decide whether .planning/STATE.md is frozen migration history or should point to .project/STATE.md |
| 10 | .planning/WINDOWS.md | "window 2 (e2e/test_fuzzy_search.py Konnitiha xfail) status open" | stale | fix-doc | Mark window 2 fixed (or retire the ledger with .planning) |
| 11 | .planning/codebase/ARCHITECTURE.md | "FileDict read-only master dictionary backed by sled in file_dict.rs" | stale | fix-doc | Regenerate or retire the GSD Core codebase map (superseded by .project inspect evidence) |
| 12 | .planning/codebase/STRUCTURE.md | "dictionary/file_dict.rs read-only file-based dictionary (sled backend)" | stale | fix-doc | Regenerate or retire the GSD Core codebase map (superseded by .project inspect evidence) |
| 13 | .planning/codebase/CONVENTIONS.md | "example code from libsekka/src/dictionary/file_dict.rs; pub mod file_dict" | stale | fix-doc | Regenerate or retire the GSD Core codebase map (superseded by .project inspect evidence) |
| 14 | .planning/codebase/TESTING.md | "file_dict.rs contains #[cfg(test)] tests" | stale | fix-doc | Regenerate or retire the GSD Core codebase map (superseded by .project inspect evidence) |
| 15 | .planning/codebase/CONCERNS.md | "concerns located in libsekka/src/dictionary/file_dict.rs" | stale | fix-doc | Regenerate or retire the GSD Core codebase map (superseded by .project inspect evidence) |
| 16 | .planning/codebase/INTEGRATIONS.md | "fcitx5-sekka/data/dictionary_list.in dictionary list manifest" | stale | fix-doc | Remove the dictionary_list reference or retire the map |
| 17 | .planning/todos/pending/2026-09-27-restore-worktree-isolation-despite-missing-origin-remote.md | "worktree isolation blocked by missing origin remote; files under .claude/gsd-core/" | stale | NEEDS-USER | Close or re-scope the todo now that origin exists and GSD Core is removed |
| 18 | specs/001-fcitx5-sekka-impl/plan.md | "libsekka/src/dictionary/file_dict.rs and fcitx5-sekka/data/dictionary_list.in in layout; sled storage" | stale | NEEDS-USER | Decide whether the spec-kit plan is frozen history or should be updated |
| 19 | specs/001-fcitx5-sekka-impl/tasks.md | "[x] T042 C ABI sekka_context_set_trigger_key, sekka_context_set_fuzzy_threshold" | stale | NEEDS-USER | Annotate superseded tasks or accept as historical record |
| 20 | specs/001-fcitx5-sekka-impl/quickstart.md | "fcitx5 -r then fcitx5-configtool to enable Sekka" | unverifiable | NEEDS-USER | Verify manually or in the isolated harness |
| 21 | .specify/memory/constitution.md | "unsafe blocks limited to capi.rs" | stale | NEEDS-USER | Decide whether the mmap unsafe is an accepted exception and record it |
| 22 | .specify/memory/constitution.md | "RSS of libsekka + fcitx5-sekka at most 20MB" | unverifiable | NEEDS-USER | Measure in the isolated harness or restate the constraint |
