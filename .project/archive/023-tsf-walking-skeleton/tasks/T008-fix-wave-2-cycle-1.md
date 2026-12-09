---
id: T008
title: Fix wave 2 cycle 1 review findings in T005
wave: 4
deps: [T005]
status: done
agent: build_T008
base: 747ff00d4ead6bccacd0196d2283eeff1a1ca7de
worktree: null
task_branch: null
files:
  - windows-sekka/Cargo.lock
  - windows-sekka/Cargo.toml
  - windows-sekka/docs/manual-check.md
  - windows-sekka/tip
  - windows-sekka/tip/src/cursor.rs
  - windows-sekka/tip/src/start_policy.rs
  - windows-sekka/tip/tests/client.rs
---

# T008 — Fix wave 2 cycle 1 review findings in T005

## Context

Repair task created from the wave 2 cycle 1 review of T005.
The failed criteria and every reviewer observation are recorded verbatim under Review findings.
The source task contracts are unchanged; read them and .project/intent/INTENT.md before editing.

## Approach

- Fix only what the Review findings name, inside the listed files; do not change the source
  tasks' acceptance criteria or interface contracts.
- Re-run the source tasks' Verify commands after the fix and record the result in the Log.

## Interface contract

- None

## Intent coverage

- None

## Acceptance criteria

1. 辞書サーバを止めた状態でメモ帳に打つと、英字がそのまま入ってメモ帳が固まらず、サーバにつながらないことが改訂した憲章の方針どおりの形で利用者に見える。メモ帳から打ち始めるとサーバが起こされ、変換できるようになる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。
2. SC6: E8（held-out）: `client.rs` の `e8_` のテストが、応答待ちを1打鍵 100ms で打ち切り、そのキーは食べずに素通しすることを、わざと遅いサーバ（150ms）で確かめる。E9（held-out）: `e9_` のテストが、プリエディットがある状態でサーバが止まったら、いまのプリエディットの文字をそのまま確定して composition を閉じ、以後のキーを素通しにして知らせる（打った文字を失わない）ことを確かめる。E10（held-out）: `#[cfg(windows)]` の `e10_` のテストが、2つが同時にサーバを起こしても動くサーバは1つで、遅れたほうは終わり、両方がつながることを確かめる（Windows の CI でだけ走る。手元では windows のターゲットの clippy でコンパイルだけ見る）。E11（held-out）: `start_policy.rs` の `e11_` のテストが、Medium（0x2000〜0x2FFF）で AppContainer でないときだけ起こし、Low・High（管理者として実行）・System・AppContainer では起こさないことを確かめる。知らせはポップアップで、状態が変わったときに1回。手順書に `SC6-1`〜`SC6-3` の行がある。
3. Windows でのエラーの伝え方（憲章 6.2.0 の原則 III に書き、T005 の TIP が実装する）: 辞書サーバにつながらない（接続の失敗・応答の時間切れ・途中で切れた）、またはサーバが辞書を開けないと知らせてきた（`Response::Hello` の `notice`）とき、TIP は自前の小さなポップアップ（owned window、`WS_EX_TOOLWINDOW | WS_EX_TOPMOST | WS_EX_NOACTIVATE`、フォーカスを奪わない、入力位置の近く）に日本語の1行を約5秒出す。出すのは状態が変わったとき（つながらないと分かった最初の打鍵、notice を受けたとき）に1回で、つながり直すまで同じ知らせを繰り返さない。キーは食べずにアプリへ素通しし、知らせずに素通しだけすることはしない（サイレント障害の禁止）。ファイル・ログ・ネットワークには出さない。

## Verify

