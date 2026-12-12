---
id: T008
title: 手順書を setup.exe で入れる形に書き直し（手で入れた版を外す手順、HKCU の Run の暫定手順を外す）、7つの surface の walkthrough の「M027 の確認の表」と記録欄・性能の記録の欄を足し、DOCS-AUDIT #2・#3（憲章 6.2.3）・#4（M023 の注記）と設定の文書の古い記述を直す
wave: 2
deps: [T003, T005, T007]
status: done
agent: build_T008
base: 31cafed114ff3238bf32f687fbfd862961963ac5
worktree: null
task_branch: null
files:
  - windows-sekka/docs/manual-check.md
  - windows-sekka/docs/settings.md
  - .specify/memory/constitution.md
---

# T008 — 手順書の M027 の確認の表と文書の直し

## Context

INTENT SC1〜SC5・SC9・SC10 は（INTENT C3 で SC4 から Edge を SC9 に、SC5 からストアアプリを SC10 に分けた）、setup.exe で入れた環境で作者が手順書の行を打って確かめる（Surfaces: setup.exe のインストーラ、Windows のインストールされているアプリの一覧、スタートメニューの設定のショートカット、Win11 仮想環境のメモ帳、Win11 仮想環境の Edge、Notepad++ の 32 ビット版、AppContainer のストアアプリ）。PLAN.md の Surface contract が各 surface の Entry・States・Walkthrough と行の id を決めている（setup.exe のインストーラは T004 の先行確認の表が届け、ほかの6つはこの task の表が届ける）。手順書 `windows-sekka/docs/manual-check.md` は今、準備 1〜11（artifact から手で置き `regsvr32` で登録する手順、Linux で辞書を作る準備 3、HKCU の Run の準備 7、版 4 の入れ替えの順の準備 11）、M023〜M026 の表と記録、T004・T005 が足した「M027 のインストーラの先行確認」と記録、前提の記録を持つ。T002・T007 が setup.exe の入れる道と削除・入れ直しの道（`--remove-profile` → `--stop` → `taskkill` → ファイルの削除と `DllUnregisterServer`、使用中の DLL だけ再起動時、`%APPDATA%\Sekka` を残す）を作り、T006 がプロトコルを版 5 にした（wave 1 の setup.exe で入れた版は版 4 なので、入れ替えは前の版を外してから行う）。T003 が `[PERF]` の3行の形を決めた。

DOCS-AUDIT.md の User rulings（2026-12-12、INTENT C1）: #2・#3 fix-doc — 憲章 `.specify/memory/constitution.md` の基本方針の「後のmilestoneで設定exeとインストーラを加える。」（38行目）と、原則 III の Windows の「設定は設定ファイルと設定のダイアログで行う（後のmilestone）。」（219行目）を、設定は M026、インストーラは M027 で入った形に直す（PATCH 改訂 6.2.2 → 6.2.3、承認は PR のコメントで task にしない）。#4 fix-doc — 手順書の「確認の表」（M023）・「### M023 の記録」・「## 前提の記録」（A1〜A9）に「M023 の結果は PR #24 のコメントに記録した」と注記する。設定の文書 `windows-sekka/docs/settings.md` の45〜46行目は「スタートメニューの入口とインストーラは後の milestone で足す」と書いていて、M027 で古くなる。

## Approach

