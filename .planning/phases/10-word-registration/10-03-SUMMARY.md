---
phase: 10-word-registration
plan: 03
subsystem: input-method
tags: [rust, c-abi, fcitx5, word-registration, recursion, e2e]

# Dependency graph
requires:
  - phase: 10-01
    provides: "登録モードの入れ子構造（RegistrationSession）、begin_registration/finish_registration/cancel_registration/absorb_registration_output/active/active_mut"
  - phase: 10-02
    provides: "候補ウインドウ中の C-r（D-167）・受け付け拒否（D-169）・取消の正確な巻き戻し（D-174/D-179）・空の Enter の無視（REG-05）・内側の3状態からの Enter 登録（D-172/D-176）・候補系5関数の active() 委譲（REG-02/D-116）"
provides:
  - "登録中のキーの表（D-178）の残り: BackSpace（D-175、内側→単語欄→何もしない）、アプリへ送るはずのキー（D-177、`would_forward_outside_registration`）、記号・スペース（D-177/D-158、内側が空でも単語欄へ）、C-m（D-173、特別扱いを入れない）"
  - "段数に制限の無い再帰登録（D-171）を単体・E2Eで固定 — 10-01の入れ子構造がそのまま満たすことを確認、実装の変更は不要だった"
  - "`context.rs` の `pop_registration_draft`/`push_registration_draft`（単語欄の編集はいちばん内側の段へ再帰）"
  - "`capi.rs` の `is_selecting_table_key`（D-09表の写し、ずれ検出テスト付き）と `would_forward_outside_registration`（D-177の判定）、`handle_registration_key` の最終形"
affects: ["10-04", "10-05", "10-06"]

# Actuals (#2632)
actuals:
  tokens: 13860
  tasks: 3
  commits: 3
  plan_head_before: 5db1269e17a795dbb865f593db9aee1317bb9f26

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "context.rs の pop_registration_draft/push_registration_draft は begin_registration/cancel_registration/finish_registration と同じ『いちばん内側の段だけを操作し、外側は触らない』形（session.inner.is_registering() なら再帰委譲、そうでなければこの段で完結）を踏襲する"
    - "capi.rs の would_forward_outside_registration は『dispatch_input の最後の Anything else 分岐に到達して確定＋転送されるはずか』を SekkaContext に触れない純粋な述語として表し、handle_registration_key はこれで止めるかどうかだけを判断する（副作用は route_key 経由でのみ起こる）"
    - "handle_registration_key は Enter → Esc/C-g → BackSpace → 転送するはずのキー → 内側へ（印字キーは単語欄へ）の5分岐すべてが、末尾で ctx.absorb_registration_output() を呼んでから return する形に統一した（呼び出し側の sekka_context_process_key_event は二重呼び出しを避けるため、この呼び出しを削除した）"

key-files:
  created: []
  modified:
    - libsekka/src/context.rs
    - libsekka/src/capi.rs
    - e2e/test_word_registration.py

key-decisions:
  - "`handle_registration_key` の判定順は D-178 の表そのまま: Enter/KP_Enter → Esc/C-g（内側が候補ウインドウ中なら route_key へ委譲してウインドウだけ閉じる）→ BackSpace（route_key が 0 なら pop_registration_draft）→ would_forward_outside_registration が true なら何もしない → それ以外は route_key（結果が 0 で印字キーなら push_registration_draft）。3〜5 で route_key に渡した転送フラグは debug_assert! で false のままであることを確認してから捨てる"
  - "would_forward_outside_registration は『Alt/Super は常に転送扱い』→『Selecting かつ is_selecting_table_key なら転送しない』→『Ctrl は C-r かつ staged 中のときだけ転送しない』→『無修飾は BackSpace か is_printable_ascii なら転送しない』の順で判定する。is_selecting_table_key は handle_selecting_key の D-09表（D-161のBackSpace・D-167のC-r込み）の写しで、全キー×全修飾の一致テスト（selecting_table_predicate_agrees_with_handle_selecting_key）でずれを検出する"
  - "段数に制限の無い再帰登録（D-171）は 10-01 の RegistrationSession の入れ子構造がそのまま満たしており、本プランでの実装変更は不要だった。テストで4段の入れ子（けんこう→とうき→はかい→とうこつ）と CONTEXT の例（石→石火）を固定した"
  - "テスト実装中に実測: `Seki`（CaseBased、先頭大文字）に辞書見出し「せき」→「石」が有るとき、トリガー1回目の第1候補は辞書候補「石」になる（`candidate.rs::group_rank` が大文字入力ではKanji群をひらがな群より先に並べるため）。10-02 の同種テストでも同じ実測がすでに使われており、本プランのnested系テスト（context/capi/E2E）もこの実測を前提に組んだ"
  - "handle_registration_key 内で absorb_registration_output() を各分岐末に呼ぶよう統一したため、呼び出し元 sekka_context_process_key_event 側の重複呼び出しは削除した（二重呼び出し自体は冪等で害は無いが、責務を1か所に揃えた）"

