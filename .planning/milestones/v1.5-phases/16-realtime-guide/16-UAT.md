---
status: complete
phase: 16-realtime-guide
source: [16-01-SUMMARY.md, 16-02-SUMMARY.md, 16-03-SUMMARY.md, 16-04-PLAN.md]
started: 2026-10-12T00:46:07+09:00
updated: 2026-10-12T10:40:15+09:00
---

# Phase 16 実機 UAT（リアルタイムガイド、TEST-08）

## 目的

リアルタイムガイド（D-229〜D-232）を、隔離 fcitx5 の実際のポップアップ（classicui）で目視で確かめる（TEST-08）。隔離 DBus の E2E が緑であることを、見え方の根拠にしてはならない。確かめるのは次の点。

- 候補も panel の preedit も無く auxUp だけのポップアップが、実際に描かれるか（研究 Open Questions 1 / A7）。M2
- 最後の Ctrl-J から30秒の時点で、キーを打たなくてもガイドが消えるか（D-229）。M4
- 単語登録中に30秒が切れても、登録の表示が崩れないか（D-229・D-170）。M8
- 起動直後・変換中・選び直し中・Ctrl-G 後・フォーカス移動後にガイドが出ないこと（GUIDE-02・GUIDE-03・GUIDE-04、D-14・D-231・D-232）。M1・M3・M5・M6
- `/` の後ろだけについてガイドが出ること（D-232・Phase 15）。M7

この UAT は要件 TEST-08 に含まれる（目視 UAT を要件に含む）。行わないときは判定を SKIPPED にして理由を書くが、その場合 TEST-08 は満たされない。

## 安全規則

Phase 9 の `.planning/milestones/v1.2-phases/09-backspace/uat/README.md` の安全規則をそのまま守る。隔離ディレクトリだけ `/tmp/sekka-uat-p16` にする。

- 自前の dbus-daemon を、servicedir を持たない設定（`dbus.conf`）で起動する。セッションバスを一括で起こすコマンドは使わない
- HOME / XDG_CONFIG_HOME / XDG_DATA_HOME / XDG_CACHE_HOME / XDG_STATE_HOME / XDG_RUNTIME_DIR は隔離ディレクトリ `/tmp/sekka-uat-p16` に向ける。実 HOME の `~/.config/fcitx5` には一切書き込まない
- `WAYLAND_DISPLAY` は実ソケットの絶対パス（例 `/run/user/1000/wayland-1`）で渡す
- 実 fcitx5 の稼働判定は `/proc/*/exe` の実体名（`fcitx5` / `.fcitx5-wrapped` / `fcitx5-wrapped`）で行う。`pgrep -x`（comm 完全一致）は使わない
- 検証アプリ（gedit）は隔離 fcitx5 の起動 **後** に `app.sh`（`env -i` で隔離環境変数だけを渡す）で起動する
- 実 fcitx5 は利用者が `systemctl --user stop/start app-org.fcitx.Fcitx5@autostart.service` で止め・戻す
- executor（このファイルを作った Task 1）は、`setup.sh --reset` と3層ゲートだけを実行した。`start.sh` / `app.sh` / `stop.sh` と `systemctl` は実行していない（利用者が行う）
- マスター辞書は `e2e/fixtures/learning-dict.skk`（かんじ → 漢字／幹事、かんj → 感、にほんご → 日本語）を `setup.sh` が `/tmp/sekka-uat-p16/dict/master.dict` に変換したもの（にほんご → 日本語）。TriggerKey は Control+j（`C-j`）。ユーザー辞書は空から始まる

## 手順（ユーザーが行う。そのまま貼って実行できる）

リポジトリ直下（`/home/yuta/Documents/sekka-fcitx5`）で実行する。

1. 実 fcitx5 を止める:
   ```bash
   systemctl --user stop app-org.fcitx.Fcitx5@autostart.service
   ```
2. 隔離 fcitx5 を実 Hyprland に繋ぐ（実 fcitx5 が動いていると ABORT で止まる）:
   ```bash
   SEKKA_UAT_DIR=/tmp/sekka-uat-p16 bash .planning/milestones/v1.2-phases/09-backspace/uat/start.sh
   ```
