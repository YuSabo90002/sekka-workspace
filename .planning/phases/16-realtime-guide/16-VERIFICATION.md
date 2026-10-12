---
phase: 16-realtime-guide
verified: 2026-10-12T12:00:00Z
status: passed
score: 5/5 must-haves verified
covered_files:
  - libsekka/src/context.rs
  - libsekka/src/capi.rs
  - fcitx5-sekka/src/sekka.cpp
  - fcitx5-sekka/src/sekka.h
  - libsekka/tests/realtime_guide.rs
  - fcitx5-sekka/test/guide_test.cpp
  - fcitx5-sekka/test/CMakeLists.txt
  - e2e/test_realtime_guide.py
  - fcitx5-sekka/README.md
  - fcitx5-sekka/README.en.md
  - .planning/phases/16-realtime-guide/16-UAT.md
  - .planning/phases/16-realtime-guide/16-01-PLAN.md
  - .planning/phases/16-realtime-guide/16-01-SUMMARY.md
  - .planning/phases/16-realtime-guide/16-02-PLAN.md
  - .planning/phases/16-realtime-guide/16-02-SUMMARY.md
  - .planning/phases/16-realtime-guide/16-03-PLAN.md
  - .planning/phases/16-realtime-guide/16-03-SUMMARY.md
  - .planning/phases/16-realtime-guide/16-04-PLAN.md
  - .planning/phases/16-realtime-guide/16-04-SUMMARY.md
covered_digest: "v1:sha256:b02a068392594bb4c969c34464bacbe43566c55f6f811c8c3f48aa641b2d8eb3"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 16: リアルタイムガイド 検証報告

**Phase Goal:** 最後の Ctrl-J から30秒の間、ローマ字バッファがあれば入力パネルの auxUp に第1候補が `[日本語]` の形で出る。Ctrl-G・フォーカス喪失・30秒で止まり、Ctrl-J で30秒に戻る。設定トグルは作らない
**Verified:** 2026-10-12
**Status:** passed
**Re-verification:** いいえ（初回の検証）

## 目標の達成

SUMMARY の主張は信用せず、実コード（`git diff db987d8..HEAD` の Phase 16 の変更 10 ファイル、追加 2104 行・削除 19 行）とテストの実行結果で確認した。ロードマップの成功基準 5 件を must-have の核とし、PLAN の truths を各基準に対応づけた。削除の 19 行は `build_candidate_list` を `build_candidate_list_for(&str)` に分けた際の書き換えだけで、14 種の入力形での Ctrl-J との等価性を `guide_matches_the_ctrl_j_first_candidate_for_every_input_shape` が固定している（通過を確認）。

### Observable Truths

