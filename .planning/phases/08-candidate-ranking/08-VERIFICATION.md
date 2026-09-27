---
phase: 08-candidate-ranking
verified: 2026-09-27T14:20:00Z
status: passed
score: 8/8 must-haves verified
covered_files:
  - .planning/phases/08-candidate-ranking/08-01-PLAN.md
  - .planning/phases/08-candidate-ranking/08-01-SUMMARY.md
  - .planning/phases/08-candidate-ranking/08-02-PLAN.md
  - .planning/phases/08-candidate-ranking/08-02-SUMMARY.md
  - .planning/phases/08-candidate-ranking/08-03-PLAN.md
  - .planning/phases/08-candidate-ranking/08-03-SUMMARY.md
  - .planning/phases/08-candidate-ranking/08-CONTEXT.md
  - .planning/phases/08-candidate-ranking/08-RESEARCH.md
  - .planning/phases/08-candidate-ranking/08-PATTERNS.md
  - .planning/phases/08-candidate-ranking/08-REVIEW.md
  - .planning/phases/08-candidate-ranking/08-DISCUSSION-LOG.md
  - libsekka/src/candidate.rs
  - libsekka/src/context.rs
  - e2e/conftest.py
  - e2e/fixtures/ranking-dict.skk
  - e2e/test_candidate_ranking.py
  - .planning/phases/08-candidate-ranking/red-evidence/08-01-task1-cargo-red.txt
  - .planning/phases/08-candidate-ranking/red-evidence/08-01-task1-e2e-red.txt
  - .planning/phases/08-candidate-ranking/red-evidence/08-02-task1-cargo-red.txt
covered_digest: "v1:sha256:9b845c0c9a21dbc89e1b834e35310e56b1df05141ed5e518d2f400e7ba337d57"
behavior_unverified: 0
overrides_applied: 0
human_verification:
  - test: "`libsekka/src/context.rs` の `lookup_dictionary` ドキュメントコメント（937行付近）にある「D-144/D-146, replacing D-96's 'frequency after tier'」という一文を読み、D-96 が実際に何を先に比較していたかと突き合わせる"
    expected: "D-96（Phase 03.1）の実際の比較順は `b.frequency.cmp(&a.frequency).then_with(|| a.tier.cmp(&b.tier))` で、frequency が tier より **先**（before）だった。したがって正しい表現は『replacing D-96's frequency **before** tier』であるべきで、現在の『frequency after tier』は事実と逆。同じ diff 内の `libsekka/src/candidate.rs`（`Candidate::tier` と `sort_candidates` のコメント）は一貫して『D-96 は frequency before tier だった』と正しく書いており、`context.rs` 側だけが矛盾している（08-REVIEW.md WR-01 で検出済み、本検証者が git blame と実装差分で追試し、事実誤りであることを確認済み）"
    why_human: "実装・テスト・3層ゲートはすべて正しく緑であり機能的な不具合ではない。だが D-152（08-02 must-have: `lookup_dictionary` のドキュメントコメントが D-144/D-147 に『合っている』こと）は執筆者自身が human_judgment: true として人間レビューを求めた項目で、そこに実際に事実誤りが見つかった。1行の訂正で直る軽微な指摘だが、次フェーズへ進む前に直すか・別途 todo に回すかの判断はユーザーに委ねる"
---

# Phase 8: 候補順位の再設計（学習が完全一致を追い越さない） Verification Report

**Phase Goal:** 学習の有無にかかわらず、読みが完全一致する候補が常にあいまい一致の候補より上に来て、完全一致の候補どうしの中ではこれまでどおり学習した候補が上に来る順序にする。
**Verified:** 2026-09-27T14:20:00Z
**Status:** human_needed
**Re-verification:** No — initial verification

## Acknowledged Override (2026-09-27)

