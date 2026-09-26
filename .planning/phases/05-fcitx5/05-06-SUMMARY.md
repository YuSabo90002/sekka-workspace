---
phase: 05-fcitx5
plan: 06
subsystem: fcitx5-integration
tags: [spec-alignment, roadmap, requirements-traceability, c-abi-contract, docs, wayland-uat, notifications-uat]

# Dependency graph
requires:
  - phase: 05-01
    provides: "sekka_context_trigger() / getConfig() / setConfig() / TriggerKey単一設定項目（あいまい検索閾値を除去済み）"
  - phase: 05-02
    provides: "配布メタデータ4点と登録状態の実測（D-107）"
  - phase: 05-03
    provides: "候補ラベルの空文字列化（D-115）とクリック確定（D-116）"
  - phase: 05-04
    provides: "OnDemand起動時間差の実測（D-118/D-119）"
  - phase: 05-05
    provides: "notificationsアドオン経由の辞書エラー通知（D-105）と偽デーモンでのNotify実測"
provides:
  - "仕様(spec.md FR-007/FR-009)・C ABI契約書・ROADMAP §Phase 5・REQUIREMENTS.md「Note on FR-009」・CONCERNS.mdの5層が実装の実態と一致した状態（D-113/D-114）"
  - "FR-009がROADMAP §Phase 5のRequirements行と成功基準6に載り、持ち主のいないPendingではなくなった"
  - "merge_candidateのlearn_pair先勝ちの理由をdocコメントとdata-model.mdに明記し、Phase 4から残っていたfolded todoを解決済みにした"
  - "実WaylandでのSekka候補ウィンドウ（テーマ追従・空ラベル・ハイライト・クリック確定）と実デスクトップ通知デーモンでの辞書エラー通知描画の目視UAT 1回（D-117/D-105）。新規不具合ゼロ件"
affects: [phase-05-completion, phase.complete-requirements-guard]

# Actuals (#2632)
actuals:
  tokens: 5532
  tasks: 3
  commits: 2

# Commit ledger (#3968)
commits: 2
plan_head_before: b34687768b484a374451257cb7c5ab9e35b5dac3

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "ドキュメント改訂（spec.md MUST文面）は、達成できなかった要件を緩めるのではなく、着地した決定（本家のdefconst/defvar、D-110のC ABI形状）を根拠として文面に残す形で行う"
    - "実デスクトップの通知デーモンが1つしか存在しない環境（AGS/astalのnotifd、独立デーモン未インストール）でのUATは、偽デーモンが実測した引数とバイト同一の引数を実セッションバスへ再生し、描画だけを実デーモンで確認する『再生方式』を取る。これはfcitx5自身がその場で発火したのと同一の証明ではないため、SUMMARYでは再生である旨を明記する"

key-files:
  created:
    - .planning/todos/completed/merge-candidate-learn-pair-asymmetry.md
  modified:
    - specs/001-fcitx5-sekka-impl/spec.md
    - specs/001-fcitx5-sekka-impl/contracts/libsekka-capi.md
    - specs/001-fcitx5-sekka-impl/data-model.md
    - .planning/ROADMAP.md
    - .planning/REQUIREMENTS.md
    - .planning/codebase/CONCERNS.md
    - libsekka/src/context.rs

key-decisions:
  - "spec.md FR-007は削除された2本のセッター名を一切残さず、TriggerKey単一設定項目とsekka_context_trigger()/checkKeyList、あいまい検索閾値を設定項目にしない根拠（本家の`defconst`）を明記する形に改訂した（D-108/D-109/D-110/D-111/D-112）"
  - "C ABI契約書の`## 設定`改訂はD-113が列挙した3点への planner による追加である。契約書は公開APIの約束であり、削除済み関数を残すと外部バインディングがそれに依存するため、D-110が言う同期対象に契約書も含まれると判断した"
  - "REQUIREMENTS.md「Note on FR-009」は禁止の文1つだけを削除し、二相要件だった履歴として書き換えた。再発記録4本（phase.completeの誤書き戻し2度目〜4度目の観測とstale検証の再生成）は一切消していない。現象自体は禁止解除後も続いているため、解決済みに見せない"
  - "Task 3（実Wayland目視UAT）は手順3・4は計画どおり実施されpassしたが、手順5（辞書エラー通知の描画）だけは『再生方式』で実施した。隔離バスに通知デーモンの持ち主が居らず、実バスに向けると2026-09-19の事故経路（servicedirによる実home-managerのfcitx5起動）を再現するため。実デスクトップの通知デーモン（AGS/astal notifd）へ、05-05が偽デーモンで実測したのと同一バイトのNotify引数を送り、描画だけを確認した。fcitx5自身がその場で発火したのではないことをSUMMARYに明記する"
  - "手順6（ページング）は未観測のまま記録した。ミニ辞書の候補が7件でページ境界（10件）に届かないため観測不能であり、確認済みと書かない"

