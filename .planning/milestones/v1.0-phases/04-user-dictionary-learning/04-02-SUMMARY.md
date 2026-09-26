---
phase: 04-user-dictionary-learning
plan: 02
subsystem: dictionary
tags: [rust, sled, fetch_and_update, c-abi, ffi, cas, user-dict]

# Dependency graph
requires:
  - phase: 04-user-dictionary-learning (plan 01)
    provides: D-98の保存タイミング決定（② save()フックのみ）とD-98ベースライン実測
provides:
  - "trait Dictionaryへの既定実装つきsave()（読み取り専用辞書は無害なOk(())）"
  - "UserDictのDictionaryトレイト経由save()（UserDict::save()＝self.db.flush()への委譲）"
  - "SekkaContext::save_dictionaries()（保持する全辞書のsave()を呼ぶ集約メソッド）"
  - "実効を持つsekka_context_save_dictionaries()（0=成功/非0=エラーを実際に返す）"
  - "新規sekka_dictionary_save(SekkaDictionaryFfi*)（入力コンテキストなしでも辞書ハンドル単体を保存できるAPI）"
  - "fetch_and_updateによるCAS原子化されたrecord_selection（lost update解消、D-103）"
affects: [04-03-dump-and-observability, 04-04-save-hook-wiring, 04-05-docs-and-concerns]

# Actuals (#2632)
actuals:
  tokens: 6361
  tasks: 3
  commits: 6

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "「既定実装+オーバーライド」構造の4件目の実例（record_selection/roman_bucket/symspell_bucketに続きsave）"
    - "sled::Tree::fetch_and_updateによるCASでread-modify-writeを原子化し、失敗時は変更前バイト列をSomeで返してキー削除を回避するパターン"
    - "C ABI境界で辞書ハンドル単位のAPI（sekka_dictionary_save）を新設し、入力コンテキスト依存の穴（sekka_context_save_dictionariesがSekkaContextFfi*を要求する）を構造的に塞ぐ"

key-files:
  modified:
    - libsekka/src/dictionary/mod.rs
    - libsekka/src/dictionary/user_dict.rs
    - libsekka/src/dictionary/immutable_dict.rs
    - libsekka/src/context.rs
    - libsekka/src/capi.rs

key-decisions:
  - "sekka_dictionary_save(SekkaDictionaryFfi*)を新設する側で確定（RESEARCH Open Questions #1 RESOLVED、A1の評価どおり）。SekkaEngine::save()のoverride（04-04）はこの新API経由でuserDict_を直接保存し、代表コンテキスト経由（『SekkaStateが1つも存在しない瞬間に辿る先が無い』問題が起きうる案）は採らない"
  - "record_selectionのCAS化で不要になったUserDict::store_entriesを削除した。load_entriesはlookupがまだ使うため残した（cargo clippy -- -D warningsのdead_code検出を踏まえた判断、プラン<action>(d)どおり）"

patterns-established:
  - "fetch_and_updateのクロージャがNoneを返すとキー削除になる罠（sled 0.34.7 tree.rs:715-738）を避けるため、デシリアライズ/シリアライズ失敗時は`old.map(|b| b.to_vec())`で変更前バイト列をSomeとして返し、エラーはクロージャ外の変数にキャプチャしてfetch_and_update後に伝播する"

requirements-completed: [FR-012, FR-013]

