# Final Review — sekka-fcitx5 M025（word-registration-everywhere）

Reviewed HEAD: 6908bdbf917359674e77ff1fc8f7ce787a75663c
Overall verdict: pass

<!-- 4つの surface は作者の Windows 11 / x64 の仮想環境でしか歩けない（PLAN.md Surface contract の注）。
     walkthrough は作者が行い、結果は T010 が手順書 windows-sekka/docs/manual-check.md の
     「M025 の確認の表」（363-382 行）・「M025 の IMM32 の確認の表」（426-432 行）・「### M025 の記録」
     （472-496 行）に書き写した（1回目 run 48404473586・2026-12-10、2回目 run 48564363146〔案A〕・
     2026-12-11、3回目 run 48785436791〔案B、head af18308〕・2026-12-11、ビルド 26200.10248、PR #28）。
     記録と出荷するコードの食い違いが無いことは final-gap-3（pass）、手順書どうしと出荷コードの整合は
     final-gap-4（pass）、登録 × CUAS の返すキーは final-gap-2（pass）、project Verify は final-gap-1
     （pass、ledger の 6908bdb の行、exit 0）。Windows の CI は run 48793659462（#84、9e45d01、
     9e45d01..6908bdb の製品コードの差は無く手順書だけ）でゲートのジョブがすべて success。
     held-out のテストは、この sidecar（Reviewed HEAD）で
     `cd windows-sekka && CARGO_TARGET_DIR=<scratch> nix develop <sidecar> --command cargo test --offline --locked --workspace -- e1_ e2_ e3_ e4_ e6_ e9_ e10_ e14_`
     を走らせ exit 0（出力 /tmp/claude-1000/s/222339128926/scratchpad/heldout.txt）。 -->

## Success criteria

### SC1 — 仮想環境のメモ帳で、辞書に無い読みを Ctrl-J で変換して Ctrl-R を押すと、読み（composition の中）・プロンプトと組み立て中の語（ポップアップ）が見分けられる形で出て、語を打って確定すると登録が終わり、同じ読みの Ctrl-J でその語が出る。登録の途中の Esc・Ctrl-G で登録が取り消されて元の表示に戻る。登録中にフォーカスを別のアプリへ移すと、何も登録・確定されずに登録が終わり、TIP が終えた composition の読みは消える（アプリが自分で composition を終えた場合に残るのは許す）。そのほかの結果は fcitx5-sekka の README の単語登録の手順と同じ。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。

