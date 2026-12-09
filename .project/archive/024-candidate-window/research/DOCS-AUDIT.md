# Docs Audit

<!-- Written by the docs auditor (/gsd-path-docs-audit or /gsd-path-inspect).
     Every verdict carries evidence; a verdict without evidence is a defect. -->

Repo root: /home/yuta/Documents/sekka-fcitx5
Audited: 2026-12-09
Audited HEAD: c7bb533020cae5bea93c90f9da203b9482d66161
Alignment mode: no

## Summary

| Verdict | Count |
|---------|-------|
| verified | 90 |
| stale | 5 |
| aspirational | 2 |
| unverifiable | 1 |
| descriptive docs (no testable claims) | 446 |

Worst drift: ルートの CLAUDE.md と憲章が windows-sekka を「公開ミラーあり」と書いているが、公開ミラーはまだ無い（`tools/mirror.sh` は libsekka・fcitx5-sekka だけを扱い、公開は ROADMAP の M028 で pending）。

## Doc: .claude/CLAUDE.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "@../AGENTS.md" と "@../WORKFLOW.md" を読み込む | structure | verified | `ls` → リポジトリの根に AGENTS.md・WORKFLOW.md が実在（sidecar の HEAD c7bb533） |

## Doc: .specify/memory/constitution.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`unsafe`ブロックはC ABI境界（`capi.rs`）に限定…唯一の例外は…`immutable_dict.rs`の`Mmap::map`…`// SAFETY:`コメント" | structure | verified | `grep -rln unsafe libsekka/src libsekka/bin` → capi.rs・immutable_dict.rs・dict_format.rs。immutable_dict.rs:63 の `unsafe { Mmap::map(&file) }` の前の :49 に `// SAFETY:`。dict_format.rs:51・:507 は「unsafe を持たない」という doc コメントだけ |
| "libsekkaの`#[cfg(windows)]`のコードは、安全なstdのAPIに限らなければならない" | structure | verified | `#[cfg(windows)]` は libsekka/src/dictionary/user_dict.rs:226・:1735 だけで、user_dict.rs に unsafe は無い（上の grep） |
| "windows-sekkaのTIPのCOMのメソッドは、パニックを捕捉して失敗のHRESULTに変えなければならない" | feature | verified | windows-sekka/tip/src/dll.rs:53 `catch_unwind(AssertUnwindSafe(body)).unwrap_or_else(\|_\| Err(E_FAIL.into()))`、tsf/notice.rs:232 |
| "コンパイラ警告は`-Wall -Wextra -Werror`でエラーとして扱う" | config | verified | fcitx5-sekka/CMakeLists.txt:33 `add_compile_options(-Wall -Wextra -Werror)` |
| "fcitx5のCMakeモジュール（`Fcitx5CompilerSettings.cmake`等）を活用" | config | verified | fcitx5-sekka/CMakeLists.txt:31 `include(.../Fcitx5CompilerSettings.cmake OPTIONAL)` |
| "すべてのFFI関数は`catch_unwind`等でパニックを捕捉" | feature | verified | `grep -c catch_unwind libsekka/src/capi.rs` → 40 |
| "不透明型は`SekkaXxxFfi`の命名規約に従う" | structure | verified | libsekka/src/capi.rs の `pub struct SekkaContextFfi`・`pub struct SekkaDictionaryFfi` |
| "fcitx5-sekka側は`pkg_check_modules()`でlibsekkaを検出" | config | verified | fcitx5-sekka/CMakeLists.txt:29 `pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.13.0)` |
| "C ABIヘッダーの生成にはcbindgen…配布にはcargo-c" | integration | verified | libsekka/cbindgen.toml が実在、libsekka/flake.nix:61 `cargo cinstall` |
| "計測するテスト: `e2e/test_rss_budget.py`（VmRSSを`[RSS]`の行に出す）…基準は`enable_addons=("keyboard","dbus","dbusfrontend")`" | structure | verified | e2e/test_rss_budget.py:56 `BASELINE_ADDONS = ("keyboard", "dbus", "dbusfrontend")`、:102 `[RSS]` の行を出す関数 |
| 品質ゲート libsekka: "`cargo fmt --check`…`cargo clippy` 警告ゼロ…`cargo build --release`…`cargo test`" | integration | verified | .github/workflows/ci.yml:22-28（Check formatting・Clippy・Build・Test） |
| 品質ゲート Windows: "`windows-latest` で `cargo fmt --check`・`cargo clippy` 警告ゼロ・`cargo build --release`・`cargo test`" | integration | verified | .github/workflows/ci.yml:142-162 の `libsekka-windows` ジョブ |
| 品質ゲート windows-sekka: "`windows-latest` で x64 の辞書サーバと TIP をビルド…辞書サーバの統合テスト（パイプで打鍵表、AppContainer からの接続）" | integration | verified | .github/workflows/ci.yml:165-252 の `windows-sekka` ジョブ（fmt・clippy・build・test・artifact）、windows-sekka/server/tests/appcontainer.rs・sessions.rs |
| "TSFを通すテスト用ホストのテストは、`windows-latest`で安定して動くときだけゲートに入れる" | integration | verified | .github/workflows/ci.yml:258-266 `windows-sekka-tsf` が `continue-on-error: true`（spike、ゲートに入れない） |
| 統合テスト fcitx5-sekka: "`e2e/`（隔離した fcitx5 に DBus で接続）で全通過" | integration | verified | .github/workflows/ci.yml:95-111 `e2e` ジョブ |
| "判定は`tools/commitlint.py`にあり、ルートCIのcommitlintジョブで強制する" | integration | verified | tools/commitlint.py:36 `PIPELINE_TYPES = ("plan", "ship", "integrate", "roadmap", "attest")`、.github/workflows/ci.yml:64-75 |
| 構成図 "└── windows-sekka/ # Windows 版（Rust の TIP・辞書サーバ、公開ミラーあり）" | status | aspirational | constitution.md:84。tools/mirror.sh:55-56 は libsekka・fcitx5-sekka だけを扱う。主リポジトリの remote は origin・libsekka-public・fcitx5-sekka-public だけ、`mirror/*` タグは mirror/libsekka・mirror/fcitx5-sekka だけ。公開は .project/ROADMAP.md の M028（Status: pending） |
| "計測はM005で行い、初回の実測の後にLinuxと同じく5MB刻みで見直す" | status | stale | constitution.md:269（と :28 の保留TODO）。M005 は取りやめた Windows 版 program の番号で、現在の ROADMAP では性能の記録は M027（installer-and-dictionary）の Scope にある（.project/ROADMAP.md の M027「性能の記録（記録専用の行）」） |

