---
id: T001
title: libsekka で、Ctrl-J の後のヒントのキーを元のローマ字に戻す振る舞いと取消を作り、C ABI のテストで固める
wave: 1
deps: []
status: done
agent: build_t001
base: 8b6a502f7eafd075508eaee9f806795409af1cc2
worktree: null
task_branch: null
files:
  - libsekka/src/context.rs
  - libsekka/src/capi.rs
  - libsekka/src/hint.rs
---

# T001 — libsekka で、Ctrl-J の後のヒントのキーを元のローマ字に戻す振る舞いと取消を作り、C ABI のテストで固める

## Context

ヒントによる候補の絞り込み（M012）は、変換する前に `Kandou;aida` + Ctrl-J と打ったときだけ働く。fcitx5-sekka issue #4 と、ユーザーの裁定（2026-12-06）で、Ctrl-J の後にもヒントを受け付ける:

- 論点1「案A」: Ctrl-J の後の第1候補の表示（`last_commit` が有る Input、候補ウィンドウは閉じている）と選び直し（Selecting、候補ウィンドウが開いている）のどちらでも、ヒントを付けられる本体ならヒントのキーを押すと、表示中の語を確定せずに、Ctrl-J を押したときのローマ字（`Kandou`。`/` の保持は `/Nihongo` のまま）に戻してヒントのキーを足した入力（`Kandou;`）にする。候補ウィンドウは閉じる。そこから先は今の変換前のヒントの仕組みのまま（`aida` はローマ字、Ctrl-J で絞り込み）。
- 論点2「2-ii, 2-a」: ヒントを打っている途中（`;` を押した後、まだ Ctrl-J を押していない）の Esc・Ctrl-G は、`;` を押す前の表示に戻り何も確定せず、Esc はアプリへ渡さない。選び直しから `;` を押していたときは、選び直しを始める前の第1候補の表示（選び直し中の Esc と同じ）。Ctrl-U・Ctrl-I・Ctrl-K で替えていたときは替えた表示。戻った後は第1候補の表示そのもので、次の Esc は今の第1候補の表示の Esc と同じ。BackSpace は1文字ずつ消し、`;` を消した時点で戻り先を捨てる（以後の Esc は今のローマ字入力と同じく文字のまま確定して Esc を転送）。
- 論点3「全部おすすめ」: 0件（重なる字が無い・見出しが無い・ヒントが空・打ちかけ・区切りがもう1つ）は本体だけの候補（変換前のヒントと同じ）。ヒントを付けられない本体（先頭が小文字・送り仮名あり・数字で始まる・かなが無い・接頭辞・接尾辞の `>`）と、`StickyShiftKey` が `HintKey` と同じとき（sticky 優先）は、今の動き（表示中の語を確定してからヒントのキーを受け取る）のまま。表示は打ったとおりのローマ字で、Ctrl-J から30秒のガイドは絞り込んだ第1候補。学習と Ctrl-R の単語登録の読みは本体の読みだけ。ヒントを打っている途中でフォーカスが移ったとき（`finalize_for_reset`）は `;` を押す前の表示を確定する。

今のコード（`5b3afa7`）:

- `Context::accepts_hint_key`（`libsekka/src/context.rs:539-551`）は `state != Input` か `last_commit.is_some()` のとき false。`hint::is_hint_body`（`libsekka/src/hint.rs`）が本体の条件。
- 絞り込みは Ctrl-J の時点のローマ字バッファ全体から作る（`context.rs:1823-1870`、`hint::split_hint`・`hint::narrow`）。
- キーの振り分けは `libsekka/src/capi.rs` の process key（`;` は `is_romaji_char`（`capi.rs:93`）の経路で `ctx.process_key`、その前の D-12 の flush で第1候補の表示の語が確定する。ローマ字でないヒントのキーは `capi.rs:440`）。
- 選び直しの取消は `Context::cancel`（`context.rs:1551`、Selecting のときだけ `last_commit` の表示に戻す）。ローマ字入力中の Esc は `commit_raw_romaji`（D-03）。Ctrl-G は D-231（`context.rs:1295`）。フォーカスは `finalize_for_reset`（`context.rs:1054`）。
- C ABI のテストの辞書 `hint_dict_entries`（`capi.rs:7569`、かんどう・あいだ・わ・へいわ など）と `hint_context`（`capi.rs:7590`）がある。

