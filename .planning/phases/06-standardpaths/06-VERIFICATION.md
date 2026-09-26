---
phase: 06-standardpaths
verified: 2026-09-27T00:00:00Z
status: passed
score: 12/12 must-haves verified
covered_files: [".planning/phases/06-standardpaths/06-01-PLAN.md", ".planning/phases/06-standardpaths/06-01-SUMMARY.md", ".planning/phases/06-standardpaths/06-02-PLAN.md", ".planning/phases/06-standardpaths/06-02-SUMMARY.md", ".planning/phases/06-standardpaths/06-03-PLAN.md", ".planning/phases/06-standardpaths/06-03-SUMMARY.md", ".planning/phases/06-standardpaths/06-04-PLAN.md", ".planning/phases/06-standardpaths/06-04-SUMMARY.md", ".planning/phases/06-standardpaths/06-05-PLAN.md", ".planning/phases/06-standardpaths/06-05-SUMMARY.md", ".planning/phases/06-standardpaths/06-UAT.md", ".planning/phases/06-standardpaths/06-REVIEW.md", "fcitx5-sekka/src/sekkadictpath.h", "fcitx5-sekka/src/sekkadictpath.cpp", "fcitx5-sekka/src/sekka.cpp", "fcitx5-sekka/src/sekka.h", "fcitx5-sekka/src/sekkaconfig.h", "fcitx5-sekka/src/CMakeLists.txt", "fcitx5-sekka/CMakeLists.txt", "fcitx5-sekka/test/CMakeLists.txt", "fcitx5-sekka/test/sekkadictpath_test.cpp", "fcitx5-sekka/test/config_test.cpp", "fcitx5-sekka/README.md", "fcitx5-sekka/README.en.md", "fcitx5-sekka/po/ja.po", ".github/workflows/ci.yml", "fcitx5-sekka/.github/workflows/ci.yml", ".planning/phases/06-standardpaths/red-evidence/06-05-task1-red-1.json", ".planning/phases/06-standardpaths/red-evidence/06-05-task1-ctest-raw.txt"]
covered_digest: "v1:sha256:f279727095f226ebf9cd2bf8eea949623de17c71735c449fae84a53ed6326d28"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: human_needed
  previous_score: 12/12
  gaps_closed:
    - "06-REVIEW.md CR-01（Critical, 未修正のまま human_needed に回っていた指摘）: resolveMasterDictionaryCandidates() の locate 側と searched 列挙側の例外境界を分離し、列挙側の失敗でも locate 済みの候補を保持するよう修正（G-06-1、コミット d18804b/7a42ca4/1c8f6ae/8b5e82e）"
  gaps_remaining: []
  regressions: []
---

# Phase 6: 辞書パスのStandardPaths探索化 Verification Report

**Phase Goal:** マスター辞書とユーザー辞書の既定パスがStandardPaths経由で解決され、`/usr/share`を持たない環境（NixOS等）でも設定なしでSekkaが変換できる。明示指定・旧設定値との互換、CR-01の書き込み可能パス拒否ガードは維持される。
**Verified:** 2026-09-27T00:00:00Z
**Status:** passed
**Re-verification:** Yes — after gap closure（G-06-1 / 06-REVIEW.md CR-01）

## Goal Achievement

### Observable Truths

