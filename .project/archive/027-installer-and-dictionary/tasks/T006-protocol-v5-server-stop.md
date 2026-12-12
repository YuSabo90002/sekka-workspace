---
id: T006
title: プロトコルを版 5 にして停止の要求（Request::Stop・Response::Stopping）を足し、サーバが処理中の打鍵を終えて利用者辞書を書き出してから終わるようにし、sekka-server.exe --stop でその利用者のサーバに送る（サーバの統合テストで E6 を縛る）
wave: 2
deps: [T002]
status: done
agent: build_T006
base: bfa343bc3fd9b7c5bc32c09a7546e8f8c560fe96
worktree: null
task_branch: null
files:
  - windows-sekka/protocol/src/lib.rs
  - windows-sekka/server/src/cli.rs
  - windows-sekka/server/src/main.rs
  - windows-sekka/server/src/lib.rs
  - windows-sekka/server/src/owner.rs
  - windows-sekka/server/src/session.rs
  - windows-sekka/server/src/pipe_server.rs
  - windows-sekka/server/src/stop.rs
  - windows-sekka/server/tests/stop.rs
  - windows-sekka/server/tests/candidates.rs
  - windows-sekka/server/tests/common/mod.rs
---

# T006 — 停止の要求と sekka-server.exe --stop

## Context

SYNTHESIS「サーバの停止」（INTENT Q1 (a)・E4・E6・N3）: プロトコルに停止の要求を足して版を 5 に上げ、`sekka-server.exe --stop` がその利用者のサーバに送る。サーバは処理中の打鍵を終え、利用者辞書を書き出し（sled の flush）、パイプを閉じて終わる。インストーラ（T007）は `--stop` を先に呼び、応じない・版が違うときは時間切れの後に強制終了する。今のサーバ（`windows-sekka/server/src/`）は、`pipe_server::run` が `ConnectNamedPipe` を回り続けてプロセスが終わるまで戻らず（`Stopped::AlreadyRunning`・`Failed` だけ）、owner スレッド（`owner.rs` の `Owner::run`）は `Command::Shutdown` で全 context を落としてから `save_user_dict`（`DictHandle::save`、sled の flush）を呼んで終わる。`Server` の `Drop` が `Shutdown` を送る。owner スレッドは1本の列で要求を順に処理する（`Command::Call` は順に答える）。プロトコル（`windows-sekka/protocol/src/lib.rs`）は版 4（`PROTOCOL_VERSION = 4`）で、`Request::Hello` で版を合わせ、違う版には `Response::Error` を返す（`session.rs`）。TIP・設定のダイアログ・testsupport は `PROTOCOL_VERSION` の定数で Hello を送るので、定数を上げれば揃う（版の違う組み合わせは M023 の「つながらない」の扱い）。T002 がサーバのコマンドラインに `Action`（`Serve`・`AddProfile`・`RemoveProfile`）を足した。停止の後に来た TIP の打鍵は M023 の「つながらない」の扱い（素通しと1回の知らせ、E6）で、TIP は変えない。

## Approach

