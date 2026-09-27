---
phase: 08-candidate-ranking
plan: 01
subsystem: candidate-ranking
tags: [rust, sort, candidate-ranking, tdd, e2e, pytest, fcitx5]

# Dependency graph
requires:
  - phase: 03.1-symspell-2
    provides: "`Candidate::tier`（0=完全一致/JW=1.0、1=SymSpell、2=JW<1.0）と D-96 の frequency > tier 比較順（このプランが D-144 で置き換える対象）"
provides:
  - "`libsekka/src/candidate.rs::match_stage(tier)` — tier 0 を段0、tier 1/2 を段1 に写すヘルパー（`Candidate` にフィールドは足さない）"
  - "`sort_candidates` の比較連鎖を group_rank → 段(match_stage) → frequency → tier → score に変更（D-144。RANK-01 を修正）"
  - "`candidate::tests` の新規単体テスト6本（match_stage・RANK-01・RANK-02・D-145・D-146を固定）"
  - "`context.rs::tests::a_fuzzy_candidate_learned_under_another_reading_never_outranks_exact_matches`（Moto→元 の学習後も Ato の第1候補が後であることを context レベルで固定）"
  - "`e2e/fixtures/ranking-dict.skk`・`e2e/conftest.py::ranking_dict_db`・`e2e/test_candidate_ranking.py`（隔離fcitx5の全層でRANK-01/RANK-02/D-149を固定するE2E）"
  - "変更前の赤の証拠2ファイル（`red-evidence/08-01-task1-cargo-red.txt`・`08-01-task1-e2e-red.txt`）"
affects: [08-02-candidate-ranking, 08-03-candidate-ranking]

# Actuals (#2632)
actuals:
  tokens: 9346
  tasks: 2
  commits: 2

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "`match_stage` ヘルパー: `group_rank` に倣い、bool由来の2値グルーピングを既存フィールド（`tier`）から導出する専用関数にする（比較式にインライン化しない）。08-02 の `merge_candidate` からも同じ判定を共有する前提"

key-files:
  created:
    - e2e/fixtures/ranking-dict.skk
    - e2e/test_candidate_ranking.py
    - .planning/phases/08-candidate-ranking/red-evidence/08-01-task1-cargo-red.txt
    - .planning/phases/08-candidate-ranking/red-evidence/08-01-task1-e2e-red.txt
  modified:
    - libsekka/src/candidate.rs
    - libsekka/src/context.rs
    - e2e/conftest.py

key-decisions:
  - "段（stage）はヘルパー関数 `match_stage(tier: u8) -> u8` にした（インライン `(a.tier != 0).cmp(...)` ではなく）。`group_rank` と同じ形にし、08-02 の `merge_candidate` からも同じ判定を再利用できるようにするため（Claude's Discretion）"
  - "E2E のファイル名は `e2e/test_candidate_ranking.py`、辞書は `e2e/fixtures/ranking-dict.skk`（あと /後/跡/、もと /基/元/）にした。もと は学習前の第1候補が元にならないよう基を先に置いた（D-149、08-RESEARCH.md Pitfall 4）"
  - "`e2e/test_learning_persistence.py` の `_学習を1回記録する`/`_第1候補を読む` は import せず、`test_candidate_ranking.py` へ同じ送信列をコピーした（D-149: 既存ファイルを変更しない前提を守るため）"
  - "`a_lower_tier_wins_and_is_compared_between_frequency_and_score`・`with_equal_tiers_descending_score_still_applies` は assert・テスト名を変えずコメントだけを D-144 の説明に更新した（D-150。旧 D-96 の意図は別テスト `a_learned_exact_match_outranks_unlearned_exact_matches` で残した）"

patterns-established:
  - "段（match stage）パターン: 3値のフィールド（tier）を2値のグルーピングへ落とすときは、比較式に直接埋め込まず名前付きヘルパー関数にする。3値比較を段の位置へ誤って書くと D-146 相当の回帰が起きる（08-RESEARCH.md Pitfall 3）"

