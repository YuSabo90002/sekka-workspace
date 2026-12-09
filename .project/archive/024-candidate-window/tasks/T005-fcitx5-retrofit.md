---
id: T005
title: fcitx5-sekka を libsekka の入口（sekka_context_handle_key・set_trigger_keys）と新しいページ・ラベル・キーの設定の関数に乗り換え、fcitx5-sekka/src/ から判断を除く（E2E は変えずに通す）
wave: 2
deps: [T002]
status: done
agent: build_T005
base: 8cd034ff7b53b6eb22692db46bfa18faac8efe45
worktree: null
task_branch: null
files:
  - fcitx5-sekka/src/sekka.cpp
  - fcitx5-sekka/src/sekka.h
  - fcitx5-sekka/src/sekkacandidatelist.cpp
  - fcitx5-sekka/src/sekkacandidatelist.h
  - fcitx5-sekka/test/CMakeLists.txt
  - fcitx5-sekka/test/candidate_list_test.cpp
  - fcitx5-sekka/test/selection_keys_test.cpp
  - fcitx5-sekka/test/registration_test.cpp
  - fcitx5-sekka/test/frontend_abi_test.cpp
---

# T005 — fcitx5-sekka を libsekka の入口（sekka_context_handle_key・set_trigger_keys）と新しいページ・ラベル・キーの設定の関数に乗り換え、fcitx5-sekka/src/ から判断を除く（E2E は変えずに通す）

## Context

program の方針（CHARTER Scope「判断の移しかえ」、program SYNTHESIS B4〜B6）で、fcitx5-sekka は libsekka を fcitx5 の UI に写す薄い層にする。今 `fcitx5-sekka/src/` に残る判断は3つ（evidence-codebase.md § fcitx5-sekka に残る判断は3か所）: (1) `SekkaState::keyEvent`（`sekka.cpp:157-171`）が SandS の Space を先に通し、変換キーを `key.normalize().checkKeyList(engine_->normalizedTriggerKeys())` で判定して `sekka_context_trigger` を呼ぶ（M023 で足した `sekka_context_handle_key` と `sekka_context_set_trigger_keys` に乗り換えていない）。(2) `SekkaEngine::applyKeyOptions`（`sekka.cpp:862-891`）が `spaceIsTrigger` を `checkKeyList` で計算し、sticky・ヒントのキーの修飾付きを `states() == KeyStates()` で 0 に落としてから `sekka_context_set_key_options`・`sekka_context_set_hint_key` に渡す。(3) `SekkaCandidateList`（`sekkacandidatelist.cpp:33-216`）がページの先頭・件数・総ページ・現在ページ・ラベル（`key + ". "`）・UI からのページ送りを計算する。T002 が libsekka にこれらの関数を足すので、この task で fcitx5-sekka を乗り換える。守りは既存の E2E（`e2e/`）を期待値を変えずに全部通すこと（INTENT SC6、Q4「既存の E2E を全部通す」、N5）。

## Approach

