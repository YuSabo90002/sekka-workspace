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

- M032 E12（held-out）: ibus-sekka の枝（`test_e12_` で始まるテスト）。自分の版で Cargo.toml・
  sekka.xml.in・Cargo.lock の ibus-sekka の項、`--libsekka` で Cargo.toml のタグと flake.nix の行と
  flake.lock の削除（無ければ飛ばす）、誤りの版・3つの版の不揃いでは何も書き換えずに 0 以外。
- M032 E13（held-out）: `libsekka <版>` が `ibus-sekka/Cargo.lock` の sekka の版も書き換える
  （`test_e13_` で始まるテスト）。
"""

import datetime
import importlib.util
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


# --- ibus-sekka の枝（M032 SC6・E12・E13、held-out） --------------------------------------
#
# IBUS_BASE は M031 の取り込み（ibus-sekka 0.1.0、依存は公開 libsekka のタグ、libsekka と
# ibus-sekka/Cargo.lock の sekka の項は同じ版）。旧い値は字面で持たず、fixture の版から組み立てる。

IBUS_BASE = "d3b9f69faff0ac332d507f93cbd9749750553024"
IBUS_TOML = "ibus-sekka/Cargo.toml"
IBUS_LOCK = "ibus-sekka/Cargo.lock"
IBUS_COMPONENT = "ibus-sekka/data/sekka.xml.in"
IBUS_FLAKE_NIX = "ibus-sekka/flake.nix"
IBUS_FLAKE_LOCK = "ibus-sekka/flake.lock"
IBUS_EXPORTED = [
    "libsekka/Cargo.toml",
    "libsekka/Cargo.lock",
    WINDOWS_LOCK,
    IBUS_TOML,
    IBUS_LOCK,
    IBUS_COMPONENT,
]


@pytest.fixture(scope="module")
def ibus_archive() -> bytes:
    return subprocess.run(
        ["git", "archive", IBUS_BASE, *IBUS_EXPORTED],
        cwd=REPO_ROOT,
        capture_output=True,
        check=True,
    ).stdout


@pytest.fixture
def itree(tmp_path, ibus_archive) -> Path:
    root = tmp_path / "itree"
    root.mkdir()
    with tarfile.open(fileobj=io.BytesIO(ibus_archive)) as tar:
        if hasattr(tarfile, "data_filter"):
            tar.extractall(root, filter="data")
        else:
            tar.extractall(root)
    return root


def _bumped(version: str, part: int) -> str:
    """version の part 番目（0: メジャー、1: マイナー、2: パッチ）を1つ上げ、下の位を 0 にする。"""
    nums = [int(p) for p in version.split(".")]
    nums[part] += 1
    for i in range(part + 1, 3):
        nums[i] = 0
    return ".".join(str(n) for n in nums)


def _lowered(version: str) -> str:
    """version より古い版（下の位から1つ下げられる所を下げる）。"""
    nums = [int(p) for p in version.split(".")]
    for i in (2, 1, 0):
        if nums[i] > 0:
            nums[i] -= 1
            return ".".join(str(n) for n in nums)
    raise AssertionError(f"{version} より古い版が無い")


def _ibus_own_version(root: Path) -> str:
    package = re.search(r"^\[package\]\n(.*?)(?=^\[|\Z)", _text(root, IBUS_TOML), re.M | re.S).group(1)
    return re.search(r'^version = "([^"]+)"$', package, re.M).group(1)


def _ibus_dep_version(root: Path) -> str:
    m = re.search(
        r'^sekka = \{ git = "https://github\.com/YuSabo90002/libsekka", tag = "v([^"]+)" \}$',
        _text(root, IBUS_TOML),
        re.M,
    )
    assert m, "ibus-sekka/Cargo.toml に公開 libsekka への依存の行が無い"
    return m.group(1)


def _component_line(version: str) -> str:
    return f"\t<version>{version}</version>"


def _flake_line(version: str) -> str:
    return f'    libsekka.url = "github:YuSabo90002/libsekka/v{version}";'


def _add_flake(root: Path, version: str) -> None:
    """公開 flake の形（libsekka の入力の1行）と flake.lock を木に足す。"""
    (root / IBUS_FLAKE_NIX).write_text(
        "{\n  inputs = {\n" + _flake_line(version) + '\n    nixpkgs.follows = "libsekka/nixpkgs";\n  };\n}\n',
        encoding="utf-8",
    )
    (root / IBUS_FLAKE_LOCK).write_text('{ "nodes": {} }\n', encoding="utf-8")


def test_e12_ibus_sekka_fixture_versions_agree(itree):
    """fixture の前提: 自分の版が3か所でそろい、lock の sekka の項は libsekka の版と同じ。"""
    own = _ibus_own_version(itree)
    assert _component_line(own) in _text(itree, IBUS_COMPONENT).splitlines()
    locks = _lock_versions(_text(itree, IBUS_LOCK))
    assert locks["ibus-sekka"] == own
    lib = re.search(r'^version = "([^"]+)"$', _text(itree, "libsekka/Cargo.toml"), re.M).group(1)
    assert locks["sekka"] == lib


def test_e12_ibus_sekka_own_version_only(itree):
    """E12: 自分の版だけ。Cargo.toml・sekka.xml.in・lock の ibus-sekka の項の1行ずつだけが変わる。"""
    own = _ibus_own_version(itree)
    new = _bumped(own, 2)
    before = _snapshot(itree)
    result = _run(itree, "ibus-sekka", new)
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == [IBUS_TOML, IBUS_COMPONENT, IBUS_LOCK]
    after = _snapshot(itree)
    assert _changed(before, after) == {IBUS_TOML, IBUS_COMPONENT, IBUS_LOCK}
    assert _changed_lines(before[IBUS_TOML], after[IBUS_TOML]) == [(f'version = "{own}"', f'version = "{new}"')]
    assert _changed_lines(before[IBUS_COMPONENT], after[IBUS_COMPONENT]) == [
        (_component_line(own), _component_line(new))
    ]
    assert _changed_lines(before[IBUS_LOCK], after[IBUS_LOCK]) == [(f'version = "{own}"', f'version = "{new}"')]
    old_locks = _lock_versions(before[IBUS_LOCK].decode("utf-8"))
    new_locks = _lock_versions(after[IBUS_LOCK].decode("utf-8"))
    assert {k for k in new_locks if new_locks[k] != old_locks[k]} == {"ibus-sekka"}


def test_e12_ibus_sekka_libsekka_without_flake(itree):
    """E12: --libsekka だけ（flake.nix・flake.lock が無い）。Cargo.toml のタグの1行だけが変わる。"""
    dep = _ibus_dep_version(itree)
    new = _bumped(dep, 2)
    before = _snapshot(itree)
    result = _run(itree, "ibus-sekka", "--libsekka", new)
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == [IBUS_TOML]
    after = _snapshot(itree)
    assert _changed(before, after) == {IBUS_TOML}
    assert _changed_lines(before[IBUS_TOML], after[IBUS_TOML]) == [(_dep_line(dep), _dep_line(new))]
    assert not (itree / IBUS_FLAKE_NIX).exists()
    assert not (itree / IBUS_FLAKE_LOCK).exists()


def test_e12_ibus_sekka_libsekka_with_flake(itree):
    """E12: --libsekka で flake.nix の入力の行も変わり、flake.lock は消える。"""
    dep = _ibus_dep_version(itree)
    new = _bumped(dep, 1)
    _add_flake(itree, dep)
    before = _snapshot(itree)
    result = _run(itree, "ibus-sekka", "--libsekka", new)
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == [IBUS_TOML, IBUS_FLAKE_NIX, IBUS_FLAKE_LOCK]
    after = _snapshot(itree)
    assert _changed(before, after) == {IBUS_TOML, IBUS_FLAKE_NIX, IBUS_FLAKE_LOCK}
    assert not (itree / IBUS_FLAKE_LOCK).exists()
    assert _changed_lines(before[IBUS_TOML], after[IBUS_TOML]) == [(_dep_line(dep), _dep_line(new))]
    assert _changed_lines(before[IBUS_FLAKE_NIX], after[IBUS_FLAKE_NIX]) == [(_flake_line(dep), _flake_line(new))]


def test_e12_ibus_sekka_both(itree):
    """E12: 両方。自分の版の3ファイルとタグの行が変わり、ほかは変わらない。"""
    own = _ibus_own_version(itree)
    dep = _ibus_dep_version(itree)
    new_own = _bumped(own, 1)
    new_dep = _bumped(dep, 2)
    before = _snapshot(itree)
    result = _run(itree, "ibus-sekka", new_own, "--libsekka", new_dep)
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == [IBUS_TOML, IBUS_COMPONENT, IBUS_LOCK]
    after = _snapshot(itree)
    assert _changed(before, after) == {IBUS_TOML, IBUS_COMPONENT, IBUS_LOCK}
    assert sorted(_changed_lines(before[IBUS_TOML], after[IBUS_TOML])) == sorted(
        [(f'version = "{own}"', f'version = "{new_own}"'), (_dep_line(dep), _dep_line(new_dep))]
    )


def _ibus_bad_args(own: str, dep: str) -> list:
    return [
        [".".join(own.split(".")[:2])],
        [f"v{_bumped(own, 2)}"],
        [f"{_bumped(own, 2)}-rc1"],
        [own],
        *([[_lowered(own)]] if own != "0.0.0" else []),
        ["--libsekka", ".".join(dep.split(".")[:2])],
        ["--libsekka", f"v{_bumped(dep, 2)}"],
        ["--libsekka", dep],
        ["--libsekka", _lowered(dep)],
        # 自分の版は正しくても、依存が今と同じなら何も書かない（途中で半分だけ変わらない）。
        [_bumped(own, 2), "--libsekka", dep],
        [own, "--libsekka", _bumped(dep, 2)],
        [],
    ]


def test_e12_ibus_sekka_rejects_without_changes(itree):
    own = _ibus_own_version(itree)
    dep = _ibus_dep_version(itree)
    _add_flake(itree, dep)
    for args in _ibus_bad_args(own, dep):
        before = _snapshot(itree)
        result = _run(itree, "ibus-sekka", *args)
        assert result.returncode != 0, args
        assert result.stdout == "", args
        assert result.stderr.strip(), args
        assert _snapshot(itree) == before, args


@pytest.mark.parametrize("where", [IBUS_COMPONENT, IBUS_LOCK])
def test_e12_ibus_sekka_rejects_mismatched_own_versions(itree, where):
    """E12: 3つの今の版がそろっていなければ、自分の版の上げは何も書き換えない。"""
    own = _ibus_own_version(itree)
    other = _bumped(own, 0)
    path = itree / where
    if where == IBUS_COMPONENT:
        text = _text(itree, where).replace(_component_line(own), _component_line(other))
    else:
        text = _text(itree, where).replace(
            f'name = "ibus-sekka"\nversion = "{own}"', f'name = "ibus-sekka"\nversion = "{other}"'
        )
    assert text != _text(itree, where)
    path.write_text(text, encoding="utf-8")
    before = _snapshot(itree)
    result = _run(itree, "ibus-sekka", _bumped(other, 2))
    assert result.returncode != 0
    assert result.stdout == ""
    assert where in result.stderr
    assert _snapshot(itree) == before


def test_e13_libsekka_bump_rewrites_ibus_sekka_lock(itree):
    """E13: libsekka <版> は windows-sekka と ibus-sekka の lock の sekka の版も書き換える。"""
    lib = re.search(r'^version = "([^"]+)"$', _text(itree, "libsekka/Cargo.toml"), re.M).group(1)
    new = _bumped(lib, 2)
    before = _snapshot(itree)
    result = _run(itree, "libsekka", new)
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == ["libsekka/Cargo.toml", "libsekka/Cargo.lock", WINDOWS_LOCK, IBUS_LOCK]
    after = _snapshot(itree)
    assert _changed(before, after) == {"libsekka/Cargo.toml", "libsekka/Cargo.lock", WINDOWS_LOCK, IBUS_LOCK}
    assert _changed_lines(before[IBUS_LOCK], after[IBUS_LOCK]) == [(f'version = "{lib}"', f'version = "{new}"')]
    assert _lock_versions(after[IBUS_LOCK].decode("utf-8"))["sekka"] == new


def test_e13_libsekka_bump_fails_without_sekka_entry_in_ibus_lock(itree):
    lock = _text(itree, IBUS_LOCK)
    (itree / IBUS_LOCK).write_text(lock.replace('name = "sekka"\n', 'name = "sekka-renamed"\n'), encoding="utf-8")
    lib = re.search(r'^version = "([^"]+)"$', _text(itree, "libsekka/Cargo.toml"), re.M).group(1)
    before = _snapshot(itree)
    result = _run(itree, "libsekka", _bumped(lib, 2))
    assert result.returncode != 0
    assert result.stdout == ""
    assert IBUS_LOCK in result.stderr
    assert _snapshot(itree) == before


def _load_command_module():
    spec = importlib.util.spec_from_file_location("bump_version_under_test", COMMAND)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_e12_real_tree_lines_match_the_patterns_once():
    """実の木で、ibus-sekka の書き換え先の行がこの道具の正規表現にちょうど1つずつ当たる。"""
    bump = _load_command_module()
    toml = (REPO_ROOT / IBUS_TOML).read_text(encoding="utf-8")
    assert len(bump.WINDOWS_SEKKA_DEP_RE.findall(toml)) == 1
    assert len(bump.LIBSEKKA_URL_RE.findall(toml)) == 1
    component = (REPO_ROOT / IBUS_COMPONENT).read_text(encoding="utf-8")
    assert len(bump.IBUS_COMPONENT_VERSION_RE.findall(component)) == 1
    lock = (REPO_ROOT / IBUS_LOCK).read_text(encoding="utf-8")
    assert len(bump.IBUS_LOCK_ENTRY_RE.findall(lock)) == 1
    sekka_entry = re.compile(r'^\[\[package\]\]\nname = "sekka"\n(version = ")([^"]*)(")$', re.M)
    assert len(sekka_entry.findall(lock)) == 1
    if (REPO_ROOT / IBUS_FLAKE_NIX).is_file():
        flake = (REPO_ROOT / IBUS_FLAKE_NIX).read_text(encoding="utf-8")
        assert len(bump.FLAKE_URL_RE.findall(flake)) == 1


# --- N1: コミット・push・タグ・gh を使わない -----------------------------------------------


def test_command_does_not_commit_push_tag_or_call_gh():
    source = COMMAND.read_text(encoding="utf-8")
    assert not re.search(r"git (commit|push|tag)|\"gh\"|gh (pr|release|api)", source)
    assert "subprocess" not in source
