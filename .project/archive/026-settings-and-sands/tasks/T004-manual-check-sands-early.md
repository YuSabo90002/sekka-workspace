---
id: T004
title: 手順書に、手で config.json に SandS を書いてメモ帳と Edge で Space のタップ・押したままの英字を確かめる「M026 の SandS の先行確認」の表と記録欄を足す
wave: 1
deps: [T002]
status: done
agent: build_T004
base: a2c2ffdb2c4501b6f7d4d41aaccc3b12b8d51fe6
worktree: null
task_branch: null
files:
  - windows-sekka/docs/manual-check.md
---

# T004 — 手順書の M026 の SandS の先行確認

## Context

SYNTHESIS「For the planner」の wave 1 の前提: Space の単独タップを文字の確定で出す方式（T001 の libsekka の設定を T002 のサーバが必ず on にする）が、メモ帳と Edge で Linux と同じ結果になるか（program SYNTHESIS confidence medium）。否ならキーの送り返しの決定を作り直す（NEEDS-USER）。設定のダイアログは wave 2 なので、先行確認では作者が `%APPDATA%\Sekka\config.json` を手で書いて SandS を on にし、サーバを起こし直して読ませる（T002: サーバは起動で設定ファイルを読む）。この wave の Windows の CI の artifact はプロトコル版 3 のままで、TIP は M025 と同じ。手順書 `windows-sekka/docs/manual-check.md` は今、準備 1〜9、「確認の表」（M023）・「M024 の確認の表」・「M025 の確認の表」・「M025 の IMM32 の確認の表」・「記録欄」（M023〜M025 の記録）・「前提の記録」を持つ。手順書の期待は libsekka の実の動き（T002 の `windows-sekka/server/tests/settings.rs` の `e6_` の打鍵列）と突き合わせて書き（LESSONS 023）、変換の結果は学習で第1候補が変わるので「その時の第1候補」の相対の書き方で書く（LESSONS 024）。SandS の期待は fcitx5-sekka の README の「SandS と sticky shift」の節（`fcitx5-sekka/README.md`）と同じ。

## Approach

- 「## M026 の SandS の先行確認」を「## M025 の IMM32 の確認の表」の後、「## 記録欄」の前に足す。前書きに次を書く:
  - 何を確かめるか（Space の単独タップで空白が入るか、押したままの英字が大文字になるか、Linux と同じか）と、否なら作者が止めて相談すること。
  - 準備: wave 1 の CI の run の artifact `windows-sekka-x64`（`sekka_tip.dll`・`sekka-server.exe`）と `windows-sekka-x86`（`sekka_tip.dll`）を、今までの準備 2〜5 のとおり3つとも同じ run から入れ替える（プロトコルは版 3 のまま）。設定ファイルを手で書く: PowerShell で `New-Item -ItemType Directory -Force "$env:APPDATA\Sekka"` の後、`Set-Content -Encoding utf8 "$env:APPDATA\Sekka\config.json" '{"SandS": true}'` のような PowerShell の書き方（LESSONS 025: `%APPDATA%`・`\"` はそのまま打てない）。BOM が付いても読める（E14）。書いたら、タスク マネージャーで `sekka-server.exe` を終了させ、メモ帳で1文字打ってサーバを起こし直す（最初の打鍵は素通しで「つながりません」の知らせが1回出る、M023 のまま）か、HKCU の Run で起きる環境ならサインインし直す。確かめ終わったら `config.json` を消すか `{"SandS": false}` にして、サーバを起こし直す。
  - 学習の注（その時の第1候補）。
