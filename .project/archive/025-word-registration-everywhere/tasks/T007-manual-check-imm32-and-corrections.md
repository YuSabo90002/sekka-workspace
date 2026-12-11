---
id: T007
title: 手順書の32ビットの regsvr32・HKCU の Run を PowerShell の書き方に直し、LPAC の見分け方（C4）と M025-SC4-2 の期待（C2）を直し、診断アプリの準備と「M025 の IMM32 の確認の表」・再確認の記録の欄を足す
wave: 3
deps: [T005, T006]
status: done
agent: build_T007
base: 0081ba2264bf4b16fedd22cdca4a8283ad590e23
worktree: null
task_branch: null
files:
  - windows-sekka/docs/manual-check.md
---

# T007 — 手順書の直しと IMM32 の確認の表

## Context

作者の1回目の手確認（PR #28 のコメント、2026-12-10、Windows 26200.10248）で、手順書 `windows-sekka/docs/manual-check.md`（wave 2 の T004 が M025 の準備・表・記録欄を足した）に次が分かった。
- 準備 5 の x86 の TIP の登録 `%SystemRoot%\SysWOW64\regsvr32.exe …` と準備 7 の `reg add … /d "\"C:\Program Files\Sekka\sekka-server.exe\"" /f` はコマンドプロンプトの書き方で、PowerShell ではそのまま打てない（`reg add` の `\"` は構文エラー）。作者は PowerShell の `& "$env:SystemRoot\SysWOW64\regsvr32.exe" "C:\Program Files (x86)\Sekka\sekka_tip.dll"` と `Set-ItemProperty -Path 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run' -Name Sekka -Value '"C:\Program Files\Sekka\sekka-server.exe"'` で行い、`Get-ItemProperty -Path 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run' -Name Sekka | Select-Object -ExpandProperty Sekka` で `"C:\Program Files\Sekka\sekka-server.exe"` と出ることを確かめた。
- 準備 8 と `M025-SC5-1` の LPAC の見分け方（プロパティの Security のタブのグループに ALL APPLICATION PACKAGES があれば LPAC でない）は誤り: そのグループはトークンのグループには出ない（INTENT C4）。SC5 の確かめ方は「Process Explorer の Integrity 列が AppContainer で、そのアプリで Sekka の変換ができること（サーバのパイプは AppContainer に ALL APPLICATION PACKAGES〔AC〕だけを許すので、LPAC のアプリはつながれない）」に直った。付箋（`Microsoft.Notes.exe`）がこれで当てはまった。
- `M025-SC4-2`（サインインし直した直後に最初にストアアプリで打つ）が否: Windows の Run の起動の遅延でサーバが未起動で知らせが出た（待てば出ない）。INTENT C2 で SC4・E11 を「Run でサーバが起きていれば最初の打鍵から変換でき、知らせは出ない。Run の起動の遅延の間（サーバが起きる前）に打った打鍵は、英字のまま入り知らせが1回出る」に直した。遅延の無い起こし方は M027。
- `M025-SC3-1` が否（Notepad++ の 32 ビット版で Enter は確定するが改行が入らない、Tab は届く）。wave 3 の T005 が IMM32 互換の文脈（CUAS）に限り、libsekka が「確定してから素通し」と判定したキーを Test 段で確定して FALSE を返すよう直し、T006 が IMM32 の診断アプリ `sekka-imm-probe.exe` を足す。作者はその artifact で再確認する。
- `M025-SC1-4` は合（備考: Alt+Tab でメモ帳が自分で composition を終え、読みを確定して残した。許す場合）。直しは後の milestone。
- 前提 A8（Defender・SmartScreen）: x86 の TIP を足した M025 の置き方・登録・初めての起動で、警告も隔離も出なかった。「## 前提の記録」の表は M023 の証拠として base のまま変えない決まり（T004 の Verify）なので、M025 の A8 は「### M025 の記録」に置く。

## Approach

