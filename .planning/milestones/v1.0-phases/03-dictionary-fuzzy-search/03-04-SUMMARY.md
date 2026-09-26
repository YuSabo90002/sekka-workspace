---
phase: 03-dictionary-fuzzy-search
plan: 04
subsystem: testing
tags: [pytest, e2e, latency, mmap, rss, dictionary]

# Dependency graph
requires:
  - phase: 03-01
    provides: "fulldict_db / sekka_session_factory fixture（フル辞書生成とlaunch_prefix対応の隔離fcitx5起動）"
provides:
  - "SC5/SC-001（フル辞書でのウォーム定常Ctrl-J E2E遅延、Nihongo/Kanjiとも中央値・最大値100ms未満）を固めたe2e/test_full_dict_latency.py（D-69/D-86）"
  - "D-85: fcitx5起動後最初の1回のCtrl-J遅延を独立したテストで固めた（100ms未満）"
  - "D-87: fcitx5プロセスのRSSと内訳（file-backed/anonymous）を合否判定なしで記録する_rss_breakdownヘルパー"
affects: [03-06]

# Actuals (#2632)
actuals:
  tokens: 2975
  tasks: 2
  commits: 2

# Commit ledger (#3968) — measured via git rev-list --count against the base recorded below.
commits: 2
plan_head_before: 3ca3d4020710eccf1a4aced2ea05a998aaa49fc2

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "既存e2e/test_latency.pyの23回試行・3回破棄・中央値と最大値の両方で判定する形式をフル辞書へそのまま向け、ウォームアップ破棄の根拠だけをsledページキャッシュ（撤去済み）から21MBのmmapページフォルト除外へ書き換えた"
    - "コールド初回計測はウォーム定常テストとセッションを共有せず、sekka_session_factoryを別途1回だけ呼んで専用のfcitx5プロセスを起こす（1テスト1回制約がコールド計測の前提そのものになる）"

key-files:
  created:
    - e2e/test_full_dict_latency.py
  modified: []

key-decisions:
  - "D-85のコールド初回テストは、sekka_session_factoryがFocusInまで済ませてqueueをクリア済みの状態でSekkaSessionを返す設計を確認したうえで、send_text以外の操作を挟まずに1回だけmeasure_ctrl_j_latencyを呼ぶ形にした"
  - "RSS内訳はsmaps_rollupを第一候補にし、Rss/Anonymousの正規表現マッチに失敗した場合のみ/proc/<pid>/status のVmRSSへフォールバックする（内訳なし）。どちらも失敗しても例外にせず空辞書を返し、記録専用の性質を保った"
  - "閾値はLATENCY_BUDGET_MS=100.0の1つのみを使い、語ごと・テストごとに分岐させなかった（D-86: 最悪ケースで満たさないと意味がない）"

requirements-completed: []  # FR-005はshared-idゲート（requirements.ready-ids、0/1 ready）のため本プランではrequirements.mark-completeを実行しなかった。03-06の完了を待つ

coverage:
  - id: D1
    description: "フル辞書でのウォーム定常Ctrl-J E2E遅延が、既存との連続性がある語Nihongoと最悪ケースの語Kanjiの両方で、20サンプルの中央値・最大値ともに100ms未満（SC5/D-69/D-86）"
    requirement: "FR-005"
    verification:
      - kind: e2e
        ref: "e2e/test_full_dict_latency.py#test_フル辞書でCtrl_JのE2E遅延が中央値と最大値ともに100ms未満である"
        status: pass
    human_judgment: false
  - id: D2
    description: "fcitx5起動後、その入力コンテキストで最初の1回だけのCtrl-J遅延が独立したテストで100ms未満として固まり、かつfcitx5プロセスのRSSと内訳（file-backed/anonymous）が合否判定を伴わない記録として残る（D-85/D-87）"
    requirement: "FR-005"
    verification:
      - kind: e2e
        ref: "e2e/test_full_dict_latency.py#test_フル辞書での起動後最初のCtrl_J遅延が100ms未満である"
        status: pass
    human_judgment: false
  - id: D3
    description: "既存のミニ辞書遅延テスト（e2e/test_latency.py）とミニ辞書E2E全体が期待値無変更で緑のまま"
    verification:
      - kind: e2e
        ref: "e2e (pytest test_latency.py -ra -q) — 1 passed"
        status: pass
      - kind: e2e
        ref: "e2e (pytest -m 'not fulldict' -ra -q) — 69 passed, 12 deselected"
        status: pass
    human_judgment: false

duration: single-session
completed: 2026-09-23
status: complete
---

# Phase 3 Plan 4: フル辞書でのSC-001（ウォーム定常・コールド初回）とRSS記録 Summary

**フル辞書（175,789キー・21MB mmap）でCtrl-JのE2E遅延を測り直し、Nihongo/Kanjiのウォーム定常（中央値0.64〜1.70ms）とfcitx5起動後最初の1回（0.746ms）の両方が100ms未満であることを実測で固め、fcitx5プロセスのRSS内訳（28,628kB、file-backed 12,924kB／anonymous 15,704kB）を合否判定を伴わない記録として残した**

## Performance

- **Duration:** single-session
- **Tasks:** 2
- **Files modified:** 1（e2e/test_full_dict_latency.py 新規）

