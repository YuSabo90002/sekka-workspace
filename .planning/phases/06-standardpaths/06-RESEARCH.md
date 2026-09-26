# Phase 6: 辞書パスのStandardPaths探索化 - Research

**Researched:** 2026-09-26
**Domain:** fcitx5 新`StandardPaths`/`Configuration`フレームワーク（5.1.13+）、辞書パス探索とCR-01書き込み拒否ガードの統合、fcitx5 configure時バージョンゲート（CMake）
**Confidence:** HIGH — 主要主張はすべて (a) ローカルにインストール済みの fcitx5 5.1.16（`/nix/store/gahwrayc7k5inrk1l65lf8914zym4kxj-fcitx5-5.1.16`、本プロジェクトの flake.nix が実際に使う `pkgs.fcitx5`）のヘッダ直読、(b) 同バイナリ（`libFcitx5Utils.so.5.1.16`）への `strings` 直接照合、(c) GitHub `fcitx/fcitx5` master の実装ソース（`standardpaths.cpp` / `standardpaths_p.h` / `standardpaths_p_unix.cpp` / `configuration.cpp` / `iniparser.cpp` / `option.h`）の直読、(d) 本リポジトリのビルド済み成果物（`fcitx5-sekka/build/test/*_tests.cmake`）の直読で確認済み。

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

- **D-121:** `DictionaryPath` の値が v1.0 の旧既定値 `/usr/share/fcitx5/sekka/master-dict.db` と**完全一致**する場合は、空（未指定）と同じに扱い、常に StandardPaths 探索を行う。ファイルの有無では分岐しない（通常ディストロの v1.0 利用者にも PATH-03 の `XDG_DATA_HOME` 優先が効くようにするため）。明示指定のパスが存在しないときに探索へフォールバックする方式は採らない（PATH-04 に反し、打ち間違いを隠すため）。前提: fcitx5 は設定UIで保存すると既定値を含む全項目を conf に書き出すので、一度でも保存した v1.0 利用者の `sekka.conf` にはこの文字列が明示値として残っている（fcitx5 の仕様。research で `Configuration::save` の挙動を確認すること）
- **D-122:** 旧既定値の読み替えは**メモリ上の設定値だけ**を空に置き換える。`sekka.conf` への書き戻し（起動時マイグレーション）はしない。これにより設定UIには空欄（＝自動探索）が表示され、ユーザーが次に保存したとき自然に空で書かれる。表示と実際の挙動が食い違わないことが目的。読み替えは設定を読み込む全経路（起動時・`reloadConfig()`・`setConfig()`）で効くこと
- **D-123:** 旧既定値は `DictionaryPath` の新しい既定値（空文字列）とは別の定数として持つ（比較対象としてのみ使う）
- **D-124:** 探索は `StandardPaths::locateAll`（またはそれに相当する全候補の優先順走査）で行い、候補を優先順（`XDG_DATA_HOME` → `XDG_DATA_DIRS` → fcitx5 のインストール先）に試す。**書き込み可能（CR-01 で拒否対象）な候補は読まずに飛ばし、次の候補を試す**。飛ばした候補ごとに既存の CR-01 拒否の文面で通知する。CR-01 ガード自体は緩めない（拒否したパスは一切読まない）
- **D-125:** 書き込み可能に加え、D-64 の失敗種別（見つからない以外の「開けない（権限）」「壊れている（形式/バージョン不一致）」「その他」）で失敗した候補も**同じく飛ばして次候補を試し**、飛ばした候補ごとに既存の種別文面で通知する。使える最初の候補を読み込む。D-105 の「失敗しても入力を止めない」に沿う（例: 古いフォーマットの辞書を `XDG_DATA_HOME` に残していてもシステム辞書で変換が続く）
- **D-126:** 飛ばす・次候補へ進む挙動は**探索時だけ**。`DictionaryPath` を明示指定した場合は v1.0 と同じくそのパスだけを試し、失敗したら辞書なし（PATH-04）
- **D-127:** 全候補が見つからない／全候補が飛ばされたときは「見つからない」通知を出す（PATH-06）。通知には探した場所が含まれること（ROADMAP SC4）
- **D-128:** `DictionaryPath` と `UserDictionaryPath` の両方に `ToolTipAnnotation` を付け、「空欄なら自動で探す／既定の場所を使う」旨を説明する。項目名（ラベル）は変えない。`po/ja.po` に訳を足す。`UserDictionaryPath` は v1.0 から既定が空で同じ説明の欠落があるため、併せて直す

### Claude's Discretion

- 「見つからない」通知本文に探した場所をどこまで載せるか（ユーザーはこの論点を選ばず Claude に委ねた）。方針: ログ（`FCITX_WARN`）には全候補パスを出し、通知本文は簡潔にする。ただし SC4「探した場所を含む」は満たすこと（例: ユーザー側の置き場所 `userDirectory(PkgData)/sekka/` を明示し、残りは件数や先頭数件に畳む等）。NixOS では `XDG_DATA_DIRS` が十数件の `/nix/store` パスになり得る点を考慮する。文面はパスと種別のみでユーザーの入力履歴を含めない（D-105）
- D-124/D-125 で1回の `openDictionaries()` 中に複数の候補を飛ばして通知するときの重複抑止（`notifyDictionaryError` はドメインごとに直近1件の (path, body) しか覚えておらず、成功時にスロットをクリアする）。`reloadDictionaries()` の繰り返しで同じ通知が積み上がらない範囲で planner が設計してよい
- 実際に読み込んだマスター辞書のパスをログ（INFO 相当）に出すかどうか
- `HOME` / `XDG_DATA_HOME` がどちらも無い等で `userDirectory(PkgData)` が空になった場合の扱い（v1.0 は `HOME` 未設定ならユーザー辞書なし）
- 探索のタイミングは `openDictionaries()` が呼ばれるとき（起動時と設定保存時の `reloadDictionaries()`）のみ。ファイル監視はしない

### Deferred Ideas (OUT OF SCOPE)

- 設定UIに「今読み込んでいる辞書のパス」を表示する — 本 discuss では選ばれず、新しい表示機能になるため扱わない

### 既に確定している前提（REQUIREMENTS.md / PROJECT.md 由来）

- 探索 API・探索順は PATH-01、ユーザー辞書の既定パスは USER-01〜03、新 `StandardPaths` API のみ使用・下限 5.1.13 は BUILD-01/02 が正
- 旧 `StandardPath` との両対応（`__has_include` 分岐）はしない、Nix パッケージは作らない、旧パスからのユーザー辞書自動移行はしない、CR-01 は緩めない（REQUIREMENTS.md § Out of Scope）
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| PATH-01 | `DictionaryPath` 未指定時、`StandardPaths` の探索順でマスター辞書を見つけて読み込む | 「StandardPaths API 詳解」「PkgData 候補列の構築」節。`locate()` は先頭一致のみで書込チェックをしないため、D-124 の飛ばし処理には `locateAll()` を使う必要があると訂正 |
| PATH-02 | `/usr/share` が無く辞書が `XDG_DATA_DIRS` の別prefixにのみある環境でも変換できる | 「PkgData 候補列の構築」節。開発機自体がこの条件を満たすことを実測で確認（`FCITX_INSTALL_PKGDATADIR` に `sekka` サブディレクトリが無い） |
| PATH-03 | `$XDG_DATA_HOME/fcitx5/sekka/master-dict.db`（0444）がシステム辞書より優先。CR-01維持 | 「PkgData 候補列の構築」「CR-01×探索の統合」節 |
| PATH-04 | 明示指定時は探索しない | 既存 `openDictionaries()` の分岐（sekka.cpp:413-437）を維持するだけで満たせる。E2E既存ゲートがこの経路のみを常用 |
| PATH-05 | v1.0旧既定値が `sekka.conf` に残っていても読み込める | 「D-121前提の検証」節（前提を訂正しつつ、機構自体は妥当と結論） |
| PATH-06 | 見つからない場合の通知に探した場所を含む | 「候補列を伴う通知設計」節 |
| PATH-07 | 設定UIでの変更が再起動なしで反映 | 既存 `reloadDictionaries()`（sekka.cpp:337-369）がそのまま使える。新規経路不要 |
| USER-01 | `UserDictionaryPath` 未指定時、`userDirectory(PkgData)/sekka/user-dict.db` | 「userDirectory(PkgData) の解決規則」節 |
| USER-02 | `XDG_DATA_HOME` 未設定環境でv1.0と同一パスになり学習継承 | 「userDirectory(PkgData) の解決規則」節で完全一致を確認 |
| USER-03 | 明示指定時はそのパスを使う | 既存分岐を維持するだけ |
| BUILD-01 | 旧 `StandardPath` を使わず新 `StandardPaths` のみ使用 | 「State of the Art」節 |
| BUILD-02 | fcitx5 下限を5.1.13に上げ、未満はconfigureエラー | 「バージョンゲートの仕組み」節 |
</phase_requirements>

