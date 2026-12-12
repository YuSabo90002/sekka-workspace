---
id: T011
title: 作者が wave 2 の Windows の CI の artifact で打った「M026 の確認の表」の結果を、手順書の合否・備考の列と「M026 の記録」欄に書き写す（否があれば否のまま書いて止まる）
wave: 3
deps: [T009]
status: done
agent: build_T011
base: 4fd6642eaa16780e37e251daf730f96b9fb0a1f1
worktree: null
task_branch: null
files:
  - windows-sekka/docs/manual-check.md
---

# T011 — 手順書に作者の M026 の記録を書き写す

## Context

3つの surface（設定のダイアログ・Win11 仮想環境のメモ帳・Win11 仮想環境の Edge）は作者の Windows 11 / x64 の仮想環境（WinBoat、UAC が切れていてアプリは High）でしか見られない。T009 が手順書 `windows-sekka/docs/manual-check.md` に「## M026 の確認の表」（21行）と「### M026 の記録」を足した。作者は wave 2 の land の後の Windows の CI の run（使い捨てのブランチ `wip/m026-ci` の draft PR）の artifact を、手順書の入れ替えの順で仮想環境に入れ、表を上から打って結果を報告する。INTENT Constraints のとおり、記録は作者の報告をもとに手順書の記録欄（md）に書く（PR のコメントは task にしない）。LESSONS 024: 作者の記録が会話だけにあると final review が unverifiable にする。

この task の正の入力は、orchestrator が brief で渡す作者の報告（日付・Windows のビルド番号・CI の run の URL・入れ替えの順・Notepad++ の Space のタップの結果・各行の合否と備考・気づいたこと）。報告が無いうちは dispatch しない（PLAN の Dependency notes）。

## Approach

- 「## M026 の確認の表」の各行の「合否」の列に作者の報告の値を、「備考」の列に作者の言葉（無ければ空）を書く。`M026-E7`（Notepad++ の 32 ビット版、記録だけの行。合否は M027 の通しの確認で問う）は、合否の列に作者の報告の結果（例「記録: 空白が1つ入った」）をそのまま書く。ほかの行は `合` か `否`。手順・期待の列、行の数と id は変えない。
- 「### M026 の記録」の各項目の値を報告から書く。日付は `YYYY-MM-DD`、Windows のビルド番号は `winver` の値、CI の run の URL は `https://github.com/` で始まる URL。報告に無い項目は推し量らず「報告なし」と書く。
- 否の行があれば、否のまま書き写し、「気づいたこと」に作者の言葉をそのまま書いて止まる。この task の Verify は `M026-E7` 以外の全行の 合 を求めるので落ち、orchestrator は build-repair（直す task）か NEEDS-USER として扱う。否を合に書き替えない・期待の列を結果に合わせて書き替えない。
- 表の中で `|` を書くときは `\|` と書く。
- ほかの節（M023〜M025 の表と記録、M026 の SandS の先行確認とその記録、前提の記録、準備）は変えない。

## Interface contract

- 手順書の形（T009 が定義し、T011 が埋める）: 見出し `## M026 の確認の表`（列は `| id | 手順 | 期待 | 合否 | 備考 |`、id は `M026-SC5-1`・`M026-SC5-2`・`M026-SC1-1`・`M026-SC1-2`・`M026-E3`・`M026-SC1-3`・`M026-SC1-4`・`M026-SC5-3`・`M026-N7`・`M026-SC5-4`・`M026-SC2-1`・`M026-SC2-2`・`M026-SC2-3`・`M026-E6`・`M026-E7`・`M026-SC3-1`・`M026-SC3-2`・`M026-E8`・`M026-SC4-1`・`M026-SC4-2`・`M026-E16` の21行、合否と備考は空）と、見出し `### M026 の記録`（`- 日付:`・`- Windows のビルド番号（`winver`）:`・`- CI の run の URL…:`・`- 入れ替えの順:`・`- Notepad++ の Space のタップ…:`・`- 各行の合否:`・`- 気づいたこと:` の行、値は空）。

## Intent coverage

- SC1
- SC2
- SC3
- SC4
- SC5

## Acceptance criteria

1. SC1〜SC5（作者の手確認の記録）: 「## M026 の確認の表」の21行すべての合否の列が作者の報告の値で埋まり、`M026-E7`（記録だけ）以外はすべて `合`。すなわち、設定のダイアログで変換キー・辞書のパスを変えて保存するとメモ帳を開き直さずに次の打鍵から効き、開けない辞書のパスは前の辞書のまま知らせ（SC1）、メモ帳と Edge の SandS で押したままの英字が大文字・Space のタップで空白1つ・リピートでも1つ（SC2）、sticky shift のキー → `kanji` + Ctrl-J がその時の第1候補・2回でそのキーの文字が1つ（SC3）、数字の選択キーと横並びで1ページ10件・数字のラベル・横並び・クリックで選べ、ヒントのキーを空にすると絞り込みが効かない（SC4）、`config.json` が無いと既定値・保存で作られ・不正な値を保存せず・手で書いた不正な値はポップアップに1回知らせて繰り返さない（SC5）ことを作者が確かめた。`M026-E7` の合否の列と「Notepad++ の Space のタップ」の記録が空でない。「### M026 の記録」の日付（`YYYY-MM-DD`）・Windows のビルド番号・CI の run の URL（`https://github.com/`）・入れ替えの順・各行の合否・気づいたこと の値が埋まる。否の行があれば否のまま書き写して止まる（Verify が落ちる）。M023〜M025 の節・前提の記録・M026 の SandS の先行確認とその記録は変わらない。

## Verify

