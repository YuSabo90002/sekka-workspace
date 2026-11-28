# Final Review — reused full wave

Reviewed HEAD: 8545b78864557e3304cb8aeade06a9b33110986b
Overall verdict: pass
Source review: .project/review/wave-1.cycle1.md
Source commit: ae391fa922b6a914b197f990696ee77224396f8f

## Success criteria

### SC1 — libsekka の版が 0.8.0 になる: `libsekka/Cargo.toml` の `[package]` の `version = "0.8.0"`、`libsekka/Cargo.lock` の `name = "sekka"` の項の `version = "0.8.0"`。開発環境で `cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib` の後、`pkg-config --modversion sekka` が `0.8.0` を返し、`$SEKKA_PREFIX/lib/libsekka.so.0.8.0` があってその SONAME が `libsekka.so.0.8` である。

- **Verdict**: met
- **Check**: none
- **Observed**: E1: 版の文字列はちょうど `0.8.0`（`Cargo.toml:3`、`Cargo.lock:667`）。Verify は `test ... = 0.8.0` で完全一致を、`grep -qF "Library soname: [libsekka.so.0.8]"` で SONAME を確かめ、exit 0（ledger の最後の項、commit `94b159e`）。N5: task の Log・コミット・Verify のコマンドには `--push`、公開リモートへの push、`mirror/*` の push、タグ付けのどれも無い。Approach にはそれをしないことが書いてある。`94b159e..ae391fa` で増えたのも ledger の1行だけ。
- **Reference**: .project/review/wave-1.cycle1.md — SC1
- **Finding**: none
- **Fix direction**: none

### SC2 — fcitx5-sekka の版の3か所が 0.8.0 になる: `fcitx5-sekka/CMakeLists.txt` の `project(fcitx5-sekka VERSION 0.8.0 LANGUAGES CXX)`、`# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.8.0`（行の形は変えない）、`pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.8.0)`。`fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in` の `<releases>` の先頭に `<release version="0.8.0" date="<YYYY-MM-DD>"/>` が1行増え、日付は版上げの task が bound branch に land した日（ユーザーの裁定「取り込む日」）。既存の `<release>` 行（0.7.2〜0.1.0）は1文字も変わらない。

- **Verdict**: met
- **Check**: none
- **Observed**: E2: CMakeLists の3行はどれもちょうど `0.8.0` で、下限は `>=0.8.0`（`CMakeLists.txt:2`・`:28`・`:29`）。Verify の `grep -qxF` は行全体の一致で通った。E3: `<release version="0.8.0" date="2026-11-29"/>` は `<releases>` のすぐ次の行で、0.7.2 の行より前。日付は `YYYY-MM-DD` の形で、land した日（CommitDate `2026-11-29 +0900`）と同じ。既存の10行は diff に出てこない（`+` が1行あるだけ）。N2 も守られている。
- **Reference**: .project/review/wave-1.cycle1.md — SC2
- **Finding**: none
- **Fix direction**: none

### SC3 — 0.8.0 で cinstall した libsekka に対して fcitx5-sekka をビルド・install すると、install した `sekka.so` の `NEEDED` に `libsekka.so.0.8` があり、`libsekka.so.0.7` は無い。

- **Verdict**: met
- **Check**: none
- **Observed**: E4: Verify の `Shared library: [libsekka.so.0.8]` の grep と `! ... libsekka.so.0.7` が exit 0 で通った。古い `libsekka.so.0.1`〜`0.7.2` が残る primary の `.sekka-prefix` でも、`sekka.so` の `NEEDED` は `libsekka.so.0.8` だけ（`LC_ALL=C readelf -d` で読んだ）。N6: `fcitx5-sekka/CMakeLists.txt` の diff は版の3行だけ。リンクは `fcitx5-sekka/src/CMakeLists.txt:12` の `PkgConfig::SEKKA` のままで、静的リンク・rpath・ライブラリの直書きは足されていない。
- **Reference**: .project/review/wave-1.cycle1.md — SC3
- **Finding**: none
- **Fix direction**: none

### SC4 — 差分は SC1・SC2 の4ファイル（`libsekka/Cargo.toml`・`libsekka/Cargo.lock`・`fcitx5-sekka/CMakeLists.txt`・metainfo）と task ファイルだけで、`Cargo.lock` の変化は `sekka` の版の1行だけ。project Verify（M010 と同じコマンド: tools/tests・cargo build/cinstall/test・clippy・fmt・cmake・ctest・`e2e/` の pytest）がレビュー対象 HEAD ですべて通る。

- **Verdict**: met
- **Check**: none
- **Observed**: `git diff --name-only 7d6b5bf ae391fa` で product に出てくるのは4ファイルだけで、ほかは task ファイルと ledger（orchestrator が持つもの）。`Cargo.lock` の diff は1行。T001 の Verify は project Verify の全段（tools/tests 60 passed・cargo build/cinstall/test/clippy/fmt・cmake・ctest 101/101・E2E 313 passed + 1 xfailed）を含み、exit 0。`ae391fa` の product の blob は `94b159e` と同じなので、その結果はレビュー対象 HEAD にもそのまま当てはまる（project Verify は ship の `prepare-final` が1回だけ走らせる）。E5: 裁定は dismissed（境界になる値が無い）。N1: コード・C ABI・依存の版は変わっていない。N3: テスト・期待値・xfail・skip・`#[allow]` の変更は diff に無い（テストのファイルは diff に出てこない）。N4: E2E は `e2e/conftest.py` の隔離ハーネスで、`--basetemp=/tmp/sekka-e2e-final` を付けて動いた。コマンドに `dbus-run-session` は無く、`~/.config/fcitx5` への書き込みも、実デスクトップの fcitx5 への接触も無い。
- **Reference**: .project/review/wave-1.cycle1.md — SC4
- **Finding**: none
- **Fix direction**: none
