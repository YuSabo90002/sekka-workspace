---
phase: 14-romaji-debt
verified: 2026-10-11T06:00:00Z
status: passed
score: 4/4 must-haves verified
covered_files:
  - libsekka/src/romaji.rs
  - libsekka/src/kana_romaji.rs
  - libsekka/src/conversion.rs
  - libsekka/tests/romaji_debt.rs
  - .planning/phases/14-romaji-debt/14-01-PLAN.md
  - .planning/phases/14-romaji-debt/14-01-SUMMARY.md
covered_digest: "v1:sha256:6c28b71572c61a583ae122819ac993605ccabcb853a541ca89c4b1d008f44b76"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 14: ローマ字の負債整理 検証報告

**Phase Goal:** v1.4 監査が持ち越したローマ字の負債（13-REVIEW IN-01〜03）が閉じる。逆表 `kana_romaji.rs` の ゐ→wi／ゑ→we は意図どおりと決定されて到達がテストで固定され、`conversion.rs` のテストは本番の `romaji_to_kana` を使い、`xyi`／`lyi`／`vyi` の出力は決めた形で固定される
**Verified:** 2026-10-11
**Status:** passed
**Re-verification:** No（初回検証）

SUMMARY.md の記述は証拠にせず、基準コミット `1dcbec1` から HEAD までの差分と、実行したテストで確かめた。

## Goal Achievement

### Observable Truths（ROADMAP Success Criteria）

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | 逆表の ゐ→wi／ゑ→we が「意図どおり」として決定に記録され、`yuwe` で読み「ゆゑ」の語があいまい候補に出ることが固定されている（ROMA-07） | ✓ VERIFIED | `kana_romaji.rs` の WA 行に ROMA-07・D-217・ROMA-F2 を添えたコメントがあり、`("ゐ","wi")`・`("ゑ","we")` の行は変更なし（diff はコメントとテスト追加のみ）。`.planning/PROJECT.md` の Key Decisions に D-217/D-218 の行がある。統合テスト `yuwe_reaches_a_word_whose_reading_is_yuwe_through_the_fuzzy_layer` が `yuwe`／`Yuwe` の両方で display 故・reading ゆゑ の候補を確かめる。`awi_and_wido_…` が ゐ 側も固定。単体テスト `yuwe_romanizes_the_old_we_kana_as_we` が索引側の綴りを固定。 |
| 2 | `conversion.rs` のテストに写しの `kana_of` が無く、okurigana 分割のテストは本番の `romaji_to_kana` の出力を検証している（ROMA-08） | ✓ VERIFIED | `git diff 1dcbec1..HEAD` で `kana_of` の削除を確認。`mod tests` に `use crate::romaji::romaji_to_kana;`、語幹・送り・先頭大文字の語幹の3か所が `romaji_to_kana` を呼ぶ。`kaVyi` の行が追加されている。`romaji.rs` に `pub fn romaji_to_kana` があり、`context.rs` の4か所が同じ関数を呼ぶ（`self.romaji_to_kana` の取り残しなし）。`romaji.rs` のテスト補助 `convert()` も本番の関数を呼ぶだけ。 |
| 3 | `xyi`／`lyi`／`vyi` の出力が決めた形（D-213: ぃ／ぃ／う゛ぃ）で単体テストにより固定されている（ROMA-09） | ✓ VERIFIED | `rule!("xyi","ぃ")`・`rule!("lyi","ぃ")`・`rule!("vyi","\u{3046}\u{309B}\u{3043}")` を `romaji.rs` で確認。`xyi_lyi_vyi_have_their_own_rules_so_yi_no_longer_leaks_a_wi_kana` が小文字・先頭大文字・母音続きを固定し、出力に ゐ／U+3094／U+3099 が無いことと `is_strictly_convertible` を assert。統合テスト `vyi_reaches_the_katakana_vi_candidate` が `Vyi`→Ctrl-J→Ctrl-J→`select_katakana` で U+30F4 U+30A3 を確かめる。D-214 の `fyi`/`cyi`/`qyi` は `rules_left_out_keep_their_current_output` に現状固定、D-215 のガード `vy_becoming_a_prefix_…` もある。 |
| 4 | 規則表のスナップショットと一意性のガードが緑のままで、ROMA-09 の3規則を除き既存入力の出力が変わらず、3層ゲートが全通過する | ✓ VERIFIED | `romaji.rs` の diff で `rule!` の追加は3本だけ（既存行の変更なし）。`every_rule_input_is_unique_…` は本数 200 を assert、`legacy_rules_keep_their_outputs_except_wi_and_we`（151件）と `v_row_outputs_…` は本体無変更で緑。本検証で `cargo test`（libsekka）を実行: lib 441 passed・1 ignored、bin 21、統合 3、failed 0。オーケストレーターの HEAD でのゲート結果は ctest 76/76、pytest 196 passed + 1 xfailed。 |

