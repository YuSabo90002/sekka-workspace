---
phase: "7"
slug: "verification-docs"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-09-27"
---

# Phase 7 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest（E2E、`e2e/pytest.ini`）。GoogleTest + CTest（C++、変更なし）、cargo test（libsekka、変更なし） |
| **Config file** | `e2e/pytest.ini`（`testpaths = .`、`python_files = test_*.py`）、`.planning/config.json` の `workflow.test_command` |
| **Quick run command** | `(cd e2e && pytest -k <テスト名の一部>)` |
| **Full suite command** | `(cd libsekka && cargo test) && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest)` |
| **Estimated runtime** | ~75 seconds（フル3層、E2E 追加分で増える） |

---

## Sampling Rate

- **After every task commit:** Run `(cd e2e && pytest -k <該当テスト>)`
- **After every plan wave:** Run the full suite command
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 120 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| （planner が PLAN.md 作成後に埋める） | | | TEST-01 / TEST-02 / TEST-03 / DOC-01 | | | | | | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `e2e/conftest.py` — `_write_sekka_conf` の行省略・任意文字列、`fcitx5_launcher` / `sekka_restart_session_factory` の環境変数上書き（既存呼び出しの既定挙動は不変、D-130）
- [ ] パッケージ相当 prefix を作るフィクスチャ（D-129）
- [ ] `e2e/test_dictionary_search.py` — TEST-01（D-129/D-131〜D-135）
- [ ] `e2e/test_user_dict_default_path.py` — TEST-02（D-136）

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| README（日英）と spec 文書の説明が探索順・明示指定・0444 の条件を正しく述べている | DOC-01 | 文章の正しさは機械検査しきれない（必須語句の grep は自動で行う） | 該当ファイルの diff をレビューし、D-139〜D-143 の各項目が日英両方に書かれているか確認する |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 120s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
