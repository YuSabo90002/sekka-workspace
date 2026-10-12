---
phase: 16-realtime-guide
plan: 02
subsystem: libsekka-capi / fcitx5-addon-tests
tags: [rust, ffi, fcitx5, auxUp, realtime-guide, ctest, e2e, ctrl-g, mutation-check]

requires:
  - phase: 16-realtime-guide
    provides: "16-01 の guide_deadline・extend_guide_at・guide_remaining_at・guide_text_at・sekka_context_get_guide・guideAuxUpText・E2E 6本"
  - phase: 10-word-registration
    provides: "登録中の Ctrl-G（D-174）と登録中の auxUp `登録 `（Ctrl-G の既存の挙動の対象）"
provides:
  - "Ctrl-G は状態を問わずガイドの窓を閉じる（確定・転送・取消は従来どおり。GUIDE-03 / D-231）"
  - "フォーカス喪失・IM 切替・明示リセット（SekkaContext::reset）で窓が閉じ、finalize_for_reset だけでは閉じない"
  - "C ABI sekka_context_guide_remaining_ms（切り上げのミリ秒、窓の外は 0、NULL は 0）"
  - "sekka.h の inline 関数 guideTimerDelayUsec（uint64_t で 1000 倍、0 以下は 0。16-03 の syncGuideTimer() が呼ぶ）"
  - "統合テスト14本（libsekka/tests/realtime_guide.rs）、ctest SekkaGuideTest 9本、E2E 7本（合計13本）"
affects: [16-03, 16-04]

actuals:
  tokens: 10200
  tasks: 2
  commits: 2

tech-stack:
  added: []
  patterns:
    - "窓の閉じ方はフック2か所だけ（process_key_event の入口の Ctrl-G と reset() の末尾）。dispatch_input などの既存の分岐には足さない"
    - "窓の延長は『50ms 待った後の直前の残り時間』と『トリガー直後の残り時間』の比較で見る（残り時間は切り上げのミリ秒なので、トリガー直後同士は等しい）"
    - "C++ の表示のうちインスタンスに依存しない部分を sekka.h の inline 関数に出して ctest が直接呼ぶ（D-233）"

key-files:
  created:
    - libsekka/tests/realtime_guide.rs
    - fcitx5-sekka/test/guide_test.cpp
  modified:
    - libsekka/src/context.rs
    - libsekka/src/capi.rs
    - fcitx5-sekka/src/sekka.h
    - fcitx5-sekka/test/CMakeLists.txt
    - e2e/test_realtime_guide.py

key-decisions:
  - "Ctrl-G の判定は Ctrl あり・Alt と Super なし（既存の取消 handle_selecting_key・handle_registration_key と同じ条件）。Ctrl+Alt+G・Ctrl+Super+G は窓を閉じない（研究 A2、ユーザー未確認）"
  - "窓を閉じる経路は Ctrl-G と reset() の2つだけ。Esc・q・finalize_for_reset は閉じない"
  - "sekka_context_guide_remaining_ms は c_int::MAX - 1 で頭打ちにしてから 1 を足す（研究のスケッチは頭打ちのとき足し算が溢れる）"
  - "ctest の範囲は C ABI の契約と C++ の表示関数（guideAuxUpText・guideTimerDelayUsec）まで。setAuxUp・event loop のタイマー・IC の寿命は E2E に任せる"

patterns-established:
  - "止めるテストは『止める前に赤を確かめる』: フックを入れる前にスタブ（stop_guide・guide_remaining_ms）だけでコンパイルを通し、赤の本数が計画どおりであることを見てからフックを入れる"
  - "変異（トリガーの延長の位置、reset() の期限消去）で赤になることを確かめてから戻し、戻した後の全緑を再確認する"

requirements-completed: [GUIDE-02, GUIDE-03, TEST-08]

