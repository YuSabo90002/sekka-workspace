//! ユーザー辞書（読み書き可能）の実装
//!
//! sledをバックエンドとしたユーザー辞書。選択頻度の記録・更新に対応する。

use std::path::{Path, PathBuf};
use std::sync::RwLock;

use crate::dictionary::{DictEntry, DictError, Dictionary, DictionaryMode, RomanKey};
use crate::roman_index::MemoryRomanIndex;
use crate::symspell::MemorySymSpellIndex;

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
    /// ローマ字メモリ索引（D-73）。`Dictionary`のメソッドが`&self`なので
    /// 内部可変性が要る（sledの内部可変性と同じ理由）。
    roman_index: RwLock<MemoryRomanIndex>,
    /// SymSpell（削除バリアント）メモリ索引（D-95）。`roman_index`と同じ
    /// 理由で内部可変性が要る。
    symspell_index: RwLock<MemorySymSpellIndex>,
}

impl UserDict {
    /// 指定されたパスでユーザー辞書を開く
    ///
    /// パスが存在しない場合は新規作成される。`db.iter()`の全キーをUTF-8として
    /// 読み、`MemoryRomanIndex::insert`する。UTF-8でないキー（または読み取り
    /// エラー）は黙って飛ばす（壊れたユーザー辞書で`open`全体を失敗させない）。
    ///
    /// ユーザー辞書は千のオーダーなので起動時の一括構築で足りる。本家が2000
    /// キーずつタイマー分割しているのはEmacsをブロックしないためで、我々は
    /// SC-006（起動を遅らせない）に抵触しない見込み（02.1-CONTEXT.md
    /// Claude's Discretion）。
    pub fn open(path: impl AsRef<Path>) -> Result<Self, DictError> {
        let path = path.as_ref().to_path_buf();
        let db = sled::open(&path)?;

        let mut roman_index = MemoryRomanIndex::new();
        let mut symspell_index = MemorySymSpellIndex::new();
        for item in db.iter().flatten() {
            let (key, _) = item;
            if let Ok(reading) = std::str::from_utf8(&key) {
                roman_index.insert(reading);
                symspell_index.insert(reading);
            }
        }

        Ok(Self {
            path,
            db,
            roman_index: RwLock::new(roman_index),
            symspell_index: RwLock::new(symspell_index),
        })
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

    /// ユーザーが選択した変換候補の頻度を記録する（D-36、D-103）
    ///
    /// 指定された読みに対する変換候補の選択頻度をインクリメントする。
    /// 該当エントリが存在しない場合は頻度1で新規作成する（D-40: 疎な
    /// オーバーレイのまま維持する）。
    ///
    /// read-modify-writeを`sled::Tree::fetch_and_update`によるCAS（比較して
    /// 交換）の1回の呼び出しに閉じ込めることで、複数スレッドが同時に
    /// 同じ読みへ記録しても加算を取りこぼさない（`record-selection-lost-update`、
    /// `01.2-REVIEW` WR-02 / `01.4-REVIEW` WR-02。8スレッド×100回で頻度が
    /// ちょうど800になる回帰テストで固定している）。
    ///
    /// デシリアライズ・シリアライズのどちらが失敗しても、クロージャは
    /// **変更前のバイト列をそのまま`Some`で返す**（実質的なno-op更新）。
    /// `fetch_and_update`のクロージャが`None`を返すとそのキーが削除される
    /// ため（sled 0.34.7 `tree.rs:715-738`が内部で呼ぶ
    /// `compare_and_swap(key, tmp, next)`の`next: None`は削除としてCASされる）、
    /// ここを`None`にするとユーザーの学習データそのものが消える。エラーは
    /// クロージャの外の`serialize_error`へキャプチャし、`fetch_and_update`が
    /// 戻ったあとに伝播する。`fetch_and_update`はCAS競合の度にクロージャを
    /// 再実行するため、`serialize_error`はクロージャの**先頭で毎回`None`に
    /// リセットする**（04-REVIEW.md WR-01）。リセットしないと、負けた
    /// 呼び出しで立てたエラーが、その後CASに成功した呼び出しの結果として
    /// 誤って返ってしまう（データは失われないが、成功したはずの呼び出しが
    /// `Err`として報告される偽陰性）。
    fn record_selection(&self, reading: &str, word: &str) -> Result<(), DictError> {
        let mut serialize_error: Option<DictError> = None;

        self.db
            .fetch_and_update(reading.as_bytes(), |old: Option<&[u8]>| {
                // CASリトライ毎に必ずリセットする（04-REVIEW.md WR-01）。
                // `fetch_and_update`はCAS競合の度にこのクロージャを再実行するが、
                // `serialize_error`はクロージャの外で宣言された1つの変数なので、
                // ここでリセットしないと前回（負けた）呼び出しで立てたエラーが
                // 今回（勝った）呼び出しの結果に化けて残ってしまう。呼び出し毎に
                // Noneへ戻すことで、最終的に反映される値は常に直近の呼び出し
                // （＝実際にCASが成功した呼び出し）の結果だけになる。
                serialize_error = None;
                let mut entries: Vec<DictEntry> = match old {
                    Some(bytes) => match serde_json::from_slice(bytes) {
                        Ok(v) => v,
                        Err(e) => {
                            // デシリアライズ失敗: 元のバイト列を変更せずそのまま
                            // 返す（Noneを返すとキーが削除される）
                            serialize_error = Some(DictError::SerializationError(e.to_string()));
                            return old.map(|b| b.to_vec());
                        }
                    },
                    None => Vec::new(),
                };

                let mut found = false;
                for entry in entries.iter_mut() {
                    if entry.word == word {
                        entry.frequency += 1;
                        found = true;
                        break;
                    }
                }
                if !found {
                    entries.push(DictEntry::new(word).with_frequency(1));
                }

                match serde_json::to_vec(&entries) {
                    Ok(json) => Some(json),
                    Err(e) => {
                        serialize_error = Some(DictError::SerializationError(e.to_string()));
                        old.map(|b| b.to_vec())
                    }
                }
            })
            .map_err(DictError::BackendError)?;

        if let Some(e) = serialize_error {
            return Err(e);
        }

        // D-73/D-95のフック（Pitfall 2: CASの外、成功確定後に1回だけ）。
        // どちらの`insert`も内部で重複排除しているため冪等であり、CASの
        // リトライ回数と無関係な1回きりの事後処理であるという設計意図を
        // コードの位置で表現する。D-73のローマ字索引とD-95のSymSpell索引
        // どちらのフックも落とさないこと（コード側の警告どおり）。
        // D-73/D-95の効果は現時点でゼロ（`learn_pair`は`candidate.rs`の
        // `build_candidates`でしか`Some`にならず、libsekkaに単語登録機能が
        // 無いため、ユーザー辞書のキーは必ずマスター辞書にも存在する。
        // 将来の単語登録機能の土台として本家と同じ構造を置いている）。
        if let Ok(mut idx) = self.roman_index.write() {
            idx.insert(reading);
        }
        if let Ok(mut idx) = self.symspell_index.write() {
            idx.insert(reading);
        }

        Ok(())
    }

    /// トレイト経由の保存要求を`UserDict::save()`（`self.db.flush()`）へ委譲する（D-102）
    ///
    /// インヘレントメソッド`UserDict::save`と同名のため、完全修飾で呼び出す
    /// （`self.save()`と書くと無限再帰する）。
    fn save(&self) -> Result<(), DictError> {
        UserDict::save(self)
    }

    /// ローマ字プレフィックスでローマ字索引バケットを引く（D-59/D-73）
    ///
    /// ロック取得に失敗した場合（poison）は空ベクタを返し、変換経路を
    /// 止めない（T-02.1-09のmitigation）。
    fn roman_bucket(&self, roman_prefix: &str) -> Result<Vec<RomanKey>, DictError> {
        match self.roman_index.read() {
            Ok(index) => Ok(index.bucket(roman_prefix)),
            Err(_) => Ok(Vec::new()),
        }
    }

    /// 削除バリアント`variant`でSymSpellメモリ索引バケットを引く（D-95）
    ///
    /// ロック取得に失敗した場合（poison）は空ベクタを返し、変換経路を
    /// 止めない（`roman_bucket`と同じ、T-02.1-09のmitigation踏襲）。
    /// ユーザー辞書のキー（ユーザーが実際に打った語の履歴）の内容は、
    /// この経路でも標準出力・ログ・エラーメッセージへ一切出さない。
    fn symspell_bucket(&self, variant: &str) -> Result<Vec<String>, DictError> {
        match self.symspell_index.read() {
            Ok(index) => Ok(index.bucket(variant)),
            Err(_) => Ok(Vec::new()),
        }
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

    // === D-73: ローマ字メモリ索引 ===

    /// RED target: `roman_bucket`はまだスタブ（常に空）なので、
    /// `record_selection`で書いたキーがopen直後の索引に見つからず失敗する。
    #[test]
    fn 既存キーを持つ辞書をopenすると索引に載っている() {
        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let dict_path = tmp.path().join("test_user_dict");

        {
            let dict = UserDict::open(&dict_path).expect("ユーザー辞書のオープンに失敗");
            dict.record_selection("にほんご", "日本語")
                .expect("選択の記録に失敗");
            dict.save().expect("フラッシュに失敗");
        }

        // 開き直して索引がopen時に再構築されることを確認する
        let reopened = UserDict::open(&dict_path).expect("ユーザー辞書の再オープンに失敗");
        let bucket = reopened.roman_bucket("ni").expect("roman_bucketに失敗");
        assert!(
            bucket.iter().any(|rk| rk.reading == "にほんご"),
            "openし直した直後、にほんごがroman_bucketに含まれるはず: {:?}",
            bucket
        );
    }

    #[test]
    fn record_selectionで新規読みが索引へ増分追加される() {
        let (dict, _tmp) = テスト用辞書を作成();

        dict.record_selection("あたらしいよみ", "新語")
            .expect("選択の記録に失敗");

        let bucket = dict.roman_bucket("ata").expect("roman_bucketに失敗");
        assert!(
            bucket.iter().any(|rk| rk.reading == "あたらしいよみ"),
            "record_selection直後、あたらしいよみがroman_bucketに含まれるはず: {:?}",
            bucket
        );
    }

    #[test]
    fn 同じ読みを2回record_selectionしても索引に重複が増えない() {
        let (dict, _tmp) = テスト用辞書を作成();

        dict.record_selection("かんじ", "漢字")
            .expect("選択の記録に失敗");
        dict.record_selection("かんじ", "幹事")
            .expect("選択の記録に失敗");

        let bucket = dict.roman_bucket("ka").expect("roman_bucketに失敗");
        let count = bucket.iter().filter(|rk| rk.reading == "かんじ").count();
        assert_eq!(count, 1, "かんじの重複が増えないはず: {:?}", bucket);
    }

    // === D-95: SymSpellメモリ索引 ===

    #[test]
    fn openで既存キーがsymspell索引に一括構築される() {
        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let dict_path = tmp.path().join("test_user_dict");

        {
            let dict = UserDict::open(&dict_path).expect("ユーザー辞書のオープンに失敗");
            dict.record_selection("にほんご", "日本語")
                .expect("選択の記録に失敗");
            dict.save().expect("フラッシュに失敗");
        }

        // 開き直してSymSpell索引がopen時に再構築されることを確認する
        let reopened = UserDict::open(&dict_path).expect("ユーザー辞書の再オープンに失敗");
        let bucket = reopened
            .symspell_bucket("にほご")
            .expect("symspell_bucketに失敗");
        assert!(
            bucket.contains(&"にほんご".to_string()),
            "openし直した直後、にほんごがsymspell_bucketに含まれるはず: {:?}",
            bucket
        );
    }

    #[test]
    fn record_selectionで新規読みがsymspell索引へ増分追加される() {
        let (dict, _tmp) = テスト用辞書を作成();

        dict.record_selection("あたらしいよみ", "新語")
            .expect("選択の記録に失敗");

        // "あたらしいよみ"から1文字削除した"あたらしよみ"（"い"を削除）で引ける
        let bucket = dict
            .symspell_bucket("あたらしよみ")
            .expect("symspell_bucketに失敗");
        assert!(
            bucket.contains(&"あたらしいよみ".to_string()),
            "record_selection直後、あたらしいよみがsymspell_bucketに含まれるはず: {:?}",
            bucket
        );
    }

    #[test]
    fn 送りあり慣習キーもsymspell索引に入る() {
        // D-94: MemoryRomanIndexでは末尾ASCII英字（送りあり慣習キー）が
        // 除外されるが、MemorySymSpellIndexには除外規則が無い（非対称）。
        let (dict, _tmp) = テスト用辞書を作成();

        dict.record_selection("かんj", "感")
            .expect("選択の記録に失敗");

        // ローマ字索引には入らない（既存の除外規則）
        let roman_bucket = dict.roman_bucket("ka").expect("roman_bucketに失敗");
        assert!(
            !roman_bucket.iter().any(|rk| rk.reading == "かんj"),
            "送りあり慣習キーはローマ字索引には入らないはず: {:?}",
            roman_bucket
        );

        // SymSpell索引には入る（"かんj"から"j"を削除した"かん"で引ける）
        let symspell_bucket = dict.symspell_bucket("かん").expect("symspell_bucketに失敗");
        assert!(
            symspell_bucket.contains(&"かんj".to_string()),
            "送りあり慣習キーはSymSpell索引に入るはず: {:?}",
            symspell_bucket
        );
    }

    // === D-102: Dictionary::save() の UserDict override ===

    #[test]
    fn UserDictのトレイト経由のsaveがOkを返す() {
        let (dict, _tmp) = テスト用辞書を作成();
        let dict_ref: &dyn Dictionary = &dict;
        assert!(dict_ref.save().is_ok());
    }

    #[test]
    fn save_dictionaries相当を2回呼んでも辞書の中身が変わらない() {
        let (dict, _tmp) = テスト用辞書を作成();

        dict.record_selection("かんじ", "漢字")
            .expect("選択の記録に失敗");

        let before = dict.prefix_search("").expect("前方一致検索に失敗");

        let dict_ref: &dyn Dictionary = &dict;
        dict_ref.save().expect("1回目のsaveに失敗");
        dict_ref.save().expect("2回目のsaveに失敗");

        let after = dict.prefix_search("").expect("前方一致検索に失敗");
        assert_eq!(before, after, "saveを2回呼んでも中身が変わらないはず");
    }

    // === D-103: record_selectionのCAS原子化 ===

    #[test]
    fn record_selectionを2回呼ぶと頻度が2になる() {
        let (dict, _tmp) = テスト用辞書を作成();

        dict.record_selection("かんじ", "漢字")
            .expect("1回目の記録に失敗");
        dict.record_selection("かんじ", "漢字")
            .expect("2回目の記録に失敗");

        let entries = dict.lookup("かんじ").expect("検索に失敗");
        assert_eq!(entries.len(), 1);
        assert_eq!(entries[0].frequency, 2);
    }

    #[test]
    fn record_selectionは同じ読みの別の語を足しても既存の頻度を保つ() {
        let (dict, _tmp) = テスト用辞書を作成();

        dict.record_selection("かんじ", "漢字")
            .expect("1回目の記録に失敗");
        dict.record_selection("かんじ", "漢字")
            .expect("2回目の記録に失敗");
        dict.record_selection("かんじ", "幹事")
            .expect("別の語の記録に失敗");

        let entries = dict.lookup("かんじ").expect("検索に失敗");
        assert_eq!(entries.len(), 2, "エントリが1件増えるはず: {:?}", entries);
        let kanji = entries
            .iter()
            .find(|e| e.word == "漢字")
            .expect("漢字が見つからない");
        assert_eq!(kanji.frequency, 2, "既存の頻度が保たれるはず");
        let kanji_role = entries
            .iter()
            .find(|e| e.word == "幹事")
            .expect("幹事が見つからない");
        assert_eq!(kanji_role.frequency, 1);
    }

    #[test]
    fn record_selectionは8スレッド各100回で頻度がちょうど800になる() {
        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let dict_path = tmp.path().join("test_user_dict");
        let dict =
            std::sync::Arc::new(UserDict::open(&dict_path).expect("ユーザー辞書のオープンに失敗"));

        let mut handles = Vec::new();
        for _ in 0..8 {
            let dict = std::sync::Arc::clone(&dict);
            handles.push(std::thread::spawn(move || {
                for _ in 0..100 {
                    dict.record_selection("かんじ", "漢字")
                        .expect("選択の記録に失敗");
                }
            }));
        }
        for handle in handles {
            handle.join().expect("スレッドのjoinに失敗");
        }

        let entries = dict.lookup("かんじ").expect("検索に失敗");
        assert_eq!(entries.len(), 1);
        assert_eq!(
            entries[0].frequency, 800,
            "8スレッド×100回で頻度がちょうど800になるはず（lost updateが無いこと）"
        );
    }

    #[test]
    fn record_selectionは壊れた値のキーを削除せずエラーを返す() {
        let (dict, _tmp) = テスト用辞書を作成();

        dict.db
            .insert("かんじ".as_bytes(), b"not json".to_vec())
            .expect("直接書き込みに失敗");

        let result = dict.record_selection("かんじ", "漢字");
        assert!(result.is_err(), "壊れた値に対してはErrを返すはず");

        let raw = dict
            .db
            .get("かんじ".as_bytes())
            .expect("dbアクセスに失敗")
            .expect("キーが削除されている");
        assert_eq!(
            raw.as_ref(),
            b"not json",
            "壊れた値のキーは削除されず元のバイト列が残るはず"
        );
    }
}
