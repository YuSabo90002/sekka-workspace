---
id: T001
title: libsekka の C ABI にキーの文字列（fcitx5 の書き方）を (keysym, modifiers) に読む関数と、離しの時点の素通しを文字の確定に替える設定（既定は off）を足し、capi.rs の単体テストと日英の README とヘッダの確かめを付ける
wave: 1
deps: []
status: done
agent: build_T001
base: f69aeb3d4a8dab868a5e7d7560db667c66372d78
worktree: null
task_branch: null
files:
  - libsekka/src/capi.rs
  - libsekka/src/key_map.rs
  - libsekka/README.md
  - libsekka/README.en.md
  - libsekka/tests/c/header_check.c
---

# T001 — libsekka にキーの文字列の読み取りと、離しの時点の素通しを文字の確定に替える設定を足す

## Context

Windows の設定ファイルは fcitx5-sekka と同じ8項目で、キーは fcitx5 と同じ文字列（`Control+j`・`semicolon`）で書く。libsekka にはその文字列を読む仕組みもキー名の表も無い（evidence-codebase.md § libsekka にキーの文字列を読む仕組みもキーシンボル名の表も無い）。SYNTHESIS「キーの文字列の読み取り」で、修飾 `Control`・`Alt`・`Shift`・`Super` を `+` でつなぎ、キー名は xkb の名前、受ける範囲は `keysym_from_windows_key` の表で読み替えられるキー全部、読めない文字列は不正と決めた（INTENT 問い 4 (a)・E9）。また SandS の Space の単独タップは、`process_release`（`libsekka/src/capi.rs` の `ReleaseAction::SpaceTap` の分岐）が離しの時点で `forward_key = true` を立てて「Space を届けて」と返すだけで、TSF ではキーの押しを後から送り返せないため空白が入らない（evidence-codebase.md § SandS の Space の単独タップは今の Windows では空白にならない）。SYNTHESIS「キーを送り返せないことへの対応」で、libsekka に設定（既定は off、fcitx5-sekka は使わない）を足し、on のときは離しの時点の素通しの代わりに文字を確定のキューに出す（`type_sticky_key` が使う `commit_alt_passthrough_char` と同じ考え方）、Test 段の問い合わせ（`query_key_event` の写し）にも設定を渡して答えを揃える、と決めた。押しの時点の素通し（sticky の後の未消費のキー・Tab・Enter など）は従来どおり（INTENT 問い 1 (a)・E6）。

## Approach

- 足すのは Interface contract の2つの関数だけ。既存の関数の形（名前・引数・戻り値）と意味は変えない（CHARTER veto 2、憲章の FFI 境界規約）。どちらも `# Arguments`・`# Returns`・`# Safety` の doc と `catch_unwind` を付け、NULL とパニックで落ちない。`unsafe` は capi.rs の中だけ。
- キーの文字列の読み取りの本体は `libsekka/src/key_map.rs` の純粋な関数に置き（`keysym_from_windows_key` の隣）、capi.rs はその薄い入口にする。名前の表は、`fixed_keysym` の表のキー（BackSpace・Tab・Return・Escape・Prior・Next・End・Home・Left・Up・Right・Down・Select・Print・Execute・Insert・Delete・F1〜F24・Shift_L・Shift_R・Control_L・Control_R・Alt_L・Alt_R・Super_L・Super_R）、印字できる ASCII（`space`・`exclam`・…・`semicolon`・…・`asciitilde`、`0`〜`9`、`a`〜`z`・`A`〜`Z`）と Latin-1（0xA0〜0xFF の xkb の名前。`yen` を含む）の xkb の名前、`0x01000000 + コードポイント` の keysym の `U3042` の形（xkb の書き方、16進の大小は問わない）。印字できる1文字（例 `;`）もその keysym として読む（fcitx-utils の `Key::keySymFromString` の1文字の扱い）。名前と修飾は大小を区別する（`return`・`control+j` は読めない）。
  - 落とし穴: fcitx5 の設定ファイルには `Control+j` と書かれるが、fcitx5 の UI で捕捉したキーは `Control+J` のように書かれうる。どちらも読め、`normalize_key` を通すと同じキー（変換キーの比較は今のまま正規化してから）になること。読み取りは正規化しない（書かれたとおりの keysym と修飾を返す）。
  - `Control+`・`+j`・`Control++` のような形、知らない修飾名（`Ctrl`・`Hyper`）、知らないキー名は読めない（0）。空文字列は「キー無し」で (0, 0)（fcitx5 の空の Key、ヒントのキー・sticky のキーを空にする設定に使う、E12）。
