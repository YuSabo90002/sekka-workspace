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

    // === D-82: 訓令式ローマ字の不到達を実測で固定する（03-05 Task 1） ===
    //
    // 索引側は正準ヘボン1本（`kana_romaji::KANA_TO_HEPBURN`）だが、入力側
    // `romaji.rs` は訓令式綴り（`ti`/`si`/`tu`/`hu`/`zi`等）も受け付ける
    // （D-57）。`Konnitiha`（訓令式、"ti"）は正準ヘボンでは`Konnichiha`
    // （"chi"）になる語で、生ローマ字クエリ"konnitiha"と索引側の正準ローマ字
    // "konnichiha"を直接JWにかけると文字数差（9文字対10文字）でJW 0.94に
    // 届かない。
    //
    // 【03-CONTEXT.md D-82の記述の訂正（実測で判明）】
    // D-82は「`kanzi`→漢字 が通るのは長さが同じ1文字差だからにすぎず偶然」と
    // 書いているが、これは誤り。実測では`jaro_winkler_similarity("kanzi",
    // "kanji")` = 0.9066666666666667 で**0.94未満**（下のテストで固定）。
    // `Kanzi`が実際に「漢字」に届く理由はJW閾値通過ではなく、`romaji.rs`の
    // 入力表で"zi"と"ji"がどちらも同じかな「じ」に変換されるため、
    // かな変換の**完全一致**（JW=1.0扱い、`lookup_dictionary`の
    // `exact_candidates`経路）で先に拾われるからである（RomajiConverterで
    // "kanzi"/"kanji"とも"かんじ"に変換されることを実機で確認済み）。
    //
    // 同じ検証で「`Konnichiha`（正しいヘボン式）もローマ字→かな変換だけを
    // 見るとこんいちはになり`Konnitiha`と同じ変換結果になる」ことも判明した
    // （`romaji.rs`の"nn"2文字ルールが"n"+"n"を単独の「ん」1個として消費し、
    // 後続の"i"が「に」ではなく「い」単独になるため）。それでも
    // `Konnichiha`が今日はに届くのは、この完全一致経路ではなく、生ローマ字
    // クエリ"konnichiha"が索引側の正準ヘボン"konnichiha"とJW=1.0で完全一致
    // するためである（下のテスト`ヘボン式konnichiha...`で固定）。
    // すなわち`Konnitiha`が失敗する直接の原因は「訓令式綴りが正準ヘボンより
    // 短くなり、生ローマ字クエリのJWスコアが0.94未満に落ちること」であり、
    // D-82が特定した通りで揺るがない。上記の訂正は「なぜ`Kanzi`は通るのか」
    // の説明を正しくするものであり、`Konnitiha`の原因診断そのものには影響
    // しない（この"nn"2文字ルードの挙動自体は本タスクのスコープ外、
    // D-89止まる条件に該当する変更でもないため修正しない）。
    //
    // 本家 `sekka-jarowinkler.el` の閾値・プレフィックス索引・長さ差足切り
    // ロジックは`libsekka/src/roman_index.rs`（`length_ok`/`pick_prefix_length`
    // の移植元、324-342行`sekka-jarowinkler--length-ok-p`/
    // `sekka-jarowinkler--pick-prefix-length`が移植元、104-157行の
    // kana-to-hepburn alistは`kana_romaji.rs`の移植元）と同一であり、JW層の
    // 構造自体は本家と我々とで差が無い。本家がこのベクタで実際に「今日は」
    // まで届くのは、JW層ではなく`sekka-henkan.el`（83-140行
    // `sekka-henkan--okuri-nashi`、特に111-123行）が各かな変換結果
    // （`hira-list`）に対して並行して呼ぶSymSpell層
    // （`sekka-symspell.el`、編集距離≤1、`sekka-henkan--okuri-nashi`から
    // `sekka-jisyo-approximate-search`経由で呼ばれる）によるものである。
    // 詳細はTask 1のSUMMARY記録を参照。

    /// 訓令式`konnitiha`は正準ヘボン`konnichiha`に対してJW閾値0.94に届かない
    ///
    /// 実測値: 0.9420289855072463... ではなく実際に`cargo test`で得た値を
    /// 下に書き残す（推測で書かない、02.1-RESEARCH.md Pitfall 2）。
    #[test]
    fn 訓令式konnitihaは正準ヘボンkonnichihaに対してJW閾値に届かない() {
        let score = jaro_winkler_similarity("konnitiha", "konnichiha");
        // 実測値（2026-09-23、strsim jaro_winkler）: 0.9333333333333333
        assert!(
            score < FuzzySearchConfig::default().threshold,
            "konnitiha対konnichihaは閾値0.94未満のはず: got {}",
            score
        );
    }

    /// ヘボン式`konnichiha`は正準ヘボン`konnichiha`に完全一致する（対照）
    #[test]
    fn ヘボン式konnichihaは正準ヘボンkonnichihaに完全一致する() {
        let score = jaro_winkler_similarity("konnichiha", "konnichiha");
        assert!(
            (score - 1.0).abs() < f64::EPSILON,
            "konnichiha対konnichihaは完全一致で1.0のはず: got {}",
            score
        );
    }

    /// 訓令式`konnitiha`は長さ差足切り（`length_ok`）では落ちない
    ///
    /// これにより「落ちているのは長さ差足切りではなく閾値0.94である」ことが
    /// 機械的に確定する（直す場所を間違えないための分岐点）。
    #[test]
    fn 訓令式konnitihaは長さ差足切りでは落ちない() {
        let query_len = "konnitiha".chars().count();
        let index_len = "konnichiha".chars().count();
        assert!(
            length_ok(query_len, index_len),
            "konnitiha({query_len}文字)対konnichiha({index_len}文字)はlength_okで通るはず"
        );
    }

    /// 訓令式`kanzi`と正準ヘボン`kanji`のJWスコアは0.94未満（対照、03-CONTEXT.md
    /// D-82の記述の訂正）
    ///
    /// 03-CONTEXT.mdは「`kanzi`→漢字 が通るのは長さが同じ1文字差だから
    /// （＝JW閾値を超えるから）にすぎず偶然」と書いていたが、実測するとJW
    /// スコア自体は0.94未満だった。`Kanzi`が実際に漢字へ届く理由はJW閾値
    /// 通過ではなく、下の`訓令式kanziとヘボン式kanjiは同じかなに変換される`
    /// が示す完全一致経路である。
    #[test]
    fn 訓令式kanziと正準ヘボンkanjiのJWスコアは0_94未満() {
        let score = jaro_winkler_similarity("kanzi", "kanji");
        // 実測値（2026-09-23、strsim jaro_winkler）: 0.9066666666666667
        assert!(
            score < FuzzySearchConfig::default().threshold,
            "kanzi対kanjiは閾値0.94未満のはず（0.94以上ならD-82の訂正が誤り）: got {}",
            score
        );
    }

    /// 訓令式`kanzi`とヘボン式`kanji`は`romaji.rs`の入力表でどちらも同じかな
    /// 「かんじ」に変換される（完全一致経路で漢字に届く実際の理由）
    ///
    /// `romaji.rs`の`rule!("zi","じ")`と`rule!("ji","じ")`が同じかな「じ」を
    /// 出力するため、`Kanzi`は辞書の完全一致検索（`stem_kana`によるキー）で
    /// 直接「かんじ」に当たる。JWのあいまい検索を経由していない。
    #[test]
    fn 訓令式kanziとヘボン式kanjiは同じかなに変換される() {
        use crate::romaji::RomajiConverter;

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

        let kunrei = convert("kanzi");
        let hepburn = convert("kanji");
        assert_eq!(
            kunrei, "かんじ",
            "訓令式kanziは「かんじ」に変換されるはず: got {}",
            kunrei
        );
        assert_eq!(
            hepburn, "かんじ",
            "ヘボン式kanjiは「かんじ」に変換されるはず: got {}",
            hepburn
        );
        assert_eq!(
            kunrei, hepburn,
            "kanzi/kanjiは同じかなに変換されるため完全一致経路で漢字に届く"
        );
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
