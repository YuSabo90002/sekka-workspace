---
id: T009
title: 手順書の「M025 の IMM32 の確認の表」の前書き・期待・注を案B（本番段で食べて確定の後にキーを post で返す）に直し、案A の再確認が否だったことと、3回目の確認の記録の欄を足す
wave: 4
deps: [T008, T006]
status: done
agent: build_T009
base: 2fa34d037037597b7b6ee3cd8422df2ee3834622
worktree: null
task_branch: null
files:
  - windows-sekka/docs/manual-check.md
---

# T009 — 手順書の IMM32 の確認の表を案B に合わせ、3回目の確認の記録欄を足す

## Context

手順書 `windows-sekka/docs/manual-check.md` の「## M025 の IMM32 の確認の表」（wave 3 の T007 が足した、`M025-IMM-1`〜`M025-IMM-7` の7行）は、案A（T005: CUAS の文脈で Test 段に確定してキーを素通し、Enter・Tab の押下に `VK_PROCESSKEY` が出ない）の期待で書かれている。作者の2回目の手確認（案A、CI の run 48564363146 の artifact、2026-12-11）で、Notepad++ の 32 ビット版の Enter の改行が確定した語の**前**に入り、`M025-IMM-1` と `M025-SC3-1` が否だった（ほかの行はまだ報告が無い）。診断アプリ（x86）の `Kanji` + Ctrl-J、Tab の記録では、`WM_KEYDOWN vk=0x09 VK_TAB` が確定の結果（`WM_IME_COMPOSITION … GCS_RESULTSTR`・`WM_IME_CHAR`・`WM_IME_ENDCOMPOSITION`）より先に出た（`.project/plan/enter-imm32-investigation.md` の追記 2026-12-11）。

利用者の裁定（2026-12-11）「(1) 案B を実装する」で、wave 4 の T008 が TIP を案B に直す: CUAS の文脈に限り、確定してから素通しするキーは Test 段・本番段とも食べ（Test 段 TRUE なので、押下の `WM_KEYDOWN` は CUAS で `VK_PROCESSKEY` に置き換わる）、本番段で確定を書いた後、元のキー（`WM_KEYDOWN`・`WM_KEYUP`）を同じスレッドのフォーカス窓へ `PostMessageW` で返し、TIP のメッセージ専用窓を経由させて確定の結果の後ろに並べる。メモ帳・Edge・ストアアプリ（普通の TSF の文脈）は変わらない。作者はこの直しの入った CI の run の artifact で3回目の確認をする。

## Approach

