# libsekka C ABI コントラクト

**ブランチ**: `001-fcitx5-sekka-impl`
**作成日**: 2026-03-03

## 概要

libsekkaが公開するC ABI関数の一覧。fcitx5-sekka（C++）側は
このインターフェースのみを通じてlibsekkaと通信する。
すべての関数は`sekka_`プレフィックスを持つ。

**修正済みの乖離（01.2-04で発見、コードレビュー後に修正）:**
`libsekka/cbindgen.toml`の`[fn] prefix = "sekka_"`設定が誤っており、
`cbindgen`が自動生成する`sekka.h`（`.sekka-prefix/include/sekka/sekka.h`）の
全関数宣言の戻り値型の直前に、識別子として不正な`sekka_`という字句が
そのまま挿入されていた
（例: `sekka_ struct SekkaSekkaContextFfi *sekka_context_new(void);`）。
`[fn] prefix`は「関数宣言の前後に差し込むトークン」（`__declspec`などの
エクスポートマクロ用）であって関数名のプレフィックスではなく、Rust側の
関数はもともと`sekka_*`という名前なので、この設定は冗長なうえに生成ヘッダを
壊していた。`fcitx5-sekka/src/sekka.h`が手書きで正しい宣言を独自に持つため
これまで誰も踏んでいなかった。`[fn]`セクションを削除して解消済みで、生成
ヘッダは`gcc -x c`／`g++ -x c++`の両方でコンパイルできることを確認した
（`.planning/WINDOWS.md` id 1 は`fixed`）。

本文書のC宣言は、実装（`libsekka/src/capi.rs`の`#[no_mangle] extern "C"`
関数）と`fcitx5-sekka/src/sekka.h`の手書き宣言を正として書かれている。
なお生成ヘッダの型名は`[export] prefix = "Sekka"`によって
`SekkaSekkaContextFfi`のように`Sekka`が重複する（Rust側の型名が既に
`SekkaContextFfi`のため）。本文書は手書き宣言側の`SekkaContextFfi`で表記する。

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

`sekka_context_process_key_event`はいかなる特定のkeysym（Ctrl-Jを含む）もトリガーとしてハードコードしない（D-108/D-110）。トリガーキーかどうかの判定はC++側（`fcitx5-sekka/src/sekka.cpp`、`Key::checkKeyList`）が`SekkaConfig::triggerKey`（既定値はCtrl-J。ユーザーが変更可能）に基づいて行い、一致したキーは`sekka_context_process_key_event`ではなく別関数`sekka_context_trigger()`へ渡される。トリガーの3つの状態依存の意味（初期状態でローマ字バッファが非空なら変換を開始し、確定表示状態なら選び直しを開始し、選び直し中なら次候補へ進む）はすべて`sekka_context_trigger()`側の契約であり、詳細は後述の「設定」セクション（`sekka_context_trigger`）を参照すること。トリガーキーとして一致しなかったキー（デフォルト設定のままであれば、文字通りのCtrl-Jであっても含む）が`sekka_context_process_key_event`に渡ってきた場合、そのキーは特別扱いされず、他のCtrl+英字キーと同様に下記の「それ以外の非文字キー」の分岐（ローマ字のまま確定して転送）に落ちる。

状態別のキー解釈（D-03/D-09/D-12）:

**入力中（Input状態）:**

| キー | 動作 |
|---|---|
| 文字キー（`a`-`z`、`A`-`Z`、`0`-`9`、`.` `,` `@` `:` `!` `[` `]` `?` `;` `'` `-`。D-20） | 確定表示状態ならまずコミットしてから、ローマ字バッファへ追加（大文字小文字を保持） |
| BackSpace | ローマ字バッファが非空ならバッファ末尾を1文字削除。確定表示状態ならコミットしてからアプリへ転送する（D-13） |
| 修飾キー単独（Shift/Control/Alt/Super/Caps_Lock/ISO_Level3_Shiftなど） | 未消費。状態・バッファ・確定表示中の候補を変えない |
| それ以外の非文字キー（Enter、Space、矢印、Escなど。トリガーキーとして一致しなかったCtrl-Jを含む） | ローマ字バッファが非空ならそのまま確定してキーを転送。確定表示状態ならコミットしてキーを転送する（D-12。例外なし） |

