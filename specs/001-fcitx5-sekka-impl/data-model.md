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
| candidates | Vec\<Candidate\> | 現在の変換候補リスト（Selecting中のみ非空） |
| candidate_index | i32 | 選択中の候補インデックス（-1=未選択） |
| dictionaries | Vec\<Dictionary\> | 参照する辞書リスト |
| committed_output | Option\<String\> | 確定済み出力。`poll_output`で取り出す。**遅延コミットが発火したときだけ非Noneになる**（D-08改）。Ctrl-Jによる変換そのものではNoneのままである |
| last_commit | Option\<LastCommit\> | **まだアプリへ送っていない、プリエディット上の確定候補**（text・確定時の候補一覧candidates・確定したindex）。Ctrl-Jによるステージング（`convert_and_stage`）または選び直し中の確定（`confirm`）で更新される。Ctrl-J以外のキーで`committed_output`へフラッシュされて消える（D-12）。修飾キー単独の押下では消えない |

**LastCommit（last_commitの内容）**:

| フィールド | 型 | 説明 |
|-----------|-----|------|
| text | String | 直前に確定した文字列 |
| candidates | Vec\<Candidate\> | 確定時点の候補一覧（選び直しモードへ復元するために保持） |
| index | usize | 確定した候補のcandidates内でのインデックス |

**状態遷移（ConversionState）**:

```
Input（入力中、ローマ字あり）
  │ Ctrl-J
  ▼
Converting（変換中: 候補を構築）
  │ 第1候補をpreeditに置き、last_commitに保存する（committed_output は出さない。D-08改）
  ▼
Input（入力中、ローマ字なし。last_commitあり）＝ 確定表示状態
  │ Ctrl-J
  ▼
Selecting（候補選択中: 確定した候補を選択した状態。アプリにはまだ何も送っていない）
  │ Ctrl-J / Ctrl-N / Space → 次候補（Selecting内遷移、末尾の次は先頭に戻る）
  │ Ctrl-P → 前候補（Selecting内遷移）
  │ Ctrl-A / Ctrl-U / Ctrl-I・Ctrl-K / Ctrl-L / Ctrl-E → 種類ごとの先頭候補（Selecting内遷移。
  │   該当する種類の候補がなければ遷移しない）
  │ Enter（Ctrl-M） → 選択中の候補をpreeditに載せlast_commitを更新して確定表示状態へ戻る
  │   （コミットはしない。次のキーで起きる）
  │ Ctrl-G / q / Esc → last_commit.textをpreeditに戻す（再確定はしない）→ Input（確定表示状態）
  │ その他のキー → 選択中の候補で確定してからInputに戻り、そのキーをInput状態として処理する
  ▼
Input

Input（入力中、ローマ字あり）
  │ Ctrl-J以外の非文字キー
  ▼
ローマ字のまま確定し、last_commitを消し、同じキーを転送する → Input

Input（確定表示状態）
  │ Ctrl-J以外の任意のキー
  ▼
last_commitをcommitted_outputへフラッシュし、そのキーを通常のInput処理として続ける
（文字キーなら新しいローマ字入力、非文字キーとBackSpaceはアプリへ転送）→ Input
```

D-12: 確定表示状態では「Ctrl-J以外のすべてのキー = 表示中の語をコミットしてそのキーをアプリへ転送」の1行だけを規則とし、例外は設けない（Enterはコミットして改行も入り、Escはコミットしてアプリへ届く、BackSpaceはコミットしてから転送する）。

不変条件: candidatesが非空なのはSelecting 中だけ。last_commitがSomeのとき romaji_buffer は必ず空である（確定表示状態はCtrl-Jでバッファを空にした直後にしか発生しない）。

（旧図の選択キーの行（Space/nキーとxキー・pキーで前後の候補に切り替える記述）は、
本家準拠のキー割り当てに置き換えたため削除した。）

### Candidate（変換候補）

辞書検索から得られた1つの変換候補を表す。

