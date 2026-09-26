"""FR-004（fcitx5設定フレームワークを通じて辞書ファイルパスの設定を提供する）の
E2E。D-106の核心（辞書パスの差し替えが、ファイル書き込みや`reloadConfig()`の
発火だけでなく、実際に新しい辞書だけが持つ語として候補列に現れるまで）を通す。

すべてのテストに`@pytest.mark.e2e`と`@pytest.mark.slow`を付け、
`sekka_session_factory`は1テスト1回だけ呼ぶ（D-Bus接続・fcitx5起動コストの
共有はしない。03-01のパターンに合わせる）。D-Busは`e2e/dbus_helpers.py`の
ヘルパーだけで叩き、新しい待受ループは自作しない。
"""

from __future__ import annotations

import pytest

from dbus_helpers import (
    CONTROL,
    KEYSYM,
    SEKKA_ADDON_URI,
    assert_no_signal,
    candidates_from_client_side_ui,
    config_option_types,
    drain_all,
    drain_until,
    get_config,
    process_key,
    send_text,
    set_config,
)


def _enter_selecting_mode(conn, addr, queue, romaji: str):
    """ローマ字入力 → トリガー（確定表示状態）→ 再トリガーで選び直しモードへ
    入る（e2e/test_key_operations.pyの`_enter_selecting_mode`と同型）。
    候補列と選択位置を返し、キューはクリア済みにする。
    """
    assert all(send_text(conn, addr, romaji)), f"{romaji}の全キーがhandled=Trueであるはず"
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    sig = drain_until(conn, queue, "UpdateClientSideUI")
    candidates, cursor = candidates_from_client_side_ui(sig)
    queue.clear()
    return candidates, cursor


@pytest.mark.e2e
@pytest.mark.slow
def test_GetConfigが現在の辞書パスを返しSetConfigで読み戻せる(
    mini_dict_db, tmp_path, sekka_session_factory
):
    session = sekka_session_factory(dict_path=mini_dict_db)
    conn = session.conn

    value, desc = get_config(conn, SEKKA_ADDON_URI)
    # Pitfall 1: 値は型ごとの箱ではなく("s", 文字列)で届く。
    assert value[1]["DictionaryPath"] == ("s", str(mini_dict_db)), (
        f"DictionaryPathの実測値が想定と異なる（実測: {value[1]['DictionaryPath']}）"
    )

    types = config_option_types(desc)
    assert types["DictionaryPath"] == "String"
    assert types["UserDictionaryPath"] == "String"

    new_user_dict_path = tmp_path / "new-user-dict.db"
    set_config(
        conn,
        SEKKA_ADDON_URI,
        {"UserDictionaryPath": ("s", str(new_user_dict_path))},
    )

    value2, _desc2 = get_config(conn, SEKKA_ADDON_URI)
    assert value2[1]["UserDictionaryPath"] == ("s", str(new_user_dict_path)), (
        f"UserDictionaryPathを読み戻せていない（実測: {value2[1]['UserDictionaryPath']}）"
    )


@pytest.mark.e2e
@pytest.mark.slow
def test_辞書パスを差し替えると新しい辞書だけが持つ語が候補列に現れる(
    mini_dict_db, learning_dict_db, sekka_session_factory
):
    """D-106の核心。合否は「ファイルが書かれた」「reloadConfig()が走った」では
    止めず、実際に候補列へ現れるところまで見る。`かんじ`はmini-dict.skkには
    無く（`かんj`のみ）、learning-dict.skkには`漢字/幹事`として入っている。
    """
    session = sekka_session_factory(dict_path=mini_dict_db)
    conn, addr, queue = session.conn, session.addr, session.queue

    candidates_before, _cursor = _enter_selecting_mode(conn, addr, queue, "Kanji")
    assert "漢字" not in candidates_before, (
        f"差し替え前のミニ辞書に漢字が無いはずなのに候補に現れている（実測: {candidates_before}）"
    )

    # 状態を空にする（Ctrl-Gのキャンセル。既存e2e/test_key_operations.pyと同じ手段）。
    assert process_key(conn, addr, KEYSYM["g"], state=CONTROL) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    set_config(
        conn,
        SEKKA_ADDON_URI,
        {"DictionaryPath": ("s", str(learning_dict_db))},
    )
    queue.clear()

    candidates_after, _cursor2 = _enter_selecting_mode(conn, addr, queue, "Kanji")
    assert "漢字" in candidates_after, (
        f"差し替え後の学習用辞書に漢字があるはずなのに候補に現れていない（実測: {candidates_after}）"
    )

    value, _desc = get_config(conn, SEKKA_ADDON_URI)
    assert value[1]["DictionaryPath"] == ("s", str(learning_dict_db)), (
        f"読み戻したDictionaryPathが新しいパスと一致しない（実測: {value[1]['DictionaryPath']}）"
    )

    assert session.proc.poll() is None, (
        "fcitx5プロセスが再起動せず生きているべき（辞書差し替えは再起動を要しない）"
    )


