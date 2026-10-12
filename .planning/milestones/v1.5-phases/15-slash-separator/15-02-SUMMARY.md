---
phase: 15-slash-separator
plan: 02
subsystem: testing
tags: [e2e, pytest, jeepney, fcitx5, dbus, slash-separator, three-layer-gate]

requires:
  - phase: 15-slash-separator
    provides: "15-01 のスラッシュ区切りの実装（D-219〜D-222）、統合テスト18本、E2E のトレーサー1本と辞書フィクスチャ slash_dict_db"
provides:
  - "e2e/test_slash_separator.py の E2E 18本（15-01 のトレーサー1本＋このプランの17本）。隔離 fcitx5 の CommitString・UpdateFormattedPreedit・UpdateClientSideUI・ForwardKey と handled の数を、D-224 の9行と D-220〜D-227 の各場面で固定"
  - "補助 `_CAP_CLIENT_UNFOCUS_COMMIT`・`_panel_preedit`・`_メソッドを呼ぶ`（FocusOut／FocusIn／Reset）"
  - "build_command の後の3層ゲート全緑（TEST-07）"
affects: [VERIFICATION, 16-realtime-guide]

plan_head_before: 24906e2119f0e4e013e0916e6fef3187e26aa17c

actuals:
  tokens: 6700
  tasks: 2
  commits: 2

tech-stack:
  added: []
  patterns:
    - "フォーカス喪失の E2E は SetCapability で CAPS_FOR_E2E | _CAP_CLIENT_UNFOCUS_COMMIT を立て、fcitx5 本体の確定が Sekka 自身の判断（D-14）を隠さないようにする"
    - "何も変わらないキーの後は UpdateFormattedPreedit が無いので、None か空文字を空 preedit として扱う（Pitfall 9）"

key-files:
  created: []
  modified:
    - e2e/test_slash_separator.py

key-decisions:
  - "期待値は実測に合わせて書き換えず、15-01 の統合テストと同じ導出値で書いた。18本すべてが初回で PASSED し、止まる条件は発火していない"
  - "空 preedit の判定は `_preedit_は空`（UpdateFormattedPreedit が無いか、テキストが空文字）に1か所へ集約した。信号が無い場合と空の信号の両方を許すだけで、保留の `/` が残っているときは落ちる"

patterns-established:
  - "フェーズ専用の E2E は新規ファイルに置き、conftest.py・dbus_helpers.py は import だけして変えない"

requirements-completed: [SLASH-01, SLASH-02, SLASH-03, SLASH-04, SLASH-05, TEST-07]

