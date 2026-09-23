---
phase: 03-dictionary-fuzzy-search
plan: 01
subsystem: testing
tags: [pytest, e2e, cmake, skk-jisyo, dictionary, fixture]

# Dependency graph
requires:
  - phase: 02.1-fuzzy-search-dictionary-format
    provides: 不変マスター辞書フォーマット（単一ファイル・mmap・0444）、CR-01の書き込み拒否ガード、CMakeの辞書生成統合（D-76）
provides:
  - "フル辞書（SKK-JISYO.L由来、175,789キー）をSHA256照合つきでローカルから探し生成する fulldict_db fixture"
  - "-DSEKKA_BUILD_DICT=ON のCMakeビルドが生成したmaster-dict.dbを返す cmake_master_dict fixture"
  - "辞書パスを差し替えられる sekka_session_factory fixture（既存 isolated_fcitx5/sekka_session とは別系統）"
  - "SC1（ビルド生成物がロードされ変換に使われる）を2経路（sekka-dict-tool直接 / CMakeビルド）で固めたE2E 2本"
affects: [03-02, 03-03, 03-04, 03-05, 03-06]

# Actuals (#2632)
actuals:
  tokens: 5200
  tasks: 2
  commits: 2

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "フル辞書fixture連鎖は既存のミニ辞書連鎖（isolated_fcitx5/sekka_session/mini_dict_db）と別名で新設し、本体には触れない（D-77）"
    - "期待SHA256はCMakeファイルから読み、テスト側に直書きしない（二重管理によるdriftを構造的に防ぐ、D-79）"

key-files:
  created:
    - e2e/test_dict_load.py
  modified:
    - e2e/pytest.ini
    - e2e/conftest.py

key-decisions:
  - "fulldict_db / cmake_master_dict / sekka_session_factory は既存の isolated_fcitx5 / sekka_session / mini_dict_db に一切触れず別名で新設した（D-77の継承）"
  - "期待SHA256は _expected_skkjisyo_sha256() が FetchSkkJisyo.cmake から読み取り、e2e/conftest.py には64桁ハッシュ文字列を直書きしていない"
  - "cmake_master_dict は git worktree を切らず、tmp_path_factory.mktemp の空ビルドディレクトリへ構成し直す方式にした（Claude's Discretion。既存CMakeキャッシュ・生成済み辞書を再利用しないため『クリーン』の実質は保たれる）"
  - "[Rule 1] cmake --install はCOMPONENT指定のないinstall()ルールを全件対象にするため、sekka-dictだけでなくsekka-moduleも明示的にビルドするよう修正した。未修正のままだとaddon未ビルドでinstallが失敗し、『CMake統合の問題』ではない偽陽性が出ていた（D-78が避けたい取り違えそのもの）"
  - "FR-005/FR-015 は shared-idゲート（requirements.ready-ids）で0/2 readyのため本プランではrequirements.mark-completeを実行しなかった。両者を宣言する03-04/03-06の完了を待つ（Phase 01.4/02.1と同型の事故を予防）"

requirements-completed: []

coverage:
  - id: D1
    description: "フル辞書（SKK-JISYO.L由来、175,789キー、21MB）がsekka-dict-tool経由で生成され、隔離fcitx5にロードされ、Nihongo+Ctrl-Jが日本語に変換される（トレーサ）"
    requirement: "FR-005"
    verification:
      - kind: e2e
        ref: "e2e/test_dict_load.py#test_フル辞書がロードされ日本語へ変換される"
        status: pass
    human_judgment: false
  - id: D2
    description: "-DSEKKA_BUILD_DICT=ON を明示したCMakeビルドが生成したmaster-dict.dbが隔離fcitx5にロードされ変換に使われ、cmake --install後も読み取り専用のまま（SC1、FR-015の同梱側）"
    requirement: "FR-015"
    verification:
      - kind: e2e
        ref: "e2e/test_dict_load.py#test_CMakeが生成したマスター辞書がロードされ変換に使われる"
        status: pass
    human_judgment: false
  - id: D3
    description: "既存のミニ辞書E2E 66件が期待値・fixture解決とも無変更で緑のまま"
    verification:
      - kind: e2e
        ref: "e2e (pytest -m 'not fulldict' -ra) — 66 passed, 2 deselected"
        status: pass
    human_judgment: false

duration: single-session
completed: 2026-09-23
status: complete
---

# Phase 3 Plan 1: フル辞書ロードとSC1のCMake統合固め Summary

**フル辞書（SKK-JISYO.L由来175,789キー・21MB）を隔離fcitx5にロードして`Nihongo`→`日本語`まで1本のトレーサで通し、SC1を`-DSEKKA_BUILD_DICT=ON`のCMake生成物で固めた（sekka-dict-tool直接生成とCMakeビルド生成物の2経路、既存ミニ辞書E2E 66件は無傷）**

## Performance

