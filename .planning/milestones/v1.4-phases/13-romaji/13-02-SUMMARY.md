---
phase: 13-romaji
plan: 02
subsystem: romaji
tags: [romaji, e2e, readme, isolated-fcitx5, three-layer-gate]

requires:
  - phase: 13-romaji
    provides: 13-01 の197規則・ヴ合成・e2e/test_romaji_rules.py の骨格（Vaiorin のトレーサー）
provides:
  - "e2e/test_romaji_rules.py に tye・小文字の java・vim の隔離 E2E 煙テスト3本と補助 _contains_hiragana を追加（Vaiorin と合わせて4本が PASSED）"
  - "fcitx5-sekka/README.md と README.en.md の操作の節に、wi/we が v1.4 から うぃ/うぇ になったことと、ゐ/ゑ は yi（または wyi）/wye で打つことを1段落ずつ追加（D-211）"
  - "フェーズの境界の確認: fe19415 から変わった追跡ファイルは6つだけ。3層ゲートが全て緑"
affects: [phase-13-verification]

plan_head_before: ce412b415dfeab9b7b76c3a93bb3eb5f210a494d

actuals:
  tokens: 1548
  tasks: 2
  commits: 2

tech-stack:
  added: []
  patterns:
    - "新しい規則の E2E は少数の煙テストに絞り、期待値は SekkaContext での実測から導出した値で等値 assert する（あいまい一致の候補は期待しない、ROMA-F2）"
    - "ひらがなを含む候補が無いことは _contains_hiragana（U+3041-U+309F）で機械的に判定する"
    - "利用者向け README には既存の打ち方を変える規則（wi/we）だけを書き、追加のみの規則は列挙しない"

key-files:
  created: []
  modified:
    - e2e/test_romaji_rules.py
    - fcitx5-sekka/README.md
    - fcitx5-sekka/README.en.md

key-decisions:
  - "E2E の期待値は実測に合わせて書き換えず、計画時に導出した値のまま等値 assert した。3本とも初回の実行で PASSED で、止まる条件は発火しなかった"
  - "README の追加は日英とも段落1つ（空行を含め3行）にし、ほかの新規則の綴りを書かなかった"

requirements-completed: [ROMA-01, ROMA-03, TEST-06]

coverage:
  - id: D1
    description: "隔離 fcitx5 で tye を打って Ctrl-J を押すとプリエディットが ちぇ になり、選び直しの候補列に チェ と tye が残る（Phase 10 の実機 UAT で報告された打鍵）"
    requirement: "ROMA-01"
    verification:
      - kind: e2e
        ref: "e2e/test_romaji_rules.py::test_tyeがちぇに変換される"
        status: pass
    human_judgment: false
  - id: D2
    description: "小文字の java が Ctrl-J でひらがな（じゃ＋U+3046 U+309B U+3041）の第1候補になり、候補列に java・全角英字・ジャ＋U+30F4＋ァ が並び、Ctrl-L で半角英字 java が選べる（D-212）"
    requirement: "TEST-06"
    verification:
      - kind: e2e
        ref: "e2e/test_romaji_rules.py::test_小文字のjavaがCtrlJでひらがな候補になりCtrlLで半角英字を選べる"
        status: pass
    human_judgment: false
  - id: D3
    description: "vim は小文字でも Symbol のままで、第1候補が全角英字 ｖｉｍ、候補列に vim があり、ひらがなを含む候補が無い（D-212）"
    requirement: "TEST-06"
    verification:
      - kind: e2e
        ref: "e2e/test_romaji_rules.py::test_vimは小文字でもSymbolのまま全角英字が第1候補"
        status: pass
    human_judgment: false
  - id: D4
    description: "fcitx5-sekka の README（日英）の操作の節に、wi/we の v1.4 での変更（v1.3 までは ゐ/ゑ）と、ゐ/ゑ の打ち方（yi・wyi／wye）が1段落で書かれている（D-211）"
    requirement: "ROMA-03"
    verification:
      - kind: other
        ref: "Task 2 の automated verify（節ごとの語の存在、git diff --numstat fe19415 が削除0行・追加3行、追加行にほかの新規則の綴りが無い）"
        status: pass
    human_judgment: false
  - id: D5
    description: "フェーズの境界: fe19415 から変わった追跡ファイルは6つだけで、libsekka/src と E2E のファイルの差分に U+3094 / U+3099 が無い"
    requirement: "TEST-06"
    verification:
      - kind: other
        ref: "git diff --name-only fe19415 -- . ':(exclude).planning' ':(exclude).claude'（6ファイル）と Task 2 の automated verify"
        status: pass
    human_judgment: false
  - id: D6
    description: "3層ゲート（cargo fmt --check、cargo test、ctest、pytest e2e）が全て緑"
    requirement: "TEST-06"
    verification:
      - kind: integration
        ref: "workflow.build_command → (cd libsekka && cargo test) → ctest --test-dir fcitx5-sekka/build → (cd e2e && pytest -v)"
        status: pass
    human_judgment: false

