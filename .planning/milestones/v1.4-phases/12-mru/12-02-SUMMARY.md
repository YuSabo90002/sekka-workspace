---
phase: 12-mru
plan: 02
subsystem: learning
tags: [mru, word-registration, user-dict, record-selection, e2e]

requires:
  - phase: 12-mru
    provides: "12-01 の MRU record_selection（last_selected の通し番号）と open の一度きりの移行"
provides:
  - "単語登録（Ctrl-R）が通常の確定と同じ record_selection で記録される（D-194）。finish_registration は record_selection の成功後に save()（REG-09）"
  - "Dictionary::record_registration と UserDict::record_registration の削除（別名・ラッパーなし）。libsekka・fcitx5-sekka・e2e に record_registration の語は無い"
  - "登録の context テストと E2E が通し番号の大小で確かめる形になった"
affects: [12-03, 12-04, 12-05, 12-06]

plan_head_before: 136d7b68f6eee726dbdb7370f6ef0f55b5bc42ec

actuals:
  tokens: 7039
  tasks: 2
  commits: 3

tech-stack:
  added: []
  patterns:
    - "学習の出口は flush_last_commit と finish_registration の2か所のまま、どちらも record_selection を呼ぶ"
    - "番号の絶対値でなく『登録が最後の記録なので最大』という大小で確かめる（D-201）"

key-files:
  created: []
  modified:
    - libsekka/src/dictionary/mod.rs
    - libsekka/src/dictionary/user_dict.rs
    - libsekka/src/context.rs
    - e2e/test_word_registration.py

key-decisions:
  - "登録専用の書き込み経路を残さず、finish_registration の呼び先を record_selection に替えただけにした（本体は c11cf76 の本体の呼び先置き換えと機械的に一致）"
  - "RED コミットでは新テストと相対比較化したテストだけを先に入れ、record_registration の削除と旧6本の削除は GREEN に入れた"

requirements-completed: [LEARN-04, TEST-05]

coverage:
  - id: D1
    description: "単語登録が通常の確定と同じ record_selection で書かれ、record_registration がどこにも無い（学習の出口は2か所のまま）"
    requirement: "LEARN-04"
    verification:
      - kind: unit
        ref: "libsekka/src/dictionary/mod.rs#read_only_dictionaries_refuse_record_selection"
        status: pass
      - kind: unit
        ref: "libsekka/src/context.rs#finish_registration_records_nothing_for_the_candidate_staged_before_ctrl_r"
        status: pass
      - kind: other
        ref: "git grep -n record_registration -- libsekka fcitx5-sekka e2e が空、テスト以外の context.rs の record_selection( 呼び出しが2つ、finish_registration / flush_last_commit の c11cf76 との機械比較"
        status: pass
    human_judgment: false
  - id: D2
    description: "同じ（読み, 単語）を重ねて登録しても1行で、登録した語は他の語を学習済みの読みでも先頭になる（REG-06 / REG-07）"
    requirement: "LEARN-04"
    verification:
      - kind: unit
        ref: "libsekka/src/dictionary/user_dict.rs#record_selection_never_duplicates_a_reading_word_pair"
        status: pass
      - kind: unit
        ref: "libsekka/src/context.rs#finish_registration_puts_the_word_first_even_over_a_learned_word"
        status: pass
      - kind: e2e
        ref: "e2e/test_word_registration.py::test_同じ読みと単語を重ねて登録しても辞書に重複ができない"
        status: pass
      - kind: e2e
        ref: "e2e/test_word_registration.py::test_別の語を学習済みの読みでも登録した語が第1候補になる"
        status: pass
    human_judgment: false
  - id: D3
    description: "登録した語があいまい一致でも出て、SIGTERM 再起動と SIGKILL の後も残る（REG-08 / REG-09）"
    requirement: "LEARN-04"
    verification:
      - kind: unit
        ref: "libsekka/src/dictionary/user_dict.rs#record_selection_indexes_a_reading_that_exists_only_in_the_user_dictionary"
        status: pass
      - kind: e2e
        ref: "e2e/test_word_registration.py::test_登録した語がローマ字の揺れでも候補に出る"
        status: pass
      - kind: e2e
        ref: "e2e/test_word_registration.py::test_登録した語がSIGTERM再起動後も残る"
        status: pass
      - kind: e2e
        ref: "e2e/test_word_registration.py::test_登録した語がSIGKILL後も残る"
        status: pass
    human_judgment: false
  - id: D4
    description: "3層ゲート（build_command → cargo test → ctest → pytest e2e）が全て緑"
    requirement: "TEST-05"
    verification:
      - kind: other
        ref: "cd libsekka && cargo test; ctest --test-dir fcitx5-sekka/build; cd e2e && pytest -v"
        status: pass
    human_judgment: false

duration: 約 8 min
completed: 2026-10-02
status: complete
---

# Phase 12 Plan 02: 単語登録を record_selection に統合 Summary

**単語登録（Ctrl-R）の記録を通常の確定と同じ `record_selection` に統合し、v1.3 の「読みの最大＋1」の `record_registration` をトレイト・`UserDict`・テストから消して、登録のテストを通し番号の大小による相対比較に直した。**

