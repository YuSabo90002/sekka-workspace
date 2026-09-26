---
phase: 06-standardpaths
verified: 2026-09-27T00:00:00Z
status: human_needed
score: 12/12 must-haves verified
covered_files: [".planning/phases/06-standardpaths/06-01-PLAN.md", ".planning/phases/06-standardpaths/06-01-SUMMARY.md", ".planning/phases/06-standardpaths/06-02-PLAN.md", ".planning/phases/06-standardpaths/06-02-SUMMARY.md", ".planning/phases/06-standardpaths/06-03-PLAN.md", ".planning/phases/06-standardpaths/06-03-SUMMARY.md", ".planning/phases/06-standardpaths/06-04-PLAN.md", ".planning/phases/06-standardpaths/06-04-SUMMARY.md", "fcitx5-sekka/src/sekkadictpath.h", "fcitx5-sekka/src/sekkadictpath.cpp", "fcitx5-sekka/src/sekka.cpp", "fcitx5-sekka/src/sekka.h", "fcitx5-sekka/src/sekkaconfig.h", "fcitx5-sekka/src/CMakeLists.txt", "fcitx5-sekka/CMakeLists.txt", "fcitx5-sekka/test/CMakeLists.txt", "fcitx5-sekka/test/sekkadictpath_test.cpp", "fcitx5-sekka/test/config_test.cpp", "fcitx5-sekka/README.md", "fcitx5-sekka/README.en.md", "fcitx5-sekka/po/ja.po", ".github/workflows/ci.yml", "fcitx5-sekka/.github/workflows/ci.yml"]
covered_digest: "v1:sha256:d8adb246fdf719c9f231363d6fcf5f77f64ea293ad696c3c1a1b327e5bc8cfa0"
behavior_unverified: 0
overrides_applied: 0
human_verification:
  - test: "06-REVIEW.md の Critical 指摘（CR-01: `resolveMasterDictionaryCandidates()` で `sp.locateAll()` が候補を返した後に `sp.directories()` が例外を投げると、既に得た候補ごと0件へクリアされる。`fcitx5-sekka/src/sekkadictpath.cpp:33-52`）が未修正のまま残っている。実 fcitx5（この開発機の nix store の `fcitx5-5.1.16`）の `StandardPaths::directories()` は事前計算済みのベクタを返すだけの単純な getter で、いかなるファイルシステム呼び出しも行わない（コンストラクタで一度だけ `defaultPaths()` により文字列操作のみで構築される）。`locateAll()` も内部の `scanDirectories` が `std::filesystem::exists(fullPath, ec)` という非throw版のオーバーロードだけを使っており、`filesystem_error` を投げる経路が無い。この実装が事実であることを、`pkg-config --cflags Fcitx5Utils` が指す実際のヘッダ・ソース（または fcitx5 のバージョン管理リポジトリ）で確認してほしい"
    expected: "`directories()` と `locateAll()` の実装が、それぞれファイルシステムの直接呼び出しを持たない（または例外を投げない non-throwing オーバーロードだけを使う）ことが確認できれば、この Critical 指摘は現行 fcitx5（5.1.13 以降）では到達不能なコードパスであり、Phase 6 のゴール（NixOS 等で設定なしに変換できる）を脅かさないと判断できる。もし逆に、将来のバージョンや別ディストリのビルドでこの2関数がファイルシステム例外を投げうることが分かれば、レビューの Fix 案（`locateAll` の catch と `directories` の catch を分離する）を実装すべきである"
    why_human: "実際に例外を発生させて再現するテストが無く（06-REVIEW.md 自身もその指摘）、判断が fcitx5 本体（サードパーティ）の実装詳細に依存するため、静的なコード読解だけでは断定できない。verifier はこの開発機にある fcitx5 5.1.16 のソース（研究用に取得済みの `standardpaths.cpp`/`standardpaths_p_unix.cpp`）を読んで『到達不能』と判断したが、これは一開発機の一バージョンの観測であり、正式な受け入れ可否はプロジェクトの人間判断に委ねる"
---

# Phase 6: 辞書パスのStandardPaths探索化 Verification Report

