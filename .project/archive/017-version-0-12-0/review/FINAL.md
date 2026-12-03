# Final Review — reused full wave

Reviewed HEAD: a5e5a9b59f601fac17a022a846b79b2b4d3735e8
Overall verdict: pass
Source review: .project/review/wave-1.cycle1.md
Source commit: 9d5b3bf6f2835725ce3442eda5097faebd9cdefd

## Success criteria

### SC1 — libsekka の版が 0.12.0 になる: `libsekka/Cargo.toml` の `[package]` の `version = "0.12.0"`、`libsekka/Cargo.lock` の `name = "sekka"` の項の `version = "0.12.0"`。開発環境で `cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib` の後、`pkg-config --modversion sekka` が `0.12.0` を返し、`$SEKKA_PREFIX/lib/libsekka.so.0.12.0` があってその SONAME が `libsekka.so.0.12` である。

- **Verdict**: met
- **Check**: none
- **Observed**: diff `libsekka/Cargo.toml:3`・`Cargo.lock:667` がちょうど `0.12.0`。記録された task Verify（exit 0）が開発環境の cinstall の後に `pkg-config --modversion sekka` = `0.12.0` と `libsekka.so.0.12.0` の SONAME `libsekka.so.0.12` を確かめた（E1）。N5: diff・task の Log・Verify のコマンドに `--push`・公開リモートへの push・`mirror/*` の push・`fcitx5-sekka/flake.lock` の作成・トークンの値は無い（`nix build` は `--no-write-lock-file`、stderr は `not writing modified lock file`、HEAD のツリーに `fcitx5-sekka/flake.lock` は無い）。
- **Reference**: .project/review/wave-1.cycle1.md — SC1
- **Finding**: none
- **Fix direction**: none

### SC2 — fcitx5-sekka の版の4か所が 0.12.0 になる: `fcitx5-sekka/CMakeLists.txt` の `project(fcitx5-sekka VERSION 0.12.0 LANGUAGES CXX)`、`# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.12.0`（行の形は変えない）、`pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.12.0)`、`fcitx5-sekka/flake.nix` の `libsekka.url = "github:YuSabo90002/libsekka/v0.12.0";`。`bin/check_libsekka_tag.sh` が実際のツリーで終了コード 0 を返す。`fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in` の `<releases>` の先頭に `<release version="0.12.0" date="YYYY-MM-DD"/>` が1行増え、日付は版上げの task が bound branch に land した日。既存の `<release>` 行（0.11.0〜0.1.0）は1文字も変わらない。

- **Verdict**: met
- **Check**: none
- **Observed**: diff `CMakeLists.txt:2,28,29`・`flake.nix:7` が版の数字だけを替える（E2・N2）。記録された task Verify（exit 0）で `./bin/check_libsekka_tag.sh` が終了コード 0。metainfo は先頭に `date="2026-12-04"` の1行追加だけで、既存行は不変（E3・N2）。日付は landing commit `b9fc664` の CommitDate 2026-12-04 +0900 と一致。
- **Reference**: .project/review/wave-1.cycle1.md — SC2
- **Finding**: none
- **Fix direction**: none

### SC3 — 0.12.0 で cinstall した libsekka に対して fcitx5-sekka をビルド・install すると、install した `sekka.so` の `NEEDED` に `libsekka.so.0.12` があり、`libsekka.so.0.11` は無い。flake のビルド（`nix build ./libsekka` と `nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file`）の出力にも `lib/libsekka.so.0.12` があり、`sekka.so` の `NEEDED` が `libsekka.so.0.12` である。

- **Verdict**: met
- **Check**: none
- **Observed**: 記録された task Verify（exit 0）が、install した `sekka.so`（`.sekka-prefix/lib64/fcitx5/sekka.so`）の `NEEDED` に `libsekka.so.0.12` があり `libsekka.so.0.11` が無いこと（E4）と、`nix build ./libsekka` の出力の `lib/libsekka.so.0.12`、`nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file` の出力の `lib/fcitx5/sekka.so` の `NEEDED` が `libsekka.so.0.12` であることを確かめた。これらの flake のビルドは task の sidecar（base＋T001 の patch）の git+file のツリーで走ったもの。N6: `fcitx5-sekka/CMakeLists.txt` の diff は版の3行だけで、`PkgConfig::SEKKA` でのリンクのまま（静的リンク・rpath・ライブラリの直書きの変更は無い）。
- **Reference**: .project/review/wave-1.cycle1.md — SC3
- **Finding**: none
- **Fix direction**: none

