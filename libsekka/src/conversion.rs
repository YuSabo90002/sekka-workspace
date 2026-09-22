//! 変換リクエストとモード判定ロジック
//!
//! ローマ字入力中の大文字パターンを解析し、適切な変換モードを決定する。

/// 変換モード — 大文字パターンから決定される
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ConversionMode {
    /// 全小文字: "kanji" → "かんじ" (ひらがなのまま確定)
    HiraganaOnly,
    /// 先頭大文字のみ: "Kanji" → 漢字変換
    KanjiConvert,
    /// 先頭小文字 + 途中に大文字: "kanJi" → 送り仮名付き漢字変換
    KanjiWithOkuri,
    /// 先頭大文字 + 末尾/途中に大文字: "OkonaU" → 送り仮名マーカー付き漢字変換
    OkuriMarker,
}

/// 変換リクエスト — 入力解析結果を保持する構造体
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ConversionRequest {
    /// 生のローマ字入力
    pub raw_input: String,
    /// かな変換後の読み (小文字化したローマ字; 将来的にかな変換モジュールと連携)
    pub kana_reading: String,
    /// 大文字パターンから決定した変換モード
    pub mode: ConversionMode,
    /// 送り仮名の開始位置 (バイト位置)
    pub okuri_position: Option<usize>,
}

/// 生のローマ字入力を解析し、大文字パターンから変換モードを決定する。
///
/// # 大文字パターンの規則
///
/// - 全小文字 → `HiraganaOnly`
/// - 先頭のみ大文字 → `KanjiConvert`
/// - 先頭大文字 + 途中/末尾に大文字 → `OkuriMarker`
/// - 先頭小文字 + 途中に大文字 → `KanjiWithOkuri`
///
/// # 引数
///
/// * `raw_input` - 生のローマ字入力文字列
///
/// # 戻り値
///
/// 解析結果を格納した `ConversionRequest`
pub fn analyze_input(raw_input: &str) -> ConversionRequest {
    if raw_input.is_empty() {
        return ConversionRequest {
            raw_input: String::new(),
            kana_reading: String::new(),
            mode: ConversionMode::HiraganaOnly,
            okuri_position: None,
        };
    }

    let first_char = raw_input.chars().next().unwrap();
    let first_is_upper = first_char.is_ascii_uppercase();

    // 2文字目以降で最初の大文字の位置を探す (バイト位置)
    let second_upper_pos = find_second_uppercase(raw_input);

    let (mode, okuri_position) = match (first_is_upper, second_upper_pos) {
        // 先頭小文字 + 大文字なし → ひらがなのみ
        (false, None) => (ConversionMode::HiraganaOnly, None),
        // 先頭大文字 + 2文字目以降に大文字なし → 漢字変換
        (true, None) => (ConversionMode::KanjiConvert, None),
        // 先頭大文字 + 途中/末尾に大文字 → 送り仮名マーカー
        (true, Some(pos)) => (ConversionMode::OkuriMarker, Some(pos)),
        // 先頭小文字 + 途中に大文字 → 送り仮名付き漢字変換
        (false, Some(pos)) => (ConversionMode::KanjiWithOkuri, Some(pos)),
    };

    // かな読みは小文字化したローマ字を仮設定
    // (将来的にはromaji.rsのかな変換器を使用する)
    let kana_reading = raw_input.to_ascii_lowercase();

    ConversionRequest {
        raw_input: raw_input.to_string(),
        kana_reading,
        mode,
        okuri_position,
    }
}