| # | Truth (要件ID) | Status | Evidence |
|---|------|--------|----------|
| 1 | PATH-01: `DictionaryPath` 未指定時、`locateAll(PkgData, "sekka/master-dict.db")` の探索順で候補を読む | ✓ VERIFIED | `sekkadictpath.cpp:19-69` の `resolveMasterDictionaryCandidates`。`SearchFindsDictionaryOnlyUnderXdgDataDirsPrefix` / `SearchOrderIsUserThenDataDirsThenBuiltIn` を含む `ctest -R 'SekkaDictPathTest\.'` 25/25 pass を本セッションで再実行し確認 |
| 2 | PATH-02: `/usr/share` を持たない環境（NixOS 相当）でも設定なしで変換できる。かつ、探索場所の列挙（表示専用の `searched`）が失敗しても、locate 済みの候補が消えずに読み込まれる（G-06-1 / CR-01 のクローズ） | ✓ VERIFIED | 前回の human_needed の理由だった CR-01 の未修正が本ラウンドで解消。`sekkadictpath.cpp:33-67` が locate（1つ目の try/catch、失敗は即 `return`）と列挙（2つ目の独立した try/catch、失敗は `result.searched.clear()` のみ）に分離済み。行動依存の状態遷移は `SearchLocationListingFailureKeepsLocatedCandidates` が直接固定（修正前の意味で `resolved.candidates.size()` が0という CR-01 の理由で赤、RED記録 `red-evidence/06-05-task1-red-1.json` を本セッションで `check tdd-red-evidence` に通し `RED_EVIDENCE_OK` を再確認、修正後は緑）。分離のもう一方（locate 失敗時は列挙を試みず両方空で即返す。D-35/D-105）は `LocateFailureSkipsSearchLocationListing` が固定 |
| 3 | PATH-03: `$XDG_DATA_HOME` の 0444 辞書がシステム側より優先。CR-01（書き込み可能候補の拒否）維持。部分失敗（列挙側の失敗）で残った候補にも同ガードが効く | ✓ VERIFIED | `walkDictionaryCandidates` の `::access(path, W_OK) == 0` 判定は本ラウンドで1文字も変更なし（`git diff --quiet c670bde -- ` の walkDictionaryCandidates 本体を本セッションで再確認、差分なし）。`SkipsWritableCandidateAndAdoptsNext` 等の既存テストに加え、`SearchLocationListingFailureStillRefusesWritableAndNotifies` が部分失敗後の残存候補にも同ガードが効くことを固定 |
| 4 | PATH-04: 明示指定は探索せずそのパスのみ使う | ✓ VERIFIED | 変更なし。`ExplicitPathIsTheOnlyCandidateAndSearchIsNotRun` / `ExplicitPathFailureDoesNotFallBackToSearch` が pass |
| 5 | PATH-05: 旧既定値 `/usr/share/fcitx5/sekka/master-dict.db` の完全一致だけを空に読み替え、探索を有効化 | ✓ VERIFIED | 変更なし。`sekkaconfig.h` / `SekkaConfigTest` 7本が pass（`config_test.cpp` は 06-05 の対象外） |
| 6 | PATH-06: 探索で見つからないとき、探した場所を含む通知が出る。部分失敗で `searched` が空になっても要約通知が相対名で出る | ✓ VERIFIED | `buildMasterDictionaryNotices` / `summarizeSearchLocations` は06-05で1文字も変更されていない（06-REVIEW.md incremental review で確認済み）。`SearchLocationListingFailureStillRefusesWritableAndNotifies` が部分失敗後も D-127 の要約通知（`kMasterDictionaryRelativePath` の相対名）が出ることを固定 |
| 7 | PATH-07: 設定UIでパス変更・消去すると再起動なしで切り替わる | ✓ VERIFIED（ソース根拠） | 変更なし。`openDictionaries()` は呼び出しごとに再解決、`sekka.cpp` は c670bde から1文字も変わっていないことを本セッションで再確認 |
| 8 | USER-01: `UserDictionaryPath` 未指定時、`userDirectory(PkgData)/sekka/user-dict.db` に作られ読み込まれる | ✓ VERIFIED | 変更なし。`FollowsXdgDataHome` が pass |
| 9 | USER-02: `XDG_DATA_HOME` 未設定なら v1.0 と同一パスで学習データを引き継ぐ | ✓ VERIFIED | 変更なし。`MatchesV1PathWhenXdgDataHomeIsUnset` 等が pass |
| 10 | USER-03: 明示指定パスはそのまま使う（v1.0 と同じ） | ✓ VERIFIED | 変更なし |
| 11 | BUILD-01: 旧 `StandardPath`（単数形）API を使わず新 API のみで解決する | ✓ VERIFIED | `grep -rnE 'standardpath\.h\|StandardPath::\|StandardPathType\|getenv' fcitx5-sekka/src fcitx5-sekka/test` を本セッションで再実行 → `src` 側は0件（`test` 側の `getenv` は `ScopedEnvVar` のみ） |
| 12 | BUILD-02: fcitx5 下限 5.1.13、README・CI 記載の整合 | ✓ VERIFIED | 変更なし。`find_package(Fcitx5Core 5.1.13 REQUIRED)` を再確認 |

**Score:** 12/12 truths verified（0 present-behavior-unverified）

