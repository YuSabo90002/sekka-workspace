"""公開 fcitx5-sekka の flake（fcitx5-sekka/flake.nix）と libsekka のタグの検査を静的に確かめる（INTENT SC2・E2・E4）。

ルート CI の tools-tests は Nix を持たないので、nix を呼ばずにファイルの中身と
`fcitx5-sekka/bin/check_libsekka_tag.sh` の終了コードだけを見る。
- E4（held-out）: flake.nix が固定する libsekka のタグ（と flake.lock があればその
  `original.ref`）が `GITHUB_ACTION_BUILD_SEKKA_VERSION` と同じ版であること。実ツリーでは
  検査が通り、片方だけ版を変えた tmp のコピーと、食い違う flake.lock を置いた tmp の
  コピーでは exit 1 になる。
- nixpkgs は `libsekka/nixpkgs` に follows する（自分の nixpkgs を別に固定しない）。
- 辞書のコミット・SHA256 が `cmake/FetchSkkJisyo.cmake` と同じ（二重管理のずれを落とす）。
- flake.nix がサブツリーの外（`../`）を参照しない（公開ミラーで壊れない）。
"""

import json
import re
import shutil
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
FCITX5_SEKKA = REPO_ROOT / "fcitx5-sekka"
FLAKE_NIX = FCITX5_SEKKA / "flake.nix"
FETCH_SKK_JISYO = FCITX5_SEKKA / "cmake" / "FetchSkkJisyo.cmake"
CHECK_SCRIPT = Path("bin") / "check_libsekka_tag.sh"

# 検査スクリプトが読むファイルだけを tmp に写す。
_COPIED = ["CMakeLists.txt", "flake.nix", "bin/sekka_version.sh", "bin/check_libsekka_tag.sh"]


def _flake_text() -> str:
    return FLAKE_NIX.read_text(encoding="utf-8")


def _sekka_version() -> str:
    text = (FCITX5_SEKKA / "CMakeLists.txt").read_text(encoding="utf-8")
    m = re.search(r"^# GITHUB_ACTION_BUILD_SEKKA_VERSION=(\S+)$", text, re.M)
    assert m, "CMakeLists.txt に GITHUB_ACTION_BUILD_SEKKA_VERSION の行が無い"
    return m.group(1)


def _run_check(root: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["sh", str(CHECK_SCRIPT)], cwd=root, capture_output=True, text=True, check=False
    )


def _copy_tree(tmp_path: Path) -> Path:
    dst = tmp_path / "fcitx5-sekka"
    for rel in _COPIED:
        (dst / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(FCITX5_SEKKA / rel, dst / rel)
    return dst


def _replace(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert old in text, f"{path.name} に {old!r} が無い"
    path.write_text(text.replace(old, new), encoding="utf-8")


def _write_lock(root: Path, ref: str) -> None:
    lock = {
        "nodes": {
            "libsekka": {
                "locked": {"owner": "YuSabo90002", "repo": "libsekka", "type": "github"},
                "original": {"owner": "YuSabo90002", "ref": ref, "repo": "libsekka", "type": "github"},
            },
            "root": {"inputs": {"libsekka": "libsekka", "nixpkgs": ["libsekka", "nixpkgs"]}},
        },
        "root": "root",
        "version": 7,
    }
    (root / "flake.lock").write_text(json.dumps(lock, indent=2), encoding="utf-8")


def test_e4_check_passes_on_real_tree():
    """E4: 実ツリーでは flake.nix のタグが v + GITHUB_ACTION_BUILD_SEKKA_VERSION と一致し、検査が exit 0。"""
    assert f'libsekka.url = "github:YuSabo90002/libsekka/v{_sekka_version()}";' in _flake_text()
    result = _run_check(FCITX5_SEKKA)
    assert result.returncode == 0, result.stderr


def test_e4_check_fails_when_only_cmake_version_changes(tmp_path):
    """E4: GITHUB_ACTION_BUILD_SEKKA_VERSION だけを変えると exit 1。"""
    root = _copy_tree(tmp_path)
    version = _sekka_version()
    _replace(
        root / "CMakeLists.txt",
        f"# GITHUB_ACTION_BUILD_SEKKA_VERSION={version}",
        "# GITHUB_ACTION_BUILD_SEKKA_VERSION=99.0.0",
    )
    result = _run_check(root)
    assert result.returncode == 1
    assert "v99.0.0" in result.stderr


def test_e4_check_fails_when_only_flake_tag_changes(tmp_path):
    """E4: flake.nix の libsekka のタグだけを変えると exit 1。"""
    root = _copy_tree(tmp_path)
    _replace(
        root / "flake.nix",
        f"github:YuSabo90002/libsekka/v{_sekka_version()}",
        "github:YuSabo90002/libsekka/v99.0.0",
    )
    result = _run_check(root)
    assert result.returncode == 1
    assert "v99.0.0" in result.stderr


def test_e4_check_reads_flake_lock(tmp_path):
    """E4: flake.lock の libsekka の original.ref が食い違うと exit 1、一致すれば exit 0。"""
    root = _copy_tree(tmp_path)
    expected = f"v{_sekka_version()}"
    _write_lock(root, expected)
    ok = _run_check(root)
    assert ok.returncode == 0, ok.stderr
    _write_lock(root, "v99.0.0")
    result = _run_check(root)
    assert result.returncode == 1
    assert "flake.lock" in result.stderr


def test_nixpkgs_follows_libsekka():
    """nixpkgs は libsekka の nixpkgs に follows し、自分の nixpkgs の URL を持たない。"""
    text = _flake_text()
    assert 'nixpkgs.follows = "libsekka/nixpkgs";' in text
    assert "nixpkgs.url" not in text


def test_dictionary_pin_matches_fetch_skk_jisyo():
    """辞書の取得（fetchurl）のコミット・SHA256 が FetchSkkJisyo.cmake の値と同じ（E2）。"""
    cmake = FETCH_SKK_JISYO.read_text(encoding="utf-8")
    commit = re.search(r'set\(SEKKA_SKKJISYO_COMMIT "([0-9a-f]{40})"', cmake).group(1)
    sha256 = re.search(r'set\(SEKKA_SKKJISYO_SHA256 "([0-9a-f]{64})"', cmake).group(1)
    text = _flake_text()
    commits = re.findall(r'skkJisyoCommit\s*=\s*"([0-9a-f]+)";', text)
    hashes = re.findall(r'sha256\s*=\s*"([0-9a-f]+)";', text)
    assert commits == [commit], f"flake.nix のコミット {commits} が FetchSkkJisyo.cmake の {commit} と違う"
    assert hashes == [sha256], f"flake.nix の SHA256 {hashes} が FetchSkkJisyo.cmake の {sha256} と違う"
    assert "raw.githubusercontent.com/skk-dev/dict/${skkJisyoCommit}/SKK-JISYO.L" in text
    # CMake の file(DOWNLOAD) を走らせないよう、取得済みのファイルを渡す。
    assert "-DSEKKA_SKKJISYO_SOURCE=${skkJisyoL}" in text


def test_flake_does_not_leave_subtree():
    """flake.nix がサブツリーの外（`../`）を参照しない。"""
    assert "../" not in _flake_text()
