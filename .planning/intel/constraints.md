# Constraints (from SPECs)

All 6 SPEC-classified documents in this ingest batch come from `specs/001-fcitx5-sekka-impl/`. Content is Japanese; extracted faithfully without translation.

---

## データモデル: SekkaContext（入力コンテキスト）
- source: specs/001-fcitx5-sekka-impl/data-model.md
- type: schema
- content:
  fcitx5のInputContext1つにつき1つのSekkaContextが対応する。フィールド: romaji_buffer (String, 未変換のローマ字入力バッファ), preedit (String, プリエディット表示用文字列), state (ConversionState), candidates (Vec<Candidate>), candidate_index (i32, -1=未選択), dictionaries (Vec<Dictionary>)。
  状態遷移: Input（入力中）--Ctrl-J--> Converting（変換中）--候補リスト構築完了--> Selecting（候補選択中）。Selecting: Enter→Committed（確定）→Inputに戻る、Esc→Inputに戻る（キャンセル）、Space/n→次候補、x/p→前候補。

## データモデル: Candidate（変換候補）
- source: specs/001-fcitx5-sekka-impl/data-model.md
- type: schema
- content:
  フィールド: display (String, 表示用文字列 例"漢字"), reading (String, 読み仮名 例"かんじ"), kind (CandidateKind), score (f64, Jaro-Winkler類似度 0.0〜1.0), frequency (u32, ユーザー辞書における選択頻度)。
  CandidateKind列挙型: Kanji（漢字）, Hiragana（ひらがな）, Katakana（カタカナ）, KanjiWithOkuri（送り仮名付き漢字）。

## データモデル: Dictionary（辞書）
- source: specs/001-fcitx5-sekka-impl/data-model.md
- type: schema
- content:
  フィールド: path (PathBuf), mode (DictionaryMode), encoding (String), backend (sled::Db)。DictionaryMode列挙型: ReadOnly（マスター辞書: 読み取り専用）, ReadWrite（ユーザー辞書: 読み書き可能）。
  辞書エントリ形式: キー=読み仮名文字列（UTF-8）、値=候補リスト（シリアライズされたVec<DictEntry>）。

## データモデル: DictEntry（辞書エントリ）
- source: specs/001-fcitx5-sekka-impl/data-model.md
- type: schema
- content:
  フィールド: word (String, 変換結果の文字列), annotation (Option<String>, 注釈), frequency (u32, 選択頻度・ユーザー辞書のみ)。

## データモデル: RomajiRule（ローマ字変換規則）
- source: specs/001-fcitx5-sekka-impl/data-model.md
- type: schema
- content:
  フィールド: input (String, ローマ字入力パターン 例"ka"), output (String, 変換結果のかな 例"か"), remaining (String, 未消費の入力 例促音処理の残り)。

## データモデル: ConversionRequest（変換リクエスト）
- source: specs/001-fcitx5-sekka-impl/data-model.md
- type: schema
- content:
  Ctrl-J押下時に生成。フィールド: raw_input (String), kana_reading (String), mode (ConversionMode), okuri_position (Option<usize>)。
  ConversionMode列挙型: HiraganaOnly（全小文字: "kanji"→"かんじ"）, KanjiConvert（先頭大文字: "Kanji"→"漢字"）, KanjiWithOkuri（途中大文字: "kanJi"→"感じ"）, OkuriMarker（送り仮名マーカー: "OkonaU"→"行う"）。

## データモデル: リレーションシップとバリデーション規則
- source: specs/001-fcitx5-sekka-impl/data-model.md
- type: schema
- content:
  リレーションシップ: SekkaContext 1──* Candidate、SekkaContext 1──* Dictionary、Dictionary 1──* DictEntry、SekkaContext 1──1 ConversionRequest（変換時のみ）。
  バリデーション規則: romaji_buffer=ASCII文字（a-z, A-Z）のみ許容; candidate_index: -1 ≤ index < candidates.len(); score: 0.0 ≤ score ≤ 1.0; frequency: 0以上の整数; ユーザー辞書は排他ロックで同時書き込みを防止。