## Doc: CLAUDE.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| 構成の表 "`libsekka/`・`fcitx5-sekka/`・`windows-sekka/`・`e2e/`・`tools/`" | structure | verified | `ls` → libsekka・fcitx5-sekka・windows-sekka・e2e・tools が実在。tools/ に mirror.sh・bump_version.py・commitlint.py |
| "`windows-sekka/` …公開ミラーあり" | status | aspirational | CLAUDE.md:14。tools/mirror.sh:55-56 は libsekka・fcitx5-sekka だけ。remote・`mirror/*` タグにも windows-sekka が無い。PUBLISHING.md:6-10 の表にも windows-sekka は無い。公開は .project/ROADMAP.md の M028（pending） |
| "`SEKKA_PREFIX`（リポジトリ直下の `.sekka-prefix`）と `PKG_CONFIG_PATH` はその shellHook が設定する" | config | verified | flake.nix:60-61 |
| "(cd libsekka && cargo test)" | command | verified | sidecar で `nix develop -c bash -c 'cd libsekka && cargo test -q'` → test result: ok. 607 passed; 0 failed; 1 ignored ほか6群すべて ok、exit 0 |
| "python3 tools/bump_version.py libsekka <X.Y.Z>" / "fcitx5-sekka [<X.Y.Z>] [--libsekka <X.Y.Z>] [--date YYYY-MM-DD]" | command | verified | `python3 tools/bump_version.py --help` → サブコマンド {libsekka,fcitx5-sekka}、「コミット・push・タグはしない」。tools/bump_version.py:13-16 |
| "公開サブツリー（`libsekka/`・`fcitx5-sekka/`）内のコードコメントは英語" | config | stale | CLAUDE.md の「言語」節。憲章 constitution.md:57 は公開サブツリーを `libsekka/`・`fcitx5-sekka/`・`windows-sekka/` とし windows-sekka のコメントも英語を求める（windows-sekka/tip/src/lib.rs のコメントは英語）。二つの文書の食い違い |
| "判定は `tools/commitlint.py` の1か所にあり、ルート CI の commitlint ジョブが呼ぶ" | integration | verified | .github/workflows/ci.yml:64-75 `python3 tools/commitlint.py "origin/${GITHUB_BASE_REF}..HEAD"` |
| "E2E は `e2e/conftest.py` の隔離ハーネス（自前の dbus-daemon、servicedir なし…`DISPLAY`・`WAYLAND_DISPLAY` は unset）" | feature | verified | e2e/conftest.py:81 `_DISPLAY_VARS`、:101 servicedir を書かない、:139-141 unset の assert |
| "計画の無い期間は、直近に出荷した milestone の `.project/archive/<NNN>-<slug>/plan/PLAN.md` の Project verify を参照" | structure | verified | `git ls-tree -r HEAD` → .project/archive/023-tsf-walking-skeleton/plan/PLAN.md が実在、.project/plan/ は HEAD に無い |

