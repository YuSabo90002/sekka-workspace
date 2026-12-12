# Review — wave 3, cycle 1

Wave verdict: pass
Cycle: 1
Depth: verify-only
Tasks reviewed: 1

Evidence: the orchestrator's isolated Verify of T009 in its Log (sidecar `gsd-path-verify/task-t009-verify`, pass, exit 0) and the declared-files diff of the landing commit 4e9bdfaa05c2389253c0a12e471271f0be3998d3, whose parent c0cc851e4423062302f814e481928f99dfd29b5f equals the recorded base. The Verify script parses `windows-sekka/docs/manual-check.md`: it requires every `M027-SC*` row of 「## M027 の確認の表」 to read `合`, every field of 「### M027 の記録」 and 「### M027 の性能の記録」 to be filled, the `[PERF]` arithmetic to hold, and the limits of constitution IV to be met, so it fails on any `否` row or any value over a limit. The same sidecar also re-ran the Verify of T004, T005 and T008 (pass).

## T009 — 作者が wave 2 の Windows の CI の artifact の setup.exe で打った「M027 の確認の表」の結果と、windows-sekka-tsf ジョブのログの [PERF] の3行を、手順書の合否・備考の列と「M027 の記録」「M027 の性能の記録」欄に書き写す（否の行・上限を超えた値があればそのまま書いて止まる）: pass

- ✅ T009/AC1 — The orchestrator Verify passed (exit 0). 「## M027 の確認の表」 has all 27 rows (`M027-SC1-1`〜`M027-SC1-7`, `M027-SC4-1`〜`M027-SC4-5`, `M027-SC9-1`〜`M027-SC9-5`, `M027-SC5-1`・`M027-SC5-2`, `M027-SC10-1`・`M027-SC10-2`, `M027-SC3-1`〜`M027-SC3-3`, `M027-SC2-1`〜`M027-SC2-3`) at `合`, matching the author's report of 2026-12-12 relayed verbatim in the brief. 「### M027 の記録」 is filled: date 2026-12-12, winver 26200.10248, run https://github.com/YuSabo90002/sekka-workspace/actions/runs/48936185790 (head 07ae984), UAC 切れている, preparation 4 A with the empty `C:\Program Files\Sekka` left by the wave 1 uninstaller and removed by hand, re-sign-in はい, restart requested for both reinstall and uninstall (message text not captured), SmartScreen・Defender 出ない, 気づいたこと なし.
- ✅ T009/AC2 — 「### M027 の性能の記録」 names run 48936185790 (the same commit as setup.exe) and copies its three lines from the log: `sum_kib=43876` (= 43000 + 876; 876 = 14416 − 13540) ≤ 45000, `activate ms=7.122` ≤ 200, latency `median_ms=1.811` and `max_ms=2.060` < 100. `判定:` is filled; run 48932665246 (b05b163, sum 43820 / activate 7.614 / median 2.240 / max 2.435) is recorded as a reference. The Verify checks the arithmetic and the limits.
- ✅ T009/IF1 — The section shapes defined by T008 are unchanged: the table columns and ids, the `### M027 の記録` and `### M027 の性能の記録` field labels; only the 合否・備考 cells and field values were filled. M023〜M026 tables' 合否 columns are unchanged.
- ✅ T009/IF2 — The `[PERF]` lines are copied in the T003 format (`limit_kib=45000`, `limit_ms=200`, `count=23 dropped=3 … limit_ms=100`).

Warnings (non-blocking):
- The restart message text for `M027-SC3-2` and `M027-SC2-1` was not captured by the author; the record says so honestly.

Contract violations (blocking):
- none. The landing commit changes only `windows-sekka/docs/manual-check.md` (declared) and the task file (orchestrator fields and an appended Log).

## Intent coverage

