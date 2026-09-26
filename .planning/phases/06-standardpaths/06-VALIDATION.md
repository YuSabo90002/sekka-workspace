---
phase: "6"
slug: "standardpaths"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-09-26"
---

# Phase 6 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | GoogleTest + CTest（C++）、pytest（E2E）、cargo test（libsekka） |
| **Config file** | `fcitx5-sekka/test/CMakeLists.txt`、`.planning/config.json` の `workflow.test_command` |
| **Quick run command** | `ctest --test-dir fcitx5-sekka/build --output-on-failure -R <TestSuite>` |
| **Full suite command** | `(cd libsekka && cargo test) && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest)` |
| **Estimated runtime** | ~75 seconds（フル3層） |

---

## Sampling Rate

- **After every task commit:** Run `ctest --test-dir fcitx5-sekka/build --output-on-failure -R <該当スイート>`
- **After every plan wave:** Run full suite command
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 75 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| （planner が PLAN 作成時に埋める） | | | | | | | | | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `fcitx5-sekka/test/sekkadictpath_test.cpp`（新規）— PATH-01/02/03/05/06 の候補走査ロジック検証
- [ ] `fcitx5-sekka/test/CMakeLists.txt` — 新テストの登録
- [ ] USER-01/02 のユーザー辞書既定パス構築の単体テスト（`HOME` のみ設定時に v1.0 と一致、`HOME`/`XDG_DATA_HOME` 両方未設定時に例外で落ちない）
- [ ] 既存 E2E（`e2e/test_config_dictionary_path.py` / `test_dict_error_e2e.py` / `test_dict_error_notification.py`）が無改造で緑であることの確認

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| fcitx5 < 5.1.13 で configure がエラー停止する | BUILD-02 | ローカルに 5.1.13 未満の fcitx5 が無い | `CMakeLists.txt` の `find_package(Fcitx5Core 5.1.13 REQUIRED)` と理由コメントをレビュー |
| 実 NixOS 環境（`/usr/share` 無し）での変換 | PATH-02 | E2E 化は Phase 7（TEST-01） | 候補列に非標準 prefix だけを持つケースは GTest で固定 |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 75s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