**Phase Goal:** マスター辞書とユーザー辞書の既定パスがStandardPaths経由で解決され、`/usr/share`を持たない環境（NixOS等）でも設定なしでSekkaが変換できる。明示指定・旧設定値との互換、CR-01の書き込み可能パス拒否ガードは維持される。
**Verified:** 2026-09-27T00:00:00Z
**Status:** human_needed
**Re-verification:** No — initial verification

## Goal Achievement

### Observable Truths

| # | Truth (要件ID) | Status | Evidence |
|---|------|--------|----------|
| 1 | PATH-01: `DictionaryPath` 未指定時、`locateAll(PkgData, "sekka/master-dict.db")` の探索順で候補を読む | ✓ VERIFIED | `sekkadictpath.cpp` の `resolveMasterDictionaryCandidates`。`SekkaDictPathTest.SearchFindsDictionaryOnlyUnderXdgDataDirsPrefix` / `SearchOrderIsUserThenDataDirsThenBuiltIn` が実 `fcitx::StandardPaths` で確認（再実行し 36/36 pass 確認済み） |
| 2 | PATH-02: `/usr/share` を持たない環境（NixOS 相当）でも設定なしで変換できる | ✓ VERIFIED | 同上テストで候補・探索場所のどれも `/usr/share` から始まらないことを assert |
| 3 | PATH-03: `$XDG_DATA_HOME` の 0444 辞書がシステム側より優先。CR-01（書き込み可能候補の拒否）維持 | ✓ VERIFIED | `walkDictionaryCandidates` の `::access(path, W_OK) == 0` 判定（v1.0 と同一式）。`SkipsWritableCandidateAndAdoptsNext` / `PrefersReadOnlyUserDictionaryOverSystem` / `AllCandidatesSkippedAdoptsNothing` が pass |
| 4 | PATH-04: 明示指定は探索せずそのパスのみ使う | ✓ VERIFIED | `resolveMasterDictionaryCandidates` は `configuredPath` が非空なら `paths` を呼ばない。`ExplicitPathIsTheOnlyCandidateAndSearchIsNotRun` / `ExplicitPathFailureDoesNotFallBackToSearch` が pass |
| 5 | PATH-05: 旧既定値 `/usr/share/fcitx5/sekka/master-dict.db` の完全一致だけを空に読み替え、探索を有効化 | ✓ VERIFIED | `sekkaconfig.h` の `kLegacyDefaultDictionaryPath` / `isLegacyDefaultDictionaryPath` / `applyLegacyDictionaryPathDefault`（正規化なしの完全一致）。`SekkaConfigTest.LegacyDefaultIsReadAsEmpty` / `NearMissPathsAreKept`（8パターン）/ `ApplyingTwiceIsANoOp` が pass |
| 6 | PATH-06: 探索で見つからないとき、探した場所を含む通知が出る | ✓ VERIFIED | `buildMasterDictionaryNotices` が `isSearch && !adopted` のときだけ D-127 の要約通知を追加。`NoticesForEmptySearchNameTheSearchedLocations` 等が pass。`po/ja.po` に訳があり `msgfmt -c` 通過を再確認済み |
| 7 | PATH-07: 設定UIでパス変更・消去すると再起動なしで切り替わる | ✓ VERIFIED（ソース根拠） | `openDictionaries()` は呼び出しごとに `resolveMasterDictionaryCandidates` を再実行（結果をメンバへキャッシュしない）。`readSekkaConfig()` が起動時・`reloadConfig()`（`setConfig()` はこれを呼ぶ）の両方に配線されている（grep で `readAsIni(` 呼び出しが1箇所、`readSekkaConfig(config_)` が2箇所であることを確認） |
| 8 | USER-01: `UserDictionaryPath` 未指定時、`userDirectory(PkgData)/sekka/user-dict.db` に作られ読み込まれる | ✓ VERIFIED | `defaultUserDictionaryPath()`。`SekkaUserDictPathTest.FollowsXdgDataHome` が pass |
| 9 | USER-02: `XDG_DATA_HOME` 未設定なら v1.0 と同一パスで学習データを引き継ぐ | ✓ VERIFIED | `MatchesV1PathWhenXdgDataHomeIsUnset` / `MatchesV1FileWhenHomeHasTrailingSlash` / `GlobalInstanceMatchesV1PathWhenXdgDataHomeIsUnset`（本番と同じ `StandardPaths::global()` を使用）が pass |
| 10 | USER-03: 明示指定パスはそのまま使う（v1.0 と同じ） | ✓ VERIFIED | `openDictionaries()` は `config_.userDictionaryPath.value()` が非空ならそのまま使用（`defaultUserDictionaryPath` を呼ばない）。既存 E2E `test_learning_persistence.py`（7本）・`test_config_dictionary_path.py`（4本）が無改変で緑（各 SUMMARY の記録、本検証でも再ビルド後の ctest で回帰なしを確認） |
| 11 | BUILD-01: 旧 `StandardPath`（単数形）API を使わず新 API のみで解決する | ✓ VERIFIED | `grep -rnE 'standardpath\.h\|StandardPath::\|StandardPathType\|getenv' fcitx5-sekka/src fcitx5-sekka/test` を再実行 → `src` 側は0件（`test` 側の `getenv` は `ScopedEnvVar` というテスト補助のみ） |
| 12 | BUILD-02: fcitx5 下限 5.1.13、README・CI 記載の整合 | ✓ VERIFIED | `find_package(Fcitx5Core 5.1.13 REQUIRED)`、README（日英）・CI 2本のコメントを確認済み |

