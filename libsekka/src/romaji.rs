//! ローマ字かな変換の状態機械
//!
//! SKKのローマ字テーブルに基づいたSekka独自のローマ字ルールを実装する。
//! 一文字ずつ入力を受け取り、完全なルールにマッチした時点でかなを出力する。

use std::collections::HashMap;

/// ローマ字変換ルール
///
/// 一つのローマ字入力パターンから、かな出力と未消費の入力残りを定義する。
#[derive(Debug, Clone)]
struct RomajiRule {
    /// ローマ字入力パターン (例: "ka")
    input: String,
    /// 変換結果のかな (例: "か")
    output: String,
    /// 未消費の入力 (例: 促音処理時に次の子音を残す)
    remaining: String,
}

/// ローマ字かな変換器
///
/// 一文字ずつ入力を処理し、ルールにマッチした時点でかなを出力する状態機械。
pub struct RomajiConverter {
    /// 現在の未変換バッファ
    buffer: String,
    /// ローマ字変換ルールテーブル
    rules: Vec<RomajiRule>,
    /// 入力パターンからルールへの高速参照用マップ
    rule_map: HashMap<String, usize>,
}

impl Default for RomajiConverter {
    fn default() -> Self {
        Self::new()
    }
}

impl RomajiConverter {
    /// 新しいローマ字変換器を生成する
    pub fn new() -> Self {
        let rules = build_romaji_rules();
        let mut rule_map = HashMap::new();
        for (i, rule) in rules.iter().enumerate() {
            rule_map.insert(rule.input.clone(), i);
        }
        RomajiConverter {
            buffer: String::new(),
            rules,
            rule_map,
        }
    }

    /// 一文字を入力し、確定したかな文字列のリストを返す
    ///
    /// 入力文字は小文字に正規化してからバッファに追加する。
    /// 大文字の検出は呼び出し元で行うこと。
    pub fn feed(&mut self, ch: char) -> Vec<String> {
        let lower = ch.to_ascii_lowercase();
        self.buffer.push(lower);
        self.try_convert()
    }

    /// バッファに残っている未変換文字列を強制的に変換・出力する
    ///
    /// 単独の"n"は"ん"に変換する。それ以外の未変換文字列はそのまま出力する。
    pub fn flush(&mut self) -> Vec<String> {
        let mut result = Vec::new();
        if !self.buffer.is_empty() {
            // "n"単独の場合は"ん"に変換
            if self.buffer == "n" {
                result.push("ん".to_string());
            } else {
                // 変換できない残りはそのまま出力
                result.push(self.buffer.clone());
            }
            self.buffer.clear();
        }
        result
    }

    /// 変換器の状態をリセットする
    pub fn reset(&mut self) {
        self.buffer.clear();
    }

    /// 現在の未変換バッファの参照を返す
    pub fn buffer(&self) -> &str {
        &self.buffer
    }

    /// バッファの内容をルールと照合し、可能な限り変換を行う
    fn try_convert(&mut self) -> Vec<String> {
        let mut result = Vec::new();

        loop {
            if self.buffer.is_empty() {
                break;
            }

            // 完全一致するルールを探す
            if let Some(&idx) = self.rule_map.get(&self.buffer) {
                let rule = &self.rules[idx];
                result.push(rule.output.clone());
                let remaining = rule.remaining.clone();
                self.buffer = remaining;
                continue;
            }

            // "n" + 子音（"n", "y"以外）→ "ん" + 子音を残す
            // "n'" → "ん"
            if self.buffer.starts_with('n') && self.buffer.len() >= 2 {
                let second = self.buffer.chars().nth(1).unwrap();
                if second == '\'' {
                    result.push("ん".to_string());
                    self.buffer = self.buffer[2..].to_string();
                    continue;
                }
                // "n" + 母音 or "n" + "y" or "n" + "n" はルールで処理されるべき
                // それ以外の子音の前の"n"は"ん"に変換
                if second != 'a'
                    && second != 'i'
                    && second != 'u'
                    && second != 'e'
                    && second != 'o'
                    && second != 'y'
                    && second != 'n'
                {
                    result.push("ん".to_string());
                    self.buffer = self.buffer[1..].to_string();
                    continue;
                }
            }

            // 促音処理: 同じ子音が連続した場合 (nn以外)
            if self.buffer.len() >= 2 {
                let chars: Vec<char> = self.buffer.chars().collect();
                if chars[0] == chars[1]
                    && chars[0] != 'a'
                    && chars[0] != 'i'
                    && chars[0] != 'u'
                    && chars[0] != 'e'
                    && chars[0] != 'o'
                    && chars[0] != 'n'
                {
                    result.push("っ".to_string());
                    self.buffer = self.buffer[1..].to_string();
                    continue;
                }
            }

            // まだマッチする可能性があるかチェック（前方一致）
            let has_prefix_match = self
                .rules
                .iter()
                .any(|rule| rule.input.starts_with(&self.buffer));

            if has_prefix_match {
                // まだ完全一致する可能性があるので待機
                break;
            }

            // どのルールにもマッチしない場合、先頭1文字を出力して再試行
            let first_char = self.buffer.remove(0);
            result.push(first_char.to_string());
        }

        result
    }
}

