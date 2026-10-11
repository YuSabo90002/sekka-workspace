---
phase: 15-slash-separator
plan: 01
subsystem: input-engine
tags: [rust, libsekka, capi, fcitx5, slash-separator, e2e, tdd]

requires:
  - phase: 14-romaji-debt
    provides: "統合テストの前例 libsekka/tests/romaji_debt.rs、v1.4 のローマ字の負債の解消"
provides:
  - "ローマ字バッファがあるときの `/` は左を変換せずに確定し、`/` をバッファ先頭に保留する（D-219/D-220）"
  - "Ctrl-J は先頭の `/` をちょうど1つ外した残りだけを変換し、`/` だけのバッファへの Ctrl-J は消費して何もしない（D-221/D-221a）"
  - "保留から変換した後の BackSpace は `/` ごと元のローマ字へ戻る（D-222/D-222a）"
  - "新規 libsekka/tests/slash_separator.rs（C ABI だけで駆動する統合テスト18本、D-224 の全9行を含む）"
  - "新規 e2e/test_slash_separator.py（辞書フィクスチャ slash_dict_db と補助、トレーサーの E2E 1本）"
affects: [15-02, 16-realtime-guide, VERIFICATION]

plan_head_before: 99df37a89aae1fc80a4303b155cffb56fdbb2751

actuals:
  tokens: 7000
  tasks: 2
  commits: 3

tech-stack:
  added: []
  patterns:
    - "保留の `/` はローマ字バッファ先頭の1文字で表し、別のフラグも C ABI 関数も足さない（D-219）"
    - "C ABI だけで fcitx5-sekka の keyEvent の手順（process_key_event → poll_output → take_forward_key）を再現する Session（統合テスト）"

key-files:
  created:
    - libsekka/tests/slash_separator.rs
    - e2e/test_slash_separator.py
  modified:
    - libsekka/src/context.rs
    - libsekka/src/capi.rs

key-decisions:
  - "D-222 は `LastCommit.raw_romaji` にだけ `/` を戻し、候補・読み・学習には `/` を入れない（`raw_romaji.insert(0, '/')`）"
  - "D-220 の分岐は D-12 の単一 flush の後・is_romaji_char の前に置き、`debug_assert!(!flushed)` で不変条件を守る"
  - "変異 M3（is_romaji_char に 0x2F）はトレーサーでなく、バッファが空の `/` の3本が赤になる（D-220 の分岐が先に走るため）"

patterns-established:
  - "フェーズ専用の統合テストは新規ファイルに置き、context.rs / capi.rs の cfg(test) に足さない（covered_files の境界）"

requirements-completed: [SLASH-01, SLASH-02, SLASH-03, SLASH-04, SLASH-05, TEST-07]

