---
phase: 05-fcitx5
plan: 05
subsystem: fcitx5-integration
tags: [fcitx5, notifications, dbus, dict-error, addon-dependencies, jeepney]

# Dependency graph
requires:
  - phase: 05-01
    provides: "e2e/dbus_helpers.pyのController1ヘルパー群、SekkaEngine::getConfig()/setConfig()のoverrideパターン（本プランはこれらに触れないが同じファイル群を編集する）"
  - phase: 05-02
    provides: "sekka-addon.conf.in.inの[Addon/Dependencies] 0=coreと、GetAddonsV2の末尾2配列（必須=添字-2、任意=添字-1）の対応付け実測。本プランはその隣に[Addon/OptionalDependencies]を足す"
  - phase: 05-04
    provides: "e2e/conftest.pyのfcitx5_launcher/sekka_session_factoryのenable_addons引数。本プランのフェイク通知デーモンテストがnotificationsアドオンを積むために使う"
provides:
  - "SekkaEngine::notifications()（FCITX_ADDON_DEPENDENCY_LOADER）とnotifyDictionaryError()。openDictionaries()の6つの失敗分岐（書き込み可能パスの拒否・D-64の3種別・default・ユーザー辞書失敗）すべてから辞書ロード失敗を通知する経路（D-105）"
  - "[Addon/OptionalDependencies] 0=notifications（sekka-addon.conf.in.in）とFcitx5::Module::Notificationsのリンク（CMakeLists.txt 2箇所）"
  - "e2e/test_dict_error_notification.py: FakeNotificationDaemon（隔離バスでorg.freedesktop.Notificationsを名乗り、Notify呼び出しを記録する偽デーモン）と4本のE2E"
  - "FR-009の提示側の実装完結（Note on FR-009が前提にしていた二相の後半）"
affects: [05-06]

# Actuals (#2632)
actuals:
  tokens: 6763
  tasks: 2
  commits: 2

# Commit ledger (#3968)
commits: 2
plan_head_before: 2cf6153dd71f9d8a642205289ed86a89a1f9a7e9

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "notificationsアドオンへのFCITX_ADDON_DEPENDENCY_LOADER任意依存。notifications()はAddonInstance*（nullになりうる）を返し、null早期returnで通知の失敗が入力経路へ波及しない構造にする"
    - "重複抑制は直前と同一の(パス, 本文)の文字列連結キーで行う。設定変更のたびにreloadDictionaries()が全コンテキストを走査しても通知は1回だけ"
    - "偽の通知デーモン（テスト側）はconn.receive()を締切付きループで回し、MessageType.method_callとHeaderFields.memberで自分が応答すべきメソッドだけを見分ける。到着待ちはthreading.Eventで行い固定sleepポーリングにしない（Pitfall 5対策）"

key-files:
  created:
    - e2e/test_dict_error_notification.py
  modified:
    - fcitx5-sekka/src/sekka.h
    - fcitx5-sekka/src/sekka.cpp
    - fcitx5-sekka/src/sekka-addon.conf.in.in
    - fcitx5-sekka/CMakeLists.txt
    - fcitx5-sekka/src/CMakeLists.txt
    - fcitx5-sekka/test/CMakeLists.txt

key-decisions:
  - "notifications_public.hは<fcitx-module/notifications/notifications_public.h>ではなく<notifications_public.h>でincludeした。Fcitx5ModuleNotificationsConfig.cmakeのINTERFACE_INCLUDE_DIRECTORIESがnotificationsディレクトリそのものを指しており、長い形はこのビルドで解決しないことを実測で確認した（Deviations参照）"
  - "fcitx5-sekka/test/CMakeLists.txtにFcitx5::Module::Notificationsを追加した（files_modified外だが、05-03が確立したsekka.hを直接includeするctestパターンにより、sekka.hがnotifications_public.hを要求するようになった時点でtestターゲットのビルドが壊れるため必須）"
  - "重複抑制のキーは「直前と同一の(パス, 本文)の組」に限定した（Claude's Discretion）。ReloadAddonConfigを2回連続で呼んでも通知が1件のままであることを一時プローブで実測確認した"
  - "notifications アドオンが無効な環境での退避は「notifications()がnullなら何もしない」とした（Claude's Discretion）。既存のFCITX_WARNだけが残る"
  - "ユーザー辞書のロード失敗もD-105の通知経路に含めた（plannerによる追加、D-105が列挙する「拒否+3種別」への意図的な拡張）"

