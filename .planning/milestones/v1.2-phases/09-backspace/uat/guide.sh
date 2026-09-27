#!/usr/bin/env bash
# D-155（48セルの実機観察）と D-156（14項目の修正後確認）を1つずつ案内し、
# 観察を TSV に記録する対話スクリプト（ユーザーが実行する）。
#
# usage: guide.sh d155|d156 <alacritty|gedit>
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=common.sh
source "$DIR/common.sh"

MODE="${1:-}"
APP_ARG="${2:-}"

case "$APP_ARG" in
  alacritty) APP_LETTER=A ;;
  gedit) APP_LETTER=G ;;
  *)
    echo "usage: guide.sh d155|d156 <alacritty|gedit>" >&2
    exit 1
    ;;
esac

mkdir -p "$ISO/log"

# セル/確認1件を案内し、開始・終了時刻と観察をTSVへ1行追記する。
# 引数: id, 準備, 打鍵列, 見る点, 出力先TSV, 観察の質問文
prompt_row() {
  local id="$1" prep="$2" keys="$3" watch="$4" tsv="$5" ask="$6"
  echo
  echo "=== $id ==="
  echo "準備: $prep"
  echo "打鍵列: $keys"
  echo "見る点: $watch"
  read -r -p "Enter で開始… " _
  local start
  start="$(date '+%F %T.%6N')"
  read -r -p "$ask" obs
  local end
  end="$(date '+%F %T.%6N')"
  printf '%s\t%s\t%s\t%s\n' "$id" "$start" "$end" "$obs" >>"$tsv"
}

if [ "$MODE" = "d155" ]; then
  TSV="$ISO/log/d155-${APP_ARG}-cells.tsv"
  for state in R C S; do
    for key in plus space enter esc tab right ctrl-b bs; do
      case "$key" in
        plus) keydisp="+（Shift+=）" ;;
        space) keydisp="Space" ;;
        enter) keydisp="Enter" ;;
        esc) keydisp="Esc" ;;
        tab) keydisp="Tab" ;;
        right) keydisp="→（右矢印）" ;;
        ctrl-b) keydisp="Ctrl+B（Ctrl を押しながら b）" ;;
        bs) keydisp="BackSpace" ;;
      esac
      case "$state" in
        R)
          keys="C t r l のあと $keydisp"
          expect="Ctrl"
          ;;
        C)
          keys="K a n j i C-j のあと $keydisp"
          expect="漢字"
          ;;
        S)
          keys="K a n j i C-j C-j のあと $keydisp"
          expect="漢字"
          ;;
      esac
      watch="確定文字列「$expect」がアプリに残ったか、キー（$keydisp）の効果が出たか"
      if [ "$state" = "S" ]; then
        case "$key" in
          space | enter | esc)
            watch="$watch （D-09の表のキー: 確定も転送もしない）"
            ;;
        esac
      fi
      cell_id="${APP_LETTER}-${state}-${key}"
      prompt_row "$cell_id" "アプリで Enter を1回押して新しい行にする" "$keys" "$watch" "$TSV" \
        "観察 (ok/lost/na/自由記述): "
    done
  done
  echo "d155: $APP_ARG の24セルを記録しました ($TSV)"
elif [ "$MODE" = "d156" ]; then
  TSV="$ISO/log/d156-${APP_ARG}-checks.tsv"
  prompt_check() {
    local id="$1" keys="$2" watch="$3"
    echo
    echo "=== $id ==="
    echo "準備: アプリで Enter を1回押して新しい行にする"
    echo "打鍵列: $keys"
    echo "見る点: $watch"
    read -r -p "Enter で開始… " _
    local start
    start="$(date '+%F %T.%6N')"
    read -r -p "結果 (ok/ng/skip): " result
    read -r -p "メモ (任意): " note
    local end
    end="$(date '+%F %T.%6N')"
    printf '%s\t%s\t%s\t%s\t%s\n' "$id" "$start" "$end" "$result" "$note" >>"$TSV"
  }
  prompt_check "D156-01" "C t r l +" "「Ctrl+」（COMMIT-01）"
  prompt_check "D156-02" "K a n j i C-j (" "「漢字(」"
  prompt_check "D156-03" "h e l l o Space" "「hello 」"
  prompt_check "D156-04" "K a n j i C-j C-j (" "候補ウインドウが閉じて「漢字(」"
  prompt_check "D156-05" "C t r l Enter" "「Ctrl」＋改行（COMMIT-02）"
  prompt_check "D156-06" "K a n j i C-j Enter" "「漢字」＋改行"
  prompt_check "D156-07" "K a n j i C-j Tab" "「漢字」＋Tab の効果"
  prompt_check "D156-08" "K a n j i C-j 右矢印" "「漢字」＋右矢印の効果"
  prompt_check "D156-09" "K a n j i C-j Esc" "「漢字」＋Esc の効果"
  prompt_check "D156-10" "K a n j i C-j Ctrl+B" "「漢字」＋Ctrl+B の効果"
  prompt_check "D156-11" "K a n j o C-j BS、続けて i C-j、続けて Enter" \
    "BS直後は preedit が「Kanj」でアプリには何も届かない。続けて i C-j で preedit「漢字」。Enter で「漢字」＋改行（COMMIT-03/D-160）"
  prompt_check "D156-12" "K a n j i C-j C-j BS、続けて i C-j" \
    "候補ウインドウが閉じて preedit「Kanj」、何も届かない。続けて i C-j で「漢字」（D-161）"
  prompt_check "D156-13" "k a C-j BS BS BS" \
    "1回目 preedit「k」、2回目 preedit が空、3回目でアプリの直前の1文字が消える（D-160 の長押し）"
  prompt_check "D156-14" "K a n j i C-j C-j Esc（q・C-g も）" \
    "選び直しが取り消され「漢字」の確定表示に戻る（D-161）"
  echo "d156: $APP_ARG の14項目を記録しました ($TSV)"
else
  echo "usage: guide.sh d155|d156 <alacritty|gedit>" >&2
  exit 1
fi
