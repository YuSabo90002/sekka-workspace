"""公開2リポジトリのインストールの文書（日英）と PUBLISHING.md のリリースの段を静的に検査する（INTENT SC7、E10・N3・N6・N8、C5）。

README を短い概要と `docs/<topic>.md`・`docs/<topic>.en.md` に分けたので、インストールの節は
`<サブツリー>/docs/install.md`・`install.en.md` にある。
- 4つのインストールの文書で、インストールの節（`## インストール`／`## Installation`）がちょうど1つの
  `## ` の節（文書の本体）で、README がその文書へリンクしている。もとの README でインストールの節の
  直後にあった節（fcitx5-sekka の「依存」、libsekka の「ビルド」）は `docs/build*.md` にある。
- E10: 日英の各組で、インストールの節のコードブロックの集合が同じ（`<版>`・`<version>` などの
  `<…>` の置き場所は `<>` にそろえて比べる）。対象の版（26.04・Fedora 44・Fedora 45）も同じ。
- SC7: Nix flake（`nix profile install`・`nix build`）、`i18n.inputMethod.fcitx5.addons`、
  Cachix（`cachix use sekka`・`substituters`・`trusted-public-keys`）、.deb・.rpm の入れ方、
  `SHA256SUMS` がある。
- N8: 対応しない版（Debian 13・12、Ubuntu 24.04・22.04、RHEL）はインストールの節の中では
  「パッケージの無い版」の小節にだけ現れ、対応する版はその小節に現れない。
- N6: `trusted-users`・`accept-flake-config` に触れる段落は必ず「勧めない」と書き、コードブロックで
  設定しない。Cachix を信頼する意味（署名）とキャッシュが効く条件（follows）を書く。公開鍵の値を
  推測で書かない。
- N3: fcitx5-sekka の README のライセンスの節が辞書（SKK-JISYO.L、skk-dev/dict）の GPL-2.0 以降を示す。
- C5: PUBLISHING.md に Cachix の準備・`CACHIX_AUTH_TOKEN`・`nix flake lock ./fcitx5-sekka` の段が
  正しい順にあり、Release の作られ方と再実行の扱いがある。
- 既存の文面を変えていない: PUBLISHING.md は e186de3 の各行が同じ順で残っている（事実でなくなった行は
  `REWORDED` に字面で名指して除く）。
"""

import re
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
BASELINE = "e186de3"

# (サブツリー, 言語) → (インストールの文書, インストールの見出し, もとの README でその直後にあった節の文書,
# その節の見出し, 対応しない版の小節の見出し)
DOCS = {
    ("libsekka", "ja"): ("docs/install.md", "## インストール", "docs/build.md", "## ビルド", "### パッケージの無い版"),
    ("libsekka", "en"): (
        "docs/install.en.md", "## Installation", "docs/build.en.md", "## Building", "### Releases without a package"
    ),
    ("fcitx5-sekka", "ja"): ("docs/install.md", "## インストール", "docs/build.md", "## 依存", "### パッケージの無い版"),
    ("fcitx5-sekka", "en"): (
        "docs/install.en.md", "## Installation", "docs/build.en.md", "## Dependencies", "### Releases without a package"
    ),
}
README = {"ja": "README.md", "en": "README.en.md"}
SUBTREES = ["libsekka", "fcitx5-sekka"]
LANGS = ["ja", "en"]
ALL = [(s, l) for s in SUBTREES for l in LANGS]

UNSUPPORTED = ["Debian 13", "Debian 12", "24.04", "22.04", "RHEL"]
SUPPORTED = ["26.04", "Fedora 44", "Fedora 45", "fc44", "fc45"]
REJECT = {"ja": "勧めない", "en": "not recommended"}
FENCE_RE = re.compile(r"^```[^\n]*\n(.*?)^```", re.M | re.S)
PLACEHOLDER_RE = re.compile(r"<[^<>\n]*>")