- `fcitx5-sekka/src/sekka.h` の手書きの宣言（`sekka.h:56-115`）は既存の宣言を変えずに残し、T002 の12関数と3定数（`SEKKA_PREEDIT_*`）、M023 の `sekka_context_set_trigger_keys`・`sekka_context_handle_key`・`sekka_context_query_key`・`sekka_keysym_from_windows_key`（`libsekka/src/capi.rs:2252-2402` の形どおり）の宣言を足す（ヘッダは手書きで cbindgen のヘッダは使わない、evidence-codebase.md § C ABI の宣言）。
- 判断 (1): `SekkaState::keyEvent` は release も press も `sekka_context_handle_key(ctx, keysym, modifiers, is_release)` を1回呼ぶだけにする（SandS の Space の分岐・`checkKeyList`・`sekka_context_trigger`・`sekka_context_process_key_event` を `keyEvent` から除く）。fcitx5 のキーの値（`key.sym()`・`key.states()`）は今と同じく落とさず渡す。SandS の解放で Space を前に送る処理（`sekka.cpp:204-205`、libsekka の `take_forward_key` の結果を写すだけ）は判断ではないので残す。コメント（`sekka.cpp:155` など）の `space_is_trigger` の記述は新しい形に直す。
- 判断 (2): `SekkaEngine::applyKeyOptions` は設定の値を写すだけにする: 変換キーの一覧（`config_.triggerKey` の各キーの keysym と修飾を、`normalize` せずそのまま (keysym, 修飾) の組を平らに並べて）を `sekka_context_set_trigger_keys` に、SandS の真偽を `sekka_context_set_sands` に、sticky のキーを `sekka_context_set_sticky_key(ctx, sym, states)` に、ヒントのキーを `sekka_context_set_hint_key_with_modifiers(ctx, sym, states)` に、選択キーを `sekka_context_set_selection_keys` に渡す（libsekka が正規化・修飾付きの無効化・`space_is_trigger` の算出をする）。`normalizedTriggerKeys()`（`sekka.cpp:852`）と `spaceIsTrigger` の計算と `KeyStates()` の比較を除く。呼ぶ順は「`set_trigger_keys` → `set_sands` → `set_sticky_key` → `set_hint_key_with_modifiers` → `set_selection_keys`」とし、T002 の `sands_trigger_order_` が順に依らないことを確かめている。`sekka_context_set_key_options` は呼ばない（既存の関数は libsekka に残る）。
- 判断 (3): `SekkaCandidateList` はページの先頭・件数・総ページ・現在ページ・ラベルを `sekka_context_get_page_start`・`get_page_candidate_count`・`get_page_count`・`get_current_page`・`get_page_label` から読み、`next`・`prev`・`setPage` は `sekka_context_next_page`・`prev_page`・`select_page` を呼んでから作り直す（呼び返しの形は今の `moveToPage` と同じ）。`hasNext`・`hasPrev` は「現在ページ + 1 < 総ページ」「現在ページ > 0」で答え、ページの算術を自分で持たない。`nextCandidate`・`prevCandidate`（fcitx5 の CursorMovable）は libsekka の選択を1つ動かす既存の関数（`sekka_context_select_candidate` に libsekka の今の index ± 1 を渡す）で、ページの境目の計算をしない（今の E2E の期待どおりなら libsekka のページの関数で作り直す）。`pageSize_`・`pageStart_`・`selectionKeys_`・`kDefaultSelectionKeys`・`". "` の連結を除く。fcitx5 の `CandidateList` の各メソッドの答え（`size`・`label`・`candidate`・`cursorIndex`・`layoutHint`）は libsekka の値を写すだけで、候補の並べ替え・絞り込みをしない（憲章 III、N1 と同じ趣旨）。コンストラクタの引数から選択キーを除いてよい（libsekka が持つ）。
- 既存の GoogleTest（`candidate_list_test.cpp`・`selection_keys_test.cpp`・`registration_test.cpp`）はコンストラクタの引数・呼び方だけを合わせ、期待値（ラベル・件数・ページ・選択位置）は変えない（N5、LESSONS 010・013: 書き換えてよいテストは置き換える振る舞いの打鍵で探す。期待値が変わるなら libsekka 側で fcitx5 と同じ結果に合わせ、ここで期待を変えない）。
- 新しい `fcitx5-sekka/test/frontend_abi_test.cpp` を `fcitx5-sekka/test/CMakeLists.txt` に足し、fcitx5-sekka の手書きの宣言で T002 の関数を呼ぶ GoogleTest（ページ・ラベル `"a. "`・UI のページ送りの境目・`set_sands` と `set_trigger_keys` の順・修飾付きの sticky とヒントの無効・プリエディットの状態）を置く（憲章 II「C ABI 関数は capi.rs の単体テストと fcitx5-sekka の GoogleTest で」）。
- N5（criterion SC6）: E2E の期待値は変えない。`e2e/` に触れない。
- `-Wall -Wextra -Werror` を通す。clang-format・clang-tidy は手元で通す（憲章 原則 I、CI のゲートではない）。メンバ関数・変数は `camelCase`。コメントは英語。

