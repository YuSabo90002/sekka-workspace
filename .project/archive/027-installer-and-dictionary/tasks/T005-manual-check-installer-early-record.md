---
id: T005
title: 作者が wave 1 の Windows の CI の artifact の setup.exe で打った「M027 のインストーラの先行確認」の結果を、手順書の合否・備考の列と「M027 の先行確認の記録」欄に書き写す（否があれば否のまま書いて止まる）
wave: 1
deps: [T004, T010]
status: done
agent: build_T005
base: 8beede4a3d8649252bea60d77f489440364dfb0e
worktree: null
task_branch: null
files:
  - windows-sekka/docs/manual-check.md
---

# T005 — 手順書に作者の M027 のインストーラの先行確認の記録を書き写す

## Context

wave 1 の前提（setup.exe で入れて変換できるか、管理者のインストーラから利用者の入力方式に Sekka が足されるか、x86 の TIP の配置、サインインし直してもサーバが起きているか）は、作者が Windows 11 / x64 の仮想環境（WinBoat、UAC が切れていてアプリは High）でしか確かめられない。T004 が手順書 `windows-sekka/docs/manual-check.md` に「## M027 のインストーラの先行確認」（`M027-W1-1`〜`M027-W1-9`）と「### M027 の先行確認の記録」を足した。作者は wave 1 の T001〜T004 と T010 の land の後の Windows の CI の run（使い捨てのブランチ `wip/m027-ci` の draft PR）の artifact `windows-sekka-setup` を仮想環境で入れ、表を打って結果を報告する。run 48923743527（T010 の前）では Inno Setup の版の確かめが 0.0.0.0 を読んで落ち、setup.exe が作られなかった。T010 がその確かめを直した後の run の artifact を使い、記録の CI の run の URL もその run にする。INTENT Constraints のとおり、記録は作者の報告をもとに手順書の記録欄（md）に書く（PR のコメントは task にしない）。LESSONS 024: 作者の記録が会話だけにあると final review が unverifiable にする。

この task の正の入力は、orchestrator が brief で渡す作者の報告（日付・Windows のビルド番号・CI の run の URL・UAC の状態・手で入れた版を外したこと・SmartScreen と Defender の反応・各行の合否と備考・気づいたこと）。報告が無いうちは dispatch しない（PLAN の Dependency notes）。

## Approach

- 「## M027 のインストーラの先行確認」の各行の「合否」の列に作者の報告の値（`合` か `否`）を、「備考」の列に作者の言葉（無ければ空）を書く。手順・期待の列は変えない。表の行の数と id は変えない。
- 「### M027 の先行確認の記録」の各項目の値を報告から書く。日付は `YYYY-MM-DD`、Windows のビルド番号は `winver` の値（例 `26200.10248`）、CI の run の URL は `https://github.com/` で始まり `/actions/runs/` を含む URL。報告に無い項目は推し量らず「報告なし」と書く。
- 否の行があれば、否のまま書き写し、「気づいたこと」に作者の言葉をそのまま書いて止まる。この task の Verify は全行の 合 を求めるので落ち、orchestrator は NEEDS-USER（インストーラの決定の作り直し: 利用者の権限での `InstallLayoutOrTip`、配置、HKLM の Run）として作者に返す。否を合に書き替えない・期待の列を結果に合わせて書き替えない（期待の書き方の誤りと作者が言うときも、その言葉を備考に書いて止まり、期待の直しは orchestrator の判断に回す）。
- 表の中で `|` を書くときは `\|` と書く（M025 の記録と同じ）。
- ほかの節（準備、M023〜M026 の表と記録、前提の記録）は変えない。

## Interface contract


- 手順書の形（T004 が定義し、T005 が埋める。T008・T009 は変えない）: 見出し `## M027 のインストーラの先行確認`（列は `| id | 手順 | 期待 | 合否 | 備考 |`、id は `M027-W1-1`〜`M027-W1-9` の9行、合否と備考は空、節の中に `##`・`###` の見出しが無い）と、見出し `### M027 の先行確認の記録`（`- 日付:`・`- Windows のビルド番号（`winver`）:`・`- CI の run の URL…:`・`- UAC の状態:`・`- 手で入れた版を外したこと…:`・`- SmartScreen・Defender の反応:`・`- 各行の合否:`・`- 気づいたこと:` の行、値は空）。

## Intent coverage

