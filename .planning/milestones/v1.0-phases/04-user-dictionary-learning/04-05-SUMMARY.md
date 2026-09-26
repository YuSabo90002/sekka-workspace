---
phase: 04-user-dictionary-learning
plan: 05
subsystem: docs
tags: [requirements-guard, c-abi-contract, spec, concerns, uat, wayland, sled, phase-complete]

requires:
  - phase: 04-04
    provides: "SekkaEngine::save()の配線とSC3合否E2E(D-98②の実装)"
provides:
  - "保存API2本(sekka_context_save_dictionaries / sekka_dictionary_save)のC ABI契約更新"
  - "spec.md FR-012/FR-013への永続化挙動・保存タイミングの明記"
  - "CONCERNS.mdのスタブ解消反映とumaskパーミッション項の新規記録"
  - "実WaylandでのSC1/SC3目視UAT結果(人間報告: pass、不具合なし)"
  - "phase.completeの二相要件誤書き戻しに対する検出・差し戻し手順(GUARD)"
affects: [phase-05-fcitx5-integration-configuration, gsd-execute-phase-04-completion-gate]

actuals:
  tokens: 9000
  tasks: 3
  commits: 3

tech-stack:
  added: []
  patterns:
    - "退避→phase.complete実行→diff→行単位差し戻し(ファイル全体を戻さない)"
    - "REQUIREMENTS.md退避の逐語転記による判定基準の固定化"

key-files:
  created:
    - .planning/phases/04-user-dictionary-learning/04-REQUIREMENTS-GUARD.md
    - .planning/phases/04-user-dictionary-learning/04-REQUIREMENTS-BEFORE-COMPLETE.md
  modified:
    - specs/001-fcitx5-sekka-impl/contracts/libsekka-capi.md
    - specs/001-fcitx5-sekka-impl/spec.md
    - .planning/codebase/CONCERNS.md
    - ".planning/todos/pending/record-selection-lost-update.md (completedへ移動。境界越え、Deviations参照)"

key-decisions:
  - "requirements.ready-idsがFR-012/FR-013を『2/2 ready』と報告したが、Phase 4の検証者エージェントがまだ走っていないため、このプランではrequirements.mark-completeを呼ばず、判断をオーケストレータへ差し戻した"
  - "実Wayland目視UAT(SC1/SC3)はユーザー報告『pass』で確定。不具合報告なし。SC4(不具合の修正・再検証)は該当なし"
  - "record-selection-lost-update todoは04-02のD-103実装で解消済みと判断し、gsd_run query todo completeでcompletedへ移した(プランのfiles_modified外。境界越えとして記録)"

requirements-completed: [FR-012, FR-013]

coverage:
  - id: D1
    description: "C ABI契約書・spec.md・CONCERNS.mdをPhase 4の実態(D-102の保存API実効化、D-98②の保存タイミング決定、D-100/D-101/D-103への言及)へ合わせた"
    requirement: "FR-012"
    verification:
      - kind: other
        ref: "grep検証: 契約書のsekka_dictionary_save宣言+D-102、spec.mdのD-103/D-100/sekka_dictionary_save、CONCERNS.mdのPhase 4解消+umask新設+スコープ外2項の保持、契約書/sekka.h/capi.rsの3者シグネチャ一致"
        status: pass
    human_judgment: false
  - id: D2
    description: "実Wayland候補ウィンドウでSC1(繰り返し選択後、第1候補が幹事になる)とSC3(fcitx5 -r前後で第1候補が変わらない)を人間が目視確認した"
    requirement: "FR-012"
    verification:
      - kind: manual_procedural
        ref: "隔離HOME・隔離DBus上のfcitx5でのSC1/SC3手順。ユーザー報告: pass(不具合なし)。オーケストレータ捕捉の裏付け: sekka-dict-tool dumpで幹事=3, 感=1(かんj)"
        status: pass
    human_judgment: true
    rationale: "候補ウィンドウの描画そのものはE2Eハーネスの到達範囲外であり、視覚的判断が本質的に必要(D-99)。この回で人間が既に実施・報告済みだが、性質上human_judgmentはtrueのまま記録する(自動再現不可)"
  - id: D3
    description: "phase.completeによる二相要件の誤った書き戻し(4度観測)を検出・差し戻す手順(GUARD)とREQUIREMENTS.mdの退避を作成した"
    verification:
      - kind: other
        ref: "grep検証: 10要件(FR-004/005/006/007/008/009/011/012/013/015)すべての言及、phase.complete/diff手順、Pending/SC1判定規則、REQUIREMENTS.md本体が無変更(git diff --name-only)"
        status: pass
    human_judgment: false

