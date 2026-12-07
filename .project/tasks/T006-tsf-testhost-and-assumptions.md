---
id: T006
title: TSF を通すテスト用ホストの spike をゲートに入れない CI ジョブで回し、手順書に前提の記録の節を作る
wave: 3
deps: [T005]
status: pending
agent: null
base: null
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
