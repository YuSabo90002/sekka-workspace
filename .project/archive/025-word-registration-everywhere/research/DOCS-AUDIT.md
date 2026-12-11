# Docs Audit

<!-- Written by the docs auditor (/gsd-path-docs-audit or /gsd-path-inspect).
     Every verdict carries evidence; a verdict without evidence is a defect. -->

Repo root: /home/yuta/Documents/sekka-fcitx5
Audited: 2026-12-10
Audited HEAD: 1b25f3307bc63c315d7e5a6c95a96df44382f93e
Alignment mode: no

## Summary

| Verdict | Count |
|---------|-------|
| verified | 98 |
| stale | 1 |
| aspirational | 0 |
| unverifiable | 5 |
| descriptive docs (no testable claims) | 446 |

Worst drift: 大きな食い違いは無い。最も誤解を招くのは `PUBLISHING.md:115` の版上げの注で、`tools/bump_version.py libsekka` が `windows-sekka/Cargo.lock` も書き換えることを書いていない（stale、fix-doc）。

検証の方法（共通）: コマンドはすべて検証用の sidecar（`/home/yuta/.gsd-path/projects/.../verify/inspect-docs`、HEAD 1b25f33）で走らせた。`SEKKA_PREFIX` は sidecar の `.sekka-prefix` に向けた（主の checkout の `.sekka-prefix` には書いていない）。結果: `tools/tests` 206 passed、libsekka `cargo fmt --check`=0・`cargo test`=0（674 passed、1 ignored）・`cargo clippy --all-targets -- -D warnings`=0・`cargo cinstall`=0、fcitx5-sekka の cmake 構成・ビルド・install=0・`ctest` 127/127 passed、windows-sekka `cargo test --workspace`=0（81 passed）、e2e（`cd e2e && python3 -m pytest -p no:cacheprovider -q -x`、`e2e/conftest.py` の隔離ハーネスだけを通す）は 398 passed in 609s・skip なし（フル辞書のテストも走った）、windows-sekka の Windows ターゲットの clippy は `nix develop` の中で 0。

## Doc: .claude/CLAUDE.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "@../AGENTS.md" "@../WORKFLOW.md"（2つを読み込む） | structure | verified | `.claude/CLAUDE.md:1-2`。参照先のルートの `AGENTS.md`・`WORKFLOW.md` が存在する（`ls` で確認） |