coverage:
  - id: D1
    description: "D-224 の2〜9行（Z//Nihongo、Nihongo Ctrl-J / Eigo、https://example.com、行頭の /、a/b/c Ctrl-J、and/or 空白、usr/bin Enter、and/or/Z/c/）が隔離 fcitx5 の E2E で打鍵数ごとに固定されている"
    requirement: "SLASH-01"
    verification:
      - kind: e2e
        ref: "e2e/test_slash_separator.py#test_二つ目のスラッシュは保留を文字として確定し新しく保留する"
        status: pass
      - kind: e2e
        ref: "e2e/test_slash_separator.py#test_httpsの後のスラッシュ二つは20打で文字として出る"
        status: pass
      - kind: e2e
        ref: "e2e/test_slash_separator.py#test_CtrlJは直前のスラッシュ一つだけを捨てる"
        status: pass
    human_judgment: false
  - id: D2
    description: "保留の後の空白・Enter・Esc で `/` が文字として1回だけ出て、Enter・Esc は ForwardKey も出す。and/or/Z/c/ は11打で最後の `/` が保留に残る"
    requirement: "SLASH-02"
    verification:
      - kind: e2e
        ref: "e2e/test_slash_separator.py#test_空白とEnterとEscで保留したスラッシュが文字として出る"
        status: pass
      - kind: e2e
        ref: "e2e/test_slash_separator.py#test_andorZcの11打で最後のスラッシュが保留に残る"
        status: pass
    human_judgment: false
  - id: D3
    description: "`/` の連鎖と、後ろが空の保留への Ctrl-J（消費して何も変えない）"
    requirement: "SLASH-03"
    verification:
      - kind: e2e
        ref: "e2e/test_slash_separator.py#test_後ろが空の保留へのCtrlJは消費して何も変えない"
        status: pass
      - kind: e2e
        ref: "e2e/test_slash_separator.py#test_二つ目のスラッシュは保留を文字として確定し新しく保留する"
        status: pass
    human_judgment: false
  - id: D4
    description: "バッファが空の `/` は従来どおり（行頭は2回とも handled=False で何も出ない、変換直後と再選択中は「日本語/」の1回の確定で保留にならない）"
    requirement: "SLASH-04"
    verification:
      - kind: e2e
        ref: "e2e/test_slash_separator.py#test_行頭のスラッシュ二つはどちらもアプリへ素通しする"
        status: pass
      - kind: e2e
        ref: "e2e/test_slash_separator.py#test_変換直後のスラッシュは確定に連結され保留にならない"
        status: pass
      - kind: e2e
        ref: "e2e/test_slash_separator.py#test_選び直し中のスラッシュは候補を確定して文字として出る"
        status: pass
    human_judgment: false
  - id: D5
    description: "BackSpace（変換後・再選択中・保留だけ）・FocusOut・Reset・Ctrl-R（変換後・変換前）・単語登録中の `/` で、`/` が二重に出たり黙って消えたりしない（D-222/D-161/D-222a/D-225/D-226/D-227）"
    requirement: "SLASH-05"
    verification:
      - kind: e2e
        ref: "e2e/test_slash_separator.py#test_保留から変換した後のBackSpaceはスラッシュごと戻る"
        status: pass
      - kind: e2e
        ref: "e2e/test_slash_separator.py#test_選び直し中のBackSpaceもスラッシュごと戻る"
        status: pass
      - kind: e2e
        ref: "e2e/test_slash_separator.py#test_保留のスラッシュだけが残るときのBackSpaceは消費してプリエディットを空にする"
        status: pass
      - kind: e2e
        ref: "e2e/test_slash_separator.py#test_フォーカス喪失では確定済みの左だけが残る"
        status: pass
      - kind: e2e
        ref: "e2e/test_slash_separator.py#test_明示リセットでは保留のローマ字を出さず変換結果は確定する"
        status: pass
      - kind: e2e
        ref: "e2e/test_slash_separator.py#test_保留から変換した後のCtrlRは読みにスラッシュを含めない"
        status: pass
      - kind: e2e
        ref: "e2e/test_slash_separator.py#test_変換前の保留中のCtrlRはそのまま確定してCtrlRを転送する"
        status: pass
      - kind: e2e
        ref: "e2e/test_slash_separator.py#test_登録中もスラッシュで区切ってTCPIPを登録できる"
        status: pass
    human_judgment: false
  - id: D6
    description: "TEST-07: スラッシュ区切りが libsekka の統合テスト18本と隔離 fcitx5 の E2E 18本で固定され、build_command の後の3層ゲート（cargo test / ctest / pytest）と cargo fmt・clippy が全緑"
    requirement: "TEST-07"
    verification:
      - kind: integration
        ref: "(cd libsekka && cargo test) lib 441 / sekka-dict-tool 21 / romaji_debt 3 / slash_separator 18 passed"
        status: pass
      - kind: other
        ref: "ctest --test-dir fcitx5-sekka/build --output-on-failure: 100% tests passed, 0 tests failed out of 76"
        status: pass
      - kind: e2e
        ref: "(cd e2e && pytest -v): 214 passed, 1 xfailed in 140.87s"
        status: pass
    human_judgment: false

duration: 6min
completed: 2026-10-11
status: complete
---

# Phase 15 Plan 02: スラッシュ区切りの E2E と3層ゲート Summary

**15-01 のスラッシュ区切りを、隔離 fcitx5 の E2E 18本（D-224 の9行と D-220〜D-227 の各場面を打鍵数ごとに固定）と、build_command の後の3層ゲート全緑で締めた。ソースは1行も変えていない**

## Performance

- **Duration:** 6 min
- **Started:** 2026-10-11T11:33:17Z
- **Completed:** 2026-10-11T11:39Z
- **Tasks:** 2
- **Files modified:** 1（`e2e/test_slash_separator.py` に547行を追加）

## Accomplishments

- Task 1: D-224 の2〜9行・D-221a・SLASH-02・SLASH-04・再選択中の `/`（D-220）の E2E 9本を足した。15-01 のトレーサーと合わせて10本が `build_command` の後に PASSED
- Task 2: SLASH-05（D-222・D-161・D-222a・D-225・D-226・D-227）の E2E 8本と補助 `_CAP_CLIENT_UNFOCUS_COMMIT`・`_panel_preedit`・`_メソッドを呼ぶ` を足した。E2E 18本が PASSED
- フォーカス喪失のテストは `CAPS_FOR_E2E | _CAP_CLIENT_UNFOCUS_COMMIT` を立てたセッションで、`Linux/nih` の後と `Linux/Nihongo` Ctrl-J の後の FocusOut が CommitString も ForwardKey も出さないこと、FocusIn の後の空白が handled=False（`/nih` が残っていない）ことを固定した（G-01.1-4 の回避、D-14）
- 3層ゲートが全緑。期待値は実測に合わせて書き換えておらず、18本とも初回で PASSED

