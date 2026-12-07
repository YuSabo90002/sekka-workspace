---
id: T006
title: TSF を通すテスト用ホストの spike をゲートに入れない CI ジョブで回し、手順書に前提の記録の節を作る
wave: 3
deps: [T005]
status: done
agent: build_T006
base: 1c00c65c076ce15e7656ebab6949d66216f0965f
worktree: null
task_branch: null
files:
  - windows-sekka/Cargo.toml
  - windows-sekka/Cargo.lock
  - windows-sekka/tsf-testhost
  - windows-sekka/docs/manual-check.md
  - .github/workflows/ci.yml
  - tools/tests/test_public_workflows.py
---

# T006 — TSF を通すテスト用ホストの spike をゲートに入れない CI ジョブで回し、手順書に前提の記録の節を作る

## Context

program の自動テストの第4層「TSF を通すテスト」: 自前のテスト用ホストが TIP をプロセスで有効にし（`ITfInputProcessorProfileMgr::ActivateProfile(TF_IPPMF_FORPROCESS)` など）、`ITfKeystrokeMgr::KeyDown` で打鍵を流して composition と確定文字列を確かめる。これが GitHub のホスト型 `windows-latest` で安定するかは分からない（program SYNTHESIS「自動テストの方法」confidence low、Still unknown）。安定しなければゲートに入れず記録だけにする（憲章 原則 II の不安定なテストの禁止）。また INTENT SC10 は、この milestone の最初に確かめた前提の結果（Windows での libsekka のテスト、メモ帳と Edge での読み込み、パイプと AppContainer、AppContainer から起こした子のトークン、素通しと順序、Ctrl・Alt のキー、TSF のテスト用ホストの安定性とゲートに入れたか、Defender・SmartScreen の反応）を milestone の記録（手順書・PR）に残し、作り直した決定はその理由を残すことを求める。結果を書き込むのは作者（CI の run と仮想環境を見た後）で、この task はその記録の場所と、TSF のテスト用ホストの spike を作る。

## Approach

- crate `sekka-tsf-testhost`（`windows-sekka/tsf-testhost`、`publish = false`、bin `sekka-tsf-testhost`）を workspace の members に足す。`#[cfg(windows)]` で: TSF を有効にしたスレッドに小さなウィンドウとテキストの受け手（自前の `ITextStoreACP` か、TSF に対応したエディットのコントロール。どちらでもよい）を作り、T005 の `sekka_tip::CLSID_TEXT_SERVICE`・`GUID_PROFILE`（LANGID 0x0411）の TIP をこのプロセスで有効にし、`ITfKeystrokeMgr::KeyDown`／`KeyUp`（または `TestKeyDown`／`KeyDown` の組）で `Kanji` + Ctrl-J と Enter を流し、テキストに `漢字` が入ったかを見る。決めた回数（5回など）繰り返し、各回の結果を `[TSF-HOST] run <n>: ok|fail <理由>` の1行で出し、最後に `[TSF-HOST] summary ok=<n> fail=<m>` を出す。Linux では「Windows 専用」と出して 0 以外で終わってよい（workspace が Linux でビルドとテストができること）。`unsafe` は COM・Win32 の境界だけで `// SAFETY:`。コメントは英語。
- ルート `.github/workflows/ci.yml` に job id `windows-sekka-tsf` を `windows-sekka` の後に足す: `runs-on: windows-latest`、`continue-on-error: true`（ゲートに入れない spike。job の name にも分かるように書く）、working-directory `windows-sekka`、release でビルドし、`regsvr32 /s` で release の出力の `sekka_tip.dll` を登録し、`sekka-server.exe` をテスト用のマスター辞書（T004 の fixture の作り方にならい、テスト用ホストか小さな手順で作る）で起こし、テスト用ホストを走らせ、最後に必ず（`if: always()`）`regsvr32 /s /u` で消す。既存のジョブ（`windows-sekka` を含む）と `on:` は変えない。`tools/tests/test_public_workflows.py::test_root_ci_jobs` の並びに `"windows-sekka-tsf"` を足す。
- 安定性の判断（ゲートに入れるか）はこの task ではしない。何度かの CI の run の結果を作者が前提の記録に書き、ゲートに入れるなら後の milestone で `continue-on-error` を外す（この milestone では外さない）。
- 手順書 `windows-sekka/docs/manual-check.md` の末尾に節「## 前提の記録」を足す。表の列は `| id | 前提 | 確かめ方 | 結果 | 根拠（CI の run の URL・手順書の行） | 作り直した決定と理由 |`、各行の最初のセルが id。行: `A1` Windows での libsekka のテスト（`libsekka-windows` ジョブ、sled・memmap2・`is_lock_contention`）、`A2` メモ帳と Edge への TIP の読み込みと composition（手順書の SC3・SC4 の行）、`A3` パイプと AppContainer（`windows-sekka` ジョブの AppContainer のテスト）、`A4` AppContainer から起こした子のトークン（`windows-sekka` ジョブのログの `[SPIKE] child-token` の行）、`A5` Test 段 TRUE・本番段 pfEaten=FALSE の素通しと確定の後の順序（SC5・E7 の行）、`A6` Ctrl 付き・Alt だけのキーが前面のキーシンクに届くか（SC5-3・SC5-4 の行）、`A7` TSF のテスト用ホストの安定性とゲートに入れたか（`windows-sekka-tsf` ジョブの `[TSF-HOST] summary` の行）、`A8` Defender・SmartScreen の反応（DLL・exe を置いて登録したとき）。結果の欄は空のままにし（作者が書く）、崩れた前提があったときは program SYNTHESIS の該当の決定と、作り直した中身・理由を書く欄であることを説明する（N10 criterion SC10）。PR に貼ることも書く。既存の行（T005 の SC・E・N の行）は変えない。
- libsekka・fcitx5-sekka・`e2e/`・`windows-sekka/tip`・`windows-sekka/server`・`windows-sekka/protocol` は触らない（TIP の不具合を見つけたら NEEDS-ORCHESTRATOR）。

