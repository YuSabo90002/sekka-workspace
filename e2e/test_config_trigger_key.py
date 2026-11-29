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
    candidates_from_client_side_ui,
    config_option_types,
    drain_all,
    drain_until,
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
    assert set(value[1].keys()) == {
        "DictionaryPath",
        "UserDictionaryPath",
        "TriggerKey",
        "SandS",
        "StickyShiftKey",
        "HintKey",
        "SelectionKeys",
        "CandidateLayout",
    }, (
        f"value辞書のキー集合が期待と異なる（実測: {set(value[1].keys())}）"
    )


# --- Task 3: D-109（次候補も同じ設定項目で動く）/ D-111（普通の文字キーも受け入れる）
# / FR-007のエッジ4件 ------------------------------------------------------
#
# ここも Task 1 の docstring に書いたとおり "Ka"（1モーラ）ではなく
# "Nihongo"→"日本語"（ミニ辞書に完全一致する2モーラ以上の既存語）を使う。


@pytest.mark.e2e
@pytest.mark.slow
def test_トリガーキーを変えると選び直し中の次候補も新しいキーで進む(mini_dict_db, sekka_session_factory):
    """D-109: 1つの設定項目（TriggerKey）が変換と次候補の両方を動かす。
    Ctrl-N/Ctrl-P（本家固定キー）はTriggerKeyを変えても効き続ける。
    """
    session = sekka_session_factory(dict_path=mini_dict_db)
    conn, addr, queue = session.conn, session.addr, session.queue

    set_config(
        conn,
        SEKKA_ADDON_URI,
        {"TriggerKey": ("a{sv}", {"0": ("s", "Control+space")})},
    )
    queue.clear()

    assert all(send_text(conn, addr, "Nihongo")), "Nihongoの全キーがhandled=Trueであるはず"

    # Ctrl-Space #1: 変換（確定表示状態へ）
    assert process_key(conn, addr, KEYSYM["space"], state=CONTROL) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    # Ctrl-Space #2: 選び直し開始（選択位置は常に0で入場する）
    assert process_key(conn, addr, KEYSYM["space"], state=CONTROL) is True
    sig = drain_until(conn, queue, "UpdateClientSideUI")
    candidates, cursor = candidates_from_client_side_ui(sig)
    assert cursor == 0
    assert len(candidates) >= 2, "選び直しの候補は2件以上のはず"
    queue.clear()

    # Ctrl-Space #3: 次のページ（同じ設定項目が選び直しの送りも動かす、D-109の核心）。
    # M013: 送りはページ単位で、ミニ辞書の Nihongo の候補は1ページに収まるので、
    # 同じページの先頭を選んだまま。トリガーでないキーなら確定と転送になるので、
    # 何も確定しないことが「トリガーとして扱われた」ことの観測になる。
    assert len(candidates) <= 7, f"1ページに収まる候補を前提にしている: {candidates}"
    assert process_key(conn, addr, KEYSYM["space"], state=CONTROL) is True
    step = drain_all(conn, queue, settle=0.1)
    new_candidates, new_cursor = candidates_from_client_side_ui(step["UpdateClientSideUI"][-1])
    assert new_candidates == candidates, "候補列自体は変わらないはず"
    assert new_cursor == 0, "Ctrl-Spaceで1ページだけなのに先頭以外を選んだ"
    assert "CommitString" not in step, "Ctrl-Spaceがトリガーとして扱われず確定した"
    queue.clear()

    # Ctrl-P（本家固定キー）はTriggerKeyの変更に関わらず前のページの先頭を選ぶ。
    assert process_key(conn, addr, KEYSYM["p"], state=CONTROL) is True
    step2 = drain_all(conn, queue, settle=0.1)
    _, back_cursor = candidates_from_client_side_ui(step2["UpdateClientSideUI"][-1])
    assert back_cursor == 0, "Ctrl-Pで前のページの先頭を選んでいない"
    assert "CommitString" not in step2


@pytest.mark.e2e
@pytest.mark.slow
def test_ローマ字バッファと衝突するキーをトリガーにしてもトリガーが優先される(
    mini_dict_db, sekka_session_factory
):
    """D-111: ローマ字バッファへ入る普通のキー（修飾キーなしの`space`）を
    TriggerKeyに割り当てても弾かれず、判定順はトリガーが先。設定も
    弾かれずに読み戻せることを確認する。
    """
    session = sekka_session_factory(dict_path=mini_dict_db)
    conn, addr, queue = session.conn, session.addr, session.queue

    set_config(
        conn,
        SEKKA_ADDON_URI,
        {"TriggerKey": ("a{sv}", {"0": ("s", "space")})},
    )
    queue.clear()

    assert all(send_text(conn, addr, "Nihongo")), "Nihongoの全キーがhandled=Trueであるはず"
    # 修飾キーなしのspace。トリガー判定が無ければ「その他のキー」に落ちて
    # ローマ字のまま確定・転送されるはずだが、判定順はトリガーが先。
    assert process_key(conn, addr, KEYSYM["space"]) is True
    step = drain_all(conn, queue, settle=0.1)
    assert step["UpdateFormattedPreedit"][-1].body[0] == [("日本語", 0)], (
        "spaceトリガーで変換が起きていない"
        f"（実測: {step['UpdateFormattedPreedit'][-1].body[0]}）"
    )
    assert "CommitString" not in step, "トリガーとして消費されたのでコミットは起きないはず"

    # 設定が弾かれていないこと（get_configでTriggerKeyがspaceとして読み戻せる）
    value, _desc = get_config(conn, SEKKA_ADDON_URI)
    assert value[1]["TriggerKey"] == ("a{sv}", {"0": ("s", "space")})