## Approach

- 振る舞いは libsekka の中だけで作る。C ABI の関数を足す必要があれば足すだけ（名前は `sekka_` で始め、cbindgen のヘッダに出す）。既存の C ABI の意味は、ここに書いた振る舞いの外では変えない。fcitx5-sekka は触らない。
- Ctrl-J を押したときのローマ字（`/` の保持を含む）と、`;` を押す前の表示（`last_commit` の語・表示替えの状態）を覚えておく必要がある。`last_commit`（再選び直し）・Ctrl-U/I/K の表示替え・選び直しのページとラベル・単語登録の入れ子（いちばん内側の段で同じに働くこと）を崩さない。
- `;` はローマ字の文字なので、第1候補の表示での D-12 の flush（語を確定してからキーを受け取る）を、ヒントを付けられる本体のときだけ迂回する。それ以外は今の経路のまま（N4）。
- 学習はヒントの読み・つながった読みで行わない（N5）。`unsafe` は `capi.rs` の中だけ。
- テスト: `libsekka/src/capi.rs` の `#[cfg(test)]` に、名前が `hint_after_conversion_` で始まるテストを足し、C ABI（`sekka_context_process_key_event` の打鍵列）で次を確かめる（`hint_dict_entries` を使い、足りない見出しは足してよい）: 第1候補の表示からの `;aida` Ctrl-J（間道、候補は `Kandou;aida` Ctrl-J と同じ並び）、`Wa` `;heiwa`、`;Aida`、`/` の保持、選び直しからの `;`（ページを移った後・2つ目以降を選んでいるとき・ラベルの英字 `a`・`d` がローマ字になること）、Ctrl-K の後の `;`、Esc・Ctrl-G の戻り先（第1候補の表示から・選び直しから・Ctrl-K の後から）と何も確定しないこと・Esc を転送しないこと、戻った後の Esc、BackSpace で `;` を消した後の Esc（文字のまま確定・転送）、0件の5つ、ヒントを付けられない本体（`kandou`・`OkonaU`・`>teki`）と sticky shift が同じキーのときが今と同じ出力、フォーカス（reset）で `;` を押す前の表示が確定すること、学習が本体の読みだけ。
- 既存の単体テスト（`capi.rs`・`context.rs`）で、ヒントを付けられる本体を Ctrl-J した後のヒントのキーが語を確定する、という今の動きを固定しているものがあれば、この task の動きに書き換えてよい（INTENT SC7 の例外）。書き換えたテストの名前を Log に並べる。それ以外のテストの期待値は変えない。xfail・`#[ignore]` を足さない（N7）。
- 版（`libsekka/Cargo.toml` の 0.12.1）は変えない。公開・push・タグはしない。
- `cargo clippy -D warnings` と `cargo fmt --check` を通す。コメントは英語。

## Interface contract

- None

## Intent coverage

- SC7

## Acceptance criteria

1. C ABI のテスト `hint_after_conversion_*`（`libsekka/src/capi.rs`、8本以上）が Approach の各項目（INTENT SC1〜SC5 の libsekka での振る舞い、E1〜E9）を確かめ、すべて通る。ヒントのキーを押すと元のローマ字に戻す処理を外すと、そのうちの1本以上が落ちる。
2. SC7: 版は 0.12.1 のまま（`libsekka/Cargo.toml`・`Cargo.lock` は base から変わらない）。`cargo test`（全体）・`cargo clippy --all-targets -- -D warnings`・`cargo fmt --check` が通る。書き換えた既存テストは、ヒントを付けられる本体の Ctrl-J の後のヒントのキーの動きを固定していたものだけで、Log に名前が並ぶ。

## Verify

