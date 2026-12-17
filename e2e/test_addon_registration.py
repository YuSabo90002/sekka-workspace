"""FR-008（fcitx5モジュールとして正しく登録され入力メソッド選択画面に表示される）のE2E。

D-107の配布メタデータ4点修正（Configurable=Trueの入力メソッド側追加、実体の無い
アイコン指定の削除、[Addon/Dependencies]の追加、未置換プレースホルダの辞書リスト
ファイル削除）を、`Controller1.AvailableInputMethods` / `GetAddonsV2` / 両URIの
`GetConfig` で実測して固定する。アイコンは2026-12-14に実体（`fcitx-sekka.svg`）を
入れて、`Icon=fcitx-sekka`を戻した。

05-RESEARCH.md Common Pitfalls Pitfall 3（`AvailableInputMethods`の末尾boolが
実装前はFalse）とPitfall 4（`.conf.in.in`の二重置換漏れ）、`## Assumptions Log`
A1（`GetAddonsV2`の末尾2つの`as`配列のどちらが必須依存かは未確定）を実測で
決着させる。
"""

from __future__ import annotations

import xml.etree.ElementTree as ET

import pytest

from conftest import SEKKA_PREFIX
from dbus_helpers import (
    SEKKA_ADDON_URI,
    SEKKA_IM_URI,
    available_input_methods,
    config_option_types,
    get_addons_v2,
    get_config,
    set_config,
)


def _sekka_row(rows):
    matches = [r for r in rows if r[0] == "sekka"]
    assert len(matches) == 1, f"sekka行がちょうど1件のはず（実測: {matches}）"
    return matches[0]


@pytest.mark.e2e
@pytest.mark.slow
def test_入力メソッド一覧のsekka行が設定可能フラグを立てている(mini_dict_db, sekka_session_factory):
    """Pitfall 3: 実装前の実測は
    `('sekka', 'Sekka', '', 'fcitx-sekka', '石', 'ja', False)` で末尾boolがFalse、
    アイコン列（4番目）が実体の無い`fcitx-sekka`だった。末尾boolを実測で確認する。
    アイコン列は下の`test_入力メソッドのアイコン名にアイコンの実体がある`で確かめる。
    """
    session = sekka_session_factory(dict_path=mini_dict_db)
    conn = session.conn

    rows = available_input_methods(conn)
    row = _sekka_row(rows)
    print(f"[available_input_methods] sekka行の実測: {row}")

    assert row[1] == "Sekka", f"2番目の要素(name)が想定と異なる（実測: {row}）"
    assert row[4] == "✦", f"4番目の要素(label)が想定と異なる（実測: {row}）"
    assert row[5] == "ja", f"5番目の要素(langCode)が想定と異なる（実測: {row}）"
    assert row[6] is True, f"末尾bool(Configurable)がまだFalse（実測: {row}）"


ICON_PATH = SEKKA_PREFIX / "share" / "icons" / "hicolor" / "scalable" / "apps" / "fcitx-sekka.svg"


@pytest.mark.e2e
@pytest.mark.slow
def test_入力メソッドのアイコン名にアイコンの実体がある(mini_dict_db, sekka_session_factory):
    """D-107④で外したアイコンを戻した。入力メソッド一覧のアイコン列が`fcitx-sekka`で、
    その名前のアイコンが`cmake --install`でhicolorテーマのscalableに入っていることを
    確かめる。アイコンはどの描画系でも同じに見えるよう、メッシュグラデーションと
    scriptを含まない素のSVGでなければならない（Inkscapeのメッシュは librsvg・Qt で
    描かれず、背景が抜ける）。
    """
    session = sekka_session_factory(dict_path=mini_dict_db)
    row = _sekka_row(available_input_methods(session.conn))
    print(f"[available_input_methods] sekka行の実測: {row}")
    assert row[3] == "fcitx-sekka", f"アイコン列が想定と異なる（実測: {row[3]!r}）"

    assert ICON_PATH.is_file(), f"アイコンが入っていない: {ICON_PATH}（cmake --install を確かめる）"
    root = ET.parse(ICON_PATH).getroot()
    assert root.tag == "{http://www.w3.org/2000/svg}svg", f"SVGでない（根の要素: {root.tag}）"
    tags = {el.tag.rsplit("}", 1)[-1] for el in root.iter()}
    assert not tags & {"meshgradient", "script"}, f"素のSVGでない（要素: {sorted(tags)}）"