requirements-completed: [RANK-01, RANK-02]

coverage:
  - id: D1
    description: "学習したあいまい一致の候補（tier 1/2）が、未学習の完全一致の候補（tier 0）を追い越さない（RANK-01）を sort_candidates の比較順変更で修正した"
    requirement: RANK-01
    verification:
      - kind: unit
        ref: "libsekka/src/candidate.rs#an_unlearned_exact_match_outranks_learned_fuzzy_candidates"
        status: pass
      - kind: integration
        ref: "libsekka/src/context.rs#a_fuzzy_candidate_learned_under_another_reading_never_outranks_exact_matches"
        status: pass
      - kind: e2e
        ref: "e2e/test_candidate_ranking.py#test_Motoで元を学習してもAtoの第1候補は後でMotoの第1候補は元になる"
        status: pass
    human_judgment: false
  - id: D2
    description: "完全一致の候補の中では、これまでどおり学習した候補が上に来る（RANK-02、退行なし）"
    requirement: RANK-02
    verification:
      - kind: unit
        ref: "libsekka/src/candidate.rs#a_learned_exact_match_outranks_unlearned_exact_matches"
        status: pass
      - kind: e2e
        ref: "e2e/test_candidate_ranking.py#test_Motoで元を学習してもAtoの第1候補は後でMotoの第1候補は元になる"
        status: pass
    human_judgment: false
  - id: D3
    description: "曖昧段（tier 1/2）の中でも学習頻度が効き、学習した tier 2 が未学習の tier 1 に勝つ。未学習どうしは tier 1 → tier 2（D-145/D-146）"
    verification:
      - kind: unit
        ref: "libsekka/src/candidate.rs#a_learned_tier_2_candidate_outranks_an_unlearned_tier_1_candidate"
        status: pass
      - kind: unit
        ref: "libsekka/src/candidate.rs#unlearned_fuzzy_candidates_keep_tier_1_before_tier_2"
        status: pass
      - kind: unit
        ref: "libsekka/src/candidate.rs#a_learned_fuzzy_candidate_leads_the_fuzzy_stage_behind_every_exact_match"
        status: pass
    human_judgment: false
  - id: D4
    description: "学習の無い既存テスト（cargo test の既存319件、既存E2E 126件）の期待値を1件も書き換えていない（D-150）"
    verification:
      - kind: unit
        ref: "(cd libsekka && cargo test) — 326 passed; 0 failed"
        status: pass
      - kind: e2e
        ref: "(cd e2e && pytest) — 126 passed, 1 xfailed (127 collected = 既存126 + 新規1)"
        status: pass
    human_judgment: false
  - id: D5
    description: "`Candidate::tier` と `sort_candidates` のドキュメントコメントが D-96 の履歴を残しつつ D-144〜D-146 の新しい比較順を説明している（D-152）"
    verification:
      - kind: other
        ref: "grep で D-96/D-144/D-145/D-146/match_stage の存在を確認（構造チェックのみ）"
        status: pass
    human_judgment: true
    rationale: "文章として D-96→D-144 の履歴が読者に伝わるかどうかは grep では測れない判断のため、人間のレビューを残す"

duration: single-session
completed: 2026-09-27
status: complete
---

# Phase 8 Plan 1: 候補の比較順に「段」を挟み、学習が完全一致を追い越さないようにする Summary

**`sort_candidates` の比較連鎖に `match_stage(tier)` という段を1つ挟み（group_rank → 段 → frequency → tier → score）、あいまい一致で学習した候補が未学習の完全一致の候補を追い越す不具合（RANK-01）を、context テストと隔離fcitx5のE2E（全層）の両方で赤→緑を確認して修正した。完全一致の中の学習優先（RANK-02）は退行なし。**

## Performance

- **Duration:** single-session
- **Completed:** 2026-09-27
- **Tasks:** 2 completed
- **Files modified:** 7（新規4・既存3）

