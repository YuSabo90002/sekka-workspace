---
phase: 06-standardpaths
plan: 01
subsystem: dictionary-path-resolution
tags: [fcitx5, standardpaths, cmake, cxx20, gtest, dictionary-loading]

requires:
  - phase: 05-fcitx5
    provides: 通知経路（notifyDictionaryError）とD-64の3種別判定、02.1-REVIEW CR-01のwritable拒否ロジック
provides:
  - DictionaryPath が空のとき fcitx::StandardPaths::locateAll(PkgData, "sekka/master-dict.db") で候補を探索し、CR-01/D-64を候補ごとに判定して最初に使える1件を採用する経路
  - 明示指定パスは StandardPaths に一切触れない単一候補経路（D-126/PATH-04）
  - fcitx5 5.1.13 の configure 時バージョンゲート（BUILD-02）とREADME/CIの記載整合（BUILD-01）
affects: [06-02, 06-03, 06-04, 07-verification-docs]

actuals:
  tokens: 10807
  tasks: 2
  commits: 3
  plan_head_before: fc86a7bf23815ea93101ee53acad8367d51d47ee

tech-stack:
  added: []
  patterns:
    - "StandardPathsProvider (std::function<const StandardPaths&()>) をテスト用シームとして使い、本番は&StandardPaths::global、テストは一時ディレクトリを指すローカルインスタンスを渡す"
    - "候補解決（resolveMasterDictionaryCandidates）と候補ウォーク（walkDictionaryCandidates）を分離し、CR-01のaccess(W_OK)判定を候補列全体に適用する"

key-files:
  created:
    - fcitx5-sekka/src/sekkadictpath.h
    - fcitx5-sekka/src/sekkadictpath.cpp
    - fcitx5-sekka/test/sekkadictpath_test.cpp
    - .planning/phases/06-standardpaths/red-evidence/06-01-task1-red-1.json
    - .planning/phases/06-standardpaths/red-evidence/06-01-task1-red-2.json
  modified:
    - fcitx5-sekka/src/sekka.cpp
    - fcitx5-sekka/src/CMakeLists.txt
    - fcitx5-sekka/test/CMakeLists.txt
    - fcitx5-sekka/CMakeLists.txt
    - fcitx5-sekka/README.md
    - fcitx5-sekka/README.en.md
    - .github/workflows/ci.yml
    - fcitx5-sekka/.github/workflows/ci.yml

key-decisions:
  - "候補解決と候補ウォークを別関数に分離した（resolveMasterDictionaryCandidates / walkDictionaryCandidates）。前者はStandardPathsとの唯一の接点、後者はCR-01/D-64判定のみを持ち、後者はfcitx-utilsに一切依存しない（sekkadictpath.hがstdのみをインクルードする理由）"
  - "walkDictionaryCandidatesはLoadedで停止するため、明示指定（候補1件）はv1.0と完全に同じ振る舞い・同じログ・同じ通知文面になる。探索候補が複数ある場合の挙動はこのタスクでは実運用上ほぼ発生しない（現状の候補は1件のみ実在）が、機構としては複数候補でも同じ判定を回す"
  - "fcitx5の下限を5.1.12から5.1.13へ引き上げた（BUILD-02）。FCITX_ADDON_FACTORY_V2の5.1.12要件はこの新しい下限に包含される"

patterns-established:
  - "StandardPathsProviderのようなシーム関数型を使い、プロセス単位シングルトン（StandardPaths::global()）とテスト用ローカルインスタンスを同じ関数シグネチャで切り替える"

requirements-completed: [PATH-01, PATH-02, PATH-04, PATH-07, BUILD-01, BUILD-02]

