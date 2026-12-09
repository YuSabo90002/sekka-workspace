---
id: T002
title: libsekka の C ABI にページ・ラベル・UI のページ送り・SandS と sticky・ヒントのキーの設定・プリエディットの状態の関数を足し、capi.rs の単体テストで fcitx5-sekka の今の結果と同じことを固める
wave: 1
deps: []
status: done
agent: build_T002
base: 481f293f70138c627af9cdce0537145878c37524
worktree: null
task_branch: null
files:
  - libsekka/src/capi.rs
  - libsekka/src/context.rs
  - libsekka/src/key_options.rs
---

# T002 — libsekka の C ABI にページ・ラベル・UI のページ送り・SandS と sticky・ヒントのキーの設定・プリエディットの状態の関数を足し、capi.rs の単体テストで fcitx5-sekka の今の結果と同じことを固める

## Context

program の方針（`.project/SYNTHESIS.md`「libsekka へ移す判断の範囲と C ABI の足し方」の B4〜B6）で、libsekka を唯一の判断の場にする。今は候補のページの先頭・件数・総ページ・現在ページ・ラベル（`"a. "`）・UI からのページ送りが fcitx5-sekka の `SekkaCandidateList`（`fcitx5-sekka/src/sekkacandidatelist.cpp:33-216`）に、sticky・ヒントのキーの修飾付きを 0 に落とす判断と `space_is_trigger` の算出が `SekkaEngine::applyKeyOptions`（`fcitx5-sekka/src/sekka.cpp:862-891`）にある。Windows のサーバ（T003）と fcitx5-sekka の乗り換え（T005）が同じ判断を使えるよう、これらを `libsekka/src/capi.rs` の新しい関数として足す。あわせて、Windows の表示属性（入力中と変換対象）のために、プリエディットの状態を答える関数を足す（INTENT「Define rulings」Q1「足す」、milestone SYNTHESIS「プリエディットの状態の問い合わせ関数の形」: 0 = 空、1 = 入力中、2 = 変換対象（第1候補の表示中・選び直し中）、判定は Rust 側の `ConversionState`（`context.rs:64-73`）と `has_staged_candidate()`（`context.rs:1004`）から）。この task は wave 1 の blocker (1)（ページとラベルの境目）・(2)（SandS と変換キーの Space の後勝ち）・(4)（プリエディットの状態の境目）を `capi.rs` の単体テストで潰す。既存の関数の形と意味は変えない（CHARTER veto 2、憲章「FFI境界規約」）。

## Approach