duration: 6min
completed: 2026-10-03
status: complete
---

# Phase 13 Plan 02: E2E 煙テストと README の wi/we 告知 Summary

**隔離 fcitx5 の E2E に `tye`→ちぇ・小文字 `java` が Ctrl-J でひらがな優先（Ctrl-L で半角英字）・`vim` は Symbol のまま、の3本を足して `Vaiorin` と合わせた4本を PASSED にし、`wi`/`we` が うぃ/うぇ になったことと ゐ/ゑ の打ち方を `fcitx5-sekka` の README（日英）に1段落ずつ書いた。変更ファイルが6つに閉じていること、3層ゲートが全て緑なことも確かめた。**

## Performance

- **Duration:** 6 min
- **Started:** 2026-10-03T09:36:30Z（13-01 の完了直後。開始時刻は記録していないため概算）
- **Completed:** 2026-10-03T09:42:00Z
- **Tasks:** 2
- **Files modified:** 3（`e2e/test_romaji_rules.py`・`fcitx5-sekka/README.md`・`fcitx5-sekka/README.en.md`。追加83行・削除0行）

## Accomplishments

- E2E 3本を `test_Vaiorinのカタカナ候補がヴァイオリンになる` の後に足した。期待値は計画時に導出した値のままで、実測に合わせた書き換えは無い。3本とも初回で PASSED
  - `test_tyeがちぇに変換される`: Ctrl-J 直後のプリエディットが `ちぇ`、候補列に `チェ` と `tye`
  - `test_小文字のjavaがCtrlJでひらがな候補になりCtrlLで半角英字を選べる`: Ctrl-J 直後が「じゃ」＋U+3046 U+309B＋U+3041、候補列に `java`・`ｊａｖａ`・「ジャ」＋U+30F4＋「ァ」、Ctrl-L のあとのプリエディットが `java`
  - `test_vimは小文字でもSymbolのまま全角英字が第1候補`: Ctrl-J 直後が `ｖｉｍ`、候補列に `vim` があり、ひらがなを含む候補が無い
- 補助 `_HIRAGANA_RANGE` / `_contains_hiragana` を `test_symbol_number.py` から書き写した（import していない）。`e2e/conftest.py`・`e2e/dbus_helpers.py` は変えていない
- README（日英）に D-211 の段落を足した。変更は日英とも追加3行（空行1＋本文2）で削除0行
- `fe19415` から変わった追跡ファイル（`.planning`・`.claude` を除く）は `libsekka/src/romaji.rs`・`candidate.rs`・`conversion.rs`・`e2e/test_romaji_rules.py`・`fcitx5-sekka/README.md`・`README.en.md` の6つだけ。`libsekka/src` と E2E のファイルの差分に U+3094 / U+3099 は無い

## Task Commits

1. **Task 1: tye・小文字の java・vim の隔離 E2E 煙テスト** - `22192cb`（test）
2. **Task 2: README（日英）の wi/we の段落、境界の確認、3層ゲート** - `a311969`（docs）

**Plan metadata:** 続くドキュメントコミット（SUMMARY、STATE、ROADMAP、REQUIREMENTS）

## 申し送り

**README に追加した段落:**

- `fcitx5-sekka/README.md`（「## 操作」の最後、「## 依存」の前）:

  ```
  ローマ字の `wi` / `we` は v1.4 から「うぃ」「うぇ」になる（v1.3 までは「ゐ」「ゑ」）。
  「ゐ」「ゑ」は `yi`（または `wyi`）／`wye` で打つ。
  ```

