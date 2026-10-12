---
phase: 16-realtime-guide
plan: 01
subsystem: libsekka-context / fcitx5-addon-ui
tags: [rust, ffi, fcitx5, auxUp, realtime-guide, e2e, injected-clock]

requires:
  - phase: 15-slash-separator
    provides: "保留の `/` をバッファ先頭に持つ設計（D-219〜D-222）と convert_and_stage が外す1つの `/`"
  - phase: 10-word-registration
    provides: "登録中の auxUp `登録 ` と RegistrationSession の入れ子（ガイドを出さない条件の対象）"
provides:
  - "最後の Ctrl-J から30秒の間、ローマ字を打つと入力パネルの auxUp に第1候補が `[日本語]` の形で出る（GUIDE-01）"
  - "libsekka の top-level SekkaContext に期限（guide_deadline）と注入可能な時計の口（`*_at(now: Instant)`）"
  - "Ctrl-J と同じ build_candidate_list_for を通す非破壊の第1候補計算（D-232）"
  - "C ABI sekka_context_get_guide と、トリガーの先頭での窓の延長（D-230）"
  - "sekka.h の inline 関数 guideAuxUpText（インスタンス非依存。16-02 の ctest が直接呼ぶ）"
  - "E2E 6本（e2e/test_realtime_guide.py）と辞書フィクスチャ guide_dict_db"
affects: [16-02, 16-03, 16-04]

actuals:
  tokens: 8700
  tasks: 2
  commits: 2

tech-stack:
  added: []
  patterns:
    - "時計は Rust のメソッド引数 `now: Instant` だけで注入し、C ABI・設定・環境変数には出さない（D-233）"
    - "候補計算を引数化（build_candidate_list_for）して、Ctrl-J と副作用なしのガイドで同じ関数を通す"
    - "C++ の表示の組み立てを sekka.h の inline 関数に出して、sekka.cpp をリンクしない ctest から呼べるようにする"

key-files:
  created:
    - e2e/test_realtime_guide.py
  modified:
    - libsekka/src/context.rs
    - libsekka/src/capi.rs
    - fcitx5-sekka/src/sekka.h
    - fcitx5-sekka/src/sekka.cpp

key-decisions:
  - "期限と第1候補の計算は libsekka の top-level SekkaContext に置き、時計の口は `extend_guide_at(now)` / `guide_text_at(now)` の引数だけにした（D-229/D-233 の Claude's Discretion）"
  - "auxUp は Preedit の capability で分けない（auxUp は preedit と独立。E2E で Preedit 無しクライアントでも出ることを実測固定）"
  - "`[ ]` は libsekka が付け、C++ は空でなければ setAuxUp するだけにした"
  - "guide_text_at の `/` の外し方は `let without_slash = self.romaji_buffer.strip_prefix('/');` の2行にした（rustfmt が1式の連鎖を分割して plan の grep が当たらなくなるのを避ける。挙動は同じ）"

patterns-established:
  - "ガイドは `&self` のメソッドで、学習（flush_last_commit）も状態変更もしない。Ctrl-J の結果との等価性を14入力の単体テストで固定する"
  - "E2E の auxUp の期待値は `_aux(step)` との等値で書き、「信号が無い（None）」と「空に消えた（\"\"）」を区別する"

requirements-completed: [GUIDE-01, GUIDE-02, GUIDE-04, TEST-08]

