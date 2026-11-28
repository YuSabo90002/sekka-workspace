# Review — wave 1, cycle 1

Reviewed HEAD: dc1c2a53471a87751871d05f251064a9f1db4482
Review scope: final

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 2

検査の方式: 再構成した成果物（reconstructed product）。レビュー用 sidecar は Reviewed HEAD `dc1c2a5` のクリーンなチェックアウト。`dc1c2a5` と T002 の landing `2592770` の差は `.project/build/verify-ledger.jsonl` の1行だけ（`git diff --stat 2592770 dc1c2a5`）で、成果物は T002 の landing と同一。SHA の確認: `git rev-parse 31a4d88^` = `4415ca461088efae496c77c42e5e043661d74ab5`（T001 の `base` と一致）、`git rev-parse 2592770^` = `252e5ce284ad14169d0b5c8ebc22c64ed53aeb85`（T002 の `base` と一致）。Verify の証拠は各 task の Log の「orchestrator Verify (sidecar …): pass, exit 0」と、それに対応する `.project/build/verify-ledger.jsonl` の記録（T001: commit `31a4d88`・base `4415ca4`・exit 0、T002: commit `2592770`・base `252e5ce`・exit 0）。task の Verify と project Verify は再実行していない。

## T001 — libsekka に SandS と sticky shift の状態と、それを設定する C ABI を入れる: pass

