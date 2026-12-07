---
id: T003
title: Fix wave 1 cycle 1 review findings in T001
wave: 2
deps: [T001]
supersedes: [T001]
status: done
agent: build_t003
base: fbe11ce20d645f14791a7e962ce0c7aca2a6efa4
worktree: null
task_branch: null
files:
  - .github/ci/packages.sh
  - fcitx5-sekka/CMakeLists.txt
  - fcitx5-sekka/bin/sekka_version.sh
  - fcitx5-sekka/flake.lock
  - fcitx5-sekka/flake.nix
  - fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in
  - fcitx5-sekka/packaging/build-packages.sh
  - fcitx5-sekka/packaging/nfpm.yaml
  - libsekka/Cargo.lock
  - libsekka/Cargo.toml
  - libsekka/README.en.md
  - libsekka/README.md
  - tools/bump_version.py
  - tools/tests/test_bump_version.py
  - tools/tests/test_package_deps.py
---

# T003 — Fix wave 1 cycle 1 review findings in T001

## Context

Repair task created from the wave 1 cycle 1 review of T001.
The failed criteria and every reviewer observation are recorded verbatim under Review findings.
The source task contracts are unchanged; read them and .project/intent/INTENT.md before editing.

## Approach

- Fix only what the Review findings name, inside the listed files; do not change the source
  tasks' acceptance criteria or interface contracts.
- Re-run the source tasks' Verify commands after the fix and record the result in the Log.

## Interface contract

- None

## Intent coverage

- None

## Acceptance criteria

1. libsekka の版が 0.13.0 になる: `libsekka/Cargo.toml` の `[package]` の `version = "0.13.0"`、`libsekka/Cargo.lock` の `name = "sekka"` の項の `version = "0.13.0"`（`Cargo.lock` の変化はこの1行だけ）。開発環境で `cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib` の後、`pkg-config --modversion sekka` が `0.13.0` を返し、`$SEKKA_PREFIX/lib/libsekka.so.0.13.0` があってその SONAME が `libsekka.so.0.13`。`nix build ./libsekka` の出力にも `lib/libsekka.so.0.13.0` と `lib/libsekka.so.0.13` がある。SONAME を書いている箇所（`libsekka/README.md`・`libsekka/README.en.md` のインストールされるファイルの列挙、`.github/ci/packages.sh` の注記と `ldd` の確認、`fcitx5-sekka/packaging/nfpm.yaml` の注記）がすべて `libsekka.so.0.13` になり、`libsekka.so.0.12` は monorepo（`.planning/`・`specs/`・`.project/` を除く）に残らない。
2. SC1: `libsekka/Cargo.toml` の `version = "0.13.0"`、`Cargo.lock` の `sekka` の項の `version = "0.13.0"` で、`Cargo.lock` の base からの変化はその1行だけ（E1・E2）。cinstall の後 `pkg-config --modversion sekka` が `0.13.0`、`$SEKKA_PREFIX/lib/libsekka.so.0.13.0` の SONAME が `libsekka.so.0.13`。`nix build ./libsekka` の出力に `lib/libsekka.so.0.13.0` と `lib/libsekka.so.0.13`。`libsekka.so.0.12` は `.planning/`・`specs/`・`.project/` 以外に残らない。
3. T001 の Verify の代わり（`supersedes: [T001]`）: T001 の Verify は `libsekka/README.md`・`libsekka/README.en.md` の全体をコマンドの出力と `cmp` し、`f16c486` からの変わったファイルの一覧に T001 のファイルしか許さないので、SC5 で同じ wave の T002 が README と文書を変えた後では必ず落ちる。この task の Verify がその代わりになる: T001 の files のすべて（版のファイル・SONAME の箇所・lock の削除・依存の上限・コマンドとテスト）を同じ形で確かめ、README は除外なしの `libsekka.so.0.12` の grep（SC1）で SONAME の行を見て、変わったファイルの一覧には T002 の files を足して許す。

## Verify

