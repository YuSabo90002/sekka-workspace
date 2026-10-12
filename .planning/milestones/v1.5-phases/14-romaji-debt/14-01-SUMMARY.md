---
phase: 14-romaji-debt
plan: 01
subsystem: romaji
tags: [rust, libsekka, romaji, fuzzy, integration-test, tech-debt]

requires:
  - phase: 13-romaji
    provides: "ローマ字197規則（D-205〜D-212）、逆表 kana_romaji.rs、13-REVIEW の IN-01〜03"
provides:
  - "規則 xyi/lyi→ぃ・vyi→う゛ぃ（U+3046 U+309B U+3043）で「字＋ゐ」の誤出力が消えた。build_romaji_rules は200本"
  - "本番のローマ字→かな変換の唯一の入口 romaji::romaji_to_kana（自由関数）。context.rs の4か所とテストが同じ関数を通る"
  - "逆表の ゐ→wi／ゑ→we を意図どおりとする決定の記録と、yuwe／Yuwe／awi／wido の到達テスト（libsekka/tests/romaji_debt.rs）"
affects: [phase-15, phase-16, ROMA-F, ROMA-F2]

actuals:
  tokens: 6155
  tasks: 3
  commits: 6
plan_head_before: 417bd0d7c8cf24324989dc49994b45552ad16a99
commits: 6

tech-stack:
  added: []
  patterns:
    - "テストは変換手順や索引の作り方を写さず、本番の関数（romaji_to_kana、write_dict）を通す"
    - "規則の追加は旧表と新表の convert()/is_strictly_convertible の差分走査で、変わるのが名指しの綴りだけであることを実測してから固定する"
    - "逆表を一時的に壊してテストが赤になることを確かめる（空振りしない確認）"

key-files:
  created:
    - libsekka/tests/romaji_debt.rs
  modified:
    - libsekka/src/romaji.rs
    - libsekka/src/context.rs
    - libsekka/src/conversion.rs
    - libsekka/src/kana_romaji.rs
    - .planning/PROJECT.md

key-decisions:
  - "D-213: xyi/lyi→ぃ、vyi→う゛ぃ（U+3046 U+309B U+3043）を Mozc に合わせて足す。字＋ゐ は固定しない"
  - "D-214: fyi/cyi/qyi は直さず現状（fゐ/cゐ/qゐ）を rules_left_out_keep_their_current_output に固定する（ROMA-F 系の持ち越し）"
  - "D-216: SekkaContext::romaji_to_kana を romaji.rs の公開自由関数へ移し、context.rs は置き換えだけ。romaji.rs のテスト補助 convert() も本番の関数を呼ぶだけにした"
  - "D-217/D-218: 逆表の ゐ→wi／ゑ→we は意図どおり。あいまい層の受け皿として残し、向きの直しは ROMA-F2（マスター辞書の再生成と同時）"

patterns-established:
  - "統合テストは libsekka/tests/ に置き、公開 API（SekkaContext、write_dict、ImmutableFileDict::open）だけで辞書と打鍵を組む。TempDir は ctx より先に宣言して保持する"

requirements-completed: [ROMA-07, ROMA-08, ROMA-09]

