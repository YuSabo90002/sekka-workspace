# Review — wave 1, cycle 1

Reviewed HEAD: 9d5b3bf6f2835725ce3442eda5097faebd9cdefd
Review scope: final

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 1

検査の方式: immutable patch（レビュー用 sidecar は Reviewed HEAD `9d5b3bf` の checkout で、報告の書き込みだけに使う）。同一性: `git rev-parse b9fc664^` = `ff18c8dfc6c3c06179c105cad486bb8d42522815` = task の `base`。`git diff --stat b9fc664 9d5b3bf` は `.project/build/verify-ledger.jsonl` の1行だけなので、製品ファイルの blob は landing commit と Reviewed HEAD で同じ。Verify の証拠は task の Log の orchestrator Verify の行と `/home/yuta/Documents/sekka-fcitx5/.git/gsd-path/dispatch/gsd-path-M017/T001/manual-2026-12-03T224829+0000/verify.json`（`base` ff18c8d、`location` sidecar gsd-path-verify/task-t001-verify、`exit_code` 0、`regressions` 空）。task の Verify も PLAN の project Verify も再実行していない。

## T001 — 両サブツリーの版を 0.12.0 にそろえ、libsekka.so.0.11 の記述を 0.12 に直す: pass

- ✅ T001/AC1 — diff `libsekka/Cargo.toml:3` が `version = "0.12.0"`、`libsekka/Cargo.lock:667`（`name = "sekka"` の次の行）が `version = "0.12.0"`。記録された Verify は exit 0 で、その && の連鎖に `test "$(pkg-config --modversion sekka)" = 0.12.0` と `readelf -d "$SEKKA_PREFIX/lib/libsekka.so.0.12.0" | grep -qF "Library soname: [libsekka.so.0.12]"` を含む。出力に `Checking sekka v0.12.0`、`-- Found sekka, version 0.12.0`（E1）。
- ✅ T001/AC2 — diff `fcitx5-sekka/CMakeLists.txt:2,28,29` が `project(fcitx5-sekka VERSION 0.12.0 LANGUAGES CXX)`・`# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.12.0`・`pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.12.0)`、`fcitx5-sekka/flake.nix:7` が `libsekka.url = "github:YuSabo90002/libsekka/v0.12.0";`（行の形は不変、E2・N2）。metainfo は `<releases>` の直後に `<release version="0.12.0" date="2026-12-04"/>` を1行追加しただけで、既存の `<release>` 行は diff に出ない（E3・N2）。日付は landing commit `b9fc664` の CommitDate `Fri Dec 4 07:48:29 2026 +0900`（bound branch の現地日付）と一致。Verify の連鎖の `(cd fcitx5-sekka && ./bin/check_libsekka_tag.sh)` と metainfo の grep 3つが exit 0 の中で通過。
- ✅ T001/AC3 — Verify の連鎖（exit 0）が `readelf -d "$F/lib/fcitx5/sekka.so" | grep -qF "Shared library: [libsekka.so.0.12]"`（flake の出力）、`ls "$L/lib" | grep -qx 'libsekka\.so\.0\.12'`、install した `sekka.so`（出力 `-- Installing: .../.sekka-prefix/lib64/fcitx5/sekka.so`）の `NEEDED` に `libsekka.so.0.12` があり `libsekka.so.0.11` が無いことを含む（E4）。
- ✅ T001/AC4 — diff は `libsekka/README.md:66`・`README.en.md:77`・`fcitx5-sekka/packaging/nfpm.yaml:14`・`.github/ci/packages.sh:15,145` の `0.11`→`0.12` の置き換えだけ（どれも 1 insertion / 1 deletion で行数不変）。`git grep 'libsekka\.so\.0\.11' 9d5b3bf -- libsekka fcitx5-sekka .github PUBLISHING.md` は0件。`packages.sh:145` は `check grep -q "libsekka.so.0.12 => /" <<<"$ldd_out"`。経緯の文 `README.md:242`・`README.en.md:260`・`PUBLISHING.md:96` と `Cargo.toml:23` の `strsim = "0.11"` は HEAD に残る（E5・N7）。
- ✅ T001/AC5 — `git diff --stat ff18c8d b9fc664` は `files` の9ファイルと task ファイルだけ（10 files）。`Cargo.lock` の変化は `sekka` の版の1行だけ（hunk 1つ、1行）。`git ls-tree -r --name-only 9d5b3bf` に `fcitx5-sekka/flake.lock` は無い（`flake.lock` と `libsekka/flake.lock` だけ）。project Verify は ship 時に走るので、ここでは記録された task Verify（project Verify の開発環境の全段を含む）の通過までを証拠とする（SC5 の節を参照）。
- task ファイルの変化: frontmatter の `status`・`agent`・`base`（orchestrator 所有）と Log の追記だけで、契約本文の変更は無い。

