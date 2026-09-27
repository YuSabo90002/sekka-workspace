# Stack Research

**Domain:** fcitx5 IME アドオン（C++20）＋ Rust 変換エンジン（C ABI） — 単語登録モードと Alt 素通しの追加
**Researched:** 2026-09-27
**Confidence:** HIGH（fcitx5 本体ソース `/tmp/fcitx5-repo`＝5.1.23、Nix store の 5.1.16/5.1.19 ヘッダ、および本プロジェクトの `fcitx5-sekka/src/sekka.cpp`・`libsekka/src/capi.rs`・`libsekka/src/context.rs`・`libsekka/src/dictionary/user_dict.rs` を直接読んで確認。バージョン下限 5.1.13 の API 面は 5.1.13〜5.1.23 の全ヘッダで不変）

## Recommended Stack

### Core Technologies

新機能2つとも**新しいコア技術は不要**。既存の Rust 2021（libsekka）／C++20（fcitx5-sekka、fcitx5 >= 5.1.13）の上で完結する。

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| fcitx5 core（`fcitx-utils`/`fcitx`） | >= 5.1.13（既存下限を維持） | `Key`/`KeyStates`/`InputContext::forwardKey`/`InputPanel` | Alt 素通しは `fcitx::Key` の構築とビットマスク操作だけで実現できる。登録モードの UI も既存の `Text`/`InputPanel` の枠内（`setPreedit`/`setClientPreedit`/`setAuxUp`/`setAuxDown`）で足りる。新しいアドオン依存もフロントエンド固有 API も不要 |
| Rust 2021（libsekka） | 既存（`Cargo.toml` `edition = "2021"`, `version = "0.3.0"`） | 登録モードの状態遷移とユーザー辞書書き込み | 登録は「読みを保持したまま Sekka 自身の変換で単語を組み立てる」だけなので、既存の `SekkaContext` の状態機械（`ConversionState`）に一状態を足す形で表現でき、変換ロジック自体（ローマ字→かな漢字、候補生成）を再利用できる |
| sled 0.34.7（既存、`user_dict.rs`） | 0.34.7（`Cargo.lock` 固定） | ユーザー辞書への書き込み | `UserDict::record_selection` がすでに「無ければ作る・あれば頻度を足す」の CAS 書き込み＋在庫の romaji/SymSpell インデックス更新まで一気通貫で実装済み。単語登録はこの経路にそのまま乗る（後述） |

### Supporting Libraries

新規追加ライブラリは**なし**。既存 API の再利用と、既存パターンに沿った薄い拡張のみ。

| Library / API | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `fcitx::Key` / `fcitx::Flags<KeyState>` | fcitx5-utils（既存下限のまま） | Alt を外したキーの構築 | 転送直前に `event.rawKey().states().unset(KeyState::Alt)` で Alt ビットだけを落とした `KeyStates` を作り、`Key(sym, states, code)` で組み直して `ic_.forwardKey(...)` に渡す。手書きの `& ~0x8` より `unset()` の方が意図が読める（`fcitx-utils/flags.h:103` `constexpr Flags unset(Enum f) const`） |
| `fcitx::InputPanel::setAuxUp` / `setAuxDown` | fcitx5-core（既存下限のまま。`inputpanel.h:61,64`） | 登録モードのプロンプト表示 | 現状 `sekka.cpp` は `setPreedit`/`setClientPreedit` しか使っていない。登録モードでは `ic_.inputPanel().setAuxUp(Text("単語登録: " + reading))` のように読みや状態を aux 行に出し、単語そのものは今まで通り preedit（＋候補ウィンドウ）に置くのが素直な棲み分け |
| `fcitx::Text` / `fcitx::TextFormatFlag` | fcitx5-core（既存） | 登録モードの見た目の区別 | `TextFormatFlag::HighLight`/`Underline` 等で登録モードの preedit を通常変換と視覚的に区別できる（他エンジンでの一般的な用法）。新しい依存は増えない |
| `libsekka::UserDict::record_selection(reading, word)`（既存、`user_dict.rs:160`） | 既存 | 単語登録の書き込み経路そのもの | 「読み → 候補配列（JSON）」への CAS な read-modify-write、無ければ `frequency=1` で新規作成、成功後に `roman_index`（D-73）と `symspell_index`（D-95）へ同期挿入——という単語登録に必要な処理が**まさにこの関数の既存実装そのもの**。新しい sled 書き込みパターンを考える必要がない（後述） |

