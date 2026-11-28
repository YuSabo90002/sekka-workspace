---
id: T002
title: fcitx5-sekka から離し・Shift・設定を libsekka に渡し、E2E と README で SandS と sticky shift を確かめる
wave: 1
deps: [T001]
status: done
agent: build_T002
base: 252e5ce284ad14169d0b5c8ebc22c64ed53aeb85
worktree: null
task_branch: null
files:
  - fcitx5-sekka/src/sekka.cpp
  - fcitx5-sekka/src/sekka.h
  - fcitx5-sekka/src/sekkaconfig.h
  - fcitx5-sekka/test/key_options_test.cpp
  - fcitx5-sekka/test/CMakeLists.txt
  - e2e/test_sands_sticky.py
  - e2e/dbus_helpers.py
  - e2e/test_config_trigger_key.py
  - fcitx5-sekka/README.md
  - fcitx5-sekka/README.en.md
---

# T002 — fcitx5-sekka から離し・Shift・設定を libsekka に渡し、E2E と README で SandS と sticky shift を確かめる

## Context

M010 は公開 fcitx5-sekka の Issue #1「SandSとsticky key」を実装する（`.project/intent/INTENT.md`）。判断は T001 が libsekka に入れる（Interface contract）。fcitx5-sekka は今、離しイベントを捨て（`fcitx5-sekka/src/sekka.cpp:82`）、Shift の修飾ビットを渡さず（`sekka.cpp:98-107`）、変換キー（`TriggerKey`）を libsekka に渡す前に判定している（`sekka.cpp:145-156`）。設定は fcitx5 の `Configuration` マクロ（`fcitx5-sekka/src/sekkaconfig.h`）で持ち、`reloadConfig()`（`sekka.cpp:504`）で読み直す。E2E は `e2e/conftest.py` の隔離ハーネスで、`process_key` は離しを送れ（`e2e/dbus_helpers.py:119-131`）、設定は `get_config`・`set_config` で変える（`e2e/test_config_trigger_key.py` と同じ方法）。

## Approach

- `sekka.h` の手書きの C ABI 宣言に `sekka_context_set_key_options` を足す。
- `keyEvent`: 離しを捨てずに `is_release` 付きで渡す。単独の修飾キーは今までどおり渡さない。Shift のビット `0x1` を足す。SandS が ON の間は、修飾なしの Space の押しと離しを変換キーの判定より前に `sekka_context_process_key_event` に回す。それ以外のキーの変換キーの判定は今と同じ。食った離しは `filterAndAccept` し、押しと同じく確定・プリエディット・転送を確かめる。Space の押しを転送するときは Space の押しのキーを送る。
- 設定: `sekkaconfig.h` に `SandS`（`fcitx::Option<bool>`、既定 false、表示名 `_("SandS (Space and Shift)")`）と `StickyShiftKey`（`fcitx::Option<fcitx::Key>`、既定は空のキー、表示名 `_("Sticky shift key")`）を足す。各入力コンテキストの作成時と `reloadConfig()` のたびに `sekka_context_set_key_options` を呼ぶ。`space_is_trigger` は、正規化した `TriggerKey` に修飾なしの Space が含まれるかで決める。libsekka が 0 を返したら（受け付けない sticky のキー）sticky shift は OFF のまま動く（SC5・E13）。
- fcitx5-sekka は libsekka の結果を改変しない（憲章 III）。判断のロジックを C++ に持ち込まない（INTENT Scope: out）。
- C2（INTENT Corrections）: `e2e/test_config_trigger_key.py` は117行目の期待の集合に `SandS`・`StickyShiftKey` を足すことだけを許す。
- E2E: `e2e/test_sands_sticky.py` に、SC1〜SC5 と held-out の E1〜E12・E14・E15 を、隔離ハーネスで押し・離し・フォーカスアウト・設定の変更を送って確定文字列とプリエディットで確かめるテストを書く。辞書は既存のミニ辞書（「漢字」が出るもの）を使う。`dbus_helpers.py` には必要な補助（離しを送る短い関数など）だけを足す。
- GoogleTest: `fcitx5-sekka/test/key_options_test.cpp` で、C ABI の `sekka_context_set_key_options` と離しの受け渡しを FFI 境界で確かめる（憲章 II）。`fcitx5-sekka/test/CMakeLists.txt` に足す。
- README: `fcitx5-sekka/README.md` と `README.en.md` に、2つの機能、設定項目（`SandS`・`StickyShiftKey`）、打鍵の例（SC1・SC3 と同じもの）、端の挙動（E1・E8・E9）、既定は OFF で IM を無効にすれば効かなくなることを、同じ内容で書く。
- N1・N3・N4（judgment）: keysym・押し下げの状態・打鍵列を書き出すログ（`FCITX_INFO`・`FCITX_DEBUG` など）を足さない。
- N2（judgment）: `dbus-run-session` を使わず、`~/.config/fcitx5` に書き込まない。E2E は隔離ハーネスだけを通す。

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

