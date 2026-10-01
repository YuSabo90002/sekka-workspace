---
phase: 11-alt
plan: 03
subsystem: input-handling
tags: [fcitx5, libsekka, capi, alt-passthrough, e2e, d186, d187, d188, key-repeat]

requires:
  - phase: 11-alt
    provides: "11-01 の Alt 分岐と keysym の選び方、11-02 の確定表示中・候補ウインドウ中の固定と補助 _テキスト"
provides:
  - "D-186（Alt+Shift+キーは Shift を効かせた文字、Alt+数字・記号はそのままの文字）と印字キーの範囲、キーリピートを capi・隔離 DBus E2E で固定"
  - "D-187（Alt＋文字でないキー）と D-188（Ctrl / Super が重なった Alt）が D-162 のまま（確定してから修飾キー付きで転送、空なら未消費）であることを capi・E2E で固定"
  - "消費した Alt+キーの release は未消費のままであることを E2E で固定"
affects: [11-04, 11-05]

actuals:
  tokens: 20000
  tasks: 2
  commits: 2
plan_head_before: 13544c3361f86ca12e686b0f86643c1576b97f8e

tech-stack:
  added: []
  patterns:
    - "capi の境界テストは新しい context ごとに keysym を回し、assert のメッセージに keysym・modifiers を入れる"
    - "E2E の ForwardKey は body（keysym, states, isRelease）を分解して assert し、Alt・Ctrl・Super のビットまで見る"

key-files:
  created: []
  modified:
    - libsekka/src/capi.rs
    - e2e/test_alt_passthrough.py

key-decisions:
  - "挙動は変えない。このプランはテストとコメントだけを足した（本体の変更なし）"
  - "印字キーの範囲は D-158 と同じ 0x20〜0x7E（Claude's Discretion）。Latin-1 の `¥`（0xA5）は含めない"
  - "キーを離したイベントは今までどおり未消費。release 専用の処理は足さない（Sekka は Phase 1 から release を見ない）"

patterns-established:
  - "D-186 の Shift: アドオンが渡す keysym（rawKey().sym()）にすでに Shift が効いているので、libsekka は keysym をそのまま確定する。C++ の変更（正規化前）でも正規化後でも Alt+Shift+キーは同じ文字になり、違いが出るのは Alt+英小文字だけ"

requirements-completed: [ALT-03]

coverage:
  - id: D1
    description: "Alt+Shift+d は「D」、Alt+Shift+; は「:」、Alt+3 は「3」を確定し転送しない。k のあと Alt+: は「k:」を1回で確定（D-186）"
    requirement: ALT-03
    verification:
      - kind: unit
        ref: "libsekka capi::tests::alt_shift_keys_arrive_with_shift_applied_and_are_committed_as_is"
        status: pass
      - kind: e2e
        ref: "e2e/test_alt_passthrough.py::test_AltShiftや数字のAlt印字キーはそのままの文字を確定する[AltShift_D/AltShift_colon/Alt_3]"
        status: pass
    human_judgment: false
  - id: D2
    description: "Alt 付き印字キーの範囲は 0x20〜0x7E。0x1F・0x7F・0xA5 は preedit があれば確定して転送、空なら未消費（D-158 と同じ）"
    requirement: ALT-03
    verification:
      - kind: unit
        ref: "libsekka capi::tests::alt_printable_ascii_boundaries_decide_between_committing_and_forwarding"
        status: pass
    human_judgment: false
  - id: D3
    description: "KeyState::Repeat 付きの Alt+j の press も、押すたびに j を1回ずつ確定し、ForwardKey は出ない"
    requirement: ALT-03
    verification:
      - kind: e2e
        ref: "e2e/test_alt_passthrough.py::test_Alt印字キーのキーリピートは押すたびに確定する"
        status: pass
    human_judgment: false
  - id: D4
    description: "Alt＋Enter・Esc・BackSpace・Tab・右矢印・F1 は、preedit があれば確定してから Alt 付きのまま転送し、空なら未消費（D-187）"
    requirement: ALT-03
    verification:
      - kind: unit
        ref: "libsekka capi::tests::alt_with_a_non_printable_key_commits_and_forwards_as_before / alt_with_a_non_printable_key_and_nothing_to_commit_is_not_consumed"
        status: pass
      - kind: e2e
        ref: "e2e/test_alt_passthrough.py::test_Altと文字でないキーは確定してからAlt付きのまま転送する[Enter/Esc/BackSpace/Tab/Right/F1]、test_空のときのAltと文字でないキーは消費されない[同じ id]"
        status: pass
    human_judgment: false
  - id: D5
    description: "Ctrl+Alt・Super+Alt の付いた印字キーは Alt を外さず、preedit・確定表示中・候補ウインドウ中は確定してから修飾キー付きで転送、空なら未消費。候補ウインドウ中の Alt+Enter も確定してから転送（D-188）"
    requirement: ALT-03
    verification:
      - kind: unit
        ref: "libsekka capi::tests::ctrl_or_super_with_alt_and_nothing_to_commit_is_not_consumed / ctrl_or_super_with_alt_commits_and_forwards_in_the_commit_display_state_and_selection_mode"
        status: pass
      - kind: e2e
        ref: "e2e/test_alt_passthrough.py::test_CtrlやSuperが重なったAlt印字キーは確定してから修飾キー付きのまま転送する[CtrlAlt/SuperAlt]、test_空のときのCtrlやSuperが重なったAlt印字キーは消費されない[同じ id]"
        status: pass
    human_judgment: false
  - id: D6
    description: "消費した Alt+d の press のあとの release は未消費で、CommitString も ForwardKey も出ない"
    requirement: ALT-03
    verification:
      - kind: e2e
        ref: "e2e/test_alt_passthrough.py::test_消費したAlt印字キーを離したイベントは消費しない"
        status: pass
    human_judgment: false
  - id: D7
    description: "Wayland の実機で孤立した release やキーリピートがアプリの見た目に影響しないこと"
    verification: []
    human_judgment: true
    rationale: "隔離 DBus E2E は fcitx5 の仮想キーボードと Wayland のアプリ側を通らない。実機の見え方は 11-05 の UAT（D-189）で確かめる"

