---
id: select-candidate-unbounded-loop
created: 2026-09-20
source: code-review-01.2
severity: minor
status: pending
suggested_phase: 2
origin: "01.2-REVIEW.md WR-02"
---

# `sekka_context_select_candidate` に状態ガードとループ上限が無い

## 問題

`libsekka/src/capi.rs:674-692`:

```rust
let count = ctx.ctx.get_candidates().len() as i32;   // ← state を見ていない
if index < count {
    while ctx.ctx.get_candidate_index() != index {   // ← 上限なし
        if ctx.ctx.get_candidate_index() < index { ctx.ctx.next_candidate(); }
        else { ctx.ctx.prev_candidate(); }
    }
}
```

`next_candidate()` / `prev_candidate()` は `state != Selecting` なら**何もせず return** する。
したがって「`candidates` が非空」かつ「`state != Selecting`」なら index が永久に動かず、
**fcitx5 全体がフリーズする**。

## 現状は到達不能（実測で確認、2026-09-20）

`convert_and_stage` は候補を `mem::take` で `last_commit.candidates` へ移し、関数を抜ける前に
必ず `candidates.clear(); candidate_index = -1; state = Input` にする。
`state = Converting` と非空 `candidates` が同時に成り立つのは**関数内の一瞬だけ**で
FFI 境界をまたがない。全状態で `select_candidate(0)` を呼ぶプローブ（15秒タイムアウト）でも
ハングしなかった:

| 状態 | count | index | 結果 |
|---|---|---|---|
| 入力中 (Input) | 0 | -1 | 即 return |
| 確定表示状態 | 0 | -1 | 即 return |
| 選び直し (Selecting) | 295 | 0 | 正常に戻る |

さらに `fcitx5-sekka/*.cpp` から**この関数を呼んでいる箇所は1つもない**（宣言のみ）。

## それでも直す理由

不変条件がコードに書かれておらず、将来 C++ 側が候補ウィンドウのクリック選択で呼び始めた
瞬間に踏む。`state == Selecting` の1行ガード、またはループ上限（`count` 回で打ち切り）を
足すだけで閉じられる。