## 結果行（申し送り）

**E2E（`build_command` の後、`(cd e2e && pytest test_slash_separator.py -v)`）**
- Task 1 の後: `collected 10 items` … `10 passed in 8.58s`（トレーサー1本＋9本）
- Task 2 の後: `collected 18 items` … `18 passed in 8.96s`（全18本が `test_slash_separator.py::<関数名> PASSED`）
- 15-01 の赤・変異の結果行は 15-01 の SUMMARY を参照（このプランはソースを変えていないので、赤の確認と変異の確認は 15-01 のものがそのまま有効）

**`a/b/c` Ctrl-J の P1**
- `test_CtrlJは直前のスラッシュ一つだけを捨てる` の P1（Ctrl-J 直後の preedit）は `[('ｃ', 0)]`（全角の「ｃ」）。15-01 の SUMMARY の `c` Ctrl-J の実測値 `"ｃ"` と同じ。BackSpace の後の preedit は `[("/", 0)]`、続く `c` Ctrl-J で P1 に戻る
- 確認は、検証用の `print` を一時的に足して `-s` で1本だけ流して読み、ファイルを元に戻した（追跡ファイルに残していない）

**3層ゲート（`cargo fmt --check` → `cargo clippy --all-targets -- -D warnings` → `build_command` → `test_command`）**
- `cargo fmt --check`・`cargo clippy --all-targets -- -D warnings`: 緑
- `cargo test`: lib 441 passed（1 ignored）、sekka-dict-tool 21 passed、`romaji_debt` 3 passed、`slash_separator` 18 passed、doc-tests 0
- `ctest --test-dir fcitx5-sekka/build --output-on-failure`: `100% tests passed, 0 tests failed out of 76`
- `pytest`（`-v`）: `214 passed, 1 xfailed in 140.87s (0:02:20)`（xfail は Phase 03.1 から承認済みの `test_fuzzy_search.py::test_脱落_Henkaでは変換が上位5件に含まれる`）
- 統合テスト18本（`slash_separator.rs`）と Phase 14 の `vyi_reaches_the_katakana_vi_candidate` が `... ok`

## VERIFICATION への申し送り

### 1. 要件の表記（`nihongo`／`eigo`）の注記（ユーザー判断待ち）

REQUIREMENTS.md の SLASH-01／SLASH-04、ROADMAP の成功基準1・3、15-CONTEXT.md の D-224 の `nihongo`／`eigo` は、v1.0 からの仕様（全小文字の入力はひらがなが第1候補。`all_lowercase_input_stages_hiragana_as_the_first_candidate` と `e2e/test_uppercase_patterns.py` が固定）のもとでは、`Nihongo`／`Eigo`（先頭大文字。打鍵数は同じで、Shift は数えない）を意味する。テストはすべてそれで書いた。全小文字の `Linux` `/` `nihongo` Ctrl-J で「にほんご」がひらがなのまま第1候補になることは、15-01 の統合テスト `lowercase_nihongo_after_a_slash_keeps_the_hiragana_first_rule` が固定している。文面を `Nihongo` に直すかはユーザー判断で、このフェーズでは REQUIREMENTS.md・ROADMAP.md・15-CONTEXT.md の文面を変えていない（`git diff 187db30` で15-CONTEXT.md は無変更、REQUIREMENTS.md の SLASH-01〜05・TEST-07 の要件文6行は `187db30` と一致）。

### 2. covered_files の境界（ROADMAP の v1.5 境界）

Phase 15 の VERIFICATION の covered_files は次の6件に限る。

- `libsekka/tests/slash_separator.rs`
- `e2e/test_slash_separator.py`
- `.planning/phases/15-slash-separator/15-01-PLAN.md`
- `.planning/phases/15-slash-separator/15-01-SUMMARY.md`
- `.planning/phases/15-slash-separator/15-02-PLAN.md`
- `.planning/phases/15-slash-separator/15-02-SUMMARY.md`

`libsekka/src/context.rs`・`libsekka/src/capi.rs` は Phase 16 が後で変えるので入れない。この2ファイルの変更（15-01）の検証は、統合テスト18本・E2E 18本の実行結果と、15-01 の verify の関数本体の一致（`convert_and_stage` の順序など）で取ったと、VERIFICATION 本文に書くこと。`sekka.cpp`・`sekka.h`（このフェーズで無変更）、`REQUIREMENTS.md`・`ROADMAP.md`・`PROJECT.md`・`STATE.md`・`15-VALIDATION.md` も入れない。VERIFICATION は `code-review --fix` の後に回す。