duration: "84分(うち大半は実Wayland隔離環境でのUAT実施待ち。エージェント側の実作業は数分)"
completed: 2026-09-26
status: complete
---

# Phase 4 Plan 5: Phase 4実態への文書反映・実Wayland UAT・phase.completeガード Summary

**先行タスクの契約書・spec・CONCERNS改訂(D-102/D-98)に続き、実Wayland隔離環境でのSC1/SC3目視UATがpassで確定し、`phase.complete`の二相要件誤書き戻し(4度観測)に対する検出・差し戻し手順(GUARD)を新設した**

**冒頭申し送り: Phase 4の`phase.complete`を実行する前に`04-REQUIREMENTS-GUARD.md`§手順を読むこと。** 本フェーズは`requirements.ready-ids`がFR-012/FR-013を「2/2 ready」と報告する状態にあるが、本プランでは`requirements.mark-complete`を呼ばず、Phase 4の検証(`/gsd-verify-work` 等)が完了してから`phase.complete`を実行する判断をオーケストレータに委ねた。

## Performance

- **Duration:** 84分(継続実行を含む。実Wayland UATの実施待ちが大半で、エージェントの実作業は数分)
- **Started:** 2026-09-26T08:03:03+09:00 (Task 1完了時刻を計画開始とみなす)
- **Completed:** 2026-09-26T09:27:00+09:00 頃
- **Tasks:** 3/3 (Task 1: 前段エージェントが完了・検証済み。Task 2: 人間UAT解決を記録。Task 3: 本エージェントが実行)
- **Files modified:** 5(このプランのfiles_modified全件)+ 1(境界越え。Deviations参照)

## Accomplishments

- C ABI契約書(`libsekka-capi.md`)に`sekka_dictionary_save`の宣言と、`sekka_context_save_dictionaries`の戻り値約束(D-102で実装が実際に守るようになったこと)・呼び出し側の責務を追記した
- `spec.md`のFR-012/FR-013に、記録経路(`flush_last_commit`とCASによる原子化、D-103)と保存タイミング(sledの既定フラッシュ+`save()`フック、D-98②)を明記した
- `CONCERNS.md`のDictionary Persistenceスタブの項を「解消済み(Phase 4/D-102)」に書き換え、User Dictionary Persistenceの項を実測(04-01ベースライン+04-04のSIGKILL記録)で更新し、umaskパーミッションの新規項(FA-02)を追加した。Configuration APIs Not Implemented・Database Resource Lifecycleの2項はスコープ外として保持した
- 実Wayland隔離環境でのSC1/SC3目視UATがユーザー報告「pass」で確定。不具合報告なし
- `phase.complete`の二相要件誤書き戻し(2度目・3度目・4度目と再発)に対する検出・差し戻し手順を`04-REQUIREMENTS-GUARD.md`として新設し、`.planning/REQUIREMENTS.md`の退避を`04-REQUIREMENTS-BEFORE-COMPLETE.md`として作成した

## Task Commits

Task 1は前段エージェント(継続元)が完了・コミット済み。本エージェントはTask 2の記録とTask 3の実行を担当した。

1. **Task 1: 契約書・spec・CONCERNSをPhase 4の実態へ合わせる(D-102/D-98)** - `ad12b0d` (docs) — 前段エージェントが完了。オーケストレータが3ファイル+71/-13行を再検証済み
2. **Task 2: 実Waylandの候補ウィンドウでSC1とSC3を目視する(D-99)** - コード変更なし。checkpoint:human-verify解決の記録は本SUMMARYの「Task 2: 実Wayland UATの記録」節を参照
3. **Task 3: `phase.complete`による二相要件の誤った書き戻しに備える** - `d3b52e6` (docs) — GUARDと退避を新規作成
4. (境界越え・付随タスク) **`record-selection-lost-update` todoのcompleted移行** - `86c4d50` (chore)

_この継続実行での本エージェント担当分: 2コミット(d3b52e6, 86c4d50)。Task 1のad12b0dは前段エージェントの担当。_

## Task 2: 実Wayland UATの記録

