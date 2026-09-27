---
phase: 08-candidate-ranking
plan: 02
subsystem: candidate-ranking
tags: [rust, merge, candidate-ranking, tdd, user-dict, fcitx5]

# Dependency graph
requires:
  - phase: 08-candidate-ranking
    provides: "08-01: `candidate.rs::match_stage(tier)`（tier 0 → 段0、tier 1/2 → 段1）と `sort_candidates` の段→頻度→tier→score 比較順（D-144）"
provides:
  - "`context.rs::merge_candidate` — `match_stage` で段を判定し、段を跨ぐ頻度を持ち越さず、tier を最小値で畳む（D-147）。`learn_pair` は first-wins のまま"
  - "`context::tests` の新規単体テスト3本（`merge_candidate_does_not_carry_a_fuzzy_frequency_into_an_exact_match`・`merge_candidate_folds_frequency_by_maximum_within_the_same_stage`・`merge_candidate_takes_the_exact_match_frequency_and_tier_when_an_exact_match_arrives_after_a_fuzzy_one`）"
  - "`context::tests::learning_a_word_under_a_neighbouring_reading_does_not_lift_it_among_exact_matches`（`Kado`→角 の学習が `Kaku` の完全一致 角 を押し上げないこと、同じ段の学習(RANK-02)は従来どおり効くことを context レベルで固定）"
  - "変更前の赤の証拠（`red-evidence/08-02-task1-cargo-red.txt`）"
  - "`merge_candidate`・`lookup_dictionary` のドキュメントコメント更新（D-152）"
affects: [08-03-candidate-ranking]

# Actuals (#2632)
actuals:
  tokens: 5046
  tasks: 2
  commits: 2

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "`merge_candidate` の段判定は 08-01 の `match_stage` を再利用する（比較ロジックを2箇所に分岐させない）。段が同じときだけ既存の max 畳みを適用し、段を跨ぐ場合は新しい候補の段が既存より上（曖昧）なら何もせず、下（完全一致）なら置き換える、という3分岐にした"

key-files:
  created:
    - .planning/phases/08-candidate-ranking/red-evidence/08-02-task1-cargo-red.txt
  modified:
    - libsekka/src/context.rs

key-decisions:
  - "Claude's Discretion: 曖昧段の候補が完全一致段より後から来る経路（現行の push 順では到達しない）は、`debug_assert` で固めるのではなく実際に値を置き換える実装にした。理由: D-148 がこの経路をテストで固めることを要求しており、`debug_assert` にするとテストビルド（`cfg(debug_assertions)`）でその経路が panic してしまい、要求されたテストが書けなくなる"
  - "`learn_pair` は first-wins のまま変えなかった。逆順（曖昧のあとに完全一致）の経路は現行の `lookup_dictionary` の呼び出し順（tier 0 → 1 → 2 の逐次実行、分岐で入れ替わらない）では実際には到達しない（08-RESEARCH.md Open Items Resolved 4 で確認済み）ため、この経路の `learn_pair` の扱いを変える理由がない"
  - "`merge_candidate` の1段落目（doc comment）を「always take the maximum frequency and score」から「per-field merge rules に従う（D-147 で置き換えた）」という記述に更新した。先頭行 `/// Merges dictionary-derived candidates by display string (deduplicating on display)` は無改変（acceptance_criteria の要求どおり）"

patterns-established:
  - "段を跨ぐマージの3分岐パターン: 同じ段（max 畳み）/ 新しい候補が下位の段（完全一致優先で置き換え）/ 新しい候補が上位の段（既存の値を保持、何もしない）。tier は段の判定と独立に常に最小値へ畳む"

requirements-completed: [RANK-01, RANK-02]

