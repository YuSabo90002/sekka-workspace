"""公開 windows-sekka の README（日英）を静的に検査する（M028 の INTENT SC1、E1・E2、N1・N2 の機械で見られる分）。

Linux の `SUBTREES`（`test_readme_install.py`）とは別に置く。
- E1: `README.md` と `README.en.md` の見出し（`#`・`##`・`###`）の数と並び（レベルの列）が同じで、
  各表の行数の列（打鍵表・操作表・設定の表を含む）が同じ。コードブロックも同じ。
- Interface contract の見出し（日本語の `## 入れ方`・`## 消し方`・`## 未署名であることと警告`、
  英語の `## Installation`・`## Uninstallation`・`## Unsigned binaries and warnings`）がちょうど1つずつある。
- E2: 入れ方の節にリリースのページ・`SHA256SUMS`・`Get-FileHash`、消し方の節に `%APPDATA%\\Sekka`。
- 設定の表に8項目のファイルの名前。ライセンスの節に GPL-3.0-or-later・GPL-2.0-or-later・`LICENSE`・`DICTIONARY`。
- N1: 未署名の節に SmartScreen と Smart App Control があり、全体に Windows の守りを切る手順の字面が無い。
- 打鍵表に `Kanji` + Ctrl-J の行がある。
"""

import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
WINDOWS = REPO_ROOT / "windows-sekka"
READMES = {"ja": WINDOWS / "README.md", "en": WINDOWS / "README.en.md"}
LANGS = ["ja", "en"]

# 言語 → 節の見出し（Interface contract の3つと、ほかに中身を見る節）
SECTIONS = {
    "ja": {
        "install": "## 入れ方",
        "uninstall": "## 消し方",
        "unsigned": "## 未署名であることと警告",
        "usage": "## 操作",
        "config": "## 設定",
        "license": "## ライセンス",
    },
    "en": {
        "install": "## Installation",
        "uninstall": "## Uninstallation",
        "unsigned": "## Unsigned binaries and warnings",
        "usage": "## Usage",
        "config": "## Configuration",
        "license": "## License",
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


def _text(lang: str) -> str:
    return READMES[lang].read_text(encoding="utf-8")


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
    head = SECTIONS[lang][key]
    text = _text(lang)
    start = text.index(head + "\n")
    end = text.find("\n## ", start + len(head))
    return text[start:] if end < 0 else text[start:end + 1]


def test_READMEが日英ともにある():
    for lang in LANGS:
        assert READMES[lang].is_file(), READMES[lang]


def test_e1_見出しの数と並びが日英で同じ():
    ja, en = heading_levels(_text("ja")), heading_levels(_text("en"))
    assert ja == en, (ja, en)
    assert ja[0] == 1 and ja.count(1) == 1, ja
    assert len(ja) >= 10, ja


def test_e1_表の行数の列が日英で同じ():
    ja, en = table_rows(_text("ja")), table_rows(_text("en"))
    assert ja == en, (ja, en)
    # 打鍵表・操作表・SandS・sticky shift・ヒント・設定の表
    assert len(ja) >= 6, ja
    assert all(n > 0 for n in ja), ja


def test_e1_コードブロックが日英で同じ():
    assert code_blocks(_text("ja")) == code_blocks(_text("en"))


def test_e1_見出しか表の行を1つ消すと食い違う():
    text = _text("ja")
    heading = next(line for line in text.splitlines() if line.startswith("### "))
    no_heading = text.replace(heading + "\n", "", 1)
    assert heading_levels(no_heading) != heading_levels(_text("en"))

    row = next(line for line in text.splitlines() if line.startswith("| `Kanji` + Ctrl-J"))
    no_row = text.replace(row + "\n", "", 1)
    assert table_rows(no_row) != table_rows(_text("en"))


@pytest.mark.parametrize("lang", LANGS)
def test_契約の見出しがちょうど1つずつある(lang):
    lines = _text(lang).splitlines()
    for key in CONTRACT:
        head = SECTIONS[lang][key]
        assert lines.count(head) == 1, (lang, head)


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
    assert "%APPDATA%\\Sekka\\config.json" in section, lang
    assert "docs/settings.md" in section, lang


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


@pytest.mark.parametrize("lang", LANGS)
def test_n1_全体で守りを切る手順の字面が無い(lang):
    text = _text(lang).lower()
    for word in FORBIDDEN:
        assert word.lower() not in text, (lang, word)


@pytest.mark.parametrize("lang", LANGS)
def test_打鍵表にKanjiとCtrl_Jの行がある(lang):
    section = _section(lang, "usage")
    assert re.search(r"^\| `Kanji` \+ Ctrl-J \| 漢字 \|$", section, re.M), lang
