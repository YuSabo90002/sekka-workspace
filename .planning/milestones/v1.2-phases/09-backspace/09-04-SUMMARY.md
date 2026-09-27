---
phase: 09-backspace
plan: 04
subsystem: input-method
tags: [fcitx5, wayland, waylandim, uat, alacritty, gedit, real-device-verification]

# Dependency graph
requires:
  - phase: 09-03
    provides: D-160/D-161 実装（変換後 BackSpace の統一）と3層ゲート緑（cargo test 346・ctest 70・pytest 134+xfail1）
provides:
  - "D-166: sekka.cpp:147-150 の順序保証コメントを、D-155 の実機ログの結論（fcitx5 の送出順序自体は正しいが、クライアント側の反映完了は保証しない）に合わせて訂正（コードは無変更）"
  - "COMMIT-04 の実機確認結果: 09-D156-UAT.md（Alacritty・gedit 各14項目、28行の表）、COMMIT-04 判定: PASS"
  - "PROJECT.md Key Decisions への Phase 9 の1行（D-166。D-160/D-161 が D-13/D-09 を置き換えたこと、D-158 の印字キー連結、D-155 の原因、D-163 の結果を記録）"
affects: []

# Actuals (#2632)
actuals:
  tokens: 5690
  tasks: 3
  commits: 2
plan_head_before: 84b85e437538f1775ecf3a76e5dc447547705b2c

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "実機UAT結果の判定列は生のTSV結果（ok/ng）とは別に持ち、用語の誤解（「確定表示」＝preedit上の未確定表示）を注記付きで最終判定に反映する（09-D156-UAT.md D156-14の扱い）"

key-files:
  created:
    - .planning/phases/09-backspace/09-D156-UAT.md
    - .planning/phases/09-backspace/d156-logs/session-header.txt
    - .planning/phases/09-backspace/d156-logs/d156-alacritty-checks.tsv
    - .planning/phases/09-backspace/d156-logs/d156-gedit-checks.tsv
  modified:
    - fcitx5-sekka/src/sekka.cpp
    - .planning/PROJECT.md

key-decisions:
  - "sekka.cpp:147-150 のコメントを、D-155 の実機ログの結論（fcitx5 の Wayland 送出順序 commit_string→forward key 自体は全事例で正しいが、Alacritty が commit_string の反映を終える前に転送キーを処理してしまう非決定的な競合状態が消失の原因）に訂正した。コードの行は変えていない"
  - "COMMIT-04 判定: PASS。Alacritty・gedit とも14行が最終判定でOK（NGなし）。D156-14（選び直し取り消し）は両アプリでユーザーが生の記録として`ng`を入れたが、メモの内容（候補ウインドウが閉じてpreeditに『漢字』が残る）は D-160 節が定義する『確定表示』＝preedit上の未確定表示と一致しており、ユーザー自身もチャットで『この動きでもよい』と追認したため、表記の誤解として最終判定はOKとした（生データはそのまま09-D156-UAT.mdに残した）"
  - "PROJECT.md Key Decisions に1行追加（D-166）。既存の行は変更しておらず、REQUIREMENTS.md も無変更"

requirements-completed: [COMMIT-01, COMMIT-02, COMMIT-03, COMMIT-04]

coverage:
  - id: D1
    description: "D-166: sekka.cpp の順序保証コメントを D-155 の実機ログの結論に合わせて訂正（コードは無変更）、D-13/D-09 の履歴コメントが D-160 を伴うことを確認"
    requirement: "COMMIT-01"
    verification:
      - kind: other
        ref: "Task 1 <verify> 1本目（コメント内容のawk抽出とgrep、git diffのコメント以外の行が空であることの確認、capi.rs/context.rsのD-13/D-160履歴チェック）"
        status: pass
    human_judgment: false
  - id: D2
    description: "D-165: 最終ツリーでの3層テストゲート（cargo fmt/clippy/test・ctest 70件・pytest e2e）が全て緑。変わったコードは規定の8ファイルのみ"
    verification:
      - kind: other
        ref: "Task 1 <verify> 2本目・3本目（build+3層ゲート実行、変更ファイル範囲・C ABI/is_romaji_char本体/依存の無変更確認、UAT隔離ディレクトリの再構築確認）"
        status: pass
    human_judgment: false
  - id: D3
    description: "COMMIT-04: 修正後アドオンを実Hyprland上のAlacritty（cat）とgeditで目視確認し、D156-01〜14を記録"
    requirement: "COMMIT-04"
    verification:
      - kind: manual_procedural
        ref: "Task 2 <verify>（TSV14行・session-header.txt存在・隔離fcitx5停止の自動チェック）とユーザー本人の実機操作"
        status: pass
    human_judgment: true
    rationale: "実Hyprland上でのキー入力とアプリの見え方の目視確認そのものであり、ユーザー本人の操作・観察に依存する。D156-14の`ng`表記の解釈（表記の誤解と判断した根拠）も人による判断を要した"
  - id: D4
    description: "09-D156-UAT.mdへの表・判定の記録とPROJECT.md Key Decisionsへの1行追加（D-166）"
    requirement: "COMMIT-04"
    verification:
      - kind: other
        ref: "Task 3 <verify> 1本目・2本目（判定行1本・28行の表の形式・PASSとNG不在の整合、Key Decisionsの追加行1行のみ・必須キーワード・REQUIREMENTS.md無変更の確認）"
        status: pass
    human_judgment: false

