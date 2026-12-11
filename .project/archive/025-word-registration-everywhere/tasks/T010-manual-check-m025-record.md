---
id: T010
title: 手順書の M025 の確認の表・M025 の IMM32 の確認の表の「合否」「備考」列と「M025 の記録」欄に、作者の1回目の手確認・2回目（案A の後）の確認・3回目（案B の後）の確認の記録を書き写し、3回目で分かった手順書の誤り（Notepad++ の入力補完・Process Explorer の列の名前）を直す
wave: 6
deps: [T009, T011]
status: done
agent: build_T010
base: 4e607447221825dfdd06c6557c1f6250e7eb34f4
worktree: null
task_branch: null
files:
  - windows-sekka/docs/manual-check.md
---

# T010 — 手順書に作者の M025 の手確認の記録（1回目・2回目〔案A〕・3回目〔案B〕）を書き写す

## Context

SC1〜SC5 は「作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る」ことを求める（INTENT）。M024 では作者の記録が会話だけにあり、final review が SC を unverifiable にして patch で書き写した（LESSONS 024）。M025 ではそれを計画に入れる。記録は3回ある。この task は build-repair（2026-12-11）で旧 T008（1回目と案A の再確認の2つの記録の書き写し、未着手）を番号を改めて引き継ぎ、3回目を足した。

1回目（PR #28 のコメント https://github.com/YuSabo90002/sekka-workspace/pull/28#issuecomment-7566249631 、wave 2 の land の後の artifact）。事実をここに写す（この task の正の入力の1つ）:
- 日付 2026-12-10、Windows のビルド番号（`winver`）26200.10248、CI の run https://github.com/YuSabo90002/sekka-workspace/actions/runs/48404473586 （`windows-sekka-x64` と `windows-sekka-x86` を同じ run から取った）、確かめた PR #28。
- 「M025 の確認の表」の20行のうち18行が 合。否は2行:
  - `M025-SC3-1` 否: 「Enter で候補は確定するが、改行が入らない（Notepad++ 32 ビット版）。M025-SC3-3 の Tab は確定の後に届いた」。INTENT C3 で M025 の中で直すと裁定し、wave 3 の T005（案A）で直そうとしたが2回目の確認で否、wave 4 の T008（案B）が直した。
  - `M025-SC4-2` 否: 「サインインの直後は Run の起こし方の遅延でサーバが未起動で、最初の打鍵で『辞書サーバにつながりません』の知らせが出た（その後すぐ変換できた）。`sekka-server.exe` が起きるまで待てば知らせは出ず、最初の打鍵から変換できた。裁定（2026-12-10）『(1) 遅延を受け入れ SC4・E11 の書き方を直す』」（INTENT C2、T007 が期待を直した）。
- `M025-SC1-4` 合・備考: 「Alt+Tab で Edge へ移ると、メモ帳が自分で composition を終え、Ctrl-R で composition に出ていた読み いしか（平仮名）を確定して残した。戻った後の `Ishika` + Ctrl-J は控えた候補と同じで、登録はされていない。裁定（2026-12-10）『(1)で良いと思う』: 合・備考に記録。登録中の OnKillThreadFocus で読みを消す直しは後の milestone へ」。
- `M025-SC5-1` 合・備考: 「付箋（`Microsoft.Notes.exe`）。Integrity 列は AppContainer。Security のタブのグループに ALL APPLICATION PACKAGES は無い（トークンのグループには出ない。手順書の見分け方の誤り）。サーバのパイプは AC だけを許すので、付箋で変換できたことから LPAC でない」（INTENT C4、T007 が見分け方を直した）。
- 選んだストアアプリ: 付箋（`Microsoft.Notes.exe`、1番目に試して条件に当てはまった）。Integrity 列は AppContainer。LPAC でないことは、サーバのパイプが AC（ALL APPLICATION PACKAGES）だけを許すのに付箋で変換できたことで確かめた。
- Notepad++: 8.9.9.1 の 32-bit x86 版。タスク マネージャーの詳細で `notepad++.exe` が 32 ビットと出た。
- HKCU の Run: PowerShell の `Set-ItemProperty` で登録し、`Get-ItemProperty -Path 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run' -Name Sekka | Select-Object -ExpandProperty Sekka` の出力が `"C:\Program Files\Sekka\sekka-server.exe"`。
- 気づいたこと: 連絡した3行（SC1-4・SC3-1・SC4-2）以外はすべて合。手順書の `%SystemRoot%\SysWOW64\regsvr32.exe` と `reg add` はコマンドプロンプトの書き方で PowerShell ではそのまま打てない（`& "$env:SystemRoot\SysWOW64\regsvr32.exe" ...`・`Set-ItemProperty` で行った）。準備 8 の LPAC の見分け方は誤り（いずれも T007 が直した）。
- 前提 A8（Defender・SmartScreen の反応）: 出ない（x86 の TIP を足した M025 の置き方・登録・初めての起動で、警告も隔離も出なかった）。