- 足す関数と定数は Interface contract のとおり（名前・引数・戻り値・意味）。既存の 37 関数の名前・引数・戻り値と意味は変えない。既存の関数の本体を内部関数に括り出すのはよい（M023 の T003 と同じ）。既存の関数の doc を新しい関数への案内に直すのはよいが、意味は変えない（例: `sekka_context_set_selection_keys` の doc の「フロントエンドが `(index / len) * len` を計算する」は、新しいページの関数を使える旨を足してよい）。
- N6（judgment、SC7）: Must not「libsekka の C ABI の既存の関数の形と意味を変える」。Detail「既存の関数の名前・引数・戻り値と意味が変わっていないことを最終レビューが `capi.rs` の差分で確かめる（CHARTER veto 2、憲章の FFI 境界規約）」。Verify が既存の関数のシグネチャの不変を機械で見る。
- ページの関数の値は、fcitx5-sekka の今の `SekkaCandidateList` の計算（`sekkacandidatelist.cpp` のコンストラクタ・`loadCandidates`・`hasPrev`・`hasNext`・`moveToPage`・`totalPages`・`currentPage`・`setPage`）と同じにする。ずれは libsekka 側で fcitx5 と同じ結果に合わせる（INTENT Risks、LESSONS 010・013）。候補の一覧・選択位置は既存の `sekka_context_get_candidates`・`sekka_context_get_candidate_index` と同じく `active()`（単語登録中は一番内側の段）に従う。ページの大きさは `sekka_context_set_selection_keys` に渡した文字列の文字数だけを使う（フロントエンドで二重に持たない、program SYNTHESIS B5）。
- ラベルは fcitx5-sekka が今出している形 `"a. "`（選択キーの1文字の後に `". "`、fcitx5 の `CommonCandidateList::setSelectionKey` の形）をそのまま返す。fcitx5-sekka の E2E（`e2e/test_candidate_ui.py:103`・`e2e/test_candidate_paging.py:282-567`）がこの形を期待している。
- UI のページ送り（`sekka_context_next_page`・`prev_page`・`select_page`）は、新しいページの先頭の候補を既存の `sekka_context_select_candidate` と同じ道で選ぶだけで、何も確定しない（`sekkacandidatelist.cpp:166-182` の `moveToPage` と同じ）。最後のページの次・最初のページの前は何もせず 0（E13、fcitx5 の `hasNext`・`hasPrev` が偽なら何もしない）。
- `sekka_context_set_sands` は SandS だけを変え、sticky のキー・ヒントのキー・`space_is_trigger`（`sekka_context_set_trigger_keys` か `sekka_context_set_key_options` が最後に決めた値）を変えない。押されたままの Space と保留の sticky のキーは `set_key_options` と同じく捨てる。これで fcitx5-sekka（T005）は `space_is_trigger` を自分で計算しなくてよくなり、呼ぶ順で後勝ちがずれる心配が無くなる（blocker (2)）。必要なら `libsekka/src/key_options.rs` の `KeyState` に SandS だけを変えるメソッドを足す（M023 の `set_space_is_trigger` と同じ形）。
- `sekka_context_set_sticky_key`・`sekka_context_set_hint_key_with_modifiers` は、修飾（`modifiers` のどのビットでも、0 でなければ）付きのキーを受け付けず無効（0）にする（B4、E12）。fcitx5-sekka の今の判断（`stickyKey.states() == KeyStates()` でなければ 0）と同じで、fcitx5-sekka は修飾の値を落とさずに渡す。修飾無しなら既存の `sekka_context_set_key_options` の sticky の検査・`sekka_context_set_hint_key` と同じ受け付け方と、sticky とヒントが同じキーのときの扱い（`apply_hint_key`、`capi.rs:826`）にする。
- N7（judgment、SC3、owner は T003 だが libsekka 側の不変をここで守る）: libsekka の新しいコンテキストのヒントのキーの既定（無効、`sekka_context_set_hint_key` の doc の「A new context starts as if called with 0」）を変えない。
- プリエディットの状態（`sekka_context_get_preedit_state`）は Interface contract の規則で libsekka の中で決め、サーバも TIP も推し量らない。境目（第1候補の表示中にローマ字を打ち足した直後、ヒントの入力中、選び直しから Esc で戻った後、確定の直後、単語登録中）の値を単体テストで固定し、単語登録中の値は doc に書く。必要なら `context.rs` に状態を読む `pub` のメソッドを足す。
- 新しい関数はすべて NULL・パニックで Interface contract の既定値を返し（`catch_unwind`、憲章「FFI境界規約」）、`unsafe` は `capi.rs` の中だけ（憲章 原則 I）。docコメント（英語）を付ける。
- 単体テストは `capi.rs` の `#[cfg(test)] mod tests` に足す（名前の頭で Verify が探す）:
  - `e1_`: 候補 0・1・7・8・14・15 件の語（テスト用の辞書は既存の `capi.rs` のテストの作り方で）と既定の選択キー `asdfjkl` で、ページの先頭・件数・総ページ・現在ページ・各位置のラベル・範囲外の位置の NULL が、`sekkacandidatelist.cpp` の式（先頭 `(index / len) * len`、件数 `min(len, total - start)`、総ページ `ceil(total / len)`、現在ページ `start / len`）と同じ。最後のページ（7件に満たない）でも件数の分だけラベルが付く。候補が 0 件（選び直し中でない）ではページの関数が「無い」の値を返す。選択キーを `1234567890` にしても同じ式で10件ずつ。
  - `page_`: `Kanji` + Ctrl-J + Ctrl-J（選び直しに入った直後）で、ページの先頭 0・件数 min(7, 総数)・ラベル `a. `〜`l. `・選択位置 0（SC1 のページの分）。Ctrl-N・Ctrl-P（`sekka_context_process_key_event`）でページをまたいだときに、ページの関数が選択位置を含むページを返す。
  - `e13_`: 最後のページで `sekka_context_next_page`、最初のページで `sekka_context_prev_page` が 0 を返し、選択も候補も変わらない。途中のページでは新しいページの先頭が選ばれ、何も確定しない（`sekka_context_poll_output` が NULL）。`sekka_context_select_page` の範囲外も 0 で何も変わらない。
  - `e12_`: `sekka_context_set_sticky_key`・`sekka_context_set_hint_key_with_modifiers` に修飾付き（例: Ctrl+`;` は `(0x3B, 0x4)`、Shift だけも）を渡すと 0 を返して無効になり（sticky の打鍵が効かない・`Kandou;aida` が絞り込まれない）、修飾無しの `(0x3B, 0)` なら受け付けて効く。
  - `sands_trigger_order_`: `sekka_context_set_trigger_keys` に修飾無しの Space を含めてから `sekka_context_set_sands(ctx, 1)` を呼んでも、その逆の順でも、Space を単独で押して離すと変換する（`space_is_trigger` が保たれる）。Space を含めないときは単独の Space は空白。
  - `preedit_state_`: 空 → 0、ローマ字の入力中 → 1、Ctrl-J で第1候補を置いた後 → 2、そこにローマ字を打ち足した直後・ヒントの入力中・選び直し中（Ctrl-J Ctrl-J）・Esc で戻った後・Enter で確定した後の値を固定する。
  - NULL の ctx で全部の新しい関数が既定値を返すこと。
