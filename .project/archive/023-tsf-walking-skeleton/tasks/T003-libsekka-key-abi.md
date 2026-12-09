---
id: T003
title: libsekka の C ABI に変換キーの集合の設定・変換キーの判定込みの入口・状態を変えない問い合わせ・Windows のキーの写像を足す
wave: 1
deps: []
status: done
agent: build_T003
base: e6cf4f897cb0ed98e2ed1056c69c4062fa90a271
worktree: null
task_branch: null
files:
  - libsekka/src/capi.rs
  - libsekka/src/key_map.rs
  - libsekka/src/lib.rs
  - libsekka/src/key_options.rs
  - libsekka/src/context.rs
---

# T003 — libsekka の C ABI に変換キーの集合の設定・変換キーの判定込みの入口・状態を変えない問い合わせ・Windows のキーの写像を足す

## Context

Windows の TIP は判断を持たず、辞書サーバ（T004）が libsekka の C ABI（`sekka::capi::sekka_*`）だけを呼ぶ（program SYNTHESIS「実装言語と libsekka の結び方」）。今の C ABI（33関数）には、(a) 変換キーの判定（fcitx5-sekka の `sekka.cpp:96-200` が `key.normalize().checkKeyList(...)` で行い `sekka_context_trigger` を呼ぶ）、(b) SandS の Space をその判定より先に渡す分岐と `space_is_trigger`、(c) TSF の Test 段に「処理せずに、食べるか・確定してから素通しか・触らないか」だけを答える副作用の無い問い、(d) Windows の VK・文字・修飾から X11 keysym と修飾ビットへの写像が無い（evidence-capability-map.md、program SYNTHESIS「libsekka へ移す判断の範囲と C ABI の足し方」「OnTestKeyDown への答え方」「キーの読み替え」）。この task はそれらを新しい関数として足す。既存の33関数の形と意味は変えず（CHARTER veto 2）、fcitx5-sekka はまだ新しい関数に乗り換えない（M002）。

## Approach

