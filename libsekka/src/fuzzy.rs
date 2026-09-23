//! **ローマ字同士**のJaro-Winkler類似度によるあいまい検索
//!
//! 入力ミスや綴り違いがあっても、辞書エントリを近似的に検索するためのモジュール。
//! 比較対象は**ローマ字同士**であり、かな文字列同士の比較は行わない（D-57）。
//! 本家 kiyoka/sekka の閾値0.94・長さ差足切り（`roman_index::length_ok`、
//! min/max >= 0.70）に準拠する。`strsim`クレートのJaro-Winkler実装を利用する。

use strsim::jaro_winkler;

use crate::dictionary::RomanKey;
use crate::roman_index::length_ok;

/// あいまい検索の設定
pub struct FuzzySearchConfig {
    /// 類似度の閾値（この値以上のマッチのみ返す）
    pub threshold: f64,
}

impl Default for FuzzySearchConfig {
    /// デフォルトの閾値は0.94（本家 kiyoka/sekka 準拠、D-57）
    fn default() -> Self {
        Self { threshold: 0.94 }
    }
}

/// あいまい検索の結果を表す構造体
#[derive(Debug, Clone)]
pub struct FuzzyMatch {
    /// マッチしたかなキー（`RomanKey::reading`）
    pub key: String,
    /// Jaro-Winkler類似度スコア（0.0〜1.0）
    pub score: f64,
}

/// Jaro-Winkler類似度を計算するラッパー関数
///
/// 引数は**正準ヘボンローマ字同士**であること。`strsim`は類似度が0.7を超える
/// ときだけプレフィックスブーストを適用するが、本家はJaro距離が0でなければ
/// 常に適用する（02.1-RESEARCH.md Pitfall 2）。閾値0.94の判定自体には
/// 影響しないことをD-68の3ベクタで確認済みだが、新しいベクタを足すときは
/// 必ず実測値を使うこと（推測で期待値を書かない）。
///
/// # 引数
/// * `a` - 比較元のローマ字
/// * `b` - 比較先のローマ字
///
/// # 戻り値
/// 0.0〜1.0の類似度スコア（1.0が完全一致）
pub fn jaro_winkler_similarity(a: &str, b: &str) -> f64 {
    jaro_winkler(a, b)
}

/// ローマ字クエリと`RomanKey`バケットに対してあいまい検索を行う（D-57/D-59）
///
/// 処理順序: (1) `roman_index::length_ok`による長さ差足切りで先に落とす、
/// (2) `jaro_winkler_similarity(query, &rk.roman)`を計算、
/// (3) `score >= config.threshold`（ちょうど閾値も採用、`>=`判定）で採用。
/// 結果はJWスコア降順、同点はかなキー（`RomanKey::reading`）昇順で決定的に
/// 並ぶ。`&[String]`全走査のシグネチャは持たない — 呼び出し側が
/// `Dictionary::roman_bucket`で引いた索引バケットを渡す想定（D-59）。
///
/// # 引数
/// * `query` - あいまい検索クエリ（正準ヘボンローマ字、呼び出し側で小文字化済み）
/// * `bucket` - ローマ字索引から引いた`RomanKey`群
/// * `config` - あいまい検索の設定（閾値など）
///
/// # 戻り値
/// 閾値以上のマッチをスコア降順・同点はかなキー昇順で並べたベクタ
pub fn fuzzy_filter_roman(
    query: &str,
    bucket: &[RomanKey],
    config: &FuzzySearchConfig,
) -> Vec<FuzzyMatch> {
    let query_len = query.chars().count();

    let mut matches: Vec<FuzzyMatch> = bucket
        .iter()
        .filter_map(|rk| {
            let roman_len = rk.roman.chars().count();
            if !length_ok(query_len, roman_len) {
                return None;
            }
            let score = jaro_winkler_similarity(query, &rk.roman);
            if score >= config.threshold {
                Some(FuzzyMatch {
                    key: rk.reading.clone(),
                    score,
                })
            } else {
                None
            }
        })
        .collect();

    // スコア降順でソート（同点はかなキーの昇順、D-75の決定的な並びの一部）
    matches.sort_by(|a, b| {
        b.score
            .partial_cmp(&a.score)
            .unwrap_or(std::cmp::Ordering::Equal)
            .then_with(|| a.key.cmp(&b.key))
    });

    matches
}

#[cfg(test)]
mod tests {
    use super::*;

    fn key(reading: &str, roman: &str) -> RomanKey {
        RomanKey {
            reading: reading.to_string(),
            roman: roman.to_string(),
        }
    }