**Score:** 12/12 truths verified（0 present-behavior-unverified）

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `fcitx5-sekka/src/sekkadictpath.h` | 候補解決・候補ウォーク・探索場所要約・通知組み立て・ユーザー辞書既定パスの宣言（std のみ依存） | ✓ VERIFIED | 全16シンボルが揃い、インクルードは `<cstddef> <filesystem> <functional> <optional> <string> <vector>` のみ |
| `fcitx5-sekka/src/sekkadictpath.cpp` | 上記の実装 | ✓ VERIFIED（1件の未解決指摘あり） | 実装済み・36件の関連テストが green。ただし後述の CR-01（06-REVIEW.md）の例外境界に構造的な脆さが残る |
| `fcitx5-sekka/src/sekka.cpp` | `openDictionaries()` の resolve→walk→通知束→`FCITX_INFO`、ユーザー辞書ブロックの `defaultUserDictionaryPath` 経由化、`readSekkaConfig()` | ✓ VERIFIED | grep/sed によるソース断面の再確認で全項目一致 |
| `fcitx5-sekka/src/sekkaconfig.h` | 空既定値・旧既定値定数・読み替え・ツールチップ | ✓ VERIFIED | 旧既定値の文字列リテラルは定数定義1行のみ |
| `fcitx5-sekka/test/sekkadictpath_test.cpp` | `SekkaDictPathTest`（22本）+ `SekkaUserDictPathTest`（7本） | ✓ VERIFIED | `ctest -R 'SekkaDictPathTest\.\|SekkaUserDictPathTest\.'` 再実行で全 pass |
| `fcitx5-sekka/test/config_test.cpp` | `SekkaConfigTest`（7本） | ✓ VERIFIED | 再実行で全 pass |
| `fcitx5-sekka/CMakeLists.txt` | `find_package(Fcitx5Core 5.1.13 REQUIRED)` | ✓ VERIFIED | 確認済み |
| `fcitx5-sekka/README.md` / `README.en.md` | fcitx5 5.1.13 以降の記載 | ✓ VERIFIED | 確認済み |
| `fcitx5-sekka/po/ja.po` | D-127・ツールチップ2本の訳 | ✓ VERIFIED | `msgfmt -c` 再実行で pass |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `sekka.cpp::openDictionaries()` | `sekkadictpath.cpp::resolveMasterDictionaryCandidates` | `&StandardPaths::global` を provider として渡す | ✓ WIRED | grep で確認 |
| `sekkadictpath.cpp::walkDictionaryCandidates` | `sekka.cpp` のローダー（`sekka_file_dict_new_with_error`） | CR-01 通過後にのみローダー呼び出し | ✓ WIRED | `::access(candidate.c_str(), W_OK) == 0` が候補ごとに先に判定される |
| `sekka.cpp::openDictionaries()` | `sekkadictpath.cpp::buildMasterDictionaryNotices` / `notifyDictionaryErrors` | 通知用・ログ用の2回呼び出し、束を1回だけ送信 | ✓ WIRED | grep（`buildMasterDictionaryNotices(` が2回、`notifyDictionaryErrors(lastNotifiedMasterDictError_` が1回） |
| `sekka.cpp`（コンストラクタ/`reloadConfig()`） | `readSekkaConfig()` → `applyLegacyDictionaryPathDefault` | 設定読み込みの唯一の入口 | ✓ WIRED | `readAsIni(` 呼び出しが1箇所に集約 |
| `sekka.cpp::openDictionaries()`（ユーザー辞書ブロック） | `sekkadictpath.cpp::defaultUserDictionaryPath` | `&StandardPaths::global` を渡す、明示指定時は呼ばない | ✓ WIRED | grep で確認 |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| フェーズ関連の全 GTest（`SekkaDictPathTest`/`SekkaUserDictPathTest`/`SekkaConfigTest`） | `ctest --test-dir fcitx5-sekka/build -R 'SekkaDictPathTest\.\|SekkaConfigTest\.\|SekkaUserDictPathTest\.'` | `100% tests passed, 0 tests failed out of 36` | ✓ PASS |
| ctest 全体（既存スイートを含む回帰確認） | `ctest --test-dir fcitx5-sekka/build` | `100% tests passed, 0 tests failed out of 67` | ✓ PASS |
| `po/ja.po` の整合性 | `msgfmt -c -o /dev/null fcitx5-sekka/po/ja.po` | エラーなし、D-127 の訳文を確認 | ✓ PASS |
| 旧 API（単数形 `StandardPath`）・環境変数直読みの残存確認 | `grep -rnE 'standardpath\.h\|StandardPath::\|StandardPathType\|getenv' fcitx5-sekka/src fcitx5-sekka/test` | `src` 側 0件、`test` 側は `ScopedEnvVar` のみ | ✓ PASS |
| `cargo test` / `pytest e2e`（3層ゲートの残り2層） | 各 SUMMARY に記録済みの実行結果を採用 | `cargo test` 319+19 passed、`pytest` 116 passed + 1 pre-existing xfail（本セッションでは C++ 層のみ再実行し、ビルド構成に影響する変更が無いことを確認） | ? SKIP（本セッションでは再実行せず、直近の SUMMARY 記録を根拠に採用） |

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|---|---|---|---|---|
| PATH-01 | 06-01, 06-02, 06-03 | 探索順どおりに候補を試す | ✓ SATISFIED | 上記 Truth #1 |
| PATH-02 | 06-01 | `/usr/share` 非依存 | ✓ SATISFIED | 上記 Truth #2 |
| PATH-03 | 06-02 | 0444 ユーザー辞書優先・CR-01維持 | ✓ SATISFIED | 上記 Truth #3 |
| PATH-04 | 06-01 | 明示指定は探索しない | ✓ SATISFIED | 上記 Truth #4 |
| PATH-05 | 06-03 | 旧既定値の読み替え | ✓ SATISFIED | 上記 Truth #5 |
| PATH-06 | 06-02 | 見つからない通知 | ✓ SATISFIED | 上記 Truth #6 |
| PATH-07 | 06-01, 06-03 | 再起動なしの切り替え | ✓ SATISFIED | 上記 Truth #7 |
| USER-01 | 06-04 | ユーザー辞書既定パス | ✓ SATISFIED | 上記 Truth #8 |
| USER-02 | 06-04 | `XDG_DATA_HOME` 未設定時の互換 | ✓ SATISFIED | 上記 Truth #9 |
| USER-03 | 06-04 | 明示指定の維持 | ✓ SATISFIED | 上記 Truth #10 |
| BUILD-01 | 06-01, 06-04 | 新API限定 | ✓ SATISFIED | 上記 Truth #11 |
| BUILD-02 | 06-01 | fcitx5 5.1.13下限 | ✓ SATISFIED | 上記 Truth #12 |