@pytest.mark.e2e
@pytest.mark.slow
def test_入力メソッドURIとアドオンURIが同じ設定を返す(mini_dict_db, sekka_session_factory):
    """Pitfall 2の切り分け: アドオン側のoverrideと入力メソッド側の
    `Configurable=True`はどちらが欠けても別のエラーになる。両方が揃っていれば
    `fcitx://config/im/sekka`も例外を投げずアドオンURIと同じオプション名集合を
    返す（`InputMethodEngine::getConfigForInputMethod`の既定実装が`getConfig()`
    へ委譲するため）。
    """
    session = sekka_session_factory(dict_path=mini_dict_db)
    conn = session.conn

    addon_value, addon_desc = get_config(conn, SEKKA_ADDON_URI)
    im_value, im_desc = get_config(conn, SEKKA_IM_URI)

    addon_types = config_option_types(addon_desc)
    im_types = config_option_types(im_desc)
    print(f"[get_config] addon側オプション名: {set(addon_types)}")
    print(f"[get_config] im側オプション名: {set(im_types)}")

    assert set(im_types.keys()) == set(addon_types.keys()), (
        "入力メソッドURIとアドオンURIのオプション名集合が異なる"
        f"（アドオン: {set(addon_types)}, 入力メソッド: {set(im_types)}）"
    )


@pytest.mark.e2e
@pytest.mark.slow
def test_アドオン一覧のsekka行にcore依存が現れる(mini_dict_db, sekka_session_factory):
    """RESEARCH.md `## Assumptions Log` A1 / `## Open Questions` #2の決着手順:
    assertを書く前に、既知の比較対象（`unicode`=必須依存coreあり、
    `clipboard`=任意依存のみ）を同じ経路で実測し、末尾2つの`as`配列の
    どちらが必須依存側かを確定してからsekka行を検証する。
    """
    session = sekka_session_factory(dict_path=mini_dict_db)
    conn = session.conn

    addons = get_addons_v2(conn)
    sekka_row = _sekka_row(addons)
    print(f"[get_addons_v2] sekka行の実測: {sekka_row}")

    unicode_rows = [a for a in addons if a[0] == "unicode"]
    clipboard_rows = [a for a in addons if a[0] == "clipboard"]
    print(f"[get_addons_v2] unicode行の実測: {unicode_rows}")
    print(f"[get_addons_v2] clipboard行の実測: {clipboard_rows}")

    assert unicode_rows, (
        "unicodeアドオンがGetAddonsV2に現れない。A1の実測にunicode/clipboardの"
        "両方がロードされている環境が必要（実測環境: fcitx5にunicode.conf/"
        "clipboard.confが同梱されていることを確認済み）"
    )
    assert clipboard_rows, "clipboardアドオンがGetAddonsV2に現れない"

    unicode_row = unicode_rows[0]
    clipboard_row = clipboard_rows[0]

    # unicode.conf実測: [Addon/Dependencies] 0=core:5.1.19 と
    # [Addon/OptionalDependencies] 0=clipboard の両方を持つ。
    # clipboard.conf実測: [Addon/OptionalDependencies]のみ（coreはそちら側）。
    # 末尾2つの配列のうち、unicodeの必須依存側にだけcoreが現れ、clipboardの
    # 同じ添字側には現れない方が「必須依存」列である。
    required_index = None
    for idx in (-2, -1):
        if any("core" in dep for dep in unicode_row[idx]) and not any(
            "core" in dep for dep in clipboard_row[idx]
        ):
            required_index = idx
            break
    assert required_index is not None, (
        "unicode/clipboardの実測からGetAddonsV2の必須依存側の添字を確定できなかった"
        f"（unicode: {unicode_row}, clipboard: {clipboard_row}）"
    )
    print(f"[get_addons_v2] 必須依存側の添字として確定: {required_index}")

    assert any("core" in dep for dep in sekka_row[required_index]), (
        f"sekka行の必須依存配列にcoreが現れていない（実測: {sekka_row}）"
    )


