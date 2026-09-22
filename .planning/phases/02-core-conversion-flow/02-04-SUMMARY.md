---
phase: 02-core-conversion-flow
plan: 04
subsystem: testing
tags: [pytest, jeepney, dbus, fcitx5, e2e, latency]

# Dependency graph
requires:
  - phase: 02-core-conversion-flow (plan 03)
    provides: e2e/conftest.py の sekka_session fixture、e2e/dbus_helpers.py のヘルパー群（send_text/process_key/drain_all/drain_until/assert_no_signal/candidates_from_client_side_ui/measure_ctrl_j_latency）
provides:
  - 大文字規則4パターン（nihongo/Nihongo/kanJi/OkonaU）の遅延コミット観測点をD-47の期待表どおりに固定するE2Eテスト（e2e/test_uppercase_patterns.py）
  - 選び直しモードの群順序（D-49、大文字あり/全小文字それぞれ）を性質として固定するE2Eテスト2本
  - SC2（E2E遅延100ms以下）を20サンプルの中央値・最大値で実測固定するE2Eテスト（e2e/test_latency.py）
affects: [02-05, 02-06, 02-07]

# Actuals (#2632)
actuals:
  tokens: 2725
  tasks: 2
  commits: 2
plan_head_before: 92d5e0763c43b19469478dc661b21afca95f36a9

tech-stack:
  added: []
  patterns:
    - "群順序の性質テストは全件ゴールデン固定をせず、期待する代表語（各群1語）が候補列に実在する場合のindexが昇順であることだけをassertする（D-49。libsekka側のcargo testゴールデンが並びの規則そのものを既に固定しているため二重固定を避ける）"
    - "遅延計測ループでは、計測直前に必ずqueue.clear()してから対象キーを送る。事前のsend_textやコミット後処理が残したUpdateFormattedPreeditがキューに残っていると、measure_ctrl_j_latencyのdrain_untilがそれを即座に拾って計測がほぼ0msになる（実際に最初の実装ミスで踏んだ）"

key-files:
  created:
    - e2e/test_uppercase_patterns.py
    - e2e/test_latency.py
  modified: []

key-decisions:
  - "群順序テストの期待語リストは、libsekka/src/candidate.rsのgroup_rank（KanjiConvert系: 漢字→ひらがな→カタカナ→全角英字→半角英字、HiraganaOnly系: ひらがな→カタカナ→全角英字→半角英字→漢字）とalphabet_zenkaku_candidate/alphabet_hankaku_candidateの実装（romaji_bufferの大文字小文字をそのまま保持して表示する）を読んで代表語を決めた。Nihongoの全角代表語は大文字小文字混在のＮｉｈｏｎｇｏ、全小文字はｎｉｈｏｎｇｏとした"
  - "選び直しモードへの遷移はNihongo/nihongoに対する2回目のCtrl-J送信で行った。libsekka/src/context.rsのbegin_reselectがlast_commitのindex(=0)をそのまま復元し、候補を自動的に進めないことをソースで確認したうえで、第1候補がそのまま選択された状態でUpdateClientSideUIが届くことを前提にテストを組んだ"
  - "遅延測定のクリーンアップは、コミット発火（dキー）→BackSpace（dを消す）の2段で行い、各段の後にdrain_all+queue.clear()を挟んで次ラウンドの計測に無関係なシグナルを持ち越さないようにした"

requirements-completed: [FR-002, FR-014]

coverage:
  - id: D1
    description: "大文字規則4パターン（nihongo→にほんご、Nihongo→日本語、kanJi→感じ、OkonaU→行う）が、Ctrl-J直後のUpdateFormattedPreedit（変換結果）と続く1キーでのCommitString（実際に届いた文字列）の両方でD-47どおりに検証され、Ctrl-J直後のCommitString不在（遅延コミット）と候補0件（D-48）も併せて固定されている"
    requirement: "FR-002"
    verification:
      - kind: e2e
        ref: "e2e/test_uppercase_patterns.py::test_大文字規則4パターンが遅延コミットで正しく確定する (4 parametrize cases)"
        status: pass
    human_judgment: false
  - id: D2
    description: "選び直しモードの候補列が、大文字あり（漢字→ひらがな→カタカナ→全角英字→半角英字）・全小文字（ひらがな→カタカナ→英字→漢字）それぞれで、第1候補と群順序の性質（D-49、全件ゴールデン固定なし）どおりに並んでいる"
    verification:
      - kind: e2e
        ref: "e2e/test_uppercase_patterns.py::test_大文字ありの選び直しモードで候補の群順序が崩れていない"
        status: pass
      - kind: e2e
        ref: "e2e/test_uppercase_patterns.py::test_全小文字の選び直しモードで候補の群順序が崩れていない"
        status: pass
    human_judgment: false
  - id: D3
    description: "Ctrl-JのProcessKeyEvent送信からUpdateFormattedPreedit受信までのE2E遅延が、20サンプル（先頭3回のウォームアップを除く23回中）の中央値・最大値ともに100ms未満であることが実測で確認されている（SC2）"
    requirement: "FR-014"
    verification:
      - kind: e2e
        ref: "e2e/test_latency.py::test_ctrl_jのE2E遅延が中央値と最大値ともに100ms未満である（実測: 中央値0.532ms 最大値0.700ms 最小値0.329ms）"
        status: pass
    human_judgment: false

# Metrics
duration: 25min
completed: 2026-09-22
status: complete
---

# Phase 2 Plan 4: 大文字規則4パターンとSC2遅延の実測固定 Summary

**隔離fcitx5に対して`nihongo`/`Nihongo`/`kanJi`/`OkonaU`の4パターンをD-47の遅延コミット観測点で固定し、選び直しモードの群順序をD-49の性質で固定、さらにCtrl-JのE2E遅延を20サンプルの中央値0.532ms・最大値0.700msで実測固定した**

