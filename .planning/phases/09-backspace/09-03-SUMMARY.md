---
phase: 09-backspace
plan: 03
subsystem: input-method
tags: [rust, libsekka, fcitx5, capi, dbus-e2e, tdd]

# Dependency graph
requires:
  - phase: 09-02
    provides: D-163の`proceed`判定（09-03のprecondition）とD-158印字キー連結の実装
provides:
  - "D-160: 確定表示中のBackSpaceが、変換前の元のローマ字に戻って末尾1文字を削る。確定しない・転送しない・学習しない（D-13を置き換え）"
  - "D-161: 候補ウインドウ表示中のBackSpaceもウインドウを閉じて同じ規則に揃える。選び直しの取り消し（Esc/q/Ctrl-G）は変えない（D-09の表にBackSpaceを追加）"
  - "隔離DBus E2E 4本（e2e/test_backspace_after_conversion.py）"
affects: [09-04]

# Actuals (#2632)
actuals:
  tokens: 10734
  tasks: 2
  commits: 2
plan_head_before: 3645ac78a4a1884536bcc7e2e21c5253424c3af1

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "backspace()がBackSpaceの規則を1か所で持つ（選び直し中なら閉じる→last_commitがあればraw_romajiをバッファへ戻して1文字削る→なければバッファ編集→どちらでもなければfalse）。D-12のflush_last_commitは呼ばない"
    - "dispatch_inputがBackSpaceの判定をD-12の単一flush点より前に置く（RESEARCH Pattern 2）"
    - "handle_selecting_keyのD-09の表にBackSpace専用分岐を足し、confirm()経由の「その他のキー」フォールバックを通らない専用の窓口にする"

key-files:
  created:
    - e2e/test_backspace_after_conversion.py
    - .planning/phases/09-backspace/red-evidence/09-03-task1-cargo-red.txt
  modified:
    - libsekka/src/context.rs
    - libsekka/src/capi.rs

key-decisions:
  - "BackSpaceの規則をbackspace()自体に集めた（RESEARCH Pattern 2/3が挙げた「別メソッド+共通ヘルパー」案は採らなかった）。理由: 変換後のBackSpaceは状態（確定表示中/選び直し中）によらず1通りになる（D-161）ことを1関数の分岐で表せ、D-13が持っていた「flushしてから転送する」という意味をcontextの公開API（backspace）に残さずに済むため"
  - "赤の証拠は、Task1のテストと実装を1コミットにまとめる計画上の制約に合わせ、実装コード（LastCommit.raw_romaji・backspace()・convert_and_stage・confirm・dispatch_input・handle_selecting_key）だけを一時的に変更前の形へ戻し、新しいテストと共存させた状態でcargo testを走らせて取得した。取得後に実装を復元し、テスト+実装の1コミットにした"
  - "commit_then_reselectのテストは大文字始まりの`Kanji`（小文字の`kanji`ではない）を使う。大文字始まりはKanji-first変換モード（D-07）になるため、Kanji群が全体の先頭になり、学習によるKanji群内での並べ替え（backspace_to_the_raw_romaji_records_no_learningの対照側）が全体の第1候補の変化として観測できる"

requirements-completed: [COMMIT-03]