@pytest.mark.e2e
@pytest.mark.slow
def test_トリガーキーを空リストにするとどのキーでも変換が起きない(mini_dict_db, sekka_session_factory):
    """FR-007のboundary/emptyエッジ: TriggerKeyを空にすると
    `Key::checkKeyList`が空コンテナに対して常に偽を返すため、
    Ctrl-JもCtrl-Spaceもトリガーにならず変換が起きない。回復不能な状態には
    ならないことも示す: Control+jを書き戻すと変換が復活し、Ctrl-N（本家
    固定キー）は選び直し中も生きている。
    """
    session = sekka_session_factory(dict_path=mini_dict_db)
    conn, addr, queue = session.conn, session.addr, session.queue

    set_config(conn, SEKKA_ADDON_URI, {"TriggerKey": ("a{sv}", {})})
    queue.clear()

    assert all(send_text(conn, addr, "Nihongo")), "Nihongoの全キーがhandled=Trueであるはず"
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step1 = drain_all(conn, queue, settle=0.1)
    assert step1["UpdateFormattedPreedit"][-1].body[0] != [("日本語", 0)], (
        "空のTriggerKeyでもCtrl-Jで変換が起きてしまっている"
    )
    assert "CommitString" in step1 and step1["CommitString"][-1].body == ("Nihongo",), (
        "トリガーが無ければ「その他のキー」としてローマ字のまま確定するはず"
        f"（実測: {step1.get('CommitString')}）"
    )
    queue.clear()

    assert all(send_text(conn, addr, "Nihongo")), "Nihongoの全キーがhandled=Trueであるはず"
    assert process_key(conn, addr, KEYSYM["space"], state=CONTROL) is True
    step2 = drain_all(conn, queue, settle=0.1)
    assert step2["UpdateFormattedPreedit"][-1].body[0] != [("日本語", 0)], (
        "空のTriggerKeyでもCtrl-Spaceで変換が起きてしまっている"
    )
    queue.clear()

    # 回復: Control+jを書き戻すと変換が復活する。
    set_config(
        conn, SEKKA_ADDON_URI, {"TriggerKey": ("a{sv}", {"0": ("s", "Control+j")})}
    )
    queue.clear()

    assert all(send_text(conn, addr, "Nihongo")), "Nihongoの全キーがhandled=Trueであるはず"
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step3 = drain_all(conn, queue, settle=0.1)
    assert step3["UpdateFormattedPreedit"][-1].body[0] == [("日本語", 0)], (
        "Control+jを書き戻したのに変換が復活していない"
    )
    queue.clear()

    # 選び直しに入り、Ctrl-N（本家固定キー）が生きていることを確認する。
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()
    # M013: Ctrl-N は次のページの先頭を選ぶ。ミニ辞書の Nihongo は1ページなので先頭のまま、
    # 何も確定しない（ほかの Ctrl＋英字なら確定と転送になる）。
    assert process_key(conn, addr, KEYSYM["n"], state=CONTROL) is True
    step4 = drain_all(conn, queue, settle=0.1)
    _, cursor = candidates_from_client_side_ui(step4["UpdateClientSideUI"][-1])
    assert cursor == 0, "空リストの経験後もCtrl-Nは次のページの送りとして生きているはず"
    assert "CommitString" not in step4, "Ctrl-Nが送りとして扱われず確定した"


@pytest.mark.e2e
@pytest.mark.slow
def test_トリガーキーを2件割り当てるとどちらのキーでも変換が起き順序と重複に依らない(
    mini_dict_db, sekka_session_factory
):
    """FR-007のboundary/orderingエッジ: `Key::checkKeyList`は最初の一致で
    真を返すbool判定であり、どのキーが一致したかを返さないため、複数件
    割り当てたときの順序・重複は変換が起きるという結果に影響しない。
    """
    session = sekka_session_factory(dict_path=mini_dict_db)
    conn, addr, queue = session.conn, session.addr, session.queue

    def _assert_converts_with(trigger_values, key_name, mod):
        set_config(conn, SEKKA_ADDON_URI, {"TriggerKey": ("a{sv}", trigger_values)})
        queue.clear()
        assert all(send_text(conn, addr, "Nihongo")), "Nihongoの全キーがhandled=Trueであるはず"
        assert process_key(conn, addr, KEYSYM[key_name], state=mod) is True
        step = drain_all(conn, queue, settle=0.1)
        assert step["UpdateFormattedPreedit"][-1].body[0] == [("日本語", 0)], (
            f"{trigger_values}の{key_name}での変換確認に失敗"
            f"（実測: {step['UpdateFormattedPreedit'][-1].body[0]}）"
        )
        queue.clear()

    two_keys = {"0": ("s", "Control+j"), "1": ("s", "Control+space")}
    _assert_converts_with(two_keys, "j", CONTROL)
    _assert_converts_with(two_keys, "space", CONTROL)

    reordered = {"0": ("s", "Control+space"), "1": ("s", "Control+j")}
    _assert_converts_with(reordered, "j", CONTROL)
    _assert_converts_with(reordered, "space", CONTROL)

    duplicated = {"0": ("s", "Control+j"), "1": ("s", "Control+j")}
    _assert_converts_with(duplicated, "j", CONTROL)
