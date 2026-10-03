# Phase 13: ローマ字規則の補完 - Pattern Map

**Mapped:** 2026-10-03
**Files analyzed:** 7（新規1、既存の変更6）
**Analogs found:** 7 / 7（変更の大半は「同じファイル内の既存の並び・既存テスト」が最良の手本）

このフェーズは新しい仕組みを足さず、`rule!` の行を足し、`hiragana_to_katakana` に1行足し、既存のテスト形式で固定する。以下のパスはすべて `git ls-files` で追跡を確認済み（新規の `e2e/test_romaji_rules.py` は予定パス。mirror パスなし）。行番号は 2026-10-03 時点（HEAD `fe19415`）なので、実装前に確認すること。

Phase 12 の covered_files（`context.rs`、`dictionary/*`、`libsekka/README*.md`、`spec.md`、`data-model.md`、`e2e/test_mru_learning.py`・`test_learning_persistence.py`・`test_user_dict_default_path.py`・`test_word_registration.py`・`test_candidate_ranking.py` ほか）は analog として**読むだけ**で、変更対象には載せない。`e2e/conftest.py`・`e2e/dbus_helpers.py` も変更しない。

## File Classification

| 新規/変更ファイル | Role | Data Flow | 最も近い Analog | Match Quality |
|---|---|---|---|---|
| `libsekka/src/romaji.rs`（`rule!` 46本追加、`wi`/`we` 書き換え、テスト） | utility（規則表の状態機械） | transform | 同ファイル `build_romaji_rules()`（:250-）と `mod tests` の `convert()`（:492-） | exact |
| `libsekka/src/candidate.rs`（`hiragana_to_katakana` に置換1行、テスト） | utility | transform | 同ファイル `hiragana_to_katakana`（:289-301）と既存テスト（:457-470） | exact |
| `libsekka/src/conversion.rs`（テストのみ） | utility（入力形の分類） | transform | 同ファイル `classify_input_shape_branches`（:219-） | exact |
| `e2e/test_romaji_rules.py`（新規） | test（隔離 E2E） | request-response | `e2e/test_symbol_number.py`（`sekka_session` fixture と `_convert_and_check_committed` / `_enter_reselect`）、補助に `e2e/test_candidate_ranking.py` | role-match |
| `fcitx5-sekka/README.md` | doc | — | 自身の「操作」の節（:10-） | exact |
| `fcitx5-sekka/README.en.md` | doc | — | 自身の「Usage」の節（:10-） | exact |

触らない: `libsekka/src/kana_romaji.rs`（逆表、D-208）、`context.rs`、`try_convert` / `is_strictly_convertible` の本体、マスター辞書の `FORMAT_VERSION`、`fcitx5-sekka/src`、`e2e/conftest.py`。

## Pattern Assignments

### `libsekka/src/romaji.rs`（utility, transform）

**Analog:** 同ファイルの `build_romaji_rules()` と `mod tests`

**rule! マクロ**（:250-269）。新規規則はすべて2引数形:
```rust
fn build_romaji_rules() -> Vec<RomajiRule> {
    let mut rules = Vec::new();

    /// Helper macro that adds one rule
    macro_rules! rule {
        ($input:expr, $output:expr) => {
            rules.push(RomajiRule {
                input: $input.to_string(),
                output: $output.to_string(),
                remaining: String::new(),
            });
        };
        ($input:expr, $output:expr, $remaining:expr) => { /* 3引数形。現行表に使用 0 本 */ };
    }
```

**既存の節の書き方**（:336-340。`wi`/`we` はここをその場で書き換える）:
```rust
    // === WA row ===
    rule!("wa", "わ");
    rule!("wi", "ゐ");   // -> rule!("wi", "うぃ") + 「v1.4: ゐ/ゑ から変更。ゐ/ゑ は yi/wyi/wye」のコメント
    rule!("we", "ゑ");   // -> rule!("we", "うぇ")
    rule!("wo", "を");
```

**置き場所**（RESEARCH Pattern 1 の推奨。表内の順序は結果に影響しない）:
- PYA 行（:443-446）の後に節 `Youon: -ye`（16本）、`Youon: -yi`（13本）、`W row extensions`（`whi whe who yi wyi wye` の6本）、`V row`（5本）を新設。
- Small kana 節（:448-466）の `xwa` の後に `lya lyu lyo lwa`（4本）。
- Special combinations 節（:478-479）の `thi`/`dhi` の後に `thu dhu`（2本）。
- 合計 151 + 46 = 197 本。`c` 行・`cye`・`wha`・`whu`・`ye` は足さない（D-208）。`dyu`→ぢゅ は変えない（D-209）。