2回目（案A の直しの後の確認、wave 3 の land の後の Windows の CI の run の artifact）。事実をここに写す（作者の報告と `.project/plan/enter-imm32-investigation.md` の追記 2026-12-11、この task の正の入力の1つ）:
- CI の run https://github.com/YuSabo90002/sekka-workspace/actions/runs/48564363146 の artifact（T005 の案A と T006 の診断アプリ）。日付 2026-12-11。
- `M025-IMM-1` 否・`M025-SC3-1` 否: 「Enter を押すと変換後の文字が下へずれるように見える」（Notepad++ の 32 ビット版で、Enter の改行が確定した語の**前**に入った）。案A の危険（順序）がそのまま出た。
- 診断アプリ（x86、`Sekka IMM probe (x86)`）の `Kanji` + Ctrl-J、Tab の記録（作者の画面写しから書き写したもの。`M025-IMM-4` の場面）:

  ```text
  106 WM_KEYDOWN vk=0x09 VK_TAB scan=0x0F
  107 WM_IME_COMPOSITION lparam=0x1C00 GCS_RESULTREADCLAUSE|GCS_RESULTSTR|GCS_RESULTCLAUSE
  108 WM_IME_CHAR ch=U+6F22 漢
  109 WM_IME_CHAR ch=U+5B57 字
  110 WM_IME_ENDCOMPOSITION wparam=0x0 lparam=0x0
  111 WM_IME_NOTIFY wparam=0xF lparam=0x1404F7
  112 WM_IME_NOTIFY wparam=0x10E lparam=0x0
  113 WM_CHAR ch=U+0009
  114 WM_CHAR ch=U+6F22 漢
  115 WM_CHAR ch=U+5B57 字
  116 WM_KEYUP vk=0x09 VK_TAB scan=0x0F up
  ```

- ほかの行（`M025-IMM-2`〜`M025-IMM-7` の残り、`M025-SC3-3`・`M025-SC4-2`・`M025-SC5-1`）の2回目の合否は報告が無い。Windows のビルド番号の報告も無い。無いものは推し量らず「報告なし」と書く。
- 裁定（2026-12-11）「(1) 案B を実装するが、corvusSKKのIMM32用実装とか参考にならんだろうか」。wave 4 の T008 が案B に直した。