- 足すのは Interface contract の4関数と3定数だけ。既存の33関数（`git show 205d4f2:libsekka/src/capi.rs` の `pub (unsafe )?extern "C" fn`）のシグネチャ・doc に書いた意味・戻り値を変えない（veto 2）。共通の処理を内部の関数に括り出すのは構わないが、既存の経路の結果は変えない。
- 判断はすべて libsekka に書き、Windows 側に複製させない（veto 3）。`unsafe` は `capi.rs` の中だけ（憲章 原則 I）。全関数を `catch_unwind` で包み、NULL を安全に扱う（FFI 境界規約）。公開の型・関数・定数に英語の doc コメント（`# Safety` を含む）。
- `sekka_context_handle_key` は fcitx5-sekka の `SekkaState::keyEvent`（`fcitx5-sekka/src/sekka.cpp:78-200`）の判断の順をそのまま libsekka に写す: 単独の修飾キーは 0、離しは `process_release` の経路、SandS が有効で修飾なしの Space の押下は変換キーの判定より先に既存の押下の経路、正規化した (keysym, modifiers) が変換キーの集合にあれば `sekka_context_trigger` と同じ処理、それ以外は `sekka_context_process_key_event` と同じ処理。正規化は fcitx-utils の `Key::normalize()` と同じ畳み方（Shift だけの英字は Shift を落とし大文字の keysym に、Shift 以外の修飾付きの小文字は大文字、Shift＋記号は Shift を落とす、修飾キー自身が変換キーのときの特例）を libsekka に書き、集合の側にも同じ正規化をかけて比べる（Ctrl+j と Ctrl+J は同じキー）。非変換の経路へ渡す keysym・modifiers は正規化前の値（fcitx5-sekka と同じ）。
- `sekka_context_set_trigger_keys` は集合から「修飾なしの Space が変換キーか」を求め、SandS の `space_is_trigger` に渡す（sands と sticky の設定は変えない）。`sekka_context_set_key_options` の意味は変えない。新しい context の集合は Ctrl+j だけ（`(0x6A, 0x4)` で呼んだのと同じ）。
- `sekka_context_query_key` は、同じ状態で `sekka_context_handle_key` を呼んだときの結果（戻り値と転送のフラグ）を、状態を一切変えずに返す。土台は既存の純粋な判断（`would_forward_outside_registration`・`is_selecting_table_key`・`route_key` の分岐）で、D-12 の flush（置いた候補が次の打鍵で確定し学習される）の前後で答えがずれないこと。context を複製して処理させる方式を取るなら、ユーザー辞書への学習の書き込み・`last commit`・ガイドの時刻・確定のキューが複製から元へ漏れないことを確かめる（N8: Test 段で学習が進んではならない）。
- `sekka_keysym_from_windows_key` は OS の API を呼ばない純粋な関数で、`libsekka/src/key_map.rs`（`lib.rs` に `pub mod key_map;`）に規則と表を置き、`capi.rs` は包むだけ。規則（program SYNTHESIS「キーの読み替え」）: 印字可能文字は文字の値（`ch`、VK_PACKET 0xE7 の文字を含む）。非印字は VK からの固定表（BackSpace 0xFF08・Tab 0xFF09・Return 0xFF0D・Escape 0xFF1B・Left 0xFF51・Up 0xFF52・Right 0xFF53・Down 0xFF54・Home 0xFF50・End 0xFF57・Prior 0xFF55・Next 0xFF56・Insert 0xFF63・Delete 0xFFFF・F1〜F24・修飾キー単独は Shift_L/R 0xFFE1/0xFFE2・Control_L/R 0xFFE3/0xFFE4・Alt_L/R 0xFFE9/0xFFEA・Super_L/R 0xFFEB/0xFFEC、左右は VK_LSHIFT 等とスキャンコード・拡張フラグで分ける）。Ctrl か Super 付きの英字は VK 0x41〜0x5A の大文字。Alt だけのとき（Ctrl・Super なし）は Ctrl・Alt を落とした文字 `ch_plain`（`Alt+f` は `f`、`Alt+Shift+f` は `F`、fcitx5-sekka の rawKey と同じ）。修飾は Shift 0x1・Ctrl 0x4・Alt 0x8・Super 0x40 をそのまま返す。VK の数値をそのまま keysym にしない（VK 0x21〜0x2E が `!`〜`.` に化ける。pitfall (j)）。keysym の無いキーは 0 を返す。
- 単体テストは `capi.rs` の `#[cfg(test)] mod tests` に書き、名前の頭を次にそろえる（Verify が名前で探す）: `query_matches_production_`（問い合わせと本番の一致）、`query_leaves_state_unchanged_`（N8）、`windows_key_map_`（写像の表）、`trigger_keys_`（集合の設定と正規化）、`handle_key_`（入口の判断の順。既存の関数を直に呼んだ結果と同じになること）。
  - 一致のテスト（E13、criterion SC7）: 打鍵表の全キー（`a`〜`z`・`A`〜`Z`・数字・`-`・`;`・`/`・`>`・`.`・記号・Space・BackSpace・Tab・Enter・Escape・矢印・Home・End・PageUp・PageDown・Delete・Ctrl-J・Ctrl-G・Ctrl-N・Ctrl-P・Ctrl-U・Ctrl-I・Ctrl-K・Ctrl-S・Alt-F・Alt-d・単独の Shift、押下と離し）× 全状態（空・ローマ字の入力中・Ctrl-J で第1候補を置いた直後（D-12 の flush の前）・続けて文字を打って flush した後・選び直し中（候補ウィンドウ）・単語登録の段・SandS 有効で Space を押している間）で、同じ打鍵列で作った2つの context の片方に問い合わせ、もう片方で `handle_key` して答えが一致すること。テスト用の辞書は既存の `capi.rs` のテストと同じく `dict_format::write_dict` で作る（漢字・感じ・行う など fcitx5-sekka の README の打鍵表が通る見出し）。
  - 状態を変えないテスト（N8）: 問い合わせを挟んだ context と挟まない context で、その後の `handle_key` の結果・プリエディット・カーソル・候補・確定のキュー・転送のフラグ・ガイドが同じで、学習が起きる状態（第1候補を置いた後の Enter・文字）で問い合わせても、別の context で同じ読みを変換したときの候補の順が問い合わせの前と同じ。
  - 写像の表（E12、criterion SC7）: VK 0x21〜0x2E が `0x21`〜`0x2E` の keysym（記号）にならないことを全部、Ctrl+J（`ch` は 0x0A、`ch_plain` は `j`）→ (0x4A, 0x4)、Shift+K → (`K`, 0x1)、Alt+F → (`f`, 0x8)、Alt+Shift+F → (`F`, 0x9)、Enter・Tab・BackSpace・Escape・矢印・Delete、VK_PACKET、修飾キー単独の左右、keysym の無いキーで 0。
