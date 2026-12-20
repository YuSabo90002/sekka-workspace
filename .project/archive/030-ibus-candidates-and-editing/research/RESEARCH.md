# Research Handoff

<!-- Written by the research orchestrator and consumed by decide. -->

Phase: research
Status: complete
Intent: `.project/intent/INTENT.md`

## Dispatch

- `domain` — dispatched → `.project/research/evidence-domain.md` — IBus の表示（auxiliary text・候補表・プリエディット）の意味と、IBusLookupTable の形を IBus の仕様・ソースで確かめる
- `stack` — dispatched → `.project/research/evidence-stack.md` — zbus 5 のエンジンでの時計（async のタイマー）と IBusLookupTable の直列化の実装の形を決める
- `pitfalls` — dispatched → `.project/research/evidence-pitfalls.md` — ibus-daemon の capabilities による転送の条件と、隔離したハーネスで候補表・補助の文字を観測する方法の落とし穴
- `similar` — dispatched → `.project/research/evidence-similar.md` — 既存の IBus の日本語エンジン（ibus-skk・ibus-mozc・ibus-anthy など）がガイドやプロンプトをどこに出しているか

## Question assignments

- `` [RESEARCH] リアルタイムガイドと Ctrl-X のプロンプトを、IBus のどの表示（auxiliary text・プリエディット・候補表の上）に写すか（ROADMAP の問い） `` → `domain`, `similar`
- `` [RESEARCH] ibus-daemon は候補表（`UpdateLookupTable`）と補助の文字（`UpdateAuxiliaryText`）を、クライアントの capabilities に応じてどう転送するか。隔離したハーネスでそれを観測する方法 `` → `pitfalls`
- `` [RESEARCH] zbus のエンジンで、メソッドの呼び出しの外から時計で信号を送る形（async のタイマー、Mutex の扱い）と、E6（古い表示を送らない）の守り方 `` → `stack`
- `` [RESEARCH] IBusLookupTable の直列化の形（ページの大きさ・カーソル・ラベル・向き）と、libsekka のページを写すときの値 `` → `domain`, `stack`
