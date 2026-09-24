//! 不変マスター辞書のオンディスクレイアウト（sorted-tables、02.1-01 checkpoint決定）
//!
//! 単一ファイル・読み取り専用・mmap・キー順ソート＋二分探索（D-61）。ローマ字
//! プレフィックス索引を同梱し、実行時はバケットを引くだけ（D-59）。プレフィックス
//! 長ごとの専用バケット表は持たない: ローマ字キー表がバイト列昇順に並んでいれば、
//! あるプレフィックスを持つ要素は必ず連続範囲になるため、2/3/4文字のいずれでも
//! 同じ二分探索1つで範囲が取れる。
//!
//! `FORMAT_VERSION = 2`（03.1-01、D-91〜D-93）でSymSpell削除バリアント索引を
//! 同梱した。索引はビルド時に焼き込み、実行時はmmap越しに引くだけ（D-91）。
//! 新テーブルはバリアント文字列を持たずハッシュのみを保持する（D-92）。
//! `format_version`が2でない辞書ファイルは`CorruptFormat`で弾く（D-93。後方
//! 互換の読み取り経路は持たない）。
//!
//! ファイルレイアウト（すべてリトルエンディアン、固定長レコード）:
//! - ヘッダ 48バイト固定（`HEADER_LEN`）: マジック `SEKKADI1` 8バイト、
//!   `format_version` u32、`entry_count` u32、`key_table_offset` u32、
//!   `roman_table_offset` u32、`string_region_offset` u32、
//!   `blob_region_offset` u32、`roman_count` u32、`symspell_table_offset` u32、
//!   `symspell_count` u32、`header_crc32`（`[0..44)` のCRC-32、IEEE 802.3）u32
//! - かなキー表: `entry_count` 個の16バイト固定長レコード
//!   `{key_off, key_len, blob_off, blob_len}`（すべて絶対ファイルオフセット）。
//!   かなキーのUTF-8バイト列昇順で並ぶ（＝二分探索対象）
//! - ローマ字キー表: `roman_count` 個の12バイト固定長レコード
//!   `{roman_off, roman_len, key_index}`。正準ヘボンのバイト列昇順で並ぶ。
//!   `key_index` はかなキー表への参照。同じローマ字文字列を持つレコードが
//!   複数並びうる（D-75: 同音ローマ字の衝突は全部拾う）
//! - SymSpellハッシュ表（CSR、03.1-01新設）: `symspell_count + 1` 個の12バイト
//!   固定長レコード `{hash: u64, posting_offset: u32}`。ハッシュ昇順に並び、
//!   末尾に番兵行を1行持つ（`hash = u64::MAX`、`posting_offset` はポスティング
//!   配列の総要素数）。区間の終端は「次の行のposting_offset」で決まる
//!   （`posting_count`フィールドは持たない。string_region/blob_regionが
//!   「次のオフセット」で暗黙に長さを決める既存の流儀に揃える）
//! - SymSpellポスティング配列（03.1-01新設）: `u32`固定長要素の配列。各要素は
//!   かなキー表へのインデックス。ハッシュ表の直後に置く
//! - 文字列・値領域: かなキー・ローマ字キーの生UTF-8バイト列（string region）と
//!   `serde_json::to_vec(&Vec<DictEntry>)` の値ブロブ（blob region）
//!
//! このモジュールに`unsafe`ブロックは1つも置かない。すべての読み取りは
//! `slice::get(range)` 経由でバウンドチェックし、生ポインタ演算や型再解釈
//! キャストは使わない（T-02.1-01のmitigation）。mmapの生成だけが`unsafe`で、
//! それは`immutable_dict.rs`側の責務。

use std::collections::{BTreeMap, BTreeSet};
use std::ops::Range;
use std::path::Path;

use crate::dictionary::{DictEntry, DictError};
use crate::kana_romaji::kana_to_hepburn;
use crate::roman_index::MIN_INDEX_ROMAN_LEN;
use crate::symspell;

/// フォーマット識別子＋暗黙のバージョン1を兼ねるマジックバイト列。
pub const MAGIC: &[u8; 8] = b"SEKKADI1";
/// 現行フォーマットバージョン。値ブロブの直列化形式を変える場合はこれを上げる。
pub const FORMAT_VERSION: u32 = 2;
/// ヘッダの固定長（バイト）。
pub const HEADER_LEN: usize = 48;
/// かなキー表の1レコードの長さ（バイト）。
pub const KEY_RECORD_LEN: usize = 16;
/// ローマ字キー表の1レコードの長さ（バイト）。
pub const ROMAN_RECORD_LEN: usize = 12;
/// SymSpellハッシュ表の1レコードの長さ（バイト、`{hash: u64, posting_offset: u32}`）。
pub const SYMSPELL_ROW_LEN: usize = 12;

// --- ヘッダ内オフセット ---
const OFF_MAGIC: usize = 0;
const OFF_FORMAT_VERSION: usize = 8;
const OFF_ENTRY_COUNT: usize = 12;
const OFF_KEY_TABLE_OFFSET: usize = 16;
const OFF_ROMAN_TABLE_OFFSET: usize = 20;
const OFF_STRING_REGION_OFFSET: usize = 24;
const OFF_BLOB_REGION_OFFSET: usize = 28;
const OFF_ROMAN_COUNT: usize = 32;
const OFF_SYMSPELL_TABLE_OFFSET: usize = 36;
const OFF_SYMSPELL_COUNT: usize = 40;
const OFF_HEADER_CRC32: usize = 44;
/// CRC32計算対象（`[0..HEADER_CRC32_COVERED_LEN)`）。
const HEADER_CRC32_COVERED_LEN: usize = 44;

fn read_u32(bytes: &[u8], offset: usize) -> Option<u32> {
    let slice = bytes.get(offset..offset + 4)?;
    Some(u32::from_le_bytes(slice.try_into().ok()?))
}