## Doc: .specify/memory/constitution.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "libsekka/ … fcitx5-sekka/ … windows-sekka/" の構成（`src/lib.rs`・`src/capi.rs`・`src/sekka.h / sekka.cpp`・`test/`・`CMakeLists.txt`・`Cargo.toml`） | structure | verified | `ls libsekka/src` に `lib.rs`・`capi.rs`、`ls fcitx5-sekka` に `src/sekka.h`・`src/sekka.cpp`・`test`・`CMakeLists.txt`、`windows-sekka/Cargo.toml` あり |
| "`unsafe`ブロックはC ABI境界（`capi.rs`）に限定 … 唯一の例外は … `immutable_dict.rs`の`Mmap::map` … `// SAFETY:`コメント" | structure | verified | `grep -rn '\bunsafe\b' libsekka/src libsekka/bin`（capi.rs とコメントを除く）→ `src/dictionary/immutable_dict.rs:63` の `unsafe { Mmap::map(&file) }` だけ。`// SAFETY:` は同ファイル :49 |
| "libsekkaの`#[cfg(windows)]`のコードは、安全なstdのAPIに限らなければならない" | structure | verified | `grep -rn -A8 'cfg(windows)' libsekka/src \| grep unsafe` → 0 件 |
| "windows-sekkaの`unsafe`ブロックは … 各ブロックの直前に … `// SAFETY:`コメント" | structure | verified | `windows-sekka` の全 `unsafe {` について、同じ行か直前の連続コメントに SAFETY があるかを awk で検査。無いのは `tip/src/tsf/mod.rs:191`・`:463` の2つだけで、どちらも同じ文の `.and_then(\|r\| unsafe {…})` の連鎖で、文の直前の `// SAFETY:`（:189・:461）が覆う |
| "TIPのCOMのメソッドは、パニックを捕捉して失敗のHRESULTに変えなければならない" | feature | verified | `windows-sekka/tip/src/dll.rs:48-53`（`catch_unwind(AssertUnwindSafe(body)).unwrap_or_else(\|_\| Err(E_FAIL.into()))`） |
| "`cargo clippy`を警告ゼロ" "`cargo fmt`によるフォーマットチェックを通過" | command | verified | sidecar で libsekka の `cargo clippy --all-targets -- -D warnings`=0、`cargo fmt --check`=0 |
| "コンパイラ警告は`-Wall -Wextra -Werror`" "`Fcitx5CompilerSettings.cmake`等を活用" | config | verified | `fcitx5-sekka/CMakeLists.txt:33`（`add_compile_options(-Wall -Wextra -Werror)`）・:31（`Fcitx5CompilerSettings.cmake` の include） |
| "C ABI関数は、`capi.rs`の単体テスト（`#[cfg(test)]`モジュール）" | structure | verified | `libsekka/src/capi.rs:2906` `#[cfg(test)]` |
| "GoogleTestフレームワークを使用し、`-DENABLE_TEST=ON`でビルド" | config | verified | `fcitx5-sekka/CMakeLists.txt:41-42`。sidecar で `ctest` 127/127 passed |
| "統合テストは、隔離した fcitx5 に DBus で接続する `e2e/` の pytest" | integration | verified | `e2e/conftest.py:786`（隔離 dbus-daemon）・:101（servicedir なし）・:139-140（`DISPLAY`・`WAYLAND_DISPLAY` を unset）。sidecar の e2e は 398 passed |
| "windows-sekka … Linuxでも走る単体テスト" | command | verified | sidecar で `(cd windows-sekka && cargo test --workspace)`=0、81 passed |
| "Windowsの統合テストは、実の辞書サーバに名前付きパイプで打鍵表を流すテストと、AppContainerの中のクライアントからの接続のテスト … `windows-latest`" | integration | verified | `windows-sekka/server/tests/{candidates,sessions,appcontainer}.rs` が存在。`.github/workflows/ci.yml:173-256`（`windows-sekka` ジョブ、`runs-on: windows-latest`、`cargo test --workspace --locked -- --show-output`） |
| "TSFを通すテスト用ホストのテストは、`windows-latest`で安定して動くときだけゲートに入れる" | config | verified | `.github/workflows/ci.yml:266-274`（`windows-sekka-tsf`、`continue-on-error: true`、"not a gate"） |
| "仮想環境での手確認の手順書（打鍵と期待結果の表、記録欄）" | structure | verified | `windows-sekka/docs/manual-check.md:108-232`（確認の表・M024 の確認の表・記録欄） |
| "設定管理はfcitx5の設定フレームワーク … 変換キーはユーザーが設定可能" | config | verified | `fcitx5-sekka/src/sekkaconfig.h:50-95`（`fcitx::Option`）、:67-69 `triggerKey`（既定 `Control+j`） |
| "エラー状態（辞書ロード失敗等）は、fcitx5の標準通知メカニズム" | feature | verified | `fcitx5-sekka/src/sekka.cpp:596-611`（notifications アドオンで通知）。`e2e/test_dict_error_notification.py`・`test_dict_error_e2e.py` を含む e2e が 398 passed |
| "候補ウィンドウは自前で描いてよい … `ITfCandidateListUIElement`の実装、DPIを宣言しないこと、`EVENT_OBJECT_IME_SHOW`／`HIDE`／`CHANGE`の発行" | feature | verified | `windows-sekka/tip/src/tsf/candidate_ui.rs`（`impl ITfCandidateListUIElement_Impl`）、`tip/src/tsf/popup.rs`（`notify(EVENT_OBJECT_IME_SHOW/HIDE/CHANGE, hwnd)`）、`grep -rn -E 'DpiAware\|dpiAware' windows-sekka`（.rs）→ 0 件 |
| "TIPは自前の小さなポップアップ（owned window、`WS_EX_TOOLWINDOW \| WS_EX_TOPMOST \| WS_EX_NOACTIVATE` …）に日本語の1行を約5秒" | feature | verified | `windows-sekka/tip/src/tsf/notice.rs:40`（`SHOW_MS: u32 = 5_000`）と `WS_EX_TOOLWINDOW \| WS_EX_TOPMOST \| WS_EX_NOACTIVATE`、文言 `tip/src/client.rs:33` |
| "エンドツーエンド遅延（キー入力から候補表示まで）は100ms以下" "起動時間（fcitx5モジュール読み込みから入力可能状態まで）は200msを超えてはならない" | feature | verified | `e2e/test_latency.py:24`・`e2e/test_full_dict_latency.py:57`（`LATENCY_BUDGET_MS = 100.0`）と `e2e/test_startup_timing.py:170`（Sekka の有無の起動の差 ≤10ms）が sidecar の e2e で pass |
| "fcitx5-sekka側のオーバーヘッド … 合計5ms以下" "libsekka内のローカル処理（入力状態遷移、キャッシュ参照等）は1ms以下" | feature | unverifiable | この2つを分けて測るテストが無い。`libsekka/benches/conversion_bench.rs:9-11` は本体が `// To be implemented in Phase 6.` だけの空のベンチ。確かめるには、キー受信から libsekka 呼び出しまでと libsekka 内の処理を分けて測る計測が要る |
| "メモリ使用量は … 45MBを超えてはならない … 内訳 … 辞書のmmapで約33MB" | feature | verified | sidecar で `pytest -p no:cacheprovider -q -s test_rss_budget.py`（e2e/、フル辞書）→ `[RSS] 差（定常のVmRSS − Sekka無しのVmRSS）= 61644kB − 21500kB = 40144kB（40.1MB）`、定常の内訳 `辞書=33436kB`。2 passed。2026-11-25 の値（40.5〜40.8MB）は過去の実測の記録で、今回の値はその範囲より少し小さいが上限 45MB の内 |
| "関数名は`sekka_`プレフィックス" "不透明型は`SekkaXxxFfi`" "cbindgen … cargo-c" "pkg-configファイル … `pkg_check_modules()`" | structure | verified | `libsekka/src/capi.rs:802`（`SekkaContextFfi`）・:838（`SekkaDictionaryFfi`）、`libsekka/cbindgen.toml`、`libsekka/Cargo.toml:41-46`（`package.metadata.capi`）、`fcitx5-sekka/CMakeLists.txt:29` |
| "FFI関数でのパニックは禁止する … `catch_unwind`等で" | feature | verified | `libsekka/src/capi.rs` の `pub extern "C" fn` 49 個に対し `catch_unwind` 52 箇所（`grep -c`） |
| "GitHubのブランチ保護（必須チェック）が使えない間" | status | unverifiable | GitHub のリポジトリ設定でリポジトリの外。確かめるには `gh api repos/YuSabo90002/sekka-workspace/branches/master/protection` などが要る |
| "判定は`tools/commitlint.py`にあり、ルートCIのcommitlintジョブで強制" | config | verified | `.github/workflows/ci.yml:72-83`（`python3 tools/commitlint.py "origin/${GITHUB_BASE_REF}..HEAD"`）、`tools/tests/test_commitlint.py` pass |
| 品質ゲートの表（libsekka の fmt・clippy・build --release・test、fcitx5-sekka の GoogleTest・e2e、windows-sekka の fmt・clippy・build・test を `windows-latest`、libsekka の Windows の行、commitlint） | config | verified | `.github/workflows/ci.yml:10-29`（libsekka）、:70（ctest）、:103-120（e2e）、:150-171（`libsekka-windows`、`windows-latest`、fmt・clippy・build --release・test）、:173-256（`windows-sekka`）、:72-83（commitlint）。`grep -c clang .github/workflows/ci.yml`=0 で clang-format・clang-tidy がゲートに無いことも一致 |
| "公開ミラーはまだ無く、M028で立ち上げる予定" | status | verified | `tools/mirror.sh:55-58` の case は libsekka・fcitx5-sekka だけ。`.project/ROADMAP.md:273` `### M028 — publish-windows-sekka` |
| "**Version**: 6.2.1 … **Last Amended**: 2026-12-09" | status | verified | `git log -1 -- .specify/memory/constitution.md` → 8d35504 2026-12-09「T001: 憲章を PATCH 6.2.1 に改訂し…」 |

