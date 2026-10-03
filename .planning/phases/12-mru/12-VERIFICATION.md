---
phase: 12-mru
verified: 2026-10-03T12:00:00Z
status: passed
score: 5/5 must-haves verified
covered_files: [".planning/phases/12-mru/12-01-PLAN.md",".planning/phases/12-mru/12-01-SUMMARY.md",".planning/phases/12-mru/12-02-PLAN.md",".planning/phases/12-mru/12-02-SUMMARY.md",".planning/phases/12-mru/12-03-PLAN.md",".planning/phases/12-mru/12-03-SUMMARY.md",".planning/phases/12-mru/12-04-PLAN.md",".planning/phases/12-mru/12-04-SUMMARY.md",".planning/phases/12-mru/12-05-PLAN.md",".planning/phases/12-mru/12-05-SUMMARY.md",".planning/phases/12-mru/12-06-PLAN.md",".planning/phases/12-mru/12-06-SUMMARY.md","libsekka/src/context.rs","libsekka/src/dictionary/mod.rs","libsekka/src/dictionary/user_dict.rs","libsekka/bin/sekka-dict-tool.rs","libsekka/examples/inspect-candidates.rs","libsekka/examples/make-legacy-user-dict.rs","libsekka/README.md","libsekka/README.en.md","specs/001-fcitx5-sekka-impl/data-model.md","specs/001-fcitx5-sekka-impl/spec.md","e2e/test_mru_learning.py","e2e/test_learning_persistence.py","e2e/test_user_dict_default_path.py","e2e/test_word_registration.py","e2e/test_candidate_ranking.py"]
covered_digest: "v1:sha256:dfffc768dae0a39334a2808a9335626ec41bc69369144801794e22535f5f7804"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 12: MRU 学習 Verification Report

**Phase Goal:** 候補を確定すると回数ではなく「最後に選んだ」で順位が決まり（完全一致の段が常にあいまい一致の段より上、各段の中は最後に選んだ語が先頭）、単語登録も同じ記録で行われ、v1.3 以前のユーザー辞書は各読みの順位を保ったまま一度だけ移行される
**Verified:** 2026-10-03
**Status:** passed
**Re-verification:** No — initial verification（コードレビュー修正 WR-01 `d67c82b` / WR-02 `a4f0bb6` を含む HEAD `5a45d02` の現行ツリーに対して検証）

## Goal Achievement

