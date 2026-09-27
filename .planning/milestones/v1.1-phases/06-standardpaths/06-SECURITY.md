---
phase: "6"
slug: "standardpaths"
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 1
created: "2026-09-27"
---

# Phase 6 — Security

> Per-phase security contract: threat register, accepted risks, and audit trail.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| 環境変数（`HOME` / `XDG_DATA_HOME` / `XDG_DATA_DIRS` / `FCITX_DATA_*`）→ `fcitx::StandardPaths` → 候補列・ユーザー辞書の場所 | セッションの持ち主が制御する値が、どの辞書を読み、学習データをどこへ置くかを決める。相対パス・未設定・読み取り専用がありうる | 環境変数（パス） |
| 候補のファイル → libsekka の mmap | 書き込み可能なファイルを mmap すると、書き換えで fcitx5 プロセスごと SIGBUS で落ちる（`catch_unwind` では捕まらない） | マスター辞書ファイル |
| `fcitx::StandardPaths` / `std::filesystem`（fcitx5 本体・標準ライブラリ）→ アドオン | `Home is not set` / `filesystem_error` がアドオン境界を越えるとプロセスが落ちうる | 例外 |
| `sekka.conf` → `SekkaConfig`、`SekkaConfig` → `sekka.conf`（保存） | 旧既定値の読み替えの範囲と、読み替えを書き戻さないこと | 利用者の設定 |
| 通知本文・ログ → デスクトップの通知表示・通知履歴・journal | スクリーンショット・通知履歴・画面共有に残る。再読み込みのたびに件数が増えうる | 辞書のパス・探索場所・失敗理由 |
| ビルド環境の fcitx5 → configure | 下限未満の fcitx5 を configure で明確に止める | 版数 |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-06-01 | Denial of Service | `walkDictionaryCandidates` — 書き込み可能な候補の mmap による SIGBUS | high | mitigate | `fcitx5-sekka/src/sekkadictpath.cpp:99` 候補ごとに `::access(candidate, W_OK) == 0` なら `WritableRefused` として次へ（CR-01 を候補列全体へ）。`SkipsWritableCandidateAndAdoptsNext` が ctest Passed | closed |
| T-06-02 | Denial of Service | `resolveMasterDictionaryCandidates` / `defaultUserDictionaryPath` — `StandardPaths` の例外がアドオン外へ漏れる | high | mitigate | `sekkadictpath.cpp:37`（locate）・`:53`（列挙）・`:162`（userDirectory）の3つの `catch (const std::exception &)`。`ProviderExceptionYieldsNoCandidates` / `LocateFailureSkipsSearchLocationListing` / `HomeAndXdgDataHomeUnsetYieldsEmptyWithoutThrowing` / `ProviderExceptionYieldsEmpty` が ctest Passed | closed |
| T-06-03 | Tampering | 明示指定の失敗時に探索辞書へ黙って切り替わる | medium | mitigate | `sekkadictpath.cpp:25-30` 明示指定は候補1件・`isSearch = false` で provider を呼ばずに return（D-126）。`ExplicitPathIsTheOnlyCandidateAndSearchIsNotRun` が ctest Passed | closed |
| T-06-04 | Spoofing | `XDG_DATA_HOME` / `XDG_DATA_DIRS` 操作で別の辞書を先に読ませる | low | accept | Accepted Risks Log AR-06-01 | closed |
| T-06-05 | Information Disclosure | ログ・通知本文にユーザーの入力履歴が混じる | medium | mitigate | `buildMasterDictionaryNotices`（`sekkadictpath.h:218`）の入力は候補解決結果・walk 結果・固定文言・件数だけ。追加ログ（`sekkadictpath.cpp:44,64`、`sekka.cpp:50,535,538`）はパス・固定文言・`e.what()` のみ。E2E `test_通知の文面にユーザーが打った読みや語が含まれない`（`e2e/test_dict_error_notification.py:298`）が存在 | closed |
| T-06-06 | Denial of Service | 長い `XDG_DATA_DIRS` や繰り返しの再読み込みで通知が溢れる | medium | mitigate | `sekkadictpath.h:158` `kMaxShownSearchLocations = 3`、`sekka.cpp:428-449` `notifyDictionaryErrors` が束のキーを直前と比較し同一なら送らない | closed |
| T-06-07 | Repudiation | 束化で明示指定の重複抑止が v1.0 から変わる | low | mitigate | `DedupKeyOfOneNoticeMatchesV1Key` / `NoticesForExplicitFailureHaveNoSummary` が ctest Passed。1件の通知は `notifyDictionaryError` → 1要素の束へ委譲（`sekka.cpp:457`） | closed |
| T-06-08 | Tampering | `isLegacyDefaultDictionaryPath` の判定が広すぎて明示パスを探索扱いにする | medium | mitigate | `fcitx5-sekka/src/sekkaconfig.h:68-70` `path == kLegacyDefaultDictionaryPath` の完全一致のみ。`NearMissPathsAreKept`（`test/config_test.cpp`）が ctest Passed | closed |
| T-06-09 | Tampering | 読み替えを `sekka.conf` へ書き戻す | medium | mitigate | `safeSaveAsIni` は `sekka.cpp:331`（`setConfig()` 内）の1箇所のみ。`readSekkaConfig`（`sekka.cpp:47`）はメモリ上の書き換えだけ（D-122） | closed |
| T-06-10 | Denial of Service | 読み替えの入口が片方だけで旧既定値を読みに行く | medium | mitigate | `readAsIni(` は `sekka.cpp:48` の1箇所、`readSekkaConfig(config_)` はコンストラクタ（`:254`）と `reloadConfig()`（`:316`）の2箇所 | closed |
| T-06-11 | Tampering | 相対の `XDG_DATA_HOME` でカレントディレクトリ相対に学習データが作られる | medium | mitigate | `sekkadictpath.cpp:173` `dir.empty() \|\| !dir.is_absolute()` なら空を返す。`RelativeXdgDataHomeYieldsEmpty` が ctest Passed | closed |
| T-06-12 | Denial of Service | 読み取り専用 `XDG_DATA_HOME` で `create_directories` が例外を投げる | medium | mitigate | `sekka.cpp:573-578` `std::error_code` を取る非例外版、失敗は `FCITX_WARN` と既存のユーザー辞書失敗通知へ | closed |
| T-06-13 | Information Disclosure | ログにユーザー辞書の中身や入力が出る | low | mitigate | 追加ログ `sekkadictpath.cpp:168,178`、`sekka.cpp:576` は場所と理由（`e.what()` / `ec.message()`）のみ | closed |
| T-06-14 | Tampering | 旧パスの学習データを移動・削除して失う | medium | mitigate | `src/` に `std::filesystem::rename` / `copy` / `remove` の呼び出しが無い（grep 0件） | closed |
| T-06-15 | Denial of Service | 探索場所の列挙失敗で見つかった候補まで捨てる（G-06-1） | medium | mitigate | 例外境界を locate（`sekkadictpath.cpp:34-48`）と列挙（`:49-66`）に分離、列挙失敗は `searched.clear()` のみ。`SearchLocationListingFailureKeepsLocatedCandidates` が ctest Passed（RED 記録 `red-evidence/06-05-task1-ctest-raw.txt`） | closed |
| T-06-16 | Tampering | 部分失敗で残った候補が CR-01 を迂回して mmap される | medium | mitigate | 06-05 の `sekkadictpath.cpp` への変更（`d18804b` / `1c8f6ae`）の hunk は `resolveMasterDictionaryCandidates` 内のみで `walkDictionaryCandidates`（`:88`）は不変。`SearchLocationListingFailureStillRefusesWritableAndNotifies` が ctest Passed | closed |
| T-06-17 | Information Disclosure | 追加の `FCITX_WARN` に入力や辞書の中身が載る | low | mitigate | `sekkadictpath.cpp:44,64` は固定文言＋`e.what()` のみ | closed |
| T-06-SC | Tampering | npm/pip/cargo installs | low | accept | Accepted Risks Log AR-06-02 | closed |