---

## libsekka C ABI: コンテキスト管理
- source: specs/001-fcitx5-sekka-impl/contracts/libsekka-capi.md
- type: api-contract
- content:
  `SekkaContextFfi *sekka_context_new(void);` （不透明ポインタ、失敗時NULL）
  `void sekka_context_free(SekkaContextFfi *ctx);`
  `void sekka_context_reset(SekkaContextFfi *ctx);` （入力バッファ、候補をクリア）

## libsekka C ABI: キーイベント処理
- source: specs/001-fcitx5-sekka-impl/contracts/libsekka-capi.md
- type: api-contract
- content:
  `int sekka_context_process_key_event(SekkaContextFfi *ctx, uint32_t keysym, uint32_t modifiers, int is_release);` 戻り値: 1=イベントを消費した、0=消費しなかった。

## libsekka C ABI: プリエディット取得
- source: specs/001-fcitx5-sekka-impl/contracts/libsekka-capi.md
- type: api-contract
- content:
  `char *sekka_context_get_preedit(SekkaContextFfi *ctx);` （UTF-8文字列、sekka_free_stringで解放）
  `int sekka_context_get_preedit_cursor_pos(SekkaContextFfi *ctx);`
  `char *sekka_context_poll_output(SekkaContextFfi *ctx);` （コミット済み出力取得しバッファをクリア）

## libsekka C ABI: 候補リスト操作
- source: specs/001-fcitx5-sekka-impl/contracts/libsekka-capi.md
- type: api-contract
- content:
  `int sekka_context_get_candidate_count(SekkaContextFfi *ctx);`
  `int sekka_context_get_candidates(SekkaContextFfi *ctx, char **candidates, int max_count, int offset);` （呼び出し側が配列確保、戻り値=実際に格納した候補数）
  `void sekka_context_select_candidate(SekkaContextFfi *ctx, int index);`
  `void sekka_context_confirm_candidate(SekkaContextFfi *ctx);`
  `void sekka_free_candidate_list(char **candidates, int count);`

## libsekka C ABI: 辞書管理
- source: specs/001-fcitx5-sekka-impl/contracts/libsekka-capi.md
- type: api-contract
- content:
  `SekkaDictionaryFfi *sekka_file_dict_new(const char *path, const char *encoding);` （マスター辞書、失敗時NULL）
  `SekkaDictionaryFfi *sekka_user_dict_new(const char *path, const char *encoding);` （ユーザー辞書、読み書き可能）
  `void sekka_free_dictionary(SekkaDictionaryFfi *dict);`
  `void sekka_context_set_dictionaries(SekkaContextFfi *ctx, SekkaDictionaryFfi **dicts, int count);`
  `int sekka_context_save_dictionaries(SekkaContextFfi *ctx);` （0=成功、非0=エラー）

## libsekka C ABI: 設定
- source: specs/001-fcitx5-sekka-impl/contracts/libsekka-capi.md
- type: api-contract
- content:
  `void sekka_context_set_trigger_key(SekkaContextFfi *ctx, uint32_t keysym, uint32_t modifiers);`
  `void sekka_context_set_fuzzy_threshold(SekkaContextFfi *ctx, double threshold);` （0.0〜1.0）

## libsekka C ABI: ユーティリティ
- source: specs/001-fcitx5-sekka-impl/contracts/libsekka-capi.md
- type: api-contract
- content:
  `void sekka_free_string(char *str);`
  `const char *sekka_get_version(void);`

## libsekka C ABI: メモリ管理規約
- source: specs/001-fcitx5-sekka-impl/contracts/libsekka-capi.md
- type: api-contract
- content:
  `sekka_*_new()` が返したポインタは対応する `sekka_*_free()` で解放する。`char*` を返す関数の戻り値は `sekka_free_string()` で解放する。`sekka_context_get_candidates()` が書き込んだ `char**` 配列の各要素は `sekka_free_candidate_list()` でまとめて解放する。NULL引数に対してはすべての関数が安全に動作する（no-op）。

