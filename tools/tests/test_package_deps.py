"""fcitx5-sekka の .deb・.rpm の libsekka への依存の上限を確かめる（INTENT SC3・E6）。

コンテナでのパッケージのビルドはしない（ルート CI の tools-tests は Nix もコンテナも
持たない）。上限の計算は実際の `fcitx5-sekka/bin/sekka_version.sh --upper-bound` を、
`GITHUB_ACTION_BUILD_SEKKA_VERSION` の行だけを置いた tmp の木で打って確かめる。
`packaging/nfpm.yaml` の依存の行と、`packaging/build-packages.sh` が上限を nFPM に渡すことは
ファイルの中身で確かめる。
"""

import re
import shutil
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
FCITX5_SEKKA = REPO_ROOT / "fcitx5-sekka"
VERSION_SCRIPT = FCITX5_SEKKA / "bin" / "sekka_version.sh"
NFPM_YAML = FCITX5_SEKKA / "packaging" / "nfpm.yaml"
BUILD_PACKAGES = FCITX5_SEKKA / "packaging" / "build-packages.sh"


def _version_script(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["sh", "bin/sekka_version.sh", *args], cwd=root, capture_output=True, text=True, check=False
    )


def _tree(tmp_path: Path, version: str) -> Path:
    root = tmp_path / "fcitx5-sekka"
    (root / "bin").mkdir(parents=True)
    shutil.copy2(VERSION_SCRIPT, root / "bin" / "sekka_version.sh")
    (root / "CMakeLists.txt").write_text(
        f"# GITHUB_ACTION_BUILD_SEKKA_VERSION={version}\n"
        f"pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>={version})\n",
        encoding="utf-8",
    )
    return root


@pytest.mark.parametrize(
    ("version", "upper"),
    [("0.13.0", "0.14"), ("0.9.3", "0.10"), ("1.2.0", "2"), ("0.12.1", "0.13")],
)
def test_e6_upper_bound(tmp_path, version, upper):
    """E6: メジャー 0 は次のマイナー、1 以上は次のメジャー。引数なしの出力は版のまま。"""
    root = _tree(tmp_path, version)
    result = _version_script(root, "--upper-bound")
    assert result.returncode == 0, result.stderr
    assert result.stdout == f"{upper}\n"
    plain = _version_script(root)
    assert plain.returncode == 0
    assert plain.stdout == f"{version}\n"


@pytest.mark.parametrize("version", ["", "0.13", "v0.13.0", "0.13.0.1"])
def test_upper_bound_rejects_malformed_version(tmp_path, version):
    result = _version_script(_tree(tmp_path, version), "--upper-bound")
    assert result.returncode != 0
    assert result.stdout == ""


def test_unknown_argument_fails(tmp_path):
    result = _version_script(_tree(tmp_path, "0.13.0"), "--upper")
    assert result.returncode != 0
    assert result.stdout == ""


def test_real_tree_upper_bound_matches_build_version():
    """実ツリー: 引数なしは GITHUB_ACTION_BUILD_SEKKA_VERSION の1行、上限はその次のマイナー（メジャー）。"""
    text = (FCITX5_SEKKA / "CMakeLists.txt").read_text(encoding="utf-8")
    m = re.search(r"^# GITHUB_ACTION_BUILD_SEKKA_VERSION=(\d+)\.(\d+)\.(\d+)$", text, re.M)
    assert m
    major, minor = int(m.group(1)), int(m.group(2))
    expected = f"0.{minor + 1}" if major == 0 else f"{major + 1}"
    plain = _version_script(FCITX5_SEKKA)
    assert plain.stdout == f"{m.group(1)}.{m.group(2)}.{m.group(3)}\n"
    upper = _version_script(FCITX5_SEKKA, "--upper-bound")
    assert upper.returncode == 0, upper.stderr
    assert upper.stdout == f"{expected}\n"


def _depends(packager: str) -> list:
    """nfpm.yaml の overrides.<packager>.depends の並び（PyYAML に頼らず行で読む）。"""
    lines = NFPM_YAML.read_text(encoding="utf-8").splitlines()
    start = lines.index(f"  {packager}:")
    i = lines.index("    depends:", start)
    deps = []
    for line in lines[i + 1 :]:
        if not line.startswith("      - "):
            break
        deps.append(line[len("      - ") :])
    return deps


def test_nfpm_deb_has_lower_and_upper_bound():
    deps = _depends("deb")
    assert "libsekka (>= ${SEKKA_LIB_VERSION})" in deps
    assert "libsekka (<< ${SEKKA_LIB_UPPER})" in deps


def test_nfpm_rpm_has_lower_and_upper_bound():
    deps = _depends("rpm")
    assert "libsekka >= ${SEKKA_LIB_VERSION}" in deps
    assert "libsekka < ${SEKKA_LIB_UPPER}" in deps


def test_build_packages_passes_upper_bound_to_nfpm():
    text = BUILD_PACKAGES.read_text(encoding="utf-8")
    assert re.search(r"^lib_upper=\$\(sh bin/sekka_version\.sh --upper-bound\)$", text, re.M)
    # nFPM を呼ぶ環境に上限と下限の両方を渡す。
    call = text[text.index('SEKKA_VERSION="$version"') : text.index("nfpm package")]
    assert 'SEKKA_LIB_VERSION="$lib_version"' in call
    assert 'SEKKA_LIB_UPPER="$lib_upper"' in call
    # CMakeLists.txt に上限の行を増やさない（版の縛りは GITHUB_ACTION_BUILD_SEKKA_VERSION の1行）。
    assert "UPPER" not in (FCITX5_SEKKA / "CMakeLists.txt").read_text(encoding="utf-8")
