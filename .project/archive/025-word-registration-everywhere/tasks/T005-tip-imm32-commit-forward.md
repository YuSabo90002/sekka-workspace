---
id: T005
title: IMM32 互換の層（CUAS）の文脈に限り、libsekka が「確定してから素通し」と判定したキーを Test 段で本番の処理にかけて確定を同期で書き、FALSE を返してキーをアプリへ届ける
wave: 3
deps: []
status: done
agent: build_T005
base: 9c517236ecfb718b5cc7ccf3ac6c595d0db1c8f2
worktree: null
task_branch: null
files:
  - windows-sekka/tip/src/transitory.rs
  - windows-sekka/tip/src/lib.rs
  - windows-sekka/tip/src/client.rs
  - windows-sekka/tip/src/tsf/mod.rs
  - windows-sekka/tip/src/tsf/edit.rs
  - windows-sekka/tip/Cargo.toml
  - windows-sekka/tip/tests/client.rs
---

# T005 — IMM32 互換の文脈で「確定してから素通し」のキーを Test 段で確定して素通しする

## Context

作者の手確認（PR #28、2026-12-10、Windows 26200.10248、Notepad++ 8.9.9.1 の 32-bit x86 版、CI の run 48404473586）の M025-SC3-1 が否だった: Notepad++ の 32 ビット版で `Kanji` + Ctrl-J の後の Enter は候補を確定するが、改行が入らない。同じ道を通る Tab（M025-SC3-3）は確定の後に届いた。INTENT C3「(A) M025 の中で直す（まず原因を調べる）」と、調べの後の利用者の裁定「(1) 案A を実装し診断アプリも足す（IMM32 互換の文脈に限り Test 段で確定して素通し）」（2026-12-10、SYNTHESIS の User rulings）で、この task が TIP を直す。

調べ（`.project/plan/enter-imm32-investigation.md`、読み取りだけの調査）で分かったこと:
- 今の TIP の流れ: `OnTestKeyDown` は `Client::test_key` が `Verdict::Eat | Verdict::CommitThenForward` のとき TRUE（`windows-sekka/tip/src/client.rs` の `test_key`、`windows-sekka/tip/src/tsf/mod.rs` の `test_key`）。`OnKeyDown` は `Client::process_key` の確定を `TF_ES_SYNC | TF_ES_READWRITE` の edit session で書き（`windows-sekka/tip/src/tsf/mod.rs` の `write` → `windows-sekka/tip/src/tsf/edit.rs`）、`eaten && !forward` を返すので、素通しのキーは pfEaten=FALSE になる。libsekka は、段に置いた候補（`Kanji` Ctrl-J の後）での Enter を `SEKKA_KEY_COMMIT_AND_FORWARD` と判定する。Tab も同じ「確定してから素通し」の道。
- 原因の本命（確度 中）: IMM32 互換の層（CUAS、msctfime.ime）では、`ImmProcessKey` が IME（中で TIP の `OnTestKeyDown`）の TRUE を見て `WM_KEYDOWN` の wParam を `VK_PROCESSKEY`（0xE5）に書き換える。その後の本番段で FALSE を返しても元の VK の `WM_KEYDOWN` は作り直されない。Scintilla（Notepad++）は `VK_PROCESSKEY` をどのコマンドにも当てず、制御文字の `WM_CHAR`（`\r`）は Notepad++ が捨てるので、改行が入らない。TextVN（Rust の TSF の TIP）が classic Notepad で同じ現象を実測している。Tab が届く理由は未確定（作者の再確認と T006 の診断アプリで記録する）。
- 直し（案 A、SYNTHESIS の Settled「IMM32 互換の文脈の素通し」）: CUAS の文脈を `ITfContext::GetStatus` の `TF_STATUS.dwStaticFlags & TF_SS_TRANSITORY` と、CUAS の文書の見分け（Mozc の `tip_transitory_extension.cc` と同じ: そのコンテキストの `ITfContext::GetDocumentMgr` で得た document manager の `ITfCompartmentMgr` の compartment `{A94C5FD2-C471-4031-9546-709C17300CB9}`〔Mozc の `kTsfEmulatedDocumentMgrGuid`、文書化されていない〕の値が `VT_I4` で、ビット `0x01` が立っている）で見分ける。その文脈に限り、libsekka が「確定してから素通し」と判定したキーは、Test 段で本番の処理（`ProcessKey`）を呼び、確定を同期の edit session で書いて FALSE を返す。キーは `VK_PROCESSKEY` に置き換えられずにアプリへ届く。確定した後の状態では、同じキーの問い合わせは libsekka で `SEKKA_KEY_PASS` になる（「Nothing left: Enter passes」）ので、Test 段がもう一度呼ばれても、本番段が来ても何もしない。
- program SYNTHESIS「OnTestKeyDown への答え方」の決め（Test 段で実処理しない）を、この文脈に限って利用者の裁定で改めた。同「キーを送り返せないことへの対応」（キーを注入しない）は変えない。

