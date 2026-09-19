//! マスター辞書（読み取り専用）の実装
//!
//! sledデータベースを用いた読み取り専用辞書。
//! キーはUTF-8の読み文字列、値はJSON形式にシリアライズされた`Vec<DictEntry>`。

use std::path::{Path, PathBuf};

use crate::dictionary::{DictEntry, DictError, Dictionary, DictionaryMode};

/// sledバックエンドのマスター辞書（読み取り専用）
///
/// sledデータベースを読み取り専用モードで開き、辞書検索を提供する。
/// マスター辞書は変換エンジンが参照する基本辞書として使用される。
pub struct FileDict {
    /// 辞書ファイルのパス
    path: PathBuf,
    /// sledデータベースハンドル
    db: sled::Db,
}

impl FileDict {
    /// 指定されたパスのsled辞書を読み取り専用モードで開く
    ///
    /// # 引数
    /// * `path` - sledデータベースのディレクトリパス
    ///
    /// # エラー
    /// データベースのオープンに失敗した場合は`DictError::BackendError`を返す。
    pub fn open(path: impl AsRef<Path>) -> Result<Self, DictError> {
        let path = path.as_ref().to_path_buf();
        let db = sled::open(&path)?;
        Ok(Self { path, db })
    }

    /// 生のバイト列をDictEntryのベクタにデシリアライズする
    fn deserialize_entries(bytes: &[u8]) -> Result<Vec<DictEntry>, DictError> {
        let json_str = std::str::from_utf8(bytes).map_err(|e| {
            DictError::SerializationError(format!("UTF-8デコードに失敗: {}", e))
        })?;
        let entries: Vec<DictEntry> = serde_json::from_str(json_str)?;
        Ok(entries)
    }
}

impl Dictionary for FileDict {
    /// 読みによる完全一致検索を行う
    ///
    /// sledデータベースからキーを取得し、JSON値をデシリアライズして返す。
    /// キーが存在しない場合は空のベクタを返す。
    fn lookup(&self, reading: &str) -> Result<Vec<DictEntry>, DictError> {
        match self.db.get(reading.as_bytes())? {
            Some(value) => Self::deserialize_entries(&value),
            None => Ok(Vec::new()),
        }
    }

    /// 読みの前方一致検索を行う
    ///
    /// sledのscan_prefixを用いて、指定されたプレフィクスで始まる全てのキーを走査し、
    /// 各キーに対応する変換候補をまとめて返す。
    fn prefix_search(&self, prefix: &str) -> Result<Vec<(String, Vec<DictEntry>)>, DictError> {
        let mut results = Vec::new();
        for item in self.db.scan_prefix(prefix.as_bytes()) {
            let (key, value) = item?;
            let reading = std::str::from_utf8(&key).map_err(|e| {
                DictError::SerializationError(format!("キーのUTF-8デコードに失敗: {}", e))
            })?;
            let entries = Self::deserialize_entries(&value)?;
            results.push((reading.to_string(), entries));
        }
        Ok(results)
    }

    /// 辞書ファイルのパスを返す
    fn path(&self) -> &Path {
        &self.path
    }

    /// 辞書の動作モードを返す（常に読み取り専用）
    fn mode(&self) -> DictionaryMode {
        DictionaryMode::ReadOnly
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::path::PathBuf;

    /// テスト用の一時sledデータベースを作成し、指定されたエントリを書き込む
    fn create_test_db(
        dir: &std::path::Path,
        entries: &[(&str, Vec<DictEntry>)],
    ) -> PathBuf {
        let db_path = dir.join("test_dict");
        let db = sled::open(&db_path).expect("テスト用DBの作成に失敗");
        for (reading, dict_entries) in entries {
            let json = serde_json::to_string(dict_entries).expect("シリアライズに失敗");
            db.insert(reading.as_bytes(), json.as_bytes())
                .expect("テストデータの挿入に失敗");
        }
        db.flush().expect("フラッシュに失敗");
        drop(db);
        db_path
    }

    #[test]
    fn 完全一致検索で候補を取得できる() {
        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let entries = vec![DictEntry::new("漢字").with_annotation("常用漢字")];
        let db_path = create_test_db(tmp.path(), &[("かんじ", entries.clone())]);

        let dict = FileDict::open(&db_path).expect("辞書のオープンに失敗");
        let result = dict.lookup("かんじ").expect("検索に失敗");

        assert_eq!(result.len(), 1);
        assert_eq!(result[0].word, "漢字");
        assert_eq!(result[0].annotation, Some("常用漢字".to_string()));
    }

    #[test]
    fn 存在しない読みを検索すると空のベクタを返す() {
        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let db_path = create_test_db(tmp.path(), &[]);

        let dict = FileDict::open(&db_path).expect("辞書のオープンに失敗");
        let result = dict.lookup("そんざいしない").expect("検索に失敗");

        assert!(result.is_empty());
    }

    #[test]
    fn 前方一致検索で複数の読みを取得できる() {
        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let entries_data = vec![
            ("かん", vec![DictEntry::new("缶")]),
            ("かんじ", vec![DictEntry::new("漢字"), DictEntry::new("感じ")]),
            ("かんぜん", vec![DictEntry::new("完全")]),
            ("きょう", vec![DictEntry::new("今日")]),
        ];
        let db_path = create_test_db(tmp.path(), &entries_data);

        let dict = FileDict::open(&db_path).expect("辞書のオープンに失敗");
        let results = dict.prefix_search("かん").expect("前方一致検索に失敗");

        // 「かん」で始まるキーは3つ（「きょう」は含まれない）
        assert_eq!(results.len(), 3);
        let readings: Vec<&str> = results.iter().map(|(r, _)| r.as_str()).collect();
        assert!(readings.contains(&"かん"));
        assert!(readings.contains(&"かんじ"));
        assert!(readings.contains(&"かんぜん"));
    }

    #[test]
    fn 前方一致検索でプレフィクスに一致するものがなければ空を返す() {
        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let db_path = create_test_db(
            tmp.path(),
            &[("あいう", vec![DictEntry::new("合言葉")])],
        );

        let dict = FileDict::open(&db_path).expect("辞書のオープンに失敗");
        let results = dict.prefix_search("か").expect("前方一致検索に失敗");

        assert!(results.is_empty());
    }

    #[test]
    fn 辞書モードが読み取り専用である() {
        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let db_path = create_test_db(tmp.path(), &[]);

        let dict = FileDict::open(&db_path).expect("辞書のオープンに失敗");

        assert_eq!(dict.mode(), DictionaryMode::ReadOnly);
    }

    #[test]
    fn パスが正しく返される() {
        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let db_path = create_test_db(tmp.path(), &[]);

        let dict = FileDict::open(&db_path).expect("辞書のオープンに失敗");

        assert_eq!(dict.path(), db_path.as_path());
    }

    #[test]
    fn 複数候補を持つ読みの検索() {
        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let entries = vec![
            DictEntry::new("橋").with_frequency(80),
            DictEntry::new("箸").with_frequency(50),
            DictEntry::new("端").with_frequency(20),
        ];
        let db_path = create_test_db(tmp.path(), &[("はし", entries)]);

        let dict = FileDict::open(&db_path).expect("辞書のオープンに失敗");
        let result = dict.lookup("はし").expect("検索に失敗");

        assert_eq!(result.len(), 3);
        assert_eq!(result[0].word, "橋");
        assert_eq!(result[0].frequency, 80);
        assert_eq!(result[1].word, "箸");
        assert_eq!(result[2].word, "端");
    }
}
