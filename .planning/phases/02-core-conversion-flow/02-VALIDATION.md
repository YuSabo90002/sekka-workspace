---
phase: "02"
slug: "core-conversion-flow"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-09-22"
---

# Phase 02 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.
> Seeded by `/gsd-plan-phase 2` from `02-RESEARCH.md` § Validation Architecture.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.0.2（新規導入。`e2e/` 配下。既存の `cargo test` / `ctest` とは独立した第3層） |
| **Config file** | none — Wave 0 installs（`e2e/pytest.ini` または `pyproject.toml` の `[tool.pytest.ini_options]` を新設） |
| **Quick run command** | `pytest e2e/test_uppercase_patterns.py -x` |
| **Full suite command** | `pytest e2e/ -v` |
| **Estimated runtime** | ~{Wave 0 で実測して確定} 秒（テストごとに dbus-daemon + fcitx5 を起こし直すため、1本あたり起動待ちが支配的） |

---

## Sampling Rate

- **After every task commit:** Run 該当する `e2e/test_*.py` 1本のみ（例 `pytest e2e/test_key_operations.py -x`）
- **After every plan wave:** Run `pytest e2e/ -v` ＋ 既存の `cd libsekka && cargo test` ＋ `ctest --test-dir fcitx5-sekka/build --output-on-failure`（回帰確認）
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** {Wave 0 で実測して確定} 秒

---

## Per-Task Verification Map

Task IDs は planner が PLAN.md を書いた時点で確定する。ここでは要件レベルの割り当てを先に固定する
（`02-RESEARCH.md` § Phase Requirements → Test Map より）。

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| TBD | TBD | 0 | — | T-02-01 | fixture 先頭で D-46 の隔離不変条件を assert し、1つでも崩れたら fcitx5 を起こさずに失敗する | integration | `pytest e2e/test_isolation_invariants.py -x` | ❌ W0 | ⬜ pending |
| TBD | TBD | 1+ | FR-001 | — | N/A | E2E | `pytest e2e/test_uppercase_patterns.py e2e/test_symbol_number.py -x` | ❌ W0 | ⬜ pending |
| TBD | TBD | 1+ | FR-002 | — | N/A | E2E | `pytest e2e/test_uppercase_patterns.py -x` | ❌ W0 | ⬜ pending |
| TBD | TBD | 1+ | FR-003 | — | N/A | E2E | `pytest e2e/test_key_operations.py -x` | ❌ W0 | ⬜ pending |
| TBD | TBD | 1+ | FR-014 | — | N/A | E2E | `pytest e2e/test_uppercase_patterns.py -x`（規則そのものは既存 `cargo test` の romaji ゴールデンが固定済み。E2E 経路の通しのみ追加） | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `e2e/conftest.py` — 隔離 dbus-daemon・fcitx5 起動・jeepney 接続の fixture 本体（`02-RESEARCH.md` § Code Examples 参照）
- [ ] `e2e/dbus_helpers.py` — `DBusAddress` 定義、`MatchRule` 構築、シグナル待受 DSL
- [ ] `e2e/fixtures/mini-dict.skk` — D-52 のミニ辞書ソース
- [ ] `flake.nix` の `nativeBuildInputs` に `(python3.withPackages (ps: with ps; [ jeepney pytest ]))` を追加
- [ ] `e2e/pytest.ini`（または `pyproject.toml` の `[tool.pytest.ini_options]`）
- [ ] `libsekka/bin/sekka-dict-tool` の release build が最新かを fixture で確認するロジック（stale build で古い辞書を引く事故を防ぐ）

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| 候補ウィンドウの見え方（D-16 / D-17）、フォーカス移動時の非コミット（D-14 / D-15） | FR-003 | ヘッドレス DBus 経路では観測できない。D-44 のとおり Phase 01.2 で実機 VERIFIED 済みで、`fcitx5-sekka/test/focus_policy_test.cpp` の GoogleTest 3件が構造を固定している | 本フェーズでは再検証しない（`01.2-VERIFICATION.md` SC3 / SC4 を根拠とする） |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < {Wave 0 で実測して確定}s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