- ✅ T001/AC1 — `libsekka/src/capi.rs` の `pub unsafe extern "C" fn sekka_context_set_key_options(ctx: *mut SekkaContextFfi, sands_enabled: c_int, sticky_keysym: u32, space_is_trigger: c_int) -> c_int`（`git diff 31a4d88^ 31a4d88` の `@@ -783,10 +788,57 @@` の hunk）。NULL で 0、本体は `catch_unwind(...).unwrap_or(0)`、`KeyState::set_options` が受け付けない値で false を返すと 0。ledger の `capi::tests::set_key_options_accepts_and_rejects_values`・`rejected_sticky_keys_disable_sticky_shift_but_keep_sands` が ok。
- ✅ T001/AC2 — `sekka_context_process_key_event` は `is_release != 0` で `process_release` に回し、`process_release` は `ctx.keys.is_inactive()`（両方 OFF）で即 0 を返し状態を変えない（`capi.rs` の `fn process_release`）。押しは `KeyState::press` が両方 OFF なら `Process{sticky: None, keysym 不変, modifiers から Shift を除いたもの}` を返し、既存の処理を `process_press` に切り出しただけで中身は不変（diff の `@@ -862,35 +925,137 @@`）。既存テストの期待値を変える hunk は無い（テストの hunk は末尾への追加 `@@ -6660,4 +6843,564 @@` だけ）。ledger の cargo test `542 passed; 0 failed; 1 ignored`、`with_both_disabled_releases_return_zero_and_change_nothing` ok。
- ✅ T001/AC3 — ledger で C ABI 経由のテストがすべて ok: SC1 `sands_space_held_over_k_gives_the_same_conversion_as_kanji`、SC2 `sands_space_tap_gives_one_space_even_with_auto_repeat`、SC3 `sticky_semicolon_before_k_gives_the_same_conversion_as_kanji`、E1 `sands_non_letter_keys_are_unshifted_and_the_space_is_not_typed`、E2 `sands_overlapping_presses_give_a_then_uppercase_b`、E3 `sands_in_the_candidate_window_acts_like_shift_letter_or_space`、E4 `sands_tap_is_the_trigger_when_space_is_a_trigger_key`、E5 `reset_drops_the_held_space`、E6 `a_space_release_without_its_press_is_passed_through`、E7 `a_space_with_a_real_modifier_is_not_sands`（Shift・Ctrl・Alt・Super）、E8 `sticky_then_a_digit_or_symbol_types_both`、E9 `sticky_then_backspace_only_cancels`、E10 `sticky_then_a_non_character_key_types_the_key_first`、E11 `a_pending_sticky_key_is_shown_at_the_cursor`、E12 `reset_drops_the_pending_sticky_key`、E14 `sticky_and_sands_together_shift_once`、E15 `set_key_options_drops_the_held_space_and_the_pending_sticky_key`、E13 `rejected_sticky_keys_disable_sticky_shift_but_keep_sands`。
- ✅ T001/AC4 — `libsekka/src/key_options.rs` に `#[test]` が22件（`grep -c '#\[test\]'`）、ledger で `key_options::tests::*` が ok。`grep -nE 'Instant|SystemTime|time::' libsekka/src/key_options.rs` は0件、`unsafe` も0件。差分全体に `eprintln!`・`println!`・`log::`・`dbg!` の追加は無い（`git diff 4415ca4 dc1c2a5 -- libsekka fcitx5-sekka e2e` を grep して0件）。
- ✅ T001/AC5 — T001 の orchestrator Verify（`cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check`）が exit 0（Log と ledger の `result: pass`・`exit_code: 0`）。
- ✅ T001/IF1, T001/IF2, T001/IF3（新しい C ABI 関数、Rust のシグネチャ、C の宣言） — Rust 側は `libsekka/src/capi.rs` の `pub unsafe extern "C" fn sekka_context_set_key_options(ctx: *mut SekkaContextFfi, sands_enabled: c_int, sticky_keysym: u32, space_is_trigger: c_int) -> c_int` で契約と同一。C の宣言は T002 が `fcitx5-sekka/src/sekka.h` に足した `int sekka_context_set_key_options(SekkaContextFfi *ctx, int sands_enabled, uint32_t sticky_keysym, int space_is_trigger);`。
- ✅ T001/IF4（引数の意味） — `sands_enabled != 0`・`space_is_trigger != 0` で bool にし、`sticky_keysym` は `is_valid_sticky_keysym`（`(0x21..=0x7E).contains(&keysym) && !(keysym as u8).is_ascii_alphanumeric()`）で判定、0 は OFF（`key_options.rs` の `set_options`）。
- ✅ T001/IF5（返り値） — 全部反映で 1、NULL で 0、`catch_unwind(...).unwrap_or(0)` でパニック時 0、受け付けない sticky は sticky を 0 にして他2つを反映し 0（`set_options` が false）。C ABI テスト `set_key_options_accepts_and_rejects_values`・`rejected_sticky_keys_disable_sticky_shift_but_keep_sands` が ok（ledger）。
- ✅ T001/IF6（毎回状態を捨てる・new の直後は (0,0,0)） — `set_options` の最後に `self.clear()`。`sekka_context_new` は `keys: KeyState::new()`（`Default` で全部 OFF）。テスト `set_key_options_drops_the_held_space_and_the_pending_sticky_key` が ok。
- ✅ T001/IF7（`sekka_context_process_key_event` のシグネチャは変えない） — 引数 `(ctx, keysym: u32, modifiers: u32, is_release: c_int) -> c_int` は不変（diff の `@@ -847,10 +912,8 @@` は本体だけ）。
- ✅ T001/IF8（フロントエンドがすべての押しと離しを渡す） — libsekka 側は `is_release != 0` を `process_release` に回して受ける。フロントエンドの実装は T002/IF8 で確認。
- ✅ T001/IF9（modifiers のビット、Shift は SandS の判定にだけ使う） — `KeyState::press` が `shift = modifiers & MOD_SHIFT` を SandS の Space の判定（`&& !shift`）にだけ使い、`modifiers & !MOD_SHIFT` を下流（`process_press`）に渡す。`process_press` の doc は「`modifiers` carries no Shift bit」。
- ✅ T001/IF10（返り値の意味、両方 OFF の離しは常に 0 で状態不変） — `process_release` の先頭 `if ctx.keys.is_inactive() { return 0; }`。テスト `with_both_disabled_releases_return_zero_and_change_nothing` が ok。
- ✅ T001/IF11, T001/IF12（SandS が ON のときの Space、フロントエンドが変換キーの判定より前に渡す） — libsekka 側は修飾なし Space の押しを `press` で受けて保留する。フロントエンドの順序は T002/IF12 で確認。
- ✅ T001/IF13（押しを食って保留、オートリピートは食って無視） — `press` で `if !self.space_held { space_held = true; space_used = false; } return PressAction::Consume;`。テスト `sands_space_tap_gives_one_space_even_with_auto_repeat` が ok。
- ✅ T001/IF14（押している間の英字は大文字、英字以外は Shift なしで Space は使われた扱い） — `if self.space_held { self.space_used = true; if plain && keysym_is_lower_letter(keysym) { keysym = to_upper(keysym); } }`。テスト `sands_non_letter_keys_are_unshifted_and_the_space_is_not_typed` が ok。
- ✅ T001/IF15（使われないまま離されたら trigger か Space の押し、食わなければ転送のフラグ） — `release` が `SpaceTap{trigger: space_is_trigger}` を返し、`process_release` が `process_trigger(ctx)` か `process_press(ctx, 0x20, 0)` を呼び、`consumed == 0` なら `ctx.forward_key = true`。テスト `sands_tap_is_the_trigger_when_space_is_a_trigger_key` が ok。
- ✅ T001/IF16（押しを見ていない Space の離しは 0） — `release` の `if keysym != SPACE_KEYSYM || !self.space_held { return ReleaseAction::Ignore; }` → 0。テスト `a_space_release_without_its_press_is_passed_through` が ok。
- ✅ T001/IF17（`sekka_context_trigger`） — `ctx.keys.trigger()` が `space_used = true` にし、保留中の sticky を返して `type_sticky_key` で入れてから `process_trigger`。シグネチャと `catch_unwind` は維持。
- ✅ T001/IF18（`sekka_context_reset`） — `ctx.keys.clear()` を追加（diff の `@@ -783,10 +788,57 @@`）。テスト `reset_drops_the_held_space`・`reset_drops_the_pending_sticky_key` が ok。
- ✅ T001/IF19（保留中のプリエディットとカーソル） — `sekka_context_get_preedit` が `preedit_cursor_byte_pos` の位置に `pending_sticky_char()` を挿入し、`get_preedit_cursor_pos` は `pos + sticky_len` を返す。テスト `a_pending_sticky_key_is_shown_at_the_cursor` が ok。
Warnings (non-blocking):
- T001 の Log の Verify の出力の末尾は clippy の行だけで、cargo test の集計は ledger の stdout にある（`test result: ok. 542 passed; 0 failed; 1 ignored`）。

