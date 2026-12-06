---
id: T001
title: fcitx5-sekka の版を 0.12.1 にし、flake.lock を公開 libsekka v0.12.1 で作り直す
wave: 1
deps: []
status: done
agent: build_t001
base: e562dcc3893c9fd75b39f5100f2d309018633be0
worktree: null
task_branch: null
files:
  - fcitx5-sekka/CMakeLists.txt
  - fcitx5-sekka/flake.nix
  - fcitx5-sekka/flake.lock
  - fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in
---

# T001 — fcitx5-sekka の版を 0.12.1 にし、flake.lock を公開 libsekka v0.12.1 で作り直す

## Context

M019 で libsekka を 0.12.1 にし、ユーザーが公開 libsekka `v0.12.1`（`0fa5c3a97b3ad67dbfa9149e98476af2839e600a`、tree はモノレポ `d183493:libsekka` と同一、M018 のロック待ちの修正を含む）を手作業で公開した。fcitx5-sekka は 0.12.0 のままで、`fcitx5-sekka/flake.lock` は libsekka `v0.12.0`（`e6c8133`、修正なし）を固定している。ユーザーの裁定「1. (a) 2. (a) 3. (a) 4. (a) 5. (a) 6. (a)」（2026-12-06）: fcitx5-sekka を 0.12.1 にし、下限も `sekka>=0.12.1` に上げ、`flake.lock` はこの task の中で `nix flake lock` で作り直し、metainfo の日付は land した日。README・release-notes・`PUBLISHING.md` は変えない。DOCS-AUDIT #42〜#44（libsekka の README と Release 本文の「同じ版の fcitx5-sekka」）は、この版上げと merge の後の公開で真にする（fix-code）。

今の行（`d183493`）:

- `fcitx5-sekka/CMakeLists.txt:2` `project(fcitx5-sekka VERSION 0.12.0 LANGUAGES CXX)`、`:28` `# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.12.0`（`fcitx5-sekka/bin/sekka_version.sh` と `fcitx5-sekka/bin/check_libsekka_tag.sh` が読み、`fcitx5-sekka/packaging/build-packages.sh` が nFPM の依存 `libsekka >= <版>` にする）、`:29` `pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.12.0)`。
- `fcitx5-sekka/flake.nix:7` `    libsekka.url = "github:YuSabo90002/libsekka/v0.12.0";`。
- `fcitx5-sekka/flake.lock` の `nodes.libsekka`: `locked.rev` `e6c8133798c71025a2e0ff1ea0a75669593b1a2d`、`original.ref` `v0.12.0`。root の入力は `libsekka` と `nixpkgs`（`["libsekka","nixpkgs"]` の follows）。`fenix`・`nixpkgs` などの節は libsekka の lock に従う。
- metainfo `fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in:16` `  <releases>`、`:17` `    <release version="0.12.0" date="2026-12-04"/>`、`:30` `    <release version="0.1.0" date="2026-09-26"/>`。
- inspect が作業用のコピーで同じ変更を試し、`nix flake lock` の変化は libsekka の節の4行（`lastModified`・`narHash`・`rev`・`ref`）だけ、`check_libsekka_tag.sh` は 0、lock のとおりの `nix build` は `fcitx5-sekka-0.12.1` を作った（evidence-codebase.md）。

M017（版 0.12.0）の T001 と M018 の T002（lock の作成）が同じ形。

## Approach

- 版の数字だけを書き換える。行の形・ほかの行は変えない。`CMakeLists.txt` のリンクの仕方（`PkgConfig::SEKKA`）、`fcitx5-sekka/src/`・`fcitx5-sekka/test/`・`fcitx5-sekka/bin/`・`fcitx5-sekka/packaging/`・README・`fcitx5-sekka/.github/release-notes.md`・`PUBLISHING.md`・`libsekka/` は触らない（INTENT N2・Scope: out）。
- metainfo は `<releases>` の直後に `    <release version="0.12.1" date="YYYY-MM-DD"/>` を1行足す（4つの空白の字下げ）。日付はこの task を land する日（作業した日）。既存の `<release>` 行は1文字も変えない（E2）。
- `flake.nix` のタグを `v0.12.1` にした後、リポジトリの根で `nix flake lock ./fcitx5-sekka` を実行して lock を作り直す（手で書かない）。lock の変化が libsekka の節だけであることを確かめる（E4）。`nix flake update` は使わない（ほかの節が動く）。
- テストの期待値・`check_libsekka_tag.sh` の確認を緩めない。xfail・skip を足さない（N2）。
- E2E を走らせる場合は `e2e/conftest.py` の隔離ハーネスだけで行う（N3）。
- 公開リポジトリへの push・タグ、`gh release` の操作、origin の `mirror/*` の push、`tools/mirror.sh --push` はしない。Cachix のトークンの値はどこにも書かない（N1）。
- `readelf` は `LC_ALL=C` を付ける。スクリプトはガードの都合で `./bin/...` で呼ぶ。自分で Verify を流すとき、ガードが git の引数の `$B` を拒むなら base の SHA を直に書く。

