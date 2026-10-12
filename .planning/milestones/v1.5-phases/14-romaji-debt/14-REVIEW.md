---
phase: 14-romaji-debt
reviewed: 2026-10-11T00:00:00Z
depth: standard
files_reviewed: 5
files_reviewed_list:
  - libsekka/src/context.rs
  - libsekka/src/conversion.rs
  - libsekka/src/kana_romaji.rs
  - libsekka/src/romaji.rs
  - libsekka/tests/romaji_debt.rs
findings:
  critical: 0
  warning: 0
  info: 2
  total: 2
status: issues_found
---

# Phase 14: コードレビュー報告

**Reviewed:** 2026-10-11
**Depth:** standard
**Files Reviewed:** 5
**Status:** issues_found（Info のみ。BLOCKER／WARNING は 0 件）

## Summary

差分範囲 `26c8c37^..HEAD` の `libsekka` 配下5ファイルを読んだ。`context.rs` は大きいため、変更箇所（`use` の差し替え、1281・1285・1391・1418 行の呼び出し、メソッド `romaji_to_kana` の削除）とその前後だけを読んだ。

確認したこと:

- `context.rs` の変更は、`SekkaContext::romaji_to_kana`（`self` を使わない薄いメソッド）を `romaji.rs` の自由関数 `romaji_to_kana` に移した置き換えだけである。本体は逐語で同じで、`RomajiConverter` の `use` は他に使われていないので消して正しい。`self.romaji_to_kana` の参照の取り残しは無い（`grep` で確認）。
- 規則 `xyi`／`lyi`／`vyi` は、`try_convert` の前方一致の経路をたどり直して、`vy` が前方一致の途中状態になっても他の `vy` 入力（`vya`・`vye`・`vyk`・`vyy` など）の最終出力が変わらないことを確かめた。`is_strictly_convertible` も同じ規則表を引くので整合する。
- `RomajiConverter::buffer()` は本番コードから呼ばれていない（テストのみ）。`vy` が途中状態で保留されても本番の表示には影響しない。D-215 の前提は成り立つ。
- 統合テスト `romaji_debt.rs` が空振りしないことを自分で確かめた。使い捨ての複製で逆表の ゑ→we を ゑ→ye に変えると `yuwe_reaches_a_word_whose_reading_is_yuwe_through_the_fuzzy_layer` が FAILED になる。候補一覧にはデコイの 夕絵（SymSpell 経由）だけが残り、故 は出ない。あいまい層だけで届くという主張は実測で裏付けられた。リポジトリ本体には書いていない。
- 一時ディレクトリの寿命は正しい。`candidates_for` の `dir` は `ctx` より先に宣言されているので、mmap した辞書より後に落ちる。
- `cargo test`（lib 441 passed・1 ignored、bin 21、統合 3）、`cargo clippy --all-targets -- -D warnings`、`cargo fmt --check` はいずれも緑。
- D-214（`fyi`／`cyi`／`qyi` → 「字＋ゐ」）と D-217（逆表 ゐ→wi／ゑ→we）は意図された挙動として扱い、指摘していない。

動作上の欠陥、セキュリティ上の問題、データ損失のおそれは見つからなかった。以下は保守性に関する軽微な指摘のみ。

## Info

### IN-01: `fuzzy.rs` のテスト内に変換手順の写しが残っている

**File:** `libsekka/src/fuzzy.rs:306-320`（レビュー対象外のファイル。関連: `libsekka/src/romaji.rs:249-266`）
**Issue:** Phase 14 は ROMA-08 / D-216 で「ローマ字→かなの変換手順をテストに写さない」ことを決め、`conversion.rs` と `romaji.rs` の写しを消した。しかし `fuzzy.rs` の `kunrei_kanzi_and_hepburn_kanji_convert_to_the_same_kana` 内のローカル関数 `convert` は、`RomajiConverter::new()` → `feed` → `flush` の手順をまだ写している。本番の `romaji_to_kana` が変わってもこのテストは追従しない。計画書は「Phase 14 の境界の外」として持ち越す方針で、意図的である。ただし同じ負債（13-REVIEW IN-02）が1か所残っているため、記録として挙げる。
**Fix:** 持ち越し先のフェーズで、ローカル関数を消して `use crate::romaji::romaji_to_kana;` を使う。

```rust
use crate::romaji::romaji_to_kana;
let kunrei = romaji_to_kana("kanzi");
let hepburn = romaji_to_kana("kanji");
```

### IN-02: `romaji_to_kana` が公開 API として増える（`pub` の範囲が必要以上に広い）

**File:** `libsekka/src/romaji.rs:254`
**Issue:** `pub fn romaji_to_kana` は `pub mod romaji` の中にあるため、公開クレート `sekka`（`Cargo.toml` の version 0.5.0、crates.io 公開）の外部 API になる。呼び出し元は `context.rs`・`conversion.rs` のテスト、将来の `fuzzy.rs` のテストで、すべてクレート内にある。統合テスト `romaji_debt.rs` は意図的に `SekkaContext` 経由だけで書かれていて、この関数を使っていない。計画書は `pub fn` と指定しているので逸脱ではない。ただし、外部に公開すると、後でシグネチャを変えにくくなる。
**Fix:** 外部に出す意図が無ければ `pub(crate) fn romaji_to_kana(...)` にする。ほかの `pub` 関数（`is_strictly_convertible`）との並びを優先して `pub` のままにするなら、現状維持でよい。判断は計画者に委ねる。

---

_Reviewed: 2026-10-11_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