- SC1
- SC2
- SC3
- SC4
- SC5
- SC6
- SC7

## Acceptance criteria

1. SC1: SandS を ON にした隔離 fcitx5 で、`Space押す → k → Space離す → a n j i → Ctrl-J` で「漢字」の候補が出て確定できる（E2E）。
2. SC2: SandS が ON でも、Space の単独の押し離しで Space が1つ入り、オートリピートの押しを繰り返し送っても Space は1つだけ（E2E）。
3. SC3: `StickyShiftKey` を `semicolon` にすると `; k a n j i → Ctrl-J` で「漢字」になり、`; ;` で `;` が1つ入る（E2E）。
4. SC4: 既定（両方 OFF）で、既存の E2E・ctest・単体テストが期待値を変えずに通る。OFF のとき Space の長押しと `;` の入力が今と同じ（E2E）。例外は INTENT の C2 の1か所だけ: `e2e/test_config_trigger_key.py:117` の期待の集合に `SandS`・`StickyShiftKey` を足す。そのテストの他の assert と、ほかの既存テストの期待値は変えない。
5. SC5: `get_config` の desc に `SandS` と `StickyShiftKey` が出て、既定は OFF と空。`set_config` で変えると fcitx5 を再起動せずに AC1・AC3 の打鍵の結果が変わる。`StickyShiftKey` に `a` を設定しても sticky shift は効かず、`a` は今と同じ入力になる（E13）（E2E）。
6. SC6: `fcitx5-sekka/README.md` と `README.en.md` に、`SandS`・`StickyShiftKey`・SC1 と SC3 の打鍵の例・E1・E8・E9 の挙動が同じ内容で書かれている。
7. SC7: PLAN.md の project Verify が通る。
8. held-out E1（e2e/test_sands_sticky.py で固定）: Space を押している間に英字以外（数字・記号・Enter・BackSpace・Ctrl-J など）を打つと、そのキーは Shift なしで通常どおり処理し、Space を離したときに Space は出さない（Space は修飾キーとして使われた扱い）。
9. held-out E2（e2e/test_sands_sticky.py で固定）: 押しが重なる打鍵（`a` 押す・離す、Space 押す、`b` 押す、Space 離す、`b` 離す）は `aB` になる。Shift を掛けるかは英字の押しの時点で Space が押されているかだけで決め、時間（タイムアウト）は見ない。
10. held-out E3（e2e/test_sands_sticky.py で固定）: 候補ウィンドウを開いている間の SandS は、その時点で Shift+英字（押している間に英字を打った場合）または Space（単独で押して離した場合）を打ったのと同じに扱う。
11. held-out E4（e2e/test_sands_sticky.py で固定）: 変換キー（TriggerKey）に Space を設定し SandS も ON のとき、Space を単独で押して離すと、離した時点で変換キーとして働く。押している間の英字には Shift が掛かる。
12. held-out E5（e2e/test_sands_sticky.py で固定）: Space を押している間にフォーカスが外れるかリセットされると、押している状態を捨てる。後から来る Space の離しは無視し、何も出さない。
13. held-out E6（e2e/test_sands_sticky.py で固定）: 押しを見ていない Space の離し（IM を有効にする前から押していた場合など）は食わずにアプリへ素通しする。
14. held-out E7（e2e/test_sands_sticky.py で固定）: 本物の Shift・Ctrl・Alt・Super と一緒に押した Space は SandS の対象外で、今と同じ処理。
15. held-out E8（e2e/test_sands_sticky.py で固定）: `;` の次に英字以外の印字キー（数字・記号）を打つと、`;` を入れてから、そのキーを通常どおり処理する（打ったものは失わない）。
16. held-out E9（e2e/test_sands_sticky.py で固定）: `;` の次の BackSpace は sticky を取り消すだけで、何も消さない（本家の `;` + C-h と同じ）。
17. held-out E10（e2e/test_sands_sticky.py で固定）: `;` の次に Enter・Ctrl-J・Esc など文字にならないキーを打つと、`;` を入れてから、そのキーを通常どおり処理する（E8 と同じ規則）。
18. held-out E11（e2e/test_sands_sticky.py で固定）: `;` を押して次を打つ前は、プリエディットに `;` を仮に表示し、次の英字で大文字に置き換える。
19. held-out E12（e2e/test_sands_sticky.py で固定）: `;` の後にフォーカスが外れると sticky を捨てる（何も確定しない）。
20. held-out E14（e2e/test_sands_sticky.py で固定）: sticky と SandS の両方が ON で `;` → Space 押す → `k` は `K` が1つ（Shift は二重に掛からず、sticky はそこで消費される）。
21. held-out E15（e2e/test_sands_sticky.py で固定）: キーを押している最中に設定が変わったら、設定を反映するときに Space を押している状態と sticky を捨てる。
22. `fcitx5-sekka/test/key_options_test.cpp` が ctest で走って通る。キー入力の内容を書き出すログを足していない。

## Verify