### SC4 — SONAME の記述が `libsekka.so.0.12` になる: `libsekka/README.md:66` と `libsekka/README.en.md:77` の `lib/libsekka.so.0.11`、`fcitx5-sekka/packaging/nfpm.yaml:14` のコメント、`.github/ci/packages.sh:15` のコメントと `:145` の `grep -q "libsekka.so.0.11 => /"`。直した後、版上げで変える行の外のこれらのファイルの行は変わらず、`libsekka/README.md:242`・`README.en.md:260` の「0.11.0 から」の経緯の文と `PUBLISHING.md:96` の「`v0.11.0` には flake が無い」は残る。

- **Verdict**: met
- **Check**: none
- **Observed**: diff はこの5行の `0.11`→`0.12` だけで、ほかの行は変わらない。HEAD の `git grep 'libsekka\.so\.0\.11'` は0件。`README.md:242`・`README.en.md:260`・`PUBLISHING.md:96` の経緯の文は HEAD に残る（E5・N7）。`.github/ci/packages.sh` の ldd の確認はコンテナが要るので静的な文字列の確認だけ（INTENT Risks のとおり）。
- **Reference**: .project/review/wave-1.cycle1.md — SC4
- **Finding**: none
- **Fix direction**: none

### SC5 — 差分は SC1〜SC4 の9ファイル（`libsekka/Cargo.toml`・`libsekka/Cargo.lock`・`libsekka/README.md`・`libsekka/README.en.md`・`fcitx5-sekka/CMakeLists.txt`・`fcitx5-sekka/flake.nix`・metainfo・`fcitx5-sekka/packaging/nfpm.yaml`・`.github/ci/packages.sh`）と task ファイルだけで、`Cargo.lock` の変化は `sekka` の版の1行だけ。`fcitx5-sekka/flake.lock` は作らない。project Verify（M016 と同じコマンド: flake のビルド4つ・tools/tests・cargo build/cinstall/test・clippy・fmt・cmake・ctest・`e2e/` の pytest）がレビュー対象 HEAD ですべて通る。

- **Verdict**: met
- **Check**: none
- **Observed**: `git diff --stat ff18c8d b9fc664` は9ファイルと task ファイルだけ、`Cargo.lock` は `sekka` の版の1行だけ、HEAD に `fcitx5-sekka/flake.lock` は無い。`b9fc664..9d5b3bf` は `.project/build/verify-ledger.jsonl` だけで製品は同じ。記録された task Verify（exit 0）は project Verify の開発環境の全段を含む: tools/tests `147 passed`、cargo build・cinstall・`cargo test` `568 passed; 0 failed; 1 ignored`（ほかの test バイナリも 0 failed）、clippy `-D warnings`・`cargo fmt --check`（exit 0 の連鎖内）、cmake `Found sekka, version 0.12.0`、ctest `100% tests passed, 0 tests failed out of 120`、E2E `366 passed in 528.50s`、flake のビルド2つ（作業ツリーの git+file）。証拠の範囲: project Verify の残り（`git archive HEAD libsekka fcitx5-sekka` で作ったサブツリーだけのツリーでの flake のビルド2つ）は task Verify に含まれず、ship 時の `prepare-final` が project Verify としてレビュー対象 HEAD で走らせる。N1: diff は版の数字と SONAME の記述だけで、コード・C ABI・依存の版（`strsim = "0.11"`、`Cargo.lock` のほかの項）は変わらない。N3: diff に `e2e/`・`tools/`・`libsekka/src`・`fcitx5-sekka/src`・`fcitx5-sekka/test`・`fcitx5-sekka/bin` の変更は無く（`git diff --stat ff18c8d 9d5b3bf -- e2e tools fcitx5-sekka/src fcitx5-sekka/test libsekka/src fcitx5-sekka/bin` は空）、期待値の緩和・xfail・skip・`#[allow]`・`check_libsekka_tag.sh` の確認の緩和は無い。N4: Verify のコマンドに `dbus-run-session` は無く、E2E は `(cd e2e && pytest ...)` で `e2e/conftest.py` の隔離ハーネスを通る（`test_isolation_invariants.py` を含む 366 passed）。`~/.config/fcitx5` への書き込みは diff・コマンドに無い。E6 は dismissed。
- **Reference**: .project/review/wave-1.cycle1.md — SC5
- **Finding**: none
- **Fix direction**: none
