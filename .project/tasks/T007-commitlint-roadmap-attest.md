---
id: T007
title: "commitlint が GSD Path の件名 roadmap: と attest: を通すようにし、憲章と CLAUDE.md の例外の列挙を揃える"
wave: 2
deps: []
status: pending
agent: null
base: null
worktree: null
task_branch: null
files:
  - tools/commitlint.py
  - tools/tests/test_commitlint.py
  - .specify/memory/constitution.md
  - CLAUDE.md
---

# T007 — commitlint が GSD Path の件名 roadmap: と attest: を通すようにし、憲章と CLAUDE.md の例外の列挙を揃える

## Context

milestone の PR #24（YuSabo90002/sekka-workspace）の CI で、ジョブ「Commit Message Lint」が落ちた。手元でも `python3 tools/commitlint.py origin/master..be853dd` が `ERROR: not an accepted commit subject: roadmap: program roadmap approved` を出す。`tools/commitlint.py` は `PIPELINE_TYPES = ("plan", "ship", "integrate")` と `T###:` しか通さないが、GSD Path は program の roadmap の承認で `roadmap:` の件名を、まれな復旧で `attest: T### — ...` の件名を付ける。これを直さないと、milestone の PR は INTENT SC9（Linux の既存の CI のジョブ、commitlint を含む、が緑のまま）を満たせない。利用者の裁定（2026-12-08、逐語）: "(a)" — wave 2 に修理の task（T007）を足し、`tools/commitlint.py` が `roadmap:` と `attest:` を通すようにし、受け付ける GSD Path の件名を列挙する憲章 6.2.0 と CLAUDE.md の文と commitlint のテストを同じ task で直す。

## Approach

- `tools/commitlint.py` の `PIPELINE_TYPES` に `roadmap` と `attest` を足す。判定はこのファイルの1か所のまま（`SUBJECT_RE` の形は変えない）。モジュールの docstring の「GSD Path pipeline subjects」の列挙も揃える。
- `tools/tests/test_commitlint.py` は `ACCEPTED` に `roadmap:` と `attest:` の例を足すだけにする。既存の `ACCEPTED`・`REJECTED` の項目と既存のテストの期待値は消さず書き換えない（INTENT N9）。`REJECTED` に `Roadmap: x`・`attest x` のような規則に合わない形を足してよい。
- `.specify/memory/constitution.md` の「開発ワークフロー」のコミットメッセージの文と、`CLAUDE.md` の「言語」のコミットの文の例外の列挙に `roadmap:`・`attest:` を足す。憲章の版は 6.2.0 のまま（T001 の、まだ master に入っていない同じ改訂に含める）。`**Version**` の行と `Last Amended` は変えない。
- 憲章とCLAUDE.md の他の文は変えない。`.github/workflows/ci.yml` は T006 の files なので触らない（commitlint ジョブの呼び方は変わらない）。

## Interface contract

- None

## Intent coverage

- None

<!-- SC9 の所有は T003（wave 1、review 済み）のまま。この task は ship で SC9 の commitlint のジョブを緑に保つための修正で、PLAN.md の Intent coverage を変えると wave 1 の review の証拠が失われるため、所有の行を足さない。 -->

## Acceptance criteria

1. `commitlint.is_valid_subject` が `roadmap: program roadmap approved`・`roadmap(scope): x`・`attest: T004 — x` を通し、`Roadmap: x`・`attest x`・`update stuff`・`inspect: x` を弾く。既存の `ACCEPTED`・`REJECTED` の項目はすべて残り、`tools/tests/test_commitlint.py` が全件通る（SC9、N9）。
2. `.specify/memory/constitution.md` の開発ワークフローの例外の文と `CLAUDE.md` の言語の例外の文が、`T###:`・`plan:`・`ship:`・`integrate:` に加えて `roadmap:`・`attest:` を挙げる。
3. 憲章の `**Version**: 6.2.0` の行は変わらない。

## Verify

```bash
set -e
export LC_ALL=C && grep -qF '**Version**: 6.2.0 |' .specify/memory/constitution.md && for f in .specify/memory/constitution.md CLAUDE.md; do T="$(tr -d '\n' < "$f")"; for s in 'roadmap:' 'attest:' 'integrate:'; do grep -qF "\`$s\`" <<<"$T" || { echo "$f lacks $s"; exit 1; }; done; done && grep -qE "^PIPELINE_TYPES = .*\"roadmap\".*\"attest\"|^PIPELINE_TYPES = .*\"attest\".*\"roadmap\"" tools/commitlint.py && for s in 'roadmap: program roadmap approved' 'attest: T004'; do grep -qF "\"$s" tools/tests/test_commitlint.py || { echo "test lacks $s"; exit 1; }; done && grep -qF '"inspect: x",' tools/tests/test_commitlint.py && nix develop --command python3 -m pytest -p no:cacheprovider -q tools/tests/test_commitlint.py && nix develop --command python3 -c "import importlib.util as u; s=u.spec_from_file_location('c','tools/commitlint.py'); m=u.module_from_spec(s); s.loader.exec_module(m); ok=['roadmap: program roadmap approved','roadmap(scope): x','attest: T004 — x']; ng=['Roadmap: x','attest x','update stuff','inspect: x']; assert all(m.is_valid_subject(x) for x in ok), ok; assert not any(m.is_valid_subject(x) for x in ng), ng"
```
<!-- commitlint.py を git の範囲に対しては走らせない（sidecar に remote の参照が無い）。test_commitlint.py の履歴を読むテストは worktree が共有する object から M001 の範囲を読む。 -->

Heavy: no

## Log

- 2026-12-08 — created by planner（build-repair、復旧の base 29bb63b。利用者の裁定 "(a)" による。PR #24 の commitlint の失敗の修理）
