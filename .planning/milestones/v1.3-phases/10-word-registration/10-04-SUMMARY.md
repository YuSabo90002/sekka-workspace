---
phase: 10-word-registration
plan: 04
subsystem: input-method
tags: [rust, c-abi, fcitx5, word-registration, focus-loss, reset, e2e]

# Dependency graph
requires:
  - phase: 10-01
    provides: "登録モードの入れ子構造（RegistrationSession）、reset()（registration = None 済み）、finalize_staged（confirm → flush_last_commit）、discard_staged"
  - phase: 10-02
    provides: "sekka_context_confirm_candidate の active_mut() 委譲（候補クリック、D-116）"
  - phase: 10-03
    provides: "handle_registration_key の最終形（この段では触っていない。フォーカス喪失・明示リセットは process_key_event の外側、C++ 側の reset 経路）"
provides:
  - "`SekkaContext::finalize_for_reset`（D-15/D-181）: 登録中はいちばん外側の段の読みだけを committed_output に出して全段（入れ子含む）を discard_staged で捨てる。登録中でなければ finalize_staged と同じ"
  - "C ABI `sekka_context_finalize_for_reset`（NULL 安全）。`sekka_context_confirm_candidate` は候補クリック（D-116）の入口のまま残る"
  - "`SekkaState::reset(true)` の付け替え: `sekka_context_confirm_candidate` の代わりに `sekka_context_finalize_for_reset` を呼ぶ。`reset(false)`（フォーカス喪失）は `sekka_context_reset` だけを呼ぶ経路のまま変えていない"
  - "隔離 fcitx5 の E2E 3本（フォーカス喪失・明示リセット・入れ子の明示リセット）で D-180/D-181/REG-10 を DBus レベルまで固定"
affects: ["10-05", "10-06"]

# Actuals (#2632)
actuals:
  tokens: 8260
  tasks: 2
  commits: 2
  plan_head_before: 0a9febf7f50d3e167e08d025ca242f439ca25413

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "finalize_for_reset は begin_registration/finish_registration/cancel_registration と違い『いちばん内側へ再帰』しない — 唯一 self.registration.take() で全段（入れ子ごと）を一括で捨てる（D-181 が『いちばん外側の読みだけ』を要求するため、再帰する意味がない）"
    - "C++ 側の SekkaState::reset(bool commitPending) は『どの C ABI を呼ぶか』だけが分岐点。commitPending=true（明示リセット・IM切替）が sekka_context_finalize_for_reset、false（フォーカス喪失）は sekka_context_reset のみ、という対称性を保ったまま新しい C ABI を差し込んだ"

key-files:
  created: []
  modified:
    - libsekka/src/context.rs
    - libsekka/src/capi.rs
    - fcitx5-sekka/src/sekka.h
    - fcitx5-sekka/src/sekka.cpp
    - fcitx5-sekka/test/registration_test.cpp
    - e2e/test_word_registration.py