coverage:
  - id: D1
    description: "merge_candidate が段（match_stage）を跨ぐ重複マージで、曖昧段の頻度を完全一致段へ持ち越さなくなった（D-147。RANK-01 と同種の「読みを跨ぐ学習」を塞ぐ）"
    requirement: RANK-01
    verification:
      - kind: unit
        ref: "libsekka/src/context.rs#merge_candidate_does_not_carry_a_fuzzy_frequency_into_an_exact_match"
        status: pass
      - kind: unit
        ref: "libsekka/src/context.rs#merge_candidate_takes_the_exact_match_frequency_and_tier_when_an_exact_match_arrives_after_a_fuzzy_one"
        status: pass
      - kind: integration
        ref: "libsekka/src/context.rs#learning_a_word_under_a_neighbouring_reading_does_not_lift_it_among_exact_matches"
        status: pass
    human_judgment: false
  - id: D2
    description: "同じ段の中の重複（マスター辞書とユーザー辞書の同じ語、送りあり動詞の活用子音ごとのキーなど）は従来どおり frequency を max で畳み、その段での学習（RANK-02）は退行しない"
    requirement: RANK-02
    verification:
      - kind: unit
        ref: "libsekka/src/context.rs#merge_candidate_folds_frequency_by_maximum_within_the_same_stage"
        status: pass
      - kind: unit
        ref: "libsekka/src/context.rs#deduplication_keeps_the_higher_frequency_and_score"
        status: pass
      - kind: integration
        ref: "libsekka/src/context.rs#learning_a_word_under_a_neighbouring_reading_does_not_lift_it_among_exact_matches（3回目の Kaku→角 の再確定）"
        status: pass
    human_judgment: false
  - id: D3
    description: "tier はマージに関わった候補のうち最小値になる（Pitfall 7）。現行の push 順では到達しない「完全一致が曖昧のあとに来る」経路も単体テストで固定した"
    verification:
      - kind: unit
        ref: "libsekka/src/context.rs#merge_candidate_takes_the_exact_match_frequency_and_tier_when_an_exact_match_arrives_after_a_fuzzy_one"
        status: pass
    human_judgment: false
  - id: D4
    description: "既存テスト（cargo test の既存326件、既存E2E 126件+1xfail）の期待値・assert・fn・#[test]行を1件も書き換えていない（D-150）。変更範囲は許可リスト5ファイルに収まる"
    verification:
      - kind: unit
        ref: "(cd libsekka && cargo test) — 330 passed; 0 failed"
        status: pass
      - kind: e2e
        ref: "(cd e2e && pytest) — 127 collected, 126 passed + 1 xfailed"
        status: pass
      - kind: other
        ref: "git diff --name-only 6edc623 -- libsekka fcitx5-sekka e2e が許可リスト5ファイルに収まり、libsekka/src の既存 assert/fn/#[test] 行の削除・書き換えが無いことを grep で確認"
        status: pass
    human_judgment: false
  - id: D5
    description: "merge_candidate と lookup_dictionary のドキュメントコメントが D-147 / D-144 に合っている（D-152）"
    verification:
      - kind: other
        ref: "grep で merge_candidate の Per-field merge rules に D-147/match_stage/first wins の存在、lookup_dictionary の Order 段落に D-144/D-147 の存在を確認（構造チェックのみ）"
        status: pass
    human_judgment: true
    rationale: "文章として D-96→D-144→D-147 の履歴が読者に伝わるかどうかは grep では測れない判断のため、人間のレビューを残す"
  - id: D6
    description: "アドオンを workflow.build_command で作り直したうえで、clippy と3層テストゲート（cargo test / ctest / pytest）が全て緑（ROADMAP 成功基準4）"
    verification:
      - kind: other
        ref: "cargo clippy --all-targets -- -D warnings（警告0）、cargo test 330 passed、ctest 100% tests passed out of 70、pytest 126 passed + 1 xfailed"
        status: pass
    human_judgment: false

duration: single-session
completed: 2026-09-27
status: complete
---

# Phase 8 Plan 2: 重複マージが段を跨ぐ頻度を持ち越さないようにする Summary