```bash
export LC_ALL=C && B=5b3afa77aa41d76a5bf362f53abe60ce4567d257 && git diff --quiet "$B" -- libsekka/Cargo.toml libsekka/Cargo.lock fcitx5-sekka && test -f libsekka/src/context.rs && test "$(grep -c 'fn hint_after_conversion_' libsekka/src/capi.rs)" -ge 8 && nix develop --command bash -c 'export CARGO_NET_OFFLINE=true && cd libsekka && out="$(cargo test --offline --lib hint_after_conversion_ 2>&1)"; rc=$?; printf "%s\n" "$out" | tail -n 20; test "$rc" = 0 && printf "%s\n" "$out" | grep -qE "test result: ok\. ([89]|[1-9][0-9]+) passed" && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check'
```
<!-- `git diff <base> -- …` は base と作業ツリーを比べるので、patch が未コミットの isolate でもコミット済みでも同じに働く（HEAD との比較は使わない）。`--lib hint_after_conversion_` の結果で、足したテストが8本以上走って通ったことを見る。e2e は T002 と project Verify が走らせる。 -->

Heavy: yes

## Log

- 2026-12-06 — created by orchestrator (quick lane)
- 2026-12-06 — build_t001（coder）: 実装。`context.rs` に `HintReturn`（`;` を押す前の `LastCommit` と、Ctrl-J のローマ字のバイト長）と `hint_return` を足し、`begin_hint_after_conversion`（第1候補の表示・選び直しで、ヒントのキーかつ `hint::takes_hint_after_conversion` が真のとき、確定・学習せずに `raw_romaji`（`/` を含む）+ キーへ戻し、候補ウィンドウを閉じる）・`cancel_hint`（Esc・Ctrl-G で `;` を押す前の表示に戻す）・`is_typing_hint_after_conversion` を作った。戻り先は Ctrl-J（`convert_and_stage`）・ローマ字の確定（`commit_raw_romaji`）・`reset`・`discard_staged`・BackSpace で `;` を消したときに捨てる。`finalize_for_reset` は登録外で `cancel_hint` してから `finalize_staged`。`hint.rs` に `takes_hint_after_conversion`（`/` を除き、既にヒントのキーがあればその前だけを本体として `is_hint_body`）と単体テスト。`capi.rs` は `dispatch_input` の D-12 flush の前（BackSpace の後）にヒントのキーと Esc・Ctrl-G を判定し、`route_key` の選び直しでは表に無いキーの confirm の前にヒントのキーを判定、`handle_registration_key` の Esc・Ctrl-G は最も内側の段がヒントの途中なら内側へ回す。C ABI の関数は足していない。テスト `hint_after_conversion_*` 13本（`hint_dict_entries` に にほんご→日本語 を足した）。戻す処理を外すと13本中12本が落ちることを確かめた。書き換えた既存テスト: なし（打鍵で Ctrl-J の後のヒントのキーの今の動きを固定したものは無かった）。Verify（`$B` は guard のため固定 SHA 5b3afa7… で実行）: pass（hint_after_conversion_ 13 passed、cargo test 全体 ok、clippy -D warnings ok、fmt --check ok、Cargo.toml・Cargo.lock・fcitx5-sekka は base から変化なし）。
- 2026-12-06 — orchestrator Verify (sidecar gsd-path-verify/task-t001-verify): pass, exit 0; output tail:
  ```
      Checking memmap2 v0.9.11
      Checking getrandom v0.4.2
      Checking is-terminal v0.4.17
      Checking parking_lot v0.11.2
      Checking regex-automata v0.4.14
      Checking rayon v1.11.0
      Checking sled v0.34.7
      Checking clap v4.6.0
      Checking criterion-plot v0.5.0
      Checking tempfile v3.27.0
      Checking serde v1.0.228
      Checking serde_json v1.0.149
      Checking regex v1.12.3
      Checking tinytemplate v1.2.1
      Checking sekka v0.12.1 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t001-verify/libsekka)
      Checking half v2.7.1
      Checking ciborium-ll v0.2.2
      Checking ciborium v0.2.2
      Checking criterion v0.5.1
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 2.82s
  ```