coverage:
  - id: D1
    description: "Ctrl-G はバッファあり・選び直し中・単語登録中・何も無いのどの状態でもガイドを止め、Ctrl-G 自体の確定・転送・取消は従来どおり（D-231 / D-03 / D-09 / D-174）"
    requirement: "GUIDE-03"
    verification:
      - kind: integration
        ref: "libsekka/tests/realtime_guide.rs#ctrl_g_with_romaji_keeps_commit_and_forward_and_closes_the_window"
        status: pass
      - kind: integration
        ref: "libsekka/tests/realtime_guide.rs#ctrl_g_while_reselecting_cancels_and_closes_the_window"
        status: pass
      - kind: integration
        ref: "libsekka/tests/realtime_guide.rs#ctrl_g_while_registering_cancels_the_step_and_closes_the_window"
        status: pass
      - kind: integration
        ref: "libsekka/tests/realtime_guide.rs#ctrl_g_with_nothing_passes_through_and_closes_the_window"
        status: pass
      - kind: e2e
        ref: "e2e/test_realtime_guide.py#test_バッファがあるときのCtrlGは確定と転送を変えずにガイドを止める"
        status: pass
      - kind: e2e
        ref: "e2e/test_realtime_guide.py#test_選び直し中のCtrlGは取り消してガイドを止める"
        status: pass
      - kind: e2e
        ref: "e2e/test_realtime_guide.py#test_単語登録中のCtrlGは段を取り消してガイドを止める"
        status: pass
      - kind: e2e
        ref: "e2e/test_realtime_guide.py#test_何も無いときのCtrlJとCtrlGは素通しのまま窓を開けて閉じる"
        status: pass
    human_judgment: false
  - id: D2
    description: "フォーカス喪失・IM 切替・明示リセットで窓が閉じ、finalize_for_reset だけでは閉じない。フォーカス喪失では何も確定しない（D-231 / D-14 / D-15）"
    requirement: "GUIDE-03"
    verification:
      - kind: unit
        ref: "libsekka/src/context.rs#context::tests::guide_window_is_closed_by_reset"
        status: pass
      - kind: integration
        ref: "libsekka/tests/realtime_guide.rs#reset_closes_the_window_and_finalize_for_reset_alone_does_not"
        status: pass
      - kind: e2e
        ref: "e2e/test_realtime_guide.py#test_フォーカス喪失でガイドが止まる"
        status: pass
      - kind: e2e
        ref: "e2e/test_realtime_guide.py#test_明示リセットでガイドが止まる"
        status: pass
    human_judgment: false
  - id: D3
    description: "選び直しを取り消す Esc・q では窓が閉じない（止めるキーは Ctrl-G の1つ）（D-231）"
    requirement: "GUIDE-03"
    verification:
      - kind: integration
        ref: "libsekka/tests/realtime_guide.rs#escape_and_q_while_reselecting_keep_the_window_open"
        status: pass
      - kind: e2e
        ref: "e2e/test_realtime_guide.py#test_選び直しのCtrlJで窓が開きEscとqでは止まらない"
        status: pass
    human_judgment: false
  - id: D4
    description: "トリガーの5つの場面（素通し・変換・選び直し・保留の / だけ・登録の内側）がどれも窓を30秒に戻す（D-230）"
    requirement: "GUIDE-02"
    verification:
      - kind: integration
        ref: "libsekka/tests/realtime_guide.rs#a_trigger_that_passes_through_still_opens_the_window"
        status: pass
      - kind: integration
        ref: "libsekka/tests/realtime_guide.rs#a_converting_trigger_extends_the_window"
        status: pass
      - kind: integration
        ref: "libsekka/tests/realtime_guide.rs#a_reselecting_trigger_extends_the_window"
        status: pass
      - kind: integration
        ref: "libsekka/tests/realtime_guide.rs#a_trigger_on_a_lone_held_slash_extends_the_window"
        status: pass
      - kind: integration
        ref: "libsekka/tests/realtime_guide.rs#a_trigger_inside_word_registration_extends_the_window"
        status: pass
    human_judgment: false
  - id: D5
    description: "C ABI の残り時間: トリガー前は 0・空文字列、切り上げのミリ秒、窓の外は 0、NULL 安全。手書きの sekka.h を通した ctest が契約を固定する（GUIDE-02 / D-233）"
    requirement: "GUIDE-02"
    verification:
      - kind: integration
        ref: "libsekka/tests/realtime_guide.rs#guide_is_empty_with_no_time_left_before_the_first_trigger"
        status: pass
      - kind: integration
        ref: "libsekka/tests/realtime_guide.rs#guide_functions_are_null_safe"
        status: pass
      - kind: integration
        ref: "libsekka/tests/realtime_guide.rs#guide_through_the_c_abi_is_the_bracketed_first_candidate"
        status: pass
      - kind: other
        ref: "ctest --test-dir fcitx5-sekka/build -R SekkaGuide（C ABI の契約5本）"
        status: pass
    human_judgment: false
  - id: D6
    description: "SekkaState が呼ぶ C++ のガイド表示の関数（guideAuxUpText・guideTimerDelayUsec）を ctest が直接呼んで固定する（D-233）"
    requirement: "TEST-08"
    verification:
      - kind: other
        ref: "ctest --test-dir fcitx5-sekka/build -R SekkaGuide（C++ の表示関数4本: AuxUpText* 3本・TimerDelayIsZeroWhenClosedAndMicrosecondsWhenOpen）"
        status: pass
    human_judgment: false
  - id: D7
    description: "Ctrl+Alt+G・Ctrl+Super+G を窓を閉じる対象にしなかった判断（研究 A2、要件の文面 \"Ctrl-G\" の解釈）"
    verification: []
    human_judgment: true
    rationale: "ユーザー未確認の解釈。既存の取消と同じ修飾キーの条件にそろえたが、要件の範囲かどうかは人が決める。VERIFICATION の確認事項に申し送る"

