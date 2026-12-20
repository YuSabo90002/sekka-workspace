---
id: T002
title: libsekka に IBus のキーを keysym・修飾・離しに写す keysym_from_ibus_key と C ABI sekka_keysym_from_ibus_key を足し、三層で検証する
wave: 1
deps: []
status: done
agent: build_T002
base: 837d339f6cdad79b47908ca40f2f4ab2c9fa3eb3
worktree: null
task_branch: null
files:
  - libsekka/src/key_map.rs
  - libsekka/src/capi.rs
  - libsekka/docs/c-abi.md
  - libsekka/docs/c-abi.en.md
  - fcitx5-sekka/src/sekka.h
  - fcitx5-sekka/test/frontend_abi_test.cpp
---

# T002 — libsekka に IBus のキーを keysym・修飾・離しに写す keysym_from_ibus_key と C ABI sekka_keysym_from_ibus_key を足し、三層で検証する

## Context

IBus はエンジンに正規化していない `(keyval, keycode, state)` を渡す。keyval は xkb で Shift と CapsLock を当てた後の値で Ctrl は keyval を変えず、state のビットは fcitx5 の KeyState と同じ配置で、違いは離しのビット（`IBUS_RELEASE_MASK` = `1 << 30`）と、GTK4 のクライアントの Super が `IBUS_SUPER_MASK`（`1 << 26`）だけで届くこと（evidence-domain.md）。fcitx5-sekka は fcitx5 の `normalize()`・`rawKey()` に頼ってキーを (keysym, 修飾, 離し) に直している（`fcitx5-sekka/src/sekka.cpp:89-121`）ので、そのまま写すと Ctrl 付きの英字の大小・Super・離しがずれる。憲章の責務分離が「キーの写像の規則」を libsekka の担当とし、CHARTER の veto が判断の IBus 側への複製を禁じるので、写像は libsekka に純粋な関数と C ABI として足す（SYNTHESIS 決定「IBus のキーを libsekka のキーに直す処理の置き場所」、`sekka_keysym_from_windows_key` と同じ形）。この task は T003 のエンジンが呼ぶ関数を出す。

## Approach