/// バッファ全体（1文字残らず）がローマ字表で変換できるかを厳密に判定する（D-26）
///
/// `try_convert`（未知文字は先頭1文字を出力して素通しする）とは正反対に、
/// マッチしない文字が1つでもあれば即座に`false`を返す（本家
/// `sekka--roman->hiragana-with-hash`の「err」相当）。促音・「ん」処理は
/// `try_convert`と同一ロジックをなぞる。末尾に単独の`n`が残った状態で
/// 入力が尽きた場合は`true`とする（`flush`が`ん`を出すため）。
///
/// この関数は`classify_input_shape`の分岐判定にのみ使う。辞書キー構築
/// （記号分岐での`.` → `.`のような素通し）には引き続き`try_convert`
/// （`romaji_to_kana`経由）を使う。`try_convert`自体は変更しない。
pub fn is_strictly_convertible(input: &str) -> bool {
    let conv = RomajiConverter::new();
    let mut buffer = String::new();

    for ch in input.chars() {
        buffer.push(ch.to_ascii_lowercase());

        loop {
            if buffer.is_empty() {
                break;
            }

            if let Some(&idx) = conv.rule_map.get(&buffer) {
                buffer = conv.rules[idx].remaining.clone();
                continue;
            }

            // "n" + 子音（"n", "y"以外）→ "ん" + 子音を残す。"n'" → "ん"
            if buffer.starts_with('n') && buffer.len() >= 2 {
                let second = buffer.chars().nth(1).unwrap();
                if second == '\'' {
                    buffer = buffer[2..].to_string();
                    continue;
                }
                if !matches!(second, 'a' | 'i' | 'u' | 'e' | 'o' | 'y' | 'n') {
                    buffer = buffer[1..].to_string();
                    continue;
                }
            }

            // 促音処理: 同じ子音が連続した場合（nn以外）
            if buffer.len() >= 2 {
                let chars: Vec<char> = buffer.chars().collect();
                if chars[0] == chars[1] && !matches!(chars[0], 'a' | 'i' | 'u' | 'e' | 'o' | 'n') {
                    buffer = buffer[1..].to_string();
                    continue;
                }
            }

            // まだマッチする可能性があるかチェック（前方一致）
            let has_prefix_match = conv
                .rules
                .iter()
                .any(|rule| rule.input.starts_with(buffer.as_str()));
            if has_prefix_match {
                break;
            }

            // try_convertではここで素通しするが、厳密判定ではfalseを返す
            return false;
        }
    }

    buffer.is_empty() || buffer == "n"
}