Warnings (non-blocking):
- verify.json の stderr に Nix の `Git tree ... is dirty` の警告がある（sidecar の未追跡のビルド物などによるもの）。連鎖末尾の `git diff --quiet -- libsekka/Cargo.lock` と README の行数比較が exit 0 で通っているので、判定には影響しない。

Contract violations (blocking):
- none

## Intent coverage

### SC1 — libsekka の版が 0.12.0 になる: `libsekka/Cargo.toml` の `[package]` の `version = "0.12.0"`、`libsekka/Cargo.lock` の `name = "sekka"` の項の `version = "0.12.0"`。開発環境で `cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib` の後、`pkg-config --modversion sekka` が `0.12.0` を返し、`$SEKKA_PREFIX/lib/libsekka.so.0.12.0` があってその SONAME が `libsekka.so.0.12` である。: pass
- ✅ diff `libsekka/Cargo.toml:3`・`Cargo.lock:667` がちょうど `0.12.0`。記録された task Verify（exit 0）が開発環境の cinstall の後に `pkg-config --modversion sekka` = `0.12.0` と `libsekka.so.0.12.0` の SONAME `libsekka.so.0.12` を確かめた（E1）。N5: diff・task の Log・Verify のコマンドに `--push`・公開リモートへの push・`mirror/*` の push・`fcitx5-sekka/flake.lock` の作成・トークンの値は無い（`nix build` は `--no-write-lock-file`、stderr は `not writing modified lock file`、HEAD のツリーに `fcitx5-sekka/flake.lock` は無い）。

### SC2 — fcitx5-sekka の版の4か所が 0.12.0 になる: `fcitx5-sekka/CMakeLists.txt` の `project(fcitx5-sekka VERSION 0.12.0 LANGUAGES CXX)`、`# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.12.0`（行の形は変えない）、`pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.12.0)`、`fcitx5-sekka/flake.nix` の `libsekka.url = "github:YuSabo90002/libsekka/v0.12.0";`。`bin/check_libsekka_tag.sh` が実際のツリーで終了コード 0 を返す。`fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in` の `<releases>` の先頭に `<release version="0.12.0" date="YYYY-MM-DD"/>` が1行増え、日付は版上げの task が bound branch に land した日。既存の `<release>` 行（0.11.0〜0.1.0）は1文字も変わらない。: pass
- ✅ diff `CMakeLists.txt:2,28,29`・`flake.nix:7` が版の数字だけを替える（E2・N2）。記録された task Verify（exit 0）で `./bin/check_libsekka_tag.sh` が終了コード 0。metainfo は先頭に `date="2026-12-04"` の1行追加だけで、既存行は不変（E3・N2）。日付は landing commit `b9fc664` の CommitDate 2026-12-04 +0900 と一致。

### SC3 — 0.12.0 で cinstall した libsekka に対して fcitx5-sekka をビルド・install すると、install した `sekka.so` の `NEEDED` に `libsekka.so.0.12` があり、`libsekka.so.0.11` は無い。flake のビルド（`nix build ./libsekka` と `nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file`）の出力にも `lib/libsekka.so.0.12` があり、`sekka.so` の `NEEDED` が `libsekka.so.0.12` である。: pass
- ✅ 記録された task Verify（exit 0）が、install した `sekka.so`（`.sekka-prefix/lib64/fcitx5/sekka.so`）の `NEEDED` に `libsekka.so.0.12` があり `libsekka.so.0.11` が無いこと（E4）と、`nix build ./libsekka` の出力の `lib/libsekka.so.0.12`、`nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file` の出力の `lib/fcitx5/sekka.so` の `NEEDED` が `libsekka.so.0.12` であることを確かめた。これらの flake のビルドは task の sidecar（base＋T001 の patch）の git+file のツリーで走ったもの。N6: `fcitx5-sekka/CMakeLists.txt` の diff は版の3行だけで、`PkgConfig::SEKKA` でのリンクのまま（静的リンク・rpath・ライブラリの直書きの変更は無い）。