Contract violations (blocking):
- なし。変更パスは `libsekka/src/capi.rs`・`libsekka/src/key_options.rs`・`libsekka/src/lib.rs`（`files` 内）と task file。`context.rs` は変更なし。task file の変更は `status`・`agent`・`base` と Log の追記だけ。

## T002 — fcitx5-sekka から離し・Shift・設定を libsekka に渡し、E2E と README で SandS と sticky shift を確かめる: pass

- ✅ T002/AC1 — `e2e/test_sands_sticky.py::test_SC1_SandSでSpaceを押している間のkが大文字になり漢字に変換して確定できる`: SandS=True で Space 押す → k → Space 離す（handled=True、確定・転送なし、プリエディット `K`）→ `anji` → Ctrl-J でプリエディット `漢字` → Return で `CommitString` が `["漢字"]`。ledger の E2E で `test_sands_sticky.py ....................`（20件すべて pass）。
- ✅ T002/AC2 — `test_SC2_…`: SandS OFF の `ka` + Space の確定を基準に、ON で Space の押しを4回（オートリピート）送っても何も出ず、離しで同じ確定列。空のときは押し4回の後の離しで Space の押しの転送がちょうど1つ。pass（ledger）。
- ✅ T002/AC3 — `test_SC3_…`: `StickyShiftKey=semicolon` で `;kanji` + Ctrl-J → `漢字`、Return で確定。`;;` → プリエディット `;`、確定 `[";"]`。pass（ledger）。
- ✅ T002/AC4 — `test_SC4_既定ではSpaceの長押しとセミコロンが今と同じ` が pass。既存テストの変更は `e2e/test_config_trigger_key.py:117` の期待の集合に `SandS`・`StickyShiftKey` を足す1か所だけ（`git diff 2592770^ 2592770 -- e2e/test_config_trigger_key.py`、C2 の許可どおり。その他の assert は不変）。他の既存の E2E・GoogleTest のファイルは変更なし（`dbus_helpers.py` は `SHIFT`・`release_key` の追加だけ、`test/CMakeLists.txt` は `key_options_test.cpp` の追加だけ）。ledger: E2E `313 passed, 1 xfailed`、ctest `100% tests passed, 0 tests failed out of 101`、cargo test 542 passed。
- ✅ T002/AC5 — `test_SC5_設定にSandSとStickyShiftKeyが出て既定はOFFと空で変えるとすぐ効く`: `GetConfig` の desc で `SandS` が Boolean、`StickyShiftKey` が Key、value の既定が `("s","False")` と `("s","")`。`SetConfig` で ON にすると再起動なしで SC1・SC3 の打鍵が `漢字` になり、OFF・空に戻すと効かなくなる。E13 は `test_E13_StickyShiftKeyに英字を設定してもstickyは効かず今と同じ入力になる`（`a` を設定しても `aka` が `aka`）。どちらも pass（ledger）。
- ✅ T002/AC6 — `fcitx5-sekka/README.md` と `README.en.md` の両方に「SandS と sticky shift」の節と設定表の2行（`git diff 2592770^ 2592770 -- fcitx5-sekka/README.md fcitx5-sekka/README.en.md`）。両方に `SandS`・`StickyShiftKey`、SC1 の打鍵の例（Space を押す → `k` → 離す → `anji` + Ctrl-J = 漢字）、SC3 の例（`;` `kanji` + Ctrl-J = 漢字、`;` `;` = `;` 1つ）、E1（押している間の英字以外は Shift なしで、離してもスペースは出ない）、E8（`;` `1` → `;1`）、E9（`;` の次の BackSpace は取り消すだけで何も消さない）、既定 OFF、IM を無効にすれば効かない、が同じ内容で書かれている。
- ✅ T002/AC7 — T002 の Verify は PLAN.md の project Verify と同じコマンド列（`--basetemp` だけ違う）で、`2592770` の成果物（base `252e5ce` + T002 の patch）で exit 0（ledger: tools/tests `60 passed`、cargo test・clippy・fmt 通過、ctest 101/101、E2E `313 passed, 1 xfailed in 345.87s`）。
- ✅ T002/AC8（E1） — `test_E1_Spaceを押している間の英字以外はShiftなしで処理し離してもSpaceを出さない`（数字・記号 `1.`、Enter、BackSpace、Ctrl-J のそれぞれで、Space の離しで何も出ない）pass。
- ✅ T002/AC9（E2） — `test_E2_押しが重なる打鍵は英字の押しの時点でSpaceが押されているかで決まる`（`aB`）pass。
- ✅ T002/AC10（E3） — `test_E3_候補ウィンドウを開いている間のSandSはShift英字またはSpaceと同じ`（単独の押し離しで `漢字 ` が確定、押している間の `k` で `漢字` を確定して次が `K`）pass。
- ✅ T002/AC11（E4） — `test_E4_変換キーがSpaceでSandSもONなら単独の押し離しで変換し押している間の英字は大文字`（TriggerKey=space、`Kanji` の後の Space の離しで `漢字`）pass。
- ✅ T002/AC12（E5） — `test_E5_Spaceを押している間のフォーカスアウトとリセットで押している状態を捨てる`（FocusOut・Reset の後の離しは handled=False で何も出ず、次の `k` は小文字）pass。
- ✅ T002/AC13（E6） — `test_E6_押しを見ていないSpaceの離しは素通しする`（handled=False）pass。
- ✅ T002/AC14（E7） — `test_E7_修飾キーと一緒に押したSpaceはSandSの対象外`（Shift・Ctrl）pass。Alt・Super は libsekka 側の `a_space_with_a_real_modifier_is_not_sands`（4つすべて）と、フロントエンドの `modifiers == 0` の条件（`sekka.cpp` の `keyEvent`）で確かめた。
- ✅ T002/AC15（E8） — `test_E8_セミコロンの次の数字や記号はセミコロンを入れてから通常どおり`（`ka;1`・`ka;.`）pass。
- ✅ T002/AC16（E9） — `test_E9_セミコロンの次のBackSpaceはstickyを取り消すだけで何も消さない`（`ka;` → BackSpace → `ka`、次の `k` は小文字）pass。
- ✅ T002/AC17（E10） — `test_E10_セミコロンの次の文字にならないキーはセミコロンを入れてから通常どおり`（Return・Esc で `ka;` を確定して転送、Ctrl-J は `;` がローマ字の文字のときの変換と一致）pass。
- ✅ T002/AC18（E11） — `test_E11_セミコロンを押した直後はプリエディットにセミコロンを仮に表示し次の英字で大文字に置き換える`（`;` → `K`）pass。
- ✅ T002/AC19（E12） — `test_E12_セミコロンの後のフォーカスアウトでstickyを捨て何も確定しない`（ClientUnfocusCommit 付きで FocusOut の確定なし、次の `k` は小文字）pass。
- ✅ T002/AC20（E14） — `test_E14_stickyとSandSが両方ONでセミコロンの後にSpaceを押してkはKが1つ`（`K`、続く `k` で `Kk`）pass。
- ✅ T002/AC21（E15） — `test_E15_キーを押している最中に設定が変わると押している状態とstickyを捨てる`（設定の反映後の Space の離しは handled=False、保留中の `;` は確定されず次の `k` は小文字）pass。`reloadConfig()` が全入力コンテキストに `applyKeyOptions` を呼ぶ（`sekka.cpp` の `SekkaEngine::reloadConfig`）。
- ✅ T002/AC22 — ctest に `KeyOptionsNullTest.NullContextReturnsZero` と `KeyOptionsTest.*` の14件（#87〜#101）が出て Passed（ledger）。キー入力の内容を書き出すログ（`FCITX_INFO`・`FCITX_DEBUG`・`std::cerr` など）の追加は0件（差分の grep）。
- ✅ T002/IF1, T002/IF2, T002/IF3（新しい C ABI 関数、Rust のシグネチャ、C の宣言） — `fcitx5-sekka/src/sekka.h` に `int sekka_context_set_key_options(SekkaContextFfi *ctx, int sands_enabled, uint32_t sticky_keysym, int space_is_trigger);` があり、Rust 側（T001）のシグネチャと一致。ctest `KeyOptionsTest.*` がリンクして Passed。
- ✅ T002/IF4（引数の意味） — `applyKeyOptions` は `config_.sands.value() ? 1 : 0`、`space_is_trigger` は `Key(FcitxKey_space).normalize().checkKeyList(normalizedTriggerKeys())`、sticky は修飾なしのキーなら `stickyKey.sym()`、修飾付きなら 0。受け付けるかの判断は libsekka に任せている（`sekka.cpp` の `SekkaEngine::applyKeyOptions`）。
- ✅ T002/IF5（返り値） — 0 が返っても fcitx5-sekka は何も変えず、libsekka が sticky を OFF にしたまま動く（E13 の E2E が pass）。GoogleTest `ReturnValueReportsAcceptedStickyKey`・`RejectedStickyKeyKeepsStickyShiftOff`・`KeyOptionsNullTest.NullContextReturnsZero` が Passed。
- ✅ T002/IF6（毎回状態を捨てる・new の直後は (0,0,0)） — 入力コンテキストの作成時（`SekkaState::SekkaState` の `applyKeyOptions(ctx_)`）と `reloadConfig()`（全入力コンテキストに `applyKeyOptions`）で呼ぶ。E15 の E2E と GoogleTest `SetKeyOptionsDropsAHeldSpace` が pass。
- ✅ T002/IF7（シグネチャは変えない） — `sekka.h` の `sekka_context_process_key_event` の宣言は不変（diff に変更なし）。
- ✅ T002/IF8（単独の修飾キー以外のすべての押しと離しを渡す、離しは `is_release` 0 以外） — `keyEvent` は `key.isModifier()` の早期 return の後、`isRelease` なら `sekka_context_process_key_event(ctx_, keysym, modifiers, 1)`。以前の「Ignore key releases」の早期 return は削除。
- ✅ T002/IF9（modifiers のビット） — `event.rawKey().states().test(KeyState::Shift)` で `0x1` を足し、Ctrl `0x4`・Alt `0x8`・Super `0x40` は今と同じ。
- ✅ T002/IF10（返り値の扱い） — 食わない離しは何もせず `return`（今と同じくアプリに届く）。食った離しは押しと同じ `filterAndAccept`・`checkAndCommit`・`updatePreedit`・`sekka_context_take_forward_key` の確認を通る。
- ✅ T002/IF11, T002/IF12（SandS が ON の修飾なし Space を変換キーの判定より前に渡し、`sekka_context_trigger` に回さない） — `else if (engine_->config().sands.value() && keysym == FcitxKey_space && modifiers == 0)` の分岐が `checkKeyList(normalizedTriggerKeys())` より前にあり、`sekka_context_process_key_event(..., 0)` を呼ぶ。E4 の E2E（TriggerKey=space）が pass。
- ✅ T002/IF13, T002/IF14（libsekka の保留・オートリピート・押している間の英字） — libsekka 側の挙動（T001/IF13・IF14）を E2E の SC1・SC2・E1・E2 で確かめ、すべて pass。
- ✅ T002/IF15（使われないまま離されたら trigger か Space、食わなければ転送のフラグを見て Space の押しを転送） — 食った離しで `sekka_context_take_forward_key` が立つと `ic_.forwardKey(Key(FcitxKey_space), false)` で Space の押しを転送する。加えて `ic_.forwardKey(Key(FcitxKey_space), true)` で Space の離しも転送する（T002 の Log に記録）。契約が求める押しの転送は満たしている。離しの追加の転送は、元の離しのイベントを `filterAndAccept` で食うために、アプリ側でキーが押されたままにならないようにするもので、契約の他の行と矛盾しない。SC2 の E2E は押しの転送がちょうど1つであることを確かめている。
- ✅ T002/IF16（押しを見ていない Space の離しは 0） — E6 の E2E で離しが handled=False（アプリへ素通し）。
- ✅ T002/IF17（`sekka_context_trigger`） — フロントエンドは変換キーで今と同じく `sekka_context_trigger` を呼び、保留中の Space・sticky の扱いは libsekka 側（T001/IF17）。E1 の Ctrl-J・E10 の Ctrl-J の E2E が pass。
- ✅ T002/IF18（`sekka_context_reset`） — フォーカスアウト・Reset で libsekka の reset が呼ばれ、E5・E12 の E2E が pass。
- ✅ T002/IF19（保留中のプリエディット） — フロントエンドは `updatePreedit` で libsekka のプリエディットをそのまま出し、E11 の E2E で `;` が表示される。
Warnings (non-blocking):
- E7 の E2E は Shift と Ctrl だけを送る。Alt・Super は libsekka の C ABI テストとコードで確かめた（上の AC14）。
- 契約は離しの転送に触れていない（T002/IF15）。Space の押しに続けて離しも転送する実装は満たす読み方として通したが、契約の文言は詰めた方がよい。
- T002 の Log の Verify の出力の末尾は clippy の行だけで、E2E・ctest の集計は ledger の stdout にある。

