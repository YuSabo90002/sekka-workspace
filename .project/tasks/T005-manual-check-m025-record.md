---
id: T005
title: 手順書の「M025 の記録」欄と M025 の確認の表の「合否」列に、作者が PR のコメントに貼った手確認の記録を書き写す
wave: 3
deps: [T004]
status: pending
agent: null
base: null
worktree: null
task_branch: null
files:
  - windows-sekka/docs/manual-check.md
---

# T005 — 手順書に作者の M025 の手確認の記録を書き写す

## Context

SC1〜SC5 は「作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る」ことを求める（INTENT）。M024 では作者の記録が会話だけにあり、final review が SC を unverifiable にして patch の T013 で書き写した（LESSONS 024）。M025 ではそれを計画に入れる: 作者が wave 2 の land の後の Windows の CI の run の artifact（`windows-sekka-x64`・`windows-sekka-x86`）を仮想環境に入れて、T004 が足した「M025 の確認の表」を上から打ち、記録を PR のコメントに貼る。T005 はその PR のコメント（orchestrator が URL と本文を brief で渡す）を手順書の「### M025 の記録」欄と M025 の表の「合否」・「備考」列に書き写す。作者の記録が無いうちは dispatch しない（PLAN.md Dependency notes）。

## Approach

- 書き写すのは作者の記録だけ: 日付、Windows のビルド番号（`winver`）、CI の run の URL（x64 と x86 の artifact を同じ run から取ったこと）、選んだストアアプリの名前と Process Explorer の Integrity 列（と試した順）、Notepad++ の版と 32 ビットであること、HKCU の Run に登録したこと、確かめた PR、各行の合否（`合`・`否`）と備考、気づいたこと。値を推し量ったり補ったりしない。記録に無い項目は空のまま残し、NEEDS-ORCHESTRATOR で何が足りないかを返す。
- 作者の記録のどれかの行が `否`、またはストアアプリが見つからなかった記録なら、そのとおりに書き写したうえで、Log に NEEDS-ORCHESTRATOR（「M025-xxx が否: 作者の備考」）を残す（Verify は落ちる。fix の判断は orchestrator と作者）。
- 変えるのは「## M025 の確認の表」の各行の「合否」・「備考」の列と、「### M025 の記録」の各項目の値だけ。表の手順・期待の列、学習の注、ほかの節（準備・M023 と M024 の表と記録・前提の記録）は変えない。
- PR へのコメントは作者が自分のアカウントで貼る。task にしない。

## Interface contract

- 手順書の形（T004 が定義し、T005 が埋める）: 見出し `## M025 の確認の表`（列は `| id | 手順 | 期待 | 合否 | 備考 |`、id は `M025-SC1-1`・`M025-SC1-2`・`M025-SC1-3`・`M025-SC1-4`・`M025-E1`・`M025-E2`・`M025-E3`・`M025-SC2-1`・`M025-SC2-2`・`M025-SC2-3`・`M025-SC2-4`・`M025-SC3-1`・`M025-SC3-2`・`M025-SC3-3`・`M025-E9`・`M025-SC4-1`・`M025-SC4-2`・`M025-SC4-3`・`M025-SC5-1`・`M025-SC5-2` の20行で、合否と備考は空）と、見出し `### M025 の記録`（`- 日付:`・`- Windows のビルド番号（`winver`）:`・`- CI の run の URL…:`・`- 選んだストアアプリ…:`・`- Notepad++…:` などの `- 項目:` の行、値は空）。

## Intent coverage

- SC1
- SC2
- SC3
- SC4
- SC5

## Acceptance criteria

1. SC1〜SC4: 手順書の「## M025 の確認の表」の20行すべての「合否」列が作者の記録どおり `合` で、「### M025 の記録」に日付（`2026-` で始まる）・Windows のビルド番号（`26xxx.xxxx` の形）・CI の run の URL（`https://github.com/YuSabo90002/sekka-workspace/actions/runs/` の形）・確かめた PR が作者の記録どおりに入っている。
2. SC5: 「### M025 の記録」に、選んだストアアプリの名前と、その Integrity 列が `AppContainer`（LPAC でない）であること、Notepad++ 8.9.9.1 の 32-bit x86 版が 32 ビットで動いていたことが作者の記録どおりに入っている。M025 の表の手順・期待の列と、M023・M024 の表と記録・前提の記録は変わらない。

## Verify

```bash
set -e; export LC_ALL=C; test -f windows-sekka/docs/manual-check.md && B=1b25f3307bc63c315d7e5a6c95a96df44382f93e; F=windows-sekka/docs/manual-check.md; O="$(git show "$B:$F")"; N="$(cat windows-sekka/docs/manual-check.md)"; part() { awk -v h="$1" '$0==h{p=1;print;next} p&&/^##+ /{exit} p{print}'; }; for h in "## 確認の表" "## M024 の確認の表" "### M023 の記録" "### M024 の記録" "## 前提の記録"; do [ "$(printf '%s\n' "$O" | part "$h")" = "$(printf '%s\n' "$N" | part "$h")" ] || { echo "section changed: $h"; exit 1; }; done; S="$(printf '%s\n' "$N" | part "## M025 の確認の表")"; [ "$(printf '%s\n' "$S" | grep -cE '^\| *M025-')" -eq 20 ] || { echo "M025 table must have 20 rows"; exit 1; }; bad="$(printf '%s\n' "$S" | grep -E '^\| *M025-' | awk -F'|' '{g=$5; gsub(/ /,"",g); if (g!="合") print $2}')"; [ -z "$bad" ] || { echo "rows not 合: $bad"; exit 1; }; R="$(printf '%s\n' "$N" | part "### M025 の記録")"; printf '%s\n' "$R" | grep -qE '日付: *2026-' || { echo "no date"; exit 1; }; printf '%s\n' "$R" | grep -qE '26[0-9]{3}\.[0-9]+' || { echo "no Windows build number"; exit 1; }; printf '%s\n' "$R" | grep -qF 'https://github.com/YuSabo90002/sekka-workspace/actions/runs/' || { echo "no CI run URL"; exit 1; }; printf '%s\n' "$R" | grep -qF 'AppContainer' || { echo "no Integrity record"; exit 1; }; printf '%s\n' "$R" | grep -qE '32 ?ビット' || { echo "no 32-bit record"; exit 1; }; printf '%s\n' "$R" | grep -qE 'PR #[0-9]+' || { echo "no PR"; exit 1; }; echo ok
```
<!-- M023・M024 の表と記録・前提の記録が base 1b25f33 のまま、M025 の20行がすべて 合、記録欄に日付・ビルド番号・run の URL・Integrity・32 ビット・PR があることを見る。作者の記録の中身そのもの（PR のコメント）との突き合わせは wave review が行う。 -->

Heavy: no

## Log

- 2026-12-10 — created by planner