/// 全ローマ字変換ルールを構築する
fn build_romaji_rules() -> Vec<RomajiRule> {
    let mut rules = Vec::new();

    /// ルールを追加するヘルパーマクロ
    macro_rules! rule {
        ($input:expr, $output:expr) => {
            rules.push(RomajiRule {
                input: $input.to_string(),
                output: $output.to_string(),
                remaining: String::new(),
            });
        };
        ($input:expr, $output:expr, $remaining:expr) => {
            rules.push(RomajiRule {
                input: $input.to_string(),
                output: $output.to_string(),
                remaining: $remaining.to_string(),
            });
        };
    }

    // === 母音 ===
    rule!("a", "あ");
    rule!("i", "い");
    rule!("u", "う");
    rule!("e", "え");
    rule!("o", "お");

    // === か行 ===
    rule!("ka", "か");
    rule!("ki", "き");
    rule!("ku", "く");
    rule!("ke", "け");
    rule!("ko", "こ");

    // === さ行 ===
    rule!("sa", "さ");
    rule!("si", "し");
    rule!("shi", "し");
    rule!("su", "す");
    rule!("se", "せ");
    rule!("so", "そ");

    // === た行 ===
    rule!("ta", "た");
    rule!("ti", "ち");
    rule!("chi", "ち");
    rule!("tu", "つ");
    rule!("tsu", "つ");
    rule!("te", "て");
    rule!("to", "と");

    // === な行 ===
    rule!("na", "な");
    rule!("ni", "に");
    rule!("nu", "ぬ");
    rule!("ne", "ね");
    rule!("no", "の");

    // === は行 ===
    rule!("ha", "は");
    rule!("hi", "ひ");
    rule!("hu", "ふ");
    rule!("fu", "ふ");
    rule!("he", "へ");
    rule!("ho", "ほ");

    // === ま行 ===
    rule!("ma", "ま");
    rule!("mi", "み");
    rule!("mu", "む");
    rule!("me", "め");
    rule!("mo", "も");

    // === や行 ===
    rule!("ya", "や");
    rule!("yu", "ゆ");
    rule!("yo", "よ");

    // === ら行 ===
    rule!("ra", "ら");
    rule!("ri", "り");
    rule!("ru", "る");
    rule!("re", "れ");
    rule!("ro", "ろ");

    // === わ行 ===
    rule!("wa", "わ");
    rule!("wi", "ゐ");
    rule!("we", "ゑ");
    rule!("wo", "を");

    // === ん ===
    rule!("nn", "ん");

    // === 濁音: が行 ===
    rule!("ga", "が");
    rule!("gi", "ぎ");
    rule!("gu", "ぐ");
    rule!("ge", "げ");
    rule!("go", "ご");

    // === 濁音: ざ行 ===
    rule!("za", "ざ");
    rule!("zi", "じ");
    rule!("ji", "じ");
    rule!("zu", "ず");
    rule!("ze", "ぜ");
    rule!("zo", "ぞ");

    // === 濁音: だ行 ===
    rule!("da", "だ");
    rule!("di", "ぢ");
    rule!("du", "づ");
    rule!("de", "で");
    rule!("do", "ど");

    // === 濁音: ば行 ===
    rule!("ba", "ば");
    rule!("bi", "び");
    rule!("bu", "ぶ");
    rule!("be", "べ");
    rule!("bo", "ぼ");

    // === 半濁音: ぱ行 ===
    rule!("pa", "ぱ");
    rule!("pi", "ぴ");
    rule!("pu", "ぷ");
    rule!("pe", "ぺ");
    rule!("po", "ぽ");

    // === 拗音: きゃ行 ===
    rule!("kya", "きゃ");
    rule!("kyu", "きゅ");
    rule!("kyo", "きょ");

    // === 拗音: しゃ行 ===
    rule!("sha", "しゃ");
    rule!("shu", "しゅ");
    rule!("sho", "しょ");
    rule!("sya", "しゃ");
    rule!("syu", "しゅ");
    rule!("syo", "しょ");

    // === 拗音: ちゃ行 ===
    rule!("cha", "ちゃ");
    rule!("chu", "ちゅ");
    rule!("cho", "ちょ");
    rule!("tya", "ちゃ");
    rule!("tyu", "ちゅ");
    rule!("tyo", "ちょ");

    // === 拗音: じゃ行 ===
    rule!("ja", "じゃ");
    rule!("ju", "じゅ");
    rule!("jo", "じょ");
    rule!("jya", "じゃ");
    rule!("jyu", "じゅ");
    rule!("jyo", "じょ");
    rule!("zya", "じゃ");
    rule!("zyu", "じゅ");
    rule!("zyo", "じょ");

    // === 拗音: にゃ行 ===
    rule!("nya", "にゃ");
    rule!("nyu", "にゅ");
    rule!("nyo", "にょ");

    // === 拗音: ひゃ行 ===
    rule!("hya", "ひゃ");
    rule!("hyu", "ひゅ");
    rule!("hyo", "ひょ");

    // === 拗音: みゃ行 ===
    rule!("mya", "みゃ");
    rule!("myu", "みゅ");
    rule!("myo", "みょ");

    // === 拗音: りゃ行 ===
    rule!("rya", "りゃ");
    rule!("ryu", "りゅ");
    rule!("ryo", "りょ");

    // === 拗音: ぎゃ行 ===
    rule!("gya", "ぎゃ");
    rule!("gyu", "ぎゅ");
    rule!("gyo", "ぎょ");

    // === 拗音: びゃ行 ===
    rule!("bya", "びゃ");
    rule!("byu", "びゅ");
    rule!("byo", "びょ");

    // === 拗音: ぴゃ行 ===
    rule!("pya", "ぴゃ");
    rule!("pyu", "ぴゅ");
    rule!("pyo", "ぴょ");

    // === 小さいかな (x/l プレフィックス) ===
    rule!("xa", "ぁ");
    rule!("xi", "ぃ");
    rule!("xu", "ぅ");
    rule!("xe", "ぇ");
    rule!("xo", "ぉ");
    rule!("la", "ぁ");
    rule!("li", "ぃ");
    rule!("lu", "ぅ");
    rule!("le", "ぇ");
    rule!("lo", "ぉ");
    rule!("xya", "ゃ");
    rule!("xyu", "ゅ");
    rule!("xyo", "ょ");
    rule!("xtu", "っ");
    rule!("ltu", "っ");
    rule!("xtsu", "っ");
    rule!("ltsu", "っ");
    rule!("xwa", "ゎ");

    // === 特殊な組み合わせ ===
    rule!("fa", "ふぁ");
    rule!("fi", "ふぃ");
    rule!("fe", "ふぇ");
    rule!("fo", "ふぉ");

    rule!("dya", "ぢゃ");
    rule!("dyu", "ぢゅ");
    rule!("dyo", "ぢょ");

    rule!("thi", "てぃ");
    rule!("dhi", "でぃ");

    // === 記号 ===
    rule!("-", "ー");

    rules
}