# Metrics
duration: continuation session (Task 3 only; Task 1 completed in a prior session, Task 2 via user checkpoint)
completed: 2026-09-27
status: complete
---

# Phase 9 Plan 4: 確定直後キー転送コメントの訂正と実機確認の記録 Summary

**D-155の実機ログの結論に合わせてsekka.cppの順序保証コメントを訂正し（コードは無変更）、修正後アドオンを実Hyprland上のAlacritty・geditで目視確認した結果をCOMMIT-04判定PASSとして記録、PROJECT.mdのKey DecisionsにPhase 9の決定（D-166）を1行追加した。**

## Performance

- **Duration:** continuation session（Task 1は前セッションで完了、Task 2はユーザーの実機操作によるcheckpoint、本セッションはTask 3のみ）
- **Completed:** 2026-09-27T10:41:04Z
- **Tasks:** 3/3 完了
- **Files modified:** 6（本セッション/Task 3で3ファイル新規：09-D156-UAT.md、d156-logs/ 3ファイル。PROJECT.md 1ファイル更新。Task 1のsekka.cppは前セッションで完了済み）

## Accomplishments

- **D-166（コメント訂正）**: `fcitx5-sekka/src/sekka.cpp` の `sekka_context_take_forward_key` 直前のコメントを、D-155 の実機ログの結論（fcitx5 の Wayland 送出順序 `commit_string→forward key` 自体は正しいが、Alacritty がクライアント側で `commit_string` の反映を終える前に転送キーを処理してしまう非決定的な競合状態が確定文字列消失の原因）に合わせて訂正した。コードの行は1行も変えていない（Task 1、前セッション）
- **D-165（最終ゲート）**: 最終ツリーで `cargo fmt --check`・`cargo clippy --all-targets -- -D warnings`・`cargo test`（346件）・`ctest`（70/70）・`pytest e2e`（134 passed + 1 xfailed）が全て緑（Task 1、前セッション）
- **COMMIT-04（実機確認）**: ユーザーが実Hyprland上のAlacritty（`cat`）とgeditで、修正後アドオンのD156-01〜14を確認し、`/tmp/sekka-uat-p9/log/`に記録した（Task 2）
- **09-D156-UAT.md**: Alacritty・gedit各14行、計28行の表と`COMMIT-04 判定: PASS`を記録した。D156-14（選び直し取り消し）は両アプリで生データが`ng`だったが、メモの内容がD-160節の「確定表示」の定義（preedit上の未確定表示）と一致し、ユーザー自身もチャットで動作を追認したため、表記の誤解として最終判定はOKとした（生の`ng`とメモはそのまま表に残した）（Task 3、本セッション）
- **PROJECT.md**: Key Decisionsの表にPhase 9の1行（D-166）を追加した。既存の行・`REQUIREMENTS.md`は変更していない（Task 3、本セッション）

## Task Commits

各タスクはアトミックにコミットされている:

1. **Task 1: sekka.cppのコメント訂正・最終ゲート・UAT隔離ディレクトリの作り直し** - `6bd67c6`（docs、前セッション）
2. **Task 2: checkpoint:human-verify（ユーザーが実機でD156-01〜14を確認）** - コミット無し（ユーザー操作）
3. **Task 3: 09-D156-UAT.mdへの記録とPROJECT.md Key Decisionsへの1行追加** - `4c179a8`（feat、本セッション）

**Plan metadata:** このコミットの直後に追加（`docs(09-04): complete 確定直後のキー転送と候補選択中BackSpaceの修正 plan`）

## Files Created/Modified