前回 human_needed の理由だった「06-REVIEW.md CR-01（Critical）の未修正」は、06-05 ギャップクローズプランで解消された。行動依存の状態遷移（部分失敗時に候補を保持する不変条件）は presence/wiring チェックだけでなく、修正前の意味で実際に赤になった回帰テスト（RED記録つき）で固定されているため、Step 3 の behavior-dependent 基準を満たし ✓ VERIFIED とした。

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `fcitx5-sekka/src/sekkadictpath.h` | 候補解決・候補ウォーク・探索場所要約・通知組み立て・ユーザー辞書既定パスの宣言（std のみ依存） | ✓ VERIFIED | 16シンボルが揃い、インクルードは `<cstddef> <filesystem> <functional> <optional> <string> <vector>` のみ。`resolveMasterDictionaryCandidates` の宣言コメントが2段の例外契約（D-35/D-105 と G-06-1）に更新されていることを本セッションで確認 |
| `fcitx5-sekka/src/sekkadictpath.cpp` | 上記の実装。locate と searched 列挙が独立した例外境界 | ✓ VERIFIED | Task 1/2 で2つの独立した try/catch に分離済み。`walkDictionaryCandidates` は c670bde から無変更（本セッションで diff 再確認） |
| `fcitx5-sekka/src/sekka.cpp` | `openDictionaries()` の resolve→walk→通知束→`FCITX_INFO`、ユーザー辞書ブロックの `defaultUserDictionaryPath` 経由化、`readSekkaConfig()` | ✓ VERIFIED | 06-05 のスコープ外で無変更（`git diff --quiet c670bde --` で本セッションで確認） |
| `fcitx5-sekka/src/sekkaconfig.h` | 空既定値・旧既定値定数・読み替え・ツールチップ | ✓ VERIFIED | 変更なし |
| `fcitx5-sekka/test/sekkadictpath_test.cpp` | `SekkaDictPathTest`（25本、旧22+新3）+ `SekkaUserDictPathTest`（7本） | ✓ VERIFIED | `ctest -R 'SekkaDictPathTest\.'` を本セッションで再実行し 25/25 pass |
| `fcitx5-sekka/test/config_test.cpp` | `SekkaConfigTest`（7本） | ✓ VERIFIED | フルctestで pass 確認 |
| `.planning/phases/06-standardpaths/red-evidence/06-05-task1-red-1.json` / `06-05-task1-ctest-raw.txt` | 修正前の意味で CR-01 の理由により赤になった証拠 | ✓ VERIFIED | 本セッションで `node .claude/gsd-core/bin/gsd-tools.cjs check tdd-red-evidence` を再実行し `RED_EVIDENCE_OK`、失敗行が `resolved.candidates.size()`（`Which is: 0`）を指すことを確認 |
| `fcitx5-sekka/CMakeLists.txt` | `find_package(Fcitx5Core 5.1.13 REQUIRED)` | ✓ VERIFIED | 変更なし |
| `fcitx5-sekka/README.md` / `README.en.md` | fcitx5 5.1.13 以降の記載 | ✓ VERIFIED | 変更なし |
| `fcitx5-sekka/po/ja.po` | D-127・ツールチップ2本の訳 | ✓ VERIFIED | 変更なし |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `sekka.cpp::openDictionaries()` | `sekkadictpath.cpp::resolveMasterDictionaryCandidates` | `&StandardPaths::global` を provider として渡す | ✓ WIRED | `sekka.cpp` は c670bde から無変更、呼び出しシグネチャも不変 |
| `sekkadictpath.cpp::resolveMasterDictionaryCandidates`（locate 側） | `fcitx-utils/standardpaths.h::locateAll` | 1つ目の try/catch。失敗で即 `return`（列挙は試みない） | ✓ WIRED | ソース断面で確認、`LocateFailureSkipsSearchLocationListing` が固定 |
| `sekkadictpath.cpp::resolveMasterDictionaryCandidates`（列挙側） | `fcitx-utils/standardpaths.h::directories` | 2つ目の独立した try/catch。失敗は `searched.clear()` のみ、`candidates` は保持 | ✓ WIRED | ソース断面で確認、`SearchLocationListingFailureKeepsLocatedCandidates` が RED→GREEN で固定 |
| `sekkadictpath.cpp::walkDictionaryCandidates` | `sekka.cpp` のローダー | CR-01 通過後にのみローダー呼び出し。部分失敗で残った候補にも適用 | ✓ WIRED | `::access(candidate.c_str(), W_OK) == 0` 判定は無変更。`SearchLocationListingFailureStillRefusesWritableAndNotifies` が部分失敗後も効くことを固定 |
| `sekka.cpp::openDictionaries()`（ユーザー辞書ブロック） | `sekkadictpath.cpp::defaultUserDictionaryPath` | 明示指定時は呼ばない | ✓ WIRED | 変更なし |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| G-06-1 の RED evidence の再検証 | `node .claude/gsd-core/bin/gsd-tools.cjs check tdd-red-evidence .planning/phases/06-standardpaths/red-evidence/06-05-task1-red-1.json` | `"verdict": "RED_EVIDENCE_OK"` | ✓ PASS |
| フェーズ関連の全 GTest（`SekkaDictPathTest`） | `ctest --test-dir fcitx5-sekka/build --output-on-failure -R 'SekkaDictPathTest\.'` | `100% tests passed, 0 tests failed out of 25` | ✓ PASS |
| ctest 全体（既存スイートを含む回帰確認） | `ctest --test-dir fcitx5-sekka/build --output-on-failure` | `100% tests passed, 0 tests failed out of 70` | ✓ PASS |
| `walkDictionaryCandidates` 本体・`sekka.cpp` の無変更確認 | `git diff --quiet c670bde -- fcitx5-sekka/src/sekka.cpp`（および `walkDictionaryCandidates` 本体の diff） | 差分なし | ✓ PASS |
| 旧 API・環境変数直読みの残存確認 | `grep -rnE 'standardpath\.h\|StandardPath::\|StandardPathType\|getenv' fcitx5-sekka/src fcitx5-sekka/test` | `src` 側 0件、`test` 側は `ScopedEnvVar`（`getenv`）のみ | ✓ PASS |
| コミット4本（refactor→test→fix→test）の実在確認 | `git log --oneline` で `d18804b` / `7a42ca4` / `1c8f6ae` / `8b5e82e` | 全4件を確認、順序も `refactor(06-05) → test(06-05) → fix(06-05) → test(06-05)` と一致 | ✓ PASS |
| `cargo test` / `pytest e2e`（3層ゲートの残り2層） | オーケストレーターの post-execution gate が記録済み（本セッションでは C++ 層のみ再実行） | `cargo test` 319+19 passed、`pytest` 116 passed + 1 pre-existing xfail | ? SKIP（本セッションでは再実行せず、直近のオーケストレーター実行記録を採用。C++ 層は本セッションで再実行し緑を確認） |

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|---|---|---|---|---|
| PATH-01 | 06-01, 06-02, 06-03, 06-05 | 探索順どおりに候補を試す。部分失敗でも保持 | ✓ SATISFIED | 上記 Truth #1, #2 |
| PATH-02 | 06-01, 06-05 | `/usr/share` 非依存。G-06-1 のクローズ | ✓ SATISFIED | 上記 Truth #2 |
| PATH-03 | 06-02 | 0444 ユーザー辞書優先・CR-01維持（部分失敗後も） | ✓ SATISFIED | 上記 Truth #3 |
| PATH-04 | 06-01 | 明示指定は探索しない | ✓ SATISFIED | 上記 Truth #4 |
| PATH-05 | 06-03 | 旧既定値の読み替え | ✓ SATISFIED | 上記 Truth #5 |
| PATH-06 | 06-02, 06-05 | 見つからない通知（部分失敗後も相対名で） | ✓ SATISFIED | 上記 Truth #6 |
| PATH-07 | 06-01, 06-03 | 再起動なしの切り替え | ✓ SATISFIED | 上記 Truth #7 |
| USER-01 | 06-04 | ユーザー辞書既定パス | ✓ SATISFIED | 上記 Truth #8 |
| USER-02 | 06-04 | `XDG_DATA_HOME` 未設定時の互換 | ✓ SATISFIED | 上記 Truth #9 |
| USER-03 | 06-04 | 明示指定の維持 | ✓ SATISFIED | 上記 Truth #10 |
| BUILD-01 | 06-01, 06-04 | 新API限定 | ✓ SATISFIED | 上記 Truth #11 |
| BUILD-02 | 06-01 | fcitx5 5.1.13下限 | ✓ SATISFIED | 上記 Truth #12 |

