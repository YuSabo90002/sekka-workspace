---
phase: 12-mru
plan: 04
subsystem: learning
tags: [mru, migration, sled, user-dict, dump, e2e, fixture]

requires:
  - phase: 12-mru
    provides: "12-01 の一度きりの移行（StoredEntry・plan_migration・open_with）と open_for_dump、12-03 までの MRU E2E の形"
provides:
  - "v1.3 以前のユーザー辞書の移行の境界の統合テスト5本（無書き込み・冪等・壊れた値・移行しない入口のあとの完了・混在）と走査時間の計測（#[ignore]）"
  - "sekka-dict-tool の dump_lines（行を作るだけ）と、移行も書き換えもしない dump、--help の1行、新旧の辞書でのテスト"
  - "libsekka/examples/make-legacy-user-dict（v1.3 形式の fixture ビルダー。既存のパスは拒む）"
  - "隔離 fcitx5 の移行 + dump の E2E"
affects: [12-05, 12-06]

plan_head_before: e00ea5c541db85ee7bbe6ed3fd01e9b19f7a3acd

actuals:
  tokens: 7935
  tasks: 2
  commits: 2

tech-stack:
  added: []
  patterns:
    - "生のバイト列の比較は sled::open で全件 (key, value) を集めて閉じる補助で行う（sled の排他ロックのため、開いたハンドルは drop してから次を開く）"
    - "v1.3 形式の辞書は open_with(path, false) + db.insert、または sled を直接開いて書く（本番の open は通さない）"
    - "fixture ビルダーは既存のパスに書かず終了コード 2 で終わる"

key-files:
  created:
    - libsekka/examples/make-legacy-user-dict.rs
  modified:
    - libsekka/src/dictionary/user_dict.rs
    - libsekka/bin/sekka-dict-tool.rs
    - e2e/test_mru_learning.py

key-decisions:
  - "12-01 の移行の実装には一字も触れず、境界は統合テストだけで固めた（テスト以外の user_dict.rs は 12-03 の SUMMARY のコミットと同一）。テストはどれも D-195 の規則どおりの期待値で最初から緑になり、停止条件には当たらなかった"
  - "dump は open_for_dump（12-01）→ dump_lines の2段に分け、dump(path) 自体を呼ぶテストで前後の生のバイト列を比べる（本番の経路が書かないことを直接見る）"
  - "dump_lines の宣言を verify の字面（fn dump_lines(dict: &UserDict) -> Result<Vec<String>, DictError>）に合わせるため、sekka-dict-tool.rs の先頭に UserDict と DictError の use を足した（open_for_dump の本体と型パスは変えていない）"

requirements-completed: [LEARN-05, LEARN-06, TEST-05]

coverage:
  - id: D1
    description: "移行は旧形式が無い辞書に何も書かず、何度開いても同じで、読めない値を消さず、移行しない入口のあとの次の open で完了し、新形式の番号の上に積まれる"
    requirement: "LEARN-05"
    verification:
      - kind: integration
        ref: "libsekka/src/dictionary/user_dict.rs#open_writes_nothing_to_a_dictionary_without_legacy_entries"
        status: pass
      - kind: integration
        ref: "libsekka/src/dictionary/user_dict.rs#opening_a_migrated_dictionary_again_changes_nothing"
        status: pass
      - kind: integration
        ref: "libsekka/src/dictionary/user_dict.rs#open_leaves_an_unparseable_value_untouched_while_migrating_the_rest"
        status: pass
      - kind: integration
        ref: "libsekka/src/dictionary/user_dict.rs#open_with_migrate_false_never_writes_and_a_later_open_completes_the_migration"
        status: pass
      - kind: integration
        ref: "libsekka/src/dictionary/user_dict.rs#open_stacks_legacy_entries_above_the_numbers_already_in_use"
        status: pass
    human_judgment: false
  - id: D2
    description: "dump は v1.3 形式でも新形式でも辞書を書き換えず（生のバイト列が前後で等しい）3列で出す。v1.3 の要素は 0、移行済みは最後に選んだ通し番号"
    requirement: "LEARN-06"
    verification:
      - kind: unit
        ref: "libsekka/bin/sekka-dict-tool.rs#dump_leaves_a_v13_dictionary_byte_for_byte_unchanged"
        status: pass
      - kind: unit
        ref: "libsekka/bin/sekka-dict-tool.rs#dump_lines_print_last_selected_for_a_migrated_dictionary"
        status: pass
      - kind: unit
        ref: "libsekka/bin/sekka-dict-tool.rs#dump_walks_every_entry_without_writing"
        status: pass
    human_judgment: false
  - id: D3
    description: "隔離 fcitx5 で v1.3 形式の辞書が順位を保って一度だけ移行され、dump は書き換えず、ログに移行の語が無い"
    requirement: "LEARN-05"
    verification:
      - kind: e2e
        ref: "e2e/test_mru_learning.py::test_旧形式の辞書は順位を保って一度だけ移行されdumpは書き換えない"
        status: pass
    human_judgment: false
  - id: D4
    description: "open の走査と移行の時間を 1k / 10k / 100k キーで記録した（合否にしない）"
    verification:
      - kind: other
        ref: "cd libsekka && cargo test --release --lib -- --ignored --nocapture open_scan"
        status: pass
    human_judgment: false
  - id: D5
    description: "3層ゲート（build → cargo test → ctest → pytest e2e）が全て緑"
    requirement: "TEST-05"
    verification:
      - kind: other
        ref: "cd libsekka && cargo test; ctest --test-dir fcitx5-sekka/build; cd e2e && pytest -v"
        status: pass
    human_judgment: false