```bash
test -f e2e/test_sands_sticky.py && test -f fcitx5-sekka/test/key_options_test.cpp && grep -qF 'sekka_context_set_key_options' fcitx5-sekka/src/sekka.h && grep -qF 'StickyShiftKey' fcitx5-sekka/src/sekkaconfig.h && grep -qF 'SandS' fcitx5-sekka/README.md && grep -qF 'StickyShiftKey' fcitx5-sekka/README.md && grep -qF 'SandS' fcitx5-sekka/README.en.md && grep -qF 'StickyShiftKey' fcitx5-sekka/README.en.md && nix develop --command rustc --version | grep -qF 'rustc 1.100.1' && nix develop --command bash -c 'export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-T002-sands)'
```

Heavy: yes

## Log

- 2026-11-28 — created by planner (quick lane, orchestrator)
- 2026-11-29 — build_T002: blocked（プロダクトコードは未変更）。SC5 の `SandS`・`StickyShiftKey` を `sekkaconfig.h` に足すと、`GetConfig` の value 辞書にも2つのキーが出るため、既存の `e2e/test_config_trigger_key.py:117`（`test_設定スキーマにあいまい検索閾値の項目が無い`）の `assert set(value[1].keys()) == {"DictionaryPath", "UserDictionaryPath", "TriggerKey"}` が必ず落ちる。この E2E は project Verify（SC7）に含まれ、通すには期待の集合に `SandS`・`StickyShiftKey` を足す必要があるが、`e2e/test_config_trigger_key.py` は本タスクの `files` に無い（completion needs an unlisted path）。SC4「既存の E2E が期待値を変えずに通る」と SC5 がこの1つの assert で衝突する。ほかの既存テスト（`fcitx5-sekka/test/config_test.cpp`・`e2e/test_addon_registration.py:78`）は項目の追加で落ちないことを確かめた。
- 2026-11-29 — orchestrator: 上の block（SC4 と SC5 の衝突、`e2e/test_config_trigger_key.py:117`）をユーザーに確認。裁定「1: test_config_trigger_key.py:117 の期待集合に SandS・StickyShiftKey を足すのを SC4 の例外として認める」。プロダクトの変更は無いので、dispatch を取り消して pending に戻し、build recovery（define の訂正 C2 → plan の修正）に回す。
- 2026-11-29 — orchestrator (plan build-repair): INTENT C2 に合わせ、`files` に `e2e/test_config_trigger_key.py` を足し、AC4 と Approach に C2 の例外を書いた。
- 2026-11-29 — build_T002（再 dispatch）: ready。`sekka.h` に `sekka_context_set_key_options` の宣言と `SekkaEngine::applyKeyOptions`・`normalizedTriggerKeys` を足した。`sekkaconfig.h` に `SandS`（bool、既定 false）と `StickyShiftKey`（Key、既定は空）。`keyEvent` は離しを `is_release=1` で渡し（食わなければ何もせず戻る）、Shift のビット `0x1` を rawKey の状態から足し、SandS ON の修飾なし Space の押しを変換キーの判定より前に渡す。食った離しで転送のフラグが立ったら、Space の押しを転送し、アプリでキーが押されたままにならないように Space の離しも続けて転送する（離しのイベント自体は食うため）。入力コンテキストの作成時と `reloadConfig()` で `sekka_context_set_key_options` を呼ぶ（`space_is_trigger` は正規化した TriggerKey に修飾なしの Space があるか、修飾付きの StickyShiftKey は 0 を渡す）。`fcitx5-sekka/test/key_options_test.cpp`（15件）、`e2e/test_sands_sticky.py`（SC1〜SC5・E1〜E15 の20件）、`dbus_helpers.py` に `SHIFT`・`release_key`、`test_config_trigger_key.py` は C2 の期待集合だけを変えた。README.md・README.en.md に同じ内容を足した。キー入力の内容を書き出すログは足していない。Verify: 通った（VERIFY_EXIT=0。tools/tests 通過、cargo test 542 passed・1 ignored ほか、ctest 101/101、E2E 313 passed・1 xfailed）。
- 2026-11-28 — orchestrator Verify (sidecar gsd-path-verify/task-t002-verify): pass, exit 0; output tail:
  ```
      Checking memmap2 v0.9.11
      Checking is-terminal v0.4.17
      Checking getrandom v0.4.2
      Checking rayon v1.11.0
      Checking parking_lot v0.11.2
      Checking regex-automata v0.4.14
      Checking sled v0.34.7
      Checking criterion-plot v0.5.0
      Checking clap v4.6.0
      Checking tempfile v3.27.0
      Checking serde v1.0.228
      Checking serde_json v1.0.149
      Checking regex v1.12.3
      Checking tinytemplate v1.2.1
      Checking sekka v0.7.2 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t002-verify/libsekka)
      Checking half v2.7.1
      Checking ciborium-ll v0.2.2
      Checking ciborium v0.2.2
      Checking criterion v0.5.1
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 2.80s
  ```
