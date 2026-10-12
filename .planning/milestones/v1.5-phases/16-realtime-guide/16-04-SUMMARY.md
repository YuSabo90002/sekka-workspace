---
phase: 16-realtime-guide
plan: 04
subsystem: uat / verification-handoff
tags: [uat, visual, classicui, auxUp, hyprland, isolated-fcitx5, handoff]

requires:
  - phase: 16-realtime-guide
    provides: "16-01〜16-03 の成果物（auxUp のガイド、Ctrl-G・リセットでの停止、30秒のタイマー、GUIDE-05 の計測、README）と3層ゲートの全緑"
  - phase: 09-backspace
    provides: "隔離 fcitx5 を実 Hyprland にだけ繋ぐ UAT の手順（uat/ の setup.sh・start.sh・app.sh・stop.sh）"
provides:
  - "リアルタイムガイドの実デスクトップでの見え方の目視 UAT の記録（16-UAT.md。M1〜M8 全て ok、判定 PASS、status: complete）"
  - "VERIFICATION への申し送り（covered_files の範囲、code-review --fix の後、Phase 15 のテストの確認、研究 A2、README と Phase 13、GUIDE-05 の転記、phase.complete の前後の diff）"
affects: [16-VERIFICATION]

actuals:
  tokens: 2800
  tasks: 3
  commits: 2

tech-stack:
  added: []
  patterns:
    - "UAT の記録は先頭に status: を持つ frontmatter で書き、判定行（PASS／FAIL／SKIPPED）と status（complete／diagnosed／partial）を対応させる"
    - "ユーザーの返答に無い観察は書き足さず「特記事項なし（ユーザー申告）」と書く"

key-files:
  created:
    - .planning/phases/16-realtime-guide/16-UAT.md
  modified: []

key-decisions:
  - "目視 UAT の判定は PASS（M1〜M8 全て ok）。M2 の auxUp だけのポップアップが実際に描かれることを含めて研究 A7 は解消し、Out of Scope の「候補窓や preedit に出す」へ戻す判断は不要"
  - "研究 A2（Ctrl+Alt+G・Ctrl+Super+G は窓を閉じない）は UAT の確認表に含まれず未確認のまま。VERIFICATION でユーザーに確かめる"

requirements-completed: [TEST-08, GUIDE-01, GUIDE-02, GUIDE-03, GUIDE-04]

coverage:
  - id: D1
    description: "隔離 fcitx5 の実 classicui で、候補も panel の preedit も無い auxUp だけのポップアップが出て、打つたびに [...] が変わる（GUIDE-01、研究 A7）"
    requirement: "GUIDE-01"
    verification:
      - kind: other
        ref: ".planning/phases/16-realtime-guide/16-UAT.md#M2（ユーザーの目視、ok）"
        status: pass
    human_judgment: true
    rationale: "実デスクトップの描画は目視でしか判定できない。ユーザーが M2 を ok と返した"
  - id: D2
    description: "起動直後・変換中・選び直し中・Ctrl-G 後・フォーカス移動後にガイドが出ない（GUIDE-02・GUIDE-03・GUIDE-04）"
    requirement: "GUIDE-04"
    verification:
      - kind: other
        ref: ".planning/phases/16-realtime-guide/16-UAT.md#M1・M3・M5・M6（ユーザーの目視、ok）"
        status: pass
    human_judgment: true
    rationale: "E2E が信号の中身を固定済み。実機での見え方はユーザーの目視"
  - id: D3
    description: "最後の Ctrl-J から30秒の時点で打鍵なしにガイドが消え、その後も出ない（GUIDE-02、D-229）"
    requirement: "GUIDE-02"
    verification:
      - kind: other
        ref: ".planning/phases/16-realtime-guide/16-UAT.md#M4（ユーザーの目視、ok）"
        status: pass
    human_judgment: true
    rationale: "30秒の消去そのものは16-03の E2E が固定。実機での消え方（ちらつきなど）はユーザーの目視"
  - id: D4
    description: "単語登録中に30秒が切れても登録の表示が崩れない（D-229・D-170）"
    requirement: "GUIDE-04"
    verification:
      - kind: other
        ref: ".planning/phases/16-realtime-guide/16-UAT.md#M8（ユーザーの目視、ok）"
        status: pass
    human_judgment: true
    rationale: "実時間で待つ E2E を1本に限る D-233 により E2E では見ていない。この目視が唯一の根拠"
  - id: D5
    description: "/ の後ろだけについてガイドが出る（D-232・Phase 15）"
    requirement: "GUIDE-04"
    verification:
      - kind: other
        ref: ".planning/phases/16-realtime-guide/16-UAT.md#M7（ユーザーの目視、ok）"
        status: pass
    human_judgment: true
    rationale: "libsekka・E2E が固定済み。実機での見え方はユーザーの目視"
  - id: D6
    description: "UAT 後に隔離 fcitx5 が止まり実デスクトップの fcitx5 が動いている／隔離側のログに ERROR が無い"
    requirement: "TEST-08"
    verification:
      - kind: other
        ref: "/proc/*/exe の実体名の確認（隔離側なし、実 fcitx5 5.1.19 が PID 744286）、grep -c ERROR /tmp/sekka-uat-p16/log/fcitx5.txt = 0"
        status: pass
    human_judgment: false