`human_verification` の1件（WR-01、`context.rs` の D-96 記述）は 89f2069 で訂正され、08-UAT.md テスト1で pass した（cbb2850）。
`covered_digest` は記録時点（bddee1b）の内容と一致することを再計算で確認済み。現在 stale なのは、検証後に
`libsekka/src/context.rs` がコードレビュー修正（89f2069 WR-01 / aff1e34 WR-02）と Phase 09（921300a / 2e271b0）で
変更されたためで、検証の中身の誤りではない。WR-02 の挙動は
`merge_candidate_takes_the_exact_match_frequency_and_tier_when_an_exact_match_arrives_after_a_fuzzy_one` の
learn_pair assert で固定され、validate（9682c38）もこの修正後に行われた。ユーザー承認のうえ override として
`status: passed` とし、指紋は restamp しない（STATE.md Deferred Items に記録）。

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | `Moto`→元 学習後も `Ato` の第1候補は完全一致「後」（RANK-01、ROADMAP SC1） | ✓ VERIFIED | `libsekka/src/context.rs::a_fuzzy_candidate_learned_under_another_reading_never_outranks_exact_matches` を含む `cargo test`（lib 330 passed）と `e2e/test_candidate_ranking.py::test_Motoで元を学習してもAtoの第1候補は後でMotoの第1候補は元になる`（隔離fcitx5 E2E）を本検証者が独立に再実行し、両方 PASS を確認 |
| 2 | 完全一致の中では学習した候補が先頭（RANK-02、ROADMAP SC2、退行なし） | ✓ VERIFIED | 同上 E2E（学習後の `Moto` 第1候補が「元」）と単体テスト `a_learned_exact_match_outranks_unlearned_exact_matches`／`context.rs::learning_a_word_under_a_neighbouring_reading_does_not_lift_it_among_exact_matches`（`Kaku`→角 再学習で先頭が角に戻る）を再実行し PASS を確認 |
| 3 | 曖昧段の中でも学習頻度が効き、学習した tier2 が未学習tier1に勝つ（D-145/D-146） | ✓ VERIFIED | `candidate::tests::a_learned_tier_2_candidate_outranks_an_unlearned_tier_1_candidate`・`unlearned_fuzzy_candidates_keep_tier_1_before_tier_2`・`a_learned_fuzzy_candidate_leads_the_fuzzy_stage_behind_every_exact_match` を再実行し PASS |
| 4 | `merge_candidate` が段を跨ぐ頻度を持ち越さず、tier を最小値で畳む（D-147） | ✓ VERIFIED | `context::tests::merge_candidate_does_not_carry_a_fuzzy_frequency_into_an_exact_match`・`merge_candidate_folds_frequency_by_maximum_within_the_same_stage`・`merge_candidate_takes_the_exact_match_frequency_and_tier_when_an_exact_match_arrives_after_a_fuzzy_one` を再実行し PASS。実装本体で `match_stage(existing.tier)`／`candidate.tier < existing.tier` を確認 |
| 5 | 本家Sekkaの学習単位・順位付けの調査結果と、選んだ比較順・理由が Key Decisions に記録される（ROADMAP SC3） | ✓ VERIFIED | `.planning/PROJECT.md` Key Decisions 表に1行のみ追加（`git diff 6edc623` に削除行なし）。追加行に `kiyoka/sekka`・`emacs/sekka-henkan.el:137`・`emacs/sekka-jisyo.el:479-509`・D-96/D-144〜D-147・RANK-F1・打鍵4→11の代償・`✓ Phase 8` の全要素を確認 |
| 6 | 新しい順序を固定する回帰テストを含め3層テストゲートが全通過（ROADMAP SC4） | ✓ VERIFIED | 本検証者が独立に再実行: `cargo test`（lib）330 passed／0 failed、`ctest`（fcitx5-sekka/build）100% tests passed out of 70、`(cd e2e && pytest)` 126 passed + 1 xfailed（`test_fuzzy_search.py` の Phase 03.1 由来の既知xfail、本フェーズと無関係）。`cargo clippy --all-targets -- -D warnings` も警告0 |
| 7 | D-150: 既存テストの期待値・assert・fn・#[test]行を1件も書き換えていない | ✓ VERIFIED | `git diff 6edc623 -- libsekka/src/candidate.rs libsekka/src/context.rs` に `^-.*(assert\|fn \|#\[test\])` の削除行なし。`e2e/conftest.py` の diff にも削除行なし |
| 8 | 変更範囲が許可リストに収まる（C ABI・辞書モジュール・fcitx5-sekka・既存学習E2Eは無改変） | ✓ VERIFIED | `git diff --name-only 6edc623 -- libsekka fcitx5-sekka e2e` の出力が `libsekka/src/candidate.rs`・`libsekka/src/context.rs`・`e2e/conftest.py`・`e2e/test_candidate_ranking.py`・`e2e/fixtures/ranking-dict.skk` の5ファイルにちょうど一致（`capi.rs`・`dictionary/`・`fcitx5-sekka/`・既存E2Eへの変更なし） |