*Status: open · closed · open — below high threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above workflow.security_block_on count toward threats_open*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

T-06-05 は 06-01 で low、06-02 で medium と記載されていたため高い方を採った。

---

## Accepted Risks Log

| Risk ID | Threat Ref | Rationale | Accepted By | Date |
|---------|------------|-----------|-------------|------|
| AR-06-01 | T-06-04 | 環境変数はセッションの持ち主が制御する値で、書き換えられる攻撃者は既にセッションを握っている。辞書が影響するのは変換候補だけでコード実行に至らない。ユーザー側の優先は PATH-03 の要件そのもの。書き込み可能ファイルは T-06-01 で拒否済み | 06-01-PLAN threat model | 2026-09-27 |
| AR-06-02 | T-06-SC | 新規パッケージの導入なし（06-RESEARCH.md `## Package Legitimacy Audit`: `[SLOP]` 0件・`[SUS]` 0件）。既存 `Fcitx5Core` の下限を上げただけ（`fcitx5-sekka/CMakeLists.txt:17` `find_package(Fcitx5Core 5.1.13 REQUIRED)`） | 06-01〜06-05-PLAN threat model | 2026-09-27 |

*Accepted risks do not resurface in future audit runs.*

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-09-27 | 18 | 18 | 0 | /gsd-secure-phase 6（L1 grep 照合 + `ctest --test-dir build` 70/70 Passed、auditor は ASVS L1 短絡規則によりスキップ） |

## Security Audit 2026-09-27
| Metric | Count |
|--------|-------|
| Threats found | 18 |
| Closed | 18 |
| Open | 0 |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-09-27
