---
id: T001
title: ibus-sekka のエンジンに、libsekka の今のページの候補・ラベルを UpdateLookupTable に、Ctrl-X のプロンプトとリアルタイムガイドを UpdateAuxiliaryText に写す表示を足し、ヒント ; と選択キー asdfjkl を設定する
wave: 1
deps: []
status: done
agent: build_T001
base: 3b431fc5f2f441279665ce6c8f08c091de6bb26f
worktree: null
task_branch: null
files:
  - ibus-sekka/src/sekka_ffi.rs
  - ibus-sekka/src/engine.rs
  - ibus-sekka/src/ibus_text.rs
  - ibus-sekka/src/factory.rs
  - ibus-sekka/src/main.rs
---

# T001 — ibus-sekka のエンジンに、libsekka の今のページの候補・ラベルを UpdateLookupTable に、Ctrl-X のプロンプトとリアルタイムガイドを UpdateAuxiliaryText に写す表示を足し、ヒント ; と選択キー asdfjkl を設定する

## Context

M029 のエンジン（`ibus-sekka/src/engine.rs`）は M030 のキー（Ctrl-U/I/K/L/E・Esc・Ctrl-G・ラベル・Ctrl-N/P・Ctrl-X・`;`）をすでに `sekka_context_handle_key` に渡しているが、候補表・補助の文字を IBus に何も送らないので画面に出ない（INTENT Current state、evidence-codebase.md）。この task が表示の側を足す。SYNTHESIS の決定: (a)「写し先」— ガイドと Ctrl-X のプロンプトはどちらも auxiliary text に写し、プロンプトが空でなければプロンプト、空ならガイド、両方空なら隠す（fcitx5 版の `updatePreedit` と同じ優先。判断は libsekka の返り値だけ）。(b)「表示の送り方」— `UpdateLookupTable(table, visible)`・`UpdateAuxiliaryText(text, visible)` を毎回 visible を明示して送り、`Show*`/`Hide*` は使わない（daemon が自分の見える状態で間引くため）。状態を変えうる全てのメソッドの終わりで、プリエディットと同じ1回の書き出しの中で今の libsekka の状態から組み立てる。(c)「IBusLookupTable に入れる値」— page_size = 選択キーの数 7、candidates = 今のページ、labels = `sekka_context_get_page_label` の文そのまま（`"a. "` の空白を削らない）、cursor_pos = ページの中の位置、cursor_visible = true、round = false、orientation = 1（VERTICAL）。Settled: ヒント `;` と選択キー `asdfjkl` を context を作るときに固定で設定（設定で変えるのは M031）、候補表は libsekka の今のページだけ・並べ替えない、IBusText は libsekka の UTF-8 のまま、C ABI は v0.19.0 で足り libsekka は変えない、キーの判断は足さない。直列化の形 `(sa{sv}uubbiavav)` は IBus のソースが唯一の定めで、間違えると daemon が黙って捨てる。時間で切り替えるガイド（settled guide の時計）は T003 が足すので、この task は今の `sekka_context_get_live_guide` を出すだけ。最も近い Rust の手本は `windows-sekka/server/src/session.rs`（ページ・ラベル・ガイド・プロンプトの読み方、266・354・374〜380 行付近）、fcitx5 版は `fcitx5-sekka/src/sekka.cpp`。

## Approach

