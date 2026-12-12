# Docs Audit

<!-- Written by the docs auditor (/gsd-path-inspect). Every verdict carries evidence. -->

Repo root: /home/yuta/Documents/sekka-fcitx5
Audited: 2026-12-12
Audited HEAD: ed6ed2c1a6d3a88ae0b8926588b98b47ea1404c7
Alignment mode: no

## Summary

| Verdict | Count |
|---------|-------|
| verified | 72 |
| stale | 3 |
| aspirational | 0 |
| unverifiable | 1 |
| descriptive docs (no testable claims) | 447 |

Worst drift: 憲章（.specify/memory/constitution.md）は Windows の設定（設定ファイルと設定のダイアログ `sekka-settings.exe`）を「後のmilestone」としているが、M026 で実装・出荷済みである。

## Doc: CLAUDE.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`libsekka/` Rust の変換ライブラリ…と C ABI。公開ミラーあり" | structure | verified | libsekka/src/capi.rs が存在; PUBLISHING.md:8 で `YuSabo90002/libsekka` が public |
| "`windows-sekka/` …x64 と x86 の TSF の TIP と辞書サーバ。`libsekka` を rlib でリンクする" | structure | verified | libsekka/Cargo.toml:15 `crate-type = ["cdylib", "staticlib", "rlib"]`; .github/workflows/ci.yml windows-sekka ジョブで `--target i686-pc-windows-msvc` の sekka-tip をビルド（ci.yml:225 付近）; windows-sekka/Cargo.toml members に server・tip |
| "`tools/` …`tools/mirror.sh`…`bump_version.py`…`commitlint.py`" | structure | verified | `ls tools` → bump_version.py・commitlint.py・mirror.sh・tests |
| "`SEKKA_PREFIX`（リポジトリ直下の `.sekka-prefix`）と `PKG_CONFIG_PATH` はその shellHook が設定する" | config | verified | flake.nix:60-61 |
| "`(cd libsekka && cargo clippy --all-targets -- -D warnings)` などの libsekka のコマンド" | command | verified | ci.yml libsekka ジョブ（ci.yml:22-29）が同じ fmt・clippy・build・test を実行（静的照合、重いビルドは走らせていない） |
| "`cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON …` と `ctest --test-dir …`" | command | verified | ci.yml fcitx5-sekka ジョブ（ci.yml:61-70）が `cmake -S . -B build -DENABLE_TEST=ON`・ctest を実行; fcitx5-sekka/test/CMakeLists.txt が存在 |
| "`cargo clippy --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings`" | command | verified | rust-toolchain.toml の `targets = ["x86_64-pc-windows-msvc", "i686-pc-windows-msvc"]`; ci.yml の windows-sekka ジョブも `cargo clippy --workspace --all-targets --locked -- -D warnings` |
| "`python3 tools/bump_version.py libsekka <X.Y.Z>` / `fcitx5-sekka [<X.Y.Z>] [--libsekka <X.Y.Z>] [--date YYYY-MM-DD]`" | command | verified | tools/bump_version.py:7-8 の使い方の docstring と一致 |
| "件名 `T###:`・`plan:`・`ship:`・`integrate:`・`roadmap:`・`attest:` も通る。判定は `tools/commitlint.py` の1か所" | integration | verified | tools/commitlint.py:36 `PIPELINE_TYPES = ("plan", "ship", "integrate", "roadmap", "attest")`; ci.yml:83 commitlint ジョブが呼ぶ |
| "E2E は `e2e/conftest.py` の隔離ハーネス（自前の dbus-daemon…専用の HOME/XDG…）" | config | verified | e2e/conftest.py:1（隔離 dbus-daemon）・44-49（XDG_* の隔離） |

