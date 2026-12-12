---
id: T004
title: 手順書に、手で入れた版を外して setup.exe で入れ、入力方式の一覧・メモ帳と Notepad++ の変換・スタートメニュー・サインインし直しを確かめる「M027 のインストーラの先行確認」の表と記録欄を足す
wave: 1
deps: [T002]
status: done
agent: build_T004
base: 5e2fc856bb11fee4f3713372c788c16aac1c06b7
worktree: null
task_branch: null
files:
  - windows-sekka/docs/manual-check.md
---

# T004 — 手順書の M027 のインストーラの先行確認

## Context

SYNTHESIS「For the planner」の wave 1 の前提: Inno Setup の setup.exe が `windows-latest` で作れ、管理者で動くインストーラから利用者の権限で `InstallLayoutOrTip` を呼べ、入れた版でメモ帳の `Kanji` + Ctrl-J → 漢字 になるか（walking skeleton）。否ならインストーラの決定を作り直す（NEEDS-USER）。作者の仮想環境（WinBoat の Windows 11 / x64、UAC が切れていてアプリは High）には M023〜M026 で手で登録した版（x64 と x86 の `regsvr32` の DLL、HKCU の Run の値 `Sekka`、`C:\Program Files\Sekka` の `sekka_tip.dll`・`sekka-server.exe`・`sekka-settings.exe`・`master-dict.db`、`C:\Program Files (x86)\Sekka` の `sekka_tip.dll`、`sekka-imm-probe.exe`）が残っているので、先にそれを外す（E1）。T002 が setup.exe（artifact `windows-sekka-setup` の `sekka-0.1.0-setup.exe`）・配置・スタートメニューの「Sekka の設定」・HKLM の Run の値 `Sekka`・ライセンスの画面・終わりの画面の案内を作る。手順書 `windows-sekka/docs/manual-check.md` は今、準備 1〜11、「確認の表」（M023）・「M024 の確認の表」・「M025 の確認の表」・「M025 の IMM32 の確認の表」・「M026 の SandS の先行確認」・「M026 の確認の表」・「記録欄」（M023〜M026 の記録）・「前提の記録」を持つ。準備・M023 の節・前提の記録の書き直しは wave 2 の T008。

## Approach

- 「## M027 のインストーラの先行確認」を「## M026 の確認の表」の後、「## 記録欄」の前に足す（節の中に `##`・`###` の見出しを置かない。小見出しが要るなら太字の行にする）。前書きに次を書く:
  - 何を確かめるか（setup.exe で入れて変換できるか、管理者のインストーラから利用者の入力方式に Sekka が足されるか、x86 の TIP の配置、サインインし直してもサーバが起きているか）と、否なら作者が止めて相談すること。
  - 準備 A（手で入れた版を外す、E1）: タスク マネージャーで `sekka-server.exe` を終了させ、TIP を読み込んでいるアプリを閉じる。管理者の PowerShell で `regsvr32 /u "C:\Program Files\Sekka\sekka_tip.dll"` と `& "$env:SystemRoot\SysWOW64\regsvr32.exe" /u "C:\Program Files (x86)\Sekka\sekka_tip.dll"`、一般ユーザーの PowerShell で `Remove-ItemProperty -Path 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run' -Name Sekka`、`C:\Program Files\Sekka` と `C:\Program Files (x86)\Sekka` のファイルを消す（`%APPDATA%\Sekka` は消さない）。入力方式の一覧から Sekka が消えたことを確かめる。PowerShell の書き方で書く（LESSONS 025）。
  - 準備 B（入れる）: wave 1 の Windows の CI の run の artifact `windows-sekka-setup` をダウンロードして展開し、`Unblock-File` してから `sekka-0.1.0-setup.exe` を実行する。未署名なので SmartScreen が出たら「詳細情報」→「実行」で進み、出た警告を記録に書く。作者の環境は UAC が切れているので管理者の確認は出ない（UAC が有効な環境では出る、E3）。
  - 学習の注（表を上から打つと前の行の確定が学習されて第1候補が変わるので、期待は「その時の第1候補」で書く、LESSONS 024）。
  - フォーカスの注（インストーラ・スタートメニュー・設定のダイアログに移った後はメモ帳をクリックし直してから打つ。TIP は別の窓にフォーカスが移ると composition を終える、LESSONS 026）。