## Doc: PUBLISHING.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "公開しているのは2つのサブディレクトリだけ" (`libsekka/`・`fcitx5-sekka/`) | status | verified | 主リポジトリの remote は origin・libsekka-public・fcitx5-sekka-public。tools/mirror.sh:55-56 |
| "ローカルブランチ `pub/libsekka`、`pub/fcitx5-sekka`" と `mirror/<name>` タグ | structure | verified | 主リポジトリで `git branch -l 'pub/*'` → pub/fcitx5-sekka・pub/libsekka、`git tag -l 'mirror/*'` → mirror/fcitx5-sekka・mirror/libsekka |
| "`tools/mirror.sh <name> [--messages <dir>] [--push]`（引数の順は問わない）" | command | verified | tools/mirror.sh:4 `Usage: ... (options in any order)`、:29・:38-39 |
| "元のメッセージ…に ASCII 以外の文字が1つでもあれば…0 以外で終わる" | feature | verified | tools/mirror.sh:98-99 `LC_ALL=C tr -d '\000-\177'` → "non-ASCII message and no message file" |
| "再生するものが無ければ `nothing new to replay` と出る" | feature | verified | tools/mirror.sh:134 |
| "`fcitx5-sekka/packaging/build-packages.sh` が `bin/sekka_version.sh --upper-bound` で計算する" | integration | verified | fcitx5-sekka/packaging/build-packages.sh:95 `lib_upper=$(sh bin/sekka_version.sh --upper-bound)` |
| "`# GITHUB_ACTION_BUILD_SEKKA_VERSION=<版>`…この版が…`pkg_check_modules` の下限、`flake.nix` の入力 `libsekka` のタグ" | config | verified | fcitx5-sekka/CMakeLists.txt:28-29（0.13.0、`sekka>=0.13.0`）、fcitx5-sekka/flake.nix:7 `github:YuSabo90002/libsekka/v0.13.0` |
| "`--libsekka` で依存を上げると `fcitx5-sekka/flake.lock` を消す"・"metainfo の `<releases>` の直後に新しい `<release>` 行を足す" | feature | verified | tools/bump_version.py:13-16・:46-58・:117 |
| "モノレポの CI は fcitx5-sekka の flake を `--override-input libsekka ./libsekka` でビルドする" | integration | verified | .github/workflows/ci.yml:129 |
| "`nix.yml` がタグのツリーを `nix build` し…Cachix の `sekka` へ push する（`master` への push でも動く）" | integration | verified | libsekka/.github/workflows/nix.yml:3-8（branches: [master]、tags: ["v*"]） |
| "`release.yml` が…Ubuntu 26.04・Fedora 44・Fedora 45 のコンテナでパッケージを作り…`SHA256SUMS` を添付する。本文は各サブツリーの `.github/release-notes.md`" | integration | verified | fcitx5-sekka/.github/workflows/release.yml:41・:95 `body_path: .github/release-notes.md`、libsekka/.github/workflows/release.yml:39・:71-75 |
| "`bin/check_libsekka_tag.sh` は `flake.nix` のタグと `flake.lock`…が…一致すれば 0 で終わる" | structure | verified | fcitx5-sekka/bin/check_libsekka_tag.sh・bin/sekka_version.sh が実在 |