**`merge_candidate` に `match_stage`（08-01）による段判定を挟み、`かど`で学習した頻度が`かく`の完全一致候補「角」へ持ち越されるバグ（D-147）を、単体テスト3本と`Kado`/`Kaku`のcontextテストで赤→緑を確認して修正し、アドオン再構築込みの3層テストゲート（cargo test 330件/ctest 70件/pytest 127件収集）を全て緑で通した。**

## Performance

- **Duration:** single-session
- **Completed:** 2026-09-27
- **Tasks:** 2 completed
- **Files modified:** 2（新規1・既存1）

## Accomplishments
- `merge_candidate`（`libsekka/src/context.rs`）に `match_stage(existing.tier)` / `match_stage(candidate.tier)` の段比較を挟み、段が同じ重複だけ frequency を max で畳み、段を跨ぐ重複（曖昧段が完全一致段より後に来る、現行の実経路）は frequency を持ち越さないようにした（D-147）。tier は関わった候補の最小値に明示的に畳み、`learn_pair` は from-wins のまま変えていない
- `かど`→角 を学習したあとの `Kaku` の候補列で、角（かくの完全一致）が freq 0・tier 0 のまま1件にとどまり、第1候補が 核 のままであることを、単体テスト3本と context テスト1本で変更前の赤（`red-evidence/08-02-task1-cargo-red.txt`）から固定した。同じ段の学習（`Kaku`→角）は従来どおり効く（RANK-02 退行なし）
- `merge_candidate` と `lookup_dictionary` のドキュメントコメントを D-147 / D-144 の説明に更新した（D-152）。`lookup_dictionary` の「Order:」段落は D-96 の「昇順 tier の保証」という古い前提を、D-144 の段→頻度→tier の説明と、`merge_candidate` が push 順に頼らないことの説明に置き換えた
- アドオンを `workflow.build_command` で作り直したうえで、`cargo clippy --all-targets -- -D warnings`・`cargo test`（330 passed）・`ctest`（100% tests passed out of 70）・`pytest`（127 collected、126 passed + 1 xfailed）の3層テストゲートを全て緑で通した（D-151、ROADMAP成功基準4）。既存テストの期待値は1件も書き換えていない（D-150）

## Task Commits

Each task was committed atomically:

1. **Task 1: `merge_candidate` が段を跨ぐ頻度を持ち越さず、tier を最小値で畳むようにする（D-147）。単体テスト3本と `Kado`/`Kaku` の context テストで、変更前の赤から固める**（tdd） - `9f07067` (fix)
2. **Task 2: `lookup_dictionary` の push 順の説明を D-144 / D-147 に合わせ、アドオンを作り直して clippy と3層テストゲートを通す（D-151 / D-150 の最終確認）** - `55dbd91` (docs)

**Plan metadata:** このコミット（`docs(08-02): complete 08-02 plan`、次のステップで作成）

## Files Created/Modified
- `libsekka/src/context.rs` - `merge_candidate` の段跨ぎマージ規則（D-147）、`match_stage` の import、`merge_candidate`/`lookup_dictionary` のドキュメントコメント更新（D-152）、新規単体テスト3本、新規context テスト1本
- `.planning/phases/08-candidate-ranking/red-evidence/08-02-task1-cargo-red.txt` - 変更前の赤（単体テスト2本 + context テスト1本の失敗を記録）

## Decisions Made
- Claude's Discretion: 逆順（曖昧のあとに完全一致が来る、現行の push 順では到達しない経路）は `debug_assert` ではなく実際に値を置き換える実装にした。D-148 がこの経路をテストで固めることを要求しており、`debug_assert` だとテストビルドでその経路が panic してテストが書けなくなるため
- `learn_pair` の first-wins（D-32/D-33）は変えなかった。逆順の経路は現行の呼び出し順序（`lookup_dictionary` は tier 0 → 1 → 2 を逐次実行し、分岐で入れ替わらない。08-RESEARCH.md Open Items Resolved 4）では実際には到達しないため、`learn_pair` の扱いを変える理由がない

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None. Task 1 の RED evidence は狙いどおり、`merge_candidate_does_not_carry_a_fuzzy_frequency_into_an_exact_match`（frequency 5 が持ち越される）と `learning_a_word_under_a_neighbouring_reading_does_not_lift_it_among_exact_matches`（角の frequency が1に持ち越される）の2本が失敗し、加えて `merge_candidate_takes_the_exact_match_frequency_and_tier_when_an_exact_match_arrives_after_a_fuzzy_one`（tier が2のまま畳まれない）も予期どおり失敗した（plan は前者2本の失敗のみを明示していたが、3本目の失敗も同じ変更前コードの当然の帰結であり、止まる条件には当たらない）。