duration: 約 6 min
completed: 2026-10-02
status: complete
---

# Phase 12 Plan 04: 旧形式辞書の移行の境界テストと dump の書き換えなしを固める Summary

**12-01 の一度きりの移行を実装に触れずに5本の統合テストと隔離 E2E で固め、`sekka-dict-tool dump` を `dump_lines` に分けて新旧どちらの辞書でも書き換えずに3列で出すことを生のバイト列の比較で確かめ、v1.3 形式の fixture ビルダー `make-legacy-user-dict` を足した。**

## Performance

- **Duration:** 約 6 min
- **Started:** 2026-10-02T15:01:28Z
- **Completed:** 2026-10-02T15:07:00Z（概算）
- **Tasks:** 2
- **Files modified:** 4（作成 1、変更 3）

## Accomplishments

- **移行の統合テスト（12-01 の実装は不変）。** `user_dict.rs` のテスト以外（`#[cfg(test)]` より前）は 12-03 の SUMMARY のコミット（8b1f864）と `cmp` で同一。テストは `write_v13_dictionary`（`open_with(path, false)` + `db.insert`、`save`、drop）と `raw_snapshot`（`sled::open` で全件 `(key, value)` を集める）の補助を使い、生のバイト列で見る。
  - `open_writes_nothing_to_a_dictionary_without_legacy_entries`: 新形式の辞書の生のバイト列が `open` の前後で等しい（T-12-04-04）。
  - `opening_a_migrated_dictionary_again_changes_nothing`: 移行したあと2回開き直しても生のバイト列が変わらない（冪等）。
  - `open_leaves_an_unparseable_value_untouched_while_migrating_the_rest`: `not json` と `frequency: -1` の値はバイト列そのまま、かんじ は移行済みで `open` は成功する（T-12-04-03）。
  - `open_with_migrate_false_never_writes_and_a_later_open_completes_the_migration`: 移行しない入口の前後で生のバイト列が等しく、その間の `lookup` の番号は全て 0。次の `open` で 幹事 3・漢字 1・感 2 に移行される（T-12-04-02 の「Batch が着く前の状態」）。
  - `open_stacks_legacy_entries_above_the_numbers_already_in_use`: 新形式の 漢字 が 3 のとき、旧形式の 感 は 4 になり、続く `record_selection` は 5。
  - いずれも D-195 の規則どおりに書いた期待値で最初から緑になった。停止条件（実装を直す必要）には当たらなかった。
