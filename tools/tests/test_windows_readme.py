"""公開 windows-sekka の README と docs/ の文書（日英）を静的に検査する（M028 の INTENT SC1、E1・E2、N1・N2 の機械で見られる分）。

Linux の `SUBTREES`（`test_readme_install.py`）とは別に置く。README を短い概要と `docs/<topic>.md`・
`docs/<topic>.en.md` に分けたので、節は次の文書にある: 入れ方・消し方・未署名であることと警告は
`docs/install*.md`、操作は `docs/usage*.md`、設定は `docs/settings*.md`、ライセンスは README。
- E1: 日英の各組（README・install・usage・settings）で、見出し（`#`・`##`・`###`）の数と並び（レベルの列）が
  同じで、各表の行数の列（打鍵表・操作表・設定の表を含む）が同じ。コードブロックも同じ。
- Interface contract の見出し（日本語の `## 入れ方`・`## 消し方`・`## 未署名であることと警告`、
  英語の `## Installation`・`## Uninstallation`・`## Unsigned binaries and warnings`）が `docs/install*.md` に
  ちょうど1つずつある。README は入れ方の要点（リリースのページ・`SHA256SUMS`・`Get-FileHash`）を書き、
  `docs/install*.md` へリンクする。
- E2: 入れ方の節にリリースのページ・`SHA256SUMS`・`Get-FileHash`、消し方の節に `%APPDATA%\\Sekka`。
- 設定の表に8項目のファイルの名前。ライセンスの節に GPL-3.0-or-later・GPL-2.0-or-later・`LICENSE`・`DICTIONARY`。
- N1: 未署名の節に SmartScreen と Smart App Control があり、README と docs/ の文書に Windows の守りを切る
  手順の字面が無い。
- 操作の文書は、基本の打ち方の表と Windows での見え方を持ち、どの版でも同じ操作は公開 libsekka の
  `docs/usage.md`・`docs/usage.en.md` へリンクする。
"""

import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
WINDOWS = REPO_ROOT / "windows-sekka"
LANGS = ["ja", "en"]
# 文書 → 言語 → パス（日英の組。docs/manual-check.md は日本語だけの手順書なので組に入らない）
DOCS = {
    "readme": {"ja": WINDOWS / "README.md", "en": WINDOWS / "README.en.md"},
    "install": {"ja": WINDOWS / "docs/install.md", "en": WINDOWS / "docs/install.en.md"},
    "usage": {"ja": WINDOWS / "docs/usage.md", "en": WINDOWS / "docs/usage.en.md"},
    "settings": {"ja": WINDOWS / "docs/settings.md", "en": WINDOWS / "docs/settings.en.md"},
}

# 言語 → 節 → (文書, 見出し)（Interface contract の3つと、ほかに中身を見る節）
SECTIONS = {
    "ja": {
        "install": ("install", "## 入れ方"),
        "uninstall": ("install", "## 消し方"),
        "unsigned": ("install", "## 未署名であることと警告"),
        "usage": ("usage", "## まず使ってみる"),
        "look": ("usage", "## Windows での見え方"),
        "config": ("settings", "## 項目と既定値"),
        "license": ("readme", "## ライセンス"),
        "readme_install": ("readme", "## 入れ方"),
    },
    "en": {
        "install": ("install", "## Installation"),
        "uninstall": ("install", "## Uninstallation"),
        "unsigned": ("install", "## Unsigned binaries and warnings"),
        "usage": ("usage", "## Try it first"),
        "look": ("usage", "## How it looks on Windows"),
        "config": ("settings", "## Items and defaults"),
        "license": ("readme", "## License"),
        "readme_install": ("readme", "## Installation"),
    },
}
CONTRACT = ["install", "uninstall", "unsigned"]

RELEASES = "https://github.com/YuSabo90002/windows-sekka/releases"
CONFIG_NAMES = [
    "DictionaryPath",
    "UserDictionaryPath",
    "TriggerKey",
    "SandS",
    "StickyShiftKey",
    "HintKey",
    "SelectionKeys",
    "CandidateLayout",
]
# Windows の守り（SmartScreen・Smart App Control・Defender）を全体で切る手順の字面（N1）。大文字と小文字は区別しない。
FORBIDDEN = [
    "Set-MpPreference",
    "Add-MpPreference",
    "Remove-MpPreference",
    "DisableRealtimeMonitoring",
    "ExclusionPath",
    "Set-ItemProperty",
    "reg add",
    "regedit",
    "turn off",
    "turn it off",
    "switch off",
    "disable",
    "無効にして",
    "無効にする",
    "無効化",
    "オフにして",
    "オフにする",
    "切って",
    "切る手順",
    "除外",
]

