ibus-sekka is the IBus engine for Sekka, a modeless romaji kana-kanji input method. The packages contain the engine, its IBus component, its icon and the master dictionary generated from SKK-JISYO.L.

## Packages

The attached packages are built for x86_64 only, each inside the official container of its release, and each is installed and checked in a fresh container of the same release before it is attached.

| Distribution | Package |
|---|---|
| Ubuntu 26.04 LTS | `ibus-sekka_<version>-1.ubuntu26.04_amd64.deb` |
| Fedora 44 | `ibus-sekka-<version>-1.fc44.x86_64.rpm` |
| Fedora 45 | `ibus-sekka-<version>-1.fc45.x86_64.rpm` |
| (all) | `SHA256SUMS` |

libsekka is linked into the engine and the master dictionary is part of the package, so the only dependency is ibus itself. ibus-sekka needs neither the libsekka nor the fcitx5-sekka package.

The packages are not signed and are not served from a package repository, so updates are not delivered automatically. Check the downloads against the attached `SHA256SUMS` before installing:

```sh
sha256sum -c --ignore-missing SHA256SUMS
```

Then install the package with the package manager of your release:

```sh
sudo apt install ./ibus-sekka_<version>-1.ubuntu26.04_amd64.deb   # Ubuntu 26.04 LTS
sudo dnf install ./ibus-sekka-<version>-1.fc44.x86_64.rpm         # Fedora 44
```

Log out and back in (or restart IBus), then add Sekka in the input sources of your desktop settings. The installed files are:

- `/usr/libexec/ibus-engine-sekka` (the engine)
- `/usr/share/ibus/component/sekka.xml` (the IBus component)
- `/usr/share/ibus-sekka/master-dict.db` (the master dictionary, read-only)
- `/usr/share/ibus-sekka/icons/ibus-sekka.svg` (the icon)
- `/usr/share/doc/ibus-sekka/LICENSE` and `/usr/share/doc/ibus-sekka/DICTIONARY`

To remove it, remove Sekka from the input sources and uninstall the package (`sudo apt remove ibus-sekka` or `sudo dnf remove ibus-sekka`).

See the README (https://github.com/YuSabo90002/ibus-sekka/blob/master/README.en.md) for details, and docs/usage.en.md (https://github.com/YuSabo90002/ibus-sekka/blob/master/docs/usage.en.md) for how to type. On Nix and NixOS, use the flake in this repository as described in docs/install.en.md (https://github.com/YuSabo90002/ibus-sekka/blob/master/docs/install.en.md).

## License

The IBus engine is licensed under GPL-3.0-or-later.

The master dictionary (`/usr/share/ibus-sekka/master-dict.db`) is generated from SKK-JISYO.L of the SKK dictionaries (https://github.com/skk-dev/dict), at the commit pinned in `packaging/build-packages.sh`. It is a derived work of SKK-JISYO.L and is distributed under the same license, GPL-2.0-or-later. The packages install the source and license of the dictionary as `/usr/share/doc/ibus-sekka/DICTIONARY`.
