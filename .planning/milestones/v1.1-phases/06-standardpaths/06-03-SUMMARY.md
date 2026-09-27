---
phase: 06-standardpaths
plan: 03
subsystem: dictionary-path-resolution
tags: [fcitx5, standardpaths, gtest, configuration, i18n, tooltip]

requires:
  - phase: 06-standardpaths
    provides: "06-01/06-02のresolveMasterDictionaryCandidates/walkDictionaryCandidatesパイプラインと探索場所要約・通知束化"
provides:
  - "DictionaryPathの既定値を空文字列にし、v1.0の旧既定値(kLegacyDefaultDictionaryPath)は比較専用の定数として分離した(D-121/D-123/PATH-01)"
  - "旧既定値と完全一致する値だけをメモリ上で空へ読み替えるapplyLegacyDictionaryPathDefault()と、設定ファイルへ書き戻さない契約(D-122)"
  - "設定読み込みの唯一の入口readSekkaConfig()(コンストラクタ・reloadConfig()の両方から呼ばれ、setConfig()もreloadConfig()経由で通る。PATH-05/PATH-07)"
  - "DictionaryPath/UserDictionaryPathへのToolTipAnnotationと日本語訳(D-128)"
affects: [06-04, 07-verification-docs]

actuals:
  tokens: 6287
  tasks: 2
  commits: 3
  plan_head_before: fc55032acb0024dbcb69ba4b9492d25daa5f96f7

tech-stack:
  added: []
  patterns:
    - "設定ファイルを読み込む全経路(起動時のコンストラクタ・ReloadAddonConfigのreloadConfig())を1つのreadSekkaConfig()関数に寄せ、旧既定値の読み替えを漏れなく効かせる(06-RESEARCH.md Pattern 3)"
    - "後方互換の値の読み替えは、比較専用の定数(kLegacyDefaultDictionaryPath)+完全一致の判定関数(isLegacyDefaultDictionaryPath)+メモリ上だけの書き換え関数(applyLegacyDictionaryPathDefault)の3点に分離し、設定ファイルへの書き戻しを一切行わない"

key-files:
  created:
    - fcitx5-sekka/test/config_test.cpp
    - .planning/phases/06-standardpaths/red-evidence/06-03-task1-red-1.json
    - .planning/phases/06-standardpaths/red-evidence/06-03-task1-ctest-raw.txt
  modified:
    - fcitx5-sekka/src/sekkaconfig.h
    - fcitx5-sekka/test/CMakeLists.txt
    - fcitx5-sekka/src/sekka.cpp
    - fcitx5-sekka/po/ja.po

key-decisions:
  - "旧既定値の文字列リテラルはfcitx5-sekka/srcの中でkLegacyDefaultDictionaryPathの定義1行にだけ置き、他の箇所は定数名でのみ参照する(D-123)。ソースassertionでgrepの出現数を1回に固定した"
  - "isLegacyDefaultDictionaryPathは正規化を一切行わない完全一致のみ(D-121)。末尾スラッシュ・前後の空白・二重スラッシュ・別prefix・接尾辞・大文字違い・空文字列の8パターンをNearMissPathsAreKeptで固定し、どれも読み替えられないことを確認した"
  - "readSekkaConfig()はfcitx::readAsIniの呼び出しをsekka.cpp内で1箇所に集約する。コンストラクタとreloadConfig()の両方をこの関数経由にし、setConfig()は変更せずreloadConfig()を呼ぶ既存経路のまま(D-122の全経路要件)"

patterns-established:
  - "後方互換の既定値読み替えを、比較定数・判定関数・書き換え関数の3点セットで表現し、設定ファイルへの書き戻しをしないことをソースassertionで機械的に固定するパターン"

requirements-completed: [PATH-01, PATH-05, PATH-07]

