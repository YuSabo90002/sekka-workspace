# Research Handoff

<!-- Written by the research orchestrator and consumed by decide. -->

Phase: research
Status: complete
Intent: `.project/intent/INTENT.md`

## Dispatch

- `domain` — dispatched → `.project/research/evidence-domain.md` — IBus のエンジンが受け取るキー（keyval・keycode・state）と、fcitx5 の正規化との違い。キーの写像の置き場所（libsekka に関数を足すか）を決める材料
- `stack` — dispatched → `.project/research/evidence-stack.md` — 実装の言語と IBus へのつなぎ方（libibus の FFI・zbus・C）の比較と、手確認の NixOS の仮想環境に手元の ibus-sekka を入れる Nix の組み方
- `pitfalls` — dispatched → `.project/research/evidence-pitfalls.md` — 隔離した ibus-daemon（自前の dbus-daemon・専用の HOME/XDG・DISPLAY なし）で打鍵して読み取れるか、並列にしたときの干渉、CI のコンテナ・ランナー
- `similar` — dispatched → `.project/research/evidence-similar.md` — 既存の IBus のエンジン（akaza・librush・ibus-skk・ibus-mozc・ibus-anthy など）のつなぎ方とテストのやり方

## Question assignments

- `[RESEARCH] 実装の言語と IBus へのつなぎ方（Rust で libsekka を rlib でリンクし (a) libibus を FFI で呼ぶ（前例 akaza）か` → `stack`, `similar`
- `[RESEARCH] 隔離した ibus-daemon にエンジンを登録して打鍵し、プリエディットと確定を読み取れるか。テストごとの隔離で` → `pitfalls`, `similar`
- `[RESEARCH] IBus の keyval・state を libsekka のキーに直す処理の置き場所（libsekka に関数を足すか）` → `domain`
- `[RESEARCH] 手確認の NixOS の仮想環境に、手元の ibus-sekka を入れる最小の Nix の組み方` → `stack`