- **Verdict**: met
- **Surface**: Win11 仮想環境のメモ帳
- **Check**: Surface contract「Win11 仮想環境のメモ帳」の Walkthrough 1〜4（行 M025-E1・M025-SC1-1〜SC1-4・M025-E2・M025-E3）を作者が仮想環境で歩いた記録（1回目、run 48404473586）を手順書で読み、記録欄（日付・ビルド番号・run・PR）を確かめた。held-out は sidecar で `cargo test --offline --locked --workspace -- e1_ e2_ e3_ e4_` を実行。N1 は `grep -rnE '\.(sort|sort_by|sort_by_key|sort_unstable\w*|dedup\w*|retain|reverse)\(' tip/src server/src protocol/src` と `grep -rn '登録' tip/src server/src protocol/src` と server/src/session.rs:145-180 の読み。
- **Observed**: 手順書の M025-E1（空の語でも composition に読み かんじ が残り、ポップアップ1行目に灰色の `登録 `、2行目にカーソル）・SC1-1（Ctrl-R で composition に いしび、ポップアップに語とカーソル、Enter で組み立てた語が確定・改行なし、次の `Ishibi` + Ctrl-J でその語が第1候補）・SC1-2（Esc）・SC1-3（Ctrl-G）で Ctrl-R の直前の表示に戻る・SC1-4・E2（入れ子）・E3（空の語の Enter・送り仮名付きの Ctrl-R）がすべて「合」。SC1-4 の備考: Alt+Tab で Edge へ移るとメモ帳が自分で composition を終えて読みが残ったが、登録はされず控えた候補のまま（SC1 の「アプリが自分で終えた場合に残るのは許す」に当たる、作者の裁定 2026-12-10 で合）。N3（criterion SC1）: 何も登録・確定されない（SC1-2〜SC1-4 の期待と合）。E5（criterion SC1）: SC1-4 の合。記録欄: 日付 2026-12-10、ビルド 26200.10248、run 48404473586、PR #28 issuecomment-7566249631。held-out: E1 は `registration.rs::e1_empty_word_keeps_the_reading_in_process ... ok` と `tip/tests/client.rs::e1_empty_word_keeps_the_reading_in_process ... ok`（Windows の CI run 48793659462 でも `pipe::e1_empty_word_keeps_the_reading_over_the_pipe ... ok`）。E2 は `e2_nested_registration_in_process ... ok`（CI で `pipe::e2_nested_registration_over_the_pipe ... ok`）。E3 は `e3_empty_enter_and_okurigana_in_process ... ok`（CI で `pipe::e3_empty_enter_and_okurigana_over_the_pipe ... ok`）。E4 は `cursor::tests::e4_word_cursor_around_and_inside_a_surrogate_pair`・`e4_word_cursor_at_the_end_and_in_an_empty_word`・`e4_word_cursor_in_kana_and_kanji` が ok。N1（judgment）: tip/server/protocol の src に候補・語の並べ替え・絞り込みのコードは無い（ヒットは replay.rs:166 の押されているキーの集合の retain と、Option の filter だけで候補に触れない）。`登録` の文字列は protocol/src/lib.rs:417,426 のテストの値だけで、サーバは読み・プロンプト・語・カーソルを `sekka_context_get_registration_reading`・`_get_registration_prompt`・`_get_preedit`・`_get_preedit_cursor_pos` の結果のまま `Registration` に詰める（session.rs:145-180）。libsekka の結果を改変していない。
- **Reference**: windows-sekka/docs/manual-check.md:363-369, 472-481; windows-sekka/server/tests/registration.rs; windows-sekka/tip/tests/client.rs; windows-sekka/tip/src/cursor.rs; windows-sekka/server/src/session.rs:145-180; /tmp/claude-1000/s/222339128926/scratchpad/heldout.txt; /tmp/claude-1000/s/222339128926/scratchpad/m025-w5-winlog.txt:984-994; .project/review/wave-2.cycle1.md; .project/review/wave-6.cycle1.md:25
- **Finding**: none
- **Fix direction**: none

### SC2 — メモ帳で登録した語と学習した候補の順が、続けて Edge・Notepad++ の 32 ビット版・選んだストアアプリで同じ読みの Ctrl-J に出る。逆に、ストアアプリと Notepad++ の 32 ビット版で登録した語がメモ帳に出る。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。

- **Verdict**: met
- **Surface**: Win11 仮想環境の Edge
- **Check**: Surface contract「Win11 仮想環境の Edge」の Walkthrough 1〜4（行 M025-SC2-1〜SC2-4）の作者の記録（1回目、run 48404473586）を手順書で読んだ。held-out E6 は sidecar で `cargo test ... -- e6_` と Windows の CI run 48793659462 のログ。N2・N4 は `grep -rnE 'std::fs|File::|OpenOptions|eprintln!|println!|log::|tracing|TcpStream|UdpSocket|reqwest|Reg(Open|Set|Create|Query|Get)|Win32::System::Registry|OutputDebugString' tip/src server/src protocol/src` と `grep -rn 'register::' tip/src`・`grep -rn 'env::var' tip/src`。
- **Observed**: M025-SC2-1（Edge で メモ帳で登録した語が第1候補、メモ帳で学習した `Kou` の候補がメモ帳と同じ並び）・SC2-2（Notepad++ 32 ビット版）・SC2-3（付箋）・SC2-4（付箋と Notepad++ で登録した語がメモ帳の第1候補）がすべて「合」。E7（criterion SC2）は SC2-1〜SC2-3 の並びの期待の合。記録欄は SC1 と同じ（2026-12-10・26200.10248・PR #28）。E6（held-out）: `e6_two_connections_share_in_process ... ok`（sidecar）、CI で `pipe::e6_two_connections_share_over_the_pipe ... ok`・`appcontainer_registration_and_learning_reach_outside ... ok`（`[PROBE] keys 1 ok`〜`steps ok`）・`appcontainer_sees_what_outside_registered_and_learned ... ok`（`test result: ok. 4 passed; 0 failed`）。N2（judgment）: TIP・サーバ・プロトコルの src に println!/eprintln!/log/ファイル/ネットワークの出力は無い。ヒットは server/src/main.rs:38 の非 Windows の起動時の固定文（語・読み・打鍵を含まない）と、server/src/owner.rs:337 のユーザー辞書（sled）のフォルダ作成（N2 が許すユーザー辞書への書き込み）と owner.rs:360-377 のテストだけ。N4（judgment）: TIP のレジストリ API は tip/src/register.rs だけで、呼ぶのは dll.rs:183,190 の DllRegisterServer/DllUnregisterServer（regsvr32 の登録時で、ストアアプリの中の打鍵では走らない、1b25f33 から差分なし）。TIP に std::fs は無く、環境変数は launch.rs:38 の `ProgramW6432`（N4 が除くもの）だけ。辞書の読み書きはすべてサーバ側。
- **Reference**: windows-sekka/docs/manual-check.md:370-373, 472-481; windows-sekka/server/tests/registration.rs; windows-sekka/server/tests/appcontainer.rs; /tmp/claude-1000/s/222339128926/scratchpad/m025-w5-winlog.txt:885-930, 989-994; windows-sekka/tip/src/register.rs; windows-sekka/tip/src/dll.rs:183-190; windows-sekka/tip/src/launch.rs:34-41; windows-sekka/server/src/owner.rs:334-338
- **Finding**: none
- **Fix direction**: none

