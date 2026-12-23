#!/usr/bin/env bash
# Build the ibus-sekka distribution package (.deb on Ubuntu 26.04, .rpm on Fedora 44/45).
#
#   bash packaging/build-packages.sh <out-dir>
#
# Run from the ibus-sekka root, as root, inside a disposable container of the target
# distribution (ubuntu:26.04, fedora:44 or fedora:45).
#
# It installs a C toolchain with the distribution's package manager, Rust 1.100.1 through
# rustup and a pinned, SHA256-verified nFPM. It copies the source tree into a scratch
# directory, resolves Cargo.lock again with `cargo update --workspace` (the lock of the
# development monorepo points libsekka at a local path) and builds the engine with
# `--locked`. libsekka is linked statically from the public libsekka tag named in
# Cargo.toml; sekka-dict-tool is built from that same tag and generates the master
# dictionary from SKK-JISYO.L, fetched at the commit and SHA256 pinned below. The engine,
# the IBus component (data/sekka.xml.in with the installed paths filled in), the master
# dictionary, the icon, LICENSE and DICTIONARY (the source and license of the dictionary
# data) are staged and packaged with packaging/nfpm.yaml. It writes exactly one file into
# <out-dir>:
#
#   ibus-sekka_<version>-1.ubuntu26.04_amd64.deb   on Ubuntu 26.04
#   ibus-sekka-<version>-1.fc<NN>.x86_64.rpm       on Fedora <NN> (44 or 45)
#
# The release inside the .deb stays 1~ubuntu26.04 (the tilde keeps dpkg's version order),
# but the file name uses a dot: GitHub replaces a tilde in a release asset name with a dot,
# so a dotted name keeps the asset, SHA256SUMS and the documentation in agreement.
#
# <version> is the [package] version of Cargo.toml. The source tree is not written to.
set -euo pipefail

usage() {
  echo "usage: bash packaging/build-packages.sh <out-dir>" >&2
  exit 2
}
[ "$#" -eq 1 ] || usage
out_dir=$1

# Pinned tools. Bumping one of them means updating its SHA256 too.
rust_version=1.100.1
rustup_version=1.29.3
rustup_sha256=b1c8cb14e30889e7e2999e6b69e62d9e9b9ffc0f4df8180564d306d9680e6c55
nfpm_version=2.49.0
nfpm_sha256=2afaa5ffb5e3493402e31e7c67a5a1fb42133e3f66fc315ca0051934125561c7

# SKK-JISYO.L of skk-dev/dict, the source of the master dictionary. The same commit and
# SHA256 as cmake/FetchSkkJisyo.cmake of fcitx5-sekka.
SKKJISYO_COMMIT="14a1df7ec8f84410f5fb006978cf00878768150a"
SKKJISYO_SHA256="c791f578d1b4040fce282db29bc22b2cc7ea46f83e269fab2e0fa779e2967e40"

# The installed paths, written into the component.
engine_exec=/usr/libexec/ibus-engine-sekka
engine_icon=/usr/share/ibus-sekka/icons/ibus-sekka.svg

# This script installs packages system-wide, so it refuses to run anywhere but as root in a
# disposable container (or a GitHub Actions job).
if [ "$(id -u)" -ne 0 ] ||
  { [ ! -e /.dockerenv ] && [ ! -e /run/.containerenv ] && [ "${GITHUB_ACTIONS:-}" != "true" ]; }; then
  echo "build-packages.sh: must run as root inside a disposable container" >&2
  exit 1
fi

src_dir=$(pwd)
if [ ! -f "$src_dir/Cargo.toml" ] || [ ! -f "$src_dir/packaging/nfpm.yaml" ]; then
  echo "build-packages.sh: run from the ibus-sekka root (packaging/nfpm.yaml not found in $src_dir)" >&2
  exit 1
fi

# Supported targets only. Any other distribution or release stops here, before anything is
# installed.
# shellcheck source=/dev/null
. /etc/os-release
case "${ID:-}:${VERSION_ID:-}" in
  ubuntu:26.04)
    format=deb
    release="1~ubuntu${VERSION_ID}"
    ;;
  fedora:44 | fedora:45)
    format=rpm
    release="1.fc${VERSION_ID}"
    ;;
  *)
    echo "build-packages.sh: unsupported distribution '${ID:-?} ${VERSION_ID:-?}'" \
      "(supported: ubuntu 26.04, fedora 44, fedora 45)" >&2
    exit 1
    ;;
esac

# The package version and the libsekka tag, from Cargo.toml.
version=$(sed -n '/^\[package\]/,/^\[/s/^version = "\([0-9][0-9.]*\)"$/\1/p' Cargo.toml | head -n 1)
libsekka_tag=$(sed -n 's/^sekka = { git = "https:\/\/github.com\/YuSabo90002\/libsekka", tag = "\(v[0-9][0-9.]*\)" }$/\1/p' Cargo.toml)
if [ -z "$version" ] || [ -z "$libsekka_tag" ]; then
  echo "build-packages.sh: could not read the version or the libsekka tag from Cargo.toml" >&2
  exit 1
fi
echo "build-packages.sh: ibus-sekka $version-$release ($format, libsekka $libsekka_tag)" \
  "for $ID $VERSION_ID"

# (1) A C toolchain (the linker) from the distribution.
if [ "$format" = deb ]; then
  export DEBIAN_FRONTEND=noninteractive
  apt-get update
  apt-get install -y --no-install-recommends ca-certificates curl gcc libc6-dev
else
  dnf install -y ca-certificates curl gcc cpio rpm
fi

# Download a URL to a file and check its SHA256.
fetch_verified() {
  local url=$1 dest=$2 sha256=$3
  curl -fsSL --retry 3 -o "$dest" "$url"
  echo "$sha256  $dest" | sha256sum -c
}

