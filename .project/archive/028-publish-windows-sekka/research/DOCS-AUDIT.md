# Docs Audit

Repo root: /home/yuta/Documents/sekka-fcitx5
Audited: 2026-12-12
Audited HEAD: 79c54f981b7b944c39fd604ec3f123fdf7a649ba
Alignment mode: no

## Summary

| Verdict | Count |
|---------|-------|
| verified | 69 |
| stale | 1 |
| aspirational | 0 |
| unverifiable | 0 |
| descriptive docs (no testable claims) | 447 |

Worst drift: windows-sekka/docs/manual-check.md の「署名は M028」は、ROADMAP の M028（最初の公開リリースは未署名、SignPath への申し込みは人の操作で成功基準外）と食い違い、公開ミラーの読者に M028 で署名されると思わせる。

## Doc: CLAUDE.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`windows-sekka/` … x64 と x86 の TSF の TIP と辞書サーバ … 公開ミラーはまだ無く、M028 で立ち上げる予定" | structure | verified | `windows-sekka/{tip,server,settings,installer}` が存在。`git remote -v` は origin・libsekka-public・fcitx5-sekka-public の3つだけで windows-sekka の公開リモートは無い |
| "`tools/` … `tools/mirror.sh`・`bump_version.py`・`commitlint.py`" | structure | verified | `ls tools` → bump_version.py・commitlint.py・mirror.sh・tests |
| "`SEKKA_PREFIX`（リポジトリ直下の `.sekka-prefix`）と `PKG_CONFIG_PATH` はその shellHook が設定する" | config | verified | flake.nix:60-61 |
| "(cd libsekka && cargo fmt --check)" | command | verified | サイドカーで実行 → 終了コード 0 |
| "cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON …" | command | verified | fcitx5-sekka/CMakeLists.txt:41 `option(ENABLE_TEST …)`（静的確認。ビルドは未実行） |
| "E2E は `e2e/conftest.py` の隔離ハーネス（自前の dbus-daemon、servicedir なし、… `DISPLAY`・`WAYLAND_DISPLAY` は unset）" | integration | verified | e2e/conftest.py:81・101・139-140・786-808 |
| "版上げ … `python3 tools/bump_version.py fcitx5-sekka [<X.Y.Z>] [--libsekka <X.Y.Z>] [--date YYYY-MM-DD]`" | command | verified | tools/bump_version.py:7 の usage と一致。`python3 tools/bump_version.py libsekka 0.14.0 --root …` → argparse の usage（サブコマンド libsekka・fcitx5-sekka のみ） |
| "直近に出荷した milestone の `.project/archive/<NNN>-<slug>/plan/PLAN.md` の Project verify を参照する" | structure | verified | .project/archive/027-installer-and-dictionary/plan/PLAN.md:5 に Project verify がある |
| "判定は `tools/commitlint.py` の1か所にあり、ルート CI の commitlint ジョブが呼ぶ" | integration | verified | tools/commitlint.py:36-40、.github/workflows/ci.yml:72-83。`python3 -m pytest -q tools/tests`（サイドカー）→ 239 passed |
| "(cd windows-sekka && cargo test --workspace) / cargo clippy … --target x86_64-pc-windows-msvc" | command | verified | .github/workflows/ci.yml:245-327 の windows-sekka ジョブに同じ段。サイドカーで `(cd windows-sekka && cargo fmt --check)` → 0（test・clippy は Windows の CI が正なので未実行） |

