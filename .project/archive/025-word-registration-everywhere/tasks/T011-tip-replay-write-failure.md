---
id: T011
title: CUAS の文脈で本番段の確定の書き込みが失敗したとき、返すと決めたキーの記録を残さず、同じキーが続けてサーバに届くようにする（wave 4 のレビューの警告1の直しと回帰テスト）
wave: 5
deps: []
status: done
agent: build_T011
base: 48f156020014a7dc5a82d1afafa8abe249bb3cac
worktree: null
task_branch: null
files:
  - windows-sekka/tip/src/client.rs
  - windows-sekka/tip/src/replay.rs
  - windows-sekka/tip/src/tsf/mod.rs
  - windows-sekka/tip/tests/client.rs
---

# T011 — 確定の書き込みが失敗したときに、返すキーの記録が残らないようにする

## Context

wave 4 の T008（案B、landing cb95e7c）は、IMM32 互換の層（CUAS）の文脈に限り、Test 段 TRUE・本番段で確定を書いて素通しになる key down を本番段で食べ、確定を書いてから元のキーを同じスレッドのフォーカス窓へ `PostMessageW` で返す。作者の3回目の手確認（CI の run 48785436791、head af18308、2026-12-11）で、この通常の経路は「M025 の IMM32 の確認の表」の7行と再確認の4行がすべて合だった。

wave 4 のレビュー（`.project/plan/build-recovery-e43678223d74beb18f698e862cc3008039e1b0f4/review/wave-4.cycle1.md` の T008 の Warnings の1つ目）が見つけた不具合を、利用者の裁定（2026-12-11）「不具合の直し: (1) 3回目の手確認の後に直す」どおりに直す。レビューの指摘（原文は上のレビューの T008 の Warnings の1つ目）: 本番段の確定の書き込みが失敗したとき、キーは返さないが、`windows-sekka/tip/src/client.rs` の `Client::process_key_in` はその前に（`real_answer` が `EatAndReturn` の枝で）`self.replay.give_back(&key)` で `ReplayTracker` に `(vk, false)` を in flight として入れている。`windows-sekka/tip/src/tsf/mod.rs` の `process_key` は `self.write(..)?` で抜けるので `replay_window::give_back` に届かず、`WM_FORGET` も来ないので `Client::delivered` が呼ばれない。そのため、その Client が続く間（Deactivate まで）、同じ VK（たとえば Enter）の key down はどれも `Seen::Returning` になり、Test 段 FALSE でサーバに届かない（プリエディットがあっても Enter で確定しなくなる）。

今のコードの形（base e436782）: `windows-sekka/tip/src/client.rs` の `Client::process_key_in(key, cuas)` は `real_answer(..) == RealAnswer::EatAndReturn` の枝で `self.replay.give_back(&key)` を呼んでから `action.returned = Some(key)` を返す。返した down の key up（`Seen::HeldRelease`、cuas のとき）も同じ関数の先頭で `self.replay.give_back(&key)` する。`windows-sekka/tip/src/replay.rs` の `ReplayTracker` は `in_flight: Vec<(u32, bool)>`（届くのを待つキー）と `held: Vec<u32>`（down を返して up を待つ VK）を持ち、`give_back`・`release(vk)`・`delivered(&key)`・`seen(&key)` がある。`windows-sekka/tip/src/tsf/mod.rs` の `process_key` は `with_client(|c| c.process_key_in(key, target.is_some()))` の後、`action.edit` があれば `self.write(context, edit, locate)?` で書き、`present` の後に `replay_window::give_back(target, returned)` に預ける。`replay_window` の `WM_FORGET` の handler が `Client::delivered` を呼ぶ。

## Approach

