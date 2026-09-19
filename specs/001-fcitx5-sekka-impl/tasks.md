# Tasks: fcitx5-sekka 実装

**Input**: Design documents from `/specs/001-fcitx5-sekka-impl/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/libsekka-capi.md, quickstart.md

**Tests**: 三層テストアーキテクチャ（cargo test / c_tests / GoogleTest）を含む（research.md Section 7で定義）。

**Organization**: タスクはユーザーストーリー単位で整理。各ストーリーを独立して実装・テスト可能。

## Format: `[ID] [P?] [Story] Description`

- **[P]**: 並列実行可能（異なるファイル、依存なし）
- **[Story]**: 対象ユーザーストーリー（US1, US2, US3）
- ファイルパスはリポジトリルート（sekka-fcitx5/）からの相対パス

---

## Phase 1: Setup（プロジェクト初期化）

**Purpose**: libsekka（Rust）とfcitx5-sekka（C++20）の両プロジェクト構造とCI基盤を作成

- [x] T001 [P] libsekkaのCargo.tomlを作成（cdylib+staticlib、依存: sled, strsim, serde, serde_json）in libsekka/Cargo.toml
- [x] T002 [P] cbindgen.tomlを作成（sekka_プレフィックス、C言語出力設定）in libsekka/cbindgen.toml
- [x] T003 [P] libsekkaのsrc/ディレクトリとlib.rsモジュール宣言を作成 in libsekka/src/lib.rs
- [x] T004 [P] Rust linting/formatting設定を作成（rustfmt.toml、clippy.toml）in libsekka/rustfmt.toml, libsekka/clippy.toml
- [x] T005 [P] C++ linting/formatting設定を作成 in fcitx5-sekka/.clang-format, fcitx5-sekka/.clang-tidy
- [x] T006 [P] fcitx5-sekkaのルートCMakeLists.txtを作成（C++20、fcitx5依存、pkg-config検出）in fcitx5-sekka/CMakeLists.txt
- [x] T007 [P] fcitx5-sekkaのsrc/CMakeLists.txtを作成 in fcitx5-sekka/src/CMakeLists.txt
- [x] T008 [P] アドオンメタデータファイルを作成 in fcitx5-sekka/src/sekka-addon.conf.in.in
- [x] T009 [P] 入力メソッドメタデータファイルを作成 in fcitx5-sekka/src/sekka.conf.in
- [x] T010 [P] デフォルト辞書リストファイルを作成 in fcitx5-sekka/data/dictionary_list.in
- [x] T011 [P] CIパイプラインを作成（GitHub Actions: cargo test/clippy/fmt + cmake build/ctest + commitlint）in .github/workflows/ci.yml

**Checkpoint**: 両プロジェクトのスケルトンが作成され、空ビルドが通る状態。CIが稼働。

---

## Phase 2: Foundational（基盤実装 - 全ストーリーの前提）

**Purpose**: libsekkaのコアデータ型、辞書アクセス層、ローマ字変換を実装。全ユーザーストーリーがこの基盤に依存する。

**⚠️ CRITICAL**: このフェーズが完了するまでユーザーストーリーの実装は開始できない

- [x] T012 [P] ローマ字かな変換テーブルとSekkaオリジナル規則の状態機械を実装 in libsekka/src/romaji.rs
- [x] T013 [P] Dictionaryトレイト定義（lookup, prefix_search）とDictEntry構造体を実装 in libsekka/src/dictionary/mod.rs
- [x] T014 [P] ConversionRequest、ConversionMode列挙型、大文字パターン解析ロジックを実装 in libsekka/src/conversion.rs
- [x] T015 [P] Candidate構造体、CandidateKind列挙型、スコアリング・ソートロジックを実装 in libsekka/src/candidate.rs
- [x] T016 [P] Jaro-Winkler類似度によるあいまい検索（strsimクレート使用、閾値0.8デフォルト）を実装 in libsekka/src/fuzzy.rs
- [x] T017 sledバックエンドのマスター辞書（ReadOnly）を実装 in libsekka/src/dictionary/file_dict.rs
- [x] T018 sledバックエンドのユーザー辞書（ReadWrite、頻度トラッキング付き）を実装 in libsekka/src/dictionary/user_dict.rs
- [x] T019 SKK-JISYO.LからSekka KVS形式（sled）への辞書変換CLIツールを実装（初期リリーススコープ。Wikipedia/IPADICは将来対応）in libsekka/bin/sekka-dict-tool.rs
- [x] T020 Foundationalフェーズのcargo testユニットテストを作成（romaji, dictionary, conversion, candidate, fuzzy）in libsekka/src/ 各モジュール内 #[cfg(test)]

**Checkpoint**: libsekkaのコアロジックが単体テストで検証済み。辞書変換ツールでSKK-JISYOからsled辞書を生成可能

---

## Phase 3: User Story 1 - ローマ字入力とかな漢字変換 (Priority: P1) 🎯 MVP

**Goal**: ユーザーがfcitx5上でローマ字を入力しCtrl-Jで日本語に変換できる。大文字規則による4パターン（ひらがな、漢字、送り仮名付き、送り仮名マーカー付き）とJaro-Winklerあいまい検索が動作する。

**Independent Test**: ローマ字入力→Ctrl-J→正しい日本語候補がプリエディットに表示される（"nihongo"→"にほんご"、"Nihongo"→"日本語"、"OkonaU"→"行う"、"Niohgno"→あいまい検索で"日本語"）

### Tests for User Story 1

- [x] T021 [P] [US1] SekkaContextの状態遷移（Input→Converting→Selecting）のユニットテストを作成 in libsekka/src/context.rs #[cfg(test)]
- [x] T022 [P] [US1] 大文字規則による変換パイプライン（4パターン）の統合テストを作成 in libsekka/src/context.rs #[cfg(test)]
- [x] T023 [P] [US1] C ABI境界テスト（コンテキスト作成/破棄、キーイベント処理、プリエディット取得）を作成 in libsekka/c_tests/test_capi.cpp

### Implementation for User Story 1

- [x] T024 [US1] SekkaContextを実装（ConversionState状態機械、romaji_buffer、preedit、候補リスト管理）in libsekka/src/context.rs
- [x] T025 [US1] 変換パイプラインを実装（Ctrl-J: ローマ字→かな変換→大文字規則解析→辞書検索→あいまい検索→候補リスト構築）in libsekka/src/context.rs
- [x] T026a [US1] C ABIコンテキスト管理関数を実装（sekka_context_new/free/reset、sekka_free_string、sekka_get_version）。catch_unwindによるパニック防止を適用 in libsekka/src/capi.rs
- [x] T026b [US1] C ABIキーイベント・プリエディット関数を実装（sekka_context_process_key_event、sekka_context_get_preedit/get_preedit_cursor_pos/poll_output）。catch_unwind適用 in libsekka/src/capi.rs
- [x] T026c [US1] C ABI辞書管理関数を実装（sekka_file_dict_new、sekka_user_dict_new、sekka_free_dictionary、sekka_context_set_dictionaries）。catch_unwind適用 in libsekka/src/capi.rs
- [x] T027 [US1] lib.rsにモジュールエクスポートとpub use宣言を追加 in libsekka/src/lib.rs
- [x] T028 [US1] fcitx5エンジンクラス（SekkaEngine: InputMethodEngineV2継承）とコンテキストクラス（SekkaState: InputContextProperty継承）を実装 in fcitx5-sekka/src/sekka.h
- [x] T029 [US1] keyEvent処理（ローマ字入力のバッファリング、Ctrl-Jで変換トリガー、プリエディット更新）を実装 in fcitx5-sekka/src/sekka.cpp
- [x] T030 [US1] FCITX_ADDON_FACTORY_V2マクロによるファクトリ登録を実装 in fcitx5-sekka/src/sekka.cpp

**Checkpoint**: libsekkaをcargo cbuild、fcitx5-sekkaをcmake --buildでビルド。ローマ字入力→Ctrl-J→日本語候補表示が動作する

---

## Phase 4: User Story 2 - 候補選択と確定 (Priority: P2)

**Goal**: 変換後に候補ウィンドウから目的の候補を選択・確定できる。候補選択の学習がユーザー辞書に永続化される。

**Independent Test**: 変換実行→候補ウィンドウ表示→Space/nで次候補→x/pで前候補→Enterで確定→Escでキャンセル。再変換時に前回選択した候補が第1候補に昇格。

### Tests for User Story 2

- [x] T031 [P] [US2] 候補ナビゲーション（next/prev/select/confirm/cancel）のユニットテストを作成 in libsekka/src/context.rs #[cfg(test)]
- [x] T032 [P] [US2] ユーザー辞書学習（候補選択→頻度更新→次回の候補順序反映）のユニットテストを作成 in libsekka/src/dictionary/user_dict.rs #[cfg(test)]
- [x] T033 [P] [US2] C ABI候補リスト操作の境界テストを追加 in libsekka/c_tests/test_capi.cpp

### Implementation for User Story 2

- [x] T034 [US2] SekkaContextに候補ナビゲーション（next_candidate, prev_candidate, select_candidate, confirm, cancel）を実装 in libsekka/src/context.rs
- [x] T035 [US2] 候補確定時のユーザー辞書学習（頻度インクリメント、辞書永続化）を実装 in libsekka/src/context.rs
- [x] T036 [US2] C ABIに候補リスト操作関数（sekka_context_get_candidate_count/get_candidates/select_candidate/confirm_candidate/sekka_free_candidate_list/sekka_context_save_dictionaries）を追加 in libsekka/src/capi.rs
- [x] T037 [US2] CandidateList（CursorMovableCandidateList + PageableCandidateList）を実装 in fcitx5-sekka/src/sekkacandidatelist.h, fcitx5-sekka/src/sekkacandidatelist.cpp
- [x] T038 [US2] SekkaEngineのkeyEventに候補操作キー（Space/n/x/p/Enter/Esc）のハンドリングを追加 in fcitx5-sekka/src/sekka.cpp
- [x] T039 [US2] 候補ウィンドウのUI統合（候補リスト表示、選択状態の同期）を実装 in fcitx5-sekka/src/sekka.cpp

**Checkpoint**: 変換→候補選択→確定→学習のフルサイクルが動作。ユーザー辞書に学習データが永続化される

---

## Phase 5: User Story 3 - 設定管理 (Priority: P3)

**Goal**: fcitx5の設定画面からSekkaの辞書パス、変換トリガーキー等を設定でき、変更が再起動なしに反映される。

**Independent Test**: fcitx5設定画面でSekkaの辞書パスを変更→変更後の辞書が即座に使用される。変換トリガーキーをCtrl-Kに変更→Ctrl-Kで変換が実行される。

### Tests for User Story 3

- [x] T040 [P] [US3] C ABI設定関数（トリガーキー変更、あいまい検索閾値変更）の境界テストを追加 in libsekka/c_tests/test_capi.cpp

### Implementation for User Story 3

- [x] T041 [US3] FCITX_CONFIGURATIONマクロで設定項目（辞書パス、変換トリガーキー、あいまい検索閾値）を定義 in fcitx5-sekka/src/sekkaconfig.h
- [x] T042 [US3] C ABIに設定関数（sekka_context_set_trigger_key, sekka_context_set_fuzzy_threshold）を追加 in libsekka/src/capi.rs
- [x] T043 [US3] SekkaEngineに設定変更のリロードハンドリング（reloadConfig、辞書再読み込み）を実装 in fcitx5-sekka/src/sekka.cpp

**Checkpoint**: fcitx5設定画面から辞書パス・キーバインドを変更し、再起動なしで反映される

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: エッジケース対応、パフォーマンス検証、テスト整備、ビルド検証

- [x] T044 [P] 辞書候補0件時のフォールバック（ローマ字→ひらがな変換してコミット）を実装 in libsekka/src/context.rs
- [x] T045 [P] 辞書ファイル不在/破損時のエラーハンドリングとfcitx5通知を実装 in fcitx5-sekka/src/sekka.cpp
- [x] T046 [P] 長大入力（100文字以上）とCtrl-J連打のガード処理を実装 in libsekka/src/context.rs
- [x] T047 [P] 辞書ロード中に変換を試みた場合のフォールバック処理（ロード完了待機または空候補返却）を実装 in libsekka/src/context.rs, fcitx5-sekka/src/sekka.cpp
- [x] T048 [P] GoogleTestエントリポイントと基本テストを作成 in fcitx5-sekka/test/CMakeLists.txt, fcitx5-sekka/test/main.cpp, fcitx5-sekka/test/basic_test.cpp
- [x] T049 [P] criterionベンチマークを作成（変換遅延1ms以下、辞書検索、あいまい検索）in libsekka/benches/conversion_bench.rs
- [x] T050 起動時間（200ms以下）・RSS（20MB以下）・E2E遅延（100ms以下）の計測と検証 in libsekka/benches/, fcitx5-sekka/test/
- [x] T051 quickstart.mdの手順に従い、ビルド→辞書生成→インストール→動作確認の一連のフローを検証
- [x] T052 すべての公開型・関数にdocコメントが付与されていることを確認（cargo doc --no-deps で警告ゼロ）in libsekka/src/

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: 依存なし - 即座に開始可能
- **Foundational (Phase 2)**: Setupの完了に依存 - **全ユーザーストーリーをブロック**
- **User Story 1 (Phase 3)**: Foundationalの完了に依存
- **User Story 2 (Phase 4)**: User Story 1の完了に依存（SekkaContextの状態機械、C ABI基本関数を使用）
- **User Story 3 (Phase 5)**: User Story 1の完了に依存（SekkaEngineの基本構造を使用）
- **Polish (Phase 6)**: 全ユーザーストーリーの完了に依存

### User Story Dependencies

- **US1 (P1)**: Foundational完了後に開始。他ストーリーへの依存なし
- **US2 (P2)**: US1完了後に開始（SekkaContextの状態機械とC ABI基本関数を前提）
- **US3 (P3)**: US1完了後に開始（SekkaEngineの基本構造を前提）。US2とは独立
- **US2とUS3**: US1完了後であれば並列実行可能

### Within Each User Story

- テスト→実装の順（TDDアプローチ）
- データ型/モデル→サービスロジック→C ABI→fcitx5フロントエンドの順
- libsekka（Rust）側→fcitx5-sekka（C++）側の順

### Parallel Opportunities

**Phase 1 内**: T001〜T011はすべて並列実行可能（異なるファイル）

**Phase 2 内**: T012〜T016は並列実行可能（異なるモジュール）。T017〜T018はT013に依存

**Phase 3 内**:
- T021〜T023は並列実行可能（テスト作成）
- T024→T025→T026a/b/c→T027は逐次（context→pipeline→capi→lib.rs）。T026a/b/cは並列可能（異なるAPI群）
- T028→T029→T030は逐次（header→impl→factory）

**Phase 4 内**:
- T031〜T033は並列実行可能（テスト作成）
- T037はT036完了後に開始（C API使用）

**Phase 5・6 内**: US3完了後、T044〜T049は並列実行可能

---

## Parallel Example: Phase 2 (Foundational)

```bash
# 並列実行可能なコアモジュール:
Task: "T012 ローマ字かな変換テーブルと状態機械を実装 in libsekka/src/romaji.rs"
Task: "T013 Dictionaryトレイト定義を実装 in libsekka/src/dictionary/mod.rs"
Task: "T014 ConversionRequest/ConversionModeを実装 in libsekka/src/conversion.rs"
Task: "T015 Candidate構造体とスコアリングを実装 in libsekka/src/candidate.rs"
Task: "T016 Jaro-Winklerあいまい検索を実装 in libsekka/src/fuzzy.rs"

