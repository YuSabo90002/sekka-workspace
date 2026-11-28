# Review — wave 1, cycle 1

Reviewed HEAD: ae391fa922b6a914b197f990696ee77224396f8f
Review scope: final

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 1

検査の方式: reconstructed product。sidecar（review HEAD `ae391fa`）の4つの product ファイルの blob は、landing commit `94b159e` の blob と一致する（`Cargo.toml` `30ec9ac`・`Cargo.lock` `38b51ac`・`CMakeLists.txt` `0ce87fc`・metainfo `77b07a1`）。`94b159e^` は task の `base` `7d6b5bf56e6bf4ad5a152c736dc31f2dacc86d56` と同じ。`94b159e..ae391fa` で変わるのは `.project/build/verify-ledger.jsonl` だけで、product は変わらない。Verify の証拠は ledger の最後の項（commit `94b159e`、`result: pass`、`exit_code: 0`、sidecar `task-t001-verify`、base `7d6b5bf`）と、task の Log にある orchestrator の記録である。task の Verify も project の Verify も再実行していない。

LC_ALL=C について: orchestrator は Verify のコマンドを変えず、環境に `LC_ALL=C` を入れて実行した。これで変わるのは `readelf` が出すラベルの言語（`Library soname:`・`Shared library:`）だけで、SONAME や `NEEDED` の値は変わらない。また、条件を緩めるのでなく、英語の grep が実際に一致するようにする設定である。tools/tests・cargo・ctest・E2E の結果は記録上どれも通っている。だから証拠は弱まらない。参考として primary の `.sekka-prefix/lib64/fcitx5/sekka.so` を `LC_ALL=C readelf -d` で読むと、`NEEDED` の libsekka は `[libsekka.so.0.8]` の1件だけだった（読み取りのみ）。

## T001 — 両サブツリーの版を 0.8.0 にそろえる: pass

- ✅ T001/AC1 — `libsekka/Cargo.toml:3` は `version = "0.8.0"`。`libsekka/Cargo.lock:667` の `name = "sekka"` の次の行は `version = "0.8.0"`（diff）。ledger の Verify は exit 0 で、Verify の中の `test "$(pkg-config --modversion sekka)" = 0.8.0` と `readelf -d "$SEKKA_PREFIX/lib/libsekka.so.0.8.0" | grep -qF "Library soname: [libsekka.so.0.8]"` が通っている。cargo の出力にも `Checking sekka v0.8.0` がある（E1）。
- ✅ T001/AC2 — `fcitx5-sekka/CMakeLists.txt:2` は `project(fcitx5-sekka VERSION 0.8.0 LANGUAGES CXX)`、`:28` は `# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.8.0`（行の形は同じ）、`:29` は `pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.8.0)`（E2）。metainfo では `<releases>` の次の行が `<release version="0.8.0" date="2026-11-29"/>` で、字下げは既存の行と同じ4つの空白。日付は landing commit の CommitDate `2026-11-29 04:53:26 +0900` と合う（E3）。diff は1行足しただけで、0.7.2〜0.1.0 の10行は変わっていない。
- ✅ T001/AC3 — Verify の中の `readelf -d "$SO" | grep -qF "Shared library: [libsekka.so.0.8]" && ! readelf -d "$SO" | grep -qF "libsekka.so.0.7"` が exit 0 で通った（`$SO` は sidecar の `.sekka-prefix/lib64/fcitx5/sekka.so`、stdout の install 行で確認）。primary の `.sekka-prefix/lib` には `libsekka.so.0.1`〜`0.7.2` が残っていて、そこへ install した `sekka.so` の `NEEDED` も `libsekka.so.0.8` だけだった（E4）。
- ✅ T001/AC4 — `git diff --name-only 7d6b5bf 94b159e` は `files` の4つと task ファイルだけ。`Cargo.lock` の diff は `sekka` の `version` の1行だけ。Verify の stdout には `60 passed`（tools/tests）、`542 passed; 0 failed; 1 ignored`（cargo test lib、ほかのテストも全部 ok）、clippy と fmt の通過、`100% tests passed, 0 tests failed out of 101`（ctest）、`313 passed, 1 xfailed`（E2E）があり、最後の `git diff --quiet -- libsekka/Cargo.lock` まで含めて exit 0。
- ✅ T001/IF1 — Interface contract は `None`。ほかの task とのやり取りは無い。

Warnings (non-blocking):
- Verify の readelf の grep はロケールで結果が変わる（`LANG=ja_JP.UTF-8` だと訳語のせいで一致しない）。今回は `LC_ALL=C` を入れて証拠を得た。次からは Verify の `bash -c` の中で `LC_ALL=C readelf` と書いておくと、環境に頼らずにすむ。
- E4 で、sidecar `task-t001-verify` の prefix に古い `.so.0.x` があったかどうかは、sidecar が片付けられた後なので確かめられない。primary の prefix で読み取りの確認をして補った。
- task の Log の orchestrator の項の日付は `2026-11-28`（UTC）で、land した日のローカル日付 `2026-11-29` と違う。版の日付の判定には影響しない。
- `1 xfailed` は以前からある `test_fuzzy_search.py` の xfail で、この diff が足したものではない（N3）。

