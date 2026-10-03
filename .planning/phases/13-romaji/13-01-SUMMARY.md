---
phase: 13-romaji
plan: 01
subsystem: romaji
tags: [romaji, rust, katakana, tracer, e2e, snapshot-guard]

requires:
  - phase: 12-mru
    provides: 隔離 DBus E2E の基盤（sekka_session）と、Phase 12 の covered_files に触れない境界
provides:
  - "build_romaji_rules が 197 本（151 + D-205 の46本）。-ye 拗音16・-yi 系13・w 系6・v 行5・l 小書き4・thu/dhu、wi/we は うぃ/うぇ（D-206）"
  - "hiragana_to_katakana が U+3046 U+309B を1文字の U+30F4 に合成（D-207）。ひらがな候補と読みは2文字のまま"
  - "規則表のガード: LEGACY_RULES（151件、087c7a0 から機械生成）と CHANGED_RULES（wi/we の2件）、入力綴りの一意性（rule_map.len() == rules.len() == 197）"
  - "D-212 の入力形の移動（che/tye/java/live/video などが Symbol から HiraganaConvertible へ、vim などは Symbol のまま）と語中大文字の3形目の単体テスト"
  - "e2e/test_romaji_rules.py とトレーサーの E2E（Vaiorin → Ctrl-J → Ctrl-J → Ctrl-K が ヴァイオリン）"
affects: [13-02]

plan_head_before: 6d32c5d721bf774582db5fe659fc4a147142c60c

actuals:
  tokens: 7118
  tasks: 3
  commits: 4

tech-stack:
  added: []
  patterns:
    - "規則表のガードは現行表から機械生成したスナップショット（LEGACY_RULES）と一意性の本数 assert の2本立てで、規則を足す前に緑にしてから足す"
    - "v 行の出力は Unicode エスケープ（U+3046 U+309B）で書き、字形の取り違えをコードポイントの assert とリポジトリ差分の検査で防ぐ"
    - "新規則の E2E は少数の煙テストに絞り、網羅は convert() の単体テストに置く"

key-files:
  created:
    - e2e/test_romaji_rules.py
  modified:
    - libsekka/src/romaji.rs
    - libsekka/src/candidate.rs
    - libsekka/src/conversion.rs

key-decisions:
  - "Task 2 は RED（test、9本が赤）と GREEN（feat）を別コミットにした"
  - "yi の副作用（xyi→xゐ、lyi→lゐ など）はテストで固定せず、ROMA-F 系の持ち越し候補とした（研究 Pitfall 4 / Open Question 1 の推奨どおり）"

requirements-completed: [ROMA-01, ROMA-02, ROMA-03, ROMA-04, ROMA-05, ROMA-06, TEST-06]