## Summary

本フェーズの核心技術は fcitx5 5.1.13 で追加された新 `StandardPaths` クラス（`fcitx-utils/standardpaths.h`）である。ローカルにインストール済みの fcitx5 5.1.16（本プロジェクトの `flake.nix` が実際に使う `pkgs.fcitx5`）のヘッダとバイナリ（`libFcitx5Utils.so.5.1.16`）、および GitHub `fcitx/fcitx5` master の実装ソースを直読した結果、`StandardPaths::locate`/`locateAll` は候補列を `XDG_DATA_HOME系ユーザーディレクトリ → XDG_DATA_DIRS系システムディレクトリ → fcitx5自身のビルド時pkgdatadir（`FCITX_INSTALL_PKGDATADIR`)` の順で構築し、各候補について `std::filesystem::exists` だけを見て存在確認を行う（**書き込み可否は一切見ない**）ことが確認できた。したがって D-124 の「書き込み可能な候補を飛ばして次を試す」ロジックは `locate()`（先頭1件のみ返す）では実現できず、**`locateAll()` で全候補を取得してから CR-01 と D-64 の判定を手で1件ずつ回す**実装が必須になる。

`userDirectory(PkgData)` は `${XDG_DATA_HOME:-$HOME/.local/share}/fcitx5` に解決され、`XDG_DATA_HOME` 未設定なら v1.0 が `sekka.cpp:494-501` で手組みしていた `$HOME/.local/share/fcitx5/sekka/user-dict.db` と**文字列として完全一致**することを、GitHub 上の実装ソース (`standardpaths_p_unix.cpp`) の読解で確認した。ただし `HOME` と `XDG_DATA_HOME` が両方未設定のとき、`userDirectory()` は空文字列を返すのではなく **`std::runtime_error("Home is not set")` を投げる**ことが分かった（このメッセージ文字列はローカルの `libFcitx5Utils.so.5.1.16` に実際に埋め込まれていることを `strings` で確認済み）。v1.0はこの場合単に「ユーザー辞書なし」として静かに動き続けていたが、v1.1で `StandardPaths::global()` を最初に呼んだ瞬間にこの例外が飛ぶと、D-35「入力を止めない」規律に反してアドオン全体（あるいはfcitx5プロセス全体）が落ちる恐れがある。**この例外の扱いを明示的に決めることは本フェーズの必須タスクである**（Claude's Discretion 項目「`userDirectory(PkgData)` が空になった場合の扱い」は「空になる」ケースだけでなく「例外を投げる」ケースを含めて設計する必要がある、という訂正）。

D-121の前提（「設定UIで一度でも保存した v1.0 利用者の `sekka.conf` には旧既定値が明示値として残っている」）については、GitHub 上の `Configuration::save()`/`RawConfig::setImplicit()`/`writeAsIni()`/`readFromIni()` を直読した結果、**設定UI経由（`Controller1.SetConfig` → 既存の `setConfig()` → `safeSaveAsIni()`）で保存された既定値は、アクティブな `Key=Value` 行としてではなく `# Key=Value` という**コメント行**として書かれ、読み込み時はコメット行として無視される**ことが分かった。つまり「値を一度も変更していないユーザーが設定UIで保存する」という最も典型的な経路では、旧既定値の文字列は**アクティブな設定値としては残らない**（v1.1にアップグレードした瞬間、その項目は自動的に新既定値の空文字列に戻る）。この点でD-121の前提説明は不正確である。しかし、`sekka.conf` を `Configuration::save()` を経由せず**直接**書き込む経路（手編集、パッケージングが同梱するサンプル設定、あるいは本開発機のような home-manager 的な宣言的設定管理が生成する ini）では、この既定値がアクティブな値として書かれ得る。D-121〜D-123 の読み替え機構自体は安全な no-op（該当しなければ何もしない）であり、この訂正後もその設計は妥当と判断する。

BUILD-02 について、`find_package(Fcitx5Core 5.1.13 REQUIRED)` は既存の 5.1.12 指定と全く同じ仕組み（`Fcitx5CoreConfigVersion.cmake` の `AnyNewerVersion` 互換判定）で configure 時に明確なエラーで止まることを、ローカルにインストールされた `Fcitx5CoreConfigVersion.cmake` の内容で確認した。ローカル開発環境の fcitx5 は 5.1.16（`pkg-config --modversion Fcitx5Core`）であり、5.1.13 の下限を既に満たしている。

**Primary recommendation:** `openDictionaries()` のマスター辞書ブロックを、(1) `StandardPaths::global().locateAll(StandardPathsType::PkgData, "sekka/master-dict.db")` で全候補を取得し、(2) CR-01 の `access(W_OK)` チェックとD-64のロード試行を1件ずつ回して最初に使える候補を採用する**候補列ウォーク関数**として `sekkacandidatelist.cpp` と同じ流儀で切り出し、(3) `userDirectory(PkgData)` 呼び出しは `try/catch(const std::runtime_error&)` で必ず囲んでD-35を守る、という3点を軸に実装する。

## Architectural Responsibility Map

本プロジェクトはWebアプリではなくデスクトップIMEアドオンであるため、テンプレートの「Browser/API/DB」ではなく、実際のレイヤー（fcitx5コア・fcitx5-sekkaアドオン・libsekka・configtool）に対応づける。

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| 環境変数からの候補ディレクトリ列構築（`XDG_DATA_HOME`/`XDG_DATA_DIRS`解釈） | fcitx5コア（`StandardPaths`, `libFcitx5Utils.so`） | — | fcitx5本体が提供する薄いラッパーであり、fcitx5-sekka側で再実装しない（Don't Hand-Roll） |
| 候補ごとのCR-01書込チェック・D-64エラー種別判定・スキップ継続 | fcitx5-sekkaアドオン（`sekka.cpp`） | — | CR-01/D-64はSekka固有のポリシーであり、fcitx5コアのAPIには存在しない |
| 実際の辞書ファイルI/O・mmap・FORMAT_VERSION判定 | libsekka（Rust, `sekka_file_dict_new_with_error`） | — | Phase 02.1で確立済み。本フェーズでは変更しない |
| 旧既定値→空文字列の読み替え | fcitx5-sekkaアドオン（`SekkaEngine`の設定読込フック） | — | Sekka固有の後方互換ロジック。fcitx5コアには存在しない |
| 設定ファイルのINI直列化・実装値のコメントアウト（`isImplicit`） | fcitx5コア（`Configuration`/`RawConfig`/`iniparser`） | — | fcitx5-sekkaは`Option<std::string>`を宣言するだけで、直列化ロジックは一切持たない |
| 設定UIでのツールチップ表示 | fcitx5コア／configtool（外部プロセス） | fcitx5-sekkaアドオン（`ToolTipAnnotation`で文言を提供） | 表示自体はconfigtoolの責務。fcitx5-sekkaは`dumpDescription()`でメタデータを渡すだけ |
| ビルド時fcitx5バージョンゲート | ビルドシステム（CMake, `find_package`） | — | `Fcitx5CoreConfigVersion.cmake`の標準機構。手書きの`if(VERSION_LESS)`を書く必要がない |

