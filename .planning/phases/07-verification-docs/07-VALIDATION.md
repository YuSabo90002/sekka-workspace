---
phase: "7"
slug: "verification-docs"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: validated
nyquist_compliant: true
wave_0_complete: true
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
| 07-01-T1（tracer） | 07-01 | 1 | TEST-01, TEST-03 | T-07-01, T-07-02 | 上書き後の `env` そのものを `assert_isolation_invariants` に通してその `env` で起動する。`isolated_env` / `assert_isolation_invariants` の本体は 58e41bb と同一 | e2e + 3層 | `(cd e2e && pytest -v 'test_dictionary_search.py::test_XDG_DATA_DIRSの一時prefixにだけある辞書で変換できる')` → `PASSED` 行を grep。続けて `workflow.test_command` | ✅（`e2e/test_dictionary_search.py`） | ✅ green |
| 07-01-T2 | 07-01 | 1 | TEST-01 | T-07-01, T-07-03 | 許可外キー・隔離 HOME の外への上書きは、`sekka.conf` もログも書く前に AssertionError | e2e | `(cd e2e && pytest -v <test_launcher_env_overrides.py の2本> 'test_dictionary_search.py::test_探索で辞書が見つからないとき探した場所を含む通知が届き入力は止まらない')` → 各 `PASSED` と `--collect-only` の収集 | ✅（`e2e/test_launcher_env_overrides.py`） | ✅ green |
| 07-02-T1 | 07-02 | 2 | TEST-01 | T-07-06 | 旧既定値の読み替えで `sekka.conf` を書き戻さない（起動中・終了後のバイト比較） | e2e | `(cd e2e && pytest -v <D-133 と D-134 の2本のノード ID>)` → 各 `PASSED` | ✅（07-01 が作成） | ✅ green |
| 07-02-T2 | 07-02 | 2 | TEST-01, TEST-03 | T-07-05, T-07-03 | 書き込み可能なユーザー側辞書は CR-01 で拒否し、prefix の辞書へ進む | e2e + 3層 | `(cd e2e && pytest -v test_dictionary_search.py)` → 6本の `PASSED`、`--collect-only`、`workflow.test_command` | ✅ | ✅ green |
| 07-03-T1 | 07-03 | 2 | TEST-02 | T-07-08 | 再起動用フィクスチャは `fcitx5_launcher` へ転送するだけ（門番は1か所） | e2e | `(cd e2e && pytest -v 'test_user_dict_default_path.py::test_XDG_DATA_HOMEの既定パスにユーザー辞書が作られ学習がSIGTERM再起動後も保持される' test_learning_persistence.py)` → `PASSED`、再起動系に SKIPPED/FAILED 無し | ✅（`e2e/test_user_dict_default_path.py`） | ✅ green |
| 07-03-T2 | 07-03 | 2 | TEST-03（D-137 / D-138） | T-07-09 | USER-02 は隔離を破らず GTest で担保 | unit（GTest）+ 3層 | `ctest --test-dir fcitx5-sekka/build -R 'SekkaUserDictPathTest\.(MatchesV1PathWhenXdgDataHomeIsUnset\|GlobalInstanceMatchesV1PathWhenXdgDataHomeIsUnset)$'`、`--collect-only`、`workflow.test_command` | ✅ | ✅ green |
| 07-04-T1 | 07-04 | 1 | DOC-01 | T-07-10, T-07-11 | 0444 の条件を明記し、書き込み権限を足す手順・Nix の導入手順を書かない | grep + manual | 必須語句（日英）・旧パスの不在・設定表の行・節の並び・NixOS の行数を grep | ✅（既存ファイル） | ✅ green |
| 07-04-T2 | 07-04 | 1 | DOC-01 | T-07-10 | 配置手順は `install -D -m 0444`、拒否時は `chmod 444` | grep + manual | libsekka README の1行置換（`git diff --numstat`）、FR-004/005・quickstart・research の必須語句と変更範囲（`git diff -U0` のハンク位置） | ✅（既存ファイル） | ✅ green |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [x] `e2e/conftest.py` — `_write_sekka_conf` の行省略（`OMIT_LINE`）・任意文字列、`fcitx5_launcher` / `sekka_session_factory` の環境変数上書き（07-01 Task 1）、`sekka_restart_session_factory` の同じ拡張（07-03 Task 1）。既存呼び出しの既定挙動は不変（D-130）
- [x] パッケージ相当 prefix を作るフィクスチャ `package_prefix`（D-129、07-01 Task 1）
- [x] `e2e/test_dictionary_search.py` — TEST-01（D-129/D-131/D-132 は 07-01、D-133〜D-135 は 07-02）
- [x] `e2e/test_launcher_env_overrides.py` — 上書きの門番（07-01 Task 2）
- [x] `e2e/test_user_dict_default_path.py` — TEST-02（D-136 / D-137、07-03）

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| README（日英）と spec 文書の説明が探索順・明示指定・0444 の条件を正しく述べている | DOC-01 | 文章の正しさは機械検査しきれない（必須語句の grep は自動で行う） | 該当ファイルの diff をレビューし、D-139〜D-143 の各項目が日英両方に書かれているか確認する（07-UAT Test 1 で pass、2026-09-27） |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 120s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** approved 2026-09-27

---

## Validation Audit 2026-09-27

| Metric | Count |
|--------|-------|
| Gaps found | 0 |
| Resolved | 0 |
| Escalated | 0 |

実行して確認したもの: e2e 16本（`test_dictionary_search.py` 6本、`test_launcher_env_overrides.py`、`test_user_dict_default_path.py`、`test_learning_persistence.py` 7本）すべて PASSED・SKIPPED 無し。ctest `SekkaUserDictPathTest` の2本 Passed。07-04 の `<automated>` grep 4本すべて成功。DOC-01 の文章の正しさ（Manual-Only）は 07-UAT Test 1 で pass。
