---
id: T011
title: TIP のサーバの起動判定を「AppContainer でなく整合性が Medium 以上」に改め、High（昇格したアプリを含む）の TIP からもサーバを起こす（P002、C3）
wave: 6
deps: [T005, T008]
status: done
agent: build_T011
base: caaa9c9dc8a3e23a5fe2d502581bf4bd14fc98ac
worktree: null
task_branch: null
files:
  - windows-sekka/tip/src/start_policy.rs
  - windows-sekka/tip/src/launch.rs
---

# T011 — TIP のサーバの起動判定を「AppContainer でなく整合性が Medium 以上」に改め、High（昇格したアプリを含む）の TIP からもサーバを起こす（P002、C3）

## Context

final review（Reviewed HEAD c46e51396da34024643d86868ad792d98e0781b1）の patch。この task は PATCH-FINDINGS.md の **P002**（FINAL.md SC6）を直す。今の起動判定 `may_start_server`（`windows-sekka/tip/src/start_policy.rs`）は C1 の E11「サーバを起こすのは Medium の TIP だけ」のとおり、整合性が `MEDIUM_RID..HIGH_RID` の範囲の TIP だけを起こす。UAC が切れた（`EnableLUA=0`）作者の VM では普通に開いたメモ帳の TIP も High で動くので、サーバが起きず SC6-3 が否になった。

INTENT の訂正 **C3**（2026-12-09、verbatim の要旨: 「(b)」の後に「1」）で E11 の裁定が改まった。いったん決めた (b)（昇格の種類が既定なら High でも起こし、Full なら起こさない）は、CorvusSKK との比較の後に利用者の裁定「1」で取り消され、「AppContainer と Low だけ起こさない。Medium と High は昇格の種類を問わず起こす」になった。今の INTENT の E11（verbatim）: 「サーバを起こすのは、AppContainer でなく整合性が Medium 以上の TIP（昇格したアプリの High も含む。C3）。AppContainer・Low の TIP と、整合性を読めないときは起こさない（そこから起こしたサーバは AppContainer・Low の中で動き、ユーザー辞書を書けないため。T003 の spike で子のトークンを確認）。昇格したアプリから起こしたサーバは管理者の権限で動くが、利用者は同じなのでユーザー辞書は同じ場所に保存される。ふだんのサーバの起動はログオン時（M005 の HKLM の Run）で、TIP からの起動は落ちたときの予備。TIP の起動判定の単体テストで縛る」。

したがって**トークンの昇格の種類（`TokenElevationType`）は読まない**。以前のこの task の案（`Elevation` 型・`GetTokenInformation(TokenElevationType)`）は捨てる。

System 以上（`0x4000` 以上）の整合性: INTENT は「Medium 以上」と書くので System 以上も起こす。コードを見ても止める理由は無い。サーバのパイプの名前は起こした側の利用者の SID で決まり（`sekka_protocol::current_user_sid`）、ユーザー辞書の置き場所はサーバの `%APPDATA%`（`windows-sekka/server/src/paths.rs`）なので、SYSTEM のプロセスの TIP が起こしたサーバは SYSTEM 用のサーバとして別に動き、利用者のサーバ・ユーザー辞書には触れない。

整合性が読めないとき: `launch.rs` の `token_level` は `OpenProcessToken`・`GetTokenInformation` のどれかが失敗するか、整合性の SID にサブオーソリティが無いと `None` を返し、`this_process_may_start_server` は `None => false` で起こさない。この形はそのまま残す（E11「整合性を読めないときは起こさない」）。

## Approach