### Observable Truths (ROADMAP Success Criteria)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | 確定した回数に関係なく、最後に選んだ語が同じ読みの次の変換で第1候補になる。すでに第1候補の語をそのまま確定しても「最後に選んだ」として記録される | ✓ VERIFIED | `DictEntry.last_selected: u64`（`dictionary/mod.rs`）が回数に替わった。`UserDict::record_selection`（`user_dict.rs`）は `next_seq()` をクロージャの外で1回だけ採り、CAS の中は `max(old, seq)`。`lookup` / `prefix_search` は `Reverse(last_selected)` で並べる。`flush_last_commit`（`context.rs:592`）は第1候補かどうかを問わず `learn_pair` があれば `record_selection` を呼ぶ。context テスト `mru_the_last_selected_word_leads_even_after_another_was_chosen_more_often`（赤化×5 → 石火×1 で石火が先頭、赤化を選び直すと戻る）と `mru_first_candidate_commit_is_recorded_as_the_latest_selection`（第1候補のままの確定が新しい番号を得る）が通過。E2E `test_回数ではなく最後に選んだ語が第1候補になる` / `test_第1候補の語をそのまま確定しても記録される`（dump の番号の大小で固定）が隔離 fcitx5 で通過 |
| 2 | 完全一致の候補は学習の有無にかかわらず常にあいまい一致より上。各段の中は最後に選んだ語ほど上。あいまい一致の段では読みの違う語どうしも最後に選んだ順 | ✓ VERIFIED | `candidate.rs` の `sort_candidates` は `group_rank` → `match_stage(tier)` → `b.last_selected.cmp(&a.last_selected)` → tier → score（段が `last_selected` より先。D-144 維持）。tier 1 と 2 は同じ段なので読み違いでも番号順。`merge_candidate`（`context.rs:121`）は同段で最大値、あいまい→完全の方向では持ち越さない（D-147 維持）。テスト `an_unlearned_exact_match_outranks_learned_fuzzy_candidates` / `a_learned_fuzzy_candidate_leads_the_fuzzy_stage_behind_every_exact_match`（candidate.rs）、`mru_fuzzy_stage_orders_other_readings_by_last_selection`（context.rs）、merge の3テスト、E2E `test_candidate_ranking.py` が通過（`candidate.rs` は境界ルールにより covered_files に載せず、挙動で確認） |
| 3 | Ctrl-R の登録が通常の確定と同じ記録で書かれ、重複せず、次の変換で第1候補になり、あいまい一致でも出て、再起動後も残る | ✓ VERIFIED | `finish_registration`（`context.rs:743`）は `dict.record_selection(&reading,&word)` のあと `save()`。`record_registration` はツリー全体（libsekka・fcitx5-sekka・e2e・specs）から grep 0 件（`.planning` の過去記録のみ）。同じ（読み, 語）は `entry.word == word` で番号だけ更新されるので重複しない。context テストで登録語が既存学習語より大きい番号（内側の確定より後）。E2E `test_同じ読みと単語を重ねて登録しても辞書に重複ができない` / `test_別の語を学習済みの読みでも登録した語が第1候補になる` / `test_登録した語がローマ字の揺れでも候補に出る` / `test_登録した語がSIGTERM再起動後も残る` / `test_登録した語がSIGKILL後も残る` が通過（相対比較化済み） |
| 4 | v1.3 以前の辞書は更新後も各読みの順位が同じ。移行は1回だけ（再起動でも不変、途中で落ちても次の起動で完了）。`dump` は書き換えず新旧どちらも3列。ダウングレード非対応が README に書かれている | ✓ VERIFIED | `open_with(path, migrate)`（`user_dict.rs:198`）が値の形（`frequency` あり・`last_selected` なし）だけで旧要素を判別し、`plan_migration` が全旧要素を frequency 昇順→読みのバイト列→保存位置の降順で `base+1` から一括採番（読みをまたぐ順も保つ、同頻度は v1.3 の安定ソートの順を保つ）。書き込みは1回の `sled::Batch` + `flush` のあとに返る（原子的なので途中で落ちても旧形式のまま残り、次の起動で完了）。旧形式が無ければ何も書かない。WR-01 修正後、sled の読み取りエラーは `BackendError` で `open` が失敗する（`item.map_err(...)?` を現行ツリーで確認）。WR-02 修正後、`open_with(.., false)` のハンドルは `read_only` で `record_selection` が `ReadOnlyViolation`、`mode()` が `ReadOnly`。`dump` は `open_for_dump`（= `migrate:false`）→ `dump_lines`（`prefix_search("")` のみ）で、私が `make-legacy-user-dict` 製の fixture に `dump` を2回実行して出力が同一（3列、3列目は全行 0）であることを確認。テスト: `plan_migration_*`（6本）、`open_migrates_a_v13_dictionary_once_preserving_each_readings_order`、`opening_a_migrated_dictionary_again_changes_nothing`、`open_leaves_an_unparseable_value_untouched_while_migrating_the_rest`、`open_with_migrate_false_never_writes_and_a_later_open_completes_the_migration`、`a_non_migrating_handle_refuses_to_record_and_leaves_legacy_rows_intact`、bin の `dump_leaves_a_v13_dictionary_byte_for_byte_unchanged` / `dump_lines_print_last_selected_for_a_migrated_dictionary`、E2E `test_旧形式の辞書は順位を保って一度だけ移行されdumpは書き換えない`。`libsekka/README.md` / `README.en.md` に「更新の注意（v1.4）」/「Upgrading to v1.4」を新設し、ダウングレード非対応・退避コピー・マスター辞書の向きのある非互換を記載（LEARN-07） |
| 5 | `spec.md` FR-012・`data-model.md`・README の学習の説明が「頻度」から MRU に更新され、LEARN-01〜06 が隔離 fcitx5 の E2E とユニットテストで固定され、3層ゲートが全通過する | ✓ VERIFIED | `spec.md`（FR-012 の MUST 文・D-190〜D-192・D-194・D-195）、`data-model.md`（`last_selected` の型・意味、ソート順、移行の説明）、`libsekka/README.md` / `README.en.md`（学習の説明、`dump` 3列、更新の注意）を `git diff c7cc87f..HEAD` で確認。`fcitx5-sekka/` 配下の README に頻度の記述は元から無く、`grep` でも該当なし。ユーザー決定により `fcitx5-sekka/README*.md` から libsekka の更新の注意へのリンクは張らない（D-200 の範囲は libsekka の README のみ。ギャップではない）。3層ゲートは私が現行ツリーで再実行して全通過（下記） |

**Score:** 5/5 truths verified（behavior-unverified 0）

