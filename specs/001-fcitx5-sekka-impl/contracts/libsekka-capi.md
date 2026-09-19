# libsekka C ABI コントラクト

**ブランチ**: `001-fcitx5-sekka-impl`
**作成日**: 2026-03-03

## 概要

libsekkaが公開するC ABI関数の一覧。fcitx5-sekka（C++）側は
このインターフェースのみを通じてlibsekkaと通信する。
すべての関数は`sekka_`プレフィックスを持つ。

## コンテキスト管理

```c
// 新しいSekkaコンテキストを作成する
// 戻り値: 不透明ポインタ。失敗時はNULL
SekkaContextFfi *sekka_context_new(void);

// コンテキストを破棄し、関連するメモリを解放する
void sekka_context_free(SekkaContextFfi *ctx);

// コンテキストの状態をリセットする（入力バッファ、候補をクリア）
void sekka_context_reset(SekkaContextFfi *ctx);
```

## キーイベント処理

```c
// キーイベントを処理する
// 戻り値: 1=イベントを消費した、0=消費しなかった
int sekka_context_process_key_event(
    SekkaContextFfi *ctx,
    uint32_t keysym,
    uint32_t modifiers,
    int is_release
);

// 呼び出し側が確定出力とプリエディット更新の後に、直前のキーイベントの
// 生のキーをアプリへ転送すべきかを取り出す（D-03/D-09）
// 戻り値: 1=転送すべき、0=不要。取り出すと内部値は0に戻る。NULLなら0
int sekka_context_take_forward_key(SekkaContextFfi *ctx);
```

`modifiers`のビット定義（fcitx5の`KeyState`と同じ値。Shiftはkeysymの大文字で表すのでビットは使わない）:

| ビット | 意味 |
|---|---|
| `0x4` | Ctrl |
| `0x8` | Alt |
| `0x40` | Super |

Ctrl-J（`keysym == 'j'` または `'J'`、`modifiers`のCtrlビットが立っている）の意味は状態によって変わる（D-04/D-06/D-08）:

- ローマ字バッファが非空（Input状態）なら、第1候補をそのまま確定出力する（候補ウィンドウは出さない）
- ローマ字バッファが空で、直前に確定した内容がある（確定直後、他のキーを挟んでいない）なら、その確定を取り消して選び直しモードに入る
- 選び直しモード（Selecting状態）中なら、次の候補へ進む
- それ以外（バッファが空で直前確定もない）は消費しない（戻り値0）

状態別のキー解釈（D-03/D-09）:

**入力中（Input状態）:**

| キー | 動作 |
|---|---|
| 文字キー（`a`-`z`、`A`-`Z`、`-`） | ローマ字バッファへ追加（大文字小文字を保持） |
| BackSpace | ローマ字バッファ末尾を1文字削除（バッファが空なら未消費） |
| Ctrl-J（バッファ非空） | 第1候補を即確定する |
| Ctrl-J（バッファ空・確定直後） | 選び直しモードに入る |
| 修飾キー単独（Shift/Control/Alt/Super/Caps_Lock/ISO_Level3_Shiftなど） | 未消費。状態・バッファ・直前確定を変えない |
| それ以外の非文字キー（Enter、Space、記号、数字、矢印、Escなど） | ローマ字バッファの内容をそのまま確定し、そのキーもアプリへ転送する（バッファが空なら未消費） |

**選び直し中（Selecting状態）:**

| キー | 動作 |
|---|---|
| 次の候補 | Ctrl-J / Ctrl-N / Space |
| 前の候補 | Ctrl-P |
| 確定 | Enter / KP_Enter / Ctrl-M |
| 取消（元の確定語に戻す） | Ctrl-G / `q`（小文字のみ） / Esc |
| 漢字の第1候補へ | Ctrl-A |
| ひらがな候補へ | Ctrl-U |
| カタカナ候補へ | Ctrl-I / Ctrl-K |
| 半角英数候補へ | Ctrl-L |
| 全角英数候補へ | Ctrl-E |
| その他のキー（Alt/Super付きのキーを含む） | 選択中の候補で確定し、そのキーから入力を続ける（非文字キーなら転送） |

## プリエディット取得

```c
// プリエディット文字列を取得する
// 戻り値: UTF-8文字列。呼び出し側はsekka_free_stringで解放する
char *sekka_context_get_preedit(SekkaContextFfi *ctx);

// プリエディットのカーソル位置を取得する
int sekka_context_get_preedit_cursor_pos(SekkaContextFfi *ctx);

// コミット済み出力文字列を取得しバッファをクリアする
// 戻り値: UTF-8文字列。呼び出し側はsekka_free_stringで解放する
char *sekka_context_poll_output(SekkaContextFfi *ctx);
```