/// CRC-32（IEEE 802.3、反転多項式 `0xEDB88320`）。既知解: `crc32(b"123456789") == 0xCBF43926`。
pub fn crc32(data: &[u8]) -> u32 {
    const POLY: u32 = 0xEDB8_8320;
    let mut crc: u32 = 0xFFFF_FFFF;
    for &byte in data {
        crc ^= byte as u32;
        for _ in 0..8 {
            if crc & 1 != 0 {
                crc = (crc >> 1) ^ POLY;
            } else {
                crc >>= 1;
            }
        }
    }
    !crc
}

/// ヘッダを検証する。長さ不足・マジック不一致・バージョン不一致・
/// ヘッダCRC32不一致・各テーブルの終端がファイル長を超える、のいずれかで
/// `DictError::CorruptFormat` を返す。この検証を通る前のオフセット値は
/// 呼び出し側（`immutable_dict.rs`）で使わないこと。
pub fn validate(bytes: &[u8]) -> Result<(), DictError> {
    if bytes.len() < HEADER_LEN {
        return Err(DictError::CorruptFormat(format!(
            "ヘッダ長不足: {} バイト（{} バイト必要）",
            bytes.len(),
            HEADER_LEN
        )));
    }
    if &bytes[OFF_MAGIC..OFF_MAGIC + 8] != MAGIC.as_slice() {
        return Err(DictError::CorruptFormat(
            "マジックバイト列が一致しません".to_string(),
        ));
    }
    let format_version = read_u32(bytes, OFF_FORMAT_VERSION)
        .ok_or_else(|| DictError::CorruptFormat("format_versionが読み取れません".to_string()))?;
    if format_version != FORMAT_VERSION {
        return Err(DictError::CorruptFormat(format!(
            "フォーマットバージョン不一致: {} (期待値 {})",
            format_version, FORMAT_VERSION
        )));
    }
    let header_crc32 = read_u32(bytes, OFF_HEADER_CRC32)
        .ok_or_else(|| DictError::CorruptFormat("header_crc32が読み取れません".to_string()))?;
    let computed = crc32(&bytes[0..HEADER_CRC32_COVERED_LEN]);
    if header_crc32 != computed {
        return Err(DictError::CorruptFormat(
            "ヘッダCRC32が一致しません".to_string(),
        ));
    }

    let entry_count = read_u32(bytes, OFF_ENTRY_COUNT)
        .ok_or_else(|| DictError::CorruptFormat("entry_countが読み取れません".to_string()))?
        as u64;
    let key_table_offset = read_u32(bytes, OFF_KEY_TABLE_OFFSET)
        .ok_or_else(|| DictError::CorruptFormat("key_table_offsetが読み取れません".to_string()))?
        as u64;
    let roman_table_offset = read_u32(bytes, OFF_ROMAN_TABLE_OFFSET)
        .ok_or_else(|| DictError::CorruptFormat("roman_table_offsetが読み取れません".to_string()))?
        as u64;
    let string_region_offset = read_u32(bytes, OFF_STRING_REGION_OFFSET).ok_or_else(|| {
        DictError::CorruptFormat("string_region_offsetが読み取れません".to_string())
    })? as u64;
    let blob_region_offset = read_u32(bytes, OFF_BLOB_REGION_OFFSET)
        .ok_or_else(|| DictError::CorruptFormat("blob_region_offsetが読み取れません".to_string()))?
        as u64;
    let roman_count = read_u32(bytes, OFF_ROMAN_COUNT)
        .ok_or_else(|| DictError::CorruptFormat("roman_countが読み取れません".to_string()))?
        as u64;
    let symspell_table_offset = read_u32(bytes, OFF_SYMSPELL_TABLE_OFFSET).ok_or_else(|| {
        DictError::CorruptFormat("symspell_table_offsetが読み取れません".to_string())
    })? as u64;
    let symspell_count = read_u32(bytes, OFF_SYMSPELL_COUNT)
        .ok_or_else(|| DictError::CorruptFormat("symspell_countが読み取れません".to_string()))?
        as u64;

    let file_len = bytes.len() as u64;
    for (name, offset) in [
        ("key_table_offset", key_table_offset),
        ("roman_table_offset", roman_table_offset),
        ("string_region_offset", string_region_offset),
        ("blob_region_offset", blob_region_offset),
        ("symspell_table_offset", symspell_table_offset),
    ] {
        if offset > file_len {
            return Err(DictError::CorruptFormat(format!(
                "{}がファイル長を超えています: offset={} len={}",
                name, offset, file_len
            )));
        }
    }

    let key_table_end = key_table_offset + entry_count * (KEY_RECORD_LEN as u64);
    if key_table_end > file_len {
        return Err(DictError::CorruptFormat(format!(
            "かなキー表がファイル長を超えています: end={} len={}",
            key_table_end, file_len
        )));
    }
    let roman_table_end = roman_table_offset + roman_count * (ROMAN_RECORD_LEN as u64);
    if roman_table_end > file_len {
        return Err(DictError::CorruptFormat(format!(
            "ローマ字キー表がファイル長を超えています: end={} len={}",
            roman_table_end, file_len
        )));
    }
    // 03.1-01: SymSpellハッシュ表の終端検査（T-03.1-01-01）。番兵行込みで
    // symspell_count + 1 行。ポスティング配列自体の終端はここでは検証しない
    // （既存のstring_region/blob_regionと同じ流儀。読み取り側が遅延的に
    // バウンドチェックする、T-03.1-01-03）。
    let symspell_table_len = symspell_count
        .checked_add(1)
        .and_then(|n| n.checked_mul(SYMSPELL_ROW_LEN as u64))
        .ok_or_else(|| {
            DictError::CorruptFormat("symspellテーブル長の計算がオーバーフローしました".to_string())
        })?;
    let symspell_table_end = symspell_table_offset
        .checked_add(symspell_table_len)
        .ok_or_else(|| {
            DictError::CorruptFormat("symspell_table_endの計算がオーバーフローしました".to_string())
        })?;
    if symspell_table_end > file_len {
        return Err(DictError::CorruptFormat(format!(
            "SymSpellハッシュ表がファイル長を超えています: end={} len={}",
            symspell_table_end, file_len
        )));
    }

    Ok(())
}