## Approach

- 判断は純粋な関数にして、新しい `windows-sekka/tip/src/transitory.rs`（どの platform でもコンパイルされる `pub mod transitory`、`lib.rs` の crate の説明の判断の層の一覧に足す）に置く。少なくとも2つ:
  - 文脈が IMM32 互換（CUAS）か: `TF_SS_TRANSITORY` が立っていて、かつ compartment の値が `VT_I4` でビット `0x01` が立つときだけ真。どちらかが読めない・無いときは偽（従来の道）。`TF_SS_TRANSITORY` だけで判定しない（transitory extension を使う TSF 対応のアプリ〔EDIT・RichEdit〕を含んでしまう）。
  - Test 段の答え方: (server の verdict, CUAS の文脈か, key up か) から「素通し（FALSE）」「食べる（TRUE、本番段で処理）」「いま処理して確定を書き FALSE」の3つのどれか。3つ目は CUAS の文脈で verdict が `CommitThenForward` の key down のときだけ。`Eat`・`Pass` と、CUAS でない文脈と、key up は今のまま。
  - 単体テスト（`#[cfg(test)]`、Linux でも走る）は名前を `cuas_` で始め、少なくとも4つ: CUAS の見分け（両方立つとき真、片方だけ・値が無い・VT_I4 でないときは偽）、CUAS の `CommitThenForward` は「いま処理」、CUAS の `Eat`・`Pass` と key up は変わらない、CUAS でない文脈は全部今のまま。
- `client.rs`: Test 段で処理するための入口を足す（形は coder が決める）。満たすこと:
  - Test 段で処理したキーについて、同じキーの続く Test 段・本番段がサーバに `ProcessKey` を二重に送って確定を二重にしない（サーバの答えが素通しになることに任せてよいが、テストで確かめる）。`tested` の扱い（同じキーの本番段は再接続の予算を使わない）を壊さない。
  - 同期の書き込みが失敗したとき（`RequestEditSession` の `Err`、または返った HRESULT が失敗〔`TF_E_SYNCHRONOUS` を含む〕）は、従来の道に落とす: Test 段は TRUE を返し、本番段はサーバに問い合わせ直さず、Test 段で受け取った同じ確定（`KeyAction`）を書いて FALSE を返す。確定を黙って失わない。本番段が来ないまま別のキー・`reset`・フォーカスの移動が来たときも、預かった確定を捨てずに文書へ書く（または従来の fall back の確定に含める）。
  - サーバに届かないときの扱い（Test 段はプリエディットがあれば TRUE、本番段でそのまま確定）は今のまま（CUAS でも変えない、Settled の「それ以外は従来どおり」）。