- 直し方は coder が選ぶ: (a) 書き込みが失敗したら、TSF の層が Client に「返すと決めたキーを取り消す」ことを伝え、Client は `ReplayTracker` からそのキーの in flight と held を外す。(b) `process_key_in` は返すキーを決めるだけにし、`ReplayTracker` への記録は書き込みが成功して `replay_window::give_back` に預ける時点で TSF の層から Client に頼む。どちらでも、失敗の後は `ReplayTracker` がそのキーについて何も持たない（`seen` が `Seen::New`、`held` にも残らない）こと。
- held も外すこと: down の書き込みが失敗して held だけが残ると、物理の key up が `Seen::HeldRelease` で食べられ、down の無い `WM_KEYUP` だけがアプリへ返る。失敗した down の key up は普通の道（サーバに聞く）を通る。
- 書き込みの失敗そのものは従来どおり callback のエラー（`windows::core::Result` の `Err`）として返す。キーを返さないことも変えない（確定が書かれていないのにキーを先に返すと順序が崩れる）。失敗を黙って握りつぶさない（憲章 III のサイレント障害の禁止）。
- 通常の経路（書き込みが成功する場合）の振る舞いを変えない: 返すキーの決め方（`windows-sekka/tip/src/transitory.rs` の `real_answer`）、Test 段の答え、返すキーの down・up が1組、`replay_window` の経由（`HOPS`）と post の順序、`WM_FORGET` から `Client::delivered` までの流れ、CUAS でない文脈の答えはどれもそのまま。`windows-sekka/tip/src/transitory.rs`・`windows-sekka/tip/src/tsf/replay_window.rs`・`windows-sekka/tip/src/tsf/keys.rs`・protocol・server・libsekka は変えない（files に無い）。
- `windows-sekka/tip/src/client.rs` では `.retain(`・`.sort`・`.dedup`・`.reverse` などを使わない（T003 の Verify がライブラリの結果を並べ替えない確かめとして `windows-sekka/tip/src/client.rs` のこれらを禁じている）。`ReplayTracker` の中の操作は `windows-sekka/tip/src/replay.rs` に置く。
- 回帰テスト: `windows-sekka/tip/tests/client.rs` に `cuas_write_failed` で始まり `_in_process` で終わるテストを足す。既存の `cuas_key`・`key_given_back`・`Counted`・`cuas_stage_kanji` を使い、プロセス内の実のサーバに対して、CUAS の文脈で 漢字 をプリエディットにして Enter を本番段まで通し（`returned == Some(enter())`）、書き込みが失敗したときに `windows-sekka/tip/src/tsf/mod.rs` が Client に対してすることと同じ呼び出し（(a) なら取り消しの関数を呼ぶ、(b) なら記録を頼まない）をしてから、(1) Enter の key up が返すキーとして扱われない（食べて返されない）こと、(2) もう一度 漢字 をプリエディットにした後の Enter の key down がサーバに届き（`Counted` の数が増える）、Test 段 TRUE・本番段で確定を書いて返す、通常の経路をたどることを確かめる。直す前のコードでは (2) の Test 段が `Seen::Returning` で FALSE になり、このテストは落ちる（新しい関数を使うなら、直す前はコンパイルが通らないことでも落ちる）。`windows-sekka/tip/src/replay.rs` に関数を足すなら、その単体テスト（`replay_` で始まる名前）も足す。Windows の CI で実のパイプの版（`_over_the_pipe`）を足すのは任意。
- `windows-sekka/tip/src/tsf/mod.rs` の失敗の枝は Windows でだけコンパイルされる。Linux では `x86_64-pc-windows-msvc` と `i686-pc-windows-msvc` の clippy がコンパイルを確かめ、実の TSF の書き込みの失敗はテストで起こせないので、tsf/mod.rs の呼び方は reviewer が diff で見る。
- wave 4 のレビューの警告2（返したキーが届く前〔3回の経由の間〕に同じキーを物理的にもう一度押すと、その押下も `Returning` として素通しされる）は直さない。確定の直後でプリエディットは空なので、サーバに聞いても多くは `Pass` で害が小さく、3回目の手確認でも気づいたことに上がっていない。`ReplayTracker::seen` の見分け方を変えると通常の経路の振る舞いが変わり、手確認のやり直しが要るため。
- 4回目の手確認は要らない: 通常の経路は変えず、変わるのは書き込みが失敗したときだけで、それは実機で起こせない。証拠は Linux の isolated Verify と Windows の CI の run（`wip/m025-ci` の draft PR、LESSONS 024: wave review は run の結論を引いてから判定する）で足りる。
- unsafe を足すなら Win32 の FFI に限り、直前に `// SAFETY:` を書く（憲章 I）。コードのコメントは英語。

## Interface contract

- None

## Intent coverage

- None

## Acceptance criteria

1. 書き込みの失敗の後、`ReplayTracker` は失敗したキーについて何も持たない: `windows-sekka/tip/tests/client.rs` の `cuas_write_failed…_in_process` が、失敗の後の Enter の key up が返すキーとして扱われないこと（`returned` が `None`）と、次にプリエディットがある状態の Enter の key down がサーバに届き（`Counted` の数が増える）、Test 段 TRUE・本番段で確定 漢字 を書いて `returned == Some(enter())` になることを確かめ、通る。直す前のコード（base e436782）ではこのテストが落ちる（Test 段が FALSE になる、またはコンパイルが通らない）。
2. `windows-sekka/tip/src/tsf/mod.rs` の `process_key` は、確定の書き込みが失敗したとき、Client の返すキーの記録を残さない（(a) 失敗の枝で取り消しを呼ぶ、または (b) 成功の後にだけ記録を頼む）。書き込みの失敗は従来どおり `Err` で返り、キーはアプリへ返さない。
3. 通常の経路は変わらない: 既存の `cuas_eat_and_return_*_in_process`・`cuas_following_*_in_process`・`cuas_other_contexts_*_in_process`・`cuas_server_lost_*_in_process` と `_over_the_pipe` の3本、`transitory::tests::cuas_*`・`replay::tests::replay_*`・`tsf::replay_window::tests::replay_*` が名前も表明も変えずに通る（Linux では isolated Verify、Windows の分は wave 5 の Windows の CI の run）。`windows-sekka/tip/src/transitory.rs`・`windows-sekka/tip/src/tsf/replay_window.rs`・protocol・server・libsekka は diff に無い。作者の3回目の手確認の結果（通常の経路で全行が合）はこの直しで変わらないので、4回目の手確認は行わず、CI の証拠で足りる。
4. 憲章どおり: `cargo fmt`・clippy（host・`x86_64-pc-windows-msvc`・`i686-pc-windows-msvc` の lib、`-D warnings`）が通る。`SendInput(`・`keybd_event(`・`SendMessage`・`PostThreadMessage` を使わない。`windows-sekka/tip/src/client.rs` で並べ替え・絞り込みの関数を使わない。