coverage:
  - id: D1
    description: "DictionaryPathの既定値が空文字列になり、kLegacyDefaultDictionaryPath(旧既定値)とは別の定数として分離されている。fcitx5-sekka/srcの中で旧既定値の文字列が現れるのは定数の定義1行だけ(D-121/D-123/PATH-01)"
    requirement: "PATH-01"
    verification:
      - kind: unit
        ref: "fcitx5-sekka/test/config_test.cpp#SekkaConfigTest.DictionaryPathDefaultsToEmptyAndDiffersFromTheLegacyPath"
        status: pass
      - kind: other
        ref: "grep -rn '/usr/share/fcitx5/sekka/master-dict.db' fcitx5-sekka/src が1件のみでkLegacyDefaultDictionaryPathの定義行と一致"
        status: pass
    human_judgment: false
  - id: D2
    description: "DictionaryPathの値が旧既定値と完全一致するときだけ空として読み替えられる。近似パス(末尾スラッシュ・空白・二重スラッシュ・別prefix・接尾辞・大文字違い・空文字列)は読み替えられず、そのまま明示指定として残る(D-121/PATH-05)"
    requirement: "PATH-05"
    verification:
      - kind: unit
        ref: "fcitx5-sekka/test/config_test.cpp#SekkaConfigTest.LegacyDefaultIsReadAsEmpty"
        status: pass
      - kind: unit
        ref: "fcitx5-sekka/test/config_test.cpp#SekkaConfigTest.NearMissPathsAreKept"
        status: pass
      - kind: unit
        ref: "fcitx5-sekka/test/config_test.cpp#SekkaConfigTest.ApplyingTwiceIsANoOp"
        status: pass
    human_judgment: false
  - id: D3
    description: "旧既定値の読み替えはconfig_のメモリ上だけに行われ、sekka.confへは書き戻されない。読み替え後に保存すると空文字列が書かれる(D-122)"
    verification:
      - kind: unit
        ref: "fcitx5-sekka/test/config_test.cpp#SekkaConfigTest.LegacyMappingIsSavedAsEmptyOnTheNextSave"
        status: pass
      - kind: other
        ref: "sekka.cpp内でsafeSaveAsIniの呼び出しがsetConfig()の既存1箇所のままであることをソースassertionで固定"
        status: pass
    human_judgment: false
  - id: D4
    description: "設定ファイルからconfig_を作り直す入口がreadSekkaConfig()の1関数に集約され、fcitx::readAsIniの呼び出しがsekka.cpp内で1箇所になった。コンストラクタ(openDictionaries()より前)とreloadConfig()の両方がreadSekkaConfig(config_)を呼ぶ(D-122の全経路要件、06-RESEARCH.md Pitfall 3)"
    verification:
      - kind: other
        ref: "sed+grepによるソースassertion: readAsIni呼び出し1箇所、readSekkaConfig(config_)呼び出し2箇所(コンストラクタ・reloadConfig())、コンストラクタ内でreadSekkaConfigがopenDictionaries()より前"
        status: pass
    human_judgment: false
  - id: D5
    description: "DictionaryPath/UserDictionaryPathの両方にToolTipAnnotationが付き、空欄の意味を説明する。ラベル(Dictionary path/User dictionary path)とTriggerKeyは変更されていない(D-128)"
    requirement: "PATH-01"
    verification:
      - kind: unit
        ref: "fcitx5-sekka/test/config_test.cpp#SekkaConfigTest.PathOptionsHaveTooltipsAndKeepTheirLabels"
        status: pass
    human_judgment: false
  - id: D6
    description: "po/ja.poに2本のツールチップ訳が追加され、msgfmt -cとxgettext+msgcmpが通る(ソースの全msgidがja.poに揃っている)"
    verification:
      - kind: other
        ref: "msgfmt -c -o /dev/null fcitx5-sekka/po/ja.po && xgettext + msgcmp fcitx5-sekka/po/ja.po"
        status: pass
    human_judgment: false
  - id: D7
    description: "フルビルド(-Werror)・install・workflow.test_commandの3層(cargo test 313+19・ctest 60/60・pytest 116 passed+1 pre-existing xfail)がすべて緑。既存E2E(test_config_dictionary_path.py 4本・test_dict_error_notification.py 6本・test_dict_error_e2e.py 2本・test_addon_registration.py 5本)は無改変のまま緑"
    verification:
      - kind: other
        ref: "cmake --build && cmake --install (フルビルド、-Werror込み)"
        status: pass
      - kind: e2e
        ref: "e2e/test_config_dictionary_path.py (4 tests, unmodified)"
        status: pass
      - kind: e2e
        ref: "e2e/test_dict_error_notification.py (6 tests, unmodified)"
        status: pass
      - kind: e2e
        ref: "e2e/test_dict_error_e2e.py (2 tests, unmodified)"
        status: pass
    human_judgment: false
  - id: D8
    description: "PATH-05(旧既定値がsekka.confに残る環境での探索切り替え)とPATH-07(設定UIでDictionaryPathを空にして保存すると再起動なしで探索へ切り替わる)は、本プランでは単体テストとソースassertionのみで固定しており、実fcitx5(隔離dbus環境)のE2Eでは確かめていない"
    requirement: "PATH-07"
    human_judgment: true
    rationale: "e2e/conftest.pyのDictionaryPath/UserDictionaryPathは常に明示指定パスを書くため(06-RESEARCH.md Open Question 5)、既存E2Eは探索・読み替え経路を一切exerciseしない。Phase 7のTEST-01隔離ハーネスでsekka.confに旧既定値または空を書く分岐を追加すれば実機で確認できる(下記Next Phase Readiness参照)"

