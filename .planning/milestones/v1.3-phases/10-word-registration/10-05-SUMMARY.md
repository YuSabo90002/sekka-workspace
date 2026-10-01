---
phase: 10-word-registration
plan: 05
subsystem: input-method
tags: [python, pytest, fcitx5, word-registration, user-dict, sled, symspell, e2e]

# Dependency graph
requires:
  - phase: 10-01
    provides: "登録の入口・入れ子構造・Enterでの確定・record_registration（D-182）・登録直後のsave"
  - phase: 10-02
    provides: "取消・候補ウインドウ中のC-r・候補getterの委譲"
  - phase: 10-03
    provides: "handle_registration_keyの最終形・再帰登録"
  - phase: 10-04
    provides: "フォーカス喪失(D-180)・明示リセット(D-181)の後始末"
provides:
  - "隔離fcitx5のE2E 5本（REG-06〜REG-09、D-182/D-183）: dump による重複なしの直接確認、学習済み読みでも登録語が第1候補（大文字・小文字の両入力）、あいまい一致、SIGTERM/SIGKILL再起動後の永続化"
  - "補助 `_石火を登録する(session)` / `_ダンプする(tool_path, user_dict_path)`（`test_learning_persistence.py::_ダンプする` と同じ形、import はしない）"
affects: ["10-06"]

# Actuals (#2632)
actuals:
  tokens: 4350
  tasks: 2
  commits: 2
  plan_head_before: 2e3759a33fbec2656aa610459e33bfd5cf11b722

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "登録のE2Eは16打鍵の共通ヘルパー `_石火を登録する(session)` に集約し、重複・第1候補・あいまい一致・再起動の4観点それぞれで使い回す（打鍵列そのものの重複記述を避ける）"
    - "dump による直接確認は `sekka-dict-tool dump` の標準出力（読み・語・頻度のタブ区切り3列）をタプルのリストに変換し、`(reading, word)` でフィルタして行数・頻度をassertする"

key-files:
  created: []
  modified:
    - e2e/test_word_registration.py

key-decisions:
  - "`_ダンプする` は `test_learning_persistence.py` の同名関数と完全に同じ実装（subprocess.run → タブ区切り3列 → `list[tuple[str, str, int]]`）だが、プランの禁止事項（既存E2Eを変えない・importしない）に従い、このファイルに独立してコピーした"
  - "REG-06のE2Eでは、_terminate_process の呼び出し名を `name=\"fcitx5-reg06\"` にした（`test_登録した語がSIGTERM再起動後も残る` では、プラン本文が明示した `name=\"fcitx5\"` をそのまま使った）"
  - "REG-09のSIGTERMテストは、プラン本文が明示したとおり `_terminate_process` の完全終了待ちのあとにも `wait_for_exit=session1.proc` を渡した（冗長だが、既に終了したプロセスへの `Popen.wait()` は即座に返るため実害はなく、プランの指定に従った）"

requirements-completed: [REG-06, REG-07, REG-08, REG-09]