3回目（案B の直しの後の確認、wave 4 の land の後の Windows の CI の run の artifact）。作者が T009 の手順書の再確認の行（「M025 の IMM32 の確認の表」の7行と、`M025-SC3-1`・`M025-SC3-3`・`M025-SC4-2`・`M025-SC5-1`）を打った記録。作者は同じ記録を PR #28 のコメントに貼る。orchestrator がそのコメントの URL を brief で渡したら、「### M025 の記録」の3回目の項目にその URL を添える（無ければ添えない。事実はここに写したものが正の入力）。事実をここに写す（作者の記録、2026-12-11 の利用者の裁定と同じ時点のもの。この task の正の入力の1つ）:
- 日付 2026-12-11。CI の run https://github.com/YuSabo90002/sekka-workspace/actions/runs/48785436791 （#83、head af18308。`windows-sekka-x64` と `windows-sekka-x86`〔診断アプリを含む〕を同じ run から取った）。Windows のビルド番号（`winver`）26200.10248。
- 「M025 の IMM32 の確認の表」（合否・備考は作者の記録のまま）:
  - `M025-IMM-1` 合。備考「入力補完を切った状態。2回目（案A）は否（改行が語の前に入った）」。
  - `M025-IMM-2` 合。備考「入力補完を切った状態で、語の後にタブが1つ入った。入力補完が有効なときは、語が先に入って補完の一覧が出るので、その Tab は補完の選択に使われタブ文字は入らない（英字を直接打ったときと同じ Notepad++ の動き。診断アプリでは語の後に Tab が1つ届くことを M025-IMM-4 で確かめた）。作者の判断で合とし、手順書の Notepad++ の準備に「入力補完を切る」を足す」。利用者の裁定（2026-12-11）「(1) IMM-2 は合、手順書に入力補完を切るを足す」。
  - `M025-IMM-3` 合。備考「`text:` の行は `漢字<CR>…`（画面写しの1行目）」。
  - `M025-IMM-4` 合。備考は Tab の押下から後の診断アプリの行（作者の画面写しから書き写したもの。表の中では `|` を `\|` と書く）:

    ```text
    487 WM_KEYDOWN vk=0xE5 VK_PROCESSKEY scan=0x0F
    488 WM_IME_COMPOSITION lparam=0x1C00 GCS_RESULTREADCLAUSE|GCS_RESULTSTR|GCS_RESULTCLAUSE
    489 WM_IME_CHAR ch=U+6F22 漢
    490 WM_IME_CHAR ch=U+5B57 字
    491 WM_IME_ENDCOMPOSITION wparam=0x0 lparam=0x0
    492 WM_IME_NOTIFY wparam=0xF lparam=0x1506AD
    493 WM_IME_NOTIFY wparam=0x10E lparam=0x0
    494 WM_CHAR ch=U+6F22 漢
    495 WM_CHAR ch=U+5B57 字
    496 WM_KEYDOWN vk=0x09 VK_TAB scan=0x0F
    497 WM_CHAR ch=U+0009
    498 WM_KEYUP vk=0xE5 VK_PROCESSKEY scan=0x0F up
    499 WM_KEYUP vk=0x09 VK_TAB scan=0x0F up
    ```

  - `M025-IMM-5`（メモ帳）・`M025-IMM-6`（Edge）・`M025-IMM-7`（付箋）合。備考なし。
- 「M025 の確認の表」の再確認の4行:
  - `M025-SC3-1` 合。備考「入力補完を切った状態。1回目は否（改行が入らない）、2回目（案A）は否（改行が語の前に入る）」。
  - `M025-SC3-3` 合。備考「入力補完を切った状態」。
  - `M025-SC4-2` 合。備考「1回目は否（遅延の間に打って知らせが出た。INTENT C2 で書き方を直した）」。
  - `M025-SC5-1` 合。備考「Process Explorer の列の名前は `Integrity Level`（View → Select Columns → Process Image）。付箋（Microsoft.Notes.exe）は AppContainer で、変換できた」。
- 気づいたこと: 「診断アプリでは返したキーが確定の結果の後にちょうど1組届いた（M025-IMM-4）。Notepad++ は入力補完が有効だと、語が先に入った後の Tab・Enter を補完の選択に使う。手順書の Process Explorer の列の名前は「Integrity」ではなく「Integrity Level」」。

3回目で分かった手順書の誤り（利用者の裁定 2026-12-11、M025-IMM-2）: (1) Notepad++ の入力補完が有効だと、確定した語の後の Tab（と Enter）が補完の一覧の選択に使われ、タブ文字・改行が入らない。入力補完を切れば語の後にタブが入る（Sekka の不具合ではなく、英字を直接打っても同じ Notepad++ の動き）。手順書の Notepad++ の準備に、入力補完を切る手順（Notepad++ の 設定 → 環境設定 → 入力補完 で「入力補完を有効にする」を外す）とその理由を足す。(2) 手順書は Process Explorer の列を「Integrity 列」と書くが、列の名前は `Integrity Level`（View → Select Columns → Process Image のタブ）。

3回目の確認の後に、wave 5 の T011 が、CUAS の文脈で確定の書き込みが失敗したときに返すキーの記録が残る不具合（wave 4 のレビューの警告1）を直した。書き込みが成功する通常の経路は変えていない（T011 の AC3、wave 5 の Windows の CI の run）ので、3回目の記録はそのまま有効で、4回目の確認はしない。

## Approach

