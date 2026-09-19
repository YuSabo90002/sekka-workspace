//! 入力コンテキストの状態管理
//!
//! SekkaContextはローマ字入力の受け取りから変換候補の生成・選択・確定まで、
//! 入力メソッドの全状態遷移を管理する状態機械である。

use crate::candidate::{
    build_candidates, hiragana_candidate, katakana_candidate, sort_candidates, Candidate,
};
use crate::conversion::{analyze_input, split_okuri, ConversionMode};
use std::sync::Arc;

use crate::dictionary::Dictionary;
use crate::fuzzy::{fuzzy_search, FuzzySearchConfig};
use crate::romaji::RomajiConverter;

/// 変換状態 — 入力コンテキストの現在の状態を表す列挙型
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ConversionState {
    /// 入力中 — ローマ字バッファにキー入力を蓄積している状態
    Input,
    /// 変換中 — 変換処理を実行中の一時的な状態
    Converting,
    /// 候補選択中 — 変換候補リストから選択する状態
    Selecting,
}

/// 日本語入力コンテキスト
///
/// ローマ字入力の受け取り、かな変換、辞書検索、候補選択、確定出力を
/// 一元管理する状態機械。fcitx5等の入力フレームワークから利用する。
pub struct SekkaContext {
    /// 未変換のローマ字入力バッファ
    romaji_buffer: String,
    /// プリエディット表示用文字列
    preedit: String,
    /// 現在の変換状態
    state: ConversionState,
    /// 現在の変換候補リスト
    candidates: Vec<Candidate>,
    /// 選択中の候補インデックス（-1=未選択）
    candidate_index: i32,
    /// 参照する辞書リスト
    dictionaries: Vec<Arc<dyn Dictionary>>,
    /// 確定済みの出力テキスト（poll_outputで取り出す）
    committed_output: Option<String>,
}

impl Default for SekkaContext {
    fn default() -> Self {
        Self::new()
    }
}

impl SekkaContext {
    /// 新しい入力コンテキストを生成する
    pub fn new() -> Self {
        SekkaContext {
            romaji_buffer: String::new(),
            preedit: String::new(),
            state: ConversionState::Input,
            candidates: Vec::new(),
            candidate_index: -1,
            dictionaries: Vec::new(),
            committed_output: None,
        }
    }

    /// キー入力を処理する
    ///
    /// 通常の文字入力はローマ字バッファに追加し、プリエディットを更新する。
    /// `is_ctrl_j`がtrueの場合は変換パイプラインを起動する。
    ///
    /// # 戻り値
    /// 入力を消費した場合はtrue、処理しなかった場合はfalse
    pub fn process_key(&mut self, ch: char, is_ctrl_j: bool) -> bool {
        if is_ctrl_j {
            return self.trigger_conversion();
        }

        // Input状態でのみ文字入力を受け付ける
        if self.state != ConversionState::Input {
            return false;
        }

        // ローマ字バッファに追加
        self.romaji_buffer.push(ch);
        // プリエディットをローマ字バッファの内容で更新
        self.preedit = self.romaji_buffer.clone();
        true
    }

    /// プリエディット文字列の参照を返す
    pub fn get_preedit(&self) -> &str {
        &self.preedit
    }

    /// 現在の変換候補リストの参照を返す
    pub fn get_candidates(&self) -> &[Candidate] {
        &self.candidates
    }

    /// 選択中の候補インデックスを返す（-1=未選択）
    pub fn get_candidate_index(&self) -> i32 {
        self.candidate_index
    }

    /// 確定済みの出力テキストを取り出す
    ///
    /// 出力がある場合はSome(String)を返し、内部バッファをクリアする。
    /// 出力がない場合はNoneを返す。
    pub fn poll_output(&mut self) -> Option<String> {
        self.committed_output.take()
    }

    /// 入力コンテキストを初期状態にリセットする
    pub fn reset(&mut self) {
        self.romaji_buffer.clear();
        self.preedit.clear();
        self.state = ConversionState::Input;
        self.candidates.clear();
        self.candidate_index = -1;
        self.committed_output = None;
    }

    /// 現在の変換状態を返す
    pub fn state(&self) -> ConversionState {
        self.state
    }

    /// 辞書を追加する
    ///
    /// 辞書は複数のコンテキストで共有できる。
    pub fn add_dictionary(&mut self, dict: Arc<dyn Dictionary>) {
        self.dictionaries.push(dict);
    }