- プロトコル（版 5）: `PROTOCOL_VERSION = 5`、`Request::Stop`（doc に「new in version 5」）、`Response::Stopping`（`Stop` への答え。サーバはこれを返してから、列に先に入っていた要求を終え、利用者辞書を書き出し、プロセスを終える）。版の歴史の doc コメントに版 5 を足す。`frame_every_request_round_trips`・`frame_every_response_round_trips` に新しい形を足す。
- サーバ（owner スレッド）: `Request::Stop` は接続ごとの `Session` でなくサーバ全体の要求として owner スレッドが受ける（`ReloadSettings` と同じ扱い）。owner は `Stopping` を返してから、`Shutdown` と同じ後片付け（全 context を落とし、`save_user_dict`、worker を止める）をして終わる。列で `Stop` より前に入った打鍵は先に答え終わっている（owner スレッドは順に処理する）。`Stop` の後に来た要求・新しい接続は `Disconnected` になる。停止の書き出しは owner スレッドの最後の仕事で、ほかの接続の打鍵を待たせない（LESSONS 024: 打鍵の列に flush を積まない、ここでは列の後に打鍵は来ない）。読み直しの途中（`Reload::opening`）の `Stop` は、開き中の辞書の後始末（worker の停止）をしてから終わる。
- `Server` に停止を待つ手段を足す（例: owner スレッドが終わるまで待つ `Server::wait_stopped(self)` や、停止の要求で owner スレッドが終わったことを知らせるもの）。プロセス内のテストで「`Stop` → owner スレッドが利用者辞書を書き出して終わる → 同じ利用者辞書で `Server::start` し直すと登録した語が残る」を書ける形にする。`ServerConfig` に項目を足さない（LESSONS 026。全項目で組み立てているのは `cli.rs`・`owner.rs` のテスト・`windows-sekka/server/tests/common/mod.rs`・`windows-sekka/server/tests/reload.rs`・`windows-sekka/server/tests/settings.rs`・`windows-sekka/tip/tests/client.rs` で、足すと files の外に及ぶ）。
- `pipe_server::run`: 停止の要求に答えて owner スレッドが書き出しを終えたら戻る（`Stopped::Requested` を足す。`ConnectNamedPipe` の待ちを解くやり方は coder が選ぶ。例えば自分のパイプにつないで待ちを解く）。`main` は `Stopped::Requested` で 0 を返す。書き出しを終える前にプロセスを終えない（N3: 登録した語を黙って失わない）。
- `sekka-server.exe --stop [--endpoint-suffix NAME]`（`cli.rs` の `Action::Stop`、新しい `windows-sekka/server/src/stop.rs`）: その利用者のエンドポイント（`Endpoint::for_user(current_user_sid, suffix)`）に `sekka_protocol::PipeClient` でつなぎ、`Hello { version: PROTOCOL_VERSION }` の後に `Stop` を送り、`Stopping` を受けたら、サーバのプロセスが終わる（インスタンスの名前付きミューテックス `endpoint.instance_name` が無くなる、など）のを最大 5 秒待つ。終了コード: 0 = 止まった、または居なかった（パイプが無い）; 3 = サーバが答えたが拒んだ（版の違う Hello への `Error` など、M026 までの版 4 のサーバ）; 4 = 5 秒以内に終わらなかった、または答えなかった; 2 = 引数の誤り（`--stop` はほかの action と、`--master-dict` などのサーバの引数と一緒に渡すと拒む。`--endpoint-suffix` だけは一緒に渡せる）。何も出力しない・ファイルに書かない。強制終了はしない（インストーラの仕事、T007）。
- テスト `windows-sekka/server/tests/stop.rs`（名前は `e6_` で始める。テストの中で小さな辞書を書く、既存の `windows-sekka/server/tests/common/mod.rs` の書き方に合わせる。`windows-sekka/server/tests/common/mod.rs` に助けの関数を足してよい）:
  - プロセス内（Linux でも走る）: 語を Ctrl-R で登録（`windows-sekka/server/tests/registration.rs` の打鍵の書き方）→ 別の接続から `Stop` → `Stopping` が返る → owner スレッドが終わり、以後の要求は `Disconnected` → 同じ利用者辞書のパスで `Server::start` し直す → 登録した語に変換できる。`Stop` の前に同じ列に積んだ打鍵（別の接続からのもの）が答えられてから止まること。
  - Windows の実の exe（`#[cfg(windows)]`、`CARGO_BIN_EXE_sekka-server` と `--endpoint-suffix`）: パイプで語を登録 → `sekka-server.exe --stop --endpoint-suffix <同じ>` が 0 で終わり、サーバのプロセスが終わっている → 起こし直すと語が残る。居ないエンドポイントへの `--stop` が 0。
  - `cli.rs` の単体テスト（名前に `stop` を含む）で `--stop` の読み取りと拒み（ほかの action・サーバの引数との組み合わせ）を確かめる。