- 書き写すのは作者の記録だけ。値を推し量ったり補ったりしない。記録に無い項目は空のまま残すか「報告なし」と書く。
- 表の備考に `|` を含む行（診断アプリの `GCS_RESULTREADCLAUSE|GCS_RESULTSTR|…`）を書くときは `\|` と書き、表の列を壊さない（2回目〔案A〕の行も同じ）。
- 「## M025 の確認の表」: 再確認の行（`M025-SC3-1`・`M025-SC3-3`・`M025-SC4-2`・`M025-SC5-1`）の合否は3回目の記録の値。備考に1回目の結果（否ならその文と裁定、例: 「1回目（2026-12-10、run 48404473586）: 否 — …。INTENT C3」。`M025-SC5-1` は1回目の備考）、2回目の結果（`M025-SC3-1` は「2回目（2026-12-11、run 48564363146、案A）: 否 — 改行が確定した語の前に入った」、ほかは「2回目: 報告なし」）、3回目の備考を並べる。ほかの16行は1回目の記録の 合 と備考（`M025-SC1-4` の備考は上の文）。
- 「## M025 の IMM32 の確認の表」: 7行の合否は3回目の記録の値。備考に2回目の結果（`M025-IMM-1` は否とその文、`M025-IMM-4` は上の診断アプリの記録〔案A〕、ほかは「2回目: 報告なし」）と3回目の備考を並べる。`M025-IMM-3` には3回目の `text:` の行の記録、`M025-IMM-4` には3回目の診断アプリの行（487〜499）をそのまま入れる。
- 「### M025 の記録」: T004・T007・T009 が置いた各項目に、1回目の事実（上の Context）、2回目の事実（日付 2026-12-11・CI の run 48564363146・否の行・診断アプリの記録・報告の無い項目は「報告なし」）、3回目の事実（日付 2026-12-11・CI の run 48785436791 の URL・Windows のビルド番号 26200.10248・行・診断アプリの記録・気づいたこと、PR のコメントの URL を渡されればそれも）を書く。3回目の「気づいたこと」に、上の作者の文と、3回目の後に確定の書き込みが失敗したときの不具合を直した（書き込みが成功する通常の経路は変わらないので3回目の記録はそのまま有効）ことを書く（公開サブツリーの文書なので task の id は書かない）。前提 A8 は1回目の「出ない」（後の回に別の結果があれば並べて書く）。「## 前提の記録」の表には書かない（M023 の証拠として base のまま）。
- 手順書の誤りの直し（3回目の記録の利用者の裁定）:
  - 準備 8 の Notepad++ の項に、入力補完を切る手順（Notepad++ の 設定 → 環境設定 → 入力補完 で「入力補完を有効にする」を外す）と理由（有効だと、確定した語の後の Tab・Enter が補完の一覧の選択に使われ、タブ文字・改行が入らない。英字を直接打っても同じ Notepad++ の動きで、Sekka の不具合ではない）を足す。「## M025 の IMM32 の確認の表」の前書きの Notepad++ の行の打ち方の文（「自動補完の一覧が出ないように」）も、準備 8 で入力補完を切ってあることに合わせてよい。
  - Process Explorer の列の名前を `Integrity Level` に揃える: 準備 8 の「Integrity 列」、`M025-SC5-1` の手順・期待の列の「Integrity 列」、「### M025 の記録」の選んだストアアプリの項目の名前の「Integrity 列」を「`Integrity Level` 列」（または同じ意味の書き方）に直す。作者の1回目の備考の字面（「Integrity 列は AppContainer」）は書き写しなので直さない。
- 3回目の記録のどれかの行が否なら（この Context では無い）、そのとおりに書き写したうえで、Log に NEEDS-ORCHESTRATOR（「M025-xxx が否: 作者の備考」）を残す（Verify は落ちる）。
- 変えるのは、2つの表の「合否」・「備考」の列、「### M025 の記録」の値、上の手順書の誤りの直し（準備 8 の Notepad++ の項と Integrity の書き方、`M025-SC5-1` の手順・期待の列の列の名前、記録の項目の名前、IMM32 の表の前書きの Notepad++ の1文）だけ。ほかの表の手順・期待の列、注、M023・M024 の表と記録・前提の記録は変えない。表の行の数と id は変えない。PR へのコメントは作者が自分のアカウントで貼る。task にしない。

## Interface contract

