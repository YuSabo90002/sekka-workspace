---
phase: 13-romaji
verified: 2026-10-03T00:00:00Z
status: passed
score: 5/5 must-haves verified
covered_files:
  - ".planning/phases/13-romaji/13-01-PLAN.md"
  - ".planning/phases/13-romaji/13-01-SUMMARY.md"
  - ".planning/phases/13-romaji/13-02-PLAN.md"
  - ".planning/phases/13-romaji/13-02-SUMMARY.md"
  - "libsekka/src/romaji.rs"
  - "libsekka/src/candidate.rs"
  - "libsekka/src/conversion.rs"
  - "e2e/test_romaji_rules.py"
  - "fcitx5-sekka/README.md"
  - "fcitx5-sekka/README.en.md"
covered_digest: "v1:sha256:60df8068706f7281dc230ede5bb4ee9296f88ee2a77e3d61493413ca189ceba9"
behavior_unverified: 0
overrides_applied: 0
re_verification: false
---

# Phase 13: ローマ字規則の補完 検証レポート

**Phase Goal:** 本家 kiyoka/sekka の非 AZIK 表にある -ye 拗音・v 行・w 系・-yi 系・t/d 系・`l` 小書きを打てるようになり、本家と他 IME で割れる規則は他3 IME（ddskk・libskk・Mozc）に寄せる。既存の規則の出力は `wi`/`we` 以外変わらない
**Verified:** 2026-10-03
**Status:** passed
**Re-verification:** No — 初回検証

SUMMARY の主張は採用せず、コードとテストを直接確認した。

## Goal Achievement

### Observable Truths（ROADMAP の Success Criteria）

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | -ye 拗音16綴りを打てる | ✓ VERIFIED | `romaji.rs` に `che/tye/she/sye/je/jye/zye/dye/kye/gye/nye/hye/bye/pye/mye/rye` の16本の `rule!` が出力どおり存在。`ye_youon_spellings_produce_small_e_youon`（`Tye`・`kanye` を含む）が通過 |
| 2 | v 行がひらがなで「う゛」系の2文字、カタカナ候補で1文字の「ヴ」。`Vaiorin` → 「ヴァイオリン」 | ✓ VERIFIED | `vu/va/vi/ve/vo` は `\u{3046}\u{309B}` ＋ 小書き母音でエスケープ表記。`hiragana_to_katakana` が +0x60 の前に `\u{3046}\u{309B}`→`\u{30F4}` を置換。単体3本（`v_row_outputs_use_u3046_u309b_and_never_u3094_or_u3099`、`spaced_voiced_mark_after_u_becomes_a_single_vu_in_katakana`、`vaiorin_typed_through_the_context_reaches_the_katakana_candidate`）と E2E `test_Vaiorinのカタカナ候補がヴァイオリンになる` を自分で実行し通過 |
| 3 | w 系・-yi 系・t/d 系・`l` 小書き（`wi`/`we` は うぃ/うぇ、ゐ/ゑ は `yi`/`wyi`/`wye`） | ✓ VERIFIED | `whi/whe/who/yi/wyi/wye`、`kyi`〜`ryi` の13本（`tyi`→ちぃ、`dyi`→ぢぃ）、`thu`→てゅ、`dhu`→でゅ、`lya/lyu/lyo/lwa` が `romaji.rs` に存在。`wi`/`we` は うぃ/うぇ に変更済み。対応する単体5本が通過 |
| 4 | `wi`/`we` 以外の既存規則の出力が不変で、同じ綴りの規則が2本あって片方が黙って消えることがない | ✓ VERIFIED | `087c7a0` と現行から `rule!` を機械抽出して比較: 旧151件、新197件、消えた入力は `wi`/`we` の2件（出力変更）のみ、入力綴りの重複0件。`build_romaji_rules` より前（`rule_map` 構築・`feed`・`try_convert`・`is_strictly_convertible`）は `fe19415` と同一。`dyu`→ぢゅ のまま、`ca/ci/ce/cye/wha/whu/ye` の規則は無い。`legacy_rules_keep_their_outputs_except_wi_and_we`・`every_rule_input_is_unique_so_rule_map_never_drops_a_rule`・`rules_left_out_keep_their_current_output` が通過 |
| 5 | 追加規則が単体テストと E2E 煙テスト（`tye`、`Vaiorin`）で固定され、3層ゲートが全通過 | ✓ VERIFIED | `e2e/test_romaji_rules.py` の4本（Vaiorin・tye・java・vim）を自分で実行し 4 passed。`cargo test` は 438 passed（lib）+ 21 passed（sekka-dict-tool）、`ctest` は 76/76、E2E 全体はオーケストレーターが 196 passed 1 xfailed を確認 |

