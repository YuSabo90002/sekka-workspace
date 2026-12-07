# Docs Audit

<!-- Written by the docs auditor (/gsd-path-docs-audit or /gsd-path-inspect).
     Every verdict carries evidence; a verdict without evidence is a defect. -->

Repo root: /home/yuta/Documents/sekka-fcitx5
Audited: 2026-12-08
Audited HEAD: 95da0edee163d3b5587f75db851a2e44dec2bf76
Alignment mode: no

## Summary

| Verdict | Count |
|---------|-------|
| verified | 98 |
| stale | 2 |
| aspirational | 0 |
| unverifiable | 2 |
| descriptive docs (no testable claims) | 447 |

Worst drift: 憲章の性能要件のうち「fcitx5-sekka側のオーバーヘッド5ms以下・libsekka内1ms以下」は区間ごとに測るテストもベンチも無く、MUST として書かれているのに確かめる手段が無い（ほかに、`tools/` の説明が版上げの `bump_version.py` を落としている）。

## Doc: .specify/memory/constitution.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "libsekka/src/lib.rs・capi.rs、fcitx5-sekka/src/sekka.h・sekka.cpp、test/、CMakeLists.txt" | structure | verified | `ls libsekka/src fcitx5-sekka/src fcitx5-sekka/test` に該当ファイルあり |
| "tools/ 公開ミラー用のスクリプト・commitlint" | structure | stale | `ls tools` → `bump_version.py` もある（版上げ、公開しない）。構成図に載っていない |
| "`unsafe`ブロックはC ABI境界（`capi.rs`）に限定 … 唯一の例外は `immutable_dict.rs` の `Mmap::map`（`// SAFETY:` 付き）" | structure | verified | `grep -rln unsafe libsekka/src` → capi.rs・immutable_dict.rs・dict_format.rs。dict_format.rs:51・53・507 は「unsafe を含まない」というコメント。immutable_dict.rs の `unsafe` は :63 の1か所で直前 :49 に `// SAFETY:` |
| "コンパイラ警告は`-Wall -Wextra -Werror`"・"`Fcitx5CompilerSettings.cmake`等を活用" | config | verified | fcitx5-sekka/CMakeLists.txt:31（Fcitx5CompilerSettings.cmake の include）・:33 `add_compile_options(-Wall -Wextra -Werror)` |
| "cbindgen + cargo-c、pkg-config、`pkg_check_modules()`で検出" | integration | verified | libsekka/cbindgen.toml、libsekka/Cargo.toml:40-46（`package.metadata.capi`）、fcitx5-sekka/CMakeLists.txt:29 `pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.13.0)` |
| "関数名は`sekka_`プレフィックス・不透明型は`SekkaXxxFfi`" | structure | verified | capi.rs の `extern "C" fn` 33 個はすべて `sekka_` 始まり（それ以外は grep で0件）。公開構造体は `SekkaContextFfi`・`SekkaDictionaryFfi` |
| "すべてのFFI関数は`catch_unwind`等でパニックを捕捉" | feature | verified | `grep -c catch_unwind libsekka/src/capi.rs` → 36（FFI 関数 33 個） |
| "C ABI関数は、`capi.rs`の単体テスト … で検証" | structure | verified | libsekka/src/capi.rs:2137 `#[cfg(test)]` |
| "設定管理はfcitx5の設定フレームワーク … エラー状態は標準通知" | integration | verified | fcitx5-sekka/src/sekkaconfig.h:40 `FCITX_CONFIGURATION(`、fcitx5-sekka/src/sekka.cpp:634（notifications アドオンで辞書エラーを通知） |
| "変換キーはユーザーが設定可能" | config | verified | fcitx5-sekka/src/sekkaconfig.h `TriggerKey`（既定 `Control+j`） |
| "エンドツーエンド遅延 … 100ms以下" | feature | verified | e2e/test_latency.py:24 `LATENCY_BUDGET_MS = 100.0`。ledger `8372c14` の project Verify（M022 FINAL.md:60、exit 0、e2e `398 passed`）。`git diff --name-only 8372c14 95da0ed` は `.project/` だけ |
| "起動時間 … 200msを超えてはならない。辞書の遅延ロードを許容" | feature | verified | fcitx5-sekka/src/sekka-addon.conf.in.in:7 `OnDemand=True`、e2e/test_startup_timing.py:170 が Sekka 有無の差 ≤10ms を assert。ledger `8372c14` の project Verify（M022 FINAL.md:60、exit 0、e2e `398 passed`）。`git diff --name-only 8372c14 95da0ed` は `.project/` だけ |
| "fcitx5-sekka側のオーバーヘッド … 5ms以下・libsekka内のローカル処理 … 1ms以下" | feature | unverifiable | 2つの区間を分けて測るテスト・ベンチが無い（e2e/test_latency.py・e2e/test_full_dict_latency.py・libsekka/benches/conversion_bench.rs を `5ms`・`1ms` で grep して0件）。区間ごとの計測があれば確かめられる |
| "計測するテスト: `e2e/test_rss_budget.py`（VmRSSを`[RSS]`の行に出す。記録専用）" | structure | verified | e2e/test_rss_budget.py:5（`enable_addons=("keyboard","dbus",…`）・:107 `print(f"\n[RSS] …`） |
| "品質ゲート: fmt・clippy・build・test・-Werror・e2e・commitlint をCIで強制。clang-format・clang-tidyはCIのゲートではない" | integration | verified | .github/workflows/ci.yml:23・25・27・29（cargo）・:75（commitlint）・:112（e2e）。fcitx5-sekka は CMakeLists.txt:33 の -Werror でビルド。ci.yml に clang-format・clang-tidy は無い（grep 0件） |
| "CIパイプラインはマージ前に通過しなければならない（MUST）" | integration | unverifiable | `gh api repos/YuSabo90002/sekka-workspace/branches/master --jq .protected` → `false`。PUBLISHING.md:46-48 も必須チェックで強制できないと書く。各 PR が CI 通過後に merge されたかは PR ごとの checks 履歴が要る（PUBLISHING.md:41 は PR #18 が CI 前に merge されたと記録） |
| "**Version**: 6.1.0 … **Last Amended**: 2026-11-28" | status | verified | `git log -1 --date=short -- .specify/memory/constitution.md` → 2026-11-28 |

