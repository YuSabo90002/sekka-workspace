---
phase: "5"
slug: "fcitx5"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-09-26"
---

# Phase 5 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.
> Seeded by `/gsd-plan-phase 5` from `05-RESEARCH.md` § Validation Architecture.
> The Per-Task Verification Map below is filled after plans exist (`/gsd-validate-phase 5`).

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.0.2 (`e2e/`) + `cargo test` (`libsekka/`) + ctest (`fcitx5-sekka/build`) |
| **Config file** | `e2e/pytest.ini`; `.planning/config.json` → `workflow.test_command` |
| **Quick run command** | `cd e2e && pytest -k "config or trigger or notif" -v` |
| **Full suite command** | `(cd libsekka && cargo test) && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest)` |
| **Estimated runtime** | quick ~30s; full suite dominated by the isolated-fcitx5 E2E fixtures |

---

## Sampling Rate

- **After every task commit:** Run `cd e2e && pytest -k "config or trigger or notif" -v`
- **After every plan wave:** Run `(cd libsekka && cargo test) && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest)`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 60 seconds for the quick command

---

## Per-Task Verification Map

*Pending — filled by `/gsd-validate-phase 5` once `05-*-PLAN.md` exist. The requirement→test mapping the map is derived from is recorded below.*

### Requirement → Test Map (from RESEARCH.md)

| Req ID | Behavior | Test Type | Automated Command | File Exists |
|--------|----------|-----------|-------------------|-------------|
| FR-004 | `GetConfig`/`SetConfig` で辞書パスを変更でき、再起動なしに反映 | e2e | `pytest e2e/test_config_dictionary_path.py -v` | ❌ W0 |
| FR-006 | `InputContext1` シグナル (`UpdateFormattedPreedit` / `UpdateClientSideUI`) でプリエディット・候補が標準 API 経由で更新される | e2e (automated side) + manual-only UAT (D-117) | `pytest e2e/test_candidate_ui.py -v` | ❌ W0 |
| FR-007 | `SetConfig` でトリガーキー変更 → 新キーで変換し、旧 Ctrl-J では変換しない | e2e | `pytest e2e/test_config_trigger_key.py -v` | ❌ W0 |
| FR-008 | `AvailableInputMethods` の `sekka` 行の Configurable が `True`、`GetAddonsV2` の依存配列に core が現れる | e2e | `pytest e2e/test_addon_registration.py -v` | ❌ W0 |
| FR-009 | 辞書ロード失敗時に `org.freedesktop.Notifications.Notify` が呼ばれる | e2e (fake daemon) | `pytest e2e/test_dict_error_notification.py -v` | ❌ W0 |
| SC-006 | sekka 有効/無効での起動時間差、および初回アクティベート時間 (D-118 / D-119) | e2e (record + difference assert) | `pytest e2e/test_startup_timing.py -v` | ❌ W0 |
| D-115 / D-116 | 候補ラベルの非数字化・クリック確定 `select()` の実装 | unit (ctest) + e2e | `ctest --test-dir fcitx5-sekka/build -R SekkaCandidateList` | ❌ W0 |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `e2e/test_config_dictionary_path.py` — FR-004 (`GetConfig`/`SetConfig` round-trip; dictionary-path change takes effect without restart)
- [ ] `e2e/test_config_trigger_key.py` — FR-007 (trigger-key change, incl. D-109 next-candidate key following)
- [ ] `e2e/test_addon_registration.py` — FR-008 (`AvailableInputMethods` / `GetAddonsV2` Configurable + Dependencies)
- [ ] `e2e/test_dict_error_notification.py` — FR-009 / D-105 (fake `org.freedesktop.Notifications` daemon via jeepney)
- [ ] `e2e/test_startup_timing.py` — SC-006 / D-118 / D-119 (sekka-present vs sekka-absent startup difference)
- [ ] `e2e/test_candidate_ui.py` — FR-006 automated side (`InputContext1` signal observation; reuses `e2e/dbus_helpers.py` signal filtering)
- [ ] `fcitx5-sekka/test/` — new `SekkaCandidateList::select()` unit test (D-116)
- [ ] Framework install: **not required** — the existing devShell already provides jeepney, pytest and ctest

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| 候補ウィンドウ・プリエディットがデスクトップテーマに従い、他の fcitx5 入力メソッドと同じ操作感になっている | FR-006 / SC-005 | Theme conformance and "same feel as other IMEs" are visual judgements no D-Bus signal can assert; D-117 makes the automated side primary and adds exactly one real-Wayland eyeball pass | Per D-117: run the real (non-isolated) desktop fcitx5 once with Sekka enabled under Wayland, convert a phrase, and confirm the candidate window and preedit render with the desktop theme and behave like the other installed input methods. Record the observation in the phase UAT notes. |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 60s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
