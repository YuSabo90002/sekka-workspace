# Synthesis — word-registration-everywhere (M025)

<!-- Milestone mode (Lane: milestone). ROADMAP.md の M025 に Open questions が無いので research・decide は
     走らせず、program の .project/SYNTHESIS.md の決定と CHARTER・ROADMAP・INTENT から Settled だけを写した。 -->

## Settled

- プロセス構成 — TIP の DLL は薄いクライアント、64 ビットの辞書サーバ1つが libsekka とユーザー辞書（sled、`%APPDATA%\Sekka\user-dict.db`）を持ち、TIP の文脈ごとに context を持つ。登録と学習の共有はこの構成で成り立つ（program SYNTHESIS「プロセス構成とユーザー辞書の共有」）
- 辞書サーバの起動 — 本筋はログオン時の起動（M027 でインストーラが HKLM の Run）、TIP の起こしは予備で AppContainer・Low の TIP は起こさない。M025 は手順書で HKCU の Run に登録して前倒しし、x86 の TIP の予備は `%ProgramW6432%\Sekka\sekka-server.exe` を起こす（program SYNTHESIS「辞書サーバの起動」、INTENT 問い 3 (a)・E9・N6・N7）
- 32 ビットとストアアプリ — TIP だけを `i686-pc-windows-msvc` でビルドし、同じ CLSID・同じファイル名で Program Files (x86) に置いて別に登録する。libsekka とサーバは 64 ビットだけ。ストアアプリは `GUID_TFCAT_TIPCAP_IMMERSIVESUPPORT` を登録し DLL を Program Files に置く（M023 で済み）。TIP はファイル・レジストリを読み書きしない。LPAC は対象外。確かめるアプリは Notepad++ 8.9.9.1 の 32-bit x86 版と、付箋 → フィードバック Hub → Microsoft Store の順に選ぶストアアプリ（program SYNTHESIS「32 ビットのアプリとストアアプリへの対応」、INTENT 問い 6 (a)・N4）
- 候補ウィンドウの描き方 — TIP のプロセスの中の自前の Win32 のポップアップ（owned window、GDI、DPI を宣言しない、`EVENT_OBJECT_IME_*`、`ITfCandidateListUIElement`）。単語登録のプロンプトと組み立て中の語は、候補と同じポップアップに行を足して出す（program SYNTHESIS「候補ウィンドウの描き方」、M024 の決定、INTENT 問い 1 (a)）
- 判断の置き場所 — 単語登録の状態機械・読み・プロンプト・組み立て中の語とカーソルは libsekka の C ABI（`sekka_context_is_registering`・`_get_registration_reading`・`_get_registration_prompt`・`_get_preedit`・`_get_preedit_cursor_pos`）の結果をそのまま写す。libsekka の状態機械と保存方式は変えない（program SYNTHESIS「libsekka へ移す判断の範囲と C ABI の足し方」、CHARTER veto 1〜3、INTENT N1・N5）
- プロトコル — JSON の名前付きパイプ、`Output` は表示の全体、版の不一致は `Response::Error` で TIP は M023 の知らせに落とす。M025 で版 3 に上げる（M024 の E14 の形、INTENT E14）
- 永続 — sled の背景の書き出しに任せ、打鍵の列に同期の保存を積まない（M024 の T011 の裁定「sled の自動の書き出しに任せる」、LESSONS 024、INTENT 問い 5 (a)・E10）
- ビルドの場所と Windows の CI — `windows-latest` が正。`+crt-static`、C ランタイムの import の検査、`[patch]` で手元の libsekka。i686 は build・clippy・import の検査だけで、テストは回さない（program SYNTHESIS「ビルドの場所と Windows の CI」、INTENT 問い 4 (a)・E13）
- 自動テストの方法 — 実のサーバにパイプで打鍵列を流す統合テスト（in-process と over-the-pipe）と、AppContainer の中のクライアントからの接続のテスト。TSF のテスト用ホストはゲートに入れない（program SYNTHESIS「自動テストの方法」、憲章 II、M023 の前提 A7）
- 手確認 — 手順書（`windows-sekka/docs/manual-check.md`）の打鍵と期待結果の表と記録欄。期待は「その時の第1候補」の書き方で書き、記録は手順書と PR のコメントの両方に残す（LESSONS 024、INTENT Constraints）
- 成功基準 — ROADMAP M025 の基準 1〜6 を INTENT の SC1〜SC6 に写した（INTENT.md）
- IMM32 互換の文脈のキーの返し方（案B） — IMM32 互換の層（CUAS）の文脈（`ITfContext::GetStatus` の `TF_SS_TRANSITORY` と、CUAS の文書の見分け）に限り、libsekka が「確定してから素通し」と判定したキーは、Test 段・本番段とも食べ（Test 段 TRUE、本番段で確定を書いて TRUE）、確定の後に元のキー（`WM_KEYDOWN`・`WM_KEYUP`）を同じスレッドのフォーカス窓へ `PostMessageW` で返す。確定の結果のメッセージ（CUAS が send で届ける）の後ろにキーが並ぶようにする。それ以外の文脈（メモ帳・Edge・ストアアプリ）は従来どおり Test 段 TRUE・本番段 FALSE。program SYNTHESIS「キーを送り返せないことへの対応」の決め（キーを注入しない）を、この文脈と同じプロセスの窓への post に限って利用者の裁定で改める（SendInput は使わない）。案A（Test 段で確定を書いて FALSE、2026-12-10 の裁定）は、手確認で改行が確定した語の前に入り否だったので、この決定で置き換える（利用者の裁定 2026-12-11、調べと実測: `.project/plan/enter-imm32-investigation.md` の追記 2026-12-11）
- 文書の直し — `PUBLISHING.md:115` に `windows-sekka/Cargo.lock` が書き換わることを足す（DOCS-AUDIT #1 fix-doc、INTENT Scope: in）

