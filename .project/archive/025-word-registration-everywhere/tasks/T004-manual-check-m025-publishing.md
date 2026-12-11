---
id: T004
title: 手順書に x86 の TIP の置き方と 32 ビットの regsvr32・HKCU の Run への登録・ストアアプリの選び方と記録の欄・M025 の確認の表（単語登録・共有・32 ビット・ストアアプリ・永続）を足し、PUBLISHING.md の版上げの注に windows-sekka/Cargo.lock を足す
wave: 2
deps: [T001, T002, T003]
status: done
agent: build_T004
base: 26de362057a211c5d122a93c57747d8f59c6750e
worktree: null
task_branch: null
files:
  - windows-sekka/docs/manual-check.md
  - PUBLISHING.md
---

# T004 — 手順書の M025 の確認の表と準備、PUBLISHING.md の版上げの注

## Context

4つの surface（メモ帳・Edge・Notepad++ の 32 ビット版・AppContainer のストアアプリ）は作者の Windows 11 / x64 の仮想環境（WinBoat、UAC が切れていてアプリは High）でしか見られず、その walkthrough は手順書 `windows-sekka/docs/manual-check.md` の打鍵と期待結果の表と記録欄で行う（憲章 II、SYNTHESIS「手確認」）。手順書は今、M023 の「確認の表」・「M024 の確認の表」・「M023 の記録」・「M024 の記録」・「前提の記録」を持ち、準備は x64 の TIP とサーバを `C:\Program Files\Sekka\` に置いて `regsvr32` で登録する形だけ（`manual-check.md:16-106`）。M025 では、x86 の TIP（T001: artifact `windows-sekka-x86`、`C:\Program Files (x86)\Sekka\`、`%SystemRoot%\SysWOW64\regsvr32.exe`、`%ProgramW6432%\Sekka\sekka-server.exe` を起こす）、ログオン時の起動を手で HKCU の Run に登録する前倒し（INTENT 問い 3 (a)、HKLM の Run は M027 のインストーラ）、ストアアプリの選び方（付箋 → フィードバック Hub の検索欄 → Microsoft Store の検索欄の順に試し、Process Explorer の Integrity 列が AppContainer で LPAC でなく文字を自由に打てる最初のもの、問い 6 (a)）と Notepad++ 8.9.9.1 の 32-bit x86 版、単語登録の表示（T003）・共有と永続（T002）の確認の行を足す。手順書の期待は libsekka の実の動き（T002 の `windows-sekka/server/tests/registration.rs` の打鍵列）と突き合わせて書き（LESSONS 023）、学習で第1候補が変わるので「その時の第1候補」の相対の書き方で書き、表の前に学習の注を置く（LESSONS 024）。並べて、DOCS-AUDIT の Remediation queue #1（User rulings #1 fix-doc）: `PUBLISHING.md:115` の版上げの注が、`tools/bump_version.py libsekka` が `windows-sekka/Cargo.lock` の `sekka` の版も書き換えること（`tools/bump_version.py:9-13`）を書いていないのを直す。

## Approach

- `windows-sekka/docs/manual-check.md`:
  - 冒頭の説明の「単語登録の表示・設定・インストーラはまだ無い」を、単語登録の表示と x86 の TIP は M025 で足した（確かめるのは「M025 の確認の表」）、設定は M026・インストーラは M027 の書き方に直す。
  - 準備に足す（既存の手順の番号と中身は、x86 の TIP・HKCU の Run・アプリの用意を足すのに要るところだけ直す）:
    - バイナリ: 同じ CI の run から artifact `windows-sekka-x64`（x64 の `sekka_tip.dll`・`sekka-server.exe`）と `windows-sekka-x86`（x86 の `sekka_tip.dll`）を取り、TIP（2つ）とサーバを必ず同じ run から入れ替える。M025 でプロトコルが版 3 になり、版 2 の TIP・サーバとは話せない（版が違うとつながらないときと同じ知らせが出て英字がそのまま入る）。
    - 置く: x86 の `sekka_tip.dll` を `C:\Program Files (x86)\Sekka\` に置き、`Unblock-File` する。x64 の3つは今のとおり `C:\Program Files\Sekka\`。x86 の TIP はサーバが居ないとき `%ProgramW6432%\Sekka\sekka-server.exe`（＝ `C:\Program Files\Sekka\sekka-server.exe`）を起こす。
    - 登録と削除: x86 の TIP は管理者のコマンドプロンプトで `%SystemRoot%\SysWOW64\regsvr32.exe "C:\Program Files (x86)\Sekka\sekka_tip.dll"`（削除は `/u`）。x64 の TIP は今のとおり。同じ CLSID・同じプロファイルなので、一覧の Sekka は1つのまま。
    - ログオン時の起動（HKCU の Run）: 自分の利用者の `HKCU\Software\Microsoft\Windows\CurrentVersion\Run` に値（例: 名前 `Sekka`、データ `"C:\Program Files\Sekka\sekka-server.exe"`）を登録する手順（例: 一般ユーザーのコマンドプロンプトで `reg add "HKCU\Software\Microsoft\Windows\CurrentVersion\Run" /v Sekka /t REG_SZ /d "\"C:\Program Files\Sekka\sekka-server.exe\"" /f`）と、外す手順（`reg delete ... /v Sekka /f`）。管理者の権限・HKLM・サービス・タスクスケジューラは使わない（N7）。HKLM の Run への登録は M027 のインストーラで、そのときはこの HKCU の値を外す、と注に書く（サーバは利用者ごとの mutex で1つだけなので二重に起きても1つ）。M025 の手確認はこの登録をした状態で行う。
    - アプリの用意: Notepad++ 8.9.9.1 の 32-bit x86 版を入れ、タスクマネージャの詳細の「プラットフォーム」（または「アーキテクチャ」）列で 32 ビットと出ることを確かめる。ストアアプリは付箋 → フィードバック Hub の検索欄 → Microsoft Store の検索欄の順に試し、Process Explorer（Sysinternals）の Integrity 列が `AppContainer` で（LPAC でない）、Sekka で文字を自由に打てる最初のものを選ぶ。選んだアプリの名前と Integrity 列の値を記録欄に書く。どれも当てはまらなければ、その結果を記録欄に書いて止める（作者が判断する）。
  - 「## M025 の確認の表」を「## M024 の確認の表」の後、「## 記録欄」の前に足す。表の前に、学習の注（確定は学習されて同じ読みの第1候補が変わる、登録した語は次にその読みを変換したときの第1候補になる、表を上から順に打つと前の行の確定が後の行の第1候補を変える、そのため期待は「その時の第1候補」で書く）と、「辞書に無い読み」で登録に入れる打ち方（T002 の `registration.rs` が確かめた打鍵列から写す）を置く。行の id と中身（期待は fcitx5-sekka の README の単語登録の節 `fcitx5-sekka/README.md:108-126` と T002・T003 のテストで確かめた値から書く。列は既存の表と同じ「id・手順・期待・合否・備考」で、合否と備考は空）:
    - `M025-SC1-1`: メモ帳で辞書に無い読みを変換して Ctrl-R、語を打って Enter、同じ読みの Ctrl-J。期待: composition に読み（入力中の下線）、ポップアップにプロンプトの行（libsekka のまま `<読み>登録 ` の形）と語とカーソルの行、Enter で登録と語の確定、Ctrl-J で登録した語がその時の第1候補。
    - `M025-SC1-2`・`M025-SC1-3`: 登録の途中の Esc・Ctrl-G で、Ctrl-R を押す直前の表示（その時の第1候補）に戻る。
    - `M025-SC1-4`: 登録中に Alt+Tab で別のアプリへ移って戻る。期待: 何も確定・登録されず、メモ帳に読みが残らない（TIP が終えた composition の読みは消える）、その読みの Ctrl-J に組み立てていた語が出ない。アプリが自分で composition を終えた場合に読みが残るのは許す、と注に書く。
    - `M025-E1`: Ctrl-R の直後（語が空）も composition の読みが残り、ポップアップにプロンプトと空の語（カーソル）が出る。
    - `M025-E2`: 組み立てている途中の Ctrl-R（入れ子）で、ポップアップのプロンプトと語がいちばん内側の段のものになり、Enter・Esc で1段ずつ外へ戻る。
    - `M025-E3`: 語が空のままの Enter と、送り仮名付きの変換（`OkonaU` + Ctrl-J）での Ctrl-R が fcitx5-sekka の README と同じ結果（Ctrl-R は何もしない）。
    - `M025-SC2-1`〜`M025-SC2-4`: メモ帳で登録・学習した語と順が Edge・Notepad++ の 32 ビット版・選んだストアアプリの同じ読みの Ctrl-J に出る、逆にストアアプリと Notepad++ で登録した語がメモ帳に出る（Surface contract の Edge の walkthrough）。
    - `M025-SC3-1`〜`M025-SC3-3`: Notepad++ の 32 ビット版と選んだストアアプリで M023 の打鍵表（「確認の表」の SC3-1〜SC3-4 と同じ打鍵、期待はその時の第1候補で書く）がメモ帳と同じ結果になり、Notepad++ でプリエディットがある状態の Tab・無い状態の Ctrl-S・Alt-F が届く。
    - `M025-E9`: タスクマネージャで `sekka-server.exe` を終了させ、Notepad++ の 32 ビット版で最初に打つ。期待: 最初の打鍵は素通しで知らせが1回出て、x86 の TIP が 64 ビットのサーバを起こし（タスクマネージャで `sekka-server.exe` が戻る）、続く打鍵で変換できる。
    - `M025-SC4-1`: 登録・学習の後、確定から1秒以上待って（sled の背景の書き出し、約 500ms）サーバを終了させ、メモ帳から打ってサーバを起こし直すと、登録した語と学習した順が残っている。止める直前（約 500ms）の学習は失われうる、と注に書く（INTENT Constraints）。
    - `M025-SC4-2`・`M025-SC4-3`: サインアウトしてサインインし直した後に登録した語と学習した順が残っている、サインインし直した直後に最初にストアアプリで打っても変換できる（HKCU の Run で起きたサーバ）。
    - `M025-SC5-1`・`M025-SC5-2`: 選んだストアアプリの名前と Process Explorer の Integrity 列（AppContainer、LPAC でない）、Notepad++ 8.9.9.1 の 32-bit x86 版がタスクマネージャで 32 ビットと出ることを記録欄に書く。
  - 「### M025 の記録」を「### M024 の記録」の後、「## 前提の記録」の前に足す。項目: 日付、Windows のビルド番号（`winver`）、CI の run の URL（`windows-sekka-x64` と `windows-sekka-x86` を同じ run から取ったこと）、選んだストアアプリの名前と Integrity 列の値（試した順と、当てはまらなかったものの理由）、Notepad++ の版と 32 ビットであること（タスクマネージャの列）、HKCU の Run に登録したこと、確かめた PR、各行の合否（「M025 の確認の表」の合否の欄に書く、表ごと PR に貼る）、気づいたこと。値は空のまま（作者が記入し、T005 が書き写す）。「作者が記入する。同じ内容を PR のコメントにも貼る。M023・M024 の記録は消さずに残す。」の一文を置く。
  - 「確認の表」（M023）・「M024 の確認の表」・「M023 の記録」・「M024 の記録」・「前提の記録」の中身は1バイトも変えない（M023・M024 の確かめの証拠）。
  - N7（judgment、SC4）: Must not「ログオン時の起動の手順が、管理者の権限や他の利用者の設定（HKLM）を要する・変える」。Detail「手順書のログオン時の起動の登録が HKCU の Run だけで、HKLM・サービス・タスクスケジューラを使わないことを最終レビューが手順書で確かめる（HKLM の Run は M027 のインストーラ）」。
- `PUBLISHING.md`: 115 行の `# libsekka の版を上げる（Cargo.toml・Cargo.lock。マイナー以上が変わるときは SONAME の箇所も）` の注に、`windows-sekka/Cargo.lock` の `sekka` の版も書き換わることを足す（コメントの1行のまま書くか、直後の箇条に1行足すかは coder が決めるが、`python3 tools/bump_version.py libsekka` の直前のコメントの行に `windows-sekka/Cargo.lock` の字面が入ること）。ほかの節は変えない。