**Score:** 8/8 truths verified（0 present-behavior-unverified）

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `libsekka/src/candidate.rs` | `match_stage` ヘルパー、D-144の比較連鎖、単体テスト6本、コメント | ✓ VERIFIED | `pub(crate) fn match_stage(tier: u8) -> u8` 実在。`sort_candidates` の `then_with` 連鎖が `group_rank → match_stage → frequency → tier → score` の順。6本のテストすべて `cargo test` で `ok` |
| `libsekka/src/context.rs` | `merge_candidate` の段跨ぎマージ、context テスト2本 | ✓ VERIFIED | `merge_candidate` 本体が `match_stage(existing.tier)`／`match_stage(candidate.tier)` で分岐、`learn_pair =` の代入なし（first-wins維持）。`a_fuzzy_candidate_learned_under_another_reading_never_outranks_exact_matches`・`learning_a_word_under_a_neighbouring_reading_does_not_lift_it_among_exact_matches` 実在・PASS |
| `e2e/fixtures/ranking-dict.skk` | あと/もと専用ミニ辞書（D-149） | ✓ VERIFIED | `あと /後/跡/`・`もと /基/元/` の2行のみ（コメント除く） |
| `e2e/conftest.py` | `ranking_dict_db` フィクスチャ追記 | ✓ VERIFIED | 定義実在、既存フィクスチャは無改変（diffに削除行なし） |
| `e2e/test_candidate_ranking.py` | RANK-01/RANK-02/D-149 のE2E | ✓ VERIFIED | `test_Motoで元を学習してもAtoの第1候補は後でMotoの第1候補は元になる` 実在、独立再実行でPASS |
| `.planning/PROJECT.md` | Key Decisions に1行（D-153） | ✓ VERIFIED | 上記truths参照 |
| `.planning/REQUIREMENTS.md` | RANK-F1 の訂正（D-154） | ✓ VERIFIED | RANK-F1 の行に「学習の単位」「D-144」「完全一致の候補が無い場合に限り」「D-145」「D-154」を含む。RANK-01/02行・トレーサビリティ表は6edc623と同一 |
| todo `2026-09-27-decide-learning-unit-for-retyped-misspelling.md` | Problem節の訂正（D-154） | ✓ VERIFIED | 誤った「では変わらない」記述が消え、正しい条件付き記述に置換。`## Solution`節・frontmatterは無改変（diffで確認） |

### Key Link Verification

| From | To | Via | Status | Details |
|------|-----|-----|--------|---------|
| `e2e/test_candidate_ranking.py` | `libsekka/src/candidate.rs` | 隔離fcitx5アドオン経由で `sort_candidates` の並びがUI出力に出る | ✓ WIRED | `workflow.build_command` で再ビルド後、E2Eをこの検証者が独立再実行しPASS（自前でプロセス/バスを起動していないことも grep で確認: `Popen`/`dbus-run-session` の使用なし） |
| `libsekka/src/context.rs` | `libsekka/src/candidate.rs` | `commit_then_reselect` → `build_candidate_list` → `lookup_dictionary` → `sort_candidates`/`merge_candidate` | ✓ WIRED | context テストが実経路を通り、UserDictのSymSpell索引からの拾い上げをテスト内でassert済み |
| `e2e/conftest.py` | `e2e/fixtures/ranking-dict.skk` | `ranking_dict_db` が `sekka-dict-tool convert` で変換 | ✓ WIRED | E2E実行時に実際に変換・ロードされて期待通りの候補列を返すことを確認（テストPASS） |

