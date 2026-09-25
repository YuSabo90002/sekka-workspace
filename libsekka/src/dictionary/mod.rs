//! 辞書アクセス層
//!
//! Dictionaryトレイトとファイル辞書・ユーザー辞書の実装を提供する。

pub mod dict_format;
pub mod immutable_dict;
pub mod user_dict;

use serde::{Deserialize, Serialize};
use std::fmt;
use std::path::{Path, PathBuf};

/// 辞書エントリ
///
/// 変換候補を表す構造体。読みに対応する変換結果・注釈・選択頻度を保持する。
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct DictEntry {
    /// 変換結果の文字列
    pub word: String,
    /// 注釈（任意）
    pub annotation: Option<String>,
    /// 選択頻度（ユーザー辞書のみで使用）
    pub frequency: u32,
}

impl DictEntry {
    /// 新しい辞書エントリを生成する
    pub fn new(word: impl Into<String>) -> Self {
        Self {
            word: word.into(),
            annotation: None,
            frequency: 0,
        }
    }

    /// 注釈を設定する
    pub fn with_annotation(mut self, annotation: impl Into<String>) -> Self {
        self.annotation = Some(annotation.into());
        self
    }

    /// 選択頻度を設定する
    pub fn with_frequency(mut self, frequency: u32) -> Self {
        self.frequency = frequency;
        self
    }
}

/// 辞書の動作モード
///
/// マスター辞書は読み取り専用、ユーザー辞書は読み書き可能。
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum DictionaryMode {
    /// 読み取り専用（マスター辞書用）
    ReadOnly,
    /// 読み書き可能（ユーザー辞書用）
    ReadWrite,
}

/// 辞書操作で発生しうるエラー
#[derive(Debug)]
pub enum DictError {
    /// 辞書ファイルが見つからない
    NotFound(PathBuf),
    /// 辞書データの読み書きに失敗した
    IoError(std::io::Error),
    /// sled データベース操作に失敗した
    BackendError(sled::Error),
    /// エントリのシリアライズ・デシリアライズに失敗した
    SerializationError(String),
    /// 読み取り専用辞書への書き込みを試みた
    ReadOnlyViolation,
    /// 辞書ファイルの内容が壊れている（マジック不一致・バージョン不一致・
    /// ヘッダCRC32不一致・テーブルがファイル長を超えている等、D-64③）
    CorruptFormat(String),
}

impl fmt::Display for DictError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            DictError::NotFound(path) => write!(f, "辞書が見つかりません: {}", path.display()),
            DictError::IoError(e) => write!(f, "入出力エラー: {}", e),
            DictError::BackendError(e) => write!(f, "データベースエラー: {}", e),
            DictError::SerializationError(msg) => write!(f, "直列化エラー: {}", msg),
            DictError::ReadOnlyViolation => write!(f, "読み取り専用辞書への書き込みはできません"),
            DictError::CorruptFormat(msg) => write!(f, "辞書ファイルが壊れています: {}", msg),
        }
    }
}

impl std::error::Error for DictError {
    fn source(&self) -> Option<&(dyn std::error::Error + 'static)> {
        match self {
            DictError::IoError(e) => Some(e),
            DictError::BackendError(e) => Some(e),
            _ => None,
        }
    }
}

impl From<std::io::Error> for DictError {
    fn from(e: std::io::Error) -> Self {
        DictError::IoError(e)
    }
}

impl From<sled::Error> for DictError {
    fn from(e: sled::Error) -> Self {
        DictError::BackendError(e)
    }
}

impl From<serde_json::Error> for DictError {
    fn from(e: serde_json::Error) -> Self {
        DictError::SerializationError(e.to_string())
    }
}

/// ローマ字索引バケットの1件
///
/// `reading` はかなキー、`roman` はその正準ヘボンローマ字。同じ `roman` を持つ
/// `RomanKey` が複数返りうる（D-75: 同音ローマ字の衝突は全部拾う。本家の
/// roman→かな 1対1ハッシュの欠落は移植しない）。
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct RomanKey {
    /// かなキー（辞書の読み）
    pub reading: String,
    /// `reading` の正準ヘボンローマ字
    pub roman: String,
}

/// 辞書トレイト
///
/// マスター辞書・ユーザー辞書に共通する検索インターフェースを定義する。
pub trait Dictionary {
    /// 読みによる完全一致検索を行う
    ///
    /// 指定された読みに対応する全ての変換候補を返す。
    fn lookup(&self, reading: &str) -> Result<Vec<DictEntry>, DictError>;

    /// 読みの前方一致検索を行う
    ///
    /// 指定されたプレフィクスで始まる全ての読みとその変換候補を返す。
    /// 曖昧検索やインクリメンタルサーチに使用する。
    fn prefix_search(&self, prefix: &str) -> Result<Vec<(String, Vec<DictEntry>)>, DictError>;

    /// 辞書ファイルのパスを返す
    fn path(&self) -> &Path;

