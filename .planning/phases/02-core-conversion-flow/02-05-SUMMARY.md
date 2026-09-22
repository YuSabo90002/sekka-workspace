---
phase: 02-core-conversion-flow
plan: 05
subsystem: testing
tags: [pytest, jeepney, dbus, fcitx5, e2e, keymap]

# Dependency graph
requires:
  - phase: 02-core-conversion-flow (plan 01)
    provides: ROADMAP Phase 2の改訂後SC3/SC4の正文、ハイフン`-`の文字キー分類の確定結果
  - phase: 02-core-conversion-flow (plan 03)
    provides: e2e/conftest.pyのsekka_session fixture、e2e/dbus_helpers.pyのヘルパー群（process_key/send_text/drain_all/drain_until/candidates_from_client_side_ui）
provides:
  - 選び直しモードのキーマップ（D-09）全分岐（次候補3/前候補1/確定2/取消3/直接切替6/その他のキー1/01.1 D-06の1）を候補列indexベースで固定するE2Eテスト
  - 確定表示状態のキー種別（非文字キー5/文字キー13）と単一フラッシュ点（D-12）の不変条件、D-03（ローマ字入力中の非文字キー）を固定するE2Eテスト（e2e/test_key_operations.py）
  - D-48共通不変条件（候補0件・DeleteSurroundingText不到着）を1箇所の共通ヘルパーに集約するパターン
affects: [02-06, 02-07]

# Actuals (#2632)
actuals:
  tokens: 5035
  tasks: 2
  commits: 2
plan_head_before: e65f05098497e68f34ebeeb8c886ea313ff23ce4

tech-stack:
  added: []
  patterns:
    - "選び直しモードの候補移動テストは候補列を`candidates_from_client_side_ui`で動的に取得し、ハードコードした候補文字列ではなくindexの増減（cursor+1/cursor-1）で判定する設計にした（D-49の粒度をキー操作テストにも適用。フュジー検索が候補数を変動させても壊れない）"
    - "D-48の共通不変条件（確定表示状態の候補0件・DeleteSurroundingText不到着）は`_assert_common_invariants`という単一のヘルパー関数に集約し、確定表示状態へ入る`_enter_committed_display`と各テストの実行後の両方から呼ぶ形にした（個別テストに散らさない）"
    - "1ファイル2タスクの構成では、Task 1相当のテスト群だけを含むバージョンで検証・コミットしてから、Task 2相当のテスト群を追記してコミットする2段階の書き方にし、タスクごとのアトミックコミットとPLAN.mdの`<action>`粒度を一致させた"

key-files:
  created:
    - e2e/test_key_operations.py
  modified: []

key-decisions:
  - "候補移動（次候補/前候補）の期待値はハードコードした候補列ではなく、選び直しモード入場時に`candidates_from_client_side_ui`で取得した候補列とcursor indexを使って書いた（D-49）。直接切替（Ctrl-A/U/I/K/L/E）は種別ごとに一意に決まる文字列（日本語/にほんご/ニホンゴ/Nihongo/Ｎｉｈｏｎｇｏ）をplan本文の期待値どおり明示的に書いた"
  - "01.1 D-06（確定発火後の再Ctrl-Jは選び直しを始めない）のテストは、コミット発火に非文字キー（Enter）を使い、ローマ字バッファを空のまま保つことで、続くCtrl-Jが未消費（consumed=False）かつ候補ウィンドウが一切出ないことを直接検証する設計にした。文字キーでコミットを発火させると新しいローマ字バッファが残り、次のCtrl-Jが別の変換を開始してしまい意図した検証にならないため"
  - "確定表示状態の非文字キーテスト（Task 2 A）では、コミット後のプリエディットが空になることを`UpdateFormattedPreedit`シグナルが届いた場合のみ厳密にassertする設計にした（届かなかった場合にfalse negativeで停止させないための防御的分岐だが、実測ではいずれのキーでも同シグナルが空リストで届いた）"

requirements-completed: []  # FR-003は02-01(完了)/02-05(本プラン)/02-06/02-07の宣言元プランが揃うまでshared-idゲートでPending