## Doc: CLAUDE.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`libsekka/` … C ABI。公開ミラーあり" | structure | verified | `libsekka/src/capi.rs` あり。`git rev-parse --short pub/libsekka` と `libsekka-public/master` がどちらも `9f1c230` |
| "`tools/` 公開ミラー用のスクリプト（`tools/mirror.sh`、手順は `PUBLISHING.md`）" | structure | stale | `ls tools` → `bump_version.py`・`commitlint.py`・`mirror.sh`・`tests`。版上げ（`bump_version.py`）と commitlint はミラー用ではない（同じ文書の CLAUDE.md:49-52・63 は両者に触れる） |
| "`.planning/`・`specs/` … 凍結した履歴（書き換えない）" | status | verified | `git log -3 -- .planning specs` の最新は `a85a0f7`（2026-11-25、T003 が古い成果物を削除）。それ以降の変更なし |
| "`SEKKA_PREFIX`（`.sekka-prefix`）と `PKG_CONFIG_PATH` はその shellHook が設定する" | config | verified | flake.nix:60-61 が `SEKKA_PREFIX=…/.sekka-prefix` と `PKG_CONFIG_PATH=$SEKKA_PREFIX/lib/pkgconfig…` を export |
| "cargo build/cinstall/test/clippy/fmt、cmake・ctest、`(cd e2e && pytest)`" | command | verified | ledger `8372c14` の project Verify（M022 FINAL.md:60、exit 0、e2e `398 passed`）。`git diff --name-only 8372c14 95da0ed` は `.project/` だけ。コマンド列は .project/archive/022-release-process-0-13-0/plan/PLAN.md:5 に同じ順で入っている |
| "計画の無い期間は … archive/<NNN>-<slug>/plan/PLAN.md の Project verify を参照する" | structure | verified | `.project/` に `plan/` が無い（`ls .project` → LESSONS.md・STATE.md・archive）。.project/archive/022-release-process-0-13-0/plan/PLAN.md:5 に `Project verify:` 行 |
| "`python3 tools/bump_version.py libsekka <X.Y.Z>` … コミット・push・タグはしない" | command | verified | sidecar で `python3 tools/bump_version.py libsekka 0.13.0` → rc=1「今の版 0.13.0 より新しくない（何も書き換えていない）」、`… libsekka abc` → rc=1「X.Y.Z の形ではない」。tools/bump_version.py:7 に fcitx5-sekka の usage。tools/bump_version.py を `subprocess`・`os.system` で grep して該当なし |
| "E2E は `e2e/conftest.py` の隔離ハーネス（自前の dbus-daemon、servicedir なし、`DISPLAY`・`WAYLAND_DISPLAY` は unset）" | integration | verified | e2e/conftest.py:1（隔離 dbus-daemon）・:81（`_DISPLAY_VARS`）・:101（servicedir を書かない）・:139。e2e/*.py の `dbus-run-session` はコメントの禁止の記述だけ |
| "`T###:`・`plan:`・`ship:`・`integrate:` も通る。判定は `tools/commitlint.py` の1か所" | integration | verified | tools/commitlint.py:35 `PIPELINE_TYPES = ("plan", "ship", "integrate")`・:39 `T[0-9]{3}`。.github/workflows/ci.yml:75 が `python3 tools/commitlint.py` を呼ぶ |
| "公開ミラーに出るメッセージは英語。`tools/mirror.sh --messages <dir>` で渡す" | integration | verified | tools/mirror.sh:4（usage）・:19・:99（非 ASCII でメッセージファイルが無いと止まる） |

## Doc: PUBLISHING.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`libsekka/` → `YuSabo90002/libsekka`、`fcitx5-sekka/` → `YuSabo90002/fcitx5-sekka`" | integration | verified | `git remote -v` → `libsekka-public https://github.com/YuSabo90002/libsekka.git`・`fcitx5-sekka-public https://github.com/YuSabo90002/fcitx5-sekka.git` |
| "`pub/libsekka`、`pub/fcitx5-sekka` は公開リポジトリの現在の先頭を指す" | status | verified | `git rev-parse --short pub/libsekka` = `libsekka-public/master` = `9f1c230`、`pub/fcitx5-sekka` = `fcitx5-sekka-public/master` = `89f7a38`（リモート追跡ブランチでの比較） |
| "`git rev-list --max-parents=0 pub/libsekka` … `git rev-parse mirror/libsekka`" | command | verified | sidecar で実行。ルートは各1本（`ae9257e…`・`e20bfa6…`）、タグ `mirror/libsekka`・`mirror/fcitx5-sekka` あり。`git log mirror/<name>..95da0ed -- <name>` はどちらも0行 |
| "`tools/mirror.sh <name> [--messages <dir>] [--push]`（引数の順は問わない）" | command | verified | tools/mirror.sh:4・:28-52（usage と順不同の引数解析） |
| "author 名・メール・author date は元のコミットのまま写す" | feature | verified | tools/mirror.sh:124-127（`GIT_AUTHOR_NAME/EMAIL/DATE` を元コミットから） |
| "元のメッセージに ASCII 以外の文字 … またはファイルが空なら … 0 以外で終わる" | feature | verified | tools/mirror.sh:19・:99 |
| "`pub/<name>` の tree と一致するところから再開 … `nothing new to replay`" | feature | verified | tools/mirror.sh:69-76・:134 |
| "`--push` を付けたときだけ公開リポジトリへ push し、`mirror/<name>` タグを進める" | feature | verified | tools/mirror.sh:142-147 |
| "`GITHUB_ACTION_BUILD_SEKKA_VERSION` が `pkg_check_modules` の下限、`flake.nix` のタグ、.deb・.rpm の下限になる" | config | verified | fcitx5-sekka/CMakeLists.txt:28-29（0.13.0、`sekka>=0.13.0`）、fcitx5-sekka/flake.nix:7（`v0.13.0`）、M022 FINAL.md:32（nfpm.yaml:39-40・63-64） |
| "上限は `bin/sekka_version.sh --upper-bound` で計算（`0.13.0` なら `<< 0.14`）" | command | verified | sidecar の fcitx5-sekka で `./bin/sekka_version.sh` → `0.13.0`、`--upper-bound` → `0.14`。fcitx5-sekka/packaging/build-packages.sh:95 |
| "libsekka のマイナー版を上げると SONAME が変わる（例 `libsekka.so.0.13`）" | feature | verified | M022 FINAL.md:14（`readelf` → `SONAME [libsekka.so.0.13]`）。libsekka/Cargo.toml:3 `version = "0.13.0"` |
| "版が `X.Y.Z` の形でない・今と同じかより古いときは、何も書き換えずに … 0 以外で終わる" | command | verified | sidecar で実行: `0.13.0` → rc=1、`abc` → rc=1、`git status --short` は空 |
| "metainfo の `<releases>` の直後に新しい `<release>` 行（`--date`、無ければ今日）" | feature | verified | tools/bump_version.py:173-202 |
| "`--libsekka` で依存を上げると `fcitx5-sekka/flake.lock` を消す" | feature | verified | tools/bump_version.py:16・:48・:117 |
| "モノレポの CI は fcitx5-sekka の flake を `--override-input libsekka ./libsekka` でビルド" | integration | verified | .github/workflows/ci.yml:127-129 |
| "`bin/check_libsekka_tag.sh` は … 一致すれば 0 で終わる" | command | verified | sidecar の fcitx5-sekka で `./bin/check_libsekka_tag.sh` → rc=0（flake.lock 無し）。スクリプトは flake.nix と flake.lock の `nodes.libsekka.original.ref` を比べる |
| "依存を上げていなければ `master` に lock が残っている" | status | verified | `git log -3 origin/master` → `af62f6f`（PR #23）が `fcitx5-sekka/flake.lock` を追加。監査した HEAD `95da0ed` には無い（公開前の版上げ直後の状態で、同節の説明どおり） |
| "secret が無くても `nix.yml` は失敗せず、Cachix へ push しないだけ" | integration | verified | libsekka/.github/workflows/nix.yml:26-32・fcitx5-sekka/.github/workflows/nix.yml:32-38（`authToken: ${{ secrets.CACHIX_AUTH_TOKEN }}`、空の secret を想定したコメント、`skipPush`） |
| "`nix.yml` … `master` への push でも動く"・"`v*` のタグの push … 公開 CI が動く" | integration | verified | libsekka/.github/workflows/nix.yml:7-8・fcitx5-sekka/.github/workflows/nix.yml:8-9（`branches: [master]`・`tags: ["v*"]`）、両 release.yml:7 |
| "`release.yml` がタグの版を照らし … Ubuntu 26.04・Fedora 44・Fedora 45 … `SHA256SUMS` … 本文は `.github/release-notes.md`" | integration | verified | libsekka/.github/workflows/release.yml:18-28（Cargo.toml と比較）・:39・:74・:82。fcitx5-sekka/.github/workflows/release.yml:30（check_libsekka_tag.sh）・:41・:87・:95 |
| "同じタグで workflow を再実行しても … Release も添付も重複しない" | integration | verified | fcitx5-sekka/.github/workflows/release.yml:89-92 のコメントと `softprops/action-gh-release@v3`（既存 Release を更新、`overwrite_files` 既定 true） |
| "`master` は保護されておらず" | status | verified | `gh api repos/YuSabo90002/sekka-workspace/branches/master --jq .protected` → `false` |

## Doc: fcitx5-sekka/.github/release-notes.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "The packages contain the addon and the master dictionary generated from SKK-JISYO.L" | structure | verified | fcitx5-sekka/packaging/nfpm.yaml:59-60・:83-84、fcitx5-sekka/CMakeLists.txt:57（パッケージのビルドで SEKKA_BUILD_DICT） |
| "built for x86_64 only … (5.1.13 or later is required)" | integration | verified | fcitx5-sekka/.github/workflows/release.yml:36・:41、fcitx5-sekka/CMakeLists.txt:17 `find_package(Fcitx5Core 5.1.13 REQUIRED)` |
| "fcitx5-sekka 0.13.0 requires libsekka 0.13.0 or later and earlier than 0.14" | config | verified | `./bin/sekka_version.sh --upper-bound` → `0.14`、CMakeLists.txt:28 |
| "`SHA256SUMS`" | integration | verified | fcitx5-sekka/.github/workflows/release.yml:84-88・:99 |
| "master dictionary (`/usr/share/fcitx5/sekka/master-dict.db`) … `/usr/share/doc/fcitx5-sekka/LICENSE.dictionary`" | structure | verified | fcitx5-sekka/packaging/nfpm.yaml:59-60・:83-84 |

## Doc: fcitx5-sekka/README.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "Usage / Installation / Dependencies / Building / Configuration … (English edition of README.md)" | structure | verified | 見出し15個が README.md と同じ並び。ASCII のバッククォート語の集合の差分は訳したプレースホルダ（`<fcitx5-sekka-version>` など）だけ |
| "packages.x86_64-linux.default … fcitx5-with-sekka" | structure | verified | fcitx5-sekka/flake.nix:15・:113 |
| "fcitx5-sekka 0.13.0 requires libsekka 0.13.0 or later and earlier than 0.14" | config | verified | `./bin/sekka_version.sh --upper-bound` → `0.14`、fcitx5-sekka/CMakeLists.txt:28 |
| "Configuration defaults (Control+j, asdfjkl, Vertical, semicolon)" | config | verified | fcitx5-sekka/src/sekkaconfig.h（TriggerKey・SelectionKeys・CandidateLayout・HintKey の既定） |

## Doc: fcitx5-sekka/README.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "大文字の位置が変換の種類を決める（`Kanji`・`kanJi`・`OkonaU`・`KAnji` 救済）" | feature | verified | e2e/test_uppercase_patterns.py・e2e/test_uppercase_rescue.py。ledger `8372c14` の project Verify（M022 FINAL.md:60、exit 0、e2e `398 passed`）。`git diff --name-only 8372c14 95da0ed` は `.project/` だけ |
| "Ctrl-J は状態によって3つの意味 … 候補ウィンドウのラベル・ページ送り" | feature | verified | e2e/test_key_operations.py・e2e/test_candidate_paging.py・fcitx5-sekka/test/selection_keys_test.cpp。ledger `8372c14` の project Verify（M022 FINAL.md:60、exit 0、e2e `398 passed`）。`git diff --name-only 8372c14 95da0ed` は `.project/` だけ |
| "Ctrl-U でひらがな、Ctrl-I・Ctrl-K でカタカナ … 候補ウィンドウを開かずに" | feature | verified | e2e/test_staged_kana_switch.py。ledger `8372c14` の project Verify（M022 FINAL.md:60、exit 0、e2e `398 passed`）。`git diff --name-only 8372c14 95da0ed` は `.project/` だけ |
| "`wi` / `we` は 0.5.0 から「うぃ」「うぇ」 … `yi`／`wye`" | feature | verified | libsekka/src/romaji.rs:359-360（`wi`→うぃ・`we`→うぇ）・:507・:509（`yi`→ゐ・`wye`→ゑ） |
| "`/` … `Linux/Nihongo` + Ctrl-J → Linux日本語" | feature | verified | e2e/test_slash_separator.py。ledger `8372c14` の project Verify（M022 FINAL.md:60、exit 0、e2e `398 passed`）。`git diff --name-only 8372c14 95da0ed` は `.project/` だけ |
| "接頭辞・接尾辞は SKK と同じく `>` を付けて打つ" | feature | verified | e2e/test_affix_input.py。ledger `8372c14` の project Verify（M022 FINAL.md:60、exit 0、e2e `398 passed`）。`git diff --name-only 8372c14 95da0ed` は `.project/` だけ |
| "Ctrl-J を押してから30秒の間は … `[日本語]`" | feature | verified | libsekka/src/context.rs:406 `GUIDE_WINDOW: Duration = Duration::from_secs(30)`、e2e/test_realtime_guide.py |
| "Ctrl-R を押すと、単語登録に入る … ← → Home End" | feature | verified | e2e/test_word_registration.py・e2e/test_registration_cursor.py。ledger `8372c14` の project Verify（M022 FINAL.md:60、exit 0、e2e `398 passed`）。`git diff --name-only 8372c14 95da0ed` は `.project/` だけ |
| "Alt を押したまま印字できるキーを打つと、Alt を外した文字として確定" | feature | verified | e2e/test_alt_passthrough.py。ledger `8372c14` の project Verify（M022 FINAL.md:60、exit 0、e2e `398 passed`）。`git diff --name-only 8372c14 95da0ed` は `.project/` だけ |
| "SandS と sticky shift … 既定は OFF" | feature | verified | fcitx5-sekka/src/sekkaconfig.h（`SandS` 既定 false、`StickyShiftKey` 既定 `fcitx::Key()`）、e2e/test_sands_sticky.py |
| "ヒントによる候補の絞り込み（`HintKey`、既定は `;`）" | feature | verified | fcitx5-sekka/src/sekkaconfig.h `HintKey` 既定 `semicolon`、e2e/test_hint_narrowing.py・e2e/test_hint_after_conversion.py |
| "`packages.x86_64-linux.default` … `fcitx5-with-sekka` … x86_64-linux 以外には出力が無い" | structure | verified | fcitx5-sekka/flake.nix:15 `system = "x86_64-linux"`・:113 `fcitx5-with-sekka` |
| "この flake は `nixConfig` を持たない" | config | verified | `grep -n nixConfig fcitx5-sekka/flake.nix` → 0件 |
| "`fcitx5-sekka_<版>-1.ubuntu26.04_amd64.deb`・`fcitx5-sekka-<版>-1.fc44.x86_64.rpm`" | structure | verified | fcitx5-sekka/packaging/build-packages.sh:21-22・:199・:202 |
| "fcitx5-sekka `0.13.0` は libsekka `0.13.0` 以上 `0.14` 未満を求める" | config | verified | `./bin/sekka_version.sh --upper-bound` → `0.14`、CMakeLists.txt:28。M022 FINAL.md:32（nfpm.yaml の依存行） |
| "辞書は `/usr/share/fcitx5/sekka/master-dict.db`、出典とライセンスは `/usr/share/doc/fcitx5-sekka/LICENSE.dictionary`" | structure | verified | fcitx5-sekka/packaging/nfpm.yaml:59-60・:83-84 |
| "fcitx5 5.1.13 以降・CMake 3.13 以降、C++20・gettext・GoogleTest（`-DENABLE_TEST=ON`）・通知（任意）" | config | verified | fcitx5-sekka/CMakeLists.txt:1・:4・:17・:24・:41。fcitx5-sekka/src/sekka-addon.conf.in.in の `[Addon/OptionalDependencies] 0=notifications` |
| "`cmake -S . -B build -DENABLE_TEST=ON` … `ctest`" | command | verified | ledger `8372c14` の project Verify（M022 FINAL.md:60、exit 0、e2e `398 passed`）。`git diff --name-only 8372c14 95da0ed` は `.project/` だけ（同じ cmake・ctest を通り `100% tests passed … out of 120`） |
| "`-DSEKKA_BUILD_DICT=ON` を明示したときだけ … `-DSEKKA_SKKJISYO_SOURCE`" | config | verified | fcitx5-sekka/CMakeLists.txt:57（既定 OFF）・:68（`SEKKA_DICT_TOOL`）、fcitx5-sekka/cmake/FetchSkkJisyo.cmake:36 |
| "辞書の探索順 … 書き込み可能な辞書は飛ばす … 0.1.0 の既定値は空と同じに扱う" | feature | verified | fcitx5-sekka/src/sekkadictpath.cpp:99（`access(…, W_OK)`）、fcitx5-sekka/src/sekka.cpp:50・:701、sekkaconfig.h:63 `kLegacyDefaultDictionaryPath`、e2e/test_config_dictionary_path.py |
| "設定の既定値（変換キー `Control+j`、`SelectionKeys` `asdfjkl`、`CandidateLayout` `Vertical` ほか）" | config | verified | fcitx5-sekka/src/sekkaconfig.h:27・:36-37・:95 と TriggerKey・SandS・StickyShiftKey・HintKey・SelectionKeys の宣言 |
| "Nix のパッケージでは `share/doc/fcitx5-sekka/DICTIONARY`" | structure | verified | fcitx5-sekka/flake.nix:85 `install -Dm444 … $out/share/doc/fcitx5-sekka/DICTIONARY` |

## Doc: libsekka/.github/release-notes.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "shared library, C header, pkg-config file `sekka.pc` and the `sekka-dict-tool` command … GPL-3.0-or-later" | structure | verified | libsekka/Cargo.toml:6・:40-46、libsekka/bin/sekka-dict-tool.rs |
| "built for x86_64 only, each inside the official container of its release"・Ubuntu 26.04 / Fedora 44 / Fedora 45 | integration | verified | libsekka/.github/workflows/release.yml:34・:39 `image: ["ubuntu:26.04", "fedora:44", "fedora:45"]`、build-packages.sh:55（対象外は止まる） |
| "Check the downloads against the attached `SHA256SUMS`" | integration | verified | libsekka/.github/workflows/release.yml:71-75・:86 |
| "requires libsekka 0.13.0 accepts libsekka 0.13.0 or later and earlier than 0.14" | config | verified | fcitx5-sekka の `./bin/sekka_version.sh --upper-bound` → `0.14` |

## Doc: libsekka/README.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "Sekka conversion model / Structure / Installation / Building / Generating a dictionary / Upgrading to 0.5.0 / License" | structure | verified | 見出し12個が README.md と同じ並び。ASCII のバッククォート語の差分は訳したプレースホルダ（`<version>`）だけ |
| "The whole of SKK-JISYO.L is 175,789 keys / about 36.6 MB" | structure | verified | nix store の master-dict.db（36,597,042 バイト、ヘッダの entry 175789） |
| "lib/libsekka.so.0.13 … x86_64-linux" | structure | verified | libsekka/flake.nix:14、M022 FINAL.md:14 |

## Doc: libsekka/README.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`kanji`・`Kanji`・`kanJi`・`OkonaU`・`2023`・`2023nen`・`.` の変換モデル" | feature | verified | e2e/test_uppercase_patterns.py・e2e/test_symbol_number.py。ledger `8372c14` の project Verify（M022 FINAL.md:60、exit 0、e2e `398 passed`）。`git diff --name-only 8372c14 95da0ed` は `.project/` だけ |
| "候補の検索は4段構造 … SymSpell（編集距離 ≤ 1）… Jaro-Winkler 0.94 以上" | feature | verified | libsekka/src/fuzzy.rs:31 `threshold: 0.94`、libsekka/src/symspell.rs:9（edit distance <= 1） |
| "接頭辞・接尾辞は … `>` 付きの読みで引く" | feature | verified | e2e/test_affix_input.py。ledger `8372c14` の project Verify（M022 FINAL.md:60、exit 0、e2e `398 passed`）。`git diff --name-only 8372c14 95da0ed` は `.project/` だけ |
| "単語登録の中では、登録する単語がカーソルを持つ" | feature | verified | e2e/test_registration_cursor.py。ledger `8372c14` の project Verify（M022 FINAL.md:60、exit 0、e2e `398 passed`）。`git diff --name-only 8372c14 95da0ed` は `.project/` だけ |
| "`FORMAT_VERSION = 2` … SKK-JISYO.L 全体で 175,789 キー / 約 36.6 MB" | structure | verified | libsekka/src/dictionary/dict_format.rs:68。nix store の `…-fcitx5-sekka-0.13.0/share/fcitx5/sekka/master-dict.db` は 36,597,042 バイト、ヘッダ（offset 8・12）が version 2・entry 175789 |
| "ユーザー辞書: sled バックエンド" | structure | verified | libsekka/Cargo.toml:22 `sled = "0.34"` |
| "変換処理中に外部サーバーへ通信しない" | feature | verified | e2e/test_no_network.py:106・:170 |
| "`lib/libsekka.so.0.13`、`lib/pkgconfig/sekka.pc`、`include/sekka/sekka.h`、`bin/sekka-dict-tool` … x86_64-linux 以外には出力が無い" | structure | verified | libsekka/flake.nix:14 `system = "x86_64-linux"`。M022 FINAL.md:14（nix build の出力に `libsekka.so.0.13`・`sekka.pc`） |
| "この flake は `nixConfig` を持たない" | config | verified | `grep -n nixConfig libsekka/flake.nix` → 0件 |
| "`libsekka_<版>-1.ubuntu26.04_amd64.deb`・`libsekka-<版>-1.fc44.x86_64.rpm`" | structure | verified | libsekka/packaging/build-packages.sh:14-15・:145・:148 |
| "`cargo build --release`・`cargo test`・`cargo cinstall --release --prefix=/usr --libdir=lib`" | command | verified | ledger `8372c14` の project Verify（M022 FINAL.md:60、exit 0、e2e `398 passed`）。`git diff --name-only 8372c14 95da0ed` は `.project/` だけ（cargo build・cinstall・test を含む） |
| "`sekka-dict-tool convert` … エンコーディングは自動判別（UTF-8 → EUC-JP）… 生成物は 0444" | command | verified | libsekka/bin/sekka-dict-tool.rs:46（auto）・:340（`from_mode(0o444)`）・:381（`convert`） |
| "`dump` … 出力は「読み」「語」「最後に選んだ通し番号」のタブ区切り3列" | command | verified | libsekka/bin/sekka-dict-tool.rs:449（`dump`） |
| "0.4.0 以前のユーザー辞書は 0.5.0 の最初の起動で新形式へ移行" | feature | verified | libsekka/src/dictionary/user_dict.rs（移行処理、`grep -l migrat`） |
| "GPL-3.0-or-later … 該当ファイルには SPDX ヘッダで Kiyoka Nishiyama の著作権表示" | config | verified | libsekka/Cargo.toml:6。`grep -rln Kiyoka libsekka/src` → candidate.rs・conversion.rs・fuzzy.rs・kana_romaji.rs・roman_index.rs・symspell.rs（README の6ファイルと一致） |

## Descriptive docs

<!-- Every inventoried doc with no testable claims, one path per line.
     The union of this list and the Doc section paths must equal the frozen
     inventory exactly. -->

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

範囲の理由: `.planning/**` と `specs/**` は GSD Core・spec-kit 時代の凍結した履歴で、CLAUDE.md:17 と憲章「基本方針」が書き換えない記録と定めている。中の主張はその時点の状態の記録で、現在の製品についての主張ではないため、ここに置いた。`AGENTS.md`・`WORKFLOW.md`・`.claude/CLAUDE.md` は導入した GSD Path（依存）のパイプラインの規則と、その読み込みだけを書いた文書で、このリポジトリの製品の主張を含まない。

## Alignment (alignment mode only)

- **INTENT success criteria**: n/a（Alignment mode: no）
- **Done tasks**: n/a（Alignment mode: no）
- **SYNTHESIS decisions**: n/a（Alignment mode: no）
- **STATE vs frontmatter**: n/a（Alignment mode: no）

## User rulings

<!-- Appended after the ruling walk (standalone runs). Verbatim, append-only.
     accept-drift rulings suppress the item in future audits.
     `planned: no` rows are the alignment queue: /gsd-path and /gsd-path-plan offer
     to absorb them until drained. When a ruling becomes a task, set
     planned to the task id — never delete the row. -->

| Queue # | Ruling | User's words | Planned |
|---------|--------|--------------|---------|
| 1 | fix-doc | 「3. #1 fix-doc, #2 accept-drift, #3 fix-doc, #4 fix-doc」（2026-12-08） | T001 |
| 2 | accept-drift | 「3. #1 fix-doc, #2 accept-drift, #3 fix-doc, #4 fix-doc」（2026-12-08） | n/a (accept-drift) |
| 3 | fix-doc | 「3. #1 fix-doc, #2 accept-drift, #3 fix-doc, #4 fix-doc」（2026-12-08） | T001 |
| 4 | fix-doc | 「3. #1 fix-doc, #2 accept-drift, #3 fix-doc, #4 fix-doc」（2026-12-08） | T001 |

## Remediation queue

<!-- Every non-verified claim, classified. The user rules on this queue;
     the auditor never fixes anything. -->

| # | Doc | Claim | Verdict | Class | Suggested action |
|---|-----|-------|---------|-------|------------------|
| 1 | .specify/memory/constitution.md | "tools/ 公開ミラー用のスクリプト・commitlint" | stale | fix-doc | 構成図の `tools/` の説明に版上げ（`bump_version.py`）を足す（憲章の改訂手続きに従う） |
| 2 | .specify/memory/constitution.md | "fcitx5-sekka側のオーバーヘッド … 5ms以下・libsekka内のローカル処理 … 1ms以下" | unverifiable | NEEDS-USER | 区間ごとの計測（テスト・ベンチ）を足すか、目標値として残すかを決める |
| 3 | .specify/memory/constitution.md | "CIパイプラインはマージ前に通過しなければならない（MUST）" | unverifiable | NEEDS-USER | ブランチ保護が使えない間の扱い（手順で守る旨を憲章に書く、または強制手段を用意する）を決める |
| 4 | CLAUDE.md | "`tools/` 公開ミラー用のスクリプト（`tools/mirror.sh`、手順は `PUBLISHING.md`）" | stale | fix-doc | 構成の表の `tools/` 行に `bump_version.py`（版上げ）と `commitlint.py` を足す |
