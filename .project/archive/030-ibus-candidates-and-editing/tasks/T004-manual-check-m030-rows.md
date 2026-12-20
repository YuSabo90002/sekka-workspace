---
id: T004
title: 手確認の手順書に M030 の行（候補ウィンドウ・ラベル・ページ・ガイド・Ctrl-X）と記録欄を SYNTHESIS の表示の決定と突き合わせて足し、M029 の 2026-12-20 の記録と PR #62 のコメントを写す
wave: 1
deps: []
status: done
agent: build_T004
base: 3b431fc5f2f441279665ce6c8f08c091de6bb26f
worktree: null
task_branch: null
files:
  - ibus-sekka/docs/manual-check.md
  - tools/tests/test_ibus_manual_check.py
---

# T004 — 手確認の手順書に M030 の行（候補ウィンドウ・ラベル・ページ・ガイド・Ctrl-X）と記録欄を SYNTHESIS の表示の決定と突き合わせて足し、M029 の 2026-12-20 の記録と PR #62 のコメントを写す

## Context

INTENT の2つの surface（IBus の候補ウィンドウ・IBus が既定のデスクトップのテキストエディタ）は、作者が M029 と同じ GNOME と IBus の NixOS の仮想環境（`nixosConfigurations.ibus-sekka-manual-check`、手元の木から作る `ibus-sekka-dev` を使うので M030 のエンジンがそのまま入る）で手で確かめる（INTENT SC3・SC4、E7・E8、Constraints「手確認の環境」）。この task は `ibus-sekka/docs/manual-check.md` に M030 の確認の行と記録欄を足す。SYNTHESIS の決定「手確認の手順書の期待」: 候補ウィンドウは縦で、今のページの候補だけが `a. ` などのラベル（libsekka の文のまま）付きで出る。今のページだけを送るので GNOME Shell のポップアップにはページ送りの矢印が出ず、ページ送りは候補とラベルが入れ替わることで確かめる（E7）。ガイドとプロンプトは候補の上の1行（aux）に出て、候補が無いときはその1行だけのポップアップになる。最初のラベル `a` と最後のラベル `l` で確定する（E8）。期待の文は「その時の第1候補」の相対の書き方にし、学習の注を前に置く。Ctrl-R は M031 まで使わないと書く。画面のキーボード（OSK）が出ているとポップアップが隠れることを前提に書く。入れる前の設定と外す手順を持つ（N4）。LESSONS 029: M029 では手順書の期待（下線）が SYNTHESIS の表示の決定と食い違ったまま build を通り patch になった — 期待の文はこの task の中で SYNTHESIS の決定と突き合わせる。LESSONS 023: 期待は libsekka の実際の動きと突き合わせてから書く。LESSONS 029: ibus-daemon はエンジンの標準エラーを捨てるので、状態を見る手段は `/proc/<pid>/maps` のような外から見えるものにする。仮想環境にはホストのクリップボードが届かないので、手で打つコマンドは短くする。決定「手確認の記録の時期」: この task は記録欄を用意して land し、作者の手確認は全ての product の task の land の後・final review の前に行い、記録は手順書の記録欄（T008 が写す）と PR のコメントの両方に置く。あわせて、DOCS-AUDIT の fix-doc の 5〜8 をこの task で直す: M029 の記録欄の「入れる前の設定」の2項・「パッチの後の SC4-2 の打ち直し」・「外す手順を行った結果」・「PR のコメントの URL: 未（PR は ship の後に作る）」が空・古いまま。作者の 2026-12-20 の打ち直しの記録（`.project/STATE.md` の Log、2026-12-20 ship の行、と PR #62 のコメント https://github.com/YuSabo90002/sekka-workspace/pull/62#issuecomment-7884548615）: パッチ後の 8230e7a のエンジン、新しいディスクのイメージ、IBus 1.5.33。入れる前の入力ソース「US」、入れる前のフレームワーク「pgrep -a ibus-daemon → /nix/store/83xqwqrhkb2vbnlq2hm5mqz15d08aznp-ibus-with-plugins-1.5.33/bin/ibus-daemon --cache=refresh --panel disable、pgrep -a fcitx・fcitx5 → なし」、E9-1 OK、SC4-1 OK、SC4-2（下線）OK、SC4-3 OK、SC5-1〜3 OK、外す手順「一覧が元に戻った。VMを止めた」。