- 変えてよいのは、冒頭の説明の M025 の IMM32 の直しの文、「## M025 の IMM32 の確認の表」の前書き・7行の「手順」「期待」の列・表の後の注、「### M025 の記録」の項目（足す・案A の項目の名前に「案A」と添える）、準備 9 の窓の読み方（`VK_PROCESSKEY` の説明を案B の期待に合わせる）だけ。「## 確認の表」（M023）・「## M024 の確認の表」・「### M023 の記録」・「### M024 の記録」・「## 前提の記録」は1バイトも変えない。「## M025 の確認の表」は20行・id・手順・期待をそのまま（T004・T007 の Verify）。案B で期待が変わる行は無い（`M025-SC3-1`・`M025-SC3-3` の期待「メモ帳と同じ結果」「確定してから Tab が1つ」は案B でも同じ）ので、表の前書きと注も変えない。2つの表の「合否」「備考」の列は空のまま（T010 が埋める）。
- 「## M025 の IMM32 の確認の表」の前書き: 直しが2回あったことを書く — 1回目の直し（案A、Test 段で確定してキーを素通し）は2回目の確認（2026-12-11、CI の run 48564363146）で `M025-IMM-1`・`M025-SC3-1` が否（Notepad++ で改行が確定した語の前に入る、診断アプリで元のキーが確定の結果より先）だったこと。今の直し（案B）は、CUAS の文脈でだけ、確定してから素通しするキーを本番段で食べ、確定の後に元のキーを同じ窓へ返す（押下は `VK_PROCESSKEY` になり、返したキーが確定の結果の後に届く）こと。普通の TSF の文脈は変わらないこと。この表は案B の直しの入った同じ CI の run の artifact で x64 と x86 の TIP・サーバ・診断アプリを入れ替えてから打つこと（今の前書きの入れ替えの手順と Notepad++ の空のタブの注は残す）。
- 再確認の範囲（3回目）: この表の7行と、「M025 の確認の表」の `M025-SC3-1`・`M025-SC3-3`（直しが効く行）・`M025-SC4-2`・`M025-SC5-1`（2回目に報告が無かった、期待を直した行）。ほかの行は1回目の記録のまま。1回目・2回目の否は備考に残す。
- 7行の id（`M025-IMM-1`〜`M025-IMM-7`）と行の数はそのまま（T007 の Verify がちょうど7行を求める）。期待の列を案B に合わせる（「その時の第1候補」の書き方は変えない）:
  - `M025-IMM-1`・`M025-IMM-2`（Notepad++）: 今の期待のまま（語の後に改行が1つ、次の語は次の行の頭／タブ文字が1つだけ）。改行・タブが語の前に入らないことをはっきり書く。
  - `M025-IMM-3`（診断アプリ、Enter）: `text:` の行がその時の第1候補の後に `<CR>` が1つ。Enter の押下では、`WM_KEYDOWN vk=0xE5 VK_PROCESSKEY` が先に出て、続いて確定の結果（`WM_IME_COMPOSITION … GCS_RESULTSTR`、その語の `WM_IME_CHAR`、`WM_IME_ENDCOMPOSITION`）、その後に返したキーの `WM_KEYDOWN vk=0x0D VK_RETURN` がちょうど1つ、`WM_CHAR ch=U+000D` がその語の `WM_CHAR` の後に1つ、`WM_KEYUP vk=0x0D VK_RETURN` がちょうど1つ（`WM_KEYDOWN vk=0x0D` の後）出る。備考に Enter の押下から後のメッセージの行をそのまま書き写す。
  - `M025-IMM-4`（診断アプリ、Tab）: 同じ形で `VK_TAB`（vk=0x09）・`<TAB>`・`WM_CHAR ch=U+0009`。
  - `M025-IMM-5`〜`M025-IMM-7`（メモ帳・Edge・付箋）: 今の期待のまま（直しの前と同じ、普通の TSF の文脈では `VK_PROCESSKEY` も返したキーも出ない）。
