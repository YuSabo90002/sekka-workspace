# Docs Audit

Repo root: /home/yuta/Documents/sekka-fcitx5
Audited: 2026-12-20
Audited HEAD: f495727ba6cb8c947ed31b0c5448623a5ed7b9c9
Alignment mode: no

## Summary

| Verdict | Count |
|---------|-------|
| verified | 157 |
| stale | 0 |
| aspirational | 0 |
| unverifiable | 0 |
| descriptive docs (no testable claims) | 447 |

Worst drift: none found at f495727 — every stale claim from the M030-start audit (queue 1-9, 13-16) was fixed by M030 T004/T007 and re-checks as true; the only remaining non-verified items (windows-sekka/docs/manual-check.md blank SEL/ICON/A-records) are suppressed by the user's accept-drift rulings 10-12 in .project/archive/030-ibus-candidates-and-editing/research/DOCS-AUDIT.md.

## Doc: .specify/memory/constitution.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| Project structure: libsekka/src/lib.rs, capi.rs; fcitx5-sekka/src/sekka.h, sekka.cpp, test/, CMakeLists.txt; e2e/, e2e-ibus/, tools/, windows-sekka/, ibus-sekka/ | structure | verified | ls at f495727: all paths present |
| "unsafe ブロックは capi.rs に限定 ... 唯一の例外は immutable_dict.rs の Mmap::map" with SAFETY comment | structure | verified | grep -rln unsafe libsekka/src -> capi.rs, dictionary/immutable_dict.rs (:72 `unsafe { Mmap::map(&file) }`, SAFETY comment :51-), dict_format.rs (doc-comment mentions only) |
| libsekka #[cfg(windows)] code uses safe std APIs only | structure | verified | grep cfg(windows): user_dict.rs:236,1858, immutable_dict.rs:88,95,390; no unsafe outside capi.rs/immutable_dict.rs:72 |
| ibus-sekka unsafe limited to sekka_* calls and unsafe impl Send, each with SAFETY | structure | verified | grep unsafe ibus-sekka/src -> only sekka_ffi.rs (37 `unsafe {` blocks, 39 SAFETY comments, `unsafe impl Send` :84 Context, :344 Dictionaries) |
| ibus-sekka DBus methods catch panics; ProcessKeyEvent answers FALSE on panic | feature | verified | ibus-sekka/src/engine.rs:523-531 with_ctx catch_unwind -> None; :601-603 process_key_event returns false on None; :429 guide timer catch_unwind; factory.rs:66 catch_unwind |
| ibus-sekka logs never contain keystrokes/preedit/commit text | feature | verified | engine.rs:33-34 module rule; every eprintln in engine.rs (:70,73,377,393,402,408,416,432,529,749,752) and main.rs (:49-141) prints fixed text or dictionary paths only |
| ibus-sekka display only via IBus standard signals (UpdatePreeditText, CommitText, ...) | feature | verified | engine.rs:17-19 (UpdatePreeditText/UpdateLookupTable/UpdateAuxiliaryText), :377 CommitText; no drawing code in ibus-sekka/src |
| fcitx5-sekka -Wall -Wextra -Werror and Fcitx5CompilerSettings.cmake | config | verified | fcitx5-sekka/CMakeLists.txt:31,33 |
| cbindgen + cargo-c, pkg_check_modules for libsekka | config | verified | libsekka/cbindgen.toml exists; fcitx5-sekka/CMakeLists.txt:29 pkg_check_modules(SEKKA ... sekka>=0.19.0) |
| Quality gate table (fmt, clippy, build, test, e2e, e2e-ibus, windows-latest, commitlint) enforced in CI | integration | verified | .github/workflows/ci.yml jobs libsekka:10, fcitx5-sekka:31, commitlint:72, e2e:103, libsekka-windows:186, windows-sekka:209, windows-sekka-tsf:413, ibus-sekka:470, e2e-ibus:503 |
| e2e/test_rss_budget.py prints [RSS] lines with baseline enable_addons keyboard, dbus, dbusfrontend | integration | verified | e2e/test_rss_budget.py:5,16,107 |
| Windows perf limits 45MB / 200ms / 100ms measured by tsf-testhost --perf, gated | integration | verified | windows-sekka/tsf-testhost/src/perf.rs exists; ci.yml windows-sekka-tsf job :413-469 |
| Windows TIP candidate window implements ITfCandidateListUIElement | feature | verified | windows-sekka/tip/src/tsf/candidate_ui.rs exists (ITfCandidateListUIElement impl) |
| e2e-ibus uses pytest-xdist in parallel, no --replace, no dbus-run-session | integration | verified | .github/ci/e2e-ibus.sh:13,54,89 (`-n auto`); e2e-ibus/conftest.py:9,68,77 (_FORBIDDEN_VARS, _FORBIDDEN_ARGS incl. --replace), :99 no servicedir |
| "IBus のエラーの伝え方 ... M031 の改訂で足す" / ibus-sekka public mirror "M032 で立ち上げる予定" | status | verified | .project/ROADMAP.md:396-401 M031 Status: pending, :430-435 M032 Status: pending; git remote has no ibus-sekka-public |

