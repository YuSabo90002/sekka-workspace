"""版上げのコマンド（tools/bump_version.py）を tmp の木で確かめる（INTENT SC4・E7〜E10）。

木は `git archive f16c486`（libsekka 0.12.1・fcitx5-sekka 0.12.1、flake.lock あり）を tmp に
書き出して作り（SONAME を書いた `libsekka/docs/install*.md` は README を分けた後のファイルなので、
今のものを SONAME だけ BASE の版に替えて足す）、コマンドを subprocess で `--root <tmp>` 付きで打つ。PLAN.md の Surface
contract の Walkthrough 1〜4 をなぞる。
- E7: パッチ版だけの上げでは SONAME の箇所を書き換えない。
- E8: `X.Y.Z` の形でない版・引数なしは何も書き換えずに 0 以外。
- E9: 今と同じ版・より古い版は何も書き換えずに 0 以外（2回目で metainfo の行が増えない）。
- E10（held-out）: fcitx5-sekka で依存する libsekka の版だけ、自分の版だけを上げると、
  それぞれ変えるべき箇所だけが変わる。
- M028 E9（held-out）: windows-sekka の枝（`test_e9_` で始まるテスト）。自分の版・`--libsekka`・
  両方で書き換わる行がちょうどその行だけで、誤りの版では何も書き換えずに 0 以外。
"""

import datetime
import io
import re
import subprocess
import sys
import tarfile
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
COMMAND = REPO_ROOT / "tools" / "bump_version.py"
BASE = "f16c48654934f1514258aab4ae57966204fe9eff"
EXPORTED = ["libsekka", "fcitx5-sekka", ".github/ci/packages.sh"]

SONAME_FILES = [
    "libsekka/docs/install.md",
    "libsekka/docs/install.en.md",
    ".github/ci/packages.sh",
    "fcitx5-sekka/packaging/nfpm.yaml",
]
CMAKELISTS = "fcitx5-sekka/CMakeLists.txt"
METAINFO = "fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in"
FLAKE_NIX = "fcitx5-sekka/flake.nix"
FLAKE_LOCK = "fcitx5-sekka/flake.lock"
# README を docs/ に分けた後に SONAME を書いているファイル。BASE の木には無いので、今の
# ファイルを、SONAME を BASE の版のものに替えて木に足す。
SPLIT_DOCS = ["libsekka/docs/install.md", "libsekka/docs/install.en.md"]


@pytest.fixture(scope="module")
def base_archive() -> bytes:
    return subprocess.run(
        ["git", "archive", BASE, *EXPORTED],
        cwd=REPO_ROOT,
        capture_output=True,
        check=True,
    ).stdout


@pytest.fixture
def tree(tmp_path, base_archive) -> Path:
    root = tmp_path / "tree"
    root.mkdir()
    with tarfile.open(fileobj=io.BytesIO(base_archive)) as tar:
        if hasattr(tarfile, "data_filter"):
            tar.extractall(root, filter="data")
        else:
            tar.extractall(root)
    current_soname = _base_soname((REPO_ROOT / "libsekka/Cargo.toml").read_text(encoding="utf-8"))
    base_soname = _base_soname((root / "libsekka/Cargo.toml").read_text(encoding="utf-8"))
    for rel in SPLIT_DOCS:
        text = (REPO_ROOT / rel).read_text(encoding="utf-8")
        assert current_soname in text, rel
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text.replace(current_soname, base_soname), encoding="utf-8")
    return root