- `windows-sekka/server/tests/candidates.rs` の `e16_previous_version_is_refused` の `assert_eq!(PROTOCOL_VERSION, 4)` を版 5 に合わせる（前の版 4 を拒むことを確かめる形にする）。ほかの既存のテストの期待は変えない。`Request`・`Response` に網羅の `match` があって新しい形でコンパイルが通らないファイルが files の外にあれば、NEEDS-ORCHESTRATOR で止まる（`windows-sekka/tip/src/client.rs`・`windows-sekka/settings/src/reload.rs`・`windows-sekka/testsupport/src/main.rs` は `_` などで受けているのを確かめた）。
- N4（judgment: 「setup の記述とサーバの停止のコードにネットワークへの接続・ダウンロード・送信が無いことを最終レビューが確かめる」）: 停止のコードはローカルの名前付きパイプとミューテックスだけを使い、ソケット・URL・ファイルへの出力を足さない。
- N9（judgment）: TIP は変えない。TIP の読み書きはパイプだけのまま。
- コメントは英語。`unsafe` は Win32 の呼び出しだけで直前に `// SAFETY:`。パニックしない。
- プロトコル版 5 の形（TIP・設定のダイアログ・testsupport は `PROTOCOL_VERSION` の定数で揃う）:
  ```rust
  pub const PROTOCOL_VERSION: u32 = 5;
  pub enum Request { /* … as in version 4 … */
      /// new in version 5: finish the requests queued before this one, save
      /// the user dictionary, and end the server process
      Stop,
  }
  pub enum Response { /* … as in version 4 … */
      /// new in version 5: the answer to Stop, sent before the server saves
      /// the user dictionary and ends
      Stopping,
  }
  ```

## Interface contract


- サーバのコマンドライン（T002 が定義し、T006 が `Stop` を足し、T002・T007 の `windows-sekka/installer/sekka.iss` が呼ぶ）:
  ```rust
  /// What sekka-server.exe does
  #[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
  pub enum Action {
      /// Serve the user's pipe (no action flag)
      #[default]
      Serve,
      /// --add-profile: InstallLayoutOrTip(INPUT_PROFILE, 0) for the calling user
      AddProfile,
      /// --remove-profile: InstallLayoutOrTip(INPUT_PROFILE, ILOT_UNINSTALL)
      RemoveProfile,
  }
  // CommandLine gains `pub action: Action`
  ```
  `sekka-server.exe --add-profile`・`sekka-server.exe --remove-profile`: 成功で終了コード 0、失敗で 1、引数の誤りで 2。サーバとしては動かない。
- サーバのコマンドライン（T006 が T002 の `Action` に `Stop` を足し、T007 の `windows-sekka/installer/sekka.iss` が呼ぶ）: `sekka-server.exe --stop [--endpoint-suffix NAME]`。終了コード 0 = 止まった（利用者辞書を書き出してプロセスが終わった）か居なかった、3 = 答えたが拒んだ（版の違うサーバ）、4 = 5 秒以内に終わらなかった・答えなかった、2 = 引数の誤り。強制終了はしない。
  ```rust
  pub enum Action {
      #[default]
      Serve,
      AddProfile,
      RemoveProfile,
      /// --stop: ask the user's server to stop and wait up to 5 seconds
      Stop,
  }
  ```

## Intent coverage

- SC3
- SC7

## Acceptance criteria

1. SC3（E6 held-out、ruling「停止の要求を受けたサーバは、処理中の打鍵を終えてから利用者辞書を書き出し（sled の flush）、パイプを閉じて終わる。停止の後に来た TIP の打鍵は M023 の「つながらない」の扱い（素通しと1回の知らせ）。サーバの統合テストで、語を登録 → 停止の要求 → 開き直し → 語が残る、を縛る」）: `windows-sekka/server/tests/stop.rs` の `e6_*` のテスト（プロセス内の版は Linux でも走る）が、語を登録 → `Stop`（`Stopping` が返り、先に積んだ打鍵は答えられ、以後は `Disconnected`）→ 同じ利用者辞書で起こし直す → 登録した語に変換できる、を確かめ、緑。
2. SC7: Windows の実の exe のテスト（`#[cfg(windows)]`、`stop.rs`）が `sekka-server.exe --stop --endpoint-suffix` で 0 で終わり、サーバのプロセスが利用者辞書を書き出して終わり、起こし直すと語が残ること、居ないエンドポイントへの `--stop` が 0 であることを確かめる（Windows の CI の windows-sekka ジョブで走る）。`cli.rs` の単体テストが `--stop` の読み取りと拒みを確かめる。停止のコードにネットワーク・ファイルへの出力が無い（N4）。
3. プロトコルが版 5（`Request::Stop`・`Response::Stopping`）で、往復のテストに新しい形が入り、`candidates.rs` の版の確かめが版 5 で前の版を拒むことを確かめ、既存のテスト（`e16_`・`reload` の `e3_`・`e4_`・`keystroke_table_`・`registration_` など）が緑のまま。`ServerConfig` に項目が無い。

## Verify

