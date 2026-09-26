---
phase: "6"
slug: "standardpaths"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: validated
nyquist_compliant: true
wave_0_complete: true
created: "2026-09-26"
validated: "2026-09-27"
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
| 06-01-T1 | 06-01 | 1 | PATH-01, PATH-02, PATH-04, PATH-07 | T-06-01, T-06-02, T-06-03 | 書き込み可能な候補はローダーへ渡さない／`StandardPaths` の例外を捕捉して候補0件／明示指定は provider を呼ばない | unit（実 `StandardPaths`）+ 既存 E2E | `ctest --test-dir fcitx5-sekka/build --output-on-failure -R 'SekkaDictPathTest\.'`（2本）+ `workflow.test_command` | ✅（06-01 で作成） | ✅ green |
| 06-01-T2 | 06-01 | 1 | BUILD-01, BUILD-02 | — | — | source + configure probe | `grep` 群 + 要求版 99.0 の `find_package` probe + ビルドと ctest | ✅ | ✅ green |
| 06-02-T1 | 06-02 | 2 | PATH-01, PATH-03 | T-06-01, T-06-02 | CR-01 を候補列全体で固定（ローダー呼び出し記録に書き込み可能パスが無い） | unit（実 `StandardPaths`） | `ctest ... -R 'SekkaDictPathTest\.'`（12本以上） | ✅（06-01 で作成済み） | ✅ green |
| 06-02-T2 | 06-02 | 2 | PATH-06 | T-06-05, T-06-06 | 通知本文は接頭辞＋パス／探索場所の要約だけ。探索場所は3件＋件数 | unit（純粋関数） | `ctest ... -R 'SekkaDictPathTest\.'`（22本以上） | ✅ | ✅ green |
| 06-02-T3 | 06-02 | 2 | PATH-06 | T-06-05, T-06-06, T-06-07 | 1回の読み込み分を束で重複抑止。1件のキーは v1.0 と同一 | source + i18n + 既存 E2E | `grep` 群 + `msgfmt -c` + `xgettext`/`msgcmp` + `workflow.test_command` | ✅ | ✅ green |
| 06-03-T1 | 06-03 | 3 | PATH-01, PATH-05 | T-06-08 | 旧既定値は完全一致だけ読み替え | unit | `ctest ... -R 'SekkaConfigTest\.'`（7本） | ✅（06-03 で作成） | ✅ green |
| 06-03-T2 | 06-03 | 3 | PATH-05, PATH-07 | T-06-09, T-06-10 | 読み替えは書き戻さない／入口は `readSekkaConfig()` 1つ | source + i18n + 既存 E2E | `grep` 群 + `awk`（読み替えが `openDictionaries()` より前）+ `msgcmp` + `workflow.test_command` | ✅ | ✅ green |
| 06-04-T1 | 06-04 | 4 | USER-01, USER-02 | T-06-02, T-06-11 | `Home is not set` を捕捉／相対 `XDG_DATA_HOME` を拒否 | unit（実 `StandardPaths` + global） | `ctest ... -R 'SekkaUserDictPathTest\.'`（7本）+ ctest 全体 | ✅（06-01 で作成済みのファイルに追加） | ✅ green |
| 06-04-T2 | 06-04 | 4 | USER-01, USER-02, USER-03 | T-06-12, T-06-14 | ディレクトリ作成が例外を投げない／旧データを動かさない | source + 既存 E2E | `grep` 群 + `workflow.test_command` | ✅ | ✅ green |
| 06-05-T1 | 06-05 | 5 | PATH-01, PATH-02 | — | 探索場所の列挙（`searched`）が失敗しても locate 済みの候補を保持する（G-06-1 / 06-REVIEW CR-01） | unit（実 `StandardPaths` + provider 故障注入）+ RED 記録 | `ctest ... -R 'SekkaDictPathTest\.SearchLocationListingFailureKeepsLocatedCandidates'` + `gsd-tools check tdd-red-evidence red-evidence/06-05-task1-red-1.json` | ✅ | ✅ green |
| 06-05-T2 | 06-05 | 5 | PATH-02, PATH-03, PATH-06 | T-06-01 | locate 失敗時は列挙せず即返す（D-35/D-105）／部分失敗後も CR-01 と D-127 の要約通知が効く | unit（characterization）+ 3層ゲート | `ctest ... -R 'SekkaDictPathTest\.(LocateFailureSkipsSearchLocationListing\|SearchLocationListingFailureStillRefusesWritableAndNotifies)'` + `workflow.test_command` | ✅ | ✅ green |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [x] `fcitx5-sekka/test/sekkadictpath_test.cpp`（新規、06-01-T1 が作成）— スイート `SekkaDictPathTest`（PATH-01/02/03/04/06、D-124〜D-127。06-01 で2本、06-02 で20本追加）
- [x] `fcitx5-sekka/test/CMakeLists.txt` — `sekkadictpath_test.cpp` と `src/sekkadictpath.cpp` の登録（06-01-T1）、`config_test.cpp` の登録（06-03-T1）
- [x] `fcitx5-sekka/test/config_test.cpp`（新規、06-03-T1 が作成）— スイート `SekkaConfigTest`（PATH-05 / D-121〜D-123 / D-128）
- [x] USER-01/02 のユーザー辞書既定パスの単体テスト — `sekkadictpath_test.cpp` のスイート `SekkaUserDictPathTest`（06-04-T1。`HOME` のみ設定時に v1.0 と文字列一致、`HOME`/`XDG_DATA_HOME` 両方未設定時に例外で落ちない、本番の global でも一致）
- [x] 既存 E2E（`e2e/test_config_dictionary_path.py` / `test_dict_error_e2e.py` / `test_dict_error_notification.py` を含む全件）が無改造で緑であることの確認 — 06-01-T1 / 06-02-T3 / 06-03-T2 / 06-04-T2 の `workflow.test_command`

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| fcitx5 < 5.1.13 で configure がエラー停止する | BUILD-02 | 5.1.13 未満の fcitx5 がローカルに無い | `CMakeLists.txt` の `find_package(Fcitx5Core 5.1.13 REQUIRED)` と理由コメントをレビュー。06-01-T2 が要求版 99.0 の probe で同じ互換判定の機構（版数つきで止まる）を実測済み |

