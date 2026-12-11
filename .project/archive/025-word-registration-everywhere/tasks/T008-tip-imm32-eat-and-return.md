---
id: T008
title: IMM32 互換の層（CUAS）の文脈に限り、Test 段 TRUE・本番段 FALSE になるキーを本番段で食べて確定を書き、確定の結果の後ろに届くよう元のキーを同じスレッドのフォーカス窓へ PostMessageW で返す（案B、T005 の案A を置き換える）
wave: 4
deps: []
supersedes: [T005]
status: done
agent: build_T008
base: ee74a7d07163c4e24eb0a1b75f74a4d4aad6b43f
worktree: null
task_branch: null
files:
  - windows-sekka/tip/src/transitory.rs
  - windows-sekka/tip/src/replay.rs
  - windows-sekka/tip/src/lib.rs
  - windows-sekka/tip/src/client.rs
  - windows-sekka/tip/src/dll.rs
  - windows-sekka/tip/src/tsf/mod.rs
  - windows-sekka/tip/src/tsf/edit.rs
  - windows-sekka/tip/src/tsf/keys.rs
  - windows-sekka/tip/src/tsf/replay_window.rs
  - windows-sekka/tip/Cargo.toml
  - windows-sekka/tip/tests/client.rs
---

# T008 — IMM32 互換の文脈で、確定してから素通しするキーを本番段で食べ、確定の後に元のキーを post で返す（案B）

## Context

INTENT C3「(A) M025 の中で直す（まず原因を調べる）」で、Notepad++ 8.9.9.1 の 32 ビット版（IMM32 互換の層 CUAS の文脈）で `Kanji` + Ctrl-J の後の Enter が改行を入れない（M025-SC3-1 否）のを直している。wave 3 の T005（案A、commit 0081ba2）は、CUAS の文脈でだけ「確定してから素通し」のキーを Test 段で本番の処理にかけ、確定を同期の edit session で書いて FALSE を返した。作者の2回目の手確認（CI の run 48564363146 の artifact）で、Notepad++ の改行が確定した語の**前**に入り（M025-IMM-1・M025-SC3-1 否）、診断アプリ（x86）の `Kanji` + Ctrl-J、Tab の記録は次だった（`.project/plan/enter-imm32-investigation.md` の追記 2026-12-11）:

```text
106 WM_KEYDOWN vk=0x09 VK_TAB scan=0x0F
107 WM_IME_COMPOSITION lparam=0x1C00 GCS_RESULTREADCLAUSE|GCS_RESULTSTR|GCS_RESULTCLAUSE
108 WM_IME_CHAR ch=U+6F22 漢
109 WM_IME_CHAR ch=U+5B57 字
110 WM_IME_ENDCOMPOSITION wparam=0x0 lparam=0x0
111 WM_IME_NOTIFY wparam=0xF lparam=0x1404F7
112 WM_IME_NOTIFY wparam=0x10E lparam=0x0
113 WM_CHAR ch=U+0009
114 WM_CHAR ch=U+6F22 漢
115 WM_CHAR ch=U+5B57 字
116 WM_KEYUP vk=0x09 VK_TAB scan=0x0F up
```

読み取り: Test 段の `TF_ES_SYNC | TF_ES_READWRITE` の書き込みは通るが、CUAS は確定の結果（`WM_IME_COMPOSITION` GCS_RESULTSTR・`WM_IME_CHAR`・`WM_IME_ENDCOMPOSITION`）を、素通しした `WM_KEYDOWN` が窓に配られた**後**に send で届ける。Scintilla は Enter・Tab を `WM_KEYDOWN` で、確定を `WM_IME_COMPOSITION` で処理するので、改行・タブが語の前に入る。また T005 以前（Test 段 TRUE・本番段 FALSE）では、CUAS の `ImmProcessKey` が Test 段の TRUE を見て `WM_KEYDOWN` の wParam を `VK_PROCESSKEY`（0xE5）に書き換え、本番段の FALSE では元のキーが戻らない（1回目の手確認の否の原因、TextVN の classic Notepad の実測と同じ）。

