#!/usr/bin/env bash
# Build and check the distribution packages of libsekka and fcitx5-sekka (.deb for Ubuntu
# 26.04, .rpm for Fedora 44 and 45) in containers, from the monorepo root on the host.
#
#   bash .github/ci/packages.sh
#
# Uses podman (docker when podman is missing). Steps:
#   (0) Both packaging/build-packages.sh refuse to run on the host (outside a disposable
#       container) and on an unsupported release, without installing anything.
#   (1) For each of ubuntu:26.04, fedora:44 and fedora:45, build the libsekka package and the
#       fcitx5-sekka package (the latter from the monorepo's libsekka/), each in its own fresh
#       container. The source tree is mounted read-only.
#   (2) Install both packages into another fresh container of the same image and check:
#       `pkg-config --modversion sekka` prints the Cargo.toml version, sekka-dict-tool converts
#       a dictionary, sekka.so in the addon dir resolves every library (libsekka.so.0.21
#       included), master-dict.db is 0444, LICENSE.dictionary is installed and each installed
#       package carries its release (<version>-1~ubuntu26.04 / <version>-1.fc<NN>).
# The .deb file names use a dot instead of the release's tilde (GitHub renames a tilde in a
# release asset to a dot); no package file name may contain a tilde.
# The packages are written into a temporary directory outside the repository, listed at the
# end. Exits non-zero when any step fails.
set -euo pipefail

repo_root=$(pwd)
if [ ! -f "$repo_root/libsekka/packaging/build-packages.sh" ] ||
  [ ! -f "$repo_root/fcitx5-sekka/packaging/build-packages.sh" ]; then
  echo "packages.sh: run from the monorepo root" >&2
  exit 1
fi

images=(ubuntu:26.04 fedora:44 fedora:45)

if command -v podman >/dev/null 2>&1; then
  engine=podman
elif command -v docker >/dev/null 2>&1; then
  engine=docker
else
  echo "packages.sh: neither podman nor docker is available" >&2
  exit 1
fi

