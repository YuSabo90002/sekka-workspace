//! ローマ字索引の引き当て規則（純粋関数）と、ユーザー辞書用のメモリ索引
//!
//! ビルド時のローマ字索引構築（`dictionary::dict_format::write_dict`）と、
//! 実行時のバケット引き当て（`dictionary::immutable_dict::ImmutableFileDict::roman_bucket`）
//! が共有する、適応プレフィックス長・長さ差足切りの規則を持つ。
//! バケットそのものの構築・保持は行わない（D-59: 実行時はバケットを引くだけ）。
//!
//! 本家 kiyoka/sekka `emacs/sekka-jarowinkler.el` の
//! `sekka-jarowinkler--pick-prefix-length` / `sekka-jarowinkler--length-ok-p` の移植。
//!
//! `MemoryRomanIndex`（D-73）はこの規則を使ってユーザー辞書用のオンメモリ索引を
//! 構築する唯一の例外（バケットを保持する側）。マスター辞書（不変・ビルド時索引）
//! とは異なり、ユーザー辞書は実行時に増分追加が必要なため、専用のメモリ構造を持つ。

use std::collections::BTreeMap;

use crate::dictionary::RomanKey;
use crate::kana_romaji::kana_to_hepburn;

/// 正準ローマ字長がこれ未満のキーは索引に入れない（本家準拠）。
pub const MIN_INDEX_ROMAN_LEN: usize = 2;

/// かなキー`kana_key`が送りあり慣習キー（SKK-JISYO.Lのokuri-ari慣習キー、
/// 例: `かんj`・`おこなu`）かどうかを、末尾1文字がASCII英字かどうかで判定する。
///
/// 本家 kiyoka/sekka `emacs/sekka-jisyo.el` の `sekka-jisyo--okuri-key-p`
/// （511-515行目）の移植。
///
/// この判定は2箇所で非対称に使われる（D-94の意図された非対称）:
/// (a) ローマ字索引（`MemoryRomanIndex::insert`・`dict_format::write_dict`の
/// `is_roman_index_eligible`）は**入口除外**にこれを使う。ローマ字索引は
/// ローマ字空間での正準化が必要なため、送りあり慣習キーを索引に入れると
/// 誤ったローマ字プレフィックスヒットを生むため除外が要る。
/// (b) SymSpell（`context::lookup_dictionary`のtier1）は**入口除外には
/// 使わない**（D-94: 全キーを索引に入れる）。かな空間で編集距離を見るため
/// 除外の必要がなく、代わりに同じ距離内での**後回しソート**にだけ使う
/// （本家 `sekka-jisyo--okuri-key-score` 相当）。
pub fn ends_with_ascii_alpha(kana_key: &str) -> bool {
    kana_key
        .chars()
        .next_back()
        .map(|c| c.is_ascii_alphabetic())
        .unwrap_or(false)
}

/// クエリ長 `query_len` に応じた適応型プレフィックス長を返す。
///
/// 本家 `sekka-jarowinkler--pick-prefix-length` の移植: 11以上→4、7以上→3、それ以外→2。
/// 長いクエリほど厳しいプレフィックス一致を要求してバケットサイズを抑える。
pub fn pick_prefix_length(query_len: usize) -> usize {
    if query_len >= 11 {
        4
    } else if query_len >= 7 {
        3
    } else {
        2
    }
}

/// クエリの先頭 `pick_prefix_length(query.chars().count())` 文字を返す。
///
/// 文字数が `MIN_INDEX_ROMAN_LEN` 未満なら索引を引かず `None` を返す。
pub fn query_prefix(query: &str) -> Option<String> {
    let char_count = query.chars().count();
    if char_count < MIN_INDEX_ROMAN_LEN {
        return None;
    }
    let plen = pick_prefix_length(char_count);
    Some(query.chars().take(plen).collect())
}

/// 長さ差による足切り。`100 * min(a_len, b_len) >= 70 * max(a_len, b_len)`。
///
/// 本家 `sekka-jarowinkler--length-ok-p` の移植。本家の docstring は
/// 「長さ差28%以内（min/max ≥ 0.72程度）」と書いているが、実装コードが定義であり
/// 従うのはコード側（`(>= (* 100 mn) (* 70 mx))` = min/max ≥ 0.70）。
pub fn length_ok(a_len: usize, b_len: usize) -> bool {
    let mn = a_len.min(b_len);
    let mx = a_len.max(b_len);
    mn > 0 && 100 * mn >= 70 * mx
}

/// ユーザー辞書用のローマ字メモリ索引（D-73）
///
/// キー = 正準ヘボンローマ字、値 = そのローマ字になるかなキー群（D-75: 同音
/// ローマ字の衝突は全部拾う。本家の roman→かな 1対1ハッシュの欠落は移植しない）。
#[derive(Debug, Default)]
pub struct MemoryRomanIndex {
    buckets: BTreeMap<String, Vec<String>>,
}

impl MemoryRomanIndex {
    /// 空の索引を作る
    pub fn new() -> Self {
        Self::default()
    }

