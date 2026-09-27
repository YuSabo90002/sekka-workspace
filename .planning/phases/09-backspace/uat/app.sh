#!/usr/bin/env bash
# 隔離 fcitx5 に接続する検証アプリを起動する（ユーザーが Task 2 で実行する）。
#
# 必ず隔離 fcitx5 の起動 *後* に実行すること（D-156）。先に起動していたウインドウは
# 実 fcitx5 停止 → 隔離 fcitx5 の seat 取得をまたぐため text-input-v3 の状態が壊れ、
# プリエディットは出るのに commit だけ落ちるという半分だけ動く壊れ方をする
# （memory `isolated-fcitx5-run`、2026-09-22 の実例）。
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=common.sh
source "$DIR/common.sh"

WAYLAND_DEBUG_FLAG=false
if [ "${1:-}" = "--wayland-debug" ]; then
  WAYLAND_DEBUG_FLAG=true
  shift
fi

if [ $# -lt 1 ]; then
  echo "usage: app.sh [--wayland-debug] <app> [args...]" >&2
  exit 1
fi
APP="$1"
shift

if [ ! -f "$ISO/bus-address" ] || [ ! -f "$ISO/fcitx5.pid" ]; then
  echo "ERROR: start.sh で隔離 fcitx5 を先に起動する。先に起動していたウインドウは commit だけ落ちる" >&2
  exit 1
fi

FCITX5_PID="$(cat "$ISO/fcitx5.pid")"
EXE="$(readlink -f "/proc/$FCITX5_PID/exe" 2>/dev/null || true)"
if [ "$EXE" != "$FCITX/bin/fcitx5" ]; then
  echo "ERROR: start.sh で隔離 fcitx5 を先に起動する。先に起動していたウインドウは commit だけ落ちる" >&2
  exit 1
fi

ENV_ARGS=(
  "HOME=$ISO/home"
  "XDG_CONFIG_HOME=$ISO/home/.config"
  "XDG_DATA_HOME=$ISO/home/.local/share"
  "XDG_CACHE_HOME=$ISO/home/.cache"
  "XDG_STATE_HOME=$ISO/home/.local/state"
  "XDG_RUNTIME_DIR=$ISO/run"
  "XDG_DATA_DIRS=$PREFIX/share:$FCITX/share:/run/current-system/sw/share"
  "FCITX_ADDON_DIRS=$PREFIX/lib64/fcitx5:$FCITX/lib/fcitx5"
  "DBUS_SESSION_BUS_ADDRESS=$(cat "$ISO/bus-address")"
  "WAYLAND_DISPLAY=$WL"
  "QT_QPA_PLATFORM=${QT_QPA_PLATFORM:-wayland}"
  "PATH=$FCITX/bin:/run/current-system/sw/bin:/etc/profiles/per-user/$(id -un)/bin"
  "LANG=ja_JP.UTF-8"
)

if [ "$WAYLAND_DEBUG_FLAG" = true ]; then
  ENV_ARGS+=("WAYLAND_DEBUG=1")
  exec env -i "${ENV_ARGS[@]}" "$APP" "$@" 2>"$ISO/log/$(basename "$APP")-wayland-debug.txt"
else
  exec env -i "${ENV_ARGS[@]}" "$APP" "$@"
fi
