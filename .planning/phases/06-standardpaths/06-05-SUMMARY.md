---
phase: 06-standardpaths
plan: 05
subsystem: dictionary-path-resolution
tags: [fcitx5, standardpaths, exception-safety, gtest, gap-closure, code-review]

requires:
  - phase: 06-standardpaths
    provides: "06-01〜06-04のresolveMasterDictionaryCandidates()とStandardPathsProviderシーム。修正対象は06-01が作った関数そのもの"
provides:
  - "resolveMasterDictionaryCandidates()の探索分岐を、locate側とsearched列挙側の2つの独立したtry/catchに分離。列挙側の失敗はsearchedだけを空にし、locate済みのcandidatesは保持する(G-06-1 / 06-REVIEW.md CR-01)"
  - "locate側の失敗は従来どおりcandidates・searchedとも空で列挙を試みず即返す契約を、専用のcharacterizationテストで明示的に固定(D-35/D-105)"
  - "部分失敗で残った候補にもCR-01の書き込み可能パス拒否とD-127の「見つからない」要約通知が効くことを固定(PATH-06)"
affects: [07-verification-docs]

actuals:
  tokens: 5624
  tasks: 2
  commits: 4
  plan_head_before: 23e0016c445da42b210c55254fc09c26412adc62

tech-stack:
  added: []
  patterns:
    - "1つの公開関数が複数の独立したfcitx5クエリを行う場合、それぞれを別のtry/catchで囲み、後段の失敗が前段で得た結果を破棄しないようにする（G-06-1で確立したパターン）"
    - "実装依存で再現できない例外パス（fcitx5の非I/O版directories()など）は、providerの呼び出し回数を数えて故障を注入する故障注入テストで代替し、providerCalls==Nの明示的なアサーションで注入が意図した呼び出しに届いていることを固定する"

key-files:
  created:
    - .planning/phases/06-standardpaths/red-evidence/06-05-task1-red-1.json
    - .planning/phases/06-standardpaths/red-evidence/06-05-task1-ctest-raw.txt
  modified:
    - fcitx5-sekka/src/sekkadictpath.cpp
    - fcitx5-sekka/src/sekkadictpath.h
    - fcitx5-sekka/test/sekkadictpath_test.cpp

key-decisions:
  - "回帰テストを直接書く前に、挙動不変のリファクタ（各クエリが自分でpaths()を呼ぶ形にする。tryは1つのまま）を先にコミットした。これにより赤になる理由が「候補が0件に消される」というCR-01の機構そのものになり、本番のlocate側と実StandardPathsをそのまま通しながら、公開シンボルを1つも増やさずに故障を注入できた"
  - "fcitx5 5.1.16のdirectories()はI/Oをしないため、実StandardPathsからは列挙側の例外を再現できない。provider自体の2回目の呼び出しで故障を注入する方式を採り、providerCalls==2の明示的なアサーションで注入が列挙側に届いていることを固定した"

patterns-established:
  - "resolveMasterDictionaryCandidates()の例外境界は、locate（1つ目のtry/catch、失敗で即返す）と列挙（2つ目のtry/catch、失敗はsearchedのみを空にする）に分かれた2段構成"

requirements-completed: [PATH-01, PATH-02, PATH-06]