## Verify

```bash
set -e; export LC_ALL=C; test -f windows-sekka/tip/tests/client.rs && test -f windows-sekka/tip/src/replay.rs && grep -qE 'fn cuas_write_failed[a-z0-9_]*_in_process\(' windows-sekka/tip/tests/client.rs && test -z "$(grep -rnE 'SendInput\(|keybd_event\(|SendMessage[AW]?\(|PostThreadMessage[AW]?\(' windows-sekka/tip/src)" && test -z "$(grep -rnE 'println!|eprintln!|print!|dbg!|std::fs|OutputDebugString|TcpStream|UdpSocket' windows-sekka/tip/src)" && test -z "$(grep -nE '\.(sort|sort_by|sort_by_key|sort_unstable|retain|dedup|reverse)\(' windows-sekka/tip/src/client.rs)" && git diff --quiet e43678223d74beb18f698e862cc3008039e1b0f4 -- windows-sekka/tip/src/transitory.rs windows-sekka/tip/src/tsf/replay_window.rs windows-sekka/protocol windows-sekka/server && git diff --quiet 1b25f3307bc63c315d7e5a6c95a96df44382f93e -- libsekka && nix develop --command bash -c 'set -euo pipefail; export CARGO_NET_OFFLINE=true; cd windows-sekka; cargo fmt --all --check; cargo clippy --offline --locked --workspace --all-targets -- -D warnings; cargo clippy --offline --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings; cargo clippy --offline --locked -p sekka-tip --lib --target i686-pc-windows-msvc -- -D warnings; cargo test --offline --locked -p sekka-tip; T="$(cargo test --offline --locked -p sekka-tip --test client -- --list 2>/dev/null)"; printf "%s\n" "$T" | grep -qE "(^|::)cuas_write_failed[A-Za-z0-9_]*_in_process: test$" || { echo "missing cuas_write_failed..._in_process"; exit 1; }; for k in eat_and_return following other_contexts server_lost; do printf "%s\n" "$T" | grep -qE "(^|::)cuas_${k}[A-Za-z0-9_]*_in_process: test$" || { echo "existing cuas_${k}..._in_process lost"; exit 1; }; done; U="$(cargo test --offline --locked -p sekka-tip --lib -- --list 2>/dev/null)"; n="$(printf "%s\n" "$U" | grep -cE "^transitory::(tests::)?cuas_[A-Za-z0-9_]*: test$" || true)"; [ "$n" -ge 7 ] || { echo "transitory cuas_ unit tests lost: $n"; exit 1; }; r="$(printf "%s\n" "$U" | grep -cE "^replay::(tests::)?replay_[A-Za-z0-9_]*: test$" || true)"; [ "$r" -ge 6 ] || { echo "replay_ unit tests lost: $r"; exit 1; }'
```
<!-- 回帰テスト cuas_write_failed…_in_process（直す前は Test 段が FALSE で落ちる）と、通常の経路のテスト（cuas_・replay_）が残って通ること、transitory.rs・replay_window.rs・protocol・server を recovery base e436782 から、libsekka を milestone の base 1b25f33 から変えていないことを見る。files の重なりで T003 と T008 の Verify も landing に走る。tsf/mod.rs の失敗の枝の呼び方は Windows でだけコンパイルされ、reviewer が diff で見る。Windows の CI の run（実のパイプの cuas_ と replay_window の replay_）は wave review の証拠。 -->

Heavy: yes

## Log