## Interface contract

- CI の artifact（T001 が作り、T004 の手順書が書く）:
  - `windows-sekka-x86`: `sekka_tip.dll` 1つ（`i686-pc-windows-msvc`・release・`+crt-static`、x64 の TIP と同じ CLSID `e33736e7-1f00-45e5-a275-ba13bcdbd607`・同じ profile・同じファイル名）。
  - `windows-sekka-x64`: 今のまま（x64 の `sekka_tip.dll`・`sekka-server.exe`・テスト用の exe）。
- 置き場所と登録（T004 が手順書に書く前提）: x86 の TIP は `C:\Program Files (x86)\Sekka\sekka_tip.dll` に置き、`%SystemRoot%\SysWOW64\regsvr32.exe` で登録・`/u` で削除する。x64 の TIP とサーバは今のとおり `C:\Program Files\Sekka\`。
- サーバの起こし方: サーバに届かず、AppContainer でも Low でもない TIP のうち、x86 の TIP は `%ProgramW6432%\Sekka\sekka-server.exe`（通常 `C:\Program Files\Sekka\sekka-server.exe`）を起こし、x64 の TIP は自分の DLL と同じフォルダの `sekka-server.exe` を起こす。
- 手順書の形（T004 が定義し、T005 が埋める）: 見出し `## M025 の確認の表`（列は `| id | 手順 | 期待 | 合否 | 備考 |`、id は `M025-SC1-1`・`M025-SC1-2`・`M025-SC1-3`・`M025-SC1-4`・`M025-E1`・`M025-E2`・`M025-E3`・`M025-SC2-1`・`M025-SC2-2`・`M025-SC2-3`・`M025-SC2-4`・`M025-SC3-1`・`M025-SC3-2`・`M025-SC3-3`・`M025-E9`・`M025-SC4-1`・`M025-SC4-2`・`M025-SC4-3`・`M025-SC5-1`・`M025-SC5-2` の20行で、合否と備考は空）と、見出し `### M025 の記録`（`- 日付:`・`- Windows のビルド番号（`winver`）:`・`- CI の run の URL…:`・`- 選んだストアアプリ…:`・`- Notepad++…:` などの `- 項目:` の行、値は空）。