- 手順書の冒頭の説明と準備を、setup.exe で入れる形に書き直す（M023〜M026 の表の行の期待は変えない）:
  - 準備 2〜5（バイナリを取る・辞書・置く・登録と削除）を「setup.exe を取る（CI の run の artifact `windows-sekka-setup`、`Unblock-File`、未署名の SmartScreen）・入れる・削除する（インストールされているアプリの一覧）・入れ直す」に替える。前に手で入れた版（M023〜M026 の `regsvr32` と HKCU の Run）と、wave 1 の setup.exe で入れた版（版 4）を外す手順を書く（E1）。辞書は setup.exe に同梱され、手で置かないこと、その出どころ（SKK-JISYO.L のコミットと SHA256、CI の ubuntu のジョブで作る）を書き、固定値の写しを T001 の Interface contract の形（`COMMIT=<40桁>` か `skk-dev/dict/<40桁>`、`SHA256` か `sha256sum` を含む行の 64 桁）で1つ以上残す（`tools/tests/test_windows_dictionary.py` の E14 の検査が読む）。
  - 準備 7（HKCU の Run に手で登録する暫定手順）を外し、サーバは setup.exe が HKLM の Run に登録してサインインのときに起きることと、サインインの直後の起動の遅れ（出る前の打鍵は英字のまま入り知らせが1回）を書く。前の版の HKCU の値を外す `Remove-ItemProperty` は「前の版を外す」手順に残す。
  - 準備 9（IMM32 の診断アプリ）は setup.exe に入らないので、artifact `windows-sekka-x86` から取る形のまま残す。準備 10（設定のダイアログ）はスタートメニューの「Sekka の設定」から開く形に、準備 11（版 4 の入れ替えの順）は「版 5 の setup.exe は前の版を外してから入れる（入れ直しの道が版 4 のサーバを止めて置き換える）」に替える。
  - PowerShell の書き方で書く（LESSONS 025）。
- 「## M027 の確認の表」を「## M027 のインストーラの先行確認」の後、「## 記録欄」の前に足す（列は `| id | 手順 | 期待 | 合否 | 備考 |`、合否と備考は空、節の中に `##`・`###` の見出しを置かない）。前書きに、打つ順（前の版を外す → SC1 → SC4 → SC9 → SC5 → SC10 → SC3 → SC2）、学習の注（その時の第1候補、LESSONS 024）、フォーカスの注（インストーラ・スタートメニュー・設定のダイアログに移った後はアプリをクリックし直す、TIP の OnSetFocus、LESSONS 026）、Notepad++ の入力補完を切る注（LESSONS 025）、作者の環境は UAC が切れていて管理者の確認が出ないこと（E3）を書く。行は PLAN.md の Surface contract の walkthrough の id で、少なくとも次を置く（id は `M027-SC<n>-<m>`）:
  - `M027-SC1-1`〜: 前の版（wave 1 の setup.exe で入れた版）を外した後、この run の setup.exe で入れ、ライセンスの画面・`C:\Program Files\Sekka` の6つ（`LICENSE`・`DICTIONARY` を含む）と `C:\Program Files (x86)\Sekka` の TIP・入れた直後のサーバ・入力方式の一覧の Sekka（1つ）・メモ帳の `Kanji` + Ctrl-J・サインインし直した後のサーバ（SC1、辞書もサーバも手で置かない・起こさない）。
  - `M027-SC4-1`: スタートメニューの「Sekka の設定」→ 変換キーを Ctrl-O に変えて保存 → 開いたままのメモ帳で `Kanji` + Ctrl-O → 戻す（N8: 管理者の確認が出ない）。`M027-SC4-2`〜: 「確認の表」（M023）・「M024 の確認の表」・「M025 の確認の表」・「M026 の確認の表」のメモ帳の行を表ごとに1行で（全行が各表の期待どおりなら 合、否の行の id を備考に）。SandS・sticky shift・選び直し・文字種の切り替え・取消・ヒント・単語登録が含まれることを手順に書く。
  - `M027-SC9-1`: Edge のテキスト欄で `Kanji` + Ctrl-J・`kanJi` + Ctrl-J。`M027-SC9-2`〜: SC4 と同じ M023〜M026 の表の Edge の行（アドレスバーとテキスト欄）を表ごとに1行で（全行が各表の期待どおりなら 合、否の行の id を備考に）。
  - `M027-SC5-1`・`M027-SC5-2`: Notepad++ の 32 ビット版（setup.exe が `C:\Program Files (x86)\Sekka` に置いた x86 の TIP）で「M025 の確認の表」「M025 の IMM32 の確認の表」の Notepad++ の行（M025 の成功基準 2）、SandS を ON にした Space のタップ（M026 E7 の合否、空白1つ）。
  - `M027-SC10-1`・`M027-SC10-2`: サインインし直した直後のストアアプリの `Kanji` + Ctrl-J と、「M025 の確認の表」のストアアプリの行（M025 の成功基準 3、M025 で選んだ付箋、`Integrity Level` が AppContainer）。
  - `M027-SC3-1`〜`M027-SC3-3`: メモ帳で Ctrl-R で語を登録 → メモ帳を開いたまま同じ setup.exe を実行 → 失敗せずに終わり再起動を案内される → 再起動の後に変換でき、登録した語が残る。
  - `M027-SC2-1`〜`M027-SC2-3`: サーバが動いていてメモ帳を開いた状態で、インストールされているアプリの一覧から削除 → `sekka-server.exe` が止まる・入力方式の一覧から消える・（再起動の後に）`C:\Program Files\Sekka` と `C:\Program Files (x86)\Sekka` に Sekka のファイルが無い・`%APPDATA%\Sekka` の `user-dict.db`（と `config.json`）が残る（`Get-ChildItem` で見る）。
  - 期待は T006・T007 の振る舞い（削除の順、使用中の DLL だけ再起動時、`%APPDATA%\Sekka` を残す、入れ直しで語が残る）と M023〜M026 の表のとおりに書き、記録だけの行は置かない（どの行も 合 か 否）。