- 表（列は既存の表と同じ `| id | 手順 | 期待 | 合否 | 備考 |`、合否と備考は空）。ちょうど9行:
  - `M027-W1-1`: 準備 A のとおりに外す。期待: 設定のキーボードと `Win+Space` の一覧に Sekka が無く、HKCU の Run に `Sekka` が無い（`Get-ItemProperty` で確かめる）。
  - `M027-W1-2`: setup.exe を実行する。期待: ライセンスの画面に GPL-3.0-or-later の本文が出て、同意の後に入り終わる（フォルダを選ぶ画面は出ない）。
  - `M027-W1-3`: `Get-ChildItem` で配置を見る。期待: `C:\Program Files\Sekka` に `sekka_tip.dll`・`sekka-server.exe`・`sekka-settings.exe`・`master-dict.db`・`LICENSE`・`DICTIONARY`、`C:\Program Files (x86)\Sekka` に `sekka_tip.dll`。
  - `M027-W1-4`: 入れた直後にタスク マネージャーの詳細と HKLM の Run（`Get-ItemProperty -Path 'HKLM:\Software\Microsoft\Windows\CurrentVersion\Run' -Name Sekka`）を見る。期待: `sekka-server.exe` が自分の利用者名で動いていて、Run の値が `"C:\Program Files\Sekka\sekka-server.exe"`。
  - `M027-W1-5`: 終わりの画面の案内どおりにして、設定のキーボードと `Win+Space` の一覧を見る。期待: 日本語の下に Sekka が1つ出て選べる（既定の入力方式は変わらない）。
  - `M027-W1-6`: メモ帳で Sekka を選び `Kanji` + Ctrl-J、Enter。期待: その時の第1候補（漢字）が出て Enter で確定し、改行が1つ入る（辞書を手で置いていない）。
  - `M027-W1-7`: Notepad++ の 32 ビット版（入力補完を切ったもの）で同じ。期待: メモ帳と同じ（x86 の TIP が `C:\Program Files (x86)\Sekka` から読み込まれる）。
  - `M027-W1-8`: スタートメニュー → すべてのアプリ → 「Sekka の設定」。期待: 設定のダイアログが開く（管理者の確認は出ない）。何も変えずに閉じる。
  - `M027-W1-9`: サインアウトしてサインインし直し、タスク マネージャーで `sekka-server.exe` が出るのを待ってからメモ帳で `Kanji` + Ctrl-J。期待: `sekka-server.exe` が動いていて（HKLM の Run で起きる。手で起こさない）、最初の打鍵から変換できる。サインインの直後に Windows が Run の起動を遅らせることがある（M025 の HKCU の Run と同じ、出る前の打鍵は英字のまま入り知らせが1回出る）ことを注に書く。
- 「### M027 の先行確認の記録」を「### M026 の記録」の後、「## 前提の記録」の前に足す。項目（`- 項目:` の行、値は空）: `日付:`、`Windows のビルド番号（`winver`）:`、`CI の run の URL（setup.exe を取った run）:`、`UAC の状態:`、`手で入れた版を外したこと（準備 A）:`、`SmartScreen・Defender の反応:`、`各行の合否:`（表の合否の欄に書く）、`気づいたこと:`。「作者の報告をもとに書き写す。」の一文を置く。
- 冒頭の説明の「インストーラ（…）は M027 で足す」は、M027 の最初にインストーラの先行確認を足したことが分かる書き方に直してよい。準備 1〜11、「確認の表」（M023）、「M024 の確認の表」・「M025 の確認の表」・「M025 の IMM32 の確認の表」・「M026 の SandS の先行確認」・「M026 の確認の表」、「### M023 の記録」〜「### M026 の記録」、「## 前提の記録」の中身は1バイトも変えない（準備と M023 の節と前提の記録の書き直しは T008）。

## Interface contract


- 手順書の形（T004 が定義し、T005 が埋める。T008・T009 は変えない）: 見出し `## M027 のインストーラの先行確認`（列は `| id | 手順 | 期待 | 合否 | 備考 |`、id は `M027-W1-1`〜`M027-W1-9` の9行、合否と備考は空、節の中に `##`・`###` の見出しが無い）と、見出し `### M027 の先行確認の記録`（`- 日付:`・`- Windows のビルド番号（`winver`）:`・`- CI の run の URL…:`・`- UAC の状態:`・`- 手で入れた版を外したこと…:`・`- SmartScreen・Defender の反応:`・`- 各行の合否:`・`- 気づいたこと:` の行、値は空）。
- setup.exe（T002 が定義し、T004・T007・T008 が使う）: `windows-sekka/installer/sekka.iss` から作る `sekka-<windows-sekka の版>-setup.exe`（いまは `sekka-0.1.0-setup.exe`）、artifact `windows-sekka-setup`。配置は `{app}` = `{commonpf64}\Sekka`（`C:\Program Files\Sekka`。`sekka_tip.dll`・`sekka-server.exe`・`sekka-settings.exe`・`master-dict.db`・`LICENSE`・`DICTIONARY`）と、x86 の TIP の `{commonpf32}\Sekka`（`C:\Program Files (x86)\Sekka`。`sekka_tip.dll`）。HKLM の Run の値の名前は `Sekka`。スタートメニューの項目の名前は「Sekka の設定」。T004・T008 の手順書がこの名前を書く。

## Intent coverage

- SC1

## Acceptance criteria

