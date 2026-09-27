---
created: 2026-09-27T01:38:34.560Z
title: Check fuzzy-learned candidate outranking exact reading against original Sekka
area: general
severity: minor
files:
  - libsekka/src/candidate.rs:107-127
  - libsekka/src/dictionary/user_dict.rs
---

## Problem

曖昧検索（fuzzy）で本来の読みと異なる候補を選択した後、再度同じ読みを入力すると、
ユーザー辞書に学習された「読みの違う」候補が、本来の読み（完全一致）の候補より上位に並ぶ。

前提条件: ユーザー辞書にはその誤った読みの候補だけが登録されていて、本来の読みを持つ
漢字の選択頻度は 0。

ユーザーの所感: 違和感がある。ただし本家 Sekka（kiyoka/sekka）と同一仕様なら許容しうる。
→ 本家の挙動と一致しているかを確認したい。

原因の見当（2026-09-27 時点のコード）: `sort_candidates` の比較順が
1. group rank → 2. frequency（降順）→ 3. tier（完全一致=0 / SymSpell=1 / JW<1.0=2）→ 4. score
となっており、**frequency が tier より先**。コメントには「学習済み候補がグループ内で勝つ
既存挙動を維持するため（D-07/Phase 01.4, D-96）」とある。つまり fuzzy で拾った tier 1/2 の
候補でも、頻度 ≥1 なら頻度 0 の tier 0（完全一致）候補を追い越す。これは我々の決定
（D-07/D-96）であり、本家由来かは未確認。

## Solution

TBD。まず調査:
1. 本家 kiyoka/sekka でのソート順を確認する（ユーザー辞書の学習頻度と、読みの一致度 /
   Jaro-Winkler スコアのどちらを優先するか。学習がキー＝入力ローマ字単位か、読み単位か）。
   本家では学習結果が「入力した綴り → 選んだ単語」に紐付くなら、同じ綴りの再入力で
   学習候補が先頭に来るのは本家仕様と言える可能性がある。
2. 本家と同一ならそのまま（説明を D-07 近辺に明記）。異なる／違和感を解消したいなら、
   例えば「tier 0（完全一致）を frequency より優先」「学習の効果を tier 内に限定」
   「fuzzy 経由の学習は記録しない/弱める」などを比較して決定する。
3. どちらにしても `candidate.rs` のソート規則テスト（sorting_with_combined_conditions 等）に
   このケースを追加する。