| # | Truth（ROADMAP 成功基準） | Status | Evidence |
|---|---|---|---|
| 1 | Ctrl-J で変換してから30秒の間にローマ字を打つと、auxUp に第1候補が `[日本語]` の形で出て、打つたびに更新される（`Nihongo` → [日本語]、`nihongo` → [にほんご]）（GUIDE-01） | ✓ VERIFIED | `context.rs` の `guide_text_at` が `build_candidate_list_for`（Ctrl-J と同じ候補生成）の先頭の `display` を `[ ]` で包んで返す。`capi.rs` の `sekka_context_get_guide` → `sekka.h` の `guideAuxUpText` → `sekka.cpp` の `updatePreedit` が、`inputPanel.reset()` の後で `setAuxUp` する（`Preedit` capability で分岐しない）。単体 `guide_shows_the_ctrl_j_first_candidate_in_brackets`、統合 `guide_through_the_c_abi_is_the_bracketed_first_candidate`、E2E `test_CtrlJで変換した後に打つとauxUpに日本語のガイドが出る`、`test_打つたびとBackSpaceでガイドが更新され小文字のnihongoはにほんごになる`、`test_Preeditを持たないクライアントでもauxUpにガイドが出る`。私が再実行して通った |
| 2 | 起動後まだ Ctrl-J を押していないとき、最後の Ctrl-J から30秒たった後はガイドが出ず、Ctrl-J のたびに30秒に戻る。Ctrl-G またはフォーカス喪失でガイドが消え、次の Ctrl-J まで出ない（Ctrl-G の既存の挙動は変わらない）（GUIDE-02・GUIDE-03） | ✓ VERIFIED | 期限 `guide_deadline: Option<Instant>`（初期 `None`）。`sekka_context_trigger` の先頭で `extend_guide()`（消費の有無に関係なく、登録中の分岐より前）。`reset()` と `dispatch_input` の Ctrl-G（Ctrl あり・Alt/Super なし。`handle_registration_key` より前なので全状態）で `None` に戻す。Ctrl-G の本来の処理（確定して転送、選び直しの取消、登録の段の取消、素通し）は `stop_guide()` の後の既存コードのままで、削除行にその経路は含まれない。単体は注入時計で 29.999 秒に出て 30.000 秒で消え、20 秒後の再 Ctrl-J で 50 秒まで延びることを固定（`guide_window_shows_at_29_999_seconds_and_not_at_30_000`、`guide_window_is_extended_by_a_later_trigger`）。統合 `realtime_guide.rs` 14 本（5 状態の Ctrl-J 延長、4 状態の Ctrl-G、reset、Esc／`q` で止めない）。E2E は止める条件 7 本。**打鍵なしの30秒消去**は `test_最後のCtrlJから30秒の時点で打鍵なしにガイドが消える`（実時間で待ち、29.5〜31.0 秒に空の auxUp が届き、その後の `o` でも出ない）と、組み直し経路の `test_Ctrl_Jのたびにタイマーが…組み直される`（約 70 秒）。いずれも私が再実行して通った |
| 3 | 第1候補の表示中・選び直し中はガイドが出ない。単語登録中は登録のプロンプトが優先される。`/` の保留中は `/` の後ろのローマ字だけについて出る（GUIDE-04） | ✓ VERIFIED | `guide_text_at` が `registration.is_some()`・`state != Input`・`last_commit.is_some()` で `None`、先頭の `/` を 1 回だけ外し、残りが空なら `None`。C++ は `updatePreedit` が登録中は `updateRegistrationPanel` に全部任せ、`guideShown_ = false` にするのでタイマー満了でも登録パネルを再描画しない。単体 `guide_is_hidden_in_the_commit_display_and_during_reselection`、`guide_is_hidden_while_registering_at_every_step`（WR-02 修正後は内側の段が窓を持たないことを固定）、`guide_uses_only_the_romaji_after_a_held_slash`。E2E `test_第1候補の表示中と選び直し中はガイドが出ない`、`test_単語登録中は登録のプロンプトが出てガイドは出ない`、`test_スラッシュの保留中は後ろのローマ字だけについて出る`。通過を確認 |
| 4 | ガイドの計算を足しても、フル辞書での Ctrl-J の E2E 遅延が予算（中央値・最大値とも 100ms 未満、SC-001）に収まり、打鍵ごとの応答の遅れが計測で記録されている（GUIDE-05） | ✓ VERIFIED | `e2e/test_full_dict_latency.py` は無変更（`dfd57e4` からの diff 空）で、窓が開いた状態の Ctrl-J を中央値・最大値とも 100ms で assert する。私の再実行で PASSED（下記の計測）。打鍵ごとの往復は新規 `test_フル辞書で打鍵ごとの応答の遅れをガイド無しと有りの対で記録する` が 3 語（`Nihongo`・`Kanji`・`kyouhaiitenkidesune`）をガイド無し・有りの対で測り、`[GUIDE-05]` の行に記録する。IN-04 の修正後、この新テストの合否は中央値のみ（最大値は記録だけ）。測定した最大値は 1.9〜3.1ms で、最大値を assert に使わなくても予算 100ms の 3.1% 以下であり、成功基準の文面（最大値も 100ms 未満）は実測で満たされている |
| 5 | GUIDE-01〜04 が libsekka・ctest・隔離 fcitx5 の E2E（auxUp の内容と30秒の打ち切りを含む）で固定され、実デスクトップでの見え方を目視 UAT で確認し、3層テストゲートが全通過する（TEST-08） | ✓ VERIFIED | libsekka: 単体（lib 452）＋統合 `realtime_guide.rs` 14 本。ctest: `guide_test.cpp`（`guideAuxUpText`・`guideTimerDelayUsec` を本物のまま呼ぶ）を含め 85/85（私が再実行）。E2E: `test_realtime_guide.py` 16 本（auxUp の内容と 30 秒の打ち切りを含む）。UAT: `16-UAT.md` の `status: complete`、M1〜M8 全て ok、判定 PASS（2026-10-12、ユーザーが実 Hyprland に繋いだ隔離 fcitx5 の gedit で実施）。3層ゲートはオーケストレーターが HEAD 215774b で cargo（lib 452・bin 21・realtime_guide 14・romaji_debt 3・slash_separator 18）、ctest 85/85、pytest 230 passed・1 xfailed を確認し、私は cargo 全体と ctest 全体を再実行して同じ結果を得た（pytest 全体は下記の対象分のみ再実行） |

