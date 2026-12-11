# Review — wave 2, cycle 1

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 2

<!-- build recovery の後の再レビュー（review base 10a3df7f92a9e382350640eeb512583ab1e628b5）。INTENT の C2〜C5（SC4・E11 の書き直し、SC5 の LPAC の確かめ方の書き直し、C3 の IMM32 の Enter の直しを wave 3 に足す）で、先の wave 2 の pass の review（.project/plan/build-recovery-90769f17944579345c52dca5cd3c480fefb8051f/review/wave-2.cycle1.md、review base 2726bcf）が規則により無効になったので、今の INTENT と PLAN で判定し直した。
     2726bcf..10a3df7 の差分は .project/ だけ（`git diff --quiet 2726bcf 10a3df7 -- windows-sekka libsekka fcitx5-sekka e2e PUBLISHING.md .github tools` が exit 0）で、T003・T004 の task file も変わっていない（同じく exit 0）。製品・task の契約・landing・Verify の記録は先の review のときと同じなので、先の review の確かめた証拠のうち、今の INTENT・PLAN でも成り立つものを使い直し、変わった点（SC4・SC5 の文、Surface contract の Notepad++ とストアアプリの block の T007 への移し替え、手確認の1回目の記録）だけを確かめ直した。 -->

## T003 — TIP が単語登録中に composition へ読みを書き（語が空でも終えない）、自前のポップアップにプロンプト・組み立て中の語とカーソル・候補を出して UI 要素を届け出、登録中のフォーカスの移動では TIP が終える composition の読みを消す: pass

検査方式: immutable patch（review sidecar、review base 10a3df7）。landing e59c1ef65570a17d301ed199793106d2c3c940ee の親は記録された base be4de1137783976a13627488ffc19691e3add26b と一致（`git rev-parse e59c1ef^` を今回も実行）。10a3df7 の windows-sekka は 2726bcf と同一（上の注）で、先の review が `git show --stat --patch e59c1ef` で確かめた変更のパス（`windows-sekka/tip/src/{client,cursor,lib}.rs`・`tip/src/tsf/{mod,popup,candidate_ui,registration_ui}.rs`・`tip/tests/client.rs` と task file、どれも `files` の中）と task file の変更（frontmatter の `status`・`agent`・`base` と Log の追記だけ）はそのまま。Verify の証拠は orchestrator の isolated Verify（`.project/build/verify-ledger.jsonl` の `commit e59c1ef…`・`result: pass`・`exit_code: 0` を今回も確かめた）。Windows の証拠は draft PR #28 の run 48404473586（`gh run view` を今回も実行: headSha 2726bcfd1c006e442b3e38e073f40a7b5aabc3ce、conclusion success）、job "windows-sekka (Rust, Windows)" 148662813507 = success。保存したログ `/tmp/claude-1000/s/222339128926/scratchpad/m025-w2-winlog.txt` に `test result: FAILED` は無く、`registration_commits_clicks_and_cancels_in_process`・`e1_empty_word_keeps_the_reading_over_the_pipe`・`e4_word_cursor_around_and_inside_a_surrogate_pair` の `... ok` がある（今回 grep した）。

- ✅ T003/AC1 — 先の review の確かめのまま成り立つ: `client.rs` の `apply` は `output.registration` が `Some` のとき composition に `registration.reading`・cursor をその末尾（UTF-16）・state `Input` を書き、読みは空でないので `edit.rs` の「preedit が空なら EndComposition」の道に入らない（E1）。`tsf/mod.rs` の `present` は登録を最優先し、候補があれば `candidate_ui.rs` の `ITfCandidateListUIElement`、無ければ `registration_ui.rs` の `ITfToolTipUIElement` を届け、popup が `Content::Registration` でプロンプトの行・カーソルつきの語の行・候補を描く。`finish_composition` は登録中なら composition のテキストを空にしてから `EndComposition`、`Client::reset` はサーバの `commit` を捨てる。CI の run 48404473586 で `registration_commits_clicks_and_cancels_*`・`registration_reset_registers_and_commits_nothing_*`・`e1_empty_word_keeps_the_reading_*`（プロセス内とパイプ）が ok。加えて、作者の1回目の手確認（PR #28 issuecomment-7566249631、2026-12-09T21:22:38Z、Windows 26200.10248、run 48404473586 の artifact）で、この AC の見た目の行 `M025-E1`・`M025-SC1-1`〜`-4`・`M025-E2`・`M025-E3` がすべて 合（SC1-4 は「Alt+Tab でメモ帳が自分で composition を終え、読み いしか が残った、何も登録されない」の注つきで 合。SC1 の「アプリが自分で composition を終えた場合に残るのは許す」に当たる）。
- ✅ T003/AC2 — E4（held-out、`tip/src/cursor.rs::e4_`）の3本が CI で ok（`e4_word_cursor_around_and_inside_a_surrogate_pair ... ok` を今回も確かめた）。`RegistrationView::from_server` が `utf8_to_utf16(&registration.word, registration.cursor)` で換える。M023 の `e3_` は不変。
- ✅ T003/AC3 — N1・N2・N4 の grep と diff の確かめ（先の review）のまま: TIP は候補・ラベル・プロンプト・語をサーバの値のまま写し、`tip/src` に並べ替え・絞り込みのコード、ログ・ファイル・ネットワークの出力は無く、レジストリ API は `register.rs` だけ。isolated Verify（fmt・ホストと x86_64 の clippy・`cargo test --workspace`・禁止の grep）が exit 0。
- ✅ T003/IF1 — TIP は `sekka_protocol::{Registration, Output.registration, PROTOCOL_VERSION}` を契約どおりに使う（reading → composition、prompt・word → popup、cursor → `utf8_to_utf16`）。版 3 以外の拒否の TIP の側は `e14_version_error_passes_keys_and_tells_once` が CI で ok。

