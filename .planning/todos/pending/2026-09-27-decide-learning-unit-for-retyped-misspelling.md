---
created: 2026-09-27T03:00:00.000Z
title: Decide whether a retyped misspelling should surface the previously chosen fuzzy candidate first
area: general
severity: minor
files:
  - libsekka/src/candidate.rs
  - libsekka/src/dictionary/user_dict.rs
---

## Problem

打ち間違いの綴りをもう一度打つと、前回あいまい一致で選んだ候補が（本来の読みの候補より）上に来る
（`2026-09-27-check-fuzzy-learned-candidate-outranking-exact-reading.md` の症状1）。
便利とも誤りとも言える挙動。v1.2 の RANK-01（完全一致をあいまい一致より常に上へ）では変わらない。
変えるには学習の単位を「読み → 単語」から「入力綴り → 単語」へ変える必要がある。

v1.2 では現行の挙動を残す（ユーザー判断、2026-09-27、REQUIREMENTS.md の RANK-F1）。

## Solution

TBD。本家 `emacs/sekka-jisyo.el:479-509`（`sekka-jisyo-kakutei`）の学習キーの単位を確認し、
入力綴り単位の学習にする利点・欠点（ユーザー辞書フォーマットの変更を伴う）を比較して決める。