    /// 完全一致の場合、スコアが1.0になることを確認
    #[test]
    fn test_exact_match_returns_one() {
        let score = jaro_winkler_similarity("nihongo", "nihongo");
        assert!(
            (score - 1.0).abs() < f64::EPSILON,
            "完全一致のスコアは1.0であるべき: got {}",
            score
        );
    }

    /// 文字の入れ替え（転置）がある場合でも高いスコアが返ることを確認
    #[test]
    fn test_transposition_returns_high_score() {
        let score = jaro_winkler_similarity("nihongo", "niohgno");
        assert!(
            score > 0.8,
            "文字転置のスコアは0.8以上であるべき: got {}",
            score
        );
    }

    // === D-68: 本家 emacs/sekka-tests.el のJW類似度ベクタ3件 ===

    #[test]
    fn henka対henkanは閾値0_94以上() {
        let score = jaro_winkler_similarity("henka", "henkan");
        assert!(
            score >= 0.94,
            "henka対henkanは0.94以上のはず: got {}",
            score
        );
    }

    #[test]
    fn shizengengos対shizengengoshoriは閾値0_94以上() {
        let score = jaro_winkler_similarity("shizengengos", "shizengengoshori");
        assert!(
            score >= 0.94,
            "shizengengos対shizengengoshoriは0.94以上のはず: got {}",
            score
        );
    }

    #[test]
    fn henkan対xyzは0_5未満() {
        let score = jaro_winkler_similarity("henkan", "xyz");
        assert!(score < 0.5, "henkan対xyzは0.5未満のはず: got {}", score);
    }

    // === fuzzy_filter_roman ===

    /// 閾値未満・長さ差足切りのマッチが除外され、完全一致だけが残ることを確認
    #[test]
    fn test_below_threshold_filtered() {
        let bucket = vec![
            key("にほんご", "nihongo"),
            key("あいうえおかきくけこ", "aiueokakikukeko"), // 長さ差足切りで落ちる無関係キー
        ];
        let config = FuzzySearchConfig::default();
        let results = fuzzy_filter_roman("nihongo", &bucket, &config);

        assert_eq!(
            results.len(),
            1,
            "閾値未満・長さ差足切りのマッチは除外されるべき"
        );
        assert_eq!(results[0].key, "にほんご");
    }

    /// 結果がスコア降順でソートされ、最初が完全一致であることを確認
    #[test]
    fn test_results_sorted_by_score_descending() {
        let bucket = vec![
            key("にほんご", "nihongo"), // 完全一致
            key("にほんぎ", "nihongi"), // 高い類似度
            key("にほんざ", "nihonza"), // やや低い類似度
        ];
        let config = FuzzySearchConfig { threshold: 0.7 }; // 低めの閾値で全てマッチさせる
        let results = fuzzy_filter_roman("nihongo", &bucket, &config);

        for window in results.windows(2) {
            assert!(
                window[0].score >= window[1].score,
                "結果はスコア降順であるべき: {} >= {} が失敗",
                window[0].score,
                window[1].score
            );
        }
        assert_eq!(results[0].key, "にほんご");
        assert!((results[0].score - 1.0).abs() < f64::EPSILON);
    }

    #[test]
    fn 同点はかなキー昇順で並ぶ() {
        let bucket = vec![key("ぶ", "nihongo"), key("あ", "nihongo")];
        let config = FuzzySearchConfig { threshold: 0.0 };
        let results = fuzzy_filter_roman("nihongo", &bucket, &config);

        assert_eq!(results.len(), 2);
        assert_eq!(results[0].key, "あ");
        assert_eq!(results[1].key, "ぶ");
    }

    /// 境界: 長さ比ちょうど0.70（クエリ7文字・キー10文字）は足切りされずJW判定へ進む
    #[test]
    fn 長さ比ちょうど070は足切りされない() {
        let bucket = vec![key("かな1", "abcdefghij")];
        let config = FuzzySearchConfig { threshold: 0.0 };
        let results = fuzzy_filter_roman("abcdefg", &bucket, &config);

        assert_eq!(
            results.len(),
            1,
            "長さ比ちょうど0.70は足切りされないはず: {:?}",
            results.iter().map(|m| &m.key).collect::<Vec<_>>()
        );
    }

    /// 境界: 長さ比0.70未満（クエリ6文字・キー10文字）はJWの値によらず結果に現れない
    #[test]
    fn 長さ比070未満は結果に現れない() {
        let bucket = vec![key("かな2", "abcdefghij")];
        let config = FuzzySearchConfig { threshold: 0.0 };
        let results = fuzzy_filter_roman("abcdef", &bucket, &config);

        assert!(
            results.is_empty(),
            "長さ比0.70未満は結果に現れないはず: {:?}",
            results.iter().map(|m| &m.key).collect::<Vec<_>>()
        );
    }
}