利用者の裁定（2026-12-11、原文）「(1) 案B を実装するが、corvusSKKのIMM32用実装とか参考にならんだろうか」。CorvusSKK は Enter を確定だけにする型（案D と同じ）で参考にならない。SYNTHESIS の Settled「IMM32 互換の文脈のキーの返し方（案B）」: CUAS の文脈（`ITfContext::GetStatus` の `TF_SS_TRANSITORY` と CUAS の文書の見分け）に限り、libsekka が「確定してから素通し」と判定したキーは Test 段・本番段とも食べ（Test 段 TRUE、本番段で確定を書いて TRUE）、確定の後に元のキー（`WM_KEYDOWN`・`WM_KEYUP`）を同じスレッドのフォーカス窓へ `PostMessageW` で返す。確定の結果のメッセージ（CUAS が send で届ける）の後ろにキーが並ぶようにする。それ以外の文脈（メモ帳・Edge・ストアアプリ）は従来どおり Test 段 TRUE・本番段 FALSE。program SYNTHESIS「キーを送り返せないことへの対応」の決め（キーを注入しない）を、この文脈と同じプロセスの窓への post に限って改める。SendInput は使わない。案A はこの決定で置き換える。

この task は T005 の案A の仕組み（Test 段で処理する道）を取り除いて案B に置き換えるので、`supersedes: [T005]`（T005 の Verify は `PostMessage` を禁じ、案A の `cuas_` のテストを求めるので、置き換えの後は通らない）。T005 の CUAS の見分け（`windows-sekka/tip/src/transitory.rs` の `is_transitory`・`is_cuas`・`CompartmentValue`、`windows-sekka/tip/src/tsf/mod.rs` の `is_cuas_context`・`emulated_document`）は残す。

## Approach

- 判断は純粋な関数（どの platform でもコンパイルされ、Linux で単体テストが走る）に置く:
  - `windows-sekka/tip/src/transitory.rs`: 案A の `TestAnswer::ProcessNow`・`test_answer` の「Test 段で処理する」答えを取り除き、本番段の答え方の判断に置き換える。満たすこと: CUAS の文脈の key down で、Test 段が TRUE を返し（サーバの verdict が `Eat` か `CommitThenForward`、またはサーバに届かずプリエディットがある）、本番段の結果が「確定を書いて素通し」（`KeyAction.eaten == false`。libsekka の `CommitThenForward` と、サーバに届かないときの `fall_back` の確定の両方。どちらも Test 段 TRUE・本番段 FALSE の形で、CUAS では元のキーが失われる）のとき、本番段は食べて（TRUE）元のキーを返す。CUAS でない文脈・key up（下の key up の扱いを除く）・Eat のキー・Test 段が FALSE のキー（`Pass`）は T005 以前の答えのまま（Test 段は CUAS でも verdict どおり、本番段は `eaten` どおり）。`VK_PACKET`（`SendInput` の `KEYEVENTF_UNICODE` の文字、lParam で文字を運ぶので post で作り直せない）と修飾キーだけのキーは返さず、従来の答えにする。単体テストは名前を `cuas_` で始め、4つ以上（CUAS の確定してから素通しの key down は食べて返す、fall_back の確定も同じ、CUAS の Eat・Pass・VK_PACKET は変わらない、CUAS でない文脈は全部 T005 以前のまま）。T005 の CUAS の見分けのテスト（`cuas_needs_both_…`・`cuas_is_false_when_…`・`cuas_compartment_guid_is_mozcs`）は残してよい。
  - 新しい `windows-sekka/tip/src/replay.rs`（`windows-sekka/tip/src/lib.rs` に `pub mod replay;`、crate の説明の判断の層の一覧に足す）: 返すメッセージの組み立てと、返す途中のキーの見分け。少なくとも:
    - メッセージの組み立て: 元のキーの `KeyInput`（`vk`・`scan_code`・`extended`・`modifiers`・`is_release`）から、`(message, wParam, lParam)` を作る。key down は `WM_KEYDOWN`（Alt が押されているときは `WM_SYSKEYDOWN`）、key up は `WM_KEYUP`（Alt のときは `WM_SYSKEYUP`）。wParam は元の VK。lParam はビット 0〜15 が繰り返し回数 1、16〜23 がスキャンコード、24 が拡張キー、29 が Alt（context code）、30 が前の状態（key down は 0、key up は 1）、31 が遷移の状態（key down は 0、key up は 1）。
    - 返す途中の見分け: 返すと決めたキーを覚え、post したキーが何かの経路で TIP のキーの sink にもう一度来たとき（TSF が post したキーを新しいキーとして Test 段・本番段に渡したとき）、サーバに `TestKey`・`ProcessKey` を送らず FALSE で素通しする（二重の変換・確定をしない）。届け終わったら忘れる（同じ VK を後で打ったら普通に処理する）。
    - 単体テストは名前を `replay_` で始め、4つ以上（Enter・Tab の key down と key up の lParam の各ビット、Alt のときの `WM_SYSKEYDOWN`・ビット 29、拡張キーのビット 24、`VK_PACKET` と修飾キーは返さない、返す途中のキーがもう一度来たら素通しでサーバに送らない・届け終わったら普通に戻る）。
