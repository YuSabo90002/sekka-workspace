---
phase: 11-alt
plan: 02
subsystem: input-handling
tags: [fcitx5, libsekka, capi, alt-passthrough, e2e, learning, d185]

requires:
  - phase: 11-alt
    provides: "11-01 の Alt 分岐（dispatch_input）と commit_alt_passthrough_char、E2E の ALT / _コミット列 / _転送列"
provides:
  - "D-185 表の2〜4行目（ローマ字入力中・確定表示中・候補ウインドウ中）と候補ウインドウ中の D-09 の表のキーを、capi・隔離 DBus E2E で固定"
  - "Alt 経路で確定した候補の D-12 学習を context テストと E2E で固定"
  - "is_printable_ascii / dispatch_input / route_key のドキュメントコメントを D-185〜D-188 に合わせた（古い説明は残した）"
affects: [11-03, 11-04, 11-05]

actuals:
  tokens: 4500
  tasks: 1
  commits: 1
plan_head_before: 942017e2128a1951e357ad5c5fbe33406f0c3516

tech-stack:
  added: []
  patterns:
    - "候補ウインドウ中の Alt+キーは handle_selecting_key の false → route_key の ctx.confirm() → dispatch_input の Alt 分岐、という既存の経路で届く（表は変えない）"
    - "学習は flush_last_commit だけを通る。Alt 分岐は文字を足すだけ"

key-files:
  created: []
  modified:
    - libsekka/src/capi.rs
    - libsekka/src/context.rs
    - e2e/test_alt_passthrough.py

key-decisions:
  - "挙動は 11-01 の分岐のまま変えない。このプランはテストとコメントだけを足す（本体の変更なし）"
  - "候補ウインドウ中の D-09 の表のキー（Space・n・q・j）も Alt が付けば表に当たらないことを、capi（5キー）と E2E（5ケース）の両方で固定"

patterns-established:
  - "E2E の補助 `_テキスト(segments)`: a(si) のテキスト部分を連結する（test_word_registration.py と同形、ファイルごとに持つ）"

requirements-completed: [ALT-01, ALT-02]

coverage:
  - id: D1
    description: "ローマ字入力中の Alt+d は『Kanjd』を1回で確定し、ForwardKey なし、preedit は空（D-185 表の2行目）"
    requirement: ALT-02
    verification:
      - kind: e2e
        ref: "e2e/test_alt_passthrough.py::test_ローマ字入力中のAlt印字キーはローマ字に連結して1回で確定する"
        status: pass
    human_judgment: false
  - id: D2
    description: "確定表示中の Alt+d は『日本語d』を1回で確定し転送しない（D-185 表の3行目）"
    requirement: ALT-02
    verification:
      - kind: unit
        ref: "libsekka capi::tests::an_alt_printable_key_in_the_commit_display_state_is_appended_to_the_word"
        status: pass
      - kind: e2e
        ref: "e2e/test_alt_passthrough.py::test_確定表示中のAlt印字キーは確定語に連結して1回で確定する"
        status: pass
    human_judgment: false
  - id: D3
    description: "候補ウインドウ中の Alt+d / Space / n / q / j は、選んでいる候補にその文字を足して1回で確定し、転送せず、窓を閉じる（D-185 表の4行目、D-09 の表のキー）"
    requirement: ALT-01
    verification:
      - kind: unit
        ref: "libsekka capi::tests::alt_printable_keys_in_selection_mode_confirm_the_selected_candidate_and_are_appended"
        status: pass
      - kind: e2e
        ref: "e2e/test_alt_passthrough.py::test_候補ウインドウ中のAlt印字キーは選んでいる候補に連結して1回で確定する[d/space/n/q/j]"
        status: pass
    human_judgment: false
  - id: D4
    description: "Alt 経路で確定した候補は D-12 のとおり学習される（幹事d のあと Kanji の第1候補が幹事）"
    requirement: ALT-02
    verification:
      - kind: unit
        ref: "libsekka context::tests::commit_alt_passthrough_char_keeps_d12_learning_for_the_flushed_candidate"
        status: pass
      - kind: e2e
        ref: "e2e/test_alt_passthrough.py::test_Alt印字キーで確定した候補は学習される"
        status: pass
    human_judgment: false
  - id: D5
    description: "is_printable_ascii / dispatch_input / route_key のコメントが D-185〜D-188 を説明している（古い説明は残している）"
    verification: []
    human_judgment: true
    rationale: "コメントの説明が読んで足りているかは機械では判定できない。plan の verify は D-185 / D-186 / D-188 の語の有無だけを grep している"

duration: 約 8 min
completed: 2026-10-01
status: complete
---

# Phase 11 Plan 02: preedit に内容が残る状態の Alt 素通し Summary

**ローマ字入力中・確定表示中・候補ウインドウ中（D-09 の表のキー Space/n/q/j を含む）の `Alt+印字キー` が、残っていた内容に Alt を外した文字を足して1回で確定し転送しないこと、確定した候補の学習が残ることを、capi・context・隔離 DBus E2E で固定し、コメントを D-185〜D-188 に合わせた。**

