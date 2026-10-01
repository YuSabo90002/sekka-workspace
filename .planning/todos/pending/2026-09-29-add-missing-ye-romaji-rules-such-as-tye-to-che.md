---
created: 2026-09-29T13:09:20.324Z
title: Add missing -ye romaji rules such as tye to che
area: general
severity: major
resolves_phase: 13
files:

  - libsekka/src/romaji.rs:296
  - libsekka/src/romaji.rs:395-400
  - libsekka/src/kana_romaji.rs:90-93

audit_acknowledged:
  milestone: v1.3
  at: 2026-10-01
---

## Problem

ユーザー報告（2026-09-29、Phase 10 の実機 UAT 中）: `tye` を打っても「ちぇ」に変換されない。

調べると、ローマ字→かなの規則表（`libsekka/src/romaji.rs` の `rule!` 群）に「〜ぇ」の拗音の系列がまとめて欠けている。
`cha/chu/cho`・`tya/tyu/tyo` はあるが、次の規則が1本も無い（grep で 0 件）:

- `che` / `tye` / `cye` → ちぇ
- `she` / `sye` → しぇ
- `je` / `jye` / `zye` → じぇ
- `dye` → ぢぇ

`thi` / `dhi` はある。一方、逆向きの `libsekka/src/kana_romaji.rs:93` には `("ちぇ", "che")` があり、かな→ローマ字（あいまい検索のローマ字化で使う）の側だけが「ちぇ」を知っている。つまり辞書側の索引は ちぇ を che として持つのに、入力側は che/tye を ちぇ にできない非対称になっている。

## Solution

TBD。進め方の案:

1. 本家 kiyoka/sekka のローマ字表（SKK 準拠）で上の各綴りがどう扱われているかを先に調べ、比較を示す（本家は判断材料で、準拠は必須ではない）。
2. 欠けている規則を `romaji.rs` に足し、`convert()` の単体テストを追加する。`tye` の途中状態（`ty` がバッファに残る）とほかの規則の前方一致が壊れないことも確かめる。
3. `kana_romaji.rs` の逆表と対になっているか（しぇ・じぇ・ぢぇ の逆向きがあるか）を合わせて確かめる。
4. 既存の E2E に影響しないことを3層ゲートで確認する。