Contract violations (blocking):
- なし。変更パスは `files` の11件中の10件と task file（`fcitx5-sekka/src/sekka.cpp`・`sekka.h`・`sekkaconfig.h`・`test/key_options_test.cpp`・`test/CMakeLists.txt`・`e2e/test_sands_sticky.py`・`e2e/dbus_helpers.py`・`e2e/test_config_trigger_key.py`・`README.md`・`README.en.md`）。task file の変更は `status`・`agent`・`base` と Log の追記だけ。

## Intent coverage

### SC1 — SandS を ON にすると、`Space押す → k → Space離す → a n j i → Ctrl-J` で、`Kanji` + Ctrl-J と同じ「漢字」の候補が出て確定できる（E2E で確定文字列を確かめる）。: pass
- ✅ `test_SC1_SandSでSpaceを押している間のkが大文字になり漢字に変換して確定できる` が pass（ledger の E2E、20件の `test_sands_sticky.py` すべて pass）。確定文字列 `["漢字"]` を確かめている。held-out E1（`test_E1_Spaceを押している間の英字以外はShiftなしで処理し離してもSpaceを出さない`）、E2（`test_E2_押しが重なる打鍵は英字の押しの時点でSpaceが押されているかで決まる`）、E3（`test_E3_候補ウィンドウを開いている間のSandSはShift英字またはSpaceと同じ`）はすべて pass。judgment N1: libsekka・fcitx5-sekka の差分に keysym・押し下げの状態・打鍵列を書き出すログ（`FCITX_INFO`・`FCITX_DEBUG`・`eprintln!`・`println!`・`log::`・`dbg!`・`std::cerr`）の追加は無い（`git diff 4415ca4 dc1c2a5 -- libsekka fcitx5-sekka e2e` の grep で0件）。
- **Surface**: fcitx5 でのキー入力（アプリに確定する文字列）
- **Check**: Walkthrough 1 — 隔離 fcitx5 で `SandS` を true にし、`Space押す → k → Space離す → a n j i → Ctrl-J` を DBus の `ProcessKeyEvent` で送り、Return で確定（`e2e/test_sands_sticky.py::test_SC1_…`、T002 の orchestrator Verify の E2E で実行）
- **Observed**: Space の押しは handled=True で何も出ず、`k` の後のプリエディットが `K`、Space の離しで確定も転送も無い。`anji` + Ctrl-J でプリエディット `漢字`、Return で `CommitString` が `["漢字"]`。

