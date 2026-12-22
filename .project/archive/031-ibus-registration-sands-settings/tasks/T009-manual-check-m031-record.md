---
id: T009
title: 作者の M031 の手確認の記録（単語登録・SandS・設定の変換キー・マスター辞書を外したときの通知、E11）を手順書の確認の表と記録欄に写し、記録が揃っていることを検査に足す
wave: 3
deps: [T007]
status: done
agent: build_T009
base: edd085ad5b0b105d8f0a258f568137ebae4ea602
worktree: null
task_branch: null
files:
  - ibus-sekka/docs/manual-check.md
  - tools/tests/test_ibus_manual_check.py
---

# T009 — 作者の M031 の手確認の記録（単語登録・SandS・設定の変換キー・マスター辞書を外したときの通知、E11）を手順書の確認の表と記録欄に写し、記録が揃っていることを検査に足す

## Context

INTENT SC4（テキストエディタで単語登録と SandS、設定ファイルで変えた変換キー（IBus 版の設定）、マスター辞書を外したときのデスクトップの通知（デスクトップの通知）を作者が確かめる）と、PLAN.md の Surface contract の3つの surface（テキストエディタ＝SC4、IBus 版の設定＝SC2、デスクトップの通知＝SC3）は、作者が GNOME と IBus の NixOS の仮想環境で T007 の手順書の M031 の行を打って確かめる。検証役はその環境に届かないので、作者が手順書の記録欄に書いた結果と PR のコメントが証拠になる（INTENT E11、M029・M030 と同じ形）。作者の手確認は全ての product の task（wave 1・2）の land の後・final review の前に行い、記録は手順書の記録欄と PR のコメントの両方に置き、手順書への書き込みは build の間（ship/active になる前）に済ませる（LESSONS 029・024・023）。この task は、作者が `wip/m031-ci` の draft PR のコメントに `#### 作者の返答の形` のとおりに貼った記録（PLAN.md の Dependency notes「手確認の記録」）を手順書に写す。dispatch の前提: その記録（M031 の6行の合否と備考、日付・確かめたコミット・nixpkgs の rev・ibus と GNOME の版・PR のコメントの URL・入れる前の2項・外す手順の3項・気づいたこと）がオーケストレーターから brief に渡されていること。

## Approach

- 写すのは作者の記録の文だけで、観察を作らない・合否を推し量らない。記録に欠けがあれば（行の合否が無い、URL が無い、外す手順の3項のどれかが無いなど）、その欄を埋めずに NEEDS-ORCHESTRATOR で止まる（LESSONS 030）。
- `## 確認の表` の `M031-RG-1`〜`M031-NT-1` の合否に作者の記録の「合」か「否」を、備考に作者の備考を写す。「否」の行もそのまま写す（final review が not-met として patch に回す。この task は直さない）。M029・M030 の行と期待の文は変えない。
- `### M031 の記録` の各項目（Interface contract）に作者の記録を写す。PR のコメントの URL は `wip/m031-ci` の draft PR のコメントの URL（`https://github.com/YuSabo90002/sekka-workspace/pull/<番号>#issuecomment-<id>` の形）。`#### 作者の返答の形` の block は空の形のまま残す。
- 書き方は `tools/tests/test_ibus_manual_check.py` の抜き出しの規則（`_section`・`_table_rows`・記録欄の項目の名前）に合わせる（LESSONS 028）。表の行は5列のまま、値に `|` を入れない。
- 検査（`tools/tests/test_ibus_manual_check.py`）: E11 の記録の検査を足す — `M031-RG-1`〜`M031-NT-1` の合否がどれも「合」か「否」で空でない、`### M031 の記録` の日付（`YYYY-MM-DD`）・確かめたコミット（16進の SHA）・nixpkgs の rev・ibus の版・GNOME の版・PR のコメントの URL（`https://github.com/YuSabo90002/sekka-workspace/pull/` で始まる）・入れる前の2項・外す手順の3項の値が空でない。T007 の検査（行と項目の有無、期待の文の要の語）と M029・M030 の記録の検査は緑のまま。
- N5（judgment: 「M029・M030 と同じ仮想環境で確かめ、入れる前の設定と外す手順を手順書に持つ」）: 記録の外す手順の3項が、入力ソースの一覧が入れる前に戻ったこと・仮想環境を止めたこと・ディスクのイメージと out-link を消したことを書いているかを見て、書いていなければ NEEDS-ORCHESTRATOR で止まる。
- コミットしない。試しのファイルを作業ツリーに残さない（LESSONS 030）。

