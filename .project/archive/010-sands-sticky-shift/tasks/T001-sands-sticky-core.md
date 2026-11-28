---
id: T001
title: libsekka に SandS と sticky shift の状態と、それを設定する C ABI を入れる
wave: 1
deps: []
status: done
agent: build_T001
base: 4415ca461088efae496c77c42e5e043661d74ab5
worktree: null
task_branch: null
files:
  - libsekka/src/capi.rs
  - libsekka/src/context.rs
  - libsekka/src/lib.rs
  - libsekka/src/key_options.rs
---

# T001 — libsekka に SandS と sticky shift の状態と、それを設定する C ABI を入れる

## Context

M010 は公開 fcitx5-sekka の Issue #1「SandSとsticky key」を実装する（`.project/intent/INTENT.md`）。Sekka は大文字の位置で変換の種類を決める（`Kanji`・`kanJi`・`OkonaU`）。ユーザーの裁定で、判断は libsekka に置き、押しと離しの順だけで決め（タイムアウト・時計なし）、Shift を掛けるのは英字 a–z だけ、sticky shift のキーは設定で決め（候補は本家と同じ `;`）、既定は両方 OFF とした。今の C ABI の `sekka_context_process_key_event` には `is_release` 引数があるが無視している（`libsekka/src/capi.rs:839-851`）。設定を渡す関数は無い。fcitx5 側の受け渡し・設定画面・E2E・README は T002 が行う。

## Approach

- 状態（Space を押しているか・使われたか、sticky の保留）と、キーの読み替え（英字の大文字化、sticky のキーの解釈）は、新しいモジュール `libsekka/src/key_options.rs` に純粋な状態機械として置き、`#[cfg(test)]` の単体テストを付ける。`capi.rs` の `sekka_context_process_key_event` の入口で、既存の分岐（D-03・D-158・D-185・登録中の処理など）に入る前に読み替える。`context.rs` は、リセットとプリエディットに sticky の保留を反映する必要がある範囲でだけ触る。
- 読み替えた後のキーは、既存の処理にそのまま流す（英字は大文字の keysym、Space は修飾なしの Space、変換は `sekka_context_trigger` と同じ処理）。既存の分岐の中身を書き換えない。
- SandS と sticky shift が両方 OFF のときは、離しは 0 を返して何もせず、押しの処理は今と1ビットも変わらない（SC4）。既存の単体テストの期待値を変えない。
- FFI の関数はパニックを `catch_unwind` で捕捉する。`unsafe` は `capi.rs` だけ。公開型・関数に英語の doc コメント（公開サブツリー）。
- 時計（`Instant` など）・プラットフォーム固有のイベントを使わない（INTENT Constraints、将来の Windows 対応）。
- N1・N3・N4（judgment）: keysym・押し下げの状態・打鍵列を書き出すログ（`eprintln!`・`println!`・`log` など）を足さない。
- 端の挙動は INTENT.md の Edge coverage の Detail が正。T001 の単体テストでも E1〜E15 を Rust 側で固定する（held-out の正式なテストは T002 の E2E）。

## Interface contract

- 新しい C ABI 関数（Rust 側の定義は `libsekka/src/capi.rs`、C の宣言は `fcitx5-sekka/src/sekka.h` の手書きの宣言に足す）:
  - Rust: `pub unsafe extern "C" fn sekka_context_set_key_options(ctx: *mut SekkaContextFfi, sands_enabled: c_int, sticky_keysym: u32, space_is_trigger: c_int) -> c_int`
  - C: `int sekka_context_set_key_options(SekkaContextFfi *ctx, int sands_enabled, uint32_t sticky_keysym, int space_is_trigger);`
  - `sands_enabled`: 0 で SandS OFF、0 以外で ON。`space_is_trigger`: 0 以外なら、修飾なしの Space が変換キー（`TriggerKey`）に含まれている。`sticky_keysym`: 0 で sticky shift OFF。それ以外は sticky shift のキーの keysym で、0x21〜0x7E のうち英数字（0-9・A-Z・a-z）を除いた値だけを受け付ける。
  - 返り値: 3つの値をすべて反映したら 1。`ctx` が NULL かパニックを捕捉したら 0。`sticky_keysym` が受け付けない値なら、sticky shift を OFF にし、ほかの2つは反映して 0 を返す。
  - 呼ぶたびに、Space を押している状態と sticky の保留を捨てる（E15）。`sekka_context_new` の直後は (0, 0, 0) と同じ。
- `sekka_context_process_key_event(ctx, keysym, modifiers, is_release)`（シグネチャは変えない）:
  - フロントエンドは、単独の修飾キー以外のすべての押しと離しを渡す。離しは `is_release` を 0 以外にする。
  - `modifiers` のビット: Shift `0x1`（新しく渡す）、Ctrl `0x4`、Alt `0x8`、Super `0x40`。libsekka は Shift のビットを SandS の判定（E7）にだけ使い、ほかの判定では見ない。
  - 返り値: 1 なら食った（フロントエンドは、押しと同じく受け付けて確定・プリエディット・転送を確かめる）、0 なら素通し。SandS と sticky shift が両方 OFF のとき、離しは常に 0 を返し、状態を変えない。
