//! ユーザー辞書（読み書き可能）の実装
//!
//! sledをバックエンドとしたユーザー辞書。選択頻度の記録・更新に対応する。

use std::path::{Path, PathBuf};

use crate::dictionary::{DictEntry, DictError, Dictionary, DictionaryMode};

/// ユーザー辞書
///
/// sledデータベースを使用した読み書き可能な辞書。
/// キーはUTF-8の読み文字列、値はJSON直列化された`Vec<DictEntry>`。
/// 変換候補の選択頻度を記録し、頻度の高い候補を優先的に返す。
pub struct UserDict {
    /// 辞書ファイルのパス
    path: PathBuf,
    /// sledデータベースインスタンス
    db: sled::Db,
}

impl UserDict {
    /// 指定されたパスでユーザー辞書を開く
    ///
    /// パスが存在しない場合は新規作成される。
    pub fn open(path: impl AsRef<Path>) -> Result<Self, DictError> {
        let path = path.as_ref().to_path_buf();
        let db = sled::open(&path)?;
        Ok(Self { path, db })
    }

    /// sledデータベースをディスクにフラッシュする
    pub fn save(&self) -> Result<(), DictError> {
        self.db.flush()?;
        Ok(())
    }

    /// 読みに対応するエントリ一覧をデータベースから読み込む
    ///
    /// キーが存在しない場合は空のベクタを返す。
    fn load_entries(&self, reading: &str) -> Result<Vec<DictEntry>, DictError> {
        match self.db.get(reading.as_bytes())? {
            Some(data) => {
                let entries: Vec<DictEntry> = serde_json::from_slice(&data)?;
                Ok(entries)
            }
            None => Ok(Vec::new()),
        }
    }

    /// エントリ一覧をデータベースに書き込む
    fn store_entries(&self, reading: &str, entries: &[DictEntry]) -> Result<(), DictError> {
        let json = serde_json::to_vec(entries)?;
        self.db.insert(reading.as_bytes(), json)?;
        Ok(())
    }
}

impl Dictionary for UserDict {
    /// 読みによる完全一致検索を行う
    ///
    /// 結果は選択頻度の降順でソートされる。
    fn lookup(&self, reading: &str) -> Result<Vec<DictEntry>, DictError> {
        let mut entries = self.load_entries(reading)?;
        // 頻度の降順でソート
        entries.sort_by_key(|e| std::cmp::Reverse(e.frequency));
        Ok(entries)
    }

    /// 読みの前方一致検索を行う
    ///
    /// 指定されたプレフィクスで始まる全ての読みとその変換候補を返す。
    /// 各読みの候補は頻度の降順でソートされる。
    fn prefix_search(&self, prefix: &str) -> Result<Vec<(String, Vec<DictEntry>)>, DictError> {
        let mut results = Vec::new();

        for item in self.db.scan_prefix(prefix.as_bytes()) {
            let (key, value) = item?;
            let reading = String::from_utf8(key.to_vec()).map_err(|e| {
                DictError::SerializationError(format!("キーのUTF-8デコードに失敗: {}", e))
            })?;
            let mut entries: Vec<DictEntry> = serde_json::from_slice(&value)?;
            // 頻度の降順でソート
            entries.sort_by_key(|e| std::cmp::Reverse(e.frequency));
            results.push((reading, entries));
        }

        Ok(results)
    }

    /// 辞書ファイルのパスを返す
    fn path(&self) -> &Path {
        &self.path
    }

    /// 辞書の動作モード（読み書き可能）を返す
    fn mode(&self) -> DictionaryMode {
        DictionaryMode::ReadWrite
    }