coverage:
  - id: D1
    description: "Linux / Nihongo Ctrl-J で「Linux日本語」（14打）。`/` の時点で「Linux」が1回で確定、転送なし、preedit は `/`、Ctrl-J の後は「日本語」"
    requirement: "SLASH-01"
    verification:
      - kind: integration
        ref: "libsekka/tests/slash_separator.rs#linux_slash_nihongo_ctrl_j_gives_linux_nihongo_in_14_keystrokes"
        status: pass
      - kind: e2e
        ref: "e2e/test_slash_separator.py#test_Linuxの後のスラッシュで左を確定し後ろのNihongoだけを日本語に変換する"
        status: pass
    human_judgment: false
  - id: D2
    description: "保留した `/` の後を空白・記号・Enter・Esc で確定すると `/` が文字として1回だけ出る。`and/or/Z/c/` は11打で最後の `/` が保留に残る"
    requirement: "SLASH-02"
    verification:
      - kind: integration
        ref: "libsekka/tests/slash_separator.rs#space_symbol_enter_and_esc_commit_the_held_slash_as_text"
        status: pass
      - kind: integration
        ref: "libsekka/tests/slash_separator.rs#and_or_z_c_slash_takes_11_keystrokes_and_keeps_the_last_slash_held"
        status: pass
    human_judgment: false
  - id: D3
    description: "`/` の連鎖（Z / / Nihongo、https: / / example.com）と、後ろが空の保留への Ctrl-J は消費して何も変えない"
    requirement: "SLASH-03"
    verification:
      - kind: integration
        ref: "libsekka/tests/slash_separator.rs#second_slash_commits_the_held_slash_and_holds_a_new_one"
        status: pass
      - kind: integration
        ref: "libsekka/tests/slash_separator.rs#https_double_slash_example_com_takes_20_keystrokes"
        status: pass
      - kind: integration
        ref: "libsekka/tests/slash_separator.rs#ctrl_j_on_a_lone_held_slash_is_consumed_and_changes_nothing"
        status: pass
    human_judgment: false
  - id: D4
    description: "バッファが空の `/` は従来どおり（行頭は2回とも未消費、変換直後と再選択中は確定に連結して保留にならない）"
    requirement: "SLASH-04"
    verification:
      - kind: integration
        ref: "libsekka/tests/slash_separator.rs#slashes_at_the_start_of_a_line_pass_through_unconsumed"
        status: pass
      - kind: integration
        ref: "libsekka/tests/slash_separator.rs#slash_right_after_a_conversion_is_appended_and_not_held"
        status: pass
      - kind: integration
        ref: "libsekka/tests/slash_separator.rs#slash_while_reselecting_confirms_and_is_appended"
        status: pass
    human_judgment: false
  - id: D5
    description: "BackSpace・フォーカス喪失・IM 切替・Ctrl-R・単語登録・修飾つきの `/` で、`/` が二重にも消えもしない（D-222/D-222a/D-225/D-226/D-227）"
    requirement: "SLASH-05"
    verification:
      - kind: integration
        ref: "libsekka/tests/slash_separator.rs#backspace_after_converting_from_a_held_slash_reverts_to_the_slash"
        status: pass
      - kind: integration
        ref: "libsekka/tests/slash_separator.rs#focus_out_and_im_switch_treat_the_held_slash_like_romaji"
        status: pass
      - kind: integration
        ref: "libsekka/tests/slash_separator.rs#slash_inside_word_registration_registers_tcp_slash_ip"
        status: pass
    human_judgment: false
  - id: D6
    description: "TEST-07 のうちこのプランの分: 統合テスト18本が全緑、E2E のトレーサー1本が build_command の後に PASSED。E2E の残り17本と3層ゲートは 15-02"
    requirement: "TEST-07"
    verification:
      - kind: integration
        ref: "(cd libsekka && cargo test --test slash_separator) 18 passed"
        status: pass
      - kind: e2e
        ref: "(cd e2e && pytest test_slash_separator.py -v) 1 passed"
        status: pass
    human_judgment: false

duration: 4min
completed: 2026-10-11
status: complete
---

# Phase 15 Plan 01: スラッシュ区切り Summary

**ローマ字バッファ先頭の `/` を保留として使い、`Linux` `/` `Nihongo` Ctrl-J の14打で「Linux日本語」になるスラッシュ区切りを、`dispatch_input` の分岐1つと `commit_and_hold_slash`・`convert_and_stage` の数行で実装し、C ABI の統合テスト18本と隔離 fcitx5 の E2E トレーサーで固定した**

## Performance

- **Duration:** 4 min
- **Started:** 2026-10-11T11:27:06Z
- **Completed:** 2026-10-11T11:31:03Z
- **Tasks:** 2
- **Files modified:** 4（追跡ファイルの変更2、新規2）

## Accomplishments

- `capi.rs` の `dispatch_input` に D-220 の分岐を1つ足した（D-12 の flush の後、`is_romaji_char` の前。差分は追加16行・削除0行）。`is_romaji_char` に 0x2F は入れていない。`sekka.cpp`・`sekka.h` は無変更
- `context.rs` に `commit_and_hold_slash`（バッファを変換せずそのまま確定して `/` を先頭に保留）を足し、`convert_and_stage` に D-221a（`/` だけなら消費して何もしない）・D-221（先頭の `/` を1つ外してから `build_candidate_list`）・D-222（`raw_romaji` にだけ `/` を戻す）を入れた。削除は `let raw_romaji` の1行のみ
- 新規 `libsekka/tests/slash_separator.rs` に統合テスト18本（D-224 の全9行、D-221a・D-222・D-222a・D-225 の4セル・D-226 の2行・D-227・再選択中・修飾つき・全小文字）。新規 `e2e/test_slash_separator.py` にトレーサー1本と辞書フィクスチャ

## 赤の確認（コード変更前、申し送り）

