---
id: T007
title: FetchSkkJisyo.cmake の SHA256 の set に CACHE STRING を足し、SEKKA_BUILD_DICT での辞書の取得を直す
wave: 3
deps: []
status: pending
agent: null
base: null
worktree: null
task_branch: null
files:
  - fcitx5-sekka/cmake/FetchSkkJisyo.cmake
  - tools/tests/test_fetch_skkjisyo.py
---

# T007 — FetchSkkJisyo.cmake の SHA256 の set に CACHE STRING を足し、SEKKA_BUILD_DICT での辞書の取得を直す

## Context

T003 の coder が見つけた既存の不具合（M016 より前からある）。`fcitx5-sekka/cmake/FetchSkkJisyo.cmake:32-33` は

```cmake
set(SEKKA_SKKJISYO_SHA256 "c791f578d1b4040fce282db29bc22b2cc7ea46f83e269fab2e0fa779e2967e40"
    "Expected SHA256 of SKK-JISYO.L (measured at the commit above; confirmed 2026-09-23)")
```

で、隣の `SEKKA_SKKJISYO_COMMIT`・`SEKKA_SKKJISYO_URL_BASE`・`SEKKA_SKKJISYO_SOURCE` と違って `CACHE STRING` が無い。CMake の `set(<var> <value>...)` は2つ目の引数を説明でなく値として受け取り、変数は「ハッシュ;説明文」のリストになる。そのため `file(DOWNLOAD ... EXPECTED_HASH "SHA256=${SEKKA_SKKJISYO_SHA256}")` の期待値が壊れ、`fcitx5-sekka/README.md` の「マスター辞書」の節が案内する `-DSEKKA_BUILD_DICT=ON`（`SEKKA_SKKJISYO_SOURCE` を指定しない既定の取得）は必ずハッシュ不一致で失敗する。また `-DSEKKA_SKKJISYO_SHA256=…` をコマンドラインで渡しても、通常の変数の `set()` がキャッシュの値を隠すので効かない。

M016 の flake（T002）と deb/rpm（T003）は辞書を自分で取って検証し `-DSEKKA_SKKJISYO_SOURCE` で渡すので影響を受けないが、T006 が README にソースからのビルドを案内するので、その経路が壊れたまま公開しない。ユーザーの裁定「2. (a)」（2026-12-04、build recovery）: M016 で直す。

## Approach

- `fcitx5-sekka/cmake/FetchSkkJisyo.cmake` の `SEKKA_SKKJISYO_SHA256` の `set()` に `CACHE STRING` を足し、ほかの3つの変数と同じ形にする（値と説明文は変えない）。ほかの行は変えない。EXPECTED_HASH の検証を緩めたり外したりしない（ファイル冒頭のコメントの禁止事項）。公開サブツリーのコメントは英語。
- 回帰テスト `tools/tests/test_fetch_skkjisyo.py`（憲章 II: バグ修正には回帰テスト）を足す。ネットワークを使わずに、`file(DOWNLOAD)` に渡る期待値がちょうど64桁の16進のハッシュ1つになることを確かめる。例: 一時ディレクトリに `<commit>/SKK-JISYO.L` として小さな偽のファイルを置き、`cmake -P` か最小の `CMakeLists.txt` の configure で `include(FetchSkkJisyo)` を呼び、`-DSEKKA_SKKJISYO_URL_BASE=file://<一時ディレクトリ>`・`-DSEKKA_SKKJISYO_SHA256=<偽のファイルの sha256>` を渡して取得が成功すること（直す前は通常の変数が `-D` を隠し、説明文まで期待値に混ざるので失敗する）、および既定の値（`-D` 無し）を読んだときの `SEKKA_SKKJISYO_SHA256` がちょうど `c791f578…7e40` であること。テストは T003 の `fcitx5-sekka/packaging/build-packages.sh` が同じファイルから固定値を読む書き方を壊さないことも確かめる（その正規表現で今もコミットと SHA256 が取れる）。
- E2E・`fcitx5-sekka/src/`・`libsekka/`・ほかの CMake の行・README は変えない（README の「マスター辞書」の節は直した後の挙動と既に一致する）。

## Interface contract

- None

## Intent coverage

- None

## Acceptance criteria

1. `fcitx5-sekka/cmake/FetchSkkJisyo.cmake` の `SEKKA_SKKJISYO_SHA256` が `CACHE STRING` 付きの `set()` で、値は `c791f578d1b4040fce282db29bc22b2cc7ea46f83e269fab2e0fa779e2967e40` のまま。差分はこの `set()` だけ。
2. `tools/tests/test_fetch_skkjisyo.py` が、ネットワークを使わずに、`file://` の偽の取得元と `-DSEKKA_SKKJISYO_SHA256` の上書きで `include(FetchSkkJisyo)` の取得が成功すること、既定の期待値がちょうど64桁の16進1つであることを確かめ、直す前のファイルでは失敗する（回帰テスト）。
3. T003 の `build-packages.sh` が読む固定のコミットと SHA256 が、直した後のファイルからも同じ値で読める。
4. `tools/tests` 全体が通る。

## Verify

```bash
git add -- fcitx5-sekka/cmake/FetchSkkJisyo.cmake tools/tests/test_fetch_skkjisyo.py && grep -qE '^set\(SEKKA_SKKJISYO_SHA256 "c791f578d1b4040fce282db29bc22b2cc7ea46f83e269fab2e0fa779e2967e40" CACHE STRING$' fcitx5-sekka/cmake/FetchSkkJisyo.cmake && nix develop --command bash -c 'set -euo pipefail; export LC_ALL=C; python3 -m pytest -p no:cacheprovider tools/tests'
```
<!-- 冒頭の git add は、未コミットの isolate で新しいテストを git に載せるため（コミット後は何もしない）。fcitx5-sekka 全体の configure は libsekka の pkg-config を要るので Verify に入れず、FetchSkkJisyo.cmake だけを include する回帰テストで確かめる。 -->

Heavy: no

## Log

- 2026-12-04 — created by orchestrator (build recovery、ユーザーの裁定「2. (a)」)