    /// ユーザーが選択した変換候補の頻度を記録する（D-36）
    ///
    /// 指定された読みに対する変換候補の選択頻度をインクリメントする。
    /// 該当エントリが存在しない場合は頻度1で新規作成する（D-40: 疎な
    /// オーバーレイのまま維持する）。
    fn record_selection(&self, reading: &str, word: &str) -> Result<(), DictError> {
        let mut entries = self.load_entries(reading)?;

        // 既存エントリを検索し、見つかれば頻度をインクリメント
        let mut found = false;
        for entry in entries.iter_mut() {
            if entry.word == word {
                entry.frequency += 1;
                found = true;
                break;
            }
        }

        // 見つからなければ新規エントリを追加
        if !found {
            entries.push(DictEntry::new(word).with_frequency(1));
        }

        self.store_entries(reading, &entries)?;
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// テスト用の一時ディレクトリにユーザー辞書を作成するヘルパー
    fn テスト用辞書を作成() -> (UserDict, tempfile::TempDir) {
        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let dict_path = tmp.path().join("test_user_dict");
        let dict = UserDict::open(&dict_path).expect("ユーザー辞書のオープンに失敗");
        (dict, tmp)
    }

    #[test]
    fn 選択を記録すると頻度が増加する() {
        let (dict, _tmp) = テスト用辞書を作成();

        // 初回の選択を記録
        dict.record_selection("かんじ", "漢字")
            .expect("選択の記録に失敗");

        let entries = dict.lookup("かんじ").expect("検索に失敗");
        assert_eq!(entries.len(), 1);
        assert_eq!(entries[0].word, "漢字");
        assert_eq!(entries[0].frequency, 1);

        // 2回目の選択を記録
        dict.record_selection("かんじ", "漢字")
            .expect("選択の記録に失敗");

        let entries = dict.lookup("かんじ").expect("検索に失敗");
        assert_eq!(entries.len(), 1);
        assert_eq!(entries[0].word, "漢字");
        assert_eq!(entries[0].frequency, 2);
    }

    #[test]
    fn 検索結果は頻度の降順でソートされる() {
        let (dict, _tmp) = テスト用辞書を作成();

        // 「かんじ」に対して複数の候補を異なる頻度で記録
        // 「感じ」を3回選択
        for _ in 0..3 {
            dict.record_selection("かんじ", "感じ")
                .expect("選択の記録に失敗");
        }
        // 「漢字」を5回選択
        for _ in 0..5 {
            dict.record_selection("かんじ", "漢字")
                .expect("選択の記録に失敗");
        }
        // 「幹事」を1回選択
        dict.record_selection("かんじ", "幹事")
            .expect("選択の記録に失敗");

        let entries = dict.lookup("かんじ").expect("検索に失敗");
        assert_eq!(entries.len(), 3);
        // 頻度の降順: 漢字(5) > 感じ(3) > 幹事(1)
        assert_eq!(entries[0].word, "漢字");
        assert_eq!(entries[0].frequency, 5);
        assert_eq!(entries[1].word, "感じ");
        assert_eq!(entries[1].frequency, 3);
        assert_eq!(entries[2].word, "幹事");
        assert_eq!(entries[2].frequency, 1);
    }

    #[test]
    fn 同一単語の複数回記録で頻度が蓄積する() {
        let (dict, _tmp) = テスト用辞書を作成();

        // 同じ読み・単語を10回記録
        for _ in 0..10 {
            dict.record_selection("とうきょう", "東京")
                .expect("選択の記録に失敗");
        }

        let entries = dict.lookup("とうきょう").expect("検索に失敗");
        assert_eq!(entries.len(), 1);
        assert_eq!(entries[0].word, "東京");
        assert_eq!(entries[0].frequency, 10);
    }

    #[test]
    fn 存在しない読みの検索は空を返す() {
        let (dict, _tmp) = テスト用辞書を作成();

        let entries = dict.lookup("そんざいしない").expect("検索に失敗");
        assert!(entries.is_empty());
    }

    #[test]
    fn 前方一致検索で複数の読みを取得できる() {
        let (dict, _tmp) = テスト用辞書を作成();

        dict.record_selection("かん", "缶")
            .expect("選択の記録に失敗");
        dict.record_selection("かんじ", "漢字")
            .expect("選択の記録に失敗");
        dict.record_selection("かんたん", "簡単")
            .expect("選択の記録に失敗");
        dict.record_selection("きかん", "期間")
            .expect("選択の記録に失敗");

        let results = dict.prefix_search("かん").expect("前方一致検索に失敗");

        // 「かん」で始まる読みのみが返る（「きかん」は含まれない）
        let readings: Vec<&str> = results.iter().map(|(r, _)| r.as_str()).collect();
        assert!(readings.contains(&"かん"));
        assert!(readings.contains(&"かんじ"));
        assert!(readings.contains(&"かんたん"));
        assert!(!readings.contains(&"きかん"));
        assert_eq!(results.len(), 3);
    }

    #[test]
    fn 辞書モードは読み書き可能() {
        let (dict, _tmp) = テスト用辞書を作成();
        assert_eq!(dict.mode(), DictionaryMode::ReadWrite);
    }

    #[test]
    fn フラッシュが正常に完了する() {
        let (dict, _tmp) = テスト用辞書を作成();

        dict.record_selection("てすと", "テスト")
            .expect("選択の記録に失敗");
        dict.save().expect("フラッシュに失敗");
    }
}
