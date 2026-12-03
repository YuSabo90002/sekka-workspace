---
id: T001
title: 公開 libsekka のツリーに flake を足し、fenix の 1.100.1 と cargo-c で libsekka のパッケージを出す
wave: 1
deps: []
status: done
agent: build_t001
base: ed78eaf52a7f26973b10564fbcd9fe14619e86df
worktree: null
task_branch: null
files:
  - libsekka/flake.nix
  - libsekka/flake.lock
  - tools/tests/test_libsekka_flake.py
---

# T001 — 公開 libsekka のツリーに flake を足し、fenix の 1.100.1 と cargo-c で libsekka のパッケージを出す

## Context

M016 はリリースのときにバイナリを公開する仕組みを作る。最初の一歩として、公開サブツリー `libsekka/` に `flake.nix`・`flake.lock` を置き、`packages.x86_64-linux.default` が libsekka（C ABI の共有ライブラリ・pkg-config・ヘッダ・`sekka-dict-tool`）を出すようにする（INTENT SC1）。SYNTHESIS の決定: Rust はモノレポと同じ 1.100.1 を fenix の `toolchainOf { channel = "1.100.1"; sha256 = …; }` で作り `pkgs.makeRustPlatform { cargo = toolchain; rustc = toolchain; }` に渡す（nixpkgs の rustc は 1.100.0 なので使わない）。nixpkgs は `github:NixOS/nixpkgs/nixos-26.11`（fcitx5 5.1.23 を持ち、fcitx5-sekka の flake がこれを follows する）。derivation は nixpkgs の `rav1e` と同じ形（`buildRustPackage` + `nativeBuildInputs = [ cargo-c ]` + `postBuild` の `cargo cbuild` + `postInstall` の `cargo cinstall`）。この組み合わせ（fenix + makeRustPlatform + cargo-c）と、`buildRustPackage` の既定の checkPhase（`cargo test`、625 件・sled）が sandbox で通るかは「動くはず」止まり（confidence medium）で、wave 1 で燃やす前提である。

## Approach

- 置き場所は `libsekka/` の中で閉じる。モノレポ根の `rust-toolchain.toml` や `../` を参照しない（公開ミラーはサブツリーだけを出すので、`../` を読むとモノレポでは通り公開側で壊れる。evidence-pitfalls）。channel の文字列 `1.100.1` は `libsekka/flake.nix` に書き、モノレポ根の `rust-toolchain.toml` の `channel` との一致を `tools/tests/test_libsekka_flake.py` で検査して二重管理を抑える。
- inputs は `nixpkgs`（`github:NixOS/nixpkgs/nixos-26.11`）と `fenix`（`inputs.nixpkgs.follows = "nixpkgs"`）の2つ。入力の名前 `nixpkgs` は fcitx5-sekka の flake（T002）が `follows = "libsekka/nixpkgs"` で、E2E（T004）が `--inputs-from ./libsekka nixpkgs#…` で使うので変えない。
- 版は `(lib.importTOML ./Cargo.toml).package.version` で読み、`flake.nix` に `0.11.0` を書かない（E1）。依存は `cargoLock.lockFile = ./Cargo.lock`（`cargoHash` を持たない。git 依存は無い）。
- `postBuild` で `cargo cbuild --release --frozen --prefix=$out --libdir=lib --target <host の rustcTarget>`、`postInstall` で同じ引数の `cargo cinstall`。`--libdir=lib` を明示し、出力に `lib64` を作らない。既定の installPhase を残して `bin/sekka-dict-tool` も同じ `$out` に入れる。
- checkPhase（既定の `cargo test`）は有効のまま通す（`doCheck = false`・`checkFlags` の skip・テストの変更で通さない: INTENT N5）。sandbox でしか落ちないテストがあれば、テスト名と原因を Log に書いて `NEEDS-ORCHESTRATOR` で止める。
- `libsekka/src/`・`Cargo.toml`・`Cargo.lock`・C ABI は変えない（SC8）。flake の中の Nix のコメントは英語（公開サブツリー）。
- `libsekka/flake.lock` は `nix flake lock ./libsekka`（またはビルド時に書かれたもの）をコミットする。nixpkgs の `original.ref` は `nixos-26.11`。
- `nix build` の検証は根から `./libsekka`（git+file。追跡ファイルだけが store に入る）で行う。`path:./libsekka` は無視されている `libsekka/target`（11GB）までコピーするので使わない（INTENT C6、evidence-pitfalls）。git+file では `git add` していない `flake.nix` は見えないので、手元で試すときは先に `git add` する。`result` の symlink を作らないよう `--no-link` を付ける。
- `tools/tests/test_libsekka_flake.py` は静的な検査だけ（nix を呼ばない。ルート CI の tools-tests は Nix を持たない）。日本語の docstring・コメントで書く（`e2e/`・`tools/tests` の慣習）。検査: channel の一致、`flake.nix` に版の文字列が無く `importTOML ./Cargo.toml` を使うこと、`../` を含まないこと、`flake.lock` の nixpkgs が `nixos-26.11` を指すこと。

## Interface contract

