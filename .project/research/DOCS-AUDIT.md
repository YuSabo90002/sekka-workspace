# Docs Audit

<!-- Written by the docs auditor (/gsd-path-docs-audit or /gsd-path-inspect).
     Every verdict carries evidence; a verdict without evidence is a defect. -->

Repo root: /home/yuta/Documents/sekka-fcitx5
Audited: 2026-12-19
Audited HEAD: 01c61ac02b12f07c6db24cb75b5799e27c591f58
Alignment mode: no

## Summary

| Verdict | Count |
|---------|-------|
| verified | 78 |
| stale | 1 |
| aspirational | 0 |
| unverifiable | 2 |
| descriptive docs (no testable claims) | 447 |

Worst drift: `windows-sekka/docs/manual-check.md` の「11. プロトコル版 5 への入れ替え」は版 5 を現在の版として説明しているが、`windows-sekka/protocol/src/lib.rs:45` の `PROTOCOL_VERSION` は 8 である（ほかに大きな食い違いは見つからなかった）。

検証は検証用 worktree（HEAD 01c61ac）での静的な照合と、読み取りだけのコマンド（`tools/bump_version.py --help`、`tools/commitlint.py` の `is_valid_subject` の呼び出し）で行った。e2e・cargo・cmake のビルドとテストは走らせていない（E2E の安全の制約と、最も安い十分な方法の原則による）。挙動の主張（打鍵と結果）は、実装の該当箇所を grep で照合したものに限って `verified` とした。英語版（`*.en.md`）は、日本語版と同じ内容であること（憲章の MUST）を節の数と記載の名前で照合した。

## Doc: CLAUDE.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`SEKKA_PREFIX`（リポジトリ直下の `.sekka-prefix`）と `PKG_CONFIG_PATH` はその shellHook が設定する" | config | verified | flake.nix:58-61 |
| "`tools/`（`tools/mirror.sh`、`bump_version.py`、`commitlint.py`）" | structure | verified | `ls tools` → bump_version.py commitlint.py make_icon.py mirror.sh tests |
| "`python3 tools/bump_version.py libsekka <X.Y.Z>` / `fcitx5-sekka` / `windows-sekka`" | command | verified | `python3 -B tools/bump_version.py --help` → `{libsekka,fcitx5-sekka,windows-sekka}`、「コミット・push・タグはしない」 |
| "件名 `T###:`（`T` に数字ちょうど3桁）・`plan:`・`ship:`・`integrate:`・`roadmap:`・`attest:` も通る。判定は `tools/commitlint.py` の1か所" | config | verified | `commitlint.is_valid_subject`: `T123:`→True、`T12:`/`T1234:`→False、plan/ship/integrate/roadmap/attest/build→True、`foo:`→False |
| "ルート CI の commitlint ジョブが呼ぶ" | integration | verified | .github/workflows/ci.yml:72 `commitlint:` |
| "E2E は `e2e/conftest.py` の隔離ハーネス（…`DISPLAY`・`WAYLAND_DISPLAY` は unset）" | feature | verified | e2e/conftest.py:81 `_DISPLAY_VARS = ("WAYLAND_DISPLAY", "DISPLAY")`、:139 |
| "`(cd libsekka && cargo clippy --all-targets -- -D warnings)` などのコマンド" | command | verified | ci.yml:23-29 が libsekka で同じ fmt・clippy・build・test を回す（手元では未実行） |