- `windows-sekka/tip/src/start_policy.rs`: `may_start_server(integrity_rid: u32, is_app_container: bool) -> bool` の形（名前・引数・戻り値）は変えず、本体を `!is_app_container && integrity_rid >= MEDIUM_RID` にする。`MEDIUM_RID..HIGH_RID` の範囲（上限）を使わない。純粋な関数のまま（`#[cfg(windows)]` を付けない。Linux でビルドとテストが走る）。`HIGH_RID` の定数はテストで使うなら残してよい。
- 同じファイルのモジュールの doc コメント（今は「must run as the user at medium integrity」「A TIP in an application run as administrator (high integrity) would start an elevated server」「Only a medium-integrity TIP outside any AppContainer starts it」）と `may_start_server` の doc コメントを新しい規則に合わせる（英語）。理由として、AppContainer・Low の TIP が起こしたサーバはその閉じ込めを継いでユーザー辞書を書けないこと、High（管理者として実行したアプリ・UAC が切れた環境の普通のアプリ）の TIP が起こしたサーバは昇格して動くが利用者は同じなのでユーザー辞書は同じ場所であること、ふだんはログオン時に起動し TIP からの起動は予備であることを書く。
- `may_start_server` と `this_process_may_start_server() -> bool` の形は変えず、意味だけが C3 のとおりに変わる（他の task と受け渡す形は無い）。
- `windows-sekka/tip/src/launch.rs`: 直すのは `this_process_may_start_server` の doc コメント（今は「medium integrity and not in an AppContainer」）だけ。「AppContainer でなく整合性が Medium 以上、読めなければ `false`」の意味に直す（英語）。`token_level` と `unsafe` のブロックは変えない。`TokenElevationType` を読まない。新しい `unsafe` を足さない（憲章 原則 I）。
- `e11_` のテスト（`start_policy.rs` の `#[cfg(test)]`）:
  - `e11_a_medium_tip_starts_the_server` は残す（`MEDIUM_RID`・`MEDIUM_PLUS`・`HIGH_RID - 1` が起こす）。
  - `e11_a_high_tip_run_as_administrator_does_not` は消し、`e11_a_high_tip_starts_the_server` に置き換える（`HIGH_RID`・`HIGH_RID + 0x100` が起こす。管理者として実行したアプリも UAC が切れた環境の普通のアプリもこの整合性）。
  - `e11_system_and_above_tips_start_the_server` を足す（`SYSTEM`・`PROTECTED` が起こす）。
  - `e11_low_system_and_untrusted_tips_do_not` は `e11_low_and_untrusted_tips_do_not` に直す（`UNTRUSTED`・`LOW`・`MEDIUM_RID - 1` は起こさない。System・Protected は外す）。
  - `e11_an_app_container_tip_does_not_at_any_level` は残す（`LOW`・`MEDIUM_RID`・`MEDIUM_PLUS`・`HIGH_RID`・`SYSTEM` のどれでも起こさない）。
  - `e11_one_start_per_interval`（`StartThrottle`）は変えない。
- `windows-sekka/tip/src/client.rs`（`ClientConfig.may_start_server: bool`）・`windows-sekka/tip/src/tsf/`・`windows-sekka/tip/tests/`・`windows-sekka/tip/Cargo.toml`・`windows-sekka/Cargo.lock` は触らない。`windows-sekka/tip/src` に `println!`・`eprintln!`・`dbg!`・`OutputDebugString`・`std::fs` を足さない（T005 の Verify）。コメントは英語。
- この task は T005・T008 が持つ `start_policy.rs`・`launch.rs` を変えるので、land の前に T005・T008 の Verify も通る（`fn e11_` があること、`cargo test --workspace`、`--list` の `e11_` など）。

## Interface contract

- None

## Intent coverage

- SC6

## Acceptance criteria

1. （SC6、P002、E11 held-out、INTENT の訂正 C3 による E11 の裁定「1」: サーバを起こすのは AppContainer でなく整合性が Medium 以上の TIP（昇格したアプリの High も含む）。AppContainer・Low の TIP と、整合性を読めないときは起こさない。昇格の種類は見ない）`windows-sekka/tip/src/start_policy.rs` の `may_start_server` が `!is_app_container && integrity_rid >= MEDIUM_RID` を返し、`..HIGH_RID` の上限が無い。`windows-sekka/tip/src/launch.rs` は `TokenElevationType` を読まず、整合性が読めないときは今どおり `false`。Linux で走る `e11_` の単体テストが、Medium・High（`e11_a_high_tip_starts_the_server`）・System 以上は起こす、Low・Untrusted は起こさない、AppContainer はどの整合性でも起こさない、を確かめ、`e11_a_high_tip_run_as_administrator_does_not` は無い。UAC が切れた VM での SC6-1〜SC6-3 の取り直しは、PR の CI の後に作者が直した artifact で行い、手順書の記録欄に書いて PR に貼る作者の記録が証拠（INTENT C2）。この AC の reviewer はコードとテストと Windows の CI のログで判定する。
2. `windows-sekka` の `cargo fmt --all --check`、ホストと `x86_64-pc-windows-msvc` の `cargo clippy --workspace --all-targets -- -D warnings`、Linux の `cargo test -p sekka-tip e11_` が通る。`windows-sekka/tip/src/client.rs`・`windows-sekka/tip/tests/`・`windows-sekka/tip/Cargo.toml`・`windows-sekka/Cargo.lock` は変わらない。両ファイルの doc コメントに「medium integrity だけ」の旧い規則が残らない。

