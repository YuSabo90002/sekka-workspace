//! 変換候補の構造体とソートロジック
//!
//! 辞書検索結果から変換候補を生成し、ユーザーへの表示順序を決定する。

use crate::dictionary::DictEntry;

/// 候補の種類
///
/// 変換候補がどのような文字種であるかを表す列挙型。
/// ソート時の優先度判定にも使用する。
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum CandidateKind {
    /// 漢字
    Kanji,
    /// ひらがな
    Hiragana,
    /// カタカナ
    Katakana,
    /// 送り仮名付き漢字
    KanjiWithOkuri,
}

impl CandidateKind {
    /// ソート用の優先度を返す（値が小さいほど優先）
    ///
    /// 漢字 > 送り仮名付き漢字 > ひらがな > カタカナ の順で優先する。
    fn priority(&self) -> u8 {
        match self {
            CandidateKind::Kanji => 0,
            CandidateKind::KanjiWithOkuri => 1,
            CandidateKind::Hiragana => 2,
            CandidateKind::Katakana => 3,
        }
    }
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
}

/// 変換候補リストをソートする
///
/// 以下の優先順位でソートを行う:
/// 1. 選択頻度（降順） - ユーザーの使用頻度が高い候補を優先
/// 2. 類似度スコア（降順） - マッチ精度が高い候補を優先
/// 3. 種類の優先度（昇順） - 漢字 > 送り仮名付き漢字 > ひらがな > カタカナ
pub fn sort_candidates(candidates: &mut [Candidate]) {
    candidates.sort_by(|a, b| {
        // 第1キー: 頻度（降順）
        b.frequency
            .cmp(&a.frequency)
            // 第2キー: スコア（降順）
            .then_with(|| {
                b.score
                    .partial_cmp(&a.score)
                    .unwrap_or(std::cmp::Ordering::Equal)
            })
            // 第3キー: 種類の優先度（昇順）
            .then_with(|| a.kind.priority().cmp(&b.kind.priority()))
    });
}

/// 辞書エントリから変換候補リストを生成する
///
/// 指定された読みと類似度スコアを使って、辞書エントリ群を
/// 変換候補に変換する。候補の種類は表示文字列の文字種から自動判定する。
pub fn build_candidates(
    reading: &str,
    entries: &[DictEntry],
    score: f64,
) -> Vec<Candidate> {
    entries
        .iter()
        .map(|entry| {
            let kind = classify_kind(&entry.word);
            Candidate {
                display: entry.word.clone(),
                reading: reading.to_string(),
                kind,
                score,
                frequency: entry.frequency,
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
    }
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

/// 表示文字列の文字種から候補の種類を判定する
///
/// 先頭文字を基準に判定する:
/// - ひらがなのみ → Hiragana
/// - カタカナのみ → Katakana
/// - 漢字を含み、ひらがなも含む → KanjiWithOkuri（送り仮名付き）
/// - 漢字を含む → Kanji
fn classify_kind(word: &str) -> CandidateKind {
    let has_kanji = word.chars().any(is_kanji);
    let has_hiragana = word.chars().any(is_hiragana);
    let has_katakana = word.chars().any(is_katakana);

    if has_kanji && has_hiragana {
        CandidateKind::KanjiWithOkuri
    } else if has_kanji {
        CandidateKind::Kanji
    } else if has_katakana {
        CandidateKind::Katakana
    } else {
        CandidateKind::Hiragana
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

/// 文字がカタカナであるか判定する
fn is_katakana(c: char) -> bool {
    ('\u{30A0}'..='\u{30FF}').contains(&c)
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
    fn 候補の種類判定() {
        assert_eq!(classify_kind("漢字"), CandidateKind::Kanji);
        assert_eq!(classify_kind("ひらがな"), CandidateKind::Hiragana);
        assert_eq!(classify_kind("カタカナ"), CandidateKind::Katakana);
        assert_eq!(classify_kind("感じる"), CandidateKind::KanjiWithOkuri);
        assert_eq!(classify_kind("行う"), CandidateKind::KanjiWithOkuri);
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
            },
            Candidate {
                display: "漢字B".to_string(),
                reading: "かんじ".to_string(),
                kind: CandidateKind::Kanji,
                score: 0.9,
                frequency: 10,
            },
            Candidate {
                display: "漢字C".to_string(),
                reading: "かんじ".to_string(),
                kind: CandidateKind::Kanji,
                score: 0.9,
                frequency: 5,
            },
        ];

        sort_candidates(&mut candidates);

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
            },
            Candidate {
                display: "漢字".to_string(),
                reading: "かんじ".to_string(),
                kind: CandidateKind::Kanji,
                score: 0.95,
                frequency: 0,
            },
            Candidate {
                display: "幹事".to_string(),
                reading: "かんじ".to_string(),
                kind: CandidateKind::Kanji,
                score: 0.85,
                frequency: 0,
            },
        ];

        sort_candidates(&mut candidates);

        // 頻度が同じなのでスコア降順
        assert_eq!(candidates[0].display, "漢字");
        assert_eq!(candidates[1].display, "幹事");
        assert_eq!(candidates[2].display, "感じ");
    }

    #[test]
    fn 種類の優先度によるソート() {
        let mut candidates = vec![
            Candidate {
                display: "カンジ".to_string(),
                reading: "かんじ".to_string(),
                kind: CandidateKind::Katakana,
                score: 1.0,
                frequency: 0,
            },
            Candidate {
                display: "かんじ".to_string(),
                reading: "かんじ".to_string(),
                kind: CandidateKind::Hiragana,
                score: 1.0,
                frequency: 0,
            },
            Candidate {
                display: "漢字".to_string(),
                reading: "かんじ".to_string(),
                kind: CandidateKind::Kanji,
                score: 1.0,
                frequency: 0,
            },
            Candidate {
                display: "感じる".to_string(),
                reading: "かんじ".to_string(),
                kind: CandidateKind::KanjiWithOkuri,
                score: 1.0,
                frequency: 0,
            },
        ];

        sort_candidates(&mut candidates);

        // 頻度・スコアが同じなので種類の優先度順
        assert_eq!(candidates[0].kind, CandidateKind::Kanji);
        assert_eq!(candidates[1].kind, CandidateKind::KanjiWithOkuri);
        assert_eq!(candidates[2].kind, CandidateKind::Hiragana);
        assert_eq!(candidates[3].kind, CandidateKind::Katakana);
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
            },
            Candidate {
                display: "漢字".to_string(),
                reading: "かんじ".to_string(),
                kind: CandidateKind::Kanji,
                score: 0.9,
                frequency: 5,
            },
            Candidate {
                display: "幹事".to_string(),
                reading: "かんじ".to_string(),
                kind: CandidateKind::Kanji,
                score: 0.85,
                frequency: 5,
            },
        ];

        sort_candidates(&mut candidates);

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

        let candidates = build_candidates("かんじ", &entries, 0.9);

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
    fn 空のエントリリストから候補を生成() {
        let candidates = build_candidates("かんじ", &[], 0.9);
        assert!(candidates.is_empty());
    }

    #[test]
    fn 空文字列の候補生成() {
        let candidate = hiragana_candidate("");
        assert_eq!(candidate.display, "");

        let candidate = katakana_candidate("");
        assert_eq!(candidate.display, "");
    }
}
