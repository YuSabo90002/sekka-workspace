---
phase: "12"
slug: "mru"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-10-02"
---

# Phase 12 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.
> 出典: `12-RESEARCH.md` の `## Validation Architecture`。

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | 3 層: `cargo test`（Rust 単体・統合、408+19 件が現状緑）／ `ctest`（GTest、76 件）／ `pytest`（隔離 DBus E2E、190 件収集） |
| **Config file** | `libsekka/Cargo.toml`、`fcitx5-sekka/CMakeLists.txt`（`-DENABLE_TEST=ON`）、`e2e/pytest.ini` |
| **Quick run command** | `cd "$(git rev-parse --show-toplevel)" && (cd libsekka && cargo test)` |
| **Full suite command** | `cd "$(git rev-parse --show-toplevel)" && (cd libsekka && cargo test) && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest)` |
| **E2E の前提** | 先に `.planning/config.json` の `workflow.build_command` を実行（`.sekka-prefix` の `libsekka.so` / `sekka.so` を更新。`sekka_addon_fresh` が古い `.so` を弾く） |
| **Estimated runtime** | quick 約 2 秒／full 約 75 秒＋ビルド |

---

## Sampling Rate

- **After every task commit:** Run `cd "$(git rev-parse --show-toplevel)" && (cd libsekka && cargo test)`
- **After every plan wave:** `build_command` → Full suite command（D-202）
- **Before `/gsd-verify-work`:** Full suite must be green（VERIFICATION は `code-review --fix` の後）
- **Max feedback latency:** 120 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 12-xx | TBD | TBD | LEARN-01 | — | N/A | unit + context + E2E | `(cd libsekka && cargo test mru_)` ／ `(cd e2e && pytest test_mru_learning.py)` | ❌ W0 | ⬜ pending |
| 12-xx | TBD | TBD | LEARN-02 | — | N/A | unit + context + E2E | `(cd libsekka && cargo test sort)` ／ `(cd e2e && pytest test_candidate_ranking.py)` | ✅ / ❌ W0 | ⬜ pending |
| 12-xx | TBD | TBD | LEARN-03 | — | N/A | context + E2E | `(cd libsekka && cargo test mru_first_candidate)` | ❌ W0 | ⬜ pending |
| 12-xx | TBD | TBD | LEARN-04 | — | N/A | context + unit + E2E | `(cd libsekka && cargo test finish_registration)` ／ `(cd e2e && pytest test_word_registration.py)` | ✅ | ⬜ pending |
| 12-xx | TBD | TBD | LEARN-05 | — | 壊れた値を消さない | unit + E2E | `(cd libsekka && cargo test migrat)` | ❌ W0 | ⬜ pending |
| 12-xx | TBD | TBD | LEARN-06 | — | dump は書き込まない | unit + E2E | `(cd libsekka && cargo test --bin sekka-dict-tool dump)` | ✅ / ❌ W0 | ⬜ pending |
| 12-xx | TBD | TBD | LEARN-07 | — | N/A | doc grep | `grep -n "v1.3" libsekka/README.md libsekka/README.en.md` | ❌ W0 | ⬜ pending |
| 12-xx | TBD | TBD | LEARN-08 | — | N/A | doc grep（否定） | `! grep -n "頻度" specs/001-fcitx5-sekka-impl/spec.md specs/001-fcitx5-sekka-impl/data-model.md libsekka/README.md` | ❌ W0 | ⬜ pending |
| 12-xx | TBD | TBD | TEST-05 | — | N/A | 3 層フル | Full suite command | ❌ W0 | ⬜ pending |

*Task ID・Plan・Wave はプラン確定後に planner／validate-phase が埋める。*
*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `e2e/test_mru_learning.py` — LEARN-01/03/05/06 の隔離 E2E（旧形式 fixture の関数もこのファイル内）
- [ ] `libsekka/examples/make-legacy-user-dict.rs` — 旧形式ビルダー（E2E fixture 用）
- [ ] `libsekka/src/dictionary/user_dict.rs` の `#[cfg(test)]` — `plan_migration`／冪等／混在／壊れた値／旧ブロブ互換／カウンタ再構成／並行の置換テスト
- [ ] `libsekka/bin/sekka-dict-tool.rs` の `#[cfg(test)]` — 旧形式用の `dump_lines`
- [ ] `libsekka/src/context.rs` の `#[cfg(test)]` — `mru_` 系（LEARN-01 の赤化/石火、LEARN-03、読み横断）
- [ ] Framework install: 不要

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| 隔離 fcitx5 での UAT（学習・登録・旧辞書の移行を目で確かめる） | LEARN-01/04/05 | 実候補ウインドウでの見え方は E2E の DBus では見えない | 隔離 fcitx5 を起動し、旧形式 fixture を置いて `Sekka` の候補順を確認（実ユーザー辞書は使わない） |
| `open` の走査時間（1k/10k/100k キー） | — | 記録専用（合否にしない） | `(cd libsekka && cargo test --release -- --ignored --nocapture open_scan)` |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 120s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