key-decisions:
  - "`sekka_context_confirm_candidate`（クリック）と `sekka_context_finalize_for_reset`（リセット）へ入口を分けた理由: 登録中は両者の意味が分かれる（クリックは内側の候補を単語欄へ入れるだけ、リセットはアプリの入力位置に見えているいちばん外側の読みを確定する）。`SekkaState::reset(true)` だけを新しい C ABI へ付け替え、候補クリックの経路（`sekkacandidatelist.cpp`）は無改修のまま"
  - "入れ子の明示リセット（10-RESEARCH.md A3 の確認）: `self.registration.take()` は SekkaContext の `Option<Box<RegistrationSession>>` を丸ごと取り出すため、段数に関係なく `session.reading`（いちばん外側の段自身の reading フィールド）だけが使われ、内側の段を辿る経路が実装として存在しない。context テスト（2段）と E2E（せき→せっかの2段）の両方で、内側の読み『せき』を経由せず『せっか』だけが確定することを固定した"
  - "IM 切替を E2E で起こしていない: `focus_policy_test.cpp`（既存）が『IM 切替 = SwitchInputMethod イベントは commitPendingOnDeactivate=true』を固定しており、そのあとの経路（`reset(true)` → `sekka_context_finalize_for_reset`）は明示リセットの E2E と完全に同じコードパスを通る。ソース（`fcitx5-sekka/src/sekka.cpp::SekkaState::reset`）とテスト（`focus_policy_test.cpp`）の両方を読むだけで確認済みで、E2E で IM 切替を再現する手順（10-RESEARCH.md Open Question 3）は未調査のまま明示リセットで代表させた"
  - "[実測・Rule 1] 登録の内側の段でいったん候補を Ctrl-J で確定表示させたあと続けて文字を打つと、D-12 の単一 flush 点（`process_key`）が発火し、その候補が通常の D-34 学習経路（`flush_last_commit` → `record_selection`）でユーザー辞書に書き込まれる。これは Phase 10 が最初から持っていた『内側は ordinary SekkaContext そのもの』という設計（10-01）の帰結で、`finalize_for_reset` とは無関係・変更対象でもない。behavior テスト `finalize_for_reset_commits_only_the_outermost_reading` の期待値を『lookup(\"せき\") は空』から『lookup(\"せき\") には通常学習の1件（石, 頻度1）が入っている』へ実測どおりに直し、`finalize_for_reset` 自身が保証すべき性質（lookup(\"せっか\") は空 = 登録される語自体は絶対に書き込まれない）を明確に分けて固定した"
  - "[実測・Rule 1] 隔離 E2E で `FocusOut` を初めて送ったところ、`Sekka` 自身の `reset(false)` より前に fcitx5 コア自身（`instance.cpp` の `InputContextFocusOut`・`EventWatcherPhase::ReservedFirst` ハンドラ）が `ic->inputPanel().clientPreedit()`（D-170 の登録中は『せっか』）をサーバー側で `commitString` してしまうことが判明した。このコア側の既定動作は `CapabilityFlag::ClientUnfocusCommit` が立っていないクライアントに対してだけ発動する（実 Wayland 環境では `waylandimserver.cpp`/`waylandimserverv2.cpp` がこのビットを必須 capability として常に立てるため発動しない）。`dbus_helpers.py` の `CAPS_FOR_E2E` は変えず（プランの禁止事項）、`test_登録中のフォーカス喪失は何も確定せず登録もしない` の冒頭だけで `SetCapability` を呼び直して `_CAP_CLIENT_UNFOCUS_COMMIT`（1<<5）を追加で立て、実 Wayland 環境を正しく再現した。Sekka 側のコード変更は不要（fcitx5 コア側の挙動であり、`SekkaState::reset` の範囲外）"

requirements-completed: [REG-10]