coverage:
  - id: D1
    description: "DictionaryPathが空のとき、StandardPaths::locateAll(PkgData, sekka/master-dict.db)の候補を優先順に試し、/usr/shareを持たずXDG_DATA_DIRS上の別prefixにのみ辞書がある環境でその辞書を採用する（PATH-01/PATH-02/D-124）"
    requirement: "PATH-01"
    verification:
      - kind: unit
        ref: "fcitx5-sekka/test/sekkadictpath_test.cpp#SekkaDictPathTest.SearchFindsDictionaryOnlyUnderXdgDataDirsPrefix"
        status: pass
    human_judgment: false
  - id: D2
    description: "明示指定されたDictionaryPathは候補1件のみで、StandardPathsのprovider呼び出しを一切行わず、失敗しても探索へフォールバックしない（PATH-04/D-126）"
    requirement: "PATH-04"
    verification:
      - kind: unit
        ref: "fcitx5-sekka/test/sekkadictpath_test.cpp#SekkaDictPathTest.ExplicitPathIsTheOnlyCandidateAndSearchIsNotRun"
        status: pass
    human_judgment: false
  - id: D3
    description: "書き込み可能な候補はCR-01により拒否され開かれない。壊れている/見つからない/読めない候補は飛ばされ、v1.0と一字一句同じログ・通知文面・重複抑止が明示指定の経路で維持される"
    verification:
      - kind: e2e
        ref: "e2e/test_dict_error_notification.py (6 tests, unmodified)"
        status: pass
      - kind: e2e
        ref: "e2e/test_dict_error_e2e.py (2 tests, unmodified)"
        status: pass
    human_judgment: false
  - id: D4
    description: "候補解決はopenDictionaries()の呼び出しごと（起動時とreloadDictionaries()）に毎回行われ、キャッシュされない（PATH-07）。既存のSetConfigによる差し替えE2Eが無改変で緑"
    requirement: "PATH-07"
    verification:
      - kind: e2e
        ref: "e2e/test_config_dictionary_path.py (4 tests, unmodified)"
        status: pass
    human_judgment: false
  - id: D5
    description: "fcitx5 5.1.13未満ではconfigureがバージョンを示すエラーで止まる。README（日英）とCI 2本のコメントが5.1.13に揃っている（BUILD-02）"
    requirement: "BUILD-02"
    verification:
      - kind: other
        ref: "cmake -S <probe requesting Fcitx5Core 99.0> -> 'compatible with requested version \"99.0\"' + 'Fcitx5CoreConfig.cmake, version: 5.1.16'"
        status: pass
    human_judgment: false
  - id: D6
    description: "fcitx5-sekkaのソース・テストに旧API（単数形のヘッダ・クラス・型）の痕跡が0件（BUILD-01）"
    requirement: "BUILD-01"
    verification:
      - kind: other
        ref: "grep -rnE 'standardpath\\.h|StandardPath::|StandardPathType' fcitx5-sekka/src fcitx5-sekka/test (no match)"
        status: pass
    human_judgment: false

duration: 単一セッション
completed: 2026-09-26
status: complete
---

# Phase 6 Plan 1: StandardPaths によるマスター辞書探索とfcitx5 5.1.13下限化 Summary

**`DictionaryPath` が空のとき `fcitx::StandardPaths::locateAll(PkgData, "sekka/master-dict.db")` の全候補を CR-01/D-64 で1件ずつ判定して読み込む経路を、TDD で実 `StandardPaths` インスタンス相手に実証し、fcitx5 の下限を 5.1.13 へ引き上げた。**

## Performance

- **Duration:** 単一セッション
- **Started:** 2026-09-26
- **Completed:** 2026-09-26
- **Tasks:** 2
- **Files modified:** 13 (5 created, 8 modified)

## Accomplishments

- 新規 `sekkadictpath.h`/`sekkadictpath.cpp`: `resolveMasterDictionaryCandidates()`（明示指定は候補1件で `StandardPaths` に触れない／空なら `locateAll` の全候補と `directories()` の探索場所を返す。`StandardPaths` のコンストラクタ・存在確認の例外は `std::exception` で捕捉し候補0件にフォールバック）と `walkDictionaryCandidates()`（候補ごとに `access(W_OK)` を先に判定して書き込み可能なら `WritableRefused`、それ以外はローダーを呼んで `SekkaDictError` を分類し `Loaded` で停止）
- `sekka.cpp` の `openDictionaries()` マスター辞書ブロックを、この resolve→walk パイプラインに置き換え。CR-01 の拒否文面・D-64 の3種別・default の各ログ/通知文面は v1.0 から一字一句変えていない（`.string()` を必ず使い、パスが引用符付きにならないようにした）。成功時は `FCITX_INFO()` で採用パスをログに出す
- GTest `SekkaDictPathTest` を実 `fcitx::StandardPaths` インスタンス（一時ディレクトリ・グローバルシングルトンには触れない）で先に RED として書き、`gsd-tools check tdd-red-evidence` で両テストの意図的な失敗（`RED_EVIDENCE_OK`）を確認してから実装して GREEN にした
- fcitx5 の下限を `5.1.12` → `5.1.13` に引き上げ（`fcitx::StandardPaths` は 5.1.13 で追加）。README（日英）の依存欄と CI 2本のコメントを揃え、旧 API（単数形の `StandardPath`）の痕跡がゼロであることを grep で固定し、要求版を上げた probe で configure が版数付きエラーで止まる機構を実測した