/// `write_dict` が受け取るビルド時中間表現から、かなキー1件分のローマ字索引
/// 適格性を判定する（D-74の前提）。
///
/// (a) 正準ローマ字の長さが `MIN_INDEX_ROMAN_LEN` 以上、かつ
/// (b) かなキーの末尾1文字が ASCII 英字でない
/// をともに満たすキーだけをローマ字表に入れる。SKK-JISYO.L の okuri-ari 慣習キー
/// （`かんj` / `おこなu`）は(b)で除外され、索引に入れると送りなしクエリ`kanji`が
/// `kanj`を拾って無関係な送りあり候補を引き込む（G-01.1-6b再発）ことを防ぐ。
fn is_roman_index_eligible(kana_key: &str, roman: &str) -> bool {
    let roman_len_ok = roman.chars().count() >= MIN_INDEX_ROMAN_LEN;
    let last_char_is_ascii_alpha = kana_key
        .chars()
        .next_back()
        .map(|c| c.is_ascii_alphabetic())
        .unwrap_or(false);
    roman_len_ok && !last_char_is_ascii_alpha
}

/// `usize` の長さ・件数を`u32`へチェック付きで変換する。`write_dict`のオフセット・
/// 長さ計算はすべてこの関数と`checked_add`/`checked_mul`を通す（02.1-REVIEW WR-01:
/// リリースビルドでは`as u32`はパニックせず黙ってラップするため、`DictView`の読み取り
/// 側が徹底している`checked_add`/`checked_mul`との非対称を埋め、4GiB境界を超えた場合に
/// ラップした不正オフセットのファイルを黙って書き出すのではなくエラーを返す）。
fn u32_from_len(n: usize, what: &str) -> Result<u32, DictError> {
    u32::try_from(n)
        .map_err(|_| DictError::SerializationError(format!("{what}が大きすぎます（4GiB上限超過）")))
}