## Interface contract

- ルート CI の job id の並び（`tools/tests/test_public_workflows.py::test_root_ci_jobs` が固定する）: `["libsekka", "fcitx5-sekka", "commitlint", "tools-tests", "e2e", "nix", "libsekka-windows", "windows-sekka", "windows-sekka-tsf"]`。T002 が `libsekka-windows`、T004 が `windows-sekka`、T006 が `windows-sekka-tsf` をこの順で末尾に足し、足すたびに同じテストの期待の並びも足す。既存の6つの job の中身と `on:` は誰も変えない。
- crate `sekka-server`（`windows-sekka/server`、lib `sekka_server`、bin `sekka-server`。T005 のテストが dev-dependency と exe で使う）:
  ```rust
  #[derive(Default)]
  pub struct ServerConfig { pub master_dict: Option<std::path::PathBuf>,
                            pub user_dict: Option<std::path::PathBuf>,
                            pub reply_delay: std::time::Duration /* tests only; zero in production */ }
  pub struct Server;
  impl Server { pub fn start(config: ServerConfig) -> Server;
                pub fn connect_in_process(&self) -> InProcessConnection;
                pub fn shutdown(self); }
  pub struct InProcessConnection; // impl sekka_protocol::Transport + Send; drop = close the connection
  ```
  bin の引数: `sekka-server.exe [--master-dict PATH] [--user-dict PATH] [--endpoint-suffix NAME] [--reply-delay-ms N]`。同じ `Endpoint` のサーバが居ればすぐ 0 で終わる。テストは `sekka-server.exe` を、テストの exe の `current_exe()` の祖先のフォルダを上へたどって `sekka-server.exe` のあるフォルダ（`target/<profile>/`）で探し、見つからなければ親の親にする（cargo 1.100.1 はテストの exe を `target/<profile>/build/<package>/<hash>/out/` に置くため。T004 の `windows-sekka/server/tests/common/mod.rs` の `target_dir` と同じ）。CI はテストの前に同じプロファイルで `cargo build --workspace` する。
- TIP の成果物と手順書の形（T005 が作り、T006 が使う）: `sekka_tip.dll`（workspace の target のプロファイルのフォルダに出る）、`#[cfg(windows)] pub const sekka_tip::CLSID_TEXT_SERVICE: windows::core::GUID` と `#[cfg(windows)] pub const sekka_tip::GUID_PROFILE: windows::core::GUID`（LANGID 0x0411）。手順書 `windows-sekka/docs/manual-check.md` の表の行は `| <id> |` で始まり、T006 が末尾に節「## 前提の記録」（行 `A1`〜`A8`）を足す。T005 の行（SC・E・N の id）は変えない。

