# Phase 2: コア変換フロー検証 - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-09-19
**Phase:** 02-コア変換フロー検証（派生: 01.1-操作モデルを本家Sekka準拠に変更）
**Areas discussed:** 検証ハーネスの形, 変換・確定の挙動（途中で本家Sekka仕様を確認し全面見直し）

---

## 検証ハーネスの形

| 質問 | 選択肢 | 選択 |
|------|--------|------|
| E2Eスクリプトの残し方 | リポジトリにコミット / scratchpadで使い捨て / おまかせ | リポジトリにコミット |
| 実装言語・形式 | Python+pytest / Python単体スクリプト / シェル+dbus-send | Python+pytest |
| 配置 | メタリポの e2e/ / fcitx5-sekka/test/e2e/ | メタリポの e2e/ |
| 観測点 | 候補リストも検証（UpdateClientSideUI） / コミット文字列のみ | 候補リストも検証 |

---

## 変換・確定の挙動

### 当初の回答（spec.md 前提。後に見直し）

| 質問 | 選択肢 | 選択 |
|------|--------|------|
| 漢字モードで辞書0件のとき | 即コミット(spec) / ひらがな候補を表示(現状) | 即コミット → **撤回** |
| 全小文字+Ctrl-J | 候補表示してEnter待ち(spec) / 即コミット | 候補表示 → **撤回** |
| 選択中に選択キー以外の文字キー | 現候補を確定して入力継続 / 握りつぶす / 検証後に決める | 現候補を確定して入力継続（本家とも一致） |
| 変換前のEnter | ひらがな確定 / 現状維持 / ローマ字のまま | 回答せず。ユーザー: 「石火自体の仕様を確認する」 |

**Notes:** kiyoka/sekka（commit 0f73ee9）の README・DESIGN・doc/Sekka.Emacs.md・emacs/sekka.el・sekka-henkan.el を確認。本家は Ctrl-J で第1候補を即確定、確定直後の再Ctrl-Jで候補選択モード、候補は常にひらがな/カタカナ/英字を含む、選択キーは Ctrl-J/Ctrl-N/Space・Ctrl-P・Enter・Ctrl-G/q と判明し、spec.md と乖離。ユーザー: 「0件即コミット・全小文字候補表示も含めて見直しする」。

### 見直し後

| 質問 | 選択肢 | 選択 |
|------|--------|------|
| Ctrl-J の基本モデル | 本家準拠（即確定+再Ctrl-J） / fcitx5流（現状） / 折衷（プリエディットに第1候補） | 本家準拠 |
| スコープ | Phase 2 の前に新フェーズ挿入 / Phase 2 を拡張 / 次マイルストーンへ | 新フェーズ挿入（Phase 1.1） |
| ローマ字入力中の表示 | プリエディットに溜める / 平文で直接入力(SurroundingText) / 両対応 | プリエディット（用語説明の後に「1で良い」） |
| 候補の中身と並び | 本家どおり / 並びだけ本家 / 現状 | 本家どおり |
| 選択モードのキー | 本家+Esc / 本家完全一致 / spec維持 | 本家+Esc |
| 選び直しの有効範囲 | 確定直後の次のキーだけ / 本家どおり(カーソルが語末にある間) | 確定直後の次のキーだけ |
| 未変換時の非文字キー | ローマ字のまま確定しキーも通す / Enterだけひらがな確定 | ローマ字のまま確定しキーも通す |
| 入力中のEsc | ローマ字のまま確定しEscも通す / プリエディットを消す(現状) | ローマ字のまま確定しEscも通す |
| 選択モードの q | 取消(本家) / 確定して入力継続 | 取消 |
| 直接切替キー(Ctrl-A/U/I/K/L/E) | 入れる / 後回し | 入れる |
| 選び直し中の表示 | プリエディット+候補ウィンドウ / プリエディットのみ | プリエディット+候補ウィンドウ |
| 反映方法の確認 | ROADMAPに1.1挿入・Phase 2基準更新・PROJECT.md例外追記 | この内容で進める |

---

## Claude's Discretion

- Phase 2 で使う辞書（テスト用ミニ辞書 or フル辞書）
- SC-001 遅延の計測方法
- 仕様と実装の食い違い時の扱い（1.1 CONTEXT と改訂 spec.md を正とする）
- 確定語の削除手段（deleteSurroundingText / BackSpace forward）ほか 1.1 の実装詳細

## Deferred Ideas

- 本家の未採用機能: リアルタイム候補表示、sticky-shift、Esc-J、数字+単位変換、`/` 区切り、`=` フレーズ検索、Ctrl-R 語彙登録、Space 変換キー、カーソル位置ベースの選び直し、完全モードレス入力