    /// 辞書リストを置き換える
    pub fn set_dictionaries(&mut self, dicts: Vec<Arc<dyn Dictionary>>) {
        self.dictionaries = dicts;
    }

    /// 次の候補を選択する（Space/n）
    pub fn next_candidate(&mut self) {
        if self.state != ConversionState::Selecting || self.candidates.is_empty() {
            return;
        }
        let max_index = self.candidates.len() as i32 - 1;
        if self.candidate_index < max_index {
            self.candidate_index += 1;
        } else {
            // 末尾を超えたら先頭に戻る
            self.candidate_index = 0;
        }
        self.update_preedit_from_candidate();
    }

    /// 前の候補を選択する（x/p）
    pub fn prev_candidate(&mut self) {
        if self.state != ConversionState::Selecting || self.candidates.is_empty() {
            return;
        }
        if self.candidate_index > 0 {
            self.candidate_index -= 1;
        } else {
            // 先頭を超えたら末尾に移動
            self.candidate_index = self.candidates.len() as i32 - 1;
        }
        self.update_preedit_from_candidate();
    }

    /// 現在の候補を確定する（Enter）
    pub fn confirm(&mut self) {
        if self.state != ConversionState::Selecting {
            return;
        }

        let output = if self.candidate_index >= 0
            && (self.candidate_index as usize) < self.candidates.len()
        {
            self.candidates[self.candidate_index as usize]
                .display
                .clone()
        } else if !self.candidates.is_empty() {
            // 未選択の場合は先頭候補を確定
            self.candidates[0].display.clone()
        } else {
            String::new()
        };

        self.committed_output = Some(output);
        self.romaji_buffer.clear();
        self.preedit.clear();
        self.state = ConversionState::Input;
        self.candidates.clear();
        self.candidate_index = -1;
    }

    /// 変換をキャンセルしてInput状態に戻す（Esc）
    pub fn cancel(&mut self) {
        if self.state != ConversionState::Selecting {
            return;
        }

        // ローマ字バッファは保持し、プリエディットを復元
        self.preedit = self.romaji_buffer.clone();
        self.state = ConversionState::Input;
        self.candidates.clear();
        self.candidate_index = -1;
    }

    /// 変換パイプラインを起動する（Ctrl-J）
    ///
    /// ローマ字バッファの内容を解析し、変換モードに応じた処理を行い、
    /// 候補リストを構築してSelecting状態に遷移する。
    fn trigger_conversion(&mut self) -> bool {
        if self.romaji_buffer.is_empty() {
            return false;
        }

        // 状態をConvertingに遷移
        self.state = ConversionState::Converting;

        // 入力解析: 大文字パターンから変換モードを決定
        let request = analyze_input(&self.romaji_buffer);

        match request.mode {
            ConversionMode::HiraganaOnly => {
                self.convert_hiragana_only(&request.kana_reading);
            }
            ConversionMode::KanjiConvert
            | ConversionMode::KanjiWithOkuri
            | ConversionMode::OkuriMarker => {
                self.convert_kanji(&self.romaji_buffer.clone(), request.okuri_position);
            }
        }

        // Selecting状態に遷移
        self.state = ConversionState::Selecting;
        if !self.candidates.is_empty() {
            self.candidate_index = 0;
            self.update_preedit_from_candidate();
        }

        true
    }

    /// ひらがなのみモードの変換処理
    ///
    /// ローマ字をかなに変換し、単一のひらがな候補として設定する。
    fn convert_hiragana_only(&mut self, romaji_input: &str) {
        let kana = self.romaji_to_kana(romaji_input);
        self.candidates = vec![hiragana_candidate(&kana)];
    }