```bash
set -e; export LC_ALL=C; P=windows-sekka/protocol/src/lib.rs ; grep -qF 'pub const PROTOCOL_VERSION: u32 = 5;' "$P"; grep -qE '^[[:space:]]*Stop,' "$P"; grep -qE '^[[:space:]]*Stopping,' "$P"; grep -qF -- '"--stop"' windows-sekka/server/src/cli.rs ; T=windows-sekka/server/tests/stop.rs ; test -f "$T"; [ "$(grep -cE 'fn e6_[A-Za-z0-9_]*\(' "$T")" -ge 2 ] || { echo "need at least 2 e6_ tests"; exit 1; }; grep -qF 'CARGO_BIN_EXE_sekka-server' "$T"; grep -qF 'cfg(windows)' "$T"; ! grep -nF 'assert_eq!(PROTOCOL_VERSION, 4)' windows-sekka/server/tests/candidates.rs ; test -z "$(grep -rnE 'TcpStream|TcpListener|UdpSocket|https?://' windows-sekka/server/src windows-sekka/protocol/src)" || { echo "N4: network in the server or protocol"; exit 1; }; nix develop --command bash -c 'set -euo pipefail; export CARGO_NET_OFFLINE=true; python3 -m pytest -p no:cacheprovider -q tools/tests/test_windows_installer.py; cd windows-sekka; cargo fmt --all --check; cargo clippy --offline --locked --workspace --all-targets -- -D warnings; cargo clippy --offline --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings; cargo clippy --offline --locked -p sekka-tip --lib --target i686-pc-windows-msvc -- -D warnings; cargo test --offline --locked --workspace; S="$(cargo test --offline --locked -p sekka-server --test stop -- --list 2>/dev/null)"; printf "%s\n" "$S" | grep -qE "(^|::)e6_[A-Za-z0-9_]*: test$" || { echo "no in-process e6_ test runs here"; exit 1; }; C="$(cargo test --offline --locked -p sekka-server --lib -- --list 2>/dev/null)"; printf "%s\n" "$C" | grep -qE "cli::tests::[A-Za-z0-9_]*stop[A-Za-z0-9_]*: test$" || { echo "no cli test for --stop"; exit 1; }; printf "%s\n" "$C" | grep -qE "cli::tests::[A-Za-z0-9_]*profile[A-Za-z0-9_]*: test$" || { echo "the profile cli test is gone"; exit 1; }; L="$(cargo test --offline --locked --workspace -- --list 2>/dev/null)"; for p in keystroke_table_ e16_ registration_ frame_ e1_ e3_ e4_ e6_ e8_ e14_version_error_passes_keys_and_tells_once; do printf "%s\n" "$L" | grep -qE "(^|::)${p}[A-Za-z0-9_]*: test$" || { echo "test $p missing"; exit 1; }; done; echo ok'
```
<!-- 実のパイプでの --stop と exe の終わり方の合否は Windows の CI の windows-sekka ジョブでだけ出る。手元ではプロセス内の E6、cli の単体テスト、版 5 の形、N4 の grep、Windows のターゲットの clippy を確かめる。tools/tests/test_windows_installer.py は T002 の Verify の一部（server の cli を共有するので一緒に走らせる）。 -->

Heavy: yes

## Log