```bash
set -e
if git grep -n -F 'libsekka.so.0.12' -- . ':(exclude).planning' ':(exclude)specs' ':(exclude).project'; then exit 1; fi
(
export LC_ALL=C && test ! -e fcitx5-sekka/flake.lock && grep -qxF 'version = "0.13.0"' libsekka/Cargo.toml && test "$(git diff --numstat f16c48654934f1514258aab4ae57966204fe9eff -- libsekka/Cargo.lock | cut -f1,2)" = "$(printf '1\t1')" && grep -qxF 'project(fcitx5-sekka VERSION 0.13.0 LANGUAGES CXX)' fcitx5-sekka/CMakeLists.txt && grep -qxF '# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.13.0' fcitx5-sekka/CMakeLists.txt && grep -qxF 'pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.13.0)' fcitx5-sekka/CMakeLists.txt && grep -qxF '    libsekka.url = "github:YuSabo90002/libsekka/v0.13.0";' fcitx5-sekka/flake.nix && M=fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in && grep -A1 -F '<releases>' "$M" | grep -qE '^    <release version="0\.13\.0" date="[0-9]{4}-[0-9]{2}-[0-9]{2}"/>$' && test "$(git diff --numstat f16c48654934f1514258aab4ae57966204fe9eff -- fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in | cut -f1,2)" = "$(printf '1\t0')" && D="$(sed -n 's|^    <release version="0\.13\.0" date="\([0-9-]*\)"/>$|\1|p' "$M")" && test -n "$D" && (cd fcitx5-sekka && test "$(sh bin/sekka_version.sh)" = 0.13.0 && sh bin/check_libsekka_tag.sh) && ! git grep -n -F 'libsekka.so.0.12' -- . ':(exclude).planning' ':(exclude)specs' ':(exclude).project' ':(exclude)tools/bump_version.py' ':(exclude)tools/tests/test_bump_version.py' && ! grep -nE 'git (commit|push|tag)|"gh"|gh (pr|release|api)' tools/bump_version.py && T="$(mktemp -d)" && git archive f16c48654934f1514258aab4ae57966204fe9eff libsekka fcitx5-sekka .github/ci/packages.sh | tar -x -C "$T" && python3 tools/bump_version.py --root "$T" libsekka 0.13.0 && python3 tools/bump_version.py --root "$T" fcitx5-sekka 0.13.0 --libsekka 0.13.0 --date "$D" && test ! -e "$T/fcitx5-sekka/flake.lock" && for f in libsekka/Cargo.toml libsekka/Cargo.lock .github/ci/packages.sh fcitx5-sekka/CMakeLists.txt fcitx5-sekka/flake.nix fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in; do cmp "$T/$f" "$f" || exit 1; done && test -z "$(git diff --name-only f16c48654934f1514258aab4ae57966204fe9eff -- . ':(exclude).project' ':(exclude)tools/bump_version.py' ':(exclude)tools/tests/test_bump_version.py' ':(exclude)tools/tests/test_package_deps.py' ':(exclude)libsekka/Cargo.toml' ':(exclude)libsekka/Cargo.lock' ':(exclude)libsekka/README.md' ':(exclude)libsekka/README.en.md' ':(exclude)CLAUDE.md' ':(exclude)PUBLISHING.md' ':(exclude)fcitx5-sekka/README.md' ':(exclude)fcitx5-sekka/README.en.md' ':(exclude)libsekka/.github/release-notes.md' ':(exclude)fcitx5-sekka/.github/release-notes.md' ':(exclude).github/ci/packages.sh' ':(exclude)fcitx5-sekka/CMakeLists.txt' ':(exclude)fcitx5-sekka/flake.nix' ':(exclude)fcitx5-sekka/flake.lock' ':(exclude)fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in' ':(exclude)fcitx5-sekka/packaging/nfpm.yaml' ':(exclude)fcitx5-sekka/packaging/build-packages.sh' ':(exclude)fcitx5-sekka/bin/sekka_version.sh')" && git diff --quiet f16c48654934f1514258aab4ae57966204fe9eff -- libsekka/src fcitx5-sekka/src fcitx5-sekka/test e2e fcitx5-sekka/bin/check_libsekka_tag.sh tools/tests/test_commitlint.py tools/tests/test_fcitx5_sekka_flake.py tools/tests/test_fetch_skkjisyo.py tools/tests/test_libsekka_flake.py tools/tests/test_mirror.py tools/tests/test_public_workflows.py tools/tests/test_readme_install.py && L="$(nix build ./libsekka --no-link --print-out-paths)" && test -e "$L/lib/libsekka.so.0.13.0" && test -e "$L/lib/libsekka.so.0.13" && O="$(nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link --print-out-paths)" && test -n "$O" && test ! -e fcitx5-sekka/flake.lock && nix develop --command bash -c 'export LC_ALL=C CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" && python3 -m pytest -p no:cacheprovider -q tools/tests/test_bump_version.py tools/tests/test_package_deps.py tools/tests/test_fcitx5_sekka_flake.py tools/tests/test_public_workflows.py && (cd libsekka && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib) && test "$(pkg-config --modversion sekka)" = 0.13.0 && readelf -d "$SEKKA_PREFIX/lib/libsekka.so.0.13.0" | grep -qF "Library soname: [libsekka.so.0.13]" && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && SO="$(find "$SEKKA_PREFIX" -path "*/fcitx5/sekka.so" | head -n1)" && test -n "$SO" && readelf -d "$SO" | grep -qF "Shared library: [libsekka.so.0.13]"'
)
```