## Doc: CLAUDE.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "構成" table: libsekka/ fcitx5-sekka/ windows-sekka/ ibus-sekka/ e2e/ e2e-ibus/ tools/ .project/ .planning/ specs/ | structure | verified | ls at HEAD: all ten paths exist; tools/ holds mirror.sh, bump_version.py, commitlint.py |
| "ibus-sekka/ ... 公開ミラーは M032" | status | verified | .project/ROADMAP.md:430-435 M032 Status: pending; git remote -> fcitx5-sekka-public, libsekka-public, origin, windows-sekka-public only |
| "SEKKA_PREFIX ... と PKG_CONFIG_PATH はその shellHook が設定する" | config | verified | flake.nix:81-82 |
| libsekka/fcitx5-sekka/ibus-sekka/windows-sekka build, test, clippy, fmt command list | command | verified | .github/workflows/ci.yml jobs :10,:31,:209,:470 run the same commands; sidecar: `nix develop ..#default --command cargo build --release --bin sekka-dict-tool` (libsekka) -> Finished release |
| "(cd e2e-ibus && pytest -n auto)" | command | verified | .github/ci/e2e-ibus.sh:84-89 cd e2e-ibus; python3 -m pytest ... -n auto |
| "IBus の E2E のハーネスは ibus-engine-sekka と sekka-dict-tool を使い、無ければ skip でなく失敗にする" | integration | verified | e2e-ibus/conftest.py:41-42 ENGINE_EXEC/DICT_TOOL, :271 pytest.fail in _require_executable, :310,:471 callers |
| bump_version.py libsekka/fcitx5-sekka [--libsekka] [--date]/windows-sekka [--libsekka] usage | command | verified | tools/bump_version.py:339-347; sidecar `python3 tools/bump_version.py -h` lists {libsekka,fcitx5-sekka,windows-sekka} |
| "E2E の安全" rules: own dbus-daemon, no servicedir, DISPLAY/WAYLAND_DISPLAY unset, no --replace | integration | verified | e2e-ibus/conftest.py:3-13,68,77,99; e2e/conftest.py (own dbus-daemon, no servicedir) |
| "判定は tools/commitlint.py の1か所にあり、ルート CI の commitlint ジョブが呼ぶ" (T###, plan, ship, integrate, roadmap, attest) | integration | verified | tools/commitlint.py:36,40; .github/workflows/ci.yml:72-83; sidecar `python3 tools/commitlint.py f495727~3..f495727` -> 47 subjects accepted |
| "公開サブツリー（libsekka/・fcitx5-sekka/・windows-sekka/・ibus-sekka/）内のコードコメントは英語" | config | verified | CLAUDE.md:90 now lists four subtrees, matching constitution 基本方針; ibus-sekka/src/*.rs comments are English (e.g. engine.rs:5-34) |
| "計画の無い期間 ... 直近に出荷した milestone の .project/archive/<NNN>-<slug>/plan/PLAN.md の Project verify を参照" | structure | verified | .project/archive/030-ibus-candidates-and-editing/plan/PLAN.md exists; no .project/plan/ at HEAD |

## Doc: PUBLISHING.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| Public mirrors libsekka, fcitx5-sekka, windows-sekka with remotes *-public | structure | verified | git remote; tools/mirror.sh:54-56 |
| Local branches pub/<name> and tags mirror/<name> record publication | structure | verified | git branch --list 'pub/*' -> 3; git tag -l 'mirror/*' -> 3 |
| windows-sekka public root commit cb94d8e | status | verified | git rev-list --max-parents=0 pub/windows-sekka -> cb94d8e |
| "tools/mirror.sh <name> [--messages <dir>] [--push]" replays commits per subtree | command | verified | tools/mirror.sh:36-56 argument parsing, :141 push; tools/tests/test_mirror.py |
| fcitx5-sekka depends on libsekka via GITHUB_ACTION_BUILD_SEKKA_VERSION, pkg_check_modules floor, flake input tag | config | verified | fcitx5-sekka/CMakeLists.txt:28-29 (0.19.0); fcitx5-sekka/flake.nix:7 github:YuSabo90002/libsekka/v0.19.0 |
| .deb/.rpm upper bound computed by build-packages.sh via bin/sekka_version.sh --upper-bound | config | verified | fcitx5-sekka/packaging/build-packages.sh:30,95; bin/sekka_version.sh:5 |
| windows-sekka depends on libsekka by tag in 4 Cargo.toml (config, server, settings, tip) | config | verified | windows-sekka/config/Cargo.toml:14, server:18, settings:20, tip:39 tag v0.19.0 |
| bin/check_libsekka_tag.sh compares flake tag and flake.lock | command | verified | fcitx5-sekka/bin/check_libsekka_tag.sh exists; fcitx5-sekka/flake.nix:6 comment |
| release.yml builds in Ubuntu 26.04, Fedora 44, Fedora 45 and uses .github/release-notes.md | integration | verified | fcitx5-sekka/.github/workflows/release.yml:41,95; libsekka/.github/workflows/release.yml:39,82 |
| nix.yml pushes to Cachix sekka | integration | verified | libsekka/.github/workflows/nix.yml:4,21,28 |
| windows-sekka public workflows ci.yml and release.yml with cargo update --workspace then --locked | integration | verified | ls windows-sekka/.github/workflows -> ci.yml, release.yml; release.yml:95-98,233 |

## Doc: fcitx5-sekka/.github/release-notes.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| Packages for Ubuntu 26.04, Fedora 44, Fedora 45, fcitx5 5.1.13+ | integration | verified | fcitx5-sekka/.github/workflows/release.yml:41; CMakeLists.txt:17 |
| deb depends libsekka >= X and << next minor | config | verified | fcitx5-sekka/packaging/build-packages.sh:95 lib_upper from sekka_version.sh --upper-bound |
| "build from source as described in docs/build.md ... use the flake ... as described in docs/install.md" | structure | verified | fcitx5-sekka/.github/release-notes.md:44; fcitx5-sekka/docs/build.en.md and docs/install.en.md exist and hold those instructions |

## Doc: fcitx5-sekka/README.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| English version keeps the same content as README.md | structure | verified | headings 4/4, table rows 5/5 |
| Kanji/kanJi/kanji + Ctrl-J examples | feature | verified | e2e/test_key_operations.py, e2e/test_uppercase_patterns.py exist |
| Docs list and data/icons/fcitx-sekka.svg | structure | verified | ls fcitx5-sekka/docs (usage, install, build, dictionary, settings) and data/icons/fcitx-sekka.svg |
| SKK-JISYO.L commit pinned in cmake/FetchSkkJisyo.cmake | config | verified | fcitx5-sekka/cmake/FetchSkkJisyo.cmake:32 |

## Doc: fcitx5-sekka/README.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| Kanji/kanJi/kanji + Ctrl-J examples | feature | verified | e2e/test_key_operations.py, e2e/test_uppercase_patterns.py exist |
| Docs list and data/icons/fcitx-sekka.svg | structure | verified | ls fcitx5-sekka/docs and data/icons/fcitx-sekka.svg |
| SKK-JISYO.L commit pinned in cmake/FetchSkkJisyo.cmake | config | verified | fcitx5-sekka/cmake/FetchSkkJisyo.cmake:32 |

## Doc: fcitx5-sekka/docs/build.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| English version keeps the same content as build.md | structure | verified | headings 3/3, code fences 4/4 |
| fcitx5 5.1.13+, CMake 3.13, C++20, gettext | config | verified | fcitx5-sekka/CMakeLists.txt:1,4,17,24 |
| cinstall then cmake -DENABLE_TEST=ON, build, ctest, install | command | verified | .github/workflows/ci.yml fcitx5-sekka job :31-70 runs the same sequence |

## Doc: fcitx5-sekka/docs/build.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| fcitx5 5.1.13+, CMake 3.13, C++20, gettext | config | verified | fcitx5-sekka/CMakeLists.txt:1,4,17,24 |
| cinstall then cmake -DENABLE_TEST=ON, build, ctest, install | command | verified | .github/workflows/ci.yml fcitx5-sekka job :31-70 |

## Doc: fcitx5-sekka/docs/dictionary.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| English version keeps the same content as dictionary.md | structure | verified | headings 3/3, code fences 2/2 |
| -DSEKKA_BUILD_DICT (off by default), -DSEKKA_DICT_TOOL, -DSEKKA_SKKJISYO_SOURCE | config | verified | fcitx5-sekka/CMakeLists.txt:57,68-85; cmake/FetchSkkJisyo.cmake |
| Search order XDG_DATA_HOME, XDG_DATA_DIRS, fcitx5 data dir; legacy default treated as empty | feature | verified | fcitx5-sekka/src/sekkaconfig.h:34-40,99-104; e2e/test_config_dictionary_path.py |

## Doc: fcitx5-sekka/docs/dictionary.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| -DSEKKA_BUILD_DICT (off by default), -DSEKKA_DICT_TOOL, -DSEKKA_SKKJISYO_SOURCE | config | verified | fcitx5-sekka/CMakeLists.txt:57,68-85 |
| Search order XDG_DATA_HOME, XDG_DATA_DIRS, fcitx5 data dir; legacy default treated as empty | feature | verified | fcitx5-sekka/src/sekkaconfig.h:34-40,99-104; e2e/test_config_dictionary_path.py |

## Doc: fcitx5-sekka/docs/install.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| English version keeps the same content as install.md | structure | verified | headings 6/6, table rows 5/5, code fences 18/18 |
| flake outputs packages.x86_64-linux.default and fcitx5-with-sekka | config | verified | fcitx5-sekka/flake.nix:108,113 |
| Packages for Ubuntu 26.04/Fedora 44/45 only | integration | verified | fcitx5-sekka/.github/workflows/release.yml:41 |

## Doc: fcitx5-sekka/docs/install.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| flake outputs packages.x86_64-linux.default and fcitx5-with-sekka | config | verified | fcitx5-sekka/flake.nix:108,113 |
| Packages for Ubuntu 26.04/Fedora 44/45 only | integration | verified | fcitx5-sekka/.github/workflows/release.yml:41 |

## Doc: fcitx5-sekka/docs/settings.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| English version keeps the same content as settings.md | structure | verified | headings 2/2, table rows 10/10 |
| Defaults: dictionary paths empty, Control+j, SandS off, StickyShiftKey empty, HintKey semicolon, SelectionKeys asdfjkl, Vertical | config | verified | fcitx5-sekka/src/sekkaconfig.h:25,34,48,58,63,66,72,87 |

## Doc: fcitx5-sekka/docs/settings.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| Defaults: dictionary paths empty, Control+j, SandS off, StickyShiftKey empty, HintKey semicolon, SelectionKeys asdfjkl, Vertical | config | verified | fcitx5-sekka/src/sekkaconfig.h:25,34,48,58,63,66,72,87 |

## Doc: fcitx5-sekka/docs/usage.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| English version keeps the same content as usage.md | structure | verified | headings 6/6, table rows 55/55 |
| KAnji rescue, okurigana, OkonaU | feature | verified | e2e/test_uppercase_rescue.py; libsekka/src/conversion.rs |
| Candidate window keys, paging, labels asdfjkl, symbol selection keys | feature | verified | e2e/test_candidate_paging.py, test_selection_keys_symbols.py, test_candidate_ui.py |
| z-symbol and c-digit rule table, [ ] brackets | feature | verified | libsekka/src/romaji.rs rule table; e2e/test_symbol_rules.py |
| slash separator, > affix, real-time guide, Alt passthrough, wi/we | feature | verified | e2e/test_slash_separator.py, test_affix_input.py, test_realtime_guide.py, test_alt_passthrough.py |
| Word registration incl. okurigana and cursor keys | feature | verified | e2e/test_word_registration.py, e2e/test_registration_cursor.py |
| Ctrl-X purge prompts | feature | verified | e2e/test_purge_candidate.py; libsekka/src/context.rs |
| "For a word with okurigana, the word has its okurigana and the reading shows the stem with * (感じ（かん*）)" | feature | verified | fcitx5-sekka/docs/usage.en.md:186; libsekka/src/context.rs:9071 expects 削除 感じ（かん*）を辞書から消す？ |
| SandS and sticky shift; hint narrowing and after conversion | feature | verified | e2e/test_sands_sticky.py, test_hint_narrowing.py, test_hint_after_conversion.py |

## Doc: fcitx5-sekka/docs/usage.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| KAnji rescue, okurigana, OkonaU | feature | verified | e2e/test_uppercase_rescue.py; libsekka/src/conversion.rs |
| Candidate window keys, paging, labels asdfjkl, symbol selection keys | feature | verified | e2e/test_candidate_paging.py, test_selection_keys_symbols.py, test_candidate_ui.py |
| z-symbol and c-digit rule table, [ ] brackets | feature | verified | libsekka/src/romaji.rs rule table; e2e/test_symbol_rules.py |
| slash separator, > affix, real-time guide, Alt passthrough, wi/we | feature | verified | e2e/test_slash_separator.py, test_affix_input.py, test_realtime_guide.py, test_alt_passthrough.py |
| Word registration incl. okurigana and cursor keys | feature | verified | e2e/test_word_registration.py, e2e/test_registration_cursor.py |
| Ctrl-X purge prompts | feature | verified | e2e/test_purge_candidate.py; libsekka/src/context.rs |
| "送り仮名付きの語は、語に送り仮名を付け、読みを語幹と * で出す（感じ（かん*））" | feature | verified | fcitx5-sekka/docs/usage.md:153; libsekka/src/context.rs:9071 |
| SandS and sticky shift; hint narrowing and after conversion | feature | verified | e2e/test_sands_sticky.py, test_hint_narrowing.py, test_hint_after_conversion.py |

## Doc: ibus-sekka/docs/manual-check.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| nix build .#nixosConfigurations.ibus-sekka-manual-check...vm; GNOME, GDM, hostname sekka-ibus, 4096 MB, user sekka/sekka | command | verified | flake.nix:29-42; nix/ibus-sekka-manual-check-vm.nix:11,14-15,30,35 (VM not booted; static) |
| ibus-sekka-dev holds libexec/ibus-engine-sekka, share/ibus/component/sekka.xml, share/ibus-sekka/master-dict.db; version 0.1.0 | structure | verified | nix/ibus-sekka-dev.nix:9-12,110-117; ibus-sekka/Cargo.toml:3 |
| Engine logs the adopted master dictionary path on stderr | feature | verified | ibus-sekka/src/main.rs:67 |
| Master dictionary searched via XDG_DATA_HOME, XDG_DATA_DIRS, IBUS_SEKKA_DATADIR; user dictionary shared at fcitx5/sekka/user-dict.db | feature | verified | ibus-sekka/src/dict_path.rs:8-17,26 |
| M030 rows: vertical lookup table of the current page only, labels "a. " ..., no paging arrows | feature | verified | ibus-sekka/src/engine.rs:14-15,131,160 (IBUS_ORIENTATION_VERTICAL); ibus_text.rs:329-349; e2e-ibus/test_candidate_window.py, test_candidate_paging.py |
| Real-time guide and Ctrl-X prompt go to the auxiliary text; guide settles ~0.4 s after typing stops | feature | verified | engine.rs:21-31,179-182,252-261; libsekka/src/context.rs:580 GUIDE_SETTLE = 400 ms; e2e-ibus/test_realtime_guide.py, test_purge_candidate.py |
| "Ctrl-R は M031 まで使わない（登録のプロンプトを IBus にまだ出さない）" | feature | verified | engine.rs:252-261 aux text built only from purge_prompt and guide; no registration prompt in ibus-sekka/src |
| Preedit carries an underline attribute | feature | verified | ibus-sekka/src/ibus_text.rs:18,41-44; e2e-ibus/test_preedit_underline.py |
| M029 records (入れる前の設定, SC4-2 re-run 2026-12-20 8230e7a 合, removal result) filled | status | verified | ibus-sekka/docs/manual-check.md:115-118,202-216; gh api issues/comments/7884548615 -> PR #62 comment "手確認の記録（M029 ...）" |
| M030 record and PR comment URL #63 issuecomment-7886785440, also on the milestone PR | status | verified | manual-check.md:218-235; gh api issues/comments/7886785440 -> PR #63 (draft, head wip/m030-ci) "M030 の手確認の記録"; gh pr view 64 comments include the same record |

## Doc: libsekka/.github/release-notes.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| Packages for Ubuntu 26.04, Fedora 44, Fedora 45 | integration | verified | libsekka/.github/workflows/release.yml:39,82 |
| "build from source as described in docs/build.md ... flake ... as described in docs/install.md" | structure | verified | libsekka/.github/release-notes.md:37; libsekka/docs/build.en.md and docs/install.en.md exist |

## Doc: libsekka/README.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| English version keeps the same content as README.md | structure | verified | headings 5/5, table rows 9/9 |
| "FORMAT_VERSION = 2" | structure | verified | libsekka/src/dictionary/dict_format.rs:68 |
| "SKK-JISYO.L 全体で 175,789 キー / 約 36.6 MB" | feature | verified | git diff ed0b3af f495727 -- libsekka fcitx5-sekka/cmake is empty (format, tool and pinned sha256 c791f578... unchanged); measured at ed0b3af in sidecar: headwords 175789, 36597042 bytes (.project/archive/030-ibus-candidates-and-editing/research/DOCS-AUDIT.md) |
| Four-stage search with Jaro-Winkler threshold 0.94, SymSpell | feature | verified | libsekka/src/fuzzy.rs:13,29-31; libsekka/src/symspell.rs |
| User dictionary on sled | config | verified | libsekka/Cargo.toml:22 |
| Ported files carry Kiyoka Nishiyama notices (kana_romaji, fuzzy, roman_index, symspell, candidate, conversion) | structure | verified | grep -l 'Kiyoka Nishiyama' libsekka/src/*.rs -> exactly those six |
| docs/sekka.svg and docs list | structure | verified | ls libsekka/docs |

## Doc: libsekka/README.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "FORMAT_VERSION = 2" | structure | verified | libsekka/src/dictionary/dict_format.rs:68 |
| "SKK-JISYO.L 全体で 175,789 キー / 約 36.6 MB" | feature | verified | as README.en.md row: libsekka and FetchSkkJisyo.cmake unchanged since the ed0b3af sidecar measurement (175789 / 36597042 bytes) |
| Four-stage search with Jaro-Winkler threshold 0.94, SymSpell | feature | verified | libsekka/src/fuzzy.rs:13,29-31 |
| User dictionary on sled | config | verified | libsekka/Cargo.toml:22 |
| Ported files carry Kiyoka Nishiyama notices | structure | verified | grep -l 'Kiyoka Nishiyama' libsekka/src/*.rs -> six files |
| docs/sekka.svg and docs list | structure | verified | ls libsekka/docs |

## Doc: libsekka/docs/build.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| English version keeps the same content as build.md | structure | verified | headings 3/3, code fences 8/8 |
| cargo build --release --bin sekka-dict-tool; convert ... --output master-dict.db produces 0444 | command | verified | sidecar build -> Finished release; libsekka/bin/sekka-dict-tool.rs:330-340 set_permissions 0o444 |
| Encoding auto-detect UTF-8 then EUC-JP; dump subcommand | command | verified | sidecar `target/release/sekka-dict-tool` usage prints convert with --encoding auto, utf-8 or euc-jp and dump; sekka-dict-tool.rs:12-18 |

## Doc: libsekka/docs/build.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| cargo build --release --bin sekka-dict-tool; convert ... --output master-dict.db produces 0444 | command | verified | sidecar build -> Finished release; sekka-dict-tool.rs:330-340 |
| Encoding auto-detect; dump subcommand | command | verified | sidecar usage output lists convert/--encoding and dump |

## Doc: libsekka/docs/c-abi.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| English version keeps the same content as c-abi.md | structure | verified | headings 6/6 |
| Every documented sekka_* function exists (doc says it covers mainly the functions added for key judgement, settings, paging, preedit state) | structure | verified | comm of names in c-abi.md vs `extern "C" fn sekka_*` in libsekka/src/capi.rs: no documented name missing from code |
| Header include/sekka/sekka.h and pkg-config sekka | config | verified | libsekka/Cargo.toml capi metadata (header name sekka) |

## Doc: libsekka/docs/c-abi.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| Every documented sekka_* function exists | structure | verified | comm of c-abi.md names vs capi.rs exports: none missing |
| Header include/sekka/sekka.h and pkg-config sekka | config | verified | libsekka/Cargo.toml capi metadata |

## Doc: libsekka/docs/install.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| English version keeps the same content as install.md | structure | verified | headings 6/6, table rows 5/5, code fences 14/14 |
| flake packages.x86_64-linux.default gives libsekka.so.0.19, sekka.pc, sekka.h, sekka-dict-tool | config | verified | libsekka/flake.nix:74; libsekka/Cargo.toml:3 version 0.19.0 |
| Packages for Ubuntu 26.04/Fedora 44/45 only | integration | verified | libsekka/.github/workflows/release.yml:39 |

## Doc: libsekka/docs/install.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| flake packages.x86_64-linux.default gives libsekka.so.0.19, sekka.pc, sekka.h, sekka-dict-tool | config | verified | libsekka/flake.nix:74; libsekka/Cargo.toml:3 |
| Packages for Ubuntu 26.04/Fedora 44/45 only | integration | verified | libsekka/.github/workflows/release.yml:39 |

## Doc: libsekka/docs/upgrade.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| English version keeps the same content as upgrade.md | structure | verified | headings 2/2 |
| 0.4.0 user dictionaries migrate automatically once on open | feature | verified | libsekka/src/dictionary/user_dict.rs:30-63 |
| wi/we now give うぃ/うぇ | feature | verified | libsekka/src/romaji.rs:406-409 |

## Doc: libsekka/docs/upgrade.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| 0.4.0 user dictionaries migrate automatically once on open | feature | verified | libsekka/src/dictionary/user_dict.rs:30-63 |
| wi/we now give うぃ/うぇ | feature | verified | libsekka/src/romaji.rs:406-409 |

## Doc: windows-sekka/.github/release-notes.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| setup.exe installs x64 TIP, server, settings, dictionary, licenses in Program Files\Sekka and x86 TIP in Program Files (x86)\Sekka | structure | verified | windows-sekka/installer/sekka.iss:7,43,72-73 |
| Dictionary commit pinned in installer/master-dict.sh | config | verified | windows-sekka/installer/master-dict.sh exists |

## Doc: windows-sekka/README.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| English version keeps the same content as README.md | structure | verified | headings 4/4 |
| setup.exe puts LICENSE and DICTIONARY in C:\Program Files\Sekka; assets/sekka.svg | structure | verified | windows-sekka/installer/sekka.iss:72-73; windows-sekka/assets/sekka.svg, DICTIONARY exist |

## Doc: windows-sekka/README.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| setup.exe puts LICENSE and DICTIONARY in C:\Program Files\Sekka; assets/sekka.svg | structure | verified | windows-sekka/installer/sekka.iss:72-73; assets/sekka.svg, DICTIONARY exist |

## Doc: windows-sekka/docs/install.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| English version keeps the same content as install.md | structure | verified | headings 6/6 |
| Installs to Program Files, HKLM Run for server, Start menu Sekka の設定 | structure | verified | windows-sekka/installer/sekka.iss:43,78,82 |
| Connection-failure popup text | feature | verified | windows-sekka/tip/src/client.rs:53-54 SERVER_DOWN_NOTICE |
| User data in %APPDATA%\Sekka kept on uninstall | config | verified | windows-sekka/config/src/lib.rs:7,28-35; sekka.iss has no %APPDATA% delete |

## Doc: windows-sekka/docs/install.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| Installs to Program Files, HKLM Run for server, Start menu Sekka の設定 | structure | verified | windows-sekka/installer/sekka.iss:43,78,82 |
| 「Sekka: 辞書サーバにつながりません（英字をそのまま入力しています）」 popup | feature | verified | windows-sekka/docs/install.md:45; tip/src/client.rs:53-54 |
| User data in %APPDATA%\Sekka kept on uninstall | config | verified | windows-sekka/config/src/lib.rs:7,28-35 |

## Doc: windows-sekka/docs/manual-check.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| Preparation sections and tables M023-M028; setup.exe and CI artifacts windows-sekka-setup/-x64/-x86 from the monorepo CI run | structure | verified | windows-sekka/docs/manual-check.md:49-78; .github/workflows/ci.yml windows-sekka job uploads artifacts; installer/sekka.iss |
| A7: TSF host --perf stage gated | status | verified | .github/workflows/ci.yml:413-469 windows-sekka-tsf |

The blank record columns SEL-1..SEL-5, ICON-1..ICON-4 and 前提の記録 A1-A6/A8/A9 are not re-raised: the user ruled accept-drift on them (queue 10-12, "今後の監査でも出さない") in .project/archive/030-ibus-candidates-and-editing/research/DOCS-AUDIT.md.

## Doc: windows-sekka/docs/settings.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| English version keeps the same content as settings.md | structure | verified | headings 17/17, table rows 18/18, code fences 4/4 |
| Eight settings with fcitx5-sekka names in %APPDATA%\Sekka\config.json | config | verified | windows-sekka/config/src/lib.rs:7,28 |
| Dialog and server result/notice strings | feature | verified | grep 保存しました/16個まで/既定値を使っています/前の辞書のまま -> config/src/lib.rs, server/src/owner.rs, settings/src/{dialog,form,reload}.rs |
| Server flags --master-dict, --user-dict, --settings | command | verified | windows-sekka/server/src/cli.rs:27,84-86 |
| "When Sekka is installed with setup.exe, it opens from 'Sekka の設定' in the Start menu" | integration | verified | windows-sekka/installer/sekka.iss:82 |

## Doc: windows-sekka/docs/settings.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| Eight settings with fcitx5-sekka names in %APPDATA%\Sekka\config.json | config | verified | windows-sekka/config/src/lib.rs:7,28 |
| Dialog and server result/notice strings | feature | verified | config/src/lib.rs, server/src/owner.rs, settings/src/{dialog,form,reload}.rs |
| Server flags --master-dict, --user-dict, --settings | command | verified | windows-sekka/server/src/cli.rs:27,84-86 |
| "setup.exe で入れると、スタートメニューの「Sekka の設定」から開ける" | integration | verified | windows-sekka/installer/sekka.iss:82 |

## Doc: windows-sekka/docs/usage.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| English version keeps the same content as usage.md | structure | verified | headings 7/7, table rows 31/31 |
| Capital-position conversion, candidate window keys, registration, SandS/sticky, hint | feature | verified | windows-sekka/server/tests/candidates.rs, registration.rs, purge.rs; shared libsekka e2e tests |
| User dictionary %APPDATA%\Sekka\user-dict.db shared via one server | config | verified | windows-sekka/config/src/lib.rs; server/tests/sessions.rs |
| "the word has its okurigana and the reading shows the stem with * (感じ（かん*）)" | feature | verified | windows-sekka/docs/usage.en.md:137-138; libsekka/src/context.rs:9071 |

## Doc: windows-sekka/docs/usage.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| Capital-position conversion, candidate window keys, registration, SandS/sticky, hint | feature | verified | windows-sekka/server/tests/candidates.rs, registration.rs, purge.rs |
| User dictionary %APPDATA%\Sekka\user-dict.db shared via one server | config | verified | windows-sekka/config/src/lib.rs; server/tests/sessions.rs |
| "送り仮名付きの語は、語に送り仮名を付け、読みを語幹と * で出す（感じ（かん*））" | feature | verified | windows-sekka/docs/usage.md:113; libsekka/src/context.rs:9071 |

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

## Remediation queue

<!-- No non-verified claims at f495727. Numbers 1-16 are retired (rulings in
     .project/archive/030-ibus-candidates-and-editing/research/DOCS-AUDIT.md);
     the next new row takes 17. -->

| # | Doc | Claim | Verdict | Class | Suggested action |
|---|-----|-------|---------|-------|------------------|