coverage:
  - id: D1
    description: "Ctrl-J の後に `Nihongo` と打つと auxUp に `[日本語]`、小文字 `nihongo` で `[にほんご]`、打つたびと BackSpace で更新される（GUIDE-01）"
    requirement: "GUIDE-01"
    verification:
      - kind: unit
        ref: "libsekka/src/context.rs#context::tests::guide_shows_the_ctrl_j_first_candidate_in_brackets"
        status: pass
      - kind: e2e
        ref: "e2e/test_realtime_guide.py#test_CtrlJで変換した後に打つとauxUpに日本語のガイドが出る"
        status: pass
      - kind: e2e
        ref: "e2e/test_realtime_guide.py#test_打つたびとBackSpaceでガイドが更新され小文字のnihongoはにほんごになる"
        status: pass
    human_judgment: false
  - id: D2
    description: "ガイドの中身は Ctrl-J の第1候補と同じ関数で作られ、14種の入力で一致し、計算は何も書き換えない（D-232）"
    requirement: "GUIDE-01"
    verification:
      - kind: unit
        ref: "libsekka/src/context.rs#context::tests::guide_matches_the_ctrl_j_first_candidate_for_every_input_shape"
        status: pass
      - kind: unit
        ref: "libsekka/src/context.rs#context::tests::guide_leaves_the_buffer_and_the_next_conversion_unchanged"
        status: pass
    human_judgment: false
  - id: D3
    description: "起動後まだトリガーしていなければ出ず、30秒の境目（29.999秒は出る・30.000秒は出ない）と延長が注入時計で固定されている（GUIDE-02 の前半）"
    requirement: "GUIDE-02"
    verification:
      - kind: unit
        ref: "libsekka/src/context.rs#context::tests::guide_is_off_until_the_first_trigger"
        status: pass
      - kind: unit
        ref: "libsekka/src/context.rs#context::tests::guide_window_shows_at_29_999_seconds_and_not_at_30_000"
        status: pass
      - kind: unit
        ref: "libsekka/src/context.rs#context::tests::guide_window_is_extended_by_a_later_trigger"
        status: pass
    human_judgment: false
  - id: D4
    description: "第1候補の表示中・選び直し中・単語登録中（外側・内側）は出ず、保留の `/` の後ろのローマ字だけについて出る（GUIDE-04）"
    requirement: "GUIDE-04"
    verification:
      - kind: unit
        ref: "libsekka/src/context.rs#context::tests::guide_is_hidden_in_the_commit_display_and_during_reselection"
        status: pass
      - kind: unit
        ref: "libsekka/src/context.rs#context::tests::guide_is_hidden_while_registering_at_every_step"
        status: pass
      - kind: unit
        ref: "libsekka/src/context.rs#context::tests::guide_uses_only_the_romaji_after_a_held_slash"
        status: pass
      - kind: e2e
        ref: "e2e/test_realtime_guide.py#test_第1候補の表示中と選び直し中はガイドが出ない"
        status: pass
      - kind: e2e
        ref: "e2e/test_realtime_guide.py#test_単語登録中は登録のプロンプトが出てガイドは出ない"
        status: pass
      - kind: e2e
        ref: "e2e/test_realtime_guide.py#test_スラッシュの保留中は後ろのローマ字だけについて出る"
        status: pass
    human_judgment: false
  - id: D5
    description: "Preedit の capability を持たないクライアントでも auxUp にガイドが出る（研究 Pitfall 6）"
    requirement: "GUIDE-01"
    verification:
      - kind: e2e
        ref: "e2e/test_realtime_guide.py#test_Preeditを持たないクライアントでもauxUpにガイドが出る"
        status: pass
    human_judgment: false
  - id: D6
    description: "入力パネルの見た目（classicui での auxUp の位置・見え方）"
    verification: []
    human_judgment: true
    rationale: "実際の描画は目視 UAT の範囲（16-04）。このプランの E2E は隔離 DBus 上の信号の中身までを固定する"

duration: 8min
completed: 2026-10-11
status: complete
plan_head_before: 48143b14adad33e607aa222342538bbf4fa036c0
commits: 2
---

# Phase 16 Plan 01: リアルタイムガイド（出す側）Summary

**最後の Ctrl-J から30秒の間、ローマ字を打つと auxUp に Ctrl-J と同じ第1候補を `[日本語]` の形で出す。期限と非破壊の候補計算は libsekka の top-level `SekkaContext` に置き、時計は `now: Instant` の引数だけで差し替える。**

## Performance

- **Duration:** 約8分
- **Started:** 2026-10-11T15:02:43Z
- **Completed:** 2026-10-11T15:10:22Z（タスク完了時。SUMMARY の作成は含まない）
- **Tasks:** 2（トレーサー1、auto 1）
- **Files modified:** 5（新規1、変更4）

## Accomplishments

- トレーサー: E2E と単体テストの赤 → `context.rs` → `capi.rs` → `sekka.h` → `sekka.cpp` → `build_command` → 隔離 fcitx5 の E2E まで一度に通した（GUIDE-01）。
- `build_candidate_list` を `build_candidate_list_for(romaji)` に引数化し、`guide_text_at`（`&self`）が Ctrl-J と同じ関数を通す。14種の入力で Ctrl-J の第1候補と一致し、計算後の Ctrl-J の結果も変わらないことを単体テストで固定した（D-232）。
- `sekka_context_trigger` の先頭（`forward_key` を落とした直後・登録中の分岐の前）で窓を延長する。消費の有無・登録中かどうかに依らない（D-230）。
- 30秒の境目（29.999秒は `Some`、30.000秒と30.001秒は `None`）と延長（t0+20秒の再トリガーで t0+49.999秒まで）を注入時計で固定。時計の口は C ABI・設定・環境変数に出していない（D-233）。
- 出さない条件（第1候補の表示中・選び直し中・単語登録中の外側と内側）と保留の `/`（ちょうど1つ外す）を単体テストと E2E の両方で固定。
- `guideAuxUpText` を `sekka.h` の inline 関数にして、`sekka.cpp` をリンクしない ctest（16-02）が同じ関数を呼べるようにした（D-233）。