- fcitx5-sekka（`fcitx5-sekka/src/sekka.h`・`sekka.cpp`）は変えない（M002 で乗り換える）。`e2e/` を変えない（SC9、N9）。既存の `capi.rs` のテストの期待値を変えない。`key_options.rs`・`context.rs` は、入口・問い合わせに要る純粋な述語や `space_is_trigger` の更新を足すときだけ触る。
- この task では Windows のターゲットのビルドは確かめない（`rust-toolchain.toml` の targets は同じ wave の T002 が足す）。足すコードは OS に依らないこと。Windows での `cargo test` の緑は T002 の `libsekka-windows` ジョブ（この PR の CI）が証拠。
- `cargo cinstall` が出す C のヘッダ（`sekka.h`）に新しい関数と定数が出ること（cbindgen が拾える形にする）。

## Interface contract

- `libsekka/src/capi.rs` に足す（T004 の辞書サーバが `sekka::capi::*` として呼ぶ）:
  ```rust
  /// Verdicts of `sekka_context_query_key`.
  pub const SEKKA_KEY_PASS: c_int = 0;
  pub const SEKKA_KEY_EAT: c_int = 1;
  pub const SEKKA_KEY_COMMIT_AND_FORWARD: c_int = 2;

  /// `keys` holds `count` (keysym, modifiers) pairs flattened: keys[2*i] = keysym, keys[2*i+1] = modifiers.
  pub unsafe extern "C" fn sekka_context_set_trigger_keys(
      ctx: *mut SekkaContextFfi, keys: *const u32, count: usize) -> c_int;
  pub unsafe extern "C" fn sekka_context_handle_key(
      ctx: *mut SekkaContextFfi, keysym: u32, modifiers: u32, is_release: c_int) -> c_int;
  pub unsafe extern "C" fn sekka_context_query_key(
      ctx: *const SekkaContextFfi, keysym: u32, modifiers: u32, is_release: c_int) -> c_int;
  pub unsafe extern "C" fn sekka_keysym_from_windows_key(
      vk: u32, scan_code: u32, extended: c_int, ch: u32, ch_plain: u32, modifiers: u32,
      out_keysym: *mut u32, out_modifiers: *mut u32) -> c_int;
  ```