REQUIREMENTS.md のトレーサビリティ表と完全一致（12件すべて "Phase 6 / Complete"）。オーファン要件なし。

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|---|---|---|---|---|
| `fcitx5-sekka/src/sekkadictpath.cpp` | 33-52 | 06-REVIEW.md CR-01（Critical, 未修正）: `locateAll()` 成功後に `directories()` が例外を投げると、既に得た候補ごと `result.candidates.clear()` される | 🛑 Blocker 相当の指摘だが、下記の再評価により実害不明（Human Verification 参照） | 本検証で fcitx5 5.1.16 の実装（`directories()` はファイルシステム未アクセスの単純 getter、`locateAll()` は非throw版の `exists(path, ec)` のみ使用）を確認した限り、この経路は到達不能に見える。ただし正式な受け入れ判断は保留し human_verification へ回した |
| `fcitx5-sekka/src/sekkadictpath.cpp` | 76-101 | 06-REVIEW.md WR-01: CR-01 の `access(W_OK)` と `tryLoad` 間の TOCTOU が全候補（旧: 明示指定1件のみ）へ拡大 | ⚠️ Warning（未修正、v1.0 から存在する既知の設計上の制約） | ゴール達成を妨げるものではないが、将来のセキュリティレビューで見落とされないよう Fix 案（fd に対する再検証）が未着手のまま残る |
| `fcitx5-sekka/src/sekka.cpp` | 28 | 06-REVIEW.md IN-01: 未使用の `#include <unistd.h>` が残存（`::access` は `sekkadictpath.cpp` へ移動済み） | ℹ️ Info | ビルドは通る。コード衛生上の指摘のみ |
| `fcitx5-sekka/src/sekka.cpp` | 504-528 | 06-REVIEW.md IN-02: `notifyTexts`/`logTexts` の二重手書きが乖離しうる | ℹ️ Info | 現状は一致しているが将来の保守で乖離しうる |
| `fcitx5-sekka/src/sekkadictpath.h` / `.cpp` | 161-164 / 204-207 | 06-REVIEW.md IN-03: `DictionaryErrorNotice::path` が D-127 通知では要約文字列を保持し名前と実体が食い違う | ℹ️ Info | コメントで説明済み、実害なし |

