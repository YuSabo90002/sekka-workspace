---
phase: 16-realtime-guide
plan: 03
subsystem: fcitx5-addon-timer / e2e / docs
tags: [cpp, fcitx5, event-loop, timer, realtime-guide, e2e, latency, readme, three-layer-gate]

requires:
  - phase: 16-realtime-guide
    provides: "16-02 の sekka_context_guide_remaining_ms と guideTimerDelayUsec（ctest 固定済み）、16-01 の guideAuxUpText と updatePreedit の setAuxUp、E2E 13本"
  - phase: 15-slash-separator
    provides: "README に書く / 区切りの挙動（D-219〜D-224）"
provides:
  - "最後の Ctrl-J から30秒の時点で、打鍵が無くても auxUp のガイドが消える（C++ の1回きりのタイマー。D-229）"
  - "SekkaState の syncGuideTimer()・guideShown_・guideTimer_（待ち時間は libsekka の残り時間だけ。IC の破棄・リセットで取り消し、登録中の期限切れは登録パネルに触れない）"
  - "フル辞書での Ctrl-J の遅延と、打鍵ごとの応答の遅れ（ガイド無し・有りの対）が予算 100ms 未満で記録された（GUIDE-05）"
  - "README（日英）に / 区切りとリアルタイムガイドの段落"
  - "フェーズの3層ゲート（cargo / ctest / pytest）が全て緑"
affects: [16-04]

actuals:
  tokens: 3400
  tasks: 3
  commits: 3

tech-stack:
  added: []
  patterns:
    - "期限の真実は libsekka の1か所。C++ は sekka_context_guide_remaining_ms を guideTimerDelayUsec で µs にして待つだけで、30秒の定数も独自の換算も持たない"
    - "1回きりのタイマーを SekkaState のメンバー（unique_ptr<EventSourceTime>）にして、組み直しは setTime(now + µs) と setOneShot()、破棄は次の syncGuideTimer() かデストラクタの先頭"
    - "実時間で待つ E2E は1本に限り、recv_messages(timeout=0.2) を締切まで自前で回す（drain_all の hard_timeout では31秒を待てない）"

key-files:
  created: []
  modified:
    - fcitx5-sekka/src/sekka.h
    - fcitx5-sekka/src/sekka.cpp
    - e2e/test_realtime_guide.py
    - fcitx5-sekka/README.md
    - fcitx5-sekka/README.en.md

key-decisions:
  - "組み直しは setNextInterval でなく setTime(now(CLOCK_MONOTONIC) + µs) と setOneShot()。作成直後にも setOneShot() を呼ぶ（研究 A1・A5）"
  - "syncGuideTimer() の残り 0 以下の枝で、guideShown_ なら updatePreedit() を呼んで描き直す（期限の直前に描いたガイドが次の打鍵まで残る競合を閉じる。研究 A3）"
  - "README は書く（CONTEXT の Claude's Discretion の決定）。Phase 16 だけが1回、Phase 15 の / 区切りもまとめて日英に足した。単語登録（Ctrl-R）には触れない"
  - "GUIDE-05 の『記録』は SUMMARY と VERIFICATION への転記で満たす（ファイル出力・record_only は使わない。研究 Open Questions 3）"

patterns-established:
  - "止めるタイマーのテストは『入れる前に赤（31.5秒まで届かない）を確かめる』。赤の理由が assertion（elapsed が None）であることを見てから実装する"
  - "GUIDE-05 のように窓を開いたままの計測は、各回の頭で素通しの Ctrl-J を打って30秒に戻す"

requirements-completed: [GUIDE-02, GUIDE-05, TEST-08]

