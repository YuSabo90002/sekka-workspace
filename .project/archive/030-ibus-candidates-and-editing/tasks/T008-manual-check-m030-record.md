---
id: T008
title: 作者の M030 の手確認の記録（候補ウィンドウ・ラベル・ページ・ガイド・Ctrl-X、E7・E8）を手順書の確認の表と記録欄に写し、記録が揃っていることを検査に足す
wave: 3
deps: [T004]
status: done
agent: build_T008
base: 67eadd78e4b089f4c4baa9d04fd8fe6b6773652e
worktree: null
task_branch: null
files:
  - ibus-sekka/docs/manual-check.md
  - tools/tests/test_ibus_manual_check.py
---

# T008 — 作者の M030 の手確認の記録（候補ウィンドウ・ラベル・ページ・ガイド・Ctrl-X、E7・E8）を手順書の確認の表と記録欄に写し、記録が揃っていることを検査に足す

## Context

INTENT SC3（候補ウィンドウにラベル付きの今のページの候補が出て、ページ送りで次のページに変わる）と SC4（テキストエディタでラベルのキーで選んだ候補が確定し、ガイドと Ctrl-X のプロンプトが見える）は、作者が GNOME と IBus の NixOS の仮想環境で T004 の手順書の M030 の行を打って確かめる。検証役はその環境に届かないので、作者が手順書の記録欄に書いた結果と PR のコメントが証拠になる（INTENT E7・E8、M029 の E9 と同じ形）。SYNTHESIS の決定「手確認の記録の時期」: 作者の手確認は全ての product の task（wave 1・2）の land の後・final review の前に行い、記録は手順書の記録欄と PR のコメントの両方に置き、手順書への書き込みは build の間（ship/active になる前）に済ませる（LESSONS 029・024・023）。この task は、作者が `wip/m030-ci` の draft PR のコメントに貼った記録（PLAN.md の Dependency notes「手確認の記録」）を手順書に写す。dispatch の前提: その記録（M030 の7行の合否と備考、日付・確かめたコミット・nixpkgs の rev・ibus と GNOME の版・PR のコメントの URL・入れる前の入力ソースとフレームワーク・外す手順の結果・気づいたこと）がオーケストレーターから brief に渡されていること。

## Approach

- 写すのは作者の記録の文だけで、観察を作らない・合否を推し量らない。記録に欠けがあれば（行の合否が無い、URL が無いなど）、その欄を埋めずに NEEDS-ORCHESTRATOR で止まる。
- `## 確認の表` の `M030-CW-1`〜`M030-ED-5` の合否に作者の記録の「合」か「否」を、備考に作者の備考を写す。「否」の行もそのまま写す（final review が not-met として patch に回す。この task は直さない）。M029 の行と期待の文は変えない。
- `### M030 の記録` の各項目（Interface contract）に作者の記録を写す。PR のコメントの URL は `wip/m030-ci` の draft PR のコメントの URL（`https://github.com/YuSabo90002/sekka-workspace/pull/<番号>#issuecomment-<id>` の形）。
- 書き方は `tools/tests/test_ibus_manual_check.py` の抜き出しの規則（`_section`・`_table_rows`・記録欄の項目の名前）に合わせる（LESSONS 028）。表の行は5列のまま、値に `|` を入れない。
- 検査（`tools/tests/test_ibus_manual_check.py`）: E7・E8 の記録の検査を足す — `M030-CW-1`〜`M030-ED-5` の合否がどれも「合」か「否」で空でない、`### M030 の記録` の日付（`YYYY-MM-DD`）・確かめたコミット（16進の SHA）・nixpkgs の rev・ibus の版・GNOME の版・PR のコメントの URL（`https://github.com/YuSabo90002/sekka-workspace/pull/` で始まる）・入れる前の入力ソース・入れる前のフレームワーク・外す手順を行った結果の値が空でない。T004 の検査（行と項目の有無、期待の文の要の語、M029 の記録）は緑のまま。
- N4（judgment: 「M029 と同じ仮想環境で確かめ、入れる前の設定と外す手順を手順書に持つ」）: 記録の「外す手順を行った結果」が入力ソースの一覧が入れる前に戻ったことを書いているかを見て、書いていなければ NEEDS-ORCHESTRATOR で止まる。

