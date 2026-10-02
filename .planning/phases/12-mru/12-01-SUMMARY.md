---
phase: 12-mru
plan: 01
subsystem: learning
tags: [mru, sled, user-dict, migration, serde, e2e, tracer]

requires:
  - phase: 11-alt
    provides: 隔離 DBus E2E の基盤（sekka_restart_session_factory・_学習を1回記録する・_第1候補を読む）
provides:
  - "DictEntry.last_selected: u64（#[serde(default)]）。辞書全体で単調増加する『最後に選んだ通し番号』が回数に替わった"
  - "UserDict::open の一度きりの v1.3 移行（open_with(path, migrate) の1回の sled::Batch）と、通し番号 last_seq の再構成"
  - "sekka-dict-tool dump の移行しない入口 open_for_dump（= open_with(path, false)）"
  - "MRU の record_selection（クロージャの外で next_seq を1回、中は max）と last_selected 降順の lookup / prefix_search"
  - "隔離 fcitx5 のトレーサー E2E（赤化×5 → 石火×1 で第1候補が 石火）と赤の証拠"
affects: [12-02, 12-03, 12-04, 12-05, 12-06]

plan_head_before: c7cc87f12030e921032085d3d3079172a4871bba

actuals:
  tokens: 21630
  tasks: 2
  commits: 2

tech-stack:
  added: []
  patterns:
    - "旧形式は値の形だけで判別する私有 StoredEntry（frequency あり・last_selected なし）。外部マーカー・version キーを持たない"
    - "移行は純関数 plan_migration（採番の計画）と open_with（1回の Batch で書く）に分ける"
    - "発番は CAS クロージャの外で1回、クロージャの中は max(旧, seq) だけ"

key-files:
  created:
    - e2e/test_mru_learning.py
    - .planning/phases/12-mru/red-evidence/12-01-task1-red.txt
  modified:
    - libsekka/src/dictionary/mod.rs
    - libsekka/src/dictionary/user_dict.rs
    - libsekka/src/candidate.rs
    - libsekka/src/context.rs
    - libsekka/bin/sekka-dict-tool.rs
    - libsekka/examples/inspect-candidates.rs
    - e2e/test_learning_persistence.py
    - e2e/test_user_dict_default_path.py

key-decisions:
  - "トレーサーで DictEntry の改名と意味の変更を一緒に行い、一時的な serde(rename) は使わない（中間状態で旧い鍵に番号を書かない）"
  - "値の鍵の変更・open の移行・移行しない dump の入口を同じコミット abf2846 に入れた（D-195 の順序の不変条件）"
  - "record_registration は識別子の改名だけで『読みの最大＋1』のまま残した（D-194 の統合は 12-02）"
  - "E2E の辞書 せっか /赤化/石火/ は新しいファイル e2e/test_mru_learning.py の中に置き、conftest.py は変えない"

requirements-completed: [LEARN-01, LEARN-02, LEARN-05, LEARN-06, TEST-05]

