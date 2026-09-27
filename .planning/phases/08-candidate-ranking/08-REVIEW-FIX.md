---
phase: 08-candidate-ranking
fixed_at: 2026-09-27T04:52:46Z
review_path: .planning/phases/08-candidate-ranking/08-REVIEW.md
iteration: 1
findings_in_scope: 3
fixed: 2
skipped: 1
status: partial
---

# Phase 08: Code Review Fix Report

**Fixed at:** 2026-09-27T04:52:46Z
**Source review:** .planning/phases/08-candidate-ranking/08-REVIEW.md
**Iteration:** 1

**Summary:**
- 対象範囲（`fix_scope: critical_warning`）の指摘: 3件（WR-01, WR-02, WR-03。IN-01 は Info のためスコープ外）
- 修正: 2件
- スキップ: 1件

## Fixed Issues

### WR-01: `context.rs` の D-96 の記述が `candidate.rs` の記述と矛盾している（同一 diff 内の自己矛盾）

**Files modified:** `libsekka/src/context.rs`
**Commit:** `89f2069`
**Applied fix:** `lookup_dictionary` の "Order:" 節（`context.rs:937` 付近）にあった一文を、指摘どおり「frequency after tier」から「frequency before tier」に訂正した。コメントのみの変更で、実装ロジックには影響しない。

### WR-02: `merge_candidate` の段クロス防御分岐（fuzzy 到着後に exact 到着）で `learn_pair` の正しさが未検証

**Files modified:** `libsekka/src/context.rs`
**Commit:** `aff1e34`
**Applied fix:** オーケストレーターの指示どおり、コメント修正だけでなく実装を修正する側を採用した。`merge_candidate` の `candidate_stage < existing_stage` 分岐（fuzzy 重複到着後に同一表示文字列の exact match が到着する、現在の push 順（tier 0→1→2）では到達しない防御的分岐）で、`candidate.learn_pair` が `Some` のとき `existing.learn_pair` をそれで置き換えるようにした。`frequency`/`tier` と同じ理由（学習は読みごとに記録される、D-34/D-37）で、tier=0 として提示される候補は exact 側の読みの下で学習が記録されるべきであるため。

あわせて:
- `merge_candidate` のドキュメントコメントの `learn_pair` 項目と「Why only `learn_pair` is first-wins」の段落を、「同一段内では first-wins、段クロスの exact-after-fuzzy のケースでは exact match 側の provenance を優先する」という趣旨に書き換えた。同一段内の first-wins（G-01.1-6a）と、fuzzy-after-exact（`candidate_stage > existing_stage`、既存の exact 側を保持したまま何もしない）の挙動は変更していない。
- 既存テスト `merge_candidate_takes_the_exact_match_frequency_and_tier_when_an_exact_match_arrives_after_a_fuzzy_one` に、`learn_pair` が exact 側の読み（`かく`/`角`）に置き換わることを確認する assert を追加した。
- fuzzy-after-exact のテスト `merge_candidate_does_not_carry_a_fuzzy_frequency_into_an_exact_match` は、レビュー時点で既に `learn_pair` が変わらないことを確認する assert を含んでいたため、追加変更は不要と判断した（このテストは exact が先に到着するケースであり、修正した分岐とは別の分岐を通る）。

**検証:** `cargo test -p libsekka` を worktree 内で実行し、既存330件 + 変更に関わる `merge_candidate_*` 系列3件を含めて全件成功を確認した（0 failed）。`cargo clippy --all-targets` も警告なしで完了した。

この修正は「到達しない防御的分岐」のロジックを変更するものだが、追加した assert によって狙った挙動が直接検証されているため、`fixed`（人手での追加確認を要求する `fixed: requires human verification` ではなく）とした。

## Skipped Issues

### WR-03: E2E ヘルパー関数の丸ごと重複（DRY違反）

**File:** `e2e/test_candidate_ranking.py:88-108`（`_第1候補を読む`）、`e2e/test_candidate_ranking.py:39-85`（`_学習を1回記録して候補列を返す`）
**Reason:** オーケストレーターの指示によりスキップ。Phase 08 の計画は `e2e/test_learning_persistence.py` を意図的に変更しない方針（新規ファイルの docstring が D-149 を参照して明記している）を採っており、重複解消にはその既存ファイルの編集が必要になる。これはこのフェーズの fix scope を超えるテストインフラのリファクタリングであるため、実装は行わずスキップとして記録する。
**Original issue:** `_第1候補を読む` は `e2e/test_learning_persistence.py` の同名関数とロジックが一字一句同一。`_学習を1回記録して候補列を返す` も同ファイルの `_学習を1回記録する` とほぼ同一（差分は学習前の候補列を返す点のみ）。DBus のやり取りパターンが2ファイルに独立して複製されており、将来の修正で drift するリスクがある。

---

_Fixed: 2026-09-27T04:52:46Z_
_Fixer: Claude (gsd-code-fixer)_
_Iteration: 1_