## libsekka C ABI: エラーハンドリング
- source: specs/001-fcitx5-sekka-impl/contracts/libsekka-capi.md
- type: api-contract
- content:
  ポインタを返す関数: 失敗時はNULLを返す。int戻り値の関数: 0=成功、非0=エラーコード。FFI境界でのRustパニックは `catch_unwind` で捕捉し、エラーコードに変換する。

---

## research: KVS辞書フォーマット決定
- source: specs/001-fcitx5-sekka-impl/research.md
- type: schema
- content:
  決定: Sekka KVS形式をRustで再実装。ストレージバックエンドは sled（組み込みKVS、純Rust、BTreeベース）を採用。根拠: オリジナルSekkaはJava MapDB使用だがRustに直接対応物なし。範囲検索（前方一致）にも適する。検討した代替案: rocksdb（C++バインディング依存）、独自バイナリ形式（メンテナンスコスト高）、SQLite（オーバーヘッド大）。

## research: 辞書変換パイプライン
- source: specs/001-fcitx5-sekka-impl/research.md
- type: protocol
- content:
  決定: ビルド時にSKK-JISYO.L等のソースからSekka KVS形式に変換するRustツール（sekka-dict-tool）を実装。オリジナルSekkaの`sekka-jisyo convert`相当。Wikipedia日本語コーパス・IPADICからの語彙抽出は将来フェーズとし、初期リリースはSKK-JISYOからの変換を優先。検討した代替案: ビルドスクリプト（Python等、Rust以外の依存増）、実行時変換（起動時間増大）。

## research: あいまい検索（Jaro-Winkler）
- source: specs/001-fcitx5-sekka-impl/research.md
- type: nfr
- content:
  決定: strsimクレート（v0.11+）のJaro-Winkler実装を使用。類似度閾値はデフォルト0.8、設定で調整可能。根拠: strsimはRustエコシステムで最も広く使用される文字列類似度ライブラリ。ローカル辞書の規模（数万エントリ）では単純なイテレーション+スコアリングで十分な性能。検討した代替案: 分散Trie再実装（過剰な複雑さ）、Levenshtein距離（タイプミス検出にはJaro-Winklerが優れる）。

## research: ローマ字かな変換
- source: specs/001-fcitx5-sekka-impl/research.md
- type: protocol
- content:
  決定: Sekkaオリジナルのローマ字規則に基づく状態機械をlibsekka内に実装。SKKの標準ローマ字テーブルをベースとし、Sekka固有の大文字規則を追加。状態遷移: 入力文字→対応するかなへの変換テーブル（"ka"→"か"等）、促音処理（"kk"→"っk"）、撥音処理（"n"+子音/語境界→"ん"）、大文字検出→変換モード決定（ひらがな/漢字/送り仮名付き）。検討した代替案: libskkのルールファイルをそのまま使用（Sekka固有の大文字規則に対応不可）。

## research: C ABI公開（cbindgen + cargo-c）
- source: specs/001-fcitx5-sekka-impl/research.md
- type: api-contract
- content:
  決定: cbindgen 0.29+でCヘッダーを自動生成、cargo-cでビルド・インストール・pkg-config生成。根拠: libcskkと同じツールチェーン。FFI設計パターン（libcskk準拠）: 不透明ポインタ（SekkaContextFfi*等）、関数プレフィックス sekka_、メモリ管理 sekka_*_new()/sekka_*_free() ペア、パニック防止 catch_unwind でFFI境界を保護。

## research: fcitx5フロントエンド（C++20）
- source: specs/001-fcitx5-sekka-impl/research.md
- type: api-contract
- content:
  決定: C++20、fcitx5-cskkの実装パターンに準拠。根拠: fcitx5-cskkはC++17だがユーザー指定によりC++20採用（fcitx5コアはC++17対応だがC++20と後方互換）。実装パターン（fcitx5-cskk準拠）: InputMethodEngineV2を継承するエンジンクラス、InputContextPropertyを継承するコンテキストクラス、CandidateList + CursorMovableCandidateList + PageableCandidateList、FCITX_CONFIGURATIONマクロによる設定定義、FCITX_ADDON_FACTORY_V2マクロによるファクトリ登録。検討した代替案: C++17に留める（ユーザーがC++20指定のため不採用）。

