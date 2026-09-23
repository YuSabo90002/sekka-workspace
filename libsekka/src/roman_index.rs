//! ローマ字索引の引き当て規則（純粋関数のみ）
//!
//! ビルド時のローマ字索引構築（`dictionary::dict_format::write_dict`）と、
//! 実行時のバケット引き当て（`dictionary::immutable_dict::ImmutableFileDict::roman_bucket`）
//! が共有する、適応プレフィックス長・長さ差足切りの規則だけを持つモジュール。
//! バケットそのものの構築・保持は行わない（D-59: 実行時はバケットを引くだけ）。
//!
//! 本家 kiyoka/sekka `emacs/sekka-jarowinkler.el` の
//! `sekka-jarowinkler--pick-prefix-length` / `sekka-jarowinkler--length-ok-p` の移植。

/// 正準ローマ字長がこれ未満のキーは索引に入れない（本家準拠）。
pub const MIN_INDEX_ROMAN_LEN: usize = 2;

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

#[cfg(test)]
mod tests {
    use super::*;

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
}