- 変えてよいのは準備（1〜8 の M025 で足した・直す部分と、新しい準備 9）、冒頭の説明の M025 の文、「## M025 の確認の表」の前書き・`M025-SC4-2` と `M025-SC5-1` の手順と期待・表の後の注、新しい節「## M025 の IMM32 の確認の表」、「### M025 の記録」の項目。「## 確認の表」（M023）・「## M024 の確認の表」・「### M023 の記録」・「### M024 の記録」・「## 前提の記録」は1バイトも変えない。M025 の表の合否・備考の列は空のまま（T008 が埋める）。「## M025 の確認の表」の行の数（20行）と id は変えない（T004 の Verify）。
- 準備 5: x86 の TIP の登録と削除を、管理者の PowerShell の `& "$env:SystemRoot\SysWOW64\regsvr32.exe" "C:\Program Files (x86)\Sekka\sekka_tip.dll"`（削除は同じ形で `/u` を付ける）に直す。x64 の TIP の `regsvr32 "C:\Program Files\Sekka\sekka_tip.dll"` は PowerShell でもそのまま打てるので、管理者の PowerShell でもよいと書く。コマンドプロンプトの `%SystemRoot%\…` の書き方は残さない（PowerShell の方だけにする）。
- 準備 7: HKCU の Run への登録・確かめ・外し方を、一般ユーザーの PowerShell（管理者として実行しない）の `Set-ItemProperty -Path 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run' -Name Sekka -Value '"C:\Program Files\Sekka\sekka-server.exe"'`、`Get-ItemProperty -Path 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run' -Name Sekka | Select-Object -ExpandProperty Sekka`（出力が `"C:\Program Files\Sekka\sekka-server.exe"`）、`Remove-ItemProperty -Path 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run' -Name Sekka` に直す。`reg add`・`reg query`・`reg delete` の書き方は残さない。キーの名前 `HKCU\Software\Microsoft\Windows\CurrentVersion\Run` は説明の文に残す（T004 の Verify の字面）。注に、サインインの直後は Windows が Run の起動を遅らせることがあり、サーバが起きる前に打った打鍵は英字のまま入り知らせが1回出ること、タスク マネージャーの詳細に `sekka-server.exe` が出てから打てば最初の打鍵から変換できること、遅延の無い起こし方は M027 のインストーラで決めることを書く（INTENT C2）。HKLM の Run への登録は M027 のインストーラで、そのときはこの HKCU の値を `Remove-ItemProperty` で外す、に直す。
- 準備 8: LPAC の見分け方を INTENT C4 のとおりに直す: Process Explorer の Integrity 列が `AppContainer` で、そのアプリで Sekka の変換ができる（`Kanji` + Ctrl-J・Enter が入る）こと。サーバのパイプは AppContainer に ALL APPLICATION PACKAGES（AC）だけを許すので、変換できれば LPAC でない。プロパティの Security のタブで見分ける書き方は消す（そのグループはトークンのグループには出ない、と注に書いてよいが「Security のタブ」で確かめさせない）。
- 準備 9（新しい節 `### 9. IMM32 の診断アプリ`）: T006 の Interface contract の診断アプリの取り方（同じ run の artifact `windows-sekka-x86` に `sekka_tip.dll` と並ぶ `sekka-imm-probe.exe`。登録・インストールは要らず、好きなフォルダに置いて `Unblock-File` し、ダブルクリックで起こす。窓のタイトル `Sekka IMM probe (x86)`）と、窓の読み方（1行目の `text:` は受けた `WM_CHAR` の文字の並びで `<CR>` が Enter の改行・`<TAB>` が Tab、下の行は受けたメッセージで新しいものが下、`WM_KEYDOWN vk=0x0D VK_RETURN` と `WM_KEYDOWN vk=0xE5 VK_PROCESSKEY` の違い、`WM_IME_COMPOSITION … GCS_RESULTSTR` が確定の結果）。診断アプリは窓に出すだけで、ファイル・レジストリ・ネットワークに何も書かないと書く。x64 の同じアプリが `windows-sekka-x64` にもあることは書いてよい。
- 冒頭の説明と「## M025 の確認の表」の前書きの「準備 1〜8」を、診断アプリ（準備 9）は「M025 の IMM32 の確認の表」で使う、に合わせる。
- `M025-SC4-2` の手順と期待を INTENT C2 に合わせる: サインインし直した後、タスク マネージャーの詳細で `sekka-server.exe` が起きたのを見てから最初に選んだストアアプリで `Kanji` + Ctrl-J、Enter を打つと最初の打鍵から変換でき知らせは出ない。サーバが起きる前に打った打鍵は英字のまま入り知らせが1回出る（黙って失敗しない）。期待の文に「遅延」と「知らせが1回」の語を入れる。
- `M025-SC5-1` の手順と期待を INTENT C4 に合わせる: Process Explorer の Integrity 列を見て、そのアプリで変換できたことを確かめる。期待は、選んだストアアプリの名前・Integrity 列が `AppContainer`・そのアプリで変換できた（パイプは AC だけを許すので LPAC でない）ことを記録欄に書いてある。「Security のタブ」と「`ALL APPLICATION PACKAGES` のグループがある」の書き方は消す。
- 新しい節「## M025 の IMM32 の確認の表」を「## M025 の確認の表」（とその注）の後、「## 記録欄」の前に置く。前書きに、wave 3 の直し（IMM32 互換の文脈〔CUAS〕でだけ、確定してから素通しするキーを Test 段で確定してキーをアプリへ届ける）、この表は直しの入った同じ run の artifact で x64 と x86 の TIP・サーバ・診断アプリを入れ替えてから打つこと、Notepad++ の新しいタブ（自動補完の一覧が出ないよう、空のタブで行の頭から）で打つことを書く。列は既存の表と同じ `| id | 手順 | 期待 | 合否 | 備考 |`、合否と備考は空。行はちょうど次の7つ（期待は「その時の第1候補」で書く）:
  - `M025-IMM-1`: Notepad++ の 32 ビット版で `kanji` + Ctrl-J、Enter、`Kanji` + Ctrl-J、Enter。期待: それぞれ確定した語（かんじ、その時の第1候補）の後に改行が1つ入り、次の語は次の行の頭に入る（改行が語の前に入らない、改行が抜けない・二重にならない）。
  - `M025-IMM-2`: Notepad++ の 32 ビット版で `Kanji` + Ctrl-J、Tab。期待: その時の第1候補の後にタブ文字が1つだけ入る（二重にならない）。
  - `M025-IMM-3`: 診断アプリ（x86）の窓で Sekka を選び、`Kanji` + Ctrl-J、Enter。期待: `text:` の行がその時の第1候補の後に `<CR>` が1つ。Enter の押下では、確定の結果（`WM_IME_COMPOSITION … GCS_RESULTSTR` と、その語の `WM_IME_CHAR`・`WM_CHAR`）が先に出て、その後に `WM_KEYDOWN vk=0x0D VK_RETURN` が出る（Enter の押下に `VK_PROCESSKEY` が出ない）。備考に Enter の押下から後のメッセージの行をそのまま書き写す。
  - `M025-IMM-4`: 診断アプリ（x86）で `Kanji` + Ctrl-J、Tab。期待: `text:` がその時の第1候補の後に `<TAB>` が1つ。確定の結果の後に `WM_KEYDOWN vk=0x09 VK_TAB` が1つ。備考に Tab の押下から後の行を書き写す。
  - `M025-IMM-5`: メモ帳で `Kanji` + Ctrl-J、Enter と `Kanji` + Ctrl-J、Tab。期待: 直しの前と同じ（確定の後に改行が1つ、タブ文字が1つ）。
  - `M025-IMM-6`: Edge（SC4-5 のページのテキスト欄）で M025-IMM-5 と同じ打鍵。期待: 同じ。
  - `M025-IMM-7`: 選んだストアアプリ（付箋）で M025-IMM-5 と同じ打鍵。期待: 同じ（1行の欄ならそのアプリの Enter の働き）。
  表の後の注に: 期待どおりでない（改行が語の前に入る・抜ける・二重になる、Tab が二重になる、`VK_PROCESSKEY` が出る）ときは否とし、診断アプリの行を備考に書き写す（その記録で、本番段で食べて同じ窓へ送り返す別の直し方〔案 B〕を相談する）、と書く。