## Interface contract

- `libsekka/src/capi.rs` に足す（既存の関数は不変。T003 のサーバが `sekka::capi::*` として、T005 の fcitx5-sekka が `fcitx5-sekka/src/sekka.h` の手書きの宣言で呼び、T006 が README に書く）:
  ```rust
  /// Values of `sekka_context_get_preedit_state`.
  pub const SEKKA_PREEDIT_EMPTY: c_int = 0;
  pub const SEKKA_PREEDIT_INPUT: c_int = 1;
  pub const SEKKA_PREEDIT_CONVERTED: c_int = 2;

  pub unsafe extern "C" fn sekka_context_get_preedit_state(ctx: *mut SekkaContextFfi) -> c_int;
  pub unsafe extern "C" fn sekka_context_get_page_start(ctx: *mut SekkaContextFfi) -> c_int;
  pub unsafe extern "C" fn sekka_context_get_page_candidate_count(ctx: *mut SekkaContextFfi) -> c_int;
  pub unsafe extern "C" fn sekka_context_get_page_count(ctx: *mut SekkaContextFfi) -> c_int;
  pub unsafe extern "C" fn sekka_context_get_current_page(ctx: *mut SekkaContextFfi) -> c_int;
  pub unsafe extern "C" fn sekka_context_get_page_label(ctx: *mut SekkaContextFfi, position: c_int) -> *mut c_char;
  pub unsafe extern "C" fn sekka_context_next_page(ctx: *mut SekkaContextFfi) -> c_int;
  pub unsafe extern "C" fn sekka_context_prev_page(ctx: *mut SekkaContextFfi) -> c_int;
  pub unsafe extern "C" fn sekka_context_select_page(ctx: *mut SekkaContextFfi, page: c_int) -> c_int;
  pub unsafe extern "C" fn sekka_context_set_sands(ctx: *mut SekkaContextFfi, enabled: c_int) -> c_int;
  pub unsafe extern "C" fn sekka_context_set_sticky_key(ctx: *mut SekkaContextFfi, keysym: u32, modifiers: u32) -> c_int;
  pub unsafe extern "C" fn sekka_context_set_hint_key_with_modifiers(ctx: *mut SekkaContextFfi, keysym: u32, modifiers: u32) -> c_int;
  ```
  C の宣言（cbindgen のヘッダと `fcitx5-sekka/src/sekka.h` に同じ形で出る）: `int sekka_context_get_preedit_state(SekkaContextFfi *ctx);`・`int sekka_context_get_page_start(SekkaContextFfi *ctx);`・`int sekka_context_get_page_candidate_count(SekkaContextFfi *ctx);`・`int sekka_context_get_page_count(SekkaContextFfi *ctx);`・`int sekka_context_get_current_page(SekkaContextFfi *ctx);`・`char *sekka_context_get_page_label(SekkaContextFfi *ctx, int position);`・`int sekka_context_next_page(SekkaContextFfi *ctx);`・`int sekka_context_prev_page(SekkaContextFfi *ctx);`・`int sekka_context_select_page(SekkaContextFfi *ctx, int page);`・`int sekka_context_set_sands(SekkaContextFfi *ctx, int enabled);`・`int sekka_context_set_sticky_key(SekkaContextFfi *ctx, uint32_t keysym, uint32_t modifiers);`・`int sekka_context_set_hint_key_with_modifiers(SekkaContextFfi *ctx, uint32_t keysym, uint32_t modifiers);`