REQUIREMENTS.md のトレーサビリティ表（PATH-01〜07 / USER-01〜03 / BUILD-01〜02、計12件）と完全一致し、すべて "Phase 6 / Complete"。オーファン要件なし。

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|---|---|---|---|---|
| `fcitx5-sekka/src/sekkadictpath.cpp` | 91-114 | 06-REVIEW.md WR-01（Warning, v1.0 から存在する既知の制約。06 フェーズで探索候補全体に露出面が拡大。ユーザーの指示で本ラウンドでは未着手） | ⚠️ Warning（非ブロッカー） | `access(W_OK)` と `tryLoad` 間の TOCTOU。フェーズゴール（設定なしでの変換・CR-01ガード維持）自体は達成されている。フェーズ7の goal（E2E固定・README更新）にも含まれておらず、正式な deferred 先は無い。将来のセキュリティレビュー課題として持ち越し |
| `fcitx5-sekka/src/sekkadictpath.h` / `.cpp` | 172-179 / 219-222 | 06-REVIEW.md IN-03（Info, フィールド命名の食い違い。未着手） | ℹ️ Info（非ブロッカー） | コメントで説明済み、実害なし |
| `fcitx5-sekka/src/sekka.cpp` | 28, 504-528 | 06-REVIEW.md IN-01（未使用 include）/ IN-02（二重手書き）。今回のスコープ（`sekkadictpath.*`）外で無変更のまま持ち越し | ℹ️ Info（非ブロッカー） | ビルドは通る。コード衛生上の指摘のみ |