## Doc: fcitx5-sekka/README.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`KAnji` + Ctrl-J → 漢字（Shift を押しすぎたときの救済）" | feature | verified | e2e/test_uppercase_rescue.py |
| "既定はキーボードの中段の `a s d f j k l` で、1ページに7件…数字…10件" | config | verified | fcitx5-sekka/src/sekkaconfig.h:27・:89-90、src/sekkacandidatelist.h:59、e2e/test_candidate_paging.py |
| "Ctrl-J で第1候補を置いた直後…Ctrl-U でひらがな…Ctrl-I・Ctrl-K でカタカナ" | feature | verified | e2e/test_staged_kana_switch.py |
| "`wi` / `we` は 0.5.0 から「うぃ」「うぇ」…「ゐ」「ゑ」は `yi`（または `wyi`）／`wye`" | feature | verified | libsekka/src/romaji.rs:359-360・:507・:509 |
| "`Linux/Nihongo` + Ctrl-J → Linux日本語" | feature | verified | e2e/test_slash_separator.py:128 |
| "接頭辞・接尾辞は SKK と同じく `>` を付けて打つ" | feature | verified | e2e/test_affix_input.py |
| "Ctrl-J を押してから30秒の間は…第1候補が…`[日本語]` の形で出る" | feature | verified | libsekka/src/context.rs:408 `GUIDE_WINDOW = Duration::from_secs(30)`、e2e/test_realtime_guide.py |
| "変換中…に Ctrl-R を押すと、単語登録に入る"・登録する単語のカーソル | feature | verified | e2e/test_word_registration.py・e2e/test_registration_cursor.py、fcitx5-sekka/test/registration_test.cpp |
| "Alt を押したまま印字できるキーを打つと、Alt を外した文字として確定する" | feature | verified | e2e/test_alt_passthrough.py |
| "SandS と sticky shift…どちらも設定で ON にする（既定は OFF）" | config | verified | fcitx5-sekka/src/sekkaconfig.h:72（SandS false）・:76（StickyShiftKey）、e2e/test_sands_sticky.py |
| "ヒントによる候補の絞り込み"・"変換した後のヒント"（`HintKey` 既定 `semicolon`） | feature | verified | fcitx5-sekka/src/sekkaconfig.h:83-84、e2e/test_hint_narrowing.py・e2e/test_hint_after_conversion.py |
| "`packages.x86_64-linux.default`…`packages.x86_64-linux.fcitx5-with-sekka`…x86_64-linux 以外のシステムには出力が無い" | structure | verified | fcitx5-sekka/flake.nix:15・:108-113 |
| "この flake は `nixConfig` を持たない" | config | verified | `grep -n nixConfig fcitx5-sekka/flake.nix libsekka/flake.nix` → 一致なし |
| "fcitx5 5.1.13 以降…CMake 3.13 以降、C++20 コンパイラ" | config | verified | fcitx5-sekka/CMakeLists.txt:1・:4・:17 `find_package(Fcitx5Core 5.1.13 REQUIRED)` |
| "通知（任意）: fcitx5 の notifications アドオン" | integration | verified | fcitx5-sekka/src/sekka-addon.conf.in.in:14 `0=notifications`（OptionalDependency） |
| "`-DSEKKA_BUILD_DICT=ON` を明示したときだけ、SKK-JISYO.L（固定コミット＋SHA256 で検証）を取得"・"`-DSEKKA_SKKJISYO_SOURCE=`" | config | verified | fcitx5-sekka/CMakeLists.txt:50-97、cmake/FetchSkkJisyo.cmake:30-52 |
| "書き込み可能・壊れている・読めない辞書は、理由を通知したうえで飛ばし" | feature | verified | fcitx5-sekka/src/sekkadictpath.cpp:99 `access(..., W_OK)`、e2e/test_config_dictionary_path.py・e2e/test_dict_error_notification.py |
| 設定の表 "変換キー `Control+j`"・"候補の並び `Vertical`" | config | verified | fcitx5-sekka/src/sekkaconfig.h:67-69・:93-95 |
| "パッケージがあるのは…Ubuntu 26.04 LTS・Fedora 44・Fedora 45" | integration | verified | fcitx5-sekka/.github/workflows/release.yml:41 `image: ["ubuntu:26.04", "fedora:44", "fedora:45"]` |
| "Nix のパッケージでは `share/doc/fcitx5-sekka/DICTIONARY`、.deb・.rpm では `/usr/share/doc/fcitx5-sekka/LICENSE.dictionary`" | structure | verified | fcitx5-sekka/flake.nix:85、fcitx5-sekka/packaging/nfpm.yaml:59-60 |

