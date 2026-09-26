---
phase: 05-fcitx5
plan: 04
subsystem: fcitx5-integration
tags: [fcitx5, e2e, startup-timing, proc-maps, on-demand, rss, dbus]

# Dependency graph
requires:
  - phase: 05-01
    provides: "e2e/dbus_helpers.pyのController1/measure_ctrl_j_latencyヘルパーと、e2e/conftest.pyの_write_sekka_confのTriggerKey ini形式修正（本プランも同じconftest.pyを編集するため踏襲した）"
provides:
  - "e2e/conftest.pyのfcitx5_launcher/sekka_session_factoryにenable_addons引数（D-118①の対照条件を作る）とpoll_interval引数（起動時間計測の解像度）を追加。--disable=allは差し替え不可のまま固定"
  - "e2e/test_startup_timing.py（新規、3テスト）: /proc/<pid>/mapsでOnDemand=Trueを構造として直接観測するテスト、sekkaありなしの起動時間中央値差<=10msを1ms粒度で判定するテスト、初回アクティベート時間とRSS内訳を記録専用で残すテスト"
  - ".planning/PROJECT.md §ConstraintsからRSS上限制約を取り下げ（D-120）、Phase 3から送られたtodoをcompleted/へ移動"
affects: [05-05, 05-06]

# Actuals (#2632)
actuals:
  tokens: 6321
  tasks: 2
  commits: 2

# Commit ledger (#3968)
commits: 2
plan_head_before: d15afa8f4ea72dece636a2690733ea1916596c4d

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "起動時間の直接時間差だけでなく、/proc/<pid>/mapsを読んで対象.soと辞書パスの有無をbool判定する構造的観測を併置する。時間差はノイズに弱いが、mapsの有無は決定的でありOnDemand=Trueという主張そのものを直接証明できる"
    - "fcitx5_launcherを1テスト内で複数回呼び、毎回_terminate_processで明示的に終了させてから次を呼ぶことで、同一隔離バス上での名前衝突を避けつつ複数回の起動時間サンプルを取る（sekka_restart_session_factoryの複数回起動パターンをテスト側で直接使う変種）"

key-files:
  created:
    - e2e/test_startup_timing.py
  modified:
    - e2e/conftest.py
    - .planning/PROJECT.md
  renamed:
    - from: .planning/todos/pending/rss-20mb-constraint-interpretation-for-full-dictionary.md
      to: .planning/todos/completed/rss-20mb-constraint-interpretation-for-full-dictionary.md

key-decisions:
  - "D-118①の対照条件（sekkaを含まない起動）はenable_addons引数をfcitx5_launcher/sekka_session_factoryの両方に足す形で作った。--disable=allは差し替え不可のまま固定し、隔離の要（D-46）を緩めなかった"
  - "起動時間の計測はfcitx5_launcherが名乗りを待ってから戻る性質を利用し、launcher呼び出し直前からlauncher が戻るまでの経過を測った。launcher内部に計測コードを埋め込まず起動口を1つに保った"
  - "複数回起動の直列化は各回の直後に_terminate_processで明示的に終了させる方式を選んだ（extra_args=(\"-r\",)ではなく）。-rはD-Bus名の非同期監視で旧プロセスを終わらせるため、次回開始前の完全終了保証が_terminate_processの同期waitより弱いと判断した"
  - "D-120はPROJECT.mdのRSS 20MB以下という制約の解釈（合計かanonymousか）を確定するのではなく、制約自体を取り下げる形で解決した（ユーザー判断）。計測（_rss_breakdown）はassertなしの記録専用として恒久的に残す"
  - "record_only テストの記録用printは、pytest -s -q が直前のテスト結果のドットを改行無しで出力する影響で行頭アンカーのgrepが壊れないよう、先頭に明示的な改行を1つ入れた"

requirements-completed: []

