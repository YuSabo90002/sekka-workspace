# Review — wave 2, cycle 1

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 2

<!-- 計画だけの build recovery（案B、利用者の裁定 2026-12-11）の後の再レビュー。review の HEAD は 8095b564dafa9b7287ca26c57bcfa56f771a157d。PLAN.md の Intent coverage と Surface contract が変わった（T008・T009・T010 を足し、Notepad++ の surface を T007 から T009 へ移し、旧 T008〔記録の書き写し〕を T010 に改めた）ので、先の pass の review（.project/plan/build-recovery-683807714e116607830122fd31efc2491ac80416/review/wave-2.cycle1.md、review base 10a3df7）が規則により無効になった。今の PLAN で判定し直した。
     確かめた不変: `git diff --quiet 10a3df7 HEAD -- .project/tasks/T003-tip-registration-display.md .project/tasks/T004-manual-check-m025-publishing.md` が exit 0（task の契約は同じ）。PLAN の Wave 2 の節の文は同じで、今の PLAN の持ち分は T003 が SC1/AC1、T004 が SC1/AC1・SC2/AC2・SC3/AC3・SC4/AC4・SC5/AC5、Surface contract のメモ帳と Edge の block は T004（Notepad++ は T009、ストアアプリは T007）。10a3df7..HEAD の製品の差分は wave 3 の T005（0081ba2）・T006（79cb9d5）・T007（39d8be8）だけで、39d8be8..HEAD は `.project/` だけ（`git diff --name-only 39d8be8 HEAD` に `.project/` 以外は無い）。 -->

## T003 — TIP が単語登録中に composition へ読みを書き（語が空でも終えない）、自前のポップアップにプロンプト・組み立て中の語とカーソル・候補を出して UI 要素を届け出、登録中のフォーカスの移動では TIP が終える composition の読みを消す: pass

検査方式: immutable patch（review sidecar、HEAD 8095b56）。landing e59c1ef65570a17d301ed199793106d2c3c940ee の親は `git rev-parse e59c1ef^` で be4de1137783976a13627488ffc19691e3add26b、task file の `base` と一致。`git show --name-status e59c1ef` の変更は `windows-sekka/tip/src/{client,cursor,lib}.rs`・`tip/src/tsf/{candidate_ui,mod,popup}.rs`・新しい `tip/src/tsf/registration_ui.rs`・`tip/tests/client.rs` と task file だけで、どれも `files` の中（`guide_ui.rs`・`edit.rs` は変更なし）。Verify の証拠は orchestrator の isolated Verify: `.project/build/verify-ledger.jsonl` の `commit e59c1ef…`・`base be4de11…`・`result: pass`・`exit_code: 0`、evidence の dispatch 記録 `T003/manual-2026-12-09T205635+0000/verify.json` も `exit_code 0`（stdout の末尾は `test result: ok`）。Windows の証拠は draft PR #28（head `wip/m025-ci`）の run 48404473586（headSha 2726bcf、`git merge-base --is-ancestor` で T003・T004 の landing を含む）conclusion success、job "windows-sekka (Rust, Windows)" 148662813507 = success。そのログ（`gh run view --log --job 148662813507`、scratchpad に保存）に `test result: FAILED` は0件。

