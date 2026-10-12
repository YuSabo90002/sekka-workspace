---
phase: "16"
slug: "realtime-guide"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: true) (#2117)
status: validated
nyquist_compliant: false
wave_0_complete: true
created: "2026-10-11"
---

# Phase 16 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.
> 出典: `16-RESEARCH.md` の `## Validation Architecture`。タスク ID はプラン確定後に各プランのタスク番号で埋める（16-NN-MM = `16-NN-PLAN.md` の Task MM）。テスト名は各プランの「Artifacts this phase produces」が正。

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | 3 層: `cargo test`（Rust 単体＋統合）／ `ctest`（GoogleTest。C ABI の契約と、`SekkaState` が呼ぶ C++ のガイド表示の関数 `guideAuxUpText`・`guideTimerDelayUsec`。D-233）／ `pytest`（隔離 DBus E2E） |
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
| 16-01-01、16-01-02 | 01 | 1 | GUIDE-01（`Nihongo`→`[日本語]`、`nihongo`→`[にほんご]`、打鍵・BackSpace で更新、14種で Ctrl-J と一致） | T-16-01-01 | 入力内容をログに出さない（D-102／D-105） | 単体 RED（トレーサー）＋ 単体 PIN ＋ E2E RED（トレーサー） | `(cd libsekka && cargo test guide)`／`(cd e2e && pytest test_realtime_guide.py -k "日本語 or にほんご")` | ✅ | ✅ green |
| 16-01-02、16-02-01、16-02-02 | 01、02 | 1、2 | GUIDE-02（未トリガーで空、29.999秒は出る・30.000秒は出ない、Ctrl-J で延長、C ABI の残り時間は切り上げで窓の外は 0） | T-16-02-02 | NULL 安全・panic を FFI の外へ出さない | 単体 PIN（注入時計）＋ 統合 ＋ ctest | `(cd libsekka && cargo test guide_window)`／`(cd libsekka && cargo test --test realtime_guide)`／`ctest --test-dir fcitx5-sekka/build -R SekkaGuide --output-on-failure` | ✅ | ✅ green |
| 16-02-01、16-02-02、16-01-02 | 01、02 | 1、2 | GUIDE-02（D-230 の各行: 素通し・`/` だけ・選び直し・登録内側・変換の Ctrl-J で延長） | — | N/A | 統合 PIN ＋ E2E（2・3行目は 16-02-02、4行目は 16-01-02） | `(cd libsekka && cargo test --test realtime_guide)` | ✅ | ✅ green |
| 16-01-01、16-02-02、16-03-01 | 01、02、03 | 1〜3 | GUIDE-01／GUIDE-02 の C++ のガイド表示（D-233: auxUp の文字は libsekka の文字列を装飾なしの1片でそのまま、NULL・トリガー前・第1候補の表示中・選び直し中・単語登録中・Ctrl-G とリセットの後は空。消すタイマーの待ち時間は残りミリ秒×1000、窓の外は 0、`INT_MAX` で溢れない。関数は 16-01・16-02 が `sekka.h` に置き、ctest は 16-02、タイマーからの呼び出しは 16-03） | T-16-01-03、T-16-02-02 | 解放は1回だけ・換算で溢れない | ctest PIN（`SekkaGuideTest` の `AuxUpText*`・`TimerDelay*` の4本。入力パネル・event loop・IC の寿命はインスタンスが要るので E2E） | `ctest --test-dir fcitx5-sekka/build -R SekkaGuide --output-on-failure` | ✅ | ✅ green |
| 16-03-01 | 03 | 3 | GUIDE-02（D-229: 実時間31秒、打鍵なしで auxUp が空になる） | T-16-03-01 | IC 破棄後にタイマーのコールバックが触れない | E2E RED（`slow`、1本だけ） | `(cd e2e && pytest test_realtime_guide.py -k 30秒 -m slow -v -rA)` | ✅ | ✅ green |
| 16-02-01、16-02-02 | 02 | 2 | GUIDE-03（Ctrl-G 全状態・reset・FocusOut／IM 切替で止まる。Esc・`q` では止まらない） | T-16-02-01、T-16-02-03 | Ctrl-G の既存の挙動を変えない・フォーカス喪失で確定しない | 統合 RED ＋ E2E | `(cd libsekka && cargo test --test realtime_guide)`／`(cd e2e && pytest test_realtime_guide.py -k "CtrlG or フォーカス or リセット or Escとq")` | ✅ | ✅ green |
| 16-01-02 | 01 | 1 | GUIDE-04（候補表示中・選び直し中は空、登録中は `登録 `、`/` の後ろだけ） | T-16-01-04 | ガイドの計算は何も書き換えない | 単体 PIN ＋ E2E | `(cd libsekka && cargo test guide)`／`(cd e2e && pytest test_realtime_guide.py -k "第1候補の表示中 or 登録 or スラッシュ or Preedit")` | ✅ | ✅ green |
| 16-03-03 | 03 | 3 | GUIDE-05（Ctrl-J の遅延が予算内のまま、打鍵ごとの遅れを計測して記録） | — | N/A | E2E（`slow`＋`fulldict`） | `(cd e2e && pytest test_full_dict_latency.py test_realtime_guide.py -m "slow and fulldict" -v -rA)` | ✅ | ✅ green |
| 16-01-02、16-02-02、16-03-03、16-04-01〜03 | 01〜04 | 1〜4 | TEST-08（3層ゲート全通過、Phase 15 の固定が緑のまま、目視 UAT 記録） | T-16-04-01 | UAT は隔離 fcitx5 だけを実 Hyprland に繋ぐ | gate ＋ 目視 | full suite command ＋ `16-UAT.md`（16-04） | ✅ | ✅ green |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [x] `libsekka/tests/realtime_guide.rs` — C ABI 駆動（GUIDE-02／03 と D-230／D-231 の各行）。`Cargo.toml` の変更は不要
- [x] `libsekka/src/context.rs` の `#[cfg(test)]` — 注入時計の境目・D-232 の条件・14種の等価性
- [x] `fcitx5-sekka/test/guide_test.cpp` ＋ `fcitx5-sekka/test/CMakeLists.txt` への追加 — `sekka.h` 経由の C ABI 契約と、`sekka.h` の inline 関数 `guideAuxUpText`（16-01）・`guideTimerDelayUsec`（16-02）の C++ のガイド表示（D-233）。入力パネルへの `setAuxUp`・event loop のタイマー・IC の寿命は fcitx のインスタンスが要り `sekka.cpp` を `sekka_test` にリンクしないので E2E が固定
- [x] `e2e/test_realtime_guide.py` — GUIDE-01〜05 の E2E（`conftest.py`・`dbus_helpers.py` は変更しない）
- [x] 目視 UAT の記録ファイル（先頭に `status:` を持つ形式）
- Framework install: 不要

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| 実 Hyprland の classicui で auxUp のガイドが見え、30秒で打鍵なしに消え、Ctrl-G・フォーカス移動で消え、単語登録中の表示が崩れない | TEST-08（GUIDE-01〜04） | classicui の実描画（auxUp だけのポップアップ）は DBus では見えない | `16-04-PLAN.md` の確認表 M1〜M8（記録は `16-UAT.md`）。隔離 fcitx5 を実 Hyprland にだけ繋ぐ（v1.2〜v1.4 と同じ手順） |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 30s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** approved 2026-10-12

---

## Validation Audit 2026-10-12

v1.5 マイルストーン監査（`.planning/v1.5-MILESTONE-AUDIT.md`）の Nyquist 未検証を受けた validate-phase。HEAD `a73af26` で `workflow.build_command` の後に3層ゲートを実行し全通過: `cargo test`（lib 452 passed・1 ignored、統合 21＋14＋3＋18）、`ctest` 85/85、`pytest` 230 passed・1 xfailed（Phase 03.1 由来の既知 strict xfail。`slow`・`fulldict` を含み skip なし）。上の表のテストは名前で実在を確認した。
目視の行（TEST-08）は `16-UAT.md`（`status: complete`、M1〜M8 PASS）で済んでいる。GUIDE-05 の計測は本ゲートの `fulldict` 実行に含まれる。

| Metric | Count |
|--------|-------|
| Gaps found | 0 |
| Resolved | 0 |
| Escalated | 0 |
