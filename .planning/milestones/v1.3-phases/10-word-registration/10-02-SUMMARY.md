---
phase: 10-word-registration
plan: 02
subsystem: input-method
tags: [rust, c-abi, fcitx5, word-registration, ctest, e2e]

# Dependency graph
requires:
  - phase: 10-01
    provides: "登録モードの入れ子構造（RegistrationSession）、begin_registration/finish_registration/absorb_registration_output/active/active_mut、登録の C ABI 3つ、Dictionary::record_registration"
provides:
  - "候補ウインドウ中（2回目以降の C-j）の C-r で登録モードに入る経路（D-167）と、送り仮名つき・数字・記号・ASCII残り読みを拒否する `is_registrable_reading`（D-169）"
  - "取消（Esc / Ctrl-G）が C-r を押す直前の状態（確定表示または候補ウインドウ）へ正確に戻る `cancel_registration`（D-174 / D-179 / REG-04）"
  - "単語欄も内側も空のままの Enter は何もしない（REG-05）、Enter は内側の3状態（候補ウインドウ中・確定表示中・未変換ローマ字）のどれからでも今の表示で登録する（D-172 / D-176）"
  - "登録中は候補の getter・select_candidate・confirm_candidate が active()/active_mut() へ委譲され、内側の候補ウインドウがポップアップの下段に出て、クリックは決定だけ（アプリへ出ない、REG-02 / D-116）"
  - "新規 ctest（fcitx5-sekka/test/registration_test.cpp）で C ABI と手書きヘッダー（sekka.h）のずれをビルドで検出できる"
affects: ["10-03", "10-04", "10-05", "10-06"]

# Actuals (#2632)
actuals:
  tokens: 16007
  tasks: 3
  commits: 3
  plan_head_before: a6b325466412c9e934201cc0e8325c4d841adbe5

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "context.rs の登録系メソッド（begin_registration/cancel_registration/finish_registration）は『いちばん内側の段だけを操作し、外側は触らない』という同じ形（Some(session) を取り、session.inner.is_registering() なら再帰委譲、そうでなければこの段で完結）を繰り返す"
    - "capi.rs の候補まわりの C ABI（get_candidate_count/get_candidates/select_candidate/confirm_candidate/get_candidate_index）はすべて ctx.ctx.active()/active_mut() を経由する。登録中でなければ active() は self を返すので、既存の挙動は無変更のまま登録中だけ委譲が効く"

key-files:
  created:
    - fcitx5-sekka/test/registration_test.cpp
  modified:
    - libsekka/src/context.rs
    - libsekka/src/capi.rs
    - fcitx5-sekka/test/CMakeLists.txt
    - e2e/test_word_registration.py

key-decisions:
  - "D-169 に読みへ ASCII が残る入力（`Kanj` → 「かんj」）を含めた（is_registrable_reading は「空でなく ASCII を1文字も含まない」の1条件）。SKK-JISYO.L の送りありの慣例キー「かk」と同じ形の見出しをユーザー辞書に作り、送りありの完全一致を汚すのを避けるため。計画の確認でユーザーが別の扱いを望む場合は is_registrable_reading の1か所を変えれば済む"
  - "handle_registration_key の Esc/Ctrl-G 分岐は、ctx.active().state() が Selecting かどうかで振り分けた: Selecting なら route_key へ委譲して D-09 のウインドウを閉じるだけの経路をそのまま再利用し（新しい取消ロジックを重複させない）、それ以外なら cancel_registration() を呼ぶ。q はここでは特別扱いせず、候補ウインドウ中は D-09 の表（handle_selecting_key）が、それ以外はただのローマ字入力がそのまま処理する"
  - "sekka_context_confirm_candidate は active_mut().finalize_staged() のあと必ず absorb_registration_output() を呼ぶ（登録中でなければ no-op）。C++ 側の SekkaCandidateList::selectAt はクリック時にこの2手順を呼ぶだけなので、C++ 側を無改修のまま登録中のクリックが『決定だけ』になる（D-116/D-173/D-175）"
  - "registration_test.cpp は sekka.h を直接 include する（save_test.cpp / candidate_list_test.cpp と同じ規律）。手書きヘッダーと capi.rs のずれをビルド時に検出でき、sekkacandidatelist.h も include して sekka.cpp（Instance が要る）はリンクしない"
  - "E2E の選び直し中の候補プレビューは、Preedit capability があるセッションでは panel の preedit（body[0]）ではなく client preedit（UpdateFormattedPreedit）に出ることを実測で確認した（sekka.cpp::updatePreedit の capability 分岐）。登録中の updateRegistrationPanel は無条件で両方に出すため、この違いは登録に入る前の通常の選び直し確認（テスト2の C-n）でのみ関係する"

