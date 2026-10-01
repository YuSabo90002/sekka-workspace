---
phase: 11-alt
plan: 01
subsystem: input-handling
tags: [fcitx5, libsekka, capi, alt-passthrough, e2e, keysym-normalization]

requires:
  - phase: 10
    provides: 登録中のキー処理（handle_registration_key / would_forward_outside_registration）と隔離 DBus E2E の基盤
provides:
  - "Alt だけが付いた印字キー（0x20-0x7E）を、Alt を外した文字としてテキストで確定する経路（fcitx5 アドオン→libsekka→C ABI→隔離 DBus E2E）"
  - "SekkaContext::commit_alt_passthrough_char（空でも1文字を確定）"
  - "e2e/test_alt_passthrough.py（定数 ALT、補助 _コミット列・_転送列）と赤の証拠"
affects: [11-02, 11-03, 11-04, 11-05]

actuals:
  tokens: 28000
  tasks: 1
  commits: 1

tech-stack:
  added: []
  patterns:
    - "Alt だけのキーは正規化前の keysym（rawKey().sym()）を libsekka へ渡し、判定は libsekka に置く"
    - "転送のフラグを立てずに確定する分岐（D-155 型の二重出力を避ける）"

key-files:
  created:
    - e2e/test_alt_passthrough.py
    - .planning/phases/11-alt/red-evidence/11-01-task1-e2e-red.txt
  modified:
    - fcitx5-sekka/src/sekka.cpp
    - libsekka/src/capi.rs
    - libsekka/src/context.rs
    - fcitx5-sekka/test/basic_test.cpp

key-decisions:
  - "C++ 側を変える: KeyEvent::key() は rawKey().normalize() で、Shift 以外の修飾キーが付いた英小文字を大文字に畳むので、Alt だけのキーでは event.rawKey().sym() を渡す（研究は C++ 無改修としていたが覆った）"
  - "印字キーの範囲は D-158 と同じ 0x20〜0x7E。判定は libsekka、どの keysym を渡すかの選択だけ C++"
  - "commit_alt_passthrough_char は戻り値を持たない（必ず確定するので、呼ぶ側が 1 を返す）"
  - "Alt の定数 ALT は E2E ファイル内に置き、共通ヘルパー dbus_helpers.py は変えない"

patterns-established:
  - "alt_only（Alt あり・Ctrl なし・Super なし）の判定を other と分けて持つ。other は Alt と Super をまとめるので D-188 とぶつかる"

requirements-completed: [ALT-01, ALT-02]

duration: 約 10 min
completed: 2026-10-01
plan_head_before: c81d68b252be8214bc1d86cef01a9350b595a87f
status: complete
---

# Phase 11 Plan 01: Alt 素通しのトレーサー Summary

**`Alt+印字キー` を、Alt を外した文字として1回の CommitString で確定する経路（空のときも消費、転送なし）を、fcitx5 アドオンの keysym の選び方・libsekka の `dispatch_input` の新分岐・隔離 DBus E2E まで通した。**

## Performance

- **Duration:** 約 10 min
- **Completed:** 2026-10-01T13:05Z
- **Tasks:** 1（トレーサー）
- **Files modified:** 6（新規 2、変更 4）

## Accomplishments

- 空のとき `Alt+d` を送ると、小文字の `d` だけが1回確定し、ForwardKey は出ない（D-185 表の1行目）
- ローマ字入力中（`Kanj` + `Alt+d` → `Kanjd`）と候補ウインドウ中（か + `Alt+n` → `かn`）は、libsekka の capi テストで1回の確定・転送なしを固定（D-185 表の2・4行目）。E2E は 11-02
- Ctrl・Super・Ctrl+Alt・Super+Alt の付いた印字キーは今までどおり確定してから転送（D-188）
- `handle_selecting_key` / `is_selecting_table_key` / `would_forward_outside_registration` / `handle_registration_key` の本体、`commit_with_trailing_char`、`sekka.h`、C ABI の宣言の集合は `439ec88` から不変

## 赤の証拠の要点

`.planning/phases/11-alt/red-evidence/11-01-task1-e2e-red.txt`

- **run 1（変更前、HEAD c81d68b）:** `process_key(..., state=ALT)` が handled=False（未消費）で FAILED。Alt 付きのままアプリへ届く状態
- **run 2（libsekka だけ変えた段階、sekka.cpp 未変更）:** 消費はされるが、実測の確定が `[('D',)]`（大文字）で FAILED。fcitx5 の `Key::normalize` が Alt+d を Alt+D に畳み、アドオンがその keysym を渡していたため
- **run 3（緑）:** C++ を直した後、トレーサーの E2E が PASSED

## 研究の結論との差分

