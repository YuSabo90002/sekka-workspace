---
id: T001
title: libsekka の版を 0.12.1 に上げる（SONAME は libsekka.so.0.12 のまま、fcitx5-sekka は変えない）
wave: 1
deps: []
status: done
agent: build_t001
base: 798384bb47c893e7216ca76a018e0d5b3c949251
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
export LC_ALL=C && B=2cfa07c80a9fc1f103e6a27c2896ac39b26893d3 && grep -qxF 'version = "0.12.1"' libsekka/Cargo.toml && grep -A1 -xF 'name = "sekka"' libsekka/Cargo.lock | grep -qxF 'version = "0.12.1"' && test "$(git diff --numstat "$B" -- libsekka/Cargo.lock | cut -f1,2)" = "$(printf '1\t1')" && git diff --quiet "$B" -- fcitx5-sekka libsekka/src && test -z "$(git diff --name-only "$B" -- . ':(exclude).project' ':(exclude)libsekka/Cargo.toml' ':(exclude)libsekka/Cargo.lock' ':(exclude)PUBLISHING.md')" && grep -qF 'const LOCK_WAIT_LIMIT' libsekka/src/dictionary/user_dict.rs && (cd fcitx5-sekka && ./bin/check_libsekka_tag.sh) && L="$(nix build ./libsekka --no-link --print-out-paths)" && ls "$L/lib" | grep -qx 'libsekka\.so\.0\.12\.1' && ls "$L/lib" | grep -qx 'libsekka\.so\.0\.12' && F="$(nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link --print-out-paths)" && nix build ./fcitx5-sekka --no-link && git diff --quiet "$B" -- fcitx5-sekka/flake.lock && export F && nix develop --command bash -c 'export LC_ALL=C CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" && readelf -d "$F/lib/fcitx5/sekka.so" | grep -qF "Shared library: [libsekka.so.0.12]" && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check) && test "$(pkg-config --modversion sekka)" = 0.12.1 && readelf -d "$SEKKA_PREFIX/lib/libsekka.so.0.12.1" | grep -qF "Library soname: [libsekka.so.0.12]" && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && SO="$(find "$SEKKA_PREFIX" -path "*/fcitx5/sekka.so" | head -n1)" && test -n "$SO" && readelf -d "$SO" | grep -qF "Shared library: [libsekka.so.0.12]"' && test "$(git diff --numstat "$B" -- libsekka/Cargo.lock | cut -f1,2)" = "$(printf '1\t1')"
```
<!-- `git diff <base> -- …` は base と作業ツリーを比べるので、patch がコミット済みでも未コミットでも同じに働く。末尾の numstat の比較は、cargo の build・test の後も `Cargo.lock` の base からの変化が `sekka` の1行のままであること（cargo が lock を書き換えていないこと）。`finish` は未コミットの isolate で Verify を走らせるので、HEAD との比較は使わない。E2E は project Verify が ship で走らせる。 -->

Heavy: yes

## Log

- 2026-12-05 — created by orchestrator (quick lane)
- 2026-12-05 — coder (build_t001): `libsekka/Cargo.toml` の `[package]` の `version` と `libsekka/Cargo.lock` の `sekka` の項の `version` の2行を `0.12.1` にした（ほかの差分なし。`cargo update` は使っていない）。Verify を隔離 worktree で実行（ガードの都合で `$B` を base の SHA の直書きにしただけで内容は同じ）: 末尾の `git diff --quiet -- libsekka/Cargo.lock` より前はすべて通った（終了コード 0。check_libsekka_tag.sh 0、nix build の libsekka に `libsekka.so.0.12.1`・`libsekka.so.0.12`、override と lock どおりの fcitx5-sekka の nix build 成功、`sekka.so` の NEEDED `libsekka.so.0.12`、cargo test 失敗 0（lib 572 passed）・clippy・fmt 通過、`pkg-config --modversion sekka`＝0.12.1、SONAME `libsekka.so.0.12`、ctest 120/120）。末尾の `git diff --quiet -- libsekka/Cargo.lock` は未コミットの worktree なので想定どおり 1（patch がまだコミットされていないため）。実行の後も `Cargo.lock` の HEAD からの差分は `sekka` の1行（numstat 1 1）のままで、cargo は lock を書き換えていない。E2E は走らせていない（project Verify が ship で走らせる）。push・タグ・`gh release` は行っていない。
- 2026-12-04 — orchestrator Verify (isolate gsd-path-task/T001): fail, exit 1; output tail:
  ```
    → 'git+file:///home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/task/T001?dir=libsekka' (2026-12-04)
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/task/T001' is dirty
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/task/T001' is dirty
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.03s
  note: link against the following native artifacts when linking against this static library. The order and any duplication can be significant on some platforms
  
      Finished `release` profile [optimized] target(s) in 0.05s
    Installing pkg-config file
    Installing header file
    Installing static library
    Installing shared library
      Finished `test` profile [unoptimized + debuginfo] target(s) in 0.02s
       Running unittests src/lib.rs (target/debug/build/sekka/2f6ecedd645bccef/out/sekka-2f6ecedd645bccef)
       Running unittests bin/sekka-dict-tool.rs (target/debug/build/sekka/e074cb7700c211a5/out/sekka_dict_tool-e074cb7700c211a5)
       Running tests/realtime_guide.rs (target/debug/build/sekka/45e687aaf2953f63/out/realtime_guide-45e687aaf2953f63)
       Running tests/romaji_debt.rs (target/debug/build/sekka/fd8809831c09fa71/out/romaji_debt-fd8809831c09fa71)
       Running tests/slash_separator.rs (target/debug/build/sekka/df8075cbe7d935c3/out/slash_separator-df8075cbe7d935c3)
       Running tests/uppercase_rescue.rs (target/debug/build/sekka/141d68d6d137565b/out/uppercase_rescue-141d68d6d137565b)
     Doc-tests sekka
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.03s
  ```
- 2026-12-05 — orchestrator: 却下。Verify の失敗は末尾の `git diff --quiet -- libsekka/Cargo.lock` だけで（ほかは exit 0 まで通過、ctest 120/120）、原因は Verify の書き方（`finish` は未コミットの isolate で Verify を走らせるので、HEAD との比較は patch そのものを差分として拾う）。計画の欠陥として Verify を直して再試行する。却下した差分のパス: libsekka/Cargo.toml, libsekka/Cargo.lock（`git diff 5f19082 -- libsekka` の sha256 deca5d096460b806104d1a74caffce8ce5812cd5855febb21da034860bd7adc3）。
- 2026-12-05 — orchestrator: 計画の欠陥の修理。Verify の末尾の `git diff --quiet -- libsekka/Cargo.lock` を、base からの `Cargo.lock` の numstat が `1	1` であることの確認に替えた（同じ意図: cargo が lock を書き換えていない）。AC・files・Intent coverage は変えていない。isolate は retire 済み。pending に戻して再試行する（1回目の redispatch）。
- 2026-12-05 — coder (build_t001, 再試行): primary worktree（gsd-path/M019）で `libsekka/Cargo.toml` の `[package]` の `version` と `libsekka/Cargo.lock` の `sekka` の項の `version` の2行を `0.12.1` にした（ほかの差分なし。`cargo update` は使っていない）。直した Verify をリポジトリの根で実行（ガードの都合で `$B` を `2cfa07c80a9fc1f103e6a27c2896ac39b26893d3` の直書きにしただけで内容は同じ）: 終了コード 0。check_libsekka_tag.sh 0、nix build の libsekka に `libsekka.so.0.12.1`・`libsekka.so.0.12`、override と lock どおりの fcitx5-sekka の nix build 成功、`sekka.so` の NEEDED `libsekka.so.0.12`、cargo test 失敗 0（lib 572 passed）・clippy・fmt 通過、`pkg-config --modversion sekka`＝0.12.1、SONAME `libsekka.so.0.12`、ctest 120/120、末尾の `Cargo.lock` の numstat は `1	1`（cargo は lock を書き換えていない）。E2E は走らせていない（project Verify が ship で走らせる）。push・タグ・`gh release` は行っていない。
- 2026-12-04 — orchestrator Verify (sidecar gsd-path-verify/task-t001-verify): pass, exit 0; output tail:
  ```
      Checking memmap2 v0.9.11
      Checking getrandom v0.4.2
      Checking is-terminal v0.4.17
      Checking regex-automata v0.4.14
      Checking parking_lot v0.11.2
      Checking rayon v1.11.0
      Checking sled v0.34.7
      Checking criterion-plot v0.5.0
      Checking clap v4.6.0
      Checking tempfile v3.27.0
      Checking serde v1.0.228
      Checking serde_json v1.0.149
      Checking regex v1.12.3
      Checking tinytemplate v1.2.1
      Checking sekka v0.12.1 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t001-verify/libsekka)
      Checking half v2.7.1
      Checking ciborium-ll v0.2.2
      Checking ciborium v0.2.2
      Checking criterion v0.5.1
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 2.88s
  ```
