# ibus-sekka の設定

[English version](settings.en.md)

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
