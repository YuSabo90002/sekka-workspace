---
phase: 11-alt
verified: 2026-10-01T23:00:00Z
status: passed
score: 5/5 must-haves verified
covered_files: [".planning/phases/11-alt/11-01-PLAN.md",".planning/phases/11-alt/11-01-SUMMARY.md",".planning/phases/11-alt/11-02-PLAN.md",".planning/phases/11-alt/11-02-SUMMARY.md",".planning/phases/11-alt/11-03-PLAN.md",".planning/phases/11-alt/11-03-SUMMARY.md",".planning/phases/11-alt/11-04-PLAN.md",".planning/phases/11-alt/11-04-SUMMARY.md",".planning/phases/11-alt/11-05-PLAN.md",".planning/phases/11-alt/11-05-SUMMARY.md",".planning/phases/11-alt/11-D189-UAT.md","fcitx5-sekka/src/sekka.cpp","fcitx5-sekka/test/basic_test.cpp","libsekka/src/capi.rs","libsekka/src/context.rs","e2e/test_alt_passthrough.py"]
covered_digest: "v1:sha256:6f4a0d0e52e51e6d420daafb8b781c874d7d039fecff65d91f7e97d3099ca543"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 11: Alt 素通し Verification Report

**Phase Goal:** Sekka が有効な間 Alt を押しながら打ったキーが素のキーとしてアプリへ届くようになり、単語登録と合わせて隔離 fcitx5 の自動テストと実デスクトップの目視確認の両方を通す
**Verified:** 2026-10-01
**Status:** passed
**Re-verification:** No — initial verification

## Goal Achievement

### Observable Truths (ROADMAP Success Criteria)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | Sekka が有効な間、Alt+印字キーが Alt を外した素のキーとしてアプリへ届く。設定項目は無い | ✓ VERIFIED | `libsekka/src/capi.rs:350` の `if alt_only && is_printable_ascii(keysym)` が `ctx.commit_alt_passthrough_char(...)` を呼び `return 1`（`forward_key` は立てない）。`sekka.cpp` は Alt だけのとき `keysym = event.rawKey().sym()`（fcitx5 の `Key::normalize` による小文字→大文字の畳み込みを避ける）。`SekkaConfig`・`sekka.conf.in`・`sekka.h` は `c81d68b`/`439ec88` から無変更、Alt 関連の設定トグルなし（grep 0 件）。E2E `test_空のときのAlt印字キーはAltを外した文字を確定し転送しない`（ゲートで通過）と、赤の証拠（run1 未消費 / run2 `D` 大文字 / run3 緑）あり。実機 V1（`Alt+d` `Alt+d` = `dd`）ok |
| 2 | preedit にローマ字や候補が残る状態で Alt+キー → 残りを確定してから Alt を外したキーが送られ、未確定の入力は失われない | ✓ VERIFIED | `commit_alt_passthrough_char` は `commit_raw_romaji()` のあと `committed_output` に追記（1回の CommitString）。ローマ字中（`Kanjd`）・確定表示中（`日本語d`）・候補ウインドウ中（候補＋d / Space / n / q / j）を capi（`an_alt_letter_during_input_…`, `an_alt_printable_key_in_the_commit_display_state_…`, `alt_printable_keys_in_selection_mode_…`）と E2E 各ケースで固定。D-12 学習も context テスト＋E2E（`幹事d` のあと `Kanji` の第1候補が幹事）。私が `cargo test --lib alt` を単独実行: 15 passed / 0 failed。実機 V5-A / V5-G ok |
| 3 | Alt+Shift+キー と Alt+非印字キー（Alt+Enter 等）の扱いが決まっており、そのとおりに動く | ✓ VERIFIED | D-186: Alt+Shift+d → `D`、Alt+Shift+; → `:`、Alt+3 → `3`（capi `alt_shift_keys_arrive_with_shift_applied_…`、E2E 3ケース）。D-187: Alt＋Enter/Esc/BackSpace/Tab/Right/F1 は preedit があれば確定→Alt 付きのまま転送、空なら未消費（E2E 6＋6ケース、capi `alt_with_a_non_printable_key_…` 2本）。D-188: Ctrl+Alt・Super+Alt は確定→修飾キー付き転送（E2E 4ケース）。範囲 0x20〜0x7E の境界（capi `alt_printable_ascii_boundaries_…`）、キーリピート、release 未消費も E2E 固定。実機 V3（`:w`）・V4（リピート）ok |
| 4 | 単語登録と Alt 素通しの主要な流れが隔離 fcitx5 の E2E で固定され、3層ゲートが全通過する | ✓ VERIFIED | `e2e/test_alt_passthrough.py` は 31 ケース収集（`--collect-only` で確認）。登録中の Alt が何もしない流れ（D-177）→ 登録（REG-07）→ 確定表示で `幹事d` → 空で `d` を1本でつなぐ `test_登録中のAlt印字キーは何もせず…`。Phase 10 の `test_word_registration.py` ほか共通ヘルパー（`conftest.py`/`dbus_helpers.py`）/ fixtures は `c81d68b`〜HEAD で無変更。オーケストレーターが HEAD で 3層ゲートを実行: cargo test lib 408 / bin 19 passed、ctest 76/76、pytest e2e 189 passed / 1 xfailed（Phase 03.1 から strict で残る既存 xfail）、exit 0（私は fcitx5 を起こさないため E2E の再実行はせず、この報告を証拠として受領。Rust 側は上記のとおり単独再実行で確認） |
| 5 | 実デスクトップの設定を書き換えずに Wayland（Hyprland）で Alacritty の Vim（`Alt+d Alt+d` で `dd`）と gedit の登録→再変換を目視確認する | ✓ VERIFIED | `11-D189-UAT.md` に V1〜V6（V5-A / V5-G 含む）全て `ok`、判定行 `D-189 実機 UAT 判定: PASS`。ユーザー回答「全部pass」。隔離ディレクトリ `/tmp/sekka-uat-p11`（存在を確認）、`~/.config/fcitx5` の Sekka 関連設定は無変更（`conf/` の更新は実 fcitx5 自身の `cached_layouts` / `notifications.conf` のみ、`skk.conf` は 2026-09-22 のまま）。実 fcitx5 は稼働中（pgrep で確認）。注: 観察メモ (a)(b)(c) は個別報告なし（「全部pass」からの推定）であり、これは UAT の記録の粒度の問題で判定は覆さない |