coverage:
  - id: D1
    description: "選び直しモードのキーマップ（D-09）の全分岐（次候補=Ctrl-J/Ctrl-N/Space、前候補=Ctrl-P、確定=Enter/Ctrl-M、取消=Ctrl-G/q/Esc、直接切替=Ctrl-A/U/I/K/L/E、その他のキー、01.1 D-06の確定直後のみ制約）が、隔離fcitx5への実打鍵でD-47/D-48/D-49どおりに検証されている"
    requirement: "FR-003"
    verification:
      - kind: e2e
        ref: "e2e/test_key_operations.py (Task 1相当、17 parametrizeケース、direnv exec . pytest e2e/test_key_operations.py -v)"
        status: pass
    human_judgment: false
  - id: D2
    description: "確定表示状態（Ctrl-J直後）のキー種別（非文字キー5種はコミットに続けて転送、文字キー13種は転送されず新しい入力の1文字目になる）と、D-12の単一フラッシュ点（同じ語が2回コミットされない）、D-03（ローマ字入力中の非文字キーはローマ字のまま確定＋転送）がE2Eで固定されている"
    requirement: "FR-003"
    verification:
      - kind: e2e
        ref: "e2e/test_key_operations.py (Task 2相当、20 parametrizeケース、direnv exec . pytest e2e/test_key_operations.py -v)"
        status: pass
    human_judgment: false
  - id: D3
    description: "D-48の共通不変条件（確定表示状態の候補0件・DeleteSurroundingText不到着）が専用テストに閉じ込められず、`_assert_common_invariants`という単一のヘルパーから全テストに効いている"
    verification:
      - kind: e2e
        ref: "e2e/test_key_operations.py の _assert_common_invariants 関数（_enter_committed_displayと各テストのAssertブロックから呼ばれる）"
        status: pass
    human_judgment: false

# Metrics
duration: single-session
completed: 2026-09-22
status: complete
---

# Phase 2 Plan 5: 選び直しモードのキーマップと確定表示状態のキー種別の実測固定 Summary

**隔離fcitx5に対して選び直しモードの全キーマップ（D-09、次候補/前候補/確定/取消/直接切替/その他）と、確定表示状態のキー種別・単一フラッシュ点（D-12/D-28/D-03）を、37件のE2Eテストで実装変更なしに固定した**

## Performance

- **Duration:** single-session
- **Started:** 2026-09-22（頃）
- **Completed:** 2026-09-22T16:17:45Z
- **Tasks:** 2
- **Files modified:** 1（新規）

## Accomplishments
- `e2e/test_key_operations.py`（Task 1）: 選び直しモードのキーマップ（D-09）を17ケースで固定した。候補移動（Ctrl-J/Ctrl-N/Space=次候補、Ctrl-P=前候補）は候補列indexベースで検証し、確定（Enter/Ctrl-M）が`CommitString`も`ForwardKey`（改行）も出さずに確定表示状態へ戻ることを01.3-UATテスト4bの本家準拠挙動どおりに確認、取消（Ctrl-G/q/Esc）が元の第1候補に戻し削除も再コミットもしないことを確認、直接切替（Ctrl-A/U/I/K/L/E）が対応する種別の候補（漢字/ひらがな/カタカナ/半角英字/全角英字）へ切り替わることを確認、その他のキーでの確定と01.1 D-06（確定発火後の再Ctrl-Jは選び直しを始めない）を確認した
- `e2e/test_key_operations.py`（Task 2、追記）: 確定表示状態のキー種別を20ケースで固定した。非文字キー5種（Enter/Space/Esc/Tab/右矢印）がコミットに続けて転送されること、文字キー13種（英字/数字/記号 `.` `,` `@` `:` `!` `[` `]` `?` `;` `'` `-`）が転送されず新しい入力の1文字目になること、D-12の単一フラッシュ点により「日本語」が通算1回しかコミットされないこと、D-03（ローマ字入力中の非文字キーはローマ字のまま確定＋転送）を確認した
- D-48の共通不変条件（確定表示状態の候補0件・`DeleteSurroundingText`不到着）を`_assert_common_invariants`という単一のヘルパー関数に集約し、専用テストに閉じ込めず全テストから呼ぶ形にした
- 37件すべてが初回実装で緑になり、`libsekka`/`fcitx5-sekka`のproductionコードは1行も変更していない。「E. 赤になったときの扱い」の手順（`.planning/debug/`への診断記録・xfailマーカー付与）を使う場面はなかった