- 表の後の注を案B に合わせる: 否とするのは、改行・タブが語の前に入る・抜ける・二重になる、返したキー（`WM_KEYDOWN vk=0x0D`・`vk=0x09`）が確定の結果より先に出る・2つ出る・出ない、`WM_KEYUP` が無い・2つ出る・`WM_KEYDOWN` より先に出る、とき。`VK_PROCESSKEY` が押下に出ることは案B の期待どおりで否ではない（案A の注の「`VK_PROCESSKEY` が出る」を否の条件から外す）。否のときは診断アプリの行を備考に書き写す。続けて速く打ったとき・Ctrl+Enter など修飾つきのキーで気づいたことがあれば「気づいたこと」に書く、と書いてよい。
- 準備 9 の窓の読み方: `WM_KEYDOWN vk=0xE5 VK_PROCESSKEY` は、IME が Test 段で取ったキーで、CUAS の文脈で Sekka が確定してから素通しするキーの押下にも出る（案B ではその後に元のキーが返ってくる）と書く。T006 の Interface contract の書式（exe 名・artifact・窓のタイトル・行の形）は変えない。
- 冒頭の説明の M025 の IMM32 の直しの文（T007 が書いた案A の文）を案B の文に直す。
- 「### M025 の記録」: 2回目の項目（`- 再確認（IMM32 の直しの後）の日付:`・`- 再確認の CI の run の URL…:`・`- 再確認の Windows のビルド番号…:`・`- 再確認した行と合否…`・`- 診断アプリの記録…`）は残し、案A の確認だと分かるよう名前に「案A」を添えてよい（`再確認`・`診断アプリ`・`日付:`・`Windows のビルド番号`・`CI の run の URL` の字面は T007 の Verify が見るので消さない）。3回目の項目を足す（値は空、T010 が埋める）: `- 3回目の確認（案B の直しの後）の日付:`、`- 3回目の確認の CI の run の URL（`windows-sekka-x64` と `windows-sekka-x86`〔診断アプリを含む〕を同じ run から取ったこと）:`、`- 3回目の確認の Windows のビルド番号（`winver`）:`、`- 3回目の確認した行と合否: 「M025 の IMM32 の確認の表」の合否の欄と、「M025 の確認の表」の再確認の行の合否・備考に書く（1回目・2回目の否は備考に残す）`、`- 3回目の診断アプリの記録: M025-IMM-3・M025-IMM-4 の備考に書く（2回目〔案A〕の記録と並べる）`。
- 手順書の期待は TIP の振る舞い（T008 が land したもの）とその単体テストの答え（返すメッセージと lParam、down・up が1組）から書く（LESSONS 023）。T008 の `windows-sekka/tip/src/replay.rs`・`windows-sekka/tip/src/transitory.rs` の判断と表の期待を突き合わせる。
- judgment の禁止（最終レビューが手順書で確かめる）: N7（SC4）Must not「ログオン時の起動の手順が、管理者の権限や他の利用者の設定（HKLM）を要する・変える」。Detail「手順書のログオン時の起動の登録が HKCU の Run だけで、HKLM・サービス・タスクスケジューラを使わないことを最終レビューが手順書で確かめる（HKLM の Run は M027 のインストーラ）」。この task は準備 7 を変えない。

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
- 手順書の形（T009 が定義し、T010 が埋める）: 見出し `## M025 の IMM32 の確認の表`（`## M025 の確認の表` の後、`## 記録欄` の前。列は `| id | 手順 | 期待 | 合否 | 備考 |`、id は `M025-IMM-1`〜`M025-IMM-7` の7行で、合否と備考は空）。`## M025 の確認の表` は T004 の形（20行、id は変えない）のまま。`### M025 の記録` に、T004 の項目、T007 の `- 前提 A8…:` と2回目（案A）の `- 再確認（IMM32 の直しの後）の日付:`・`- 再確認の CI の run の URL…:`・`- 再確認の Windows のビルド番号…:`・`- 再確認した行と合否…`・`- 診断アプリの記録…` の行（名前に「案A」を添えてよい）、加えて3回目（案B）の `- 3回目の確認（案B の直しの後）の日付:`・`- 3回目の確認の CI の run の URL…:`・`- 3回目の確認の Windows のビルド番号（`winver`）:`・`- 3回目の確認した行と合否…`・`- 3回目の診断アプリの記録…` の行。

## Intent coverage

- SC3

## Acceptance criteria

1. SC3（Notepad++ の 32 ビット版の surface の walkthrough、案B）: 「## M025 の IMM32 の確認の表」の前書きが、案A の直しが2回目の確認（CI の run 48564363146）で `M025-IMM-1`・`M025-SC3-1` 否だったことと、案B（本番段で食べて確定の後に元のキーを返す）を書き、3回目の再確認の範囲（7行と `M025-SC3-1`・`M025-SC3-3`・`M025-SC4-2`・`M025-SC5-1`）を書く。表はちょうど7行（`M025-IMM-1`〜`M025-IMM-7`）のままで、`M025-IMM-3` の期待が `VK_PROCESSKEY` の押下 → `GCS_RESULTSTR` の確定の結果 → `WM_KEYDOWN vk=0x0D VK_RETURN` が1つ → `WM_KEYUP vk=0x0D VK_RETURN` が1つの順を、`M025-IMM-4` が同じ形の `VK_TAB` を書く。注の否の条件に「返したキーが確定の結果より先・二重・無い」と「`WM_KEYUP` が無い・二重」が入り、`VK_PROCESSKEY` が出ることを否としない。
2. 「### M025 の記録」に3回目（案B）の日付・CI の run の URL・Windows のビルド番号・行と合否・診断アプリの記録の項目（値は空）があり、2回目（案A）の項目と前提 A8 の項目が残る。M023・M024 の表と記録・前提の記録は base 1b25f33 から変わらず、「## M025 の確認の表」は20行のまま、2つの表の合否・備考の列は空のまま。

