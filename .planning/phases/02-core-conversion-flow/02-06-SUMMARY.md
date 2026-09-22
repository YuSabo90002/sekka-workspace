---
phase: 02-core-conversion-flow
plan: 06
subsystem: testing
tags: [pytest, jeepney, dbus, fcitx5, e2e, symbol, number, edge-case]

# Dependency graph
requires:
  - phase: 02-core-conversion-flow (plan 01)
    provides: ROADMAP Phase 2の新SC5（記号・数字の入力形分岐）と改訂後SC4（辞書に一致がない語・未変換ローマ字）の正文
  - phase: 02-core-conversion-flow (plan 03)
    provides: e2e/conftest.pyのsekka_session fixture、e2e/dbus_helpers.pyのヘルパー群（process_key/send_text/drain_all/drain_until/candidates_from_client_side_ui）
provides:
  - D-51の記号・数字の入力形分岐（分岐3=数字のみ/分岐4=数字始まり/分岐6=記号）を固定するE2Eテスト（e2e/test_symbol_number.py）
  - 混在バッファ（nihongodesu.）が記号分岐へ落ちひらがな候補を出さないこと（D-23/D-26）を固定するE2Eテスト
  - 辞書に一致がない語（全小文字/大文字あり）でひらがなが第1候補になること、未変換ローマ字のraw確定（D-03）、記号のみバッファのraw確定（D-27）、空バッファのCtrl-Jで状態機械が壊れないことを固定するE2Eテスト（e2e/test_edge_cases.py）
affects: [02-07]

# Actuals (#2632) — chars/4 over the files actually changed, NOT a harness token count.
actuals:
  tokens: 4196
  tasks: 2
  commits: 2
plan_head_before: 7d07697e7322668cf40e875dc852e55c85620861

tech-stack:
  added: []
  patterns:
    - "選び直しモードへ入る打鍵列（送り仮名バッファ→Ctrl-J（確定表示状態、候補0件を確認）→再Ctrl-J（選び直し、候補列取得））を`_convert_and_check_committed`+`_enter_reselect`の2段ヘルパーに分け、D-47/D-48の共通不変条件をヘルパー内で毎回検証する設計にした（test_key_operations.pyの`_enter_selecting_mode`と同じ精神だが、確定表示状態での第1候補プリエディットも明示的に検証する点を追加した）"
    - "混在バッファの『ひらがな候補が1件も無い』という性質検証は、候補文字列を1つもハードコードせず、ひらがなUnicodeブロック（U+3041-U+309F）の文字が含まれるかどうかで判定する`_contains_hiragana`ヘルパーにした（D-49の粒度を保ちつつ、ミニ辞書の内容変更に対して頑健にする）"
    - "『辞書に一致がない語』のテストは、使用する読み（wakarimasen/わかりません）をモジュールdocstringとverifyのnegative grepの両方で前提として明記し、ミニ辞書に将来これらの語が追加された場合に静かに無意味化しない設計にした（D-52の性質と同じ考え方）"

key-files:
  created:
    - e2e/test_symbol_number.py
    - e2e/test_edge_cases.py
  modified: []

key-decisions:
  - "`2023`の候補は本家4件固定（D-51の明示的な例外）としてリスト全体を等値（==）で検証した。他の記号分岐（`.`/`,`）は先頭数件のみの部分一致（D-49の通常粒度）にとどめた"
  - "`2023nen`の検証を『プリエディットが二千二十三年になる』テストと『候補列に#が残っていない』テストの2本に分けた。1本にまとめず分けたのは、PLAN.mdのacceptance_criteriaが両方を独立した検証点として明記しており、片方が失敗したときにどちらの性質が壊れたかを診断しやすくするため"
  - "辞書に一致がない語として`wakarimasen`/`わかりません`を採用した。理由: (1) 全小文字→ひらがな第1候補と大文字あり→ひらがな第1候補（漢字群が空のため）の両方を同じ語幹で検証でき、group_rankの性質の違いが語彙差ではなくモード差由来であることが明確になる、(2) e2e/fixtures/mini-dict.skkに実在しないことを目視・grepの両方で確認済み"
  - "空バッファのCtrl-J検証では`process_key`の戻り値（consumed=False）を第一の観測点にし、シグナルの不在は補助的な確認にとどめた。libsekka/src/context.rsのprocess_keyのmatch式で`_ => false`に落ちることが一次情報であり、シグナルの不在はその結果として導かれる二次的な観測点であるため"