- `windows-sekka/tip/src/client.rs`: 案A の `test_key_in` の「Test 段で処理する」道・`TestOutcome::Processed`・`defer`・`take_deferred`・`deferred` の預かり（同期の書き込みの失敗の予備）を取り除く（Test 段で処理しないので要らない）。Test 段の答えは CUAS でも T005 以前の `test_key` のまま。本番段（`process_key`）は、CUAS の文脈かどうかを受け取り（形は coder が決める）、上の判断で「食べて返す」ときは、`KeyAction` に返すキーを載せる（`eaten: true` と返すキー〔`KeyInput`〕、形は coder が決める）。確定の中身・表示は libsekka の答えのまま。`tested`（同じキーの本番段は再接続の予算を使わない）を壊さない。返す途中のキーの見分け（`windows-sekka/tip/src/replay.rs`）を Client が持つか TSF の層が持つかは coder が決めるが、Linux の `windows-sekka/tip/tests/client.rs` から確かめられる形にする。
- 新しい `windows-sekka/tip/src/tsf/replay_window.rs`（Windows だけ、`windows-sekka/tip/src/tsf/mod.rs` の `mod`）: TIP のスレッドのメッセージ専用窓（`HWND_MESSAGE` を親にした窓、クラスは popup と同じく自分のモジュールで登録し、`DllCanUnloadNow`・`Deactivate` で片付ける）。本番段で「食べて返す」と決めたら、`GetFocus()` の窓（同じスレッドの窓。`GetWindowThreadProcessId` で今のスレッドと確かめる）を覚え、メッセージ専用窓に自分宛ての post を1回以上経由させてから、その窓へ `PostMessageW` で元の `WM_KEYDOWN`（または `WM_SYSKEYDOWN`）を返す。満たすこと:
  - **順序**: 返したキーは、CUAS が届ける確定の結果（`WM_IME_COMPOSITION` GCS_RESULTSTR・`WM_IME_CHAR`・`WM_IME_ENDCOMPOSITION`、send で届く）より後に窓に配られる。経由の回数（TextVN の `windows-sekka/tip/src/replay.rs` は数回）とその理由は coder が決めてコードのコメントに書く。作者が診断アプリ（`sekka-imm-probe.exe` x86）で見て確かめる（T009 の手順書の M025-IMM-3・M025-IMM-4）。
  - **二重にしない**: アプリは元のキーの down と up をちょうど1組だけ見る。key down は `VK_PROCESSKEY` に置き換わった元の `WM_KEYDOWN` の代わりに返す1つだけ。key up は、ハードウェアの `WM_KEYUP` をそのまま素通しするか（Test 段が FALSE なら CUAS は置き換えない）、食べて返すかを coder が決めるが、返した key down の後に元の VK の `WM_KEYUP` がちょうど1つ届き、key down より先に届かないこと（key up を返すときも同じ経由を通し、down の後に並べる）。
  - フォーカス窓が無い（`GetFocus` が NULL）か、ほかのスレッドの窓のときは、食べずに従来の答え（本番段 FALSE）にする（黙ってキーを失わない）。返すまでの間に窓が無くなった（`IsWindow` が偽）ときは何もしない。`Deactivate` のときに返す途中のキーがあれば、捨てずにその時点で返す。
  - `SendInput`・`keybd_event`・`SendMessage`・`PostThreadMessage` でキーを送らない（同じプロセスの窓への `PostMessageW` だけ、Settled の案B）。
  - Windows の CI で走るテスト（`#[cfg(test)]`、tsf の中なので Windows だけ）を1つ以上、名前を `replay_` で始めて置く: このスレッドに隠れた窓を作り、返す仕組みにキーを預けた直後にその窓へ別のメッセージ（CUAS の確定の結果の代わり）を `PostMessageW` で積み（`SendMessage` は上の禁止の grep に当たるので、テストでも使わない）、メッセージを回して、返したキーがその後に1組（down・up）だけ届くことを確かめる。