- C ABI の安全な包み（`ibus-sekka/src/sekka_ffi.rs`）: `sekka_context_get_candidate_count`・`sekka_context_get_candidates`（`sekka_free_candidate_list` で解放）・`sekka_context_get_page_start`・`sekka_context_get_page_candidate_count`・`sekka_context_get_page_label`・`sekka_context_get_candidate_index`・`sekka_context_get_live_guide`・`sekka_context_get_settled_guide`・`sekka_context_live_guide_change_ms`・`sekka_context_get_purge_prompt`（文字列は `sekka_free_string`）・`sekka_context_set_hint_key_with_modifiers`・`sekka_context_set_selection_keys_v2` を `Context` のメソッドとして包む（settled guide と change_ms は T003 が使う）。引数と戻り値の意味は `libsekka/src/capi.rs` の doc を読む。`unsafe` はこのファイルの libsekka の呼び出しだけで、各ブロックの直前に `// SAFETY:` を付ける（憲章 I の ibus-sekka の規定）。既存の関数の形は変えない。
- 表と文の組み立ては純粋な関数にし（M029 の `process_key`・`KeyOutcome` を広げる形など、名前はコーダーが決める）、DBus の層は送るだけにして、単体テストを bus なしで書けるようにする（M029 の分け方）。ページの値を渡すと IBusLookupTable の各値が出る関数にすれば、辞書なしの `Context::new()` でも単体テストが書ける。
- 直列化（`ibus-sekka/src/ibus_text.rs`）: IBusLookupTable を `("IBusLookupTable", {}, page_size, cursor_pos, cursor_visible, round, orientation, candidates av, labels av)` の `(sa{sv}uubbiavav)` で作り、候補とラベルの各要素は既存の `ibus_text()`（属性なしの IBusText）の variant にする。プリエディットの下線（`preedit_ibus_text`）と確定の形は変えない。単体テストで `value_signature()` が `(sa{sv}uubbiavav)` であることと、各値（7・ページの中の位置・true・false・1・候補とラベルの本文）を縛る。
- 送る信号（`ibus-sekka/src/engine.rs`）: `#[zbus(signal)]` に `update_lookup_table(v, b)` と `update_auxiliary_text(v, b)` を足し、Interface contract の順と時点で送る。候補が無いとき（count が 0、または page_start が -1）は空の表を visible=false で送る（INTENT E2）。aux はプロンプト → ガイドの優先で、空なら空の IBusText を visible=false で送る。`FocusOut`・`Disable`（状態を捨てる）と `Reset`（確定してから消す）の後も、その後の状態（空）から組み立てて送る。
- 設定（`ibus-sekka/src/factory.rs` の `CreateEngine`、または `Context` を作る所）: context を作るたびに、ヒントのキー `;`（修飾なし）と選択キー `asdfjkl` を設定する。設定の失敗はパニックにせず、ログに中身を出さずに続ける。
- 判断を足さない: どの表示を出すか・ページ・ラベル・候補の順は libsekka の返り値だけで決め、ibus-sekka で並べ替え・絞り込み・作り変えをしない（INTENT N2、judgment: 「憲章 III「libsekka の結果を忠実に表示」。候補表・ラベル・ページは libsekka の返すものだけから作る」）。キーの写像と判断は今のまま libsekka（CHARTER veto「変換の処理を IBus 側に複製すること」）。
- ログ: `eprintln!` などに候補・ガイド・プロンプト・プリエディット・確定の文を入れない（INTENT N1、judgment: 「ibus-sekka の `eprintln!` などのログの出力に、候補・ガイド・プロンプト・プリエディット・確定の文が入らない（憲章 I、fcitx5 版の FCITX_DEBUG と同じ方針）。レビューはログの出力の箇所を読む」）。信号の送信の失敗は、どの信号かだけを出す（今の `emit` と同じ）。
- ガイドとプロンプトは aux だけに出し、プリエディットと `CommitText` に混ぜない（INTENT N5、judgment: 「ガイドとプロンプトは表示だけで、`CommitText` に入るのは libsekka が確定した文だけ」）。
- パネルのマウスの操作（`CandidateClicked`・`PageUp`・`PageDown`・`CursorUp`・`CursorDown`）は今のまま何もしない（INTENT Scope: out）。
- `main.rs` はモジュールの宣言やモジュールの doc を直す必要があるときだけ触る。コードコメントは英語（公開サブツリー）。パニックは今の `with_ctx` の `catch_unwind` の中に収め、`ProcessKeyEvent` でパニックを捕捉したら FALSE で答える（憲章 I）。
- 既存の単体テスト（M029 の打鍵・変換・確定・素通し・フォーカス・reset・下線）と e2e-ibus の 60 件は緑のまま（INTENT Must not break）。今のハーネスは capabilities に候補表と aux のビットを立てていないので、新しい信号は daemon で落ちて既存の判定に影響しない（T002 がビットを立てる）。

