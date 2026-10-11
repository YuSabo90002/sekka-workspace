---
phase: "16"
slug: "realtime-guide"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-10-11"
---

# Phase 16 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.
> 出典: `16-RESEARCH.md` の `## Validation Architecture`。タスク ID はプラン確定後に各プランのタスク番号で埋める（16-NN-MM = `16-NN-PLAN.md` の Task MM）。テスト名は各プランの「Artifacts this phase produces」が正。

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | 3 層: `cargo test`（Rust 単体＋統合）／ `ctest`（GoogleTest。C ABI の契約）／ `pytest`（隔離 DBus E2E） |
| **Config file** | `libsekka/Cargo.toml`、`fcitx5-sekka/CMakeLists.txt`（`-DENABLE_TEST=ON`）＋ `fcitx5-sekka/test/CMakeLists.txt`、`e2e/pytest.ini`（マーカー `e2e`・`slow`・`fulldict`） |
| **Quick run command** | `cd "$(git rev-parse --show-toplevel)" && (cd libsekka && cargo test guide)`（単体）／`(cd libsekka && cargo test --test realtime_guide)`（統合） |
| **ctest quick** | `cd "$(git rev-parse --show-toplevel)" && ctest --test-dir fcitx5-sekka/build -R SekkaGuide --output-on-failure`（先に `workflow.build_command`） |
| **E2E quick command** | `cd "$(git rev-parse --show-toplevel)" && (cd e2e && pytest test_realtime_guide.py -q -m "not slow")`（先に `workflow.build_command`。31秒の1本と遅延計測は `slow`） |
| **Full suite command** | `cd "$(git rev-parse --show-toplevel)" && (cd libsekka && cargo test) && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest)`（`workflow.test_command` と同一。先に `workflow.build_command`） |
| **Estimated runtime** | quick 約 5〜30 秒、full 約 140 秒＋31 秒のテスト＋ビルド約 30〜60 秒（scratch 実測） |
| **基線（Phase 15 完了時点）** | cargo lib 441・bin 21・統合 `romaji_debt` 3・`slash_separator` 18。ctest 76/76。pytest 214 passed＋1 xfailed |

---

## Sampling Rate

- **After every task commit:** Run `cd "$(git rev-parse --show-toplevel)" && (cd libsekka && cargo test guide)`。C++ を触るタスクは `workflow.build_command` ＋ `ctest -R SekkaGuide`
- **After every plan wave:** Run `workflow.build_command` → full suite command（D-165 相当）
- **Before `/gsd-verify-work`:** Full suite must be green（VERIFICATION は `code-review --fix` の後）
- **Max feedback latency:** 30 seconds（quick）

---

## Per-Task Verification Map

「RED」は実装前に赤くなる（赤→緑を取れる）、「PIN」は意図の固定。Task ID はプラン確定後に埋める。

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| TBD | TBD | TBD | GUIDE-01（`Nihongo`→`[日本語]`、`nihongo`→`[にほんご]`、打鍵・BackSpace で更新、14種で Ctrl-J と一致） | TBD | 入力内容をログに出さない（D-102／D-105） | 単体 RED ＋ E2E RED | `(cd libsekka && cargo test guide)`／`(cd e2e && pytest test_realtime_guide.py -k 日本語)` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | GUIDE-02（未トリガーで空、29.999秒は出る・30.000秒は出ない、Ctrl-J で延長） | TBD | N/A | 単体 RED（注入時計）＋ 統合 RED ＋ ctest | `(cd libsekka && cargo test guide_window)`／`(cd libsekka && cargo test --test realtime_guide)`／`ctest -R SekkaGuide` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | GUIDE-02（D-230 の各行: 素通し・`/` だけ・選び直し・登録内側の Ctrl-J で延長） | TBD | N/A | 統合 RED ＋ E2E | `(cd libsekka && cargo test --test realtime_guide)` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | GUIDE-02（D-229: 実時間31秒、打鍵なしで auxUp が空になる） | TBD | N/A | E2E RED（`slow`、1本だけ） | `(cd e2e && pytest test_realtime_guide.py -k 30秒 -m slow)` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | GUIDE-03（Ctrl-G 全状態・reset・FocusOut／IM 切替で止まる。Esc・`q` では止まらない） | TBD | N/A | 統合 RED ＋ E2E RED | `(cd libsekka && cargo test --test realtime_guide)`／`(cd e2e && pytest test_realtime_guide.py -k "Ctrl_G or フォーカス or リセット")` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | GUIDE-04（候補表示中・選び直し中は空、登録中は `登録 `、`/` の後ろだけ） | TBD | N/A | 単体 RED ＋ E2E RED | `(cd libsekka && cargo test guide)`／`(cd e2e && pytest test_realtime_guide.py -k "候補表示 or 選び直し or 登録 or スラッシュ")` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | GUIDE-05（Ctrl-J の遅延が予算内のまま、打鍵ごとの遅れを計測して記録） | TBD | N/A | E2E（`slow`＋`fulldict`） | `(cd e2e && pytest test_full_dict_latency.py test_realtime_guide.py -m "slow and fulldict" -s)` | ✅ / ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | TEST-08（3層ゲート全通過、Phase 15 の固定が緑のまま、目視 UAT 記録） | — | N/A | gate ＋ 目視 | full suite command ＋ UAT | ✅ | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `libsekka/tests/realtime_guide.rs` — C ABI 駆動（GUIDE-02／03 と D-230／D-231 の各行）。`Cargo.toml` の変更は不要
- [ ] `libsekka/src/context.rs` の `#[cfg(test)]` — 注入時計の境目・D-232 の条件・14種の等価性
- [ ] `fcitx5-sekka/test/guide_test.cpp` ＋ `fcitx5-sekka/test/CMakeLists.txt` への追加 — `sekka.h` 経由の C ABI 契約（`sekka.cpp` の配線は E2E が固定）
- [ ] `e2e/test_realtime_guide.py` — GUIDE-01〜05 の E2E（`conftest.py`・`dbus_helpers.py` は変更しない）
- [ ] 目視 UAT の記録ファイル（先頭に `status:` を持つ形式）
- Framework install: 不要

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| 実 Hyprland の classicui で auxUp のガイドが見え、30秒で打鍵なしに消え、Ctrl-G・フォーカス移動で消える | TEST-08（GUIDE-01〜04） | classicui の実描画（auxUp だけのポップアップ）は DBus では見えない | `16-RESEARCH.md` の目視 UAT 確認表 M1〜M7。隔離 fcitx5 を実 Hyprland にだけ繋ぐ（v1.2〜v1.4 と同じ手順） |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
