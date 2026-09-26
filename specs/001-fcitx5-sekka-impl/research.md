# 技術リサーチ: fcitx5-sekka 実装

**ブランチ**: `001-fcitx5-sekka-impl`
**作成日**: 2026-03-03

## 1. KVS辞書フォーマット

**決定**: Sekka KVS形式をRustで再実装する。ストレージバックエンドには
sled（組み込みKVS）を採用する。

**根拠**: オリジナルSekkaはJava MapDBを使用しているが、Rustには直接の
対応物がない。sledは純Rustで実装された組み込みKVSであり、
外部依存なしで高速なキーバリュー操作を提供する。辞書データの
読み取りが主要なワークロードであり、sledのBTreeベースのストレージは
範囲検索（前方一致）にも適している。

**検討した代替案**:
- rocksdb: 高速だがC++バインディングへの依存が生じる
- 独自バイナリ形式: メンテナンスコストが高い
- SQLite: 辞書のような単純なKV操作にはオーバーヘッドが大きい

## 2. 辞書変換パイプライン

**決定**: ビルド時にSKK-JISYO.L等のソースからSekka KVS形式に変換する
Rustツール（`sekka-dict-tool`）を実装する。

**根拠**: オリジナルSekkaの`sekka-jisyo convert`コマンドに相当する機能。
SKK-JISYOはテキスト形式（`読み /候補1/候補2/`）であり、パースは
容易。Wikipedia日本語コーパスとIPADICからの語彙抽出は将来フェーズとし、
初期リリースではSKK-JISYOからの変換を優先する。

**検討した代替案**:
- ビルドスクリプト（Python等）で変換: Rust以外の依存が増える
- 実行時に変換: 起動時間が増大する

## 3. あいまい検索（Jaro-Winkler）

**決定**: `strsim`クレート（v0.11+）のJaro-Winkler実装を使用する。
類似度閾値はデフォルト0.8とし、設定で調整可能にする。

**根拠**: `strsim`はRustエコシステムで最も広く使用される文字列類似度
ライブラリ。Jaro-Winklerに加えLevenshtein等も提供しており、
将来の拡張にも対応可能。オリジナルSekkaは分散Trieライブラリ
（kiyoka/distributed-trie）をあいまい検索に使用していたが、
ローカル辞書の規模（数万エントリ）では単純なイテレーション+
Jaro-Winklerスコアリングで十分な性能が得られる。

**検討した代替案**:
- 分散Trieの再実装: ローカル辞書には過剰な複雑さ
- Levenshtein距離: タイプミス検出にはJaro-Winklerが優れる

## 4. ローマ字かな変換

**決定**: Sekkaオリジナルのローマ字規則に基づく状態機械を
libsekka内に実装する。SKKの標準ローマ字テーブルをベースとし、
Sekka固有の大文字規則を追加する。

**根拠**: Sekkaのローマ字規則はSKKをベースとしつつ、
大文字の位置による変換種別制御が独自の拡張点。
libcskkの実装を参考にしつつ、Sekka固有のケースハンドリングを追加する。

**ローマ字かな変換の状態遷移**:
- 入力文字→対応するかなへの変換テーブル（"ka"→"か"等）
- 促音処理（"kk"→"っk"）
- 撥音処理（"n"+子音/語境界→"ん"）
- 大文字検出→変換モード決定（ひらがな/漢字/送り仮名付き）

**検討した代替案**:
- libskkのルールファイルをそのまま使用: Sekka固有の大文字規則に対応不可

## 5. C ABI公開（cbindgen + cargo-c）

**決定**: cbindgen 0.29+でCヘッダーを自動生成、
cargo-cでビルド・インストール・pkg-config生成を行う。

**根拠**: libcskkと同じツールチェーン。cargo-cは
`cargo cinstall`一発で共有ライブラリ、静的ライブラリ、
Cヘッダー、pkg-configファイルをすべて生成・インストールできる。

**FFI設計パターン**（libcskk準拠）:
- 不透明ポインタ: `SekkaContextFfi*`等
- 関数プレフィックス: `sekka_`
- メモリ管理: `sekka_*_new()`/`sekka_*_free()`ペア
- パニック防止: `catch_unwind`でFFI境界を保護

## 6. fcitx5フロントエンド（C++20）

**決定**: C++20、fcitx5-cskkの実装パターンに準拠する。

**根拠**: fcitx5-cskkはC++17を使用しているが、ユーザー指定により
C++20を採用する。fcitx5コアはC++17対応だがC++20との後方互換性がある。
C++20のranges、concepts、std::format等が利用可能になる。

**実装パターン**（fcitx5-cskk準拠）:
- `InputMethodEngineV2`を継承するエンジンクラス
- `InputContextProperty`を継承するコンテキストクラス
- `CandidateList` + `CursorMovableCandidateList` + `PageableCandidateList`
- `FCITX_CONFIGURATION`マクロによる設定定義
- `FCITX_ADDON_FACTORY_V2`マクロによるファクトリ登録

**検討した代替案**:
- C++17に留める: ユーザーがC++20を指定しているため採用しない

## 7. テスト戦略

**決定**: 三層テストアーキテクチャを採用する。

**根拠**: 憲章のテスト標準（原則II）に準拠。

| 層 | ツール | 対象 |
|----|--------|------|
| Rustユニットテスト | `cargo test` | libsekka内部ロジック（変換、辞書検索、ローマ字変換） |
| C ABIテスト | `c_tests/`（C/C++） | FFI境界の正しさ（ポインタ管理、文字列受け渡し） |
| C++統合テスト | GoogleTest | fcitx5フロントエンドの入力フロー全体 |

## 8. 辞書ストレージパス

**決定**: XDG Base Directory仕様に従う。v1.1で、マスター辞書はfcitx5のStandardPathsによる
探索、ユーザー辞書はStandardPathsのユーザーディレクトリに更新した（詳細はfcitx5-sekkaの
README「辞書の探索」）。

| 種別 | パス |
|------|------|
| マスター辞書 | `sekka/master-dict.db`をStandardPaths（PkgData）で探索: `$XDG_DATA_HOME/fcitx5/` → `$XDG_DATA_DIRS`の各`fcitx5/` → fcitx5のインストール先。明示指定時は探索しない。0444必須 |
| ユーザー辞書 | `$XDG_DATA_HOME/fcitx5/sekka/user-dict.db`（未設定なら`~/.local/share/fcitx5/sekka/user-dict.db`） |
| 設定ファイル | `~/.config/fcitx5/conf/sekka.conf` |
| 辞書リスト | `~/.local/share/fcitx5/sekka/dictionary_list` |
