#!/usr/bin/env bash
# Run the IBus e2e suite (e2e-ibus/) inside an archlinux container, as the root CI job
# `e2e-ibus` does.
#
# Called from the repository root as root, inside a disposable container (the GitHub
# Actions `container: archlinux:latest` job, or `podman run archlinux:latest` locally).
# The workflow only calls this script, so the CI job and a local container run the same steps.
#
#   bash .github/ci/e2e-ibus.sh                    run the whole procedure
#   bash .github/ci/e2e-ibus.sh --skkjisyo-sha256  print the pinned SHA256 of SKK-JISYO.L (cache key)
#
# Every test starts its own dbus-daemon and ibus-daemon (e2e-ibus/conftest.py), so the
# tests run in parallel with pytest-xdist (`-n auto`).
#
# Environment:
#   SEKKA_E2E_IBUS_SKKJISYO  path of SKK-JISYO.L. Used when it exists and its SHA256 matches;
#                            otherwise the file is downloaded there.
#                            Default: .e2e-ibus-ci/SKK-JISYO.L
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
  echo "e2e-ibus.sh: could not read SEKKA_SKKJISYO_COMMIT/SHA256 from $fetch_cmake" >&2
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
  echo "e2e-ibus.sh: must run as root inside a disposable container" >&2
  exit 1
fi

# (1) Dependencies: the Rust toolchain for the two builds, ibus (ibus-daemon), dbus
# (dbus-daemon) and what the harness needs.
pacman -Syu --needed --noconfirm \
  base-devel git rust ibus dbus \
  python-pytest python-pytest-xdist python-jeepney

# The e2e user. As root, access(W_OK) always succeeds and CR-01 refuses even the read-only
# (0444) master dictionary, and ibus-daemon wants to run as a login user, so the suite runs
# as a regular user. runuser sets USER; do not override it (ibus-daemon checks the name).
id tester >/dev/null 2>&1 || useradd -m tester
export CARGO_HOME=/home/tester/.cargo
chown -R tester: "$repo_root" /home/tester

# (2) Build the two artifacts the harness uses, once (the harness does not run cargo).
runuser -u tester -- env HOME=/home/tester CARGO_HOME="$CARGO_HOME" \
  bash -c 'set -euo pipefail
    (cd libsekka && cargo build --release --bin sekka-dict-tool)
    (cd ibus-sekka && cargo build --release --locked)'

# (3) SKK-JISYO.L at the pinned commit, verified by the pinned SHA256 (the full dictionary
# of fulldict_db in e2e-ibus/conftest.py). The workflow caches this path.
skkjisyo="${SEKKA_E2E_IBUS_SKKJISYO:-.e2e-ibus-ci/SKK-JISYO.L}"
case "$skkjisyo" in /*) ;; *) skkjisyo="$repo_root/$skkjisyo" ;; esac
mkdir -p "$(dirname "$skkjisyo")"
if [ -f "$skkjisyo" ] && echo "$skkjisyo_sha256  $skkjisyo" | sha256sum -c --quiet; then
  echo "e2e-ibus.sh: using the existing $skkjisyo"
else
  curl -fsSL --retry 3 -o "$skkjisyo" \
    "https://raw.githubusercontent.com/skk-dev/dict/$skkjisyo_commit/SKK-JISYO.L"
  echo "$skkjisyo_sha256  $skkjisyo" | sha256sum -c
fi
chown -R tester: "$(dirname "$skkjisyo")"

# (4) Run the suite as the tester, in parallel.
cd "$repo_root/e2e-ibus"
runuser -u tester -- env \
  HOME=/home/tester \
  CARGO_HOME="$CARGO_HOME" \
  SEKKA_SKKJISYO_SOURCE="$skkjisyo" \
  python3 -m pytest -p no:cacheprovider -rA -n auto