## research: テスト戦略
- source: specs/001-fcitx5-sekka-impl/research.md
- type: nfr
- content:
  決定: 三層テストアーキテクチャを採用（憲章のテスト標準・原則IIに準拠）。Rustユニットテスト（cargo test）: libsekka内部ロジック（変換、辞書検索、ローマ字変換）。C ABIテスト（c_tests/、C/C++）: FFI境界の正しさ（ポインタ管理、文字列受け渡し）。C++統合テスト（GoogleTest）: fcitx5フロントエンドの入力フロー全体。

## research: 辞書ストレージパス（XDG）
- source: specs/001-fcitx5-sekka-impl/research.md
- type: schema
- content:
  決定: XDG Base Directory仕様に従う。マスター辞書: `/usr/share/fcitx5/sekka/`。ユーザー辞書: `~/.local/share/fcitx5/sekka/user-dict.db`。設定ファイル: `~/.config/fcitx5/conf/sekka.conf`。辞書リスト: `~/.local/share/fcitx5/sekka/dictionary_list`。

---

## plan: 技術コンテキスト
- source: specs/001-fcitx5-sekka-impl/plan.md
- type: nfr
- content:
  言語/バージョン: Rust 2021 edition（libsekka）、C++20（fcitx5-sekka）。主要依存: sled（KVS）、strsim（Jaro-Winkler）、cbindgen、cargo-c、fcitx5-core。ストレージ: sled（組み込みKVS）によるローカル辞書ファイル。テスト: cargo test（Rust）、GoogleTest（C++）。対象プラットフォーム: Linux（X11 / Wayland）。プロジェクト種別: ライブラリ（libsekka）+ fcitx5アドオンモジュール（fcitx5-sekka）。パフォーマンス目標: 変換遅延1ms以下（libsekkaローカル処理）、FFIオーバーヘッド5ms以下。制約: RSS 20MB以下、起動200ms以下、外部サーバー通信なし。規模: 辞書エントリ数万件、単一ユーザー利用。

## plan: 憲章チェック（品質ゲート）
- source: specs/001-fcitx5-sekka-impl/plan.md
- type: nfr
- content:
  I. コード品質（Rust）: snake_case、clippy、fmt、unsafe制限（capi.rsのみ）。I. コード品質（C++）: camelCase（fcitx5規約）、clang-tidy/format、-Wall -Wextra -Werror。II. テスト標準: 三層テスト（cargo test + c_tests/ + GoogleTest）。III. UX一貫性: fcitx5標準API使用、独自描画なし、設定フレームワーク準拠。IV. パフォーマンス: ローカル処理1ms以下、FFI 5ms以下、RSS 20MB以下。FFI境界規約: sekka_プレフィックス、SekkaXxxFfi命名、catch_unwind。日本語方針: ドキュメント・コメント・コミットメッセージすべて日本語。全ゲート通過、複雑性追跡: 違反なし。

## plan: プロジェクト構造の決定
- source: specs/001-fcitx5-sekka-impl/plan.md
- type: nfr
- content:
  開発用メタリポジトリ（sekka-fcitx5）内にlibsekka/（Rust、C ABI公開、将来独立リポジトリ化）とfcitx5-sekka/（C++20、fcitx5フロントエンド、将来fcitx5 organizationに移管）の二つのサブディレクトリを配置。speckit管理はメタリポジトリに一元化。libsekkaはCargo単独でビルド、fcitx5-sekkaはCMakeでpkg-config経由でlibsekkaをリンク。fcitx5-cskkと同様のアーキテクチャに従う。

---

