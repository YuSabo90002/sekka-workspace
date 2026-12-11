---
id: T012
title: TIP がキーの離しにも押しと同じ文字（ch・ch_plain）を載せるようにし、離しの文字を求めるときの走査コードの選び方を純粋な関数に出して単体テストで縛り、TSF の集め方どおりの SandS の Space の離しを実のサーバに流す回帰テストを足す
wave: 1
deps: [T002]
status: pending
agent: null
base: null
worktree: null
task_branch: null
files:
  - windows-sekka/tip/src/tsf/keys.rs
  - windows-sekka/tip/src/key_event.rs
  - windows-sekka/tip/src/lib.rs
  - windows-sekka/tip/tests/client.rs
---

# T012 — キーの離しにも文字を載せる（SandS の Space の離しがサーバで読めるように）

## Context

作者の先行確認（手順書の `M026-W1-*`、Windows の CI run 48816601269 at 4bec83e の artifact）で、SandS を on にして Space を押したまま英字を打つと、以後の英字が確定の後もすべて大文字のままになった。Space だけのタップでも空白が入らない（`M026-W1-2`）。原因: `windows-sekka/tip/src/tsf/keys.rs` の `collect` は、離しのとき走査コードに `0x8000`（キーが上がっているビット）を立てて `to_char`（`ToUnicodeEx`）に渡す。`ToUnicodeEx` はキーの離しを文字に訳さないので、Space の離しの `ch`・`ch_plain` が 0 になる。libsekka の `sekka_keysym_from_windows_key` は Space を `ch` だけから読む（VK_SPACE の固定の表は無い）ので、サーバの `map_key`（`windows-sekka/server/src/session.rs`）が None を返し、Test 段の答えが Pass になり、離しが `sekka_context_handle_key` に届かず libsekka の `space_held` が true のまま残る。サーバの統合テスト `windows-sekka/server/tests/settings.rs` の `e6_sands` は離しを `ch = ' '` で送るので、この不具合を隠していた。利用者の判断（2026-12-12、"(1)"）: TIP で直す。OS の状態を集めるのは windows-sekka の責務で（憲章の責務分離）、libsekka と fcitx5-sekka は変えない。

## Approach

- 離しの `ch`・`ch_plain` は、押しと同じく、キーが上がっているビットを立てない走査コードで `ToUnicodeEx` に求める（`DO_NOT_CHANGE_KEYBOARD_STATE` はそのまま。デッドキーの状態を変えない）。`KeyInput.scan_code`・`is_release`・`extended`・`modifiers` の値は今のまま（CUAS の返却〔`windows-sekka/tip/src/replay.rs`・`windows-sekka/tip/src/transitory.rs`〕は `scan_code` と `is_release` からメッセージを作り直すので、その値を変えない。この2つのファイルは変えない）。`VK_PACKET` の扱いも今のまま。
- 走査コードの選び方（と、それを使って文字を求め `KeyInput` を組み立てる部分）を、全 OS でテストが走る純粋なモジュール `windows-sekka/tip/src/key_event.rs`（`lib.rs` で `pub mod`、`lib.rs` の doc の決定の一覧があればそこにも足す）に出す。`ToUnicodeEx` の呼び出しは `keys.rs`（`#[cfg(windows)]`）に残し、純粋な側には文字を求める関数を引数（クロージャなど）で渡す形にする。形は coder が決める（他の task はこのモジュールを使わない）。
- 単体テスト（`key_event.rs` の `#[cfg(test)]`、名前は `release_` で始める）: 押しと離しで文字を求めるときの走査コードが同じで、キーが上がっているビットを立てないこと。`ToUnicodeEx` を真似た偽の訳し方（走査コードに `0x8000` が立っていれば 0 を返す）で、Space の離しの `ch`・`ch_plain` が `' '` になり、`scan_code`・`is_release` は今のままであること。
- 回帰テスト（`windows-sekka/tip/tests/client.rs`、名前は `sands_release_` で始め、プロセス内のサーバで走る。Windows の実のパイプの版も足してよい）: 設定ファイルで `{"SandS": true}` にした実のサーバ（`Fixture::config` の `settings` のパスに書く）に、`key_event` の組み立てと上の偽の訳し方で作った打鍵（Space の押し、k、Space の離し、a の押しと離し、…）を `tsf_key` と同じ順（Test 段、本番段）で流し、Space の離しの後の英字が小文字のまま（プリエディットが `Ka` の形で大文字が続かない）こと、Space だけのタップで空白が1つ確定すること（`M026-W1-1`・`M026-W1-2` の打鍵）を確かめる。今のコード（離しの走査コードに `0x8000`）ではこのテストが落ちること（Space の離しの `ch` が 0 で Test 段が素通し）を coder が一度確かめ、Log に書く。
- サーバの `e6_sands` とサーバ・プロトコル・libsekka は変えない（サーバに ch = 0 の Space の離しを読ませる直しはしない。判断は TIP の集め方だけで直す）。
- N4（judgment、SC2）: `SendInput`・`keybd_event` を使わない。`unsafe` は Win32 の FFI の境界だけで、各ブロックの直前に `// SAFETY:`。`keys.rs` の今の `unsafe` の形を崩さない。
- x86_64 と i686 の Windows のターゲットの clippy を通す（`keys.rs` はそこでしかコンパイルされない）。