- ✅ T003/AC1 — `git show e59c1ef:windows-sekka/tip/src/client.rs` の `apply`（437〜449行）は `output.registration` が `Some` のとき composition に `registration.reading`・cursor をその末尾（UTF-16）・`PreeditState::Input` を書き、`registering` を立てる。読みは空でないので「preedit が空なら EndComposition」の道に入らない（E1）。`tsf/mod.rs` の `present`（245行〜）は `present_registration` を最優先し、候補があれば `candidate_ui.rs` の `ITfCandidateListUIElement`、無ければ新しい `registration_ui.rs` の `ITfToolTipUIElement` で届け出る。`finish_composition`（221〜228行）は `is_registering()` のとき `Op::Write(Edit::default())` で読みを消してから終え、そうでなければ従来の `Op::End`。`Client::reset`（297行）は commit を捨てる。CI のログで `registration_commits_clicks_and_cancels_in_process`／`_over_the_pipe`、`registration_reset_registers_and_commits_nothing_in_process`／`_over_the_pipe`、`e1_empty_word_keeps_the_reading_in_process`／`_over_the_pipe` が `... ok`（E1 held-out の TIP の分）。
- ✅ T003/AC2 — E4（held-out、`tip/src/cursor.rs::e4_`）: CI のログで `e4_word_cursor_around_and_inside_a_surrogate_pair`・`e4_word_cursor_at_the_end_and_in_an_empty_word`・`e4_word_cursor_in_kana_and_kanji` が `... ok`。`client.rs:100-104` の `RegistrationView::from_server` が `utf8_to_utf16(&registration.word, registration.cursor)` で換える。isolated Verify は `e4_` が2本以上と M023 の `e3_` が残ることを確かめて exit 0。
- ✅ T003/AC3 — landing の木で `git grep` した: `tip/src` に `println!|eprintln!|print!|dbg!|std::fs|OutputDebugString|TcpStream|UdpSocket` は0件（N2）、レジストリ API を含むファイルは `tip/src/register.rs` だけ（N4）、`client.rs`・`popup.rs`・`candidate_ui.rs`・`registration_ui.rs` に `.sort*`・`.retain`・`.dedup`・`.reverse` は無く、唯一の `.filter(` は `candidate_ui.rs:185` の `Option` の扱いで候補を絞らない（N1）。`registration_ui.rs:205-211` の `GetString` はプロンプトと語をそのまま連結し文言を足さない。fmt・ホストと x86_64 の clippy・`cargo test --workspace` は isolated Verify（exit 0）が通した。
- ✅ T003/IF1 — TIP は `sekka_protocol::{Registration, Output.registration, PROTOCOL_VERSION}` を契約どおりに使う（reading → composition、prompt・word → popup、cursor → `utf8_to_utf16`）。版 3 以外の拒否の TIP の側は CI のログの `e14_version_error_passes_keys_and_tells_once ... ok`。

Warnings (non-blocking):
- 後の変更との衝突は無い: wave 3 の T005 の land（0081ba2）で T003 の Verify が回帰として走り（dispatch 記録 `T005/manual-2026-12-10T140409+0000/verify.json` の regressions `[T003] exit_code 0`）、wave 3 の後の run 48564363146（headSha d3b5f24、success）の job 149214964524 でも上の `registration_`・`registration_reset_`・`e1_`・`e4_word_` のテストが `... ok`、`test result: FAILED` は0件。T008（wave 4、pending）は T003 の files を触るが、PLAN の Dependency notes のとおり T003 の Verify がその land にも走る。
- `M025-SC3-1` の否（Notepad++ の 32 ビット版の Enter の改行）は T003 の diff の外の M023 のキーの経路に因る（`git show e59c1ef -- windows-sekka/tip/src/client.rs windows-sekka/tip/src/tsf/mod.rs` の追加・削除の行に `test_key`・`OnTestKeyDown`・`OnKeyDown`・`CommitThenForward` は0件）。今の PLAN で直しは T008/AC1（案B、wave 4）の持ち分。
- `fall_back`（登録中にサーバに届かなくなったとき）は見えている読みを確定する（`client.rs:388-390` の doc、M023 SC6）。フォーカスの移動・取消ではないので N3・SC1 に当たらないと判断した。
- task の AC1 の文の「作者の手確認 T004・T005 が証拠」の T005 は、今の PLAN では IMM32 の task（記録の書き写しは T010）。task の契約の文の古さで、判定には影響しない。

Contract violations (blocking):
- none