## Doc: .specify/memory/constitution.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`unsafe`ブロックはC ABI境界（`capi.rs`）に限定 … 唯一の例外は … `immutable_dict.rs`の`Mmap::map`であり、その直前に`// SAFETY:`" | structure | verified | `grep -rn unsafe libsekka/src`（capi.rs 以外）→ immutable_dict.rs:72 の `Mmap::map` だけ。SAFETY は同ファイル:51 から続くコメント |
| "libsekkaの`#[cfg(windows)]`のコードは、安全なstdのAPIに限らなければならない" | structure | verified | `grep -A20 'cfg(windows)' libsekka/src` に unsafe は0件 |
| "windows-sekkaの`unsafe`ブロック … 各ブロックの直前に … `// SAFETY:`コメント" | structure | verified | `unsafe {` 343 件。SAFETY の無い3件（tip/src/tsf/mod.rs:226・689、tsf-testhost/src/host/mod.rs:921）はいずれも直前の行の SAFETY の付いた連鎖の続き |
| "windows-sekkaのTIPのCOMのメソッドは、パニックを捕捉して失敗のHRESULTに変えなければならない" | feature | verified | windows-sekka/tip/src/dll.rs:15・53（`catch_unwind` → `E_FAIL`） |
| "FFI関数でのパニックは禁止する … `catch_unwind`等でパニックを捕捉" | feature | verified | libsekka/src/capi.rs に `catch_unwind` 54 件 |
| "fcitx5-sekkaのCMakeはfcitx5のCMakeモジュール（`Fcitx5CompilerSettings.cmake`等）を活用" / "`-Wall -Wextra -Werror`" | config | verified | fcitx5-sekka/CMakeLists.txt:31・33 |
| "TIPは自前の小さなポップアップ（owned window、`WS_EX_TOOLWINDOW \| WS_EX_TOPMOST \| WS_EX_NOACTIVATE` …）" | feature | verified | windows-sekka/tip/src/tsf/notice.rs:8-9・101 |
| "`ITfCandidateListUIElement`の実装" | feature | verified | windows-sekka/tip/src/tsf/candidate_ui.rs:14・37 |
| "計測するテスト: `e2e/test_rss_budget.py`" | structure | verified | `ls e2e/test_rss_budget.py` → 存在 |
| "品質ゲート: windows-sekka … `windows-latest` で x64 の辞書サーバと x64・x86 の TIP をビルド … 統合テスト（パイプで打鍵表、AppContainer からの接続）" | integration | verified | .github/workflows/ci.yml:210-333（build release・x86 TIP・`cargo test --workspace`）、windows-sekka/server/tests/appcontainer.rs |
| "品質ゲート: libsekka の Windows 行（`windows-latest` で fmt・clippy・build --release・test）" | integration | verified | .github/workflows/ci.yml:187-206 |
| "TSFを通すテスト用ホストのテストは、`windows-latest`で安定して動くときだけゲートに入れる" | status | verified | .github/workflows/ci.yml:401-414 `windows-sekka-tsf` は `continue-on-error: true`（ゲート外） |
| "設定exe（設定ファイルと設定のダイアログ）はM026で、インストーラ（Inno Setupのsetup.exe）はM027で加えた。公開ミラーはまだ無く、M028で立ち上げる予定" | status | verified | windows-sekka/settings・windows-sekka/installer/sekka.iss が存在。公開リモートに windows-sekka が無い（`git remote -v`） |
| "Windows … 計測はM027で行い、初回の実測の後にLinuxと同じく5MB刻みで見直す" | status | verified | windows-sekka/docs/manual-check.md:1007-1010 に M027 の実測 `sum_kib=43876`（5MB 刻みの切り上げは 45MB で、上限 45MB と一致） |
| "ルートCIのcommitlintジョブで強制する" | integration | verified | .github/workflows/ci.yml:72-83 |

