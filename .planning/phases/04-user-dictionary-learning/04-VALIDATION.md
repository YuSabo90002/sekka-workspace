---
phase: "4"
slug: "user-dictionary-learning"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-09-26"
---

# Phase 4 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.
> 出典: `04-RESEARCH.md` § Validation Architecture。Per-Task Verification Map は PLAN.md の
> タスクIDが確定してから `/gsd-validate-phase` が埋める（plan-phase は draft を置くだけ）。

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | `cargo test`（Rust 単体）+ `ctest`（C++、CMake 経由）+ `pytest`（Python E2E、`pytest 9.0.2` 確認済み） |
| **Config file** | `.planning/config.json` の `workflow.test_command`（3層を1コマンドで実行） |
| **Quick run command** | `cd libsekka && cargo test` |
| **Full suite command** | `(cd libsekka && cargo test) && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest)` |
| **Estimated runtime** | 未計測 — Wave 0 の最初の実行で計測し、この行を実測値に差し替える |

---

## Sampling Rate

- **After every task commit:** Run `cd libsekka && cargo test`（Rust 側の変更が中心のため最も速いフィードバックループ）
- **After every plan wave:** Run `workflow.test_command`（3層フル）
- **Before `/gsd-verify-work`:** フルスイート緑 + 実機 UAT（Wayland、`fcitx5 -r` を実際に実行）1回
- **Max feedback latency:** quick run の実測値（Wave 0 で確定）

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| TBD — plan-phase seeds this as draft; `/gsd-validate-phase` fills it once PLAN.md task IDs exist | | | | | | | | | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

### 要件 → テスト対応（RESEARCH.md より。タスクIDに割り付ける前の素材）

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| FR-012 | 同時実行下でも選択頻度のインクリメントが失われない（D-103） | unit | `cd libsekka && cargo test record_selection` | ❌ Wave 0 |
| FR-012 | 繰り返し選択した候補が優先表示される（SC1） | unit（既存 `sort_candidates` / `build_candidates` 回帰）+ 実機 UAT 1回 | 既存の `cargo test` 群 + UAT | 既存テストあり / 実機 UAT は新規 |
| FR-013 | `sekka_context_save_dictionaries()` が実際に sled を flush し 0/非0 を正しく返す（D-102） | unit | `cd libsekka && cargo test save_dictionaries` | ❌ Wave 0 |
| FR-013 | graceful 再起動（SIGTERM / `fcitx5 -r`）後も学習が保持される（SC3、D-99/D-100） | e2e | `cd e2e && pytest test_learning_persistence.py -k restart` | ❌ Wave 0（新規ファイル） |
| FR-013 | ユーザー辞書ファイルへ実際に頻度が書かれている（SC2、D-101） | e2e（dump ツール経由）+ cargo test（dump 出力のパース） | `cd e2e && pytest test_learning_persistence.py -k dump` | ❌ Wave 0 |
| FR-013 | SIGKILL での残存状況（記録のみ、合否対象外、D-100） | e2e（記録専用マーカー） | `cd e2e && pytest test_learning_persistence.py -k sigkill` | ❌ Wave 0 |

---

## Wave 0 Requirements

- [ ] `libsekka/src/dictionary/user_dict.rs` のテストモジュールに、並行 `record_selection` の lost update 回帰テストを追加（D-103）
- [ ] `libsekka/src/context.rs` または `capi.rs` のテストに、`save_dictionaries` が辞書の `save()` を呼ぶことを確認するテストを追加（D-102）
- [ ] `e2e/test_learning_persistence.py`（新規）— graceful 再起動2種（SIGTERM / `-r`）・SC2 の dump 検証・SIGKILL 記録専用テスト
- [ ] `e2e/conftest.py` への追加 — `fcitx5_launcher` の `_launch` に `extra_args` パラメータ、`_attach_sekka_session` ヘルパー、`sekka_restart_session_factory` フィクスチャ（D-99）
- [ ] `libsekka/bin/sekka-dict-tool.rs` への `dump` サブコマンド追加（D-101）

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| 候補ウィンドウ上で学習済み候補が実際に上位へ出ること | FR-012（SC1） | 実 Wayland の候補ウィンドウ描画は E2E ハーネスの到達範囲外。D-99 が「自動E2E を本体とし、実GUI UAT を1回加える」と決めている | 隔離 fcitx5 を実 Wayland セッションで起動 → 同じ読みで同じ候補を複数回確定 → 再変換して第1候補が学習済み候補になっていることを目視 |
| `fcitx5 -r` 前後で学習済みの優先順位が保持されること（目視） | FR-013（SC3） | 上に同じ。自動E2E が主、目視は二重確認 | 上記の状態から `fcitx5 -r` → 同じ読みを再変換し第1候補が変わっていないことを目視 |
| D-98 のベースライン実測（現状のまま再起動して学習が残るか） | FR-013 | 実装前の状態を1度だけ測る性質の作業で、恒久的な自動テストにならない。実測前に実装へ入ると何が効いたのか切り分け不能になる（CONTEXT.md § 誤診しやすい点） | 隔離環境で学習 → `fcitx5 -r` → dump もしくは候補順で残存を確認し、結果を PLAN/SUMMARY に記録してから D-98 の①②③を選ぶ |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < quick-run 実測値
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