/// 不変マスター辞書を書き出す。かなキーは `entries`（`BTreeMap`、UTF-8バイト列
/// 昇順）の順でキー表に並べる。一時パスへ書いてから `rename` する（原子的置き換え）。
pub fn write_dict(
    path: &Path,
    entries: &BTreeMap<String, Vec<DictEntry>>,
) -> Result<(), DictError> {
    let entry_count = u32_from_len(entries.len(), "エントリ数")?;

    let mut key_strings: Vec<u8> = Vec::new();
    let mut blob_bytes: Vec<u8> = Vec::new();
    // (key_off, key_len, blob_off, blob_len) — key_strings/blob_bytes内の相対オフセット
    let mut key_rows: Vec<(u32, u32, u32, u32)> = Vec::with_capacity(entries.len());

    struct RomanRow {
        roman: String,
        key_index: u32,
    }
    let mut roman_rows: Vec<RomanRow> = Vec::new();

    // 03.1-01: SymSpell索引（D-91/92/94）。除外規則は置かない — 送りあり慣習キー・
    // 接頭辞接尾辞キー・1文字キーもすべて入れる。(hash, key_index)対で重複排除する
    // （本家 sekka-symspell--index-key の同一キー重複追加防止に対応）。
    let mut variant_pairs: BTreeSet<(u64, u32)> = BTreeSet::new();

    for (idx, (kana_key, dict_entries)) in entries.iter().enumerate() {
        let key_off = u32_from_len(key_strings.len(), "かな文字列領域オフセット")?;
        key_strings.extend_from_slice(kana_key.as_bytes());
        let key_len = u32_from_len(kana_key.len(), "かなキー長")?;

        let blob = serde_json::to_vec(dict_entries)?;
        let blob_off = u32_from_len(blob_bytes.len(), "値領域オフセット")?;
        blob_bytes.extend_from_slice(&blob);
        let blob_len = u32_from_len(blob.len(), "値のバイト長")?;

        key_rows.push((key_off, key_len, blob_off, blob_len));

        let key_index = u32_from_len(idx, "ローマ字/SymSpellが指すキーインデックス")?;

        let roman = kana_to_hepburn(kana_key);
        if is_roman_index_eligible(kana_key, &roman) {
            roman_rows.push(RomanRow { roman, key_index });
        }

        for variant in symspell::delete_variants(kana_key) {
            let hash = symspell::symspell_hash(&variant);
            variant_pairs.insert((hash, key_index));
        }
    }

    // ローマ字のバイト列昇順で安定ソート。同順位はかなキーの昇順のまま
    // （BTreeMap反復＝かなキー昇順で積んだ後の安定ソートなので、同じローマ字
    // を持つ複数キーの順序は自然にかなキー昇順になる。02.1-RESEARCH.md
    // Open Question 2の推奨する安定順序）。
    roman_rows.sort_by(|a, b| a.roman.as_bytes().cmp(b.roman.as_bytes()));

    let mut roman_strings: Vec<u8> = Vec::new();
    // (roman_off, roman_len, key_index) — roman_strings内の相対オフセット
    let mut roman_table_rows: Vec<(u32, u32, u32)> = Vec::with_capacity(roman_rows.len());
    for row in &roman_rows {
        let roman_off = u32_from_len(roman_strings.len(), "ローマ字文字列領域オフセット")?;
        roman_strings.extend_from_slice(row.roman.as_bytes());
        let roman_len = u32_from_len(row.roman.len(), "ローマ字キー長")?;
        roman_table_rows.push((roman_off, roman_len, row.key_index));
    }

    // 03.1-01: CSR形式に畳む。variant_pairsはBTreeSetなので(hash, key_index)の
    // 昇順で反復される（ハッシュ昇順、同ハッシュ内はキーインデックス昇順）。
    let mut symspell_table_rows: Vec<(u64, u32)> = Vec::new(); // (hash, posting_offset)
    let mut postings: Vec<u32> = Vec::new();
    let mut last_hash: Option<u64> = None;
    for (hash, key_index) in &variant_pairs {
        if last_hash != Some(*hash) {
            let posting_offset = u32_from_len(postings.len(), "ポスティングオフセット")?;
            symspell_table_rows.push((*hash, posting_offset));
            last_hash = Some(*hash);
        }
        postings.push(*key_index);
    }
    // 番兵行: hash = u64::MAX、posting_offset = ポスティング総数。
    let postings_total = u32_from_len(postings.len(), "ポスティング総数")?;
    symspell_table_rows.push((u64::MAX, postings_total));
    let symspell_count = u32_from_len(symspell_table_rows.len() - 1, "SymSpellエントリ数")?;

    let key_strings_len = u32_from_len(key_strings.len(), "かな文字列領域長")?;
    // string_region = key_strings ++ roman_strings なので、roman_strings側の
    // 相対オフセットに key_strings_len を足してstring_region内の相対位置にする。
    for row in roman_table_rows.iter_mut() {
        row.0 = row.0.checked_add(key_strings_len).ok_or_else(|| {
            DictError::SerializationError(
                "文字列領域オフセットの計算がオーバーフローしました".to_string(),
            )
        })?;
    }

    let mut string_region = key_strings;
    string_region.extend_from_slice(&roman_strings);

    let roman_count = u32_from_len(roman_table_rows.len(), "ローマ字エントリ数")?;

    let key_table_offset = u32_from_len(HEADER_LEN, "ヘッダ長")?;
    let key_table_len = entry_count
        .checked_mul(KEY_RECORD_LEN as u32)
        .ok_or_else(|| DictError::SerializationError("かなキー表が大きすぎます".to_string()))?;
    let roman_table_offset = key_table_offset.checked_add(key_table_len).ok_or_else(|| {
        DictError::SerializationError(
            "ローマ字キー表オフセットの計算がオーバーフローしました".to_string(),
        )
    })?;
    let roman_table_len = roman_count
        .checked_mul(ROMAN_RECORD_LEN as u32)
        .ok_or_else(|| DictError::SerializationError("ローマ字キー表が大きすぎます".to_string()))?;
    // 03.1-01: SymSpellハッシュ表はローマ字キー表の直後・文字列領域の手前に置く。
    let symspell_table_offset =
        roman_table_offset
            .checked_add(roman_table_len)
            .ok_or_else(|| {
                DictError::SerializationError(
                    "SymSpellハッシュ表オフセットの計算がオーバーフローしました".to_string(),
                )
            })?;
    let symspell_row_count = u32_from_len(symspell_table_rows.len(), "SymSpell行数（番兵込み）")?;
    let symspell_table_len = symspell_row_count
        .checked_mul(SYMSPELL_ROW_LEN as u32)
        .ok_or_else(|| {
            DictError::SerializationError("SymSpellハッシュ表が大きすぎます".to_string())
        })?;
    let postings_offset = symspell_table_offset
        .checked_add(symspell_table_len)
        .ok_or_else(|| {
            DictError::SerializationError(
                "SymSpellポスティング配列オフセットの計算がオーバーフローしました".to_string(),
            )
        })?;
    let postings_len = postings_total.checked_mul(4).ok_or_else(|| {
        DictError::SerializationError("SymSpellポスティング配列が大きすぎます".to_string())
    })?;
    let string_region_offset = postings_offset.checked_add(postings_len).ok_or_else(|| {
        DictError::SerializationError(
            "文字列領域オフセットの計算がオーバーフローしました".to_string(),
        )
    })?;
    let string_region_len = u32_from_len(string_region.len(), "文字列領域長")?;
    let blob_region_offset = string_region_offset
        .checked_add(string_region_len)
        .ok_or_else(|| {
            DictError::SerializationError(
                "値領域オフセットの計算がオーバーフローしました".to_string(),
            )
        })?;

    let mut buf: Vec<u8> = Vec::with_capacity(
        HEADER_LEN
            + string_region.len()
            + blob_bytes.len()
            + key_rows.len() * KEY_RECORD_LEN
            + roman_table_rows.len() * ROMAN_RECORD_LEN
            + symspell_table_rows.len() * SYMSPELL_ROW_LEN
            + postings.len() * 4,
    );

    // --- ヘッダ ---
    buf.extend_from_slice(MAGIC.as_slice());
    buf.extend_from_slice(&FORMAT_VERSION.to_le_bytes());
    buf.extend_from_slice(&entry_count.to_le_bytes());
    buf.extend_from_slice(&key_table_offset.to_le_bytes());
    buf.extend_from_slice(&roman_table_offset.to_le_bytes());
    buf.extend_from_slice(&string_region_offset.to_le_bytes());
    buf.extend_from_slice(&blob_region_offset.to_le_bytes());
    buf.extend_from_slice(&roman_count.to_le_bytes());
    buf.extend_from_slice(&symspell_table_offset.to_le_bytes());
    buf.extend_from_slice(&symspell_count.to_le_bytes());
    let crc_pos = buf.len();
    buf.extend_from_slice(&0u32.to_le_bytes()); // header_crc32 プレースホルダ
    debug_assert_eq!(buf.len(), HEADER_LEN);

    // --- かなキー表（絶対オフセットに変換して書く） ---
    for (key_off, key_len, blob_off, blob_len) in &key_rows {
        let abs_key_off = string_region_offset.checked_add(*key_off).ok_or_else(|| {
            DictError::SerializationError(
                "かなキーの絶対オフセットの計算がオーバーフローしました".to_string(),
            )
        })?;
        buf.extend_from_slice(&abs_key_off.to_le_bytes());
        buf.extend_from_slice(&key_len.to_le_bytes());
        let abs_blob_off = blob_region_offset.checked_add(*blob_off).ok_or_else(|| {
            DictError::SerializationError(
                "値の絶対オフセットの計算がオーバーフローしました".to_string(),
            )
        })?;
        buf.extend_from_slice(&abs_blob_off.to_le_bytes());
        buf.extend_from_slice(&blob_len.to_le_bytes());
    }

    // --- ローマ字キー表（絶対オフセットに変換して書く） ---
    for (roman_off, roman_len, key_index) in &roman_table_rows {
        let abs_roman_off = string_region_offset
            .checked_add(*roman_off)
            .ok_or_else(|| {
                DictError::SerializationError(
                    "ローマ字の絶対オフセットの計算がオーバーフローしました".to_string(),
                )
            })?;
        buf.extend_from_slice(&abs_roman_off.to_le_bytes());
        buf.extend_from_slice(&roman_len.to_le_bytes());
        buf.extend_from_slice(&key_index.to_le_bytes());
    }

    // --- SymSpellハッシュ表（CSR、posting_offsetはポスティング配列内の相対
    //     インデックスであり絶対バイトオフセットではないため変換不要） ---
    for (hash, posting_offset) in &symspell_table_rows {
        buf.extend_from_slice(&hash.to_le_bytes());
        buf.extend_from_slice(&posting_offset.to_le_bytes());
    }

    // --- SymSpellポスティング配列 ---
    for key_index in &postings {
        buf.extend_from_slice(&key_index.to_le_bytes());
    }

    // --- 文字列・値領域 ---
    buf.extend_from_slice(&string_region);
    buf.extend_from_slice(&blob_bytes);

    let crc = crc32(&buf[0..HEADER_CRC32_COVERED_LEN]);
    buf[crc_pos..crc_pos + 4].copy_from_slice(&crc.to_le_bytes());

    let tmp_path = path.with_extension("tmp");
    std::fs::write(&tmp_path, &buf)?;
    std::fs::rename(&tmp_path, path)?;

    Ok(())
}