## Doc: CLAUDE.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| 構成の表（`libsekka/` Rust と C ABI、`fcitx5-sekka/` C++ アドオン、`windows-sekka/` x64 の TSF の TIP と辞書サーバ、`libsekka` を rlib でリンク、`e2e/`、`tools/`、`.project/`） | structure | verified | `libsekka/Cargo.toml:15`（`crate-type = ["cdylib", "staticlib", "rlib"]`）、`windows-sekka/{tip,server}/Cargo.toml` の `sekka = { git = …libsekka, tag = "v0.13.0" }` とルートの `.cargo/config.toml` の `[patch]`（手元の `libsekka` を使う）、`ls tools` → `bump_version.py`・`commitlint.py`・`mirror.sh`・`tests` |
| "`.planning/`・`specs/` … 凍結した履歴（書き換えない）" | status | verified | `git log -1 -- .planning` → a85a0f7 2026-11-25（古い成果物の削除）、`git log -1 -- specs` → 43aaf34 2026-10-03。以後の変更なし |
| "`SEKKA_PREFIX`（リポジトリ直下の`.sekka-prefix`）と`PKG_CONFIG_PATH`はその shellHook が設定する" | config | verified | `flake.nix:60-61` |
| libsekka のコマンド（`cargo build`・`cargo cinstall … --prefix="$SEKKA_PREFIX" --libdir=lib`・`cargo test`・`cargo clippy --all-targets -- -D warnings`・`cargo fmt --check`） | command | verified | sidecar で cinstall=0・test=0（674 passed）・clippy=0・fmt=0（build は test と cinstall が含む） |
| fcitx5-sekka のコマンド（`cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON …`・`cmake --build`・`cmake --install`・`ctest --test-dir fcitx5-sekka/build --output-on-failure`） | command | verified | sidecar で cmake=0・build=0・install=0・ctest 127/127 passed |
| "`(cd e2e && pytest)`" | command | verified | sidecar の `e2e/` で `python3 -m pytest -p no:cacheprovider -q -x` → 398 passed in 609.42s、skip なし（`SEKKA_PREFIX` は `e2e/conftest.py:41` のとおり sidecar の `.sekka-prefix`） |
| "`(cd windows-sekka && cargo test --workspace)`" | command | verified | sidecar で 0、81 passed |
| "`(cd windows-sekka && cargo clippy --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings)`" | command | verified | sidecar で `nix develop --no-write-lock-file --command bash -c 'cd windows-sekka && cargo clippy --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings'` → 0。dev shell の外の cargo（Windows ターゲット無し）では `can't find crate for core` で落ちるので dev shell が前提で、CLAUDE.md の「開発環境は … dev shell」と一致 |
| "計画の無い期間 … 直近に出荷した milestone の `.project/archive/<NNN>-<slug>/plan/PLAN.md` の Project verify を参照する"（上の順を一続きにしたもの） | structure | verified | `.project/plan` は無い（`ls` で確認）。`.project/archive/024-candidate-window/plan/PLAN.md:5` に Project verify があり、上のコマンド（tools/tests・libsekka・windows-sekka・cmake・ctest・e2e）を nix build と共に一続きにしている |
| "`python3 tools/bump_version.py libsekka <X.Y.Z>`" "`python3 tools/bump_version.py fcitx5-sekka [<X.Y.Z>] [--libsekka <X.Y.Z>] [--date YYYY-MM-DD]`"（書き換えたファイルを出すだけで、コミット・push・タグはしない） | command | verified | `tools/bump_version.py:6-7,21-24`、`tools/tests/test_bump_version.py` を含む `tools/tests` 206 passed |
| "E2E は `e2e/conftest.py` の隔離ハーネス（自前の dbus-daemon、servicedir なし、専用の HOME/XDG、`DISPLAY`・`WAYLAND_DISPLAY` は unset）" | config | verified | `e2e/conftest.py:45`（`XDG_CONFIG_HOME`）・:81・:101・:128・:139-140・:786 |
| "判定は `tools/commitlint.py` の1か所にあり、ルート CI の commitlint ジョブが呼ぶ" | config | verified | `.github/workflows/ci.yml:72-83` |
| "公開ミラーに出るメッセージは英語。`tools/mirror.sh --messages <dir>` で渡す" | command | verified | `tools/mirror.sh:4-7,39-43,99` |

