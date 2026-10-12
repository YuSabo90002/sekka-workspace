# Phase 14: ローマ字の負債整理 - Pattern Map

**Mapped:** 2026-10-11
**Files analyzed:** 7（新規1、既存の変更6）
**Analogs found:** 7 / 7（大半は「同じファイル内の既存の並び・既存テスト」が最良の手本。統合テストだけは前例が `libsekka/examples/inspect-candidates.rs`）

このフェーズは新しい仕組みを足さない。`rule!` を3行足し、本番の変換手順を自由関数へ移し、コメントとテストで固定する。以下のパスはすべて `git ls-files` で追跡を確認済み（新規の `libsekka/tests/romaji_debt.rs` は予定パスで、mirror パスなし）。行番号は 2026-10-11 時点（HEAD `1dcbec1`）で、Phase 14 の実装前の値。詳細な出力の実測値と差分走査の結果は `14-RESEARCH.md` の Code Examples に既にある（再掲しない）。

covered_files の境界: `romaji.rs`・`kana_romaji.rs`・`conversion.rs`＋新規テストファイル。`context.rs`（`use` 1行と呼び出し4か所とメソッド削除だけ）と `PROJECT.md` は VERIFICATION の covered_files に入れない。`candidate.rs` は触らない（読むだけ）。

## File Classification

| 新規/変更ファイル | Role | Data Flow | 最も近い Analog | Match Quality |
|---|---|---|---|---|
| `libsekka/src/romaji.rs`（`rule!` 3本、`pub fn romaji_to_kana`、テスト更新） | utility（規則表の状態機械） | transform | 同ファイル `build_romaji_rules()`（:250-）と `mod tests`（:553 `convert()`） | exact |
| `libsekka/src/context.rs`（`use` と呼び出し4か所の置き換え、メソッド削除） | service | request-response | 自身の `romaji_to_kana`（:1682-1694）の本体を移すだけ | exact |
| `libsekka/src/conversion.rs`（テストの `kana_of` 削除） | utility | transform | 自身のテスト（:415-425, 485, 486, 500） | exact |
| `libsekka/src/kana_romaji.rs`（ゐ/ゑ のコメント、単体テスト） | utility（逆表） | transform | 自身の WA row（:172-176）と `mod tests`（:270-） | exact |
| `libsekka/tests/romaji_debt.rs`（新規の統合テスト） | test | request-response | `libsekka/examples/inspect-candidates.rs`（公開 API の外部利用） | role-match |
| `.planning/PROJECT.md`（Key Decisions 1行、`197本`→`200本`） | doc | — | 自身の Key Decisions 表（Phase 15・16 の Pending 行 :237-238 の手前） | exact |

触らない: 逆表の向き（ROMA-F2）、`candidate.rs`、`FORMAT_VERSION`、マスター辞書、README、`spec.md`、`libsekka/tests/fixtures/mini-dict.skk`。

## Pattern Assignments

### `libsekka/src/romaji.rs`（utility, transform）

**Analog:** 同ファイルの `build_romaji_rules()` と `mod tests`

**規則の足し方**（V 行の節 :499 `vo` の次に `vyi`、`xyo`（:514）の次に `xyi`、`lyo`（:522）の次に `lyi`）。出力は D-207 に従い `\u{…}` エスケープで書く:
```rust
    rule!("vo", "\u{3046}\u{309B}\u{3049}");   // :499 既存。この次に vyi
    // xyi / lyi / vyi (D-213, ROMA-09): without them yi (-> ゐ, D-205) matched on its
    // own and left a bare x, l or v in front.
    rule!("xyi", "ぃ");
    rule!("lyi", "ぃ");
    rule!("vyi", "\u{3046}\u{309B}\u{3043}");
```

