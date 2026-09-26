---
status: testing
phase: 06-standardpaths
source: [06-VERIFICATION.md]
started: 2026-09-26T15:40:58Z
updated: 2026-09-26T15:40:58Z
---

## Current Test

number: 1
name: 06-REVIEW.md CR-01（Critical, 未修正）の実害有無の確定
expected: |
  `fcitx5-sekka/src/sekkadictpath.cpp` の `resolveMasterDictionaryCandidates()` で、`sp.locateAll()` が候補を返した後に
  `sp.directories()` が例外を投げる経路が、サポート対象の fcitx5（5.1.13 以降）で到達不能であることを確認する
  （`directories()` がファイルシステムに触れない getter で、`locateAll()` が非throwの存在確認だけを使う）。
  到達しうると判明した場合は、06-REVIEW.md の Fix 案（`locateAll` 用と `directories` 用の try/catch を分離）を実装する。
awaiting: user response

## Tests

### 1. 06-REVIEW.md CR-01（Critical, 未修正）の実害有無の確定
expected: `directories()` / `locateAll()` が例外を投げない実装であれば到達不能でフェーズゴールを脅かさない。投げうるなら try/catch を分離して修正する
result: [pending]

## Summary

total: 1
passed: 0
issues: 0
pending: 1
skipped: 0
blocked: 0

## Gaps
