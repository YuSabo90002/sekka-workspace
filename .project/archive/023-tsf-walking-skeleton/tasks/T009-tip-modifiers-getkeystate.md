---
id: T009
title: TIP の修飾の読み取りを GetKeyState に替え、Linux の回帰テストとテスト用ホストの SendInput の Ctrl+J と失敗の診断を足す
wave: 5
deps: [T005, T006, T008]
status: done
agent: build_T009
base: 1d3f03ce9389d558e2ee56fbbc9f0d5b3bc62a8d
worktree: null
task_branch: null
files:
  - windows-sekka/tip/Cargo.toml
  - windows-sekka/tip/src/lib.rs
  - windows-sekka/tip/src/modifiers.rs
  - windows-sekka/tip/src/tsf/keys.rs
  - windows-sekka/tsf-testhost/Cargo.toml
  - windows-sekka/tsf-testhost/src/main.rs
  - windows-sekka/tsf-testhost/src/script.rs
  - windows-sekka/tsf-testhost/src/host/mod.rs
---

# T009 — TIP の修飾の読み取りを GetKeyState に替え、Linux の回帰テストとテスト用ホストの SendInput の Ctrl+J と失敗の診断を足す

## Context

final review（Reviewed HEAD 1917fe22a881ab8565488a99227e99c5f8fca450）の patch。この task は PATCH-FINDINGS.md の **P001**（final-gap-2.md）・**P004**（FINAL.md SC3）・**P005**（FINAL.md SC5）をまとめて直す。3つは同じ原因（TIP の `keys::collect` が修飾を `GetKeyboardState` の配列だけから読み、メモ帳の中では Ctrl が載らない）と同じファイル（`windows-sekka/tip/src/tsf/keys.rs` ほか）に帰着するので1つの task にした。libsekka の写像（`sekka_keysym_from_windows_key`）と変換キーの判定、辞書サーバは正しく、壊れているのは TIP の収集の段だけ。手確認の手順書（`windows-sekka/docs/manual-check.md`）は T010 が持つので、この task は触らない（修飾の読み取りの比較の記録欄は T010 が足す）。

各 finding の Evidence（verbatim）:

- **P001**（`.project/review/final-gap-2.md`、Risk: TIP が集めた Windows のキー（修飾を含む）が、libsekka の sekka_keysym_from_windows_key と変換キーの判定を通って、メモ帳などの実アプリで Ctrl-J の変換として働くこと）: リスクは実環境で顕在化している。TIP が集めたキーに Ctrl の修飾が載らず（windows-sekka/tip/src/tsf/keys.rs:33-50 が `GetKeyboardState` だけに頼る）、メモ帳で Ctrl-J が変換にならず `j` が入る。Ctrl-S などアプリのショートカットも TIP に食べられる。libsekka の写像と変換キーの判定（Ctrl 付きの入力なら変換する）とサーバは正しく、壊れているのは TIP の収集の段。ゲートの単体・パイプのテストとテスト用ホストは、修飾を最初から正しく渡す（またはスレッドの状態を `SetKeyboardState` で作る）ため、この不具合を通してしまった。TSF テスト用ホストの全失敗（Shift-K が素通し）は別の原因の見込みで、未診断。
- **P004**（`.project/review/FINAL.md`、SC3）: メモ帳で Ctrl-J が `j` になり、4つの打鍵のどれも変換されない（gap 2 blocked）。記録欄の SC3-1〜SC3-4 も空。
- **P005**（`.project/review/FINAL.md`、SC5）: Ctrl-S がメモ帳に届かず `s` として入る。アプリのショートカットが横取りされている（N7）。E7 の記録も無い。