patterns-established:
  - "二相要件のNoteを書き換えるときは、禁止の文だけを狙い撃ちで削除し、再発記録・結論・防御策の記述は温存する（D-114のパターン）"

requirements-completed: [FR-004, FR-006, FR-007, FR-008, FR-009]

coverage:
  - id: D1
    description: "spec.md / C ABI契約書 / ROADMAP §Phase 5 / REQUIREMENTS.md「Note on FR-009」/ CONCERNS.mdの5層を実装の実態に合わせた（D-113/D-114）。削除された2本のセッターがどのドキュメントにも残っていない"
    requirement: "FR-007"
    verification:
      - kind: other
        ref: "05-06-PLAN.md Task 1 <verify> 5ブロック（spec.md / 契約書 / ROADMAP / REQUIREMENTS.md / CONCERNS.mdのgrepアサーション）を本SUMMARY作成時に再実行、全PASS"
        status: pass
    human_judgment: false
  - id: D2
    description: "FR-009がROADMAP §Phase 5のRequirements行と成功基準6に載り、持ち主のいないPendingという構造が解消された。REQUIREMENTS.mdの禁止解除と再発記録の温存"
    requirement: "FR-009"
    verification:
      - kind: other
        ref: "05-06-PLAN.md Task 1 <verify> のROADMAP/REQUIREMENTSブロックを再実行、PASS"
        status: pass
    human_judgment: false
  - id: D3
    description: "merge_candidateのlearn_pair先勝ちの理由をdocコメントとdata-model.mdに明記し、Phase 4から残っていたfolded todoを閉じた。コードの挙動は無変更"
    requirement: null
    verification:
      - kind: unit
        ref: "cargo test（libsekka、319 passed）— 継続前の担当エージェントが実行、本SUMMARY作成時にgrepベースのverifyブロック4本を再実行してPASS"
        status: pass
      - kind: other
        ref: "cargo clippy -- -D warnings / cargo fmt --check（継続前の担当エージェントが実行、無警告・無差分）"
        status: pass
    human_judgment: false
  - id: D4
    description: "実Waylandで候補ウィンドウのテーマ追従・空ラベル・選択ハイライト・他入力メソッドとの操作感の一貫性、および2番目の候補のマウスクリック確定をユーザーが目視した（D-117/D-116）"
    requirement: "FR-006"
    verification: []
    human_judgment: true
    rationale: "候補ウィンドウの描画・テーマ追従・マウスクリックの当たり判定はheadless E2Eの到達範囲外であり、人間の目視でしか判定できない。DBus側（UpdateClientSideUI/SelectCandidate）の機械的な裏取りは補強証拠として使ったが、classicui自身のクリック位置→インデックス変換の正しさは人間の目視だけが担保している"
  - id: D5
    description: "辞書ロード失敗時の通知が実デスクトップの通知デーモンで実際に描画され、文面にパスと説明はあるがユーザーの入力履歴（読み・語・候補）が含まれないことをユーザーが目視した（D-105）"
    requirement: "FR-009"
    verification: []
    human_judgment: true
    rationale: "通知の描画は実デスクトップの通知デーモン（AGS/astal notifd）でのみ確認でき、自動化できない。かつ本件は『再生方式』（05-05が偽デーモンで実測したNotify引数をバイト同一で実セッションバスへ送る）で実施しており、fcitx5自身がその場で発火したことの証明ではない点を明記した上で人間判断とする"

duration: 31min（うちTask 1-2の自動実行は約2分。残りはTask 3のcheckpoint:human-verifyでの実Wayland目視待ち）
completed: 2026-09-26
status: complete
---

# Phase 05 Plan 06: 仕様・ロードマップ・要件表整合 + 実Wayland目視UAT Summary

**削除されたC ABIセッター2本を仕様・契約書・所見の全ドキュメントから除去し、FR-009をROADMAP Phase 5の成功基準に編入して持ち主のいないPending状態を解消。実Waylandでの候補ウィンドウ・クリック確定・辞書エラー通知の目視UATを1回実施し、新規不具合ゼロ件で完了した。**

