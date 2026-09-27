---
phase: 09-backspace
plan: 01
subsystem: testing
tags: [fcitx5, wayland, waylandim, uat, alacritty, gedit, real-device-logging]

# Dependency graph
requires: []
provides:
  - "実機ログ(2026-09-27, 隔離fcitx5 5.1.16, 実Hyprland)による48セルの確定/転送挙動の行列（09-D155-LOG.md）"
  - "COMMIT-02 判定: LOSS（A-C-esc, 09-02 Task 1 の checkpoint:decision を発火させる根拠）"
  - "sekka.cpp:147-150 の順序保証コメントを訂正するための実測根拠（09-04/D-166が使う）"
  - "COMMIT-04 の『実デスクトップの fcitx5 設定を書き換えない手順』（.planning/phases/09-backspace/uat/、手順A=D-155、手順B=D-156）"
affects: [09-02, 09-03, 09-04]

# Actuals (#2632)
actuals:
  tokens: 1071902
  tasks: 3
  commits: 2

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "隔離dbus-daemon(servicedirなし)+専用HOME/XDG_*+絶対パスWAYLAND_DISPLAYで実Wayland compositorにfcitx5を安全に接続するUATハーネス（uat/common.sh の /proc/*/exe 判定で実fcitx5との取り違えを防ぐ）"
    - "fcitx5自身のWAYLAND_DEBUG=1（zwp_input_method_v2/zwp_virtual_keyboard_v1）とアプリ側のWAYLAND_DEBUG=1（zwp_text_input_v3/wl_keyboard）を突き合わせてWaylandプロトコルの送出順序とクライアント受信順序を検証する手法"

key-files:
  created:
    - .planning/phases/09-backspace/uat/README.md
    - .planning/phases/09-backspace/uat/common.sh
    - .planning/phases/09-backspace/uat/setup.sh
    - .planning/phases/09-backspace/uat/start.sh
    - .planning/phases/09-backspace/uat/app.sh
    - .planning/phases/09-backspace/uat/stop.sh
    - .planning/phases/09-backspace/uat/guide.sh
    - .planning/phases/09-backspace/uat/dbus.conf
    - .planning/phases/09-backspace/09-D155-LOG.md
    - .planning/phases/09-backspace/d155-logs/session-header.txt
    - .planning/phases/09-backspace/d155-logs/fcitx5-excerpt.txt
    - .planning/phases/09-backspace/d155-logs/alacritty-wayland-excerpt.txt
    - .planning/phases/09-backspace/d155-logs/gedit-wayland-excerpt.txt
    - .planning/phases/09-backspace/d155-logs/d155-alacritty-cells.tsv
    - .planning/phases/09-backspace/d155-logs/d155-gedit-cells.tsv
  modified: []

key-decisions:
  - "COMMIT-02 判定: LOSS。印字できないキーのうち A-C-esc（Alacritty、確定表示中にEsc）で確定文字列「漢字」が消えた"
  - "原因: fcitx5がWaylandコンポジタへ送出する順序（commit_string→commit→forward key）自体はログで確認した全事例で正しかった。確定文字列の消失は、Alacrittyがcommit_stringの反映を終える前に転送キーを処理してしまう非決定的な競合状態に起因すると判断（sekka.cpp:147-150のコメントは09-04/D-166で訂正が必要）"
  - "手順とスクリプトの置き場所は .planning/phases/09-backspace/uat/（フェーズ内、公開ミラー対象外、環境固有パス）。隔離ディレクトリの既定は /tmp/sekka-uat-p9"
  - "Alacritty観察TSVが2回分（49行）残っていたため、2回目の完全な24行を正式データとして採用し、1回目の生データは隔離ディレクトリに退避（リポジトリへは含めない）"

requirements-completed: [COMMIT-02, COMMIT-04]