coverage:
  - id: D1
    description: "-ye 拗音16綴り（che/tye/she/sye/je/jye/zye/dye/kye/gye/nye/hye/bye/pye/mye/rye）と Tye・kanye が D-205 の出力になる"
    requirement: "ROMA-01"
    verification:
      - kind: unit
        ref: "libsekka/src/romaji.rs#ye_youon_spellings_produce_small_e_youon"
        status: pass
    human_judgment: false
  - id: D2
    description: "v 行は U+3046 U+309B（U+3094 と U+3099 を使わない）、カタカナ候補だけが1文字の U+30F4 になり、隔離 fcitx5 の Ctrl-K で ヴァイオリン が選べる"
    requirement: "ROMA-02"
    verification:
      - kind: unit
        ref: "libsekka/src/romaji.rs#v_row_outputs_use_u3046_u309b_and_never_u3094_or_u3099"
        status: pass
      - kind: unit
        ref: "libsekka/src/candidate.rs#spaced_voiced_mark_after_u_becomes_a_single_vu_in_katakana"
        status: pass
      - kind: unit
        ref: "libsekka/src/candidate.rs#vaiorin_typed_through_the_context_reaches_the_katakana_candidate"
        status: pass
      - kind: e2e
        ref: "e2e/test_romaji_rules.py::test_Vaiorinのカタカナ候補がヴァイオリンになる"
        status: pass
    human_judgment: false
  - id: D3
    description: "whi/wi・whe/we→うぃ/うぇ、who→うぉ、yi/wyi→ゐ、wye→ゑ（wi/we の出力変更を含む）"
    requirement: "ROMA-03"
    verification:
      - kind: unit
        ref: "libsekka/src/romaji.rs#w_series_rules_and_the_new_spellings_of_wi_and_we"
        status: pass
    human_judgment: false
  - id: D4
    description: "-yi 系13本と thu/dhu（てゅ/でゅ）"
    requirement: "ROMA-04"
    verification:
      - kind: unit
        ref: "libsekka/src/romaji.rs#yi_series_produces_small_i_youon"
        status: pass
      - kind: unit
        ref: "libsekka/src/romaji.rs#thu_dhu_produce_teyu_and_deyu"
        status: pass
    human_judgment: false
  - id: D5
    description: "lya/lyu/lyo/lwa が ゃ/ゅ/ょ/ゎ になる"
    requirement: "ROMA-05"
    verification:
      - kind: unit
        ref: "libsekka/src/romaji.rs#l_small_lya_lyu_lyo_lwa_produce_small_kana"
        status: pass
    human_judgment: false
  - id: D6
    description: "既存151規則の出力が wi/we 以外変わらず、入力綴りが一意（197本）で、足さない綴り（dyu・c 行・cye・wha・whu・ye ほか）は従来どおり"
    requirement: "ROMA-06"
    verification:
      - kind: unit
        ref: "libsekka/src/romaji.rs#legacy_rules_keep_their_outputs_except_wi_and_we"
        status: pass
      - kind: unit
        ref: "libsekka/src/romaji.rs#every_rule_input_is_unique_so_rule_map_never_drops_a_rule"
        status: pass
      - kind: unit
        ref: "libsekka/src/romaji.rs#rules_left_out_keep_their_current_output"
        status: pass
    human_judgment: false
  - id: D7
    description: "促音と前方一致の広がり（ttye/jje/vva/wwhe/ccha/ddyu/vv、java/live/video/vim/wine）、D-212 の入力形の移動、語中大文字（kaTye/kaVa）の語幹・送り仮名への分割"
    requirement: "TEST-06"
    verification:
      - kind: unit
        ref: "libsekka/src/romaji.rs#sokuon_reaches_the_new_rules_through_the_generic_rule"
        status: pass
      - kind: unit
        ref: "libsekka/src/romaji.rs#words_spelled_with_the_new_rules_convert_as_intended"
        status: pass
      - kind: unit
        ref: "libsekka/src/conversion.rs#newly_spellable_lowercase_words_move_from_symbol_to_hiragana_convertible"
        status: pass
      - kind: unit
        ref: "libsekka/src/conversion.rs#okurigana_boundary_splits_a_new_rule_into_stem_and_okuri"
        status: pass
    human_judgment: false
  - id: D8
    description: "3層ゲート（cargo test / ctest / pytest e2e）が全て緑"
    requirement: "TEST-06"
    verification:
      - kind: integration
        ref: "workflow.build_command → (cd libsekka && cargo test) → ctest --test-dir fcitx5-sekka/build → (cd e2e && pytest -v)"
        status: pass
    human_judgment: false

duration: 9min
completed: 2026-10-03
status: complete
---

# Phase 13 Plan 01: ローマ字規則の補完 Summary

**本家 kiyoka/sekka の46規則（-ye 拗音・v 行・w 系・-yi 系・thu/dhu・l 小書き）を `build_romaji_rules` に足して `wi`/`we` を うぃ/うぇ に変え、カタカナ候補だけ「う゛」を1文字の「ヴ」に合成した。151件のスナップショットと一意性のガードを規則追加の前に緑にして固め、`Vaiorin` → Ctrl-K が「ヴァイオリン」になることを隔離 fcitx5 の E2E で通した。**

## Performance

- **Duration:** 9 min
- **Started:** 2026-10-03T09:27:50Z
- **Completed:** 2026-10-03T09:36:00Z
- **Tasks:** 3（Task 1 はトレーサー、Task 2 は TDD、Task 3 は単体テストと3層ゲート）
- **Files modified:** 4（`romaji.rs`・`candidate.rs`・`conversion.rs`・新規 `e2e/test_romaji_rules.py`）

## Accomplishments