- 記録欄に「### M027 の記録」と「### M027 の性能の記録」を「### M027 の先行確認の記録」の後、「## 前提の記録」の前に足す。「M027 の記録」の項目（`- 項目:` の行、値は空）: `日付:`、`Windows のビルド番号（`winver`）:`、`CI の run の URL（setup.exe を取った run）:`、`前の版を外したこと:`、`再起動の案内（入れ直しと削除）:`、`SmartScreen・Defender の反応:`、`各行の合否:`、`気づいたこと:`。「M027 の性能の記録」の項目: `CI の run の URL（windows-sekka-tsf ジョブ）:`、`memory の行:`、`activate の行:`、`latency の行:`、`判定:`。前書きに、T003 の Interface contract の `[PERF]` の3行をそのまま写すこと、上限（`sum_kib` 45000 以下〔45MB、MB は 1000 KiB〕、activate 200ms 以下、latency の中央値と最大値が 100ms 未満、E10）、行が出なかった run は同じコミットで再実行し3回続けて出なければ止めて作者に聞くこと（E11）を書く。どちらも「作者の報告をもとに書き写す。」の一文を置く。
- DOCS-AUDIT #4: 「## 確認の表」（M023）・「### M023 の記録」・「## 前提の記録」のそれぞれの見出しの直後に、`M023 の結果は PR #24 のコメントに記録した` を含む1行の注記を足す（例「M023 の結果は PR #24 のコメントに記録した（この節の空欄は M023 のときのまま残す）。」）。それ以外の行は1バイトも変えない。
- DOCS-AUDIT #2・#3（憲章）: 38行目の「後のmilestoneで設定exeとインストーラを加える。」を、設定 exe（設定ファイルと設定のダイアログ）は M026、インストーラ（Inno Setup の setup.exe）は M027 で加えた形に直す。219行目の「設定は設定ファイルと設定のダイアログで行う（後のmilestone）。」を「（後のmilestone）」の無い形（M026 で入った）に直す。末尾の版の行を `**Version**: 6.2.3 | **Ratified**: 2026-03-03 | **Last Amended**: <書いた日>` にする（PATCH: 明確化）。ほかの文は変えない。
- 設定の文書 `windows-sekka/docs/settings.md`: 「スタートメニューの入口とインストーラは後の milestone で足す」を、setup.exe で入れるとスタートメニューの「Sekka の設定」から開けること（入口の exe は `C:\Program Files\Sekka\sekka-settings.exe`）に直す。ほかの記述は変えない。
- N11・N12（judgment: 「Edge でも TIP の読み書きはパイプだけであることを最終レビューがコードで確かめる」「入れた版でも TIP の読み書きはパイプだけで、設定と辞書を読むのはサーバだけであることを最終レビューがコードで確かめる」）: この task は文書だけで TIP を変えない。手順書の Edge とストアアプリの行の期待に、TIP にファイル・レジストリを読み書きさせる手順（TIP の設定ファイル・辞書を手で置くなど）を書かない。設定はスタートメニューの「Sekka の設定」（サーバが読む `%APPDATA%\Sekka\config.json`）で変え、辞書は setup.exe がサーバの隣に置く、と書く。
- 「M024 の確認の表」〜「M026 の確認の表」、「### M024 の記録」〜「### M026 の記録」、T004・T005 の「M027 のインストーラの先行確認」と「### M027 の先行確認の記録」は変えない。windows-sekka の README は M028 なので作らない（INTENT Scope: out）。