coverage:
  - id: D1
    description: "D-160: 確定表示中のBackSpaceが元のローマ字に戻って1文字削り、確定・転送・学習をしない。選び直しで確定表示にした語（confirm経由）・取り消しで戻った語（cancel経由）も同じ元のローマ字に戻る。ローマ字を削り切ったあとのBackSpaceは未消費でアプリへ届く"
    requirement: "COMMIT-03"
    verification:
      - kind: unit
        ref: "libsekka/src/context.rs#context::tests (backspace_in_the_commit_display_state_reverts_to_the_raw_romaji_without_committing, backspace_returns_true_in_the_commit_display_state_even_with_an_empty_buffer, backspace_after_confirming_a_reselected_word_reverts_to_the_same_raw_romaji, backspace_after_cancelling_reselection_reverts_to_the_raw_romaji, repeated_backspace_after_conversion_empties_the_buffer_and_then_returns_false, backspace_to_the_raw_romaji_records_no_learning)"
        status: pass
      - kind: unit
        ref: "libsekka/src/capi.rs#capi::tests (backspace_in_the_commit_display_state_reverts_to_the_romaji_and_does_not_forward, backspace_then_retyping_after_conversion_converts_the_corrected_romaji)"
        status: pass
      - kind: e2e
        ref: "e2e/test_backspace_after_conversion.py (test_確定表示状態のBackSpaceはローマ字に戻って1文字削り何も送らない, test_選び直しで確定表示にした語のBackSpaceも元のローマ字に戻る, test_変換後のBackSpaceを押し続けるとローマ字を削り切ったあとはアプリへ届く)"
        status: pass
    human_judgment: false
  - id: D2
    description: "D-161: 候補ウインドウ表示中のBackSpaceがウインドウを閉じて同じくローマ字に戻り、確定・転送しない。選び直しの取り消し（Esc/q/Ctrl-G）の意味は変えない"
    requirement: "COMMIT-03"
    verification:
      - kind: unit
        ref: "libsekka/src/context.rs#context::tests::backspace_during_reselection_closes_the_window_and_reverts_to_the_raw_romaji"
        status: pass
      - kind: unit
        ref: "libsekka/src/capi.rs#capi::tests::backspace_in_selection_mode_closes_the_window_and_reverts_to_the_romaji"
        status: pass
      - kind: e2e
        ref: "e2e/test_backspace_after_conversion.py::test_選び直し中のBackSpaceはウインドウを閉じてローマ字に戻り何も送らない"
        status: pass
      - kind: integration
        ref: "e2e/test_key_operations.py::test_選び直しモードの取消キーが元の第1候補に戻す[Esc/q/Ctrl-G]（無改変で緑のまま）"
        status: pass
    human_judgment: false
  - id: D3
    description: "D-164: 書き換えたテスト4件（capi 2件・context 2件）の記録と、無改変で残すはずのバッファ編集・取り消し・クリック確定のテストが実際に無改変であることの確認"
    verification:
      - kind: unit
        ref: "libsekka/src/capi.rs / context.rs（9e01163との構造diffで確認。verifyのCHANGED:チェックが全件通過。本文の「D-164」節参照）"
        status: pass
    human_judgment: false

# Metrics
duration: 約20分
completed: 2026-09-27
status: complete
---

# Phase 9 Plan 3: 変換後のBackSpaceを元のローマ字に戻す（D-160/D-161）Summary

**確定表示中・候補ウインドウ表示中のBackSpaceを「元のローマ字に戻して1文字削るだけで確定・転送・学習しない」の1規則へ統一し、`backspace()`1箇所に集約。隔離DBus E2E 4本と3層ゲート（cargo test 346・ctest 70・pytest e2e 134+xfail1）を緑にした。**

## Performance

- **Duration:** 約20分
- **Started:** 2026-09-27T09:53Z 付近（09-02完了直後）
- **Completed:** 2026-09-27T10:10:08Z
- **Tasks:** 2
- **Files modified:** 4（新規2件・更新2件）

## Accomplishments

- **D-160（COMMIT-03）**: 確定表示中のBackSpaceは、その語を変換する前のローマ字（`LastCommit.raw_romaji`）をpreedit（ローマ字バッファ）に戻し末尾1文字を削るだけになった。確定しない・アプリへ何も送らない・学習にも記録しない。選び直しでEnter/Ctrl-Mを押して確定表示にした語（confirm経由）も、取り消しで戻った語（cancel経由）も、同じ元のローマ字に戻る
- **D-161（COMMIT-03）**: 候補ウインドウ表示中のBackSpaceも同じ規則に揃えた。ウインドウを閉じ（候補数0）、元のローマ字に戻して1文字削る。選び直しの取り消し（Esc/q/Ctrl-G）の意味は変えていない
- BackSpaceを押し続けると、ローマ字を削り切ったあとのBackSpaceは未消費（`ProcessKeyEvent`がFalse）になり、普通のBackSpaceとしてアプリへ届く
- `backspace()`がBackSpaceの規則を1か所で持つ実装にし、`dispatch_input`はBackSpaceをD-12の単一flush点より前で判定、`handle_selecting_key`はD-09の表に専用のBackSpace分岐を追加した
- 変更前の赤（cargo testでpanicked、対象10テスト失敗）を`red-evidence/09-03-task1-cargo-red.txt`に保存済み
- 4本の隔離DBus E2Eで、実際のfcitx5アドオン経由でもD-160/D-161が固定されていることを確認した（09-02のE2E・選び直し取消キーのE2Eも無改変で緑のまま）

## Task Commits

各タスクはアトミックにコミットされている:

1. **Task 1: LastCommit.raw_romaji / backspace() / dispatch_input / handle_selecting_keyの実装とcapi/contextの単体テスト（D-160/D-161）** - `2e271b0` (test+feat)
2. **Task 2: 隔離DBus E2E 4本の追加と3層ゲート** - `7fc45e4` (test)

**Plan metadata:** (このコミットの直後に追加)

_Note: Task 1は仕様上「赤を先に書いてから実装する」TDDだが、テストと実装を1コミットにまとめる計画の指示（`<task type="auto" tdd="true">`で単一コミット）に従い、赤の証拠は実装だけを一時的に変更前の形へ戻して取得した（下記「赤の証拠の取得方法」参照）。_

## Files Created/Modified

- `libsekka/src/context.rs` - `LastCommit.raw_romaji: String`追加（`convert_and_stage`が保存、`confirm`が古い`last_commit`から引き継ぐ）。`backspace()`をD-160/D-161の規則（選び直し中なら閉じる→`last_commit`があれば`raw_romaji`へ戻して1文字削る→バッファ編集→false）に全面書き換え。context単体テスト7本（書き換え2本・新規5本）
- `libsekka/src/capi.rs` - `dispatch_input`のBackSpace判定をD-12の単一flush点より前へ移動（`forward_key`を立てる分岐を削除）。`handle_selecting_key`にBackSpace専用分岐（D-161）を追加。capi単体テスト4本（書き換え1本・ループから1キー除去1本・新規2本）。ドキュメントコメント3箇所（`dispatch_input`、`handle_selecting_key`、`backspace()`）にD-13/D-09の記述を残しつつD-160/D-161で置き換えた履歴を追記
- `e2e/test_backspace_after_conversion.py` - 隔離DBus E2E 4本（新規ファイル）。D-160/D-161/COMMIT-03の打鍵列を打鍵数を省略せずdocstringに記載
- `.planning/phases/09-backspace/red-evidence/09-03-task1-cargo-red.txt` - 変更前の赤の証拠（新規）

## D-164: 書き換えたテストの全件（旧名→新名、理由）

**context（2件）:**

1. `backspace_in_the_commit_display_state_flushes_and_returns_true` → `backspace_in_the_commit_display_state_reverts_to_the_raw_romaji_without_committing`（改名）: D-13（確定してから転送）の期待値を、D-160（ローマ字へ戻して確定しない）の期待値に全面書き換え
2. `backspace_returns_true_in_the_commit_display_state_even_with_an_empty_buffer`（改名なし）: 「バッファが空でもtrueを返し確定する」だったアサーションを「バッファが空でもtrueを返しローマ字へ戻る」に書き換え

**capi（2件）:**

3. `backspace_in_the_commit_display_state_commits_the_word_and_forwards` → `backspace_in_the_commit_display_state_reverts_to_the_romaji_and_does_not_forward`（改名）: D-13の期待値（確定して転送）をD-160の期待値（ローマ字へ戻り、削り切ると3回目は未消費）に全面書き換え
4. `other_non_character_keys_in_selection_mode_commit_and_forward`（改名なし）: ループのパラメータ配列から`0xFF08`（BackSpace）を除去（D-161で「その他のキー」から専用分岐へ移ったため）。Right/Tabの2キーは維持

**RESEARCH Test Inventoryが挙げていなかったもの**: RESEARCH.mdのD-164候補リストはcontext側のテストを挙げていなかった。上記context 2件は、planner（本プランのTask 1）が`.backspace()`を呼ぶ既存テストを洗い直して見つけたもの。

**無改変で緑のまま維持したもの（確認済み）**: `backspace_deletes_one_romaji_character`、`backspace_does_not_commit_while_there_is_romaji`、`backspace_returns_false_with_an_empty_buffer_and_no_staged_candidate`（RESEARCH Pitfall 3のバッファ編集中BackSpace）、`the_cancel_key_in_selection_mode`・`the_confirm_key_in_selection_mode`（取り消し・確定キー）、`confirm_candidate_commits_the_word_in_the_commit_display_state`・`confirm_candidate_during_reselection_commits_the_selected_candidate`（クリック確定経路、D-116）、`select_candidate_outside_reselection_changes_nothing`。いずれもverifyのCHANGED:チェック（09-01時点のHEAD `9e01163`との構造比較）で無改変を確認した

## Claude's Discretion（実装の選択）

