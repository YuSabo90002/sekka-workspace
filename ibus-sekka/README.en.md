<p align="center"><img src="data/icons/ibus-sekka.svg" width="128" alt="Sekka"></p>

# ibus-sekka

An engine for using the [Sekka](https://github.com/kiyoka/sekka) input style with
[IBus](https://github.com/ibus/ibus). It works on desktops where IBus is the default (GNOME on
Ubuntu and Fedora, and others).

The conversion engine is [libsekka](https://github.com/YuSabo90002/libsekka). Conversions and
keystrokes are the same as in [fcitx5-sekka](https://github.com/YuSabo90002/fcitx5-sekka), the
fcitx5 version.

[日本語版 / Japanese version](README.md)

## Sekka repositories

| Repository | For |
|---|---|
| [fcitx5-sekka](https://github.com/YuSabo90002/fcitx5-sekka) | fcitx5 on Linux |
| [ibus-sekka](https://github.com/YuSabo90002/ibus-sekka) | IBus on Linux (GNOME on Ubuntu and Fedora, and others) |
| [windows-sekka](https://github.com/YuSabo90002/windows-sekka) | Windows |
| [libsekka](https://github.com/YuSabo90002/libsekka) | the conversion library the three above use |

## Installation

On Ubuntu 26.04, Fedora 44 and Fedora 45, install the .deb or .rpm from the releases page
<https://github.com/YuSabo90002/ibus-sekka/releases>. On NixOS, use the flake of this repository. Both
include the master dictionary (Linux on x86_64 only). After installing, log in again and add Sekka to
the input sources. The steps and how to uninstall are in [docs/install.en.md](docs/install.en.md).

## Documentation

- [Installation](docs/install.en.md): Ubuntu and Fedora (GitHub Releases), NixOS, the Cachix binary cache, adding the input source, uninstalling
- [Usage](docs/usage.en.md): basic typing, how it looks in IBus, failure notices, known limitations
- [Configuration](docs/settings.en.md): the items of the settings file and when they take effect, the dictionary location
- [Changes](CHANGELOG.md): the changes of each version (in Japanese)

What works the same way in every version of Sekka is described in
[Using Sekka](https://github.com/YuSabo90002/libsekka/blob/master/docs/usage.en.md) of libsekka.

## License

GPL-3.0-or-later; see [LICENSE](LICENSE).

The master dictionary `master-dict.db` included in the packages (the .deb and .rpm files on GitHub
Releases and the Nix flake) is generated from the dictionary data SKK-JISYO.L
(<https://github.com/skk-dev/dict>, at the commit pinned in `packaging/build-packages.sh` and
`flake.nix`). It is a derived work of SKK-JISYO.L and is distributed under the same license,
GPL-2.0-or-later. The source, license and commit of the dictionary are in
[DICTIONARY](DICTIONARY). The .deb and .rpm packages install `LICENSE` and `DICTIONARY` in
`/usr/share/doc/ibus-sekka/`, and the Nix package in `share/doc/ibus-sekka/`.