## Doc: fcitx5-sekka/README.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "[English version]" として README.md と同じ内容（憲章の README.en.md の例外） | structure | verified | 見出しの段の並びが一致（`grep '^#'` の diff なし）、コードブロック行 24/24・表の行 45/45、両方の最終変更が cdf3fc9 |
| "A hint after conversion"・"Canceling a hint after conversion" | feature | verified | README.en.md:238・:251 が README.md:199・:208 に対応、e2e/test_hint_after_conversion.py |
| fcitx5 "5.1.13 or later" | config | verified | fcitx5-sekka/CMakeLists.txt:17 |
| 既定 `Control+j`・`asdfjkl`・`semicolon` | config | verified | fcitx5-sekka/src/sekkaconfig.h:27・:67-69・:83-84 |

## Doc: fcitx5-sekka/.github/release-notes.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "built for x86_64 only…Ubuntu 26.04 LTS…Fedora 44…Fedora 45" | integration | verified | fcitx5-sekka/.github/workflows/release.yml:41 |
| "fcitx5-sekka 0.13.0 requires libsekka 0.13.0 or later and earlier than 0.14" | config | verified | fcitx5-sekka/CMakeLists.txt:2・:28-29、fcitx5-sekka/packaging/build-packages.sh:95 |
| "install the source and license of the dictionary as `/usr/share/doc/fcitx5-sekka/LICENSE.dictionary`" | structure | verified | fcitx5-sekka/packaging/nfpm.yaml:59-60 |
| "Check the downloads against the attached `SHA256SUMS`" | integration | verified | fcitx5-sekka/.github/workflows/release.yml の SHA256SUMS の生成と :95 の Release への添付 |