    /// 漢字変換モードの変換処理
    ///
    /// 語幹と送り仮名を分離し、辞書検索・あいまい検索を行い、
    /// 候補リストを構築する。
    fn convert_kanji(&mut self, raw_input: &str, okuri_position: Option<usize>) {
        // 語幹と送り仮名を分離
        let (stem_romaji, okuri_romaji) = split_okuri(raw_input, okuri_position);

        // ローマ字をかなに変換
        let stem_kana = self.romaji_to_kana(&stem_romaji);
        let okuri_kana = if okuri_romaji.is_empty() {
            String::new()
        } else {
            self.romaji_to_kana(&okuri_romaji)
        };

        let mut all_candidates: Vec<Candidate> = Vec::new();

        // 辞書検索（完全一致）
        for dict in &self.dictionaries {
            if let Ok(entries) = dict.lookup(&stem_kana) {
                if !entries.is_empty() {
                    let mut candidates = build_candidates(&stem_kana, &entries, 1.0);
                    // 送り仮名がある場合は表示文字列に付加
                    if !okuri_kana.is_empty() {
                        for c in &mut candidates {
                            c.display = format!("{}{}", c.display, okuri_kana);
                        }
                    }
                    all_candidates.extend(candidates);
                }
            }
        }

        // あいまい検索: 辞書キーを前方一致で取得し、Jaro-Winkler類似度で検索
        let mut dict_keys: Vec<String> = Vec::new();
        for dict in &self.dictionaries {
            // 語幹読みの先頭1文字をプレフィクスとして使用
            let prefix = stem_kana
                .chars()
                .next()
                .map(|c| c.to_string())
                .unwrap_or_default();
            if let Ok(results) = dict.prefix_search(&prefix) {
                for (key, _) in &results {
                    if !dict_keys.contains(key) {
                        dict_keys.push(key.clone());
                    }
                }
            }
        }

        let config = FuzzySearchConfig::default();
        let fuzzy_matches = fuzzy_search(&stem_kana, &dict_keys, &config);

        for fm in &fuzzy_matches {
            // 完全一致はすでに処理済みなのでスキップ
            if fm.key == stem_kana {
                continue;
            }
            for dict in &self.dictionaries {
                if let Ok(entries) = dict.lookup(&fm.key) {
                    if !entries.is_empty() {
                        let mut candidates = build_candidates(&fm.key, &entries, fm.score);
                        if !okuri_kana.is_empty() {
                            for c in &mut candidates {
                                c.display = format!("{}{}", c.display, okuri_kana);
                            }
                        }
                        all_candidates.extend(candidates);
                    }
                }
            }
        }

        // ひらがな・カタカナフォールバック候補を追加
        let full_kana = if okuri_kana.is_empty() {
            stem_kana.clone()
        } else {
            format!("{}{}", stem_kana, okuri_kana)
        };
        all_candidates.push(hiragana_candidate(&full_kana));
        all_candidates.push(katakana_candidate(&full_kana));

        // 候補をソート
        sort_candidates(&mut all_candidates);

        self.candidates = all_candidates;
    }

    /// ローマ字文字列をかなに変換するヘルパー
    fn romaji_to_kana(&self, romaji: &str) -> String {
        let mut converter = RomajiConverter::new();
        let mut result = String::new();
        for ch in romaji.chars() {
            for s in converter.feed(ch) {
                result.push_str(&s);
            }
        }
        for s in converter.flush() {
            result.push_str(&s);
        }
        result
    }

    /// 現在選択中の候補でプリエディットを更新する
    fn update_preedit_from_candidate(&mut self) {
        if self.candidate_index >= 0 && (self.candidate_index as usize) < self.candidates.len() {
            self.preedit = self.candidates[self.candidate_index as usize]
                .display
                .clone();
        }
    }
}

#[cfg(test)]
#[allow(non_snake_case)] // テスト名に状態名（Input 等）を含めるため
mod tests {
    use super::*;
    use crate::dictionary::{DictEntry, DictError, Dictionary, DictionaryMode};
    use std::path::{Path, PathBuf};

    /// テスト用のモック辞書
    ///
    /// インメモリで読み→エントリのマッピングを保持するテスト専用辞書。
    struct MockDictionary {
        entries: Vec<(String, Vec<DictEntry>)>,
        path: PathBuf,
    }

    impl MockDictionary {
        /// 空のモック辞書を生成する
        fn new() -> Self {
            MockDictionary {
                entries: Vec::new(),
                path: PathBuf::from("/tmp/mock_dict"),
            }
        }

        /// 読みとエントリのペアを追加する
        fn add_entry(&mut self, reading: &str, word: &str) {
            if let Some((_, entries)) = self.entries.iter_mut().find(|(k, _)| k == reading) {
                entries.push(DictEntry::new(word));
            } else {
                self.entries
                    .push((reading.to_string(), vec![DictEntry::new(word)]));
            }
        }

        /// 読みとエントリのペアを頻度付きで追加する
        fn add_entry_with_frequency(&mut self, reading: &str, word: &str, freq: u32) {
            if let Some((_, entries)) = self.entries.iter_mut().find(|(k, _)| k == reading) {
                entries.push(DictEntry::new(word).with_frequency(freq));
            } else {
                self.entries.push((
                    reading.to_string(),
                    vec![DictEntry::new(word).with_frequency(freq)],
                ));
            }
        }
    }

