//! 変換候補の構造体とソートロジック
//!
//! 辞書検索結果から変換候補を生成し、ユーザーへの表示順序を決定する。

use crate::conversion::ConversionMode;
use crate::dictionary::DictEntry;

/// 候補の種類
///
/// 変換候補がどのような文字種であるかを表す列挙型。
/// ソート時のグループ判定にも使用する。
///
/// `Kanji` / `KanjiWithOkuri` は辞書由来の候補（本家の漢字グループ。送りなし / 送りあり）。
/// `Hiragana` / `Katakana` / `AlphabetZenkaku` / `AlphabetHankaku` は入力から生成した候補。
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum CandidateKind {
    /// 漢字（辞書由来・送りなし）
    Kanji,
    /// ひらがな（入力から生成）
    Hiragana,
    /// カタカナ（入力から生成）
    Katakana,
    /// 送り仮名付き漢字（辞書由来・送りあり）
    KanjiWithOkuri,
    /// 全角英字（入力から生成）
    AlphabetZenkaku,
    /// 半角英字（入力から生成）
    AlphabetHankaku,
}

/// 変換候補
///
/// 辞書検索から得られた1つの変換候補を表す。
/// 表示文字列・読み・種類・類似度スコア・選択頻度を保持する。
#[derive(Debug, Clone)]
pub struct Candidate {
    /// 表示用文字列（例: "漢字"）
    pub display: String,
    /// 読み仮名（例: "かんじ"）
    pub reading: String,
    /// 候補の種類
    pub kind: CandidateKind,
    /// Jaro-Winkler類似度スコア（0.0〜1.0）
    pub score: f64,
    /// ユーザー辞書における選択頻度
    pub frequency: u32,
    /// 候補の層（D-96、03.1-01）。0 = 完全一致 と JW=1.0、1 = SymSpell（距離1）、
    /// 2 = JW<1.0。値が小さいほど優先。JW<1.0のスコアは0.94〜1.0未満で連続する
    /// ため、SymSpellを「JW=1.0の後・JW<1.0の前」に置くことは単一のscore値では
    /// 表現できず、独立フィールドとして持つ。生成候補（ひらがな・カタカナ・
    /// 全角英字・半角英字）は`group_rank`で辞書候補とは別グループに分かれる
    /// ため、常に`0`固定でよい。
    pub tier: u8,
    /// 学習用の組（辞書キー, 辞書上の生の語）（D-33）
    ///
    /// 辞書引きで得た候補（`build_candidates`経由）だけが`Some`になる。
    /// 生成候補（ひらがな・カタカナ・全角英字・半角英字）は`None`（D-32の
    /// 来歴判定はこのフィールドの`Some`/`None`だけで行う。`CandidateKind`は
    /// 使わない）。`display`/`reading`が送り仮名付加や`#`置換で変形した
    /// あとも、ここには辞書の生データ（変形前の読みと語）が残る。
    pub learn_pair: Option<(String, String)>,
}

/// 変換モードごとのグループ順位を返す（値が小さいほど優先。D-07）
///
/// - 大文字あり（`KanjiConvert` / `KanjiWithOkuri` / `OkuriMarker`）:
///   漢字（送りあり/なし、同一グループ）→ ひらがな → カタカナ → 全角英字 → 半角英字
/// - 全小文字（`HiraganaOnly`）:
///   ひらがな → カタカナ → 全角英字 → 半角英字 → 漢字（送りあり/なし、同一グループ）
fn group_rank(kind: &CandidateKind, mode: ConversionMode) -> u8 {
    match mode {
        ConversionMode::HiraganaOnly => match kind {
            CandidateKind::Hiragana => 0,
            CandidateKind::Katakana => 1,
            CandidateKind::AlphabetZenkaku => 2,
            CandidateKind::AlphabetHankaku => 3,
            CandidateKind::Kanji | CandidateKind::KanjiWithOkuri => 4,
        },
        ConversionMode::KanjiConvert
        | ConversionMode::KanjiWithOkuri
        | ConversionMode::OkuriMarker => match kind {
            CandidateKind::Kanji | CandidateKind::KanjiWithOkuri => 0,
            CandidateKind::Hiragana => 1,
            CandidateKind::Katakana => 2,
            CandidateKind::AlphabetZenkaku => 3,
            CandidateKind::AlphabetHankaku => 4,
        },
    }
}