## Doc: libsekka/README.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "4. Jaro-Winkler 類似度 0.94 以上" | feature | verified | libsekka/src/fuzzy.rs:29-31 `threshold: 0.94` |
| "`FORMAT_VERSION = 2`" | structure | verified | libsekka/src/dictionary/dict_format.rs:68 |
| "SKK-JISYO.L 全体で 175,789 キー / 約 36.6 MB" | status | unverifiable | 静的に確かめる手段が無い。SKK-JISYO.L（固定コミット 14a1df7）を取得して `sekka-dict-tool convert` を実行し、キー数と生成物の大きさを測る必要がある（ネットワーク取得のため本監査では実行しない） |
| "ユーザー辞書: sled バックエンド" | structure | verified | libsekka/Cargo.toml:22 `sled = "0.34"` |
| "`packages.x86_64-linux.default` が libsekka を出す（`lib/libsekka.so.0.13`…`bin/sekka-dict-tool`）" | structure | verified | libsekka/flake.nix:14・:74-77、.github/ci/packages.sh:158 `libsekka.so.0.13 => /`、libsekka/Cargo.toml:17-19 |
| "cargo build --release" / "cargo test" | command | verified | sidecar で `nix develop -c bash -c 'cd libsekka && cargo test -q'` → 607 passed ほか全群 ok、exit 0 |
| "`sekka-dict-tool convert SKK-JISYO.L --output master-dict.db`"・"入力のエンコーディングは自動判別（UTF-8 → EUC-JP）" | command | verified | sidecar で `cargo run -q --release --bin sekka-dict-tool`（引数なし）→ usage `sekka-dict-tool convert <input file> --output <output path> [--encoding <auto\|utf-8\|euc-jp>]`、libsekka/bin/sekka-dict-tool.rs:201 |
| "生成物は 0444（読み取り専用）になる" | feature | verified | libsekka/bin/sekka-dict-tool.rs:340 `from_mode(0o444)`、:790 のテスト |
| "ユーザー辞書の中身を確認するには `dump` を使う" | command | verified | 同じ usage に `sekka-dict-tool dump <user dictionary path>`、libsekka/bin/sekka-dict-tool.rs:36-40 |
| "この flake は `nixConfig` を持たない" | config | verified | `grep -n nixConfig libsekka/flake.nix` → 一致なし |
| 移植したファイル "`src/kana_romaji.rs`…`src/conversion.rs`" に Kiyoka Nishiyama の SPDX ヘッダ | structure | verified | `grep -l Kiyoka libsekka/src/*.rs` → conversion.rs・fuzzy.rs・candidate.rs・symspell.rs・kana_romaji.rs・roman_index.rs（README の6件と一致） |
| "パッケージは共有ライブラリ・`sekka.pc`・C ヘッダ・`sekka-dict-tool` を入れる" | structure | verified | libsekka/packaging/nfpm.yaml:32-38・:44-50 |
| "GPL-3.0-or-later" | config | verified | libsekka/Cargo.toml:6、libsekka/LICENSE（GPL v3） |

## Doc: libsekka/README.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "[English version]" として README.md と同じ内容 | structure | verified | 見出しの段の並びが一致（diff なし）、コードブロック行 22/22・表の行 14/14、両方の最終変更が cdf3fc9 |
| "`FORMAT_VERSION = 2`" | structure | verified | libsekka/src/dictionary/dict_format.rs:68 |

## Doc: libsekka/.github/release-notes.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "shared library, C header, pkg-config file `sekka.pc` and the `sekka-dict-tool` command" | structure | verified | libsekka/packaging/nfpm.yaml:32-38 |
| "built for x86_64 only…Ubuntu 26.04 LTS…Fedora 44…Fedora 45" | integration | verified | libsekka/.github/workflows/release.yml:39 |
| "Check the downloads against the attached `SHA256SUMS`" | integration | verified | libsekka/.github/workflows/release.yml:71-75 |

