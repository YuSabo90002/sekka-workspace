# Docs Audit

Repo root: /home/yuta/Documents/sekka-fcitx5
Audited: 2026-12-20
Audited HEAD: ed0b3afb12b25ebfccf20524ea0cbdee026aba71
Alignment mode: no

## Summary

| Verdict | Count |
|---------|-------|
| verified | 145 |
| stale | 13 |
| aspirational | 0 |
| unverifiable | 3 |
| descriptive docs (no testable claims) | 447 |

Worst drift: ibus-sekka/docs/manual-check.md still shows SC4-2 as 否 with blank post-patch, pre-install and removal records and says no PR exists, although the 2026-12-20 re-run (SC4-2 OK with underline, US / ibus-daemon only, removal done) is recorded in .project/STATE.md:521 and PR #62.

## Doc: .specify/memory/constitution.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| Project structure: libsekka/src/lib.rs, capi.rs; fcitx5-sekka/src/sekka.h, sekka.cpp, test/, CMakeLists.txt | structure | verified | ls libsekka/src fcitx5-sekka/src fcitx5-sekka/test at HEAD |
| "unsafe ブロックは capi.rs に限定 ... 唯一の例外は immutable_dict.rs の Mmap::map" with SAFETY comment | structure | verified | grep -rln unsafe libsekka/src -> capi.rs, immutable_dict.rs:72 (SAFETY comment above), dict_format.rs only in doc comments :51,:507 |
| libsekka #[cfg(windows)] code uses safe std APIs only | structure | verified | grep cfg(windows): user_dict.rs:236,1858, immutable_dict.rs:88,95,390; no unsafe outside capi.rs/immutable_dict.rs:72 |
| ibus-sekka unsafe limited to sekka_* calls and unsafe impl Send, each with SAFETY | structure | verified | grep unsafe ibus-sekka/src -> only sekka_ffi.rs (:37-283, unsafe impl Send :84,:209); sekka_ffi.rs:7 states it is the only unsafe module |
| ibus-sekka DBus methods catch panics; ProcessKeyEvent answers FALSE on panic | feature | verified | ibus-sekka/src/engine.rs:188-195 with_ctx catch_unwind returns None; factory.rs:58 catch_unwind |
| ibus-sekka logs never contain keystrokes/preedit/commit text | feature | verified | grep eprintln ibus-sekka/src: engine.rs:153,166,193,348,351 and main.rs:47-84 print only fixed messages and dictionary paths |
| fcitx5-sekka -Wall -Wextra -Werror and Fcitx5CompilerSettings.cmake | config | verified | fcitx5-sekka/CMakeLists.txt:31,33 |
| cbindgen + cargo-c, pkg_check_modules for libsekka | config | verified | libsekka/cbindgen.toml exists; libsekka/Cargo.toml:39-46 capi metadata; fcitx5-sekka/CMakeLists.txt:29 pkg_check_modules(SEKKA ... sekka>=0.19.0) |
| Quality gate table (fmt, clippy, build, test, e2e, e2e-ibus, windows-latest, commitlint) enforced in CI | integration | verified | .github/workflows/ci.yml jobs libsekka:10, fcitx5-sekka:31, commitlint:72, e2e:103, libsekka-windows:186, windows-sekka:209, windows-sekka-tsf:413, ibus-sekka:470, e2e-ibus:503 |
| e2e/test_rss_budget.py prints [RSS] lines with baseline enable_addons keyboard, dbus, dbusfrontend | integration | verified | e2e/test_rss_budget.py:4-16,56 |
| Windows perf limits 45MB / 200ms / 100ms measured by tsf-testhost --perf, gated | integration | verified | windows-sekka/tsf-testhost/src/perf.rs:17-24; ci.yml windows-sekka-tsf job runs --perf with no continue-on-error (ci.yml:413-470) |
| Windows TIP candidate window implements ITfCandidateListUIElement | feature | verified | windows-sekka/tip/src/tsf/candidate_ui.rs:14,37 |
| e2e-ibus uses pytest-xdist in parallel | integration | verified | .github/ci/e2e-ibus.sh:12,29,49 |