- `libsekka/flake.nix`: inputs `nixpkgs`（`github:NixOS/nixpkgs/nixos-26.11`）と `fenix`（`inputs.nixpkgs.follows = "nixpkgs"`）。出力 `packages.x86_64-linux.default` は libsekka の derivation で、`$out/lib/libsekka.so.0.11`（SONAME `libsekka.so.0.11`）・`$out/lib/pkgconfig/sekka.pc`（Version 0.11.0）・`$out/include/sekka/sekka.h`・`$out/bin/sekka-dict-tool` を持ち、`$out/lib64` を持たない。`libsekka/flake.lock` はコミットする。

## Intent coverage

- SC1

## Acceptance criteria

1. SC1: `libsekka/flake.nix` と `libsekka/flake.lock` が git で追跡され、モノレポの根で `nix build ./libsekka --no-link --print-out-paths` が通る。出力に `lib/libsekka.so.0.11`（`readelf -d` の SONAME が `libsekka.so.0.11`）・`lib/pkgconfig/sekka.pc`（`pkg-config --modversion sekka` が `0.11.0`）・`include/sekka/sekka.h`・実行可能な `bin/sekka-dict-tool` があり、`lib64` は無い。
2. E1（criterion SC1）: 版はちょうど 0.11.0 で `Cargo.toml` から取る。`libsekka/flake.nix` に `0.11.0` の文字列は無い。SONAME は `libsekka.so.0.11`。
3. `libsekka/flake.nix` の Rust の channel はモノレポ根の `rust-toolchain.toml` の `channel`（`1.100.1`）と同じで、`tools/tests/test_libsekka_flake.py` がその一致・版の非重複・`../` の不在・`flake.lock` の nixpkgs（`nixos-26.11`）を検査して通る。
4. サブツリーだけを取り出したツリー（`git archive HEAD libsekka` を展開したもの）で `nix build "path:<展開先>/libsekka"` が通る（公開ミラーで壊れない）。
5. `buildRustPackage` の checkPhase（`cargo test`）は無効化も skip もされずに sandbox で通る（N5）。`libsekka/src/`・`Cargo.toml`・`Cargo.lock` は変わらない。

## Verify

```bash
git add -- libsekka/flake.nix libsekka/flake.lock tools/tests/test_libsekka_flake.py && git ls-files --error-unmatch libsekka/flake.nix libsekka/flake.lock >/dev/null && ! grep -qF '0.11.0' libsekka/flake.nix && git diff --quiet e186de3 -- libsekka/src libsekka/Cargo.toml libsekka/Cargo.lock && nix develop --command bash -c 'set -euo pipefail; export LC_ALL=C; out=$(nix build ./libsekka --no-link --print-out-paths); test -e "$out/lib/libsekka.so.0.11"; readelf -d "$out/lib/libsekka.so.0.11" | grep -qF "Library soname: [libsekka.so.0.11]"; test "$(PKG_CONFIG_PATH="$out/lib/pkgconfig" pkg-config --modversion sekka)" = 0.11.0; test -f "$out/include/sekka/sekka.h"; test -x "$out/bin/sekka-dict-tool"; test ! -e "$out/lib64"; T=$(mktemp -d); git ls-files -z -- libsekka | tar --null -T - -cf - | tar -x -C "$T"; nix build "path:$T/libsekka" --no-link; rm -rf "$T"; test -f tools/tests/test_libsekka_flake.py; python3 -m pytest -p no:cacheprovider tools/tests'
```
<!-- 2026-12-03 orchestrator の plan-defect 修理: 初回の finish は Verify を land 前の未コミットの isolate で走らせるので、`git archive HEAD` は新しいファイルを含まず落ちた（T001 の orchestrator Verify、exit 1）。冒頭で files の新しいファイルを index に載せ（コミット後は何もしない）、サブツリーの取り出しを `git archive HEAD` から index（`git ls-files`）に替えた。git+file の `./libsekka`・`./fcitx5-sekka` も index のファイルを見る。 -->
<!-- 隔離の再実行（base＋この task の patch をコミットした状態）で走る前提。git+file の `./libsekka` と `git archive HEAD` はコミット済みのファイルしか見ない。初回の nix build は fenix の toolchain と crate の取得でネットワークを使う。 -->

Heavy: yes

## Log