coverage:
  - id: D1
    description: "org.fcitx.Fcitx5が名乗った瞬間に/proc/<pid>/mapsにsekka.soとマスター辞書パスが現れず、FocusIn後には両方現れることを直接観測してOnDemand=Trueの主張そのものを構造として固定した（D-118①）"
    requirement: "FR-008"
    verification:
      - kind: e2e
        ref: "e2e/test_startup_timing.py#test_名乗った瞬間にsekkaアドオンがまだロードされていない"
        status: pass
    human_judgment: false
  - id: D2
    description: "sekkaありなしの起動時間差を1ms粒度・N=5交互測定で取り、中央値差が10.0ms以下であることをassertした（D-119）。実測は差-0.06〜0.02ms・両群のばらつき6.8〜9.5ms程度で、plan-phase実測（N=7、差-0.1ms、ばらつき6.8〜9.4ms）と整合した"
    requirement: "FR-008"
    verification:
      - kind: e2e
        ref: "e2e/test_startup_timing.py#test_sekkaを有効にしても起動時間の中央値差が許容内である"
        status: pass
    human_judgment: false
  - id: D3
    description: "初回アクティベート時間（起動後最初のCtrl-Jトリガーの遅延）とRSS内訳（file-backed/anonymous）を記録専用テストとして残した（D-118②/D-120、assertなし）"
    verification: []
    human_judgment: true
    rationale: "D-87/D-119が定めたとおり記録専用（assertを書かない）テストであり、pass/failで自動証明できる性質のものではない。実測値（ミニ辞書: 初回アクティベート0.25〜0.47ms、RSS合計27,160〜27,256kB）がSUMMARY本文とtest出力の両方に記録されていることを人間が確認する"
  - id: D4
    description: ".planning/PROJECT.md §ConstraintsからRSS上限の記述を削り、Phase 3から送られたtodoをcompleted/へ移して決着セクションを書いた（D-120）。specs/001-fcitx5-sekka-impl/spec.mdはRSSの記述が無いことを確認し無変更のまま維持した"
    verification:
      - kind: other
        ref: "grep -c '20MB' .planning/PROJECT.md が0、todos/pending/に該当ファイルが無くtodos/completed/に存在しfrontmatter 3項目と決着セクションが揃っている、grep -c RSS specs/001-fcitx5-sekka-impl/spec.mdが0"
        status: pass
    human_judgment: false
  - id: D5
    description: "enable_addons/poll_interval引数の追加が既存のE2E呼び出し（fcitx5_launcher/sekka_session_factoryを使う全既存テスト）を壊していないこと。fulldict除く98件・fulldict込み110件+1xfailedが無改変で緑"
    verification:
      - kind: integration
        ref: 'pytest -m "not fulldict" (e2e/、98 passed)'
        status: pass
      - kind: integration
        ref: "pytest (e2e/ 全体、fulldict含む110 passed, 1 xfailed)"
        status: pass
    human_judgment: false

duration: single-session
completed: 2026-09-26
status: complete
---

# Phase 05 Plan 4: OnDemand=Trueの直接観測とsekkaありなし起動時間差の実測固定、RSS制約の取り下げ Summary

**`/proc/<pid>/maps`でsekkaアドオンとマスター辞書が`FocusIn`前後で現れる/現れないことを直接観測し（D-118①）、sekkaありなしの起動時間中央値差を1ms粒度・N=5交互測定で10ms以下にassert固定し（D-119）、`.planning/PROJECT.md`のRSS 20MB以下制約をD-120で取り下げてPhase 3から送られたtodoを閉じた**

## Performance

- **Duration:** single-session
- **Completed:** 2026-09-26
- **Tasks:** 2/2
- **Files modified:** 2（+新規1、todo1件をrename）

## Accomplishments

- `e2e/conftest.py`の`_wait_for_fcitx5_name`に`poll_interval`引数（既定0.05、既存挙動不変）を追加し、docstringに計測用途では`0.001`を渡すことを明記した
- `fcitx5_launcher`/`sekka_session_factory`に`enable_addons`引数（既定は従来と同じ4つ）を追加し、argv組み立てをベタ書きの`--enable=sekka,keyboard,dbus,dbusfrontend`から`f"--enable={','.join(enable_addons)}"`へ変えた。`--disable=all`は差し替え不可のまま固定し、隔離不変条件検査（`assert_isolation_invariants`）と名乗り待ち（`_wait_for_fcitx5_name`）が`_launch`内にそれぞれ1箇所だけであることを維持した（起動口の一本化、03-REVIEW.md CR-01の再発防止）
- `e2e/test_startup_timing.py`（新規、3テスト）を追加した:
  - `test_名乗った瞬間にsekkaアドオンがまだロードされていない`: 名乗った瞬間の`/proc/<pid>/maps`に`sekka.so`とマスター辞書パスが**現れず**、`FocusIn`後には**両方現れる**ことを実測で確認した
  - `test_sekkaを有効にしても起動時間の中央値差が許容内である`: sekkaあり/なしを交互にN=5回・1ms粒度で測り、中央値差が10.0ms以下（実測: 差-0.06〜+0.02ms程度）であることをassertした
  - `test_初回アクティベート時間とRSS内訳を記録する`: `@pytest.mark.record_only`として、初回アクティベート時間（0.25〜0.47ms程度）とRSS内訳（合計27,160〜27,256kB程度、ミニ辞書）を記録専用で残した（assertなし）