- 離しの時点の素通しを文字の確定に替える設定は `SekkaContextFfi` の新しい欄にし、`sekka_context_new` で off、`query_key_event` の fork の初期化に写す（写し忘れると Test 段と本番段の答えがずれる、SYNTHESIS の Pitfalls）。`process_release` で、離しの処理の結果が素通しを求めるとき（`SpaceTap` の `consumed == 0`、または `process_press`・`process_trigger` が素通しを求めたまま残したとき）に、on なら `forward_key` を立てずに Space の文字 `' '` を確定のキュー（`commit_alt_passthrough_char` と同じ経路）の末尾に足す。プリエディットを確定してから Space を届ける場面（Linux では「確定した文字列」の後に Space）は、on では確定の文字列の後に `" "` が続く同じ順になること。押しの時点（`process_key_event` の `is_release == false` の経路）は一切変えない。
- 単体テストは capi.rs の `#[cfg(test)] mod tests` に足す。名前の頭で Verify が探す:
  - `e9_`（3つ以上）: `Control+j` → (0x6A, 0x4)、`Control+J` → (0x4A, 0x4) で両方を `normalize_key` すると同じ、`semicolon` と `;` → (0x3B, 0)、`Shift+space` → (0x20, 0x1)、`Return`・`F1`・`Prior` が固定の表の keysym、`Control+Alt+Shift+Super+a` の修飾、空文字列 → (0, 0) で 1、`return`・`control+j`・`Ctrl+j`・`Control+`・知らない名前・NULL・出力が NULL・UTF-8 でない文字列 → 0 で何も書かない。`keysym_from_windows_key` の固定の表の VK すべてと印字できる ASCII のすべてについて、その keysym の名前を読むと同じ keysym になる（表の取りこぼしを縛る）。
  - `e6_`（3つ以上）: off（新しい context）では SandS の Space のタップの離しが今のまま素通しを求め、`sekka_context_query_key` が `SEKKA_KEY_COMMIT_AND_FORWARD` を返す（Linux の挙動が変わらない、N6）。on ではタップの離しが 1 を返し、`sekka_context_take_forward_key` が 0、`sekka_context_poll_output` が `" "`、`sekka_context_query_key` が `SEKKA_KEY_EAT`。押しっぱなしのリピートの後の離しでも `" "` は1つ。Space を押したまま英字以外のキー（Return・数字・記号）を押した後の離しは、off のときと同じく空白を出さない。プリエディットがあるときのタップは off の結果（確定の文字列と素通し）の素通しを `" "` に替えた結果になる。on でも押しの時点の素通し（プリエディットがある状態の Tab・Enter の `SEKKA_KEY_COMMIT_AND_FORWARD`、sticky の後の未消費のキー）は off と同じ。sticky のキーを2回押したときの2回目の押しの答えも off と同じ（N8 の土台）。
  - テストは既存の `capi.rs` のテストの組み立て（`sekka_context_new`・`sekka_context_set_sands`・`sekka_context_set_sticky_key`・`sekka_context_handle_key`）に倣う。
- `libsekka/README.md` と `libsekka/README.en.md` の C ABI の節（「キーの判定」「キーの設定」）に2つの関数を同じ内容で書く（憲章: 日英の README を同じ内容に保つ）。`libsekka/tests/c/header_check.c` に2つの関数を呼ぶ行を足し、cbindgen が生成するヘッダにその名前で出ることを縛る（`-fsyntax-only` なのでリンクはしない）。
- N6（judgment、SC6）: Must not「libsekka に足す設定やキーの読み取りで fcitx5-sekka の挙動を変える」。Detail「足す設定の既定は off で fcitx5-sekka は呼ばず、`fcitx5-sekka/` に差分が無い（あれば挙動を変えないこと）を最終レビューが確かめる（CHARTER veto 1・2）」。`fcitx5-sekka/` と `e2e/` は触らない。既存の capi.rs のテストの期待は1つも変えない。
- 版は上げない（libsekka 0.14.0 は未公開、INTENT 問い 7 (a)）。`Cargo.toml`・`Cargo.lock` は変えない。

## Interface contract

