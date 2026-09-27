# Phase 8: 候補順位の再設計（学習が完全一致を追い越さない） - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-09-27
**Phase:** 08-候補順位の再設計（学習が完全一致を追い越さない）
**Areas discussed:** 曖昧候補の中での学習, 重複マージ時の頻度, 回帰テストの層と実機確認

**提示した前提:** full 辞書の実測。`Ato` の候補は456件（tier 0 が10件、tier 1 が446件）。元は tier 1 の index 348。現行の比較順は D-96（我々の決定）で、本家は exact/approx の2リストを連結する（research/FEATURES.md）。

**Todo の取り込み:** `check-fuzzy-learned-candidate-outranking-exact-reading` を取り込んだ。`decide-learning-unit-for-retyped-misspelling`（RANK-F1）は取り込まなかった。単語登録・BackSpace・worktree の3件は、範囲外として選択肢から外した。

---

## 曖昧候補の中での学習

| Option | Description | Selected |
|--------|-------------|----------|
| (a) 曖昧内でも学習を効かせる | group→tier→頻度→score。学習した曖昧候補は曖昧グループの先頭に出る。RANK-F1 の現行挙動を残せる唯一の案。打鍵列: 後 4打鍵 / 元 11打鍵 | ✓ |
| (b) 曖昧内では学習を無視 | 頻度は tier0 の中でだけ比べる。元は348番目のまま（353打鍵） | |
| (c) 本家どおり読みキーの中だけ | 頻度は同じ読みキーの中でだけ比べる。この例では (b) と同じ結果 | |

**User's choice:** (a)

| Option | Description | Selected |
|--------|-------------|----------|
| 完全一致/曖昧の2段で比べる | group→段→頻度→tier→score。学習した tier2 の候補が、未学習の tier1 の候補を越える | ✓ |
| tier を厳密に先に比べる | group→tier→頻度→score。tier2 の候補は、学習しても tier1 の後ろに残る | |

**User's choice:** 完全一致/曖昧の2段で比べる

---

## 重複マージ時の頻度

| Option | Description | Selected |
|--------|-------------|----------|
| 同じ段から来た頻度だけ畳む | 完全一致の候補は、完全一致の経路の頻度だけを持つ。tier は最小値。learn_pair は first-wins | ✓ |
| 現行の max のまま | 別の読みでの学習が、同じ表記の完全一致候補を押し上げる（例: Kado→角 のあとの Kaku） | |

**User's choice:** 同じ段から来た頻度だけ畳む

---

## 回帰テストの層と実機確認

| Option | Description | Selected |
|--------|-------------|----------|
| cargo + 専用ミニ辞書の E2E | cargo の単体・context テストに加え、あと/もと だけの新しい小辞書で E2E を1本足す。既存フィクスチャは触らない | ✓ |
| cargo test だけ | 変更は libsekka に閉じるので cargo で十分と見なす | |
| 上記 + full辞書で手動UAT | 隔離 fcitx5 + full 辞書で目視確認もする | |

**User's choice:** cargo + 専用ミニ辞書の E2E

| Option | Description | Selected |
|--------|-------------|----------|
| 学習なしの並びは1件も動かさない | 学習の無いテストの期待値が変わったら止まる。書き換えてよいのは D-96 前提のテストだけで、理由付きで記録する | ✓ |
| 期待値が動いたら全件止まる | D-96 前提のテストを含め、書き換える前に毎回相談する | |

**User's choice:** 学習なしの並びは1件も動かさない

---

## Claude's Discretion

- 段の比較の書き方
- `merge_candidate` で、より低い段の候補が後から来た場合の扱い（置き換えるか、`debug_assert` か）
- 新しい E2E のファイル名と小辞書の語

## Deferred Ideas

- 学習の単位を入力綴りに変える（RANK-F1）。意味の訂正だけを D-154 で行う
- SymSpell 層の件数上限と、tier 1 の中の並べ方
