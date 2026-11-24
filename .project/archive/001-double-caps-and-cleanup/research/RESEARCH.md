# Research Handoff

Phase: research
Status: complete
Intent: `.project/intent/INTENT.md`

## Dispatch

- `domain` — dispatched → `.project/research/evidence-domain.md` — SC1・E1〜E6 の規則（語幹が「完成したかな」を1文字以上作るかの判定、単独 n・促音・n' の扱い）を、SKK 各実装の挙動と現行 `romaji.rs` に照らして確かめる
- `stack` — dispatched → `.project/research/evidence-stack.md` — SC6 の辞書規模の再生成と RSS 実測が、このマシンでオフラインに行えるかを確かめる
- `pitfalls` — dispatched → `.project/research/evidence-pitfalls.md` — SC1〜SC4・SC9・SC10 の E2E を Path の検証 sidecar で隔離を保って回す手順と、その失敗のしかた（鮮度チェック、隔離漏れ、計時の揺れ）を確かめる
- `similar` — skipped → none — 類似製品（SKK の4実装と本家 kiyoka/sekka）の比較は define で一次ソースを読んで済ませており、残る問いは domain が持つ

## Question assignments

- `` [RESEARCH] `e2e/` の pytest を Path の検証 sidecar で、隔離を保ったまま回す具体的な手順（ビルド・環境変数・所要時間）。 `` → `pitfalls`
- `` [RESEARCH] `romaji.rs` で「完成したかなが1文字以上か」を判定する最小の方法（既存の `romaji_to_kana`／バッファ判定の再利用で足りるか）。 `` → `domain`
- `[RESEARCH] SKK-JISYO.L からの辞書再生成と RSS 計測が、このマシンでオフラインで行えるか。` → `stack`