coverage:
  - id: D1
    description: "locateAll()が候補を返した後にsearched列挙(directories())が失敗しても、既に見つかった候補は保持され、walkDictionaryCandidatesで採用されてマスター辞書が読み込まれる(G-06-1 / 06-REVIEW.md CR-01)"
    requirement: "PATH-01"
    verification:
      - kind: unit
        ref: "fcitx5-sekka/test/sekkadictpath_test.cpp#SekkaDictPathTest.SearchLocationListingFailureKeepsLocatedCandidates"
        status: pass
      - kind: other
        ref: "gsd-tools check tdd-red-evidence .planning/phases/06-standardpaths/red-evidence/06-05-task1-red-1.json -> RED_EVIDENCE_OK"
        status: pass
    human_judgment: false
  - id: D2
    description: "StandardPathsの取得やlocate自体が失敗したときは、従来どおりcandidates・searchedとも空で、列挙を試みずに即返す(D-35/D-105)。同じ原因で二重に警告が出ることもない"
    requirement: "PATH-02"
    verification:
      - kind: unit
        ref: "fcitx5-sekka/test/sekkadictpath_test.cpp#SekkaDictPathTest.LocateFailureSkipsSearchLocationListing"
        status: pass
      - kind: unit
        ref: "fcitx5-sekka/test/sekkadictpath_test.cpp#SekkaDictPathTest.ProviderExceptionYieldsNoCandidates"
        status: pass
    human_judgment: false
  - id: D3
    description: "部分失敗(列挙側の失敗)で残った候補にも、CR-01の書き込み可能パス拒否(ローダー未呼び出し)と、D-127の「見つからない」要約通知(searched空を相対名で表示)が効く"
    requirement: "PATH-06"
    verification:
      - kind: unit
        ref: "fcitx5-sekka/test/sekkadictpath_test.cpp#SekkaDictPathTest.SearchLocationListingFailureStillRefusesWritableAndNotifies"
        status: pass
    human_judgment: false
  - id: D4
    description: "修正はresolveMasterDictionaryCandidates()の例外境界だけに留まり、walkDictionaryCandidates(CR-01のロジック本体)とsekka.cppは計画前(c670bde)から1文字も変わっていない"
    verification:
      - kind: other
        ref: "diff (sed抜き出し) walkDictionaryCandidates本体 c670bde..HEAD -> 差分なし; git diff --quiet c670bde -- fcitx5-sekka/src/sekka.cpp -> 差分なし"
        status: pass
    human_judgment: false
  - id: D5
    description: "既存SekkaDictPathTest 22本・SekkaUserDictPathTest 7本・SekkaConfigTest等を含む全体が無改変で緑。フルビルド(-Werror)・installと、workflow.test_commandの3層(cargo test/ctest/pytest)がすべて緑"
    verification:
      - kind: unit
        ref: "ctest --test-dir fcitx5-sekka/build -R 'SekkaDictPathTest\\.' -> 25/25 passed"
        status: pass
      - kind: other
        ref: "フルビルド(-Werror)とcmake --install"
        status: pass
      - kind: e2e
        ref: "workflow.test_command 3層: cargo test (319+19 passed), ctest (70/70), pytest e2e (116 passed + 1 pre-existing xfail)"
        status: pass
    human_judgment: false

duration: 単一セッション
completed: 2026-09-27
status: complete
---

# Phase 6 Plan 5: G-06-1（06-REVIEW CR-01）のギャップクローズ Summary

**`resolveMasterDictionaryCandidates()` の探索分岐を locate と searched 列挙の2つの独立した例外境界に分離し、列挙側の失敗でも locate 済みの候補を破棄しないよう修正（G-06-1 / 06-REVIEW.md CR-01）。挙動不変リファクタ→故障注入によるRED→分離によるGREENのTDDサイクルを踏み、分離の反対側（locate失敗）とCR-01の維持も characterization テストで固定した。**

## Performance

- **Duration:** 単一セッション
- **Started:** 2026-09-27 (dispatch)
- **Completed:** 2026-09-27
- **Tasks:** 2
- **Files modified:** 5 (2 created, 3 modified)

## Accomplishments

- Task 1 (TDD, tracer): `resolveMasterDictionaryCandidates()` の探索分岐を、まず挙動不変のリファクタ（各クエリが自分で `paths()` を呼ぶ形。tryは1つのまま）でコミットし、既存 `SekkaDictPathTest` 22本が無改変で緑であることを確認した。続けて `SearchLocationListingFailureKeepsLocatedCandidates` を追加し、修正前の意味（1つの catch で両方消す）に対して `resolved.candidates.size()` が0という CR-01 そのものの理由で赤になることを確認、RED記録を `gsd-tools check tdd-red-evidence` で `RED_EVIDENCE_OK` にした。最後に06-REVIEW.md CR-01 の Fix 案どおり2つの try/catch に分離し、`sekkadictpath.h`/`.cpp` の契約コメントを2段の契約（D-35/D-105 と G-06-1）に書き直してGREENにした
- Task 2: 分離の反対側（locate の失敗。D-35/D-105）を固定する `LocateFailureSkipsSearchLocationListing` と、部分失敗で残った候補にも CR-01/D-127 が効くことを固定する `SearchLocationListingFailureStillRefusesWritableAndNotifies` を追加。前者は「早期リターンを一時的に消すと実際に赤になる」ことを一度だけ手で確認し、`git checkout --` で本番コードを元に戻したうえで再度緑を確認した。フルビルド(`-Werror`)・install と、`workflow.test_command` の3層（`cargo test`/`ctest`/`pytest`）がすべて緑
- `walkDictionaryCandidates` と `sekka.cpp` は計画前（`c670bde`）から1文字も変わっていない（verify で確認）
- 06-REVIEW.md の WR-01（TOCTOU）と IN-01〜IN-03 には、ユーザーの指示どおり手を付けていない

