---
status: complete
phase: 12-mru
source: [12-VERIFICATION.md, 12-06-PLAN.md]
started: 2026-10-03T00:21:56+09:00
updated: 2026-10-03T16:52:45+09:00
---

# Phase 12 実機 UAT（MRU 学習、TEST-05）

## 目的

MRU 学習（D-190〜D-199）を、隔離 fcitx5 の実際の候補ウインドウ（classicui）で目視で確かめる（TEST-05。`12-CONTEXT.md` の Claude's Discretion「実機確認の範囲」）。確かめるのは次の5点。

- v1.3 形式のユーザー辞書の順位が、起動時の一度きりの移行のあとも残る（D-195、M1）
- 1回選ぶだけで、その語が先頭に来る（D-190、M2）
- 登録した語が第1候補になる（D-194、M3）
- 移行や辞書のエラーを知らせる通知・ポップアップが出ない（D-199、M4）
- 再起動しても順位が変わらず、移行が繰り返されない（D-195 の一度きり、M5）

隔離 DBus の E2E（12-01〜12-04）は、第1候補と `dump` の中身までは固めた。classicui の候補ウインドウでの並びの見え方と、起動時に何も知らせないことは実機でしか見えない。隔離 DBus の E2E が緑であることを、見え方の根拠にしてはならない。

この UAT は必須ではない（Claude's Discretion）。利用者の実ユーザー辞書（`~/.local/share/fcitx5/sekka/user-dict.db`）と実デスクトップの fcitx5 の設定は使わない。UAT を行わないときは判定を `SKIPPED` にして理由を書く（TEST-05 は 12-01〜12-05 の単体テスト・隔離 E2E・3層ゲートで満たされている）。

## 安全規則

Phase 9 の `.planning/milestones/v1.2-phases/09-backspace/uat/README.md` の安全規則をそのまま守る。隔離ディレクトリだけ `/tmp/sekka-uat-p12` にする。

- 自前の dbus-daemon を、servicedir を持たない設定（`dbus.conf`）で起動する（`dbus-run-session` は使わない）
- HOME / XDG_CONFIG_HOME / XDG_DATA_HOME / XDG_CACHE_HOME / XDG_STATE_HOME / XDG_RUNTIME_DIR は隔離ディレクトリ `/tmp/sekka-uat-p12` に向ける。実 HOME の `~/.config/fcitx5` には一切書き込まない
- ユーザー辞書は v1.3 形式の fixture（`make-legacy-user-dict` 製）を `/tmp/sekka-uat-p12/home/.local/share/fcitx5/sekka/user-dict.db` に置く。利用者の実ユーザー辞書（`~/.local/share/fcitx5/sekka/user-dict.db`）には触れない。`sekka.conf` の `UserDictionaryPath` は隔離ディレクトリの中を指す
- `WAYLAND_DISPLAY` は実ソケットの絶対パス（例 `/run/user/1000/wayland-1`）で渡す
- 実 fcitx5 の稼働判定は `/proc/*/exe` の実体名（`fcitx5` / `.fcitx5-wrapped` / `fcitx5-wrapped`）で行う。`pgrep -x`（comm 完全一致）は使わない
- 検証アプリ（gedit）は隔離 fcitx5 の起動 **後** に `app.sh`（`env -i` で隔離環境変数だけを渡す）で起動する
- 実 fcitx5 は利用者が `systemctl --user stop/start app-org.fcitx.Fcitx5@autostart.service` で止め・戻す。セッションバスを一括で起こすコマンドは使わない
- executor（このファイルを作った Task 1）は、`setup.sh --reset`、fixture の作成、`dump` だけを実行し、ビルドを作り直して3層ゲートを通した。`start.sh` / `app.sh` / `stop.sh` と `systemctl` は実行していない（Task 2 でユーザーが行う）

## fixture（v1.3 形式のユーザー辞書）

`libsekka/examples/make-legacy-user-dict`（12-04）が、v1.3 のバイナリが書いた形（`frequency` を持ち `last_selected` を持たない JSON）でユーザー辞書を作る。既存のパスには書かず、終了コード 2 で終わる。

```bash
cd libsekka && cargo build --release --example make-legacy-user-dict --bin sekka-dict-tool
libsekka/target/release/examples/make-legacy-user-dict /tmp/sekka-uat-p12/home/.local/share/fcitx5/sekka/user-dict.db
```

