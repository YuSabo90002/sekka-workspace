"""PUBLISHING.md の ibus-sekka の公開の手順を静的に確かめる（M032 SC6、N3）。

- 冒頭の表に `ibus-sekka/` → `YuSabo90002/ibus-sekka`（public）の行があり、公開するサブディレクトリの数が4つ。
- `## ibus-sekka の初回公開` が `## windows-sekka の初回公開` の後にあり、空の public リポジトリの作成・
  `CACHIX_AUTH_TOKEN`（標準入力、値を書かない）・`ibus-sekka-public` と `--no-tags`・`git commit-tree HEAD:ibus-sekka`
  と木の確かめ・`pub/ibus-sekka`・`mirror/ibus-sekka`・CI が緑の後に refspec `pub/ibus-sekka:refs/tags/v<版>`・
  ローカルタグとの重なりの注・`git subtree split --onto` を使わない注・ブランチから出したときの `mirror/*` タグの注を持ち、
  手順はこの順。
- 「2回目以降」に `ibus-sekka`（remote `ibus-sekka-public`）、「版の運用」に ibus-sekka の依存（Cargo.toml と
  flake.nix のタグ、rlib、Cargo.lock、flake.lock の作り直し）、版上げの例に `bump_version.py ibus-sekka`、
  libsekka の枝が `ibus-sekka/Cargo.lock` も書き換えること、「公開の順序とタグ」に ibus-sekka の2回目以降と
  公開側の3つの workflow がある。
"""

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
PUBLISHING = REPO_ROOT / "PUBLISHING.md"


def _text() -> str:
    return PUBLISHING.read_text(encoding="utf-8")


def _section(heading: str) -> str:
    """`heading` の行から、同じかより上の段の次の見出しまで（コードブロックの中の `#` は見出しにしない）。"""
    level = len(heading) - len(heading.lstrip("#"))
    lines = _text().splitlines()
    assert heading in lines, f"PUBLISHING.md に {heading!r} が無い"
    start = lines.index(heading)
    out, fenced = [], False
    for line in lines[start + 1:]:
        if line.lstrip().startswith("```"):
            fenced = not fenced
        m = re.match(r"^(#+) ", line)
        if not fenced and m and len(m.group(1)) <= level:
            break
        out.append(line)
    return "\n".join(out)


def _flat(text: str) -> str:
    return re.sub(r"\n[ \t]*", "", text)


def test_table_has_ibus_sekka_row():
    text = _text()
    assert "| `ibus-sekka/` | `YuSabo90002/ibus-sekka` | public |" in text.splitlines()
    assert "4つのサブディレクトリだけ" in text
    assert "3つのサブディレクトリだけ" not in text


def test_initial_publication_section_order():
    """`## ibus-sekka の初回公開` は windows-sekka の初回公開の後、PR の取り込みの前。"""
    lines = _text().splitlines()
    win = lines.index("## windows-sekka の初回公開")
    ibus = lines.index("## ibus-sekka の初回公開")
    merge = lines.index("## PR の取り込み（merge）")
    assert win < ibus < merge


def test_initial_publication_steps():
    section = _section("## ibus-sekka の初回公開")
    flat = _flat(section)
    for needle in [
        "空の public リポジトリ `YuSabo90002/ibus-sekka`",
        "README・LICENSE・",
        "gh secret set CACHIX_AUTH_TOKEN --repo YuSabo90002/ibus-sekka",
        "標準入力",
        "git remote add ibus-sekka-public https://github.com/YuSabo90002/ibus-sekka.git",
        "git fetch --no-tags ibus-sekka-public",
        "git commit-tree HEAD:ibus-sekka",
        'git ls-tree --name-only "$root"',
        'git branch pub/ibus-sekka "$root"',
        "git push ibus-sekka-public pub/ibus-sekka:refs/heads/master",
        "git tag mirror/ibus-sekka HEAD",
        "gh run list --repo YuSabo90002/ibus-sekka --branch master",
        "git push ibus-sekka-public pub/ibus-sekka:refs/tags/v<版>",
    ]:
        assert needle in flat, f"ibus-sekka の初回公開に {needle!r} が無い"
    # 手順はこの順（作成 → secret → remote → commit-tree → pub → push → mirror タグ → CI → タグ）
    order = [
        "空の public リポジトリ",
        "CACHIX_AUTH_TOKEN",
        "git remote add ibus-sekka-public",
        "git commit-tree HEAD:ibus-sekka",
        "git branch pub/ibus-sekka",
        "pub/ibus-sekka:refs/heads/master",
        "git tag mirror/ibus-sekka",
        "緑になるのを待つ",
        "pub/ibus-sekka:refs/tags/v<版>",
    ]
    positions = [flat.index(n) for n in order]
    assert positions == sorted(positions), "ibus-sekka の初回公開の手順の順が違う"