## 候補リスト操作

```c
// 現在の候補数を取得する
int sekka_context_get_candidate_count(SekkaContextFfi *ctx);

// 候補リストを取得する
// candidates: char*配列へのポインタ（呼び出し側が確保）
// max_count: 配列の最大要素数
// offset: 取得開始オフセット
// 戻り値: 実際に格納した候補数
int sekka_context_get_candidates(
    SekkaContextFfi *ctx,
    char **candidates,
    int max_count,
    int offset
);

// 指定インデックスの候補を選択する
void sekka_context_select_candidate(SekkaContextFfi *ctx, int index);

// 選択中の候補を確定する
void sekka_context_confirm_candidate(SekkaContextFfi *ctx);

// 直前の確定語をアプリから削除すべき文字数を取り出す
// 単位はUnicode文字数（fcitx5のdeleteSurroundingTextと同じUCS4文字数で、
// バイト数ではない）。取り出すと内部値は0に戻る。
// 選び直しに入ったキーイベントでだけ非0を返す。NULLなら0
int sekka_context_take_pending_delete(SekkaContextFfi *ctx);

// 選択中の候補インデックスを取得する
// 戻り値: 選択中のインデックス。選択なし・NULLなら-1
int sekka_context_get_candidate_index(SekkaContextFfi *ctx);

// 候補リストのメモリを解放する
void sekka_free_candidate_list(char **candidates, int count);
```

## 辞書管理

```c
// ファイル辞書（マスター辞書）を読み込む
// 戻り値: 辞書ハンドル。失敗時はNULL
SekkaDictionaryFfi *sekka_file_dict_new(
    const char *path,
    const char *encoding
);

// ユーザー辞書を読み込む（読み書き可能）
SekkaDictionaryFfi *sekka_user_dict_new(
    const char *path,
    const char *encoding
);

// 辞書を破棄する
void sekka_free_dictionary(SekkaDictionaryFfi *dict);

// コンテキストに辞書リストを設定する
void sekka_context_set_dictionaries(
    SekkaContextFfi *ctx,
    SekkaDictionaryFfi **dicts,
    int count
);

// ユーザー辞書をファイルに保存する
// 戻り値: 0=成功、非0=エラー
int sekka_context_save_dictionaries(SekkaContextFfi *ctx);
```

## 設定

```c
// 変換トリガーキーを設定する
void sekka_context_set_trigger_key(
    SekkaContextFfi *ctx,
    uint32_t keysym,
    uint32_t modifiers
);

// あいまい検索の閾値を設定する（0.0〜1.0）
void sekka_context_set_fuzzy_threshold(
    SekkaContextFfi *ctx,
    double threshold
);
```

## ユーティリティ

```c
// sekka_*関数が返した文字列を解放する
void sekka_free_string(char *str);

// ライブラリバージョンを取得する
const char *sekka_get_version(void);
```

## メモリ管理規約

- `sekka_*_new()`が返したポインタは対応する`sekka_*_free()`で解放する
- `char*`を返す関数の戻り値は`sekka_free_string()`で解放する
- `sekka_context_get_candidates()`が書き込んだ`char**`配列の各要素は
  `sekka_free_candidate_list()`でまとめて解放する
- NULL引数に対してはすべての関数が安全に動作する（no-op）

## エラーハンドリング

- ポインタを返す関数: 失敗時はNULLを返す
- int戻り値の関数: 0=成功、非0=エラーコード
- FFI境界でのRustパニックは`catch_unwind`で捕捉し、エラーコードに変換する

## 呼び出し規約

`sekka_context_process_key_event`が1（消費した）を返したら、呼び出し側（fcitx5-sekka）は次の順序で処理すること:

1. `sekka_context_take_pending_delete`が返した文字数だけ、確定済みテキストをアプリから削除する（`InputContext::deleteSurroundingText`が使えればそれを、使えなければ`BackSpace`のforwardKeyをベストエフォートで代用する）
2. `sekka_context_poll_output`が返した文字列があれば確定出力する
3. プリエディットを更新し、`sekka_context_get_candidate_count`が0より大きいときだけ候補ウィンドウを表示する
4. `sekka_context_take_forward_key`が1ならキーを転送する

候補数が0より大きいのは選び直し中（Selecting状態）だけである。通常の変換フロー（Ctrl-Jによる即確定）では候補ウィンドウは一切表示されない。
