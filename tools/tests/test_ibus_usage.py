"""ibus-sekka の操作と設定の文書（`ibus-sekka/docs/usage.md`・`docs/settings.md`）を静的に確かめる（M031 SC2・SC3）。

settings.md:
- 設定ファイルの置き場所（`$XDG_CONFIG_HOME/ibus-sekka/config.json` と `$HOME/.config/ibus-sekka/config.json`）。
- 8項目の名前・型・既定値（T001 の Interface contract「設定ファイル」のとおり）が項目の表に1行ずつある。
- 効く時期: キーの6項目は次のフォーカスから、辞書の場所2つは `ibus restart` の後。
usage.md:
- 知らせの4つの文（T003 の Interface contract）と、通知・候補の上の1行・状態が変わるまで1回。
- IBus での見え方と既知の制限。どの版でも同じ操作は、公開 libsekka の使い方への URL のリンクがある。
"""

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
USAGE = REPO_ROOT / "ibus-sekka" / "docs" / "usage.md"
SETTINGS = REPO_ROOT / "ibus-sekka" / "docs" / "settings.md"
COMMON_USAGE_URL = "https://github.com/YuSabo90002/libsekka/blob/master/docs/usage.md"

ITEMS = {
    "DictionaryPath": '`""`',
    "UserDictionaryPath": '`""`',
    "TriggerKey": '`["Control+j"]`',
    "SandS": "`false`",
    "StickyShiftKey": '`""`',
    "HintKey": '`"semicolon"`',
    "SelectionKeys": '`"asdfjkl"`',
    "CandidateLayout": '`"Vertical"`',
}
KEY_ITEMS = ["TriggerKey", "SandS", "StickyShiftKey", "HintKey", "SelectionKeys", "CandidateLayout"]
NOTICES = ["マスター辞書が見つかりません", "マスター辞書を開けません", "ユーザー辞書を開けません", "設定に誤りがあります"]


def _doc(path: Path = USAGE) -> str:
    return path.read_text(encoding="utf-8")


def _join(text: str) -> str:
    """改行とその後の字下げを除いた文（文書の折り返しをまたいで語を探す）。"""
    return re.sub(r"\n[ \t]*", "", text)


def _flat() -> str:
    return _join(_doc())


def _section(name: str, path: Path = USAGE) -> str:
    m = re.search(rf"^##+ {re.escape(name)}\n(.*?)(?=^##+ |\Z)", _doc(path), re.M | re.S)
    assert m, f"{path.name} に「{name}」の節が無い"
    return m.group(1)


def test_config_location():
    """置き場所が `$XDG_CONFIG_HOME/ibus-sekka/config.json` と、その代わりの `$HOME/.config/ibus-sekka/config.json`。"""
    text = _doc(SETTINGS)
    assert "`$XDG_CONFIG_HOME/ibus-sekka/config.json`" in text
    assert "`$HOME/.config/ibus-sekka/config.json`" in text
    assert "ibus-sekka/config.json" in _section("設定ファイル", SETTINGS)


def test_items_table_names_and_defaults():
    """項目の表に8項目が、名前と既定値の列とともに1行ずつある。"""
    rows = {}
    for line in _section("項目", SETTINGS).splitlines():
        if not line.startswith("| `"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        rows[cells[0].strip("`")] = cells
    assert sorted(rows) == sorted(ITEMS), f"項目の表の行が8項目と違う: {sorted(rows)}"
    for name, default in ITEMS.items():
        assert rows[name][2] == default, f"{name} の既定値が {default} でない: {rows[name][2]!r}"


def test_when_settings_take_effect():
    """キーの6項目は次のフォーカスから、辞書の場所2つは `ibus restart` の後に効く。"""
    when = _join(_section("効く時期", SETTINGS))
    for name in KEY_ITEMS:
        assert f"`{name}`" in when, f"効く時期にキーの項目 {name} が無い"
    assert "次にフォーカスしたときから効く" in when
    assert "`DictionaryPath`・`UserDictionaryPath`" in when and "`ibus restart`" in when


def test_rejected_values():
    """受け付けない値はその項目だけ既定値にして知らせ、読めないファイルは8項目すべて既定値。"""
    rejected = _join(_section("受け付けない値", SETTINGS))
    assert "その項目だけを既定値" in rejected
    assert "8項目すべてを既定値" in rejected
    assert "設定に誤りがあります" in rejected


def test_notices():
    """知らせの4つの文と、通知・候補の上の1行・状態が変わるまで1回・打鍵は止まらない。"""
    notices = _join(_section("失敗の知らせ"))
    for text in NOTICES:
        assert f"`Sekka: {text}`" in notices, f"知らせの文 {text} が無い"
    for word in ["デスクトップの通知", "候補の上の1行", "状態が変わるまで1回", "打鍵は止まりません"]:
        assert word in notices, f"知らせの節に {word!r} が無い"


def test_look_and_link_to_common_usage():
    """IBus での見え方があり、どの版でも同じ操作は公開 libsekka の使い方へリンクする。

    公開ミラーでも切れないよう、参照は公開リポジトリの URL で、モノレポの相対パスは残らない（M032 E2）。
    """
    text = _flat()
    assert f"]({COMMON_USAGE_URL})" in text
    assert "../../" not in text
    section = _join(_section("IBus での見え方"))
    for word in ["「読み 登録 」", "今打っている区切りだけに下線", "候補の上の1行", "SandS", "sticky shift"]:
        assert word in section, f"IBus での見え方の節に {word!r} が無い"


def test_known_limits():
    """既知の制限（キーの離しを渡さないアプリでは SandS が働かない・送り返した Space が届かないことがある）。"""
    limits = _join(_section("既知の制限"))
    assert "キーを離したこと" in limits and "SandS が働きません" in limits
    assert "空白を1つ" in limits
    assert "Qt5" in limits and "XIM" in limits
