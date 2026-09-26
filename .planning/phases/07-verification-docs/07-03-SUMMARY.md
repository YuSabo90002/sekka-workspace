---
phase: 07-verification-docs
plan: 03
subsystem: testing
tags: [e2e, pytest, fcitx5, standardpaths, user-dictionary, xdg-data-home]

requires:
  - phase: 07-01
    provides: OMIT_LINEセンチネル・_OVERRIDABLE_ENV_VARS・env_overridesの門番（fcitx5_launcher）・_process_environ（/proc/<pid>/environ読み取り）
provides:
  - "XDG_DATA_HOMEを隔離HOME配下の別名ディレクトリへ向けたとき、ユーザー辞書がそこ（fcitx5/sekka/user-dict.db）に作られ、既定パス・ハーネスの従来フォールバックには作られないことを実fcitx5で初めて確認するE2E（USER-01/TEST-02/D-136）"
  - "学習（Kanji→幹事×3）がSIGTERM再起動をまたいで第1候補・ダンプ内容の両方に残ることの確認（同一E2E内）"
  - "sekka_restart_session_factoryへのenv_overrides/OMIT_LINEの追加配線（既存呼び出し7本は無改変で緑のまま、D-130）"
  - "USER-02（XDG_DATA_HOME未設定）をE2Eにしない理由（D-46(2)との衝突）と担保先GTest 2本の記録・確認（D-137）"
affects: []

actuals:
  tokens: 2379
  tasks: 2
  commits: 2
  plan_head_before: 0c0ea83444eb30cb9c6ca60ab559162c3e222942

tech-stack:
  added: []
  patterns:
    - "sekka_restart_session_factoryの拡張はsekka_session_factory（07-01）と同じ形: env_overridesをfcitx5_launcherへそのまま転送するだけで起動ロジックを複製しない。dict_pathがPathでない（OMIT_LINE等）場合はresolved_dict_path=Noneにして_attach_sekka_sessionへ渡す"

key-files:
  created:
    - e2e/test_user_dict_default_path.py
  modified:
    - e2e/conftest.py

key-decisions:
  - "Task 2が担当するD-137のdocstring段落は、Task 1のテストファイル新規作成時にあらかじめ書き込んだ（USER-02をE2Eにしない理由を後から差し込むより、モジュールdocstring全体を一度で仕上げる方が一貫性が高いと判断）。そのためTask 2はコード変更を伴わず、GTest 2本とpytest収集・3層ゲートの確認のみで完了した（新規コミットなし）"
  - "TEST-02のマスター辞書は明示パス（learning_dict_db）にし、テストの主題をユーザー辞書1つに絞った（07-CONTEXT.md Claude's Discretion）"

patterns-established: []

requirements-completed: [TEST-02, TEST-03]

coverage:
  - id: D1
    description: "XDG_DATA_HOMEを隔離HOME配下の別名ディレクトリへ向け、UserDictionaryPathの行を書かずに起動すると、ユーザー辞書がそこ（fcitx5/sekka/user-dict.db）に作られ、既定パス・ハーネスの従来フォールバックには作られない。学習（Kanji→幹事×3）がSIGTERM再起動後も第1候補・ダンプの両方に残る（USER-01/TEST-02/D-136）"
    requirement: "TEST-02"
    verification:
      - kind: e2e
        ref: "e2e/test_user_dict_default_path.py#test_XDG_DATA_HOMEの既定パスにユーザー辞書が作られ学習がSIGTERM再起動後も保持される"
        status: pass
    human_judgment: false
  - id: D2
    description: "sekka_restart_session_factoryへのenv_overrides/OMIT_LINEの追加は既存呼び出し（test_learning_persistence.pyの7本）の挙動を変えない（D-130）"
    verification:
      - kind: e2e
        ref: "e2e/test_learning_persistence.py（7本すべてPASSED）"
        status: pass
    human_judgment: false
  - id: D3
    description: "USER-02（XDG_DATA_HOME未設定）はD-46(2)と衝突するためE2Eにせず、GTest 2本で担保する。理由と担保先をdocstringに記録し、その2本が緑であることを確認した（D-137）"
    verification:
      - kind: unit
        ref: "fcitx5-sekka/test/sekkadictpath_test.cpp#SekkaUserDictPathTest.MatchesV1PathWhenXdgDataHomeIsUnset"
        status: pass
      - kind: unit
        ref: "fcitx5-sekka/test/sekkadictpath_test.cpp#SekkaUserDictPathTest.GlobalInstanceMatchesV1PathWhenXdgDataHomeIsUnset"
        status: pass
    human_judgment: false
  - id: D4
    description: "新しいE2Eは既存の自動ゲートにそのまま載り、3層ゲート（cargo test/ctest/pytest）がすべて緑（TEST-03/D-138）"
    requirement: "TEST-03"
    verification:
      - kind: other
        ref: "workflow.test_command 3層（cargo test 338 passed / ctest 100%・70件 / pytest 125 passed, 1 xfailed）"
        status: pass
    human_judgment: false