### SC2 — SandS が ON でも、Space を単独で押して離すと Space が1つ入る（OFF のときの Space と同じ結果）。押しっぱなしのオートリピートで押しイベントが繰り返し来ても Space は増えず、離したときに1つだけ入る。: pass
- ✅ `test_SC2_SandSでもSpaceの単独の押し離しはSpaceが1つでオートリピートでも増えない` が pass（ledger）。held-out E4（`test_E4_変換キーがSpaceでSandSもONなら単独の押し離しで変換し押している間の英字は大文字`）、E5（`test_E5_Spaceを押している間のフォーカスアウトとリセットで押している状態を捨てる`）、E6（`test_E6_押しを見ていないSpaceの離しは素通しする`）、E7（`test_E7_修飾キーと一緒に押したSpaceはSandSの対象外`）はすべて pass。judgment N3: Space の押し・離しの状態を書き出すログの追加は無い（N1 と同じ grep で0件。`key_options.rs` に出力の呼び出しは無い）。
- **Surface**: fcitx5 でのキー入力（アプリに確定する文字列）
- **Check**: Walkthrough 2 — SandS OFF の `ka` + Space の確定を基準にし、SandS を ON にして `ka` の後に Space の押しを4回送ってから離す。空の状態でも押し4回の後に離す（`e2e/test_sands_sticky.py::test_SC2_…`）
- **Observed**: 押している間は確定も転送も無く、離しで OFF のときと同じ確定列が1回だけ出た。空の状態では離しで Space の押しの転送がちょうど1つ（確定なし）。

