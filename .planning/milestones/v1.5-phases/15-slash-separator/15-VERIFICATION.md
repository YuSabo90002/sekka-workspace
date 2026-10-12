---
phase: 15-slash-separator
verified: 2026-10-11T12:30:00Z
status: passed
score: 5/5 must-haves verified
covered_files:
  - libsekka/tests/slash_separator.rs
  - e2e/test_slash_separator.py
  - .planning/phases/15-slash-separator/15-01-PLAN.md
  - .planning/phases/15-slash-separator/15-01-SUMMARY.md
  - .planning/phases/15-slash-separator/15-02-PLAN.md
  - .planning/phases/15-slash-separator/15-02-SUMMARY.md
covered_digest: "v1:sha256:a0adebf350fb35915380cbbb45aa11749388cb38170231232c7937ccf051be35"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 15: スラッシュ区切り 検証報告

**Phase Goal:** 英字と日本語を `/` で区切って1文節ずつ変換できる。ローマ字バッファがあるときの `/` は左を変換せずに確定して `/` を preedit に保留し、次が Ctrl-J なら `/` を捨てて後ろだけを変換し、それ以外のキーなら `/` を文字として確定する。バッファが空の `/` は従来どおり。打鍵数はどの場面でも本家と同じ
**Verified:** 2026-10-11
**Status:** passed
**Re-verification:** いいえ（初回の検証）

## 目標の達成

SUMMARY の主張は信用せず、実コードとテストの実行結果で確認した。ロードマップの成功基準 5 件を must-have の核とし、PLAN の truths を各基準に対応づけた。

### Observable Truths

| # | Truth（ROADMAP 成功基準） | Status | Evidence |
|---|---|---|---|
| 1 | `Linux` `/` `Nihongo` Ctrl-J で「Linux日本語」（14打）。`/` の時点で「Linux」が変換されず1回で確定し、preedit は `/`、続けて `/Nihongo`（SLASH-01） | ✓ VERIFIED | `capi.rs` の `dispatch_input` に D-220 の分岐（D-12 の flush の後、`is_romaji_char` の前）。`context.rs` の `commit_and_hold_slash`（`commit_raw_romaji` → `push('/')`）と `convert_and_stage` の先頭 `/` の除去（`build_candidate_list` の前）。統合 `linux_slash_nihongo_ctrl_j_gives_linux_nihongo_in_14_keystrokes` が commits==["Linux"]、転送なし、preedit `/`→`/Nihongo`→「日本語」、空白でアプリ「Linux日本語 」を assert。E2E のトレーサーは `handled_count == 14` を `send_text` の実測（WR-01 修正後）で assert。いずれも私が再実行して通った |
| 2 | 保留の `/` の後を Ctrl-J 以外（空白・Enter・記号・Esc）で確定すると `/` が文字として出る。`and/or`␣、`usr/bin`、`and/or/Z/c/` は11打（SLASH-02） | ✓ VERIFIED | 統合 `space_symbol_enter_and_esc_commit_the_held_slash_as_text`、`and_or_z_c_slash_takes_11_keystrokes_and_keeps_the_last_slash_held`。E2E `test_空白とEnterとEscで…`、`test_andorZcの11打で…`。D-158 の既存経路（`/` が確定文字列に連結）をコードの変更なしで流用 |
| 3 | `/` を保留していて後ろが空のときの `/` は、保留を確定して新しい `/` を保留する（`Z//Nihongo`、`https://`）。バッファが空の `/` は従来どおり（行頭、変換直後 →「日本語/」）（SLASH-03・SLASH-04） | ✓ VERIFIED | `commit_and_hold_slash` が保留 `/` のみのバッファでも `commit_raw_romaji` で「/」を確定して再保留する。統合 `second_slash_commits_the_held_slash…`、`https_double_slash_example_com_takes_20_keystrokes`（consumed の実測で 20）、`slash_right_after_a_conversion_is_appended_and_not_held`、`slashes_at_the_start_of_a_line_pass_through_unconsumed`、`slash_while_reselecting_confirms_and_is_appended`。E2E に同名の対応テスト。バッファが空なら `commit_and_hold_slash` が false を返し D-158 に落ちる（コード確認） |
| 4 | `/` の保留中・保留から変換した後の BackSpace・Ctrl-R・フォーカス喪失で `/` が二重にも黙って消えもしない。扱いは discuss で決まり、テストで固定（SLASH-05） | ✓ VERIFIED | D-222: `convert_and_stage` が `raw_romaji` にだけ `/` を戻し（`insert(0,'/')` は 1 箇所のみ、WR-02 修正で候補が空の枝にも効く）、無変更の `backspace` が `/` ごと戻す。D-222a/D-225/D-226/D-227 は既存経路。統合 `backspace_after_converting…`、`backspace_on_a_lone_held_slash…`、`focus_out_and_im_switch…`、`ctrl_r_after_converting…`（読みに `/` なし）、`ctrl_r_while_holding…`、`slash_inside_word_registration_registers_tcp_slash_ip`。E2E に対応する 8 本（FocusOut は `ClientUnfocusCommit` を立てて CommitString/ForwardKey が出ないことを strict に assert） |
| 5 | SLASH-01〜05 が libsekka の統合テストと隔離 fcitx5 の E2E で固定され、3層ゲートが全通過（TEST-07） | ✓ VERIFIED | 統合 18 本・E2E 18 本を私が再実行して全通過（下記）。3層ゲート（cargo 441+21+3+18、ctest 76/76、pytest 214 passed・1 xfailed）はオーケストレーターが HEAD dfd57e4 で確認。xfail は Phase 03.1 から承認済みの既存分で本フェーズ起因ではない |

