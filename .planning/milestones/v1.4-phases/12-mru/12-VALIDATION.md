---
phase: "12"
slug: "mru"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: validated
nyquist_compliant: true
wave_0_complete: true
created: "2026-10-02"
validated: "2026-10-03"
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
| 12-01-T1 | 01 | 1 | LEARN-01, LEARN-02, LEARN-05, LEARN-06 | T-12-01-01〜04, 09〜13 | 壊れた値を消さない・dump は書き込まない・v1.3 マスター辞書が読める | unit + E2E | `(cd libsekka && cargo test user_dict)` ／ `(cd e2e && pytest test_mru_learning.py)` | ✅ | ✅ green |
| 12-01-T2 | 01 | 1 | TEST-05 | T-12-01-07, 08 | E2E は隔離環境のみ | 3 層フル | Full suite command | ✅ | ✅ green |
| 12-02-T1 | 02 | 2 | LEARN-04 | T-12-02-01, 03, 04 | 重複エントリを作らない | context + unit | `(cd libsekka && cargo test finish_registration)` | ✅ | ✅ green |
| 12-02-T2 | 02 | 2 | LEARN-04, TEST-05 | T-12-02-02, 05 | 登録直後に save | E2E | `(cd e2e && pytest test_word_registration.py)` | ✅ | ✅ green |
| 12-03-T1 | 03 | 3 | LEARN-01, LEARN-02, LEARN-03 | T-12-03-01, 02 | N/A | context + unit | `(cd libsekka && cargo test mru_)` ／ `(cd libsekka && cargo test candidate)` | ✅ | ✅ green |
| 12-03-T2 | 03 | 3 | LEARN-03, LEARN-02, TEST-05 | T-12-03-03 | N/A | E2E | `(cd e2e && pytest test_mru_learning.py test_candidate_ranking.py)` | ✅ | ✅ green |
| 12-04-T1 | 04 | 4 | LEARN-05 | T-12-04-01〜04 | 無書き込み・冪等・壊れた値は残す | 統合 | `(cd libsekka && cargo test migrat)` ／ `(cd libsekka && cargo test open_)` | ✅ | ✅ green |
| 12-04-T2 | 04 | 4 | LEARN-06, LEARN-05 | T-12-04-05〜07 | dump は書き込まない・fixture は既存パスを拒否 | unit + E2E | `(cd libsekka && cargo test --bin sekka-dict-tool dump)` ／ `(cd e2e && pytest test_mru_learning.py)` | ✅ | ✅ green |
| 12-05-T1 | 05 | 5 | LEARN-08 | — | N/A | doc grep（否定） | `! grep -n "頻度" specs/001-fcitx5-sekka-impl/spec.md specs/001-fcitx5-sekka-impl/data-model.md libsekka/README.md` | ✅ | ✅ green |
| 12-05-T2 | 05 | 5 | LEARN-07, LEARN-08 | T-12-05-01〜05 | ダウングレード非対応を明記 | doc grep | `grep -n "v1.4" libsekka/README.md libsekka/README.en.md` | ✅ | ✅ green |
| 12-06-T1 | 06 | 6 | TEST-05 | T-12-06-01〜03 | 隔離 fcitx5 のみ | 3 層フル | Full suite command | ✅ | ✅ green |
| 12-06-T2 | 06 | 6 | TEST-05 | T-12-06-01〜04 | 隔離 fcitx5 のみ | manual (UAT) | — （Manual-Only 参照） | — | ✅ M1〜M6 ok（12-UAT.md） |
| 12-06-T3 | 06 | 6 | TEST-05 | T-12-06-04 | 私的入力を記録しない | manual (記録) | — | — | ✅ 記録済 |

*Task ID・Plan・Wave は validate-phase（2026-10-03）が 12-01〜12-06 の PLAN から埋めた。*
*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [x] `e2e/test_mru_learning.py` — LEARN-01/03/05/06 の隔離 E2E（旧形式 fixture の関数もこのファイル内）
- [x] `libsekka/examples/make-legacy-user-dict.rs` — 旧形式ビルダー（E2E fixture 用）
- [x] `libsekka/src/dictionary/user_dict.rs` の `#[cfg(test)]` — `plan_migration`／冪等／混在／壊れた値／旧ブロブ互換／カウンタ再構成／並行の置換テスト
- [x] `libsekka/bin/sekka-dict-tool.rs` の `#[cfg(test)]` — 旧形式用の `dump_lines`
- [x] `libsekka/src/context.rs` の `#[cfg(test)]` — `mru_` 系（LEARN-01 の赤化/石火、LEARN-03、読み横断）
- [x] Framework install: 不要

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| 隔離 fcitx5 での UAT（学習・登録・旧辞書の移行を目で確かめる） | LEARN-01/04/05 | 実候補ウインドウでの見え方は E2E の DBus では見えない | 隔離 fcitx5 を起動し、旧形式 fixture を置いて `Sekka` の候補順を確認（実ユーザー辞書は使わない） |
| `open` の走査時間（1k/10k/100k キー） | — | 記録専用（合否にしない） | `(cd libsekka && cargo test --release -- --ignored --nocapture open_scan)` |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 120s（quick。full は E2E 込みで約 135 秒＋ビルド）
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** approved 2026-10-03

---

## Validation Audit 2026-10-03

HEAD `9b84ce6`（Phase 13 完了後のツリー）で `build_command` → 3 層ゲートを再実行: cargo 438 passed + 1 ignored（`open_scan`、記録専用）／ bin 21 passed ／ ctest 76/76 ／ pytest 196 passed + 1 xfailed。LEARN-01〜08・TEST-05 の名指しのテスト（`mru_` 3本、`plan_migration_` 6本、`open_*` 移行系、`dump_*` 2本、`finish_registration_*` 3本、E2E `test_mru_learning.py` 3ケース・`test_word_registration.py`・`test_candidate_ranking.py`）がすべて存在し通過。LEARN-07/08 の doc grep も合格。

| Metric | Count |
|--------|-------|
| Gaps found | 0 |
| Resolved | 0 |
| Escalated | 0 |