```bash
set -e
(
set -e
export LC_ALL=C && G=windows-sekka/docs/manual-check.md && test -f "$G" && for id in SC2-1 SC2-2 SC2-3 E2 N5 SC3-1 SC3-2 SC3-3 SC3-4 SC4-1 SC4-2 SC4-3 SC4-4 SC4-5 SC4-6 SC4-7 SC4-8 SC5-1 SC5-2 SC5-3 SC5-4 E7 SC6-1 SC6-2 SC6-3; do grep -qE "^\| $id \|" "$G" || { echo "manual-check lacks row $id"; exit 1; }; done && for k in 'regsvr32 /u' 'Win+Space' 'kanji' 'Kanji' 'kanJi' 'KAnji' 'Ctrl-S' 'Alt-F' 'Tab' 'aiu' 'master-dict.db' 'アドレスバー' 'ビルド番号' '日付' '合否' 'artifact'; do grep -qF "$k" "$G" || { echo "manual-check lacks $k"; exit 1; }; done && for f in DllRegisterServer DllUnregisterServer DllGetClassObject DllCanUnloadNow ITfTextInputProcessorEx ITfKeyEventSink ITfCompositionSink RegisterProfile ToUnicodeEx GetKeyboardState WS_EX_NOACTIVATE CLSID_TEXT_SERVICE GUID_PROFILE; do grep -rqF "$f" windows-sekka/tip/src || { echo "tip lacks $f"; exit 1; }; done && for p in e4_ e8_ e9_ e10_; do grep -qE "fn ${p}[A-Za-z0-9_]*" windows-sekka/tip/tests/client.rs || { echo "client.rs lacks $p"; exit 1; }; done && grep -qE 'fn e3_[A-Za-z0-9_]*' windows-sekka/tip/src/cursor.rs && grep -qF '𠮟' windows-sekka/tip/src/cursor.rs && grep -qE 'fn e11_[A-Za-z0-9_]*' windows-sekka/tip/src/start_policy.rs && test -z "$(grep -rnE 'ActivateProfile|SetDefaultLanguageProfile|InstallLayoutOrTip' windows-sekka/tip/src)" && test -z "$(grep -rnE 'OutputDebugString|println!|eprintln!|dbg!|std::fs|TcpStream|UdpSocket' windows-sekka/tip/src)" && test -z "$(grep -rlE 'Reg(Create|Set|Delete|Open)Key|RegSetValue|RegDeleteTree' windows-sekka/tip/src | grep -v '/register\.rs$')" && nix develop --command bash -c 'set -euo pipefail; export CARGO_NET_OFFLINE=true; cd windows-sekka; cargo fmt --all --check; cargo clippy --offline --locked --workspace --all-targets -- -D warnings; cargo clippy --offline --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings; cargo test --offline --locked --workspace; L="$(cargo test --offline --locked -p sekka-tip -- --list 2>/dev/null)"; for p in e3_ e4_ e8_ e9_ e11_; do grep -qE "(^|::)${p}[A-Za-z0-9_]*: test$" <<<"$L" || { echo "missing test $p"; exit 1; }; done; test -z "$(cargo tree --offline --locked -p sekka-tip -e normal --prefix none | grep -E "^sekka v")"; python3 -c "import tomllib; m = tomllib.load(open(\"Cargo.toml\", \"rb\"))[\"workspace\"][\"members\"]; assert \"tip\" in m, m"'
)
```

Heavy: yes

## Review findings

### sc6
Criterion: 辞書サーバを止めた状態でメモ帳に打つと、英字がそのまま入ってメモ帳が固まらず、サーバにつながらないことが改訂した憲章の方針どおりの形で利用者に見える。メモ帳から打ち始めるとサーバが起こされ、変換できるようになる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。
- 辞書サーバを止めた状態でメモ帳に打つと、英字がそのまま入ってメモ帳が固まらず、サーバにつながらないことが改訂した憲章の方針どおりの形で利用者に見える。メモ帳から打ち始めるとサーバが起こされ、変換できるようになる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。 — found: プリエディットの無い状態（手順書 `SC6-1`→`SC6-2` の筋）では、`Client::test_key` が false を返し（`windows-sekka/tip/src/client.rs:205-206`・`:213-215`）TSF は `OnKeyDown` を呼ばないため、ポップアップを出す `show_notice`（`windows-sekka/tip/src/tsf/mod.rs:129-134`、呼び出しは本番段の `:159` だけ）が走らない。「利用者に見える」（N3 criterion SC6、憲章 III のサイレント障害の禁止）を満たさず、知らせはつながり直した後の最初の食べるキーで遅れて出る。手順書の walkthrough を実行すれば `SC6-2` は否になる。 fix: `windows-sekka/tip/src/tsf/mod.rs` の `OnTestKeyDown`／`OnTestKeyUp` でも `test_key` の後に `self.show_notice(pic.as_ref())` を呼び、test 段で false を返したキーでも状態が変わった最初の打鍵で1回ポップアップが出るようにする。