- 意味:
  - `sekka_context_set_trigger_keys`: `count` 個の (keysym, modifiers) の組を変換キーの集合にする（0〜16 個、0 は変換キーなし）。適用したら 1。NULL の ctx、`count > 0` で NULL の配列、範囲外の `count`、パニックは 0 で前の集合のまま。新しい context は Ctrl+j（`(0x6A, 0x4)`）だけ。修飾なしの Space が集合にあるかを SandS の `space_is_trigger` に反映する。
  - `sekka_context_handle_key`: 変換キーの判定・SandS の Space の先回しを含む押下・離しの入口。戻り値は消費したら 1、しなかったら 0（NULL・パニックは 0）。確定文字列は `sekka_context_poll_output`、転送は `sekka_context_take_forward_key`、プリエディットは `sekka_context_get_preedit`・`sekka_context_get_preedit_cursor_pos`（UTF-8 のバイト位置）で取る（既存の関数のまま）。
  - `sekka_context_query_key`: 同じ状態で `sekka_context_handle_key` を呼んだら、戻り値 0 → `SEKKA_KEY_PASS`、戻り値 1 で転送のフラグなし → `SEKKA_KEY_EAT`、戻り値 1 で転送のフラグあり → `SEKKA_KEY_COMMIT_AND_FORWARD` を返す。状態・辞書・学習を変えない。NULL・パニックは `SEKKA_KEY_PASS`。
  - `sekka_keysym_from_windows_key`: `vk` は Windows の仮想キー（wParam）、`scan_code` は lParam の bit 16〜23、`extended` は lParam の bit 24、`ch` は修飾そのままの `ToUnicodeEx` の文字（UTF-32、無ければ 0、VK_PACKET はその文字）、`ch_plain` は Ctrl・Alt を落としたキー状態での `ToUnicodeEx` の文字（無ければ 0）、`modifiers` は Shift 0x1・Ctrl 0x4・Alt 0x8・Super 0x40。`handle_key`・`query_key` に渡す keysym と修飾を `out_*` に書いて 1。keysym の無いキー・NULL の出力・パニックは 0 で `out_*` に書かない。OS の API を呼ばない。

## Intent coverage

- SC7
- SC9

## Acceptance criteria

1. SC7: `capi.rs` の単体テストが、問い合わせと本番の一致（打鍵表の全キー × 全状態、D-12 の flush の前後、押下と離し。E13 criterion SC7）と、キーの写像の表（VK 0x21〜0x2E が記号に化けないことを含む。E12 criterion SC7）を確かめ、Linux の `cargo test` で緑。名前の頭が `query_matches_production_`・`query_leaves_state_unchanged_`・`windows_key_map_`・`trigger_keys_`・`handle_key_` のテストがそれぞれ1つ以上ある。Windows の `cargo test` の緑は T002 の `libsekka-windows` ジョブ（この PR の CI）が証拠。
2. 問い合わせは状態を変えない（N8 criterion SC7）: 問い合わせを挟んでも以後の結果・プリエディット・候補・確定・学習が挟まないときと同じ。
3. Interface contract の4関数と3定数があり、`cargo cinstall` が出すヘッダにも出る。既存の33関数のシグネチャは base（205d4f2）と同じ。
4. `sekka_context_handle_key` は、fcitx5-sekka と同じ判断の順（単独の修飾・離し・SandS の Space・変換キー・それ以外）で、既存の関数を直に呼んだときと同じ結果になる。変換キーの集合は fcitx5 の `normalize()` と同じ畳み方で比べる（Ctrl+j と Ctrl+J が同じ）。
5. SC9（この task の分）: libsekka の `cargo fmt --check`・`cargo clippy --all-targets -- -D warnings`・`cargo test` が緑で、既存のテストの期待値を書き換えていない。`fcitx5-sekka/`・`e2e/` に差分が無い（fcitx5-sekka は乗り換えない）。Linux の CI のジョブ全体の緑は project Verify とこの PR の CI が証拠。

## Verify