requirements-completed: [FR-001, FR-003]

coverage:
  - id: D1
    description: "D-51の記号・数字の入力形分岐（分岐6=記号「.」「,」の候補先頭並び、分岐3=「2023」の候補ちょうど4件固定、分岐4=「2023nen」のプリエディットと#置換し残しの不在）が、隔離fcitx5への実打鍵でE2E固定されている"
    requirement: "FR-003"
    verification:
      - kind: e2e
        ref: "e2e/test_symbol_number.py::test_記号ピリオドの候補が本家順で先頭4件並ぶ, ::test_記号カンマの候補が本家順で先頭2件並ぶ, ::test_数字のみの入力が本家4件固定で並ぶ, ::test_数字始まりの入力が位取り漢数字に変換される, ::test_数字始まりの候補に置換し残しのシャープが無い（direnv exec . pytest e2e/test_symbol_number.py -v）"
        status: pass
    human_judgment: false
  - id: D2
    description: "混在バッファ（nihongodesu.）が分岐2/5（ひらがな変換）を素通りして分岐6（記号）へ落ち、ひらがな候補を1件も出さないこと（D-23/D-26）がE2Eで固定されている"
    requirement: "FR-003"
    verification:
      - kind: e2e
        ref: "e2e/test_symbol_number.py::test_混在バッファがひらがな候補を出さず記号分岐へ落ちる（direnv exec . pytest e2e/test_symbol_number.py -v）"
        status: pass
    human_judgment: false
  - id: D3
    description: "辞書に一致がない語（全小文字/大文字あり）で漢字候補が無いためひらがなが第1候補になること（ROADMAP改訂後SC4）がE2Eで固定されている"
    requirement: "FR-001"
    verification:
      - kind: e2e
        ref: "e2e/test_edge_cases.py::test_辞書にない全小文字語はひらがなが第1候補になる, ::test_辞書にない大文字あり語も漢字候補が無いためひらがなが第1候補になる（direnv exec . pytest e2e/test_edge_cases.py -v）"
        status: pass
    human_judgment: false
  - id: D4
    description: "未変換ローマ字が非文字キー（Esc）でそのまま確定して転送されること（D-03）、記号のみのバッファがSpaceでraw確定されること（D-27）、空バッファのCtrl-Jで状態機械が壊れないことがE2Eで固定されている"
    requirement: "FR-001"
    verification:
      - kind: e2e
        ref: "e2e/test_edge_cases.py::test_未変換ローマ字がEscで非文字キー転送されそのまま確定する, ::test_記号のみのバッファがSpaceでraw確定される, ::test_空バッファでのCtrl_Jは何も起こさず後続の入力が正常に動く（direnv exec . pytest e2e/test_edge_cases.py -v）"
        status: pass
    human_judgment: false

# Metrics
duration: single-session
completed: 2026-09-23
status: complete
---

# Phase 2 Plan 6: D-51記号・数字の入力形分岐とエッジケースの実測固定 Summary

**隔離fcitx5に対して記号・数字の入力形分岐3種（分岐3/4/6、D-51）と辞書非一致・未変換ローマ字・空バッファの4種のエッジケースを、実装変更なしの11件のE2Eテストで固定した**

## Performance

- **Duration:** single-session
- **Started:** 2026-09-23（頃）
- **Completed:** 2026-09-23T01:27:33+09:00
- **Tasks:** 2
- **Files modified:** 2（新規）

