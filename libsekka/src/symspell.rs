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

/// ユーザー辞書用のオンメモリ削除バリアント索引（D-95）
///
/// 本家 kiyoka/sekka `emacs/sekka-jisyo.el` の
/// `sekka-jisyo-build-symspell-now`（330-347行目、マスター辞書の索引への
/// ユーザー辞書キーの増分追加）の移植。`roman_index::MemoryRomanIndex`
/// （D-73）と同じ「マスター辞書は不変・ユーザー辞書だけ増分追加が要る」
/// という非対称の踏襲であり、位置づけも同じである。
///
/// オンディスク側（`ImmutableFileDict`、D-91/92）がハッシュのみを保持する
/// のに対し、こちらは文字列のまま保持する。D-92はオンディスク表現の決定
/// であり、`Dictionary::symspell_bucket`のトレイト境界（文字列引数）は
/// ハッシュ化を`ImmutableFileDict`内部の実装詳細に閉じ込めているため、
/// `MemorySymSpellIndex`は素直に文字列キーの`BTreeMap`で実装できる。
///
/// `MemoryRomanIndex`と異なり**除外規則を持たない**（D-94）。1文字キー・
/// 送りあり慣習キー（`かんj`等）もそのまま索引に入る。マスター辞書の
/// SymSpell索引（`ImmutableFileDict`）が全キーを対象にするのと同じ規則を
/// ユーザー辞書側でも踏襲する。
///
/// `BTreeMap`を選ぶのは反復順が決定的だからで、`MemoryRomanIndex`と同じ
/// 理由である。
#[derive(Debug, Default)]
pub struct MemorySymSpellIndex {
    buckets: std::collections::BTreeMap<String, Vec<String>>,
}

impl MemorySymSpellIndex {
    /// 空の索引を作る
    pub fn new() -> Self {
        Self::default()
    }

    /// かなキー`reading`を索引へ追加する。
    ///
    /// `delete_variants(reading)`の各バリアントをキーにして`reading`を追加
    /// する。除外規則は置かない（D-94）。既に同じ`reading`が入っていれば
    /// 何もしない（本家`sekka-symspell--index-key`の
    /// `(unless (and existing (member key existing)) ...)`という同一キー
    /// 重複追加防止に対応）。
    pub fn insert(&mut self, reading: &str) {
        for variant in delete_variants(reading) {
            let readings = self.buckets.entry(variant).or_default();
            if !readings.iter().any(|r| r == reading) {
                readings.push(reading.to_string());
            }
        }
    }

    /// 削除バリアント`variant`を持つ元のかなキー群の複製を返す。
    pub fn bucket(&self, variant: &str) -> Vec<String> {
        self.buckets.get(variant).cloned().unwrap_or_default()
    }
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

    // === MemorySymSpellIndex（D-95） ===

    #[test]
    fn 挿入した読みの削除バリアントでbucketが引ける() {
        let mut index = MemorySymSpellIndex::new();
        index.insert("こんにちは");

        let bucket = index.bucket("こんちは");
        assert!(
            bucket.contains(&"こんにちは".to_string()),
            "「こんちは」（こんにちはの削除バリアント）でこんにちはが引けるはず: {:?}",
            bucket
        );
    }

    #[test]
    fn 同じ読みを2回挿入しても同じバケットに重複しない() {
        let mut index = MemorySymSpellIndex::new();
        index.insert("こんにちは");
        index.insert("こんにちは");

        let bucket = index.bucket("こんちは");
        assert_eq!(
            bucket.len(),
            1,
            "2回挿入しても同じバケットに1件しか入らないはず: {:?}",
            bucket
        );
    }

    #[test]
    fn 除外規則を持たず1文字キーも送りあり慣習キーも索引に入る() {
        // D-94: MemoryRomanIndexが持つ長さ下限・末尾ASCII英字の除外は
        // MemorySymSpellIndexには無い。
        let mut index = MemorySymSpellIndex::new();
        index.insert("あ"); // 1文字キー
        index.insert("かんj"); // 送りあり慣習キー

        // 「あ」の削除バリアントは空文字列1つ
        let bucket_empty = index.bucket("");
        assert!(
            bucket_empty.contains(&"あ".to_string()),
            "1文字キー「あ」は除外されず索引に入るはず: {:?}",
            bucket_empty
        );

        // 「かんj」の削除バリアントの1つ「かん」で引ける
        let bucket_kan = index.bucket("かん");
        assert!(
            bucket_kan.contains(&"かんj".to_string()),
            "送りあり慣習キー「かんj」は除外されず索引に入るはず: {:?}",
            bucket_kan
        );
    }

    #[test]
    fn 存在しないバリアントは空を返す() {
        let index = MemorySymSpellIndex::new();
        assert!(index.bucket("そんざいしない").is_empty());
    }
}