- SC1

## Acceptance criteria

1. SC1（先行確認の記録）: 「## M027 のインストーラの先行確認」の `M027-W1-1`〜`M027-W1-9` の9行すべての合否の列が作者の報告の値で埋まり、すべて `合`（手で入れた版を外した後に setup.exe でライセンスの画面を経て入り、LICENSE・DICTIONARY を含む配置、サーバの起動と HKLM の Run、入力方式の一覧の Sekka、メモ帳と Notepad++ の 32 ビット版の `Kanji` + Ctrl-J、スタートメニューの「Sekka の設定」、サインインし直した後のサーバ）。「### M027 の先行確認の記録」の日付（`YYYY-MM-DD`）・Windows のビルド番号・CI の run の URL（`https://github.com/…/actions/runs/…`）・UAC の状態・手で入れた版を外したこと・SmartScreen と Defender の反応・各行の合否・気づいたこと の値が埋まる。否の行があれば否のまま書き写して止まる（Verify が落ち、NEEDS-USER）。M024〜M026 の節と記録は base ed6ed2c から変わらない。

## Verify

```bash
set -e; export LC_ALL=C; B=ed6ed2c1a6d3a88ae0b8926588b98b47ea1404c7; F=windows-sekka/docs/manual-check.md ; git show "$B:$F" > /dev/null; python3 - "$F" "$B" <<'PY'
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
for h in ("## M024 の確認の表", "## M025 の確認の表", "## M025 の IMM32 の確認の表", "## M026 の SandS の先行確認", "## M026 の確認の表", "### M024 の記録", "### M025 の記録", "### M026 の先行確認の記録", "### M026 の記録"):
    assert part(old, h) == part(new, h), "section changed: " + h
table = part(new, "## M027 のインストーラの先行確認").split("\n")
rows = {}
for line in table:
    cells = [c.strip() for c in re.split(r"(?<!\\)\|", line)]
    if len(cells) >= 7 and re.fullmatch(r"M027-W1-[1-9]", cells[1]):
        rows[cells[1]] = cells[4]
assert sorted(rows) == [f"M027-W1-{i}" for i in range(1, 10)], sorted(rows)
bad = {k: v for k, v in rows.items() if v != "合"}
assert not bad, "rows not 合 (NEEDS-USER): %r" % bad
rec = part(new, "### M027 の先行確認の記録")
def value(key):
    m = re.search(r"^- " + re.escape(key) + r"[^:\n]*:\s*(\S.*)$", rec, re.M)
    assert m, "record lacks a value for " + key
    return m.group(1)
assert re.match(r"20\d\d-\d\d-\d\d", value("日付")), "date"
assert re.search(r"\d+\.\d+", value("Windows のビルド番号")), "build number"
url = value("CI の run の URL")
assert "https://github.com/" in url and "/actions/runs/" in url, "run URL"
for key in ("UAC の状態", "手で入れた版を外したこと", "SmartScreen・Defender の反応", "各行の合否", "気づいたこと"):
    value(key)
print("ok")
PY
```
<!-- 作者の記録の書き写しを確かめる。M027 の表と記録（T008・T009）が後で足されても、この節と記録は変わらないので落ちない。 -->

Heavy: no

## Log

- 2026-12-12 — created by planner
- 2026-12-12 — build_T005: 作者の報告（run 48927210386、winver 26200.10248）を書き写した。M027-W1-1〜W1-9 の合否を全行 合、W1-5 の備考に「サインインし直した」が未記入であること、W1-6・W1-7 の備考に Enter 1 回で確定と改行が同時に起きたこと（作者の言葉を引用）を書いた。orchestrator の指示（作者の指摘と README の Enter の仕様 48・70 行による）で W1-6・W1-7・W1-9 の期待を「Enter 1 回で第1候補を確定して改行が1つ入る」に直し、元の期待と訂正の由来を備考に残した。記録欄は 日付・winver・run の URL・SmartScreen と Defender（作者の報告なし）・UAC（報告なし）・準備 A（W1-1 合）・気づいたこと（なし＋期待の訂正）を埋めた。
- 2026-12-12 — build_T005: Verify（dispatch_driver verify）pass（stdout ok、exit 0）。
- 2026-12-12 — orchestrator Verify (sidecar gsd-path-verify/task-t005-verify): pass, exit 0; output tail:
  ```
  ok
  ```
