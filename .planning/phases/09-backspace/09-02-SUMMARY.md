---
phase: 09-backspace
plan: 02
subsystem: input-method
tags: [rust, libsekka, fcitx5, capi, dbus-e2e, tdd]

# Dependency graph
requires:
  - phase: 09-01
    provides: D-155実機ログの取得とCOMMIT-02判定（LOSS）。D-163 checkpointの前提データ
provides:
  - "D-158: 印字できるキー（記号全般とスペース）を、確定と同時に転送せず確定文字列の末尾へ連結して1回で確定する実装（libsekka単独、C ABI/fcitx5-sekka/srcは無改変）"
  - "D-163: 印字できないキー（Enter/Esc/Tab/矢印/Ctrl系）の消失問題への対処方針の記録（proceed。Claude Codeのチャット入力欄に限定される事象はtodoへ切り出し）"
  - "D-164: D-158で意味が変わった9件の既存テスト（capi 4件・E2E 4件・C++ 1件）の書き換えと、その根拠の記録"
affects: [09-03, 09-04]

# Actuals (#2632)
actuals:
  tokens: 13197
  tasks: 3
  commits: 6
plan_head_before: 35f83f0eae97bfd96bf0b9a070da9e51a3aa4172

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "確定判定を戻り値でなくcommitted_outputの有無で行う（二重flushの罠の回避、Pitfall 2）"
    - "keysym範囲によるD-158/D-162の分岐（is_printable_ascii、0x20-0x7E）をdispatch_inputの中でis_romaji_charとAnything elseの間に挟む"

key-files:
  created:
    - e2e/test_printable_key_commit.py
    - .planning/phases/09-backspace/red-evidence/09-02-task2-cargo-red.txt
    - .planning/phases/09-backspace/red-evidence/09-02-task2-e2e-red.txt
    - .planning/todos/pending/2026-09-27-claude-code-chat-loses-commit-before-forwarded-key.md
  modified:
    - libsekka/src/capi.rs
    - libsekka/src/context.rs
    - e2e/test_key_operations.py
    - e2e/test_edge_cases.py
    - fcitx5-sekka/test/basic_test.cpp
    - .planning/phases/09-backspace/09-D155-LOG.md

key-decisions:
  - "D-163を`workaround`から`proceed`へ変更（トレーサー確認時、ユーザー再確認）。消失はAlacritty上のClaude Codeチャット入力欄（TUI）に限定され、cat/nano/geditでは再現しない。Sekka側のEnter/Esc/Tab/矢印/Ctrl系の扱いは変えず、Claude Code側の調査はPhase 9の外のtodoへ切り出した"
  - "D-158はlibsekkaのみで実装し、C ABI宣言行とfcitx5-sekka/srcは変えなかった（Claude's Discretion）。is_printable_asciiをヘルパー関数として独立させ、commit_with_trailing_charの連結判定はcommit_raw_romajiの戻り値でなくcommitted_outputの有無で行う（09-RESEARCH Pattern 1のスケッチを訂正）"
  - "is_romaji_charのドキュメントコメントを訂正し、本家sekka-skip-charsの`=`/`` ` ``/`+`の扱いとD-158で不採用にした理由を明記した。選び直し中の「Other key (D-09)」コメントにもD-158を追記した。どちらも本体（関数のロジック）は無改変"
  - "PLAN.mdが指定した2箇所のコメント修正内容は日本語の説明文だったが、既存のRustドキュメントコメントが一貫して英語のため、意味を保った英語コメントとして実装した（D-158/D-09のキーワードは維持し、verifyのgrep条件を満たす）"

requirements-completed: [COMMIT-01, COMMIT-02]

