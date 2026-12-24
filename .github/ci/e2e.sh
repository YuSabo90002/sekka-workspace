#!/usr/bin/env bash
# Run the e2e suite (e2e/) inside an archlinux container, as the root CI job `e2e` does.
#
# Called from the repository root as root, inside a disposable container (the GitHub
# Actions `container: archlinux:latest` job, or `podman run archlinux:latest` locally).
# The workflow only calls this script, so the CI job and a local container run the same steps.
#
#   bash .github/ci/e2e.sh                    run the whole procedure
#   bash .github/ci/e2e.sh --skkjisyo-sha256  print the pinned SHA256 of SKK-JISYO.L (cache key)
#
# Every test starts its own dbus-daemon and fcitx5 (e2e/conftest.py), so the tests run in
# parallel with pytest-xdist. The `serial` tests measure time and memory, so they run
# afterwards, one at a time.
#
# Environment:
#   SEKKA_E2E_SKKJISYO  path of SKK-JISYO.L. Used when it exists and its SHA256 matches;
#                       otherwise the file is downloaded there. Default: .e2e-ci/SKK-JISYO.L
set -euo pipefail

repo_root=$(pwd)
fetch_cmake="$repo_root/fcitx5-sekka/cmake/FetchSkkJisyo.cmake"

# Read a `set(NAME "value" ...)` value from FetchSkkJisyo.cmake, so the pinned commit and
# SHA256 of SKK-JISYO.L live in that one file only.
cmake_value() {
  sed -n "s/^set($1 \"\\([0-9a-f]*\\)\".*/\\1/p" "$fetch_cmake"
}

skkjisyo_commit=$(cmake_value SEKKA_SKKJISYO_COMMIT)
skkjisyo_sha256=$(cmake_value SEKKA_SKKJISYO_SHA256)
if [ -z "$skkjisyo_commit" ] || [ -z "$skkjisyo_sha256" ]; then
  echo "e2e.sh: could not read SEKKA_SKKJISYO_COMMIT/SHA256 from $fetch_cmake" >&2
  exit 1
fi

if [ "${1:-}" = "--skkjisyo-sha256" ]; then
  echo "$skkjisyo_sha256"
  exit 0
fi

# This script installs packages, adds a user and chowns the tree, so it refuses to run
# anywhere but a disposable container.
if [ "$(id -u)" -ne 0 ] ||
  { [ ! -e /.dockerenv ] && [ ! -e /run/.containerenv ] && [ "${GITHUB_ACTIONS:-}" != "true" ]; }; then
  echo "e2e.sh: must run as root inside a disposable container" >&2
  exit 1
fi

# (1) Dependencies: those of the fcitx5-sekka job, plus what the e2e harness needs.
pacman -Syu --needed --noconfirm \
  base-devel cmake extra-cmake-modules fcitx5 gtest gettext git rust cargo-c pkgconf \
  python-pytest python-pytest-xdist python-jeepney dbus strace

# The e2e user. Cargo's home is the tester's, so the crates fetched here as root are reused
# when the harness runs `cargo build` as the tester.
id tester >/dev/null 2>&1 || useradd -m tester
export CARGO_HOME=/home/tester/.cargo

# e2e/conftest.py points LD_LIBRARY_PATH, XDG_DATA_DIRS and FCITX_ADDON_DIRS at .sekka-prefix,
# so install there rather than into /usr. Start from an empty prefix.
SEKKA_PREFIX="$repo_root/.sekka-prefix"
rm -rf "$SEKKA_PREFIX"
export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig"

# (2) libsekka.
(cd libsekka && cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib)
pkg-config --modversion sekka

# (3) fcitx5-sekka. Arch's CMake picks lib/ for the addon, but conftest looks for
# .sekka-prefix/lib64/fcitx5/sekka.so, so pass the libdir explicitly.
build_dir="$repo_root/.e2e-ci/fcitx5-sekka-build"
rm -rf "$build_dir"
cmake -S fcitx5-sekka -B "$build_dir" \
  -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" -DCMAKE_INSTALL_LIBDIR=lib64
cmake --build "$build_dir" --parallel
cmake --install "$build_dir"
test -f "$SEKKA_PREFIX/lib64/fcitx5/sekka.so"

# (4) SKK-JISYO.L at the pinned commit, verified by the pinned SHA256.
skkjisyo="${SEKKA_E2E_SKKJISYO:-.e2e-ci/SKK-JISYO.L}"
case "$skkjisyo" in /*) ;; *) skkjisyo="$repo_root/$skkjisyo" ;; esac
mkdir -p "$(dirname "$skkjisyo")"
if [ -f "$skkjisyo" ] && echo "$skkjisyo_sha256  $skkjisyo" | sha256sum -c --quiet; then
  echo "e2e.sh: using the existing $skkjisyo"
else
  curl -fsSL --retry 3 -o "$skkjisyo" \
    "https://raw.githubusercontent.com/skk-dev/dict/$skkjisyo_commit/SKK-JISYO.L"
  echo "$skkjisyo_sha256  $skkjisyo" | sha256sum -c
fi

# (5) Run the suite as a regular user, without the `nixpkg` tests (they build the flake
# packages and this container has no Nix; the root CI Nix job runs them). As root,
# access(W_OK) always succeeds and CR-01 refuses even the read-only (0444) dictionaries.
# The harness rebuilds sekka-dict-tool and a master dictionary, so the tester needs write
# access to the tree and to cargo's home.
chown -R tester: "$repo_root" /home/tester
as_tester() {
  runuser -u tester -- env \
    HOME=/home/tester \
    CARGO_HOME="$CARGO_HOME" \
    PKG_CONFIG_PATH="$PKG_CONFIG_PATH" \
    SEKKA_PREFIX="$SEKKA_PREFIX" \
    SEKKA_SKKJISYO_SOURCE="$skkjisyo" \
    SEKKA_E2E_REQUIRE_FULLDICT=1 \
    "$@"
}

# Build what the harness builds with cargo first, so that the workers' own `cargo build`
# calls find it up to date instead of queueing for cargo's lock.
as_tester bash -c 'cd libsekka &&
  cargo build --release --bin sekka-dict-tool --example make-legacy-user-dict'

# The tests mostly wait for D-Bus signals and use little CPU, so run three workers per core.
# worksteal: the slowest tests take 30 seconds, and the default distribution strands the
# tests queued behind them. Run the serial tests even when a parallel one failed, and
# report either failure at the end.
workers=$(($(nproc) * 3))
status=0
as_tester python3 -m pytest -p no:cacheprovider -rA \
  -n "$workers" --dist worksteal -m "not nixpkg and not serial" e2e || status=$?
as_tester python3 -m pytest -p no:cacheprovider -rA \
  -m "serial and not nixpkg" e2e || status=$?
exit "$status"