## Performance

- **Duration:** 約 8 min
- **Started:** 2026-10-02T14:37:00Z（概算）
- **Completed:** 2026-10-02T14:45:00Z（概算）
- **Tasks:** 2（Task 1 は TDD で RED → GREEN の2コミット）
- **Files modified:** 4（作成 0、変更 4）

## Accomplishments

- **統合（LEARN-04 / D-194）。** `SekkaContext::finish_registration` の呼び先を `dict.record_selection(&reading, &word)` に替えた。成功したときだけ `let _ = dict.save();`（REG-09 の明示保存）は残した。本体は c11cf76 の本体の `record_registration` を `record_selection` に置き換えたものと機械的に一致する。`Dictionary::record_registration`（トレイトの既定実装と doc）と `UserDict::record_registration` の impl は削除し、別名・ラッパーは作っていない。
- **学習の出口は2か所のまま。** テスト以外の `context.rs` の `record_selection(` の呼び出しはちょうど2つ（`flush_last_commit` と `finish_registration`）。`flush_last_commit` の本体は c11cf76 から変わらない（doc の1文だけを「学習の出口は2か所」に直した）。
- **doc の更新。** トレイト `record_selection` の doc に「登録も同じメソッドで記録される」を、`update_entries_atomically` の doc とインデックスフックのコメントに「学習と単語登録の唯一の書き込み経路」「ユーザー辞書だけにある読みはこのフックで届く（REG-08）」を足し、D-182 の文を D-194 に直した。
- **単体テスト。** `read_only_dictionaries_refuse_record_registration` を `read_only_dictionaries_refuse_record_selection` に置き換えた（Pitfall 7）。`record_selection_never_duplicates_a_reading_word_pair`（REG-06）と `record_selection_indexes_a_reading_that_exists_only_in_the_user_dictionary`（REG-08）を足した。
- **context テストの相対比較化（D-201）。** 登録の番号の絶対値を見ていた4本を大小の比較に直した（下の表）。
- **E2E の相対比較化（D-201）。** REG-06 の `ishibi_rows[0][2] == 2` を「石火 の値がダンプ全行の最大かつ2以上」に替えた。`test_word_registration.py` から `頻度` / `frequency` / `D-182` の語を無くした。

### 削除したテストと足したテスト

| 種別 | テスト名 |
| ---- | -------- |
| 削除（`user_dict.rs`） | `record_registration_sets_the_frequency_one_above_the_readings_maximum`、`record_registration_starts_a_new_reading_at_one`、`record_registration_dedup_keeps_a_single_entry_for_the_same_pair`、`record_registration_adds_the_reading_to_the_roman_and_symspell_indexes`、`record_registration_lands_on_exactly_800_with_8_threads_of_100`、`record_registration_returns_an_error_without_deleting_a_key_holding_a_broken_value` |
| 足した（`user_dict.rs`） | `record_selection_never_duplicates_a_reading_word_pair`、`record_selection_indexes_a_reading_that_exists_only_in_the_user_dictionary` |
| 置き換え（`mod.rs`） | `read_only_dictionaries_refuse_record_registration` → `read_only_dictionaries_refuse_record_selection` |

並行のテストは 12-01 の `concurrent_selection_of_distinct_words_keeps_every_entry_with_unique_last_selected` が受け持つ（D-201）。壊れた値を消さないテストは `record_selection_returns_an_error_without_deleting_a_key_holding_a_broken_value` が既にある。

### 相対比較にした assert（旧値 → 新しい比べ方）

| テスト | 旧 | 新 |
| ------ | -- | -- |
| context `finish_registration_puts_the_word_first_even_over_a_learned_word` | 石火 = 3、赤化 = 2 | 2件・先頭が 石火・2番目が 赤化・石火 の `last_selected` > 赤化 の `last_selected`（最後の `Sekka` + Ctrl-J の preedit が 石火 は残した） |
| context `finish_registration_records_nothing_for_the_candidate_staged_before_ctrl_r` | `vec![DictEntry::new("石火").with_last_selected(1)]` の等値 | 1件・語が 石火・その番号が（せき, 石）と（か, 火）のどの番号より大きい |
| context `nested_registration_registers_the_inner_word_into_the_outer_word` | `sekka_entries[0].last_selected == 1` | 1件・語が 石火 は残し、番号は `seki_entries[0].last_selected` より大きい |
| context `finalize_for_reset_commits_only_the_outermost_reading` | doc と assert のメッセージの「D-182 `record_registration`」 | 「D-194 `record_selection` of the registered pair」（期待値 `with_last_selected(1)` は変えていない） |
| E2E `test_同じ読みと単語を重ねて登録しても辞書に重複ができない` | `ishibi_rows[0][2] == 2` | 石火 が1行で、その値がダンプ全行の最大かつ2以上（メッセージに実測の行とダンプ全行） |

### REG-06 のダンプの実測

