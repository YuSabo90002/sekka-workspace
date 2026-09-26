---
phase: 04-user-dictionary-learning
plan: 03
subsystem: dictionary
tags: [rust, cli, sled, pytest, e2e, user-dict, dump, d-101, d-33]

# Dependency graph
requires:
  - phase: 04-user-dictionary-learning (plan 01)
    provides: 再起動E2Eの土台（sekka_restart_session_factory / learning_dict_db / _attach_sekka_session / _terminate_process）
  - phase: 04-user-dictionary-learning (plan 02)
    provides: UserDict::record_selectionのCAS原子化とDictionary::save()の実効化（このプランの前提ではないが同フェーズの並行作業）
provides:
  - "sekka-dict-tool dump <ユーザー辞書パス> — 読み取り専用でユーザー辞書の全エントリをタブ区切り3列（読み・語・頻度）で出す（D-101）"
  - "sekka_dict_tool フィクスチャ（e2e/conftest.py） — sekka-dict-toolをビルドしてバイナリパスを返す"
  - "SC2のファイルレベル検証（test_学習した頻度がユーザー辞書ファイルの中身として残る） — 候補順による間接論法ではなく、fcitx5終了後のuser-dict.dbを直接開いて確認する"
  - "D-33の記録形（送りあり kanJi → かんj/感）の目視確認手段"
  - "dump のロック競合診断（test_fcitx5起動中のダンプはロック競合で失敗する、record_only）"
affects: [04-04-save-hook-wiring, 04-05-docs-and-concerns]

# Actuals (#2632)
actuals:
  tokens: 4008
  tasks: 2
  commits: 3

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "dumpサブコマンド: match args[1]への1アーム追加という既存のconvertサブコマンドと同じ構造（libsekka/bin/sekka-dict-tool.rsのCLI分岐パターン）"
    - "整形ロジックの関数分離: main本体に直接書かず fn dump / fn format_dump_line に切り出し、#[cfg(test)]から直接検証できるようにする（バイナリクレートでのユニットテスト容易化パターン）"
    - "pytestのカスタムmarkerでキーワード選択を可能にする: -k による部分実行のために日本語マーカー（ダンプ）をpytest.iniへ登録する"

key-files:
  created: []
  modified:
    - libsekka/bin/sekka-dict-tool.rs
    - e2e/conftest.py
    - e2e/test_learning_persistence.py
    - e2e/pytest.ini

key-decisions:
  - "-k \"ダンプ\" が2 passedで終わるという計画の検証コマンドを、テスト関数名のリネーム（別の acceptance_criteria が要求する逐語一致を破る）ではなく、pytest.iniへの `ダンプ` マーカー新設＋両テストへの付与で満たした。関数名の逐語一致（grep -qF）とキーワード実行可能性の両方を同時に満たす唯一の非破壊的な手段"
  - "dump()内でUserDict::openの失敗時はprocess::exitで直接終了し、prefix_searchの失敗のみをResultで呼び出し元へ返す設計にした。理由: fcitx5使用中の可能性を示す補足メッセージはopen失敗（ロック競合）のときだけ出すべきで、prefix_search失敗（デシリアライズ等の別原因）に同じ補足を出すと誤診断を招く"

patterns-established:
  - "dumpは読み取り専用検証ツール: UserDict::openとDictionary::prefix_search以外のAPIを呼ばず、単体テストで呼び出し前後のprefix_search結果の一致を直接固定する"

requirements-completed: []

coverage:
  - id: D1
    description: "sekka-dict-tool dump <path> が読み取り専用でユーザー辞書の全エントリをタブ区切り3列（読み・語・頻度）で標準出力へ出す。パス省略・存在しないパス・ロック競合は非0で終了し、--helpにdumpが載る"
    requirement: "FR-013"
    verification:
      - kind: unit
        ref: "libsekka/bin/sekka-dict-tool.rs#format_dump_lineは読みと語と頻度をタブ区切りで並べる"
        status: pass
      - kind: unit
        ref: "libsekka/bin/sekka-dict-tool.rs#dumpは書き込みをせずに全エントリを走査できる"
        status: pass
      - kind: other
        ref: "cargo test --bin sekka-dict-tool (19 passed; 0 failed)、cargo clippy -- -D warnings / cargo fmt --check（無警告）、リリースビルドでの空ユーザー辞書dump（rc=0）・--help grep・パス省略dump（rc=1）の実行確認"
        status: pass
    human_judgment: false
  - id: D2
    description: "SC2をファイルの中身として立証する: fcitx5をSIGTERM完全終了させたあとのdumpで (かんじ,幹事,3) と (かんj,感,1) の2行が現れ、学習していない読みは混ざらない（D-40の疎オーバーレイ保持）。D-33の送りあり記録形（kanJi→かんj/感）も同時に目視確認できる"
    requirement: "FR-013"
    verification:
      - kind: e2e
        ref: "e2e/test_learning_persistence.py::test_学習した頻度がユーザー辞書ファイルの中身として残る (pytest -k \"ダンプ\" 内、pass)"
        status: pass
    human_judgment: false
  - id: D3
    description: "dumpはfcitx5起動中（ユーザー辞書を保持中）はsledの排他ロック競合で失敗し、標準エラーにfcitx5使用中の可能性を示す補足メッセージが出る（合否には含めない診断確認）"
    requirement: "FR-013"
    verification:
      - kind: e2e
        ref: "e2e/test_learning_persistence.py::test_fcitx5起動中のダンプはロック競合で失敗する (record_only, pass)"
        status: pass
    human_judgment: false
  - id: D4
    description: "既存E2Eスイート（fulldict除外）とRustユニットテストに退行が無い"
    requirement: "FR-013"
    verification:
      - kind: e2e
        ref: "pytest -m \"not fulldict\" (73 passed, 0 failed)"
        status: pass
      - kind: other
        ref: "フルビルド（cargo cinstall → cmake → cmake --install）成功"
        status: pass
    human_judgment: false