coverage:
  - id: D1
    description: "最後の Ctrl-J から30秒の時点で、キーを打っていなくても auxUp のガイドが消え、その後に打っても出ない（D-229）"
    requirement: "GUIDE-02"
    verification:
      - kind: e2e
        ref: "e2e/test_realtime_guide.py#test_最後のCtrlJから30秒の時点で打鍵なしにガイドが消える"
        status: pass
    human_judgment: false
  - id: D2
    description: "既存の E2E（このフェーズの13本、Phase 15 を含む）がタイマーの追加で退行しない。Ctrl-G・フォーカス喪失・リセット・登録中の経路が従来どおり"
    requirement: "TEST-08"
    verification:
      - kind: e2e
        ref: "cd e2e && pytest test_realtime_guide.py -v -rA（14 passed）"
        status: pass
      - kind: e2e
        ref: "cd e2e && pytest -v -rA（229 passed, 1 xfailed）"
        status: pass
    human_judgment: false
  - id: D3
    description: "フル辞書で Ctrl-J の遅延が（窓が開いた状態で）中央値・最大値とも100ms未満のまま（GUIDE-05）"
    requirement: "GUIDE-05"
    verification:
      - kind: e2e
        ref: "e2e/test_full_dict_latency.py#test_フル辞書でCtrl_JのE2E遅延が中央値と最大値ともに100ms未満である[Nihongo]"
        status: pass
      - kind: e2e
        ref: "e2e/test_full_dict_latency.py#test_フル辞書でCtrl_JのE2E遅延が中央値と最大値ともに100ms未満である[Kanji]"
        status: pass
    human_judgment: false
  - id: D4
    description: "打鍵ごとの応答の遅れをガイド無し・有りの対で3語（Nihongo・Kanji・kyouhaiitenkidesune）について測り、中央値・最大値とも100ms未満で記録した（GUIDE-05）"
    requirement: "GUIDE-05"
    verification:
      - kind: e2e
        ref: "e2e/test_realtime_guide.py#test_フル辞書で打鍵ごとの応答の遅れをガイド無しと有りの対で記録する"
        status: pass
    human_judgment: false
  - id: D5
    description: "フェーズの3層ゲート（cargo fmt/clippy/test、ctest、pytest）が31秒の1本とフル辞書のテストを含めて全て緑"
    requirement: "TEST-08"
    verification:
      - kind: other
        ref: "Task 3 の verify 1本目（fmt・clippy・build_command・cargo test・ctest・pytest -v -rA）"
        status: pass
    human_judgment: false
  - id: D6
    description: "単語登録中にタイマーが切れたときの登録パネルの見え方（D-170）"
    verification: []
    human_judgment: true
    rationale: "実時間で待つ E2E を1本に限る D-233 に従い E2E では見ていない。guideShown_ の分岐の位置は verify で確かめた。見え方は 16-04 の UAT の M8"
  - id: D7
    description: "README（日英）の / 区切りとガイドの説明が利用者に分かる内容か"
    verification: []
    human_judgment: true
    rationale: "文面の分かりやすさは機械では判定できない。含むべき語と追加のみの差分は verify で確かめた"

duration: 9min
completed: 2026-10-11
status: complete
plan_head_before: 66eb421522118a48beb57da62f138d773c49d81e
commits: 3
---

# Phase 16 Plan 03: 30秒の自動消去・GUIDE-05 の計測・README Summary

**最後の Ctrl-J から30秒の時点で、打鍵が無くてもガイドを消す1回きりのタイマーを `SekkaState` に入れ（待ち時間は libsekka の残り時間だけ、実測 30.001 秒）、フル辞書で Ctrl-J と1打鍵の遅れが100ms を大きく下回ることを記録し、README（日英）に `/` 区切りとガイドを書いた。**

## Performance

- **Duration:** 約9分（実時間で31秒待つ E2E と3層ゲートの待ちを含む）
- **Started:** 2026-10-11T15:27:51Z
- **Completed:** 2026-10-11T15:36:52Z（タスク完了時。SUMMARY の作成は含まない）
- **Tasks:** 3（すべて auto。Task 1 は tdd="true"）
- **Files modified:** 5（新規 0、変更 5）

## Accomplishments

- `SekkaState` に1回きりのタイマー `guideTimer_` と `syncGuideTimer()` を足した。待つ時間は `sekka_context_guide_remaining_ms` を `guideTimerDelayUsec`（16-02 で ctest 固定）で µs にしたものだけで、C++ に30秒の定数も独自の換算も無い。`keyEvent()` の最後（`if (consumed)` の外）と `reset()` で組み直し、`~SekkaState()` の最初の文で取り消す。
- 単語登録中の分岐は `updateRegistrationPanel()` の前に `guideShown_ = false;`。登録中に期限が来てもコールバックは何もしない。`updateRegistrationPanel`・`checkAndCommit`・`attachCandidateList` は `d3f9844` と同一。
- 実時間で31秒待つ E2E を1本（D-233）。Ctrl-J から 30.001 秒で auxUp が空の UpdateClientSideUI が届き、その後に打っても空のまま。
- GUIDE-05: 無変更の `test_full_dict_latency.py` の SC5 が窓の開いた状態で PASSED、新しい E2E が3語についてガイド無し・有りの1打鍵の往復を測って記録した。
- README（日英）の「操作」「Usage」の終わりに `/` 区切り（Phase 15）とリアルタイムガイド（Phase 16）の段落を足した。差分は追加のみ。
- フェーズの3層ゲート（cargo fmt・clippy・test、ctest、pytest）が全て緑。