## Accomplishments
- `candidate.rs::match_stage(tier)` を追加し、`sort_candidates` の比較連鎖を `group_rank → match_stage → frequency → tier → score` に変更（D-144。旧 D-96 の `frequency > tier` を置き換えた）
- `Moto`→元 を学習したあとも `Ato` の第1候補が 後 になり、学習した 元 は完全一致の後ろ・曖昧段の先頭に残ることを、context テスト（`libsekka/src/context.rs`）と隔離fcitx5のE2E（`libsekka` → C ABI → fcitx5アドオン → DBus の全層）の両方で、変更前に赤・変更後に緑として固定した
- `sort_candidates` の比較規則（RANK-01・RANK-02・D-145・D-146）を単体テスト6本で固定し、`Candidate::tier`・`sort_candidates` のドキュメントコメントを D-96 の履歴を残したまま D-144〜D-146 の説明に書き換えた
- 既存の lib テスト319件・E2E 126件の期待値は1件も書き換えていない（D-150。新規テストのみ追加）

## Task Commits

Each task was committed atomically:

1. **Task 1: `Moto`→元 を学習したあとも `Ato` の第1候補が 後 になる経路を通す（tracer、D-144/D-148/D-149）** - `43b296a` (feat)
2. **Task 2: 比較規則を単体テスト6本で固め、コメントを D-152 のとおり書き換える（tdd）** - `42fdfd0` (test)

**Plan metadata:** このコミット（`docs(08-01): complete 08-01 plan`、次のステップで作成）

## Files Created/Modified
- `libsekka/src/candidate.rs` - `match_stage` ヘルパー、D-144の比較連鎖、`Candidate::tier`/`sort_candidates` のドキュメントコメント、新規単体テスト6本、既存2テストのコメント更新
- `libsekka/src/context.rs` - `a_fuzzy_candidate_learned_under_another_reading_never_outranks_exact_matches`（D-148のcontext回帰テスト）
- `e2e/conftest.py` - `ranking_dict_db` セッションフィクスチャを追記（既存フィクスチャは無改変）
- `e2e/fixtures/ranking-dict.skk` - 新規。あと/もと専用のミニ辞書（D-149）
- `e2e/test_candidate_ranking.py` - 新規。RANK-01/RANK-02/D-149のE2E
- `.planning/phases/08-candidate-ranking/red-evidence/08-01-task1-cargo-red.txt` - 変更前の赤（context テスト）
- `.planning/phases/08-candidate-ranking/red-evidence/08-01-task1-e2e-red.txt` - 変更前の赤（E2E）

## Decisions Made
- 段（stage）は `group_rank` に倣ったヘルパー関数 `match_stage(tier: u8) -> u8` にした。08-02 の `merge_candidate` からも同じ判定を再利用する前提（Claude's Discretion）
- E2E のファイル名は `e2e/test_candidate_ranking.py`、辞書は `e2e/fixtures/ranking-dict.skk`（あと /後/跡/、もと /基/元/）。もと は学習前の第1候補が元にならないよう基を先に置いた（D-149）
- `e2e/test_learning_persistence.py` の既存ヘルパーは import せずコピーした（既存ファイル無改変の前提を守るため）

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

`workflow.test_command` を通しで1回実行した際、`sekka_addon_fresh` フィクスチャが「`.sekka-prefix/lib64/fcitx5/sekka.so` が `libsekka/src` より古い」として全E2Eをエラーにした（Task 2 でテスト・コメントのみを `candidate.rs` に追記した結果、ソースの mtime がビルド済みの `.so` より新しくなったため）。`workflow.build_command` を再実行してアドオンを作り直し、3層ゲート（`cargo test` 326件・`ctest` 70件・`pytest` 127件収集=既存126+新規1、126 passed + 1 xfailed）を全て緑で通した。実装ロジックの問題ではなく、テストのみの追記後に鮮度チェックへ引っかかった想定内の手順漏れで、再ビルドのみで解消した。

