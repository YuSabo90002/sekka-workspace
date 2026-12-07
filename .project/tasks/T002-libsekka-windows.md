---
id: T002
title: libsekka を Windows に対応させる（Windows のターゲット、is_lock_contention の ERROR_LOCK_VIOLATION、ルート CI の libsekka-windows ジョブ）
wave: 1
deps: []
status: done
agent: build_T002
base: 4d2cfc8cf13cb84158edb5f24ca42ec7c04314a7
worktree: null
task_branch: null
files:
  - rust-toolchain.toml
  - flake.nix
  - libsekka/src/dictionary/user_dict.rs
  - libsekka/src/dictionary/immutable_dict.rs
  - libsekka/bin/sekka-dict-tool.rs
  - .github/workflows/ci.yml
  - tools/tests/test_public_workflows.py
---

# T002 — libsekka を Windows に対応させる（Windows のターゲット、is_lock_contention の ERROR_LOCK_VIOLATION、ルート CI の libsekka-windows ジョブ）

## Context

libsekka（crate `sekka` 0.13.0、sled 0.34・memmap2 0.9）は Linux でしかビルド・テストされていない（evidence-codebase.md「ビルド・CI・配布・公開の仕組みはすべて Linux 前提」）。program の wave-1 blocker (1): libsekka が `windows-latest` で fmt・clippy・`build --release`・`test` を通るか（sled・memmap2 の Windows での動作は未実行）。ユーザー辞書のロック待ち `is_lock_contention`（`libsekka/src/dictionary/user_dict.rs:205`）は、sled のエラーの Debug 表現に `WouldBlock` を含むことを条件にしているが、Windows の `LockFileEx` の失敗は ERROR_LOCK_VIOLATION（OS エラー 33）になるので、Windows では待ちが効かず、既存の回帰テスト（`open_waits_for_a_lock_that_another_handle_releases_soon`・`open_gives_up_after_the_wait_limit_when_the_lock_is_kept`・`is_lock_contention_recognises_only_a_held_lock`）は Windows の CI で落ちる見込み（program SYNTHESIS「ユーザー辞書のロック待ちの Windows 対応」）。`sekka-dict-tool.rs:822` のテスト用 `open_raw` も同じ判定を自前で書いている。手元は Linux（NixOS）だけで、ルート flake の dev shell は `fenix.fromToolchainFile ./rust-toolchain.toml` を使う（fenix はファイルの `targets` を読む）。今の toolchain には `x86_64-unknown-linux-gnu` の std しか無い。

## Approach

- `rust-toolchain.toml`: `channel = "1.100.1"` と components は変えず、`targets = ["x86_64-pc-windows-msvc"]` を足す（i686 は M003）。fenix の `sha256` はチャンネルの manifest の値なので変わらない見込み。dev shell の評価が sha256 の不一致で落ちたときだけ `flake.nix` の値を直す。`flake.lock` は変えない。最初の評価で Windows の rust-std を Nix の store に取り込むのにネットワークが要る（coder の実行で取り込む）。
- `is_lock_contention`: Linux の条件（`could not acquire lock on` で始まり `WouldBlock` を含む）はそのまま残し、`#[cfg(windows)]` で同じ接頭辞かつ ERROR_LOCK_VIOLATION の Debug 表現（`Os { code: 33,`）も競合と見る。`#[cfg(windows)]` の中は安全な std の API だけ（憲章 6.2.0 原則 I）。Linux ではコード 33 を競合と見ない（Linux の挙動を変えない）。既存の3つの回帰テストは OS で分けず Windows でも走らせる。合成した Windows のメッセージ（`could not acquire lock on "db": Os { code: 33, kind: Uncategorized, message: "..." }` の形）を競合と見る `#[cfg(windows)]` の単体テスト（名前は `is_lock_contention_accepts_the_windows_lock_violation`）を足す。
- `sekka-dict-tool.rs` の `open_raw` も同じ規則にする（library の関数を `pub` にして呼ぶか、同じ条件を書く。どちらでも Linux の判定は変えない）。
- Windows で落ちうる libsekka のテストの前提（パスの区切り、マップ中の辞書の削除・rename、0444 のパーミッション、`#[cfg(unix)]`）を `user_dict.rs`・`immutable_dict.rs`・`sekka-dict-tool.rs` の中で静的に見直し、Windows だけの手当て（`#[cfg]` や OS に依らない書き方）で直す。Linux で確かめている内容（期待値）は変えない。`sekka-dict-tool` の `#[cfg(unix)]` の読み取り専用のテストは Windows では走らないままでよい（pitfall (p)。Windows の共有モードは辞書の milestone）。files に無いファイルで Windows の失敗が見つかったら NEEDS-ORCHESTRATOR で止める。
- ルート `.github/workflows/ci.yml` に job id `libsekka-windows`（name は `libsekka (Rust, Windows)` など）を既存の `nix` の後に足す: `runs-on: windows-latest`、`defaults.run.working-directory: libsekka`、`actions/checkout@v4`、`dtolnay/rust-toolchain@master`（toolchain 1.100.1、components clippy・rustfmt）、`cargo fmt --check`・`cargo clippy --all-targets -- -D warnings`・`cargo build --release`・`cargo test --all`（既存の `libsekka` ジョブの写し、x64）。`continue-on-error` は付けない。既存の6つのジョブと `on:` は1文字も変えない（INTENT SC9、CHARTER veto 1）。
- `tools/tests/test_public_workflows.py` の `test_root_ci_jobs` の期待の並びに `"libsekka-windows"` を末尾に足す（既存の6つの順と中身は変えない。後の T004・T006 が同じ並びに `windows-sekka`・`windows-sekka-tsf` を足す）。ほかのテストは変えない。
- libsekka の C ABI（`capi.rs`）・`key_options.rs`・`context.rs` は触らない（T003 の範囲）。fcitx5-sekka・`e2e/` は触らない。
- コメントは英語（公開サブツリー）。