duration: 7min
completed: 2026-10-11
status: complete
plan_head_before: eb245addf3e4a6b742fb15e7f79bdd442ecc50c5
commits: 2
---

# Phase 16 Plan 02: ガイドを止める（Ctrl-G・リセット）と C ABI の残り時間 Summary

**Ctrl-G は状態を問わず、フォーカス喪失・IM 切替・明示リセットも、リアルタイムガイドの窓を閉じて次の Ctrl-J まで出さない。Ctrl-G の確定・転送・取消は変えず、Esc・`q` では止めない。窓の残り時間は切り上げのミリ秒で C ABI に出し、ctest と隔離 fcitx5 の E2E で固定した。**

## Performance

- **Duration:** 約7分
- **Started:** 2026-10-11T15:15:49Z
- **Completed:** 2026-10-11T15:22:36Z（タスク完了時。SUMMARY の作成は含まない）
- **Tasks:** 2（どちらも auto。Task 1 は tdd="true"）
- **Files modified:** 7（新規2、変更5）

## Accomplishments

- `process_key_event` の入口（修飾キー単独の早期 return の後・登録中の分岐の前）で Ctrl-G（Alt/Super なし）に `stop_guide()` を呼ぶ。return しないので、Ctrl-G の確定・転送（D-03）、選び直しの取消（D-09）、登録の段の取消（D-174）、何も無いときの素通しは従来どおり。`capi.rs` の差分は追加のみ（`d3f9844` から削除行 0）。
- `SekkaContext::reset()` の末尾に `guide_deadline = None;` の1行。`sekka_context_reset`（フォーカス喪失・IM 切替・明示リセット・設定保存後の辞書再読み込み）の後は残り時間が 0。`finalize_for_reset` だけでは閉じない（`SekkaState::reset` が必ず後ろで `sekka_context_reset` を呼ぶ）。`sekka.cpp` は変えていない。
- C ABI `sekka_context_guide_remaining_ms`（切り上げ、`c_int::MAX - 1` で頭打ちしてから 1 を足す、窓の外と NULL は 0）。
- `sekka.h` に inline 関数 `guideTimerDelayUsec`（`uint64_t` で 1000 倍、0 以下は 0）を足した。16-03 の `syncGuideTimer()` はこれを呼ぶ。
- 統合テスト14本（D-230 の5場面、D-231 の Ctrl-G 4状態・Esc/q・リセット、NULL 安全、C ABI 経由の `[…]` の形）、単体テスト2本、ctest 9本、E2E 7本。