## Intent coverage

- SC10

## Acceptance criteria

1. SC10: 手順書に節「## 前提の記録」があり、`A1`〜`A8` の行が INTENT SC10 の前提（Windows での libsekka のテスト、メモ帳と Edge での読み込み、パイプと AppContainer、AppContainer から起こした子のトークン、素通しと順序、Ctrl・Alt のキー、TSF のテスト用ホストの安定性とゲートに入れたか、Defender・SmartScreen の反応）を1つずつ持ち、結果・根拠・作り直した決定と理由の列がある（N10 criterion SC10）。結果は作者が CI の run と仮想環境を見て書き、PR にも貼る（この task の外）。
2. ルート CI に `windows-sekka-tsf` ジョブ（`windows-latest`、`continue-on-error: true`、`regsvr32` で登録して最後に必ず `/u` で消す、テスト用ホストを走らせる）があり、既存のジョブと `on:` は base と同じ。`tools/tests/test_public_workflows.py` が通る。
3. テスト用ホストが `ITfKeystrokeMgr` で打鍵を流し、各回と集計を `[TSF-HOST]` の行で出す。Linux で `cargo clippy --workspace --all-targets`（ホストと `--target x86_64-pc-windows-msvc`）・`cargo test --workspace` が緑で、T004・T005 の Verify も通る。

## Verify

```bash
set -e
export LC_ALL=C && G=windows-sekka/docs/manual-check.md && grep -qxF '## 前提の記録' "$G" && for id in A1 A2 A3 A4 A5 A6 A7 A8; do grep -qE "^\| $id \|" "$G" || { echo "manual-check lacks row $id"; exit 1; }; done && for k in 'libsekka-windows' '[SPIKE] child-token' '[TSF-HOST] summary' 'Defender' 'SmartScreen' '作り直した決定と理由'; do grep -qF "$k" "$G" || { echo "manual-check lacks $k"; exit 1; }; done && grep -rqF 'ITfKeystrokeMgr' windows-sekka/tsf-testhost/src && grep -rqF '[TSF-HOST] summary' windows-sekka/tsf-testhost/src && nix develop --command python3 -c "
import subprocess, yaml, tomllib
m = tomllib.load(open('windows-sekka/Cargo.toml', 'rb'))['workspace']['members']
assert 'tsf-testhost' in m, m
old = yaml.safe_load(subprocess.run(['git', 'show', '205d4f2132ba1142179e1cbd3caf41fa39fad7ad:.github/workflows/ci.yml'], capture_output=True, text=True, check=True).stdout)
new = yaml.safe_load(open('.github/workflows/ci.yml', encoding='utf-8'))
on = lambda w: w.get('on', w.get(True))
assert on(old) == on(new)
for name, job in old['jobs'].items():
    assert new['jobs'].get(name) == job, name
names = list(new['jobs'])
assert names[-3:] == ['libsekka-windows', 'windows-sekka', 'windows-sekka-tsf'], names
job = new['jobs']['windows-sekka-tsf']
assert job['runs-on'] == 'windows-latest' and job.get('continue-on-error') is True
assert 'continue-on-error' not in new['jobs']['windows-sekka']
runs = [' '.join(s.get('run', '').split()) for s in job['steps']]
joined = ' '.join(runs)
assert 'regsvr32' in joined and 'sekka-tsf-testhost' in joined
unreg = [s for s in job['steps'] if '/u' in s.get('run', '') and 'regsvr32' in s.get('run', '')]
assert unreg and all(str(s.get('if', '')).startswith('always()') for s in unreg), unreg
" && nix develop --command bash -c 'set -euo pipefail; export CARGO_NET_OFFLINE=true; (cd windows-sekka && cargo fmt --all --check && cargo clippy --offline --locked --workspace --all-targets -- -D warnings && cargo clippy --offline --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings && cargo test --offline --locked --workspace); python3 -m pytest -p no:cacheprovider -q tools/tests/test_public_workflows.py'
```