## Intent coverage

- SC1
- SC2
- SC3
- SC4
- SC5

## Acceptance criteria

1. SC1（手確認の walkthrough）: 手順書に「## M025 の確認の表」があり、学習の注（「その時の第1候補」）を表の前に置き、`M025-SC1-1`〜`M025-SC1-4`・`M025-E1`・`M025-E2`・`M025-E3` の行が、読み（composition）・プロンプトと組み立て中の語（ポップアップ）、登録の確定、Esc・Ctrl-G の取消、登録中のフォーカスの移動（何も登録・確定されず読みが消える、アプリが終えた場合は残ってよい）、空の語、入れ子、送り仮名付きの Ctrl-R の期待を fcitx5-sekka の README の単語登録の手順と T002・T003 のテストで確かめた値で書く。
2. SC2（手確認の walkthrough）: `M025-SC2-1`〜`M025-SC2-4` の行が、メモ帳で登録・学習した語と順が Edge・Notepad++ の 32 ビット版・選んだストアアプリに出ること、ストアアプリと Notepad++ の 32 ビット版で登録した語がメモ帳に出ることの期待を書く。
3. SC3（手確認の walkthrough）: 準備に x86 の TIP の取り方（artifact `windows-sekka-x86`）・置き場所（`C:\Program Files (x86)\Sekka\`）・32 ビットの `regsvr32`（`SysWOW64`）での登録と削除と、x86 の TIP が `%ProgramW6432%\Sekka\sekka-server.exe` を起こすことがあり、`M025-SC3-1`〜`M025-SC3-3`・`M025-E9` の行が Notepad++ の 32 ビット版と選んだストアアプリの打鍵表・素通しのキー・サーバを止めて Notepad++ で最初に打ったときの起こしの期待を書く。
4. SC4（手確認の walkthrough）: 準備に HKCU の Run（`HKCU\Software\Microsoft\Windows\CurrentVersion\Run`）への `sekka-server.exe` の登録と外し方があり、HKLM・サービス・タスクスケジューラ・管理者の権限を使わない（N7）。`M025-SC4-1`〜`M025-SC4-3` の行が、確定から1秒以上待ってサーバを止めて起こし直した後とサインインし直した後に登録した語と学習した順が残ること、サインインし直した直後に最初にストアアプリで打っても変換できることの期待と、止める直前の約 500ms の学習が失われうる注を書く。
5. SC5（手確認の walkthrough）: 準備にストアアプリの選び方（付箋 → フィードバック Hub の検索欄 → Microsoft Store の検索欄、Process Explorer の Integrity 列が AppContainer で LPAC でない）と Notepad++ 8.9.9.1 の 32-bit x86 版を 32 ビットと確かめる方法（タスクマネージャ）があり、`M025-SC5-1`・`M025-SC5-2` の行と「### M025 の記録」の欄（日付・Windows のビルド番号・CI の run の URL・選んだストアアプリと Integrity 列・Notepad++ の版と 32 ビット）がある。「確認の表」（M023）・「M024 の確認の表」・「M023 の記録」・「M024 の記録」・「前提の記録」は base 1b25f33 から変わらない。
6. DOCS-AUDIT #1（fix-doc）: `PUBLISHING.md` の `python3 tools/bump_version.py libsekka` の直前の注の行が、`windows-sekka/Cargo.lock` の `sekka` の版も書き換わることを書き、それが `tools/bump_version.py` の docstring（`windows-sekka/Cargo.lock` の書き換え）と一致する。

## Verify

```bash
set -e; export LC_ALL=C; test -f windows-sekka/docs/manual-check.md && B=1b25f3307bc63c315d7e5a6c95a96df44382f93e; F=windows-sekka/docs/manual-check.md; O="$(git show "$B:$F")"; N="$(cat windows-sekka/docs/manual-check.md)"; part() { awk -v h="$1" '$0==h{p=1;print;next} p&&/^##+ /{exit} p{print}'; }; for h in "## 確認の表" "## M024 の確認の表" "### M023 の記録" "### M024 の記録" "## 前提の記録"; do [ "$(printf '%s\n' "$O" | part "$h")" = "$(printf '%s\n' "$N" | part "$h")" ] || { echo "section changed: $h"; exit 1; }; done; S="$(printf '%s\n' "$N" | part "## M025 の確認の表")"; [ -n "$S" ] || { echo "no M025 table"; exit 1; }; printf '%s\n' "$S" | grep -qF '学習' && printf '%s\n' "$S" | grep -qF 'その時の第1候補' || { echo "no learning note in the M025 table"; exit 1; }; for id in M025-SC1-1 M025-SC1-2 M025-SC1-3 M025-SC1-4 M025-E1 M025-E2 M025-E3 M025-SC2-1 M025-SC2-2 M025-SC2-3 M025-SC2-4 M025-SC3-1 M025-SC3-2 M025-SC3-3 M025-E9 M025-SC4-1 M025-SC4-2 M025-SC4-3 M025-SC5-1 M025-SC5-2; do printf '%s\n' "$S" | grep -qE "^\| *${id} *\|" || { echo "M025 table lacks $id"; exit 1; }; done; [ "$(printf '%s\n' "$S" | grep -cE '^\| *M025-')" -eq 20 ] || { echo "M025 table must have exactly 20 rows"; exit 1; }; R="$(printf '%s\n' "$N" | part "### M025 の記録")"; for k in '日付:' 'Windows のビルド番号' 'CI の run の URL' 'ストアアプリ' 'Integrity' 'Notepad++'; do printf '%s\n' "$R" | grep -qF -- "$k" || { echo "M025 record lacks $k"; exit 1; }; done; printf '%s\n' "$N" | awk '/^## M024 の確認の表$/{a=NR} /^## M025 の確認の表$/{b=NR} /^## 記録欄$/{c=NR} /^### M024 の記録$/{d=NR} /^### M025 の記録$/{e=NR} /^## 前提の記録$/{f=NR} END{exit !(a<b && b<c && c<d && d<e && e<f)}' || { echo "M025 sections are out of place"; exit 1; }; for k in 'windows-sekka-x86' 'Program Files (x86)\Sekka' 'SysWOW64\regsvr32' 'ProgramW6432' 'HKCU\Software\Microsoft\Windows\CurrentVersion\Run' 'Notepad++ 8.9.9.1' '付箋' 'フィードバック Hub' 'Microsoft Store' 'Process Explorer' 'LPAC' 'M026' 'M027'; do grep -qF -- "$k" "$F" || { echo "manual-check.md lacks: $k"; exit 1; }; done; ! grep -nE 'HKLM\\[^ ]*\\Run|HKEY_LOCAL_MACHINE\\[^ ]*\\Run|schtasks|Register-ScheduledTask|New-Service|sc(\.exe)? +create' "$F" || { echo "logon start must use HKCU Run only (N7)"; exit 1; }; ! grep -nF 'Program Files (x86)\Sekka\sekka-server.exe' "$F" || { echo "the server is 64-bit only"; exit 1; }; C="$(grep -B1 -F 'python3 tools/bump_version.py libsekka' PUBLISHING.md | head -1)"; printf '%s\n' "$C" | grep -qE '^# ' && printf '%s\n' "$C" | grep -qF 'windows-sekka/Cargo.lock' || { echo "PUBLISHING.md bump note lacks windows-sekka/Cargo.lock"; exit 1; }; sed -n '1,20p' tools/bump_version.py | grep -qF 'windows-sekka/Cargo.lock' || { echo "bump_version.py no longer rewrites windows-sekka/Cargo.lock"; exit 1; }; echo ok
```
<!-- fix-doc の確かめ（DOCS-AUDIT #1 の主張の再確認）: PUBLISHING.md の版上げのコマンドの直前の注の行が windows-sekka/Cargo.lock を書き、tools/bump_version.py の docstring がその書き換えを書くこと。手順書は、M023・M024 の部分と前提の記録が milestone の base 1b25f33 のまま、M025 の表と記録の欄があること、合否の列と記録の値は見ない（T005 が埋めても落ちない、LESSONS 022）。 -->

Heavy: no

## Log

- 2026-12-10 — created by planner
- 2026-12-10 — build_T004: manual-check.md に準備（x64・x86 の artifact を同じ run から、プロトコル版 3、x86 の TIP を `C:\Program Files (x86)\Sekka\` に置き `%SystemRoot%\SysWOW64\regsvr32.exe` で登録・削除、`%ProgramW6432%\Sekka\sekka-server.exe` を起こすこと、準備 7 HKCU の Run の reg add／reg query／reg delete〔HKLM・サービス・タスクスケジューラ不使用、HKLM の Run は M027〕、準備 8 Notepad++ 8.9.9.1 32-bit x86 とストアアプリの選び方〔付箋 → フィードバック Hub → Microsoft Store、Process Explorer の Integrity 列 AppContainer・LPAC でない〕）と「## M025 の確認の表」（学習の注・前提・20行、合否と備考は空）・「### M025 の記録」（値は空）を足し、冒頭の説明を M025/M026/M027 に直した。M023・M024 の表と記録・前提の記録は不変。辞書に無い読みは SKK-JISYO.L（固定コミット、SHA256 一致）に見出しが無いことを確かめた いしび・いしか・いしいし・ひいし を使い、打鍵列は registration.rs（begin・入れ子・Esc の段戻り・空の Enter・OkonaU・focus reset）と libsekka の finish_registration／begin_registration に合わせた。PUBLISHING.md の版上げの注の行に windows-sekka/Cargo.lock の sekka の版を足した。Verify（dispatch_driver verify）: pass（ok）。
- 2026-12-09 — orchestrator Verify (sidecar gsd-path-verify/task-t004-verify): pass, exit 0; output tail:
  ```
  ok
  ```