coverage:
  - id: D1
    description: "登録中のフォーカス喪失（DBus FocusOut → SekkaState::reset(false)）では、読み・組み立て途中の単語・C-r 前の候補のどれもアプリへ確定せず、何も登録しない。フォーカスが戻ったあと、ふつうの変換も登録もそのまま使える（D-180 / REG-10）"
    requirement: "REG-10"
    verification:
      - kind: unit
        ref: "libsekka/src/capi.rs#capi::tests::reset_during_registration_commits_nothing"
        status: pass
      - kind: e2e
        ref: "e2e/test_word_registration.py::test_登録中のフォーカス喪失は何も確定せず登録もしない"
        status: pass
    human_judgment: false
  - id: D2
    description: "登録中の明示リセット（DBus Reset → SekkaState::reset(true) → sekka_context_finalize_for_reset）は、アプリの入力位置に見えている、いちばん外側の段の読みだけを確定し、組み立て途中の単語も C-r 前の候補も確定・登録しない（D-181 / REG-10）"
    requirement: "REG-10"
    verification:
      - kind: unit
        ref: "libsekka/src/context.rs#context::tests::finalize_for_reset_commits_only_the_outermost_reading"
        status: pass
      - kind: integration
        ref: "libsekka/src/capi.rs#capi::tests::finalize_for_reset_commits_the_reading_and_ends_registration"
        status: pass
      - kind: integration
        ref: "fcitx5-sekka/test/registration_test.cpp#SekkaRegistrationTest.FinalizeForResetCommitsTheOutermostReading"
        status: pass
      - kind: e2e
        ref: "e2e/test_word_registration.py::test_登録中の明示リセットは入力位置の読みだけを確定する"
        status: pass
    human_judgment: false
  - id: D3
    description: "入れ子の登録中の明示リセットでも、確定するのはいちばん外側の段の読みだけで、内側の段（せき）は辿らない（D-181 / 10-RESEARCH.md Assumptions Log A3）"
    requirement: "REG-10"
    verification:
      - kind: unit
        ref: "libsekka/src/context.rs#context::tests::finalize_for_reset_with_nested_registration_commits_the_outermost_reading"
        status: pass
      - kind: e2e
        ref: "e2e/test_word_registration.py::test_再帰登録中の明示リセットもいちばん外側の読みだけを確定する"
        status: pass
    human_judgment: false
  - id: D4
    description: "登録中でないときの finalize_for_reset は finalize_staged と同じ（D-15 不変）。reset() は入れ子の登録を丸ごと捨て、内側の段が持っていた辞書の Arc も手放す（Arc::strong_count が元に戻り、同じパスのユーザー辞書を開き直せる、REG-10の状態整合性）"
    requirement: "REG-10"
    verification:
      - kind: unit
        ref: "libsekka/src/context.rs#context::tests::finalize_for_reset_outside_registration_matches_finalize_staged"
        status: pass
      - kind: unit
        ref: "libsekka/src/context.rs#context::tests::reset_clears_nested_registration_and_releases_dictionary_handles"
        status: pass
      - kind: integration
        ref: "libsekka/src/capi.rs#capi::tests::set_dictionaries_during_registration_drops_the_inner_steps"
        status: pass
    human_judgment: false

duration: single-session
completed: 2026-09-29
status: complete
---

# Phase 10 Plan 04: フォーカス喪失・明示リセットの後始末 Summary

**新しい C ABI `sekka_context_finalize_for_reset`（D-181）で `SekkaState::reset(true)` を付け替え、登録中のフォーカス喪失（D-180）は全段を捨てて何も出さず、明示リセット（入れ子を含む）はいちばん外側の段の読みだけを確定することを libsekka・ctest・隔離 fcitx5 の E2E 3本まで固定した**

## Performance

- **Duration:** single-session
- **Started:** 2026-09-29
- **Completed:** 2026-09-29
- **Tasks:** 2/2
- **Files modified:** 6

## Accomplishments

- `libsekka/src/context.rs` に `pub fn finalize_for_reset(&mut self)` を追加。登録中は `self.registration.take()` で全段（入れ子ごと）を一括で取り出し、`discard_staged()` で C-r 前の候補を捨て、`committed_output` にいちばん外側の段の読み（`session.reading`）だけを出す。登録中でなければ `finalize_staged()` と同じ。`finalize_staged` のドキュメントコメントを、D-181 以降の役割分担（リセットの経路は `finalize_for_reset` へ移り、`finalize_staged` は登録中の active step の確定と候補クリックの経路として残る）に書き換えた
- `libsekka/src/capi.rs` に C ABI `sekka_context_finalize_for_reset`（NULL 安全）を追加。`sekka_context_confirm_candidate` は候補クリック（D-116）の入口のまま変えていない
- `fcitx5-sekka/src/sekka.h`/`sekka.cpp`: `sekka_context_finalize_for_reset` の手書き宣言を追加し、`SekkaState::reset(bool commitPending)` の `commitPending` 分岐を `sekka_context_confirm_candidate` から `sekka_context_finalize_for_reset` へ付け替えた。フォーカス喪失（`commitPending=false`）の `sekka_context_reset` だけを呼ぶ経路は無改修
- `fcitx5-sekka/test/registration_test.cpp` に `FinalizeForResetCommitsTheOutermostReading`/`FinalizeForResetIsNullSafe` の2本を追加
- `e2e/test_word_registration.py` に、登録中のフォーカス喪失（D-180）・明示リセット（D-181）・入れ子の明示リセット（10-RESEARCH.md A3）の E2E 3本を追加
- behavior テスト7本（context 4本・capi 3本）を追加し、既存の確定・リセット・候補クリックのテストはすべて無改変で緑のまま
- 3層ゲートが緑: `cargo test` lib 395 passed（10-03終了時388 → +7）、ctest 75 passed（73 → +2）、pytest 153 passed + 1 xfailed（150+1xfail → 153+1xfail、+3 が新規）