- `windows-sekka/tip/src/tsf/mod.rs`: `test_key` で、`context` が CUAS か（`transitory.rs` の判断に、`GetStatus` と document manager の compartment の読みを渡す）と verdict から答えを決め、「いま処理」のときは本番の処理と同じく、確定と表示（`present`・知らせ）をして、書き込みは `TF_ES_SYNC | TF_ES_READWRITE` で行い FALSE を返す。読みは COM の呼び出し（`GetStatus`・`GetDocumentMgr`・`ITfCompartmentMgr::GetCompartment`・`ITfCompartment::GetValue`）だけで、ファイル・レジストリは読まない。CUAS かどうかは key ごとに読んでも、context ごとに覚えてもよい（覚えるなら context が変わったら読み直す）。
- 変えないこと: CUAS でない文脈（Win11 のメモ帳・Edge・ストアアプリの付箋）の Test 段・本番段の答え、Eat のキー、key up、クリック、単語登録の表示（T003）、フォーカスの移動、サーバの起こし方、プロトコル（版 3 のまま）、サーバ、libsekka。
- しないこと: `SendInput`・`PostMessage`・`SendMessage`・`keybd_event` でキーを送る・作り直すこと（案 B はこの task の範囲外）。変換の判断を TIP に持つこと（「確定してから素通し」かどうかは libsekka の verdict のまま。CHARTER veto 3）。
- `unsafe` は COM の FFI 境界（`GetStatus`・`GetDocumentMgr`・`GetCompartment`・`GetValue`・`RequestEditSession` など）だけで、各ブロックの直前に安全である条件を書いた `// SAFETY:` を付ける（憲章 I）。COM のメソッドは今の `guard` でパニックを失敗の HRESULT に変える。
- `windows-sekka/tip/tests/client.rs`: 実のサーバ（プロセス内、Windows では実のパイプの `sekka-server.exe` でも、今の `_in_process`・`_over_the_pipe` の対の形）で、TSF の Test 段・本番段の呼び方を CUAS の文脈として真似るテストを足す。名前は `cuas_` で始め、プロセス内の版は `_in_process` で終える。少なくとも次の4つ（プロセス内）と、そのうち少なくとも2つの `_over_the_pipe` の版:
  - `cuas_commit_then_forward_…`: `Kanji` + Ctrl-J の後の Enter が、Test 段で 漢字 の確定を出して FALSE（キーはアプリへ）になり、文書が「漢字」の後に Enter の改行の順になる。Tab でも同じ（タブ文字1つ）。
  - `cuas_following_…`: Test 段で処理した後に、同じキーの Test 段をもう一度呼ぶと素通し（FALSE）、本番段を呼んでも食べず書かず、確定が二重にならない。
  - `cuas_write_failure_…`: 同期の書き込みが失敗した扱いのとき、Test 段は TRUE、本番段は Test 段の確定を書いて FALSE（従来と同じ文書になる、確定を失わない）。
  - `cuas_other_contexts_…`: CUAS でない文脈では今のまま（Test 段 TRUE・本番段で確定して FALSE）、CUAS でも `Eat` のキー（Ctrl-J など）は今のまま。
  - 既存のテスト（`e1_`・`registration_`・`view_`・`state_`・`guide_`・`click_`・`e14_version_` ほか）は変えずに通す。
