//! 不変マスター辞書（mmap + 二分探索）の読み取り専用リーダー
//!
//! `dict_format` が定義するオンディスクレイアウトを読み取り専用でmmapし、
//! `Dictionary` トレイトを実装する。書き込み可能な可変マップAPI（memmap2の
//! 可変マップ系）には一切触れない（root所有・644で配置される辞書を
//! 一般ユーザープロセスが開けなくなる事故を防ぐ、T-02.1-02のmitigation）。

use std::fs::File;
use std::path::{Path, PathBuf};

use memmap2::Mmap;

use crate::dictionary::dict_format::{self, DictView};
use crate::dictionary::{DictEntry, DictError, Dictionary, DictionaryMode, RomanKey};
use crate::symspell;

/// mmap + 二分探索の読み取り専用辞書
pub struct ImmutableFileDict {
    /// 辞書ファイルのパス
    path: PathBuf,
    /// mmapより長生きさせるために保持する（Dropの順序はフィールド宣言順）
    _file: File,
    /// 読み取り専用マップ
    mmap: Mmap,
}

impl ImmutableFileDict {
    /// 指定されたパスの不変フォーマット辞書ファイルを読み取り専用でmmapして開く。
    ///
    /// `File::open`（読み取り専用）で `ErrorKind::NotFound` は `DictError::NotFound`、
    /// それ以外のI/Oエラーは `DictError::IoError` になる。マップ後ただちに
    /// `dict_format::validate` を通し、失敗したら `DictError::CorruptFormat` を返す
    /// （この検証を通る前のオフセット値は使わない）。sledと違って、存在しない
    /// パスに対して空の辞書を新規作成することはない（D-64）。
    pub fn open(path: impl AsRef<Path>) -> Result<Self, DictError> {
        let path = path.as_ref().to_path_buf();
        let file = File::open(&path).map_err(|e| {
            if e.kind() == std::io::ErrorKind::NotFound {
                DictError::NotFound(path.clone())
            } else {
                DictError::IoError(e)
            }
        })?;
        // SAFETY: 読み取り専用でマップする。ファイルはこの関数のスコープ中
        // 一貫して読み取り専用でオープンされており、書き込み可能な可変マップ
        // APIには一切触れない。マップ中に他プロセスがファイルを書き換えない
        // ことは理想的には呼び出し側の運用（root所有644・パッケージ管理下）
        // で保証されるが、この関数自体はその条件を検証しない（02.1-REVIEW
        // CR-01）。本番の呼び出し元である`fcitx5-sekka`の`openDictionaries()`
        // は、実行中のユーザーから書き込み可能なパスをmmapする前に
        // `access(path, W_OK)`で拒否する形で最小限のディフェンスを行っている
        // （設定UIから任意パスへ変更できるため、その一層だけでは他プロセス/
        // rootによる書き換えやSIGBUSを完全には防げない — 将来的な追加対策は
        // 02.1-REVIEW CR-01参照）。このライブラリ関数を直接呼ぶ他の呼び出し元
        // （テスト・`sekka-dict-tool`等）は、mmap中に書き換えられない前提を
        // 自身で満たす責任を負う。
        let mmap = unsafe { Mmap::map(&file) }.map_err(DictError::IoError)?;
        dict_format::validate(&mmap[..])?;
        Ok(Self {
            path,
            _file: file,
            mmap,
        })
    }

    fn view(&self) -> DictView<'_> {
        DictView::new(&self.mmap[..])
    }
}

impl Dictionary for ImmutableFileDict {
    fn lookup(&self, reading: &str) -> Result<Vec<DictEntry>, DictError> {
        let view = self.view();
        match view.find_key(reading) {
            Some(i) => view.entries_at(i),
            None => Ok(Vec::new()),
        }
    }

    fn prefix_search(&self, prefix: &str) -> Result<Vec<(String, Vec<DictEntry>)>, DictError> {
        let view = self.view();
        let range = view.key_prefix_range(prefix);
        let mut results = Vec::with_capacity(range.len());
        for i in range {
            let key = view.key_at(i).ok_or_else(|| {
                DictError::CorruptFormat(format!("キーインデックス{}が範囲外です", i))
            })?;
            let entries = view.entries_at(i)?;
            results.push((key.to_string(), entries));
        }
        Ok(results)
    }

    fn path(&self) -> &Path {
        &self.path
    }

    fn mode(&self) -> DictionaryMode {
        DictionaryMode::ReadOnly
    }

    fn roman_bucket(&self, roman_prefix: &str) -> Result<Vec<RomanKey>, DictError> {
        let view = self.view();
        let range = view.roman_prefix_range(roman_prefix);
        let mut results = Vec::with_capacity(range.len());
        for i in range {
            let (roman, key_index) = view.roman_at(i).ok_or_else(|| {
                DictError::CorruptFormat(format!("ローマ字インデックス{}が範囲外です", i))
            })?;
            let reading = view.key_at(key_index as usize).ok_or_else(|| {
                DictError::CorruptFormat(format!(
                    "ローマ字が指すキーインデックス{}が範囲外です",
                    key_index
                ))
            })?;
            results.push(RomanKey {
                reading: reading.to_string(),
                roman: roman.to_string(),
            });
        }
        Ok(results)
    }