## Standard Stack

本フェーズは新規の外部パッケージを導入しない。既存依存（`Fcitx5Core`, `Fcitx5ModuleNotifications`）のバージョン下限のみを上げる。

### Core

| API/依存 | バージョン | 用途 | Why Standard |
|---------|-----------|------|--------------|
| `fcitx-utils/standardpaths.h`（`fcitx::StandardPaths`） | fcitx5 5.1.13+ で追加 [VERIFIED: nix store `/nix/store/gahwrayc7k5inrk1l65lf8914zym4kxj-fcitx5-5.1.16/include/Fcitx5/Utils/fcitx-utils/standardpaths.h:1-2` — ヘッダのコピーライトが2025年でCSSlayer名義、旧`standardpath.h`と併存] | XDGベースディレクトリ準拠の探索・書き込み | fcitx5本体が公式に提供する後継API。fcitx5-anthy/fcitx5-hangul/fcitx5-skk等の他アドオンも同じAPIへ移行済み（PROJECT.md記載の参照実装） |
| `find_package(Fcitx5Core 5.1.13 REQUIRED)` | 5.1.13以上 | ビルド時バージョンゲート | 既存の5.1.12指定と同じ仕組みをそのまま流用できる |

**Version verification:**
```bash
pkg-config --modversion Fcitx5Core
# => 5.1.16 （ローカル開発機で実測。2026-09-26）
```
ローカル開発機は既に5.1.13以上を満たしており、BUILD-02のために開発環境を更新する必要はない。

**Installation:** 新規パッケージのインストールは不要（`fcitx5-sekka/CMakeLists.txt` の `find_package(Fcitx5Core 5.1.12 REQUIRED)` の版数を `5.1.13` に上げるだけ）。

## Package Legitimacy Audit

本フェーズは新規の外部パッケージ（npm/PyPI/crates等）を一切導入しない。既存の `Fcitx5Core`/`Fcitx5ModuleNotifications`（システムパッケージ、CMake `find_package`経由）のバージョン下限を上げるのみであるため、Package Legitimacy Gateの対象外。

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

## Architecture Patterns

### System Architecture Diagram

```
                         ┌─────────────────────────────┐
                         │ 設定読込トリガー              │
                         │ (1) SekkaEngine ctor         │
                         │ (2) reloadConfig() (D-Bus     │
                         │     ReloadAddonConfig)        │
                         │ (3) setConfig() → save →      │
                         │     reloadConfig()             │
                         └──────────────┬───────────────┘
                                        │ readAsIni(config_, "conf/sekka.conf")
                                        ▼
                         ┌─────────────────────────────┐
                         │ D-121/122 旧既定値の読み替え   │  ← 新規: 3箇所すべてで
                         │ config_.dictionaryPath ==     │     呼ぶ共有フック
                         │  LEGACY_DEFAULT なら ""へ置換 │
                         └──────────────┬───────────────┘
                                        ▼
                         ┌─────────────────────────────┐
                         │ openDictionaries()            │
                         └──────────────┬───────────────┘
                                        │
                     dictionaryPath が非空？
                     ┌──────────yes─────┴───────no(探索)──────┐
                     ▼                                        ▼
      ┌───────────────────────────┐          ┌──────────────────────────────────┐
      │ 明示パス1件のみ試す (PATH-04) │          │ StandardPaths::global()            │
      │ v1.0と同じCR-01+D-64判定     │          │   .locateAll(PkgData,              │
      └──────────────┬────────────┘          │     "sekka/master-dict.db")        │
                     │                        │ → 候補列 [XDG_DATA_HOME/fcitx5/..., │
                     │                        │    XDG_DATA_DIRS各prefix/fcitx5/...,│
                     │                        │    fcitx5本体のpkgdatadir]          │
                     │                        └──────────────┬───────────────────┘
                     │                                       ▼
                     │                        ┌──────────────────────────────────┐
                     │                        │ 候補ウォーク（新規関数、pure）      │
                     │                        │ for each candidate:                │
                     │                        │   access(W_OK)==0? → CR-01拒否・   │
                     │                        │     notify・次候補へ (D-124)       │
                     │                        │   load失敗(D-64 3種別)? → notify・  │
                     │                        │     次候補へ (D-125)               │
                     │                        │   load成功 → 採用して終了           │
                     │                        └──────────────┬───────────────────┘
                     └───────────────┬───────────────────────┘
                                     ▼
                     どの候補も使えない場合 → 「見つからない」通知
                     (探した場所を含む。D-127/PATH-06)
                                     ▼
                     ┌─────────────────────────────────────┐
                     │ ユーザー辞書:                           │
                     │ userDictionaryPath が空なら             │
                     │   try { userDirectory(PkgData) }       │
                     │   catch(runtime_error) { 空のまま扱う }  │ ← 新規: HOME/XDG_DATA_HOME
                     │   / "sekka/user-dict.db"                │    両方未設定時の例外対策
                     │ 非空なら明示パスをそのまま使う (USER-03)  │
                     └─────────────────────────────────────┘
```

### Recommended Project Structure

新規ファイルを1組追加し、候補ウォークのロジックを`sekka.cpp`から切り出す（既存の`sekkacandidatelist.cpp`/`.h`と同じ「fcitx5依存の薄い部分」と「pure logic」の分離パターンに従う）。

```
fcitx5-sekka/src/
├── sekka.cpp / sekka.h          # 既存。openDictionaries()から新関数を呼ぶだけに簡素化
├── sekkaconfig.h                # 既存。DictionaryPath既定値を "" に変更 + ToolTipAnnotation追加
├── sekkadictpath.h / .cpp       # 新規（提案）: 候補ウォークのpure logic
│                                 #   - CR-01 access(W_OK)判定
│                                 #   - D-64 3種別判定との結合
│                                 #   - "旧既定値と完全一致なら空とみなす"比較
│                                 #   - std::vector<std::filesystem::path>を受け取り、
│                                 #     どのfcitx5 APIにも依存しないためGTestで
│                                 #     StandardPathsのstateを一切触らずに検証できる
```

### Pattern 1: 候補ウォークをStandardPathsから独立させる

**What:** `StandardPaths::locateAll()`が返す`std::vector<std::filesystem::path>`（または明示指定時の1件だけの列）を受け取り、CR-01/D-64判定をかけて「採用したパス」「飛ばした候補とその理由」を返すpure関数に切り出す。
**When to use:** マスター辞書探索ロジック全体（PATH-01〜PATH-06）。
**Why:** `fcitx::StandardPaths::global()`はプロセス内シングルトンで、`HOME`/`XDG_DATA_HOME`をコンストラクタで一度だけ読む[VERIFIED: `standardpaths.cpp:98-122`（GitHub `fcitx/fcitx5` master, 2026-09-26取得）— `global()`は`static std::unique_ptr<StandardPaths> global_`を`std::call_once`相当のmutexガード付きで初期化し、以後は同じインスタンスを返す]。候補ウォークのCR-01/D-64判定ロジックだけをpure関数に切り出せば、GTestから環境変数やStandardPathsの状態を一切操作せずに「書込可能な候補を飛ばす」「壊れた候補を飛ばす」を`std::filesystem`の一時ファイルだけで検証できる。

