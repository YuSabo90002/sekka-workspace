#!/bin/sh
# Run from the ibus-sekka root with no arguments.
# Checks that the libsekka tag of the sekka dependency in Cargo.toml, the
# libsekka input of flake.nix and nodes.libsekka.original.ref of flake.lock
# are the same.
# Exits 0 when they match; otherwise prints the reason to stderr and exits 1.
set -u

fail() {
    echo "check_libsekka_tag: $*" >&2
    exit 1
}

[ -f Cargo.toml ] || fail "Cargo.toml not found; run from the ibus-sekka root"
[ -f flake.nix ] || fail "flake.nix not found; run from the ibus-sekka root"
[ -f flake.lock ] || fail "flake.lock not found; run from the ibus-sekka root"

# The dependency line looks like:
# sekka = { git = "https://github.com/YuSabo90002/libsekka", tag = "v0.19.1" }
cargo_tag=$(sed -n -e 's|^[[:space:]]*sekka[[:space:]]*=[[:space:]]*{[[:space:]]*git[[:space:]]*=[[:space:]]*"https://github.com/YuSabo90002/libsekka"[[:space:]]*,[[:space:]]*tag[[:space:]]*=[[:space:]]*"\([^"]*\)".*|\1|p' Cargo.toml)
[ -n "$cargo_tag" ] || fail "no sekka = { git = \"https://github.com/YuSabo90002/libsekka\", tag = \"<tag>\" } line in Cargo.toml"
[ "$(printf '%s\n' "$cargo_tag" | wc -l)" -eq 1 ] || fail "more than one sekka dependency line in Cargo.toml"

# The input line looks like: libsekka.url = "github:YuSabo90002/libsekka/v0.19.1";
flake_tag=$(sed -n -e 's|^[[:space:]]*libsekka\.url[[:space:]]*=[[:space:]]*"github:YuSabo90002/libsekka/\([^"]*\)".*|\1|p' flake.nix)
[ -n "$flake_tag" ] || fail "no libsekka.url = \"github:YuSabo90002/libsekka/<tag>\" line in flake.nix"
[ "$(printf '%s\n' "$flake_tag" | wc -l)" -eq 1 ] || fail "more than one libsekka.url line in flake.nix"
[ "$flake_tag" = "$cargo_tag" ] ||
    fail "flake.nix pins libsekka $flake_tag but Cargo.toml depends on $cargo_tag"

command -v python3 >/dev/null 2>&1 || fail "python3 is needed to read flake.lock"
lock_ref=$(python3 -c '
import json
lock = json.load(open("flake.lock", encoding="utf-8"))
name = lock["nodes"][lock["root"]]["inputs"]["libsekka"]
print(lock["nodes"][name]["original"]["ref"])
' 2>/dev/null) || fail "cannot read nodes.libsekka.original.ref from flake.lock"
[ "$lock_ref" = "$cargo_tag" ] ||
    fail "flake.lock pins libsekka $lock_ref but Cargo.toml depends on $cargo_tag"

exit 0