## Performance

- **Duration:** 25 min
- **Started:** 2026-09-22T15:52:00+09:00（頃）
- **Completed:** 2026-09-23T01:01:42+09:00
- **Tasks:** 2
- **Files modified:** 2（すべて新規）

## Accomplishments
- `e2e/test_uppercase_patterns.py`: 大文字規則4パターン（`nihongo`/`Nihongo`/`kanJi`/`OkonaU`）を`pytest.mark.parametrize`で1本にまとめ、Ctrl-J後の`UpdateFormattedPreedit`・CommitString不在（遅延コミット）・候補0件（D-48）・続く1キーでの`CommitString`・`DeleteSurroundingText`不在（01.2 D-18）の5点をAAA構造で検証した
- 選び直しモードの群順序の性質テスト2本（大文字あり`Nihongo`、全小文字`nihongo`）を追加し、第1候補と群順序（D-49の粒度、全件ゴールデン固定なし）を固定した
- `e2e/test_latency.py`: SC2の遅延計測を1本追加。23回試行（先頭3回ウォームアップ除外）の20サンプルで中央値0.532ms・最大値0.700ms・最小値0.329msを実測し、100msの閾値に対して2桁以上の余裕があることを確認した
- ROADMAP Phase 2 の改訂後 SC1（大文字規則4パターン）・SC2（E2E遅延100ms以下）が、手動UATではなく同じコマンド（`direnv exec . pytest e2e/`）で何度でも回せる形で固定された

## Task Commits

Each task was committed atomically:

1. **Task 1: 大文字規則4パターンと群順序の性質をE2Eで固定する** - `c0c5d77` (feat)
2. **Task 2: SC2（E2E遅延100ms以下）を実測で固定する** - `5ea601c` (feat)

**Plan metadata:** 本コミットで確定

## Files Created/Modified
- `e2e/test_uppercase_patterns.py` - 大文字規則4パターンのE2Eテスト（parametrize 4ケース）と選び直し群順序の性質テスト2本
- `e2e/test_latency.py` - SC2（E2E遅延100ms以下）の実測テスト1本

## Decisions Made

- 群順序テストの代表語リストは、`libsekka/src/candidate.rs`の`group_rank`と`alphabet_zenkaku_candidate`/`alphabet_hankaku_candidate`の実装（`romaji_buffer`の大文字小文字をそのまま保持して表示する）をこのセッションで直接読んで決めた。`Nihongo`の全角代表語は大文字小文字混在の`Ｎｉｈｏｎｇｏ`、全小文字は`ｎｉｈｏｎｇｏ`とした
- 選び直しモードへの遷移は、確定表示状態から2回目のCtrl-Jを送ることで行った。`libsekka/src/context.rs`の`begin_reselect`が`last_commit`の選択インデックス（=0、第1候補）をそのまま復元し、選び直しに入った時点で自動的に次候補へは進めないことをソースで確認したうえでテストを設計した
- 遅延測定のクリーンアップ手順（dでコミット発火 → BackSpaceでdを消す）の各段の後に必ず`drain_all`+`queue.clear()`を挟んだ。挟まないと、次ラウンドの`measure_ctrl_j_latency`内の`drain_until`が前ラウンドの残留シグナルを即座に拾ってしまい、計測値がほぼ0msになる実装ミスを実際に踏んだため

## Deviations from Plan

None - plan executed exactly as written。テストはすべて初回実装で緑になり、production コード（`libsekka/`・`fcitx5-sekka/`）は1行も変更していない。「C. 赤になったときの扱い」の手順（`.planning/debug/`への診断記録・xfailマーカー付与）を使う場面はなかった。

## Issues Encountered

- 遅延計測の初回実装で、`measure_ctrl_j_latency`呼び出し直前に`queue.clear()`を挟み忘れると、前段（`send_text`や前ラウンドのコミット/BackSpace処理）の`UpdateFormattedPreedit`シグナルがキューに残っていて`drain_until`が即座にそれを拾ってしまい、計測値がほぼ0msに張り付く問題に気づいた。各ステップの直後に`drain_all`+`queue.clear()`を徹底することで解消した（コード自体の不具合ではなく、このプランのテストコード自身の実装ミスであり、production コードへの影響はない）

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- ROADMAP Phase 2 の SC1（大文字規則4パターン）・SC2（E2E遅延100ms以下）がE2Eテストで固定され、`direnv exec . pytest e2e/`（18 tests, 全pass）で継続的に再検証できる状態になった
- ブロッカーなし。libsekka/fcitx5-sekkaの不具合は見つからなかったため、02-07（不具合修正）への引き渡し事項はない
- 02-05（キー操作）・02-06（記号・数字分岐）は同じ`sekka_session`/`dbus_helpers`のAPIでテスト関数を足すだけで書ける状態が維持されている

---
*Phase: 02-core-conversion-flow*
*Completed: 2026-09-22*

## Self-Check: PASSED

- FOUND: e2e/test_uppercase_patterns.py
- FOUND: e2e/test_latency.py
- FOUND commit: c0c5d77
- FOUND commit: 5ea601c
- Re-ran acceptance criteria: `direnv exec . pytest e2e/test_uppercase_patterns.py e2e/test_latency.py -v`（7 passed）
- Re-ran plan-level `<verification>`: 5項目すべてpass（6件以上収集/緑、緑、4パターン入力・期待値8語すべて存在、計測区間がUpdateFormattedPreedit受信までである、libsekka/fcitx5-sekkaへの差分0件）
- テスト実行後にfcitx5/dbus-daemonプロセスが残存していないことを`ps aux`で確認（ユーザーの実デスクトップfcitx5のみ残存、無関係）