中身: かんじ → 漢字（f=1）・幹事（f=5）、かんj → 感（f=2）。マスター辞書は `e2e/fixtures/learning-dict.skk`（かんじ → 漢字／幹事、かんj → 感、にほんご → 日本語）を `setup.sh` が `/tmp/sekka-uat-p12/dict/master.dict` に変換したもの。TriggerKey は Control+j（`C-j`）。

## 事前のダンプ

起動前に `sekka-dict-tool dump` を同じパスに2回実行した（`dump` は移行も書き換えもしない、D-197）。2回の出力は同一で、3列目は全行 0（v1.3 以前に書かれた要素は 0 と出す）。3行。

```
かんj	感	0
かんじ	漢字	0
かんじ	幹事	0
```

## 手順（ユーザーが行う。そのまま貼って実行できる）

リポジトリ直下（`/home/yuta/Documents/sekka-fcitx5`）で実行する。

1. 実 fcitx5 を止める:
   ```bash
   systemctl --user stop app-org.fcitx.Fcitx5@autostart.service
   ```
2. 隔離 fcitx5 を実 Hyprland に繋ぐ（実 fcitx5 が動いていると ABORT で止まる）:
   ```bash
   SEKKA_UAT_DIR=/tmp/sekka-uat-p12 bash .planning/milestones/v1.2-phases/09-backspace/uat/start.sh
   ```
3. 別の端末で gedit を開く:
   ```bash
   SEKKA_UAT_DIR=/tmp/sekka-uat-p12 bash .planning/milestones/v1.2-phases/09-backspace/uat/app.sh gedit
   ```
4. 開いた gedit で、確認表の M1 → M2 → M3 を順に行い、その間 M4（通知やポップアップが出ないか）を見ておく。
5. gedit を閉じて、隔離側を止める:
   ```bash
   SEKKA_UAT_DIR=/tmp/sekka-uat-p12 bash .planning/milestones/v1.2-phases/09-backspace/uat/stop.sh
   ```
6. もう一度 2 と 3 を行い（隔離 fcitx5 の再起動）、gedit で M5 を行う。
7. gedit を閉じて、隔離側を止める（5 と同じ `stop.sh`）。
8. 実 fcitx5 を戻す:
   ```bash
   systemctl --user start app-org.fcitx.Fcitx5@autostart.service
   ```

順番（M1 → M2 → M3、そのあと再起動して M5）を守る。M2 の選択（漢字を選ぶ）と M3 の登録（にほんご ← 漢字）が、ユーザー辞書の通し番号の順を変えるので、M1 は最初でなければ「v1.3 の順が移行で残る」を見られない。M5 は M1〜M3 を済ませた辞書を再起動して見るので、M3 より前には行えない。

### やり直すとき

辞書を v1.3 形式の最初の状態に戻したいときは、隔離 fcitx5 を止めて次を実行する（隔離ディレクトリごと消して作り直す。そのあと fixture を作り直す）:

```bash
SEKKA_UAT_DIR=/tmp/sekka-uat-p12 bash .planning/milestones/v1.2-phases/09-backspace/uat/setup.sh --reset
libsekka/target/release/examples/make-legacy-user-dict /tmp/sekka-uat-p12/home/.local/share/fcitx5/sekka/user-dict.db
```

## 確認表

列: ID / 打鍵 / 期待する結果 / 結果 / メモ。結果は `ok` / `ng` と一言。ng の場合はメモ列に見えたものを具体的に書く。M6 は executor が Task 3 で行う（ユーザーは何もしない）。