## Approach

- M030 の行（`## 確認の表`、Interface contract の id と5列）: 既存の M029 の7行の後に置く。期待の文は下の SYNTHESIS の表示の決定から書き、各行に「その時の第1候補」の相対の書き方を使う（LESSONS 024。表の前の学習の注に M030 の行のことも足す: `Kanji` を何度も確定すると第1候補が変わる）。
  - `M030-CW-1`（SC3）: テキストエディターの新しい文書で `Kanji` + Ctrl-J + Ctrl-J → 縦の候補ウィンドウに今のページの候補（7件まで）が `a. ` `s. ` `d. ` `f. ` `j. ` `k. ` `l. ` のラベル付きで出て、先頭の候補が選ばれ、ページ送りの矢印は出ない。
  - `M030-CW-2`（SC3・E7）: 続けて Ctrl-N → 候補とラベルが次のページのもの（ラベルは再び `a. ` から）に入れ替わる。Ctrl-P で最初のページの候補に戻る。Esc で取消して候補ウィンドウが消える。
  - `M030-ED-1`（SC4・E8）: `Kanji` + Ctrl-J + Ctrl-J の後に最初のラベルのキー `a` → 最初の候補が文書に確定し、候補ウィンドウが消え、改行は入らない。
  - `M030-ED-2`（SC4・E8）: `Kanji` + Ctrl-J + Ctrl-J の後に最後のラベルのキー `l` → 1ページ目の7番目の候補が文書に確定する。
  - `M030-ED-3`（SC4）: `Nihongo` を1文字ずつ → 候補の上の1行（候補が無いのでその1行だけのポップアップ）に `[` と `]` で囲んだその時の第1候補（新しいイメージなら `[日本語]`）、プリエディットは打ったローマ字のまま、文書にガイドは入らない。続けて `h` を打って止める → 直後は前のガイドのまま、約 0.4 秒後に切り替わる。Esc か Ctrl-G でローマ字とガイドが消える。
  - `M030-ED-4`（SC4）: `Kanji` + Ctrl-J の後に Ctrl-X → 候補の上の1行に「削除 その時の第1候補（かんじ）を辞書から消す？（Enter: 消す／Esc: やめる）」。Esc でやめる → プロンプトが消えて第1候補の表示に戻り、文書には何も入らない（N5）。最後に Enter で確定する。消す（Enter）は打たない（後の行の第1候補が変わるため）。
  - `M030-ED-5`（SC4）: Ctrl-R（単語登録）は M031 まで使わない（打たない）ことを確かめた、と記録する行（INTENT Scope: out「Ctrl-R の単語登録のプロンプトの表示」）。
