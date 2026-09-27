---
phase: 08-candidate-ranking
plan: 03
subsystem: docs
tags: [documentation, requirements, key-decisions, candidate-ranking]

# Dependency graph
requires:
  - phase: 08-candidate-ranking
    provides: "08-01/08-02: match_stage(D-144)によるsort_candidatesの比較順変更とmerge_candidateの段跨ぎマージ規則(D-147)。本プランはこの実装結果をKey Decisionsに記録し、RANK-F1をD-144のもとでの正しい意味に訂正する"
provides:
  - "`.planning/PROJECT.md` Key Decisions に1行（D-153: 本家調査結果・選んだ比較順・本家より学習を強く効かせた理由）"
  - "`.planning/REQUIREMENTS.md` RANK-F1 の文言訂正（D-154: D-144のもとでは『完全一致の候補が無い場合に限り』残る、に訂正）"
  - "todo `2026-09-27-decide-learning-unit-for-retyped-misspelling.md` の Problem 節の訂正（D-154。RANK-01の影響を否定していた誤りを修正）"
affects: []

# Actuals (#2632)
actuals:
  tokens: 2032
  tasks: 2
  commits: 2

# Tech tracking
tech-stack:
  added: []
  patterns: []

key-files:
  created: []
  modified:
    - .planning/PROJECT.md
    - .planning/REQUIREMENTS.md
    - .planning/todos/pending/2026-09-27-decide-learning-unit-for-retyped-misspelling.md

key-decisions:
  - "D-153: Key Decisions の新しい行に、本家kiyoka/sekkaの2リスト連結（emacs/sekka-henkan.el:137）と読みキー単位の学習（emacs/sekka-jisyo.el:479-509）、D-144〜D-147の比較順、D-145の理由（RANK-F1・打鍵4→11の代償）を1行にまとめて記録した"
  - "D-154: RANK-F1と todo の『v1.2では現行の挙動を残す』という記述を、D-144導入後の正しい意味（完全一致の候補が無い綴りに限り残る。完全一致の候補がある綴りではあいまい一致の段の先頭に下がる）に訂正した。学習の単位（読み→単語）を変えない決定自体は変えていない"

patterns-established: []

requirements-completed: []  # D-154: RANK-01/RANK-02 のチェックボックス・トレーサビリティ表は本プランでは更新しない（orchestrator がフェーズ完了時にまとめて反映する）

# Coverage metadata (#1602)
coverage:
  - id: D1
    description: "PROJECT.md の Key Decisions 表に、本家Sekkaの学習単位・順位付けの調査結果と、選んだ比較順（段とfrequencyとtierの関係）およびその理由が1行で記録された（ROADMAP 成功基準3）"
    requirement: RANK-01
    verification:
      - kind: other
        ref: "grep -F でD-144/D-96/D-145/D-146/D-147/kiyoka/sekka/sekka-henkan.el:137/sekka-jisyo.el:479-509/RANK-F1/Moto/Ato/11/✓ Phase 8 の全存在と行数+1・削除行ゼロを確認（08-03-PLAN.md Task 1 verify）"
        status: pass
    human_judgment: true
    rationale: "grepは追加した行に必要な引用・決定IDが揃っているかという構造チェックのみ。本家との対比・打鍵4→11の代償が読者に正しく伝わる文章かどうかは人間のレビューが必要"
  - id: D2
    description: "RANK-F1 と todo の記述が実装（D-144/D-145）と一致するよう訂正された。RANK-01・RANK-02 の要件行・トレーサビリティ表、todo の frontmatter・Solution 節は無改変（D-154）"
    requirement: RANK-02
    verification:
      - kind: other
        ref: "grep -F / diff でRANK-F1の必須語句、todoの『では変わらない』削除・新記述の存在、RANK-01/02行とtodo frontmatter/Solutionの無改変を確認（08-03-PLAN.md Task 2 verify）"
        status: pass
    human_judgment: true
    rationale: "grep/diffは文言の存在と無改変のみを機械的に確認する。訂正後の文章がD-144/D-145の実装と意味的に一致しているかは人間のレビューが必要"

duration: 15 min
completed: 2026-09-27
status: complete
---

# Phase 8 Plan 3: 候補順位の決定を記録し、RANK-F1の記述を実装と一致させる Summary

**PROJECT.md の Key Decisions に本家調査・選んだ比較順・学習を強く効かせた理由を1行で記録し（D-153）、D-144導入で意味が変わった RANK-F1 と todo の記述を「完全一致の候補が無い綴りに限り残る」という正しい意味に訂正した（D-154）。コードは変更していない。**

## Performance

- **Duration:** 15 min
- **Started:** 2026-09-27T04:07:xx Z (08-02完了直後)
- **Completed:** 2026-09-27T04:22:38Z
- **Tasks:** 2 completed
- **Files modified:** 3