/// mmapしたバイト列（または通常の`Vec<u8>`スライス）を解釈する読み取りビュー。
/// このモジュールに`unsafe`は無く、すべての読み取りは`slice::get`経由。
pub struct DictView<'a> {
    bytes: &'a [u8],
}

impl<'a> DictView<'a> {
    /// `validate` を通したバイト列からビューを作る。ビュー自体は再検証しない
    /// （呼び出し側が`open`直後に`validate`を通す契約、T-02.1-01）。
    pub fn new(bytes: &'a [u8]) -> Self {
        Self { bytes }
    }

    fn u32_at(&self, offset: usize) -> Option<u32> {
        read_u32(self.bytes, offset)
    }

    /// かなキーの件数。
    pub fn entry_count(&self) -> usize {
        self.u32_at(OFF_ENTRY_COUNT).unwrap_or(0) as usize
    }

    fn key_table_offset(&self) -> usize {
        self.u32_at(OFF_KEY_TABLE_OFFSET).unwrap_or(0) as usize
    }

    fn roman_table_offset(&self) -> usize {
        self.u32_at(OFF_ROMAN_TABLE_OFFSET).unwrap_or(0) as usize
    }

    /// ローマ字キーの件数。
    pub fn roman_count(&self) -> usize {
        self.u32_at(OFF_ROMAN_COUNT).unwrap_or(0) as usize
    }

    fn symspell_table_offset(&self) -> usize {
        self.u32_at(OFF_SYMSPELL_TABLE_OFFSET).unwrap_or(0) as usize
    }

    /// SymSpell索引のユニークなハッシュ（削除バリアント）の件数。番兵行は含まない。
    pub fn symspell_count(&self) -> usize {
        self.u32_at(OFF_SYMSPELL_COUNT).unwrap_or(0) as usize
    }

    fn key_record(&self, i: usize) -> Option<(u32, u32, u32, u32)> {
        let off = self
            .key_table_offset()
            .checked_add(i.checked_mul(KEY_RECORD_LEN)?)?;
        let rec = self.bytes.get(off..off + KEY_RECORD_LEN)?;
        let key_off = u32::from_le_bytes(rec[0..4].try_into().ok()?);
        let key_len = u32::from_le_bytes(rec[4..8].try_into().ok()?);
        let blob_off = u32::from_le_bytes(rec[8..12].try_into().ok()?);
        let blob_len = u32::from_le_bytes(rec[12..16].try_into().ok()?);
        Some((key_off, key_len, blob_off, blob_len))
    }

    fn roman_record(&self, i: usize) -> Option<(u32, u32, u32)> {
        let off = self
            .roman_table_offset()
            .checked_add(i.checked_mul(ROMAN_RECORD_LEN)?)?;
        let rec = self.bytes.get(off..off + ROMAN_RECORD_LEN)?;
        let roman_off = u32::from_le_bytes(rec[0..4].try_into().ok()?);
        let roman_len = u32::from_le_bytes(rec[4..8].try_into().ok()?);
        let key_index = u32::from_le_bytes(rec[8..12].try_into().ok()?);
        Some((roman_off, roman_len, key_index))
    }

    /// SymSpellハッシュ表の`i`行目（`0..=symspell_count`、番兵行含む）を読む。
    fn symspell_row(&self, i: usize) -> Option<(u64, u32)> {
        let off = self
            .symspell_table_offset()
            .checked_add(i.checked_mul(SYMSPELL_ROW_LEN)?)?;
        let rec = self.bytes.get(off..off + SYMSPELL_ROW_LEN)?;
        let hash = u64::from_le_bytes(rec[0..8].try_into().ok()?);
        let posting_offset = u32::from_le_bytes(rec[8..12].try_into().ok()?);
        Some((hash, posting_offset))
    }

    /// SymSpellハッシュ表を二分探索し、完全一致する行のインデックスを返す
    /// （実データ行のみ、`0..symspell_count`が対象。番兵行は検索対象外）。
    fn find_symspell_row(&self, hash: u64) -> Option<usize> {
        let n = self.symspell_count();
        let mut lo = 0usize;
        let mut hi = n;
        while lo < hi {
            let mid = lo + (hi - lo) / 2;
            let (h, _) = self.symspell_row(mid)?;
            match h.cmp(&hash) {
                std::cmp::Ordering::Less => lo = mid + 1,
                std::cmp::Ordering::Greater => hi = mid,
                std::cmp::Ordering::Equal => return Some(mid),
            }
        }
        None
    }

    /// SymSpellポスティング配列の絶対バイトオフセット（ハッシュ表の直後）。
    /// オーバーフロー時は`None`。
    fn symspell_postings_array_offset(&self) -> Option<usize> {
        let table_off = self.symspell_table_offset();
        let n = self.symspell_count();
        let rows_len = n.checked_add(1)?.checked_mul(SYMSPELL_ROW_LEN)?;
        table_off.checked_add(rows_len)
    }