coverage:
  - id: D1
    description: "COMMIT-04: 実デスクトップのfcitx5設定を書き換えない実機UAT手順とスクリプト一式（uat/）"
    requirement: "COMMIT-04"
    verification:
      - kind: other
        ref: "Task 1 <verify>（ビルド・全スクリプトのbash -n・setup.sh実行・禁止コマンド/comm完全一致検索/servicedirの不在チェック）"
        status: pass
    human_judgment: false
  - id: D2
    description: "D-155: 48セル（Alacritty/gedit × R/C/S状態 × 8キー）の実機ログ行列とCOMMIT-02判定（09-D155-LOG.md）"
    requirement: "COMMIT-02"
    verification:
      - kind: manual_procedural
        ref: "Task 3 <verify>（行数48・判定値の妥当性・LOST整合性・必須節/語の存在・抜粋ログの内容とサイズ）"
        status: pass
    human_judgment: true
    rationale: "48行のうち6行（A-R-esc, A-C-esc, A-C-tab, A-S-bs, G-C-bs, G-S-bs）は自由記述の観察をWaylandログのタイムスタンプ相関で解釈しており、機械的な合否判定だけでなく人による解釈の妥当性確認が要る。特にA-C-esc=LOSTがCOMMIT-02判定を決定づけるため、09-02のD-163 checkpoint:decisionで再確認されることが前提"
  - id: D3
    description: "実機での48セルのログと観察の取得（Task 2、ユーザーが実施）"
    verification: []
    human_judgment: true
    rationale: "ユーザーがHyprland実機で操作・観察した内容そのもの。ログの機械的な整合性はTask 2の<verify>で確認済みだが、操作が案内どおり行われたかはユーザー自身の申告に依存する"

duration: continuation session (Task 3 only; Task 1/2 completed in a prior session)
completed: 2026-09-27
status: complete
---

# Phase 9 Plan 1: 確定直後キー転送の実機ログ取得と原因特定 Summary

**修正前の実機ログ（隔離fcitx5 5.1.16 + 実Hyprland、Alacritty 0.17.0/gedit 50.0）から、確定文字列消失はfcitx5のWayland送出順序ではなくAlacritty側の反映競合に起因すると特定し、COMMIT-02判定をLOSSと確定した**

## Performance

- **Duration:** continuation session（Task 1・2は前セッションで完了。本セッションはTask 3のみ）
- **Tasks:** 3/3 完了（Task 2はチェックポイント：ユーザーが実機操作を実施、コミット無し）
- **Files created:** 15

## Accomplishments

- COMMIT-04: 実デスクトップのfcitx5設定を書き換えずに隔離fcitx5を実Hyprlandへ接続する手順書とスクリプト8ファイルを `uat/` に作成し、修正前（`9e01163`と同一）のアドオンをビルドして隔離ディレクトリを用意した（Task 1）
- ユーザーが実機で48セル（Alacritty/gedit × ローマ字入力中/確定表示中/候補ウインドウ表示中 × 8キー）の打鍵と観察を記録し、fcitx5・両アプリのWAYLAND_DEBUGログを取得した（Task 2）
- 48セルすべての判定（OK/LOST/N/A/UNKNOWN）を`09-D155-LOG.md`にまとめ、fcitx5側とクライアント側のWayland順序をログから相関させて、**COMMIT-02判定: LOSS**を確定した（Task 3）
- Wayland送出順序自体は正しい（commit_stringが常にforward keyより先に送出・受信されていた）ことをログで確認したうえで、確定文字列消失の原因はAlacritty側の「commit_string反映完了」と「転送キー処理」の間の非決定的な競合状態であると特定し、`sekka.cpp:147-150`のコメントが訂正を要することを明らかにした

## Task Commits

1. **Task 1: 隔離fcitx5を実Hyprlandに繋ぐ手順をuat/に残し、修正前のアドオンをビルドして隔離ディレクトリを用意** - `1f433f6` (feat)
2. **Task 2: checkpoint:human-action（ユーザーが実機で48セルのログを取得）** - コミット無し（ユーザー操作）
3. **Task 3: 実機ログを読み、48セルの行列・原因・COMMIT-02の判定を09-D155-LOG.mdに書き、ログの抜粋をd155-logs/に残す** - `9d0c9d7` (feat)

**Plan metadata:** このコミット（`docs(09-01): complete 実機ログ取得と原因特定 plan`）

## Files Created/Modified

- `.planning/phases/09-backspace/uat/README.md` - COMMIT-04手順書（手順A=D-155ログ取得、手順B=D-156修正後確認）
- `.planning/phases/09-backspace/uat/common.sh` - `/proc/*/exe`による実fcitx5判定関数`running_fcitx5_pids`と隔離変数
- `.planning/phases/09-backspace/uat/setup.sh` - 隔離ディレクトリ作成・辞書変換
- `.planning/phases/09-backspace/uat/start.sh` - ログ付き隔離fcitx5起動（`--verbose waylandim=5,key_trace=5`）
- `.planning/phases/09-backspace/uat/app.sh` - `env -i`でのアプリ起動
- `.planning/phases/09-backspace/uat/stop.sh` - 隔離側の停止確認
- `.planning/phases/09-backspace/uat/guide.sh` - d155/d156の対話式案内・TSV記録
- `.planning/phases/09-backspace/uat/dbus.conf` - servicedirなしの隔離dbus設定
- `.planning/phases/09-backspace/09-D155-LOG.md` - 48セル行列・原因・COMMIT-02判定
- `.planning/phases/09-backspace/d155-logs/*` - ログ抜粋6ファイル（fcitx5/Alacritty/gedit抜粋、観察TSV2本、session-header）