### SC3 — sticky shift のキーを `;` にすると、`; k a n j i → Ctrl-J` で「漢字」になり、`; ;` で `;` が1つ入る。: pass
- ✅ `test_SC3_stickyのキーをセミコロンにするとkanjiが漢字になりセミコロン2つでセミコロンが1つ入る` が pass（ledger）。held-out E8（`test_E8_セミコロンの次の数字や記号はセミコロンを入れてから通常どおり`）、E9（`test_E9_セミコロンの次のBackSpaceはstickyを取り消すだけで何も消さない`）、E10（`test_E10_セミコロンの次の文字にならないキーはセミコロンを入れてから通常どおり`）、E11（`test_E11_セミコロンを押した直後はプリエディットにセミコロンを仮に表示し次の英字で大文字に置き換える`）、E12（`test_E12_セミコロンの後のフォーカスアウトでstickyを捨て何も確定しない`）、E14（`test_E14_stickyとSandSが両方ONでセミコロンの後にSpaceを押してkはKが1つ`）はすべて pass。judgment N4: sticky の状態・打鍵列を書き出すログの追加は無い（N1 と同じ grep で0件）。
- **Surface**: fcitx5 でのキー入力（アプリに確定する文字列）
- **Check**: Walkthrough 3 — `StickyShiftKey` を `semicolon` にし、`; k a n j i → Ctrl-J` → Return、続けて `; ;` → Return（`e2e/test_sands_sticky.py::test_SC3_…`）
- **Observed**: `;kanji` + Ctrl-J でプリエディット `漢字`、Return で `["漢字"]` が確定。`;;` でプリエディット `;`、Return で `[";"]` が確定。