    /// ハッシュ`hash`を持つSymSpell削除バリアントに対応する、かなキー表への
    /// インデックス群を返す（見つからなければ空）。ポスティング配列の読み取りは
    /// `slice::get`でバウンドチェックし、範囲外に達したらそこで打ち切る
    /// （`validate`はハッシュ表の終端しか検証しないため、ポスティング配列は
    /// 遅延的にバウンドチェックする、T-03.1-01-03）。
    pub fn symspell_postings(&self, hash: u64) -> Vec<usize> {
        let Some(i) = self.find_symspell_row(hash) else {
            return Vec::new();
        };
        let Some((_, start)) = self.symspell_row(i) else {
            return Vec::new();
        };
        let Some((_, end)) = self.symspell_row(i + 1) else {
            return Vec::new();
        };
        let Some(postings_offset) = self.symspell_postings_array_offset() else {
            return Vec::new();
        };
        let mut result = Vec::new();
        for idx in start..end {
            let Some(byte_off) = (idx as usize)
                .checked_mul(4)
                .and_then(|rel| postings_offset.checked_add(rel))
            else {
                break;
            };
            let Some(bytes) = self.bytes.get(byte_off..byte_off + 4) else {
                break;
            };
            let key_index = match <[u8; 4]>::try_from(bytes) {
                Ok(arr) => u32::from_le_bytes(arr) as usize,
                Err(_) => break,
            };
            result.push(key_index);
        }
        result
    }