Contract violations (blocking):
- none（task ファイルの変更は orchestrator が持つ `status`・`agent`・`base` と、Log への追記だけ。契約の本文は変わっていない）

## Intent coverage

### SC1 — libsekka の版が 0.8.0 になる: `libsekka/Cargo.toml` の `[package]` の `version = "0.8.0"`、`libsekka/Cargo.lock` の `name = "sekka"` の項の `version = "0.8.0"`。開発環境で `cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib` の後、`pkg-config --modversion sekka` が `0.8.0` を返し、`$SEKKA_PREFIX/lib/libsekka.so.0.8.0` があってその SONAME が `libsekka.so.0.8` である。: pass
- ✅ E1: 版の文字列はちょうど `0.8.0`（`Cargo.toml:3`、`Cargo.lock:667`）。Verify は `test ... = 0.8.0` で完全一致を、`grep -qF "Library soname: [libsekka.so.0.8]"` で SONAME を確かめ、exit 0（ledger の最後の項、commit `94b159e`）。N5: task の Log・コミット・Verify のコマンドには `--push`、公開リモートへの push、`mirror/*` の push、タグ付けのどれも無い。Approach にはそれをしないことが書いてある。`94b159e..ae391fa` で増えたのも ledger の1行だけ。

### SC2 — fcitx5-sekka の版の3か所が 0.8.0 になる: `fcitx5-sekka/CMakeLists.txt` の `project(fcitx5-sekka VERSION 0.8.0 LANGUAGES CXX)`、`# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.8.0`（行の形は変えない）、`pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.8.0)`。`fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in` の `<releases>` の先頭に `<release version="0.8.0" date="<YYYY-MM-DD>"/>` が1行増え、日付は版上げの task が bound branch に land した日（ユーザーの裁定「取り込む日」）。既存の `<release>` 行（0.7.2〜0.1.0）は1文字も変わらない。: pass
- ✅ E2: CMakeLists の3行はどれもちょうど `0.8.0` で、下限は `>=0.8.0`（`CMakeLists.txt:2`・`:28`・`:29`）。Verify の `grep -qxF` は行全体の一致で通った。E3: `<release version="0.8.0" date="2026-11-29"/>` は `<releases>` のすぐ次の行で、0.7.2 の行より前。日付は `YYYY-MM-DD` の形で、land した日（CommitDate `2026-11-29 +0900`）と同じ。既存の10行は diff に出てこない（`+` が1行あるだけ）。N2 も守られている。

### SC3 — 0.8.0 で cinstall した libsekka に対して fcitx5-sekka をビルド・install すると、install した `sekka.so` の `NEEDED` に `libsekka.so.0.8` があり、`libsekka.so.0.7` は無い。: pass
- ✅ E4: Verify の `Shared library: [libsekka.so.0.8]` の grep と `! ... libsekka.so.0.7` が exit 0 で通った。古い `libsekka.so.0.1`〜`0.7.2` が残る primary の `.sekka-prefix` でも、`sekka.so` の `NEEDED` は `libsekka.so.0.8` だけ（`LC_ALL=C readelf -d` で読んだ）。N6: `fcitx5-sekka/CMakeLists.txt` の diff は版の3行だけ。リンクは `fcitx5-sekka/src/CMakeLists.txt:12` の `PkgConfig::SEKKA` のままで、静的リンク・rpath・ライブラリの直書きは足されていない。

### SC4 — 差分は SC1・SC2 の4ファイル（`libsekka/Cargo.toml`・`libsekka/Cargo.lock`・`fcitx5-sekka/CMakeLists.txt`・metainfo）と task ファイルだけで、`Cargo.lock` の変化は `sekka` の版の1行だけ。project Verify（M010 と同じコマンド: tools/tests・cargo build/cinstall/test・clippy・fmt・cmake・ctest・`e2e/` の pytest）がレビュー対象 HEAD ですべて通る。: pass
- ✅ `git diff --name-only 7d6b5bf ae391fa` で product に出てくるのは4ファイルだけで、ほかは task ファイルと ledger（orchestrator が持つもの）。`Cargo.lock` の diff は1行。T001 の Verify は project Verify の全段（tools/tests 60 passed・cargo build/cinstall/test/clippy/fmt・cmake・ctest 101/101・E2E 313 passed + 1 xfailed）を含み、exit 0。`ae391fa` の product の blob は `94b159e` と同じなので、その結果はレビュー対象 HEAD にもそのまま当てはまる（project Verify は ship の `prepare-final` が1回だけ走らせる）。E5: 裁定は dismissed（境界になる値が無い）。N1: コード・C ABI・依存の版は変わっていない。N3: テスト・期待値・xfail・skip・`#[allow]` の変更は diff に無い（テストのファイルは diff に出てこない）。N4: E2E は `e2e/conftest.py` の隔離ハーネスで、`--basetemp=/tmp/sekka-e2e-final` を付けて動いた。コマンドに `dbus-run-session` は無く、`~/.config/fcitx5` への書き込みも、実デスクトップの fcitx5 への接触も無い。

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye: Verify の readelf の grep はロケールに頼っている（`LC_ALL=C` を Verify に書くとよい）。E4 の古い .so が sidecar にあったかは確かめられず、primary の prefix の読み取りで補った。
