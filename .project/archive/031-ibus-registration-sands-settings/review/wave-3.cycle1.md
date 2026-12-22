# Review — wave 3, cycle 1

Wave verdict: pass
Cycle: 1
Depth: verify-only
Tasks reviewed: 1

検査の形: verify-only（オーケストレーターが書いた。reviewer は立てていない）。T009 の `base` は edd085ad5b0b105d8f0a258f568137ebae4ea602、land のコミットは 2c14cfdd7e082376e511d6327c77b494589e3afd（親が edd085a であることを `git show --format=%P` で確かめた）。Verify の証拠は `build_state.py verify-lookup --command <T009 の Verify> --commit 2c14cfd…` が `hit: true`・`reuse: true` を返した ledger の行（result pass、recorded_at 2026-12-22T12:03:28+00:00。`test_ibus_manual_check.py` 38 passed、`tools/tests` 451 passed）と、task の Log の orchestrator Verify と regression Verify of T007（どちらも exit 0）。差分は `git diff edd085a 2c14cfd` で読んだ（変更は task の `files` の2つと T009 の task ファイルだけ）。

## T009 — 作者の M031 の手確認の記録（単語登録・SandS・設定の変換キー・マスター辞書を外したときの通知、E11）を手順書の確認の表と記録欄に写し、記録が揃っていることを検査に足す: pass

- ✅ T009/AC1 — `ibus-sekka/docs/manual-check.md` の `M031-RG-1`・`M031-RG-2`・`M031-SS-1`・`M031-SS-2` の合否が「合」、備考は空で、作者の記録（PR #65 のコメント issuecomment-7950002093）と一致する。手順と期待の文は変わっていない（差分は合否の列だけ）。足された `test_m031_table_results_recorded` が6行の合否が「合」か「否」であることを確かめ、Verify の行ごとの `grep -qE "^\| $id \|.*\| (合|否) \|"` とともに ledger の pass に含まれる。
- ✅ T009/AC2 — `M031-CF-1` の合否が「合」、備考は空で、作者の記録と一致する。同じ検査で緑。
- ✅ T009/AC3 — `M031-NT-1` の合否が「合」、備考は空で、作者の記録と一致する。同じ検査で緑。
- ✅ T009/AC4 — `### M031 の記録` の日付 2026-12-22、確かめたコミット edd085ad5b0b105d8f0a258f568137ebae4ea602（product は CI の run 50644445740 の head b671b4d と同じ。b671b4d の後は `.project/` の記録だけ）、nixpkgs の rev e80236013dc8b77aa49ca90e7a12d86f5d8d64c9、ibus 1.5.33、GNOME Shell 49.4、PR のコメントの URL、入れる前の入力ソース US、入れる前のフレームワーク ibus-daemon、外す手順の3項（合・止めた・消した）、気づいたこと「なし」が作者の記録どおりに埋まっている。日付と気づいたことは作者が最初の貼り付けで空にし、オーケストレーターの問いの後に作者がコメントを書き換えて埋めた（コメントの今の本文を写した）。`test_m031_record_filled` が値が空でないことを確かめ、Verify の日付・SHA・URL・外す手順の grep と `tools/tests` 全体（451 passed）が ledger の pass に含まれる。
- ✅ N5（judgment）— 外す手順の3項に「入力ソースの一覧が元に戻ったか: 合」「仮想環境を止めたか: 止めた」「ディスクのイメージと out-link を消したか: 消した」が別々の欄で書かれている。オーケストレーターが `$HOME/.cache/sekka-ibus-vm` と `/tmp/sekka-ibus-vm` が無いことを確かめた。入れる前の2項（US、ibus-daemon）もある。
- ✅ T009/IF1 — `## 確認の表` の M030 の行の後に `M031-RG-1`〜`M031-NT-1` の6行が同じ5列で並び、合否に作者の記録が入っている（T007 が置いた行。T009 の差分は合否の列だけ）。
- ✅ T009/IF2 — `## 記録欄` の `### M031 の記録` に契約の12項目が1行ずつあり、値が埋まっている（`test_m031_record_filled` と Verify の grep が ledger の pass）。
- ✅ T009/IF3 — `#### 作者の返答の形` の fenced code block は空の形のまま残っている（差分に無い）。