## spec: 機能要件（FR-001〜FR-016）
- source: specs/001-fcitx5-sekka-impl/spec.md
- type: protocol
- content:
  FR-001 (MUST): ローマ字入力をlibsekka内のローカル辞書（Sekka KVS形式）で変換し候補をfcitx5候補ウィンドウに表示。
  FR-002 (MUST): Sekkaの大文字規則（先頭大文字→漢字変換、全小文字→ひらがな、途中大文字→送り仮名付き）を正しく解釈。
  FR-014 (MUST): Sekkaオリジナルのローマ字かな変換規則を実装、既存Sekkaユーザーとの互換性維持。
  FR-003 (MUST): キー操作（Space/n: 次候補、x/p: 前候補、Enter: 確定、Esc: キャンセル）で候補選択。
  FR-004 (MUST): fcitx5設定フレームワークを通じて辞書ファイルパスの設定を提供。
  FR-005 (MUST): Sekkaオリジナルの KVS形式辞書を読み込み、かな漢字変換に使用。
  FR-015 (MUST): ビルドプロセスはSKK-JISYO.Lからsekka KVS形式のマスター辞書を生成・同梱。
  FR-016 (SHOULD): ビルドプロセスはWikipedia日本語コーパス・IPADICからの語彙抽出に対応。
  FR-006 (MUST): fcitx5標準API（InputContext、CandidateList、プリエディット）を通じてUI表示。
  FR-007 (MUST): 変換トリガーキー（デフォルト: Ctrl-J）はユーザーが設定で変更可能。
  FR-008 (MUST): fcitx5モジュールとして正しく登録され、入力メソッド選択画面に表示。
  FR-009 (MUST): 辞書ロードエラー時にfcitx5の通知機構でユーザーに伝達。
  FR-010 (MUST NOT): libsekkaはすべての変換処理をローカルで完結、外部サーバーへのネットワーク通信不要。
  FR-011 (MUST): Jaro-Winkler類似度によるあいまい検索を実装、タイプミス・文字転置にも適切な候補を提示。
  FR-012 (MUST): ユーザーの候補選択をユーザー辞書に記録、選択頻度の高い候補を優先提示。
  FR-013 (MUST): ユーザー辞書はファイルに永続化、fcitx5再起動後も学習データ保持。

## spec: 成功基準（SC-001〜SC-007）
- source: specs/001-fcitx5-sekka-impl/spec.md
- type: nfr
- content:
  SC-001: ローマ字入力・Ctrl-J押下から候補表示までのE2E遅延100ms以下。変換はローカルで完結。
  SC-002: 大文字規則による4種類の変換パターン（ひらがな、漢字、送り仮名付き、送り仮名マーカー付き）すべて正しく動作。
  SC-007: タイプミスを含むローマ字入力に対しJaro-Winklerあいまい検索で意図した候補が提示される。
  SC-003: 辞書ファイルが見つからない場合でも入力操作がブロックされず、エラー通知が表示される。
  SC-004: fcitx5設定画面から辞書パスと変換トリガーキーが変更でき、再起動なしに反映される。
  SC-005: fcitx5候補ウィンドウがユーザーのデスクトップテーマに従って表示され、他のfcitx5入力メソッドと同じ操作感。
  SC-006: モジュールの起動時間が十分に短く、fcitx5の起動を遅延させない。

## spec: 主要エンティティ（概要）
- source: specs/001-fcitx5-sekka-impl/spec.md
- type: schema
- content:
  入力コンテキスト（SekkaContext）: ローマ字バッファ、プリエディット文字列、変換状態、現在の候補リストとインデックスを管理。
  変換候補（Candidate）: 表示文字列、読み仮名、候補の種類（漢字、ひらがな、カタカナ等）。
  辞書（Dictionary）: Sekka KVS形式。マスター辞書（読み取り専用、システム提供）とユーザー辞書（読み書き可能）で構成。キーは読み仮名、値は変換候補のリスト。検索時はユーザー辞書を優先参照、候補はユーザーの選択頻度に基づきソート。ユーザー辞書は `~/.local/share/fcitx5/sekka/` 配下に永続化。
  （詳細フィールド定義は data-model.md 側の同名エンティティ・エントリを参照 — spec.md 版は概要記述、data-model.md 版はフィールド型まで含む詳細版。両者は矛盾せず、粒度が異なる同一内容として扱う。）