## Doc: PUBLISHING.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| 公開の表（`libsekka/` → `YuSabo90002/libsekka`、`fcitx5-sekka/` → `YuSabo90002/fcitx5-sekka`、`e2e/`・`.project/`・`.planning/`・`flake.nix` は公開しない） | structure | verified | `tools/mirror.sh:55-58`（prefix は libsekka・fcitx5-sekka だけで、remote は `libsekka-public`・`fcitx5-sekka-public`）。再生するのは当該サブツリーを触ったコミットだけ（:1-13） |
| "`tools/mirror.sh <name> [--messages <dir>] [--push]`（引数の順は問わない）" | command | verified | `tools/mirror.sh:4,36-50` |
| "ASCII 以外の文字が1つでもあれば、またはファイルが空（空白だけ）なら … SHA をすべて表示して 0 以外で終わる" "`nothing new to replay`" | feature | verified | `tools/mirror.sh:16-21,99,134`、`tools/tests/test_mirror.py` pass |
| "`# GITHUB_ACTION_BUILD_SEKKA_VERSION=<版>` … `pkg_check_modules` の下限 … `fcitx5-sekka/flake.nix` の入力 `libsekka` のタグ" | config | verified | `fcitx5-sekka/CMakeLists.txt:28-29`（0.14.0、`sekka>=0.14.0`）、`fcitx5-sekka/flake.nix:7`（`github:YuSabo90002/libsekka/v0.14.0`） |
| "上限は … `bin/sekka_version.sh --upper-bound` で計算する（メジャーが 0 なら次のマイナー版 …）" | feature | verified | `fcitx5-sekka/bin/sekka_version.sh:15-37`、`fcitx5-sekka/packaging/build-packages.sh:28-30`、`tools/tests/test_package_deps.py` pass |
| "`python3 tools/bump_version.py libsekka 0.14.0`"（libsekka の版を上げる「Cargo.toml・Cargo.lock。マイナー以上が変わるときは SONAME の箇所も」） | command | stale | `tools/bump_version.py:9-13` は `libsekka/Cargo.toml`・`libsekka/Cargo.lock` に加えて `windows-sekka/Cargo.lock` の `name = "sekka"` の版も書き換える（M023 以降）。PUBLISHING.md:115 の注はこれを書いていない |
| "書き換えた・消したファイルを1行に1つ出して終了コード 0 … 今と同じかより古いときは … 0 以外" "metainfo の `<releases>` の直後に新しい `<release>` 行" "`--libsekka` で依存を上げると `fcitx5-sekka/flake.lock` を消す" | feature | verified | `tools/bump_version.py:15-24,213-216`、`tools/tests/test_bump_version.py` pass。現に `fcitx5-sekka/flake.lock` は無い（0.14.0 へ上げた後） |
| "モノレポの CI は fcitx5-sekka の flake を `--override-input libsekka ./libsekka` でビルド" | config | verified | `.github/workflows/ci.yml:137` |
| "`bin/check_libsekka_tag.sh` は `flake.nix` のタグと `flake.lock` の `nodes.libsekka.original.ref` が … 一致すれば 0" | feature | verified | `fcitx5-sekka/bin/check_libsekka_tag.sh:3-6,28-36` |
| "`nix.yml` がタグのツリーを `nix build` し、結果を Cachix の `sekka` へ push する（`master` への push でも動く）" | config | verified | `libsekka/.github/workflows/nix.yml:7-8,27-34`、`fcitx5-sekka/.github/workflows/nix.yml:8-9,34-37` |
| "`release.yml` … Ubuntu 26.04・Fedora 44・Fedora 45 のコンテナでパッケージを作り … `SHA256SUMS` … 本文は各サブツリーの `.github/release-notes.md`" "同じタグで workflow を再実行しても … 重複しない" | config | verified | `libsekka/.github/workflows/release.yml:39,71-86`、`fcitx5-sekka/.github/workflows/release.yml:30,41,84-99`、上書きは :77-79（`softprops/action-gh-release`、`overwrite_files`） |
| Cachix のキャッシュ `sekka` と secret `CACHIX_AUTH_TOKEN` を作者が手で用意済み、"secret が無くても `nix.yml` は失敗せず" | integration | unverifiable | 外部（Cachix・GitHub の secret）の状態。ワークフロー側は `authToken: ${{ secrets.CACHIX_AUTH_TOKEN }}`（`libsekka/.github/workflows/nix.yml:30`）だけで、secret が無いときの動きは cachix-action の側。確かめるには公開リポジトリの Actions の run が要る |
| "`master` は保護されておらず、private のままでは rulesets も使えない" | status | unverifiable | GitHub のリポジトリ設定。`gh api` で確かめる必要がある |