- 期待の突き合わせ（LESSONS 029・023）: 上の期待を SYNTHESIS の決定（aux は候補の上の1行・今のページだけ・矢印なし・ラベルの文 `a. ` のまま・縦・Show/Hide を使わない）と、libsekka の実際の文（`sekka_context_get_purge_prompt` のプロンプトの文、`sekka_context_get_live_guide` の `[…]` の形、`sekka_context_get_page_label` のラベル。`libsekka/src/capi.rs` の doc と `fcitx5-sekka/docs/usage.md` 113〜118・148〜165 行、`e2e/test_purge_candidate.py`・`e2e/test_realtime_guide.py` の期待）と突き合わせ、突き合わせた結果（どの決定・どの文と合わせたか）を task の Log に書く。食い違いを見つけたら手順書を SYNTHESIS に合わせ、SYNTHESIS が実際と食い違うなら NEEDS-ORCHESTRATOR で止まる。
- 注: 画面のキーボード（OSK）が出ていると候補のポップアップが隠れるので、出ていたら閉じる注を準備か表の前に書く。GNOME Shell の版によってはポップアップの見え方が main のソースと違いうるので、違ったら備考に書く（SYNTHESIS Still unknown）。
- 「入れる前の設定」と「外す手順」は M029 のまま使い（N4、judgment: 「M029 と同じ仮想環境で確かめ、入れる前の設定と外す手順を手順書に持つ」）、ホストの `~/.config/ibus`・`~/.config/fcitx5`・dconf に触れる手順を足さない。手で打つコマンドは短く保つ。エンジンの状態はログでなく外から見える手段で見る（準備 5 の `/proc/<pid>/maps`）。
- M030 の記録欄（`## 記録欄` の `### M030 の記録`、Interface contract の項目）: 値は空のまま置き、「作者が全ての product の task の land の後・final review の前に打ち、同じ表を `wip/m030-ci` の draft PR（と ship で作る milestone の PR）のコメントにも貼る」と書く。コーダーは作者の観察を作らない。冒頭の M030 の説明（今は「候補ウィンドウなどは M030」）を、M030 で足した行のことに直す。
- DOCS-AUDIT 5〜8（fix-doc）: M029 の記録の「入れる前の設定」の2項に 2026-12-20 の値（入力ソース「US」、フレームワーク「`pgrep -a ibus-daemon` → `ibus-with-plugins-1.5.33` の ibus-daemon（`--cache=refresh --panel disable`）、`pgrep -a fcitx`・`fcitx5` → なし」）、「パッチの後の SC4-2 の打ち直し」に日付 2026-12-20・確かめたコミット 8230e7a・合否「合」・備考（新しいディスクのイメージ、IBus 1.5.33、ほかの行 E9-1・SC4-1・SC4-3・SC5-1〜3 も合）、「外す手順を行った結果」に「一覧が元に戻った。VM を止めた」、「PR のコメントの URL」に https://github.com/YuSabo90002/sekka-workspace/pull/62#issuecomment-7884548615 を書く。作者の記録の文を写すだけで、値を作らない。
- 記録の書き方は `tools/tests/test_ibus_manual_check.py` の抜き出しの規則（`_section`・`_table_rows`・記録欄の欄の名前）に合わせる（LESSONS 028）。表の行は5列のまま、値に `|` を入れない。
- 検査（`tools/tests/test_ibus_manual_check.py`）: M030 の7行が5列であること、期待の文に SYNTHESIS の決定の要の語（`a. `・矢印が出ない・縦・候補の上の1行・その時の第1候補・約 0.4 秒・`削除`・`Esc`）があること、Ctrl-R を M031 まで使わない注があること、OSK の注があること、`### M030 の記録` に Interface contract の全ての項目があること（値の空・非空は見ない。T008 が埋めても落ちない形）、M029 の記録欄の 5〜8 の項目が埋まり `未（PR は ship の後に作る）` が残っていないこと、を足す。既存の検査（N4・ユーザー辞書の注・準備 5 の /proc の maps・SKK-JISYO.L の pin・flake の出力）は緑のまま。`ROW_IDS` などの定数に M030 の行を足すなら、M029 の行の検査（E9 の7行の合否が埋まっていること）を M030 の行に広げない（M030 の行の合否は T008 が埋める）。

## Interface contract

<!-- 手順書の M030 の行と記録欄（T004 が定める。T008 が使う） -->

- `ibus-sekka/docs/manual-check.md` の `## 確認の表` に、既存の M029 の7行の後に、id が `M030-CW-1`・`M030-CW-2`・`M030-ED-1`・`M030-ED-2`・`M030-ED-3`・`M030-ED-4`・`M030-ED-5` の7行を同じ5列（id・手順・期待・合否・備考）で置く。M030 の行の合否と備考は T004 では空で、T008 が作者の記録を写す（合否は「合」か「否」）。
- `## 記録欄` に `### M030 の記録` を置き、項目 `- 日付:`・`- 確かめたコミット:`・`` - `flake.lock` の nixpkgs の rev: ``・`- 仮想環境の ibus の版:`・`- 仮想環境の GNOME（gnome-shell）の版:`・`- PR のコメントの URL:`・`- 入れる前の入力ソース:`・`- 入れる前のフレームワーク:`・`- 外す手順を行った結果:`・`- 気づいたこと:` を1行ずつ持つ。T004 では値は空で、T008 が作者の記録を写す。

## Intent coverage

- SC3
- SC4

## Acceptance criteria

