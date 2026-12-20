"""IBus 版の設定ファイル（M031）の隔離した IBus の E2E。

いまは骨組みだけ:
- FocusIn の読み直し（E7 の土台、wave 1 の blocker (4)）: 設定ファイルを書いた直後は変換キーが
  変わらず、`focus_out`・`focus_in` の後から書いた変換キー（Ctrl+Space）が効き、Ctrl-J では
  変換しないこと。
- エンジンの再起動（`IsolatedIBus.restart_engine()`）: エンジンのプロセスが変わり、変換できること。
- 偽の通知のサーバー（wave 1 の blocker (3) のハーネスの側）: 応える・黙る・持ち主なしのどれで
  起こしても Sekka が選ばれ、打鍵がすぐ処理されること。

設定ファイルは隔離した `$XDG_CONFIG_HOME/ibus-sekka/config.json` にだけ書く。
"""

from __future__ import annotations

import time

import pytest

from conftest import write_config
from ibus_helpers import _CALL_TIMEOUT, CONTROL_MASK, KEYVAL_SPACE, keycode_of

pytestmark = pytest.mark.e2e_ibus

KANJI_PREEDIT = ("preedit", "漢字", 2, True)


def _preedits(session):
    return [e for e in session.events if e[0] == "preedit"]


def _ctrl_j(session) -> bool:
    pressed, _released = session.tap(ord("j"), keycode_of(ord("j")), CONTROL_MASK)
    return pressed


def _ctrl_space(session) -> bool:
    pressed, _released = session.tap(KEYVAL_SPACE, keycode_of(KEYVAL_SPACE), CONTROL_MASK)
    return pressed


def _clear_input(session) -> None:
    """プリエディットを捨てて、次の確かめを空の状態から始める。"""
    session.reset()
    session.clear_events()


def test_設定を書いた後は次のフォーカスから変換キーが変わる(ibus_env_factory, master_dict_db):
    iso = ibus_env_factory(master_dict_db)
    session = iso.session

    write_config(iso.env, {"TriggerKey": ["Control+space"]})

    # 書いた直後、フォーカスを動かす前は Ctrl-J のまま。
    session.type_text("Kanji")
    assert _ctrl_j(session) is True
    assert _preedits(session)[-1] == KANJI_PREEDIT, f"書いた直後に Ctrl-J が効かない: {session.events}"
    _clear_input(session)

    # フォーカスを外して戻すと、Ctrl+Space で変換し、Ctrl-J では変換しない。
    session.focus_out()
    session.focus_in()
    session.clear_events()

    session.type_text("Kanji")
    _ctrl_j(session)
    assert KANJI_PREEDIT not in _preedits(session), f"読み直しの後も Ctrl-J で変換した: {session.events}"
    assert ("commit", "漢字") not in session.events
    _clear_input(session)

    session.type_text("Kanji")
    assert _ctrl_space(session) is True
    assert _preedits(session)[-1] == KANJI_PREEDIT, f"読み直しの後に Ctrl+Space で変換しない: {session.events}"


def test_エンジンを再起動するとプロセスが変わり変換できる(ibus_env_factory, master_dict_db):
    iso = ibus_env_factory(master_dict_db)
    before = iso.engine_pids()
    assert len(before) == 1

    iso.restart_engine()

    after = iso.engine_pids()
    assert len(after) == 1 and after != before, f"エンジンの pid が変わらない: 前 {before}、後 {after}"
    session = iso.session
    assert session.events == [] and session.ui_events == []
    assert session.global_engine_name() == "sekka"
    session.type_text("Kanji")
    assert _ctrl_j(session) is True
    assert _preedits(session)[-1] == KANJI_PREEDIT, f"再起動の後に変換できない: {session.events}"


@pytest.mark.parametrize("notifications", ["reply", "silent", None])
def test_通知のサーバーの形によらずSekkaが選ばれ打鍵がすぐ処理される(ibus_env_factory, master_dict_db, notifications):
    iso = ibus_env_factory(master_dict_db, notifications=notifications)
    if notifications is None:
        assert iso.notifications is None
    else:
        assert iso.notifications is not None and iso.notifications.reply is (notifications == "reply")
    session = iso.session
    assert session.global_engine_name() == "sekka"

    started = time.monotonic()
    assert all(session.type_text("Kanji"))
    assert _ctrl_j(session) is True
    elapsed = time.monotonic() - started

    assert _preedits(session)[-1] == KANJI_PREEDIT, f"変換できない: {session.events}"
    # 12 回の呼び出し（5文字と Ctrl-J の押しと離し）が、呼び出し1回の待ちの上限より十分短く終わる。
    assert elapsed < _CALL_TIMEOUT / 4, f"打鍵の処理が遅い（通知の待ちで止まっている疑い）: {elapsed:.2f} 秒"
