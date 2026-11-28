# Review — wave 1, cycle 1

Reviewed HEAD: b99a5517ae78b75c16899d6fe01731d99bf4d009
Review scope: final

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 1

## T001 — 両サブツリーの版を 0.7.1 にそろえ、fcitx5-sekka が求める libsekka の下限を 0.7.1 に上げる: pass

検査の方式: reconstructed product。sidecar は review base `b99a551`。landing `f6e22019fba14a671182572557d9344ca65ddef2` の親は task の `base` `fdf817f7af41f7aacdac20eb9d841035cc45691f` と一致（`git rev-parse f6e2201^`）。`git diff f6e2201 b99a551 -- . ':!.project'` は空で、review HEAD の製品ファイルは landing と同一（`b99a551` は `.project/build/verify-ledger.jsonl` の1行だけ）。Verify の証拠は task Log の `orchestrator Verify` 行と receipt `.git/gsd-path/dispatch/gsd-path-M006/T001/manual-2026-11-28T082514+0000/verify.json`（`base` = `fdf817f`、cwd = 隔離 sidecar `task-t001-verify`、`exit_code` 0、`regressions` 0件）。task Verify も project Verify も再実行していない。

- ✅ T001/AC1 — `git show f6e2201` で、`libsekka/Cargo.toml:3` `version = "0.7.1"`、`libsekka/Cargo.lock:667`（`name = "sekka"` の次行）`version = "0.7.1"`、`fcitx5-sekka/CMakeLists.txt:2` `project(fcitx5-sekka VERSION 0.7.1 LANGUAGES CXX)`、`:28` `# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.7.1`、metainfo `:17`（`<releases>` の直後）に `<release version="0.7.1" date="2026-11-28"/>` を1行追加（日付はコミットの AuthorDate 2026-11-28 と一致、`<description>` なし）。既存の 0.7.0〜0.1.0 の7行は `:18`〜`:24` にそのまま残る。sidecar での `git grep -n '0\.7\.0' -- libsekka fcitx5-sekka` の結果は `fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in:18:    <release version="0.7.0" date="2026-11-26"/>` の1件だけ。
- ✅ T001/AC2 — `fcitx5-sekka/CMakeLists.txt:29` が `pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.7.1)`（`sekka>=0.1` から変更、ちょうど 0.7.1）。receipt の stdout に `-- Checking for module 'sekka>=0.7.1'` と `--   Found sekka, version 0.7.1`、続いて cmake のビルドと `cmake --install`（`sekka.so` などの Installing 行）が出ている。
- ✅ T001/AC3 — receipt の exit_code 0。task Verify は project Verify の連鎖（tools/tests → cargo build/cinstall/test/clippy/fmt → cmake configure/build/install → ctest → e2e pytest）に `--locked` と grep の前段を足したもの。記録された出力: tools/tests `60 passed`、cargo test lib `481 passed; 0 failed; 1 ignored` ほか全 `test result: ok`、clippy は `Finished` で終了、ctest `100% tests passed, 0 tests failed out of 86`、E2E `269 passed, 1 xfailed`。
- ✅ T001 の変更パス — landing commit の変更は `files` の4つと task 自身のファイルだけ。task ファイルの差分は frontmatter の `status`・`agent`・`base` と Log の追記だけで、契約本文は変わっていない。

Warnings (non-blocking):
- task Log の `orchestrator Verify` の output tail は stderr の末尾（clippy の `Finished`）で、テスト件数は receipt の stdout にしかない。合否には影響しない。
- E2E の 1 xfailed（`test_fuzzy_search.py::test_脱落_Henkaでは変換が上位5件に含まれる`）は既存のマーカーで、INTENT Current state の基準（269 passed + 1 xfailed）と同じ。この差分で足されたものではない。

Contract violations (blocking):
- none

## Intent coverage