## Task Commits

Task 1 は TDD の refactor→test(RED)→fix(GREEN) の3コミット、Task 2 は characterization テストの1コミット:

1. **Task 1 (1/3): 挙動不変リファクタ** - `d18804b` (refactor) - 各クエリが自分で `paths()` を呼ぶ形にした。既存22本が無改変で緑
2. **Task 1 (2/3): 回帰テストとRED記録** - `7a42ca4` (test) - `SearchLocationListingFailureKeepsLocatedCandidates` を追加、`resolved.candidates.size()` が `Which is: 0` で赤。RED記録つき
3. **Task 1 (3/3): 例外境界の分離** - `1c8f6ae` (fix) - locate側と列挙側を2つのtry/catchに分離。23/23緑
4. **Task 2: 分離の反対側とCR-01の維持を固定** - `8b5e82e` (test) - `LocateFailureSkipsSearchLocationListing` / `SearchLocationListingFailureStillRefusesWritableAndNotifies` を追加。25/25緑

**Plan metadata:** このコミットで確定（`docs(06-05): ...`）

_Note: TDDタスク（Task 1）は refactor→test→fix の3コミット。REFACTORコミットは分離「前」に置いた点がv1.0以来の通常のRED→GREEN→REFACTORと異なる（このプランの故障注入設計上、リファクタを先に済ませる必要があった）。_

## Files Created/Modified

- `fcitx5-sekka/src/sekkadictpath.cpp` - `resolveMasterDictionaryCandidates()` の探索分岐を locate 側と列挙側の2つの独立した try/catch に分離。列挙側の失敗は `searched` だけを空にする
- `fcitx5-sekka/src/sekkadictpath.h` - `resolveMasterDictionaryCandidates()` の宣言コメントを2段の例外契約（D-35/D-105とG-06-1）に書き直し、旧来の不正確な「両関数がfilesystem_errorを投げうる」という記述を除去
- `fcitx5-sekka/test/sekkadictpath_test.cpp` - `SearchLocationListingFailureKeepsLocatedCandidates`（G-06-1回帰）、`LocateFailureSkipsSearchLocationListing`（D-35/D-105固定）、`SearchLocationListingFailureStillRefusesWritableAndNotifies`（CR-01/D-127固定）の3本を追加
- `.planning/phases/06-standardpaths/red-evidence/06-05-task1-red-1.json` / `06-05-task1-ctest-raw.txt` - Task 1 RED フェーズの証跡

## Decisions Made

- 回帰テストを直接書く前に、挙動不変のリファクタ（各クエリが自分で `paths()` を呼ぶ形。tryは1つのまま）を先にコミットした。これにより赤になる理由が「候補が0件に消される」というCR-01の機構そのものになり、本番のlocate側と実 `StandardPaths` をそのまま通しながら、公開シンボルを1つも増やさずに故障を注入できた（PLAN.md「回帰テストの設計」の(c)案を採用）
- fcitx5 5.1.16の `directories()` はI/Oをしないため、実 `StandardPaths` からは列挙側の例外を再現できない。provider自体の2回目の呼び出しで故障を注入する方式を採り、`providerCalls == 2` の明示的なアサーションで注入が列挙側に届いていることを固定した

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None。

### Task 2 手順2（早期リターンを一時的に消す試し）の結果

`sekkadictpath.cpp` の locate 側 catch から `return result;` を一時的に削除し（コミットしていない）、`ctest -R 'SekkaDictPathTest\.LocateFailureSkipsSearchLocationListing$'` を実行したところ、次の2つのアサーションが赤になった:

```
sekkadictpath_test.cpp:606: Failure
Value of: resolved.searched.empty()
  Actual: false
Expected: true

sekkadictpath_test.cpp:607: Failure
Expected equality of these values:
  providerCalls
    Which is: 2
  1
```

早期リターンを消すと、locate失敗後も列挙側のクエリが実行されてしまい（`searched` が3件になり `providerCalls` が2になる）、テストが正しく赤に反応することを確認した。確認後、`git checkout -- fcitx5-sekka/src/sekkadictpath.cpp` で本番コードを直前のコミット（`1c8f6ae`）の状態に戻し、再ビルドして `ctest -R 'SekkaDictPathTest\.'` が25/25緑に戻ることを確認した。

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- G-06-1（06-REVIEW.md CR-01）のギャップクローズが完了。UAT の再確認は `/gsd-verify-work 6` で行うこと
- 06-REVIEW.md の WR-01（TOCTOU）と IN-01〜IN-03 は、ユーザーの指示どおり本プランでは着手していない。継続項目として残る
- Phase 06（06-01〜06-05）が完了。マスター辞書・ユーザー辞書の両方の既定パス解決が `fcitx::StandardPaths` だけで解決され、G-06-1のギャップも閉じた
- 既存E2E（`test_config_dictionary_path.py` / `test_dict_error_notification.py` / `test_dict_error_e2e.py` / `test_learning_persistence.py` 他）は無改変のまま緑
- **STATE.md の `progress.completed_phases` は 0 のままであることを確認済み**（実行中のPhase 6を完了数に数えてしまう既知の誤加算パターンに対する事前チェック。本プランの `state.*` 更新後に frontmatter を確認し、0 であることを確認した）

## Self-Check: PASSED

- `fcitx5-sekka/src/sekkadictpath.cpp` — FOUND
- `fcitx5-sekka/src/sekkadictpath.h` — FOUND
- `fcitx5-sekka/test/sekkadictpath_test.cpp` — FOUND
- `.planning/phases/06-standardpaths/red-evidence/06-05-task1-red-1.json` — FOUND
- `.planning/phases/06-standardpaths/red-evidence/06-05-task1-ctest-raw.txt` — FOUND
- commit `d18804b` (refactor) — FOUND in `git log --oneline --all`
- commit `7a42ca4` (test) — FOUND in `git log --oneline --all`
- commit `1c8f6ae` (fix) — FOUND in `git log --oneline --all`
- commit `8b5e82e` (test) — FOUND in `git log --oneline --all`
- `ctest -R 'SekkaDictPathTest\.'` — 25/25 passed
- Full three-layer `workflow.test_command`（`cargo test`/`ctest`/`pytest`）— all green (319+19 cargo, 70/70 ctest, 116 passed + 1 pre-existing xfail pytest)
- `git diff --quiet c670bde -- fcitx5-sekka/src/sekka.cpp` — 差分なし（無改変）
- `walkDictionaryCandidates` 本体の c670bde からの diff — 差分なし（無改変）
- コミット順 `refactor(06-05) test(06-05) fix(06-05)` — 確認済み

## TDD Gate Compliance

- Task 1 (`tdd="true"`, `type="tracer"`): RED コミット `7a42ca4`（`test(06-05): ...`）が GREEN コミット `1c8f6ae`（`fix(06-05): ...`）に先行。ただし通常の RED→GREEN→REFACTOR とは順序が異なり、挙動不変の REFACTOR コミット `d18804b` を RED の**前**に置いている（PLAN.md「回帰テストの設計」で意図的に採用した順序 — リファクタを先に済ませないと故障注入がCR-01の機構に届かないため）。RED evidence は `gsd-tools check tdd-red-evidence` で `RED_EVIDENCE_OK`（対象テスト `SekkaDictPathTest.SearchLocationListingFailureKeepsLocatedCandidates`、exit 8、23本中1本のみ失敗、失敗行が `resolved.candidates.size()` の `Which is: 0`）。Task 2 は `tdd="true"` を持たず、GREEN後の characterization テスト（`test(06-05)` コミット `8b5e82e`）として実装されている

---
*Phase: 06-standardpaths*
*Completed: 2026-09-27*