    fn symspell_bucket(&self, variant: &str) -> Result<Vec<String>, DictError> {
        let view = self.view();
        let hash = symspell::symspell_hash(variant);
        let mut results = Vec::new();
        for key_index in view.symspell_postings(hash) {
            let reading = view.key_at(key_index).ok_or_else(|| {
                DictError::CorruptFormat(format!(
                    "SymSpellが指すキーインデックス{}が範囲外です",
                    key_index
                ))
            })?;
            results.push(reading.to_string());
        }
        Ok(results)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::dictionary::dict_format::{write_dict, HEADER_LEN, KEY_RECORD_LEN};
    use crate::roman_index::{length_ok, query_prefix};
    use std::collections::BTreeMap;
    use strsim::jaro_winkler;

    /// テスト用の一時ディレクトリに不変フォーマット辞書ファイルを作るヘルパー。
    /// `file_dict.rs` の `create_test_db` の analog。
    fn create_test_dict(dir: &Path, entries: &BTreeMap<String, Vec<DictEntry>>) -> PathBuf {
        let path = dir.join("test.dict");
        write_dict(&path, entries).expect("write_dictに失敗");
        path
    }

    fn mini_dict_entries() -> BTreeMap<String, Vec<DictEntry>> {
        // e2e/fixtures/mini-dict.skk と同じ内容（D-52の必須6エントリ）
        let mut entries: BTreeMap<String, Vec<DictEntry>> = BTreeMap::new();
        entries.insert("にほんご".to_string(), vec![DictEntry::new("日本語")]);
        entries.insert("かんj".to_string(), vec![DictEntry::new("感")]);
        entries.insert("おこなu".to_string(), vec![DictEntry::new("行")]);
        entries.insert(
            ".".to_string(),
            vec![
                DictEntry::new("．"),
                DictEntry::new("・"),
                DictEntry::new("。"),
                DictEntry::new("…"),
            ],
        );
        entries.insert(
            ",".to_string(),
            vec![DictEntry::new("，"), DictEntry::new("、")],
        );
        entries.insert("#ねん".to_string(), vec![DictEntry::new("#3年")]);
        entries
    }

    #[test]
    fn タイプミスnihognoからにほんごのエントリに到達できる() {
        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let path = create_test_dict(tmp.path(), &mini_dict_entries());

        // 1. write_dictで書いた一時ファイルを ImmutableFileDict::open で開く
        let dict = ImmutableFileDict::open(&path).expect("辞書のオープンに失敗");

        // 2. query_prefixがクエリ7文字→プレフィックス長3で"nih"を返す
        let prefix = query_prefix("nihogno").expect("プレフィックスの取得に失敗");
        assert_eq!(prefix, "nih");

        // 3. roman_bucket("nih")ににほんご/nihongoが含まれる
        let bucket = dict.roman_bucket(&prefix).expect("roman_bucketに失敗");
        assert!(bucket.contains(&RomanKey {
            reading: "にほんご".to_string(),
            roman: "nihongo".to_string(),
        }));

        // 4. length_ok(7, 7) が true で、jaro_winkler("nihogno", "nihongo") が0.94以上
        //    （実測値をそのまま使う。推測で書かない）
        assert!(length_ok("nihogno".len(), "nihongo".len()));
        let sim = jaro_winkler("nihogno", "nihongo");
        assert!(
            sim >= 0.94,
            "jaro_winkler(\"nihogno\", \"nihongo\") = {} は0.94未満",
            sim
        );

        // 5. lookup("にほんご")が日本語を含むDictEntryを返す
        let looked_up = dict.lookup("にほんご").expect("lookupに失敗");
        assert!(looked_up.iter().any(|e| e.word == "日本語"));
    }

    /// D-91/92/94: `symspell_bucket`はmmap越しにハッシュ表を二分探索し、
    /// 削除バリアントを共有する元のかなキー群を返す。「こんちは」は
    /// 「こんにちは」の削除バリアント（「に」を削除）なので引ける。
    #[test]
    fn symspell_bucketでこんちはからこんにちはが引ける() {
        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let mut entries: BTreeMap<String, Vec<DictEntry>> = BTreeMap::new();
        entries.insert("こんにちは".to_string(), vec![DictEntry::new("今日は")]);
        let path = create_test_dict(tmp.path(), &entries);
        let dict = ImmutableFileDict::open(&path).expect("辞書のオープンに失敗");

        let bucket = dict
            .symspell_bucket("こんちは")
            .expect("symspell_bucketに失敗");
        assert!(
            bucket.contains(&"こんにちは".to_string()),
            "「こんちは」のバケットに「こんにちは」が含まれるはず: {:?}",
            bucket
        );
    }

    /// 索引に無いバリアントを引くと空を返す（見つからなければ空、D-91の仕様）。
    #[test]
    fn symspell_bucketで存在しないバリアントは空を返す() {
        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let path = create_test_dict(tmp.path(), &mini_dict_entries());
        let dict = ImmutableFileDict::open(&path).expect("辞書のオープンに失敗");

        let bucket = dict
            .symspell_bucket("ぜんぜんちがうもじれつ")
            .expect("symspell_bucketに失敗");
        assert!(bucket.is_empty());
    }

    #[test]
    fn 存在しないパスでnotfoundを返しファイルもディレクトリも作られない() {
        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let missing_path = tmp.path().join("does-not-exist.dict");

        let result = ImmutableFileDict::open(&missing_path);
        assert!(matches!(result, Err(DictError::NotFound(_))));
        assert!(!missing_path.exists());
    }

    #[test]
    fn マジック破壊でcorruptformatになる() {
        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let path = create_test_dict(tmp.path(), &mini_dict_entries());
        let mut bytes = std::fs::read(&path).expect("読み込みに失敗");
        bytes[0] = b'X';
        std::fs::write(&path, &bytes).expect("書き戻しに失敗");

        let result = ImmutableFileDict::open(&path);
        assert!(matches!(result, Err(DictError::CorruptFormat(_))));
    }

    #[test]
    fn バージョン不一致でcorruptformatになる() {
        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let path = create_test_dict(tmp.path(), &mini_dict_entries());
        let mut bytes = std::fs::read(&path).expect("読み込みに失敗");
        let bad_version = (dict_format::FORMAT_VERSION + 1).to_le_bytes();
        bytes[8..12].copy_from_slice(&bad_version);
        std::fs::write(&path, &bytes).expect("書き戻しに失敗");

        let result = ImmutableFileDict::open(&path);
        assert!(matches!(result, Err(DictError::CorruptFormat(_))));
    }

    #[test]
    fn ヘッダcrc不一致でcorruptformatになる() {
        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let path = create_test_dict(tmp.path(), &mini_dict_entries());
        let mut bytes = std::fs::read(&path).expect("読み込みに失敗");
        let bad_crc = 0xDEAD_BEEFu32.to_le_bytes();
        // OFF_HEADER_CRC32 = 44（HEADER_LEN=48へ拡張されたv2フォーマット、03.1-01）
        bytes[44..48].copy_from_slice(&bad_crc);
        std::fs::write(&path, &bytes).expect("書き戻しに失敗");

        let result = ImmutableFileDict::open(&path);
        assert!(matches!(result, Err(DictError::CorruptFormat(_))));
    }

    #[test]
    fn ファイル切り詰めでcorruptformatになる() {
        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let path = create_test_dict(tmp.path(), &mini_dict_entries());
        let bytes = std::fs::read(&path).expect("読み込みに失敗");
        // かなキー表の途中（6エントリ分のレコードの途中）で切り詰める。
        // key_table_offset + 1レコード分より短くする必要はなく、
        // 全テーブルの終端よりはっきり短い位置で切ればよい。
        let cut = HEADER_LEN + KEY_RECORD_LEN; // 6エントリのうち1件分しか収まらない長さ
        assert!(cut < bytes.len(), "テストの前提: 元ファイルはcutより長い");
        std::fs::write(&path, &bytes[0..cut]).expect("書き戻しに失敗");

        let result = ImmutableFileDict::open(&path);
        assert!(matches!(result, Err(DictError::CorruptFormat(_))));
    }

    #[test]
    fn 辞書モードが読み取り専用である() {
        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let path = create_test_dict(tmp.path(), &mini_dict_entries());
        let dict = ImmutableFileDict::open(&path).expect("辞書のオープンに失敗");
        assert_eq!(dict.mode(), DictionaryMode::ReadOnly);
    }

    #[test]
    fn ImmutableFileDictのsaveは何もせずOkを返す() {
        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let path = create_test_dict(tmp.path(), &mini_dict_entries());
        let dict = ImmutableFileDict::open(&path).expect("辞書のオープンに失敗");

        let before = std::fs::metadata(&path).expect("メタデータの取得に失敗");
        let before_len = before.len();
        let before_mtime = before.modified().expect("mtimeの取得に失敗");

        assert!(dict.save().is_ok());

        let after = std::fs::metadata(&path).expect("メタデータの取得に失敗");
        assert_eq!(
            before_len,
            after.len(),
            "saveでファイル長が変わらないはず（既定実装は何もしない）"
        );
        assert_eq!(
            before_mtime,
            after.modified().expect("mtimeの取得に失敗"),
            "saveで更新時刻が変わらないはず（既定実装は何もしない）"
        );
    }
}