- **Duration:** single-session
- **Tasks:** 2
- **Files modified:** 3（e2e/pytest.ini, e2e/conftest.py, e2e/test_dict_load.py new）

## Accomplishments
- SKK-JISYO.LをネットワークなしでローカルからSHA256照合つきに探す`_find_skkjisyo`系3関数と、それを使う`fulldict_db` fixtureを新設。生成辞書は0444のまま（CR-01遵守）
- 辞書パスを差し替えられる`sekka_session_factory`ファクトリfixtureを新設。既存`isolated_fcitx5`/`sekka_session`/`mini_dict_db`の本体には一切触れず、`SekkaSession`データクラスへ既定値つきフィールド（`proc`/`dict_path`/`log_path`）を追加しただけで既存呼び出しは無変更のまま通った
- `e2e/test_dict_load.py`を新設し、フル辞書ロード→`Nihongo`変換のトレーサテストを1本追加（SC1・FR-005の実機末端検証）
- `-DSEKKA_BUILD_DICT=ON`を明示した新規ビルドディレクトリから`master-dict.db`を生成する`cmake_master_dict` fixtureを新設し、CMake生成物での変換成立と`cmake --install`後の読み取り専用性（FR-015の同梱側）を1本のテストで固めた
- 既存のミニ辞書E2E 66件が期待値無変更で全件緑であることを確認

## Task Commits

Each task was committed atomically:

1. **Task 1: フル辞書を隔離fcitx5に載せて`Nihongo`を1回だけ末端まで通す** - `79ce35a` (feat)
2. **Task 2: SC1 — `-DSEKKA_BUILD_DICT=ON`のCMakeビルドが生成した辞書で変換が成立することを固める** - `397ae66` (feat)

## Files Created/Modified
- `e2e/pytest.ini` - `fulldict`マーカーを追加（D-81/D-83）
- `e2e/conftest.py` - `_expected_skkjisyo_sha256`/`_skkjisyo_candidates`/`_find_skkjisyo`、`fulldict_db`/`cmake_master_dict`/`sekka_session_factory` fixture、`SekkaSession`への既定値つきフィールド追加
- `e2e/test_dict_load.py` - SC1のトレーサ2本（sekka-dict-tool直接生成経路・CMakeビルド生成物経路）

## Decisions Made
- フル辞書fixture連鎖は既存のミニ辞書連鎖と別名で新設し本体には触れない（D-77継承）
- 期待SHA256はCMakeファイルから読み、テスト側への直書きを避けた（D-79）
- `cmake_master_dict`のクリーン再現は`git worktree`を切らず新規ビルドディレクトリで代替した（Claude's Discretion）
- FR-005/FR-015は shared-idゲートにより本プランではCompleteへ書き戻さなかった（03-04/03-06待ち）

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] `cmake --install`がaddon未ビルドで失敗していたのを、`sekka-module`も明示的にビルドする形に修正**
- **Found during:** Task 2（SC1のinstall後権限検証）
- **Issue:** `cmake_master_dict` fixtureは`sekka-dict`ターゲットのみビルドしていたため、テスト関数側の`cmake --install <build_dir>`がCOMPONENT指定のないinstall()ルールを全件対象にした際、未ビルドの`sekka-module`（addon本体、`src/cmake_install.cmake`）のファイル欠落で失敗した。これは「CMake統合の問題」ではなく「テストのビルド範囲の狭さ」に起因する偽陽性であり、D-78が避けたい取り違えそのものだった
- **Fix:** `cmake_master_dict`のビルドコマンドに`--target sekka-module`を追加し、`sekka-dict`と併せてビルドするようにした
- **Files modified:** e2e/conftest.py
- **Verification:** `pytest test_dict_load.py -ra -q` で2本とも緑（修正前は2本目が`cmake --install`のFATALで失敗）
- **Committed in:** `397ae66`（Task 2コミット）

---

**Total deviations:** 1 auto-fixed（Rule 1: ブロッキングバグの修正）
**Impact on plan:** SC1の検証意図（CMake生成物が実際にロード・変換・installできること）を満たすために必要な修正であり、スコープ外の変更は無い。

## Issues Encountered
None

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- `fulldict_db`/`cmake_master_dict`/`sekka_session_factory`が以降のプラン（03-02〜03-06）から利用可能な形で揃った。あいまい検索（SC-007）・遅延（SC-001）・辞書障害（D-90）のE2Eは`sekka_session_factory`を経由するだけで書ける
- 既存のミニ辞書E2E 66件は無傷のまま維持されている
- FR-005/FR-015のCompleteへの書き戻しは03-04/03-06の完了後にshared-idゲートが自動で許可する

---
*Phase: 03-dictionary-fuzzy-search*
*Completed: 2026-09-23*

## Self-Check: PASSED

- FOUND: e2e/test_dict_load.py
- FOUND: e2e/pytest.ini
- FOUND: e2e/conftest.py
- FOUND commit: 79ce35a
- FOUND commit: 397ae66