**v 行はエスケープで書く**（「う゛」= U+3046 U+309B。U+3094・U+3099 を使わない。D-207）:
```rust
    rule!("vu", "\u{3046}\u{309B}");
    rule!("va", "\u{3046}\u{309B}\u{3041}");
    rule!("vi", "\u{3046}\u{309B}\u{3043}");
    rule!("ve", "\u{3046}\u{309B}\u{3047}");
    rule!("vo", "\u{3046}\u{309B}\u{3049}");
```

**rule_map は後勝ち**（:47-53。一意性テストはここを守る）:
```rust
        let rules = build_romaji_rules();
        let mut rule_map = HashMap::new();
        for (i, rule) in rules.iter().enumerate() {
            rule_map.insert(rule.input.clone(), i);
        }
```

**テストの入口**（:492-504 の `convert()`。新規テストはこれを使う）:
```rust
    fn convert(input: &str) -> String {
        let mut converter = RomajiConverter::new();
        let mut result = String::new();
        for ch in input.chars() {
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

**既存テストの形**（`is_strictly_convertible_boundary_cases`、:506-）: `for (input, expected) in [...] { assert_eq!(..) }` のテーブル形式。新規の中間状態・分類・3形テストもこの形に揃える。

**追加するテスト（RESEARCH の Pattern 2〜4、Code Example 2）:**
1. 規則を足す**前**に入れて現行表で緑にする: `LEGACY_RULES: [(&str, &str); 151]`（RESEARCH Pattern 3 の生成コマンドをコミット `087c7a0` に固定して実行して出力する。手書き禁止）の全件で `convert(input) == output`、かつ `is_strictly_convertible` が true。規則を足した後、`wi`/`we` の期待値だけ `CHANGED_RULES = [("wi","うぃ"),("we","うぇ")]` へ移す。
2. `rule_map.len() == rules.len()` と `rules.len() == 197`（D-209。フィールドは同モジュール内なので `conv.rule_map` / `conv.rules` に直接触れる）。
3. 中間状態の個別期待値（RESEARCH「実測した中間状態の変化」の表。`kyi`→きぃ、`she`→しぇ、`vv`→`っv` など）、`dyu`→ぢゅ・`ca`→`cあ`・`wha`→`wは`・`ye`→`yえ` が不変であること、促音 `ttye`→っちぇ・`jje`→っじぇ・`vva`→っう゛ぁ・`wwhe`→っうぇ。
4. 3形: `convert("Tye") == convert("tye")`、`convert("Va") == convert("va")`（`feed` が小文字化。語中大文字の送りありは `conversion.rs` 側）。v 行のコードポイント assert（`!contains('\u{3094}') && !contains('\u{3099}')`、`starts_with("\u{3046}\u{309B}")`）。

---

### `libsekka/src/candidate.rs`（utility, transform）

**Analog:** 同ファイル `hiragana_to_katakana`（:286-301）と既存テスト（:457-470）

**現行**（:289-301）:
```rust
fn hiragana_to_katakana(input: &str) -> String {
    input
        .chars()
        .map(|c| {
            // Convert the range ぁ(U+3041) to ん(U+3093) into katakana.
            if ('\u{3041}'..='\u{3093}').contains(&c) {
                char::from_u32(c as u32 + 0x60).unwrap_or(c)
            } else {
                c
            }
        })
        .collect()
}
```

**適用:** `input` の直後・`.chars()` の前に1行足す。`katakana_candidate`（:222-223 付近）からしか呼ばれないので影響はカタカナ候補に閉じる。
```rust
    input
        // 「う゛」(U+3046 U+309B) は 1 文字の「ヴ」(U+30F4) へ。+0x60 の前に置く。
        .replace("\u{3046}\u{309B}", "\u{30F4}")
        .chars()
```
`ぁぃぇぉ` は +0x60 で `ァィェォ` になるので、「う゛」だけ置換すれば `ヴァ`〜`ヴォ` が揃う。

**既存テストの形**（:457-470。同じ `mod tests` に隣接して足す）:
```rust
    #[test]
    fn hiragana_converts_to_katakana() {
        assert_eq!(hiragana_to_katakana("かんじ"), "カンジ");
        ...
    }
    #[test]
    fn non_hiragana_characters_are_preserved() {
        assert_eq!(hiragana_to_katakana("あbc"), "アbc");
    }