/// 変換候補リストをソートする
///
/// 以下の優先順位でソートを行う（D-07 / D-96）:
/// 1. グループ順位（昇順） - 変換モードに応じた固定カテゴリ順
/// 2. 選択頻度（降順） - グループ内でのみ効く
/// 3. 層（tier、昇順） - 完全一致/JW=1.0(0) → SymSpell(1) → JW<1.0(2)。
///    frequencyの後ろに置くことで、学習した候補がグループ内で最優先という
///    既存の振る舞い（D-07/Phase 01.4）が変わらない
/// 4. 類似度スコア（降順） - 同一tier内でのみ効く
pub fn sort_candidates(candidates: &mut [Candidate], mode: ConversionMode) {
    candidates.sort_by(|a, b| {
        group_rank(&a.kind, mode)
            .cmp(&group_rank(&b.kind, mode))
            .then_with(|| b.frequency.cmp(&a.frequency))
            .then_with(|| a.tier.cmp(&b.tier))
            .then_with(|| {
                b.score
                    .partial_cmp(&a.score)
                    .unwrap_or(std::cmp::Ordering::Equal)
            })
    });
}

/// 辞書エントリから変換候補リストを生成する
///
/// 指定された読み・類似度スコア・層（tier、D-96）を使って、辞書エントリ群を
/// 変換候補に変換する。候補の種類は表示文字列の文字種から自動判定する。
/// 辞書由来の候補を作る**唯一**の関数であり、`learn_pair`に
/// `(reading, entry.word)`（変形前の生データ）を設定する（D-33）。
/// `tier`は呼び出し元（`lookup_dictionary_exact`は0、SymSpell層は1、
/// JW<1.0のあいまい検索は2）が明示的に渡す。
pub fn build_candidates(
    reading: &str,
    entries: &[DictEntry],
    score: f64,
    tier: u8,
) -> Vec<Candidate> {
    entries
        .iter()
        .map(|entry| {
            let kind = classify_dictionary_kind(&entry.word);
            Candidate {
                display: entry.word.clone(),
                reading: reading.to_string(),
                kind,
                score,
                frequency: entry.frequency,
                tier,
                learn_pair: Some((reading.to_string(), entry.word.clone())),
            }
        })
        .collect()
}

/// ひらがなフォールバック候補を生成する
///
/// 辞書に該当する変換候補がない場合に、読みそのものをひらがな候補として返す。
/// スコアは1.0（完全一致）、頻度は0とする。
pub fn hiragana_candidate(reading: &str) -> Candidate {
    Candidate {
        display: reading.to_string(),
        reading: reading.to_string(),
        kind: CandidateKind::Hiragana,
        score: 1.0,
        frequency: 0,
        tier: 0,
        learn_pair: None,
    }
}

/// カタカナ候補を生成する
///
/// ひらがなの読みをカタカナに変換して候補を生成する。
/// スコアは1.0（完全一致）、頻度は0とする。
pub fn katakana_candidate(reading: &str) -> Candidate {
    let katakana = hiragana_to_katakana(reading);
    Candidate {
        display: katakana,
        reading: reading.to_string(),
        kind: CandidateKind::Katakana,
        score: 1.0,
        frequency: 0,
        tier: 0,
        learn_pair: None,
    }
}

/// 全角英字候補を生成する（D-05）
///
/// 入力したローマ字バッファそのもの（大文字小文字を保持）を全角に変換して表示する。
/// スコアは1.0（完全一致）、頻度は0とする。
pub fn alphabet_zenkaku_candidate(raw: &str) -> Candidate {
    Candidate {
        display: ascii_to_fullwidth(raw),
        reading: raw.to_string(),
        kind: CandidateKind::AlphabetZenkaku,
        score: 1.0,
        frequency: 0,
        tier: 0,
        learn_pair: None,
    }
}

/// 半角英字候補を生成する（D-05）
///
/// 入力したローマ字バッファそのもの（大文字小文字を保持）をそのまま表示する。
/// スコアは1.0（完全一致）、頻度は0とする。
pub fn alphabet_hankaku_candidate(raw: &str) -> Candidate {
    Candidate {
        display: raw.to_string(),
        reading: raw.to_string(),
        kind: CandidateKind::AlphabetHankaku,
        score: 1.0,
        frequency: 0,
        tier: 0,
        learn_pair: None,
    }
}

/// 半角ASCIIを全角（Fullwidth Forms）に変換する
///
/// 印字可能ASCII（U+0021〜U+007E）は固定オフセット+0xFEE0でU+FF01〜U+FF5Eに、
/// 半角スペース（U+0020）はU+3000（全角スペース）に個別対応する。
/// それ以外の文字（すでに全角の文字等）はそのまま保持する。
fn ascii_to_fullwidth(input: &str) -> String {
    input
        .chars()
        .map(|c| match c {
            ' ' => '\u{3000}',
            '\x21'..='\x7e' => char::from_u32(c as u32 + 0xFEE0).unwrap_or(c),
            _ => c,
        })
        .collect()
}

