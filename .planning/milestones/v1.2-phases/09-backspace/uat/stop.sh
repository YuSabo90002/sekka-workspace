#!/usr/bin/env bash
# 隔離 fcitx5 と隔離 dbus-daemon を停止する（ユーザーが Task 2 で実行する）。
# systemctl は実行しない（実 fcitx5 を戻すコマンドの案内を表示するだけ）。
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=common.sh
source "$DIR/common.sh"

for f in fcitx5.pid dbus.pid; do
  if [ -f "$ISO/$f" ]; then
    PID="$(cat "$ISO/$f")"
    if [ -n "$PID" ]; then
      if kill "$PID" 2>/dev/null; then
        echo "killed $f: $PID"
      else
        echo "$f ($PID) は既に停止しています"
      fi
    fi
  fi
done

sleep 1

REMAINING="$(running_fcitx5_pids)"
ISO_REMAINING=""
for entry in $REMAINING; do
  case "$entry" in
    *"($FCITX"*) ISO_REMAINING="$ISO_REMAINING $entry" ;;
  esac
done

if [ -n "$ISO_REMAINING" ]; then
  echo "WARN: 隔離側の fcitx5 がまだ稼働中:$ISO_REMAINING" >&2
  echo "隔離側が止まったのを確かめてから、実 fcitx5 を戻してください:" >&2
  echo "  systemctl --user start app-org.fcitx.Fcitx5@autostart.service" >&2
  exit 1
fi

echo "隔離側の fcitx5 は停止しました"
echo "実 fcitx5 を戻すコマンド:"
echo "  systemctl --user start app-org.fcitx.Fcitx5@autostart.service"
