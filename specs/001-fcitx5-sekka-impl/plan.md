# 実装計画: sekka-fcitx5

**ブランチ**: `001-fcitx5-sekka-impl` | **日付**: 2026-03-03 | **仕様書**: [spec.md](spec.md)
**入力**: `/specs/001-fcitx5-sekka-impl/spec.md`

## 概要

日本語入力変換システムSekka（石火）のfcitx5実装を構築する。
本リポジトリ（sekka-fcitx5）は開発用メタリポジトリであり、
libsekka/（Rust、C ABI公開）とfcitx5-sekka/（C++20、fcitx5フロントエンド）の
二つのサブディレクトリで構成する。将来それぞれ独立リポジトリに分離する前提。
fcitx5-cskkと同様のアーキテクチャに従う。

## 技術コンテキスト

**言語/バージョン**: Rust 2021 edition（libsekka）、C++20（fcitx5-sekka）
**主要依存**: sled（KVS）、strsim（Jaro-Winkler）、cbindgen、cargo-c、fcitx5-core
**ストレージ**: sled（組み込みKVS）によるローカル辞書ファイル
**テスト**: cargo test（Rust）、GoogleTest（C++）
**対象プラットフォーム**: Linux（X11 / Wayland）
**プロジェクト種別**: ライブラリ（libsekka）+ fcitx5アドオンモジュール（fcitx5-sekka）
**パフォーマンス目標**: 変換遅延1ms以下（libsekkaローカル処理）、FFIオーバーヘッド5ms以下
**制約**: RSS 20MB以下、起動200ms以下、外部サーバー通信なし
**規模**: 辞書エントリ数万件、単一ユーザー利用

## 憲章チェック

*ゲート: Phase 0リサーチ前に通過必須。Phase 1設計後に再チェック。*

| 原則 | ステータス | 詳細 |
|------|----------|------|
| I. コード品質（Rust） | ✅ 通過 | snake_case、clippy、fmt、unsafe制限（capi.rsのみ） |
| I. コード品質（C++） | ✅ 通過 | camelCase（fcitx5規約）、clang-tidy/format、-Wall -Wextra -Werror |
| II. テスト標準 | ✅ 通過 | 三層テスト: cargo test + c_tests/ + GoogleTest |
| III. UX一貫性 | ✅ 通過 | fcitx5標準API使用、独自描画なし、設定フレームワーク準拠 |
| IV. パフォーマンス | ✅ 通過 | ローカル処理1ms以下、FFI 5ms以下、RSS 20MB以下 |
| FFI境界規約 | ✅ 通過 | sekka_プレフィックス、SekkaXxxFfi命名、catch_unwind |
| 日本語方針 | ✅ 通過 | ドキュメント・コメント・コミットメッセージすべて日本語 |

## プロジェクト構造

### ドキュメント（本機能）

```text
specs/001-fcitx5-sekka-impl/
├── plan.md              # 本ファイル
├── spec.md              # 機能仕様書
├── research.md          # Phase 0 技術リサーチ
├── data-model.md        # Phase 1 データモデル
├── quickstart.md        # Phase 1 クイックスタートガイド
├── contracts/
│   └── libsekka-capi.md # libsekka C ABIコントラクト
├── checklists/
│   └── requirements.md  # 仕様書品質チェックリスト
└── tasks.md             # Phase 2 タスク一覧（/speckit.tasks で生成）
```

### ソースコード（リポジトリルート: sekka-fcitx5）

```text
sekka-fcitx5/                      # 開発用メタリポジトリ
├── .specify/                      # speckit テンプレート・スクリプト
├── specs/                         # 機能仕様・計画・タスク
│
├── libsekka/                      # Rust ライブラリ（将来独立リポジトリ化）
│   ├── Cargo.toml                 # クレート設定（cdylib + staticlib）
│   ├── cbindgen.toml              # Cヘッダー生成設定
│   ├── src/
│   │   ├── lib.rs                 # ライブラリエントリポイント
│   │   ├── capi.rs                # C ABI バインディング（unsafeはここのみ）
│   │   ├── context.rs             # SekkaContext: 入力状態管理
│   │   ├── conversion.rs          # 変換ロジック（大文字規則、モード判定）
│   │   ├── romaji.rs              # ローマ字→かな変換（状態機械）
│   │   ├── dictionary/
│   │   │   ├── mod.rs             # Dictionary トレイト定義
│   │   │   ├── file_dict.rs       # マスター辞書（読み取り専用）
│   │   │   └── user_dict.rs       # ユーザー辞書（読み書き）
│   │   ├── candidate.rs           # 候補リスト構築・ソート
│   │   └── fuzzy.rs               # Jaro-Winklerあいまい検索
│   ├── c_tests/
│   │   └── test_capi.cpp          # C ABI境界テスト
│   └── bin/
│       └── sekka-dict-tool.rs     # 辞書変換CLIツール
│
└── fcitx5-sekka/                  # fcitx5 フロントエンド（将来fcitx orgに移管）
    ├── CMakeLists.txt             # ルートCMake設定
    ├── src/
    │   ├── CMakeLists.txt         # ソースビルド設定
    │   ├── sekka.h                # エンジン・コンテキストクラス定義
    │   ├── sekka.cpp              # keyEvent、UI更新、設定ハンドリング
    │   ├── sekkacandidatelist.h   # CandidateList実装ヘッダー
    │   ├── sekkacandidatelist.cpp # 候補リストUI
    │   ├── sekkaconfig.h          # FCITX_CONFIGURATION設定定義
    │   ├── sekka.conf.in          # 入力メソッドメタデータ
    │   └── sekka-addon.conf.in.in # アドオンメタデータ
    ├── test/
    │   ├── CMakeLists.txt         # テストビルド設定
    │   ├── main.cpp               # GoogleTestエントリポイント
    │   └── basic_test.cpp         # 基本テスト
    └── data/
        └── dictionary_list.in     # デフォルト辞書リスト
```

**構造の決定**: 開発用メタリポジトリ（sekka-fcitx5）内にlibsekka/と
fcitx5-sekka/の二つのサブディレクトリを配置。speckit管理はメタリポジトリに
一元化する。libsekkaはCargo単独でビルドし、fcitx5-sekkaはCMakeで
pkg-config経由でlibsekkaをリンクする。将来、libsekkaは作者個人アカウント、
fcitx5-sekkaはfcitx5 organizationにそれぞれ独立リポジトリとして分離する。

## 複雑性追跡

> **憲章チェックに違反がある場合のみ記入**

違反なし。すべてのゲートを通過。