| ID | 打鍵 | 期待する結果 | 結果 | メモ |
|----|------|--------------|------|------|
| M1 | （LEARN-05 / D-195）gedit で `K a n j i C-j`、続けて `C-j` | 入力位置に「幹事」。候補ウインドウで 幹事 が 漢字 より上（v1.3 で 幹事 5回・漢字 1回の順が移行で残る） | ok | ユーザーの返答は「ok」のみ（個別の観察メモなし） |
| M2 | （LEARN-01 / D-190）候補ウインドウのまま `C-n`（漢字）→ `Enter`（確定表示）→ `Enter`（確定して改行）、続けて `K a n j i C-j` → `Enter` | 2回目の `C-j` で入力位置に「漢字」（1回の選択で 幹事 を追い越す）、`Enter` で確定して改行 | ok | ユーザーの返答は「ok」のみ（個別の観察メモなし） |
| M3 | （LEARN-04 / D-194）`N i h o n g o C-j C-r K a n j i C-j Enter`、続けて `N i h o n g o C-j` → `Enter` | 最初の列の Enter で「漢字」だけが確定する（下線の「にほんご」は残らない）。次の `N i h o n g o C-j` で入力位置に「漢字」（登録した語が第1候補）、`Enter` で確定して改行 | ok | ユーザーの返答は「ok」のみ（個別の観察メモなし） |
| M4 | （D-199）起動から M3 までを通して見る | 移行や辞書のエラーを知らせる通知・ポップアップが一度も出ない | ok | ユーザーの返答は「ok」のみ（個別の観察メモなし）。隔離 fcitx5 のログ `/tmp/sekka-uat-p12/log/fcitx5.txt` の `grep -ci migrat` は 0（executor が確認） |
| M5 | （D-195 の一度きり・永続化）再起動後の gedit で `K a n j i C-j` → `Esc`、`N i h o n g o C-j` → `Esc` | 入力位置がどちらも「漢字」 | ok | ユーザーの返答は「ok」のみ（個別の観察メモなし） |
| M6 | （LEARN-06 / D-197、executor が Task 3 で行う）最後の `stop.sh` のあとに `dump` を2回 | 2回とも同一、3列目が全行 1 以上、（かんじ, 漢字）> （かんじ, 幹事）、（にほんご, 漢字）の行がある | ok | 事後のダンプ参照。2回とも同一、3列目は全行 1 以上（2〜10）、（かんじ, 漢字）9 > （かんじ, 幹事）3、（にほんご, 漢字）10 の行あり |

## 観察メモ

候補ウインドウの並びで気づいたこと、起動の遅れの有無などを書く。

- ユーザーの返答は「ok」のみで、個別の観察メモ（候補ウインドウの並び、起動の遅れの有無など）は無い。M1〜M5 を ok として記録した（観察を補って書き足していない）。
- 隔離 fcitx5 は2回起動された（`session-header.txt` は 16:50 の2回目の起動の記録、`fcitx5.txt` の最終書き込みは 16:51）。UAT の後、隔離 fcitx5 は止まり、実デスクトップの fcitx5（`app-org.fcitx.Fcitx5@autostart.service`、HOME=/home/yuta）が動いていることを executor が `/proc/*/exe` で確認した。
- `grep -ci migrat /tmp/sekka-uat-p12/log/fcitx5.txt` は 0。

## 事後のダンプ

最後の `stop.sh` のあとに executor が `dump` を2回実行した（隔離 fcitx5 が動いていないことは `/proc/*/exe` の実体名で確認済み。動いていた fcitx5 は実デスクトップの 5.1.19 のみ）。2回の出力は同一で、4行、3列目は全行 1 以上。

```
かんj	感	2
かんじ	漢字	9
かんじ	幹事	3
にほんご	漢字	10
```

- 事前（3行、全て 0）と比べて、（かんじ, 漢字）が 9、（かんじ, 幹事）が 3 になり、漢字が幹事を追い越している（M2）
- （にほんご, 漢字）の行が増え、値 10 が全行で最大（M3 の登録が最後の操作）
- v1.3 の f=1,2,5 だった 3 要素は、起動時の一度きりの移行で f の昇順に通し番号 1〜3 になり（漢字 1・感 2・幹事 3）、その後の選択と登録で大きな値が付いた。3列目の「感 2」「幹事 3」は移行後の値のまま変わっていない（M5 の再起動で移行が繰り返されていない）

## 判定

12 MRU UAT 判定: PASS

M1〜M6 の全てが ok（M1〜M5 はユーザーの返答「ok」、M6 は executor の事後のダンプ、M4 のログ確認も 0 件）なので PASS。ng は無く、計画し直す項目は無い。

判定の基準: PASS は M1〜M6 の全てが ok、FAIL は1つでも ng。FAIL のときは `/gsd-plan-phase 12 --gaps` で計画し直し、ng の項目がどの決定（D-190〜D-199）に当たるかをここに書くこと。SKIPPED はユーザーが UAT を行わなかったとき（理由を書く。TEST-05 は 12-01〜12-05 の単体テスト・隔離 E2E・3層ゲートで満たされている）。

## 環境の記録

- 取得日時: 2026-10-03 16:52:13
- HEAD: ae84ed5（UAT の手順書を作った Task 1 のコミット）
- `sekka.so` の更新時刻（`.sekka-prefix/lib64/fcitx5/sekka.so`）: 2026-10-03 00:18:50 +0900
- 隔離側の fcitx5 の版: 5.1.16（`common.sh` の既定の store パス。`session-header.txt` の `fcitx5 --version`）
- gedit の版: gedit - Version 50.0