## Task Commits

TDD タスク（Task 1）は RED → GREEN の2コミット、Task 2 は通常の1コミット:

1. **Task 1 RED: `SekkaDictPathTest` を先に書く** - `51407a8` (test)
2. **Task 1 GREEN: `resolveMasterDictionaryCandidates`/`walkDictionaryCandidates` を実装し `openDictionaries()` に配線** - `1bd343d` (feat)
3. **Task 2: fcitx5 の下限を 5.1.13 へ、README/CI を整合** - `de9cb6f` (feat)

REFACTOR コミットはなし（GREEN の実装がそのまま最終形で、明確な改善余地が無かったため）。

## Files Created/Modified

- `fcitx5-sekka/src/sekkadictpath.h` - 候補解決・候補ウォークの宣言。std のみに依存し fcitx-utils をインクルードしない（`StandardPathsProvider` シームの理由をコメントに明記）
- `fcitx5-sekka/src/sekkadictpath.cpp` - `locateAll(PkgData, ...)` による候補解決（例外境界つき）と CR-01/D-64 を候補ごとに回すウォーク
- `fcitx5-sekka/src/sekka.cpp` - `openDictionaries()` のマスター辞書ブロックを resolve→walk→ログ/通知→`FCITX_INFO` のパイプラインへ置き換え
- `fcitx5-sekka/test/sekkadictpath_test.cpp` - `SekkaDictPathTest`（探索の実証、明示指定が探索に触れないことの実証）
- `fcitx5-sekka/src/CMakeLists.txt` / `fcitx5-sekka/test/CMakeLists.txt` - `sekkadictpath.cpp`/`sekkadictpath_test.cpp` の登録
- `fcitx5-sekka/CMakeLists.txt` - `find_package(Fcitx5Core 5.1.13 REQUIRED)`
- `fcitx5-sekka/README.md` / `README.en.md` - 依存欄の fcitx5 下限記載
- `.github/workflows/ci.yml` / `fcitx5-sekka/.github/workflows/ci.yml` - バージョン下限コメントの整合
- `.planning/phases/06-standardpaths/red-evidence/06-01-task1-red-*.json` - RED フェーズの証跡（`gsd-tools check tdd-red-evidence` の入出力）

## Decisions Made

- 候補解決（`resolveMasterDictionaryCandidates`）と候補ウォーク（`walkDictionaryCandidates`）を別関数に分離。前者だけが `StandardPaths` と接点を持ち、後者は CR-01/D-64 判定に専念して `fcitx-utils` に依存しない
- `walkDictionaryCandidates` は `Loaded` で停止するため、明示指定（候補1件）は v1.0 と完全に同じ振る舞い・同じログ・同じ通知文面になる
- fcitx5 の下限を 5.1.12 → 5.1.13 に引き上げ。`FCITX_ADDON_FACTORY_V2`（5.1.12）の要件はこの新しい下限に包含される

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Phase 6 の残り（06-02〜06-04: 見つからない通知の要約、既定値の空文字化、ユーザー辞書の既定パス）に、`sekkadictpath.h` の10シンボルと `StandardPathsProvider` シームが土台として使える
- 既存 E2E（`test_config_dictionary_path.py` 4本、`test_dict_error_notification.py` 6本、`test_dict_error_e2e.py` 2本）は無改変のまま緑
- 特筆すべき申し送り事項（下記）

### 申し送り: 実測結果と Phase 7 への引き継ぎ