- 意味（n = `sekka_context_get_candidate_count`、k = 選択キーの文字数（既定 `asdfjkl` で 7）、i = `sekka_context_get_candidate_index`。どれも `active()`（単語登録中は一番内側の段）に従う。「候補ウィンドウが開いている」は n > 0）:
  - `sekka_context_get_page_start`: 開いていれば i ≥ 0 のとき `(i / k) * k`、i < 0 のとき 0。閉じている・NULL・パニックは -1。
  - `sekka_context_get_page_candidate_count`: 開いていれば `min(k, n - page_start)`。閉じている・NULL・パニックは 0。
  - `sekka_context_get_page_count`: 開いていれば `(n + k - 1) / k`。閉じている・NULL・パニックは 0。
  - `sekka_context_get_current_page`: 開いていれば `page_start / k`（0 始まり）。閉じている・NULL・パニックは -1。
  - `sekka_context_get_page_label(ctx, position)`: 0 ≤ position < page_candidate_count のとき、選択キーの position 番目の1文字の後に `". "` を付けた文字列（既定で position 0 は `"a. "`、6 は `"l. "`）。`sekka_free_string` で解く。範囲外・閉じている・NULL・パニックは NULL。
  - `sekka_context_next_page`: 開いていて `page_start + k < n` のとき、候補 `page_start + k` を `sekka_context_select_candidate` と同じ道で選んで 1。`sekka_context_prev_page`: 開いていて `page_start > 0` のとき、候補 `page_start - k` を選んで 1。`sekka_context_select_page(ctx, page)`: 開いていて `0 ≤ page * k < n` のとき、候補 `page * k` を選んで 1。どれも何も確定せず、それ以外（最後のページの次・最初のページの前・範囲外・閉じている・NULL・パニック）は何も変えずに 0。
  - `sekka_context_get_preedit_state`: `sekka_context_get_preedit` が空なら `SEKKA_PREEDIT_EMPTY`。第1候補をプリエディットに置いている（`has_staged_candidate()`）か選び直し中（n > 0）なら `SEKKA_PREEDIT_CONVERTED`。それ以外は `SEKKA_PREEDIT_INPUT`。単語登録中の値は doc に書く。NULL・パニックは `SEKKA_PREEDIT_EMPTY`。
  - `sekka_context_set_sands(ctx, enabled)`: SandS だけを `enabled != 0` にする。sticky のキー・ヒントのキー・`space_is_trigger` は変えない。押されたままの Space と保留の sticky のキーを捨てる。適用したら 1、NULL・パニックは 0。新しい context は SandS 無効（既存のまま）。
  - `sekka_context_set_sticky_key(ctx, keysym, modifiers)`: `modifiers != 0` なら受け付けず sticky を無効にして 0。`keysym == 0` なら無効にして 1。それ以外は `sekka_context_set_key_options` の `sticky_keysym` と同じ受け付け方で、受け付けたら 1、受け付けなければ無効にして 0。SandS と `space_is_trigger` は変えない。押されたままの Space と保留の sticky のキーを捨てる。ヒントのキーと同じキーなら sticky が勝つ（既存の `apply_hint_key`）。NULL・パニックは 0。
  - `sekka_context_set_hint_key_with_modifiers(ctx, keysym, modifiers)`: `modifiers != 0` なら受け付けずヒントを無効にして 0。それ以外は `sekka_context_set_hint_key(ctx, keysym)` と同じ（戻り値も）。NULL・パニックは 0。