## 申し送り（plan の `<output>` の項目）

### Task 1 の赤（フックを入れる前）

- スタブ（`stop_guide`・`sekka_context_guide_remaining_ms`）だけでコンパイルを通した状態で `cargo test --test realtime_guide`: `test result: FAILED. 9 passed; 5 failed`。FAILED は `ctrl_g_with_romaji_keeps_commit_and_forward_and_closes_the_window`・`ctrl_g_while_reselecting_cancels_and_closes_the_window`・`ctrl_g_while_registering_cancels_the_step_and_closes_the_window`・`ctrl_g_with_nothing_passes_through_and_closes_the_window`・`reset_closes_the_window_and_finalize_for_reset_alone_does_not` の5本だけ（例: `left: 30000, right: 0`）。`cargo test --lib guide`: `10 passed; 1 failed`、FAILED は `context::tests::guide_window_is_closed_by_reset` だけ。計画どおり6本だけが赤で、D-230 の5本・`escape_and_q_…`・NULL 安全・C ABI の形は最初から緑（意図の固定）。
- フックを入れた後は `cargo test` が全緑（lib 452 passed・1 ignored、bin 21、`realtime_guide` 14、`romaji_debt` 3、`slash_separator` 18、doc-test 0）。`cargo fmt --check`・`cargo clippy --all-targets -- -D warnings` も緑。

### 変異（コミットしていない）

- 変異 (a): `sekka_context_trigger` の `ctx.ctx.extend_guide();` を登録中の分岐（`return 1;` の `}`）の後ろへ動かすと、`cargo test --test realtime_guide` が `13 passed; 1 failed`、FAILED は `a_trigger_inside_word_registration_extends_the_window`。元のファイルに戻すと全緑。
- 変異 (c): `reset()` の `self.guide_deadline = None;`（コメントは残した）を消すと、`13 passed; 1 failed`、FAILED は `reset_closes_the_window_and_finalize_for_reset_alone_does_not`。戻した後、`cargo fmt --check`・`clippy`・`cargo test` が全緑（上の件数）。

### ビルドと3層ゲートの件数

- `cargo test`: 上のとおり。
- `ctest`: `100% tests passed, 0 tests failed out of 85`（基線76＋`SekkaGuideTest` 9本）。`ctest -R SekkaGuide` は `out of 9`。うち C++ のガイド表示の関数を直接呼ぶ4本は `AuxUpTextIsEmptyForNullAndBeforeTheFirstTrigger`・`AuxUpTextIsTheGuideAsOnePlainSegment`・`AuxUpTextIsEmptyWhereverTheGuideIsHiddenOrStopped`・`TimerDelayIsZeroWhenClosedAndMicrosecondsWhenOpen`。C ABI の契約5本は `NewFunctionsAreNullSafe`・`GuideIsOffBeforeTheFirstTrigger`・`GuideIsBracketedAfterTheTrigger`・`RemainingTimeIsWithinThirtySecondsAfterTheTrigger`・`CtrlGAndResetCloseTheWindow`。9本とも最初のビルドで緑（ヘッダとの食い違いが無いことの固定。赤は『宣言が無い』ビルドエラーになるので別に取っていない）。
- `pytest`: `================== 227 passed, 1 xfailed in 150.00s (0:02:30) ==================`（16-01 の後の 220 passed＋このプランの E2E 7本）。`test_realtime_guide.py` は単独で `13 passed in 12.93s`。

### D-233 の ctest の範囲（意図した区切り）