## Doc: windows-sekka/docs/manual-check.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`windows-sekka (Rust, Windows)` ジョブ…artifact `windows-sekka-x64`" | integration | verified | .github/workflows/ci.yml:166 `name: windows-sekka (Rust, Windows)`、:252 `name: windows-sekka-x64` |
| "CI の `windows-sekka` ジョブが、`VCRUNTIME*` や `api-ms-win-crt-*` を import していたら落ちる" | integration | verified | .github/workflows/ci.yml:201 "Check that the release binaries do not import the C runtime DLLs"、:210 の正規表現 |
| "COMMIT=14a1df7…"・"c791f578…  SKK-JISYO.L" | config | verified | fcitx5-sekka/cmake/FetchSkkJisyo.cmake:30・:32 と同じ値 |
| "`cmake --build build-dict --target sekka-dict` で作ってもよい" | command | verified | fcitx5-sekka/CMakeLists.txt:97 `add_custom_target(sekka-dict ALL ...)` |
| "サーバは自分と同じフォルダの `master-dict.db` を開き、TIP は自分と同じフォルダの `sekka-server.exe` を起こす" | feature | verified | windows-sekka/server/src/paths.rs:10-12、windows-sekka/tip/src/launch.rs:29 |
| "ユーザー辞書は `%APPDATA%\Sekka\user-dict.db` にサーバが作る" | config | verified | windows-sekka/server/src/paths.rs:21-25 |
| "`HKLM\SOFTWARE\Classes\CLSID\{E33736E7-1F00-45E5-A275-BA13BCDBD607}`" | config | verified | windows-sekka/tip/src/lib.rs:51 `GUID::from_u128(0xe33736e7_1f00_45e5_a275_ba13bcdbd607)` |
| 知らせ「Sekka: 辞書サーバにつながりません（英字をそのまま入力しています）」 | feature | verified | windows-sekka/tip/src/client.rs:29 |
| "`windows-sekka-tsf` ジョブ（`continue-on-error: true`、ゲートに入れない spike）" | integration | verified | .github/workflows/ci.yml:258-266 |
| "表示属性（下線）・候補ウィンドウ・ガイドはまだ無い（M002）" | status | stale | manual-check.md:9。機能が無いことは正しいが、M002 は取りやめた旧 program の番号。現在の ROADMAP では表示属性・候補ウィンドウ・ガイドは M024（candidate-window、pending） |
| "Windows 版の辞書の生成と同梱は M005 の範囲" | status | stale | manual-check.md:34。現在の ROADMAP では辞書の生成と同梱は M027（installer-and-dictionary） |
| "署名は後の milestone、M006" | status | stale | manual-check.md:69。現在の ROADMAP では署名は M028（publish-windows-sekka）。M027 の Scope out に「署名（M028…）」 |
| M024 の確認の表の期待が特定の語を第1候補として書く（M024-SC3-3「Esc で …… 感動 に戻る」、M024-SC3-2・SC2-9 の「（感動）」「（漢字 の表示中）」、M024-SC1-1「先頭（漢字）」、M024-SC2-7「Ctrl-A で 漢字」、M024-SC4-1「Ctrl-J の後の 漢字」） | feature | stale | 2026-12-10 利用者の指摘。確定は学習する: libsekka/src/context.rs:956 `record_selection`、学習した語が先に並ぶ: libsekka/src/candidate.rs:159（`last_selected` を先に比べる）、ヒントでの確定も本体の読みで学習する: fcitx5-sekka/README.md:191。表の順に打つと M024-SC3-1・SC3-2 で 間道 を学習し、M024-SC3-3 の `Kandou` + Ctrl-J は 間道 を出すので期待「感動 に戻る」が外れる。M024-SC1-1・SC1-2 の確定も かんじ の並びを変える。生成したかな（Ctrl-U・Ctrl-I・Ctrl-K）は学習しない（fcitx5-sekka/README.md:75） |

## Descriptive docs

<!-- Every inventoried doc with no testable claims, one path per line.
     The union of this list and the Doc section paths must equal the frozen
     inventory exactly. -->

`AGENTS.md` と `WORKFLOW.md` は、このプロジェクトが入れている GSD Path（依存）の運用規則と工程の説明で、プロダクトのコマンド・設定・統合についての主張を持たないため、ここに置く。

`.planning/` と `specs/` の下の文書は、CLAUDE.md の構成の表と憲章が「GSD Core・spec-kit 時代の凍結した履歴（書き換えない）」と定める過去の記録である（最後の変更は 2026-11-25 の a85a0f7）。書かれた時点の状態の記録で、現在のプロダクトについての主張として監査しない。

- AGENTS.md
- WORKFLOW.md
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
- specs/001-fcitx5-sekka-impl/checklists/requirements.md
- specs/001-fcitx5-sekka-impl/contracts/libsekka-capi.md
- specs/001-fcitx5-sekka-impl/data-model.md
- specs/001-fcitx5-sekka-impl/plan.md
- specs/001-fcitx5-sekka-impl/quickstart.md
- specs/001-fcitx5-sekka-impl/research.md
- specs/001-fcitx5-sekka-impl/spec.md
- specs/001-fcitx5-sekka-impl/tasks.md

