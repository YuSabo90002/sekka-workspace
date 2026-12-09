---
id: T010
title: Fix wave 2 cycle 2 review findings in T003, T004
wave: 4
deps: [T003, T004]
status: pending
agent: null
base: null
worktree: null
task_branch: null
files:
  - windows-sekka/Cargo.lock
  - windows-sekka/Cargo.toml
  - windows-sekka/protocol/src/lib.rs
  - windows-sekka/server/src/owner.rs
  - windows-sekka/server/src/session.rs
  - windows-sekka/server/tests/candidates.rs
  - windows-sekka/server/tests/common/mod.rs
  - windows-sekka/server/tests/sessions.rs
  - windows-sekka/tip/Cargo.toml
  - windows-sekka/tip/src/client.rs
  - windows-sekka/tip/src/lib.rs
  - windows-sekka/tip/src/placement.rs
  - windows-sekka/tip/src/register.rs
  - windows-sekka/tip/src/tsf/candidate_ui.rs
  - windows-sekka/tip/src/tsf/edit.rs
  - windows-sekka/tip/src/tsf/mod.rs
  - windows-sekka/tip/src/tsf/notice.rs
  - windows-sekka/tip/src/tsf/popup.rs
  - windows-sekka/tip/tests/client.rs
---

# T010 — Fix wave 2 cycle 2 review findings in T003, T004

## Context

Repair task created from the wave 2 cycle 2 review of T003, T004.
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

1. `capi.rs` の単体テストが足したページ・ラベル・キー・プリエディットの状態の関数を確かめ、Windows の CI のジョブ（候補のページ・ラベル・選び直し・文字種・ヒントの打鍵列を含むサーバの統合テスト）が緑。
2. 版 1 しか話さないサーバにつなぐと、キーは素通しされ M023 の知らせ（`SERVER_DOWN_NOTICE`）が1回だけ出る（`e14_version_error_`、E14 の TIP の側）。M023 の `tip/tests/client.rs` の既存のテストは期待を変えずに通る。

## Verify

```bash
set -e
(
set -e
export LC_ALL=C && grep -qF 'pub const PROTOCOL_VERSION: u32 = 2;' windows-sekka/protocol/src/lib.rs && for p in page_labels_ reselect_ hint_ e5_ e6_ e7_ e9_ guide_and_candidates_ click_ e14_version_; do grep -qE "fn ${p}" windows-sekka/server/tests/candidates.rs || { echo "missing $p in candidates.rs"; exit 1; }; done && test -z "$(grep -rnE 'sekka::(context|dictionary|key_options|key_map|candidate|romaji|conversion|hint|fuzzy|kana_romaji|roman_index|symspell)' windows-sekka/server/src)" && test -z "$(grep -nE 'println!|eprintln!|print!|dbg!|std::fs|TcpStream|TcpListener|UdpSocket' windows-sekka/server/src/session.rs windows-sekka/protocol/src/lib.rs)" && grep -qF 'sekka_context_set_hint_key_with_modifiers' windows-sekka/server/src/session.rs && grep -qF 'sekka_context_get_page_label' windows-sekka/server/src/session.rs && grep -qF 'sekka_context_get_preedit_state' windows-sekka/server/src/session.rs && nix develop --command bash -c 'set -euo pipefail; export CARGO_NET_OFFLINE=true; cd windows-sekka; cargo fmt --all --check; cargo clippy --offline --locked --workspace --all-targets -- -D warnings; cargo clippy --offline --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings; cargo test --offline --locked --workspace; L="$(cargo test --offline --locked --workspace -- --list 2>/dev/null)"; for p in page_labels_ reselect_ hint_ e5_ e6_ e7_ e9_ guide_and_candidates_ click_ e14_version_ keystroke_table_ e14_connections_ frame_; do printf "%s\n" "$L" | grep -qE "(^|::)${p}[A-Za-z0-9_]*: test$" || { echo "missing test $p"; exit 1; }; done'
)
(
set -e
export LC_ALL=C && grep -qF 'fn e2_' windows-sekka/tip/src/placement.rs && grep -qE 'pub fn popup_position' windows-sekka/tip/src/placement.rs && grep -qE 'pub fn click' windows-sekka/tip/src/client.rs && for p in view_ click_ e14_version_error_; do grep -qE "fn ${p}" windows-sekka/tip/tests/client.rs || { echo "missing $p in tip/tests/client.rs"; exit 1; }; done && for s in WS_EX_NOACTIVATE MA_NOACTIVATE WS_EX_TOOLWINDOW WS_EX_TOPMOST EVENT_OBJECT_IME_SHOW EVENT_OBJECT_IME_HIDE EVENT_OBJECT_IME_CHANGE ITfCandidateListUIElement_Impl ITfCandidateListUIElementBehavior BeginUIElement EndUIElement GetTextExt; do grep -rqF "$s" windows-sekka/tip/src/tsf || { echo "missing $s in tip/src/tsf"; exit 1; }; done && grep -qF 'GUID_TFCAT_TIPCAP_UIELEMENTENABLED' windows-sekka/tip/src/register.rs && test -z "$(grep -rnE 'SetProcessDPIAware|SetProcessDpiAwareness|SetThreadDpiAwarenessContext|SetProcessDpiAwarenessContext' windows-sekka/tip/src)" && test -z "$(grep -rnE 'println!|eprintln!|print!|dbg!|std::fs|OutputDebugString' windows-sekka/tip/src)" && nix develop --command bash -c 'set -euo pipefail; export CARGO_NET_OFFLINE=true; cd windows-sekka; cargo fmt --all --check; cargo clippy --offline --locked --workspace --all-targets -- -D warnings; cargo clippy --offline --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings; cargo test --offline --locked --workspace; L="$(cargo test --offline --locked --workspace -- --list 2>/dev/null)"; for p in e2_ view_ click_ e14_version_error_ e4_ e8_ page_labels_; do printf "%s\n" "$L" | grep -qE "(^|::)${p}[A-Za-z0-9_]*: test$" || { echo "missing test $p"; exit 1; }; done'
)
```

