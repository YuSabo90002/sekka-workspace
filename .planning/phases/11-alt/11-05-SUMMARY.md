---
phase: 11-alt
plan: 05
subsystem: testing
tags: [fcitx5, hyprland, wayland, uat, alt-passthrough, word-registration, test-05, d189, d156]

requires:
  - phase: 11-alt
    provides: "11-01〜11-04 の Alt 素通し（Alt を外した文字をテキストで確定）と、登録との組み合わせの隔離 DBus E2E、3層ゲートの全通過"
  - phase: 09-backspace
    provides: "隔離 fcitx5 を実 Hyprland に繋ぐ uat/ スクリプト（setup.sh / start.sh / app.sh / stop.sh、SEKKA_UAT_DIR）"
  - phase: 10-word-registration
    provides: "登録の手順（C-r）と、UAT 記録の形（10-D170-UAT.md）"
provides:
  - "D-189 の6項目の実機 UAT の手順書・確認表（V1〜V6）・観察メモ・判定・環境の記録（11-D189-UAT.md）"
  - "判定 PASS: Alacritty の nvim で Alt+d Alt+d（dd）・3dd・:w・Alt+j のキーリピート、確定表示中の Alt+d（Alacritty と gedit）、gedit での登録 → 再変換が実 Hyprland で全て ok"
affects: [11-verification, v1.3-milestone-close]

actuals:
  tokens: 2961
  tasks: 3
  commits: 2
plan_head_before: a3bf3124a3016b3440815fb05476563166cd828c

tech-stack:
  added: []
  patterns:
    - "実機 UAT は executor が手順書・ビルド・隔離ディレクトリまでを用意し、実コンポジタに繋ぐ操作と打鍵はユーザーが行う（D-156）"
    - "Vim 用の確認は、素の英字が Sekka のローマ字になるため、ノーマルモードの指示を全て Alt 付きで打つ"

key-files:
  created:
    - .planning/phases/11-alt/11-D189-UAT.md
  modified: []

key-decisions:
  - "エディタは nvim v0.12.5（app.sh の PATH に vim は無い）で確かめた。CONTEXT の「Alacritty 上の Vim」を nvim に読み替えた"
  - "実機 UAT の確認表の期待値に誤りは見つからず、確認表の記載の訂正は不要だった"

requirements-completed: [TEST-05]

coverage:
  - id: D1
    description: "D-189 の6項目（V1 Alt+d Alt+d で dd、V2 3dd、V3 :w、V4 Alt+j のキーリピート、V5 確定表示中の Alt+d を Alacritty と gedit の両方、V6 gedit での登録 → 再変換）を、実 Hyprland に繋いだ隔離 fcitx5 で目視確認した"
    requirement: "TEST-05"
    verification:
      - kind: manual_procedural
        ref: ".planning/phases/11-alt/11-D189-UAT.md#確認表 (V1, V2, V3, V4, V5-A, V5-G, V6 全て ok)"
        status: pass
    human_judgment: true
    rationale: "Wayland の input-method-v2 の仮想キーボード経由の届き方、Alacritty 上の Vim の効き方、孤立した release とキーリピートの見た目は、実機でユーザーが目視するしかなく、隔離 DBus の E2E の緑は根拠にできない"

duration: "約 20 min（executor の作業のみ。ユーザーの打鍵の時間を除く）"
completed: 2026-10-01
status: complete
---

# Phase 11 Plan 05: D-189 実機 UAT Summary

**Alt 素通し（Alt を外した文字をテキストで確定）が、実 Hyprland 上の Alacritty（nvim）と gedit で D-189 の6項目すべて目視 ok。判定 PASS（TEST-05 クローズ）**

## Performance

- **Duration:** 約 20 min（executor の作業のみ）
- **Completed:** 2026-10-01
- **Tasks:** 3（Task 1 自動、Task 2 はユーザーの checkpoint、Task 3 自動）
- **Files modified:** 1（`11-D189-UAT.md` の新規作成のみ。製品コードは触っていない）

## 判定

**D-189 実機 UAT 判定: PASS**

| ID | 内容 | 結果 |
|----|------|------|
| V1 | Alacritty（nvim）`Alt+d` `Alt+d` で `dd` | ok |
| V2 | `Alt+3` `Alt+d` `Alt+d` で `3dd` | ok |
| V3 | `Alt+Shift+;` `Alt+w` のあと Alt を離して `Enter` で `:w` | ok |
| V4 | `Alt+j` 押しっぱなしでキーリピート | ok |
| V5-A | nvim 挿入モードで確定表示中（`Kanji C-j`）の `Alt+d` が「漢字d」 | ok |
| V5-G | gedit で同じく「漢字d」 | ok |
| V6 | gedit で単語登録 → 再変換で登録語が第1候補 | ok |

