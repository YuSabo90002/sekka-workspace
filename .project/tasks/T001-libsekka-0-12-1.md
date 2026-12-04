---
id: T001
title: libsekka の版を 0.12.1 に上げる（SONAME は libsekka.so.0.12 のまま、fcitx5-sekka は変えない）
wave: 1
deps: []
status: pending
agent: null
base: null
worktree: null
task_branch: null
files:
  - libsekka/Cargo.toml
  - libsekka/Cargo.lock
---

# T001 — libsekka の版を 0.12.1 に上げる（SONAME は libsekka.so.0.12 のまま、fcitx5-sekka は変えない）

## Context

M018 のロック待ちの修正（ユーザー辞書を開くとき sled のロックが外れるのを上限 1 秒で待つ。`libsekka/src/dictionary/user_dict.rs:157` の `LOCK_WAIT_LIMIT`）は、モノレポと公開 libsekka の master（`8546562`）にはあるが、公開 libsekka の `v0.12.0` タグ（`e6c8133`）とその Release には入っていない（evidence-codebase.md）。ユーザーの裁定「1. (a)」（2026-12-05）: M019 は libsekka だけを 0.12.1 にし、merge の後に libsekka `v0.12.1` として手作業で公開する。fcitx5-sekka の 0.12.1（CMake・metainfo・下限・`flake.nix`・`flake.lock`）は、`check_libsekka_tag.sh` が fcitx5-sekka の版と lock のタグの一致を求め、lock は公開済みのタグでしか作れないので、公開の後の M020 で行う。

今の行（`2cfa07c`）:

- `libsekka/Cargo.toml:3` `version = "0.12.0"`。
- `libsekka/Cargo.lock:666-667` は `name = "sekka"` の次の行 `version = "0.12.0"`。
- `libsekka/src/capi.rs:809` の `VERSION` は `env!("CARGO_PKG_VERSION")` から作られ、`capi.rs:2153` のテストも同じ値と比べるので、コードの変更は要らない。
- SONAME は cargo-c が 0.x の版から major.minor で作る `libsekka.so.0.12`。0.12.1 でも変わらない（0.12.0 の `libsekka.so.0.12.0` が `libsekka.so.0.12.1` になるだけ）。
- fcitx5-sekka: `fcitx5-sekka/CMakeLists.txt:2` `project(fcitx5-sekka VERSION 0.12.0 LANGUAGES CXX)`・`:28` `# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.12.0`・`:29` `pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.12.0)`、`fcitx5-sekka/flake.nix:7` `v0.12.0`、`fcitx5-sekka/flake.lock` は libsekka `v0.12.0`（`e6c8133798c71025a2e0ff1ea0a75669593b1a2d`）。どれも変えない。

M017（版 0.12.0）の T001 が同じ形の版上げ（`libsekka/` の部分）。

## Approach

- `libsekka/Cargo.toml` の `[package]` の `version` と、`libsekka/Cargo.lock` の `sekka` の項の `version` の2行だけを `0.12.1` にする。`cargo update` などで依存の版を動かさない。`cargo build --offline` で lock が書き換わる場合も、`sekka` の1行以外の差分を残さない（E2）。
- `libsekka/src/`・C ABI・README・`PUBLISHING.md`・fcitx5-sekka のどのファイルも触らない（N2、INTENT Scope: out）。fcitx5-sekka の下限 `sekka>=0.12.0` は上げない（E3）。`fcitx5-sekka/flake.lock` を作り直さない（`nix build` で `--override-input` を使うときは `--no-write-lock-file` を付ける。E4）。
- テストの期待値・`check_libsekka_tag.sh` の確認を緩めない。xfail・skip・`#[allow]` を足さない。
- E2E を走らせる場合は `e2e/conftest.py` の隔離ハーネスだけで行う。`dbus-run-session` を使わず、`~/.config/fcitx5` に書き込まず、実デスクトップの fcitx5 に触れない（N4）。
- 公開リポジトリへの push・タグ、`gh release` の操作、origin の `mirror/*` の push、`tools/mirror.sh --push` はしない。Cachix のトークンの値はどこにも書かない（N1）。
- `readelf` はロケールで訳語を出すので `LC_ALL=C` を付ける。スクリプトはガードの都合で `sh bin/...` でなく `./bin/...` で呼ぶ。

## Interface contract

- None

## Intent coverage

- SC1
- SC2
- SC4

