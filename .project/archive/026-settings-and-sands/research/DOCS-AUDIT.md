# Docs Audit

<!-- Written by the docs auditor (/gsd-path-docs-audit or /gsd-path-inspect).
     Every verdict carries evidence; a verdict without evidence is a defect. -->

Repo root: /home/yuta/Documents/sekka-fcitx5
Audited: 2026-12-11
Audited HEAD: 06c39c3e0ca17d9d744107247870c05b4a1c1427
Alignment mode: no

## Summary

| Verdict | Count |
|---------|-------|
| verified | 97 |
| stale | 6 |
| aspirational | 0 |
| unverifiable | 0 |
| descriptive docs (no testable claims) | 446 |

Worst drift: 憲章（`.specify/memory/constitution.md`）と `CLAUDE.md` が windows-sekka を「x64 の TIP」だけと書き、品質ゲートも「x64 の辞書サーバと TIP をビルド」としているが、M025 で x86（32 ビットのアプリ用）の TIP が入り、CI も i686 の TIP と診断アプリをビルド・clippy している。

コマンドの実行は、すべて割り当ての検証用 sidecar（HEAD 06c39c3）で、`CARGO_TARGET_DIR` を scratchpad に向けて行った。sidecar の作業木は実行の前後で `git status --short` が空。

## Doc: .claude/CLAUDE.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "@../AGENTS.md" | structure | verified | `AGENTS.md` がリポジトリの根にある（`ls` → AGENTS.md） |
| "@../WORKFLOW.md" | structure | verified | `WORKFLOW.md` がリポジトリの根にある（`ls` → WORKFLOW.md） |

