---
phase: 10-word-registration
plan: 01
subsystem: input-method
tags: [rust, c-abi, fcitx5, word-registration, user-dict, sled, symspell]

# Dependency graph
requires: []
provides:
  - "Ctrl-R が確定表示中の段でだけ登録モードへ入る経路（`begin_registration`）"
  - "登録中の入れ子構造（`RegistrationSession`、`active`/`active_mut`、`absorb_registration_output`）— D-171 の段数無制限の再帰を表す土台"
  - "Enter で登録＋アプリへ確定する経路（`finish_registration`）"
  - "`Dictionary::record_registration`（D-182: 最大＋1・重複なし・索引反映）と、`record_selection`/`record_registration` が共有する `update_entries_atomically`"
  - "登録中の C ABI 3つ（`sekka_context_is_registering` / `_get_registration_reading` / `_get_registration_prompt`）と `sekka.cpp` の `updateRegistrationPanel()`"
affects: ["10-02", "10-03", "10-04", "10-05", "10-06"]

# Actuals (#2632)
actuals:
  tokens: 23925
  tasks: 2
  commits: 2

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "登録モードは入れ子の SekkaContext（ARCHITECTURE 案C）— RegistrationSession.inner がそれ自身また registration を持てることで D-171 の再帰を表す"
    - "辞書への書き込みは共有 CAS ヘルパー（update_entries_atomically）1か所に集約し、索引フック（roman_index/symspell_index）もそこにだけ置く"
    - "capi.rs のキー分岐を SekkaContextFfi でなく &mut SekkaContext に一般化し、route_key として切り出す（登録中の内側の段にも同じ分岐を再利用するため）"

key-files:
  created:
    - e2e/test_word_registration.py
    - .planning/phases/10-word-registration/red-evidence/10-01-task1-e2e-red.txt
  modified:
    - libsekka/src/context.rs
    - libsekka/src/capi.rs
    - libsekka/src/dictionary/mod.rs
    - libsekka/src/dictionary/user_dict.rs
    - fcitx5-sekka/src/sekka.h
    - fcitx5-sekka/src/sekka.cpp

key-decisions:
  - "LastCommit.reading(D-168) は build_candidate_list の戻り値をタプル (Vec<Candidate>, String) に変えて運ぶ。LastCommit を作る場所は convert_and_stage と confirm の2か所だけだった（grep で確認、テスト以外に増えていない）"
  - "registration_prompt() は2段目以降の reading だけを並べる（いちばん外側の reading は client preedit 側に出るため、prompt では繰り返さない）。最初の実装で「1段でも自分の reading を含めてしまう」バグを作り、テストで検出して直した"
  - "capi.rs の一般化: handle_selecting_key / dispatch_input を &mut SekkaContext ベースに変え、route_key として切り出した。sekka_context_process_key_event 本体の分岐をそのまま route_key に移し、登録中は handle_registration_key → route_key(ctx.active_mut(), ...) へ委譲する形にした"
  - "登録直後の明示 save（Claude's Discretion）: finish_registration は record_registration が Ok を返したら同じ辞書の save() を続けて呼ぶ。D-35 のとおり、record_registration と save のどちらの失敗もアプリへの確定を止めない"
  - "flush_last_commit の防御ガード（Claude's Discretion）: self.registration.is_some() なら何もせず false を返す。capi の振り分けが正しければ到達しないが、D-179/D-181 の「C-r 前の候補は学習しない」を1か所で守る保険として置いた"
  - "capability の無いアプリでの並べ方（Claude's Discretion）: auxUp に「読み + 半角スペース + prompt」、preedit に単語（読みを捨てず、登録ラベルの前に出す）"

requirements-completed: [REG-01, REG-02, REG-03, REG-06, REG-07, REG-08]