## Doc: PUBLISHING.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "公開しているのは2つのサブディレクトリだけ（`libsekka/`→`YuSabo90002/libsekka`、`fcitx5-sekka/`→`YuSabo90002/fcitx5-sekka`）" | integration | verified | `git remote -v` → libsekka-public・fcitx5-sekka-public だけ |
| "ローカルブランチ `pub/libsekka`、`pub/fcitx5-sekka` は公開リポジトリの現在の先頭を指す" | status | verified | `git show-ref` の pub/libsekka 9f1c230・pub/fcitx5-sekka 89f7a38 が `git ls-remote` の各公開 master と一致 |
| "`git rev-list --max-parents=0 pub/libsekka`   # 公開リポジトリのルート commit" | command | verified | 実行 → ae9257e（1件） |
| "`tools/mirror.sh <name> [--messages <dir>] [--push]`（引数の順は問わない）" | command | verified | tools/mirror.sh:4・28-46 |
| "再生するものが無ければ `nothing new to replay` と出る" | feature | verified | tools/mirror.sh に該当メッセージ（grep 一致） |
| "`# GITHUB_ACTION_BUILD_SEKKA_VERSION=<版>` … `fcitx5-sekka/flake.nix` の入力 `libsekka` のタグ（`v<版>`）" | config | verified | fcitx5-sekka/CMakeLists.txt:28 `=0.14.0`、fcitx5-sekka/flake.nix:7 `v0.14.0` |
| ".deb・.rpm の依存の上限は … `bin/sekka_version.sh --upper-bound` で計算する" | feature | verified | fcitx5-sekka/bin/sekka_version.sh:5-19、fcitx5-sekka/packaging/build-packages.sh:95-101 |
| "`python3 tools/bump_version.py libsekka 0.14.0`（Cargo.toml・Cargo.lock と windows-sekka/Cargo.lock の sekka の版。マイナー以上が変わるときは SONAME の箇所も）" | command | verified | tools/bump_version.py:10-15・41-43・162-178 |
| "`--libsekka` で依存を上げると `fcitx5-sekka/flake.lock` を消す。公開までモノレポに lock は無い" | status | verified | tools/bump_version.py:19・52。`ls fcitx5-sekka/flake.lock` → 無い（0.14.0 に上げた後・未公開） |
| "`release.yml` が … Ubuntu 26.04・Fedora 44・Fedora 45 のコンテナでパッケージを作り … `SHA256SUMS` を添付 … 本文は各サブツリーの `.github/release-notes.md`" | integration | verified | libsekka/.github/workflows/release.yml:39・71-86、fcitx5-sekka/.github/workflows/release.yml:41・84-99 |
| "`nix.yml` がタグのツリーを `nix build` し、結果を Cachix の `sekka` へ push する（`master` への push でも動く）… secret が無くても失敗しない" | integration | verified | libsekka/.github/workflows/nix.yml:3-31（branches master・tags v*、`authToken: secrets.CACHIX_AUTH_TOKEN`） |
| "`bin/check_libsekka_tag.sh` は `flake.nix` のタグと `flake.lock` の … が一致すれば 0" | feature | verified | fcitx5-sekka/bin/check_libsekka_tag.sh が存在、fcitx5-sekka/flake.nix:6 のコメント |

## Doc: fcitx5-sekka/.github/release-notes.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "Ubuntu 26.04 LTS `fcitx5-sekka_<v>-1.ubuntu26.04_amd64.deb` / Fedora 44・45 `…-1.fc44/fc45.x86_64.rpm`" | integration | verified | fcitx5-sekka/packaging/build-packages.sh:21-22・75-87、release.yml:41 |
| "against that release's own fcitx5 (5.1.13 or later is required)" | config | verified | fcitx5-sekka/CMakeLists.txt:17 `find_package(Fcitx5Core 5.1.13 REQUIRED)` |
| "install the source and license of the dictionary as `/usr/share/doc/fcitx5-sekka/LICENSE.dictionary`" | feature | verified | fcitx5-sekka/packaging/LICENSE.dictionary が存在、nfpm.yaml で同梱 |

