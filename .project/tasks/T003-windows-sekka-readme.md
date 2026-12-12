---
id: T003
title: windows-sekka の日英の README を書き、日英の一致と必須の節を tools の検査で縛る
wave: 2
deps: [T002]
status: pending
agent: null
base: null
worktree: null
task_branch: null
files:
  - windows-sekka/README.md
  - windows-sekka/README.en.md
  - tools/tests/test_windows_readme.py
---

# T003 — windows-sekka の日英の README を書き、日英の一致と必須の節を tools の検査で縛る

## Context

公開リポジトリ `windows-sekka` の GitHub ページ（surface、SC1）は、windows-sekka の根の `README.md`（日本語）と `README.en.md`（英語）を見せる。憲章は公開サブツリーの英語版 README を同じディレクトリの日本語版と同じ内容に保つことを求める（MUST）。windows-sekka にはまだ README が無い。中身は INTENT SC1 と Scope: in のとおり: 入れ方（GitHub のリリースのページから setup.exe を取り `SHA256SUMS` で確かめる）・消し方・打鍵表と操作表・設定の8項目・ライセンス（GPL-3.0-or-later、辞書の告知）・未署名であることと SmartScreen の警告をそのファイルについてだけ越える手順・Smart App Control の注意（SYNTHESIS「署名」）。最初のリリースは未署名（SignPath Foundation への申し込みは公開の後の人の操作）。この README は wave 2 の review の後の初回公開でそのまま公開される。

## Approach

- 打鍵表と操作表は `fcitx5-sekka/README.md` の「操作」の節（打鍵の表、Ctrl-J の3つの意味、候補ウィンドウのキー、Ctrl-R の単語登録、Ctrl-U・Ctrl-I・Ctrl-K・Ctrl-L・Ctrl-G、選び直し、SandS と sticky shift、ヒントによる候補の絞り込み）を Windows 版に合わせて写す。期待は libsekka の挙動（変換は libsekka が決める、憲章 III）で、fcitx5-sekka の README と同じ結果を書く。Windows 版に無いもの（fcitx5 の設定画面、Nix・deb・rpm）は書かない。M023〜M027 で確かめた挙動は `windows-sekka/docs/manual-check.md` の各表、32 ビットのアプリとストアアプリでも使えることは「M025 の確認の表」を見る。
- 設定の節は `windows-sekka/docs/settings.md` の「項目と既定値」の8項目（辞書のパス・ユーザー辞書のパス・変換キー・SandS・sticky shift のキー・ヒントのキー・選択キー・候補の配置）を表にし、スタートメニューの「Sekka の設定」（設定のダイアログ）と `%APPDATA%\Sekka\config.json` を書き、詳しくは `windows-sekka/docs/settings.md`（日本語。公開リポジトリでも同じ相対の位置）を指す。
- 入れ方: リリースのページ `https://github.com/YuSabo90002/windows-sekka/releases` から `sekka-<版>-setup.exe` と `SHA256SUMS` を取り、PowerShell の `Get-FileHash <ファイル> -Algorithm SHA256` の値と `SHA256SUMS` の値が一致することを確かめる手順（E2、SC1 に明記）。setup.exe を実行し、ライセンスに同意して入れる。入れる先（`C:\Program Files\Sekka`・32 ビットのアプリ用の `C:\Program Files (x86)\Sekka`）、入れた後にサインインし直すか終わりの画面の案内に従うと入力方式の一覧に Sekka が出ること（M027 の手順書の準備 5 の振る舞い）。対象は Windows 11 x64。VC++ の再頒布可能パッケージは要らない。
- 消し方: 設定 → アプリ → インストールされているアプリ から Sekka をアンインストールする。ユーザー辞書と設定（`%APPDATA%\Sekka`）は残る（消したいときは手で消す）。使用中の DLL があれば再起動を求められる（E2 の Detail）。
- 未署名であることと警告（N1、judgment）: setup.exe と DLL が未署名であることをはっきり書く。SmartScreen の「Windows によって PC が保護されました」が出たら、そのファイルについてだけ「詳細情報」→「実行」で進む手順を書く。ダウンロードのときの Edge の警告もそのファイルについてだけ「保持する」で越える。**SmartScreen・Smart App Control・Defender を Windows 全体で切る手順を書かない**（設定を切る案内、`Set-MpPreference`、除外の追加、レジストリの変更を含めない）。Smart App Control が有効な環境では未署名の setup.exe は止められ、越える方法は Smart App Control を切ることしか無いので、README は切ることを勧めず「有効な環境では入れられない（署名の後に対応する予定）」と書く。署名の予定（SignPath Foundation への申し込み、審査に通るかは分からない）を1文で書いてよい。
- ライセンス（N2、judgment）: GPL-3.0-or-later（`LICENSE`）。setup.exe に入っているマスター辞書は SKK-JISYO.L から作ったもので GPL-2.0-or-later（`DICTIONARY` に出どころ・ライセンス・commit・SHA256）。README のライセンスの節は `LICENSE` と `DICTIONARY` の両方をリンクする。
- 日英の README は同じ節の並び（`#`・`##`・`###` の見出しの数と順）と同じ表（打鍵表・操作表・設定の表の行数）を持つ。英語版は英語の文書（憲章の例外）。
- `tools/tests/test_windows_readme.py`（新規、Linux の `SUBTREES` の検査〔`test_readme_install.py`〕とは別）: `test_e1_` で始まるテストで日英の見出しの数と並び（レベルの列）と、各表の行数の列が同じことを縛る（E1）。ほかに、日英それぞれに Interface contract の見出しがあること、入れ方の節に `https://github.com/YuSabo90002/windows-sekka/releases`・`SHA256SUMS`・`Get-FileHash` があること（E2）、消し方の節に `%APPDATA%\Sekka` があること、設定の表に8項目のファイルの名前（`DictionaryPath`・`UserDictionaryPath`・`TriggerKey`・`SandS`・`StickyShiftKey`・`HintKey`・`SelectionKeys`・`CandidateLayout`）があること、ライセンスの節に `GPL-3.0-or-later`・`GPL-2.0-or-later`・`LICENSE`・`DICTIONARY` があること、未署名の節に `SmartScreen` と `Smart App Control` があり、全体で切る手順の字面（`Set-MpPreference`・`DisableRealtimeMonitoring`・`Add-MpPreference` など、日本語の「SmartScreen を無効」「オフにして」の類い）が無いこと（N1 の機械で見られる分）、`Kanji` + Ctrl-J の行があること。
- README の中の `<版>` のような置き換えの印は、`v0.1.0` の実例と並べてよい（`sekka-0.1.0-setup.exe`）。

