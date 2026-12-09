---
id: T011
title: Fix wave 2 cycle 3 review findings in T003, T004
wave: 5
deps: [T003, T004, T010]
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

# T011 — Fix wave 2 cycle 3 review findings in T003, T004

## Context

Repair task created from the wave 2 cycle 3 review of T003, T004.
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
- `capi.rs` の単体テストが足したページ・ラベル・キー・プリエディットの状態の関数を確かめ、Windows の CI のジョブ（候補のページ・ラベル・選び直し・文字種・ヒントの打鍵列を含むサーバの統合テスト）が緑。 — found: T010 の後の Windows の CI の run 48333467781（head 0402c86、attempt 1）で `windows-sekka (Rust, Windows)` が failure。サーバの統合テストは緑（`candidates.rs` 21 passed・`sessions.rs` 9 passed・`appcontainer.rs` 2 passed）だが、同じジョブの `tip/tests/client.rs` の `e4_key_table_in_process` が `client.rs:235`（`nji` vs `Kanji`）で落ちる。原因は前の行の接続の `Command::Close` が owner スレッドで sled の flush（fsync）を走らせ、次の接続の最初の打鍵が 100ms を超えること（詳細は T004/AC4 の行と冒頭の原因の調べ）。ジョブが緑でなく、3回続けての緑の証拠も無い。 fix: 期待値と `KEY_BUDGET`（100ms）は変えずに、ディスクへの flush を要求の道（owner スレッドの命令の列）から外す。(1) 本番のコード（`windows-sekka/server/src/owner.rs`）: `Command::Close` では `save_user_dict` を呼ばない。学習の永続化は sled の背景の定期 flush（libsekka は `sled::open` の既定の設定で開くので `flush_every_ms` = 500ms、`sled-0.34.7/src/config.rs:238`）と、`Shutdown` の後の `run` の末尾の `save_user_dict`（今のまま必ず保存）に任せる。これで T010 が足した `Connection.may_have_learned`・`may_change_user_dict` と `only_requests_that_may_learn_make_a_close_save` は使われなくなるので消す（憲章 I のデッドコードの禁止。`sessions` は `HashMap<u64, Session>` に戻してよい）。T010 の ready の合図（`Server::start` が辞書を開き終えてから返る）と `start_returns_once_the_dictionaries_are_open` は残す。耐久性の引き換え: サーバのプロセスが強制終了・電源断で落ちたとき、直前の約 500ms の学習が失われうる（今は Close のたびに fsync するので、Close 済みの接続の学習は失われない）。学習は利用者の本文ではなく、正常な終了（Shutdown）では必ず保存されるので、この引き換えを取る。これを doc コメントに1行書く。(1') 代わりの案（(1) を採らない場合）: owner の受信を `recv_timeout` にし、Close では「未保存あり」の印だけを付け、命令が来ない時間が一定（例: 2秒）続いたときに flush する。ただしアイドルの直後に打鍵が来るとその打鍵が flush の後ろで待つので、(1) より劣る。別スレッドでの flush は、libsekka の辞書の handle を別スレッドから `sekka_dictionary_save` で触ることになり、スレッド安全の保証が C ABI に無いので採らない。(2) 回帰テスト（Linux のプロセス内で測れるもの）: owner に試験用の保存の遅延（既存の `reply_delay` と同じ形の、`ServerConfig` の試験用の項目。例: `save_delay: Duration`、`save_user_dict` の中で `thread::sleep`）を足し、`server/src/owner.rs` の tests か `tip/tests/client.rs` に「`save_delay` 300ms のサーバで、接続 A が `kanji` + Ctrl-J + Enter（確定 = 学習）を扱って閉じた直後に、新しい接続 B の最初の `ProcessKey`（`K`）が `KEY_BUDGET` 以内に答え、`Client` を通した `Kanji` がプリエディット `Kanji` になる」テストを足す。今の a39cec2 の形ではこのテストが決定的に落ち（300ms 待つ）、(1) で通ることを Log に残す。`e4_key_table_in_process`・`pipe::e4_key_table_over_the_pipe` の期待と、`slow_server`・`a_missing_server_` の「100ms で諦める」テストはそのまま残す。(3) 確かめ: Windows の CI の `windows-sekka (Rust, Windows)` を、修正を含む head で3回続けて緑にし（re-run を含む）、各 run の ID と attempt をレビューに渡す（cycle 2 の要求のまま。1回の緑では flaky でないことを示せない。憲章 II）。

### t004_ac4
Criterion: 版 1 しか話さないサーバにつなぐと、キーは素通しされ M023 の知らせ（`SERVER_DOWN_NOTICE`）が1回だけ出る（`e14_version_error_`、E14 の TIP の側）。M023 の `tip/tests/client.rs` の既存のテストは期待を変えずに通る。
- 版 1 しか話さないサーバにつなぐと、キーは素通しされ M023 の知らせ（`SERVER_DOWN_NOTICE`）が1回だけ出る（`e14_version_error_`、E14 の TIP の側）。M023 の `tip/tests/client.rs` の既存のテストは期待を変えずに通る。 — found: T010（a39cec2）の後も、Windows の CI の run 48333467781（head 0402c86、attempt 1）の `windows-sekka (Rust, Windows)` で M023 の既存のテスト `e4_key_table_in_process` が落ちる（`tip\tests\client.rs:235:9`、`Kanji: the romaji is the preedit`、`left: "nji"`・`right: "Kanji"`）。cycle 2 で落ちた3本（`a_server_notice_is_shown_once`・`a_down_server_is_told_at_the_first_passed_key`・`pipe::e10_`）はこの run で ok で、T010 の ready の合図は効いている。今回は理由が違う（同じ基準が別の理由で落ちた）: 起動直後の辞書を開く待ちではなく、前の行の接続の `Close` の flush。`key_table`（`client.rs:230-`）は行ごとに新しい `Client` を作り、1行目 `kanji` の接続は ProcessKey・Enter（確定 = 学習）を扱ったので T010 の `may_have_learned` が true、その drop の `Command::Close` で owner スレッドが `save_user_dict`（`server/src/owner.rs:217-226`）→ sled の `db.flush()`（`libsekka/src/dictionary/user_dict.rs:360-366`、fsync）を走らせ、2行目 `Kanji` の最初の `K`・`a` がその後ろで待って `KEY_BUDGET`（`tip/src/client.rs:29`）を超えた。T010 の「学習しうる接続だけ保存」はこの経路を覆わない。本番でも、1つのアプリの接続が打って閉じると、ほかのアプリの最初の打鍵がディスクの flush の後ろで待つ欠陥になる（パイプの `serve_connection` も同じ `Close` を積む、`server/src/pipe_server.rs:147-`）。 fix: 期待値と `KEY_BUDGET`（100ms）は変えずに、ディスクへの flush を要求の道（owner スレッドの命令の列）から外す。(1) 本番のコード（`windows-sekka/server/src/owner.rs`）: `Command::Close` では `save_user_dict` を呼ばない。学習の永続化は sled の背景の定期 flush（libsekka は `sled::open` の既定の設定で開くので `flush_every_ms` = 500ms、`sled-0.34.7/src/config.rs:238`）と、`Shutdown` の後の `run` の末尾の `save_user_dict`（今のまま必ず保存）に任せる。これで T010 が足した `Connection.may_have_learned`・`may_change_user_dict` と `only_requests_that_may_learn_make_a_close_save` は使われなくなるので消す（憲章 I のデッドコードの禁止。`sessions` は `HashMap<u64, Session>` に戻してよい）。T010 の ready の合図（`Server::start` が辞書を開き終えてから返る）と `start_returns_once_the_dictionaries_are_open` は残す。耐久性の引き換え: サーバのプロセスが強制終了・電源断で落ちたとき、直前の約 500ms の学習が失われうる（今は Close のたびに fsync するので、Close 済みの接続の学習は失われない）。学習は利用者の本文ではなく、正常な終了（Shutdown）では必ず保存されるので、この引き換えを取る。これを doc コメントに1行書く。(1') 代わりの案（(1) を採らない場合）: owner の受信を `recv_timeout` にし、Close では「未保存あり」の印だけを付け、命令が来ない時間が一定（例: 2秒）続いたときに flush する。ただしアイドルの直後に打鍵が来るとその打鍵が flush の後ろで待つので、(1) より劣る。別スレッドでの flush は、libsekka の辞書の handle を別スレッドから `sekka_dictionary_save` で触ることになり、スレッド安全の保証が C ABI に無いので採らない。(2) 回帰テスト（Linux のプロセス内で測れるもの）: owner に試験用の保存の遅延（既存の `reply_delay` と同じ形の、`ServerConfig` の試験用の項目。例: `save_delay: Duration`、`save_user_dict` の中で `thread::sleep`）を足し、`server/src/owner.rs` の tests か `tip/tests/client.rs` に「`save_delay` 300ms のサーバで、接続 A が `kanji` + Ctrl-J + Enter（確定 = 学習）を扱って閉じた直後に、新しい接続 B の最初の `ProcessKey`（`K`）が `KEY_BUDGET` 以内に答え、`Client` を通した `Kanji` がプリエディット `Kanji` になる」テストを足す。今の a39cec2 の形ではこのテストが決定的に落ち（300ms 待つ）、(1) で通ることを Log に残す。`e4_key_table_in_process`・`pipe::e4_key_table_over_the_pipe` の期待と、`slow_server`・`a_missing_server_` の「100ms で諦める」テストはそのまま残す。(3) 確かめ: Windows の CI の `windows-sekka (Rust, Windows)` を、修正を含む head で3回続けて緑にし（re-run を含む）、各 run の ID と attempt をレビューに渡す（cycle 2 の要求のまま。1回の緑では flaky でないことを示せない。憲章 II）。

## Log

- 2026-12-09 — created by dispatch_driver.py fix-tasks from wave 2 cycle 3
