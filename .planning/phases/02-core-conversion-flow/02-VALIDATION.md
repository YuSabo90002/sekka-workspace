---
phase: "02"
slug: "core-conversion-flow"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: validated
nyquist_compliant: true
wave_0_complete: true
created: "2026-09-22"
validated: "2026-09-23"
---

# Phase 02 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.
> Seeded by `/gsd-plan-phase 2` from `02-RESEARCH.md` § Validation Architecture.
> Audited and closed by `/gsd-validate-phase 2` on 2026-09-23 against HEAD `6a14f63`.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.0.2（Wave 1 で導入。`e2e/` 配下。既存の `cargo test` / `ctest` とは独立した第3層） |
| **Config file** | `e2e/pytest.ini`（`[pytest]`、マーカー `e2e` / `slow` 宣言、`addopts = -ra`。watch モードのフラグなし） |
| **Quick run command** | `direnv exec . pytest e2e/test_uppercase_patterns.py -x` |
| **Full suite command** | `direnv exec . pytest e2e/ -v` |
| **Measured runtime** | **25.7秒 / 66テスト**（実測）。テストごとに dbus-daemon + fcitx5 を起こし直すため起動待ちが支配的 |
| **Dependency provenance** | `flake.nix` の `nativeBuildInputs` に `(python3.withPackages (ps: with ps; [ jeepney pytest ]))` と `dbus`。後者は WR-01 で追加され、`dbus-daemon` が devShell 内で完結する（それ以前は NixOS のシステム PATH から拾っていた） |

---

## Sampling Rate

- **After every task commit:** Run 該当する `e2e/test_*.py` 1本のみ（例 `direnv exec . pytest e2e/test_key_operations.py -x`）
- **After every plan wave:** Run `direnv exec . pytest e2e/ -v` ＋ 既存の `cd libsekka && cargo test` ＋ `ctest --test-dir fcitx5-sekka/build --output-on-failure`（回帰確認）
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** **11.5秒**（実測。最も重い単一ファイル `e2e/test_key_operations.py` の 37テスト。最軽量は `test_isolation_invariants.py` の 0.13秒 — fcitx5 を起こさないため）

---

## Per-Task Verification Map

Wave 0（＝実行時の Wave 1〜2）で作られたハーネス資産と、Wave 3 で載ったテストの実体を突き合わせて確定。
すべて 2026-09-23 に実測して green を確認している。

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| T-02-03-02 | 02-03 | 2 | — | T-02-01 | fixture 先頭で D-46 の隔離不変条件を assert し、1つでも崩れたら fcitx5 を起こさずに失敗する | integration | `direnv exec . pytest e2e/test_isolation_invariants.py -x` | ✅ | ✅ green (10 passed, 0.13s) |
| T-02-06-01 / T-02-06-02 | 02-06（+02-02 が実行環境、02-03 がハーネス） | 3 | FR-001 | — | N/A | E2E | `direnv exec . pytest e2e/test_uppercase_patterns.py e2e/test_symbol_number.py e2e/test_edge_cases.py -x` | ✅ | ✅ green (17 passed, 5.14s) |
| T-02-04-01 | 02-04（+02-03 がハーネス） | 3 | FR-002 | — | N/A | E2E | `direnv exec . pytest e2e/test_uppercase_patterns.py -x` | ✅ | ✅ green (6 passed, 1.89s) |
| T-02-05-01 / T-02-05-02 | 02-05 | 3 | FR-003 | T-02-05-02 | 確定した語が `CommitString` で2度届かない（単一フラッシュ点を出現回数で直接観測） | E2E | `direnv exec . pytest e2e/test_key_operations.py -x` | ✅ | ✅ green (37 passed, 11.46s) |
| T-02-01-02 / T-02-04-01 | 02-01（回帰テスト）+ 02-04（E2E 経路） | 1, 3 | FR-014 | — | N/A | unit + E2E | `cd libsekka && cargo test` ＋ `direnv exec . pytest e2e/test_uppercase_patterns.py -x` | ✅ | ✅ green (227 passed / 6 passed) |
| T-02-07-02 | 02-07 | 4 | FR-001, FR-002, FR-003, FR-014 | T-02-07-01 | 同一ビルドに対する3層連続実行。`sekka_addon_fresh` が `sekka.so` の mtime 鮮度も検査 | phase gate | `cargo test` → `ctest` → `pytest e2e/` を再ビルド後に連続実行 | ✅ | ✅ green (218+9 / 18/18 / 66) |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

**ギャップ分析の結果: MISSING 0件 / PARTIAL 0件。** 全要件が自動検証を持ち、監査時点で緑。
`gsd-nyquist-auditor` の spawn は不要だった（ワークフロー §3「No gaps → skip to Step 6」）。

---

## Wave 0 Requirements

すべて Wave 1〜2（02-02 / 02-03）で充足済み。

- [x] `e2e/conftest.py` — 隔離 dbus-daemon・fcitx5 起動・jeepney 接続の fixture 本体
- [x] `e2e/dbus_helpers.py` — `DBusAddress` 定義、`MatchRule` 構築、シグナル待受 DSL
- [x] `e2e/fixtures/mini-dict.skk` — D-52 のミニ辞書ソース
- [x] `flake.nix` の `nativeBuildInputs` に `(python3.withPackages (ps: with ps; [ jeepney pytest ]))` を追加
- [x] `e2e/pytest.ini`
- [x] `libsekka/bin/sekka-dict-tool` の release build が最新かを fixture で確認するロジック
      — `conftest.py` の `mini_dict_db` が毎回 `cargo build --release --bin sekka-dict-tool` を通し、
      `sekka_addon_fresh` が `.sekka-prefix/lib64/fcitx5/sekka.so` の mtime を全ソースと比較する

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| 候補ウィンドウの見え方（D-16 / D-17）、フォーカス移動時の非コミット（D-14 / D-15） | FR-003 | ヘッドレス DBus 経路では観測できない。D-44 のとおり Phase 01.2 で実機 VERIFIED 済みで、`fcitx5-sekka/test/focus_policy_test.cpp` の GoogleTest 3件が構造を固定している | 本フェーズでは再検証しない（`01.2-VERIFICATION.md` SC3 / SC4 を根拠とする） |

これは計画時から意図された唯一の manual-only 項目であり、監査で新たに manual-only へ落とした項目はない。

---

## Validation Audit 2026-09-23

| Metric | Count |
|--------|-------|
| Gaps found | 0 |
| Resolved | 0 |
| Escalated | 0 |

監査方法: `02-01〜02-07` の PLAN / SUMMARY から要件→タスク対応を再構成し、`e2e/` の実テストファイル
（7本・66テスト）と突き合わせたうえで、要件ごとにテストスライスを**実際に実行**して green を確認した。
ファイル名の一致だけで COVERED と判定していない。

生成したテストファイルはない（ギャップが0件だったため）。

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags（`e2e/pytest.ini` の `addopts` は `-ra` のみ。`--looponfail` / `-f` 系は grep 0件）
- [x] Feedback latency < 12s（実測 11.5秒、full suite 25.7秒）
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** verified 2026-09-23
