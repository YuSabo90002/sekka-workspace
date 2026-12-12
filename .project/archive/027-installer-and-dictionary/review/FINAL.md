# Final Review — installer-and-dictionary (M027)

Reviewed HEAD: bb6f876bdf995fe9787fb8adf9c0ca0ca8186d4a
Overall verdict: pass

<!-- 7つの surface はすべて作者の WinBoat の Windows 11 の仮想環境でしか見られない（PLAN.md Surface contract の注）。
     reviewer は walkthrough を自分では行えないので、作者が行って windows-sekka/docs/manual-check.md に書き写した
     記録（「M027 のインストーラの先行確認」〔T005〕・「M027 の確認の表」と「M027 の記録」〔T009〕、2026-12-12、
     winver 26200.10248、UAC は切れている）と、Windows の CI の run 48936185790（head 07ae984）のログで判定した。
     `git diff --stat 07ae984 bb6f876` は .project/ と windows-sekka/docs/manual-check.md（記録の書き写し）だけで、
     製品のコードは 07ae984 と reviewed HEAD で同じ。
     憲章 6.2.3 の改訂（T008）は、メンテナ全員一致の承認を milestone の PR のコメントで得る手順がまだ残っている
     （ship・PR の時点の人の手順で、成功基準ではない）。 -->

## Success criteria

### SC1 — 仮想環境で（手で登録した開発中の版を手順書の手順で外した後で）setup.exe を管理者の権限で実行すると（UAC が有効な環境では管理者の確認の後に）、ライセンス（GPL-3.0-or-later）が示されて Sekka が入り、Program Files\Sekka に LICENSE と辞書の告知 DICTIONARY が置かれ、案内どおりにした後で入力方式の一覧に Sekka が出て、メモ帳で `Kanji` + Ctrl-J → 漢字 になる。辞書を手で置く手順も手でサーバを起こす手順も要らず、サインインし直してもサーバが起きている。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残す。

- **Verdict**: met
- **Surface**: setup.exe のインストーラ
- **Check**: Surface contract「setup.exe のインストーラ」の Walkthrough 1〜5（行 `M027-W1-1`〜`M027-W1-9`）を作者が仮想環境で実施した記録と、通しの確認での再確認（`M027-SC1-1`〜`M027-SC1-7`）を読んだ。judgment N4・N5 は `windows-sekka/installer/sekka.iss` を読んで判定した。
- **Observed**: 先行確認（run 48927210386 の artifact、head 8beede4）の9行すべて 合、通しの確認（run 48936185790 の artifact `windows-sekka-setup`、head 07ae984）の SC1-1〜SC1-7 すべて 合: 手で入れた版を外した後に実行し、GPL-3.0-or-later のライセンスの画面、`C:\Program Files\Sekka` に `sekka_tip.dll`・`sekka-server.exe`・`sekka-settings.exe`・`master-dict.db`・`LICENSE`・`DICTIONARY`、`C:\Program Files (x86)\Sekka` に `sekka_tip.dll`、HKLM の Run の値、サインインし直した後の一覧に Sekka が1つ、メモ帳で `Kanji` + Ctrl-J がその時の第1候補になり Enter で確定、サインインし直した後もサーバが動いて最初の打鍵から変換（辞書もサーバも手で置いていない）。記録欄に日付 2026-12-12・winver 26200.10248・各行の合否がある。N4: `sekka.iss` にダウンロード・ネットワークの行は無く（全ファイルが `[Files]` で同梱、コメント「It downloads nothing」）、サーバ・protocol・installer のコードに TcpStream・HTTP・WinHttp の類は無い（`grep` で該当は CI 用の `master-dict.sh` の SKK-JISYO.L の取得だけで、setup.exe とサーバの実行時の経路ではない）— N4 に反しない。N5: `sekka.iss` の `[Registry]` は HKLM の Run の値1つだけで、TSF の登録は `regserver`（TIP の DllRegisterServer）と `sekka-server.exe --add-profile`（InstallLayoutOrTip）だけ — N5 に反しない。CI の job 150510207573 のログに `Successful compile` と artifact `windows-sekka-setup`（Inno Setup 6.5.4）。
- **Reference**: windows-sekka/docs/manual-check.md:783-791, :852-858, :958-970（M027 の先行確認の記録）, :972-986（M027 の記録）; windows-sekka/installer/sekka.iss:63-85; GitHub Actions run 48936185790 job 150510207573
- **Finding**: none
- **Fix direction**: none