- M023 の4関数（既存、`libsekka/src/capi.rs:2225-2410` の形と意味のまま。この milestone では変えない。T005 が `fcitx5-sekka/src/sekka.h` に宣言を足して呼び、T006 が README に書く）: `int sekka_context_set_trigger_keys(SekkaContextFfi *ctx, const uint32_t *keys, uintptr_t count);`（`keys[2*i]` = keysym、`keys[2*i+1]` = 修飾、count は組の数 0〜16。修飾無しの Space を含むかが SandS の `space_is_trigger` になる）・`int sekka_context_handle_key(SekkaContextFfi *ctx, uint32_t keysym, uint32_t modifiers, int is_release);`（変換キーなら変換、それ以外は既存のキー処理。戻り値は食べたら 1）・`int sekka_context_query_key(const SekkaContextFfi *ctx, uint32_t keysym, uint32_t modifiers, int is_release);`（状態を変えずに handle_key の判定を答える）・`int sekka_keysym_from_windows_key(uint32_t vk, uint32_t scan_code, int extended, uint32_t ch, uint32_t ch_plain, uint32_t modifiers, uint32_t *out_keysym, uint32_t *out_modifiers);`（Windows のキーを keysym と修飾に写し、2つの出力に書く。写せたら 1、写せないか出力が NULL なら 0）。C の型（`usize` → `uintptr_t` など）は cbindgen のヘッダに合わせる。

## Intent coverage

- SC6

## Acceptance criteria

1. SC6: `fcitx5-sekka/src/` から判断が無くなる — `SekkaState::keyEvent` が `sekka_context_handle_key` を使い、`applyKeyOptions` が `sekka_context_set_trigger_keys`・`sekka_context_set_sands`・`sekka_context_set_sticky_key`・`sekka_context_set_hint_key_with_modifiers` に設定の値を写すだけで、`checkKeyList`・`normalizedTriggerKeys`・`spaceIsTrigger`・`KeyStates()` の比較・`sekka_context_trigger`・`sekka_context_process_key_event`・`sekka_context_set_key_options` の呼び出しが `sekka.cpp` に無い。`SekkaCandidateList` がページの先頭・件数・ラベル・ページ送りを libsekka の関数から得て、`pageSize_`・`pageStart_`・`selectionKeys_`・`". "` の連結が無い。既存の E2E（`e2e/`、期待値は base c7bb533 から不変）が全部通る（N5）。
2. 新しい `frontend_abi_test.cpp` が T002 の関数を fcitx5-sekka の手書きの宣言から呼んで確かめ、`ctest` が全部通る。既存の GoogleTest は期待値を変えない（コンストラクタの引数・呼び方だけを合わせる）。
3. `sekka.h` の既存の宣言は変わらず、T002 の12関数と3定数と M023 の4関数の宣言が足される。`-Wall -Wextra -Werror` でビルドが通る。

## Verify

```bash
set -e
export LC_ALL=C && git diff --quiet c7bb533020cae5bea93c90f9da203b9482d66161 -- e2e && test -z "$(grep -nE 'checkKeyList|normalizedTriggerKeys|spaceIsTrigger|space_is_trigger|sekka_context_set_key_options\(|sekka_context_process_key_event\(|sekka_context_trigger\(|KeyStates\(\)|sands\.value\(\) *&&' fcitx5-sekka/src/sekka.cpp)" && test -z "$(grep -nE 'pageSize_|pageStart_|selectionKeys_|"\. "|kDefaultSelectionKeys' fcitx5-sekka/src/sekkacandidatelist.cpp fcitx5-sekka/src/sekkacandidatelist.h)" && for f in sekka_context_handle_key sekka_context_set_trigger_keys sekka_context_set_sands sekka_context_set_sticky_key sekka_context_set_hint_key_with_modifiers; do grep -qF "$f(" fcitx5-sekka/src/sekka.cpp || { echo "sekka.cpp does not call $f"; exit 1; }; done && for f in sekka_context_get_page_start sekka_context_get_page_candidate_count sekka_context_get_page_label sekka_context_next_page sekka_context_prev_page sekka_context_select_page; do grep -qF "$f(" fcitx5-sekka/src/sekkacandidatelist.cpp || { echo "sekkacandidatelist.cpp does not call $f"; exit 1; }; done && for f in sekka_context_get_preedit_state sekka_context_get_page_start sekka_context_get_page_candidate_count sekka_context_get_page_count sekka_context_get_current_page sekka_context_get_page_label sekka_context_next_page sekka_context_prev_page sekka_context_select_page sekka_context_set_sands sekka_context_set_sticky_key sekka_context_set_hint_key_with_modifiers sekka_context_set_trigger_keys sekka_context_handle_key sekka_context_query_key sekka_keysym_from_windows_key sekka_context_set_key_options sekka_context_process_key_event sekka_context_trigger SEKKA_PREEDIT_CONVERTED; do grep -qF "$f" fcitx5-sekka/src/sekka.h || { echo "sekka.h lacks $f"; exit 1; }; done && grep -qF 'frontend_abi_test.cpp' fcitx5-sekka/test/CMakeLists.txt && test -f fcitx5-sekka/test/frontend_abi_test.cpp && nix develop --command bash -c 'set -euo pipefail; export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix"; export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH"; (cd libsekka && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib >/dev/null); B="$(mktemp -d)"; cmake -S fcitx5-sekka -B "$B" -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX"; cmake --build "$B" --parallel; cmake --install "$B"; ctest --test-dir "$B" --output-on-failure; (cd e2e && pytest -p no:cacheprovider --basetemp="$(mktemp -d)"); rm -rf "$B"'
```
<!-- e2e/ はこの milestone で誰も変えないので base と比べる（SC6・N5）。sekka.h の既存の宣言（set_key_options・process_key_event・trigger）は残ることを grep で見る（既存の C ABI は libsekka に残り、宣言を消さない）。 -->