### SC1 — 仮想環境で（手で登録した開発中の版を手順書の手順で外した後で）setup.exe を管理者の権限で実行すると（UAC が有効な環境では管理者の確認の後に）、ライセンス（GPL-3.0-or-later）が示されて Sekka が入り、Program Files\Sekka に LICENSE と辞書の告知 DICTIONARY が置かれ、案内どおりにした後で入力方式の一覧に Sekka が出て、メモ帳で `Kanji` + Ctrl-J → 漢字 になる。辞書を手で置く手順も手でサーバを起こす手順も要らず、サインインし直してもサーバが起きている。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残す。: pass
- ✅ `M027-SC1-1`〜`M027-SC1-7` are `合` in windows-sekka/docs/manual-check.md with date, winver and run URL in 「### M027 の記録」 (T009 Verify pass).

### SC2 — Windows のインストールされているアプリの一覧から Sekka を削除すると、サーバが動いていても止まり、入力方式の一覧から消え、Program Files と Program Files (x86) の下の Sekka のファイルが（再起動を案内された場合は再起動の後に）無くなり、`%APPDATA%\Sekka` の利用者のデータは残る。 作者が手順書の記録欄に結果を残す。: pass
- ✅ `M027-SC2-1`〜`M027-SC2-3` are `合`; `M027-SC2-3` 備考 「空のフォルダ: 無し」; restart requested and recorded.

### SC3 — メモ帳を開いたまま（サーバが動いたまま）setup.exe で同じ版を入れ直すと失敗せずに終わり（使用中の DLL は再起動時の置き換えと案内され）、再起動の後も変換できて、登録した語が残っている。 作者が手順書の記録欄に結果を残す。: pass
- ✅ `M027-SC3-1`〜`M027-SC3-3` are `合`; restart requested at `M027-SC3-2` and recorded.

### SC4 — setup.exe で入れた環境で、手順書の全項目（変換の打鍵表・候補ウィンドウの操作表・選び直し・文字種の切り替え・取消・ヒント・単語登録・SandS・sticky shift）がメモ帳で fcitx5-sekka の README と同じ結果になり、スタートメニューの設定のショートカットから開いた設定のダイアログで変えた変換キーが次の打鍵から効く。 作者が手順書の記録欄に結果を残す。: pass
- ✅ `M027-SC4-1`〜`M027-SC4-5` are `合` (re-run of the M023〜M026 Notepad rows and the Start-menu dialog trigger-key change).

### SC5 — setup.exe で入れた環境で、Notepad++ の 32 ビット版で M025 の成功基準 2 が同じ結果になる（M026 E7 の CUAS の文脈の Space のタップの合否もここで問う）。 作者が手順書の記録欄に結果を残す。: pass
- ✅ `M027-SC5-1` and `M027-SC5-2` are `合`; `M027-SC5-2` 備考 「期待どおり」 (M026 E7 judged here).

### SC6 — 性能の記録の行が CI（合否に入らない `windows-sekka-tsf` ジョブの run のログ）に出て、サーバの Working Set とテスト用ホスト1つの TIP の増分の和が 45MB 以下、TIP の Activate から入力できるまで（サーバ起動済み）が 200ms 以下、Ctrl-J の `KeyDown` から composition の更新までの遅延（23 回、先頭 3 回を捨てる）の中央値と最大値が 100ms 未満。`PrivateUsage` も記録の行に出る。: pass
- ✅ Run 48936185790: `sum_kib=43876` ≤ 45000, `activate ms=7.122` ≤ 200, latency median 1.811 / max 2.060 < 100, `server_private_usage_kib=33012` present; copied into 「### M027 の性能の記録」 (T009 Verify pass).

### SC9 — setup.exe で入れた環境で、手順書の全項目（SC4 と同じ表）が Edge で fcitx5-sekka の README と同じ結果になる。 作者が手順書の記録欄に結果を残す。: pass
- ✅ `M027-SC9-1`〜`M027-SC9-5` are `合`.

### SC10 — setup.exe で入れた環境で、AppContainer のストアアプリで M025 の成功基準 3 が同じ結果になる。 作者が手順書の記録欄に結果を残す。: pass
- ✅ `M027-SC10-1` and `M027-SC10-2` are `合`.

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye: restart message text not captured (recorded as such)
