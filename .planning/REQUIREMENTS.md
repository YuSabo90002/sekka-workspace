# Requirements: fcitx5-sekka

**Defined:** 2026-09-26
**Milestone:** v1.1 辞書パスの StandardPaths 探索化
**Core Value:** ローマ字入力からSekka独自の大文字規則に基づくローカルなかな漢字変換が、外部サーバー通信なしに高速・正確に動作すること。

## v1.1 Requirements

辞書の位置を fcitx5 の StandardPaths で解決し、`/usr/share` を持たない環境（NixOS 等）でも設定なしで Sekka が動くようにする。

**前提（CR-01 との関係）:** 書き込み可能な辞書パスを拒否するガード（`02.1-REVIEW` CR-01、mmap 中の書き換えによる SIGBUS 防止）は探索で見つけたパスにもそのまま適用する。`sekka-dict-tool` の出力は 0444 なので、そのまま置けば通る。ガードは緩めない。

### マスター辞書の探索（PATH）

- [x] **PATH-01**: `DictionaryPath` 未指定時、`StandardPaths::locate(PkgData, "sekka/master-dict.db")` の探索順（`XDG_DATA_HOME` → `XDG_DATA_DIRS` → fcitx5 のインストール先）でマスター辞書を見つけて読み込む
- [x] **PATH-02**: `/usr/share/fcitx5/sekka/` が無く、辞書が `XDG_DATA_DIRS` 上の別 prefix にだけある環境（NixOS 相当）でも、設定なしで変換できる
- [x] **PATH-03**: ユーザーが `$XDG_DATA_HOME/fcitx5/sekka/master-dict.db` に置いた辞書（書き込み不可 0444）がシステムの辞書より優先される。CR-01 ガードは維持する
- [x] **PATH-04**: `DictionaryPath` を明示指定した場合はそのパスだけを使い、探索しない（v1.0 と同じ）
- [x] **PATH-05**: v1.0 の旧既定値 `/usr/share/fcitx5/sekka/master-dict.db` が `sekka.conf` に書かれている環境でも、v1.1 へ更新後にマスター辞書を読み込める（実現方法はフェーズの discuss で決める）
- [x] **PATH-06**: 探索で辞書が見つからないとき、既存の辞書エラー通知で「見つからない」と知らせ、探した場所が分かる
- [x] **PATH-07**: 設定 UI でパスを変更・消去すると、fcitx5 を再起動せずに探索結果または指定パスへ切り替わる

### ユーザー辞書（USER）

- [x] **USER-01**: `UserDictionaryPath` 未指定時、ユーザー辞書は `StandardPaths::userDirectory(PkgData)/sekka/user-dict.db` に作られ、読み込まれる（`XDG_DATA_HOME` に従う）
- [x] **USER-02**: `XDG_DATA_HOME` 未設定の環境では、ユーザー辞書のパスが v1.0 と同じになり、学習済みデータがそのまま引き継がれる
- [x] **USER-03**: `UserDictionaryPath` を明示指定した場合はそのパスを使う（v1.0 と同じ）

### ビルドと API（BUILD）

- [x] **BUILD-01**: fcitx5-sekka は旧 `StandardPath`（deprecated）を使わず、新 `StandardPaths` API だけでパスを解決する
- [x] **BUILD-02**: fcitx5 の下限を 5.1.13 に上げ、それより古い fcitx5 では configure 時にバージョンを示すエラーで止まる。README の要件記載も揃える

### 検証（TEST）

- [x] **TEST-01**: E2E で、`DictionaryPath` 未指定かつ `XDG_DATA_DIRS` を一時 prefix だけに向けた隔離 fcitx5 が、その prefix の辞書で変換できることを確かめる
- [x] **TEST-02**: E2E で、`XDG_DATA_HOME` を一時ディレクトリに向けたとき、ユーザー辞書がそこに作られ学習が永続化されることを確かめる
- [x] **TEST-03**: 既存の3層テストゲート（`cargo test` / `ctest` / `pytest e2e`）が変更後も全て通る

### 文書（DOC）

- [x] **DOC-01**: README（日英）と spec 文書に、辞書の探索順・明示指定による上書き・0444 の条件を書く

## Future Requirements

v1.0 からの持ち越し（`PROJECT.md` § Backlog、`milestones/v1.0-MILESTONE-AUDIT.md` の `tech_debt` が正）。本 milestone では扱わない。

- 文書ドリフト（`data-model.md` のヘッダ長、SymSpell 節、`tasks.md` の削除済みセッター）
- D-97: SymSpell 層の候補件数上限
- `candidate_list_test.cpp` のコールバック中破棄ケース
- Nyquist VALIDATION / SECURITY.md のカバレッジ
- `DICT-V2-01` / `DICT-V2-02`（語彙抽出による辞書拡大）

## Out of Scope

| Feature | Reason |
|---------|--------|
| Nix パッケージ（flake の packages / derivation）の作成 | v1.1 はアプリ側の可搬性修正に限る（ユーザー指定） |
| `XDG_DATA_HOME` を変えた人のユーザー辞書を旧パスから自動移行 | v1.0 の利用者が限られる。必要なら手で移せる |
| 旧 `StandardPath` との両対応（fcitx5-cskk 方式の `__has_include` 分岐） | 下限を 5.1.13 に上げるので不要 |
| CR-01 ガードの緩和（ユーザー書き込み可能な辞書の許可） | mmap 中の書き換えで fcitx5 ごと SIGBUS で落ちる危険が残る |

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| PATH-01 | Phase 6 | Complete |
| PATH-02 | Phase 6 | Complete |
| PATH-03 | Phase 6 | Complete |
| PATH-04 | Phase 6 | Complete |
| PATH-05 | Phase 6 | Complete |
| PATH-06 | Phase 6 | Complete |
| PATH-07 | Phase 6 | Complete |
| USER-01 | Phase 6 | Complete |
| USER-02 | Phase 6 | Complete |
| USER-03 | Phase 6 | Complete |
| BUILD-01 | Phase 6 | Complete |
| BUILD-02 | Phase 6 | Complete |
| TEST-01 | Phase 7 | Complete |
| TEST-02 | Phase 7 | Complete |
| TEST-03 | Phase 7 | Complete |
| DOC-01 | Phase 7 | Complete |

**Coverage:**

- v1.1 requirements: 16 total
- Mapped to phases: 16
- Unmapped: 0 ✓

---
*Requirements defined: 2026-09-26*
*Last updated: 2026-09-26 after ROADMAP.md creation (Phase 6 / Phase 7, 16/16 mapped)*
