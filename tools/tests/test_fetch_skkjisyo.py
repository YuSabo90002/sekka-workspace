"""fcitx5-sekka/cmake/FetchSkkJisyo.cmake の期待ハッシュを確かめる回帰テスト（T007）。

以前は `set(SEKKA_SKKJISYO_SHA256 "<hash>" "<説明>")` に `CACHE STRING` が無く、変数が
「ハッシュ;説明文」のリストになって `file(DOWNLOAD ... EXPECTED_HASH ...)` が必ず失敗し、
`-DSEKKA_SKKJISYO_SHA256=…` も通常の変数に隠されて効かなかった。

ネットワークは使わない。最小の CMakeLists.txt で `include(FetchSkkJisyo)` だけを configure する。
- `file://` の偽の取得元と `-DSEKKA_SKKJISYO_SHA256` の上書きで取得が成功する。
- 既定の期待値（`-D` 無し）がちょうど64桁の16進1つで、固定の値と同じ。
- T003 の `fcitx5-sekka/packaging/build-packages.sh` の sed の正規表現で、今もコミットと SHA256 が読める。
"""

import hashlib
import re
import shutil
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
CMAKE_DIR = REPO_ROOT / "fcitx5-sekka" / "cmake"
FETCH_SKK_JISYO = CMAKE_DIR / "FetchSkkJisyo.cmake"
BUILD_PACKAGES = REPO_ROOT / "fcitx5-sekka" / "packaging" / "build-packages.sh"

PINNED_COMMIT = "14a1df7ec8f84410f5fb006978cf00878768150a"
PINNED_SHA256 = "c791f578d1b4040fce282db29bc22b2cc7ea46f83e269fab2e0fa779e2967e40"

pytestmark = pytest.mark.skipif(shutil.which("cmake") is None, reason="cmake が無い")

# include の後に、file(DOWNLOAD) に渡る期待値と取得したファイルの場所を出す。
_CMAKELISTS = """\
cmake_minimum_required(VERSION 3.21)
project(fetch_skkjisyo_probe NONE)
list(APPEND CMAKE_MODULE_PATH "{cmake_dir}")
include(FetchSkkJisyo)
message(STATUS "PROBE_SHA256=[${{SEKKA_SKKJISYO_SHA256}}]")
message(STATUS "PROBE_RAW=[${{_skkjisyo_raw}}]")
"""


def _configure(tmp_path: Path, *defines: str) -> subprocess.CompletedProcess:
    src = tmp_path / "src"
    src.mkdir()
    (src / "CMakeLists.txt").write_text(_CMAKELISTS.format(cmake_dir=CMAKE_DIR.as_posix()), encoding="utf-8")
    return subprocess.run(
        ["cmake", "-S", str(src), "-B", str(tmp_path / "build"), *defines],
        capture_output=True,
        text=True,
        check=False,
    )


def _probe(output: str, name: str) -> str:
    match = re.search(rf"PROBE_{name}=\[(.*)\]", output)
    assert match, f"PROBE_{name} が出ていない:\n{output}"
    return match.group(1)


def test_download_from_file_url_with_overridden_sha256(tmp_path):
    """file:// の偽の取得元と -DSEKKA_SKKJISYO_SHA256 の上書きで取得が成功する。"""
    content = "fake SKK-JISYO.L for T007\n".encode()
    origin = tmp_path / "origin"
    (origin / PINNED_COMMIT).mkdir(parents=True)
    (origin / PINNED_COMMIT / "SKK-JISYO.L").write_bytes(content)
    digest = hashlib.sha256(content).hexdigest()

    result = _configure(
        tmp_path,
        f"-DSEKKA_SKKJISYO_URL_BASE=file://{origin.as_posix()}",
        f"-DSEKKA_SKKJISYO_SHA256={digest}",
    )
    output = result.stdout + result.stderr
    assert result.returncode == 0, f"configure が失敗した:\n{output}"
    assert _probe(output, "SHA256") == digest
    downloaded = Path(_probe(output, "RAW"))
    assert downloaded.read_bytes() == content


def test_default_expected_hash_is_single_sha256(tmp_path):
    """-D 無しの期待値がちょうど64桁の16進1つで、固定の値と同じ（説明文が混ざらない）。"""
    # 既定の取得元に行かないよう、SEKKA_SKKJISYO_SOURCE で取得そのものを飛ばす。
    local = tmp_path / "SKK-JISYO.L"
    local.write_bytes(b"local\n")
    result = _configure(tmp_path, f"-DSEKKA_SKKJISYO_SOURCE={local.as_posix()}")
    output = result.stdout + result.stderr
    assert result.returncode == 0, f"configure が失敗した:\n{output}"
    value = _probe(output, "SHA256")
    assert re.fullmatch(r"[0-9a-f]{64}", value), f"期待値が64桁の16進1つでない: {value!r}"
    assert value == PINNED_SHA256


def test_build_packages_regex_still_reads_pinned_values():
    """build-packages.sh の sed の正規表現で、固定のコミットと SHA256 が今も読める。"""
    script = BUILD_PACKAGES.read_text(encoding="utf-8")
    assert "sed -n 's/^set(SEKKA_SKKJISYO_COMMIT \"\\([0-9a-f]*\\)\".*/\\1/p'" in script
    assert "sed -n 's/^set(SEKKA_SKKJISYO_SHA256 \"\\([0-9a-f]*\\)\".*/\\1/p'" in script

    def sed_read(name: str) -> str:
        result = subprocess.run(
            ["sed", "-n", f's/^set({name} "\\([0-9a-f]*\\)".*/\\1/p', str(FETCH_SKK_JISYO)],
            capture_output=True,
            text=True,
            check=True,
        )
        return result.stdout.strip()

    assert sed_read("SEKKA_SKKJISYO_COMMIT") == PINNED_COMMIT
    assert sed_read("SEKKA_SKKJISYO_SHA256") == PINNED_SHA256
