---
created: 2026-09-27T01:38:34.560Z
title: Stop learned fuzzy candidates outranking exact-reading candidates (check original Sekka)
area: general
severity: major
resolves_phase: 8
files:
  - libsekka/src/candidate.rs:107-127
  - libsekka/src/context.rs:70-105
  - libsekka/src/dictionary/user_dict.rs
---

## Problem

曖昧検索（fuzzy）で拾った候補を一度選択して学習すると、以後その候補が、入力に
完全一致する読みの候補より上位に並ぶ。入力した綴りと学習時の綴りが違っても起きる。

報告された2つの症状（同じ原因と見ている）:

1. **同じ綴りの再入力**（最初の報告, minor 相当）: fuzzy で本来の読みと異なる候補を選んだ後、
   同じ読みを再入力すると、ユーザー辞書にある誤った読みの候補が、本来の読みの候補
   （選択頻度0）より上に来る。
2. **別の綴りでも優先される**（2件目の報告, major）: `Moto` と入力して `元` を選択した後、
   `Ato` と入力すると `後` ではなく `元` が優先される。
   ユーザーの表現: 「入力文字列に寄らずユーザー辞書優先度が変化している」。

ユーザー辞書の頻度は読み単位で記録されている（`user_dict.rs` の `record_selection` は
reading → word に紐付け）。したがって「元」の頻度は「もと」の読みにだけ付くはずで、
単語単位で全体に効いているわけではない。見立て:
`あと` と `もと` は1文字違い（編集距離1）なので、`Ato` の曖昧検索（SymSpell, tier 1）で
「もと → 元（頻度1）」が候補に入る。

`sort_candidates`（`candidate.rs:116`）の比較順は
1. group rank → 2. frequency（降順）→ 3. tier（完全一致=0 / SymSpell=1 / JW<1.0=2）→ 4. score
で、**frequency が tier より先**。そのため tier 1 の `元`（頻度1）が tier 0 の `後`（頻度0）を
追い越す。コメントには「学習済み候補がグループ内で勝つ既存挙動を維持するため
（D-07/Phase 01.4, D-96）」とある。これは我々の決定で、本家由来かは未確認。
さらに `context.rs:70-105` の重複候補マージは frequency を最大値で畳むため、同じ表記が
複数経路から来た場合は頻度が引き継がれる点にも注意。

※ `あと/もと` が SymSpell の距離1で拾われているかは未検証。
`libsekka/examples/inspect-candidates.rs` で `ato` の候補と tier を出して確認すること。

## Solution

TBD。調査と決定:
1. 上の見立てを `inspect-candidates` で確認する（`元` の tier と frequency を確認）。
2. 本家 kiyoka/sekka を確認する。学習（ユーザー辞書の頻度）と読みの一致度 / Jaro-Winkler
   スコアのどちらが優先か。学習が「入力した綴り → 単語」単位か「読み → 単語」単位か。
   曖昧一致の候補にも学習による昇格を効かせているか。
3. 案を比較して決定する（決定は D-番号で記録）:
   - (a) tier を frequency より先にする。完全一致は常に曖昧一致より上で、学習の効果は
     tier 内に限る。
   - (b) 頻度が効くのは tier 0 のみにし、fuzzy 経由の候補は頻度を無視する。
   - (c) 学習キーを「入力綴り → 単語」にする。症状2は消えるが、症状1（同じ綴りの再入力）は
     残る。
   症状2は (a)(b) で解消する。症状1を残すかは本家との一致次第。
4. `candidate.rs` のソート規則テスト（sorting_with_combined_conditions 等）と、
   context レベルのテスト（Moto→元 を学習した後、Ato の先頭が 後 になること）を追加する。