## Doc: fcitx5-sekka/.github/release-notes.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| パッケージの表（`fcitx5-sekka_<v>-1.ubuntu26.04_amd64.deb`・`fcitx5-sekka-<v>-1.fc44.x86_64.rpm`・`…fc45…`）、x86_64 だけ | config | verified | `fcitx5-sekka/.github/workflows/release.yml:41`（`ubuntu:26.04`・`fedora:44`・`fedora:45`）、`fcitx5-sekka/packaging/build-packages.sh`、`tools/tests/test_public_workflows.py`・`test_package_deps.py` pass |
| "fcitx5-sekka 0.13.0 requires libsekka 0.13.0 or later and earlier than 0.14" | feature | verified | `fcitx5-sekka/bin/sekka_version.sh:33-37`（メジャー 0 → `0.$((minor + 1))`） |
| "`SHA256SUMS`" を添付 | config | verified | `fcitx5-sekka/.github/workflows/release.yml:84-99` |
| "5.1.13 or later is required" | config | verified | `fcitx5-sekka/CMakeLists.txt:17`（`find_package(Fcitx5Core 5.1.13 REQUIRED)`） |
| "`/usr/share/fcitx5/sekka/master-dict.db`" "`/usr/share/doc/fcitx5-sekka/LICENSE.dictionary`" "commit pinned in `cmake/FetchSkkJisyo.cmake`" | structure | verified | `fcitx5-sekka/packaging/nfpm.yaml:30,59-60,83-84`、`fcitx5-sekka/cmake/FetchSkkJisyo.cmake:30-32` |

## Doc: fcitx5-sekka/README.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| 日本語版 `README.md` と同じ内容（憲章の README.en.md の規定） | structure | verified | 見出しの数が同じ（15・15）、`sekka_*` の識別子の集合と版の数字（`X.Y[.Z]`）の出現の集合が `diff` で一致。最後の変更は両方 cdf3fc9（同じコミット）。`tools/tests/test_readme_install.py` pass |
| 操作・設定・インストール・依存・ビルド・辞書の探索・ライセンスの各主張 | feature | verified | 日本語版 `fcitx5-sekka/README.md` の行と同じ証拠（下の節） |

