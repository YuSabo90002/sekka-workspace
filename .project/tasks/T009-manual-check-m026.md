---
id: T009
title: 手順書に、設定のダイアログの置き方・起こし方とプロトコル版 4 の TIP（x64・x86）・サーバ・ダイアログの入れ替えの順を準備に足し、設定のダイアログ・SandS・sticky shift・選択キーと横並び・不正な値の知らせ・CUAS の記録だけの行の「M026 の確認の表」と「M026 の記録」欄を足す
wave: 2
deps: [T005, T006, T007, T008]
status: done
agent: build_T009
base: 058801b03a8bc6b3d09397f5f097780336186a2a
worktree: null
task_branch: null
files:
  - windows-sekka/docs/manual-check.md
---

# T009 — 手順書の M026 の確認の表と準備

## Context

3つの surface（設定のダイアログ・Win11 仮想環境のメモ帳・Win11 仮想環境の Edge）は作者の Windows 11 / x64 の仮想環境（WinBoat、UAC が切れていてアプリは High）でしか見られず、その walkthrough は手順書 `windows-sekka/docs/manual-check.md` の打鍵と期待結果の表と記録欄で行う（憲章 II、SYNTHESIS「手確認」、PLAN の Surface contract）。手順書は今、準備 1〜9、M023〜M025 の表と記録、T004・T005 の「M026 の SandS の先行確認」とその記録、前提の記録を持つ。M026 では、wave 2 で T006 がプロトコルを版 4 にし（版の違う TIP とサーバは話せない）、T007 が TIP に接続中の知らせと横並びの候補ウィンドウを、T008 が設定のダイアログ `sekka-settings.exe` を足した。INTENT E16 は手順書に TIP（x64・x86）とサーバを入れ替える順を書くことを、E7 は CUAS の文脈（Notepad++ の 32 ビット版）での Space のタップを記録だけの行として足すこと（合否は M027 の通しの確認で問う）を求める。手順書の期待は libsekka の実の動き（T002 の `windows-sekka/server/tests/settings.rs`・T006 の `windows-sekka/server/tests/reload.rs` の打鍵列）と突き合わせて書き（LESSONS 023）、学習で第1候補が変わるので「その時の第1候補」の相対の書き方で書き、表の前に学習の注を置く（LESSONS 024）。SandS・sticky shift・ヒント・選択キーの期待は fcitx5-sekka の README の該当の節と同じ。PowerShell の書き方で書く（LESSONS 025）。

## Approach

