---
created: 2026-10-03T12:56:46.928Z
title: Typing "we" yields ゑ instead of うぇ
area: general
severity: major
files:
  - libsekka/src/romaji.rs:341
  - libsekka/src/romaji.rs:727
  - libsekka/src/kana_romaji.rs:175
  - libsekka/src/roman_index.rs:31
---

## Problem

ユーザー報告（2026-10-03、原文）: 「[we]が[ゑ]になって[うぇ]にならない」

D-206（v1.4 Phase 13, `.planning/milestones/v1.4-phases/13-romaji/13-CONTEXT.md`）で
入力側ローマ字表は `we` → 「うぇ」に変更済み（`romaji.rs:341` の `rule!("we", "うぇ")`、
旧かなは `wye` → 「ゑ」、`CHANGED_RULES` テストあり）。この変更は v0.5.0 タグに含まれる。
それでも実使用で「we」が「ゑ」になる。

捕捉時点の未検証の仮説:
1. 逆方向の表 `kana_romaji.rs:175` が本家どおり `("ゑ", "we")` のままで、
   romaji index（`roman_index.rs` が `kana_to_hepburn` で作る）では「ゑ」の読みが `we`、
   「うぇ」は `u`+`e` = `ue` になる。ローマ字のまま辞書を引く経路（romaji index / fuzzy）で
   `we` が「ゑ」読みの見出しに当たり、それが候補・表示に出ている可能性。
2. 実デスクトップで動いている fcitx5-sekka / libsekka が D-206 以前のビルドのまま。
3. 学習（ユーザー辞書）に過去の「ゑ」確定が残っていて先頭に出ている。

どの場面（未変換表示か、変換候補か、確定結果か）で「ゑ」が出るかは未確認。

## Solution

TBD。まず再現場面を特定する（未変換バッファの表示か、変換後の候補か）。
- 表示の段階で「ゑ」→ 仮説2（インストール済みバージョン）を確認。
- 変換候補で「ゑ」→ 仮説1。romaji index 側の `ゑ`/`ゐ` の扱いを D-206 と整合させるか
  （入力表と逆表の非対称をどう扱うか）を決める。本家 kiyoka/sekka の挙動を比較材料に示す。