coverage:
  - id: D1
    description: "D-158: 印字できるキーの確定連結（ローマ字入力中・確定表示中・選び直し中の全状態、境界値0x1F/0x20/0x7E/0x7F、Ctrl/Alt/Super付き）"
    requirement: "COMMIT-01"
    verification:
      - kind: unit
        ref: "libsekka/src/capi.rs#capi::tests (a_printable_symbol_*, is_printable_ascii_covers_exactly_0x20_to_0x7e, printable_ascii_boundaries_decide_between_appending_and_forwarding)"
        status: pass
      - kind: unit
        ref: "libsekka/src/context.rs#context::tests::commit_with_trailing_char_appends_to_whatever_this_key_event_committed"
        status: pass
      - kind: e2e
        ref: "e2e/test_printable_key_commit.py (5 tests)"
        status: pass
    human_judgment: false
  - id: D2
    description: "D-164: D-158で意味が変わった既存テスト9件（capi 4件・E2E 4件・C++ 1件）の書き換えと、Enter/Esc/Tab/矢印/Ctrl系（D-162）・D-28の既存テストの無改変維持"
    verification:
      - kind: unit
        ref: "libsekka/src/capi.rs#capi::tests (書き換えた4件・触らない5件)"
        status: pass
      - kind: integration
        ref: "fcitx5-sekka/test/basic_test.cpp::NonCharKeyCommitsRomajiAndForwards (ctest 70/70)"
        status: pass
      - kind: e2e
        ref: "e2e/test_key_operations.py, e2e/test_edge_cases.py (書き換えた3件・触らないEnter/Esc/Tab/RightArrow/CHAR_KEYS)"
        status: pass
    human_judgment: false
  - id: D3
    description: "D-163: 印字できないキー消失問題への対処方針の記録（proceed）とClaude Code固有事象のtodo切り出し"
    verification: []
    human_judgment: true
    rationale: "ユーザーの実機再確認と方針判断そのものであり、自動テストでは検証できない（09-D155-LOG.md `## D-163` 節が記録の正）"

duration: 継続セッション（複数セッションにまたがる。本セッションはTask 3のみ）
completed: 2026-09-27
status: complete
---

# Phase 9 Plan 2: 印字できるキーの確定連結（D-158）と印字できないキー消失への対処方針（D-163） Summary

**確定と同時に押した記号・スペースを転送せず確定文字列へ連結する`commit_with_trailing_char`をlibsekka単独で実装し、ローマ字入力中・確定表示中・選び直し中の全状態と境界値・修飾キーに広げて3層ゲート（cargo test 339件・ctest 70件・pytest e2e 130件+xfail1件）を緑にした。**

## Performance

- **Duration:** 継続セッション（Task 1/2は前セッション、本セッションはTask 3のみ実行）
- **Completed:** 2026-09-27T09:48:50Z
- **Tasks:** 3（Task 1: D-163 checkpoint:decision、Task 2: D-158トレーサー、Task 3: D-158の拡張）
- **Files modified:** 10（新規4件・更新6件、プラン全体）。本セッション（Task 3）は5ファイル（capi.rs、test_printable_key_commit.py、test_key_operations.py、test_edge_cases.py、basic_test.cpp）

## Accomplishments

- **D-158（COMMIT-01）**: 印字できるキー（記号全般とスペース）は、確定と同時に転送せず、そのキーイベントで確定するもの（ローマ字バッファ、または確定表示中の語）の末尾へ連結して1回のCommitStringで確定するようになった。確定するものが無ければ従来どおり未消費でアプリへ届く
- ローマ字入力中・確定表示中・選び直し中の3状態すべてと、keysymの境界値（0x1F/0x20/0x7E/0x7F）、Ctrl/Alt/Super付き（D-162で対象外）を、capi単体テスト9本・contextテスト1本・E2E 5本でカバーした
- **D-163**: 印字できないキー（Enter/Esc/Tab/矢印/Ctrl系）で確定文字列が消える件は、トレーサー確認後のユーザー再確認により`proceed`（Sekkaのコードは変えず、消失はAlacritty上のClaude Codeチャット入力欄に限定されると判明したため対応をPhase 9の外へ切り出す）に変更された。09-03はこの判断のもとで計画どおり進む
- **D-164**: D-158で意味が変わった9件の既存テスト（capi 4件・E2E 4件・C++ 1件）を書き換え、Enter/Esc/Tab/矢印/Ctrl系（D-162）とD-28の文字キーテストは無改変で緑のまま維持した
- 変更前の赤（トレーサーのcapiテストとE2E）を`red-evidence/`の2ファイルに保存済み

## Task Commits

各タスクはアトミックにコミットされている（前セッション分を含む、プラン全体）:

1. **Task 1: D-163 checkpoint:decision** — 記録は Task 2 のコミットに同梱、後に訂正コミットで更新（下記2件）
2. **Task 2: D-158トレーサー（`C t r l +` → 「Ctrl+」）** - `921300a` (feat)
3. **D-163を`workaround`から`proceed`へ変更** - `d5d1e21` (docs)
4. **Task 3: D-158を全状態・境界値・修飾キーに拡張** - `09d6770` (feat)

**Plan metadata:**
- `74ecd2f` (docs: SUMMARY.md作成)
- `c6f79f4` (docs: SUMMARY.md自己チェック追記 + STATE.md/ROADMAP.md更新)
- `9b091b2` (docs: state.jsonミラー同期)

## Files Created/Modified