### SC4 — 既定は両方 OFF で、OFF のときは Space の長押し・`;` の入力を含め、挙動が今と同じ（既存の単体テスト・ctest・E2E の期待値を変えずに通る）。例外は1か所だけ: 設定のキーの集合をちょうど一致で固定する `e2e/test_config_trigger_key.py:117` の期待の集合に、SC5 の `SandS`・`StickyShiftKey` を足す（C2）。そのテストの他の assert と、ほかの既存テストの期待値は変えない。: pass
- ✅ 既存テストの期待値の変更は `e2e/test_config_trigger_key.py:117` の集合への2要素の追加だけ（C2 の例外どおり、`git diff 2592770^ 2592770 -- e2e/test_config_trigger_key.py`）。T001 の `capi.rs` の既存テストの hunk は無く、他の既存の E2E・GoogleTest のファイルは変更なし。ledger: cargo test `542 passed; 0 failed; 1 ignored`、ctest 101/101、E2E `313 passed, 1 xfailed`。`test_SC4_既定ではSpaceの長押しとセミコロンが今と同じ` が pass。コード上も両方 OFF の離しは `is_inactive()` で 0、押しは Shift のビットを除くだけで既存の `process_press` へ流れ、フロントエンドの変換キーの判定は SandS ON の Space 以外は今と同じ。edge E16（criterion SC4）・prohibition N5（criterion SC4）はこの SC の文言どおりで満たす。
- **Surface**: fcitx5 でのキー入力（アプリに確定する文字列）
- **Check**: Walkthrough 4 — 既定の設定で既存の E2E を全部流す（T002 の orchestrator Verify の `(cd e2e && pytest …)`）、および `e2e/test_sands_sticky.py::test_SC4_…`（`ka` の後の Space の長押しと離し、`;k`）
- **Observed**: 既存 E2E を含め `313 passed, 1 xfailed`（xfail は既存の `test_fuzzy_search.py` の1件）。既定では `ka` の後の Space は確定（D-158）、続く押しは確定に足されず、離しは handled=False で何も出ない。`;k` はプリエディット `;k`（`;` はローマ字の文字のまま）。

### SC5 — fcitx5 の Sekka の設定に「SandS」（真偽、既定 OFF）と「sticky shift のキー」（空なら OFF、既定は空）が出て、値を変えて設定を読み直すとすぐ効く（E2E で隔離 fcitx5 の設定を変え、SC1・SC3 の打鍵の結果が変わることを確かめる）。sticky shift のキーには印字できる記号（英数字・Space 以外）だけを受け付ける。: pass
- ✅ `test_SC5_設定にSandSとStickyShiftKeyが出て既定はOFFと空で変えるとすぐ効く` と `test_E13_StickyShiftKeyに英字を設定してもstickyは効かず今と同じ入力になる` が pass（ledger）。設定は `fcitx5-sekka/src/sekkaconfig.h` の `FCITX_CONFIGURATION` に `fcitx::Option<bool> sands{…"SandS"…, false}` と `fcitx::Option<fcitx::Key> stickyShiftKey{…"StickyShiftKey"…, fcitx::Key()}` で足され、独自のファイルや環境変数は使っていない（prohibition N6、criterion SC5）。受け付ける値は libsekka の `is_valid_sticky_keysym`（0x21〜0x7E で英数字以外）、`a`・`1`・Space が拒否されることは C ABI テスト `rejected_sticky_keys_disable_sticky_shift_but_keep_sands` と GoogleTest `KeyOptionsTest.RejectedStickyKeyKeepsStickyShiftOff` が pass（edge E13、criterion SC5）。held-out E15（`test_E15_キーを押している最中に設定が変わると押している状態とstickyを捨てる`）が pass。
- **Surface**: fcitx5 の Sekka の設定（fcitx5-configtool）
- **Check**: Walkthrough 1〜3 — `Controller1.GetConfig`（`fcitx://config/addon/sekka`）で desc と既定値を見て、`SetConfig` で `SandS=True`・`StickyShiftKey=semicolon` にして SC1・SC3 の打鍵を送り、OFF・空に戻して再び送る。`StickyShiftKey=a` で `aka` を打つ（`e2e/test_sands_sticky.py::test_SC5_…`・`test_E13_…`）
- **Observed**: desc で `SandS` は Boolean、`StickyShiftKey` は Key。既定の value は `("s","False")` と `("s","")`。OFF では SC1・SC3 の打鍵が `漢字` にならず、`SetConfig` の直後（fcitx5 の再起動なし）に両方 `漢字` になり、戻すと再び効かなくなった。`StickyShiftKey=a` では `aka` がそのまま `aka`。