requirements-completed: [REG-04, REG-05]  # REG-02/REG-03 は 10-06 とも宣言を共有しており（requirements.ready-ids: blocked）、10-06 が SUMMARY を持つまで Complete にしない（#2388 shared-ID gate）。REG-04/REG-05 はどのプランも宣言を共有していないため ready と判定され、gsd_run query requirements.mark-complete REG-04 REG-05 で反映済み

coverage:
  - id: D1
    description: "登録中の BackSpace は内側の段（元のローマ字に戻す／ローマ字バッファを1文字削る）→ 単語欄の末尾 → 何もしない、の順に効き、読み・登録モード・アプリを一切変えない（D-175）"
    requirement: "REG-02"
    verification:
      - kind: unit
        ref: "libsekka/src/capi.rs#capi::tests::backspace_in_registration_edits_the_inner_step_then_the_word"
        status: pass
      - kind: e2e
        ref: "e2e/test_word_registration.py::test_登録中のBackSpaceは内側が空なら単語欄の末尾を消す"
        status: pass
    human_judgment: false
  - id: D2
    description: "登録の外ならアプリへ送るはずのキー（Tab・矢印・Home・End・Delete・Fキー・D-09に無いCtrl+英字・Alt/Super付き全キー）は登録中は消費して何もせず、内側の確定も起こさない。記号・スペースは内側が空でも単語欄の末尾へ連結される（D-177/D-158）"
    requirement: "REG-02"
    verification:
      - kind: unit
        ref: "libsekka/src/capi.rs#capi::tests::keys_forwarded_outside_registration_do_nothing_during_registration"
        status: pass
      - kind: unit
        ref: "libsekka/src/capi.rs#capi::tests::printable_symbols_during_registration_go_into_the_word"
        status: pass
      - kind: unit
        ref: "libsekka/src/capi.rs#capi::tests::selecting_table_predicate_agrees_with_handle_selecting_key"
        status: pass
      - kind: e2e
        ref: "e2e/test_word_registration.py::test_登録中にアプリへ送られるはずのキーは何もしない"
        status: pass
      - kind: e2e
        ref: "e2e/test_word_registration.py::test_登録中の記号キーは内側が空でも単語欄の末尾に足す"
        status: pass
    human_judgment: false
  - id: D3
    description: "登録中の候補ウインドウの Ctrl-M は D-09 どおり決定だけで、登録専用の特別扱いは入れない（D-173）"
    requirement: "REG-03"
    verification:
      - kind: unit
        ref: "libsekka/src/capi.rs#capi::tests::ctrl_m_in_the_inner_window_only_confirms"
        status: pass
      - kind: e2e
        ref: "e2e/test_word_registration.py::test_登録中の候補ウインドウのCtrlMは決定だけで登録しない"
        status: pass
    human_judgment: false
  - id: D4
    description: "段数に制限の無い再帰登録（D-171）: 内側の段の Enter は外側の単語欄の末尾へ足すだけでアプリへ出ず、いちばん外側の Enter だけがアプリへ確定する。内側の段の Esc は一つ外側の段の C-r 直前の状態へ戻る（D-179）。ポップアップの表示（読みの連なり・単語）はCONTEXTの例と一致する"
    requirement: "REG-04"
    verification:
      - kind: unit
        ref: "libsekka/src/context.rs#context::tests::nested_registration_registers_the_inner_word_into_the_outer_word"
        status: pass
      - kind: unit
        ref: "libsekka/src/context.rs#context::tests::nested_cancel_returns_to_the_outer_step_before_ctrl_r"
        status: pass
      - kind: unit
        ref: "libsekka/src/context.rs#context::tests::registration_prompt_lists_the_inner_readings_from_outer_to_inner"
        status: pass
      - kind: unit
        ref: "libsekka/src/context.rs#context::tests::nested_enter_with_an_empty_inner_word_changes_nothing"
        status: pass
      - kind: integration
        ref: "libsekka/src/capi.rs#capi::tests::nested_registration_through_the_c_abi_commits_only_the_outermost_word"
        status: pass
      - kind: integration
        ref: "libsekka/src/capi.rs#capi::tests::nested_escape_returns_to_the_outer_step_before_ctrl_r"
        status: pass
      - kind: integration
        ref: "libsekka/src/capi.rs#capi::tests::ctrl_r_inside_registration_on_a_refused_shape_changes_nothing"
        status: pass
      - kind: e2e
        ref: "e2e/test_word_registration.py::test_再帰登録で石を登録してから石火を登録する"
        status: pass
      - kind: e2e
        ref: "e2e/test_word_registration.py::test_再帰登録の内側の取消は外側のCtrlR直前の状態へ戻る"
        status: pass
    human_judgment: false