coverage:
  - id: D1
    description: "trait DictionaryにDefault実装つきsave()を足し、UserDictがUserDict::save()へ委譲し、SekkaContext::save_dictionaries()が保持する全辞書へ委譲する（1つ失敗しても最初のエラーを保持しつつ残りを試行、辞書0件はOk(())、冪等）"
    requirement: "FR-013"
    verification:
      - kind: unit
        ref: "libsekka/src/context.rs#save_dictionariesは辞書が無いときOkを返す"
        status: pass
      - kind: unit
        ref: "libsekka/src/context.rs#save_dictionariesは全辞書のsaveを呼ぶ"
        status: pass
      - kind: unit
        ref: "libsekka/src/context.rs#save_dictionariesは最初のエラーを返しつつ後続の辞書も試行する"
        status: pass
      - kind: unit
        ref: "libsekka/src/dictionary/user_dict.rs#UserDictのトレイト経由のsaveがOkを返す"
        status: pass
      - kind: unit
        ref: "libsekka/src/dictionary/user_dict.rs#save_dictionaries相当を2回呼んでも辞書の中身が変わらない"
        status: pass
      - kind: unit
        ref: "libsekka/src/dictionary/immutable_dict.rs#ImmutableFileDictのsaveは何もせずOkを返す"
        status: pass
    human_judgment: false
  - id: D2
    description: "sekka_context_save_dictionaries()を常時0返却のスタブから実効化し（NULL=非0、辞書0件=0、失敗する辞書を含めば非0）、辞書ハンドル単位の新規sekka_dictionary_save()を新設した。両方ともcatch_unwindでパニック境界を張り、cbindgen生成ヘッダに現れることを確認した"
    requirement: "FR-013"
    verification:
      - kind: unit
        ref: "libsekka/src/capi.rs#sekka_context_save_dictionariesはNULLで非0を返す"
        status: pass
      - kind: unit
        ref: "libsekka/src/capi.rs#sekka_context_save_dictionariesは辞書無しのコンテキストで0を返す"
        status: pass
      - kind: unit
        ref: "libsekka/src/capi.rs#sekka_context_save_dictionariesはユーザー辞書を載せたコンテキストで0を返す"
        status: pass
      - kind: unit
        ref: "libsekka/src/capi.rs#sekka_dictionary_saveはNULLで非0を返す"
        status: pass
      - kind: unit
        ref: "libsekka/src/capi.rs#sekka_dictionary_saveはユーザー辞書ハンドルで0を返す"
        status: pass
      - kind: other
        ref: "cargo cinstall後の.sekka-prefix/include/sekka/sekka.hにsekka_dictionary_save/sekka_context_save_dictionariesが両方出現（grep確認）"
        status: pass
    human_judgment: false
  - id: D3
    description: "record_selectionのread-modify-writeをsled::Tree::fetch_and_updateによる単一CAS操作へ置き換えた。8スレッド×100回で頻度がちょうど800になり（folded todo record-selection-lost-updateの解消）、デシリアライズ失敗時もキーが削除されず元のバイト列が残り、roman_index/symspell_indexの索引フック2本は無改変で生きている"
    requirement: "FR-012"
    verification:
      - kind: unit
        ref: "libsekka/src/dictionary/user_dict.rs#record_selectionを2回呼ぶと頻度が2になる"
        status: pass
      - kind: unit
        ref: "libsekka/src/dictionary/user_dict.rs#record_selectionは同じ読みの別の語を足しても既存の頻度を保つ"
        status: pass
      - kind: unit
        ref: "libsekka/src/dictionary/user_dict.rs#record_selectionは8スレッド各100回で頻度がちょうど800になる"
        status: pass
      - kind: unit
        ref: "libsekka/src/dictionary/user_dict.rs#record_selectionは壊れた値のキーを削除せずエラーを返す"
        status: pass
      - kind: unit
        ref: "libsekka/src/dictionary/user_dict.rs（既存の索引テスト6本: record_selectionで新規読みが索引へ増分追加される 等）"
        status: pass
    human_judgment: false

# Metrics
duration: single-session
completed: 2026-09-26
status: complete
---

# Phase 4 Plan 2: 保存経路の実効化とrecord_selectionのCAS原子化 Summary

**`sekka_context_save_dictionaries()`の常時0返却スタブを実効化し、辞書ハンドル単位の`sekka_dictionary_save()`を新設、`record_selection`をsledの`fetch_and_update`でCAS原子化してlost updateを解消した**

## Performance

- **Duration:** single-session
- **Tasks:** 3/3 完了
- **Files modified:** 5（`libsekka/src/dictionary/mod.rs`, `user_dict.rs`, `immutable_dict.rs`, `libsekka/src/context.rs`, `libsekka/src/capi.rs`）

## Accomplishments
- `trait Dictionary`に既定実装つき`save()`を足し（読み取り専用辞書は無害な`Ok(())`）、`UserDict`がこれを既存の`UserDict::save()`（`self.db.flush()`）へ委譲、`SekkaContext::save_dictionaries()`が保持する全辞書へ委譲する集約メソッドとして新設された（D-102）
- `sekka_context_save_dictionaries()`が常時`0`を返すだけのスタブから、C ABI契約書（`libsekka-capi.md:242-243`）どおり実際の成否（0=成功/非0=エラー）を返すようになった。入力コンテキストが1つも無い状態でも保存できるよう、辞書ハンドル単体を保存する新規`sekka_dictionary_save(SekkaDictionaryFfi*)`を`sekka_free_dictionary`の直後に新設した
- `record_selection`のread-modify-writeを`sled::Tree::fetch_and_update`による単一のCAS操作へ置き換え、folded todo `record-selection-lost-update`が指摘していたlost updateを解消した。8スレッド×各100回の並行記録で頻度がちょうど800になることを回帰テストで固定した（CAS化前は実測204だった）