## Verify

```bash
set -e; export LC_ALL=C; test -f windows-sekka/docs/manual-check.md && F=windows-sekka/docs/manual-check.md; B=1b25f3307bc63c315d7e5a6c95a96df44382f93e; O="$(git show "$B:$F")"; N="$(cat "$F")"; part() { awk -v h="$1" '$0==h{p=1;print;next} p&&/^##+ /{exit} p{print}'; }; for h in "## 確認の表" "## M024 の確認の表" "### M023 の記録" "### M024 の記録" "## 前提の記録"; do [ "$(printf '%s\n' "$O" | part "$h")" = "$(printf '%s\n' "$N" | part "$h")" ] || { echo "section changed: $h"; exit 1; }; done; S="$(printf '%s\n' "$N" | part "## M025 の確認の表")"; [ "$(printf '%s\n' "$S" | grep -cE '^\| *M025-')" -eq 20 ] || { echo "M025 table must keep 20 rows"; exit 1; }; I="$(printf '%s\n' "$N" | part "## M025 の IMM32 の確認の表")"; [ "$(printf '%s\n' "$I" | grep -cE '^\| *M025-')" -eq 7 ] || { echo "IMM32 table must keep exactly 7 rows"; exit 1; }; for k in '案A' '案B' '48564363146' 'M025-IMM-1' 'M025-SC3-1' 'M025-SC3-3' 'M025-SC4-2' 'M025-SC5-1'; do printf '%s\n' "$I" | grep -qF -- "$k" || { echo "IMM32 table section lacks: $k"; exit 1; }; done; row() { printf '%s\n' "$I" | grep -E "^\| *$1 *\|"; }; for k in 'VK_PROCESSKEY' 'GCS_RESULTSTR' 'WM_KEYDOWN vk=0x0D VK_RETURN' 'WM_KEYUP vk=0x0D VK_RETURN' '<CR>'; do row M025-IMM-3 | grep -qF -- "$k" || { echo "M025-IMM-3 expectation lacks: $k"; exit 1; }; done; row M025-IMM-3 | awk '{a=index($0,"VK_PROCESSKEY"); b=index($0,"GCS_RESULTSTR"); c=index($0,"WM_KEYDOWN vk=0x0D VK_RETURN"); d=index($0,"WM_KEYUP vk=0x0D VK_RETURN"); exit !(a && a<b && b<c && c<d)}' || { echo "M025-IMM-3 must expect PROCESSKEY, then the result, then the returned key down and up"; exit 1; }; for k in 'VK_PROCESSKEY' 'GCS_RESULTSTR' 'WM_KEYDOWN vk=0x09 VK_TAB' 'WM_KEYUP vk=0x09 VK_TAB' '<TAB>'; do row M025-IMM-4 | grep -qF -- "$k" || { echo "M025-IMM-4 expectation lacks: $k"; exit 1; }; done; row M025-IMM-4 | awk '{a=index($0,"VK_PROCESSKEY"); b=index($0,"GCS_RESULTSTR"); c=index($0,"WM_KEYDOWN vk=0x09 VK_TAB"); d=index($0,"WM_KEYUP vk=0x09 VK_TAB"); exit !(a && a<b && b<c && c<d)}' || { echo "M025-IMM-4 must expect PROCESSKEY, then the result, then the returned key down and up"; exit 1; }; ! printf '%s\n' "$I" | grep -nE 'Enter の押下に `VK_PROCESSKEY` が出ない|Tab の押下に `VK_PROCESSKEY` が出ない|`VK_PROCESSKEY` が出る）' || { echo "option A expectations remain"; exit 1; }; printf '%s\n' "$I" | grep -qF 'WM_KEYUP' || { echo "the note lacks the key-up condition"; exit 1; }; R="$(printf '%s\n' "$N" | part "### M025 の記録")"; for k in 'A8' '再確認' '診断アプリ' 'Get-ItemProperty' '3回目の確認（案B の直しの後）の日付:' '3回目の確認の CI の run の URL' '3回目の確認の Windows のビルド番号' '3回目の確認した行と合否' '3回目の診断アプリの記録'; do printf '%s\n' "$R" | grep -qF -- "$k" || { echo "M025 record lacks: $k"; exit 1; }; done; echo ok
```
<!-- T004・T007 の Verify（M023・M024 の節と前提の記録が base のまま、M025 の表の20行、IMM32 の表の7行と字面、PowerShell の書き方、HKCU の Run だけ）は files の重なりで orchestrator がこの task の land にも走らせる。合否・備考の列と記録の値は見ない（T010 が埋めても落ちない、LESSONS 022）。 -->