- 規則表が 151 → 197 本。D-205 の46本ちょうどが増え、消えた入力は無い。`wi`/`we` の出力だけが うぃ/うぇ に変わり（D-206）、ゐ/ゑ は `yi`/`wyi`/`wye` で打てる
- v 行5本は `\u{3046}\u{309B}`（U+3046 U+309B）のエスケープで書き、U+3094・U+3099 は `libsekka/src` の差分にも E2E のファイルにも無い
- `hiragana_to_katakana` に `.replace("\u{3046}\u{309B}", "\u{30F4}")` を1つ足しただけで、ヴ合成はカタカナ候補に閉じる。ひらがな候補と読みは2文字のまま
- ガード: `LEGACY_RULES`（151件、`087c7a0` から機械生成）、`CHANGED_RULES`（`wi`/`we` の2件ちょうど）、`rule_map.len() == rules.len() == 197`。`try_convert`・`is_strictly_convertible`・`new`・`feed` は無変更
- D-212: `che`/`tye`/`she`/`je`/`va`/`whi`/`thu`/`dyi`/`java`/`live`/`video` が `HiraganaConvertible`（旧表では `Symbol`）、`vim`/`vivid`/`web`/`cat`/`the`/`type` は `Symbol` のまま、`wine` は `HiraganaConvertible` のまま
- 語中大文字の3形目: `kaTye` は `CaseBased`・`KanjiWithOkuri` で語幹 `ka`・送り `tye`（か・ちぇ）、`kaVa` も同様。`Tye`/`Va` は `KanjiConvert` で全体が語幹

## Task Commits

1. **Task 1: v 行の規則とヴ合成のトレーサー** - `962c912`（feat。ガード・v 行5本・ヴ合成・E2E を1コミット）
2. **Task 2 RED: 規則グループごとの単体テストと wi/we の期待値** - `6449e1d`（test。9本が赤）
3. **Task 2 GREEN: 41本の追加と wi/we の変更** - `9280fcc`（feat）
4. **Task 3: D-212 の入力形の移動と語中大文字の3形目** - `0438a98`（test）

**Plan metadata:** 続くドキュメントコミット（SUMMARY、STATE、ROADMAP、REQUIREMENTS）

## 実測と申し送り

**Task 1 の E2E の赤（実行前の失敗の行、現行表）:**

```
test_romaji_rules.py:49: AssertionError: Vaiorin: Ctrl-J直後のプリエディットが期待値と不一致
assert [('vあいおりん', 0)] == [('う゛ぁいおりん', 0)]
```

v 行とヴ合成を入れたあとは `test_romaji_rules.py::test_Vaiorinのカタカナ候補がヴァイオリンになる PASSED`。

**ガードの使い捨ての確認（コミットしていない）:** 現行表の `ka` を1本重複させると `every_rule_input_is_unique_so_rule_map_never_drops_a_rule` が FAILED、`dyu` の出力を ぢゅ → じゅ に変えると `legacy_rules_keep_their_outputs_except_wi_and_we` が `input="dyu"` で FAILED になることを見て、元に戻した。Task 2 の RED では `wi` が `left: "ゐ"` / `right: "うぃ"` で赤になり、規則を変えたあと緑になった。

**Ctrl-J 直後の第1候補の実測:** 研究 A1 のとおり。E2E の等値 assert（`Vaiorin` の第1候補が U+3046 U+309B U+3041 に「いおりん」）が通ったので、ミニ辞書の候補で期待値を替えていない。選び直しの候補列には ヴァイオリン（先頭 U+30F4）とひらがなの両方があり、「ウ」＋U+309B を含む候補は無い。Ctrl-K のあとのプリエディットは ヴァイオリン で、先頭の `ord` は 0x30F4。

**`yi` の副作用（テストで固定していない）:** `yi`→ゐ を足したため、規則の無い `xyi`/`lyi`/`fyi`/`vyi`/`cyi`/`qyi` は「先頭の字＋ゐ」になる（研究 Pitfall 4 の実測: `xyi`→`xゐ`、`lyi`→`lゐ`）。研究の推奨どおりテストでは固定しなかった。**ROMA-F 系への持ち越し候補:** `xyi`/`lyi`→ぃ（`lyi` は Mozc にあるが D-205 に無いので足していない）。

**件数:**