## Task Commits

Each task was executed via RED→GREEN TDD cycles, producing 2 commits per task:

1. **Task 1: `Dictionary::save()`と`SekkaContext::save_dictionaries()`（D-102）**
   - `6d7c4f3` test（RED） — save_dictionaries/Dictionary::saveがまだ存在せず、E0407×1・E0599×7でコンパイルエラー
   - `12ba505` feat（GREEN） — 実装後、`cargo test --lib save` 6/6 pass
2. **Task 2: C ABI保存関数2本（D-102）**
   - `b72ddeb` test（RED） — sekka_dictionary_saveが存在せずE0425×2でコンパイルエラー
   - `595cfd7` feat（GREEN） — 実装後、`cargo test --lib sekka_` 5/5 pass、`cargo cinstall`成功
3. **Task 3: `record_selection`のCAS原子化（D-103）**
   - `e216ab9` test（RED） — 8スレッド×100回テストが実測 left:204, right:800 で失敗（lost updateを機械的に固定）
   - `3994146` feat（GREEN） — `fetch_and_update`実装後、`cargo test --lib user_dict` 19/19 pass（8スレッドテストを含む）

**Plan metadata:** 本コミット（`docs(04-02)`）

## Files Created/Modified
- `libsekka/src/dictionary/mod.rs` - `trait Dictionary`へ`save()`（既定実装`Ok(())`）を追加
- `libsekka/src/dictionary/user_dict.rs` - トレイト経由`save()`の委譲、`record_selection`を`fetch_and_update`で原子化、不要になった`store_entries`を削除
- `libsekka/src/dictionary/immutable_dict.rs` - 既定実装を継承したままであることを確認するテストのみ追加（本体コードは無変更）
- `libsekka/src/context.rs` - `SekkaContext::save_dictionaries()`を新設、`MockDictionary`へ`save()`呼び出しカウンタと失敗フラグを追加
- `libsekka/src/capi.rs` - `sekka_context_save_dictionaries`を実効化、`sekka_dictionary_save`を新設

## Decisions Made
- `sekka_dictionary_save`を辞書ハンドル直接API側で新設する決定を確定させた（RESEARCH Open Questions #1 RESOLVED）。`SekkaEngine::save()`のoverride（04-04が実装）はこの新APIを`userDict_`に対して呼ぶ形になり、代表コンテキスト経由の案（`SekkaState`不在時に辿る先が無くなりうる、A1）は採らない
- `record_selection`のCAS化で呼び出し元を失った`store_entries`を削除した。`load_entries`は`lookup`がまだ使うため残した

## Deviations from Plan

**境界外ファイルを1つ触った（テストのみ・オーケストレータが検出して追記）**

`libsekka/src/dictionary/immutable_dict.rs` を変更したが、このファイルは本プランの
`files_modified`（`dictionary/mod.rs` / `dictionary/user_dict.rs` / `context.rs` / `capi.rs`）に
含まれていない。変更は `#[cfg(test)]` 配下のテスト1件の追加のみで、製品コードは1行も変わっていない
（`ImmutableFileDictのsaveは何もせずOkを返す`、save 前後でファイル長と mtime が変わらないことを表明する）。

追加の理由は妥当である: 本プランの must_have「D-98: 読み取り専用辞書（`ImmutableFileDict`）に対する
`save()` は何もせず `Ok(())` を返し、保存経路がマスター辞書を書き換えない」は、`ImmutableFileDict` の
テストモジュールからでなければ直接表明できない。したがって逸脱の中身ではなく、**宣言境界の記録漏れ**が
問題である。

当初この節は「None - plan executed exactly as written」と書かれていた。これは事実と違い、
検証フェーズが SUMMARY を突き合わせるときに誤った前提を与えるため訂正した（Phase 02.1 で
`dict_format.rs` が同じ形の境界外変更を記録した先例に倣う）。

## Issues Encountered
None.