- ctest が直接固定する C++ の関数: `fcitx::guideAuxUpText`（16-01。`updatePreedit()` の auxUp の文字。NULL・トリガー前・隠す場面・止めた後は空の `Text`、窓の中の `Ka` は `size()` 1・`stringAt(0)`＝`toString()`＝`[か]`・装飾なし）と `fcitx::guideTimerDelayUsec`（このプラン。0 以下は 0、1 で 1000、30001 で 30001000、`INT_MAX` で溢れず、実際の文脈ではトリガー前 0・直後 29000000 より大きく 30001000 以下・Ctrl-G の後 0）。
- ctest に入らない配線: 入力パネルへの `setAuxUp` の呼び出し、event loop の1回きりのタイマーとそのコールバック、IC の寿命。
- 理由: この3つは fcitx の `Instance` が要り、`sekka.cpp` は `candidate_list_test.cpp`・`registration_test.cpp` と同じ事情で `sekka_test` にリンクしない。この区切りと理由は `guide_test.cpp` の先頭のコメントにも書いた。
- 代わりに固定する E2E: auxUp の中身は `e2e/test_realtime_guide.py` の13本（このプランの7本を含む）。30秒の時点の打鍵なしの消去は 16-03 の31秒の1本。

### 研究 A2（VERIFICATION の確認事項）

- Ctrl-G の判定は『Ctrl あり・Alt と Super なし』（既存の `handle_selecting_key`・`handle_registration_key` の取消と同じ条件）。Ctrl+Alt+G・Ctrl+Super+G は窓を閉じない（既存でも取消にならず『その他のキー』として転送される）。要件の文面（"Ctrl-G"）の範囲内と判断したが、**ユーザーには確かめていない**ので、VERIFICATION で確認してほしい。テストでは固定していない（決めた後に足す）。

### 研究 Pitfall 4 の受け入れ

- 設定の保存による辞書の再読み込み（`sekka_context_set_dictionaries` → `reset()`）でも窓は閉じる。明示リセットと同じ扱いで、`reset()` の1行がカバーする。専用のテストは足していない（`reset()` の単体テスト＋統合テストが同じ経路）。

### 16-03 への申し送り

- このプランの最後のコミット（SUMMARY を足すコミット）が 16-03 の変更範囲の基準になる。コード側の最後のコミットは `33bb673`、`plan_head_before` は `eb245ad`。
- C++ のタイマーが読むのは `sekka_context_guide_remaining_ms` だけ。µs への換算は `fcitx::guideTimerDelayUsec` を呼ぶこと（自前で掛け算しない）。30秒の定数を C++ に書かないこと。
- `sekka.cpp` はこのプランで変えていない（16-01 の後と同一）。

### STATE の `completed_phases`

- コードのタスク（Task 1・2）の間は `completed_phases: 2` のまま（確認済み）。閉じ作業の `state.advance-plan` が `completed_phases: 7`・`percent: 71`（`state.update-progress` も 71 を返した。`completed_plans` は 5/7 で正しい）を書いたので、`completed_phases: 2`・`percent: 67`（= min(round(100*5/7)=71, round(100*2/3)=67)）に手で直した。本文の `Progress:` 行も `67%`、`.planning/state.json` の `reason` も 67% に直した。`state.add-decision`・`state.record-metric`・`state.record-session` の後は変わらなかった。

## Task Commits

1. **Task 1: Ctrl-G とリセットで窓を閉じ、残り時間を C ABI で返す（統合テスト14本・単体2本）** - `bb548b0` (feat)
2. **Task 2: ctest 9本・`sekka.h` の `guideTimerDelayUsec`・E2E 7本** - `33bb673` (test)

**Plan metadata:** 本 SUMMARY のコミット（docs: complete plan）

## Files Created/Modified

- `libsekka/src/context.rs` - `stop_guide`、`reset()` の末尾の期限消去、単体テスト2本
- `libsekka/src/capi.rs` - `sekka_context_guide_remaining_ms`、`sekka_context_process_key_event` の Ctrl-G のフック
- `libsekka/tests/realtime_guide.rs` - 新規。C ABI だけで `keyEvent` の手順を再現する `Session` と統合テスト14本
- `fcitx5-sekka/src/sekka.h` - 宣言1行、`#include <cstdint>`、inline 関数 `guideTimerDelayUsec`
- `fcitx5-sekka/test/guide_test.cpp` - 新規。`SekkaGuideTest` 9本
- `fcitx5-sekka/test/CMakeLists.txt` - `sekka_test` の source に `guide_test.cpp`（1行）
- `e2e/test_realtime_guide.py` - `_CAP_CLIENT_UNFOCUS_COMMIT`・`_メソッドを呼ぶ`・E2E 7本