**Score:** 5/5 truths verified（behavior-unverified 0）

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `fcitx5-sekka/src/sekka.cpp` | Alt だけのとき `rawKey().sym()` を渡す | ✓ VERIFIED | 行 115 付近。トリガー判定・`forwardKey(event.rawKey(), false)`（行 181）は不変 |
| `libsekka/src/context.rs` | `commit_alt_passthrough_char` + context テスト2本 | ✓ VERIFIED | 実装・テスト（空 / ローマ字 / 確定表示、D-12 学習）とも存在・通過 |
| `libsekka/src/capi.rs` | `dispatch_input` の Alt 分岐、capi テスト群、doc 更新 | ✓ VERIFIED | 分岐は D-158 の分岐の後・D-03/D-162 の前（行 350）。`handle_selecting_key` / `is_selecting_table_key` / `would_forward_outside_registration` / `handle_registration_key` の本体は `439ec88` と md5 一致 |
| `fcitx5-sekka/test/basic_test.cpp` | `AltPrintableKeyIsCommittedWithoutAlt` / `CtrlAltKeyIsNonCharKey` | ✓ VERIFIED | ctest 76/76（ゲート） |
| `e2e/test_alt_passthrough.py` | 31 ケース | ✓ VERIFIED | 実体あり（605 行追加）、ゲートで通過 |
| `red-evidence/11-01-task1-e2e-red.txt` | run1/run2 の赤 | ✓ VERIFIED | 存在 |
| `11-D189-UAT.md` | V1〜V6 と判定行 | ✓ VERIFIED | 判定行はちょうど1行 `PASS` |

### Key Link Verification

| From | To | Via | Status |
|------|----|-----|--------|
| sekka.cpp | capi.rs | `event.rawKey().sym()` → `sekka_context_process_key_event` | ✓ WIRED（C ABI の宣言集合は diff 空） |
| capi.rs `dispatch_input` | context.rs | `commit_alt_passthrough_char(` | ✓ WIRED（行 351） |
| capi.rs `route_key` | `dispatch_input` | 候補ウインドウ中は `ctx.confirm()` → `dispatch_input`（Alt が表に当たらず Alt 分岐に届く） | ✓ WIRED |
| 登録中の Alt | `would_forward_outside_registration` | Alt/Super を無条件に吸う（D-177、本体不変） | ✓ WIRED |
| E2E | 隔離 fcitx5 | `sekka_session_factory(dict_path=learning_dict_db)` | ✓ WIRED（conftest 不変） |

### Data-Flow Trace (Level 4)

| Artifact | Data | Source | Real data | Status |
|----------|------|--------|-----------|--------|
| `commit_alt_passthrough_char` | `committed_output` | `commit_raw_romaji` / D-12 flush 済みの語 + 押されたキーの keysym（C++ が `rawKey().sym()` で供給） | Yes | ✓ FLOWING（E2E が CommitString の本文を観測） |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Alt 関連 Rust テスト | `cargo test --lib alt`（libsekka） | 15 passed, 0 failed | ✓ PASS |
| E2E 存在証明 | `pytest test_alt_passthrough.py --collect-only` | 31 tests collected | ✓ PASS |
| 3層ゲート | オーケストレーター報告（HEAD、exit 0） | lib 408 / bin 19、ctest 76/76、e2e 189 passed + 1 xfailed | ✓ PASS（受領した証拠） |