**選び直し中（Selecting状態）:**

| キー | 動作 |
|---|---|
| 次の候補 | Ctrl-J（既定の`triggerKey`であり、一致する限り`sekka_context_trigger()`経由で本動作になる。`sekka_context_process_key_event`は関与しない。`triggerKey`を変更した場合の非トリガー時Ctrl-Jの扱いは本表の他の非文字キー行に従う。詳細は「設定」セクションの`sekka_context_trigger`を参照） / Ctrl-N / Space |
| 前の候補 | Ctrl-P |
| 確定 | Enter / KP_Enter / Ctrl-M |
| 取消（元の第1候補のプリエディット表示に戻す。再コミットはしない） | Ctrl-G / `q`（小文字のみ） / Esc |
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
// 遅延コミットが発火したときだけ非NULLを返す。Ctrl-Jによる変換そのもの
// では NULL のままである（D-08改）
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
// 戻り値: candidatesに書き込んだスロット数。NULバイトを含む候補
// （CStringに変換できない）のスロットにはNULLが書かれるが、その分も
// 数に含む（folded todo / 01.2-REVIEW WR-01 → 01.4-REVIEW WR-01）。
// sekka_context_get_candidate_count（候補の総数、offset/max_countを
// 考慮しない）とは意味が異なる。呼び出し側はこの戻り値をそのまま
// sekka_free_candidate_list に渡すこと
int sekka_context_get_candidates(
    SekkaContextFfi *ctx,
    char **candidates,
    int max_count,
    int offset
);

// 指定インデックスの候補を選択する
void sekka_context_select_candidate(SekkaContextFfi *ctx, int index);

// いま表示されている文字列を確定する（D-15）
// Selectingなら選択中の候補を、確定表示状態ならプリエディット上の候補を
// committed_outputへ出す。フォーカス・入力メソッド切替・明示的リセットで
// 呼び出し側が使う
void sekka_context_confirm_candidate(SekkaContextFfi *ctx);

// 選択中の候補インデックスを取得する
// 戻り値: 選択中のインデックス。選択なし・NULLなら-1
int sekka_context_get_candidate_index(SekkaContextFfi *ctx);

// 候補リストのメモリを解放する
// count は sekka_context_get_candidates の戻り値をそのまま渡すこと。
// NULLスロットは読み飛ばす
void sekka_free_candidate_list(char **candidates, int count);
```

## 辞書管理

```c
// 不変フォーマットのマスター辞書を開く
// 戻り値: 辞書ハンドル。失敗時はNULL
// エラー種別が必要な場合は sekka_file_dict_new_with_error を使う
SekkaDictionaryFfi *sekka_file_dict_new(
    const char *path,
    const char *encoding
);

// 辞書ロード失敗の3種別（存在しない／開けない／壊れている）を
// out_error 経由で識別できる sekka_file_dict_new の拡張版（D-64）。
// out_error は NULL でもよい（その場合は何も書かない）。
//
// 各エラーコードが返る状況:
// - SEKKA_DICT_OK           = 0: 成功
// - SEKKA_DICT_ERROR_INVALID_ARG = 1: path が NULL、または非UTF-8パス
// - SEKKA_DICT_ERROR_NOT_FOUND   = 2: 指定パスにファイルが存在しない
//   （存在しないパスに対して空の辞書を新規作成することはしない）
// - SEKKA_DICT_ERROR_UNREADABLE  = 3: ファイルは存在するが開けない
//   （権限不足など）
// - SEKKA_DICT_ERROR_CORRUPT     = 4: マジック・バージョン・ヘッダCRC・
//   レコード範囲のいずれかが不正
// - SEKKA_DICT_ERROR_OTHER       = 5: 上記以外のエラー
//
// 戻り値: 辞書ハンドル。失敗時はNULL（out_errorに種別が書かれる）
enum SekkaDictError {
    SEKKA_DICT_OK = 0,
    SEKKA_DICT_ERROR_INVALID_ARG = 1,
    SEKKA_DICT_ERROR_NOT_FOUND = 2,
    SEKKA_DICT_ERROR_UNREADABLE = 3,
    SEKKA_DICT_ERROR_CORRUPT = 4,
    SEKKA_DICT_ERROR_OTHER = 5,
};

