---
phase: 05-fcitx5
plan: 02
subsystem: fcitx5-integration
tags: [fcitx5, dbus, controller1, distribution-metadata, addon-dependencies, cmake, dictionary-path]

# Dependency graph
requires:
  - phase: 05-01
    provides: "SekkaEngine::getConfig()/setConfig()（AddonInstanceのoverride）と e2e/dbus_helpers.pyのController1ヘルパー（get_config/set_config/available_input_methods/get_addons_v2/config_option_types）"
provides:
  - "sekka.conf.in の Configurable=True（入力メソッド側）とアイコン指定削除（D-107①④）"
  - "sekka-addon.conf.in.in の [Addon/Dependencies] 0=core（D-107②）"
  - "未置換プレースホルダを install していた fcitx5-sekka/data/dictionary_list.in とその install ルールの削除（D-107③）"
  - "e2e/dbus_helpers.py の SEKKA_IM_URI 修正（fcitx://config/im/ → fcitx://config/inputmethod/）"
  - "e2e/test_addon_registration.py（FR-008、5テスト）"
  - "e2e/test_config_dictionary_path.py（FR-004、4テスト）"
affects: [05-04, 05-05, 05-06]

# Actuals (#2632)
actuals:
  tokens: 5524
  tasks: 2
  commits: 2

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "GetAddonsV2の末尾2つのas配列のうち、添字-2（後ろから2番目）が必須依存（[Addon/Dependencies]由来）、添字-1が任意依存（[Addon/OptionalDependencies]由来）。unicode/clipboardの実測で確定（RESEARCH.md A1の決着）"
    - "fcitx5の設定URIプレフィックスは fcitx://config/inputmethod/ であり fcitx://config/im/ ではない（libdbus.soの文字列テーブルで確認）"

key-files:
  created:
    - e2e/test_addon_registration.py
    - e2e/test_config_dictionary_path.py
  modified:
    - fcitx5-sekka/src/sekka.conf.in
    - fcitx5-sekka/src/sekka-addon.conf.in.in
    - fcitx5-sekka/CMakeLists.txt
    - e2e/dbus_helpers.py
  deleted:
    - fcitx5-sekka/data/dictionary_list.in

key-decisions:
  - "[Addon/Dependencies] はバージョン無しの0=coreで解決した。既存E2E（91件、fulldict除く）が無改変で全緑のまま通ったため、fcitx5-skkと同じバージョン付き書式（@Fcitx5Core_VERSION@）への切り替えは不要だった"
  - "GetAddonsV2の末尾2配列のうち、必須依存側は添字-2（後ろから2番目）と実測で確定した。unicode行は[Addon/Dependencies] 0=core:5.1.19 / [Addon/OptionalDependencies] 0=clipboard を持ち、実測値 ('unicode', ..., ['core'], ['clipboard']) の1つ目（-2側）にだけcoreが現れる。clipboard行（任意依存のみ）ではどちらの配列にもcoreが現れず、この非対称からsekka行の必須依存側を確定した"
  - "AvailableInputMethodsのアイコン列（4番目）の実測値は空文字列''だった。fcitx5はIcon=を省略しても既定のアイコン名を補わない（D-107④の未実測点が決着）"
  - "e2e/dbus_helpers.pyのSEKKA_IM_URIを fcitx://config/im/sekka から fcitx://config/inputmethod/sekka へ修正した（Deviations参照）"

patterns-established:
  - "配布メタデータの正しさは.in/.in.inのテキスト差分ではなく、install後の実ファイルとD-Busの実測値の両方で確認する（.inのテキストが正しくてもconfigure_fileの変換漏れやfcitx5側の未検証URIプレフィックスで壊れうるため）"

requirements-completed: [FR-004, FR-008]

