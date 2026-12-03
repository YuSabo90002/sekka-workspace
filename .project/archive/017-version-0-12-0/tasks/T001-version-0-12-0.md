---
id: T001
title: 両サブツリーの版を 0.12.0 にそろえ、libsekka.so.0.11 の記述を 0.12 に直す
wave: 1
deps: []
status: done
agent: build_t001
base: ff18c8dfc6c3c06179c105cad486bb8d42522815
worktree: null
task_branch: null
files:
  - libsekka/Cargo.toml
  - libsekka/Cargo.lock
  - libsekka/README.md
  - libsekka/README.en.md
  - fcitx5-sekka/CMakeLists.txt
  - fcitx5-sekka/flake.nix
  - fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in
  - fcitx5-sekka/packaging/nfpm.yaml
  - .github/ci/packages.sh
---

# T001 — 両サブツリーの版を 0.12.0 にそろえ、libsekka.so.0.11 の記述を 0.12 に直す

## Context

M016 で公開2リポジトリ用の flake・公開 CI（`nix.yml`・`release.yml`）・deb/rpm のパッケージ・README のインストールの節を足したが、版は両方とも 0.11.0 のままで公開もしていない（公開リポジトリは `v0.11.0`）。0.11.0 からの製品コード（`libsekka/src`・`fcitx5-sekka/src`）の差分は無い。ユーザーの裁定は「版上げ」「1. (a) 2. (a) 3. (a) 4. (a)」「端と禁止事項: 全部おすすめ approve」（1: 両方 0.12.0・下限 `>=0.12.0`・flake.nix のタグ `v0.12.0`、2: `libsekka.so.0.11` の記述を `.so.0.12` に直す、3: 公開は ship と merge の後の手作業、4: metainfo の日付は版を上げる作業の日、release-notes は変えない）。

今の行（evidence-codebase.md、`fb8e39b`）:

- `libsekka/Cargo.toml:3` `version = "0.11.0"`。`libsekka/Cargo.lock:666-667` は `name = "sekka"` の次の行 `version = "0.11.0"`。
- `fcitx5-sekka/CMakeLists.txt:2` `project(fcitx5-sekka VERSION 0.11.0 LANGUAGES CXX)`、`:28` `# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.11.0`（`fcitx5-sekka/bin/sekka_version.sh` と `fcitx5-sekka/bin/check_libsekka_tag.sh` が読む）、`:29` `pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.11.0)`。
- `fcitx5-sekka/flake.nix:7` `    libsekka.url = "github:YuSabo90002/libsekka/v0.11.0";`。`fcitx5-sekka/bin/check_libsekka_tag.sh` はこのタグが `"v" + GITHUB_ACTION_BUILD_SEKKA_VERSION` と一致することを確かめ、`tools/tests/test_fcitx5_sekka_flake.py` が実際のツリーで呼ぶ。
- metainfo の `<releases>` の先頭は `    <release version="0.11.0" date="2026-12-03"/>`、最後は `    <release version="0.1.0" date="2026-09-26"/>`。
- `libsekka/README.md:66` `（`lib/libsekka.so.0.11`、`lib/pkgconfig/sekka.pc`、`include/sekka/sekka.h`、`、`libsekka/README.en.md:77` `` (`lib/libsekka.so.0.11`, `lib/pkgconfig/sekka.pc`, `include/sekka/sekka.h` and ``。
- `fcitx5-sekka/packaging/nfpm.yaml:14` `# libsekka is a dependency, never bundled: both packages would carry libsekka.so.0.11.`
- `.github/ci/packages.sh:15` `#       a dictionary, sekka.so in the addon dir resolves every library (libsekka.so.0.11`、`:145` `check grep -q "libsekka.so.0.11 => /" <<<"$ldd_out"`（コンテナで作ったパッケージの `sekka.so` の ldd の確認）。
- 変えない経緯の文: `libsekka/README.md:242`（「0.11.0 からの、SymSpell の段の中の候補の並べ方」）、`libsekka/README.en.md:260`（"since 0.11.0"）、`PUBLISHING.md:96`（「`v0.11.0` には flake が無い」）。`libsekka/Cargo.toml:23` の `strsim = "0.11"` と `Cargo.lock` のほかの crate の `0.11.x` は依存の版で、対象外。

M015（`.project/archive/015-version-0-11-0/tasks/T001-version-0-11-0.md`）が同じ形の版上げ。

## Approach

- 版の数字と SONAME の記述だけを書き換える。コード・C ABI・依存の版・fcitx5-sekka の README・`PUBLISHING.md`・release-notes・`fcitx5-sekka/bin/check_libsekka_tag.sh`（`:21` のコメントは入力の形の例）は触らない（INTENT N1・Scope: out）。
- `libsekka/Cargo.lock` は `sekka` の項の `version` の1行だけを変える。`cargo update` などで依存の版を動かさない（`cargo build --offline` で lock が書き換わる場合も、`sekka` の1行以外の差分を残さない）。
- `# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.12.0` は今の行の形のまま数字だけを替える（N2）。flake.nix の行も形を変えず `v0.11.0` を `v0.12.0` にするだけ。
- metainfo は `<releases>` の直後に `    <release version="0.12.0" date="YYYY-MM-DD"/>` を1行足す（既存の行と同じ4つの空白の字下げ）。日付はこの task を land する日。既存の `<release>` 行（0.11.0〜0.1.0）は1文字も変えない（N2）。
- `libsekka.so.0.11` を `libsekka.so.0.12` に替える5か所（README 日英・nfpm.yaml・packages.sh の2行）は、その部分の文字だけを替え、行の位置・ほかの文字は変えない。経緯の文（E5・N7）は変えない。
- fcitx5-sekka の flake の lock ファイルは作らない（`nix build` は `--no-write-lock-file` を付ける。N5）。
- `fcitx5-sekka/CMakeLists.txt` のリンクの仕方（`PkgConfig::SEKKA`）は変えない。静的リンク・rpath・ライブラリの直書きで `NEEDED` を合わせない（N6）。
- テストの期待値・`check_libsekka_tag.sh` の確認を緩めない。xfail・skip・`#[allow]` を足さない（N3）。
- E2E は `e2e/conftest.py` の隔離ハーネスだけで行う。`dbus-run-session` を使わず、`~/.config/fcitx5` に書き込まず、実デスクトップの fcitx5 に触れない（N4）。
- 公開リポジトリへの push・タグ、origin の `mirror/*` の push、`tools/mirror.sh --push` はしない。Cachix のトークンの値はどこにも書かない（N5）。
- `readelf` はロケールで訳語を出す（M011 T001 の Log）。手で確かめるときも `LC_ALL=C` を付ける。スクリプトはガードの都合で `sh bin/...` でなく `./bin/...` で呼ぶ（M016）。

## Interface contract

- None

## Intent coverage

- SC1
- SC2
- SC3
- SC4
- SC5

## Acceptance criteria

1. SC1: `libsekka/Cargo.toml` の `[package]` が `version = "0.12.0"`、`libsekka/Cargo.lock` の `name = "sekka"` の次の行が `version = "0.12.0"`。cinstall の後 `pkg-config --modversion sekka` が `0.12.0`、`$SEKKA_PREFIX/lib/libsekka.so.0.12.0` の SONAME が `libsekka.so.0.12`（E1: ちょうど `0.12.0`・`libsekka.so.0.12`）。
2. SC2: `fcitx5-sekka/CMakeLists.txt` に `project(fcitx5-sekka VERSION 0.12.0 LANGUAGES CXX)`・`# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.12.0`・`pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.12.0)` があり、`fcitx5-sekka/flake.nix` に `    libsekka.url = "github:YuSabo90002/libsekka/v0.12.0";` がある（E2: どれもちょうど `0.12.0`、下限は `>=0.12.0`、タグは `v0.12.0`）。`fcitx5-sekka` の根で `./bin/check_libsekka_tag.sh` が終了コード 0。metainfo の `<releases>` の次の行が `<release version="0.12.0" date="YYYY-MM-DD"/>` で、日付は land した日（E3: 先頭、`YYYY-MM-DD`）。0.11.0〜0.1.0 の `<release>` 行は変わらない。
3. SC3: install した `sekka.so` の `NEEDED` に `libsekka.so.0.12` があり、`libsekka.so.0.11` は無い（E4: 古い `.so.0.x` が prefix に残っていても 0.12 に結び付く）。`nix build ./libsekka` の出力に `lib/libsekka.so.0.12` があり、`nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file` の出力の `lib/fcitx5/sekka.so` の `NEEDED` が `libsekka.so.0.12`。
4. SC4: `libsekka/README.md`・`libsekka/README.en.md` に `lib/libsekka.so.0.12` があり、両 README・`fcitx5-sekka/packaging/nfpm.yaml`・`.github/ci/packages.sh` に `libsekka.so.0.11` という文字列が無い。`.github/ci/packages.sh` に `check grep -q "libsekka.so.0.12 => /" <<<"$ldd_out"` の行がある。経緯の文（`libsekka/README.md` の「0.11.0 からの、SymSpell の段の中の候補の並べ方」、`README.en.md` の "since 0.11.0"、`PUBLISHING.md` の「`v0.11.0` には flake が無い」）は残る（E5・N7）。両 README の行数は変わらない。
5. SC5: 差分は `files` の9ファイルと、この task ファイルだけ。`Cargo.lock` の変化は `sekka` の版の1行だけ。`fcitx5-sekka/flake.lock` は無い。project Verify がすべて通る。

## Verify

```bash
export LC_ALL=C && grep -qxF 'version = "0.12.0"' libsekka/Cargo.toml && grep -A1 -xF 'name = "sekka"' libsekka/Cargo.lock | grep -qxF 'version = "0.12.0"' && grep -qxF 'project(fcitx5-sekka VERSION 0.12.0 LANGUAGES CXX)' fcitx5-sekka/CMakeLists.txt && grep -qxF '# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.12.0' fcitx5-sekka/CMakeLists.txt && grep -qxF 'pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.12.0)' fcitx5-sekka/CMakeLists.txt && grep -qxF '    libsekka.url = "github:YuSabo90002/libsekka/v0.12.0";' fcitx5-sekka/flake.nix && (cd fcitx5-sekka && ./bin/check_libsekka_tag.sh) && grep -A1 -F '<releases>' fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in | grep -qE '^    <release version="0\.12\.0" date="[0-9]{4}-[0-9]{2}-[0-9]{2}"/>$' && grep -qxF '    <release version="0.11.0" date="2026-12-03"/>' fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in && grep -qxF '    <release version="0.1.0" date="2026-09-26"/>' fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in && grep -q 'lib/libsekka\.so\.0\.12' libsekka/README.md && grep -q 'lib/libsekka\.so\.0\.12' libsekka/README.en.md && ! grep -qF 'libsekka.so.0.11' libsekka/README.md libsekka/README.en.md fcitx5-sekka/packaging/nfpm.yaml .github/ci/packages.sh && grep -qxF 'check grep -q "libsekka.so.0.12 => /" <<<"$ldd_out"' .github/ci/packages.sh && grep -qF '0.11.0 からの、SymSpell の段の中の候補の並べ方' libsekka/README.md && grep -qF 'since 0.11.0' libsekka/README.en.md && grep -qF '`v0.11.0` には flake が無い' PUBLISHING.md && ! ls fcitx5-sekka | grep -qx 'flake\.lock' && test "$(git show HEAD:libsekka/README.md | wc -l)" = "$(wc -l < libsekka/README.md)" && test "$(git show HEAD:libsekka/README.en.md | wc -l)" = "$(wc -l < libsekka/README.en.md)" && L="$(nix build ./libsekka --no-link --print-out-paths)" && F="$(nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link --print-out-paths)" && ls "$L/lib" | grep -qx 'libsekka\.so\.0\.12' && ! ls fcitx5-sekka | grep -qx 'flake\.lock' && export L F && nix develop --command rustc --version | grep -qF 'rustc 1.100.1' && nix develop --command bash -c 'export LC_ALL=C CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && readelf -d "$F/lib/fcitx5/sekka.so" | grep -qF "Shared library: [libsekka.so.0.12]" && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-final) && test "$(pkg-config --modversion sekka)" = 0.12.0 && readelf -d "$SEKKA_PREFIX/lib/libsekka.so.0.12.0" | grep -qF "Library soname: [libsekka.so.0.12]" && SO="$(find "$SEKKA_PREFIX" -path "*/fcitx5/sekka.so" | head -n1)" && test -n "$SO" && readelf -d "$SO" | grep -qF "Shared library: [libsekka.so.0.12]" && ! readelf -d "$SO" | grep -qF "libsekka.so.0.11"' && git diff --quiet -- libsekka/Cargo.lock
```
<!-- README の行数の比較と末尾の git diff は、隔離の再実行（base＋この task の patch をコミットした状態）で HEAD が patch を含む前提（M015 T001 と同じ）。flake のビルドは git+file の ./libsekka・./fcitx5-sekka で、作業ツリーの追跡済みファイルを見る。サブツリーだけのツリー（git archive HEAD）の flake のビルドは project Verify が確かめる。差分が `sekka` の1行だけであることはレビューが diff で見る（SC5）。 -->

Heavy: yes

## Log

- 2026-12-04 — created by orchestrator (quick lane)
- 2026-12-04 — build_t001: 9ファイルの版と SONAME の記述を書き換えた（Cargo.toml・Cargo.lock の `sekka` の1行・CMakeLists の3か所・flake.nix のタグ `v0.12.0`・metainfo の先頭に `<release version="0.12.0" date="2026-12-04"/>`・README 日英・nfpm.yaml・packages.sh の2行）。経緯の文と `strsim = "0.11"` は変えていない。Verify を primary worktree（未コミット）で実行し、末尾の `git diff --quiet -- libsekka/Cargo.lock` を除く部分が終了コード 0（tools/tests 147 passed、cargo test 568 passed 1 ignored、ctest 120/120、E2E 366 passed、nix build 2つ・readelf の確認も通過）。末尾の `git diff --quiet` は HEAD が patch を含む前提（Verify のコメントどおり）で、未コミットの今は `Cargo.lock` が `sekka` の版の1行だけ差分（numstat 1 1）で、cargo による追加の書き換えは無い。`fcitx5-sekka/flake.lock` は作られていない。
- 2026-12-03 — orchestrator Verify (sidecar gsd-path-verify/task-t001-verify): pass, exit 0; output tail:
  ```
      Checking memmap2 v0.9.11
      Checking is-terminal v0.4.17
      Checking getrandom v0.4.2
      Checking regex-automata v0.4.14
      Checking parking_lot v0.11.2
      Checking rayon v1.11.0
      Checking criterion-plot v0.5.0
      Checking sled v0.34.7
      Checking clap v4.6.0
      Checking serde v1.0.228
      Checking serde_json v1.0.149
      Checking tempfile v3.27.0
      Checking regex v1.12.3
      Checking tinytemplate v1.2.1
      Checking sekka v0.12.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t001-verify/libsekka)
      Checking half v2.7.1
      Checking ciborium-ll v0.2.2
      Checking ciborium v0.2.2
      Checking criterion v0.5.1
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 2.84s
  ```