## Doc: PUBLISHING.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "公開しているのは2つのサブディレクトリだけ" | status | verified | .project/ROADMAP.md の M028 publish-windows-sekka が `Status: pending`; windows-sekka 用の公開 workflow は無い |
| "`tools/mirror.sh <name> [--messages <dir>] [--push]`（引数の順は問わない）" | command | verified | tools/mirror.sh:4・29（usage）、:34-38 の引数ループ |
| "元のメッセージに ASCII 以外の文字が1つでもあれば…0 以外で終わる" | feature | verified | tools/mirror.sh:98-99 `LC_ALL=C tr -d '\000-\177'` で non-ASCII を検出; tools/tests/test_mirror.py |
| "再生するものが無ければ `nothing new to replay` と出る" | feature | verified | tools/mirror.sh:134 |
| "`# GITHUB_ACTION_BUILD_SEKKA_VERSION=<版>` …が CMake の `pkg_check_modules` の下限、`fcitx5-sekka/flake.nix` の入力 `libsekka` のタグ" | config | verified | fcitx5-sekka/CMakeLists.txt:28-29（0.14.0 と `sekka>=0.14.0`）; fcitx5-sekka/flake.nix:7 `github:YuSabo90002/libsekka/v0.14.0` |
| "上限は…`bin/sekka_version.sh --upper-bound` で計算する" | feature | verified | fcitx5-sekka/packaging/build-packages.sh:95; fcitx5-sekka/bin/sekka_version.sh:5-9 |
| "`python3 tools/bump_version.py libsekka 0.14.0`（Cargo.toml・Cargo.lock と windows-sekka/Cargo.lock の sekka の版…）" | command | verified | tools/bump_version.py:9-12; windows-sekka/Cargo.lock:269-270 と libsekka/Cargo.toml:3 がともに 0.14.0 |
| "`--libsekka` で依存を上げると `fcitx5-sekka/flake.lock` を消す" | feature | verified | tools/bump_version.py:17-18; HEAD に fcitx5-sekka/flake.lock が無い（`git ls-tree HEAD fcitx5-sekka/`） |
| "`release.yml` が…Ubuntu 26.04・Fedora 44・Fedora 45 のコンテナでパッケージを作り…`SHA256SUMS` を添付する。本文は各サブツリーの `.github/release-notes.md`" | integration | verified | fcitx5-sekka/.github/workflows/release.yml:41・87・95; libsekka/.github/workflows/release.yml:39・74・82 |
| "`nix.yml` がタグのツリーを `nix build` し…Cachix の `sekka` へ push する（`master` への push でも動く）" | integration | verified | libsekka/.github/workflows/nix.yml:7-8・31; fcitx5-sekka/.github/workflows/nix.yml:8-9・37 |
| "`bin/check_libsekka_tag.sh` は `flake.nix` のタグと `flake.lock` の…ref が `v` + `bin/sekka_version.sh` の版と一致すれば 0 で終わる" | command | verified | fcitx5-sekka/bin/check_libsekka_tag.sh:1-27 |
| "`master` は保護されておらず、private のままでは rulesets も使えない" | status | unverifiable | リポジトリの中からは確かめられない。`gh api repos/YuSabo90002/sekka-workspace/branches/master/protection` の結果が要る |