## Interface contract

- None

## Intent coverage

- SC1
- SC2
- SC3
- SC4

## Acceptance criteria

1. SC1: `fcitx5-sekka/CMakeLists.txt` に `project(fcitx5-sekka VERSION 0.12.1 LANGUAGES CXX)`・`# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.12.1`・`pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.12.1)`、`fcitx5-sekka/flake.nix` に `    libsekka.url = "github:YuSabo90002/libsekka/v0.12.1";` がある（E1）。`fcitx5-sekka` の根で `./bin/sekka_version.sh` が `0.12.1`、`./bin/check_libsekka_tag.sh` が終了コード 0。metainfo の `<releases>` の次の行が `    <release version="0.12.1" date="YYYY-MM-DD"/>`、0.12.0〜0.1.0 の行は変わらず、metainfo の base からの変化は1行の追加だけ（E2）。
2. SC2: `fcitx5-sekka/flake.lock` の `nodes.libsekka.original.ref` が `v0.12.1`、`nodes.libsekka.locked.rev` が `0fa5c3a97b3ad67dbfa9149e98476af2839e600a`（E3）。base の lock と比べて、`nodes.libsekka` の `locked.lastModified`・`locked.narHash`・`locked.rev`・`original.ref` 以外（ほかの節・root・version）は同じ（E4）。lock のとおりの `nix build ./fcitx5-sekka --no-link` が成功し、その出力の閉包に `libsekka-0.12.1` があり、`lib/fcitx5/sekka.so` の `NEEDED` に `libsekka.so.0.12` がある。
3. SC3: 開発環境で 0.12.1 の libsekka を cinstall した後（`pkg-config --modversion sekka` が `0.12.1`）、fcitx5-sekka の cmake・ビルド・install・ctest が通り、install した `sekka.so` の `NEEDED` に `libsekka.so.0.12` がある。`nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link` も成功する。
4. SC4: base（`d183493`）からの差分（`.project/` を除く）は `files` の4ファイルだけ。`libsekka/`・`fcitx5-sekka/src/`・`fcitx5-sekka/test/` は変わらない。project Verify は ship で走る。

## Verify