### 3. STATE の `completed_phases`

15-02 の実行前（15-01 完了後）の STATE.md は `completed_phases: 1`・`percent: 33` で正しかった。state 系コマンドの実行後は 6／100 に書き換えられたので手で 1／33 に直し、コミット前に STATE.md が `completed_phases: 1`・`percent: 33` であることを確かめた。Phase 15 はオーケストレーターの検証が済むまで完了ではないので、`completed_phases` は 1 のままが正しい。

### 4. 持ち越し候補（15-01 から引き継ぎ、このフェーズでは扱わない）

- 研究 Open Questions 2: 候補が空の防御枝（`committed_output = Some(raw_romaji)`）で `/` を出さない（今のまま）
- 研究 Open Questions 3: テンキーの `/`（KP_Divide）は区切りにならない

## Task Commits

1. **Task 1: D-224 の2〜9行・D-221a・SLASH-02・SLASH-04・再選択中の E2E 9本** - `734c732` (test)
2. **Task 2: SLASH-05 の E2E 8本、補助、3層ゲート** - `a180bbd` (test)

**Plan metadata:** 次のコミット（docs: complete plan）

## Files Created/Modified

- `e2e/test_slash_separator.py` - E2E 17本（Task 1 の9本、Task 2 の8本）、補助 `_CAP_CLIENT_UNFOCUS_COMMIT`・`_panel_preedit`・`_メソッドを呼ぶ`・`_preedit_は空`、`jeepney.new_method_call` と `CAPS_FOR_E2E` の import

## Decisions Made

- 期待値は15-01の統合テストと同じ導出値のまま書き、実測に合わせた書き換えはしなかった（18本とも初回で PASSED）
- 空 preedit の判定は `_preedit_は空` の1か所に集約（信号が無い場合と空文字の両方を許し、保留の `/` が残るときは落ちる）。計画の「None か `[]`」に対し、`[("", 0)]` のような空文字のセグメントも空として扱う（Pitfall 9）

## Deviations from Plan

None - plan executed exactly as written.

細かい点として、空 preedit の許容を `None`／`[]` に限らず「テキストが空文字」まで広げた（上の Decisions）。実測は信号が無い場合だけで、緩めた分岐に落ちた場面は無い。

## Issues Encountered

- `https://example.com` の20打のテストを最初は `send_text` の結果を数える形で書き、drain の順序が重複したので、`_文字列を打つ`＋`_打つ(space)` の形に書き直した（テストの書き方だけ。ソースと期待値は無関係）
- 状態ツールの既知の不具合: `state.advance-plan`・`update-progress` の実行後、STATE.md の `completed_phases` が 6、`percent` が 100、本文の進捗バーが 100% に書き換えられていた。Phase 15 は未完了なので、手で `completed_phases: 1`・`percent: 33`・`Progress: [███░░░░░░░] 33%` に直し、`.planning/state.json` の reason も 33% に直した（実行前の STATE.md は 1／33 だった）

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Phase 15 の2プランが終わった。`phase.complete` はオーケストレーターが行う（このプランでは実行していない）。REQUIREMENTS.md は SLASH-01〜05・TEST-07 のチェックボックスと表の Complete 化だけを変え（要件文は無変更）、ほかのフェーズの行は触っていない
- VERIFICATION は上の申し送り（`Nihongo` 表記、covered_files の6件、`context.rs`・`capi.rs` を入れない理由）に従い、`code-review --fix` の後に書く
- Phase 16 は `context.rs`・`capi.rs`・`sekka.cpp`・`sekka.h` の4ファイルを covered_files に入れる最後のフェーズ。このフェーズの E2E ファイルとテストファイルは Phase 16 が変更しない

## Self-Check: PASSED

- 変更ファイル `e2e/test_slash_separator.py` が存在し、`def test_` 18本、`@pytest.mark.e2e` 18行、`session = sekka_session_factory(dict_path=slash_dict_db)` 18行、パラメータ化なし
- コミット `734c732`・`a180bbd` が存在する
- Task 1・Task 2 の verify（3層ゲート、各テストの PASSED／ok、変更ファイルの範囲、15-CONTEXT.md・要件文の不変）が終了コード 0
- 15-01 の SUMMARY を足したコミット（`24906e2`）の後に変わった追跡・未追跡ファイル（`.planning/`・`.claude/` を除く）は `e2e/test_slash_separator.py` だけ

---
*Phase: 15-slash-separator*
*Completed: 2026-10-11*