## Task Commits

Each task was committed atomically:

1. **Task 1: 明示リセット・IM 切替の入口 `finalize_for_reset`（D-181）と C ABI を足し、フォーカス喪失の `reset` が全段と辞書の Arc を手放すこと（D-180 / REG-10）を固める** - `783c1df` (test)
2. **Task 2: `SekkaState::reset(true)` を `sekka_context_finalize_for_reset` に付け替え、ctest と隔離 fcitx5 の E2E（FocusOut / Reset / 入れ子の Reset）で D-180 / D-181 を固め、3層ゲートを通す** - `d4ad206` (test)

**Plan metadata:** _pending final commit_

## Files Created/Modified

- `libsekka/src/context.rs` - `finalize_for_reset`、`finalize_staged` のドキュメントコメント更新、behaviorテスト4本
- `libsekka/src/capi.rs` - C ABI `sekka_context_finalize_for_reset`、behaviorテスト3本
- `fcitx5-sekka/src/sekka.h` - `sekka_context_finalize_for_reset` の宣言
- `fcitx5-sekka/src/sekka.cpp` - `SekkaState::reset` の付け替えとコメント追加
- `fcitx5-sekka/test/registration_test.cpp` - ctest 2本
- `e2e/test_word_registration.py` - E2E 3本、`_メソッドを呼ぶ` ヘルパー、`_CAP_CLIENT_UNFOCUS_COMMIT` 定数

## Decisions Made