P001 の Fix direction（要約）: (1) 各修飾キーを `GetKeyState`（上位ビット）で読む。`GetKeyboardState` を使い続ける場合も、先に `GetKeyState` を呼んでスレッドの状態を同期させ、得た Ctrl/Alt の状態で `ToUnicodeEx` 用の配列を作り直す。(2) 読み取りを差し替えられる関数に分け、Linux でも走る単体テストで「Ctrl が読み取り関数で立っているとき CTRL が入る」ことを確かめる。テスト用ホストに `SetKeyboardState` ではなく `SendInput` で実の Ctrl+J をメッセージループに流す打鍵を足す。(3) テスト用ホストの Shift-K 素通しは、失敗時にクライアントの接続状態・キーシンクの登録の有無・サーバのプロセスの生死を `[TSF-HOST]` 行に出して原因を分ける。(4) 修正の後の手確認の取り直しは作者の操作（agent の task にしない）。

## Approach

- 修飾の読み取りと `ToUnicodeEx` 用の配列の組み立てを、新しいモジュール `windows-sekka/tip/src/modifiers.rs`（`pub mod modifiers;`、`#[cfg(windows)]` を付けない。`cursor.rs`・`start_policy.rs` と同じく Linux でもビルドとテストが走る純粋な関数）に移す。読み取りは差し替えられる関数（キーの VK から「押されているか」を返す `Fn(u16) -> bool`）で受け、`windows` crate の型に依存しない（VK の値は u16 の定数でモジュール内に持つ）。形は Interface contract のとおり。
- `tsf/keys.rs::collect` は、修飾（Shift・Ctrl・Alt・左右の Win）を `GetKeyState` の上位ビット（`< 0`）で読む関数を `modifiers` に渡して `modifiers` と2つの配列を得る。`GetKeyboardState` は `ToUnicodeEx` に渡す配列の土台（CapsLock などのトグルや他のキー）として呼んでよい（T005 の Verify は `GetKeyboardState` が `windows-sekka/tip/src` にあることを見るので、名前は残す）。その場合も `GetKeyState` を先に呼び、修飾の各バイト（`VK_SHIFT`/`VK_LSHIFT`/`VK_RSHIFT`/`VK_CONTROL`/`VK_LCONTROL`/`VK_RCONTROL`/`VK_MENU`/`VK_LMENU`/`VK_RMENU`）は `GetKeyState` の結果で上書きする。Ctrl を外した `ch_plain` 用の配列の作り方（Ctrl と Alt の各バイトを 0）は今のまま。`VK_PACKET` の扱い・`KeyInput` の形・プロトコルは変えない。
- 回帰テスト（`modifiers.rs` の `#[cfg(test)]`、名前の接頭辞 `ctrl_from_key_state_`）: 土台の配列が全部 0（`GetKeyboardState` が Ctrl を知らない、メモ帳で起きた状態）でも、読み取り関数で Ctrl が立てば、`modifiers` に CTRL（0x4）が入り、`ToUnicodeEx` 用の配列の `VK_CONTROL` が 0x80、`ch_plain` 用の配列の `VK_CONTROL`/`VK_LCONTROL`/`VK_RCONTROL` が 0 になることを確かめる。Shift・Alt・Win も同じ形で1つずつ。`ch=0x0A`（`ToUnicodeEx` の結果）は Windows でしか出ないので、テスト用ホストの SendInput の打鍵で見る。
- テスト用ホスト（`windows-sekka/tsf-testhost`）: 既存の `ITfKeystrokeMgr` で流す 5 回の run と `[TSF-HOST] run <n>`・`[TSF-HOST] summary` の行の形は変えない。そのうえで、`SetKeyboardState` を使わず `SendInput` で実の `Kanji` + Ctrl+J（Ctrl の押下 → J → 離し）と Enter を、テスト用ホストのウィンドウを前面にしてメッセージループ（`pump`）に流す打鍵の組を足し、Ctrl-J の後に文書が `漢字` でかつ composition が開いていること、Enter の後に閉じていることを確かめる。その結果は別の行 `[TSF-HOST] sendinput <n>: ok|fail <理由>` に出し、summary の数に含める（含め方は `script.rs` の関数で決め、Linux の単体テストで縛る）。前面にできない・`SendInput` が 0 を返すなど環境の理由は、そう分かる理由で fail にする。Ctrl を押した状態の `GetKeyState`・`GetKeyboardState`・`GetAsyncKeyState` の `VK_CONTROL` の値を、SendInput の打鍵の中で1行（`[TSF-HOST] diag ...`）に出す（P001 の (1) の原因の確定の CI 側の材料）。
- 失敗の診断（P001 の (3)）: run が失敗したとき、`[TSF-HOST] diag` で始まる行に、サーバのプロセスが生きているか（`LaunchedServer` の `wait_exit(Duration::ZERO)`）、テスト用ホストから同じ `Endpoint` に Hello が通るか（既存の `hello`）、前面のキーシンクが Sekka か（`ITfKeystrokeMgr::GetForeground` の CLSID と `sekka_tip::CLSID_TEXT_SERVICE` の比較）を出す。行の書式は `script.rs` の純粋な関数で作り、Linux の単体テスト（接頭辞 `diag_line_`）で縛る。
- `windows-sekka/tip/src` に `println!`・`eprintln!`・`dbg!`・`OutputDebugString`・`std::fs` を足さない（T005 の Verify が禁止している）。テスト用ホストは `println!` でよい。`unsafe` は COM・Win32 の境界だけで、各ブロックの直前に `// SAFETY:`。コメントは英語。`#[allow]` には理由のコメント。
- libsekka・fcitx5-sekka・`e2e/`・`windows-sekka/server`・`windows-sekka/protocol`・`windows-sekka/docs`・`.github/workflows/ci.yml` は触らない（判断は libsekka に置く。憲章の責務分離・INTENT の veto）。`windows` crate の feature が足りなければ `windows-sekka/tip/Cargo.toml`・`windows-sekka/tsf-testhost/Cargo.toml` の feature だけを足す（新しい依存の crate は足さない。`Cargo.lock` は変えない）。