### SC4 — SONAME の記述が `libsekka.so.0.12` になる: `libsekka/README.md:66` と `libsekka/README.en.md:77` の `lib/libsekka.so.0.11`、`fcitx5-sekka/packaging/nfpm.yaml:14` のコメント、`.github/ci/packages.sh:15` のコメントと `:145` の `grep -q "libsekka.so.0.11 => /"`。直した後、版上げで変える行の外のこれらのファイルの行は変わらず、`libsekka/README.md:242`・`README.en.md:260` の「0.11.0 から」の経緯の文と `PUBLISHING.md:96` の「`v0.11.0` には flake が無い」は残る。: pass
- ✅ diff はこの5行の `0.11`→`0.12` だけで、ほかの行は変わらない。HEAD の `git grep 'libsekka\.so\.0\.11'` は0件。`README.md:242`・`README.en.md:260`・`PUBLISHING.md:96` の経緯の文は HEAD に残る（E5・N7）。`.github/ci/packages.sh` の ldd の確認はコンテナが要るので静的な文字列の確認だけ（INTENT Risks のとおり）。

### SC5 — 差分は SC1〜SC4 の9ファイル（`libsekka/Cargo.toml`・`libsekka/Cargo.lock`・`libsekka/README.md`・`libsekka/README.en.md`・`fcitx5-sekka/CMakeLists.txt`・`fcitx5-sekka/flake.nix`・metainfo・`fcitx5-sekka/packaging/nfpm.yaml`・`.github/ci/packages.sh`）と task ファイルだけで、`Cargo.lock` の変化は `sekka` の版の1行だけ。`fcitx5-sekka/flake.lock` は作らない。project Verify（M016 と同じコマンド: flake のビルド4つ・tools/tests・cargo build/cinstall/test・clippy・fmt・cmake・ctest・`e2e/` の pytest）がレビュー対象 HEAD ですべて通る。: pass
- ✅ `git diff --stat ff18c8d b9fc664` は9ファイルと task ファイルだけ、`Cargo.lock` は `sekka` の版の1行だけ、HEAD に `fcitx5-sekka/flake.lock` は無い。`b9fc664..9d5b3bf` は `.project/build/verify-ledger.jsonl` だけで製品は同じ。記録された task Verify（exit 0）は project Verify の開発環境の全段を含む: tools/tests `147 passed`、cargo build・cinstall・`cargo test` `568 passed; 0 failed; 1 ignored`（ほかの test バイナリも 0 failed）、clippy `-D warnings`・`cargo fmt --check`（exit 0 の連鎖内）、cmake `Found sekka, version 0.12.0`、ctest `100% tests passed, 0 tests failed out of 120`、E2E `366 passed in 528.50s`、flake のビルド2つ（作業ツリーの git+file）。証拠の範囲: project Verify の残り（`git archive HEAD libsekka fcitx5-sekka` で作ったサブツリーだけのツリーでの flake のビルド2つ）は task Verify に含まれず、ship 時の `prepare-final` が project Verify としてレビュー対象 HEAD で走らせる。N1: diff は版の数字と SONAME の記述だけで、コード・C ABI・依存の版（`strsim = "0.11"`、`Cargo.lock` のほかの項）は変わらない。N3: diff に `e2e/`・`tools/`・`libsekka/src`・`fcitx5-sekka/src`・`fcitx5-sekka/test`・`fcitx5-sekka/bin` の変更は無く（`git diff --stat ff18c8d 9d5b3bf -- e2e tools fcitx5-sekka/src fcitx5-sekka/test libsekka/src fcitx5-sekka/bin` は空）、期待値の緩和・xfail・skip・`#[allow]`・`check_libsekka_tag.sh` の確認の緩和は無い。N4: Verify のコマンドに `dbus-run-session` は無く、E2E は `(cd e2e && pytest ...)` で `e2e/conftest.py` の隔離ハーネスを通る（`test_isolation_invariants.py` を含む 366 passed）。`~/.config/fcitx5` への書き込みは diff・コマンドに無い。E6 は dismissed。

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye: SC5 のサブツリーだけのツリー（`git archive HEAD`）での flake のビルド2つは task Verify の範囲外で、ship 時の project Verify で確かめる。