- 手順書の形（T009 が定義し、T010 が埋める）: 見出し `## M025 の IMM32 の確認の表`（`## M025 の確認の表` の後、`## 記録欄` の前。列は `| id | 手順 | 期待 | 合否 | 備考 |`、id は `M025-IMM-1`〜`M025-IMM-7` の7行で、合否と備考は空）。`## M025 の確認の表` は T004 の形（20行、id は変えない）のまま。`### M025 の記録` に、T004 の項目、T007 の `- 前提 A8…:` と2回目（案A）の `- 再確認（IMM32 の直しの後）の日付:`・`- 再確認の CI の run の URL…:`・`- 再確認の Windows のビルド番号…:`・`- 再確認した行と合否…`・`- 診断アプリの記録…` の行（名前に「案A」を添えてよい）、加えて3回目（案B）の `- 3回目の確認（案B の直しの後）の日付:`・`- 3回目の確認の CI の run の URL…:`・`- 3回目の確認の Windows のビルド番号（`winver`）:`・`- 3回目の確認した行と合否…`・`- 3回目の診断アプリの記録…` の行。

## Intent coverage

- SC1
- SC2
- SC3
- SC4
- SC5

## Acceptance criteria

1. SC1〜SC4: 「## M025 の確認の表」の20行と「## M025 の IMM32 の確認の表」の7行の「合否」列がすべて作者の記録どおり `合`（再確認の4行と IMM32 の7行は3回目の記録の値）で、`M025-SC3-1` の備考に1回目と2回目（run 48564363146、案A）の否が、`M025-SC4-2` の備考に1回目の否とその裁定が、`M025-SC1-4` の備考に1回目の備考がある。`M025-IMM-1` の備考に2回目の否、`M025-IMM-4` の備考に2回目（案A）の診断アプリの行と3回目の診断アプリの行（`VK_PROCESSKEY` の押下から `499 WM_KEYUP vk=0x09 VK_TAB scan=0x0F up` まで）、`M025-IMM-3` の備考に3回目の `text:` の行（`漢字<CR>`）、`M025-IMM-2` の備考に入力補完を切った状態だったことがある。表の行の `|` の数は変わらない（備考の中の `|` は `\|`）。「### M025 の記録」に1回目の日付 2026-12-10・ビルド番号 26200.10248・CI の run 48404473586・PR #28、2回目の日付 2026-12-11・CI の run 48564363146、3回目の日付 2026-12-11・CI の run 48785436791 の URL・ビルド番号 26200.10248、3回目の気づいたこと（入力補完と、確定の書き込みが失敗したときの不具合の直しで通常の経路が変わらないこと）が入っている。
2. SC5: 「### M025 の記録」に、選んだストアアプリ 付箋（`Microsoft.Notes.exe`）と `Integrity Level` の値 `AppContainer`、変換できたことで LPAC でないと確かめたこと、Notepad++ 8.9.9.1 の 32-bit x86 版が 32 ビットで動いていたこと、HKCU の Run の `Get-ItemProperty` の結果、前提 A8 が入っている。
3. 手順書の誤りの直し（利用者の裁定 2026-12-11、M025-IMM-2）: 準備 8 の Notepad++ の項に、入力補完を切る手順（設定 → 環境設定 → 入力補完、「入力補完を有効にする」を外す）と、有効だと確定した語の後の Tab・Enter が補完の選択に使われるという理由がある。準備 8、`M025-SC5-1` の手順・期待の列、「### M025 の記録」の選んだストアアプリの項目の名前に「Integrity 列」が無く、`Integrity Level` と書いてある。M023・M024 の表と記録・前提の記録は base 1b25f33 のまま、M025 の表は20行・IMM32 の表は7行のまま。

## Verify