**Score:** 5/5 truths verified（behavior-unverified 0）

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `libsekka/src/romaji.rs` | 46規則・`wi`/`we` 変更・`LEGACY_RULES`（151件）・グループ別テスト | ✓ VERIFIED | `rule!` は 197 本（重複0）。v 行の出力は `\u{...}` で記述。コメントを除き U+3094/U+3099 を出力する規則なし |
| `libsekka/src/candidate.rs` | `hiragana_to_katakana` の「ヴ」合成とテスト | ✓ VERIFIED | 変更は `hiragana_to_katakana` の1行の `.replace` と doc、テスト2本のみ |
| `libsekka/src/conversion.rs` | D-212 の入力形の移動と語中大文字の3形目のテスト | ✓ VERIFIED | `newly_spellable_lowercase_words_move_from_symbol_to_hiragana_convertible` と `okurigana_boundary_splits_a_new_rule_into_stem_and_okuri` が存在し通過 |
| `e2e/test_romaji_rules.py` | 隔離 E2E 煙テスト4本 | ✓ VERIFIED | 4本 PASSED。字形定数は `\u` エスケープ（WR-01 修正済み） |
| `fcitx5-sekka/README.md` / `README.en.md` | `wi`/`we` の変更とゐ・ゑの打ち方 | ✓ VERIFIED | 各3行の追加のみ（削除0行）。`yi`/`wyi`/`wye` の案内あり。検証後、milestone 監査の指摘で `0cb00af` が各1行を2行にし、v1.3 の学習語もこの打ち方で引けると追記した（restamp 2026-10-03。判定は不変） |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `romaji.rs` の v 行出力 | `candidate.rs::hiragana_to_katakana` | U+3046 U+309B → U+30F4 | ✓ WIRED | `SekkaContext` 経由の単体テストで `Vaiorin` → Ctrl-J ×2 → `select_katakana()` が「ヴァイオリン」 |
| `candidate.rs` | 隔離 fcitx5 の Ctrl-K | C ABI 経由の打鍵 | ✓ WIRED | E2E でプリエディットが U+30F4 始まりの「ヴァイオリン」になることを確認 |
| 新規則 | `try_convert`/`is_strictly_convertible`（不変） | `rule_map` 後勝ち | ✓ WIRED | 一意性テストで黙って消える規則が無いことを固定 |

### Data-Flow Trace (Level 4)

| Artifact | Data | Source | Real Data | Status |
|----------|------|--------|-----------|--------|
| 規則表 → `convert()` | 出力かな | `build_romaji_rules` の実規則 | はい | ✓ FLOWING |
| 候補列のカタカナ | 「ヴ」 | `hiragana_to_katakana` の置換 | はい（E2E で候補列を観測） | ✓ FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| ローマ字規則の単体テスト | `cargo test romaji`（libsekka） | 68 passed | ✓ PASS |
| `cargo test` 全体 | `cd libsekka && cargo test` | 438 + 21 passed | ✓ PASS |
| ctest | `ctest --test-dir fcitx5-sekka/build` | 76/76 passed | ✓ PASS |
| 隔離 E2E 煙テスト | `cd e2e && pytest test_romaji_rules.py` | 4 passed | ✓ PASS |
| 規則表の差分 | `087c7a0` と現行の `rule!` を抽出して diff | 消えた入力は `wi`/`we` のみ、新規46本、重複0 | ✓ PASS |
| フェーズの境界 | `git diff fe19415 HEAD`（`.planning`・`.claude` 除く） | 変更は6ファイルのみ。`kana_romaji.rs`・`context.rs`・`capi.rs`・`dictionary/`・`fcitx5-sekka/src`・`conftest.py` は無変更 | ✓ PASS |

E2E はプロジェクトの `e2e/` pytest ハーネスのみで実行し、`dbus-run-session` や実デスクトップの fcitx5 には触れていない。

### Probe Execution

Step 7c: SKIPPED（このフェーズは `probe-*.sh` を宣言していない）。

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| ROMA-01 | 13-01, 13-02 | -ye 拗音16綴り | ✓ SATISFIED | 規則16本、単体テスト、E2E `tye` |
| ROMA-02 | 13-01 | v 行とカタカナの「ヴ」 | ✓ SATISFIED | 規則5本、`hiragana_to_katakana` 合成、単体・E2E |
| ROMA-03 | 13-01, 13-02 | w 系と `wi`/`we` の変更、ゐ/ゑ の新しい打ち方 | ✓ SATISFIED | 規則6本＋`wi`/`we` 変更、README に告知 |
| ROMA-04 | 13-01 | -yi 系13本と `thu`/`dhu` | ✓ SATISFIED | 規則15本、単体テスト |
| ROMA-05 | 13-01 | `l` 小書き4本 | ✓ SATISFIED | 規則4本、単体テスト |
| ROMA-06 | 13-01 | 既存規則の出力不変、重複なし | ✓ SATISFIED | 151件のスナップショットと一意性、機械抽出 diff で再確認 |
| TEST-06 | 13-01, 13-02 | 単体テストと E2E 煙テスト、3層ゲート | ✓ SATISFIED | 上記の全テスト通過 |

REQUIREMENTS.md が Phase 13 に割り当てる ROMA-01〜06・TEST-06 の7件はすべて PLAN の `requirements` に含まれており、ORPHANED はない。

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| （なし） | - | `romaji.rs` と `test_romaji_rules.py` に TBD/FIXME/XXX/TODO なし | - | - |

### コードレビューの扱い

- WR-01（E2E の字形定数）は `891a955` で修正済み。`\u` エスケープに書き直され、テストは通過する。
- IN-01（逆表 `ゐ→wi`/`ゑ→we` が入力側と逆向き）、IN-02（`kana_of` が本番の写し）、IN-03（`xyi`/`lyi`/`vyi` の副作用が未固定）は計画どおりの持ち越しで、ROMA-F2 などの後続で扱う。ブロッカーではなく、Phase 13 の must-have には含まれない。

### Human Verification Required

なし。観測可能な真理はすべて自動テスト（単体・隔離 E2E）で実行確認できた。

### Gaps Summary

ギャップなし。5つの Success Criteria と7要件は、コード・規則表の機械的な差分・実行したテストで確認できた。

---

_Verified: 2026-10-03_
_Verifier: Claude (gsd-verifier)_