1. SC1（setup.exe のインストーラの surface の walkthrough）: 手順書に「## M027 のインストーラの先行確認」があり、準備 A（手で入れた版を外す: x64 と x86 の `regsvr32 /u`、HKCU の Run の `Remove-ItemProperty`、ファイルの削除、`%APPDATA%\Sekka` は残す、E1）・準備 B（artifact `windows-sekka-setup`、`Unblock-File`、SmartScreen、UAC が切れていること〔E3〕）・学習の注・フォーカスの注を表の前に置き、`M027-W1-1`〜`M027-W1-9` の9行がライセンスの画面・配置（LICENSE・DICTIONARY を含む）・サーバの起動と HKLM の Run・入力方式の一覧・メモ帳と Notepad++ の変換（その時の第1候補）・スタートメニューの「Sekka の設定」・サインインし直しの期待を書く。「### M027 の先行確認の記録」の欄がある。M024〜M026 の節と記録は base ed6ed2c から変わらない。

## Verify

```bash
set -e; export LC_ALL=C; B=ed6ed2c1a6d3a88ae0b8926588b98b47ea1404c7; F=windows-sekka/docs/manual-check.md ; test -f "$F"; O="$(git show "$B:$F")"; N="$(cat "$F")"; part() { awk -v h="$1" '$0==h{p=1;print;next} p&&/^##+ /{exit} p{print}'; }; for h in "## M024 の確認の表" "## M025 の確認の表" "## M025 の IMM32 の確認の表" "## M026 の SandS の先行確認" "## M026 の確認の表" "### M024 の記録" "### M025 の記録" "### M026 の先行確認の記録" "### M026 の記録"; do [ "$(printf '%s\n' "$O" | part "$h")" = "$(printf '%s\n' "$N" | part "$h")" ] || { echo "section changed: $h"; exit 1; }; done; S="$(printf '%s\n' "$N" | part "## M027 のインストーラの先行確認")"; [ -n "$S" ] || { echo "no installer early table"; exit 1; }; for k in 'setup.exe' 'windows-sekka-setup' 'Unblock-File' 'regsvr32' 'SysWOW64' 'Remove-ItemProperty' 'HKLM' 'LICENSE' 'DICTIONARY' 'Program Files (x86)' 'sekka-server.exe' 'その時の第1候補' 'Notepad++' 'Sekka の設定' 'サインイン' 'GPL-3.0-or-later' 'UAC'; do printf '%s\n' "$S" | grep -qF -- "$k" || { echo "early table lacks $k"; exit 1; }; done; for i in 1 2 3 4 5 6 7 8 9; do printf '%s\n' "$S" | grep -qE "^\| *M027-W1-${i} *\|" || { echo "early table lacks M027-W1-$i"; exit 1; }; done; [ "$(printf '%s\n' "$S" | grep -cE '^\| *M027-W1-')" -eq 9 ] || { echo "early table must have exactly 9 rows"; exit 1; }; R="$(printf '%s\n' "$N" | part "### M027 の先行確認の記録")"; for k in '日付:' 'Windows のビルド番号' 'CI の run の URL' 'UAC の状態' '手で入れた版を外したこと' 'SmartScreen' '各行の合否' '気づいたこと'; do printf '%s\n' "$R" | grep -qF -- "$k" || { echo "early record lacks $k"; exit 1; }; done; printf '%s\n' "$N" | awk '/^## M026 の確認の表$/{a=NR} /^## M027 のインストーラの先行確認$/{b=NR} /^## 記録欄$/{c=NR} /^### M026 の記録$/{d=NR} /^### M027 の先行確認の記録$/{e=NR} /^## 前提の記録$/{f=NR} END{exit !(a && a<b && b<c && c<d && d<e && e<f)}' || { echo "M027 early sections are out of place"; exit 1; }; echo ok
```
<!-- M024〜M026 の節と記録が milestone の base ed6ed2c のまま、先行確認の表（ちょうど9行）と記録の欄があることだけを見る。合否の列と記録の値、準備・M023 の節・前提の記録は見ない（T005 が埋めても、T008 が準備と M023 の注記と M027 の表を足しても落ちない、LESSONS 022）。 -->

Heavy: no

## Log

- 2026-12-12 — created by planner
- 2026-12-12 — build_T004: `windows-sekka/docs/manual-check.md` に「## M027 のインストーラの先行確認」（前書き、準備 A〔Stop-Process・HKCU の Run の Remove-ItemProperty・x64 と SysWOW64 の regsvr32 /u・サインインし直し・Remove-Item・Test-Path、%APPDATA%\Sekka は残す〕、準備 B〔artifact windows-sekka-setup・Unblock-File・SmartScreen・UAC が切れていること E3〕、学習の注、フォーカスの注、表 M027-W1-1〜M027-W1-9、注）を「## M026 の確認の表」の後・「## 記録欄」の前に、「### M027 の先行確認の記録」（値は空）を「### M026 の記録」の後・「## 前提の記録」の前に足した。冒頭の説明の M027 の一文に先行確認を足した。終わりの画面の案内文・スタートメニュー名・設定のダイアログの「閉じる」は sekka.iss と settings.rc に合わせた。M024〜M026 の節と記録・準備・M023 の節・前提の記録は変えていない。Verify（dispatch_driver verify）: pass（stdout `ok`）。
- 2026-12-12 — orchestrator Verify (sidecar gsd-path-verify/task-t004-verify): pass, exit 0; output tail:
  ```
  ok
  ```