/// 入力形 — 本家`sekka-henkan`の`cond`分岐（D-22）と同じ優先順位で決まる、
/// 候補構築の経路を選ぶための分類
///
/// variantにペイロードは持たせない。分岐2（`CaseBased`）/ 分岐5
/// （`HiraganaConvertible`）の腕は既存の`analyze_input`/`ConversionMode`を
/// 無改造で実行することでD-24（既存挙動を変えない）を保証する。モードの
/// 詳細は従来どおり`build_candidate_list`の中で`analyze_input`が決める。
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum InputShape {
    /// ASCII大文字を1文字以上含む（本家の分岐2。既存`KanjiConvert`/
    /// `KanjiWithOkuri`/`OkuriMarker`経路をそのまま使う）
    CaseBased,
    /// 大文字を含まず、全文字が数字のみ（1文字以上。本家の分岐3、D-21）
    NumberOnly,
    /// 大文字を含まず、先頭が数字で全文字が`0-9`/`a-z`/`A-Z`/`@`/`;`/`-`のみ
    /// （2文字以上。本家の分岐4、D-21）。`#`置換辞書引きの対象になる
    NumberPrefixed,
    /// 大文字を含まず、全文字がローマ字表で変換できる（本家の分岐5。
    /// 既存`HiraganaOnly`経路をそのまま使う）
    HiraganaConvertible,
    /// それ以外（記号を含む、またはローマ字変換に失敗。本家の分岐6）
    Symbol,
}

/// ローマ字バッファの入力形を判定する（D-22）
///
/// 本家`emacs/sekka-henkan.el:365-414`の`cond`と同じ優先順位（先勝ち）で固定する:
///
/// 1. ASCII大文字を1文字でも含む → `CaseBased`
/// 2. 1文字以上で全文字が数字のみ → `NumberOnly`
/// 3. 先頭が数字で、2文字以上、全文字が`0-9`/`a-z`/`A-Z`/`@`/`;`/`-`のみ →
///    `NumberPrefixed`
/// 4. `is_strictly_convertible`が`true` → `HiraganaConvertible`
/// 5. それ以外 → `Symbol`
///
/// 空入力は`HiraganaConvertible`（現行の空入力時デフォルトに合わせる）。
/// 大文字チェックを数字チェックより先に置くのは必須。入れ替えると
/// `2023Nen`のような入力が`CaseBased`（分岐2）を素通りして数字分岐に誤って
/// 入ってしまう（RESEARCH.md Pitfall 1）。数字のみチェックを`NumberPrefixed`
/// 判定より先に置くのも必須（`2023`が`NumberPrefixed`ではなく`NumberOnly`に
/// なるように）。D-20が受け入れる記号のうち`NumberPrefixed`の文字クラスに
/// 入るのは`@` `;` `-`の3つだけなので、`2023.`のような入力は`Symbol`に落ちる
/// （RESEARCH.md Pitfall 2）。
pub fn classify_input_shape(raw_input: &str) -> InputShape {
    if raw_input.is_empty() {
        return InputShape::HiraganaConvertible;
    }
    if raw_input.chars().any(|c| c.is_ascii_uppercase()) {
        return InputShape::CaseBased;
    }
    if raw_input.chars().all(|c| c.is_ascii_digit()) {
        return InputShape::NumberOnly;
    }
    let starts_with_digit = raw_input.chars().next().is_some_and(|c| c.is_ascii_digit());
    if starts_with_digit
        && raw_input.chars().count() >= 2
        && raw_input
            .chars()
            .all(|c| c.is_ascii_digit() || c.is_ascii_alphabetic() || matches!(c, '@' | ';' | '-'))
    {
        return InputShape::NumberPrefixed;
    }
    if crate::romaji::is_strictly_convertible(raw_input) {
        return InputShape::HiraganaConvertible;
    }
    InputShape::Symbol
}

/// 2文字目以降で最初の大文字のバイト位置を返す。
///
/// 見つからなければ `None` を返す。
fn find_second_uppercase(input: &str) -> Option<usize> {
    let mut chars = input.char_indices();
    // 先頭文字を読み飛ばす
    chars.next();
    for (byte_pos, ch) in chars {
        if ch.is_ascii_uppercase() {
            return Some(byte_pos);
        }
    }
    None
}