### Behavioral Spot-Checks / Test Gate（独立再実行、本検証者が実施）

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| lib テスト全件 | `(cd libsekka && cargo test)` | `test result: ok. 330 passed; 0 failed`（lib）+ 19 passed（bin） | ✓ PASS |
| 新規11テスト個別確認 | `grep` で `... ok` 行を11本すべて確認 | 全件 OK | ✓ PASS |
| clippy | `cargo clippy --all-targets -- -D warnings` | 警告0 | ✓ PASS |
| C++ ctest | `ctest --test-dir fcitx5-sekka/build` | `100% tests passed, 0 tests failed out of 70` | ✓ PASS |
| E2E pytest（隔離fcitx5） | `(cd e2e && pytest)` | `126 passed, 1 xfailed`（xfailは`test_fuzzy_search.py`のPhase03.1由来、無関係） | ✓ PASS |
| 変更範囲の許可リスト遵守 | `git diff --name-only 6edc623 -- libsekka fcitx5-sekka e2e` | 5ファイルにちょうど一致 | ✓ PASS |
| 既存assert/fn/#[test]の無改変 | `git diff 6edc623` の削除行grep | 該当削除行なし | ✓ PASS |

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|------------|-------------|--------|----------|
| RANK-01 | 08-01, 08-02 | 学習の有無にかかわらず完全一致があいまい一致より常に上 | ✓ SATISFIED | truths 1・3・4、独立再実行のテスト結果 |
| RANK-02 | 08-01, 08-02 | 完全一致の中では学習した候補が上（退行なし） | ✓ SATISFIED | truths 2、独立再実行のテスト結果 |

REQUIREMENTS.md の RANK-01/RANK-02 は現時点で `[ ]`（未チェック）・トレーサビリティ表は `Pending` のままだが、これはオーケストレーターの指示どおり意図的な遅延（D-154、フェーズ完了処理で反映）であり、ギャップとして扱わない。ORPHANED requirements なし（Phase 8 にマップされるのは RANK-01/RANK-02 のみで、両方とも 08-01/08-02/08-03 の `requirements:` frontmatterでカバー済み）。

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| `libsekka/src/context.rs` | ~937（`lookup_dictionary` doc comment, "Order:" 段落） | ドキュメントの事実誤り: 「D-144/D-146, replacing D-96's 'frequency after tier'」が実際の履歴（D-96は frequency **before** tier）と逆 | ⚠️ Warning | 機能には影響しない（実装・全テストは正しい）。同一diff内で `candidate.rs` の記述と自己矛盾しており、将来の保守者がD-96→D-144の変更点を誤解するリスク。08-REVIEW.md WR-01で既に検出されていたが未修正のまま残っている。08-01/08-02 SUMMARYの両方が「文章がD-96→D-144の履歴を正しく伝えるかは人間のレビューが必要」と明記した箇所そのものに実際の誤りが見つかったため、Human Verificationへ昇格した |
| `.planning/todos/pending/2026-09-27-decide-learning-unit-for-retyped-misspelling.md` | `## Solution` 節 | `TBD` | ℹ️ Info（非ブロッカー） | 本フェーズが新規に持ち込んだものではない。同ディレクトリの pending todo 5件中4件が同じ「Solution: TBD」形式（未解決の意思決定を示す本プロジェクトの標準的な書式）。08-03-PLANは明示的にこの節を変更しないと指示しており、diff でも Solution 節は無改変（変更前後で同一）。debt-marker というより「未解決の意思決定」を示す意図的なプレースホルダーであり、この phase の成果物には該当しない |
| WR-02（`merge_candidate` の逆順到達不能分岐で `learn_pair` の正しさが未テスト）、WR-03（E2Eヘルパーの重複）、IN-01（オフバイワンの緩い境界） | `libsekka/src/context.rs`, `e2e/test_candidate_ranking.py` | 08-REVIEW.md 記載どおり | ℹ️ Info | いずれも08-REVIEW.mdで既に指摘済みで、到達不能経路・DRY違反・実害のないオフバイワンであり must_have を破らない。advisoryとして申し送るのみ |

### Gaps Summary

ブロッキングなgapsは無い。ROADMAPの4つの成功基準はすべて、本検証者が独立に再実行したテスト・grep・diffで確認できた（SUMMARY.mdの主張の追認ではなく、実行結果そのものを直接確認済み）。

唯一の要エスカレーション項目は `libsekka/src/context.rs` の1行のドキュメント事実誤り（上記 Anti-Patterns / Human Verification 参照）。これは:
- 機能・テスト結果には一切影響しない（3層ゲート全緑、独立再実行で確認済み）
- 08-REVIEW.md で既に Warning として検出されていたが、08-02完了後も未修正のまま残っている
- 08-01/08-02 SUMMARY自身が「D-96→D-144の履歴が正しく伝わるかは人間のレビューが必要」と明記した箇所に、実際に事実誤りがあった

この1点について、修正してから次フェーズへ進むか、軽微な既知issueとして記録するに留めるかはユーザーの判断に委ねる（Escalation Gate）。

---

_Verified: 2026-09-27T14:20:00Z_
_Verifier: Claude (gsd-verifier)_