- SandS が ON のときの Space:
  - フロントエンドは、修飾なしの Space（keysym 0x20、Shift・Ctrl・Alt・Super なし）の押しと離しを、変換キーの判定より前に `sekka_context_process_key_event` に渡す。Space が `TriggerKey` に含まれていても `sekka_context_trigger` には回さない。
  - libsekka は修飾なしの Space の押しを食って保留し、オートリピートの押しは食って無視する。
  - 押している間に英字が来たら、その英字の大文字の keysym として今と同じ処理をする。英字以外が来たら、Shift なしで今と同じ処理をし、Space は使われた扱いにする。
  - 使われないまま離されたら、`space_is_trigger` が 0 以外なら `sekka_context_trigger` と同じ処理をし、0 なら修飾なしの Space の押しと同じ処理をする。その結果を食わなかったときは転送のフラグを立て、フロントエンドは `sekka_context_take_forward_key` を見て Space の押しを転送する。
  - 押しを見ていない Space の離しは 0 を返す（E6）。
- `sekka_context_trigger(ctx)`（シグネチャは変えない）: 押している Space を使われた扱いにし（E1）、sticky の保留があれば、そのキーを文字として入れてから変換する（E10）。
- `sekka_context_reset(ctx)`（シグネチャは変えない）: Space を押している状態と sticky の保留も捨てる（E5・E12）。
- sticky の保留中、`sekka_context_get_preedit` はカーソルの位置に sticky のキーの文字を含め、`sekka_context_get_preedit_cursor_pos` はその後ろを指す（E11）。

## Intent coverage

- None

## Acceptance criteria

1. `sekka_context_set_key_options` が Interface contract のシグネチャと返り値で `libsekka/src/capi.rs` にあり、パニックを捕捉する。
2. `sekka_context_process_key_event` が Interface contract のとおり離しと Shift のビットを解釈する。SandS と sticky shift が両方 OFF のとき、離しは常に 0 を返し状態を変えない。既存の単体テストは期待値を変えずに通る。
3. `capi.rs` の単体テストが C ABI 経由で次を確かめる: SandS で Space押す→k→Space離す→anji→変換で「Kanji」と同じ入力になる（SC1）。Space の単独の押し離しで Space が1つ、オートリピートの押しを何回送っても1つ（SC2）。`; k a n j i` が `Kanji` と同じ入力になり、`; ;` で `;` が1つ（SC3）。E1〜E15 の Detail の挙動。受け付けない `sticky_keysym`（`a`・`1`・Space）で 0 が返り sticky shift が OFF になる（E13）。
4. `key_options.rs` に状態機械の単体テストがある。時計を使っていない。キー入力の内容を書き出すログを足していない。
5. `cargo test`・`cargo clippy --all-targets -- -D warnings`・`cargo fmt --check` が通る。

## Verify

```bash
grep -qF 'fn sekka_context_set_key_options' libsekka/src/capi.rs && test -f libsekka/src/key_options.rs && ! grep -qE 'Instant|SystemTime' libsekka/src/key_options.rs && nix develop --command bash -c 'export CARGO_NET_OFFLINE=true && cd libsekka && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check'
```

Heavy: no

## Log

- 2026-11-28 — created by planner (quick lane, orchestrator)
- 2026-11-29 — build_T001: `libsekka/src/key_options.rs` を新設（SandS と sticky shift の純粋な状態機械 `KeyState`、`press`/`release`/`trigger`/`clear`/`set_options`、時計なし、単体テスト22件で E1〜E15 を固定）。`lib.rs` に `pub mod key_options;`。`capi.rs`: `SekkaContextFfi` に `keys: KeyState` を追加、`sekka_context_set_key_options` を追加（catch_unwind、受け付けない `sticky_keysym` は sticky を OFF にして 0）。`sekka_context_process_key_event` は離しを `process_release` に回し（両方 OFF なら常に 0・状態不変）、押しは `KeyState::press` で読み替えてから既存の処理（`process_press` に切り出し、中身は不変）へ流す。sticky の保留中の他のキーは sticky のキーを通常の押しとして先に入れる（食われない・転送になる場合は文字として確定）。`sekka_context_trigger`・`sekka_context_reset`・`get_preedit`・`get_preedit_cursor_pos` に保留と Space の状態を反映。`context.rs` は変更なし。C ABI 経由のテスト20件（SC1〜SC4、E1〜E15）。キー内容のログは追加なし。Verify: pass（cargo test 全通過、clippy -D warnings・fmt --check 通過、exit 0）。
- 2026-11-28 — orchestrator Verify (sidecar gsd-path-verify/task-t001-verify): pass, exit 0; output tail:
  ```
      Checking memmap2 v0.9.11
      Checking getrandom v0.4.2
      Checking is-terminal v0.4.17
      Checking regex-automata v0.4.14
      Checking parking_lot v0.11.2
      Checking rayon v1.11.0
      Checking sled v0.34.7
      Checking criterion-plot v0.5.0
      Checking clap v4.6.0
      Checking serde v1.0.228
      Checking serde_json v1.0.149
      Checking tempfile v3.27.0
      Checking regex v1.12.3
      Checking tinytemplate v1.2.1
      Checking sekka v0.7.2 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t001-verify/libsekka)
      Checking half v2.7.1
      Checking ciborium-ll v0.2.2
      Checking ciborium v0.2.2
      Checking criterion v0.5.1
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 2.82s
  ```