Heavy: yes

## Review findings

### sc1
Criterion: libsekka の版が 0.13.0 になる: `libsekka/Cargo.toml` の `[package]` の `version = "0.13.0"`、`libsekka/Cargo.lock` の `name = "sekka"` の項の `version = "0.13.0"`（`Cargo.lock` の変化はこの1行だけ）。開発環境で `cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib` の後、`pkg-config --modversion sekka` が `0.13.0` を返し、`$SEKKA_PREFIX/lib/libsekka.so.0.13.0` があってその SONAME が `libsekka.so.0.13`。`nix build ./libsekka` の出力にも `lib/libsekka.so.0.13.0` と `lib/libsekka.so.0.13` がある。SONAME を書いている箇所（`libsekka/README.md`・`libsekka/README.en.md` のインストールされるファイルの列挙、`.github/ci/packages.sh` の注記と `ldd` の確認、`fcitx5-sekka/packaging/nfpm.yaml` の注記）がすべて `libsekka.so.0.13` になり、`libsekka.so.0.12` は monorepo（`.planning/`・`specs/`・`.project/` を除く）に残らない。
- libsekka の版が 0.13.0 になる: `libsekka/Cargo.toml` の `[package]` の `version = "0.13.0"`、`libsekka/Cargo.lock` の `name = "sekka"` の項の `version = "0.13.0"`（`Cargo.lock` の変化はこの1行だけ）。開発環境で `cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib` の後、`pkg-config --modversion sekka` が `0.13.0` を返し、`$SEKKA_PREFIX/lib/libsekka.so.0.13.0` があってその SONAME が `libsekka.so.0.13`。`nix build ./libsekka` の出力にも `lib/libsekka.so.0.13.0` と `lib/libsekka.so.0.13` がある。SONAME を書いている箇所（`libsekka/README.md`・`libsekka/README.en.md` のインストールされるファイルの列挙、`.github/ci/packages.sh` の注記と `ldd` の確認、`fcitx5-sekka/packaging/nfpm.yaml` の注記）がすべて `libsekka.so.0.13` になり、`libsekka.so.0.12` は monorepo（`.planning/`・`specs/`・`.project/` を除く）に残らない。 — found: 版・Cargo.lock の1行・cinstall の SONAME・nix build の出力・4つの SONAME の箇所は満たす（E2 は満たす）が、`libsekka.so.0.12` が `tools/bump_version.py:162` と `tools/tests/test_bump_version.py:120`・`:122`・`:209`・`:218` に残る（E1「`.so.0.12` を残さない」にも反する）。SC1 が明示した除外は `.planning/`・`specs/`・`.project/` だけで、Verify の grep が足した2ファイルの除外には INTENT の訂正が無い。 fix: T001 の fix と同じ。コメントを具体の版を含まない形にし、テストの旧 SONAME を fixture の版から組み立てる。または `$gsd-path-define` で SC1 の検索範囲の訂正をユーザーに諮る。

