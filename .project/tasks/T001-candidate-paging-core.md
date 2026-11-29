---
id: T001
title: libsekka の選び直しを Enter で確定と改行、ページ送り、ラベルのキーでの確定にし、選ぶキーを渡す C ABI を入れ、版を 0.10.0 にする
wave: 1
deps: []
status: done
agent: build_T001
base: 8b496a3bf5d97d80b9144be582b7b02754cee919
worktree: null
task_branch: null
files:
  - libsekka/src/context.rs
  - libsekka/src/capi.rs
  - libsekka/src/key_options.rs
  - libsekka/src/lib.rs
  - libsekka/tests/realtime_guide.rs
  - libsekka/tests/romaji_debt.rs
  - libsekka/tests/slash_separator.rs
  - libsekka/tests/uppercase_rescue.rs
  - libsekka/Cargo.toml
  - libsekka/Cargo.lock
---

# T001 — libsekka の選び直しを Enter で確定と改行、ページ送り、ラベルのキーでの確定にし、選ぶキーを渡す C ABI を入れ、版を 0.10.0 にする

## Context

M013 は候補ウィンドウ（選び直し）を SKK に近い操作にする（`.project/intent/INTENT.md`）。選び直し中のキーは `libsekka/src/capi.rs` の `handle_selecting_key` が扱い、今は変換キー（`TriggerKey`、フロントエンドは `sekka_context_trigger` で渡す）・Ctrl-J・Ctrl-N で次の候補（`context.rs` の `next_candidate`）、Ctrl-P で前の候補（`prev_candidate`）、Enter・KP_Enter・Ctrl-M で `confirm`（決めて閉じ、確定は次のキーまで遅延）。第1候補の表示中（Input 状態で `last_commit` がある）の Enter は確定して転送フラグ（`sekka_context_take_forward_key`）を立てる。単語登録中は `handle_registration_key` が Enter で登録を終える。fcitx5 側の設定・ラベル表示・並び・E2E・README は T002 が行う。

## Approach

- 規則は INTENT.md の SC1〜SC3 と Edge coverage の Detail が正。
- Enter（SC1）: 選び直し中の Enter・KP_Enter・Ctrl-M は、選んでいる候補を確定し（学習は今の確定と同じ）、第1候補の表示中の Enter と同じく転送フラグを立てて押したキーをフロントエンドに転送させる。単語登録中の Enter（`handle_registration_key` の 1）は今と同じ。
- 選ぶキー（SC2）: 選ぶキーの列（既定 `asdfjkl`）を context に持ち、選び直し中に修飾の無いそのキー（小文字の英字・数字の keysym そのもの）が来たら、表示中のページ（`(index / ページの件数) * ページの件数` から始まる範囲）のその位置の候補を選んで確定する（転送しない）。その位置に候補が無ければ消費して何もしない（E2）。大文字・ラベルに無いキーは今の処理（選んでいる候補を確定して次のローマ字など）へ落とす（E3・E4）。単語登録の中の選び直しでもラベルのキーが使え、選んだ候補は今の確定と同じく登録する単語に入る（E6）。
- ページ送り（SC3）: 選び直し中の次の候補（変換キー・`sekka_context_trigger`・Ctrl-J・Ctrl-N）は次のページの先頭へ、Ctrl-P は前のページの先頭へ動く。最後のページの次は最初のページ、最初の前は最後のページ、1ページだけなら同じページの先頭（E1）。開いたとき（`begin_reselect`）の選ぶ位置は今と同じ（第1候補＝1ページ目の先頭）。Esc・Ctrl-G・BackSpace・Ctrl-A/U/I/K/L/E・Ctrl-R・Space・`q` は今と同じ（E7）。ヒントで絞り込んだ候補もそのままページに分ける（E8）。ページを移る操作は確定も転送もしない（N9）。
- 選び直しの外（ローマ字の入力中・第1候補の表示中）のキーの動きは変えない（N1）。
- 既存の単体テスト（`capi.rs`・`context.rs` の `#[cfg(test)]`、`libsekka/tests/*.rs`）で、置き換えた動き（選び直し中の次・前の1つずつの移動、選び直し中の Enter・Ctrl-M が決めて閉じるだけ）を確かめている所だけ、期待値を新しい動きに直す。それ以外の期待値は変えない（INTENT SC7・N4）。変えたテストの名前を Log に書く。
- FFI の関数はパニックを `catch_unwind` で捕捉する。`unsafe` は `capi.rs` だけ。公開型・関数に英語の doc コメント。
- 版: `libsekka/Cargo.toml` の `[package]` を `version = "0.10.0"` にし、`libsekka/Cargo.lock` は `name = "sekka"` の項の `version` の1行だけを変える。
- N2（judgment）: どの候補を選ぶか・ページの位置は libsekka だけで決める。N6（judgment）: push・タグを付けない。