```bash
set -e; export LC_ALL=C; B=06c39c3e0ca17d9d744107247870c05b4a1c1427; F=windows-sekka/docs/manual-check.md ; git show "$B:$F" > /dev/null; python3 - "$F" "$B" <<'PY'
import re, subprocess, sys
path, base = sys.argv[1], sys.argv[2]
new = open(path, encoding="utf-8").read().split("\n")
old = subprocess.run(["git", "show", f"{base}:{path}"], capture_output=True, text=True, check=True).stdout.split("\n")
def part(lines, head):
    out, on = [], False
    for line in lines:
        if line == head:
            on = True
            out.append(line)
            continue
        if on and re.match(r"^##+ ", line):
            break
        if on:
            out.append(line)
    return "\n".join(out).rstrip("\n")
for h in ("## 確認の表", "## M024 の確認の表", "## M025 の確認の表", "## M025 の IMM32 の確認の表", "### M023 の記録", "### M024 の記録", "### M025 の記録", "## 前提の記録"):
    assert part(old, h) == part(new, h), "section changed: " + h
def rows(head, pattern):
    found = {}
    for line in part(new, head).split("\n"):
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line)]
        if len(cells) >= 7 and re.fullmatch(pattern, cells[1]):
            found[cells[1]] = cells[4]
    return found
early = rows("## M026 の SandS の先行確認", r"M026-W1-[1-7]")
assert len(early) == 7 and all(v == "合" for v in early.values()), "early table changed: %r" % early
ids = ["M026-SC5-1", "M026-SC5-2", "M026-SC1-1", "M026-SC1-2", "M026-E3", "M026-SC1-3", "M026-SC1-4", "M026-SC5-3", "M026-N7", "M026-SC5-4", "M026-SC2-1", "M026-SC2-2", "M026-SC2-3", "M026-E6", "M026-E7", "M026-SC3-1", "M026-SC3-2", "M026-E8", "M026-SC4-1", "M026-SC4-2", "M026-E16"]
table = rows("## M026 の確認の表", r"M026-[A-Z0-9]+(-[0-9]+)?")
assert sorted(table) == sorted(ids), sorted(table)
assert table["M026-E7"], "M026-E7 must record a result"
bad = {k: v for k, v in table.items() if k != "M026-E7" and v != "合"}
assert not bad, "rows not 合: %r" % bad
rec = part(new, "### M026 の記録")
def value(key):
    m = re.search(r"^- " + re.escape(key) + r"[^:\n]*:\s*(\S.*)$", rec, re.M)
    assert m, "record lacks a value for " + key
    return m.group(1)
assert re.match(r"20\d\d-\d\d-\d\d", value("日付")), "date"
assert re.search(r"\d+\.\d+", value("Windows のビルド番号")), "build number"
assert "https://github.com/" in value("CI の run の URL"), "run URL"
for key in ("入れ替えの順", "Notepad++ の Space のタップ", "各行の合否", "気づいたこと"):
    value(key)
print("ok")
PY
```
<!-- 作者の記録の書き写しを確かめる。先行確認の表（T005 が埋めた、全行 合）も変わっていないことを見る。 -->

Heavy: no

## Log

- 2026-12-12 — created by planner
- 2026-12-12 — build_T011: 作者の報告（2026-12-12、winver 26200.10248、CI の run https://github.com/YuSabo90002/sekka-workspace/actions/runs/48906802794 、head 058801b、WinBoat の Windows 11・UAC 切れ）を `windows-sekka/docs/manual-check.md` の「## M026 の確認の表」の合否・備考の列と「### M026 の記録」に書き写した。`M026-E7` 以外の20行は 合、`M026-E7` は「記録: 各テストの期待値の通り…」。報告で空だった「Ctrl-J で起きたこと」（SC1-1）・「Alt+Tab で出た文」（N7）は「報告なし」。ユーザーの裁定2つを備考とここに verbatim で残し、期待の列をその裁定の指示どおり作りに合わせて直した（Approach の「期待の列を書き替えない」より、ユーザーの裁定が優先）: (1) M026-E3 — 作者の観察「ではWindowのフォーカスを移動した時点でpreeditが確定するのでjiはpreeditに続かない」、裁定「(1)」=「推奨どおり、E3 は合・備考に起きたことを書き、期待は T011 で作りに合わせて直す」。期待を「フォーカスを移した時点で TIP が composition を終えて `Kan` が確定、`ji` は新しいプリエディット、読み直しでプリエディットが残ることは `server/tests/reload.rs` の `e3_` で確かめる」に直した。(2) M026-N7 — 作者の観察「キーを押して追加ボタンを押し、Win-Jを押したらstartメニューが展開して変換キー追加に入力されない」、裁定「(1) 推奨どおり、一覧に足されず保存もされていなければ合、備考に起きたことと出た文を書き、期待は T011 で直す」。期待に「Windows が先にキーを取り（例: スタートメニューが開く）、フォーカスを失って「キーの設定をやめました。」、どの場合も一覧に足されず保存されない」を足した。ほかの節は変えていない。
- 2026-12-12 — orchestrator Verify (sidecar gsd-path-verify/task-t011-verify): pass, exit 0; output tail:
  ```
  ok
  ```
- 2026-12-12 — orchestrator regression Verify of T004 (sidecar gsd-path-verify/task-t011-verify): pass, exit 0; output tail:
  ```
  ok
  ```
- 2026-12-12 — orchestrator regression Verify of T005 (sidecar gsd-path-verify/task-t011-verify): pass, exit 0; output tail:
  ```
  ok
  ```
- 2026-12-12 — orchestrator regression Verify of T009 (sidecar gsd-path-verify/task-t011-verify): pass, exit 0; output tail:
  ```
  ok
  ```
