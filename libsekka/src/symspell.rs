//! SymSpell（かな同士の編集距離≤1）の共有ロジック
//!
//! ビルド時（`dictionary::dict_format::write_dict`）と実行時
//! （`dictionary::immutable_dict::ImmutableFileDict::symspell_bucket`）の両方が
//! 同じ関数を呼ぶ唯一の置き場所。ここがずれると索引が丸ごと空振りする
//! （しかも静かに）。
//!
//! 本家 kiyoka/sekka `emacs/sekka-symspell.el` の
//! `sekka-symspell--delete-variants`（71-80行目）の移植。
//!
//! D-92（03.1-CONTEXT.md）により、オンディスク索引は本モジュールの
//! `symspell_hash` が返すハッシュのみを保持し、削除バリアントの元の文字列は
//! 保存しない。

// TODO(RED): スタブ実装。既知解テストを red にするための仮の戻り値。
pub fn delete_variants(_word: &str) -> Vec<String> {
    Vec::new()
}

// TODO(RED): スタブ実装。既知解テストを red にするための仮の戻り値。
pub fn symspell_hash(_s: &str) -> u64 {
    0
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn 既知解でハッシュが固定されている() {
        assert_eq!(symspell_hash(""), 0xcbf2_9ce4_8422_2325);
        assert_eq!(symspell_hash("a"), 0xaf63_dc4c_8601_ec8c);
        assert_eq!(symspell_hash("かんじ"), 0xe8d4_5528_4141_5b94);
        assert_eq!(symspell_hash("かん"), 0x79d7_a704_d9fb_073c);
    }

    #[test]
    fn かんじの削除バリアントが3つ生成される() {
        let mut v = delete_variants("かんじ");
        v.sort();
        let mut expected = vec!["んじ".to_string(), "かじ".to_string(), "かん".to_string()];
        expected.sort();
        assert_eq!(v, expected);
    }

    #[test]
    fn 空文字列の削除バリアントは空() {
        assert_eq!(delete_variants(""), Vec::<String>::new());
    }

    #[test]
    fn 送りあり慣習キーの削除バリアントも生成される() {
        // D-94: 除外規則はSymSpell側にはない。末尾ASCII英字キーも通常どおり扱う。
        let mut v = delete_variants("かんj");
        v.sort();
        let mut expected = vec!["んj".to_string(), "かj".to_string(), "かん".to_string()];
        expected.sort();
        assert_eq!(v, expected);
    }
}