## Doc: .specify/memory/constitution.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`unsafe`ブロックはC ABI境界（`capi.rs`）に限定…唯一の例外は…`immutable_dict.rs`の`Mmap::map`…`// SAFETY:`" | structure | verified | `grep -rln unsafe libsekka/src libsekka/bin` → capi.rs・immutable_dict.rs・dict_format.rs（dict_format.rs:51,507 は「unsafe を含まない」という doc コメントのみ）。immutable_dict.rs:51 SAFETY、:72 `unsafe { Mmap::map(&file) }` |
| "品質ゲート: libsekka `cargo fmt --check`・`cargo clippy` 警告ゼロ・`cargo build --release`・`cargo test`" | integration | verified | ci.yml:23,25,27,29 |
| "fcitx5-sekka: GoogleTest 全通過・`e2e/` で全通過" | integration | verified | ci.yml:30-70（ctest）、:103-120 `e2e:` ジョブ |
| "windows-sekka: `windows-latest` で…辞書サーバの統合テスト（パイプで打鍵表、AppContainer からの接続）" | integration | verified | ci.yml:209-232 `windows-sekka:` windows-latest、:214・:340 AppContainer |
| "libsekka の Windows 行: `windows-latest` で fmt・clippy・build・test" | integration | verified | ci.yml:186-207 `libsekka-windows:` |
| "`e2e/test_rss_budget.py`（VmRSSを`[RSS]`の行に出す）" | structure | verified | e2e/test_rss_budget.py:16,102 |
| "fcitx5-sekka側は`pkg_check_modules()`でlibsekkaを検出" | integration | verified | fcitx5-sekka/CMakeLists.txt:29 |
| "TIPのCOMのメソッドは、パニックを捕捉して失敗のHRESULTに変えなければならない" | feature | unverifiable | `grep catch_unwind windows-sekka/tip/src/*.rs` は2件。全 COM メソッドが包まれているかは grep では判定できない（メソッドと包みのヘルパの対応を読むレビューか Windows CI のテストが要る） |
| "メモリ使用量は…45MBを超えてはならない（2026-11-25の実測は差40.5〜40.8MB）" | status | unverifiable | 値は e2e/test_rss_budget.py の記録専用の出力に依る。E2E を走らせない制約のため再測定していない |

## Doc: PUBLISHING.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`tools/mirror.sh <name> [--messages <dir>] [--push]`（引数の順は問わない）" | command | verified | tools/mirror.sh:4 `(options in any order)`、:28 |
| "`python3 tools/bump_version.py fcitx5-sekka 0.14.0 --libsekka 0.14.0`" | command | verified | `bump_version.py --help` のサブコマンド、tools/bump_version.py:351 |

## Doc: libsekka/README.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "不変マスター辞書フォーマット…（`FORMAT_VERSION = 2`）" | structure | verified | libsekka/src/dictionary/dict_format.rs:68 |
| "ユーザー辞書: sled バックエンド" | integration | verified | libsekka/Cargo.toml:22 `sled = "0.34"` |
| "該当ファイルには SPDX ヘッダで Kiyoka Nishiyama の著作権表示" | structure | verified | libsekka/src/kana_romaji.rs:1-3 |
| "ドキュメント: install・build・c-abi・upgrade" | structure | verified | `ls libsekka/docs` → build/c-abi/install/upgrade（.md と .en.md） |

## Doc: libsekka/README.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| 日本語版 README.md と同じ内容 | structure | verified | 同じ節立てと文書リンク。README.md の照合がそのまま当てはまる |

## Doc: libsekka/docs/build.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`./target/release/sekka-dict-tool convert SKK-JISYO.L --output master-dict.db`" | command | verified | libsekka/Cargo.toml:17-19 `[[bin]] sekka-dict-tool`、bin/sekka-dict-tool.rs:381 `"convert"` |
| "生成物は 0444（読み取り専用）になる" | feature | verified | bin/sekka-dict-tool.rs:340 `from_mode(0o444)` |
| "ユーザー辞書の中身を確認するには `dump` を使う" | command | verified | bin/sekka-dict-tool.rs:449 `"dump"` |

## Doc: libsekka/docs/build.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| 日本語版 build.md と同じ内容 | structure | verified | 同じコマンド（`convert`・`dump`・`cargo cinstall`） |

