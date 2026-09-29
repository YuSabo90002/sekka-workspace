---
phase: 10-word-registration
plan: 06
subsystem: input-method
tags: [uat, classicui, fcitx5, word-registration, manual-verification, gedit, alacritty]

# Dependency graph
requires:
  - phase: 10-01
    provides: "登録の入口・入れ子構造・Enterでの確定・record_registration（D-182）"
  - phase: 10-02
    provides: "取消・候補ウインドウ中のC-r・候補getterの委譲"
  - phase: 10-03
    provides: "再帰登録の連なり（D-171）"
  - phase: 10-04
    provides: "フォーカス喪失・明示リセットの後始末"
  - phase: 10-05
    provides: "REG-06〜REG-09の隔離DBus E2E（永続化・あいまい一致）"
provides:
  - "D-170/D-171（classicuiの見た目）の実機UAT結果とPASS判定。gedit・Alacrittyそれぞれで確認表U1〜U9をok確認した"
affects: ["11"]

# Actuals (#2632)
actuals:
  tokens: 2320
  tasks: 3
  commits: 2
  plan_head_before: f9d2071789f6056dc44293ed8186530c86ef66be

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Phase 9のuat/スクリプト（setup.sh/start.sh/app.sh/stop.sh、SEKKA_UAT_DIR隔離）を実機classicui見た目UATにそのまま再利用するパターンを確立。Phase 11のTEST-05統合UATもこの手順を踏襲できる"

key-files:
  created:
    - .planning/phases/10-word-registration/10-D170-UAT.md
  modified: []

key-decisions:
  - "D-170/D-171の見た目の実機UATはPASS（gedit・Alacritty双方でU1〜U9全18セルok）。製品の不具合は見つからなかった"
  - "確認表U7の期待値は「Enterで確定して改行する」の意味（幹事の確定とEnterキー自体の素通しが同時に起きる）を精緻化した。実際の挙動は元の記述どおりで、記載を明確にしただけ"
  - "確認表U9の期待値「日本語」は記載ミスと判定し「幹事」に訂正した。U6でにほんご→幹事を登録した直後は、U8のC-jの時点で第1候補がすでに幹事に変わっているため、EscでのC-r前の確定表示は幹事であって日本語ではない。これは仕様どおりの挙動（登録語がその読みの第1候補になる）であり、確認表の作成時の見落としだった"
  - "gedit実施とAlacritty実施の間で隔離ユーザー辞書（/tmp/sekka-uat-p10/home/.local/share/fcitx5/sekka/user-dict.db）だけを削除し隔離fcitx5を再起動して、両アプリを同じ初期状態から確認した"

patterns-established:
  - "Pattern: 実機の見た目UAT（classicuiの描き方）は隔離DBusのE2Eでは代替できない。E2Eはclient preeditとpanelの中身を、UATは実際の描画を確認する二層構成"

requirements-completed: [REG-01, REG-02, REG-03]