def _run(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(COMMAND), "--root", str(root), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def _snapshot(root: Path) -> dict:
    return {
        p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()
    }


def _text(root: Path, rel: str) -> str:
    return (root / rel).read_text(encoding="utf-8")


def _changed(before: dict, after: dict) -> set:
    keys = set(before) | set(after)
    return {k for k in keys if before.get(k) != after.get(k)}


def _base_soname(cargo_toml: str) -> str:
    """fixture の木の libsekka/Cargo.toml の版から、その版の SONAME（libsekka.so.0.<minor>）を組み立てる。"""
    m = re.search(r'^version = "([0-9]+)\.([0-9]+)\.[0-9]+"$', cargo_toml, re.M)
    assert m, "libsekka/Cargo.toml に version が無い"
    major, minor = m.group(1), m.group(2)
    return f"libsekka.so.{major}" if major != "0" else f"libsekka.so.0.{minor}"


def _changed_lines(before: bytes, after: bytes) -> list:
    """行の対応が崩れない書き換え（同じ行数）で、変わった行の (前, 後) の一覧。"""
    a = before.decode("utf-8").splitlines()
    b = after.decode("utf-8").splitlines()
    assert len(a) == len(b)
    return [(x, y) for x, y in zip(a, b) if x != y]


# --- Walkthrough 1: libsekka 0.13.0、2回目は誤り ------------------------------------------


def test_libsekka_minor_bump_rewrites_versions_and_soname(tree):
    before = _snapshot(tree)
    result = _run(tree, "libsekka", "0.13.0")
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == [
        "libsekka/Cargo.toml",
        "libsekka/Cargo.lock",
        *SONAME_FILES,
    ]
    after = _snapshot(tree)
    assert _changed(before, after) == {"libsekka/Cargo.toml", "libsekka/Cargo.lock", *SONAME_FILES}
    old_soname = _base_soname(before["libsekka/Cargo.toml"].decode("utf-8"))
    assert old_soname != "libsekka.so.0.13"

    assert _changed_lines(before["libsekka/Cargo.toml"], after["libsekka/Cargo.toml"]) == [
        ('version = "0.12.1"', 'version = "0.13.0"')
    ]
    # Cargo.lock は sekka の項の version の1行だけ（E2）。
    assert _changed_lines(before["libsekka/Cargo.lock"], after["libsekka/Cargo.lock"]) == [
        ('version = "0.12.1"', 'version = "0.13.0"')
    ]
    assert re.search(r'^name = "sekka"\nversion = "0\.13\.0"$', _text(tree, "libsekka/Cargo.lock"), re.M)
    for rel in SONAME_FILES:
        text = _text(tree, rel)
        assert "libsekka.so.0.13" in text, rel
        assert old_soname not in text, rel
        for old, new in _changed_lines(before[rel], after[rel]):
            assert old.replace(old_soname, "libsekka.so.0.13") == new


def test_libsekka_same_version_twice_fails_without_changes(tree):
    assert _run(tree, "libsekka", "0.13.0").returncode == 0
    before = _snapshot(tree)
    result = _run(tree, "libsekka", "0.13.0")
    assert result.returncode != 0
    assert result.stdout == ""
    assert "0.13.0" in result.stderr
    assert _snapshot(tree) == before


# --- Walkthrough 2: fcitx5-sekka 0.13.0 と依存 0.13.0 ----------------------------------------


def test_fcitx5_sekka_bump_with_libsekka(tree):
    before = _snapshot(tree)
    result = _run(tree, "fcitx5-sekka", "0.13.0", "--libsekka", "0.13.0", "--date", "2026-12-07")
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == [CMAKELISTS, METAINFO, FLAKE_NIX, FLAKE_LOCK]
    after = _snapshot(tree)
    assert _changed(before, after) == {CMAKELISTS, METAINFO, FLAKE_NIX, FLAKE_LOCK}
    assert not (tree / FLAKE_LOCK).exists()

    assert sorted(_changed_lines(before[CMAKELISTS], after[CMAKELISTS])) == sorted(
        [
            (
                "project(fcitx5-sekka VERSION 0.12.1 LANGUAGES CXX)",
                "project(fcitx5-sekka VERSION 0.13.0 LANGUAGES CXX)",
            ),
            ("# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.12.1", "# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.13.0"),
            (
                "pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.12.1)",
                "pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.13.0)",
            ),
        ]
    )
    assert _changed_lines(before[FLAKE_NIX], after[FLAKE_NIX]) == [
        (
            '    libsekka.url = "github:YuSabo90002/libsekka/v0.12.1";',
            '    libsekka.url = "github:YuSabo90002/libsekka/v0.13.0";',
        )
    ]
    # metainfo は <releases> の直後に1行足すだけ（E4）。
    old_lines = before[METAINFO].decode("utf-8").splitlines()
    new_lines = after[METAINFO].decode("utf-8").splitlines()
    i = old_lines.index("  <releases>")
    assert new_lines[: i + 1] == old_lines[: i + 1]
    assert new_lines[i + 1] == '    <release version="0.13.0" date="2026-12-07"/>'
    assert new_lines[i + 2 :] == old_lines[i + 1 :]

    # lock が無い木で libsekka のタグの検査が通る（E5）。
    check = subprocess.run(
        ["sh", "bin/check_libsekka_tag.sh"],
        cwd=tree / "fcitx5-sekka",
        capture_output=True,
        text=True,
        check=False,
    )
    assert check.returncode == 0, check.stderr

    # 2回目は同じ版なので誤りで、metainfo の行が増えない（E9）。
    again = _run(tree, "fcitx5-sekka", "0.13.0", "--libsekka", "0.13.0", "--date", "2026-12-07")
    assert again.returncode != 0
    assert _snapshot(tree) == after
    assert _text(tree, METAINFO).count('<release version="0.13.0"') == 1


def test_fcitx5_sekka_date_defaults_to_today(tree):
    result = _run(tree, "fcitx5-sekka", "0.12.2")
    assert result.returncode == 0, result.stderr
    today = datetime.date.today().isoformat()
    assert f'    <release version="0.12.2" date="{today}"/>' in _text(tree, METAINFO).splitlines()


# --- Walkthrough 3: パッチ版（E7）と誤り（E8・E9） ------------------------------------------


def test_libsekka_patch_bump_keeps_soname(tree):
    old_soname = _base_soname(_text(tree, "libsekka/Cargo.toml"))
    before = _snapshot(tree)
    result = _run(tree, "libsekka", "0.12.2")
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == ["libsekka/Cargo.toml", "libsekka/Cargo.lock"]
    after = _snapshot(tree)
    assert _changed(before, after) == {"libsekka/Cargo.toml", "libsekka/Cargo.lock"}
    for rel in SONAME_FILES:
        assert old_soname in _text(tree, rel)


def test_libsekka_major_bump_uses_major_soname(tree):
    old_soname = _base_soname(_text(tree, "libsekka/Cargo.toml"))
    result = _run(tree, "libsekka", "1.0.0")
    assert result.returncode == 0, result.stderr
    for rel in SONAME_FILES:
        text = _text(tree, rel)
        assert "libsekka.so.1" in text, rel
        assert old_soname not in text, rel


@pytest.mark.parametrize(
    "version", ["0.13", "v0.13.0", "0.13.0-rc1", "0.012.1", "0.12.0", "0.12.1", "0.11.9", ""]
)
def test_libsekka_rejects_bad_or_old_version(tree, version):
    before = _snapshot(tree)
    result = _run(tree, "libsekka", version)
    assert result.returncode != 0
    assert result.stdout == ""
    assert result.stderr.strip()
    assert _snapshot(tree) == before


@pytest.mark.parametrize(
    "args",
    [
        ["0.13"],
        ["v0.13.0"],
        ["0.13.0-rc1"],
        ["0.12.1"],
        ["0.12.0"],
        ["--libsekka", "0.13"],
        ["--libsekka", "0.12.1"],
        ["--libsekka", "0.11.0"],
        # 自分の版は正しくても、依存が古ければ何も書かない（途中で半分だけ変わらない）。
        ["0.13.0", "--libsekka", "0.12.0"],
        ["0.13.0", "--libsekka", "0.13.0", "--date", "2026/12/07"],
        ["0.13.0", "--date", "2026-02-30"],
        ["--libsekka", "0.13.0", "--date", "2026-12-07"],
        [],
    ],
)
def test_fcitx5_sekka_rejects_without_changes(tree, args):
    before = _snapshot(tree)
    result = _run(tree, "fcitx5-sekka", *args)
    assert result.returncode != 0
    assert result.stdout == ""
    assert result.stderr.strip()
    assert _snapshot(tree) == before


def test_no_arguments_prints_usage(tree):
    before = _snapshot(tree)
    result = _run(tree)
    assert result.returncode != 0
    assert "usage" in result.stderr
    assert _snapshot(tree) == before


# --- Walkthrough 4: 片方ずつの指定（E10、held-out） -----------------------------------------


def test_e10_libsekka_dependency_only(tree):
    """E10: 依存する libsekka の版だけを上げると、自分の版と metainfo は変わらない。"""
    before = _snapshot(tree)
    result = _run(tree, "fcitx5-sekka", "--libsekka", "0.12.2")
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == [CMAKELISTS, FLAKE_NIX, FLAKE_LOCK]
    after = _snapshot(tree)
    assert _changed(before, after) == {CMAKELISTS, FLAKE_NIX, FLAKE_LOCK}
    assert sorted(_changed_lines(before[CMAKELISTS], after[CMAKELISTS])) == sorted(
        [
            ("# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.12.1", "# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.12.2"),
            (
                "pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.12.1)",
                "pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.12.2)",
            ),
        ]
    )
    assert "project(fcitx5-sekka VERSION 0.12.1 LANGUAGES CXX)" in _text(tree, CMAKELISTS)
    assert 'libsekka.url = "github:YuSabo90002/libsekka/v0.12.2";' in _text(tree, FLAKE_NIX)
    assert after.get(METAINFO) == before[METAINFO]
    assert not (tree / FLAKE_LOCK).exists()


def test_e10_own_version_only(tree):
    """E10: 自分の版だけを上げると、依存の箇所と flake.nix・flake.lock は変わらない。"""
    before = _snapshot(tree)
    result = _run(tree, "fcitx5-sekka", "0.12.2", "--date", "2026-12-07")
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == [CMAKELISTS, METAINFO]
    after = _snapshot(tree)
    assert _changed(before, after) == {CMAKELISTS, METAINFO}
    assert _changed_lines(before[CMAKELISTS], after[CMAKELISTS]) == [
        (
            "project(fcitx5-sekka VERSION 0.12.1 LANGUAGES CXX)",
            "project(fcitx5-sekka VERSION 0.12.2 LANGUAGES CXX)",
        )
    ]
    assert '    <release version="0.12.2" date="2026-12-07"/>' in _text(tree, METAINFO).splitlines()
    assert (tree / FLAKE_LOCK).exists()


# --- windows-sekka/Cargo.lock の sekka の版（M024 SC8） ----------------------------------------

WINDOWS_LOCK = "windows-sekka/Cargo.lock"


def _windows_lock(sekka_entry: str) -> str:
    """windows-sekka の lock の形（sekka の項の前後に別の項）を組み立てる。"""
    return (
        "# This file is automatically @generated by Cargo.\n"
        "# It is not intended for manual editing.\n"
        "version = 4\n"
        "\n"
        "[[package]]\n"
        'name = "memmap2"\n'
        'version = "0.9.5"\n'
        "\n"
        f"{sekka_entry}"
        "\n"
        "[[package]]\n"
        'name = "sekka-server"\n'
        'version = "0.1.0"\n'
        "dependencies = [\n"
        ' "sekka",\n'
        "]\n"
    )


SEKKA_ENTRY = '[[package]]\nname = "sekka"\nversion = "0.12.1"\ndependencies = [\n "memmap2",\n]\n'


def test_libsekka_bump_rewrites_windows_sekka_lock(tree):
    (tree / "windows-sekka").mkdir()
    (tree / WINDOWS_LOCK).write_text(_windows_lock(SEKKA_ENTRY), encoding="utf-8")
    before = _snapshot(tree)
    result = _run(tree, "libsekka", "0.12.2")
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == ["libsekka/Cargo.toml", "libsekka/Cargo.lock", WINDOWS_LOCK]
    after = _snapshot(tree)
    assert _changed(before, after) == {"libsekka/Cargo.toml", "libsekka/Cargo.lock", WINDOWS_LOCK}
    assert _changed_lines(before[WINDOWS_LOCK], after[WINDOWS_LOCK]) == [
        ('version = "0.12.1"', 'version = "0.12.2"')
    ]
    assert re.search(r'^name = "sekka"\nversion = "0\.12\.2"$', _text(tree, WINDOWS_LOCK), re.M)


def test_libsekka_bump_fails_without_sekka_entry_in_windows_lock(tree):
    (tree / "windows-sekka").mkdir()
    (tree / WINDOWS_LOCK).write_text(_windows_lock(""), encoding="utf-8")
    before = _snapshot(tree)
    result = _run(tree, "libsekka", "0.13.0")
    assert result.returncode != 0
    assert result.stdout == ""
    assert WINDOWS_LOCK in result.stderr
    assert _snapshot(tree) == before


def test_libsekka_bump_skips_missing_windows_lock(tree):
    assert not (tree / WINDOWS_LOCK).exists()
    result = _run(tree, "libsekka", "0.12.2")
    assert result.returncode == 0, result.stderr
    assert WINDOWS_LOCK not in result.stdout
    assert not (tree / WINDOWS_LOCK).exists()


# --- windows-sekka の枝（M028 SC4・E9、held-out） ----------------------------------------
#
# BASE の木には windows-sekka が無い（上の「lock が無ければ飛ばす」のテストがそれに頼る）ので、
# windows-sekka の枝は別の木で確かめる。WINDOWS_BASE は M027 の取り込み（windows-sekka 0.1.0、
# 依存は tag = "v0.13.0"、libsekka 0.14.0 で windows-sekka/Cargo.lock の sekka の項と同じ版）。
# その木の tsf-testhost にも依存の行があるが、#54 で依存を外したので版上げの対象は4つ（tsf-testhost は変わらない）。

WINDOWS_BASE = "79c54f981b7b944c39fd604ec3f123fdf7a649ba"
WINDOWS_MEMBERS = ["config", "imm-probe", "protocol", "server", "settings", "testsupport", "tip", "tsf-testhost"]
WINDOWS_EXPORTED = [
    "libsekka",
    "fcitx5-sekka",
    ".github/ci/packages.sh",
    "windows-sekka/Cargo.toml",
    WINDOWS_LOCK,
    *[f"windows-sekka/{m}/Cargo.toml" for m in WINDOWS_MEMBERS],
]
WINDOWS_TOML = "windows-sekka/Cargo.toml"
WINDOWS_DEP_FILES = [
    "windows-sekka/config/Cargo.toml",
    "windows-sekka/server/Cargo.toml",
    "windows-sekka/settings/Cargo.toml",
    "windows-sekka/tip/Cargo.toml",
]
WINDOWS_CRATES = [
    "sekka-config",
    "sekka-imm-probe",
    "sekka-protocol",
    "sekka-server",
    "sekka-settings",
    "sekka-testsupport",
    "sekka-tip",
    "sekka-tsf-testhost",
]


def _dep_line(version: str) -> str:
    return f'sekka = {{ git = "https://github.com/YuSabo90002/libsekka", tag = "v{version}" }}'


@pytest.fixture(scope="module")
def windows_archive() -> bytes:
    return subprocess.run(
        ["git", "archive", WINDOWS_BASE, *WINDOWS_EXPORTED],
        cwd=REPO_ROOT,
        capture_output=True,
        check=True,
    ).stdout


@pytest.fixture
def wtree(tmp_path, windows_archive) -> Path:
    root = tmp_path / "wtree"
    root.mkdir()
    with tarfile.open(fileobj=io.BytesIO(windows_archive)) as tar:
        if hasattr(tarfile, "data_filter"):
            tar.extractall(root, filter="data")
        else:
            tar.extractall(root)
    return root


def _lock_versions(lock: str) -> dict:
    return dict(re.findall(r'^\[\[package\]\]\nname = "([^"]+)"\nversion = "([^"]+)"$', lock, re.M))


def test_e9_windows_sekka_fixture_matches_libsekka(wtree):
    """fixture の前提: libsekka の版と windows-sekka/Cargo.lock の sekka の項の版が同じ。"""
    lib = re.search(r'^version = "([^"]+)"$', _text(wtree, "libsekka/Cargo.toml"), re.M).group(1)
    assert _lock_versions(_text(wtree, WINDOWS_LOCK))["sekka"] == lib
    for rel in WINDOWS_DEP_FILES:
        assert _dep_line("0.13.0") in _text(wtree, rel).splitlines(), rel


def test_e9_windows_sekka_own_version_only(wtree):
    """E9: 自分の版だけ。Cargo.toml の1行と lock の8つの crate の版だけが変わり、sekka は変わらない。"""
    before = _snapshot(wtree)
    result = _run(wtree, "windows-sekka", "0.1.1")
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == [WINDOWS_TOML, WINDOWS_LOCK]
    after = _snapshot(wtree)
    assert _changed(before, after) == {WINDOWS_TOML, WINDOWS_LOCK}
    assert _changed_lines(before[WINDOWS_TOML], after[WINDOWS_TOML]) == [
        ('version = "0.1.0"', 'version = "0.1.1"')
    ]
    assert _changed_lines(before[WINDOWS_LOCK], after[WINDOWS_LOCK]) == [
        ('version = "0.1.0"', 'version = "0.1.1"')
    ] * len(WINDOWS_CRATES)
    old = _lock_versions(before[WINDOWS_LOCK].decode("utf-8"))
    new = _lock_versions(after[WINDOWS_LOCK].decode("utf-8"))
    for name in WINDOWS_CRATES:
        assert (old[name], new[name]) == ("0.1.0", "0.1.1"), name
    assert new["sekka"] == old["sekka"]
    assert {k for k in new if new[k] != old[k]} == set(WINDOWS_CRATES)


def test_e9_windows_sekka_libsekka_only(wtree):
    """E9: --libsekka だけ。4つの Cargo.toml のタグの行だけが変わり、SONAME の箇所は変わらない。"""
    before = _snapshot(wtree)
    result = _run(wtree, "windows-sekka", "--libsekka", "0.14.0")
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == WINDOWS_DEP_FILES
    after = _snapshot(wtree)
    assert _changed(before, after) == set(WINDOWS_DEP_FILES)
    for rel in WINDOWS_DEP_FILES:
        assert _changed_lines(before[rel], after[rel]) == [(_dep_line("0.13.0"), _dep_line("0.14.0"))], rel


def test_e9_windows_sekka_both(wtree):
    """E9: 両方。Cargo.toml・lock・4つの Cargo.toml が変わり、ほかは変わらない。"""
    before = _snapshot(wtree)
    result = _run(wtree, "windows-sekka", "0.2.0", "--libsekka", "0.14.0")
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == [WINDOWS_TOML, WINDOWS_LOCK, *WINDOWS_DEP_FILES]
    after = _snapshot(wtree)
    assert _changed(before, after) == {WINDOWS_TOML, WINDOWS_LOCK, *WINDOWS_DEP_FILES}
    assert _changed_lines(before[WINDOWS_TOML], after[WINDOWS_TOML]) == [
        ('version = "0.1.0"', 'version = "0.2.0"')
    ]
    assert len(_changed_lines(before[WINDOWS_LOCK], after[WINDOWS_LOCK])) == len(WINDOWS_CRATES)
    for rel in WINDOWS_DEP_FILES:
        assert _changed_lines(before[rel], after[rel]) == [(_dep_line("0.13.0"), _dep_line("0.14.0"))], rel


@pytest.mark.parametrize(
    "args",
    [
        ["0.1"],
        ["v0.1.1"],
        ["0.1.1-rc1"],
        ["0.1.0"],
        ["0.0.9"],
        ["--libsekka", "0.14"],
        ["--libsekka", "v0.14.0"],
        ["--libsekka", "0.13.0"],
        ["--libsekka", "0.12.1"],
        # 自分の版は正しくても、依存が今と同じなら何も書かない（途中で半分だけ変わらない）。
        ["0.1.1", "--libsekka", "0.13.0"],
        ["0.1.0", "--libsekka", "0.14.0"],
        ["0.1.1", "--date", "2026-12-12"],
        [],
    ],
)
def test_e9_windows_sekka_rejects_without_changes(wtree, args):
    before = _snapshot(wtree)
    result = _run(wtree, "windows-sekka", *args)
    assert result.returncode != 0
    assert result.stdout == ""
    assert result.stderr.strip()
    assert _snapshot(wtree) == before


def test_e9_windows_sekka_rejects_mismatched_tags(wtree):
    """E10 の形: 4つのタグがそろっていなければ、--libsekka は何も書き換えない。"""
    rel = WINDOWS_DEP_FILES[2]
    path = wtree / rel
    path.write_text(_text(wtree, rel).replace(_dep_line("0.13.0"), _dep_line("0.12.1")), encoding="utf-8")
    before = _snapshot(wtree)
    result = _run(wtree, "windows-sekka", "--libsekka", "0.14.0")
    assert result.returncode != 0
    assert result.stdout == ""
    assert "0.12.1" in result.stderr
    assert _snapshot(wtree) == before


def test_e9_windows_sekka_rejects_missing_dependency_line(wtree):
    """E10 の形: 4つのうち1つに依存の行が無ければ、--libsekka は何も書き換えない。"""
    rel = WINDOWS_DEP_FILES[0]
    path = wtree / rel
    path.write_text(_text(wtree, rel).replace(_dep_line("0.13.0") + "\n", ""), encoding="utf-8")
    before = _snapshot(wtree)
    result = _run(wtree, "windows-sekka", "--libsekka", "0.14.0")
    assert result.returncode != 0
    assert result.stdout == ""
    assert rel in result.stderr
    assert _snapshot(wtree) == before


# --- N1: コミット・push・タグ・gh を使わない -----------------------------------------------


def test_command_does_not_commit_push_tag_or_call_gh():
    source = COMMAND.read_text(encoding="utf-8")
    assert not re.search(r"git (commit|push|tag)|\"gh\"|gh (pr|release|api)", source)
    assert "subprocess" not in source