# Metrics
duration: single-session
completed: 2026-09-26
status: complete
---

# Phase 4 Plan 3: sekka-dict-tool dumpサブコマンドとSC2のファイルレベル検証 Summary

**`sekka-dict-tool` に読み取り専用の `dump` サブコマンドを追加し、fcitx5を完全終了させたあとの `user-dict.db` を直接開いて「かんじ→幹事→3」「かんj→感→1」の2行をファイルの中身として確認するE2Eを書いた**

## Performance

- **Duration:** single-session
- **Tasks:** 2/2 完了
- **Files modified:** 4（`libsekka/bin/sekka-dict-tool.rs`, `e2e/conftest.py`, `e2e/test_learning_persistence.py`, `e2e/pytest.ini`）

## Accomplishments
- `sekka-dict-tool` に `dump <ユーザー辞書パス>` サブコマンドを追加した（D-101）。`fn dump` / `fn format_dump_line` へ実装を切り出し、単体テスト2本（`format_dump_lineは読みと語と頻度をタブ区切りで並べる` / `dumpは書き込みをせずに全エントリを走査できる`）で整形と読み取り専用性を固定した
- `UserDict::open` が失敗する場合（sledの単一プロセス排他ロック競合を含む）は、`DictError` の `Display` に加えて「fcitx5がこのファイルを使用中の可能性があります」という補足メッセージを標準エラーへ出す。`--help` にも `dump` の使い方と制約（fcitx5起動中は実行不可、出力は平文で共有禁止）を追記した
- `e2e/conftest.py` に `sekka_dict_tool` フィクスチャを追加し、`e2e/test_learning_persistence.py` にSC2をファイルの中身で立証するテスト（合否対象）と、ロック競合の診断確認テスト（record_only）を追加した。前者は `Kanji`（送りなし）を3回・`kanJi`（送りあり）を1回学習させ、fcitx5を `_terminate_process` で完全終了させたあとにダンプして、`("かんじ", "幹事", 3)` と `("かんj", "感", 1)` の両方がファイルに実在することを確認する

## Task Commits

Each task was executed via RED→GREEN TDD cycle (Task 1) and a single commit (Task 2):

1. **Task 1: `sekka-dict-tool` に読み取り専用の `dump` サブコマンドを足す（D-101）**
   - `3dca365` test（RED） — `format_dump_line`/`dump` が未定義のためE0425でコンパイルエラー
   - `5e57a40` feat（GREEN） — 実装後、`cargo test --bin sekka-dict-tool` 19/19 pass、`cargo clippy -- -D warnings` / `cargo fmt --check` 無警告
2. **Task 2: fcitx5を終了させてからダンプし、SC2をファイルの中身で確かめる（D-101 / D-33）**
   - `4684e98` feat — `sekka_dict_tool` フィクスチャ、`_ダンプする` ヘルパー、テスト2本、`pytest.ini` への `ダンプ` マーカー登録

**Plan metadata:** 本コミット（`docs(04-03)`）

## SC2 のダンプ実出力（逐語転記）

`test_学習した頻度がユーザー辞書ファイルの中身として残る` 実行時に `print(f"[D-101ダンプ] {rows}")` で標準出力へ出した全行（`pytest -s -k "ダンプ"`）:

```
[D-101ダンプ] [('かんj', '感', 1), ('かんじ', '幹事', 3)]
```

- `("かんじ", "幹事", 3)` — SC2の本体。`Kanji`（送りなし）を3回確定した学習が、ファイルの中身として頻度3で実在する
- `("かんj", "感", 1)` — D-33。送りあり `kanJi` の学習用の組は送り仮名を落とした `("かんj", "感")` として正しく記録されている（`("かんじ", "感じ")` ではない）
- 全行の読みが `かんじ` と `かんj` の2種類のみ（学習していない読み `にほんご` は混ざらない。D-40の疎オーバーレイが保たれている）

