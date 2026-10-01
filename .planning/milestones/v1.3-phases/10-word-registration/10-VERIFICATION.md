---
phase: 10-word-registration
verified: 2026-09-29T23:30:00+09:00
status: passed
score: 5/5 success criteria verified（要件 REG-01〜REG-10 全10件、Complete）
covered_files: [".planning/phases/10-word-registration/10-01-PLAN.md", ".planning/phases/10-word-registration/10-01-SUMMARY.md", ".planning/phases/10-word-registration/10-02-PLAN.md", ".planning/phases/10-word-registration/10-02-SUMMARY.md", ".planning/phases/10-word-registration/10-03-PLAN.md", ".planning/phases/10-word-registration/10-03-SUMMARY.md", ".planning/phases/10-word-registration/10-04-PLAN.md", ".planning/phases/10-word-registration/10-04-SUMMARY.md", ".planning/phases/10-word-registration/10-05-PLAN.md", ".planning/phases/10-word-registration/10-05-SUMMARY.md", ".planning/phases/10-word-registration/10-06-PLAN.md", ".planning/phases/10-word-registration/10-06-SUMMARY.md", ".planning/phases/10-word-registration/10-D170-UAT.md", ".planning/phases/10-word-registration/red-evidence/10-01-task1-e2e-red.txt", "libsekka/src/context.rs", "libsekka/src/capi.rs", "libsekka/src/dictionary/mod.rs", "libsekka/src/dictionary/user_dict.rs", "fcitx5-sekka/src/sekka.h", "fcitx5-sekka/src/sekka.cpp", "fcitx5-sekka/test/registration_test.cpp", "fcitx5-sekka/test/CMakeLists.txt", "e2e/test_word_registration.py"]
covered_digest: "v1:sha256:6104424c42a9d446915c2fb28733ce3adf7a772e5ea1f56b6914f44d1f758e4c"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 10: 単語登録 Verification Report

**Phase Goal:** 変換中に候補に出てこない語を、その場で読みと単語を組み立ててユーザー辞書に登録でき、以後の変換（完全一致・あいまい一致とも）でその語が使えるようになる
**Verified:** 2026-09-29
**Status:** passed
**Re-verification:** No — initial verification

## Goal Achievement

SUMMARY.md の記述はそのまま信用せず、実コードのシンボル存在・呼び出し関係・自前でのテスト再実行によって以下を確かめた。

### Observable Truths（ROADMAP 成功基準1〜5）

