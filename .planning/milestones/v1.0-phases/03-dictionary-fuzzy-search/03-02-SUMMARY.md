---
phase: 03-dictionary-fuzzy-search
plan: 02
subsystem: testing
tags: [pytest, e2e, jaro-winkler, fuzzy-search, dictionary, xfail]

# Dependency graph
requires:
  - phase: 03-01
    provides: "fulldict_db / sekka_session_factory fixture（フル辞書をロードするセッション生成）"
provides:
  - "D-83の6類型のタイプミスベクタ（転置/訓令式/撥音重複/脱落/途中停止/現状失敗）を実機E2Eとして固めたe2e/test_fuzzy_search.py"
  - "D-84の2段粒度（第1候補等値判定 / 上位5件包含判定）の実装パターン"
  - "D-82（訓令式ローマ字の不到達）を`xfail(strict=True)`で機械的に可視化した赤いベクタ。03-05がこれを緑へ反転させる"
affects: [03-05, 03-06]

# Actuals (#2632)
actuals:
  tokens: 2116
  tasks: 2
  commits: 2

# Commit ledger (#3968) — measured via git rev-list --count against the base recorded below.
commits: 2
plan_head_before: b9af1f1a97034c23f9c38c726ebf72b0e1637100

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "D-84の2段粒度: 誤りが明らかな綴りは`_ctrl_j_preedit`（第1候補等値判定）、正しい語になりうる綴りは`_reselect_candidates`（上位5件包含判定）という private ヘルパーの使い分け"
    - "意図的な赤ベクタは`xfail(strict=True)`で固定し、コメントだけに頼らない（修正が入って緑になったことを機械的に検知できる）"

key-files:
  created:
    - e2e/test_fuzzy_search.py
  modified: []

key-decisions:
  - "実機観測はすべて03-CONTEXT.md §Ⅰの実測値と一致したため、Rust層とfcitx5層の差分記録は不要だった（食い違いなし）"
  - "6本すべてに`@pytest.mark.fulldict` `@pytest.mark.slow`を付け、既存のミニ辞書E2Eとfixture解決・期待値ともに無関係のまま維持した（D-77継承）"

patterns-established:
  - "第1候補を縛る判定と上位5件包含の判定をベクタの性質（誤りが明らかか、正しい語になりうるか）で使い分ける設計は、打鍵数を増やす方向の修正を呼び込まないための構造的な防御（D-84/D-89止まる条件③）"

requirements-completed: []  # FR-011はshared-idゲート（03-05/03-06も宣言）で0/1 readyのため書き戻さず

coverage:
  - id: D1
    description: "誤りが明らかな綴り4件（Nihogno/Kanzi/Nihonngo/Konnitiha）が第1候補の等値判定で固まり、Konnitihaだけがxfail(strict=True)として赤いまま記録されている"
    requirement: "FR-011"
    verification:
      - kind: e2e
        ref: "e2e/test_fuzzy_search.py（pytest test_fuzzy_search.py -ra）— 3 passed, 1 xfailed"
        status: pass
    human_judgment: false
  - id: D2
    description: "正しい語になりうる綴り2件（Henka/Shizengengos）が選び直しモード候補列の上位5件包含判定で固まっている"
    requirement: "FR-011"
    verification:
      - kind: e2e
        ref: "e2e/test_fuzzy_search.py（pytest test_fuzzy_search.py -ra）— 5 passed, 1 xfailed（ファイル全体）"
        status: pass
    human_judgment: false
  - id: D3
    description: "本家由来のcargo testベクタ（JW 3件・かな→正準ヘボン 5件）とミニ辞書E2E 66件の期待値が一切変わっていない"
    verification:
      - kind: unit
        ref: "cargo test --lib fuzzy — 10 passed"
        status: pass
      - kind: unit
        ref: "cargo test --lib kana_romaji — 7 passed"
        status: pass
      - kind: e2e
        ref: "pytest -m 'not fulldict' -ra — 66 passed, 8 deselected"
        status: pass
    human_judgment: false

duration: single-session
completed: 2026-09-23
status: complete
---

# Phase 3 Plan 2: D-83の6類型タイプミスベクタをD-84の2段粒度で固めたSummary

**フル辞書を載せた隔離fcitx5の実機で、D-83の6類型（転置/訓令式/撥音重複/脱落/途中停止/現状失敗）すべてを観測するE2E `e2e/test_fuzzy_search.py`（6本）を新設し、訓令式`Konnitiha`だけを`xfail(strict=True)`の赤いベクタとして03-05へ渡した**

## Performance

- **Duration:** single-session
- **Tasks:** 2
- **Files modified:** 1（e2e/test_fuzzy_search.py 新規）

## Accomplishments
- `_ctrl_j_preedit`ヘルパーで、誤りが明らかな4ベクタ（`Nihogno`→日本語、`Kanzi`→漢字、`Nihonngo`→日本語、`Konnitiha`→今日は）をCtrl-J直後のプリエディット第1候補の**等値**判定で固定
- `Konnitiha`のテストに`@pytest.mark.xfail(strict=True, ...)`を付け、D-82（訓令式ローマ字の不到達）を機械的に可視化される赤いベクタとして意図的に残した
- `_reselect_candidates`ヘルパーで、正しい語になりうる2ベクタ（`Henka`→変換、`Shizengengos`→自然言語処理）を再Ctrl-Jの選び直しモード候補列の**上位5件**包含判定で固定（第1候補は縛らない、D-84/D-89止まる条件③）
- D-48（確定表示状態では候補0件）の確認を`_reselect_candidates`内に組み込み、専用テストに分離しなかった
- 全6本の実機観測値が03-CONTEXT.md §Ⅰの実測表と完全に一致することを確認した（Rust層とfcitx5層の食い違いは無し）
- 本家由来の`cargo test`ベクタ（JW 3件・かな→正準ヘボン 5件）とミニ辞書E2E 66件が期待値無変更で全緑のままであることを確認した

## Task Commits

Each task was committed atomically:

1. **Task 1: 誤りが明らかな綴り4件を第1候補で固める（D-84第1段）** - `63e8ad6` (feat)
2. **Task 2: 正しい語になりうる綴り2件を上位5件で固める（D-84第2段）** - `7414c7d` (feat)

## Files Created/Modified
- `e2e/test_fuzzy_search.py` - D-83の6類型のタイプミスベクタをD-84の2段粒度で固めたE2E（新規、6本）

## Decisions Made
- 実機観測値が03-CONTEXT.md §Ⅰの実測とすべて一致したため、Rust層/fcitx5層の差分記録は発生しなかった
- 6本すべて`@pytest.mark.fulldict` `@pytest.mark.slow`を付け、`sekka_session_factory(dict_path=fulldict_db)`（03-01が新設）だけを使い、独自にfcitx5を起動しなかった（T-03-02-04のmitigation）

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
None

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- `Konnitiha`のxfail(strict=True)が03-05の完了条件（このテストがXPASSで失敗し、xfailを外す修正が入ること）として機能する形で存在している
- D-83の6類型すべてが実機E2Eとして揃い、03-06（FR-005/FR-010/FR-011/FR-015の集約）が参照できる状態になった
- FR-011はshared-idゲート（03-05/03-06も宣言）により0/1 readyのため、本プランでは`requirements.mark-complete`を実行していない。03-05/03-06の完了を待つ

---
*Phase: 03-dictionary-fuzzy-search*
*Completed: 2026-09-23*

## Self-Check: PASSED

- FOUND: e2e/test_fuzzy_search.py
- FOUND commit: 63e8ad6
- FOUND commit: 7414c7d