### t005_ac5
Criterion: SC6: E8（held-out）: `client.rs` の `e8_` のテストが、応答待ちを1打鍵 100ms で打ち切り、そのキーは食べずに素通しすることを、わざと遅いサーバ（150ms）で確かめる。E9（held-out）: `e9_` のテストが、プリエディットがある状態でサーバが止まったら、いまのプリエディットの文字をそのまま確定して composition を閉じ、以後のキーを素通しにして知らせる（打った文字を失わない）ことを確かめる。E10（held-out）: `#[cfg(windows)]` の `e10_` のテストが、2つが同時にサーバを起こしても動くサーバは1つで、遅れたほうは終わり、両方がつながることを確かめる（Windows の CI でだけ走る。手元では windows のターゲットの clippy でコンパイルだけ見る）。E11（held-out）: `start_policy.rs` の `e11_` のテストが、Medium（0x2000〜0x2FFF）で AppContainer でないときだけ起こし、Low・High（管理者として実行）・System・AppContainer では起こさないことを確かめる。知らせはポップアップで、状態が変わったときに1回。手順書に `SC6-1`〜`SC6-3` の行がある。
- SC6: E8（held-out）: `client.rs` の `e8_` のテストが、応答待ちを1打鍵 100ms で打ち切り、そのキーは食べずに素通しすることを、わざと遅いサーバ（150ms）で確かめる。E9（held-out）: `e9_` のテストが、プリエディットがある状態でサーバが止まったら、いまのプリエディットの文字をそのまま確定して composition を閉じ、以後のキーを素通しにして知らせる（打った文字を失わない）ことを確かめる。E10（held-out）: `#[cfg(windows)]` の `e10_` のテストが、2つが同時にサーバを起こしても動くサーバは1つで、遅れたほうは終わり、両方がつながることを確かめる（Windows の CI でだけ走る。手元では windows のターゲットの clippy でコンパイルだけ見る）。E11（held-out）: `start_policy.rs` の `e11_` のテストが、Medium（0x2000〜0x2FFF）で AppContainer でないときだけ起こし、Low・High（管理者として実行）・System・AppContainer では起こさないことを確かめる。知らせはポップアップで、状態が変わったときに1回。手順書に `SC6-1`〜`SC6-3` の行がある。 — found: e8_/e9_/e10_/e11_ のテストと `SC6-1`〜`SC6-3` の行はある（Verify の `--list` 確認と exit 0）が、「知らせはポップアップで、状態が変わったときに1回」が TSF の層で満たされない。ポップアップを出す `show_notice` を呼ぶのは本番段の `process_key`（`windows-sekka/tip/src/tsf/mod.rs:159`）だけで、test 段の `test_key`（`src/tsf/mod.rs:137-142`）は知らせを取り出さない。プリエディットが無いときにサーバにつながらない・時間切れ・切断だと `Client::test_key` は false を返す（`src/client.rs:205-206`・`:213-215`）ので、TSF は `OnKeyDown` を呼ばずキーをアプリに渡し、`mark_down` が積んだ知らせ（`src/client.rs:337-342`）は出ない。以後も test 段が false のままなので出ず、サーバが起こされてつながった後の最初の食べるキーの `OnKeyDown` で、もう当てはまらない「つながりません」が遅れて出る。これは手順書の `SC6-1`→`SC6-2`（サーバを止めてプリエディットの無いメモ帳で `kanji` と打つ）の筋そのもので、素通しだけで知らせない形になる。client の層のテスト（`a_missing_server_is_started_at_most_once_per_interval`・`slow_server`）は `Client::take_notice` を直接見るので、この配線の欠けを捕まえない。 fix: `src/tsf/mod.rs` の `OnTestKeyDown`／`OnTestKeyUp` で、`test_key` の後に `self.show_notice(pic.as_ref())` を呼ぶ（借用は `with_client` の中で終わっているので TSF をまたがない）。あわせて、test 段で知らせが出ることを判断の層か TSF 層の形で縛れるなら、test 段が false を返したキーでも知らせが取り出されることを確かめるテストを足す（例: `tsf_key` の模型で test 段の直後に `take_notice` を見る扱いを TSF の配線と揃える）。