coverage:
  - id: D1
    description: "回数ではなく最後に選んだ語が第1候補になる（赤化×5 → 石火×1 で次の Sekka の第1候補が 石火、dump で 石火 > 赤化 ≥ 1）"
    requirement: "LEARN-01"
    verification:
      - kind: e2e
        ref: "e2e/test_mru_learning.py::test_回数ではなく最後に選んだ語が第1候補になる"
        status: pass
    human_judgment: false
  - id: D2
    description: "DictEntry.last_selected と UserDict の通し番号（open で再構成、クロージャの外で発番、中は max）と last_selected 降順の lookup"
    requirement: "LEARN-02"
    verification:
      - kind: unit
        ref: "libsekka/src/dictionary/user_dict.rs#concurrent_selection_of_distinct_words_keeps_every_entry_with_unique_last_selected"
        status: pass
      - kind: unit
        ref: "libsekka/src/dictionary/user_dict.rs#lookup_results_are_sorted_by_most_recently_selected"
        status: pass
      - kind: unit
        ref: "libsekka/src/dictionary/user_dict.rs#the_last_selected_sequence_continues_after_a_reopen"
        status: pass
    human_judgment: false
  - id: D3
    description: "v1.3 のユーザー辞書を open の中で一度だけ順位を保って移行する（1回の Batch、旧形式が無ければ書かない、壊れた値は触らない）"
    requirement: "LEARN-05"
    verification:
      - kind: unit
        ref: "libsekka/src/dictionary/user_dict.rs#open_migrates_a_v13_dictionary_once_preserving_each_readings_order"
        status: pass
      - kind: unit
        ref: "libsekka/src/dictionary/user_dict.rs#plan_migration_numbers_legacy_entries_by_ascending_frequency_across_readings"
        status: pass
    human_judgment: false
  - id: D4
    description: "sekka-dict-tool dump が移行しない入口 open_for_dump で開く（本番で open_with(…, false) を呼ぶのはここだけ）"
    requirement: "LEARN-06"
    verification:
      - kind: other
        ref: "12-01-PLAN.md Task 1 verify（テスト以外の sekka-dict-tool.rs に移行する open の呼び出しが無い、open_with( は1か所）"
        status: pass
    human_judgment: false
  - id: D5
    description: "v1.3 のマスター辞書の値ブロブが再生成なしで読める（serde(default)）"
    requirement: "LEARN-01"
    verification:
      - kind: unit
        ref: "libsekka/src/dictionary/mod.rs#a_v13_master_dictionary_blob_still_deserializes_with_last_selected_zero"
        status: pass
    human_judgment: false
  - id: D6
    description: "3層ゲート（cargo test / ctest / pytest e2e）が全て緑"
    requirement: "TEST-05"
    verification:
      - kind: other
        ref: "cd libsekka && cargo test; ctest --test-dir fcitx5-sekka/build; cd e2e && pytest -v"
        status: pass
    human_judgment: false

duration: 約 12 min
completed: 2026-10-02
status: complete
---

# Phase 12 Plan 01: 最後に選んだ語が第1候補になる MRU 学習（トレーサー）Summary

**ユーザー辞書の値を『選んだ回数』から『辞書全体で単調増加する最後に選んだ通し番号（last_selected: u64）』に替え、同じコミットで v1.3 以前の値を open の中で一度だけ順位を保って移行し、隔離 fcitx5 の E2E で『赤化×5 → 石火×1 で石火が第1候補』まで端から端まで通した。**

## Performance

- **Duration:** 約 12 min
- **Started:** 2026-10-02T14:26:00Z（概算）
- **Completed:** 2026-10-02T14:38:00Z（概算）
- **Tasks:** 2（Task 1 はトレーサー）
- **Files modified:** 10（作成 2、変更 8）

## Accomplishments

- **トレーサー（LEARN-01）。** `e2e/test_mru_learning.py::test_回数ではなく最後に選んだ語が第1候補になる` が、隔離 fcitx5 で `せっか /赤化/石火/` を使い、赤化 を5回・石火 を1回確定したあとの `Sekka` の第1候補が 石火 であること、fcitx5 終了後の `sekka-dict-tool dump` で 石火 の値が 赤化 の値より大きく 赤化 が 1 以上であることを確かめる。
- **赤の証拠。** run 1（変更前、HEAD c7cc87f）は第1候補が `赤化` のままで `FAILED`（`first_candidate='赤化' 候補列=['赤化', '石火', 'せっか', 'セッカ', 'Ｓｅｋｋａ', 'Sekka']`）。run 2（変更後）は `PASSED`。両方を `.planning/phases/12-mru/red-evidence/12-01-task1-red.txt` に残した。
- **値の形と通し番号。** `DictEntry.last_selected: u64`（`#[serde(default)]`、旧フィールドも `serde(alias)` も無い）。`UserDict` が `last_seq: AtomicU64` を持ち、`open` が全キーの値を1回走査して最大値から再構成する。`record_selection` は `let seq = self.next_seq();` を `update_entries_atomically` の外で1回呼び、クロージャの中は `max(旧, seq)` だけ。`lookup` / `prefix_search` は `last_selected` の降順。
- **一度きりの移行（D-195）。** 私有 `StoredEntry` で旧形式を値の形だけで判別し、私有純関数 `plan_migration` が全キーの旧要素をまとめて frequency の昇順（同じなら読みのバイト列の昇順、同じ読みの中では保存位置の降順）に採番、`open_with(path, true)` が1回の `sled::Batch` で書いて `flush` する。旧形式が無ければ何も書かず、出力・ログ・退避は無い。
- **移行しない dump の入口。** `open_for_dump` が `UserDict::open_with(path, false)` を返すだけで、`dump` はこれで開く。本番コードで `open_with(…, false)` を呼ぶのはここだけ。
- **改名の範囲。** `Candidate.last_selected`・`sort_candidates`（比較順 `group_rank → 段 → last_selected 降順 → tier → score`）・`merge_candidate`・`MockDictionary::add_entry_with_last_selected`・`inspect-candidates`・`format_dump_line`。`sort_candidates` / `merge_candidate` の本体は c11cf76 の本体の `frequency` を `last_selected` に置き換えたものと（コメント行を除き）一致し、`flush_last_commit` は c11cf76 から1文字も変わらない。
- **既存 E2E の相対比較化（D-201）。** `test_learning_persistence.py` のダンプは（かんじ, 幹事）と（かんj, 感）がそれぞれ1行・値が1以上・感 の値が 幹事 の値より大きい、`test_user_dict_default_path.py` は（かんじ, 幹事）が1行・値が1以上。2ファイルに `頻度` / `frequency` の語は無い。