def _doc_path(subtree: str, lang: str) -> Path:
    return REPO_ROOT / subtree / DOCS[(subtree, lang)][0]


def _text(subtree: str, lang: str) -> str:
    """インストールの文書。"""
    return _doc_path(subtree, lang).read_text(encoding="utf-8")


def _lang_files(subtree: str, lang: str) -> list:
    """その言語の README と docs/ の文書（README が先、docs/ は名前の順）。"""
    docs = sorted((REPO_ROOT / subtree / "docs").glob("*.md"))
    docs = [p for p in docs if p.name.endswith(".en.md") == (lang == "en")]
    return [REPO_ROOT / subtree / README[lang], *docs]


def _all_text(subtree: str, lang: str) -> str:
    """その言語の README と docs/ の文書を全部つないだもの。"""
    return "\n".join(p.read_text(encoding="utf-8") for p in _lang_files(subtree, lang))


def _install(subtree: str, lang: str) -> str:
    """インストールの節（見出しから次の `## ` の見出しの手前、無ければ文書の終わりまで）。"""
    head = DOCS[(subtree, lang)][1]
    text = _text(subtree, lang)
    start = text.index(head + "\n")
    end = text.find("\n## ", start + len(head))
    return text[start:] if end < 0 else text[start:end + 1]


def _subsections(section: str) -> dict:
    """`### ` の見出しごとに分ける（見出しの前の部分は "" に入る）。"""
    parts = {}
    current = ""
    lines = []
    for line in section.splitlines(keepends=True):
        if line.startswith("### "):
            parts[current] = "".join(lines)
            current = line.strip()
            lines = []
        else:
            lines.append(line)
    parts[current] = "".join(lines)
    return parts


def _code_blocks(section: str) -> list:
    return [m.group(1) for m in FENCE_RE.finditer(section)]


def _strip_code(section: str) -> str:
    return FENCE_RE.sub("", section)


def _flat(text: str, lang: str) -> str:
    """折り返しをつなぐ（英語は空白1つ、日本語は詰める）。"""
    if lang == "en":
        return " ".join(text.split())
    return re.sub(r"\n\s*", "", text)


def _normalized_blocks(section: str) -> set:
    return {PLACEHOLDER_RE.sub("<>", b) for b in _code_blocks(section)}


@pytest.mark.parametrize("subtree,lang", ALL)
def test_インストールの節が決まった位置にある(subtree, lang):
    doc, head, after_doc, after, _ = DOCS[(subtree, lang)]
    text = _text(subtree, lang)
    lines = text.splitlines()
    assert lines.count(head) == 1, f"{subtree} {lang}: {head} がちょうど1つ無い"
    # インストールの節が文書の本体（`# ` の題と言語の切り替えの後の、ただ1つの `## ` の節）
    assert [l for l in lines if l.startswith("## ")] == [head], f"{subtree}/{doc}: `## ` の節が {head} だけでない"
    assert lines[0].startswith("# "), f"{subtree}/{doc}: 先頭が `# ` の題でない"
    assert _install(subtree, lang) == text[text.index(head + "\n"):]
    # もとの README でインストールの節の直後にあった節（依存／ビルド）は build の文書にある
    build_lines = (REPO_ROOT / subtree / after_doc).read_text(encoding="utf-8").splitlines()
    assert build_lines.count(after) == 1, f"{subtree}/{after_doc}: {after} がちょうど1つ無い"
    # README がインストールの文書へリンクしている
    readme = (REPO_ROOT / subtree / README[lang]).read_text(encoding="utf-8")
    assert f"]({doc})" in readme, f"{subtree}/{README[lang]}: {doc} へのリンクが無い"


