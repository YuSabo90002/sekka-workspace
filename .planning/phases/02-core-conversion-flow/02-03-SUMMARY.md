---
phase: 02-core-conversion-flow
plan: 03
subsystem: testing
tags: [pytest, jeepney, dbus, fcitx5, e2e, isolation]

# Dependency graph
requires:
  - phase: 02-core-conversion-flow (plan 02)
    provides: devShell の nativeBuildInputs に束ねた jeepney/pytest環境、e2e/pytest.ini
provides:
  - 隔離dbus-daemon起動・HOME/XDG_*生成・ミニ辞書変換・ヘッドレスfcitx5起動とteardownを担うpytest fixture群（e2e/conftest.py）
  - fcitx5のDBusインタフェースを叩く低レベルヘルパー（e2e/dbus_helpers.py）。02-04以降のテストはこれとconftest.pyのfixtureだけでテストを書ける
  - D-52のテスト用ミニ辞書ソース（e2e/fixtures/mini-dict.skk）
  - Nihongo+Ctrl-J+dのトレーサ1本が末端まで通ることを実機確認したE2Eテスト（e2e/test_smoke.py）
  - D-46の隔離不変条件が実際に発火することを独立に検証するテスト9本以上（e2e/test_isolation_invariants.py）
affects: [02-04, 02-05, 02-06, 02-07]

# Actuals (#2632)
actuals:
  tokens: 8970
  tasks: 2
  commits: 2
plan_head_before: 766651c3f5b62a3aafd018306c6cf720b0a3308c

tech-stack:
  added: []
  patterns:
    - "dbus_helpers.pyのシグナル待受ヘルパー(drain_until/drain_all/assert_no_signal)はconnを受け取りconn.recv_messages()で能動受信する（Pitfall 4: ProcessKeyEventの同期応答だけに依存しない）"
    - "assert_isolation_invariantsはHOMEを基準点とし、他5つのXDG_*変数がHOME配下を指しているかで判定する（HOME自身が壊れていても他5変数の不整合として検出できる単一ピボット設計）"
    - "dbus-daemonの--print-addressはfd番号指定なし（標準出力）で使う。固定fd番号（fd 3等）への書き込みはこのプロセス自身（pytest）が予約済みのfdと衝突しうる"

key-files:
  created:
    - e2e/conftest.py
    - e2e/dbus_helpers.py
    - e2e/fixtures/mini-dict.skk
    - e2e/test_smoke.py
    - e2e/test_isolation_invariants.py
    - .planning/phases/02-core-conversion-flow/deferred-items.md
  modified:
    - .gitignore

key-decisions:
  - "dbus_helpers.pyのdrain_until/drain_all/assert_no_signal/measure_ctrl_j_latencyはconnを第一引数に取る設計にした（RESEARCH.mdのCode Examplesは簡略版で、Pitfall 4のとおりconn.recv_messages()での能動受信が必須なため。02-CONTEXT.md Claude's Discretionのヘルパー設計裁量内）"
  - "drain_allは非破壊（キューを消費しない）とし、呼び出し側が1つの打鍵ステップの検証が済んだ後に明示的にqueue.clear()する設計にした。破壊的にすると assert_no_signal の後で別memberのシグナル(UpdateClientSideUI等)を検査できなくなるため"
  - "dbus-daemonの--print-address=3(fd固定)方式は採らず、--print-address(標準出力)+subprocess.PIPEに変更した。fd 3固定方式はpytest自身が低位fdを予約している場合に衝突し、実際にセッション終了時のstdout復元が壊れる事故をこのセッションで踏んだ"
  - "assert_isolation_invariantsはHOMEを基準点(pivot)に、他5つのXDG_*変数がHOME配下にあるかで判定する設計にした。6変数のどれが壊れても検出できることをTask 2のparametrizeテストで確認した"

requirements-completed: []  # FR-001/FR-002は02-04/02-06/02-07など宣言元プランが揃うまでshared-idゲートでPending（.planning/REQUIREMENTS.mdのトレーサビリティ表を参照）

coverage:
  - id: D1
    description: "隔離fcitx5に対してNihongo+Ctrl-J+dの打鍵列を送り、D-47の期待表どおりのシグナル列（UpdateFormattedPreedit→UpdateFormattedPreedit(日本語、CommitStringはまだ出ない、候補0件)→CommitString+UpdateFormattedPreedit(d)）が実機で確認できる"
    requirement: "FR-001"
    verification:
      - kind: integration
        ref: "e2e/test_smoke.py#test_先頭大文字の日本語入力が遅延コミットでCommitStringに届く"
        status: pass
      - kind: integration
        ref: "direnv exec . pytest e2e/test_smoke.py -x (2回連続実行、同一結果)"
        status: pass
    human_judgment: false
  - id: D2
    description: "D-46の隔離不変条件(バスが自前/HOME・XDG_*6変数が隔離先/WAYLAND_DISPLAYとDISPLAYが不在)が、fcitx5起動前に検査され、1つでも崩れると実際に発火してfcitx5を起こさずに失敗する"
    requirement: null
    verification:
      - kind: unit
        ref: "e2e/test_isolation_invariants.py (10 passed, 0.13s, fcitx5プロセス起動なし)"
        status: pass
    human_judgment: false