### t005_interface_contract
Criterion: Windows でのエラーの伝え方（憲章 6.2.0 の原則 III に書き、T005 の TIP が実装する）: 辞書サーバにつながらない（接続の失敗・応答の時間切れ・途中で切れた）、またはサーバが辞書を開けないと知らせてきた（`Response::Hello` の `notice`）とき、TIP は自前の小さなポップアップ（owned window、`WS_EX_TOOLWINDOW | WS_EX_TOPMOST | WS_EX_NOACTIVATE`、フォーカスを奪わない、入力位置の近く）に日本語の1行を約5秒出す。出すのは状態が変わったとき（つながらないと分かった最初の打鍵、notice を受けたとき）に1回で、つながり直すまで同じ知らせを繰り返さない。キーは食べずにアプリへ素通しし、知らせずに素通しだけすることはしない（サイレント障害の禁止）。ファイル・ログ・ネットワークには出さない。
- Windows でのエラーの伝え方（憲章 6.2.0 の原則 III に書き、T005 の TIP が実装する）: 辞書サーバにつながらない（接続の失敗・応答の時間切れ・途中で切れた）、またはサーバが辞書を開けないと知らせてきた（`Response::Hello` の `notice`）とき、TIP は自前の小さなポップアップ（owned window、`WS_EX_TOOLWINDOW | WS_EX_TOPMOST | WS_EX_NOACTIVATE`、フォーカスを奪わない、入力位置の近く）に日本語の1行を約5秒出す。出すのは状態が変わったとき（つながらないと分かった最初の打鍵、notice を受けたとき）に1回で、つながり直すまで同じ知らせを繰り返さない。キーは食べずにアプリへ素通しし、知らせずに素通しだけすることはしない（サイレント障害の禁止）。ファイル・ログ・ネットワークには出さない。 — found: ポップアップ自体（`src/tsf/notice.rs`、`WS_EX_TOOLWINDOW | WS_EX_TOPMOST | WS_EX_NOACTIVATE`、5000ms）と「1回」の判断（`src/client.rs:337-342`）はあるが、プリエディットが無いときの「つながらないと分かった最初の打鍵」では test 段が false で `OnKeyDown` が呼ばれず、`show_notice`（`src/tsf/mod.rs:129-134`、呼び出しは `:159` だけ）が走らない。知らせずに素通しだけする状態になる。 fix: 上の AC5 と同じ（`OnTestKeyDown`／`OnTestKeyUp` でも `show_notice` を呼ぶ）。

## Log