Warnings (non-blocking):
- 作者の手確認の `M025-SC3-1` 否（Notepad++ の 32 ビット版で Enter が確定はするが改行が届かない）は、T003 の diff の外の M023 のキーの経路（`Client::test_key` の `CommitThenForward` で Test 段 TRUE・本番段 FALSE）に因る（`.project/plan/enter-imm32-investigation.md` の H1）。`git show e59c1ef -- windows-sekka/tip/src/client.rs windows-sekka/tip/src/tsf/mod.rs` に `test_key`・`OnTestKeyDown`・`OnKeyDown`・`CommitThenForward`・`forward` を含む追加・削除の行は無く、T003 はこの経路を変えていない。直しは今の PLAN で T005/AC1（wave 3、C3）の持ち分。
- `fall_back`（登録中にサーバに届かなくなったとき）は見えている読みを確定する（M023 SC6、doc に記載）。フォーカスの移動・取消ではないので N3・SC1 には当たらないと判断した（先の review と同じ）。
- 候補が無い登録の UI 要素は `ITfToolTipUIElement` で、アプリが自分で描くときにカーソルの位置は渡らない（Approach が許した選択）。

Contract violations (blocking):
- none

## T004 — 手順書に x86 の TIP の置き方と 32 ビットの regsvr32・HKCU の Run への登録・ストアアプリの選び方と記録の欄・M025 の確認の表（単語登録・共有・32 ビット・ストアアプリ・永続）を足し、PUBLISHING.md の版上げの注に windows-sekka/Cargo.lock を足す: pass

検査方式: immutable patch（review sidecar、review base 10a3df7）。landing 75a837df68e29e0f4dc31a467105e86a123b1d94 の親は記録された base 26de362057a211c5d122a93c57747d8f59c6750e と一致（`git rev-parse 75a837d^` を今回も実行）。変わったパスは `windows-sekka/docs/manual-check.md`・`PUBLISHING.md` と task file だけ（先の review）で、10a3df7 でも同一。Verify の証拠は orchestrator の isolated Verify（ledger の `commit 75a837d…`・`result: pass`・`exit_code: 0`）。判定は T004 の変わっていない契約（AC1〜AC6・IF1〜IF6）と、今の PLAN の持ち分（Surface contract のメモ帳と Edge の block は T004、Notepad++ とストアアプリの block は T007 に移った。Intent coverage は T004 が SC1/AC1・SC2/AC2・SC3/AC3・SC4/AC4・SC5/AC5）で行った。