@pytest.mark.e2e
@pytest.mark.slow
def test_同じ値でSetConfigを2回呼んでも登録情報が変わらない(mini_dict_db, sekka_session_factory):
    """FR-008 idempotency edge: 登録は`.conf`ファイル由来であり設定値に依存し
    ないため、同じ値で`SetConfig`を2回呼んでも`AvailableInputMethods`/
    `GetAddonsV2`のsekka行は変わらず、行数も1件のままである。
    """
    session = sekka_session_factory(dict_path=mini_dict_db)
    conn = session.conn

    value, _desc = get_config(conn, SEKKA_ADDON_URI)
    dict_path_value = value[1]["DictionaryPath"]

    before_methods = available_input_methods(conn)
    before_addons = get_addons_v2(conn)
    before_row = _sekka_row(before_methods)
    before_addon_row = _sekka_row(before_addons)

    set_config(conn, SEKKA_ADDON_URI, {"DictionaryPath": dict_path_value})
    set_config(conn, SEKKA_ADDON_URI, {"DictionaryPath": dict_path_value})

    after_methods = available_input_methods(conn)
    after_addons = get_addons_v2(conn)

    sekka_method_rows = [r for r in after_methods if r[0] == "sekka"]
    sekka_addon_rows = [r for r in after_addons if r[0] == "sekka"]
    assert len(sekka_method_rows) == 1, (
        f"同じ値の2回SetConfig後もsekka行は1件のはず（実測: {sekka_method_rows}）"
    )
    assert len(sekka_addon_rows) == 1, (
        f"同じ値の2回SetConfig後もsekkaアドオン行は1件のはず（実測: {sekka_addon_rows}）"
    )
    assert sekka_method_rows[0] == before_row, (
        "同じ値の2回SetConfig後にAvailableInputMethodsのsekka行が変化した"
        f"（前: {before_row}, 後: {sekka_method_rows[0]}）"
    )
    assert sekka_addon_rows[0] == before_addon_row, (
        "同じ値の2回SetConfig後にGetAddonsV2のsekka行が変化した"
        f"（前: {before_addon_row}, 後: {sekka_addon_rows[0]}）"
    )


@pytest.mark.e2e
@pytest.mark.slow
def test_アドオンがロードされる前と変換後で入力メソッド一覧が一致する(mini_dict_db, sekka_session_factory):
    """FR-008 concurrency edge: `org.fcitx.Fcitx5`が名乗った直後
    （`OnDemand=True`によりエンジンのコンストラクタはまだ走っていない）に
    `AvailableInputMethods`を叩いても、変換を1回行った後に叩いたときと同じ
    `sekka`行が返る。
    """
    from dbus_helpers import CONTROL, KEYSYM, drain_all, process_key, send_text

    session = sekka_session_factory(dict_path=mini_dict_db)
    conn, addr, queue = session.conn, session.addr, session.queue

    before_row = _sekka_row(available_input_methods(conn))

    assert all(send_text(conn, addr, "Nihongo")), "Nihongoの全キーがhandled=Trueであるはず"
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    after_row = _sekka_row(available_input_methods(conn))

    assert after_row == before_row, (
        "変換前後でAvailableInputMethodsのsekka行が一致しない"
        f"（前: {before_row}, 後: {after_row}）"
    )
