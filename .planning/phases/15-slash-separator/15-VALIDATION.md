---
phase: "15"
slug: "slash-separator"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-10-11"
---

# Phase 15 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.
> 出典: `15-RESEARCH.md` の `## Validation Architecture`。タスク ID とテスト名は planner が PLAN.md を書いたときに確定させる（それまでは研究の提案）。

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
| TBD | TBD | 1 | SLASH-01 | — | N/A | 統合 RED ＋ E2E RED | `(cd libsekka && cargo test --test slash_separator)` ／ `(cd e2e && pytest test_slash_separator.py)` | ❌ W0 | ⬜ pending |
| TBD | TBD | 1 | SLASH-01（D-221a） | — | N/A | 統合 RED ＋ E2E RED | 同上 | ❌ W0 | ⬜ pending |
| TBD | TBD | 1 | SLASH-02 | — | N/A | 統合 RED ＋ E2E RED | 同上 | ❌ W0 | ⬜ pending |
| TBD | TBD | 1 | SLASH-03 | — | N/A | 統合 RED ＋ E2E RED | 同上 | ❌ W0 | ⬜ pending |
| TBD | TBD | 1 | SLASH-04 | — | N/A | 統合 PIN ＋ E2E PIN | 同上 | ❌ W0 | ⬜ pending |
| TBD | TBD | 1 | SLASH-05（BS: D-222/D-222a） | — | N/A | 統合 RED ＋ E2E RED | 同上 | ❌ W0 | ⬜ pending |
| TBD | TBD | 1 | SLASH-05（Ctrl-R・登録: D-226/D-227） | — | N/A | 統合 PIN ＋ E2E PIN | 同上 | ❌ W0 | ⬜ pending |
| TBD | TBD | 1 | SLASH-05（フォーカス喪失・IM 切替: D-225） | — | N/A | 統合 PIN ＋ E2E PIN | 同上 | ❌ W0 | ⬜ pending |
| TBD | TBD | 1 | TEST-07 | — | N/A | gate | full suite command | ✅ | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `libsekka/tests/slash_separator.rs` — SLASH-01〜05 の統合テスト（C ABI 駆動）。`Cargo.toml` の変更は不要
- [ ] `e2e/test_slash_separator.py` — SLASH-01〜05 の E2E。`conftest.py` は触らない。辞書フィクスチャと `ClientUnfocusCommit` の定数はファイル内に置く
- Framework install: 不要

---

## Manual-Only Verifications

All phase behaviors have automated verification.

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