- 冒頭の説明を、設定ファイルと設定のダイアログ・SandS と sticky shift・横並びを M026 で足した（確かめるのは「M026 の確認の表」）、インストーラは M027 の書き方に直す。
- 準備に足す（既存の手順の番号と中身は、M026 のものを足すのに要るところだけ直す。M023〜M025 の表と記録の中身は変えない）:
  - バイナリ: 同じ CI の run から `windows-sekka-x64` の `sekka_tip.dll`・`sekka-server.exe`・`sekka-settings.exe` と、`windows-sekka-x86` の `sekka_tip.dll` を取る。M026 でプロトコルが版 4 になった。
  - 入れ替えの順（E16）: TIP（x64・x86）とサーバとダイアログを必ず同じ run から入れ替える順を書く（例: Sekka を使っているアプリを閉じる → タスク マネージャーで `sekka-server.exe` を終了させる → 4つのファイルを置き換え `Unblock-File` する → 必要なら `regsvr32`（x64）と SysWOW64 の `regsvr32`（x86）で登録し直す → アプリを開いて打つ。DLL がアプリに読まれていて置き換えられないときはサインアウトしてから）。途中で版が混ざると英字がそのまま入り「つながりません」の知らせが1回出ることを書く。
  - 設定のダイアログ: `sekka-settings.exe` を `C:\Program Files\Sekka\` に置き、エクスプローラで直接起こす（スタートメニューの入口は M027）。設定ファイルは `%APPDATA%\Sekka\config.json`（詳しくは T010 が書く設定の文書 docs/settings.md）。表を打つ前に `config.json` を消し（`Remove-Item "$env:APPDATA\Sekka\config.json"`）、サーバを起こし直して既定値から始める。
  - 辞書のパスの確認のための2つ目の置き場所（例: マスター辞書を `C:\SekkaDict\master-dict.db` に写す）。
- 「## M026 の確認の表」を「## M026 の SandS の先行確認」の後、「## 記録欄」の前に足す。表の前に学習の注（その時の第1候補）と、各行は前の行の確定が終わった空のプリエディットから始めること、行ごとにダイアログで設定を変えて保存すること、を置く。列は既存の表と同じ `| id | 手順 | 期待 | 合否 | 備考 |` で、合否と備考は空。ちょうど次の21行（id はこのとおり。手順と期待は coder が PLAN の Surface contract の walkthrough と上のテストから書く）:
  - `M026-SC5-1`: `config.json` が無い状態でダイアログを開くと fcitx5-sekka と同じ既定値が出て、メモ帳で `Kanji` + Ctrl-J がその時の第1候補。
  - `M026-SC5-2`: そのまま保存すると `%APPDATA%\Sekka\config.json` ができる（`Get-Content` で8つの名前が見える）。
  - `M026-SC1-1`: 変換キーを Ctrl-O にして保存し、開いたままのメモ帳で `Kanji` + Ctrl-O がその時の第1候補、`Kanji` + Ctrl-J は変換されない（Ctrl-J は素通しか、libsekka の結果のまま）。
  - `M026-SC1-2`: 変換キーを Ctrl-J と Ctrl-O の2つにして、どちらでも変換できる（E2）。
  - `M026-E3`: メモ帳で `kanji` をプリエディットに置いたままダイアログで保存しても、プリエディットが残り、続けて Ctrl-J で変換できる。
  - `M026-SC1-3`: 辞書のパスを2つ目の置き場所に変えて保存し、次の打鍵から変換が続き、元の `master-dict.db` の名前を変えられる（サーバが手放した）。
  - `M026-SC1-4`: 辞書のパスを開けないパスに変えて保存し、変換が前の辞書のまま続き、メモ帳の次の打鍵で入力位置の近くのポップアップに日本語の1行が1回出て、続く打鍵では出ない。終わったら空に戻す。
  - `M026-SC5-3`: 変換キーを全部消して保存しようとすると保存されず、不正な項目（`TriggerKey`）が出る。
  - `M026-N7`: 「キーを押して追加」で Win+J・Alt+Tab を押すと受け付けず、その旨が出る。
  - `M026-SC5-4`: `config.json` に読めないキーの文字列（例 `"HintKey": "Ctrl+;"`）と範囲外の選択肢（例 `"SelectionKeys": "qwerty"`）を PowerShell で書き、サーバを起こし直してメモ帳で打つと、その項目が既定値で動き、ポップアップに1回知らせが出て、続く打鍵では繰り返さない。壊れた JSON（例 `{`）でも全項目が既定値になり知らせが出る。終わったら `config.json` を消す。
  - `M026-SC2-1`: ダイアログで SandS を ON にして保存し、メモ帳で Space を押したまま `k`、Space を離して `anji` + Ctrl-J がその時の第1候補。
  - `M026-SC2-2`: メモ帳で Space だけのタップで空白が1つ、Space の押しっぱなし（リピート）の後の離しでも空白が1つ。
  - `M026-SC2-3`: Edge のテキスト欄で `M026-SC2-1`・`M026-SC2-2` と同じ結果。
  - `M026-E6`: Space を押したまま Enter・数字、プリエディットがあるときの Space のタップが fcitx5-sekka の README の SandS の節と同じ結果（T002 の `e6_` が確かめた結果）。
  - `M026-E7`: Notepad++ の 32 ビット版で Space のタップと Space を押したまま `k` の結果を記録する（記録だけの行。合否は M027 の通しの確認で問うので、合否の欄には結果を書く）。
  - `M026-SC3-1`: ダイアログで sticky shift のキーを `;` にして保存し、メモ帳で `;` → `kanji` + Ctrl-J がその時の第1候補、`;` を2回で `;` が1つ入る。
  - `M026-SC3-2`: Edge のテキスト欄で `M026-SC3-1` と同じ結果。
  - `M026-E8`: `;` の直後の BackSpace は sticky の取り消しだけ（何も消えない）、ヒントのキーも `;` のとき sticky が優先（ヒントにならない）。
  - `M026-SC4-1`: 選択キーを `1234567890`・候補の配置を横にして保存し、`Kanji` + Ctrl-J、Ctrl-J で候補ウィンドウが横並び・数字のラベル・1ページ10件（候補が10件未満のページはその数）で出て、数字のキーとクリックで選べ、候補と候補の間・ページの表示のクリックでは何も起きない。
  - `M026-SC4-2`: ヒントのキーを「消す」で空にして保存し、`Kandou;aida` + Ctrl-J で絞り込みが効かない（libsekka のまま）。
  - `M026-E16`: 入れ替えの順のとおりに TIP（x64・x86）・サーバ・ダイアログを入れ替えたこと、入れ替えの途中（版 3 の TIP と版 4 のサーバ、またはその逆）では英字がそのまま入り「つながりません」の知らせが1回出ること。
- 「### M026 の記録」を「### M026 の先行確認の記録」の後、「## 前提の記録」の前に足す。項目（`- 項目:` の行、値は空）: `日付:`、`Windows のビルド番号（`winver`）:`、`CI の run の URL（4つのファイルを同じ run から取ったこと）:`、`入れ替えの順:`、`Notepad++ の Space のタップ（M026-E7、記録だけ）:`、`各行の合否:`（表の合否の欄に書く）、`気づいたこと:`。「作者の報告をもとに書き写す。」の一文を置く。
- 「確認の表」（M023）・「M024 の確認の表」・「M025 の確認の表」・「M025 の IMM32 の確認の表」・「### M023 の記録」・「### M024 の記録」・「### M025 の記録」・「## 前提の記録」の中身は1バイトも変えない。T004・T005 の「## M026 の SandS の先行確認」と「### M026 の先行確認の記録」の中身も変えない。

## Interface contract

- ダイアログの外から見える形（T008 が定義し、T009・T010 の文書が書く）: exe は `sekka-settings.exe`（artifact `windows-sekka-x64`）で、直接起こす。保存で `%APPDATA%\Sekka\config.json` を書き（無ければ作る）、サーバに読み直しを送る。届けば次の打鍵から効き、サーバが居なければ次にサーバが起きたときに読む。不正な値（変換キーが空など）は保存しない。OS が先に取るキーは捕捉で受け付けない。
- crate `sekka-protocol` の版 4（T006 が定義し、T007 の TIP と T008 の設定のダイアログが使い、T009 の手順書が入れ替えの順を書く。版 3 からの変更点だけを示し、他は M025 のまま）:
  ```rust
  pub const PROTOCOL_VERSION: u32 = 4;

  pub enum Request {
      Hello { version: u32 },
      TestKey(KeyInput),
      ProcessKey(KeyInput),
      Reset,
      Click { index: u32 },
      /// new in version 4: read the settings file again and apply it to
      /// every connection
      ReloadSettings,
  }

  /// new in version 4: how the candidate window lays out its candidates
  #[derive(Debug, Clone, Copy, Default, PartialEq, Eq, Serialize, Deserialize)]
  pub enum CandidateLayout {
      #[default]
      Vertical,
      Horizontal,
  }

  pub struct CandidatePage {
      pub candidates: Vec<String>,
      pub labels: Vec<String>,
      pub selected: u32,
      pub page: u32,
      pub page_count: u32,
      pub first_index: u32,
      /// new in version 4: the CandidateLayout of the settings
      pub layout: CandidateLayout,
  }

  pub struct Output {
      pub eaten: bool,
      pub forward: bool,
      pub commit: String,
      pub preedit: String,
      pub cursor: u32,
      pub state: PreeditState,
      pub candidates: Option<CandidatePage>,
      pub guide: Option<Guide>,
      pub registration: Option<Registration>,
      /// new in version 4: one line for the user, Some once per connection
      /// after a reload found a problem with the settings or the dictionaries
      pub notice: Option<String>,
  }

  pub enum Response {
      Hello { version: u32, notice: Option<String> },
      Verdict(Verdict),
      Output(Output),
      /// new in version 4: the answer to ReloadSettings, sent once the
      /// settings are applied and any dictionary change is done or has failed
      Reloaded { notice: Option<String> },
      Error(String),
  }
  ```
  意味: `ReloadSettings` を受けたサーバは、起動のときと同じ設定ファイルを読み直し、全接続の context に当て直す（プリエディットは残り、押されている Space と保留の sticky は捨てる）。辞書の場所が変わっていれば owner スレッドの外で開き、開けたら全 context で差し替え、開けなければ前の辞書のまま。`Reloaded.notice` と各接続の次の `Output.notice` は、読み直しで見つけた問題の1行（`Loaded::notice` と辞書の失敗）で、最後に知らせた内容と違うときだけ各接続に1回載る。版 4 以外の `Hello` には `Response::Error`。`Verdict`・`KeyInput`・`PreeditState`・`Guide`・`Registration`・`Transport`・`CallError`・`Endpoint`・`PipeClient` は M025 のまま。
- 手順書の形（T009 が定義し、T011 が埋める）: 見出し `## M026 の確認の表`（列は `| id | 手順 | 期待 | 合否 | 備考 |`、id は `M026-SC5-1`・`M026-SC5-2`・`M026-SC1-1`・`M026-SC1-2`・`M026-E3`・`M026-SC1-3`・`M026-SC1-4`・`M026-SC5-3`・`M026-N7`・`M026-SC5-4`・`M026-SC2-1`・`M026-SC2-2`・`M026-SC2-3`・`M026-E6`・`M026-E7`・`M026-SC3-1`・`M026-SC3-2`・`M026-E8`・`M026-SC4-1`・`M026-SC4-2`・`M026-E16` の21行、合否と備考は空）と、見出し `### M026 の記録`（`- 日付:`・`- Windows のビルド番号（`winver`）:`・`- CI の run の URL…:`・`- 入れ替えの順:`・`- Notepad++ の Space のタップ…:`・`- 各行の合否:`・`- 気づいたこと:` の行、値は空）。

## Intent coverage

- SC1
- SC2
- SC3
- SC4
- SC5

## Acceptance criteria

1. SC1（手確認の walkthrough）: 「## M026 の確認の表」の `M026-SC1-1`〜`M026-SC1-4`・`M026-E3`・`M026-N7` の行が、ダイアログで変換キーを変えて保存するとメモ帳を開き直さずに次の打鍵から効くこと、2つの変換キー、プリエディットが残ること、辞書のパスの変更と開けないパスの知らせ、OS が先に取るキーを受け付けないことの期待を書く。
2. SC2（手確認の walkthrough）: `M026-SC2-1`〜`M026-SC2-3`・`M026-E6`・`M026-E7` の行が、メモ帳と Edge の SandS（押したままの英字・タップで空白1つ・リピートでも1つ・Space を押したままの Enter・プリエディットがあるときのタップ）と、Notepad++ の 32 ビット版の記録だけの行（E7）を書く。
3. SC3（手確認の walkthrough）: `M026-SC3-1`・`M026-SC3-2`・`M026-E8` の行が、メモ帳と Edge の sticky shift（キー → `kanji` + Ctrl-J、2回で文字が1つ、直後の BackSpace は取り消しだけ、ヒントのキーと同じなら sticky が優先）を書く。
4. SC4（手確認の walkthrough）: `M026-SC4-1`・`M026-SC4-2` の行が、数字の選択キーと横並び（1ページ10件・数字のラベル・横並び・数字のキーとクリックで選べる・候補の間とページの表示では何も選ばない）と、ヒントのキーを空にしたときに絞り込みが効かないことを書く。
5. SC5（手確認の walkthrough）: 準備にダイアログの置き方と直接の起こし方、`config.json` の場所と消し方、プロトコル版 4 の入れ替えの順（E16、版が混ざると「つながりません」が1回）があり、`M026-SC5-1`〜`M026-SC5-4`・`M026-E16` の行が、既定値、保存で `config.json` ができること、不正な値を保存しないこと、手で書いた不正な値と壊れた JSON がその項目（全項目）を既定値に戻してポップアップに1回知らせること、入れ替えの順を書く。「### M026 の記録」の欄がある。M023〜M025 の節と前提の記録は base 06c39c3 から変わらない。

## Verify

```bash
set -e; export LC_ALL=C; B=06c39c3e0ca17d9d744107247870c05b4a1c1427; F=windows-sekka/docs/manual-check.md ; test -f "$F"; O="$(git show "$B:$F")"; N="$(cat "$F")"; part() { awk -v h="$1" '$0==h{p=1;print;next} p&&/^##+ /{exit} p{print}'; }; for h in "## 確認の表" "## M024 の確認の表" "## M025 の確認の表" "## M025 の IMM32 の確認の表" "### M023 の記録" "### M024 の記録" "### M025 の記録" "## 前提の記録"; do [ "$(printf '%s\n' "$O" | part "$h")" = "$(printf '%s\n' "$N" | part "$h")" ] || { echo "section changed: $h"; exit 1; }; done; [ "$(printf '%s\n' "$N" | part "## M026 の SandS の先行確認" | grep -cE '^\| *M026-W1-')" -eq 7 ] || { echo "early table changed"; exit 1; }; S="$(printf '%s\n' "$N" | part "## M026 の確認の表")"; [ -n "$S" ] || { echo "no M026 table"; exit 1; }; printf '%s\n' "$S" | grep -qF '学習' && printf '%s\n' "$S" | grep -qF 'その時の第1候補' || { echo "no learning note in the M026 table"; exit 1; }; for id in M026-SC5-1 M026-SC5-2 M026-SC1-1 M026-SC1-2 M026-E3 M026-SC1-3 M026-SC1-4 M026-SC5-3 M026-N7 M026-SC5-4 M026-SC2-1 M026-SC2-2 M026-SC2-3 M026-E6 M026-E7 M026-SC3-1 M026-SC3-2 M026-E8 M026-SC4-1 M026-SC4-2 M026-E16; do printf '%s\n' "$S" | grep -qE "^\| *${id} *\|" || { echo "M026 table lacks $id"; exit 1; }; done; [ "$(printf '%s\n' "$S" | grep -cE '^\| *M026-')" -eq 21 ] || { echo "M026 table must have exactly 21 rows"; exit 1; }; R="$(printf '%s\n' "$N" | part "### M026 の記録")"; for k in '日付:' 'Windows のビルド番号' 'CI の run の URL' '入れ替えの順' 'Notepad++' '各行の合否' '気づいたこと'; do printf '%s\n' "$R" | grep -qF -- "$k" || { echo "M026 record lacks $k"; exit 1; }; done; printf '%s\n' "$N" | awk '/^## M026 の SandS の先行確認$/{a=NR} /^## M026 の確認の表$/{b=NR} /^## 記録欄$/{c=NR} /^### M026 の先行確認の記録$/{d=NR} /^### M026 の記録$/{e=NR} /^## 前提の記録$/{f=NR} END{exit !(a<b && b<c && c<d && d<e && e<f)}' || { echo "M026 sections are out of place"; exit 1; }; for k in 'sekka-settings.exe' 'config.json' 'Remove-Item' '版 4' 'つながりません' 'Ctrl-O' 'SandS' 'Notepad++' '横' '1234567890' 'settings.md'; do grep -qF -- "$k" "$F" || { echo "manual-check.md lacks: $k"; exit 1; }; done; echo ok
```
<!-- 手順書は、M023〜M025 の部分と前提の記録が milestone の base 06c39c3 のまま、先行確認の表が7行のまま、M026 の表（ちょうど21行）と記録の欄と準備の字面があることだけを見る。合否の列と記録の値は見ない（T011 が埋めても落ちない、LESSONS 022）。 -->

Heavy: no

## Log

- 2026-12-12 — created by planner
- 2026-12-12 — build_T009: ready。`windows-sekka/docs/manual-check.md` だけを変更。冒頭の説明を M026（設定ファイルとダイアログ・SandS と sticky shift・横並び・不正な値の知らせ・プロトコル版 4、インストーラは M027）に直した。準備 2 に `sekka-settings.exe` と版 4 を足し、準備 10（設定のダイアログの置き方・直接の起こし方・見方〔T008 の実の文言: 結果の行・断りの行・捕捉のやめ方・文字に含まれる Shift〕、`config.json` の場所と `Get-Content`・`Remove-Item`、2つ目の辞書の置き場所 `C:\SekkaDict\master-dict.db`、PowerShell の権限）と準備 11（版 4 への入れ替えの順。3 でサーバだけを版 4 にして版の混ざり〔英字のまま・「つながりません」1回〕を見る、4つのファイルを同じ run から、使用中ならサインアウト、登録はそのまま・必要なら regsvr32 x64/SysWOW64）を足した。「## M026 の確認の表」（学習の注・各行の始め・行ごとの保存、21行、合否と備考は空）と「### M026 の記録」（7項目、値は空）を足した。期待は config crate の知らせの文（`Loaded::notice`）・サーバの辞書の知らせ（owner.rs）・ダイアログの結果の行（form.rs・reload.rs・capture.rs・dialog.rs）・`server/tests/settings.rs`・`reload.rs` の打鍵列と突き合わせた。判断の記録: (1) オーケストレータの brief の指示（作者への約束）により、「## M026 の SandS の先行確認」の準備の「一般ユーザーの PowerShell（管理者として実行しない）」の1文に、UAC が切れた WinBoat では管理者で開くがそれでよい旨（`$env:APPDATA` は同じ利用者）を足した。Approach の「先行確認の中身は変えない」と字面は食い違うが、表の7行と記録は変えていない（Verify は表の7行だけを見る）。(2) `M026-E3` は `kanji` でなく `Kan` → 保存 → `ji` + Ctrl-J にした（小文字の `kanji` は変換されないため。reload.rs の `e3_` と同じ形）。メモ帳がフォーカスの移りで自分で composition を終えうる（M025-SC1-4）ので、その場合は備考に書き作者が判断すると書いた。(3) `M026-SC4-1` は候補の多い `Kou` を使った。`M026-SC4-2` は sticky を先に消し（`;` が sticky だと絞り込みが無いのが自明になるため）、ヒントありの1回目と比べる形にした。Verify（dispatch_driver verify）: pass（exit 0、stdout `ok`）。
- 2026-12-12 — orchestrator Verify (sidecar gsd-path-verify/task-t009-verify): pass, exit 0; output tail:
  ```
  ok
  ```
- 2026-12-12 — orchestrator regression Verify of T004 (sidecar gsd-path-verify/task-t009-verify): pass, exit 0; output tail:
  ```
  ok
  ```
- 2026-12-12 — orchestrator regression Verify of T005 (sidecar gsd-path-verify/task-t009-verify): pass, exit 0; output tail:
  ```
  ok
  ```