**Example（既存のCR-01チェックをそのまま候補ごとに適用する形。実装のスケッチであり、既存コードの引用ではない）:**
```cpp
// sekka.cpp:414 の既存チェックを候補ごとに繰り返す形にする
// （既存の access(W_OK) 判定・switch(dictError) 判定はそのまま再利用できる）
for (const auto &candidate : candidates) {
    if (::access(candidate.c_str(), W_OK) == 0) {
        // 02.1-REVIEW CR-01: 既存の拒否ロジックと同じ文面で通知し、次候補へ
        continue;
    }
    int dictError = SEKKA_DICT_OK;
    auto *dict = sekka_file_dict_new_with_error(candidate.c_str(), "UTF-8", &dictError);
    if (dict) {
        return {dict, candidate};
    }
    // D-64: 既存のswitch(dictError)と同じ文面で通知し、次候補へ
}
```

### Pattern 2: `userDirectory(PkgData)` は必ず例外境界で囲む

**What:** `StandardPaths::global().userDirectory(StandardPathsType::PkgData)`の呼び出しを`try/catch(const std::runtime_error&)`で囲む。
**When to use:** ユーザー辞書の既定パス構築（USER-01/02）。
**Why:** `HOME`と`XDG_DATA_HOME`が両方未設定のとき、`StandardPaths::global()`の初回呼び出し（コンストラクタ）が`std::runtime_error("Home is not set")`を投げる[VERIFIED: `standardpaths_p_unix.cpp:49-62`（GitHub master）+ ローカルの`libFcitx5Utils.so.5.1.16`に対する`strings`出力で該当文字列 `Home is not set` を3箇所確認済み]。v1.0は`std::getenv("HOME")`が`nullptr`のときは単に「ユーザー辞書なし」として続行していた（`sekka.cpp:497-501`）。同じ静かなフォールバックを維持するには、この例外をアドオン側で捕捉し「ユーザー辞書なし」として続行する必要がある。**捕捉しなければD-35「入力を止めない」規律を破る**（最悪、addon初期化中の未捕捉例外でfcitx5プロセス自体が落ちる）。

### Pattern 3: 設定読込フックを3箇所すべてに配線する

**What:** D-121/D-122の「旧既定値→空」の読み替えを、`config_`がRawConfigから再構築される**すべての**箇所に配線する。
**Why:** `SekkaEngine`のコンストラクタは`reloadConfig()`を呼ばず、`fcitx::readAsIni(config_, "conf/sekka.conf")`を**独自に複製**している[VERIFIED: `fcitx5-sekka/src/sekka.cpp:220-230`。該当行:
```
226	    fcitx::readAsIni(config_, "conf/sekka.conf");
227	    openDictionaries();
```
一方 `reloadConfig()` は同じ呼び出しを別の場所で持つ:
```
288	    fcitx::readAsIni(config_, "conf/sekka.conf");
289	    reloadDictionaries();
```
]。したがって、config_がRawConfigから populate される実際の入口は**2か所**（コンストラクタ226行目、`reloadConfig()`288行目）であり、`setConfig()`（301-310行目）は最終的に`reloadConfig()`を呼ぶので288行目経由でカバーされる。D-122が「起動時・`reloadConfig()`・`setConfig()`の全経路」と3つ挙げているのは、実装上ユニークな入口が2か所であることを言い換えたものであり、**226行目と288行目の両方に同じ読み替え処理を挿入すること**（1か所だけ直すと起動時だけ、あるいはリロード時だけ効かなくなる）。共有ヘルパー関数（例: `applyLegacyDictionaryPathDefault()`）を1つ作り、両方の`readAsIni`呼び出しの直後に呼ぶのが安全。

### Anti-Patterns to Avoid

- **`locate()`（単数版）だけで済ませる:** `locate()`は最初に`std::filesystem::exists`が真になった候補を無条件に返すため、CR-01の書込チェックを挟めない。D-124の「書き込み可能な候補を飛ばして次を試す」には**`locateAll()`で全候補を取得してから手で回す**実装が必須[VERIFIED: `standardpaths.cpp:166-199`（GitHub master）— `locate()`/`locateAll()`はいずれも`std::filesystem::exists`のみを判定し、書込可否は判定しない]。
- **`StandardPaths::global()`の例外を無視する:** 上記Pattern 2の通り、`userDirectory(PkgData)`は無条件に呼ぶとプロセスを落としうる。
- **D-121の読み替えを1か所にしか入れない:** 上記Pattern 3の通り、コンストラクタと`reloadConfig()`の2か所は独立したコードパスである。

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| `XDG_DATA_HOME`/`XDG_DATA_DIRS`のパース・重複除去・優先順構築 | 自前の`getenv("XDG_DATA_DIRS")`+`split(':')`実装 | `fcitx::StandardPaths::global().locateAll(PkgData, "sekka/master-dict.db")` | fcitx5本体側で重複除去（`std::unordered_set`によるdedup）・末尾スラッシュ除去・`FCITX_DATA_HOME`/`FCITX_DATA_DIRS`によるfcitx5固有の上書きまで実装済み[VERIFIED: `standardpaths_p_unix.cpp:99-116`] |
| 「既定値のまま保存された項目はコメントアウトする」INI直列化ロジック | 自前のINIパーサ／シリアライザ | `fcitx::Configuration::save()` + `fcitx::safeSaveAsIni()`（既存で使用中、変更不要） | 既にfcitx5-sekkaが使っている経路であり、`isImplicit`によるコメントアウト・原子的リネームでの保存まで提供済み[VERIFIED: `configuration.cpp:126-139`, `iniparser.cpp:107-155,189-201`] |

**Key insight:** 本フェーズで新規に「手で書く」必要があるのは、CR-01(書込拒否)とD-64(3種別のロード失敗)を**候補列に対して繰り返す**ロジックだけである。それ以外（ディレクトリ列の構築・存在確認・INI直列化）はすべてfcitx5コアが提供する既存APIの組み合わせで済む。

## Common Pitfalls

### Pitfall 1: `userDirectory(PkgData)`は「空パス」ではなく例外を投げることがある
**What goes wrong:** `HOME`と`XDG_DATA_HOME`が両方未設定の環境で`StandardPaths::global()`を呼ぶと、空の`std::filesystem::path`が返るのではなく`std::runtime_error("Home is not set")`が投げられる。
**Why it happens:** `defaultPaths()`内部で、フォールバック先（`.local/share`のような相対パス）を`HOME`から組み立てる必要があり、`HOME`自体が取得できないとその場で`throw`する実装になっている[VERIFIED: `standardpaths_p_unix.cpp:49-62`]。
**How to avoid:** ユーザー辞書パス構築を`try/catch(const std::runtime_error&)`で囲み、捕捉時はv1.0同様「ユーザー辞書なし」として`openDictionaries()`を続行する。
**Warning signs:** ヘッドレス／サービス的な実行環境（`HOME`未設定のsystemdサービスなど）で入力メソッド全体が起動時に落ちる。

### Pitfall 2: `locate()`はCR-01の書込チェックをしない
**What goes wrong:** `StandardPaths::locate(PkgData, "sekka/master-dict.db")`をそのままD-124の実装に使うと、書き込み可能な候補が見つかった時点でそれを返してしまい、CR-01の「書き込み可能なら飛ばして次を試す」が実現できない。
**Why it happens:** `locate()`は`std::filesystem::exists`だけを判定条件にしており、パーミッションは一切見ない[VERIFIED: `standardpaths.cpp:166-181`]。
**How to avoid:** `locateAll()`で全候補を取得し、CR-01/D-64判定を手で1件ずつ回す（Pattern 1）。