## Installation

```bash
# 新規パッケージは無い。既存のとおり:
# libsekka
cargo build --release  # Cargo.toml に変更なし

# fcitx5-sekka
cmake --build build    # CMakeLists.txt の find_package(Fcitx5Core 5.1.13 REQUIRED) は変更なし
```

## Alternatives Considered

| Recommended | Alternative | When to Use Alternative |
|-------------|-------------|--------------------------|
| `event.rawKey().states().unset(KeyState::Alt)` で Alt だけ外した `Key` を作って `forwardKey` する | `event.rawKey().sym()` だけを渡し `code=0` で転送する | 使わない。`code` を渡さないと waylandim/xim は xkb の現在の state から keysym→keycode を逆引きする経路に落ち（`waylandimserverv2.cpp:630-649`, `xim.cpp:418-441`）、実キーコードを保持したまま渡すより不確実になる。実キーイベントには常に `rawKey().code()` が入っているので、そのまま使うほうが確実 |
| 単語登録用に libsekka へ薄い C ABI 関数（例: `sekka_context_confirm_registration` のような専用エントリ）を1本足し、内部で既存 `UserDict::record_selection` を呼ぶ | `fcitx5-sekka` 側から直接 sled や `UserDict` を触る | 採らない。`fcitx5-sekka` は `SekkaDictionaryFfi`/`SekkaContextFfi` という不透明ポインタしか持たず、sled や `Dictionary` トレイトを知らない。境界（Rust=変換とデータ、C++=UI とキー判定）を保つなら、登録の「確定」操作も既存の C ABI 関数群（`sekka_context_*`）と同じ層に置く |
| 登録モードの UI を既存の preedit／候補ウィンドウ機構の中に留める | 新しいポップアップ/ダイアログを fcitx5 の別 UI コンポーネントとして作る | 採らない。fcitx5 の入力メソッドは preedit・aux・候補窓の3枠が基本で、これ以上のカスタム UI は configtool 等の GUI 側の話になり、IME 内蔵の軽量な登録モードという要求（本家 Ctrl-R 相当）にはむしろ過剰 |

## What NOT to Use

| Avoid | Why | Use Instead |
|-------|-----|-------------|
| `fcitx5-sekka` 側で `libxkbcommon` を直接リンクして keysym→keycode 変換を自前実装する | 各フロントエンド（waylandim/xim）がすでに `xkb_state_key_get_one_sym` 等で自分の xkb 状態から解決している（`waylandimserverv2.cpp:634-641`, `xim.cpp:428-440`）。アドオン側で二重に持つ意味がなく、`event.rawKey().code()` をそのまま使えば不要な依存が増えるだけ | `event.rawKey().code()` を保持したまま `Key` を再構築して渡す（`code` が非0なら各フロントエンドは keysym 逆引きをスキップする） |
| libsekka に新しい KVS/クレート（例: `rocksdb`, `redb`）を登録用に追加する | D-61 で sled 以外を検討済み、ユーザー辞書は既に sled で確定運用中。登録も「読み→候補配列」という同じデータモデルの追記に過ぎず、新しいストレージ層を正当化する要件がない | 既存 `UserDict`（sled 0.34.7）をそのまま使う |
| Alt 修飾を落とすために `Key::normalize()` を使う | `normalize()` は「設定ファイルとの比較用に Ctrl/Alt/Shift/Super だけを残し、a-z/A-Z では Shift を畳む」ための関数（`key.h:154-158`、実際に `sekka.cpp:114-134` でトリガー判定にのみ使われている）。転送用の実キーの再構成には向かない。副作用として code を保持しない構築経路に迷い込みやすい | `Flags::unset(KeyState::Alt)` で必要なビットだけを落とす |

## Stack Patterns by Variant