## T004 — 手順書に x86 の TIP の置き方と 32 ビットの regsvr32・HKCU の Run への登録・ストアアプリの選び方と記録の欄・M025 の確認の表（単語登録・共有・32 ビット・ストアアプリ・永続）を足し、PUBLISHING.md の版上げの注に windows-sekka/Cargo.lock を足す: pass

検査方式: immutable patch（review sidecar、HEAD 8095b56）。landing 75a837df68e29e0f4dc31a467105e86a123b1d94 の親は `git rev-parse 75a837d^` で 26de362057a211c5d122a93c57747d8f59c6750e、task file の `base` と一致。`git show --name-status 75a837d` の変更は `PUBLISHING.md`・`windows-sekka/docs/manual-check.md` と task file だけ。判定は landing の時点の手順書（`git show 75a837d:windows-sekka/docs/manual-check.md`）で行った。Verify の証拠は orchestrator の isolated Verify: ledger の `commit 75a837d…`・`base 26de362…`・`result: pass`・`exit_code: 0`、dispatch 記録 `T004/manual-2026-12-09T210128+0000/verify.json` の stdout `ok`。

- ✅ T004/AC1 — landing の手順書に「## M025 の確認の表」（261行）があり、表の前に学習の注と「その時の第1候補」の書き方がある。`M025-E1`（300行: Ctrl-R の直後も composition に かんじ、ポップアップの1行目に灰色の `登録 `、2行目は空でカーソル）・`M025-SC1-1`〜`-4`（301〜304行）・`M025-E2`（305行: 入れ子でプロンプト `せき 登録 `）・`M025-E3`（306行: 空の Enter は何もしない、`OkonaU` の Ctrl-R）が、T003 の `registration_`・`e1_` と T002 の `registration.rs` が確かめた値（プロンプトは libsekka の実の値）と合う。SC1-4 にはアプリが自分で終えた場合に読みが残るのを許す注がある。
- ✅ T004/AC2 — `M025-SC2-1`〜`-4`（307〜310行）が、メモ帳で登録・学習した語と順が Edge・Notepad++ の 32 ビット版・選んだストアアプリに出ること、ストアアプリと Notepad++ で登録した語がメモ帳に出ることの期待を書く（Edge の surface の walkthrough の行）。
- ✅ T004/AC3 — 準備 2・4・5（27・70・91行）に artifact `windows-sekka-x86`・`C:\Program Files (x86)\Sekka\`・`%SystemRoot%\SysWOW64\regsvr32.exe` の登録と `/u`・`%ProgramW6432%\Sekka\sekka-server.exe` の起こしがあり、`M025-SC3-1`〜`-3`・`M025-E9` の行がある（Verify の字面の確かめと、`Program Files (x86)\Sekka\sekka-server.exe` が無いことの否定の grep が exit 0）。AC3 は「行が期待を書く」ことで、手順書は書いている。
- ✅ T004/AC4 — 準備 7（136行「ログオン時の起動（HKCU の Run）」）に HKCU の Run への登録・確かめ・外し方があり、HKLM・サービス・タスクスケジューラ・管理者の権限を使わない（N7、Verify の否定の grep が exit 0）。`M025-SC4-1`〜`-3` の行と約 500ms の注がある。
- ✅ T004/AC5 — 準備 8（164行）にストアアプリの選び方（付箋 → フィードバック Hub → Microsoft Store、Process Explorer の Integrity 列 `AppContainer`、LPAC でない）と Notepad++ 8.9.9.1 の 32-bit x86 版の確かめ方（タスク マネージャー）があり、`M025-SC5-1`・`-2` の行と「### M025 の記録」（359行、日付・Windows のビルド番号・CI の run の URL・ストアアプリと Integrity・Notepad++ の項目）がある。M023・M024 の節と前提の記録が 1b25f33 のままであることは Verify の節ごとの比較が exit 0。
- ✅ T004/AC6 — `PUBLISHING.md` の `python3 tools/bump_version.py libsekka` の直前の注の行が `windows-sekka/Cargo.lock` を書き、`tools/bump_version.py` の docstring と一致する（Verify の該当の確かめが exit 0）。75a837d..HEAD で `PUBLISHING.md` は変わっていない（`git diff --stat` が空）。
- ✅ T004/IF1, T004/IF2, T004/IF3, T004/IF4, T004/IF5 — artifact `windows-sekka-x64`・`windows-sekka-x86`、x86 の TIP の置き場所と SysWOW64 の regsvr32、同じ CLSID・プロファイル、x86 の TIP が `%ProgramW6432%\Sekka\sekka-server.exe` を起こし x64 の TIP は自分と同じフォルダの exe を起こすことを T001 の契約どおりに書く。run 48404473586 の job 148662813507 で「Build the x86 TIP (release)」と「Check that the release binaries do not import the C runtime DLLs」のステップが走り job は success。
- ✅ T004/IF6 — `## M025 の確認の表` の列 `| id | 手順 | 期待 | 合否 | 備考 |`・ちょうど20行（landing と HEAD の両方で節の中の `| M025-` の行を数えて20）・合否と備考は空、`### M025 の記録` は空の `- 項目:` の行、節の順は Verify の awk が確かめた。