## Doc: CLAUDE.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "構成" table: libsekka/ fcitx5-sekka/ windows-sekka/ ibus-sekka/ e2e/ e2e-ibus/ tools/ .project/ .planning/ specs/ | structure | verified | ls at HEAD: all ten paths exist; tools/ holds mirror.sh, bump_version.py, commitlint.py |
| "ibus-sekka/ ... 公開ミラーは M032" | status | verified | .project/ROADMAP.md:430-435 M032 ibus-packaging-and-publish Status: pending; git remote has no ibus-sekka-public |
| "SEKKA_PREFIX ... と PKG_CONFIG_PATH はその shellHook が設定する" | config | verified | flake.nix:81-82 exports SEKKA_PREFIX=<toplevel>/.sekka-prefix and PKG_CONFIG_PATH |
| libsekka/fcitx5-sekka/ibus-sekka/windows-sekka build, test, clippy, fmt command list | command | verified | .github/workflows/ci.yml:23-29 (libsekka), 40-70 (fcitx5 cinstall+cmake+ctest), 485-501 (ibus-sekka --locked), 246-341 (windows); sidecar: nix develop --command cargo build --release --bin sekka-dict-tool -> Finished |
| "(cd e2e-ibus && pytest -n auto)" | command | verified | .github/ci/e2e-ibus.sh:49 runs python3 -m pytest -rA -n auto; e2e-ibus/conftest.py:39-46 harness paths |
| "IBus の E2E のハーネスは ibus-engine-sekka と sekka-dict-tool を使い、無ければ skip でなく失敗にする" | integration | verified | e2e-ibus/conftest.py:39-40 ENGINE_EXEC/DICT_TOOL, :267 pytest.fail when missing |
| bump_version.py libsekka/fcitx5-sekka [--libsekka] [--date]/windows-sekka [--libsekka] usage | command | verified | tools/bump_version.py:340-347 subparsers and options match |
| "E2E の安全" rules: own dbus-daemon, no servicedir, DISPLAY/WAYLAND_DISPLAY unset, no --replace | integration | verified | e2e/conftest.py:81,101,139; e2e-ibus/conftest.py:9-13,64,73,95 |
| "判定は tools/commitlint.py の1か所にあり、ルート CI の commitlint ジョブが呼ぶ" (T###, plan, ship, integrate, roadmap, attest) | integration | verified | tools/commitlint.py:36 PIPELINE_TYPES; .github/workflows/ci.yml:72-83 |
| "公開サブツリー（libsekka/・fcitx5-sekka/・windows-sekka/）内のコードコメントは英語" | config | stale | CLAUDE.md:90 lists three subtrees; .specify/memory/constitution.md 基本方針 lists four public subtrees incl. ibus-sekka/ (6.5.0, 2026-12-19); ibus-sekka/src/*.rs comments are English |
| "計画の無い期間 ... 直近に出荷した milestone の .project/archive/<NNN>-<slug>/plan/PLAN.md の Project verify を参照" | structure | verified | .project/archive/029-ibus-walking-skeleton/plan/PLAN.md exists; no active .project/plan/ at HEAD |

## Doc: PUBLISHING.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| Public mirrors libsekka, fcitx5-sekka, windows-sekka with remotes *-public | structure | verified | git remote -> fcitx5-sekka-public, libsekka-public, windows-sekka-public, origin; tools/mirror.sh:53-56 |
| Local branches pub/<name> and tags mirror/<name> record publication | structure | verified | git branch --list pub/* -> 3 branches; git tag -l mirror/* -> 3 tags |
| windows-sekka public root commit cb94d8e | status | verified | git rev-list --max-parents=0 pub/windows-sekka -> cb94d8e |
| "tools/mirror.sh <name> [--messages <dir>] [--push]" replays commits per subtree | command | verified | tools/mirror.sh:36-56 argument parsing and name->remote case; tools/tests run in ci.yml:85-101 |
| fcitx5-sekka depends on libsekka via GITHUB_ACTION_BUILD_SEKKA_VERSION, pkg_check_modules floor, flake input tag | config | verified | fcitx5-sekka/CMakeLists.txt:28-29 (0.19.0); fcitx5-sekka/flake.nix:7 github:YuSabo90002/libsekka/v0.19.0 |
| .deb/.rpm upper bound computed by build-packages.sh via bin/sekka_version.sh --upper-bound | config | verified | fcitx5-sekka/bin/sekka_version.sh:5,15; fcitx5-sekka/packaging/build-packages.sh:30; nfpm.yaml:38-40 |
| windows-sekka depends on libsekka by tag in 4 Cargo.toml (config, server, settings, tip); root .cargo/config.toml [patch] swaps to local | config | verified | windows-sekka/{server:18,config:14,tip:39,settings:20}/Cargo.toml tag v0.19.0; .cargo/config.toml [patch] |
| bin/check_libsekka_tag.sh compares flake tag and flake.lock | command | verified | fcitx5-sekka/bin/check_libsekka_tag.sh exists; fcitx5-sekka/flake.lock exists |
| release.yml builds in Ubuntu 26.04, Fedora 44, Fedora 45 and uses .github/release-notes.md | integration | verified | fcitx5-sekka/.github/workflows/release.yml:41,95; libsekka/.github/workflows/release.yml:39,82 |
| nix.yml pushes to Cachix sekka with CACHIX_AUTH_TOKEN | integration | verified | libsekka/.github/workflows/nix.yml:4,28-31 |
| windows-sekka public workflows ci.yml (CI) and release.yml (Release) with cargo update --workspace then --locked, setup.exe + SHA256SUMS | integration | verified | windows-sekka/.github/workflows/release.yml:1,3,95; ls windows-sekka/.github/workflows -> ci.yml, release.yml |

## Doc: fcitx5-sekka/.github/release-notes.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| Packages for Ubuntu 26.04, Fedora 44, Fedora 45, fcitx5 5.1.13+ | integration | verified | fcitx5-sekka/.github/workflows/release.yml:41; CMakeLists.txt:17 |
| deb depends libsekka >= X and << next minor | config | verified | fcitx5-sekka/packaging/nfpm.yaml:38-40 |
| master dictionary at /usr/share/fcitx5/sekka/master-dict.db and LICENSE.dictionary | structure | verified | fcitx5-sekka/packaging/nfpm.yaml:30,49-50 |
| "build from source as described in the README ... use the flake in this repository (see the README)" | structure | stale | fcitx5-sekka/.github/release-notes.md:44; README.md:22-28 now only links docs/build.md and docs/install.md, which hold the build and Nix instructions |

## Doc: fcitx5-sekka/README.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| English version keeps the same content as README.md | structure | verified | heading count 4/4, table rows 5/5 (grep -c on both files) |
| Kanji/kanJi/kanji + Ctrl-J examples | feature | verified | e2e/test_key_operations.py, e2e/test_uppercase_patterns.py; libsekka/src/conversion.rs |
| Docs list (usage, install, build, dictionary, settings) and data/icons/fcitx-sekka.svg | structure | verified | ls fcitx5-sekka/docs fcitx5-sekka/data/icons |
| SKK-JISYO.L commit pinned in cmake/FetchSkkJisyo.cmake; DICTIONARY in Nix, LICENSE.dictionary in deb/rpm | config | verified | fcitx5-sekka/cmake/FetchSkkJisyo.cmake:32; flake.nix:39,85; packaging/nfpm.yaml:30 |

## Doc: fcitx5-sekka/README.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| Kanji/kanJi/kanji + Ctrl-J examples | feature | verified | e2e/test_key_operations.py, e2e/test_uppercase_patterns.py; libsekka/src/conversion.rs |
| Docs list (usage, install, build, dictionary, settings) and data/icons/fcitx-sekka.svg | structure | verified | ls fcitx5-sekka/docs fcitx5-sekka/data/icons |
| SKK-JISYO.L commit pinned in cmake/FetchSkkJisyo.cmake; DICTIONARY in Nix, LICENSE.dictionary in deb/rpm | config | verified | fcitx5-sekka/cmake/FetchSkkJisyo.cmake:32; flake.nix:39,85; packaging/nfpm.yaml:30 |

## Doc: fcitx5-sekka/docs/build.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| English version keeps the same content as build.md | structure | verified | heading 3/3, code fences 4/4 |
| "fcitx5 5.1.13 以降", CMake 3.13, C++20, gettext, GoogleTest | config | verified | fcitx5-sekka/CMakeLists.txt:1,4,17,24,41 |
| cinstall then cmake -DENABLE_TEST=ON, build, ctest, install | command | verified | .github/workflows/ci.yml:46-70 runs the same sequence |

## Doc: fcitx5-sekka/docs/build.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "fcitx5 5.1.13 以降", CMake 3.13, C++20, gettext, GoogleTest | config | verified | fcitx5-sekka/CMakeLists.txt:1,4,17,24,41 |
| cinstall then cmake -DENABLE_TEST=ON, build, ctest, install | command | verified | .github/workflows/ci.yml:46-70 runs the same sequence |

## Doc: fcitx5-sekka/docs/dictionary.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| English version keeps the same content as dictionary.md | structure | verified | heading 3/3, code fences 2/2 |
| -DSEKKA_BUILD_DICT (off by default), -DSEKKA_DICT_TOOL, -DSEKKA_SKKJISYO_SOURCE | config | verified | fcitx5-sekka/CMakeLists.txt:57,68-85; cmake/FetchSkkJisyo.cmake |
| Search order XDG_DATA_HOME, XDG_DATA_DIRS, fcitx5 data dir; legacy 0.1.0 default treated as empty | feature | verified | fcitx5-sekka/src/sekkaconfig.h:45-47,104; src/sekkadictpath.cpp; e2e/test_config_dictionary_path.py |

## Doc: fcitx5-sekka/docs/dictionary.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| -DSEKKA_BUILD_DICT (off by default), -DSEKKA_DICT_TOOL, -DSEKKA_SKKJISYO_SOURCE | config | verified | fcitx5-sekka/CMakeLists.txt:57,68-85; cmake/FetchSkkJisyo.cmake |
| Search order XDG_DATA_HOME, XDG_DATA_DIRS, fcitx5 data dir; legacy 0.1.0 default treated as empty | feature | verified | fcitx5-sekka/src/sekkaconfig.h:45-47,104; src/sekkadictpath.cpp; e2e/test_config_dictionary_path.py |

## Doc: fcitx5-sekka/docs/install.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| English version keeps the same content as install.md | structure | verified | heading 6/6, table rows 5/5, code fences 18/18 |
| flake outputs packages.x86_64-linux.default and fcitx5-with-sekka, x86_64-linux only, no nixConfig | config | verified | fcitx5-sekka/flake.nix:15,110,113; no nixConfig in flake.nix |
| Packages for Ubuntu 26.04/Fedora 44/45 with SHA256SUMS; not for Debian 12/13, Ubuntu 22.04/24.04, RHEL | integration | verified | fcitx5-sekka/.github/workflows/release.yml:41 |

## Doc: fcitx5-sekka/docs/install.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| flake outputs packages.x86_64-linux.default and fcitx5-with-sekka, x86_64-linux only, no nixConfig | config | verified | fcitx5-sekka/flake.nix:15,110,113; no nixConfig in flake.nix |
| Packages for Ubuntu 26.04/Fedora 44/45 with SHA256SUMS; not for Debian 12/13, Ubuntu 22.04/24.04, RHEL | integration | verified | fcitx5-sekka/.github/workflows/release.yml:41 |

## Doc: fcitx5-sekka/docs/settings.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| English version keeps the same content as settings.md | structure | verified | heading 2/2, table rows 10/10 |
| Defaults: dictionary paths empty, Control+j, SandS off, StickyShiftKey empty, HintKey semicolon, SelectionKeys asdfjkl, Vertical | config | verified | fcitx5-sekka/src/sekkaconfig.h:25,42-96 |

## Doc: fcitx5-sekka/docs/settings.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| Defaults: dictionary paths empty, Control+j, SandS off, StickyShiftKey empty, HintKey semicolon, SelectionKeys asdfjkl, Vertical | config | verified | fcitx5-sekka/src/sekkaconfig.h:25,42-96 |

## Doc: fcitx5-sekka/docs/usage.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| English version keeps the same content as usage.md | structure | verified | heading 6/6, table rows 55/55 |
| KAnji rescue, okurigana, OkonaU | feature | verified | e2e/test_uppercase_rescue.py; libsekka/src/conversion.rs |
| Candidate window keys, paging, labels asdfjkl, symbol selection keys | feature | verified | e2e/test_candidate_paging.py, e2e/test_selection_keys_symbols.py, e2e/test_candidate_ui.py |
| z-symbol and c-digit rule table and [ ] brackets | feature | verified | libsekka/src/romaji.rs:634-663 matches every table row; e2e/test_symbol_rules.py |
| slash separator, > affix, real-time guide, Alt passthrough, wi/we change | feature | verified | e2e/test_slash_separator.py, test_affix_input.py, test_realtime_guide.py, test_alt_passthrough.py; libsekka/src/romaji.rs:406-409,552 |
| Word registration incl. okurigana and cursor keys | feature | verified | e2e/test_word_registration.py, e2e/test_registration_cursor.py |
| Ctrl-X purge prompts and not-a-dictionary-word message | feature | verified | libsekka/src/context.rs:1964-1968,2036; e2e/test_purge_candidate.py |
| "For a word with okurigana, the reading shows the stem with * (感（かん*）)" | feature | stale | fcitx5-sekka/docs/usage.en.md:186; libsekka/src/context.rs:9064-9071 test purging_an_okuri_ari_candidate expects prompt 削除 感じ（かん*）を辞書から消す？ (word shown with okurigana) |
| SandS and sticky shift | feature | verified | e2e/test_sands_sticky.py |
| Hint narrowing and hint after conversion | feature | verified | e2e/test_hint_narrowing.py, e2e/test_hint_after_conversion.py (間道) |

## Doc: fcitx5-sekka/docs/usage.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| KAnji rescue, okurigana, OkonaU | feature | verified | e2e/test_uppercase_rescue.py; libsekka/src/conversion.rs |
| Candidate window keys, paging, labels asdfjkl, symbol selection keys | feature | verified | e2e/test_candidate_paging.py, e2e/test_selection_keys_symbols.py, e2e/test_candidate_ui.py |
| z-symbol and c-digit rule table and [ ] brackets | feature | verified | libsekka/src/romaji.rs:634-663 matches every table row; e2e/test_symbol_rules.py |
| slash separator, > affix, real-time guide, Alt passthrough, wi/we change | feature | verified | e2e/test_slash_separator.py, test_affix_input.py, test_realtime_guide.py, test_alt_passthrough.py; libsekka/src/romaji.rs:406-409,552 |
| Word registration incl. okurigana and cursor keys | feature | verified | e2e/test_word_registration.py, e2e/test_registration_cursor.py |
| Ctrl-X purge prompts and not-a-dictionary-word message | feature | verified | libsekka/src/context.rs:1964-1968,2036; e2e/test_purge_candidate.py |
| "送り仮名付きの語は、読みを語幹と * で出す（感（かん*））" | feature | stale | fcitx5-sekka/docs/usage.md:153; libsekka/src/context.rs:9064-9071 test purging_an_okuri_ari_candidate expects prompt 削除 感じ（かん*）を辞書から消す？ (word shown with okurigana) |
| SandS and sticky shift | feature | verified | e2e/test_sands_sticky.py |
| Hint narrowing and hint after conversion | feature | verified | e2e/test_hint_narrowing.py, e2e/test_hint_after_conversion.py (間道) |

## Doc: ibus-sekka/docs/manual-check.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| nix build .#nixosConfigurations.ibus-sekka-manual-check.config.system.build.vm; GNOME, GDM, IBus engine ibus-sekka-dev, hostname sekka-ibus, 4096 MB, user sekka/sekka | command | verified | flake.nix:29-42; nix/ibus-sekka-manual-check-vm.nix:4-5,11,14-15,20,27,30,35 |
| ibus-sekka-dev package holds libexec/ibus-engine-sekka, share/ibus/component/sekka.xml, share/ibus-sekka/master-dict.db; version 0.1.0 | structure | verified | nix/ibus-sekka-dev.nix:9-12,104-122; ibus-sekka/Cargo.toml:3 version 0.1.0 |
| Master dictionary searched via XDG_DATA_HOME, XDG_DATA_DIRS, IBUS_SEKKA_DATADIR; user dictionary shared at ~/.local/share/fcitx5/sekka/user-dict.db | feature | verified | ibus-sekka/src/dict_path.rs:8-17,26 |
| Patch added an underline attribute to the preedit | feature | verified | ibus-sekka/src/ibus_text.rs:6-14; e2e-ibus/test_preedit_underline.py |
| "入れる前の設定" record: 入力ソースの一覧 / 動いている入力メソッドのフレームワーク left blank | status | stale | ibus-sekka/docs/manual-check.md:112-115 blank; .project/STATE.md:521 records 2026-12-20 US and ibus-daemon only, no fcitx5; PR #62 comment has the same |
| "パッチの後の SC4-2 の打ち直し" 日付・確かめたコミット・合否・備考 left blank | status | stale | ibus-sekka/docs/manual-check.md:179-187 blank; .project/STATE.md:521 records 2026-12-20 8230e7a SC4-2 (underline) OK; gh pr view 62 comments: SC4-2 合 下線あり |
| "外す手順を行った結果" 結果 left blank | status | stale | ibus-sekka/docs/manual-check.md:189-193 blank; .project/STATE.md:521 records 一覧が元に戻った。VMを止めた; PR #62 comment 外す手順 済 |
| "PR のコメントの URL: 未（PR は ship の後に作る）" | status | stale | ibus-sekka/docs/manual-check.md:176; git log ed0b3af Merge pull request #62 from gsd-path/M029; PR #62 carries the record comment |

## Doc: libsekka/.github/release-notes.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| Packages for Ubuntu 26.04, Fedora 44, Fedora 45 with SHA256SUMS | integration | verified | libsekka/.github/workflows/release.yml:39,82 |
| "build from source as described in the README ... use the flake in this repository (see the README)" | structure | stale | libsekka/.github/release-notes.md:37; libsekka/README.md:58-63 now only links docs/build.md and docs/install.md |

## Doc: libsekka/README.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| English version keeps the same content as README.md | structure | verified | heading 5/5, table rows 9/9 |
| "FORMAT_VERSION = 2" | structure | verified | libsekka/src/dictionary/dict_format.rs:68 |
| "SKK-JISYO.L 全体で 175,789 キー / 約 36.6 MB" | feature | verified | sidecar: nix develop --command sekka-dict-tool convert SKK-JISYO.L (sha256 c791f578... = FetchSkkJisyo.cmake:32) -> headwords 175789, file size 36597042 bytes |
| Four-stage search with Jaro-Winkler threshold 0.94, SymSpell | feature | verified | libsekka/src/fuzzy.rs:13,29-31; libsekka/src/symspell.rs |
| User dictionary on sled | config | verified | libsekka/Cargo.toml:22 sled = "0.34" |
| Ported files carry Kiyoka Nishiyama SPDX notices (kana_romaji, fuzzy, roman_index, symspell, candidate, conversion) | structure | verified | grep -l Kiyoka Nishiyama libsekka/src -> exactly the six listed files |
| docs/sekka.svg and docs list | structure | verified | ls libsekka/docs |

## Doc: libsekka/README.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "FORMAT_VERSION = 2" | structure | verified | libsekka/src/dictionary/dict_format.rs:68 |
| "SKK-JISYO.L 全体で 175,789 キー / 約 36.6 MB" | feature | verified | sidecar: nix develop --command sekka-dict-tool convert SKK-JISYO.L (sha256 c791f578... = FetchSkkJisyo.cmake:32) -> headwords 175789, file size 36597042 bytes |
| Four-stage search with Jaro-Winkler threshold 0.94, SymSpell | feature | verified | libsekka/src/fuzzy.rs:13,29-31; libsekka/src/symspell.rs |
| User dictionary on sled | config | verified | libsekka/Cargo.toml:22 sled = "0.34" |
| Ported files carry Kiyoka Nishiyama SPDX notices (kana_romaji, fuzzy, roman_index, symspell, candidate, conversion) | structure | verified | grep -l Kiyoka Nishiyama libsekka/src -> exactly the six listed files |
| docs/sekka.svg and docs list | structure | verified | ls libsekka/docs |

## Doc: libsekka/docs/build.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| English version keeps the same content as build.md | structure | verified | heading 3/3, code fences 8/8 |
| cargo build --release --bin sekka-dict-tool; convert ... --output master-dict.db produces 0444 | command | verified | sidecar run: Finished release; stat -> 444 36597042 |
| Encoding auto-detect UTF-8 then EUC-JP; dump subcommand | command | verified | libsekka/bin/sekka-dict-tool.rs:12-49,198-210; tool usage prints convert and dump |

## Doc: libsekka/docs/build.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| cargo build --release --bin sekka-dict-tool; convert ... --output master-dict.db produces 0444 | command | verified | sidecar run: Finished release; stat -> 444 36597042 |
| Encoding auto-detect UTF-8 then EUC-JP; dump subcommand | command | verified | libsekka/bin/sekka-dict-tool.rs:12-49,198-210; tool usage prints convert and dump |

## Doc: libsekka/docs/c-abi.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| English version keeps the same content as c-abi.md | structure | verified | heading 6/6 |
| All 20 documented sekka_* functions exist with the stated names | structure | verified | grep pub extern "C" fn in libsekka/src/capi.rs: each of the 20 names found once |
| SEKKA_KEY_PASS/EAT/COMMIT_AND_FORWARD = 0/1/2, SEKKA_PREEDIT_* = 0/1/2, trigger keys max 16 | structure | verified | libsekka/src/capi.rs:2567-2578,2900-2906 |
| Header include/sekka/sekka.h and pkg-config sekka | config | verified | libsekka/Cargo.toml:41-46 capi header name sekka |

## Doc: libsekka/docs/c-abi.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| All 20 documented sekka_* functions exist with the stated names | structure | verified | grep pub extern "C" fn in libsekka/src/capi.rs: each of the 20 names found once |
| SEKKA_KEY_PASS/EAT/COMMIT_AND_FORWARD = 0/1/2, SEKKA_PREEDIT_* = 0/1/2, trigger keys max 16 | structure | verified | libsekka/src/capi.rs:2567-2578,2900-2906 |
| Header include/sekka/sekka.h and pkg-config sekka | config | verified | libsekka/Cargo.toml:41-46 capi header name sekka |

## Doc: libsekka/docs/install.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| English version keeps the same content as install.md | structure | verified | heading 6/6, table rows 5/5, code fences 14/14 |
| flake packages.x86_64-linux.default gives lib/libsekka.so.0.19, sekka.pc, sekka.h, sekka-dict-tool | config | verified | libsekka/flake.nix:14,76; libsekka/Cargo.toml:3 version 0.19.0 |
| Packages for Ubuntu 26.04/Fedora 44/45 only | integration | verified | libsekka/.github/workflows/release.yml:39 |

## Doc: libsekka/docs/install.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| flake packages.x86_64-linux.default gives lib/libsekka.so.0.19, sekka.pc, sekka.h, sekka-dict-tool | config | verified | libsekka/flake.nix:14,76; libsekka/Cargo.toml:3 version 0.19.0 |
| Packages for Ubuntu 26.04/Fedora 44/45 only | integration | verified | libsekka/.github/workflows/release.yml:39 |

## Doc: libsekka/docs/upgrade.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| English version keeps the same content as upgrade.md | structure | verified | heading 2/2 |
| 0.4.0 user dictionaries migrate automatically once on open | feature | verified | libsekka/src/dictionary/user_dict.rs:30-63 legacy detection and rewrite on open |
| wi/we now give うぃ/うぇ | feature | verified | libsekka/src/romaji.rs:406-409 |

## Doc: libsekka/docs/upgrade.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| 0.4.0 user dictionaries migrate automatically once on open | feature | verified | libsekka/src/dictionary/user_dict.rs:30-63 legacy detection and rewrite on open |
| wi/we now give うぃ/うぇ | feature | verified | libsekka/src/romaji.rs:406-409 |

## Doc: windows-sekka/.github/release-notes.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| setup.exe installs x64 TIP, server, settings, dictionary, licenses in Program Files\Sekka and x86 TIP in Program Files (x86)\Sekka | structure | verified | windows-sekka/installer/sekka.iss:43,68-74 |
| Dictionary commit pinned in installer/master-dict.sh | config | verified | ls windows-sekka/installer/master-dict.sh |

## Doc: windows-sekka/README.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| English version keeps the same content as README.md | structure | verified | heading 4/4 |
| setup.exe puts LICENSE and DICTIONARY in C:\Program Files\Sekka; assets/sekka.svg; DICTIONARY file | structure | verified | windows-sekka/installer/sekka.iss:72-73; ls windows-sekka/assets windows-sekka/DICTIONARY |

## Doc: windows-sekka/README.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| setup.exe puts LICENSE and DICTIONARY in C:\Program Files\Sekka; assets/sekka.svg; DICTIONARY file | structure | verified | windows-sekka/installer/sekka.iss:72-73; ls windows-sekka/assets windows-sekka/DICTIONARY |

## Doc: windows-sekka/docs/install.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| English version keeps the same content as install.md | structure | verified | heading 6/6 |
| Installs to Program Files, registers two TIPs, HKLM Run for server, Start menu Sekka の設定, finish-page hint | structure | verified | windows-sekka/installer/sekka.iss:43,65,68-82 |
| Connection-failure popup text | feature | verified | windows-sekka/tip/src/client.rs:54 |
| User data in %APPDATA%\Sekka (user-dict.db, config.json) kept on uninstall | config | verified | windows-sekka/config/src/lib.rs:28-36; sekka.iss [UninstallRun]:91-100 does not delete %APPDATA% |

## Doc: windows-sekka/docs/install.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| Installs to Program Files, registers two TIPs, HKLM Run for server, Start menu Sekka の設定, finish-page hint | structure | verified | windows-sekka/installer/sekka.iss:43,65,68-82 |
| Connection-failure popup text | feature | verified | windows-sekka/tip/src/client.rs:54 |
| User data in %APPDATA%\Sekka (user-dict.db, config.json) kept on uninstall | config | verified | windows-sekka/config/src/lib.rs:28-36; sekka.iss [UninstallRun]:91-100 does not delete %APPDATA% |

## Doc: windows-sekka/docs/manual-check.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| Preparation sections 1-11 and tables M023-M028 exist; setup.exe flow from M027 | structure | verified | windows-sekka/docs/manual-check.md:36-383 headings; installer/sekka.iss |
| A7: TSF host spike dropped, --perf stage gated | status | verified | .github/workflows/ci.yml:413-470 windows-sekka-tsf runs --perf without continue-on-error |
| 記号の選択キーの確かめ SEL-1..SEL-5 (windows-sekka 0.3.0) 合否・備考 | status | unverifiable | windows-sekka/docs/manual-check.md:924-932 合否 and 備考 blank; whether the checks were run is not recorded anywhere in the repo; author must supply records |
| アイコンの確かめ ICON-1..ICON-4 (windows-sekka 0.3.1) 合否・備考 | status | unverifiable | windows-sekka/docs/manual-check.md:940-945 合否 and 備考 blank; no record in repo |
| 前提の記録 A1-A6, A8, A9 結果 column | status | unverifiable | windows-sekka/docs/manual-check.md:1110-1121 結果 blank although observations are transcribed (A1, A3, A4); doc says blank rows are 未確認 |

## Doc: windows-sekka/docs/settings.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| English version keeps the same content as settings.md | structure | verified | heading 17/17, table rows 18/18, code fences 4/4 |
| Eight settings with fcitx5-sekka names and defaults in %APPDATA%\Sekka\config.json | config | verified | windows-sekka/config/src/lib.rs:7,28-36 |
| Dialog and server result/notice strings (保存しました, 変換キーは1つ以上、16個まで, 既定値を使っています, 前の辞書のまま変換します) | feature | verified | windows-sekka/settings/src/form.rs:61-80, reload.rs; config/src/lib.rs; server/src/owner.rs |
| Server flags --master-dict, --user-dict, --settings | command | verified | windows-sekka/server/src/cli.rs:84-86 |
| "sekka-settings.exe is in the artifact windows-sekka-x64 of a GitHub Actions run" | integration | stale | windows-sekka/docs/settings.en.md:53; artifact is uploaded only by the monorepo .github/workflows/ci.yml:350; the public windows-sekka/.github/workflows/ci.yml uploads no artifact; users get it from setup.exe (installer/sekka.iss:70,82) |

## Doc: windows-sekka/docs/settings.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| Eight settings with fcitx5-sekka names and defaults in %APPDATA%\Sekka\config.json | config | verified | windows-sekka/config/src/lib.rs:7,28-36 |
| Dialog and server result/notice strings (保存しました, 変換キーは1つ以上、16個まで, 既定値を使っています, 前の辞書のまま変換します) | feature | verified | windows-sekka/settings/src/form.rs:61-80, reload.rs; config/src/lib.rs; server/src/owner.rs |
| Server flags --master-dict, --user-dict, --settings | command | verified | windows-sekka/server/src/cli.rs:84-86 |
| "sekka-settings.exe は、GitHub Actions の run の artifact windows-sekka-x64 に入っている ... ダブルクリックして直接起こす" | integration | stale | windows-sekka/docs/settings.md:48-53; artifact is uploaded only by the monorepo .github/workflows/ci.yml:350; the public windows-sekka/.github/workflows/ci.yml uploads no artifact; users get it from setup.exe (installer/sekka.iss:70,82) |

## Doc: windows-sekka/docs/usage.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| English version keeps the same content as usage.md | structure | verified | heading 7/7, table rows 31/31 |
| Capital-position conversion, candidate window keys, registration, SandS/sticky, hint | feature | verified | shared libsekka behaviour: e2e tests listed under fcitx5-sekka/docs/usage.md; windows-sekka/server/tests/candidates.rs, registration.rs, purge.rs |
| User dictionary %APPDATA%\Sekka\user-dict.db shared via one server | config | verified | windows-sekka/config/src/lib.rs; windows-sekka/server/tests/sessions.rs |
| "reading shows the stem with * (感（かん*）)" | feature | stale | windows-sekka/docs/usage.en.md:138; libsekka/src/context.rs:9064-9071 expects 削除 感じ（かん*）を辞書から消す？ |

## Doc: windows-sekka/docs/usage.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| Capital-position conversion, candidate window keys, registration, SandS/sticky, hint | feature | verified | shared libsekka behaviour: e2e tests listed under fcitx5-sekka/docs/usage.md; windows-sekka/server/tests/candidates.rs, registration.rs, purge.rs |
| User dictionary %APPDATA%\Sekka\user-dict.db shared via one server | config | verified | windows-sekka/config/src/lib.rs; windows-sekka/server/tests/sessions.rs |
| "送り仮名付きの語は、読みを語幹と * で出す（感（かん*））" | feature | stale | windows-sekka/docs/usage.md:113; libsekka/src/context.rs:9064-9071 expects 削除 感じ（かん*）を辞書から消す？ |

## Descriptive docs

Scope: `.planning/**` and `specs/**` are the frozen GSD Core and spec-kit history (CLAUDE.md 構成 table: 凍結した履歴（書き換えない）); their statements are dated records, not claims about the current product. `AGENTS.md`, `WORKFLOW.md` and `.claude/CLAUDE.md` describe the installed GSD Path pipeline (an excluded dependency) or only import other files.

- .claude/CLAUDE.md
- .planning/INGEST-CONFLICTS.md
- .planning/MILESTONES.md
- .planning/PROJECT.md
- .planning/RETROSPECTIVE.md
- .planning/ROADMAP.md
- .planning/STATE.md
- .planning/WINDOWS.md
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
- AGENTS.md
- WORKFLOW.md
- specs/001-fcitx5-sekka-impl/checklists/requirements.md
- specs/001-fcitx5-sekka-impl/contracts/libsekka-capi.md
- specs/001-fcitx5-sekka-impl/data-model.md
- specs/001-fcitx5-sekka-impl/plan.md
- specs/001-fcitx5-sekka-impl/quickstart.md
- specs/001-fcitx5-sekka-impl/research.md
- specs/001-fcitx5-sekka-impl/spec.md
- specs/001-fcitx5-sekka-impl/tasks.md

## User rulings

| Queue # | Ruling | User's words | Planned |
|---------|--------|--------------|---------|
| 1 | fix-doc | すべて fix-doc (Recommended) — どれも実装が正しく文書が古い。M030 の計画で task に入れて直す（planned: no でキューに載って plan で取り込む） | T007 |
| 2 | fix-doc | すべて fix-doc (Recommended) — どれも実装が正しく文書が古い。M030 の計画で task に入れて直す（planned: no でキューに載って plan で取り込む） | T007 |
| 3 | fix-doc | すべて fix-doc (Recommended) — どれも実装が正しく文書が古い。M030 の計画で task に入れて直す（planned: no でキューに載って plan で取り込む） | T007 |
| 4 | fix-doc | すべて fix-doc (Recommended) — どれも実装が正しく文書が古い。M030 の計画で task に入れて直す（planned: no でキューに載って plan で取り込む） | T007 |
| 5 | fix-doc | すべて fix-doc (Recommended) — どれも実装が正しく文書が古い。M030 の計画で task に入れて直す（planned: no でキューに載って plan で取り込む） | T004 |
| 6 | fix-doc | すべて fix-doc (Recommended) — どれも実装が正しく文書が古い。M030 の計画で task に入れて直す（planned: no でキューに載って plan で取り込む） | T004 |
| 7 | fix-doc | すべて fix-doc (Recommended) — どれも実装が正しく文書が古い。M030 の計画で task に入れて直す（planned: no でキューに載って plan で取り込む） | T004 |
| 8 | fix-doc | すべて fix-doc (Recommended) — どれも実装が正しく文書が古い。M030 の計画で task に入れて直す（planned: no でキューに載って plan で取り込む） | T004 |
| 9 | fix-doc | すべて fix-doc (Recommended) — どれも実装が正しく文書が古い。M030 の計画で task に入れて直す（planned: no でキューに載って plan で取り込む） | T007 |
| 10 | accept-drift | accept-drift — その版の確認は済んでいる（または記録しないことにした）ので、空欄のままでよい。今後の監査でも出さない | n/a (accept-drift) |
| 11 | accept-drift | accept-drift — その版の確認は済んでいる（または記録しないことにした）ので、空欄のままでよい。今後の監査でも出さない | n/a (accept-drift) |
| 12 | accept-drift | accept-drift — その版の確認は済んでいる（または記録しないことにした）ので、空欄のままでよい。今後の監査でも出さない | n/a (accept-drift) |
| 13 | fix-doc | すべて fix-doc (Recommended) — どれも実装が正しく文書が古い。M030 の計画で task に入れて直す（planned: no でキューに載って plan で取り込む） | T007 |
| 14 | fix-doc | すべて fix-doc (Recommended) — どれも実装が正しく文書が古い。M030 の計画で task に入れて直す（planned: no でキューに載って plan で取り込む） | T007 |
| 15 | fix-doc | すべて fix-doc (Recommended) — どれも実装が正しく文書が古い。M030 の計画で task に入れて直す（planned: no でキューに載って plan で取り込む） | T007 |
| 16 | fix-doc | すべて fix-doc (Recommended) — どれも実装が正しく文書が古い。M030 の計画で task に入れて直す（planned: no でキューに載って plan で取り込む） | T007 |

## Remediation queue

| # | Doc | Claim | Verdict | Class | Suggested action |
|---|-----|-------|---------|-------|------------------|
| 1 | CLAUDE.md | "公開サブツリー（libsekka/・fcitx5-sekka/・windows-sekka/）内のコードコメントは英語" | stale | fix-doc | Add ibus-sekka/ to the English-comment subtree list, matching constitution 6.5.0 |
| 2 | fcitx5-sekka/.github/release-notes.md | "build from source as described in the README ... use the flake in this repository (see the README)" | stale | fix-doc | Point to docs/build.md and docs/install.md instead of the README |
| 3 | fcitx5-sekka/docs/usage.en.md | "For a word with okurigana, the reading shows the stem with * (感（かん*）)" | stale | fix-doc | Change the example to 感じ（かん*） to match the prompt libsekka produces |
| 4 | fcitx5-sekka/docs/usage.md | "送り仮名付きの語は、読みを語幹と * で出す（感（かん*））" | stale | fix-doc | Change the example to 感じ（かん*） to match the prompt libsekka produces |
| 5 | ibus-sekka/docs/manual-check.md | "入れる前の設定" record: 入力ソースの一覧 / 動いている入力メソッドのフレームワーク left blank | stale | fix-doc | Copy the 2026-12-20 re-run record from .project/STATE.md:521 / PR #62 comment into the doc |
| 6 | ibus-sekka/docs/manual-check.md | "パッチの後の SC4-2 の打ち直し" 日付・確かめたコミット・合否・備考 left blank | stale | fix-doc | Copy the 2026-12-20 re-run record from .project/STATE.md:521 / PR #62 comment into the doc |
| 7 | ibus-sekka/docs/manual-check.md | "外す手順を行った結果" 結果 left blank | stale | fix-doc | Copy the 2026-12-20 re-run record from .project/STATE.md:521 / PR #62 comment into the doc |
| 8 | ibus-sekka/docs/manual-check.md | "PR のコメントの URL: 未（PR は ship の後に作る）" | stale | fix-doc | Copy the 2026-12-20 re-run record from .project/STATE.md:521 / PR #62 comment into the doc |
| 9 | libsekka/.github/release-notes.md | "build from source as described in the README ... use the flake in this repository (see the README)" | stale | fix-doc | Point to docs/build.md and docs/install.md instead of the README |
| 10 | windows-sekka/docs/manual-check.md | 記号の選択キーの確かめ SEL-1..SEL-5 (windows-sekka 0.3.0) 合否・備考 | unverifiable | NEEDS-USER | Author records the results (or marks the rows as not run) in the record columns |
| 11 | windows-sekka/docs/manual-check.md | アイコンの確かめ ICON-1..ICON-4 (windows-sekka 0.3.1) 合否・備考 | unverifiable | NEEDS-USER | Author records the results (or marks the rows as not run) in the record columns |
| 12 | windows-sekka/docs/manual-check.md | 前提の記録 A1-A6, A8, A9 結果 column | unverifiable | NEEDS-USER | Author records the results (or marks the rows as not run) in the record columns |
| 13 | windows-sekka/docs/settings.en.md | "sekka-settings.exe is in the artifact windows-sekka-x64 of a GitHub Actions run" | stale | fix-doc | Drop the CI-artifact launch path or mark it as monorepo-development only; point users to the Start menu entry |
| 14 | windows-sekka/docs/settings.md | "sekka-settings.exe は、GitHub Actions の run の artifact windows-sekka-x64 に入っている ... ダブルクリックして直接起こす" | stale | fix-doc | Drop the CI-artifact launch path or mark it as monorepo-development only; point users to the Start menu entry |
| 15 | windows-sekka/docs/usage.en.md | "reading shows the stem with * (感（かん*）)" | stale | fix-doc | Change the example to 感じ（かん*） to match the prompt libsekka produces |
| 16 | windows-sekka/docs/usage.md | "送り仮名付きの語は、読みを語幹と * で出す（感（かん*））" | stale | fix-doc | Change the example to 感じ（かん*） to match the prompt libsekka produces |