- 再確認の範囲を「## M025 の IMM32 の確認の表」の前書きか注に書く: 直しの後に打ち直すのは、この表の7行と、「M025 の確認の表」の `M025-SC3-1`・`M025-SC3-3`・`M025-SC4-2`・`M025-SC5-1`（期待が変わった・直しが効く行）。ほかの行は1回目の記録のまま。
- 「### M025 の記録」に項目を足す（値は空、T008 が埋める）: `- 前提 A8（Defender・SmartScreen の反応、M025 の置き方・登録・初めての起動で）:`、`- 再確認（IMM32 の直しの後）の日付:`、`- 再確認の CI の run の URL（`windows-sekka-x64` と `windows-sekka-x86`〔診断アプリを含む〕を同じ run から取ったこと）:`、`- 再確認の Windows のビルド番号（`winver`）:`、`- 再確認した行と合否: 「M025 の IMM32 の確認の表」の合否の欄と、「M025 の確認の表」の再確認の行の合否・備考に書く（1回目の否は備考に残す）`、`- 診断アプリの記録: M025-IMM-3・M025-IMM-4 の備考に書く`。既存の `- HKCU の Run に登録したこと（`reg query` の結果）:` は `Get-ItemProperty` の結果に直す。
- judgment の禁止（最終レビューが手順書で確かめる）: N7（SC4）Must not「ログオン時の起動の手順が、管理者の権限や他の利用者の設定（HKLM）を要する・変える」。Detail「手順書のログオン時の起動の登録が HKCU の Run だけで、HKLM・サービス・タスクスケジューラを使わないことを最終レビューが手順書で確かめる（HKLM の Run は M027 のインストーラ）」。PowerShell の書き方も `HKCU:` だけで、`HKLM:`・`New-Service`・`Register-ScheduledTask` を書かない。

