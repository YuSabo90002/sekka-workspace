---
phase: 12-mru
plan: 03
subsystem: learning
tags: [mru, candidate-ranking, merge-candidate, user-dict, e2e, context-tests]

requires:
  - phase: 12-mru
    provides: "12-01 の MRU record_selection / last_selected、12-02 の単語登録の統合"
provides:
  - "LEARN-01 / LEARN-02（読みをまたぐ部分）/ LEARN-03 の context テスト3本"
  - "LEARN-03 の隔離 E2E（再起動をまたぐ2回のダンプ）"
  - "merge_candidate・lookup_dictionary・candidate.rs の doc とテスト名が MRU（last_selected）の言葉にそろった（論理は不変、D-193 / D-191）"
affects: [12-04, 12-05, 12-06, 13]

plan_head_before: 4d773b6ecc6165d253227a3d0e101b01d45ad85a

actuals:
  tokens: 10146
  tasks: 2
  commits: 3

tech-stack:
  added: []
  patterns:
    - "学習の観測は番号の絶対値でなく大小で比べる（D-201）"
    - "context テストの『第1候補のまま確定』は commit_first_candidate_as_it_stands、『選び直して確定』は reselect_next_and_confirm の補助関数に切り出した"
    - "MockDictionary は SymSpell の索引を持たないので、あいまい段の語は record_selection がユーザー辞書に作る索引からだけ届く"

key-files:
  created: []
  modified:
    - libsekka/src/context.rs
    - libsekka/src/candidate.rs
    - e2e/test_mru_learning.py
    - e2e/test_candidate_ranking.py

key-decisions:
  - "merge_candidate・sort_candidates の本体は一字も変えず、doc・コメント・テスト名・assert のメッセージだけを last_selected の言葉にした（c11cf76 の本体の frequency を last_selected に置き換えたものと機械的に一致）"
  - "candidate.rs の Phase 12 での変更はこのプランで終わり（D-203）。Phase 13 が触るときは Phase 12 の変更が済んでいる前提でよい"
  - "context テストは補助関数3つ（commit_first_candidate_as_it_stands / reselect_next_and_confirm / last_selected_of）を tests モジュールに足し、3本で共有した"

requirements-completed: [LEARN-01, LEARN-02, LEARN-03, TEST-05]

coverage:
  - id: D1
    description: "回数ではなく最後に選んだ語が先頭になり、1回の選択で先頭が戻る（赤化×5 → 石火×1 → 赤化×1）。ユーザー辞書の語の並びは選んだ順"
    requirement: "LEARN-01"
    verification:
      - kind: unit
        ref: "libsekka/src/context.rs#mru_the_last_selected_word_leads_even_after_another_was_chosen_more_often"
        status: pass
    human_judgment: false
  - id: D2
    description: "辞書順で先頭の未学習の語も、学習で先頭になった語も、そのまま確定すると新しい通し番号が振られる（context と隔離 E2E の2回のダンプ）"
    requirement: "LEARN-03"
    verification:
      - kind: unit
        ref: "libsekka/src/context.rs#mru_first_candidate_commit_is_recorded_as_the_latest_selection"
        status: pass
      - kind: e2e
        ref: "e2e/test_mru_learning.py::test_第1候補の語をそのまま確定しても記録される"
        status: pass
    human_judgment: false
  - id: D3
    description: "完全一致の段は未学習でも常に上、あいまい段では読みの違う語（角・鍵）も回数でなく最後に選んだ順に並ぶ"
    requirement: "LEARN-02"
    verification:
      - kind: unit
        ref: "libsekka/src/context.rs#mru_fuzzy_stage_orders_other_readings_by_last_selection"
        status: pass
      - kind: unit
        ref: "libsekka/src/context.rs#a_fuzzy_candidate_learned_under_another_reading_never_outranks_exact_matches"
        status: pass
      - kind: unit
        ref: "libsekka/src/context.rs#learning_a_word_under_a_neighbouring_reading_does_not_lift_it_among_exact_matches"
        status: pass
    human_judgment: false
  - id: D4
    description: "merge_candidate と candidate.rs の doc・テスト名が MRU の言葉になり、論理と期待値は不変（D-193 / D-191 / D-203）"
    requirement: "LEARN-02"
    verification:
      - kind: unit
        ref: "libsekka/src/context.rs#deduplication_keeps_the_higher_last_selected_and_score ほか重複マージ4本、libsekka/src/candidate.rs#sorting_by_last_selected ほか3本"
        status: pass
      - kind: other
        ref: "merge_candidate / sort_candidates / flush_last_commit の本体を c11cf76 と機械比較（frequency → last_selected の置換のみ）。context.rs・candidate.rs の frequency 残りは D-96 / D-19x / Phase 12 の経緯の行だけ"
        status: pass
    human_judgment: false
  - id: D5
    description: "3層ゲート（build → cargo test → ctest → pytest e2e）が全て緑"
    requirement: "TEST-05"
    verification:
      - kind: other
        ref: "cd libsekka && cargo test; ctest --test-dir fcitx5-sekka/build; cd e2e && pytest -v"
        status: pass
    human_judgment: false