1. **`SearchFindsDictionaryOnlyUnderXdgDataDirsPrefix` の `searched` 実測パターン（3件、末尾はすべて `sekka/master-dict.db`）:**
   - ユーザー側: `${XDG_DATA_HOME}/fcitx5/sekka/master-dict.db`（テストでは一時ディレクトリの `home/.local/share/fcitx5/...`）
   - `XDG_DATA_DIRS` 側（システム）: 各 prefix について `${prefix}/fcitx5/sekka/master-dict.db`（テストの prefix は `.../prefix/share`、辞書が実在するのはここだけ）
   - 組み込み側: コンストラクタに渡した `builtInPath["pkgdatadir"]` の値そのものに `sekka/master-dict.db` を連結したもの（テストでは `sekka` サブディレクトリを持たない一時ディレクトリなので存在しない）
   - いずれも `/usr/share` で始まらないことをテストで確認済み。06-02 の探索場所要約（D-127）と Phase 7 の実環境 E2E 設計はこの3スロット構造を前提にしてよい
2. **明示指定の経路でログ・通知の文面が v1.0 と一字一句同じであることの確認方法:** `sekka.cpp` 側は v1.0 の switch 文をループへ書き換えただけで、`FCITX_WARN`/`notifyDictionaryError` に渡す文字列リテラルを一切変更していない。加えて既存 E2E（`test_dict_error_notification.py` 6本・`test_dict_error_e2e.py` 2本・`test_config_dictionary_path.py` 4本）が無改変のまま緑であることを実行して確認した（これらのテストは通知本文・件数・重複抑止を検証する）
3. **探索で候補が0件（またはすべて飛ばされた）ときの通知は、この時点ではまだ出ない。** D-127（「見つからない」要約通知）は 06-02 Task 2 の担当であり、本プランは意図的にこの通知を追加していない
4. **Phase 7（DOC-01）への申し送り:** README（日英）の設定表に載っている既定値（辞書パスの `/usr/share/...` 表記と、ユーザー辞書パスの表記）が本フェーズ後の実態と食い違う。とくにユーザー辞書の既定パスは v1.0 の時点で README（`$HOME/.local/share/sekka/user-dict.db` という記載）とコード（実際は `$HOME/.local/share/fcitx5/sekka/user-dict.db`）がすでに食い違っていた（この食い違い自体は本プランが持ち込んだものではなく、v1.0 から存在する）
5. **probe の実測出力（BUILD-02 の機構の実測）:**
   ```
   CMake Error at CMakeLists.txt:3 (find_package):
     Could not find a configuration file for package "Fcitx5Core" that is
     compatible with requested version "99.0".

     The following configuration files were considered but not accepted:

       /nix/store/.../fcitx5-5.1.16/lib/cmake/Fcitx5Core/Fcitx5CoreConfig.cmake, version: 5.1.16
       /run/current-system/sw/lib/cmake/Fcitx5Core/Fcitx5CoreConfig.cmake, version: 5.1.19
   ```
   同じ `Fcitx5CoreConfigVersion.cmake` の互換判定が、要求版 5.1.13 未満の実 fcitx5 に対しても同じ形（`compatible with requested version "5.1.13"` + 見つかったバージョン表示）で configure を止めることが、この機構の実測から裏付けられる

## Self-Check: PASSED

- `fcitx5-sekka/src/sekkadictpath.h` — FOUND
- `fcitx5-sekka/src/sekkadictpath.cpp` — FOUND
- `fcitx5-sekka/test/sekkadictpath_test.cpp` — FOUND
- `.planning/phases/06-standardpaths/red-evidence/06-01-task1-red-1.json` — FOUND
- `.planning/phases/06-standardpaths/red-evidence/06-01-task1-red-2.json` — FOUND
- commit `51407a8` (test) — FOUND in `git log --oneline --all`
- commit `1bd343d` (feat) — FOUND in `git log --oneline --all`
- commit `de9cb6f` (feat) — FOUND in `git log --oneline --all`
- `ctest -R 'SekkaDictPathTest\.'` — 2/2 passed
- Full three-layer `workflow.test_command` (`cargo test` / `ctest` / `pytest`) — all green (116 passed, 1 xfail unrelated)
- Version-gate probe — reproduced `compatible with requested version "99.0"` + version display

---
*Phase: 06-standardpaths*
*Completed: 2026-09-26*
