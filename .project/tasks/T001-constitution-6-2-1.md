---
id: T001
title: 憲章を PATCH 6.2.1 に改訂し（DOCS-AUDIT #3・#4）、CLAUDE.md の windows-sekka の行と言語の節を直す（#1・#2）
wave: 1
deps: []
status: done
agent: build_T001
base: 481f293f70138c627af9cdce0537145878c37524
worktree: null
task_branch: null
files:
  - .specify/memory/constitution.md
  - CLAUDE.md
---

# T001 — 憲章を PATCH 6.2.1 に改訂し（DOCS-AUDIT #3・#4）、CLAUDE.md の windows-sekka の行と言語の節を直す（#1・#2）

## Context

M024 の inspect の docs audit（.project/research/DOCS-AUDIT.md）が、文書と現状の食い違いを4つ見つけ、作者が「#1 fix-doc、#2 fix-doc、#3 fix-doc（6.2.1）、#4 fix-doc（6.2.1）」（2026-12-09）と裁定した。#1: ルートの `CLAUDE.md` の構成の表の `windows-sekka/` の行が「公開ミラーあり」と書くが、公開ミラーはまだ無い（`tools/mirror.sh` は libsekka・fcitx5-sekka だけを扱い、公開は ROADMAP の M028）。#2: `CLAUDE.md` の「言語」の節が英語のコメントの対象を `libsekka/`・`fcitx5-sekka/` だけとし、憲章（`constitution.md:57-58`）の `windows-sekka/` を含む3つと食い違う。#3: 憲章の構成図の `└── windows-sekka/` の行（`constitution.md:84`）が「公開ミラーあり」と書く（基本方針の windows-sekka の説明 `constitution.md:48` の「公開ミラーあり。」も同じ主張）。#4: 憲章の原則 IV の「計測はM005で行い」（`constitution.md:269`）と同期影響レポートの「保留TODO: Windows の指標の計測は M005 で行う」（`constitution.md:28`）の M005 は取りやめた旧 program の番号で、現在の ROADMAP では性能の記録は M027（installer-and-dictionary）。憲章の改訂は PR でメンテナ全員一致（憲章「ガバナンス」、CHARTER Constraints）で、#3・#4 は明確化なので PATCH（6.2.0 → 6.2.1）。

## Approach

- 憲章（`.specify/memory/constitution.md`）:
  - #3: 構成図の `windows-sekka/` の行と基本方針の windows-sekka の説明の「公開ミラーあり」を、公開ミラーはまだ無く M028 で立ち上げる旨に直す（例: 「公開ミラーは M028 で立ち上げる予定」）。基本方針の冒頭の「windows-sekkaは公開ミラーで公開する」（将来の形）と、原則の「公開サブツリー（`libsekka/`・`fcitx5-sekka/`・`windows-sekka/`）内のコメントは…英語」は変えない（公開する前提の規定で、事実の主張ではない）。
  - #4: 原則 IV の Windows の指標の「計測はM005で行い」を M027 に直す。同期影響レポートの保留TODO も M027 にする（または 6.2.1 の報告で保留TODO を「計測は M027」と書く）。
  - 版の行を `**Version**: 6.2.1 | **Ratified**: 2026-03-03 | **Last Amended**: <land する日>` にし、先頭の同期影響レポートの HTML コメントを 6.2.0 → 6.2.1（PATCH: 現状に合わせた明確化、変更した箇所と理由、DOCS-AUDIT の裁定）の内容に書き換える。レポートの中でも旧い文言（「公開ミラーあり」・「M005」）をそのまま引かない（Verify が HTML コメントの外と保留TODO の行を見るため。言い換えて「計測の milestone の番号を現在の ROADMAP に合わせた」のように書く）。
  - ほかの原則・規定・数値（45MB・200ms・100ms・5ms・1ms など）・品質ゲートの表は変えない（PATCH の範囲）。
- `CLAUDE.md`:
  - #1: 構成の表の `windows-sekka/` の行の「公開ミラーあり」を、公開ミラーは M028 で立ち上げる（まだ無い）旨に直す。`libsekka/`・`fcitx5-sekka/` の行の「公開ミラーあり」は事実なので変えない。
  - #2: 「言語」の節の「公開サブツリー（`libsekka/`・`fcitx5-sekka/`）内のコードコメントは英語」に `windows-sekka/` を足す（憲章と同じ3つ）。
  - 先頭の `@.specify/memory/constitution.md` は残す。ほかの節は変えない。