# The versions the packages must carry, read from the sources (never written here).
lib_version=$(awk '
  /^\[/ { in_pkg = ($0 == "[package]") }
  in_pkg && /^version[[:space:]]*=/ { gsub(/.*=[[:space:]]*"|".*/, ""); print; exit }
' libsekka/Cargo.toml)
addon_version=$(sed -n 's/^project(fcitx5-sekka VERSION \([0-9][0-9.]*\).*/\1/p' \
  fcitx5-sekka/CMakeLists.txt)
if [ -z "$lib_version" ] || [ -z "$addon_version" ]; then
  echo "packages.sh: could not read the versions from Cargo.toml / CMakeLists.txt" >&2
  exit 1
fi

out_root=$(mktemp -d "${TMPDIR:-/tmp}/sekka-packages.XXXXXX")
echo "packages.sh: $engine, libsekka $lib_version, fcitx5-sekka $addon_version, output in $out_root"

failures=()
fail() {
  echo "packages.sh: FAIL: $*" >&2
  failures+=("$*")
}

# Fully qualified names, so that podman does not prompt for a registry.
qualified() {
  case "$1" in
    */*) echo "$1" ;;
    *) echo "docker.io/library/$1" ;;
  esac
}

# Run a command in a fresh container of an image, with the repository mounted read-only at
# /src and an output directory at /out.
in_container() {
  local image=$1 out=$2
  shift 2
  "$engine" run --rm --security-opt label=disable \
    -v "$repo_root:/src:ro" -v "$out:/out" -w /src \
    "$(qualified "$image")" "$@"
}

# (0) Refusals. On the host, as this (non-root, non-container) user.
host_out="$out_root/host-refusal"
mkdir -p "$host_out"
for script in libsekka fcitx5-sekka; do
  if [ "$script" = libsekka ]; then
    args=("$host_out")
  else
    args=("$repo_root/libsekka" "$host_out")
  fi
  if (cd "$repo_root/$script" && env -u GITHUB_ACTIONS bash packaging/build-packages.sh "${args[@]}") \
    >"$out_root/host-$script.log" 2>&1; then
    fail "$script/packaging/build-packages.sh succeeded on the host"
  elif [ -n "$(ls -A "$host_out")" ]; then
    fail "$script/packaging/build-packages.sh wrote into $host_out on the host"
  else
    echo "packages.sh: ok: $script refuses to run on the host ($(tail -n 1 "$out_root/host-$script.log"))"
  fi
done

# In a container whose /etc/os-release names an unsupported release (Ubuntu 24.04, whose
# fcitx5 is too old): both scripts must stop before installing anything (curl stays absent).
unsupported_out="$out_root/unsupported-refusal"
mkdir -p "$unsupported_out"
printf 'ID=ubuntu\nVERSION_ID="24.04"\n' >"$out_root/os-release.unsupported"
# shellcheck disable=SC2016 # expanded in the container
if "$engine" run --rm --security-opt label=disable \
  -v "$repo_root:/src:ro" -v "$unsupported_out:/out" \
  -v "$out_root/os-release.unsupported:/etc/os-release:ro" \
  "$(qualified ubuntu:26.04)" bash -c '
    rc=0
    if (cd /src/libsekka && bash packaging/build-packages.sh /out); then rc=1; fi
    if (cd /src/fcitx5-sekka && bash packaging/build-packages.sh /src/libsekka /out); then rc=1; fi
    if command -v curl >/dev/null; then echo "curl got installed" >&2; rc=1; fi
    if [ -n "$(ls -A /out)" ]; then echo "/out is not empty" >&2; rc=1; fi
    exit $rc'; then
  echo "packages.sh: ok: both scripts refuse an unsupported release"
else
  fail "build-packages.sh did not refuse an unsupported release cleanly"
fi

# The checks run in the fresh container that has both packages installed.
# shellcheck disable=SC2016 # expanded in the container
check_script='
set -u
. /etc/os-release
expect_version=$1
addon_dir=$2
addon_version=$3
rc=0
check() { if "$@"; then echo "check ok: $*"; else echo "check FAILED: $*" >&2; rc=1; fi; }
if [ "$ID" = ubuntu ]; then
  export DEBIAN_FRONTEND=noninteractive
  # The ubuntu image is minimized: dpkg drops /usr/share/doc/* (and translations) on
  # install. Undo that, so the installed files are those of a regular Ubuntu system.
  rm -f /etc/dpkg/dpkg.cfg.d/excludes
  apt-get update -q >/dev/null
  apt-get install -y -q /out/libsekka_*.deb /out/fcitx5-sekka_*.deb pkg-config || exit 1
else
  dnf install -y -q /out/libsekka-*.rpm /out/fcitx5-sekka-*.rpm pkgconf-pkg-config || exit 1
fi
if [ "$ID" = ubuntu ]; then
  release="1~ubuntu$VERSION_ID"
  check [ "$(dpkg-query -W -f="\${Version}" libsekka)" = "$expect_version-$release" ]
  check [ "$(dpkg-query -W -f="\${Version}" fcitx5-sekka)" = "$addon_version-$release" ]
else
  release="1.fc$VERSION_ID"
  check [ "$(rpm -q --qf "%{VERSION}-%{RELEASE}" libsekka)" = "$expect_version-$release" ]
  check [ "$(rpm -q --qf "%{VERSION}-%{RELEASE}" fcitx5-sekka)" = "$addon_version-$release" ]
fi
modversion=$(pkg-config --modversion sekka)
check [ "$modversion" = "$expect_version" ]
printf ";; okuri-ari entries.\n;; okuri-nasi entries.\nかんじ /漢字/\n" >/tmp/tiny.dic
check sekka-dict-tool convert /tmp/tiny.dic --output /tmp/tiny.db
check test -s /tmp/tiny.db
check test -f "$addon_dir/sekka.so"
ldd_out=$(ldd "$addon_dir/sekka.so")
echo "$ldd_out"
check grep -q "libsekka.so.0.21 => /" <<<"$ldd_out"
if grep -q "not found" <<<"$ldd_out"; then
  echo "check FAILED: sekka.so has unresolved libraries" >&2
  rc=1
else
  echo "check ok: every library of sekka.so resolves"
fi
check [ "$(stat -c %a /usr/share/fcitx5/sekka/master-dict.db)" = 444 ]
check test -s /usr/share/doc/fcitx5-sekka/LICENSE.dictionary
exit $rc
'

# (1) and (2) for each image.
for image in "${images[@]}"; do
  tag=${image//:/-}
  out="$out_root/$tag"
  mkdir -p "$out"
  case "$image" in
    ubuntu:26.04)
      lib_pkg="libsekka_${lib_version}-1.ubuntu26.04_amd64.deb"
      addon_pkg="fcitx5-sekka_${addon_version}-1.ubuntu26.04_amd64.deb"
      addon_dir=/usr/lib/x86_64-linux-gnu/fcitx5
      ;;
    fedora:*)
      nn=${image#fedora:}
      lib_pkg="libsekka-${lib_version}-1.fc${nn}.x86_64.rpm"
      addon_pkg="fcitx5-sekka-${addon_version}-1.fc${nn}.x86_64.rpm"
      addon_dir=/usr/lib64/fcitx5
      ;;
  esac

  echo "packages.sh: === $image: building libsekka"
  if ! in_container "$image" "$out" bash -c 'cd /src/libsekka && bash packaging/build-packages.sh /out'; then
    fail "$image: libsekka build-packages.sh failed"
    continue
  fi
  echo "packages.sh: === $image: building fcitx5-sekka"
  if ! in_container "$image" "$out" \
    bash -c 'cd /src/fcitx5-sekka && bash packaging/build-packages.sh /src/libsekka /out'; then
    fail "$image: fcitx5-sekka build-packages.sh failed"
    continue
  fi

  missing=0
  for pkg in "$lib_pkg" "$addon_pkg"; do
    if [ ! -f "$out/$pkg" ]; then
      fail "$image: $pkg was not written (got: $(ls "$out" | tr '\n' ' '))"
      missing=1
    fi
  done
  if [ "$(ls "$out" | wc -l)" -ne 2 ]; then
    fail "$image: expected exactly two packages, got: $(ls "$out" | tr '\n' ' ')"
    missing=1
  fi
  [ "$missing" -eq 0 ] || continue

  echo "packages.sh: === $image: installing and checking"
  if in_container "$image" "$out" bash -c "$check_script" check "$lib_version" "$addon_dir" "$addon_version"; then
    echo "packages.sh: ok: $image"
  else
    fail "$image: the installed packages failed the checks"
  fi
done

tilde_names=$(cd "$out_root" && find . \( -name '*.deb' -o -name '*.rpm' \) -name '*~*')
if [ -n "$tilde_names" ]; then
  fail "package file names contain a tilde: $(echo "$tilde_names" | tr '\n' ' ')"
fi

echo "packages.sh: packages in $out_root:"
(cd "$out_root" && find . -name '*.deb' -o -name '*.rpm' | sed 's|^\./||' | sort)

if [ "${#failures[@]}" -ne 0 ]; then
  echo "packages.sh: ${#failures[@]} failure(s):" >&2
  printf '  %s\n' "${failures[@]}" >&2
  exit 1
fi
echo "packages.sh: all packages built and checked"