## Interface contract

<!-- エンジンの表示の信号（T001 が定める。T002・T003・T005・T006 が使う） -->

- `org.freedesktop.IBus.Engine.UpdateLookupTable(v table, b visible)`。`table` は `(sa{sv}uubbiavav)` の variant: `("IBusLookupTable", {}, page_size: u32, cursor_pos: u32, cursor_visible: bool, round: bool, orientation: i32, candidates: av, labels: av)`。`candidates`・`labels` の各要素は `ibus_text()` の IBusText `(sa{sv}sv)`（属性なし）の variant。
- 候補があるとき（`sekka_context_get_candidate_count` > 0 かつ `sekka_context_get_page_start` ≥ 0）: page_size = 7（選択キー `asdfjkl` の数）、candidates = `sekka_context_get_candidates` の `[page_start, page_start + page_candidate_count)`（libsekka の順のまま）、labels = `sekka_context_get_page_label(0 .. page_candidate_count)` の文そのまま（例 `"a. "`、末尾の空白を含む。候補と同じ数）、cursor_pos = `get_candidate_index - get_page_start`、cursor_visible = true、round = false、orientation = 1、visible = true。
- 候補が無いとき: page_size = 7、cursor_pos = 0、cursor_visible = true、round = false、orientation = 1、candidates と labels は空、visible = false。
- `org.freedesktop.IBus.Engine.UpdateAuxiliaryText(v text, b visible)`。`text` は `ibus_text()` の IBusText（属性なし）の variant。中身は `sekka_context_get_purge_prompt` が空でなければそれ、空なら `sekka_context_get_live_guide`（ガイドの時計が鳴ったときは T003 の時計が持つ settled guide）。visible = 中身が空でないこと。
- 送り方: `Show*`/`Hide*` 系の信号は使わず、Update の2つを毎回 visible を明示して送る。`ProcessKeyEvent` で libsekka がキーを取ってプリエディットを送るとき、と `Reset`・`FocusOut`・`Disable` の終わりに、`CommitText`（0 個以上）→ `UpdatePreeditText` → `UpdateLookupTable` → `UpdateAuxiliaryText` の順に送る。
- context を作るとき（factory の `CreateEngine`）に、ヒントのキー `;`（修飾なし、`sekka_context_set_hint_key_with_modifiers`）と選択キー `asdfjkl`（`sekka_context_set_selection_keys_v2`）を設定する。

## Intent coverage

- None

## Acceptance criteria

1. `ibus-sekka` の単体テストが、IBusLookupTable の variant の `value_signature()` が `(sa{sv}uubbiavav)` で、型名 `IBusLookupTable`・空の attachments・page_size 7・cursor_pos（ページの中の位置）・cursor_visible true・round false・orientation 1・候補とラベルの本文（ラベル `"a. "` の空白を含む）を持つことと、候補が無いときに空の表が visible=false になることを確かめて緑。
2. `ibus-sekka` の単体テストが、aux の中身がプロンプト → ライブのガイドの優先で決まり、両方空なら visible=false、ガイドもプロンプトもプリエディットと確定の文に入らないことを、純粋な関数で確かめて緑。
3. エンジンが Interface contract の「送り方」の時点と順で `UpdateLookupTable`・`UpdateAuxiliaryText` を送り（`Show*`/`Hide*` を使わない）、`ProcessKeyEvent`・`Reset`・`FocusOut`・`Disable` のどれもその後の状態から組み立てる。context を作るたびにヒント `;` と選択キー `asdfjkl` を設定する。単体テストで、設定した context で `Kanji` の打鍵の後の `;` が libsekka に取られる（ヒントが有効、プリエディットに `;` が入る）ことを確かめる。
4. 追加した `unsafe` は `ibus-sekka/src/sekka_ffi.rs` の libsekka の呼び出しだけで、各ブロックの直前に `// SAFETY:` がある。ログの出力に候補・ガイド・プロンプト・プリエディット・確定の文が入らない（N1）。`PageUp`・`PageDown`・`CursorUp`・`CursorDown`・`CandidateClicked` は何もしないまま。
5. `ibus-sekka` の `cargo fmt --check`・`cargo clippy --locked --all-targets -- -D warnings`・`cargo test --locked`・`cargo build --release --locked` が緑で、`(cd e2e-ibus && python3 -m pytest -n auto)` の既存の全件が緑のまま。`libsekka/src` と `e2e/` に変更が無い。