- **走査時間（`open_scan_time_is_recorded_for_1k_10k_100k_keys`、`#[ignore]`、合否にしない）。** 下の計測値の表を参照。
- **`dump` の分け方（LEARN-06、D-197）。** `dump_lines(&UserDict) -> Result<Vec<String>, DictError>` は `prefix_search("")` の各要素を `format_dump_line` で行にするだけ。`dump(path)` は 12-01 の `open_for_dump`（`open_with(path, false)`）で開き、失敗したら既存の注記を出して `exit(1)`、成功したら `dump_lines` の行を出す。`format_dump_line` の doc は「3列目は最後に選んだ通し番号、dump は移行しないので v1.3 以前の要素は 0」に直した。`--help` は dump の説明を「reading, word, last-selected sequence number」にし、「It never rewrites or migrates the dictionary: entries written by v1.3 or earlier show 0 in the third column.」を足した。
- **dump のテスト。** 改名 `format_dump_line_lays_out_reading_word_and_last_selected_tab_separated`（期待値 `かんじ\t幹事\t3` は不変）。書き直し `dump_walks_every_entry_without_writing`（新形式の辞書の生のバイト列を本番の `dump(path)` の前後で比較）。新規 `dump_leaves_a_v13_dictionary_byte_for_byte_unchanged`（v1.3 形式の辞書で `dump(path)` が `Ok`、前後の生のバイト列が等しく、3行すべて `\t0` で終わる）、`dump_lines_print_last_selected_for_a_migrated_dictionary`（`UserDict::open` で移行して閉じたあとの `dump_lines` が `["かんj\t感\t2", "かんじ\t幹事\t3", "かんじ\t漢字\t1"]`）。
- **fixture ビルダー（T-12-04-06）。** `libsekka/examples/make-legacy-user-dict.rs`。かんじ → `[{"word":"漢字","annotation":null,"frequency":1},{"word":"幹事","annotation":null,"frequency":5}]`、かんj → `[{"word":"感","annotation":null,"frequency":2}]` を `sled::open` + `insert` + `flush` で書く。フィールド順は `git show c11cf76:libsekka/src/dictionary/mod.rs` の v1.3 の `DictEntry`（`word, annotation, frequency`）と一致することを確かめた。既に存在するパスには書かず、標準エラーに理由を出して終了コード 2。手で実行して、1回目 rc=0、同じパスで2回目 rc=2、`dump` が全行 0 を出すことを確認した。
- **E2E（LEARN-05 / LEARN-06）。** 補助 `_旧形式の辞書を作る(path)`（`cargo build --release --example make-legacy-user-dict` → 隔離 HOME の下の新しいパスに作る）と `test_旧形式の辞書は順位を保って一度だけ移行されdumpは書き換えない`。`conftest.py` は変えていない。

### 走査時間の計測値（`cargo test --release --lib -- --ignored --nocapture open_scan`）

各キーは v1.3 形式の2要素。環境は warm（作ったばかりの tmp の辞書で、ディスクキャッシュに載っている状態。cold の計測はしていない）。1回の実行値で、ゲートにしない。

| キー数 n | migrate_ms（移行あり） | rescan_ms（移行済みの走査だけ） |
| -------- | ---------------------- | ------------------------------- |
| 1,000    | 6                      | 5                               |
| 10,000   | 49                     | 38                              |
| 100,000  | 668                    | 474                             |

実規模（千キー台）では起動への影響は数 ms で、SC-006（起動を遅くしない）に触れない。移行の書き込みのコストは走査に比べて小さい（100k キーでも差は約 0.2 秒）。

### E2E のダンプの実測

| 時点 | ダンプ（読み, 語, 3列目） |
| ---- | -------------------------- |
| 起動前（2回取って同一） | `[('かんj', '感', 0), ('かんじ', '漢字', 0), ('かんじ', '幹事', 0)]` |
| セッション1の終了後（移行後） | `[('かんj', '感', 2), ('かんじ', '幹事', 3), ('かんじ', '漢字', 1)]` |
| セッション2（何も打たず）の終了後 | `[('かんj', '感', 2), ('かんじ', '幹事', 3), ('かんじ', '漢字', 1)]`（直前と同一） |

セッション1の `Kanji` の第1候補は 幹事（v1.3 の順が残った）。移行後の番号は読みをまたいだ回数の順（漢字 f=1 → 1、感 f=2 → 2、幹事 f=5 → 3）で、組は3つのまま。fcitx5 のログに `migrat` の語は無かった（D-199）。セッション1は `_第1候補を読む` だけで何も確定しないので、移行後の番号に学習の上書きは混ざっていない。

### 3層ゲートの結果

| 層 | 結果 |
| -- | ---- |
| `cargo fmt --check` | 差分なし |
| `cargo test`（libsekka） | ライブラリ 422 passed・1 ignored（12-03 の 417 から +5 の統合テスト。`ignored` は計測の1本）、`sekka-dict-tool` 21 passed（12-03 の 19 から +2）、doc 0 件。失敗なし |
| `ctest --test-dir fcitx5-sekka/build` | 100% tests passed, 0 tests failed out of 76 |
| `pytest -v`（e2e） | 192 passed, 1 xfailed in 131.44s（xfailed は既存の strict xfail `test_脱落_Henkaでは変換が上位5件に含まれる`）。12-03 の 191 から +1（移行の E2E） |

プラン `<verify>` の自動コマンド（Task 1 の2本、Task 2 の2本）はどれも終了コード 0 / 該当の出力（`V1_OK`・`V2_OK`・`STATIC_OK`・`GATE_RC=0`）で通った。

## Task Commits

1. **Task 1: 移行の境界の統合テスト5本と走査時間の計測** - `c275abf`（test）
2. **Task 2: dump_lines・--help・dump のテスト・fixture ビルダー・E2E** - `c344b71`（feat）