**Task 1 の統合テスト（変更前）**
- `linux_slash_nihongo_ctrl_j_gives_linux_nihongo_in_14_keystrokes`: FAILED。`tests/slash_separator.rs:203` の assert で `left: ["Linux/"]` / `right: ["Linux"]`（`/` で「Linux/」が1回で確定する）
- `ctrl_j_on_a_lone_held_slash_is_consumed_and_changes_nothing`: FAILED。同 `:224` の `consumed, so the application never sees Ctrl-J`（Ctrl-J が未消費）

**Task 1 の E2E トレーサー（変更前、`build_command` の後）**
- `test_slash_separator.py::test_Linuxの後のスラッシュで左を確定し後ろのNihongoだけを日本語に変換する`: FAILED。`AssertionError: ... 実測 [('Linux/',)]`

**Task 2 の D-222（`raw_romaji.insert(0, '/')` を入れる前）**
- 16本を足した結果、赤は `backspace_after_converting_from_a_held_slash_reverts_to_the_slash` だけ。`left: "Nihong"` / `right: "/Nihong"`。ほかの15本は最初から緑（Task 1 の分岐と `/` 外しだけで成り立つ行）。RED は `9f850bc`、GREEN は `200ce54`

## 変異の確認（空振りしない、申し送り）

- **M2**（`convert_and_stage` の `self.romaji_buffer.remove(0);` を消す）: 18本中9本が FAILED。トレーサー `linux_slash_nihongo_…` と `ctrl_r_after_converting_from_a_held_slash_reads_without_the_slash` を含む（ほかに `second_slash_…`・`lowercase_nihongo_…`・`backspace_after_converting_…`・`ctrl_j_on_a_lone_…`・`slash_while_reselecting_…`・`ctrl_j_drops_only_…`・`focus_out_and_im_switch_…`）。`git checkout -- libsekka/src/context.rs` で戻して全緑
- **M3**（`is_romaji_char` の match に 0x2F）: 3本が FAILED（`slash_while_reselecting_confirms_and_is_appended`・`slashes_at_the_start_of_a_line_pass_through_unconsumed`・`slash_right_after_a_conversion_is_appended_and_not_held`）。**トレーサーは赤にならない**（下の Deviations）。`git checkout -- libsekka/src/capi.rs` で戻して全緑
- 戻した後に `cargo fmt --check`・`cargo clippy --all-targets -- -D warnings`・`cargo test` が全て緑で、`git diff 187db30 -- libsekka/src/capi.rs` に `is_romaji_char` の変更はない（追加16行・削除0行）

## 実測値

- **`c` Ctrl-J の preedit**（`ctrl_j_drops_only_the_slash_right_before_the_converted_part` が別セッションと等値比較する値）: `"ｃ"`（全角、研究の実測と同じ）。`a` `/` `b` `/` `c` Ctrl-J の preedit もこれと同じ
- **`cargo test` の件数**: lib 441 passed（1 ignored）、sekka-dict-tool 21 passed、`romaji_debt` 3 passed、`slash_separator` 18 passed、doc-tests 0。`cargo fmt --check`・`cargo clippy --all-targets -- -D warnings` も緑
- **E2E トレーサー**（`workflow.build_command` の後）: `test_slash_separator.py::test_Linuxの後のスラッシュで左を確定し後ろのNihongoだけを日本語に変換する PASSED`、`1 passed in 4.53s`
- **全小文字の規則**: `lowercase_nihongo_after_a_slash_keeps_the_hiragana_first_rule` は緑。`Linux` `/` `nihongo` Ctrl-J → 確定「Linux」＋preedit「にほんご」（全小文字は `/` の後でもひらがなが第1候補、`/` を外してから分類するので v1.0 の規則は変わらない）。要件・ROADMAP・CONTEXT の `nihongo` 表記は `Nihongo`（打鍵数は同じ）として読む。VERIFICATION 用の注記と covered_files の申し送りは、フェーズを終える 15-02 の SUMMARY が書く（このプランでは REQUIREMENTS.md・ROADMAP.md・15-CONTEXT.md の文面を変えていない）

## Task Commits

1. **Task 1: トレーサー（`/` の分岐・`commit_and_hold_slash`・D-221a/D-221・統合テスト2本・E2E 1本）** - `144e9b5` (feat)
2. **Task 2: 統合テスト16本（RED、D-222 の1本だけ赤）** - `9f850bc` (test)
3. **Task 2: D-222 `raw_romaji` に `/` を戻す（GREEN、18本全緑）** - `200ce54` (feat)