## Interface contract

<!-- 手順書の M031 の行と記録欄（T007 が定める。T009 が使う） -->

- `ibus-sekka/docs/manual-check.md` の `## 確認の表` に、既存の M029・M030 の行の後に、id が `M031-RG-1`・`M031-RG-2`・`M031-CF-1`・`M031-SS-1`・`M031-SS-2`・`M031-NT-1` の6行をこの順に同じ5列（id・手順・期待・合否・備考）で置く。M031 の行の合否と備考は T007 では空で、T009 が作者の記録を写す（合否は「合」か「否」）。
- `## 記録欄` に `### M031 の記録` を置き、項目 `- 日付:`・`- 確かめたコミット:`・`` - `flake.lock` の nixpkgs の rev: ``・`- 仮想環境の ibus の版:`・`- 仮想環境の GNOME（gnome-shell）の版:`・`- PR のコメントの URL:`・`- 入れる前の入力ソース:`・`- 入れる前のフレームワーク:`・`- 外す手順: 入力ソースの一覧が元に戻ったか:`・`- 外す手順: 仮想環境を止めたか:`・`- 外す手順: ディスクのイメージと out-link を消したか:`・`- 気づいたこと:` を1行ずつ持つ。T007 では値は空で、T009 が作者の記録を写す。
- 同じ節に `#### 作者の返答の形` を置き、作者が PR のコメントにそのまま貼って埋める fenced code block（M031 の6行の `id: 合否 / 備考` の行と、上の記録の項目を1行ずつ）を持つ。

## Intent coverage

- SC2
- SC3
- SC4

## Acceptance criteria

1. SC4・E11（held-out、裁定は「作者が手確認の手順書（GNOME と IBus の NixOS の仮想環境）に足す M031 の行（単語登録・SandS・設定の変換キー・マスター辞書を外したときの通知）を打ち、記録欄に書いた結果と PR のコメントを証拠にする。検証役は手で確かめる環境に届かない（M029・M030 と同じ形）」）: `ibus-sekka/docs/manual-check.md` の `M031-RG-1`・`M031-RG-2`・`M031-SS-1`・`M031-SS-2` の合否と備考が作者の記録どおりに埋まり、`tools/tests/test_ibus_manual_check.py` がそれらの合否が「合」か「否」であることを確かめて緑。
2. SC2: `M031-CF-1` の合否と備考が作者の記録どおりに埋まり、同じ検査が「合」か「否」であることを確かめて緑。
3. SC3: `M031-NT-1` の合否と備考が作者の記録どおりに埋まり、同じ検査が「合」か「否」であることを確かめて緑。
4. `### M031 の記録` の日付・確かめたコミット・nixpkgs の rev・ibus と GNOME の版・PR のコメントの URL・入れる前の2項・外す手順の3項が作者の記録どおりに埋まり、検査がそれらの値が空でないことを確かめて緑。`tools/tests` の全体が緑。

## Verify

```bash
nix develop --command bash -c 'set -e
python3 -m pytest -p no:cacheprovider tools/tests/test_ibus_manual_check.py
for id in M031-RG-1 M031-RG-2 M031-CF-1 M031-SS-1 M031-SS-2 M031-NT-1; do grep -qE "^\| $id \|.*\| (合|否) \|" ibus-sekka/docs/manual-check.md; done
sed -n "/^### M031 の記録/,/^#### 作者の返答の形/p" ibus-sekka/docs/manual-check.md > /tmp/t009-m031-record.txt
grep -qE "^- PR のコメントの URL: https://github.com/YuSabo90002/sekka-workspace/pull/[0-9]+#issuecomment-[0-9]+" /tmp/t009-m031-record.txt
grep -qE "^- 日付: 20[0-9]{2}-[0-9]{2}-[0-9]{2}" /tmp/t009-m031-record.txt
grep -qE "^- 確かめたコミット: [0-9a-f]{7,40}" /tmp/t009-m031-record.txt
grep -qE "^- 外す手順: 入力ソースの一覧が元に戻ったか: .+" /tmp/t009-m031-record.txt
grep -qE "^- 外す手順: 仮想環境を止めたか: .+" /tmp/t009-m031-record.txt
grep -qE "^- 外す手順: ディスクのイメージと out-link を消したか: .+" /tmp/t009-m031-record.txt
rm -f /tmp/t009-m031-record.txt
python3 -m pytest -p no:cacheprovider tools/tests'
```