coverage:
  - id: D1
    description: "同じ（読み, 単語）を重ねて登録しても、ユーザー辞書ファイルの中身（sekka-dict-tool dump）でその組の行がちょうど1行のままで、頻度は「その読みの最大頻度＋1」を繰り返す（REG-06 / D-182）。C-r前に確定表示していた候補の行はできない"
    requirement: "REG-06"
    verification:
      - kind: e2e
        ref: "e2e/test_word_registration.py::test_同じ読みと単語を重ねて登録しても辞書に重複ができない"
        status: pass
    human_judgment: false
  - id: D2
    description: "その読みで別の語を学習済みでも、登録した語が次回の変換で第1候補になる。大文字を含む入力（Sekka）でも、すべて小文字の入力（sekka、D-07でひらがなが優先する条件下）でも、辞書の語の群の先頭になる（REG-07 / D-183）"
    requirement: "REG-07"
    verification:
      - kind: e2e
        ref: "e2e/test_word_registration.py::test_別の語を学習済みの読みでも登録した語が第1候補になる"
        status: pass
    human_judgment: false
  - id: D3
    description: "登録した語は、同じプロセスのまま打ち間違い（SymSpell距離1）のあいまい一致でも候補に出る。索引（roman_index/symspell_index）が登録の直後に反映される（REG-08）"
    requirement: "REG-08"
    verification:
      - kind: e2e
        ref: "e2e/test_word_registration.py::test_登録した語がローマ字の揺れでも候補に出る"
        status: pass
    human_judgment: false
  - id: D4
    description: "登録した語は、fcitx5をSIGTERMで終了して同じユーザー辞書で起動し直しても、次回の変換で第1候補として残る（REG-09）"
    requirement: "REG-09"
    verification:
      - kind: e2e
        ref: "e2e/test_word_registration.py::test_登録した語がSIGTERM再起動後も残る"
        status: pass
    human_judgment: false
  - id: D5
    description: "登録した語は、fcitx5をSIGKILLで強制終了して同じユーザー辞書で起動し直しても、次回の変換で第1候補として残る（REG-09 / Claude's Discretionの登録直後の明示save）。学習のSIGKILL（記録専用）と違い、このテストは合否に含める"
    requirement: "REG-09"
    verification:
      - kind: e2e
        ref: "e2e/test_word_registration.py::test_登録した語がSIGKILL後も残る"
        status: pass
    human_judgment: false
  - id: D6
    description: "フェーズの最後の自動ゲートとして、3層ゲート（cargo test / ctest / pytest e2e）が全て緑"
    verification:
      - kind: unit
        ref: "libsekka cargo test（lib 395 passed）"
        status: pass
      - kind: integration
        ref: "ctest --test-dir fcitx5-sekka/build（75 passed）"
        status: pass
      - kind: e2e
        ref: "pytest e2e（158 passed + 1 xfailed）"
        status: pass
    human_judgment: false

duration: single-session
completed: 2026-09-29
status: complete
---

# Phase 10 Plan 05: 単語登録の永続化とあいまい一致のE2E Summary

**隔離fcitx5を実際に終了・起動し直すE2E 5本で、登録した語がユーザー辞書ファイルの中身として重複なく残り、学習済みの読みでも第1候補になり、あいまい一致でも見つかり、SIGTERMでもSIGKILLでも再起動後に生き残ることを固定した**

## Performance

- **Duration:** single-session
- **Started:** 2026-09-29
- **Completed:** 2026-09-29
- **Tasks:** 2/2
- **Files modified:** 1

## Accomplishments

- 補助 `_石火を登録する(session)`（10-01のトレーサーと同じ16打鍵。Enter前のどのステップにもCommitString/ForwardKeyが無いことをassert）と `_ダンプする(tool_path, user_dict_path)`（`sekka-dict-tool dump` の出力を読み・語・頻度のタプルへ変換）を新設し、以後のE2E 5本すべてで使い回した
- `test_同じ読みと単語を重ねて登録しても辞書に重複ができない`（REG-06 / D-182）: 同じ（せっか, 石火）を2回登録したあとfcitx5を完全終了させ、dumpで直接開いた行がちょうど1行・頻度2であること、C-r前の確定表示（せっか, 赤化）の行が無いことを固定した
- `test_別の語を学習済みの読みでも登録した語が第1候補になる`（REG-07 / D-182 / D-183）: 「赤化」を2回学習済みの読みでも、登録した「石火」が大文字入力（Sekka）・小文字入力（sekka、D-07でひらがな群が優先する条件下でも辞書の語の群の先頭）のどちらでも第1候補になることを固定した
- `test_登録した語がローマ字の揺れでも候補に出る`（REG-08）: 「りなっくす」で登録した「Linux」が、同じプロセスのまま打ち間違い「りなくす」（SymSpell距離1）の候補に、再起動しなくても出ることを固定した
- `test_登録した語がSIGTERM再起動後も残る` / `test_登録した語がSIGKILL後も残る`（REG-09）: どちらの終了経路でも、再起動したfcitx5で「石火」が第1候補になることを固定した。SIGKILLは学習のSIGKILLテスト（記録専用）と違い、登録直後の明示save（10-01のClaude's Discretion）があるため合否に含めた
- フェーズの最後の3層ゲートを通した: `cargo test` lib 395 passed（10-04終了時と同数、回帰なし）、ctest 75 passed（回帰なし）、pytest 158 passed + 1 xfailed（153+1xfail → 158+1xfail、+5が本プラン新規）。`test_word_registration.py` は24件（23本、取消の2パラメータ含む）すべてPASSED

## Task Commits

Each task was committed atomically:

1. **Task 1: 同じ組の再登録で重複ができないこと（dump、REG-06）と、学習済みの読みでも登録した語が第1候補になること（REG-07 / D-182 / D-183）を E2E で固める** - `ad8fb2a` (test)
2. **Task 2: 登録した語があいまい一致でも候補に出ること（REG-08）と、SIGTERM・SIGKILLのあとも残ること（REG-09）を E2E で固め、フェーズの最後の3層ゲートを通す** - `1e6911c` (test)

**Plan metadata:** _pending final commit_

_Note: 両タスクとも初回実行で全E2Eが緑になったため、実装変更を伴わないテスト追加のみの単一コミットになっている（10-01 Task 2と同じパターン）。_

## Files Created/Modified

- `e2e/test_word_registration.py` - 補助2つ（`_石火を登録する`/`_ダンプする`）、E2E 5本（REG-06/REG-07/REG-08/REG-09×2）

## Decisions Made

- `_ダンプする` は `test_learning_persistence.py` の同名関数と完全に同じ実装だが、プランの禁止事項（既存E2Eを変えない・importしない）に従い、このファイルに独立してコピーした
- `_terminate_process` の呼び出し名とSIGTERM再起動テストの `wait_for_exit` 指定は、プラン本文の明示的な指示（`name="fcitx5"`、冗長でも `wait_for_exit=session1.proc` を渡す）にそのまま従った

## Deviations from Plan

None - plan executed exactly as written（両タスクとも記述どおりの実装で初回実行から全テストが緑になり、Rule 1〜4のいずれの自動修正も発生しなかった）。

## dump で見えた（せっか, …）の行の全体（学習と登録の頻度の実測）

REG-06のE2E（`test_同じ読みと単語を重ねて登録しても辞書に重複ができない`）でのdump全行の実測:

```
[('か', '火', 2), ('せき', '石', 2), ('せっか', '石火', 2)]
```

- `('せっか', '石火', 2)`: 合否対象の行。1回目の登録で「その読みの最大頻度（初期0）＋1」＝1、2回目の登録（同じ組の再登録）で「最大頻度（1）＋1」＝2。重複せずちょうど1行のまま
- `('せき', '石', 2)` と `('か', '火', 2)`: 合否対象ではないが、`_石火を登録する` を2回呼んだ副作用として実測された行。10-04-SUMMARYが記録した実測（[実測・Rule 1]「登録の内側の段でいったん候補をCtrl-Jで確定表示させたあと続けて文字を打つと、D-12の単一flush点が発火し、通常のD-34学習経路（`flush_last_commit`→`record_selection`）でユーザー辞書に書き込まれる」）どおりの経路で、内側の段（`Seki`→`Ka`と続けて打つ）が通常学習として2回ずつ記録されたもの。`record_registration`（D-182、最大＋1）ではなく通常の `record_selection`（＋1）の経路であり、本プランの合否判定（（せっか, 石火）の行数・頻度、（せっか, 赤化）の不在）には影響しない
- `（せっか, 赤化）` の行は無い（C-r前の候補は学習しない、D-179/D-181と同じ規律）ことをdumpで直接確認した

## SIGKILLのテストを合否に含めた理由と学習のSIGKILL（記録専用）との違い

学習の記録は `flush_last_commit` の確定ごとの操作で、sledの既定の定期フラッシュ（`flush_every_ms` 既定500ms）に頼っている。そのため直近の書き込み窓はSIGKILLで原理的に消えうる（`test_SIGKILL後の学習の残存を記録する` が記録専用＝合否に含めない理由）。

対して登録（`finish_registration`）は、10-01のClaude's Discretionで決めたとおり、`record_registration` がOkを返した直後に同じ辞書の `save()`（`db.flush()`）を明示的に呼ぶ。これはREG-09を強制終了に対しても確実にするための決定であり、SIGKILLでも登録の書き込みが決定的に残ることが保証されている。本プランの `test_登録した語がSIGKILL後も残る` は、この明示saveの効果を実プロセスで確認するテストであり、記録専用ではなく合否に含めた。

## フェーズのE2E一覧（ノード ID）と3層ゲートの要約

`test_word_registration.py` の24件（23本、`test_取消で確定表示中の候補へ戻り何も確定も登録もしない` がEsc/Ctrl-Gの2パラメータ）:

