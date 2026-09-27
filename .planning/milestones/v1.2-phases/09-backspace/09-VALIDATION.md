---
phase: "9"
slug: "backspace"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: validated
nyquist_compliant: true
wave_0_complete: true
created: "2026-09-27"
---

# Phase 9 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | cargo test（`libsekka`）/ CTest + GoogleTest（`fcitx5-sekka`、D-158 を libsekka 単独で実装するなら変更なし）/ pytest（`e2e/`、隔離 DBus）/ 手動 UAT（実 Hyprland、D-155 / D-156） |
| **Config file** | `libsekka/Cargo.toml`、`e2e/pytest.ini`（どちらも変更不要） |
| **Quick run command** | `(cd libsekka && cargo test)` |
| **Full suite command** | `(cd libsekka && cargo test) && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest)` |
| **Estimated runtime** | ~90 seconds（3層合計。Quick は数秒〜十数秒） |

---

## Sampling Rate

- **After every task commit:** Run `(cd libsekka && cargo test)`
- **After every plan wave:** Run the full suite command
- **Before `/gsd-verify-work`:** Full suite must be green **かつ** COMMIT-04 の手動 UAT の記録があること（D-157: 隔離 DBus E2E の緑だけでは成功基準4を満たさない）
- **Max feedback latency:** 90 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 09-01-T1 | 09-01 | 1 | COMMIT-04（D-156 手順） | — | 実デスクトップ fcitx5 設定を書き換えない | script check | 09-01-PLAN Task 1 `<automated>`（`bash -n uat/*.sh`、setup.sh 実行後に `$HOME/.config/fcitx5` 無変更） | ✅ | ✅ green |
| 09-01-T2 | 09-01 | 1 | COMMIT-02 / COMMIT-04（D-155） | — | N/A | manual | 実機ログ取得（checkpoint）→ Manual-Only 参照 | ✅ `d155-logs/` | ✅ 記録済み |
| 09-01-T3 | 09-01 | 1 | COMMIT-02（D-155 判定） | — | N/A | doc check | 09-01-PLAN Task 3 `<automated>`（`COMMIT-02 判定:` 行） | ✅ `09-D155-LOG.md` | ✅ green |
| 09-02-T1 | 09-02 | 2 | COMMIT-02（D-163） | — | N/A | decision | checkpoint:decision（proceed） | ✅ | ✅ 決定済み |
| 09-02-T2 | 09-02 | 2 | COMMIT-01（D-158） | — | N/A | unit + e2e | `(cd libsekka && cargo test)` / `(cd e2e && pytest test_printable_key_commit.py)` | ✅ | ✅ green |
| 09-02-T3 | 09-02 | 2 | COMMIT-01 / COMMIT-02（D-158 / D-162 / D-164） | — | N/A | unit + ctest + e2e | full suite（`is_printable_ascii_covers_exactly_0x20_to_0x7e`、`test_key_operations.py` NON_CHAR_KEYS） | ✅ | ✅ green |
| 09-03-T1 | 09-03 | 3 | COMMIT-03（D-160 / D-161） | — | N/A | unit | `(cd libsekka && cargo test capi:: context::)` | ✅ | ✅ green |
| 09-03-T2 | 09-03 | 3 | COMMIT-03（D-160 / D-161） | — | N/A | e2e | `(cd e2e && pytest test_backspace_after_conversion.py)` | ✅ | ✅ green |
| 09-04-T1 | 09-04 | 4 | COMMIT-02（D-166 コメント訂正）/ D-165 | — | N/A | full suite + clippy | full suite | ✅ | ✅ green |
| 09-04-T2 | 09-04 | 4 | COMMIT-04（D-156） | — | N/A | manual | 実 Hyprland 目視 UAT（checkpoint）→ Manual-Only 参照 | ✅ `d156-logs/` | ✅ 記録済み |
| 09-04-T3 | 09-04 | 4 | COMMIT-04（D-156 判定） | — | N/A | doc check | 09-04-PLAN Task 3 `<automated>`（`COMMIT-04 判定:` 行） | ✅ `09-D156-UAT.md` | ✅ green |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [x] `libsekka/src/capi.rs` — D-158（印字キーの連結確定）の回帰テストと、意味が変わる既存テストの書き換え（D-164）
- [x] `libsekka/src/capi.rs` / `context.rs` — D-160 / D-161（BS で元のローマ字に戻して1文字削る）と、`confirm()` 経由の確定表示でも元のローマ字が残ることのテスト
- [x] `e2e/test_key_operations.py` / `test_edge_cases.py` / `test_candidate_ui.py` — 該当アサーションの書き換え（D-164）
- [x] `e2e/` — 候補ウインドウ表示中の BS の新しい E2E（既存に同シナリオ無し）
- [x] 実機ログ取得の手順（`--verbose waylandim=5,key_trace=5`、`WAYLAND_DEBUG=1`）の用意（D-155 / D-156）

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| 修正前の症状と原因を実機ログで特定（アプリ × 状態 × キーの行列） | COMMIT-04（D-155） | Wayland 経由の経路（waylandim → 仮想キーボード）は隔離 DBus E2E では通らない（D-157） | 隔離 fcitx5 を実 Hyprland に繋ぎ（D-156）、waylandim デバッグログと `WAYLAND_DEBUG=1` を記録 |
| Enter・Esc・Tab・矢印・Ctrl 系でも確定文字列が消えるか | COMMIT-02（D-163） | 同上。消える場合は checkpoint:decision で止まる | D-155 のログを目視判定 |
| Alacritty（または WezTerm）上で COMMIT-01〜03 の効果を目視確認 | COMMIT-04（D-156） | 成功基準4が実機での目視を要求 | 隔離 fcitx5 起動後に `env -i` でアプリを起動し、打鍵列を再現 |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 90s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** approved 2026-09-27

---

## Validation Audit 2026-09-27

| Metric | Count |
|--------|-------|
| Gaps found | 0 |
| Resolved | 0 |
| Escalated | 0 |

- 3層ゲートを本監査で再実行: `cargo test` 346+19 passed / `ctest` 70/70 / `pytest e2e` 134 passed, 1 xfailed（既存の strict xfail、Phase 03.1 由来）。
- COMMIT-01（D-158）と COMMIT-03（D-160 / D-161）は単体テストと隔離 DBus E2E で自動検証済み。
- COMMIT-02 / COMMIT-04 の実機部分は Wayland 経路が隔離 DBus E2E を通らないため（D-157）Manual-Only のまま。09-UAT.md で2件とも pass（Claude Code チャット入力欄の消失は todo `2026-09-27-claude-code-chat-loses-commit-before-forwarded-key.md` へ切り出し、適用範囲外として受理）。
