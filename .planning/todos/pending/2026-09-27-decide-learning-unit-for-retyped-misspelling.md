---
created: 2026-09-27T03:00:00.000Z
title: Decide whether a retyped misspelling should surface the previously chosen fuzzy candidate first
area: general
severity: minor
files:

  - libsekka/src/candidate.rs
  - libsekka/src/dictionary/user_dict.rs

audit_acknowledged:
  milestone: v1.2
  at: 2026-09-27
---

## Problem

打ち間違いの綴りをもう一度打つと、前回あいまい一致で選んだ候補が（本来の読みの候補より）上に来る
（`2026-09-27-check-fuzzy-learned-candidate-outranking-exact-reading.md` の症状1）。
便利とも誤りとも言える挙動。v1.2 の RANK-01（Phase 8 の D-144: 完全一致をあいまい一致より常に上へ）のもとでは、この挙動は打ち間違いの綴りに完全一致の候補が無い場合に限り残る。完全一致の候補がある綴りでは、前回選んだあいまい候補は完全一致の候補の後ろ（あいまい一致の段の先頭、D-145）に下がる（以前の記述は RANK-01 の影響を見落としていたので D-154 で訂正した）。
変えるには学習の単位を「読み → 単語」から「入力綴り → 単語」へ変える必要がある。

v1.2 では学習の単位を変えない（ユーザー判断、2026-09-27、REQUIREMENTS.md の RANK-F1）。「現行の挙動を残す」の意味は、上記のとおり D-154 で読み替えた。

## Solution

TBD。本家 `emacs/sekka-jisyo.el:479-509`（`sekka-jisyo-kakutei`）の学習キーの単位を確認し、
入力綴り単位の学習にする利点・欠点（ユーザー辞書フォーマットの変更を伴う）を比較して決める。