    /// 辞書の動作モードを返す
    fn mode(&self) -> DictionaryMode;

    /// ユーザーが選択した候補の頻度を記録する（D-36）
    ///
    /// 既定実装は読み取り専用辞書向けに`DictError::ReadOnlyViolation`を返す。
    /// 書き込み可能な辞書（`UserDict`）だけがこれをオーバーライドする。
    /// `&self`なのは、sledの内部可変性を使って`Vec<Arc<dyn Dictionary>>`の
    /// 共有のまま呼べるようにするため。
    fn record_selection(&self, _reading: &str, _word: &str) -> Result<(), DictError> {
        Err(DictError::ReadOnlyViolation)
    }

    /// 辞書の保留中の変更をディスクへ確定させる（D-102）
    ///
    /// 既定実装は読み取り専用辞書向けに何もしない（`Ok(())`を返す）。
    /// 書き込み可能な辞書（`UserDict`）だけがこれをオーバーライドする。
    /// `record_selection`とは既定実装の方向が逆（`record_selection`は
    /// `Err(DictError::ReadOnlyViolation)`、`save`は`Ok(())`）である点に
    /// 注意すること。保存は「読み取り専用辞書にとっては単にすることが
    /// 無いだけ」なので拒否ではなく成功として扱う。
    fn save(&self) -> Result<(), DictError> {
        Ok(())
    }

    /// ローマ字プレフィックスでローマ字索引バケットを引く（D-59）
    ///
    /// 既定実装は空を返す。索引を持たない実装（テスト用モック、ローマ字索引を
    /// 持たないユーザー辞書）はあいまい検索から静かに外れる（意図した設計。
    /// 02.1-01-PLAN.md `<assumption_delta_decision>` 参照）。索引を持つ実装
    /// （`ImmutableFileDict`）はこのメソッドをオーバーライドすること。
    fn roman_bucket(&self, _roman_prefix: &str) -> Result<Vec<RomanKey>, DictError> {
        Ok(Vec::new())
    }

    /// 削除バリアント文字列`variant`を（内部でハッシュ化して）引き、その削除
    /// バリアントを持つ元のかなキー群を返す（SymSpell、D-91/92/94、03.1-01）。
    ///
    /// 既定実装は空を返す。索引を持たない実装（テスト用モック、SymSpell索引を
    /// 持たないユーザー辞書）はあいまい検索から静かに外れる（意図した設計。
    /// `roman_bucket`と同じ流儀）。索引を持つ実装（`ImmutableFileDict`）は
    /// このメソッドをオーバーライドすること。
    ///
    /// 引数は文字列（ハッシュではない）にする。ハッシュ化は`ImmutableFileDict`
    /// 内部の実装詳細に閉じ込め、トレイト境界には出さない。これにより
    /// ユーザー辞書側は素直に文字列キーの構造で実装できる。
    fn symspell_bucket(&self, _variant: &str) -> Result<Vec<String>, DictError> {
        Ok(Vec::new())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn エントリのシリアライズとデシリアライズ() {
        let entry = DictEntry {
            word: "漢字".to_string(),
            annotation: Some("常用漢字".to_string()),
            frequency: 42,
        };

        let json = serde_json::to_string(&entry).expect("シリアライズに失敗");
        let restored: DictEntry = serde_json::from_str(&json).expect("デシリアライズに失敗");

        assert_eq!(entry, restored);
    }

    #[test]
    fn 注釈なしエントリのシリアライズ() {
        let entry = DictEntry::new("試験");

        let json = serde_json::to_string(&entry).expect("シリアライズに失敗");
        let restored: DictEntry = serde_json::from_str(&json).expect("デシリアライズに失敗");

        assert_eq!(restored.word, "試験");
        assert_eq!(restored.annotation, None);
        assert_eq!(restored.frequency, 0);
    }

    #[test]
    fn ビルダーパターンでエントリを生成() {
        let entry = DictEntry::new("変換")
            .with_annotation("テスト用")
            .with_frequency(10);

        assert_eq!(entry.word, "変換");
        assert_eq!(entry.annotation, Some("テスト用".to_string()));
        assert_eq!(entry.frequency, 10);
    }

    #[test]
    fn 辞書モードの比較() {
        assert_eq!(DictionaryMode::ReadOnly, DictionaryMode::ReadOnly);
        assert_ne!(DictionaryMode::ReadOnly, DictionaryMode::ReadWrite);
    }

    #[test]
    fn エラー表示の確認() {
        let err = DictError::ReadOnlyViolation;
        let msg = format!("{}", err);
        assert!(msg.contains("読み取り専用"));
    }

    #[test]
    fn jsonからの復元() {
        let json = r#"{"word":"東京","annotation":"地名","frequency":100}"#;
        let entry: DictEntry = serde_json::from_str(json).expect("デシリアライズに失敗");

        assert_eq!(entry.word, "東京");
        assert_eq!(entry.annotation, Some("地名".to_string()));
        assert_eq!(entry.frequency, 100);
    }
}