**自由関数**（`is_strictly_convertible`（:193）の直後、`build_romaji_rules`（:250）の前に置く。本体は `context.rs:1682-1694` の逐語移植）:
```rust
/// Converts a whole romaji string into kana (what production does for a stem, an
/// okurigana, a replaced reading and the romaji buffer)
pub fn romaji_to_kana(romaji: &str) -> String {
    let mut converter = RomajiConverter::new();
    let mut result = String::new();
    for ch in romaji.chars() {
        for s in converter.feed(ch) {
            result.push_str(&s);
        }
    }
    for s in converter.flush() {
        result.push_str(&s);
    }
    result
}
```

**テストの更新（Pitfall 1）**（:956-967）: 規則数を `197`→`200` にし、直前のコメントに `+ 3 (D-213: xyi lyi vyi)` を足す。一意性の assert（`rule_map.len() == rules.len()`）は残す:
```rust
        // 151 (v1.3 table) + 46 (D-205): 16 -ye, 13 -yi, 6 W row (whi whe who yi
        // wyi wye), 5 V row, 4 small kana (lya lyu lyo lwa), 2 (thu dhu)
        assert_eq!(conv.rules.len(), 197);
```

**古いコメント（Pitfall 2）**: :1077 `// ROMA-05 / D-205. lyi is not in D-205 and is not added.` を `// ROMA-05 / D-205.` に縮める（`lyi` は ROMA-09 のテストが持つ）。

**D-214 の固定**: `rules_left_out_keep_their_current_output`（:1103-1127）の配列末尾（`("n'ye", "んyえ"),` の次）に足す:
```rust
            // D-214: same-kind spellings the phase names no rule for. yi (ゐ) matches on
            // its own after the pass-through letter. Carried over to ROMA-F; change these
            // expectations when one of them is fixed.
            ("fyi", "fゐ"),
            ("cyi", "cゐ"),
            ("qyi", "qゐ"),
```
あわせて関数冒頭のコメント（:1105-1106）にも趣旨を足す。

**新規単体テスト 2 本**（`convert()` ヘルパー :553 を使う、`for (input, expected) in [...]` の既存形）: `xyi_lyi_vyi_have_their_own_rules_so_yi_no_longer_leaks_a_wi_kana` と `vy_becoming_a_prefix_does_not_change_the_other_vy_inputs`。期待値は `14-RESEARCH.md` の「ROMA-09 の単体テスト」にそのまま使える形である。`vyi` の期待値は `\u{…}` エスケープで書き、U+3094・U+3099 とゐを含まないことも assert する。

**D-210 スナップショット**（:569 付近の `LEGACY_RULES`、:929 付近）は変更しない。緑のままであること。

---

### `libsekka/src/context.rs`（service, request-response）

**Analog:** 自身（移すだけ）。変更はこれだけ。

**use の置き換え**（:21）: `RomajiConverter` は context.rs の他の場所で使われていない（:21 と :1683 のみ）ので、残すと未使用警告になる。
```rust
use crate::romaji::RomajiConverter;   // -> use crate::romaji::romaji_to_kana;
```

**呼び出し4か所**（`self.romaji_to_kana(` → `romaji_to_kana(`）: :1281, :1285, :1391, :1418。:1375 のドキュメントコメントの `romaji_to_kana` はそのままでよい（名前を同じにするため）。

**削除するメソッド**（:1681-1694、ドキュメントコメントごと）:
```rust
    /// Helper that converts a romaji string into kana
    fn romaji_to_kana(&self, romaji: &str) -> String {
        let mut converter = RomajiConverter::new();
        ...
    }
```
注意: :1418 は `self.romaji_buffer` を引数に取るので `romaji_to_kana(&self.romaji_buffer)` になる（借用は問題ない）。

---

### `libsekka/src/conversion.rs`（utility, transform）

**Analog:** 自身のテスト。`mod tests` は :215、`use super::*;` は :216。