## Acceptance criteria

1. SC1: `libsekka/Cargo.toml` の `[package]` が `version = "0.12.1"`、`libsekka/Cargo.lock` の `name = "sekka"` の次の行が `version = "0.12.1"` で、`Cargo.lock` の base からの変化はこの1行だけ（E2）。cinstall の後 `pkg-config --modversion sekka` が `0.12.1`、`$SEKKA_PREFIX/lib/libsekka.so.0.12.1` の SONAME が `libsekka.so.0.12`（E1: ちょうど 0.12.1、SONAME は 0.13 にならない）。`nix build ./libsekka` の出力の `lib/` に `libsekka.so.0.12.1` と `libsekka.so.0.12` がある。
2. SC2: base（`2cfa07c`）からの `fcitx5-sekka/` の差分が空（`flake.lock` は `v0.12.0` のまま、下限は `>=0.12.0` のまま。E3・E4・N2）。0.12.1 で cinstall した libsekka に対して fcitx5-sekka の cmake・ビルド・install・ctest が通り、install した `sekka.so` の `NEEDED` に `libsekka.so.0.12` がある。`fcitx5-sekka` の根で `./bin/check_libsekka_tag.sh` が終了コード 0。`nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link` の `lib/fcitx5/sekka.so` の `NEEDED` が `libsekka.so.0.12`、lock のとおりの `nix build ./fcitx5-sekka --no-link` も成功する。
3. SC4: base からの差分（`.project/` を除く）は `libsekka/Cargo.toml`・`libsekka/Cargo.lock`・`PUBLISHING.md`（T002）だけ。`libsekka/src/` は変わらず、`libsekka/src/dictionary/user_dict.rs` に `LOCK_WAIT_LIMIT` がある。`cargo test`・`clippy`・`fmt --check` が通る。project Verify は ship で走る。

## Verify

```bash
export LC_ALL=C && B=2cfa07c80a9fc1f103e6a27c2896ac39b26893d3 && grep -qxF 'version = "0.12.1"' libsekka/Cargo.toml && grep -A1 -xF 'name = "sekka"' libsekka/Cargo.lock | grep -qxF 'version = "0.12.1"' && test "$(git diff --numstat "$B" -- libsekka/Cargo.lock | cut -f1,2)" = "$(printf '1\t1')" && git diff --quiet "$B" -- fcitx5-sekka libsekka/src && test -z "$(git diff --name-only "$B" -- . ':(exclude).project' ':(exclude)libsekka/Cargo.toml' ':(exclude)libsekka/Cargo.lock' ':(exclude)PUBLISHING.md')" && grep -qF 'const LOCK_WAIT_LIMIT' libsekka/src/dictionary/user_dict.rs && (cd fcitx5-sekka && ./bin/check_libsekka_tag.sh) && L="$(nix build ./libsekka --no-link --print-out-paths)" && ls "$L/lib" | grep -qx 'libsekka\.so\.0\.12\.1' && ls "$L/lib" | grep -qx 'libsekka\.so\.0\.12' && F="$(nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link --print-out-paths)" && nix build ./fcitx5-sekka --no-link && git diff --quiet "$B" -- fcitx5-sekka/flake.lock && export F && nix develop --command bash -c 'export LC_ALL=C CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" && readelf -d "$F/lib/fcitx5/sekka.so" | grep -qF "Shared library: [libsekka.so.0.12]" && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check) && test "$(pkg-config --modversion sekka)" = 0.12.1 && readelf -d "$SEKKA_PREFIX/lib/libsekka.so.0.12.1" | grep -qF "Library soname: [libsekka.so.0.12]" && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && SO="$(find "$SEKKA_PREFIX" -path "*/fcitx5/sekka.so" | head -n1)" && test -n "$SO" && readelf -d "$SO" | grep -qF "Shared library: [libsekka.so.0.12]"' && git diff --quiet -- libsekka/Cargo.lock
```
<!-- `git diff <base> -- …` は base と作業ツリーを比べるので、patch がコミット済みでも未コミットでも同じに働く。末尾の `git diff --quiet -- libsekka/Cargo.lock` は、隔離の再実行（base＋この task の patch をコミットした状態）で cargo が lock を書き換えていないこと（M017 T001 と同じ前提）。E2E は project Verify が ship で走らせる。 -->

Heavy: yes

## Log

- 2026-12-05 — created by orchestrator (quick lane)