- T009 の中だけで使う形（他の task とは受け渡さない）:
  - モジュール `sekka_tip::modifiers`（`windows-sekka/tip/src/modifiers.rs`、全プラットフォーム）。T009 の中だけで使い、他の task とは受け渡さない:
    ```rust
    pub const SHIFT: u32 = 0x1; pub const CTRL: u32 = 0x4; pub const ALT: u32 = 0x8; pub const SUPER: u32 = 0x40;
    /// The modifier mask and the two ToUnicodeEx states (with modifiers, and with Ctrl and Alt cleared)
    pub struct KeyStates { pub modifiers: u32, pub state: [u8; 256], pub plain: [u8; 256] }
    pub fn key_states(base: &[u8; 256], is_down: impl Fn(u16) -> bool) -> KeyStates;
    ```
    修飾のビットの値は今の `keys.rs` と同じ（`KeyInput.modifiers` の意味を変えない）。
  - テスト用ホストの出力の行（作者が手順書の A7 に写す）: 既存の `[TSF-HOST] run <n>: ok|fail <理由>` と最後の `[TSF-HOST] summary ok=<n> fail=<m>` はそのまま。足す行は `[TSF-HOST] sendinput <n>: ok|fail <理由>` と `[TSF-HOST] diag <key>=<value> ...`。summary は最後の行のまま。

## Interface contract

- None

## Intent coverage

- SC3
- SC5

## Acceptance criteria