```bash
set -e
export LC_ALL=C && git diff --quiet 205d4f2132ba1142179e1cbd3caf41fa39fad7ad -- fcitx5-sekka e2e && python3 -c '
import re, subprocess
pat = re.compile(r"pub (?:unsafe )?extern \"C\" fn (\w+)\s*\((.*?)\)\s*(->\s*[^{]*?)?\s*\{", re.S)
norm = lambda s: " ".join(s.split())
old = subprocess.run(["git", "show", "205d4f2132ba1142179e1cbd3caf41fa39fad7ad:libsekka/src/capi.rs"], capture_output=True, text=True, check=True).stdout
new = open("libsekka/src/capi.rs", encoding="utf-8").read()
o = {m.group(1): norm(m.group(0)) for m in pat.finditer(old)}
n = {m.group(1): norm(m.group(0)) for m in pat.finditer(new)}
assert len(o) == 33, len(o)
changed = [k for k in o if n.get(k) != o[k]]
assert not changed, changed
need = {"sekka_context_set_trigger_keys", "sekka_context_handle_key", "sekka_context_query_key", "sekka_keysym_from_windows_key"}
assert need <= set(n), need - set(n)
for c in ["SEKKA_KEY_PASS: c_int = 0", "SEKKA_KEY_EAT: c_int = 1", "SEKKA_KEY_COMMIT_AND_FORWARD: c_int = 2"]:
    assert c in new, c
' && grep -qE '^pub mod key_map;' libsekka/src/lib.rs && nix develop --command bash -c 'set -euo pipefail; export CARGO_NET_OFFLINE=true; cd libsekka; cargo fmt --check; cargo clippy --offline --all-targets -- -D warnings; cargo test --offline; L="$(cargo test --offline --lib -- --list)"; for p in query_matches_production_ query_leaves_state_unchanged_ windows_key_map_ trigger_keys_ handle_key_; do printf "%s\n" "$L" | grep -qE "^capi::tests::${p}[A-Za-z0-9_]*: test$" || { echo "missing test $p"; exit 1; }; done; P="$(mktemp -d)"; cargo cinstall --offline --release --prefix="$P" --libdir=lib >/dev/null; for f in sekka_context_set_trigger_keys sekka_context_handle_key sekka_context_query_key sekka_keysym_from_windows_key SEKKA_KEY_PASS SEKKA_KEY_EAT SEKKA_KEY_COMMIT_AND_FORWARD; do grep -qF "$f" "$P/include/sekka/sekka.h" || { echo "header lacks $f"; exit 1; }; done; rm -rf "$P"'
```

Heavy: yes

## Log