Heavy: no

## Log

- 2026-12-20 — created by planner
- 2026-12-22 — build_T009: 作者の記録（PR #65 のコメント https://github.com/YuSabo90002/sekka-workspace/pull/65#issuecomment-7950002093、2026-12-22）を手順書に写した。M031 の6行の合否はどれも「合」。備考は作者の記録でどの行も空なので、M030 の行（備考が空の行は空のまま）と同じく空のまま残した。PR のコメントの URL は作者が空で貼る形なので、オーケストレーターから渡された上の URL を写した。記録欄の12項目は作者の記録の値をそのまま写した（外す手順の3項は「合」「止めた」「消した」で、N5 の3つを書いている）。検査に `test_m031_table_results_recorded`（6行の合否が「合」か「否」）と `test_m031_record_filled`（日付・コミット・rev・版・URL・入れる前の2項・外す手順の3項が空でない）を足した。
- 2026-12-22 — orchestrator Verify (sidecar gsd-path-verify/task-t009-verify): pass, exit 0; output tail:
  ```
  tools/tests/test_ibus_manual_check.py .................................. [ 47%]
  ....                                                                     [ 48%]
  tools/tests/test_ibus_usage.py .......                                   [ 49%]
  tools/tests/test_icon.py ............                                    [ 52%]
  tools/tests/test_libsekka_flake.py .....                                 [ 53%]
  tools/tests/test_mirror.py ................                              [ 57%]
  tools/tests/test_package_deps.py .............                           [ 60%]
  tools/tests/test_public_workflows.py ................................... [ 67%]
  .....                                                                    [ 68%]
  tools/tests/test_readme_install.py ..................................... [ 77%]
  .....                                                                    [ 78%]
  tools/tests/test_windows_dictionary.py ........                          [ 80%]
  tools/tests/test_windows_installer.py .........................          [ 85%]
  tools/tests/test_windows_public_workflows.py .....................       [ 90%]
  tools/tests/test_windows_publish.py ....                                 [ 91%]
  tools/tests/test_windows_readme.py ..................................... [ 99%]
  ...                                                                      [100%]
  
  ============================= 451 passed in 3.32s ==============================
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t009-verify' is dirty
  ```
- 2026-12-22 — orchestrator regression Verify of T007 (sidecar gsd-path-verify/task-t009-verify): pass, exit 0; output tail:
  ```
  tools/tests/test_ibus_manual_check.py .................................. [ 47%]
  ....                                                                     [ 48%]
  tools/tests/test_ibus_usage.py .......                                   [ 49%]
  tools/tests/test_icon.py ............                                    [ 52%]
  tools/tests/test_libsekka_flake.py .....                                 [ 53%]
  tools/tests/test_mirror.py ................                              [ 57%]
  tools/tests/test_package_deps.py .............                           [ 60%]
  tools/tests/test_public_workflows.py ................................... [ 67%]
  .....                                                                    [ 68%]
  tools/tests/test_readme_install.py ..................................... [ 77%]
  .....                                                                    [ 78%]
  tools/tests/test_windows_dictionary.py ........                          [ 80%]
  tools/tests/test_windows_installer.py .........................          [ 85%]
  tools/tests/test_windows_public_workflows.py .....................       [ 90%]
  tools/tests/test_windows_publish.py ....                                 [ 91%]
  tools/tests/test_windows_readme.py ..................................... [ 99%]
  ...                                                                      [100%]
  
  ============================= 451 passed in 3.12s ==============================
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t009-verify' is dirty
  ```