## Interface contract

- 診断アプリ（T006 が作り、T007 の手順書が書く）:
  - exe: `sekka-imm-probe.exe`。x86（`i686-pc-windows-msvc`・release・`+crt-static`）を artifact `windows-sekka-x86` に `sekka_tip.dll` と並べて入れ、x64 を artifact `windows-sekka-x64` に入れる。置き場所は自由で、登録・インストールは要らない。引数なしでダブルクリックで起こす。
  - 窓のタイトル: x86 は `Sekka IMM probe (x86)`、x64 は `Sekka IMM probe (x64)`。
  - 窓の中身: 1行目が `text: ` に続けて、受けた `WM_CHAR` の文字を順に並べたもの（`U+000D` は `<CR>`、`U+0009` は `<TAB>`、そのほかの制御文字は `<U+XXXX>`）。2行目から下がメッセージの行で、新しい行が下。1行の形は `<通し番号> <メッセージ名> <中身>`:
    - キーのメッセージ（`WM_KEYDOWN`・`WM_KEYUP`・`WM_SYSKEYDOWN`・`WM_SYSKEYUP`・`WM_IME_KEYDOWN`・`WM_IME_KEYUP`）: `vk=0xHH <VK の名前> scan=0xHH`（key up と繰り返しはその旨を後ろに足してよい）。VK の名前は少なくとも `VK_RETURN`（0x0D）・`VK_TAB`（0x09）・`VK_PROCESSKEY`（0xE5）・`VK_CONTROL`・`VK_SHIFT`・`VK_MENU`・`VK_ESCAPE`・`VK_BACK`、英字は `VK_A` の形、ほかは空。
    - 文字のメッセージ（`WM_CHAR`・`WM_SYSCHAR`・`WM_IME_CHAR`）: `ch=U+XXXX` と、表示できる文字ならその文字。
    - `WM_IME_COMPOSITION`: `lparam=0x… ` と立っている `GCS_*` の名前（少なくとも `GCS_RESULTSTR`・`GCS_COMPSTR`）を `|` でつないだもの。
    - そのほかの `WM_IME_*`: `wparam=0x… lparam=0x…`。
  - メッセージ名は Win32 の名前のまま（`WM_KEYDOWN`・`WM_IME_COMPOSITION` など）。
- 手順書の形（T007 が定義し、T008 が埋める）: 見出し `## M025 の IMM32 の確認の表`（`## M025 の確認の表` の後、`## 記録欄` の前。列は `| id | 手順 | 期待 | 合否 | 備考 |`、id は `M025-IMM-1`〜`M025-IMM-7` の7行で、合否と備考は空）。`### M025 の記録` に T004 の項目に加えて `- 前提 A8…:`・`- 再確認（IMM32 の直しの後）の日付:`・`- 再確認の CI の run の URL…:`・`- 再確認の Windows のビルド番号…:`・`- 再確認した行と合否…`・`- 診断アプリの記録…` の行。`## M025 の確認の表` は T004 の形（20行、id は変えない）のまま。

## Intent coverage

- SC3
- SC4
- SC5

## Acceptance criteria