### Pitfall 3: D-121読み替えフックの設置漏れ
**What goes wrong:** `reloadConfig()`だけにD-121の読み替えを入れても、起動直後（コンストラクタ）の1回目のロードには効かない。
**Why it happens:** コンストラクタは`reloadConfig()`を呼ばず、同じ`readAsIni`呼び出しを独自にインライン化している（Pattern 3参照）。
**How to avoid:** 共有ヘルパー関数を作り、コンストラクタ（226行目付近）と`reloadConfig()`（288行目付近）の両方から呼ぶ。
**Warning signs:** 「設定を保存し直すと効くが、fcitx5を再起動しただけでは旧既定値のままシステム辞書が優先されない」ような再現条件のズレ。

### Pitfall 4: D-121前提の過信
**What goes wrong:** 「設定UIで一度保存したv1.0利用者は`sekka.conf`に旧既定値が明示的に残っている」という前提を"よくあるケース"として設計判断に使うと、実際にはこのケースは稀（設定UI経由の保存では既定値はコメント化される）であり、判断を誤る。
**Why it happens:** `Configuration::save()`は全項目を`marshall()`するが、`RawConfig::setImplicit(isDefault())`により既定値のまま保存された項目は`writeAsIni()`で`# Key=Value`という**コメント行**として書かれ、`readFromIni()`はコメント行を無条件にスキップする[VERIFIED: `configuration.cpp:126-139`, `iniparser.cpp:107-155`（`writeAsIni`）, `iniparser.cpp:59-70`（`readFromIni`の`#`スキップ）]。
**How to avoid:** D-121〜D-123の読み替え機構自体は変更不要（該当しない場合はno-opであり安全）。ただし「典型的なv1.0利用者は自動的にこの機構の恩恵を受ける」という説明は避け、「設定UI経由の保存では既定値が自動的にコメント化されて事実上解決するが、手編集・パッケージング・宣言的設定管理（本開発機のようなhome-manager的な仕組みなど）でINIを直接生成するケースの保険」と説明する。
**Warning signs:** なし（実害は無いが、UATや文書での説明が実態とズレる）。

### Pitfall 5: GTestで`StandardPaths`の環境依存動作を検証するときのプロセス分離
**What goes wrong:** 同一プロセス内で複数のテストケースが異なる`HOME`/`XDG_DATA_HOME`を期待して`StandardPaths::global()`を呼ぶと、最初の呼び出しでシングルトンが確定してしまい、2件目以降のテストが1件目の環境を見てしまう。
**Why it happens:** `StandardPaths::global()`は`std::unique_ptr<StandardPaths> global_`をプロセス内で1度だけ構築する静的シングルトン[VERIFIED: `standardpaths.cpp:98-122`]。
**How to avoid:** 本リポジトリの`gtest_discover_tests()`は各GTestケースを**個別のctestテスト**として登録し、それぞれが`sekka_test --gtest_filter=<Suite.Test>`という**独立プロセス**で実行される[VERIFIED: `fcitx5-sekka/build/test/sekka_test[1]_tests.cmake:1` の実測。例:
```
1:add_test([=[SekkaBasicTest.CreateAndFreeContext]=]  .../sekka_test [==[--gtest_filter=SekkaBasicTest.CreateAndFreeContext]==] --gtest_also_run_disabled_tests)
```
]。したがって各`TEST()`本体の先頭で`setenv("HOME", ..., 1)`等を呼んでから`StandardPaths`に触れれば、テストケース間の干渉は起きない。ただし同じテスト**関数内**で複数の環境条件を試したい場合はこの前提が崩れるため、条件ごとに別の`TEST()`に分ける。

## Code Examples

### `StandardPaths`の宣言（実際のAPI形状）
```cpp
// Source: /nix/store/gahwrayc7k5inrk1l65lf8914zym4kxj-fcitx5-5.1.16/include/Fcitx5/Utils/fcitx-utils/standardpaths.h:126-148
// （ローカルインストール済み fcitx5 5.1.16 のヘッダを直読。GitHub master と完全一致）
const std::filesystem::path &userDirectory(StandardPathsType type) const;

std::filesystem::path
locate(StandardPathsType type, const std::filesystem::path &path,
       StandardPathsModes modes = StandardPathsMode::Default) const;

std::vector<std::filesystem::path>
locateAll(StandardPathsType type, const std::filesystem::path &path,
          StandardPathsModes modes = StandardPathsMode::Default) const;
```

### 他アドオンでの`locate(PkgData, ...)`利用例（参考実装）
```cpp
// Source: https://github.com/fcitx/fcitx5-anthy/blob/master/src/engine.cpp:475-482 (CITED)
std::string AnthyEngine::fullFileName(const std::string &name) {
    if (name.empty()) {
        return {};
    }
    return fcitx::StandardPaths::global().locate(
        fcitx::StandardPathsType::PkgData,
        fcitx::stringutils::joinPath("anthy", name));
}
```
`"anthy"`の位置に相当するのが、Sekkaでは`"sekka/master-dict.db"`という1つの相対パスとして`locateAll()`に渡す形になる（PATH-01の仕様どおり）。

### `Configuration::save()`が既定値を扱う実際のロジック
```cpp
// Source: https://github.com/fcitx/fcitx5/blob/master/src/lib/fcitx-config/configuration.cpp:126-139 (VERIFIED — GitHub fcitx/fcitx5 master, 2026-09-26取得)
void Configuration::save(RawConfig &config) const {
    FCITX_D();
    for (const auto &path : d->optionsOrder_) {
        auto iter = d->options_.find(path);
        assert(iter != d->options_.end());
        if (iter->second->skipSave()) {
            continue;
        }
        auto subConfigPtr = config.get(path, true);
        iter->second->marshall(*subConfigPtr);
        subConfigPtr->setComment(iter->second->description());
        subConfigPtr->setImplicit(iter->second->isDefault());
    }
}
```
```cpp
// Source: https://github.com/fcitx/fcitx5/blob/master/src/lib/fcitx-config/iniparser.cpp:107-134 (VERIFIED)
// isImplicit() な項目は "# " を前置してコメート行として書く（省略されるわけではない）
if (config.isImplicit()) {
    values += "# ";
}
values += config.name();
values += "=";
values += stringutils::escapeForValue(config.value());
```
```cpp
// Source: https://github.com/fcitx/fcitx5/blob/master/src/lib/fcitx-config/iniparser.cpp:65-70 (VERIFIED)
// 読込側は '#' で始まる行を無条件でスキップする
std::string_view lineBuf = stringutils::trimView(line);
if (lineBuf.empty() || lineBuf.front() == '#') {
    continue;
}
```