coverage:
  - id: D1
    description: "変換中に Ctrl-R を押すと登録モードに入り、アプリの入力位置には下線つきの読みだけ、ポップアップには「登録 」ラベルと組み立て中の単語が出る（REG-01/D-170）"
    requirement: "REG-01"
    verification:
      - kind: unit
        ref: "libsekka/src/context.rs#context::tests::registration_entry_captures_the_typed_reading_not_the_candidate_reading"
        status: pass
      - kind: integration
        ref: "libsekka/src/capi.rs#capi::tests::registration_entry_registers_the_word_and_commits_it_through_the_c_abi"
        status: pass
      - kind: e2e
        ref: "e2e/test_word_registration.py::test_石火を登録してアプリへ確定し次の変換で第1候補になる"
        status: pass
    human_judgment: true
    rationale: "隔離DBusのシグナル（UpdateFormattedPreedit/UpdateClientSideUI）は自動テストで固定したが、classicui（fcitx5本体の描画）としての実際の見た目は10-06のUATが受け持つ範囲であり、このプランでは検証していない"
  - id: D2
    description: "登録モードの中ではローマ字入力とCtrl-J変換がそのまま使え、内側の段の確定はアプリへ出ず単語欄の末尾に足される（REG-02）"
    requirement: "REG-02"
    verification:
      - kind: unit
        ref: "libsekka/src/context.rs#context::tests::registration_inner_isolation_keeps_inner_commits_out_of_the_application"
        status: pass
      - kind: e2e
        ref: "e2e/test_word_registration.py::test_石火を登録してアプリへ確定し次の変換で第1候補になる"
        status: pass
    human_judgment: false
  - id: D3
    description: "Enter で（読み, 単語）がユーザー辞書に登録されて単語がアプリへ確定する（REG-03/D-172/D-176）"
    requirement: "REG-03"
    verification:
      - kind: unit
        ref: "libsekka/src/context.rs#context::tests::registration_inner_isolation_keeps_inner_commits_out_of_the_application"
        status: pass
      - kind: unit
        ref: "libsekka/src/context.rs#context::tests::registration_fuzzy_search_finds_the_registered_word_from_a_typo"
        status: pass
      - kind: integration
        ref: "libsekka/src/capi.rs#capi::tests::registration_entry_registers_the_word_and_commits_it_through_the_c_abi"
        status: pass
      - kind: e2e
        ref: "e2e/test_word_registration.py::test_石火を登録してアプリへ確定し次の変換で第1候補になる"
        status: pass
    human_judgment: false
  - id: D4
    description: "record_registration は最大＋1・重複なし・索引反映・並行性・読み取り専用の拒否の5点が単体テストで固定され、登録した語は次の変換の第1候補（REG-07）と打ち間違いのあいまい検索（REG-08）の両方で見つかり、小文字入力での群順（D-183）も変わらない"
    requirement: "REG-06"
    verification:
      - kind: unit
        ref: "libsekka/src/dictionary/user_dict.rs#dictionary::user_dict::tests::record_registration_sets_the_frequency_one_above_the_readings_maximum"
        status: pass
      - kind: unit
        ref: "libsekka/src/dictionary/user_dict.rs#dictionary::user_dict::tests::record_registration_dedup_keeps_a_single_entry_for_the_same_pair"
        status: pass
      - kind: unit
        ref: "libsekka/src/dictionary/user_dict.rs#dictionary::user_dict::tests::record_registration_lands_on_exactly_800_with_8_threads_of_100"
        status: pass
      - kind: unit
        ref: "libsekka/src/dictionary/mod.rs#dictionary::tests::read_only_dictionaries_refuse_record_registration"
        status: pass
      - kind: unit
        ref: "libsekka/src/context.rs#context::tests::finish_registration_puts_the_word_first_even_over_a_learned_word"
        status: pass
      - kind: unit
        ref: "libsekka/src/context.rs#context::tests::finish_registration_heads_the_dictionary_group_for_lowercase_input"
        status: pass
    human_judgment: false

duration: single-session
completed: 2026-09-28
status: complete
---

# Phase 10 Plan 01: 単語登録トレーサー Summary

**Ctrl-R で登録モードに入り、入れ子の SekkaContext で内側の変換を隠し、Enter で読みと単語をユーザー辞書へ「その読みの先頭」として登録してアプリへ確定する経路を、libsekka → C ABI → fcitx5 アドオン → 隔離 DBus E2E まで端から端まで通した**