- `fcitx5-sekka/src/sekka.cpp` - 転送直前のコメントをD-155の実機ログの結論に訂正（コード無変更、Task 1）
- `.planning/phases/09-backspace/09-D156-UAT.md` - COMMIT-04実機確認の記録（環境・手順・結果28行の表・D-157・COMMIT-02とD-163・判定行）
- `.planning/phases/09-backspace/d156-logs/session-header.txt` - `/tmp/sekka-uat-p9/log/session-header.txt`のコピー（HEAD `6bd67c6`、fcitx5 5.1.16、wayland-debug false）
- `.planning/phases/09-backspace/d156-logs/d156-alacritty-checks.tsv` - Alacritty 14行のコピー
- `.planning/phases/09-backspace/d156-logs/d156-gedit-checks.tsv` - gedit 14行のコピー
- `.planning/PROJECT.md` - Key Decisionsの表にPhase 9の1行（D-166）を追加

## Decisions Made

- D156-14の`ng`表記を「表記の誤解、期待どおり」と判断し最終判定をOKとした（判断根拠は09-D156-UAT.mdの注記に明記。09-CONTEXT.md D-160節の「確定表示中（候補ウインドウは出ていない。preeditに変換後の語が未確定で出ている）」という定義と、ユーザーのチャットでの追認発言に基づく）
- PROJECT.mdの新規行は本文が長くなりすぎないよう、(1)D-155の原因、(2)本家・ddskk・D-13比較と打鍵数、(3)D-159の採用理由と本家挙動の不採用理由、(4)D-163の結果、の4点に絞って記述した

## Deviations from Plan

None - plan executed exactly as written（Task 1/2/3のacceptance_criteria・verifyコマンドを全て満たした。D156-14の判定解釈は継続エージェント起動時の orchestrator の明示的な指示に従ったものであり、Rule 1-4のいずれにも該当しない）。

## Issues Encountered

- D156-14の生データがAlacritty・gedit両方で`ng`だったが、`09-D155-LOG.md`と09-CONTEXT.mdのD-160/D-161定義を読み合わせ、メモの内容が期待どおりの動作（候補ウインドウが閉じてpreeditに戻る）を記述していることを確認し、表記の誤解として最終判定をOKとした（判断の経緯は09-D156-UAT.mdの注記に記録済み）

## User Setup Required

None - 外部サービス設定は不要。

## テスト件数（Task 1、前セッションで確認済み）

- `cargo test`（lib）: **346件**、すべて緑
- `ctest`: **70/70**、全通過
- `pytest e2e`: **134 passed, 1 xfailed**（xfailはPhase 03.1由来の既知のxfail、本プランと無関係）
- `cargo clippy --all-targets -- -D warnings`: 警告なし

## 検証（verify-work / VERIFICATION）への注意（D-166、STATE Blockers）

- 検証の `covered_files` に `.planning/REQUIREMENTS.md`・`.planning/PROJECT.md`・`09-VALIDATION.md` を入れないこと。後続の作業（要件のCompleteマーク、次フェーズの計画）でこれらのファイルが変わると、covered-digest指紋照合が構造的にstaleになる（STATE.md Blockers参照）
- COMMIT-01〜03の実機での成否の根拠は `09-D156-UAT.md` であり、隔離DBus E2Eの緑（cargo test 346・ctest 70・pytest 134+1 xfail）はその補助証拠に留める（D-157）

## COMMIT-04 判定

`09-D156-UAT.md`より、そのまま転記:

```
COMMIT-04 判定: PASS
```

NG / SKIP の行: なし（D156-14の生データ`ng`2行は表記の誤解として最終判定OKとした。詳細は09-D156-UAT.mdの注記参照）

## Next Phase Readiness

- Phase 9（確定直後のキー転送と候補選択中BackSpaceの修正）は本プランで完了。COMMIT-01〜04は本プランがすべて宣言している最後のプランのため、shared-IDゲートによりCompleteへ進める（requirements ready-ids/mark-completeで反映）
- ROADMAP成功基準1〜4（実機での目視確認、印字キーの連結、BackSpaceの統一、隔離DBus E2Eの緑だけを根拠にしないこと）はすべて満たされた
- v1.2の残りはPhase 8（候補順位の再設計、既に完了済み）とPhase 9（本プラン）のみで、PROJECT.mdのActive Requirementsは全て満たされる見込み。次はマイルストーン完了（`/gsd-complete-milestone`）または `/gsd-verify-work 9` が候補

---
*Phase: 09-backspace*
*Completed: 2026-09-27*

## Self-Check: PASSED

All 7 files (09-D156-UAT.md, d156-logs/ 3 files, sekka.cpp, PROJECT.md, this SUMMARY.md) confirmed present on disk. Both plan commits (`6bd67c6`, `4c179a8`) confirmed in `git log --oneline --all`.