- 規則の正は「fcitx5 自身の IBus フロントエンドが同じ値から作る `Key(keyval, state & ~RELEASE)` に、fcitx5-sekka の `keyEvent` の読み方（`fcitx5-sekka/src/sekka.cpp:89-121`: Shift は rawKey から、Ctrl・Alt・Super は normalize 後から、Alt だけのときは rawKey の keysym）を当てた結果と同じ」。具体の規則は Interface contract のとおり。fcitx5 の `Key::normalize()`（上流の fcitx5 のソースの fcitx-utils の key.cpp の 493〜534 行。リポジトリの外、evidence-domain.md § libsekka の normalize_key は fcitx5 の normalize と細部が違う）を読み、表のテストの期待値を合わせる。
- 新しい関数は既存の `normalize_key`（変換キーの比較用）を流用しない。既存の関数（`normalize_key`・`keysym_from_windows_key`・C ABI の57関数）の形と意味は変えない（CHARTER veto、憲章「FFI境界規約」）。
- 修飾を4ビットに絞るのは必須（生の state を渡すと、`modifiers == 0` で判定する SandS が M031 で IBus だけ壊れる。evidence-domain.md § libsekka は修飾をほぼビット検査で読むが、SandS の判定は `modifiers == 0`）。
- C ABI は `sekka_keysym_from_windows_key`（`libsekka/src/capi.rs:2810` 付近）と同じ作り: 出力ポインタの NULL を先に見て 0 を返し、本体を `catch_unwind` で包み、doc コメントに Arguments・Returns・Safety を書く。`unsafe` は `capi.rs` の中だけ。
- libsekka の clippy は `clippy.toml` の `msrv = "1.70.0"` で走るので、それより新しい API（`Option::is_none_or` など）を使わない。コメントは英語。
- 単体テスト（`key_map.rs`）: 表で縛る。少なくとも `j`+Ctrl → (`J` 0x4A, Ctrl, 押し)、`J`+Ctrl+Shift → (`J`, Shift|Ctrl)、`J`+Ctrl+CapsLock（LOCK `1 << 1`）→ (`J`, Ctrl)、`K`+Shift → (`K`, Shift)、`k`+Shift だけ → (`k`, Shift)、`a`+MOD4 と `a`+SUPER（`1 << 26`）→ どちらも (`A`, Super `0x40`)、`j`+Ctrl+NumLock（MOD2 `1 << 4`）→ (`J`, Ctrl)、`d`+Alt → (`d`, Alt)、`D`+Alt+Shift → (`D`, Shift|Alt)、`j`+Ctrl+RELEASE → (`J`, Ctrl, 離し)、ISO_Left_Tab+Shift → (Tab 0xFF09, Shift)、Return・BackSpace はそのまま、keyval 0 → None、HANDLED（`1 << 24`）・FORWARD（`1 << 25`）・ボタンのビットは落ちる。E3（INTENT Edge coverage: Ctrl 付きの英字の keyval は大小・Shift・CapsLock によらず fcitx5 版と同じキーとして渡す）をこの表が libsekka の層で縛る。
- `capi.rs` の単体テスト: 上の表の各行で C ABI の結果が純粋な関数と一致すること、出力のどれかが NULL なら 0 で他の出力にも書かないこと、keyval 0 で 0 を返し何も書かないこと。さらに、`Kanji` を写した keysym・修飾で `sekka_context_handle_key` に押しと離しを流し、`j`+Ctrl・`J`+Ctrl+Shift・`J`+Ctrl+CapsLock の写像の結果がどれも変換キーとして働く（辞書なしでもプリエディットが変換の状態 `SEKKA_PREEDIT_CONVERTED` になる）ことを確かめる。
- fcitx5-sekka: `fcitx5-sekka/src/sekka.h` に `sekka_keysym_from_windows_key` と同じ注記（「fcitx5-sekka は呼ばない。この一覧が C ABI の全体を覆うように宣言する」）を付けて手書きの宣言を足し、`fcitx5-sekka/test/frontend_abi_test.cpp` に `TEST(FrontendAbiTest, KeysymFromIbusKey)` を足して FFI 境界越しに表の主な行（`j`+Ctrl、`J`+Ctrl+Shift、SUPER `1 << 26`、離し、NULL の出力）を確かめる。fcitx5-sekka 自身はこの関数に乗り換えない（`fcitx5-sekka/src/sekka.cpp` は変えない、fcitx5 版の挙動を変えない）。
- `libsekka/docs/c-abi.md` と `c-abi.en.md` の「キー」の節に同じ形で1項目を足す（`tools/tests/test_docs_pairs.py` が日英の見出しと表の行数を比べる）。

## Interface contract

- C ABI `sekka_keysym_from_ibus_key`（T002 が足し、T003 が呼ぶ。既存の関数は変えない）:
  - Rust（`libsekka/src/capi.rs`）: `#[no_mangle] pub unsafe extern "C" fn sekka_keysym_from_ibus_key(keyval: u32, keycode: u32, state: u32, out_keysym: *mut u32, out_modifiers: *mut u32, out_is_release: *mut c_int) -> c_int`。本体は純粋な Rust 関数 `pub fn keysym_from_ibus_key(keyval: u32, keycode: u32, state: u32) -> Option<(u32, u32, bool)>`（`libsekka/src/key_map.rs`、戻り値は (keysym, 修飾, 離し)）を `catch_unwind` で包んだもの
  - C の宣言（`fcitx5-sekka/src/sekka.h` と `libsekka/docs/c-abi.md`、cbindgen の生成ヘッダも同じ形）: `int sekka_keysym_from_ibus_key(uint32_t keyval, uint32_t keycode, uint32_t state, uint32_t *out_keysym, uint32_t *out_modifiers, int *out_is_release);`
  - 戻り値: 3つの出力に書いたら 1。出力のどれかが NULL・`keyval` が 0・パニックのときは 0 で、何も書かない
  - `out_is_release`: `state` に `1 << 30`（IBUS_RELEASE_MASK）があれば 1、無ければ 0
  - `out_modifiers`: Shift `0x1`（state の bit 0）・Ctrl `0x4`（bit 2）・Alt `0x8`（bit 3、MOD1）・Super `0x40`（bit 6 の MOD4 と bit 26 の SUPER のどちらか）の4つのビットだけ。ほかのビット（LOCK・MOD2・MOD3・MOD5・ボタン・HANDLED・FORWARD・RELEASE など）は落とす
  - `out_keysym`: `out_modifiers` に Ctrl か Super があり、keyval が英小文字（0x61〜0x7A）なら大文字（keyval − 0x20）。keyval が ISO_Left_Tab（0xFE20）なら Tab（0xFF09）。それ以外（Alt だけ・Shift だけ・修飾なしを含む）は keyval のまま
  - `keycode` は今は結果に効かない（受け取るだけ）