**削除する写し**（:415-425）:
```rust
    fn kana_of(romaji: &str) -> String {
        let mut converter = crate::romaji::RomajiConverter::new();
        let mut kana = String::new();
        for ch in romaji.chars() {
            kana.extend(converter.feed(ch));
        }
        kana.extend(converter.flush());
        kana
    }
```
**置き換え**（使用は :485, :486, :500）。`use super::*;` の下に `use crate::romaji::romaji_to_kana;` を足す（足さないと行が長くなり `cargo fmt --check` が落ちる）:
```rust
assert_eq!(romaji_to_kana(&stem), stem_kana, "input={:?}", input);
assert_eq!(romaji_to_kana(&okuri), okuri_kana, "input={:?}", input);
```
:415-416 の `kana_of` のドキュメントコメントも一緒に消す。任意: `okurigana_boundary_splits_a_new_rule_into_stem_and_okuri` に `("kaVyi", "か", "\u{3046}\u{309B}\u{3043}")` を足す（`CaseBased` になるかは未実測。足すなら先に実測する。RESEARCH A3）。

---

### `libsekka/src/kana_romaji.rs`（utility, transform）

**Analog:** 自身の WA row（:172-176）と `mod tests`（:270、`use super::*;` から `kana_to_hepburn` を呼べる）。

**現行**（:172-176）:
```rust
    // WA row
    ("わ", "wa"),
    ("ゐ", "wi"),
    ("ゑ", "we"),
    ("を", "wo"),
```
`("ゐ", "wi")` の前に D-217 のコメントを足す（向きは変えない）。文面は `14-RESEARCH.md` の「ROMA-07: 逆表のコメントと単体テスト」にある（`ROMA-07` を含めること。verify が `grep -n "ROMA-07"` を使う）。

**補助の単体テスト**（`mod tests` に足す）:
```rust
#[test]
fn yuwe_romanizes_the_old_we_kana_as_we() {
    assert_eq!(kana_to_hepburn("ゆゑ"), "yuwe");
    assert_eq!(kana_to_hepburn("あゐ"), "awi");
}
```

---

### `libsekka/tests/romaji_debt.rs`（test, request-response、新規）

**Analog:** `libsekka/examples/inspect-candidates.rs`（公開 API の外部利用の前例。`process_key` を1文字ずつ → Ctrl-J で第1候補をステージ → もう一度 Ctrl-J で選び直し → `get_candidates()`）。`libsekka/tests/` には `fixtures/` しか無く、これが最初の統合テスト（`Cargo.toml` の変更は不要。`tempfile = "3"` は既に dev-dependency）。

**Imports と辞書の用意**（`write_dict` ＋ `ImmutableFileDict::open` ＋ `SekkaContext` の公開 API だけ。SKK パーサ `parse_skk_line` は `bin/` 側にしか無く、写さない）:
```rust
use std::collections::BTreeMap;
use std::sync::Arc;

use sekka::candidate::Candidate;
use sekka::context::SekkaContext;
use sekka::dictionary::dict_format;
use sekka::dictionary::immutable_dict::ImmutableFileDict;
use sekka::dictionary::{DictEntry, Dictionary};

fn candidates_for(entries: &[(&str, &str)], typed: &str) -> Vec<Candidate> {
    let mut map: BTreeMap<String, Vec<DictEntry>> = BTreeMap::new();
    for (reading, word) in entries {
        map.entry(reading.to_string()).or_default().push(DictEntry::new(*word));
    }
    let dir = tempfile::tempdir().unwrap();
    let path = dir.path().join("mini.dict");
    dict_format::write_dict(&path, &map).unwrap();
    let dict: Arc<dyn Dictionary> = Arc::new(ImmutableFileDict::open(&path).unwrap());
    let mut ctx = SekkaContext::new();
    ctx.set_dictionaries(vec![dict]);
    for ch in typed.chars() {
        ctx.process_key(ch, false);
    }
    assert!(ctx.process_key('\0', true));
    assert!(ctx.process_key('\0', true));
    ctx.get_candidates().to_vec()
}
```
`TempDir` は `ctx` より先に宣言して同じスコープで保持する（Pitfall 7。関数が `Vec` を返す形なら `to_vec()` までで足りるが、`dir` を先に落とさない）。