## Doc: fcitx5-sekka/README.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| 大文字の位置の表（`kanji`・`Kanji`・`kanJi`・`OkonaU`・`KAnji` の救済） | feature | verified | libsekka `cargo test` pass、sidecar の e2e 398 passed（`e2e/test_uppercase_patterns.py`・`test_uppercase_rescue.py`） |
| Ctrl-J の3つの意味、選び直し中のキーの表（ラベル・Ctrl-J/N/P・Enter・Esc/Ctrl-G・BackSpace・Ctrl-A/U/I/K/L/E・Ctrl-R） | feature | verified | sidecar の e2e 398 passed（`e2e/test_key_operations.py`・`test_candidate_paging.py`・`test_candidate_ui.py`・`test_backspace_after_conversion.py`・`test_staged_kana_switch.py`） |
| "`wi` / `we` は 0.5.0 から「うぃ」「うぇ」 … 「ゐ」「ゑ」は `yi`（または `wyi`）／`wye`" | feature | verified | `libsekka/src/romaji.rs:359-360,507-509` |
| `/` の区切り、接頭辞・接尾辞の `>`、30秒のガイド | feature | verified | `libsekka/src/context.rs:408`（`GUIDE_WINDOW = 30s`）と :2918 のテスト、sidecar の e2e 398 passed（`e2e/test_slash_separator.py`・`test_affix_input.py`・`test_realtime_guide.py`） |
| Ctrl-R の単語登録とカーソル、Alt の素通し、SandS と sticky shift、ヒントによる絞り込み（変換した後のヒントを含む） | feature | verified | sidecar の e2e 398 passed（`e2e/test_word_registration.py`・`test_registration_cursor.py`・`test_alt_passthrough.py`・`test_sands_sticky.py`・`test_hint_narrowing.py`・`test_hint_after_conversion.py`） |
| Nix の出力（`packages.x86_64-linux.default` が `lib/fcitx5/sekka.so`・`sekka.conf`・`share/fcitx5/sekka/master-dict.db`、`fcitx5-with-sekka`、x86_64-linux だけ）、`nixConfig` を持たない | config | verified | `fcitx5-sekka/flake.nix:15,85,108-113`、`grep nixConfig fcitx5-sekka/flake.nix` → 0 件、`tools/tests/test_fcitx5_sekka_flake.py` pass |
| GitHub Release のパッケージの表・`SHA256SUMS`・依存の範囲（`0.13.0` は libsekka `0.13.0` 以上 `0.14` 未満）・パッケージの無い版 | config | verified | `fcitx5-sekka/.github/workflows/release.yml:41,84-99`、`fcitx5-sekka/bin/sekka_version.sh`、`tools/tests/test_readme_install.py`・`test_package_deps.py` pass |
| 辞書は `/usr/share/fcitx5/sekka/master-dict.db`、出典は `/usr/share/doc/fcitx5-sekka/LICENSE.dictionary`（Nix は `share/doc/fcitx5-sekka/DICTIONARY`） | structure | verified | `fcitx5-sekka/packaging/nfpm.yaml:59-60,83-84`、`fcitx5-sekka/flake.nix:85` |
| 依存: "fcitx5 5.1.13 以降"・"CMake 3.13 以降、C++20"・gettext・GoogleTest（`-DENABLE_TEST=ON` のときのみ） | config | verified | `fcitx5-sekka/CMakeLists.txt:1,4,17,24,41-42` |
| ビルドの手順（`cargo cinstall …`・`cmake -S . -B build -DENABLE_TEST=ON`・`cmake --build build`・`ctest`・`cmake --install`） | command | verified | 同じ手順を sidecar で `--prefix`/`CMAKE_INSTALL_PREFIX` だけ変えて実行し全部 0、ctest 127/127 |
| "`-DSEKKA_BUILD_DICT=ON` を明示したときだけ … 固定コミット＋SHA256 … 0444" "`-DSEKKA_SKKJISYO_SOURCE=…`" | config | verified | `fcitx5-sekka/CMakeLists.txt:57`（既定 OFF）、`fcitx5-sekka/cmake/FetchSkkJisyo.cmake:30-52`、`tools/tests/test_fetch_skkjisyo.py` pass。生成物の 0444 は `libsekka/bin/sekka-dict-tool.rs:340` |
| 辞書の探索の順（`$XDG_DATA_HOME/fcitx5/` → `$XDG_DATA_DIRS` → fcitx5 のデータディレクトリ）、書き込み可能な辞書の拒否、0.1.0 の既定値を空と同じに扱う | feature | verified | `fcitx5-sekka/src/sekkadictpath.cpp:35,50,99,200`、`fcitx5-sekka/src/sekkaconfig.h:102`（`kLegacyDefaultDictionaryPath`）、sidecar の e2e 398 passed（`e2e/test_config_dictionary_path.py`・`test_dict_error_notification.py`・`test_dict_error_e2e.py`） |
| 設定の表（辞書パス・ユーザー辞書パス・変換キー `Control+j`・`SandS` OFF・`StickyShiftKey` 空・`HintKey` `semicolon`・`SelectionKeys` `asdfjkl`/`1234567890`・`CandidateLayout` `Vertical`/`Horizontal`） | config | verified | `fcitx5-sekka/src/sekkaconfig.h:27,36-37,50-95` |
| ユーザー辞書の既定 `$XDG_DATA_HOME/fcitx5/sekka/user-dict.db` | config | verified | sidecar の e2e 398 passed（`e2e/test_user_dict_default_path.py`） |

## Doc: libsekka/.github/release-notes.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| パッケージの表（`libsekka_<v>-1.ubuntu26.04_amd64.deb`・`libsekka-<v>-1.fc44/fc45.x86_64.rpm`）、x86_64 だけ、`SHA256SUMS` | config | verified | `libsekka/.github/workflows/release.yml:39,71-86`、`libsekka/packaging/build-packages.sh:2-18`、`tools/tests/test_public_workflows.py` pass |
| 共有ライブラリ・C ヘッダ・`sekka.pc`・`sekka-dict-tool` を含む、GPL-3.0-or-later | structure | verified | `libsekka/packaging/nfpm.yaml`、`libsekka/Cargo.toml:17-18`（`[[bin]] sekka-dict-tool`） |
| 依存の範囲の例（0.13.0 以上 0.14 未満）と、パッケージの無い版の一覧 | feature | verified | `fcitx5-sekka/bin/sekka_version.sh:33-37`、`tools/tests/test_readme_install.py` pass |

## Doc: libsekka/README.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| 日本語版 `README.md` と同じ内容 | structure | verified | 見出しの数が同じ（17・17）、`sekka_*` の識別子の集合と版の数字の出現が `diff` で一致、最後の変更は両方 6c87ade |
| "The whole of SKK-JISYO.L is 175,789 keys / about 36.6 MB" | feature | verified | 日本語版と同じ（下の行） |
| そのほかの主張（変換モデル・C ABI の関数・インストール・ビルド・辞書の生成・ライセンス） | feature | verified | 日本語版 `libsekka/README.md` の行と同じ証拠 |