duration: 継続セッション（ユーザーの目視 UAT の待ちを除いた作業は数分）
completed: 2026-10-12
status: complete
plan_head_before: 649eef3b065bd114126eee1c0e99bcc0d9f27f6d
commits: 2
---

# Phase 16 Plan 04: リアルタイムガイドの目視 UAT Summary

**隔離 fcitx5 を実 Hyprland に繋いだ gedit で、リアルタイムガイドの確認表 M1〜M8 を ユーザーが打鍵して全て ok と返した（判定 PASS）。auxUp だけのポップアップが実際に描かれること、30秒の時点の消え方、単語登録中の表示まで含む。ソースは 16-03 から無変更。**

## UAT の判定

**16 リアルタイムガイド UAT 判定: PASS**（`.planning/phases/16-realtime-guide/16-UAT.md`、`status: complete`）

- M1〜M8 の結果はすべて `ok`。`ng` も `skip` も無い。ユーザーの返答（原文）: 「M1〜M8 全部 ok、stop.sh で実 fcitx5 戻した」。個別の観察は申告されなかったので、確認表のメモ列は「特記事項なし（ユーザー申告）」。
- M2 が ok なので、研究 A7 / Open Questions 1（候補も panel の preedit も無い auxUp だけのポップアップが classicui で描かれるか）は実機で解消した。「候補窓や preedit に出す」へ戻す設計の見直しは不要。
- M8（単語登録中に30秒が切れても登録パネルが崩れない）は E2E で見ていない（D-233）ので、ユーザーの目視が唯一の根拠。ok だった。
- ng は無いので `/gsd-plan-phase 16 --gaps` は不要。
- 実施は 2026-10-12、隔離ディレクトリ `SEKKA_UAT_DIR=/tmp/sekka-uat-p16`（learning-dict のマスター辞書、TriggerKey は Control+j）。隔離側の `session-header.txt` は HEAD `b0e1676`、`fcitx5 --version` 5.1.16、`sekka.so` の更新時刻 2026-10-12 00:42:53。gedit は 50.0。

## Performance

- **Duration:** 継続セッション（Task 1 はコミット `b0e1676`、Task 2 はユーザーの目視、Task 3 を本セッションで実行）。ユーザーの待ちを除いた作業は数分。
- **Tasks:** 3（Task 1 auto、Task 2 checkpoint:human-verify、Task 3 auto）
- **Files modified:** 1（新規 `16-UAT.md` のみ。`libsekka/`・`e2e/`・`fcitx5-sekka/` は無変更）

## Accomplishments

- Task 1: 3層ゲート（fmt・clippy・cargo test・ctest 85件・pytest 229 passed）を通して `sekka.so` を作り直し、`setup.sh --reset` で隔離ディレクトリを用意し、先頭に `status: testing` を持つ手順書と確認表 M1〜M8 を作った（`b0e1676`）。
- Task 2: ユーザーが隔離 fcitx5 の gedit で M1〜M8 を打鍵し、全て ok と返し、`stop.sh` で実 fcitx5 を戻した。
- Task 3: 結果を確認表に写し、判定行を PASS、`status:` を `complete`、`updated:` を現在時刻にし、環境を記録した（`99dff70`）。
- 記録者が確かめたこと: 隔離側の fcitx5 は動いておらず（`/tmp/sekka-uat-p16/fcitx5.pid` の PID 742068 は存在しない）、動いている fcitx5 は実デスクトップのもの1つだけ（PID 744286、`HOME=/home/yuta`）。隔離側のログ `fcitx5.txt` の `grep -c ERROR` は 0。

## VERIFICATION への申し送り

