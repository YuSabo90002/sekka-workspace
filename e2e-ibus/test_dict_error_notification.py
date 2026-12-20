"""失敗の知らせ（M031、SC3・E8・E9・E10・N4）: 隔離した IBus の E2E。

エンジンは、マスター辞書が見つからない・開けない、ユーザー辞書を開けない（ほかのプロセスが
握っているときを含む）、設定に受け付けない値があるとき、次の2つで知らせる。
- セッションバス（テストの自前のバス）の `org.freedesktop.Notifications` への `Notify`。種類ごとに
  1つで、返事を待たない。偽の通知のサーバー（`fake_notifications.FakeNotificationDaemon`）で記録する。
- 候補の上の1行（補助の文字、aux）。次の押しで出し、プリエディットが空に戻るまで残し、その後は
  出さない。

期待は fcitx5 版の `e2e/test_dict_error_notification.py`（同じ失敗の再発の扱い）を IBus の形に
写したもの。打鍵は黙って素通しにならない（最初の英字の押しに TRUE で答え、プリエディットに出る）。

E10（ユーザー辞書がほかのプロセスに握られている）は、pytest のプロセスが隔離した `XDG_DATA_HOME`
の下のユーザー辞書の sled の `db` に `fcntl.flock(LOCK_EX)` を持った状態でエンジンを起こして作る。
ファイルは隔離の一時ディレクトリの下にだけある。
"""

from __future__ import annotations

import fcntl
import hashlib
import pathlib
import re
import time
from typing import Dict, List, Optional, Tuple

import pytest
from jeepney import DBusAddress, new_method_call

from conftest import write_config
from ibus_helpers import CONTROL_MASK, KEYVAL_RETURN, RELEASE_MASK, keycode_of

pytestmark = pytest.mark.e2e_ibus

MASTER_NOT_FOUND = "Sekka: マスター辞書が見つかりません"
MASTER_CANNOT_OPEN = "Sekka: マスター辞書を開けません"
USER_CANNOT_OPEN = "Sekka: ユーザー辞書を開けません"
CONFIG_INVALID = "Sekka: 設定に誤りがあります"

#: 通知が届くのを待つ上限（秒）。
_NOTIFY_WAIT = 5.0
#: 「通知がもう来ないこと」を見る長さ（秒）。
_QUIET = 0.5
#: E9 の1回の ProcessKeyEvent の返答の上限（秒）。
E9_LIMIT = 1.0

#: テストで打つ文字・プリエディット・辞書の語（知らせに入ってはならないもの、N4）。
_TYPED = ("Kanji", "kanji", "かんじ", "漢字")


def _aux_texts(session) -> List[str]:
    return [e[1] for e in session.ui_events if e[0] == "aux" and e[2]]


def _preedits(session):
    return [e for e in session.events if e[0] == "preedit"]


def _ctrl_j(session) -> bool:
    pressed, _released = session.tap(ord("j"), keycode_of(ord("j")), CONTROL_MASK)
    return pressed


def _enter(session) -> bool:
    pressed, _released = session.tap(KEYVAL_RETURN, keycode_of(KEYVAL_RETURN))
    return pressed


def _engine_objects(session) -> List[str]:
    """エンジンのプロセスが今持っているエンジンのオブジェクトの番号（Introspect の子の名前）。"""
    reply = session._conn.send_and_get_reply(
        new_method_call(
            DBusAddress(
                "/org/freedesktop/IBus/Engine",
                bus_name="org.freedesktop.IBus.Sekka",
                interface="org.freedesktop.DBus.Introspectable",
            ),
            "Introspect",
        ),
        timeout=5.0,
    )
    return re.findall(r'<node name="([^"]+)"', reply.body[0])