## Doc: libsekka/README.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| 変換モデルの表（`kanji`・`Kanji`・`kanJi`・`OkonaU`・`2023` の4候補・`2023nen`・`.`）と4段の検索（完全一致・JW 1.0・SymSpell ≤1・JW 0.94） | feature | verified | libsekka `cargo test` 674 passed（`二千二十三` は `libsekka/src/context.rs` のテスト）、`libsekka/src/fuzzy.rs:29-31`（threshold 0.94）、`libsekka/src/symspell.rs`。sidecar の e2e は 398 passed（`e2e/test_symbol_number.py`・`test_fuzzy_search.py`・`test_dictionary_search.py`） |
| "`FORMAT_VERSION = 2`" | structure | verified | `libsekka/src/dictionary/dict_format.rs:68` |
| "SKK-JISYO.L 全体で 175,789 キー / 約 36.6 MB" | feature | verified | sidecar の e2e がフル辞書から生成した `/tmp/pytest-of-yuta/pytest-66/full-dict0/master-dict.db` は 36,597,042 バイト（0444）、ヘッダ（`libsekka/src/dictionary/dict_format.rs` の `OFF_FORMAT_VERSION`=8・`OFF_ENTRY_COUNT`=12）を読むと版 2・エントリ 175789。なお目録外の `e2e/test_full_dict_latency.py:5` の docstring は「21MB」と古い値のまま |
| "ユーザー辞書: sled バックエンド … MRU" | structure | verified | `libsekka/Cargo.toml:22`（`sled = "0.34"`）、`e2e/test_mru_learning.py` |
| C ABI の関数（`sekka_context_set_trigger_keys`・`handle_key`・`query_key`・`sekka_keysym_from_windows_key`・`set_sands`・`set_sticky_key`・`set_hint_key_with_modifiers`・ページの7関数・`get_preedit_state`）と定数（`SEKKA_KEY_PASS/EAT/COMMIT_AND_FORWARD` = 0/1/2、`SEKKA_PREEDIT_EMPTY/INPUT/CONVERTED` = 0/1/2） | structure | verified | `libsekka/src/capi.rs:2274,2337,2375,2424,2803,2842,2882,2570-2765,2536`、定数 :2181-2186・:2457-2463 |
| "`cargo cinstall` がヘッダ `include/sekka/sekka.h` と pkg-config の `sekka`（`sekka.pc`）を置く" | structure | verified | `libsekka/Cargo.toml:41-46`（header・library 名 `sekka`）、sidecar の cinstall=0 の後 fcitx5-sekka が `pkg_check_modules(… sekka>=0.14.0)` で見つけてビルドできた |
| Nix の出力（`lib/libsekka.so.0.14`・`sekka.pc`・`sekka.h`・`bin/sekka-dict-tool`、x86_64-linux だけ、`nixConfig` なし） | config | verified | `libsekka/flake.nix:14`、`libsekka/.github/workflows/nix.yml:38-`（SONAME の検査）、`tools/tests/test_libsekka_flake.py` pass、版 0.14.0（`libsekka/Cargo.toml:3`） |
| GitHub Release のパッケージの表・`SHA256SUMS`・パッケージの無い版 | config | verified | `libsekka/.github/workflows/release.yml:39,71-86`、`tools/tests/test_readme_install.py` pass |
| ビルド（`cargo build --release`・`cargo test`・`cargo cinstall --release --prefix=/usr --libdir=lib`） | command | verified | sidecar で `cargo test`=0・`cargo cinstall`（prefix だけ sidecar に変更）=0 |
| "`sekka-dict-tool convert SKK-JISYO.L --output master-dict.db`"・入力は自動判別（UTF-8 → EUC-JP）・生成物は 0444・`dump` は移行も書き換えもしない | command | verified | `libsekka/bin/sekka-dict-tool.rs:12,34-52,198-210,340`、`libsekka/src/dictionary/user_dict.rs:267` |
| 移植元のファイルの一覧（`kana_romaji.rs`・`fuzzy.rs`・`roman_index.rs`・`symspell.rs`・`candidate.rs`・`conversion.rs`）と "上記以外のファイルはコードを移植していない" | structure | verified | `grep -ln Kiyoka libsekka/src/*.rs libsekka/src/*/*.rs` → ちょうどこの6ファイル（SPDX の2行目） |

## Doc: windows-sekka/docs/manual-check.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`windows-sekka (Rust, Windows)` ジョブ" "artifact `windows-sekka-x64`" | config | verified | `.github/workflows/ci.yml:174,260` |
| "M024 でパイプのプロトコルが版 2 になり" | feature | verified | `windows-sekka/protocol/src/lib.rs:35`（`PROTOCOL_VERSION: u32 = 2`） |
| "C ランタイムを静的にリンクしている（CI の `windows-sekka` ジョブが、`VCRUNTIME*` や `api-ms-win-crt-*` を import していたら落ちる）" | config | verified | `windows-sekka/.cargo/config.toml:10`（`+crt-static`）、`.github/workflows/ci.yml:210-218` |
| SKK-JISYO.L の固定コミット `14a1df7e…` と SHA256 `c791f578…`（`FetchSkkJisyo.cmake` と同じ値） | config | verified | `fcitx5-sekka/cmake/FetchSkkJisyo.cmake:30,32` |
| "サーバは自分と同じフォルダの `master-dict.db` を開き … ユーザー辞書は `%APPDATA%\Sekka\user-dict.db`" | feature | verified | `windows-sekka/server/src/paths.rs:10-25` |
| 登録が書くのは CLSID `{E33736E7-1F00-45E5-A275-BA13BCDBD607}` と日本語（LANGID 0x0411）のプロファイル「Sekka」 | config | verified | `windows-sekka/tip/src/lib.rs:46,49,54` |
| 知らせ「Sekka: 辞書サーバにつながりません（英字をそのまま入力しています）」が約5秒 | feature | verified | `windows-sekka/tip/src/client.rs:33`、`windows-sekka/tip/src/tsf/notice.rs:40` |
| "期待は、サーバの統合テスト（`server/tests/candidates.rs`）で確かめた値" | structure | verified | `windows-sekka/server/tests/candidates.rs` が存在し、sidecar の `cargo test --workspace`（81 passed）に含まれる |
| "単語登録の表示・設定・インストーラはまだ無い" | status | verified | `ls windows-sekka` に installer・設定の crate が無い（`protocol`・`server`・`testsupport`・`tip`・`tsf-testhost`）。`.project/ROADMAP.md:152,192,231`（M025〜M027 で足す予定） |
| "`windows-sekka-tsf` ジョブ（`continue-on-error: true`、ゲートに入れない）" | config | verified | `.github/workflows/ci.yml:266-274` |
| M024 の記録（2026-12-10、20行すべて 合）・M023 の確認の表と前提の記録（A1〜A9）の結果 | status | unverifiable | 作者が仮想環境（WinBoat）で手で確かめた記録で、リポジトリからは再現できない。記録の run URL（actions/runs/48338862272）を見るには GitHub へのアクセスが要る |

