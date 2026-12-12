---
id: T005
title: 手順書の署名の行を直し、「M028 のリリースの確かめ」の表と記録欄を足す
wave: 2
deps: [T003]
status: done
agent: build_T005
base: 8e39d91563a77820338dc57e68dbc6443fefc10a
worktree: null
task_branch: null
files:
  - windows-sekka/docs/manual-check.md
---

# T005 — 手順書の署名の行を直し、「M028 のリリースの確かめ」の表と記録欄を足す

## Context

手順書 `windows-sekka/docs/manual-check.md` は初回公開でそのまま公開ミラーに出る（INTENT Q5 (a)）。準備 2 の「未署名のため（署名は M028）、実行のときに SmartScreen …」は、ROADMAP の M028（最初の公開リリースは未署名、SignPath Foundation への申し込みは公開の後の人の操作）と食い違う（DOCS-AUDIT #1、stale、作者の裁定 fix-doc「5a: 手順書はそのまま公開し、署名の行だけ直す」）。SC2 は、作者が Win11 x64 の仮想環境で、M027 で入れた版をインストールされているアプリの一覧から削除した後に、公開 windows-sekka のリリースのページ（タグ `v0.1.0`）から setup.exe と `SHA256SUMS` を取り、SHA-256 の一致を確かめ、SmartScreen の警告が出たら README の手順で越えて入れ、メモ帳で `Kanji` + Ctrl-J → 漢字 になることを確かめ、手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否・リリースの URL）を残すことを求める。この task は表と空の記録欄を足し、wave 3 の T006 が作者の報告を書き写す（M027 の T004 → T005 と同じ形）。

## Approach

- 署名の行（準備 2 の箇条）: 「署名は M028」を、最初の公開リリース（M028）も未署名で、署名は公開の後に SignPath Foundation に申し込む（審査に通るかは分からない）旨に直す。警告が出たときの越え方（そのファイルについてだけ「詳細情報」→「実行」）と記録の書き方は変えない。準備 2 の artifact から取る手順（モノレポの CI の run）は M023〜M027 の表のためにそのまま残す。冒頭の前書きに M028 の表の1文を足してよい。それ以外の既存の行（M023〜M027 の表・記録・前提の記録）は変えない。
- 新しい節 `## M028 のリリースの確かめ`（`## M027 の確認の表` の後、`## 記録欄` の前）: 前書き（SC2 の確かめであること、打つ順、学習の注〔期待は「その時の第1候補」、LESSONS 024〕、フォーカスの注〔LESSONS 026〕、UAC が切れた環境であること）と、列 `| id | 手順 | 期待 | 合否 | 備考 |` の表。行の id は `M028-SC2-1` から連番。少なくとも次の行を持つ（分け方は coder が決める）:
  1. M027 で入れた版（同じ 0.1.0）を設定 → アプリ → インストールされているアプリ から削除し、`C:\Program Files\Sekka` が無いことを PowerShell の `Test-Path` で見る（E3、M027 の準備 4 の A と同じ。空のフォルダが残っていたら `Remove-Item` で消して書く）。
  2. ブラウザで `https://github.com/YuSabo90002/windows-sekka/releases/tag/v0.1.0` を開き、`sekka-0.1.0-setup.exe` と `SHA256SUMS` を取る。ダウンロードのときの Edge・SmartScreen の警告はそのファイルについてだけ越える（README の `## 未署名であることと警告` の手順）。
  3. `Get-FileHash <setup.exe> -Algorithm SHA256` の値が `SHA256SUMS` の `sekka-0.1.0-setup.exe` の行の値と一致する（E5、大文字と小文字は区別しない）。
  4. setup.exe を実行する。SmartScreen の「Windows によって PC が保護されました」が出たら README の手順で越え、出なかったら備考に「出なかった」と書いて合とする（E4）。ライセンスの画面が出て入れ終わる。
  5. 入れた後（終わりの画面の案内どおり、またはサインインし直した後）、メモ帳で `Kanji` + Ctrl-J がその時の第1候補（漢字）になり、Enter で確定する。
  モノレポの CI の artifact は使わない（リリースのページから取る）。PowerShell の書き方で書く（LESSONS 025）。
- 記録欄に `### M028 の記録` を足す（`### M027 の性能の記録` の後、`## 前提の記録` の前）。項目（値は空欄、T006 が埋める）: 日付・Windows のビルド番号（`winver`）・リリースの URL・UAC の状態・M027 の版を削除したこと（`Test-Path` の出力）・`Get-FileHash` の値と `SHA256SUMS` の値・SmartScreen と Defender の反応（出なければ「出なかった」）・各行の合否（「上の表の合否の欄に書く」）・気づいたこと。前書きに「作者の報告をもとに書き写す。M023〜M027 の記録は消さずに残す」。
- 期待は README（T003）と M027 の setup.exe の振る舞い（準備 5）のとおりに書き、libsekka の挙動と食い違う期待を書かない（LESSONS 023）。
- `tools/tests/test_windows_dictionary.py` は手順書の SKK-JISYO.L の commit・SHA256 の写しを縛るので、その写しの行は変えない。
- 文書は日本語。