- `.planning/PROJECT.md` §ConstraintsからRSS上限の記述を削り、削除理由（Phase 3実測値・D-120の判断・計測は記録専用として続けること）をノートとKey Decisions表の行として残した
- Phase 3から送られてきたtodo（`rss-20mb-constraint-interpretation-for-full-dictionary.md`）を`completed/`へ移し、決着セクション（(a)/(b)のどちらも選ばず制約を取り下げたこと・計測は続くこと・spec.mdは無変更であること）を追記した

## Task Commits

Each task was committed atomically:

1. **Task 1（OnDemand=Trueの直接観測と起動時間差の実測固定、D-118/D-119/SC-006）:** `17b6996` feat(05-04): observe OnDemand=True directly and measure sekka on/off startup diff (D-118/D-119/SC-006)
2. **Task 2（RSS制約の取り下げとtodoの決着、D-120）:** `55fe2f9` docs(05-04): withdraw the RSS constraint and close the Phase 3 todo (D-120)

**Plan metadata:** (このコミット)

## Files Created/Modified

- `e2e/conftest.py` - `_wait_for_fcitx5_name`に`poll_interval`引数、`fcitx5_launcher`/`sekka_session_factory`に`enable_addons`引数を追加。argv組み立てをjoin形へ変更
- `e2e/test_startup_timing.py` - 新規、3テスト（D-118①構造観測、D-118①/D-119時間差、D-118②/D-120記録専用）
- `.planning/PROJECT.md` - §ConstraintsのRSS上限記述を削除し理由ノートとKey Decisions行を追加
- `.planning/todos/completed/rss-20mb-constraint-interpretation-for-full-dictionary.md` - `pending/`から移動、frontmatter更新、決着セクション追記

## Decisions Made

- `enable_addons`をfcitx5_launcher/sekka_session_factory双方に足し、`--disable=all`は差し替え不可のまま固定した（隔離の要を緩めない）
- 起動時間はlauncher呼び出し直前からlauncherが戻るまでの経過を測った（launcher内部に計測コードを埋め込まず起動口を1つに保つため）
- 複数回起動の直列化は`_terminate_process`による明示的終了を選んだ（`-r`置き換えより完全終了の保証が強いため）
- D-120は解釈確定ではなく制約自体の取り下げを選んだ（ユーザー判断）。計測は記録専用として恒久的に続ける
- 記録専用テストの`print`出力は、pytestのドット出力が改行無しで先行することがあるため、行頭アンカー用に先頭改行を1つ入れた

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] 記録専用テストの`measure_ctrl_j_latency`が空のローマ字バッファではUpdateFormattedPreeditを受信できずタイムアウトした**
- **Found during:** Task 1（`test_初回アクティベート時間とRSS内訳を記録する`の初回実行、`pytest -s`でTimeoutError）
- **Issue:** `sekka_session_factory`が`FocusIn`までを済ませてqueueをクリア済みの状態で返すため、その直後に`measure_ctrl_j_latency`（Ctrl-J送信→`UpdateFormattedPreedit`待ち）を呼んでもローマ字バッファが空で変換対象が無く、シグナルが届かずタイムアウトした
- **Fix:** `e2e/test_full_dict_latency.py`の`test_フル辞書での起動後最初のCtrl_J遅延が100ms未満である`と同じ形で、Ctrl-J送信前に`send_text(session.conn, session.addr, "Nihongo")`を呼ぶよう修正した（"Nihongo"はmini-dict.skkの「にほんご→日本語」に完全一致する既存語）。`assert`は付けず`print`のみで結果を報告する形にとどめ、記録専用（`@pytest.mark.record_only`、assertなし）という性質を壊さなかった
- **Files modified:** `e2e/test_startup_timing.py`
- **Verification:** `pytest -s -ra -q test_startup_timing.py`が3 passedで緑、出力に`[D-118②]`行が現れる
- **Committed in:** `17b6996`（同一タスク内の修正のため、Task 1コミットに含まれる）