1. （SC3・SC5、P001・P004・P005）`windows-sekka/tip/src/tsf/keys.rs::collect` が修飾を `GetKeyState` で読み、`sekka_tip::modifiers::key_states` で `modifiers` と `ToUnicodeEx` 用の配列を作る。`GetKeyboardState` の配列に Ctrl が無くても、`GetKeyState` で Ctrl が立っていれば `KeyInput.modifiers` に CTRL が入る。Linux で走る `modifiers.rs` の単体テスト（接頭辞 `ctrl_from_key_state_`）が、土台が全部 0 で読み取り関数だけが Ctrl を立てたときに CTRL・`state[VK_CONTROL]=0x80`・`plain` の Ctrl の各バイト 0 を確かめ、Shift・Alt・Win も確かめる。メモ帳での SC3-1〜SC3-4・SC5-1〜SC5-4・E7 の取り直しは作者の手確認（手順書の記録欄、PR に貼る）が証拠で、この AC の reviewer はコードとテストと Windows の CI のログで判定する。
2. （P001 の (2)）テスト用ホストが `SendInput` で実の `Kanji` + Ctrl+J と Enter を流す打鍵の組を持ち（`SetKeyboardState` を使わない）、結果を `[TSF-HOST] sendinput <n>: ok|fail <理由>` で出して summary に数える。Ctrl を押した状態の `GetKeyState`・`GetKeyboardState`・`GetAsyncKeyState` の値を `[TSF-HOST] diag` の行に出す。結果の書式は `script.rs` の Linux の単体テストで縛る。
3. （P001 の (3)）run・sendinput が失敗したとき、`[TSF-HOST] diag` の行にサーバのプロセスの生死・Hello の可否・前面のキーシンクが Sekka か（`GetForeground`）が出る。書式は `script.rs` の単体テスト（接頭辞 `diag_line_`）で縛る。
4. `windows-sekka` の `cargo fmt --all --check`、ホストと `x86_64-pc-windows-msvc` の `cargo clippy --workspace --all-targets -- -D warnings`、Linux の `cargo test --workspace` が通る。`windows-sekka/tip/src` に `println!` などの出力・`std::fs` が無く、`GetKeyboardState`・`ToUnicodeEx` の名前は残る（T005 の Verify が通る）。
5. `libsekka/`・`fcitx5-sekka/`・`e2e/`・`windows-sekka/server`・`windows-sekka/protocol`・`windows-sekka/docs`・`.github/` と `windows-sekka/Cargo.lock` を変えない。

## Verify

```bash
set -e
export LC_ALL=C && K=windows-sekka/tip/src/tsf/keys.rs && M=windows-sekka/tip/src/modifiers.rs && test -f "$M" && grep -qE '\bGetKeyState\b' "$K" && grep -qE 'modifiers::|key_states' "$K" && grep -qE '^pub mod modifiers;' windows-sekka/tip/src/lib.rs && grep -qE 'pub fn key_states' "$M" && test -z "$(grep -nE '^#\[cfg\(windows\)\]' "$M")" && grep -qE 'fn ctrl_from_key_state_[A-Za-z0-9_]*' "$M" && grep -rqF 'GetKeyboardState' windows-sekka/tip/src && grep -rqF 'ToUnicodeEx' windows-sekka/tip/src && test -z "$(grep -rnE 'OutputDebugString|println!|eprintln!|dbg!|std::fs' windows-sekka/tip/src)" && grep -qE '\bSendInput\b' windows-sekka/tsf-testhost/src/host/mod.rs && grep -qE '\bGetForeground\b' windows-sekka/tsf-testhost/src/host/mod.rs && grep -qE '\bGetAsyncKeyState\b' windows-sekka/tsf-testhost/src/host/mod.rs && grep -qF '[TSF-HOST] sendinput' windows-sekka/tsf-testhost/src/script.rs && grep -qF '[TSF-HOST] diag' windows-sekka/tsf-testhost/src/script.rs && grep -qE 'fn diag_line_[A-Za-z0-9_]*' windows-sekka/tsf-testhost/src/script.rs && git diff --quiet 1917fe22a881ab8565488a99227e99c5f8fca450 -- windows-sekka/Cargo.lock && nix develop --command bash -c 'set -euo pipefail; export CARGO_NET_OFFLINE=true; cd windows-sekka; cargo fmt --all --check; cargo clippy --offline --locked --workspace --all-targets -- -D warnings; cargo clippy --offline --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings; cargo test --offline --locked --workspace; L="$(cargo test --offline --locked -p sekka-tip -- --list 2>/dev/null)"; grep -qE "(^|::)ctrl_from_key_state_[A-Za-z0-9_]*: test$" <<<"$L" || { echo "missing test ctrl_from_key_state_"; exit 1; }; H="$(cargo test --offline --locked -p sekka-tsf-testhost -- --list 2>/dev/null)"; grep -qE "(^|::)diag_line_[A-Za-z0-9_]*: test$" <<<"$H" || { echo "missing test diag_line_"; exit 1; }'
```
<!-- 修正を飛ばすと modifiers.rs・GetKeyState・SendInput・diag の行・テストの名前のどれかが無く落ちる。メモ帳での Ctrl-J・Ctrl-S と SendInput の Ctrl+J の合否は Windows でしか見られず、作者の手確認の記録と PR の CI の windows-sekka-tsf ジョブ（continue-on-error の spike）の [TSF-HOST] の行が証拠。 -->

