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

/// WORD の全ての1文字削除バリアントを返す（char単位。マルチバイトの
/// かなを1文字として正しく扱う）。重複除去はしない（本家も行わない）。
/// 空文字列には空を返す。
pub fn delete_variants(word: &str) -> Vec<String> {
    let chars: Vec<char> = word.chars().collect();
    (0..chars.len())
        .map(|i| {
            chars
                .iter()
                .enumerate()
                .filter(|(j, _)| *j != i)
                .map(|(_, c)| *c)
                .collect()
        })
        .collect()
}

// FNV-1a 64bit（既知の固定定数、パブリックドメイン）。標準ライブラリの既定
// ハッシャは公式ドキュメント自身がrustcバージョン間の安定性を保証していない
// ため不採用（ビルドツールと実行時ライブラリを別rustcでビルドすると索引が
// 黙って壊れる）。dict_format.rsの`crc32`と同じ「小さな既知アルゴリズムを
// 自前実装し既知解テストで固定する」流儀に揃える。
const FNV_OFFSET_BASIS: u64 = 0xcbf2_9ce4_8422_2325;
const FNV_PRIME: u64 = 0x0000_0100_0000_01b3;

/// 削除バリアント文字列をハッシュ化する（D-92: オンディスク索引はこの
/// ハッシュのみを保持し、元の文字列は保存しない）。
pub fn symspell_hash(s: &str) -> u64 {
    let mut hash = FNV_OFFSET_BASIS;
    for byte in s.as_bytes() {
        hash ^= *byte as u64;
        hash = hash.wrapping_mul(FNV_PRIME);
    }
    hash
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
