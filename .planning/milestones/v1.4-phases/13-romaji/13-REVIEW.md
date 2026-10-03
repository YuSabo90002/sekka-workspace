---
phase: 13-romaji
reviewed: 2026-10-03T00:00:00Z
depth: standard
files_reviewed: 6
files_reviewed_list:
  - e2e/test_romaji_rules.py
  - fcitx5-sekka/README.en.md
  - fcitx5-sekka/README.md
  - libsekka/src/candidate.rs
  - libsekka/src/conversion.rs
  - libsekka/src/romaji.rs
findings:
  critical: 0
  warning: 1
  info: 3
  total: 4
status: issues_found
---

# Phase 13: コードレビュー報告

**Reviewed:** 2026-10-03
**Depth:** standard
**Files Reviewed:** 6
**Status:** issues_found

## Summary

Phase 13（ローマ字規則の補完）の変更を、`diff_base`（`04298dd^`）以降の差分を中心に、呼び出し先（`context.rs` の `romaji_to_kana`・`build_candidate_list`、`kana_romaji.rs`、`fuzzy.rs`）まで追って確かめた。`libsekka` の `cargo test --offline` は全件緑（438 + 21）。

規則表の本体は正しい。次の点を、ソースと照らして確かめた。

- 追加規則は 46 本で、入力綴りの重複は無い。`rule_map` が後勝ちで規則を黙って落とす危険（D-209）は、一意性のテストで塞がれている。
- `try_convert` と `is_strictly_convertible` は本体を触っていない。前方一致の広がりによる中間状態の変化（`cye`→`cyえ`、`wha`→`wは`、`ye`→`yえ`、`tha`→`tは`）は、トレースして期待値と合った。
- 「う゛」は U+3046 U+309B で統一されていて、U+3094 や U+3099 は混ざらない。`hiragana_to_katakana` の置換は +0x60 のシフトより前にかかる。U+309B は U+3041〜U+3093 の外なので二重変換も起きない。
- 呼び出しは `katakana_candidate` だけに閉じていて、ひらがな候補と読み（`reading`）は2文字形のまま保たれる。
- 送りあり（`kaTye`・`kaVa`）では、語幹と送りが別々に `romaji_to_kana` へ渡るので、規則が境界をまたがない。
- E2E のコードポイントは実測で確認した。リテラル中の「う゛」は U+3046 U+309B、「ヴ」は U+30F4、「ウ゛」は U+30A6 U+309B で、意図どおり。

BLOCKER 級の欠陥は見つからなかった。残るのはテストの頑健さ1件と、持ち越しに関わる情報3件。

## Warnings

### WR-01: E2E の字形定数がリテラルで書かれ、ファイル冒頭の取り決めと食い違う

**File:** `e2e/test_romaji_rules.py:12-13, 33-38`
**Issue:** モジュールの docstring は、U+3046 U+309B・U+309B・U+30F4 が見た目で区別できないので「このファイルでは `\\u` エスケープで書く」と宣言している。しかし `_VAIORIN_HIRAGANA`・`_VAIORIN_KATAKANA`・`_UNCOMPOSED_KATAKANA_VU` の3定数は生のリテラルである。エスケープを使っているのは `java` のテストの2つの期待値（137-138行）だけ。

現時点のコードポイントは正しいが、この3つは次の2点で壊れやすい。

- 間隔つき濁点 U+309B は NFKC で「空白＋U+3099」に正規化される。「ヴ」も NFD にかかると U+30A6 U+3099 に割れる。エディタや整形ツールが正規化をかけると、定数が黙って別の文字列になる。
- そうなると `_VAIORIN_KATAKANA in candidates` が偽になる。逆に `_UNCOMPOSED_KATAKANA_VU` が壊れると、否定側の assert（95行）が常に空で通り、合成漏れを検出できなくなる。後者は偽陰性なので気づきにくい。

「見た目で区別が付かない文字をエスケープで書く」という D-207 の趣旨は、`romaji.rs` と `candidate.rs` のテストでは守られているのに、E2E だけが外れている。

**Fix:** 3定数をエスケープで書き直し、リテラルは行末コメントに残す。