## Intent coverage

- None

## Acceptance criteria

1. `libsekka/src/key_map.rs` に Interface contract どおりの `keysym_from_ibus_key` があり、Approach の表のテストがすべて緑。E3（held-out の辺で、裁定は「Ctrl 付きの英字の keyval は小文字でも大文字でも、Shift・CapsLock の有無で変わっても fcitx5 版と同じキーとして libsekka に渡す」）を libsekka の層で縛る行（`j`+Ctrl、`J`+Ctrl+Shift、`J`+Ctrl+CapsLock）を含む。
2. `libsekka/src/capi.rs` に Interface contract どおりの `sekka_keysym_from_ibus_key` があり、`capi.rs` の単体テストが表の各行での純粋な関数との一致、NULL の出力と keyval 0 で 0 かつ何も書かないこと、写した3通りの Ctrl-J が `sekka_context_handle_key` で変換キーとして働くことを確かめる。
3. `fcitx5-sekka/src/sekka.h` に Interface contract の C の宣言があり、`TEST(FrontendAbiTest, KeysymFromIbusKey)` が FFI 境界越しに表の主な行と NULL の出力を確かめて緑。`fcitx5-sekka/src/sekka.cpp` は変わらない。
4. `libsekka/docs/c-abi.md`・`c-abi.en.md` に同じ形で関数の項があり、`tools/tests/test_docs_pairs.py` が緑。
5. 既存の C ABI の関数・`normalize_key`・`keysym_from_windows_key` の形と意味は変わらず、libsekka の `cargo test`・`cargo clippy --all-targets -- -D warnings`（msrv 1.70）・`cargo fmt --check` と fcitx5-sekka の GoogleTest の全体が緑。

## Verify

```bash
nix develop --command bash -c 'set -e
export SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH"
grep -qF "int sekka_keysym_from_ibus_key(uint32_t keyval, uint32_t keycode, uint32_t state," fcitx5-sekka/src/sekka.h
grep -qF "sekka_keysym_from_ibus_key" libsekka/docs/c-abi.md
grep -qF "sekka_keysym_from_ibus_key" libsekka/docs/c-abi.en.md
grep -qF "pub fn keysym_from_ibus_key(" libsekka/src/key_map.rs
grep -qF "fn sekka_keysym_from_ibus_key(" libsekka/src/capi.rs
(cd libsekka && cargo fmt --check && cargo clippy --all-targets -- -D warnings && cargo test && cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib)
grep -qF "sekka_keysym_from_ibus_key" "$SEKKA_PREFIX/include/sekka/sekka.h"
cc -std=c11 -Wall -Wextra -Werror -fsyntax-only -I"$SEKKA_PREFIX/include" libsekka/tests/c/header_check.c
cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX"
cmake --build fcitx5-sekka/build --parallel
ctest --test-dir fcitx5-sekka/build --output-on-failure --no-tests=error
ctest --test-dir fcitx5-sekka/build --output-on-failure --no-tests=error -R "FrontendAbiTest\.KeysymFromIbusKey"
python3 -m pytest -p no:cacheprovider tools/tests/test_docs_pairs.py'
```

Heavy: yes

## Log