- **C++ を変えた。** 研究・パターンマップは「sekka.cpp は無改修」だったが、run 2 が実測で覆した。`SekkaState::keyEvent` は修飾キーの変換の直後に、Alt あり・Ctrl なし・Super なしのときだけ `keysym = event.rawKey().sym()` にする。トリガーキー判定、`sekka_context_process_key_event(ctx_, keysym, modifiers, 0)` の呼び方、転送 `ic_.forwardKey(event.rawKey(), false)` は不変
- **期待値が変わる既存テストは4本**（研究は1本）。capi 3本と ctest 1本
- **`commit_alt_passthrough_char` は戻り値を持たない**（研究のスケッチは常に true を返す bool）
- **Alt の定数は E2E ファイル内**（`dbus_helpers.py` は不変）

## 置き換えたテスト（旧名 → 新名）

| 層 | 旧名 | 新名 |
|----|------|------|
| capi | `a_printable_symbol_with_ctrl_alt_or_super_commits_and_forwards` | `a_printable_symbol_with_ctrl_or_super_commits_and_forwards_even_with_alt` / `a_printable_symbol_with_alt_alone_is_appended_without_alt_and_not_forwarded` |
| capi | `alt_or_super_keys_are_non_character_keys` | `super_keys_are_non_character_keys` / `an_alt_letter_during_input_is_appended_without_alt_and_not_forwarded` |
| capi | `an_alt_key_in_selection_mode_is_an_other_key` | `an_alt_key_in_selection_mode_confirms_and_is_appended_without_alt` |
| ctest | `SekkaOperationTest.AltKeyIsNonCharKey` | `SekkaOperationTest.AltPrintableKeyIsCommittedWithoutAlt` / `SekkaOperationTest.CtrlAltKeyIsNonCharKey` |

新規: capi `an_alt_printable_key_with_nothing_to_commit_is_consumed_and_committed_alone`、context `commit_alt_passthrough_char_commits_even_with_nothing_else_to_commit`、E2E `test_空のときのAlt印字キーはAltを外した文字を確定し転送しない`。

## ゲート結果（3層）

- `cargo test`: lib 399 passed / 0 failed（ほか bin 19 passed）。`cargo fmt --check` 緑
- ctest: `100% tests passed, 0 tests failed out of 76`（`AltPrintableKeyIsCommittedWithoutAlt`・`CtrlAltKeyIsNonCharKey` とも Passed）
- `pytest e2e`: `159 passed, 1 xfailed in 114.52s`（xfail は Phase 03.1 から strict で残る既存の `test_脱落_Henkaでは変換が上位5件に含まれる`）。トレーサーと Phase 10 の `test_登録中にアプリへ送られるはずのキーは何もしない` は PASSED

## Task Commits

1. **Task 1: 空の状態の Alt+d → d を確定し転送しない経路（トレーサー）** - `e2752c9`（feat）

**Plan metadata:** 後続の docs コミット

## Decisions Made

上の key-decisions のとおり（C++ で正規化前の keysym を渡す、範囲は D-158 と同じ、戻り値なし、定数は E2E 内）。

## 11-02 以降へ

`e2e/test_alt_passthrough.py` の形:

- import: `import pytest` と `from dbus_helpers import KEYSYM, drain_all, process_key`（11-02 以降が必要なものを足す）
- 定数: `ALT = 1 << 3`
- 補助: `_コミット列(step)`（CommitString のボディ列）、`_転送列(step)`（ForwardKey のボディ列、無ければ `[]`）
- 手順の型: `process_key(conn, addr, KEYSYM["d"], state=ALT)` は小文字の keyval で送る → `drain_all(conn, queue, settle=0.1)` → `_コミット列` と `_転送列` を assert

## Deviations from Plan

None - plan executed exactly as written。ただし「研究との差分」に挙げた点（C++ の変更、4本の置き換え）は、計画が先に織り込んでいたものを実測の run 2 で確かめたもので、計画外の作業ではない。

## Issues Encountered

None

## User Setup Required

None - no external service configuration required.

## Known Stubs

None。

## Threat Flags

None（新しいネットワーク・認証・ファイルアクセスの面は無い。ログ出力も増やしていない）。

## Next Phase Readiness

11-02（ローマ字入力中・確定表示中・候補ウインドウ中の E2E と D-12 の学習）が、このトレーサーの上にそのまま広げられる。

## Self-Check: PASSED

- 作成物: `e2e/test_alt_passthrough.py`、`.planning/phases/11-alt/red-evidence/11-01-task1-e2e-red.txt` が存在
- コミット `e2752c9` が存在
- 計画の3つの `<automated>` 検証（libsekka の名指しテスト、3層ゲート、構造の不変条件）が全て緑

---
*Phase: 11-alt*
*Completed: 2026-10-01*