## Doc: fcitx5-sekka/README.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`KAnji` + Ctrl-J → 漢字（Shift を押しすぎたときの救済）" | feature | verified | e2e/test_uppercase_rescue.py、libsekka/src/conversion.rs の `KAnji` テスト |
| "SandS と sticky shift" / "ヒントによる候補の絞り込み" | feature | verified | e2e/test_sands_sticky.py・e2e/test_hint_narrowing.py、libsekka/src/key_options.rs:40・170-181 |
| "`packages.x86_64-linux.default` … `fcitx5-with-sekka` … x86_64-linux 以外のシステムには出力が無い" | config | verified | fcitx5-sekka/flake.nix:15・113 |
| "Nix のパッケージでは `share/doc/fcitx5-sekka/DICTIONARY`" | feature | verified | fcitx5-sekka/flake.nix:39・85 |
| "fcitx5 5.1.13 以降" | config | verified | fcitx5-sekka/CMakeLists.txt:17 |
| "`-DSEKKA_BUILD_DICT=ON` … `-DSEKKA_SKKJISYO_SOURCE=<取得済みSKK-JISYO.Lのパス>`" | config | verified | fcitx5-sekka/cmake/FetchSkkJisyo.cmake:4・36-62 |
| "設定: 変換キー `Control+j`・SandS OFF・StickyShiftKey 空・HintKey `semicolon`・SelectionKeys `asdfjkl`/`1234567890`・CandidateLayout `Vertical`/`Horizontal`" | config | verified | fcitx5-sekka/src/sekkaconfig.h:27・36-37・67-95 |

## Doc: fcitx5-sekka/README.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| 日本語版 README.md と同じ内容（憲章の README.en.md の規定） | structure | verified | 見出し 15・表の行 45・コードブロック 24 が README.md と一致。最後の変更は両方とも cdf3fc9 |
| "Configuration defaults (Control+j, SandS off, semicolon, asdfjkl, Vertical)" | config | verified | fcitx5-sekka/src/sekkaconfig.h:27・36-37・67-95 |

## Doc: libsekka/.github/release-notes.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`libsekka_<version>-1.ubuntu26.04_amd64.deb` / `libsekka-<version>-1.fc44/fc45.x86_64.rpm`" | integration | verified | libsekka/packaging/build-packages.sh:14-15・60-72 |
| "Any architecture other than x86_64" にパッケージが無い | integration | verified | libsekka/.github/workflows/release.yml:39（x86_64 の3コンテナだけ） |

## Doc: libsekka/README.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`FORMAT_VERSION = 2`" | structure | verified | libsekka/src/dictionary/dict_format.rs:68 |
| "SKK-JISYO.L 全体で 175,789 キー / 約 36.6 MB" | feature | verified | 既存の `master-dict.db`（/home/yuta/sekka-win-test/master-dict.db）のヘッダ: magic SEKKADI1・版 2・件数 175789、サイズ 36,597,042 B |
| "`int sekka_context_set_trigger_keys(SekkaContextFfi *ctx, const uint32_t *keys, uintptr_t count);`" | integration | verified | libsekka/src/capi.rs:2289-2293（`*const u32`・`usize`） |
| "`sekka_context_new` で作って `sekka_context_free` で解く … `sekka_free_string`" | integration | verified | libsekka/src/capi.rs:861・888・1086 |
| "`packages.x86_64-linux.default` … x86_64-linux 以外のシステムには出力が無い … この flake は `nixConfig` を持たない" | config | verified | libsekka/flake.nix:14、`grep nixConfig libsekka/flake.nix` → 0件 |
| "`sekka-dict-tool convert SKK-JISYO.L --output master-dict.db` / `sekka-dict-tool dump …`" | command | verified | libsekka/Cargo.toml:17-19、libsekka/bin/sekka-dict-tool.rs:12・34-40 |

## Doc: libsekka/README.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| 日本語版 README.md と同じ内容（憲章の README.en.md の規定） | structure | verified | 見出しの段 17 個が同じ並び、表の行 14・コードブロック 24・`sekka_*` の名前 33 種が一致。最後の変更は両方とも 1a25348 |
| "`FORMAT_VERSION = 2`" | structure | verified | libsekka/src/dictionary/dict_format.rs:68 |