/// ひらがなをカタカナに変換する
///
/// Unicodeコードポイントにおいて、ひらがな（ぁ U+3041 〜 ん U+3093）は
/// 対応するカタカナ（ァ U+30A1 〜 ン U+30B3）と0x60の差がある。
/// この差を利用して変換を行う。ひらがな範囲外の文字はそのまま保持する。
fn hiragana_to_katakana(input: &str) -> String {
    input
        .chars()
        .map(|c| {
            // ぁ(U+3041) 〜 ん(U+3093) の範囲をカタカナに変換
            if ('\u{3041}'..='\u{3093}').contains(&c) {
                char::from_u32(c as u32 + 0x60).unwrap_or(c)
            } else {
                c
            }
        })
        .collect()
}

/// 辞書エントリの表示文字列から候補の種類を判定する（D-07）
///
/// 漢字とひらがなの両方を含めば送り仮名付き（`KanjiWithOkuri`）、
/// それ以外（漢字のみ・ひらがなのみ・カタカナのみ）は`Kanji`とする。
/// 辞書由来の語はかな・カタカナ表記でも辞書（漢字）グループに入る
/// （本家sekka-henkanが辞書結果をそのまま先頭に置くことに合わせた解釈）。
fn classify_dictionary_kind(word: &str) -> CandidateKind {
    let has_kanji = word.chars().any(is_kanji);
    let has_hiragana = word.chars().any(is_hiragana);

    if has_kanji && has_hiragana {
        CandidateKind::KanjiWithOkuri
    } else {
        CandidateKind::Kanji
    }
}

/// 文字がCJK統合漢字であるか判定する
fn is_kanji(c: char) -> bool {
    ('\u{4E00}'..='\u{9FFF}').contains(&c)
        || ('\u{3400}'..='\u{4DBF}').contains(&c)
        || ('\u{F900}'..='\u{FAFF}').contains(&c)
}

/// 文字がひらがなであるか判定する
fn is_hiragana(c: char) -> bool {
    ('\u{3041}'..='\u{309F}').contains(&c)
}

/// 数字（0-9）に対応する漢数字（位の重みなし）
const KANJI_DIGITS: [char; 10] = ['〇', '一', '二', '三', '四', '五', '六', '七', '八', '九'];

/// グループ内（4桁）の位（本家`sekka-kurai1`と同じ4要素）
const KURAI1: [&str; 4] = ["", "十", "百", "千"];

/// 4桁グループ間の位。本家`sekka-kurai2`（`["", "万", "億", "兆", "京"]`）の5要素を
/// 京の上へ日本語の標準的な万進の位で継ぎ足し、13要素（上限52桁）に拡張した（D-31）。
/// 先頭5要素は本家と同一なので、20桁以下の出力は本家テストベクタと1文字も変わらない。
/// `秭`はBMP内の異体字を採る（非BMPの`𥝱`は避けた）。
const KURAI2: [&str; 13] = [
    "", "万", "億", "兆", "京", "垓", "秭", "穣", "溝", "澗", "正", "載", "極",
];

/// `#1`/`#2`/`#3`の数字変換を行う（本家`emacs/sekka-sharp-number.el:84-102`の移植、D-21）
///
/// - `#1`: 半角→全角（既存`ascii_to_fullwidth`に委譲）
/// - `#2`: 各桁を独立に漢数字へ写す（位の重みなし）
/// - `#3`: 位取り漢数字（`kansuuji`）
/// - それ以外（`#0`等の未知タイプ）: 無変換（本家の`(t num-str)`フォールバック）
///
/// 桁の取り出しは`char::to_digit(10)`を使い、数字以外の文字が混ざっていた場合は
/// その文字だけ変換せずそのまま残す（`unwrap_or`によるフォールバック、T-01.3-02）。
pub fn sharp_number(type_str: &str, num_str: &str) -> String {
    match type_str {
        "#1" => ascii_to_fullwidth(num_str),
        "#2" => num_str
            .chars()
            .map(|c| {
                c.to_digit(10)
                    .and_then(|d| KANJI_DIGITS.get(d as usize).copied())
                    .unwrap_or(c)
            })
            .collect(),
        "#3" => kansuuji(num_str),
        _ => num_str.to_string(),
    }
}

