"""windows-sekka の公開の道具と依存の形を実の木で静的に検査する（M028 の INTENT SC4、E10、Scope: out）。

- E10（held-out）: windows-sekka の5つの crate（config・server・settings・tip・tsf-testhost）の `Cargo.toml` の
  `sekka` は、すべて `https://github.com/YuSabo90002/libsekka` の同じタグを指す git 依存で、5つのほかに
  `YuSabo90002/libsekka` への依存が無い。1か所でも違えば落ちる（モノレポの libsekka の版との一致は縛らない）。
- `tools/mirror.sh` の case が prefix `windows-sekka` を remote `windows-sekka-public` に写す。
- Scope: out: windows-sekka を Linux の検査の `SUBTREES`（`test_public_workflows.py`・`test_readme_install.py`）に
  入れない。
"""

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
WINDOWS = REPO_ROOT / "windows-sekka"
MIRROR = REPO_ROOT / "tools" / "mirror.sh"
TESTS = REPO_ROOT / "tools" / "tests"

DEP_CRATES = ["config", "server", "settings", "tip", "tsf-testhost"]
LIBSEKKA_URL = "https://github.com/YuSabo90002/libsekka"
DEP_RE = re.compile(r'^sekka = \{ git = "' + re.escape(LIBSEKKA_URL) + r'", tag = "(v[0-9]+\.[0-9]+\.[0-9]+)" \}$', re.M)


def _cargo_tomls() -> list:
    """windows-sekka の中の Cargo.toml（ビルドの出力 target/ は除く）。"""
    return sorted(p for p in WINDOWS.rglob("Cargo.toml") if "target" not in p.relative_to(WINDOWS).parts)


def test_e10_five_dependencies_point_to_the_same_public_tag():
    tags = {}
    for crate in DEP_CRATES:
        text = (WINDOWS / crate / "Cargo.toml").read_text(encoding="utf-8")
        found = DEP_RE.findall(text)
        assert len(found) == 1, f"{crate}/Cargo.toml の sekka の git 依存の行が1つでない: {found}"
        tags[crate] = found[0]
    assert len(set(tags.values())) == 1, f"5つの sekka の依存のタグがそろっていない: {tags}"


def test_e10_no_other_dependency_on_public_libsekka():
    expected = {(WINDOWS / crate / "Cargo.toml") for crate in DEP_CRATES}
    counts = {}
    for path in _cargo_tomls():
        n = path.read_text(encoding="utf-8").count("YuSabo90002/libsekka")
        if n:
            counts[path] = n
    assert set(counts) == expected, sorted(str(p.relative_to(REPO_ROOT)) for p in counts)
    assert all(n == 1 for n in counts.values()), {str(p.relative_to(REPO_ROOT)): n for p, n in counts.items()}


def test_mirror_maps_windows_sekka_to_its_public_remote():
    lines = MIRROR.read_text(encoding="utf-8").splitlines()
    assert "    windows-sekka) remote=windows-sekka-public ;;" in lines
    # 既存の2つの写しは変わらない。
    assert "    libsekka) remote=libsekka-public ;;" in lines
    assert "    fcitx5-sekka) remote=fcitx5-sekka-public ;;" in lines


def test_linux_subtrees_stay_two():
    for name in ["test_public_workflows.py", "test_readme_install.py"]:
        text = (TESTS / name).read_text(encoding="utf-8")
        assert re.findall(r"^SUBTREES = .*$", text, re.M) == ['SUBTREES = ["libsekka", "fcitx5-sekka"]'], name
