---
id: T001
title: 両サブツリーの版を 0.8.0 にそろえる
wave: 1
deps: []
status: done
agent: build_t001
base: 7d6b5bf56e6bf4ad5a152c736dc31f2dacc86d56
worktree: null
task_branch: null
files:
  - libsekka/Cargo.toml
  - libsekka/Cargo.lock
  - fcitx5-sekka/CMakeLists.txt
  - fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in
---

# T001 — 両サブツリーの版を 0.8.0 にそろえる

## Context

M010 で libsekka に C ABI の関数 `sekka_context_set_key_options` が増え、fcitx5-sekka がそれを呼ぶ（`fcitx5-sekka/src/sekka.cpp:864`）。版は両方とも 0.7.2 のままで、公開 libsekka の `v0.7.2` にはその関数が無い。ユーザーの裁定は「1: a（0.8.0） 2: a（そろえる） 3: a（>=0.8.0） 4: a（ship 後に手で） 5: a（取り込む日）」。版の記述は `libsekka/Cargo.toml:3`・`libsekka/Cargo.lock` の `name = "sekka"` の項・`fcitx5-sekka/CMakeLists.txt:2`（`project(VERSION)`）・`:28`（`# GITHUB_ACTION_BUILD_SEKKA_VERSION=`、`fcitx5-sekka/bin/sekka_version.sh` が読む）・`:29`（`pkg_check_modules` の下限）・metainfo の `<releases>` だけで、版の文字列を固定するテストは無い（inspect の codebase map）。M006（`f6e2201`）・M008 T002（`4e799ac`）が同じ形の版上げ。

## Approach

- 4ファイルの版の数字だけを書き換える。コード・C ABI・依存の版・README・`PUBLISHING.md` は触らない（INTENT N1・Scope: out）。
- `libsekka/Cargo.lock` は `sekka` の項の `version` の1行だけを変える。`cargo update` などで依存の版を動かさない（`cargo build --offline` で lock が書き換わる場合も、`sekka` の1行以外の差分を残さない）。
- `# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.8.0` は今の行の形のまま数字だけを替える（N2）。
- metainfo は `<releases>` の直後に `<release version="0.8.0" date="<YYYY-MM-DD>"/>` を1行足す（既存の行と同じ字下げ）。日付はこの task を land する日。既存の `<release>` 行は1文字も変えない（N2）。
- `fcitx5-sekka/CMakeLists.txt` のリンクの仕方（`PkgConfig::SEKKA`）は変えない。静的リンク・rpath・ライブラリの直書きで `NEEDED` を合わせない（N6）。
- テストの期待値を緩めない。xfail・skip・`#[allow]` を足さない（N3）。
- E2E は `e2e/conftest.py` の隔離ハーネスだけで行う。`dbus-run-session` を使わず、`~/.config/fcitx5` に書き込まず、実デスクトップの fcitx5 に触れない（N4）。
- 公開リポジトリへの push・タグ、origin の `mirror/*` の push、`tools/mirror.sh --push` はしない（N5、公開は ship 後の手作業）。

## Interface contract

- None

## Intent coverage

- SC1
- SC2
- SC3
- SC4

## Acceptance criteria

1. SC1: `libsekka/Cargo.toml` の `[package]` が `version = "0.8.0"`、`libsekka/Cargo.lock` の `name = "sekka"` の次の行が `version = "0.8.0"`。cinstall の後 `pkg-config --modversion sekka` が `0.8.0`、`$SEKKA_PREFIX/lib/libsekka.so.0.8.0` の SONAME が `libsekka.so.0.8`（E1: ちょうど `0.8.0`・`libsekka.so.0.8`）。
2. SC2: `fcitx5-sekka/CMakeLists.txt` に `project(fcitx5-sekka VERSION 0.8.0 LANGUAGES CXX)`・`# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.8.0`・`pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.8.0)` がある（E2: どれもちょうど `0.8.0`、下限は `>=0.8.0`）。metainfo の `<releases>` の次の行が `<release version="0.8.0" date="YYYY-MM-DD"/>` で、日付は land した日（E3: 先頭、`YYYY-MM-DD`）。0.7.2〜0.1.0 の `<release>` 行は変わらない。
3. SC3: install した `sekka.so` の `NEEDED` に `libsekka.so.0.8` があり、`libsekka.so.0.7` は無い（E4: 古い `.so.0.x` が prefix に残っていても 0.8 に結び付く）。
4. SC4: 差分は `files` の4ファイルと、この task ファイルだけ。`Cargo.lock` の変化は `sekka` の版の1行だけ。project Verify がすべて通る。

## Verify