```bash
set -e; export LC_ALL=C; test -f windows-sekka/docs/manual-check.md && F=windows-sekka/docs/manual-check.md; B=1b25f3307bc63c315d7e5a6c95a96df44382f93e; O="$(git show "$B:$F")"; N="$(cat "$F")"; part() { awk -v h="$1" '$0==h{p=1;print;next} p&&/^##+ /{exit} p{print}'; }; for h in "## 確認の表" "## M024 の確認の表" "### M023 の記録" "### M024 の記録" "## 前提の記録"; do [ "$(printf '%s\n' "$O" | part "$h")" = "$(printf '%s\n' "$N" | part "$h")" ] || { echo "section changed: $h"; exit 1; }; done; S="$(printf '%s\n' "$N" | part "## M025 の確認の表")"; I="$(printf '%s\n' "$N" | part "## M025 の IMM32 の確認の表")"; [ "$(printf '%s\n' "$S" | grep -cE '^\| *M025-')" -eq 20 ] || { echo "M025 table must have 20 rows"; exit 1; }; [ "$(printf '%s\n' "$I" | grep -cE '^\| *M025-IMM-')" -eq 7 ] || { echo "IMM32 table must have 7 rows"; exit 1; }; cols="$(printf '%s\n%s\n' "$S" "$I" | grep -E '^\| *M025-' | sed 's/\\|//g' | awk -F'|' 'NF!=7{print $2}')"; [ -z "$cols" ] || { echo "rows with a broken column count (escape | as \\|): $cols"; exit 1; }; bad="$(printf '%s\n%s\n' "$S" "$I" | grep -E '^\| *M025-' | sed 's/\\|//g' | awk -F'|' '{g=$5; gsub(/ /,"",g); if (g!="合") print $2}')"; [ -z "$bad" ] || { echo "rows not 合: $bad"; exit 1; }; note() { printf '%s\n%s\n' "$S" "$I" | grep -E "^\| *$1 *\|" | sed 's/\\|/¦/g' | awk -F'|' '{print $6}'; }; note M025-SC3-1 | grep -qF '否' && note M025-SC3-1 | grep -qF '48564363146' || { echo "M025-SC3-1 note lacks the first and second records"; exit 1; }; note M025-SC4-2 | grep -qF '否' || { echo "M025-SC4-2 note lacks the first record"; exit 1; }; note M025-SC1-4 | grep -qF 'Alt+Tab' || { echo "M025-SC1-4 note lacks the first record"; exit 1; }; note M025-IMM-1 | grep -qF '否' || { echo "M025-IMM-1 note lacks the second record"; exit 1; }; note M025-IMM-2 | grep -qF '入力補完' || { echo "M025-IMM-2 note lacks the auto-completion remark"; exit 1; }; note M025-IMM-3 | grep -qF '漢字<CR>' || { echo "M025-IMM-3 note lacks the third text: line"; exit 1; }; for k in 'WM_KEYDOWN vk=0x09 VK_TAB scan=0x0F' 'VK_PROCESSKEY' '496 WM_KEYDOWN vk=0x09 VK_TAB scan=0x0F' '499 WM_KEYUP vk=0x09 VK_TAB scan=0x0F up'; do note M025-IMM-4 | grep -qF -- "$k" || { echo "M025-IMM-4 note lacks: $k"; exit 1; }; done; P8="$(printf '%s\n' "$N" | part "### 8. 32 ビットのアプリとストアアプリを用意する")"; printf '%s\n' "$P8" | grep -qF '入力補完を有効にする' && printf '%s\n' "$P8" | grep -qF '環境設定' || { echo "setup 8 lacks turning Notepad++ auto-completion off"; exit 1; }; printf '%s\n' "$P8" | grep -qF 'Integrity Level' && ! printf '%s\n' "$P8" | grep -qF 'Integrity 列' || { echo "setup 8 must name the Integrity Level column"; exit 1; }; SC51="$(printf '%s\n' "$S" | grep -E '^\| *M025-SC5-1 *\|' | sed 's/\\|/¦/g' | awk -F'|' '{print $3 "|" $4}')"; printf '%s\n' "$SC51" | grep -qF 'Integrity Level' && ! printf '%s\n' "$SC51" | grep -qF 'Integrity 列' || { echo "M025-SC5-1 steps and expectation must name the Integrity Level column"; exit 1; }; R="$(printf '%s\n' "$N" | part "### M025 の記録")"; printf '%s\n' "$R" | grep -E '^- 選んだストアアプリ' | grep -qF 'Integrity Level' || { echo "the store app record item must name Integrity Level"; exit 1; }; for k in '2026-12-10' '2026-12-11' '26200.10248' 'actions/runs/48404473586' 'actions/runs/48564363146' 'actions/runs/48785436791' 'PR #28' 'Microsoft.Notes.exe' 'AppContainer' '8.9.9.1' 'Get-ItemProperty' 'A8' '入力補完' '書き込み'; do printf '%s\n' "$R" | grep -qF -- "$k" || { echo "M025 record lacks: $k"; exit 1; }; done; printf '%s\n' "$R" | grep -qE '32 ?ビット' || { echo "no 32-bit record"; exit 1; }; echo ok
```
<!-- M023・M024 の表と記録・前提の記録が base 1b25f33 のまま、M025 の20行と IMM32 の7行の列の数が保たれ（備考の `\|` を除いて数える）すべて 合、否だった行の備考に1回目・2回目の記録、2回目（案A）と3回目（案B）の診断アプリの行、IMM-3 の3回目の text: の行、記録欄に3つの回の事実と3回目の run 48785436791、準備 8 の入力補完の手順、Integrity Level の書き方（準備 8・M025-SC5-1 の手順と期待・記録の項目の名前）を見る。作者の1回目の備考の字面（Integrity 列）は書き写しなので備考の列と記録の値は見ない。3回目の記録の中身そのもの（PR のコメント）との突き合わせは wave review が行う。files の重なりで T004・T007・T009 の Verify も landing に走る。 -->