**Alt 素通し（転送するキーの構築）:**
- `sekka.cpp` の `SekkaState::keyEvent()` 内、`ic_.forwardKey(event.rawKey(), false)` を呼んでいる箇所（167行目付近）を、Alt が立っている場合だけ Alt を外した `Key` に差し替える
- 具体形: `Key raw = event.rawKey(); if (raw.states().test(KeyState::Alt)) { raw = Key(raw.sym(), raw.states().unset(KeyState::Alt), raw.code()); } ic_.forwardKey(raw, false);`
- 理由: waylandim/xim/dbusfrontend の3フロントエンドはいずれも `rawKey().states()` をビットマスクとしてほぼそのまま下流（Wayland 仮想キーボードの modifiers、XCB の `state`、D-Bus 経由の modifiers 整数）へ渡すだけで、フロントエンド側で「Alt を外す」変換はしてくれない（`waylandimserverv2.cpp:630-649`／`xim.cpp:418-448`／`dbusfrontend.cpp:277-291` を確認）。Alt を外す責務はアドオン側に置くしかない
- 既存の `libsekka` 側（`capi.rs` の `dispatch_input`）はすでに Alt 単体を「非文字キー」と同じ扱いで forward_key=true にしている（`other = (modifiers & (MOD_ALT | MOD_SUPER)) != 0` の分岐、`capi.rs:227-276`）ため、**libsekka 側の変更は基本的に不要**——C++ 側で転送直前の `Key` を差し替えるだけで要件を満たせる可能性が高い。ただし「変換中（ローマ字未確定）に Alt+キーが来た場合の挙動」はこの分岐が `flush_last_commit()` を経由して未確定ローマ字を確定させてから転送する現行仕様に乗るため、discuss-phase で打鍵列として確認すること（PROJECT.md の持ち越し事項）
- Alt+Shift の扱いは `KeyState::Alt_Shift`（`Alt | Shift` の合成値、`keysym.h:29`）がすでに定義済みなので、区別が必要になった場合も新しい概念を持ち込まずに判定できる

**単語登録モード（読みの保持と単語の組み立て）:**
- 読みは「変換対象のひらがな」＝現在 `SekkaContext` が保持している対象（`context.rs` の変換状態、`LastCommit`/`romaji_buffer` 相当の情報）から取り出す。新しいデータ型は不要で、既存の状態にモード用の1バリアントを足す形が既存コードのパターンに合う
- 単語の組み立てには、通常のかな漢字変換パス（`process_key`／`dispatch_input`）をそのまま登録モード用に再利用できる。preedit と候補ウィンドウの更新は `SekkaState::updatePreedit()` の既存ロジック（`sekka.cpp:194-236`）がそのまま使える
- 登録モードであることの表示は `ic_.inputPanel().setAuxUp(...)`（未使用の既存 API）を使う。preedit 本体は今まで通り

**単語登録の確定（sled への書き込み）:**
- 新しい sled 書き込みパターンは不要。`UserDict::record_selection(reading, word)`（`user_dict.rs:160-232`）が「無ければ `frequency=1` で新規作成、CAS で衝突しても安全、成功後に romaji インデックス（D-73）と SymSpell インデックス（D-95）へ挿入」まで全部やってくれる
- ただし現状これは `Dictionary` トレイトのメソッドで、呼び出し元は `SekkaContext::flush_last_commit()` の中の「学習」経路（`learn_pair` 経由、確定した候補の頻度を1増やす）に限定されている（`context.rs:491-510`）。単語登録はこれとは違う入口（Ctrl-R → 組み立て → Enter）から同じ `record_selection` を呼ぶ新しい呼び出し経路が要る、というのが実装上のギャップ。ストレージ層のパターンそのものは流用でよい
- 「あいまい検索にも乗る」（要件）は `record_selection` が呼ばれた時点で自動的に満たされる。索引更新を意識的に呼び分ける必要はない（既存コードのコメントにもあるとおり `record_selection` の2つの `insert` 呼び出しは冪等）

## Version Compatibility