duration: single-session
completed: 2026-09-29
status: complete
---

# Phase 10 Plan 03: 登録中のキーの表の残りと段数無制限の再帰登録 Summary

**BackSpace（D-175）・アプリへ送るはずのキー（D-177）・記号（D-177/D-158）・C-m（D-173）を `handle_registration_key` の最終形に組み込み、段数に制限の無い再帰登録（D-171）を単体・E2Eで固定した — 再帰の構造自体は10-01の入れ子で既に満たされており、本プランは主に確認とテスト固定の作業になった**

## Performance

- **Duration:** single-session
- **Tasks:** 3/3
- **Files modified:** 3

## Accomplishments

- `libsekka/src/context.rs` に `pop_registration_draft`（D-175: 内側が空のBackSpaceで単語欄の末尾を消す）と `push_registration_draft`（D-177: 内側が空でも印字キーを単語欄の末尾へ足す）を追加した。どちらも `active`/`active_mut` と同じ「いちばん内側の段へ再帰」の形
- `libsekka/src/capi.rs` に `is_selecting_table_key`（D-09表の純粋な写し、`handle_selecting_key` とのずれを全キー×全修飾の網羅テストで検出）と `would_forward_outside_registration`（登録の外なら確定＋転送されるはずのキーかどうかの判定、D-177）を追加した
- `handle_registration_key` を Enter → Esc/C-g → BackSpace → 転送するはずのキー → 内側へ（印字キーの取りこぼしは単語欄へ）の5分岐の最終形に書き換え、各分岐末で `absorb_registration_output()` を呼んでから return する形に統一した（呼び出し元の二重呼び出しは削除）
- 段数に制限の無い再帰登録（D-171）を、CONTEXT.md の例（`Sekka C-j C-r Seki C-j C-r Ishi C-j Enter Ka C-j Enter` で せき→石、せっか→石火）・4段の入れ子表示・取消の巻き戻し・空のEnterの4本の context テストと、C ABI経由の3本の capi テストで固定した。10-01 の `RegistrationSession.inner` の入れ子構造がそのまま満たしており、実装の変更は不要だった
- 隔離 fcitx5 の E2E を6本追加し、3層ゲート（`cargo test` / ctest / `pytest e2e`）を通した: `cargo test` lib 388 passed（10-02終了時376 → タスク1で384 → タスク2で388）、ctest 73 passed（C++側の変更なし、10-02から不変）、pytest 150 passed + 1 xfailed（10-02終了時144+1xfail → 150+1xfail）

## Task Commits

Each task was committed atomically:

1. **Task 1: 登録中の BackSpace（D-175）、アプリへ送るはずのキー（D-177）、記号とスペース（D-177/D-158）、C-m（D-173）を `handle_registration_key` に入れる** - `3269b27` (test)
2. **Task 2: 段数に制限の無い再帰登録（D-171）を、CONTEXT の例（石 → 石火）・再帰の取消・表示の連なりで context と capi に固める** - `38a5719` (test)
3. **Task 3: 再帰・再帰の取消・BackSpace・転送するはずのキー・記号・C-m を隔離 fcitx5 の E2E 6本で固め、3層ゲートを通す** - `8f9476b` (test)