# Metrics
duration: 45min
completed: 2026-09-22
status: complete
---

# Phase 2 Plan 3: E2Eハーネスの骨格（トレーサ1本＋隔離不変条件ゲート） Summary

**隔離dbus-daemon＋ヘッドレスfcitx5に`Nihongo`+Ctrl-J+`d`を実機で通し、D-47の遅延コミット期待表を検証するE2Eハーネス一式（conftest.py/dbus_helpers.py/ミニ辞書/トレーサテスト/隔離不変条件ゲートテスト）を新規構築した**

## Performance

- **Duration:** 45 min
- **Started:** 2026-09-23T00:03:00+09:00（頃）
- **Completed:** 2026-09-23T00:49:11+09:00
- **Tasks:** 2
- **Files modified:** 7（新規6、改訂1）

## Accomplishments
- `e2e/conftest.py`: 隔離dbus-daemon起動（`unix:abstract=`の一意ソケット名、servicedirなしのconfig）、HOME/XDG_*生成、ミニ辞書のsled DB変換、ビルド成果物の鮮度ガード、sekka単体プロファイル＋sekka.conf書き込み、ヘッドレスfcitx5起動、`assert_isolation_invariants`によるT-02-01門番、Pitfall 5準拠のteardown（terminate→wait→kill→wait）を実装
- `e2e/dbus_helpers.py`: `IM_ADDR`/`ic_addr`/capability定数/`KEYSYM`/`create_input_context`/`process_key`/`send_text`/`drain_until`/`drain_all`/`assert_no_signal`/`candidates_from_client_side_ui`/`measure_ctrl_j_latency`を実装。すべてPitfall 4（`ProcessKeyEvent`の同期応答直後にはまだシグナルがキューに無いことがある）を踏まえ、`conn.recv_messages()`での能動受信を組み込んだ
- `e2e/fixtures/mini-dict.skk`: D-52の必須6エントリ（にほんご/かんj/おこなu/./,/#ねん）を版管理
- `e2e/test_smoke.py`: `Nihongo`+Ctrl-J+`d`のトレーサ1本が、D-47の期待表（遅延コミット・確定表示状態での候補0件・`DeleteSurroundingText`不在）どおりに動くことを実機で確認
- `e2e/test_isolation_invariants.py`: `assert_isolation_invariants`が実際に門番として発火することを、正常系1件＋D-46の3条件（バス/HOME・XDG系6変数/WAYLAND・DISPLAY2変数）を故意に壊す9件、計10件で検証。fcitx5は一切起動せず0.13秒で完走

## Task Commits

Each task was committed atomically:

1. **Task 1: 隔離fcitx5に`Nihongo`+Ctrl-J+`d`を1本通す（末端までの疎通）** - `7f08f66` (feat)
2. **Task 2: D-46の隔離不変条件が崩れたときにfcitx5を起こさずに落ちることを検証する** - `fb304e3` (test)

**Plan metadata:** 本コミットで確定

## Files Created/Modified
- `e2e/conftest.py` - 隔離dbus-daemon/HOME/fcitx5起動とteardownのfixture群、`assert_isolation_invariants`
- `e2e/dbus_helpers.py` - fcitx5 DBusインタフェースの低レベルヘルパー
- `e2e/fixtures/mini-dict.skk` - D-52のミニ辞書ソース
- `e2e/test_smoke.py` - トレーサ1本
- `e2e/test_isolation_invariants.py` - D-46門番の独立検証9本以上
- `.planning/phases/02-core-conversion-flow/deferred-items.md` - build_commandの`cmake --install`欠落を記録（新規）
- `.gitignore` - `__pycache__/`・`*.pyc`・`.pytest_cache/`を追記

## Decisions Made