- ✅ T004/AC1 — 先の review の突き合わせのまま: 学習の注と登録に入る打ち方の前提が表の前にあり、`M025-E1`・`M025-SC1-1`〜`-4`・`M025-E2`・`M025-E3` の期待が T002 の `registration.rs`・libsekka の `finish_registration`・T003 の `tip/tests/client.rs`・`fcitx5-sekka/README.md:108-118` と一致する（プロンプトは libsekka の実の値 `登録 `・`せき 登録 `）。作者の1回目の手確認でこの7行はすべて 合（メモ帳の surface の walkthrough、今の PLAN でも T004 の block）。
- ✅ T004/AC2 — `M025-SC2-1`〜`-4` の行がメモ帳から Edge・Notepad++ の 32 ビット版・ストアアプリへの共有と学習の順、逆向きの共有の期待を書く（T002 の `e6_`・`appcontainer.rs` と同じ形）。作者の1回目の手確認で4行とも 合（Edge の surface の walkthrough、今の PLAN でも T004 の block）。
- ✅ T004/AC3 — 準備に artifact `windows-sekka-x86`・`C:\Program Files (x86)\Sekka\`・`%SystemRoot%\SysWOW64\regsvr32.exe` の登録と `/u`・`%ProgramW6432%\Sekka\sekka-server.exe` の起こしがあり、`M025-SC3-1`〜`-3`・`M025-E9` の行がある（Verify の字面の確かめが通過）。AC3 は「行が期待を書く」ことで、手順書は書いている。作者の1回目の手確認で `M025-SC3-1` は 否（Notepad++ の Enter の改行）だが、これは手順書の誤りではなく TIP の IMM32 互換の文脈の挙動で、C3 により T005/AC1（直し）と T007/AC1（期待の直しと IMM32 の確認の表）の持ち分。`M025-SC3-2`・`-3`・`M025-E9` は 合。
- ✅ T004/AC4 — 準備 7 の HKCU の Run の `reg add`・`reg query`・`reg delete` があり、HKLM・サービス・タスクスケジューラ・管理者の権限を使わない（N7、Verify の否定の grep が通過）。`M025-SC4-1`〜`-3` の行と約 500ms の注がある。`M025-SC4-2` の期待（サインインし直した直後に最初にストアアプリで変換できる）は T004 の変わっていない AC4 の文どおりで、AC4 はそのまま満たす。この期待は C2 で古くなった（下の Warnings）が、直しは今の PLAN で T007/AC2 の持ち分。作者の1回目の手確認で `M025-SC4-1`・`-3` は 合、`-2` は 否（Run の起動の遅延の間は知らせが出て、待てば出ない。C2 で受け入れた挙動）。
- ✅ T004/AC5 — 準備 8 にストアアプリの選び方（付箋 → フィードバック Hub → Microsoft Store、Integrity 列 `AppContainer`）と Notepad++ 8.9.9.1 の 32-bit x86 版の確かめ方（タスク マネージャー）、`M025-SC5-1`・`-2` の行と「### M025 の記録」の欄がある。M023・M024 の節と前提の記録は 1b25f33 のまま（先の review の節ごとの sha1 の比較と Verify）。AC5 の文は「LPAC でない」を Integrity 列の確かめとして求めるだけで、手順書の Security のタブの見分け方は AC5 の文を超えた書き足し。その見分け方は C4 で誤りと分かった（下の Warnings）。直しは今の PLAN で T007/AC3 の持ち分。作者の1回目の手確認で `M025-SC5-1`（付箋 `Microsoft.Notes.exe`、Integrity 列 AppContainer、変換できた）・`-2` は 合。
- ✅ T004/AC6 — `PUBLISHING.md:115` の注が `windows-sekka/Cargo.lock` の `sekka` の版を書き、`tools/bump_version.py` の docstring と一致する（diff は1行、先の review）。
- ✅ T004/IF1, T004/IF2, T004/IF3, T004/IF4, T004/IF5 — artifact `windows-sekka-x64`・`windows-sekka-x86`、x86 の TIP の置き場所と SysWOW64 の regsvr32、同じ CLSID・プロファイル、x86 の TIP が `%ProgramW6432%\Sekka\sekka-server.exe` を起こすことを T001 の契約どおりに書く（先の review）。run 48404473586 で artifact と i686 の import の検査のステップが通った。作者は同じ run の artifact で準備を終えている（PR のコメント）。
- ✅ T004/IF6 — `## M025 の確認の表` の列 `| id | 手順 | 期待 | 合否 | 備考 |`・ちょうど20行・合否と備考は空、`### M025 の記録` は空の `- 項目:` の行、節の順（Verify の awk）。後の T007・T008 がこの形を引き継ぐ（PLAN の Dependency notes）。

Warnings (non-blocking):
- 先の review が T004/AC5 で書いた「Security のタブに ALL APPLICATION PACKAGES があれば LPAC でない、この判定は正しい」は誤りだった。作者の手確認で付箋のトークンの Security のタブにそのグループは無く（PR のコメント）、INTENT C4 が SC5 の確かめ方を「Integrity 列が AppContainer で、そのアプリで変換できること（パイプは AC だけを許す）」に直した。手順書の準備 8 のその文は今の PLAN で T007/AC3 が直す。T004 の AC5 の文はこの見分け方を求めていないので T004 の fail にはしない。
- `M025-SC4-2` の期待（「最初の打鍵から変換できる、知らせも出ない」）は C2 の後の SC4・E11 に合わない。T007/AC2 が直す。
- 手順書の `%SystemRoot%\SysWOW64\regsvr32.exe` と `reg add` はコマンドプロンプトの書き方で、PowerShell ではそのまま打てない（作者の気づき）。T004 の AC4 の文は「コマンドプロンプト」の手順を許しており、PowerShell の書き方は今の PLAN で T007 の持ち分（wave 3 の Goal）。
- PLAN の Surface contract のメモ帳の block はプロンプトを `<読み>登録 ` と書くが、libsekka の実の値は外側 `登録 `・入れ子 `せき 登録 `。手順書は実の値で正しい（先の review と同じ）。

