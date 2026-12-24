# ibus-sekka の操作

[English version](usage.en.md)

## まず使ってみる

入力ソースを Sekka に切り替えて、次のとおり打ってみてください。

| 打つキー | 出る文字 |
|---|---|
| `Nihongo` Ctrl-J | 日本語 |
| `desu` Ctrl-J | です |
| `kanJi` Ctrl-J | 感じ |

- 漢字にしたい語は**最初の文字を大文字**にし、ひらがなでよいところは小文字で打ちます。送り仮名のある語は、
  **送り仮名の始まりを大文字**にします。
- 変換した文字は、そのまま次を打てば確定します。
- 違う語が出たら、もう一度 Ctrl-J を押します。候補ウィンドウが開くので、選びたい候補のラベルのキー
  （`a` `s` `d` `f` `j` `k` `l`）を押します。
- 英語は、Ctrl-J を押さずに打ってスペースや Enter を押せば、打ったとおりに入ります。

## IBus での見え方

- **押す前の目安**: ローマ字を打っている間、いま Ctrl-J を押すと出る語が、候補の上の1行に `[日本語]` のように
  出ます。
- **単語登録**（Ctrl-R）: 登録する読みが候補の上の1行に「読み 登録 」の形で出ます（例 `せっか 登録 `）。打っている
  語はアプリの入力位置に出て、今打っている区切りだけに下線が付きます。
- **辞書から消す**（Ctrl-X）: 「辞書から消す？」の問いも、候補の上の1行に出ます。

キーの割り当て・候補の並べ方・SandS・sticky shift は、設定ファイルで変えられます。項目は[設定](settings.md)を
見てください。

## もっと詳しく

ここから先の操作は、どの版の Sekka でも同じなので、[Sekka の使い方](https://github.com/YuSabo90002/libsekka/blob/master/docs/usage.md)にまとめてあります。

- [ひらがな・カタカナ・英字にする](https://github.com/YuSabo90002/libsekka/blob/master/docs/usage.md#4-ひらがなカタカナ英字にする)
- [記号と数字を打つ](https://github.com/YuSabo90002/libsekka/blob/master/docs/usage.md#5-記号と数字を打つ)
- [接頭辞・接尾辞を打つ](https://github.com/YuSabo90002/libsekka/blob/master/docs/usage.md#6-接頭辞接尾辞を打つ)
- [ヒントで候補を絞る](https://github.com/YuSabo90002/libsekka/blob/master/docs/usage.md#7-ヒントで候補を絞る)
- [単語を登録する・消す](https://github.com/YuSabo90002/libsekka/blob/master/docs/usage.md#8-単語を登録する消す)
- [Shift を減らす（SandS・sticky shift）](https://github.com/YuSabo90002/libsekka/blob/master/docs/usage.md#9-shift-を減らす)
- [キーの早見表](https://github.com/YuSabo90002/libsekka/blob/master/docs/usage.md#10-キーの早見表)
- [Alt を押しながら打つとき](https://github.com/YuSabo90002/libsekka/blob/master/docs/usage.md#alt-を押しながら打つlinux-版だけ)

## 失敗の知らせ

辞書を開けないときと、設定に誤りがあるときは、次の文で知らせます。

| 知らせの文 | いつ |
|---|---|
| `Sekka: マスター辞書が見つかりません` | マスター辞書が見つからない（設定の `DictionaryPath` のファイルが無いときを含む）。変換できません |
| `Sekka: マスター辞書を開けません` | マスター辞書はあるが開けない |
| `Sekka: ユーザー辞書を開けません` | ユーザー辞書を開けない（fcitx5 版の Sekka も同時に動いているときなど）。変換はできますが、語を覚えることと単語登録は残りません |
| `Sekka: 設定に誤りがあります` | 設定ファイルに受け付けない値がある |

- デスクトップの通知と、次に打ったときの候補の上の1行の、両方に出ます。通知には、辞書のパスや誤りのある設定の
  項目の名前も書かれます。打った文字や辞書の中身は書かれません。
- 候補の上の1行は、打っている文字が無くなるまで出ています。知らせがいくつかあれば ` / ` でつなぎます。
- 同じ知らせは、状態が変わるまで1回だけ出ます。設定の誤りは、直した後にまた誤れば、もう一度知らせます。
- 知らせが出ても、打鍵は止まりません。辞書を直したら `ibus restart` してください。

## 既知の制限

- キーを離したことをエンジンに伝えないアプリでは、SandS が働きません。
- SandS でスペースだけを押して離すと、エンジンがスペースをアプリへ送り返して空白を1つ入れます。古い Qt5 の
  アプリや XIM でつながるアプリでは、このスペースが届かないことがあります。