```
追加: `"\u{3046}\u{309B}"`→`"\u{30F4}"`、`う゛ぁいおりん`→`ヴァイオリン`、単独 `う`→`ウ`、`か\u{309B}`→`カ\u{309B}`（う以外の ゛ は触らない）。さらに RESEARCH Code Example 3 の `SekkaContext` 経由テスト（`Vaiorin` → Ctrl-J 2回 → `select_katakana()` → `get_preedit() == "ヴァイオリン"`、ひらがな候補は 2文字の「う゛」のまま）。`SekkaContext` の公開 API だけを使い、`context.rs` にはテストを足さない。

---

### `libsekka/src/conversion.rs`（utility, transform。テストのみ）

**Analog:** 同ファイル `classify_input_shape_branches`（:219-）

**既存の形**（:222-262）: 分岐ごとに `for input in [...] { assert_eq!(classify_input_shape(input), InputShape::X, "input={:?}", input); }`。
```rust
        // HiraganaConvertible (branch 5): no uppercase, every character convertible through the romaji table.
        for input in ["kanji", ""] {
            assert_eq!(
                classify_input_shape(input),
                InputShape::HiraganaConvertible,
                "input={:?}",
                input
            );
        }
```

**適用（D-212）:** 別の `#[test]` として足す（既存テストは書き換えない）。`che tye she je va whi thu dyi java live video` が `HiraganaConvertible`、`vim vivid web cat the type` が `Symbol` のまま。あわせて 3形目（語中大文字・送りあり）: `kaTye` / `kaVa` が `CaseBased` で、`analyze_input`（:60）→`split_okuri`（:203）が語幹 `ka`・送り `tye`/`va` に割れ、各部分を `RomajiConverter` で直すと `か`＋`ちぇ` / `か`＋`\u{3046}\u{309B}\u{3041}` になること。`split_okuri` の正確なシグネチャは実装時に :60・:203 周辺を読んで合わせる。

---

### `e2e/test_romaji_rules.py`（test, request-response。新規）

**Analog:** `e2e/test_symbol_number.py`（`sekka_session` fixture だけで足りる単純な形）。`Vaiorin` の Ctrl-K 選択は `e2e/test_candidate_ranking.py` の送信列の書き方も参照。

**fixture と import**（test_symbol_number.py:27-34、`conftest.py` の `sekka_session`:1020 は `conn`/`addr`/`queue` を持つハンドル）:
```python
from __future__ import annotations

import pytest

from dbus_helpers import (
    CONTROL,
    KEYSYM,
    candidates_from_client_side_ui,
    drain_all,
    drain_until,
    process_key,
    send_text,
)
```
`KEYSYM` は `a-zA-Z0-9.,@:![]?;'-` と `Return` だけで、`k`・`l` の小文字は含まれる（`KEYSYM["k"]`、`KEYSYM["l"]`）。Ctrl-K / Ctrl-L は `process_key(conn, addr, KEYSYM["k"], state=CONTROL)` で送る。

**Ctrl-J 直後の確認ヘルパー**（test_symbol_number.py:46-62。同じ形をこのファイルに書き写す。あちらの関数は import しない。`test_candidate_ranking.py` も同じ方針で「手本にして書き写す」と明記している）:
```python
def _convert_and_check_committed(conn, addr, queue, romaji, expected_first_preedit):
    assert all(send_text(conn, addr, romaji)), f"{romaji} の全キーが handled=True であるべき"
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step = drain_all(conn, queue, settle=0.1)
    assert step["UpdateFormattedPreedit"][-1].body[0] == [(expected_first_preedit, 0)], (...)
    assert "CommitString" not in step, ...
    queue.clear()
```

**選び直しへ入る**（test_symbol_number.py:65-73）:
```python
def _enter_reselect(conn, addr, queue):
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    sig = drain_until(conn, queue, "UpdateClientSideUI")
    candidates, cursor = candidates_from_client_side_ui(sig)
    queue.clear()
    return candidates, cursor
```

**テストの形**（test_symbol_number.py:75-91）: `@pytest.mark.e2e` + 日本語のテスト名 + docstring に D 番号 + `sekka_session.conn/addr/queue`。fcitx5 は `sekka_session` 経由でだけ起動する。

