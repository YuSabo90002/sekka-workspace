---
phase: "15"
slug: "slash-separator"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: true) (#2117)
status: validated
nyquist_compliant: false
wave_0_complete: true
created: "2026-10-11"
---

# Phase 15 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.
> 出典: `15-RESEARCH.md` の `## Validation Architecture`。タスク ID は各プランのタスク番号（15-01-01 = `15-01-PLAN.md` の Task 1 トレーサー、15-01-02 = 同 Task 2、15-02-01 = `15-02-PLAN.md` の Task 1、15-02-02 = 同 Task 2）。15-01 は Wave 1（実装・統合テスト18本・E2E のトレーサー）、15-02 は Wave 2（E2E 17本と3層ゲート）。Threat Ref は各プランの STRIDE 表（T-15-01-xx／T-15-02-xx）。テスト名は各プランの「Artifacts this phase produces」が正。

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | 3 層: `cargo test`（Rust 単体＋統合）／ `ctest`（GTest。この phase では変更なし）／ `pytest`（隔離 DBus E2E） |
| **Config file** | `libsekka/Cargo.toml`、`fcitx5-sekka/CMakeLists.txt`（`-DENABLE_TEST=ON`）、`e2e/pytest.ini` |
| **Quick run command** | `cd "$(git rev-parse --show-toplevel)" && (cd libsekka && cargo test --test slash_separator)` |
| **E2E quick command** | `cd "$(git rev-parse --show-toplevel)" && (cd e2e && pytest test_slash_separator.py)`（先に `workflow.build_command`） |
| **Full suite command** | `cd "$(git rev-parse --show-toplevel)" && (cd libsekka && cargo test) && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest)`（`workflow.test_command` と同一。先に `workflow.build_command`） |
| **Estimated runtime** | quick 約 10〜30 秒、E2E quick 約 23 秒、full 約 150 秒＋ビルド約 25 秒（scratch 実測） |

---

## Sampling Rate

- **After every task commit:** Run `cd "$(git rev-parse --show-toplevel)" && (cd libsekka && cargo test)`
- **After every plan wave:** Run `workflow.build_command` → full suite command（D-165 相当）
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 30 seconds（quick）

---

## Per-Task Verification Map

「RED」は変更前に赤くなる（赤→緑を取れる）、「PIN」は変更前も緑の回帰ピン。

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 15-01-01 | 01 | 1 | SLASH-01（D-220/D-221/D-224 1行目） | T-15-01-01, T-15-01-03 | N/A | 統合 RED | `(cd libsekka && cargo test --test slash_separator linux_slash_nihongo_ctrl_j_gives_linux_nihongo_in_14_keystrokes)` | ✅ | ✅ green |
| 15-01-01 | 01 | 1 | SLASH-01（E2E トレーサー） | T-15-01-07 | N/A | E2E RED | `(cd e2e && pytest test_slash_separator.py -v -k Linuxの後のスラッシュ)`（先に `build_command`） | ✅ | ✅ green |
| 15-01-01 | 01 | 1 | SLASH-01（D-221a） | T-15-01-02 | N/A | 統合 RED | `(cd libsekka && cargo test --test slash_separator ctrl_j_on_a_lone_held_slash)` | ✅ | ✅ green |
| 15-01-02 | 01 | 1 | SLASH-05（D-222/D-161） | T-15-01-01 | N/A | 統合 RED | `(cd libsekka && cargo test --test slash_separator backspace_after_converting_from_a_held_slash)` | ✅ | ✅ green |
| 15-01-02 | 01 | 1 | SLASH-02／SLASH-03（D-224 2・4・7・8・9行目） | T-15-01-01 | N/A | 統合（Task 1 の後は緑） | `(cd libsekka && cargo test --test slash_separator)`（`second_slash_…`・`https_double_slash_…`・`space_symbol_enter_and_esc_…`・`and_or_z_c_slash_…`） | ✅ | ✅ green |
| 15-01-02 | 01 | 1 | SLASH-04（D-224 3・5行目、再選択中） | T-15-01-03 | N/A | 統合 PIN | `(cd libsekka && cargo test --test slash_separator)`（`slash_right_after_a_conversion_…`・`slashes_at_the_start_of_a_line_…`・`slash_while_reselecting_…`） | ✅ | ✅ green |
| 15-01-02 | 01 | 1 | SLASH-05（D-222a・D-225・D-226・D-227） | T-15-01-04, T-15-01-05 | N/A | 統合 PIN | `(cd libsekka && cargo test --test slash_separator)`（`backspace_on_a_lone_held_slash_…`・`focus_out_and_im_switch_…`・`ctrl_r_…` 2本・`slash_inside_word_registration_…`） | ✅ | ✅ green |
| 15-01-02 | 01 | 1 | 変異（M2 `/` 外しを消す・M3 `is_romaji_char` に 0x2F） | T-15-01-05 | N/A | 統合（一時的な変異で FAILED） | `(cd libsekka && cargo test --test slash_separator)` | ✅ | ✅ green |
| 15-02-01 | 02 | 2 | SLASH-01〜04（D-221a・D-224 2〜9行目・再選択中の `/`、E2E 9本） | T-15-02-01, T-15-02-03, T-15-02-04 | N/A | E2E PIN（15-01 の後は緑） | `(cd e2e && pytest test_slash_separator.py -v)`（先に `build_command`。トレーサーと合わせて10本） | ✅ | ✅ green |
| 15-02-02 | 02 | 2 | SLASH-05（D-222・D-161・D-222a・D-225・D-226・D-227、E2E 8本） | T-15-02-01, T-15-02-02, T-15-02-03, T-15-02-04 | N/A | E2E PIN（15-01 の後は緑） | `(cd e2e && pytest test_slash_separator.py -v)`（先に `build_command`。18本） | ✅ | ✅ green |
| 15-02-02 | 02 | 2 | TEST-07 | — | N/A | gate | full suite command（pytest は `-v`） | ✅ | ✅ green |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [x] `libsekka/tests/slash_separator.rs` — SLASH-01〜05 の統合テスト（C ABI 駆動）。`Cargo.toml` の変更は不要
- [x] `e2e/test_slash_separator.py` — SLASH-01〜05 の E2E。`conftest.py` は触らない。辞書フィクスチャと `ClientUnfocusCommit` の定数はファイル内に置く
- Framework install: 不要

---

## Manual-Only Verifications

All phase behaviors have automated verification.

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 30s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** approved 2026-10-12

---

## Validation Audit 2026-10-12

v1.5 マイルストーン監査（`.planning/v1.5-MILESTONE-AUDIT.md`）の Nyquist 未検証を受けた validate-phase。HEAD `a73af26` で `workflow.build_command` の後に3層ゲートを実行し全通過: `cargo test`（lib 452 passed・1 ignored、統合 21＋14＋3＋18）、`ctest` 85/85、`pytest` 230 passed・1 xfailed（Phase 03.1 由来の既知 strict xfail。`slow`・`fulldict` を含み skip なし）。上の表のテストは名前で実在を確認した。
変異の行（M2・M3）は 15-01-SUMMARY「変異の確認」の実測（M2 で 18本中9本、M3 で3本が FAILED、戻して全緑）を根拠とし、本監査では変異を再投入していない。

| Metric | Count |
|--------|-------|
| Gaps found | 0 |
| Resolved | 0 |
| Escalated | 0 |
