---
phase: "10"
slug: "word-registration"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: validated
nyquist_compliant: true
wave_0_complete: true
created: "2026-09-28"
---

# Phase 10 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | Rust `#[test]`（cargo test）/ GoogleTest（ctest）/ pytest + jeepney（隔離 DBus の E2E） |
| **Config file** | `.planning/config.json`（`workflow.build_command` / `workflow.test_command`） |
| **Quick run command** | `(cd libsekka && cargo test <テスト名>)` / `ctest --test-dir fcitx5-sekka/build -R <TestSuite> --output-on-failure` |
| **Full suite command** | `(cd libsekka && cargo test) && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest)` |
| **Estimated runtime** | ~90 seconds（3層。v1.2 時点で約72秒＋本フェーズの E2E 追加分） |

---

## Sampling Rate

- **After every task commit:** Rust 側の変更は `(cd libsekka && cargo test <モジュール名>)`、C++ 側の変更は build_command の後に `ctest --test-dir fcitx5-sekka/build --output-on-failure`
- **After every plan wave:** Full suite command（3層）
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 120 seconds

---

## Per-Task Verification Map

タスク ID はプランの確定（2026-09-28）で埋めた。要件ごとの証明の層は `10-RESEARCH.md` §Validation Architecture の「Phase Requirements → Test Map」に従う。E2E のテスト名は日本語なので、`pytest -k` には日本語の部分文字列を渡す（`-k` は Unicode の識別子を受け付ける。2026-09-28 に収集で確認）。

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 10-01-T1 | 01 | 1 | REG-01 / REG-02 / REG-03 / REG-07 | T-10-01-01 / T-10-01-07 | 登録中の内側の確定とキーがアプリへ出ない | tracer（unit (rust) + ctest + e2e） | `cargo test registration_entry` / `cargo test registration_inner_isolation` / `pytest e2e/test_word_registration.py -k 石火を登録してアプリへ確定` | ✅ | ✅ green |
| 10-01-T2 | 01 | 1 | REG-06 / REG-07 / REG-08 | T-10-01-02 / T-10-01-03 / T-10-01-04 | マスター辞書への書き込み禁止・CAS・索引反映 | unit (rust) | `cargo test record_registration` / `cargo test finish_registration` / `cargo test registration_fuzzy_search` / `cargo test read_only_dictionaries_refuse_record_registration` | ✅ | ✅ green |
| 10-02-T1 | 02 | 2 | REG-01 / REG-04 / REG-05 | T-10-02-01 / T-10-02-02 / T-10-02-03 | 受け付けない読みを登録しない・取消で何も学習しない・空語を登録しない | unit (rust) | `cargo test registration_entry_is_refused` / `cargo test cancel_registration` / `cargo test empty_draft_enter` / `cargo test ctrl_r_` / `cargo test escape_` | ✅ | ✅ green |
| 10-02-T2 | 02 | 2 | REG-02 / REG-03 | T-10-02-04 | 登録中の候補クリックがアプリへ出ない | unit (rust) + ctest | `cargo test candidate_getters_follow_the_active_step` / `cargo test enter_in_the_inner` / `cargo test enter_with_unconverted_romaji` / `ctest --test-dir fcitx5-sekka/build -R SekkaRegistrationTest --output-on-failure` | ✅ | ✅ green |
| 10-02-T3 | 02 | 2 | REG-01 / REG-02 / REG-03 / REG-04 / REG-05 | T-10-02-05 | E2E が実デスクトップに触れない | e2e + 3層ゲート | `pytest e2e/test_word_registration.py -k "取消 or 候補ウインドウ or 空のEnter or 送り仮名 or ローマ字のまま or プリエディットに対応しない"` | ✅ | ✅ green |
| 10-03-T1 | 03 | 3 | REG-02 | T-10-03-01 / T-10-03-02 / T-10-03-03 | 転送するはずのキーがアプリへ届かない | unit (rust) | `cargo test backspace_in_registration` / `cargo test keys_forwarded_outside_registration` / `cargo test printable_symbols_during_registration` / `cargo test ctrl_m_in_the_inner_window` / `cargo test selecting_table_predicate` | ✅ | ✅ green |
| 10-03-T2 | 03 | 3 | REG-02 / REG-03 / REG-04 / REG-05 | T-10-03-04 / T-10-03-05 | 内側の段の Enter がアプリへ出ない | unit (rust) | `cargo test nested_` / `cargo test registration_prompt_lists` / `cargo test ctrl_r_inside_registration` | ✅ | ✅ green |
| 10-03-T3 | 03 | 3 | REG-02 / REG-03 / REG-04 | T-10-03-06 | E2E が実デスクトップに触れない | e2e + 3層ゲート | `pytest e2e/test_word_registration.py -k "再帰 or BackSpace or 送られるはず or 記号キー or CtrlM"` | ✅ | ✅ green |
| 10-04-T1 | 04 | 4 | REG-10 | T-10-04-01 / T-10-04-02 / T-10-04-03 | FocusOut で何も確定しない / Reset で読みだけ確定 / 辞書の Arc を手放す | unit (rust) | `cargo test finalize_for_reset` / `cargo test reset_clears_nested_registration` / `cargo test reset_during_registration` / `cargo test set_dictionaries_during_registration` | ✅ | ✅ green |
| 10-04-T2 | 04 | 4 | REG-10 | T-10-04-01 / T-10-04-02 / T-10-04-04 / T-10-04-05 | 組み立て途中の文字列の漏れ無し | ctest + e2e + 3層ゲート | `ctest --test-dir fcitx5-sekka/build -R SekkaRegistrationTest.FinalizeForReset --output-on-failure` / `pytest e2e/test_word_registration.py -k "フォーカス喪失 or 明示リセット"` | ✅ | ✅ green |
| 10-05-T1 | 05 | 5 | REG-06 / REG-07 | T-10-05-01 / T-10-05-03 | 重複なし | e2e（dump） | `pytest e2e/test_word_registration.py -k "重複ができない or 第1候補になる"` | ✅ | ✅ green |
| 10-05-T2 | 05 | 5 | REG-08 / REG-09 | T-10-05-02 / T-10-05-04 | 強制終了でも登録が消えない | e2e + 3層ゲート（フェーズ最後の自動ゲート） | `pytest e2e/test_word_registration.py -k "ローマ字の揺れ or 再起動後 or SIGKILL"` / full suite | ✅ | ✅ green |
| 10-06-T1〜T3 | 06 | 6 | REG-01 / REG-02 / REG-03（見た目） | T-10-06-01 | 実デスクトップの fcitx5 設定を書き換えない | manual（下の Manual-Only） | `10-D170-UAT.md` の判定行（`D-170 表示 UAT 判定: PASS`） | ✅ | ✅ green（manual、判定 PASS） |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [x] `libsekka/src/context.rs` の `#[cfg(test)] mod tests` — `RegistrationSession` / 登録の入口・Enter・取消・リセットの単体テスト
- [x] `libsekka/src/dictionary/user_dict.rs` の tests — `record_registration`（最大頻度＋1、重複なし、索引反映、並行性）
- [x] `fcitx5-sekka/test/` — 追加する C ABI getter の ctest（`sekka.h` を直接 include してドリフトを検出する既存の規律）
- [x] `e2e/test_word_registration.py` — 新設（既存の `conftest.py` / `dbus_helpers.py` を再利用、DBus の `FocusOut` / `Reset` を直接呼ぶ）

