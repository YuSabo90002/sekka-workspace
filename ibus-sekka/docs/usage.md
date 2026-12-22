# ibus-sekka の使い方と設定

[English version](usage.en.md)

IBus 版 Sekka（`ibus-engine-sekka`）の設定ファイルの項目と効く時期、失敗の知らせ、単語登録・SandS・sticky shift の
IBus での見え方を書く。打鍵（モードレスのローマ字かな漢字変換、変換キー、候補の選び方、単語登録など）は fcitx5 版と
同じなので、操作そのものは fcitx5 版の [操作の説明](https://github.com/YuSabo90002/fcitx5-sekka/blob/master/docs/usage.md) を見る。

## 設定ファイル

IBus 版は、fcitx5 版と同じ8項目の設定を JSON の設定ファイルから読む。設定の画面は無いので、テキストエディターで
ファイルを書く。ibus-sekka はこのファイルを読むだけで、書き換えない。

置き場所:

- `$XDG_CONFIG_HOME/ibus-sekka/config.json`
- `XDG_CONFIG_HOME` が未設定・空・相対パスなら `$HOME/.config/ibus-sekka/config.json`

ファイルが無い・0 バイト・空白だけのときは、8項目すべてを既定値で動かし、知らせは出さない。

例（変換キーを Ctrl+Space にし、SandS を ON にする）:

```sh
mkdir -p ~/.config/ibus-sekka
gnome-text-editor ~/.config/ibus-sekka/config.json
```

```json
{
  "TriggerKey": ["Control+space"],
  "SandS": true
}
```

形は UTF-8 の JSON のオブジェクト（先頭の BOM は読み飛ばす）。書かなかった項目は既定値になり、知らない項目の名前は
無視する。

### 項目

名前と既定値は fcitx5 版・Windows 版と同じ。キーは fcitx5 の書き方（`Control+j`・`semicolon`・`Control+space` など）で
書き、libsekka が読む。

| 項目 | 型 | 既定値 | 中身 |
|---|---|---|---|
| `DictionaryPath` | 文字列 | `""` | マスター辞書のパス。空なら自動で探す（下の「辞書の場所」） |
| `UserDictionaryPath` | 文字列 | `""` | ユーザー辞書のパス。空なら `$XDG_DATA_HOME/fcitx5/sekka/user-dict.db`（未設定なら `~/.local/share/fcitx5/sekka/user-dict.db`。fcitx5 版と同じ場所） |
| `TriggerKey` | 文字列の配列 | `["Control+j"]` | 変換キー。1〜16個 |
| `SandS` | 真偽 | `false` | SandS（Space を押している間は Space が Shift になる） |
| `StickyShiftKey` | 文字列 | `""` | sticky shift のキー。空なら sticky shift は OFF |
| `HintKey` | 文字列 | `"semicolon"` | ヒントのキー（`;`） |
| `SelectionKeys` | 文字列 | `"asdfjkl"` | 候補を選ぶキー。並びがラベルの順、文字数が1ページの件数 |
| `CandidateLayout` | `"Vertical"` か `"Horizontal"` | `"Vertical"` | 候補の並び（縦か横） |

### 効く時期

- キーの6項目（`TriggerKey`・`SandS`・`StickyShiftKey`・`HintKey`・`SelectionKeys`・`CandidateLayout`）は、次に
  フォーカスしたときから効く。エンジンはフォーカスを得るたびにファイルが変わっていれば読み直す。保存しただけでは
  今フォーカスのある窓には効かないので、ほかの窓へ切り替えて戻る。打っている途中の入力は変わらない。
- 辞書の場所の2項目（`DictionaryPath`・`UserDictionaryPath`）は、エンジンの再起動（`ibus restart`）の後に効く。
  それまでは前の辞書のまま。

### 受け付けない値

- JSON として読めない・オブジェクトでない・読み込みに失敗した: 8項目すべてを既定値で動かし、「設定に誤りが
  あります」を知らせる。
- 項目の型が違う・libsekka が受け付けない値（キーの書き方の誤り・選択キーにできない文字・`CandidateLayout` の
  知らない値など）: その項目だけを既定値に戻して動き続け、「設定に誤りがあります」を知らせる（通知の本文に
  受け付けなかった項目の名前が出る）。直して保存すると、次にフォーカスしたときから効く。
- `DictionaryPath`・`UserDictionaryPath` に書いたパスにファイルが無いときは、辞書が見つからないときと同じ扱い
  （マスター辞書なら「マスター辞書が見つかりません」）になる。

### 辞書の場所

`DictionaryPath` が空のとき、マスター辞書 `ibus-sekka/master-dict.db` を次の順に探し、最初に見つかったものを使う:
`$XDG_DATA_HOME`（未設定なら `~/.local/share`）、`$XDG_DATA_DIRS` の各ディレクトリ（未設定なら
`/usr/local/share:/usr/share`）、ビルドのときに決めたデータのディレクトリ。

## 失敗の知らせ

辞書を開けない・設定に誤りがあるとき、打鍵を黙って素通しにせず、次の2つで知らせる。

| 知らせの文 | いつ |
|---|---|
| `Sekka: マスター辞書が見つかりません` | マスター辞書が見つからない（`DictionaryPath` のファイルが無いときを含む）。変換できない |
| `Sekka: マスター辞書を開けません` | マスター辞書があるが開けない |
| `Sekka: ユーザー辞書を開けません` | ユーザー辞書を開けない（fcitx5 版の Sekka を同時に動かしてほかのプロセスが開いているときを含む）。変換はマスター辞書で続くが、学習と単語登録は残らない |
| `Sekka: 設定に誤りがあります` | 設定ファイルに受け付けない値がある |

- デスクトップの通知: 種類ごとに1つ、デスクトップの通知（GNOME ならトップバーの通知）を出す。本文に種類と
  対処（辞書のパス、受け付けなかった設定の項目の名前）を書く。打った文字や辞書の中身は入れない。
- 候補の上の1行: 知らせの後の最初の打鍵で、候補の上の1行に同じ文を出す（いくつかあれば ` / ` でつなぐ）。
  プリエディットが空に戻るまで出したままにし、その後は出さない。通知が届かない環境でも、この1行で分かる。
- 同じ知らせは、状態が変わるまで1回だけ出す。打鍵やフォーカスのたびには繰り返さない。辞書の知らせは
  エンジンの再起動まで変わらない。設定の誤りは、直した後にまた誤れば、もう一度知らせる。
- 知らせても打鍵は止まらない。辞書を直したら `ibus restart` する。

## 単語登録・SandS・sticky shift

打鍵は fcitx5 版と同じ（fcitx5 版の [操作の説明](https://github.com/YuSabo90002/fcitx5-sekka/blob/master/docs/usage.md#sands-と-sticky-shift) の単語登録と
「SandS と sticky shift」の節）。SandS と sticky shift は設定ファイルの `SandS`・`StickyShiftKey` で ON にする
（既定は OFF）。

IBus での見え方:

- 単語登録（変換中に Ctrl-R）: 登録の読みとプロンプトは候補の上の1行に「読み 登録 」の形で出る（例 `せっか 登録 `）。
  プリエディット（アプリの入力位置）には組み立て中の語が出て、今打っている区切りだけに下線が付き、カーソルが
  付く。Enter で語がアプリへ確定し、Esc・Ctrl-G で登録の前の表示に戻る。
- SandS の Space の単打（ほかのキーを挟まずに押して離す）は、エンジンが Space をアプリへ送り返して空白を1つ
  入れる。Space を押したまま打った英字は大文字になり、Space を離しても空白は入らない。

## 既知の制限

- キーの離しをエンジンに渡さないアプリでは、SandS が働かない（Space を離したことが分からない）。
- 古い Qt5 のアプリや XIM でつながるアプリでは、SandS の単打でエンジンが送り返す Space が届かないことがある。