## Doc: windows-sekka/docs/manual-check.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "artifact `windows-sekka-setup` … 中身は `sekka-<windows-sekka の版>-setup.exe`（いまは `sekka-0.1.0-setup.exe`）" | integration | verified | .github/workflows/ci.yml:397、windows-sekka/installer/sekka.iss:50 `OutputBaseFilename=sekka-{#AppVersion}-setup`、windows-sekka/Cargo.toml:6 `version = "0.1.0"` |
| "M027 でパイプのプロトコルが版 5 になった" | status | verified | windows-sekka/protocol/src/lib.rs:42 `PROTOCOL_VERSION: u32 = 5` |
| "`sekka_tip.dll` と `sekka-server.exe` は C ランタイムを静的にリンクしている（CI … `VCRUNTIME*` や `api-ms-win-crt-*` を import していたら落ちる）" | integration | verified | .github/workflows/ci.yml:272 の段 |
| "準備 9 の診断アプリ（`sekka-imm-probe.exe`）は … artifact `windows-sekka-x86` から取る" | integration | verified | .github/workflows/ci.yml:343-349 |
| "未署名のため（署名は M028）" | status | stale | manual-check.md:59。.project/ROADMAP.md の M028 の Scope は「最初の公開リリースは未署名で出す。公開の後に SignPath Foundation … を申し込む（人の操作）。通った後の CI での署名はこの program の成功基準に入れない」で、M028 で署名されるとは限らない |
| "program の SYNTHESIS（`.project/SYNTHESIS.md`）のどの決定" を書く | structure | verified | モノレポの .project/SYNTHESIS.md が存在（公開ミラーには `.project/` が出ないので、ミラーでは辿れない参照になる） |

## Doc: windows-sekka/docs/settings.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "項目は fcitx5-sekka と同じ8つで、名前と既定値も同じ" | config | verified | windows-sekka/config/src/lib.rs:165-172・394-398 の8項目、fcitx5-sekka/src/sekkaconfig.h:50-95 |
| "変換キー … 1〜16個" | config | verified | windows-sekka/config/src/lib.rs:31・345-347 |
| "`--master-dict`・`--user-dict` … `--settings PATH`" | command | verified | windows-sekka/server/src/cli.rs:84-86 |
| "`sekka-settings.exe` は、GitHub Actions の run の artifact `windows-sekka-x64` に入っている" | integration | verified | .github/workflows/ci.yml:335-342（`target/release/*.exe`） |
| "窓のタイトルは「Sekka の設定」… スタートメニューの「Sekka の設定」" | feature | verified | windows-sekka/settings/settings.rc・windows-sekka/installer/sekka.iss に「Sekka の設定」 |

## Descriptive docs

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

範囲の理由: `.claude/CLAUDE.md`・`AGENTS.md`・`WORKFLOW.md` は、このアプリケーションが入れている GSD Path のパイプラインの規則と内部の記述で、依存の主張として監査の範囲外とした（製品のコマンド・設定の主張を含まない）。`.planning/**`（GSD Core 時代）と `specs/**`（spec-kit 時代）は、CLAUDE.md と憲章が「凍結した履歴（書き換えない）」と定める当時の計画・記録で、記述はその時点の状態の記録であり、今の製品に対して検査できる主張として扱わない。

観察（監査の対象外、M028 の参考）: windows-sekka の各クレートは libsekka を `tag = "v0.13.0"` の git 依存で張っているが（windows-sekka/config/Cargo.toml:14 ほか）、モノレポの libsekka は 0.14.0（libsekka/Cargo.toml:3）で、ルートの .cargo/config.toml の `[patch]` が手元の libsekka に差し替えている。ミラーした木の単独ビルドでは v0.13.0 が使われる。また windows-sekka/docs の2つの文書は、内部の milestone 番号（M023〜M027）・sekka-workspace の CI の run・モノレポの `.project/SYNTHESIS.md` を参照している。

## User rulings

| Queue # | Ruling | User's words | Planned |
|---------|--------|--------------|---------|
| 1 | fix-doc | 「1a 2a 3a 4a 5a 6 はい 7a」（2026-12-12、5a: 手順書はそのまま公開し、署名の行だけ直す） | T005 |

## Remediation queue

| # | Doc | Claim | Verdict | Class | Suggested action |
|---|-----|-------|---------|-------|------------------|
| 1 | windows-sekka/docs/manual-check.md | "未署名のため（署名は M028）" | stale | fix-doc | 署名の予定を ROADMAP の M028 に合わせ（最初の公開リリースは未署名、署名は SignPath の審査の後）、M028 の README の未署名の節と一致させる |