## Performance

- **Duration:** 約 8 min
- **Completed:** 2026-10-01T13:10Z
- **Tasks:** 1
- **Files modified:** 3（新規なし）

## Accomplishments

- capi テスト2本: 確定表示中（かd、2回目の poll は NULL、forward 0、preedit 空、続く trigger は 0）と、候補ウインドウ中の5キー（d / Space / n / q / j が「カ」＋その文字、forward 0、候補 0 件）
- context テスト1本: `flush_last_commit` → `commit_alt_passthrough_char('d')` が「幹事d」で、続く `Kanji` の第1候補が幹事（学習が残る）
- E2E 4関数（9 ノード ID のうち 8 ケースが新規）: ローマ字入力中（`Kanjd`）、確定表示中（`日本語d`）、候補ウインドウ中（候補＋d / 空白 / n / q / j）、学習（`幹事d`、続く `Kanji C-j` の preedit が `幹事`）。全ケースで ForwardKey なし
- `is_printable_ascii` に D-185、`dispatch_input` のドキュメントに D-185 / D-186 / D-187 / D-188、「Anything else」のコメントに Phase 11 以降の到達条件、`route_key` の「Other key (D-09)」に D-185 を書き足した（古い D-158 / D-162 / D-09 の説明は消していない）

## 候補ウインドウ中の経路と学習の確かめ方

- 経路（`handle_selecting_key` の false → `route_key` の `ctx.confirm()` → `dispatch_input` の D-12 flush → 11-01 の Alt 分岐）を、capi では5キー、E2E では隔離 fcitx5 経由の5ケースで確かめた。`handle_selecting_key` は変えていない（`439ec88` と本体が一致することを verify で確認）。Space・n・q・j も Alt が付けば表に当たらず、「候補＋その文字」になる
- 学習は2層で確かめた。context では UserDict を載せた context で `flush_last_commit` → Alt 分岐の順に呼び、再変換の第1候補が幹事になることを assert。E2E では `learning_dict_db`（かんじ → 漢字 / 幹事）で `Kanji C-j C-j C-n`（候補が幹事であることを先に assert）→ `Alt+d` → `幹事d` の確定のあと、`Kanji C-j` の UpdateFormattedPreedit の最後の preedit が `幹事` になることを assert

## 申し送り

- 補助 `_テキスト(segments)`: `"".join(text for text, _flag in segments)`。`a(si)` のテキスト部分の連結で、`e2e/test_word_registration.py` と同形（import せず、このファイルに置いた）
- import に足したもの: `CONTROL`・`candidates_from_client_side_ui`・`drain_until`・`send_text`
- 11-01 の補助 `_コミット列`・`_転送列` と定数 `ALT` はそのまま使った。`dbus_helpers.py`・`conftest.py` は無改変

## ゲート結果（3層）

- `cargo test`: lib 402 passed / 0 failed（11-01 の 399 から +3）、bin 19 passed。`cargo fmt --check` 緑
- ctest: `100% tests passed, 0 tests failed out of 76`
- `pytest -v`（e2e）: `167 passed, 1 xfailed in 116.78s`（11-01 の 159 から +8。xfail は Phase 03.1 から strict で残る既存の `test_脱落_Henkaでは変換が上位5件に含まれる`）。Phase 10 の `test_word_registration.py` は全て PASSED

## Task Commits

1. **Task 1: D-185 表の2〜4行目と D-12 学習をテストで固定し、コメントを合わせる** - `34b6a24`（test）

**Plan metadata:** 後続の docs コミット

## TDD Gate Compliance

このタスクは `tdd="true"` だが、11-01 のトレーサーで挙動（Alt の分岐）が既に実装済みの expansion slice で、plan も「挙動は 11-01 の分岐のまま変えない」としている。新しいテストは最初から緑で、実装コミットを分ける対象が無い。そのため `test(11-02)` の1コミットだけで、RED と GREEN の分離は無い（フェイルファストの「RED で意図せず GREEN」にあたるが、既存挙動の特性化テストなので plan 通り）。既存挙動を壊した場合に落ちることは、capi の期待値（「カd」「かd」の1回確定、forward 0）が 11-01 の分岐の意味そのものであることで担保している。

## Deviations from Plan

None - plan executed exactly as written。

## Issues Encountered

None

## User Setup Required

None - no external service configuration required.

## Known Stubs

None。

## Threat Flags

None（新しいネットワーク・認証・ファイルアクセスの面は無い。テストとコメントの追加のみ）。

## Next Phase Readiness

11-03（D-186 / D-187 / D-188 とキーリピート・キーを離したイベント）が、このファイルの `ALT` / `_コミット列` / `_転送列` / `_テキスト` の上にそのまま広げられる。

## Self-Check: PASSED

- 変更したファイル 3つ（`libsekka/src/capi.rs`、`libsekka/src/context.rs`、`e2e/test_alt_passthrough.py`）が存在し、コミット `34b6a24` に含まれる
- plan の3つの `<automated>` 検証（名指しのテスト、3層ゲート、構造の不変条件）の内容を全て実行し緑
