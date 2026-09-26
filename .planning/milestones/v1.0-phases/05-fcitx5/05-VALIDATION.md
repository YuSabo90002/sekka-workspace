---
phase: "5"
slug: "fcitx5"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: validated
nyquist_compliant: true
wave_0_complete: true
created: "2026-09-26"
validated: "2026-09-26"
---

# Phase 5 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.
> Seeded by `/gsd-plan-phase 5` from `05-RESEARCH.md` § Validation Architecture.
> Per-Task Verification Map filled by `/gsd-validate-phase 5` after execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.0.2 (`e2e/`) + `cargo test` (`libsekka/`) + ctest (`fcitx5-sekka/build`) |
| **Config file** | `e2e/pytest.ini`; `.planning/config.json` → `workflow.test_command` |
| **Quick run command** | `cd e2e && pytest -k "config or trigger or notif" -v` |
| **Full suite command** | `(cd libsekka && cargo test) && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest)` |
| **Estimated runtime** | quick ~30s; full suite ~80s (measured across the phase's gate runs) |

---

## Sampling Rate

- **After every task commit:** Run `cd e2e && pytest -k "config or trigger or notif" -v`
- **After every plan wave:** Run the full suite command
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 60 seconds for the quick command

---

## Per-Task Verification Map

| Plan | Tasks | Requirement(s) | Automated Command | Status |
|------|-------|----------------|-------------------|--------|
| 05-01 | 3 | FR-007 | `pytest e2e/test_config_trigger_key.py -v` (6) + `cargo test` (capi.rs `sekka_context_trigger` unit tests) | ✅ green |
| 05-02 | 2 | FR-004, FR-008 | `pytest e2e/test_addon_registration.py e2e/test_config_dictionary_path.py -v` (5 + 4) | ✅ green |
| 05-03 | 2 | FR-006 | `ctest --test-dir fcitx5-sekka/build -R SekkaCandidateList` (5) + `pytest e2e/test_candidate_ui.py -v` (4) | ✅ green |
| 05-04 | 2 | FR-008 / SC-006 | `pytest e2e/test_startup_timing.py -v` (3) | ✅ green |
| 05-05 | 2 | FR-009 | `pytest e2e/test_dict_error_notification.py -v` (6) | ✅ green |
| 05-06 | 3 | FR-004/006/007/008/009 (docs 5層同期) | doc-only grep assertions in the plan's `<verify>` + `cargo test` / `cargo clippy -- -D warnings` / `cargo fmt --check` | ✅ green |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

### Requirement → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists |
|--------|----------|-----------|-------------------|-------------|
| FR-004 | `GetConfig`/`SetConfig` で辞書パスを変更でき、再起動なしに反映 | e2e | `pytest e2e/test_config_dictionary_path.py -v` | ✅ |
| FR-006 | `InputContext1` シグナル (`UpdateFormattedPreedit` / `UpdateClientSideUI`) でプリエディット・候補が標準 API 経由で更新される | e2e (automated side) + manual-only UAT (D-117) | `pytest e2e/test_candidate_ui.py -v` | ✅ |
| FR-007 | `SetConfig` でトリガーキー変更 → 新キーで変換し、旧 Ctrl-J では変換しない | e2e | `pytest e2e/test_config_trigger_key.py -v` | ✅ |
| FR-008 | `AvailableInputMethods` の `sekka` 行の Configurable が `True`、`GetAddonsV2` の依存配列に core が現れる | e2e | `pytest e2e/test_addon_registration.py -v` | ✅ |
| FR-009 | 辞書ロード失敗時に `org.freedesktop.Notifications.Notify` が呼ばれる | e2e (fake daemon) | `pytest e2e/test_dict_error_notification.py -v` | ✅ |
| SC-006 | sekka 有効/無効での起動時間差、および初回アクティベート時間 (D-118 / D-119) | e2e (record + difference assert) | `pytest e2e/test_startup_timing.py -v` | ✅ |
| D-115 / D-116 | 候補ラベルの非数字化・クリック確定 `select()` の実装 | unit (ctest) + e2e | `ctest --test-dir fcitx5-sekka/build -R SekkaCandidateList` | ✅ |

---

## Wave 0 Requirements

- [x] `e2e/test_config_dictionary_path.py` — FR-004（`GetConfig`/`SetConfig` round-trip；辞書パス変更が再起動なしで反映）— 05-02
- [x] `e2e/test_config_trigger_key.py` — FR-007（トリガーキー変更、D-109 の次候補キー追従を含む）— 05-01
- [x] `e2e/test_addon_registration.py` — FR-008（`AvailableInputMethods` / `GetAddonsV2` の Configurable + Dependencies）— 05-02
- [x] `e2e/test_dict_error_notification.py` — FR-009 / D-105（jeepney による偽 `org.freedesktop.Notifications` デーモン）— 05-05、code-review 修正で2本追加
- [x] `e2e/test_startup_timing.py` — SC-006 / D-118 / D-119（sekka あり/なしの起動時間差）— 05-04
- [x] `e2e/test_candidate_ui.py` — FR-006 自動側（`InputContext1` シグナル観測、`e2e/dbus_helpers.py` の filter を再利用）— 05-03
- [x] `fcitx5-sekka/test/candidate_list_test.cpp` — `SekkaCandidateList::select()` の unit test（D-116）— 05-03、TDD（RED→GREEN）
- [x] Framework install: **不要** — devShell が jeepney / pytest / ctest を提供済み

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Status |
|----------|-------------|------------|--------|
| 候補ウィンドウ・プリエディットがデスクトップテーマに従い、他の fcitx5 入力メソッドと同じ操作感になっている | FR-006 / SC-005 | テーマ適合と「他IMEと同じ操作感」は、どの D-Bus シグナルでも assert できない視覚判断。D-117 は自動側を主とし、実 Wayland の目視を1回だけ加えると定めている | ✅ 実施済み（2026-09-26）。隔離HOME＋servicedirなしの専用 dbus-daemon＋実Waylandコンポジタのみに接続した環境で人間が目視し pass。`05-06-SUMMARY.md` / `05-UAT.md` に記録 |
| 実 `fcitx5-configtool` の入力メソッド選択画面に Sekka が表示され、追加・切り替えができる | FR-008 | configtool の GUI 描画・クリック操作は D-Bus 面の実測からは見えない（`05-VERIFICATION.md` が `human_verification` として切り出した） | ✅ 実施済み（2026-09-26）。隔離環境で configtool 5.1.13 を起動し人間が目視し pass。`05-UAT.md` テスト1 |

### 自動化できていない残件（正直な記録）

- **辞書エラー通知の描画は「再生方式」で確認した。** 隔離バスに `org.freedesktop.Notifications` の持ち主が存在せず（このマシンの通知デーモンは AGS/astal の `notifd` で実セッションバス専用、独立デーモンのバイナリは未インストール）、隔離 fcitx5 を実バスへ向けるのは 2026-09-19 の activation 事故経路を再現するため採らなかった。05-05 が偽デーモンで実測した `Notify` 引数とバイト同一の引数を実セッションバスへ送り、実デーモンの描画のみを確認している。**fcitx5 自身がその場で発火した証明ではない。**
- **候補ウィンドウのページング（10件超）は未観測。** ミニ辞書 `e2e/fixtures/learning-dict.skk` では `Kanji` の候補が7件しかなく、1ページ10件の境界に届かない。ページングもレイアウトも Deferred であり合否には影響しないが、「確認済み」ではない。
- **クリック確定の再入シナリオに回帰テストが無い（IN-01、Info、open）。** `fcitx5-sekka/test/candidate_list_test.cpp` のクリック確定テストは「コールバックが候補リスト自身を破棄・差し替える」状況を踏んでいない。`SekkaCandidateList::selectAt()` の安全性はコードレビューで3回とも健全と判断されたが、回帰テストでは守られていない。`--all` スコープでの `/gsd-code-review 05 --fix` か、別途テスト追加で閉じられる。

---

## Validation Audit 2026-09-26

| Metric | Count |
|--------|-------|
| Requirements audited | 7 |
| COVERED | 7 |
| PARTIAL | 0 |
| MISSING | 0 |
| Gaps found | 0 |
| Resolved | 0（ギャップなし。auditor の起動不要） |
| Escalated | 0 |

**実測（監査時に実行）:** `pytest e2e/{test_config_dictionary_path,test_config_trigger_key,test_addon_registration,test_dict_error_notification,test_startup_timing,test_candidate_ui}.py` → **28 passed**。`ctest -R SekkaCandidateList` → **5/5 passed**。フルスイート（直前の regression gate）→ cargo 319+19 / ctest 31/31 / pytest 116 passed + 1 xfailed。

その1件の xfail（`test_脱落_Henkaでは変換が上位5件に含まれる`）は Phase 03.1 で人間が `proceed` を選んで受理した意図的な strict xfail であり、赤いまま残すことが設計。解消された瞬間に XPASS で検知できる。

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references（Wave 0 の7件すべて実装・green）
- [x] No watch-mode flags（`normalize-test-command` 経由で one-shot 化、`test_gate_timeout` で bound）
- [x] Feedback latency < 60s（quick ~30s、full ~80s）
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** validated 2026-09-26 — 全7要件が自動検証で COVERED。manual-only 2件はいずれも実施済み。未自動化の残件3点は上記に明記。