**Score:** 5/5 truths verified（behavior_unverified 0）

#### 振る舞い依存の truth の扱い

状態遷移・取消・順序に関わる truth（30 秒の境目、Ctrl-J での再延長、Ctrl-G／reset での停止、タイマー満了での消去、登録中のタイマー満了）は、いずれも該当する通過済みのテストがある。symbol の存在だけで VERIFIED にした truth はなく、PRESENT_BEHAVIOR_UNVERIFIED は 0 件。登録中にタイマーが満了しても登録パネルを壊さないこと（M8）の E2E は無く、ユーザーの目視（M8 ok）が根拠である。コード側の根拠は `updatePreedit` が登録中に `guideShown_ = false` にし、タイマーのコールバックが `guideShown_` の真のときだけ再描画することで、読解で確認した。

### Required Artifacts

| Artifact | Expected | Status | Details |
|---|---|---|---|
| `libsekka/src/context.rs` | 期限 `guide_deadline`、`extend_guide[_at]`・`stop_guide`・`guide_remaining_at`・`guide_text_at`、`build_candidate_list_for`、`reset` での閉鎖 | ✓ VERIFIED | 実在・実質的・配線済み。単体 20 本前後のガイドのテストあり（`guide_*`） |
| `libsekka/src/capi.rs` | `sekka_context_get_guide`・`sekka_context_guide_remaining_ms`、`sekka_context_trigger` の延長、Ctrl-G の停止 | ✓ VERIFIED | `#[no_mangle]` の C ABI、NULL 安全（`guide_functions_are_null_safe`）。追加 74 行 |
| `fcitx5-sekka/src/sekka.h` | 手書きの前方宣言、`guideAuxUpText`、`guideTimerDelayUsec`、`syncGuideTimer`・`guideShown_`・`guideTimer_` | ✓ VERIFIED | 宣言が `capi.rs` と一致（ctest が `sekka.h` を直接 include してビルドが通る） |
| `fcitx5-sekka/src/sekka.cpp` | `updatePreedit` の auxUp、`syncGuideTimer`（1 回きりのタイマー）、`keyEvent` 末尾と `reset` での呼び出し、デストラクタでの取消 | ✓ VERIFIED | 実在・実質的・配線済み。`~SekkaState` で `guideTimer_.reset()` を最初に行う。コールバックは自分を `reset()` せず、IN-01 の修正で早い発火時に `setTime`＋`setOneShot` で組み直す |
| `libsekka/tests/realtime_guide.rs` | 公開 C ABI のみで駆動する統合テスト | ✓ VERIFIED | 14 本、全通過。期待値は具体的 |
| `fcitx5-sekka/test/guide_test.cpp`・`CMakeLists.txt` | ctest のガイド表示のテスト | ✓ VERIFIED | ctest に登録済み、85/85 に含まれ全通過 |
| `e2e/test_realtime_guide.py` | 隔離 fcitx5 の E2E | ✓ VERIFIED | 16 本（`slow` 3 本を含む）全通過。`conftest.py` は無変更 |
| `fcitx5-sekka/README.md`・`README.en.md` | `/` 区切りとガイドの段落（1 回だけ） | ✓ VERIFIED | 日英で同内容。「設定項目は無い」と明記 |
| `16-UAT.md` | 先頭に `status:` を持つ目視 UAT の記録 | ✓ VERIFIED | `status: complete`、M1〜M8 ok、判定 PASS |

### Key Link Verification