Heavy: yes

## Log

- 2026-12-09 — created by planner
- 2026-12-09 — build_T005: 実装。sekka.h に T002 の12関数・SEKKA_PREEDIT_* 3定数（enum SekkaPreeditState）・M023 の4関数の宣言を足し（既存の宣言は不変）、`normalizedTriggerKeys` の宣言を除いた。`SekkaState::keyEvent` は `sekka_context_handle_key` を1回呼ぶだけにした（isModifier の早期 return・SandS の Space の分岐・checkKeyList・trigger・process_key_event を除き、未消費の release だけ従来どおり return。SandS の Space の前送りは残す）。`applyKeyOptions` は triggerKey の (sym, states) を平らに `set_trigger_keys` → `set_sands` → `set_sticky_key` → `set_hint_key_with_modifiers` → `set_selection_keys` に写すだけにした。`SekkaCandidateList` はページの先頭・件数・総ページ・現在ページ・ラベルを libsekka から読み、next/prev/setPage は `sekka_context_next_page`/`prev_page`/`select_page` の後に作り直して呼び返し、next/prevCandidate は `sekka_context_select_candidate(今の index ± 1)` の後に作り直して呼び返す。コンストラクタから選択キーの引数を除いた。selection_keys_test.cpp はコンストラクタの引数だけを合わせた（期待値は不変）。新しい frontend_abi_test.cpp（7件）を CMakeLists に足した。clang-format は環境に無く未実行。
- 2026-12-09 — build_T005: Verify（dispatch_driver.py verify）pass（exit 0。ctest 127 件すべて通過、e2e 398 passed）。
- 2026-12-09 — orchestrator Verify (sidecar gsd-path-verify/task-t005-verify): pass, exit 0; output tail:
  ```
     Compiling syn v3.0.6
     Compiling syn v2.0.117
     Compiling fs2 v0.4.3
     Compiling memmap2 v0.9.11
     Compiling parking_lot v0.11.2
     Compiling sled v0.34.7
     Compiling serde_derive v1.0.228
     Compiling multiversion-macros v0.9.0
     Compiling multiversion v0.9.0
     Compiling sekka v0.13.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t005-verify/libsekka)
  note: link against the following native artifacts when linking against this static library. The order and any duplication can be significant on some platforms
  
      Finished `release` profile [optimized] target(s) in 3.74s
      Building pkg-config files
      Building header file using cbindgen
    Populating uninstalled header directory
    Installing pkg-config file
    Installing header file
    Installing static library
    Installing shared library
  ```