Contract violations (blocking):
- none

## Intent coverage

### SC1 — 仮想環境のメモ帳で、辞書に無い読みを Ctrl-J で変換して Ctrl-R を押すと、読み（composition の中）・プロンプトと組み立て中の語（ポップアップ）が見分けられる形で出て、語を打って確定すると登録が終わり、同じ読みの Ctrl-J でその語が出る。登録の途中の Esc・Ctrl-G で登録が取り消されて元の表示に戻る。登録中にフォーカスを別のアプリへ移すと、何も登録・確定されずに登録が終わり、TIP が終えた composition の読みは消える（アプリが自分で composition を終えた場合に残るのは許す）。そのほかの結果は fcitx5-sekka の README の単語登録の手順と同じ。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。: pass
- ✅ wave 2 の持ち分（T003/AC1・AC2、T004/AC1）: TIP は composition に読み、ポップアップにプロンプト・語とカーソル・候補を出し、Enter・Esc・Ctrl-G・フォーカスの移動を契約どおりに写す（T003 の diff と CI の run 48404473586・job 148662813507 の `registration_`・`registration_reset_` が ok）。E1（held-out）: `tip/tests/client.rs::e1_`（プロセス内とパイプ）が CI で ok、サーバの分は wave 1 の `registration.rs::e1_`。E4（held-out）: `tip/src/cursor.rs::e4_` の3本が CI で ok。E5・N3（criterion SC1）: `finish_composition` が登録中は読みを消してから終え、`Client::reset` が `commit` を捨てる。作者の手確認で `M025-SC1-4` は、メモ帳が自分で composition を終えて読みが残り、何も登録されなかった（SC1 が許す形）。N1（judgment）: TIP に並べ替え・絞り込み・文言の追加のコードは無い（`git grep` と diff、`GetString` は prompt と word の連結だけ）。メモ帳の surface の walkthrough の行（`M025-E1`・`M025-SC1-1`〜`-4`・`M025-E2`・`M025-E3`）は作者の1回目の手確認（PR #28 issuecomment-7566249631、Windows 26200.10248）ですべて 合。手順書の記録欄への書き写しは T008（wave 4）の持ち分。

### SC2 — メモ帳で登録した語と学習した候補の順が、続けて Edge・Notepad++ の 32 ビット版・選んだストアアプリで同じ読みの Ctrl-J に出る。逆に、ストアアプリと Notepad++ の 32 ビット版で登録した語がメモ帳に出る。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。: pass
- ✅ wave 2 の持ち分（T004/AC2）: 行 `M025-SC2-1`〜`-4` が両方向の共有と学習の順の期待を書き、作者の1回目の手確認で4行とも 合（Edge の surface）。E6（held-out）・E7 は wave 1（T002）で CI 済み。N2（judgment）: T003 の TIP にログ・ファイル・ネットワークの出力は無い（`git grep`）。N4（judgment）: T003 はレジストリ・ファイルの読み書きを足していない（レジストリ API は `register.rs` だけ）。手順書への書き写しは T008 の持ち分。

### SC3 — Notepad++ の 32 ビット版と選んだストアアプリで、M023 の成功基準 3 の打鍵表がメモ帳と同じ結果になり、Test 段 TRUE・本番段 FALSE のキー（素通しのキー）も Notepad++ に届く。サーバが動いていない状態で Notepad++ の 32 ビット版で最初に打つと、x86 の TIP が 64 ビットのサーバを起こして変換できる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。: pass
- ✅ wave 2 の持ち分（T004/AC3）: 準備に x86 の TIP の取り方・置き場所・SysWOW64 の regsvr32・`%ProgramW6432%` の起こしがあり、行 `M025-SC3-1`〜`-3`（E8 の素通しのキーを含む）と `M025-E9` がある。x86 の TIP の i686 のビルドと import の検査は run 48404473586 で通った。作者の1回目の手確認で `M025-SC3-2`・`-3`（E8 の Tab・Ctrl-S・Alt-F が届く）・`M025-E9`（x86 の TIP が 64 ビットのサーバを起こした）は 合。`M025-SC3-1` の否（Notepad++ で Enter の改行が届かない）は T003・T004 の diff の外の M023 のキーの経路に因り、C3 により直しは T005/AC1、期待と IMM32 の確認の表は T007/AC1（wave 3）、記録は T008 の持ち分で、Notepad++ の surface の block も今の PLAN で T007 に移っている。この SC は wave 3・4 で SC として判定し直される。