### 既存のCR-01/D-64判定（変更せず候補列に対して繰り返す対象）
```cpp
// Source: fcitx5-sekka/src/sekka.h:42-47 (VERIFIED)
    SEKKA_DICT_OK = 0,
    SEKKA_DICT_ERROR_INVALID_ARG = 1,
    SEKKA_DICT_ERROR_NOT_FOUND = 2,
    SEKKA_DICT_ERROR_UNREADABLE = 3,
    SEKKA_DICT_ERROR_CORRUPT = 4,
    SEKKA_DICT_ERROR_OTHER = 5,
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|---------------|--------|
| `fcitx::StandardPath`（`fcitx-utils/standardpath.h`, deprecated） | `fcitx::StandardPaths`（`fcitx-utils/standardpaths.h`） | fcitx5 5.1.13で追加。ヘッダのコピーライトが2025年でCSSlayer名義であることから確認[VERIFIED: nix store ヘッダ直読] | BUILD-01により旧APIを使わない方針。両対応（`__has_include`分岐）はスコープ外（REQUIREMENTS.md § Out of Scope） |
| `dictionaryPath`既定値 = `/usr/share/fcitx5/sekka/master-dict.db`（固定パス） | `dictionaryPath`既定値 = `""`（探索に委ねる） | 本フェーズ | `/usr/share`を前提にしない配布が可能になる（PATH-02） |

**Deprecated/outdated:**
- `fcitx::StandardPath`: 新規コードでは使わない（BUILD-01）。既存の`fcitx5-sekka`は元々`StandardPath`系APIを使っていない（`fcitx::readAsIni`/`fcitx::safeSaveAsIni`は`StandardPathsType`引数を取る新API側の関数）ため、移行対象コードは実質「今回新設するパス解決部分」のみ。

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | GitHub `fcitx/fcitx5` masterブランチの`standardpaths.cpp`/`standardpaths_p_unix.cpp`/`configuration.cpp`/`iniparser.cpp`の実装が、ローカルにインストール済みの5.1.16バイナリの実装と一致する（ヘッダのAPI形状が完全一致すること、および`Home is not set`文字列が実バイナリに存在することで裏付けたが、.cppソース自体はバイナリから逆コンパイルして確認したわけではない） | Summary, Common Pitfalls, Code Examples | 5.1.16と現在のmasterの間で候補列構築ロジックの細部（重複除去の挙動、`isImplicit`のコメント記法）が変わっていた場合、実装時に想定と異なる挙動を見る可能性がある。ただし公開APIのシグネチャ自体はABI互換性の都合上大きく変わりにくい |
| A2 | fcitx5-configtool（またはD-Bus `Controller1.SetConfig`）が実際に「変更していない項目も含めて全項目を送る」動作をする、という部分は未検証（`Configuration::save()`自身は全項目を`marshall()`するが、SetConfig呼び出し元がどのRawConfigを送るかはconfigtool側の実装に依存する） | Assumptions Log起因のPitfall 4 | configtoolが変更した項目だけを送る実装だった場合、D-121の「明示値として残る」シナリオが更に狭まるが、D-121〜D-123の読み替え機構が不要になるわけではない（no-opとして安全） |
| A3 | NixOS環境で`fcitx5-sekka`が実際にどのようにパッケージ化・`XDG_DATA_DIRS`へ登録されるか（本フェーズはNixパッケージ自体を作らないため、実際のNixOS環境での動作は開発機のシミュレーション相当の確認に留まる） | Summary, PATH-02関連 | 実際のNixOSユーザー環境固有のラッパー（`fcitx5-with-addons`のsymlinkJoin等）次第で、`XDG_DATA_DIRS`に期待した通りfcitx5-sekkaのprefixが含まれるかは環境依存。ただしこれはアプリ側コードの正しさとは独立した配布側の懸念であり、REQUIREMENTS.mdのOut of Scope（Nixパッケージ作成）に該当 |

## Open Questions

CONTEXT.mdが明示的にresearchへ委ねた5項目への回答:

1. **`Configuration::save`/`safeSaveAsIni`は既定値と同じ値を書くか？**
   - 分かったこと: 書く。ただし`RawConfig::setImplicit(isDefault())`により「既定値と一致する項目」は`writeAsIni()`で`# Key=Value`という**コメント行**として書かれる[VERIFIED: `configuration.cpp:126-139`, `iniparser.cpp:107-134`（GitHub `fcitx/fcitx5` master, 直読）]。読込側の`readFromIni()`はコメント行（`#`始まり）を無条件でスキップする[VERIFIED: `iniparser.cpp:65-70`]。
   - 結論: 「一度でも保存した v1.0 利用者の `sekka.conf` にはこの文字列が明示値として残っている」という前提は、**設定UI経由の保存では成立しない**（DictionaryPathを一度も変更していなければ、保存後もコメント化され、読込時は新既定値に戻る）。成立するのは、`Configuration::save()`を経由しない経路（手編集・パッケージング同梱・宣言的設定管理によるINI直接生成）に限られる。D-121〜D-123の読み替え機構自体は該当しない場合はno-opなので変更不要。
   - 値が`""`で新既定値も`""`の場合: `isDefault()`が真になり、同様に`# UserDictionaryPath=`という空値のコメント行として書かれる（省略されるわけではない）[VERIFIED: `iniparser.cpp:130-133`の`config.value()`が空文字列でも`values += config.name(); values += "="; ...`の形でコメント行自体は生成される]。

2. **`XDG_DATA_HOME`未設定時、`userDirectory(PkgData)`は`$HOME/.local/share/fcitx5`に一致するか？`HOME`も未設定なら？**
   - 一致する。`StandardPaths::global()`のpackageNameは`"fcitx5"`固定であり[VERIFIED: `standardpaths.cpp:114-118`]、`pkgdataDirs_[0]`（=`userDirectory(PkgData)`）は`${XDG_DATA_HOME:-$HOME/.local/share}/fcitx5`として構築される[VERIFIED: `standardpaths_p_unix.cpp:144-156`]。したがって`XDG_DATA_HOME`未設定・`HOME=/home/foo`のとき`userDirectory(PkgData)`は`/home/foo/.local/share/fcitx5`となり、`.../sekka/user-dict.db`を付加すれば`sekka.cpp:494-501`のv1.0手組みパスと**文字列として完全一致**する。
   - `HOME`も未設定の場合: 空パスを返すのではなく、`StandardPaths::global()`のコンストラクタ内で`std::runtime_error("Home is not set")`が**投げられる**[VERIFIED: `standardpaths_p_unix.cpp:49-62`。ローカルの`libFcitx5Utils.so.5.1.16`に`strings`をかけ、`"Home is not set"`という文字列が実際に含まれることを確認]。v1.0は`std::getenv("HOME")==nullptr`のとき静かにユーザー辞書なしとして継続していたため、v1.1でも同じ挙動を維持するには`try/catch(const std::runtime_error&)`で囲む実装が必要（Common Pitfalls 1）。

3. **5.1.13+ `StandardPaths` APIの正確な形状**
   - `enum class StandardPathsType { Config, PkgConfig, Data, Cache, Runtime, Addon, PkgData };`[VERIFIED: `standardpaths.h:41-49`]
   - `locate(type, path, modes=Default) -> std::filesystem::path`（先頭一致1件、`std::filesystem::exists`のみ判定）[VERIFIED: `standardpaths.h:136-138`, `standardpaths.cpp:166-181`]
   - `locateAll(type, path, modes=Default) -> std::vector<std::filesystem::path>`（全一致、順序は`directories()`と同じ）[VERIFIED: `standardpaths.h:146-148`, `standardpaths.cpp:183-199`]
   - `userDirectory(type) -> const std::filesystem::path&`（`directories(type, User)`の先頭。存在確認はしない。空になるのはユーザーパス自体がスキップ設定のときのみで、通常は例外を投げるケースの方が問題になる）[VERIFIED: `standardpaths.h:126`, `standardpaths.cpp:149-157`]
   - `directories(type, modes=Default) -> std::span<const std::filesystem::path>`（順序は`[ユーザー(1件), システム各prefix..., 組み込み(fcitx5自身のpkgdatadir、重複なら省略)]`）[VERIFIED: `standardpaths.h:131-133`, `standardpaths_p.h:39-74`]
   - `locate`/`locateAll`はいずれも**存在しないファイルはスキップする**（`std::filesystem::exists`偽ならその候補を結果に含めない）[VERIFIED: `standardpaths.cpp:173-179,190-197`]。
   - fcitx5自身のビルド時インストール先が候補列に含まれるのは`PkgData`/`PkgConfig`等の"pkg"接頭辞タイプのみ（`"datadir"`のような無接頭辞タイプはビルド時パスを候補に含めない）[VERIFIED: `standardpaths_p_unix.cpp:80-97`の`starts_with("pkg")`分岐]。`PkgData`はこれに該当するため、`StandardPaths::global()`（`packageName="fcitx5"`）における`PkgData`の組み込みフォールバックは、**fcitx5本体のビルド時`pkgdatadir`**（ローカル実測: `/nix/store/gahwrayc7k5inrk1l65lf8914zym4kxj-fcitx5-5.1.16/share/fcitx5`[VERIFIED: `/nix/store/.../lib/cmake/Fcitx5Utils/Fcitx5UtilsConfig.cmake:50`]）である。このディレクトリには`sekka`サブディレクトリが存在しないため、fcitx5-sekka自身がインストールしたパスとは異なる。**PATH-02のNixOSシナリオが機能するのは`XDG_DATA_DIRS`にfcitx5-sekka自身のprefixが含まれることに依存し、fcitx5本体の組み込みパスには依存しない**（この点は実測で開発機自体が既にこの条件下にあることを確認した: `ls /nix/store/gahwrayc7k5inrk1l65lf8914zym4kxj-fcitx5-5.1.16/share/fcitx5/`には`sekka`が存在しない）。
   - `Option::isDefault()`は`defaultValue_ == value_`の単純比較[VERIFIED: `fcitx-config/option.h:358`（ローカルnix store 5.1.16ヘッダ直読）:
     ```
     358	    bool isDefault() const override { return defaultValue_ == value_; }
     ```
     ]。`ToolTipAnnotation`は`dumpDescription()`で`RawConfig`の`"Tooltip"`キーに文字列を書くだけの単純なアノテーション[VERIFIED: `fcitx-config/option.h:75-86`]。