- `windows-sekka/tip/src/tsf/mod.rs`: `test_key` は CUAS でも Test 段で処理しない（案A の `process_now` を取り除く）。`process_key` は key down で CUAS の文脈か（T005 の `is_cuas_context`）を読み、Client の答えが「食べて返す」なら、確定を今のとおり `write`（`TF_ES_SYNC | TF_ES_READWRITE`）で書き、`present` し、`replay_window` にキーを預けて TRUE を返す。書き込みが失敗したとき（`write` の `Err`）は、今と同じくエラーを返し、キーは返さない（確定と返すキーの順を崩さない）。`finish_composition` などの案A の預かりの扱いを取り除く。`windows-sekka/tip/src/tsf/keys.rs` の `collect` が返すキーを作るのに要る値（lParam の拡張キー・Alt）を運ぶ形に変えてよい。
- 変えないこと: CUAS でない文脈（Win11 のメモ帳・Edge・ストアアプリの付箋）の Test 段・本番段の答え、Eat のキー、クリック、単語登録の表示（T003）、フォーカスの移動、サーバの起こし方、プロトコル（版 3 のまま）、サーバ、libsekka、C ABI。変換の判断を TIP に持たない（「確定してから素通し」かどうかは libsekka の verdict のまま。TIP が決めるのは、Test 段 TRUE・本番段 FALSE の形のキーを CUAS でどう届けるかだけ。CHARTER veto 3、憲章の責務分離）。
- `unsafe` は Win32・COM の FFI の呼び出し（`CreateWindowExW`・`RegisterClassW`・`PostMessageW`・`GetFocus`・`GetWindowThreadProcessId`・`IsWindow`・`DestroyWindow`・`GetStatus` など）だけで、各ブロックの直前に安全である条件を書いた `// SAFETY:` を付ける（憲章 I）。COM のメソッドは今の `guard` でパニックを失敗の HRESULT に変える。メッセージ専用窓の窓プロシージャもパニックを外へ出さない（`catch_unwind` などで捕まえ、`DefWindowProcW` に回す）。
- `windows-sekka/tip/tests/client.rs`: 案A の `cuas_` のテストと helper（`cuas_test_stage`・`TestWrite`・`cuas_write_failure` など、`test_key_in`・`TestOutcome::Processed`・`defer` を使うもの）を案B の形に置き換える。実のサーバ（プロセス内と、Windows では実のパイプの `sekka-server.exe`、今の `_in_process`・`_over_the_pipe` の対の形）で、CUAS の文脈の Test 段・本番段と「返したキーがアプリに届く」ことを真似る。名前は `cuas_` で始め、プロセス内の版は `_in_process` で終える。少なくとも次の4種（プロセス内）と、そのうち2つ以上の `_over_the_pipe` の版:
  - `cuas_eat_and_return_…`: `Kanji` + Ctrl-J の後の Enter が、Test 段 TRUE、本番段で 漢字 の確定を書いて TRUE（食べる）、返すキーが Enter（key down）。返したキーを文書に入れると「漢字」の後に改行の順。Tab でも同じ（タブ文字1つ）。
  - `cuas_following_…`: 返したキーがもう一度 TIP のキーの sink に来ても、サーバに送らず素通しし、確定が二重にならない。元のキーの key up が1つだけアプリに届く（文書の模型でキーの down・up を数える）。
  - `cuas_other_contexts_…`: CUAS でない文脈では T005 以前のまま（Test 段 TRUE・本番段で確定して FALSE、返さない）、CUAS でも `Eat` のキー（Ctrl-J など）と `Pass` のキーは変わらない。
  - `cuas_server_lost_…`: CUAS でサーバに届かず、プリエディットがあるとき、本番段は今の fall_back の確定を書いて、キーを食べて返す（キーを失わない）。プリエディットが無いときは Test 段 FALSE のまま。
  - 既存のテスト（`e1_`・`registration_`・`view_`・`state_`・`guide_`・`click_`・`e14_version_`・`commit_then_forward_tab_` ほか、CUAS でない文脈のもの）は変えずに通す。