### SC6 — `fcitx5-sekka/README.md` と `fcitx5-sekka/README.en.md` に、2つの機能・設定項目・打鍵の例（SC1・SC3 と同じもの）・端の挙動（E1・E8・E9）が同じ内容で書かれている（憲章 III「独自バインディングは文書化」、README.en.md は README.md と同じ内容）。: pass
- ✅ 両方の README に「SandS と sticky shift」（`### SandS and sticky shift`）の節と設定表の2行がある。内容を突き合わせて同じであることを確かめた（上の T002/AC6）。edge E17・prohibition N7 は dismissed。
- **Surface**: fcitx5-sekka の README
- **Check**: Walkthrough 1 — `git show dc1c2a5:fcitx5-sekka/README.md` と `git show dc1c2a5:fcitx5-sekka/README.en.md` を開いて、`SandS`・`StickyShiftKey`・SC1 と SC3 の打鍵の例・E1・E8・E9 の挙動・既定は OFF を探す（`git diff 2592770^ 2592770 -- fcitx5-sekka/README.md fcitx5-sekka/README.en.md` で確認）
- **Observed**: 日本語版・英語版ともに、SandS の表（スペースを押す → `k` → 離す → `anji` + Ctrl-J = 漢字、単独の押し離しでスペース1つ）、E1 の段落（英字以外は Shift なしで働き、離してもスペースは出ない）、sticky shift の表（`;` `kanji` + Ctrl-J = 漢字、`;` `;` = `;` 1つ）、E8（`;` `1` → `;1`）、E9（BackSpace は取り消すだけで何も消さない）、既定 OFF・IM の無効化で効かない、設定表の `SandS`（OFF）と `StickyShiftKey`（空）が同じ内容で書かれていた。

### SC7 — project Verify（tools/tests・cargo build/cinstall/test・`cargo clippy --all-targets -- -D warnings`・`cargo fmt --check`・cmake・ctest・`e2e/` の pytest）が、レビュー対象 HEAD ですべて通る。: pass
- ✅ T002 の orchestrator Verify は PLAN.md の Project verify と同じコマンド列（違いは E2E の `--basetemp` だけ）で、base `252e5ce` + T002 の patch（= `2592770` の木）で exit 0（ledger: `result: pass`・`exit_code: 0`、tools/tests `60 passed`、cargo test 542 passed・1 ignored、clippy・fmt 通過、ctest `100% tests passed, 0 tests failed out of 101`、E2E `313 passed, 1 xfailed in 345.87s`）。Reviewed HEAD `dc1c2a5` と `2592770` の差は `.project/build/verify-ledger.jsonl` だけなので、レビュー対象 HEAD の成果物と同一。edge E18 は dismissed。judgment N2: 差分の E2E に `dbus-run-session`・`.config/fcitx5`・`expanduser` は無く（`git diff 4415ca4 dc1c2a5 -- e2e` の grep で0件）、`e2e/test_sands_sticky.py` は `conftest.py` の隔離ハーネスの `sekka_session_factory` だけでセッションを作り、設定は `Controller1.SetConfig` で隔離 fcitx5 に送っている。

## Summary for orchestrator

- blocked findings: なし
- repeat offenders: なし
- warnings worth a human eye: T002/IF15 の Space の離しの追加の転送（契約は押しの転送だけを書いている。満たす読み方として通した）。E7 の E2E は Shift・Ctrl だけで、Alt・Super は libsekka の C ABI テストで確かめた。INTENT Risks のとおり、実機（Wayland・オートリピートの送り方）の確認は ship 前に手で行う。
