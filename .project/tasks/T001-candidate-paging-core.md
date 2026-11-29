---
id: T001
title: libsekka の選び直しを Enter で確定と改行、ページ送り、ラベルのキーでの確定にし、選ぶキーを渡す C ABI を入れ、版を 0.10.0 にする
wave: 1
deps: []
status: pending
agent: null
base: null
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