## 申し送り（plan の `<output>` の項目）

### Task 1 の赤（タイマーを入れる前）と `[D-229]` の実測

- 赤: `cd e2e && pytest test_realtime_guide.py -v -rA -k 30秒` が `FAILED test_realtime_guide.py::test_最後のCtrlJから30秒の時点で打鍵なしにガイドが消える`（`AssertionError: 最後の Ctrl-J から30秒の時点で打鍵なしに消えていない（D-229）: 実測 None`、`1 failed, 13 deselected in 31.63s`）。落ちたのは `[日本語]` の確認の後の「消えるまで待つ」の assertion で、31.5 秒まで届かなかった。期待どおりの理由での赤。
- 緑: タイマーを入れた後は同じテストが PASSED。`[D-229] 打鍵なしの消去: Ctrl-J から 30.001 秒`（29.5〜31.0 秒の範囲内）。3層ゲートの pytest 全体の中でも `[D-229] 打鍵なしの消去: Ctrl-J から 30.001 秒`。
- E2E 14本の結果行（`test_realtime_guide.py` 単独、`14 passed in 43.02s`）: 次の14本が PASSED。`test_CtrlJで変換した後に打つとauxUpに日本語のガイドが出る`・`test_第1候補の表示中と選び直し中はガイドが出ない`・`test_単語登録中は登録のプロンプトが出てガイドは出ない`・`test_スラッシュの保留中は後ろのローマ字だけについて出る`・`test_打つたびとBackSpaceでガイドが更新され小文字のnihongoはにほんごになる`・`test_Preeditを持たないクライアントでもauxUpにガイドが出る`・`test_バッファがあるときのCtrlGは確定と転送を変えずにガイドを止める`・`test_選び直し中のCtrlGは取り消してガイドを止める`・`test_単語登録中のCtrlGは段を取り消してガイドを止める`・`test_何も無いときのCtrlJとCtrlGは素通しのまま窓を開けて閉じる`・`test_フォーカス喪失でガイドが止まる`・`test_明示リセットでガイドが止まる`・`test_選び直しのCtrlJで窓が開きEscとqでは止まらない`・`test_最後のCtrlJから30秒の時点で打鍵なしにガイドが消える`。

### GUIDE-05 の記録（`[GUIDE-05]` の3行と `[SC5]` の2行）

3層ゲートの pytest（`pytest -v -rA`）で捕捉した行（GUIDE-05 の「記録」はこの SUMMARY と VERIFICATION への転記で満たす。研究 Open Questions 3）:

```
[GUIDE-05] フル辞書 Nihongo 1打鍵の往復: ガイド無し 中央値=0.139ms 最大値=0.228ms / ガイド有り 中央値=0.741ms 最大値=2.221ms n=70+70
[GUIDE-05] フル辞書 Kanji 1打鍵の往復: ガイド無し 中央値=0.140ms 最大値=0.147ms / ガイド有り 中央値=1.767ms 最大値=2.932ms n=50+50
[GUIDE-05] フル辞書 kyouhaiitenkidesune 1打鍵の往復: ガイド無し 中央値=0.143ms 最大値=0.153ms / ガイド有り 中央値=0.500ms 最大値=1.463ms n=190+190
[SC5] フル辞書 Nihongo Ctrl-J遅延: 中央値=0.564ms 最大値=0.789ms 最小値=0.382ms samples=20
[SC5] フル辞書 Kanji Ctrl-J遅延: 中央値=1.742ms 最大値=2.174ms 最小値=1.559ms samples=20
```

- `n` は「ガイド無しの標本数+ガイド有りの標本数」（先頭2回を捨てた10回分の全打鍵）。どれも予算 100ms の 2% 以下。ガイドを足したことで Ctrl-J の遅延は予算内のまま、1打鍵の往復は中央値で最大 1.8ms（`Kanji`）まで増える。
- 測ったことの確認: ガイド無しの各回の最後の auxUp が空、ガイド有りの各回の最後の auxUp が `[` で始まることを assert している。フル辞書は SKK-JISYO.L が見つかり、SKIPPED ではなく PASSED。
- ガイド有りの標本のうち SC5（Ctrl-J）は、各回の Ctrl-J が窓を開き直した状態で測られている（無変更のテストのまま）。

### cargo・ctest・pytest の件数（フェーズの3層ゲート、Task 3 の verify 1本目）