## Descriptive docs

次の446件は、この監査では主張を検査しない。理由は2つある（パスの行とは分けて書く）。

`AGENTS.md`・`WORKFLOW.md` は、この製品が取り込んでいる GSD Path（依存）のパイプラインの規則と手順の説明で、製品の主張ではない（役割の範囲の規則により依存の主張として除外）。

`.planning/**` と `specs/**` は、`CLAUDE.md` の構成の表と憲章が「凍結した履歴（書き換えない）」とする GSD Core・spec-kit 時代の成果物で、書かれた時点の状態の記録である。`git log` で `.planning` の最後の変更は a85a0f7（2026-11-25）、`specs` は 43aaf34（2026-10-03）で、それ以後に変わっていない。現在の製品についての主張としては読まず、書き換えもできない（fix-doc の対象にならない）ので、ここに並べる。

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
| 1 | fix-doc | "すべて推奨"（2026-12-10、define の問い 7「fix-doc（推奨）」への返答） | T004 |
| 2 | accept-drift | "すべて推奨"（2026-12-10、define の問い 8「accept-drift（推奨）: M025 の範囲外で、計測は M027 で扱う」への返答） | n/a (accept-drift) |
| 3 | accept-drift | "すべて推奨"（2026-12-10、define の問い 9「accept-drift（推奨）」への返答） | n/a (accept-drift) |
| 4 | accept-drift | "すべて推奨"（2026-12-10、define の問い 10「accept-drift（推奨）」への返答） | n/a (accept-drift) |
| 5 | accept-drift | "すべて推奨"（2026-12-10、define の問い 9「accept-drift（推奨）」への返答。#3 と同じ主張） | n/a (accept-drift) |
| 6 | accept-drift | "すべて推奨"（2026-12-10、define の問い 11「accept-drift（推奨）: 作者の記録として受け入れる」への返答） | n/a (accept-drift) |

## Remediation queue

| # | Doc | Claim | Verdict | Class | Suggested action |
|---|-----|-------|---------|-------|------------------|
| 1 | PUBLISHING.md | "`python3 tools/bump_version.py libsekka 0.14.0`"（libsekka の版を上げる「Cargo.toml・Cargo.lock。マイナー以上が変わるときは SONAME の箇所も」） | stale | fix-doc | PUBLISHING.md:115 の注に、`windows-sekka/Cargo.lock` の `sekka` の版も書き換わること（`tools/bump_version.py:9-13`）を足す |
| 2 | .specify/memory/constitution.md | "fcitx5-sekka側のオーバーヘッド … 合計5ms以下" "libsekka内のローカル処理（入力状態遷移、キャッシュ参照等）は1ms以下" | unverifiable | NEEDS-USER | 2つを分けて測る計測（空の `libsekka/benches/conversion_bench.rs` の実装など）を作るか、規定の確かめ方を決める |
| 3 | .specify/memory/constitution.md | "GitHubのブランチ保護（必須チェック）が使えない間" | unverifiable | NEEDS-USER | 作者が GitHub の設定（`gh api …/branches/master/protection`）で今も保護が無いことを確かめる |
| 4 | PUBLISHING.md | Cachix のキャッシュ `sekka` と secret `CACHIX_AUTH_TOKEN` を作者が手で用意済み、"secret が無くても `nix.yml` は失敗せず" | unverifiable | NEEDS-USER | 公開2リポジトリの Actions の run と secret の一覧で作者が確かめる |
| 5 | PUBLISHING.md | "`master` は保護されておらず、private のままでは rulesets も使えない" | unverifiable | NEEDS-USER | 3 と同じく GitHub の設定で作者が確かめる |
| 6 | windows-sekka/docs/manual-check.md | M024 の記録（2026-12-10、20行すべて 合）・M023 の確認の表と前提の記録（A1〜A9）の結果 | unverifiable | NEEDS-USER | 作者の手確認の記録としてそのまま受け入れるか（accept-drift 相当）、PR のコメントと CI の run で突き合わせる |