### SC2 — Windows のインストールされているアプリの一覧から Sekka を削除すると、サーバが動いていても止まり、入力方式の一覧から消え、Program Files と Program Files (x86) の下の Sekka のファイルが（再起動を案内された場合は再起動の後に）無くなり、`%APPDATA%\Sekka` の利用者のデータは残る。 作者が手順書の記録欄に結果を残す。

- **Verdict**: met
- **Surface**: Windows のインストールされているアプリの一覧
- **Check**: Surface contract「Windows のインストールされているアプリの一覧」の Walkthrough 1〜3（行 `M027-SC2-1`〜`M027-SC2-3`）の作者の記録を読み、held-out E4 の検査の出力を確かめた。
- **Observed**: SC2-1〜SC2-3 すべて 合: サーバが動きメモ帳を開いた状態で削除し、エラー無しに終わり再起動を求められた、`sekka-server.exe` と HKLM の Run の値が消え、両方の一覧から Sekka が消えた、再起動の後 `Test-Path` が Program Files と Program Files (x86) の両方で `False`（空のフォルダ: 無し）、`%APPDATA%\Sekka` は残る。E4（held-out）: `tools/tests/test_windows_installer.py::test_e4_uninstall_stops_then_kills`・`test_e4_reinstall_stops_then_kills_in_prepare_to_install` を含む `test_windows_installer.py` の 25 件が project Verify（final-gap-1、ledger の bb6f876 の行）で全通過（`tools/tests` 239 passed）。`--stop` の振る舞いはサーバのテストが Windows の CI で通過（`stop::tests::stop_to_another_version_is_refused`・`stop_exit_codes`・`pipe::e6_stop_exe_without_a_server_is_zero` ok）。`sekka.iss` の `[UninstallRun]` は `--remove-profile` → `--stop` → `taskkill /F /IM sekka-server.exe` の順で、利用者のデータのフォルダを消す行は無い。
- **Reference**: windows-sekka/docs/manual-check.md:876-878, :972-986; windows-sekka/installer/sekka.iss:87-96; tools/tests/test_windows_installer.py:426, :444; .project/review/final-gap-1.md; .project/build/verify-ledger.jsonl (bb6f876); run 48936185790 job 150510207573
- **Finding**: none
- **Fix direction**: none

### SC3 — メモ帳を開いたまま（サーバが動いたまま）setup.exe で同じ版を入れ直すと失敗せずに終わり（使用中の DLL は再起動時の置き換えと案内され）、再起動の後も変換できて、登録した語が残っている。 作者が手順書の記録欄に結果を残す。

- **Verdict**: met
- **Surface**: Win11 仮想環境のメモ帳
- **Check**: Surface contract「Win11 仮想環境のメモ帳」の Walkthrough 1〜3（行 `M027-SC3-1`〜`M027-SC3-3`）の作者の記録を読み、held-out E6 のテストの出力を確かめた。
- **Observed**: SC3-1〜SC3-3 すべて 合: Ctrl-R で語を登録、メモ帳を開いたまま同じ setup.exe を実行してエラー無しに終わり再起動を求められた、再起動の後にサーバが動き `Ishika` + Ctrl-J のその時の第1候補が登録した語。E6（held-out）: Linux の project Verify で `e6_registered_word_survives_a_stop_in_process`・`e6_keys_queued_before_a_stop_are_answered_in_process` ok（ledger bb6f876）、Windows の CI の `tests\stop.rs` で `pipe::e6_stop_exe_saves_and_ends_the_server`・`pipe::e6_stop_exe_refuses_server_arguments`・`pipe::e6_stop_exe_without_a_server_is_zero` を含む 6 passed; 0 failed。`sekka.iss` の `PrepareToInstall` が `--stop` → `taskkill` を行い、TIP の DLL は `restartreplace`、`CloseApplications=no`。
- **Reference**: windows-sekka/docs/manual-check.md:873-875, :972-986; windows-sekka/server/tests/stop.rs; windows-sekka/installer/sekka.iss:53, :64, :70, :98-117; run 48936185790 job 150510207573
- **Finding**: none
- **Fix direction**: none

### SC4 — setup.exe で入れた環境で、手順書の全項目（変換の打鍵表・候補ウィンドウの操作表・選び直し・文字種の切り替え・取消・ヒント・単語登録・SandS・sticky shift）がメモ帳で fcitx5-sekka の README と同じ結果になり、スタートメニューの設定のショートカットから開いた設定のダイアログで変えた変換キーが次の打鍵から効く。 作者が手順書の記録欄に結果を残す。