@pytest.mark.parametrize("subtree", SUBTREES)
def test_日英のコマンドの集合が同じ(subtree):
    ja = _normalized_blocks(_install(subtree, "ja"))
    en = _normalized_blocks(_install(subtree, "en"))
    assert ja, f"{subtree}: インストールの節にコードブロックが無い"
    assert ja == en, f"{subtree}: 日英でコマンドが違う: ja だけ {ja - en}, en だけ {en - ja}"


@pytest.mark.parametrize("subtree", SUBTREES)
def test_日英の対象の版が同じ(subtree):
    for version in SUPPORTED + UNSUPPORTED:
        ja = version in _install(subtree, "ja")
        en = version in _install(subtree, "en")
        assert ja == en, f"{subtree}: {version} が片方の言語にしか無い"


@pytest.mark.parametrize("subtree,lang", ALL)
def test_インストールの手段がそろっている(subtree, lang):
    section = _install(subtree, lang)
    repo = f"github:YuSabo90002/{subtree}"
    blocks = "\n".join(_code_blocks(section))
    for needle in [
        f"nix profile install {repo}",
        f"nix build {repo}",
        "cachix use sekka",
        'nix.settings.substituters = [ "https://sekka.cachix.org" ];',
        "nix.settings.trusted-public-keys",
        "sha256sum -c --ignore-missing SHA256SUMS",
        "sudo apt install ./libsekka_",
        "sudo dnf install ./libsekka-",
    ]:
        assert needle in blocks, f"{subtree} {lang}: コードブロックに {needle!r} が無い"
    for needle in ["nix profile add", "i18n.inputMethod.fcitx5.addons", "SHA256SUMS", "x86_64", "releases"]:
        assert needle in section, f"{subtree} {lang}: インストールの節に {needle!r} が無い"
    for version in ["26.04", "Fedora 44", "Fedora 45"]:
        assert version in section, f"{subtree} {lang}: 対応する版 {version} が無い"


@pytest.mark.parametrize("lang", LANGS)
def test_fcitx5_sekka_の_NixOS_の設定例(lang):
    blocks = "\n".join(_code_blocks(_install("fcitx5-sekka", lang)))
    assert 'inputs.sekka.url = "github:YuSabo90002/fcitx5-sekka";' in blocks
    assert "i18n.inputMethod.fcitx5.addons = [ sekka.packages.x86_64-linux.default ];" in blocks
    assert "sudo apt install ./libsekka_<>-1.ubuntu26.04_amd64.deb ./fcitx5-sekka_<>-1.ubuntu26.04_amd64.deb" in {
        PLACEHOLDER_RE.sub("<>", line) for line in blocks.splitlines()
    }


@pytest.mark.parametrize(
    "path",
    [f"{s}/{DOCS[(s, l)][0]}" for s, l in ALL] + [f"{s}/.github/release-notes.md" for s in SUBTREES],
)
def test_deb_のファイル名にチルダが無い(path):
    """GitHub は Release の添付の名前の `~` を `.` に替えるので、.deb のファイル名は `.ubuntu26.04`（M018 SC4）。"""
    text = (REPO_ROOT / path).read_text(encoding="utf-8")
    assert "~ubuntu26.04_amd64.deb" not in text, f"{path}: .deb のファイル名に `~` が残っている"
    assert "-1.ubuntu26.04_amd64.deb" in text, f"{path}: .deb のファイル名 `…-1.ubuntu26.04_amd64.deb` が無い"


@pytest.mark.parametrize("subtree,lang", ALL)
def test_対応しない版はその小節にだけ現れる(subtree, lang):
    unsupported_head = DOCS[(subtree, lang)][4]
    parts = _subsections(_install(subtree, lang))
    assert unsupported_head in parts, f"{subtree} {lang}: {unsupported_head} の小節が無い"
    unsupported = parts[unsupported_head]
    for version in UNSUPPORTED:
        assert version in unsupported, f"{subtree} {lang}: {version} が対応しない版の小節に無い"
        for head, body in parts.items():
            if head != unsupported_head:
                assert version not in body, f"{subtree} {lang}: {version} が {head or '節の冒頭'} に現れる"
    for version in SUPPORTED:
        assert version not in unsupported, f"{subtree} {lang}: 対応する版 {version} が対応しない版の小節にある"
    # 理由を書いている
    assert "5.1.13" in unsupported
    assert "EPEL" in unsupported


