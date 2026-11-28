# Research Handoff

Phase: research
Status: complete
Intent: `.project/intent/INTENT.md`

## Dispatch

- `domain` — skipped → none — 製品の新しい挙動を足さない milestone で、領域知識の問いが無い
- `stack` — dispatched → `.project/research/evidence-stack.md` — E2E を GitHub Actions のランナーで回せるか（fcitx5・dbus の用意、隔離、所要時間、フル辞書）を確かめる
- `pitfalls` — dispatched → `.project/research/evidence-pitfalls.md` — ガイドのテストが E2E の同時実行で落ちる原因と再現手順を、隔離ハーネスで実測して確かめる
- `similar` — skipped → none — 類似製品の比較で答えられる問いが無い

## Question assignments

- `` [RESEARCH] `test_CtrlJで変換した後に打つとauxUpに日本語のガイドが出る` が E2E 全体の同時実行で落ちる原因（タイミング、共有の一時ディレクトリ、DBus のシグナルの取りこぼしなど）と、再現の手順。 `` → `pitfalls`
- `[RESEARCH] E2E を GitHub Actions で回せるか（fcitx5・dbus の用意、隔離、所要時間、フル辞書の扱い）。結果をもとに decide でユーザーが載せるかを裁定する。` → `stack`