coverage:
  - id: D1
    description: "xyi/lyi が ぃ、vyi が う゛ぃ（U+3046 U+309B U+3043）になり、先頭大文字・後続母音つきも同じで、出力に ゐ・U+3094・U+3099 を含まず is_strictly_convertible が true"
    requirement: "ROMA-09"
    verification:
      - kind: unit
        ref: "libsekka/src/romaji.rs#romaji::tests::xyi_lyi_vyi_have_their_own_rules_so_yi_no_longer_leaks_a_wi_kana"
        status: pass
    human_judgment: false
  - id: D2
    description: "Vyi → Ctrl-J → Ctrl-J → select_katakana で プリエディットが ヴィ（U+30F4 U+30A3）になる。公開 API だけで通すトレーサー"
    requirement: "ROMA-09"
    verification:
      - kind: integration
        ref: "libsekka/tests/romaji_debt.rs#vyi_reaches_the_katakana_vi_candidate"
        status: pass
    human_judgment: false
  - id: D3
    description: "fyi/cyi/qyi が現状の fゐ/cゐ/qゐ のまま固定され、vy で始まる他の入力（vya vyu vye vyo vyn vyk vyy vy）の出力が vyi 追加の前後で変わらない"
    requirement: "ROMA-09"
    verification:
      - kind: unit
        ref: "libsekka/src/romaji.rs#romaji::tests::rules_left_out_keep_their_current_output"
        status: pass
      - kind: unit
        ref: "libsekka/src/romaji.rs#romaji::tests::vy_becoming_a_prefix_does_not_change_the_other_vy_inputs"
        status: pass
    human_judgment: false
  - id: D4
    description: "規則は200本で入力が一意、1dcbec1 の197本の（入力, 出力）の組が全て残り増えたのが xyi/lyi/vyi の3組ちょうど。151件のスナップショットと v 行の字形テストは本体無変更で緑"
    requirement: "ROMA-09"
    verification:
      - kind: unit
        ref: "libsekka/src/romaji.rs#romaji::tests::every_rule_input_is_unique_so_rule_map_never_drops_a_rule"
        status: pass
      - kind: unit
        ref: "libsekka/src/romaji.rs#romaji::tests::legacy_rules_keep_their_outputs_except_wi_and_we"
        status: pass
      - kind: unit
        ref: "libsekka/src/romaji.rs#romaji::tests::v_row_outputs_use_u3046_u309b_and_never_u3094_or_u3099"
        status: pass
    human_judgment: false
  - id: D5
    description: "romaji_to_kana が romaji.rs の自由関数で、context.rs の4か所と conversion.rs・romaji.rs のテストが同じ関数を呼び、kana_of の写しが無い。okurigana 分割のテストに kaVyi が入っている"
    requirement: "ROMA-08"
    verification:
      - kind: unit
        ref: "libsekka/src/conversion.rs#conversion::tests::okurigana_boundary_splits_a_new_rule_into_stem_and_okuri"
        status: pass
      - kind: integration
        ref: "libsekka/tests/romaji_debt.rs#vyi_reaches_the_katakana_vi_candidate"
        status: pass
    human_judgment: false
  - id: D6
    description: "yuwe／Yuwe で読み ゆゑ の語があいまい層から候補に出る。awi／wido で ゐ 側も届く。索引側の綴り ゆゑ→yuwe・あゐ→awi。逆表を壊すと赤になる"
    requirement: "ROMA-07"
    verification:
      - kind: integration
        ref: "libsekka/tests/romaji_debt.rs#yuwe_reaches_a_word_whose_reading_is_yuwe_through_the_fuzzy_layer"
        status: pass
      - kind: integration
        ref: "libsekka/tests/romaji_debt.rs#awi_and_wido_reach_words_whose_readings_have_wi"
        status: pass
      - kind: unit
        ref: "libsekka/src/kana_romaji.rs#kana_romaji::tests::yuwe_romanizes_the_old_we_kana_as_we"
        status: pass
    human_judgment: false
  - id: D7
    description: "3層ゲート（build_command のあと cargo test / ctest / pytest）と cargo fmt --check・cargo clippy --all-targets -- -D warnings が全て緑"
    verification:
      - kind: integration
        ref: "workflow.build_command && workflow.test_command（cargo test lib 441・bin 21・統合 3、ctest 76、pytest 196 passed + 1 xfailed）"
        status: pass
    human_judgment: false

duration: 6min
completed: 2026-10-11
status: complete
---

# Phase 14 Plan 01: ローマ字の負債整理 Summary

**`xyi`/`lyi`/`vyi` に専用規則を足して「字＋ゐ」の誤出力を直し、本番の `romaji_to_kana` を自由関数にして `context.rs` とテストが同じ関数を通るようにし、逆表の ゐ→wi／ゑ→we を意図どおりと記録して `yuwe` の到達を公開 API だけの統合テストで固定した。**

## Performance

- **Duration:** 6 min
- **Started:** 2026-10-11T04:51:47Z
- **Completed:** 2026-10-11T04:58:00Z
- **Tasks:** 3（Task 1 はトレーサー、Task 2 は TDD）
- **Files modified:** 6（コード5、`.planning/PROJECT.md` 1）

## Accomplishments

- ROMA-09: `xyi`→ぃ、`lyi`→ぃ、`vyi`→U+3046 U+309B U+3043 を `rule!` に足した（D-213）。`Vyi` → Ctrl-J → Ctrl-J → カタカナ候補が U+30F4 U+30A3（ヴィ）になることを統合テストで確認。規則は200本で一意、`1dcbec1` の197組は全て残り、増えたのはこの3組だけ
- ROMA-08: `SekkaContext::romaji_to_kana` を `romaji.rs` の公開自由関数へ移し、`context.rs` は use の差し替え・4か所の `self.` 外し・メソッド削除の3つだけ（`1dcbec1` の版に機械的に当てた結果と1文字も違わない）。`conversion.rs` のテストの写し `kana_of` を消し、`romaji.rs` のテスト補助 `convert()` も本番の関数を呼ぶだけにした。`kaVyi` を okurigana 分割のテストに足した
- ROMA-07: 逆表の WA 行に ROMA-07・D-217・ROMA-F2 を添えたコメントを足し（向きと欠落は不変）、`yuwe`／`Yuwe` で読み「ゆゑ」の語が、`awi`／`wido` で ゐ 読みの語が、あいまい層から候補に出ることを `libsekka/tests/romaji_debt.rs` で固定。PROJECT.md の Key Decisions に D-217/D-218 の1行を足し、ローマ字規則の行を200本に直した