def _wait_notifications(iso, n: int) -> list:
    assert iso.notifications.wait_for_count(n, _NOTIFY_WAIT), (
        f"通知が {n} 件届かない: {iso.notifications.notifications}"
    )
    # それ以上は来ないこと。
    time.sleep(_QUIET)
    got = iso.notifications.notifications
    assert len(got) == n, f"通知が {n} 件でない: {got}"
    return got


def _assert_notice_shape(notification, summary: str) -> None:
    assert notification.app_name == "Sekka"
    assert notification.replaces_id == 0
    assert notification.app_icon == ""
    assert notification.summary == summary
    assert notification.body, "本文が空"
    assert notification.actions == []
    assert notification.hints.get("urgency") == 1, notification.hints
    assert notification.expire_timeout == -1


def _assert_no_typed_text(texts) -> None:
    """N4: 知らせ（通知の summary・body と aux の知らせ）に、打った文字・プリエディット・辞書の語が無い。"""
    for text in texts:
        for typed in _TYPED:
            assert typed not in text, f"知らせに入力の中身 {typed!r} が入っている: {text!r}"


def _assert_log_has_no_typed_text(session) -> None:
    """N1: エンジンを含む ibus-daemon のログに、打った文字・確定の語が無い。"""
    log = session.daemon_log.read_text(errors="replace")
    for typed in _TYPED:
        assert typed not in log, f"ログに入力の中身 {typed!r} が出ている"


# --- マスター辞書（SC3） -------------------------------------------------------


@pytest.mark.parametrize("broken", [False, True], ids=["無い", "壊れている"])
def test_マスター辞書が無い壊れているとき通知が1つ届き最初の押しで候補の上の1行に知らせが出る(
    ibus_env_factory, tmp_path, broken
):
    master: Optional[pathlib.Path] = None
    summary = MASTER_NOT_FOUND
    if broken:
        master = tmp_path / "master-dict.db"
        master.write_bytes(b"this is not a Sekka dictionary\n" * 16)
        summary = MASTER_CANNOT_OPEN
    iso = ibus_env_factory(master, notifications="reply")
    session = iso.session

    (notification,) = _wait_notifications(iso, 1)
    _assert_notice_shape(notification, summary)

    # 最初の英字の押し: 黙って素通しにならず、プリエディットに出て、aux に同じ知らせ。
    assert session.type_text("a") == [True], f"最初の押しが素通しになった: {session.events}"
    assert ("preedit", "a", 1, True) in session.events, f"プリエディットに出ない: {session.events}"
    assert session.aux_state() == summary, f"aux に知らせが出ない: {session.ui_events}"

    _assert_no_typed_text([notification.summary, notification.body, *_aux_texts(session)])
    _wait_notifications(iso, 1)


# --- E8: 同じ知らせは状態が変わるまで1回 ---------------------------------------------


def test_M031_E8_辞書の知らせは打鍵確定フォーカスエンジンの作り直しを挟んでも繰り返さない(ibus_env_factory):
    iso = ibus_env_factory(None, notifications="reply")
    session = iso.session
    _wait_notifications(iso, 1)

    # 出た知らせは、プリエディットがある間は残る。
    session.type_text("ka")
    assert session.aux_state() == MASTER_NOT_FOUND
    session.type_text("nji")
    assert session.aux_state() == MASTER_NOT_FOUND, f"打ち続けると知らせが消えた: {session.ui_events}"

    # 確定でプリエディットが空に戻ると消え、その後の打鍵では再び出ない。
    assert _enter(session) is False
    assert ("commit", "kanji") in session.events, f"確定しない: {session.events}"
    assert session.aux_state() is None, f"確定の後も知らせが残る: {session.ui_events}"
    session.clear_events()
    session.type_text("aiu")
    assert MASTER_NOT_FOUND not in _aux_texts(session), f"空に戻った後に知らせがまた出た: {session.ui_events}"

    # reset・フォーカスの出入りを繰り返しても出ない。
    session.reset()
    for _ in range(2):
        session.focus_out()
        session.focus_in()
    session.clear_events()
    session.type_text("aiu")
    assert MASTER_NOT_FOUND not in _aux_texts(session), f"フォーカスの出入りの後に知らせがまた出た: {session.ui_events}"

    # 大域のエンジンの選び直しで、エンジンのオブジェクトを作り直しても出ない。
    session.reset()
    before = _engine_objects(session)
    session.reselect_engine()
    after = _engine_objects(session)
    assert after and after != before, f"エンジンのオブジェクトが作り直されていない: 前 {before}、後 {after}"
    assert session.type_text("aiu") == [True] * 3, f"作り直した後の押しが素通しになった: {session.events}"
    assert MASTER_NOT_FOUND not in _aux_texts(session), f"作り直した後に知らせがまた出た: {session.ui_events}"

    # 通知はずっと1つのまま。
    (notification,) = _wait_notifications(iso, 1)
    _assert_notice_shape(notification, MASTER_NOT_FOUND)