- **Verdict**: met
- **Surface**: スタートメニューの設定のショートカット
- **Check**: Surface contract「スタートメニューの設定のショートカット」の Walkthrough 1〜2（行 `M027-SC4-1`〜`M027-SC4-5`）の作者の記録を読み、judgment N8 を `sekka.iss` の `[Icons]` と `windows-sekka/settings/sekka-settings.exe.manifest` で判定した。
- **Observed**: SC4-1〜SC4-5 すべて 合: スタートメニューの「Sekka の設定」が管理者の確認を出さずに開き、変換キーを Ctrl-O にして保存すると開いたままのメモ帳で `Kanji` + Ctrl-O がその時の第1候補、Ctrl-J に戻せた。M023〜M026 の表（変換・候補ウィンドウ・選び直し・文字種・取消・ヒント・単語登録・SandS・sticky shift）をメモ帳で打ち直し、元の表のどの行も期待どおり。N8: `[Icons]` の「Sekka の設定」は `Filename: "{app}\sekka-settings.exe"` だけで `runas` も昇格の指定も無く、設定 exe のマニフェストは `requestedExecutionLevel level="asInvoker"`。`[Run]` の2行は `runasoriginaluser`（利用者の権限）で、ショートカットに管理者の起動は無い — N8 に反しない。
- **Reference**: windows-sekka/docs/manual-check.md:859-863, :972-986; windows-sekka/installer/sekka.iss:76-78; windows-sekka/settings/sekka-settings.exe.manifest:13
- **Finding**: none
- **Fix direction**: none

### SC5 — setup.exe で入れた環境で、Notepad++ の 32 ビット版で M025 の成功基準 2 が同じ結果になる（M026 E7 の CUAS の文脈の Space のタップの合否もここで問う）。 作者が手順書の記録欄に結果を残す。

- **Verdict**: met
- **Surface**: Notepad++ の 32 ビット版
- **Check**: Surface contract「Notepad++ の 32 ビット版」の Walkthrough 1〜2（行 `M027-SC5-1`・`M027-SC5-2`）の作者の記録を読み、judgment N9 を TIP のコードで判定した。
- **Observed**: SC5-1 合（M025 の表と M025 の IMM32 の表の Notepad++ の行がすべて期待どおり、x86 の TIP が `C:\Program Files (x86)\Sekka` から読み込まれた）、SC5-2 合（SandS ON の Space のタップ、M026 E7: 空白の数と位置が期待どおり）。N9: `windows-sekka/tip/src` でファイル・レジストリの API を使うのは `register.rs`（DllRegisterServer／DllUnregisterServer の COM クラスのキー、regsvr32 がインストールのときに呼ぶ）だけで、アプリの中の打鍵の経路にファイル・レジストリの読み書きは無い。M027 での TIP の差分は `tip/src/lib.rs` のテスト 23 行だけ（`git diff --stat ed6ed2c bb6f876 -- windows-sekka/tip`）— N9 に反しない。
- **Reference**: windows-sekka/docs/manual-check.md:869-870, :972-986; windows-sekka/tip/src/register.rs:48, :83, :155-186; windows-sekka/tip/src/lib.rs:94-115
- **Finding**: none
- **Fix direction**: none

### SC6 — 性能の記録の行が CI（合否に入らない `windows-sekka-tsf` ジョブの run のログ）に出て、サーバの Working Set とテスト用ホスト1つの TIP の増分の和が 45MB 以下、TIP の Activate から入力できるまで（サーバ起動済み）が 200ms 以下、Ctrl-J の `KeyDown` から composition の更新までの遅延（23 回、先頭 3 回を捨てる）の中央値と最大値が 100ms 未満。`PrivateUsage` も記録の行に出る。