    impl Dictionary for MockDictionary {
        fn lookup(&self, reading: &str) -> Result<Vec<DictEntry>, DictError> {
            Ok(self
                .entries
                .iter()
                .find(|(k, _)| k == reading)
                .map(|(_, v)| v.clone())
                .unwrap_or_default())
        }

        fn prefix_search(&self, prefix: &str) -> Result<Vec<(String, Vec<DictEntry>)>, DictError> {
            Ok(self
                .entries
                .iter()
                .filter(|(k, _)| k.starts_with(prefix))
                .cloned()
                .collect())
        }

        fn path(&self) -> &Path {
            &self.path
        }

        fn mode(&self) -> DictionaryMode {
            DictionaryMode::ReadOnly
        }
    }

    // === 状態遷移テスト ===

    #[test]
    fn 初期状態はInputである() {
        let ctx = SekkaContext::new();
        assert_eq!(ctx.state(), ConversionState::Input);
        assert_eq!(ctx.get_candidate_index(), -1);
        assert!(ctx.get_candidates().is_empty());
        assert_eq!(ctx.get_preedit(), "");
    }

    #[test]
    fn 変換でInputからSelectingに遷移する() {
        let mut ctx = SekkaContext::new();
        // ローマ字入力
        ctx.process_key('k', false);
        ctx.process_key('a', false);
        assert_eq!(ctx.state(), ConversionState::Input);

        // Ctrl-Jで変換（ひらがなのみモード）
        ctx.process_key('\0', true);
        assert_eq!(ctx.state(), ConversionState::Selecting);
    }

    #[test]
    fn 確定でSelectingからInputに遷移する() {
        let mut ctx = SekkaContext::new();
        ctx.process_key('k', false);
        ctx.process_key('a', false);
        ctx.process_key('\0', true);
        assert_eq!(ctx.state(), ConversionState::Selecting);

        ctx.confirm();
        assert_eq!(ctx.state(), ConversionState::Input);
    }

    #[test]
    fn キャンセルでSelectingからInputに遷移する() {
        let mut ctx = SekkaContext::new();
        ctx.process_key('k', false);
        ctx.process_key('a', false);
        ctx.process_key('\0', true);
        assert_eq!(ctx.state(), ConversionState::Selecting);

        ctx.cancel();
        assert_eq!(ctx.state(), ConversionState::Input);
        // キャンセル後はローマ字バッファが保持されプリエディットに復元
        assert_eq!(ctx.get_preedit(), "ka");
    }

    #[test]
    fn 状態遷移の完全サイクル() {
        // Input → Converting → Selecting → Input（確定）
        let mut ctx = SekkaContext::new();
        assert_eq!(ctx.state(), ConversionState::Input);

        ctx.process_key('a', false);
        ctx.process_key('\0', true);
        assert_eq!(ctx.state(), ConversionState::Selecting);

        ctx.confirm();
        assert_eq!(ctx.state(), ConversionState::Input);

        // 確定テキストを取得
        let output = ctx.poll_output();
        assert!(output.is_some());
        assert_eq!(output.unwrap(), "あ");
    }

    // === ローマ字バッファとプリエディットのテスト ===

    #[test]
    fn ローマ字入力でプリエディットが更新される() {
        let mut ctx = SekkaContext::new();
        ctx.process_key('k', false);
        assert_eq!(ctx.get_preedit(), "k");

        ctx.process_key('a', false);
        assert_eq!(ctx.get_preedit(), "ka");

        ctx.process_key('n', false);
        assert_eq!(ctx.get_preedit(), "kan");

        ctx.process_key('j', false);
        assert_eq!(ctx.get_preedit(), "kanj");

        ctx.process_key('i', false);
        assert_eq!(ctx.get_preedit(), "kanji");
    }

    #[test]
    fn リセットで全状態がクリアされる() {
        let mut ctx = SekkaContext::new();
        ctx.process_key('k', false);
        ctx.process_key('a', false);
        ctx.process_key('\0', true);

        ctx.reset();
        assert_eq!(ctx.state(), ConversionState::Input);
        assert_eq!(ctx.get_preedit(), "");
        assert!(ctx.get_candidates().is_empty());
        assert_eq!(ctx.get_candidate_index(), -1);
        assert!(ctx.poll_output().is_none());
    }

    // === 空入力の処理テスト ===

    #[test]
    fn 空入力で変換しない() {
        let mut ctx = SekkaContext::new();
        let consumed = ctx.process_key('\0', true);
        assert!(!consumed);
        assert_eq!(ctx.state(), ConversionState::Input);
    }