1. SC3（Notepad++ の 32 ビット版の surface の walkthrough）: 準備 5 の x86 の TIP の登録と削除が PowerShell の `& "$env:SystemRoot\SysWOW64\regsvr32.exe" "C:\Program Files (x86)\Sekka\sekka_tip.dll"` の形で、コマンドプロンプトの `%SystemRoot%\SysWOW64\regsvr32.exe` の書き方が残っていない。準備 9 に診断アプリ `sekka-imm-probe.exe`（artifact `windows-sekka-x86`、窓のタイトル、`text:` の行、`VK_RETURN`・`VK_TAB`・`VK_PROCESSKEY`・`GCS_RESULTSTR` の読み方）がある。「## M025 の IMM32 の確認の表」が「## M025 の確認の表」の後・「## 記録欄」の前にあり、`M025-IMM-1`〜`M025-IMM-7` の7行（Notepad++ の改行の順と数、Tab が二重にならない、診断アプリの Enter と Tab のメッセージの並び、メモ帳・Edge・付箋が変わらない）と、否のときに診断アプリの行を書き写す注、再確認する行の範囲（7行と M025-SC3-1・M025-SC3-3・M025-SC4-2・M025-SC5-1）がある。
2. SC4（ストアアプリの surface の walkthrough、INTENT C2）: 準備 7 の HKCU の Run の登録・確かめ・外し方が PowerShell の `Set-ItemProperty`・`Get-ItemProperty`（`Select-Object -ExpandProperty Sekka`）・`Remove-ItemProperty` の `HKCU:\Software\Microsoft\Windows\CurrentVersion\Run` で、`reg add`・`reg query`・`reg delete` が残っていない。HKLM・サービス・タスクスケジューラを書かない（N7）。`M025-SC4-2` の期待が、Run でサーバが起きていれば最初の打鍵から変換でき知らせが出ないこと、起動の遅延の間の打鍵は英字のまま入り知らせが1回出ることを書く。
3. SC5（INTENT C4）: 準備 8 と `M025-SC5-1` の LPAC の確かめが、Integrity 列が `AppContainer` でそのアプリで変換できること（パイプは AC だけを許す）で、「Security のタブ」で見分ける書き方が残っていない。「### M025 の記録」に前提 A8 と再確認（日付・CI の run・ビルド番号・行と合否・診断アプリの記録）の項目がある。M023・M024 の表と記録・前提の記録は base 1b25f33 から変わらず、「## M025 の確認の表」は20行のまま。

## Verify