## Doc: .specify/memory/constitution.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "windows-sekka/: Rustで実装するWindows版。x64のTSFテキストサービス（TIP）と、利用者ごとに1つの辞書サーバ" | structure | stale | constitution.md:36。M025 で x86 の TIP が入った: `.github/workflows/ci.yml:203,222`（`cargo clippy -p sekka-tip --lib --target i686-pc-windows-msvc`・`cargo build -p sekka-tip --release --target i686-pc-windows-msvc`）、`ci.yml:288` の artifact `windows-sekka-x86`、`windows-sekka/docs/manual-check.md:36-38,79-83` |
| "`windows-latest` で x64 の辞書サーバと TIP をビルド" | integration | stale | constitution.md:321（品質ゲートの表）。CI は x64 に加えて i686 の TIP と `sekka-imm-probe` もビルドする（`ci.yml:222,224`） |
| "メモ帳・Edge・（後のmilestoneの）32ビットのアプリ・ストアアプリでの動作は…手確認の手順書…で確かめなければならない" | status | stale | constitution.md:173。32 ビットのアプリは M025 で済んでいる（`.project/ROADMAP.md:152,157` M025 Status: shipped、`windows-sekka/docs/manual-check.md` の「M025 の確認の表」「M025 の IMM32 の確認の表」が記入済み）。「後のmilestoneの」が古い |
| "`unsafe`ブロックはC ABI境界（`capi.rs`）に限定…唯一の例外は…`immutable_dict.rs`の`Mmap::map`…`// SAFETY:`コメント" | structure | verified | `grep -rln unsafe libsekka/src` → capi.rs・immutable_dict.rs・dict_format.rs（dict_format.rs は「unsafe を持たない」というコメントだけ、:51,:507）。`immutable_dict.rs:63` の `unsafe { Mmap::map(&file) }` の直前に SAFETY の説明 |
| "windows-sekkaの`unsafe`ブロックは…各ブロックの直前に…`// SAFETY:`コメント" | structure | verified | `git ls-files 'windows-sekka/*.rs'` の `unsafe {` 299 か所を走査し、直前 15 行に `SAFETY` が無いものは 0 |
| "辞書サーバはこれだけを呼ぶ（`sekka::capi`の`sekka_*`）" | structure | verified | `grep -rho 'sekka::[a-z_]*' windows-sekka/server/src windows-sekka/tip/src` → `sekka::capi` だけ（4 件） |
| "TIPのCOMのメソッドは、パニックを捕捉して失敗のHRESULTに変えなければならない" | feature | verified | `catch_unwind` が `windows-sekka/tip/src/dll.rs`・`tsf/notice.rs`・`tsf/popup.rs` にある |
| "候補ウィンドウは…owned window、`ITfCandidateListUIElement`の実装…`EVENT_OBJECT_IME_SHOW`／`EVENT_OBJECT_IME_HIDE`／`EVENT_OBJECT_IME_CHANGE`の発行" | feature | verified | `windows-sekka/tip/src/tsf/candidate_ui.rs`・`registration_ui.rs` が `ITfCandidateListUIElement` を実装、`EVENT_OBJECT_IME_*` の参照が tip/src に 7 か所、DPI 宣言の API（`SetProcessDpiAware` 等）の呼び出しは 0 件 |
| "TIPは自前の小さなポップアップ（owned window、`WS_EX_TOOLWINDOW \| WS_EX_TOPMOST \| WS_EX_NOACTIVATE`…）に日本語の1行を約5秒出さなければならない" | feature | verified | `windows-sekka/tip/src/tsf/popup.rs:9,60`（WS_EX_TOOLWINDOW・WS_EX_TOPMOST）、`WS_EX_NOACTIVATE` は popup.rs・notice.rs、`tsf/notice.rs:40` `SHOW_MS: u32 = 5_000`、`protocol/src/lib.rs:206` `notice: Option<String>` |
| "計測するテスト: `e2e/test_rss_budget.py`（VmRSSを`[RSS]`の行に出す…）" | structure | verified | `e2e/test_rss_budget.py:16,102`（`[RSS]` の行に出す） |
| "FFI関数でのパニックは禁止する…`catch_unwind`等でパニックを捕捉し、エラーコードとして返す" | feature | verified | `libsekka/src/capi.rs` に `catch_unwind` が 52 か所 |
| "cbindgen…cargo-c（`cargo cinstall`）…fcitx5-sekka側は`pkg_check_modules()`でlibsekkaを検出" | integration | verified | `libsekka/cbindgen.toml`、`libsekka/Cargo.toml:41-46`（`[package.metadata.capi.*]`）、`fcitx5-sekka/CMakeLists.txt:29` `pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.14.0)` |
| "コンパイラ警告は`-Wall -Wextra -Werror`でエラーとして扱う" | config | verified | `fcitx5-sekka/CMakeLists.txt:33` `add_compile_options(-Wall -Wextra -Werror)` |
| "`Fcitx5CompilerSettings.cmake`等を活用しなければならない" | config | verified | `fcitx5-sekka/CMakeLists.txt:31` の include |
| "品質ゲート: libsekka の fmt・clippy・build --release・test、Windows の `windows-latest` で同じ4つ" | integration | verified | `.github/workflows/ci.yml:23-29`（libsekka）、`ci.yml:154-171`（`libsekka-windows`、windows-latest） |
| "統合テスト: fcitx5-sekka は `e2e/`（隔離した fcitx5 に DBus で接続）で全通過" | integration | verified | `ci.yml` の `e2e (isolated fcitx5)` ジョブ（`bash .github/ci/e2e.sh`）と `ctest --output-on-failure`（ci.yml:70） |
| "windows-sekka: `windows-latest` で辞書サーバの統合テスト（パイプで打鍵表、AppContainer からの接続）" | integration | verified | `windows-sekka/server/tests/appcontainer.rs`・`sessions.rs`・`candidates.rs`、`ci.yml:276` `cargo test --workspace --locked -- --show-output` |
| "TSFを通すテスト用ホストのテストは、`windows-latest`で安定して動くときだけゲートに入れる" | integration | verified | `ci.yml:295-302` `windows-sekka TSF test host (spike, not a gate)`・`continue-on-error: true` |
| "コミット件名 `tools/commitlint.py`（リポジトリ全体）…ルートCIのcommitlintジョブで強制" | integration | verified | `ci.yml:72-83` の commitlint ジョブ。`python3 -B tools/commitlint.py HEAD~3..HEAD` → `130 commit subject(s) checked, all accepted`、rc=0 |
| "`T###:`（`T`に数字ちょうど3桁）・`plan:`・`ship:`・`integrate:`・`roadmap:`・`attest:` を認める" | config | verified | `tools/commitlint.py:36` `PIPELINE_TYPES = ("plan", "ship", "integrate", "roadmap", "attest")`、`:40` `T[0-9]{3}` |
| "E2E…隔離ハーネス…`dbus-run-session`は使わない／`DISPLAY`・`WAYLAND_DISPLAY`は unset" | feature | verified | `e2e/conftest.py:81` `_DISPLAY_VARS = ("WAYLAND_DISPLAY", "DISPLAY")`、:101-103 servicedir を書かない、`dbus-run-session` は :102 のコメント（禁止の理由）だけ |