**Score:** 4/4 truths verified（behavior-unverified は 0 件）

### PLAN の must_haves と prohibitions

| 項目 | Status | Evidence |
|------|--------|----------|
| 規則表に足すのは `xyi`・`lyi`・`vyi` の3本だけ（`cyi`/`fyi`/`qyi` ほかは足さない） | ✓ | `romaji.rs` の diff に追加の `rule!` は3本のみ。`fyi`→fゐ・`cyi`→cゐ・`qyi`→qゐ が現状のまま固定されている |
| `vyi` の出力に U+3094／U+3099 を使わない | ✓ | 出力は `\u{3046}\u{309B}\u{3043}`。テストが U+3094／U+3099 の不在を assert |
| 逆表の向きと欠落エントリ・`FORMAT_VERSION`・`mini-dict.skk` を変えない | ✓ | `kana_romaji.rs` の diff はコメントとテスト追加のみ。`git diff --name-only` に fixture・辞書形式のファイルは無い |
| `context.rs` は `romaji_to_kana` の置き換え以外を変えず、`#[cfg(test)]` にテストを足さない | ✓ | `context.rs` の diff は use の差し替え、4か所の `self.` 外し、メソッド削除の3点だけ |
| テストが変換手順・SKK パーサ・索引の作り方を再実装しない | ✓ | `romaji_debt.rs` は `SekkaContext` と `dict_format::write_dict`／`ImmutableFileDict::open` だけを通す。`conversion.rs`・`romaji.rs` の写しは消えた。`fuzzy.rs` の同種の写しは境界外の持ち越し（REVIEW IN-01） |
| 変更する追跡ファイルの境界 | ✓ | コード側の変更は `romaji.rs`・`context.rs`・`conversion.rs`・`kana_romaji.rs`・新規 `romaji_debt.rs` のみ。`candidate.rs`・`fuzzy.rs`・README・`spec.md`・`e2e/`・`fcitx5-sekka/` は無変更 |
| 規則 200 本・一意 | ✓ | `every_rule_input_is_unique_…` が 200 を assert して緑 |

prohibitions は PLAN 上は `verification: flagged` だが、いずれも差分の読解と実行したテストで確認できた。未解決のまま通した項目は無い。

### 空振りしないことの確認（本検証での独立した実測）

`libsekka` をスクラッチパッドに複製し、逆表の ゑ→we を ye、ゐ→wi を yi に書き換えて `cargo test --test romaji_debt` を実行した。結果は `awi_and_wido_reach_words_whose_readings_have_wi` と `yuwe_reaches_a_word_whose_reading_is_yuwe_through_the_fuzzy_layer` が FAILED（`vyi_…` は ok）。逆表が壊れるとテストが赤になるので、ROMA-07 の固定は空振りしていない。リポジトリ本体には書いていない（複製は削除済み）。

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `libsekka/src/romaji.rs` | 自由関数 `romaji_to_kana`、規則3本、単体テスト | ✓ VERIFIED | 存在・実体あり・`context.rs` と `conversion.rs` のテストから使われている |
| `libsekka/src/conversion.rs` | 本番関数を通す okurigana テスト（`kaVyi` 含む） | ✓ VERIFIED | diff で確認 |
| `libsekka/src/kana_romaji.rs` | 決定のコメントと索引側の綴りのテスト | ✓ VERIFIED | diff で確認 |
| `libsekka/tests/romaji_debt.rs` | 公開 API だけの統合テスト3本 | ✓ VERIFIED | 3 passed |

### Key Link Verification