## Performance

- **Duration:** single-session
- **Tasks:** 2/2
- **Files modified:** 8（作成2、変更6）

## Accomplishments

- Ctrl-R が確定表示中の段（`has_staged_candidate()`）でだけ D-12 の flush より前に判定され、登録モードへ入る（D-167）
- 登録モードはそれ自身が `SekkaContext` を内側に持つ入れ子構造（`RegistrationSession`）で、D-171 の段数無制限の再帰をそのまま表せる形にした
- 登録中の内側の確定（D-12 の flush・未変換ローマ字）はアプリへ出ず、`absorb_registration_output()` で単語欄（`draft`）の末尾に足される（REG-02）
- Enter で `finish_registration()` が確定表示中の候補／候補ウインドウで選んだ候補／未変換ローマ字（D-176）のいずれかを単語欄へ足し、`Dictionary::record_registration` でユーザー辞書へ登録し、単語をアプリへ確定する（REG-03）
- `Dictionary::record_registration`（D-182）を新設し、`UserDict::record_selection`（＋1）と CAS 本体・索引フックを共有する `update_entries_atomically` を1か所に集約した
- `sekka.cpp` の `updateRegistrationPanel()` が、アプリの入力位置（下線つきの読みだけ）とポップアップ（`登録 ` ラベル＋組み立て中の単語）を同時に設定する
- 隔離 DBus E2E `test_石火を登録してアプリへ確定し次の変換で第1候補になる` を新設し、変更前の赤（C-r が D-03 の確定＋転送に落ちて「赤化」が確定した記録）を `red-evidence/10-01-task1-e2e-red.txt` に残した

## Task Commits

Each task was committed atomically:

1. **Task 1: トレーサー（libsekka → C ABI → fcitx5 アドオン → 隔離 DBus E2E）** - `6f06b4d` (feat)
2. **Task 2: D-182 の record_registration と REG-07/REG-08/D-183 を固める** - `c80f00c` (test)

_Note: Task 2 は `tdd="true"` だが、実装変更は不要だった（Task 1 の登録プリミティブと `record_registration` が初回実行で全テストを通した）ため、テストのみの単一コミットになっている。_

## Files Created/Modified

- `libsekka/src/context.rs` - `LastCommit.reading`（D-168）、`RegistrationSession`、`registration` フィールド、`begin_registration`/`finish_registration`/`absorb_registration_output`/`active`/`active_mut`/表示用の getter、テスト6本
- `libsekka/src/capi.rs` - `route_key`/`handle_registration_key`、`dispatch_input`/`handle_selecting_key` の一般化、C ABI 3つ、テスト2本
- `libsekka/src/dictionary/mod.rs` - `Dictionary::record_registration`（既定 `Err(ReadOnlyViolation)`）、テスト1本
- `libsekka/src/dictionary/user_dict.rs` - `update_entries_atomically`（CAS と索引フックの共有）、`UserDict::record_registration`、テスト6本
- `fcitx5-sekka/src/sekka.h` - C ABI 3つの手書き宣言、`updateRegistrationPanel`/`attachCandidateList` の宣言
- `fcitx5-sekka/src/sekka.cpp` - `updateRegistrationPanel()`、`updatePreedit()` からの `attachCandidateList()` 切り出し
- `e2e/test_word_registration.py` - 登録用のミニ辞書フィクスチャ、補助関数（`_コミット列`/`_テキスト`/`_client_preedit`/`_panel`/`_打つ`/`_文字列を打つ`）、トレーサーの E2E
- `.planning/phases/10-word-registration/red-evidence/10-01-task1-e2e-red.txt` - 変更前の赤の記録

## Decisions Made

