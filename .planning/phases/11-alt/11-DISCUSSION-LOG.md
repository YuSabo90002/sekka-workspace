# Phase 11: Alt 素通しと統合検証 - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-09-29
**Phase:** 11-alt
**Areas discussed:** A. 状態ごとの Alt＋印字キー、B. Alt+Shift＋キー、C. Alt＋文字でないキーと修飾キーの重なり、D. TEST-05 の目視確認の範囲

論点4つを、推奨案と打鍵表を付けてテキストで一度に示した。ユーザーの回答は「全部推奨で良さそう」。

議論の前に示した前提: fcitx5 の Wayland フロントエンドでは、`forwardKey` しても物理的な修飾キーの状態が付くので（`PreferKeyEvent` は fcitx5 の既定値で true）、Alt を外す手段はテキストとしての確定だけになる（D-184）。

---

## A. 状態ごとの Alt＋印字キー

| Option | Description | Selected |
|--------|-------------|----------|
| 推奨表 | 空なら `d`、ローマ字 `Kanj` なら `Kanjd`、確定表示中なら `漢字d`、候補ウインドウ中なら `候補d`（いずれも1回の確定）、登録中は何もしない | ✓ |

**User's choice:** 推奨どおり（D-185）

---

## B. Alt+Shift＋キー

| Option | Description | Selected |
|--------|-------------|----------|
| S1 | Shift を効かせた文字（`Alt+Shift+d` → `D`、`Alt+Shift+;` → `:`） | ✓ |
| S2 | Shift も外す（`d`） | |
| S3 | 今までどおり Alt 付きで届ける | |

**User's choice:** S1（D-186）

---

## C. Alt＋文字でないキーと、Ctrl/Super との重なり

| Option | Description | Selected |
|--------|-------------|----------|
| N1 | 今までどおり（D-162）。確定してから Alt 付きのまま転送し、空なら未消費 | ✓ |
| N2 | 消費して捨てる | |
| N3 | 制御文字としてテキスト確定する（アプリによって結果が違う） | |

**User's choice:** N1（D-187、D-188）
**Notes:** 代償として、Vim の `:wq` のあと Alt を押したまま Enter を押すとコマンドが取り消されることを示した。

---

## D. TEST-05 の目視確認の範囲

| Option | Description | Selected |
|--------|-------------|----------|
| ROADMAP の2点＋4点 | `3dd`、`:w`、`Alt+j` の押しっぱなし、確定表示中の `Alt+d` を追加 | ✓ |

**User's choice:** 推奨どおり（D-189）

---

## Claude's Discretion

- 「印字キー」の範囲（ASCII に限るか、Unicode 化できる keysym まで広げるか）
- C ABI の形と、Alt の判定を置く層
- キーを離したときのイベントの扱い
- E2E の置き場所と分け方

## Deferred Ideas

- Alt＋文字でないキーから Alt を外すこと（fcitx5 の IME の API ではできない）
