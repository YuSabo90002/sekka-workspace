---
phase: "10"
slug: "word-registration"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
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

タスク ID はプラン確定後に埋める。要件ごとの証明の層は `10-RESEARCH.md` §Validation Architecture の「Phase Requirements → Test Map」に従う。

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| TBD | TBD | TBD | REG-01 | — | N/A | unit (rust) + e2e | `cargo test registration_entry` / `pytest e2e/test_word_registration.py -k entry` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | REG-02 | — | N/A | unit (rust) + e2e | `cargo test registration_inner_isolation` / `pytest e2e/test_word_registration.py -k inner_conversion` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | REG-03 | — | N/A | unit (rust) + e2e | `cargo test finish_registration` / `pytest e2e/test_word_registration.py -k commit` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | REG-04 | — | N/A | unit (rust) + e2e | `cargo test cancel_registration` / `pytest e2e/test_word_registration.py -k cancel` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | REG-05 | — | 空語を登録しない | unit (rust) + e2e | `cargo test empty_draft_enter` / `pytest e2e/test_word_registration.py -k empty` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | REG-06 | マスター辞書への書き込み禁止・CAS | 重複なし・ロストアップデートなし | unit (rust) + e2e | `cargo test record_registration` / `pytest e2e/test_word_registration.py -k duplicate` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | REG-07 | — | N/A | e2e | `pytest e2e/test_word_registration.py -k first_candidate` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | REG-08 | — | N/A | unit (rust) + e2e | `cargo test registration_fuzzy_search` / `pytest e2e/test_word_registration.py -k fuzzy` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | REG-09 | — | N/A | e2e | `pytest e2e/test_word_registration.py -k persistence` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | REG-10 | 組み立て途中の文字列の漏れ | FocusOut で何も確定しない / Reset で読みだけ確定 | unit (rust) + e2e | `cargo test reset_clears_nested_registration` / `pytest e2e/test_word_registration.py -k "focus_out or explicit_reset"` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `libsekka/src/context.rs` の `#[cfg(test)] mod tests` — `RegistrationSession` / 登録の入口・Enter・取消・リセットの単体テスト
- [ ] `libsekka/src/dictionary/user_dict.rs` の tests — `record_registration`（最大頻度＋1、重複なし、索引反映、並行性）
- [ ] `fcitx5-sekka/test/` — 追加する C ABI getter の ctest（`sekka.h` を直接 include してドリフトを検出する既存の規律）
- [ ] `e2e/test_word_registration.py` — 新設（既存の `conftest.py` / `dbus_helpers.py` を再利用、DBus の `FocusOut` / `Reset` を直接呼ぶ）

フレームワークの追加インストールは不要（3層とも既存）。

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| 入力位置に読み（下線のみ）、ポップアップ上段に `登録 ` と単語（再帰時は内側の読みを連ねる）が見える（D-170/D-171） | REG-01 | classicui の描画は隔離 DBus の E2E では観測できない（client preedit / panel の中身は DBus で取れるが、見た目は実機のみ） | 実 Hyprland に隔離 fcitx5 を繋ぐ既存の UAT 手順（`dbus-run-session` 禁止、アプリは隔離 fcitx5 の起動後に `env -i` で起動）で、gedit と Alacritty で `S e k k a C-j C-r S e k i C-j K a C-j Enter` を打って確認する |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 120s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