**Score:** 5/5 truths verified（behavior_unverified 0。状態遷移・順序の不変条件は、いずれも該当する通過済みテストがある）

#### `Nihongo` 表記についての注記（15-02-SUMMARY の申し送り）

REQUIREMENTS.md の SLASH-01/04、ROADMAP の成功基準 1・3 は `nihongo`／`eigo`（全小文字）と書いている。v1.0 からの仕様では全小文字の入力はひらがな（「にほんご」）が第1候補で、「日本語」になるのは `Nihongo`／`Eigo`（先頭大文字）である。Shift は打鍵数に数えないので打鍵数は同じ（14打）。テストはすべて `Nihongo`／`Eigo` で書かれている。全小文字では `Linux` `/` `nihongo` Ctrl-J → 確定「Linux」＋preedit「にほんご」になる（`/` を外してから分類するので既存規則が変わらない）ことを、統合 `lowercase_nihongo_after_a_slash_keeps_the_hiragana_first_rule` が固定している（実行して通過）。この表記の差は、v1.0 以来の仕様と整合する解釈として受け入れた。REQUIREMENTS/ROADMAP の文面は変更していない（プランの方針どおり）。

### Required Artifacts

| Artifact | Expected | Status | Details |
|---|---|---|---|
| `libsekka/src/context.rs` | `commit_and_hold_slash`、`convert_and_stage` の D-221a/D-221/D-222 | ✓ VERIFIED | 実在・実質的・配線済み（`capi.rs` から呼ぶ）。`187db30` からの差分は 58 行追加/3 行削除で、削除は `raw_romaji` の `let` とコメントのみ |
| `libsekka/src/capi.rs` | `dispatch_input` の D-220 分岐 | ✓ VERIFIED | 追加 16 行・削除 0 行。`!ctrl && !other && keysym == 0x2F && ctx.commit_and_hold_slash()`。`is_romaji_char` に 0x2F は入っていない（D-219） |
| `libsekka/tests/slash_separator.rs` | C ABI のみで駆動する統合 18 本 | ✓ VERIFIED | 524 行・18 本、実アサートあり（期待値が具体的な文字列）。全通過 |
| `e2e/test_slash_separator.py` | 隔離 fcitx5 の E2E 18 本 | ✓ VERIFIED | 18 本、`sekka_session_factory` のみ使用（`dbus-run-session` なし）。全通過 |