## Interface contract

- README の見出し（T003 が書き、T005 が名指す）: 日本語の `README.md` は `## 入れ方`・`## 消し方`・`## 未署名であることと警告`、英語の `README.en.md` は `## Installation`・`## Uninstallation`・`## Unsigned binaries and warnings` をそれぞれちょうど1つ持つ。
- 手順書の形（T005 が書き、T006 が埋める）: 節 `## M028 のリリースの確かめ` の表は列 `| id | 手順 | 期待 | 合否 | 備考 |` で、行の id は `` `M028-SC2-<n>` ``（n は 1 からの連番、5 行以上）。合否の欄は `合` か `否`。記録の節は `### M028 の記録` で、項目は `日付`・`Windows のビルド番号（`winver`）`・`リリースの URL`・`UAC の状態`・`M027 の版を削除したこと`・`SHA-256 の値`・`SmartScreen・Defender の反応`・`各行の合否`・`気づいたこと`（各 `- <項目名>: ` で始まる行）。

## Intent coverage

- SC2

## Acceptance criteria

1. SC2: 手順書に `## M028 のリリースの確かめ` があり、表が `M028-SC2-1` から5行以上で、M027 の版の削除（E3）・リリースのページからの取得・`Get-FileHash` と `SHA256SUMS` の一致（E5）・SmartScreen の警告を README の `## 未署名であることと警告` の手順で越える／出なければ「出なかった」と書く（E4）・メモ帳の `Kanji` + Ctrl-J の行を持つ。記録欄に `### M028 の記録` があり、Interface contract の項目が空欄で並ぶ。
2. DOCS-AUDIT #1（fix-doc）: 手順書に「署名は M028」の字面が無く、準備 2 の署名の箇条が「最初の公開リリースも未署名、署名は公開の後に SignPath Foundation に申し込む」旨を書く。
3. base 79c54f9 の手順書の行のうち消えたのは、署名の箇条と前書きの直した行だけ（8 行以下）。`tools/tests/test_windows_dictionary.py` が緑。

## Verify

```bash
set -e; export LC_ALL=C; M=windows-sekka/docs/manual-check.md ; ! grep -qF '署名は M028' "$M"; grep -qF 'SignPath' "$M"; grep -qxF '## M028 のリリースの確かめ' "$M"; grep -qxF '### M028 の記録' "$M"; test "$(grep -cE '^\| `M028-SC2-[0-9]+` \|' "$M")" -ge 5; grep -qF 'https://github.com/YuSabo90002/windows-sekka/releases/tag/v0.1.0' "$M"; grep -qF 'Get-FileHash' "$M"; grep -qF '## 未署名であることと警告' "$M"; test "$(git diff -U0 79c54f981b7b944c39fd604ec3f123fdf7a649ba -- "$M" | grep -cE '^-[^-]|^-$')" -le 8; nix develop --command python3 -m pytest -p no:cacheprovider -q tools/tests/test_windows_dictionary.py
```

Heavy: no

## Log

- 2026-12-12 — created by planner
- 2026-12-12 — build_T005: 準備 2 の署名の箇条の1行目を「最初の公開リリース〔M028〕も未署名で、署名は公開の後に SignPath Foundation に申し込む。審査に通るかは分からない」に直した（越え方と記録の書き方は変えず）。前書きに M028 の表の2行を足した。`## M027 の確認の表` の後に `## M028 のリリースの確かめ`（前書き〔SC2・打つ順・UAC・PowerShell・署名と警告・学習の注・フォーカスの注〕と `M028-SC2-1`〜`M028-SC2-5` の5行: M027 の版の削除と `Test-Path`〔E3〕、リリースのページからの取得、`Get-FileHash` と `SHA256SUMS` の一致〔E5〕、setup.exe の実行と SmartScreen を README の `## 未署名であることと警告` で越える／「出なかった」〔E4〕、メモ帳の `Kanji` + Ctrl-J）を、`### M027 の性能の記録` の後に `### M028 の記録`（Interface contract の9項目、値は空欄、各行の合否は表の欄を指す）を足した。base 79c54f9 からの手順書の削除行は1行。Verify: exit 0（grep の各検査が通り、`tools/tests/test_windows_dictionary.py` 8 passed）。
- 2026-12-12 — orchestrator Verify (sidecar gsd-path-verify/task-t005-verify): pass, exit 0; output tail:
  ```
  sekka-fcitx5 開発環境
    Rust:   rustc 1.100.1 (20ddd0171 2026-11-25)
    CMake:  cmake version 4.1.2
    fcitx5: 5.1.16
  
  ビルド手順:
    cd libsekka && cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib
    cd fcitx5-sekka && cmake -S . -B build -DENABLE_TEST=ON && cmake --build build
  ........                                                                 [100%]
  8 passed in 0.07s
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t005-verify' is dirty
  ```