duration: 約 12 min
completed: 2026-10-01
status: complete
---

# Phase 11 Plan 03: Alt+Shift・文字でないキー・Ctrl/Super 重なりの境界 Summary

**`Alt+Shift+キー`（Shift を効かせた文字）と `Alt+非印字キー`（確定してから Alt 付きで転送）、Ctrl / Super が重なった Alt（Alt を外さない）、キーリピート、消費した Alt+キーの release の扱いを、capi テスト6本と隔離 DBus E2E 21ケースで固定した（本体の変更なし）。**

## Performance

- **Duration:** 約 12 min
- **Completed:** 2026-10-01T13:15Z
- **Tasks:** 2
- **Files modified:** 2（新規なし）

## Accomplishments

- capi テスト6本: D-186（`D`・`:`・`3` と `k` のあと `Alt+:`）、範囲（0x1F / 0x20 / 0x7E / 0x7F / 0xA5、preedit ありと空）、D-187（6キーの確定＋転送と空の未消費）、D-188（空の未消費と、確定表示中・候補ウインドウ中・Alt+Enter の確定＋転送）
- E2E 7関数・21ケース、と定数 `SHIFT`・`SUPER`・`REPEAT`・`KEY_TAB`・`KEY_RIGHT`・`KEY_F1`
- 本体（`dispatch_input`、`sekka.cpp`）は 11-01 のまま。ForwardKey の keysym・states（Alt・Ctrl・Super のビット）・isRelease まで assert している

## 固定した21ケースの決定 ID 一覧（`e2e/test_alt_passthrough.py`）

| 決定 ID | テスト（id） | ケース数 |
|---------|--------------|----------|
| D-186 | `test_AltShiftや数字のAlt印字キーはそのままの文字を確定する`（AltShift_D / AltShift_colon / Alt_3） | 3 |
| D-189 項目4（自動版） | `test_Alt印字キーのキーリピートは押すたびに確定する` | 1 |
| D-187（確定してから Alt 付きで転送） | `test_Altと文字でないキーは確定してからAlt付きのまま転送する`（Enter / Esc / BackSpace / Tab / Right / F1） | 6 |
| D-187（空は未消費） | `test_空のときのAltと文字でないキーは消費されない`（同じ6 id） | 6 |
| D-188（確定してから修飾キー付きで転送） | `test_CtrlやSuperが重なったAlt印字キーは確定してから修飾キー付きのまま転送する`（CtrlAlt / SuperAlt） | 2 |
| D-188（空は未消費） | `test_空のときのCtrlやSuperが重なったAlt印字キーは消費されない`（同じ2 id） | 2 |
| release（Claude's Discretion） | `test_消費したAlt印字キーを離したイベントは消費しない` | 1 |

## ゲート結果（3層）

- `cargo test`: lib 408 passed / 0 failed（11-02 の 402 から +6）、bin 19 passed。`cargo fmt --check` 緑
- ctest: `100% tests passed, 0 tests failed out of 76`
- `pytest -v`（e2e 全体）: `188 passed, 1 xfailed in 121.52s`（11-02 の 167 から +21。xfail は Phase 03.1 から strict で残る既存の `test_脱落_Henkaでは変換が上位5件に含まれる`）。`test_alt_passthrough.py` は 30 PASSED（11-01・11-02 の 9 と本プランの 21）、Phase 10 の `test_word_registration.py` は全て PASSED