## Verify

```bash
set -e
export LC_ALL=C && P=windows-sekka/tip/src/start_policy.rs && L=windows-sekka/tip/src/launch.rs && ! grep -qF '..HIGH_RID' "$P" && ! grep -qF 'TokenElevationType' "$L" && ! grep -qiE 'Only a medium-integrity|medium integrity and not' "$P" "$L" && test -z "$(grep -nE '^#\[cfg\(windows\)\]' "$P")" && grep -qF 'fn e11_a_high_tip_starts_the_server' "$P" && grep -qF 'fn e11_system_and_above_tips_start_the_server' "$P" && grep -qF 'fn e11_low_and_untrusted_tips_do_not' "$P" && grep -qF 'fn e11_an_app_container_tip_does_not_at_any_level' "$P" && ! grep -qF 'fn e11_a_high_tip_run_as_administrator_does_not' "$P" && test -z "$(grep -rnE 'OutputDebugString|println!|eprintln!|dbg!|std::fs' windows-sekka/tip/src)" && git diff --quiet c46e51396da34024643d86868ad792d98e0781b1 -- windows-sekka/Cargo.lock windows-sekka/tip/Cargo.toml windows-sekka/tip/src/client.rs windows-sekka/tip/tests && nix develop --command bash -c 'set -euo pipefail; export CARGO_NET_OFFLINE=true; cd windows-sekka; cargo fmt --all --check; cargo clippy --offline --locked --workspace --all-targets -- -D warnings; cargo clippy --offline --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings; cargo test --offline --locked -p sekka-tip e11_; L="$(cargo test --offline --locked -p sekka-tip -- --list 2>/dev/null)"; for t in e11_a_medium_tip_starts_the_server e11_a_high_tip_starts_the_server e11_system_and_above_tips_start_the_server e11_low_and_untrusted_tips_do_not e11_an_app_container_tip_does_not_at_any_level e11_one_start_per_interval; do grep -qE "(^|::)${t}: test$" <<<"$L" || { echo "missing test $t"; exit 1; }; done'
```
<!-- 修正を飛ばすと start_policy.rs に `..HIGH_RID` の上限が残り、e11_a_high_tip_starts_the_server などのテストが無く落ちる。テストだけ足して判定を直さなければ cargo test の e11_a_high_tip_starts_the_server が落ちる。High の TIP が実際にサーバを起こすかは Windows でしか見られず、UAC の切れた VM での作者の SC6-1〜SC6-3 の記録と PR の CI の windows-sekka ジョブのログが証拠。 -->

Heavy: yes

## Log