- 禁止の grep（wave 2 の T003 の Verify と同じ）を壊さない: `tip/src` に `println!`・`eprintln!`・`std::fs`・`OutputDebugString`・ネットワーク・DPI の宣言を足さない、`register.rs` のほかでレジストリの API を使わない、`windows-sekka/tip/src/client.rs` で候補を並べ替えない。
- judgment の禁止（最終レビューがコードで確かめる）:
  - N2（SC2）Must not「登録した語・読み・打鍵をファイル・ログ・ネットワークに出す」。Detail「TIP とサーバに、ユーザー辞書（sled）への書き込みとパイプ以外の出力（ログ・ファイル・ネットワーク）が無いことを最終レビューが確かめる（M023・M024 の N2 を引き継ぐ）」。返すキーは同じプロセスの窓へのメッセージで、ファイル・ログ・ネットワークではない。
  - N4（SC2）Must not「ストアアプリの中の TIP がファイルやレジストリを読み書きする（パッケージごとの振り替えに当たる）」。Detail「TIP に辞書・設定のファイルとレジストリの読み書きが無い（全部サーバ側）ことを最終レビューがコードで確かめる（SYNTHESIS の 32 ビット・ストアアプリの決定）。x86 の TIP が `%ProgramW6432%` の環境変数を読むのは除く」。
  - N1（SC1）Must not「登録中の候補ウィンドウが候補を並べ替える・絞り込む・省く（libsekka の結果を改変する）」。Detail「TIP とサーバが登録の段の候補・ページ・ラベル・読み・プロンプト・語を libsekka の関数の結果のまま写し、並べ替え・絞り込み・独自の文言のコードが無いことを最終レビューがコードで確かめる（憲章 III、CHARTER veto 3）」。この task はキーの届け方を変えるだけで、確定の中身は libsekka のまま。
- 危険（CI では確かめられない、作者の3回目の手確認で確かめる）: (1) 経由の回数が足りず、返したキーが確定の結果より先に配られる（案A と同じ「改行＋漢字」）。(2) `GetKeyState` と返したキーのずれ（修飾キーを離した後に配られる）。(3) アクセラレータ（`TranslateAccelerator` は post したキーにも効く）。(4) TSF の hook が post したキーを新しいキーとして TIP に渡す（返す途中の見分けで素通しする）。

## Interface contract

- None

## Intent coverage

- SC3

## Acceptance criteria