## Interface contract

<!-- 手順書の M030 の行と記録欄（T004 が定める。T008 が使う） -->

- `ibus-sekka/docs/manual-check.md` の `## 確認の表` に、既存の M029 の7行の後に、id が `M030-CW-1`・`M030-CW-2`・`M030-ED-1`・`M030-ED-2`・`M030-ED-3`・`M030-ED-4`・`M030-ED-5` の7行を同じ5列（id・手順・期待・合否・備考）で置く。M030 の行の合否と備考は T004 では空で、T008 が作者の記録を写す（合否は「合」か「否」）。
- `## 記録欄` に `### M030 の記録` を置き、項目 `- 日付:`・`- 確かめたコミット:`・`` - `flake.lock` の nixpkgs の rev: ``・`- 仮想環境の ibus の版:`・`- 仮想環境の GNOME（gnome-shell）の版:`・`- PR のコメントの URL:`・`- 入れる前の入力ソース:`・`- 入れる前のフレームワーク:`・`- 外す手順を行った結果:`・`- 気づいたこと:` を1行ずつ持つ。T004 では値は空で、T008 が作者の記録を写す。

## Intent coverage

- SC3
- SC4

## Acceptance criteria

1. SC3・E7（held-out、裁定は「候補が複数ページになる語で、最初のページと、ページ送りで次のページへ変わった後の候補とラベルの見え方を確かめる。検証役は手で確かめる環境に届かないので、作者が手確認の手順書（GNOME と IBus の NixOS の仮想環境）の記録欄に書いた結果と PR のコメントを証拠にする（M029 の E9 と同じ形）」）: `ibus-sekka/docs/manual-check.md` の `M030-CW-1`・`M030-CW-2` の合否と備考が作者の記録どおりに埋まり、`tools/tests/test_ibus_manual_check.py` がそれらの合否が「合」か「否」であることを確かめて緑。
2. SC4・E8（held-out、裁定は「最初のラベル（`a`）と最後のラベル（`l`）のキーで選んだ候補がテキストエディタに確定し、ガイドと Ctrl-X のプロンプトが見えることを、E7 と同じく作者の手確認の記録で確かめる」）: `M030-ED-1`〜`M030-ED-5` の合否と備考が作者の記録どおりに埋まり、同じ検査が「合」か「否」であることを確かめて緑。
3. `### M030 の記録` の日付・確かめたコミット・nixpkgs の rev・ibus と GNOME の版・PR のコメントの URL・入れる前の入力ソースとフレームワーク・外す手順を行った結果が作者の記録どおりに埋まり、検査がそれらの値が空でないことを確かめて緑。`tools/tests` の全体が緑。

## Verify

```bash
nix develop --command bash -c 'set -e
python3 -m pytest -p no:cacheprovider tools/tests/test_ibus_manual_check.py
for id in M030-CW-1 M030-CW-2 M030-ED-1 M030-ED-2 M030-ED-3 M030-ED-4 M030-ED-5; do grep -qE "^\| $id \|.*\| (合|否) \|" ibus-sekka/docs/manual-check.md; done
sed -n "/^### M030 の記録/,/^##/p" ibus-sekka/docs/manual-check.md > /tmp/t008-m030-record.txt
grep -qE "^- PR のコメントの URL: https://github.com/YuSabo90002/sekka-workspace/pull/[0-9]+#issuecomment-[0-9]+" /tmp/t008-m030-record.txt
grep -qE "^- 日付: 20[0-9]{2}-[0-9]{2}-[0-9]{2}" /tmp/t008-m030-record.txt
grep -qE "^- 確かめたコミット: [0-9a-f]{7,40}" /tmp/t008-m030-record.txt
grep -qE "^- 外す手順を行った結果: .+" /tmp/t008-m030-record.txt
python3 -m pytest -p no:cacheprovider tools/tests'
```

Heavy: no

## Log