## Performance

- **Duration:** 31 min（Task 1-2 の自動実行は約2分。残りは `checkpoint:human-verify`（gate="blocking"）でユーザーによる実Wayland目視の待機時間）
- **Started:** 2026-09-26T05:49:00Z 頃（Task 1 着手）
- **Completed:** 2026-09-26T06:20:30Z
- **Tasks:** 3/3（Task 1: auto, Task 2: auto, Task 3: checkpoint:human-verify — 解決済み）
- **Files modified:** 7（+1 todo移動）

## Accomplishments

- **D-113/D-114（5層整合）:** `spec.md` FR-007/FR-009、C ABI契約書 `## 設定`、`ROADMAP.md` §Phase 5、`REQUIREMENTS.md`「Note on FR-009」、`CONCERNS.md` の5つのドキュメントを実装の実態に合わせて改訂した。削除された `sekka_context_set_trigger_key` / `sekka_context_set_fuzzy_threshold` の2関数名はどのドキュメントにも残っていない。FR-009 は ROADMAP §Phase 5 の Requirements 行と成功基準6（新設）に載り、「Phase 5 の成功基準が満たされるまで Pending」なのに Phase 5 側に成功基準が無いという矛盾（D-113②）が解消された。
- **D-114（要件表の履歴化）:** `REQUIREMENTS.md`「Note on FR-009」から `requirements: [FR-009]` を禁止する文だけを削除し、二相要件だった履歴として書き換えた。`phase.complete` の誤書き戻しに関する再発記録4本（2度目〜4度目の観測とstale検証の再生成）と「当面の唯一有効な防御は検出と差し戻しである」という結論は一切消していない。
- **Folded Todo（`merge_candidate`）:** `libsekka/src/context.rs` の `merge_candidate` に、`frequency`/`score` は最大値、`learn_pair` は先勝ちであることと、その理由（`learn_pair` は来歴であり最初に当たった辞書引きの読みが記録対象として正しい）をdocコメントで明記。`data-model.md` の `Candidate.learn_pair` 行にも同じ規則を1行追記した。コードの挙動は1バイトも変えていない（`cargo test` 319件全通過、`clippy`/`fmt` 無警告）。`.planning/todos/pending/` が空になった。
- **D-117/D-105（実Wayland目視UAT）:** 隔離HOME・隔離DBus・実Waylandコンポジタ上でPhase 5実装一式を目視した。候補ウィンドウの4点（テーマ追従・空ラベル・選択ハイライト・他入力メソッドとの操作感）はすべてpass。2番目の候補のマウスクリックで `幹事`（1番目の `漢字` ではない）が確定し、05-03のctestが前提にしていた `InputPanel::candidateList()` の `std::shared_ptr` backstop 前提が実classicuiのクリックで初めて踏まれ、破れなかった。辞書エラー通知は実デスクトップの通知デーモンで描画を確認し、文面にパスと説明があり、ユーザーの入力履歴は一切含まれていなかった（ただし「再生方式」— 下記参照）。**新たに発見した不具合はゼロ件。**

## Task Commits

Task 1・2 のみ自体のコード/ドキュメント変更を伴う。Task 3 はコード変更を伴わず、目視結果はこのSUMMARYへ記録することが唯一の成果物（プランの `<files>` 指定どおり）。

1. **Task 1: 仕様・ロードマップ・要件表・所見・C ABI契約書の5層を実装の実態に合わせる（D-113/D-114）** - `270a37d` (docs)
2. **Task 2: `merge_candidate`の`learn_pair`先勝ちの理由を文書化してtodoを閉じる（Folded Todo）** - `e1c8348` (docs)
3. **Task 3: 実Waylandで候補ウィンドウと辞書エラー通知を1回目視する（D-117/D-105）** - コード変更なし。結果は本SUMMARYに記録（このSUMMARYのコミット自体がTask 3のクローズを兼ねる）

**Plan metadata:** 本コミット（このSUMMARY + STATE.md + ROADMAP.md + REQUIREMENTS.md）

## Files Created/Modified