1. SC3（Notepad++ の 32 ビット版の打鍵表と素通しのキー、INTENT C3、SYNTHESIS の Settled「IMM32 互換の文脈のキーの返し方（案B）」）: CUAS の文脈（T005 の `TF_SS_TRANSITORY` かつ compartment `{A94C5FD2-C471-4031-9546-709C17300CB9}` の `VT_I4` のビット `0x01`）でだけ、Test 段 TRUE・本番段で確定を書いて素通しになる key down（libsekka の `CommitThenForward` と、サーバに届かないときのプリエディットの確定）を、Test 段 TRUE・本番段で確定を書いて TRUE（食べる）にし、元のキーを同じスレッドのフォーカス窓へ `PostMessageW` で返す。返したキーはメッセージ専用窓（`HWND_MESSAGE`）を1回以上経由して、CUAS が send で届ける確定の結果より後に配られる（作者が診断アプリで見る順: Enter の押下に `WM_KEYDOWN vk=0xE5 VK_PROCESSKEY`、確定の結果の `WM_IME_COMPOSITION … GCS_RESULTSTR`・`WM_IME_CHAR`・`WM_IME_ENDCOMPOSITION`、その後に `WM_KEYDOWN vk=0x0D VK_RETURN` が1つと `WM_KEYUP vk=0x0D VK_RETURN` が1つ）。Test 段で本番の処理をする案A の道（`ProcessNow`・`TestOutcome::Processed`）は無い。CUAS でない文脈は T005 以前の答え（Test 段 TRUE・本番段 FALSE、返さない）のまま。
2. 判断とメッセージの組み立ては純粋な関数で、Linux で走る単体テストがある: `windows-sekka/tip/src/transitory.rs` の `cuas_` が4つ以上、`windows-sekka/tip/src/replay.rs` の `replay_` が4つ以上（lParam のビット 0〜15・16〜23・24・29・30・31、`WM_KEYDOWN`・`WM_KEYUP`・`WM_SYSKEYDOWN`・`WM_SYSKEYUP` の選び方、返す VK・返さない VK〔`VK_PACKET`・修飾キー〕、返す途中のキーがもう一度来たらサーバに送らず素通し）。`windows-sekka/tip/tests/client.rs` の `cuas_` のテスト（プロセス内に `eat_and_return`・`following`・`other_contexts`・`server_lost` の4種、`_over_the_pipe` の版2つ以上）が、確定の後に返したキーが文書に入る順、二重にならないこと（down・up がちょうど1組、確定が1回）、ほかの文脈と Eat・Pass のキーが変わらないこと、サーバに届かないときもキーを失わないことを確かめる。Windows の CI で走る `replay_` のテスト（tsf の中）が、実のメッセージ専用窓と隠れた窓で、返したキーが先に積んだメッセージの後に1組だけ届くことを確かめる。
3. キーの送り方は同じプロセスの窓への `PostMessageW` だけ: `tip/src` に `SendInput(`・`keybd_event(`・`SendMessage…(`・`PostThreadMessage…(` の呼び出しが無い。追加の `unsafe` ブロックはどれも Win32・COM の FFI の呼び出しで、直前に `// SAFETY:` がある。プロトコル・サーバ・libsekka は変わらない。既存の TIP のテストと禁止の grep（T003 の Verify）、x86_64 と i686 の Windows のターゲットの clippy が通る。

## Verify

```bash
set -e; export LC_ALL=C; test -f windows-sekka/tip/src/replay.rs && test -f windows-sekka/tip/src/tsf/replay_window.rs && grep -qE '^pub mod replay;' windows-sekka/tip/src/lib.rs && grep -qE '^pub mod transitory;' windows-sekka/tip/src/lib.rs && grep -rqF 'TF_SS_TRANSITORY' windows-sekka/tip/src/tsf windows-sekka/tip/src/transitory.rs && grep -rqiE 'a94c5fd2' windows-sekka/tip/src && grep -qF 'PostMessageW' windows-sekka/tip/src/tsf/replay_window.rs && grep -qF 'HWND_MESSAGE' windows-sekka/tip/src/tsf/replay_window.rs && grep -qE 'fn replay_[a-z0-9_]*\(' windows-sekka/tip/src/tsf/replay_window.rs && test -z "$(grep -rnE 'ProcessNow|TestOutcome::Processed' windows-sekka/tip/src windows-sekka/tip/tests)" && test -z "$(grep -rnE 'SendInput\(|keybd_event\(|SendMessage[AW]?\(|PostThreadMessage[AW]?\(' windows-sekka/tip/src)" && test -z "$(grep -rnE 'println!|eprintln!|print!|dbg!|std::fs|OutputDebugString|TcpStream|UdpSocket' windows-sekka/tip/src)" && test -z "$(grep -rlE 'RegSetValue|RegCreateKey|RegOpenKey|RegQueryValue|RegGetValue|RegDeleteKey|RegDeleteTree' windows-sekka/tip/src | grep -v 'windows-sekka/tip/src/register.rs')" && [ "$(grep -cE 'fn cuas_[a-z0-9_]*_over_the_pipe\(' windows-sekka/tip/tests/client.rs)" -ge 2 ] && git diff --quiet 1b25f3307bc63c315d7e5a6c95a96df44382f93e -- libsekka && nix develop --command bash -c 'set -euo pipefail; export CARGO_NET_OFFLINE=true; cd windows-sekka; cargo fmt --all --check; cargo clippy --offline --locked --workspace --all-targets -- -D warnings; cargo clippy --offline --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings; cargo clippy --offline --locked -p sekka-tip --lib --target i686-pc-windows-msvc -- -D warnings; cargo test --offline --locked -p sekka-tip; U="$(cargo test --offline --locked -p sekka-tip --lib -- --list 2>/dev/null)"; n="$(printf "%s\n" "$U" | grep -cE "^transitory::(tests::)?cuas_[A-Za-z0-9_]*: test$" || true)"; [ "$n" -ge 4 ] || { echo "expected at least 4 cuas_ unit tests in transitory.rs, got $n"; exit 1; }; r="$(printf "%s\n" "$U" | grep -cE "^replay::(tests::)?replay_[A-Za-z0-9_]*: test$" || true)"; [ "$r" -ge 4 ] || { echo "expected at least 4 replay_ unit tests in replay.rs, got $r"; exit 1; }; T="$(cargo test --offline --locked -p sekka-tip --test client -- --list 2>/dev/null)"; for k in eat_and_return following other_contexts server_lost; do printf "%s\n" "$T" | grep -qE "(^|::)cuas_${k}[A-Za-z0-9_]*_in_process: test$" || { echo "missing cuas_${k}..._in_process"; exit 1; }; done; for p in e1_ registration_ view_ state_ guide_ click_ e14_version_ commit_then_forward_tab_; do printf "%s\n" "$T" | grep -qE "(^|::)${p}[A-Za-z0-9_]*: test$" || { echo "existing tip test $p lost"; exit 1; }; done'
```
<!-- CUAS の実の経路（ImmProcessKey と msctfime）は CI でも手元でも走らない。純粋な判断とメッセージの組み立ての単体テスト、実のサーバに対する Client の Test 段・本番段の扱い（プロセス内、Windows の CI では実のパイプ）、Windows の CI の実のメッセージ専用窓の replay_ のテストで確かめ、順序が効いたかは作者の3回目の手確認（T009 の手順書の行、T010 の記録）。T005 の Verify（PostMessage の禁止・案A の cuas_ のテスト）は supersedes で退き、この Verify が T005 の files（transitory.rs・lib.rs・client.rs・tsf/mod.rs・tsf/edit.rs・Cargo.toml・tests/client.rs）の置き換えの振る舞いを見る。T003 の Verify は files の重なりで landing に走る。 -->