- libsekka の C ABI に足す2つの関数（T001 が定義し、T002 の sekka-config とサーバが使う。既存の関数は変えない）:
  ```rust
  /// Reads a key written the way fcitx5 writes it ("Control+j", "semicolon",
  /// "Shift+space") as a keysym and modifiers
  #[no_mangle]
  pub unsafe extern "C" fn sekka_key_from_string(
      text: *const c_char,
      out_keysym: *mut u32,
      out_modifiers: *mut u32,
  ) -> c_int;

  /// Turns a forward that a key release asks for into a commit of that key's
  /// character (off for a new context)
  #[no_mangle]
  pub unsafe extern "C" fn sekka_context_set_release_forward_as_text(
      ctx: *mut SekkaContextFfi,
      enabled: c_int,
  ) -> c_int;
  ```
  意味: `sekka_key_from_string` は NUL 終端の UTF-8 の `text` を読み、読めたら `*out_keysym` と `*out_modifiers`（Shift `0x1`・Ctrl `0x4`・Alt `0x8`・Super `0x40`。書かれたとおりで正規化しない）に書いて 1 を返す。空文字列は「キー無し」で (0, 0) を書いて 1。読めない文字列・`text` か出力が NULL・UTF-8 でない・パニックは 0 で何も書かない。書き方は、修飾 `Control`・`Alt`・`Shift`・`Super`（大小はこのとおり）を `+` でつないだ後にキー名を1つ。キー名は大小を区別する xkb の名前（`a`・`J`・`semicolon`・`space`・`Return`・`BackSpace`・`F1`・`Prior` など）、印字できる1文字（`;` は `semicolon` と同じ）、または `U3042` の形。受ける範囲は `sekka_keysym_from_windows_key` が返しうる keysym 全部。
  `sekka_context_set_release_forward_as_text` は `enabled != 0` で on。on のとき、キーの離しの処理が素通しを求める場合（今は SandS の Space の単独タップだけ）、素通しを求める代わりにそのキーの文字（Space なら `" "`）を確定の出力（`sekka_context_poll_output`）の末尾に足し、`sekka_context_take_forward_key` は 0 を返す。戻り値（食べたか）は off のときと同じ。押しの時点の素通し（Tab・Enter・sticky の後の未消費のキーなど）は on でも変わらない。`sekka_context_query_key` は同じ設定で答える（on の SandS のタップの離しは `SEKKA_KEY_EAT`）。新しい context は off。押されている Space・保留の sticky・プリエディットは変えない。適用したら 1、NULL・パニックは 0。fcitx5-sekka は呼ばない。

## Intent coverage

- SC2
- SC3
- SC6

## Acceptance criteria

1. SC3（キーの文字列の読み取り）: `sekka_key_from_string` が Interface contract のとおりに読む。E9（held-out）: キーの文字列の読み取りは fcitx5 の書き方に合わせる — 修飾は `Control`・`Alt`・`Shift`・`Super` を `+` でつなぎ、キー名は xkb の名前（`a`〜`z`・`0`〜`9`・`semicolon`・`space`・`Return`・`F1` など）、受ける名前の範囲は TIP が Windows の仮想キーから keysym に読み替えられるキー（`keysym_from_windows_key` の表）全部、読めない文字列は不正（SC5）— ことを、`Control+j`・`semicolon`・`Shift+space`・大小の違う名前（`Control+J` は読めて正規化で `Control+j` と同じ、`return`・`control+j` は読めない）の例と表の全キーの読み戻しで、`libsekka/src/capi.rs` の `e9_` で始まる単体テスト（3つ以上）が縛る。
2. SC2（離しの時点の素通しを文字の確定に替える設定）: `sekka_context_set_release_forward_as_text` が Interface contract のとおりに動く。E6（held-out、libsekka の分）: Space を押したまま英字以外のキー（Enter・数字・記号）を押したとき、Space の単独タップの判定（間に他のキーが入れば空白を出さない）、プリエディットがあるときの Space のタップは Linux と同じ（libsekka のまま）で、文字の確定に替えるのは離しの時点の転送だけ、押しの時点の転送（sticky の後の未消費のキー・Tab・Enter など）は従来どおり素通し、を `libsekka/src/capi.rs` の `e6_` で始まる単体テスト（3つ以上）が縛る。on の SandS のタップの離しは `sekka_context_query_key` が `SEKKA_KEY_EAT`、`sekka_context_handle_key` の後に確定が `" "`、素通しの求めが 0（Test 段と本番段の答えが揃う）。押しっぱなしのリピートでも `" "` は1つ。
3. SC6（libsekka の分）: `libsekka/README.md` と `libsekka/README.en.md` の C ABI の節に2つの関数が同じ内容で書かれ、`libsekka/tests/c/header_check.c` が2つの関数を使い、`cargo cinstall` で入れたヘッダに対して `cc -std=c11 -Wall -Wextra -Werror -fsyntax-only` が通る。libsekka の `cargo fmt --check`・`cargo clippy --all-targets -- -D warnings`・`x86_64-pc-windows-msvc` の clippy・`cargo test` が緑で、既存のテストの期待は変わらない。`fcitx5-sekka/` と `e2e/` は base 06c39c3 から変わらない（N6）。

