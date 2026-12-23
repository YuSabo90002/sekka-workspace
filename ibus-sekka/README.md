<p align="center"><img src="data/icons/ibus-sekka.svg" width="128" alt="Sekka"></p>

# ibus-sekka

[IBus](https://github.com/ibus/ibus) で [Sekka](https://github.com/kiyoka/sekka)（石火）の入力方式を使うための
エンジン。IBus が既定のデスクトップ（Ubuntu・Fedora の GNOME など）で動く。

変換エンジンは [libsekka](https://github.com/YuSabo90002/libsekka) を用いる。変換の結果と打鍵は fcitx5 版の
[fcitx5-sekka](https://github.com/YuSabo90002/fcitx5-sekka) と同じ。

[English version](README.en.md)

## 入れ方

ビルド済みのものは Linux の x86_64 向けだけで、GitHub Release の .deb・.rpm か、Nix の flake で入れる。
どちらもマスター辞書（`master-dict.db`）を含むので、辞書を別に用意しなくてよい。fcitx5-sekka と libsekka の
パッケージは要らない。

### Ubuntu・Fedora（GitHub Release）

リリースのページ <https://github.com/YuSabo90002/ibus-sekka/releases> から、自分の版のパッケージと
`SHA256SUMS` の2つを同じディレクトリに取る。

| ディストリ | パッケージ |
|---|---|
| Ubuntu 26.04 LTS | `ibus-sekka_<版>-1.ubuntu26.04_amd64.deb` |
| Fedora 44 | `ibus-sekka-<版>-1.fc44.x86_64.rpm` |
| Fedora 45 | `ibus-sekka-<版>-1.fc45.x86_64.rpm` |

`SHA256SUMS` は、Release に添付したパッケージすべての SHA256 を `sha256sum` の形式で並べたもの。パッケージは
署名しておらず、パッケージのリポジトリからも配っていないので、入れる前に取ったディレクトリで確かめる。

```sh
sha256sum -c --ignore-missing SHA256SUMS
```

取ったパッケージの行が `OK` になったら入れる（Fedora 45 では `fc44` を `fc45` に読み替える）。

```sh
sudo apt install ./ibus-sekka_<版>-1.ubuntu26.04_amd64.deb
```

```sh
sudo dnf install ./ibus-sekka-<版>-1.fc44.x86_64.rpm
```

入れたらログアウトしてログインし直し、下の「入力ソースへの足し方」のとおり Sekka を足す。入る先は、エンジンが
`/usr/libexec/ibus-engine-sekka`、IBus の component が `/usr/share/ibus/component/sekka.xml`、マスター辞書が
`/usr/share/ibus-sekka/master-dict.db`、アイコンが `/usr/share/ibus-sekka/icons/ibus-sekka.svg`。リポジトリから
配っていないので、新しい版は自動では届かない。更新するときは新しい Release から取り直して同じように入れる。

### NixOS

このリポジトリの flake の `packages.x86_64-linux.default` が、エンジン・component・マスター辞書を出す
（`meta.isIbusEngine` が付く）。NixOS では、システムの flake の入力に足して `i18n.inputMethod.ibus.engines` に
入れる。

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

`nixos-rebuild switch` の後にログインし直し、下の「入力ソースへの足し方」のとおり Sekka を足す。辞書は
`XDG_DATA_DIRS` から見つかるので、辞書のパスの設定は要らない。

### Cachix のバイナリキャッシュ

公開リポジトリの CI は、`master` と `v*` のタグのビルド結果を Cachix の公開キャッシュ `sekka`
（<https://sekka.cachix.org>）に載せている。キャッシュを使うと、Rust のエンジンと辞書を手元でビルドせずに済む。
NixOS では設定に書く。公開鍵の値は <https://sekka.cachix.org> のページに出ているものをそのまま写す。

```nix
nix.settings.substituters = [ "https://sekka.cachix.org" ];
nix.settings.trusted-public-keys = [ "<https://sekka.cachix.org に出ている公開鍵>" ];
```

- キャッシュを使うことは、その公開鍵で署名されたビルド結果を、手元でビルドし直さずにそのまま入れることを
  意味する。この鍵を信頼できるときだけ足す。
- キャッシュが効くのは、この flake の `flake.lock` が固定した nixpkgs でビルドするときだけ。`follows` などで
  nixpkgs を自分のものに差し替えると、CI のビルド結果と別物になってキャッシュが効かず、手元でビルドが走る。

## 入力ソースへの足し方

GNOME では「設定 → キーボード → 入力ソース → ＋（入力ソースを追加）→ 日本語 → Sekka」で足す。足した後は、
入力ソースの切り替え（既定は Super+Space）か、トップバーの入力ソースのメニューで Sekka を選ぶ。GNOME でない
デスクトップでは、IBus の設定（`ibus-setup`）の「入力メソッド → 追加 → 日本語 → Sekka」で足す。

一覧に Sekka が出ないときは、ログインし直したかを確かめる。

## 消し方

1. 「設定 → キーボード → 入力ソース」で Sekka を選んで外す（`ibus-setup` では「入力メソッド」の一覧から削除）。
2. パッケージを消す。

```sh
sudo apt remove ibus-sekka
```

```sh
sudo dnf remove ibus-sekka
```

NixOS では、`i18n.inputMethod.ibus.engines` から外して `nixos-rebuild switch` する。

パッケージを消しても、ユーザー辞書（`~/.local/share/fcitx5/sekka/user-dict.db`、fcitx5 版と同じ場所）と設定
ファイル（`~/.config/ibus-sekka/config.json`）は残る。要らなければ自分で消す。

## 文書

- [使い方と設定](docs/usage.md): 設定ファイルの項目と効く時期、失敗の知らせ、単語登録・SandS・sticky shift の
  IBus での見え方、既知の制限。打鍵そのものは fcitx5 版の
  [操作の説明](https://github.com/YuSabo90002/fcitx5-sekka/blob/master/docs/usage.md) と同じ
- [手確認の手順書](docs/manual-check.md): 仮想環境で手で確かめる手順と記録欄

## ライセンス

GPL-3.0-or-later。詳細は [LICENSE](LICENSE)。

パッケージ（GitHub Release の .deb・.rpm と Nix の flake）が含むマスター辞書 `master-dict.db` は、辞書データ
SKK-JISYO.L（<https://github.com/skk-dev/dict>、コミットは `packaging/build-packages.sh` と `flake.nix` で固定）
から生成した派生物で、SKK-JISYO.L と同じ GPL-2.0-or-later で配る。辞書の出典・ライセンス・コミットは
[DICTIONARY](DICTIONARY) にある。.deb・.rpm は `LICENSE` と `DICTIONARY` を `/usr/share/doc/ibus-sekka/` に、Nix の
パッケージは `share/doc/ibus-sekka/` に入れる。