- `dbus_helpers.py`のシグナル待受ヘルパーは`conn`を第一引数に取る設計にした。02-RESEARCH.mdのCode Examplesの`drain_until`は簡略版であり、その docstring 自身が「実際のfixtureでは`conn.recv_until_filtered`相当のタイムアウト付きループにする」と明記している。Pitfall 4（`ProcessKeyEvent`の同期応答直後にはまだシグナルがキューに無いことがある）に対応するには能動受信が必須で、02-CONTEXT.mdのClaude's Discretion（ヘルパー設計）の範囲内で行った
- `drain_all`は非破壊設計にした。`assert_no_signal`の後に別のmember（例: `UpdateClientSideUI`）を検査する必要があるテストフロー（D-47のAssert 2→2b→3）が、破壊的なdrainだと成立しなくなるため
- `dbus-daemon --print-address=3`（固定fd）方式は採らず、`--print-address`（標準出力）+`subprocess.PIPE`に変更した。fd 3固定方式を最初に実装したところ、pytest自身のグローバル出力キャプチャが低位fd番号を予約していたケースと衝突し、セッション終了時にstdout復元が失敗する事故を実際に踏んだため、fd番号に依存しない方式へ切り替えた
- `assert_isolation_invariants`はHOMEを基準点(pivot)にし、他5つのXDG_*変数がHOME配下を指しているかで判定する設計にした。HOME自身が壊れた場合も他5変数がHOME配下から外れて見えるため単一の判定ロジックで6変数すべての破損を検出できる（Task 2のparametrizeテスト全6ケースで実証）

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] `jeepney.io.blocking.Proxy`の戻り値への二重unwrap_msgを修正**
- **Found during:** Task 1（`_wait_for_fcitx5_name`のNameHasOwnerポーリング実装）
- **Issue:** `Proxy`はメソッド呼び出しの戻り値を内部で既に`unwrap_msg`済みのタプルとして返すため、02-RESEARCH.md Code Examples同様の`unwrap_msg(proxy.NameHasOwner(...))`という書き方では`AttributeError: 'tuple' object has no attribute 'header'`で失敗する
- **Fix:** `(has_owner,) = proxy.NameHasOwner("org.fcitx.Fcitx5")`に修正（`unwrap_msg`を呼ばない）
- **Files modified:** e2e/conftest.py
- **Verification:** `direnv exec . pytest e2e/test_smoke.py -x`が緑
- **Committed in:** 7f08f66（Task 1コミット）

**2. [Rule 1 - Bug] dbus-daemonのfd 3固定書き込み方式がpytest自身のfd予約と衝突**
- **Found during:** Task 1（`isolated_bus` fixtureの実装・検証）
- **Issue:** `--print-address=3`＋`os.dup2`でfd番号3にアドレスを書かせる実装が、(a) `os.pipe()`がたまたま読み出し端にfd 3を割り当てて自滅する、(b) fd 3をpytestのグローバル出力キャプチャが予約していた場合にセッション終了時の復元が壊れる、という2つの実害を実際に踏んだ
- **Fix:** `--print-address`（DESCRIPTOR省略、標準出力）＋`subprocess.PIPE`に変更し、このプロセスのfdテーブルを一切書き換えない設計にした
- **Files modified:** e2e/conftest.py
- **Verification:** `direnv exec . pytest e2e/ -v`を連続2回実行し、11件全passかつセッション終了時のエラーが消えたことを確認
- **Committed in:** 7f08f66（Task 1コミット）

---

**Total deviations:** 2 auto-fixed（Rule 1バグ修正 2件）
**Impact on plan:** どちらもE2Eハーネスの成立に必須の修正で、スコープ逸脱はない。

## Issues Encountered

- `.planning/config.json`の`workflow.build_command`が`cmake --install`を含まず、`fcitx5-sekka/src/`変更後にこのコマンドをそのまま実行しても`.sekka-prefix/lib64/fcitx5/sekka.so`（実際にfcitx5がロードする成果物）が更新されない不備を発見した。本プランの`files_modified`外かつ本プランが原因ではない（pre-existing）ため修正はせず、`deferred-items.md`に記録した。今回はTask実行前に手動で`cmake --install fcitx5-sekka/build`を実行してビルド成果物を最新化し、`sekka_addon_fresh`フィクスチャの鮮度チェックが正しく通る状態にしてから検証した

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- `e2e/conftest.py`のfixture（`sekka_session`等）と`e2e/dbus_helpers.py`のAPIが揃い、02-04（大文字規則4パターン）/02-05（キー操作）/02-06（記号・数字分岐）はテスト関数を足すだけで書ける状態になった
- ブロッカーなし。`deferred-items.md`に記録した`build_command`の`cmake --install`欠落は、次に`fcitx5-sekka/src/`を変更するプランで対応が必要

---
*Phase: 02-core-conversion-flow*
*Completed: 2026-09-22*

## Self-Check: PASSED

- FOUND: e2e/conftest.py
- FOUND: e2e/dbus_helpers.py
- FOUND: e2e/fixtures/mini-dict.skk
- FOUND: e2e/test_smoke.py
- FOUND: e2e/test_isolation_invariants.py
- FOUND: .planning/phases/02-core-conversion-flow/deferred-items.md
- FOUND commit: 7f08f66
- FOUND commit: fb304e3
- Re-ran acceptance criteria: `direnv exec . pytest e2e/test_smoke.py -x`（2回連続）pass、`direnv exec . pytest e2e/test_isolation_invariants.py -v`（10 passed, 0.13s）pass、`assert_isolation_invariants`/`keyboard`/`bufsize`/`549755813890`の存在確認 pass、禁止文字列（コメント除く）の不在確認 pass、ミニ辞書必須6エントリ確認 pass
- Re-ran plan-level `<verification>`: 5項目すべてpass
- テスト実行後にfcitx5/dbus-daemonプロセスが残存していないことを`ps aux`で確認（ユーザーの実デスクトップfcitx5のみ残存、無関係）