requirements-completed: []  # REG-01〜05 はすべて 10-03/10-06 とも共有しており、宣言している他プランが全て完了するまで Complete にしない（#2388 shared-ID gate、requirements.ready-ids が 0/5 ready と判定）

coverage:
  - id: D1
    description: "候補ウインドウ中の C-r でも登録モードに入れ、送り仮名つき・数字・記号・ASCII残りの読みでは C-r が消費するだけで何も変えない（D-167/D-169、REG-01）"
    requirement: "REG-01"
    verification:
      - kind: unit
        ref: "libsekka/src/context.rs#context::tests::registration_entry_is_refused_for_okuri_numbers_symbols_and_ascii_readings"
        status: pass
      - kind: unit
        ref: "libsekka/src/context.rs#context::tests::registration_entry_accepts_okuri_nashi_case_based_and_lowercase_input"
        status: pass
      - kind: integration
        ref: "libsekka/src/capi.rs#capi::tests::ctrl_r_in_selection_mode_enters_registration"
        status: pass
      - kind: integration
        ref: "libsekka/src/capi.rs#capi::tests::ctrl_r_on_a_refused_shape_is_consumed_and_changes_nothing"
        status: pass
      - kind: integration
        ref: "libsekka/src/capi.rs#capi::tests::ctrl_r_during_romaji_input_still_commits_and_forwards"
        status: pass
      - kind: e2e
        ref: "e2e/test_word_registration.py::test_送り仮名つきの入力ではCtrlRは何もしない"
        status: pass
    human_judgment: false
  - id: D2
    description: "取消（Esc/Ctrl-G）で C-r を押す直前の状態（確定表示または候補ウインドウ）へ正確に戻り、何も登録・確定しない。内側の候補ウインドウ中の取消はウインドウを閉じるだけ（D-174/D-179、REG-04）"
    requirement: "REG-04"
    verification:
      - kind: unit
        ref: "libsekka/src/context.rs#context::tests::cancel_registration_restores_the_commit_display_exactly"
        status: pass
      - kind: unit
        ref: "libsekka/src/context.rs#context::tests::cancel_registration_restores_the_selection_window_exactly"
        status: pass
      - kind: integration
        ref: "libsekka/src/capi.rs#capi::tests::escape_and_ctrl_g_cancel_registration_back_to_the_staged_candidate"
        status: pass
      - kind: integration
        ref: "libsekka/src/capi.rs#capi::tests::escape_q_and_ctrl_g_in_the_inner_window_only_close_the_window"
        status: pass
      - kind: e2e
        ref: "e2e/test_word_registration.py::test_取消で確定表示中の候補へ戻り何も確定も登録もしない"
        status: pass
      - kind: e2e
        ref: "e2e/test_word_registration.py::test_候補ウインドウ中から入った登録を取り消すと同じ候補を選んだウインドウへ戻る"
        status: pass
      - kind: e2e
        ref: "e2e/test_word_registration.py::test_登録中の候補ウインドウのEscはウインドウだけを閉じる"
        status: pass
    human_judgment: false
  - id: D3
    description: "単語欄も内側も空のままの Enter は消費されるだけで、登録も確定も転送もせず登録モードに留まる（REG-05）"
    requirement: "REG-05"
    verification:
      - kind: unit
        ref: "libsekka/src/context.rs#context::tests::empty_draft_enter_changes_nothing"
        status: pass
      - kind: integration
        ref: "libsekka/src/capi.rs#capi::tests::enter_with_an_empty_word_is_consumed_and_changes_nothing"
        status: pass
      - kind: e2e
        ref: "e2e/test_word_registration.py::test_単語欄が空のEnterは何もしない"
        status: pass
    human_judgment: false
  - id: D4
    description: "Enter は内側の3状態（候補ウインドウ中・確定表示中・未変換ローマ字）のどれからでも今の表示で登録し、いちばん外側の段ならアプリへ確定する（D-172/D-176、REG-03）"
    requirement: "REG-03"
    verification:
      - kind: integration
        ref: "libsekka/src/capi.rs#capi::tests::enter_in_the_inner_window_registers_the_selected_candidate"
        status: pass
      - kind: integration
        ref: "libsekka/src/capi.rs#capi::tests::enter_in_the_inner_commit_display_registers_the_shown_word"
        status: pass
      - kind: integration
        ref: "libsekka/src/capi.rs#capi::tests::enter_with_unconverted_romaji_registers_the_romaji_as_is"
        status: pass
      - kind: e2e
        ref: "e2e/test_word_registration.py::test_未変換のローマ字のままEnterするとローマ字のまま登録される"
        status: pass
      - kind: e2e
        ref: "e2e/test_word_registration.py::test_登録中の候補ウインドウで選んだ候補をEnterでそのまま登録する"
        status: pass
    human_judgment: false
  - id: D5
    description: "登録中は候補の問い合わせ・選択・クリックがいちばん内側の段を見て、クリックした候補はアプリへ出ず単語欄に入る（REG-02/D-116）"
    requirement: "REG-02"
    verification:
      - kind: integration
        ref: "libsekka/src/capi.rs#capi::tests::candidate_getters_follow_the_active_step_during_registration"
        status: pass
      - kind: integration
        ref: "fcitx5-sekka/test/registration_test.cpp#SekkaRegistrationTest.ClickingAnInnerCandidateGoesIntoTheWord"
        status: pass
    human_judgment: false
  - id: D6
    description: "新規 ctest（sekka.h を直接 include）で C ABI と手書きヘッダーのずれをビルドで検出できる"
    verification:
      - kind: integration
        ref: "fcitx5-sekka/test/registration_test.cpp#SekkaRegistrationTest.NewFunctionsAreNullSafe"
        status: pass
      - kind: integration
        ref: "fcitx5-sekka/test/registration_test.cpp#SekkaRegistrationTest.CtrlRSplitsReadingPromptAndWord"
        status: pass
    human_judgment: false
  - id: D7
    description: "client preedit に対応しないアプリでは、読みと単語をまとめてポップアップに出す（D-170、Claude's Discretion の並べ方）"
    verification:
      - kind: e2e
        ref: "e2e/test_word_registration.py::test_入力位置のプリエディットに対応しないアプリでは読みと単語をまとめてポップアップに出す"
        status: pass
    human_judgment: true
    rationale: "隔離DBusのシグナル（UpdateClientSideUI/UpdateFormattedPreedit）は自動テストで固定したが、classicui（fcitx5本体の描画）としての実際の見た目は10-06のUATが受け持つ範囲であり、このプランでは検証していない（10-01のD1と同じ扱い）"