@pytest.mark.e2e
@pytest.mark.slow
def test_辞書パスの差し替え直前に変換していた語は失われずコミットされる(
    mini_dict_db, learning_dict_db, sekka_session_factory
):
    """FR-004のconcurrencyエッジ。D-15の規律（同一アプリ内の明示的な状態変更
    なのでコミットしてから消す）が設定保存経路でも効いていることの証明。
    """
    session = sekka_session_factory(dict_path=mini_dict_db)
    conn, addr, queue = session.conn, session.addr, session.queue

    assert all(send_text(conn, addr, "Nihongo")), "Nihongoの全キーがhandled=Trueであるはず"
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    # 確定表示状態（まだCommitStringは出ていない、D-47の遅延コミット）。
    assert_no_signal(conn, queue, "CommitString")

    set_config(
        conn,
        SEKKA_ADDON_URI,
        {"DictionaryPath": ("s", str(learning_dict_db))},
    )

    sig = drain_until(conn, queue, "CommitString")
    assert sig.body == ("日本語",), (
        f"辞書差し替え直前の未コミット語がコミットされずに失われた（実測: {sig.body}）"
    )


@pytest.mark.e2e
@pytest.mark.slow
def test_書き込み可能な辞書パスを設定してもロードは拒否され入力は止まらない(
    mini_dict_db, sekka_dict_tool, tmp_path, sekka_session_factory
):
    """既存の振る舞いの回帰テスト（D-105: 振る舞いを一切変えない）。設定UI
    から任意パスを指定できるという事実の上でも、書き込み可能パスの拒否
    （02.1-REVIEW CR-01のmmap中書き換えSIGBUS対策）は無変更で効き続ける。
    """
    session = sekka_session_factory(dict_path=mini_dict_db)
    conn, addr, queue = session.conn, session.addr, session.queue

    src = tmp_path / "writable.skk"
    src.write_text("てすと /テスト/\n", encoding="utf-8")
    writable_db = tmp_path / "writable.db"
    import subprocess

    subprocess.run(
        [str(sekka_dict_tool), "convert", str(src), "--output", str(writable_db)],
        check=True,
    )
    # sekka-dict-toolの既定出力(0444)を、実行ユーザーから書き込み可能な0644へ変える
    # （CR-01ガードを実際に発火させるため）。
    writable_db.chmod(0o644)

    set_config(conn, SEKKA_ADDON_URI, {"DictionaryPath": ("s", str(writable_db))})
    queue.clear()

    # 辞書ロードが拒否されているので「にほんご」に対応する漢字候補は出ず、
    # ひらがなへフォールバックする（e2e/test_dict_error_e2e.pyと同じ粒度）。
    assert all(send_text(conn, addr, "Nihongo")), "Nihongoの全キーがhandled=Trueであるはず"
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step = drain_all(conn, queue, settle=0.1)
    assert step["UpdateFormattedPreedit"][-1].body[0] == [("にほんご", 0)], (
        "書き込み可能パスの辞書がロードされてしまっている"
        f"（実測: {step['UpdateFormattedPreedit'][-1].body[0]}）"
    )
    assert "CommitString" not in step, "Ctrl-J直後にCommitStringが出てはいけない（D-47）"
    queue.clear()

    assert process_key(conn, addr, KEYSYM["d"]) is True
    step2 = drain_all(conn, queue, settle=0.1)
    assert step2["CommitString"][-1].body == ("にほんご",), (
        f"CommitStringの中身がひらがなになっていない（実測: {step2.get('CommitString')}）"
    )
    assert session.proc.poll() is None, "fcitx5プロセスがテスト終了時点で生きているべき"