## 申し送り（plan の `<output>` の項目）

### Task 1 の赤

- 単体テスト: `cd libsekka && cargo test --lib guide` が `error[E0599]: no method named 'extend_guide_at' / 'guide_text_at' / 'guide_remaining_at' found for struct 'context::SekkaContext'`（6 errors）で `error: could not compile 'sekka' (lib test)`。
- E2E: `test_realtime_guide.py::test_CtrlJで変換した後に打つとauxUpに日本語のガイドが出る` が FAILED。`AssertionError: Ctrl-J の後に打ったローマ字のガイドが auxUp に出ていない（GUIDE-01）: 実測 ''`（`assert '' == '[日本語]'`）。(i)(ii) の auxUp 空は変更前から成り立っており、落ちたのは (iii) だけ。コードを変えた後は PASSED（`1 passed in 4.48s`）。

### Task 2 の最初から緑だったもの・変異・測った第1候補

- 単体テスト7本は実装直後の最初の実行で 9 passed（Task 1 の2本と合わせて）。意図の固定として最初から緑。E2E 5本も最初の実行で全て PASSED。
- 測った第1候補（`guide_test_context` の辞書）: `Nihongo` → `[日本語]`、`nihongo` → `[にほんご]`、`Kanji` → `[漢字]`、`.` → `[．]`（全角のピリオド）。
- 変異 M1（`.filter(|left| !left.is_zero())` を一時的に消す）: `guide_window_shows_at_29_999_seconds_and_not_at_30_000` が FAILED（`guide_window_is_extended_by_a_later_trigger` も FAILED、`7 passed; 2 failed`）。戻すと 9 passed。
- 変異 M2（`strip_prefix('/')` の行を `let typed = self.romaji_buffer.as_str();` に）: `guide_uses_only_the_romaji_after_a_held_slash` が FAILED（`assertion left == right failed: a lone held slash`、`8 passed; 1 failed`）。戻すと 9 passed。どちらもコミットしていない。

### 3層ゲートの件数

- `cargo test`: lib 450 passed（基線441＋9）、bin 21、`romaji_debt` 3、`slash_separator` 18、doc-test 0。`cargo fmt --check`・`cargo clippy --all-targets -- -D warnings` も緑。
- `ctest`: `100% tests passed, 0 tests failed out of 76`（基線どおり）。
- `pytest`: `220 passed, 1 xfailed in 145.20s`（基線214 passed＋1 xfailed に、このプランの E2E 6本）。

### 16-02 への申し送り

- このプランの最後のコミット（SUMMARY を足すコミット）が 16-02 の変更範囲の基準になる。SUMMARY を足した後に `libsekka/`・`e2e/`・`fcitx5-sekka/` を変えるコミットは作っていない。
- コード側の最後のコミットは `44d6e69`。`plan_head_before` は `48143b1`（計画開始時の HEAD）。

### STATE の `completed_phases`

- コードのタスク（Task 1・2）の間は `completed_phases: 2`・`percent: 43` のままだった（確認済み）。
- 閉じ作業の `state.advance-plan` が `completed_phases: 7` を書き（既知の不具合。`percent`・`completed_plans` は `state.update-progress` が 57・4/7 を出した）。手で `completed_phases: 2` に直し、`percent: 57` はそのまま（`min(round(100*4/7), round(100*2/3))` = 57）。本文の `Progress:` 行も `57%`。`state.add-decision`・`state.record-metric`・`state.record-session` の後も 2 のまま。
- `requirements.ready-ids` は GUIDE-01・02・04・TEST-08 を `0/4 ready`（16-02 以降も同じ ID を宣言しているため）と返したので、`requirements.mark-complete` は実行していない。

## Task Commits

1. **Task 1: トレーサー（Ctrl-J の後に `Nihongo` で auxUp に `[日本語]`）** - `ff46229` (feat)
2. **Task 2: 出さない条件・30秒の境目・14種の等価性・非破壊の固定** - `44d6e69` (test)

**Plan metadata:** 本 SUMMARY のコミット（docs: complete plan）

## Files Created/Modified

- `libsekka/src/context.rs` - `GUIDE_WINDOW`・`guide_deadline`・`extend_guide`・`extend_guide_at`・`guide_remaining_at`・`guide_text_at`、`build_candidate_list_for`（`build_candidate_list` の引数化）と `build_symbol_candidates(&self, romaji)`、単体テスト9本と補助 `guide_test_context`・`guide_type`
- `libsekka/src/capi.rs` - `sekka_context_get_guide`、`sekka_context_trigger` の `extend_guide()`、`use std::time::Instant`
- `fcitx5-sekka/src/sekka.h` - 宣言1行、`#include <fcitx/text.h>`、inline 関数 `guideAuxUpText`
- `fcitx5-sekka/src/sekka.cpp` - `updatePreedit()` の登録中でない側で `setAuxUp(guide)`
- `e2e/test_realtime_guide.py` - 新規。E2E 6本、辞書フィクスチャ `guide_dict_db`、補助（`_aux`・`_preedit`・`_候補`・`_panel_preedit`・`_打つ`・`_文字列を打つ`）