Warnings (non-blocking):
- 後の変更との衝突は無い: wave 3 の T007（39d8be8）が `windows-sekka/docs/manual-check.md` を直した（PowerShell の書き方、LPAC の見分け方〔C4〕、`M025-SC4-2` の期待〔C2〕、「## M025 の IMM32 の確認の表」）。その land で T004 の Verify が回帰として走り（dispatch 記録 `T007/manual-2026-12-10T140650+0000/verify.json` の regressions `[T004] exit_code 0`、stdout `ok`）、39d8be8..HEAD に製品の変更は無い。これらの直しは INTENT の C2・C4 で今の PLAN の T007 の持ち分で、T004 の AC の文とは衝突しない。
- IF6 の文の「T005 が埋める」と AC1 の記録の書き写しの担い手は、今の PLAN では T010（wave 5）。task の契約の文の古さで、判定には影響しない。

Contract violations (blocking):
- none

## Intent coverage

<!-- SC1〜SC5 は作者の仮想環境の手確認が最終の証拠で、その記録（1回目・2回目・3回目）を手順書の記録欄に書き写すのは今の PLAN で T010（wave 5、未着手）。wave 2 では、wave 2 の task の持ち分（TIP の表示のコードと CI のテスト、手順書の行と準備）と、作者の1回目の記録（PR #28 issuecomment-7566249631）までを判定した。記録が手順書に揃っていないことはこの wave の fail にしない。 -->

### SC1 — 仮想環境のメモ帳で、辞書に無い読みを Ctrl-J で変換して Ctrl-R を押すと、読み（composition の中）・プロンプトと組み立て中の語（ポップアップ）が見分けられる形で出て、語を打って確定すると登録が終わり、同じ読みの Ctrl-J でその語が出る。登録の途中の Esc・Ctrl-G で登録が取り消されて元の表示に戻る。登録中にフォーカスを別のアプリへ移すと、何も登録・確定されずに登録が終わり、TIP が終えた composition の読みは消える（アプリが自分で composition を終えた場合に残るのは許す）。そのほかの結果は fcitx5-sekka の README の単語登録の手順と同じ。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。: pass
- ✅ wave 2 の持ち分（T003/AC1・AC2、T004/AC1）: TIP は composition に読み、ポップアップにプロンプト・語とカーソル・候補を出し、Enter・Esc・Ctrl-G・フォーカスの移動を契約どおりに写す（T003 の diff、run 48404473586 の job 148662813507 で `registration_commits_clicks_and_cancels_*`・`registration_reset_registers_and_commits_nothing_*` が ok）。E1（held-out）: `tip/tests/client.rs::e1_`（`e1_empty_word_keeps_the_reading_in_process`・`_over_the_pipe`）が CI で ok、サーバの分は wave 1 の `registration.rs::e1_`。E4（held-out）: `tip/src/cursor.rs::e4_` の3本が CI で ok。E2・E3（held-out）はサーバの統合テストで wave 1（T002）の持ち分、手順書の行 `M025-E2`・`M025-E3` は T004 が書いた。E5・N3（criterion SC1）: `finish_composition` が登録中は読みを消してから終え、`Client::reset` が commit を捨てる。N1（judgment）: `tip/src` に候補の並べ替え・絞り込み・文言の追加のコードは無い（landing の木の `git grep`、`GetString` はプロンプトと語の連結だけ）。メモ帳の surface（今の PLAN でも T004 の block）の walkthrough の行 `M025-E1`・`M025-SC1-1`〜`-4`・`M025-E2`・`M025-E3` は、作者の1回目の手確認（PR #28 issuecomment-7566249631、2026-12-09T21:22:38Z、日付 2026-12-10、Windows 26200.10248、run 48404473586 の artifact）ですべて 合（`M025-SC1-4` は「Alt+Tab でメモ帳が自分で composition を終え読みが残った、何も登録されない」の注つきで、SC1 が許す形）。手順書の記録欄への書き写しは T010（wave 5）の持ち分で、まだ済んでいない。

