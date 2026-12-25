"""公開4リポジトリの README と docs/ の文書（日英の組）を静的に検査する。

README を短い概要と `docs/<topic>.md`（日本語）・`docs/<topic>.en.md`（英語）に分けたので、
組がずれないこと・リンクが切れないことを見る。
- 組: `README.md` と `README.en.md`、`docs/X.md` と `docs/X.en.md` がそろってある（日本語だけの
  文書は `JA_ONLY` に名指したものだけ）。
- 各組で、見出しのレベルの列（数と並び）、各表の本体の行数の列、コードブロックの数が同じ。
- 各 docs/ の文書は、最初の数行に相手の言語の文書への切り替えのリンクを持つ。README も同じ。
- README は同じ言語の docs/ の文書（日本語の README は日本語だけの文書も）に全部リンクしている。
- README と docs/ の文書の相対リンクと `#` のアンカー（GitHub の見出しの slug）が全部たどれる。
  公開リポジトリ（`https://github.com/YuSabo90002/<サブツリー>` とその `/blob/master/<パス>`）への
  リンクは、手元のサブツリーのファイルと見出しで確かめる。ほかの `http(s)` のリンクは見ない。
"""

import re
from pathlib import Path
from urllib.parse import unquote

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SUBTREES = ["libsekka", "fcitx5-sekka", "windows-sekka", "ibus-sekka"]
# 英語版の無い日本語だけの文書（手確認の手順書）。
JA_ONLY = {"windows-sekka/docs/manual-check.md", "ibus-sekka/docs/manual-check.md"}

HEADING_RE = re.compile(r"^(#{1,6}) (\S.*?)\s*#*\s*$")
FENCE_RE = re.compile(r"^```")
LINK_RE = re.compile(r"(?<!!)\[(?:[^\[\]]|\[[^\[\]]*\])*\]\(([^()\s]+)(?:\s+\"[^\"]*\")?\)")
CODE_SPAN_RE = re.compile(r"`+[^`]*`+")
MIRROR_RE = re.compile(r"^https://github\.com/YuSabo90002/([^/#]+)(?:/blob/master/([^#]+))?(?:#(.*))?$")


def _en(path: Path) -> Path:
    return path.with_name(path.name[: -len(".md")] + ".en.md")


def _ja_docs(subtree: str) -> list:
    root = REPO_ROOT / subtree
    docs = sorted(p for p in (root / "docs").glob("*.md") if not p.name.endswith(".en.md"))
    return [root / "README.md", *docs]


def _pairs() -> list:
    pairs = []
    for subtree in SUBTREES:
        for ja in _ja_docs(subtree):
            if ja.relative_to(REPO_ROOT).as_posix() not in JA_ONLY:
                pairs.append((ja, _en(ja)))
    return pairs


def _all_docs() -> list:
    files = []
    for subtree in SUBTREES:
        root = REPO_ROOT / subtree
        files += sorted(root.glob("README*.md")) + sorted((root / "docs").glob("*.md"))
    return files


def _rel(path: Path) -> str:
    return path.relative_to(REPO_ROOT).as_posix()


def _outside_fences(text: str) -> list:
    """コードブロックの外の行。"""
    lines = []
    fenced = False
    for line in text.splitlines():
        if FENCE_RE.match(line.lstrip()):
            fenced = not fenced
            continue
        if not fenced:
            lines.append(line)
    return lines


def heading_levels(text: str) -> list:
    """見出しのレベルの列（コードブロックの中は数えない）。"""
    return [len(m.group(1)) for line in _outside_fences(text) if (m := HEADING_RE.match(line))]


def table_rows(text: str) -> list:
    """各表の本体の行数の列（見出しの行と区切りの行を除く）。"""
    counts = []
    current = None
    for line in _outside_fences(text) + [""]:
        if line.startswith("|"):
            current = 0 if current is None else current + 1
        elif current is not None:
            counts.append(current - 1)
            current = None
    return counts


def code_block_count(text: str) -> int:
    fences = sum(1 for line in text.splitlines() if FENCE_RE.match(line.lstrip()))
    assert fences % 2 == 0, "閉じていないコードブロックがある"
    return fences // 2


def shape(text: str) -> tuple:
    return heading_levels(text), table_rows(text), code_block_count(text)


def github_slug(heading: str) -> str:
    """GitHub の見出しのアンカー（小文字にし、文字・数字・`_`・`-`・空白のほかを除き、空白を `-` に）。"""
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", heading)
    text = text.replace("`", "").replace("*", "")
    text = text.strip().lower()
    text = "".join(c for c in text if c.isalnum() or c in "_- " or c.isdigit())
    return text.replace(" ", "-")