## 構造の不変条件（`439ec88` との比較）

`handle_selecting_key`・`is_selecting_table_key`・`would_forward_outside_registration`・`handle_registration_key` の本体、C ABI の宣言の集合、`sekka.h`・`sekkaconfig.h`・`sekka.conf.in`・`e2e/conftest.py`・`e2e/dbus_helpers.py`・`e2e/test_word_registration.py`・E2E と libsekka の fixtures は `439ec88` から不変。公開されるソースに `.planning/` のパスは無く、新しい E2E に `Popen`・`dbus-run-session` は無い。

## 結論と申し送り

- **Alt+Shift の keysym:** アドオンが渡す `rawKey().sym()`（11-01）は Shift を効かせた値で、`Alt+Shift+d` は `D`、`Alt+Shift+;` は `:`。正規化前でも正規化後でも Alt+Shift+キーは同じ文字になり、違いが出るのは Alt+英小文字（`d` と `D`）だけ。11-01 の C++ の変更は小文字を保つためのもので、このプランのテストは両者で変わらない
- **範囲の選択:** D-158 と同じ 0x20〜0x7E。Latin-1 の 0xA5（`¥`）などは含めず、preedit があれば確定してから転送、空なら未消費（D-187 の扱い）
- **キーを離したイベント:** 今までどおり未消費（E2E で固定）。Sekka は Phase 1 から release を見ず、消費した press の release は fcitx5 コアが仮想キーボードへ送っている。release 専用の処理は足していない
- **D-187 の代償:** Alt を押したままの Enter は端末では `ESC CR` になる。承知済みの代償で、動きは D-162 から変わらず、E2E の対象外（テストの docstring に書いた）
- **11-04 へ:** E2E の定数 `SHIFT` は 11-04 が使える。登録と Alt 素通しをつなぐ E2E と31ケースの確かめは 11-04（TEST-04）
- **11-05 の UAT で見てほしい点:** (1) Wayland で、消費した Alt+キーの孤立した release がアプリの見た目に影響しないか。(2) Alt を押しっぱなしにしたキーリピートで、文字が押すたびに入るか。ForwardKey の `KeyState::Repeat`（1<<31）付きの press が Sekka に届くことは自動で確かめた（DBus 経由では届く）が、実機のリピートは別

## Task Commits

1. **Task 1: 印字キーの側の境界（D-186・範囲・キーリピート）** - `b0ebed1`（test）
2. **Task 2: Alt を外さない側の境界（D-187・D-188・release）** - `b811d88`（test）

**Plan metadata:** 後続の docs コミット

## Files Created/Modified

- `libsekka/src/capi.rs` - capi テスト6本（D-186、範囲、D-187 の2本、D-188 の2本）
- `e2e/test_alt_passthrough.py` - 定数6つと E2E 7関数（21ケース）

## Decisions Made

上の key-decisions のとおり（本体は変えない、範囲は D-158 と同じ、release は未消費のまま）。

## TDD Gate Compliance

両タスクとも `tdd="true"` だが、挙動は 11-01 の分岐と D-162 の既存挙動で既に実装済みで、plan も「テストの追加だけで挙動は変えない」としている。新しいテストは最初から緑で、実装コミットを分ける対象が無いため、`test(11-03)` の2コミットだけで RED と GREEN の分離は無い（11-02 と同じ扱いの特性化テスト）。フェイルファストの「RED で意図せず GREEN」にあたるが、既存挙動を固定するテストなので plan 通り。破られたときに落ちることは、期待値（確定の文字列・転送数・ForwardKey の states）が 11-01 の分岐と D-162 の意味そのものであることで担保している。

## Deviations from Plan

None - plan executed exactly as written。

## Issues Encountered

None

## User Setup Required

None - no external service configuration required.

## Known Stubs

None。

## Threat Flags

None（新しいネットワーク・認証・ファイルアクセスの面は無い。テストの追加のみ）。

## Next Phase Readiness

11-04（登録と Alt 素通しをつなぐ E2E と31ケースの確かめ、TEST-04）が、このファイルの `ALT`・`SHIFT`・`SUPER`・`_コミット列`・`_転送列`・`_テキスト` の上にそのまま広げられる。

## Self-Check: PASSED

- 変更した2ファイル（`libsekka/src/capi.rs`、`e2e/test_alt_passthrough.py`）が存在し、コミット `b0ebed1`・`b811d88` に含まれる
- plan の `<automated>` 検証（名指しの capi テスト、3層ゲートと21ケースのノード ID、`439ec88` との構造比較）を全て実行し緑

---
*Phase: 11-alt*
*Completed: 2026-10-01*