## 実測の記録（プランが SUMMARY への記載を求めたもの）

### Task 1: トレーサーの赤と D-215 のガード

- D-215 のガード `vy_becoming_a_prefix_does_not_change_the_other_vy_inputs` は、`vyi` を足す前の表で緑だった（`1 passed`）。足した後も緑
- トレーサーの赤（規則 `vyi` を足す前）: `libsekka/tests/romaji_debt.rs:25:5` の `assert_eq!(ctx.get_preedit(), "\u{3046}\u{309B}\u{3043}")` が `left: "vゐ"` / `right: "う゛ぃ"` で FAILED。自由関数・配線・規則を足すと緑
- Task 1 完了時の `cargo test`: lib 439 passed・1 ignored、bin 21、統合 1

### Task 2: ROMA-09 の赤と差分走査

- 赤（規則 `xyi`/`lyi` を足す前、RED コミット 5facc0f）: `romaji::tests::xyi_lyi_vyi_have_their_own_rules_so_yi_no_longer_leaks_a_wi_kana` が `left: "xゐ"` / `right: "ぃ"` で FAILED（assert の失敗で、構文エラーや収集ゼロではない）。D-214 の3組（`fyi`→fゐ・`cyi`→cゐ・`qyi`→qゐ）を含む `rules_left_out_keep_their_current_output` は足す前から緑
- D-215 の差分走査（実装後の表で取り直した。リポジトリ外の使い捨てクレート、依存なし、実行後に削除）:

```
total=637420
convert_diff=171 (len3=3 len4=168)
strict false->true=48 true->false=0
diff_without_named_substring=0 first20=[]
```

  計画時の実測（total=637420、convert 差171、strict 差48 すべて false→true）と一致。`xyi`/`lyi`/`vyi` を部分文字列に含まない入力の差は0件（D-215 の止める条件は発火せず）

### Task 3: 空振りしないことの確認

逆表を一時的に壊して実行し、戻した（`git diff 1dcbec1 -- libsekka/src/kana_romaji.rs` はコメント追加とテスト追加だけ）:

```
== ("ゑ","we") -> ("ゑ","ye")
test yuwe_reaches_a_word_whose_reading_is_yuwe_through_the_fuzzy_layer ... FAILED
test kana_romaji::tests::yuwe_romanizes_the_old_we_kana_as_we ... FAILED
== ("ゐ","wi") -> ("ゐ","yi")
test awi_and_wido_reach_words_whose_readings_have_wi ... FAILED
```

### 3層ゲートの件数（`build_command` のあと）

- `cargo test`: lib 441 passed・0 failed・1 ignored、bin 21 passed、統合（`romaji_debt`）3 passed、doc-test 0
- `ctest`: `100% tests passed, 0 tests failed out of 76`
- `pytest`: `196 passed, 1 xfailed in 132.08s`
- `cargo fmt --check`・`cargo clippy --all-targets -- -D warnings`: 緑

## Task Commits

各タスクを原子的にコミットした（TDD の Task 2 は赤・緑・リファクタの順）:

1. **Task 1（トレーサー）: Vyi → ヴィ を romaji_to_kana の自由関数と規則 vyi で通す** - `8291a92`（feat）
2. **Task 2 赤: xyi/lyi/vyi の単体テストと fyi/cyi/qyi の現状固定** - `5facc0f`（test）
3. **Task 2 緑: 規則 xyi/lyi と convert() の写しの削除** - `098a6c6`（feat）
4. **Task 2 リファクタ: conversion.rs のテストから kana_of を消し kaVyi を足す** - `73bdf6e`（refactor）
5. **Task 3: 逆表の決定のコメントと yuwe/awi/wido の統合テスト** - `6f261e8`（feat）
6. **Task 3: PROJECT.md の Key Decisions と規則数** - `dabac6a`（docs）

**Plan metadata:** 本 SUMMARY とともにコミット（docs: complete plan）