- 禁止の grep（wave 2 の T003 の Verify と同じ）を壊さない: `tip/src` に `println!`・`eprintln!`・`std::fs`・`OutputDebugString`・ネットワーク・DPI の宣言を足さない、`register.rs` のほかでレジストリの API を使わない、`client.rs` で候補を並べ替えない。
- judgment の禁止（最終レビューがコードで確かめる）:
  - N2（SC2）Must not「登録した語・読み・打鍵をファイル・ログ・ネットワークに出す」。Detail「TIP とサーバに、ユーザー辞書（sled）への書き込みとパイプ以外の出力（ログ・ファイル・ネットワーク）が無いことを最終レビューが確かめる（M023・M024 の N2 を引き継ぐ）」。
  - N4（SC2）Must not「ストアアプリの中の TIP がファイルやレジストリを読み書きする（パッケージごとの振り替えに当たる）」。Detail「TIP に辞書・設定のファイルとレジストリの読み書きが無い（全部サーバ側）ことを最終レビューがコードで確かめる（SYNTHESIS の 32 ビット・ストアアプリの決定）。x86 の TIP が `%ProgramW6432%` の環境変数を読むのは除く」。compartment は TSF の API でレジストリではない。
  - N1（SC1）Must not「登録中の候補ウィンドウが候補を並べ替える・絞り込む・省く（libsekka の結果を改変する）」。Detail「TIP とサーバが登録の段の候補・ページ・ラベル・読み・プロンプト・語を libsekka の関数の結果のまま写し、並べ替え・絞り込み・独自の文言のコードが無いことを最終レビューがコードで確かめる（憲章 III、CHARTER veto 3）」。この task は確定の時点を変えるだけで、確定の中身は libsekka のまま。
- 危険（調べの案 A の危険、CI では確かめられない）: (1) CUAS が確定の結果のメッセージを post で出すと、キーの方が先に処理され「改行＋漢字」になりうる（TextVN の実測の前例）。(2) Test 段の中の `TF_ES_SYNC` の書き込みが CUAS で通るかは未確認（通らなければ上の従来の道に落ちる）。どちらも作者の再確認（T007 の IMM32 の確認の表）と診断アプリ（T006）で確かめ、崩れたら案 B を相談する。この task で案 B の仕組みを先回りして足さない。

## Interface contract

- None

## Intent coverage

- SC3

## Acceptance criteria

1. SC3（Notepad++ の 32 ビット版の打鍵表と素通しのキー、INTENT C3）: IMM32 互換の文脈（`TF_SS_TRANSITORY` かつ CUAS の document manager の compartment `{A94C5FD2-C471-4031-9546-709C17300CB9}` の `VT_I4` のビット `0x01`）でだけ、libsekka が「確定してから素通し」と判定した key down の Test 段で本番の処理を呼び、確定を同期の edit session で書いて FALSE を返す。判断は `windows-sekka/tip/src/transitory.rs` の純粋な関数で、`cuas_` の単体テストが4つ以上ある。`windows-sekka/tip/tests/client.rs` の `cuas_` のテスト（プロセス内4つ以上、うち `commit_then_forward`・`following`・`write_failure`・`other_contexts` の4種、`_over_the_pipe` の版2つ以上）が、確定が素通しのキーより先に文書に入ること、続く Test 段・本番段が素通しで確定が二重にならないこと、同期の書き込みの失敗で従来の道（Test 段 TRUE・本番段で同じ確定を書いて FALSE）に落ちて確定を失わないこと、ほかの文脈と Eat のキーが変わらないことを確かめる。
2. キーを送り直さない: `tip/src` に `SendInput(`・`PostMessage…(`・`SendMessage…(`・`keybd_event(` の呼び出しが無い。追加の `unsafe` ブロックはどれも COM の FFI の呼び出しで、直前に `// SAFETY:` がある。プロトコル・サーバ・libsekka は変わらない。
3. 既存の TIP のテストと禁止の grep（T003 の Verify）、x86_64 と i686 の Windows のターゲットの clippy が通る。

## Verify