# (2) Rust through rustup (the distribution's Rust is too old) and nFPM.
work=$(mktemp -d /tmp/ibus-sekka-pkg.XXXXXX)
tools="$work/tools"
mkdir -p "$tools"
export RUSTUP_HOME="$work/rustup" CARGO_HOME="$work/cargo"
fetch_verified \
  "https://static.rust-lang.org/rustup/archive/$rustup_version/x86_64-unknown-linux-gnu/rustup-init" \
  "$tools/rustup-init" "$rustup_sha256"
chmod +x "$tools/rustup-init"
"$tools/rustup-init" -y --no-modify-path --profile minimal --default-toolchain "$rust_version"
# Pin the toolchain explicitly, whatever rust-toolchain file the tree may carry.
export RUSTUP_TOOLCHAIN="$rust_version"
export PATH="$CARGO_HOME/bin:$tools:$PATH"

fetch_verified \
  "https://github.com/goreleaser/nfpm/releases/download/v$nfpm_version/nfpm_${nfpm_version}_Linux_x86_64.tar.gz" \
  "$work/nfpm.tar.gz" "$nfpm_sha256"
tar --no-same-owner -xzf "$work/nfpm.tar.gz" -C "$tools" nfpm

rustc --version

# (3) The engine, from a copy of the tree. `cargo update --workspace` resolves libsekka to
# the public tag again (the monorepo's lock has it as a local path), then the build is
# --locked against that lock.
build_src="$work/src"
mkdir -p "$build_src"
tar -C "$src_dir" --exclude=./target --exclude=./result -cf - . | tar -C "$build_src" -xf -
export CARGO_TARGET_DIR="$work/target"
(
  cd "$build_src"
  cargo update --workspace
  grep -qF "git+https://github.com/YuSabo90002/libsekka?tag=$libsekka_tag" Cargo.lock
  # The last place the engine looks for the master dictionary (src/dict_path.rs).
  IBUS_SEKKA_DATADIR=/usr/share cargo build --release --locked
)

# (4) sekka-dict-tool from the same public libsekka tag.
cargo install --locked --git https://github.com/YuSabo90002/libsekka --tag "$libsekka_tag" \
  --bin sekka-dict-tool --root "$work/dict-tool"

# (5) SKK-JISYO.L at the pinned commit, verified by the pinned SHA256.
skkjisyo="$work/SKK-JISYO.L"
fetch_verified "https://raw.githubusercontent.com/skk-dev/dict/$SKKJISYO_COMMIT/SKK-JISYO.L" \
  "$skkjisyo" "$SKKJISYO_SHA256"

# (6) Stage the files at their installed paths.
stage="$work/stage"
install -Dm0755 "$CARGO_TARGET_DIR/release/ibus-engine-sekka" "$stage$engine_exec"
mkdir -p "$stage/usr/share/ibus/component"
sed -e "s|<exec>@ENGINE_EXEC@ |<exec>$engine_exec |" -e "s|<icon>@ENGINE_ICON@</icon>|<icon>$engine_icon</icon>|" \
  "$src_dir/data/sekka.xml.in" >"$stage/usr/share/ibus/component/sekka.xml"
chmod 0644 "$stage/usr/share/ibus/component/sekka.xml"
if grep -q '>@[A-Z_]*@' "$stage/usr/share/ibus/component/sekka.xml"; then
  echo "build-packages.sh: a placeholder is left in the component" >&2
  exit 1
fi
mkdir -p "$stage/usr/share/ibus-sekka"
"$work/dict-tool/bin/sekka-dict-tool" convert "$skkjisyo" \
  --output "$stage/usr/share/ibus-sekka/master-dict.db"
chmod 0444 "$stage/usr/share/ibus-sekka/master-dict.db"
install -Dm0644 "$src_dir/data/icons/ibus-sekka.svg" "$stage$engine_icon"
install -Dm0644 "$src_dir/LICENSE" "$stage/usr/share/doc/ibus-sekka/LICENSE"
install -Dm0644 "$src_dir/DICTIONARY" "$stage/usr/share/doc/ibus-sekka/DICTIONARY"

# (7) Package. nFPM reads the staged files relative to the staging root.
mkdir -p "$out_dir"
out_dir=$(cd "$out_dir" && pwd)
if [ "$format" = deb ]; then
  # nFPM's default name would carry the release's tilde; name the file explicitly instead.
  package="$out_dir/ibus-sekka_${version}-${release/\~/.}_amd64.deb"
  target="$package"
else
  package="$out_dir/ibus-sekka-${version}-${release}.x86_64.rpm"
  target="$out_dir/"
fi
(
  cd "$stage"
  SEKKA_VERSION="$version" SEKKA_RELEASE="$release" \
    nfpm package --config "$src_dir/packaging/nfpm.yaml" --packager "$format" --target "$target"
)

if [ ! -f "$package" ]; then
  echo "build-packages.sh: expected package $package was not written" >&2
  exit 1
fi

# (8) nfpm.yaml lists the files one by one, so make sure the package carries exactly the
# staged files.
staged=$(cd "$stage" && find . \( -type f -o -type l \) | sed 's|^\.||' | sort)
if [ "$format" = deb ]; then
  packaged=$(dpkg-deb --fsys-tarfile "$package" | tar -t | sed -e 's|^\.||' -e '/\/$/d' | sort)
else
  packaged=$(rpm -qlp "$package" | sort)
fi
if [ "$staged" != "$packaged" ]; then
  echo "build-packages.sh: the package contents differ from the staged files:" >&2
  diff <(echo "$staged") <(echo "$packaged") >&2 || true
  rm -f "$package"
  exit 1
fi

rm -rf "$work"
echo "build-packages.sh: wrote $package"