@pytest.mark.parametrize("subtree,lang", ALL)
def test_trusted_users_と_accept_flake_config_を勧めない(subtree, lang):
    text = _all_text(subtree, lang)
    section = _install(subtree, lang)
    for block in _code_blocks(text):
        assert "trusted-users" not in block
        assert "accept-flake-config" not in block
        assert "extra-trusted-users" not in block
    mentions = 0
    for paragraph in re.split(r"\n\s*\n|\n(?=- )", _strip_code(text)):
        if "trusted-users" in paragraph or "accept-flake-config" in paragraph:
            mentions += 1
            assert REJECT[lang] in _flat(paragraph, lang), f"{subtree} {lang}: 勧めないと書かずに触れている: {paragraph!r}"
    assert mentions >= 1
    root = "実質 root" if lang == "ja" else "effectively gives that user root"
    assert root in _flat(section, lang)


@pytest.mark.parametrize("subtree,lang", ALL)
def test_Cachix_の信頼とキャッシュが効く条件(subtree, lang):
    section = _install(subtree, lang)
    flat = _flat(section, lang)
    if lang == "ja":
        assert "その公開鍵で署名された" in flat
        assert "キャッシュが効かず" in flat
    else:
        assert "signed with that public key" in flat
        assert "the cache is not used" in flat
    assert ".inputs.nixpkgs.follows" in section
    # 公開鍵の値を推測で書かない（キャッシュのページを指す）
    assert "cachix.org-1:" not in _all_text(subtree, lang)
    assert "https://sekka.cachix.org" in section


@pytest.mark.parametrize("lang", LANGS)
def test_fcitx5_sekka_の辞書のライセンス(lang):
    text = (REPO_ROOT / "fcitx5-sekka" / README[lang]).read_text(encoding="utf-8")
    head = "## ライセンス" if lang == "ja" else "## License"
    license_section = text[text.index(head + "\n"):]
    for needle in ["SKK-JISYO.L", "https://github.com/skk-dev/dict", "LICENSE.dictionary"]:
        assert needle in license_section
    assert ("GPL-2.0 以降" if lang == "ja" else "GPL-2.0-or-later") in license_section