```python
_VAIORIN_HIRAGANA = "う゛ぁいおりん"   # う゛ぁいおりん
_VAIORIN_KATAKANA = "ヴァイオリン"            # ヴァイオリン（先頭は1文字 U+30F4）
_UNCOMPOSED_KATAKANA_VU = "ウ゛"          # ウ゛（合成されなかった形）
```

## Info

### IN-01: 逆表の「ゐ→wi」「ゑ→we」が入力側と逆向きになった（ROMA-F2 の列挙に入っていない）

**File:** `libsekka/src/romaji.rs:338-341`（相手側は `libsekka/src/kana_romaji.rs:174-175`）
**Issue:** D-206 で `wi`/`we` は うぃ／うぇ になり、ゐ／ゑ は `yi`・`wyi`・`wye` で打つようになった。一方、逆表 `kana_romaji.rs` は `("ゐ","wi")`・`("ゑ","we")` のままである。ROMA-F2 の持ち越し項目は「`ぢぇ/うぃ/うぇ/うぉ/てぅ/でぅ` が無い」「3文字キーが到達不能」という欠落側だけを挙げていて、この「いまは誤りになった既存エントリ」は含まれていない。

あいまい検索は、打った生のローマ字と索引側の正準ヘボン式を JW で直接比べる（`fuzzy.rs` 183行付近の説明のとおり）。そのため、ゐ／ゑ を含む見出しの語が、`wi`/`we` で打った うぃ／うぇ 系の入力に対して JW=1.0 の完全一致として拾われうる。逆に、ゐ を `yi` で打った入力は、索引の `wi` とは一致しない（ただしかな完全一致の経路が先に拾う）。ゐ／ゑ を見出しに含む語は少ないので影響は小さく、完全一致には影響しない。

**Fix:** コードは今回触らなくてよい。ROMA-F2 の記述に「`ゐ→wi`/`ゑ→we` が入力側と逆向き」を1行足し、マスター辞書の再生成と同時に直す対象へ含める。

### IN-02: テストの `kana_of` が本番の `romaji_to_kana` の写しになっている

**File:** `libsekka/src/conversion.rs:417-425`
**Issue:** `kana_of` は `SekkaContext::romaji_to_kana`（`context.rs:1682`）と同じ「`feed` を1文字ずつ → `flush`」の手順を、テスト側で再実装している。本番側が変わる（たとえば `flush` の前に追加の整形が入る）と、このテストは本番の経路から外れたまま緑になりうる。`okurigana_boundary_splits_a_new_rule_into_stem_and_okuri` の「規則が境界をまたがない」という主張は、本番の経路を通して初めて意味を持つ。

**Fix:** `romaji_to_kana` は `&self` の非公開メソッドなので、`SekkaContext` 経由（`candidate.rs` の `vaiorin_typed_through_the_context...` と同じやり方）で語幹と送りの変換結果を確かめるか、`romaji_to_kana` を `romaji.rs` の自由関数へ寄せて両者から使う。後者は変更範囲が広がるので、前者の `SekkaContext` 経由のテスト1本を足す程度で足りる。

### IN-03: `xyi`／`lyi`／`vyi` などの副作用が、持ち越しとして記録されているのにテストで固定されていない

**File:** `libsekka/src/romaji.rs:481-485, 984-1006`
**Issue:** `yi`→ゐ を足したため、これまで `xyい`・`lyい`・`vyい` と出ていた入力が `xゐ`・`lゐ`・`vゐ` に変わる（`x`/`l`/`v` が単独で残り、`yi` がゐ になる）。`STATE.md` の 13-01 にこの副作用を「ROMA-F 系へ持ち越し」と書いてあるので、deliberate な決定として欠陥には数えない。

ただ、`rules_left_out_keep_their_current_output` の期待値表は `lyi` が追加対象外であることを書くだけで、この出力そのものは固定していない。将来 `lyi`→ぃ などを足したときに、この変化が意図どおり変わったのかを判別する足場がない。

**Fix:** `rules_left_out_keep_their_current_output` に `("xyi", "xゐ")`・`("lyi", "lゐ")` を、持ち越しの現状として1行ずつ足す（コメントに「ROMA-F 系の持ち越し。直すときに期待値を変える」と添える）。

---

_Reviewed: 2026-10-03_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
