# Phase 16: リアルタイムガイド - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-10-11
**Phase:** 16-realtime-guide
**Areas discussed:** 30秒が過ぎたときの消え方、30秒を戻す Ctrl-J、止める条件、30秒のテスト

議論は打鍵の表を使ってテキストで行った。ユーザーの回答は「全部推奨どおりで」。

---

## ① 30秒が過ぎたときの消え方

| Option | Description | Selected |
|--------|-------------|----------|
| 案A: 打鍵したときに判定 | 30秒を過ぎても、次のキーを打つまでガイドが残る | |
| 案B: fcitx5 のタイマーで消す | 30秒の時点で、打鍵が無くても消える（本家 `sekka.el:863`・`:1085-1093` と同じ） | ✓ |

**User's choice:** 案B（D-229）

---

## ② 30秒を戻す「Ctrl-J」

| Option | Description | Selected |
|--------|-------------|----------|
| トリガーキーが届いたら、消費されたかどうかに関係なく戻す | 変換・選び直し・素通し・`/` だけの保留・登録の内側のすべてで戻す（本家 `sekka.el:847-870` と同じ） | ✓ |

**User's choice:** 推奨どおり（D-230）

---

## ③ Ctrl-G とフォーカス喪失以外の止め方

| Option | Description | Selected |
|--------|-------------|----------|
| IM の切替・明示リセットでも止める | `sekka_context_reset` を通る。カーソルが離れたら止めるという本家の考え方に近い | ✓ |
| Esc や `q` による選び直しの取り消しでは止めない | 本家が止めるのは C-g だけ。止めるキーを Ctrl-G の1つにそろえる | ✓ |

**User's choice:** 推奨どおり（D-231）

---

## ④ 30秒の打ち切りのテスト

| Option | Description | Selected |
|--------|-------------|----------|
| a: E2E で実時間で31秒待つ1本 | pytest が約31秒延びる | ✓ |
| b: 環境変数で秒数を短くする | 隠し設定を1つ作ることになる（モードレス優先の方針に触れる） | |

**User's choice:** 案a（D-233）。libsekka は、時刻を差し替えられる内部の口を通して単体テストで固定する。

---

## Claude's Discretion

- `[ ]` を付ける場所、C ABI の形
- 期限を持つ側と時計の差し替え口の形
- Capability による auxUp の組み方
- 1件に絞るか、キャッシュするか
- GUIDE-05 の計測方法
- README に書くかどうか
- プランの分け方

## Deferred Ideas

なし。pending の todo 3件はキーワードで一致しただけで範囲外のため、取り込まなかった。