```bash
export LC_ALL=C && B=d183493f727b272691882cd4575551a8cc6feb29 && grep -qxF 'project(fcitx5-sekka VERSION 0.12.1 LANGUAGES CXX)' fcitx5-sekka/CMakeLists.txt && grep -qxF '# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.12.1' fcitx5-sekka/CMakeLists.txt && grep -qxF 'pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.12.1)' fcitx5-sekka/CMakeLists.txt && grep -qxF '    libsekka.url = "github:YuSabo90002/libsekka/v0.12.1";' fcitx5-sekka/flake.nix && (cd fcitx5-sekka && test "$(./bin/sekka_version.sh)" = 0.12.1 && ./bin/check_libsekka_tag.sh) && M=fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in && grep -A1 -F '<releases>' "$M" | grep -qE '^    <release version="0\.12\.1" date="[0-9]{4}-[0-9]{2}-[0-9]{2}"/>$' && grep -qxF '    <release version="0.12.0" date="2026-12-04"/>' "$M" && grep -qxF '    <release version="0.1.0" date="2026-09-26"/>' "$M" && test "$(git diff --numstat "$B" -- "$M" | cut -f1,2)" = "$(printf '1\t0')" && python3 - fcitx5-sekka/flake.lock "$B" <<'EOF' && test -z "$(git diff --name-only "$B" -- . ':(exclude).project' ':(exclude)fcitx5-sekka/CMakeLists.txt' ':(exclude)fcitx5-sekka/flake.nix' ':(exclude)fcitx5-sekka/flake.lock' ':(exclude)fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in')" && git diff --quiet "$B" -- libsekka fcitx5-sekka/src fcitx5-sekka/test && F="$(nix build ./fcitx5-sekka --no-link --print-out-paths)" && nix path-info -r "$F" | grep -q -- '-libsekka-0\.12\.1$' && O="$(nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link --print-out-paths)" && test -n "$O" && export F && nix develop --command bash -c 'export LC_ALL=C CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" && readelf -d "$F/lib/fcitx5/sekka.so" | grep -qF "Shared library: [libsekka.so.0.12]" && (cd libsekka && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib) && test "$(pkg-config --modversion sekka)" = 0.12.1 && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && SO="$(find "$SEKKA_PREFIX" -path "*/fcitx5/sekka.so" | head -n1)" && test -n "$SO" && readelf -d "$SO" | grep -qF "Shared library: [libsekka.so.0.12]"'
import copy, json, subprocess, sys
new = json.load(open(sys.argv[1], encoding="utf-8"))
old = json.loads(subprocess.check_output(["git", "show", sys.argv[2] + ":fcitx5-sekka/flake.lock"]))
n = new["nodes"]["libsekka"]
assert n["original"]["ref"] == "v0.12.1", n["original"]
assert n["locked"]["rev"] == "0fa5c3a97b3ad67dbfa9149e98476af2839e600a", n["locked"]
a, b = copy.deepcopy(new), copy.deepcopy(old)
for d in (a, b):
    lib = d["nodes"]["libsekka"]
    for k in ("lastModified", "narHash", "rev"):
        lib["locked"].pop(k, None)
    lib["original"].pop("ref", None)
assert a == b, "flake.lock changed outside the libsekka node's lastModified/narHash/rev/ref"
EOF
```
<!-- `git diff <base> -- …` は base と作業ツリーを比べるので、patch が未コミットの isolate でもコミット済みでも同じに働く（HEAD との比較は使わない）。lock の比較は python が `git show <base>:fcitx5-sekka/flake.lock` を読んで行う。heredoc の行の `&&` で、python の失敗も連鎖を止める。lock のとおりの nix build は公開 libsekka v0.12.1 を GitHub から取る。E2E は project Verify が ship で走らせる。 -->

Heavy: yes

## Log

- 2026-12-06 — created by orchestrator (quick lane)
- 2026-12-06 — build_t001: CMakeLists.txt の版・GITHUB_ACTION_BUILD_SEKKA_VERSION・下限を 0.12.1、flake.nix のタグを v0.12.1 にし、metainfo の `<releases>` の直後に `    <release version="0.12.1" date="2026-12-06"/>` を1行足した。リポジトリの根で `nix flake lock ./fcitx5-sekka` を実行し、lock の変化は libsekka の節の4行（lastModified・narHash・rev=0fa5c3a97b3ad67dbfa9149e98476af2839e600a・ref=v0.12.1）だけ。Verify（ガードのため `$B`・`$M` の git 引数を base の SHA・metainfo のパスに直に書き換えて実行）: exit 0（lock のとおりの nix build で fcitx5-sekka-0.12.1・閉包に libsekka-0.12.1、override-input の build 成功、cinstall 後 pkg-config 0.12.1、ctest 120/120 passed、install した sekka.so の NEEDED に libsekka.so.0.12）。push・タグ・gh release はしていない。
- 2026-12-06 — orchestrator Verify (sidecar gsd-path-verify/task-t001-verify): pass, exit 0; output tail:
  ```
     Compiling syn v3.0.6
     Compiling syn v2.0.117
     Compiling fs2 v0.4.3
     Compiling memmap2 v0.9.11
     Compiling parking_lot v0.11.2
     Compiling sled v0.34.7
     Compiling serde_derive v1.0.228
     Compiling multiversion-macros v0.9.0
     Compiling multiversion v0.9.0
     Compiling sekka v0.12.1 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t001-verify/libsekka)
  note: link against the following native artifacts when linking against this static library. The order and any duplication can be significant on some platforms
  
      Finished `release` profile [optimized] target(s) in 3.75s
      Building pkg-config files
      Building header file using cbindgen
    Populating uninstalled header directory
    Installing pkg-config file
    Installing header file
    Installing static library
    Installing shared library
  ```
