# Final Review — reused full wave

Reviewed HEAD: b9e8c3c40912dd44a69f5bc7f8be09bfa0c37af6
Overall verdict: pass
Source review: .project/review/wave-1.cycle1.md
Source commit: b99a5517ae78b75c16899d6fe01731d99bf4d009

## Success criteria

### SC1 — 版の5か所が 0.7.1 にそろう: `libsekka/Cargo.toml` の `version = "0.7.1"`、`libsekka/Cargo.lock` の sekka の項目、`fcitx5-sekka/CMakeLists.txt` の `project(fcitx5-sekka VERSION 0.7.1 ...)` と `# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.7.1`、`fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in` の `<releases>` の先頭に足した `<release version="0.7.1" date="…"/>`（日付は版を上げるコミットの日付、`<description>` は付けない）。既存の release 行（0.7.0〜0.1.0）はそのまま残る。`libsekka/`・`fcitx5-sekka/` の追跡ファイルで `0.7.0` を含むのは metainfo の過去の release 行だけになる。

- **Verdict**: met
- **Check**: none
- **Observed**: 5か所すべて 0.7.1（T001/AC1 の証拠: `libsekka/Cargo.toml:3`、`libsekka/Cargo.lock:667`、`fcitx5-sekka/CMakeLists.txt:2`・`:28`、metainfo `:17`）。release 行の日付 2026-11-28 は `f6e2201` のコミット日付と一致し、`<description>` は無い。`git grep 0.7.0` の該当は metainfo `:18` の過去の release 行だけ。 E1（criterion SC1、adjacency）: 新しい行は `<releases>` の直後（先頭）に足され、0.7.0〜0.1.0 の7行は差分に削除・変更の行が無く `:18`〜`:24` に残る（metainfo の hunk は `+1` 行のみ）。 N1（judgment）: 製品の差分は `Cargo.toml` の版1行、`Cargo.lock` の sekka の版1行、`CMakeLists.txt` の3行、metainfo の release 1行の計6行だけ。`libsekka/src/`・`fcitx5-sekka/src/`・cbindgen ヘッダ・テストに変更は無く、変換の挙動と C ABI は変わっていない。
- **Reference**: .project/review/wave-1.cycle1.md — SC1
- **Finding**: none
- **Fix direction**: none

### SC2 — `fcitx5-sekka/CMakeLists.txt` の `pkg_check_modules` が `sekka>=0.7.1` を求め、`cargo cinstall` した libsekka 0.7.1 に対して fcitx5-sekka の configure とビルドが通る。

- **Verdict**: met
- **Check**: none
- **Observed**: `fcitx5-sekka/CMakeLists.txt:29` が `sekka>=0.7.1`。receipt では `cargo cinstall` の後の cmake configure で `Checking for module 'sekka>=0.7.1'` → `Found sekka, version 0.7.1`、ビルド・install・ctest 86/86 まで通っている（exit 0）。 E2（criterion SC2、boundary）: 下限の文字列はちょうど `sekka>=0.7.1`（`0.7` や `0.7.0` ではない）。libsekka 0.7.1 自身が条件を満たすことは上の `Found sekka, version 0.7.1` で確認。 N2（judgment）: `CMakeLists.txt` の差分は `project()` の版（`:2`）、`GITHUB_ACTION_BUILD_SEKKA_VERSION`（`:28`）、`pkg_check_modules` の下限（`:29`）の3行だけ。ほかのビルド条件・依存・オプションに変更は無い。
- **Reference**: .project/review/wave-1.cycle1.md — SC2
- **Finding**: none
- **Fix direction**: none

### SC3 — project Verify（tools/tests・cargo build/cinstall/test・clippy・fmt・cmake・ctest・`e2e/` の pytest）が、レビュー対象 HEAD ですべて通る。

- **Verdict**: met
- **Check**: none
- **Observed**: receipt `verify.json`（`fdf817f` に T001 の patch だけを当てた隔離 sidecar、exit_code 0）が project Verify の連鎖をすべて含む: tools/tests 60 passed、cargo build/cinstall/test（lib 481 passed）・clippy・fmt 通過、cmake configure/build/install、ctest 86/86、E2E 269 passed + 1 xfailed。レビュー対象 HEAD `b99a551` は製品ファイルが `f6e2201` と同一（`git diff f6e2201 b99a551 -- . ':!.project'` が空）なので、この記録はレビュー対象 HEAD の製品に当てはまる。 N3（judgment）: landing の差分にテストファイル（`libsekka/src` の `#[cfg(test)]`、`fcitx5-sekka/test/`、`e2e/`、`tools/tests`）の変更は無く、期待値の緩和・xfail・skip の追加は無い。1 xfailed は既存のもので、INTENT Current state の基準と同数。
- **Reference**: .project/review/wave-1.cycle1.md — SC3
- **Finding**: none
- **Fix direction**: none