## Doc: .specify/memory/constitution.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "fcitx5-sekka/src/sekka.h / sekka.cpp、test/ GoogleTest" | structure | verified | `ls fcitx5-sekka/src fcitx5-sekka/test` → sekka.h・sekka.cpp・basic_test.cpp ほか |
| "`unsafe`ブロックはC ABI境界（`capi.rs`）に限定…唯一の例外は…`immutable_dict.rs`の`Mmap::map`…`// SAFETY:`コメント" | feature | verified | `grep -rn unsafe libsekka/src` で capi.rs 以外の unsafe ブロックは libsekka/src/dictionary/immutable_dict.rs:63 だけ、直前 :49 に `// SAFETY:` |
| "windows-sekkaの`unsafe`ブロック…各ブロックの直前に…`// SAFETY:`コメント" | feature | verified | windows-sekka 配下の `unsafe {` 335 か所を走査し、直前12行に SAFETY の無いものは 0 |
| "TIPのCOMのメソッドは、パニックを捕捉して失敗のHRESULTに変えなければならない" | feature | verified | windows-sekka/tip/src/dll.rs:53 `catch_unwind(...).unwrap_or_else(\|_\| Err(E_FAIL.into()))`; tsf/*.rs が guard を使う |
| "コンパイラ警告は`-Wall -Wextra -Werror`…`Fcitx5CompilerSettings.cmake`等を活用" | config | verified | fcitx5-sekka/CMakeLists.txt:31・33 |
| "fcitx5-sekka側は`pkg_check_modules()`でlibsekkaを検出" | integration | verified | fcitx5-sekka/CMakeLists.txt:29 |
| "不透明型は`SekkaXxxFfi`の命名規約…`SekkaContextFfi`、`SekkaDictionaryFfi`" | integration | verified | libsekka/src/capi.rs:804・844 |
| "ポップアップ（owned window、`WS_EX_TOOLWINDOW \| WS_EX_TOPMOST \| WS_EX_NOACTIVATE`…）" | feature | verified | windows-sekka/tip/src/tsf/notice.rs:101 |
| "`ITfCandidateListUIElement`の実装…`EVENT_OBJECT_IME_SHOW`／`HIDE`／`CHANGE`の発行" | feature | verified | windows-sekka/tip/src/tsf/candidate_ui.rs:14; windows-sekka/tip/src/tsf/popup.rs:61 |
| "品質ゲート: windows-latest で fmt・clippy・build・test（libsekka と windows-sekka）" | integration | verified | .github/workflows/ci.yml:150-172（libsekka (Rust, Windows)）・:173 以降（windows-sekka、`cargo fmt --all --check`・clippy・x64/x86 build・`cargo test --workspace --locked`） |
| "統合テスト…`e2e/`（隔離した fcitx5 に DBus で接続）で全通過" | integration | verified | .github/workflows/ci.yml:103-120（e2e ジョブ、.github/ci/e2e.sh） |
| "fcitx5-sekkaのclang-format・clang-tidyはCIのゲートではなく" | integration | verified | `grep clang .github/workflows/ci.yml fcitx5-sekka/.github/workflows/ci.yml` → 該当なし |
| "TSFを通すテスト用ホストのテストは、`windows-latest`で安定して動くときだけゲートに入れる" | integration | verified | .github/workflows/ci.yml:298-306 windows-sekka-tsf ジョブは `continue-on-error: true`（spike, not a gate） |
| "計測するテスト: `e2e/test_rss_budget.py`（VmRSSを`[RSS]`の行に出す…）"、基準 `enable_addons=("keyboard","dbus","dbusfrontend")` | config | verified | e2e/test_rss_budget.py:56・102・134 |
| "後のmilestoneで設定exeとインストーラを加える" | structure | stale | 設定 exe は M026 で出荷済み: windows-sekka/settings/Cargo.toml の `[[bin]] name = "sekka-settings"`; .project/ROADMAP.md の M026 settings-and-sands が `Status: shipped`。インストーラだけが M027（pending） |
| "設定は設定ファイルと設定のダイアログで行う（後のmilestone）" | config | stale | windows-sekka/config/src/lib.rs:5-36（`%APPDATA%\Sekka\config.json`）と windows-sekka/settings/src/ が実装済み（M026 shipped）。「後のmilestone」は古い |

## Doc: libsekka/README.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "候補の検索は4段構造…4. Jaro-Winkler 類似度 0.94 以上" | feature | verified | libsekka/src/fuzzy.rs:31 `threshold: 0.94`; libsekka/src/candidate.rs:61 |
| "`FORMAT_VERSION = 2`" | structure | verified | libsekka/src/dictionary/dict_format.rs:68 |
| "キーの判定・キーの設定・候補のページ・プリエディットの状態の各関数（`sekka_context_set_trigger_keys` … `sekka_context_get_preedit_state`）" | integration | verified | 列挙された21関数すべてが libsekka/src/capi.rs に `fn` として存在（grep で欠けは0） |
| "`SEKKA_KEY_COMMIT_AND_FORWARD`（2）・`SEKKA_PREEDIT_CONVERTED`（2）" | integration | verified | libsekka/src/capi.rs:2200; `grep -c SEKKA_PREEDIT_CONVERTED libsekka/src/capi.rs` → 15 |
| "flake の `packages.x86_64-linux.default` が libsekka を出す（`lib/libsekka.so.0.14`…）" | config | verified | libsekka/flake.nix:14 `system = "x86_64-linux"`; libsekka/Cargo.toml:3 version 0.14.0（cargo-c の SONAME 規則で so.0.14） |
| "`sekka-dict-tool convert … --output master-dict.db`…生成物は 0444…`dump`" | command | verified | libsekka/bin/sekka-dict-tool.rs:340（0o444）・381（convert）・449（dump） |
| "移植した部分…該当ファイルには SPDX ヘッダで Kiyoka Nishiyama の著作権表示" | structure | verified | kana_romaji.rs・fuzzy.rs・roman_index.rs・symspell.rs・candidate.rs・conversion.rs の先頭5行にいずれも Kiyoka |
| "Ubuntu 26.04 LTS `libsekka_<版>-1.ubuntu26.04_amd64.deb`、Fedora 44・45 の rpm" | integration | verified | libsekka/packaging/build-packages.sh:14-15; libsekka/.github/workflows/release.yml:39 |
| "変換処理中に外部サーバーへ通信しない" | feature | verified | e2e/test_no_network.py が存在し CI の e2e ジョブで走る（ci.yml:103-120） |

## Doc: libsekka/README.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "English version of README.md（憲章: 同じ内容に保つ）" | status | verified | 見出し数は日英とも17; バッククォートの語と `sekka_*` の集合が日英で完全一致（diff 空）; 最終更新はともに 1a25348 |
| "C ABI function list (`sekka_context_set_trigger_keys` … `sekka_context_get_preedit_state`)" | integration | verified | 同じ21関数が libsekka/src/capi.rs に存在 |

## Doc: fcitx5-sekka/README.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`KAnji` + Ctrl-J → 漢字（Shift を押しすぎたときの救済）" | feature | verified | e2e/test_uppercase_rescue.py が存在し CI の e2e で走る |
| "候補ウィンドウの各候補には…`SelectionKeys` のラベル…既定は `a s d f j k l` で1ページ7件" | feature | verified | fcitx5-sekka/src/sekkaconfig.h:27; e2e/test_candidate_paging.py |
| "設定の既定値（変換キー `Control+j`・SandS OFF・`semicolon`・`asdfjkl`・`Vertical`）" | config | verified | fcitx5-sekka/src/sekkaconfig.h:27・36-37・69・72・84・95 |
| "`packages.x86_64-linux.default`…`packages.x86_64-linux.fcitx5-with-sekka`…`share/doc/fcitx5-sekka/DICTIONARY`" | structure | verified | fcitx5-sekka/flake.nix:85・113 |
| "fcitx5 5.1.13 以降…CMake 3.13 以降、C++20 コンパイラ" | config | verified | fcitx5-sekka/CMakeLists.txt:1・4・8 |
| "`-DSEKKA_BUILD_DICT=ON`…オフライン環境では `-DSEKKA_SKKJISYO_SOURCE=…`" | config | verified | fcitx5-sekka/cmake/FetchSkkJisyo.cmake:4・36-46 |
| ".deb・.rpm では `/usr/share/doc/fcitx5-sekka/LICENSE.dictionary`、辞書は 0444" | integration | verified | fcitx5-sekka/packaging/nfpm.yaml:52・59-60 |
| "SandS と sticky shift・ヒントによる候補の絞り込み" | feature | verified | e2e/test_sands_sticky.py・e2e/test_hint_narrowing.py が存在し CI の e2e で走る |
| "辞書パスの変更は fcitx5 を再起動せずに反映される" | feature | verified | e2e/test_config_dictionary_path.py; fcitx5-sekka/src/sekkadictpath.cpp |

## Doc: fcitx5-sekka/README.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "English version of README.md（憲章: 同じ内容に保つ）" | status | verified | 見出し数は日英とも16; バッククォートの語の集合の差は EN 側の `XDG_DATA_HOME` 1語だけ（JA は `$XDG_DATA_HOME/...` の形で同じ内容）; 最終更新はともに cdf3fc9 |

## Doc: libsekka/.github/release-notes.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "Ubuntu 26.04 LTS / Fedora 44 / Fedora 45 packages, x86_64 only, `SHA256SUMS` attached" | integration | verified | libsekka/.github/workflows/release.yml:39・74・82（body_path がこのファイル）; libsekka/packaging/build-packages.sh:14-15 |

## Doc: fcitx5-sekka/.github/release-notes.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "packages for Ubuntu 26.04 / Fedora 44 / 45 … fcitx5 5.1.13 or later is required" | integration | verified | fcitx5-sekka/.github/workflows/release.yml:41・95; fcitx5-sekka/CMakeLists.txt:8 |
| "installs … `/usr/share/doc/fcitx5-sekka/LICENSE.dictionary`" | integration | verified | fcitx5-sekka/packaging/nfpm.yaml:59-60 |

## Doc: windows-sekka/docs/settings.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "設定ファイル `%APPDATA%\Sekka\config.json`…項目は fcitx5-sekka と同じ8つ" | config | verified | windows-sekka/config/src/lib.rs:7・28・36・165-172 |
| "変換キー既定 `["Control+j"]`、1〜16個、選択キー `asdfjkl`／`1234567890`" | config | verified | windows-sekka/config/src/lib.rs:31・53-54・118 |
| "辞書の既定: `sekka-server.exe` と同じフォルダの `master-dict.db`、`%APPDATA%\Sekka\user-dict.db`" | config | verified | windows-sekka/server/src/paths.rs:10・31 |
| "`--master-dict`・`--user-dict`…`--settings PATH`" | command | verified | windows-sekka/server/src/cli.rs:13-21・40 |
| "結果の行「保存しました。次の打鍵から効きます。」…「このキーは Windows が先に使うので設定できません。…」" | feature | verified | windows-sekka/settings/src/reload.rs:41-46; windows-sekka/settings/src/form.rs:66; windows-sekka/settings/src/capture.rs:81 |
| "知らせ「Sekka: 設定（config.json）の … が正しくないので既定値を使っています」" | feature | verified | windows-sekka/config/src/lib.rs:195・208 |
| "`sekka-settings.exe` は…artifact `windows-sekka-x64` に入っている" | integration | verified | .github/workflows/ci.yml:275・284 |

## Doc: windows-sekka/docs/manual-check.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "artifact `windows-sekka-x64`…`windows-sekka-x86`…`sekka-imm-probe.exe`" | integration | verified | .github/workflows/ci.yml:276-292（x86 は target/i686-pc-windows-msvc/release/sekka_tip.dll・sekka-imm-probe.exe） |
| "M026 でパイプのプロトコルが版 4 になった" | config | verified | windows-sekka/protocol/src/lib.rs:40 `PROTOCOL_VERSION: u32 = 4` |
| "x86 の TIP は…`%ProgramW6432%\Sekka\sekka-server.exe`…を起こす" | feature | verified | windows-sekka/tip/src/launch.rs:31-38 |
| "CI の `windows-sekka` ジョブが、`VCRUNTIME*` や `api-ms-win-crt-*` を import していたら落ちる" | integration | verified | .github/workflows/ci.yml:233-239 |
| "コミットと SHA256 は `FetchSkkJisyo.cmake` の…と同じ値（14a1df7…・c791f578…）" | command | verified | fcitx5-sekka/cmake/FetchSkkJisyo.cmake:30・32 |
| "インストーラ（…スタートメニューの入口を含む）は M027 で足す" | status | verified | .project/ROADMAP.md の M027 installer-and-dictionary が `Status: pending`（予定として正しい） |
| "この手順書の表の各行を作者が手で確かめ、末尾の記録欄に結果を書く（M023 の確認の表・M023 の記録・前提の記録 A1〜A9）" | status | stale | windows-sekka/docs/manual-check.md:336-367 の「確認の表」（M023）の合否・備考が全行空、:658-668「M023 の記録」の各欄が空、:745-756 前提 A1〜A9 の結果欄が空。M023 は shipped（.project/ROADMAP.md）で、M024 の記録（:674）は「M023 と同じ」と参照している |

## Descriptive docs

範囲の理由: `.planning/` と `specs/` は GSD Core・spec-kit 時代の凍結した履歴（CLAUDE.md の構成表「凍結した履歴（書き換えない）」、憲章「基本方針」）で、過去の時点の記録であり現在の製品についての主張ではないので、主張の検査の対象外とする。`AGENTS.md`・`WORKFLOW.md` は導入した GSD Path のパイプラインの内部の規則（依存先の配布物の記述）で、この製品の主張を含まない。`.claude/CLAUDE.md` は2つのファイルを読み込む指示だけである。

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
| 1 | accept-drift | "#1 accept-drift / #2・#3 fix-doc（M027 で憲章 6.2.3） / #4 fix-doc（注記） / Q1 (a) / Q2 (a) / Q3 (a) / Q4 (a) / Q5 (a)"（2026-12-12、define の裁定「#1 accept-drift（推奨）: 無料プランの private リポジトリでブランチ保護が使えない状況は変わらない」への返答） | n/a (accept-drift) |
| 2 | fix-doc | "#1 accept-drift / #2・#3 fix-doc（M027 で憲章 6.2.3） / #4 fix-doc（注記） / Q1 (a) / Q2 (a) / Q3 (a) / Q4 (a) / Q5 (a)"（2026-12-12、define の裁定「#2・#3 fix-doc を M027 で（推奨）: 憲章 PATCH 6.2.3、承認は PR のコメント」への返答） | T008 |
| 3 | fix-doc | "#1 accept-drift / #2・#3 fix-doc（M027 で憲章 6.2.3） / #4 fix-doc（注記） / Q1 (a) / Q2 (a) / Q3 (a) / Q4 (a) / Q5 (a)"（2026-12-12、#2 と同じ改訂） | T008 |
| 4 | fix-doc | "#1 accept-drift / #2・#3 fix-doc（M027 で憲章 6.2.3） / #4 fix-doc（注記） / Q1 (a) / Q2 (a) / Q3 (a) / Q4 (a) / Q5 (a)"（2026-12-12、define の裁定「#4 fix-doc で注記（推奨）: 『M023 の結果は PR #24 のコメントに記録した』と書き足す」への返答） | T008 |

## Remediation queue

| # | Doc | Claim | Verdict | Class | Suggested action |
|---|-----|-------|---------|-------|------------------|
| 1 | PUBLISHING.md | "`master` は保護されておらず、private のままでは rulesets も使えない" | unverifiable | NEEDS-USER | `gh api` で master のブランチ保護・rulesets の状態を確かめ、今も無ければそのまま、あれば文を直す |
| 2 | .specify/memory/constitution.md | "後のmilestoneで設定exeとインストーラを加える" | stale | NEEDS-USER | 憲章の改訂（PATCH、全メンテナの承認の PR）で、設定 exe と設定ファイル・ダイアログは M026 で実装済み、残りはインストーラ（M027）と書き直す |
| 3 | .specify/memory/constitution.md | "設定は設定ファイルと設定のダイアログで行う（後のmilestone）" | stale | NEEDS-USER | 憲章の改訂（PATCH、全メンテナの承認の PR）で、設定 exe と設定ファイル・ダイアログは M026 で実装済み、残りはインストーラ（M027）と書き直す |
| 4 | windows-sekka/docs/manual-check.md | "この手順書の表の各行を作者が手で確かめ、末尾の記録欄に結果を書く（M023 の確認の表・M023 の記録・前提の記録 A1〜A9）" | stale | NEEDS-USER | M023 の手確認の結果（PR #24 などのコメント）を記録欄と表に書き写すか、「M023 の結果は PR に記録」と注記するかを決める |