- fcitx5-sekka・windows-sekka・`e2e/` は触らない（それぞれ T005・T003・不変）。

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
- M023 の4関数（既存、`libsekka/src/capi.rs:2225-2410` の形と意味のまま。この milestone では変えない。T005 が `fcitx5-sekka/src/sekka.h` に宣言を足して呼び、T006 が README に書く）: `int sekka_context_set_trigger_keys(SekkaContextFfi *ctx, const uint32_t *keys, uintptr_t count);`（`keys[2*i]` = keysym、`keys[2*i+1]` = 修飾、count は組の数 0〜16。修飾無しの Space を含むかが SandS の `space_is_trigger` になる）・`int sekka_context_handle_key(SekkaContextFfi *ctx, uint32_t keysym, uint32_t modifiers, int is_release);`（変換キーなら変換、それ以外は既存のキー処理。戻り値は食べたら 1）・`int sekka_context_query_key(const SekkaContextFfi *ctx, uint32_t keysym, uint32_t modifiers, int is_release);`（状態を変えずに handle_key の判定を答える）・`uint32_t sekka_keysym_from_windows_key(uint32_t vk, uint32_t scan_code, int extended, uint32_t ch, uint32_t ch_plain, uint32_t modifiers);`（Windows のキーを keysym に写す）。C の型（`usize` → `uintptr_t` など）は cbindgen のヘッダに合わせる。

## Intent coverage

- SC1
- SC7

## Acceptance criteria

1. SC1（ページとラベルの分）: `capi.rs` の単体テスト `page_` が、`Kanji` + Ctrl-J + Ctrl-J の直後に、既定の選択キーでページの先頭 0・1ページの件数 min(7, 総数)・ラベル `a. ` `s. ` `d. ` `f. ` `j. ` `k. ` `l. `・選択位置 0（1ページ目の先頭）を返すことを確かめる。E1（held-out）: 候補が7件に満たないページ（最後のページ・候補が1〜6件の語）は、ある候補の数だけラベルを付けて並べ、空いた位置のラベルは Linux 版（fcitx5-sekka の `SekkaCandidateList` の式）と同じ扱い（範囲外は NULL）で、単体テスト `e1_` が候補 0・1・7・8・14・15 件と最後のページで、ページの先頭・件数・総ページ・現在ページ・ラベルが `sekkacandidatelist.cpp` の式と同じであることを確かめる。
2. SC7（`capi.rs` の分）: 足した関数（ページ・ラベル・UI のページ送り・SandS・sticky とヒントのキー・プリエディットの状態）を `capi.rs` の単体テスト（`e1_`・`page_`・`e13_`・`e12_`・`sands_trigger_order_`・`preedit_state_` と NULL の扱い）が確かめる。E12（held-out）: sticky・ヒントのキーを修飾付き（例: Ctrl+`;`）で渡すと無効（0）になり、修飾無しなら受け付ける（B4）ことを `e12_` が確かめる。E13（held-out）: UI からの次ページ・前ページは最後のページの次・最初のページの前で Linux 版（fcitx5-sekka の今の動き: 何もしない）と同じ結果になることを `e13_` が確かめる。
3. Interface contract の12関数と3定数が `capi.rs` にあり、`cargo cinstall` のヘッダ（`include/sekka/sekka.h`）に出る。既存の関数の名前・引数・戻り値は base（c7bb533）と同じ（N6）。
4. `sands_trigger_order_` が、`sekka_context_set_sands` と `sekka_context_set_trigger_keys` をどちらの順に呼んでも、修飾無しの Space を変換キーに含めたときの単独の Space が変換になることを確かめる（wave-1 blocker (2)）。`preedit_state_` がプリエディットの状態の境目を固定する（blocker (4)）。
5. libsekka の `cargo fmt --check`・`cargo clippy --all-targets -- -D warnings`（ホストと `x86_64-pc-windows-msvc`）・`cargo test` が通り、既存のテストの期待値は変わらない。新しいコンテキストのヒントのキーの既定（無効）は変わらない（N7）。`e2e/` は base と同じ。

## Verify