| # | Truth（ROADMAP 成功基準） | Status | Evidence |
|---|------|--------|----------|
| 1 | Ctrl-R で登録モードに入り、読みと組み立て中の単語が preedit に見える | ✓ VERIFIED | `libsekka/src/capi.rs:286` の `dispatch_input` が `has_staged_candidate()` かつ Ctrl-R で `begin_registration()` を呼び、D-12 の flush（245行付近）より前に判定される。`libsekka/src/capi.rs:177` の `handle_selecting_key` は候補ウインドウ中の C-r も同様に扱う。`sekka.cpp:253` `updateRegistrationPanel()` が client preedit（読みのみ・下線）と panel（`登録 `＋単語）を振り分ける。自前で再実行した E2E `test_石火を登録してアプリへ確定し次の変換で第1候補になる`（`pytest e2e/test_word_registration.py -k 石火を登録してアプリへ確定` → `1 passed`）と、`10-D170-UAT.md` の実機 classicui 目視 UAT（gedit・Alacritty 全18セル ok、判定 `PASS`）の両方で確認 |
| 2 | 登録モード中もローマ字入力・Ctrl-J・選び直しがそのまま使え、確定文字列はアプリへ出ず単語末尾に足される | ✓ VERIFIED | `RegistrationSession { reading, inner: SekkaContext, draft }`（`context.rs:336`）が内側の変換をそのまま `SekkaContext` として持ち、`absorb_registration_output()`（`context.rs:840`）が内側の確定を `draft` 末尾へ移す。候補の getter/select/confirm は `active()`/`active_mut()`（`context.rs:669,683`）へ委譲。BackSpace（`pop_registration_draft`）・記号（`push_registration_draft`）・転送すべきキーの遮断（`would_forward_outside_registration`, `capi.rs:391`）・再帰（`RegistrationSession.inner` が再び `registration` を持てる）を context/capi の behavior テストと E2E（10-02・10-03）で固定。再実行した該当 E2E（`取消`・`重複ができない`・`フォーカス喪失`のキーワード集合）は `9 passed, 150 deselected`。`10-D170-UAT.md` U2〜U5・U8 で実機の見た目も確認 |
| 3 | Enter で（読み, 単語）がユーザー辞書に登録されアプリへ確定、以後の変換で完全一致・あいまい一致とも候補に出る | ✓ VERIFIED | `finish_registration()`（`context.rs:718`）が `Dictionary::record_registration`（`dictionary/user_dict.rs:268`、`update_entries_atomically` 経由で CAS＋索引更新）を呼び、成功後に `save()`。完全一致は 10-01 のトレーサー E2E（自前再実行 `1 passed`）、あいまい一致（SymSpell 経路）は `test_登録した語がローマ字の揺れでも候補に出る`（10-05 SUMMARY で `pass` 記録、要件 REG-08）で確認。REQUIREMENTS.md の REG-03/REG-07/REG-08 はいずれも `[x]` かつ Traceability 表で `Complete` |
| 4 | 単語が空のまま Enter しても登録されず、同じ（読み, 単語）を重ねても辞書に重複ができない | ✓ VERIFIED | `finish_registration()` は `draft` が空なら何もせず登録モードに留まる（REG-05、`empty_draft_enter_changes_nothing` ほか）。`record_registration`（`user_dict.rs:268`）は CAS 内で「一致する語があれば frequency 更新、無ければ追加」なので重複を作らない。自前再実行した `test_単語欄が空のEnterは何もしない`／`test_同じ読みと単語を重ねて登録しても辞書に重複ができない` を含む E2E グループが `9 passed`。`sekka-dict-tool dump` による実測（10-05 SUMMARY）で `('せっか', '石火', 2)` の1行のみ・頻度2 を確認済み |
| 5 | 取消・フォーカス喪失で登録をやめても組み立て途中の文字列が漏れず Ctrl-R 前の状態に戻り、登録済みの語は再起動後も残る | ✓ VERIFIED | 取消（`cancel_registration`, `context.rs:780`）は段ごとに C-r 直前の状態へ正確に戻す（D-174/D-179、10-02）。フォーカス喪失（`SekkaState::reset(false)` → `sekka_context_reset`）は全段を discard（D-180）、明示リセット（`sekka_context_finalize_for_reset`, `context.rs:819`）はいちばん外側の読みだけを確定（D-181）。自前再実行した `test_登録中のフォーカス喪失は何も確定せず登録もしない` を含む E2E グループが `pass`。再起動後の永続化は `test_登録した語がSIGTERM再起動後も残る`／`test_登録した語がSIGKILL後も残る`（10-05 SUMMARY、`record_registration` 成功直後の明示 `save()`＝`db.flush()` による決定的な永続化） |

**Score:** 5/5 truths verified（0 present-but-behavior-unverified）

### 要件（REG-01〜REG-10）カバレッジ

| Requirement | 内容 | 宣言している Plan | Status | Evidence |
|---|---|---|---|---|
| REG-01 | Ctrl-R で登録モードに入り、preedit に読みと組み立て中の単語が見える | 10-01, 10-02, 10-06 | ✓ SATISFIED | context/capi テスト、E2E、10-D170-UAT（実機）PASS |
| REG-02 | 登録モード中もローマ字・Ctrl-J・選び直しが使え、確定はアプリへ出ず単語末尾に足される | 10-01, 10-02, 10-03, 10-06 | ✓ SATISFIED | 同上＋10-03（BackSpace/記号/転送キー/再帰） |
| REG-03 | Enter で（読み,単語）を登録しアプリへ確定 | 10-01, 10-02, 10-06 | ✓ SATISFIED | `finish_registration`／トレーサー E2E／UAT U6-U7 |
| REG-04 | 取消キーで登録をやめると何も登録・確定せず Ctrl-R 前の状態に戻る | 10-02 | ✓ SATISFIED | `cancel_registration`、E2E 3本（取消・候補ウインドウ・内側Esc） |
| REG-05 | 単語が空のまま Enter しても登録しない | 10-02 | ✓ SATISFIED | `empty_draft_enter_changes_nothing`、E2E |
| REG-06 | 同じ（読み,単語）を再登録しても重複しない | 10-01, 10-05 | ✓ SATISFIED | `record_registration` の CAS、dump 実測（1行・頻度2） |
| REG-07 | 登録語が同じ読みの次の変換で第1候補になる | 10-01, 10-05 | ✓ SATISFIED | `record_registration`（max+1）、E2E（大文字/小文字入力） |
| REG-08 | 登録語がローマ字の揺れ（あいまい一致）でも候補に出る | 10-01, 10-05 | ✓ SATISFIED | SymSpell 索引反映、E2E |
| REG-09 | 登録語が fcitx5 再起動後も残る | 10-05 | ✓ SATISFIED | SIGTERM/SIGKILL 後の E2E、登録直後の明示 `save()` |
| REG-10 | フォーカス喪失・リセットで登録をやめても状態が壊れない | 10-04 | ✓ SATISFIED | `finalize_for_reset`／`reset()` の Arc 解放、E2E 3本 |