patterns-established:
  - "notificationsのようなOnDemandアドオンへの任意依存は、null安全なFCITX_ADDON_DEPENDENCY_LOADER + 早期returnで実装し、依存先アドオンの有無に関わらず自身の入力経路をブロックしない"

requirements-completed: []

coverage:
  - id: D1
    description: "openDictionaries()の6つの失敗分岐（書き込み可能パス拒否・NOT_FOUND・UNREADABLE・CORRUPT・default・ユーザー辞書失敗）すべてがnotifyDictionaryError()経由でnotifications.Notifyを呼ぶ。既存のFCITX_WARNは1つも削除されず、::access(W_OK)による拒否の振る舞い（dictPath.clear()）も無変更"
    requirement: "FR-009"
    verification:
      - kind: e2e
        ref: "e2e/test_dict_error_notification.py#test_マスター辞書が見つからないとき通知が飛ぶ"
        status: pass
      - kind: e2e
        ref: "e2e/test_dict_error_notification.py#test_書き込み可能なマスター辞書パスを拒否したとき通知が飛ぶ"
        status: pass
      - kind: integration
        ref: "ctest --test-dir fcitx5-sekka/build (31/31)"
        status: pass
    human_judgment: false
  - id: D2
    description: "通知の文面（summary/body）にユーザーが実際に打ったローマ字・読み・語が一切含まれない（sekka.cpp:262-264/199-201の既存規律を通知にも適用）"
    requirement: "FR-009"
    verification:
      - kind: e2e
        ref: "e2e/test_dict_error_notification.py#test_通知の文面にユーザーが打った読みや語が含まれない"
        status: pass
    human_judgment: false
  - id: D3
    description: "通知の失敗（通知デーモン不在）が入力経路（変換・確定・プリエディット）を一切ブロックしない（D-105/D-35/D-102）"
    requirement: "FR-009"
    verification:
      - kind: e2e
        ref: "e2e/test_dict_error_notification.py#test_通知デーモンが居なくても入力は止まらない"
        status: pass
    human_judgment: false
  - id: D4
    description: "notificationsは[Addon/OptionalDependencies]（任意依存）として宣言され、必須依存のcoreとは独立してnotifications無効環境でもsekkaがロードされる（既存E2E無改変で全緑）"
    requirement: "FR-009"
    verification:
      - kind: other
        ref: "install後の$SEKKA_PREFIX/share/fcitx5/addon/sekka.confに[Addon/OptionalDependencies]と0=notificationsが存在"
        status: pass
      - kind: integration
        ref: 'pytest -m "not fulldict" (e2e/、102 passed。notificationsをenable_addonsに含めない既存98テストが無改変で通過)'
        status: pass
    human_judgment: false
  - id: D5
    description: "重複抑制: 同じ(パス, 失敗種別)の組でopenDictionaries()/reloadConfig()が繰り返し呼ばれても通知は1回だけ"
    verification:
      - kind: manual_procedural
        ref: "一時プローブ（ReloadAddonConfigを2回連続実行、記録件数が1のまま）。SUMMARY本文Next Phase Readiness参照"
        status: pass
    human_judgment: true
    rationale: "コミットされたテストファイルには含めていない一時的な実測確認（RESEARCH.mdの実測プロービング作法に倣い、確認後に削除した）。恒久的な回帰テストではなく、実装が意図どおり動くことを人間可読な形で記録する"
  - id: D6
    description: "3層（cargo test/ctest/pytest -m not fulldict、およびfulldict込み全体）が無改変で全緑"
    verification:
      - kind: unit
        ref: "cargo test (libsekka、319+19+0 passed)"
        status: pass
      - kind: integration
        ref: "ctest --test-dir fcitx5-sekka/build (31/31)"
        status: pass
      - kind: integration
        ref: 'pytest -m "not fulldict" (e2e/、102 passed)'
        status: pass
      - kind: integration
        ref: "pytest (e2e/ 全体、fulldict含む、114 passed, 1 xfailed既存無関係)"
        status: pass
    human_judgment: false

duration: single-session
completed: 2026-09-26
status: complete
---

# Phase 05 Plan 5: 辞書ロード失敗のnotifications通知とFR-009提示側の完結 Summary