状態遷移・順序の不変条件に関わる真理（1・2・4）は、いずれも挙動を実際に動かすテスト（context / user_dict の単体テスト、隔離 fcitx5 の E2E）が通過しており、存在確認だけで VERIFIED にした真理はない。

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `libsekka/src/dictionary/mod.rs` | `DictEntry.last_selected: u64`（`#[serde(default)]`）、`frequency` なし | ✓ VERIFIED | `with_frequency` / `.frequency` は libsekka・fcitx5-sekka に残っていない |
| `libsekka/src/dictionary/user_dict.rs` | 通し番号、`record_selection`、移行、`read_only` | ✓ VERIFIED | `StoredEntry`（旧形式の受け口のみ）、`plan_migration`、`open_with`、`next_seq`、`read_only` を確認。`frequency` はここと移行のテスト fixture にだけ残る |
| `libsekka/src/context.rs` | 統合された登録、`merge_candidate` の doc とテスト名、MRU の context テスト | ✓ VERIFIED | `record_registration` 呼び出しなし、MRU テスト3本 |
| `libsekka/bin/sekka-dict-tool.rs` | `open_for_dump`、`dump_lines`、3列 | ✓ VERIFIED | 実バイナリで動作確認 |
| `libsekka/examples/make-legacy-user-dict.rs` | v1.3 形式の fixture ビルダー | ✓ VERIFIED | 実行して旧形式の辞書を作れた（既存パスには書かない） |
| `libsekka/examples/inspect-candidates.rs` | `last_selected` への追従 | ✓ VERIFIED | `cargo build` / `cargo test` 通過 |
| `e2e/test_mru_learning.py` | LEARN-01 / 03 / 05 / 06 の E2E | ✓ VERIFIED | 3ケース、通過 |
| `e2e/test_learning_persistence.py`, `test_user_dict_default_path.py`, `test_word_registration.py`, `test_candidate_ranking.py` | 回数の固定値から相対比較への書き換え | ✓ VERIFIED | 通過 |
| `libsekka/README.md`, `README.en.md`, `specs/.../spec.md`, `data-model.md` | MRU の説明と更新の注意 | ✓ VERIFIED | 上記 |
| `12-06` の UAT（`12-UAT.md`） | 隔離 fcitx5 の目視確認 | ✓ VERIFIED | M1〜M6 ok、判定 PASS（covered_files には入れない） |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `context.rs` `flush_last_commit` | `UserDict::record_selection` | `candidate.learn_pair` | ✓ WIRED | 第1候補でも呼ぶ（LEARN-03） |
| `context.rs` `finish_registration` | `UserDict::record_selection` + `save()` | 登録語 | ✓ WIRED | 専用経路は削除済み（LEARN-04） |
| `UserDict::lookup` / `prefix_search` | `build_candidates` → `sort_candidates` | `entry.last_selected` → `Candidate.last_selected` | ✓ WIRED | 段 → `last_selected` の順 |
| `UserDict::open` | `plan_migration` → 1回の `sled::Batch` | 値の形による判別 | ✓ WIRED | 旧形式が無ければ書かない |
| `sekka-dict-tool dump` | `open_for_dump` → `dump_lines` | `migrate:false`、`prefix_search("")` | ✓ WIRED | 書き込みなし |
| `capi.rs` / `fcitx5-sekka` C++ | — | `frequency` / `last_selected` を扱わない | ✓ 変更なし | C ABI に影響なし。マスター辞書の `FORMAT_VERSION` も変更なし（D-204） |

### Data-Flow Trace (Level 4)

| Artifact | Data | Source | Real data | Status |
|----------|------|--------|-----------|--------|
| 候補の並び | `Candidate.last_selected` | `UserDict` の sled に保存された JSON の `last_selected`（`build_candidates` が `entry.last_selected` を写す） | Yes（確定のたびに `next_seq` で採番した値） | ✓ FLOWING（E2E の dump と第1候補の観測で確認） |
| `next_seq` の起点 | `last_seq` | `open` の全件走査で求めた最大の `last_selected`（移行後は移行の最大値） | Yes | ✓ FLOWING（`the sequence continues from the migrated maximum` で固定） |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Rust の単体・統合テスト | `(cd libsekka && cargo test)` | lib 423 passed / 0 failed / 1 ignored（計測用）、`sekka-dict-tool` 21 passed | ✓ PASS |
| 旧形式の辞書の `dump` が非破壊 | `make-legacy-user-dict` で fixture 作成 → `sekka-dict-tool dump` を2回 → `cmp` | 2回の出力が同一、3列タブ区切り、3列目はすべて 0 | ✓ PASS |
| アドオン再構築（workflow.build_command） | cargo cinstall + cmake build/install | exit 0 | ✓ PASS |
| C++ 側テスト | `ctest --test-dir fcitx5-sekka/build` | 76/76 passed | ✓ PASS |
| E2E（隔離 DBus + fcitx5） | `(cd e2e && pytest)` | 192 passed, 1 xfailed（`test_fuzzy_search.py` の既知の strict xfail。Phase 03.1 から） | ✓ PASS |

### Probe Execution

Step 7c: SKIPPED（この phase は `probe-*.sh` を宣言していない）。

### Requirements Coverage

