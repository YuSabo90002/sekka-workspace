# Phase 12: MRU 学習 - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-10-02
**Phase:** 12-MRU 学習
**Areas discussed:** 移行前の旧辞書の退避

提示した灰色の領域は4つ（移行前の旧辞書の退避／移行が失敗したとき／dump の3列目の意味／実機確認の範囲）。ユーザーは「移行前の旧辞書の退避」だけを選んだ。

---

## 移行前の旧辞書の退避

| Option | Description | Selected |
|--------|-------------|----------|
| 自動で退避する (Recommended) | 旧形式のエントリを見つけたときだけ、移行の Batch の前に辞書を別名で保存する。新形式では何もしない。README に戻し方を1段落 | |
| 退避しない、README だけ | コードは増やさず、README に「更新前に user-dict.db をコピーしておく」と書く | ✓ |

**User's choice:** 退避しない、README だけ

| Option | Description | Selected |
|--------|-------------|----------|
| ログに1行だけ (Recommended) | 移行したときだけ「旧形式 N キーを移行した」とログに書く。通知は出さない | |
| 何も出さない | README の記述だけ。ログにも残らない | ✓ |
| デスクトップ通知も出す | notifications 任意依存（D-105）で一度だけ知らせる。C ABI の変更が要る | |

**User's choice:** 何も出さない

---

## Claude's Discretion

ユーザーが選ばなかった3領域は研究案で書くことを提示し、了承された。

- 移行の書き込み失敗 → `open` を `BackendError` にして既存の辞書エラー通知経路へ
- 旧形式を `dump` したときの3列目は 0、`--help` に1行
- 実機確認は隔離 fcitx5 の E2E と UAT（プラン案 12-05）

## Deferred Ideas

- 移行前の自動退避、移行のログ／通知（いずれも不採用として記録）
