"""ibus-sekka のパッケージの定義と component の雛形を静的に検査する（M032、E7・E8）。

ネットワークもコンテナも使わない。コンテナで作って入れる確かめは `tools/ibus_packages.sh` と
公開 release の install-check のジョブが持つ。

- E7: `ibus-sekka/packaging/nfpm.yaml` の deb・rpm の中身の置き場所（実行ファイルは
  `/usr/libexec/ibus-engine-sekka`、マスター辞書は 0444、`/usr/share/doc/ibus-sekka/` の LICENSE と
  DICTIONARY）、依存が `ibus` だけで libsekka・fcitx5-sekka を含まないこと。
  `build-packages.sh` の対応イメージ・ファイル名・`cargo update --workspace` が `--locked` の段より前・
  SKK-JISYO.L の固定が `fcitx5-sekka/cmake/FetchSkkJisyo.cmake` と同じこと。
- E8: `ibus-sekka/data/sekka.xml.in` の `<version>` が Cargo.toml の版、`<homepage>` が公開 URL、
  モノレポの URL が無く、`<icon>@ENGINE_ICON@</icon>` と `<exec>@ENGINE_EXEC@ --ibus</exec>` を持つこと。
"""

import re
import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
IBUS = REPO_ROOT / "ibus-sekka"
PACKAGING = IBUS / "packaging"
NFPM = PACKAGING / "nfpm.yaml"
BUILD = PACKAGING / "build-packages.sh"
CHECK = PACKAGING / "check-installed.sh"
COMPONENT = IBUS / "data" / "sekka.xml.in"
FETCH_CMAKE = REPO_ROOT / "fcitx5-sekka" / "cmake" / "FetchSkkJisyo.cmake"
TOOL = REPO_ROOT / "tools" / "ibus_packages.sh"
PUBLIC_URL = "https://github.com/YuSabo90002/ibus-sekka"

EXPECTED_CONTENTS = {
    "/usr/libexec/ibus-engine-sekka": "0755",
    "/usr/share/ibus/component/sekka.xml": "0644",
    "/usr/share/ibus-sekka/master-dict.db": "0444",
    "/usr/share/ibus-sekka/icons/ibus-sekka.svg": "0644",
    "/usr/share/doc/ibus-sekka/LICENSE": "0644",
    "/usr/share/doc/ibus-sekka/DICTIONARY": "0644",
}


def cargo_version() -> str:
    return tomllib.loads((IBUS / "Cargo.toml").read_text(encoding="utf-8"))["package"]["version"]


def nfpm_contents() -> dict[str, tuple[str, str]]:
    """nfpm.yaml の contents を dst → (src, mode) に読む（PyYAML に頼らない素朴な読み）。"""
    text = NFPM.read_text(encoding="utf-8")
    assert "overrides:" not in text, "deb と rpm は同じ中身なので overrides を使わない"
    block = text.split("\ncontents:\n", 1)[1]
    entries: dict[str, tuple[str, str]] = {}
    for item in re.split(r"\n  - ", "\n" + block)[1:]:
        src = re.search(r"^src: (\S+)$", item, re.M)
        dst = re.search(r"^\s*dst: (\S+)$", item, re.M)
        mode = re.search(r"^\s*mode: (\d+)$", item, re.M)
        assert src and dst and mode, item
        entries[dst.group(1)] = (src.group(1), mode.group(1))
    return entries


def nfpm_depends() -> list[str]:
    text = NFPM.read_text(encoding="utf-8")
    block = text.split("\ndepends:\n", 1)[1].split("\n\n", 1)[0]
    return [line.strip()[2:] for line in block.splitlines() if line.strip().startswith("- ")]


def test_E7_中身の置き場所とモード():
    contents = nfpm_contents()
    assert {dst: mode for dst, (_, mode) in contents.items()} == EXPECTED_CONTENTS
    for dst, (src, _) in contents.items():
        assert "/" + src == dst, "段の置き場所と入る先が同じ"


def test_E7_依存はibusだけ():
    assert nfpm_depends() == ["ibus"]
    body = "\n".join(
        line for line in NFPM.read_text(encoding="utf-8").splitlines() if not line.lstrip().startswith("#")
    )
    assert "libsekka" not in body
    assert "fcitx5-sekka" not in body


def test_E7_名前とライセンスと公開URL():
    text = NFPM.read_text(encoding="utf-8")
    assert re.search(r"^name: ibus-sekka$", text, re.M)
    assert re.search(r"^license: GPL-3\.0-or-later AND GPL-2\.0-or-later$", text, re.M)
    assert re.search(rf"^homepage: {re.escape(PUBLIC_URL)}$", text, re.M)
    assert "/usr/share/doc/ibus-sekka/DICTIONARY" in text.split("contents:", 1)[0], "description が告知の場所を指す"


