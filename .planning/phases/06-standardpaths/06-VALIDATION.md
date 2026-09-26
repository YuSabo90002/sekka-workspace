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
| 06-01-T1 | 06-01 | 1 | PATH-01, PATH-02, PATH-04, PATH-07 | T-06-01, T-06-02, T-06-03 | 書き込み可能な候補はローダーへ渡さない／`StandardPaths` の例外を捕捉して候補0件／明示指定は provider を呼ばない | unit（実 `StandardPaths`）+ 既存 E2E | `ctest --test-dir fcitx5-sekka/build --output-on-failure -R 'SekkaDictPathTest\.'`（2本）+ `workflow.test_command` | ❌ W0（`sekkadictpath_test.cpp` を本タスクで新規作成） | ⬜ pending |
| 06-01-T2 | 06-01 | 1 | BUILD-01, BUILD-02 | — | — | source + configure probe | `grep` 群 + 要求版 99.0 の `find_package` probe + ビルドと ctest | ✅ | ⬜ pending |
| 06-02-T1 | 06-02 | 2 | PATH-01, PATH-03 | T-06-01, T-06-02 | CR-01 を候補列全体で固定（ローダー呼び出し記録に書き込み可能パスが無い） | unit（実 `StandardPaths`） | `ctest ... -R 'SekkaDictPathTest\.'`（12本以上） | ✅（06-01 で作成済み） | ⬜ pending |
| 06-02-T2 | 06-02 | 2 | PATH-06 | T-06-05, T-06-06 | 通知本文は接頭辞＋パス／探索場所の要約だけ。探索場所は3件＋件数 | unit（純粋関数） | `ctest ... -R 'SekkaDictPathTest\.'`（22本以上） | ✅ | ⬜ pending |
| 06-02-T3 | 06-02 | 2 | PATH-06 | T-06-05, T-06-06, T-06-07 | 1回の読み込み分を束で重複抑止。1件のキーは v1.0 と同一 | source + i18n + 既存 E2E | `grep` 群 + `msgfmt -c` + `xgettext`/`msgcmp` + `workflow.test_command` | ✅ | ⬜ pending |
| 06-03-T1 | 06-03 | 3 | PATH-01, PATH-05 | T-06-08 | 旧既定値は完全一致だけ読み替え | unit | `ctest ... -R 'SekkaConfigTest\.'`（7本） | ❌ W0（`config_test.cpp` を本タスクで新規作成） | ⬜ pending |
| 06-03-T2 | 06-03 | 3 | PATH-05, PATH-07 | T-06-09, T-06-10 | 読み替えは書き戻さない／入口は `readSekkaConfig()` 1つ | source + i18n + 既存 E2E | `grep` 群 + `awk`（読み替えが `openDictionaries()` より前）+ `msgcmp` + `workflow.test_command` | ✅ | ⬜ pending |
| 06-04-T1 | 06-04 | 4 | USER-01, USER-02 | T-06-02, T-06-11 | `Home is not set` を捕捉／相対 `XDG_DATA_HOME` を拒否 | unit（実 `StandardPaths` + global） | `ctest ... -R 'SekkaUserDictPathTest\.'`（7本）+ ctest 全体 | ✅（06-01 で作成済みのファイルに追加） | ⬜ pending |
| 06-04-T2 | 06-04 | 4 | USER-01, USER-02, USER-03 | T-06-12, T-06-14 | ディレクトリ作成が例外を投げない／旧データを動かさない | source + 既存 E2E | `grep` 群 + `workflow.test_command` | ✅ | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `fcitx5-sekka/test/sekkadictpath_test.cpp`（新規、06-01-T1 が作成）— スイート `SekkaDictPathTest`（PATH-01/02/03/04/06、D-124〜D-127。06-01 で2本、06-02 で20本追加）
- [ ] `fcitx5-sekka/test/CMakeLists.txt` — `sekkadictpath_test.cpp` と `src/sekkadictpath.cpp` の登録（06-01-T1）、`config_test.cpp` の登録（06-03-T1）
- [ ] `fcitx5-sekka/test/config_test.cpp`（新規、06-03-T1 が作成）— スイート `SekkaConfigTest`（PATH-05 / D-121〜D-123 / D-128）
- [ ] USER-01/02 のユーザー辞書既定パスの単体テスト — `sekkadictpath_test.cpp` のスイート `SekkaUserDictPathTest`（06-04-T1。`HOME` のみ設定時に v1.0 と文字列一致、`HOME`/`XDG_DATA_HOME` 両方未設定時に例外で落ちない、本番の global でも一致）
- [ ] 既存 E2E（`e2e/test_config_dictionary_path.py` / `test_dict_error_e2e.py` / `test_dict_error_notification.py` を含む全件）が無改造で緑であることの確認 — 06-01-T1 / 06-02-T3 / 06-03-T2 / 06-04-T2 の `workflow.test_command`

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| fcitx5 < 5.1.13 で configure がエラー停止する | BUILD-02 | ローカルに 5.1.13 未満の fcitx5 が無い | `CMakeLists.txt` の `find_package(Fcitx5Core 5.1.13 REQUIRED)` と理由コメントをレビュー |
| 実 NixOS 環境（`/usr/share` 無し）での変換 | PATH-02 | E2E 化は Phase 7（TEST-01） | 候補列に非標準 prefix だけを持つケースは GTest（`SearchFindsDictionaryOnlyUnderXdgDataDirsPrefix`）で固定 |
| 探索で見つからないときに実 fcitx5 から `Notify` が届く | PATH-06 / D-127 | 本フェーズは既存 E2E ハーネスを変えない（CONTEXT.md: E2E 固定は Phase 7） | 文面の組み立ては `buildMasterDictionaryNotices` の GTest、配線は 06-02-T3 のソース assertion。Phase 7 で `XDG_DATA_DIRS` を空の prefix に向けた E2E を足せる |
| 旧既定値が残った `sekka.conf` で起動すると探索で読まれ `GetConfig` が空欄を返す／設定UIで消去すると探索へ切り替わる | PATH-05 / PATH-07 | 同上 | 読み替えは `SekkaConfigTest`、入口の一本化は 06-03-T2 のソース assertion。Phase 7 の E2E 候補として申し送る |
| fcitx5 5.1.13 未満での configure 失敗 | BUILD-02 | 5.1.13 未満の fcitx5 がローカルに無い | 06-01-T2 が要求版 99.0 の probe で同じ互換判定の機構（版数つきで止まる）を実測する |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 75s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