- 2026-12-09 — created by planner (final-review patch mode, finding P002)
- 2026-12-09 — rewritten by planner (build-repair after INTENT C3: E11 は「AppContainer でなく整合性が Medium 以上」、昇格の種類は読まない)
- 2026-12-09 — build_T011: start_policy.rs の may_start_server を `!is_app_container && integrity_rid >= MEDIUM_RID` に改め（..HIGH_RID の上限を外す）、モジュールと関数の doc を C3 の規則に合わせた。e11_a_high_tip_run_as_administrator_does_not を e11_a_high_tip_starts_the_server に置き換え、e11_system_and_above_tips_start_the_server を足し、e11_low_system_and_untrusted_tips_do_not を e11_low_and_untrusted_tips_do_not に直した。launch.rs は this_process_may_start_server の doc だけを直した（token_level・unsafe は不変、TokenElevationType は読まない）。dispatch_driver verify: pass（e11_ の6件緑、fmt・ホストと msvc の clippy 通過）。
- 2026-12-09 — orchestrator Verify (sidecar gsd-path-verify/task-t011-verify): pass, exit 0; output tail:
  ```
     Compiling instant v0.1.13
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
     Compiling serde v1.0.229
     Compiling serde_json v1.0.157
     Compiling sekka-protocol v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t011-verify/windows-sekka/protocol)
     Compiling sekka-tip v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t011-verify/windows-sekka/tip)
     Compiling sekka v0.13.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t011-verify/libsekka)
     Compiling sekka-server v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t011-verify/windows-sekka/server)
      Finished `test` profile [unoptimized + debuginfo] target(s) in 2.38s
       Running unittests src/lib.rs (target/debug/build/sekka-tip/5a0ed1a49bb1e716/out/sekka_tip-5a0ed1a49bb1e716)
       Running tests/client.rs (target/debug/build/sekka-tip/9d443dbf8b923929/out/client-9d443dbf8b923929)
  ```
- 2026-12-09 — orchestrator regression Verify of T005 (sidecar gsd-path-verify/task-t011-verify): pass, exit 0; output tail:
  ```
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t011-verify' is dirty
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.02s
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.02s
     Compiling sekka-tsf-testhost v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t011-verify/windows-sekka/tsf-testhost)
     Compiling sekka-testsupport v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t011-verify/windows-sekka/testsupport)
     Compiling sekka-protocol v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t011-verify/windows-sekka/protocol)
     Compiling sekka-server v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t011-verify/windows-sekka/server)
      Finished `test` profile [unoptimized + debuginfo] target(s) in 0.24s
       Running unittests src/lib.rs (target/debug/build/sekka-protocol/e8f16109216e55ed/out/sekka_protocol-e8f16109216e55ed)
       Running unittests src/lib.rs (target/debug/build/sekka-server/d20136a1da2a419b/out/sekka_server-d20136a1da2a419b)
       Running unittests src/main.rs (target/debug/build/sekka-server/0923111f1eba545d/out/sekka_server-0923111f1eba545d)
       Running tests/appcontainer.rs (target/debug/build/sekka-server/01149f3f8e08ea54/out/appcontainer-01149f3f8e08ea54)
       Running tests/sessions.rs (target/debug/build/sekka-server/e6948856f7ce534c/out/sessions-e6948856f7ce534c)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/5a0ed1a49bb1e716/out/sekka_tip-5a0ed1a49bb1e716)
       Running tests/client.rs (target/debug/build/sekka-tip/9d443dbf8b923929/out/client-9d443dbf8b923929)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_tip
  ```
- 2026-12-09 — orchestrator regression Verify of T008 (sidecar gsd-path-verify/task-t011-verify): pass, exit 0; output tail:
  ```
  running 0 tests
  
  test result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
  
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t011-verify' is dirty
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.02s
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.02s
      Finished `test` profile [unoptimized + debuginfo] target(s) in 0.02s
       Running unittests src/lib.rs (target/debug/build/sekka-protocol/e8f16109216e55ed/out/sekka_protocol-e8f16109216e55ed)
       Running unittests src/lib.rs (target/debug/build/sekka-server/d20136a1da2a419b/out/sekka_server-d20136a1da2a419b)
       Running unittests src/main.rs (target/debug/build/sekka-server/0923111f1eba545d/out/sekka_server-0923111f1eba545d)
       Running tests/appcontainer.rs (target/debug/build/sekka-server/01149f3f8e08ea54/out/appcontainer-01149f3f8e08ea54)
       Running tests/sessions.rs (target/debug/build/sekka-server/e6948856f7ce534c/out/sessions-e6948856f7ce534c)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/5a0ed1a49bb1e716/out/sekka_tip-5a0ed1a49bb1e716)
       Running tests/client.rs (target/debug/build/sekka-tip/9d443dbf8b923929/out/client-9d443dbf8b923929)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_tip
  ```