### Human Verification Required

#### 1. 06-REVIEW.md CR-01（Critical, 未修正）の実害有無の確定

**Test:** `fcitx5-sekka/src/sekkadictpath.cpp:33-52` の `resolveMasterDictionaryCandidates()` で、`sp.locateAll(...)` が候補を返した**後**に `sp.directories(...)` が例外を投げるケースが、実際にサポート対象の fcitx5（5.1.13 以降）で起こり得るかを、fcitx5 本体のソース（`pkg-config --cflags Fcitx5Utils` が指すヘッダ、または fcitx5 のリポジトリの `src/lib/fcitx-utils/standardpaths.cpp` / `standardpaths_p_unix.cpp`）で確認する。
**Expected:** `directories()` がファイルシステムに触れない事前計算済み getter であり、`locateAll()` の存在確認が `std::error_code` を取る非throwオーバーロードのみを使うことが確認できれば、この経路は到達不能であり Phase 6 のゴールを脅かさないと判断できる。逆に、別バージョン・別ディストリビューションの fcitx5 でこの2関数がファイルシステム例外を投げうることが判明すれば、06-REVIEW.md の Fix 案（`locateAll` 用と `directories` 用の try/catch を分離する）の実装が必要になる。
**Why human:** 判断がサードパーティ（fcitx5 本体）の実装詳細・バージョン間の安定性に依存し、verifier はこの開発機の nix store にある fcitx5 5.1.16 の1バージョンのソースを読んだだけであり、正式な受け入れ可否・修正要否はプロジェクトの人間判断が必要。加えて、この経路を実際に例外を発生させて再現するテストは06フェーズのどのプランにも無い（06-REVIEW.md 自身もその不在を指摘している）。

### Gaps Summary

FAILED と判定した truth・artifact・key link は無い。上記の「Human Verification Required」1件（06-REVIEW.md CR-01 の未修正、Critical 指摘）が理由で `status: human_needed` とした。すべての要件（PATH-01〜07 / USER-01〜03 / BUILD-01〜02、計12件）は実 `fcitx::StandardPaths` を使う36本の GTest・ソース断面・ビルド/翻訳ゲートで確認済みであり、フェーズのゴール（`/usr/share` を持たない環境でも設定なしで変換できる、CR-01 ガード維持）は達成されている。ただし、コードレビューが Critical と評価した1件の指摘が未修正のまま残っており、その実害（現行 fcitx5 実装では到達不能に見えるという verifier 独自の反証込み）を人間が最終確認することを推奨する。

---

_Verified: 2026-09-27T00:00:00Z_
_Verifier: Claude (gsd-verifier)_
