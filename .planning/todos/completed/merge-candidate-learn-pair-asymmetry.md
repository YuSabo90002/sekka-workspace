---
id: merge-candidate-learn-pair-asymmetry
created: 2026-09-22
source: code-review-01.4
severity: info
status: completed
suggested_phase: 4
origin: "01.4-REVIEW.md IN-01（01.2-REVIEW.md IN-01 の再確認・未解消）"
completed: 2026-09-26
completed_in: 05-06
---

# `merge_candidate` の重複除去で `learn_pair` だけ先勝ちなのが未文書

## 問題

`libsekka/src/context.rs:71-88` の `merge_candidate` は、同じ表記の候補を
複数の辞書から拾ったときに統合するが、フィールドごとに規則が違う:

| フィールド | 統合規則 |
|---|---|
| `frequency` | 最大値を採る |
| `score` | 最大値を採る |
| `learn_pair` | **先勝ち**（最初に `Some` になったものを保持） |

この非対称性はコード上に**理由が書かれていない**。

## なぜ気にするか

`learn_pair` は「この候補を確定したとき、どの読み・語の組をユーザー辞書へ
記録するか」という**来歴**（D-32 / D-33）である。先勝ちが正しいのは
「最初に候補を生成した辞書引きの読みが、記録すべき読みである」という前提が
あるからだが、その前提が書かれていないため、将来 `frequency` に合わせて
「後勝ち」や「マージ」に変える改変が入りうる。そうなると記録される読みが
ずれ、学習が効かない／別の読みに記録されるという形で表面化する。

## 直し方の方針

コードを変える必要はない。`merge_candidate` に、なぜ `learn_pair` だけ
先勝ちなのか（＝最初の辞書引きの読みが記録対象として正しい）を doc コメントで
明記する。あわせて `specs/001-fcitx5-sekka-impl/data-model.md` の
`Candidate.learn_pair` の行にも同じ規則を1行足すと、仕様側からも縛れる。

**Phase 4 で学習の永続化を検証する際、記録される読みの正しさを確認する
文脈で併せて処理するのが自然。**

## 決着（Phase 5 / Folded Todo）

コードは変えず、`libsekka/src/context.rs` の `merge_candidate` の doc コメントと
`specs/001-fcitx5-sekka-impl/data-model.md` の `Candidate.learn_pair` 行の2箇所に、
フィールドごとの統合規則（`frequency`/`score`は最大値、`learn_pair`は先勝ち）と
`learn_pair`だけ先勝ちである理由（最初に候補を生成した辞書引きの読みが記録対象
として正しい）を書いた。`suggested_phase`は4だったが Phase 4 では処理されず、
本フェーズ（Phase 5、fcitx5統合・設定）のドメインとは無関係なまま、ユーザー判断
により05-06で取り込んだ。