## Verify

```bash
nix develop --command bash -c 'set -e
(cd ibus-sekka && cargo fmt --check && cargo clippy --locked --all-targets -- -D warnings && cargo test --locked && cargo build --release --locked)
(cd libsekka && cargo build --release --bin sekka-dict-tool)
grep -q "fn update_lookup_table" ibus-sekka/src/engine.rs
grep -q "fn update_auxiliary_text" ibus-sekka/src/engine.rs
grep -qF "(sa{sv}uubbiavav)" ibus-sekka/src/ibus_text.rs
grep -q "sekka_context_set_selection_keys_v2" ibus-sekka/src/sekka_ffi.rs
grep -q "sekka_context_set_hint_key_with_modifiers" ibus-sekka/src/sekka_ffi.rs
git diff --quiet ed0b3afb12b25ebfccf20524ea0cbdee026aba71 -- libsekka/src e2e
cd e2e-ibus && python3 -m pytest -p no:cacheprovider -n auto'
```

Heavy: yes

## Log

- 2026-12-20 — created by planner
- 2026-12-20 — build_T001: 実装。sekka_ffi.rs に候補数・候補（sekka_free_candidate_list で解放）・page_start・ページの候補数・ラベル・選択の位置・live/settled guide・change_ms・purge prompt・ヒントのキー・選択キー v2 の包みを足した（settled guide と change_ms は T003 用で、理由のコメント付きの allow(dead_code)）。ibus_text.rs に LookupTable と ibus_lookup_table（(sa{sv}uubbiavav)）。engine.rs に純粋な Page/Lookup/AuxText/View と current_view・configure（; と asdfjkl）、KeyOutcome.preedit を view に置き換え、focus_out/reset もその後の状態から View を組み立てる。emit は CommitText → UpdatePreeditText → UpdateLookupTable → UpdateAuxiliaryText の順で、Show*/Hide* は使わない。factory の CreateEngine で configure を呼ぶ。main.rs はモジュールの doc のログの方針だけ。単体テスト 43 件（新規: 表の直列化・空の表・ページから表・プロンプト優先・ガイドが aux だけ・ヒントの有効（未設定の context では Ctrl-J が かんじ; になるのと比べる）・asdfjkl のラベル・FocusOut/Reset の空の View）。
- 2026-12-20 — build_T001: Verify（dispatch_driver verify、証拠ではない）pass: fmt・clippy・cargo test 43 passed・release build・sekka-dict-tool・grep 5 件・libsekka/src と e2e の差分なし・e2e-ibus 60 passed。
- 2026-12-20 — orchestrator Verify (sidecar gsd-path-verify/task-t001-verify): pass, exit 0; output tail:
  ```
     Compiling core_detect v1.0.0
     Compiling log v0.4.29
     Compiling multiversion_no_op v1.0.0
     Compiling simdutf8 v0.1.5
     Compiling itoa v1.0.17
     Compiling fxhash v0.2.1
     Compiling strsim v0.11.1
     Compiling encoding_rs v0.8.41
     Compiling crossbeam-epoch v0.9.18
     Compiling syn v3.0.6
     Compiling syn v2.0.117
     Compiling fs2 v0.4.3
     Compiling memmap2 v0.9.11
     Compiling parking_lot v0.11.2
     Compiling sled v0.34.7
     Compiling serde_derive v1.0.228
     Compiling multiversion-macros v0.9.0
     Compiling multiversion v0.9.0
     Compiling sekka v0.19.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t001-verify/libsekka)
      Finished `release` profile [optimized] target(s) in 4.12s
  ```
