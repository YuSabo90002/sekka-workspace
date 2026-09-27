# 実機 UAT 手順（COMMIT-04）

実デスクトップの fcitx5 設定を書き換えない手順（D-156）。手順A は D-155 の修正前ログ取得、手順B は D-156 の修正後確認に使う。

## 目的

COMMIT-04（「効果を実 Hyprland 上で目視確認する。実デスクトップの fcitx5 設定を書き換えない手順」）を満たすため、隔離した fcitx5 を実 Hyprland（実 Wayland コンポジタ）にだけ接続し、他のすべて（HOME・XDG_\*・セッションバス）は隔離したまま検証する。

隔離 DBus の E2E（`e2e/`）が緑であることを「直った」根拠にはしない（D-157）。この手順の実機確認が根拠になる。ヘッドレス sway などの自動 Wayland E2E（4層目）は作らない（D-157、Deferred）。

## 安全規則

- 自前の dbus-daemon を、servicedir を持たない設定（`dbus.conf`）で起動する。サービス自動起動が起きないため、`dbus-run-session` で実際に踏んだ「実環境の HOME を引き継いだ別の fcitx5 が実デスクトップに接続し `~/.config/fcitx5` を書き換えた」事故（2026-09-19）が起きない。
- HOME / XDG_CONFIG_HOME / XDG_DATA_HOME / XDG_CACHE_HOME / XDG_STATE_HOME / XDG_RUNTIME_DIR は専用の隔離ディレクトリ（既定 `/tmp/sekka-uat-p9`）に向ける。`~/.config/fcitx5`（実 HOME の設定）には一切書き込まない。
- `WAYLAND_DISPLAY` は実ソケットの絶対パス（例 `/run/user/1000/wayland-1`）で渡す。libwayland は絶対パスなら `XDG_RUNTIME_DIR` を参照しないため、`XDG_RUNTIME_DIR` を隔離したまま実ソケットに繋がる。
- fcitx5 の起動オプションは `--ui=classicui`（`--enable=sekka,keyboard,classicui,waylandim,wayland,dbusfrontend,dbus,notifications`）。
- 実 fcitx5 は利用者が `systemctl --user stop app-org.fcitx.Fcitx5@autostart.service` で止め、検証が終わったら `systemctl --user start app-org.fcitx.Fcitx5@autostart.service` で戻す。スクリプト自身は systemctl を実行しない（案内の表示だけ）。
- 稼働判定は `pgrep -x`（comm 完全一致）を使わない。home-manager / NixOS の fcitx5 はラッパー経由で起動するため実体名（comm）が `.fcitx5-wrapped` になり、`-x` では取りこぼす（2026-09-22 に実際に見逃した）。判定は `/proc/*/exe` の実体名（`fcitx5` / `.fcitx5-wrapped` / `fcitx5-wrapped`）で行う。
- 検証アプリは隔離 fcitx5 の起動 **後** に `app.sh`（`env -i` で隔離環境変数だけを渡す）で起動する。先に起動していたウインドウは text-input-v3 の状態が壊れ、commit だけ落ちる。
- D-156 が使用を禁止したセッションバス一括起動コマンド（`dbus-run-session`）は使わない。

## 手順A（D-155: 修正前の実機ログ取得）

修正前（`libsekka` / `fcitx5-sekka` / `e2e` が `9e01163` と同一）のアドオンで、確定と同時に押したキーの挙動を実機ログに取る。

1. `systemctl --user stop app-org.fcitx.Fcitx5@autostart.service` で実 fcitx5 を止める
2. `bash .planning/phases/09-backspace/uat/start.sh --wayland-debug` で隔離 fcitx5 をログ付きで起動する
3. 別の端末で `bash .planning/phases/09-backspace/uat/app.sh --wayland-debug alacritty` を実行し、開いた Alacritty の中で `cat` を起動しておく（Enter で行が確定し、矢印・Esc・Ctrl 系は `^[` などのエスケープシーケンスとして見える）
4. さらに別の端末で `bash .planning/phases/09-backspace/uat/guide.sh d155 alacritty` を実行し、24セルの案内に沿って打鍵と観察を記録する
5. Alacritty を閉じ、`bash .planning/phases/09-backspace/uat/app.sh --wayland-debug gedit` と `bash .planning/phases/09-backspace/uat/guide.sh d155 gedit` を実行する
6. `bash .planning/phases/09-backspace/uat/stop.sh` で隔離側を止める
7. `systemctl --user start app-org.fcitx.Fcitx5@autostart.service` で実 fcitx5 を戻す

## 手順B（D-156: 修正後の確認）

修正を入れたビルドで同じ流れを繰り返す。`--wayland-debug` は必須ではない（ログではなく目視確認が目的）。

1. `systemctl --user stop app-org.fcitx.Fcitx5@autostart.service`
2. `bash .planning/phases/09-backspace/uat/start.sh`
3. `bash .planning/phases/09-backspace/uat/app.sh alacritty` → `bash .planning/phases/09-backspace/uat/guide.sh d156 alacritty`
4. `bash .planning/phases/09-backspace/uat/app.sh gedit` → `bash .planning/phases/09-backspace/uat/guide.sh d156 gedit`
5. `bash .planning/phases/09-backspace/uat/stop.sh`
6. `systemctl --user start app-org.fcitx.Fcitx5@autostart.service`

## ログの読み方

ログの置き場所は `$ISO/log/`（既定 `/tmp/sekka-uat-p9/log/`）。

- `fcitx5.txt`: fcitx5 自身の `--verbose waylandim=5,key_trace=5` と（`--wayland-debug` 時）`WAYLAND_DEBUG=1` の出力。grep する語: `zwp_input_method_v2`、`zwp_virtual_keyboard_v1`、`waylandim`、key_trace の行（受けたキーイベント）
- `<app>-wayland-debug.txt`: アプリ側の `WAYLAND_DEBUG=1`。grep する語: `zwp_text_input_v3`（`preedit_string` / `commit_string` / `done`）、`wl_keyboard`（`key` / `enter` / `leave` / `modifiers`）
- `d155-<app>-cells.tsv` / `d156-<app>-checks.tsv`: `guide.sh` が記録した観察。時刻はログと突き合わせられる `date '+%F %T.%6N'` 形式
- `session-header.txt`: 取得日時、HEAD、`libsekka`/`fcitx5-sekka`/`e2e` の作業ツリー状態、fcitx5 のバージョン、`sekka.so` の更新時刻

## 版の注記

隔離側の fcitx5 は **5.1.16**（`/nix/store/d17c4m029sddinzj9768k6ghdqdxlkss-fcitx5-5.1.16`）、実デスクトップは **5.1.19** が常駐している。`src/frontend/waylandim/` は両版で差分なしと推定されるが、これは WebFetch 要約経由の確認であり未確定（09-RESEARCH.md Assumptions Log A2、LOW〜MEDIUM confidence）。この手順で確かめるのは、5.1.16 の waylandim と実 Hyprland の組み合わせでの挙動である。