### t001_ac1
Criterion: SC1: `libsekka/Cargo.toml` の `version = "0.13.0"`、`Cargo.lock` の `sekka` の項の `version = "0.13.0"` で、`Cargo.lock` の base からの変化はその1行だけ（E1・E2）。cinstall の後 `pkg-config --modversion sekka` が `0.13.0`、`$SEKKA_PREFIX/lib/libsekka.so.0.13.0` の SONAME が `libsekka.so.0.13`。`nix build ./libsekka` の出力に `lib/libsekka.so.0.13.0` と `lib/libsekka.so.0.13`。`libsekka.so.0.12` は `.planning/`・`specs/`・`.project/` 以外に残らない。
- SC1: `libsekka/Cargo.toml` の `version = "0.13.0"`、`Cargo.lock` の `sekka` の項の `version = "0.13.0"` で、`Cargo.lock` の base からの変化はその1行だけ（E1・E2）。cinstall の後 `pkg-config --modversion sekka` が `0.13.0`、`$SEKKA_PREFIX/lib/libsekka.so.0.13.0` の SONAME が `libsekka.so.0.13`。`nix build ./libsekka` の出力に `lib/libsekka.so.0.13.0` と `lib/libsekka.so.0.13`。`libsekka.so.0.12` は `.planning/`・`specs/`・`.project/` 以外に残らない。 — found: 版・Cargo.lock・cinstall・SONAME・nix build の部分は満たす（下の T001/AC1 の内訳）が、最後の文が満たされない。`git grep -n -F 'libsekka.so.0.12' 33d5767 -- . ':(exclude).planning' ':(exclude)specs' ':(exclude).project'` が5行を返す: `tools/bump_version.py:162`（コメント `# libsekka.so.0.12 の後ろに数字が続く（.0.120 や .0.12.1）ものは別の名前なので替えない。`）、`tools/tests/test_bump_version.py:120`・`:122`・`:209`・`:218`（期待値の文字列）。task の Verify はこの2ファイルを grep から除いて pass にしたが、その除外は orchestrator の Log（2026-12-07 の却下の記録）での SC1 の読み替えであり、INTENT.md の `## Corrections` に対応する訂正は無い。SC1 と AC1 は除外する範囲を `.planning/`・`specs/`・`.project/` と明示して列挙しており、E1 の裁定も「`.so.0.12` を残さない」。AGENTS.md（Authority order 3）により task の Log は成功基準を狭められないので、この除外は SC1 の文言と整合しない。 fix: (a) `tools/bump_version.py:162` のコメントを具体の版を含まない形（例 `libsekka.so.0.<minor>` の後ろに数字が続くもの）に書き換え、(b) `tools/tests/test_bump_version.py` の期待値の旧 SONAME を固定の文字列で書かず、fixture の木（f16c486 の `libsekka/Cargo.toml` の版）から `libsekka.so.0.<minor>` を組み立てて比べる（例: 旧・新の接尾辞をテストの中で計算する）。そのうえで task の Verify の grep の除外（`tools/bump_version.py`・`tools/tests/test_bump_version.py`）を外しても通ることを確かめる。あるいは、ユーザーが `$gsd-path-define` で SC1 に「版上げのコマンドとそのテストを除く」訂正（`## Corrections` の C1）を足すなら、その訂正の範囲で再レビューする。

## Log