    // === ひらがなのみモード変換テスト ===

    #[test]
    fn 全小文字入力はひらがな候補のみ生成する() {
        let mut ctx = SekkaContext::new();
        for ch in "kanji".chars() {
            ctx.process_key(ch, false);
        }
        ctx.process_key('\0', true);

        assert_eq!(ctx.state(), ConversionState::Selecting);
        let candidates = ctx.get_candidates();
        assert_eq!(candidates.len(), 1);
        assert_eq!(candidates[0].display, "かんじ");
    }

    // === 大文字パターン変換テスト ===

    #[test]
    fn 先頭大文字で漢字変換モードになる() {
        // "Kanji" → KanjiConvertモード
        let mut ctx = SekkaContext::new();
        let mut dict = MockDictionary::new();
        dict.add_entry("かんじ", "漢字");
        dict.add_entry("かんじ", "感じ");
        ctx.add_dictionary(Arc::new(dict));

        for ch in "Kanji".chars() {
            ctx.process_key(ch, false);
        }
        ctx.process_key('\0', true);

        assert_eq!(ctx.state(), ConversionState::Selecting);
        let candidates = ctx.get_candidates();
        // 辞書からの候補 + ひらがな + カタカナ
        assert!(candidates.len() >= 3);
        // 辞書候補が含まれること
        assert!(candidates.iter().any(|c| c.display == "漢字"));
        assert!(candidates.iter().any(|c| c.display == "感じ"));
        // フォールバック候補が含まれること
        assert!(candidates.iter().any(|c| c.display == "かんじ"));
        assert!(candidates.iter().any(|c| c.display == "カンジ"));
    }

    #[test]
    fn 先頭小文字途中大文字で送り仮名付き変換になる() {
        // "kanJi" → KanjiWithOkuriモード
        let mut ctx = SekkaContext::new();
        let mut dict = MockDictionary::new();
        dict.add_entry("かん", "感");
        ctx.add_dictionary(Arc::new(dict));

        for ch in "kanJi".chars() {
            ctx.process_key(ch, false);
        }
        ctx.process_key('\0', true);

        assert_eq!(ctx.state(), ConversionState::Selecting);
        let candidates = ctx.get_candidates();
        // 辞書候補が送り仮名付きで表示されること
        assert!(candidates.iter().any(|c| c.display == "感じ"));
    }

    #[test]
    fn 先頭大文字末尾大文字で送り仮名マーカーになる() {
        // "OkonaU" → OkuriMarkerモード
        let mut ctx = SekkaContext::new();
        let mut dict = MockDictionary::new();
        dict.add_entry("おこな", "行");
        ctx.add_dictionary(Arc::new(dict));

        for ch in "OkonaU".chars() {
            ctx.process_key(ch, false);
        }
        ctx.process_key('\0', true);

        assert_eq!(ctx.state(), ConversionState::Selecting);
        let candidates = ctx.get_candidates();
        // 辞書候補が送り仮名付きで表示されること
        assert!(candidates.iter().any(|c| c.display == "行う"));
    }

    #[test]
    fn 辞書なしの漢字変換モードではフォールバック候補のみ() {
        // "Kanji" だが辞書が空
        let mut ctx = SekkaContext::new();
        for ch in "Kanji".chars() {
            ctx.process_key(ch, false);
        }
        ctx.process_key('\0', true);

        assert_eq!(ctx.state(), ConversionState::Selecting);
        let candidates = ctx.get_candidates();
        // ひらがな・カタカナフォールバック候補のみ
        assert!(candidates.len() >= 2);
        assert!(candidates.iter().any(|c| c.display == "かんじ"));
        assert!(candidates.iter().any(|c| c.display == "カンジ"));
    }

    // === 候補選択テスト ===

    #[test]
    fn 次候補と前候補で選択が変わる() {
        let mut ctx = SekkaContext::new();
        let mut dict = MockDictionary::new();
        dict.add_entry("かんじ", "漢字");
        dict.add_entry("かんじ", "感じ");
        ctx.add_dictionary(Arc::new(dict));

        for ch in "Kanji".chars() {
            ctx.process_key(ch, false);
        }
        ctx.process_key('\0', true);

        // 初期選択は0
        assert_eq!(ctx.get_candidate_index(), 0);

        // 次候補
        ctx.next_candidate();
        assert_eq!(ctx.get_candidate_index(), 1);

        // 前候補
        ctx.prev_candidate();
        assert_eq!(ctx.get_candidate_index(), 0);
    }