## Interface contract

- リリース（T002 が作り、T003・T004・T006 が書く・確かめる）: タグ `v<版>`（`<版>` は `Cargo.toml` の `[workspace.package] version`）、Release の名前 `windows-sekka v<版>`、添付はちょうど `sekka-<版>-setup.exe` と `SHA256SUMS` の2つ、`SHA256SUMS` は `sha256sum` の出力の形（`<64 桁の16進>  sekka-<版>-setup.exe`）、ページは `https://github.com/YuSabo90002/windows-sekka/releases/tag/v<版>`、公開側の workflow はモノレポの `windows-sekka/.github/workflows/ci.yml`（`name: CI`）と `windows-sekka/.github/workflows/release.yml`（`name: Release`）で、公開リポジトリでは根の `.github/workflows/` の同じ名前。
- README の見出し（T003 が書き、T005 が名指す）: 日本語の `README.md` は `## 入れ方`・`## 消し方`・`## 未署名であることと警告`、英語の `README.en.md` は `## Installation`・`## Uninstallation`・`## Unsigned binaries and warnings` をそれぞれちょうど1つ持つ。

## Intent coverage

- SC1

## Acceptance criteria

1. SC1: `windows-sekka/README.md`（日本語）と `windows-sekka/README.en.md`（英語）があり、どちらも入れ方（リリースのページから setup.exe と `SHA256SUMS` を取り `Get-FileHash` で確かめる手順）・消し方（インストールされているアプリの一覧から削除、`%APPDATA%\Sekka` は残る）・打鍵表と操作表（fcitx5-sekka の README の「操作」と同じ結果）・設定の8項目・ライセンス（GPL-3.0-or-later、辞書の GPL-2.0-or-later の告知、`LICENSE` と `DICTIONARY` へのリンク〔N2〕）・未署名であることと SmartScreen の警告をそのファイルについてだけ越える手順・Smart App Control の注意を書く。SmartScreen・Smart App Control・Defender を全体で切る手順を書かない（N1）。`tools/tests/test_windows_readme.py` がこれらを縛って緑。
2. SC1・E1（held-out、ruling: 「同じ内容」の読みは、`README.md` と `README.en.md` の見出し〔`#`・`##`・`###`〕の数と並びが同じで、打鍵表・操作表・設定の表の行数が同じ。`tools/tests/` の windows-sekka の README の検査で縛り、Linux の `SUBTREES` の検査とは別）: `test_e1_` のテストが緑。片方の見出しを1つ消すか表の行を1つ消すと落ちる。
3. Interface contract の見出しが日英それぞれにちょうど1つある。`tools/tests/test_readme_install.py` と Linux の `SUBTREES` は変わらず緑。

## Verify

```bash
set -e; export LC_ALL=C; nix develop --command python3 -m pytest -p no:cacheprovider -q tools/tests/test_windows_readme.py tools/tests/test_readme_install.py ; test "$(grep -cxF '## 入れ方' windows-sekka/README.md)" = 1; test "$(grep -cxF '## 消し方' windows-sekka/README.md)" = 1; test "$(grep -cxF '## 未署名であることと警告' windows-sekka/README.md)" = 1; test "$(grep -cxF '## Installation' windows-sekka/README.en.md)" = 1; test "$(grep -cxF '## Uninstallation' windows-sekka/README.en.md)" = 1; test "$(grep -cxF '## Unsigned binaries and warnings' windows-sekka/README.en.md)" = 1; for f in windows-sekka/README.md windows-sekka/README.en.md; do grep -qF 'SHA256SUMS' "$f"; grep -qF 'Get-FileHash' "$f"; grep -qF 'Smart App Control' "$f"; grep -qF 'GPL-2.0-or-later' "$f"; ! grep -qiE 'Set-MpPreference|DisableRealtimeMonitoring|Add-MpPreference' "$f"; done
```

Heavy: no

## Log

- 2026-12-12 — created by planner