- `specs/001-fcitx5-sekka-impl/spec.md` - FR-007/FR-009を実装の実態（TriggerKey単一設定・sekka_context_trigger・notifications連携）に改訂
- `specs/001-fcitx5-sekka-impl/contracts/libsekka-capi.md` - `## 設定` を削除済み2関数から `sekka_context_trigger()` へ差し替え
- `specs/001-fcitx5-sekka-impl/data-model.md` - `Candidate.learn_pair` 行に統合規則を1行追記
- `.planning/ROADMAP.md` - §Phase 5 のRequirements行を5件に、成功基準に通知の項（6番）を追加、3番/4番を実態に合わせて改訂
- `.planning/REQUIREMENTS.md` - 「Note on FR-009」を履歴として書き換え、禁止の文を削除（再発記録は温存）
- `.planning/codebase/CONCERNS.md` - 「Configuration APIs」の項を解消済みとして実態化
- `libsekka/src/context.rs` - `merge_candidate` にフィールドごとの統合規則とlearn_pair先勝ちの理由をdocコメントで追記
- `.planning/todos/completed/merge-candidate-learn-pair-asymmetry.md` - `pending/` から移動し決着セクションを追記

## Decisions Made

上記 frontmatter の `key-decisions` を参照。要点:
1. 仕様の改訂はどれも「達成できなかったMUSTを緩める」のではなく、着地した決定（本家の`defconst`、D-110のC ABI形状）を根拠として文面に残す形で行った。
2. C ABI契約書の改訂はD-113の列挙にない項目へのplannerによる追加判断（契約書も同期対象に含まれる）。
3. Task 3の手順5（通知描画の目視）は**再生方式**で実施した——詳細は「Issues Encountered」参照。

## Deviations from Plan

### 手続き上の差異（Rule 1-4には該当しないが明記が必要）

**1. Task 3 手順5（辞書エラー通知の目視）を再生方式で実施した**
- **見つかった状況:** 隔離バスには `org.freedesktop.Notifications` の持ち主が存在しない（`NameHasOwner` → false）。このマシンの唯一の通知デーモンはAGS/astalの `notifd`（実セッションバス専用）であり、mako/dunst/swaync等の独立デーモンは未インストール。隔離fcitx5を実バスへ向ける案は、実バスにはservicedirがあるため「誰も `org.fcitx.Fcitx5` を持っていない状態で誰かが要求すると実home-managerのfcitx5がactivationで起動し実HOMEの設定を書き換える」という2026-09-19の事故経路そのものであり採用できない。
- **実施した代替:** 実fcitx5（home-manager管理5.1.19）を稼働させたまま、05-05が偽デーモンで実測した `Notify` 引数と**バイト同一**の引数を実セッションバスへ直接送信し、実デーモンの描画のみを確認した。fcitx5自身が辞書ロード失敗を検知してその場で `Notify` を発火したのではない。
- **acceptance criteriaへの影響:** プランの acceptance criteria（通知の目視結果と実際の文面の報告、文面にユーザーの入力が含まれないことの確認）はいずれも満たされている——描画された文面は05-05がfcitx5の実装文字列（`SEKKA_DICT_ERROR_NOT_FOUND`分岐）から実測した内容とバイト同一であるため、内容面の検証としては同値である。ただし「fcitx5が辞書ロード失敗を検知して通知を発火する」という**トリガー経路そのもの**は今回の目視では踏んでいない。この経路は05-05のE2E（`e2e/test_dict_error_notification.py`、偽デーモンで検証済み）でのみ機械的に確認されている。
- **判断:** ユーザー自身がこの差異を理由付きで承認し、「pass」と報告した。実行環境（通知デーモンが1系統しか無い・実バス誤爆のリスク）を踏まえた妥当な代替と判断し、そのまま記録する。再度「fcitx5自身が実バスで発火する場面」を目視したい場合は、独立した通知デーモン（mako等）を隔離環境にインストールしてから再実施する必要がある——本フェーズの成功基準としては不要と判断し、別フェーズへの持ち越しも行わない（新規不具合ではなく検証手法の制約のため）。

**2. Task 3 手順6（ページング）は未観測のまま記録した**
- **見つかった状況:** 参考手順として提示された「`Kanji`の候補が10件を超える場合の見え方」を、E2Eフィクスチャ `e2e/fixtures/learning-dict.skk` から生成した候補が7件しかないため観測できなかった。
- **判断:** プランの acceptance criteria は「所感が記録されていること」であり「観測済みであること」を要求していない。「未観測」のまま記録し、確認済みだったと書き換えない。ページング（1ページ10件固定）・レイアウト（`Vertical`固定）は既存どおりDeferredのまま据え置く。

---