## Interface contract


- 手順書の形（T008 が定義し、T009 が埋める）: 見出し `## M027 の確認の表`（列は `| id | 手順 | 期待 | 合否 | 備考 |`、id は `M027-SC<n>-<m>` の形で、`M027-SC1-`・`M027-SC2-`・`M027-SC3-`・`M027-SC4-`・`M027-SC5-`・`M027-SC9-`・`M027-SC10-` の行がそれぞれ1つ以上、`M027-SC2-1`〜`M027-SC2-3`・`M027-SC3-1`〜`M027-SC3-3`・`M027-SC4-1`・`M027-SC5-1`・`M027-SC5-2`・`M027-SC9-1`・`M027-SC10-1`・`M027-SC10-2` がある、合否と備考は空、節の中に `##`・`###` の見出しが無い）、見出し `### M027 の記録`（`- 日付:`・`- Windows のビルド番号（`winver`）:`・`- CI の run の URL…:`・`- 前の版を外したこと:`・`- 再起動の案内…:`・`- SmartScreen・Defender の反応:`・`- 各行の合否:`・`- 気づいたこと:`、値は空）、見出し `### M027 の性能の記録`（`- CI の run の URL（windows-sekka-tsf ジョブ）:`・`- memory の行:`・`- activate の行:`・`- latency の行:`・`- 判定:`、値は空）。
- 記録の行（T003 が定義し、T008 の手順書の「M027 の性能の記録」の欄と T009 の書き写しが読む）。値は 10 進、KiB は バイト ÷ 1024 の整数、ms は小数 3 桁、`tip_delta_kib`・`sum_kib` は負もありうる:
  ```
  [PERF] memory server_working_set_kib=<n> server_private_usage_kib=<n> host_without_sekka_kib=<n> host_with_sekka_kib=<n> tip_delta_kib=<n> sum_kib=<n> limit_kib=45000
  [PERF] activate ms=<x.xxx> limit_ms=200
  [PERF] latency count=23 dropped=3 median_ms=<x.xxx> max_ms=<x.xxx> limit_ms=100
  ```
  `tip_delta_kib = host_with_sekka_kib - host_without_sekka_kib`、`sum_kib = server_working_set_kib + tip_delta_kib`。判定（T009）: `sum_kib <= 45000`（45MB、MB は 1000 KiB と数える、Linux の `e2e/test_rss_budget.py` と同じ）、`activate ms <= 200`、`median_ms < 100` かつ `max_ms < 100`（E10）。測れなかったときは `[PERF] fail <理由>`。