```bash
set -e
export LC_ALL=C && test -f libsekka/src/capi.rs && git diff --quiet c7bb533020cae5bea93c90f9da203b9482d66161 -- e2e && python3 -c '
import re, subprocess
pat = re.compile(r"pub (?:unsafe )?extern \"C\" fn (\w+)\s*\((.*?)\)\s*(->\s*[^{]*?)?\s*\{", re.S)
norm = lambda s: " ".join(s.split())
old = subprocess.run(["git", "show", "c7bb533020cae5bea93c90f9da203b9482d66161:libsekka/src/capi.rs"], capture_output=True, text=True, check=True).stdout
new = open("libsekka/src/capi.rs", encoding="utf-8").read()
o = {m.group(1): norm(m.group(0)) for m in pat.finditer(old)}
n = {m.group(1): norm(m.group(0)) for m in pat.finditer(new)}
assert len(o) >= 37, len(o)
changed = [k for k in o if n.get(k) != o[k]]
assert not changed, changed
need = {"sekka_context_get_preedit_state", "sekka_context_get_page_start", "sekka_context_get_page_candidate_count", "sekka_context_get_page_count", "sekka_context_get_current_page", "sekka_context_get_page_label", "sekka_context_next_page", "sekka_context_prev_page", "sekka_context_select_page", "sekka_context_set_sands", "sekka_context_set_sticky_key", "sekka_context_set_hint_key_with_modifiers"}
assert need <= set(n), need - set(n)
for c in ["SEKKA_PREEDIT_EMPTY: c_int = 0", "SEKKA_PREEDIT_INPUT: c_int = 1", "SEKKA_PREEDIT_CONVERTED: c_int = 2"]:
    assert c in new, c
' && nix develop --command bash -c 'set -euo pipefail; export CARGO_NET_OFFLINE=true; cd libsekka; cargo fmt --check; cargo clippy --offline --all-targets -- -D warnings; cargo clippy --offline --target x86_64-pc-windows-msvc --lib --bins --tests -- -D warnings; cargo test --offline; L="$(cargo test --offline --lib -- --list)"; for p in e1_ e12_ e13_ page_ preedit_state_ sands_trigger_order_; do printf "%s\n" "$L" | grep -qE "^capi::tests::${p}[A-Za-z0-9_]*: test$" || { echo "missing test $p"; exit 1; }; done; P="$(mktemp -d)"; cargo cinstall --offline --release --prefix="$P" --libdir=lib >/dev/null; for f in sekka_context_get_preedit_state sekka_context_get_page_start sekka_context_get_page_candidate_count sekka_context_get_page_count sekka_context_get_current_page sekka_context_get_page_label sekka_context_next_page sekka_context_prev_page sekka_context_select_page sekka_context_set_sands sekka_context_set_sticky_key sekka_context_set_hint_key_with_modifiers SEKKA_PREEDIT_CONVERTED; do grep -qF "$f" "$P/include/sekka/sekka.h" || { echo "header lacks $f"; exit 1; }; done; rm -rf "$P"'
```
<!-- 既存の関数のシグネチャの不変は base c7bb533 の capi.rs と比べる。e2e/ はこの milestone で誰も変えないので base と比べてよい。fcitx5-sekka は T005 が変えるのでここでは見ない（LESSONS 022）。 -->

Heavy: yes

## Log

- 2026-12-09 — created by planner
- 2026-12-09 — build_T002: `libsekka/src/capi.rs` に Interface contract の12関数と3定数（`SEKKA_PREEDIT_*`）を足した。既存の関数の形・意味は不変で、`sekka_context_set_hint_key`・`sekka_context_get_preedit`・`sekka_context_select_candidate` の本体を内部関数（`set_hint_keysym`・`preedit_text`・`select_candidate_at`）に括り出しただけ。ページは `page_view`（`active()` の候補数・選択位置・`page_size()`）から `sekkacandidatelist.cpp` の式で出し、UI のページ送りは `select_candidate_at` で新しいページの先頭を選ぶ（何も確定しない）。プリエディットの状態は `preedit_text` が空なら 0、`active()` が `has_staged_candidate()` か候補ありなら 2、それ以外 1（単語登録中は一番内側の段に従う旨を doc に書いた）。`libsekka/src/key_options.rs` に `KeyState::set_sands`・`set_sticky_keysym` と単体テストを足した。`context.rs` は変更なし。テスト: `e1_`（0件=未入力・入力中・第1候補、1件=`Kandou;aida` のヒントで 間道 のみ、7・8・14・15件と `1234567890`、最後のページ）・`page_`・`e13_`・`e12_`・`sands_trigger_order_`・`preedit_state_`（2本）・NULL の既定値と N7。Verify（dispatch_driver verify）: pass（exit 0、libsekka の test 617 通過ほか）。
- 2026-12-09 — orchestrator Verify (sidecar gsd-path-verify/task-t002-verify): pass, exit 0; output tail:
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
     Compiling sekka v0.13.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t002-verify/libsekka)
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
