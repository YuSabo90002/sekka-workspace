# Research Handoff

<!-- Written by the research orchestrator and consumed by decide. -->

Phase: research
Status: complete
Intent: `.project/intent/INTENT.md`

## Dispatch

- `domain` — dispatched → `.project/research/evidence-domain.md` — IBus の `ForwardKeyEvent` の意味と引数、IBusText の属性（登録中の語の下線とカーソル）、`org.freedesktop.Notifications` の仕様を IBus と freedesktop の仕様・ソースで確かめる
- `stack` — dispatched → `.project/research/evidence-stack.md` — 設定の置き場所と形式（ファイルか GSettings か、書式と crate）と読み直しの仕方、zbus 5 でセッションバスへ通知を送る実装の形を、移行の手間とあわせて比べる
- `pitfalls` — dispatched → `.project/research/evidence-pitfalls.md` — `ForwardKeyEvent` の届き方の違い（Wayland・X11・端末）、通知のサーバーが無いときの時間切れ、隔離したハーネスで ForwardKeyEvent と通知を観測する方法の落とし穴と、今のコードですでに起きている失敗
- `similar` — dispatched → `.project/research/evidence-similar.md` — 既存の IBus の日本語エンジン（ibus-skk・ibus-mozc・ibus-anthy など）が設定・通知・単語登録の表示・キーの送り返しをどう扱っているか

## Question assignments

- `` [RESEARCH] 設定の置き場所と形式（設定ファイルか GSettings か、パス、書式）と、次のフォーカスでの読み直しの仕方（ROADMAP の問い） `` → `stack`, `similar`
- `` [RESEARCH] エラーの通知の手段（`org.freedesktop.Notifications` をエンジンからどう送るか、セッションバスへの接続、サーバーが無いときの時間切れ）（ROADMAP の問い） `` → `domain`, `stack`, `pitfalls`
- `` [RESEARCH] `ForwardKeyEvent` の引数（keyval・keycode・state）と、ibus-daemon・クライアントでの届き方。隔離したハーネスでそれを観測する方法 `` → `domain`, `pitfalls`, `similar`
- `` [RESEARCH] 登録中の表示（語のプリエディットの区切りの下線とカーソル、候補の上の1行）を IBusText の属性でどう作るか。登録中の候補表 `` → `domain`, `similar`