### Key Link Verification

| From | To | Via | Status | Details |
|---|---|---|---|---|
| `capi.rs` `dispatch_input` | `context.rs` `commit_and_hold_slash` | keysym 0x2F（修飾なし）で呼び、true なら 1 を返す | ✓ WIRED | 差分で確認、`debug_assert!(!flushed)` あり |
| `convert_and_stage` | `build_candidate_list` | 先頭 `/` を外してから呼ぶ（D-221） | ✓ WIRED | `romaji_buffer.remove(0)` が `build_candidate_list` の前 |
| `convert_and_stage` | `LastCommit.raw_romaji` | `/` を戻して BackSpace が復元（D-222） | ✓ WIRED | `raw_romaji.insert(0, '/')` は 1 箇所。二重挿入なし |
| 統合テストの Session | `capi.rs` | `process_key_event` → `poll_output` → `take_forward_key` | ✓ WIRED | C++ `keyEvent` と同じ手順 |
| E2E | `conftest.py` | `sekka_session_factory(dict_path=slash_dict_db)` | ✓ WIRED | `conftest.py`・`dbus_helpers.py`・`fcitx5-sekka/` は `187db30` から無変更（diff 空） |

### Data-Flow Trace (Level 4)

保留の `/` は `romaji_buffer` 先頭の1文字として preedit・確定出力・`LastCommit.raw_romaji` に流れる。確定出力は `committed_output` → `poll_output` → E2E の CommitString まで実測で一致（静的値・ハードコードなし）。✓ FLOWING

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|---|---|---|---|
| 統合 18 本 | `cd libsekka && cargo test --test slash_separator` | 18 passed; 0 failed | ✓ PASS |
| E2E 18 本（隔離 fcitx5） | `cd e2e && pytest test_slash_separator.py -q` | 18 passed in 10.02s | ✓ PASS |
| 3層ゲート全体 | オーケストレーターが HEAD で実施 | build 0、cargo 441+21+3+18、ctest 76/76、pytest 214 passed・1 xfailed | ✓ PASS（私は再実行していない） |

### Probe Execution

このフェーズは `probe-*.sh` を宣言していない。Step 7c: スキップ。

### Requirements Coverage

PLAN 2 本の frontmatter の `requirements` は共通で SLASH-01〜05、TEST-07。REQUIREMENTS.md のトレーサビリティ表で Phase 15 に割り当てられた ID と一致し、孤児（ORPHANED）はない。

| Requirement | Source Plan | Status | Evidence |
|---|---|---|---|
| SLASH-01 | 15-01, 15-02 | ✓ SATISFIED | 成功基準 1 |
| SLASH-02 | 15-01, 15-02 | ✓ SATISFIED | 成功基準 2 |
| SLASH-03 | 15-01, 15-02 | ✓ SATISFIED | 成功基準 3 |
| SLASH-04 | 15-01, 15-02 | ✓ SATISFIED | 成功基準 3 |
| SLASH-05 | 15-01, 15-02 | ✓ SATISFIED | 成功基準 4 |
| TEST-07 | 15-01, 15-02 | ✓ SATISFIED | 成功基準 5 |

### Prohibitions（15-02-PLAN の must_haves.prohibitions、6 件）