| From | To | Via | Status | Details |
|---|---|---|---|---|
| `sekka.cpp` `keyEvent`（トリガーキー） | `capi.rs` `sekka_context_trigger` → `context.rs` `extend_guide` | トリガーキー一致で `sekka_context_trigger`、その先頭で延長 | ✓ WIRED | 消費の有無・登録中かどうかに関係なく実行（登録中の分岐より前） |
| `capi.rs` `dispatch_input`（Ctrl-G） | `context.rs` `stop_guide` | `ctrl_letter(keysym, b'g')`、Alt/Super なし | ✓ WIRED | `handle_registration_key` と `is_registering` の分岐より前なので全状態に効く |
| `sekka.cpp` `reset` | `sekka_context_reset` → `reset()` の `guide_deadline = None` | フォーカス喪失・IM 切替・明示リセットで 1 か所 | ✓ WIRED | `commitPending` の有無に関わらず `sekka_context_reset` を通る。E2E（FocusOut の直後に空の auxUp、WR-02 の変異テストで検出力確認済み） |
| `updatePreedit` | `sekka_context_get_guide` → `guideAuxUpText` → `setAuxUp` | `inputPanel.reset()` の後で呼ぶ | ✓ WIRED | `reset()` が auxUp も消すため順序が必要で、コード上その順 |
| `keyEvent` 末尾／`reset` | `syncGuideTimer` → `sekka_context_guide_remaining_ms` → `addTimeEvent` | 残り時間（libsekka が唯一の期限の持ち主）から 1 回きりのタイマーを組む | ✓ WIRED | 残りが 0 ならタイマーを落とし、描画済みなら再描画（Pitfall 10 の競合対策） |
| `build_candidate_list_for` | Ctrl-J（`convert_and_stage`）と `guide_text_at` | 同じ関数を共有 | ✓ WIRED | 14 種の入力形で等価（単体で固定） |

### Data-Flow Trace (Level 4)

ガイドの文字列は、辞書（`guide_test_context` では固定の辞書、E2E では `guide_dict_db`、GUIDE-05 ではフル辞書）の検索結果 → `build_candidate_list_for` → `guide_text_at` → C ABI の `CString` → `Text` → `UpdateClientSideUI` の body[2] まで実測で一致する（静的値・ハードコードなし）。期限は `Instant::now()` と注入時計の両方で同じ `guide_remaining_at` を通る。✓ FLOWING

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|---|---|---|---|
| Phase 15 の統合テスト（`/` 区切りの退行なし） | `cd libsekka && cargo test --test slash_separator` | 18 passed; 0 failed | ✓ PASS |
| Phase 16 の統合テスト | `cd libsekka && cargo test --test realtime_guide` | 14 passed; 0 failed | ✓ PASS |
| cargo 全体 | `cd libsekka && cargo test` | lib 452・bin 21・realtime_guide 14・romaji_debt 3・slash_separator 18、失敗 0 | ✓ PASS |
| ctest 全体 | `ctest --test-dir fcitx5-sekka/build` | 85/85 passed | ✓ PASS |
| Phase 15 と Phase 16 の E2E（30 秒待ちを含む） | `cd e2e && pytest -q -rA test_slash_separator.py test_realtime_guide.py` | 34 passed in 124.45s（`/` 区切り 18 本＋ガイド 16 本） | ✓ PASS |
| SC-001（窓が開いた状態のフル辞書 Ctrl-J 遅延） | `cd e2e && pytest -q -rA test_full_dict_latency.py` | 3 passed。`Nihongo` 中央値 0.709ms・最大 0.921ms、`Kanji` 中央値 1.849ms・最大 2.398ms、起動後初回 1.038ms | ✓ PASS |
| 3 層ゲートの pytest 全体 | オーケストレーターが HEAD 215774b で実施 | 230 passed・1 xfailed | ✓ PASS（私は全体を再実行していない。対象の 37 本は上のとおり再実行） |

#### GUIDE-05 の計測（予算 100ms）

16-03 が捕捉した値（16-03-SUMMARY・16-04-SUMMARY の転記元）:

| 語 | ガイド無し 中央値 / 最大 | ガイド有り 中央値 / 最大 | 標本数 |
|---|---|---|---|
| `Nihongo` | 0.139ms / 0.228ms | 0.741ms / 2.221ms | 70+70 |
| `Kanji` | 0.140ms / 0.147ms | 1.767ms / 2.932ms | 50+50 |
| `kyouhaiitenkidesune` | 0.143ms / 0.153ms | 0.500ms / 1.463ms | 190+190 |

Ctrl-J の遅延（SC5、窓が開いた状態）は `Nihongo` 中央値 0.564ms・最大 0.789ms、`Kanji` 中央値 1.742ms・最大 2.174ms。

本検証での再測定（上の表とは別の実行。ばらつきの確認）: `Nihongo` ガイド有り 中央値 0.669ms・最大 2.607ms、`Kanji` ガイド有り 中央値 2.007ms・最大 3.117ms、`kyouhaiitenkidesune` ガイド有り 中央値 0.515ms・最大 1.884ms。どれも予算 100ms の 3.2% 以下。ガイドを足したことによる増加は、1 打鍵の往復で中央値 最大約 2.0ms（`Kanji`）。

合否の判定方法についての注記: IN-04 の修正で、1 打鍵の往復の E2E は中央値だけを assert し、最大値は `[GUIDE-05]` の行に記録するだけにした（壁時計の最大値は外れ値で跳ねるため）。ROADMAP の文面は「中央値・最大値とも 100ms 未満」で、最大値を自動では assert していないが、記録された最大値（再測定を含め 3.2ms 以下）は予算を桁違いに下回る。Ctrl-J そのものの遅延（SC-001）は既存テストが中央値と最大値の両方を assert し続けている。

### Probe Execution

このフェーズは `probe-*.sh` を宣言していない。Step 7c: スキップ。

### Requirements Coverage

PLAN 4 本の `requirements` は GUIDE-01〜05 と TEST-08 に分かれて宣言され、REQUIREMENTS.md のトレーサビリティ表で Phase 16 に割り当てられた ID と一致する。孤児（ORPHANED）はない。

| Requirement | Source Plan | Status | Evidence |
|---|---|---|---|
| GUIDE-01 | 16-01 | ✓ SATISFIED | 成功基準 1 |
| GUIDE-02 | 16-01, 16-02, 16-03 | ✓ SATISFIED | 成功基準 2（打鍵なしの 30 秒消去は E2E と UAT M4） |
| GUIDE-03 | 16-02 | ✓ SATISFIED | 成功基準 2。Ctrl-G は「Ctrl あり・Alt/Super なし」（下の確認事項を参照） |
| GUIDE-04 | 16-01, 16-02 | ✓ SATISFIED | 成功基準 3 |
| GUIDE-05 | 16-03 | ✓ SATISFIED | 成功基準 4 |
| TEST-08 | 16-01〜16-04 | ✓ SATISFIED | 成功基準 5。UAT は PASS |

### Prohibitions

16-0x-PLAN の `must_haves` に prohibitions ブロックは無い。ROADMAP・CONTEXT の禁止事項は次のとおり。

| 禁止事項 | 判定 | 根拠 |
|---|---|---|
| 設定トグル・隠し設定を作らない（モードレス優先） | 守られている（決定的証拠） | `GUIDE_WINDOW` と `extend_guide_at` は C ABI にも設定にも出ていない（`sekka.h`・`sekka.cpp` に環境変数や設定項目の追加なし）。30 秒の E2E は実時間で待つ |
| `romaji.rs`・`kana_romaji.rs`・`conversion.rs`・`e2e/conftest.py`・`e2e/dbus_helpers.py`・`e2e/test_full_dict_latency.py` を変えない | 守られている（決定的証拠） | `dfd57e4..HEAD` の diff が空 |
| 候補窓・preedit にガイドを出さない／常時表示しない／2 行離れたら止める条件を入れない（Out of Scope） | 守られている（判定） | auxUp にだけ出し、条件は 30 秒・Ctrl-G・リセットのみ |
| ログに入力内容を出さない（D-102/D-105） | 守られている（判定） | ガイド文字列は `Text` にだけ渡り、`sekka.cpp` の追加部分に `FCITX_*` のログ出力なし |
| 実デスクトップの fcitx5 に触れない | 守られている | 本検証は `systemctl`・実 fcitx5 に触れていない。E2E は隔離 DBus・隔離 HOME |