duration: 単一セッション
completed: 2026-09-27
status: complete
---

# Phase 7 Plan 3: ユーザー辞書の既定パスE2E（XDG_DATA_HOME別名ディレクトリ）と USER-02 の GTest 担保確認 Summary

**`XDG_DATA_HOME`を隔離HOME配下の別名ディレクトリへ向けると、ユーザー辞書がそこ（`fcitx5/sekka/user-dict.db`）に作られ、学習がSIGTERM再起動後も第1候補・ダンプの両方に残ることを実fcitx5で確認し、`sekka_restart_session_factory`に`env_overrides`/`OMIT_LINE`を追加配線した。**

## Performance

- **Duration:** 単一セッション
- **Started:** 2026-09-27
- **Completed:** 2026-09-27
- **Tasks:** 2
- **Files modified:** 2（1 created, 1 modified）

## Accomplishments

- `e2e/conftest.py`の`sekka_restart_session_factory`に`env_overrides`（`fcitx5_launcher`へそのまま転送、既存の許可リスト門番を再利用）と`dict_path`/`user_dict_path`への`OMIT_LINE`受け入れを追加。既存引数の名前・既定値は変更なし。`isolated_env`/`assert_isolation_invariants`の本体は58e41bbから1文字も変わっていない
- 新規`e2e/test_user_dict_default_path.py`にTEST-02のE2E`test_XDG_DATA_HOMEの既定パスにユーザー辞書が作られ学習がSIGTERM再起動後も保持される`を実装。RED（`sekka_restart_session_factory()`の`TypeError: got an unexpected keyword argument 'env_overrides'`）を先に確認してからGREENにした
- 同ファイルのモジュールdocstringにD-137（USER-02をE2Eにしない理由：D-46(2)隔離不変条件との衝突）を記録し、担保先GTest 2本（`SekkaUserDictPathTest.MatchesV1PathWhenXdgDataHomeIsUnset` / `GlobalInstanceMatchesV1PathWhenXdgDataHomeIsUnset`）の緑を確認した
- 3層ゲート（`cargo test` 338 passed / `ctest` 100%・70件 / `pytest` 125 passed, 1 xfailed）すべて緑。既存`test_learning_persistence.py`の7本を含め全既存E2Eが無改変のまま緑

## Task Commits

Task 1はTDD（RED→GREEN）の2コミット。Task 2はコード変更を伴わず（D-137のdocstringはTask 1のファイル新規作成時にあらかじめ書き込んだため）、GTest 2本とpytest収集・3層ゲートの確認のみで完了した:

1. **Task 1 RED: `test_XDG_DATA_HOMEの既定パスにユーザー辞書が作られ学習がSIGTERM再起動後も保持される`を先に書く** - `807c8a2` (test)
2. **Task 1 GREEN: `sekka_restart_session_factory`に`env_overrides`/`OMIT_LINE`を実装** - `0830e00` (feat)

REFACTORコミットはなし（GREENの実装がそのまま最終形。差分は+16/-3行で複雑さの余地がなかった）。

Task 2: 新規コミットなし。GTest 2本の実行、pytest収集の確認、3層ゲートの実行のみ（下記「Deviations from Plan」参照）。

## Files Created/Modified

- `e2e/test_user_dict_default_path.py` - TEST-02のE2E（D-136）とD-137のdocstring記録
- `e2e/conftest.py` - `sekka_restart_session_factory`の`_factory`に`env_overrides`と`OMIT_LINE`受け入れを追加（既存引数は無改変）

## Decisions Made

- D-137のdocstring段落をTask 1のファイル新規作成時に一括して書いた（Task 2の担当分を前倒し）。理由はkey-decisions参照
- TEST-02のマスター辞書は明示パス（`learning_dict_db`）にし、ユーザー辞書1つに主題を絞った（07-CONTEXT.md Claude's Discretion）

## Deviations from Plan

### Auto-fixed Issues

None - コードの修正・追加は計画どおりで、バグ・欠落機能・ブロッカーの自動修正は発生しなかった。

### Task境界の前倒し（コード変更なしの記録）