**2. [Rule 3 - Blocking] `<verify>`の`<= 10.0`リテラルgrepと`^\[D-118②\] `行頭アンカーgrepが実装の素朴な形では一致しなかった**
- **Found during:** Task 1（プラン`<verify>`ブロックの手動実行）
- **Issue:** (a) 許容差を名前付き定数（`STARTUP_DIFF_BUDGET_MS`）に括り出すと、プランの`<verify>`が要求するリテラル文字列`<= 10.0`がソース中に存在しなくなった。(b) `pytest -s -q`は直前のテスト結果を`.`（改行無し）で出力するため、`test_初回アクティベート時間とRSS内訳を記録する`の最初の`print`が前のテストのドットに直接連結され、`^\[D-118②\] `という行頭アンカーのgrepが失敗した
- **Fix:** (a) 名前付き定数を廃し、assert文に`<= 10.0`を直接書いた（根拠のコメントはassert直前に残した）。(b) `[D-118②]`のprint文の先頭に明示的な`\n`を1つ入れ、直前のドットから独立した行になるようにした
- **Files modified:** `e2e/test_startup_timing.py`
- **Verification:** プラン`<verify>`の3番目の自動チェック（`pytest -s -ra -q test_startup_timing.py`の出力に`[SC-006]`/`[D-118②]`/`[D-120]`が現れること）を実行し、全項目確認した
- **Committed in:** `17b6996`

---

**Total deviations:** 2 auto-fixed（Rule 3が2件）
**Impact on plan:** いずれもTask 1のテスト実装過程で見つかった実装レベルの調整であり、D-118/D-119/D-120が定めた設計（記録専用テストはassertを書かない、許容差は10ms、構造観測と時間差観測を両方置く）自体は変更していない。スコープ拡大ではない。

## Issues Encountered

None（すべてDeviationsとして記録した2件に集約）

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- `fcitx5_launcher`/`sekka_session_factory`の`enable_addons`引数は05-05が`notifications`を足して同じlauncherを使う想定どおり利用可能（`sekka_restart_session_factory`は本プランで対応していないまま。05-05が必要とするのは`sekka_session_factory`側だけという05-04計画時点の想定と一致）
- FR-008は本プランの他に05-01/05-02/05-06も宣言しているため、shared-idゲート（`requirements.ready-ids`、0/1 ready）により本プランでは`requirements.mark-complete`を実行しなかった。05-06完了まで`Pending`のまま
- `.planning/PROJECT.md`のRSS上限制約が取り下げられ、Phase 3から送られたtodoが閉じた。残るpending todoは`merge-candidate-learn-pair-asymmetry.md`のみ（05-06が閉じる予定）
- 実測起動時間差（sekkaありなし各群5サンプル、複数回実行での中央値差の例: -0.061ms, -0.015ms, +0.016ms, -0.783ms）はいずれも許容差10ms以下で、plan-phaseの実測（N=7、差-0.1ms）と桁・符号とも整合した。ばらつきは6.8〜9.5ms程度でplan-phase実測（6.8〜9.4ms）とほぼ一致
- `/proc/<pid>/maps`観測: `org.fcitx.Fcitx5`が名乗った瞬間は`sekka.so=False 辞書=False`、`FocusIn`後は`sekka.so=True 辞書=True`を毎回確認した。`OnDemand=True`が効いていることの構造的証拠として固定された
- 初回アクティベート時間（ミニ辞書、`Nihongo`変換）は0.25〜0.47ms程度、RSS内訳は合計27,160〜27,256kB・file-backed 11,464〜11,552kB・anonymous 15,692〜15,704kB程度だった。Phase 3のフル辞書実測（合計28,628kB・file-backed 12,924kB・anonymous 15,704kB）と比べ、file-backed分がミニ辞書の方が小さい（触れた辞書ページが少ないため）以外はほぼ一致しており、mmapのファイルバックド性質と整合する

## Self-Check: PASSED

- FOUND: e2e/test_startup_timing.py
- FOUND: e2e/conftest.py (poll_interval/enable_addons wired into _wait_for_fcitx5_name/_launch/_factory)
- FOUND: .planning/PROJECT.md (RSS constraint removed, D-120 note + Key Decisions row present)
- FOUND: .planning/todos/completed/rss-20mb-constraint-interpretation-for-full-dictionary.md (status: completed, 決着 section present)
- MISSING (intentional move): .planning/todos/pending/rss-20mb-constraint-interpretation-for-full-dictionary.md
- FOUND commits: 17b6996, 55fe2f9 (both present in git log)
- pytest -s e2e/test_startup_timing.py: 3 passed, [SC-006]/[D-118②]/[D-120] all present in output
- pytest -m "not fulldict" (e2e/): 98 passed
- pytest (e2e/ 全体、fulldict含む): 110 passed, 1 xfailed (pre-existing, unrelated to this plan)
- spec.md RSS grep: 0 matches (confirmed unmodified)

---
*Phase: 05-fcitx5*
*Completed: 2026-09-26*