## Decisions Made

- COMMIT-02判定はLOSS（A-C-esc）。09-02 Task 1のD-163 checkpoint:decisionを発火させる
- 原因はfcitx5のWayland送出順序の問題ではなく、Alacritty側のcommit_string反映とforward key処理の間の非決定的な競合状態。sekka.cpp:147-150のコメント訂正は09-04/D-166で行う
- uat/の置き場所は`.planning/phases/09-backspace/uat/`（フェーズ内、公開ミラー対象外）。隔離ディレクトリの既定は`/tmp/sekka-uat-p9`
- Alacritty観察TSVの2回分残留（デビエーション、下記）は2回目の24行を正式データとして採用

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Alacrittyの観察TSVに1回目（不完全）と2回目（完全）の2回分、計49行が残っていた**
- **Found during:** Task 3（ログ読み込み開始時）
- **Issue:** ユーザーが手順Aを2回実行し、`/tmp/sekka-uat-p9/log/d155-alacritty-cells.tsv`に49行（ヘッダ無し）が入っていた。1回目（16:13:41〜16:18:21）は観察列に打鍵内容がそのままエコーされ、末尾9行が約4秒間で埋まっており使用不可
- **Fix:** オーケストレーター側で1回目を`d155-alacritty-cells.raw-49lines.tsv`として隔離ディレクトリに退避し、2回目の完全な24行を`d155-alacritty-cells.tsv`として正式データに採用。`09-D155-LOG.md`にこの経緯を明記した
- **Files modified:** `.planning/phases/09-backspace/09-D155-LOG.md`（環境節にデビエーション記載）。生ファイルはリポジトリにコピーしていない（`uat/`の`<files>`定義に無いため）
- **Verification:** `d155-logs/d155-alacritty-cells.tsv`が24行であることをTask 3の`<verify>`で確認
- **Committed in:** `9d0c9d7`（Task 3コミット）

---

**Total deviations:** 1 auto-fixed（Rule 1: 実機データの取り違え防止）
**Impact on plan:** 正式データの選定基準（時刻範囲・完全性）を明記したことで、以降のフェーズ（09-02〜04）が誤った観察データを参照するリスクを防いだ。スコープ拡大はなし。

## Issues Encountered

- ログの自由記述観察6セル（A-R-esc, A-C-esc, A-C-tab, A-S-bs, G-C-bs, G-S-bs）は`ok`/`lost`/`na`の定型でなかったため、Waylandプロトコルログのタイムスタンプ相関で解釈した。A-C-tabとG-C-bsは観察・ログ双方で決め手が無く`UNKNOWN`とした（Pitfall 5: ログで確かめていないことは断定しない）
- ログ中の別端末（guide.sh実行端末）での観察入力打鍵が、同じ隔離fcitx5がキーボードをグローバルに掴んでいるため`fcitx5.txt`側に`commit_string`として混入することが判明した。テスト対象アプリ自身の`<app>-wayland-debug.txt`には混入しないため、判定はアプリ側ログと観察を優先して読んだ

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- 09-02 Task 1のD-163 checkpoint:decisionは、`COMMIT-02 判定: LOSS`（本SUMMARY・09-D155-LOG.mdより）により発火する。相談内容は「ログを見てSekka側で回避するか、fcitx5・Hyprland・Alacrittyに報告するか」
- 09-04でsekka.cpp:147-150のコメントを、本ログの結論（fcitx5の送出順序は正しいが、クライアント側の反映完了を保証しない）に基づいて訂正する
- R-plus/C-plus（症状2の再現テスト）はいずれも`OK`で、このUAT実行では症状2は再現しなかった（非決定的な競合のため）。D-158の採用判断（D-159）には影響しない
- COMMIT-02/COMMIT-04要件は、09-02/09-04も同じIDを宣言しているため、shared-IDゲートによりまだ`Pending`のまま（このプランでは`requirements.mark-complete`を実行していない）

---
*Phase: 09-backspace*
*Completed: 2026-09-27*

## Self-Check: PASSED

All 8 created files confirmed present on disk; both task commits (`1f433f6`, `9d0c9d7`) confirmed in `git log`.