- `cargo test`: lib 438 passed（1 ignored）、bin 21 passed、doc 0。計画前は lib 423 で、新しいテストは15本（`romaji.rs` 11・`candidate.rs` 2・`conversion.rs` 2）
- `ctest`: 100% tests passed, 0 tests failed out of 76
- `pytest`: `193 passed, 1 xfailed in 131.44s`（計画時の193件収集に1件増えて194件。xfail は既存の1件）

**13-02 へ（`e2e/test_romaji_rules.py` の形）:**

- 先頭にモジュール docstring（日本語。観測点・`\u` エスケープで書く理由・fixture は `sekka_session` だけ・ROMA-F2）、`from __future__ import annotations`、`import pytest`、`from dbus_helpers import (CONTROL, KEYSYM, candidates_from_client_side_ui, drain_all, drain_until, process_key, send_text)`
- 定数 `_VAIORIN_HIRAGANA` / `_VAIORIN_KATAKANA` / `_UNCOMPOSED_KATAKANA_VU`（U+3046 U+309B の字形は `う゛` のエスケープ）
- 補助関数 `_convert_and_check_committed(conn, addr, queue, romaji, expected_first_preedit)`（Ctrl-J 直後の第1候補・CommitString 無し・候補0件を確認してキューをクリア）と `_enter_reselect(conn, addr, queue)`（`(candidates, cursor)` を返す）。`_contains_hiragana` は13-02 が `test_symbol_number.py` から書き写して足す
- 今あるテストは `test_Vaiorinのカタカナ候補がヴァイオリンになる` の1本。13-02 は `tye`・`java`・`vim` を末尾に足し、`@pytest.mark.e2e`・日本語のテスト名・docstring に D 番号、という並びをそろえる
- ファイル全体に隔離をしない起動の手段やプロセス起動の API の名前、U+3094・U+3099 を書かない（verify が語と文字で検査する）

**VERIFICATION の covered_files:** `libsekka/src/romaji.rs`・`libsekka/src/candidate.rs`・`libsekka/src/conversion.rs`・`e2e/test_romaji_rules.py`・`fcitx5-sekka/README.md`・`fcitx5-sekka/README.en.md` に限る（共有プランニング文書とフェーズ自身の VALIDATION / VERIFICATION は入れない）。このプランで変わった追跡ファイルは先頭の4つだけで、Phase 12 の covered_files と `e2e/conftest.py`・`e2e/dbus_helpers.py` は触れていない。

## Decisions Made

- Task 2 は RED（`test(13-01)`）と GREEN（`feat(13-01)`）を別コミットにした。ガードの `wi` が `ゐ` → `うぃ` で赤になるところまでが RED
- `xyi`/`lyi` の副作用は固定せず持ち越し候補として記録する（上記）

## Deviations from Plan

None - plan executed exactly as written.

止まる条件（a)〜(d)、Task 2 の (a)〜(c)、Task 3 の分類の食い違い）はどれも発火しなかった。ステップ 1 の一意性テストは、計画どおり Task 1 では 151 の本数 assert で置き、v 行を足したところで 156、Task 2 で 197 にした。

## Issues Encountered

None

## User Setup Required

None - no external service configuration required.

## Known Stubs

None（スタブ・プレースホルダー・空データ配線は無い）。

## Threat Flags

None（新しいネットワーク・認証・ファイルアクセスの面は無い。E2E は `sekka_session` だけを使い、`conftest.py` は変えていない）。

## Next Phase Readiness

13-02（E2E の `tye`・`java`・`vim` と `fcitx5-sekka/README.md`・`README.en.md` の `wi`/`we` の段落）に進める。`e2e/test_romaji_rules.py` の骨格と補助関数は上記のとおり。ブロッカーなし。

---
*Phase: 13-romaji*
*Completed: 2026-10-03*

## Self-Check: PASSED

- 作成・変更したファイル（`libsekka/src/romaji.rs`・`candidate.rs`・`conversion.rs`・`e2e/test_romaji_rules.py`）はすべて存在する
- コミット `962c912`・`6449e1d`・`9280fcc`・`0438a98` は `git log --all` に存在し、`plan_head_before` からの実測は4件
- `build_romaji_rules` の `rule!` は197本、`libsekka/src` と E2E の差分に U+3094・U+3099 は無く、`fe19415` からの変更追跡ファイルは4つだけ