## Doc: CLAUDE.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`windows-sekka/` \| Rust の Windows 版（x64 の TSF の TIP と辞書サーバ）" | structure | stale | CLAUDE.md:14。M025 で x86 の TIP が入った（`.github/workflows/ci.yml:203,222,288`、`windows-sekka/docs/manual-check.md:36-38`） |
| "`libsekka` を rlib でリンクする…公開ミラーはまだ無く、M028 で立ち上げる予定" | status | verified | `git branch -a` に `pub/libsekka`・`pub/fcitx5-sekka` だけ、`git tag -l 'mirror/*'` → mirror/libsekka・mirror/fcitx5-sekka だけ。`.project/ROADMAP.md:273,278` M028 publish-windows-sekka Status: pending |
| "`SEKKA_PREFIX`（リポジトリ直下の `.sekka-prefix`）と `PKG_CONFIG_PATH` はその shellHook が設定する" | config | verified | `flake.nix:58-61` |
| "(cd libsekka && cargo fmt --check)" | command | verified | sidecar で実行 → `fmt rc=0` |
| "(cd libsekka && cargo test)" | command | verified | sidecar で実行 → 全 test result ok（617 passed ほか）、rc=0 |
| "(cd libsekka && cargo clippy --all-targets -- -D warnings)" | command | verified | `.project/archive/025-word-registration-everywhere/plan/PLAN.md:5` の Project verify に同じコマンドがあり、`ci.yml:25` でも走る（この監査では静的に確認） |
| "cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX=\"$SEKKA_PREFIX\"" | command | verified | `fcitx5-sekka/CMakeLists.txt:42` `option(ENABLE_TEST ...)`、同じ並びが M025 の Project verify（PLAN.md:5）にある |
| "(cd e2e && pytest)" | command | verified | `e2e/pytest.ini` があり、M025 の Project verify（PLAN.md:5）の最後に `(cd e2e && pytest -p no:cacheprovider ...)` |
| "(cd windows-sekka && cargo test --workspace)" | command | verified | sidecar で実行 → 全 test result ok（計 125 passed）、rc=0 |
| "(cd windows-sekka && cargo clippy --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings)" | command | verified | M025 の Project verify（PLAN.md:5）に同じコマンド（`--offline --locked` 付き） |
| "計画の無い期間…直近に出荷した milestone の `.project/archive/<NNN>-<slug>/plan/PLAN.md` の Project verify を参照する" | structure | verified | `git ls-files .project/plan` は空、`.project/archive/025-word-registration-everywhere/plan/PLAN.md:5` に Project verify |
| "python3 tools/bump_version.py libsekka <X.Y.Z>" | command | verified | sidecar で `python3 tools/bump_version.py libsekka 0.0.1` → 「今の版 0.14.0 より新しくない（何も書き換えていない）」rc=1、作業木は変わらない |
| "判定は `tools/commitlint.py` の1か所にあり、ルート CI の commitlint ジョブが呼ぶ" | integration | verified | `ci.yml:82-83` |
| "`tools/mirror.sh --messages <dir>` で渡す（`PUBLISHING.md`）" | command | verified | `tools/mirror.sh:4` `Usage: tools/mirror.sh <prefix> [--messages <dir>] [--push]` |

