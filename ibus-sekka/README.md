<p align="center"><img src="data/icons/ibus-sekka.svg" width="128" alt="Sekka"></p>

# ibus-sekka

[IBus](https://github.com/ibus/ibus) で [Sekka](https://github.com/kiyoka/sekka)（石火）の入力方式を使うための
エンジン。IBus が既定のデスクトップ（Ubuntu・Fedora の GNOME など）で動く。

変換エンジンは [libsekka](https://github.com/YuSabo90002/libsekka) を用いる。変換の結果と打鍵は fcitx5 版の
[fcitx5-sekka](https://github.com/YuSabo90002/fcitx5-sekka) と同じ。

[English version](README.en.md)

## Sekka のリポジトリ

| リポジトリ | 使うところ |
|---|---|
| [fcitx5-sekka](https://github.com/YuSabo90002/fcitx5-sekka) | Linux の fcitx5 |
| [ibus-sekka](https://github.com/YuSabo90002/ibus-sekka) | Linux の IBus（Ubuntu・Fedora の GNOME など） |
| [windows-sekka](https://github.com/YuSabo90002/windows-sekka) | Windows |
| [libsekka](https://github.com/YuSabo90002/libsekka) | 上の3つが使う変換ライブラリ |

## 入れ方

Ubuntu 26.04・Fedora 44・Fedora 45 は、リリースのページ <https://github.com/YuSabo90002/ibus-sekka/releases> の
.deb・.rpm で入れる。NixOS はこのリポジトリの flake で入れる。どちらもマスター辞書を含む（Linux の x86_64 だけ）。
入れたらログインし直し、入力ソースに Sekka を足す。手順と消し方は [docs/install.md](docs/install.md) にある。

## 文書

- [インストール](docs/install.md): Ubuntu・Fedora（GitHub Release）、NixOS、Cachix のバイナリキャッシュ、入力ソースへの足し方、消し方
- [操作](docs/usage.md): 基本の打ち方、IBus での見え方、失敗の知らせ、既知の制限
- [設定](docs/settings.md): 設定ファイルの項目と効く時期、辞書の場所
- [手確認の手順書](docs/manual-check.md): 仮想環境で手で確かめる手順と記録欄
- [変更点](CHANGELOG.md): 版ごとの変更点

どの版の Sekka でも同じ操作は、libsekka の [Sekka の使い方](https://github.com/YuSabo90002/libsekka/blob/master/docs/usage.md) にまとめてある。

## ライセンス

GPL-3.0-or-later。詳細は [LICENSE](LICENSE)。

パッケージ（GitHub Release の .deb・.rpm と Nix の flake）が含むマスター辞書 `master-dict.db` は、辞書データ
SKK-JISYO.L（<https://github.com/skk-dev/dict>、コミットは `packaging/build-packages.sh` と `flake.nix` で固定）
から生成した派生物で、SKK-JISYO.L と同じ GPL-2.0-or-later で配る。辞書の出典・ライセンス・コミットは
[DICTIONARY](DICTIONARY) にある。.deb・.rpm は `LICENSE` と `DICTIONARY` を `/usr/share/doc/ibus-sekka/` に、Nix の
パッケージは `share/doc/ibus-sekka/` に入れる。