### Probe Execution

Step 7c: SKIPPED（この phase は `probe-*.sh` を宣言していない）。

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| ALT-01 | 11-01, 11-02 | Alt+印字キー → Alt を外した素のキー、設定項目なし | ✓ SATISFIED | 真理 1。コードとテストで充足（REQUIREMENTS.md のチェックボックスは Pending のまま — 更新はオーケストレーター側） |
| ALT-02 | 11-01, 11-02 | preedit 内容を確定してから Alt を外したキーを送る | ✓ SATISFIED | 真理 2。コードとテストで充足（同上、Pending のまま） |
| ALT-03 | 11-03 | Alt+Shift+キー / Alt+非印字キーの扱い決定 | ✓ SATISFIED | 真理 3（REQUIREMENTS.md は Complete） |
| TEST-04 | 11-04 | 両機能の E2E 固定と 3層ゲート全通過 | ✓ SATISFIED | 真理 4（Complete） |
| TEST-05 | 11-05 | 実デスクトップを書き換えず Wayland で目視確認 | ✓ SATISFIED | 真理 5（Complete） |

孤立した要件（ORPHANED）: なし。REQUIREMENTS.md が Phase 11 に割り当てる 5 ID は全て plan frontmatter の `requirements` に現れる。

### Prohibitions（must_haves.prohibitions）

全て決定論的に確認できた（フラグ立ての残りなし）。

| 禁止事項 | 結果 | 根拠 |
|----------|------|------|
| 転送キーの修飾キー書き換え・PreferKeyEvent 操作をしない（D-184） | ✓ 守られている | sekka.cpp の diff は keysym 選択とコメントのみ。`forwardKey(event.rawKey(), false)` のまま、`PreferKey` の grep 0 件 |
| Alt 素通しの設定トグルを作らない | ✓ | `sekkaconfig.h` / `sekka.conf.in` 差分なし、Alt 設定の grep 0 件 |
| 登録中の Alt の扱い・4関数の本体を変えない（D-177） | ✓ | 4関数の本体の md5 が `439ec88` と HEAD で一致 |
| 新規 C ABI 関数・`sekka.h` 変更なし | ✓ | `pub extern "C" fn` 行の差分なし、`sekka.h` 差分なし |
| 印字範囲を 0x20〜0x7E から広げない | ✓ | `is_printable_ascii` 流用、境界テスト（0x1F/0x7F/0xA5 は転送側）が通過 |
| Alt+Shift の Shift を外さない / Alt 付き転送にしない、D-187 の捨て・制御文字確定をしない、D-188 の Alt だけ外しをしない | ✓ | 対応する capi / E2E が通過（真理 3） |
| release を消費しない | ✓ | `test_消費したAlt印字キーを離したイベントは消費しない` |
| E2E 共通ヘルパー・Phase 10 の E2E・辞書を変えない | ✓ | `conftest.py` / `dbus_helpers.py` / `test_word_registration.py` / fixtures の diff 空 |
| UAT で `~/.config/fcitx5` を書き換えない、executor が実 fcitx5 を触らない、Hyprland 設定を変えない | ✓（記録＋状態確認） | UAT 文書の安全規則・環境記録、Sekka の設定ファイルは無変更、実 fcitx5 稼働中。実行主体の挙動そのものは記録からの確認（ユーザー・オーケストレーターの申告に依拠） |

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| 変更ファイル全体 | - | `TBD`/`FIXME`/`XXX`/`TODO`/`HACK`（`439ec88` 以降の追加行） | - | 0 件。負債マーカーなし |

### Advisory（11-REVIEW.md、ブロックしない）

- WR-01: Meta/Hyper 修飾キーが `modifiers` に入らず `alt_only` 判定に見えない（Alt+Hyper+d 等が Alt+d として消費される）。D-188 は Ctrl と Super だけを定めており、Phase 9 の D-158 経路と同形の既存の限界。ROADMAP の成功基準の範囲外。要望が出れば後続で扱う。
- WR-02: rawKey/正規化後の keysym 選択は C++ 単体テストが無く、E2E（3層ゲートに載っている）が唯一の回帰ガード。ゲートに含まれるので現状は保護されている。
- IN-01〜03: コメントの重複・`would_forward_outside_registration` の名称/doc の不正確さ・テストコメントの決定 ID の誤記。挙動に影響しない。

### Human Verification Required

なし。TEST-05 の実機目視はユーザーが実施済みで `11-D189-UAT.md` に記録されている。

### Gaps Summary

ギャップなし。5つのロードマップ成功基準はすべてコード・テスト・実機 UAT の記録で裏付けられた。SUMMARY の主張（C++ の keysym 選択の追加、`commit_alt_passthrough_char` の戻り値なし、4関数不変など）はコード差分と一致した。

---

_Verified: 2026-10-01_
_Verifier: Claude (gsd-verifier)_