## Doc: libsekka/docs/c-abi.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| 記載の関数（キーの判定・キーの設定・ページの8関数・`sekka_context_get_preedit_state`）が存在する | structure | verified | `grep -o 'fn sekka_[a-z_0-9]*' libsekka/src/capi.rs` の一覧に全てある |
| "`SEKKA_KEY_PASS`（0）・`SEKKA_KEY_EAT`（1）・`SEKKA_KEY_COMMIT_AND_FORWARD`（2）" | config | verified | libsekka/src/capi.rs:2566,2568,2571 |
| "`SEKKA_PREEDIT_EMPTY`（0）・`INPUT`（1）・`CONVERTED`（2）" | config | verified | libsekka/src/capi.rs:2843,2846,2849 |
| "既定の `asdfjkl` で 7" | config | verified | libsekka/src/key_options.rs:55 |
| "新しいコンテキストは Ctrl+j だけ" | config | verified | libsekka/src/capi.rs:889,2573 |

## Doc: libsekka/docs/c-abi.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| 日本語版 c-abi.md と同じ内容 | structure | verified | `##`・`###` の数が一致（1・4） |

## Doc: libsekka/docs/install.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "flake の `packages.x86_64-linux.default`…x86_64-linux 以外には出力が無い" | config | verified | libsekka/flake.nix:14 `system = "x86_64-linux";` |
| "`lib/libsekka.so.0.19`" | structure | verified | libsekka/Cargo.toml:3 `version = "0.19.0"` |
| "この flake は `nixConfig` を持たない" | config | verified | `grep nixConfig libsekka/flake.nix` → 該当なし |
| "CI は…Cachix の公開キャッシュ `sekka` に載せている" | integration | verified | libsekka/.github/workflows/nix.yml:4,28 |
| "Ubuntu 26.04 LTS・Fedora 44・Fedora 45 のパッケージと `SHA256SUMS`" | integration | verified | libsekka/.github/workflows/release.yml:39,71-86 |

## Doc: libsekka/docs/install.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| 日本語版 install.md と同じ内容 | structure | verified | 同じディストリの表とコマンド |

## Doc: libsekka/docs/upgrade.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "0.4.0 以前のユーザー辞書は…新形式へ移行される" | feature | verified | libsekka/examples/make-legacy-user-dict.rs（旧形式の生成器）と libsekka/src/dictionary/user_dict.rs |

## Doc: libsekka/docs/upgrade.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| 日本語版 upgrade.md と同じ内容 | structure | verified | 同じ節と `cp -a` のコマンド |

## Doc: libsekka/.github/release-notes.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "Ubuntu 26.04 LTS / Fedora 44 / Fedora 45 の x86_64 パッケージ、`SHA256SUMS`" | integration | verified | libsekka/.github/workflows/release.yml:39,74 |

## Doc: fcitx5-sekka/README.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "コミットは `cmake/FetchSkkJisyo.cmake` で固定" | structure | verified | `ls fcitx5-sekka/cmake` → FetchSkkJisyo.cmake |
| "Nix では `share/doc/fcitx5-sekka/DICTIONARY`、.deb・.rpm では `/usr/share/doc/fcitx5-sekka/LICENSE.dictionary`" | structure | verified | fcitx5-sekka/flake.nix:39、packaging/build-packages.sh:190-191 |

## Doc: fcitx5-sekka/README.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| 日本語版 README.md と同じ内容 | structure | verified | 同じ文書リンクとライセンスの段落 |

## Doc: fcitx5-sekka/docs/build.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "fcitx5 5.1.13 以降" | config | verified | fcitx5-sekka/CMakeLists.txt:17 |
| "CMake 3.13 以降、C++20 コンパイラ" | config | verified | CMakeLists.txt:1,4 |
| "libsekka（pkg-config の `sekka`）" | integration | verified | CMakeLists.txt:29 |

## Doc: fcitx5-sekka/docs/build.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| 日本語版 build.md と同じ内容 | structure | verified | 同じ依存の一覧とコマンド |

