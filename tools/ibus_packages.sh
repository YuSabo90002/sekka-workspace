#!/usr/bin/env bash
# ibus-sekka の deb・rpm を手元のコンテナで作り、新しいコンテナに入れて確かめる（公開しない道具）。
#
#   bash tools/ibus_packages.sh [<out-dir>]
#
# モノレポの根で走らせる。コンテナのエンジンは SEKKA_CONTAINER_ENGINE（docker か podman。
# 既定は docker、無ければ podman）。
#
# 1. 公開ミラーと同じ木（`git ls-files -co --exclude-standard ibus-sekka` で取った ibus-sekka/ の
#    中身だけ。ルートの .cargo/config.toml の [patch] は無い）を、リポジトリの外の一時の場所に作る。
# 2. ubuntu:26.04・fedora:44・fedora:45 のそれぞれで、新しいコンテナの中で
#    ibus-sekka/packaging/build-packages.sh を走らせてパッケージを作る。
# 3. できた各パッケージを、同じイメージの別の新しいコンテナで ibus-sekka/packaging/check-installed.sh
#    に通す（入れて、置き場所・0444・component の exec と icon・ibus が component を読むことを確かめる）。
#
# パッケージは <out-dir>（リポジトリの外に限る）に残す。<out-dir> を渡さないときは一時の場所に書き、
# 一覧を出した後に消す。どれかが落ちれば 0 以外で終わる。
set -euo pipefail

repo_root=$(git rev-parse --show-toplevel)
cd "$repo_root"
[ -f ibus-sekka/packaging/build-packages.sh ] || {
  echo "ibus_packages.sh: モノレポの根で走らせる" >&2
  exit 2
}
[ "$#" -le 1 ] || {
  echo "usage: bash tools/ibus_packages.sh [<out-dir>]" >&2
  exit 2
}

engine=${SEKKA_CONTAINER_ENGINE:-}
if [ -z "$engine" ]; then
  if command -v docker >/dev/null 2>&1; then
    engine=docker
  else
    engine=podman
  fi
fi
case "$engine" in
  docker | podman) ;;
  *)
    echo "ibus_packages.sh: SEKKA_CONTAINER_ENGINE は docker か podman（'$engine'）" >&2
    exit 2
    ;;
esac
command -v "$engine" >/dev/null 2>&1 || {
  echo "ibus_packages.sh: $engine が無い" >&2
  exit 1
}

images=(docker.io/library/ubuntu:26.04 docker.io/library/fedora:44 docker.io/library/fedora:45)

work=$(mktemp -d "${TMPDIR:-/tmp}/ibus-sekka-packages.XXXXXX")
keep_out=0
if [ "$#" -eq 1 ]; then
  mkdir -p "$1"
  out=$(cd "$1" && pwd)
  case "$out/" in
    "$repo_root"/*)
      echo "ibus_packages.sh: <out-dir> はリポジトリの外に置く（$out）" >&2
      rm -rf "$work"
      exit 2
      ;;
  esac
  keep_out=1
else
  out="$work/out"
  mkdir -p "$out"
fi

# コンテナの root が書いたファイルを手元の利用者に戻してから消す（rootless の podman では
# もともと利用者のもので、chown は要らないので失敗は無視する）。
cleanup() {
  "$engine" run --rm -v "$out:/out" "${images[0]}" chown -R "$(id -u):$(id -g)" /out \
    >/dev/null 2>&1 || true
  if [ "$keep_out" -eq 0 ]; then
    rm -rf "$work" 2>/dev/null || true
  else
    rm -rf "$work/mirror" 2>/dev/null || true
    rmdir "$work" 2>/dev/null || true
  fi
}
trap cleanup EXIT

# 1. ミラーの木。
mirror="$work/mirror"
mkdir -p "$mirror"
git ls-files -co --exclude-standard ibus-sekka | tar -cf - -T - | tar -x -C "$mirror"
if [ -e "$mirror/.cargo" ]; then
  echo "ibus_packages.sh: ミラーの木に .cargo がある" >&2
  exit 1
fi

for image in "${images[@]}"; do
  tag=${image##*/}
  tag=${tag/:/-}
  dest="$out/$tag"
  mkdir -p "$dest"

  # 2. 作る。
  echo "ibus_packages.sh: $image でパッケージを作る"
  "$engine" run --rm \
    -v "$mirror/ibus-sekka:/src:ro" -v "$dest:/out" -w /src \
    "$image" bash packaging/build-packages.sh /out

  mapfile -t built < <(find "$dest" -maxdepth 1 -type f \( -name '*.deb' -o -name '*.rpm' \))
  if [ "${#built[@]}" -ne 1 ]; then
    echo "ibus_packages.sh: $image でパッケージがちょうど1つでない: ${built[*]:-なし}" >&2
    exit 1
  fi

  # 3. 新しいコンテナで入れて確かめる。
  echo "ibus_packages.sh: $image で ${built[0]##*/} を入れて確かめる"
  "$engine" run --rm \
    -v "$mirror/ibus-sekka:/src:ro" -v "$dest:/out:ro" -w /src \
    "$image" bash packaging/check-installed.sh "/out/${built[0]##*/}"
done

echo "ibus_packages.sh: すべてのパッケージを作り、入れて確かめた:"
(cd "$out" && find . -type f \( -name '*.deb' -o -name '*.rpm' \) | sort | xargs sha256sum)
if [ "$keep_out" -eq 1 ]; then
  echo "ibus_packages.sh: パッケージは $out にある"
fi