duration: 単一セッション
completed: 2026-09-27
status: complete
---

# Phase 6 Plan 3: DictionaryPath既定値の空文字化と旧既定値の読み替え、パスツールチップ Summary

**`DictionaryPath` の既定値を空文字列にし、v1.0の旧固定パスと完全一致する値だけをメモリ上で空へ読み替える機構（`sekka.conf` へは書き戻さない）を、設定読み込みの唯一の入口 `readSekkaConfig()` に集約して起動時・`reloadConfig()`・`setConfig()` の全経路に配線し、2つのパス項目にツールチップと日本語訳を付けた。**

## Performance

- **Duration:** 単一セッション
- **Started:** 2026-09-26 (dispatch)
- **Completed:** 2026-09-27
- **Tasks:** 2
- **Files modified:** 7 (3 created, 4 modified)

## Accomplishments

- Task 1 (TDD): `sekkaconfig.h` に `kLegacyDefaultDictionaryPath`（旧既定値、比較専用の定数）・`isLegacyDefaultDictionaryPath()`（完全一致のみ）・`applyLegacyDictionaryPathDefault()`（メモリ上だけの読み替え）を追加し、`dictionaryPath`/`userDictionaryPath` を `fcitx::OptionWithAnnotation<std::string, fcitx::ToolTipAnnotation>` にしてツールチップを付けた。`DictionaryPath` の既定値を旧固定パスから空文字列へ変更（`UserDictionaryPath` は既に空だった）。`config_test.cpp` に `SekkaConfigTest` 7本を RED→GREEN の TDD サイクルで追加し、`gsd-tools check tdd-red-evidence` で `RED_EVIDENCE_OK` を確認した
- Task 2: `sekka.cpp` の無名名前空間に `readSekkaConfig(SekkaConfig&)` を新設し、`fcitx::readAsIni` → `applyLegacyDictionaryPathDefault` → 該当時のみ `FCITX_INFO` ログの順で処理する唯一の入口にした。`SekkaEngine::SekkaEngine`（`openDictionaries()` より前）と `reloadConfig()` の両方をこの関数経由に置き換え、`sekka.cpp` 内の `fcitx::readAsIni` 呼び出しを1箇所に集約した。`setConfig()` は変更せず、既存どおり `reloadConfig()` を呼ぶ（保存呼び出しは `setConfig()` の既存1箇所のまま、D-122の書き戻し禁止を維持）。`po/ja.po` に2本のツールチップ訳を追加し、`msgfmt -c` と `xgettext`+`msgcmp` を通した
- フルビルド（`-Werror`）・`cmake --install`・`workflow.test_command` の3層（`cargo test` 313+19 passed、`ctest` 60/60、`pytest` 116 passed + 1 pre-existing xfail）がすべて緑。既存 E2E（`test_config_dictionary_path.py` 4本・`test_dict_error_notification.py` 6本・`test_dict_error_e2e.py` 2本・`test_addon_registration.py` 5本）は無改変のまま緑