coverage:
  - id: D1
    description: "sekka.conf.inにConfigurable=Trueを追加しIcon=fcitx-sekka（実体の無いアイコン）を削除、sekka-addon.conf.in.inに[Addon/Dependencies] 0=coreを追加、未置換プレースホルダを配布していたdictionary_list.inとそのinstallルールを削除"
    requirement: "FR-008"
    verification:
      - kind: other
        ref: "grep -q '^Configurable=True$' fcitx5-sekka/src/sekka.conf.in && grep -c '^Icon=' == 0 && grep -qF '[Addon/Dependencies]' fcitx5-sekka/src/sekka-addon.conf.in.in && test ! -e fcitx5-sekka/data/dictionary_list.in"
        status: pass
      - kind: other
        ref: "cmake --install後の $SEKKA_PREFIX/share/fcitx5/inputmethod/sekka.conf に Configurable=True、addon/sekka.conf に [Addon/Dependencies]、share/fcitx5/sekka/dictionary_list が不在、install ツリー全体に @FCITX_INSTALL_PKGDATADIR@ の未置換残留なし"
        status: pass
    human_judgment: false
  - id: D2
    description: "AvailableInputMethods/GetAddonsV2/両URIのGetConfigでsekkaの登録状態を実測固定（FR-008: 設定可能フラグ・アイコン列・core依存・入力メソッドURIとアドオンURIの一致・冪等性・ロード前後一致）"
    requirement: "FR-008"
    verification:
      - kind: e2e
        ref: "e2e/test_addon_registration.py#test_入力メソッド一覧のsekka行が設定可能フラグを立てている"
        status: pass
      - kind: e2e
        ref: "e2e/test_addon_registration.py#test_入力メソッドURIとアドオンURIが同じ設定を返す"
        status: pass
      - kind: e2e
        ref: "e2e/test_addon_registration.py#test_アドオン一覧のsekka行にcore依存が現れる"
        status: pass
      - kind: e2e
        ref: "e2e/test_addon_registration.py#test_同じ値でSetConfigを2回呼んでも登録情報が変わらない"
        status: pass
      - kind: e2e
        ref: "e2e/test_addon_registration.py#test_アドオンがロードされる前と変換後で入力メソッド一覧が一致する"
        status: pass
    human_judgment: false
  - id: D3
    description: "辞書パスの差し替えがfcitx5再起動なしに候補列へ現れ、差し替え直前の未コミット語が失われず、書き込み可能パスの拒否は既存どおり（FR-004、D-106の核心）"
    requirement: "FR-004"
    verification:
      - kind: e2e
        ref: "e2e/test_config_dictionary_path.py#test_GetConfigが現在の辞書パスを返しSetConfigで読み戻せる"
        status: pass
      - kind: e2e
        ref: "e2e/test_config_dictionary_path.py#test_辞書パスを差し替えると新しい辞書だけが持つ語が候補列に現れる"
        status: pass
      - kind: e2e
        ref: "e2e/test_config_dictionary_path.py#test_辞書パスの差し替え直前に変換していた語は失われずコミットされる"
        status: pass
      - kind: e2e
        ref: "e2e/test_config_dictionary_path.py#test_書き込み可能な辞書パスを設定してもロードは拒否され入力は止まらない"
        status: pass
    human_judgment: false
  - id: D4
    description: "既存E2E（fulldict除く91件→104件全体、cargo test 19件、ctest 26件）が無改変で全緑（依存セクション追加・IM URI修正がsekkaアドオンのロードや既存経路を壊していない）"
    verification:
      - kind: integration
        ref: "pytest -m \"not fulldict\" (e2e/)"
        status: pass
      - kind: integration
        ref: "pytest (e2e/ 全体、fulldict含む)"
        status: pass
      - kind: unit
        ref: "cargo test (libsekka)"
        status: pass
      - kind: integration
        ref: "ctest --test-dir fcitx5-sekka/build"
        status: pass
    human_judgment: false

duration: 単一セッション
completed: 2026-09-26
status: complete
---

# Phase 05 Plan 2: fcitx5配布メタデータの是正と辞書パス設定の候補列到達を実測固定 Summary

**`sekka.conf.in`/`sekka-addon.conf.in.in`/`CMakeLists.txt`のD-107配布メタデータ4点を修正し、`AvailableInputMethods`/`GetAddonsV2`/両URIの`GetConfig`の実測でFR-008を、辞書パス差し替えが再起動なしに候補列へ現れることの実測でFR-004を固定した。過程で`e2e/dbus_helpers.py`の`SEKKA_IM_URI`が誤ったURIプレフィックス（`config/im/`）を使っていたバグを発見・修正した**