- 表（列は既存の表と同じ `| id | 手順 | 期待 | 合否 | 備考 |`、合否と備考は空）。ちょうど7行:
  - `M026-W1-1`: メモ帳で Space を押したまま `k` を押して離し、Space を離して `anji` + Ctrl-J。期待: プリエディットが `Kanji` の形で始まり、その時の第1候補（漢字）になる（README の SandS の節と同じ）。
  - `M026-W1-2`: メモ帳でプリエディットが無い状態で Space だけを押して離す。期待: 空白が1つ入る。
  - `M026-W1-3`: メモ帳で Space を押しっぱなしにして（リピートが出るまで待って）離す。期待: 空白が1つだけ入る。
  - `M026-W1-4`: Edge のテキスト欄（`data:text/html,<textarea autofocus></textarea>`）で `M026-W1-1` と同じ。
  - `M026-W1-5`: Edge で `M026-W1-2`・`M026-W1-3` と同じ。
  - `M026-W1-6`: メモ帳で Space を押したまま Enter（または数字）を押して離し、Space を離す。期待: Linux と同じ（T002 の `e6_` が確かめた結果。空白は入らない、Enter・数字はいつもどおり届く）。
  - `M026-W1-7`: メモ帳で `kanji` をプリエディットに置いたまま Space をタップする。期待: Linux と同じ（T002 の `e6_` が確かめた結果。確定の後に空白が1つ）。
- 「### M026 の先行確認の記録」を「### M025 の記録」の後、「## 前提の記録」の前に足す。項目（`- 項目:` の行、値は空）: `日付:`、`Windows のビルド番号（`winver`）:`、`CI の run の URL（3つとも同じ run から取ったこと）:`、`config.json の書き方:`、`各行の合否:`（表の合否の欄に書く）、`気づいたこと:`。「作者の報告をもとに書き写す。」の一文を置く（PR のコメントには貼らない、INTENT Constraints）。
- 冒頭の説明の「設定は M026、インストーラは M027 で足す」は、M026 の途中で SandS の先行確認を足したことが分かる書き方に直してよい（M023〜M025 の節の中身は変えない）。
- 「確認の表」（M023）・「M024 の確認の表」・「M025 の確認の表」・「M025 の IMM32 の確認の表」・「### M023 の記録」・「### M024 の記録」・「### M025 の記録」・「## 前提の記録」の中身は1バイトも変えない（前の milestone の確かめの証拠）。

## Interface contract

- 手順書の形（T004 が定義し、T005 が埋める）: 見出し `## M026 の SandS の先行確認`（列は `| id | 手順 | 期待 | 合否 | 備考 |`、id は `M026-W1-1`〜`M026-W1-7` の7行、合否と備考は空）と、見出し `### M026 の先行確認の記録`（`- 日付:`・`- Windows のビルド番号（`winver`）:`・`- CI の run の URL…:`・`- config.json の書き方:`・`- 各行の合否:`・`- 気づいたこと:` の行、値は空）。

## Intent coverage

- SC2

## Acceptance criteria

1. SC2（先行確認の walkthrough）: 手順書に「## M026 の SandS の先行確認」があり、準備（同じ run の3つの入れ替え、PowerShell で `config.json` に `"SandS": true` を書く、サーバを起こし直す、終わったら戻す）と学習の注（その時の第1候補）を表の前に置き、`M026-W1-1`〜`M026-W1-7` の7行がメモ帳と Edge の SandS の押したままの英字・Space のタップで空白1つ・押しっぱなしでも1つ・Space を押したままの Enter・プリエディットがあるときのタップの期待を、fcitx5-sekka の README の SandS の節と T002 の `e6_` の打鍵列で書く。「### M026 の先行確認の記録」の欄がある。M023〜M025 の節と前提の記録は base 06c39c3 から変わらない。

## Verify