デバッグマーカー（TBD/FIXME/XXX/TODO/HACK/PLACEHOLDER）は `sekkadictpath.{h,cpp}` / `sekka.{h,cpp}` / `sekkaconfig.h` / 関連テストのいずれにも見つからなかった（本セッションで grep 再実行）。

### Human Verification Required

なし。前回（初回検証）の唯一の human_verification 項目だった「06-REVIEW.md CR-01（Critical）の未修正の実害有無」は、ユーザーが UAT で「修正する」を選び、06-05 ギャップクローズプランで実装（例外境界の分離、故障注入による RED→GREEN、分離の反対側とCR-01維持の characterization テスト）されたことで解消した。持ち越されている WR-01（Warning）と IN-01〜IN-03（Info）は、06-REVIEW.md 自身が Critical ではないと格付けし、ユーザーが明示的に「このラウンドでは着手しない」と指示した既知の項目であり、フェーズゴール（NixOS 等での設定なし変換・CR-01ガード維持）を脅かさない。したがって新たな human_verification 項目は無い。

### Gaps Summary

FAILED と判定した truth・artifact・key link・deferred 項目は無い。前回 `status: human_needed` の唯一の理由（CR-01 未修正）は、G-06-1 のギャップクローズ（コミット `d18804b`/`7a42ca4`/`1c8f6ae`/`8b5e82e`）で解消された。本セッションで以下を独立に再実行して確認した:

- `ctest -R 'SekkaDictPathTest\.'` 25/25 pass（新規3本 `SearchLocationListingFailureKeepsLocatedCandidates` / `LocateFailureSkipsSearchLocationListing` / `SearchLocationListingFailureStillRefusesWritableAndNotifies` を含む）
- ctest 全体 70/70 pass（既存の `SekkaUserDictPathTest` / `SekkaConfigTest` を含め回帰なし）
- RED evidence が `RED_EVIDENCE_OK`
- `walkDictionaryCandidates` 本体と `sekka.cpp` が計画前（`c670bde`）から1文字も変わっていないこと
- REQUIREMENTS.md の12件のトレーサビリティが Phase 6 / Complete で一致
- デバッグマーカーの残存なし

CR-01 の修正が fcitx5 の実装詳細（`directories()`/`locateAll()` が投げるか否か）に依存しない防御的な構造修正である点は、06-05-PLAN.md/SUMMARY.md と本セッションのソース確認で一致している。WR-01（TOCTOU、v1.0 由来の既知の制約）と IN-01〜IN-03（Info）は、06-REVIEW.md が Critical 未満と格付けし、ユーザーが今回のクローズ範囲から明示的に除外した項目であり、フェーズゴールの達成を妨げない。以上により `status: passed` とする。

---

_Verified: 2026-09-27T00:00:00Z_
_Verifier: Claude (gsd-verifier)_