HEADING_RE = re.compile(r"^(#{1,3}) \S")
FENCE_RE = re.compile(r"^```[^\n]*\n(.*?)^```", re.M | re.S)


def _text(lang: str, doc: str = "readme") -> str:
    return DOCS[doc][lang].read_text(encoding="utf-8")


def _outside_fences(text: str) -> list:
    """コードブロックの外の行。"""
    lines = []
    fenced = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if not fenced:
            lines.append(line)
    return lines


def heading_levels(text: str) -> list:
    """`#`・`##`・`###` の見出しのレベルの列（コードブロックの中は数えない）。"""
    return [len(m.group(1)) for line in _outside_fences(text) if (m := HEADING_RE.match(line))]


def table_rows(text: str) -> list:
    """各表の本体の行数の列（見出しの行と区切りの行を除く）。"""
    counts = []
    current = None
    for line in _outside_fences(text):
        if line.startswith("|"):
            current = 0 if current is None else current + 1
        else:
            if current is not None:
                counts.append(current - 1)
            current = None
    if current is not None:
        counts.append(current - 1)
    return counts


def code_blocks(text: str) -> list:
    return FENCE_RE.findall(text)


def _section(lang: str, key: str) -> str:
    """節（見出しから次の `## ` の見出しの手前まで）。"""
    doc, head = SECTIONS[lang][key]
    text = _text(lang, doc)
    start = text.index(head + "\n")
    end = text.find("\n## ", start + len(head))
    return text[start:] if end < 0 else text[start:end + 1]


def test_文書が日英ともにある():
    for doc in DOCS:
        for lang in LANGS:
            assert DOCS[doc][lang].is_file(), DOCS[doc][lang]


@pytest.mark.parametrize("doc", list(DOCS))
def test_e1_見出しの数と並びが日英で同じ(doc):
    ja, en = heading_levels(_text("ja", doc)), heading_levels(_text("en", doc))
    assert ja == en, (doc, ja, en)
    assert ja[0] == 1 and ja.count(1) == 1, (doc, ja)
    assert len(ja) >= 3, (doc, ja)


def test_e1_文書の見出しを合わせると分ける前の数以上ある():
    # README・install・usage・settings を合わせた見出しは、分ける前の README の見出し（10 以上）を下らない
    assert sum(len(heading_levels(_text("ja", doc))) for doc in DOCS) >= 10


@pytest.mark.parametrize("doc", list(DOCS))
def test_e1_表の行数の列が日英で同じ(doc):
    ja, en = table_rows(_text("ja", doc)), table_rows(_text("en", doc))
    assert ja == en, (doc, ja, en)
    assert all(n > 0 for n in ja), (doc, ja)


def test_e1_表がそろっている():
    # 基本の打ち方の表（usage）と設定の表（settings）
    assert len(table_rows(_text("ja", "usage"))) >= 1
    assert len(table_rows(_text("ja", "settings"))) >= 1


@pytest.mark.parametrize("doc", list(DOCS))
def test_e1_コードブロックが日英で同じ(doc):
    # settings の PowerShell の例は `# ` のコメントだけが言語ごとに違うので、コメントの行を除いて比べる
    def strip_comments(blocks):
        return ["\n".join(l for l in b.splitlines() if not l.startswith("# ")) for b in blocks]

    ja, en = code_blocks(_text("ja", doc)), code_blocks(_text("en", doc))
    assert len(ja) == len(en), (doc, len(ja), len(en))
    assert strip_comments(ja) == strip_comments(en), doc


def test_e1_見出しか表の行を1つ消すと食い違う():
    text = _text("ja", "usage")
    heading = next(line for line in text.splitlines() if line.startswith("## "))
    no_heading = text.replace(heading + "\n", "", 1)
    assert heading_levels(no_heading) != heading_levels(_text("en", "usage"))

    row = next(line for line in text.splitlines() if line.startswith("| `Nihongo` Ctrl-J"))
    no_row = text.replace(row + "\n", "", 1)
    assert table_rows(no_row) != table_rows(_text("en", "usage"))


