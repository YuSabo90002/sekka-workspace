//! 入力コンテキストの状態管理
//!
//! SekkaContextはローマ字入力の受け取りから変換候補の生成・選択・確定まで、
//! 入力メソッドの全状態遷移を管理する状態機械である。

use crate::candidate::{
    alphabet_hankaku_candidate, alphabet_zenkaku_candidate, build_candidates, hiragana_candidate,
    katakana_candidate, sharp_number, sort_candidates, Candidate, CandidateKind,
};
use crate::conversion::{analyze_input, classify_input_shape, split_okuri, InputShape};
use std::collections::HashMap;
use std::sync::Arc;

use crate::dictionary::{DictError, Dictionary, DictionaryMode, RomanKey};
use crate::fuzzy::{fuzzy_filter_roman, FuzzySearchConfig};
use crate::romaji::RomajiConverter;
use crate::roman_index;
use crate::symspell;

/// SymSpell tier1候補の`score`値（D-96、03.1-01）。tierが異なれば
/// `sort_candidates`はscoreを比較しないため、tier1のscoreは同一tier内の
/// タイブレークにしか効かない。定数1.0を選ぶのは、`merge_candidate`がscoreを
/// 最大値で束ねるため、1.0以外にするとtier2（JW<1.0）と表示文字列が衝突した
/// 候補だけscoreが下がってtier1内の並びが崩れるのを防ぐため。距離ベースの
/// 正規化値は入れない（03.1-01 Open Questions 2 RESOLVED）。
const SYMSPELL_TIER_SCORE: f64 = 1.0;

/// 変換状態 — 入力コンテキストの現在の状態を表す列挙型
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ConversionState {
    /// 入力中 — ローマ字バッファにキー入力を蓄積している状態
    Input,
    /// 変換中 — 変換処理を実行中の一時的な状態（即確定の内部処理のみで観測されない）
    Converting,
    /// 選び直し中 — 確定直後の再Ctrl-Jで、直前に確定した候補群から選び直している状態（D-06/D-08）。
    /// 候補ウィンドウはこの状態のときだけ表示される。
    Selecting,
}

/// 送り仮名のローマ字から、SKK-JISYO.L の okuri-ari キー慣習における
/// 辞書キーサフィックスを求める
///
/// SKK-JISYO.L（およびそれを取り込んだ辞書）は送り仮名あり語を「語幹読み＋
/// 送り仮名ローマ字の先頭1文字」というキーで格納する（例: かん+j=かんj、
/// おこな+u=おこなu。.planning/debug/g-01.1-6a-candidate-dedup.md /
/// g-01.1-6b-kanji-ranking.md で実データを確認済み）。この関数は送り仮名の
/// ローマ字から、辞書キーに連結すべき先頭1文字を求める。
/// 先頭が非ASCII文字、または送り仮名が空文字（送りなし）の場合は`None`を
/// 返す。非ASCII文字を連結すると辞書に実在しないキーを構築してしまうため。
fn okuri_key_suffix(okuri_romaji: &str) -> Option<char> {
    let first = okuri_romaji.chars().next()?;
    if first.is_ascii_alphabetic() {
        Some(first.to_ascii_lowercase())
    } else {
        None
    }
}

/// 辞書由来の候補を表示文字列でマージする（display をキーに重複除去）
///
/// 最初に現れた候補（＝完全一致経路の score 1.0 の候補）を残し、頻度・スコア
/// だけ最大値を取り込む。辞書が送りあり動詞を活用子音ごとに複数キーで持つこと
/// （G-01.1-6a）、マスター辞書とユーザー辞書に同じ語があることのどちらでも
/// 同一表記が複数回生成されるため、マージの時点で畳む。
///
/// 重複除去の範囲はここ（辞書由来の候補）だけに限る。`build_candidate_list`が
/// 足すひらがな・カタカナ・全角英字・半角英字の4フォールバック候補は対象外
/// （spec.md:228-229 が4件以上を要求し、D-09 の Ctrl-U/I/K/L/E 直接切替が
/// それぞれの kind の先頭候補を指せなくなるため）。
///
/// フィールドごとの統合規則:
/// - `frequency`: 最大値を採る
/// - `score`: 最大値を採る
/// - `learn_pair`: **先勝ち**（最初に`Some`になったものをそのまま保持し、
///   後から来た候補の`learn_pair`では上書きしない）
///
/// `learn_pair`だけ先勝ちである理由: `learn_pair`は「この候補を確定した
/// とき、どの読み・語の組をユーザー辞書へ記録するか」という**来歴**
/// （D-32 / D-33）であり、最初に候補を生成した辞書引きの読みが記録対象
/// として正しい。辞書が送りあり動詞を活用子音ごとに複数キーで持つため
/// （G-01.1-6a）、同じ表記が別の読みキーから複数回生成されうるが、記録
/// すべきなのは最初に当たった読みである。`frequency`に合わせて「後勝ち」
/// や「マージ」へ変えると、記録される読みがずれて学習が効かない／別の
/// 読みに記録されるという形で表面化する。この非対称は意図的である。
fn merge_candidate(
    all: &mut Vec<Candidate>,
    seen: &mut HashMap<String, usize>,
    candidate: Candidate,
) {
    if let Some(&index) = seen.get(&candidate.display) {
        let existing = &mut all[index];
        if candidate.frequency > existing.frequency {
            existing.frequency = candidate.frequency;
        }
        if candidate.score > existing.score {
            existing.score = candidate.score;
        }
    } else {
        seen.insert(candidate.display.clone(), all.len());
        all.push(candidate);
    }
}

/// 連続する数字の並びを出現順に抜き出し、各並びを1文字の`#`に置換した文字列を返す
/// （本家`emacs/sekka-henkan.el:150-155`の移植、D-21分岐4）
///
/// `"2023nen"` → `("#nen".to_string(), vec!["2023".to_string()])`。
/// `"12;34"` → `("#;#".to_string(), vec!["12".to_string(), "34".to_string()])`。
fn replace_digit_runs_with_hash(raw: &str) -> (String, Vec<String>) {
    let mut result = String::new();
    let mut runs: Vec<String> = Vec::new();
    let mut chars = raw.chars().peekable();

    while let Some(c) = chars.next() {
        if c.is_ascii_digit() {
            let mut run = String::new();
            run.push(c);
            while let Some(&next) = chars.peek() {
                if next.is_ascii_digit() {
                    run.push(next);
                    chars.next();
                } else {
                    break;
                }
            }
            runs.push(run);
            result.push('#');
        } else {
            result.push(c);
        }
    }

    (result, runs)
}

/// 語中の`#`とその直後の1桁の数字からなるマーカーを出現順にすべて集め、
/// `num_runs`で位置ベースに置換する（本家`emacs/sekka-henkan.el:169-182`の移植、
/// D-21分岐4）
///
/// マーカーの個数が`num_runs.len()`と一致しなければ`None`を返して候補ごと落とす
/// （本家のスキップ規則）。一致すれば左から順に、i番目のマーカーを
/// `sharp_number(マーカー文字列, &num_runs[i])`の結果で1回だけ置き換える。
/// **対応付けはマーカーの数値ではなく出現位置で行う** — `#N`のNは辞書側が定める
/// 変換タイプ（`#1`全角/`#2`各桁漢数字/`#3`位取り漢数字/それ以外は無変換）で
/// あって「何番目の数字列か」ではない。同じ`#3`が2回出る語で誤った数字が入る
/// 事故を避けるため、`String::replacen`のような値ベースの置換ではなく元の文字
/// 位置を1回だけ辿って組み立てる。
fn substitute_sharp_markers(word: &str, num_runs: &[String]) -> Option<String> {
    let chars: Vec<char> = word.chars().collect();

    // 1周目: マーカーの個数を数える（個数不一致の早期判定に使う）
    let mut marker_count = 0;
    let mut i = 0;
    while i < chars.len() {
        if chars[i] == '#' && chars.get(i + 1).is_some_and(|c| c.is_ascii_digit()) {
            marker_count += 1;
            i += 2;
        } else {
            i += 1;
        }
    }

    if marker_count != num_runs.len() {
        return None;
    }

    // 2周目: 出現順に置換しながら組み立てる
    let mut result = String::new();
    let mut marker_index = 0;
    let mut i = 0;
    while i < chars.len() {
        if chars[i] == '#' && chars.get(i + 1).is_some_and(|c| c.is_ascii_digit()) {
            let marker = format!("#{}", chars[i + 1]);
            let converted = sharp_number(&marker, &num_runs[marker_index]);
            result.push_str(&converted);
            marker_index += 1;
            i += 2;
        } else {
            result.push(chars[i]);
            i += 1;
        }
    }

    Some(result)
}

