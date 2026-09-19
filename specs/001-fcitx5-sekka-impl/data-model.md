# データモデル: fcitx5-sekka

**ブランチ**: `001-fcitx5-sekka-impl`
**作成日**: 2026-03-03

## エンティティ一覧

### SekkaContext（入力コンテキスト）

ユーザーの入力セッション単位の状態を管理する。
fcitx5のInputContext1つにつき1つのSekkaContextが対応する。

| フィールド | 型 | 説明 |
|-----------|-----|------|
| romaji_buffer | String | 未変換のローマ字入力バッファ |
| preedit | String | プリエディット表示用文字列 |
| state | ConversionState | 現在の変換状態 |
| candidates | Vec\<Candidate\> | 現在の変換候補リスト |
| candidate_index | i32 | 選択中の候補インデックス（-1=未選択） |
| dictionaries | Vec\<Dictionary\> | 参照する辞書リスト |

**状態遷移（ConversionState）**:

```
Input（入力中）
  │ Ctrl-J
  ▼
Converting（変換中）
  │ 候補リスト構築完了
  ▼
Selecting（候補選択中）
  │ Enter → Committed（確定）→ Input に戻る
  │ Esc → Input に戻る（キャンセル）
  │ Space/n → 次候補（Selecting内遷移）
  │ x/p → 前候補（Selecting内遷移）
```

### Candidate（変換候補）

辞書検索から得られた1つの変換候補を表す。

| フィールド | 型 | 説明 |
|-----------|-----|------|
| display | String | 表示用文字列（例: "漢字"） |
| reading | String | 読み仮名（例: "かんじ"） |
| kind | CandidateKind | 候補の種類 |
| score | f64 | Jaro-Winkler類似度スコア（0.0〜1.0） |
| frequency | u32 | ユーザー辞書における選択頻度 |

**CandidateKind列挙型**:
- Kanji（漢字）
- Hiragana（ひらがな）
- Katakana（カタカナ）
- KanjiWithOkuri（送り仮名付き漢字）

### Dictionary（辞書）

辞書データへのアクセスを抽象化する。マスター辞書とユーザー辞書の
2種類がある。

| フィールド | 型 | 説明 |
|-----------|-----|------|
| path | PathBuf | 辞書ファイルパス |
| mode | DictionaryMode | 読み取りモード |
| encoding | String | 文字エンコーディング |
| backend | sled::Db | KVSバックエンド |

**DictionaryMode列挙型**:
- ReadOnly（マスター辞書: 読み取り専用）
- ReadWrite（ユーザー辞書: 読み書き可能）

**辞書エントリ形式**:
- キー: 読み仮名文字列（UTF-8）
- 値: 候補リスト（シリアライズされたVec\<DictEntry\>）

### DictEntry（辞書エントリ）

辞書内の1つの変換候補エントリ。

| フィールド | 型 | 説明 |
|-----------|-----|------|
| word | String | 変換結果の文字列 |
| annotation | Option\<String\> | 注釈（あれば） |
| frequency | u32 | 選択頻度（ユーザー辞書のみ） |

### RomajiRule（ローマ字変換規則）

ローマ字入力からかな文字列への変換テーブルエントリ。

| フィールド | 型 | 説明 |
|-----------|-----|------|
| input | String | ローマ字入力パターン（例: "ka"） |
| output | String | 変換結果のかな（例: "か"） |
| remaining | String | 未消費の入力（例: 促音処理の残り） |

### ConversionRequest（変換リクエスト）

Ctrl-J押下時に生成される変換リクエスト。大文字パターンから
変換モードを決定する。

| フィールド | 型 | 説明 |
|-----------|-----|------|
| raw_input | String | 生のローマ字入力 |
| kana_reading | String | かな変換後の読み |
| mode | ConversionMode | 大文字パターンから決定した変換モード |
| okuri_position | Option\<usize\> | 送り仮名の開始位置 |

**ConversionMode列挙型**:
- HiraganaOnly（全小文字: "kanji"→"かんじ"）
- KanjiConvert（先頭大文字: "Kanji"→"漢字"）
- KanjiWithOkuri（途中大文字: "kanJi"→"感じ"）
- OkuriMarker（送り仮名マーカー: "OkonaU"→"行う"）

## リレーションシップ

```
SekkaContext 1──* Candidate
SekkaContext 1──* Dictionary
Dictionary   1──* DictEntry
SekkaContext 1──1 ConversionRequest（変換時のみ）
```

## バリデーション規則

- romaji_buffer: ASCII文字（a-z, A-Z）のみ許容
- candidate_index: -1 ≤ index < candidates.len()
- score: 0.0 ≤ score ≤ 1.0
- frequency: 0以上の整数
- ユーザー辞書は排他ロックで同時書き込みを防止