Heavy: yes

## Log

- 2026-12-08 — created by planner
- 2026-12-08 — orchestrator: 計画の欠けを直した（wave 1 cycle 1 の review の warning）。Interface contract の `sekka-server.exe` の探し方を T004 の実装（祖先をたどる）に揃えた。
- 2026-12-08 — coder build_T006: crate `sekka-tsf-testhost`（`windows-sekka/tsf-testhost`、publish = false）を members に足した。`#[cfg(windows)]` の host は、自前の最小の `ITextStoreACP`（平文・選択1つ・同期の lock と非同期の lock の待ち行列）とスレッドの `ITfThreadMgr` を作り、`ITfInputProcessorProfileMgr::ActivateProfile(TF_IPPMF_FORPROCESS)` で `sekka_tip::CLSID_TEXT_SERVICE`・`GUID_PROFILE` を有効にして `GetActiveProfile` で確かめ、各回に新しい文書へ `Kanji` + Ctrl-J と Enter を `ITfKeystrokeMgr::TestKeyDown`→`KeyDown`（離しも同じ）で流す（Shift・Ctrl は `SetKeyboardState`）。Ctrl-J の後に文書が `漢字` で composition が開いていること、Enter がアプリへ素通しされ、文書が `漢字` のまま composition が閉じていることを見る。5回、`[TSF-HOST] run <n>: ok|fail <理由>` と `[TSF-HOST] summary ok=<n> fail=<m>` を出し、全部 ok のときだけ 0 で終わる。テスト用のマスター辞書（サーバのテストと同じ見出し）は host が一時フォルダに `write_dict` で書き、同じフォルダの `sekka-server.exe` を `sekka_tip::launch::launch_server` でその辞書と一時のユーザー辞書で起こして Hello が返るまで待ち、最後に止める（CI のステップでサーバを背景に置くより確実なので、Approach の「テスト用ホストか小さな手順で作る」をホスト側で満たした）。打鍵・報告の行・lParam は `script.rs` に分けて Linux でも単体テスト（3件）。Linux の main は「Windows only」で 1 を返す。ルート CI の末尾に `windows-sekka-tsf`（windows-latest、`continue-on-error: true`、name に spike と明記、release でビルド→`regsvr32 /s` で登録→host を実行→`if: always()` で `regsvr32 /s /u`）を足し、`test_root_ci_jobs` の並びに足した。手順書の末尾に「## 前提の記録」（A1〜A8、列は指定どおり）を足し、結果の欄は空のまま、CI run 47928555286（PR #24 の be853dd）での観測を A1・A3・A4 の根拠の欄に「観測」として転記した。既存の行は変えていない。
- 2026-12-08 — coder build_T006: Verify（dispatch_driver verify）pass（exit 0。fmt・clippy ホストと x86_64-pc-windows-msvc・cargo test --workspace・test_public_workflows.py 38 passed）。Windows での実行は CI の `windows-sekka-tsf` が初めて（この環境では走らせられない）。
- 2026-12-07 — orchestrator Verify (sidecar gsd-path-verify/task-t006-verify): pass, exit 0; output tail:
  ```
     Compiling sled v0.34.7
     Compiling serde v1.0.229
     Compiling serde_json v1.0.157
     Compiling sekka-protocol v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t006-verify/windows-sekka/protocol)
     Compiling sekka-tip v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t006-verify/windows-sekka/tip)
     Compiling sekka v0.13.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t006-verify/libsekka)
     Compiling sekka-server v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t006-verify/windows-sekka/server)
      Finished `test` profile [unoptimized + debuginfo] target(s) in 2.40s
       Running unittests src/lib.rs (target/debug/build/sekka-protocol/e8f16109216e55ed/out/sekka_protocol-e8f16109216e55ed)
       Running unittests src/lib.rs (target/debug/build/sekka-server/3e83aff0779734ff/out/sekka_server-3e83aff0779734ff)
       Running unittests src/main.rs (target/debug/build/sekka-server/09a1a466aff14de7/out/sekka_server-09a1a466aff14de7)
       Running tests/appcontainer.rs (target/debug/build/sekka-server/d77eb44476bfc860/out/appcontainer-d77eb44476bfc860)
       Running tests/sessions.rs (target/debug/build/sekka-server/103105a56575231a/out/sessions-103105a56575231a)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/c403480a76b7f0d7/out/sekka_tip-c403480a76b7f0d7)
       Running tests/client.rs (target/debug/build/sekka-tip/251db27546d9cef7/out/client-251db27546d9cef7)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_tip
  ```