/// 位取り漢数字（本家`emacs/sekka-sharp-number.el:53-82`の移植、D-21/D-31）
///
/// 下位4桁ずつのグループに区切り、グループごとに`kansuuji_sen`で位取りしたうえで
/// `KURAI2`の位を連結する。全桁が`0`のグループはスキップする（`"1000000000002"`が
/// `"一兆二"`になるのはこの規則）。グループ添字が`KURAI2`の範囲を超えたら
/// （53桁以上、D-31の終端）位取り漢数字への変換を諦め、`num_str`をそのまま返す
/// 無変換フォールバックにする。`KURAI2`の直接インデックス参照はせず、
/// `get`による境界安全な取り出しにする（T-01.3-01）。
fn kansuuji(num_str: &str) -> String {
    let chars: Vec<char> = num_str.chars().collect();
    // 下位4桁ずつに区切る。groups[0] が一の位グループ（末尾4桁）になる順で積む
    let mut groups: Vec<String> = Vec::new();
    let mut end = chars.len();
    while end > 0 {
        let start = end.saturating_sub(4);
        groups.push(chars[start..end].iter().collect());
        end = start;
    }

    let mut result = String::new();
    for (gi, group) in groups.iter().enumerate() {
        let Some(kurai2) = KURAI2.get(gi) else {
            // 53桁以上（KURAI2の範囲外）。中身が全ゼロでも無条件にフォールバックする
            // （WR-01: ゼロスキップより先に境界チェックする）（T-01.3-01）
            return num_str.to_string();
        };
        if group.chars().all(|c| c == '0') {
            continue;
        }
        result = format!("{}{}{}", kansuuji_sen(group), kurai2, result);
    }

    if result.is_empty() {
        // 全桁が0（例: "0"、"00"）のときは「〇」を返す（CR-01: 全桁ゼロで空文字列になる穴を塞ぐ）
        KANJI_DIGITS[0].to_string()
    } else {
        result
    }
}