| フィールド | 型 | 説明 |
|-----------|-----|------|
| display | String | 表示用文字列（例: "漢字"） |
| reading | String | 読み仮名（例: "かんじ"） |
| kind | CandidateKind | 候補の種類 |
| score | f64 | tier0/tier2ではJaro-Winkler類似度そのもの（0.0〜1.0）。tier1（SymSpell）では層内のタイブレークにしか使われない定数（`SYMSPELL_TIER_SCORE = 1.0`）であり、類似度としての意味は持たない（D-96、A4） |
| last_selected | u64 | ユーザー辞書で最後に選ばれた通し番号（辞書全体で単調増加。0 = 未学習・生成候補。D-190） |
| tier | u8 | 候補の層（D-96）。0 = 完全一致 と Jaro-Winkler類似度1.0、1 = SymSpell（かなキー編集距離1）、2 = Jaro-Winkler類似度1.0未満。値が小さいほど優先 |
| learn_pair | Option\<(String, String)\> | 辞書由来の候補のみ`Some`。(辞書キー, 辞書上の生の語)を保持し、`display`/`reading`が変形しても元の値が残る。生成候補は`None`。同じ表記の候補を複数の辞書引きから拾ったとき、`merge_candidate`での重複除去では先勝ち（`last_selected`/`score`が最大値を採るのとは非対称）。最初に当たった辞書引きの読みが記録対象として正しいため |

`learn_pair`は候補の**来歴**そのものである。`kind`（`CandidateKind`）では
辞書由来かどうかを判定できない——辞書を引かない数字のみの入力形の候補
（分岐3）も、漢字・かなを含まない語として`Kanji`に分類されるため。

**CandidateKind列挙型**:
- Kanji（漢字。送りなし。辞書由来の候補。かな表記の辞書語を含む）
- KanjiWithOkuri（送り仮名付き漢字。辞書由来の候補）
- Hiragana（ひらがな。入力から生成した候補）
- Katakana（カタカナ。入力から生成した候補）
- AlphabetZenkaku（全角英字。入力から生成した候補。romaji_bufferを全角変換したもの）
- AlphabetHankaku（半角英字。入力から生成した候補。romaji_bufferの内容そのもの、大文字小文字を保持）

**並び順の規則**:

| モード | 順序 |
|---|---|
| 大文字あり（KanjiConvert / KanjiWithOkuri / OkuriMarker） | 辞書由来（Kanji, KanjiWithOkuri）→ Hiragana → Katakana → AlphabetZenkaku → AlphabetHankaku |
| 全小文字（HiraganaOnly） | Hiragana → Katakana → AlphabetZenkaku → AlphabetHankaku → 辞書由来（Kanji, KanjiWithOkuri） |

同じグループ内は段（完全一致→あいまい一致、D-144）→ last_selected 降順（D-191）→ tier 昇順 → score 降順 → 辞書の登録順の優先度で並ぶ（tier は SymSpell 第2層の導入により追加された段で、tier が異なれば score は比較されない。D-96 の頃は v1.3 までの回数を tier より先に比べていた）。

### Dictionary（辞書）

辞書データへのアクセスを抽象化する。マスター辞書とユーザー辞書は
バックエンドが分岐する（D-61）。

| フィールド | 型 | 説明 |
|-----------|-----|------|
| path | PathBuf | 辞書ファイルパス |
| mode | DictionaryMode | 読み取りモード |
| encoding | String | 文字エンコーディング |
| backend | マスター辞書=不変フォーマット（mmap）／ユーザー辞書=sled::Db | マスター辞書は読み取り専用の不変フォーマット（単一ファイルをmmapで開く`ImmutableFileDict`）、ユーザー辞書は読み書き可能な`sled::Db`のKVS |

**DictionaryMode列挙型**:
- ReadOnly（マスター辞書: 読み取り専用）
- ReadWrite（ユーザー辞書: 読み書き可能）

**辞書エントリ形式**:
- キー: 読み仮名文字列（UTF-8）
- 値: 候補リスト（シリアライズされたVec\<DictEntry\>）

**マスター辞書のファイル構成（不変フォーマット、sorted-tables方式）:**

単一ファイル・読み取り専用・mmap・キー順ソート＋二分探索。すべて
リトルエンディアンの固定長レコード。

- ヘッダ 40バイト固定: マジック`SEKKADI1`（8バイト）、
  `format_version`（u32）、`entry_count`（u32）、かなキー表・
  ローマ字キー表・文字列領域・値ブロブ領域の4つのオフセット
  （u32×4）、`roman_count`（u32）、ヘッダCRC-32（u32）
- かなキー表: 16バイト固定長レコード（`key_off`/`key_len`/
  `blob_off`/`blob_len`）。かなキーのUTF-8バイト列昇順で並ぶ