### 起案時の Manual-Only から自動化へ移った項目（Phase 7 / TEST-01 で E2E 化）

| Behavior | Requirement | 自動テスト |
|----------|-------------|------------|
| 実 NixOS 相当（`/usr/share` 無し、`XDG_DATA_DIRS` の一時 prefix のみ）での変換 | PATH-02 | `e2e/test_dictionary_search.py::test_XDG_DATA_DIRSの一時prefixにだけある辞書で変換できる` |
| 探索で見つからないときに実 fcitx5 から `Notify` が届く | PATH-06 / D-127 | `e2e/test_dictionary_search.py::test_探索で辞書が見つからないとき探した場所を含む通知が届き入力は止まらない` |
| 旧既定値の `sekka.conf` で探索に読み替え、`GetConfig` が空、conf は書き戻さない | PATH-05 / D-122 | `e2e/test_dictionary_search.py::test_旧既定値のDictionaryPathは探索に読み替えられGetConfigは空を返しconfは書き戻されない` |
| 設定で `DictionaryPath` を空にすると再起動なしで探索へ切り替わる | PATH-07 | `e2e/test_dictionary_search.py::test_SetConfigでDictionaryPathを空にすると再起動なしで探索した辞書へ切り替わる` |

（起案時は BUILD-02 の行が重複していたため1行に統合した。）

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 75s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** approved 2026-09-27

---

## Validation Audit 2026-09-27

| Metric | Count |
|--------|-------|
| Gaps found | 0 |
| Resolved | 0 |
| Escalated | 0 |

- 対象: 06-01〜06-05 の全11タスク（起案時の Map に無かった 06-05 の2タスクを追記）、要件12件（PATH-01〜07 / USER-01〜03 / BUILD-01〜02）
- 実測（本監査で再実行）: `cargo test` 319+19 passed / `ctest` 70/70 passed（うち `SekkaDictPathTest` 25・`SekkaUserDictPathTest` 7・`SekkaConfigTest` 7 = 39本）/ `pytest e2e` 125 passed + 1 xfailed（既知・Phase 03.1 由来で本フェーズと無関係）
- Manual-Only は BUILD-02（旧 fcitx5 での configure 失敗）の1件のみ。起案時に Phase 7 へ申し送った4件は `e2e/test_dictionary_search.py` で自動化済み