## 赤の証拠（変更前）

- **context テスト** (`red-evidence/08-01-task1-cargo-red.txt`): `a_fuzzy_candidate_learned_under_another_reading_never_outranks_exact_matches` が非ゼロ終了。`Ato` の第1候補が `元`（期待は `後`）で `assertion left == right failed`（`left: "元"`, `right: "後"`）
- **E2E** (`red-evidence/08-01-task1-e2e-red.txt`): `test_Motoで元を学習してもAtoの第1候補は後でMotoの第1候補は元になる` が `FAILED`。`Ato` の第1候補が `元`、候補列 `['元', '後', '跡', '基', 'あと', 'アト', 'Ａｔｏ', 'Ato']`（`first='元'` を含む）
- どちらも変更後（`match_stage` 導入後）は緑に転じることを確認済み

## D-150: 書き換えた既存テストの全件と理由

- `a_lower_tier_wins_and_is_compared_between_frequency_and_score`（`libsekka/src/candidate.rs`）: コメントのみ更新。D-96の「tier is compared after frequency」という記述を、D-144（段がfrequencyより前）に更新しつつ、このテストは両候補のfrequencyが同値(0)なのでD-96でもD-144でも結果が変わらないことを明記した。`assert_eq!`・テスト名は無改変
- `with_equal_tiers_descending_score_still_applies`（同上）: コメントのみ更新。同一段（tier1同士）ではscore降順が変わらないことをD-96/D-144双方の文脈で説明した。`assert_eq!`・テスト名は無改変
- `sorting_with_combined_conditions`（同上）: 確認のうえ無改変（全候補が tier 0 のため、段の比較には影響しない）
- 上記以外の既存テスト（`candidate.rs` の残り6本のソート系テスト、`context.rs` の学習系テスト、E2E 126件）はコメント・assertとも無改変

## cargo test / pytest 実測件数

- Task 1 後: `cargo test --lib` 320 passed（既存319 + 新規1）
- Task 2 後: `cargo test --lib` 326 passed（320 + 新規6）。`cargo test`（bin含む）326 + 19 + 0(doc) で全緑
- `pytest -v test_candidate_ranking.py`: `test_Motoで元を学習してもAtoの第1候補は後でMotoの第1候補は元になる PASSED`
- 3層ゲート（`workflow.test_command`）: `cargo test` 326 passed / `ctest` 70 passed / `pytest`（e2e全体）127 collected、126 passed + 1 xfailed（既存のxfailは本フェーズと無関係、`test_fuzzy_search.py` の03.1由来の既知の埋没）

## 止まる条件（D-150）

当たらなかった。既存テストの期待値の変化なし（`cargo test` 既存319件・E2E既存126件とも、追加した新規テストを除いて全て無改変で緑のまま）。

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- `match_stage` と D-144 の比較順は 08-02（`merge_candidate` の段を跨ぐ頻度の畳み方、D-147）の前提として使える状態
- 08-03（文書の記録: PROJECT.md Key Decisions・REQUIREMENTS.md の RANK-F1 訂正）は本プランの実装結果を参照できる
- RANK-01 / RANK-02 の要件マーキングは、このプランの `update_requirements` ステップでは実施していない（08-03-PLAN の D-154 が要件表を更新するまで、Phase 8 の3プラン全てが完了してから orchestrator がまとめて反映する運用のため）

## Self-Check: PASSED

すべての作成ファイル（`e2e/fixtures/ranking-dict.skk`、`e2e/test_candidate_ranking.py`、`red-evidence/`の2ファイル）と変更ファイル（`libsekka/src/candidate.rs`、`libsekka/src/context.rs`、`e2e/conftest.py`）の存在、およびタスクコミットハッシュ（`43b296a`、`42fdfd0`）を `git log` で確認した。欠落なし。

---
*Phase: 08-candidate-ranking*
*Completed: 2026-09-27*
