# Phase 13: ローマ字規則の補完 - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-10-03
**Phase:** 13-ローマ字規則の補完
**Areas discussed:** `wi`/`we` の変更の告知, 小文字の英単語の第1候補の変化

規則の出力表（R1〜R5）は milestone 開始時に決定済みのため聞き直さず、D-205〜D-210 として引き直した。

---

## `wi`/`we` の変更の告知

| Option | Description | Selected |
|--------|-------------|----------|
| (a) 書かない | Phase 12 の VERIFICATION に影響なし | |
| (b) libsekka README の「更新の注意（v1.4）」に1項目 | Phase 12 の covered_files を stale にし、milestone close で override が1回要る | |
| (c) fcitx5-sekka/README.md・.en.md の「操作」の節に短く書く | 利用者が読む README。Phase 12 の covered_files 外 | ✓ |

**User's choice:** おすすめ（c）
**Notes:** D-211

---

## 小文字の英単語の第1候補の変化

| Option | Description | Selected |
|--------|-------------|----------|
| 受け入れる | `java`/`live`/`video` が Ctrl-J でひらがな第1候補になる。英単語の特別扱いはしない | ✓ |
| 避ける | 英単語の特別扱いが要る | |

**User's choice:** 第1候補が変わることを受け入れる
**Notes:** D-212。E2E で `java` を1件固定するのは Claude の推奨どおり

---

## Claude's Discretion

- 規則の置き場所・コメント、スナップショットの持ち方、ヴ合成の実装、テスト3形の網羅範囲、E2E のファイル名、プラン分割

## Deferred Ideas

- ROMA-F1（`wha`/`whu`/`ye`）、ROMA-F2（逆表の非対称）、`c` 行・`cye`、`ゔ`（U+3094）