duration: 約 11 min
completed: 2026-10-02
status: complete
---

# Phase 12 Plan 03: 第1候補の確定の記録と読みをまたぐ MRU の固定 Summary

**LEARN-01 / LEARN-02 / LEARN-03 を context テスト3本と隔離 E2E 1本（再起動をまたぐ2回のダンプ）で固め、`merge_candidate`・`lookup_dictionary`・`candidate.rs` の doc とテスト名を、論理を一字も変えずに `last_selected`（最後に選んだ通し番号）の言葉にそろえた。**

## Performance

- **Duration:** 約 11 min
- **Started:** 2026-10-02T14:46:00Z（概算）
- **Completed:** 2026-10-02T14:57:00Z
- **Tasks:** 2（Task 1 は test → refactor の2コミット、Task 2 は 1 コミット）
- **Files modified:** 4（作成 0、変更 4）

## Accomplishments

- **LEARN-01（context の層）。** `mru_the_last_selected_word_leads_even_after_another_was_chosen_more_often`。`MockDictionary`（せっか → 赤化・石火）＋ `UserDict` で、赤化 を5回そのまま確定 → 石火 を1回選ぶと次の preedit が 石火（回数 5 対 1 ではない）→ 赤化 を1回選ぶと 赤化 が先頭に戻り、`user_dict.lookup("せっか")` の並びは `[赤化, 石火]`。12-01 のトレーサーの E2E と同じ例を context の層で固めた。
- **LEARN-03（context の層）。** `mru_first_candidate_commit_is_recorded_as_the_latest_selection`。辞書順の先頭の未学習の 赤化 をそのまま確定すると番号 a ≥ 1 で記録され、石火 を選ぶと b > a、先頭になった 石火 をそのまま確定すると c > b、赤化 を選ぶと d > c で 赤化 が先頭に戻り、並びは選んだ順（赤化, 石火）。
- **LEARN-02（読みをまたぐ部分）。** `mru_fuzzy_stage_orders_other_readings_by_last_selection`。鍵（かぎ）を2回・角（かど）を1回の順に確定したあと、`Kaku` の候補列は 核 が先頭（未学習でも完全一致が上）、角 と 鍵 はどちらも tier ≥ 1（あいまい段から来ている証拠）で 角 が 鍵 より前。`reset()` して 鍵 をもう1回選ぶと 鍵 が 角 より前に来る。回数（2 対 1）では決まらないことも同じテストで見ている。
- **LEARN-03（E2E）。** `test_第1候補の語をそのまま確定しても記録される`。セッション1で 赤化（第1候補のまま）と 石火 を確定して終了、セッション2（同じユーザー辞書で再起動）で先頭になった 石火 をそのまま確定して終了。`_第1候補を読む` は使っていない。
- **D-193（merge_candidate）。** doc の項目と文を `last_selected` / 最後に選んだ通し番号の言葉にし、冒頭に「Phase 12, D-193: the folded value used to be the selection count」の経緯を添えた。本体のコメント3か所と `lookup_dictionary` の「Order:」段落も同じ言葉にした。テスト4本を改名（期待値は不変）し、RANK の context テスト2本のコメントと assert のメッセージも直した。
- **D-191（candidate.rs）。** `Candidate` の構造体 doc、`last_selected` の doc、`tier` の doc の段落、`sort_candidates` の doc の 3.（「most recently selected word leads its stage; unlearned candidates (0) keep tier -> score -> dictionary order」）と D-146 の括弧の理由（「because last_selected is compared first」）、フォールバック候補4つの doc、テスト3本の名前とコメント。`frequency` の語が残る行は D-96 / Phase 12 の経緯の行だけ（5行）。`sort_candidates` の本体と期待値は変えていない。**Phase 12 での `candidate.rs` の変更はここで終わり（D-203）。**
- **RANK の E2E。** `e2e/test_candidate_ranking.py` の docstring の比較順を `last_selected`（最後に選んだ通し番号。D-191、Phase 12）にした。