**`openDictionaries()`の全6失敗分岐（拒否+D-64の3種別+default+ユーザー辞書失敗）からnotificationsアドオン経由で`org.freedesktop.Notifications.Notify`を呼ぶ経路を実装し、隔離バスに立てた偽の通知デーモンで発火を合否にした。文面にユーザーの入力履歴を含めず、通知デーモン不在でも入力が止まらず、書き込み可能パスの拒否は振る舞いごと無変更のままFR-009の提示側を完結させた**

## Performance

- **Duration:** single-session
- **Started:** 2026-09-26
- **Completed:** 2026-09-26
- **Tasks:** 2/2
- **Files modified:** 7（+新規1）

## Accomplishments

- `SekkaEngine`にnotificationsアドオンへの任意依存（`FCITX_ADDON_DEPENDENCY_LOADER`）と`notifyDictionaryError()`ヘルパーを追加し、`openDictionaries()`の6つの失敗分岐すべてから通知を出す配線をした（D-105）
- `sekka-addon.conf.in.in`に`[Addon/OptionalDependencies]` `0=notifications`を追加し、`CMakeLists.txt`2箇所（トップレベルの`find_package`とsrc側の`target_link_libraries`）でnotificationsモジュールを解決・リンクした
- `e2e/test_dict_error_notification.py`（新規、4テスト）で、隔離バスに立てた`FakeNotificationDaemon`が`Notify`呼び出しを記録することを合否にし、辞書エラー通知・拒否経路の振る舞い不変・文面のプライバシー・デーモン不在時の継続性のすべてを実測固定した
- 通知は「直前と同一の(パス, 本文)の組」で重複抑制され、notificationsアドオンが無効な環境ではnull早期returnで既存の`FCITX_WARN`だけが残ることを確認した
- FR-009の提示側が実装として完結し、`REQUIREMENTS.md`「Note on FR-009」が前提にしていた三相要件（Phase 02.1検知→Phase 3実機検証→Phase 5提示）の最後の相が実装として揃った（Note自体の書き換えは05-06）

## Task Commits

Each task was committed atomically:

1. **Task 1（notificationsアドオンへ任意依存し、openDictionaries()の全失敗分岐から通知を出す）:** `f0bc713` feat(05-05): notify dictionary load failures via notifications addon (D-105/FR-009)
2. **Task 2（隔離バスに偽の通知デーモンを立ててNotifyの発火を合否にする）:** `68cdf36` test(05-05): fake notification daemon proves Notify fires on dict load failure (D-105/FR-009)

**Plan metadata:** (このコミット)

## Files Created/Modified

- `fcitx5-sekka/src/sekka.h` - notifications_public.hのinclude、`FCITX_ADDON_DEPENDENCY_LOADER(notifications, ...)`、`notifyDictionaryError()`宣言、`lastNotifiedDictError_`メンバを追加
- `fcitx5-sekka/src/sekka.cpp` - `notifyDictionaryError()`実装、`openDictionaries()`の6分岐すべてから呼び出し
- `fcitx5-sekka/src/sekka-addon.conf.in.in` - `[Addon/OptionalDependencies]` `0=notifications`を追加
- `fcitx5-sekka/CMakeLists.txt` - `find_package(Fcitx5ModuleNotifications REQUIRED)`を追加
- `fcitx5-sekka/src/CMakeLists.txt` - `target_link_libraries`に`Fcitx5::Module::Notifications`を追加
- `fcitx5-sekka/test/CMakeLists.txt` - 同じく`Fcitx5::Module::Notifications`を追加（Deviations参照）
- `e2e/test_dict_error_notification.py` - 新規、`FakeNotificationDaemon`クラス+`fake_notification_daemon`フィクスチャ+4テスト

## Decisions Made