- **Verdict**: met
- **Check**: `gh run view 48936185790 --log --job 150510207626 | grep '\[PERF\]'`（read-only）; held-out E11 のテストの出力を ledger で確かめた; judgment N6 を `windows-sekka/tsf-testhost/src/perf.rs`・`host/mod.rs` で判定した。
- **Observed**: `[PERF] memory server_working_set_kib=43000 server_private_usage_kib=33012 host_without_sekka_kib=13540 host_with_sekka_kib=14416 tip_delta_kib=876 sum_kib=43876 limit_kib=45000` / `[PERF] activate ms=7.122 limit_ms=200` / `[PERF] latency count=23 dropped=3 median_ms=1.811 max_ms=2.060 limit_ms=100` — 43876 ≤ 45000、7.122 ≤ 200、1.811・2.060 < 100、PrivateUsage も出ている（ジョブ自体は spike の前提 A7 で failure だが、合否に入らないジョブで、行は出た）。E11（held-out）: project Verify で `perf::tests::e11_*` 14 件 ok（`e11_latency_drops_only_the_first_three_and_keeps_the_slowest_of_the_rest`・`e11_latency_needs_exactly_twenty_three_samples`・`e11_memory_line_has_raw_counters_delta_sum_and_limit` など、ledger bb6f876）。行が出た run で判定したので再実行の規則は発火していない。N6: `latency_stats` は先頭 `LATENCY_DROPPED`=3 だけを捨てて残りの 20 を並べ中央値と最大値を出し（perf.rs:126-134）、memory の行は `GetProcessMemoryInfo` の `WorkingSetSize` と `PrivateUsage` の生の値（host/mod.rs:910-931）を、フル辞書（`needs: master-dict`）で `STEADY_ROUNDS`=3 周の後に出す — 測る範囲を狭めていない、N6 に反しない。
- **Reference**: run 48936185790 job 150510207626; windows-sekka/tsf-testhost/src/perf.rs:27-34, :99-150, :262-330; windows-sekka/tsf-testhost/src/host/mod.rs:910-931, :978-989; windows-sekka/docs/manual-check.md:988-1011; .project/build/verify-ledger.jsonl (bb6f876)
- **Finding**: none
- **Fix direction**: none

### SC7 — Windows の CI のテストで、マップ中のマスター辞書への書き込みと置き換えが拒まれ（読み取りの共有は許される）、Linux で生成した `master-dict.db` が Windows で読めることが確かめられている。サーバの統合テストで、停止の要求を受けたサーバが利用者辞書を書き出して終わり、開き直すと登録した語が残っていることが確かめられている。windows-sekka の SKK-JISYO.L の固定値の写しと `FetchSkkJisyo.cmake` の一致を縛る検査が `tools/tests/` にあって緑。

- **Verdict**: met
- **Check**: `gh run view 48936185790 --log --job 150509952426`（libsekka (Rust, Windows)）と `--job 150510207573`（windows-sekka (Rust, Windows)）の該当行（read-only）; project Verify の ledger の出力; judgment N7 を `git diff ed6ed2c bb6f876 -- libsekka fcitx5-sekka e2e` で判定した。
- **Observed**: E13（held-out）: Windows の CI で `e13_windows_share_mode::e13_opening_a_mapped_dictionary_for_writing_fails`・`e13_replacing_a_mapped_dictionary_fails`・`e13_deleting_a_mapped_dictionary_fails`・`e13_a_second_reader_opens_a_mapped_dictionary` がすべて ok（631 passed; 0 failed）。E12: `cargo test -p sekka-server --test full_dict -- --ignored` で `e12_a_master_dictionary_built_on_linux_converts ... ok`（ubuntu の `master dictionary for Windows (built on Linux)` ジョブの artifact `sekka-master-dict`）。停止: `pipe::e6_stop_exe_saves_and_ends_the_server` と `e6_registered_word_survives_a_stop_in_process` ok（stop.rs 6 passed）。E14（held-out）: `tools/tests/test_windows_dictionary.py` の `test_e14_master_dict_script_matches_fetch_skk_jisyo`・`test_e14_dictionary_notice_matches_fetch_skk_jisyo`・`test_e14_manual_check_matches_fetch_skk_jisyo`・`test_e14_one_character_off_copies_are_rejected` を含む 8 件が project Verify で全通過（tools/tests 239 passed）、CI の tools tests ジョブも success。N7: libsekka の差分は `immutable_dict.rs` だけで、`#[cfg(windows)]` の `OpenOptionsExt::share_mode(FILE_SHARE_READ)` と `#[cfg(not(windows))]` の `File::open`、`unsafe` の追加は無し（既存の `Mmap::map` に `// SAFETY:` の文を足しただけ）、`fcitx5-sekka`・`e2e`・`libsekka/src/capi.rs` は `git diff --quiet ed6ed2c` で差分なし（project Verify の末尾）— N7 に反しない。
- **Reference**: libsekka/src/dictionary/immutable_dict.rs:65-72, :86-108, :391-; windows-sekka/server/tests/stop.rs; windows-sekka/server/tests/full_dict.rs; tools/tests/test_windows_dictionary.py:86-108; run 48936185790 jobs 150509952426, 150510207573, 150509952683; .project/review/final-gap-1.md
- **Finding**: none
- **Fix direction**: none

