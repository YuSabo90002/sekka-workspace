<p align="center"><img src="data/icons/ibus-sekka.svg" width="128" alt="Sekka"></p>

# ibus-sekka

An engine for using the [Sekka](https://github.com/kiyoka/sekka) input style with
[IBus](https://github.com/ibus/ibus). It works on desktops where IBus is the default (GNOME on
Ubuntu and Fedora, and others).

The conversion engine is [libsekka](https://github.com/YuSabo90002/libsekka). Conversions and
keystrokes are the same as in [fcitx5-sekka](https://github.com/YuSabo90002/fcitx5-sekka), the
fcitx5 version.

[日本語版 / Japanese version](README.md)

## Installation

Prebuilt packages exist only for Linux on x86_64, as .deb and .rpm files on GitHub Releases or
through the Nix flake. Both include the master dictionary (`master-dict.db`), so you do not need
to get a dictionary separately. The fcitx5-sekka and libsekka packages are not needed.

### Ubuntu and Fedora (GitHub Releases)

From the releases page <https://github.com/YuSabo90002/ibus-sekka/releases>, download two files
into the same directory: the package for your release and `SHA256SUMS`.

| Distribution | Package |
|---|---|
| Ubuntu 26.04 LTS | `ibus-sekka_<version>-1.ubuntu26.04_amd64.deb` |
| Fedora 44 | `ibus-sekka-<version>-1.fc44.x86_64.rpm` |
| Fedora 45 | `ibus-sekka-<version>-1.fc45.x86_64.rpm` |

`SHA256SUMS` lists the SHA256 of every package attached to the release, in the format of
`sha256sum`. The packages are not signed and are not distributed from a package repository, so
check them in the directory you downloaded them to before installing.

```sh
sha256sum -c --ignore-missing SHA256SUMS
```

When the line for your package says `OK`, install it (on Fedora 45, read `fc44` as `fc45`).

```sh
sudo apt install ./ibus-sekka_<version>-1.ubuntu26.04_amd64.deb
```

```sh
sudo dnf install ./ibus-sekka-<version>-1.fc44.x86_64.rpm
```

After installing, log out and log in again, then add Sekka as described in "Adding the input
source" below. The engine is installed as `/usr/libexec/ibus-engine-sekka`, the IBus component as
`/usr/share/ibus/component/sekka.xml`, the master dictionary as
`/usr/share/ibus-sekka/master-dict.db` and the icon as `/usr/share/ibus-sekka/icons/ibus-sekka.svg`.
Because the packages do not come from a repository, new releases do not arrive automatically. To
update, download the packages from the new release and install them the same way.

### NixOS

The `packages.x86_64-linux.default` output of this repository's flake provides the engine, the
component and the master dictionary (with `meta.isIbusEngine` set). On NixOS, add it to the inputs
of your system flake and put it in `i18n.inputMethod.ibus.engines`.

```nix
{
  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-26.11";
  inputs.ibus-sekka.url = "github:YuSabo90002/ibus-sekka";

  outputs = { nixpkgs, ibus-sekka, ... }: {
    nixosConfigurations.<host> = nixpkgs.lib.nixosSystem {
      system = "x86_64-linux";
      modules = [
        ./configuration.nix
        {
          i18n.inputMethod = {
            enable = true;
            type = "ibus";
            ibus.engines = [ ibus-sekka.packages.x86_64-linux.default ];
          };
        }
      ];
    };
  };
}
```

After `nixos-rebuild switch`, log in again and add Sekka as described in "Adding the input source"
below. The dictionary is found through `XDG_DATA_DIRS`, so no dictionary path needs to be set.

### Cachix binary cache

The CI of the public repository pushes the build results of `master` and of `v*` tags to the
public Cachix cache `sekka` (<https://sekka.cachix.org>). With the cache, you do not have to build
the Rust engine and the dictionary yourself. On NixOS, write it in your configuration. Copy the
public key exactly as shown on the <https://sekka.cachix.org> page.

```nix
nix.settings.substituters = [ "https://sekka.cachix.org" ];
nix.settings.trusted-public-keys = [ "<the public key shown on https://sekka.cachix.org>" ];
```

- Using the cache means installing build results signed with that public key as they are, without
  rebuilding them yourself. Add the key only if you trust it.
- The cache only helps when you build with the nixpkgs pinned by this flake's `flake.lock`. If you
  replace nixpkgs with your own (with `follows` or similar), the result differs from the CI build,
  the cache does not apply and the build runs locally.

## Adding the input source

In GNOME, add it from "Settings → Keyboard → Input Sources → + (Add Input Source) → Japanese →
Sekka". After adding it, choose Sekka with the input source switcher (Super+Space by default) or
the input source menu in the top bar. On desktops other than GNOME, add it in the IBus preferences
(`ibus-setup`) under "Input Method → Add → Japanese → Sekka".

If Sekka is not in the list, check that you have logged in again.

## Uninstalling

1. Select Sekka in "Settings → Keyboard → Input Sources" and remove it (in `ibus-setup`, remove it
   from the "Input Method" list).
2. Remove the package.

```sh
sudo apt remove ibus-sekka
```

```sh
sudo dnf remove ibus-sekka
```

On NixOS, remove it from `i18n.inputMethod.ibus.engines` and run `nixos-rebuild switch`.

Removing the package keeps the user dictionary (`~/.local/share/fcitx5/sekka/user-dict.db`, the
same place as the fcitx5 version) and the settings file (`~/.config/ibus-sekka/config.json`).
Delete them yourself if you no longer need them.

## Documentation

- [Usage and configuration](docs/usage.en.md): the items of the settings file and when they take
  effect, failure notices, how word registration, SandS and sticky shift look in IBus, and known
  limitations. The keystrokes themselves are the same as in the
  [usage guide](https://github.com/YuSabo90002/fcitx5-sekka/blob/master/docs/usage.en.md) of the
  fcitx5 version

## License

GPL-3.0-or-later; see [LICENSE](LICENSE).

The master dictionary `master-dict.db` included in the packages (the .deb and .rpm files on GitHub
Releases and the Nix flake) is generated from the dictionary data SKK-JISYO.L
(<https://github.com/skk-dev/dict>, at the commit pinned in `packaging/build-packages.sh` and
`flake.nix`). It is a derived work of SKK-JISYO.L and is distributed under the same license,
GPL-2.0-or-later. The source, license and commit of the dictionary are in
[DICTIONARY](DICTIONARY). The .deb and .rpm packages install `LICENSE` and `DICTIONARY` in
`/usr/share/doc/ibus-sekka/`, and the Nix package in `share/doc/ibus-sekka/`.