REQUIREMENTS.md の該当行はすべて `[x]` かつ Traceability 表で `Complete`。PLAN frontmatter の `requirements` を全プランにわたって和集合を取ると REG-01〜REG-10 の10件全てが宣言されており、フェーズ宣言の10件と過不足なく一致（孤立要件なし）。

### Required Artifacts

| Artifact | Expected | Status | Details |
|---|---|---|---|
| `libsekka/src/context.rs` | `RegistrationSession`、登録の入口/出口/取消/リセットの各 API | ✓ VERIFIED | `struct RegistrationSession`(336行)、`is_registering`/`has_staged_candidate`/`begin_registration`/`active`/`active_mut`/`finish_registration`/`cancel_registration`/`discard_staged`/`finalize_for_reset`/`absorb_registration_output`/`pop_registration_draft`/`push_registration_draft`/`registration_reading`/`registration_prompt`/`registration_word` すべて存在しシグネチャも計画どおり |
| `libsekka/src/capi.rs` | `route_key`/`handle_registration_key`、C ABI 4つ | ✓ VERIFIED | `fn route_key`(353行)、`fn handle_registration_key`(451行)、`fn is_selecting_table_key`(210行)、`fn would_forward_outside_registration`(391行)、`sekka_context_is_registering`/`_get_registration_reading`/`_get_registration_prompt`/`_finalize_for_reset` すべて実装済みで `dispatch_input`/`handle_selecting_key`/`process_key_event` から呼ばれている |
| `libsekka/src/dictionary/mod.rs` | `Dictionary::record_registration` 既定実装 | ✓ VERIFIED | 183行、`Err(DictError::ReadOnlyViolation)` 既定 |
| `libsekka/src/dictionary/user_dict.rs` | `update_entries_atomically`／`record_registration` | ✓ VERIFIED | 122行/268行。テスト6本（重複なし・最大+1・索引反映・並行性800/800など）すべて存在し緑 |
| `fcitx5-sekka/src/sekka.h`/`sekka.cpp` | C ABI 手書き宣言、`updateRegistrationPanel`/`attachCandidateList` | ✓ VERIFIED | `sekka.h:69-72`、`sekka.cpp:253` `updateRegistrationPanel()` が `sekka_context_get_registration_reading`/`_prompt`/`sekka_context_is_registering` を実際に呼ぶ |
| `fcitx5-sekka/test/registration_test.cpp` | C ABI と手書きヘッダーのずれを検出する ctest | ✓ VERIFIED | `sekka.h` を直接 include。5本すべて自前再実行で Passed |
| `e2e/test_word_registration.py` | 登録の隔離 DBus E2E 一式 | ✓ VERIFIED | 23関数・24ノード（取消2パラメータ）すべて存在。自前で複数本を再実行し pass |
| `.planning/phases/10-word-registration/10-D170-UAT.md` | D-170/D-171 の実機 UAT 記録 | ✓ VERIFIED | 判定行 `D-170 表示 UAT 判定: PASS`、確認表 U1〜U9 × gedit/Alacritty 全18セル ok |

### Key Link Verification