## spec: 前提事項
- source: specs/001-fcitx5-sekka-impl/spec.md
- type: nfr
- content:
  本リポジトリ（sekka-fcitx5）は開発用メタリポジトリであり、libsekka/とfcitx5-sekka/の二つのサブディレクトリで構成。将来、libsekkaは独立リポジトリ、fcitx5-sekkaはfcitx5 organizationにそれぞれ分離する前提で設計。libsekkaはRustで実装し辞書と変換ロジックをライブラリ内に内包、外部サーバーへの通信は不要（libcskk/fcitx5-cskkと同様のスキーム）。libsekkaはC ABIを通じてfcitx5-sekka（C++）に機能を公開。辞書はSekkaオリジナルのKVS形式を採用しlibsekka内で再実装。ユーザーの環境にはfcitx5が正しくインストール・設定されている。対象プラットフォームはLinux（X11およびWayland）。

## spec: 依存関係と制約
- source: specs/001-fcitx5-sekka-impl/spec.md
- type: nfr
- content:
  辞書データ: マスター辞書はビルド時にSKK-JISYO.Lからsekka KVS形式に変換して生成・同梱（FR-015）。Wikipedia日本語コーパス・IPADICからの語彙拡充は将来対応（FR-016）。辞書が存在しない場合はエラーハンドリングで対処。
  辞書ソース: ビルド時の辞書生成にSKK-JISYO.L等のソースファイルが必要。
  fcitx5フレームワーク: fcitx5-core、fcitx5の開発ヘッダー・CMakeモジュール。
  Rust toolchain: libsekkaのビルドにcargo、cbindgen、cargo-cが必要。
  スコープ外: 辞書エディタ/管理GUI、fcitx5以外の入力フレームワーク対応（ibus等）。

## spec: エッジケース
- source: specs/001-fcitx5-sekka-impl/spec.md
- type: protocol
- content:
  辞書に一致する候補が0件の場合、入力されたローマ字をひらがなに変換してそのままコミットする。
  非常に長いローマ字列（100文字以上）が入力された場合の処理。
  高速連打でCtrl-Jが連続押下された場合の処理。
  辞書ファイルが存在しない、または破損している場合、エラーとして処理し入力状態を壊さない。ユーザーに辞書エラーを通知する。
  指定された辞書ファイルがロード中（起動時）にユーザーが変換を試みた場合、ロード完了まで待機するか、空の候補を返す。

---

## tasks: フェーズ依存関係と実行順序
- source: specs/001-fcitx5-sekka-impl/tasks.md
- type: protocol
- content:
  Phase 1 Setup（依存なし）→ Phase 2 Foundational（Setup完了に依存、全ユーザーストーリーをブロック）→ Phase 3 US1/P1（Foundational完了に依存、MVP）→ Phase 4 US2/P2（US1完了に依存）/ Phase 5 US3/P3（US1完了に依存、US2とは独立、US2・US3はUS1完了後並列実行可能）→ Phase 6 Polish（全ユーザーストーリー完了に依存）。
  各ストーリー内はテスト→実装の順（TDDアプローチ）、データ型/モデル→サービスロジック→C ABI→fcitx5フロントエンドの順、libsekka（Rust）側→fcitx5-sekka（C++）側の順。
  全52タスク（T001〜T052）中、リポジトリの現状ではすべて `[x]` （完了マーク済み）として記録されている。
  Notes: 辞書パス（マスター /usr/share/fcitx5/sekka/、ユーザー ~/.local/share/fcitx5/sekka/）、コメント・コミットメッセージは日本語（憲章準拠）、すべての公開型・関数にdocコメント付与。