## Performance

- **Duration:** 単一セッション
- **Completed:** 2026-09-26
- **Tasks:** 2/2
- **Files modified:** 4（+新規2、-1削除）

## Accomplishments

- `fcitx5-sekka/src/sekka.conf.in`に`Configurable=True`を追加し、実体の無い`Icon=fcitx-sekka`を削除した（D-107①④）
- `fcitx5-sekka/src/sekka-addon.conf.in.in`に`[Addon/Dependencies] 0=core`を追加し、バージョン無し書式のまま`GetAddonsV2`でcore依存が実測できることを確認した（D-107②）
- `fcitx5-sekka/data/dictionary_list.in`（`@FCITX_INSTALL_PKGDATADIR@`が未置換のまま配布されていたファイル）と、それを install していた`fcitx5-sekka/CMakeLists.txt`のルール・コメント参照を削除した（D-107③）
- `e2e/test_addon_registration.py`（5テスト）でFR-008を実測固定: 設定可能フラグ、アイコン列の実測値、両URIの`GetConfig`一致、`GetAddonsV2`の依存配列、冪等性、ロード前後の一致
- `e2e/test_config_dictionary_path.py`（4テスト）でFR-004を実測固定: `GetConfig`/`SetConfig`往復、辞書パス差し替えが候補列に現れること（D-106の核心）、差し替え直前の未コミット語のコミット（D-15）、書き込み可能パスの拒否（回帰）
- 実装過程で`e2e/dbus_helpers.py`の`SEKKA_IM_URI`が実際のfcitx5が認識するURIプレフィックスと異なっていたバグを発見・修正した（詳細はDeviations参照）

## Task Commits

Each task was committed atomically:

1. **Task 1（配布メタデータ4点の是正とFR-008の実測固定）:** `c71b3de` feat(05-02): fix distribution metadata and wire sekka into fcitx5's addon registry (D-107/FR-008)
2. **Task 2（辞書パス差し替えの候補列到達）:** `3c5207a` test(05-02): verify dictionary path swap reaches candidate list without restart (D-106/FR-004)

**Plan metadata:** (このコミット)

## Files Created/Modified

- `fcitx5-sekka/src/sekka.conf.in` - `Configurable=True`追加、`Icon=fcitx-sekka`削除
- `fcitx5-sekka/src/sekka-addon.conf.in.in` - `[Addon/Dependencies] 0=core`追加
- `fcitx5-sekka/CMakeLists.txt` - 未置換プレースホルダのinstallルール削除、D-62コメントの参照更新
- `fcitx5-sekka/data/dictionary_list.in` - 削除（C++側は一度も読まないファイル）
- `e2e/dbus_helpers.py` - `SEKKA_IM_URI`を正しいURIプレフィックスへ修正
- `e2e/test_addon_registration.py` - 新規、5テスト（FR-008）
- `e2e/test_config_dictionary_path.py` - 新規、4テスト（FR-004）

## Decisions Made

