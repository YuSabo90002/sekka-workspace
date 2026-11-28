---
id: T002
title: ルート CI に tools-tests ジョブを足し、履歴不足の checkout で commitlint のテストが skip せず失敗することを固定する
wave: 1
deps: []
status: done
agent: build_T002
base: e4aec3190d1a18eb3307deec5117e0ab45b143a3
worktree: null
task_branch: null
files:
  - .github/workflows/ci.yml
  - tools/tests/test_commitlint.py
---

# T002 — ルート CI に tools-tests ジョブを足し、履歴不足の checkout で commitlint のテストが skip せず失敗することを固定する

## Context

ルート CI（`.github/workflows/ci.yml`）は libsekka・fcitx5-sekka のビルドとテスト、PR 時の commitlint だけを回し、`tools/tests`（mirror.sh・commitlint の58件）を回していない（INTENT Problem）。SC2 は、`python3 -m pytest -p no:cacheprovider tools/tests` を回すジョブが pull_request と master への push の両方で走り、1件でも落ちればジョブが失敗し、checkout が `fetch-depth: 0` であることを求める。既存の `on:` は `push`（`master` を含む）と `pull_request`（`master`）を持つので、新しいジョブは `if:` を付けずに置けば両方で走る（SYNTHESIS Settled、INTENT E2）。ジョブの形は D4: `runs-on: ubuntu-latest`、コンテナなし、`actions/checkout@v4`（`fetch-depth: 0`）→ `actions/setup-python@v5`（`python-version: "3.12"`）→ `python3 -m pip install pytest` → `python3 -m pytest -p no:cacheprovider tools/tests`、`needs:` も `if:` も付けない。tools/tests は git の身元を自分で設定するので `git config user.*` は要らない。E3（held-out）は D5: `tools/tests/test_commitlint.py` の `test_M001の範囲の件名はすべて通る` と `test_スクリプトはM001の範囲で0を返す` は `af0ddd7..4dd6b58` の履歴を読む。今は履歴が無いと `check=True` の例外で失敗し skip しないが、それを名前の付いたテストで固定する。

## Approach

- `.github/workflows/ci.yml` に `tools-tests` ジョブを D4 の形で足す。既存の `libsekka`・`fcitx5-sekka`・`commitlint` ジョブと `on:` は変えない（commitlint は PR 限定のまま、SYNTHESIS Settled）。新しいジョブに `if: github.event_name == 'pull_request'` のような条件を付けない（E2 の pitfall）。`fetch-depth: 0` を書き忘れない（浅い checkout では `af0ddd7..4dd6b58` が読めない）。ワークフローのコメントは英語でも日本語でもよいが、既存の ci.yml のコメントにそろえて英語にする。
- `tools/tests/test_commitlint.py` に、履歴を読むテストが前提にするコミット（`af0ddd7`・`4dd6b58`）の有無を確かめる関数を置く。無ければ `pytest.fail`（skip ではない）で、「履歴が足りない。`fetch-depth: 0` で checkout すること」という趣旨の日本語のメッセージを出す。履歴を読む2本のテストは最初にこれを呼ぶ。履歴が無いときに skip する分岐を足さない（E3）。
- held-out テスト `test_履歴が足りない浅いcloneではskipせず失敗する` を同じファイルに足す: `git clone --depth 1`（`file://` で `REPO_ROOT` から）で作った浅い clone に対して上の関数を呼び、`pytest.fail` の例外（`pytest.fail.Exception`、Failed）が上がり、Skipped（`pytest.skip.Exception`）ではないことを assert する。clone は `tmp_path` の下に作り、既存の `_git_env` と同じく git の環境を隔離する。浅い clone の中で pytest を子プロセスとして回す案は D5 で退けた（sidecar の未コミットの差分が clone に入らない）。
- CI の形を固定するテスト `test_CIのtools_testsジョブはpushとpull_requestで履歴をすべて取り込んで回す` を同じファイルに足す（既存の `test_CIのcommitlintジョブはこのスクリプトを呼ぶ` と同じく `CI_YML` のテキストを読む）。`tools-tests:` のジョブの範囲（次のジョブの見出しまで）を切り出し、その中に `fetch-depth: 0` と `python3 -m pytest -p no:cacheprovider tools/tests` があり、`if:` が無いこと、ファイルの `on:` に `push` と `pull_request` があることを assert する。wave 2 で同じファイルに `e2e` ジョブが足されても壊れないよう、ジョブの範囲は名前で切り出す（PyYAML は環境に無いので使わない）。
- tools/tests のテスト名・コメントは日本語（INTENT Constraints）。M002 の mirror.sh・commitlint の挙動と既存のテストの期待値は変えない（INTENT「Must not break」）。
- ランナー上の初回の結果は M003 の PR の CI で確かめる（D4）。この task の中で GitHub に push しない。