### SC3 — Notepad++ の 32 ビット版と選んだストアアプリで、M023 の成功基準 3 の打鍵表がメモ帳と同じ結果になり、Test 段 TRUE・本番段 FALSE のキー（素通しのキー）も Notepad++ に届く。サーバが動いていない状態で Notepad++ の 32 ビット版で最初に打つと、x86 の TIP が 64 ビットのサーバを起こして変換できる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。

- **Verdict**: met
- **Surface**: Notepad++ の 32 ビット版
- **Check**: Surface contract「Notepad++ の 32 ビット版」の Walkthrough 1〜5（行 M025-SC3-1〜SC3-3・M025-E9、M025-IMM-1〜IMM-7）の作者の記録（SC3-1・SC3-3・IMM-1〜7 は3回目 run 48785436791〔案B、af18308〕、SC3-2・E9 は1回目 run 48404473586）を手順書で読み、final-gap-3 で記録の後の製品の変更（T011 のみ）が記録の経路を変えないことを確かめた。held-out E9 は sidecar で `cargo test ... -- e9_`。N6 は windows-sekka/tip/src/start_policy.rs:49-79 と launch.rs:34-41,157-180 の読み。
- **Observed**: M025-SC3-1: 1回目否（改行が入らない）→ INTENT C3 → 2回目（案A）否（改行が語の前）→ 3回目（案B）「合」（Notepad++ で M023 の打鍵表がメモ帳と同じ、Enter で確定の後に改行1つ）。SC3-2（付箋で同じ打鍵表）「合」。SC3-3（プリエディットがある Tab、無い状態の Ctrl-S・Alt-F が届く。E8 criterion SC3）1回目・3回目とも「合」。IMM-1〜IMM-7 は3回目ですべて「合」（診断アプリで押下 `VK_PROCESSKEY`、確定の結果の後に返した元のキーの down・up が1組、メモ帳・Edge・付箋は変わらない）。M025-E9「合」（サーバを止めて Notepad++ で打つと英字が入り知らせが1回、x86 の TIP が 64 ビットの `sekka-server.exe` を起こし、続く Ctrl-J で変換）。記録欄: 3回目の日付 2026-12-11・ビルド 26200.10248・run 48785436791、「11行すべて 合」。E9（held-out）: `start_policy::tests::e9_a_64_bit_tip_starts_the_server_next_to_its_dll`・`e9_a_32_bit_tip_starts_the_server_in_program_w6432`・`e9_a_32_bit_tip_without_program_w6432_starts_nothing`・`e9_a_32_bit_tip_with_a_relative_or_unc_value_starts_nothing` が ok。N6（judgment）: x86 の TIP の起こす exe は `server_exe_path` が `ProgramW6432` の値がドライブ付きの絶対パス（`X:\`）のときだけ `<値>\Sekka\sekka-server.exe` を作り、欠け・空・相対・UNC では何も起こさない。PATH の検索や作業フォルダ・`%ProgramFiles%` は使わず、`CreateProcessW` にはこの絶対パスを application 名として渡す（launch.rs:173-174）。
- **Reference**: windows-sekka/docs/manual-check.md:374-377, 426-432, 484-496; windows-sekka/tip/src/start_policy.rs:49-79, 164-215; windows-sekka/tip/src/launch.rs:34-41, 157-180; /tmp/claude-1000/s/222339128926/scratchpad/heldout.txt; /home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-2.md; /home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-3.md
- **Finding**: none
- **Fix direction**: none

### SC4 — 手順書の手順でサーバをログオン時に起動するよう登録した環境で、辞書サーバを止めて起こし直した後と、サインインし直した後に、登録した語と学習した候補の順が残っている（確定から1秒以上待ってから止める）。サインインし直した後、ログオン時の起動（Run）でサーバが起きていれば、最初にストアアプリで打っても最初の打鍵から変換でき、知らせは出ない。Run の起動の遅延の間（サーバが起きる前）に打った打鍵は、英字のまま入り知らせが1回出る（黙って失敗しない、M023 の SC6 と同じ）。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。

- **Verdict**: met
- **Surface**: AppContainer のストアアプリ
- **Check**: Surface contract「AppContainer のストアアプリ」の Walkthrough 2〜4（行 M025-SC4-1〜SC4-3）の作者の記録（SC4-1・SC4-3 は1回目、SC4-2 は3回目 run 48785436791）を手順書で読み、記録欄の HKCU の Run の登録（`Get-ItemProperty` の出力）を確かめた。held-out E10 は sidecar で `cargo test ... -- e10_`。N7 は `grep -nE 'HKLM|HKEY_LOCAL|schtasks|Register-ScheduledTask|New-Service|sc\.exe|タスクスケジューラ' windows-sekka/docs/manual-check.md` と準備 7（147-184 行）の読み。
- **Observed**: M025-SC4-1（確定から1秒以上待ってサーバを終了、起こし直した後に登録した語・学習した順が残る）「合」。M025-SC4-2: 1回目否（サインイン直後の Run の遅延の間に打って知らせ）→ INTENT C2 で期待を直し → 3回目「合」（Run でサーバが起きた後に付箋で最初の打鍵から変換、知らせなし。遅延の間の打鍵は英字のまま入り知らせ1回、E11 criterion SC4）。SC4-3（サインインし直した後も登録した語と学習した順が残る）「合」。記録欄: HKCU の Run に `"C:\Program Files\Sekka\sekka-server.exe"`、日付・ビルド番号・run・PR #28。E10（held-out）: `e10_registration_and_learning_survive_a_restart ... ok`（sidecar、CI run 48793659462 でも ok）。N7（judgment）: 手順書のログオン時の起動は `Set-ItemProperty`/`Get-ItemProperty`/`Remove-ItemProperty` で `HKCU:\Software\Microsoft\Windows\CurrentVersion\Run` の値1つだけ（151-170 行）、173 行に「管理者の権限・HKLM・サービス・タスクスケジューラは使わない」、HKLM の Run は M027 のインストーラ（183 行）。HKLM のヒット 116 行は regsvr32 の COM 登録の説明で、ログオン時の起動の手順ではない。
- **Reference**: windows-sekka/docs/manual-check.md:147-184, 378-380, 481; windows-sekka/server/tests/registration.rs; /tmp/claude-1000/s/222339128926/scratchpad/heldout.txt; /tmp/claude-1000/s/222339128926/scratchpad/m025-w5-winlog.txt:986; .project/intent/INTENT.md（Corrections C2）
- **Finding**: none
- **Fix direction**: none

### SC5 — 選んだストアアプリの名前と、それが AppContainer で LPAC でないこと（Process Explorer の Integrity 列が AppContainer で、そのアプリで Sekka の変換ができること。サーバのパイプは AppContainer に ALL APPLICATION PACKAGES〔AC〕だけを許すので、LPAC のアプリはつながれない）、Notepad++ 8.9.9.1 の 32-bit x86 版が32ビットで動いていること（タスクマネージャ）が、手順書と milestone の記録（PR のコメント）に残っている。

- **Verdict**: met
- **Surface**: AppContainer のストアアプリ
- **Check**: Surface contract「AppContainer のストアアプリ」の Walkthrough 1（行 M025-SC5-1・SC5-2）の作者の記録を手順書の表と記録欄で読んだ。
- **Observed**: M025-SC5-1「合」（1回目・3回目）: 付箋 `Microsoft.Notes.exe`、Process Explorer の `Integrity Level` 列が AppContainer、付箋で変換できた（パイプは AC だけを許すので LPAC でない、INTENT C4 の確かめ方）。M025-SC5-2「合」: Notepad++ 8.9.9.1 の 32-bit x86 版、タスク マネージャーで `notepad++.exe` が 32 ビット。記録欄（478-480 行）に両方と PR #28（1回目の記録の URL）がある。タグ付きの edge・prohibition は無い（E12・N8 は dismissed）。
- **Reference**: windows-sekka/docs/manual-check.md:381-382, 478-480, 482
- **Finding**: none
- **Fix direction**: none

### SC6 — Windows の CI のジョブ（x86 の TIP の i686 のビルド・clippy・C ランタイムの import の検査と、単語登録と2つのクライアント〔1つは AppContainer の中〕の間の登録と学習の共有の打鍵列を含むサーバの統合テスト）と、Linux の既存の CI のジョブが緑のまま。

- **Verdict**: met
- **Check**: Windows の CI run 48793659462（#84、9e45d01。`git diff --stat 9e45d01 6908bdb -- windows-sekka libsekka` は手順書だけ、final-gap-3）のログ /tmp/claude-1000/s/222339128926/scratchpad/m025-w5-winlog.txt を grep（i686・imports・e6_・e14_・appcontainer・FAILED）。project Verify は ledger の 6908bdb の行（final-gap-1）。sidecar で `cargo test ... -- e14_` と `git diff --quiet 1b25f33 HEAD -- libsekka fcitx5-sekka e2e`（N5）。
- **Observed**: run 48793659462 のゲートのジョブ（tools tests・nix・e2e・libsekka (Rust)・libsekka (Rust, Windows)・Commit Message Lint・windows-sekka (Rust, Windows)・fcitx5-sekka (C++)）がすべて success（final-gap-3）。失敗は `continue-on-error` の TSF test host spike だけで、以前の run でも同じ（ゲートでない）。ログ: `Clippy (x86 TIP)`（i686、-D warnings）・`Build the x86 TIP (release)`・`Check that the release binaries do not import the C runtime DLLs` が i686 の `sekka_tip.dll` の import を列挙し VCRUNTIME/api-ms-win-crt- が無い（E13 held-out: oleaut32・user32・kernel32・ole32・advapi32・gdi32・combase・ntdll・api-ms-win-core-synch のみ、ci.yml:225-273）。統合テスト: `pipe::e1_`・`pipe::e2_`・`pipe::e3_`・`pipe::e6_two_connections_share_over_the_pipe`・`appcontainer_registration_and_learning_reach_outside`・`appcontainer_sees_what_outside_registered_and_learned` が ok、FAILED 0件。E14（held-out）: `e14_previous_version_is_refused_in_process ... ok`（sidecar と CI）、CI で `pipe::e14_previous_version_is_refused_over_the_pipe ... ok`、TIP の側 `e14_version_error_passes_keys_and_tells_once ... ok`（sidecar）。Linux: project Verify（libsekka・windows-sekka の Linux のテストと clippy、fcitx5-sekka、E2E）が 6908bdb で exit 0（ledger `result: pass`, 2026-12-11T14:09:32Z）。N5（judgment）: `git diff --quiet 1b25f33 HEAD -- libsekka fcitx5-sekka e2e` が exit 0 で、libsekka の登録の状態機械・ユーザー辞書の保存方式に変更は無い。
- **Reference**: /tmp/claude-1000/s/222339128926/scratchpad/m025-w5-winlog.txt:427-462, 629-765, 885-994; .github/workflows/ci.yml:180-291; /home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl（commit 6908bdbf917359674e77ff1fc8f7ce787a75663c）; /home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-1.md; /home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-3.md; windows-sekka/server/tests/candidates.rs; windows-sekka/tip/tests/client.rs
- **Finding**: none
- **Fix direction**: none