def anchors(path: Path) -> set:
    result = set()
    seen = {}
    for line in _outside_fences(path.read_text(encoding="utf-8")):
        m = HEADING_RE.match(line)
        if not m:
            continue
        slug = github_slug(m.group(2))
        n = seen.get(slug, 0)
        seen[slug] = n + 1
        result.add(slug if n == 0 else f"{slug}-{n}")
    return result


def links(path: Path) -> list:
    """コードブロックとコードスパンの外のリンクの行き先。"""
    found = []
    for line in _outside_fences(path.read_text(encoding="utf-8")):
        found += LINK_RE.findall(CODE_SPAN_RE.sub("", line))
    return found


def _resolve(source: Path, target: str):
    """リンクの行き先を (手元のファイル, アンカー) にする。確かめないリンクは None。"""
    if target.startswith(("http://", "https://")):
        m = MIRROR_RE.match(target)
        if not m or m.group(1) not in SUBTREES:
            return None
        repo, path, anchor = m.groups()
        local = REPO_ROOT / repo / (unquote(path) if path else "README.md")
        return local, unquote(anchor) if anchor else None
    if target.startswith("mailto:"):
        return None
    path, _, anchor = target.partition("#")
    local = (source.parent / unquote(path)).resolve() if path else source
    return local, unquote(anchor) if anchor else None


# ---- 組 ----


def test_組がそろっている():
    assert len(_pairs()) >= 3 * 2
    for ja, en in _pairs():
        assert ja.is_file(), _rel(ja)
        assert en.is_file(), f"{_rel(ja)} の英語版 {_rel(en)} が無い"
    for subtree in SUBTREES:
        for en in (REPO_ROOT / subtree).glob("**/*.en.md"):
            if "target" in en.parts or ".github" in en.parts:
                continue
            ja = en.with_name(en.name[: -len(".en.md")] + ".md")
            assert ja.is_file(), f"{_rel(en)} の日本語版が無い"
    for rel in JA_ONLY:
        assert (REPO_ROOT / rel).is_file(), rel
        assert not _en(REPO_ROOT / rel).exists(), f"{rel} に英語版ができたので JA_ONLY から外す"


@pytest.mark.parametrize("ja,en", _pairs(), ids=lambda p: _rel(p))
def test_日英の形が同じ(ja, en):
    ja_shape = shape(ja.read_text(encoding="utf-8"))
    en_shape = shape(en.read_text(encoding="utf-8"))
    names = ["見出しのレベルの列", "表の行数の列", "コードブロックの数"]
    for name, a, b in zip(names, ja_shape, en_shape):
        assert a == b, f"{_rel(ja)} と {_rel(en)} の{name}が違う: {a} / {b}"
    levels = ja_shape[0]
    assert levels and levels[0] == 1 and levels.count(1) == 1, f"{_rel(ja)}: `# ` の題がちょうど1つ先頭に無い: {levels}"


def test_見出しか表の行かコードブロックを片方から1つ消すと食い違う():
    """形の比べ方が、片方だけの変更を見逃さないこと。"""
    for ja, en in _pairs():
        text = ja.read_text(encoding="utf-8")
        en_shape = shape(en.read_text(encoding="utf-8"))
        assert shape(text) == en_shape
        lines = text.splitlines(keepends=True)
        outside = set(_outside_fences(text))
        # 見出しを1つ消す（題の `# ` 以外があれば、それを消す）
        heads = [l for l in lines if HEADING_RE.match(l.rstrip("\n")) and l.rstrip("\n") in outside]
        if len(heads) > 1:
            removed = text.replace(heads[-1], "", 1)
            assert shape(removed)[0] != en_shape[0], _rel(ja)
        # 表の本体の行を1つ消す
        rows = [l for l in lines if l.startswith("| ") and l.rstrip("\n") in outside and "---" not in l]
        if rows:
            removed = text.replace(rows[-1], "", 1)
            assert shape(removed) != en_shape, _rel(ja)
        # コードブロックを1つ消す
        if en_shape[2]:
            removed = re.sub(r"^[ \t]*```[^\n]*\n.*?^[ \t]*```\n?", "", text, count=1, flags=re.M | re.S)
            assert shape(removed)[2] != en_shape[2], _rel(ja)


