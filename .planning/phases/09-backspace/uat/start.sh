#!/usr/bin/env bash
# 隔離 fcitx5 を実 Hyprland（実 Wayland コンポジタ）に、ログ取得つきで起動する
# （D-155 / D-156 / COMMIT-04）。ユーザーが Task 2 で実行する。
#
# 実 fcitx5 が稼働中なら中止する（Wayland の input-method-v2 は1クライアント占有）。
# systemctl はここでは実行しない（案内の表示だけ）。
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=common.sh
source "$DIR/common.sh"

WAYLAND_DEBUG_FLAG=false
if [ "${1:-}" = "--wayland-debug" ]; then
  WAYLAND_DEBUG_FLAG=true
fi

OTHERS="$(running_fcitx5_pids)"
if [ -n "$OTHERS" ]; then
  echo "ABORT: fcitx5 が既に稼働中:$OTHERS" >&2
  echo "  Wayland の input-method-v2 は1クライアント占有。先に停止してください:" >&2
  echo "    systemctl --user stop app-org.fcitx.Fcitx5@autostart.service" >&2
  echo "  検証後の復帰:" >&2
  echo "    systemctl --user start app-org.fcitx.Fcitx5@autostart.service" >&2
  exit 1
fi

if [ ! -s "$ISO/dict/master.dict" ]; then
  echo "ERROR: $ISO/dict/master.dict が無い。setup.sh / build_command を先に実行してください" >&2
  exit 1
fi
if [ ! -f "$PREFIX/lib64/fcitx5/sekka.so" ]; then
  echo "ERROR: $PREFIX/lib64/fcitx5/sekka.so が無い。setup.sh / build_command を先に実行してください" >&2
  exit 1
fi
if [ ! -S "$WL" ]; then
  echo "ERROR: $WL がソケットではありません" >&2
  exit 1
fi

mkdir -p "$ISO/run" "$ISO/log"
chmod 700 "$ISO/run"

export HOME="$ISO/home"
export XDG_CONFIG_HOME="$HOME/.config"
export XDG_DATA_HOME="$HOME/.local/share"
export XDG_CACHE_HOME="$HOME/.cache"
export XDG_STATE_HOME="$HOME/.local/state"
export XDG_RUNTIME_DIR="$ISO/run"
export XDG_DATA_DIRS="$PREFIX/share:$FCITX/share:/run/current-system/sw/share"
export FCITX_ADDON_DIRS="$PREFIX/lib64/fcitx5:$FCITX/lib/fcitx5"
export LD_LIBRARY_PATH="$PREFIX/lib"
export WAYLAND_DISPLAY="$WL"
unset DISPLAY GTK_IM_MODULE QT_IM_MODULE XMODIFIERS DBUS_SESSION_BUS_ADDRESS || true

# 専用 dbus-daemon（servicedir なし = サービス自動起動なし。D-156）。
# PID はプロセス名検索ではなく --print-pid で取る。
dbus-daemon --config-file="$ISO/dbus.conf" --fork --print-address=3 --print-pid=4 \
  3>"$ISO/bus-address" 4>"$ISO/dbus.pid"
export DBUS_SESSION_BUS_ADDRESS
DBUS_SESSION_BUS_ADDRESS="$(cat "$ISO/bus-address")"

{
  echo "date: $(date '+%F %T.%6N')"
  echo "HEAD: $(git -C "$REPO" rev-parse HEAD)"
  echo "status (libsekka/fcitx5-sekka/e2e):"
  git -C "$REPO" status --porcelain -- libsekka fcitx5-sekka e2e
  echo "fcitx5 --version: $("$FCITX/bin/fcitx5" --version 2>&1 | head -1)"
  echo "sekka.so mtime: $(date -r "$PREFIX/lib64/fcitx5/sekka.so" '+%F %T')"
  echo "wayland-debug: $WAYLAND_DEBUG_FLAG"
} >"$ISO/log/session-header.txt"

FCITX_OPTS=(
  --ui=classicui
  --enable=sekka,keyboard,classicui,waylandim,wayland,dbusfrontend,dbus,notifications
  --disable=spell,kimpanel,xim,xcb,quickphrase,fcitx4frontend,virtualkeyboard,notificationitem,clipboard,ibusfrontend,imselector,unicode,emoji
  --verbose
  waylandim=5,key_trace=5
)

if [ "$WAYLAND_DEBUG_FLAG" = true ]; then
  export WAYLAND_DEBUG=1
else
  unset WAYLAND_DEBUG || true
fi

nohup "$FCITX/bin/fcitx5" "${FCITX_OPTS[@]}" >>"$ISO/log/fcitx5.txt" 2>&1 &
echo $! >"$ISO/fcitx5.pid"

sleep 2
FCITX5_PID="$(cat "$ISO/fcitx5.pid")"
if [ ! -e "/proc/$FCITX5_PID/exe" ]; then
  echo "ERROR: fcitx5 の起動に失敗しました。ログの末尾:" >&2
  tail -n 40 "$ISO/log/fcitx5.txt" >&2 || true
  exit 1
fi

echo "隔離 fcitx5 を起動しました (pid $FCITX5_PID)"
echo "DBUS_SESSION_BUS_ADDRESS=$DBUS_SESSION_BUS_ADDRESS"