- setup.exe（T002 が定義し、T004・T007・T008 が使う）: `windows-sekka/installer/sekka.iss` から作る `sekka-<windows-sekka の版>-setup.exe`（いまは `sekka-0.1.0-setup.exe`）、artifact `windows-sekka-setup`。配置は `{app}` = `{commonpf64}\Sekka`（`C:\Program Files\Sekka`。`sekka_tip.dll`・`sekka-server.exe`・`sekka-settings.exe`・`master-dict.db`・`LICENSE`・`DICTIONARY`）と、x86 の TIP の `{commonpf32}\Sekka`（`C:\Program Files (x86)\Sekka`。`sekka_tip.dll`）。HKLM の Run の値の名前は `Sekka`。スタートメニューの項目の名前は「Sekka の設定」。T004・T008 の手順書がこの名前を書く。
- 削除・入れ直しの順（T007 が定義し、T008 の手順書の期待が書く）: 削除 = `--remove-profile` → `--stop` → `taskkill /F /IM sekka-server.exe` → ファイルの削除と `DllUnregisterServer`（使用中の DLL は再起動時）、`%APPDATA%\Sekka` は残る。入れ直し = `--stop` → `taskkill /F /IM sekka-server.exe` → ファイルの置き換え（使用中の TIP の DLL だけ再起動時）→ `--add-profile` → サーバの起動。
- 辞書の固定値の写し（T001 が定義し、T008 が手順書を書き直すときも守る）: `windows-sekka/docs/manual-check.md` に、`COMMIT=<40桁>` か `skk-dev/dict/<40桁>` の形の SKK-JISYO.L のコミットと、`SHA256` か `sha256sum` を含む行の 64 桁の SHA256 が1つ以上あり、すべて `FetchSkkJisyo.cmake` と同じ。`tools/tests/test_windows_dictionary.py` がこれを縛る。

## Intent coverage

- SC1
- SC2
- SC3
- SC4
- SC5
- SC9
- SC10

## Acceptance criteria

1. SC1: 「## M027 の確認の表」に `M027-SC1-*` の行があり、前の版を外した後にこの run の setup.exe で入れ、ライセンスの画面・`LICENSE`・`DICTIONARY` を含む配置・サーバ・入力方式の一覧・メモ帳の `Kanji` + Ctrl-J・サインインし直した後のサーバの期待を書く。準備は setup.exe で入れる形で、HKCU の Run に手で登録する手順（`Set-ItemProperty` で HKCU の Run に書く行）が準備に無く、前に手で入れた版と wave 1 の版を外す手順がある（E1）。
2. SC2（Windows のインストールされているアプリの一覧の surface の walkthrough）: `M027-SC2-1`〜`M027-SC2-3` がサーバが動いている状態の削除・サーバの停止・入力方式の一覧から消えること・（再起動の後の）ファイルの削除・`%APPDATA%\Sekka` が残ることの期待を書く。
3. SC3（Win11 仮想環境のメモ帳の surface の walkthrough）: `M027-SC3-1`〜`M027-SC3-3` が語の登録・メモ帳を開いたままの同じ版の入れ直し（失敗せずに終わり、再起動の案内）・再起動の後の変換と登録した語の期待を書く。
4. SC4（スタートメニューの設定のショートカットの surface の walkthrough）: `M027-SC4-1` がスタートメニューの「Sekka の設定」で変換キーを変えて次の打鍵から効くこと（管理者の確認が出ない、N8）を、`M027-SC4-2` 以降が M023〜M026 の表のメモ帳の行を入れた版で打つこと（選び直し・文字種の切り替え・取消・ヒント・単語登録・SandS・sticky shift を含む）を書く。
5. SC5（Notepad++ の 32 ビット版の surface の walkthrough）: `M027-SC5-1`・`M027-SC5-2` が、setup.exe が `C:\Program Files (x86)\Sekka` に置いた x86 の TIP での Notepad++ の 32 ビット版の M025 の成功基準 2 の行と M026 E7 の Space のタップの合否を書く。
6. SC9（Win11 仮想環境の Edge の surface の walkthrough）: `M027-SC9-1` が Edge のテキスト欄の変換を、`M027-SC9-2` 以降が SC4 と同じ M023〜M026 の表の Edge の行を入れた版で打つことを書く（TIP に読み書きさせる手順が無い、N11）。
7. SC10（AppContainer のストアアプリの surface の walkthrough）: `M027-SC10-1`・`M027-SC10-2` がサインインし直した直後のストアアプリの変換と M025 の成功基準 3 のストアアプリの行を書く（設定と辞書を読むのはサーバだけ、N12）。
8. DOCS-AUDIT #2・#3（fix-doc）: 憲章に「後のmilestoneで設定exeとインストーラを加える」「設定は設定ファイルと設定のダイアログで行う（後のmilestone）」の字面が無く、版が 6.2.3。#4（fix-doc）: 「## 確認の表」・「### M023 の記録」・「## 前提の記録」に「M023 の結果は PR #24 のコメントに記録した」の注記があり、その行を除けば base ed6ed2c のまま。`settings.md` に「スタートメニューの入口とインストーラは」の古い字面が無く、スタートメニューの「Sekka の設定」を書く。「### M027 の記録」と「### M027 の性能の記録」の欄があり、M024〜M026 の節と記録は base ed6ed2c のまま。手順書の固定値の写しが残り、`tools/tests/test_windows_dictionary.py` が緑。