- 2026-12-20 — created by planner
- 2026-12-20 — build_T008: PR #63 のコメント（issuecomment-7886785440、gh で取った本文と brief の写しが一致）から、確認の表の M030 の7行の合否（全て「合」）と備考（M030-ED-5 のみ「Ctrl-R は打たずに確認を終えた」）、`### M030 の記録` の10項目とマスター辞書のパスの行を写した。「入れる前のフレームワーク」は記録どおり「記録なし（…）」。`tools/tests/test_ibus_manual_check.py` に E7・E8 の検査2つ（M030 の7行の合否、M030 の記録の値）を足した。Verify（dispatch_driver verify）は pass（29 件と tools/tests 435 件が緑）。NEEDS-ORCHESTRATOR（N4）: 記録の「外す手順を行った結果」は「合（作者の返答は「OK」）」で、入力ソースの一覧が入れる前に戻ったことを明示していない。観察を足さずに写したまま、N4 の判断をオーケストレーターに委ねる。
- 2026-12-20 — build_T008: N4 の問いへの作者の返答（2026-12-20、2回）を受けて `### M030 の記録` の「外す手順を行った結果」と「入れる前のフレームワーク」を直した。作者の返答（原文）: 1)「外す手順: 一覧が元に戻った（US だけ）／VM を止めた／イメージと out-link を消してない
  入れる前のフレームワーク: 記録なし」 2)（消すよう頼まれて）「消した」（オーケストレーターが `$HOME/.cache/sekka-ibus-vm` と `/tmp/sekka-ibus-vm` が無いことを確かめた）。N4 の NEEDS-ORCHESTRATOR はこれで解消。
- 2026-12-20 — orchestrator Verify (sidecar gsd-path-verify/task-t008-verify): pass, exit 0; output tail:
  ```
  tools/tests/test_fcitx5_sekka_flake.py .......                           [ 40%]
  tools/tests/test_fetch_skkjisyo.py ...                                   [ 41%]
  tools/tests/test_ibus_manual_check.py .............................      [ 48%]
  tools/tests/test_icon.py ............                                    [ 50%]
  tools/tests/test_libsekka_flake.py .....                                 [ 51%]
  tools/tests/test_mirror.py ................                              [ 55%]
  tools/tests/test_package_deps.py .............                           [ 58%]
  tools/tests/test_public_workflows.py ................................... [ 66%]
  .....                                                                    [ 67%]
  tools/tests/test_readme_install.py ..................................... [ 76%]
  .....                                                                    [ 77%]
  tools/tests/test_windows_dictionary.py ........                          [ 79%]
  tools/tests/test_windows_installer.py .........................          [ 85%]
  tools/tests/test_windows_public_workflows.py .....................       [ 89%]
  tools/tests/test_windows_publish.py ....                                 [ 90%]
  tools/tests/test_windows_readme.py ..................................... [ 99%]
  ...                                                                      [100%]
  
  ============================= 435 passed in 3.59s ==============================
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t008-verify' is dirty
  ```
- 2026-12-20 — orchestrator regression Verify of T004 (sidecar gsd-path-verify/task-t008-verify): pass, exit 0; output tail:
  ```
  tools/tests/test_fcitx5_sekka_flake.py .......                           [ 40%]
  tools/tests/test_fetch_skkjisyo.py ...                                   [ 41%]
  tools/tests/test_ibus_manual_check.py .............................      [ 48%]
  tools/tests/test_icon.py ............                                    [ 50%]
  tools/tests/test_libsekka_flake.py .....                                 [ 51%]
  tools/tests/test_mirror.py ................                              [ 55%]
  tools/tests/test_package_deps.py .............                           [ 58%]
  tools/tests/test_public_workflows.py ................................... [ 66%]
  .....                                                                    [ 67%]
  tools/tests/test_readme_install.py ..................................... [ 76%]
  .....                                                                    [ 77%]
  tools/tests/test_windows_dictionary.py ........                          [ 79%]
  tools/tests/test_windows_installer.py .........................          [ 85%]
  tools/tests/test_windows_public_workflows.py .....................       [ 89%]
  tools/tests/test_windows_publish.py ....                                 [ 90%]
  tools/tests/test_windows_readme.py ..................................... [ 99%]
  ...                                                                      [100%]
  
  ============================= 435 passed in 3.36s ==============================
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t008-verify' is dirty
  ```