| Package A | Compatible With | Notes |
|-----------|-----------------|-------|
| fcitx5 5.1.13〜5.1.23 | `Key`/`Flags::unset`/`InputPanel::setAuxUp`/`setAuxDown`/`TextFormatFlag` | いずれも `@since` タグの無い古参 API（`setRawKey` のような 5.0.4 以降の新しい API とは違う層）。5.1.13〜5.1.23 の全ヘッダで signature 不変を確認済み。今回の2機能のために fcitx5 の下限を上げる必要はない |
| sled 0.34.7 | `UserDict::record_selection` の CAS 実装 | `fetch_and_update` の挙動（`None` を返すとキー削除になる sled 内部仕様）に依存したコードなので、sled のマイナーバージョンを上げる場合はこの関数のコメント（`user_dict.rs:147-159`）ごと再確認すること。今回は sled のバージョン変更は不要 |
| libsekka C ABI（`capi.rs`） | `fcitx5-sekka`（`sekka.h`／cbindgen 生成ヘッダ） | 単語登録用に新しい `sekka_context_*` 関数を足す場合も、既存の「不透明ポインタ＋`catch_unwind`＋`sekka_`プレフィックス」の型パターンをそのまま踏襲すればよく、cbindgen/cargo-c のツールチェーン自体（flake.nix の `cargo-c`/`rust-cbindgen`）は変更不要 |

## Sources

- `/home/yuta/Documents/sekka-fcitx5/fcitx5-sekka/src/sekka.cpp`（HIGH, プロジェクト自身のソース） — 既存のキー転送・preedit 更新・辞書ロードの実装
- `/home/yuta/Documents/sekka-fcitx5/libsekka/src/capi.rs`（HIGH, プロジェクト自身のソース） — `dispatch_input`/`handle_selecting_key` の Alt/Ctrl/Super 分岐、C ABI 関数一覧
- `/home/yuta/Documents/sekka-fcitx5/libsekka/src/context.rs`（HIGH, プロジェクト自身のソース） — `flush_last_commit`／`learn_pair`／`LastCommit` の学習経路
- `/home/yuta/Documents/sekka-fcitx5/libsekka/src/dictionary/user_dict.rs`（HIGH, プロジェクト自身のソース） — `UserDict::record_selection` の sled CAS 書き込みと索引更新
- `/tmp/fcitx5-repo`（fcitx5 5.1.23 のソースチェックアウト、HIGH, 一次情報） — `src/lib/fcitx-utils/key.h`（`Key`/`normalize`/`checkKeyList`）, `src/lib/fcitx-utils/keysym.h`（`KeyState` のビット値）, `src/lib/fcitx-utils/flags.h`（`Flags::unset`）, `src/lib/fcitx/inputcontext.h`・`inputcontext.cpp`（`forwardKey`）, `src/lib/fcitx/event.h`（`KeyEventBase::rawKey/origKey/key`）, `src/lib/fcitx/inputpanel.h`（`setAuxUp`/`setAuxDown`）, `fcitx-utils/textformatflags.h`（`TextFormatFlag`）, `src/frontend/waylandim/waylandimserverv2.cpp`（`forwardKeyDelegate` の keycode/keysym/state 処理）, `src/frontend/xim/xim.cpp`（`forwardKeyImpl` の xcb state 処理）, `src/frontend/dbusfrontend/dbusfrontend.cpp`（`forwardKeyImpl` の D-Bus 転送）
- `/nix/store/*-fcitx5-5.1.16` および `*-fcitx5-5.1.19` のインストール済みヘッダ（HIGH, 一次情報） — 上記 API の signature が本プロジェクトの下限〜インストール環境の実バージョンで一致することの確認用
- `/home/yuta/Documents/sekka-fcitx5/libsekka/Cargo.toml`・`Cargo.lock`（HIGH, プロジェクト自身のソース） — sled 0.34.7／strsim 0.11.1／serde_json 1.0.149 の固定バージョン確認
- `/home/yuta/Documents/sekka-fcitx5/fcitx5-sekka/CMakeLists.txt`（HIGH, プロジェクト自身のソース） — `find_package(Fcitx5Core 5.1.13 REQUIRED)` の既存下限確認
- `/home/yuta/Documents/sekka-fcitx5/flake.nix`（HIGH, プロジェクト自身のソース） — `cargo-c`/`rust-cbindgen` のツールチェーン確認（変更不要）

---
*Stack research for: fcitx5 IME アドオンへの単語登録モード（Ctrl-R 相当）と Alt 素通しの追加（milestone v1.3）*
*Researched: 2026-09-27*