## Verify

```bash
set -e; export LC_ALL=C; B=ed6ed2c1a6d3a88ae0b8926588b98b47ea1404c7; F=windows-sekka/docs/manual-check.md ; git show "$B:$F" > /dev/null; python3 - "$F" "$B" <<'PY'
import re, subprocess, sys
path, base = sys.argv[1], sys.argv[2]
text = open(path, encoding="utf-8").read()
new = text.split("\n")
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
NOTE = "M023 の結果は PR #24 のコメントに記録した"
for h in ("## 確認の表", "### M023 の記録", "## 前提の記録"):
    sec = part(new, h)
    assert NOTE in sec, "no #4 note in " + h
    kept = "\n".join(l for l in sec.split("\n") if NOTE not in l)
    assert kept == part(old, h), "M023 section changed beyond the note: " + h
prep = []
on = False
for line in new:
    if line == "## 準備":
        on = True
        continue
    if on and re.match(r"^## ", line):
        break
    if on:
        prep.append(line)
prep = "\n".join(prep)
assert "setup.exe" in prep and "windows-sekka-setup" in prep, "preparation does not use setup.exe"
assert not re.search(r"Set-ItemProperty[^\n]*HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Run", prep), "the HKCU Run registration is still in the preparation"
assert "Remove-ItemProperty" in prep, "no step to remove the earlier HKCU Run value"
t = part(new, "## M027 の確認の表")
assert t, "no M027 table"
assert not re.search(r"(?m)^###", t)
ids = re.findall(r"(?m)^\| *(M027-SC\d+-\d+) *\|", t)
assert len(ids) == len(set(ids)), "repeated ids"
need = ["M027-SC2-1", "M027-SC2-2", "M027-SC2-3", "M027-SC3-1", "M027-SC3-2", "M027-SC3-3", "M027-SC4-1", "M027-SC5-1", "M027-SC5-2", "M027-SC9-1", "M027-SC10-1", "M027-SC10-2"]
for i in need:
    assert i in ids, "missing row " + i
for p in ("M027-SC1-", "M027-SC4-", "M027-SC9-"):
    assert any(i.startswith(p) for i in ids), "missing rows " + p
assert sum(1 for i in ids if i.startswith("M027-SC4-")) >= 2, "SC4 needs the shortcut row and the table rows"
assert sum(1 for i in ids if i.startswith("M027-SC9-")) >= 2, "SC9 needs the text field row and the Edge table rows"
for k in ("setup.exe", "インストールされているアプリ", "Sekka の設定", "Notepad++", "ストアアプリ", "Edge", "メモ帳", "その時の第1候補", "APPDATA", "再起動", "sekka-server.exe", "LICENSE", "DICTIONARY", "Ctrl-R", "SandS", "Program Files (x86)", "UAC"):
    assert k in t, "M027 table lacks " + k
rec = part(new, "### M027 の記録")
for k in ("日付:", "Windows のビルド番号", "CI の run の URL", "前の版を外したこと", "再起動の案内", "SmartScreen", "各行の合否", "気づいたこと"):
    assert k in rec, "M027 record lacks " + k
perf = part(new, "### M027 の性能の記録")
for k in ("CI の run の URL", "memory の行", "activate の行", "latency の行", "判定", "45000", "200", "100"):
    assert k in perf, "M027 performance record lacks " + k
pos = {h: i for i, l in enumerate(new) for h in ("## M027 のインストーラの先行確認", "## M027 の確認の表", "## 記録欄", "### M027 の先行確認の記録", "### M027 の記録", "### M027 の性能の記録", "## 前提の記録") if l == h}
order = ["## M027 のインストーラの先行確認", "## M027 の確認の表", "## 記録欄", "### M027 の先行確認の記録", "### M027 の記録", "### M027 の性能の記録", "## 前提の記録"]
assert all(h in pos for h in order), pos
assert [pos[h] for h in order] == sorted(pos[h] for h in order), "M027 sections are out of place"
print("manual-check ok")
PY
C=.specify/memory/constitution.md ; ! grep -nF '後のmilestoneで設定exeとインストーラを加える' "$C"; ! grep -nF '設定は設定ファイルと設定のダイアログで行う（後のmilestone）' "$C"; grep -qF '**Version**: 6.2.3 |' "$C"; S=windows-sekka/docs/settings.md ; ! grep -nF 'スタートメニューの入口とインストーラは' "$S"; grep -qF 'Sekka の設定' "$S"; nix develop --command bash -c 'set -euo pipefail; python3 -m pytest -p no:cacheprovider -q tools/tests/test_windows_dictionary.py; echo ok'
```
<!-- 手順書の形（M027 の表の行の id と surface の言葉、記録と性能の記録の欄、準備の setup.exe 化と HKCU の Run の暫定手順の除去）、M024〜M026 が base のまま、M023 の3つの節が注記の行のほかは base のまま（#4）、憲章（#2・#3、6.2.3）と settings.md の直し、固定値の写しの検査（E14）を確かめる。合否の列と記録の値は見ない（T009 が埋めても落ちない）。 -->