coverage:
  - id: D1
    description: "D-170: C-rを押すと、アプリの入力位置には読みだけが括弧なし・下線で出て、ポップアップの上段に「登録 」と組み立て中の単語が見える（gedit・Alacritty両方）"
    requirement: "REG-01"
    verification:
      - kind: manual_procedural
        ref: "10-D170-UAT.md#U1"
        status: pass
    human_judgment: true
    rationale: "classicuiの実際の描画は実機のユーザー目視でしか確認できない（隔離DBusのE2Eはclient preeditとpanelの中身までしか保証しない）"
  - id: D2
    description: "D-170/REG-02: 登録中に内側で候補ウインドウを開くと、同じポップアップの下段に候補が並び、上段の「登録 」と単語は残る"
    requirement: "REG-02"
    verification:
      - kind: manual_procedural
        ref: "10-D170-UAT.md#U2-U3"
        status: pass
    human_judgment: true
    rationale: "classicuiの実際の描画は実機のユーザー目視でしか確認できない"
  - id: D3
    description: "D-171: 登録中のC-r（再帰）で、ポップアップの上段が「<内側の読み> 登録 」の形になり、入力位置はいちばん外側の読みのまま。Escで一つ外側の段のC-r前（候補ウインドウ）へ戻る"
    verification:
      - kind: manual_procedural
        ref: "10-D170-UAT.md#U4-U5"
        status: pass
    human_judgment: true
    rationale: "classicuiの実際の描画は実機のユーザー目視でしか確認できない"
  - id: D4
    description: "REG-03: Enterで登録した語だけがアプリに確定し（下線の読みは消える）"
    requirement: "REG-03"
    verification:
      - kind: manual_procedural
        ref: "10-D170-UAT.md#U6"
        status: pass
    human_judgment: true
    rationale: "classicuiの実際の描画は実機のユーザー目視でしか確認できない"
  - id: D5
    description: "REG-07: 次の変換でその語が第1候補として見える。Enterは確定とEnterキーの素通しの両方を同時に起こす"
    requirement: "REG-03"
    verification:
      - kind: manual_procedural
        ref: "10-D170-UAT.md#U7"
        status: pass
    human_judgment: true
    rationale: "classicuiの実際の描画は実機のユーザー目視でしか確認できない"
  - id: D6
    description: "D-175: 登録中のBackSpaceを押し続けても、単語欄が空になったあとはアプリの文字が消えない"
    verification:
      - kind: manual_procedural
        ref: "10-D170-UAT.md#U8"
        status: pass
    human_judgment: true
    rationale: "classicuiの実際の描画は実機のユーザー目視でしか確認できない"
  - id: D7
    description: "D-174: 登録中のEscでC-r前の確定表示に戻り、もう1回Escでその確定表示が確定する（元の確認表の期待値「日本語」は記載ミスと判明し「幹事」に訂正）"
    verification:
      - kind: manual_procedural
        ref: "10-D170-UAT.md#U9"
        status: pass
    human_judgment: true
    rationale: "classicuiの実際の描画は実機のユーザー目視でしか確認できない。U9は確認表自体の記載ミスの訂正を伴うため、人の判断を経由したことをそのまま記録する"

duration: 18min（executor作業時間。Task 2のユーザー実機確認の待ち時間を除く）
completed: 2026-09-29
status: complete
---

# Phase 10 Plan 06: D-170/D-171 表示 UAT（実機 classicui）Summary

**実 Hyprland 上の隔離 fcitx5（classicui）で gedit と Alacritty の両方について D-170/D-171 の見た目を目視確認し、全18セル ok で PASS。確認表 U7/U9 の期待値の記載ミスを実機挙動に合わせて訂正した**

## Performance

- **Duration:** 18 min（executor作業時間。Task 2のユーザー実機確認は別途）
- **Started:** 2026-09-29T21:50:53+09:00（Task 1 commit）
- **Completed:** 2026-09-29T22:08:47+09:00（Task 3 commit）
- **Tasks:** 3/3（Task 1: auto、Task 2: checkpoint:human-verify、Task 3: auto）
- **Files modified:** 1

## Accomplishments

- Task 1（前セッション、commit f71eb53）: `10-D170-UAT.md` の手順書・確認表（U1〜U9）を作り、`workflow.build_command` でアドオンを作り直し、隔離ディレクトリ `/tmp/sekka-uat-p10` を用意した
- Task 2（ユーザー、checkpoint:human-verify）: 実 fcitx5 を止めて隔離 fcitx5 を実 Hyprland に繋ぎ、gedit と Alacritty の両方で確認表 U1〜U9 を打鍵して目視確認した。アプリ間では隔離ユーザー辞書だけをリセットし、同じ初期状態から両アプリを確認した。確認後に実 fcitx5 を復帰させた
- Task 3（本セッション、commit 0f50fed）: ユーザーの結果（全セル ok）を確認表に書き、U7/U9 の期待値の記載を実機挙動に合わせて精緻化・訂正し、判定行を `D-170 表示 UAT 判定: PASS` にし、環境情報を記録した

## Task Commits

Each task was committed atomically:

1. **Task 1: D-170/D-171表示UATの手順書と確認表を作り、ビルドと隔離ディレクトリを用意** - `f71eb53` (docs)
2. **Task 2: gedit/Alacrittyで確認表U1〜U9を打鍵（ユーザー、checkpoint:human-verify）** - コミットなし（ユーザーによる目視確認、結果はTask 3で記録）
3. **Task 3: ユーザーの結果を確認表に書き、判定行と環境を記録** - `0f50fed` (docs)

**Plan metadata:** _pending final commit_

## Files Created/Modified

- `.planning/phases/10-word-registration/10-D170-UAT.md` - D-170/D-171見た目UATの手順書・確認表・結果・判定・環境記録（Task 1で新規作成、Task 3で結果を記入）

## Decisions Made

- 確認表U7の期待値「Enterで確定して改行する」は、幹事の確定とEnterキー自体の素通しが同時に起きるという意味であることを精緻化した。実際の挙動・仕様は変わらず、記載を明確にしただけ
- 確認表U9の期待値「日本語」は記載ミスと判定し「幹事」に訂正した。理由: U6でにほんご→幹事を登録した直後、U8のC-jの時点で「にほんご」の第1候補はすでに幹事に変わっている。したがってU9のEsc（1回目）が戻る「C-r前の確定表示」も幹事であり、日本語ではない。これは登録語がその読みの第1候補になるという仕様どおりの結果で、製品の不具合ではなく確認表作成時の見落とし
- gedit実施とAlacritty実施の間で、隔離ユーザー辞書（`/tmp/sekka-uat-p10/home/.local/share/fcitx5/sekka/user-dict.db`）だけを削除し隔離fcitx5を再起動して、両アプリを同じ初期状態（マスター辞書のみ、登録前）から確認した。マスター辞書（`master.dict`）は変更していない

## Deviations from Plan

None - plan executed exactly as written（Task 3はプラン本文どおり、ユーザーの結果を確認表に書き判定行と環境を記録した。U7/U9の期待値訂正はプランのTask 3が指示する「ユーザーの結果を確認表に書く」の一部であり、ユーザー自身が指摘した記載ミスの反映であって、Rule 1〜4のいずれの自動修正でもない）。

## Issues Encountered

None。全18セル（U1〜U9 × gedit/Alacritty）がok。製品の不具合は見つからなかった。

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- REG-01/REG-02/REG-03（Phase 10要件）が本プランの完了で全て`Complete`になった。Phase 10の要件（REG-01〜REG-10）は全て完了
- `10-D170-UAT.md` の判定は `D-170 表示 UAT 判定: PASS`
- Phase 11（TEST-05の統合UAT、Alt素通し）へ渡すこと:
  - この UAT で使った手順（Phase 9の`uat/`スクリプト、`SEKKA_UAT_DIR=/tmp/sekka-uat-p10`、`systemctl --user stop/start app-org.fcitx.Fcitx5@autostart.service`）と隔離ディレクトリはそのまま再利用できる
  - gedit（GTK、text-input-v3）とAlacrittyの両方でclassicuiの描画を確認済み。Preedit capabilityを持たないアプリは本UATの対象外（10-02のE2Eで中身だけ固めている）
  - 実デスクトップのfcitx5は5.1.19、隔離側は5.1.16。classicuiの上段の描き方は両版で同じという仮定のもとで検証した（未検証: 5.1.19固有の描画差分）
  - アプリ間で隔離ユーザー辞書をリセットする手順（`user-dict.db`の削除→隔離fcitx5再起動）は、複数アプリで同じ初期状態から確認したいPhase 11のUATでも使える

---
*Phase: 10-word-registration*
*Completed: 2026-09-29*

## Self-Check: PASSED

- FOUND: `.planning/phases/10-word-registration/10-D170-UAT.md`
- FOUND: commit `f71eb53` (Task 1)
- FOUND: commit `0f50fed` (Task 3)
- FOUND: `.planning/phases/10-word-registration/10-06-SUMMARY.md`
