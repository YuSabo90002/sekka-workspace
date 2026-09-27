#!/usr/bin/env bash
# 隔離ディレクトリ（$ISO）を用意する（D-155/D-156 の準備。COMMIT-04）。
#
# executor が実行してよいのはこのスクリプトだけ（start.sh / app.sh / stop.sh /
# guide.sh は実コンポジタ・実 fcitx5 に触れるため、Task 2 でユーザーが実行する）。
# ISO の外には一切書かない。実 HOME の ~/.config/fcitx5 には触れない。
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=common.sh
source "$DIR/common.sh"

RESET=false
if [ "${1:-}" = "--reset" ]; then
  RESET=true
fi

if [ "$RESET" = true ] && [ -d "$ISO" ]; then
  rm -rf "$ISO"
fi

mkdir -p \
  "$ISO/run" \
  "$ISO/log" \
  "$ISO/dict" \
  "$ISO/home/.config/fcitx5/conf" \
  "$ISO/home/.local/share/fcitx5/sekka" \
  "$ISO/home/.local/state" \
  "$ISO/home/.cache"
chmod 700 "$ISO/run"

# 辞書を作る（e2e/conftest.py の learning_dict_db フィクスチャと同じ呼び方。
# e2e/conftest.py:382-409、e2e/fixtures/learning-dict.skk）。
(cd "$REPO/libsekka" && cargo build --release --bin sekka-dict-tool)
TOOL="$REPO/libsekka/target/release/sekka-dict-tool"
"$TOOL" convert "$REPO/e2e/fixtures/learning-dict.skk" --output "$ISO/dict/master.dict"

cat >"$ISO/home/.config/fcitx5/profile" <<'EOF'
[Groups/0]
# Group Name
Name=Default
# Layout
Default Layout=us
# Default Input Method
DefaultIM=sekka

[Groups/0/Items/0]
# Name
Name=sekka
# Layout
Layout=

[GroupOrder]
0=Default
EOF

cat >"$ISO/home/.config/fcitx5/conf/sekka.conf" <<EOF
DictionaryPath=$ISO/dict/master.dict
UserDictionaryPath=$ISO/home/.local/share/fcitx5/sekka/user-dict.db
[TriggerKey]
0=Control+j
EOF

cat >"$ISO/home/.config/fcitx5/conf/classicui.conf" <<'EOF'
Vertical Candidate List=True
Font="Noto Sans CJK JP 14"
MenuFont="Noto Sans CJK JP 12"
TrayFont="Noto Sans CJK JP 12"
Theme=default
EOF

cp "$DIR/dbus.conf" "$ISO/dbus.conf"

echo "setup.sh: 隔離ディレクトリを用意しました: $ISO"