- 2026-12-07 — orchestrator regression Verify of T002 (sidecar gsd-path-verify/task-t006-verify): pass, exit 0; output tail:
  ```
      Checking regex-automata v0.4.14
      Checking plotters v0.3.7
      Checking criterion-plot v0.5.0
      Checking clap v4.6.0
      Checking fs2 v0.4.3
      Checking parking_lot v0.11.2
      Checking sled v0.34.7
      Checking regex v1.12.3
     Compiling serde_derive v1.0.228
     Compiling zerocopy-derive v0.8.42
     Compiling multiversion-macros v0.9.0
      Checking multiversion v0.9.0
      Checking tinytemplate v1.2.1
      Checking sekka v0.13.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t006-verify/libsekka)
      Checking half v2.7.1
      Checking ciborium-ll v0.2.2
      Checking ciborium v0.2.2
      Checking criterion v0.5.1
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 4.67s
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t006-verify' is dirty
  ```
- 2026-12-07 — orchestrator regression Verify of T004 (sidecar gsd-path-verify/task-t006-verify): pass, exit 0; output tail:
  ```
       Running tests/client.rs (target/debug/build/sekka-tip/251db27546d9cef7/out/client-251db27546d9cef7)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_tip
     Compiling serde_core v1.0.228
     Compiling serde v1.0.228
     Compiling syn v2.0.117
     Compiling serde_derive v1.0.228
     Compiling serde_json v1.0.149
     Compiling sekka v0.13.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t006-verify/libsekka)
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 2.01s
     Compiling sekka v0.13.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t006-verify/libsekka)
      Finished `test` profile [unoptimized + debuginfo] target(s) in 0.22s
    Executable unittests src/lib.rs (target/debug/build/sekka/527ee6841fd4ebc9/out/sekka-527ee6841fd4ebc9)
    Executable unittests bin/sekka-dict-tool.rs (target/debug/build/sekka/8f1a9af0e269fbf7/out/sekka_dict_tool-8f1a9af0e269fbf7)
    Executable tests/realtime_guide.rs (target/debug/build/sekka/74d59772dfec7c22/out/realtime_guide-74d59772dfec7c22)
    Executable tests/romaji_debt.rs (target/debug/build/sekka/ca6bada1239c5c12/out/romaji_debt-ca6bada1239c5c12)
    Executable tests/slash_separator.rs (target/debug/build/sekka/0b33801f2fbc85c1/out/slash_separator-0b33801f2fbc85c1)
    Executable tests/uppercase_rescue.rs (target/debug/build/sekka/e4228529aa108e47/out/uppercase_rescue-e4228529aa108e47)
  ```
- 2026-12-07 — orchestrator regression Verify of T005 (sidecar gsd-path-verify/task-t006-verify): pass, exit 0; output tail:
  ```
  running 0 tests
  
  test result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
  
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t006-verify' is dirty
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.02s
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.02s
      Finished `test` profile [unoptimized + debuginfo] target(s) in 0.02s
       Running unittests src/lib.rs (target/debug/build/sekka-protocol/e8f16109216e55ed/out/sekka_protocol-e8f16109216e55ed)
       Running unittests src/lib.rs (target/debug/build/sekka-server/3e83aff0779734ff/out/sekka_server-3e83aff0779734ff)
       Running unittests src/main.rs (target/debug/build/sekka-server/09a1a466aff14de7/out/sekka_server-09a1a466aff14de7)
       Running tests/appcontainer.rs (target/debug/build/sekka-server/d77eb44476bfc860/out/appcontainer-d77eb44476bfc860)
       Running tests/sessions.rs (target/debug/build/sekka-server/103105a56575231a/out/sessions-103105a56575231a)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/c403480a76b7f0d7/out/sekka_tip-c403480a76b7f0d7)
       Running tests/client.rs (target/debug/build/sekka-tip/251db27546d9cef7/out/client-251db27546d9cef7)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_tip
  ```