フレームワークの追加インストールは不要（3層とも既存）。

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| 入力位置に読み（下線のみ）、ポップアップ上段に `登録 ` と単語（再帰時は内側の読みを連ねる）が見える（D-170/D-171） | REG-01 | classicui の描画は隔離 DBus の E2E では観測できない（client preedit / panel の中身は DBus で取れるが、見た目は実機のみ） | 10-06 が担当。実 Hyprland に隔離 fcitx5 を繋ぐ Phase 9 の UAT スクリプト（`.planning/milestones/v1.2-phases/09-backspace/uat/`、`SEKKA_UAT_DIR=/tmp/sekka-uat-p10`、`dbus-run-session` 禁止、アプリは隔離 fcitx5 の起動後に `env -i` で起動）で、gedit と Alacritty で `10-D170-UAT.md` の確認表 U1〜U9 を打鍵して確認する（UAT の辞書は learning-dict なので、打鍵列は `N i h o n g o C-j C-r K a n j i C-j …`） |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 120s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** approved 2026-09-29

---

## Validation Audit 2026-09-29

| Metric | Count |
|--------|-------|
| Gaps found | 0 |
| Resolved | 0 |
| Escalated | 0 |

- 全プランの SUMMARY を完了後、3層ゲートを再実行: cargo test 395＋19 passed / ctest 75/75 passed / pytest 158 passed・1 xfailed（既存の strict xfail、Phase 03.1 由来で本フェーズと無関係）
- Per-Task Map の `cargo test` フィルタ26個はすべて1件以上に一致（0件一致のフィルタなし）。`ctest -R SekkaRegistrationTest` は5件、E2E の `-k` 式6本は 1/11/7/3/3/3 件を収集（`test_word_registration.py` は計24件）
- 10-06（見た目）は Manual-Only のまま。`10-D170-UAT.md` の判定行は `D-170 表示 UAT 判定: PASS`（U1〜U9 × gedit / Alacritty 全 ok）。REG-01〜03 の振る舞い自体は自動テストでも証明済みで、手動に残るのは classicui の描画だけ