(i) **covered_files**: `libsekka/src/context.rs`・`libsekka/src/capi.rs`・`fcitx5-sekka/src/sekka.cpp`・`fcitx5-sekka/src/sekka.h`・`libsekka/tests/realtime_guide.rs`・`fcitx5-sekka/test/guide_test.cpp`・`fcitx5-sekka/test/CMakeLists.txt`・`e2e/test_realtime_guide.py`・`fcitx5-sekka/README.md`・`fcitx5-sekka/README.en.md`・`.planning/phases/16-realtime-guide/16-UAT.md`・16-01〜16-04 の PLAN／SUMMARY（ROADMAP の v1.5 境界: 共有の4ファイルは最後に触る Phase 16 が入れる）。`romaji.rs`・`kana_romaji.rs`・`conversion.rs`・`e2e/conftest.py`・`e2e/dbus_helpers.py`・`e2e/test_full_dict_latency.py`（無変更）・REQUIREMENTS.md・ROADMAP.md・PROJECT.md・STATE.md・`16-VALIDATION.md` は入れない。

(ii) **順序**: VERIFICATION は `code-review --fix` の後に回す（検証の後に `code-review --fix` が covered_files を変えると stale になる）。

(iii) **Phase 15 の退行確認**: VERIFICATION の本文で、Phase 15 の `libsekka/tests/slash_separator.rs` と `e2e/test_slash_separator.py` が緑のままであること（`/` 区切りの退行が無いこと）を確かめる。16-03 の3層ゲートの結果が引用できる: `cargo test` の `slash_separator` 18 passed、`pytest` 229 passed・1 xfailed（Phase 15 のトレーサー E2E を含む）。16-04 の Task 1 でも `ctest` 85件・`pytest` 229 passed を再確認済み。

(iv) **ユーザー確認事項（研究 A2、16-02 から）**: Ctrl+Alt+G・Ctrl+Super+G が窓を閉じないことは、**ユーザー未確認のまま**。16-02 は Ctrl-G の判定を「Ctrl あり・Alt と Super なし」（既存の取消と同じ条件）にした。この UAT の確認表には含めておらず、ユーザーの返答にもない。VERIFICATION でユーザーに確かめる（テストでは固定していない。決めた後に足す）。あわせて 16-03 から A3（期限の直前の競合の再現テストなし）と A5（sd-event 以外のバックエンドは未確認）。

(v) **README と v1.4 の Phase 13**: 16-03 が `fcitx5-sekka/README.md`・`README.en.md` に `/` 区切りとガイドの段落を足したので、v1.4 の Phase 13（アーカイブ済み）の VERIFICATION の covered_files の README の指紋は動いて stale になる。v1.4 は閉じていて v1.5 の closeout の対象ではないため範囲外として受け入れる（flagged assumption）。

(vi) **GUIDE-05 の記録の転記**（16-03 が `pytest -v -rA` で捕捉した値。予算 100ms に対して 2% 以下）を VERIFICATION に転記する:

```
[GUIDE-05] フル辞書 Nihongo 1打鍵の往復: ガイド無し 中央値=0.139ms 最大値=0.228ms / ガイド有り 中央値=0.741ms 最大値=2.221ms n=70+70
[GUIDE-05] フル辞書 Kanji 1打鍵の往復: ガイド無し 中央値=0.140ms 最大値=0.147ms / ガイド有り 中央値=1.767ms 最大値=2.932ms n=50+50
[GUIDE-05] フル辞書 kyouhaiitenkidesune 1打鍵の往復: ガイド無し 中央値=0.143ms 最大値=0.153ms / ガイド有り 中央値=0.500ms 最大値=1.463ms n=190+190
[SC5] フル辞書 Nihongo Ctrl-J遅延: 中央値=0.564ms 最大値=0.789ms 最小値=0.382ms samples=20
[SC5] フル辞書 Kanji Ctrl-J遅延: 中央値=1.742ms 最大値=2.174ms 最小値=1.559ms samples=20
```

要点: ガイド有りの1打鍵の往復は `Nihongo` が中央値 0.741ms・最大 2.221ms、`Kanji` が中央値 1.767ms・最大 2.932ms（予算 100ms）。

(vii) **`phase.complete 16` の前後の REQUIREMENTS.md の diff**: Complete になるのが GUIDE-01〜05・TEST-08 だけであることを判定する（誤書き戻しの既知の不具合。計4回、5度目は正常だった。無条件に差し戻さない）。本セッションの時点で、GUIDE-05 は 16-03 が、GUIDE-01・02・03・04・TEST-08 は本プランの `requirements.mark-complete` が Complete にした（下の『STATE 閉じ作業』）。`phase.complete` を呼ぶ前に REQUIREMENTS.md を退避すること。STATE の `completed_phases` はフェーズ完了前は **2 のまま**であることを確かめた（下の『STATE 閉じ作業』）。`phase.complete` を呼ぶ前後でも同じ確認が要る（過去の実行で `phase.complete` は 7、`state.begin-phase` は 0→5／1→6 を書いた）。