- `LastCommit` を作る場所は `convert_and_stage` と `confirm` の2か所だけだった（`grep -n 'LastCommit {' libsekka/src/context.rs` で確認、テストのコード内を除く）。想定どおりで、他に増えていない
- `registration_prompt()` は「2段目以降の reading だけ」を並べる設計にした。最初の実装は「自分の（いちばん外側の）reading も含めてしまう」誤りがあり、`registration_entry_captures_the_typed_reading_not_the_candidate_reading` が `Some("せっかい 登録 ")` を返して失敗したことで検出し、その場で直した（外側の reading は client preedit 側の `registration_reading()` に出るため、prompt 側で繰り返さない設計が正しい）
- `capi.rs` の一般化（Claude's Discretion、ARCHITECTURE 案の指示どおり）: `handle_selecting_key(ctx: &mut SekkaContext, ...)` と `dispatch_input(ctx: &mut SekkaContext, forward_key: &mut bool, ...)` に変え、`sekka_context_process_key_event` 本体にあった State::Selecting の分岐を `route_key` として切り出した。登録中は `handle_registration_key` が Enter 以外のキーを `route_key(ctx.active_mut(), ...)` へそのまま渡し、転送フラグは捨てる（登録中は何もアプリへ転送しない、REG-02）
- 登録直後の明示 save（Claude's Discretion）: `finish_registration` は `record_registration` が `Ok` を返した直後に同じ辞書の `save()` を呼ぶ（D-35 のとおり、どちらの失敗もアプリへの確定を止めない）
- `flush_last_commit` の防御ガード（Claude's Discretion）: `self.registration.is_some()` の間は何もせず `false` を返す。capi の振り分けが正しい限り到達しないコードパスだが、D-179/D-181（C-r 前の候補は学習しない）を1か所で守る保険として置いた
- capability の無いアプリでの並べ方（Claude's Discretion、10-CONTEXT.md に固定の記述なし）: `auxUp` に「読み + 半角スペース + prompt」、`preedit` に単語。読みを捨てず登録ラベルの前に出す形を選んだ
- `record_selection` の CAS 本体を `update_entries_atomically` に移した（Claude's Discretion）。索引フック（`roman_index`/`symspell_index` への insert）を1か所に置き、`record_selection`（＋1）と `record_registration`（D-182: 最大＋1）のどちらの書き込みも必ず索引を通すため（RESEARCH Pitfall 1/4）。既存の `record_selection` のテスト4本は `dca2f8e` から無改変で緑のまま

## Deviations from Plan

None - plan executed exactly as written（登録プロンプトの一時的な実装誤りは、書いた直後にテストが検出し同じ作業の中で直したものであり、計画からの逸脱ではなく通常の実装イテレーションとして扱った）。

## Issues Encountered

None。赤の証拠採取は、実装を先に完成させたあとで対象6ファイルの変更を一時的にパッチとして退避し（`git diff` → 保存）、`git checkout --` で該当ファイルだけを `dca2f8e` 相当へ戻して赤を記録し、`git apply` でパッチを復元する手順を取った（`git stash` は使用していない。破壊的操作の禁止事項に抵触しない、対象を明示した個別ファイルの `checkout --` のみを使用）。

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- このプランの時点で残っている機能の穴（後続プランが担当）:
  - 取消（Esc 等でのキャンセル）、候補ウインドウ中の C-r、候補の getter の `active()` への委譲 → 10-02
  - BackSpace・その他のキー・再帰（入れ子の登録）のテスト → 10-03
  - フォーカス喪失とリセット時の登録セッションの扱い → 10-04
  - classicui（fcitx5本体の描画）としての実際の見た目、実機 UAT → 10-06
- `cargo test` lib: 361 passed（Task 1 前 347 → Task 1 後 351 → Task 2 後 361）
- ctest: 70 passed（変更なし、回帰なし）
- pytest: 135 passed + 1 xfailed（既存の xfail は Phase 03.1 由来で本プランと無関係）
- Ready for 10-02

---
*Phase: 10-word-registration*
*Completed: 2026-09-28*

## Self-Check: PASSED

- All created/modified files found on disk (9/9 checked, including this SUMMARY).
- All task/metadata commit hashes found in git log (6f06b4d, c80f00c, 9337c5e).