1. SC3: `ibus-sekka/docs/manual-check.md` の確認の表に `M030-CW-1`・`M030-CW-2` の行があり、期待が SYNTHESIS の表示の決定どおり（縦、今のページの候補だけが `a. `〜`l. ` のラベル付き、ページ送りの矢印は出ない、Ctrl-N で候補とラベルが入れ替わる、Ctrl-P で戻る、その時の第1候補の相対の書き方）で、`M030-CW-2` が E7（held-out、裁定は「候補が複数ページになる語で、最初のページと、ページ送りで次のページへ変わった後の候補とラベルの見え方を確かめる。検証役は手で確かめる環境に届かないので、作者が手確認の手順書（GNOME と IBus の NixOS の仮想環境）の記録欄に書いた結果と PR のコメントを証拠にする（M029 の E9 と同じ形）」）の行であることが書かれている。
2. SC4: 同じ表に `M030-ED-1`〜`M030-ED-5` の行があり、ラベル `a`（最初）と `l`（最後）で選んだ候補が確定して改行が入らないこと（E8）、ガイドが候補の上の1行に `[…]` で出て子音の打ちかけで保たれ約 0.4 秒で切り替わること、Ctrl-X のプロンプトの文（「削除 …（かんじ）を辞書から消す？（Enter: 消す／Esc: やめる）」）が出て Esc でやめると文書に何も入らないこと（N5）、Ctrl-R を M031 まで使わないこと、が期待にある。OSK の注と学習の注がある。突き合わせた SYNTHESIS の決定と libsekka の文が task の Log にある。
3. `## 記録欄` に `### M030 の記録` と Interface contract の全ての項目が空の値で置かれ、記録を手順書と PR のコメントの両方に載せること・打つ時期（全ての product の task の land の後、final review の前）が書かれている。ホストの入力メソッドの設定に触れる手順が無い（N4）。
4. DOCS-AUDIT 5〜8: M029 の記録の「入れる前の設定」の2項・「パッチの後の SC4-2 の打ち直し」（2026-12-20・8230e7a・合）・「外す手順を行った結果」・「PR のコメントの URL」（https://github.com/YuSabo90002/sekka-workspace/pull/62#issuecomment-7884548615）が作者の 2026-12-20 の記録どおりに埋まり、`未（PR は ship の後に作る）` が無い。
5. `tools/tests/test_ibus_manual_check.py` が AC1〜4 の構造を確かめて緑で、`tools/tests` の全体も緑。

## Verify

```bash
nix develop --command bash -c 'set -e
python3 -m pytest -p no:cacheprovider tools/tests/test_ibus_manual_check.py
grep -qF "https://github.com/YuSabo90002/sekka-workspace/pull/62#issuecomment-7884548615" ibus-sekka/docs/manual-check.md
if grep -qF "未（PR は ship の後に作る）" ibus-sekka/docs/manual-check.md; then exit 1; fi
grep -qF "8230e7a" ibus-sekka/docs/manual-check.md
for id in M030-CW-1 M030-CW-2 M030-ED-1 M030-ED-2 M030-ED-3 M030-ED-4 M030-ED-5; do grep -qF "| $id |" ibus-sekka/docs/manual-check.md; done
grep -qF "### M030 の記録" ibus-sekka/docs/manual-check.md
python3 -m pytest -p no:cacheprovider tools/tests'
```

Heavy: no

## Log