## Interface contract

- ルート CI の job id の並び（`tools/tests/test_public_workflows.py::test_root_ci_jobs` が固定する）: `["libsekka", "fcitx5-sekka", "commitlint", "tools-tests", "e2e", "nix", "libsekka-windows", "windows-sekka", "windows-sekka-tsf"]`。T002 が `libsekka-windows`、T004 が `windows-sekka`、T006 が `windows-sekka-tsf` をこの順で末尾に足し、足すたびに同じテストの期待の並びも足す。既存の6つの job の中身と `on:` は誰も変えない。

## Intent coverage

- SC8

## Acceptance criteria

1. `rust-toolchain.toml` は `channel = "1.100.1"` のままで `targets` に `x86_64-pc-windows-msvc` があり、`nix develop` の rustc の sysroot に `lib/rustlib/x86_64-pc-windows-msvc/lib` がある。libsekka の `cargo clippy --target x86_64-pc-windows-msvc --lib --bins --tests -- -D warnings` が手元で通る。
2. SC8（libsekka の分）: ルート CI に `libsekka-windows` ジョブ（`windows-latest`、working-directory `libsekka`、fmt・`clippy --all-targets -- -D warnings`・`build --release`・`test`、`continue-on-error` なし）があり、既存の6つのジョブと `on:` は base（205d4f2）と同じ。`tools/tests/test_public_workflows.py` が通る。Windows での緑はこの PR の CI が証拠（手元では確かめられない）。
3. `is_lock_contention` は Linux では今と同じ条件で、`#[cfg(windows)]` でだけ `Os { code: 33,` を競合と見る。既存の3つのロック待ちの回帰テストは OS で分けておらず Linux で緑。`is_lock_contention_accepts_the_windows_lock_violation` は `#[cfg(windows)]` で、Windows のターゲットの clippy でコンパイルされる。`sekka-dict-tool` の `open_raw` も同じ規則。
4. Linux の libsekka の `cargo fmt --check`・`cargo clippy --all-targets -- -D warnings`・`cargo test`（user_dict と sekka-dict-tool）が緑。`libsekka/src/capi.rs`・fcitx5-sekka・`e2e/` に差分が無い。

## Verify