- 2026-12-07 — created by dispatch_driver.py fix-tasks from wave 1 cycle 1
- 2026-12-07 — orchestrator: Verify の先頭に、除外なしの `git grep -F 'libsekka.so.0.12'`（当たれば exit 1）（`.planning/`・`specs/`・`.project/` だけを除く、SC1 の文言どおり）を足した。T001 の Verify の写しは T001 の除外（`tools/bump_version.py`・`tools/tests/test_bump_version.py`）を含むので、それだけでは所見の直しを確かめられないため。直し方はレビューの (a): コメントを版を含まない書き方にし、テストの旧 SONAME は fixture の版から組み立てる。INTENT は変えない。
- 2026-12-07 — orchestrator: Verify の欠陥（plan defect）で却下。T001 の Verify の写しのうち2つが、T002（cdf3fc9）の landing の後の base では必ず落ちる。(1) コマンドの出力との `cmp` に `libsekka/README.md`・`libsekka/README.en.md` があり、T002 が足した段落で違う → `cmp` の一覧から2つを外す（SONAME の行は先頭の除外なしの grep と T002 の Verify が見る）。(2) `f16c486` との変わったファイルの一覧の確認に T002 のファイルが出る → T002 の files（`CLAUDE.md`・`PUBLISHING.md`・`fcitx5-sekka/README.md`・`fcitx5-sekka/README.en.md`・両方の `.github/release-notes.md`）を除外に足す。coder の差分（`tools/bump_version.py`・`tools/tests/test_bump_version.py`）は `/tmp/claude-1000/s/173899930439/scratchpad/t003-work/` に退避（sha256 7273cf24…・da098a24…）。この2つを外せば残りの Verify は exit 0 だったと coder が報告。task を pending に戻して同じ差分で再試行する（1回目の logged redispatch）。
- 2026-12-07 — build_t003: レビューの (a) で直した。`tools/bump_version.py` のコメントを具体の版を含まない書き方（`libsekka.so.0.<minor>`）にし、`tools/tests/test_bump_version.py` に `_base_soname()`（fixture の木の `libsekka/Cargo.toml` の版から旧 SONAME を組み立てる）を足して、旧 SONAME の固定文字列4か所をそれに置き換えた（assert・テストの数は変えていない、コマンドの挙動も同じ）。除外なしの `git grep -F 'libsekka.so.0.12'`（`.planning/`・`specs/`・`.project/` を除く）は何も出さない。Verify は fail（exit 1）: 原因は所見の直しでなく、T001 の Verify の写しが T002（cdf3fc9）の着地と両立しないこと。(1) `cmp "$T/libsekka/README.md" libsekka/README.md` が 142 行目で違う（T002 が README のインストールの段落を書き足したので、f16c486 にコマンドを当てただけの木と一致しない。README.en.md も同じ）。(2) f16c486 からの `git diff --name-only` の空の確認に T002 の `CLAUDE.md`・`PUBLISHING.md`・`fcitx5-sekka/README.md`・`fcitx5-sekka/README.en.md`・`fcitx5-sekka/.github/release-notes.md`・`libsekka/.github/release-notes.md` が出る。どちらも T003 の files の外（または T002 の正当な変更を戻すことになる）なので直せない。この2つの確認だけを除いた Verify の残り（先頭の除外なし grep、nix build 2つ、pytest 89 passed、cinstall・pkg-config 0.13.0・SONAME、ctest 120/120、sekka.so の NEEDED）は exit 0。`nix develop --command python3 -m pytest -p no:cacheprovider tools/tests` は 197 passed。Verify の修正（README の cmp を README の SONAME の行だけに絞る、T002 の files を名前の確認から除く）が要る。
- 2026-12-07 — orchestrator: 再試行は coder の同じ差分（退避した2ファイル、sha256 7273cf24…・da098a24…）を base 390c793 に戻して使う（coder の上の Log はその差分の記録の写し）。
- 2026-12-07 — orchestrator Verify (sidecar gsd-path-verify/task-t003-verify): pass, exit 0; output tail:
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
     Compiling sekka v0.13.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t003-verify/libsekka)
  note: link against the following native artifacts when linking against this static library. The order and any duplication can be significant on some platforms
  
      Finished `release` profile [optimized] target(s) in 3.65s
      Building pkg-config files
      Building header file using cbindgen
    Populating uninstalled header directory
    Installing pkg-config file
    Installing header file
    Installing static library
    Installing shared library
  ```
- 2026-12-07 — orchestrator regression Verify of T001 (sidecar gsd-path-verify/task-t003-verify): fail, exit 1; output tail:
  ```
  libsekka/Cargo.toml
  libsekka/Cargo.lock
  libsekka/README.md
  libsekka/README.en.md
  .github/ci/packages.sh
  fcitx5-sekka/packaging/nfpm.yaml
  fcitx5-sekka/CMakeLists.txt
  fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in
  fcitx5-sekka/flake.nix
  fcitx5-sekka/flake.lock
  /tmp/tmp.HckOVLqlH3/libsekka/README.md libsekka/README.md differ: char 8034, line 142
  ```
- 2026-12-07 — orchestrator regression Verify of T002 (sidecar gsd-path-verify/task-t003-verify): pass, exit 0; output tail:
  ```
  sekka-fcitx5 開発環境
    Rust:   rustc 1.100.1 (20ddd0171 2026-11-25)
    CMake:  cmake version 4.1.2
    fcitx5: 5.1.16
  
  ビルド手順:
    cd libsekka && cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib
    cd fcitx5-sekka && cmake -S . -B build -DENABLE_TEST=ON && cmake --build build
  ........................................................................ [ 92%]
  ......                                                                   [100%]
  78 passed in 0.13s
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t003-verify' is dirty
  ```
- 2026-12-07 — orchestrator: T003 の own Verify は pass（exit 0）だが、T001 の Verify の regression が exit 1 で landing を止めた（`libsekka/README.md` の `cmp` が line 142 で違う）。T001 の Verify は README 全体をコマンドの出力と比べるので、同じ wave で後に landing した T002（SC5 の README の段落）の後では必ず落ちる。landed の T001 の task file は変えられない（build-recovery）ので、plan の build-repair で T003 に `supersedes: [T001]` を足し、T003 の Verify を T001 の Verify の代わりにする。差分は `/tmp/claude-1000/s/173899930439/scratchpad/t003-work/` に退避し、primary は戻して pending にした。
- 2026-12-07 — orchestrator: build-repair の承認（dd28699）の後、base fbe11ce に退避した coder の同じ差分（sha256 7273cf24…・da098a24…）を戻して再び finish する。
- 2026-12-07 — orchestrator Verify (sidecar gsd-path-verify/task-t003-verify): pass, exit 0; output tail:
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
     Compiling sekka v0.13.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t003-verify/libsekka)
  note: link against the following native artifacts when linking against this static library. The order and any duplication can be significant on some platforms
  
      Finished `release` profile [optimized] target(s) in 3.67s
      Building pkg-config files
      Building header file using cbindgen
    Populating uninstalled header directory
    Installing pkg-config file
    Installing header file
    Installing static library
    Installing shared library
  ```
- 2026-12-07 — orchestrator regression Verify of T002 (sidecar gsd-path-verify/task-t003-verify): pass, exit 0; output tail:
  ```
  sekka-fcitx5 開発環境
    Rust:   rustc 1.100.1 (20ddd0171 2026-11-25)
    CMake:  cmake version 4.1.2
    fcitx5: 5.1.16
  
  ビルド手順:
    cd libsekka && cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib
    cd fcitx5-sekka && cmake -S . -B build -DENABLE_TEST=ON && cmake --build build
  ........................................................................ [ 92%]
  ......                                                                   [100%]
  78 passed in 0.13s
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t003-verify' is dirty
  ```
- 2026-12-07 — orchestrator regression Verify of T001 retired: superseded by T003