**テスト案（13-CONTEXT の Specific Ideas・RESEARCH Pattern 5 の実測）:**
- `tye` → Ctrl-J → プリエディット `ちぇ`（`Tye` でも同じ）。
- `Vaiorin` → Ctrl-J → 再 Ctrl-J（選び直し）→ Ctrl-K → プリエディットが `ヴァイオリン`（1文字の `ヴ`。U+30F4 を assert）。ひらがな候補は `\u{3046}\u{309B}ぁいおりん` の2文字形のまま。
- `java` → Ctrl-J → 第1候補 `じゃ\u{3046}\u{309B}ぁ`、Ctrl-L のあとプリエディットが `java`（D-212）。
- `vim` → Ctrl-J → 第1候補 `ｖｉｍ`（`Symbol` のまま）。
- 期待値のうち E2E の実測は未実施（RESEARCH 注記）なので、実装時に隔離 fcitx5 で一度流して確かめる。あいまい一致で当たることを期待する assert は書かない（ROMA-F2、D-208）。
- E2E は `.sekka-prefix` の `.so` を読む。`libsekka/src` 変更後は `workflow.build_command` を走らせてから pytest を流す（`sekka_addon_fresh` が古いビルドを弾く）。

---

### `fcitx5-sekka/README.md` / `fcitx5-sekka/README.en.md`（doc）

**Analog:** 各ファイルの現行の節（README.md:10「## 操作」、README.en.md:10「## Usage」）

**現行の書きぶり**（README.md の表の直後と段落）:
```markdown
| `OkonaU` + Ctrl-J | 行う |

Ctrl-J は状態によって3つの意味を持つ。
```
```markdown
| `OkonaU` + Ctrl-J | 行う |

Ctrl-J means three different things depending on the state:
```

**適用（D-211）:** 表のあと、または選び直しのキー割り当ての段落のあとに短い段落を1つ足す。内容は「v1.4 で `wi`/`we` が うぃ／うぇ になった。ゐ／ゑ は `yi`（または `wyi`）／`wye` で打つ」だけ。ほかの新規則は列挙しない。日本語版は常体（「〜する」「〜である」）、英語版は同じ内容を短く。`libsekka/README*.md` は触らない（Phase 12 の covered_files）。

## Shared Patterns

### 「う゛」はコードポイントで書く
**Source:** `libsekka/src/romaji.rs`（規則）、`libsekka/src/candidate.rs`（置換）、各テスト
**Apply to:** Rust のソースとテストのすべて
`\u{3046}\u{309B}`（U+3046 U+309B）。`ゔ`（U+3094）と結合濁点（U+3099）は使わない。見た目で区別できないので文字リテラルで書かない。差分に `git diff | grep -nP '\x{3094}|\x{3099}'` で何も出ないことを確かめる。

### 規則追加の3層ガード
**Source:** `libsekka/src/romaji.rs` `mod tests`
**Apply to:** 13-01 のすべての変更
(1) 現行 151 件のスナップショットを**規則を足す前**に入れて緑にする、(2) `rule_map.len() == rules.len() == 197`、(3) 意図して変わる中間状態の個別期待値。足したあとで `wi`/`we` の2件だけ書き換える。

### 3形テスト
**Source:** `romaji.rs` の `convert()`、`conversion.rs` の `classify_input_shape` / `split_okuri`
**Apply to:** `tye` と v 行（少なくとも各1本）
小文字のみ・先頭大文字（`feed` が小文字化するので `convert` で足りる）・語中大文字（送りあり。語幹と送りの分割は `conversion.rs` の仕事）。`TYE` のように語中に大文字が混ざる形は規則をまたげないが現行と同じなので固定しない。

### ゲート
**Apply to:** 各プランの検証
`workflow.build_command` → `cargo test`（libsekka）→ `ctest` → `pytest`（e2e）の順。`cargo clippy -D warnings` は `dictionary/user_dict.rs:70` の既存警告で全体が落ちるのでゲートに入れない。

### 触らない境界
**Apply to:** 全プラン
Phase 12 の covered_files、`e2e/conftest.py`、`e2e/dbus_helpers.py`、逆表 `kana_romaji.rs`、`context.rs`（`SekkaContext` を通す確認は `candidate.rs`・`conversion.rs` のテストか E2E に置く）。

## No Analog Found

なし。

## Metadata

**Analog search scope:** `libsekka/src/{romaji,candidate,conversion}.rs`、`e2e/*.py`、`fcitx5-sekka/README*.md`
**Files scanned:** 約 10（Phase 12 の covered_files は読み取りのみ）
**Pattern extraction date:** 2026-10-03