/// 確定表示状態でプリエディットに置かれている、未送信の確定候補（D-08改）
///
/// Ctrl-Jによるステージング（`convert_and_stage`）または選び直し中の確定
/// （`confirm`）のたびに更新される。まだアプリへは送られておらず、
/// `flush_last_commit`が呼ばれて初めて`committed_output`へ出る（D-10/D-12）。
struct LastCommit {
    /// 確定表示状態でプリエディットに置かれている文字列
    text: String,
    /// ステージング時点の候補リスト（選び直しで復元する）
    candidates: Vec<Candidate>,
    /// ステージング時に選ばれていたインデックス
    index: usize,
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
    /// 直前に確定した内容のキャッシュ（選び直し用。D-06により他キー入力・リセットで無効化）
    last_commit: Option<LastCommit>,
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
            last_commit: None,
        }
    }

    /// キー入力を処理する
    ///
    /// `is_ctrl_j`がtrueの場合:
    /// - Selecting状態なら次の候補へ進む（本家の「次の候補」キー）
    /// - Input状態でローマ字バッファが非空なら、変換して第1候補をプリエディットに
    ///   置く（D-08改。まだアプリへは送らない）
    /// - Input状態でローマ字バッファが空、かつ確定表示中の候補があれば選び直しモードに入る（D-06）
    /// - それ以外は消費しない
    ///
    /// `is_ctrl_j`がfalseの場合はInput状態でのみ文字をローマ字バッファに追加する。
    /// このとき未送信の確定表示候補があればここでコミットされる（D-12）。
    ///
    /// # 戻り値
    /// 入力を消費した場合はtrue、処理しなかった場合はfalse
    pub fn process_key(&mut self, ch: char, is_ctrl_j: bool) -> bool {
        if is_ctrl_j {
            return match self.state {
                ConversionState::Selecting => {
                    self.next_candidate();
                    true
                }
                ConversionState::Input if !self.romaji_buffer.is_empty() => {
                    self.convert_and_stage()
                }
                ConversionState::Input if self.last_commit.is_some() => self.begin_reselect(),
                _ => false,
            };
        }

        // Input状態でのみ文字入力を受け付ける
        if self.state != ConversionState::Input {
            return false;
        }

        // 未送信の確定表示候補があればここでコミットされる（D-12）。
        // ローマ字バッファへのpushより前に行うこと — 逆順にするとflushの
        // preedit.clear()が新しいローマ字を消してしまう。
        self.flush_last_commit();
        // ローマ字バッファに追加
        self.romaji_buffer.push(ch);
        // プリエディットをローマ字バッファの内容で更新
        self.preedit = self.romaji_buffer.clone();
        true
    }

    /// ローマ字バッファの内容をそのまま（大文字小文字を保持して）確定する（D-03）
    ///
    /// Input状態でローマ字バッファが非空なら、その内容をそのまま確定出力し、
    /// バッファとプリエディットをクリアする。バッファが空なら何もしない。
    /// いずれの場合も未送信の確定表示候補があればここでコミットされる（D-12）。
    ///
    /// # 戻り値
    /// 確定した場合、またはフラッシュだけが起きた場合はtrue、
    /// バッファが空で確定表示候補もなく何もしなかった場合はfalse
    pub fn commit_raw_romaji(&mut self) -> bool {
        // RESEARCH.md Pitfall 1: 確定表示状態でバッファが空のまま非文字キーを
        // 受けたとき、フラッシュで出力が生まれているのにfalseを返すと
        // capi.rsがconsumed=0を返し、コミットが次のイベントで上書きされて
        // 静かに消える。早期リターンは必ずこの戻り値を使うこと。
        let flushed = self.flush_last_commit();
        if self.state != ConversionState::Input || self.romaji_buffer.is_empty() {
            return flushed;
        }
        let text = std::mem::take(&mut self.romaji_buffer);
        self.committed_output = Some(text);
        self.preedit.clear();
        true
    }

    /// プリエディットのローマ字バッファ末尾を1文字削除する（BackSpace）
    ///
    /// Input状態でバッファが非空なら末尾の1文字を削除し、プリエディットを
    /// バッファの内容に更新する（D-13の「バッファに文字があるときのBackSpace」）。
    /// バッファが空なら、未送信の確定表示候補があればここでコミットされる
    /// （D-12/D-13。呼び出し側のcapi.rsがそのままBackSpaceをアプリへ転送する）。
    ///
    /// # 戻り値
    /// バッファを編集した場合、またはフラッシュだけが起きた場合はtrue、
    /// バッファが空で確定表示候補もなく何もしなかった場合はfalse
    pub fn backspace(&mut self) -> bool {
        let flushed = self.flush_last_commit();
        if self.state != ConversionState::Input || self.romaji_buffer.is_empty() {
            return flushed;
        }
        self.romaji_buffer.pop();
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

    /// 未送信の確定表示候補を初めてアプリへ送る唯一の出口（D-10/D-12）
    ///
    /// `last_commit`がSomeなら、その文字列を`committed_output`へ出し、
    /// プリエディットをクリアして`true`を返す。呼び出し側はこの戻り値で
    /// キー転送の要否を判断する。`last_commit`がNoneなら何もせず`false`を返す。
    ///
    /// 確定した候補の`learn_pair`が`Some`のときだけ、学習を記録する
    /// （D-34: 実コミットの唯一の出口に記録点を置く）。記録先は
    /// `mode() == ReadWrite`の辞書のうち先頭1件だけ（D-37。`set_dictionaries`
    /// が既にReadWrite辞書を先頭へ安定並び替え済みなのでfindで十分、D-39）。
    /// 記録の失敗（sledエラー・読み取り専用FS等）はコミットをブロックしない
    /// （D-35。`?`による伝播もpanic系の展開もしない）。
    pub fn flush_last_commit(&mut self) -> bool {
        if let Some(last) = self.last_commit.take() {
            if let Some(candidate) = last.candidates.get(last.index) {
                if let Some((reading, word)) = &candidate.learn_pair {
                    if let Some(dict) = self
                        .dictionaries
                        .iter()
                        .find(|d| d.mode() == DictionaryMode::ReadWrite)
                    {
                        let _ = dict.record_selection(reading, word);
                    }
                }
            } // ← ここでself.dictionariesの不変借用が終わる（発見2）
            self.committed_output = Some(last.text);
            self.preedit.clear();
            true
        } else {
            false
        }
    }

    /// 入力コンテキストを初期状態にリセットする
    pub fn reset(&mut self) {
        self.romaji_buffer.clear();
        self.preedit.clear();
        self.state = ConversionState::Input;
        self.candidates.clear();
        self.candidate_index = -1;
        self.committed_output = None;
        // D-06: フォーカス移動・入力メソッド切替・リセットで直前確定を無効化する
        self.last_commit = None;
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
    ///
    /// `mode() == ReadWrite`の辞書を先頭へ安定並び替えする（D-39）。stable
    /// sortなので同じmode内の相対順序は呼び出し側が渡した順のまま残る。
    /// 分岐4/6（`sort_candidates`を通らない経路）が依存する「ユーザー辞書が
    /// 辞書リストの先頭」という前提を、呼び出し側に任せずここで保証する
    /// （D-38 Pitfall 3）。
    pub fn set_dictionaries(&mut self, mut dicts: Vec<Arc<dyn Dictionary>>) {
        dicts.sort_by_key(|d| d.mode() != DictionaryMode::ReadWrite);
        self.dictionaries = dicts;
    }

    /// 保持しているすべての辞書へ保存を指示する（D-102）
    ///
    /// 1つでも失敗すれば最初のエラーを返す（他の辞書への保存は試行し続ける）。
    /// 辞書が1つも設定されていない場合は`Ok(())`を返す（no-op）。
    pub fn save_dictionaries(&self) -> Result<(), DictError> {
        let mut first_err = None;
        for dict in &self.dictionaries {
            if let Err(e) = dict.save() {
                if first_err.is_none() {
                    first_err = Some(e);
                }
            }
        }
        match first_err {
            Some(e) => Err(e),
            None => Ok(()),
        }
    }

    /// 次の候補を選択する（選び直し中のCtrl-J等）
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

    /// 前の候補を選択する（選び直し中のCtrl-P）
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

    /// 選び直し中の候補を確定表示状態へ移す（Enter、D-08改）
    ///
    /// まだアプリへは送らない。確定した文字列と候補一式を`last_commit`に
    /// 更新するので、確定表示状態からの再Ctrl-Jでこの選択から選び直せる（D-06）。
    pub fn confirm(&mut self) {
        if self.state != ConversionState::Selecting {
            return;
        }

        let index = if self.candidate_index >= 0
            && (self.candidate_index as usize) < self.candidates.len()
        {
            self.candidate_index as usize
        } else {
            // 未選択の場合は先頭候補を確定
            0
        };

        let output = if !self.candidates.is_empty() {
            self.candidates[index].display.clone()
        } else {
            String::new()
        };

        self.preedit = output.clone();
        self.last_commit = Some(LastCommit {
            text: output,
            candidates: std::mem::take(&mut self.candidates),
            index,
        });
        debug_assert!(
            self.last_commit.is_none() || self.romaji_buffer.is_empty(),
            "確定表示状態ではローマ字バッファは空である（D-08改）"
        );

        self.romaji_buffer.clear();
        self.state = ConversionState::Input;
        self.candidates.clear();
        self.candidate_index = -1;
    }

    /// 選び直しを取り消し、元の第1候補をプリエディットに戻す（Esc、D-19で意味変更）
    ///
    /// 遅延コミットではまだ一度もアプリへ送っていないので、`last_commit`の
    /// 元の文字列をプリエディットへ戻すだけでよい（再コミットは不要）。
    /// `last_commit`自体は変更しないので、取消直後の再Ctrl-Jでもう一度選び直せる。
    pub fn cancel(&mut self) {
        if self.state != ConversionState::Selecting {
            return;
        }

        if let Some(last) = &self.last_commit {
            self.preedit = last.text.clone();
        }

        self.state = ConversionState::Input;
        self.candidates.clear();
        self.candidate_index = -1;
        debug_assert!(
            self.last_commit.is_none() || self.romaji_buffer.is_empty(),
            "確定表示状態ではローマ字バッファは空である（D-08改）"
        );
    }

    /// いま画面に出ているものを今すぐコミットする（D-15）
    ///
    /// Selecting状態なら選択中の候補を確定表示状態へ移してからフラッシュし、
    /// 確定表示状態ならそのままフラッシュする。フォーカス・入力メソッド切替・
    /// 明示的リセットで「いま出ているものを確定する」ためにC++側が使う。
    pub fn finalize_staged(&mut self) {
        self.confirm();
        self.flush_last_commit();
    }

    /// 選び直し中に、指定した種類のうち先頭の候補へ直接移る（D-09）
    ///
    /// Selecting状態以外、または該当する種類の候補がなければ何もせずfalseを返す
    /// （本家sekka-select-by-typeと同じく、選択は変えない）。
    fn select_first_of(&mut self, kinds: &[CandidateKind]) -> bool {
        if self.state != ConversionState::Selecting {
            return false;
        }
        let Some(index) = self.candidates.iter().position(|c| kinds.contains(&c.kind)) else {
            return false;
        };
        self.candidate_index = index as i32;
        self.update_preedit_from_candidate();
        true
    }

    /// 選び直し中に漢字（送りあり/なし）の先頭候補へ直接移る（Ctrl-A、D-09）
    pub fn select_kanji(&mut self) -> bool {
        self.select_first_of(&[CandidateKind::Kanji, CandidateKind::KanjiWithOkuri])
    }

    /// 選び直し中にひらがな候補へ直接移る（Ctrl-U、D-09）
    pub fn select_hiragana(&mut self) -> bool {
        self.select_first_of(&[CandidateKind::Hiragana])
    }

    /// 選び直し中にカタカナ候補へ直接移る（Ctrl-I/Ctrl-K、D-09）
    pub fn select_katakana(&mut self) -> bool {
        self.select_first_of(&[CandidateKind::Katakana])
    }

    /// 選び直し中に半角英字候補へ直接移る（Ctrl-L、D-09）
    pub fn select_hankaku(&mut self) -> bool {
        self.select_first_of(&[CandidateKind::AlphabetHankaku])
    }

    /// 選び直し中に全角英字候補へ直接移る（Ctrl-E、D-09）
    pub fn select_zenkaku(&mut self) -> bool {
        self.select_first_of(&[CandidateKind::AlphabetZenkaku])
    }

    /// 変換して第1候補をプリエディットに置く（Ctrl-J、ローマ字バッファが非空のとき、D-08改）
    ///
    /// ローマ字バッファの内容を解析し、変換モードに応じた処理を行い候補リストを
    /// 構築したあと、第1候補をプリエディットに置く。コミットは次のキーまで
    /// 遅らせる（D-08改）。候補ウィンドウは出さない。第1候補と候補一式は
    /// `last_commit`にキャッシュし、確定表示状態からの再Ctrl-Jで選び直せる
    /// ようにする（D-06）。
    fn convert_and_stage(&mut self) -> bool {
        if self.romaji_buffer.is_empty() {
            return false;
        }

        // 状態をConvertingに遷移
        self.state = ConversionState::Converting;

        // 全モードで辞書を引き、ひらがな・カタカナ・英字候補をそろえて
        // 本家どおりの並び（D-07）で構築する
        self.candidates = self.build_candidate_list();

        // 候補構築はローマ字バッファの内容を読み終えたので、ここで直ちに
        // 空にする（last_commitを設定する前に空にすること）。こうすると
        // 「last_commitがSomeならromaji_bufferは必ず空」という不変条件
        // （RESEARCH.md Pitfall 2）が代入と同時に成立する。この順序を守らず
        // last_commit代入後にバッファをクリアすると、代入直後の不変条件
        // チェックが本物のバグとして検出する（このタスクのRED評価で実際に
        // 確認済み）。
        let raw_romaji = std::mem::take(&mut self.romaji_buffer);

        if self.candidates.is_empty() {
            // 候補が空だった場合（D-05により通常は起きない想定の防御）:
            // ローマ字バッファの内容をそのまま確定し、選び直しはできない
            self.committed_output = Some(raw_romaji);
            self.last_commit = None;
            self.preedit.clear();
        } else {
            let text = self.candidates[0].display.clone();
            self.preedit = text.clone();
            self.last_commit = Some(LastCommit {
                text,
                candidates: std::mem::take(&mut self.candidates),
                index: 0,
            });
            debug_assert!(
                self.last_commit.is_none() || self.romaji_buffer.is_empty(),
                "確定表示状態ではローマ字バッファは空である（D-08改）"
            );
        }

        self.candidates.clear();
        self.candidate_index = -1;
        self.state = ConversionState::Input;

        true
    }

    /// 確定表示状態から選び直しモードに入る（Ctrl-J、バッファ空・確定表示候補あり、D-06）
    ///
    /// 確定表示状態の候補一式を復元してSelecting状態に遷移し、選ばれていた
    /// インデックスをそのまま選択状態にする（本家sekka-rK-transと同じく、選び直しに
    /// 入った時点で自動的に次候補へは進めない）。遅延コミットでは語をまだ
    /// アプリへ送っていないため、削除要求は一切生成しない（D-18第1段）。
    fn begin_reselect(&mut self) -> bool {
        let Some(last) = self.last_commit.as_ref() else {
            return false;
        };

        self.candidates = last.candidates.clone();
        self.candidate_index = last.index as i32;
        self.state = ConversionState::Selecting;
        self.update_preedit_from_candidate();

        true
    }

    /// 入力形（D-22）で分岐し、候補リストを構築する
    ///
    /// `classify_input_shape`の結果に応じて経路を分ける。`CaseBased`
    /// （大文字あり、分岐2）と`HiraganaConvertible`（全小文字、分岐5）は
    /// 既存の本体（全モードで辞書を引き、ひらがな・カタカナ・英字候補をそろえて
    /// 本家の並び（D-07）で構築する処理）を無改造で実行する（D-24）。
    /// `Symbol`（記号・その他、分岐6）は`build_symbol_candidates`に委譲する。
    fn build_candidate_list(&self) -> Vec<Candidate> {
        match classify_input_shape(&self.romaji_buffer) {
            InputShape::CaseBased | InputShape::HiraganaConvertible => {
                let request = analyze_input(&self.romaji_buffer);
                let (stem_romaji, okuri_romaji) =
                    split_okuri(&self.romaji_buffer, request.okuri_position);

                let stem_kana = self.romaji_to_kana(&stem_romaji);
                let okuri_kana = if okuri_romaji.is_empty() {
                    String::new()
                } else {
                    self.romaji_to_kana(&okuri_romaji)
                };
                let full_kana = format!("{}{}", stem_kana, okuri_kana);

                let mut list =
                    self.lookup_dictionary(&stem_romaji, &stem_kana, &okuri_kana, &okuri_romaji);
                list.push(hiragana_candidate(&full_kana));
                list.push(katakana_candidate(&full_kana));
                list.push(alphabet_zenkaku_candidate(&self.romaji_buffer));
                list.push(alphabet_hankaku_candidate(&self.romaji_buffer));

                sort_candidates(&mut list, request.mode);
                list
            }
            InputShape::NumberOnly => self.build_number_candidates(&self.romaji_buffer),
            InputShape::NumberPrefixed => {
                self.build_number_prefixed_candidates(&self.romaji_buffer)
            }
            InputShape::Symbol => self.build_symbol_candidates(),
        }
    }

    /// 分岐3（数字のみ）の候補構築（D-21、本家`emacs/sekka-henkan.el:273-279`）
    ///
    /// 辞書は一切引かない。候補は本家と同じ4件固定で、順は`#1`（全角）→素の半角→
    /// `#2`（各桁漢数字）→`#3`（位取り漢数字）。`CandidateKind`は4件とも`Kanji`
    /// （既存`classify_dictionary_kind`が漢字もひらがなも含まない語を`Kanji`に
    /// 分類するのと同じ扱い）。かな候補・カタカナ候補は作らず、`sort_candidates`
    /// も呼ばない（D-23/D-24）。全角/半角英字候補も**追加しない** — 本家の分岐3
    /// だけが英字候補を呼んでおらず、分岐4/6とは非対称（RESEARCH.md Pitfall 6）。
    fn build_number_candidates(&self, digits: &str) -> Vec<Candidate> {
        vec![
            Candidate {
                display: sharp_number("#1", digits),
                reading: digits.to_string(),
                kind: CandidateKind::Kanji,
                score: 1.0,
                frequency: 0,
                // D-32: 辞書を一切引いていないので学習対象外（Noneのまま）
                tier: 0,
                learn_pair: None,
            },
            Candidate {
                display: digits.to_string(),
                reading: digits.to_string(),
                kind: CandidateKind::Kanji,
                score: 1.0,
                frequency: 0,
                tier: 0,
                learn_pair: None,
            },
            Candidate {
                display: sharp_number("#2", digits),
                reading: digits.to_string(),
                kind: CandidateKind::Kanji,
                score: 1.0,
                frequency: 0,
                tier: 0,
                learn_pair: None,
            },
            Candidate {
                display: sharp_number("#3", digits),
                reading: digits.to_string(),
                kind: CandidateKind::Kanji,
                score: 1.0,
                frequency: 0,
                tier: 0,
                learn_pair: None,
            },
        ]
    }

    /// 分岐4（数字始まりの`#`置換辞書引き）の候補構築（D-21、本家
    /// `emacs/sekka-henkan.el:147-183`）
    ///
    /// `replace_digit_runs_with_hash`で数字部分を`#`に置換した`replaced`と、
    /// 抜き出した数字列`num_runs`を作る。`replaced`を既存の`romaji_to_kana`に
    /// 通して読みにする（`#`はローマ字表に無いため`try_convert`の素通し規則で
    /// そのまま残る）。読みを既存の`lookup_dictionary`にそのまま渡す（送りなし
    /// として`okuri_kana`と`okuri_romaji`は空）。完全一致のみの
    /// `lookup_dictionary_exact`ではなく`lookup_dictionary`を呼ぶことがD-23の
    /// 訂正の実装点である — 本家`sekka-henkan--okuri-nashi-and-number`は
    /// `#`置換後の文字列を`sekka-henkan--okuri-nashi`へ渡しており、この関数は
    /// 完全一致に加えてJaro-Winklerのあいまい検索も行う。得た各候補の`display`
    /// を`substitute_sharp_markers`に通し、`None`の候補（`#`の個数と数字列の
    /// 個数が不一致）は捨てる。最後に全角/半角英字候補（D-05）をこの順で
    /// 末尾に足す（分岐4は本家が英字候補を呼ぶ。分岐3との非対称に注意、
    /// RESEARCH.md Pitfall 6）。かな候補・カタカナ候補は作らず、候補の
    /// 並べ替えも行わない（D-23/D-24）。
    fn build_number_prefixed_candidates(&self, raw_input: &str) -> Vec<Candidate> {
        let (replaced, num_runs) = replace_digit_runs_with_hash(raw_input);
        let reading = self.romaji_to_kana(&replaced);

        let dict_candidates = self.lookup_dictionary(&replaced, &reading, "", "");

        let mut list: Vec<Candidate> = dict_candidates
            .into_iter()
            .filter_map(|cand| {
                substitute_sharp_markers(&cand.display, &num_runs)
                    .map(|display| Candidate { display, ..cand })
            })
            .collect();

        list.push(alphabet_zenkaku_candidate(raw_input));
        list.push(alphabet_hankaku_candidate(raw_input));
        list
    }

    /// 分岐6（記号・その他）の候補構築（D-23/D-25）
    ///
    /// `lookup_dictionary_exact`による完全一致結果だけを、辞書格納順のまま
    /// 先頭に置く（D-25。候補の並べ替えは行わない。`sort_candidates`を呼ぶと
    /// `group_rank`で辞書由来候補が末尾に沈み、D-25の「学習に任せる」設計が
    /// 崩れる）。ひらがな候補・カタカナ候補は作らず、あいまい検索も行わない
    /// （D-23。本家`sekka-henkan--non-kanji`、`emacs/sekka-henkan.el:286-293`は
    /// 完全一致のみ）。末尾に全角/半角英字候補（D-05）を追加する。
    fn build_symbol_candidates(&self) -> Vec<Candidate> {
        let reading = self.romaji_to_kana(&self.romaji_buffer);
        let mut list = self.lookup_dictionary_exact(&reading);
        list.push(alphabet_zenkaku_candidate(&self.romaji_buffer));
        list.push(alphabet_hankaku_candidate(&self.romaji_buffer));
        list
    }

    /// 完全一致辞書引きだけを行う（あいまい検索は行わない）
    ///
    /// `lookup_dictionary`の完全一致部分から切り出したヘルパー。分岐2/5の
    /// `lookup_dictionary`（このあとあいまい検索を続ける）と分岐6の
    /// `build_symbol_candidates`（完全一致のみで終える、D-23）の両方から
    /// 呼ばれる。送り仮名の付加は呼び出し元の責務（`lookup_dictionary`は
    /// `okuri_kana`を結果に付加するが、記号分岐には送り仮名という概念が
    /// ないためここでは行わない）。切り出しによって分岐2/5の候補列が
    /// 変わってはならない（Task 1 のゴールデンテストで検出する）。
    fn lookup_dictionary_exact(&self, exact_key: &str) -> Vec<Candidate> {
        let mut candidates: Vec<Candidate> = Vec::new();
        let mut seen: HashMap<String, usize> = HashMap::new();

        for dict in &self.dictionaries {
            if let Ok(entries) = dict.lookup(exact_key) {
                if !entries.is_empty() {
                    for c in build_candidates(exact_key, &entries, 1.0, 0) {
                        merge_candidate(&mut candidates, &mut seen, c);
                    }
                }
            }
        }

        candidates
    }

    /// 語幹のローマ字クエリと語幹のかな（と送り仮名があれば付加して）で
    /// 辞書検索・あいまい検索を行う（D-57/D-59/D-74）
    ///
    /// 全小文字モードでも送りなしで辞書を引く（D-07「小文字の読みで送りなし検索した結果」）。
    ///
    /// **完全一致部分（変更なし）:** 送りあり変換（`okuri_romaji`が非空）では、
    /// 完全一致検索のキーをSKK-JISYO.Lのokuri-ari慣習（stem_kana + 送り仮名
    /// ローマ字の先頭1文字。`okuri_key_suffix`）に合わせて構築する。
    /// SKK-JISYO.Lでは かん（送りなし名詞、先頭は缶）と かんj（送りあり、
    /// 感のみ）が別エントリであり、これを区別しないと送り仮名モードで
    /// 無関係な名詞候補が score=1.0 で第1候補を奪う（G-01.1-6b）。
    ///
    /// **あいまい検索部分（D-57/D-59/D-74で作り直し）:** 送りあり変換
    /// （`okuri_romaji`が非空）はここで完全一致だけで終える（D-74。ローマ字
    /// 空間での送りありキーの正準化規則を自前定義することになるため、対象外
    /// とする）。送りなし変換は`stem_romaji`を小文字化したものをクエリとし
    /// （本家`sekka-henkan--okuri-nashi`の`raw-roman = (sekka-downcase keyword)`
    /// に対応。索引側が小文字の正準ヘボンなので小文字化を忘れると`Nihongo`が
    /// 一切当たらない）、`roman_index::query_prefix`で適応プレフィックス長を
    /// 切り出して各辞書の`roman_bucket`を1回ずつ引く（Ctrl-Jごとの辞書全走査は
    /// 行わない、D-59）。集めたバケットから完全一致で処理済みのキーを除き、
    /// `fuzzy::fuzzy_filter_roman`（閾値0.94、長さ差足切り）に通して候補化する。
    ///
    /// 辞書由来の候補は`merge_candidate`で表示文字列ごとに重複除去する
    /// （G-01.1-6a: 送りあり動詞が活用子音ごとに複数キーを持つこと、複数辞書に
    /// 同じ語があることのどちらでも同一表記が複数回生成されるため）。
    ///
    /// 並び順: 完全一致（tier0、score 1.0）を先に積み、次にSymSpell（tier1）、
    /// 最後にJW<1.0のあいまい一致（tier2）を積む。本家の「完全一致 → JW=1.0 →
    /// SymSpell → JW<1.0」の4段構造（D-58のDeferredを解除、03.1-01）と一致する。
    /// tierの昇順は`sort_candidates`（D-96）が保証するため、ここでの積む順序は
    /// 同一tier内でのみ意味を持つ。
    ///
    /// **SymSpell部分（tier1、03.1-01/03.1-02、4経路すべて）:** 本家
    /// `sekka-symspell-search`（181-238行目）の4経路をすべて踏む:
    /// 経路2（`stem_kana`の削除バリアントが辞書キーそのもの、距離1固定・
    /// 再検算なし）・経路3（`stem_kana`自身が索引にヒット＝辞書キーが1文字
    /// 長い）・経路4（`stem_kana`の削除バリアントが索引にヒット＝置換）。
    /// 索引ヒット（経路3/4）は`strsim::levenshtein`で距離を再検算し、
    /// `0 < dist <= 1`のものだけ採用する（ハッシュ衝突による偽陽性はここで
    /// 落ちる。距離0は完全一致で処理済みという本家`sekka-henkan--okuri-nashi`
    /// の`(> dist 0)`に対応）。4経路を通して**かなキー1本の集合**で先勝ち
    /// 重複除去し（本家の`seen`ハッシュ1本に対応）、全経路が終わってから
    /// 本家`sekka-jisyo-approximate-search`（403-434行目）準拠のソート
    /// （距離昇順→送りありキー後回し→クエリとの長さ差昇順→かなキー昇順、
    /// 最後の1段はfuzzy.rsの流儀に合わせた決定的タイブレーク）で1回だけ
    /// 並べてから候補化する（同じキーを複数経路から二度辞書引きしない、
    /// D-97の件数上限なしと両立させる）。ユーザー辞書索引（D-95）は
    /// `Dictionary::symspell_bucket`の実装側（`UserDict`）の責務であり、
    /// ここでは呼び出し元を区別しない。
    fn lookup_dictionary(
        &self,
        stem_romaji: &str,
        stem_kana: &str,
        okuri_kana: &str,
        okuri_romaji: &str,
    ) -> Vec<Candidate> {
        let mut all_candidates: Vec<Candidate> = Vec::new();
        let mut seen: HashMap<String, usize> = HashMap::new();

        let suffix = okuri_key_suffix(okuri_romaji);
        let exact_key = match suffix {
            Some(c) => format!("{}{}", stem_kana, c),
            None => stem_kana.to_string(),
        };

        // 辞書検索（完全一致）— 変更なし
        let mut exact_candidates = self.lookup_dictionary_exact(&exact_key);
        // 送り仮名がある場合は表示文字列に付加
        if !okuri_kana.is_empty() {
            for c in &mut exact_candidates {
                c.display = format!("{}{}", c.display, okuri_kana);
            }
        }
        for c in exact_candidates {
            merge_candidate(&mut all_candidates, &mut seen, c);
        }

        // D-74: 送りあり変換はあいまい検索を一切行わず、完全一致だけで終える
        if !okuri_romaji.is_empty() {
            return all_candidates;
        }

        // tier1: SymSpell（03.1-02、4経路すべて）。かなキー1本の集合
        // （symspell_seen）で先勝ち重複除去し、全経路が終わってから1回だけ
        // ソート・候補化する（同じキーを複数経路から二度辞書引きしない）。
        let mut symspell_hits: Vec<(String, usize)> = Vec::new(); // (かなキー, 距離)
        let mut symspell_seen: HashMap<String, ()> = HashMap::new();

        // 経路2: stem_kanaの削除バリアントが辞書キーそのもの（距離1固定、
        // 本家はここで再検算しない。1文字削除の結果なので距離1が自明）。
        for variant in symspell::delete_variants(stem_kana) {
            if variant == exact_key || symspell_seen.contains_key(&variant) {
                continue;
            }
            for dict in &self.dictionaries {
                if let Ok(entries) = dict.lookup(&variant) {
                    if !entries.is_empty() {
                        symspell_seen.insert(variant.clone(), ());
                        symspell_hits.push((variant.clone(), 1));
                        break;
                    }
                }
            }
        }

        // 経路3: stem_kana自身が「誰かの削除バリアント」として索引にヒット
        // （辞書キーがstem_kanaより1文字長いケース）。
        for dict in &self.dictionaries {
            for key in dict.symspell_bucket(stem_kana).unwrap_or_default() {
                if key == exact_key || symspell_seen.contains_key(&key) {
                    continue;
                }
                // ハッシュ衝突による偽陽性はここで落ちる（D-92）。距離0は
                // 完全一致で処理済み（本家sekka-henkan--okuri-nashiの
                // (> dist 0)に対応）。
                let dist = strsim::levenshtein(stem_kana, &key);
                if dist == 0 || dist > 1 {
                    continue;
                }
                symspell_seen.insert(key.clone(), ());
                symspell_hits.push((key, dist));
            }
        }

        // 経路4: stem_kanaの削除バリアントが索引にヒット（置換のケース。
        // 両者から1文字削除すると同じ削除バリアントを共有する）。
        for variant in symspell::delete_variants(stem_kana) {
            for dict in &self.dictionaries {
                for key in dict.symspell_bucket(&variant).unwrap_or_default() {
                    if key == exact_key || symspell_seen.contains_key(&key) {
                        continue;
                    }
                    let dist = strsim::levenshtein(stem_kana, &key);
                    if dist == 0 || dist > 1 {
                        continue;
                    }
                    symspell_seen.insert(key.clone(), ());
                    symspell_hits.push((key, dist));
                }
            }
        }

        // 本家準拠のソート（`sekka-jisyo-approximate-search`403-434行目の
        // `(or (< da db) (and (= da db) (< oa ob)))`＋
        // `sekka-symspell-search`222-233行目のクエリとの長さ差昇順）:
        // 距離昇順 → 送りありキー後回し（この関数へ来るstem_kanaは常に
        // かな側なので`query-is-kana`の条件分岐は置かない）→
        // クエリとの長さ差昇順 → かなキー昇順（最後の1段は本家には無いが、
        // fuzzy.rsが既に採っている「同点はかなキー昇順」の流儀に揃えた
        // 決定的タイブレーク。CONTEXT.md Claude's Discretion）。
        let stem_kana_len = stem_kana.chars().count() as isize;
        symspell_hits.sort_by(|(a_key, a_dist), (b_key, b_dist)| {
            a_dist
                .cmp(b_dist)
                .then_with(|| {
                    roman_index::ends_with_ascii_alpha(a_key)
                        .cmp(&roman_index::ends_with_ascii_alpha(b_key))
                })
                .then_with(|| {
                    let a_len_diff = (a_key.chars().count() as isize - stem_kana_len).abs();
                    let b_len_diff = (b_key.chars().count() as isize - stem_kana_len).abs();
                    a_len_diff.cmp(&b_len_diff)
                })
                .then_with(|| a_key.cmp(b_key))
        });

        // D-97: 件数上限を置かない。ソート後の全キーを候補化する。
        for (key, _dist) in &symspell_hits {
            for dict in &self.dictionaries {
                if let Ok(entries) = dict.lookup(key) {
                    if !entries.is_empty() {
                        for c in build_candidates(key, &entries, SYMSPELL_TIER_SCORE, 1) {
                            merge_candidate(&mut all_candidates, &mut seen, c);
                        }
                    }
                }
            }
        }

        // D-57/D-59: ローマ字同士のあいまい検索。クエリは生ローマ字を
        // 小文字化したもの（本家 sekka-henkan--okuri-nashi の raw-roman）
        let query = stem_romaji.to_lowercase();
        let Some(prefix) = roman_index::query_prefix(&query) else {
            return all_candidates;
        };

        let mut bucket: Vec<RomanKey> = Vec::new();
        for dict in &self.dictionaries {
            if let Ok(results) = dict.roman_bucket(&prefix) {
                for rk in results {
                    // 完全一致ですでに処理済みのキーは除く
                    if rk.reading != exact_key {
                        bucket.push(rk);
                    }
                }
            }
        }

        let fuzzy_matches = fuzzy_filter_roman(&query, &bucket, &FuzzySearchConfig::default());

        // okuri_kana はここでは必ず空（okuri_romajiが空のときだけここへ来るため、D-74）
        for fm in &fuzzy_matches {
            for dict in &self.dictionaries {
                if let Ok(entries) = dict.lookup(&fm.key) {
                    if !entries.is_empty() {
                        let candidates = build_candidates(&fm.key, &entries, fm.score, 2);
                        for c in candidates {
                            merge_candidate(&mut all_candidates, &mut seen, c);
                        }
                    }
                }
            }
        }

        all_candidates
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
    use crate::dictionary::dict_format;
    use crate::dictionary::immutable_dict::ImmutableFileDict;
    use crate::dictionary::user_dict::UserDict;
    use crate::dictionary::{DictEntry, DictError, Dictionary, DictionaryMode, RomanKey};
    use crate::kana_romaji::kana_to_hepburn;
    use crate::roman_index::MIN_INDEX_ROMAN_LEN;
    use std::collections::BTreeMap;
    use std::path::{Path, PathBuf};
    use std::sync::atomic::{AtomicUsize, Ordering};

    /// テスト用のモック辞書
    ///
    /// インメモリで読み→エントリのマッピングを保持するテスト専用辞書。
    struct MockDictionary {
        entries: Vec<(String, Vec<DictEntry>)>,
        path: PathBuf,
        /// `save()` が呼ばれた回数（`save_dictionaries` の委譲テスト用）
        save_calls: AtomicUsize,
        /// `true` なら `save()` がエラーを返す（`save_dictionaries` のエラー伝播テスト用）
        save_should_fail: bool,
    }

    impl MockDictionary {
        /// 空のモック辞書を生成する
        fn new() -> Self {
            MockDictionary {
                entries: Vec::new(),
                path: PathBuf::from("/tmp/mock_dict"),
                save_calls: AtomicUsize::new(0),
                save_should_fail: false,
            }
        }

        /// `save()` が呼ばれるたびに失敗を返すモックにする
        fn with_save_failure(mut self) -> Self {
            self.save_should_fail = true;
            self
        }

        /// `save()` が呼ばれた回数を返す
        fn save_call_count(&self) -> usize {
            self.save_calls.load(Ordering::SeqCst)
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

        /// `save()` の呼び出し回数を記録する（テスト用）。
        /// `save_should_fail` が `true` なら常にエラーを返す。
        fn save(&self) -> Result<(), DictError> {
            self.save_calls.fetch_add(1, Ordering::SeqCst);
            if self.save_should_fail {
                Err(DictError::SerializationError(
                    "mock save failure".to_string(),
                ))
            } else {
                Ok(())
            }
        }

        /// ローマ字索引バケットを引く（テスト用）。
        ///
        /// 除外規則は `dictionary::dict_format::write_dict`（02.1-01）の
        /// `is_roman_index_eligible` と同一にする: (a) 正準ローマ字長が
        /// `MIN_INDEX_ROMAN_LEN` 以上、かつ (b) かなキーの末尾1文字が
        /// ASCII英字でない（SKK-JISYO.L の okuri-ari 慣習キー、`かんj` /
        /// `おこなu` を除外）。この2条件がずれると context のテストが
        /// 実辞書と異なる振る舞いを固定してしまう。
        fn roman_bucket(&self, roman_prefix: &str) -> Result<Vec<RomanKey>, DictError> {
            let mut result = Vec::new();
            for (reading, _) in &self.entries {
                let roman = kana_to_hepburn(reading);
                let roman_len_ok = roman.chars().count() >= MIN_INDEX_ROMAN_LEN;
                let last_char_is_ascii_alpha = reading
                    .chars()
                    .next_back()
                    .map(|c| c.is_ascii_alphabetic())
                    .unwrap_or(false);
                if roman_len_ok && !last_char_is_ascii_alpha && roman.starts_with(roman_prefix) {
                    result.push(RomanKey {
                        reading: reading.clone(),
                        roman,
                    });
                }
            }
            Ok(result)
        }
    }

    /// ローマ字入力→Ctrl-J（プリエディットに配置）→Ctrl-J（選び直し）を行い、
    /// プリエディットに置かれた第1候補の文字列を返す。呼び出し側で戻り値・
    /// 状態をさらにassertできる（D-08改: Ctrl-Jはコミットせずプリエディットに
    /// 置くだけなので、poll_outputはNoneのままであることを前提として確認する）。
    fn 確定して選び直す(ctx: &mut SekkaContext, input: &str) -> String {
        for ch in input.chars() {
            ctx.process_key(ch, false);
        }
        let staged = ctx.process_key('\0', true);
        assert!(staged, "Ctrl-Jで第1候補がプリエディットに置かれるはず");
        assert!(
            ctx.poll_output().is_none(),
            "遅延コミットではCtrl-J直後にpoll_outputはNoneのはず"
        );
        let committed = ctx.get_preedit().to_string();
        let entered = ctx.process_key('\0', true);
        assert!(entered, "確定表示状態の再Ctrl-Jは選び直しに入るはず");
        committed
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
    fn ctrl_jで第1候補がプリエディットに置かれコミットされない() {
        let mut ctx = SekkaContext::new();
        // ローマ字入力
        ctx.process_key('k', false);
        ctx.process_key('a', false);
        assert_eq!(ctx.state(), ConversionState::Input);

        // Ctrl-Jで第1候補がプリエディットに置かれる（候補ウィンドウは出ない、
        // committed_outputも出さない、D-08改）
        let consumed = ctx.process_key('\0', true);
        assert!(consumed);
        assert_eq!(ctx.state(), ConversionState::Input);
        assert!(ctx.get_candidates().is_empty());
        assert_eq!(ctx.get_candidate_index(), -1);
        assert_eq!(ctx.get_preedit(), "か");

        let output = ctx.poll_output();
        assert!(output.is_none());
    }

    #[test]
    fn 確定でSelectingからInputに遷移する() {
        let mut ctx = SekkaContext::new();
        確定して選び直す(&mut ctx, "ka");
        assert_eq!(ctx.state(), ConversionState::Selecting);

        ctx.confirm();
        assert_eq!(ctx.state(), ConversionState::Input);
    }

    #[test]
    fn キャンセルでSelectingからInputに遷移する() {
        let mut ctx = SekkaContext::new();
        let committed = 確定して選び直す(&mut ctx, "ka");
        assert_eq!(ctx.state(), ConversionState::Selecting);

        ctx.cancel();
        assert_eq!(ctx.state(), ConversionState::Input);
        // 取消時はコミットせず、元の第1候補をプリエディットに戻すだけ（D-08改）
        assert_eq!(ctx.get_preedit(), committed);
        assert!(ctx.poll_output().is_none());
    }

    #[test]
    fn 状態遷移の完全サイクル() {
        // Input →（プリエディットに配置）→ Input → 選び直し（Selecting）→ 確定 → Input
        let mut ctx = SekkaContext::new();
        assert_eq!(ctx.state(), ConversionState::Input);

        ctx.process_key('a', false);
        ctx.process_key('\0', true);
        assert_eq!(ctx.state(), ConversionState::Input);
        assert!(ctx.poll_output().is_none());
        assert_eq!(ctx.get_preedit(), "あ");

        ctx.process_key('\0', true);
        assert_eq!(ctx.state(), ConversionState::Selecting);

        ctx.confirm();
        assert_eq!(ctx.state(), ConversionState::Input);
        assert!(ctx.poll_output().is_none());
        assert_eq!(ctx.get_preedit(), "あ");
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
    fn 全小文字入力はひらがなが第1候補としてプリエディットに置かれる() {
        let mut ctx = SekkaContext::new();
        for ch in "kanji".chars() {
            ctx.process_key(ch, false);
        }
        let consumed = ctx.process_key('\0', true);
        assert!(consumed);
        assert_eq!(ctx.state(), ConversionState::Input);

        assert!(ctx.poll_output().is_none());
        assert_eq!(ctx.get_preedit(), "かんじ");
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

        確定して選び直す(&mut ctx, "Kanji");
        assert_eq!(ctx.state(), ConversionState::Selecting);

        // 選び直しで入ったSelectingの候補一覧を確認する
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
        dict.add_entry("かんj", "感");
        dict.add_entry("かん", "缶");
        ctx.add_dictionary(Arc::new(dict));

        確定して選び直す(&mut ctx, "kanJi");
        assert_eq!(ctx.state(), ConversionState::Selecting);

        let candidates = ctx.get_candidates();
        // 送りありキー（かんj）由来の候補が送り仮名付きで表示されること
        assert!(candidates.iter().any(|c| c.display == "感じ"));
        // 無関係な送りなし読みキー（かん）由来の候補は混入しないこと（G-01.1-6b）
        assert!(!candidates.iter().any(|c| c.display == "缶じ"));
    }

    #[test]
    fn 先頭大文字末尾大文字で送り仮名マーカーになる() {
        // "OkonaU" → OkuriMarkerモード
        let mut ctx = SekkaContext::new();
        let mut dict = MockDictionary::new();
        dict.add_entry("おこなu", "行");
        ctx.add_dictionary(Arc::new(dict));

        確定して選び直す(&mut ctx, "OkonaU");
        assert_eq!(ctx.state(), ConversionState::Selecting);

        let candidates = ctx.get_candidates();
        // 辞書候補が送り仮名付きで表示されること
        assert!(candidates.iter().any(|c| c.display == "行う"));
    }

    #[test]
    fn 辞書なしの漢字変換モードではフォールバック候補のみ() {
        // "Kanji" だが辞書が空
        let mut ctx = SekkaContext::new();
        確定して選び直す(&mut ctx, "Kanji");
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

        確定して選び直す(&mut ctx, "Kanji");
        assert_eq!(ctx.state(), ConversionState::Selecting);

        // 選び直しの初期選択は直前に確定した候補（先頭）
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

        確定して選び直す(&mut ctx, "Ka");
        assert_eq!(ctx.state(), ConversionState::Selecting);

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
    fn 確定ではコミットせずプリエディットに候補が置かれる() {
        let mut ctx = SekkaContext::new();
        let mut dict = MockDictionary::new();
        dict.add_entry_with_frequency("かんじ", "漢字", 10);
        ctx.add_dictionary(Arc::new(dict));

        確定して選び直す(&mut ctx, "Kanji");
        assert_eq!(ctx.state(), ConversionState::Selecting);

        // 選び直し中の候補を確定表示状態へ移す（D-08改。まだアプリへは送らない）
        ctx.confirm();

        assert!(ctx.poll_output().is_none());
        assert!(!ctx.get_preedit().is_empty());
    }

    #[test]
    fn ひらがなのみモードでプリエディットに置かれる() {
        let mut ctx = SekkaContext::new();
        for ch in "kanji".chars() {
            ctx.process_key(ch, false);
        }
        ctx.process_key('\0', true);

        assert!(ctx.poll_output().is_none());
        assert_eq!(ctx.get_preedit(), "かんじ");
    }

    // === Selecting状態での入力拒否テスト ===

    #[test]
    fn selecting状態では文字入力を受け付けない() {
        let mut ctx = SekkaContext::new();
        確定して選び直す(&mut ctx, "a");
        assert_eq!(ctx.state(), ConversionState::Selecting);

        // Selecting状態で文字入力は処理されない
        let consumed = ctx.process_key('b', false);
        assert!(!consumed);
    }

    // === 複数回の変換サイクルテスト ===

    #[test]
    fn 確定後に再度入力と変換ができる() {
        let mut ctx = SekkaContext::new();

        // 第1サイクル: プリエディットに置かれるだけでコミットされない
        ctx.process_key('a', false);
        ctx.process_key('\0', true);
        assert!(ctx.poll_output().is_none());
        assert_eq!(ctx.get_preedit(), "あ");

        // 次の文字入力でフラッシュされ、新しいローマ字入力が始まる（D-12）
        ctx.process_key('i', false);
        let out1 = ctx.poll_output();
        assert_eq!(out1, Some("あ".to_string()));
        assert_eq!(ctx.get_preedit(), "i");

        // 第2サイクル
        ctx.process_key('\0', true);
        assert!(ctx.poll_output().is_none());
        assert_eq!(ctx.get_preedit(), "い");
    }

    #[test]
    fn キャンセル後に再変換できる() {
        let mut ctx = SekkaContext::new();
        確定して選び直す(&mut ctx, "ka");
        assert_eq!(ctx.state(), ConversionState::Selecting);

        ctx.cancel();
        assert_eq!(ctx.state(), ConversionState::Input);

        // 取消後に新しく入力すると、取消でプリエディットに戻っていた語がフラッシュされ
        // （D-12）、通常どおり新しい変換ができる
        ctx.process_key('i', false);
        assert!(ctx.poll_output().is_some());

        let consumed = ctx.process_key('\0', true);
        assert!(consumed);
        assert!(ctx.poll_output().is_none());
        assert_eq!(ctx.get_preedit(), "い");
    }

    // === プリエディット更新テスト ===

    #[test]
    fn 候補選択時にプリエディットが更新される() {
        let mut ctx = SekkaContext::new();
        let mut dict = MockDictionary::new();
        dict.add_entry("か", "蚊");
        dict.add_entry("か", "火");
        ctx.add_dictionary(Arc::new(dict));

        確定して選び直す(&mut ctx, "Ka");
        assert_eq!(ctx.state(), ConversionState::Selecting);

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

    // === 即確定・選び直し・取消テスト（D-04/D-06/D-08） ===

    #[test]
    fn 確定直後の再ctrl_jで選び直しモードに入る() {
        let mut ctx = SekkaContext::new();
        ctx.process_key('K', false);
        ctx.process_key('a', false);
        let consumed = ctx.process_key('\0', true);
        assert!(consumed);
        assert!(ctx.poll_output().is_none());

        let entered = ctx.process_key('\0', true);
        assert!(entered);
        assert_eq!(ctx.state(), ConversionState::Selecting);
        assert_eq!(ctx.get_candidate_index(), 0);
        assert_eq!(ctx.get_preedit(), "か");
        // 選び直しの入口ではコミットが一切発生しない（D-18第1段）
        assert!(ctx.poll_output().is_none());
    }

    #[test]
    fn 選び直しに入っても複数文字の確定語はコミットされない() {
        let mut ctx = SekkaContext::new();
        let mut dict = MockDictionary::new();
        dict.add_entry("かんじ", "漢字");
        ctx.add_dictionary(Arc::new(dict));

        for ch in "Kanji".chars() {
            ctx.process_key(ch, false);
        }
        ctx.process_key('\0', true);
        assert!(ctx.poll_output().is_none());
        assert_eq!(ctx.get_preedit(), "漢字");

        let entered = ctx.process_key('\0', true);
        assert!(entered);
        assert_eq!(ctx.state(), ConversionState::Selecting);
        // "漢字"のような複数文字の確定語でも、選び直しの入口でコミットは発生しない
        assert!(ctx.poll_output().is_none());
    }

    #[test]
    fn 選び直し中のctrl_jは次候補に進む() {
        let mut ctx = SekkaContext::new();
        確定して選び直す(&mut ctx, "Ka");
        assert_eq!(ctx.state(), ConversionState::Selecting);
        assert_eq!(ctx.get_candidate_index(), 0);

        let consumed = ctx.process_key('\0', true);
        assert!(consumed);
        assert_eq!(ctx.state(), ConversionState::Selecting);
        assert_eq!(ctx.get_candidate_index(), 1);
    }

    #[test]
    fn 取消で元の確定語のプリエディットに戻る() {
        let mut ctx = SekkaContext::new();
        let committed = 確定して選び直す(&mut ctx, "Ka");
        assert_eq!(ctx.state(), ConversionState::Selecting);

        // 次候補に進めてから取消しても、元の確定語に戻る
        ctx.next_candidate();
        ctx.cancel();
        assert_eq!(ctx.state(), ConversionState::Input);
        assert_eq!(ctx.get_preedit(), committed);
        assert!(ctx.poll_output().is_none());

        // 取消直後のCtrl-Jで再び選び直せる
        let entered = ctx.process_key('\0', true);
        assert!(entered);
        assert_eq!(ctx.state(), ConversionState::Selecting);
    }

    #[test]
    fn 確定すると直前確定が選んだ候補に更新される() {
        let mut ctx = SekkaContext::new();
        確定して選び直す(&mut ctx, "Ka");
        assert_eq!(ctx.state(), ConversionState::Selecting);

        ctx.next_candidate();
        ctx.confirm();
        assert!(ctx.poll_output().is_none());
        assert_eq!(ctx.get_preedit(), "カ");

        let entered = ctx.process_key('\0', true);
        assert!(entered);
        assert_eq!(ctx.state(), ConversionState::Selecting);
        assert_eq!(ctx.get_candidate_index(), 1);
        assert!(ctx.poll_output().is_none());
    }

    #[test]
    fn 文字入力で直前確定が無効になる() {
        let mut ctx = SekkaContext::new();
        ctx.process_key('a', false);
        ctx.process_key('\0', true);
        ctx.poll_output();
        assert!(ctx.last_commit.is_some());

        ctx.process_key('i', false);
        assert!(ctx.last_commit.is_none());
    }

    #[test]
    fn リセットで直前確定が無効になる() {
        let mut ctx = SekkaContext::new();
        ctx.process_key('a', false);
        ctx.process_key('\0', true);
        ctx.poll_output();
        assert!(ctx.last_commit.is_some());

        ctx.reset();
        // ローマ字バッファも空なので、直前確定が無効なCtrl-Jは消費されない
        let consumed = ctx.process_key('\0', true);
        assert!(!consumed);
    }

    // === 候補の構成と並び（D-07/D-05） ===

    #[test]
    fn 全小文字入力の候補はひらがなから始まり漢字が末尾() {
        let mut ctx = SekkaContext::new();
        let mut dict = MockDictionary::new();
        dict.add_entry("かんじ", "漢字");
        ctx.add_dictionary(Arc::new(dict));

        let committed = 確定して選び直す(&mut ctx, "kanji");
        assert_eq!(committed, "かんじ");

        let displays: Vec<&str> = ctx
            .get_candidates()
            .iter()
            .map(|c| c.display.as_str())
            .collect();
        assert_eq!(
            displays,
            vec!["かんじ", "カンジ", "ｋａｎｊｉ", "kanji", "漢字"]
        );
    }

    #[test]
    fn 大文字ありの候補は漢字から始まり英字が末尾() {
        let mut ctx = SekkaContext::new();
        let mut dict = MockDictionary::new();
        dict.add_entry("かんじ", "漢字");
        dict.add_entry("かんじ", "感じ");
        ctx.add_dictionary(Arc::new(dict));

        let committed = 確定して選び直す(&mut ctx, "Kanji");
        assert_eq!(committed, "漢字");

        let displays: Vec<&str> = ctx
            .get_candidates()
            .iter()
            .map(|c| c.display.as_str())
            .collect();
        assert_eq!(
            displays,
            vec!["漢字", "感じ", "かんじ", "カンジ", "Ｋａｎｊｉ", "Kanji"]
        );
    }

    #[test]
    fn 途中大文字の英字候補は入力どおりの大小文字() {
        let mut ctx = SekkaContext::new();
        let mut dict = MockDictionary::new();
        dict.add_entry("かんj", "感");
        ctx.add_dictionary(Arc::new(dict));

        let committed = 確定して選び直す(&mut ctx, "kanJi");
        assert_eq!(committed, "感じ");

        let displays: Vec<&str> = ctx
            .get_candidates()
            .iter()
            .map(|c| c.display.as_str())
            .collect();
        assert_eq!(
            displays,
            vec!["感じ", "かんじ", "カンジ", "ｋａｎＪｉ", "kanJi"]
        );
    }

    #[test]
    fn 送り仮名マーカーの候補構成() {
        let mut ctx = SekkaContext::new();
        let mut dict = MockDictionary::new();
        dict.add_entry("おこなu", "行");
        ctx.add_dictionary(Arc::new(dict));

        let committed = 確定して選び直す(&mut ctx, "OkonaU");
        assert_eq!(committed, "行う");

        let displays: Vec<&str> = ctx
            .get_candidates()
            .iter()
            .map(|c| c.display.as_str())
            .collect();
        assert_eq!(displays[0], "行う");
        let len = displays.len();
        assert_eq!(&displays[len - 2..], ["ＯｋｏｎａＵ", "OkonaU"]);
    }

    // === D-57/D-59: ローマ字同士のあいまい検索回帰（ROADMAP Background実測） ===

    /// RED target（02.1-02 Task 2）: タイプミス`Nihogno`から`にほんご`の
    /// `日本語`エントリへ到達する回帰テスト。ROADMAP Backgroundが実測した
    /// 「タイプミスNihogno→二歩（意図した日本語に戻れない）」の再発防止。
    ///
    /// `MockDictionary`が`Dictionary::roman_bucket`をオーバーライドするまでは
    /// 既定実装（空を返す）のままなので、あいまい検索経路が静かに何も
    /// 検証しなくなり、このテストは失敗する（02.1-01 key_links の警告どおり）。
    #[test]
    fn タイプミスnihognoから日本語に到達する() {
        let mut ctx = SekkaContext::new();
        let mut dict = MockDictionary::new();
        dict.add_entry("にほんご", "日本語");
        ctx.add_dictionary(Arc::new(dict));

        確定して選び直す(&mut ctx, "Nihogno");

        let displays: Vec<&str> = ctx
            .get_candidates()
            .iter()
            .map(|c| c.display.as_str())
            .collect();
        assert!(
            displays.contains(&"日本語"),
            "タイプミスNihognoの候補列に日本語が含まれるはず: {:?}",
            displays
        );
    }

    // === 実SKK-JISYO.L構成の回帰テスト（G-01.1-6a / G-01.1-6b） ===

    /// SKK-JISYO.L の実データ構成を再現したモック辞書
    ///
    /// 送りあり動詞は活用語尾の子音ごとに別キーを持ち、送りなし読みキーとは
    /// 別エントリである。実SKK-JISYO.Lを直接確認して構成した
    /// （.planning/debug/g-01.1-6a-candidate-dedup.md、
    /// .planning/debug/g-01.1-6b-kanji-ranking.md）。
    fn 実辞書構成のモック辞書() -> MockDictionary {
        let mut dict = MockDictionary::new();
        // 「行う」8キー（活用語尾の子音ごと）。w/u/iのみ「行な」も持つ
        dict.add_entry("おこなw", "行");
        dict.add_entry("おこなw", "行な");
        dict.add_entry("おこなu", "行");
        dict.add_entry("おこなu", "行な");
        dict.add_entry("おこなi", "行");
        dict.add_entry("おこなi", "行な");
        dict.add_entry("おこなt", "行");
        dict.add_entry("おこなo", "行");
        dict.add_entry("おこなh", "行");
        dict.add_entry("おこなe", "行");
        dict.add_entry("おこなc", "行");
        // 「おこない」は送りなし読みキー（別エントリ）
        dict.add_entry("おこない", "行い");
        dict.add_entry("おこない", "行ない");
        // 送りありキー「かんj」（感のみ）と、無関係な送りなし名詞キー「かん」
        // （先頭は缶。実SKK-JISYO.Lの かん /缶/勘;山勘/間/感/観/.../ を再現し、
        // 4番目に感を含む点も込みで実データ構成とする）
        dict.add_entry("かんj", "感");
        for word in ["缶", "勘", "間", "感", "観"] {
            dict.add_entry("かん", word);
        }
        dict.add_entry("かんじ", "漢字");
        dict.add_entry("かんじ", "幹事");
        dict
    }

    #[test]
    fn 送りあり変換は送りありキーの候補を第1候補にする() {
        let mut ctx = SekkaContext::new();
        ctx.add_dictionary(Arc::new(実辞書構成のモック辞書()));

        let committed = 確定して選び直す(&mut ctx, "kanJi");
        assert_eq!(committed, "感じ");

        let displays: Vec<&str> = ctx
            .get_candidates()
            .iter()
            .map(|c| c.display.as_str())
            .collect();
        assert_eq!(
            displays,
            vec!["感じ", "かんじ", "カンジ", "ｋａｎＪｉ", "kanJi"]
        );
    }

    #[test]
    fn 送りあり変換に送りなし読みキーの候補が混入しない() {
        let mut ctx = SekkaContext::new();
        ctx.add_dictionary(Arc::new(実辞書構成のモック辞書()));

        確定して選び直す(&mut ctx, "kanJi");

        let displays: Vec<&str> = ctx
            .get_candidates()
            .iter()
            .map(|c| c.display.as_str())
            .collect();
        for forbidden in ["缶じ", "勘じ", "間じ", "観じ", "漢字じ", "幹事じ"] {
            assert!(
                !displays.contains(&forbidden),
                "{} が混入している: {:?}",
                forbidden,
                displays
            );
        }
    }

    /// D-74: 送りあり変換（`KanJi`）はあいまい検索を一切行わないため、
    /// かん由来の候補（缶/勘/間/感/観）が1件も現れない。既存の
    /// `送りあり変換に送りなし読みキーの候補が混入しない`は「じ」付加後の
    /// 表記だけを確認しているのに対し、本テストはD-74の早期returnによって
    /// バケット探索自体が一度も走らないことを、かんの素の表記でも確認する。
    #[test]
    fn 送りあり変換はかん由来の候補が一切現れない() {
        let mut ctx = SekkaContext::new();
        ctx.add_dictionary(Arc::new(実辞書構成のモック辞書()));

        確定して選び直す(&mut ctx, "KanJi");

        let displays: Vec<&str> = ctx
            .get_candidates()
            .iter()
            .map(|c| c.display.as_str())
            .collect();
        for forbidden in ["缶", "勘", "間", "感", "観"] {
            assert!(
                !displays.contains(&forbidden),
                "{} が混入している（D-74違反）: {:?}",
                forbidden,
                displays
            );
        }
    }

    #[test]
    fn 送りなし変換に送りありキーの候補が混入しない() {
        // D-77: 「行い」（おこない、正準ローマ字okonai）は本テストの旧版では
        // 閾値0.8のかな同士あいまい検索で候補に含まれていたが、ローマ字同士・
        // 閾値0.94（本家準拠）では jaro_winkler("okonau", "okonai") = 0.9333...
        // （実測値）が0.94未満のため候補から消える。「送りありキーが混入しない」
        // という本テストの核心（おこなw/u/i/t/o/h/e/cはASCII英字末尾で索引から
        // 除外されているため決して候補化されない）は変わらないので、その
        // アサーションだけを残す。
        let mut ctx = SekkaContext::new();
        ctx.add_dictionary(Arc::new(実辞書構成のモック辞書()));

        確定して選び直す(&mut ctx, "Okonau");

        let displays: Vec<&str> = ctx
            .get_candidates()
            .iter()
            .map(|c| c.display.as_str())
            .collect();
        assert!(!displays.contains(&"行"));
        assert!(!displays.contains(&"行な"));
    }

    #[test]
    fn 実辞書構成でも候補表記が重複しない() {
        let mut ctx = SekkaContext::new();
        ctx.add_dictionary(Arc::new(実辞書構成のモック辞書()));

        let committed = 確定して選び直す(&mut ctx, "OkonaU");
        assert_eq!(committed, "行う");

        let displays: Vec<&str> = ctx
            .get_candidates()
            .iter()
            .map(|c| c.display.as_str())
            .collect();
        assert_eq!(
            displays,
            vec![
                "行う",
                "行なう",
                "おこなう",
                "オコナウ",
                "ＯｋｏｎａＵ",
                "OkonaU"
            ]
        );
    }

    #[test]
    fn 複数辞書に同じ表記があっても候補は1件になる() {
        let mut ctx = SekkaContext::new();
        ctx.add_dictionary(Arc::new(実辞書構成のモック辞書()));
        // マスター辞書に加え、同じ表記「行」を持つユーザー辞書相当のもう1つの辞書
        let mut dict2 = MockDictionary::new();
        dict2.add_entry("おこなu", "行");
        ctx.add_dictionary(Arc::new(dict2));

        let committed = 確定して選び直す(&mut ctx, "OkonaU");
        assert_eq!(committed, "行う");

        let displays: Vec<&str> = ctx
            .get_candidates()
            .iter()
            .map(|c| c.display.as_str())
            .collect();
        assert_eq!(
            displays,
            vec![
                "行う",
                "行なう",
                "おこなう",
                "オコナウ",
                "ＯｋｏｎａＵ",
                "OkonaU"
            ]
        );
    }

    #[test]
    fn 重複除去では頻度とスコアの高い方の値が残る() {
        let mut ctx = SekkaContext::new();
        let mut dict1 = MockDictionary::new();
        dict1.add_entry("かんj", "感");
        ctx.add_dictionary(Arc::new(dict1));
        let mut dict2 = MockDictionary::new();
        dict2.add_entry_with_frequency("かんj", "感", 7);
        ctx.add_dictionary(Arc::new(dict2));

        確定して選び直す(&mut ctx, "kanJi");

        let matches: Vec<&Candidate> = ctx
            .get_candidates()
            .iter()
            .filter(|c| c.display == "感じ")
            .collect();
        assert_eq!(matches.len(), 1);
        assert_eq!(matches[0].frequency, 7);
        assert_eq!(matches[0].score, 1.0);
    }

    #[test]
    fn 実辞書構成でも必須フォールバック4件が先頭10件に入る() {
        let mut ctx = SekkaContext::new();
        ctx.add_dictionary(Arc::new(実辞書構成のモック辞書()));

        確定して選び直す(&mut ctx, "OkonaU");

        let displays: Vec<&str> = ctx
            .get_candidates()
            .iter()
            .take(10)
            .map(|c| c.display.as_str())
            .collect();
        for fallback in ["おこなう", "オコナウ", "ＯｋｏｎａＵ", "OkonaU"] {
            assert!(
                displays.contains(&fallback),
                "{} が先頭10件に見つからない: {:?}",
                fallback,
                displays
            );
        }
    }

    #[test]
    fn 実辞書に近い構成での分岐2と分岐5の候補列固定() {
        // ディスパッチャ導入前の分岐2（先頭大文字・送り仮名マーカー）と
        // 分岐5（全小文字）の候補列を、実辞書に近い構成（複数辞書キー・
        // あいまい検索混入込み）で順序込みに固定する（Task 2 のディスパッチャ
        // 導入前後で1件も変わらないことを保証するcharacterization test、D-24）。
        //
        // D-77（02.1-02 Task 2の実測）: 「缶/勘/間/感/観」（かん、正準ローマ字
        // "kan"、3文字）は旧版ではかな同士あいまい検索（閾値0.8）で候補に
        // 含まれていたが、ローマ字同士・長さ差足切り（min/max >= 0.70）では
        // roman_index::length_ok(5, 3) = (100*3=300) < (70*5=350) で長さ差
        // 足切りにより落ちる（クエリ"kanji"は5文字、"かん"のローマ字は3文字）。
        //
        // 03.1-02（本プラン、D-89②実測記録）: SymSpell経路2
        // （`symspell::delete_variants("かんじ")`の1つ「かん」が実在の辞書キー
        // にヒット、距離1）により「缶/勘/間/感/観」がtier1候補として復活した。
        // D-77がローマ字同士のJW（tier2）で落としたのと同じ語group_rankが、
        // かな同士の編集距離を見るSymSpell（tier1）では本家準拠で拾われる
        // ためで、本家`sekka-symspell-search`の経路2をMockDictionaryが
        // 忠実にexerciseした結果である（RESEARCH.md Pitfall 1が予測した
        // とおり）。第1候補（先頭要素、kanji→「かんじ」/Kanji→「漢字」)は
        // どちらも変わっていないため、期待値の更新のみで対応する（D-89③:
        // 第1候補が変わった場合のみユーザーに相談する。ここでは非該当）。
        // 実測値は`cargo test`の実際の出力をそのまま採用した（推測で書かない）。

        // 分岐5: 全小文字（かんじ に 漢字/幹事 の2件＋SymSpell経路2由来のかん5件）
        let mut ctx_kanji = SekkaContext::new();
        ctx_kanji.add_dictionary(Arc::new(実辞書構成のモック辞書()));
        確定して選び直す(&mut ctx_kanji, "kanji");
        let displays_kanji: Vec<&str> = ctx_kanji
            .get_candidates()
            .iter()
            .map(|c| c.display.as_str())
            .collect();
        assert_eq!(
            displays_kanji,
            vec![
                "かんじ",
                "カンジ",
                "ｋａｎｊｉ",
                "kanji",
                "漢字",
                "幹事",
                "缶",
                "勘",
                "間",
                "感",
                "観"
            ]
        );

        // 分岐2: 先頭大文字（同じくSymSpell経路2由来のかん5件が辞書グループ
        // 内でtier0の漢字/幹事の直後・フォールバック候補群の手前に入る）
        let mut ctx_kanji_upper = SekkaContext::new();
        ctx_kanji_upper.add_dictionary(Arc::new(実辞書構成のモック辞書()));
        確定して選び直す(&mut ctx_kanji_upper, "Kanji");
        let displays_kanji_upper: Vec<&str> = ctx_kanji_upper
            .get_candidates()
            .iter()
            .map(|c| c.display.as_str())
            .collect();
        assert_eq!(
            displays_kanji_upper,
            vec![
                "漢字",
                "幹事",
                "缶",
                "勘",
                "間",
                "感",
                "観",
                "かんじ",
                "カンジ",
                "Ｋａｎｊｉ",
                "Kanji"
            ]
        );

        // 分岐2: 送り仮名マーカー（おこなw/u系の複数キーとあいまい検索が絡む
        // 最も列が長いケース）
        let mut ctx_okona = SekkaContext::new();
        ctx_okona.add_dictionary(Arc::new(実辞書構成のモック辞書()));
        確定して選び直す(&mut ctx_okona, "OkonaU");
        let displays_okona: Vec<&str> = ctx_okona
            .get_candidates()
            .iter()
            .map(|c| c.display.as_str())
            .collect();
        assert_eq!(
            displays_okona,
            vec![
                "行う",
                "行なう",
                "おこなう",
                "オコナウ",
                "ＯｋｏｎａＵ",
                "OkonaU"
            ]
        );
    }

    // === SymSpell tier1（03.1-01、経路4のみ） ===

    /// D-82の根本原因を解消する一本道: 実フォーマットの辞書ファイルを
    /// `write_dict`で書き、`ImmutableFileDict::open`でmmapし、`SekkaContext`
    /// 越しに`Konnitiha`（かな変換結果「こんいちは」）を打つと、SymSpell経路4
    /// （削除バリアント「こんちは」を共有）で「こんにちは」を引き当て、tier1
    /// 候補として積み、第1候補「今日は」に到達する（`cargo test --lib
    /// 訓令式Konnitiha`で単体実行できる名前にする）。
    #[test]
    fn 訓令式Konnitihaが実辞書フォーマット経由で今日はになる() {
        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let mut entries: BTreeMap<String, Vec<DictEntry>> = BTreeMap::new();
        entries.insert("こんにちは".to_string(), vec![DictEntry::new("今日は")]);
        let path = tmp.path().join("test.dict");
        dict_format::write_dict(&path, &entries).expect("write_dictに失敗");
        let dict = ImmutableFileDict::open(&path).expect("辞書のオープンに失敗");

        let mut ctx = SekkaContext::new();
        ctx.add_dictionary(Arc::new(dict));

        let committed = 確定して選び直す(&mut ctx, "Konnitiha");
        assert_eq!(committed, "今日は");
    }

    /// D-74: 送りあり変換（`okuri_romaji`が非空）ではSymSpell層が一切走らない
    /// （既存の早期returnより後ろに挿入されているため）。同じ「こんにちは」
    /// 辞書に対し`okuri_romaji`を非空にして`lookup_dictionary`を直接呼ぶと、
    /// 完全一致もSymSpellも一切走らず候補が空になることを確認する。
    #[test]
    fn 送りあり変換ではsymspell層が走らない() {
        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let mut entries: BTreeMap<String, Vec<DictEntry>> = BTreeMap::new();
        entries.insert("こんにちは".to_string(), vec![DictEntry::new("今日は")]);
        let path = tmp.path().join("test.dict");
        dict_format::write_dict(&path, &entries).expect("write_dictに失敗");
        let dict = ImmutableFileDict::open(&path).expect("辞書のオープンに失敗");

        let mut ctx = SekkaContext::new();
        ctx.add_dictionary(Arc::new(dict));

        let candidates = ctx.lookup_dictionary("konnitiha", "こんいちは", "", "a");
        assert!(
            candidates.is_empty(),
            "送りあり変換ではSymSpellが走らずcandidatesは空のはず: {:?}",
            candidates.iter().map(|c| &c.display).collect::<Vec<_>>()
        );
    }

    // === SymSpell 4経路と本家準拠ソート（03.1-02） ===
    //
    // ローマ字クエリには常に"zzz"を使う。BTreeMap::range("zz"..)は辞書索引の
    // すべての正準ヘボンローマ字（アルファベット小文字先頭）より辞書順で
    // 後ろになるため、`roman_index::query_prefix`によるローマ字あいまい検索
    // （tier2）は必ず空バケットを返し、SymSpell（tier1）の検証をローマ字層の
    // 混入なしに行える。

    /// 経路2: `stem_kana`の削除バリアントが辞書キーそのもの（距離1固定）。
    /// クエリ「かんじ」の削除バリアント「かん」が辞書キーそのものなので、
    /// 索引ヒットの再検算を経ずに距離1として拾われる。
    #[test]
    fn symspell経路2_クエリの削除バリアントが辞書キーのとき距離1で拾う() {
        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let mut entries: BTreeMap<String, Vec<DictEntry>> = BTreeMap::new();
        entries.insert("かん".to_string(), vec![DictEntry::new("缶")]);
        let path = tmp.path().join("test.dict");
        dict_format::write_dict(&path, &entries).expect("write_dictに失敗");
        let dict = ImmutableFileDict::open(&path).expect("辞書のオープンに失敗");

        let mut ctx = SekkaContext::new();
        ctx.add_dictionary(Arc::new(dict));

        let candidates = ctx.lookup_dictionary("zzz", "かんじ", "", "");
        let displays: Vec<&str> = candidates.iter().map(|c| c.display.as_str()).collect();
        assert_eq!(
            displays,
            vec!["缶"],
            "経路2（削除バリアントが辞書キーそのもの）で距離1として拾われるはず: {:?}",
            displays
        );
    }

    /// 経路3: `stem_kana`自身が「誰かの削除バリアント」として索引にヒット
    /// （辞書キーがクエリより1文字長いケース）。クエリ「とうきょ」に対し
    /// 辞書キー「とうきょう」が索引経由で拾われる。
    #[test]
    fn symspell経路3_辞書キーが1文字長いとき索引経由で拾う() {
        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let mut entries: BTreeMap<String, Vec<DictEntry>> = BTreeMap::new();
        entries.insert("とうきょう".to_string(), vec![DictEntry::new("東京")]);
        let path = tmp.path().join("test.dict");
        dict_format::write_dict(&path, &entries).expect("write_dictに失敗");
        let dict = ImmutableFileDict::open(&path).expect("辞書のオープンに失敗");

        let mut ctx = SekkaContext::new();
        ctx.add_dictionary(Arc::new(dict));

        let candidates = ctx.lookup_dictionary("zzz", "とうきょ", "", "");
        let displays: Vec<&str> = candidates.iter().map(|c| c.display.as_str()).collect();
        assert_eq!(
            displays,
            vec!["東京"],
            "経路3（クエリが索引にヒット）で拾われるはず: {:?}",
            displays
        );
    }

    /// 経路4: `stem_kana`の削除バリアントが索引にヒット（置換のケース）。
    /// クエリ「かんじ」と辞書キー「かんj」は削除バリアント「かん」を共有する。
    #[test]
    fn symspell経路4_一文字置換のとき索引経由で拾う() {
        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let mut entries: BTreeMap<String, Vec<DictEntry>> = BTreeMap::new();
        entries.insert("かんj".to_string(), vec![DictEntry::new("感")]);
        let path = tmp.path().join("test.dict");
        dict_format::write_dict(&path, &entries).expect("write_dictに失敗");
        let dict = ImmutableFileDict::open(&path).expect("辞書のオープンに失敗");

        let mut ctx = SekkaContext::new();
        ctx.add_dictionary(Arc::new(dict));

        let candidates = ctx.lookup_dictionary("zzz", "かんじ", "", "");
        let displays: Vec<&str> = candidates.iter().map(|c| c.display.as_str()).collect();
        assert_eq!(
            displays,
            vec!["感"],
            "経路4（削除バリアントが索引にヒット、置換）で拾われるはず: {:?}",
            displays
        );
    }

    /// 転置は索引に当たるが編集距離が2のため採用されない。クエリ「あいう」と
    /// 辞書キー「あうい」は削除バリアント「あい」「あう」を共有し索引には
    /// 当たるが、`strsim::levenshtein`の再検算で距離2と判定され落ちる。
    #[test]
    fn symspell距離2のキーは拾わない() {
        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let mut entries: BTreeMap<String, Vec<DictEntry>> = BTreeMap::new();
        entries.insert("あうい".to_string(), vec![DictEntry::new("試")]);
        let path = tmp.path().join("test.dict");
        dict_format::write_dict(&path, &entries).expect("write_dictに失敗");
        let dict = ImmutableFileDict::open(&path).expect("辞書のオープンに失敗");

        let mut ctx = SekkaContext::new();
        ctx.add_dictionary(Arc::new(dict));

        let candidates = ctx.lookup_dictionary("zzz", "あいう", "", "");
        assert!(
            candidates.is_empty(),
            "距離2のキーは索引に当たっても再検算で落ちるはず: {:?}",
            candidates.iter().map(|c| &c.display).collect::<Vec<_>>()
        );
    }

    /// D-94: 同じ距離（1）の中では送りあり慣習キー（末尾ASCII英字）が
    /// 後回しになる。クエリ「かんじ」に対し、経路2で拾う「かん」（非送り
    /// あり）が、経路4で拾う「かんj」（送りあり）より先に来る。
    #[test]
    fn symspell送りありキーは同距離内で後回しになる() {
        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let mut entries: BTreeMap<String, Vec<DictEntry>> = BTreeMap::new();
        entries.insert("かん".to_string(), vec![DictEntry::new("缶")]);
        entries.insert("かんj".to_string(), vec![DictEntry::new("感")]);
        let path = tmp.path().join("test.dict");
        dict_format::write_dict(&path, &entries).expect("write_dictに失敗");
        let dict = ImmutableFileDict::open(&path).expect("辞書のオープンに失敗");

        let mut ctx = SekkaContext::new();
        ctx.add_dictionary(Arc::new(dict));

        let candidates = ctx.lookup_dictionary("zzz", "かんじ", "", "");
        let displays: Vec<&str> = candidates.iter().map(|c| c.display.as_str()).collect();
        assert_eq!(
            displays,
            vec!["缶", "感"],
            "非送りありキー由来の候補が送りありキー由来より前に来るはず: {:?}",
            displays
        );
    }

    /// D-97: SymSpell層に件数上限を置かない。距離1のキーを10件持つ辞書で
    /// 10件すべてが候補化される。10件は経路4（削除バリアント「い」を共有）
    /// 経由でクエリ「あい」から距離1として拾われる。
    #[test]
    fn symspell件数上限を置かない() {
        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let mut entries: BTreeMap<String, Vec<DictEntry>> = BTreeMap::new();
        let first_chars = ["い", "う", "え", "お", "か", "き", "く", "け", "こ", "さ"];
        for c in first_chars.iter() {
            let key = format!("{}い", c);
            let display = format!("{}い_候補", c);
            entries.insert(key, vec![DictEntry::new(display)]);
        }
        let path = tmp.path().join("test.dict");
        dict_format::write_dict(&path, &entries).expect("write_dictに失敗");
        let dict = ImmutableFileDict::open(&path).expect("辞書のオープンに失敗");

        let mut ctx = SekkaContext::new();
        ctx.add_dictionary(Arc::new(dict));

        let candidates = ctx.lookup_dictionary("zzz", "あい", "", "");
        assert_eq!(
            candidates.len(),
            10,
            "距離1の10件すべてが上限なしで候補化されるはず: {:?}",
            candidates.iter().map(|c| &c.display).collect::<Vec<_>>()
        );
    }

    /// 決定性: 同じ辞書・同じ入力で`lookup_dictionary`を2回呼んでも、
    /// SymSpell由来の候補列が完全に同じ並びで返る。
    #[test]
    fn symspellの並びが決定的である() {
        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let mut entries: BTreeMap<String, Vec<DictEntry>> = BTreeMap::new();
        entries.insert("かん".to_string(), vec![DictEntry::new("缶")]);
        entries.insert("かんj".to_string(), vec![DictEntry::new("感")]);
        entries.insert("かんじゃ".to_string(), vec![DictEntry::new("患者")]);
        let path = tmp.path().join("test.dict");
        dict_format::write_dict(&path, &entries).expect("write_dictに失敗");
        let dict = ImmutableFileDict::open(&path).expect("辞書のオープンに失敗");

        let mut ctx = SekkaContext::new();
        ctx.add_dictionary(Arc::new(dict));

        let displays_of = |ctx: &SekkaContext| -> Vec<String> {
            ctx.lookup_dictionary("zzz", "かんじ", "", "")
                .iter()
                .map(|c| c.display.clone())
                .collect()
        };

        let first = displays_of(&ctx);
        let second = displays_of(&ctx);
        assert_eq!(
            first, second,
            "同じ入力で2回引くと完全に同じ並びが返るはず: {:?} vs {:?}",
            first, second
        );
    }

    // === 記号分岐（分岐6、D-22〜D-25） ===

    #[test]
    fn ドット記号はCtrl_Jで辞書の記号候補列になる() {
        // トレーサ: 「.」を打ってCtrl-Jを押すと辞書キー「.」が引かれ、本家
        // emacs/sekka-tests.el:686と同じ6件・同じ並びの候補が出る道を、
        // キー受理（is_romaji_char）→ディスパッチャ（classify_input_shape）→
        // 完全一致辞書引き（build_symbol_candidates/lookup_dictionary_exact）
        // まで端から端まで踏む。
        let mut ctx = SekkaContext::new();
        let mut dict = MockDictionary::new();
        dict.add_entry(".", "．");
        dict.add_entry(".", "・");
        dict.add_entry(".", "。");
        dict.add_entry(".", "…");
        ctx.add_dictionary(Arc::new(dict));

        let committed = 確定して選び直す(&mut ctx, ".");
        assert_eq!(committed, "．");

        let displays: Vec<&str> = ctx
            .get_candidates()
            .iter()
            .map(|c| c.display.as_str())
            .collect();
        assert_eq!(displays, vec!["．", "・", "。", "…", "．", "."]);
    }

    #[test]
    fn カンマ記号はCtrl_Jで辞書の記号候補列になる() {
        let mut ctx = SekkaContext::new();
        let mut dict = MockDictionary::new();
        dict.add_entry(",", "，");
        dict.add_entry(",", "、");
        ctx.add_dictionary(Arc::new(dict));

        let committed = 確定して選び直す(&mut ctx, ",");
        assert_eq!(committed, "，");

        let displays: Vec<&str> = ctx
            .get_candidates()
            .iter()
            .map(|c| c.display.as_str())
            .collect();
        assert_eq!(displays, vec!["，", "、", "，", ","]);
    }

    #[test]
    fn 混在バッファはひらがな候補を出さずに記号分岐に落ちる() {
        // D-26: "nihongodesu."はis_strictly_convertibleがfalseを返すため
        // 分岐6（記号）に落ち、完全一致辞書引きがミスして全角/半角英字候補
        // だけになる。「にほんごです.」というひらがな候補は出ない
        // （辞書には何も登録しない＝キー自体が存在しなくても検証できる）。
        let mut ctx = SekkaContext::new();

        let committed = 確定して選び直す(&mut ctx, "nihongodesu.");
        assert_eq!(committed, "ｎｉｈｏｎｇｏｄｅｓｕ．");

        let displays: Vec<&str> = ctx
            .get_candidates()
            .iter()
            .map(|c| c.display.as_str())
            .collect();
        assert_eq!(displays, vec!["ｎｉｈｏｎｇｏｄｅｓｕ．", "nihongodesu."]);
    }

    #[test]
    fn 記号分岐はあいまい検索を行わない() {
        // D-23: 分岐6（記号）は完全一致のみ。キー「.」の完全一致候補群に
        // 加え、あいまい一致しうる別キー（1文字違いの「!」、どちらも
        // D-20の受け入れ記号）を辞書に入れても、その値は候補に混入しない。
        let mut ctx = SekkaContext::new();
        let mut dict = MockDictionary::new();
        dict.add_entry(".", "．");
        dict.add_entry(".", "・");
        dict.add_entry(".", "。");
        dict.add_entry(".", "…");
        dict.add_entry("!", "。"); // あいまい一致しうる別キー
        ctx.add_dictionary(Arc::new(dict));

        確定して選び直す(&mut ctx, ".");

        let displays: Vec<&str> = ctx
            .get_candidates()
            .iter()
            .map(|c| c.display.as_str())
            .collect();
        assert_eq!(
            displays,
            vec!["．", "・", "。", "…", "．", "."],
            "キー.の完全一致ぶん(4件)+英字2件の合計6件だけのはず: {:?}",
            displays
        );
    }

    // === 数字のみ分岐（分岐3、D-21） ===

    #[test]
    fn 数字のみはCtrl_Jで4件固定の候補になる() {
        // D-21/Pitfall 6: 辞書は一切引かない。候補は#1（全角）→素の半角→
        // #2（各桁漢数字）→#3（位取り漢数字）の4件ちょうど（全角/半角英字候補は
        // 足さない。本家emacs/sekka-henkan.el:273-279と同じ非対称）。
        let mut ctx = SekkaContext::new();
        let committed = 確定して選び直す(&mut ctx, "2023");
        assert_eq!(committed, "２０２３");

        let displays: Vec<&str> = ctx
            .get_candidates()
            .iter()
            .map(|c| c.display.as_str())
            .collect();
        assert_eq!(
            displays,
            vec!["２０２３", "2023", "二〇二三", "二千二十三"],
            "件数はちょうど4のはず（全角/半角英字候補が混ざっていない）: {:?}",
            displays
        );
    }

    #[test]
    fn 大文字を含む数字始まり入力は分岐2に入る() {
        // RESEARCH.md Pitfall 1: "2023Nen"は大文字を含むためCaseBased（分岐2）に
        // 入り、数字分岐には入らない。辞書引き＋かな候補＋英字候補の従来構成になる。
        assert_eq!(
            classify_input_shape("2023Nen"),
            InputShape::CaseBased,
            "大文字を含む数字始まり入力はCaseBasedのはず"
        );

        let mut ctx = SekkaContext::new();
        確定して選び直す(&mut ctx, "2023Nen");
        let displays: Vec<&str> = ctx
            .get_candidates()
            .iter()
            .map(|c| c.display.as_str())
            .collect();
        assert!(
            displays.contains(&"2023ねん"),
            "分岐2は辞書に一致がなければひらがな候補（読みそのまま）を出すはず: {:?}",
            displays
        );
        assert!(
            displays.contains(&"2023Nen"),
            "分岐2は半角英字候補（入力どおりの大小文字）を出すはず: {:?}",
            displays
        );
    }

    // === 数字で始まる分岐（分岐4、D-21） ===

    #[test]
    fn replace_digit_runs_with_hashは数字の並びを出現順に抜き出しハッシュへ置換する() {
        assert_eq!(
            replace_digit_runs_with_hash("2023nen"),
            ("#nen".to_string(), vec!["2023".to_string()])
        );
        assert_eq!(
            replace_digit_runs_with_hash("12;34"),
            ("#;#".to_string(), vec!["12".to_string(), "34".to_string()])
        );
    }

    #[test]
    fn substitute_sharp_markersは個数が一致しなければnoneを返す() {
        // "#3年"は#が1個、num_runsも1個なので一致する
        assert_eq!(
            substitute_sharp_markers("#3年", &["2023".to_string()]),
            Some("二千二十三年".to_string())
        );
        // "#3年#3月"は#が2個、num_runsは1個なので個数不一致でNone（候補ごと落とす）
        assert_eq!(
            substitute_sharp_markers("#3年#3月", &["2023".to_string()]),
            None
        );
        // 出現順の対応: #1と#2が別々の数字列に対応する（タイプ値ではなく位置で対応）
        assert_eq!(
            substitute_sharp_markers("#1年#2月", &["12".to_string(), "34".to_string()]),
            Some("１２年三四月".to_string())
        );
    }

    #[test]
    fn 数字で始まる語はハッシュ置換辞書引きであいまい検索を含めて変換される() {
        // D-23【訂正】: 分岐4は本家sekka-henkan--okuri-nashi-and-numberが
        // sekka-henkan--okuri-nashiを再利用しているため、完全一致に加えて
        // あいまい検索も流れる。#ねんを含む読みキーに#0/#1/#2/#3すべてが
        // 実在する辞書構成を模して固定する。
        let mut ctx = SekkaContext::new();
        let mut dict = MockDictionary::new();
        dict.add_entry("#ねん", "#3年");
        dict.add_entry("#ねん", "#1年");
        // #を2個含む語: 数字列1個の入力(2023nen)の候補列には現れないはず
        dict.add_entry("#ねん", "#3年#3月");
        ctx.add_dictionary(Arc::new(dict));

        確定して選び直す(&mut ctx, "2023nen");
        let displays: Vec<&str> = ctx
            .get_candidates()
            .iter()
            .map(|c| c.display.as_str())
            .collect();
        assert_eq!(
            displays,
            vec!["二千二十三年", "２０２３年", "２０２３ｎｅｎ", "2023nen"],
            "先頭が二千二十三年、2番目が２０２３年、末尾2件が全角/半角英字のはず: {:?}",
            displays
        );
    }

    #[test]
    fn 数字列が2個ある入力では2個マーカーの語も候補に残る() {
        // 位置ベース対応の確認: "12;34"はnum_runsが2個（["12","34"]）なので、
        // #を2個含む辞書語（"#1年#2月"）が個数一致で候補に残る。
        let mut ctx = SekkaContext::new();
        let mut dict = MockDictionary::new();
        dict.add_entry("#;#", "#1年#2月");
        ctx.add_dictionary(Arc::new(dict));

        確定して選び直す(&mut ctx, "12;34");
        let displays: Vec<&str> = ctx
            .get_candidates()
            .iter()
            .map(|c| c.display.as_str())
            .collect();
        assert!(
            displays.contains(&"１２年三四月"),
            "#1年#2月は位置ベースで#1→12、#2→34に対応するはず: {:?}",
            displays
        );
    }

    #[test]
    fn 辞書に一致がない大文字入力はひらがなが第1候補() {
        let mut ctx = SekkaContext::new();
        let committed = 確定して選び直す(&mut ctx, "Kanji");
        assert_eq!(committed, "かんじ");

        let displays: Vec<&str> = ctx
            .get_candidates()
            .iter()
            .map(|c| c.display.as_str())
            .collect();
        assert_eq!(displays, vec!["かんじ", "カンジ", "Ｋａｎｊｉ", "Kanji"]);
    }

    #[test]
    fn 辞書由来のカタカナ語は生成したひらがなより前() {
        let mut ctx = SekkaContext::new();
        let mut dict = MockDictionary::new();
        dict.add_entry("かんじ", "カンジ");
        ctx.add_dictionary(Arc::new(dict));

        確定して選び直す(&mut ctx, "Kanji");

        let candidates = ctx.get_candidates();
        assert_eq!(candidates[0].display, "カンジ");
        assert_eq!(candidates[0].kind, CandidateKind::Kanji);
        assert_eq!(candidates[1].display, "かんじ");
        assert_eq!(candidates[1].kind, CandidateKind::Hiragana);
    }

    // === 選び直し中の直接切替（D-09） ===

    #[test]
    fn 直接切替で各種類の先頭候補に移る() {
        let mut ctx = SekkaContext::new();
        let mut dict = MockDictionary::new();
        dict.add_entry("かんじ", "漢字");
        dict.add_entry("かんじ", "感じ");
        ctx.add_dictionary(Arc::new(dict));

        確定して選び直す(&mut ctx, "Kanji");
        assert_eq!(ctx.get_candidate_index(), 0);

        // 候補順: 漢字(0), 感じ(1), かんじ(2), カンジ(3), Ｋａｎｊｉ(4), Kanji(5)
        assert!(ctx.select_hankaku());
        assert_eq!(ctx.get_candidate_index(), 5);
        assert_eq!(ctx.get_preedit(), "Kanji");

        assert!(ctx.select_zenkaku());
        assert_eq!(ctx.get_candidate_index(), 4);
        assert_eq!(ctx.get_preedit(), "Ｋａｎｊｉ");

        assert!(ctx.select_katakana());
        assert_eq!(ctx.get_candidate_index(), 3);
        assert_eq!(ctx.get_preedit(), "カンジ");

        assert!(ctx.select_hiragana());
        assert_eq!(ctx.get_candidate_index(), 2);
        assert_eq!(ctx.get_preedit(), "かんじ");

        assert!(ctx.select_kanji());
        assert_eq!(ctx.get_candidate_index(), 0);
        assert_eq!(ctx.get_preedit(), "漢字");
    }

    #[test]
    fn 全小文字でselect_kanjiは末尾の漢字候補に移る() {
        let mut ctx = SekkaContext::new();
        let mut dict = MockDictionary::new();
        dict.add_entry("かんじ", "漢字");
        ctx.add_dictionary(Arc::new(dict));

        確定して選び直す(&mut ctx, "kanji");

        // 候補順: かんじ(0), カンジ(1), ｋａｎｊｉ(2), kanji(3), 漢字(4)
        assert!(ctx.select_kanji());
        assert_eq!(ctx.get_candidate_index(), 4);
        assert_eq!(ctx.get_preedit(), "漢字");
    }

    #[test]
    fn 該当する種類がなければ直接切替は選択を変えない() {
        let mut ctx = SekkaContext::new();
        確定して選び直す(&mut ctx, "Kanji");
        assert_eq!(ctx.get_candidate_index(), 0);

        // 辞書なしなのでKanji/KanjiWithOkuriの候補がない
        let selected = ctx.select_kanji();
        assert!(!selected);
        assert_eq!(ctx.get_candidate_index(), 0);
    }

    #[test]
    fn Input状態では直接切替は何もしない() {
        let mut ctx = SekkaContext::new();
        assert_eq!(ctx.state(), ConversionState::Input);

        assert!(!ctx.select_kanji());
        assert!(!ctx.select_hiragana());
        assert!(!ctx.select_katakana());
        assert!(!ctx.select_hankaku());
        assert!(!ctx.select_zenkaku());
    }

    // === ローマ字のまま確定・BackSpace（D-03） ===

    #[test]
    fn ローマ字のまま確定すると未送信の確定表示候補が先にフラッシュされる() {
        let mut ctx = SekkaContext::new();
        ctx.process_key('a', false);
        ctx.process_key('\0', true);
        assert!(ctx.poll_output().is_none());
        assert!(ctx.last_commit.is_some());

        // 文字入力で未送信の確定表示候補がフラッシュされる（D-12）
        ctx.process_key('k', false);
        assert_eq!(ctx.poll_output(), Some("あ".to_string()));
        assert!(ctx.last_commit.is_none());

        let committed = ctx.commit_raw_romaji();
        assert!(committed);
        assert_eq!(ctx.poll_output(), Some("k".to_string()));
        assert_eq!(ctx.get_preedit(), "");
    }

    #[test]
    fn バックスペースは空バッファで直前の確定表示候補もなければ偽を返す() {
        let mut ctx = SekkaContext::new();
        assert!(!ctx.backspace());
    }

    #[test]
    fn 確定表示状態のバックスペースはフラッシュしてtrueを返す() {
        let mut ctx = SekkaContext::new();
        ctx.process_key('a', false);
        ctx.process_key('\0', true);
        assert!(ctx.poll_output().is_none());
        assert!(ctx.last_commit.is_some());

        // 確定表示状態のBackSpaceはコミットしてから転送される（D-13）
        let flushed = ctx.backspace();
        assert!(flushed);
        assert_eq!(ctx.poll_output(), Some("あ".to_string()));
        assert!(ctx.last_commit.is_none());
    }

    // === 確定表示状態の不変条件と遷移テスト（VALIDATION.md Wave 0 Gaps 1・2） ===

    /// 候補が2件以上ある入力を作るための共通ヘルパー辞書
    fn 候補2件の辞書() -> MockDictionary {
        let mut dict = MockDictionary::new();
        dict.add_entry("か", "蚊");
        dict.add_entry("か", "火");
        dict
    }

    #[test]
    fn 確定表示状態ではローマ字バッファが空である() {
        // convert_and_stage経由（Ctrl-J）
        let mut ctx = SekkaContext::new();
        ctx.process_key('k', false);
        ctx.process_key('a', false);
        ctx.process_key('\0', true);
        assert!(ctx.last_commit.is_some());
        assert!(ctx.romaji_buffer.is_empty());

        // confirm経由（Selecting → Enter）
        let mut ctx2 = SekkaContext::new();
        ctx2.add_dictionary(Arc::new(候補2件の辞書()));
        確定して選び直す(&mut ctx2, "ka");
        assert_eq!(ctx2.state(), ConversionState::Selecting);
        ctx2.confirm();
        assert!(ctx2.last_commit.is_some());
        assert!(ctx2.romaji_buffer.is_empty());

        // cancel経由（Selecting → Esc）
        let mut ctx3 = SekkaContext::new();
        ctx3.add_dictionary(Arc::new(候補2件の辞書()));
        確定して選び直す(&mut ctx3, "ka");
        assert_eq!(ctx3.state(), ConversionState::Selecting);
        ctx3.cancel();
        assert!(ctx3.last_commit.is_some());
        assert!(ctx3.romaji_buffer.is_empty());
    }

    #[test]
    fn ctrl_jの次のキーで語がコミットされる() {
        let mut ctx = SekkaContext::new();
        ctx.process_key('k', false);
        ctx.process_key('a', false);
        ctx.process_key('\0', true);
        assert!(ctx.poll_output().is_none());
        assert_eq!(ctx.get_preedit(), "か");

        let consumed = ctx.process_key('d', false);
        assert!(consumed);
        assert_eq!(ctx.poll_output(), Some("か".to_string()));
        // 2回目のpoll_outputはNone（二重コミットしない）
        assert!(ctx.poll_output().is_none());
        assert_eq!(ctx.get_preedit(), "d");
        assert!(ctx.last_commit.is_none());
    }

    #[test]
    fn 確定表示状態のローマ字確定はバッファが空でも真を返す() {
        let mut ctx = SekkaContext::new();
        ctx.process_key('k', false);
        ctx.process_key('a', false);
        ctx.process_key('\0', true);
        assert!(ctx.poll_output().is_none());

        // Pitfall 1の直接の再発防止: バッファが空でもtrueを返す
        let committed = ctx.commit_raw_romaji();
        assert!(committed);
        assert_eq!(ctx.poll_output(), Some("か".to_string()));
    }

    #[test]
    fn 確定表示状態のバックスペースはバッファが空でも真を返す() {
        let mut ctx = SekkaContext::new();
        ctx.process_key('k', false);
        ctx.process_key('a', false);
        ctx.process_key('\0', true);
        assert!(ctx.poll_output().is_none());

        // Pitfall 1・D-13: バッファが空でもtrueを返し語がコミットされる
        let flushed = ctx.backspace();
        assert!(flushed);
        assert_eq!(ctx.poll_output(), Some("か".to_string()));
    }

    #[test]
    fn ローマ字があるときのバックスペースはコミットしない() {
        let mut ctx = SekkaContext::new();
        ctx.process_key('k', false);
        ctx.process_key('a', false);

        let flushed = ctx.backspace();
        assert!(flushed);
        assert!(ctx.poll_output().is_none());
        assert_eq!(ctx.get_preedit(), "k");
    }

    #[test]
    fn 選び直しに入ってもコミットは発生しない() {
        let mut ctx = SekkaContext::new();
        ctx.process_key('k', false);
        ctx.process_key('a', false);
        ctx.process_key('\0', true);
        assert!(ctx.poll_output().is_none());

        let entered = ctx.process_key('\0', true);
        assert!(entered);
        assert_eq!(ctx.state(), ConversionState::Selecting);
        assert!(ctx.poll_output().is_none());
        assert!(!ctx.get_candidates().is_empty());
    }

    #[test]
    fn 選び直しの確定は確定表示状態に戻るだけでコミットしない() {
        let mut ctx = SekkaContext::new();
        ctx.add_dictionary(Arc::new(候補2件の辞書()));
        確定して選び直す(&mut ctx, "ka");
        assert_eq!(ctx.state(), ConversionState::Selecting);

        ctx.next_candidate();
        let second = ctx.get_preedit().to_string();
        ctx.confirm();
        assert_eq!(ctx.state(), ConversionState::Input);
        assert!(ctx.poll_output().is_none());
        assert_eq!(ctx.get_preedit(), second);
    }

    #[test]
    fn 取消で確定表示状態のプリエディットに戻る() {
        let mut ctx = SekkaContext::new();
        ctx.add_dictionary(Arc::new(候補2件の辞書()));
        let committed = 確定して選び直す(&mut ctx, "ka");
        assert_eq!(ctx.state(), ConversionState::Selecting);

        ctx.next_candidate();
        ctx.cancel();
        assert!(ctx.poll_output().is_none());
        assert_eq!(ctx.get_preedit(), committed);
    }

    #[test]
    fn 取消の直後にもう一度選び直せる() {
        let mut ctx = SekkaContext::new();
        ctx.add_dictionary(Arc::new(候補2件の辞書()));
        確定して選び直す(&mut ctx, "ka");
        assert_eq!(ctx.state(), ConversionState::Selecting);

        ctx.cancel();
        assert_eq!(ctx.state(), ConversionState::Input);

        let entered = ctx.process_key('\0', true);
        assert!(entered);
        assert_eq!(ctx.state(), ConversionState::Selecting);
    }

    #[test]
    fn 確定表示状態のfinalize_stagedで語がコミットされる() {
        let mut ctx = SekkaContext::new();
        ctx.process_key('k', false);
        ctx.process_key('a', false);
        ctx.process_key('\0', true);
        assert!(ctx.poll_output().is_none());

        // Selecting状態ではないのでconfirm()は何もせず、staged中の語をそのまま
        // フラッシュする（D-15）
        ctx.finalize_staged();
        assert_eq!(ctx.poll_output(), Some("か".to_string()));
    }

    #[test]
    fn 選び直し中のfinalize_stagedで選択中の候補がコミットされる() {
        let mut ctx = SekkaContext::new();
        ctx.add_dictionary(Arc::new(候補2件の辞書()));
        確定して選び直す(&mut ctx, "ka");
        assert_eq!(ctx.state(), ConversionState::Selecting);

        ctx.next_candidate();
        let second = ctx.get_preedit().to_string();
        ctx.finalize_staged();
        assert_eq!(ctx.poll_output(), Some(second));
    }

    // === 学習の配線（D-32〜D-39、Task 1のトレーサ） ===

    #[test]
    fn ドット記号を確定すると次回変換で先頭に来る() {
        // トレーサ: 「.」を打ってCtrl-J→選び直しで「。」を確定→次のキーで
        // コミット→その語がユーザー辞書に記録される→同じセッションで再度
        // 「.」+Ctrl-Jを打つと「。」が第1候補になる、という一本道を
        // Candidate→Dictionaryトレイト→UserDict→SekkaContextの4層すべてに
        // 通す（D-34の記録点、D-39の安定並び替え、D-32/D-33の来歴判定）。
        let mut master = MockDictionary::new();
        master.add_entry(".", "．");
        master.add_entry(".", "・");
        master.add_entry(".", "。");
        master.add_entry(".", "…");

        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let user_dict =
            UserDict::open(tmp.path().join("user_dict")).expect("ユーザー辞書のオープンに失敗");
        // 記録後の検証にも同じハンドルを使う（sledの再オープンを避ける）
        let user_dict = Arc::new(user_dict);

        let mut ctx = SekkaContext::new();
        // D-39の並び替えが効いていないと落ちる並び: マスタを先、ユーザー辞書を後
        ctx.set_dictionaries(vec![Arc::new(master), user_dict.clone()]);

        // 1回目: "." を確定して選び直しに入り、next_candidateを2回呼んで
        // 「。」（候補列の3番目）を選ぶ
        let committed = 確定して選び直す(&mut ctx, ".");
        assert_eq!(committed, "．");
        assert_eq!(ctx.state(), ConversionState::Selecting);

        ctx.next_candidate();
        ctx.next_candidate();
        assert_eq!(
            ctx.get_candidates()[ctx.get_candidate_index() as usize].display,
            "。"
        );

        ctx.confirm();
        assert!(ctx.poll_output().is_none());

        // D-34: flush_last_commitの1回の呼び出しで記録が走る
        assert!(ctx.flush_last_commit());
        assert_eq!(ctx.poll_output(), Some("。".to_string()));

        // 2回目: 同じコンテキストで再度 "." + Ctrl-J → 選び直しに入り、
        // get_candidates()のdisplay列の先頭が「。」であることを確認する
        // （convert_and_stageはステージング直後にself.candidatesを空にする
        // ので、候補一覧を見るには選び直し=2回目のCtrl-Jまで進む必要がある）
        let recommitted = 確定して選び直す(&mut ctx, ".");
        assert_eq!(
            recommitted, "。",
            "学習した語が第1候補としてプリエディットに置かれるはず"
        );

        let displays: Vec<&str> = ctx
            .get_candidates()
            .iter()
            .map(|c| c.display.as_str())
            .collect();
        assert_eq!(
            displays.first(),
            Some(&"。"),
            "学習した語が先頭に来るはず: {:?}",
            displays
        );

        // UserDict::lookup(".")が「。」をfreq 1以上で返す
        let entries = user_dict.lookup(".").expect("検索に失敗");
        assert!(
            entries.iter().any(|e| e.word == "。" && e.frequency >= 1),
            "UserDict::lookup(\".\")に「。」がfreq 1以上で含まれるはず: {:?}",
            entries
        );
    }

    // === D-38の2機構とD-32/D-33/D-35/D-37/D-39の境界固定（Task 2） ===
    //
    // このセクションはproductionコードを一切変更せず、#[cfg(test)]だけを触る。
    // Task 1のトレーサが通したのは分岐6（辞書リスト順）の機構1本だけなので、
    // D-38が「併存を是とする」と決めたもう一方の機構（分岐2/5、sort_candidates
    // 経由）と、D-32/D-33/D-35/D-37の境界を、それぞれ独立したテストで固定する。

    /// `mode() -> ReadWrite`を返すが`record_selection`が常に`Err`を返す
    /// テスト用辞書（D-35の固定に使う。記録の失敗がコミットをブロックしない
    /// ことを確認するためだけの最小実装）
    struct AlwaysFailingDictionary {
        path: PathBuf,
    }

    impl AlwaysFailingDictionary {
        fn new() -> Self {
            AlwaysFailingDictionary {
                path: PathBuf::from("/tmp/always_failing_dict"),
            }
        }
    }

    impl Dictionary for AlwaysFailingDictionary {
        fn lookup(&self, _reading: &str) -> Result<Vec<DictEntry>, DictError> {
            Ok(Vec::new())
        }

        fn prefix_search(&self, _prefix: &str) -> Result<Vec<(String, Vec<DictEntry>)>, DictError> {
            Ok(Vec::new())
        }

        fn path(&self) -> &Path {
            &self.path
        }

        fn mode(&self) -> DictionaryMode {
            DictionaryMode::ReadWrite
        }

        fn record_selection(&self, _reading: &str, _word: &str) -> Result<(), DictError> {
            Err(DictError::ReadOnlyViolation)
        }
    }

    #[test]
    fn 分岐2と5はsort_candidates経由でグループ内先頭に学習が効きグループを越えない() {
        // D-38上段の機構: group_rank -> 頻度降順で並ぶsort_candidates経由。
        // 全小文字入力（分岐5）ではKanjiグループが末尾に来るので、学習で
        // Kanjiグループ内の順序だけが変わり、先頭グループ（Hiragana）は
        // 変わらないこと（D-07温存）を同時に示す。
        let mut master = MockDictionary::new();
        master.add_entry("かんじ", "漢字");
        master.add_entry("かんじ", "幹事");
        master.add_entry("かんじ", "監事");

        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let user_dict = Arc::new(
            UserDict::open(tmp.path().join("user_dict")).expect("ユーザー辞書のオープンに失敗"),
        );

        let mut ctx = SekkaContext::new();
        ctx.set_dictionaries(vec![Arc::new(master), user_dict.clone()]);

        // 1回目: Kanjiグループの2番目「幹事」を選んで確定する
        確定して選び直す(&mut ctx, "kanji");
        assert!(
            ctx.select_kanji(),
            "Kanji種別の先頭候補へ直接切り替えられるはず"
        );
        assert_eq!(
            ctx.get_candidates()[ctx.get_candidate_index() as usize].display,
            "漢字"
        );
        ctx.next_candidate();
        assert_eq!(
            ctx.get_candidates()[ctx.get_candidate_index() as usize].display,
            "幹事"
        );
        ctx.confirm();
        assert!(ctx.poll_output().is_none());
        assert!(ctx.flush_last_commit());
        ctx.poll_output();

        // 2回目: 同じ入力を再変換すると、Kanjiグループ内で「幹事」が先頭に来る
        確定して選び直す(&mut ctx, "kanji");
        let displays: Vec<&str> = ctx
            .get_candidates()
            .iter()
            .map(|c| c.display.as_str())
            .collect();
        assert_eq!(
            displays[0], "かんじ",
            "先頭グループはHiraganaのまま（D-07温存）: {:?}",
            displays
        );
        assert_eq!(
            displays[4], "幹事",
            "学習した語がKanjiグループ内で先頭に来るはず: {:?}",
            displays
        );
        assert_eq!(displays.len(), 7);
    }

    #[test]
    fn 分岐6は辞書リスト順経由で先頭に学習が効き候補の集合は変わらない() {
        // D-38中段の機構: sort_candidatesを通らず、辞書リスト順
        // （lookup_dictionary_exact + merge_candidateの初出順保持）で
        // 順序が決まる分岐。学習で候補の件数・内容（集合）は変わらないことも
        // 併せて示す。
        let mut master = MockDictionary::new();
        master.add_entry(",", "，");
        master.add_entry(",", "、");

        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let user_dict = Arc::new(
            UserDict::open(tmp.path().join("user_dict")).expect("ユーザー辞書のオープンに失敗"),
        );

        let mut ctx = SekkaContext::new();
        ctx.set_dictionaries(vec![Arc::new(master), user_dict.clone()]);

        let committed = 確定して選び直す(&mut ctx, ",");
        assert_eq!(committed, "，");
        let before: Vec<String> = ctx
            .get_candidates()
            .iter()
            .map(|c| c.display.clone())
            .collect();

        ctx.next_candidate();
        assert_eq!(
            ctx.get_candidates()[ctx.get_candidate_index() as usize].display,
            "、"
        );
        ctx.confirm();
        assert!(ctx.flush_last_commit());
        ctx.poll_output();

        let recommitted = 確定して選び直す(&mut ctx, ",");
        assert_eq!(recommitted, "、", "学習した語が先頭に来るはず");
        let after: Vec<String> = ctx
            .get_candidates()
            .iter()
            .map(|c| c.display.clone())
            .collect();

        let mut before_sorted = before.clone();
        before_sorted.sort();
        let mut after_sorted = after.clone();
        after_sorted.sort();
        assert_eq!(
            before_sorted, after_sorted,
            "学習で候補の集合（件数・内容）が変わってはならない: before={:?} after={:?}",
            before, after
        );
    }

    #[test]
    fn 送りありの学習は送り仮名付加前の生の語を記録し二重付加を起こさない() {
        // D-33の表の1行目: display（送り仮名付加後の「感じ」）ではなく
        // learn_pairが持つ生の語「感」が記録されること、および再変換で
        // 「感じじ」のような二重送り仮名が出ないことを固定する。
        let mut master = MockDictionary::new();
        master.add_entry("かんj", "感");

        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let user_dict = Arc::new(
            UserDict::open(tmp.path().join("user_dict")).expect("ユーザー辞書のオープンに失敗"),
        );

        let mut ctx = SekkaContext::new();
        ctx.set_dictionaries(vec![Arc::new(master), user_dict.clone()]);

        let committed = 確定して選び直す(&mut ctx, "kanJi");
        assert_eq!(committed, "感じ");
        ctx.confirm();
        assert!(ctx.flush_last_commit());
        ctx.poll_output();

        let entries = user_dict.lookup("かんj").expect("検索に失敗");
        assert_eq!(entries.len(), 1);
        assert_eq!(
            entries[0].word, "感",
            "記録される語は送り仮名付加前の生の語のはず（D-33）"
        );
        assert!(entries[0].frequency >= 1);

        // 続けて同じ入力を再変換しても、送り仮名が二重に付いた語は出ない
        let recommitted = 確定して選び直す(&mut ctx, "kanJi");
        assert_eq!(recommitted, "感じ");
        let displays: Vec<&str> = ctx
            .get_candidates()
            .iter()
            .map(|c| c.display.as_str())
            .collect();
        assert!(
            !displays.iter().any(|d| d.contains("感じじ")),
            "送り仮名が二重に付いた語が混入している: {:?}",
            displays
        );
    }

    #[test]
    fn 分岐4の学習は置換前の生の語を記録しゴミを残さない() {
        // D-33の表の2行目: display（#置換後の「二千二十三年」）ではなく
        // learn_pairが持つ生の語「#3年」が記録されること、および
        // 記録した語で次の数字列（2024nen）を変換しても#置換が成立した
        // 候補が出ること（ゴミが残っていれば置換に失敗して候補から落ちる）を
        // 固定する。
        let mut master = MockDictionary::new();
        master.add_entry("#ねん", "#3年");

        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let user_dict = Arc::new(
            UserDict::open(tmp.path().join("user_dict")).expect("ユーザー辞書のオープンに失敗"),
        );

        let mut ctx = SekkaContext::new();
        ctx.set_dictionaries(vec![Arc::new(master), user_dict.clone()]);

        let committed = 確定して選び直す(&mut ctx, "2023nen");
        assert_eq!(committed, "二千二十三年");
        ctx.confirm();
        assert!(ctx.flush_last_commit());
        ctx.poll_output();

        let entries = user_dict.lookup("#ねん").expect("検索に失敗");
        assert_eq!(entries.len(), 1);
        assert_eq!(
            entries[0].word, "#3年",
            "記録される語は#置換前の生の語のはず（D-33）"
        );
        assert!(
            !entries.iter().any(|e| e.word == "二千二十三年"),
            "#置換済みの表示文字列が記録されてはならない: {:?}",
            entries
        );

        // 続けて2024nenを変換すると、#置換が成立した候補が出る
        確定して選び直す(&mut ctx, "2024nen");
        let displays: Vec<&str> = ctx
            .get_candidates()
            .iter()
            .map(|c| c.display.as_str())
            .collect();
        assert!(
            displays.contains(&"二千二十四年"),
            "#置換が成立した候補が出るはず（ゴミが残っていれば置換に失敗して候補から落ちる）: {:?}",
            displays
        );
    }

    #[test]
    fn 生成候補は記録されない() {
        // D-32: 辞書を一切引いていない生成候補（ここではひらがなフォールバック）
        // を確定・flushしても、ユーザー辞書は空のままである。
        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let user_dict = Arc::new(
            UserDict::open(tmp.path().join("user_dict")).expect("ユーザー辞書のオープンに失敗"),
        );

        let mut ctx = SekkaContext::new();
        ctx.set_dictionaries(vec![user_dict.clone()]);

        let committed = 確定して選び直す(&mut ctx, "Kanji");
        assert_eq!(
            committed, "かんじ",
            "辞書なしなのでひらがな生成候補が第1候補のはず"
        );
        ctx.confirm();
        assert!(ctx.flush_last_commit());

        let results = user_dict.prefix_search("").expect("前方一致検索に失敗");
        assert!(
            results.is_empty(),
            "生成候補はユーザー辞書に記録されてはならない（D-32）: {:?}",
            results
        );
    }

    #[test]
    fn 数字のみ分岐の候補は記録されない() {
        // D-32/Pitfall 1: 分岐3（数字のみ）の4候補はCandidateKind::Kanjiに
        // 分類されるが、辞書を一切引いていないのでlearn_pairはNoneのまま。
        // 「候補の種類で来歴を判定した実装」だけを落とす唯一のケース。
        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let user_dict = Arc::new(
            UserDict::open(tmp.path().join("user_dict")).expect("ユーザー辞書のオープンに失敗"),
        );

        let mut ctx = SekkaContext::new();
        ctx.set_dictionaries(vec![user_dict.clone()]);

        let committed = 確定して選び直す(&mut ctx, "2023");
        assert_eq!(committed, "２０２３");
        ctx.confirm();
        assert!(ctx.flush_last_commit());

        let results = user_dict.prefix_search("").expect("前方一致検索に失敗");
        assert!(
            results.is_empty(),
            "分岐3（数字のみ）の候補は辞書を引いていないので記録されてはならない（D-32）: {:?}",
            results
        );
    }

    #[test]
    fn 書き込み可能辞書が0件でもコミットは成功する() {
        // D-37: ReadOnlyのマスタ辞書だけをset_dictionariesに渡した状態（書き込み
        // 可能辞書0件）で確定しても、flush_last_commitはtrueを返しコミットが
        // 必ず成功する。
        let mut master = MockDictionary::new();
        master.add_entry("かんじ", "漢字");

        let mut ctx = SekkaContext::new();
        ctx.set_dictionaries(vec![Arc::new(master)]);

        確定して選び直す(&mut ctx, "kanji");
        ctx.confirm();
        assert!(ctx.poll_output().is_none());

        assert!(
            ctx.flush_last_commit(),
            "書き込み可能辞書が0件でもflushは成功するはず（D-37）"
        );
        assert!(ctx.poll_output().is_some());
    }

    #[test]
    fn 書き込み可能辞書が複数でも先頭1件だけに記録し記録失敗でもコミットは成功する() {
        // (a) D-37: 書き込み可能辞書が複数あるとき、先頭1件にだけ記録される
        let mut master = MockDictionary::new();
        master.add_entry("かんじ", "漢字");
        let tmp1 = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let user_dict1 = Arc::new(
            UserDict::open(tmp1.path().join("user_dict1")).expect("ユーザー辞書のオープンに失敗"),
        );
        let tmp2 = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let user_dict2 = Arc::new(
            UserDict::open(tmp2.path().join("user_dict2")).expect("ユーザー辞書のオープンに失敗"),
        );

        let mut ctx = SekkaContext::new();
        ctx.set_dictionaries(vec![
            Arc::new(master),
            user_dict1.clone(),
            user_dict2.clone(),
        ]);

        確定して選び直す(&mut ctx, "kanji");
        assert!(ctx.select_kanji());
        ctx.confirm();
        assert!(ctx.flush_last_commit());

        let entries1 = user_dict1.lookup("かんじ").expect("検索に失敗");
        assert_eq!(
            entries1.len(),
            1,
            "先頭のReadWrite辞書にだけ記録されるはず（D-37）"
        );
        assert_eq!(entries1[0].word, "漢字");

        let entries2 = user_dict2.lookup("かんじ").expect("検索に失敗");
        assert!(
            entries2.is_empty(),
            "2つ目のReadWrite辞書には記録されないはず（D-37）: {:?}",
            entries2
        );

        // (b) D-35: 先頭のReadWrite辞書のrecord_selectionがErrを返しても、
        // コミットは必ず成功する
        let mut ctx2 = SekkaContext::new();
        let mut master2 = MockDictionary::new();
        master2.add_entry("かんじ", "漢字");
        ctx2.set_dictionaries(vec![
            Arc::new(AlwaysFailingDictionary::new()),
            Arc::new(master2),
        ]);

        確定して選び直す(&mut ctx2, "kanji");
        assert!(ctx2.select_kanji());
        ctx2.confirm();
        assert!(
            ctx2.flush_last_commit(),
            "record_selectionがErrを返してもflushは成功するはず（D-35）"
        );
        assert!(ctx2.poll_output().is_some());
    }

    #[test]
    fn set_dictionariesはreadwrite辞書を先頭へ安定並び替えし同mode内の相対順序を保つ() {
        // D-39: ReadOnly -> ReadWrite -> ReadOnly の3件を渡しても、
        // ReadWrite辞書が先頭へ移動し（先頭化）、2件のReadOnlyの相対順序は
        // 渡した順のまま保たれる（stable sort）。分岐6の候補display列で
        // 両方を同時に観測する。
        let mut master1 = MockDictionary::new();
        master1.add_entry("!", "one");
        let mut master2 = MockDictionary::new();
        master2.add_entry("!", "two");

        let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
        let user_dict =
            UserDict::open(tmp.path().join("user_dict")).expect("ユーザー辞書のオープンに失敗");
        user_dict
            .record_selection("!", "user_word")
            .expect("選択の記録に失敗");

        let mut ctx = SekkaContext::new();
        ctx.set_dictionaries(vec![
            Arc::new(master1),
            Arc::new(user_dict),
            Arc::new(master2),
        ]);

        let committed = 確定して選び直す(&mut ctx, "!");
        assert_eq!(
            committed, "user_word",
            "ReadWrite辞書が先頭へ並び替えられているはず（D-39）"
        );

        let displays: Vec<&str> = ctx
            .get_candidates()
            .iter()
            .map(|c| c.display.as_str())
            .collect();
        assert_eq!(displays[0], "user_word");
        let pos_one = displays
            .iter()
            .position(|d| *d == "one")
            .expect("one が見つからない");
        let pos_two = displays
            .iter()
            .position(|d| *d == "two")
            .expect("two が見つからない");
        assert!(
            pos_one < pos_two,
            "ReadOnly2件の相対順序は渡した順のまま（D-39）: {:?}",
            displays
        );
    }

    // === D-102: save_dictionaries ===

    #[test]
    fn save_dictionariesは辞書が無いときOkを返す() {
        let mut ctx = SekkaContext::new();
        ctx.set_dictionaries(vec![]);
        assert!(ctx.save_dictionaries().is_ok());
    }

    #[test]
    fn save_dictionariesは全辞書のsaveを呼ぶ() {
        let dict1 = Arc::new(MockDictionary::new());
        let dict2 = Arc::new(MockDictionary::new());

        let mut ctx = SekkaContext::new();
        ctx.set_dictionaries(vec![dict1.clone(), dict2.clone()]);

        assert!(ctx.save_dictionaries().is_ok());
        assert_eq!(dict1.save_call_count(), 1);
        assert_eq!(dict2.save_call_count(), 1);
    }

    #[test]
    fn save_dictionariesは最初のエラーを返しつつ後続の辞書も試行する() {
        let dict1 = Arc::new(MockDictionary::new().with_save_failure());
        let dict2 = Arc::new(MockDictionary::new());

        let mut ctx = SekkaContext::new();
        ctx.set_dictionaries(vec![dict1.clone(), dict2.clone()]);

        assert!(ctx.save_dictionaries().is_err());
        assert_eq!(dict1.save_call_count(), 1);
        assert_eq!(
            dict2.save_call_count(),
            1,
            "1つ目が失敗しても2つ目のsaveは試行されるはず"
        );
    }
}