## Doc: PUBLISHING.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "ローカルブランチ `pub/libsekka`、`pub/fcitx5-sekka` は公開リポジトリの現在の先頭を指す" | structure | verified | `git branch -a` → `pub/fcitx5-sekka`・`pub/libsekka`。`git tag -l 'mirror/*'` → mirror/fcitx5-sekka・mirror/libsekka |
| "`tools/mirror.sh <name> [--messages <dir>] [--push]`（引数の順は問わない）" | command | verified | `tools/mirror.sh:4,35-41` |
| "ファイルが無いコミットは…ASCII 以外の文字が1つでもあれば…0 以外で終わる" | feature | verified | `tools/mirror.sh:15-19`、`tools/tests/test_mirror.py` を含む tools/tests が CI で走る（ci.yml:101） |
| "再生するものが無ければ `nothing new to replay` と出る" | feature | verified | `tools/mirror.sh:134` |
| "`fcitx5-sekka/packaging/build-packages.sh` が `bin/sekka_version.sh --upper-bound` で計算する…deb は `libsekka (>= 0.13.0)`・`libsekka (<< 0.14)`、rpm は…" | config | verified | `fcitx5-sekka/packaging/nfpm.yaml:12-16,38-40,62-64` |
| "libsekka の版を上げる（Cargo.toml・Cargo.lock と windows-sekka/Cargo.lock の sekka の版。マイナー以上が変わるときは SONAME の箇所も）" | feature | verified | `tools/bump_version.py:10-15,41-43,86` |
| "版が `X.Y.Z` の形でない・今と同じかより古いときは、何も書き換えずに理由を出して 0 以外で終わる" | feature | verified | `python3 tools/bump_version.py libsekka 0.0.1` → rc=1、`git status --short` は空 |
| "`--libsekka` で依存を上げると `fcitx5-sekka/flake.lock` を消す" | feature | verified | `fcitx5-sekka/flake.lock` は HEAD に無い。`git log -- fcitx5-sekka/flake.lock` の最新は 6c87ade（T008: 0.14.0 に上げる） |
| "`bin/check_libsekka_tag.sh` は `flake.nix` のタグと `flake.lock` の…が…一致すれば 0 で終わる" | feature | verified | `fcitx5-sekka/bin/check_libsekka_tag.sh` がある、`fcitx5-sekka/flake.nix:5-7`（`libsekka.url = "github:YuSabo90002/libsekka/v0.14.0"`）、CMakeLists.txt:28 `GITHUB_ACTION_BUILD_SEKKA_VERSION=0.14.0` |
| "`release.yml` が…Ubuntu 26.04・Fedora 44・Fedora 45 のコンテナでパッケージを作り…`SHA256SUMS` を添付する。本文は各サブツリーの `.github/release-notes.md`" | integration | verified | `fcitx5-sekka/.github/workflows/release.yml:41,84-99`、`libsekka/.github/workflows/release.yml:39,82` |
| "`nix.yml` がタグのツリーを `nix build` し、結果を Cachix の `sekka` へ push する（`master` への push でも動く）" | integration | verified | `fcitx5-sekka/.github/workflows/nix.yml:5-9,27,34` |
| "`fcitx5-sekka` の CI は `YuSabo90002/libsekka` の `v<version>` タグを参照する" | integration | verified | `fcitx5-sekka/.github/workflows/ci.yml:25-34`（`bin/sekka_version.sh` の版で `YuSabo90002/libsekka` を checkout） |

## Doc: fcitx5-sekka/.github/release-notes.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "Ubuntu 26.04 LTS / Fedora 44 / Fedora 45 の package 名" | integration | verified | `fcitx5-sekka/.github/workflows/release.yml:41` `image: ["ubuntu:26.04", "fedora:44", "fedora:45"]` |
| "Each package depends on the libsekka package…or a later version within the same minor version" | config | verified | `fcitx5-sekka/packaging/nfpm.yaml:38-40,62-64` |
| "Check the downloads against the attached `SHA256SUMS`" | integration | verified | `release.yml:84-99` |
| "The master dictionary (`/usr/share/fcitx5/sekka/master-dict.db`)…`/usr/share/doc/fcitx5-sekka/LICENSE.dictionary`" | structure | verified | `nfpm.yaml:49-50,59-60`、`fcitx5-sekka/packaging/LICENSE.dictionary` |
| "at the commit pinned in `cmake/FetchSkkJisyo.cmake`" | config | verified | `fcitx5-sekka/cmake/FetchSkkJisyo.cmake:30,32` |