- 2026-12-08 — created by planner
- 2026-12-08 — build_T003 preflight: Interface contract の ```rust ブロックが3定数の後で閉じずに途切れ、4関数のシグネチャ（引数の型・順・離しの表し方・組の渡し方）がどの承認済み成果物（T003・T004 の task、PLAN.md、cd738f5 の版）にも無い。T004 がこの形で `sekka::capi::*` を呼ぶので、推測で決めず止める。製品のパスは変えていない。
- NEEDS-ORCHESTRATOR: 4関数の正確なシグネチャは何か（Interface contract の rust ブロックが途切れている） — readings: (A 推奨・既存の `sekka_context_process_key_event(ctx, keysym: u32, modifiers: u32, is_release: c_int)` に揃える) `sekka_context_set_trigger_keys(ctx: *mut SekkaContextFfi, keys: *const u32, count: usize) -> c_int`（keys は keysym,modifiers を交互に 2*count 個）・`sekka_context_handle_key(ctx: *mut SekkaContextFfi, keysym: u32, modifiers: u32, is_release: c_int) -> c_int`・`sekka_context_query_key(ctx: *const SekkaContextFfi, keysym: u32, modifiers: u32, is_release: c_int) -> c_int`・`sekka_keysym_from_windows_key(vk: u32, scan_code: u32, extended: c_int, ch: u32, ch_plain: u32, modifiers: u32, out_keysym: *mut u32, out_modifiers: *mut u32) -> c_int`; (B) set_trigger_keys を `#[repr(C)] struct SekkaKeyFfi { keysym: u32, modifiers: u32 }` の配列で受ける; (C) set_trigger_keys を keysyms・modifiers の2本の配列で受ける、query_key の ctx を `*mut` にする等の別の型。
- Orchestrator answer: (A) を採る。Interface contract の rust ブロックの途切れは計画の欠け（plan defect）で、T003・T004 の Interface contract に (A) の4つのシグネチャを足してブロックを閉じた（意味の節は変えていない）。既存の `sekka_context_process_key_event` の引数の形（keysym: u32・modifiers: u32・is_release: c_int、戻り値 c_int）と、program SYNTHESIS「libsekka へ移す判断の範囲と C ABI の足し方」（足すだけ）に揃う唯一の読み — T003・T004 の Interface contract、`libsekka/src/capi.rs:1119`。
- 2026-12-08 — build_T003 実装: `capi.rs` に Interface contract (A) の4関数と3定数（`SEKKA_KEY_PASS`・`SEKKA_KEY_EAT`・`SEKKA_KEY_COMMIT_AND_FORWARD`）を足した。既存の `sekka_context_process_key_event`・`sekka_context_trigger` の本体を内部関数（`process_key_event`・`trigger_key_event`）に括り出しただけで、33関数のシグネチャ・意味は変えていない。`handle_key` は fcitx5-sekka の `keyEvent` の順（単独の修飾→0・離し・SandS の Space・正規化した変換キー→trigger・それ以外は正規化前の値で process）。正規化と Windows の写像は新しい `libsekka/src/key_map.rs`（`normalize_key`・`is_lone_modifier_key`・`keysym_from_windows_key`、OS の API なし）。`set_trigger_keys` は集合を正規化して持ち、修飾なしの Space の有無を `KeyState::set_space_is_trigger`（`key_options.rs` に追加、SandS・sticky・押下中の状態は変えない）で反映。`query_key` は `SekkaContext::fork_without_learning`（`context.rs` に追加、辞書を `record_selection`・`save` が何もしない読み取り専用の包みで共有）で複製した context に `handle_key` を走らせて答え、元の context・確定のキュー・転送のフラグ・ガイド・ユーザー辞書を変えない。テストは `capi.rs` に `query_matches_production_`（11状態×打鍵表約120キー×押下・離し、D-12 の flush の前後）・`query_leaves_state_unchanged_`（同じ全組み合わせで問い合わせを挟んでも以後が同じ、選び直しで 感じ を選んだ状態と単語登録の Enter で学習・登録が起きないこと、本番では起きること）・`trigger_keys_`・`handle_key_`（既存の関数で書いた fcitx5 の順と全組み合わせで一致）・`windows_key_map_`（VK 0x21〜0x2E が記号にならない等）。既存のテストの期待値は変えていない。fcitx5-sekka・e2e は無変更。
- 2026-12-08 — build_T003 Verify（dispatch_driver verify）: 1回目は `missing test windows_key_map_` で fail（テストは一覧に在り、手元の同じ判定は rc=0 を5回）。Verify の `printf "%s\n" "$L" | grep -qE ...` は `set -o pipefail` の下で grep -q が先に終わると printf が SIGPIPE になる競合で、一覧は約46KB、パイプが1ページに落ちる環境（pipe-user-pages-soft 超過）で出る。2回目は pass（exit 0、fmt・clippy・test・テスト名・cinstall のヘッダの7語すべて通過）。landing の再実行で同じ競合が出うる点は Verify の文面の側の問題で、この task の files では直せない。
- 2026-12-07 — orchestrator Verify (sidecar gsd-path-verify/task-t003-verify): pass, exit 0; output tail:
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
     Compiling sekka v0.13.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t003-verify/libsekka)
  note: link against the following native artifacts when linking against this static library. The order and any duplication can be significant on some platforms
  
      Finished `release` profile [optimized] target(s) in 3.68s
      Building pkg-config files
      Building header file using cbindgen
    Populating uninstalled header directory
    Installing pkg-config file
    Installing header file
    Installing static library
    Installing shared library
  ```