## Accomplishments
- `e2e/test_symbol_number.py`（Task 1、6件）: 分岐6（記号）の `.` / `,` が本家と同じ並び（`．` `・` `。` `…` / `，` `、`）で候補先頭に出ることを確認し、分岐3（数字のみ）の `2023` が本家4件固定（`２０２３` / `2023` / `二〇二三` / `二千二十三`）でちょうど4件であることをD-51の明示的な例外として等値検証した。分岐4（数字始まり）の `2023nen` はプリエディットが `二千二十三年` になること、候補列のどれにも `#` の置換し残しが無いことを別テストで固定し、混在バッファ `nihongodesu.` がひらがな候補を1件も出さずに記号分岐（完全一致辞書引きのみ）へ落ちることを確認した
- `e2e/test_edge_cases.py`（Task 2、5件）: 辞書に一致がない語（全小文字 `wakarimasen` / 大文字あり `Wakarimasen`）がいずれもひらがな `わかりません` を第1候補にすることを確認した（大文字あり側は「漢字群が空なら次の群が繰り上がる」という `group_rank` の性質の検証）。未変換ローマ字（Ctrl-Jを押さず Esc）がローマ字のまま確定して転送されること（D-03）、記号のみのバッファ（`.`）が Space でそのまま raw 確定されること（D-27）、空バッファでの Ctrl-J が何も起こさず状態機械を壊さないことを確認した
- 11件すべてが初回実装で緑になり、`libsekka` / `fcitx5-sekka` の production コードは1行も変更していない。「E. 赤になったときの扱い」（`.planning/debug/` への診断記録・`xfail` マーカー付与）を使う場面はなかった
- `direnv exec . pytest e2e/ -v` で全66件（既存55件 + 本プラン11件）が緑であることを確認し、退行が無いことを確かめた

## Task Commits

Each task was committed atomically:

1. **Task 1: D-51 の記号・数字の入力形分岐を E2E で固定する** - `7780a6d` (test)
2. **Task 2: 辞書に一致がない語と未変換ローマ字のエッジケースを E2E で固定する** - `3ac3fe5` (test)

**Plan metadata:** このコミット（docs）

## Files Created/Modified
- `e2e/test_symbol_number.py` - D-51の記号・数字の入力形分岐（分岐3/4/6）と混在バッファの記号分岐フォールバックのE2Eテスト（6件）
- `e2e/test_edge_cases.py` - 辞書に一致がない語・未変換ローマ字・記号のみバッファ・空バッファのエッジケースE2Eテスト（5件）

## Decisions Made
- `2023` の候補列だけリスト全体を等値（`==`）で検証し、他の記号分岐は先頭数件の部分一致に留めた（D-51の明示的な例外とD-49の通常粒度を両立させる）
- 辞書に一致がない語として `wakarimasen` / `わかりません` を採用し、モジュールdocstringとverifyのnegative grepの両方でミニ辞書に無いことを前提として明記した
- 混在バッファの「ひらがな候補が1件も無い」検証は候補文字列をハードコードせず、Unicodeのひらがなブロック判定にした（ミニ辞書の内容変更への頑健性）

## Deviations from Plan

None - plan executed exactly as written。すべてのテストが実装変更なしで初回緑になり、「E. 赤になったときの扱い」の手順（診断記録・xfailマーカー・02-07への引き渡し）は一度も発動しなかった。

## Issues Encountered
None

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- ROADMAP Phase 2 の新SC5（記号・数字の入力形分岐）と改訂後SC4のエッジケース部分が自動テストで固定され、以降のフェーズでの回帰が即座に検出できるようになった
- production コードには一切手を入れていないため、02-07（不具合修正フェーズ）へ引き渡す項目は無い
- 02-01〜02-06で ROADMAP Phase 2 の全成功基準（SC1〜SC5）が自動テストで固定された。次は02-07での仕上げ・全体再検証、または `/gsd-verify-work` でのフェーズ全体確認に進める状態

---
*Phase: 02-core-conversion-flow*
*Completed: 2026-09-23*

## Self-Check: PASSED

- FOUND: e2e/test_symbol_number.py
- FOUND: e2e/test_edge_cases.py
- FOUND: 7780a6d (Task 1 commit)
- FOUND: 3ac3fe5 (Task 2 commit)
- `direnv exec . pytest e2e/ -v` — 66 passed (既存55件 + 本プラン11件、退行なし)