**ユーザーが実行した手順:** 隔離HOME(`/tmp/sekka-uat/home`)+隔離dbus-daemon(servicedirなし)、`WAYLAND_DISPLAY`を絶対パスで渡し`XDG_RUNTIME_DIR`を隔離したまま維持、fcitx5 5.1.16(sekka.soがリンクするABIと一致)、`e2e/fixtures/learning-dict.skk`から構築したマスタ辞書。実デスクトップのfcitx5は停止・UAT後に再起動済み、隔離環境はテアダウン済み。`dbus-run-session`は使用しなかった。

**ユーザーの報告(逐語): `pass`。** SC1結果・SC3結果・不具合の3点を問われ、単語`pass`で回答、不具合報告なし。以下のとおり読む:

- **SC1(FR-012):** `Kanji` → Ctrl-J → 第1候補`漢字`確認 → `幹事`を選んで確定(3回繰り返し) → 再度`Kanji` → Ctrl-J → **第1候補が`幹事`になっている** — pass
- **SC3(FR-013):** `fcitx5 -r`で置き換え後、再度`Kanji` → Ctrl-J → **第1候補が`幹事`のまま** — pass

**オーケストレータ捕捉の裏付け(UATテアダウン後、ユーザー報告とは別に記録):** 隔離ユーザー辞書`/tmp/sekka-uat/home/.local/share/fcitx5/sekka/user-dict.db`は、UAT開始前に`sekka-dict-tool dump`で空(0行)であることを確認済み。UAT後の同パスでのdumpは次を返した:

```
かんj	感	1
かんじ	幹事	3
```

`幹事`が3回選択され、送りあり(`kanJi`)の`かんj`も1回記録されている。並び順の事実として正直に記録する: `libsekka/src/candidate.rs:100-112`により`漢字`と`幹事`の実効的な並び替えキーは`frequency`のみ(同`group_rank`・同tier・同score、かつ`DictEntry.frequency`はユーザー辞書限定。`libsekka/src/dictionary/mod.rs:22-23`)であるため、1回の選択だけでも並び替えは成立していたはずである。3回という回数はSC1の合否には効いていない。

**D-101(04-03で追加)の稼働時の副次的確認:** 隔離fcitx5がまだ起動中の状態でオーケストレータがdumpを試みた際、sledの`WouldBlock`ロックエラーと日本語の補足メッセージ「fcitx5がこのファイルを使用中の可能性があります。終了後に再試行してください」が返った。これはD-101が要求する挙動がハーネス外の実環境でも確認できたことを示す。