## User rulings

<!-- Appended after the ruling walk (standalone runs). Verbatim, append-only.
     accept-drift rulings suppress the item in future audits.
     `planned: no` rows are the alignment queue: /gsd-path and /gsd-path-plan offer
     to absorb them until drained. When a ruling becomes a task, set
     planned to the task id — never delete the row. -->

| Queue # | Ruling | User's words | Planned |
|---------|--------|--------------|---------|
| 1 | fix-doc | "#1 fix-doc" | T001 |
| 2 | fix-doc | "#2 fix-doc" | T001 |
| 3 | fix-doc | "#3 fix-doc（6.2.1）" | T001 |
| 4 | fix-doc | "#4 fix-doc（6.2.1）" | T001 |
| 5 | accept-drift | "#5 accept-drift" | n/a (accept-drift) |
| 6 | fix-doc | "#6 fix-doc" | T007 |
| 7 | fix-doc | "#7 fix-doc" | T007 |
| 8 | fix-doc | "#8 fix-doc" | T007 |
| 9 | fix-doc | "1"（選択肢「手順書を直す (推奨)」への返答。提示した文言: 「1（手順書を直す patch を通す: 期待を「その時の第1候補」に書き換え、準備に学習の注を足す）」） | T012 |

## Remediation queue

| # | Doc | Claim | Verdict | Class | Suggested action |
|---|-----|-------|---------|-------|------------------|
| 1 | CLAUDE.md | "`windows-sekka/` …公開ミラーあり" | aspirational | fix-doc | 「公開ミラーは M028 で立ち上げる（まだ無い）」と現状に合わせる |
| 2 | CLAUDE.md | "公開サブツリー（`libsekka/`・`fcitx5-sekka/`）内のコードコメントは英語" | stale | fix-doc | 憲章 :57 に合わせて `windows-sekka/` を足す |
| 3 | .specify/memory/constitution.md | 構成図 "└── windows-sekka/ # Windows 版（Rust の TIP・辞書サーバ、公開ミラーあり）" | aspirational | NEEDS-USER | 憲章の改訂は全メンテナの承認が要るので、「公開ミラー予定」への書き換えか M028 まで据え置くかを利用者が決める |
| 4 | .specify/memory/constitution.md | "計測はM005で行い、初回の実測の後にLinuxと同じく5MB刻みで見直す" | stale | NEEDS-USER | 憲章の改訂として M005 を現在の番号 M027 に直すか（:28 の保留TODO も）を利用者が決める |
| 5 | libsekka/README.md | "SKK-JISYO.L 全体で 175,789 キー / 約 36.6 MB" | unverifiable | NEEDS-USER | 固定コミットの SKK-JISYO.L から辞書を生成して測り直すか、記述を据え置くかを決める（README.en.md の同じ記述も） |
| 6 | windows-sekka/docs/manual-check.md | "表示属性（下線）・候補ウィンドウ・ガイドはまだ無い（M002）" | stale | fix-doc | M002 を M024 に直す |
| 7 | windows-sekka/docs/manual-check.md | "Windows 版の辞書の生成と同梱は M005 の範囲" | stale | fix-doc | M005 を M027 に直す |
| 8 | windows-sekka/docs/manual-check.md | "署名は後の milestone、M006" | stale | fix-doc | M006 を M028 に直す |
| 9 | windows-sekka/docs/manual-check.md | M024 の確認の表の期待が学習の無いユーザー辞書を前提に特定の語を第1候補として書く（M024-SC3-3 ほか） | stale | fix-doc | 準備に「確定は学習し第1候補が変わる。表の語は空のユーザー辞書での例」の注を足し、期待を語でなく「その時の第1候補」「ヒントのキーを打つ前の表示」で書く。M024-SC3-3 は「Esc で `Kandou` + Ctrl-J で出た第1候補に戻る」 |