Warnings (non-blocking):
- 作者は仮想環境の JSON と端末のコマンドを、起動スクリプトの既存の 9p の共有フォルダ（`SHARED_DIR` → 仮想環境の `/tmp/shared`）に置いたメモから仮想環境の中でコピーして貼った（オーケストレーターの提案、リポジトリは変えていない）。作者の記録には無いので手順書には写していない。設定ファイルはテキストエディターで開いて保存する手順のままで、CF-1 の「次のフォーカスから効く」の確かめ方は変わらない。手順書の「どれも手で打つ」の注に共有フォルダの使い方を足すかは ship の後に決める。
- ship で作る milestone の PR のコメントにも、手順書の記録を貼る。

Contract violations (blocking):
- none（変更したパスは task の `files` の2つと T009 の task ファイルだけ）

## Intent coverage

### SC2 — 隔離した ibus-daemon の E2E で、IBus 版の設定ファイルに書いた fcitx5 版と同じ8項目（`DictionaryPath`・ `UserDictionaryPath`・`TriggerKey`・`SandS`・`StickyShiftKey`・`HintKey`・`SelectionKeys`・`CandidateLayout`、名前と 既定値は fcitx5 版・Windows 版と同じ）が効く: 変えた変換キーで変換でき、キーの設定は次にフォーカスしたときから、 辞書の場所2つはエンジンの再起動から効く。設定ファイルが無ければ既定値で動く。: pass
- ✅ E11（held-out、作者の手確認）: `M031-CF-1`（設定ファイルで変えた変換キー Ctrl+Space が次のフォーカスから効き、Ctrl-J は変換しない、知らせは出ない）が作者の 2026-12-22 の記録で「合」。記録は手順書と PR #65 のコメントの両方にある。

### SC3 — 隔離した ibus-daemon の E2E で、マスター辞書が無い・開けない、ユーザー辞書を開けない、設定に受け付けない値がある とき、打鍵が黙って素通しにならず、`org.freedesktop.Notifications` の通知が1回送られ、最初の打鍵で候補の上の1行に 短い知らせが出る。同じ知らせは状態が変わるまで繰り返さない。: pass
- ✅ E11（held-out、作者の手確認）: `M031-NT-1`（マスター辞書を外して `ibus restart` の後、GNOME の通知と候補の上の1行に「Sekka: マスター辞書が見つかりません」が1回だけ出て、打鍵は止まらず、繰り返さず、打った文字を含まない。戻すと通知が出ない）が「合」。

### SC4 — IBus が既定のデスクトップの仮想環境で、作者がテキストエディタで単語登録（Ctrl-R で語を組み立てて Enter、登録中の 下線が見える）と SandS（Space を押しながらの大文字、Space の単打で空白）を確かめ、設定ファイルで変えた変換キーが 効くこと（IBus 版の設定）と、マスター辞書を外したときにデスクトップの通知が出ること（デスクトップの通知）を 確かめる。: pass
- ✅ E11（held-out、作者の手確認）: `M031-RG-1`（単語登録の表示と確定）・`M031-RG-2`（Esc・Ctrl-G でやめる）・`M031-SS-1`（SandS の Shift）・`M031-SS-2`（単打で空白がちょうど1つ、往復なし）が「合」。
- ✅ N5（judgment）: 入れる前の設定と外す手順の結果が記録されている（上の T009 の N5）。

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye: SandS の Space の送り返しの往復（SYNTHESIS の決定 8 の残りの危険）は、作者の手確認 `M031-SS-2` が「合」で、GNOME 49.4 と IBus 1.5.33 では起きなかった。
