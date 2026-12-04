---
id: T002
title: PUBLISHING.md に、checks の完了を待ってから merge する PR の取り込みの節を足す
wave: 1
deps: []
status: done
agent: build_t002
base: 5f1908239ced5b12ad7d02d7554ba561d5f37b1a
worktree: null
task_branch: null
files:
  - PUBLISHING.md
---

# T002 — PUBLISHING.md に、checks の完了を待ってから merge する PR の取り込みの節を足す

## Context

憲章（`.specify/memory/constitution.md`「開発ワークフロー」）は「CIパイプラインはマージ前に通過しなければならない（MUST）。PRに文書化されたメンテナの明示的な承認なしに例外は認めない」と定める。M018 の PR #18 は 2026-12-04T01:07:17Z に merge され、その PR の CI（実行 47241970145）が作られたのは約9分後の 01:16:23Z だった（結果は後からすべて SUCCESS、PR に例外の承認は無い。DOCS-AUDIT #41）。`master` は保護されておらず（`gh api …/branches/master` → `protected: false`）、private のままでは rulesets も使えない（HTTP 403）ので、必須チェックで強制できない。merge の手順はどの文書にも書かれていない。ユーザーの裁定: #41 は fix-doc（「2. (a)」2026-12-04）、書く場所は `PUBLISHING.md`（「2. (a)」2026-12-05）。

GSD Path は integration が pull-request で、ship が PR を作り（または再利用し）、人が merge するまで `awaiting-merge` で待つ。取り込みは merge commit か rebase merge でなければならない（squash は検証に通らない）。Path は auto-merge を有効にしない。

`PUBLISHING.md` の今の構成（`2cfa07c`）: `# 公開リポジトリへのミラー手順`（1行目）、`## なぜミラーなのか`（12）、`## 初回公開（済み）`（21）、`## 2回目以降`（33）、`### メッセージ: モノレポは日本語、公開は英語`（40）、`### 公開の順序とタグ`（74）、`## 注意`（144）。公開の手順は merge の後に行うので、新しい節は「### 公開の順序とタグ」より前に置く。

## Approach

- 見出しに「PR の取り込み」を含む節を1つ、「### 公開の順序とタグ」の行より前に足す。見出しの段（`##` か `###`）と正確な位置は coder が決めてよい（例: `## 2回目以降` の前の `## PR の取り込み（merge）`）。
- 書く内容（INTENT SC3）:
  1. ship が作った PR は、`gh pr checks <PR> --watch` などで checks の完了を待ち、すべて成功してから merge する。
  2. checks がまだ1つも出ていない（CI の実行が作られていない）ときも待つ。checks が無いことを通過とみなさない（PR #18 はこの状態で merge された）。
  3. 取り込みは merge commit か rebase merge で行う（GSD Path の pull-request モードの条件。squash merge はしない）。
  4. 例外は、PR に文書化されたメンテナの明示的な承認があるときだけ（憲章の文言）。
  5. `master` は保護されておらず、必須チェックで強制できないこと（private のままでは rulesets が使えない）を1文で。
- 待たない merge・auto-merge（`gh pr merge --auto` など）を手順として勧めない。ブランチ保護・rulesets・リポジトリの設定を `gh api` などで変えない（N3）。
- `PUBLISHING.md` のほかの行は1文字も変えない（行の追加だけ）。日本語で書く。
- 公開リポジトリへの push・タグ、origin の `mirror/*` の push はしない（N1）。

## Interface contract

- None

## Intent coverage

- SC3

## Acceptance criteria

1. SC3: `PUBLISHING.md` に見出しに「PR の取り込み」を含む節がちょうど1つあり、その見出しの行は「### 公開の順序とタグ」の行より前（E5）。節の本文に `gh pr checks`・`--watch`・`merge commit`・`rebase merge`・`承認`・`保護` が現れ、checks がまだ無いときも待つこと（checks が無いことを通過とみなさないこと）が書かれている（E6）。節に `--auto` は現れない（N3）。base（`2cfa07c`）からの `PUBLISHING.md` の変化は行の追加だけ（削除 0）。

## Verify

```bash
export LC_ALL=C && B=2cfa07c80a9fc1f103e6a27c2896ac39b26893d3 && N="$(git diff --numstat "$B" -- PUBLISHING.md)" && test -n "$N" && test "$(printf '%s' "$N" | cut -f2)" = 0 && test "$(printf '%s' "$N" | cut -f1)" -gt 0 && python3 - PUBLISHING.md <<'EOF'
import re, sys
lines = open(sys.argv[1], encoding="utf-8").read().split("\n")
heads = [i for i, l in enumerate(lines) if re.match(r"^#{1,6} ", l)]
hits = [i for i in heads if "PR の取り込み" in lines[i]]
assert len(hits) == 1, hits
h = hits[0]
pub = lines.index("### 公開の順序とタグ")
assert h < pub, (h, pub)
level = len(lines[h]) - len(lines[h].lstrip("#"))
end = next((i for i in heads if i > h and len(lines[i]) - len(lines[i].lstrip("#")) <= level), len(lines))
end = min(end, pub)
body = "\n".join(lines[h + 1:end])
for word in ["gh pr checks", "--watch", "merge commit", "rebase merge", "承認", "保護"]:
    assert word in body, word
assert "--auto" not in body
EOF
```
<!-- `git diff <base> -- PUBLISHING.md` は base と作業ツリーを比べるので、patch がコミット済みでも未コミットでも同じに働く。checks が無いときも待つ（E6）の書き方と、待たない merge を勧めていないこと（N3）は、レビューが本文で確かめる。 -->

Heavy: no

## Log

- 2026-12-05 — created by orchestrator (quick lane)
- 2026-12-05 — build_t002: `PUBLISHING.md` の `## 初回公開（済み）` と `## 2回目以降` の間に `## PR の取り込み（merge）` を追加（17行追加・削除0）。checks の完了・成功を `gh pr checks <PR> --watch` で待つ、checks がまだ無いときも待ち通過とみなさない（PR #18 の経緯）、merge commit か rebase merge（squash しない）、例外は PR に文書化されたメンテナの明示的な承認だけ、`master` は保護されず rulesets も使えないので必須チェックで強制できない、を記載。`--auto` は書いていない。gh api・設定変更・push はしていない。Verify（ガードが `$B` を解けないため base SHA をリテラルにして同じ内容を実行）: numstat `17	0	PUBLISHING.md`、python の検査 exit 0 → pass。
- 2026-12-04 — orchestrator Verify (isolate gsd-path-task/T002): pass, exit 0