## Interface contract

- `.github/workflows/ci.yml` のジョブ `tools-tests`（ジョブ ID はこの綴り）: `runs-on: ubuntu-latest`、`if:` なし、`actions/checkout@v4` に `with: fetch-depth: 0`、`python3 -m pytest -p no:cacheprovider tools/tests` を実行する。T004 はこのジョブを変えずに残し、別のジョブ `e2e` を同じファイルに足す。`tools/tests/test_commitlint.py` の CI の形のテストは、ジョブの範囲を名前（`tools-tests:`）で切り出し、ほかのジョブの追加で結果が変わらない。

## Intent coverage

- SC2

## Acceptance criteria

1. SC2: `.github/workflows/ci.yml` に `tools-tests` ジョブがあり、`if:` を持たず（既存の `on:` により pull_request と master への push の両方で走る、E2）、`actions/checkout@v4` に `fetch-depth: 0` を渡し、`python3 -m pytest -p no:cacheprovider tools/tests` を実行する。テストが1件でも落ちればステップが 0 以外で終わりジョブが失敗する（`continue-on-error` や `|| true` が無い）。既存の3つのジョブと `on:` は変わらない。
2. E3 held-out: 履歴が足りない（`af0ddd7` が無い）checkout では、commitlint のテストは skip で通らず失敗する。`tools/tests/test_commitlint.py` の `test_履歴が足りない浅いcloneではskipせず失敗する` が、浅い clone に対して履歴確認の関数が Failed を上げ Skipped でないことを assert し、passed になる。履歴を読む2本のテストはその関数を最初に呼ぶ。
3. `tools/tests/test_commitlint.py` の `test_CIのtools_testsジョブはpushとpull_requestで履歴をすべて取り込んで回す` が passed になり、`tools/tests` 全体が skip なしで passed になる。

## Verify

```bash
grep -qF 'tools-tests:' .github/workflows/ci.yml && grep -qF 'python3 -m pytest -p no:cacheprovider tools/tests' .github/workflows/ci.yml && grep -qF 'def test_履歴が足りない浅いcloneではskipせず失敗する' tools/tests/test_commitlint.py && grep -qF 'def test_CIのtools_testsジョブはpushとpull_requestで履歴をすべて取り込んで回す' tools/tests/test_commitlint.py && ! grep -nE 'pytest\.skip\(|mark\.skip|importorskip' tools/tests/test_commitlint.py && python3 -m pytest -p no:cacheprovider -rs tools/tests/test_commitlint.py && python3 -m pytest -p no:cacheprovider tools/tests
```

Heavy: no

## Log

- 2026-11-28 — created by planner
- 2026-11-28 — build_T002: `.github/workflows/ci.yml` に `tools-tests` ジョブを D4 の形で追加（ubuntu-latest、`if:` なし、checkout@v4 `fetch-depth: 0`、setup-python@v5 3.12、pip install pytest、`python3 -m pytest -p no:cacheprovider tools/tests`）。既存3ジョブと `on:` は不変。`tools/tests/test_commitlint.py` に `_M001の履歴があることを確かめる`（`af0ddd7`・`4dd6b58` が無ければ `pytest.fail`、日本語メッセージに `fetch-depth: 0`）を足し、履歴を読む2本の先頭で呼ぶ。held-out E3 `test_履歴が足りない浅いcloneではskipせず失敗する`（`tmp_path` に `file://` の `--depth 1` clone、`_git_env` で隔離、Failed を確認し Skipped なら失敗）と、`test_CIのtools_testsジョブはpushとpull_requestで履歴をすべて取り込んで回す`（ジョブ範囲を名前で切り出し、`fetch-depth: 0`・pytest コマンドあり、`if:`・`continue-on-error`・`|| true` なし、`on:` に push・pull_request）を追加。
- 2026-11-28 — build_T002: Verify 実行 pass（test_commitlint.py 44 passed、skip なし。tools/tests 全体 60 passed）。
- 2026-11-28 — orchestrator Verify (isolate gsd-path-task/T002): pass, exit 0; output tail:
  ```
  ============================= test session starts ==============================
  platform linux -- Python 3.13.12, pytest-9.0.2, pluggy-1.6.0
  rootdir: /home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/task/T002
  collected 44 items
  
  tools/tests/test_commitlint.py ......................................... [ 93%]
  ...                                                                      [100%]
  
  ============================== 44 passed in 0.23s ==============================
  ============================= test session starts ==============================
  platform linux -- Python 3.13.12, pytest-9.0.2, pluggy-1.6.0
  rootdir: /home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/task/T002
  collected 60 items
  
  tools/tests/test_commitlint.py ......................................... [ 68%]
  ...                                                                      [ 73%]
  tools/tests/test_mirror.py ................                              [100%]
  
  ============================== 60 passed in 0.83s ==============================
  ```
