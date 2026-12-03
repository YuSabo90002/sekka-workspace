"""公開 libsekka の flake（libsekka/flake.nix・flake.lock）を静的に検査する（INTENT SC1・E1）。

ルート CI の tools-tests は Nix を持たないので、ここでは nix を呼ばずにファイルの中身だけを見る。
- Rust の channel がモノレポ根の rust-toolchain.toml と一致する（版の二重管理を抑える）。
- flake.nix に版の文字列を書かず、Cargo.toml から importTOML で読む（E1）。
- flake.nix がサブツリーの外（`../`）を参照しない（公開ミラーで壊れない）。
- flake.lock の nixpkgs が nixos-26.11 を指す。
"""

import json
import re
import tomllib
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
LIBSEKKA = REPO_ROOT / "libsekka"
FLAKE_NIX = LIBSEKKA / "flake.nix"
FLAKE_LOCK = LIBSEKKA / "flake.lock"
CARGO_TOML = LIBSEKKA / "Cargo.toml"
RUST_TOOLCHAIN = REPO_ROOT / "rust-toolchain.toml"


def _flake_text() -> str:
    return FLAKE_NIX.read_text(encoding="utf-8")


def test_channel_matches_rust_toolchain():
    """flake.nix の channel がモノレポ根の rust-toolchain.toml の channel と同じである。"""
    expected = tomllib.loads(RUST_TOOLCHAIN.read_text(encoding="utf-8"))["toolchain"]["channel"]
    channels = re.findall(r'channel\s*=\s*"([^"]+)"\s*;', _flake_text())
    assert channels == [expected], f"flake.nix の channel {channels} が rust-toolchain.toml の {expected!r} と違う"


def test_version_is_read_from_cargo_toml():
    """flake.nix に版の文字列が無く、Cargo.toml を importTOML で読む（E1）。"""
    text = _flake_text()
    version = tomllib.loads(CARGO_TOML.read_text(encoding="utf-8"))["package"]["version"]
    assert version not in text, f"flake.nix に版 {version!r} が直接書かれている"
    assert re.search(r"importTOML\s+\./Cargo\.toml", text), "flake.nix が importTOML ./Cargo.toml を使っていない"
    assert re.search(r"cargoLock\.lockFile\s*=\s*\./Cargo\.lock", text), "依存は cargoLock.lockFile で取る"
    assert "cargoHash" not in text


def test_flake_does_not_leave_subtree():
    """flake.nix がサブツリーの外（`../`）を参照しない。"""
    assert "../" not in _flake_text()


def test_flake_inputs():
    """入力は nixpkgs（nixos-26.11）と fenix（nixpkgs を follows）である。"""
    text = _flake_text()
    assert 'nixpkgs.url = "github:NixOS/nixpkgs/nixos-26.11";' in text
    assert re.search(r'fenix\s*=\s*\{[^}]*inputs\.nixpkgs\.follows\s*=\s*"nixpkgs";', text, re.S)


def test_flake_lock_pins_nixos_26_11():
    """flake.lock の nixpkgs の original が nixos-26.11 を指す。"""
    lock = json.loads(FLAKE_LOCK.read_text(encoding="utf-8"))
    root_inputs = lock["nodes"][lock["root"]]["inputs"]
    nixpkgs = lock["nodes"][root_inputs["nixpkgs"]]
    assert nixpkgs["original"] == {
        "owner": "NixOS",
        "ref": "nixos-26.11",
        "repo": "nixpkgs",
        "type": "github",
    }
    assert nixpkgs["locked"]["type"] == "github"
    fenix = lock["nodes"][root_inputs["fenix"]]
    assert fenix["inputs"]["nixpkgs"] == ["nixpkgs"]
