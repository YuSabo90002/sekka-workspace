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
- 既存の文面を変えていない: PUBLISHING.md は e186de3 の各行が同じ順で残っている。公開3リポジトリの
  README（日英）は、分ける前（fccefd5）の各行が、同じ言語の README と docs/ のどれかに残っていて、
  もとの `## ` の節ごとに1つのファイルの中で同じ順に並んでいる（事実でなくなった行・分けたので
  書き換えた行は `REWORDED`・`SPLIT_REWORDED` に字面で名指して除く）。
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
    },
}

# README を分ける前の版。
SPLIT_BASE = "fccefd5"
SPLIT_SUBTREES = ["libsekka", "fcitx5-sekka", "windows-sekka"]
TABLE_RULE_RE = re.compile(r"^\|(?:\s*:?-+:?\s*\|)+$")
# 版上げ（bump_version.py）は SONAME の版を書き換えるので、分ける前の行と比べるときは版を伏せる
SONAME_RE = re.compile(r"libsekka\.so\.\d+\.\d+")


def _mask_soname(line):
    return SONAME_RE.sub("libsekka.so.X.Y", line)

# README を docs/ に分けたときに書き換えた行（(サブツリー, 言語) → 分ける前の字面）。ここに名指した
# 行だけを「分ける前の文面」の検査から除く。
SPLIT_REWORDED = {
    # 「fcitx5-sekka の README」「下の『ビルド』の節」を、節が移った文書の名前に直した行。
    ("libsekka", "ja"): {
        "（入れ方は fcitx5-sekka の README のインストールの節）。ここでは libsekka 単体の入れ方を書く。",
        "`i18n.inputMethod.fcitx5.addons` に入れる（設定例は fcitx5-sekka の README）。",
        "ほかのディストリでは、下の「ビルド」の節のとおりソースからビルドする。",
        # 数字入りの変換の行を、実の辞書で出る候補に合わせて書き換えた。
        "| `2023nen` | 数字始まり → `#` 置換辞書引き | 二千二十三年 |",
        # 記号をローマ字と同じく変換するようにしたときに書き換えた行。
        "| `.` | 記号 → 辞書の記号候補 | ． / ・ / 。 / … |",
    },
    ("libsekka", "en"): {
        "the installation section of the fcitx5-sekka README). This section covers libsekka on its own.",
        "`i18n.inputMethod.fcitx5.addons` (see the fcitx5-sekka README for an example).",
        'On other distributions, build from source as described in "Building" below.',
        # 数字入りの変換の行を、実の辞書で出る候補に合わせて書き換えた。
        "| `2023nen` | digit-leading -> `#`-substituted lookup | 二千二十三年 |",
        # 記号をローマ字と同じく変換するようにしたときに書き換えた行。
        "| `.` | symbol -> the dictionary's symbol candidates | ． / ・ / 。 / … |",
    },
    # 「ライセンス」「辞書の探索」「ビルド」の節へのリンクを、節が移った文書に直した行。
    ("fcitx5-sekka", "ja"): {
        "辞書の出典とライセンスは「ライセンス」の節を参照。",
        "`XDG_DATA_DIRS` から見つかるので、辞書パスの設定は要らない（「辞書の探索」を参照）。",
        "では、下の「ビルド」の節のとおりソースからビルドする。",
        "| 辞書パス | 空（自動で探す。「辞書の探索」を参照） |",
        # 選択キーを文字列（記号も可）にしたときに書き換えた行。
        "| 候補を選ぶキー（`SelectionKeys`） | `asdfjkl`（中段の `a s d f j k l`、1ページ7件）。`1234567890`（数字、1ページ10件）も選べる |",
        # ローマ字の途中から Ctrl-U・I・K・L・E で直接その種類の候補にしたときに書き換えた行。
        "ただし、Ctrl-J で第1候補を置いた直後に Ctrl-U・Ctrl-I・Ctrl-K で表示を替えてから開いたときは",
        "Ctrl-I・Ctrl-K でカタカナの候補に、候補ウィンドウを開かずに表示が替わる（`Kanji` Ctrl-J Ctrl-K →",
        "カンジ）。何も確定せず、替わった語は次のキーで確定する（生成したひらがな・カタカナは学習しない）。",
        "その読みに目当ての種類の候補が無ければ何も変えない。続けて Ctrl-J を押すと、替わった候補を選んだ",
        "状態で選び直しが始まる。このときのほかの Ctrl＋英字（Ctrl-A・Ctrl-L・Ctrl-E など）は、表示中の語を",
        "確定してからアプリへ渡す。",
        "Ctrl-U・Ctrl-I・Ctrl-K は同じに働き（入れ子ではいちばん内側の段だけ）、替わった語は次のキーで",
        # 送り仮名付きの変換でも Ctrl-R で登録できるようにしたときに書き換えた行。
        "送り仮名付きの変換では Ctrl-R は何もしない。登録する単語を組み立てる段でも、Ctrl-J の直後の",
        # リアルタイムガイドを常に出すようにしたときに書き換えた行。
        "Ctrl-J を押してから30秒の間は、ローマ字を打つたびに、いま Ctrl-J を押したら出る第1候補が",
        "入力パネルの上の行に `[日本語]` の形で出る（`Nihongo` → [日本語]、`nihongo` → [にほんご]）。",
        "第1候補の表示中と選び直し中は出ない。30秒は Ctrl-J を押すたびに戻る。30秒たつか、Ctrl-G を",
        "押すか、フォーカスが移ると消え、次に Ctrl-J を押すまで出ない。Ctrl-G のほかの働き（ローマ字を",
        "そのまま確定する、選び直しを取り消す）は変わらない。設定項目は無い。",
    },
    ("fcitx5-sekka", "en"): {
        'separate dictionary is needed. See "License" for the source and license of the dictionary.',
        '"Dictionary search").',
        'Tumbleweed or Debian testing), build from source as described in "Building" below.',
        '| Dictionary path | empty (searched automatically; see "Dictionary search") |',
        # 選択キーを文字列（記号も可）にしたときに書き換えた行。
        "| Candidate selection keys (`SelectionKeys`) | `asdfjkl` (the home row `a s d f j k l`, 7 per page). `1234567890` (the digits, 10 per page) can also be chosen |",
        # ローマ字の途中から Ctrl-U・I・K・L・E で直接その種類の候補にしたときに書き換えた行。
        "is when the display was switched with Ctrl-U, Ctrl-I or Ctrl-K right after Ctrl-J placed the",
        "first candidate (see below): then the switched candidate is selected and the window opens on",
        "the page that holds it.",
        "switches the display to the hiragana candidate and Ctrl-I or Ctrl-K to the katakana",
        "candidate, without opening the candidate window (`Kanji` Ctrl-J Ctrl-K → カンジ). Nothing is",
        "committed; the switched word is committed by the next key (generated hiragana and katakana are",
        "not learned). If the reading has no candidate of that kind, nothing changes. Pressing Ctrl-J",
        "next starts reselection with the switched candidate selected. The other Ctrl + letter keys at",
        "this point (Ctrl-A, Ctrl-L, Ctrl-E and so on) commit the displayed word and then pass the key",
        "to the application.",
        "nothing for a conversion with okurigana. While building the word to register, Ctrl-U, Ctrl-I",
        "and Ctrl-K right after Ctrl-J work the same way (only in the innermost step when registrations",
        "are nested), and the switched word goes in at the word's cursor with the next key. The label",
        # 送り仮名付きの変換でも Ctrl-R で登録できるようにしたときに書き換えた行。
        "Ctrl-R, and moving the focus away ends registration without committing anything. Ctrl-R does",
        # リアルタイムガイドを常に出すようにしたときに書き換えた行。
        "For 30 seconds after Ctrl-J, each time you type romaji, the first candidate that Ctrl-J would",
        "give right now is shown on the top line of the input panel in the form `[日本語]` (`Nihongo` →",
        "[日本語], `nihongo` → [にほんご]). It is not shown while the first candidate is displayed or",
        "during reselection. The 30 seconds start over each time you press Ctrl-J. The guide disappears",
        "when the 30 seconds run out, when you press Ctrl-G, or when the focus moves away, and does not",
        "appear again until the next Ctrl-J. Ctrl-G's other effects (committing the romaji as it is,",
        "cancelling a reselection) are unchanged. There is no setting for it.",
    },
    # 「fcitx5-sekka の README の操作の節」を docs/usage の操作の節に直した行と、README の設定の節を
    # 既存の docs/settings.md に重ねずに合わせたので消えた行（設定の表は docs/settings*.md の
    # 「項目と既定値」の表が同じ8項目を持つ）。
    ("windows-sekka", "ja"): {
        "細かな規則は fcitx5-sekka の README の",
        "[操作](https://github.com/YuSabo90002/fcitx5-sekka#操作)の節にあり、Windows 版でも結果は同じ。",
        "## 設定",
        "開いたままのアプリでも次の打鍵から効く（選択キーと候補の配置は次に開く候補ウィンドウから）。設定は",
        "`%APPDATA%\\Sekka\\config.json`（UTF-8 の JSON）に入り、手で書くこともできる。",
        "| 項目（ファイルの名前） | 既定値 |",
        "| 辞書のパス（`DictionaryPath`） | 空（`sekka-server.exe` と同じフォルダの `master-dict.db`） |",
        "| ユーザー辞書のパス（`UserDictionaryPath`） | 空（`%APPDATA%\\Sekka\\user-dict.db`） |",
        "| 変換キー（`TriggerKey`） | `[\"Control+j\"]`（1〜16個のキー。どれを押しても変換する） |",
        "| SandS（`SandS`） | `false`（OFF） |",
        "| sticky shift のキー（`StickyShiftKey`） | 空（sticky shift は OFF） |",
        "| ヒントのキー（`HintKey`） | `semicolon`（`;`） |",
        "| 選択キー（`SelectionKeys`） | `asdfjkl`（1ページ7件）。`1234567890`（数字、1ページ10件）も選べる |",
        "| 候補の配置（`CandidateLayout`） | `Vertical`（縦）。`Horizontal`（横）も選べる |",
        "設定ファイルに正しくない値があると、その項目だけ既定値になり、入力位置の近くに知らせが1回出る。ダイアログの",
        "使い方・設定ファイルの書き方・キーの書き方は [docs/settings.md](docs/settings.md) にある。",
        # ローマ字の途中から Ctrl-U・I・K・L・E で直接その種類の候補にしたときに書き換えた行。
        "Ctrl-K でカタカナの候補に、候補ウィンドウを開かずに表示が替わる（`Kanji` Ctrl-J Ctrl-K → カンジ）。",
        "何も確定せず、替わった語は次のキーで確定する（生成したひらがな・カタカナは学習しない）。",
        "先頭の候補を選んでいる（Ctrl-U・Ctrl-I・Ctrl-K で表示を替えてから開いたときは、替えた候補を選ぶ）。",
        # 送り仮名付きの変換でも Ctrl-R で登録できるようにしたときに書き換えた行。
        "になる。Esc（または Ctrl-G）で取り消すと Ctrl-R を押す直前の状態へ戻る。送り仮名付きの変換では Ctrl-R",
        "は何もしない。登録する単語の中では ← → Home End でカーソルを動かせ、BackSpace・Delete で1文字ずつ消せる。",
        # リアルタイムガイドを常に出すようにしたときに書き換えた行。
        "Ctrl-J を押してから30秒の間は、ローマ字を打つたびに、いま Ctrl-J を押したら出る第1候補がプリエディットの",
        "近くの小さな窓に `[日本語]` の形で出る（`Nihongo` → [日本語]、`nihongo` → [にほんご]）。30秒たつか、",
        "Ctrl-G を押すか、フォーカスが移ると消える。ローマ字を打っている途中の Ctrl-G は、ローマ字をそのまま",
        "確定する。",
    },
    ("windows-sekka", "en"): {
        "[Usage](https://github.com/YuSabo90002/fcitx5-sekka/blob/master/README.en.md#usage) section of",
        "the fcitx5-sekka README, and the results are the same on Windows.",
        "## Configuration",
        "The settings are stored in `%APPDATA%\\Sekka\\config.json` (JSON in UTF-8), which can also be",
        "written by hand.",
        "| Item (name in the file) | Default |",
        "| Dictionary path (`DictionaryPath`) | empty (`master-dict.db` in the folder of `sekka-server.exe`) |",
        "| User dictionary path (`UserDictionaryPath`) | empty (`%APPDATA%\\Sekka\\user-dict.db`) |",
        "| Conversion keys (`TriggerKey`) | `[\"Control+j\"]` (1 to 16 keys; any of them converts) |",
        "| SandS (`SandS`) | `false` (off) |",
        "| Sticky shift key (`StickyShiftKey`) | empty (sticky shift off) |",
        "| Hint key (`HintKey`) | `semicolon` (`;`) |",
        "| Selection keys (`SelectionKeys`) | `asdfjkl` (7 per page). `1234567890` (the digits, 10 per page) can also be chosen |",
        "| Candidate layout (`CandidateLayout`) | `Vertical`. `Horizontal` can also be chosen |",
        "When the settings file has an invalid value, only that item falls back to its default, and a",
        "notice appears once near the input position. How to use the dialog, how to write the settings",
        "file and how to write keys are described in [docs/settings.md](docs/settings.md) (in Japanese).",
        # ローマ字の途中から Ctrl-U・I・K・L・E で直接その種類の候補にしたときに書き換えた行。
        "the display to the hiragana candidate and Ctrl-I or Ctrl-K to the katakana candidate, without",
        "opening the candidate window (`Kanji` Ctrl-J Ctrl-K → カンジ). Nothing is committed; the switched",
        "word is committed by the next key (generated hiragana and katakana are not learned).",
        "first candidate of the first page is selected (when the display was switched with Ctrl-U, Ctrl-I",
        "or Ctrl-K before it opened, the switched candidate is selected).",
        # 送り仮名付きの変換でも Ctrl-R で登録できるようにしたときに書き換えた行。
        "the state right before Ctrl-R. Ctrl-R does nothing for a conversion with okurigana. Inside the word",
        # リアルタイムガイドを常に出すようにしたときに書き換えた行。
        "For 30 seconds after Ctrl-J, each time you type romaji, the first candidate that Ctrl-J would give",
        "right now is shown in a small window near the preedit in the form `[日本語]` (`Nihongo` →",
        "[日本語], `nihongo` → [にほんご]). It disappears when the 30 seconds run out, when you press Ctrl-G,",
        "or when the focus moves away. Ctrl-G while typing romaji commits the romaji as it is.",
    },
}