## Verify

```bash
set -e; export LC_ALL=C; B=06c39c3e0ca17d9d744107247870c05b4a1c1427; for f in sekka_key_from_string sekka_context_set_release_forward_as_text; do grep -qE "pub unsafe extern \"C\" fn ${f}\(" libsekka/src/capi.rs || { echo "capi.rs lacks $f"; exit 1; }; for r in libsekka/README.md libsekka/README.en.md libsekka/tests/c/header_check.c; do grep -qF "$f" "$r" || { echo "$r lacks $f"; exit 1; }; done; done; git diff --quiet "$B" -- fcitx5-sekka e2e || { echo "fcitx5-sekka/ or e2e/ changed (N6)"; exit 1; }; nix develop --command bash -c 'set -euo pipefail; export CARGO_NET_OFFLINE=true; cd libsekka; cargo fmt --check; cargo clippy --offline --all-targets -- -D warnings; cargo clippy --offline --target x86_64-pc-windows-msvc --lib --bins --tests -- -D warnings; cargo test --offline; L="$(cargo test --offline --lib -- --list 2>/dev/null)"; for p in e9_ e6_; do n="$(printf "%s\n" "$L" | grep -cE "^capi::tests::${p}[A-Za-z0-9_]*: test$" || true)"; [ "$n" -ge 3 ] || { echo "expected at least 3 capi tests starting with $p, got $n"; exit 1; }; done; P="$(mktemp -d)"; cargo cinstall --offline --release --prefix="$P" --libdir=lib >/dev/null; cc -std=c11 -Wall -Wextra -Werror -fsyntax-only -I"$P/include" tests/c/header_check.c; for f in sekka_key_from_string sekka_context_set_release_forward_as_text; do grep -qF "$f" "$P/include/sekka/sekka.h" || { echo "installed header lacks $f"; exit 1; }; done; rm -rf "$P"; echo ok'
```
<!-- e9_・e6_ の単体テストの数、README 日英とヘッダの確かめ、fcitx5-sekka/・e2e/ が base のまま（N6）。libsekka の Windows のジョブ（fmt・clippy・build・test）の合否は Windows の CI の run が証拠。 -->

Heavy: yes

## Log

- 2026-12-12 — created by planner
- 2026-12-12 — build_T001: `key_map.rs` に xkb の名前の表（固定の表・印字できる ASCII・Latin-1、別名を含む）と `key_name`・`key_from_string`（修飾 `Control`/`Alt`/`Shift`/`Super` を `+` でつなぐ、1文字・`U3042` の形、空文字列は (0, 0)、大小を区別、正規化しない）を足した。`capi.rs` に `sekka_key_from_string` と `sekka_context_set_release_forward_as_text` を足し、`SekkaContextFfi` の新しい欄 `release_forward_as_text`（`sekka_context_new` で off、`query_key_event` の fork に写す）を置いた。`process_release` の `SpaceTap` で素通しを求めたまま on のときは `forward_key` を下ろして `commit_alt_passthrough_char(' ')` で確定の末尾に足す。押しの経路は変えていない。単体テスト `e9_` 4つ・`e6_` 5つ（各打鍵で query と handle の答えが揃うことも確かめる）。日英の README の「キーの判定」「キーの設定」と `tests/c/header_check.c` に2つの関数を足した。既存のテストの期待は変えていない。Verify（dispatch_driver.py verify）: pass（exit 0、末尾 `ok`）。
- 2026-12-11 — orchestrator Verify (sidecar gsd-path-verify/task-t001-verify): pass, exit 0; output tail:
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
     Compiling sekka v0.14.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t001-verify/libsekka)
  note: link against the following native artifacts when linking against this static library. The order and any duplication can be significant on some platforms
  
      Finished `release` profile [optimized] target(s) in 4.98s
      Building pkg-config files
      Building header file using cbindgen
    Populating uninstalled header directory
    Installing pkg-config file
    Installing header file
    Installing static library
    Installing shared library
  ```
