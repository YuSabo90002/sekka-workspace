---
id: T005
title: 作者が wave 1 の Windows の CI の artifact で打った「M026 の SandS の先行確認」の結果を、手順書の合否・備考の列と「M026 の先行確認の記録」欄に書き写す（否があれば否のまま書いて止まる）
wave: 1
deps: [T004, T012]
status: done
agent: build_T005
base: ac9fb526f3eb5439777dc4d8d976d5d99232f20e
worktree: null
task_branch: null
files:
  - windows-sekka/docs/manual-check.md
---

# T005 — 手順書に作者の M026 の SandS の先行確認の記録を書き写す

## Context

wave 1 の前提（Space の単独タップを文字の確定で出す方式がメモ帳と Edge で Linux と同じ結果になるか、program SYNTHESIS confidence medium）は、作者が Windows 11 / x64 の仮想環境（WinBoat、UAC が切れていてアプリは High）でしか確かめられない。T004 が手順書 `windows-sekka/docs/manual-check.md` に「## M026 の SandS の先行確認」（`M026-W1-1`〜`M026-W1-7`）と「### M026 の先行確認の記録」を足した。作者は wave 1 の T001〜T004・T012 の land の後の Windows の CI の run（使い捨てのブランチ `wip/m026-ci` の draft PR）の artifact を仮想環境に入れ、表を打って結果を報告する。INTENT Constraints のとおり、記録は作者の報告をもとに手順書の記録欄（md）に書く（PR のコメントは task にしない）。LESSONS 024: 作者の記録が会話だけにあると final review が unverifiable にする。

最初の先行確認（Windows の CI run 48816601269 at 4bec83e の artifact）は否だった（SandS で Space を押したまま英字を打つと以後すべて大文字のまま、Space だけのタップで空白が入らない。TIP の `keys::collect` が離したキーの文字を 0 にしていた）。利用者の判断（2026-12-12、"(1)"）で T012 が TIP を直したので、作者は T012 の land の後の Windows の CI の新しい run の artifact で先行確認をやり直す。この task が書き写すのはそのやり直しの結果で、記録の CI の run の URL はその新しい run のもの（48816601269 ではない）。

この task の正の入力は、orchestrator が brief で渡す作者の報告（やり直しのもの）（日付・Windows のビルド番号・CI の run の URL・config.json の書き方・各行の合否と備考・気づいたこと）。報告が無いうちは dispatch しない（PLAN の Dependency notes）。

## Approach

- 「## M026 の SandS の先行確認」の各行の「合否」の列に作者の報告の値（`合` か `否`）を、「備考」の列に作者の言葉（無ければ空）を書く。手順・期待の列は変えない。表の行の数と id は変えない。
- 「### M026 の先行確認の記録」の各項目の値を報告から書く。日付は `YYYY-MM-DD`、Windows のビルド番号は `winver` の値（例 `26200.10248`）、CI の run の URL は `https://github.com/` で始まる URL。報告に無い項目は推し量らず「報告なし」と書く。
- 「気づいたこと」には作者の言葉に加え、最初の先行確認（run 48816601269）が否で、T012（離しにも文字を載せる直し）の後にやり直したことを1行書く。
- 否の行があれば、否のまま書き写し、「気づいたこと」に作者の言葉をそのまま書いて止まる。この task の Verify は全行の 合 を求めるので落ち、orchestrator は NEEDS-USER（キーの送り返しの決定の作り直し、SYNTHESIS Still unknown）として作者に返す。否を合に書き替えない・期待の列を結果に合わせて書き替えない。
- 表の中で `|` を書くときは `\|` と書く（M025 の記録と同じ）。
- ほかの節（M023〜M025 の表と記録、前提の記録、準備）は変えない。

## Interface contract

- 手順書の形（T004 が定義し、T005 が埋める）: 見出し `## M026 の SandS の先行確認`（列は `| id | 手順 | 期待 | 合否 | 備考 |`、id は `M026-W1-1`〜`M026-W1-7` の7行、合否と備考は空）と、見出し `### M026 の先行確認の記録`（`- 日付:`・`- Windows のビルド番号（`winver`）:`・`- CI の run の URL…:`・`- config.json の書き方:`・`- 各行の合否:`・`- 気づいたこと:` の行、値は空）。

## Intent coverage

- SC2

## Acceptance criteria

1. SC2（先行確認の記録）: 「## M026 の SandS の先行確認」の `M026-W1-1`〜`M026-W1-7` の7行すべての合否の列が作者の報告の値で埋まり、すべて `合`（メモ帳と Edge で、SandS の押したままの英字・Space のタップで空白が1つ・押しっぱなしでも1つ・Space を押したままの Enter・プリエディットがあるときのタップが Linux と同じ）。「### M026 の先行確認の記録」の日付（`YYYY-MM-DD`）・Windows のビルド番号・CI の run の URL（`https://github.com/`、T012 の land の後のやり直しの run で、最初の run 48816601269 ではない）・config.json の書き方・各行の合否・気づいたこと の値が埋まる。否の行があれば否のまま書き写して止まる（Verify が落ち、NEEDS-USER）。M023〜M025 の節と前提の記録は base 06c39c3 から変わらない。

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
table = part(new, "## M026 の SandS の先行確認").split("\n")
rows = {}
for line in table:
    cells = [c.strip() for c in re.split(r"(?<!\\)\|", line)]
    if len(cells) >= 7 and re.fullmatch(r"M026-W1-[1-7]", cells[1]):
        rows[cells[1]] = cells[4]
assert sorted(rows) == [f"M026-W1-{i}" for i in range(1, 8)], sorted(rows)
bad = {k: v for k, v in rows.items() if v != "合"}
assert not bad, "rows not 合 (NEEDS-USER): %r" % bad
rec = part(new, "### M026 の先行確認の記録")
def value(key):
    m = re.search(r"^- " + re.escape(key) + r"[^:\n]*:\s*(\S.*)$", rec, re.M)
    assert m, "record lacks a value for " + key
    return m.group(1)
assert re.match(r"20\d\d-\d\d-\d\d", value("日付")), "date"
assert re.search(r"\d+\.\d+", value("Windows のビルド番号")), "build number"
assert "https://github.com/" in value("CI の run の URL"), "run URL"
assert "48816601269" not in value("CI の run の URL"), "the record is of the re-check after T012, not the first run"
for key in ("config.json の書き方", "各行の合否", "気づいたこと"):
    value(key)
print("ok")
PY
```
<!-- 作者の記録の書き写しを確かめる。M026 の表（T009）と M026 の記録（T011）が後で足されても、この節と記録は変わらないので落ちない。 -->

Heavy: no

## Log

- 2026-12-12 — created by planner
- 2026-12-12 — planner (build-repair): T012 に依存させ、記録を T012 の後のやり直しの run のものにした（Verify は最初の run 48816601269 の URL を拒む）
- 2026-12-12 — build_T005: 作者のやり直しの報告（2026-12-12、run 48827292243 at ac9fb52、winver 26200.10248、W1-1〜W1-7 すべて合、気づいたこと なし）を `windows-sekka/docs/manual-check.md` の M026 の表の合否（7行 合、備考は空）と「M026 の先行確認の記録」に書き写した。config.json の書き方は報告に無いので「報告なし」。気づいたことに最初の先行確認（run 48816601269 at 4bec83e）の否と T012（3ea183c）の後のやり直しを書いた。Verify（dispatch_driver verify）: pass（ok）
- 2026-12-11 — orchestrator Verify (sidecar gsd-path-verify/task-t005-verify): pass, exit 0; output tail:
  ```
  ok
  ```