duration: single-session
completed: 2026-09-29
status: complete
---

# Phase 10 Plan 02: 1段の登録の入口と出口 Summary

**候補ウインドウ中の Ctrl-R（D-167）と受け付けない形の拒否（D-169）、取消の正確な巻き戻し（D-174/D-179）、空の Enter の無視（REG-05）、内側の3状態からの Enter 登録（D-172/D-176）、候補問い合わせ・選択・クリックの active() 委譲（REG-02/D-116）を libsekka から C ABI・ctest・隔離 fcitx5 の E2E まで固定した**

## Performance

- **Duration:** single-session
- **Tasks:** 3/3
- **Files modified:** 5（作成1、変更4）

## Accomplishments

- `libsekka/src/context.rs` に `is_registrable_reading`（D-169: 空でなく ASCII を含まない読みだけ受け付ける）と `cancel_registration`（D-174/D-179: いちばん内側の段だけを、学習・確定せずに取り消す）を追加し、`begin_registration` の判定をこの関数へ置き換えた
- `libsekka/src/capi.rs` の `handle_selecting_key` の Ctrl の表に C-r（D-167）を、`handle_registration_key` に Esc/C-g の取消分岐（内側が候補ウインドウ中なら D-09 の表へ委譲してウインドウだけ閉じ、それ以外は `cancel_registration`）を追加した
- 候補の getter 3つ（`get_candidate_count`/`get_candidates`/`get_candidate_index`）と `select_candidate`/`confirm_candidate` をすべて `active()`/`active_mut()` 経由に委譲し、登録中は内側の段の候補が見え、クリック（C++ 側 `SekkaCandidateList::selectAt` 無改修）は単語欄へ入るだけでアプリへ出ないようにした
- 新規 `fcitx5-sekka/test/registration_test.cpp`（`sekka.h` を直接 include）で、登録の C ABI 3つのヌル安全性・Ctrl-R の読み/prompt/単語の分割・登録中クリックの委譲を ctest から固定した
- `e2e/test_word_registration.py` に E2E 8本（取消は Esc/Ctrl-G の2パラメータ）を追加し、隔離 fcitx5 の DBus シグナル（CommitString/ForwardKey/UpdateFormattedPreedit/UpdateClientSideUI）レベルでこれらの決定を固定した
- 3層ゲート（`cargo test` / ctest / `pytest e2e`）が全て緑: `cargo test` lib 376 passed（10-01 終了時 361 → +15）、ctest 73 passed（70 → +3）、pytest 144 passed + 1 xfailed（135 → +9、うち1つはトレーサーの再確認、8本が新規）