@pytest.mark.parametrize("lang", LANGS)
def test_契約の見出しがちょうど1つずつある(lang):
    lines = _text(lang, "install").splitlines()
    for key in CONTRACT:
        doc, head = SECTIONS[lang][key]
        assert doc == "install"
        assert lines.count(head) == 1, (lang, head)


@pytest.mark.parametrize("lang", LANGS)
def test_READMEに入れ方の要点とinstallへのリンクがある(lang):
    section = _section(lang, "readme_install")
    for needle in [RELEASES, "SHA256SUMS", "Get-FileHash", "setup.exe"]:
        assert needle in section, (lang, needle)
    target = "docs/install.md" if lang == "ja" else "docs/install.en.md"
    assert f"]({target})" in section, (lang, target)


@pytest.mark.parametrize("lang", LANGS)
def test_e2_入れ方の節にリリースのページとSHA256SUMSとGet_FileHashがある(lang):
    section = _section(lang, "install")
    for needle in [RELEASES, "SHA256SUMS", "Get-FileHash", "-Algorithm SHA256", "sekka-0.1.0-setup.exe"]:
        assert needle in section, (lang, needle)


@pytest.mark.parametrize("lang", LANGS)
def test_e2_消し方の節にAPPDATAのSekkaが残ると書いてある(lang):
    section = _section(lang, "uninstall")
    assert "%APPDATA%\\Sekka" in section, lang
    assert ("インストールされているアプリ" if lang == "ja" else "Installed apps") in section, lang


@pytest.mark.parametrize("lang", LANGS)
def test_設定の表に8項目の名前がある(lang):
    section = _section(lang, "config")
    rows = [line for line in section.splitlines() if line.startswith("| ") and "`" in line]
    for name in CONFIG_NAMES:
        assert any(f"（`{name}`）" in r or f"(`{name}`)" in r for r in rows), (lang, name)
    assert "%APPDATA%\\Sekka\\config.json" in _text(lang, "settings"), lang
    target = "docs/settings.md" if lang == "ja" else "docs/settings.en.md"
    assert f"]({target})" in _text(lang), (lang, target)


@pytest.mark.parametrize("lang", LANGS)
def test_ライセンスの節がGPLの2つとLICENSEとDICTIONARYを指す(lang):
    section = _section(lang, "license")
    for needle in ["GPL-3.0-or-later", "GPL-2.0-or-later", "](LICENSE)", "](DICTIONARY)", "SKK-JISYO.L"]:
        assert needle in section, (lang, needle)


@pytest.mark.parametrize("lang", LANGS)
def test_n1_未署名の節にSmartScreenとSmart_App_Controlがある(lang):
    section = _section(lang, "unsigned")
    assert "SmartScreen" in section, lang
    assert "Smart App Control" in section, lang
    assert ("未署名" if lang == "ja" else "unsigned") in section, lang
    # そのファイルについてだけ越える手順
    for needle in (["詳細情報", "実行", "保持する"] if lang == "ja" else ["More info", "Run anyway", "Keep anyway"]):
        assert needle in section, (lang, needle)


@pytest.mark.parametrize("doc", list(DOCS))
@pytest.mark.parametrize("lang", LANGS)
def test_n1_全体で守りを切る手順の字面が無い(lang, doc):
    text = _text(lang, doc).lower()
    for word in FORBIDDEN:
        assert word.lower() not in text, (lang, doc, word)


@pytest.mark.parametrize("lang", LANGS)
def test_打鍵表とWindowsでの見え方がある(lang):
    assert re.search(r"^\| `Nihongo` Ctrl-J \| 日本語 \|$", _section(lang, "usage"), re.M), lang
    look = _section(lang, "look")
    for needle in ["Ctrl-R", "Ctrl-X", "`[日本語]`", "%APPDATA%\\Sekka\\user-dict.db"]:
        assert needle in look, (lang, needle)


@pytest.mark.parametrize("lang", LANGS)
def test_どの版でも同じ操作はlibsekkaの文書へリンクする(lang):
    name = "usage.md" if lang == "ja" else "usage.en.md"
    url = f"https://github.com/YuSabo90002/libsekka/blob/master/docs/{name}"
    for doc in ["readme", "usage"]:
        assert f"]({url})" in _text(lang, doc), (lang, doc)
    # Alt を押しながら打つ機能は Linux 版だけなので、Windows 版の操作の文書では案内しない
    assert "Alt" not in _text(lang, "usage"), lang