3. 別の端末で gedit を開く:
   ```bash
   SEKKA_UAT_DIR=/tmp/sekka-uat-p16 bash .planning/milestones/v1.2-phases/09-backspace/uat/app.sh gedit
   ```
4. 開いた gedit で、確認表の M1 → M8 を順に行う（前の行の状態から続ける）。**M4 と M8 は時計を見ながら、30秒以上キーを打たずに待つ。**
5. gedit を閉じて、隔離側を止める:
   ```bash
   SEKKA_UAT_DIR=/tmp/sekka-uat-p16 bash .planning/milestones/v1.2-phases/09-backspace/uat/stop.sh
   ```
6. 実 fcitx5 を戻す:
   ```bash
   systemctl --user start app-org.fcitx.Fcitx5@autostart.service
   ```

### やり直すとき

隔離 fcitx5 を止めて次を実行する（隔離ディレクトリごと消して作り直す）:

```bash
SEKKA_UAT_DIR=/tmp/sekka-uat-p16 bash .planning/milestones/v1.2-phases/09-backspace/uat/setup.sh --reset
```

## 確認表

列: ID / 打鍵 / 期待する結果 / 結果 / メモ。結果は `ok` / `ng` と一言。ng の場合はメモ列に見えたものを具体的に書く。ポップアップの1行目とは、入力位置の近くに出る小さなポップアップ（classicui）の最上段のこと。

| ID | 打鍵 | 期待する結果 | 結果 | メモ |
|----|------|--------------|------|------|
| M1 | （GUIDE-02、起動直後）gedit で `N i h o n g o`（Ctrl-J をまだ一度も押していない） | 入力位置に下線の `Nihongo`。ポップアップに `[…]` が出ない | ok | 特記事項なし（ユーザー申告） |
| M2 | （GUIDE-01）続けて `C-j`（入力位置が「日本語」）→ `N i h o n g o` | `N` で「日本語」が確定し、打つたびにポップアップの1行目の `[…]` が変わって、最後に `[日本語]`。入力位置は下線の `Nihongo`（候補も panel の preedit も無い auxUp だけのポップアップが出ること） | ok | 特記事項なし（ユーザー申告） |
| M3 | （GUIDE-04 / D-232）続けて `C-j`（変換）→ `C-j`（選び直し） | 入力位置が「日本語」の間も、候補ウインドウが出ている間も、`[…]` が出ない | ok | 特記事項なし（ユーザー申告） |
| M4 | （GUIDE-02 / D-229 / D-231）`Esc`（選び直しを取り消す）→ `n i h` → 何も打たずに待つ → `o` | `Esc` の後も `n i h` で `[…]` が出る（Esc では止まらない）。最後の `C-j` から30秒の時点で、キーを打たなくても `[…]` が消える。その後の `o` でも出ない | ok | 特記事項なし（ユーザー申告） |
| M5 | （GUIDE-03 / D-231）`C-j`（変換）→ `N i h` → `C-g` → `o n g o` | `N i h` で `[…]` が出る。`C-g` で `Nih` がそのまま確定し（従来どおり）`[…]` が消える。続けて打っても `[…]` が出ない | ok | 特記事項なし（ユーザー申告） |
| M6 | （GUIDE-03 / D-14）`C-j`（変換）→ `N i h` → 別のウインドウをクリックしてから gedit をクリックして戻る → `o` | 戻った後に打っても `[…]` が出ない | ok | 特記事項なし（ユーザー申告） |
| M7 | （GUIDE-04 / D-232、Phase 15 の `/`）`C-j`（変換）→ `L i n u x / N i h o n g o` | `/` で「Linux」が確定し、`/` だけのときは `[…]` が出ない。後ろを打つと `/` の後ろについてだけ `[…]` が出て、最後に `[日本語]` | ok | 特記事項なし（ユーザー申告） |
| M8 | （GUIDE-04 / D-229 / D-170）続けて `C-j`（入力位置が「日本語」）→ `C-r`（単語登録）→ `K a n j i` → 何も打たずに30秒以上待つ → `C-g`（登録を取り消す）→ `Esc` | 登録中はポップアップが `登録 ` のままで `[…]` が出ない。30秒たっても登録の表示（入力位置の下線の「にほんご」、ポップアップの `登録 ` と `Kanji`）が崩れない。`C-g` で登録を抜ける | ok | 特記事項なし（ユーザー申告） |