- `libsekka/src/capi.rs` - `is_printable_ascii`、`dispatch_input`のD-158分岐、capi単体テスト9本（トレーサー1本＋Task3の6本＋書き換え済み既存2本）、is_romaji_charと選び直し中コメントの訂正
- `libsekka/src/context.rs` - `commit_with_trailing_char`（committed_outputの有無で連結判定）、単体テスト1本
- `e2e/test_printable_key_commit.py` - D-158のE2E 5本（新規ファイル、トレーサー1本＋Task3の4本）
- `e2e/test_key_operations.py` - NON_CHAR_KEYSからSpace除去（4キーに）、通算1回テストの期待値・数え方をD-158対応に更新、`test_ローマ字入力中の非文字キー...`を`test_ローマ字入力中のSpace...`に改名
- `e2e/test_edge_cases.py` - `test_記号のみのバッファがSpaceでraw確定される`の期待値をD-158対応（". "、転送なし）に更新
- `fcitx5-sekka/test/basic_test.cpp` - `NonCharKeyCommitsRomajiAndForwards`がSpaceの代わりにTabを送るように変更
- `.planning/phases/09-backspace/09-D155-LOG.md` - `## D-163`節（当初`workaround`→`proceed`への変更記録を含む）
- `.planning/todos/pending/2026-09-27-claude-code-chat-loses-commit-before-forwarded-key.md` - Claude Codeチャット入力欄固有の消失事象のtodo（新規）
- `.planning/phases/09-backspace/red-evidence/09-02-task2-cargo-red.txt` / `09-02-task2-e2e-red.txt` - トレーサーの変更前の赤の証拠（新規）

## D-164: 書き換えたテストの全件（旧名→新名、理由）

**capi（Task 2、4件）:**

1. `non_character_keys_during_input_commit_the_romaji_and_forward` → `a_space_during_input_is_appended_to_the_romaji_and_not_forwarded`（改名）: SpaceはD-158で連結して確定・転送なしになったため、非文字キー family から外れた
2. `the_case_is_preserved_on_commit`（改名なし）: 期待値が"Hello"+転送 から "Hello "（連結）+転送なし に変わった
3. `a_non_character_key_in_the_commit_display_state_commits_and_forwards`（改名なし）: パラメータ配列から`(0x20, 0)`を除去（Space専用テストへ分離）
4. `a_symbol_only_buffer_is_raw_committed_by_space`（改名なし）: 期待値が"."+転送 から ". "（連結）+転送なし に変わった

**E2E（Task 3、4件）:**

5. `e2e/test_key_operations.py` `NON_CHAR_KEYS`: Space の param を除去（Enter/Esc/Tab/RightArrowの4キーに）
6. `test_確定表示状態から複数キーを送っても日本語は通算1回しかコミットされない`（改名なし）: Act 1のCommitStringボディが"日本語 "（連結）になったことを明示的にassertし、通算の数え方を完全一致から`startswith("日本語")`に変更
7. `test_ローマ字入力中の非文字キーはローマ字のまま確定して転送する` → `test_ローマ字入力中のSpaceはローマ字に連結して確定し転送しない`（改名）: 期待値が"nihongo"+転送 から "nihongo "（連結）+転送なし に変わった
8. `e2e/test_edge_cases.py::test_記号のみのバッファがSpaceでraw確定される`（改名なし）: 期待値が"."+転送 から ". "（連結）+転送なし に変わった

**C++（Task 3、1件）:**

9. `fcitx5-sekka/test/basic_test.cpp::NonCharKeyCommitsRomajiAndForwards`（改名なし）: 送るキーをSpace（0x20）からTab（0xFF09）に変更（Spaceはもう「Anything else」分岐に来ないため）

**RESEARCH Test Inventoryが挙げていなかったもの**: `the_case_is_preserved_on_commit`・`a_symbol_only_buffer_is_raw_committed_by_space`・E2Eの通算1回のテスト・C++の`NonCharKeyCommitsRomajiAndForwards`は、planner（Task 3のaction）がSpaceを使うテストを洗い直して見つけたもの。

## トレーサーの赤の証拠（red-evidence/）

- `09-02-task2-cargo-red.txt`: 変更前は`a_printable_symbol_during_input_is_appended_to_the_romaji_and_not_forwarded`がpanickedで失敗（`+`が確定文字列に含まれず、「Ctrl」だけが確定されて`+`が転送される旧挙動と食い違うため）
- `09-02-task2-e2e-red.txt`: 変更前は隔離DBus E2Eで`FAILED`、CommitStringのボディが`('Ctrl',)`のみ（`+`が含まれない）