## Decisions Made

- 期限と第1候補の計算を libsekka の top-level `SekkaContext` に置き、時計は `*_at(now)` の引数だけにした。
- auxUp は capability で分けず、Preedit 無しクライアントでも出す。
- `[ ]` は libsekka が付け、C++ は組み立て（`guideAuxUpText`）と「空でなければ出す」だけ。

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] rustfmt が `build_candidate_list_for` の match 腕を括弧から波括弧に変え、plan の等価性チェックが当たらない**
- **Found during:** Task 1（verify の2本目）
- **Issue:** `d3f9844` の `build_candidate_list` の本体の `&self.romaji_buffer` を `romaji` に置き換えると、`InputShape::NumberPrefixed => (...)` の1行が100桁を超え、`cargo fmt` が `=> { (...) }` の波括弧形にする。plan の verify は空白と閉じ括弧の前のカンマだけを正規化するため `BAD: ['list_for']` になった（`cargo fmt --check` が必須なので、書式を変えて合わせることはできない）。
- **Fix:** コードは rustfmt の形のまま。等価性は、同じ Python チェックの正規化に波括弧と match 腕の区切りのカンマ（`,InputShape`）を足した版で確認した（差は括弧の種類と腕のカンマだけで、トークンは一致、他の10項目は plan のチェックのまま全て True）。
- **Files modified:** なし（チェックの方を緩めた。コードの意味は変えていない）
- **Verification:** 緩めた版のチェックが終了コード 0。
- **Committed in:** なし（検証のみ）

**2. [Rule 3 - Blocking] rustfmt が `self.romaji_buffer.strip_prefix('/')` の連鎖を分割し、Task 2 の grep が当たらない**
- **Found during:** Task 2（変異 M2 の準備）
- **Issue:** `self.romaji_buffer.strip_prefix('/').unwrap_or(&self.romaji_buffer)` は連鎖幅の上限（60）を超え、rustfmt が3行に分割する。plan の verify は `grep -qF "self.romaji_buffer.strip_prefix('/')"` の1行一致を求める。
- **Fix:** `let without_slash = self.romaji_buffer.strip_prefix('/');` と `let typed = without_slash.unwrap_or(&self.romaji_buffer);` の2行に分けた。挙動は同じ。
- **Files modified:** `libsekka/src/context.rs`
- **Verification:** verify の1本目（grep 群）が終了コード 0。単体テスト9本が緑のまま。
- **Committed in:** `44d6e69`

---

**Total deviations:** 2 auto-fixed（Rule 3 が2件）
**Impact on plan:** どちらも書式（rustfmt）と plan の機械チェックの文字列一致の食い違いで、挙動・公開形は plan どおり。スコープの拡大なし。

## Issues Encountered

- 変異の戻しで `context.rs` をコピーし直したため、E2E の鮮度検査（`sekka_addon_fresh`）が古い成果物として落ちた。`build_command` を流し直して解消（ソースの中身は変わっていない）。
- plan の verify の一部（`context.rs` の連鎖の1行一致と上の波括弧）は、書式の都合で文字どおりには当たらない。後続の verifier が同じチェックを流すなら、上の2点に注意が要る。

## Known Stubs

なし。

## Threat Flags

なし（新しい信頼境界・依存・設定・ログ出力は無い。`d3f9844` からの `libsekka/src`・`fcitx5-sekka/src` の追加行にログ出力・標準出力・環境変数の読み取りが無いことを grep で確認、該当 0 件）。

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- 16-02（止める条件: Ctrl-G・フォーカス喪失・リセット、C ABI の統合テストと ctest）は、このプランの `extend_guide`・`guide_text_at`・`sekka_context_get_guide`・`guideAuxUpText` の上に積める。`sekka_context_guide_remaining_ms` と `stop_guide` は未着手。
- ブロッカーなし。

## Self-Check: PASSED

- `e2e/test_realtime_guide.py`・`libsekka/src/context.rs`・`libsekka/src/capi.rs`・`fcitx5-sekka/src/sekka.h`・`fcitx5-sekka/src/sekka.cpp` が存在する。
- コミット `ff46229`・`44d6e69` が `git log` にある。
- 3層ゲート（cargo fmt/clippy/test、ctest 76/76、pytest 220 passed＋1 xfailed）と plan の verify（緩めた正規化の等価性チェックを含む）が緑。

---
*Phase: 16-realtime-guide*
*Completed: 2026-10-11*