```bash
set -e; export LC_ALL=C; test -f windows-sekka/tip/src/transitory.rs && grep -qE '^pub mod transitory;' windows-sekka/tip/src/lib.rs && grep -rqF 'TF_SS_TRANSITORY' windows-sekka/tip/src/tsf windows-sekka/tip/src/transitory.rs && grep -rqiE 'a94c5fd2' windows-sekka/tip/src && test -z "$(grep -rnE 'SendInput\(|PostMessage[AW]?\(|PostThreadMessage[AW]?\(|SendMessage[AW]?\(|keybd_event\(' windows-sekka/tip/src)" && test -z "$(grep -rnE 'println!|eprintln!|print!|dbg!|std::fs|OutputDebugString|TcpStream|UdpSocket' windows-sekka/tip/src)" && test -z "$(grep -rlE 'RegSetValue|RegCreateKey|RegOpenKey|RegQueryValue|RegGetValue|RegDeleteKey|RegDeleteTree' windows-sekka/tip/src | grep -v 'windows-sekka/tip/src/register.rs')" && [ "$(grep -cE 'fn cuas_[a-z0-9_]*_over_the_pipe\(' windows-sekka/tip/tests/client.rs)" -ge 2 ] && git diff --quiet 1b25f3307bc63c315d7e5a6c95a96df44382f93e -- libsekka && nix develop --command bash -c 'set -euo pipefail; export CARGO_NET_OFFLINE=true; cd windows-sekka; cargo fmt --all --check; cargo clippy --offline --locked --workspace --all-targets -- -D warnings; cargo clippy --offline --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings; cargo clippy --offline --locked -p sekka-tip --lib --target i686-pc-windows-msvc -- -D warnings; cargo test --offline --locked -p sekka-tip; U="$(cargo test --offline --locked -p sekka-tip --lib -- --list 2>/dev/null)"; n="$(printf "%s\n" "$U" | grep -cE "^transitory::(tests::)?cuas_[A-Za-z0-9_]*: test$" || true)"; [ "$n" -ge 4 ] || { echo "expected at least 4 cuas_ unit tests in transitory.rs, got $n"; exit 1; }; T="$(cargo test --offline --locked -p sekka-tip --test client -- --list 2>/dev/null)"; for k in commit_then_forward following write_failure other_contexts; do printf "%s\n" "$T" | grep -qE "(^|::)cuas_${k}[A-Za-z0-9_]*_in_process: test$" || { echo "missing cuas_${k}..._in_process"; exit 1; }; done; for p in e1_ registration_ view_ state_ guide_ click_ e14_version_ commit_then_forward_tab_; do printf "%s\n" "$T" | grep -qE "(^|::)${p}[A-Za-z0-9_]*: test$" || { echo "existing tip test $p lost"; exit 1; }; done'
```
<!-- CUAS の実の経路（ImmProcessKey と msctfime）は CI でも手元でも走らない。純粋な判断の単体テストと、実のサーバに対する Client の Test 段・本番段の扱い（プロセス内、Windows の CI では実のパイプ）で確かめ、効いたかは作者の再確認（T007 の行、T008 の記録）。protocol と server を変えないことは files の範囲が縛る。 -->

Heavy: no

## Log