/// 4桁グループの位取り漢数字（本家`emacs/sekka-sharp-number.el:30-51`の移植、D-21）
///
/// 最大4桁のグループを下位桁から処理し、桁の重み（`KURAI1`）を付ける。桁の値が`0`
/// のときは何も出さない。桁の値が`1`でかつ位が空でないとき（十／百／千）は数字を
/// 出さず位だけ出す（`"10"`が`"十"`、`"1000"`が`"千"`になるのはこの規則）。位が空
/// （一の位）のときは数字だけを出す。下位から積んだので最後に上位→下位の順へ
/// 並べ直して連結する。
fn kansuuji_sen(group: &str) -> String {
    let digits: Vec<u32> = group
        .chars()
        .rev()
        .map(|c| c.to_digit(10).unwrap_or(0))
        .collect();
    let mut parts = Vec::new();
    for (i, &d) in digits.iter().enumerate() {
        let kurai = KURAI1.get(i).copied().unwrap_or("");
        let digit_char = KANJI_DIGITS.get(d as usize).copied().unwrap_or('〇');
        let part = match d {
            0 => String::new(),
            1 if !kurai.is_empty() => kurai.to_string(),
            _ if kurai.is_empty() => digit_char.to_string(),
            _ => format!("{}{}", digit_char, kurai),
        };
        parts.push(part);
    }
    parts.into_iter().rev().collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn ひらがなからカタカナへの変換() {
        assert_eq!(hiragana_to_katakana("かんじ"), "カンジ");
        assert_eq!(hiragana_to_katakana("ひらがな"), "ヒラガナ");
        assert_eq!(hiragana_to_katakana("あいうえお"), "アイウエオ");
    }

    #[test]
    fn ひらがな以外の文字はそのまま保持() {
        // 漢字やASCII文字はそのまま
        assert_eq!(hiragana_to_katakana("abc"), "abc");
        assert_eq!(hiragana_to_katakana("漢字"), "漢字");
        // 混在した場合はひらがな部分のみ変換
        assert_eq!(hiragana_to_katakana("あbc"), "アbc");
    }

    #[test]
    fn 辞書候補の種類判定() {
        assert_eq!(classify_dictionary_kind("漢字"), CandidateKind::Kanji);
        assert_eq!(
            classify_dictionary_kind("感じる"),
            CandidateKind::KanjiWithOkuri
        );
        assert_eq!(classify_dictionary_kind("ひらがな"), CandidateKind::Kanji);
        assert_eq!(classify_dictionary_kind("カタカナ"), CandidateKind::Kanji);
    }

    #[test]
    fn 頻度によるソート() {
        let mut candidates = vec![
            Candidate {
                display: "漢字A".to_string(),
                reading: "かんじ".to_string(),
                kind: CandidateKind::Kanji,
                score: 0.9,
                frequency: 1,
                tier: 0,
                learn_pair: None,
            },
            Candidate {
                display: "漢字B".to_string(),
                reading: "かんじ".to_string(),
                kind: CandidateKind::Kanji,
                score: 0.9,
                frequency: 10,
                tier: 0,
                learn_pair: None,
            },
            Candidate {
                display: "漢字C".to_string(),
                reading: "かんじ".to_string(),
                kind: CandidateKind::Kanji,
                score: 0.9,
                frequency: 5,
                tier: 0,
                learn_pair: None,
            },
        ];

        sort_candidates(&mut candidates, ConversionMode::KanjiConvert);

        assert_eq!(candidates[0].display, "漢字B");
        assert_eq!(candidates[1].display, "漢字C");
        assert_eq!(candidates[2].display, "漢字A");
    }

    #[test]
    fn スコアによるソート() {
        let mut candidates = vec![
            Candidate {
                display: "感じ".to_string(),
                reading: "かんじ".to_string(),
                kind: CandidateKind::KanjiWithOkuri,
                score: 0.7,
                frequency: 0,
                tier: 0,
                learn_pair: None,
            },
            Candidate {
                display: "漢字".to_string(),
                reading: "かんじ".to_string(),
                kind: CandidateKind::Kanji,
                score: 0.95,
                frequency: 0,
                tier: 0,
                learn_pair: None,
            },
            Candidate {
                display: "幹事".to_string(),
                reading: "かんじ".to_string(),
                kind: CandidateKind::Kanji,
                score: 0.85,
                frequency: 0,
                tier: 0,
                learn_pair: None,
            },
        ];

        sort_candidates(&mut candidates, ConversionMode::KanjiConvert);

        // 頻度が同じなのでスコア降順
        assert_eq!(candidates[0].display, "漢字");
        assert_eq!(candidates[1].display, "幹事");
        assert_eq!(candidates[2].display, "感じ");
    }

    #[test]
    fn 大文字ありモードのグループ順() {
        // 6種を逆順（AlphabetHankaku → AlphabetZenkaku → Katakana → Hiragana →
        // KanjiWithOkuri → Kanji）に並べても、大文字ありモードでは
        // Kanji・KanjiWithOkuri（同一グループ、元の順）→ Hiragana → Katakana →
        // AlphabetZenkaku → AlphabetHankaku になる（D-07）。
        let mut candidates = vec![
            Candidate {
                display: "Ka".to_string(),
                reading: "Ka".to_string(),
                kind: CandidateKind::AlphabetHankaku,
                score: 1.0,
                frequency: 0,
                tier: 0,
                learn_pair: None,
            },
            Candidate {
                display: "Ｋａ".to_string(),
                reading: "Ka".to_string(),
                kind: CandidateKind::AlphabetZenkaku,
                score: 1.0,
                frequency: 0,
                tier: 0,
                learn_pair: None,
            },
            Candidate {
                display: "カ".to_string(),
                reading: "か".to_string(),
                kind: CandidateKind::Katakana,
                score: 1.0,
                frequency: 0,
                tier: 0,
                learn_pair: None,
            },
            Candidate {
                display: "か".to_string(),
                reading: "か".to_string(),
                kind: CandidateKind::Hiragana,
                score: 1.0,
                frequency: 0,
                tier: 0,
                learn_pair: None,
            },
            Candidate {
                display: "感じる".to_string(),
                reading: "かんじ".to_string(),
                kind: CandidateKind::KanjiWithOkuri,
                score: 1.0,
                frequency: 0,
                tier: 0,
                learn_pair: None,
            },
            Candidate {
                display: "漢字".to_string(),
                reading: "かんじ".to_string(),
                kind: CandidateKind::Kanji,
                score: 1.0,
                frequency: 0,
                tier: 0,
                learn_pair: None,
            },
        ];

        sort_candidates(&mut candidates, ConversionMode::KanjiConvert);

        assert_eq!(candidates[0].kind, CandidateKind::KanjiWithOkuri);
        assert_eq!(candidates[1].kind, CandidateKind::Kanji);
        assert_eq!(candidates[2].kind, CandidateKind::Hiragana);
        assert_eq!(candidates[3].kind, CandidateKind::Katakana);
        assert_eq!(candidates[4].kind, CandidateKind::AlphabetZenkaku);
        assert_eq!(candidates[5].kind, CandidateKind::AlphabetHankaku);
    }

    #[test]
    fn 全小文字モードのグループ順() {
        // 全小文字モードでは Hiragana → Katakana → AlphabetZenkaku →
        // AlphabetHankaku → Kanji・KanjiWithOkuri（同一グループ、元の順）になる（D-07）。
        let mut candidates = vec![
            Candidate {
                display: "漢字".to_string(),
                reading: "かんじ".to_string(),
                kind: CandidateKind::Kanji,
                score: 1.0,
                frequency: 0,
                tier: 0,
                learn_pair: None,
            },
            Candidate {
                display: "感じる".to_string(),
                reading: "かんじ".to_string(),
                kind: CandidateKind::KanjiWithOkuri,
                score: 1.0,
                frequency: 0,
                tier: 0,
                learn_pair: None,
            },
            Candidate {
                display: "Ka".to_string(),
                reading: "Ka".to_string(),
                kind: CandidateKind::AlphabetHankaku,
                score: 1.0,
                frequency: 0,
                tier: 0,
                learn_pair: None,
            },
            Candidate {
                display: "Ｋａ".to_string(),
                reading: "Ka".to_string(),
                kind: CandidateKind::AlphabetZenkaku,
                score: 1.0,
                frequency: 0,
                tier: 0,
                learn_pair: None,
            },
            Candidate {
                display: "カ".to_string(),
                reading: "か".to_string(),
                kind: CandidateKind::Katakana,
                score: 1.0,
                frequency: 0,
                tier: 0,
                learn_pair: None,
            },
            Candidate {
                display: "か".to_string(),
                reading: "か".to_string(),
                kind: CandidateKind::Hiragana,
                score: 1.0,
                frequency: 0,
                tier: 0,
                learn_pair: None,
            },
        ];

        sort_candidates(&mut candidates, ConversionMode::HiraganaOnly);

        assert_eq!(candidates[0].kind, CandidateKind::Hiragana);
        assert_eq!(candidates[1].kind, CandidateKind::Katakana);
        assert_eq!(candidates[2].kind, CandidateKind::AlphabetZenkaku);
        assert_eq!(candidates[3].kind, CandidateKind::AlphabetHankaku);
        assert_eq!(candidates[4].kind, CandidateKind::Kanji);
        assert_eq!(candidates[5].kind, CandidateKind::KanjiWithOkuri);
    }

    #[test]
    fn 頻度はグループをまたがない() {
        // 大文字ありで frequency 100 の Katakana は frequency 0 の Kanji より後
        let mut candidates = vec![
            Candidate {
                display: "カンジ".to_string(),
                reading: "かんじ".to_string(),
                kind: CandidateKind::Katakana,
                score: 1.0,
                frequency: 100,
                tier: 0,
                learn_pair: None,
            },
            Candidate {
                display: "漢字".to_string(),
                reading: "かんじ".to_string(),
                kind: CandidateKind::Kanji,
                score: 1.0,
                frequency: 0,
                tier: 0,
                learn_pair: None,
            },
        ];
        sort_candidates(&mut candidates, ConversionMode::KanjiConvert);
        assert_eq!(candidates[0].kind, CandidateKind::Kanji);
        assert_eq!(candidates[1].kind, CandidateKind::Katakana);

        // 全小文字で frequency 100 の Kanji は frequency 0 の Hiragana より後
        let mut candidates2 = vec![
            Candidate {
                display: "漢字".to_string(),
                reading: "かんじ".to_string(),
                kind: CandidateKind::Kanji,
                score: 1.0,
                frequency: 100,
                tier: 0,
                learn_pair: None,
            },
            Candidate {
                display: "かんじ".to_string(),
                reading: "かんじ".to_string(),
                kind: CandidateKind::Hiragana,
                score: 1.0,
                frequency: 0,
                tier: 0,
                learn_pair: None,
            },
        ];
        sort_candidates(&mut candidates2, ConversionMode::HiraganaOnly);
        assert_eq!(candidates2[0].kind, CandidateKind::Hiragana);
        assert_eq!(candidates2[1].kind, CandidateKind::Kanji);
    }

    #[test]
    fn tierが低い方が優先されfrequencyとscoreの間で効く() {
        // D-96: tierはfrequencyの後ろ・scoreの前で比較される。tier1の候補が
        // tier0の候補よりscoreが高くても、tier0が勝つ（同一グループ・同一
        // frequency）。
        let mut candidates = vec![
            Candidate {
                display: "SymSpell候補".to_string(),
                reading: "かんじ".to_string(),
                kind: CandidateKind::Kanji,
                score: 1.0,
                frequency: 0,
                tier: 1,
                learn_pair: None,
            },
            Candidate {
                display: "完全一致候補".to_string(),
                reading: "かんじ".to_string(),
                kind: CandidateKind::Kanji,
                score: 0.5,
                frequency: 0,
                tier: 0,
                learn_pair: None,
            },
        ];
        sort_candidates(&mut candidates, ConversionMode::KanjiConvert);
        assert_eq!(candidates[0].display, "完全一致候補");
        assert_eq!(candidates[1].display, "SymSpell候補");
    }

    #[test]
    fn tierが同じならscore降順は既存どおり() {
        // tierが同じなら従来どおりscore降順で比較される（D-96で既存の振る舞いは
        // 変わらないことの確認）。
        let mut candidates = vec![
            Candidate {
                display: "低スコア".to_string(),
                reading: "かんじ".to_string(),
                kind: CandidateKind::Kanji,
                score: 0.5,
                frequency: 0,
                tier: 1,
                learn_pair: None,
            },
            Candidate {
                display: "高スコア".to_string(),
                reading: "かんじ".to_string(),
                kind: CandidateKind::Kanji,
                score: 0.9,
                frequency: 0,
                tier: 1,
                learn_pair: None,
            },
        ];
        sort_candidates(&mut candidates, ConversionMode::KanjiConvert);
        assert_eq!(candidates[0].display, "高スコア");
        assert_eq!(candidates[1].display, "低スコア");
    }

    #[test]
    fn 複合条件のソート() {
        let mut candidates = vec![
            Candidate {
                display: "かんじ".to_string(),
                reading: "かんじ".to_string(),
                kind: CandidateKind::Hiragana,
                score: 1.0,
                frequency: 0,
                tier: 0,
                learn_pair: None,
            },
            Candidate {
                display: "漢字".to_string(),
                reading: "かんじ".to_string(),
                kind: CandidateKind::Kanji,
                score: 0.9,
                frequency: 5,
                tier: 0,
                learn_pair: None,
            },
            Candidate {
                display: "幹事".to_string(),
                reading: "かんじ".to_string(),
                kind: CandidateKind::Kanji,
                score: 0.85,
                frequency: 5,
                tier: 0,
                learn_pair: None,
            },
        ];

        sort_candidates(&mut candidates, ConversionMode::KanjiConvert);

        // 頻度5の候補が先、その中でスコア順
        assert_eq!(candidates[0].display, "漢字");
        assert_eq!(candidates[1].display, "幹事");
        assert_eq!(candidates[2].display, "かんじ");
    }

    #[test]
    fn 辞書エントリから候補を生成() {
        let entries = vec![
            DictEntry::new("漢字"),
            DictEntry::new("感じる").with_frequency(3),
        ];

        let candidates = build_candidates("かんじ", &entries, 0.9, 0);

        assert_eq!(candidates.len(), 2);
        assert_eq!(candidates[0].display, "漢字");
        assert_eq!(candidates[0].reading, "かんじ");
        assert_eq!(candidates[0].kind, CandidateKind::Kanji);
        assert_eq!(candidates[0].score, 0.9);
        assert_eq!(candidates[0].frequency, 0);

        assert_eq!(candidates[1].display, "感じる");
        assert_eq!(candidates[1].kind, CandidateKind::KanjiWithOkuri);
        assert_eq!(candidates[1].frequency, 3);
    }

    #[test]
    fn ひらがなフォールバック候補の生成() {
        let candidate = hiragana_candidate("かんじ");

        assert_eq!(candidate.display, "かんじ");
        assert_eq!(candidate.reading, "かんじ");
        assert_eq!(candidate.kind, CandidateKind::Hiragana);
        assert_eq!(candidate.score, 1.0);
        assert_eq!(candidate.frequency, 0);
    }

    #[test]
    fn カタカナ候補の生成() {
        let candidate = katakana_candidate("かんじ");

        assert_eq!(candidate.display, "カンジ");
        assert_eq!(candidate.reading, "かんじ");
        assert_eq!(candidate.kind, CandidateKind::Katakana);
        assert_eq!(candidate.score, 1.0);
        assert_eq!(candidate.frequency, 0);
    }

    #[test]
    fn 全角英字への変換() {
        assert_eq!(ascii_to_fullwidth("Kanji"), "Ｋａｎｊｉ");
        assert_eq!(ascii_to_fullwidth("ko-hi-"), "ｋｏ－ｈｉ－");
        assert_eq!(ascii_to_fullwidth("~"), "～");
        assert_eq!(ascii_to_fullwidth(" "), "\u{3000}");
        assert_eq!(ascii_to_fullwidth("あ"), "あ");
    }

    #[test]
    fn 英字候補の生成() {
        let hankaku = alphabet_hankaku_candidate("kanJi");
        assert_eq!(hankaku.display, "kanJi");
        assert_eq!(hankaku.kind, CandidateKind::AlphabetHankaku);
        assert_eq!(hankaku.score, 1.0);
        assert_eq!(hankaku.frequency, 0);

        let zenkaku = alphabet_zenkaku_candidate("kanJi");
        assert_eq!(zenkaku.display, "ｋａｎＪｉ");
        assert_eq!(zenkaku.kind, CandidateKind::AlphabetZenkaku);
        assert_eq!(zenkaku.score, 1.0);
        assert_eq!(zenkaku.frequency, 0);
    }

    #[test]
    fn 空のエントリリストから候補を生成() {
        let candidates = build_candidates("かんじ", &[], 0.9, 0);
        assert!(candidates.is_empty());
    }

    #[test]
    fn 空文字列の候補生成() {
        let candidate = hiragana_candidate("");
        assert_eq!(candidate.display, "");

        let candidate = katakana_candidate("");
        assert_eq!(candidate.display, "");
    }

    // === #1/#2/#3変換・位取り漢数字（D-21/D-31。本家emacs/sekka-tests.el:139-216のテストベクタ） ===

    #[test]
    fn sharp_numberの1は半角を全角にする() {
        for (input, expected) in [
            ("1", "１"),
            ("0123456789", "０１２３４５６７８９"),
            (
                "01234567890123456789",
                "０１２３４５６７８９０１２３４５６７８９",
            ),
        ] {
            assert_eq!(sharp_number("#1", input), expected, "input={:?}", input);
        }
    }

    #[test]
    fn sharp_numberの2は各桁を漢数字にする() {
        for (input, expected) in [
            ("1", "一"),
            ("5500", "五五〇〇"),
            ("0123456789", "〇一二三四五六七八九"),
        ] {
            assert_eq!(sharp_number("#2", input), expected, "input={:?}", input);
        }
    }

    #[test]
    fn kansuuji_senの各ケース() {
        for (input, expected) in [
            ("1", "一"),
            ("10", "十"),
            ("100", "百"),
            ("1000", "千"),
            ("5500", "五千五百"),
            ("5555", "五千五百五十五"),
            ("9999", "九千九百九十九"),
        ] {
            assert_eq!(kansuuji_sen(input), expected, "input={:?}", input);
        }
    }

    #[test]
    fn kansuujiの各ケース() {
        for (input, expected) in [
            // CR-01: 全桁ゼロの入力は空文字列ではなく「〇」を返す
            ("0", "〇"),
            ("00", "〇"),
            ("10000", "一万"),
            ("100000000", "一億"),
            ("1000000000", "十億"),
            ("1000000000000", "一兆"),
            ("1000000000002", "一兆二"),
            ("0123456789", "一億二千三百四十五万六千七百八十九"),
            (
                "98765432109876543210",
                "九千八百七十六京五千四百三十二兆千九十八億七千六百五十四万三千二百十",
            ),
        ] {
            assert_eq!(kansuuji(input), expected, "input={:?}", input);
        }
    }

    #[test]
    fn sharp_numberの3は位取り漢数字にする() {
        for (input, expected) in [
            ("5500", "五千五百"),
            ("55555", "五万五千五百五十五"),
            ("0123456789", "一億二千三百四十五万六千七百八十九"),
            // CR-01: 全桁ゼロの入力は「〇」になる（NumberOnly/NumberPrefixedの#3経路）
            ("0", "〇"),
            ("00", "〇"),
        ] {
            assert_eq!(sharp_number("#3", input), expected, "input={:?}", input);
        }
    }

    #[test]
    fn sharp_numberの未知タイプは無変換() {
        assert_eq!(sharp_number("#0", "2023"), "2023");
    }

    #[test]
    fn kansuujiは52桁で極を含み53桁以上は無変換でpanicしない() {
        // D-31の終端: 52桁（KURAI2の上限ちょうど）は位取り漢数字になり「極」を含む。
        // 53桁（KURAI2の範囲外）は無変換フォールバックで入力の数字列そのものが返る。
        // どちらもpanicしない（T-01.3-01）。
        let digits_52 = "9".repeat(52);
        let result_52 = sharp_number("#3", &digits_52);
        assert!(
            result_52.contains('極'),
            "52桁は位取り漢数字になり「極」を含むはず: {:?}",
            result_52
        );

        let digits_53 = "9".repeat(53);
        let result_53 = sharp_number("#3", &digits_53);
        assert_eq!(
            result_53, digits_53,
            "53桁は無変換フォールバックで入力そのままが返るはず"
        );
    }

    #[test]
    fn kansuujiは超過グループが全ゼロでも53桁は無変換フォールバックする() {
        // WR-01: 53桁目（KURAI2の範囲外、13番目のグループ）が全ゼロでも、
        // ゼロスキップより先に境界チェックするため無条件にフォールバックする。
        let digits_53_leading_zero = format!("0{}", "9".repeat(52));
        let result = sharp_number("#3", &digits_53_leading_zero);
        assert_eq!(
            result, digits_53_leading_zero,
            "先頭桁が0でも53桁は無変換フォールバックで入力そのままが返るはず"
        );
    }
}