| 禁止事項 | 判定 | 根拠 |
|---|---|---|
| `libsekka/`・`fcitx5-sekka/` を変えない（`is_romaji_char` に 0x2F を入れない、新 C ABI なし） | 守られている（決定的証拠） | 15-02 の期間（`24906e2..e36a193`）の変更ファイルは `e2e/test_slash_separator.py` と `.planning/` のみ。`is_romaji_char` に 0x2F なし |
| FocusOut の期待値を緩めない | 守られている（判定。コード読みによる非権威の評価） | FocusOut テストは `ClientUnfocusCommit` を立て、CommitString==[]・ForwardKey なしを strict に assert |
| 確定済み文字をアプリから取り返さない（D-222a） | 守られている（判定） | D-222a の E2E は BackSpace で preedit を空にし、2 回目の BackSpace は handled=False でアプリへ。取り返しの期待値なし |
| `/` を含む読みの登録や、`/` が消える結果を期待しない | 守られている（判定） | Ctrl-R のテストは client preedit が「にほんご」、変換前は「/nih」を確定して転送。WR-02 修正で候補が空の枝でも `/` を保持 |
| 打鍵数を数えずに書かない・本家と変えない | 守られている（決定的証拠） | WR-01 修正で `handled_count` は `send_text` の実測。期待値 14・11・20 などは変更なし |
| covered_files の境界（変えてよい追跡ファイルは `e2e/test_slash_separator.py` のみ、REQUIREMENTS/ROADMAP の文面は不変） | 守られている（決定的証拠） | 上記の diff。REQUIREMENTS/ROADMAP の差分はチェックボックスと状態列のみで、`nihongo` を含む要件文は不変 |

実デスクトップの fcitx5 への接触（`dbus-run-session` 等）は、E2E ファイルに該当記述なし。

### Anti-Patterns Found

Phase 15 の追加行に `TBD`・`FIXME`・`XXX`・`TODO`・`HACK` はない。スタブ・空実装・ハードコードされた空データはなし。

| File | Line | Pattern | Severity | Impact |
|---|---|---|---|---|
| `libsekka/src/capi.rs` | 60-70, 343-348 付近 | `is_romaji_char`／D-158 の doc コメントが `/` の例外を書いていない（レビュー IN-01） | ℹ️ Info | ドキュメントの古さのみ。動作に影響なし |
| `libsekka/src/context.rs` | 1201-1210, 380-390 付近 | `convert_and_stage`／`process_key` の doc が D-221/D-221a を説明していない（IN-02） | ℹ️ Info | 同上 |
| `libsekka/tests/slash_separator.rs`, `e2e/test_slash_separator.py` | 各所 | 登録中の Ctrl-J と `TCP/` Enter、登録中の保留 `/` の BackSpace、FocusOut 後の状態確認が未固定（IN-03） | ℹ️ Info | 成功基準の範囲外の周辺経路。実装はレビューで経路を追って正しいと確認済み |
| 同上 | 同上 | 緩い assert（preedit 無信号を許容、`c` の期待値定数なし）（IN-04） | ℹ️ Info | 回帰検出力がやや弱いだけで、現状は通る |

IN-01〜04 は意図的に未対応（レビューの fix_scope は critical+warning）。BLOCKER・WARNING はない。レビューの WR-01・WR-02 は修正済み（`3ad66a1`、`ac0d4a6`）で、WR-02 の `insert(0,'/')` の移動は私がコードで読んで、挿入が 1 箇所だけで二重にならないことを確認した（その枝は D-05 により公開 API からは到達しない）。

### Human Verification Required

なし。実デスクトップの fcitx5 での体感確認は成功基準に含まれていない。

### Gaps Summary

ギャップなし。`Nihongo` 表記の差は上記注記のとおり、v1.0 以来の仕様と整合する解釈として受け入れた。

---

## covered_files の境界についての記録

`covered_files` は ROADMAP の v1.5 境界どおり 6 件に限った。`libsekka/src/context.rs` と `libsekka/src/capi.rs` は Phase 16 が後で変更するため含めていない。これら 2 ファイルの Phase 15 の挙動は、統合テスト 18 本と E2E 18 本の実行結果（本検証で再実行して全通過）と、`187db30` からの差分の直接確認（capi.rs は追加のみ、context.rs は `commit_and_hold_slash` の追加と `convert_and_stage` の D-221a/D-221/D-222 のみ）で検証した。Phase 16 の検証はこの判断を引き継ぐ。`sekka.cpp`・`sekka.h` は無変更で、含めていない。

_Verified: 2026-10-11_
_Verifier: Claude (gsd-verifier)_