## Doc: fcitx5-sekka/README.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "設定項目: 辞書パス・ユーザー辞書パス・変換キー `Control+j`・`SandS` OFF・`StickyShiftKey` 空・`HintKey` `semicolon`・`SelectionKeys` `asdfjkl`／`1234567890`・`CandidateLayout` `Vertical`／`Horizontal`" | config | verified | `fcitx5-sekka/src/sekkaconfig.h:26-37,50-95` |
| "ユーザー辞書パス: 空（`$XDG_DATA_HOME/fcitx5/sekka/user-dict.db`…）" | config | verified | `fcitx5-sekka/src/sekkadictpath.h:38-57`、`sekkaconfig.h:60-65` |
| "0.1.0 の既定値 `/usr/share/fcitx5/sekka/master-dict.db` が設定に残っている場合は、空と同じに扱って探索する" | feature | verified | `fcitx5-sekka/src/sekkaconfig.h:97-125` |
| "fcitx5 5.1.13 以降" | config | verified | `fcitx5-sekka/CMakeLists.txt:17` `find_package(Fcitx5Core 5.1.13 REQUIRED)` |
| "CMake 3.13 以降、C++20 コンパイラ" | config | verified | `fcitx5-sekka/CMakeLists.txt:1,4` |
| "通知（任意）: fcitx5 の notifications アドオン" | integration | verified | `fcitx5-sekka/src/sekka-addon.conf.in.in`（`[Addon/OptionalDependencies] 0=notifications`） |
| "`-DSEKKA_BUILD_DICT=ON` を明示したときだけ…`${FCITX_INSTALL_PKGDATADIR}/sekka/` へ 0444 でインストールする" | config | verified | `fcitx5-sekka/CMakeLists.txt:56,91-112`（`PERMISSIONS OWNER_READ GROUP_READ WORLD_READ`） |
| "`packages.x86_64-linux.default`…`packages.x86_64-linux.fcitx5-with-sekka`" | integration | verified | `fcitx5-sekka/flake.nix:15,108-117` |
| "Nix のパッケージでは `share/doc/fcitx5-sekka/DICTIONARY`" | structure | verified | `fcitx5-sekka/flake.nix:39,85` |
| "この flake は `nixConfig` を持たない" | config | verified | `grep nixConfig fcitx5-sekka/flake.nix` → 0 件 |
| ".deb・.rpm…fcitx5-sekka のパッケージは、それが求める版の libsekka（同じマイナー版の中でそれ以上）のパッケージに依存する" | config | verified | `fcitx5-sekka/packaging/nfpm.yaml:38-40,62-64` |
| "Ctrl-J を押してから30秒の間は…入力パネルの上の行に `[日本語]` の形で出る" | feature | verified | `libsekka/src/context.rs:408` `GUIDE_WINDOW: Duration = Duration::from_secs(30)`、`e2e/test_realtime_guide.py` |
| "ローマ字の `wi` / `we` は 0.5.0 から「うぃ」「うぇ」になる" | feature | verified | `libsekka/src/romaji.rs:359,743` |
| "SandS と sticky shift／ヒントによる候補の絞り込み／接頭辞・接尾辞／`/` の区切り／単語登録のカーソル／Alt の素通し" | feature | verified | `e2e/test_sands_sticky.py`・`test_hint_narrowing.py`・`test_hint_after_conversion.py`・`test_affix_input.py`・`test_slash_separator.py`・`test_registration_cursor.py`・`test_alt_passthrough.py` がある（CI の e2e ジョブで走る） |
| "候補ウィンドウ…既定はキーボードの中段の `a s d f j k l` で、1ページに7件ずつ出る" | feature | verified | `sekkaconfig.h:27,89-90`、`e2e/test_candidate_paging.py` |