`[REG-06ダンプ] [('か', '火', 5), ('せき', '石', 4), ('せっか', '石火', 6)]`。2回の登録で 石・火 の内側の確定が先に番号を取り（石 = 4、火 = 5）、（せっか, 石火）は最後に記録されて 6。行は1行のまま（旧実装では 2）。研究 Pitfall 2 の導出と同じ並び。

## Task Commits

1. **Task 1（RED）:** 新テストと相対比較化したテストを先に入れた - `a4bde36`（test）。`cargo test` は 418 passed、2 failed（`finish_registration_records_nothing_for_the_candidate_staged_before_ctrl_r`: 石火 = 1 と 石 = 1 で大小が逆、`nested_registration_registers_the_inner_word_into_the_outer_word`: 石火 = 1 と 石 = 1）。どちらも計画した振る舞い（登録が最後の記録）の assert で落ちた
2. **Task 1（GREEN）:** `finish_registration` の呼び先の置き換え、`record_registration` と旧6本の削除、doc の更新 - `3a42aa9`（feat）。`cargo test` 414 passed
3. **Task 2:** E2E の相対比較化と docstring の更新 - `e25894f`（test）。3層ゲートは緑

**Plan metadata:** 本ファイルを含むコミット（docs: complete plan）。

## 検証結果

- `cargo fmt --check`: 差分なし
- `cargo test`（libsekka）: lib 414 件 passed（12-01 後の 418 件 + 新規 2 件 − 削除 6 件）、`sekka-dict-tool` 19 件 passed、doc 0 件。失敗なし
- `ctest --test-dir fcitx5-sekka/build`: 100% tests passed, 0 tests failed out of 76
- `pytest -v`（e2e）: `190 passed, 1 xfailed in 125.40s (0:02:05)`（xfailed は既存の strict xfail）。REG-06〜09 の E2E 5本（重複なし / 別の語を学習済みでも第1候補 / ローマ字の揺れ / SIGTERM 再起動 / SIGKILL）、`test_石火を登録してアプリへ確定し次の変換で第1候補になる`、12-01 のトレーサー `test_回数ではなく最後に選んだ語が第1候補になる` はいずれも PASSED
- Task 1 の verify（fmt・cargo test・名指しのテスト9本・`record_registration` の不在・`record_selection(` が2つ・`finish_registration` / `flush_last_commit` の c11cf76 との機械比較・C ABI / C++ / `romaji.rs` / E2E 共通ヘルパー / `candidate.rs` の無変更）と Task 2 の verify（文言・ビルド・3層ゲート・名指しの E2E）は終了コード 0

## Decisions Made

- 登録専用の書き込み経路を残さず、呼び先の置き換えだけにした。登録した語は「その読みで最後に選んだ語」として番号を取るので、同じ読みの先頭になり（REG-07）、同じ組の再登録は番号の更新だけで重複しない（REG-06）。
- RED コミットは新テストと相対比較化したテストに限り、`record_registration` と旧6本の削除は GREEN に入れた（旧6本は `record_registration` を呼ぶため、削除が実装の変更と同時になる）。

## Deviations from Plan

None - plan executed exactly as written.

（補足: 計画の Task 1 の RED は、`record_selection` 側の単体テスト3本は統合前から緑のため、赤になるのは入れ子の登録と内側の確定を比べる context テスト2本だけだった。これは計画どおりで、停止条件には当たらない。）

## Issues Encountered

None

## Known Stubs

なし。

## Threat Flags

なし（新しいネットワーク・認証・ファイルアクセスの面は増えていない。T-12-02-01〜05 の緩和は、重複なしの単体テストと E2E、`save()` が残ることの機械比較と SIGKILL の E2E、`record_registration` の全削除、`read_only_dictionaries_refuse_record_selection`、`conftest.py` / `dbus_helpers.py` の無変更で確かめた）。

## 次のプランへの申し送り

- **12-03 へ:** `merge_candidate` の doc・テスト名・assert のメッセージの `frequency` の文はまだ残っている（D-193 で直す）。context の LEARN-01 テスト、`candidate.rs` の doc とテスト名、`test_candidate_ranking.py` の docstring も 12-03 の範囲のまま。
- **VERIFICATION へ:** covered_files に `libsekka/src/candidate.rs`・`libsekka/src/romaji.rs`・共有プランニング文書を入れない（D-203）。STATE の `completed_phases` はフェーズ完了前は 0 のままであること。

## Self-Check: PASSED

- 変更したファイル 4 本（`mod.rs`・`user_dict.rs`・`context.rs`・`test_word_registration.py`）が存在し、コミット `a4bde36`（test）・`3a42aa9`（feat）・`e25894f`（test）が `git log` にあり、`git rev-list --count 136d7b6..HEAD` は 3
- 受け入れ条件: `git grep -n record_registration -- libsekka fcitx5-sekka e2e` が空、`test_word_registration.py` に `頻度` / `frequency` / `D-182` / `ishibi_rows[0][2] == 2` が無い、新しい3本の単体テストと登録の context テスト4本が緑、REG-06〜09 の E2E と 12-01 のトレーサーが PASSED

---
*Phase: 12-mru*
*Completed: 2026-10-02*