- 2026-12-12 — created by planner
- 2026-12-12 — build_T006: プロトコルを版 5 に（`Request::Stop`・`Response::Stopping`、往復のテストに追加）。owner スレッドが `Stop` を受けて `Stopping` を返し、`Shutdown` と同じ後片付け（context の解放・`save_user_dict`・worker の停止）の後に終わる。`Server` に `StopSignal`（`stop_signal()`）と `wait_stopped(timeout)` を足した（`ServerConfig` は変えない）。`pipe_server::run` は停止の後に自分のパイプへつなぐ waker で `ConnectNamedPipe` を解き `Stopped::Requested` を返し、`main` は 0。`cli.rs` に `Action::Stop`（`--stop` は `--endpoint-suffix` だけと一緒に渡せる）、`stop.rs` に `ask_to_stop`（Transport 越し、Linux でも単体テスト）と Windows の `stop_server`（パイプ→Hello→Stop→インスタンスのミューテックスが消えるまで最大 5 秒、終了コード 0/3/4、出力・ファイル・ネットワーク無し、強制終了しない）。`tests/stop.rs` に e6_ のプロセス内 2 本と `#[cfg(windows)]` の exe 3 本（`CARGO_BIN_EXE_sekka-server`）、`candidates.rs` の E16 を版 5 に。Verify（dispatch_driver verify）: pass（exit 0、"ok"）。Windows の実の exe のテストの合否は Windows の CI でだけ出る。
- 2026-12-12 — orchestrator Verify (sidecar gsd-path-verify/task-t006-verify): pass, exit 0; output tail:
  ```
       Running tests/candidates.rs (target/debug/build/sekka-server/762fef2dab2f8895/out/candidates-762fef2dab2f8895)
       Running tests/full_dict.rs (target/debug/build/sekka-server/ebb10493e17d5c18/out/full_dict-ebb10493e17d5c18)
       Running tests/registration.rs (target/debug/build/sekka-server/f22cc0c5edb8cc93/out/registration-f22cc0c5edb8cc93)
       Running tests/reload.rs (target/debug/build/sekka-server/87bc7741c6b7e220/out/reload-87bc7741c6b7e220)
       Running tests/sessions.rs (target/debug/build/sekka-server/02b0e4947f5b0d9d/out/sessions-02b0e4947f5b0d9d)
       Running tests/settings.rs (target/debug/build/sekka-server/0a924aa31664954e/out/settings-0a924aa31664954e)
       Running tests/stop.rs (target/debug/build/sekka-server/5ac26c8c3016ec92/out/stop-5ac26c8c3016ec92)
       Running unittests src/lib.rs (target/debug/build/sekka-settings/57f0d8fbe5bb3f80/out/sekka_settings-57f0d8fbe5bb3f80)
       Running unittests src/main.rs (target/debug/build/sekka-settings/8f69c6dac9bbde05/out/sekka_settings-8f69c6dac9bbde05)
       Running tests/keyname.rs (target/debug/build/sekka-settings/d145adbf95dcad9b/out/keyname-d145adbf95dcad9b)
       Running tests/resource.rs (target/debug/build/sekka-settings/8555c58f0b44a0ef/out/resource-8555c58f0b44a0ef)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/6d3473e72456ff75/out/sekka_tip-6d3473e72456ff75)
       Running tests/client.rs (target/debug/build/sekka-tip/f91992a7e6ba3bef/out/client-f91992a7e6ba3bef)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_config
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_settings
     Doc-tests sekka_tip
  ```
- 2026-12-12 — orchestrator regression Verify of T002 (sidecar gsd-path-verify/task-t006-verify): pass, exit 0; output tail:
  ```
       Running tests/candidates.rs (target/debug/build/sekka-server/762fef2dab2f8895/out/candidates-762fef2dab2f8895)
       Running tests/full_dict.rs (target/debug/build/sekka-server/ebb10493e17d5c18/out/full_dict-ebb10493e17d5c18)
       Running tests/registration.rs (target/debug/build/sekka-server/f22cc0c5edb8cc93/out/registration-f22cc0c5edb8cc93)
       Running tests/reload.rs (target/debug/build/sekka-server/87bc7741c6b7e220/out/reload-87bc7741c6b7e220)
       Running tests/sessions.rs (target/debug/build/sekka-server/02b0e4947f5b0d9d/out/sessions-02b0e4947f5b0d9d)
       Running tests/settings.rs (target/debug/build/sekka-server/0a924aa31664954e/out/settings-0a924aa31664954e)
       Running tests/stop.rs (target/debug/build/sekka-server/5ac26c8c3016ec92/out/stop-5ac26c8c3016ec92)
       Running unittests src/lib.rs (target/debug/build/sekka-settings/57f0d8fbe5bb3f80/out/sekka_settings-57f0d8fbe5bb3f80)
       Running unittests src/main.rs (target/debug/build/sekka-settings/8f69c6dac9bbde05/out/sekka_settings-8f69c6dac9bbde05)
       Running tests/keyname.rs (target/debug/build/sekka-settings/d145adbf95dcad9b/out/keyname-d145adbf95dcad9b)
       Running tests/resource.rs (target/debug/build/sekka-settings/8555c58f0b44a0ef/out/resource-8555c58f0b44a0ef)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/6d3473e72456ff75/out/sekka_tip-6d3473e72456ff75)
       Running tests/client.rs (target/debug/build/sekka-tip/f91992a7e6ba3bef/out/client-f91992a7e6ba3bef)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_config
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_settings
     Doc-tests sekka_tip
  ```
