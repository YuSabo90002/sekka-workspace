"""ibus-sekka の日英の README と `docs/install.md`・`docs/install.en.md` を静的に確かめる（M032 SC1・N1）。

入れ方・入力ソースへの足し方・消し方は `docs/install*.md` にあり、README は要点とリンクだけを持つ。

- 入れ方: リリースのページの URL、`SHA256SUMS` と `sha256sum -c`、deb と rpm のファイル名の形と入れるコマンド、
  NixOS の flake の入力と `i18n.inputMethod.ibus.engines`、Cachix。
- 入力ソースへの足し方と消し方（入力ソースの一覧とパッケージ管理だけで済む）。
- README から同じ言語の `docs/` の文書（install・usage・settings）へのリンク。日本語の README は手確認の手順書にも。
- ライセンス: `GPL-3.0-or-later` と `GPL-2.0-or-later`、`LICENSE` と `DICTIONARY`、パッケージでの置き場所。
- N1: 実デスクトップの入力メソッドの設定を壊す手順（`ibus-daemon --replace`・`dconf write`・`dconf reset`・
  `gsettings set`）を README・docs のどこにも案内しない。
日英の形（見出し・表・コードブロック・切り替えのリンク）が同じことは `test_docs_pairs.py` が縛る。
"""

import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
IBUS = REPO_ROOT / "ibus-sekka"
README_JA = IBUS / "README.md"
README_EN = IBUS / "README.en.md"
READMES = [README_JA, README_EN]
INSTALL_JA = IBUS / "docs" / "install.md"
INSTALL_EN = IBUS / "docs" / "install.en.md"
INSTALLS = [INSTALL_JA, INSTALL_EN]
DOCS = READMES + [IBUS / "docs" / f"{name}{sfx}.md" for name in ("install", "usage", "settings") for sfx in ("", ".en")]

RELEASES_URL = "https://github.com/YuSabo90002/ibus-sekka/releases"
DEB_RE = re.compile(r"ibus-sekka_<[^>]+>-1\.ubuntu26\.04_amd64\.deb")
RPM_RE = {nn: re.compile(rf"ibus-sekka-<[^>]+>-1\.fc{nn}\.x86_64\.rpm") for nn in (44, 45)}
FORBIDDEN = ["ibus-daemon --replace", "ibus-daemon -r", "dconf write", "dconf reset", "dconf load", "gsettings set"]


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _flat(path: Path) -> str:
    """改行とその後の字下げを空白1つにした文（折り返しをまたいで語を探す）。"""
    return re.sub(r"\s*\n[ \t]*", " ", _text(path))


def _links(path: Path) -> set:
    return set(re.findall(r"\]\(([^()\s]+)\)", _text(path)))


@pytest.mark.parametrize("install", INSTALLS, ids=lambda p: p.name)
def test_install_from_release(install):
    """リリースのページから deb・rpm と `SHA256SUMS` を取り、`sha256sum -c` で確かめて apt・dnf で入れる。"""
    text = _text(install)
    assert RELEASES_URL in text
    assert "`SHA256SUMS`" in text
    assert "sha256sum -c --ignore-missing SHA256SUMS" in text
    assert DEB_RE.search(text), "Ubuntu 26.04 の deb のファイル名の形が無い"
    for nn, rpm in RPM_RE.items():
        assert rpm.search(text), f"Fedora {nn} の rpm のファイル名の形が無い"
    assert re.search(r"sudo apt install \./ibus-sekka_<[^>]+>-1\.ubuntu26\.04_amd64\.deb", text)
    assert re.search(r"sudo dnf install \./ibus-sekka-<[^>]+>-1\.fc44\.x86_64\.rpm", text)
    for path in ["/usr/libexec/ibus-engine-sekka", "/usr/share/ibus/component/sekka.xml", "/usr/share/ibus-sekka/master-dict.db"]:
        assert f"`{path}`" in text, f"入る先 {path} が無い"