## Follow-up: WR-01 (found and fixed after this plan completed)

This plan's `fetch_and_update` rewrite of `record_selection` (Task 3, commit `3994146`) introduced
a narrow correctness defect that this phase's own code review (`04-REVIEW.md`) found later:
`serialize_error` was declared once outside the `fetch_and_update` closure and was never reset per
CAS-retry invocation, so a losing attempt that hit a transient deserialization failure could leave
a stale `Some(error)` behind even after a later retry succeeded cleanly against fresh data —
`record_selection` would then report `Err` for a write that had actually persisted correctly. It
did not lose data (both error branches already returned `old.map(|b| b.to_vec())`, never bare
`None`), and it was dormant in practice (`context.rs`'s sole caller discards the `Result` via
`let _ = ...` per D-35), but it violated the weaker contract that a returned `Err` means "did not
happen."

`04-VERIFICATION.md` flagged this as the phase's one SC4 gap (3/4 truths verified). It was fixed in
the gap-closure follow-up `04-GAP-WR01` (commit `31074bb`, not a numbered plan) by resetting
`serialize_error = None;` as the first statement inside the closure — exactly the one-line fix
`04-REVIEW.md` WR-01 proposed. See `04-REVIEW.md`'s WR-01 "Status: RESOLVED" note for verification
detail and the honest accounting of why no new deterministic regression test was added (the exact
losing-then-winning CAS interleaving requires a genuine thread race with no available
synchronization seam).

## User Setup Required
None - no external service configuration required。

## Next Phase Readiness
- 04-03（`sekka-dict-tool dump`サブコマンド）は本プランの変更と独立して着手できる（`libsekka/bin/sekka-dict-tool.rs`は本プランのfiles_modified対象外）
- **04-04への申し送り:** `SekkaEngine::save()`のoverride実装で`sekka_dictionary_save(SekkaDictionaryFfi*)`を呼ぶ際、`fcitx5-sekka/src/sekka.h`の手書き前方宣言（cbindgenとは自動同期されない）へ以下の1行を追加する必要がある:
  ```cpp
  int sekka_dictionary_save(SekkaDictionaryFfi *dict);
  ```
  cbindgen生成ヘッダ（`.sekka-prefix/include/sekka/sekka.h`）には既に`int sekka_dictionary_save(struct SekkaSekkaDictionaryFfi *dict);`として出現している（本セッションで確認済み）ので、シグネチャはそちらを参照すること
- `libsekka/`は`cargo test --lib`313/313・`cargo clippy -- -D warnings`・`cargo fmt --check`のいずれも無警告。`fcitx5-sekka/`のビルド（`cmake --build`）とctest（21/21）も本変更後に退行なしを確認済み
- `.planning/REQUIREMENTS.md`のFR-012/FR-013は本プラン実行前後で`Pending`のまま変更していない（shared-idゲート `requirements.ready-ids` が0/2 readyと報告したため`requirements.mark-complete`を呼んでいない。04-03/04-04/04-05のSUMMARY完了を待つ）

## Self-Check: PASSED

- `[ -f libsekka/src/dictionary/mod.rs ]` → FOUND
- `[ -f libsekka/src/dictionary/user_dict.rs ]` → FOUND
- `[ -f libsekka/src/dictionary/immutable_dict.rs ]` → FOUND
- `[ -f libsekka/src/context.rs ]` → FOUND
- `[ -f libsekka/src/capi.rs ]` → FOUND
- `git log --oneline --all | grep -q 6d7c4f3` → FOUND
- `git log --oneline --all | grep -q 12ba505` → FOUND
- `git log --oneline --all | grep -q b72ddeb` → FOUND
- `git log --oneline --all | grep -q 595cfd7` → FOUND
- `git log --oneline --all | grep -q e216ab9` → FOUND
- `git log --oneline --all | grep -q 3994146` → FOUND
- `cargo test --lib` (libsekka) → 313 passed; 0 failed
- `cargo clippy -- -D warnings` / `cargo fmt --check` → 無警告
- `git diff --name-only HEAD~6..HEAD -- libsekka/Cargo.toml libsekka/Cargo.lock` → 空（依存追加なし）
- `.planning/REQUIREMENTS.md` の FR-012/FR-013 が Pending のまま → 確認済み（次ステップで再検証）

---
*Phase: 04-user-dictionary-learning*
*Completed: 2026-09-26*