- `[Addon/Dependencies]`はバージョン無し`0=core`で解決した。既存E2E（fulldict除く91件）が無改変で全緑のまま通ったため、fcitx5-skkと同じバージョン付き書式への切り替えは不要と判断した
- `GetAddonsV2`の末尾2つの`as`配列のうち、必須依存側は添字`-2`（後ろから2番目）と実測で確定した（`unicode`/`clipboard`の対比。詳細はDeviations/coverage参照）
- `AvailableInputMethods`のアイコン列の実測値は空文字列`''`。fcitx5は`Icon=`省略時に既定のアイコン名を補わない
- `e2e/dbus_helpers.py`の`SEKKA_IM_URI`を修正した（Deviations参照）

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] `e2e/dbus_helpers.py`の`SEKKA_IM_URI`が誤ったURIプレフィックスを使っていた**
- **Found during:** Task 1（`test_入力メソッドURIとアドオンURIが同じ設定を返す`を書いている最中。`Configurable=True`を追加し実測環境が整った後もなお`GetConfig("fcitx://config/im/sekka")`が`Configuration does not exist.`を返し続けた）
- **Issue:** `SEKKA_IM_URI`が`"fcitx://config/im/sekka"`と定義されていたが、実際のfcitx5（`libdbus.so`の文字列テーブルをこのセッションで直接確認）が認識するプレフィックスは`fcitx://config/inputmethod/`であり、`config/im/`は3種の既知プレフィックス（`fcitx://config/inputmethod/` / `fcitx://config/addon/` / `fcitx://config/global`）のどれにも一致しない。一致しないURIはカテゴリ判定に失敗し、`Configurable`フラグの有無に関わらず常に`Configuration does not exist.`を返す。05-01ではこのURIが「例外を投げる」ことしか確認しておらず（`Configurable=True`が無かったため、正しいプレフィックスでも誤ったプレフィックスでも同じエラーになり、区別できなかった）、本プランで`Configurable=True`を追加して初めて誤りが顕在化した
- **Fix:** `SEKKA_IM_URI`を`"fcitx://config/inputmethod/sekka"`へ修正
- **Files modified:** `e2e/dbus_helpers.py`
- **Verification:** 修正後、`get_config(conn, SEKKA_IM_URI)`が例外を投げず、アドオンURIと同じオプション名集合（`DictionaryPath`/`UserDictionaryPath`/`TriggerKey`）を返すことを確認。`e2e/test_addon_registration.py`の5テストと既存E2E全体（fulldict含む104件、cargo test 19件、ctest 26件）が緑
- **Committed in:** `c71b3de`

---

**Total deviations:** 1 auto-fixed（Rule 1）
**Impact on plan:** FR-008の核心（両URIから同じ設定が読めること）を実際に検証するために必須の修正だった。スコープ拡大ではなく、05-01で見えていなかった既存バグの是正。

## Issues Encountered

None（Deviationsとして記録した1件に集約）

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- FR-008（登録・表示）とFR-004（辞書パス設定）が端から端まで実測固定され、05-04/05-05/05-06が同じ`Controller1`ヘルパー・同じ`GetAddonsV2`/`AvailableInputMethods`パターンをそのまま再利用できる
- `[Addon/Dependencies]`はバージョン無し`0=core`で解決した。05-05が同じファイルへ`[Addon/OptionalDependencies]`と`find_package(Fcitx5ModuleNotifications ...)`を追加する際、この書式方針をそのまま踏襲できる
- `GetAddonsV2`の末尾2配列の意味（必須依存=添字-2、任意依存=添字-1）が実測で確定した。05-05が任意依存側（`notifications`）を見るときにそのまま使える
- `AvailableInputMethods`のアイコン列の実測値は空文字列（D-107④の未実測点が決着）
- `.planning/codebase/CONCERNS.md`の「Configuration APIs Not Implemented」はまだ古い状態のまま（実態への更新は05-06が行う予定どおり、本プランでは変更していない）
- FR-004/FR-008はこのプランの他に05-04/05-06も宣言しているため、shared-idゲート（`requirements.ready-ids`）により本プランでは`requirements.mark-complete`が実行されない見込み（両方の宣言元プランが完了するまでPendingのまま）

## Self-Check: PASSED

- FOUND: e2e/test_addon_registration.py
- FOUND: e2e/test_config_dictionary_path.py
- FOUND: fcitx5-sekka/src/sekka.conf.in (Configurable=True present, Icon= absent)
- FOUND: fcitx5-sekka/src/sekka-addon.conf.in.in ([Addon/Dependencies] 0=core present)
- MISSING (intentional deletion): fcitx5-sekka/data/dictionary_list.in
- FOUND commits: c71b3de, 3c5207a (both present in git log)
- cargo test: 19 passed, 0 failed
- ctest: 26/26 passed
- pytest (full, incl. fulldict): 103 passed, 1 xfailed (pre-existing, unrelated to this plan)
- pytest -m "not fulldict": 91 passed

---
*Phase: 05-fcitx5*
*Completed: 2026-09-26*