Heavy: no

## Log

- 2026-12-11 — created by planner（build-repair、案A の手確認の否と利用者の裁定 2026-12-11「(1) 案B を実装する」）
- 2026-12-11 — build_T009: `windows-sekka/docs/manual-check.md` を案B に合わせた。冒頭の説明に案B の1文を足し、準備 9 の `VK_PROCESSKEY` の読み方に「CUAS の文脈で確定してから素通しするキーの押下にも出て、案B ではその後に返した元のキーの `WM_KEYDOWN`・`WM_KEYUP` が1つずつ届く（scan は押したキーと同じ。離したときの `WM_KEYUP vk=0xE5 VK_PROCESSKEY … up` が出ることもある）」を足した。「## M025 の IMM32 の確認の表」の前書きを、案A（2回目の確認、CI の run 48564363146 で `M025-IMM-1`・`M025-SC3-1` 否、元のキーが確定の結果より先）と案B（Test 段・本番段とも食べ、本番段で確定の後に元のキーの down・up を同じスレッドのフォーカス窓へ post で返す。普通の TSF の文脈は不変）の2回の直しと、3回目の再確認の範囲（7行と `M025-SC3-1`・`M025-SC3-3`・`M025-SC4-2`・`M025-SC5-1`）に直した。7行の id・数はそのまま、`M025-IMM-2` に「語の前に入らない」を足し、`M025-IMM-3`・`M025-IMM-4` の期待を `VK_PROCESSKEY` の押下 → `GCS_RESULTSTR` の確定の結果 → 返した `WM_KEYDOWN`（scan=0x1C／0x0F）1つ → `WM_KEYUP … up` 1つの順に直した（T008 の `replay.rs` の `key_message` と `tsf/replay_window.rs` の単体テストの lParam 0x001C_0001・0xC01C_0001、down・up が1組に合わせた）。注の否の条件を案B に（返したキーが先・二重・無い、`WM_KEYUP` が無い・二重・down より先）し、`VK_PROCESSKEY` を否としないと書いた。「### M025 の記録」の2回目の項目に「案A」を添え、3回目（案B）の5項目（値は空）を足した。M023・M024 の表と記録・前提の記録・「## M025 の確認の表」は変えていない。Verify（dispatch_driver verify）: pass（`ok`）、`--with-regressions` で T004・T007 も pass。
- 2026-12-11 — orchestrator Verify (sidecar gsd-path-verify/task-t009-verify): pass, exit 0; output tail:
  ```
  ok
  ```
- 2026-12-11 — orchestrator regression Verify of T004 (sidecar gsd-path-verify/task-t009-verify): pass, exit 0; output tail:
  ```
  ok
  ```
- 2026-12-11 — orchestrator regression Verify of T007 (sidecar gsd-path-verify/task-t009-verify): pass, exit 0; output tail:
  ```
  ok
  ```
