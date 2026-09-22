---
id: punctuation-kutouten-conversion
created: 2026-09-20
source: user-observation
severity: major
status: resolved
kind: divergence-from-upstream
suggested_phase: 01.3
resolved: 2026-09-22
resolved_in: 01.3-ascii-punctuation-conversion
---

# `,` / `.` を辞書経由で「、」「。」に変換できない（本家との乖離・確認済み）

## 結論

**本家 kiyoka/sekka では `.` → `。`、`,` → `、` の変換ができる。我々の実装ではできない。**
ユーザーが石火の日本語入力デモ（https://www.youtube.com/watch?v=xVgO1JoOKAs）で
観察した挙動は正しい。

## 機構（本家）

ローマ字変換テーブル経由**ではない**。**辞書引き**で実現されている。

`data/SKK-JISYO.L.201501` に ASCII 記号そのものをキーとするエントリがある:

```
, /，/、/
. /．/・/。/…;.../
```

Emacs 版では `sekka-select-mode-map` が ASCII 0〜127 を既定で
`sekka-kakutei-and-self-insert` に割り当てているため、`.` はバッファに素の ASCII として
self-insert される。その `.` の上で Ctrl-J を押すと、キー `"."` で辞書が引かれ
`．` `・` `。` `…` が候補として出る。学習も効く
（`emacs/sekka-tests.el:894` に `(sekka-jisyo-kakutei "." "。")` のテストがある）。

## 我々の実装（C ABI プローブで実測、2026-09-20）

`,` / `.` は libsekka が**非文字キー**として扱い、ローマ字バッファに入らない。

空の状態から:

| 入力 | consumed | commit | preedit | forward | cand |
|---|---|---|---|---|---|
| `.` (0x2e) | **0** | (none) | (empty) | 0 | 0 |
| 続けて `Ctrl-J` | 0 | (none) | (empty) | 0 | 0 |
| `,` (0x2c) | **0** | (none) | (empty) | 0 | 0 |

`consumed=0` なのでアプリへ素通りし、バッファに残らない。**Ctrl-J で変換する機会が
そもそも存在しない。**

確定表示状態で押した場合も同様に「語をコミットして生の ASCII を転送」になる
（`take_forward_key=1`）。この挙動は 01.2-03 の C ABI テストで固定済み。

我々の `master-dict.db` は同じ SKK-JISYO.L から生成しているので、**辞書側には
エントリが入っている**はず（未確認、要検証）。足りないのは入力層の扱いだけの可能性が高い。

## 調査経緯の訂正

2026-09-20 の最初の調査で「本家も `,`/`.` を生のまま転送するので現行実装は本家準拠」と
結論したが、これは**誤り**だった。`sekka-select-mode-map` のキーマップ層だけを見て、
その先の**辞書引き層**を見ていなかった。`emacs/sekka-roman-lib.el` に `、`/`。` が
0 件だったことを「変換しない根拠」と誤読したもので、実際はローマ字テーブルではなく
辞書がこの変換を担っている。

## 次にやること

1. 我々の `master-dict.db` にキー `.` / `,` のエントリが実在するか確認する
   （`libsekka/bin/sekka-dict-tool.rs` の parse_skk_line が ASCII キー行を
   取り込んでいるか。取りこぼしていればそこも修正対象）
2. `,` / `.`（および本家が同様に扱う他の ASCII 記号）をローマ字バッファに
   受け入れるよう入力層を変更する。どこまでの記号を対象にするかは本家の
   `sekka-select-mode-map` の上書きリスト（`C-m` `C-g` `q` `C-a` `C-p` `C-n`
   `SPC` `C-u` `C-i` `C-k` `C-l` `C-e` `C-r` とトリガーキー）の裏返しで決まる
3. **01.2-03 が固定した C ABI テストの期待値を更新する**。現在は確定表示状態の
   `,` / `.` について `take_forward_key == 1`（転送）を期待しているが、
   文字キー扱いに変えるなら `forward=0` かつ preedit に入る形になる
4. D-12 の「文字キー / 非文字キー」の定義そのものを見直す必要がある。
   `01.2-CONTEXT.md` と `spec.md` FR-003 / `data-model.md` の記述も連動する

## 判断

**Phase 01.3 として独立させた（2026-09-20）。** Phase 2（コア変換フロー検証）の discuss で
扱いを検討した結果、Phase 2 には組み入れないことにした。理由は、この修正が D-12 の
「文字キー / 非文字キー」定義そのものの変更であり、`spec.md` FR-003・`data-model.md`・
01.2-03 が固定したばかりの C ABI テスト期待値まで連動するため。Phase 2 は「仕様どおりか」を
測る E2E ハーネスを作るフェーズなので、その最中に仕様が動くと物差しを作りながら目盛りを
動かすことになる。ROADMAP の Phase 01.3 を参照。

## 解決

Phase 01.3（01.3-01〜01.3-03）で「次にやること」4項目すべてが決着した。

1. **`master-dict.db` のエントリ実在確認** — 01.3 のディスカッションで解決済み。
   `master-dict.db` にキー `.`（`．・。…`）と `,`（`，、`）が実在することを grep で
   確認し、`parse_skk_line` も ASCII キー行を取りこぼしていないことをコードで確認した
   （D-30、ROADMAP Phase 01.3 の成功基準2は本ディスカッションで充足済みと確認）。
2. **入力層の変更範囲** — D-20 で確定し、01.3-01-PLAN.md で実装した。受け入れる ASCII
   記号の範囲は「本家 `sekka-select-mode-map` の上書きリストの裏返し」ではなく、本家
   `sekka-skip-chars`（`emacs/sekka.el:122`）から本家で別の変換分岐を持つ文字
   （`=` `` ` `` `+`）を除いた集合（`.` `,` `@` `:` `!` `[` `]` `?` `;` `'` `-` と
   `0`-`9`）と判明・確定した。
3. **C ABI テスト期待値の更新** — D-29 で対象を特定し、01.3-01-PLAN.md / 01.3-02-PLAN.md
   で実施した。`libsekka/src/capi.rs` の確定表示状態・入力中の記号・数字キーのテストを
   新しい分類（`forward=0`、preedit に入る）へ反転した。
4. **D-12 の「文字キー / 非文字キー」定義の見直し** — D-28 で「D-12 は変えず分類だけ
   変える」と確定した。確定表示状態のコミット規則（D-12）はそのままに、記号・数字を
   文字キー側へ再分類することで対応した。仕様書（`spec.md` FR-003 / `data-model.md` /
   `contracts/libsekka-capi.md`）の改訂は本プラン（01.3-03）で実施した。