#[cfg(test)]
mod tests {
    use super::*;

    /// 文字列全体を一文字ずつ入力し、結果を連結して返すヘルパー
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

    #[test]
    fn is_strictly_convertibleの境界ケース() {
        // D-26: バッファ全体がローマ字表で変換できるかの厳密判定。
        // try_convert（未知文字を素通しする）とは異なり、1文字でも
        // マッチしなければfalseを返す。
        for (input, expected) in [
            ("nihongodesu", true),
            ("kanji", true),
            ("kon", true), // 末尾の単独"n"は許容（flushが"ん"を出すため）
            ("kka", true), // 促音
            ("nihongodesu.", false),
            (".", false),
            ("2023", false), // 数字はローマ字表に無い
        ] {
            assert_eq!(
                is_strictly_convertible(input),
                expected,
                "input={:?}",
                input
            );
        }
    }

    #[test]
    fn convertはハイフンを長音記号として変換する() {
        // 02-01: `-`（D-20の文字キー集合）が`rule!("-", "ー")`により長音記号`ー`に
        // 変換されることを固定する。`ra` → `ら`、`-` → `ー`、`men` → `めん`
        // （末尾の単独`n`はflushが`ん`を出す）で`らーめん`になる。
        assert_eq!(convert("ra-men"), "らーめん");
    }

    #[test]
    fn test_basic_vowels() {
        // 母音の基本変換テスト
        assert_eq!(convert("a"), "あ");
        assert_eq!(convert("i"), "い");
        assert_eq!(convert("u"), "う");
        assert_eq!(convert("e"), "え");
        assert_eq!(convert("o"), "お");
    }

    #[test]
    fn test_basic_hiragana() {
        // 基本的なひらがな変換テスト
        assert_eq!(convert("ka"), "か");
        assert_eq!(convert("ki"), "き");
        assert_eq!(convert("ku"), "く");
        assert_eq!(convert("ke"), "け");
        assert_eq!(convert("ko"), "こ");
    }

    #[test]
    fn test_shi_chi_tsu() {
        // し・ち・つの複数表記テスト
        assert_eq!(convert("shi"), "し");
        assert_eq!(convert("si"), "し");
        assert_eq!(convert("chi"), "ち");
        assert_eq!(convert("ti"), "ち");
        assert_eq!(convert("tsu"), "つ");
        assert_eq!(convert("tu"), "つ");
    }

    #[test]
    fn test_sokuon() {
        // 促音（っ）のテスト: 子音の連続
        assert_eq!(convert("kka"), "っか");
        assert_eq!(convert("tta"), "った");
        assert_eq!(convert("ssa"), "っさ");
        assert_eq!(convert("ppa"), "っぱ");
    }