Heavy: no

## Log

- 2026-12-12 — created by planner
- 2026-12-12 — build_T008: 手順書の冒頭と準備 2〜5・7・9〜11 を setup.exe で入れる形に書き直した（準備の番号は M023〜M026 の表の参照のため保った。準備 3 は同梱の辞書の出どころと固定値の写し〔COMMIT=・SHA256=〕、準備 4 は前の版〔A: wave 1 の setup.exe の版、B: 手で入れた版〕を外す PowerShell〔Remove-ItemProperty を含む〕と C の確かめ、準備 5 は入れる・削除する・入れ直すの順〔T007〕と --stop の終了コード〔T006〕、準備 7 は HKLM の Run、準備 11 は版 5 への入れ替え）。「## M027 の確認の表」（M027-SC1-1〜7・SC4-1〜5・SC9-1〜5・SC5-1〜2・SC10-1〜2・SC3-1〜3・SC2-1〜3、Enter の期待は1回で確定して改行1つ）と「### M027 の記録」（UAC の状態・サインインし直したことの欄を足した）・「### M027 の性能の記録」を足し、DOCS-AUDIT #4 の注記を M023 の3つの節の見出しの直後に置いた。憲章の38・219行目を直して 6.2.3 に、settings.md の古い一文をスタートメニューの「Sekka の設定」に直した。Verify（dispatch_driver verify）: pass（manual-check ok、test_windows_dictionary 8 passed）。tools/tests 全体 239 passed。
- 2026-12-12 — orchestrator Verify (sidecar gsd-path-verify/task-t008-verify): pass, exit 0; output tail:
  ```
  manual-check ok
  sekka-fcitx5 開発環境
    Rust:   rustc 1.100.1 (20ddd0171 2026-11-25)
    CMake:  cmake version 4.1.2
    fcitx5: 5.1.16
  
  ビルド手順:
    cd libsekka && cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib
    cd fcitx5-sekka && cmake -S . -B build -DENABLE_TEST=ON && cmake --build build
  ........                                                                 [100%]
  8 passed in 0.05s
  ok
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t008-verify' is dirty
  ```
- 2026-12-12 — orchestrator regression Verify of T004 (sidecar gsd-path-verify/task-t008-verify): pass, exit 0; output tail:
  ```
  ok
  ```
- 2026-12-12 — orchestrator regression Verify of T005 (sidecar gsd-path-verify/task-t008-verify): pass, exit 0; output tail:
  ```
  ok
  ```