- 文書はすべて日本語。
- 承認: 憲章の改訂は唯一のメンテナ（作者）が milestone の PR のコメントで承認する（M023 の T001 と同じ扱い）。task の中ではしない。

## Interface contract

- None
<!-- この task は文書だけを変え、他の task とシンボル・形式・パスを受け渡さない。T007 が直す手順書の #6〜#8 とは files が別 -->

## Intent coverage

- None

## Acceptance criteria

1. `.specify/memory/constitution.md` の版が `**Version**: 6.2.1`。HTML コメントの外に「公開ミラーあり」が無く、構成図の `windows-sekka/` の行が公開ミラーを M028 で立ち上げる旨を書く（DOCS-AUDIT #3）。原則 IV が Windows の計測を M027 と書き、HTML コメントの外に M005 が無く、同期影響レポートに保留TODO があるならその行は M027 を書く（DOCS-AUDIT #4）。
2. `CLAUDE.md` の構成の表の `windows-sekka/` の行に「公開ミラーあり」が無く M028 があり（DOCS-AUDIT #1）、「言語」の節の英語のコメントの行が `libsekka/`・`fcitx5-sekka/`・`windows-sekka/` の3つを挙げる（DOCS-AUDIT #2）。先頭の `@.specify/memory/constitution.md` が残る。
3. 憲章の 45MB・200ms・100ms・5ms・1ms の文と品質ゲートの表、他の原則の規定は変わらない（reviewer が diff で見る）。差分は files の2つだけ。
4. 作者による milestone の PR での承認と、DOCS-AUDIT の User rulings の #1〜#4 の Planned への `T001` の記入は、この task の外（作者と orchestrator）で行う。

## Verify

```bash
set -e
export LC_ALL=C && grep -qF '**Version**: 6.2.1' .specify/memory/constitution.md && grep -qF '45MB' .specify/memory/constitution.md && grep -qF '5ms' .specify/memory/constitution.md && python3 -c '
import re
t = open(".specify/memory/constitution.md", encoding="utf-8").read()
body = re.sub(r"<!--.*?-->", "", t, flags=re.S)
assert "公開ミラーあり" not in body, "#3: 憲章の本文に 公開ミラーあり が残る"
tree = [l for l in body.splitlines() if re.match(r"^(├|└)── windows-sekka/", l)]
assert len(tree) == 1 and "M028" in tree[0], tree
iv = body.split("### IV.", 1)[1].split("\n## ", 1)[0]
assert "M005" not in body and "M027" in iv, "#4: 原則 IV の計測の milestone"
todo = [l for l in t.splitlines() if "保留TODO" in l]
assert all("M027" in l and "M005" not in l for l in todo), todo
c = open("CLAUDE.md", encoding="utf-8").read()
row = [l for l in c.splitlines() if l.startswith("| `windows-sekka/` |")]
assert len(row) == 1 and "公開ミラーあり" not in row[0] and "M028" in row[0], row
lang = c.split("## 言語", 1)[1]
line = [l for l in lang.splitlines() if "コードコメントは英語" in l]
assert len(line) == 1 and all(s in line[0] for s in ("`libsekka/`", "`fcitx5-sekka/`", "`windows-sekka/`")), line
' && grep -qxF '@.specify/memory/constitution.md' CLAUDE.md
```

Heavy: no

## Log

- 2026-12-09 — created by planner
- 2026-12-09 — build_T001: 憲章を 6.2.1 に改訂（同期影響レポートを 6.2.0 → 6.2.1 の PATCH の内容に書き換え、基本方針の windows-sekka の説明と構成図の windows-sekka/ の行を「公開ミラーはまだ無く M028 で立ち上げる予定」に、原則 IV の計測を M027 に、保留TODO を M027 に、Last Amended を 2026-12-09 に）。CLAUDE.md の構成表の windows-sekka/ の行を同じ旨に直し、「言語」の節に `windows-sekka/` を足した。ほかの規定・数値・品質ゲートの表は不変。Verify（dispatch_driver.py verify）: pass（exit 0）。
- 2026-12-09 — orchestrator Verify (sidecar gsd-path-verify/task-t001-verify): pass, exit 0
