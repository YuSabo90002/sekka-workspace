---
created: 2026-09-28T13:08:47.754Z
title: Switch candidate learning from frequency count to MRU (move-to-front)
area: general
severity: minor
resolves_phase: 12
files:

  - libsekka/src/dictionary/user_dict.rs:160-230
  - libsekka/src/candidate.rs:150-162
  - libsekka/src/context.rs:116-145

audit_acknowledged:
  milestone: v1.3
  at: 2026-10-01
---

## Problem

ユーザー判断（2026-09-28、Phase 10 discuss 中）: 「将来的にMRUにする」。

現状の学習は頻度カウント方式（D-36 / D-40、v1.0 Phase 01.4）。候補を確定するたびに
`UserDict::record_selection` が（読み, 語）の frequency を +1 し、`sort_candidates` が
`group_rank → 段（完全一致/あいまい一致）→ frequency 降順 → tier → score` で並べる
（D-144〜D-147、v1.2 Phase 8）。そのため「赤化を5回選んだあと石火を1回選ぶ」と石火は
2番目のままになる。

本家 kiyoka/sekka は MRU: 確定した語をその読みキーの候補列の先頭へ移すだけで回数は数えない
（`emacs/sekka-jisyo.el:479-509` の `sekka-jisyo-kakutei`）。単語登録も候補列の先頭へ挿入する
（`sekka-jisyo.el:600-612`）。

## Solution

TBD。検討事項:

- Phase 10 の決定（K1）で、単語登録は「その読みの最大頻度＋1＝先頭へ移す」独立プリミティブとして
  `UserDict` に切り出される予定。MRU 化では通常学習（`record_selection` の +1）をこの
  プリミティブへ置き換える形にし、登録側は変えずに済ませる。
- 既存ユーザー辞書の frequency データの移行（そのまま順位として解釈できるか、変換が要るか）。
- D-144〜D-147（段を frequency より先に比べる、重複マージの頻度は同じ段からだけ畳む）との整合。
- D-145（あいまい一致の段の中でも学習順で並べる）を MRU でどう表現するか。関連 todo:
  `2026-09-27-decide-learning-unit-for-retyped-misspelling.md`。
- D-40（ユーザー辞書は選んだ語だけの疎オーバーレイ、本家との意図的な差）を維持するかどうか。