SekkaDictionaryFfi *sekka_file_dict_new_with_error(
    const char *path,
    const char *encoding,
    int *out_error
);

// ユーザー辞書を読み込む（読み書き可能）
SekkaDictionaryFfi *sekka_user_dict_new(
    const char *path,
    const char *encoding
);

// 辞書を破棄する
void sekka_free_dictionary(SekkaDictionaryFfi *dict);

// コンテキストに辞書リストを設定する
// 挙動: 渡された辞書リストのうち mode() が ReadWrite の辞書を
// 先頭へ安定並び替えしてから保持する（同じモード内の相対順序は
// 呼び出し側が渡した順のまま保たれる）。数字始まり・記号の入力形
// （辞書リスト順で候補順序が決まる分岐）で学習した語が先頭に来る
// ことを、呼び出し側の渡し順に依存せずlibsekka側が保証するため
// （D-39）。この関数のシグネチャ・戻り値・追加のC関数は無い（D-36）。
//
// 副作用（重要）: 辞書リストを入れ替える前に内部で
// sekka_context_reset() 相当の処理が走り、ローマ字バッファ・
// プリエディット・候補リストに加えて、未送信の確定表示候補
// （last_commit。Ctrl-Jでプリエディットに置かれた語）も
// 無条件に破棄される。呼び出し側は、捨ててはいけない入力が
// ありうる文脈（設定リロード等）では、この関数を呼ぶ前に
// sekka_context_confirm_candidate() + sekka_context_poll_output()
// でコミットを済ませること。fcitx5-sekka側では
// SekkaState::reset(true) がこの手順をまとめている
// （01.2-REVIEW WR-03 / 01.4-REVIEW CR-01）。
void sekka_context_set_dictionaries(
    SekkaContextFfi *ctx,
    SekkaDictionaryFfi **dicts,
    int count
);

// コンテキストが参照する全辞書をディスクに保存する
//
// 戻り値: 0=成功、非0=エラー。Phase 4（D-102）で実装が実際にこれを
// 返すようになった。それ以前は常に0を返すだけのno-opスタブであり、
// この契約は実装に守られていなかった。
//
// 副作用（重要）: コンテキストが保持するすべての辞書へ save() の呼び出しを
// 指示する。読み取り専用辞書は何もしない（Dictionary::save() の既定実装が
// Ok(()) を返す）。1つでも保存に失敗すれば非0を返す（他の辞書への保存は
// 試行し続ける。最初のエラーだけを保持する）。辞書が1つも設定されていない
// コンテキストに対しては保存すべきものが無いので0を返す（no-op成功）。
//
// 呼び出し側の責務: 非0が返っても**入力処理を止めてはならない**
// （D-35/D-102。学習の失敗が入力をブロックしない）。ユーザーへの通知は
// FR-009 / Phase 5 の担当であり、本APIの呼び出し側は警告ログに留めること
// （fcitx5-sekka側は `SekkaEngine::save()` から呼び、非0を`FCITX_WARN`へ
// 出す。読み・語・候補列は出さない）。
//
// いつ呼ぶか: fcitx5の`AddonInstance::save()`（終了時・idle saveタイマー・
// 明示的な保存要求）から呼ぶ（04-SAVE-TIMING.mdが確定した選択②）。本フェーズ
// では辞書リロード直前の明示保存（選択③）は採用していない——
// `reloadDictionaries()`は`Arc`のDrop経由で既に保存経路を構造的に通っている
// ため、新しい保証を追加しない。
int sekka_context_save_dictionaries(SekkaContextFfi *ctx);