| From | To | Via | Status |
|------|----|-----|--------|
| `context.rs` | `romaji.rs` | 4か所が自由関数 `romaji_to_kana` を呼ぶ | WIRED |
| `conversion.rs`（テスト） | `romaji.rs` | `use crate::romaji::romaji_to_kana;` | WIRED |
| `romaji_debt.rs` | `kana_romaji.rs` | `write_dict` が逆表で索引を作り、あいまい層が `yuwe` を引く | WIRED（統合テストが通り、逆表の変異で赤になる） |

### Data-Flow Trace (Level 4)

UI の描画値は無い。`yuwe` の経路は、打鍵 → あいまい層 → `kana_to_hepburn` の索引 → 候補一覧と実データで流れ、辞書は `write_dict` が書いた実ファイルである。静的な返り値は無い。

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| libsekka の全テスト | `cd libsekka && cargo test` | lib 441 passed・1 ignored、bin 21、統合 3、failed 0 | ✓ PASS |
| 逆表の変異で統合テストが赤になる | 複製で ゑ→ye、ゐ→yi に変えて `cargo test --test romaji_debt` | 2 本 FAILED | ✓ PASS（期待どおり赤） |

### Probe Execution

Step 7c: SKIPPED（本フェーズはプローブを宣言していない）。

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| ROMA-07 | 14-01 | 逆表 ゐ→wi／ゑ→we を意図どおりと記録し、`yuwe` の到達をテストで固定 | ✓ SATISFIED | 上記 Truth 1 |
| ROMA-08 | 14-01 | `conversion.rs` のテストが本番の `romaji_to_kana` を使い、`kana_of` が無い | ✓ SATISFIED | 上記 Truth 2 |
| ROMA-09 | 14-01 | `xyi`／`lyi`／`vyi` の出力がテストで固定されている | ✓ SATISFIED | 上記 Truth 3 |

PLAN の `requirements: [ROMA-07, ROMA-08, ROMA-09]` は REQUIREMENTS.md の定義と一致し、REQUIREMENTS.md が Phase 14 に割り当てる ID（ROMA-07〜09）にも漏れはない。孤立した要件は無い。

### Anti-Patterns Found

`TBD`／`FIXME`／`XXX` を変更ファイルで検索し、0 件。スタブや空実装は無い。

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| `libsekka/src/fuzzy.rs` | 306-320 | テスト内に変換手順の写しが残る（13-REVIEW IN-02 と同種） | ℹ️ Info | 本フェーズの境界外として意図的に持ち越し。コードレビュー IN-01 に記録済み |
| `libsekka/src/romaji.rs` | 254 | `pub fn romaji_to_kana` は `pub(crate)` で足りる | ℹ️ Info | コードレビュー IN-02。PLAN が `pub fn` と指定しており逸脱ではない |

ブロッカーも警告も無い。コードレビューは Critical 0・Warning 0・Info 2。

### Deferred Items

ゐ／ゑ の向きと欠落エントリ（`ぢぇ/うぃ/うぇ/うぉ/てぅ/でぅ`、3文字キー）は ROMA-F2、`fyi`/`cyi`/`qyi` などは ROMA-F 系として、ROADMAP と PROJECT.md の両方で持ち越しと明記されている。本フェーズの成功基準には含まれないので、gaps には数えない。

### `context.rs` を covered_files に入れていない理由

ROADMAP の「共有ファイルと covered_files の境界（v1.5 全体）」により、`context.rs` は Phase 15・16 が後で変更するため、最後に触る Phase 16 だけが covered_files に入れる。Phase 14 が入れると、後続フェーズの変更でこの VERIFICATION が stale になる。そこで ROMA-08 の `context.rs` 側の変更（`romaji_to_kana` の置き換え）は挙動で検証した。具体的には、`vyi_reaches_the_katakana_vi_candidate` などの統合テスト、既存の `context.rs` の単体テスト、3層ゲート、および `context.rs` の diff が置き換えの3点だけであることの確認である。現在の `context.rs` の検証は Phase 16 の VERIFICATION が担う。

### Human Verification Required

なし。本フェーズは純粋なライブラリ内のロジックとテストで、視覚・UX・外部サービスに依存する項目は無い。

### Gaps Summary

ギャップは無い。ROADMAP の成功基準1〜4 はすべてコードと実行結果で確認できた。ROMA-07 の固定が空振りしないことは、本検証でも独立に逆表を壊して確かめた。

---

_Verified: 2026-10-11_
_Verifier: Claude (gsd-verifier)_
