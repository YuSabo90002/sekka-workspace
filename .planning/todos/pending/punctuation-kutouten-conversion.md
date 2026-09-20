---
id: punctuation-kutouten-conversion
created: 2026-09-20
source: user-observation
resolves_phase:
severity: minor
status: pending
---

# `,` / `.` を読点「、」句点「。」へ変換するか

## 現状（実測）

fcitx5-sekka / libsekka は `,` と `.` を**非文字キー**として扱い、`、`/`。` へ変換せず
そのまま転送する。確定表示状態で押すと「語を1回コミットして生の ASCII を転送」になる。

C ABI プローブでの実測（`Nihongo` → `Ctrl-J` → 検証キー）:

| キー | consumed | poll_output | preedit | take_forward_key |
|---|---|---|---|---|
| `,` (0x2c) | 1 | 日本語 | (empty) | 1 |
| `.` (0x2e) | 1 | 日本語 | (empty) | 1 |

この挙動は 01.2-03 の C ABI テストで固定済み。

## 本家調査の結果（2026-09-20）

kiyoka/sekka の master（Pure Emacs Lisp 版）を確認した範囲では、
**ローマ字変換テーブルに `、`/`。` は存在しない**。

- `emacs/sekka-roman-lib.el`: `、` と `。` の出現が **0 件**。テーブルは
  `sekka-kana->roman-alist-short` / `-long`（かな→ローマ字）で、ローマ字→かなの
  ハッシュはこれを反転して作られる。かな側に句読点のキーが無い以上、`.` から
  `。` は生成されえない
- `emacs/sekka.el:236` の `("." . ">")` は日本語106/英語USキーボードの配列変換であって
  句読点変換ではない
- `emacs/sekka.el` の `sekka-select-mode-map` は ASCII 0〜127 を既定で
  `sekka-kakutei-and-self-insert`（確定してそのキーを再入力）に割り当てており、
  `,`(0x2c) と `.`(0x2e) は上書きリストに無いため素の ASCII が self-insert される

→ この範囲では**現行実装は本家準拠**。

## 未解決（要追加調査）

ユーザーが https://www.youtube.com/watch?v=xVgO1JoOKAs の石火の日本語入力デモを見た
限りでは `.` が日本語の句読点に変換できているように見える、との報告。
上記の調査と食い違うため、次のいずれかの可能性が残る:

1. デモが Ruby サーバ版（v1.x / v2.x 時代。`lib/sekka/roman-lib.nnd`）で、当時の
   ローマ字テーブルには句読点が入っていた。**このファイルの中身は未確認**
   （`gh api` の base64 デコードと `curl` の両方で取得に失敗した）
2. デモが sekka.el 以外のクライアント（sekka-vim / yasekka 等）で、そちらに独自の
   句読点テーブルがある
3. 辞書（SKK-JISYO 由来）側のエントリで実現されている
4. 単にデモ画面の日本語文中の `。` を見間違えた

## 次にやること

- v2.0.1 の `lib/sekka/roman-lib.nnd` を取得して `、`/`。` の有無を確認する
  （`git clone --depth 1 --branch v2.0.1` が確実）
- 変換すべきと判明した場合、libsekka のローマ字テーブルに追加し、
  01.2-03 が固定した C ABI テストの期待値も合わせて更新する
  （現在は `take_forward_key == 1` を期待している）

## 判断

ユーザーの意向: **今回のマイルストーンでは修正しない**（2026-09-20）。
