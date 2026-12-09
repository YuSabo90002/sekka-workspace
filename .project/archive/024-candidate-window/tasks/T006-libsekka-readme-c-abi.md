---
id: T006
title: libsekka の日英の README に C ABI の節を作り、この milestone で足した関数と M023 の4関数を書く
wave: 2
deps: [T002]
status: done
agent: build_T006
base: 8cd034ff7b53b6eb22692db46bfa18faac8efe45
worktree: null
task_branch: null
files:
  - libsekka/README.md
  - libsekka/README.en.md
---

# T006 — libsekka の日英の README に C ABI の節を作り、この milestone で足した関数と M023 の4関数を書く

## Context

libsekka の README（`libsekka/README.md`・`README.en.md`）には C ABI の関数の節が無く、M023 で足した4関数（`sekka_context_set_trigger_keys`・`sekka_context_handle_key`・`sekka_context_query_key`・`sekka_keysym_from_windows_key`）も書かれていない（evidence-codebase.md § libsekka の README に C ABI の節が無い）。INTENT SC8 は「libsekka の README（日英）に C ABI の関数の節があり、この milestone で足した関数と M023 の4関数が書いてある」を求める。公開サブツリーの `README.en.md` は同じディレクトリの日本語の `README.md` と同じ内容に保つ（憲章 基本方針、MUST）。

## Approach

- `libsekka/README.md` に `## C ABI` の節（既存の節の並びの中で「構成」の後か「ビルド」の後の読みやすい位置）を作り、`README.en.md` の同じ位置に `## C ABI` を作る（見出しの並びを日英でそろえる）。
- 節の中身: ヘッダ（`cargo cinstall` が置くヘッダ include/sekka/sekka.h、pkg-config の `sekka`）と文字列の解き方（`sekka_free_string`）の短い説明、そしてこの milestone で足した関数（T002 の Interface contract の12関数と3定数）と M023 の4関数を、関数ごとに1行〜数行で（名前・引数・戻り値・意味）。既存のすべての関数を書き並べる必要は無い（足した関数と M023 の4関数が要る。既存の主な関数を一覧に入れるのはよい）。
- 書く意味は T002 の Interface contract と capi.rs の doc（M023 の4関数は `libsekka/src/capi.rs:2225-2410` の doc）と同じにする。ページの関数の式（`(i / k) * k`・`min(k, n - start)`・`ceil(n / k)`）、ラベルの形 `"a. "`、UI のページ送りが何も確定しないこと、`sekka_context_set_sands` が変換キーの Space の扱いを保つこと、修飾付きの sticky・ヒントのキーは無効になること、プリエディットの状態の値 0・1・2 を書く。
- 既存の関数の形と意味は変えないという約束（憲章「FFI境界規約」）を1行で書いてよい。
- 日本語版は日本語、英語版は英語。同じ関数の集合を同じ順で書く。
- SONAME の行（`libsekka.so.0.13` など、版上げの道具が書き換える行）は触らない（T008 が版上げで書き換える）。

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

- SC8

## Acceptance criteria

1. SC8（README の分）: `libsekka/README.md` と `README.en.md` に `## C ABI` の節があり、この milestone で足した12関数（`sekka_context_get_preedit_state`・`get_page_start`・`get_page_candidate_count`・`get_page_count`・`get_current_page`・`get_page_label`・`next_page`・`prev_page`・`select_page`・`set_sands`・`set_sticky_key`・`set_hint_key_with_modifiers`）と M023 の4関数（`sekka_context_set_trigger_keys`・`sekka_context_handle_key`・`sekka_context_query_key`・`sekka_keysym_from_windows_key`）が両方に書いてある。
2. 日英の見出しの数と階層が同じで、C ABI の節に出る `sekka_` の関数名の集合が日英で同じ。
3. 書いた意味が T002 の Interface contract（と M023 の4関数の capi.rs の doc）と食い違わない（reviewer が見る）。SONAME の行は変えない。

## Verify

```bash
set -e
export LC_ALL=C && test -f libsekka/README.md && test -f libsekka/README.en.md && python3 -c '
import re
def sec(path):
    t = open(path, encoding="utf-8").read()
    heads = [len(m.group(1)) for m in re.finditer(r"^(#+) ", t, re.M)]
    m = re.search(r"^## C ABI\s*$(.*?)(?=^## |\Z)", t, re.M | re.S)
    assert m, path + ": ## C ABI が無い"
    return heads, set(re.findall(r"\bsekka_\w+", m.group(1)))
hj, fj = sec("libsekka/README.md")
he, fe = sec("libsekka/README.en.md")
assert hj == he, ("見出しの並び", hj, he)
need = {"sekka_context_get_preedit_state", "sekka_context_get_page_start", "sekka_context_get_page_candidate_count", "sekka_context_get_page_count", "sekka_context_get_current_page", "sekka_context_get_page_label", "sekka_context_next_page", "sekka_context_prev_page", "sekka_context_select_page", "sekka_context_set_sands", "sekka_context_set_sticky_key", "sekka_context_set_hint_key_with_modifiers", "sekka_context_set_trigger_keys", "sekka_context_handle_key", "sekka_context_query_key", "sekka_keysym_from_windows_key"}
assert need <= fj, need - fj
assert need <= fe, need - fe
assert fj == fe, (fj ^ fe)
'
```
<!-- 版上げ（T008）が SONAME の行を書き換えても落ちないよう、節の中の関数名と見出しの並びだけを見る（LESSONS 022）。 -->

Heavy: no

## Log

- 2026-12-09 — created by planner
- 2026-12-09 — build_T006: libsekka/README.md の「構成」と「インストール」の間に `## C ABI`（ヘッダ・pkg-config・`sekka_free_string`・FFI 境界規約の1行、### キーの判定／キーの設定／候補のページとラベル／プリエディットの状態）を足し、README.en.md の同じ位置に同じ内容の英語版を足した。12関数・3定数と M023 の4関数を capi.rs の doc と Interface contract のとおりに書いた。SONAME の行と既存の行は不変（削除行 0）。dispatch_driver verify: pass（exit 0）。
- 2026-12-09 — orchestrator Verify (sidecar gsd-path-verify/task-t006-verify): pass, exit 0