- `notifications_public.h`のinclude形式を計画本文が推奨した長い形（`<fcitx-module/notifications/notifications_public.h>`）から短い形（`<notifications_public.h>`）へ変更した。`Fcitx5ModuleNotificationsConfig.cmake`の`INTERFACE_INCLUDE_DIRECTORIES`がnotificationsディレクトリそのものを指しており、長い形はこの環境のビルドで解決しないことを実測で確認したため（Deviations参照）
- `fcitx5-sekka/test/CMakeLists.txt`（本プランの`files_modified`外）に`Fcitx5::Module::Notifications`を追加した。05-03が確立した「ctestは`sekka.h`を直接includeしてC ABIを取り込む」パターンにより、`sekka.h`が`notifications_public.h`を要求するようになった時点で`sekka_test`ターゲットのビルドが壊れたため（Rule 3の骨格）
- 重複抑制のキーを「直前と同一の(パス, 本文)の組」に限定した。異なる失敗種別へ変わったときは必ず知らせる設計
- notificationsアドオンが無効な環境では`notifications()`のnullチェックで早期returnし、既存の`FCITX_WARN`だけを残す
- ユーザー辞書のロード失敗もD-105の通知経路に含めた（D-105が列挙する「拒否+3種別」へのplannerによる意図的な拡張、スコープ縮小ではない）

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] `notifications_public.h`の推奨includeパスがこのビルド環境で解決しなかった**
- **Found during:** Task 1（フルビルド実行時、`fatal error: fcitx-module/notifications/notifications_public.h: No such file or directory`）
- **Issue:** 計画本文は「`<notifications_public.h>`の形でも通るが、どのモジュール由来かが読んで分かる長い形を使う」と指示していたが、`Fcitx5ModuleNotificationsConfig.cmake`が定義する`Fcitx5::Module::Notifications`（INTERFACEライブラリ）の`INTERFACE_INCLUDE_DIRECTORIES`は`.../include/Fcitx5/Module/fcitx-module/notifications`（notificationsディレクトリそのもの）を指しており、`.../include/Fcitx5/Module`（親ディレクトリ）を指していない。そのため長い形の相対パスは解決できず、コンパイルエラーになった
- **Fix:** includeを`<notifications_public.h>`（短い形）に変更し、なぜ短い形が必要かをコメントで明記した
- **Files modified:** `fcitx5-sekka/src/sekka.h`
- **Verification:** フルビルド（`-Wall -Wextra -Werror`込み）が成功
- **Committed in:** `f0bc713`

**2. [Rule 3 - Blocking] `sekka.h`の変更でctestターゲット（`sekka_test`）のビルドが壊れた**
- **Found during:** Task 1（フルビルド、`sekka-module`は成功したが`sekka_test`が同じ`notifications_public.h`未解決エラーで失敗）
- **Issue:** `fcitx5-sekka/test/candidate_list_test.cpp`（05-03が追加）は`sekka.h`を直接includeしてC ABIを取り込む設計（`save_test.cpp`の規律を踏襲）。`sekka.h`がnotifications_public.hを要求するようになった時点で、`fcitx5-sekka/test/CMakeLists.txt`の`sekka_test`ターゲットにも`Fcitx5::Module::Notifications`のリンクが必要になったが、本プランの`files_modified`（`fcitx5-sekka/src/CMakeLists.txt`のみ）には含まれていなかった
- **Fix:** `fcitx5-sekka/test/CMakeLists.txt`の`target_link_libraries(sekka_test PRIVATE ...)`に`Fcitx5::Module::Notifications`を追加
- **Files modified:** `fcitx5-sekka/test/CMakeLists.txt`
- **Verification:** `ctest --test-dir fcitx5-sekka/build`が31/31成功
- **Committed in:** `f0bc713`

---

**Total deviations:** 2 auto-fixed（Rule 1が1件、Rule 3が1件）
**Impact on plan:** いずれもTask 1のビルド実行中に見つかった実装レベルの調整で、D-105が定めた設計（notificationsへの任意依存、null安全、通知経路の追加）自体は変更していない。スコープ拡大ではない。

## Issues Encountered