## Task Commits

TDDタスク（Task 1）はRED→GREENの2コミット、Task 2は通常の1コミット:

1. **Task 1 RED: `SekkaConfigTest` を先に書く** - `3c93ecd` (test)
2. **Task 1 GREEN: `kLegacyDefaultDictionaryPath`/判定/読み替え/ツールチップを実装** - `804854a` (feat)
3. **Task 2: `readSekkaConfig()` への集約と `po/ja.po` の訳追加** - `5d3624e` (feat)

REFACTORコミットはなし（両GREEN実装がそのまま最終形で、明確な改善余地が無かったため）。

## Files Created/Modified

- `fcitx5-sekka/src/sekkaconfig.h` - `DictionaryPath` の既定値を空文字列へ変更、`kLegacyDefaultDictionaryPath`/`isLegacyDefaultDictionaryPath`/`applyLegacyDictionaryPathDefault` を追加、2つのパス項目に `ToolTipAnnotation` を付加
- `fcitx5-sekka/test/config_test.cpp` - `SekkaConfigTest`（D-121〜D-123の読み替え・近似パスの非読み替え・冪等性・保存時の空・D-128のツールチップとラベル不変を検証する7本）
- `fcitx5-sekka/test/CMakeLists.txt` - `config_test.cpp` の登録
- `fcitx5-sekka/src/sekka.cpp` - 無名名前空間の `readSekkaConfig()` 新設、コンストラクタと `reloadConfig()` からの呼び出しへの置き換え
- `fcitx5-sekka/po/ja.po` - `DictionaryPath`/`UserDictionaryPath` のツールチップの日本語訳2本
- `.planning/phases/06-standardpaths/red-evidence/06-03-task1-red-1.json` / `06-03-task1-ctest-raw.txt` - Task 1 RED フェーズの証跡

## Decisions Made

- 旧既定値の文字列リテラルは `kLegacyDefaultDictionaryPath` の定義1行にのみ置き、他の参照はすべて定数名経由にした（D-123）。ソースassertionで `fcitx5-sekka/src` 内の出現数を1回に固定
- `isLegacyDefaultDictionaryPath` は正規化を一切行わない完全一致のみとし、8種類の近似パス（末尾スラッシュ・前後空白・二重スラッシュ・別prefix・接尾辞・大文字違い・空文字列）が読み替えられないことをテストで固定した（D-121）
- 設定ファイルからの再構築経路を `readSekkaConfig()` 1関数に集約し、コンストラクタと `reloadConfig()` の両方をこれ経由にした。`setConfig()` は変更せず、既存の `reloadConfig()` 呼び出し経由でこの関数の恩恵を受ける（D-122の「起動時・reloadConfig()・setConfig()の全経路」要件を、実装上ユニークな2つの入口に集約する形で満たす）

## Deviations from Plan

None - plan executed exactly as written。ただし `<objective>` が明示的に依頼していた実測観測（下記）は計画どおり実施し、以下に記録する。

## Issues Encountered

None.

### 実測観測（`<objective>` の D-121 前提の補足に対する回答）