Heavy: yes

## Log

- 2026-12-08 — created by planner (final-review patch mode, findings P001・P004・P005)
- 2026-12-08 — build_T009: 実装。`windows-sekka/tip/src/modifiers.rs` を新設（全プラットフォーム、`key_states(base, is_down)` が修飾の各バイトを読み取り関数で上書きしトグルのビットは保つ、`plain` は Ctrl・Alt の6バイトを 0、回帰テスト `ctrl_from_key_state_*` 4件）。`tsf/keys.rs::collect` は11の修飾キーを先に `GetKeyState`（`< 0`）で読み、その後に `GetKeyboardState` を土台として `key_states` に渡す（`ToUnicodeEx`・`VK_PACKET`・`KeyInput` の形は不変）。テスト用ホストは既存の5回の run を保ったまま、`SendInput` で実の `Kanji` + Ctrl+J と Enter を前面にした窓のメッセージループに流す `[TSF-HOST] sendinput <n>` を3回足し（前面にできない・`SendInput` の挿入数の不足は `environment:` で始まる fail）、Ctrl 押下中に `GetKeyState`・`GetKeyboardState`・`GetAsyncKeyState` の VK_CONTROL を `[TSF-HOST] diag when=ctrl-held ...` に出す。run・sendinput の失敗の後に `[TSF-HOST] diag server_alive=… hello=… foreground_sink=…`（`wait_exit(ZERO)`・同じ Endpoint への Hello・`GetForeground` と `CLSID_TEXT_SERVICE` の比較）を出す。summary は両方を数える（`script.rs` の `summary_line(runs, sendinputs)`、テスト `sendinput_lines_are_counted_in_the_summary`・`diag_line_*` 3件）。Cargo.toml は feature の追加不要で変更なし。Verify（dispatch_driver verify）: pass（exit 0、証拠ではない）。
- 2026-12-08 — orchestrator Verify (sidecar gsd-path-verify/task-t009-verify): pass, exit 0; output tail:
  ```
     Compiling sled v0.34.7
     Compiling serde v1.0.229
     Compiling serde_json v1.0.157
     Compiling sekka-protocol v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t009-verify/windows-sekka/protocol)
     Compiling sekka-tip v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t009-verify/windows-sekka/tip)
     Compiling sekka v0.13.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t009-verify/libsekka)
     Compiling sekka-server v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t009-verify/windows-sekka/server)
      Finished `test` profile [unoptimized + debuginfo] target(s) in 2.41s
       Running unittests src/lib.rs (target/debug/build/sekka-protocol/e8f16109216e55ed/out/sekka_protocol-e8f16109216e55ed)
       Running unittests src/lib.rs (target/debug/build/sekka-server/30b64744510bfa20/out/sekka_server-30b64744510bfa20)
       Running unittests src/main.rs (target/debug/build/sekka-server/93c21c1418e5fad7/out/sekka_server-93c21c1418e5fad7)
       Running tests/appcontainer.rs (target/debug/build/sekka-server/c8b18bad0f31de6c/out/appcontainer-c8b18bad0f31de6c)
       Running tests/sessions.rs (target/debug/build/sekka-server/293bff806ddf4f34/out/sessions-293bff806ddf4f34)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/97f5abc008f142d4/out/sekka_tip-97f5abc008f142d4)
       Running tests/client.rs (target/debug/build/sekka-tip/c6a8fbcd88229fa3/out/client-c6a8fbcd88229fa3)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_tip
  ```