## Decisions Made

- Ctrl-G のフックは1か所（`process_key_event` の入口）で、Ctrl-G の既存の分岐には何も足さない。Esc・`q` は窓に触らない。
- 窓の延長のテストは、50ms 待った後に『直前』の残り時間を測ってからトリガーし、トリガー直後の残り時間と比べる（下の逸脱 1）。
- `sekka_context_guide_remaining_ms` の頭打ちは `c_int::MAX - 1`（plan に記載済みの修正）。

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] 窓の延長を見るテストの比較の順序が成り立たない**
- **Found during:** Task 1（最初の `cargo test --test realtime_guide`）
- **Issue:** plan の手順は `let before = s.remaining_ms(); sleep(50ms);` の後にトリガーして `remaining_ms() > before` を assert する形だった。残り時間は切り上げのミリ秒なので、トリガーの直後に測った値はどれも 30000 で、『トリガー直後』同士を比べると 50ms 待っても等しく、5本の延長テストが（コードは正しいのに）FAILED になった。
- **Fix:** `sleep(50ms)` の後に `before` を測ってからトリガーし、トリガー直後の残り時間と比べる（待った分だけ `before` が小さくなるので、延長されていなければ等しくなり落ちる）。モジュール doc に理由を書いた。期待する赤の6本の集合は変わらない。
- **Files modified:** `libsekka/tests/realtime_guide.rs`
- **Verification:** 修正後に赤が計画どおりの6本だけ、変異 (a) で `a_trigger_inside_word_registration_extends_the_window` が赤になる。
- **Committed in:** `bb548b0`

---

**Total deviations:** 1 auto-fixed（Rule 1 が1件）
**Impact on plan:** テストの手順の食い違いの修正だけで、実装・公開形・赤の集合は plan どおり。スコープの拡大なし。

## Issues Encountered

- 16-01 の SUMMARY が記録した STATE ツールの不具合（`advance-plan` が `completed_phases` を増やす）が再発したので、閉じ作業で直した（下の『STATE 閉じ作業』）。
- plan の `read_first` の行番号（`capi.rs`・`context.rs`）は `d3f9844` の値で、16-01 の追加でずれていたため `grep -n` で確かめた（影響なし）。

## STATE 閉じ作業

- ツールが書いた値: `completed_phases: 7`、`percent: 71`。直した値: `completed_phases: 2`、`percent: 67`（Phase 16 はオーケストレーターが閉じるまで完了ではない）。

## Known Stubs

なし。

## Threat Flags

なし（`d3f9844` からの `libsekka/src`・`fcitx5-sekka/src` の追加行にログ出力・標準出力・環境変数の読み取りが無いことを grep で確認、該当 0 件。新しい信頼境界・依存・設定は無い）。

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- 16-03（30秒の時点で打鍵なしに auxUp を消す C++ のタイマー `syncGuideTimer()`）は、`sekka_context_guide_remaining_ms` と `fcitx::guideTimerDelayUsec` の上に積める。
- 確認事項（VERIFICATION へ）: 研究 A2（Ctrl+Alt+G・Ctrl+Super+G は窓を閉じない）の解釈。
- ブロッカーなし。

## Self-Check: PASSED

- `libsekka/tests/realtime_guide.rs`・`fcitx5-sekka/test/guide_test.cpp`・`libsekka/src/context.rs`・`libsekka/src/capi.rs`・`fcitx5-sekka/src/sekka.h`・`fcitx5-sekka/test/CMakeLists.txt`・`e2e/test_realtime_guide.py` が存在する。
- コミット `bb548b0`・`33bb673` が `git log` にある。
- plan の verify（3層ゲート、本体の不変・フックの順序・削除行 0・`sekka.cpp` 無変更・変更ファイルの範囲）が緑。

---
*Phase: 16-realtime-guide*
*Completed: 2026-10-11*
