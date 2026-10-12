# Phase 14: ローマ字の負債整理 - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-10-11
**Phase:** 14-ローマ字の負債整理
**Areas discussed:** ROMA-09 xyi/lyi/vyi, ROMA-08 本番関数の出し方, ROMA-07 到達テストの形（3論点を1問で提示し、ユーザーは「お勧めで進める」と回答）

---

## ROMA-09 xyi/lyi/vyi

| Option | Description | Selected |
|--------|-------------|----------|
| 直す（Mozc に寄せる） | `xyi`/`lyi`→ぃ、`vyi`→う゛ぃ を足す。Mozc は持つ、本家は規則なし | ✓（推奨として採用） |
| 現状を固定 | `xゐ`/`lゐ`/`vゐ` を期待値として固定（IN-03 の Fix） | |

**User's choice:** お勧めで進める
**Notes:** 提示時に ROMA-09 の推奨を明示していなかったため、CONTEXT.md では「直す」を推奨として採った（ゐ が紛れる誤出力を残さない、既存規則の出力は不変、Mozc 実測あり）。名指し外の `fyi`/`cyi`/`qyi` は現状固定（D-214）。

## ROMA-08 本番関数の出し方

| Option | Description | Selected |
|--------|-------------|----------|
| `romaji.rs` の自由関数へ移す | `context.rs` の呼び出し4箇所を置き換え | ✓ |
| メソッドを pub(crate) に | 使わない `self` が残る | |
| `SekkaContext` 経由のテスト | `context.rs` 無変更だが語幹・送りを別々に検証できない | |

**User's choice:** お勧めで進める

## ROMA-07 到達テストの形

| Option | Description | Selected |
|--------|-------------|----------|
| `libsekka/tests/` の新規統合テスト | ゆゑ を含む小辞書で `Yuwe` のあいまい候補を確認 | ✓ |
| `kana_romaji.rs` の単体テストのみ | `kana_to_hepburn("ゆゑ")`=`yuwe` だけ固定 | （補助として可） |

**User's choice:** お勧めで進める

## Claude's Discretion

- 自由関数の名前・位置、統合テストの辞書の用意の仕方とファイル名、プラン分割

## Deferred Ideas

- `cyi`/`fyi`/`qyi`、`xye`/`lye`、`vya` 系 — ROMA-F 系
- 逆表の向き・欠落 — ROMA-F2、`wha`/`whu`/`ye` — ROMA-F1