## Task Commits

Each task was committed atomically:

1. **Task 1: 候補ウインドウ中の C-r、D-169 の受け付け拒否、取消、空の Enter を context と capi に入れる** - `efd0ac5` (test)
2. **Task 2: 登録中は候補の問い合わせ・選択・クリックが active へ委譲、10-01 の C ABI を ctest から呼ぶ** - `d3a83e3` (feat)
3. **Task 3: 入口・取消・空の Enter・送り仮名・ローマ字のまま・内側の候補ウインドウ・capability 無しを隔離 fcitx5 の E2E 8本で固め、3層ゲートを通す** - `82197c8` (test)

**Plan metadata:** _pending final commit_

## Files Created/Modified

- `libsekka/src/context.rs` - `is_registrable_reading`、`cancel_registration`、context の behavior テスト5本
- `libsekka/src/capi.rs` - `handle_selecting_key` の C-r 分岐、`handle_registration_key` の Esc/C-g 分岐、候補系5関数の `active()`/`active_mut()` 委譲、capi の behavior テスト10本
- `fcitx5-sekka/test/registration_test.cpp` - 新規。`SekkaRegistrationTest` 3本
- `fcitx5-sekka/test/CMakeLists.txt` - `registration_test.cpp` を1行追加
- `e2e/test_word_registration.py` - E2E 8本（取消は2パラメータ）を追加

## Decisions Made

