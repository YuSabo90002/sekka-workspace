# Research Handoff

Phase: research
Status: complete
Intent: `.project/intent/INTENT.md`

## Dispatch

- `domain` — dispatched → `.project/research/evidence-domain.md` — TSF の文書（auxUp に当たる表示の置き場所、表示属性と composition の中の文字、`ITfCandidateListUIElement`・UILess のアプリでの扱い、`GetTextExt` の位置）を一次資料で確かめる
- `stack` — skipped → none — 実装言語・windows crate・GDI の候補ウィンドウ・プロセス構成は program の SYNTHESIS と M023 で決着しており、INTENT に stack の問いが無い
- `pitfalls` — skipped → none — INTENT の RESEARCH の問いはガイドの置き場所だけで、故障の型を問う問いが無い（タイマーと非同期の edit session の取り違えは E8 で縛り、plan の task で扱う）
- `similar` — dispatched → `.project/research/evidence-similar.md` — CorvusSKK・Mozc・SampleIME（と手元の azooKey-Windows・PIME・windows-chewing-tsf・libIME2）がリアルタイムのガイドや登録の読みとプロンプトに当たる表示をどこに出し、UILess のアプリでどう扱うかを実際のコードで比べる

## Question assignments

- `` [RESEARCH] fcitx5 の auxUp に当たるもの（リアルタイムのガイド、M025 の単語登録の読みとプロンプト）を TSF でどこに出すか（候補ウィンドウと同じ自前のポップアップか、composition の中で表示属性を分けるか、両方か）。CorvusSKK・Mozc・SampleIME の扱いと、UILess のアプリでの扱いを比べて決める。 `` → `domain`, `similar`