- **`LegacyMappingIsSavedAsEmptyOnTheNextSave` での `writeAsIni` 実測結果:** この開発機の fcitx5 5.1.16 は、既定値のまま保存された `DictionaryPath` を **アクティブな `DictionaryPath=` 行として書く**（`# `でコメント化しない）。`RecordProperty("DictionaryPathLineInWrittenIni", "DictionaryPath=")` で固定した。これは 06-RESEARCH.md Pitfall 4 が指摘した「新しい fcitx5 の master ブランチでは `setImplicit`/`isImplicit` によりコメント化される」という訂正と、planner の補足「本開発機の 5.1.16 にはこの仕組みが無い（`rawconfig.h` に `setImplicit`/`isImplicit` が存在せず、`libFcitx5Config.so.5.1.16` のシンボルにも無い）」のうち、**後者（5.1.16 には仕組みが無い）が実物と一致**した。したがって D-121〜D-123 の読み替え機構は、この開発機の 5.1.16 環境では「設定UI経由の保存でも旧既定値がアクティブな値として残り得る」という、より頻繁に発動するケースに対して有効に働く
- **`dumpDescription` の木の実際の形:** `SekkaConfig/DictionaryPath/Tooltip`・`SekkaConfig/DictionaryPath/Description`・`SekkaConfig/UserDictionaryPath/Tooltip`・`SekkaConfig/UserDictionaryPath/Description`・`SekkaConfig/TriggerKey/Tooltip`（null）のいずれも `<interfaces>` に書かれた想定どおりの形で、パス調整は不要だった

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Phase 6 の残り（06-04: ユーザー辞書の既定パス）に、本プランの `readSekkaConfig()` と `kLegacyDefaultDictionaryPath`/`applyLegacyDictionaryPathDefault` がそのまま使える
- 既存 E2E（`test_config_dictionary_path.py` 4本・`test_dict_error_notification.py` 6本・`test_dict_error_e2e.py` 2本・`test_addon_registration.py` 5本）は無改変のまま緑
- **Phase 7 への申し送り（`<output>` 必須事項）:**
  - PATH-05（`sekka.conf` に旧既定値がある環境で起動すると探索で辞書が読まれ、`GetConfig` が空欄を返す）と PATH-07（設定UIで `DictionaryPath` を消去して保存すると再起動なしで探索へ切り替わる）は、本フェーズでは `SekkaConfigTest` の単体テストとソースassertionのみで固定しており、実 fcitx5 の E2E では確かめていない。`e2e/conftest.py` の `_write_sekka_conf()` は常に `DictionaryPath`/`UserDictionaryPath` を明示的な非空値として書くため、既存 E2E は探索・読み替え経路を一切 exercise しない（06-RESEARCH.md Open Question 5）
  - TEST-01 の隔離ハーネス（`e2e/conftest.py` の `fcitx5_launcher`/`_write_sekka_conf()`）に、旧既定値または空文字列を書く分岐を追加すれば、この2つの要件を実機で確認できる
  - 上記の実測観測（`writeAsIni` がアクティブな行を書くこと、`dumpDescription` の木の形）はいずれも想定と一致し、追加の設計変更は不要

## Self-Check: PASSED

- `fcitx5-sekka/test/config_test.cpp` — FOUND
- `fcitx5-sekka/src/sekkaconfig.h` — FOUND
- `fcitx5-sekka/src/sekka.cpp` — FOUND
- `fcitx5-sekka/po/ja.po` — FOUND
- `.planning/phases/06-standardpaths/red-evidence/06-03-task1-red-1.json` — FOUND
- `.planning/phases/06-standardpaths/red-evidence/06-03-task1-ctest-raw.txt` — FOUND
- commit `3c93ecd` (test) — FOUND in `git log --oneline --all`
- commit `804854a` (feat) — FOUND in `git log --oneline --all`
- commit `5d3624e` (feat) — FOUND in `git log --oneline --all`
- `ctest -R 'SekkaConfigTest\.'` — 7/7 passed
- Full three-layer `workflow.test_command` (`cargo test` / `ctest` / `pytest`) — all green (313+19 cargo, 60/60 ctest, 116 passed + 1 pre-existing xfail pytest)
- `msgfmt -c` on `po/ja.po` — passed; `xgettext` + `msgcmp` — no missing/orphaned msgid
- Source assertions (legacy path literal count=1, readAsIni call count=1, readSekkaConfig(config_) call count=2, constructor ordering, safeSaveAsIni call count=1) — all passed

## TDD Gate Compliance

- Task 1 (`tdd="true"`): RED commit `3c93ecd` (`test(06-03): ...`) precedes GREEN commit `804854a` (`feat(06-03): ...`). RED evidence verified via `gsd-tools check tdd-red-evidence` as `RED_EVIDENCE_OK` (target test `SekkaConfigTest.DictionaryPathDefaultsToEmptyAndDiffersFromTheLegacyPath`, exit 8, 5/7 failing on real assertions). No REFACTOR commit — GREEN implementation required no further cleanup.

---
*Phase: 06-standardpaths*
*Completed: 2026-09-27*