- D-169 に ASCII の残る読み（`Kanj` → 「かんj」）を含めた判断（`is_registrable_reading`）。送りありの慣例キー「かk」と同じ形の見出しをユーザー辞書に作らないため。計画の確認でユーザーが別の扱いを望む場合は `is_registrable_reading` の1か所を変えれば済む
- 登録中のクリックを「決定だけ」にした実装（`sekka_context_confirm_candidate` が `active_mut().finalize_staged()` のあと `absorb_registration_output()` を呼ぶ、D-116/D-173/D-175）。`SekkaState::reset(true)` の D-181 の扱い（明示リセットで内側の候補が単語欄へ入ってから全段が捨てられ、アプリへは何も出ない）は 10-04 で入るまでの暫定の挙動のまま
- 新しいテストの名前: context 5本（`registration_entry_is_refused_for_okuri_numbers_symbols_and_ascii_readings`、`registration_entry_accepts_okuri_nashi_case_based_and_lowercase_input`、`cancel_registration_restores_the_commit_display_exactly`、`cancel_registration_restores_the_selection_window_exactly`、`empty_draft_enter_changes_nothing`）、capi 10本（`ctrl_r_in_selection_mode_enters_registration`、`ctrl_r_on_a_refused_shape_is_consumed_and_changes_nothing`、`ctrl_r_during_romaji_input_still_commits_and_forwards`、`escape_and_ctrl_g_cancel_registration_back_to_the_staged_candidate`、`escape_q_and_ctrl_g_in_the_inner_window_only_close_the_window`、`enter_with_an_empty_word_is_consumed_and_changes_nothing`、`candidate_getters_follow_the_active_step_during_registration`、`enter_in_the_inner_window_registers_the_selected_candidate`、`enter_in_the_inner_commit_display_registers_the_shown_word`、`enter_with_unconverted_romaji_registers_the_romaji_as_is`）、ctest 3本（`NewFunctionsAreNullSafe`、`CtrlRSplitsReadingPromptAndWord`、`ClickingAnInnerCandidateGoesIntoTheWord`）、E2E 8本（取消2パラメータ含む）
- `cargo test` の lib 件数は 376（10-01 終了時 361 → +15）、ctest は 73（70 → +3）、pytest は `144 passed, 1 xfailed`（135+1xfail → 144+1xfail、+9 件のうち8本が今回の新規、1つはトレーサーの再実行）
- E2E のテスト2（`test_候補ウインドウ中から入った登録を取り消すと同じ候補を選んだウインドウへ戻る`）実装中に見つけた実測: Preedit capability があるセッションでは、登録に入る前の通常の選び直し中の候補プレビューは panel の preedit（`UpdateClientSideUI` body[0]）ではなく client preedit（`UpdateFormattedPreedit`）に出る（`sekka.cpp::updatePreedit` の capability 分岐）。登録中の `updateRegistrationPanel` は無条件で両方に preedit を設定するため、この違いは登録に入る前の一時点でだけテストの書き方に影響した（実装自体の変更ではない）

## Deviations from Plan

None - plan executed exactly as written。

## Issues Encountered

E2E テスト2の最初の実装で「C-n を押したあとの panel の preedit が「席」になる」と誤って想定し、実測で空文字列になり失敗した（上記「E2E のテスト2」の decision を参照）。原因は sekka.cpp の capability 分岐（登録前の通常の選び直しは Preedit capability があると client preedit 側にしか preedit が出ない）についての誤解で、`client_preedit` を見るようにテストを直して解決した。実装コードの変更は不要だった。

## User Setup Required

None - no external service configuration required。

## Next Phase Readiness

- このプランの時点で残っている機能の穴（後続プランが担当）:
  - BackSpace・その他のキー・記号・C-m の登録中の扱いと、段数無制限の再帰登録（D-171）のテスト → 10-03
  - フォーカス喪失（D-180）と明示リセット・IM 切替（D-181）の後始末、`sekka_context_finalize_for_reset` と `SekkaState::reset` の付け替え → 10-04
  - 辞書側の E2E（重複なし・SIGTERM/SIGKILL 後の永続化）→ 10-05
  - D-170/D-171 の見た目の実機 UAT（gedit/Alacritty）→ 10-06
- REG-01〜05 は 10-03/10-06 とも宣言を共有しており、この時点ではまだ `Complete` にしていない（#2388 shared-ID gate、`requirements.ready-ids` が `0/5 ready` と判定。10-03 と 10-06 の両方が SUMMARY を持つまで保留される）
- `cargo test` lib: 376 passed（10-01 終了時 361 → 376）
- ctest: 73 passed（70 → 73）
- pytest: 144 passed + 1 xfailed（135+1xfail → 144+1xfail）
- Ready for 10-03

---
*Phase: 10-word-registration*
*Completed: 2026-09-29*

## Self-Check: PASSED

- All created/modified files found on disk (6/6 checked, including this SUMMARY).
- All task commit hashes found in git log (efd0ac5, d3a83e3, 82197c8).