## Doc: fcitx5-sekka/README.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "README.en.md は日本語版 README.md と同じ内容（憲章の MUST）" | structure | verified | 見出しの並びが一致（README.md 15 見出し／README.en.md 15 見出し、`grep -n '^#'`）、`Ctrl-[A-Z]` の集合が一致（`diff` の差分なし） |
| "Configuration table: `SandS`・`StickyShiftKey`・`HintKey`・`SelectionKeys`・`CandidateLayout`" | config | verified | `fcitx5-sekka/src/sekkaconfig.h:72-95` |
| "fcitx5 5.1.13 or later" | config | verified | `fcitx5-sekka/CMakeLists.txt:17` |

## Doc: libsekka/.github/release-notes.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "Ubuntu 26.04 LTS / Fedora 44 / Fedora 45 の package 名" | integration | verified | `libsekka/.github/workflows/release.yml:39` |
| "shared library, C header, pkg-config file `sekka.pc` and the `sekka-dict-tool` command" | structure | verified | `libsekka/Cargo.toml:14-18,41-46`（lib `sekka`・bin `sekka-dict-tool`・capi header/library） |
| "Check the downloads against the attached `SHA256SUMS`" | integration | verified | `libsekka/.github/workflows/release.yml:71-75,86`（`sha256sum -- *.deb *.rpm > SHA256SUMS` を作り `dist/SHA256SUMS` を添付） |
| "It is licensed under GPL-3.0-or-later" | config | verified | `libsekka/LICENSE`、README.md の「ライセンス」 |

## Doc: libsekka/README.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "4. Jaro-Winkler 類似度 0.94 以上" | feature | verified | `libsekka/src/fuzzy.rs:29-31` |
| "`FORMAT_VERSION = 2`…SKK-JISYO.L 全体で 175,789 キー / 約 36.6 MB" | structure | verified | `libsekka/src/dictionary/dict_format.rs:68`。手元で生成済みの `master-dict.db` が 36,597,042 バイト（`stat` → `/tmp/pytest-of-yuta/pytest-66/full-dict0/master-dict.db`、0444） |
| "ユーザー辞書: sled バックエンド" | structure | verified | `libsekka/Cargo.toml:22` `sled = "0.34"` |
| "C ABI の関数（`sekka_context_set_trigger_keys` ほか、キーの判定・キーの設定・候補のページ・プリエディットの状態）" | integration | verified | README の 29 個の関数名それぞれが `libsekka/src/capi.rs` に `fn <name>(` で1件ずつある（grep -c） |
| "`count` は組の数（0〜16…）" | config | verified | `libsekka/src/capi.rs:2192` `MAX_TRIGGER_KEYS: usize = 16`、:2255 |
| "`SEKKA_KEY_PASS`（0）・`SEKKA_KEY_EAT`（1）・`SEKKA_KEY_COMMIT_AND_FORWARD`（2）" | config | verified | `libsekka/src/capi.rs:2181,2183,2186` |
| "`SEKKA_PREEDIT_EMPTY`（0）・`SEKKA_PREEDIT_INPUT`（1）・`SEKKA_PREEDIT_CONVERTED`（2）" | config | verified | `libsekka/src/capi.rs:2457,2460,2463` |
| "`packages.x86_64-linux.default` が libsekka を出す（`lib/libsekka.so.0.14`…）" | structure | verified | `libsekka/flake.nix:74`、`libsekka/Cargo.toml:3` `version = "0.14.0"`（cargo-c の SONAME 規則 0.<minor>、`tools/bump_version.py:86`） |
| "cargo build --release / cargo test" | command | verified | sidecar で `cargo test` を実行 → rc=0（617 passed ほか） |
| "./target/release/sekka-dict-tool convert SKK-JISYO.L --output master-dict.db" | command | verified | `libsekka/bin/sekka-dict-tool.rs:12,34,381` |
| "ユーザー辞書の中身を確認するには `dump` を使う" | command | verified | `libsekka/bin/sekka-dict-tool.rs:449` |
| "移植した部分…該当ファイルには SPDX ヘッダで Kiyoka Nishiyama の著作権表示" | structure | verified | `kana_romaji.rs`・`fuzzy.rs`・`roman_index.rs`・`symspell.rs`・`candidate.rs`・`conversion.rs` の先頭5行に `Kiyoka` が各1件 |