4. **`find_package(Fcitx5Core 5.1.13 REQUIRED)`は単体で明確なエラーを出すか、ローカルのfcitx5バージョンは？**
   - 出す。`Fcitx5CoreConfigVersion.cmake`は`write_basic_package_version_file()`が生成する標準テンプレートで、`AnyNewerVersion`互換判定（`PACKAGE_VERSION < PACKAGE_FIND_VERSION`なら`PACKAGE_VERSION_COMPATIBLE=FALSE`）を実装している[VERIFIED: `/nix/store/gahwrayc7k5inrk1l65lf8914zym4kxj-fcitx5-5.1.16/lib/cmake/Fcitx5Core/Fcitx5CoreConfigVersion.cmake`全文読了]。既存の`fcitx5-sekka/CMakeLists.txt:8-13`が5.1.12指定で既にこの仕組みに依存していることをコメントで明言しており（Ubuntu 24.04の5.1.2に対して実際にconfigureが失敗した実績が記載されている）、5.1.13への変更は**全く同じ仕組みの再利用**である。
   - ローカル開発環境のfcitx5バージョン: **5.1.16**（`pkg-config --modversion Fcitx5Core`で実測、2026-09-26）。5.1.13以上を満たしており、本フェーズのためにローカル環境を更新する必要はない。

5. **NixOS相当・XDG_DATA_HOME優先を既存の隔離E2Eハーネスで再現する方法、および候補ウォークのGTest/ctestシーム**
   - 既存の`e2e/conftest.py`の`_write_sekka_conf()`は**常に**`DictionaryPath=<path>`/`UserDictionaryPath=<path>`を明示的な非空値として書く[VERIFIED: `e2e/conftest.py:228-235`]。つまり既存E2Eは全件PATH-04（明示指定）の経路のみを通っており、探索ロジック（PATH-01〜03, 06）は一切exerciseしていない。本フェーズの実装が明示指定パスの挙動（v1.0と同一）を変えなければ、既存ゲートは無改造で通る。
   - `isolated_env`フィクスチャは既に`XDG_DATA_DIRS = "{SEKKA_PREFIX}/share:{fcitx5_prefix}/share"`を設定している[VERIFIED: `e2e/conftest.py:663`]。Phase 7で「探索」を検証するE2Eを追加する場合、`_write_sekka_conf()`の呼び出し元（`fcitx5_launcher`の`_launch()`）を拡張し、`dict_path`/`user_dict_path`を明示せず空文字列を書く分岐を作れば、既存の`XDG_DATA_DIRS`構成のまま「`/usr/share`が無く辞書がSEKKA_PREFIXにだけある」というPATH-02相当のシナリオが素直に再現できる（本開発機自体が`/usr/share/fcitx5/sekka`を持たないため、追加のコンテナ化等は不要）。
   - 本フェーズ（Phase 6）で追加すべきGTest/ctestシーム: 候補ウォークのpure logic（Pattern 1で提案した`sekkadictpath.cpp`相当）に対する単体テスト。`fcitx5-sekka/test/CMakeLists.txt`は既に`Fcitx5::Core`をリンクしており[VERIFIED: `fcitx5-sekka/test/CMakeLists.txt:13-19`]、`gtest_discover_tests()`は各テストケースを個別プロセスとして実行する[VERIFIED: `fcitx5-sekka/build/test/sekka_test[1]_tests.cmake:1`実測]ため、`setenv("HOME", ...)`等を使ったテストも安全に追加できる。既存の`fcitx5-sekka/test/dict_error_test.cpp`のD-64判定パターンをそのまま「候補列の1件」に対する判定として再利用できる。

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| fcitx5 (Fcitx5Core/Fcitx5Utils/Fcitx5Config) | 全要件 | ✓ | 5.1.16（`pkg-config --modversion Fcitx5Core`実測） | — |
| CMake | BUILD-02 | ✓ | 既存devShellに含まれる（`flake.nix`） | — |
| GTest | Wave 0のGTest追加 | ✓ | 既存devShellに含まれる。`fcitx5-sekka/build/test/sekka_test`ビルド済み確認済み | — |
| dbus / Python (jeepney, pytest) | 既存E2Eゲート維持 | ✓ | 既存devShellに含まれる | — |

**Missing dependencies with no fallback:** なし
**Missing dependencies with fallback:** なし

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | GoogleTest（GTest）+ CTest（C++側）、pytest（E2E側） |
| Config file | `fcitx5-sekka/test/CMakeLists.txt`（GTest登録）、`.planning/config.json`の`workflow.test_command`（3層ゲート） |
| Quick run command | `ctest --test-dir fcitx5-sekka/build --output-on-failure -R <TestSuite>` |
| Full suite command | `(cd libsekka && cargo test) && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest)`（`.planning/config.json`の`workflow.test_command`そのまま） |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| PATH-01 | 候補列を優先順に走査し最初に使える候補を採用 | unit | `ctest --test-dir fcitx5-sekka/build -R DictPathSearch` | ❌ Wave 0（`sekkadictpath_test.cpp`新規） |
| PATH-02 | `/usr/share`が無い環境でも探索が成立（候補列構築自体はfcitx5コアの責務） | unit（構造レベル）＋ manual（実環境）。E2E化はTEST-01でPhase 7 | `ctest --test-dir fcitx5-sekka/build -R DictPathSearch`（候補列に組み込みfcitx5パスが含まれないケースをGTestで固定） | ❌ Wave 0 |
| PATH-03 | 書込可能候補を飛ばし読取専用候補を優先 | unit | `ctest --test-dir fcitx5-sekka/build -R DictPathSearch.SkipWritable` | ❌ Wave 0 |
| PATH-04 | 明示指定時は候補列を作らずそのパスのみ試す | unit（既存）＋ E2E（既存、無改造で通る想定） | `ctest --test-dir fcitx5-sekka/build -R SekkaDictErrorTest`（既存`dict_error_test.cpp`）＋既存`(cd e2e && pytest)` | ✅（`fcitx5-sekka/test/dict_error_test.cpp`, `e2e/test_config_dictionary_path.py`） |
| PATH-05 | 旧既定値との完全一致検出 | unit | `ctest --test-dir fcitx5-sekka/build -R LegacyDefault` | ❌ Wave 0 |
| PATH-06 | 見つからない場合の通知に探索場所を含む | unit（通知文の構造）＋ manual-only（実際の通知UI表示） | `ctest --test-dir fcitx5-sekka/build -R DictPathSearch.NotFound` | ❌ Wave 0 |
| PATH-07 | 再起動なしの切り替え | 既存E2Eで担保済み（変更なしで通る） | `(cd e2e && pytest test_config_dictionary_path.py)` | ✅ |
| USER-01/02 | `userDirectory(PkgData)`によるユーザー辞書既定パス、`HOME`のみ設定時にv1.0と一致 | unit | `ctest --test-dir fcitx5-sekka/build -R UserDictPath` | ❌ Wave 0 |
| USER-03 | 明示指定時はそのパス | unit（既存） | 既存`save_test.cpp`等で間接的に担保、必要なら追加 | 部分的に✅ |
| BUILD-01/02 | 新APIのみ使用・5.1.13未満でconfigureエラー | manual-only（configure失敗はCIのビルドログで確認する種類の検証であり、GTestの対象ではない） | `cmake -S fcitx5-sekka -B /tmp/build-check`を意図的に古いfcitx5環境で走らせる（本フェーズでは古いfcitx5環境が無いため、コメントとエラーメッセージのレビューで代替） | N/A |