Task 2の action 1（モジュールdocstringにD-137の段落を足す）は、Task 1でテストファイルを新規作成する時点で
最初から書き込んだ。理由: 新規ファイルのdocstring全体を一度で仕上げる方が、後から段落を差し込むより一貫性が
高いと判断したため。これはRule 1〜4のいずれにも該当しない純粋な作業順序の前倒しであり、Task 2の
`<action>`が要求する内容（見出し・3点の本文）は完全に満たされている。Task 2はこの結果としてコード変更を
伴わず、`<verify>`が指定するGTest 2本の実行・pytest収集確認・3層ゲート実行のみを行った。新規コミットは
発生していない（コミットする差分が無いため）。

---

**Total deviations:** 0 auto-fixed。Task境界の前倒し1件（実質的な内容差分なし）。
**Impact on plan:** なし。すべてのacceptance_criteria・verifyコマンドはTask 2の枠内で実行し、全て green。

## Issues Encountered

None。製品側（`fcitx5-sekka/src` / `libsekka/src`）の不一致は見つからなかった（**gap なし**）。

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Phase 7（07-01〜07-04）の全プランが完了。07-04（文書更新）はすでに完了済み（このプランより先に実行されたが、依存関係上は問題ない。07-03はe2eハーネスのみを変更対象とし文書には触れていない）
- TEST-01/TEST-02/TEST-03/DOC-01の4要件が揃い、v1.1マイルストーンのロードマップ Phase 7 の Success Criteria 1〜4 が満たされた
- 既存E2E（125本）＋新規1本（本プラン）で3層ゲートすべて緑

### 申し送り（実測結果、`<output>`必須項目）

1. **別名ディレクトリに実際に作られたユーザー辞書のパス（実測、一時ディレクトリ）:**
   ```
   /tmp/pytest-of-yuta/pytest-459/home0/xdg-data-home-alt/fcitx5/sekka/user-dict.db
   ```
   `isolated_home`配下の`user-dict.db`実在一覧（`isolated_home.rglob("user-dict.db")`、同一実行での実測）:
   ```
   [PosixPath('/tmp/pytest-of-yuta/pytest-459/home0/xdg-data-home-alt/fcitx5/sekka/user-dict.db')]
   ```
   （既定パス`<isolated_home>/.local/share/fcitx5/sekka/user-dict.db`とハーネスの従来フォールバック
   `<isolated_home>/.local/share/sekka/user-dict.db`のいずれも、この一覧に含まれない＝作られていない）

2. **ダンプの全行（実測）:**
   ```
   [('かんじ', '幹事', 3)]
   ```

3. **`pytest`の最終行:**
   ```
   125 passed, 1 xfailed in 80.60s (0:01:20)
   ```
   （プラン実行前は124 passed, 1 xfailed。新規1テスト分の純増）。3層ゲート全体は`cargo test`が
   `test result: ok.`（libsekka本体319 passed + 統合19 passed = 338）、`ctest`が
   `100% tests passed, 0 tests failed out of 70`、`pytest`が上記。

4. **製品側のgap:** 見つからなかった。`sekka_restart_session_factory`の拡張・新しいE2E1本のいずれも、
   実装済みのユーザー辞書既定パス（Phase 6 / `defaultUserDictionaryPath(&StandardPaths::global)`）に
   ハーネス側の変更だけで到達でき、アプリ側コードへの変更は一切不要だった。

## Self-Check: PASSED

- `e2e/test_user_dict_default_path.py` — FOUND
- `e2e/conftest.py` の `sekka_restart_session_factory` に `env_overrides` — FOUND
- commit `807c8a2` (test) — FOUND in `git log --oneline --all`
- commit `0830e00` (feat) — FOUND in `git log --oneline --all`
- `isolated_env` / `assert_isolation_invariants` 本体 — `cmp` で現行版と58e41bb版が一致（IDENTICAL）
- D-136のテストと`test_learning_persistence.py`の7本 — ノード指名実行で全て`PASSED`（8 passed）
- `SekkaUserDictPathTest.MatchesV1PathWhenXdgDataHomeIsUnset` / `GlobalInstanceMatchesV1PathWhenXdgDataHomeIsUnset` — 両方`Passed`（ctest 100%・2件）
- 既定`pytest --collect-only`の収集結果 — 07-01/本プランの5テストすべて1行ずつ出現
- 3層ゲート（`cargo test` / `ctest` / `pytest`） — 全て緑（338 passed / 70/70 / 125 passed, 1 xfailed）
- アプリ側ソース・既存単体テスト・`e2e/test_learning_persistence.py`・`e2e/pytest.ini`・`.planning/config.json` — 58e41bbから無変更

---
*Phase: 07-verification-docs*
*Completed: 2026-09-27*