## Doc: libsekka/README.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "README.en.md は日本語版 README.md と同じ内容（憲章の MUST）" | structure | verified | 見出しの並びが一致（各 17 見出し、`grep -n '^#'`）、`sekka_[a-z_]*` の集合が一致（`diff` の差分なし） |
| "`FORMAT_VERSION = 2`" | structure | verified | `libsekka/src/dictionary/dict_format.rs:68` |
| "C ABI functions (`sekka_context_query_key`, `sekka_context_get_preedit_state`, …)" | integration | verified | `libsekka/src/capi.rs` に各 `fn` がある（README.md の行と同じ grep） |

## Doc: windows-sekka/docs/manual-check.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "artifact `windows-sekka-x64`…`windows-sekka-x86`…`sekka-imm-probe.exe`" | integration | verified | `.github/workflows/ci.yml:280,288`、`windows-sekka/imm-probe` |
| "`windows-sekka (Rust, Windows)` ジョブ" | integration | verified | `.github/workflows/ci.yml:174` |
| "CI の `windows-sekka` ジョブが、`VCRUNTIME*` や `api-ms-win-crt-*` を import していたら落ちる" | integration | verified | `.github/workflows/ci.yml:229-236` |
| "M024 でパイプのプロトコルが版 2 になり、M025 で版 3 になった" | config | verified | `windows-sekka/protocol/src/lib.rs:36` `PROTOCOL_VERSION: u32 = 3` |
| "SKK-JISYO.L を…固定コミット…`14a1df7e…`…SHA256 `c791f578…`" | config | verified | `fcitx5-sekka/cmake/FetchSkkJisyo.cmake:30,32`、`fcitx5-sekka/flake.nix:32-36` |
| "`cmake --build build-dict --target sekka-dict` で作ってもよい（`build-dict/master-dict.db` に出る）" | command | verified | `fcitx5-sekka/CMakeLists.txt:91-97`（`add_custom_target(sekka-dict ...)`、出力は `${CMAKE_CURRENT_BINARY_DIR}/master-dict.db`） |
| "サーバは自分と同じフォルダの `master-dict.db` を開き…ユーザー辞書は `%APPDATA%\Sekka\user-dict.db`" | feature | verified | `windows-sekka/server/src/paths.rs:10-25` |
| "x86 の TIP は…`%ProgramW6432%\Sekka\sekka-server.exe`…を起こす" | feature | verified | `windows-sekka/tip/src/launch.rs:31-38` |
| "`HKLM\SOFTWARE\Classes\CLSID\{E33736E7-1F00-45E5-A275-BA13BCDBD607}`" | config | verified | `windows-sekka/tip/src/lib.rs:81` `GUID::from_u128(0xe33736e7_1f00_45e5_a275_ba13bcdbd607)` |
| "「確認の表」（M023）…各行を作者が手で確かめ、末尾の記録欄に結果を書く" | status | stale | manual-check.md の「確認の表」の 24 行（SC2-1〜SC6-3・E2・E7）の合否の列がすべて空、「M023 の記録」（:309-317 付近）の日付・ビルド番号・run の URL もすべて空。M023 は出荷済み（M024・M025 の記録は記入済み） |
| "前提の記録…CI の run と仮想環境での手確認を見た後に作者が書く" | status | stale | 「前提の記録」の表 A1〜A9 の「結果」の列がすべて空（A1・A3・A4 は根拠の列に CI の観測を転記済みだが、結果に書き移されていない。A8 は「M025 の記録」に「出ない」とあるが表は空） |
| "M025 の記録…20行すべて 合…IMM32 の表の7行…11行すべて 合" | status | verified | 「M025 の IMM32 の確認の表」の M025-IMM-1〜7 の合否が「合」、「M025 の記録」の 3回目の run 48785436791（head af18308）。`.project/archive/025-word-registration-everywhere/plan/PLAN.md:42` が同じ記録の書き写しを T010 に割り当てている |

## Descriptive docs