- 2026-12-11 — created by planner（build-repair。wave 4 のレビューの警告1、利用者の裁定「不具合の直し: (1) 3回目の手確認の後に直す」）
- 2026-12-11 — build_T011: 案 (a) で実装。`ReplayTracker::withdraw(&key)`（in flight の最後の一致を外し、key down なら held も外す）と `Client::withdraw(key)` を足し、`tsf/mod.rs` の `process_key` は書き込みが `Err` のとき `action.returned` があれば `withdraw` を呼んでから従来どおり `Err` を返す（キーは返さない）。回帰テスト `cuas_write_failed_leaves_nothing_given_back_in_process`（tests/client.rs）と単体テスト `replay_a_key_withdrawn_is_forgotten_with_its_key_up` を追加。赤: `withdraw` を何もしない stub（base と同じ振る舞い）で回帰テストが「the key-up is not taken to be given back」で落ちることを確認、実装後に緑。fmt・cargo test --workspace・clippy（host・x86_64-pc-windows-msvc・i686 lib）すべて exit 0。
- 2026-12-11 — build_T011: dispatch_driver.py verify --task-id T011 → status pass, exit 0（evidence ではない）。ready。
- 2026-12-11 — orchestrator Verify (sidecar gsd-path-verify/task-t011-verify): pass, exit 0; output tail:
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
     Compiling sekka-protocol v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t011-verify/windows-sekka/protocol)
     Compiling sekka-tip v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t011-verify/windows-sekka/tip)
     Compiling sekka v0.14.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t011-verify/libsekka)
     Compiling sekka-server v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t011-verify/windows-sekka/server)
      Finished `test` profile [unoptimized + debuginfo] target(s) in 2.48s
       Running unittests src/lib.rs (target/debug/build/sekka-tip/ce9d5d853f6747bf/out/sekka_tip-ce9d5d853f6747bf)
       Running tests/client.rs (target/debug/build/sekka-tip/8d78c3f1005cfb86/out/client-8d78c3f1005cfb86)
     Doc-tests sekka_tip
  ```
- 2026-12-11 — orchestrator regression Verify of T003 (sidecar gsd-path-verify/task-t011-verify): pass, exit 0; output tail:
  ```
     Compiling sekka-testsupport v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t011-verify/windows-sekka/testsupport)
     Compiling sekka-imm-probe v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t011-verify/windows-sekka/imm-probe)
     Compiling sekka-protocol v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t011-verify/windows-sekka/protocol)
     Compiling sekka-server v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t011-verify/windows-sekka/server)
      Finished `test` profile [unoptimized + debuginfo] target(s) in 0.34s
       Running unittests src/main.rs (target/debug/build/sekka-imm-probe/522908e9cb110b15/out/sekka_imm_probe-522908e9cb110b15)
       Running unittests src/lib.rs (target/debug/build/sekka-protocol/e8f16109216e55ed/out/sekka_protocol-e8f16109216e55ed)
       Running unittests src/lib.rs (target/debug/build/sekka-server/6a0346f746f0bf7e/out/sekka_server-6a0346f746f0bf7e)
       Running unittests src/main.rs (target/debug/build/sekka-server/22dac384a8568b98/out/sekka_server-22dac384a8568b98)
       Running tests/appcontainer.rs (target/debug/build/sekka-server/1f44b3c4e7d9ab18/out/appcontainer-1f44b3c4e7d9ab18)
       Running tests/candidates.rs (target/debug/build/sekka-server/fa31efa949fff706/out/candidates-fa31efa949fff706)
       Running tests/registration.rs (target/debug/build/sekka-server/db5c6e5c8c4bbe68/out/registration-db5c6e5c8c4bbe68)
       Running tests/sessions.rs (target/debug/build/sekka-server/025a001657e5a511/out/sessions-025a001657e5a511)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/ce9d5d853f6747bf/out/sekka_tip-ce9d5d853f6747bf)
       Running tests/client.rs (target/debug/build/sekka-tip/8d78c3f1005cfb86/out/client-8d78c3f1005cfb86)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_tip
  ```
- 2026-12-11 — orchestrator regression Verify of T008 (supersedes T005) (sidecar gsd-path-verify/task-t011-verify): pass, exit 0; output tail:
  ```
  test registration_reset_registers_and_commits_nothing_in_process ... ok
  test guide_is_the_servers_and_gives_way_to_the_candidates_in_process ... ok
  test registration_commits_clicks_and_cancels_in_process ... ok
  test e8_slow_server_key_passes_in_process ... ok
  
  test result: ok. 24 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.33s
  
  
  running 0 tests
  
  test result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
  
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t011-verify' is dirty
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.02s
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.02s
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.01s
      Finished `test` profile [unoptimized + debuginfo] target(s) in 0.02s
       Running unittests src/lib.rs (target/debug/build/sekka-tip/ce9d5d853f6747bf/out/sekka_tip-ce9d5d853f6747bf)
       Running tests/client.rs (target/debug/build/sekka-tip/8d78c3f1005cfb86/out/client-8d78c3f1005cfb86)
     Doc-tests sekka_tip
  ```
- 2026-12-11 — orchestrator regression Verify of T005 retired: superseded by T008