**3 本のテスト**（本文は `14-RESEARCH.md` の「統合テスト `libsekka/tests/romaji_debt.rs`」にある）:
- `yuwe_reaches_a_word_whose_reading_is_yuwe_through_the_fuzzy_layer`: 辞書 `ゆゑ→故`・デコイ `ゆうえ→夕絵`、`yuwe`／`Yuwe`、`display == "故" && reading == "ゆゑ"` が含まれる（順位は問わない）。
- `awi_and_wido_reach_words_whose_readings_have_wi`: `あゐ→藍`、`ゐど→井戸`。
- `vyi_reaches_the_katakana_vi_candidate`: `Vyi` → Ctrl-J → `get_preedit()` == `\u{3046}\u{309B}\u{3043}`、Ctrl-J → `select_katakana()` → `get_preedit()` == `\u{30F4}\u{30A3}`。`candidate.rs` に単体テストを足さずここに置く（Pitfall 5）。

**空振り確認（使い捨て）**: 書いたら `kana_romaji.rs` の `("ゑ", "we")` を一時的に `("ゑ", "ye")` にして赤になることを確かめ、戻す。

---

### `.planning/PROJECT.md`（doc）

**Analog:** 自身の Key Decisions 表（`| Decision | Rationale | Outcome |`）。Phase 15・16 の行は Outcome が `— Pending` で先に入っている（:237-238）。追加位置は :238 の次。文面案は `14-RESEARCH.md` の Open Question 3。同じ編集で :190 の `build_romaji_rules は197本` を `200本` に直す。

## Shared Patterns

### 本番の経路を通す（写しを作らない）
**Source:** `libsekka/src/context.rs:1682-1694`（移動後は `romaji.rs` の `romaji_to_kana`）
**Apply to:** `conversion.rs` のテスト、`romaji_debt.rs`。テスト側で `RomajiConverter` を自分でループしたり索引を再実装したりしない（IN-02 の再発）。

### 期待値のコードポイント
**Source:** `romaji.rs:499`（V 行の `\u{3046}\u{309B}\u{3049}`）
**Apply to:** `vyi` の規則とすべてのテスト期待値。見た目で区別できない「う゛」「ヴ」は `\u{…}` で書く。U+3094・U+3099 は使わない（D-207）。

### 旧表／新表の差分走査で影響を測る
**Source:** `13-RESEARCH.md` の方法。今回は `14-RESEARCH.md` Code Examples に結果済み（`convert()` 変化 171 件、すべて `xyi`/`lyi`/`vyi` を含む。D-215 の止める条件に当たらない）。再実行は不要。ただし途中バッファ `buffer()` の差は期待値に入れない（Pitfall 3）。

### ゲートの順序と書式
**Source:** `.planning/config.json` の `workflow.build_command` / `workflow.test_command`
**Apply to:** 全タスクの verify。`build_command` → `cargo test` → `ctest --test-dir fcitx5-sekka/build` → `pytest` の順（`.so` が古いと `sekka_addon_fresh` が落ちる）。verify は `cd "$(git rev-parse --show-toplevel)" && …` で始める（既知の warning は絶対パス化しない）。`cargo fmt --check` と `cargo clippy --all-targets` も緑にする。

## No Analog Found

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| `libsekka/tests/romaji_debt.rs` | test | request-response | `libsekka/tests/` に既存の Rust 統合テストが無い。`examples/inspect-candidates.rs` が公開 API の使い方の前例になるので、上のコード（RESEARCH で scratch 実測済み）を使う |

## Metadata

**Analog search scope:** `libsekka/src/`（romaji, context, conversion, kana_romaji, candidate）、`libsekka/examples/`、`libsekka/tests/`
**Files scanned:** 6 を直接確認（行番号は grep と Read で再確認）、残りは `14-RESEARCH.md` の実測に依拠
**Pattern extraction date:** 2026-10-11