@pytest.mark.parametrize("install", INSTALLS, ids=lambda p: p.name)
def test_install_on_nixos(install):
    """NixOS は flake の入力に `github:YuSabo90002/ibus-sekka` を足し、`i18n.inputMethod.ibus.engines` に入れる。"""
    text = _text(install)
    assert 'inputs.ibus-sekka.url = "github:YuSabo90002/ibus-sekka";' in text
    assert 'type = "ibus";' in text
    assert "ibus.engines = [ ibus-sekka.packages.x86_64-linux.default ];" in text
    assert "`i18n.inputMethod.ibus.engines`" in text
    assert "nixos-rebuild switch" in text
    assert "https://sekka.cachix.org" in text
    # 公開鍵の値は書かず、Cachix のページの鍵を写すよう案内する（fcitx5-sekka と同じ）。
    assert not re.search(r"sekka\.cachix\.org-1:[A-Za-z0-9+/=]+", text)


@pytest.mark.parametrize("readme", READMES, ids=lambda p: p.name)
def test_readme_points_to_install(readme):
    """README は対応する版・リリースのページと、手順の文書へのリンクを持つ。"""
    text = _text(readme)
    assert RELEASES_URL in text
    for word in ["Ubuntu 26.04", "Fedora 44", "Fedora 45", "NixOS"]:
        assert word in text, word


def test_add_input_source():
    """入力ソースへの足し方は GNOME の設定の画面（と `ibus-setup`）。"""
    ja = _flat(INSTALL_JA)
    assert "設定 → キーボード → 入力ソース → ＋" in ja and "日本語 → Sekka" in ja
    assert "`ibus-setup`" in ja
    en = _flat(INSTALL_EN)
    assert "Settings → Keyboard → Input Sources → +" in en and "Japanese → Sekka" in en
    assert "`ibus-setup`" in en


@pytest.mark.parametrize("install", INSTALLS, ids=lambda p: p.name)
def test_uninstall(install):
    """消し方は入力ソースから外し、パッケージ管理（NixOS は engines から外す）で消す。ユーザー辞書と設定は残る。"""
    text = _text(install)
    assert "sudo apt remove ibus-sekka" in text
    assert "sudo dnf remove ibus-sekka" in text
    assert "`~/.local/share/fcitx5/sekka/user-dict.db`" in text
    assert "`~/.config/ibus-sekka/config.json`" in text


def test_links_to_usage_docs():
    """README は同じ言語の install・usage・settings へ、日本語の README は手確認の手順書へもリンクする。"""
    ja = _links(README_JA)
    en = _links(README_EN)
    for name in ("install", "usage", "settings"):
        assert f"docs/{name}.md" in ja and f"docs/{name}.en.md" in en
        assert f"docs/{name}.md" not in en
    assert "docs/manual-check.md" in ja
    for path in DOCS:
        for target in _links(path):
            assert not target.startswith("../../"), f"{path.name}: モノレポの相対パスへのリンク {target!r}"


@pytest.mark.parametrize("readme", READMES, ids=lambda p: p.name)
def test_license(readme):
    """エンジンは GPL-3.0-or-later（`LICENSE`）、マスター辞書は GPL-2.0-or-later（`DICTIONARY`）で、置き場所を書く。"""
    text = _flat(readme)
    assert "GPL-3.0-or-later" in text and "](LICENSE)" in text
    assert "GPL-2.0-or-later" in text and "](DICTIONARY)" in text
    assert "SKK-JISYO.L" in text
    assert "`/usr/share/doc/ibus-sekka/`" in text
    assert (IBUS / "LICENSE").is_file() and (IBUS / "DICTIONARY").is_file()


@pytest.mark.parametrize("path", DOCS, ids=lambda p: p.name)
def test_no_commands_that_touch_desktop_settings(path):
    """N1: 実デスクトップの入力メソッドの設定を直接書き換える手順を案内しない。"""
    text = _text(path)
    for word in FORBIDDEN:
        assert word not in text, f"{path.name} に {word!r} がある"
