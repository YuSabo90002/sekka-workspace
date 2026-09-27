# Phase 7: 検証とドキュメント更新 - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-09-27
**Phase:** 07-検証とドキュメント更新
**Areas discussed:** TEST-01 の一時prefixの作り方, E2Eにする範囲（申し送り分）, TEST-02 の確かめ方, 文書の更新範囲

論点選択の質問に対するユーザーの回答は「おすすめ」だった。そこで4論点すべてについて推奨案を示し、ユーザーが論点ごとに選んだ（全論点で推奨案が選ばれた）。

---

## TEST-01 の一時prefixの作り方

| Option | Description | Selected |
|--------|-------------|----------|
| A: パッケージ相当prefix | 一時prefixにアドオン定義2つとミニ辞書（0444）を置き、XDG_DATA_DIRS はその prefix だけ。DictionaryPath の行は書かない | ✓ |
| B: 辞書だけのprefixを先頭に足す | XDG_DATA_DIRS = 一時prefix:.sekka-prefix/share:fcitx5。軽いが要件文の「一時prefixだけ」から外れる | |

**User's choice:** A（推奨）

---

## E2Eにする範囲（申し送り分）

| Option | Description | Selected |
|--------|-------------|----------|
| 4件すべて | D-127 見つからない通知、PATH-05 旧既定値、PATH-07 SetConfig で空→探索、PATH-03 0444優先／0644飛ばし | ✓ |
| TEST-01/02 だけ | 要件文の最小。申し送りは単体テストのまま持ち越す | |
| TEST-01/02 ＋ PATH-03 だけ | SC の「0444 の条件」に直結する分だけ足す | |

**User's choice:** 4件すべて（推奨）

---

## TEST-02 の確かめ方

| Option | Description | Selected |
|--------|-------------|----------|
| A: 再起動＋ファイル位置 | 作られた場所を確認し、学習→SIGTERM再起動→第1候補の入れ替わりが残る | ✓ |
| B: 再起動のみ | ファイル位置は見ない。作られた場所の取り違えを検出できない | |
| C: dump で中身確認 | A に加え sekka-dict-tool dump で学習頻度を確認 | |

**User's choice:** A（推奨）。XDG_DATA_HOME 未設定（USER-02）は D-46(2) と衝突するので E2E にせず、既存 GTest で担保する

---

## 文書の更新範囲

| Option | Description | Selected |
|--------|-------------|----------|
| A: 辞書パスに触れる箇所すべて | fcitx5-sekka README 日英（設定表＋探索の節）、libsekka README の dump 例、spec.md FR-004/005・quickstart.md・research.md | ✓ |
| B: READMEだけ厚く、specは最小 | spec.md FR-004 に追記するだけ | |
| C: A ＋ NixOS 専用の節 | Nix パッケージが無いので手順が実際には辿れない | |

**User's choice:** A（推奨）。NixOS は1〜2文に留める

---

## Claude's Discretion

- ハーネス拡張の形とテストファイルの分け方
- 2つの辞書の区別に使うフィクスチャ
- 旧既定値の文字列の出どころ（直書きにするか、ソースの定数から読むか）
- TEST-02 のマスター辞書を明示パスで指すか探索させるか
- 相対 XDG_DATA_HOME のケース（E2E にしなくてよい）
- README の節の配置と形式

## Deferred Ideas

- 辞書パスに関係しない v1.0 由来の文書ドリフト（Backlog のまま）
- NixOS での導入手順（Nix パッケージを作るマイルストーンで扱う）