None（すべてDeviationsとして記録した2件に集約）

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- **実際に届いた`Notify`の引数タプルの実測（一時プローブ、確認後に削除）:** `('sekka', 0, 'dialog-error', 'Sekka: 辞書を読み込めませんでした', 'マスター辞書が見つかりません: <path>', [], {}, 5000)`。すなわち`app_name='sekka'`、`replaces_id=0`、`app_icon='dialog-error'`、`summary='Sekka: 辞書を読み込めませんでした'`、`body`は失敗種別+パス、`actions=[]`、`hints={}`、`expire_timeout=5000`（ミリ秒）。05-06の目視UATで実デスクトップの通知デーモンがこの内容をどう描画するかを確認すること
- **fcitx5のnotificationsアドオンは`Notify`の前に`GetCapabilities`を呼ぶことを実測確認した**（call_order: `['GetCapabilities', 'Notify']`）。偽デーモンが`GetCapabilities`に応答しないと`Notify`まで進まない可能性があったが、実測でその懸念は解消された
- **`[Addon/OptionalDependencies]`はバージョン無し`0=notifications`で解決した**（05-02が確立した`[Addon/Dependencies] 0=core`と同じ書式方針を踏襲）。`GetAddonsV2`の実測: `('sekka', 'Sekka', '', 0, True, True, True, ['core'], ['notifications'])` — `core`は末尾から2番目の配列（必須依存、05-02が確定した添字-2）、`notifications`は最後の配列（任意依存、添字-1）に現れ、05-02の対応付けと一致した
- **重複抑制の実測:** `ReloadAddonConfig("sekka")`を同じ失敗辞書パスに対して2回連続で呼んでも、記録された通知は1件のまま増えなかった（一時プローブで確認、確認後に削除）。「直前と同一の(パス, 本文)の組」に限定した重複抑制の判断が意図どおり機能している
- **FR-009の提示側が完結した。** 05-06が`REQUIREMENTS.md`「Note on FR-009」を「二相要件だった履歴」へ書き換え、ROADMAP Phase 5のRequirements行へFR-009を足す予定（D-113②/D-114、本プランの`<output>`が指定）
- **FR-009はshared-idゲート（`requirements.ready-ids`）により本プランでは`requirements.mark-complete`が実行されない**（0/1 ready、05-06も同じFR-009を宣言しており未完了のため）。05-06完了まで`REQUIREMENTS.md`の該当行は`Pending`のまま
- **重要な申し送り（既存の`.planning/REQUIREMENTS.md`記載の再発事象）:** `REQUIREMENTS.md`には「`gsd_run query phase.complete <phase>`がFR-009をどのPLANも宣言していないのに書き換える」という4度の再発記録がある。本プラン・05-06はいずれも`requirements: [FR-009]`を明示的に宣言しており（Phase 5がFR-009の完結フェーズであるため、これ自体は正しい）、Phase 5完了時の`phase.complete 05`実行では、実行前に`REQUIREMENTS.md`を退避し実行後にdiffを取って、FR-009が意図どおり`Complete`化されること・他の無関係な二相要件（FR-005/FR-011/FR-012/FR-015）が巻き添えで書き換わっていないことの両方を確認すること
- 実装過程で発見した2件の逸脱（`notifications_public.h`のinclude形式、testターゲットへのリンク追加）は、いずれもfcitx5のCMake配布物の実際の構造に起因する既存の環境事実であり、次にnotificationsやその他のfcitx5モジュールへ任意依存する実装をする際は、まずこのビルドで`INTERFACE_INCLUDE_DIRECTORIES`の実際の値を確認してからinclude文を書くこと

## Self-Check: PASSED

- FOUND: e2e/test_dict_error_notification.py
- FOUND: fcitx5-sekka/src/sekka.h (notifications_public.h include, FCITX_ADDON_DEPENDENCY_LOADER(notifications,, notifyDictionaryError(, lastNotifiedDictError_ all present)
- FOUND: fcitx5-sekka/src/sekka.cpp (notifyDictionaryError defined and called from all 6 openDictionaries() failure branches, FCITX_WARN count unchanged/increased, dictPath.clear(); intact)
- FOUND: fcitx5-sekka/src/sekka-addon.conf.in.in ([Addon/OptionalDependencies] 0=notifications present, [Addon/Dependencies] 0=core intact)
- FOUND: fcitx5-sekka/CMakeLists.txt (find_package(Fcitx5ModuleNotifications REQUIRED))
- FOUND: fcitx5-sekka/src/CMakeLists.txt (Fcitx5::Module::Notifications linked, Fcitx5::Core/PkgConfig::SEKKA intact)
- FOUND: fcitx5-sekka/test/CMakeLists.txt (Fcitx5::Module::Notifications linked, deviation)
- FOUND commits: f0bc713, 68cdf36 (both present in git log)
- install $SEKKA_PREFIX/share/fcitx5/addon/sekka.conf: [Addon/OptionalDependencies] present
- cargo test: 319+19+0 passed, 0 failed
- ctest: 31/31 passed
- pytest -m "not fulldict" (e2e/): 102 passed
- pytest (e2e/ 全体、fulldict含む): 114 passed, 1 xfailed (pre-existing, unrelated to this plan)
- e2e/test_dict_error_notification.py alone: 4 passed

---
*Phase: 05-fcitx5*
*Completed: 2026-09-26*
