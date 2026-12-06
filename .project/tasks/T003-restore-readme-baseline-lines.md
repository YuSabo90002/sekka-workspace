---
id: T003
title: README 日英で書き換えた既存の行を元に戻し、変換した後のヒントの説明を足した行だけで書く
wave: 2
deps: []
status: pending
agent: null
base: null
worktree: null
task_branch: null
files:
  - fcitx5-sekka/README.md
  - fcitx5-sekka/README.en.md
---

# T003 — README 日英で書き換えた既存の行を元に戻し、変換した後のヒントの説明を足した行だけで書く

## Context

final review で project Verify が落ちた（patch の finding P001）。`.project/review/PATCH-FINDINGS.md` の記載をそのまま写す:

```
### P001 — project Verify の tools/tests が README の既存の行の書き換えで落ちる

- **Source**: `.project/review/final-gap-1.md`
- **Locator**: Risk: project Verify
- **Evidence**: Project Verify failed at the reviewed commit.
- **Fix direction**: Resolve the recorded command failure before shipping.
```

`.project/build/verify-ledger.jsonl` の最後の記録（commit `a3b1dec2c957662ad9f58479a236bc058bd247f2`）: project Verify は exit 1、`tools/tests` が `2 failed, 151 passed`。

- `tools/tests/test_readme_install.py::test_既存の文面は変わっていない[fcitx5-sekka/README.md]` — AssertionError: fcitx5-sekka/README.md: 既存の行が消えたか順が変わった: '表に無いキーは、選んでいる候補を確定してから入る。スペースと `q` も特別なキーではない。'
- `...[fcitx5-sekka/README.en.md]` — 'Any key not in the table commits the selected candidate first and is then handled. Space and'

このテスト（`tools/tests/test_readme_install.py:239-247`）は、`PUBLISHING.md` と4つの README（`libsekka/README.md`・`libsekka/README.en.md`・`fcitx5-sekka/README.md`・`fcitx5-sekka/README.en.md`）について、BASELINE `e186de3` の各行が今のファイルに同じ順で、同じ行として残っていることを求める。T002（`8741a1a`）が既存の行の途中にヒントのキーの例外を差し込んだ。

planner が5ファイルすべてを `git show e186de3:<path>` と HEAD で突き合わせた結果、消えた baseline の行は次の3行だけ（テストは各ファイルの最初の1行しか報告しない。`PUBLISHING.md`・libsekka の README 日英は0行）:

1. `fcitx5-sekka/README.md`（baseline 54行目）: `表に無いキーは、選んでいる候補を確定してから入る。スペースと `q` も特別なキーではない。`
2. `fcitx5-sekka/README.en.md`（baseline 59行目）: `Any key not in the table commits the selected candidate first and is then handled. Space and`
3. `fcitx5-sekka/README.en.md`（baseline 194行目）: `` `;` by default) and another reading, then press Ctrl-J.``（T002 が行末に「The hint key also narrows after Ctrl-J」を続けた）

INTENT SC7 は既存のテストの期待値を変えない（例外は列挙した `;` の場合だけ）、N7 は既存のテストを書き換えない。したがって直すのは README で、`tools/tests` は変えない。SC6（変換した後のヒントの例・取消・働く範囲・フォーカス、選び直しのキーの説明と食い違わない）と N6（日英が同じ内容）は保つ。

## Approach

- 上の3行を baseline と一字一句同じ1行に戻す（行の途中に文を足さない、改行の位置も baseline のまま）。ヒントのキーの例外と「Ctrl-J で変換した後にも絞り込める」は、戻した行の前後に足す行だけで書く。たとえば「表に無いキー…」の段落の直後に、例外を述べる別の段落（または別の行）を置く。日本語の行は baseline の行が段落の途中で文が続くので、足す文は直後の別の段落にするのが素直。
- 足した説明の内容は T002 の今の文面（選び直しの「表に無いキー」の例外、「ヒントによる候補の絞り込み」の導入の1文・表の行 `Kandou` Ctrl-J `;aida` Ctrl-J・変換した後のヒント・取消・働く範囲とフォーカスの3項目）を減らさない。日英で同じ内容にする（N6）。
- ほかの baseline の行（`git show e186de3:fcitx5-sekka/README.md` など）も消したり順を変えたりしない。`tools/tests/`・`e2e/`・`PUBLISHING.md`・libsekka の README は触らない。
- T002 の files と重なるので、T002 の Verify（README 日英の `Kandou.*Ctrl-J.*;aida.*Ctrl-J` を含む）も通ること。
- 公開・push・タグはしない（N7）。

## Interface contract

- None

## Intent coverage

- None

## Acceptance criteria

1. P001: `python3 -m pytest tools/tests/test_readme_install.py` が全件通る（`test_既存の文面は変わっていない` の5つのパラメータを含む）。Context の3行が `fcitx5-sekka/README.md`・`fcitx5-sekka/README.en.md` にそれぞれ同じ1行として残っている。
2. `tools/tests/` は `a3b1dec` から変わっていない。
3. SC6 の内容が残っている: 両 README に `Kandou` Ctrl-J `;aida` Ctrl-J の表の行、選び直しの「表に無いキー」のヒントのキーの例外、変換した後のヒント・取消・働く範囲とフォーカスの説明があり（日本語は「変換した後のヒント」、英語は「hint after conversion」がそれぞれ4回以上）、日英が同じ内容（N6）。

## Verify

```bash
export LC_ALL=C.UTF-8 && S=a3b1dec2c957662ad9f58479a236bc058bd247f2 && git diff --quiet "$S" -- tools/tests && grep -qxF '表に無いキーは、選んでいる候補を確定してから入る。スペースと `q` も特別なキーではない。' fcitx5-sekka/README.md && grep -qxF 'Any key not in the table commits the selected candidate first and is then handled. Space and' fcitx5-sekka/README.en.md && grep -qxF '`;` by default) and another reading, then press Ctrl-J.' fcitx5-sekka/README.en.md && grep -qE 'Kandou.*Ctrl-J.*;aida.*Ctrl-J' fcitx5-sekka/README.md && grep -qE 'Kandou.*Ctrl-J.*;aida.*Ctrl-J' fcitx5-sekka/README.en.md && test "$(grep -o '変換した後のヒント' fcitx5-sekka/README.md | wc -l)" -ge 4 && test "$(grep -oi 'hint after conversion' fcitx5-sekka/README.en.md | wc -l)" -ge 4 && nix develop --command python3 -m pytest -p no:cacheprovider tools/tests/test_readme_install.py
```
<!-- `git diff <固定 SHA> -- …` は作業ツリーと比べる（HEAD との比較は使わない）。pytest は5ファイル（PUBLISHING.md と4つの README）の baseline の行の全件を見る。 -->

Heavy: no

## Log

- 2026-12-06 — created by planner (patch mode, P001)