### Anti-Patterns Found

Phase 16 の追加行に `TBD`・`FIXME`・`XXX`・`TODO`・`HACK` はない。スタブ・空実装・ハードコードされた空データはなし。

| File | Line | Pattern | Severity | Impact |
|---|---|---|---|---|
| `libsekka/src/capi.rs` | 1448 付近 | doc が "Rounded up" だが実装は常に +1ms（レビュー IN-02） | ℹ️ Info | 期限より早く鳴らないことは満たす。ドキュメントの正確さのみ。意図的に未対応 |
| `libsekka/src/context.rs` | 1020, 337 付近 | `extend_guide_at`・`GUIDE_WINDOW` が `pub`（`pub(crate)` で足りる）（IN-03） | ℹ️ Info | C ABI や設定には出ていない。クレートの外からの注入口が見えるだけ。意図的に未対応 |
| `fcitx5-sekka/test/guide_test.cpp`, `fcitx5-sekka/src/sekka.h` | 23, 129 付近 | コード中の「plan 16-03」等の計画番号への参照（IN-05） | ℹ️ Info | コメントの古さの原因になりうるだけ。意図的に未対応 |

レビューは critical 0・warning 2・info 5。WR-01（タイマー組み直しの E2E、`e6bb0a9`）、WR-02（検出できないアサーション 2 件、`d55a5ee`）、IN-01（早い発火で組み直し、`e60117a`）、IN-04（GUIDE-05 の合否を中央値のみに、`55f3026`）は修正済み。IN-02・IN-03・IN-05 は既知の軽微な残りとして意図的に未対応で、BLOCKER・WARNING はない。

### Human Verification Required

必須の人手確認は残っていない。実デスクトップの見え方（TEST-08 の目視 UAT）は 16-UAT.md の M1〜M8 で済んでいる。

#### 参考（情報提供。状態を `human_needed` にしない）: 研究 A2 のユーザー確認

Ctrl+Alt+G・Ctrl+Super+G がガイドの窓を閉じないこと（研究 A2、`[ASSUMED]`）は、ユーザーが確認していない。M1〜M8 の対象外だった。ガイドの停止は既存の取消の条件（Ctrl あり・Alt／Super なし）に揃えてあり、Ctrl+Alt+G は既存でも取消にならず「その他のキー」として転送される経路なので、ガイドも止めない。これは要件の文面（"Ctrl-G"）の範囲内で、成功基準 2 の「Ctrl-G で消える」は満たされており、この判断は目標の達成を妨げない。ユーザーが異なる扱いを望む場合（Ctrl+Alt+G でも止めたい等）に限り、`capi.rs` の判定条件とテストを足す変更になる。現状は固定するテストが無い。

### Gaps Summary

ギャップなし。

---

## 申し送り・記録

- **covered_files の境界**: ROADMAP の v1.5 境界どおり、Phase 16 は共有ファイル 4 つ（`context.rs`・`capi.rs`・`sekka.cpp`・`sekka.h`）を含める。共有の計画文書（REQUIREMENTS／ROADMAP／PROJECT／STATE）、`16-VALIDATION.md`、本ファイルは含めていない。VERIFICATION は `code-review --fix`（最終コミット `e6bb0a9`、報告 `215774b`）の後に作った。
- **Phase 15 の退行確認**: 統合 `slash_separator` 18 本と E2E `test_slash_separator.py` 18 本を本検証で再実行し、全通過。`context.rs`・`capi.rs` の Phase 15 部分は Phase 16 の covered_files の指紋に含まれて守られる。
- **範囲外の注記（v1.5 の対象外）**: README の編集により、アーカイブ済みの v1.4 Phase 13 の VERIFICATION の covered_files（README の指紋）は stale になる。v1.4 は閉じていて v1.5 の closeout の対象ではないため、範囲外として受け入れる。
- **research の持ち越し**: A3（期限の直前の競合の再現テストなし。実害は IN-01 の組み直しで吸収）と A5（sd-event 以外のバックエンドは未確認）は、いずれも fcitx5 の通常の構成（sd-event）の範囲では影響がなく、目標の達成を妨げない。

_Verified: 2026-10-12_
_Verifier: Claude (gsd-verifier)_