### Sampling Rate
- **Per task commit:** `ctest --test-dir fcitx5-sekka/build --output-on-failure -R <該当スイート>`
- **Per wave merge:** `.planning/config.json`の`workflow.test_command`フル実行（`cargo test` + `ctest` + `pytest e2e`）
- **Phase gate:** フルスイートが緑であることを`/gsd-verify-work`前に確認

### Wave 0 Gaps
- [ ] `fcitx5-sekka/test/sekkadictpath_test.cpp`（新規） — PATH-01/02/03/05/06のロジックレベル検証
- [ ] `fcitx5-sekka/test/CMakeLists.txt`への新テストファイル追加
- [ ] ユーザー辞書パス構築（USER-01/02）の単体テスト — 既存ファイルへの追加、または新規`sekkauserdictpath_test.cpp`
- [ ] （既存を壊さないための確認のみ、新規ファイル不要）`e2e/test_config_dictionary_path.py`・`e2e/test_dict_error_e2e.py`・`e2e/test_dict_error_notification.py`が本フェーズ後も無改造で緑であることを確認する

## Security Domain

本プロジェクトはWebアプリではないため、ASVSのV2(認証)/V3(セッション)/V4(アクセス制御)は該当しない。関連するのはファイルパス検証と、既に確立済みのCR-01ガードの継続のみ。

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | デスクトップIME、認証機構を持たない |
| V3 Session Management | no | 同上 |
| V4 Access Control | no | 同上 |
| V5 Input Validation | yes | 設定UIから渡されるパス文字列（`DictionaryPath`/`UserDictionaryPath`）は既存のCR-01（`access(W_OK)`拒否）とD-64（存在しない/開けない/壊れているの3種別判定）で検証する。本フェーズはこの検証を候補列に対して繰り返すだけで、検証ロジック自体は変更しない |
| V6 Cryptography | no | 対象外 |
| V12 Files and Resources | yes | `StandardPaths::locateAll`が返す候補パスに対しても、既存のCR-01書込チェック（mmap中の書換によるSIGBUS防止）を必ず適用する。fcitx5コアのAPIはパーミッションを判定しないため、この検証はアプリ側（fcitx5-sekka）の責務であることを本リサーチで確認した |

### Known Threat Patterns for this stack

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| mmap中の辞書ファイルを書き換えられてSIGBUSでプロセス全体が落ちる | Denial of Service | CR-01: 候補が書込可能なら`access(W_OK)`で検出し読み込まずに拒否（既存実装を候補列全体に拡張するだけ） |
| `HOME`/`XDG_DATA_HOME`両方未設定のヘッドレス環境で`StandardPaths::global()`の未捕捉例外がプロセス全体を落とす | Denial of Service | `try/catch(const std::runtime_error&)`で`userDirectory(PkgData)`呼び出しを囲む（Common Pitfalls 1） |

## Sources

### Primary (HIGH confidence)
- `/nix/store/gahwrayc7k5inrk1l65lf8914zym4kxj-fcitx5-5.1.16/include/Fcitx5/Utils/fcitx-utils/standardpaths.h` — ローカルインストール済みfcitx5 5.1.16の実ヘッダ直読
- `/nix/store/gahwrayc7k5inrk1l65lf8914zym4kxj-fcitx5-5.1.16/include/Fcitx5/Config/fcitx-config/option.h` — `isDefault()`/`ToolTipAnnotation`の実装直読
- `/nix/store/gahwrayc7k5inrk1l65lf8914zym4kxj-fcitx5-5.1.16/lib/cmake/Fcitx5Utils/Fcitx5UtilsConfig.cmake` — `FCITX_INSTALL_PKGDATADIR`の実測値
- `/nix/store/gahwrayc7k5inrk1l65lf8914zym4kxj-fcitx5-5.1.16/lib/cmake/Fcitx5Core/Fcitx5CoreConfigVersion.cmake` — バージョンゲート機構の実物
- `libFcitx5Utils.so.5.1.16`への`strings`直接照合 — `"Home is not set"`文字列の実在確認
- https://github.com/fcitx/fcitx5/blob/master/src/lib/fcitx-utils/standardpaths.cpp — `locate`/`locateAll`/`userDirectory`/`global()`の実装
- https://github.com/fcitx/fcitx5/blob/master/src/lib/fcitx-utils/standardpaths_p.h — `directories()`のスライス構築
- https://github.com/fcitx/fcitx5/blob/master/src/lib/fcitx-utils/standardpaths_p_unix.cpp — 候補列構築ロジック(`defaultPaths()`)本体
- https://github.com/fcitx/fcitx5/blob/master/src/lib/fcitx-config/configuration.cpp — `Configuration::save()`/`load()`
- https://github.com/fcitx/fcitx5/blob/master/src/lib/fcitx-config/configuration.h — `load()`のデフォルト引数
- https://github.com/fcitx/fcitx5/blob/master/src/lib/fcitx-config/iniparser.cpp — `writeAsIni`/`readFromIni`/`safeSaveAsIni`
- `/home/yuta/Documents/sekka-fcitx5/fcitx5-sekka/src/sekka.cpp`, `sekka.h`, `sekkaconfig.h`, `CMakeLists.txt`, `test/CMakeLists.txt` — 本リポジトリの既存実装直読
- `/home/yuta/Documents/sekka-fcitx5/fcitx5-sekka/build/test/sekka_test[1]_tests.cmake` — 本リポジトリの実ビルド成果物
- `/home/yuta/Documents/sekka-fcitx5/e2e/conftest.py` — 既存E2Eハーネス直読

### Secondary (MEDIUM confidence)
- https://github.com/fcitx/fcitx5-anthy/blob/master/src/engine.cpp — `locate(PkgData, ...)`の参照実装（CITED、他アドオンの慣用パターン）

### Tertiary (LOW confidence)
- なし（本フェーズは全ての主要主張を直接のソース読解またはローカル実測で裏付けた）

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — 新規パッケージ導入なし。既存`Fcitx5Core`のバージョン要件変更のみで、機構はローカル実測済み
- Architecture: HIGH — `StandardPaths`のAPI形状・候補列構築ロジックをヘッダ・ソース・バイナリの3系統で相互確認済み
- Pitfalls: HIGH — `userDirectory(PkgData)`の例外、`Configuration::save`のコメントアウト挙動、GTestのプロセス分離はいずれも直接のソース読解・バイナリ照合・ビルド成果物確認で裏付けた

**Research date:** 2026-09-26
**Valid until:** 30日（fcitx5本体APIは安定版であり急速には変化しないが、本フェーズはfcitx5のマイナーバージョン挙動に強く依存するため、実装着手が大きく遅れる場合は再確認を推奨）