- 2026-12-19 — created by planner
- 2026-12-19 — coder (build_T002): NEEDS-ORCHESTRATOR: AC2（と Approach の capi.rs の項）は「`j`+Ctrl・`J`+Ctrl+Shift・`J`+Ctrl+CapsLock の写像の結果がどれも `sekka_context_handle_key` で変換キーとして働く」とするが、Interface contract は `J`+Ctrl+Shift を (`J`, Shift|Ctrl) に写すと定め、既定の変換キー (`J`, Ctrl) とは別のキーになる（libsekka の既存のテスト `trigger_keys_default_is_ctrl_j_in_either_case` が「Ctrl+Shift+J is another key: it commits the romaji and forwards」と縛っており、fcitx5-sekka も `sekka.cpp:97-99` で rawKey の Shift を足すので fcitx5 版でも Ctrl+Shift+J は変換しない）。3通りとも変換させるには写像で Shift を落とす（Interface contract と E3 の「fcitx5 版と同じキー」に反する）か `handle_key` の判定を変える（既存の C ABI の意味の変更で veto）しかない。AC2 の `J`+Ctrl+Shift の行は「fcitx5 版と同じ結果（変換せず romaji を確定）」と読んでよいか — readings: (a) fcitx5 版との一致として読む（推し。E3・Interface contract・既存のテストと整合。SYNTHESIS の T006 向け「E2E で `J`+Ctrl+Shift も変換すること」も同じ誤りなので T006 にも波及）; (b) 文字どおり変換させる（Interface contract か veto を破る）。
- 2026-12-19 — coder (build_T002): 実装は (a) の読みで済ませた。`libsekka/src/key_map.rs` に `keysym_from_ibus_key`（Interface contract の規則）と表のテスト（`#[cfg(test)] mod tests`、Approach の全行・keycode 無視・keyval 0・4ビットだけ・Ctrl 付きの英字の `normalize_key` との一致）、`libsekka/src/capi.rs` に `sekka_keysym_from_ibus_key`（NULL を先に見て 0、`catch_unwind`、doc に Arguments・Returns・Safety）と単体テスト（表の各行で純粋な関数と一致、NULL の出力3通りと keyval 0 で 0 かつ何も書かない、`j`+Ctrl と `J`+Ctrl+CapsLock の押しと離しで `Kanji` が1回だけ 漢字・`SEKKA_PREEDIT_CONVERTED`、辞書なしでも CONVERTED、`J`+Ctrl+Shift は fcitx5 版のキーを直接流したときと同じプリエディット（空）で `Kanji` を確定）、`fcitx5-sekka/src/sekka.h` に宣言（注記付き）、`fcitx5-sekka/test/frontend_abi_test.cpp` に `TEST(FrontendAbiTest, KeysymFromIbusKey)`、`libsekka/docs/c-abi.md`・`c-abi.en.md` のキーの節に同じ形の項。既存の関数・`normalize_key`・`keysym_from_windows_key`・`sekka.cpp` は変えていない。Verify（dispatch_driver.py verify）: pass（exit 0。cargo test 704 passed・clippy・fmt・cinstall・header_check・ctest 138/138・KeysymFromIbusKey・test_docs_pairs 68 passed）。(a) と答えが返ればこのまま ready。
- Orchestrator answer: (a) — J+Ctrl+Shift は fcitx5 版の normalize() 後と同じ扱い（確定）。AC2 の「3通り」は j+Ctrl・J+Ctrl+CapsLock が変換し、J+Ctrl+Shift は fcitx5 版と同じ — INTENT.md Edge coverage E3
- 2026-12-19 — orchestrator Verify (sidecar gsd-path-verify/task-t002-verify): pass, exit 0; output tail:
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
     Compiling sekka v0.19.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t002-verify/libsekka)
  note: link against the following native artifacts when linking against this static library. The order and any duplication can be significant on some platforms
  
      Finished `release` profile [optimized] target(s) in 3.88s
      Building pkg-config files
      Building header file using cbindgen
    Populating uninstalled header directory
    Installing pkg-config file
    Installing header file
    Installing static library
    Installing shared library
  ```
