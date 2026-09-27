---
status: diagnosed
phase: 06-standardpaths
source: [06-VERIFICATION.md]
started: 2026-09-26T15:40:58Z
updated: 2026-09-26T15:45:26Z
audit_acknowledged:
  milestone: v1.1
  at: 2026-09-27
  gap_snapshot: "diagnosed::scenarios=0"
---

## Current Test

[testing complete]

## Tests

### 1. 06-REVIEW.md CR-01（Critical, 未修正）の実害有無の確定

expected: `directories()` / `locateAll()` が例外を投げない実装であれば到達不能でフェーズゴールを脅かさない。投げうるなら try/catch を分離して修正する
result: issue
reported: "修正する"
severity: major

## Summary

total: 1
passed: 0
issues: 1
pending: 0
skipped: 0
blocked: 0

## Gaps

- gap_id: G-06-1
  truth: "resolveMasterDictionaryCandidates() で locateAll() が候補を返した後に directories() が例外を投げても、既に得た候補は保持され、searched が空になるだけに留まる"
  status: failed
  reason: "User reported: 修正する（到達可能性の確認ではなく、fcitx5 実装に依存しない防御的修正を選択）"
  severity: major
  test: 1
  root_cause: "fcitx5-sekka/src/sekkadictpath.cpp の resolveMasterDictionaryCandidates() が locateAll() と directories() を単一の try ブロックで囲み、catch 節が result.candidates と result.searched を両方 clear() する。directories() は searched 一覧（通知用の表示情報）を作るためだけの呼び出しなのに、その失敗が採用可能な候補ごと0件に格下げする（06-REVIEW.md CR-01）"
  artifacts:
    - path: "fcitx5-sekka/src/sekkadictpath.cpp"
      issue: "locateAll と directories が同一 try/catch に入っており、directories の例外で candidates まで clear される"
    - path: "fcitx5-sekka/test/sekkadictpath_test.cpp"
      issue: "locateAll 成功後に directories が投げる部分成功ケースのテストが無い（ProviderExceptionYieldsNoCandidates は paths() 自体が投げるケースのみ）"
  missing:
    - "locateAll 用と directories 用の try/catch を分離し、directories の失敗は searched を空にするだけに留める（06-REVIEW.md CR-01 の Fix 案）"
    - "catch 節のコメント（D-35 / D-105）を分離後の各ブロックの責務に合わせて更新する"
    - "directories() だけが投げる状況を再現する回帰テスト（例外注入可能なテスト用の経路が必要なら、provider が返す StandardPaths の差し替え方法を含めて検討）"
  debug_session: ".planning/phases/06-standardpaths/06-REVIEW.md#cr-01"