ng と対象外（ALT-01 の対象外）は無し。ユーザーの回答は「全部pass」のみ。

## 観察メモの要点（11-05 の output が申し送りを求めた点）

- Alt が外れていたか（A1）: 外れていた。V1 が ok で、nvim に `ESC d` は届かなかった。ただしこれは V1 の結果からの読み取りで、ユーザーから個別の観察の報告は無い
- 孤立した release とキーリピートの影響（A2）: 異常の報告なし（押していない文字、カーソルの余計な移動など）。V4 のキーリピートを含め全項目 ok。報告が無いことを「異常が無かった」の確認として扱っているが、ユーザー回答は「全部pass」のみで詳細は無い
- Hyprland の Alt 系のバインドの競合: 報告なし。全項目が Sekka に届いて ok なので、対象外にした項目は無い
- 実 fcitx5（home-manager の fcitx5-with-addons）は、検証後に orchestrator が稼働を確認しており、実サービスは復帰している

## Accomplishments

- D-189 の手順書と確認表（V1〜V6、V5 は Alacritty と gedit の2行）を、Phase 9 の `uat/` スクリプトをそのまま使う形で作った。安全規則は `10-D170-UAT.md` の箇条書きを隔離ディレクトリ `/tmp/sekka-uat-p11` で写した
- `workflow.build_command` でアドオンを作り直し（`sekka.so` 2026-10-01 22:22:18 +0900）、`setup.sh --reset` と `/tmp/sekka-uat-p11/vim-uat.txt`（`line 001`〜`line 100`）を用意した。start.sh / app.sh / stop.sh と systemctl は executor は一切実行していない（D-156）
- ユーザーが実 Hyprland で全項目を目視し ok。結果・観察メモ・判定行・環境を `11-D189-UAT.md` に記録した

## Task Commits

1. **Task 1: 手順書と確認表、ビルドの作り直し、隔離ディレクトリ・Vim 用ファイルの用意** - `5ef4c2c` (docs)
2. **Task 2: Alacritty（nvim）と gedit で V1〜V6 を打鍵（checkpoint:human-verify、ユーザー）** - コミットなし（ユーザーの目視。回答「全部pass」）
3. **Task 3: 結果・観察メモ・判定行・環境を確認表に記録** - `7fc8db9` (docs)

**Plan metadata:** 本 SUMMARY のコミット（docs: complete plan）

## Files Created/Modified

- `.planning/phases/11-alt/11-D189-UAT.md` - D-189 の6項目の実機 UAT の手順・確認表・観察メモ・判定（PASS）・環境の記録

リポジトリの外（追跡しない）: `/tmp/sekka-uat-p11/` の隔離ディレクトリと `vim-uat.txt`。

## 環境

- 取得日時: 2026-10-01 22:33:17
- HEAD: 5ef4c2c（Task 1 のコミット時点）
- `sekka.so`: 2026-10-01 22:22:18 +0900
- 隔離側の fcitx5: 5.1.16（`common.sh` の既定値）
- nvim v0.12.5 / alacritty 0.17.0 / gedit 50.0

## Decisions Made

- エディタは nvim で確かめた（`app.sh` の PATH に vim は無い）。nixvim の割り当てが既定と違う旨の報告は無く、読み替えは発生しなかった
- 確認表の期待値の訂正は不要だった

## Deviations from Plan

None - plan executed exactly as written.

## Auth Gates

None.

## Issues Encountered

None. ユーザーの回答が「全部pass」のみのため、観察メモの (a)(b)(c) は V1・V4 を含む全項目 ok からの読み取りと「報告なし」で埋めた（観察を創作していない）。

## Known Stubs

None（ドキュメントのみ。製品コードの変更なし）。

## Threat Flags

None（新しいネットワーク入口・認証経路なし。T-11-05-01〜04 の緩和は手順どおり：executor は setup.sh のみ実行、Hyprland の設定は読むだけ・書き換えなし）。

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Phase 11 の全5プランが完了（TEST-05 を含む）。次は Phase 11 の検証（`/gsd-verify-work 11`）
- milestone v1.3 を閉じるときに扱うこと: Phase 10 の VERIFICATION の `covered_files`（`capi.rs` / `sekka.cpp`）がこのフェーズで変わったので `stale` になる見込み（STATE.md の Blockers/Concerns）
- 実機で確かめる必要が残っている点は無い（D-189 の6項目は全て ok）

---
*Phase: 11-alt*
*Completed: 2026-10-01*

## Self-Check: PASSED

- FOUND: `.planning/phases/11-alt/11-D189-UAT.md`
- FOUND: commits `5ef4c2c`, `7fc8db9`
- 判定行は `D-189 実機 UAT 判定: PASS` のちょうど1行、確認表の全行が ok