### SC2 — メモ帳で登録した語と学習した候補の順が、続けて Edge・Notepad++ の 32 ビット版・選んだストアアプリで同じ読みの Ctrl-J に出る。逆に、ストアアプリと Notepad++ の 32 ビット版で登録した語がメモ帳に出る。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。: pass
- ✅ wave 2 の持ち分（T004/AC2）: 行 `M025-SC2-1`〜`-4` が両方向の共有と学習の順の期待を書く（Edge の surface、今の PLAN でも T004 の block）。作者の1回目の手確認で4行とも 合。E6（held-out）は wave 1（T002）で、CI のログに `registration_and_learning_reach_outside ... ok`。E7（criterion SC2）は行 `M025-SC2-1` の「並びがメモ帳と同じ」で書く。N2（judgment）: T003 の TIP にログ・ファイル・ネットワークの出力は無い（`git grep` 0件）。N4（judgment）: T003 はレジストリ・ファイルの読み書きを足していない（レジストリ API は `register.rs` だけ）。手順書への書き写しは T010 の持ち分で、まだ済んでいない。

### SC3 — Notepad++ の 32 ビット版と選んだストアアプリで、M023 の成功基準 3 の打鍵表がメモ帳と同じ結果になり、Test 段 TRUE・本番段 FALSE のキー（素通しのキー）も Notepad++ に届く。サーバが動いていない状態で Notepad++ の 32 ビット版で最初に打つと、x86 の TIP が 64 ビットのサーバを起こして変換できる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。: pass
- ✅ wave 2 の持ち分（T004/AC3）: 準備に x86 の TIP の取り方・置き場所・SysWOW64 の regsvr32・`%ProgramW6432%` の起こしがあり、行 `M025-SC3-1`〜`-3`（E8 の素通しのキーを含む）と `M025-E9` がある。x86 の TIP の i686 のビルドと C ランタイムの import の検査は run 48404473586 の job 148662813507 で通った。作者の1回目の手確認で `M025-SC3-2`・`-3`（Tab・Ctrl-S・Alt-F が届く）・`M025-E9`（x86 の TIP が 64 ビットのサーバを起こした）は 合。`M025-SC3-1` の否（Notepad++ で Enter の改行）は T003・T004 の diff の外の M023 のキーの経路に因り、2回目（案A、T005）でも否で、今の PLAN では直しが T008/AC1（案B、wave 4）、Notepad++ の surface と IMM32 の確認の表は T009/AC1、記録は T010/AC1 の持ち分。この SC は Notepad++ の分を含めて wave 4・5 と final で判定し直される（作者の3回目の確認はまだ）。

