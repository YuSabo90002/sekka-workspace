//! Jaro-Winkler類似度によるあいまい検索
//!
//! 入力ミスや綴り違いがあっても、辞書エントリを近似的に検索するためのモジュール。
//! `strsim`クレートのJaro-Winkler実装を利用する。

use strsim::jaro_winkler;

/// あいまい検索の設定
pub struct FuzzySearchConfig {
    /// 類似度の閾値（この値以上のマッチのみ返す）
    pub threshold: f64,
}

impl Default for FuzzySearchConfig {
    /// デフォルトの閾値は0.8
    fn default() -> Self {
        Self { threshold: 0.8 }
    }
}

/// あいまい検索の結果を表す構造体
#[derive(Debug, Clone)]
pub struct FuzzyMatch {
    /// マッチした辞書キー
    pub key: String,
    /// Jaro-Winkler類似度スコア（0.0〜1.0）
    pub score: f64,
}

/// Jaro-Winkler類似度を計算するラッパー関数
///
/// # 引数
/// * `a` - 比較元の文字列
/// * `b` - 比較先の文字列
///
/// # 戻り値
/// 0.0〜1.0の類似度スコア（1.0が完全一致）
pub fn jaro_winkler_similarity(a: &str, b: &str) -> f64 {
    jaro_winkler(a, b)
}

/// 辞書キーに対してあいまい検索を行う
///
/// 入力クエリと各辞書キーのJaro-Winkler類似度を計算し、
/// 閾値以上のマッチをスコア降順でソートして返す。
///
/// # 引数
/// * `query` - 検索クエリ文字列
/// * `keys` - 辞書キーの配列
/// * `config` - あいまい検索の設定（閾値など）
///
/// # 戻り値
/// 閾値以上のマッチをスコア降順で並べたベクタ
pub fn fuzzy_search(query: &str, keys: &[String], config: &FuzzySearchConfig) -> Vec<FuzzyMatch> {
    let mut matches: Vec<FuzzyMatch> = keys
        .iter()
        .filter_map(|key| {
            let score = jaro_winkler_similarity(query, key);
            if score >= config.threshold {
                Some(FuzzyMatch {
                    key: key.clone(),
                    score,
                })
            } else {
                None
            }
        })
        .collect();

    // スコア降順でソート（スコアが同じ場合はキーの辞書順）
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

    /// 閾値未満のマッチがフィルタされることを確認
    #[test]
    fn test_below_threshold_filtered() {
        let keys = vec![
            "nihongo".to_string(),
            "abcdefg".to_string(), // 全く異なるキー
        ];
        let config = FuzzySearchConfig::default();
        let results = fuzzy_search("nihongo", &keys, &config);

        // 完全一致の"nihongo"だけが含まれるはず
        assert_eq!(results.len(), 1, "閾値未満のマッチは除外されるべき");
        assert_eq!(results[0].key, "nihongo");
    }

    /// 結果がスコア降順でソートされることを確認
    #[test]
    fn test_results_sorted_by_score_descending() {
        let keys = vec![
            "nihongo".to_string(),  // 完全一致
            "nihongi".to_string(),  // 高い類似度
            "nihonxa".to_string(),  // やや低い類似度
        ];
        let config = FuzzySearchConfig {
            threshold: 0.7, // 低めの閾値で全てマッチさせる
        };
        let results = fuzzy_search("nihongo", &keys, &config);

        // スコアが降順であることを確認
        for window in results.windows(2) {
            assert!(
                window[0].score >= window[1].score,
                "結果はスコア降順であるべき: {} >= {} が失敗",
                window[0].score,
                window[1].score
            );
        }

        // 最初の結果が完全一致であることを確認
        assert_eq!(results[0].key, "nihongo");
        assert!((results[0].score - 1.0).abs() < f64::EPSILON);
    }
}