# e186de3 の行のうち、事実でなくなったので書き換えた行（M028: windows-sekka を3つ目の公開ミラーに
# 足し、モノレポが public になった）と、README を docs/ に分けたので指す先を直した行（公開鍵の案内は
# docs/install.md にある）。ここに名指した字面の行だけを「既存の文面」の検査から除く。
REWORDED = {
    "PUBLISHING.md": {
        "このリポジトリ（`sekka-workspace`、private）が開発の canonical である。公開しているのは",
        "2つのサブディレクトリだけで、どちらも**ミラー**であり、直接コミットしない。",
        "公開側の `nix.yml` と README はこれを前提にしている。",
        "- Cachix に公開キャッシュ `sekka`（<https://sekka.cachix.org>）を作る。README は公開鍵の値を",
        # 2026-12-14: 公開のメッセージをモノレポの日本語のままにしたので書き換えた行。
        "### メッセージ: モノレポは日本語、公開は英語",
        "モノレポのコミットメッセージは日本語（GSD Path の `T###: …` など）で、公開履歴には英語の",
        "メッセージを出す。公開用の英語メッセージは `--messages <dir>` で渡す。",
        "- `<dir>/<モノレポのコミットの完全な SHA>.txt` があるコミットは、そのファイルの内容を",
        "  メッセージにして再生する（仮名を引用した英語メッセージでもよい）。",
        "- ファイルが無いコミットは元のメッセージで再生する。ただし元のメッセージ（件名か本文）に",
        "  ASCII 以外の文字が1つでもあれば、またはファイルが空（空白だけ）なら、1本目を再生する前に",
        "  該当するコミットの SHA をすべて表示して 0 以外で終わる。`pub/<name>` もタグも変わらない。",
        "# 2. SHA ごとに英語メッセージを書く（ディレクトリはリポジトリの外でよい）",
        "mkdir -p /tmp/sekka-msgs",
        "$EDITOR /tmp/sekka-msgs/<完全な SHA>.txt",
        "# 3. --push なしで pub/libsekka へ載せ、公開される履歴を確かめる",
        "./tools/mirror.sh libsekka --messages /tmp/sekka-msgs",
        "./tools/mirror.sh libsekka --messages /tmp/sekka-msgs --push",
        "1. libsekka を `--messages` 付きで `--push` する。",
        "3. fcitx5-sekka を `--messages` 付きで `--push` する。",
        "- 公開に出るメッセージは英語にする。モノレポのコミットは日本語のままでよく、英語の",
        "  メッセージは `--messages` で渡す（指定の無い日本語のコミットは `tools/mirror.sh` が止める）。",
        # 2026-12-28: GSD Path を外したので書き換えた行。
        "開発の流れ（GSD Path）は、パイプラインの状態と成果物を `.project/` に置き、コードと一緒に",
        "モノレポへコミットする（plan・build の区切りや ship は `.project/` だけのコミットを作る）。",
        "`.project/` を公開から外すには、モノレポを canonical に保ち、公開サブツリーだけをミラーする",
        "必要がある。`.project/` は公開ミラーに出ない。移行前の GSD Core の `.planning/` も、凍結した",
        "履歴としてモノレポにだけ残し、公開しない。公開履歴は日本語のコミットを持ち込まないよう、",
    },
}


def _show(rev: str, path: str) -> str:
    return subprocess.run(
        ["git", "show", f"{rev}:{path}"],
        cwd=REPO_ROOT, capture_output=True, text=True, check=True,
    ).stdout


def test_PUBLISHING_の既存の文面は変わっていない():
    path = "PUBLISHING.md"
    current = (REPO_ROOT / path).read_text(encoding="utf-8").splitlines()
    it = iter(current)
    for line in _show(BASELINE, path).splitlines():
        if line in REWORDED[path]:
            continue
        assert any(line == c for c in it), f"{path}: 既存の行が消えたか順が変わった: {line!r}"


def test_PUBLISHING_のリリースの段():
    text = (REPO_ROOT / "PUBLISHING.md").read_text(encoding="utf-8")
    section = text[text.index("### 公開の順序とタグ"):text.index("## 注意")]
    # Cachix の準備（作者の手作業）は手順の前にある
    prep = section.index("CACHIX_AUTH_TOKEN")
    assert "キャッシュ `sekka`" in section[:prep]
    step2 = section.index("2. 公開 libsekka に軽量タグ")
    step3 = section.index("3. fcitx5-sekka を")
    assert prep < step2
    # flake.lock の段は 2 と 3 の間
    lock = section.index("nix flake lock ./fcitx5-sekka")
    assert step2 < lock < step3
    between = section[step2:step3]
    for needle in ["nix.yml", "release.yml", "bin/check_libsekka_tag.sh", "git add fcitx5-sekka/flake.lock", "git commit"]:
        assert needle in between, f"2 と 3 の間に {needle!r} が無い"
    # Release の作られ方と再実行の扱い
    assert "GitHub Release" in section
    assert "SHA256SUMS" in section
    assert "重複しない" in section
    assert "新しい版のタグ" in section
    # 版上げの注意
    notes = text[text.index("## 注意"):]
    assert "GITHUB_ACTION_BUILD_SEKKA_VERSION" in notes and "fcitx5-sekka/flake.nix" in notes