## D-163（印字できないキー消失問題への対処方針）

`09-D155-LOG.md`の`## D-163`節、1行目は`D-163: proceed`。

- 当初ユーザーは`workaround`（Sekka側で回避策を探る）を選択したが、トレーサー確認時の実機再確認で、消失が**Alacritty上で動くClaude Codeのチャット入力欄（TUI）に限定される**（同じAlacritty上の`cat`/`nano`/`gedit`では再現しない）ことが判明し、`proceed`へ変更した
- Sekka側のコード（Enter/Esc/Tab/矢印/Ctrl系の確定＋転送、D-162）はこのプランでもこれ以降も変えない
- Claude Code固有の事象は`.planning/todos/pending/2026-09-27-claude-code-chat-loses-commit-before-forwarded-key.md`で追う（Phase 9の外）
- 09-03のprecondition（`D-163: workaround`ではないこと）は成り立ち、フェーズは計画どおり09-03へ進む
- 09-04の実機確認はAlacritty上の`cat`/`nano`とgeditで行い、Claude Codeは対象外とする

## Decisions Made

- D-158はlibsekka単独で実装し、C ABI宣言行と`fcitx5-sekka/src`は変えなかった（Claude's Discretion）
- `commit_with_trailing_char`の連結判定は`commit_raw_romaji`の戻り値でなく`committed_output`の有無で行う（09-RESEARCH Pattern 1のスケッチの訂正、Pitfall 2の二重flushの罠を回避するため）
- `is_romaji_char`のドキュメントコメントを訂正し、`=`/`` ` ``/`+`を本家の変換分岐（フレーズ検索・送り仮名マーカー）との対比とD-158不採用の理由で説明した（関数本体は無改変）
- PLAN.mdが提示した2箇所のコメント修正の文言は日本語の説明文だったが、`capi.rs`の既存ドキュメントコメントが一貫して英語であるため、意味とD-158/D-09のキーワードを保った英語コメントとして実装した（verifyのgrep条件`D-158`/`D-09`はどちらも満たす）
- 新規capiテストの配置は、`a_printable_symbol_with_nothing_to_commit_is_not_consumed`を`a_non_character_key_with_an_empty_buffer_is_not_consumed`の直後、`a_printable_symbol_with_ctrl_alt_or_super_commits_and_forwards`を境界値テストの直後とした（PLAN.mdが明示していない2件について、関連するテストの近くへ配置）

## Deviations from Plan

None - plan executed as written（PLAN.mdの手順・acceptance_criteria・verifyコマンドをすべて満たした。上記の「PLAN.mdが提示した2箇所のコメント修正の文言」はコメント言語の解釈判断であり、verifyのgrep条件を両方満たすためRule 1-4のいずれにも該当しない）。

## Issues Encountered

None

## User Setup Required

None - 外部サービス設定は不要。

## テスト件数

- `cargo test`（lib）: Task 2後は332件、Task 3後は**339件**、すべて緑
- `ctest`: **70/70**、全通過
- `pytest e2e`: **130 passed, 1 xfailed** in 86.23s（xfailは`test_脱落_Henkaでは変換が上位5件に含まれる`、Phase 03.1由来の既知のxfail、本プランと無関係）

## Next Phase Readiness

- 09-03（候補選択中BackSpaceの修正）のpreconditionは成立（`D-163: proceed`。`workaround`ではない）。フェーズは計画どおり進む
- D-163の`proceed`により、09-04の実機UAT（COMMIT-02判定）はAlacritty上の`cat`/`nano`とgeditで行い、Claude Codeのチャット入力欄は対象外とする（todoで別途追跡）
- ベースライン（09-01時点、HEAD `9e01163`）: lib 330件・bin 19件・ctest 70件・E2E 127件収集 → 本プラン後: lib 339件・ctest 70件・E2E 131件収集（130 passed + 1 xfail）

---
*Phase: 09-backspace*
*Completed: 2026-09-27*

## Self-Check: PASSED

- 作成/更新ファイル11件すべて`[ -f ]`で存在確認済み（e2e/test_printable_key_commit.py、red-evidence 2件、todoファイル、capi.rs、context.rs、test_key_operations.py、test_edge_cases.py、basic_test.cpp、09-D155-LOG.md、本SUMMARY.md）
- コミット4件すべて`git log --oneline --all`で確認済み（921300a、d5d1e21、09d6770、74ecd2f）
- Task 3の`<acceptance_criteria>`と2本の`<automated>` verifyコマンド、および全体`<verification>`の7項目を実行し全て合格（本文中の「テスト件数」節参照）