    #[test]
    fn test_n_handling() {
        // "ん"の処理テスト
        assert_eq!(convert("nn"), "ん");
        assert_eq!(convert("n'"), "ん");
        assert_eq!(convert("na"), "な");
        assert_eq!(convert("ni"), "に");
    }

    #[test]
    fn test_n_before_consonant() {
        // 子音前の"n"は"ん"に変換されるテスト
        assert_eq!(convert("nka"), "んか");
        assert_eq!(convert("nta"), "んた");
        assert_eq!(convert("nda"), "んだ");
    }

    #[test]
    fn test_combination_kana() {
        // 拗音のテスト
        assert_eq!(convert("kya"), "きゃ");
        assert_eq!(convert("kyu"), "きゅ");
        assert_eq!(convert("kyo"), "きょ");
        assert_eq!(convert("sha"), "しゃ");
        assert_eq!(convert("shu"), "しゅ");
        assert_eq!(convert("sho"), "しょ");
        assert_eq!(convert("cha"), "ちゃ");
        assert_eq!(convert("chu"), "ちゅ");
        assert_eq!(convert("cho"), "ちょ");
        assert_eq!(convert("ja"), "じゃ");
        assert_eq!(convert("ju"), "じゅ");
        assert_eq!(convert("jo"), "じょ");
    }

    #[test]
    fn test_small_kana() {
        // 小さいかなのテスト
        assert_eq!(convert("xa"), "ぁ");
        assert_eq!(convert("xi"), "ぃ");
        assert_eq!(convert("xu"), "ぅ");
        assert_eq!(convert("xe"), "ぇ");
        assert_eq!(convert("xo"), "ぉ");
        assert_eq!(convert("xtu"), "っ");
        assert_eq!(convert("ltu"), "っ");
        assert_eq!(convert("xya"), "ゃ");
        assert_eq!(convert("xyu"), "ゅ");
        assert_eq!(convert("xyo"), "ょ");
    }

    #[test]
    fn test_voiced_kana() {
        // 濁音のテスト
        assert_eq!(convert("ga"), "が");
        assert_eq!(convert("za"), "ざ");
        assert_eq!(convert("da"), "だ");
        assert_eq!(convert("ba"), "ば");
        assert_eq!(convert("pa"), "ぱ");
    }

    #[test]
    fn test_long_string() {
        // 長い文字列の連続変換テスト
        assert_eq!(convert("konnnichiha"), "こんにちは");
        assert_eq!(convert("toukyou"), "とうきょう");
        assert_eq!(convert("gakkou"), "がっこう");
    }

    #[test]
    fn test_n_flush() {
        // flush時の"n"単独は"ん"に変換
        let mut converter = RomajiConverter::new();
        let fed: Vec<String> = converter.feed('n');
        assert!(fed.is_empty()); // まだ出力なし
        let flushed = converter.flush();
        assert_eq!(flushed, vec!["ん".to_string()]);
    }

    #[test]
    fn test_buffer() {
        // バッファの状態確認テスト
        let mut converter = RomajiConverter::new();
        assert_eq!(converter.buffer(), "");
        converter.feed('k');
        assert_eq!(converter.buffer(), "k");
        converter.feed('a');
        assert_eq!(converter.buffer(), ""); // "ka" → "か"が出力されバッファクリア
    }

    #[test]
    fn test_reset() {
        // リセットのテスト
        let mut converter = RomajiConverter::new();
        converter.feed('k');
        assert_eq!(converter.buffer(), "k");
        converter.reset();
        assert_eq!(converter.buffer(), "");
    }

    #[test]
    fn test_uppercase_lowered() {
        // 大文字入力は小文字に正規化されるテスト
        assert_eq!(convert("KA"), "か");
        assert_eq!(convert("Ka"), "か");
    }

    #[test]
    fn test_chouon() {
        // 長音記号のテスト
        assert_eq!(convert("-"), "ー");
    }

    #[test]
    fn test_nya_nyu_nyo() {
        // にゃ行のテスト（"n" + "y" の処理が正しいか確認）
        assert_eq!(convert("nya"), "にゃ");
        assert_eq!(convert("nyu"), "にゅ");
        assert_eq!(convert("nyo"), "にょ");
    }

    #[test]
    fn test_fu_hu() {
        // ふの複数表記テスト
        assert_eq!(convert("fu"), "ふ");
        assert_eq!(convert("hu"), "ふ");
    }
}