```bash
grep -qxF 'version = "0.8.0"' libsekka/Cargo.toml && grep -A1 -xF 'name = "sekka"' libsekka/Cargo.lock | grep -qxF 'version = "0.8.0"' && grep -qxF 'project(fcitx5-sekka VERSION 0.8.0 LANGUAGES CXX)' fcitx5-sekka/CMakeLists.txt && grep -qxF '# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.8.0' fcitx5-sekka/CMakeLists.txt && grep -qxF 'pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.8.0)' fcitx5-sekka/CMakeLists.txt && grep -A1 -F '<releases>' fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in | grep -qE '^    <release version="0\.8\.0" date="[0-9]{4}-[0-9]{2}-[0-9]{2}"/>$' && grep -qxF '    <release version="0.7.2" date="2026-11-28"/>' fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in && grep -qxF '    <release version="0.1.0" date="2026-09-26"/>' fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in && nix develop --command rustc --version | grep -qF 'rustc 1.100.1' && nix develop --command bash -c 'export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-final) && test "$(pkg-config --modversion sekka)" = 0.8.0 && readelf -d "$SEKKA_PREFIX/lib/libsekka.so.0.8.0" | grep -qF "Library soname: [libsekka.so.0.8]" && SO="$(find "$SEKKA_PREFIX" -path "*/fcitx5/sekka.so" | head -n1)" && test -n "$SO" && readelf -d "$SO" | grep -qF "Shared library: [libsekka.so.0.8]" && ! readelf -d "$SO" | grep -qF "libsekka.so.0.7"' && git diff --quiet -- libsekka/Cargo.lock
```
<!-- 最後の git diff は、Verify の cargo build が Cargo.lock を書き換えていないこと（lock の版を手で合わせ忘れていないこと）を確かめる。差分が `sekka` の1行だけであることはレビューが diff で見る（SC4）。 -->

Heavy: yes

## Log

- 2026-11-29 — created by orchestrator (quick lane)
- 2026-11-29 — build_t001: 4ファイルの版の数字だけを書き換えた。`libsekka/Cargo.toml` と `libsekka/Cargo.lock`（`sekka` の項の `version` 1行）を 0.8.0、`fcitx5-sekka/CMakeLists.txt` の `project(VERSION)`・`GITHUB_ACTION_BUILD_SEKKA_VERSION`・`pkg_check_modules` の下限を 0.8.0（行の形はそのまま）、metainfo の `<releases>` の直後に `<release version="0.8.0" date="2026-11-29"/>` を1行足した（既存の行は不変）。Verify を worktree の根で実行: grep の検査・rustc 1.100.1・tools/tests 60 passed・cargo test lib 542 passed（ほか全 ok）・clippy・fmt・cmake・ctest 101/101・E2E 313 passed + 1 xfailed、いずれも通過。全体の終了コードは 1。原因は2つで、どちらも許可されたパスの外にある。(1) シェルが `LANG=ja_JP.UTF-8` で、`readelf -d` が日本語の訳語（「ライブラリの soname」「共有ライブラリ」）を出すため、英語の `Library soname:`・`Shared library:` の grep に一致しない。`LC_ALL=C` で同じ検査を再実行すると通過（modversion 0.8.0、SONAME `libsekka.so.0.8`、`lib64/fcitx5/sekka.so` の NEEDED は `libsekka.so.0.8` だけで 0.7 は無い）。(2) 末尾の `git diff --quiet -- libsekka/Cargo.lock` は、版の1行の変更がまだコミットされていないため 1 を返す。HEAD との差分は `sekka` の版の1行だけで、cargo build による書き換えは無い。コミット後の隔離再実行は `LC_ALL=C` のもとで行う必要がある。
- 2026-11-28 — orchestrator Verify (sidecar gsd-path-verify/task-t001-verify): pass, exit 0; output tail:
  ```
      Checking parking_lot_core v0.8.6
      Checking fs2 v0.4.3
      Checking memmap2 v0.9.11
      Checking is-terminal v0.4.17
      Checking getrandom v0.4.2
      Checking rayon v1.11.0
      Checking parking_lot v0.11.2
      Checking sled v0.34.7
      Checking regex v1.12.3
      Checking clap v4.6.0
      Checking serde v1.0.228
      Checking serde_json v1.0.149
      Checking tempfile v3.27.0
      Checking tinytemplate v1.2.1
      Checking sekka v0.8.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t001-verify/libsekka)
      Checking half v2.7.1
      Checking ciborium-ll v0.2.2
      Checking ciborium v0.2.2
      Checking criterion v0.5.1
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 5.19s
  ```