## Task Commits

1. **Task 1: 3層ゲートを通して最新のアドオンを入れ、隔離ディレクトリを用意し、`status: testing` の `16-UAT.md`（手順書と確認表 M1〜M8）を作る** - `b0e1676` (docs)
2. **Task 2: gedit で M1〜M8 を打鍵（ユーザー、checkpoint:human-verify）** - コミットなし（全て ok、`stop.sh` で実 fcitx5 を戻した）
3. **Task 3: 結果・判定 PASS・`status: complete`・環境を記録** - `99dff70` (docs)

**Plan metadata:** 本 SUMMARY のコミット（docs: complete plan）

## Files Created/Modified

- `.planning/phases/16-realtime-guide/16-UAT.md` - 新規。目的・安全規則・手順・確認表 M1〜M8（全て ok）・観察メモ・判定 PASS・環境の記録。`status: complete`。

## Decisions Made

- 判定は PASS。ユーザーの返答に無い観察は書き足さず、メモ列は「特記事項なし（ユーザー申告）」にした。
- 研究 A2 は UAT の対象外（確認表に無い）として、未確認のまま VERIFICATION に申し送る。

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None。ユーザーの返答は「M1〜M8 全部 ok」のみで、ng・skip・確認表の訂正は無かった。

## Known Stubs

なし。

## Threat Flags

なし（`libsekka/`・`e2e/`・`fcitx5-sekka/` は 16-03 の成果物 `57e3276` から無変更。新しい信頼境界・依存・設定は無い）。

## Authentication Gates

なし。

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Phase 16 の4プランが揃った。次は `code-review --fix`、その後に VERIFICATION（上の (i)〜(vii)）。ブロッカーなし。

## STATE 閉じ作業

- コードの作業（Task 1〜3）の間は `completed_phases: 2`・`percent: 67` のままだった（確認済み）。
- ツールが書いた値: `state.advance-plan`（最後のプランなので `advanced: false`、`status: ready_for_verification`）が `completed_phases: 7`・`completed_plans: 7`・`percent: 100`、`state.update-progress` も 100 を返した。続く `state.add-decision` がもう一度 `completed_phases: 7`・`percent: 100` に書き戻した。`state.record-metric`・`state.record-session`・`roadmap.update-plan-progress`（ROADMAP は 4/4、フェーズの状態は `In Progress` のまま）は `completed_phases` を変えなかった。
- 直した値: `completed_phases: 2`、`percent: 67`（= min(plan 7/7 の 100, phase 2/3 の 67)）、`completed_plans: 7` はそのまま（7/7 は事実）。本文の `Progress:` 行も `67%`、`.planning/state.json` の `reason` も 67%。Phase 16 はオーケストレーターが `phase.complete` で閉じるまで完了ではない。`phase.complete` は実行していない。
- `requirements.ready-ids` は TEST-08・GUIDE-01〜04 の5件とも準備済みと返し（16-01〜16-03 の SUMMARY が揃ったため）、`requirements.mark-complete` で5件を Complete にした（REQUIREMENTS.md のチェックボックスと追跡表。GUIDE-05 は 16-03 が済み）。これでフェーズの要件 GUIDE-01〜05・TEST-08 の6件がすべて Complete。ほかの要件は変わっていない（diff は GUIDE-01〜04・TEST-08 の10行だけ）。

## Self-Check: PASSED

- `.planning/phases/16-realtime-guide/16-UAT.md`・`16-04-SUMMARY.md` が存在する。
- コミット `b0e1676`・`99dff70` が `git log` にある（`git rev-list --count 649eef3..HEAD` = 2）。
- Task 3 の verify（判定 PASS ↔ `status: complete`、M1〜M8 の結果の列が全て ok、`(未実施)` が残っていない、取得日時、PASS のとき ng／skip の行が無い、16-03 の SUMMARY のコミット以降 `libsekka/`・`e2e/`・`fcitx5-sekka/` が無変更）が緑（`VERIFY_OK`）。`git diff --quiet 57e3276 -- libsekka e2e fcitx5-sekka` も緑。
- executor は `start.sh`・`app.sh`・`stop.sh`・`systemctl` を実行していない。

---
*Phase: 16-realtime-guide*
*Completed: 2026-10-12*