// 辞書ハンドル単体をディスクに保存する（D-102）
//
// 戻り値: 0=成功、非0=エラー。
//
// 存在理由: `sekka_context_save_dictionaries`は`SekkaContextFfi*`
// （＝入力コンテキスト）を要求するため、fcitx5の`AddonInstance::save()`が
// 呼ばれた瞬間に入力コンテキストが1つも存在しない場合、辿る先が無く
// 何も保存されない。エンジンは辞書ハンドル（例: `userDict_`）を常に
// 自分で保持しているため、辞書ハンドル単位のこのAPIがあれば入力
// コンテキストの有無に関わらず保存できる——この穴を構造的に塞ぐ。
// 読み取り専用辞書ハンドルに対しても`Dictionary::save()`の既定実装
// （`Ok(())`）により安全に0を返す。
int sekka_dictionary_save(SekkaDictionaryFfi *dict);
```

## 設定

```c
// 変換トリガーが押されたことを通知する（D-110）
//
// トリガーは状態によって3通りの意味を持つ: 初期状態でローマ字バッファが
// 非空なら変換を開始し、確定表示状態なら選び直しを開始し、選び直し中なら
// 次候補へ進む。この3分岐はlibsekka内部（SekkaContext::process_key）に
// 閉じており、この関数はC++側が持つ「トリガーキーが押された」という
// 1ビットの情報を渡すだけである。
//
// キー正規化とKeyListの合致判定（fcitx::Key::checkKeyList）はC++側
// （fcitx5-sekka/src/sekka.cpp）の責務であり、この関数はkeysym/modifiers
// を一切受け取らない。
//
// 戻り値: イベントを消費した場合は1、無視した場合は0。NULLポインタや
// パニック時も0を返す。
int sekka_context_trigger(SekkaContextFfi *ctx);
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
  `sekka_free_candidate_list()`でまとめて解放する。この`count`は
  `sekka_context_get_candidates()`が書き込んだスロット数（NULLスロット
  を含む）と常に一致する契約で、解放の走査範囲はその数に従う
- NULL引数に対してはすべての関数が安全に動作する（no-op）

## エラーハンドリング

- ポインタを返す関数: 失敗時はNULLを返す
- int戻り値の関数: 0=成功、非0=エラーコード
- FFI境界でのRustパニックは`catch_unwind`で捕捉し、エラーコードに変換する

## 呼び出し規約

`sekka_context_process_key_event`が1（消費した）を返したら、呼び出し側（fcitx5-sekka）は次の順序で処理すること:

1. `sekka_context_poll_output`が返した文字列があれば確定出力する
2. プリエディットを更新し、`sekka_context_get_candidate_count`が0より大きいときだけ候補ウィンドウを表示する
3. `sekka_context_take_forward_key`が1ならキーを転送する

候補数が0より大きいのは選び直し中（Selecting状態）だけである。通常の変換フロー（Ctrl-Jによるプリエディット表示）では候補ウィンドウは一切表示されない。

## フォーカス・リセット時の呼び出し規約（D-14/D-15）

libsekkaはfcitx5のイベント型を知らないため（D-10のレイヤ分離）、フォーカス喪失か同一アプリ内リセットかの判断は呼び出し側（fcitx5-sekka）の責務である。

- **実フォーカス喪失**（fcitx5の`EventType::InputContextFocusOut`）では、呼び出し側は`sekka_context_confirm_candidate`を呼ばず、`sekka_context_reset`だけを呼ぶこと。プリエディットに残っていた未送信の語は破棄され、どのアプリケーションにも送られない（D-14）。
- **同一アプリ内の入力メソッド切替**（`EventType::InputContextSwitchInputMethod`）や**クライアントの明示的リセット**では、呼び出し側は`sekka_context_confirm_candidate` → `sekka_context_poll_output`による確定出力 → `sekka_context_reset`の順に呼ぶこと。表示中の語は同じアプリへコミットしてから状態を消す（D-15）。
- **未知のイベント種別**は前者（何も送らない）側へ倒すこと。安全側のフォールバックとして、`sekka_context_confirm_candidate`を呼ばないほうを既定とする。