def test_E7_対応イメージとファイル名():
    text = BUILD.read_text(encoding="utf-8")
    assert "  ubuntu:26.04)\n" in text
    assert "  fedora:44 | fedora:45)\n" in text
    assert 'release="1~ubuntu${VERSION_ID}"' in text
    assert 'release="1.fc${VERSION_ID}"' in text
    assert 'package="$out_dir/ibus-sekka_${version}-${release/\\~/.}_amd64.deb"' in text
    assert 'package="$out_dir/ibus-sekka-${version}-${release}.x86_64.rpm"' in text
    tool = TOOL.read_text(encoding="utf-8")
    assert "images=(docker.io/library/ubuntu:26.04 docker.io/library/fedora:44 docker.io/library/fedora:45)" in tool


def test_E7_lockを解き直してからlockedで作る():
    text = BUILD.read_text(encoding="utf-8")
    update = text.index("cargo update --workspace")
    locked = [m.start() for m in re.finditer(r"cargo (build|install)[^\n]*--locked", text)]
    assert len(locked) == 2, "エンジンの build と sekka-dict-tool の install"
    assert update < min(locked)
    assert 'export RUSTUP_TOOLCHAIN="$rust_version"' in text
    assert "rust_version=1.100.1" in text
    assert '--git https://github.com/YuSabo90002/libsekka --tag "$libsekka_tag"' in text


def test_E7_component_は入る先の絶対パスで作る():
    text = BUILD.read_text(encoding="utf-8")
    assert "engine_exec=/usr/libexec/ibus-engine-sekka" in text
    assert "engine_icon=/usr/share/ibus-sekka/icons/ibus-sekka.svg" in text
    assert 's|<exec>@ENGINE_EXEC@ |<exec>$engine_exec |' in text
    assert 's|<icon>@ENGINE_ICON@</icon>|<icon>$engine_icon</icon>|' in text
    check = CHECK.read_text(encoding="utf-8")
    assert "ibus write-cache" in check and "ibus read-cache" in check
    assert "engine=/usr/libexec/ibus-engine-sekka" in check
    assert f"homepage={PUBLIC_URL}" in check


def test_E7_SKKJISYOの固定はFetchSkkJisyoと同じ():
    cmake = FETCH_CMAKE.read_text(encoding="utf-8")
    commit = re.search(r'^set\(SEKKA_SKKJISYO_COMMIT "([0-9a-f]{40})"', cmake, re.M).group(1)
    sha256 = re.search(r'^set\(SEKKA_SKKJISYO_SHA256 "([0-9a-f]{64})"', cmake, re.M).group(1)
    text = BUILD.read_text(encoding="utf-8")
    assert re.findall(r'^SKKJISYO_COMMIT="([0-9a-f]{40})"$', text, re.M) == [commit]
    assert re.findall(r'^SKKJISYO_SHA256="([0-9a-f]{64})"$', text, re.M) == [sha256]
    notice = (IBUS / "DICTIONARY").read_text(encoding="utf-8")
    assert commit in notice
    assert "GPL-2.0-or-later" in notice and "GPL-3.0-or-later" in notice
    assert "development build" not in notice


def test_E8_componentの版と公開URL():
    text = COMPONENT.read_text(encoding="utf-8")
    root = ET.fromstring(text)
    assert root.findtext("version") == cargo_version()
    assert root.findtext("homepage") == PUBLIC_URL
    assert "sekka-workspace" not in text
    assert "\t<exec>@ENGINE_EXEC@ --ibus</exec>\n" in text
    assert f"\t<version>{cargo_version()}</version>\n" in text
    engine = root.find("engines/engine")
    assert engine.findtext("name") == "sekka"
    assert engine.findtext("icon") == "@ENGINE_ICON@"


def test_公開ミラーの木の土台():
    assert (IBUS / ".gitignore").read_text(encoding="utf-8").splitlines() == ["/target", "/result"]
    toolchain = tomllib.loads((IBUS / "rust-toolchain.toml").read_text(encoding="utf-8"))["toolchain"]
    root = tomllib.loads((REPO_ROOT / "rust-toolchain.toml").read_text(encoding="utf-8"))["toolchain"]
    assert toolchain["channel"] == root["channel"]
    assert toolchain["components"] == ["clippy", "rustfmt"]
    assert "targets" not in toolchain
