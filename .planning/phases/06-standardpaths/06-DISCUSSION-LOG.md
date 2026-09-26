# Phase 6: 辞書パスのStandardPaths探索化 - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-09-26
**Phase:** 6-辞書パスのStandardPaths探索化
**Areas discussed:** 旧既定値の扱い(PATH-05), 探索とCR-01の衝突, 設定UIでの空欄の見せ方

提示したが選ばれなかった論点: 見つからない時の通知文面（→ Claude's Discretion）

---

## 旧既定値の扱い(PATH-05)

| Option | Description | Selected |
|--------|-------------|----------|
| 完全一致なら未指定扱い (推奨) | 旧既定値と完全一致する値は空と同じに扱い常に探索。通常ディストロでも XDG_DATA_HOME 優先が効く | ✓ |
| 一致かつファイル無しの時だけ探索 | NixOS 等でだけ探索。通常ディストロの v1.0 利用者は XDG_DATA_HOME に置いても黙って無視される | |
| 起動時に conf を空へ書き換え | 移行処理で sekka.conf を書き直す。ユーザー設定を勝手に書き換える | |
| 指定パスが無ければ探索へfallback | PATH-04 に反し、打ち間違いが隠れる | |

**User's choice:** 完全一致なら未指定扱い

| Option | Description | Selected |
|--------|-------------|----------|
| メモリ上だけ空にする (推奨) | conf は書かず、UI には空欄が出て次の保存で自然に空になる | ✓ |
| 表示は旧値のまま | UI には旧パスが出続け、明示指定に見えて実際は探索という食い違いが残る | |

**User's choice:** メモリ上だけ空にする

---

## 探索とCR-01の衝突

| Option | Description | Selected |
|--------|-------------|----------|
| 飛ばして次候補＋通知 (推奨) | locateAll で優先順に走査し、書き込み可能な候補は拒否通知を出して飛ばす | ✓ |
| 拒否して辞書なし | 明示指定と同じ扱い。最優先候補が拒否されたらマスター辞書なし | |
| 黙って飛ばす | ログのみ、通知なし | |

**User's choice:** 飛ばして次候補＋通知

| Option | Description | Selected |
|--------|-------------|----------|
| 同じく飛ばして次候補＋通知 (推奨) | 開けない・壊れているも同列に扱い、使える最初の候補を読む | ✓ |
| 書き込み可能だけ飛ばす | 実際に開いて失敗したものはそこで止めて辞書なし | |

**User's choice:** 同じく飛ばして次候補＋通知

---

## 設定UIでの空欄の見せ方

| Option | Description | Selected |
|--------|-------------|----------|
| ツールチップで説明 (推奨) | ToolTipAnnotation を両辞書の項目に付け、ja.po に訳を足す | ✓ |
| ラベルに追記 | 項目名に「（空欄で自動）」を入れる | |
| UIは変えない | Phase 7 の README に任せる | |

**User's choice:** ツールチップで説明

---

## Claude's Discretion

- 見つからない時の通知本文に載せる探索場所の範囲（ログは全候補、通知は簡潔に。SC4 は満たす）
- 複数候補を飛ばしたときの通知の重複抑止
- 読み込んだ辞書パスのログ出力
- `userDirectory(PkgData)` が空になった場合の扱い
- 探索タイミング（openDictionaries 呼び出し時のみ、監視なし）

## Deferred Ideas

- 設定UIに現在読み込んでいる辞書パスを表示する