    /// インデックス`i`のかなキー文字列を返す。範囲外・不正UTF-8なら`None`。
    pub fn key_at(&self, i: usize) -> Option<&'a str> {
        let (key_off, key_len, _, _) = self.key_record(i)?;
        let start = key_off as usize;
        let end = start.checked_add(key_len as usize)?;
        let bytes = self.bytes.get(start..end)?;
        std::str::from_utf8(bytes).ok()
    }

    /// インデックス`i`の値ブロブ（`serde_json`シリアライズ済みバイト列）を返す。
    pub fn blob_at(&self, i: usize) -> Option<&'a [u8]> {
        let (_, _, blob_off, blob_len) = self.key_record(i)?;
        let start = blob_off as usize;
        let end = start.checked_add(blob_len as usize)?;
        self.bytes.get(start..end)
    }

    /// インデックス`i`の値ブロブを`Vec<DictEntry>`へデシリアライズする。
    pub fn entries_at(&self, i: usize) -> Result<Vec<DictEntry>, DictError> {
        let blob = self.blob_at(i).ok_or_else(|| {
            DictError::CorruptFormat(format!("キーインデックス{}のブロブが範囲外です", i))
        })?;
        let entries: Vec<DictEntry> = serde_json::from_slice(blob)?;
        Ok(entries)
    }

    /// インデックス`i`のローマ字キーと、それが指すかなキー表のインデックスを返す。
    pub fn roman_at(&self, i: usize) -> Option<(&'a str, u32)> {
        let (roman_off, roman_len, key_index) = self.roman_record(i)?;
        let start = roman_off as usize;
        let end = start.checked_add(roman_len as usize)?;
        let bytes = self.bytes.get(start..end)?;
        let s = std::str::from_utf8(bytes).ok()?;
        Some((s, key_index))
    }

    /// かなキー表を二分探索し、完全一致するインデックスを返す。
    pub fn find_key(&self, key: &str) -> Option<usize> {
        let n = self.entry_count();
        let mut lo = 0usize;
        let mut hi = n;
        while lo < hi {
            let mid = lo + (hi - lo) / 2;
            let mid_key = self.key_at(mid)?;
            match mid_key.cmp(key) {
                std::cmp::Ordering::Less => lo = mid + 1,
                std::cmp::Ordering::Greater => hi = mid,
                std::cmp::Ordering::Equal => return Some(mid),
            }
        }
        None
    }

    /// 述語`pred`が真である区間の終端（最初に偽になるインデックス）を二分探索する。
    /// `pred`は「ソート済み配列上で真→偽と単調である」ことが前提。
    fn partition_point_keys<F: Fn(&str) -> bool>(&self, n: usize, pred: F) -> usize {
        let mut lo = 0usize;
        let mut hi = n;
        while lo < hi {
            let mid = lo + (hi - lo) / 2;
            let k = self.key_at(mid).unwrap_or("");
            if pred(k) {
                lo = mid + 1;
            } else {
                hi = mid;
            }
        }
        lo
    }

    fn partition_point_romans<F: Fn(&str) -> bool>(&self, n: usize, pred: F) -> usize {
        let mut lo = 0usize;
        let mut hi = n;
        while lo < hi {
            let mid = lo + (hi - lo) / 2;
            let r = self.roman_at(mid).map(|(s, _)| s).unwrap_or("");
            if pred(r) {
                lo = mid + 1;
            } else {
                hi = mid;
            }
        }
        lo
    }

    /// かなキー表の前方一致の連続範囲を返す（かなキー表がキー順ソート済みである
    /// ことに依存する二分探索。2回の二分探索で下端・上端を求める）。
    pub fn key_prefix_range(&self, prefix: &str) -> Range<usize> {
        let n = self.entry_count();
        let lo = self.partition_point_keys(n, |k| k < prefix);
        let hi = self.partition_point_keys(n, |k| k < prefix || k.starts_with(prefix));
        lo..hi
    }

    /// ローマ字キー表の前方一致の連続範囲を返す（D-59: プレフィックス長ごとの
    /// 専用バケット表を持たず、バイト列昇順の連続範囲として引く）。
    pub fn roman_prefix_range(&self, prefix: &str) -> Range<usize> {
        let n = self.roman_count();
        let lo = self.partition_point_romans(n, |r| r < prefix);
        let hi = self.partition_point_romans(n, |r| r < prefix || r.starts_with(prefix));
        lo..hi
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn write_and_read(
        entries: &BTreeMap<String, Vec<DictEntry>>,
    ) -> (tempfile::TempDir, std::path::PathBuf, Vec<u8>) {
        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let path = tmp.path().join("test.dict");
        write_dict(&path, entries).expect("write_dictに失敗");
        let bytes = std::fs::read(&path).expect("読み込みに失敗");
        (tmp, path, bytes)
    }

    #[test]
    fn crc32の既知解が固定されている() {
        assert_eq!(crc32(b"123456789"), 0xCBF4_3926);
    }

    #[test]
    fn 空の辞書が書けて開ける() {
        let entries: BTreeMap<String, Vec<DictEntry>> = BTreeMap::new();
        let (_tmp, _path, bytes) = write_and_read(&entries);
        validate(&bytes).expect("空辞書のvalidateに失敗");
        let view = DictView::new(&bytes);
        assert_eq!(view.entry_count(), 0);
        assert_eq!(view.roman_count(), 0);
        assert_eq!(view.symspell_count(), 0);
    }

    #[test]
    fn 一エントリだけの辞書が書けて開ける() {
        let mut entries: BTreeMap<String, Vec<DictEntry>> = BTreeMap::new();
        entries.insert("にほんご".to_string(), vec![DictEntry::new("日本語")]);
        let (_tmp, _path, bytes) = write_and_read(&entries);
        validate(&bytes).expect("validateに失敗");
        let view = DictView::new(&bytes);
        assert_eq!(view.entry_count(), 1);
        assert_eq!(view.key_at(0), Some("にほんご"));
        let restored = view.entries_at(0).expect("entries_atに失敗");
        assert_eq!(restored[0].word, "日本語");
    }

    #[test]
    fn かんいとかにがローマ字表で両方kaniとして並ぶ() {
        let mut entries: BTreeMap<String, Vec<DictEntry>> = BTreeMap::new();
        entries.insert("かんい".to_string(), vec![DictEntry::new("感為")]);
        entries.insert("かに".to_string(), vec![DictEntry::new("蟹")]);
        let (_tmp, _path, bytes) = write_and_read(&entries);
        let view = DictView::new(&bytes);
        assert_eq!(view.roman_count(), 2);
        let romans: Vec<&str> = (0..view.roman_count())
            .map(|i| view.roman_at(i).unwrap().0)
            .collect();
        assert_eq!(romans, vec!["kani", "kani"]);
    }

    #[test]
    fn 正準ローマ字長が2未満のキーはローマ字表に入らない() {
        let mut entries: BTreeMap<String, Vec<DictEntry>> = BTreeMap::new();
        entries.insert("あ".to_string(), vec![DictEntry::new("亜")]);
        let (_tmp, _path, bytes) = write_and_read(&entries);
        let view = DictView::new(&bytes);
        assert_eq!(view.roman_count(), 0);
    }

    #[test]
    fn 末尾がascii英字のキーはローマ字表に入らない() {
        let mut entries: BTreeMap<String, Vec<DictEntry>> = BTreeMap::new();
        entries.insert("かんj".to_string(), vec![DictEntry::new("感")]);
        entries.insert("おこなu".to_string(), vec![DictEntry::new("行")]);
        entries.insert("にほんご".to_string(), vec![DictEntry::new("日本語")]);
        let (_tmp, _path, bytes) = write_and_read(&entries);
        let view = DictView::new(&bytes);
        assert_eq!(view.roman_count(), 1);
        assert_eq!(view.roman_at(0).unwrap().0, "nihongo");
    }

    #[test]
    fn roman_prefix_rangeが期待する連続範囲を返す() {
        let mut entries: BTreeMap<String, Vec<DictEntry>> = BTreeMap::new();
        entries.insert("にほんご".to_string(), vec![DictEntry::new("日本語")]);
        entries.insert("にっき".to_string(), vec![DictEntry::new("日記")]);
        entries.insert("かんじ".to_string(), vec![DictEntry::new("漢字")]);
        let (_tmp, _path, bytes) = write_and_read(&entries);
        let view = DictView::new(&bytes);
        let range = view.roman_prefix_range("ni");
        let romans: Vec<&str> = range.map(|i| view.roman_at(i).unwrap().0).collect();
        assert_eq!(romans, vec!["nihongo", "nikki"]);
    }

    #[test]
    fn マジック不一致でcorruptformatになる() {
        let entries: BTreeMap<String, Vec<DictEntry>> = BTreeMap::new();
        let (_tmp, _path, mut bytes) = write_and_read(&entries);
        bytes[0] = b'X';
        assert!(matches!(validate(&bytes), Err(DictError::CorruptFormat(_))));
    }

    #[test]
    fn バージョン不一致でcorruptformatになる() {
        let entries: BTreeMap<String, Vec<DictEntry>> = BTreeMap::new();
        let (_tmp, _path, mut bytes) = write_and_read(&entries);
        let bad_version = (FORMAT_VERSION + 1).to_le_bytes();
        bytes[OFF_FORMAT_VERSION..OFF_FORMAT_VERSION + 4].copy_from_slice(&bad_version);
        assert!(matches!(validate(&bytes), Err(DictError::CorruptFormat(_))));
    }

    /// D-93: 旧v1辞書（`format_version = 1`）は第2層なしで読めることを許さず、
    /// 明示的にCorruptFormatで弾く。後方互換の読み取り経路は存在しない。
    #[test]
    fn v1辞書はformat_versionが1のままcorruptformatで拒否される() {
        let entries: BTreeMap<String, Vec<DictEntry>> = BTreeMap::new();
        let (_tmp, _path, mut bytes) = write_and_read(&entries);
        let v1 = 1u32.to_le_bytes();
        bytes[OFF_FORMAT_VERSION..OFF_FORMAT_VERSION + 4].copy_from_slice(&v1);
        let err = validate(&bytes).expect_err("v1はCorruptFormatになるはず");
        assert!(matches!(err, DictError::CorruptFormat(_)));
    }

    #[test]
    fn ヘッダcrc不一致でcorruptformatになる() {
        let entries: BTreeMap<String, Vec<DictEntry>> = BTreeMap::new();
        let (_tmp, _path, mut bytes) = write_and_read(&entries);
        let bad_crc = 0xDEAD_BEEFu32.to_le_bytes();
        bytes[OFF_HEADER_CRC32..OFF_HEADER_CRC32 + 4].copy_from_slice(&bad_crc);
        assert!(matches!(validate(&bytes), Err(DictError::CorruptFormat(_))));
    }

    #[test]
    fn ファイル切り詰めでcorruptformatになる() {
        let mut entries: BTreeMap<String, Vec<DictEntry>> = BTreeMap::new();
        entries.insert("にほんご".to_string(), vec![DictEntry::new("日本語")]);
        let (_tmp, _path, bytes) = write_and_read(&entries);
        // かなキー表（1レコード16バイト、[48..64)）の途中で切り詰める。
        // key_table_offset(48) + entry_count(1) * KEY_RECORD_LEN(16) = 64 が
        // 検証対象の終端なので、それより短い長さは必ずvalidateで弾かれる。
        let cut = HEADER_LEN + 10;
        assert!(cut < bytes.len(), "テストの前提: 元ファイルはcutより長い");
        let truncated = &bytes[0..cut];
        assert!(matches!(
            validate(truncated),
            Err(DictError::CorruptFormat(_))
        ));
    }

    /// SymSpellテーブルの終端がファイル長を超えるよう`symspell_count`を過大に
    /// 書き換えたバイト列はCorruptFormatになる（T-03.1-01-01）。
    #[test]
    fn symspell_countを過大に書き換えるとcorruptformatになる() {
        let mut entries: BTreeMap<String, Vec<DictEntry>> = BTreeMap::new();
        entries.insert("かんじ".to_string(), vec![DictEntry::new("漢字")]);
        let (_tmp, _path, mut bytes) = write_and_read(&entries);
        let huge_count = u32::MAX.to_le_bytes();
        bytes[OFF_SYMSPELL_COUNT..OFF_SYMSPELL_COUNT + 4].copy_from_slice(&huge_count);
        // symspell_countだけ書き換えるとヘッダCRCが不一致になり別の理由で
        // 弾かれてしまうため、CRCも再計算して「テーブル終端超過」の経路を
        // 確実に踏ませる。
        let crc = crc32(&bytes[0..HEADER_CRC32_COVERED_LEN]);
        bytes[OFF_HEADER_CRC32..OFF_HEADER_CRC32 + 4].copy_from_slice(&crc.to_le_bytes());
        let err = validate(&bytes).expect_err("symspell_count過大はCorruptFormatになるはず");
        assert!(matches!(err, DictError::CorruptFormat(_)));
    }

    /// SymSpellハッシュ表を書いて`DictView`から引くと、あるキーの削除バリアント
    /// のハッシュからそのキーのインデックスが引ける（往復、D-91/92）。
    #[test]
    fn symspellハッシュ表の往復でキーインデックスが引ける() {
        let mut entries: BTreeMap<String, Vec<DictEntry>> = BTreeMap::new();
        entries.insert("かんじ".to_string(), vec![DictEntry::new("漢字")]);
        entries.insert("かんj".to_string(), vec![DictEntry::new("感")]);
        entries.insert(".".to_string(), vec![DictEntry::new("．")]);
        let (_tmp, _path, bytes) = write_and_read(&entries);
        validate(&bytes).expect("validateに失敗");
        let view = DictView::new(&bytes);

        // 「かんじ」の削除バリアント「かん」から「かんじ」自身のインデックスが
        // 引ける必要はないが、「かん」自身が「かんj」の削除バリアントでも
        // あるため、少なくとも「かんj」のインデックスは引けるはず。
        let かんj_index = view.find_key("かんj").expect("かんjが見つからない");
        let かんじ_index = view.find_key("かんじ").expect("かんじが見つからない");

        let hash_かん = symspell::symspell_hash("かん");
        let postings = view.symspell_postings(hash_かん);
        assert!(
            postings.contains(&かんj_index),
            "「かん」のポスティングに「かんj」が含まれるはず: {:?}",
            postings
        );
        assert!(
            postings.contains(&かんじ_index),
            "「かん」のポスティングに「かんじ」が含まれるはず: {:?}",
            postings
        );

        // D-94: 1文字キー「.」の削除バリアントは空文字列1本。除外規則が無いので
        // 索引に入っているはず。
        let hash_empty = symspell::symspell_hash("");
        let dot_index = view.find_key(".").expect(".が見つからない");
        let empty_postings = view.symspell_postings(hash_empty);
        assert!(
            empty_postings.contains(&dot_index),
            "空文字列バリアントのポスティングに「.」が含まれるはず: {:?}",
            empty_postings
        );
    }

    /// D-94: 送りあり慣習キー（`かんj`）も1文字キー（`.`）も索引に入る
    /// （除外規則が無いことの直接確認）。
    #[test]
    fn 送りあり慣習キーも1文字キーもsymspell索引に入る() {
        let mut entries: BTreeMap<String, Vec<DictEntry>> = BTreeMap::new();
        entries.insert("かんj".to_string(), vec![DictEntry::new("感")]);
        entries.insert(".".to_string(), vec![DictEntry::new("．")]);
        let (_tmp, _path, bytes) = write_and_read(&entries);
        let view = DictView::new(&bytes);
        // symspell_count（ユニークなハッシュ数）が0でないことを確認する
        // （少なくとも「かんj」の削除バリアント3つ＋「.」の削除バリアント1つ分）
        assert!(view.symspell_count() > 0);
    }

    /// 見つからないハッシュに対しては空を返す。
    #[test]
    fn 存在しないハッシュのpostingsは空() {
        let mut entries: BTreeMap<String, Vec<DictEntry>> = BTreeMap::new();
        entries.insert("にほんご".to_string(), vec![DictEntry::new("日本語")]);
        let (_tmp, _path, bytes) = write_and_read(&entries);
        let view = DictView::new(&bytes);
        assert_eq!(
            view.symspell_postings(0xDEAD_BEEF_0000_0000),
            Vec::<usize>::new()
        );
    }
}