Heavy: no

## Log

- 2026-12-10 — created by planner（build-repair。旧 T005〔1回目の記録の書き写し〕の役目を、1回目と再確認の2つの記録に広げて引き継いだ）
- 2026-12-11 — planner（build-repair、案B）: 未着手の旧 T008 を T010 に番号を改め、wave 5 に移し、deps を T009 に、2回目（案A、否）と3回目（案B）の記録を足した
- 2026-12-11 — planner（build-repair、3回目の手確認の後）: wave 6 に移し、deps に T011（確定の書き込みが失敗したときの直し）を足した。3回目の記録（CI の run 48785436791、11行すべて合）の事実を Context に写し、利用者の裁定（2026-12-11）「(1) IMM-2 は合、手順書に入力補完を切るを足す」による手順書の直し（Notepad++ の入力補完を切る、Process Explorer の列の名前 `Integrity Level`）を足した。3回目の記録の `M025-IMM-3` の備考は `text:` の行だけなので、AC・Verify の IMM-3 の確かめを `漢字<CR>` に改めた
- 2026-12-11 — coder（build_T010）: windows-sekka/docs/manual-check.md に3つの回の記録を書き写した。「M025 の確認の表」20行と「M025 の IMM32 の確認の表」7行の合否をすべて 合（再確認の4行と IMM32 の7行は3回目の値）にし、備考に1回目・2回目（run 48564363146、案A）・3回目（run 48785436791、案B）を並べた（診断アプリの行の `|` は `\|`）。「### M025 の記録」を3つの回の事実で埋め、項目「3回目の確認の気づいたこと」を足した（作者の文と、確定の書き込みが失敗したときの不具合の直しで通常の経路が変わらないこと）。準備 8 に Notepad++ の入力補完を切る手順と理由を足し、準備 8・`M025-SC5-1` の手順と期待・記録の項目の名前の「Integrity 列」を `Integrity Level` 列に直し、IMM32 の表の前書きの Notepad++ の1文を準備 8 に合わせた。T007 の regression Verify が手順書の全体で `Security のタブ` を禁じるため、`M025-SC5-1` の備考の1回目の作者の文のうち、その文（手順書の旧い見分け方の誤りの指摘）だけを「…」で略し、略したことと全文の在りか（PR #28 の1回目の記録）を備考に書いた。dispatch_driver verify --with-regressions: T010 pass（ok）、T004・T007・T009 ok（証拠ではない）
- 2026-12-11 — orchestrator Verify (sidecar gsd-path-verify/task-t010-verify): pass, exit 0; output tail:
  ```
  ok
  ```
- 2026-12-11 — orchestrator regression Verify of T004 (sidecar gsd-path-verify/task-t010-verify): pass, exit 0; output tail:
  ```
  ok
  ```
- 2026-12-11 — orchestrator regression Verify of T007 (sidecar gsd-path-verify/task-t010-verify): pass, exit 0; output tail:
  ```
  ok
  ```
- 2026-12-11 — orchestrator regression Verify of T009 (sidecar gsd-path-verify/task-t010-verify): pass, exit 0; output tail:
  ```
  ok
  ```