### SC1 — 版の5か所が 0.7.1 にそろう: `libsekka/Cargo.toml` の `version = "0.7.1"`、`libsekka/Cargo.lock` の sekka の項目、`fcitx5-sekka/CMakeLists.txt` の `project(fcitx5-sekka VERSION 0.7.1 ...)` と `# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.7.1`、`fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in` の `<releases>` の先頭に足した `<release version="0.7.1" date="…"/>`（日付は版を上げるコミットの日付、`<description>` は付けない）。既存の release 行（0.7.0〜0.1.0）はそのまま残る。`libsekka/`・`fcitx5-sekka/` の追跡ファイルで `0.7.0` を含むのは metainfo の過去の release 行だけになる。: pass
- ✅ 5か所すべて 0.7.1（T001/AC1 の証拠: `libsekka/Cargo.toml:3`、`libsekka/Cargo.lock:667`、`fcitx5-sekka/CMakeLists.txt:2`・`:28`、metainfo `:17`）。release 行の日付 2026-11-28 は `f6e2201` のコミット日付と一致し、`<description>` は無い。`git grep 0.7.0` の該当は metainfo `:18` の過去の release 行だけ。
- ✅ E1（criterion SC1、adjacency）: 新しい行は `<releases>` の直後（先頭）に足され、0.7.0〜0.1.0 の7行は差分に削除・変更の行が無く `:18`〜`:24` に残る（metainfo の hunk は `+1` 行のみ）。
- ✅ N1（judgment）: 製品の差分は `Cargo.toml` の版1行、`Cargo.lock` の sekka の版1行、`CMakeLists.txt` の3行、metainfo の release 1行の計6行だけ。`libsekka/src/`・`fcitx5-sekka/src/`・cbindgen ヘッダ・テストに変更は無く、変換の挙動と C ABI は変わっていない。

### SC2 — `fcitx5-sekka/CMakeLists.txt` の `pkg_check_modules` が `sekka>=0.7.1` を求め、`cargo cinstall` した libsekka 0.7.1 に対して fcitx5-sekka の configure とビルドが通る。: pass
- ✅ `fcitx5-sekka/CMakeLists.txt:29` が `sekka>=0.7.1`。receipt では `cargo cinstall` の後の cmake configure で `Checking for module 'sekka>=0.7.1'` → `Found sekka, version 0.7.1`、ビルド・install・ctest 86/86 まで通っている（exit 0）。
- ✅ E2（criterion SC2、boundary）: 下限の文字列はちょうど `sekka>=0.7.1`（`0.7` や `0.7.0` ではない）。libsekka 0.7.1 自身が条件を満たすことは上の `Found sekka, version 0.7.1` で確認。
- ✅ N2（judgment）: `CMakeLists.txt` の差分は `project()` の版（`:2`）、`GITHUB_ACTION_BUILD_SEKKA_VERSION`（`:28`）、`pkg_check_modules` の下限（`:29`）の3行だけ。ほかのビルド条件・依存・オプションに変更は無い。

### SC3 — project Verify（tools/tests・cargo build/cinstall/test・clippy・fmt・cmake・ctest・`e2e/` の pytest）が、レビュー対象 HEAD ですべて通る。: pass
- ✅ receipt `verify.json`（`fdf817f` に T001 の patch だけを当てた隔離 sidecar、exit_code 0）が project Verify の連鎖をすべて含む: tools/tests 60 passed、cargo build/cinstall/test（lib 481 passed）・clippy・fmt 通過、cmake configure/build/install、ctest 86/86、E2E 269 passed + 1 xfailed。レビュー対象 HEAD `b99a551` は製品ファイルが `f6e2201` と同一（`git diff f6e2201 b99a551 -- . ':!.project'` が空）なので、この記録はレビュー対象 HEAD の製品に当てはまる。
- ✅ N3（judgment）: landing の差分にテストファイル（`libsekka/src` の `#[cfg(test)]`、`fcitx5-sekka/test/`、`e2e/`、`tools/tests`）の変更は無く、期待値の緩和・xfail・skip の追加は無い。1 xfailed は既存のもので、INTENT Current state の基準と同数。

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye: task Log の Verify output tail は stderr 末尾のみで件数は receipt 側にある（非ブロッキング）。