## Accomplishments
- `e2e/test_full_dict_latency.py`を新設し、既存`e2e/test_latency.py`の23回試行・最初の3回破棄・中央値と最大値の両方で判定する形式をフル辞書へそのまま向けた。語は`Nihongo`（既存との連続性）と`Kanji`（フル辞書で最も重く候補最多）の2つをparametrizeし、閾値`LATENCY_BUDGET_MS=100.0`は語ごとに変えなかった（D-69/D-86）
- ウォームアップ破棄のコメントを書き換えた——旧根拠「sledページキャッシュ」は撤去済みのため成立せず、新根拠は「21MBのmmapのページフォルトを定常状態の計測から除くため」とした
- fcitx5起動後、その入力コンテキストで最初の1回だけのCtrl-J遅延を独立したテストで測るテストを追加（D-85）。`sekka_session_factory`がFocusInまでを済ませてqueueをクリア済みの状態でセッションを返す設計を確認したうえで、`send_text`以外の変換操作を一切挟まずに`measure_ctrl_j_latency`を1回だけ呼ぶ形にした
- `_rss_breakdown`ヘルパーを追加し、`/proc/<pid>/smaps_rollup`からRss/Anonymousを読んでfile-backed分を算出、読めない場合は`/proc/<pid>/status`のVmRSSへフォールバックする。RSSに対する`assert`は一つも置いていない（D-87）
- 既存のミニ辞書遅延テスト（1本）とミニ辞書E2E全体（69本、`fulldict`マーカー12本をdeselect）が期待値無変更で全緑であることを確認した

## Task Commits

Each task was committed atomically:

1. **Task 1: フル辞書のウォーム定常遅延を`Nihongo`と`Kanji`で測る（D-69/D-86）** - `d25c461` (feat)
2. **Task 2: コールド初回のCtrl-Jを独立して測り、RSSと内訳を記録する（D-85/D-87）** - `355c133` (feat)

## Files Created/Modified
- `e2e/test_full_dict_latency.py` - フル辞書でのSC5/SC-001（ウォーム定常2本＋コールド初回1本）とD-87のRSS記録（新規、3テスト）

## 実測値の記録

**ウォーム定常（20サンプル、中央値/最大値/最小値、ms）:**

| 語 | 中央値 | 最大値 | 最小値 |
|---|---|---|---|
| Nihongo | 0.642〜0.673 | 0.817〜0.848 | 0.446〜0.465 |
| Kanji | 1.553〜1.699 | 1.878〜2.052 | 1.232〜1.233 |

（2回の`verify`実行での揺れをそのまま範囲で記載。いずれも100ms未満）

**コールド初回:** 0.746ms（100ms未満）

**RSSと内訳（コールド初回テスト実行時点）:** 合計 28,628kB、file-backed 12,924kB、anonymous 15,704kB

**Rust層実測（03-CONTEXT.md §Ⅰ）との桁の関係:**
E2Eの計測区間はDBusの往復（`ProcessKeyEvent`送信）とfcitx5自身のイベントループ・シグナル配送を含むため、Rust層（`libsekka`単体）より大きくなるのが当然である。
- `Nihongo`: Rust層192µs → E2E中央値642〜673µs（約3.3〜3.5倍、差分約450〜480µs）
- `Kanji`: Rust層1.32ms → E2E中央値1.553〜1.699ms（約1.18〜1.29倍、差分約233〜379µs）

**注目点:** 絶対値での上乗せ幅（約230〜480µs）は語の重さ（あいまい検索コスト）によらずほぼ一定であり、DBus往復・イベントループのオーバーヘッドが「語に依存しない固定コスト」として乗っていることと整合する。倍率で見るとNihongoの方が大きく見えるのは、Rust層自体の絶対値が小さい（192µs）ため固定コストの相対比率が高く出るだけである。
コールド初回（0.746ms）はウォームNihongo中央値（0.642〜0.673ms）とほぼ同水準で、21MBのmmapページフォルトによる追加コストは本実測では100µs未満と小さかった。二分探索は175,789件に対して高々log2オーダーのページ probe（数十KB程度）しか触れないため、21MB全体を読み込むわけではない構造的な理由と整合する。

## Decisions Made
- `sekka_session_factory`の実装（FocusInまで済ませてqueueクリア済みの状態を返す）を確認したうえで、コールド計測はその直後に`send_text`以外の操作を挟まず`measure_ctrl_j_latency`を1回だけ呼ぶ設計にした
- RSS内訳の取得は`smaps_rollup`優先・`status`フォールバックとし、取得失敗時も例外にせず空辞書を返すことで「RSSは合否ではない」というD-87の性質をコード構造でも保った
- 閾値は`LATENCY_BUDGET_MS=100.0`の1つに統一し、語ごと・テストごとの分岐を作らなかった

## Deviations from Plan

None - plan executed exactly as written。

## Issues Encountered
None

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- SC5/SC-001がフル辞書の最悪ケース（`Kanji`）とコールド初回の両方を含めて満たされていることを実測で固めた
- RSS実測値（28,628kB）はPROJECT.mdの制約（20MB以下）を超えているが、D-87の決定どおり本フェーズの合否判定には昇格させていない。file-backed分（12,924kB）はメモリ圧迫時に回収可能であり、mmapがファイルバックドである構造上の性質どおりの結果である。将来RSSを合否判定へ昇格させる場合は本ファイルの記録コードがそのまま使える
- FR-005はshared-idゲート（requirements.ready-ids、0/1 ready）により本プランでは`requirements.mark-complete`を実行していない。03-06の完了を待つ
- 03-06（FR-005/FR-010/FR-011/FR-015の集約）が本プランの実測値（ウォーム定常・コールド初回・RSS内訳）を参照できる状態になった

---
*Phase: 03-dictionary-fuzzy-search*
*Completed: 2026-09-23*

## Self-Check: PASSED

- FOUND: e2e/test_full_dict_latency.py
- FOUND commit: d25c461
- FOUND commit: 355c133