## Accomplishments
- `.planning/PROJECT.md` の Key Decisions 表に、6edc623 時点よりちょうど1行だけ追加した。追加行は本家kiyoka/sekka（`0f73ee9`）の完全一致/あいまい一致2リスト連結（`emacs/sekka-henkan.el:137`）と読みキー単位の学習（`sekka-jisyo-kakutei`、`emacs/sekka-jisyo.el:479-509`）、D-144〜D-147の比較順（D-96のfrequency>tierを置き換え）、D-145の理由（RANK-F1、打鍵4→11の代償）、実装済みテストと3層ゲートの結果（Outcome列）を記録した。既存行は1文字も変更していない
- `.planning/REQUIREMENTS.md` の RANK-F1 を、D-144のもとでの正しい意味（学習の単位は変えない。完全一致の候補が無い綴りに限り前回のあいまい候補が第1候補になる挙動が残る。完全一致の候補がある綴りではあいまい一致の段の先頭に下がる）に訂正した
- todo `2026-09-27-decide-learning-unit-for-retyped-misspelling.md` の Problem 節から「RANK-01ではこの挙動が変わらない」という誤った記述を削除し、D-144/D-145のもとでの正しい記述に置き換えた。todo は pending のまま、frontmatter と Solution 節は無改変
- RANK-01・RANK-02 の要件行・トレーサビリティ表は変更していない（要件のチェックボックス更新はフェーズ完了時に orchestrator がまとめて反映する運用のため、本プランの `update_requirements` ステップでは実施しない）

## Task Commits

Each task was committed atomically:

1. **Task 1: PROJECT.md の Key Decisions に、本家の調査結果・選んだ比較順・本家より学習を強く効かせた理由を1行で記録する（D-153 / ROADMAP 成功基準3）** - `6282c1f` (docs)
2. **Task 2: REQUIREMENTS.md の RANK-F1 と todo の記述を、D-144 のもとでの意味（完全一致の候補が無い綴りに限り現行の挙動が残る）に訂正する（D-154）** - `c45a1e7` (docs)

**Plan metadata:** このコミット（`docs(08-03): complete 08-03 plan`、次のステップで作成）

## Files Created/Modified
- `.planning/PROJECT.md` - Key Decisions 表に1行追加（D-153）。既存行は無改変
- `.planning/REQUIREMENTS.md` - RANK-F1 の文言を D-154 のもとでの意味に訂正。RANK-01/RANK-02 の行・トレーサビリティ表は無改変
- `.planning/todos/pending/2026-09-27-decide-learning-unit-for-retyped-misspelling.md` - Problem 節の誤った記述（RANK-01の影響否定）を訂正。frontmatter・Solution 節・pending配置は無改変

## Decisions Made
- D-153: Key Decisions の1行に、本家の調査結果（2リスト連結・読みキー単位の学習）と選んだ比較順（D-144〜D-147）、本家より学習を強く効かせた理由（D-145・RANK-F1）と代償（打鍵4→11）をまとめて記録した。3層テストゲートの実測件数（cargo test 330 passed／ctest 70 passed／pytest 127 collected・126 passed+1 xfailed）はOutcome列に書いた
- D-154: RANK-F1 と todo の「v1.2では現行の挙動を残す」という記述は、D-144導入前は無条件に正しかったが、D-144導入後は「完全一致の候補が無い綴りに限り」という条件付きに変わった。この意味のズレを両文書で訂正した。学習の単位を変えない決定自体（v1.2の対象外のまま）は変えていない

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None.

## D-154: 検証者向けの注記

検証時の `covered_files` に `.planning/REQUIREMENTS.md` と `.planning/PROJECT.md` を入れないこと。この2ファイルは後続フェーズ・マイルストーンが必ず触る共有プランニング文書であり、`covered_files` に入れた時点で指紋（covered_digest）が構造的に外れる（stale化）。本プランの検証は、Task 1・Task 2 の `<verify>` に書かれた grep/diff コマンド（本SUMMARY作成前に実行し、全て非ゼロ終了なしで通過を確認済み）だけで行う。

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- Phase 8（候補順位の再設計）の3プラン（08-01/08-02/08-03）が全て完了した。RANK-01・RANK-02 の要件チェックボックスとトレーサビリティ表の更新は、orchestrator によるフェーズ完了処理（`phase.complete` は呼ばない。フェーズ検証・完了はorchestratorの責務）に委ねる
- STATE.md の frontmatter は `completed_phases: 0`・`percent: 0`・`completed_plans: 3` に手動で揃えた（gsd-toolsのstate系コマンドが `completed_phases` を誤って2へ進める既知の不具合。08-01/08-02でも同様の手当てをした）。フェーズ8自体はまだ未完了（orchestratorの検証待ち）

## Self-Check: PASSED

変更ファイル3件（`.planning/PROJECT.md`、`.planning/REQUIREMENTS.md`、`.planning/todos/pending/2026-09-27-decide-learning-unit-for-retyped-misspelling.md`）の存在と、タスクコミットハッシュ（`6282c1f`、`c45a1e7`）を `git log` で確認した。Task 1・Task 2 の `<verify>` コマンドをそれぞれ再実行し、全項目が通過することを確認した。欠落なし。

---
*Phase: 08-candidate-ranking*
*Completed: 2026-09-27*