## Task Commits

Each task was committed atomically:

1. **Task 1: 選び直しモードのキーマップ（D-09）を E2E で固定する** - `bfaf199` (test)
2. **Task 2: 確定表示状態のキー種別と単一コミットの不変条件を E2E で固定する** - `f7f77db` (test)

**Plan metadata:** 本コミットで確定

_Note: 1ファイル2タスクの構成につき、Task 1相当のテストのみを含むバージョンで検証・コミットしてから、Task 2相当のテストを追記して再検証・コミットする2段階で進めた。_

## Files Created/Modified
- `e2e/test_key_operations.py` - 選び直しモードのキーマップ（D-09、17ケース）と確定表示状態のキー種別・単一コミット（D-12/D-28/D-03、20ケース）のE2Eテスト、計37ケース

## Decisions Made

- 候補移動（次候補/前候補）の期待値はハードコードした候補列ではなく、選び直しモード入場時に`candidates_from_client_side_ui`で取得した候補列とcursor indexを使って書いた（D-49の粒度）。直接切替（Ctrl-A/U/I/K/L/E）は種別ごとに一意に決まる文字列をplan本文の期待値どおり明示的に書いた
- 01.1 D-06のテストは、コミット発火に非文字キー（Enter）を使い、ローマ字バッファを空のまま保つ設計にした。文字キーでコミットを発火させると新しいローマ字バッファが残り、次のCtrl-Jが別の変換を開始してしまい「選び直しを始めない」ことの直接検証にならないため
- D-48の共通不変条件チェックは`_assert_common_invariants`という単一のヘルパーに集約し、`_enter_committed_display`（確定表示状態への入場時）と各テストのAssertブロック（アクション後）の両方から呼ぶ形にした

## Deviations from Plan

None - plan executed exactly as written。テストはすべて初回実装で緑になり、production コード（`libsekka/`・`fcitx5-sekka/`）は1行も変更していない。「E. 赤になったときの扱い」（`.planning/debug/`への診断記録・xfailマーカー付与）を使う場面はなかった。

## Issues Encountered

None。ハーネス（02-03/02-04）のAPIをそのまま使い、fixtureやヘルパーの変更は不要だった。

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- ROADMAP Phase 2の改訂後SC3（選び直しのキーマップ全分岐）とSC4のうちキー種別の部分（非文字キーは転送、文字キーは新しい入力の1文字目、単一コミット）が、`direnv exec . pytest e2e/`（55 tests、全pass）で継続的に再検証できる状態になった
- ブロッカーなし。libsekka/fcitx5-sekkaの不具合は見つからなかったため、02-07（不具合修正）への引き渡し事項はない
- 02-06（記号・数字分岐）は同じ`sekka_session`/`dbus_helpers`のAPIでテスト関数を足すだけで書ける状態が維持されている
- FR-003はshared-idゲートにより、02-06/02-07が完了するまで`.planning/REQUIREMENTS.md`ではPendingのまま残る（意図どおり）

---
*Phase: 02-core-conversion-flow*
*Completed: 2026-09-22*

## Self-Check: PASSED

- FOUND: e2e/test_key_operations.py
- FOUND commit: bfaf199
- FOUND commit: f7f77db
- Re-ran acceptance criteria: `direnv exec . pytest e2e/test_key_operations.py -v`（37 passed）
- Re-ran plan-level `<verification>`: 4項目すべてpass（緑・収集37件≥35・`ForwardKey`/`DeleteSurroundingText`の文字列がファイルに存在・`libsekka`/`fcitx5-sekka`への差分0件）
- `direnv exec . pytest e2e/ -q`（55 tests, 全pass）でハーネス全体の回帰なしを確認
- テスト実行後にfcitx5/dbus-daemonプロセスが残存していないことを`ps aux`で確認（ユーザーの実デスクトップfcitx5のみ残存、無関係）