- 2026-12-03 — created by planner
- 2026-12-03 — build_t001: 実装。`libsekka/flake.nix`（inputs: nixpkgs `github:NixOS/nixpkgs/nixos-26.11`・fenix（`inputs.nixpkgs.follows = "nixpkgs"`）。`toolchainOf { channel = "1.100.1"; sha256 = モノレポの fromToolchainFile と同じ manifest のハッシュ; }.minimalToolchain` を `makeRustPlatform` に渡し、rav1e 型の `buildRustPackage` + `nativeBuildInputs = [ cargo-c ]` + `postBuild` の `cargo cbuild` / `postInstall` の `cargo cinstall`（`--release --frozen --prefix=$out --libdir=lib --target x86_64-unknown-linux-gnu`）。版は `lib.importTOML ./Cargo.toml`、依存は `cargoLock.lockFile = ./Cargo.lock`、`src = lib.cleanSource ./.`）、`libsekka/flake.lock`（`nix flake lock ./libsekka`、nixpkgs ddb397f・original.ref nixos-26.11、fenix 188b3e7）、`tools/tests/test_libsekka_flake.py`（静的検査5件: channel 一致・版の非重複と importTOML・`../` 不在・inputs・flake.lock の nixos-26.11）。新しい3ファイルは git+file で見えるよう `git add` した（ほかは add していない）。
- 2026-12-03 — build_t001: wave 1 の前提の結果。(1) fenix 1.100.1 + makeRustPlatform + nixpkgs の cargo-c: 動いた（cbuild/cinstall が header・pc・static/shared を install）。(2) lib と lib64: 出力は `lib/` だけで `lib64` は無い。中身は `bin/sekka-dict-tool`・`include/sekka/sekka.h`・`lib/libsekka.{a,so,so.0.11,so.0.11.0}`・`lib/pkgconfig/sekka.pc`（Version 0.11.0、libdir=${prefix}/lib）。SONAME `libsekka.so.0.11`。(3) sandbox での cargo test: 既定の checkPhase（cargoCheckHook、`--profile release --offline`）が有効のまま通った。568+21+14+3+18+1 = 625 passed・0 failed・1 ignored（既存の `user_dict.rs:1494` の計時用 `#[ignore]`）。skip・doCheck=false・テスト変更なし。store path /nix/store/s21i0lh4ylpq1304wn5mgl8hbjf88wh3-libsekka-0.11.0。
- 2026-12-03 — build_t001: Verify を worktree の根で実行し exit 0（tools/tests 65 passed）。ただしコミットできないので、`git archive HEAD libsekka` の段だけ index の内容（`git ls-files -z libsekka | tar`）に置き換えて走らせた。index の libsekka はコミット後の HEAD の libsekka と同じ内容になる。コミット後の隔離の再実行で原文どおりに確かめること。`libsekka/src`・`Cargo.toml`・`Cargo.lock` は e186de3 から変わらない。
- 2026-12-03 — orchestrator Verify (isolate gsd-path-task/T001): fail, exit 1; output tail:
  ```
  sekka-fcitx5 開発環境
    Rust:   rustc 1.100.1 (20ddd0171 2026-11-25)
    CMake:  cmake version 4.1.2
    fcitx5: 5.1.16
  
  ビルド手順:
    cd libsekka && cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib
    cd fcitx5-sekka && cmake -S . -B build -DENABLE_TEST=ON && cmake --build build
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/task/T001' is dirty
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/task/T001' is dirty
  error: path '/nix/store/yaskc1f4nwmnl5llwhms8kjnmqqhsfla-source/flake.nix' does not exist
  ```
- 2026-12-03 — orchestrator: 1回目の試行を退ける（Verify の `git archive HEAD` が未コミットの isolate で新しいファイルを含まない plan defect。product の誤りではない）。退けた差分のパス: libsekka/flake.lock・libsekka/flake.nix・tools/tests/test_libsekka_flake.py（staged＋unstaged の diff の sha256 02a8cbfa84e42fc2b5830acf30273069642980cb9610a78d5a0b12d1a1b9945a）。Verify を修理して再試行する。1回目の3ファイルは再試行の coder に渡す。
- 2026-12-03 — build_t001（2回目の試行）: 1回目の3ファイル（libsekka/flake.nix・libsekka/flake.lock・tools/tests/test_libsekka_flake.py）の中身を契約（inputs・channel 1.100.1・importTOML・cargoLock・`--libdir=lib`・既定の checkPhase・`../` 不在・英語コメント／日本語 docstring）と照らして確かめ、変更なしで worktree の同じパスに置いた。修理後の Verify（冒頭の `git add -- …` を含む）を worktree の根で原文どおり実行し exit 0。nix build ./libsekka と index から取り出したサブツリーの `path:` ビルドが通り、tools/tests は 65 passed（うち test_libsekka_flake.py 5件）。`libsekka/src`・`Cargo.toml`・`Cargo.lock` は e186de3 から変わらない。commit はしていない。
- 2026-12-03 — orchestrator Verify (isolate gsd-path-task/T001): pass, exit 0; output tail:
  ```
    Rust:   rustc 1.100.1 (20ddd0171 2026-11-25)
    CMake:  cmake version 4.1.2
    fcitx5: 5.1.16
  
  ビルド手順:
    cd libsekka && cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib
    cd fcitx5-sekka && cmake -S . -B build -DENABLE_TEST=ON && cmake --build build
  ============================= test session starts ==============================
  platform linux -- Python 3.13.12, pytest-9.0.2, pluggy-1.6.0
  rootdir: /home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/task/T001
  collected 65 items
  
  tools/tests/test_commitlint.py ......................................... [ 63%]
  ...                                                                      [ 67%]
  tools/tests/test_libsekka_flake.py .....                                 [ 75%]
  tools/tests/test_mirror.py ................                              [100%]
  
  ============================== 65 passed in 0.74s ==============================
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/task/T001' is dirty
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/task/T001' is dirty
  ```