## Task Commits

1. **Task 1: トレーサー（DictEntry の形 → open の移行 → record_selection → 並べ替え → E2E）** - `abf2846`（feat）
2. **Task 2: 既存 E2E の相対比較化と履歴の確認、3層ゲート** - `f7a6b58`（test）

**Plan metadata:** 本ファイルを含むコミット（docs: complete plan）。

履歴の確認（D-195 の順序の不変条件）: `git log -S 'pub last_selected: u64' -- libsekka/src/dictionary/mod.rs` の一番古いコミットは `abf2846` ただ1つで、そのコミットに `fn plan_migration(`・`apply_batch(`・`pub fn open_with(`（`user_dict.rs`）と `open_with(path, false)`（`sekka-dict-tool.rs`）が揃っている。

## 検証結果

- `cargo fmt --check`: 差分なし
- `cargo test`（libsekka）: lib 418 件 passed（開始時 408 件 − 消えた旧テスト7本 + 新規 17本）、`sekka-dict-tool` 19 件 passed、doc 0 件。失敗なし
- `ctest --test-dir fcitx5-sekka/build`: 100% tests passed, 0 tests failed out of 76
- `pytest -v`（e2e）: `190 passed, 1 xfailed in 125.45s`（xfailed は既存の strict xfail）。トレーサー・相対比較にした2本・登録の重複なしの E2E はいずれも PASSED
- Task 1 の verify の3本（単体テスト名指し・ビルドとトレーサー・静的検査）と Task 2 の verify の2本（E2E 文言と履歴・3層ゲート）はすべて終了コード 0

## 研究との差分（このプランが優先したこと）

- **トレーサーを先頭に置いた。** 研究は 12-01 を『機械的改名だけ』としたが、改名と意味の変更を Task 1 で一緒に行い、一時的な `serde(rename)` は使わなかった。改名だけで済ませた `sort_candidates` / `merge_candidate` / `flush_last_commit` は c11cf76 との機械比較で純粋な改名であることを確かめた。
- **移行と移行しない dump の入口を、値の鍵の変更と同じコミット（abf2846）に入れた。** 鍵だけが先に入ったビルドで確定した読みの旧い回数が、移行の判別に掛からない形で失われる経路を、このフェーズに作らないため。
- **`record_registration` は 12-02 まで改名だけで残した。** 規則は『読みの最大＋1』のままで、登録した語の番号が他の読みの番号と重なりうる（同じ読みの中では先頭になる）。
- **E2E の辞書 `せっか /赤化/石火/` は新しいファイルの中に置いた。** `conftest.py` は変えていない。
- **後のプランへ移したもの。** context の LEARN-01 テスト・`candidate.rs` の doc とテスト名・`test_candidate_ranking.py` の docstring は 12-03。D-204 の実バイナリでの確認（v1.3 と v1.4 のツールで作ったマスター辞書を互いに引く）は 12-05。

## Decisions Made