- 2026-12-07 — created by dispatch_driver.py fix-tasks from wave 2 cycle 1
- 2026-12-08 — coder (build_T008): 修正。`windows-sekka/tip/src/tsf/mod.rs` の test 段（`OnTestKeyDown`／`OnTestKeyUp` → `test_key`）が `pic` を受け取り、`Client::test_key` の借用が終わった後に `self.show_notice(context)` を呼ぶ。プリエディットが無いときにサーバにつながらない・時間切れ・切断で test 段が false を返しても、状態が変わった最初の打鍵で1回ポップアップが出る（キーは素通しのまま、1回の判断は `Client` の `mark_down` のまま）。`windows-sekka/tip/tests/client.rs`: `tsf_key` の模型を TSF の配線と揃え、test 段の後と本番段の後に `take_notice` を取り出して `Document.notices` に積む。既存のテストの知らせの確かめは `doc.notices` を見る形に変え、回帰テスト `a_down_server_is_told_at_the_first_passed_key`（サーバが無くプリエディットが無い最初の打鍵で test 段が false のまま知らせが1回出る、以後は出ない、サーバが戻った後に遅れた知らせが出ない）を足した。手順書の `SC6-1`〜`SC6-3` はこの挙動をすでに書いているので変えていない。Verify（`dispatch_driver.py verify --task-id T008`、fmt・clippy（host と x86_64-pc-windows-msvc）・test・`--list` を含む）: pass（exit 0、証跡ではない）。
- 2026-12-07 — orchestrator Verify (sidecar gsd-path-verify/task-t008-verify): pass, exit 0; output tail:
  ```
     Compiling parking_lot v0.11.2
     Compiling sled v0.34.7
     Compiling serde_json v1.0.157
     Compiling serde v1.0.229
     Compiling sekka-protocol v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t008-verify/windows-sekka/protocol)
     Compiling sekka-tip v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t008-verify/windows-sekka/tip)
     Compiling sekka v0.13.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t008-verify/libsekka)
     Compiling sekka-server v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t008-verify/windows-sekka/server)
      Finished `test` profile [unoptimized + debuginfo] target(s) in 2.38s
       Running unittests src/lib.rs (target/debug/build/sekka-protocol/e8f16109216e55ed/out/sekka_protocol-e8f16109216e55ed)
       Running unittests src/lib.rs (target/debug/build/sekka-server/7c231e22bf5d4b10/out/sekka_server-7c231e22bf5d4b10)
       Running unittests src/main.rs (target/debug/build/sekka-server/d3d4a372f2557331/out/sekka_server-d3d4a372f2557331)
       Running tests/appcontainer.rs (target/debug/build/sekka-server/6bed6fed6cc14de1/out/appcontainer-6bed6fed6cc14de1)
       Running tests/sessions.rs (target/debug/build/sekka-server/dba314b667ac2794/out/sessions-dba314b667ac2794)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/d29b53bef6a6bc00/out/sekka_tip-d29b53bef6a6bc00)
       Running tests/client.rs (target/debug/build/sekka-tip/f9e578bf6a5df278/out/client-f9e578bf6a5df278)
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_tip
  ```
- 2026-12-07 — orchestrator regression Verify of T004 (sidecar gsd-path-verify/task-t008-verify): pass, exit 0; output tail:
  ```
     Compiling criterion-plot v0.5.0
     Compiling clap v4.6.0
     Compiling tempfile v3.27.0
     Compiling serde_json v1.0.149
     Compiling serde_derive v1.0.228
     Compiling zerocopy-derive v0.8.42
     Compiling regex v1.12.3
     Compiling tinytemplate v1.2.1
     Compiling sekka v0.13.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t008-verify/libsekka)
     Compiling half v2.7.1
     Compiling ciborium-ll v0.2.2
     Compiling ciborium v0.2.2
     Compiling criterion v0.5.1
      Finished `test` profile [unoptimized + debuginfo] target(s) in 5.62s
    Executable unittests src/lib.rs (target/debug/build/sekka/527ee6841fd4ebc9/out/sekka-527ee6841fd4ebc9)
    Executable unittests bin/sekka-dict-tool.rs (target/debug/build/sekka/8f1a9af0e269fbf7/out/sekka_dict_tool-8f1a9af0e269fbf7)
    Executable tests/realtime_guide.rs (target/debug/build/sekka/74d59772dfec7c22/out/realtime_guide-74d59772dfec7c22)
    Executable tests/romaji_debt.rs (target/debug/build/sekka/ca6bada1239c5c12/out/romaji_debt-ca6bada1239c5c12)
    Executable tests/slash_separator.rs (target/debug/build/sekka/0b33801f2fbc85c1/out/slash_separator-0b33801f2fbc85c1)
    Executable tests/uppercase_rescue.rs (target/debug/build/sekka/e4228529aa108e47/out/uppercase_rescue-e4228529aa108e47)
  ```