def test_M031_E8_設定の誤りは直るまで1回で直した後に再び誤るともう1回知らせる(ibus_env_factory, master_dict_db):
    iso = ibus_env_factory(master_dict_db, notifications="reply")
    session = iso.session
    assert iso.notifications.notifications == []

    def refocus():
        session.reset()
        session.focus_out()
        session.focus_in()
        session.clear_events()

    # 誤る → 次のフォーカスで1回。
    write_config(iso.env, {"SelectionKeys": "!!"})
    refocus()
    (notification,) = _wait_notifications(iso, 1)
    _assert_notice_shape(notification, CONFIG_INVALID)
    assert "SelectionKeys" in notification.body
    assert "!!" not in notification.body, "本文に設定の値が入っている"
    session.type_text("aiu")
    assert session.aux_state() == CONFIG_INVALID, f"aux に設定の知らせが出ない: {session.ui_events}"

    # 同じ誤りのままのフォーカス・無関係な項目の変更では、通知も aux の知らせも繰り返さない。
    refocus()
    write_config(iso.env, {"SelectionKeys": "!!", "SandS": False})
    refocus()
    session.type_text("aiu")
    assert CONFIG_INVALID not in _aux_texts(session), f"同じ誤りの知らせがまた出た: {session.ui_events}"
    _wait_notifications(iso, 1)

    # 直す → 知らせなし。
    write_config(iso.env, {"SelectionKeys": "asdfjkl"})
    refocus()
    session.type_text("aiu")
    assert CONFIG_INVALID not in _aux_texts(session)
    _wait_notifications(iso, 1)

    # 再び誤る → もう1回（通知と aux の知らせ）。
    write_config(iso.env, {"SelectionKeys": "!!"})
    refocus()
    notifications = _wait_notifications(iso, 2)
    _assert_notice_shape(notifications[1], CONFIG_INVALID)
    session.type_text("aiu")
    assert session.aux_state() == CONFIG_INVALID, f"再発の知らせが aux に出ない: {session.ui_events}"

    _assert_no_typed_text([n.summary for n in notifications] + [n.body for n in notifications] + _aux_texts(session))


# --- E9: 通知のサーバーが無い・応えない ---------------------------------------------