## Interface contract

- C ABI 関数 `sekka_context_set_selection_keys`（Rust 側の定義は T001 の `libsekka/src/capi.rs`、C の宣言は T002 の `fcitx5-sekka/src/sekka.h`）:
  - Rust: `pub unsafe extern "C" fn sekka_context_set_selection_keys(ctx: *mut SekkaContextFfi, keys: *const c_char) -> c_int`
  - C: `int sekka_context_set_selection_keys(SekkaContextFfi *ctx, const char *keys);`
  - `keys`: NUL 終端の ASCII 文字列。1〜10 文字で、どの文字も小文字の英字（a-z）か数字（0-9）で、重複が無いものだけを受け付ける。文字の並びがラベルの並び（1ページの件数は文字数）。
  - 返り値: 反映したら 1。`ctx` か `keys` が NULL、受け付けない値、パニックのときは 0 で、それまでの選ぶキーをそのまま保つ。
  - `sekka_context_new` の直後は `asdfjkl` と同じ。ほかの状態（ローマ字バッファ・候補・選ぶ位置）は変えない。
- `sekka_context_get_candidate_index`・`sekka_context_get_candidate_count`（シグネチャは変えない）: 選び直し中の選ぶ位置は常にいずれかのページの先頭か、ラベル・クリックで選んだ位置。フロントエンドは `(index / 選ぶキーの文字数) * 選ぶキーの文字数` をページの先頭として写す。
- 選び直し中の Enter・KP_Enter・Ctrl-M の `sekka_context_process_key_event` は 1 を返し、確定した語を `sekka_context_poll_output` に出し、`sekka_context_take_forward_key` が 1 を返す（第1候補の表示中の Enter と同じ）。

## Intent coverage

- None

## Acceptance criteria

1. `sekka_context_set_selection_keys` が Interface contract のシグネチャと返り値で `libsekka/src/capi.rs` にあり、パニックを捕捉する。受け付けない値（空・11 文字・大文字・記号・重複）で 0 が返り、それまでの選ぶキーが残る。
2. `capi.rs` の C ABI 経由の単体テストが、10 件を超える候補を持つ読みで次を確かめる: 選び直しを開いた後の変換・Ctrl-J・Ctrl-N で次のページの先頭、Ctrl-P で前のページの先頭、端で反対の端、1ページだけなら同じ先頭（SC3・E1）。既定 `asdfjkl` で `d` がそのページの3番目を確定し転送しない、候補の無い位置のキーは消費して何もしない、`A`・`g`・`1` は今と同じ（SC2・E2〜E4）。`1234567890` にすると1ページ10件で `3` が3番目を確定する（SC2）。
3. 同じテストで、選び直し中の Enter・KP_Enter・Ctrl-M が選んでいる候補を確定して転送フラグを立て、第1候補の表示中の Enter と同じ出力になる（SC1）。単語登録の中の選び直しでラベルのキーが単語に入り、Enter が登録を終える（E6）。ページを移った後の Esc・Ctrl-G が選び直しを始める前の候補に戻る（E7）。ヒントで絞り込んだ候補がページに分かれる（E8）。
4. 置き換えた動きを確かめていた既存の単体テストだけが新しい動きに直り、ほかの期待値は変わらない。変えたテストの名前が Log にある。
5. `libsekka/Cargo.toml` が `version = "0.10.0"`、`libsekka/Cargo.lock` の `sekka` の版が `0.10.0` で、lock の差分はその1行だけ（SC6 の libsekka 側）。
6. `cargo test`・`cargo clippy --all-targets -- -D warnings`・`cargo fmt --check` が通る。