/// 送り仮名の分離 — 入力を語幹部分と送り仮名部分に分割する。
///
/// `okuri_position` が `None` の場合は入力全体を語幹として返す。
///
/// # 引数
///
/// * `raw_input` - 生のローマ字入力
/// * `okuri_position` - 送り仮名の開始バイト位置
///
/// # 戻り値
///
/// `(語幹部分, 送り仮名部分)` のタプル。送り仮名がない場合は空文字列。
/// どちらも小文字化された状態で返す。
pub fn split_okuri(raw_input: &str, okuri_position: Option<usize>) -> (String, String) {
    match okuri_position {
        Some(pos) => {
            let stem = raw_input[..pos].to_ascii_lowercase();
            let okuri = raw_input[pos..].to_ascii_lowercase();
            (stem, okuri)
        }
        None => (raw_input.to_ascii_lowercase(), String::new()),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn classify_input_shapeの分岐() {
        // CaseBased（分岐2）: ASCII大文字を1文字でも含む
        for input in ["Kanji", "kanJi", "OkonaU"] {
            assert_eq!(
                classify_input_shape(input),
                InputShape::CaseBased,
                "input={:?}",
                input
            );
        }
        // HiraganaConvertible（分岐5）: 大文字なし・全文字がローマ字表で変換できる
        for input in ["kanji", ""] {
            assert_eq!(
                classify_input_shape(input),
                InputShape::HiraganaConvertible,
                "input={:?}",
                input
            );
        }
        // NumberOnly（分岐3）: 大文字を含まず、全文字が数字のみ
        for input in ["2023", "0"] {
            assert_eq!(
                classify_input_shape(input),
                InputShape::NumberOnly,
                "input={:?}",
                input
            );
        }
        // NumberPrefixed（分岐4）: 先頭が数字で、全文字が0-9/a-z/A-Z/@/;/-のみ
        for input in ["2023nen", "12;34"] {
            assert_eq!(
                classify_input_shape(input),
                InputShape::NumberPrefixed,
                "input={:?}",
                input
            );
        }
        // Symbol（分岐6）: それ以外
        for input in [".", ",", "nihongodesu."] {
            assert_eq!(
                classify_input_shape(input),
                InputShape::Symbol,
                "input={:?}",
                input
            );
        }
    }

    #[test]
    fn classify_input_shapeはハイフンを含む入力を正しく分類する() {
        // 02-01: `-`（D-20の文字キー集合）を含む入力の入力形を固定する。
        // "ra-men"は先頭が数字でないためNumberPrefixed対象外（要starts_with_digit）。
        // 大文字を含まず全文字が数字のみでもないため、is_strictly_convertible経由の
        // HiraganaConvertible判定に落ちる（"-"はromaji.rsのrule!("-", "ー")で
        // 変換できるため、"ra"/"-"/"men"すべてがローマ字表でマッチする）。
        assert_eq!(
            classify_input_shape("ra-men"),
            InputShape::HiraganaConvertible
        );
        // "2023-nen"は先頭が数字・2文字以上・全文字が数字/英字/`@` `;` `-`のみ
        // （NumberPrefixedの文字クラスに`-`が含まれることを固定する。実装事実:
        // `matches!(c, '@' | ';' | '-')`）。
        assert_eq!(classify_input_shape("2023-nen"), InputShape::NumberPrefixed);
    }

    #[test]
    fn 数字分岐の境界をまとめて固定する() {
        // RESEARCH.md Pitfall 1/2 を1本のテストで並べて固定する。
        assert_eq!(
            classify_input_shape("2023nen"),
            InputShape::NumberPrefixed,
            "数字で始まりD-20の文字クラスに収まる入力はNumberPrefixed"
        );
        assert_eq!(
            classify_input_shape("12;34"),
            InputShape::NumberPrefixed,
            "セミコロンはNumberPrefixedの文字クラスに含まれる"
        );
        assert_eq!(
            classify_input_shape("2023."),
            InputShape::Symbol,
            "ピリオドはNumberPrefixedの文字クラスに含まれないためSymbolに落ちる（Pitfall 2）"
        );
        assert_eq!(
            classify_input_shape("2023"),
            InputShape::NumberOnly,
            "全文字が数字のみはNumberOnly（NumberPrefixedより優先）"
        );
        assert_eq!(
            classify_input_shape("2023Nen"),
            InputShape::CaseBased,
            "大文字を含む数字始まり入力はCaseBased（Pitfall 1）"
        );
    }

    #[test]
    fn 大文字を含む数字始まり入力は分岐2になる() {
        // RESEARCH.md Pitfall 1: "2023Nen"は大文字を含むため分岐2（CaseBased）
        // に入り、数字分岐（NumberOnly/NumberPrefixed）には入らない。
        assert_eq!(classify_input_shape("2023Nen"), InputShape::CaseBased);
    }

    #[test]
    /// 全小文字入力はHiraganaOnlyモードになる
    fn test_hiragana_only_kanji() {
        let req = analyze_input("kanji");
        assert_eq!(req.mode, ConversionMode::HiraganaOnly);
        assert_eq!(req.okuri_position, None);
        assert_eq!(req.kana_reading, "kanji");
    }

    #[test]
    /// 全小文字入力 "nihongo" もHiraganaOnlyモードになる
    fn test_hiragana_only_nihongo() {
        let req = analyze_input("nihongo");
        assert_eq!(req.mode, ConversionMode::HiraganaOnly);
        assert_eq!(req.okuri_position, None);
        assert_eq!(req.kana_reading, "nihongo");
    }

    #[test]
    /// 先頭大文字のみはKanjiConvertモードになる
    fn test_kanji_convert() {
        let req = analyze_input("Kanji");
        assert_eq!(req.mode, ConversionMode::KanjiConvert);
        assert_eq!(req.okuri_position, None);
        assert_eq!(req.kana_reading, "kanji");
    }

    #[test]
    /// 先頭大文字のみ "Nihongo" もKanjiConvertモードになる
    fn test_kanji_convert_nihongo() {
        let req = analyze_input("Nihongo");
        assert_eq!(req.mode, ConversionMode::KanjiConvert);
        assert_eq!(req.okuri_position, None);
        assert_eq!(req.kana_reading, "nihongo");
    }

    #[test]
    /// 先頭小文字 + 途中大文字はKanjiWithOkuriモードになる
    fn test_kanji_with_okuri() {
        let req = analyze_input("kanJi");
        assert_eq!(req.mode, ConversionMode::KanjiWithOkuri);
        assert_eq!(req.okuri_position, Some(3));
        assert_eq!(req.raw_input, "kanJi");
        assert_eq!(req.kana_reading, "kanji");
    }

    #[test]
    /// 先頭大文字 + 途中/末尾大文字はOkuriMarkerモードになる
    fn test_okuri_marker() {
        let req = analyze_input("OkonaU");
        assert_eq!(req.mode, ConversionMode::OkuriMarker);
        assert_eq!(req.okuri_position, Some(5));
        assert_eq!(req.raw_input, "OkonaU");
        assert_eq!(req.kana_reading, "okonau");
    }

    #[test]
    /// 空入力はHiraganaOnlyモードで空文字列を返す
    fn test_empty_input() {
        let req = analyze_input("");
        assert_eq!(req.mode, ConversionMode::HiraganaOnly);
        assert_eq!(req.okuri_position, None);
        assert_eq!(req.raw_input, "");
        assert_eq!(req.kana_reading, "");
    }

    #[test]
    /// 送り仮名の分離テスト — KanjiWithOkuriモード
    fn test_split_okuri_with_position() {
        let (stem, okuri) = split_okuri("kanJi", Some(3));
        assert_eq!(stem, "kan");
        assert_eq!(okuri, "ji");
    }

    #[test]
    /// 送り仮名の分離テスト — OkuriMarkerモード
    fn test_split_okuri_marker() {
        let (stem, okuri) = split_okuri("OkonaU", Some(5));
        assert_eq!(stem, "okona");
        assert_eq!(okuri, "u");
    }

    #[test]
    /// 送り仮名なしの場合は全体が語幹になる
    fn test_split_okuri_none() {
        let (stem, okuri) = split_okuri("kanji", None);
        assert_eq!(stem, "kanji");
        assert_eq!(okuri, "");
    }
}