Heavy: yes

## Review findings

### sc7
Criterion: `capi.rs` の単体テストが足したページ・ラベル・キー・プリエディットの状態の関数を確かめ、Windows の CI のジョブ（候補のページ・ラベル・選び直し・文字種・ヒントの打鍵列を含むサーバの統合テスト）が緑。
- `capi.rs` の単体テストが足したページ・ラベル・キー・プリエディットの状態の関数を確かめ、Windows の CI のジョブ（候補のページ・ラベル・選び直し・文字種・ヒントの打鍵列を含むサーバの統合テスト）が緑。 — found: Windows の CI の `windows-sekka (Rust, Windows)` のジョブが run 48321535242（head 09b33e2、wave 2 の全 landing を含む）の attempt 1・2 とも failure。サーバの統合テストは緑だが、同じジョブの `cargo test --workspace --locked -- --show-output` で `tip/tests/client.rs` の M023 のテスト（attempt 1: `pipe::e10_two_tips_starting_the_server_at_once_share_one`、attempt 2: `a_server_notice_is_shown_once`・`a_down_server_is_told_at_the_first_passed_key`）が、起動直後のサーバへの最初の打鍵が 100ms を超えて素通しされて落ちる（詳細は T004/AC4 の行と冒頭の原因の調べ。同じ症状は master c7bb533 の run 48300892682 の `pipe::e4_key_table_over_the_pipe` にもある）。ジョブが緑でない。 fix: 期待値と `KEY_BUDGET`（100ms、憲章 IV の遅延の上限から来る本番の値）は変えずに、「待ち受けている＝答えられる」にする。(1) 本番のコード: `windows-sekka/server/src/owner.rs` の `Server::start` が、owner スレッドの `Owner::open`（辞書を開く）が終わるまで待ってから返す（例: スレッドから `mpsc` の ready の合図を1つ送り、`start` がそれを受けてから `Server` を返す）。これで `pipe_server::run` がパイプを作るのは辞書を開いた後になり、TIP の最初の打鍵の 100ms に辞書を開く時間が入らない（本番でも、自動起動直後の最初の打鍵が素通しになりにくくなる）。(2) テスト: `tip/tests/client.rs` で、サーバを起こした直後に最初の打鍵の変換を確かめるテスト（`a_server_notice_is_shown_once`・`a_down_server_is_told_at_the_first_passed_key` の `restart` の後・`pipe::e10_` の `wait_listening` の後・`pipe::e4_key_table_over_the_pipe` など、`InProcess::start`/`restart` と `RunningServer::start`/`wait_listening` の後に `Client` を作るもの）は、(1) があれば準備の待ちが要らないことを確かめ、残るなら `empty_preedit` と同じく生の `Hello` を長い時間切れ（5秒）で1往復してから `Client` に渡す（準備の待ちであって、打鍵の判定や 100ms の上限は緩めない）。`slow_server`・`a_missing_server_` の「100ms で諦める」テストはそのまま残す。(3) debug ビルドの遅さを疑って `[profile.dev.package.sekka] opt-level` を上げる案は、落ちた打鍵で libsekka の計算が重い証拠が無い（ガイドの窓も候補の窓も閉じている）ので、(1)(2) で直らないときだけ、計測を添えて検討する。(4) 確かめ: Windows の CI の `windows-sekka (Rust, Windows)` を少なくとも3回（re-run を含む）続けて緑にし、各 run の ID をレビューに渡す（M023 の master c7bb533 でも同じ症状が出ており、1回の緑では flaky でないことを示せない。憲章 II は既定ブランチでの不安定なテストを許さない）。

