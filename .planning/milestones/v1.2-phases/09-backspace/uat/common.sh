#!/usr/bin/env bash
# uat/ 配下の各スクリプトが共有する設定・関数（source 専用。単体では実行しない）。
#
# D-156 の安全規則: 実 fcitx5 の稼働判定は comm 完全一致（`pgrep -x`）ではなく
# `/proc/*/exe` の実体名で行う。home-manager / NixOS の fcitx5 はラッパー経由で
# 起動するため comm が `.fcitx5-wrapped` になり、`-x`（comm 完全一致）では
# 取りこぼす（memory `isolated-fcitx5-run`、2026-09-22 に実際に踏んだ）。

REAL_HOME="$HOME"
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && git rev-parse --show-toplevel)"
PREFIX="$REPO/.sekka-prefix"

# 隔離ディレクトリ。既定値は既存の /tmp/sekka-uat と別にし、過去の隔離環境を壊さない。
ISO="${SEKKA_UAT_DIR:-/tmp/sekka-uat-p9}"
case "$ISO" in
  /tmp/*) : ;;
  *)
    echo "ERROR: SEKKA_UAT_DIR は /tmp 配下の絶対パスにしてください: $ISO" >&2
    exit 1
    ;;
esac
case "$ISO" in
  "$REAL_HOME"|"$REAL_HOME"/*)
    echo "ERROR: SEKKA_UAT_DIR は実 HOME の外にしてください: $ISO" >&2
    exit 1
    ;;
esac

# 隔離 fcitx5 本体（実 fcitx5 とはバージョンが異なる。5.1.16 隔離 / 5.1.19 実デスクトップ）。
FCITX="${SEKKA_UAT_FCITX:-/nix/store/d17c4m029sddinzj9768k6ghdqdxlkss-fcitx5-5.1.16}"
if [ ! -x "$FCITX/bin/fcitx5" ]; then
  echo "ERROR: $FCITX/bin/fcitx5 が実行できません" >&2
  exit 1
fi

# 実 Wayland ソケットの絶対パス（D-156: libwayland は絶対パスなら XDG_RUNTIME_DIR を見ない）。
# ソケットとして存在するかどうかの確認は start.sh / app.sh で行う（setup.sh は Wayland を使わない）。
WL="${SEKKA_UAT_WAYLAND_DISPLAY:-/run/user/$(id -u)/wayland-1}"
case "$WL" in
  /*) : ;;
  *)
    echo "ERROR: SEKKA_UAT_WAYLAND_DISPLAY は絶対パスにしてください: $WL" >&2
    exit 1
    ;;
esac

# 稼働中の fcitx5（実体パスの basename が fcitx5 / .fcitx5-wrapped / fcitx5-wrapped の
# もの）を "PID(実体パス)" の形で空白区切りに出す。自分自身の PID は飛ばす。
running_fcitx5_pids() {
  local out=""
  local d pid exe
  for d in /proc/[0-9]*; do
    pid=${d#/proc/}
    [ "$pid" = "$$" ] && continue
    exe=$(readlink -f "$d/exe" 2>/dev/null) || continue
    case "${exe##*/}" in
      fcitx5 | .fcitx5-wrapped | fcitx5-wrapped)
        out="$out $pid($exe)"
        ;;
    esac
  done
  echo "${out# }"
}
