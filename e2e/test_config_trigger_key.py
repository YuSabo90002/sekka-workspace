"""FR-007（変換トリガーキーをユーザーが設定で変更できる）のE2E。

`org.fcitx.Fcitx.Controller1` の `GetConfig`/`SetConfig` で `TriggerKey` を
変更し、fcitx5を再起動せずに新しいキーで変換でき、旧 `Control+j` では
変換しないことを確認する（D-104/D-106/D-108/D-109/D-110/D-111/D-112）。

05-RESEARCH.md Common Pitfalls Pitfall 1のとおり、`RawConfig`のD-Bus表現は
「文字列＋型タグ」であり、期待値も文字列で書く（`isinstance(value, bool)`の
ようなアサートはしない）。

**実装時の発見（プランからの逸脱）:** プラン本文は変換確認に "Ka"（1モーラ、
かなキー"か"）を使う例を示すが、実測したところ mini-dict.skk の1文字記号
見出し語（"," "."）が `lookup_dictionary` のSymSpell経路4で
`delete_variants("か") == [""]` と衝突し、"か"ではなく記号候補（"，"）が
第1候補になってしまう（プラン非対象のcontext.rs/symspell.rsに起因する
既存バグ、1モーラ入力＋1文字辞書見出し語の組み合わせでのみ発現）。
本テストのスコープ外のため深追いせず、2モーラ以上の既存語 "Nihongo"→"日本語"
（ミニ辞書に完全一致する既存語、e2e/test_key_operations.py等でも使用実績あり）
に差し替えて同じ振る舞い（新キーで変換・旧キーで変換しない）を確認する。
"""

from __future__ import annotations

import pytest

from dbus_helpers import (
    CONTROL,
    KEYSYM,
    SEKKA_ADDON_URI,
    config_option_types,
    drain_all,
    get_config,
    process_key,
    send_text,
    set_config,
)


@pytest.mark.e2e
@pytest.mark.slow
def test_SetConfigでトリガーキーをControl_spaceに変えると新キーで変換し旧Ctrl_Jでは変換しない(
    mini_dict_db, sekka_session_factory
):
    session = sekka_session_factory(dict_path=mini_dict_db)
    conn, addr, queue = session.conn, session.addr, session.queue

    # Arrange: GetConfigが例外を投げずに返り、descにDictionaryPath/
    # UserDictionaryPath/TriggerKeyが現れる（D-104）。TriggerKeyのTypeStringは
    # fcitx-config/optiontypename.hからの導出どおりList|Key（実測）。
    value, desc = get_config(conn, SEKKA_ADDON_URI)
    assert value[0] == "a{sv}"
    types = config_option_types(desc)
    assert "DictionaryPath" in types
    assert "UserDictionaryPath" in types
    assert "TriggerKey" in types
    assert types["TriggerKey"] == "List|Key", (
        f"TriggerKeyのTypeStringが期待と異なる（実測: {types['TriggerKey']}）"
    )

    # Act 1: TriggerKeyをControl+spaceに変える。
    set_config(
        conn,
        SEKKA_ADDON_URI,
        {"TriggerKey": ("a{sv}", {"0": ("s", "Control+space")})},
    )

    # Assert 1: 新キー（Ctrl-Space）で変換が起きる（D-106/D-108）。
    # drain_allでsettle秒待ち、直近（最後）のUpdateFormattedPreeditを見る
    # （既存test_key_operations.pyの観測点と同じ粒度。各文字キーもpreeditを
    # 更新するため、最初の1件ではなく最後の1件を見る必要がある）。
    queue.clear()
    assert all(send_text(conn, addr, "Nihongo")), "Nihongoの全キーがhandled=Trueであるはず"
    assert process_key(conn, addr, KEYSYM["space"], state=CONTROL) is True
    step1 = drain_all(conn, queue, settle=0.1)
    assert step1["UpdateFormattedPreedit"][-1].body[0] == [("日本語", 0)], (
        "Ctrl-Spaceで変換結果が来ていない"
        f"（実測: {step1['UpdateFormattedPreedit'][-1].body[0]}）"
    )
    queue.clear()

    # Act 2 / Assert 2: 旧Ctrl-Jでは変換が起きない（D-108/D-111）。判定は
    # プリエディットがローマ字のまま（変換結果"日本語"になっていない）こと
    # （既存test_key_operations.pyの観測点と同じ粒度）。確定表示状態に残った
    # last_commitは次のローマ字入力の1文字目でflushされる（D-12の単一フラッシュ
    # 点）ため、明示的なリセットAPIを呼ばなくても素のInput状態から始め直せる。
    assert all(send_text(conn, addr, "Nihongo")), "Nihongoの全キーがhandled=Trueであるはず"
    consumed = process_key(conn, addr, KEYSYM["j"], state=CONTROL)
    assert consumed is True, "旧Ctrl-Jもキー自体はhandledになる（D-03のその他のキー経路）"
    step2 = drain_all(conn, queue, settle=0.1)
    preedit_text = step2["UpdateFormattedPreedit"][-1].body[0]
    assert preedit_text != [("日本語", 0)], (
        f"旧Ctrl-Jで変換が起きてしまっている（実測プリエディット: {preedit_text}）"
    )


@pytest.mark.e2e
@pytest.mark.slow
def test_設定スキーマにあいまい検索閾値の項目が無い(mini_dict_db, sekka_session_factory):
    """D-112: あいまい検索閾値（`FuzzyThreshold`）は設定面から削除されており、
    `GetConfig`のdescに`Integer`型のオプションが1つも現れない。残り3項目
    （`DictionaryPath`/`UserDictionaryPath`/`TriggerKey`）だけが value 辞書の
    キー集合と一致する。期待値は文字列で書く（Pitfall 1: `Boolean`も
    `Integer`も`("s", "...")`として届くため、型で判定しようとすると
    静かにすり抜ける。ここで見るのはdesc側のTypeString文字列）。
    """
    session = sekka_session_factory(dict_path=mini_dict_db)
    conn = session.conn

    value, desc = get_config(conn, SEKKA_ADDON_URI)
    types = config_option_types(desc)

    assert "Integer" not in types.values(), (
        f"あいまい検索閾値のIntegerオプションが残っている（実測: {types}）"
    )
    assert set(value[1].keys()) == {"DictionaryPath", "UserDictionaryPath", "TriggerKey"}, (
        f"value辞書のキー集合が期待と異なる（実測: {set(value[1].keys())}）"
    )