### 読みをまたぐテストの読み（研究 A2 との差）

研究 A2 のレシピのまま（かく → 核、かど → 角、かぎ → 鍵）で、読みを替える必要はなかった。`MockDictionary` に SymSpell の索引が無くても、`record_selection` がユーザー辞書に作る索引から 角・鍵 が `Kaku` のあいまい段（tier ≥ 1）に届くことを実測で確かめた（A2 の前提は成立）。assert は弱めていない。

### E2E の2回のダンプの実測

| 回 | ダンプ（読み, 語, 通し番号） | 確かめたこと |
| -- | ---------------------------- | ------------ |
| 1回目（セッション1終了後） | `[('せっか', '石火', 2), ('せっか', '赤化', 1)]` | 赤化 = 1 ≥ 1（第1候補のまま確定しても記録される）、石火 = 2 > 1 |
| 2回目（セッション2終了後） | `[('せっか', '石火', 3), ('せっか', '赤化', 1)]` | 石火 = 3 > 2（先頭のまま確定しても新しい番号）、赤化 = 1 のまま不変 |

参考: 同じファイルの LEARN-01 のダンプは `[('せっか', '石火', 6), ('せっか', '赤化', 5)]`（赤化 5回 → 石火 1回 = 番号 1〜6 のうち最後が 石火）。

### 3層ゲートの結果

| 層 | 結果 |
| -- | ---- |
| `cargo test`（libsekka） | 417 passed（ライブラリ）＋ 19 passed（`sekka-dict-tool`）、0 failed。12-02 後の 414 から +3（新しい context テスト） |
| `ctest --test-dir fcitx5-sekka/build` | 100% tests passed, 0 tests failed out of 76 |
| `pytest -v`（e2e） | 191 passed, 1 xfailed in 126.27s（xfailed は既存の `test_脱落_Henkaでは変換が上位5件に含まれる`。strict の既知 xfail） |

プラン `<verify>` の自動コマンド2本（Task 1: fmt・cargo test・改名7本と新規3本の `ok`・frequency の残り・`merge_candidate` / `sort_candidates` / `flush_last_commit` の c11cf76 との機械比較・共通ファイルの不変、Task 2: ビルド〜3層ゲート・新 E2E と LEARN-01 の E2E の PASSED・RANK の E2E の無事）はどちらも終了コード 0 で通った。

## Task Commits

1. **Task 1（RED 相当）: MRU の context テスト3本** - `2e8f430`（test）
2. **Task 1（REFACTOR）: merge_candidate・candidate.rs の doc とテスト名・assert のメッセージ** - `f53dee9`（refactor）
3. **Task 2: LEARN-03 の隔離 E2E と RANK の docstring** - `f17e3fc`（test）

**Plan metadata:** 次のコミット（docs: complete plan）

## Files Created/Modified

- `libsekka/src/context.rs` - MRU の context テスト3本と補助関数3つ、`merge_candidate` / `lookup_dictionary` の doc、重複マージのテスト4本の改名、RANK のテストのコメントと assert のメッセージ
- `libsekka/src/candidate.rs` - doc とテスト名とテストのコメントだけ（比較の本体と期待値は不変）
- `e2e/test_mru_learning.py` - `test_第1候補の語をそのまま確定しても記録される`（`ダンプ` マーカーつき）
- `e2e/test_candidate_ranking.py` - docstring の比較順

## Decisions Made

- `merge_candidate` と `sort_candidates` の本体は変えず、c11cf76 の本体との機械比較（`frequency` → `last_selected` の置換のみ）で確かめた。RANK-01 の再発（T-12-03-01）を、論理を触らないことと既存の D-147 の3分岐テスト・RANK のテストが緑であることの両方で防いだ。
- 単体テストの補助関数を3つに切り出した（`commit_first_candidate_as_it_stands` / `reselect_next_and_confirm` / `last_selected_of`）。3本で同じ打鍵列を繰り返さないため。