# 上記完了後:
Task: "T017 マスター辞書を実装 in libsekka/src/dictionary/file_dict.rs"
Task: "T018 ユーザー辞書を実装 in libsekka/src/dictionary/user_dict.rs"
```

## Parallel Example: User Story 1 (Phase 3)

```bash
# テストを並列作成:
Task: "T021 SekkaContext状態遷移テスト in libsekka/src/context.rs #[cfg(test)]"
Task: "T022 変換パイプラインテスト in libsekka/src/context.rs #[cfg(test)]"
Task: "T023 C ABI境界テスト in libsekka/c_tests/test_capi.cpp"

# libsekka実装（逐次）:
Task: "T024 SekkaContext状態機械 in libsekka/src/context.rs"
Task: "T025 変換パイプライン in libsekka/src/context.rs"
Task: "T026a C ABIコンテキスト管理 in libsekka/src/capi.rs"
Task: "T026b C ABIキーイベント・プリエディット in libsekka/src/capi.rs"
Task: "T026c C ABI辞書管理 in libsekka/src/capi.rs"

# fcitx5-sekka実装（逐次）:
Task: "T028 エンジン/コンテキストクラス in fcitx5-sekka/src/sekka.h"
Task: "T029 keyEvent処理 in fcitx5-sekka/src/sekka.cpp"
Task: "T030 ファクトリ登録 in fcitx5-sekka/src/sekka.cpp"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup完了 → 空ビルド確認、CI稼働
2. Phase 2: Foundational完了 → cargo test全パス
3. Phase 3: User Story 1完了 → **ローマ字入力→Ctrl-J→日本語変換が動作**
4. **STOP and VALIDATE**: 4つの大文字規則パターンとあいまい検索をテスト
5. MVP完了: 基本的な日本語入力が可能な状態

### Incremental Delivery

1. Setup + Foundational → コアライブラリ基盤完成
2. User Story 1 → ローマ字入力→かな漢字変換（MVP!）
3. User Story 2 → 候補選択・確定・学習追加 → 実用レベル到達
4. User Story 3 → 設定カスタマイズ追加 → フル機能完成
5. Polish → エッジケース対応、パフォーマンス検証、テスト整備 → リリース準備完了

---

## Notes

- [P] tasks = 異なるファイル、依存なし
- [Story] ラベルはspec.mdのユーザーストーリーに対応
- libsekka（Rust）とfcitx5-sekka（C++）は異なるビルドシステム（Cargo / CMake）
- C ABIコントラクトはcontracts/libsekka-capi.mdに定義
- 辞書パス: マスター /usr/share/fcitx5/sekka/、ユーザー ~/.local/share/fcitx5/sekka/
- コメント・コミットメッセージは日本語（憲章に準拠）
- すべての公開型・関数にはdocコメントを付与する（憲章 原則I準拠）
