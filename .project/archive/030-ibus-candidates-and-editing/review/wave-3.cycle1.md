# Review — wave 3, cycle 1

Wave verdict: pass
Cycle: 1
Depth: verify-only
Tasks reviewed: 1

検査の形: verify-only（オーケストレーターが書いた。reviewer は立てていない）。T008 の `base` は 67eadd78e4b089f4c4baa9d04fd8fe6b6773652e、land のコミットは 45d558a4cd9abb195609ed848f2cf67b88962710（親が 67eadd7 であることを `git show --format=%P` で確かめた）。Verify の証拠は `build_state.py verify-lookup --command <T008 の Verify> --commit 45d558a` が `reuse: true` を返した ledger の行（base 67eadd7、sidecar gsd-path-verify/task-t008-verify、exit 0、result pass、recorded_at 2026-12-20T12:39:15Z。`test_ibus_manual_check.py` 29 passed、`tools/tests` 435 passed）と、task の Log の orchestrator Verify と regression Verify of T004（どちらも pass、exit 0）。差分は `git diff 67eadd7 45d558a` で読んだ。

## T008 — 作者の M030 の手確認の記録（候補ウィンドウ・ラベル・ページ・ガイド・Ctrl-X、E7・E8）を手順書の確認の表と記録欄に写し、記録が揃っていることを検査に足す: pass

- ✅ T008/AC1 — `ibus-sekka/docs/manual-check.md` の `M030-CW-1`・`M030-CW-2` の合否が「合」、備考は空で、作者の記録（PR #63 のコメント issuecomment-7886785440 の表）と一致する。手順と期待の文は変わっていない（差分は合否と備考の列だけ）。`tools/tests/test_ibus_manual_check.py` に足された `test_m030_table_results_recorded` が7行の合否が「合」か「否」であることを確かめ、Verify の行ごとの `grep -qE "^\| $id \|.*\| (合|否) \|"` とともに ledger の pass に含まれる。
- ✅ T008/AC2 — `M030-ED-1`〜`M030-ED-5` の合否がどれも「合」、備考は `M030-ED-5` の「Ctrl-R は打たずに確認を終えた」だけで、作者の記録と一致する。同じ検査で緑。
- ✅ T008/AC3 — `### M030 の記録` の日付 2026-12-20、確かめたコミット 67eadd7（product は 2e5f6c3 と同じ。`git diff --stat 2e5f6c3 67eadd7 -- ibus-sekka libsekka nix flake.nix flake.lock` は空）、nixpkgs の rev e80236013dc8b77aa49ca90e7a12d86f5d8d64c9、IBus 1.5.33、GNOME Shell 49.4、PR のコメントの URL、入れる前の入力ソース US、入れる前のフレームワーク「記録なし」（作者が 2026-12-20 に確かめた）、外す手順を行った結果、気づいたことが埋まっている。`test_m030_record_filled` が値が空でないことを確かめ、Verify の日付・SHA・URL・外す手順の grep と `tools/tests` 全体（435 passed）が ledger の pass に含まれる。
- ✅ N4（judgment）— 外す手順を行った結果に「入力ソースの一覧が元に戻った（US だけ）」「仮想環境を止めた」「イメージと out-link は後で作者が消した」が書かれ、作者の返答の原文が task の Log にある。オーケストレーターが `$HOME/.cache/sekka-ibus-vm` と `/tmp/sekka-ibus-vm` が無いことを確かめた。coder は記録に欠けがあった時点で NEEDS-ORCHESTRATOR で止まり、観察を作っていない。
- ✅ T008/IF1 — `## 確認の表` の M029 の7行の後に `M030-CW-1`〜`M030-ED-5` の7行が同じ5列で並び、合否と備考に作者の記録が入っている（T004 が置いた行。T008 の差分は合否と備考の列だけ。`test_m030_table_results_recorded` と Verify の行ごとの grep が ledger の pass）。
- ✅ T008/IF2 — `## 記録欄` の `### M030 の記録` に契約の10項目が1行ずつあり、値が埋まっている（`test_m030_record_filled` と Verify の日付・SHA・URL・外す手順の grep が ledger の pass）。

Warnings (non-blocking):
- 記録欄に、Interface contract に無い1行「マスター辞書のパス（準備 5 の /proc の maps）」がある（M029 の記録と同じ名前の行で、準備 5 が記録欄に書くよう指示している値）。
- PR #63 のコメントの「外す手順を行った結果」は「合（作者の返答は「OK」）」のままで、手順書の記録は作者のその後の返答（イメージと out-link を後で消した）で詳しくなっている。ship で作る milestone の PR のコメントには手順書の記録を貼る。

Contract violations (blocking):
- none（変更したパスは task の `files` の2つと T008 の task ファイルだけ）

## Intent coverage

### SC3 — IBus が既定のデスクトップの候補ウィンドウに、libsekka の今のページの候補がラベル付きで出て、ページ送りで次のページに 変わる。: pass
- ✅ E7（held-out、作者の手確認）: `M030-CW-1`（今のページの候補7件まで、`a. `〜`l. ` のラベル、矢印なし）と `M030-CW-2`（Ctrl-N で次のページに入れ替わる、Ctrl-P で戻る、Esc で消える）が作者の 2026-12-20 の記録で「合」。記録は手順書と PR #63 のコメントの両方にある。

### SC4 — IBus が既定のデスクトップのテキストエディタで、ラベルのキーで選んだ候補が確定し、リアルタイムガイドと Ctrl-X の確認の プロンプトが見える。: pass
- ✅ E8（held-out、作者の手確認）: `M030-ED-1`（`a` で最初の候補が確定）・`M030-ED-2`（`l` で7番目の候補が確定）・`M030-ED-3`（ガイドが出て、子音の打ちかけで約 0.4 秒後に切り替わる）・`M030-ED-4`（Ctrl-X のプロンプトが出て Esc でやめる）・`M030-ED-5`（Ctrl-R は打たない）が「合」。
- ✅ N4（judgment）: 入れる前の設定と外す手順の結果が記録されている（上の T008 の N4）。

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye: 作者の気づき「候補の総ページ数が分からない」は、今のページだけを送る決定（作者の裁定）の帰結で、M030 の範囲では不具合でない。