## For the planner

- **Wave-1 blockers**: なし（program の前提は M023・M024 で実物で確かめ済み）。ただし i686 で TIP がビルド・clippy を通るか（`windows` crate・`+crt-static`）と、登録の `Output` をプロトコル版 3 で運べるかは早い wave で CI に乗せる。ストアアプリの選定は作者の手で milestone の最初に行う（コードからは決められない）。
- **Walking skeleton**: サーバが登録中の読み・プロンプト・語とカーソルを版 3 の `Output` で返し、TIP が composition に読み、ポップアップにプロンプトと語を出す。メモ帳で辞書に無い読み → Ctrl-J → Ctrl-R → 語 → Enter → 同じ読みの Ctrl-J で出る、まで。
- **Pitfalls → tasks**: Ctrl-R の直後に語が空で composition が終わる（TIP の edit、E1）; ポップアップの内容が候補かテキストのどちらか一方（popup の型、M024 の候補ウィンドウとガイドを壊さない）; 登録中のフォーカスの移動で読みが残る（E5・問い 2 (a)）; i686 に `+crt-static` を付け忘れて新しい Windows で 32 ビットの TIP が読めない（M023 の教訓）; 打鍵の列に同期の保存を積む（LESSONS 024）; Windows の CI の結論の前に wave を pass にする（LESSONS 024）; 手確認の期待を空のユーザー辞書の固定の語で書く（LESSONS 024）。

## User rulings

- define の問い 1〜11 → 「すべて推奨」（2026-12-10、INTENT の Current state に内訳）
- Edge coverage・Prohibitions → 「承認（E1〜E14・N1〜N8 は推奨どおり）」（2026-12-10、INTENT C1）

- 手確認の M025-SC1-4（Alt+Tab でメモ帳が読みを残す）→ 「(1)で良いと思う」（合・備考、OnKillThreadFocus の直しは後の milestone）
- 手確認の M025-SC4-2（Run の遅延）→ 「(1) 遅延を受け入れ SC4・E11 の書き方を直す」（INTENT C2）
- 手確認の M025-SC3-1（Notepad++ で Enter の改行が入らない）→ 「(A) M025 の中で直す（まず原因を調べる）」（INTENT C3）、続けて「(1) 案A を実装し診断アプリも足す（IMM32 互換の文脈に限り Test 段で確定して素通し）」（2026-12-10）
- 案A の手確認の否（Notepad++ で改行が確定した語の前に入る）→ 「(1) 案B を実装するが、corvusSKKのIMM32用実装とか参考にならんだろうか」（2026-12-11。CorvusSKK は Enter を確定だけにする型で参考にならないと調べた、調べの追記を参照）

## Still unknown

- 付箋などの候補がどれも AppContainer でないか LPAC で、基準 3 のストアアプリが見つからない — 作者が milestone の最初に確かめる（見つからなければ NEEDS-USER）
- 32 ビットのレガシーのアプリ（IMM32 互換の層）で Test 段と本番段の扱いが違い、キーが消える — 手確認で確かめる
- ストアアプリの中で TIP がパイプにつながることが将来阻止されうる — accept risk（program SYNTHESIS Still unknown）