Heavy: yes

## Log

- 2026-12-11 — created by planner（build-repair、案A の手確認の否と利用者の裁定 2026-12-11「(1) 案B を実装する」、SYNTHESIS の Settled「IMM32 互換の文脈のキーの返し方（案B）」）
- 2026-12-11 — coder build_T008: 案A（`TestAnswer::ProcessNow`・`test_key_in`・`TestOutcome`・`defer`/`take_deferred`/`deferred`）を取り除き案B を実装。`transitory.rs` は `real_answer`（CUAS・Test 段 TRUE・key down・返せるキーで本番段が素通しのとき `EatAndReturn`）と `cuas_` 単体テスト（新4つ＋見分けの既存3つ）。新しい `replay.rs`（`key_message`〔lParam のビット 0〜15・16〜23・24・29・30・31、`WM_SYS…` は Alt かつ Ctrl なし〕、`is_returnable`〔`VK_PACKET`・`VK_PROCESSKEY`・修飾キーは返さない〕、`ReplayTracker`〔返す途中のキーは `Returning` でサーバに送らず素通し、返した down の key up は `HeldRelease` でサーバに送らず食べて down の後ろに返す、`delivered` で忘れる〕、`replay_` 単体テスト6つ）。`client.rs` は `process_key_in(key, cuas)`・`KeyAction.returned`・`delivered`、`tested` に Test 段の答えを持たせる。新しい `tsf/replay_window.rs`（`HWND_MESSAGE` のメッセージ専用窓、`HOPS`=3 回自分へ post してから `PostMessageW` でフォーカス窓へ返し、その後の `WM_FORGET` で `delivered`、`GetFocus`＋`GetWindowThreadProcessId` で同じスレッドを確かめる、`IsWindow` が偽なら何もしない、`close` で待ちのキーをその場で post、窓プロシージャは `catch_unwind`、Windows の CI の `replay_` テスト1つ）。`tsf/mod.rs` は Test 段を T005 以前に戻し、本番段で CUAS かつ同じスレッドのフォーカス窓があるときだけ `process_key_in(.., true)`、書き込み成功の後に `give_back`、書き込み失敗はエラーで返しキーは返さない、`shut_down` で `replay_window::close`。`dll.rs` の `DllCanUnloadNow` で窓のクラスを片付ける。`tests/client.rs` の `cuas_` を案B の形に置き換え（`eat_and_return`・`following`・`other_contexts`・`server_lost` の `_in_process`、前3つの `_over_the_pipe`、サーバへのキーを数える `Counted` の Connector）。`edit.rs`・`keys.rs`・`Cargo.toml` は変更なし（Alt は `KeyInput.modifiers`、`Win32_System_Threading` は workspace の features にある）。
- 2026-12-11 — coder build_T008 Verify: `dispatch_driver.py verify --task-id T008` pass（exit 0）。手元: `cargo fmt --all --check` 0、`cargo clippy --workspace --all-targets -D warnings` 0（host・x86_64-pc-windows-msvc）、`-p sekka-tip --lib --target i686-pc-windows-msvc` 0、`cargo test --workspace` 0。Windows の CI でだけ走るもの（`tsf/replay_window.rs` の `replay_` テスト、`_over_the_pipe` の `cuas_` テスト）と、順序が実際に効くか（作者の診断アプリでの3回目の手確認）は未確認。
- 2026-12-11 — orchestrator Verify (sidecar gsd-path-verify/task-t008-verify): pass, exit 0; output tail:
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
     Compiling sekka-protocol v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t008-verify/windows-sekka/protocol)
     Compiling sekka-tip v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t008-verify/windows-sekka/tip)
     Compiling sekka v0.14.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t008-verify/libsekka)
     Compiling sekka-server v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t008-verify/windows-sekka/server)
      Finished `test` profile [unoptimized + debuginfo] target(s) in 2.48s
       Running unittests src/lib.rs (target/debug/build/sekka-tip/8688f9b71cb27f10/out/sekka_tip-8688f9b71cb27f10)
       Running tests/client.rs (target/debug/build/sekka-tip/623a9c1b41371046/out/client-623a9c1b41371046)
     Doc-tests sekka_tip
  ```
- 2026-12-11 — orchestrator regression Verify of T003 (sidecar gsd-path-verify/task-t008-verify): pass, exit 0; output tail:
  ```
     Compiling sekka-testsupport v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t008-verify/windows-sekka/testsupport)
     Compiling sekka-tsf-testhost v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t008-verify/windows-sekka/tsf-testhost)
     Compiling sekka-protocol v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t008-verify/windows-sekka/protocol)
     Compiling sekka-server v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t008-verify/windows-sekka/server)
      Finished `test` profile [unoptimized + debuginfo] target(s) in 0.36s
       Running unittests src/main.rs (target/debug/build/sekka-imm-probe/522908e9cb110b15/out/sekka_imm_probe-522908e9cb110b15)
       Running unittests src/lib.rs (target/debug/build/sekka-protocol/e8f16109216e55ed/out/sekka_protocol-e8f16109216e55ed)
       Running unittests src/lib.rs (target/debug/build/sekka-server/679ba8de48de48fa/out/sekka_server-679ba8de48de48fa)
       Running unittests src/main.rs (target/debug/build/sekka-server/2361fe5062ebf1b7/out/sekka_server-2361fe5062ebf1b7)
       Running tests/appcontainer.rs (target/debug/build/sekka-server/7a751d3c8a9dd011/out/appcontainer-7a751d3c8a9dd011)
       Running tests/candidates.rs (target/debug/build/sekka-server/f13a5b3b315cb323/out/candidates-f13a5b3b315cb323)
       Running tests/registration.rs (target/debug/build/sekka-server/e4b877a360a36d51/out/registration-e4b877a360a36d51)
       Running tests/sessions.rs (target/debug/build/sekka-server/155a159480f15630/out/sessions-155a159480f15630)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/8688f9b71cb27f10/out/sekka_tip-8688f9b71cb27f10)
       Running tests/client.rs (target/debug/build/sekka-tip/623a9c1b41371046/out/client-623a9c1b41371046)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_tip
  ```
- 2026-12-11 — orchestrator regression Verify of T005 retired: superseded by T008