@pytest.mark.parametrize("notifications", ["silent", None], ids=["黙る", "持ち主なし"])
def test_M031_E9_通知のサーバーが応えない無いときも打鍵は待たず候補の上の1行に知らせが出る(
    ibus_env_factory, notifications
):
    iso = ibus_env_factory(None, notifications=notifications)
    session = iso.session
    if notifications == "silent":
        # 黙るサーバーにも Notify は届く（エンジンは返事を待たない）。
        assert iso.notifications.wait_for_count(1, _NOTIFY_WAIT), "黙るサーバーに Notify が届かない"

    elapsed: List[Tuple[str, float]] = []
    for ch in "kanji":
        for state in (0, RELEASE_MASK):
            started = time.monotonic()
            session.process_key(ord(ch), keycode_of(ord(ch)), state)
            elapsed.append((ch if state == 0 else ch + "↑", time.monotonic() - started))
    worst = max(seconds for _key, seconds in elapsed)
    shown = ", ".join(f"{key}={seconds * 1000:.1f}ms" for key, seconds in elapsed)
    print(f"[E9] notifications={notifications} {shown}")
    assert worst < E9_LIMIT, f"ProcessKeyEvent の返答が遅い（通知の待ちで止まっている疑い）: {shown}"
    replies = [e for e in session.events if e[0] == "reply"]
    assert replies[0] == ("reply", True), f"最初の押しが素通しになった: {session.events}"
    assert _preedits(session)[-1] == ("preedit", "kanji", 5, True), f"プリエディットに出ない: {session.events}"
    assert session.aux_state() == MASTER_NOT_FOUND, f"aux に知らせが出ない: {session.ui_events}"


# --- E10: ユーザー辞書がほかのプロセスに握られている ------------------------------------


def _user_dict_dir(env: Dict[str, str]) -> pathlib.Path:
    return pathlib.Path(env["XDG_DATA_HOME"]) / "fcitx5" / "sekka" / "user-dict.db"


def _snapshot(directory: pathlib.Path) -> Dict[str, Tuple[int, int, str]]:
    """ディレクトリの下のファイルごとの（大きさ、mtime_ns、SHA256）。"""
    result = {}
    for path in sorted(directory.rglob("*")):
        if path.is_file():
            stat = path.stat()
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            result[str(path.relative_to(directory))] = (stat.st_size, stat.st_mtime_ns, digest)
    return result


def test_M031_E10_ユーザー辞書をほかのプロセスが握っていると知らせてマスター辞書で変換を続ける(
    ibus_env_factory, master_dict_db
):
    held = []

    def hold_user_dict(env: Dict[str, str]) -> None:
        # fcitx5 版が開いているときと同じく、sled の `db` の排他の flock を別のプロセス（pytest）が持つ。
        directory = _user_dict_dir(env)
        directory.mkdir(parents=True)
        db = open(directory / "db", "a+b")  # noqa: SIM115 - テストの終わりまで持つ
        fcntl.flock(db, fcntl.LOCK_EX | fcntl.LOCK_NB)
        held.append(db)

    try:
        iso = ibus_env_factory(master_dict_db, notifications="reply", prepare=hold_user_dict)
        session = iso.session
        directory = _user_dict_dir(iso.env)

        (notification,) = _wait_notifications(iso, 1)
        _assert_notice_shape(notification, USER_CANNOT_OPEN)
        before = _snapshot(directory)

        # マスター辞書での変換は続く。最初の押しで aux に知らせ。
        assert all(session.type_text("Kanji")), f"打鍵が素通しになった: {session.events}"
        assert session.aux_state() == USER_CANNOT_OPEN, f"aux に知らせが出ない: {session.ui_events}"
        assert _ctrl_j(session) is True
        assert _preedits(session)[-1] == ("preedit", "漢字", 2, True), f"マスター辞書で変換しない: {session.events}"
        _enter(session)
        assert ("commit", "漢字") in session.events, f"確定しない: {session.events}"
        notice_lines = _aux_texts(session)

        # もう一度変換して確定しても（学習の機会）、握られたユーザー辞書のファイルは書き換えられない。
        session.clear_events()
        session.type_text("Kanji")
        _ctrl_j(session)
        _enter(session)
        assert ("commit", "漢字") in session.events
        session.wait_for(0.5)
        assert _snapshot(directory) == before, "握られたユーザー辞書のファイルが書き換えられた"
        assert (directory / "db").stat().st_size == 0, "握られた db に書き込まれた"

        _wait_notifications(iso, 1)
        _assert_no_typed_text([notification.summary, notification.body, *notice_lines])
        _assert_log_has_no_typed_text(session)
    finally:
        for db in held:
            db.close()