| From | To | Via | Status | Details |
|---|---|---|---|---|
| `capi.rs::dispatch_input` | `context.rs::begin_registration` | 確定表示中の Ctrl-R（D-12 flush より前） | ✓ WIRED | `capi.rs:286` `ctx.begin_registration()` |
| `capi.rs::handle_selecting_key` | `context.rs::begin_registration` | 候補ウインドウ中の Ctrl-R | ✓ WIRED | `capi.rs:177` |
| `capi.rs::handle_registration_key` | `context.rs::finish_registration`/`cancel_registration`/`route_key` | Enter/Esc・Ctrl-G/その他キー | ✓ WIRED | `capi.rs:451` の分岐がすべて実装され、末尾で `absorb_registration_output()` |
| `context.rs::finish_registration` | `dictionary/user_dict.rs::record_registration` | ReadWrite 辞書への登録＋`save()` | ✓ WIRED | `context.rs:718` |
| `sekka.cpp::updatePreedit` | `capi.rs` の登録用 C ABI | `sekka_context_is_registering` で分岐し `updateRegistrationPanel()` | ✓ WIRED | `sekka.cpp:205-206` |
| `sekka.cpp::reset(true)` | `capi.rs::sekka_context_finalize_for_reset` | 明示リセット・IM切替 | ✓ WIRED | `sekka.cpp:188` |
| `e2e/test_word_registration.py` | `sekka.cpp` の DBus 出力 | UpdateFormattedPreedit/UpdateClientSideUI の観測 | ✓ WIRED | 自前再実行で確認 |

### Behavioral Spot-Checks（自前で再実行した証拠）

| Behavior | Command | Result | Status |
|---|---|---|---|
| 登録トレーサー（REG-01/02/03/07） | `cd e2e && python -m pytest -q "test_word_registration.py::test_石火を登録してアプリへ確定し次の変換で第1候補になる"` | `1 passed in 1.22s` | ✓ PASS |
| 取消・空Enter・重複なし・フォーカス喪失の代表4本 | `cd e2e && python -m pytest -q -k "取消 or 空のEnter or フォーカス喪失 or 重複ができない"` | `9 passed, 150 deselected in 7.92s` | ✓ PASS |
| libsekka 全単体テスト | `(cd libsekka && cargo test --lib)` | `test result: ok. 395 passed; 0 failed` | ✓ PASS |
| ctest（SekkaRegistrationTest のみ） | `ctest --test-dir fcitx5-sekka/build -R SekkaRegistrationTest --output-on-failure` | `100% tests passed, 0 tests failed out of 5` | ✓ PASS |
| ctest（全件） | `ctest --test-dir fcitx5-sekka/build` | `100% tests passed, 0 tests failed out of 75` | ✓ PASS |

いずれも SUMMARY.md の記載どおりの件数と一致し、自前の再実行で裏取りできた（SUMMARY の申告を鵜呑みにしていない）。

### Decision Coverage

`gsd_run query check.decision-coverage-verify` の結果: `honored: 16 / total: 16`（`not_honored: []`）。CONTEXT.md の D-167〜D-183 はすべて出荷済み成果物（コード・テスト・SUMMARY・commit）に反映されている。

### Anti-Patterns Found

対象8ファイル（context.rs / capi.rs / dictionary/mod.rs / dictionary/user_dict.rs / sekka.h / sekka.cpp / registration_test.cpp / test_word_registration.py）を `TBD|FIXME|XXX|TODO|HACK|PLACEHOLDER` 等で走査。ヒットなし（debt marker gate: クリア）。`dictionary/mod.rs:178` にある小文字の "todo" はコメント中の将来課題参照（`2026-09-28-switch-learning-to-mru`）で、未解決マーカーではなく捕捉済みの backlog 参照。

コードレビュー（`10-REVIEW.md`）: critical 0 / warning 0 / info 3（`updateRegistrationPanel` の重複コード、Esc/Ctrl-G 分岐の防御アサート欠如、未使用の cursor-pos 分岐）。いずれもコード品質面の指摘でフェーズ目標達成を妨げるものではない。

### Human Verification

**実施済み（新規の依頼なし）。** D-170/D-171 の classicui 見た目は `10-D170-UAT.md` でユーザーがすでに実機（gedit・Alacritty、実 Hyprland、隔離 fcitx5）で目視確認し、判定 `D-170 表示 UAT 判定: PASS`（確認表 U1〜U9 × 2アプリ = 18セル、全 ok）として記録済み。オーケストレータの指示どおり、この結果を人手検証の完了として扱い、再依頼はしない。

その他の成功基準（1〜5）はすべて隔離 DBus E2E・単体テスト・ctest で自動的に検証されており、追加の human_needed 項目は無い。

### Gaps Summary

ギャップなし。ROADMAP の成功基準5件・要件 REG-01〜REG-10の10件がすべて、コードのシンボル存在・呼び出し配線・自前で再実行したテスト（cargo test 395件／ctest 75件／pytest 抜粋）・既存の実機 UAT（PASS記録）によって裏付けられている。

---

_Verified: 2026-09-29_
_Verifier: Claude (gsd-verifier)_