- 2026-12-08 — orchestrator regression Verify of T005 (sidecar gsd-path-verify/task-t009-verify): pass, exit 0; output tail:
  ```
  running 0 tests
  
  test result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
  
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t009-verify' is dirty
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.02s
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.02s
      Finished `test` profile [unoptimized + debuginfo] target(s) in 0.02s
       Running unittests src/lib.rs (target/debug/build/sekka-protocol/e8f16109216e55ed/out/sekka_protocol-e8f16109216e55ed)
       Running unittests src/lib.rs (target/debug/build/sekka-server/30b64744510bfa20/out/sekka_server-30b64744510bfa20)
       Running unittests src/main.rs (target/debug/build/sekka-server/93c21c1418e5fad7/out/sekka_server-93c21c1418e5fad7)
       Running tests/appcontainer.rs (target/debug/build/sekka-server/c8b18bad0f31de6c/out/appcontainer-c8b18bad0f31de6c)
       Running tests/sessions.rs (target/debug/build/sekka-server/293bff806ddf4f34/out/sessions-293bff806ddf4f34)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/97f5abc008f142d4/out/sekka_tip-97f5abc008f142d4)
       Running tests/client.rs (target/debug/build/sekka-tip/c6a8fbcd88229fa3/out/client-c6a8fbcd88229fa3)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_tip
  ```
- 2026-12-08 — orchestrator regression Verify of T006 (sidecar gsd-path-verify/task-t009-verify): pass, exit 0; output tail:
  ```
  
  ......................................                                   [100%]
  38 passed in 0.12s
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t009-verify' is dirty
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t009-verify' is dirty
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.02s
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.02s
      Finished `test` profile [unoptimized + debuginfo] target(s) in 0.02s
       Running unittests src/lib.rs (target/debug/build/sekka-protocol/e8f16109216e55ed/out/sekka_protocol-e8f16109216e55ed)
       Running unittests src/lib.rs (target/debug/build/sekka-server/30b64744510bfa20/out/sekka_server-30b64744510bfa20)
       Running unittests src/main.rs (target/debug/build/sekka-server/93c21c1418e5fad7/out/sekka_server-93c21c1418e5fad7)
       Running tests/appcontainer.rs (target/debug/build/sekka-server/c8b18bad0f31de6c/out/appcontainer-c8b18bad0f31de6c)
       Running tests/sessions.rs (target/debug/build/sekka-server/293bff806ddf4f34/out/sessions-293bff806ddf4f34)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/97f5abc008f142d4/out/sekka_tip-97f5abc008f142d4)
       Running tests/client.rs (target/debug/build/sekka-tip/c6a8fbcd88229fa3/out/client-c6a8fbcd88229fa3)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_tip
  ```
- 2026-12-08 — orchestrator regression Verify of T008 (sidecar gsd-path-verify/task-t009-verify): pass, exit 0; output tail:
  ```
  running 0 tests
  
  test result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
  
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t009-verify' is dirty
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.02s
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.02s
      Finished `test` profile [unoptimized + debuginfo] target(s) in 0.02s
       Running unittests src/lib.rs (target/debug/build/sekka-protocol/e8f16109216e55ed/out/sekka_protocol-e8f16109216e55ed)
       Running unittests src/lib.rs (target/debug/build/sekka-server/30b64744510bfa20/out/sekka_server-30b64744510bfa20)
       Running unittests src/main.rs (target/debug/build/sekka-server/93c21c1418e5fad7/out/sekka_server-93c21c1418e5fad7)
       Running tests/appcontainer.rs (target/debug/build/sekka-server/c8b18bad0f31de6c/out/appcontainer-c8b18bad0f31de6c)
       Running tests/sessions.rs (target/debug/build/sekka-server/293bff806ddf4f34/out/sessions-293bff806ddf4f34)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/97f5abc008f142d4/out/sekka_tip-97f5abc008f142d4)
       Running tests/client.rs (target/debug/build/sekka-tip/c6a8fbcd88229fa3/out/client-c6a8fbcd88229fa3)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_tip
  ```