- 2026-12-20 — created by planner
- 2026-12-20 — build_T004 — 実装: `ibus-sekka/docs/manual-check.md` の確認の表に M029 の7行の後へ `M030-CW-1`〜`M030-ED-5` の7行（5列、合否・備考は空）、表の前に M030 の学習の注・画面のキーボード（OSK）の注・M030 の表示の注（縦・今のページだけ・矢印なし・候補の上の1行・GNOME Shell の版の違いは備考へ）、冒頭に M030 で足したことと「Ctrl-R（単語登録）は M031 まで使わない」、記録欄に `### M030 の記録`（Interface contract の10項目、値は空、全ての product の task の land の後・final review の前に打ち、`wip/m030-ci` の draft PR と milestone の PR のコメントにも貼る）を足した。DOCS-AUDIT 5〜8: 入れる前の設定の2項（US／`ibus-with-plugins-1.5.33` の ibus-daemon `--cache=refresh --panel disable`、fcitx・fcitx5 なし）・SC4-2 の打ち直し（2026-12-20・8230e7a・合・下線あり、新しいイメージ、IBus 1.5.33、E9-1・SC4-1・SC4-3・SC5-1〜3 も合）・外す手順の結果（一覧が元に戻った。VM を止めた）・PR のコメントの URL（PR #62 issuecomment-7884548615）を STATE.md:521 の作者の記録から写した。`tools/tests/test_ibus_manual_check.py` に M030 の行・期待の要の語・注・M030 の記録の項目・M029 の 5〜8 の埋まりの検査を足した（E9 の合否の検査は M029 の7行のまま）。
- 2026-12-20 — build_T004 — 突き合わせ: SYNTHESIS「手確認の手順書の期待」「リアルタイムガイドと Ctrl-X のプロンプトの写し先」（aux＝候補の上の1行、プロンプトがガイドに勝つ、aux だけでもポップアップ）「IBusLookupTable の値」（今のページだけ・page_size 7・orientation 1 縦・ラベルは `sekka_context_get_page_label` の `"a. "` のまま）「Show/Hide を使わない」。libsekka の文: `sekka_context_get_page_label` の doc（`"a. "`〜`"l. "`、押すとその位置を確定）、`sekka_context_get_live_guide` の doc（`[日本語]` の形、子音の打ちかけは前のガイド、止まると切り替え）、`sekka_context_get_purge_prompt` と `e2e/test_purge_candidate.py:36`（「を辞書から消す？（Enter: 消す／Esc: やめる）」）、`e2e/test_realtime_guide.py`（`Nihongo` → `[日本語]`、選び直し中はガイドが出ない）、`fcitx5-sekka/docs/usage.md`（2回目の Ctrl-J で候補ウィンドウ、開いたときは1ページ目の先頭を選ぶ、ラベルのキーは改行が入らない、ページ移動はそのページの先頭を選ぶ、候補ウィンドウの Esc は選び直しを始める前の候補に戻る、第1候補の表示中の Enter は確定して改行、約0.4秒、Ctrl-G でローマ字と一緒に消える）。食い違いの是正: Approach の M030-ED-3 は「Esc か Ctrl-G でローマ字とガイドが消える」だが、usage.md 300〜305 行のとおりローマ字の入力中の Esc は打ったローマ字を文字のまま確定して Esc をアプリへ渡す（文書に `Nihongoh` が入る）ので、手順と期待は Ctrl-G だけにした（SYNTHESIS は Esc を定めていないので SYNTHESIS との食い違いではない）。M029 の SC5-3 で文書の全体を選んだままなので、M030 の行は新しい文書で打つと書いた。CW-2 の Esc の期待は「候補ウィンドウが消え、選び直しを始める前の第1候補に戻る」（usage の Esc・Ctrl-G の取消）。
- 2026-12-20 — build_T004 — Verify（dispatch_driver verify、証拠ではない）: pass。test_ibus_manual_check.py 27 passed、tools/tests 432 passed、grep の各行も通った。
- 2026-12-20 — orchestrator Verify (sidecar gsd-path-verify/task-t004-verify): pass, exit 0; output tail:
  ```
  tools/tests/test_fcitx5_sekka_flake.py .......                           [ 40%]
  tools/tests/test_fetch_skkjisyo.py ...                                   [ 41%]
  tools/tests/test_ibus_manual_check.py ...........................        [ 47%]
  tools/tests/test_icon.py ............                                    [ 50%]
  tools/tests/test_libsekka_flake.py .....                                 [ 51%]
  tools/tests/test_mirror.py ................                              [ 55%]
  tools/tests/test_package_deps.py .............                           [ 58%]
  tools/tests/test_public_workflows.py ................................... [ 66%]
  ....                                                                     [ 67%]
  tools/tests/test_readme_install.py ..................................... [ 76%]
  .....                                                                    [ 77%]
  tools/tests/test_windows_dictionary.py ........                          [ 79%]
  tools/tests/test_windows_installer.py .........................          [ 84%]
  tools/tests/test_windows_public_workflows.py .....................       [ 89%]
  tools/tests/test_windows_publish.py ....                                 [ 90%]
  tools/tests/test_windows_readme.py ..................................... [ 99%]
  ...                                                                      [100%]
  
  ============================= 432 passed in 3.46s ==============================
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t004-verify' is dirty
  ```