**Total deviations:** 0 auto-fixed（Rule 1-4に該当するものなし）。上記2件は「検証手続きの記録すべき差異」であり、コード修正を伴う逸脱ではない。
**Impact on plan:** プランのゴール達成には影響しない。Task 1・2 は計画どおり完了し、Task 3 の目視UATも新規不具合ゼロ件で完了した。手順5の再生方式は文面内容の検証としては同値だが、トリガー経路の目視は行っていないことを明記した。

## Issues Encountered

None（不具合ゼロ件）。上記「Deviations from Plan」に記録した2件は不具合ではなく検証手続き上の差異。

## User Setup Required

None - 外部サービスの設定は不要。

## Next Phase Readiness

**オーケストレータへ（最重要・`gsd_run query phase.complete 05` 実行前に必読）:**

`.planning/REQUIREMENTS.md` の再発記録が示すとおり、`phase.complete 05` は二相要件（FR-005 / FR-009 / FR-011 / FR-012 / FR-015）を勝手に `Complete` へ書き戻す既知の不具合を持つ。**Phase 5 完了処理の前に `.planning/REQUIREMENTS.md` を退避し、実行後に `diff` を取ること。** D-114 の判断によりPhase 4形式のGUARDファイル（`*-REQUIREMENTS-GUARD.md`）は本フェーズに置いていないため、検出と差し戻しは手順として必ず残す。

- **今回はFR-009が`Complete`になるのが正しい。** 本プランでFR-009の提示側（notificationsアドオン経由の通知）が完結し、ROADMAP §Phase 5のRequirements行と成功基準6にFR-009が正式に載った。誤りとして差し戻すべきは FR-005 / FR-011 / FR-012 / FR-015 のみ。
- **FR-011は引き続き `Pending` が正しい。** Phase 03.1 の未解決 `Konnitiha` のため。
- 読み取り専用の `requirements.ready-ids .planning/phases/05-fcitx5/05-06-PLAN.md FR-004 FR-006 FR-007 FR-008 FR-009` は「5/5 requirement(s) ready to mark complete」を返した。**本エグゼキュータはこの継続dispatchの指示に従い、`requirements.mark-complete` を実行せず`REQUIREMENTS.md`のStatus列に一切手を触れていない。** どのタイミングでどう反映するかはオーケストレータの判断に委ねる。

**その他:**
- `spec.md` で改訂したのは FR-007 / FR-009 のみ。**FR-004 / FR-006 / FR-008 / SC-004 / SC-005 / SC-006 は触っていない**——実装が仕様どおりに着地したため改訂の必要が無かった。
- C ABI契約書の `## 設定` 改訂はD-113の列挙にない項目へのplannerによる追加判断——契約書は公開APIの約束であり、削除済み関数を残すと外部バインディングがそれに依存するため。
- ページング（1ページ10件固定）・レイアウト（`Vertical`固定）は目視で確認できず未観測のまま。Deferredの判断材料としては「ミニ辞書のサイズ制約により今回は検証できなかった」という事実のみが得られた。改めて判断する場合は候補数の多い辞書での再目視が必要。
- `SekkaCandidateList::select()` 実行中の候補リスト差し替えについて、05-03がbackstopとして記録した前提（`InputPanel::candidateList()` が `std::shared_ptr` を返すため安全）は、実classicuiのマウスクリックで**初めて実際に踏まれ、破れなかった**。隔離fcitx5はクラッシュせず稼働継続し、隔離ユーザー辞書への学習記録（`かんじ 幹事 3`）も正しく反映された。

Phase 5 は6プランすべて完了。`/gsd-verify-work 05` および `/gsd-plan-phase` （次フェーズ）へ進める状態。

## Self-Check: PASSED

- `.planning/phases/05-fcitx5/05-06-SUMMARY.md` exists on disk — FOUND
- `git log --oneline --all` contains `270a37d` (Task 1), `e1c8348` (Task 2), `f4294ab` (plan metadata) — all FOUND
- Task 1 の全5 `<verify>` ブロック（spec.md / 契約書 / ROADMAP / REQUIREMENTS.md / CONCERNS.md）を本SUMMARY作成時に再実行、全PASS
- Task 2 の全4 `<verify>` ブロック（doc コメント / data-model.md / todo 移動 / 関数本体無変更）を本SUMMARY作成時に再実行、全PASS
- `git rev-list --count <plan-head-before>..HEAD` = 3（270a37d, e1c8348, f4294ab）— `actuals.commits: 2` は Task 1/2 のみのコード・ドキュメントコミット数（plan metadata コミットを除く、テンプレートの `actuals` 慣習に合わせた）

---
*Phase: 05-fcitx5*
*Completed: 2026-09-26*
