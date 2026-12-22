#!/usr/bin/env bash
# Install an ibus-sekka package and check what it installed.
#
#   bash packaging/check-installed.sh <package-file>
#
# Run from the ibus-sekka root, as root, inside a fresh disposable container of the image the
# package was built for (ubuntu:26.04 for the .deb, fedora:44 or fedora:45 for the .rpm). It
# installs the package with the distribution's package manager (which pulls in ibus) and
# checks that:
#   (a) the engine, the component, the master dictionary (mode 0444), the icon, LICENSE and
#       DICTIONARY are installed, the engine runs (`--help` exits 0) and the package depends
#       on neither libsekka nor fcitx5-sekka;
#   (b) the component's <exec> is "/usr/libexec/ibus-engine-sekka --ibus", its <icon> is the
#       absolute path of an installed file, its <homepage> is the public repository and its
#       <version> is the version of Cargo.toml;
#   (c) ibus reads the component: `ibus write-cache` then `ibus read-cache` (no daemon)
#       lists the engine "sekka" with that icon.
# It exits non-zero on the first check that fails.
set -euo pipefail

[ "$#" -eq 1 ] || {
  echo "usage: bash packaging/check-installed.sh <package-file>" >&2
  exit 2
}

if [ "$(id -u)" -ne 0 ] ||
  { [ ! -e /.dockerenv ] && [ ! -e /run/.containerenv ] && [ "${GITHUB_ACTIONS:-}" != "true" ]; }; then
  echo "check-installed.sh: must run as root inside a disposable container" >&2
  exit 1
fi
if [ ! -f Cargo.toml ] || [ ! -f packaging/nfpm.yaml ]; then
  echo "check-installed.sh: run from the ibus-sekka root" >&2
  exit 1
fi
if [ ! -f "$1" ]; then
  echo "check-installed.sh: $1 not found" >&2
  exit 1
fi
package=$(cd "$(dirname "$1")" && pwd)/$(basename "$1")

engine=/usr/libexec/ibus-engine-sekka
component=/usr/share/ibus/component/sekka.xml
dictionary=/usr/share/ibus-sekka/master-dict.db
icon=/usr/share/ibus-sekka/icons/ibus-sekka.svg
homepage=https://github.com/YuSabo90002/ibus-sekka
version=$(sed -n '/^\[package\]/,/^\[/s/^version = "\([0-9][0-9.]*\)"$/\1/p' Cargo.toml | head -n 1)
[ -n "$version" ] || {
  echo "check-installed.sh: could not read the version from Cargo.toml" >&2
  exit 1
}

fail() {
  echo "check-installed.sh: $*" >&2
  exit 1
}

# shellcheck source=/dev/null
. /etc/os-release
case "${ID:-}:${VERSION_ID:-}:$package" in
  ubuntu:26.04:*.deb)
    export DEBIAN_FRONTEND=noninteractive
    # The ubuntu image is minimized: dpkg drops /usr/share/doc/* (and translations) on
    # install. Undo that, so the installed files are those of a regular Ubuntu system.
    rm -f /etc/dpkg/dpkg.cfg.d/excludes
    apt-get update
    apt-get install -y "$package"
    depends=$(dpkg-query -W -f '${Depends}' ibus-sekka)
    ;;
  fedora:44:*.rpm | fedora:45:*.rpm)
    dnf install -y "$package"
    depends=$(rpm -q --requires ibus-sekka | grep -v '^rpmlib(' | tr '\n' ' ')
    ;;
  *)
    fail "unsupported distribution or package: '${ID:-?} ${VERSION_ID:-?}' $package"
    ;;
esac
echo "check-installed.sh: depends: $depends"

# (a) The installed files.
for f in "$engine" "$component" "$dictionary" "$icon" \
  /usr/share/doc/ibus-sekka/LICENSE /usr/share/doc/ibus-sekka/DICTIONARY; do
  [ -f "$f" ] || fail "$f is not installed"
done
[ -x "$engine" ] || fail "$engine is not executable"
"$engine" --help || fail "$engine --help did not exit 0"
[ "$(stat -c %a "$dictionary")" = 444 ] || fail "$dictionary is not mode 0444"
case "$depends" in
  *sekka* | *fcitx*) fail "the package depends on libsekka or fcitx5-sekka: $depends" ;;
esac
case "$depends" in
  *ibus*) ;;
  *) fail "the package does not depend on ibus: $depends" ;;
esac

# (b) The component.
element() {
  sed -n "s|^[[:space:]]*<$1>\\(.*\\)</$1>[[:space:]]*$|\\1|p" "$component"
}
[ "$(element exec)" = "$engine --ibus" ] || fail "<exec> is '$(element exec)'"
component_icon=$(element icon)
case "$component_icon" in
  /*) ;;
  *) fail "<icon> is not an absolute path: '$component_icon'" ;;
esac
[ -f "$component_icon" ] || fail "<icon> $component_icon is not installed"
[ "$component_icon" = "$icon" ] || fail "<icon> is '$component_icon'"
[ "$(element homepage)" = "$homepage" ] || fail "<homepage> is '$(element homepage)'"
[ "$(element version)" = "$version" ] || fail "<version> is '$(element version)', not $version"
if grep -q 'sekka-workspace\|>@[A-Z_]*@' "$component"; then
  fail "the component carries a monorepo URL or a placeholder"
fi

# (c) ibus reads the component (into the registry cache, without a daemon).
ibus write-cache || fail "ibus write-cache failed"
cache=$(ibus read-cache) || fail "ibus read-cache failed"
grep -qF "<name>sekka</name>" <<<"$cache" || fail "ibus did not read the engine sekka"
grep -qF "<icon>$icon</icon>" <<<"$cache" || fail "ibus did not read the icon $icon"
grep -qF "<exec>$engine --ibus</exec>" <<<"$cache" || fail "ibus did not read the exec"

echo "check-installed.sh: $(basename "$package") installs and ibus reads its component"