### SC4 — 手順書の手順でサーバをログオン時に起動するよう登録した環境で、辞書サーバを止めて起こし直した後と、サインインし直した後に、登録した語と学習した候補の順が残っている（確定から1秒以上待ってから止める）。サインインし直した後、ログオン時の起動（Run）でサーバが起きていれば、最初にストアアプリで打っても最初の打鍵から変換でき、知らせは出ない。Run の起動の遅延の間（サーバが起きる前）に打った打鍵は、英字のまま入り知らせが1回出る（黙って失敗しない、M023 の SC6 と同じ）。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。: pass
- ✅ wave 2 の持ち分（T004/AC4）: 準備 7 の HKCU の Run の登録・確かめ・外し方と、行 `M025-SC4-1`〜`-3`、約 500ms の注がある。N7（judgment）: ログオン時の起動は HKCU の Run の値1つだけで、HKLM・サービス・タスクスケジューラ・管理者の権限を使わない（手順書の本文と Verify の否定の grep が exit 0）。E10（held-out）は wave 1（CI のログに `registration_and_learning_survive_a_restart ... ok`）。作者の1回目の手確認で `M025-SC4-1`・`-3` は 合。`M025-SC4-2` は T004 の古い期待に対して 否だったが、観測（サインインの直後は Run の遅延でサーバが未起動で知らせが出た、待てば出ない）は C2 の後のこの SC の文と E11（criterion SC4）に合う。期待の直しは T007/AC2（39d8be8 で land 済み、ストアアプリの surface も T007）、再確認と記録は作者の3回目の確認と T010 の持ち分で、まだ済んでいない。

### SC5 — 選んだストアアプリの名前と、それが AppContainer で LPAC でないこと（Process Explorer の Integrity 列が AppContainer で、そのアプリで Sekka の変換ができること。サーバのパイプは AppContainer に ALL APPLICATION PACKAGES〔AC〕だけを許すので、LPAC のアプリはつながれない）、Notepad++ 8.9.9.1 の 32-bit x86 版が32ビットで動いていること（タスクマネージャ）が、手順書と milestone の記録（PR のコメント）に残っている。: pass
- ✅ wave 2 の持ち分（T004/AC5）: 準備 8 にストアアプリの選び方と Notepad++ 8.9.9.1 の 32-bit x86 版の確かめ方があり、行 `M025-SC5-1`・`-2` と「### M025 の記録」の欄がある。PR #28 のコメント（issuecomment-7566249631）に、付箋 `Microsoft.Notes.exe`・Integrity 列 AppContainer・変換できたこと（`M025-SC5-1` 合）と Notepad++ の 32 ビット（`-2` 合）が残っていて、C4 の後の確かめ方に合う。T004 の Security のタブの見分け方（C4 で誤り）は T007/AC3 が直した（39d8be8、T004 の Verify は回帰で exit 0）。手順書の記録欄への書き写しは T010/AC2 の持ち分で、まだ済んでいない。E12・N8 は dismissed。

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye:
  - SC1〜SC5 の wave 2 の pass は wave 2 の task の持ち分（TIP の表示のコードと CI のテスト、手順書の行と準備）と作者の1回目の記録までの判定。手順書の記録欄への書き写しは T010（wave 5）、`M025-SC3-1`（Notepad++ の Enter）と IMM32 の表は T008・T009（wave 4）と作者の3回目の確認が要り、final の前に揃える（LESSONS 023・024）。
  - T003 の AC1・T004 の IF6 の文は記録の担い手を T005 と書いているが、今の PLAN では T010。task の契約の文の古さで判定に影響しない。
  - 確かめた範囲: 10a3df7..HEAD で T003・T004 の task file は同じ。run 48404473586（head 2726bcf）と 48564363146（head d3b5f24）はどちらも conclusion success で、windows-sekka の job（148662813507・149214964524）は success、`test result: FAILED` は0件。"windows-sekka TSF test host (spike, not a gate)" の failure はゲートでない。