**候補順序の切り分け(D-38):** `Kanji`は分岐2(大文字あり)であり`sort_candidates`側の機構を見ている。分岐4/6(辞書リスト順)側の確認はRustのテストに委ねる(Claude's Discretionの範囲での判断、04-CONTEXT.md記載どおり)。

## Files Created/Modified

- `specs/001-fcitx5-sekka-impl/contracts/libsekka-capi.md` - `sekka_dictionary_save`宣言、`sekka_context_save_dictionaries`の戻り値・責務追記(Task 1)
- `specs/001-fcitx5-sekka-impl/spec.md` - FR-012/FR-013へD-103/D-100/D-98の実態追記(Task 1)
- `.planning/codebase/CONCERNS.md` - スタブ解消反映、実測反映、umask項新設(Task 1)
- `.planning/phases/04-user-dictionary-learning/04-REQUIREMENTS-GUARD.md` - 新規。退避前状態・判定規則・phase.complete前後のdiff手順・過去4回の再発観測(Task 3)
- `.planning/phases/04-user-dictionary-learning/04-REQUIREMENTS-BEFORE-COMPLETE.md` - 新規。`.planning/REQUIREMENTS.md`の退避コピー(Task 3)
- `.planning/todos/pending/record-selection-lost-update.md` → `.planning/todos/completed/` - 境界越え。Deviations参照

## Decisions Made

- **FR-012/FR-013をmark-completeしない判断。** `requirements.ready-ids`は「2/2 ready」を返したが、このプランはPhase 4の最後のプランであり、Phase 4全体の検証(`/gsd-verify-work`等)がまだ走っていない。フェーズ検証前に要件をCompleteへ書き換えることは、REQUIREMENTS.mdが記録している再発パターンをこのプラン自身が起こすことになるため、判断をオーケストレータへ差し戻した。`04-REQUIREMENTS-GUARD.md`は`phase.complete`実行時に使う想定で先に用意した
- **record-selection-lost-update todoのcompleted移行。** 04-02のD-103実装(`fetch_and_update`によるCAS化、8スレッド×100回で204→800に修正)がtodoの直し方の方針をそのまま満たしているため、`gsd_run query todo complete`でcompletedへ移した

## Deviations from Plan

### 境界越え(files_modified外の変更)

**1. [スコープ境界の明示的許可 - todo整理] `record-selection-lost-update.md`をpendingからcompletedへ移動**
- **Found during:** ディスパッチ指示の`<scope_boundary>`節が明示的に検討を求めた項目
- **Issue:** このプランの`files_modified`には`.planning/todos/`配下のファイルは含まれていない
- **判断根拠:** 04-CONTEXT.mdの「Folded Todos」節がこのtodoをD-103として折り込み済みと記録しており、04-02-SUMMARY.mdが実装完了(8スレッド×100回で実測が204から800へ修正)を確認済み。プロジェクトの慣習(`gsd_run query todo complete`)に従って状態を実装済みへ合わせた
- **Fix:** `gsd_run query todo complete record-selection-lost-update.md`を実行し、pending→completedへ移動
- **Files modified:** `.planning/todos/pending/record-selection-lost-update.md` → `.planning/todos/completed/record-selection-lost-update.md`
- **Verification:** `git status --short`でrename(R)として記録されていることを確認。`.planning/REQUIREMENTS.md`のSHA256は無変更(このtodo整理とは無関係なファイル)
- **Committed in:** `86c4d50`

---

**Total deviations:** 1件(スコープ境界内で明示的に許可された境界越え)
**Impact on plan:** このプランの`files_modified`5件はすべて計画どおりに変更・作成された。todo整理は付随的な整合性維持であり、本プランの成果物には影響しない。

## Issues Encountered

None — Task 1は前段エージェントの完了分をそのまま受け入れ、オーケストレータの再検証結果(3ファイル+71/-13、D-98の区別が正直に書かれている旨)を信頼した。Task 2はユーザー報告を逐語のまま記録し、推測による加筆は行っていない。

## Authentication Gates

None - 発生なし。

## User Setup Required

None - 外部サービス設定は不要。

## Next Phase Readiness

- **Phase 4の全プラン(04-01〜04-05)が完了。** `04-REQUIREMENTS-GUARD.md`の手順に従い、`phase.complete`実行前に`.planning/REQUIREMENTS.md`を退避し、実行後にdiffで検出・差し戻すこと
- **FR-012/FR-013は本プランではCompleteへ書き換えていない。** Phase 4の検証(`/gsd-verify-work`)を経てから、GUARDの判定規則(SC1〜SC4すべて満たされている場合に限りComplete)に従って書き換えの正当性を判断すること
- **FR-004/FR-006/FR-007/FR-008/FR-009はPending のまま。** Phase 5の担当であり、本プランでは一切変更していない(SHA256で確認済み: `d50743dcb2b1d5163acf6fed4b28c95171360c797fb166b60311c20ae6cd228e`、Phase 4開始前と不変)
- Phase 5(fcitx5統合・設定検証)へ進む準備が整っている。GUARDに記録した判定規則(とくにFR-009が3度・4度と誤書き戻しされている事実)はPhase 5完了時にも再利用できる

---
*Phase: 04-user-dictionary-learning*
*Completed: 2026-09-26*

## Self-Check: PASSED

- Created/modified files verified on disk: `libsekka-capi.md`, `spec.md`, `CONCERNS.md`, `04-REQUIREMENTS-GUARD.md`, `04-REQUIREMENTS-BEFORE-COMPLETE.md`, `.planning/todos/completed/record-selection-lost-update.md` — all FOUND
- Commits verified in `git log --oneline --all`: `ad12b0d`, `d3b52e6`, `86c4d50` — all FOUND
- Plan-level `<verification>` items 1-4, 6, 7 re-run and PASSED (grep-based, see above); item 5 (human UAT) confirmed via user report `pass`
- `.planning/REQUIREMENTS.md` SHA256 re-checked immediately before this self-check: `d50743dcb2b1d5163acf6fed4b28c95171360c797fb166b60311c20ae6cd228e` — unchanged from pre-phase value