## 赤の証拠（変更前）

- **単体テスト**（`red-evidence/08-02-task1-cargo-red.txt`）: `merge_candidate_does_not_carry_a_fuzzy_frequency_into_an_exact_match` が `left: 5, right: 0` で失敗（かど由来の tier1 頻度5が、かくの完全一致 角 に持ち越されていた）
- **context テスト**（同ファイル）: `learning_a_word_under_a_neighbouring_reading_does_not_lift_it_among_exact_matches` が `left: 1, right: 0` で失敗。`Kaku` の候補列が `["角", "核", "格", "門", ...]`（角が先頭に来ていた）
- どちらも変更後（`merge_candidate` に段判定を追加後）は緑に転じることを確認済み（`cargo test` 330 passed）

## 3層ゲートの各最終行と件数（08-01からの増分）

- `cargo test`（lib）: **330 passed**（08-01時点の326 + Task1の新規4本）。`cargo test`（bin + doc含む）も全緑
- `ctest`: **100% tests passed, 0 tests failed out of 70**（08-01から件数不変。本フェーズはC++側を変更していない）
- `pytest`（e2e全体）: **127 collected、126 passed + 1 xfailed**（08-01から件数不変。新規E2Eは08-01で追加済みで本プランは追加していない。xfailは`test_fuzzy_search.py`のHenka埋没、Phase 03.1由来で本フェーズと無関係）
- `cargo clippy --all-targets -- -D warnings`: 警告0

## D-150: 書き換えた既存テストの有無

無し。既存の `cargo test`（326件）・E2E（126件+1xfail）の期待値・assert・テスト名・`#[test]`行は1件も変更していない。変更したのは新規テスト4本の追加と、ドキュメントコメント2箇所（`merge_candidate`、`lookup_dictionary`）のみ。`git diff --name-only 6edc623 -- libsekka fcitx5-sekka e2e` は許可リストの5ファイル（`libsekka/src/candidate.rs`・`libsekka/src/context.rs`・`e2e/conftest.py`・`e2e/test_candidate_ranking.py`・`e2e/fixtures/ranking-dict.skk`）に収まっている（本プラン自体は `libsekka/src/context.rs` のみを変更した）。

## 止まる条件（D-150）

当たらなかった。既存テストの期待値の変化なし。

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- `merge_candidate` の段跨ぎマージ規則（D-147）と `lookup_dictionary` のドキュメントコメント更新は、08-03（文書の記録: PROJECT.md Key Decisions・REQUIREMENTS.md の RANK-F1 訂正、D-153/D-154）の前提として使える状態
- RANK-01 / RANK-02 の要件マーキングは、このプランの `update_requirements` ステップでは実施していない（オーケストレーターのメモ3のとおり、08-03 の D-154 が要件表を更新するまで orchestrator がまとめて反映する運用のため。本 SUMMARY は `.planning/REQUIREMENTS.md` を変更していない）

## Self-Check: PASSED

作成ファイル（`red-evidence/08-02-task1-cargo-red.txt`）と変更ファイル（`libsekka/src/context.rs`）の存在、およびタスクコミットハッシュ（`9f07067`、`55dbd91`）を `git log` で確認した。欠落なし。

---
*Phase: 08-candidate-ranking*
*Completed: 2026-09-27*
