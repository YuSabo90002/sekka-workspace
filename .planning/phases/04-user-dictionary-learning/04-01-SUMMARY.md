---
phase: 04-user-dictionary-learning
plan: 01
subsystem: testing
tags: [e2e, pytest, sled, fcitx5, user-dict, persistence, d-98]

# Dependency graph
requires:
  - phase: 03-search-quality-and-fixes
    provides: 既存の隔離E2Eハーネス（`fcitx5_launcher` / `sekka_session_factory` / `_terminate_process` / DBusヘルパー）
provides:
  - 再起動をまたぐ学習検証の土台（`sekka_restart_session_factory` / `_attach_sekka_session` / `learning_dict_db` / `record_only` マーカー）
  - D-98ベースラインの実測記録（SIGTERM再起動・`fcitx5 -r`置き換えの両経路とも実装前の状態で学習が残存することを確認）
  - D-98の保存タイミング決定（② `SekkaEngine::save()` フックのみ）と、その根拠・04-04が実装すべき変更点を記した `04-SAVE-TIMING.md`
affects: [04-02-user-dictionary-persistence, 04-03-dump-and-observability, 04-04-save-hook-wiring, 04-05-docs-and-concerns]

# Actuals (#2632)
actuals:
  tokens: 6373
  tasks: 2
  commits: 2

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "再起動E2E: 同一 `user_dict_path` を2回のフィクスチャ呼び出しに渡すことで再起動を表現し、`wait_for_exit` で旧プロセスの完全終了を待ってから次を起動する"
    - "record_only pytestマーカー: 合否判定に含めない実測専用テスト（D-87/D-100）を明示的に隔離する"

key-files:
  created:
    - e2e/fixtures/learning-dict.skk
    - e2e/test_learning_persistence.py
    - .planning/phases/04-user-dictionary-learning/04-SAVE-TIMING.md
  modified:
    - e2e/conftest.py
    - e2e/pytest.ini

key-decisions:
  - "D-98 保存タイミングは②（`SekkaEngine::save()` フックのみ）。sledの既定 `flush_every_ms=500ms` とDrop時フラッシュ、および `reloadDictionaries()` の `Arc` Drop経由の保存経路がすでに構造的に永続化を保証しているため、③のリロード直前明示保存は新しい保証を追加せず、①の確定毎同期flushはD-35/D-102のno-block prohibitionと衝突する"
  - "D-98ベースラインはSIGTERM・replaceの両経路とも学習が残存（実装ゼロの状態）。この結果が①③を積極的に要求しないという判断の一次根拠になった"

patterns-established:
  - "実装前ベースライン測定パターン: `libsekka/`/`fcitx5-sekka/` を1行も触らずにE2Eだけで既存挙動を実測し、決定をその実測の後ろに置く（`git diff --name-only <base>..HEAD -- libsekka fcitx5-sekka` が空であることを機械的に証明する）"

requirements-completed: [FR-013]