PLAN frontmatter の `requirements` を集計: 12-01 = LEARN-01, 02, 05, 06, TEST-05 / 12-02 = LEARN-04, TEST-05 / 12-03 = LEARN-01, 02, 03, TEST-05 / 12-04 = LEARN-05, 06, TEST-05 / 12-05 = LEARN-07, 08 / 12-06 = TEST-05。ROADMAP の9 ID（LEARN-01〜08、TEST-05）すべてがいずれかのプランに載っており、ORPHANED は無い。

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| LEARN-01 | 12-01, 12-03 | 最後に選んだ語が次の変換の第1候補（回数に依らない） | ✓ SATISFIED | 真理 1 |
| LEARN-02 | 12-01, 12-03 | 完全一致の段が常に上、各段の中は最後に選んだ順、あいまい段は読みをまたぐ | ✓ SATISFIED | 真理 2 |
| LEARN-03 | 12-03 | 第1候補のままの確定も記録される | ✓ SATISFIED | 真理 1（context テスト + E2E） |
| LEARN-04 | 12-02 | 登録が通常の確定と同じ記録（REG-06〜09 が成立） | ✓ SATISFIED | 真理 3 |
| LEARN-05 | 12-01, 12-04 | 順位を保った一度だけの移行（冪等・途中で落ちても完了） | ✓ SATISFIED | 真理 4 |
| LEARN-06 | 12-01, 12-04 | `dump` は非破壊で新旧とも3列 | ✓ SATISFIED | 真理 4（実バイナリでも確認） |
| LEARN-07 | 12-05 | ダウングレード非対応が README に書かれている | ✓ SATISFIED | `libsekka/README.md` / `README.en.md` の更新の注意 |
| LEARN-08 | 12-05 | spec.md FR-012・data-model.md・README が MRU に更新 | ✓ SATISFIED | 真理 5 |
| TEST-05 | 12-01〜12-04, 12-06 | LEARN-01〜06 が E2E と単体テストで固定、3層ゲート全通過、UAT | ✓ SATISFIED | 3層ゲートを私が再実行して全通過（cargo 423+21 / ctest 76 / pytest 192 + 1 xfail）。UAT は M1〜M6 ok |

注: `.planning/REQUIREMENTS.md` のチェックボックスと Traceability は Pending のまま。更新（`requirements.mark-complete`）はオーケストレーター側の作業で、充足の判定には影響しない。

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| `libsekka/src/**`, `bin`, `examples`, `e2e`（本 phase の変更ファイル） | — | `TBD` / `FIXME` / `XXX` | — | grep 0 件。負債マーカーなし |
| `specs/001-fcitx5-sekka-impl/tasks.md` | 50, 95, 101 | 完了済みタスクの文面に「頻度」が残る | ℹ️ Info | v1.0 当時の履歴。criterion 5 が名指しする文書（spec.md FR-012・data-model.md・README）ではない。更新は不要 |
| `libsekka/src/dictionary/user_dict.rs` | 199 付近 | `for item in db.iter()` で UTF-8 でないキー・JSON でない値は飛ばす | ℹ️ Info | 意図した挙動（壊れた行を消さず触らない）で、テストで固定。sled の読み取りエラーは WR-01 でエラーにしてあり、黙って握りつぶされない |
| コードレビューの INFO 5件（`12-REVIEW.md`） | — | 保守性・テスト精度 | ℹ️ Info | 修正対象外と決めた項目。ゴールに影響しない |

### Human Verification Required

なし。実機での見え方は `12-UAT.md`（隔離 fcitx5 を実 Hyprland に繋ぎ、gedit で M1〜M5 をユーザーが目視、M6 は executor が dump で確認）で済んでおり、判定は PASS。観察メモは「ok」のみで個別の観察は記録されていない（記録の粒度の問題で、判定は覆さない）。

### Gaps Summary

ギャップなし。Phase 12 のゴール（回数ではなく最後に選んだ順での学習、完全一致の段の優先、登録の統合、v1.3 以前の辞書の順位を保った一度だけの移行）は、現行ツリー（レビュー修正 WR-01 / WR-02 を含む）で成立している。SUMMARY の主張には依存せず、コード（`user_dict.rs` の移行と採番、`context.rs` の記録経路、`candidate.rs` の比較連鎖）を読み、3層ゲートと `dump` の実バイナリ確認を自分で再実行した。

`covered_files` は ROADMAP の境界ルールに従い、`candidate.rs`・`romaji.rs`・Phase 13 の E2E・`12-UAT.md`・`12-VALIDATION.md`・共有プランニング文書（`REQUIREMENTS.md` / `ROADMAP.md` / `PROJECT.md` / `STATE.md`）・この VERIFICATION.md 自身を含めていない。`covered_digest` は `computeCoveredDigest` で算出した値。

---

_Verified: 2026-10-03_
_Verifier: Claude (gsd-verifier)_