**Plan metadata:** 次のコミット（docs: complete plan）。

## Files Created/Modified

- `libsekka/src/context.rs` - `commit_and_hold_slash`、`convert_and_stage` の D-221a・D-221・D-222
- `libsekka/src/capi.rs` - `dispatch_input` の D-220 の分岐と doc コメントの段落（追加のみ）
- `libsekka/tests/slash_separator.rs` - C ABI だけで keyEvent の手順を再現する `Session` と統合テスト18本
- `e2e/test_slash_separator.py` - 辞書フィクスチャ `slash_dict_db`、補助、トレーサーの E2E 1本

## Decisions Made

- 保留はローマ字バッファ先頭の `/` で表し、フラグ・設定・C ABI 関数を足さない（D-219、モードレス優先）。計画どおり
- D-222 の `/` は `raw_romaji` にだけ戻す。候補が空の防御枝（`committed_output = Some(raw_romaji)`）は変えない（持ち越し候補、下記）

## Deviations from Plan

### Auto-fixed Issues

None - コードとテストは計画どおり。次の1点だけ、計画の記述と実測が違った。

**1. [Plan accuracy - 変異 M3 の期待] 変異 M3 でトレーサーは赤にならない**
- **Found during:** Task 2 の 4（変異の確認）
- **Issue:** 計画は「`is_romaji_char` に 0x2F を足すとトレーサーが FAILED になる」とした。D-220 の分岐は `is_romaji_char` の分岐より前にあり、バッファに `Linux` があるときの `/` は先に `commit_and_hold_slash` が受けるので、トレーサーは変異の影響を受けない。変異で赤くなるのはバッファが空の `/`（D-158 に落ちるべき場面）で、実測は3本が FAILED
- **Fix:** 期待値もテストも実測に合わせて書き換えていない。変異は検出されている（3本が赤、戻すと全緑）ので、止める条件 (c)「変異でテストが赤にならない」には当たらないと判断して続行し、実測の結果行をここに記録した
- **Files modified:** なし
- **Verification:** M3 を入れて 3本 FAILED、戻して 18本 ok、`git diff 187db30 -- libsekka/src/capi.rs` に `is_romaji_char` の変更なし

---

**Total deviations:** 0 auto-fixed、計画の記述の不一致1件（M3 の期待）
**Impact on plan:** 実装・テストへの影響なし。変異の検出力は SLASH-04 の3本が担っている。

## Issues Encountered

- 統合テストの最初のコンパイルで `unsafe { … } == 1` が式として解釈されずエラーになり、括弧で囲んで直した（テストの書き方だけ）
- `Session` の未使用メソッド（`ctrl` など）の警告は、Task 1 の間だけ `#[allow(dead_code)]` で抑え、Task 2 で使われた時点で外した

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- **15-02 への申し送り:** このプランの最後のコミット（SUMMARY を足すコミット）が 15-02 の変更範囲の基準になる。SUMMARY を足した後に `libsekka/`・`e2e/`・`fcitx5-sekka/` を変えるコミットは作っていない。15-02 は `e2e/test_slash_separator.py` に E2E 17本（`_CAP_CLIENT_UNFOCUS_COMMIT`・`_panel_preedit`・`_メソッドを呼ぶ` を含む）を足し、3層ゲート（`cargo test` / `ctest` / `pytest`）を全緑にする
- **STATE の `completed_phases`:** state 系コマンド（`advance-plan`・`update-progress`・`record-metric`・`add-decision`・`record-session`）の実行後に STATE.md の frontmatter を確かめ、既知の不具合で書き換えられた値を 1／percent 33 に直した（結果は plan metadata のコミットに含む）
- **持ち越し候補（このプランでは扱わない）:** 研究 Open Questions 2（候補が空の防御枝で `/` を出さない、今のまま）、Open Questions 3（テンキーの `/`、KP_Divide は区切りにならない）

## Self-Check: PASSED

- 作成ファイル `libsekka/tests/slash_separator.rs`・`e2e/test_slash_separator.py` が存在する
- コミット `144e9b5`・`9f850bc`・`200ce54` が存在する（`git log` で確認）
- Task 1・Task 2 の verify（cargo の fmt/clippy/test、本体の一致、`convert_and_stage` の順序、変更ファイルの範囲、E2E の PASSED）が終了コード 0

---
*Phase: 15-slash-separator*
*Completed: 2026-10-11*