def test_initial_publication_notes():
    """ローカルタグとの重なり・`git subtree split --onto` を使わない・ブランチから出したときの mirror タグ・作者が手で行う。"""
    flat = _flat(_section("## ibus-sekka の初回公開"))
    assert "**ローカルタグとの名前の重なり**" in flat
    assert "`git push ibus-sekka-public v<版>` や`--tags` は使わない" in flat
    assert "`git subtree split --onto` は使わない" in flat
    assert "**ブランチから出したときの `mirror/*` タグ**" in flat
    assert "tools/mirror.sh ibus-sekka --push" in flat
    assert "git push -f origin mirror/ibus-sekka" in flat
    assert "作者が手で行う" in flat
    # secret の値を書かない、無くても nix.yml は落ちない
    assert "値をリポジトリ・コミット・ログに書かない" in flat
    assert "`nix.yml` は失敗せず" in flat


def test_second_and_later_names_ibus_sekka():
    section = _section("## 2回目以降")
    head = section[: section.index("### ")]
    assert "`ibus-sekka`" in head and "`ibus-sekka-public`" in head
    assert "tools/mirror.sh ibus-sekka --push" in head


def test_version_policy_names_ibus_sekka():
    flat = _flat(_section("### 版の運用"))
    for needle in [
        "libsekka と fcitx5-sekka と windows-sekka と ibus-sekka は、それぞれ自分の版を持つ。",
        "`ibus-sekka/Cargo.toml` の git 依存のタグ",
        "`ibus-sekka/flake.nix` の入力 `libsekka` のタグ",
        "SONAME の規則は無く",
        "`ibus-sekka/Cargo.lock` はモノレポの `sekka` の項（path の項）のまま",
        "`cargo update --workspace` の後に `--locked`",
        "libsekka を先に出す",
        "nix flake lock ./ibus-sekka",
        "sh bin/check_libsekka_tag.sh",
        "python3 tools/bump_version.py ibus-sekka 0.2.0",
        "python3 tools/bump_version.py ibus-sekka --libsekka 0.14.0",
        "windows-sekka/Cargo.lock・ibus-sekka/Cargo.lock の sekka の版",
        "`ibus-sekka/data/sekka.xml.in` の `<version>`",
    ]:
        assert needle in flat, f"版の運用に {needle!r} が無い"


def test_order_and_tags_names_ibus_sekka():
    flat = _flat(_section("### 公開の順序とタグ"))
    for needle in [
        "./tools/mirror.sh ibus-sekka --push",
        "git push ibus-sekka-public pub/ibus-sekka:refs/tags/v0.2.0",
        "git push -f origin mirror/ibus-sekka",
        "公開 ibus-sekka（`YuSabo90002/ibus-sekka`）にも同じ secret `CACHIX_AUTH_TOKEN`",
        "`ci.yml`（`name: CI`）",
        "`release.yml`（`name: Release`）",
        "`nix.yml`（`name: Nix`）",
        "`check-version`",
        "`install-check`",
        "Release `ibus-sekka v<版>`",
        "ibus-sekka_<版>-1.ubuntu26.04_amd64.deb",
        "ibus-sekka-<版>-1.fc44.x86_64.rpm",
        "ibus-sekka-<版>-1.fc45.x86_64.rpm",
        "https://github.com/YuSabo90002/ibus-sekka/releases/tag/v<版>",
        "git fetch --no-tags ibus-sekka-public",
        "`git subtree split --onto` は使えない。",
    ]:
        assert needle in flat, f"公開の順序とタグに {needle!r} が無い"
