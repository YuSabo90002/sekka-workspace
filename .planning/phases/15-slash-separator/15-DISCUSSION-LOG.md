# Phase 15: スラッシュ区切り - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-10-11
**Phase:** 15-スラッシュ区切り
**Areas discussed:** ① BackSpace、② 後ろが空の保留 `/` に Ctrl-J、③ SLASH-03/04 の境目、④ フォーカス喪失・IM 切替・Ctrl-R

議論の進め方：操作モデルの論点なので、AskUserQuestion の一括質問は使っていない。打鍵列の表をテキストで示し、1論点ずつ決めた。最初に、保留した `/` をローマ字バッファ先頭の `/` として表す案（D-219）を土台として示した。

---

## ① BackSpace

| Option | Description | Selected |
|--------|-------------|----------|
| 案1：`/` ごと戻す | `Linux/nihongi` Ctrl-J BS → preedit `/nihong`。変換をやめると「Linux/nihong 」 | ✓ |
| 案2：`/` は戻さない | BS → `nihong`。変換をやめると「Linuxnihong 」（`/` が黙って消える） | |

保留の `/` だけが残るときの BS は、`/` を消すだけの案を唯一成立する案として示した。`Linux` を preedit に戻す案は旧 D-08 と同じ形なので除外した。

**User's choice:** 案1

## ② 後ろが空の保留 `/` に Ctrl-J（`Linux/` Ctrl-J）

| Option | Description | Selected |
|--------|-------------|----------|
| 案P：何もしない（キーは消費する） | `/` は保留のまま。本家と同じ | ✓ |
| 案Q：`/` を捨てる | `/` が黙って消える | |
| 案R：`/` を文字として確定する | 「Linux/」になる。Ctrl-J の意味が後ろの有無で逆になる | |

**User's choice:** 案P

## ③ SLASH-03/04 の境目

`Z//nihongo` Ctrl-J（11打）と `nihongo` Ctrl-J `/` `eigo` Ctrl-J（14打 → 日本語/英語）を1打ずつの表で示し、https://、行頭の `//`、`a/b/c` Ctrl-J は結果の表で示した。

**User's choice:** 良い（表のとおり）

## ④ フォーカス喪失・IM 切替・Ctrl-R

フォーカス喪失と IM 切替では、`/` をローマ字と同じに捨てる（D-14／D-15）。Ctrl-R では、変換後の登録の読みに `/` を含めず、変換前は Ctrl キーの経路に乗せる。登録中も同じ規則（`TCP/IP`）。いずれも推奨案だけを示した。

**User's choice:** 良い

## Claude's Discretion

- 保留の内部表現の細部、`/` の分岐の置き場所と名前、単体テストの置き場所、プランの分け方

## Deferred Ideas

なし。キーワードで一致した TODO 3件は取り込んでいない（CONTEXT.md の Reviewed Todos を参照）。