- `sekka_context_confirm_candidate`（クリック）と `sekka_context_finalize_for_reset`（リセット）へ入口を分けた理由と `SekkaState::reset` の付け替え（上記 key-decisions 参照）
- 入れ子の明示リセットの結果（10-RESEARCH.md A3 の確認）: 実装として内側の段を辿る経路が存在しないため、段数に関係なくいちばん外側の読みだけが確定する
- IM 切替を E2E で起こしていないこと: 既存の `focus_policy_test.cpp` と明示リセットの E2E で代表させた（詳細は key-decisions）
- [Rule 1] behavior テストの期待値を実測に合わせて訂正した2件（内側の段の通常学習、`ClientUnfocusCommit` capability）。詳細は key-decisions とこの下の「Deviations from Plan」を参照

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] `finalize_for_reset_commits_only_the_outermost_reading` の期待値を実測に合わせて訂正**
- **Found during:** Task 1（behavior テストの実装）
- **Issue:** プラン本文は「`Seki` + Ctrl-J → absorb → `K a` → absorb」のあと `lookup("せき")` が空であることを期待していたが、実際には「`K」を打った瞬間に D-12 の単一 flush 点（`process_key`）が発火し、Ctrl-J で確定表示していた候補「石」が通常の D-34 学習経路（`flush_last_commit` → `record_selection`）でユーザー辞書へ書き込まれる。これは Phase 10 が 10-01 から持つ「内側は ordinary SekkaContext そのもの」という設計の必然的な帰結で、`finalize_for_reset` の変更やバグではない
- **Fix:** テストの期待値を実測（`lookup("せき")` に `[石, 頻度1]` が入っている）どおりに直し、`finalize_for_reset` 自身が保証すべき性質（`lookup("せっか")` は空 = 登録される語自体は絶対に書き込まれない、`finish_registration` が呼ばれていない証拠）をコメントで明確に分けて固定した
- **Files modified:** `libsekka/src/context.rs`
- **Verification:** `cargo test finalize_for_reset_commits_only_the_outermost_reading` が緑（スクラッチプローブで実測を確認してからテストを書いた）
- **Committed in:** `783c1df`

**2. [Rule 1 - Bug] E2E の `FocusOut` テストに `ClientUnfocusCommit` capability を追加**
- **Found during:** Task 2（E2E の実装、`test_登録中のフォーカス喪失は何も確定せず登録もしない` の最初の実行）
- **Issue:** `FocusOut` を送ると、`Sekka` 自身の `reset(false)` が呼ばれるより前に fcitx5 コア自身（`instance.cpp` の `InputContextFocusOut`・`EventWatcherPhase::ReservedFirst` ハンドラ）が `ic->inputPanel().clientPreedit()`（D-170 の登録中は「せっか」）をサーバー側で `commitString` してしまい、`_コミット列` に `("せっか",)` が現れて失敗した。このコア側の既定動作は `CapabilityFlag::ClientUnfocusCommit` が立っていないクライアントに対してだけ発動する仕様で、実 Wayland 環境（`waylandimserver.cpp`/`waylandimserverv2.cpp`）はこのビットを必須 capability として常に立てるため、実環境では発動しない
- **Fix:** `dbus_helpers.py` の `CAPS_FOR_E2E`（プランで変更禁止）は変えず、`test_word_registration.py` にローカル定数 `_CAP_CLIENT_UNFOCUS_COMMIT = 1 << 5` を追加し、該当テストの冒頭だけで `SetCapability` を呼び直して実 Wayland 環境の capability 集合を正しく再現した。Sekka 側のコード変更は不要（fcitx5 コア側の挙動であり `SekkaState::reset` の範囲外）
- **Files modified:** `e2e/test_word_registration.py`
- **Verification:** `pytest e2e/test_word_registration.py -k フォーカス喪失` が緑。既存の E2E ヘルパー（`e2e/conftest.py`/`e2e/dbus_helpers.py`）は無改変
- **Committed in:** `d4ad206`

---

**Total deviations:** 2 auto-fixed（テスト期待値の実測訂正1件、E2E capability 追加1件）
**Impact on plan:** どちらもテスト側の調整で、`finalize_for_reset`/`SekkaState::reset` の実装自体には影響しない。2件目は実 Wayland 環境の挙動をより正確に再現する意味でむしろ E2E の忠実度を上げた。スコープ外への波及なし

## Issues Encountered

None。すべての behavior テストは、実測にもとづく2件の期待値調整（上記 Deviations 参照）ののち緑になった。

## User Setup Required

None - no external service configuration required。

## Next Phase Readiness

- 登録中のフォーカス喪失（D-180）と明示リセット（D-181、入れ子含む）の後始末が本プランで固定された。残る後続プランの範囲:
  - 辞書側の E2E（重複なし・SIGTERM/SIGKILL 後の永続化）→ 10-05
  - D-170/D-171 の見た目の実機 UAT（gedit/Alacritty）→ 10-06
- REG-10 は他プランと宣言を共有していないため、このプランの完了で `Complete` に反映される
- `cargo test` lib: 395 passed（10-03終了時388 → 395）
- ctest: 75 passed（73 → 75）
- pytest: 153 passed + 1 xfailed（150+1xfail → 153+1xfail）
- Ready for 10-05

---
*Phase: 10-word-registration*
*Completed: 2026-09-29*

## Self-Check: PASSED

- All modified files found on disk (6/6 checked): `libsekka/src/context.rs`, `libsekka/src/capi.rs`, `fcitx5-sekka/src/sekka.h`, `fcitx5-sekka/src/sekka.cpp`, `fcitx5-sekka/test/registration_test.cpp`, `e2e/test_word_registration.py`.
- All task commit hashes found in git log (783c1df, d4ad206).
- Re-ran all `<acceptance_criteria>` / `<verify>` blocks from PLAN.md: Task 1 verify PASS, Task 2 verify PASS (both automated blocks, including the structural grep checks on `sekka.cpp`/`sekka.h`/`sekkacandidatelist.cpp` and the `git diff --quiet` prohibition checks).
- Plan-level `<verification>` (FocusOut discards everything / explicit reset commits only the outermost reading, nested included / non-registering reset and candidate-click path unchanged / reset() releases dictionary Arcs / 3-layer gate) re-confirmed: cargo test lib 395 passed, ctest 75 passed, pytest 153 passed + 1 xfailed.