1. test_石火を登録してアプリへ確定し次の変換で第1候補になる（10-01）
2. test_取消で確定表示中の候補へ戻り何も確定も登録もしない[Esc]（10-02）
3. test_取消で確定表示中の候補へ戻り何も確定も登録もしない[Ctrl-G]（10-02）
4. test_候補ウインドウ中から入った登録を取り消すと同じ候補を選んだウインドウへ戻る（10-02）
5. test_登録中の候補ウインドウのEscはウインドウだけを閉じる（10-02）
6. test_単語欄が空のEnterは何もしない（10-02）
7. test_送り仮名つきの入力ではCtrlRは何もしない（10-02）
8. test_未変換のローマ字のままEnterするとローマ字のまま登録される（10-02）
9. test_登録中の候補ウインドウで選んだ候補をEnterでそのまま登録する（10-02）
10. test_入力位置のプリエディットに対応しないアプリでは読みと単語をまとめてポップアップに出す（10-02）
11. test_再帰登録で石を登録してから石火を登録する（10-03）
12. test_再帰登録の内側の取消は外側のCtrlR直前の状態へ戻る（10-03）
13. test_登録中のBackSpaceは内側が空なら単語欄の末尾を消す（10-03）
14. test_登録中にアプリへ送られるはずのキーは何もしない（10-03）
15. test_登録中の記号キーは内側が空でも単語欄の末尾に足す（10-03）
16. test_登録中の候補ウインドウのCtrlMは決定だけで登録しない（10-03）
17. test_登録中のフォーカス喪失は何も確定せず登録もしない（10-04）
18. test_登録中の明示リセットは入力位置の読みだけを確定する（10-04）
19. test_再帰登録中の明示リセットもいちばん外側の読みだけを確定する（10-04）
20. test_同じ読みと単語を重ねて登録しても辞書に重複ができない（本プラン、REG-06）
21. test_別の語を学習済みの読みでも登録した語が第1候補になる（本プラン、REG-07）
22. test_登録した語がローマ字の揺れでも候補に出る（本プラン、REG-08）
23. test_登録した語がSIGTERM再起動後も残る（本プラン、REG-09）
24. test_登録した語がSIGKILL後も残る（本プラン、REG-09）

3層ゲートの要約:
- `cargo test`（libsekka）: lib 395 passed（10-04終了時と同数、doc test 19 passed、回帰なし）
- `ctest --test-dir fcitx5-sekka/build`: `100% tests passed, 0 tests failed out of 75`
- `pytest e2e`: `158 passed, 1 xfailed in 114.19s`（既存のxfailはPhase 03.1由来で本プランと無関係）

## Issues Encountered

None。両タスクとも初回実行から全E2Eが緑で、デバッグや期待値調整は不要だった。

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- 本プランでREG-06〜REG-09の4要件が完了し、Phase 10の要件（REG-01〜REG-10）は全て完了した
- 残るのは10-06（D-170/D-171の見た目の実機UAT、gedit/Alacritty）のみ
- `cargo test` lib: 395 passed（変更なし）
- ctest: 75 passed（変更なし）
- pytest: 158 passed + 1 xfailed（153+1xfail → 158+1xfail、+5が本プラン新規）
- Ready for 10-06

---
*Phase: 10-word-registration*
*Completed: 2026-09-29*

## Self-Check: PASSED

- Modified file found on disk: `e2e/test_word_registration.py`.
- Both task commit hashes found in git log (`ad8fb2a`, `1e6911c`).
- Re-ran all `<acceptance_criteria>` / `<verify>` blocks from PLAN.md: Task 1 verify (build + `pytest -k "重複ができない or 第1候補になる"`) PASS — 3/3 PASSED including the tracer. Task 2 verify (build + 3-layer gate + node-id checks + structural prohibition grep) PASS — cargo test lib 395 passed, ctest 100% (75), pytest 158 passed + 1 xfailed, `test_word_registration.py` 24 PASSED lines, no `Popen`/`dbus-run-session` in the new file, `e2e/conftest.py`/`dbus_helpers.py`/fixtures/`test_learning_persistence.py` unchanged since `dca2f8e`, REG-06/REG-08/REG-09 all present in docstrings.
- Plan-level `<verification>` (dump stays 1 row on re-registration / learned-reading first-candidate incl. lowercase group order / fuzzy match / SIGTERM+SIGKILL persistence / 3-layer gate green) re-confirmed against the fresh gate run above.