```bash
set -e; export LC_ALL=C; test -f windows-sekka/docs/manual-check.md && F=windows-sekka/docs/manual-check.md; B=1b25f3307bc63c315d7e5a6c95a96df44382f93e; O="$(git show "$B:$F")"; N="$(cat "$F")"; part() { awk -v h="$1" '$0==h{p=1;print;next} p&&/^##+ /{exit} p{print}'; }; for h in "## 確認の表" "## M024 の確認の表" "### M023 の記録" "### M024 の記録" "## 前提の記録"; do [ "$(printf '%s\n' "$O" | part "$h")" = "$(printf '%s\n' "$N" | part "$h")" ] || { echo "section changed: $h"; exit 1; }; done; S="$(printf '%s\n' "$N" | part "## M025 の確認の表")"; [ "$(printf '%s\n' "$S" | grep -cE '^\| *M025-')" -eq 20 ] || { echo "M025 table must keep 20 rows"; exit 1; }; row() { printf '%s\n' "$S" | grep -E "^\| *$1 *\|"; }; row M025-SC4-2 | grep -qF '遅延' && row M025-SC4-2 | grep -qF '知らせが1回' || { echo "M025-SC4-2 lacks the Run delay (C2)"; exit 1; }; row M025-SC5-1 | grep -qF 'AppContainer' && row M025-SC5-1 | grep -qF '変換' || { echo "M025-SC5-1 lacks the C4 check"; exit 1; }; ! grep -nF 'Security のタブ' "$F" || { echo "the Security tab check must go (C4)"; exit 1; }; I="$(printf '%s\n' "$N" | part "## M025 の IMM32 の確認の表")"; [ -n "$I" ] || { echo "no IMM32 table"; exit 1; }; for id in 1 2 3 4 5 6 7; do printf '%s\n' "$I" | grep -qE "^\| *M025-IMM-${id} *\|" || { echo "IMM32 table lacks M025-IMM-$id"; exit 1; }; done; [ "$(printf '%s\n' "$I" | grep -cE '^\| *M025-')" -eq 7 ] || { echo "IMM32 table must have exactly 7 rows"; exit 1; }; for k in 'Notepad++' 'sekka-imm-probe.exe' 'VK_RETURN' 'VK_TAB' 'VK_PROCESSKEY' 'GCS_RESULTSTR' '<CR>' '<TAB>' 'M025-SC3-1' 'M025-SC3-3' 'M025-SC4-2' 'M025-SC5-1'; do printf '%s\n' "$I" | grep -qF -- "$k" || { echo "IMM32 table section lacks: $k"; exit 1; }; done; printf '%s\n' "$N" | awk '/^## M025 の確認の表$/{a=NR} /^## M025 の IMM32 の確認の表$/{b=NR} /^## 記録欄$/{c=NR} END{exit !(a && a<b && b<c)}' || { echo "IMM32 table is out of place"; exit 1; }; for k in '& "$env:SystemRoot\SysWOW64\regsvr32.exe" "C:\Program Files (x86)\Sekka\sekka_tip.dll"' "Set-ItemProperty -Path 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Run' -Name Sekka" "Get-ItemProperty -Path 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Run' -Name Sekka" 'Select-Object -ExpandProperty Sekka' "Remove-ItemProperty -Path 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Run' -Name Sekka" 'HKCU\Software\Microsoft\Windows\CurrentVersion\Run' 'windows-sekka-x86' 'Sekka IMM probe (x86)'; do grep -qF -- "$k" "$F" || { echo "manual-check.md lacks: $k"; exit 1; }; done; ! grep -nE '^%SystemRoot%|reg (add|query|delete) ' "$F" || { echo "cmd-only forms must go"; exit 1; }; ! grep -nE 'HKLM:|HKLM\\[^ ]*\\Run|HKEY_LOCAL_MACHINE\\[^ ]*\\Run|schtasks|Register-ScheduledTask|New-Service|sc(\.exe)? +create' "$F" || { echo "logon start must use HKCU Run only (N7)"; exit 1; }; R="$(printf '%s\n' "$N" | part "### M025 の記録")"; for k in 'A8' '再確認' '診断アプリ' 'Get-ItemProperty' '日付:' 'Windows のビルド番号' 'CI の run の URL'; do printf '%s\n' "$R" | grep -qF -- "$k" || { echo "M025 record lacks: $k"; exit 1; }; done; echo ok
```
<!-- T004 の Verify（M025 の表の20行と id、M023・M024 の節、HKCU の Run だけ、SysWOW64\regsvr32 などの字面）は orchestrator がこの task の land にも走らせる。合否・備考の列と記録の値は見ない（T008 が埋めても落ちない、LESSONS 022）。 -->

Heavy: no

## Log

- 2026-12-10 — created by planner（build-repair、INTENT C2〜C4 と SYNTHESIS の Settled「IMM32 互換の文脈の素通し」）
- 2026-12-10 — build_T007: windows-sekka/docs/manual-check.md を直した。冒頭に M025 の IMM32 の直しと診断アプリの文、準備 2 に `sekka-imm-probe.exe` の取り出し、準備 4 に M025 の A8 の書き先と `Unblock-File` は管理者の PowerShell が要る注、準備 5 を管理者の PowerShell（x86 は `& "$env:SystemRoot\SysWOW64\regsvr32.exe" …`、削除は `/u`）、準備 7 を `Set-ItemProperty`・`Get-ItemProperty | Select-Object -ExpandProperty Sekka`・`Remove-ItemProperty`（HKCU: だけ）と Run の起動の遅延の注（C2）、準備 8 の LPAC の見分けを Integrity 列 AppContainer と変換できること（C4、Security のタブを消した）、新しい準備 9（診断アプリの取り方と窓の読み方）。M025 の表の前書き・M025-SC4-2（遅延・知らせが1回）・M025-SC5-1（AppContainer・変換）と注を直し、「## M025 の IMM32 の確認の表」（M025-IMM-1〜7、合否・備考は空、否のときの書き写しの注、再確認の範囲）を記録欄の前に足し、「### M025 の記録」に A8・再確認の項目を足した（値は空）。Verify（dispatch_driver verify --with-regressions、T004 の regression を含む）: pass（evidence ではない）。
- 2026-12-10 — orchestrator Verify (sidecar gsd-path-verify/task-t007-verify): pass, exit 0; output tail:
  ```
  ok
  ```
- 2026-12-10 — orchestrator regression Verify of T004 (sidecar gsd-path-verify/task-t007-verify): pass, exit 0; output tail:
  ```
  ok
  ```