- `fcitx5-sekka/README.en.md`（「## Usage」の最後、「## Dependencies」の前）:

  ```
  As of v1.4, `wi` / `we` produce うぃ / うぇ (they produced ゐ / ゑ up to v1.3). Type ゐ / ゑ
  with `yi` (or `wyi`) / `wye`.
  ```

**3層ゲートの件数（`workflow.build_command` のあと）:**

- `cargo fmt --check`: 差分なし
- `cargo test`: lib 438 passed（1 ignored）、bin 21 passed、doc 0 passed
- `ctest`: `100% tests passed, 0 tests failed out of 76`
- `pytest`: `196 passed, 1 xfailed in 132.00s (0:02:11)`（13-01 の時点の 193 passed に 3 本増えた。xfail は既存の1件）
- `(cd e2e && pytest -v test_romaji_rules.py)`: `4 passed in 4.80s`（`Vaiorin`・`tye`・`java`・`vim` が PASSED）

**Phase 13 の VERIFICATION の covered_files:** `libsekka/src/romaji.rs`・`libsekka/src/candidate.rs`・`libsekka/src/conversion.rs`・`e2e/test_romaji_rules.py`・`fcitx5-sekka/README.md`・`fcitx5-sekka/README.en.md` に限る。`REQUIREMENTS.md`・`ROADMAP.md`・`PROJECT.md`・`STATE.md`、フェーズ自身の VALIDATION / VERIFICATION は入れない。Phase 12 の covered_files（`user_dict.rs`・`context.rs`・`libsekka/README*.md`・`spec.md`・`data-model.md`・MRU の E2E・`e2e/conftest.py` ほか）はこのフェーズで変わっていない。

**由来の todo:** `.planning/todos/pending/2026-09-29-add-missing-ye-romaji-rules-such-as-tye-to-che.md` は、13-01 の規則と単体テスト、このプランの `tye` の E2E で解決した。todo を閉じるのはフェーズ完了の処理に任せる。

**`phase.complete` のとき:** 前後で `REQUIREMENTS.md` の diff を取り、Phase 13 が所有する7件（ROMA-01〜06・TEST-06）だけが Complete になっているかを判定すること（STATE の Blockers/Concerns）。このプランでは `requirements.mark-complete` は ROMA-01・ROMA-03・TEST-06 を対象にした（ROMA-02・04・05・06 は 13-01 が完了済み）。

**xyi/lyi の持ち越し:** 13-01 の申し送りのとおり、`xyi`/`lyi`→ぃ は ROMA-F 系への持ち越し候補のまま。このプランでは触れていない。

## Decisions Made

- E2E の期待値は実測に合わせて書き換えない方針を守り、計画時に導出した値のまま等値 assert にした。3本とも初回で PASSED で、止まる条件（期待値と実測の食い違い）は発火しなかった
- README の追加は日英とも1段落、ほかの新規則は列挙しない（D-211）。追加行に `tye`・`kyi`・`lya`・`thu`・`vu` の綴りは無い

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None

## User Setup Required

None - no external service configuration required.

## Known Stubs

None（スタブ・プレースホルダー・空データ配線は無い）。

## Threat Flags

None（新しいネットワーク・認証・ファイルアクセスの面は無い。E2E は `sekka_session` だけを使い、`conftest.py`・`dbus_helpers.py` は変えていない。T-13-02-01 の verify で自前のプロセス起動・バス起動・実ユーザーのパスの語が無いことを確認した）。

## Next Phase Readiness

Phase 13 の2プランが揃った。フェーズの検証（verify-work / VERIFICATION）に進める。ブロッカーなし。STATE の `completed_phases` は Phase 13 が検証されるまで 1（Phase 12 の分だけ）のままにすること。

---
*Phase: 13-romaji*
*Completed: 2026-10-03*

## Self-Check: PASSED

- 変更したファイル（`e2e/test_romaji_rules.py`・`fcitx5-sekka/README.md`・`fcitx5-sekka/README.en.md`）はすべて存在する
- コミット `22192cb`・`a311969` は `git log` に存在し、`plan_head_before` からの実測は2件
- Task 1 の automated verify（4本 PASSED）、Task 2 の2つの automated verify（README の語と追加行数、変更6ファイルと3層ゲート）はすべて exit 0