coverage:
  - id: D1
    description: "再起動E2Eの土台（extra_args/log_name/_attach_sekka_session/sekka_restart_session_factory/learning_dict_db/record_onlyマーカー/learning-dict.skk）が既存フィクスチャの前提を壊さずに動く"
    requirement: "FR-013"
    verification:
      - kind: e2e
        ref: "e2e/conftest.py ソース assertion群（1テスト1起動ガード残存・起動argv非二重化・_wait_for_fcitx5_name呼び出し1箇所）"
        status: pass
      - kind: e2e
        ref: "pytest -m 'not fulldict' (71 passed, 退行なし)"
        status: pass
    human_judgment: false
  - id: D2
    description: "D-98ベースライン: SIGTERM再起動経路とfcitx5 -r置き換え経路それぞれで、実装前の状態における学習残存を実測・記録した"
    requirement: "FR-013"
    verification:
      - kind: e2e
        ref: "e2e/test_learning_persistence.py::test_ベースライン_SIGTERM再起動後の学習の残存を記録する, ::test_ベースライン_fcitx5_rによる置き換え後の学習の残存を記録する (pytest -k 'ベースライン' 2 passed)"
        status: pass
    human_judgment: false
  - id: D3
    description: "実装前の測定であることの証明: このプランで libsekka/ と fcitx5-sekka/ を1行も変更していない"
    requirement: "FR-013"
    verification:
      - kind: other
        ref: "git diff --name-only 66376b4..HEAD -- libsekka fcitx5-sekka (空)"
        status: pass
    human_judgment: false
  - id: D4
    description: "D-98の①②③をユーザーが実測結果とRESEARCHの根拠を踏まえて②に決定し、04-SAVE-TIMING.mdに機械可読な形（選択: ②）で記録した"
    requirement: "FR-013"
    verification:
      - kind: other
        ref: ".planning/phases/04-user-dictionary-learning/04-SAVE-TIMING.md の '選択: ②' 行 + grep検証"
        status: pass
    human_judgment: true
    rationale: "CONTEXT.mdがdiscussで先に決めなかったのはユーザーの明示的判断と記録しており、①②③の選択自体が人間の意思決定である。テストで自動選定できる性質のものではない"

# Metrics
duration: 10 min (継続実行分。Task 1 は別セッションの前段エグゼキュータが実行済み)
completed: 2026-09-26
status: complete
---

# Phase 4 Plan 1: 再起動E2Eの土台とD-98ベースライン・保存タイミング決定 Summary

**再起動をまたぐ学習検証の土台を実装ゼロで構築し、D-98ベースラインを実測したうえで、保存タイミングを②（`SekkaEngine::save()` フックのみ）にユーザーが決定した**

## Performance

- **Duration:** 継続実行分（Task 2 + wrap-up）で約10分。Task 1（再起動E2Eの土台構築とベースライン実測）は前段のエグゼキュータが別セッションで実行済み（commit `74ce805`）
- **Task 1 commit:** 2026-09-26T06:58:21+09:00
- **Task 2 commit（本セッション）:** 2026-09-26T07:08:21+09:00
- **Tasks:** 2/2 完了
- **Files modified:** 5（`e2e/conftest.py`, `e2e/pytest.ini`, `e2e/fixtures/learning-dict.skk`, `e2e/test_learning_persistence.py`, `.planning/phases/04-user-dictionary-learning/04-SAVE-TIMING.md`）

## Accomplishments
- 再起動E2Eの土台（`_attach_sekka_session` ヘルパー切り出し、`sekka_restart_session_factory`、`learning_dict_db`、`_launch` への `extra_args`/`log_name`、`record_only` マーカー）を `e2e/` 配下だけの変更で実装した
- D-98ベースラインをSIGTERM再起動経路・`fcitx5 -r` 置き換え経路の両方で実測し、実装ゼロの状態で両経路とも学習が残存することを確認した
- D-98の保存タイミングを、実測結果とRESEARCHのソース読了による構造的根拠（`Arc` の所有権グラフ）に基づいてユーザーが②に決定し、`04-SAVE-TIMING.md` に機械可読な形で記録した

## Task Commits

Each task was committed atomically:

1. **Task 1: 隔離fcitx5を2回起動して「現状のまま学習が残るか」を1本の経路で実測する（D-98/D-99）** - `74ce805` (feat) — 前段エグゼキュータが別セッションで実行
2. **Task 2: 実測結果を見てD-98の保存タイミング（①②③）を選ぶ** - `0c7507f` (docs)

_Note: Task 2 は `checkpoint:decision` タスクで、人間の決定（②）を待って本セッションで実行した。_

## D-98ベースライン実測（Task 1の出力から逐語転記）

```
[D-98ベースライン] 経路=SIGTERM 再起動後の第1候補=幹事 学習残存=あり 候補列=幹事,漢字,感,かんじ,カンジ,Ｋａｎｊｉ
[D-98ベースライン] 経路=replace 再起動後の第1候補=幹事 学習残存=あり 候補列=幹事,漢字,感,かんじ,カンジ,Ｋａｎｊｉ
```