**Plan metadata:** _pending final commit_

_Note: Task 1 のコミットに、Task 2 の behavior にある capi 側テスト3本（`nested_registration_through_the_c_abi_commits_only_the_outermost_word`／`nested_escape_returns_to_the_outer_step_before_ctrl_r`／`ctrl_r_inside_registration_on_a_refused_shape_changes_nothing`）も一緒に入っている。`is_selecting_table_key`/`would_forward_outside_registration` を実装した直後にcapi.rsの再帰テストも書ける状態だったため、8本まとめてTask1のコミットへ入れた（Task 2 のコミットは context.rs の4本のみ）。挙動・テスト内容はどちらも計画どおりで、両方のverifyスクリプトが緑であることを個別に確認済み。_

## Files Created/Modified

- `libsekka/src/context.rs` - `pop_registration_draft`/`push_registration_draft`、再帰のbehaviorテスト4本
- `libsekka/src/capi.rs` - `is_selecting_table_key`/`would_forward_outside_registration`、`handle_registration_key`の最終形、behaviorテスト8本
- `e2e/test_word_registration.py` - E2E6本（再帰・再帰の取消・BackSpace・転送するはずのキー・記号・C-m）

## Decisions Made

- `handle_registration_key`の分岐順（Enter→Esc/C-g→BackSpace→転送するはずのキー→内側へ）はD-178の表そのまま。`would_forward_outside_registration`の判定順（Alt/Super→Selecting中のD-09表→Ctrl→無修飾のBackSpace/印字ASCII）も同様にD-177の文言に沿った
- 段数無制限の再帰（D-171）は10-01の構造で既に満たされていたため、本プランでの実装変更は無し。テストのみ追加
- テスト実装中の実測: CaseBased入力（先頭大文字）は`group_rank`によりKanji群がひらがな群より先に並ぶため、`Seki`+トリガーの表示は辞書候補「石」になる（10-02の同種テストと同じ実測）。context/capi/E2Eのnested系テストは全てこの実測を前提にした
- `absorb_registration_output()`の呼び出しを`handle_registration_key`の各分岐末へ集約し、呼び出し元の重複呼び出しを削除した（責務の一本化。挙動は変わらない、二重呼び出しは元々冪等だった）

## Deviations from Plan

None - plan executed exactly as written。

## Issues Encountered

None。すべてのbehaviorテストが最初の実装で緑になった（`Seki`+トリガーの表示が「石」になる点はCaseBasedの`group_rank`からの実測で、事前のトレースで確認してからテストを書いたため手戻りは無かった）。

## User Setup Required

None - no external service configuration required。

## Next Phase Readiness

- 登録中のキーの表（D-178）は本プランで全部そろった。残る後続プランの範囲:
  - フォーカス喪失（D-180）と明示リセット・IM切替（D-181）の後始末、`sekka_context_finalize_for_reset`と`SekkaState::reset`の付け替え → 10-04
  - 辞書側のE2E（重複なし・SIGTERM/SIGKILL後の永続化）→ 10-05
  - D-170/D-171の見た目の実機UAT（gedit/Alacritty）→ 10-06
- REG-04/REG-05は`Complete`に反映済み。REG-02/REG-03は10-06とも宣言を共有しており、10-06がSUMMARYを持つまでこの時点ではまだ`Complete`にしていない（#2388 shared-ID gate）
- `cargo test` lib: 388 passed（10-02終了時376 → 388）
- ctest: 73 passed（10-02から不変、C++側の変更なし）
- pytest: 150 passed + 1 xfailed（10-02終了時144+1xfail → 150+1xfail）
- Ready for 10-04

---
*Phase: 10-word-registration*
*Completed: 2026-09-29*

## Self-Check: PASSED

- All modified files found on disk (4/4 checked, including this SUMMARY).
- All task commit hashes found in git log (3269b27, 38a5719, 8f9476b).
- Re-ran all `<acceptance_criteria>` / `<verify>` blocks from PLAN.md: Task 1 verify PASS, Task 2 verify PASS, Task 3 verify PASS (structural + gate).
- Plan-level `<verification>` (BackSpace order, transfer-key/symbol/C-m, recursive Enter/Esc, 3-layer gate) re-confirmed: cargo test lib 388 passed, ctest 73 passed, pytest 150 passed + 1 xfailed.