## Verify

```bash
grep -qF 'fn sekka_context_set_selection_keys' libsekka/src/capi.rs && grep -qxF 'version = "0.10.0"' libsekka/Cargo.toml && grep -A1 -xF 'name = "sekka"' libsekka/Cargo.lock | grep -qxF 'version = "0.10.0"' && nix develop --command bash -c 'export CARGO_NET_OFFLINE=true && cd libsekka && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check' && git diff --quiet -- libsekka/Cargo.lock
```
<!-- 最後の git diff は、cargo build が Cargo.lock を書き換えていないことを確かめる。lock の差分が `sekka` の1行だけであることはレビューが diff で見る。 -->

Heavy: no

## Log

- 2026-11-29 — created by orchestrator (quick lane)
- 2026-11-29 — build_T001: 実装。`key_options.rs` に `DEFAULT_SELECTION_KEYS`（`asdfjkl`）・`MAX_SELECTION_KEYS`・`is_valid_selection_keys`（1〜10 文字、a-z・0-9、重複なし）。`context.rs` に `selection_keys`（既定 `asdfjkl`、単語登録の inner へ引き継ぎ・`set_selection_keys` で伝播）、`page_size`・`next_page`・`prev_page`（端で反対の端、1ページなら同じ先頭）・`select_by_label`（表示中のページの位置の候補を `finalize_staged` で確定、位置に候補が無ければ消費して何もしない）。選び直し中の `process_key('\0', true)`（トリガー）は `next_page`。`next_candidate`・`prev_candidate` は1つずつのまま残し、候補のクリック（`sekka_context_select_candidate`）だけが使う。`capi.rs` の `handle_selecting_key` に `forward_key` を足し、Ctrl-J/Ctrl-N→`next_page`、Ctrl-P→`prev_page`、Enter・KP_Enter・Ctrl-M→`finalize_staged` と転送フラグ、修飾なしの選ぶキー→`select_by_label`。`is_selecting_table_key` は選ぶキーを引数に取る。単語登録の枝6の `debug_assert` は選び直し中の Ctrl-M（候補を単語に確定、転送は捨てる）を許す。C ABI `sekka_context_set_selection_keys(ctx, keys) -> c_int` を追加（NULL・不正値・パニックで 0、前の値を保つ）。版 `Cargo.toml` 0.10.0、`Cargo.lock` は `sekka` の `version` 1行だけ。
- 2026-11-29 — build_T001: 新しい単体テスト（`capi.rs`）: `set_selection_keys_accepts_and_rejects_values`、`the_next_and_previous_page_keys_move_to_the_head_of_a_page`、`a_selection_key_commits_the_candidate_at_its_position_on_the_shown_page`、`enter_in_the_candidate_window_commits_and_forwards_like_the_first_candidate`、`selection_keys_work_in_the_registration_window_and_enter_finishes`、`cancel_after_moving_pages_returns_to_the_candidate_before_reselection`、`hint_narrowed_candidates_are_split_into_pages`。`key_options.rs`: `selection_keys_accept_lowercase_letters_and_digits_without_repeats`。
- 2026-11-29 — build_T001: 変えた既存テスト（置き換えた動き＝選び直し中の1つずつの移動・Enter/Ctrl-M の決めて閉じるだけ・ラベルの無い候補ウィンドウ に依るもの）。capi.rs: `a_second_ctrl_j_enters_reselection_without_any_delete_request`（Ctrl-J は同じページの先頭、Enter は確定と転送）、`the_next_candidate_key_in_selection_mode`・`the_previous_candidate_key_in_selection_mode`（選ぶキー `as` で2ページにしてページの先頭を確かめる）、`the_confirm_key_in_selection_mode`（Enter・KP_Enter・Ctrl-M は確定と転送）、`measures_how_learning_changes_the_keystroke_count`（学習前 13→11 打鍵: Ctrl-J×2+Enter×2 を `d`+Enter に、学習後 11→10: Enter 1回）、`trigger_advances_to_the_next_candidate_during_reselection`→改名 `trigger_advances_to_the_next_page_during_reselection`（選ぶキー `a` で1ページ1件）、`ctrl_m_in_the_inner_window_only_confirms`→改名 `ctrl_m_in_the_inner_window_commits_into_the_word`（単語登録の候補ウィンドウの Ctrl-M は単語に確定、再びトリガーしても開かないことを足した）、`finalize_for_reset_commits_the_reading_and_ends_registration`（セッカを置く手段を「Ctrl-J で次＋Enter で決めるだけ」から Ctrl-K（M008 の切り替え）に）。下準備の「Ctrl-J/Ctrl-N/トリガーで次の候補へ」を `sekka_context_select_candidate(ctx, 1)`（クリック）に替えただけで期待値は同じもの: `other_non_character_keys_in_selection_mode_commit_and_forward`、`a_printable_symbol_in_selection_mode_confirms_and_is_appended`、`alt_printable_keys_in_selection_mode_confirm_the_selected_candidate_and_are_appended`、`ctrl_or_super_with_alt_commits_and_forwards_in_the_commit_display_state_and_selection_mode`、`confirm_candidate_during_reselection_commits_the_selected_candidate`、`ctrl_r_in_selection_mode_enters_registration`、`enter_in_the_inner_window_registers_the_selected_candidate`、`registration_cursor_keys_commit_first_the_selected_candidate`、`registration_cursor_keys_commit_first_and_learn_like_the_next_character`（Ctrl-N を `next_candidate()` に）、`the_marker_in_the_candidate_window_confirms_the_selection_and_is_buffered`、`space_in_selection_mode_confirms_the_selected_candidate_with_a_space`、`q_in_selection_mode_confirms_the_selected_candidate_and_starts_new_romaji`。`other_character_keys_in_selection_mode_commit_and_continue_input` は下準備をクリックにし、`k` が既定の選ぶキー（SC2）になったので「ほかの英字」の例を `g` に替えた（期待値の形は同じ、レビューで確認を）。`selecting_table_predicate_agrees_with_handle_selecting_key` は呼び出しの引数（`forward_key`・選ぶキー）だけ。context.rs: `ctrl_j_during_reselection_advances_to_the_next_candidate`→改名 `ctrl_j_during_reselection_advances_to_the_next_page`（選ぶキー `asd` で 0→3→0）、`a_prefix_reading_is_looked_up_as_one_whole_reading_with_the_dictionary_word_first`（E6 の1つずつの巡回を `next_candidate()` に）。`libsekka/tests/*.rs` は変えていない。
- 2026-11-29 — build_T001: Verify をリポジトリの根から実行。grep 3つ通過、`cargo test` 通過（lib 565 passed・1 ignored、tests 21+14+3+18+1、doc 0）、`cargo clippy --all-targets -- -D warnings` 警告なし、`cargo fmt --check` 通過（exit 0）。最後の `git diff --quiet -- libsekka/Cargo.lock` は未コミットの版の変更のため exit 1（`git diff --numstat` は 1 1、差分は `sekka` の `version` の1行だけで、cargo による書き換えは無い）。
- 2026-11-29 — orchestrator Verify (sidecar gsd-path-verify/task-t001-verify): pass, exit 0; output tail:
  ```
      Checking memmap2 v0.9.11
      Checking getrandom v0.4.2
      Checking is-terminal v0.4.17
      Checking rayon v1.11.0
      Checking regex-automata v0.4.14
      Checking parking_lot v0.11.2
      Checking sled v0.34.7
      Checking criterion-plot v0.5.0
      Checking clap v4.6.0
      Checking tempfile v3.27.0
      Checking serde v1.0.228
      Checking serde_json v1.0.149
      Checking regex v1.12.3
      Checking tinytemplate v1.2.1
      Checking sekka v0.10.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t001-verify/libsekka)
      Checking half v2.7.1
      Checking ciborium-ll v0.2.2
      Checking ciborium v0.2.2
      Checking criterion v0.5.1
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 2.84s
  ```
