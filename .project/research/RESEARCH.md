# Research Handoff

<!-- Written by the research orchestrator and consumed by decide. -->

Phase: research
Status: complete
Intent: `.project/intent/INTENT.md`

## Dispatch

- `domain` — dispatched → `.project/research/evidence-domain.md` — あいまい一致・補完の候補の並べ方の先行例（本家 sekka、ddskk、Mozc、SymSpell・編集距離の重み付けの文献）を、辞書に頻度が無い条件で調べる
- `stack` — dispatched → `.project/research/evidence-stack.md` — 並べ方の候補を libsekka の作業コピー（scratch）に試作し、フル辞書で5語の順位・候補の多重集合・既存 E2E の第1候補・遅延を実測する
- `pitfalls` — dispatched → `.project/research/evidence-pitfalls.md` — 並べ方の変更が既存のテスト（単体・E2E）・学習（D-191）・完全一致の無い入力の第1候補・ヒント・遅延と RSS に与える影響を、今のコードとテストから洗い出す
- `similar` — skipped → none — 比べる製品（本家 sekka・ddskk・Mozc）の並べ方は domain の問いに含めた。別の dimension に割る問いが無い

## Question assignments

- `[RESEARCH] あいまい一致の段の中で、SC1・SC2 を満たし SC4 を壊さない並べ方の基準は何か。候補: ローマ字どうしの編集距離・Jaro-Winkler、読みの前方一致（入力の末尾に足した形のキー）を先にする、置き換え・挿入・削除の種類で重みを変える、ほかの IME（ddskk・Mozc・本家 sekka）のあいまい・予測の並べ方。` → `domain`, `stack`
- `` [RESEARCH] 選んだ基準で、5語の順位、既存の E2E が固定する第1候補、フル辞書の遅延（`test_full_dict_latency.py`）がどうなるか。 `` → `stack`, `pitfalls`