- `cargo fmt --check`・`cargo clippy --all-targets -- -D warnings`: 緑。
- `cargo test`: lib 452 passed・1 ignored、bin（`sekka-dict-tool`）21 passed、`realtime_guide` 14 passed、`romaji_debt` 3 passed、`slash_separator` 18 passed、doc-test 0。フェーズの単体11本（lib の guide 系）・統合14本が含まれ、Phase 15 の統合18本も緑。
- `ctest`: `100% tests passed, 0 tests failed out of 85`（`SekkaGuideTest` 9本＝C ABI の契約5本＋C++ のガイド表示4本を含む。16-02 の後から変わらない）。
- `pytest`: `229 passed, 1 xfailed in 184.99s (0:03:04)`（16-02 の後の 227 passed に、このプランの E2E 2本。xfailed は既存の `test_脱落_Henkaでは変換が上位5件に含まれる`）。このフェーズの E2E は15本（`def test_` 15）すべて PASSED、Phase 15 のトレーサー E2E も PASSED。

### 研究 A1・A3・A5 の扱い

- A1（`setNextInterval` の版）: 組み直しは `setNextInterval` を使わず `setTime(now(CLOCK_MONOTONIC) + usec)` と `setOneShot()`。下限 5.1.13 での `setNextInterval` の有無を確かめる必要を避けた。この環境の fcitx5 5.1.16（sd-event）で E2E が緑であることが根拠。
- A5（1回きりの既定）: 作成直後にも `setOneShot()` を呼ぶ。sd-event は既定で1回きりだが、別のバックエンド（libuv）で同じとは限らないため明示した。この環境以外では実測していない。
- A3（期限の直前の競合）: `syncGuideTimer()` の `usec == 0` の枝で `guideShown_` なら `updatePreedit()` を呼んでガイドを閉じる。**この競合そのものを再現するテストは置いていない**（数百 µs の窓で再現が不安定になるため。plan のとおり）。E2E 全体と3層ゲートに退行が無いことだけを根拠にしている。外した場合の害は『次の打鍵までガイドが残る』だけ。
- fcitx5 のログ: 直近の pytest 実行の隔離 fcitx5 のログ202件に ERROR 行（` E ` 行）は無い。ガイドの文字列・タイマーの発火のログ出力は足していない。

### README を書いたこと（CONTEXT の Claude's Discretion）と v1.4 の指紋

- README（日英）に、`/` 区切り（`Linux/Nihongo` + Ctrl-J → Linux日本語、`and/or` + 空白 → and/or、ローマ字が無いときの `/` はそのまま）とリアルタイムガイド（Ctrl-J から30秒、`[日本語]`・`[にほんご]`、第1候補の表示中と選び直し中は出ない、Ctrl-J で30秒に戻る、30秒・Ctrl-G・フォーカス移動で消える、Ctrl-G のほかの働きは変わらない、設定項目は無い）の段落を足した。単語登録（Ctrl-R）と本家の「2行離れたら止める」条件には触れていない。
- **`fcitx5-sekka/README.md`・`README.en.md` は v1.4 の Phase 13 の VERIFICATION（アーカイブ済み）の `covered_files` に入っているので、この変更でそのフェーズの指紋は stale になる。** v1.4 は閉じていて v1.5 の closeout の対象ではないため受け入れた（flagged assumption）。16-04 の SUMMARY で VERIFICATION に申し送る。

### 16-04 への申し送り

- このプランの最後のコミット（SUMMARY を足すコミット）の後は、`libsekka/`・`e2e/`・`fcitx5-sekka/` を変えるコミットを作らない（UAT はこの成果物で行う）。コード側の最後のコミットは `ac3c9cb`、`plan_head_before` は `66eb421`。
- UAT の M8（単語登録中に30秒が切れても登録パネルが壊れない）は、E2E で見ていないので目視で確かめる。実デスクトップでの auxUp だけのポップアップの見え方（研究 A7）も UAT の対象。
- VERIFICATION に書く確認事項: 研究 A2（Ctrl+Alt+G・Ctrl+Super+G は窓を閉じない。16-02 から）、A3（競合の再現テストなし）、A5（sd-event 以外のバックエンドは未確認）。

### STATE の `completed_phases`

- コードのタスク（Task 1〜3）の間は `completed_phases: 2`・`percent: 67` のままだった（確認済み）。閉じ作業の結果は下の『STATE 閉じ作業』。

## Task Commits