## Interface contract

- None

## Intent coverage

- SC2

## Acceptance criteria

1. SC2（SandS の Space の離しがサーバに届く）: TIP の集めたキーの離しが押しと同じ `ch`・`ch_plain` を持つ。`windows-sekka/tip/src/key_event.rs` の単体テスト（`release_` で始まる）が、押しと離しで同じ走査コード（キーが上がっているビットなし）で文字を求め、`ToUnicodeEx` を真似た偽の訳し方で Space の離しの `ch`・`ch_plain` が `' '`、`scan_code`・`is_release` は変わらないことを確かめて通る。`windows-sekka/tip/src/tsf/keys.rs` は文字を求める走査コードをこのモジュールで決める（`keys.rs` に `0x8000` の字面が残らない）。
2. 回帰テスト `windows-sekka/tip/tests/client.rs` の `sands_release_` で始まるテストが、SandS を on にした実のサーバ（プロセス内）に TSF の集め方どおりの打鍵を流し、Space を押したままの `k` の後、Space を離した後の英字が小文字のまま、Space だけのタップで空白が1つ確定することを確かめて通る。今のコードではこのテストが落ちることを Log に書く。
3. `windows-sekka/tip/src/replay.rs`・`windows-sekka/tip/src/transitory.rs`・libsekka・fcitx5-sekka・e2e は base 142c0ee から変わらず、`sekka-tip` の既存のテスト（返却・CUAS の文脈を含む）とサーバの `e6_sands` がそのまま通る。`cargo fmt --check`、Linux と x86_64・i686 の Windows のターゲットの clippy が警告ゼロ。

## Verify

```bash
set -e; export LC_ALL=C; B=142c0ee83137a40780da6d1c8454fc19259e5e40; K=windows-sekka/tip/src/tsf/keys.rs ; test -f windows-sekka/tip/src/key_event.rs; grep -qE 'pub mod key_event' windows-sekka/tip/src/lib.rs; grep -qF 'key_event' "$K"; ! grep -qF '0x8000' "$K" || { echo "keys.rs still sets the key-up bit"; exit 1; }; git diff --quiet "$B" -- libsekka fcitx5-sekka e2e windows-sekka/tip/src/replay.rs windows-sekka/tip/src/transitory.rs || { echo "libsekka/fcitx5-sekka/e2e/replay/transitory changed"; exit 1; }; test -z "$(grep -rnE '(SendInput|keybd_event)[[:space:]]*\(' windows-sekka/tip/src)"; nix develop --command bash -c 'set -euo pipefail; export CARGO_NET_OFFLINE=true; cd windows-sekka; cargo fmt --all --check; cargo clippy --offline --locked --workspace --all-targets -- -D warnings; cargo clippy --offline --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings; cargo clippy --offline --locked -p sekka-tip --lib --target i686-pc-windows-msvc -- -D warnings; U="$(cargo test --offline --locked -p sekka-tip --lib -- --list 2>/dev/null)"; printf "%s\n" "$U" | grep -qE "^key_event::tests::release_[A-Za-z0-9_]*: test$" || { echo "missing key_event release_ test"; exit 1; }; C="$(cargo test --offline --locked -p sekka-tip --test client -- --list 2>/dev/null)"; printf "%s\n" "$C" | grep -qE "(^|::)sands_release_[A-Za-z0-9_]*: test$" || { echo "missing client sands_release_ test"; exit 1; }; cargo test --offline --locked -p sekka-tip; S="$(cargo test --offline --locked -p sekka-server --test settings -- --list 2>/dev/null)"; printf "%s\n" "$S" | grep -qE "(^|::)e6_[A-Za-z0-9_]*: test$" || { echo "e6_ lost"; exit 1; }; cargo test --offline --locked -p sekka-server --test settings e6_; echo ok'
```
<!-- 実の ToUnicodeEx が離しを訳すかは Windows でしか確かめられない。手元では純粋な関数と偽の訳し方での回帰テスト、Windows のターゲットの clippy を確かめ、実機の結果は T005 の先行確認のやり直しで見る。後の T006・T007 が tip/tests/client.rs・lib.rs を広げても、テストの名前の有無と変えないファイルだけを見るので落ちない（LESSONS 022）。 -->

Heavy: yes

## Log

- 2026-12-12 — created by planner (build-repair: 先行確認の否、利用者の判断 "(1)")