### t004_ac4
Criterion: 版 1 しか話さないサーバにつなぐと、キーは素通しされ M023 の知らせ（`SERVER_DOWN_NOTICE`）が1回だけ出る（`e14_version_error_`、E14 の TIP の側）。M023 の `tip/tests/client.rs` の既存のテストは期待を変えずに通る。
- 版 1 しか話さないサーバにつなぐと、キーは素通しされ M023 の知らせ（`SERVER_DOWN_NOTICE`）が1回だけ出る（`e14_version_error_`、E14 の TIP の側）。M023 の `tip/tests/client.rs` の既存のテストは期待を変えずに通る。 — found: Linux では通るが、Windows の CI の run 48321535242（head 09b33e2）の `windows-sekka (Rust, Windows)` で M023 の既存のテストが落ちる: attempt 1 は `pipe::e10_two_tips_starting_the_server_at_once_share_one`（`tip/tests/client.rs:994`、`left: "あんじ"`・`right: "漢字"`）、attempt 2 は `a_server_notice_is_shown_once`（`client.rs:456`、知らせが `SERVER_DOWN_NOTICE`）と `a_down_server_is_told_at_the_first_passed_key`（`client.rs:519`、`left: "んじ"`・`right: "漢字"`）。共通の症状は、直前に起動したサーバへの最初の1〜2打鍵が `KEY_BUDGET`（`tip/src/client.rs:29`）を超えて素通しされること。原因は wave 2 のサーバの計算ではなく（落ちた打鍵ではガイドも候補の窓も閉じている、冒頭の原因の調べ）、`Server::start`（`server/src/owner.rs`）が辞書を開く前に返り `pipe_server::run`（`server/src/pipe_server.rs:74-`）がすぐ待ち受けるため、最初の打鍵の 100ms に辞書を開く待ちと、時間切れの接続の `Close` → `save_user_dict` の書き込みが入ること。同じ症状が wave 2 より前の master c7bb533 の run 48300892682 でも `pipe::e4_key_table_over_the_pipe`（`client.rs:228`、`anji`/`kanji`）で出ており、M023 からある flaky なテストが wave 2 の run で2回続けて出た形。 fix: 期待値と `KEY_BUDGET`（100ms、憲章 IV の遅延の上限から来る本番の値）は変えずに、「待ち受けている＝答えられる」にする。(1) 本番のコード: `windows-sekka/server/src/owner.rs` の `Server::start` が、owner スレッドの `Owner::open`（辞書を開く）が終わるまで待ってから返す（例: スレッドから `mpsc` の ready の合図を1つ送り、`start` がそれを受けてから `Server` を返す）。これで `pipe_server::run` がパイプを作るのは辞書を開いた後になり、TIP の最初の打鍵の 100ms に辞書を開く時間が入らない（本番でも、自動起動直後の最初の打鍵が素通しになりにくくなる）。(2) テスト: `tip/tests/client.rs` で、サーバを起こした直後に最初の打鍵の変換を確かめるテスト（`a_server_notice_is_shown_once`・`a_down_server_is_told_at_the_first_passed_key` の `restart` の後・`pipe::e10_` の `wait_listening` の後・`pipe::e4_key_table_over_the_pipe` など、`InProcess::start`/`restart` と `RunningServer::start`/`wait_listening` の後に `Client` を作るもの）は、(1) があれば準備の待ちが要らないことを確かめ、残るなら `empty_preedit` と同じく生の `Hello` を長い時間切れ（5秒）で1往復してから `Client` に渡す（準備の待ちであって、打鍵の判定や 100ms の上限は緩めない）。`slow_server`・`a_missing_server_` の「100ms で諦める」テストはそのまま残す。(3) debug ビルドの遅さを疑って `[profile.dev.package.sekka] opt-level` を上げる案は、落ちた打鍵で libsekka の計算が重い証拠が無い（ガイドの窓も候補の窓も閉じている）ので、(1)(2) で直らないときだけ、計測を添えて検討する。(4) 確かめ: Windows の CI の `windows-sekka (Rust, Windows)` を少なくとも3回（re-run を含む）続けて緑にし、各 run の ID をレビューに渡す（M023 の master c7bb533 でも同じ症状が出ており、1回の緑では flaky でないことを示せない。憲章 II は既定ブランチでの不安定なテストを許さない）。

## Log

- 2026-12-09 — created by dispatch_driver.py fix-tasks from wave 2 cycle 2