1. **Task 1: 最後の Ctrl-J から30秒の時点で打鍵なしにガイドを消す1回きりのタイマー（赤の E2E → `sekka.h`・`sekka.cpp` → 緑）** - `3b26a42` (feat)
2. **Task 2: README（日英）に `/` 区切りとリアルタイムガイドの段落** - `21ae887` (docs)
3. **Task 3: フル辞書で打鍵ごとの応答の遅れをガイド無し・有りの対で測る E2E（GUIDE-05）と3層ゲート** - `ac3c9cb` (test)

**Plan metadata:** 本 SUMMARY のコミット（docs: complete plan）

## Files Created/Modified

- `fcitx5-sekka/src/sekka.h` - `#include <memory>`・`<fcitx-utils/event.h>`、`SekkaState` の `syncGuideTimer()`・`guideShown_`・`guideTimer_`（削除行 0）
- `fcitx5-sekka/src/sekka.cpp` - `syncGuideTimer()` の定義、`keyEvent` 末尾・`reset`・`~SekkaState`・`updatePreedit` からの呼び出し（削除行 0）
- `e2e/test_realtime_guide.py` - E2E 2本（31秒の1本・GUIDE-05）、補助 `_消えるまで待つ`・`_往復ミリ秒`、定数 `GUIDE05_ROUNDS`・`GUIDE05_WARMUP`・`LATENCY_BUDGET_MS`
- `fcitx5-sekka/README.md` - 「操作」節の終わりに `/` 区切りとガイドの段落
- `fcitx5-sekka/README.en.md` - 「Usage」節の終わりに同じ内容の英語の段落

## Decisions Made

- 組み直しは `setTime` ＋ `setOneShot()`、作成直後にも `setOneShot()`（A1・A5）。
- 残り 0 以下の枝で `guideShown_` なら描き直す（A3）。
- README を書く。Phase 16 だけが1回、Phase 15 の `/` もまとめる。
- GUIDE-05 の記録は SUMMARY／VERIFICATION への転記。

## Deviations from Plan

None - plan executed exactly as written.

（Task 1 の赤と実装は plan どおり1コミットにした。plan の verify はすべて文字どおりに通り、rustfmt との食い違いは起きなかった。）

## Issues Encountered

- 初回の `pytest` が `sekka_addon_fresh` の鮮度検査のために `libsekka` を再ビルドした（ソースは変わっていない）。影響なし。

## Known Stubs

なし。

## Threat Flags

なし（`d3f9844` からの `fcitx5-sekka/src` の追加行にログ出力・環境変数・30秒の定数が無いことを Task 1 の verify で確認。新しい信頼境界・依存・設定は無い。タイマーの寿命は `SekkaState` に結びつけ、`~SekkaState()` の最初の文で取り消している）。

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- 16-04（目視 UAT と VERIFICATION）は、この成果物の上で行える。上の『16-04 への申し送り』を参照。
- ブロッカーなし。

## STATE 閉じ作業

- ツールが書いた値: `state.advance-plan` が `completed_phases: 7`・`percent: 86`（`state.update-progress` も 86 を返した。`completed_plans` は 6/7 で正しい）。`state.add-decision` がもう一度 `completed_phases: 7`・`percent: 86` に書き戻した。`state.record-metric`・`state.record-session`・`roadmap.update-plan-progress`・`requirements.mark-complete` は変えなかった。
- 直した値: `completed_phases: 2`・`percent: 67`（= min(round(100*6/7)=86, round(100*2/3)=67)）。本文の `Progress:` 行も `67%`、`.planning/state.json` の `reason` も 67%。Phase 16 はオーケストレーターが閉じるまで完了ではない。
- `requirements.ready-ids` は GUIDE-02・TEST-08 を 16-04 も宣言しているため未準備、GUIDE-05 だけ準備済みと返した。`requirements.mark-complete` は GUIDE-05 だけ実行した（REQUIREMENTS.md のチェックボックスと追跡表）。GUIDE-02・TEST-08 は 16-04 が閉じる。

## Self-Check: PASSED

- `fcitx5-sekka/src/sekka.h`・`fcitx5-sekka/src/sekka.cpp`・`e2e/test_realtime_guide.py`・`fcitx5-sekka/README.md`・`fcitx5-sekka/README.en.md` が存在する。
- コミット `3b26a42`・`21ae887`・`ac3c9cb` が `git log` にある。
- plan の verify（Task 1 の2本、Task 2、Task 3 の3本。3層ゲート、本体の不変・削除行 0・slow は2本・変更ファイルの範囲）が緑。

---
*Phase: 16-realtime-guide*
*Completed: 2026-10-11*