## Doc: fcitx5-sekka/docs/dictionary.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "既定では辞書を生成しない。`-DSEKKA_BUILD_DICT=ON` を明示したときだけ" | config | verified | CMakeLists.txt:57 `option(SEKKA_BUILD_DICT ... OFF)` |
| "`-DSEKKA_DICT_TOOL=/path/to/sekka-dict-tool`" | config | verified | CMakeLists.txt:68-92 |

## Doc: fcitx5-sekka/docs/dictionary.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| 日本語版 dictionary.md と同じ内容 | structure | verified | 同じオプション名と探索の順 |

## Doc: fcitx5-sekka/docs/install.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "Ubuntu 26.04 LTS・Fedora 44・Fedora 45 の .deb・.rpm" | integration | verified | fcitx5-sekka/.github/workflows/release.yml:41 |
| "fcitx5-sekka のパッケージは libsekka のパッケージに依存する" | integration | verified | fcitx5-sekka/packaging/build-packages.sh:12-14 |

## Doc: fcitx5-sekka/docs/install.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| 日本語版 install.md と同じ内容 | structure | verified | 同じ表とコマンド |

## Doc: fcitx5-sekka/docs/settings.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "変換キー `Control+j`・SandS OFF・`StickyShiftKey` 空・`HintKey` `semicolon`" | config | verified | fcitx5-sekka/src/sekkaconfig.h:59-61,64,68-69,75-76 |
| "`SelectionKeys` `asdfjkl`、正しくなければ `asdfjkl` を使い通知" | config | verified | sekkaconfig.h:25、src/sekka.h:198-202,436-441 |
| "`CandidateLayout` `Vertical`、`Horizontal` も選べる" | config | verified | sekkaconfig.h:95、src/sekkacandidatelist.h:70 |

## Doc: fcitx5-sekka/docs/settings.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| 日本語版 settings.md と同じ内容 | structure | verified | 同じ項目名と既定値 |

## Doc: fcitx5-sekka/docs/usage.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`KAnji` + Ctrl-J → 漢字（`Kanji` と同じ）" | feature | verified | libsekka/src/conversion.rs:54,80 |
| 記号の表（`z,`→‥・`z.`→…・`z[`→『・`zh`→←・`zn`→ー・`z*`→※・`c0`→⑩） | feature | verified | libsekka/src/romaji.rs:634-663 |
| "Ctrl-R で単語登録・Ctrl-X で辞書の項目を消す" | feature | verified | libsekka/src/context.rs:504,533-538 |

## Doc: fcitx5-sekka/docs/usage.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| 日本語版 usage.md と同じ内容 | structure | verified | `##`・`###` の数が一致（1・4） |

## Doc: fcitx5-sekka/.github/release-notes.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| Ubuntu 26.04・Fedora 44・45 のパッケージ | integration | verified | fcitx5-sekka/.github/workflows/release.yml:41 |

## Doc: windows-sekka/README.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "インストーラ `sekka-<版>-setup.exe`" | structure | verified | windows-sekka/installer/sekka.iss:50 `OutputBaseFilename=sekka-{#AppVersion}-setup` |
| "コミットは `installer/master-dict.sh` で固定" | structure | verified | `ls windows-sekka/installer` → master-dict.sh |
| "setup.exe は `LICENSE` と `DICTIONARY` を `C:\Program Files\Sekka` に入れる" | feature | verified | sekka.iss:43 `{commonpf64}\Sekka`、:72-73 |

## Doc: windows-sekka/README.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| 日本語版 README.md と同じ内容 | structure | verified | 同じ文書リンクとライセンスの段落 |

## Doc: windows-sekka/docs/install.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`sekka-<版>-setup.exe`（`v0.1.0` なら `sekka-0.1.0-setup.exe`）" | structure | verified | sekka.iss:50。例は条件付き（現在の版は windows-sekka/Cargo.toml:6 `0.6.0`） |
| "x86 の TIP は `Program Files (x86)\Sekka`" | feature | verified | sekka.iss:74 `{commonpf32}\Sekka` |