- **BackSpaceの規則の置き場所**: `backspace()`自体に集めた。RESEARCH Pattern 2/3が示した「`take_staged_romaji_for_backspace`＋別メソッド＋共通ヘルパー`revert_last_commit_to_romaji`」という分割案は採らず、既存の公開メソッド`backspace()`のシグネチャのまま本体を書き換えた。理由: (1) D-161により変換後のBackSpaceは状態（確定表示中/選び直し中）によらず「元のローマ字に戻って1文字削る」の1通りになるため、1関数の直列分岐で自然に表現できる。(2) D-13が持っていた「flushしてから転送する」という意味をcontextの公開APIに新しいメソッドとして残すと、呼び出し側（capi.rs）がどちらを呼ぶべきか迷う余地が生まれる。`backspace()`を1つの窓口にすることで、`dispatch_input`と`handle_selecting_key`はどちらも同じ`ctx.ctx.backspace()`を呼ぶだけで済んだ
- **新しいテストの名前**: 既存の命名規則（`backspace_<状況>_<結果>`）に合わせた。`repeated_backspace_after_conversion_empties_the_buffer_and_then_returns_false`はPLAN.mdのbehavior節が挙げた名前をそのまま採用
- **`backspace_to_the_raw_romaji_records_no_learning`のテスト構成**: 対照実験（(1)BackSpaceで戻す→学習されない、(2)flushする→学習される）を同じディクショナリ構成（`MockDictionary`のかんじ→漢字・幹事、`UserDict`）で行い、`commit_then_reselect`には大文字始まりの`"Kanji"`を使った。理由はSummary本文の「key-decisions」参照（Kanji群を全体の先頭にし、学習の効果を全体の第1候補の変化として直接観測できるため）

## 赤の証拠の取得方法

Task1はテストと実装を1コミットにまとめる計画のため、通常のTDDのように「テストのみコミット→実装のみコミット」の2段階に分けられない。そこで、実装（`LastCommit.raw_romaji`・`backspace()`・`convert_and_stage`・`confirm`・`dispatch_input`・`handle_selecting_key`）だけを一時的に変更前の形へ戻し、新しいテストコードと共存させた状態で`(cd libsekka && cargo test --lib backspace)`を実行して赤を記録した（`.planning/phases/09-backspace/red-evidence/09-03-task1-cargo-red.txt`、非ゼロ終了・panicked・10件の失敗テストを含む）。記録後に実装を元の（緑の）状態へ復元し、テスト+実装を1コミットにした。

## Decisions Made

上記「key-decisions」frontmatterおよび「Claude's Discretion」節のとおり。

## Deviations from Plan

None - plan executed exactly as written（PLAN.mdのTask 1/Task 2の手順・acceptance_criteria・verifyコマンドをすべて満たした。赤の証拠の取得方法はテスト+実装を1コミットにするというPLAN.mdの構造上の要請への対応であり、Rule 1-4のいずれにも該当しない）。

## Issues Encountered

None

## User Setup Required

None - 外部サービス設定は不要。

## テスト件数

- `cargo test`（lib）: **346件**、すべて緑（09-02時点の339件+本プランの新規7件）
- `ctest`: **70/70**、全通過（無改変）
- `pytest e2e`: **134 passed, 1 xfailed** in 88.44s（xfailは`test_脱落_Henkaでは変換が上位5件に含まれる`、Phase 03.1由来の既知のxfail、本プランと無関係。09-02時点の130 passed + 1 xfailedに本プランの新規4本を加えた数）

## Next Phase Readiness

- 09-04（実機Wayland確認、COMMIT-04）のpreconditionとなるSekka側の実装（D-158/D-160/D-161）と3層テストゲートはすべて揃った
- 実機での確認はAlacritty上の`cat`/`nano`とgeditで行い、Claude Codeのチャット入力欄は対象外とする（09-02のD-163の記録どおり）
- 候補ウインドウ表示中のBackSpaceがアプリへ漏れない、というROADMAP成功基準3のSekka側は本プランで満たされた。実機での目視確認は09-04が受け持つ

---
*Phase: 09-backspace*
*Completed: 2026-09-27*

## Self-Check: PASSED

- 作成/更新ファイル4件すべて`[ -f ]`で存在確認済み（e2e/test_backspace_after_conversion.py、red-evidence/09-03-task1-cargo-red.txt、libsekka/src/context.rs、libsekka/src/capi.rs）
- コミット2件（`2e271b0`、`7fc45e4`）を`git log --oneline --all`で確認済み
- Task 1・Task 2の`<acceptance_criteria>`と全ての`<automated>` verifyコマンド、および全体`<verification>`の6項目を実行し全て合格（本文中の「テスト件数」節、および実行ログ参照）