@pytest.mark.parametrize("ja,en", _pairs(), ids=lambda p: _rel(p))
def test_言語の切り替えのリンクがある(ja, en):
    head_ja = "\n".join(ja.read_text(encoding="utf-8").splitlines()[:15])
    head_en = "\n".join(en.read_text(encoding="utf-8").splitlines()[:15])
    assert f"]({en.name})" in head_ja, f"{_rel(ja)}: {en.name} への切り替えのリンクが無い"
    assert f"]({ja.name})" in head_en, f"{_rel(en)}: {ja.name} への切り替えのリンクが無い"


@pytest.mark.parametrize("subtree", SUBTREES)
def test_READMEが文書に全部リンクしている(subtree):
    root = REPO_ROOT / subtree
    docs = sorted((root / "docs").glob("*.md"))
    assert docs, f"{subtree}/docs に文書が無い"
    for readme, wanted in [
        ("README.md", [p for p in docs if not p.name.endswith(".en.md")]),
        ("README.en.md", [p for p in docs if p.name.endswith(".en.md")]),
    ]:
        targets = {t.partition("#")[0] for t in links(root / readme)}
        for doc in wanted:
            assert f"docs/{doc.name}" in targets, f"{subtree}/{readme} が docs/{doc.name} にリンクしていない"


@pytest.mark.parametrize("name", ["README.md", "README.en.md"])
def test_どのREADMEにも4つのリポジトリの同じ一覧がある(name):
    head = "## Sekka のリポジトリ" if name == "README.md" else "## Sekka repositories"
    sections = set()
    for subtree in SUBTREES:
        text = (REPO_ROOT / subtree / name).read_text(encoding="utf-8")
        assert text.count(head + "\n") == 1, f"{subtree}/{name}"
        sections.add(text.split(head + "\n", 1)[1].split("\n## ", 1)[0])
    assert len(sections) == 1, f"{name} の一覧がリポジトリごとに違う"
    for subtree in SUBTREES:
        assert f"| [{subtree}](https://github.com/YuSabo90002/{subtree}) |" in next(iter(sections)), subtree


def test_どのREADMEにも同じデモがある():
    """デモの SVG は tools/readme_demo/build.py が4つに同じものを書く。片方だけの手直しを見つける。"""
    demos = {(REPO_ROOT / subtree / "docs" / "demo.svg").read_bytes() for subtree in SUBTREES}
    assert len(demos) == 1, "docs/demo.svg がリポジトリごとに違う"
    for subtree in SUBTREES:
        for name in ("README.md", "README.en.md"):
            text = (REPO_ROOT / subtree / name).read_text(encoding="utf-8")
            assert text.count('<img src="docs/demo.svg"') == 1, f"{subtree}/{name}"


# ---- リンク ----


@pytest.mark.parametrize("path", _all_docs(), ids=_rel)
def test_リンクとアンカーがたどれる(path):
    for target in links(path):
        resolved = _resolve(path, target)
        if resolved is None:
            continue
        local, anchor = resolved
        assert local.exists(), f"{_rel(path)}: リンク {target!r} の行き先 {local} が無い"
        if anchor is not None:
            assert local.suffix == ".md", f"{_rel(path)}: {target!r} は Markdown でないファイルのアンカー"
            assert anchor in anchors(local), f"{_rel(path)}: アンカー {target!r} が {_rel(local)} の見出しに無い"


def test_slug_は_GitHub_の規則():
    assert github_slug("更新の注意（0.5.0）") == "更新の注意050"
    assert github_slug("SandS と sticky shift") == "sands-と-sticky-shift"
    assert github_slug("Unsigned binaries and warnings") == "unsigned-binaries-and-warnings"
    assert github_slug("設定のダイアログ（`sekka-settings.exe`）") == "設定のダイアログsekka-settingsexe"
    assert github_slug("Nix・NixOS") == "nixnixos"


def test_切れたリンクとアンカーを見つける(tmp_path):
    """検査そのものが、無いファイルと無い見出しを見逃さないこと。"""
    doc = tmp_path / "a.md"
    doc.write_text("# A\n\n## 入れ方\n\n[ok](#入れ方) [bad](#無い節) [gone](b.md)\n", encoding="utf-8")
    results = {t: _resolve(doc, t) for t in links(doc)}
    assert set(results) == {"#入れ方", "#無い節", "b.md"}
    assert results["#入れ方"][1] in anchors(doc)
    assert results["#無い節"][1] not in anchors(doc)
    assert not results["b.md"][0].exists()