### SC8 — Windows の CI のジョブ（x86 の TIP のビルドと setup.exe の作成を含む）と Linux の既存の CI のジョブ（fcitx5-sekka の GoogleTest と E2E を含む）が緑のまま。

- **Verdict**: met
- **Check**: `gh run view 48936185790 --json jobs,headSha,conclusion`（read-only）; `git diff --stat 07ae984 bb6f876`; project Verify（final-gap-1）。
- **Observed**: run 48936185790（head 07ae984、conclusion success）: libsekka (Rust, Windows)・master dictionary for Windows (built on Linux)・windows-sekka (Rust, Windows)（`cargo build -p sekka-tip --release --target i686-pc-windows-msvc`、ISCC の `Successful compile`、artifact `windows-sekka-setup`）・libsekka (Rust)・fcitx5-sekka (C++)・e2e (isolated fcitx5)・nix・tools tests・Commit Message Lint がすべて success。failure は合否に入らない `windows-sekka TSF test host (spike, not a gate)` だけ（前提 A7）。07ae984 → bb6f876 の差分は .project/ と手順書だけ。reviewed HEAD の project Verify は pass（ctest 全通過、e2e 398 passed、tools/tests 239 passed、x86_64・i686 の Windows のターゲットの clippy を含む）。
- **Reference**: run 48936185790; run 48932665246; .project/review/final-gap-1.md; .project/build/verify-ledger.jsonl (bb6f876)
- **Finding**: none
- **Fix direction**: none

### SC9 — setup.exe で入れた環境で、手順書の全項目（SC4 と同じ表）が Edge で fcitx5-sekka の README と同じ結果になる。 作者が手順書の記録欄に結果を残す。

- **Verdict**: met
- **Surface**: Win11 仮想環境の Edge
- **Check**: Surface contract「Win11 仮想環境の Edge」の Walkthrough 1〜2（行 `M027-SC9-1`〜`M027-SC9-5`）の作者の記録を読み、judgment N11 を TIP のコードで判定した。
- **Observed**: SC9-1〜SC9-5 すべて 合: Edge のテキスト欄で `Kanji`・`kanJi` + Ctrl-J がその時の第1候補になり Enter で確定、M023〜M026 の表の Edge の行（アドレスバーを含む、候補ウィンドウ・選び直し・文字種・取消・ヒント・単語登録の共有・SandS・sticky shift）が期待どおり。N11: TIP のファイル・レジストリの API は `register.rs` の DllRegisterServer／DllUnregisterServer だけで、打鍵の経路はパイプだけ、ネットワークの API も無い（SC5 の N9 と同じ確かめ）— N11 に反しない。
- **Reference**: windows-sekka/docs/manual-check.md:864-868, :972-986; windows-sekka/tip/src/register.rs:48-186
- **Finding**: none
- **Fix direction**: none

### SC10 — setup.exe で入れた環境で、AppContainer のストアアプリで M025 の成功基準 3 が同じ結果になる。 作者が手順書の記録欄に結果を残す。

- **Verdict**: met
- **Surface**: AppContainer のストアアプリ
- **Check**: Surface contract「AppContainer のストアアプリ」の Walkthrough 1〜2（行 `M027-SC10-1`・`M027-SC10-2`）の作者の記録を読み、judgment N12 を TIP のコードで判定した。
- **Observed**: SC10-1 合（サインインし直した直後に付箋で最初の打鍵から変換、HKLM の Run で起きたサーバにつながった）、SC10-2 合（M025 の表のストアアプリの行がすべて期待どおり、Process Explorer の `Integrity Level` が AppContainer、登録と学習をメモ帳・Notepad++ と共有）。N12: TIP の読み書きはパイプだけで、設定（`config.json`）と辞書を開くのはサーバだけ（TIP のファイル・レジストリの API は `register.rs` の登録だけ、M027 の TIP の差分はテストだけ）— N12 に反しない。
- **Reference**: windows-sekka/docs/manual-check.md:871-872, :972-986; windows-sekka/tip/src/register.rs:48-186
- **Finding**: none
- **Fix direction**: none