## Files Created/Modified

- `libsekka/src/romaji.rs` - 自由関数 `romaji_to_kana`、規則 `xyi`/`lyi`/`vyi`、ROMA-09・D-214・D-215 のテスト、`convert()` を本番の関数に寄せた
- `libsekka/src/context.rs` - `romaji_to_kana` の自由関数への置き換え（use、4か所の呼び出し、メソッド削除）だけ
- `libsekka/src/conversion.rs` - テストの `kana_of` を削除し `romaji_to_kana` を呼ぶ。`kaVyi` の行
- `libsekka/src/kana_romaji.rs` - WA 行の決定のコメントと `yuwe_romanizes_the_old_we_kana_as_we`
- `libsekka/tests/romaji_debt.rs` - 新規の統合テスト3本と補助関数 `candidates_for`
- `.planning/PROJECT.md` - Key Decisions の1行（D-217/D-218）、ローマ字規則の行（200本）

## Decisions Made

- 計画の決定（D-213〜D-218）に従った。実装中に新しい決定は無い
- 持ち越し候補（Phase 14 の境界の外のため触っていない）:
  - `fuzzy.rs` のテスト `kunrei_kanzi_and_hepburn_kanji_convert_to_the_same_kana` の中の変換手順の写し（`romaji.rs` と `conversion.rs` と同種）
  - D-214 の `fyi`/`cyi`/`qyi` と Deferred Ideas の `cyi`→ちぃ・`xye`/`lye`・`vya` 系（ROMA-F 系。直すときは `rules_left_out_keep_their_current_output` の期待値を変える）
  - 逆表の ゐ/ゑ の向きと欠落エントリ（ROMA-F2、マスター辞書の再生成と同時）

## Deviations from Plan

None - plan executed exactly as written.

補足（逸脱ではない運用上の事実）:

- Task 2 は `tdd="true"` なので、プランの1コミットではなく赤（`test`）→緑（`feat`）→`refactor` の3コミットに分けた。`conversion.rs` の変更は規則の追加と独立なので別コミットにした
- プランの `<verify>` のコマンドは `<automated>` を抜き出して root から実行した。Task 3 の1本目だけ、出力を `mktemp` でなくスクラッチパッドの固定ファイルに書くよう冒頭の1語を替えて流した（中身は同一）
- ツリー全体の `tdd-red-evidence` 検証（`TDD_MODE`）は dispatch から渡されなかったので使っていない。赤は assert の失敗（`left: "xゐ"`）で目視確認した

## Issues Encountered

None

## Authentication Gates

None

## Known Stubs

None

## Threat Flags

None - 新しい入力経路・信頼境界・依存を作っていない（`Cargo.toml` 無変更、`tempfile` は既存の dev-dependency）。

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Phase 15・16 に渡すもの: `context.rs` は `romaji_to_kana` の置き換え以外を変えていない。`covered_files` は ROADMAP の方針どおり `romaji.rs`・`kana_romaji.rs`・`conversion.rs`・`libsekka/tests/romaji_debt.rs` と Phase 14 の PLAN/SUMMARY に限り、`context.rs` と `.planning/PROJECT.md`・`REQUIREMENTS.md`・`ROADMAP.md`・`STATE.md`・`14-VALIDATION.md` は入れない。ROMA-08 の `context.rs` 側は、`cargo test` の挙動（トレーサーの統合テストと既存の context テスト）と、`1dcbec1` の版に3つの置き換えだけを当てた結果との文字単位の一致で検証した。VERIFICATION は `code-review --fix` の後に回す
- 変更した追跡ファイルは `romaji.rs`・`context.rs`・`conversion.rs`・`kana_romaji.rs`・新規 `libsekka/tests/romaji_debt.rs` と `.planning/` のみ（`candidate.rs`・`fuzzy.rs`・README・`spec.md`・`e2e/`・`fcitx5-sekka/` は無変更）
- STATE の `completed_phases` は Phase 14 の完了前なので 0 のまま（state 系コマンド実行後に確認する）

---
*Phase: 14-romaji-debt*
*Completed: 2026-10-11*

## Self-Check: PASSED

- `libsekka/tests/romaji_debt.rs` が存在し、コミット 8291a92・5facc0f・098a6c6・73bdf6e・6f261e8・dabac6a が `git log` にある
- 各タスクの `<automated>` 検証（Task 1: 2本、Task 2: 2本、Task 3: 2本）が終了コード 0
- `git rev-list --count 417bd0d..HEAD` は 6（本 SUMMARY の前）