**Plan metadata:** 次のコミット（docs: complete plan）

## Files Created/Modified

- `libsekka/src/dictionary/user_dict.rs` - テストだけ追加（補助 `write_v13_dictionary`・`raw_snapshot`・`raw_value`、統合テスト5本、`#[ignore]` の計測1本）。テスト以外は不変
- `libsekka/bin/sekka-dict-tool.rs` - `dump_lines`、`dump` の分け方、`--help` の1行、`format_dump_line` の doc、dump のテスト4本（改名1・書き直し1・新規2）。`open_for_dump` は不変
- `libsekka/examples/make-legacy-user-dict.rs` - v1.3 形式の fixture ビルダー（新規）
- `e2e/test_mru_learning.py` - `_旧形式の辞書を作る`、移行の E2E

## Decisions Made

- 移行の実装には触れず、テストだけで境界を固めた。テスト以外の `user_dict.rs` は `cmp` で 12-03 のコミットと同一、`capi.rs`・`fcitx5-sekka`・`romaji.rs`・`dict_format.rs`・`Cargo.toml`・`e2e/conftest.py`・`e2e/dbus_helpers.py` は c11cf76 から無変更、`candidate.rs`・`context.rs`・`mod.rs` は 12-03 から無変更。
- `dump_lines` の宣言を verify の字面に合わせるため、`sekka-dict-tool.rs` の先頭に `use sekka::dictionary::user_dict::UserDict;` と `use sekka::dictionary::DictError;` を足した（`open_for_dump` の本体は変えず、その型パスはフルパスのまま）。

## Deviations from Plan

None - 計画どおりに実行した（停止条件には当たらなかった）。

細かい点として、`dump_lines` の最初の版は型をフルパスで書いて verify の字面と合わなかったので、上の use を足して宣言を1行にした（成果物の振る舞いは同じ）。

**Total deviations:** 0 auto-fixed。
**Impact on plan:** なし。

## Issues Encountered

- E2E の初回実行で、アドオンの成果物（`sekka.so`）が `user_dict.rs` より古いというハーネスの鮮度チェックで止まった。`workflow.build_command` で再ビルドして解消した（コードの問題ではない）。

## Known Stubs

None

## Threat Flags

None - 新しいネットワーク入口・認証経路・信頼境界のスキーマ変更は無い。fixture ビルダーは既存のパスを拒み（T-12-04-06）、E2E は `sekka_restart_session_factory` と `isolated_home` だけを使い、`Popen`・`dbus-run-session`・実ユーザー辞書のパスは `test_mru_learning.py` に無い。

## Authentication Gates

None

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- **12-05 へ。** README に書く `dump` の3列目の意味: 最後に選んだ通し番号（大きいほど最近）で、`dump` は移行しないので v1.3 以前に書かれた要素は 0（`--help` の文言と一致させる）。`make-legacy-user-dict` は README には書かない（E2E と UAT の fixture）。起動時の走査は 100k キーでも約 0.5〜0.7 秒（千キー台なら数 ms）。D-204 の実バイナリでの確認は 12-01 の申し送りどおり 12-05。
- **12-06 へ。** `make-legacy-user-dict` の使い方: `cargo run --release --example make-legacy-user-dict -- <新しいパス>`（または `cargo build --release --example make-legacy-user-dict` のあと `libsekka/target/release/examples/make-legacy-user-dict <新しいパス>`）。かんじ [漢字 f=1, 幹事 f=5]、かんj [感 f=2] を v1.3 形式で書く。既に存在するパスは拒む（終了コード 2）ので、UAT では隔離 HOME の下の新しいパスだけを渡し、実ユーザー辞書を指さない。
- **STATE.md の進捗。** Phase 12 は 6 プラン中 4 つ完了。`completed_phases` は 0 のまま（フェーズ完了前）。

## Self-Check: PASSED

- 作成・変更したファイルは全て存在する（`libsekka/examples/make-legacy-user-dict.rs`、`libsekka/src/dictionary/user_dict.rs`、`libsekka/bin/sekka-dict-tool.rs`、`e2e/test_mru_learning.py`）。
- コミット `c275abf`・`c344b71` が `git log` にあり、`plan_head_before` からの実測で 2 件。
- Task 1・Task 2 の `<verify>` と受け入れ条件（移行の統合テスト5本が ok・計測が ignored・12-01 の移行テストが ok・テスト以外の `user_dict.rs` が不変・`serde(alias` が無い・`dump_lines` と `--help` の文言・fixture ビルダー・E2E PASSED・3層ゲート）を満たす。

---
*Phase: 12-mru*
*Completed: 2026-10-02*