- ローマ字キー表: 12バイト固定長レコード（`roman_off`/
  `roman_len`/`key_index`）。正準ヘボンローマ字のバイト列昇順で
  並び、2/3/4文字いずれのプレフィックスも同じ二分探索1つで
  範囲を取れる（プレフィックス長ごとの専用バケット表は持たない）
- 文字列・値領域: かなキー・ローマ字キーの生UTF-8バイト列と
  `serde_json`でシリアライズした値ブロブ

索引に入るキーの条件（D-74）: 正準ローマ字の長さが2文字以上、かつ
かなキーの末尾1文字がASCII英字でない送りなしの読みであること。
SKK-JISYO.Lのokuri-ari慣習キー（例: `かんj`）はこの条件で索引から
除外される。

**DictError（辞書エラー）:**

辞書ロード時に区別する3種別（存在しない／開けない／壊れている）と
その他。C ABIでは`SEKKA_DICT_ERROR_NOT_FOUND`/`UNREADABLE`/
`CORRUPT`/`OTHER`に対応する。

- `NotFound`: 指定パスにファイルが存在しない。**存在しないパスに
  対して空の辞書を新規作成することはしない**（マスター辞書は
  読み取り専用のため）
- `IoError`: ファイルは存在するが開けない（権限不足など）
- `CorruptFormat`: マジック・バージョン・ヘッダCRC・レコード範囲の
  いずれかが不正で、フォーマットとして壊れている
- その他（`BackendError`/`SerializationError`/`ReadOnlyViolation`）:
  上記以外のバックエンドエラー

### DictEntry（辞書エントリ）

辞書内の1つの変換候補エントリ。

| フィールド | 型 | 説明 |
|-----------|-----|------|
| word | String | 変換結果の文字列 |
| annotation | Option\<String\> | 注釈（あれば） |
| last_selected | u64 | 最後に選んだ通し番号（ユーザー辞書のみ意味を持ち、マスター辞書では常に 0。JSON で省略されたときは 0 として読む。D-190 / D-204） |

ユーザー辞書の値は`Vec<DictEntry>`のJSONで、v1.3以前の値（選んだ回数の鍵だけを持つ）は`open`で一度だけ新形式へ移行される（D-195 / D-196）。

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
- HiraganaOnly（全小文字: "kanji"→"かんじ"。ひらがなが第1候補になる。辞書の変換結果は候補の末尾になる）
- KanjiConvert（先頭大文字: "Kanji"→"漢字"）
- KanjiWithOkuri（途中大文字: "kanJi"→"感じ"）
- OkuriMarker（送り仮名マーカー: "OkonaU"→"行う"）

### InputShape列挙型（入力形、D-22）

ローマ字バッファの内容から候補構成の分岐先を判定する列挙型。
`classify_input_shape`が上から順の先勝ちで判定する（大文字判定が
数字判定より先。"2023Nen"は数字を含むが大文字も含むため`CaseBased`
になる）:

- CaseBased（ASCII大文字を1文字以上含む。本家の分岐2。既存の
  `KanjiConvert`/`KanjiWithOkuri`/`OkuriMarker`経路をそのまま使う）
- NumberOnly（大文字を含まず、全文字が数字のみ。本家の分岐3、D-21）
- NumberPrefixed（大文字を含まず、先頭が数字で全文字が
  `0`-`9`/`a`-`z`/`A`-`Z`/`@`/`;`/`-`のみ。本家の分岐4、D-21。`#`置換
  辞書引きの対象になる）
- HiraganaConvertible（大文字を含まず、全文字がローマ字表で変換
  できる。本家の分岐5。既存の`HiraganaOnly`経路をそのまま使う）
- Symbol（それ以外。記号を含む、または途中でローマ字変換に失敗する。
  本家の分岐6）

## リレーションシップ

```
SekkaContext 1──* Candidate
SekkaContext 1──* Dictionary
Dictionary   1──* DictEntry
SekkaContext 1──1 ConversionRequest（変換時のみ）
```

## バリデーション規則

- romaji_buffer: ASCII英字（a-z, A-Z）、数字（0-9）、記号
  `.` `,` `@` `:` `!` `[` `]` `?` `;` `'` `-`（D-20の集合）のみ許容
- candidate_index: -1 ≤ index < candidates.len()
- score: 0.0 ≤ score ≤ 1.0
- last_selected: 0 以上の整数（0 は未学習。確定のたびに辞書全体で 1 ずつ増える。D-190）
- ユーザー辞書は排他ロックで同時書き込みを防止