## 観察メモ

ポップアップの位置・見た目、消える瞬間のちらつきなど、気づいたことを書く。

- ユーザーの返答（2026-10-12、原文のまま）: 「M1〜M8 全部 ok、stop.sh で実 fcitx5 戻した」。ng はなく、個別の観察メモの申告もなかった。特記事項なし（ユーザー申告）。
- M2 は確認表の期待（候補も panel の preedit も無い auxUp だけのポップアップが出て、打つたびに `[…]` が変わる）の全体について ok の返答。研究 A7 / Open Questions 1 は実機で確かめられた。
- M4（最後の Ctrl-J から30秒の時点で打鍵なしに消える）と M8（単語登録中に30秒が切れても登録の表示が崩れない）はユーザーの目視で ok。E2E では M8 を見ていない（D-233 により実時間で待つ E2E は1本）ので、M8 の根拠はこの目視だけ。
- ユーザーは gedit で行い、最後に `stop.sh` を実行して実 fcitx5 を戻したと返答した。記録者（Task 3）が `/proc/*/exe` の実体名で確かめた結果（2026-10-12 10:40）: 隔離側の fcitx5 は動いていない（`/tmp/sekka-uat-p16/fcitx5.pid` の PID 742068 は存在しない）。動いている fcitx5 は実デスクトップのもの1つだけ（PID 744286、`HOME=/home/yuta`、`fcitx5-5.1.19`）。
- 研究 A2（Ctrl+Alt+G・Ctrl+Super+G が窓を閉じないこと）はこの UAT の確認表に含まれず、ユーザーの返答にもない。未確認のまま（16-04 の SUMMARY から VERIFICATION へ申し送り）。
- 隔離側のログ `/tmp/sekka-uat-p16/log/fcitx5.txt`（193360 バイト、最終更新 10:39）の `grep -c ERROR` は 0。タイマーの発火や IC の破棄に関係するエラーは出ていない。
- 隔離側の起動時の記録（`/tmp/sekka-uat-p16/log/session-header.txt`、`start.sh` が書いたもの）: 日時 2026-10-12 10:35:48、HEAD `b0e16760d99ad1bf7129eee471e43abc003edfe3`、`fcitx5 --version` 5.1.16、`sekka.so` の更新時刻 2026-10-12 00:42:53。

## 判定

16 リアルタイムガイド UAT 判定: PASS

判定の基準: PASS は M1〜M8 の全てが ok、FAIL は1つでも ng。FAIL のときは `/gsd-plan-phase 16 --gaps` で計画し直し、ng の項目がどの決定（D-229〜D-232）に当たるかをここに書くこと。M2 で auxUp だけのポップアップが出ないときは、Out of Scope の「候補窓や preedit に出す」へは戻れないので、設計の見直しとしてユーザー判断にする。SKIPPED はユーザーが UAT を行わなかったとき（理由を書く。TEST-08 は目視 UAT を要件に含むので満たされない）。

## 環境の記録

- 取得日時: 2026-10-12 10:40:15
- HEAD: b0e1676（Task 1 の手順書のコミット。`libsekka/`・`e2e/`・`fcitx5-sekka/` は 16-03 の成果物 57e3276 から無変更）
- `sekka.so` の更新時刻（`.sekka-prefix/lib64/fcitx5/sekka.so`）: 2026-10-12 00:42:53.000000000 +0900
- 隔離側の fcitx5 の版: 5.1.16（`common.sh` の既定の store パス `/nix/store/d17c4m029sddinzj9768k6ghdqdxlkss-fcitx5-5.1.16`。`session-header.txt` の `fcitx5 --version` も 5.1.16）
- gedit の版: gedit - Version 50.0
- 隔離ディレクトリ: `SEKKA_UAT_DIR=/tmp/sekka-uat-p16`（マスター辞書は learning-dict、TriggerKey は Control+j）
- 実施者・環境: ユーザーが実 Hyprland に繋いだ隔離 fcitx5 の gedit で実施（2026-10-12）