## Files Created/Modified
- `libsekka/bin/sekka-dict-tool.rs` - `dump` サブコマンド、`fn dump` / `fn format_dump_line`、単体テスト2本、`print_usage()` の更新
- `e2e/conftest.py` - `sekka_dict_tool` フィクスチャ（新設。既存の `mini_dict_db` / `learning_dict_db` は無変更）
- `e2e/test_learning_persistence.py` - `_ダンプする` ヘルパー、SC2ファイルレベル検証テスト、ロック競合診断テスト
- `e2e/pytest.ini` - `ダンプ` マーカーの登録（新規。理由は下記Deviations参照）

## Decisions Made
- `dump()` 内で `UserDict::open` の失敗と `prefix_search` の失敗を分けて扱う設計にした。open失敗（ロック競合の主因）にだけfcitx5使用中の補足メッセージを出し、prefix_search失敗には出さない（誤診断を避けるため）
- `pytest -k "ダンプ"` が2 passedで終わるという計画の検証コマンドと、`test_学習した頻度がユーザー辞書ファイルの中身として残る` という関数名の逐語一致（別のacceptance_criteriaがgrep -qFで要求）を両立させるため、テスト関数名はリネームせず、`pytest.ini` に `ダンプ` マーカーを新設して両テストへ付与した（下記Deviations参照）

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] `pytest.ini` を境界外で変更した（`ダンプ` マーカーの新設）**
- **Found during:** Task 2（SC2検証テストの追加中）
- **Issue:** 計画のacceptance_criteriaは矛盾する2つの要求を同時に課していた——(a) `grep -qF 'def test_学習した頻度がユーザー辞書ファイルの中身として残る'` による関数名の逐語一致、(b) `pytest -k "ダンプ"` が2 passedで終わること。この関数名には「ダンプ」という文字列が含まれないため、pytestのキーワード選択（`-k`）は既定では関数名・モジュール名・マーカー名のみを見る（フィクスチャ名は見ない）ため、(a)の名前をそのまま使うと(b)を満たせない
- **Fix:** テスト関数名はリネームせず、`e2e/pytest.ini` に新規マーカー `ダンプ`（`sekka-dict-tool dump（D-101）によるユーザー辞書の中身検証テスト（04-03）`）を登録し、両テスト（`test_学習した頻度がユーザー辞書ファイルの中身として残る` と `test_fcitx5起動中のダンプはロック競合で失敗する`）へ `@pytest.mark.ダンプ` を付与した。マーカーは既存の4マーカー（`e2e`/`slow`/`fulldict`/`record_only`）と同じ形式で説明文を伴って登録したため、`PytestUnknownMarkWarning` は出ない
- **Files modified:** `e2e/pytest.ini`（本プランの `files_modified` — `libsekka/bin/sekka-dict-tool.rs` / `e2e/conftest.py` / `e2e/test_learning_persistence.py` — には含まれていない境界外ファイル）
- **Verification:** `pytest -k "ダンプ" -ra -q` → `2 passed`（警告なし）。`pytest -m "not fulldict"` 73 passedで既存スイートへの影響も確認済み
- **Committed in:** `4684e98`（Task 2のコミットに含む）

---

**Total deviations:** 1 auto-fixed（Rule 3: 計画自身の検証コマンドが要求する前提を満たすためのブロッキング対応）
**Impact on plan:** 境界外ファイル1つ（`pytest.ini`）への3行追加のみ。関数名・テストの意味・合否判定基準は計画どおりで、スコープ拡大は無い。

## Issues Encountered
None.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- `sekka-dict-tool dump` はD-101の検証手段として完成し、04-04（`SekkaEngine::save()` のoverride配線）が実装した保存タイミングの効果を今後も同じ手段で確認できる
- SC2（ファイルレベルの永続化）はこのプランで立証済み。SC3（再起動後の候補順）はまだ検証されていない——04-04が `SekkaEngine::save()` を配線したあとに合否判定テストを追加する
- `.planning/REQUIREMENTS.md` の FR-012/FR-013 は本プラン実行前後で `Pending` のまま変更していない（shared-idゲート `requirements.ready-ids` が0/1 readyと報告したため `requirements.mark-complete` を呼んでいない。04-04/04-05のSUMMARY完了を待つ）

## Self-Check: PASSED

- `[ -f libsekka/bin/sekka-dict-tool.rs ]` → FOUND
- `[ -f e2e/conftest.py ]` → FOUND
- `[ -f e2e/test_learning_persistence.py ]` → FOUND
- `[ -f e2e/pytest.ini ]` → FOUND
- `git log --oneline --all | grep -q 3dca365` → FOUND
- `git log --oneline --all | grep -q 5e57a40` → FOUND
- `git log --oneline --all | grep -q 4684e98` → FOUND
- `cargo test --bin sekka-dict-tool`（libsekka） → 19 passed; 0 failed
- `cargo clippy -- -D warnings` / `cargo fmt --check` → 無警告
- `pytest -k "ダンプ"`（e2e） → 2 passed
- `pytest -m "not fulldict"`（e2e） → 73 passed（退行なし）
- `.planning/REQUIREMENTS.md` の FR-012/FR-013 が `Pending` のまま → 確認済み（次ステップで再検証）

---
*Phase: 04-user-dictionary-learning*
*Completed: 2026-09-26*