    /// かなキー`reading`を索引へ追加する。
    ///
    /// `kana_to_hepburn(reading)`を求め、(a) 文字数が`MIN_INDEX_ROMAN_LEN`未満、
    /// または (b) `reading`の末尾1文字がASCII英字（SKK-JISYO.Lのokuri-ari慣習
    /// キー）なら何もしない。除外規則は`dict_format::write_dict`（02.1-01）・
    /// `MockDictionary::roman_bucket`（Task 2）と同一にする。既に同じ`reading`
    /// が入っていれば何もしない（本家`sekka-jisyo--register-jarowinkler-key`の
    /// 先勝ちガード相当。D-75: 同じローマ字に複数のかなキーが対応する場合は
    /// 両方保持する）。
    pub fn insert(&mut self, reading: &str) {
        let roman = kana_to_hepburn(reading);
        let roman_len_ok = roman.chars().count() >= MIN_INDEX_ROMAN_LEN;
        let last_char_is_ascii_alpha = reading
            .chars()
            .next_back()
            .map(|c| c.is_ascii_alphabetic())
            .unwrap_or(false);
        if !roman_len_ok || last_char_is_ascii_alpha {
            return;
        }

        let readings = self.buckets.entry(roman).or_default();
        if !readings.iter().any(|r| r == reading) {
            readings.push(reading.to_string());
        }
    }

    /// ローマ字プレフィックス`roman_prefix`に一致する`RomanKey`を返す。
    ///
    /// `BTreeMap::range(roman_prefix..)`を`starts_with`が成り立つ間だけ走査する
    /// （`BTreeMap`のキー昇順反復により、プレフィックス一致範囲は連続する）。
    pub fn bucket(&self, roman_prefix: &str) -> Vec<RomanKey> {
        let mut result = Vec::new();
        for (roman, readings) in self.buckets.range(roman_prefix.to_string()..) {
            if !roman.starts_with(roman_prefix) {
                break;
            }
            for reading in readings {
                result.push(RomanKey {
                    reading: reading.clone(),
                    roman: roman.clone(),
                });
            }
        }
        result
    }

    /// 索引に入っている（ローマ字, かなキー）の組の総数
    pub fn len(&self) -> usize {
        self.buckets.values().map(Vec::len).sum()
    }

    /// 索引が空かどうか
    pub fn is_empty(&self) -> bool {
        self.buckets.is_empty()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn ends_with_ascii_alphaが送りありキーを検出する() {
        assert!(ends_with_ascii_alpha("かんj"));
        assert!(ends_with_ascii_alpha("おこなu"));
        assert!(!ends_with_ascii_alpha("かん"));
        assert!(!ends_with_ascii_alpha(""));
    }

    #[test]
    fn pick_prefix_lengthの境界() {
        assert_eq!(pick_prefix_length(2), 2);
        assert_eq!(pick_prefix_length(6), 2);
        assert_eq!(pick_prefix_length(7), 3);
        assert_eq!(pick_prefix_length(10), 3);
        assert_eq!(pick_prefix_length(11), 4);
    }

    #[test]
    fn query_prefixがクエリの先頭を適応長で切り出す() {
        assert_eq!(query_prefix("nihogno").as_deref(), Some("nih"));
        assert_eq!(query_prefix("ka").as_deref(), Some("ka"));
    }

    #[test]
    fn query_prefixは最小長未満でnoneを返す() {
        assert_eq!(query_prefix("k"), None);
        assert_eq!(query_prefix(""), None);
    }

    #[test]
    fn length_okがちょうど070で通る() {
        assert!(length_ok(7, 10));
        assert!(length_ok(10, 7));
    }

    #[test]
    fn length_okが070未満で落ちる() {
        assert!(!length_ok(6, 10));
    }

    // === MemoryRomanIndex（D-73、RED対象） ===

    /// RED target: スタブは常に空を返すため、挿入したキーが見つからず失敗する。
    #[test]
    fn 挿入した読みがbucketで引ける() {
        let mut index = MemoryRomanIndex::new();
        index.insert("にほんご");

        let results = index.bucket("nih");
        assert!(
            results.contains(&RomanKey {
                reading: "にほんご".to_string(),
                roman: "nihongo".to_string(),
            }),
            "挿入したにほんごがbucketに現れるはず: {:?}",
            results
        );
    }

    #[test]
    fn 同じローマ字になる2つの読みが両方返る() {
        // D-75: かんい/かに はどちらも正準ローマ字 kani（kana_romaji.rs参照）
        let mut index = MemoryRomanIndex::new();
        index.insert("かんい");
        index.insert("かに");

        let results = index.bucket("ka");
        let readings: Vec<&str> = results.iter().map(|rk| rk.reading.as_str()).collect();
        assert!(readings.contains(&"かんい"), "{:?}", readings);
        assert!(readings.contains(&"かに"), "{:?}", readings);
    }

    #[test]
    fn 同じ読みを2回挿入しても重複しない() {
        let mut index = MemoryRomanIndex::new();
        index.insert("にほんご");
        index.insert("にほんご");

        assert_eq!(index.len(), 1, "2回挿入しても索引の総件数は1のはず");
    }

    #[test]
    fn 短い読みと送りあり慣習キーは索引に入らない() {
        let mut index = MemoryRomanIndex::new();
        index.insert("あ"); // 正準ローマ字"a"は1文字（MIN_INDEX_ROMAN_LEN未満）
        index.insert("かんj"); // 末尾がASCII英字（送りあり慣習キー）

        assert!(
            index.is_empty(),
            "短い読みと送りあり慣習キーはどちらも索引に入らないはず: len={}",
            index.len()
        );
    }
}