```bash
set -e
export LC_ALL=C && grep -qxF 'channel = "1.100.1"' rust-toolchain.toml && grep -qE '^targets = \[.*"x86_64-pc-windows-msvc".*\]' rust-toolchain.toml && grep -qF 'Os { code: 33' libsekka/src/dictionary/user_dict.rs && grep -qF 'fn is_lock_contention_accepts_the_windows_lock_violation' libsekka/src/dictionary/user_dict.rs && nix develop --command bash -c 'set -euo pipefail; export CARGO_NET_OFFLINE=true; test -d "$(rustc --print sysroot)/lib/rustlib/x86_64-pc-windows-msvc/lib"; cd libsekka; cargo fmt --check; cargo clippy --offline --all-targets -- -D warnings; cargo test --offline --lib dictionary::user_dict; cargo test --offline --bin sekka-dict-tool; cargo clippy --offline --target x86_64-pc-windows-msvc --lib --bins --tests -- -D warnings; cd ..; python3 -m pytest -p no:cacheprovider -q tools/tests/test_public_workflows.py tools/tests/test_commitlint.py tools/tests/test_libsekka_flake.py' && nix develop --command python3 -c "
import subprocess, yaml
old = yaml.safe_load(subprocess.run(['git', 'show', '205d4f2132ba1142179e1cbd3caf41fa39fad7ad:.github/workflows/ci.yml'], capture_output=True, text=True, check=True).stdout)
new = yaml.safe_load(open('.github/workflows/ci.yml', encoding='utf-8'))
on = lambda w: w.get('on', w.get(True))
assert on(old) == on(new), 'on: が変わった'
for name, job in old['jobs'].items():
    assert new['jobs'].get(name) == job, name + ' が変わった'
job = new['jobs']['libsekka-windows']
assert job['runs-on'] == 'windows-latest'
assert job.get('defaults', {}).get('run', {}).get('working-directory') == 'libsekka'
assert 'continue-on-error' not in job
runs = ' '.join(' '.join(s.get('run', '').split()) for s in job['steps'])
for cmd in ['cargo fmt --check', 'cargo clippy --all-targets -- -D warnings', 'cargo build --release', 'cargo test']:
    assert cmd in runs, cmd
" && git diff --quiet 205d4f2132ba1142179e1cbd3caf41fa39fad7ad -- fcitx5-sekka e2e
```
<!-- 既存の job の比較は base の6つだけを見るので、後の task（T004・T006）が job を足しても落ちない。T004・T006 は ci.yml と test_public_workflows.py を共有するので、その landing でこの Verify が再実行される。そのため T003 が変える capi.rs の不変はここでは見ない（AC4 の capi.rs は reviewer が T002 の diff で見る）。fcitx5-sekka・e2e はこの milestone のどの task も触らない。 -->

Heavy: yes

## Log

- 2026-12-08 — created by planner
- 2026-12-08 — coder build_T002: 実装。`rust-toolchain.toml` に `targets = ["x86_64-pc-windows-msvc"]`（fenix の sha256 は不変で評価が通ったので `flake.nix` は変えていない）。`user_dict.rs` の `is_lock_contention` を `is_lock_contention_message` に分け、Linux の条件（接頭辞＋`WouldBlock`）はそのまま、`#[cfg(windows)]` でだけ `Os { code: 33,` も競合と見る（sled 0.34.7 の config.rs の書式と fs2 の `LockFileEx` を確認）。`#[cfg(windows)]` の単体テスト `is_lock_contention_accepts_the_windows_lock_violation` を追加。既存の3つの回帰テストは OS で分けていない。`sekka-dict-tool.rs` の `open_raw` はテスト側に同じ規則の `is_lock_contention_message` を書いて呼ぶ（library の API は増やさない）。`immutable_dict.rs`・`sekka-dict-tool.rs` の Windows の前提（パス区切り・マップ中の削除・0444・`#[cfg(unix)]`）を静的に見直し、直すべき箇所は無かった（0444 の設定と検証のテストは `#[cfg(unix)]` のまま）。ルート `ci.yml` の末尾に `libsekka-windows`（windows-latest、libsekka ジョブの写し）を追加、既存6ジョブと `on:` は不変。`test_root_ci_jobs` の期待に `"libsekka-windows"` を末尾に追加。Verify（dispatch_driver verify）: pass（Windows ターゲットの clippy、Linux の fmt・clippy・user_dict 40 件・sekka-dict-tool 21 件、tools テスト 87 件）。Windows 実機での緑はこの PR の CI が証拠。
- 2026-12-07 — orchestrator Verify (sidecar gsd-path-verify/task-t002-verify): pass, exit 0; output tail:
  ```
      Checking plotters v0.3.7
      Checking regex-automata v0.4.14
      Checking criterion-plot v0.5.0
      Checking fs2 v0.4.3
      Checking parking_lot v0.11.2
      Checking clap v4.6.0
      Checking sled v0.34.7
      Checking regex v1.12.3
     Compiling serde_derive v1.0.228
     Compiling zerocopy-derive v0.8.42
     Compiling multiversion-macros v0.9.0
      Checking multiversion v0.9.0
      Checking tinytemplate v1.2.1
      Checking sekka v0.13.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t002-verify/libsekka)
      Checking half v2.7.1
      Checking ciborium-ll v0.2.2
      Checking ciborium v0.2.2
      Checking criterion v0.5.1
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 4.46s
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t002-verify' is dirty
  ```