`AGENTS.md` と `WORKFLOW.md` は、このアプリが入れている GSD Path（依存）の運用規則と手順で、Sekka の製品の主張を持たない（範囲の境界）。`.planning/**` と `specs/**` は GSD Core・spec-kit 時代の凍結した履歴（`CLAUDE.md`「書き換えない」、憲章「凍結した履歴として残す」）で、当時の状態の記録であり、今の製品についての主張ではないので、ここに一覧する。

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
| 1 | fix-doc | "承認（問い1〜7・#1〜#6・E1〜E16・N1〜N8 はすべて推奨どおり）"（2026-12-11、define の確認「#1〜#3 fix-doc（推奨）: 憲章 6.2.2 の PATCH 改訂、承認は PR のコメント」への返答） | T010 |
| 2 | fix-doc | "承認（問い1〜7・#1〜#6・E1〜E16・N1〜N8 はすべて推奨どおり）"（2026-12-11、define の確認「#1〜#3 fix-doc（推奨）」への返答。#1 と同じ改訂） | T010 |
| 3 | fix-doc | "承認（問い1〜7・#1〜#6・E1〜E16・N1〜N8 はすべて推奨どおり）"（2026-12-11、define の確認「#1〜#3 fix-doc（推奨）」への返答。#1 と同じ改訂） | T010 |
| 4 | fix-doc | "承認（問い1〜7・#1〜#6・E1〜E16・N1〜N8 はすべて推奨どおり）"（2026-12-11、define の確認「#4 fix-doc（推奨）」への返答） | T010 |
| 5 | accept-drift | "承認（問い1〜7・#1〜#6・E1〜E16・N1〜N8 はすべて推奨どおり）"（2026-12-11、define の確認「#5・#6 accept-drift（推奨）: M025 の #6 と同じく作者の記録として受け入れる」への返答） | n/a (accept-drift) |
| 6 | accept-drift | "承認（問い1〜7・#1〜#6・E1〜E16・N1〜N8 はすべて推奨どおり）"（2026-12-11、define の確認「#5・#6 accept-drift（推奨）」への返答。#5 と同じ主張） | n/a (accept-drift) |

## Remediation queue

| # | Doc | Claim | Verdict | Class | Suggested action |
|---|-----|-------|---------|-------|------------------|
| 1 | .specify/memory/constitution.md | "windows-sekka/: Rustで実装するWindows版。x64のTSFテキストサービス（TIP）と、利用者ごとに1つの辞書サーバ" | stale | NEEDS-USER | 憲章の改訂は全メンテナの全員一致の PR が要る。x86 の TIP（M025）を基本方針・テスト標準・品質ゲートに反映するか利用者が決める |
| 2 | .specify/memory/constitution.md | "`windows-latest` で x64 の辞書サーバと TIP をビルド" | stale | NEEDS-USER | 憲章の改訂は全メンテナの全員一致の PR が要る。x86 の TIP（M025）を基本方針・テスト標準・品質ゲートに反映するか利用者が決める |
| 3 | .specify/memory/constitution.md | "メモ帳・Edge・（後のmilestoneの）32ビットのアプリ・ストアアプリでの動作は…手確認の手順書…で確かめなければならない" | stale | NEEDS-USER | 憲章の改訂は全メンテナの全員一致の PR が要る。x86 の TIP（M025）を基本方針・テスト標準・品質ゲートに反映するか利用者が決める |
| 4 | CLAUDE.md | "`windows-sekka/` \| Rust の Windows 版（x64 の TSF の TIP と辞書サーバ）" | stale | fix-doc | 構成の表の windows-sekka を「x64 と x86 の TSF の TIP と辞書サーバ」に直す |
| 5 | windows-sekka/docs/manual-check.md | "「確認の表」（M023）…各行を作者が手で確かめ、末尾の記録欄に結果を書く" | stale | NEEDS-USER | M023 の手確認の結果と前提 A1〜A9 の結果を記録から書き写すか、未記入のまま残すと明記するかを利用者が決める |
| 6 | windows-sekka/docs/manual-check.md | "前提の記録…CI の run と仮想環境での手確認を見た後に作者が書く" | stale | NEEDS-USER | M023 の手確認の結果と前提 A1〜A9 の結果を記録から書き写すか、未記入のまま残すと明記するかを利用者が決める |