## Doc: windows-sekka/docs/install.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| 日本語版 install.md と同じ内容 | structure | verified | `###` の数が一致（2）、同じ例（install.en.md:13,19） |

## Doc: windows-sekka/docs/settings.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "設定ファイル `%APPDATA%\Sekka\config.json`" | config | verified | windows-sekka/config/src/lib.rs:7,28,36 |
| "変換キー既定 `["Control+j"]`" | config | verified | config/src/lib.rs:98 |
| "スタートメニューの「Sekka の設定」" | feature | verified | sekka.iss:82 |

## Doc: windows-sekka/docs/settings.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| 日本語版 settings.md と同じ内容 | structure | verified | `##`・`###` の数が一致（4・9） |

## Doc: windows-sekka/docs/usage.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| 操作（大文字の位置・記号・Ctrl-R・Ctrl-X）は libsekka の実装に従う | integration | verified | windows-sekka/server は libsekka を rlib でリンクする。操作は libsekka/src/romaji.rs:634-663・context.rs:504,533 |

## Doc: windows-sekka/docs/usage.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| 日本語版 usage.md と同じ内容 | structure | verified | `##` の数が一致（1） |

## Doc: windows-sekka/docs/manual-check.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "11. プロトコル版 5 への入れ替え…版 5 のサーバは版 4 以前の TIP を断り" | status | stale | manual-check.md:370-382 は版 5 を前提に書くが、windows-sekka/protocol/src/lib.rs:45 は `PROTOCOL_VERSION: u32 = 8` |
| "9. IMM32 の診断アプリ" | structure | verified | windows-sekka/imm-probe/Cargo.toml:2 `sekka-imm-probe` |

## Doc: windows-sekka/.github/release-notes.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "x64 TIP…in `Program Files\Sekka`, and the x86 TIP in `Program Files (x86)\Sekka`" | feature | verified | sekka.iss:43,68-74 |
| "Other architectures (including Arm64) are not supported" | config | verified | sekka.iss:47 `ArchitecturesAllowed=x64compatible` |

## Descriptive docs

次の3つは、インストールした依存である GSD Path のパイプラインの規則で、この製品の主張ではない（スコープの境界）: `.claude/CLAUDE.md`・`AGENTS.md`・`WORKFLOW.md`。`.planning/` と `specs/` の下は、CLAUDE.md と憲章が凍結した履歴（書き換えない）と定める GSD Core・spec-kit 時代の記録で、当時の計画・決定・結果を記すものなので、今の製品に対する主張として扱わない。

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
| 1 | accept-drift | 全部推しで(2は(A)) | n/a (accept-drift) |
| 2 | accept-drift | 全部推しで(2は(A)) | n/a (accept-drift) |
| 3 | accept-drift | 全部推しで(2は(A)) | n/a (accept-drift) |

## Remediation queue

| # | Doc | Claim | Verdict | Class | Suggested action |
|---|-----|-------|---------|-------|------------------|
| 1 | windows-sekka/docs/manual-check.md | "11. プロトコル版 5 への入れ替え…版 5 のサーバは版 4 以前の TIP を断り" | stale | NEEDS-USER | M027 の記録として残すか、現在の版（8）の説明に改めるかを決める |
| 2 | .specify/memory/constitution.md | "TIPのCOMのメソッドは、パニックを捕捉して失敗のHRESULTに変えなければならない" | unverifiable | NEEDS-USER | tip の COM メソッドと catch_unwind の包みの対応を読むレビューか、Windows CI のテストで確かめる |
| 3 | .specify/memory/constitution.md | "メモリ使用量は…45MBを超えてはならない（2026-11-25の実測は差40.5〜40.8MB）" | unverifiable | NEEDS-USER | e2e/test_rss_budget.py を隔離ハーネスで走らせ `[RSS]` の行を記録する |