- 2026-12-10 — created by planner（build-repair、INTENT C3・SYNTHESIS の Settled「IMM32 互換の文脈の素通し」）
- 2026-12-10 — build_T005: 実装。`tip/src/transitory.rs`（新規、`pub mod transitory`）に純粋な判断 `is_transitory`・`is_cuas(static_flags, CompartmentValue)`（`TF_SS_TRANSITORY` かつ compartment `{A94C5FD2-…}` の `VT_I4` の bit 0x01）・`test_answer(verdict, cuas, is_release) -> Pass|Eat|ProcessNow` と `cuas_` の単体テスト6つ。`client.rs` に `TestOutcome`・`test_key_in(key, cuas)`（CUAS の CommitThenForward の key down は同じ期限で `ProcessKey` を呼び `Processed(action)`）・`defer`（同期の書き込みの失敗で預かり、同じキーの本番段はサーバに問い合わせずその action を返す）・`take_deferred`（composition を終える前に書く）を足し、預かった確定は次のキー・クリックの edit の commit の前に付ける（素通しになるキーは TRUE にして本番段で書く）。`test_key` は `test_key_in(key, false)` の包み。`tsf/mod.rs` の `test_key` は key down でだけ `GetStatus`・`GetDocumentMgr`→`ITfCompartmentMgr::GetCompartment`→`GetValue`（`VariantClear`）を読み、`Processed` なら `TF_ES_SYNC | TF_ES_READWRITE` で書いて `present` し FALSE、書き込みの `Err` なら `defer` して TRUE。`finish_composition` は預かった確定を先に書く。`tests/client.rs` に `cuas_` のテスト（プロセス内5つ、`_over_the_pipe` 4つ）。`edit.rs`・`Cargo.toml` は変更なし。
- 2026-12-10 — build_T005: Verify（dispatch_driver verify）pass、exit 0（証拠ではない、landing で再実行）。
- 2026-12-10 — orchestrator Verify (sidecar gsd-path-verify/task-t005-verify): pass, exit 0; output tail:
  ```
     Compiling crc32fast v1.5.6
     Compiling lock_api v0.4.14
     Compiling encoding_rs v0.8.44
     Compiling fxhash v0.2.1
     Compiling crossbeam-epoch v0.9.21
     Compiling parking_lot_core v0.8.6
     Compiling fs2 v0.4.3
     Compiling memmap2 v0.9.12
     Compiling parking_lot v0.11.2
     Compiling sled v0.34.7
     Compiling serde_json v1.0.157
     Compiling serde v1.0.229
     Compiling sekka-protocol v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t005-verify/windows-sekka/protocol)
     Compiling sekka-tip v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t005-verify/windows-sekka/tip)
     Compiling sekka v0.14.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t005-verify/libsekka)
     Compiling sekka-server v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t005-verify/windows-sekka/server)
      Finished `test` profile [unoptimized + debuginfo] target(s) in 2.47s
       Running unittests src/lib.rs (target/debug/build/sekka-tip/ae70a39dcb787bd1/out/sekka_tip-ae70a39dcb787bd1)
       Running tests/client.rs (target/debug/build/sekka-tip/bcf2d28f5b5cb255/out/client-bcf2d28f5b5cb255)
     Doc-tests sekka_tip
  ```
- 2026-12-10 — orchestrator regression Verify of T003 (sidecar gsd-path-verify/task-t005-verify): pass, exit 0; output tail:
  ```
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.02s
     Compiling sekka-testsupport v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t005-verify/windows-sekka/testsupport)
     Compiling sekka-tsf-testhost v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t005-verify/windows-sekka/tsf-testhost)
     Compiling sekka-protocol v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t005-verify/windows-sekka/protocol)
     Compiling sekka-server v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t005-verify/windows-sekka/server)
      Finished `test` profile [unoptimized + debuginfo] target(s) in 0.32s
       Running unittests src/lib.rs (target/debug/build/sekka-protocol/e8f16109216e55ed/out/sekka_protocol-e8f16109216e55ed)
       Running unittests src/lib.rs (target/debug/build/sekka-server/5be5e80255baa598/out/sekka_server-5be5e80255baa598)
       Running unittests src/main.rs (target/debug/build/sekka-server/c9ae52b0a6dfa931/out/sekka_server-c9ae52b0a6dfa931)
       Running tests/appcontainer.rs (target/debug/build/sekka-server/ab3fd1327ac18166/out/appcontainer-ab3fd1327ac18166)
       Running tests/candidates.rs (target/debug/build/sekka-server/7ac54c2ec2567bdf/out/candidates-7ac54c2ec2567bdf)
       Running tests/registration.rs (target/debug/build/sekka-server/42d3ea64157e069f/out/registration-42d3ea64157e069f)
       Running tests/sessions.rs (target/debug/build/sekka-server/6c1c5a8aea62bf01/out/sessions-6c1c5a8aea62bf01)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/ae70a39dcb787bd1/out/sekka_tip-ae70a39dcb787bd1)
       Running tests/client.rs (target/debug/build/sekka-tip/bcf2d28f5b5cb255/out/client-bcf2d28f5b5cb255)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_tip
  ```