## D-98の保存タイミング決定

`04-SAVE-TIMING.md` の先頭行: **`選択: ②`**（`SekkaEngine::save()` フックのみ override する）

決定の根拠（`04-SAVE-TIMING.md` に全文記録、ソース行番号を検証済み）:
- sledの既定 `flush_every_ms: Some(500)`（`sled-0.34.7/src/config.rs:238`）と `Db` のDrop時フラッシュが、`UserDict::open` が素の `sled::open(&path)`（`libsekka/src/dictionary/user_dict.rs:43`）を呼ぶことで常時効いている
- `SekkaEngine::reloadDictionaries()`（`fcitx5-sekka/src/sekka.cpp:242-267`）が全ICの `Arc` クローンを外し、`closeDictionaries()` → `sekka_free_dictionary` → `drop(Box::from_raw(dict))`（`libsekka/src/capi.rs:659-666`）で最後の `Arc<UserDict>` を落とすため、③が守る「辞書リロード直前の保存」はすでに `Arc` Drop経由で構造的に保証されている
- `UserDict::save()`（`libsekka/src/dictionary/user_dict.rs:64`、中身は `self.db.flush()`）はすでに存在し、Phase 4に欠けているのは配線（`Dictionary::save()` トレイトメソッド、`SekkaContext::save_dictionaries()`、`sekka_context_save_dictionaries()` の実効化 — スタブは `libsekka/src/capi.rs:887`）だけ
- ①（確定毎同期flush）は04-02のno-block prohibition（D-35/D-102）と衝突するため不採用

## Files Created/Modified
- `e2e/conftest.py` - `_launch` へ `extra_args`/`log_name` 追加、`_attach_sekka_session` ヘルパー切り出し、`sekka_restart_session_factory`・`learning_dict_db` フィクスチャ新設
- `e2e/pytest.ini` - `record_only` マーカー追加
- `e2e/fixtures/learning-dict.skk` - 学習検証専用ミニ辞書（新規）
- `e2e/test_learning_persistence.py` - D-98ベースライン実測テスト2本（新規）
- `.planning/phases/04-user-dictionary-learning/04-SAVE-TIMING.md` - D-98の②決定と根拠・実測転記・04-04向け変更点（新規）

## Decisions Made
- D-98の保存タイミングを②に決定（上記「D-98の保存タイミング決定」参照）。RESEARCHのPrimary recommendationは③だったが、ユーザーが実測とソース読了の構造的根拠を踏まえて②を選択し、プランナー・エグゼキュータはこの選択を上書きしていない

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
None.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- `04-SAVE-TIMING.md` の `選択: ②` 行が確定し、後続プラン（とくに04-04 Task 1）がこれを読んで分岐できる状態
- `libsekka/` と `fcitx5-sekka/` は本プランで1行も変更していない（`git diff --name-only 66376b4..HEAD -- libsekka fcitx5-sekka` が空であることを確認済み）ため、04-02以降は実装前のクリーンな状態から着手できる
- 既存E2Eスイート（`pytest -m "not fulldict"`）に退行なし

## Self-Check: PASSED

- `[ -f e2e/fixtures/learning-dict.skk ]` → FOUND
- `[ -f e2e/test_learning_persistence.py ]` → FOUND
- `[ -f .planning/phases/04-user-dictionary-learning/04-SAVE-TIMING.md ]` → FOUND
- `git log --oneline --all | grep -q 74ce805` → FOUND
- `git log --oneline --all | grep -q 0c7507f` → FOUND
- `04-SAVE-TIMING.md` の `選択: ②` 行を再検証（`grep -cE '^選択: [①②③]$'` = 1） → PASS
- `git diff --name-only 66376b4..HEAD -- libsekka fcitx5-sekka` → 空 → PASS

---
*Phase: 04-user-dictionary-learning*
*Completed: 2026-09-26*