## Deviations from Plan

### TDD の RED について

Task 1 は `tdd="true"` だが、振る舞いは 12-01（`sort_candidates` / `record_selection`）と 12-02（登録の統合）で実装済みなので、新しい context テストは書いた直後に緑になった（実装の変更を要する RED は存在しない）。テストが空振りでないことは**変異プローブ**で示した（実装は元に戻して確認済み、`candidate.rs` に差分なし）。

- 変異1: `sort_candidates` の `last_selected` の比較を昇順にすると、新しい3本すべてが FAILED（LEARN-01 / LEARN-03 / LEARN-02 のそれぞれの assert で落ちる）。
- 変異2: `sort_candidates` から段（`match_stage`）の比較を取り除くと、`mru_fuzzy_stage_orders_other_readings_by_last_selection` が FAILED（未学習の完全一致 核 が先頭であることの assert で落ちる）。

そのため `test(12-03)` → `feat(12-03)` の RED → GREEN の2コミットにはならず、`test` → `refactor` の形になった。`feat` コミットは無い（実装の追加が無いため）。`check tdd-red-evidence` は、失敗する RED が存在しないので記録していない。

### Auto-fixed Issues

None - 計画どおりに実行した（プランの停止条件 (a)(b) には当たらなかった）。細かい点として、`merge_candidate` の doc の冒頭にある旧い規則の引用は `"always take the maximum value and score"` とした（旧規則が『頻度』であった事実は同じ文の Phase 12 の経緯の括弧で述べている）。

**Total deviations:** 0 auto-fixed。TDD の RED は上記のとおり変異プローブで代替。
**Impact on plan:** なし。ゲートはすべて計画どおり。

## Issues Encountered

None

## Authentication Gates

None

## Known Stubs

None

## Threat Flags

None - 新しいネットワーク入口・認証経路・信頼境界のスキーマ変更は無い。E2E は `sekka_restart_session_factory` と `isolated_home` だけを使い、`Popen`・`dbus-run-session`・実ユーザー辞書のパスは `test_mru_learning.py` に無い（T-12-03-03 の確認済み）。

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- **12-04 へ。** `e2e/test_mru_learning.py` の形: import は `_terminate_process`・`convert_skk_dictionary`（`conftest`）と `_ダンプする`・`_学習を1回記録する`・`_第1候補を読む`（`test_learning_persistence`）。module スコープの fixture `mru_dict_db`（`_MRU_DICT_SKK` = `せっか /赤化/石火/` を `sekka-dict-tool` で変換）。テストの並びは `test_回数ではなく最後に選んだ語が第1候補になる`（LEARN-01、12-01）→ `test_第1候補の語をそのまま確定しても記録される`（LEARN-03、このプラン）。マーカーは `@pytest.mark.e2e` と `@pytest.mark.ダンプ`、ユーザー辞書は `isolated_home / ".local" / "share" / "sekka" / "user-dict-mru-learnNN.db"`、`log_name` は `fcitx5-mru-learnNN[-k].log`。旧形式の E2E（頻度の絶対値を見ていたもの）は `learning_dict_db` を使っているので、書き換えるときは `mru_dict_db` ではなく `learning_dict_db` のまま相対比較に直す。
- **Phase 13 へ。** `libsekka/src/candidate.rs` の Phase 12 での変更はこのプランで終わり。`frequency` の語が残っている行は D-96 / Phase 12 の経緯の説明だけ。
- **STATE.md の進捗。** Phase 12 は 6 プラン中 3 つ完了。`completed_phases` は 0 のまま（フェーズ完了前）。

## Self-Check: PASSED

- 作成・変更したファイルは全て存在する（`libsekka/src/context.rs`・`libsekka/src/candidate.rs`・`e2e/test_mru_learning.py`・`e2e/test_candidate_ranking.py`）。
- コミット `2e8f430`・`f53dee9`・`f17e3fc` が `git log` にある（`plan_head_before` からの実測で 3 件）。
- Task 1・Task 2 の `<verify>` の自動コマンドを再実行し、どちらも終了コード 0。受け入れ基準（新テスト3本、改名7本と旧名の不在、本体の機械比較、`frequency` の残りが経緯の行のみ、E2E の2回のダンプ、RANK の docstring）を満たす。

---
*Phase: 12-mru*
*Completed: 2026-10-02*