- 上記『研究との差分』の4点。
- 移行は『frequency があり last_selected が無い要素』を含む行だけを、要素の並びを変えずに書き直す。壊れた値（JSON として読めない）と UTF-8 でないキーは最大値の計算・移行の対象のどちらからも外し、消しも書き換えもしない。

## Deviations from Plan

### 手順上の差

**1. [手順] 移行の純関数テストの『実装前のコンパイル赤』を確認せずに実装を先に書いた**
- **Found during:** Task 1
- **Issue:** 計画は `plan_migration` のテスト6本を実装より先に書いて `cargo test` がコンパイルで赤になることを確かめるよう指示していた。実装を先に書いてしまい、その赤の確認は行っていない（記録のファイルには入れない指定だった）。
- **Fix:** 実装後に6本とも緑であることと、期待値を D-195 の規則どおりに書いたまま緑になったこと（停止条件 (c) に当たらない）を確認した。トレーサーの赤（run 1）は計画どおり実装前に取っている。
- **Files modified:** なし
- **Committed in:** abf2846

**2. [手順] Task 2 のコミットを 3層ゲートの実行より先に行った**
- **Found during:** Task 2
- **Issue:** E2E 2ファイルの書き換えを個別 verify（文言と履歴）のあとでコミットし、フルの 3層ゲートはコミット後に実行した。
- **Fix:** ゲートは緑（上記）で、コミットの内容は変わっていない。

### 軽微な追加

- `Candidate.last_selected` のフィールド doc 1行（旧『Selection frequency』）と `MockDictionary::add_entry_with_last_selected` の doc 1行を、改名したフィールドと食い違わないよう直した。ほかの doc・テスト名は計画どおり 12-03 に残した。

**Total deviations:** 手順上 2 件、軽微な追加 1 件（ルール 1〜4 に当たる自動修正は無し）
**Impact on plan:** 成果物・受け入れ条件への影響なし。

## Issues Encountered

None

## Known Stubs

なし。

## Threat Flags

なし（新しいネットワーク・認証・ファイルアクセスの面は増えていない。移行は既存のユーザー辞書の sled に対する書き込みで、計画の脅威モデル T-12-01-09〜13 の範囲）。

## 次のプランへの申し送り

- **12-02 へ:** `record_registration` はまだ『読みの最大＋1』で、登録の番号が他の読みと重なりうる（D-194 で `record_selection` に統合して解消する）。
- **12-03 へ:** context の LEARN-01 テスト、`candidate.rs` の doc とテスト名、`test_candidate_ranking.py` の docstring はこのプランから 12-03 に移した。
- **12-04 へ:** 移行の実装（`StoredEntry`・`plan_migration`・`open_with`）と `open_for_dump` はこのプランで入った。12-04 は実装を変えずに境界の統合テスト・計測・`dump_lines`・`--help`・fixture ビルダー・移行の E2E を足す。なお、移行しない入口で開いた v1.3 の辞書を今の `dump` で出すと、`DictEntry` が旧い回数を読まないため 3列目は 0 になる（`dump_lines` と v1.3 形式の dump のテストは 12-04 の範囲）。
- **12-05 へ:** D-204 の実バイナリの記録（v1.3 と v1.4 のツールで作ったマスター辞書を互いに引く）は 12-05 が README を書く前に取る。
- **VERIFICATION へ:** covered_files に `libsekka/src/candidate.rs`・`libsekka/src/romaji.rs`・共有プランニング文書を入れない（D-203）。STATE の `completed_phases` はフェーズ完了前は 0 のままであること。

## Self-Check: PASSED

- 作成物: `e2e/test_mru_learning.py`、`.planning/phases/12-mru/red-evidence/12-01-task1-red.txt` が存在する
- コミット: `abf2846`（feat）、`f7a6b58`（test）が `git log` に存在し、`git rev-list --count c7cc87f..HEAD` は 2
- 受け入れ条件: Task 1 の静的検査（赤の証拠の FAILED / PASSED 行、`DictEntry` の形、`last_seq`、`record_selection` の発番位置、`apply_batch(` が1つで `Ok(Self` より前、`open_for_dump`、c11cf76 との本体一致、変更してはならないファイルの無変更）と Task 2 の検査が終了コード 0

---
*Phase: 12-mru*
*Completed: 2026-10-02*
