"""リリースのページに載る変更点（各公開サブツリーの `CHANGELOG.md` と `.github/release-body.sh`）を確かめる。

- 今の版（`Cargo.toml`・`CMakeLists.txt`）の節が `CHANGELOG.md` にある。版上げで変更点を書き忘れると、ここで落ちる
  （公開のタグを付けた後では、同じタグで直せない）。
- 節は `## 未公開`（あれば先頭に1つ）と `## v<X.Y.Z>` だけで、新しい順に重ならず並び、中身がある。
- `release-body.sh` は、その版の節だけを `release-notes.md` の前に出し、節が無い・空なら何も出さずに失敗する。
- `release.yml` は、最初のジョブで節があることを確かめ、作った本文を Release に渡す。
"""

import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
VERSION = {
    "libsekka": ("Cargo.toml", r'^version = "([0-9.]+)"$'),
    "fcitx5-sekka": ("CMakeLists.txt", r"^project\(fcitx5-sekka VERSION ([0-9.]+)"),
    "windows-sekka": ("Cargo.toml", r'^version = "([0-9.]+)"$'),
    "ibus-sekka": ("Cargo.toml", r'^version = "([0-9.]+)"$'),
}
SUBTREES = list(VERSION)


def _version(subtree: str) -> str:
    name, pattern = VERSION[subtree]
    m = re.search(pattern, (REPO_ROOT / subtree / name).read_text(encoding="utf-8"), re.M)
    assert m, f"{subtree}/{name} に版が無い"
    return m.group(1)


def _changelog(subtree: str) -> str:
    return (REPO_ROOT / subtree / "CHANGELOG.md").read_text(encoding="utf-8")


def _body(root: Path, tag: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["sh", str(root / ".github" / "release-body.sh"), tag], capture_output=True, text=True, check=False
    )


@pytest.mark.parametrize("subtree", SUBTREES)
def test_今の版の変更点がリリースの本文の先頭に載る(subtree):
    tag = f"v{_version(subtree)}"
    assert f"## {tag}" in _changelog(subtree).splitlines(), f"{subtree}/CHANGELOG.md に {tag} の節が無い"
    result = _body(REPO_ROOT / subtree, tag)
    assert result.returncode == 0, result.stderr
    notes = (REPO_ROOT / subtree / ".github" / "release-notes.md").read_text(encoding="utf-8")
    assert result.stdout.startswith("## 変更点\n\n")
    assert result.stdout.endswith("\n\n---\n\n" + notes)


@pytest.mark.parametrize("subtree", SUBTREES)
def test_節は新しい順に並び中身がある(subtree):
    text = _changelog(subtree)
    heads = [line[3:] for line in text.splitlines() if line.startswith("## ")]
    versions = heads[1:] if heads[0] == "未公開" else heads
    assert all(re.fullmatch(r"v\d+\.\d+\.\d+", v) for v in versions), heads
    keys = [tuple(int(n) for n in v[1:].split(".")) for v in versions]
    assert keys == sorted(set(keys), reverse=True), versions
    for section in re.split(r"^## .*$", text, flags=re.M)[1:]:
        assert section.strip()
    # GitHub のリリースのページは文の途中の改行も改行として出すので、1項目・1段落を1行に書く
    for line, following in zip(text.splitlines(), text.splitlines()[1:]):
        if line and following:
            assert line.startswith("- ") and following.startswith("- "), following
    # リリースのページにも載るので、リンクは絶対 URL だけ
    for target in re.findall(r"\]\(([^()\s]+)\)", text):
        assert target.startswith("https://"), target


def test_その版の節だけを出し無ければ失敗する(tmp_path):
    (tmp_path / ".github").mkdir()
    shutil.copy(REPO_ROOT / "libsekka/.github/release-body.sh", tmp_path / ".github")
    (tmp_path / ".github/release-notes.md").write_text("fixed\n", encoding="utf-8")
    (tmp_path / "CHANGELOG.md").write_text(
        "# x\n\n## 未公開\n\n- 先\n\n## v0.10.0\n\n- `a\\n` %s\n\n**b**\n\n- c\n\n## v0.1.0\n\n\n## v0.0.1\n\n- 古\n",
        encoding="utf-8",
    )
    result = _body(tmp_path, "v0.10.0")
    assert result.returncode == 0
    assert result.stdout == "## 変更点\n\n- `a\\n` %s\n\n**b**\n\n- c\n\n---\n\nfixed\n"
    # 節が無い・空・版の一部だけが同じ
    for tag in ["v0.9.0", "v0.1.0", "v0.10", "v0.10.00"]:
        failed = _body(tmp_path, tag)
        assert failed.returncode != 0 and failed.stdout == "", tag
        assert tag in failed.stderr


def test_スクリプトは4つとも同じ():
    texts = {(REPO_ROOT / s / ".github/release-body.sh").read_bytes() for s in SUBTREES}
    assert len(texts) == 1


@pytest.mark.parametrize("subtree", SUBTREES)
def test_workflowが先に確かめてから本文を作って渡す(subtree):
    jobs = yaml.safe_load((REPO_ROOT / subtree / ".github/workflows/release.yml").read_text(encoding="utf-8"))["jobs"]
    ref = "${{ github.ref_name }}"
    checks = [s for s in jobs["check-version"]["steps"] if "release-body.sh" in s.get("run", "")]
    assert [s["run"] for s in checks] == ['sh .github/release-body.sh "$TAG" > /dev/null']
    assert checks[0]["env"] == {"TAG": ref}
    steps = jobs["release"]["steps"]
    (i_body,) = [i for i, s in enumerate(steps) if "release-body.sh" in s.get("run", "")]
    (i_rel,) = [i for i, s in enumerate(steps) if s.get("uses", "").startswith("softprops/")]
    assert steps[i_body]["run"] == 'sh .github/release-body.sh "$TAG" > release-body.md'
    assert steps[i_body]["env"] == {"TAG": ref}
    assert "working-directory" not in steps[i_body]
    assert i_body < i_rel and steps[i_rel]["with"]["body_path"] == "release-body.md"
