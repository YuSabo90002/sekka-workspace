# Archive — 027-installer-and-dictionary

Milestone: installer-and-dictionary
Shipped: 2026-12-12
Final verdict: all criteria met; project verify passed
Waves: 3  Tasks: 11 done / 11 total  Review cycles used: 1/1/1
Carried forward: none

## Success criteria at ship

| Criterion | Verdict | Evidence |
|-----------|---------|----------|
| 仮想環境で（手で登録した開発中の版を手順書の手順で外した後で）setup.exe を管理者の権限で実行すると（UAC が有効な環境では管理者の確認の後に）、ライセンス（GPL-3.0-or-later）が示されて Sekka が入り、Program Files\Sekka に LICENSE と辞書の告知 DICTIONARY が置かれ、案内どおりにした後で入力方式の一覧に Sekka が出て、メモ帳で `Kanji` + Ctrl-J → 漢字 になる。辞書を手で置く手順も手でサーバを起こす手順も要らず、サインインし直してもサーバが起きている。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残す。 | met | windows-sekka/docs/manual-check.md:783-791, :852-858, :958-970（M027 の先行確認の記録）, :972-986（M027 の記録）; windows-sekka/installer/sekka.iss:63-85; GitHub Actions run 48936185790 job 150510207573 |
| Windows のインストールされているアプリの一覧から Sekka を削除すると、サーバが動いていても止まり、入力方式の一覧から消え、Program Files と Program Files (x86) の下の Sekka のファイルが（再起動を案内された場合は再起動の後に）無くなり、`%APPDATA%\Sekka` の利用者のデータは残る。 作者が手順書の記録欄に結果を残す。 | met | windows-sekka/docs/manual-check.md:876-878, :972-986; windows-sekka/installer/sekka.iss:87-96; tools/tests/test_windows_installer.py:426, :444; .project/review/final-gap-1.md; .project/build/verify-ledger.jsonl (bb6f876); run 48936185790 job 150510207573 |
| メモ帳を開いたまま（サーバが動いたまま）setup.exe で同じ版を入れ直すと失敗せずに終わり（使用中の DLL は再起動時の置き換えと案内され）、再起動の後も変換できて、登録した語が残っている。 作者が手順書の記録欄に結果を残す。 | met | windows-sekka/docs/manual-check.md:873-875, :972-986; windows-sekka/server/tests/stop.rs; windows-sekka/installer/sekka.iss:53, :64, :70, :98-117; run 48936185790 job 150510207573 |
| setup.exe で入れた環境で、手順書の全項目（変換の打鍵表・候補ウィンドウの操作表・選び直し・文字種の切り替え・取消・ヒント・単語登録・SandS・sticky shift）がメモ帳で fcitx5-sekka の README と同じ結果になり、スタートメニューの設定のショートカットから開いた設定のダイアログで変えた変換キーが次の打鍵から効く。 作者が手順書の記録欄に結果を残す。 | met | windows-sekka/docs/manual-check.md:859-863, :972-986; windows-sekka/installer/sekka.iss:76-78; windows-sekka/settings/sekka-settings.exe.manifest:13 |
| setup.exe で入れた環境で、Notepad++ の 32 ビット版で M025 の成功基準 2 が同じ結果になる（M026 E7 の CUAS の文脈の Space のタップの合否もここで問う）。 作者が手順書の記録欄に結果を残す。 | met | windows-sekka/docs/manual-check.md:869-870, :972-986; windows-sekka/tip/src/register.rs:48, :83, :155-186; windows-sekka/tip/src/lib.rs:94-115 |
| 性能の記録の行が CI（合否に入らない `windows-sekka-tsf` ジョブの run のログ）に出て、サーバの Working Set とテスト用ホスト1つの TIP の増分の和が 45MB 以下、TIP の Activate から入力できるまで（サーバ起動済み）が 200ms 以下、Ctrl-J の `KeyDown` から composition の更新までの遅延（23 回、先頭 3 回を捨てる）の中央値と最大値が 100ms 未満。`PrivateUsage` も記録の行に出る。 | met | run 48936185790 job 150510207626; windows-sekka/tsf-testhost/src/perf.rs:27-34, :99-150, :262-330; windows-sekka/tsf-testhost/src/host/mod.rs:910-931, :978-989; windows-sekka/docs/manual-check.md:988-1011; .project/build/verify-ledger.jsonl (bb6f876) |
| Windows の CI のテストで、マップ中のマスター辞書への書き込みと置き換えが拒まれ（読み取りの共有は許される）、Linux で生成した `master-dict.db` が Windows で読めることが確かめられている。サーバの統合テストで、停止の要求を受けたサーバが利用者辞書を書き出して終わり、開き直すと登録した語が残っていることが確かめられている。windows-sekka の SKK-JISYO.L の固定値の写しと `FetchSkkJisyo.cmake` の一致を縛る検査が `tools/tests/` にあって緑。 | met | libsekka/src/dictionary/immutable_dict.rs:65-72, :86-108, :391-; windows-sekka/server/tests/stop.rs; windows-sekka/server/tests/full_dict.rs; tools/tests/test_windows_dictionary.py:86-108; run 48936185790 jobs 150509952426, 150510207573, 150509952683; .project/review/final-gap-1.md |
| Windows の CI のジョブ（x86 の TIP のビルドと setup.exe の作成を含む）と Linux の既存の CI のジョブ（fcitx5-sekka の GoogleTest と E2E を含む）が緑のまま。 | met | run 48936185790; run 48932665246; .project/review/final-gap-1.md; .project/build/verify-ledger.jsonl (bb6f876) |
| setup.exe で入れた環境で、手順書の全項目（SC4 と同じ表）が Edge で fcitx5-sekka の README と同じ結果になる。 作者が手順書の記録欄に結果を残す。 | met | windows-sekka/docs/manual-check.md:864-868, :972-986; windows-sekka/tip/src/register.rs:48-186 |
| setup.exe で入れた環境で、AppContainer のストアアプリで M025 の成功基準 3 が同じ結果になる。 作者が手順書の記録欄に結果を残す。 | met | windows-sekka/docs/manual-check.md:871-872, :972-986; windows-sekka/tip/src/register.rs:48-186 |

## Contents

- build/evidence.json
- build/verify-ledger.jsonl
- intent/INTENT.md
- plan/PLAN.md
- research/DOCS-AUDIT.md
- research/SYNTHESIS.md
- research/evidence-codebase.md
- review/FINAL.md
- review/final-gap-1.md
- review/wave-1.cycle1.md
- review/wave-2.cycle1.md
- review/wave-3.cycle1.md
- tasks/T001-master-dictionary-for-windows.md
- tasks/T002-installer-install-path.md
- tasks/T003-tsf-testhost-performance-record.md
- tasks/T004-manual-check-installer-early.md
- tasks/T005-manual-check-installer-early-record.md
- tasks/T006-protocol-v5-server-stop.md
- tasks/T007-installer-uninstall-and-reinstall.md
- tasks/T008-manual-check-m027-and-docs.md
- tasks/T009-manual-check-m027-record.md
- tasks/T010-inno-version-and-perf-first-key.md
- tasks/T011-perf-keys-through-sendinput.md

## Notes

- none