```bash
set -e; export LC_ALL=C; B=06c39c3e0ca17d9d744107247870c05b4a1c1427; F=windows-sekka/docs/manual-check.md ; test -f "$F"; O="$(git show "$B:$F")"; N="$(cat "$F")"; part() { awk -v h="$1" '$0==h{p=1;print;next} p&&/^##+ /{exit} p{print}'; }; for h in "## 確認の表" "## M024 の確認の表" "## M025 の確認の表" "## M025 の IMM32 の確認の表" "### M023 の記録" "### M024 の記録" "### M025 の記録" "## 前提の記録"; do [ "$(printf '%s\n' "$O" | part "$h")" = "$(printf '%s\n' "$N" | part "$h")" ] || { echo "section changed: $h"; exit 1; }; done; S="$(printf '%s\n' "$N" | part "## M026 の SandS の先行確認")"; [ -n "$S" ] || { echo "no early SandS table"; exit 1; }; for k in 'config.json' 'SandS' 'Set-Content' 'APPDATA' 'その時の第1候補' 'sekka-server.exe' 'Edge'; do printf '%s\n' "$S" | grep -qF -- "$k" || { echo "early table lacks $k"; exit 1; }; done; for i in 1 2 3 4 5 6 7; do printf '%s\n' "$S" | grep -qE "^\| *M026-W1-${i} *\|" || { echo "early table lacks M026-W1-$i"; exit 1; }; done; [ "$(printf '%s\n' "$S" | grep -cE '^\| *M026-W1-')" -eq 7 ] || { echo "early table must have exactly 7 rows"; exit 1; }; R="$(printf '%s\n' "$N" | part "### M026 の先行確認の記録")"; for k in '日付:' 'Windows のビルド番号' 'CI の run の URL' 'config.json の書き方' '各行の合否' '気づいたこと'; do printf '%s\n' "$R" | grep -qF -- "$k" || { echo "early record lacks $k"; exit 1; }; done; printf '%s\n' "$N" | awk '/^## M025 の IMM32 の確認の表$/{a=NR} /^## M026 の SandS の先行確認$/{b=NR} /^## 記録欄$/{c=NR} /^### M025 の記録$/{d=NR} /^### M026 の先行確認の記録$/{e=NR} /^## 前提の記録$/{f=NR} END{exit !(a<b && b<c && c<d && d<e && e<f)}' || { echo "M026 early sections are out of place"; exit 1; }; echo ok
```
<!-- 手順書は、M023〜M025 の部分と前提の記録が milestone の base 06c39c3 のまま、先行確認の表（ちょうど7行）と記録の欄があることだけを見る。合否の列と記録の値は見ない（T005 が埋めても、T009 が M026 の表を足しても落ちない、LESSONS 022）。 -->

Heavy: no

## Log

- 2026-12-12 — created by planner
- 2026-12-12 — build_T004: `windows-sekka/docs/manual-check.md` に「## M026 の SandS の先行確認」（「## M025 の IMM32 の確認の表」の後・「## 記録欄」の前）を足した。前書き（何を確かめるか、否なら止めて相談）、準備（wave 1 の同じ run の x64・x86 の3つの入れ替え、PowerShell の `New-Item`・`Set-Content -Encoding utf8 ... '{"SandS": true}'`・`Get-Content`、BOM 可、タスク マネージャーで `sekka-server.exe` を終了しメモ帳の1打鍵で起こし直す〔知らせ1回〕か HKCU の Run でサインインし直す、終わったら `Remove-Item` か `{"SandS": false}` で戻して起こし直す）、学習の注（その時の第1候補）、表 `M026-W1-1`〜`M026-W1-7`（期待は fcitx5-sekka README の SandS の節と `server/tests/settings.rs` の `e6_sands` の打鍵列: Space+k 離しでプリエディット `K`・空白なし、タップで空白1つ、押しっぱなしでも1つ、Space+Enter／`1` はいつもどおり働き離しても空白なし、プリエディットありのタップは確定の後に空白1つ）。「### M026 の先行確認の記録」（「### M025 の記録」の後・「## 前提の記録」の前、値は空、「作者の報告をもとに書き写す。」）を足し、冒頭の「設定は M026…」の文を先行確認が分かる形に直した。M023〜M025 の節と前提の記録は不変。Verify（dispatch_driver verify）: pass（`ok`）。
- 2026-12-11 — orchestrator Verify (sidecar gsd-path-verify/task-t004-verify): pass, exit 0; output tail:
  ```
  ok
  ```