    #[test]
    fn 候補選択がラップアラウンドする() {
        let mut ctx = SekkaContext::new();
        let mut dict = MockDictionary::new();
        dict.add_entry("か", "蚊");
        ctx.add_dictionary(Arc::new(dict));

        for ch in "Ka".chars() {
            ctx.process_key(ch, false);
        }
        ctx.process_key('\0', true);

        let count = ctx.get_candidates().len() as i32;
        // 末尾まで進める
        for _ in 0..count - 1 {
            ctx.next_candidate();
        }
        assert_eq!(ctx.get_candidate_index(), count - 1);

        // さらに次で先頭に戻る
        ctx.next_candidate();
        assert_eq!(ctx.get_candidate_index(), 0);

        // 先頭から前で末尾に移動
        ctx.prev_candidate();
        assert_eq!(ctx.get_candidate_index(), count - 1);
    }

    // === 確定と出力テスト ===

    #[test]
    fn 確定で出力テキストが生成される() {
        let mut ctx = SekkaContext::new();
        let mut dict = MockDictionary::new();
        dict.add_entry_with_frequency("かんじ", "漢字", 10);
        ctx.add_dictionary(Arc::new(dict));

        for ch in "Kanji".chars() {
            ctx.process_key(ch, false);
        }
        ctx.process_key('\0', true);

        // 先頭候補を確定
        ctx.confirm();

        let output = ctx.poll_output();
        assert!(output.is_some());
        // poll_outputは一度取り出すとNoneになる
        assert!(ctx.poll_output().is_none());
    }

    #[test]
    fn ひらがなのみモードで確定できる() {
        let mut ctx = SekkaContext::new();
        for ch in "kanji".chars() {
            ctx.process_key(ch, false);
        }
        ctx.process_key('\0', true);

        ctx.confirm();
        let output = ctx.poll_output();
        assert_eq!(output, Some("かんじ".to_string()));
    }

    // === Selecting状態での入力拒否テスト ===

    #[test]
    fn selecting状態では文字入力を受け付けない() {
        let mut ctx = SekkaContext::new();
        ctx.process_key('a', false);
        ctx.process_key('\0', true);
        assert_eq!(ctx.state(), ConversionState::Selecting);

        // Selecting状態で文字入力は処理されない
        let consumed = ctx.process_key('b', false);
        assert!(!consumed);
    }

    // === 複数回の変換サイクルテスト ===

    #[test]
    fn 確定後に再度入力と変換ができる() {
        let mut ctx = SekkaContext::new();

        // 第1サイクル
        ctx.process_key('a', false);
        ctx.process_key('\0', true);
        ctx.confirm();
        let out1 = ctx.poll_output();
        assert_eq!(out1, Some("あ".to_string()));

        // 第2サイクル
        ctx.process_key('i', false);
        ctx.process_key('\0', true);
        ctx.confirm();
        let out2 = ctx.poll_output();
        assert_eq!(out2, Some("い".to_string()));
    }

    #[test]
    fn キャンセル後に再変換できる() {
        let mut ctx = SekkaContext::new();
        ctx.process_key('k', false);
        ctx.process_key('a', false);
        ctx.process_key('\0', true);
        assert_eq!(ctx.state(), ConversionState::Selecting);

        ctx.cancel();
        assert_eq!(ctx.state(), ConversionState::Input);
        assert_eq!(ctx.get_preedit(), "ka");

        // 再変換
        ctx.process_key('\0', true);
        assert_eq!(ctx.state(), ConversionState::Selecting);
    }

    // === プリエディット更新テスト ===

    #[test]
    fn 候補選択時にプリエディットが更新される() {
        let mut ctx = SekkaContext::new();
        let mut dict = MockDictionary::new();
        dict.add_entry("か", "蚊");
        dict.add_entry("か", "火");
        ctx.add_dictionary(Arc::new(dict));

        for ch in "Ka".chars() {
            ctx.process_key(ch, false);
        }
        ctx.process_key('\0', true);

        // 初期プリエディットは先頭候補
        let initial_preedit = ctx.get_preedit().to_string();
        assert!(!initial_preedit.is_empty());

        // 次候補でプリエディットが変わる
        ctx.next_candidate();
        let next_preedit = ctx.get_preedit().to_string();
        // 候補が複数ある場合、プリエディットが変わるはず
        // (ソート順により先頭が何になるかは辞書依存)
        assert!(!next_preedit.is_empty());
    }
}