def _show(rev: str, path: str) -> str:
    return subprocess.run(
        ["git", "show", f"{rev}:{path}"],
        cwd=REPO_ROOT, capture_output=True, text=True, check=True,
    ).stdout


def _in_order(lines: list, current: list) -> bool:
    """lines が current の中に同じ順で（間に別の行を挟んでもよい）あるか。"""
    it = iter(current)
    return all(any(line == c for c in it) for line in lines)


def test_PUBLISHING_の既存の文面は変わっていない():
    path = "PUBLISHING.md"
    current = (REPO_ROOT / path).read_text(encoding="utf-8").splitlines()
    it = iter(current)
    for line in _show(BASELINE, path).splitlines():
        if line in REWORDED[path]:
            continue
        assert any(line == c for c in it), f"{path}: 既存の行が消えたか順が変わった: {line!r}"


def _sections(lines: list) -> list:
    """`## ` の見出しごとに分ける（見出しの前の部分も1つの節。コードブロックの中は分けない）。"""
    parts = [[]]
    fenced = False
    for line in lines:
        if line.lstrip().startswith("```"):
            fenced = not fenced
        if not fenced and line.startswith("## "):
            parts.append([])
        parts[-1].append(line)
    return [p for p in parts if p]


@pytest.mark.parametrize("subtree,lang", [(s, l) for s in SPLIT_SUBTREES for l in LANGS])
def test_分ける前の文面は変わっていない(subtree, lang):
    """分ける前の README の行が、同じ言語の README か docs/ の文書に残り、節ごとに1つのファイルで同じ順に並ぶ。"""
    reworded = SPLIT_REWORDED.get((subtree, lang), set())
    baseline = [_mask_soname(line) for line in _show(SPLIT_BASE, f"{subtree}/{README[lang]}").splitlines()]
    files = {
        p: [_mask_soname(line) for line in p.read_text(encoding="utf-8").splitlines()]
        for p in _lang_files(subtree, lang)
    }
    everything = {line for lines in files.values() for line in lines}
    for line in baseline:
        if line not in reworded:
            assert line in everything, f"{subtree} {lang}: 分ける前の行が無くなったか変わった: {line!r}"
    for section in _sections(baseline):
        # 空行と表の区切りの行は字面を持たないので、並びは見ない（有無は上で見た）
        kept = [line for line in section if line not in reworded and line.strip() and not TABLE_RULE_RE.match(line)]
        assert any(_in_order(kept, lines) for lines in files.values()), (
            f"{subtree} {lang}: 節 {section[0]!r} の行が1つのファイルの中に同じ順で無い"
        )
    # 除いた行は分ける前の README に本当にあった（字面の誤りで何も除かないことを防ぐ）
    assert reworded <= set(baseline), reworded - set(baseline)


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