### SC4 — 手順書の手順でサーバをログオン時に起動するよう登録した環境で、辞書サーバを止めて起こし直した後と、サインインし直した後に、登録した語と学習した候補の順が残っている（確定から1秒以上待ってから止める）。サインインし直した後、ログオン時の起動（Run）でサーバが起きていれば、最初にストアアプリで打っても最初の打鍵から変換でき、知らせは出ない。Run の起動の遅延の間（サーバが起きる前）に打った打鍵は、英字のまま入り知らせが1回出る（黙って失敗しない、M023 の SC6 と同じ）。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。: pass
- ✅ wave 2 の持ち分（T004/AC4）: 準備 7 の HKCU の Run の登録・確かめ・外し方と、行 `M025-SC4-1`〜`-3`、約 500ms の注がある。N7（judgment）: ログオン時の起動は HKCU の Run の値1つだけで、HKLM・サービス・タスクスケジューラ・管理者の権限を使わない（手順書の本文と Verify の否定の grep）。E10（held-out）は wave 1。作者の1回目の手確認で `M025-SC4-1`（止めて起こし直した後も残る）・`-3`（サインインし直した後も残る）は 合。`M025-SC4-2` は手順書の古い期待に対して 否だったが、観測（サインインの直後は Run の遅延でサーバが未起動で、知らせが出た。待てば出ない）は C2 の後のこの SC の文と E11（criterion SC4）にそのまま合う。手順書の期待の直しは T007/AC2（ストアアプリの surface の block も今の PLAN で T007）、記録は T008 の持ち分。

### SC5 — 選んだストアアプリの名前と、それが AppContainer で LPAC でないこと（Process Explorer の Integrity 列が AppContainer で、そのアプリで Sekka の変換ができること。サーバのパイプは AppContainer に ALL APPLICATION PACKAGES〔AC〕だけを許すので、LPAC のアプリはつながれない）、Notepad++ 8.9.9.1 の 32-bit x86 版が32ビットで動いていること（タスクマネージャ）が、手順書と milestone の記録（PR のコメント）に残っている。: pass
- ✅ wave 2 の持ち分（T004/AC5）: 準備 8 にストアアプリの選び方（付箋 → フィードバック Hub → Microsoft Store、Integrity 列 `AppContainer`）と Notepad++ 8.9.9.1 の 32-bit x86 版の確かめ方（タスク マネージャー）があり、行 `M025-SC5-1`・`-2` と「### M025 の記録」の欄がある。PR のコメントには、付箋 `Microsoft.Notes.exe`・Integrity 列 AppContainer・そのアプリで変換できたこと（`M025-SC5-1` 合）と Notepad++ の 32 ビット（`-2` 合）が残っていて、C4 の後の確かめ方に合う。手順書の Security のタブの見分け方（C4 で誤り）の直しは T007/AC3、手順書の記録欄への書き写しは T008/AC2 の持ち分。E12 は dismissed、N8 は dismissed。

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye:
  - 先の review（無効になった方）の T004/AC5 の「ALL APPLICATION PACKAGES の見分け方は正しい」は誤りだった（C4）。手順書の準備 8 の直しは T007/AC3。
  - `M025-SC3-1` の否（Notepad++ の Enter の改行）は T003 の diff の外の M023 のキーの経路に因る（T003 は `test_key`・Test 段・本番段の行を変えていない）。直しは T005/AC1。
  - `M025-SC4-2` の期待と、PowerShell で打てない regsvr32・`reg add` の書き方は T007 が直す。
  - SC3〜SC5 の wave 2 の pass は T004 の持ち分（手順書の行と準備）についての判定で、否だった行の直し・再確認・記録の書き写しは wave 3（T005・T007）と wave 4（T008）で、final の前に作者の2回目の記録を揃える（LESSONS 023・024）。
  - 確かめた範囲: 2726bcf..10a3df7 の差分は `.project/` だけ。run 48404473586（head 2726bcf）は conclusion success、windows-sekka job 148662813507 は success（ほかのゲートのジョブも先の review で success を確かめた）。TSF test host spike の failure はゲートでない。
