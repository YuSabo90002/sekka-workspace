"""辞書ロード失敗時に notifications アドオン経由で通知が飛ぶことを実機で
確認するE2E（D-105、FR-009の提示側）。

`e2e/test_dict_error_e2e.py` が固めた「辞書障害でも入力操作がブロックされない」
（FR-009の検知側）はそのまま前提にし、本ファイルはその上に「ユーザーへ
伝わる」（提示側）を重ねる。隔離バスには `org.freedesktop.Notifications`
を名乗るものが元々居ないため（隔離環境には `<servicedir>` が無くサービス
自動起動も起きない）、このファイル内に偽の通知デーモン（`FakeNotificationDaemon`）
を実装し、`Notify` 呼び出しの引数を記録することで合否にする
（`.planning/phases/05-fcitx5/05-RESEARCH.md` Code Examples、実測・動作確認済み）。

**Pitfall 5への対策:** 素朴な単発 `conn.receive()` は `Notify` より先に
`NameAcquired` 等の別メッセージを拾いうる。`FakeNotificationDaemon` は
`receive()` を締切付きループで回し、`MessageType.method_call` と
`HeaderFields.member` で自分が応答すべきメソッドだけを見分ける。到着待ちは
固定スリープによるポーリングではなく `threading.Event` で行う。
"""

from __future__ import annotations

import subprocess
import threading
import time
from pathlib import Path
from typing import List, Tuple

import pytest
from jeepney import HeaderFields, MessageType, new_method_return
from jeepney.bus_messages import message_bus
from jeepney.io.blocking import Proxy, open_dbus_connection

from dbus_helpers import (
    CONTROL,
    KEYSYM,
    SEKKA_ADDON_URI,
    candidates_from_client_side_ui,
    drain_all,
    get_config,
    process_key,
    send_text,
    set_config,
)

_REPO_ROOT = Path(__file__).resolve().parent.parent
_MINI_DICT_SKK = _REPO_ROOT / "libsekka" / "tests" / "fixtures" / "mini-dict.skk"

_ROMAJI = "Nihongo"
_HIRAGANA = "にほんご"
_KANJI = "日本語"

# D-118①と同じ形でnotificationsを積む（05-04が足したenable_addons引数）。
_ENABLE_ADDONS = ("sekka", "keyboard", "dbus", "dbusfrontend", "notifications")


class FakeNotificationDaemon:
    """隔離バスで `org.freedesktop.Notifications` を名乗り、`Notify` 呼び出し
    の引数を記録する偽の通知デーモン。

    実際にfcitx5のnotificationsアドオン（`libnotifications.so`）が呼ぶのは
    `GetCapabilities` / `Notify` / `CloseNotification` の3つだけ
    （このセッションで文字列テーブルから確認済み）。念のため
    `Introspect` にも最小限応答する。それ以外のmethod_callには応答しない。
    """

    _INTROSPECT_XML = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        "<node>"
        '<interface name="org.freedesktop.Notifications">'
        '<method name="GetCapabilities"><arg type="as" direction="out"/></method>'
        '<method name="Notify"><arg type="u" direction="out"/></method>'
        '<method name="CloseNotification"/>'
        "</interface>"
        "</node>"
    )

    def __init__(self, bus_address: str) -> None:
        self._conn = open_dbus_connection(bus=bus_address)
        result = Proxy(message_bus, self._conn, timeout=3).RequestName(
            "org.freedesktop.Notifications"
        )
        assert result == (1,), (
            f"org.freedesktop.Notifications の名前を奪取できなかった（隔離バスに"
            f"他の所有者が居る可能性がある）: {result}"
        )

        self._next_notification_id = 1
        self._notifications: List[Tuple] = []
        self._notify_event = threading.Event()
        # 05-REVIEW WR-02回帰用: 「N件目のNotifyが届くまで待つ」を
        # 固定スリープのポーリングなしで表現するための`Condition`
        # （`_notify_event`は「最初の1件」専用のまま変えない）。
        self._notify_cv = threading.Condition()
        self._stop_event = threading.Event()
        self._thread = threading.Thread(target=self._serve, daemon=True)
        self._thread.start()

    def _serve(self) -> None:
        """`receive()` を締切付きループで回し、method_call を member で
        分岐して応答する（Pitfall 5への対策）。素朴な単発 `receive()` は
        使わない。
        """
        while not self._stop_event.is_set():
            try:
                msg = self._conn.receive(timeout=0.2)
            except TimeoutError:
                continue

            if msg.header.message_type != MessageType.method_call:
                # シグナル（NameAcquired等）は無視して次へ。
                continue

            member = msg.header.fields.get(HeaderFields.member)
            if member == "GetCapabilities":
                self._conn.send_message(new_method_return(msg, "as", (["body"],)))
            elif member == "Notify":
                with self._notify_cv:
                    self._notifications.append(msg.body)
                    self._notify_cv.notify_all()
                notification_id = self._next_notification_id
                self._next_notification_id += 1
                self._conn.send_message(
                    new_method_return(msg, "u", (notification_id,))
                )
                self._notify_event.set()
            elif member == "CloseNotification":
                self._conn.send_message(new_method_return(msg, "", ()))
            elif member == "Introspect":
                self._conn.send_message(
                    new_method_return(msg, "s", (self._INTROSPECT_XML,))
                )
            # それ以外のmethod_callには応答しなくてよい
            # （fcitx5のnotificationsアドオンが呼ばないメソッド）。

    def wait_for_notify(self, timeout: float = 10.0) -> None:
        """記録リストに `Notify` が1件以上入るまで待つ（`threading.Event`。
        固定スリープによるポーリングにはしない）。
        """
        if not self._notify_event.wait(timeout=timeout):
            raise TimeoutError(f"{timeout}秒以内にNotifyが届かなかった")

    def wait_for_notify_count(self, count: int, timeout: float = 10.0) -> None:
        """記録リストの件数が`count`以上になるまで`Condition`で待つ
        （05-REVIEW WR-02回帰用。固定スリープによるポーリングにはしない）。
        """
        with self._notify_cv:
            ok = self._notify_cv.wait_for(
                lambda: len(self._notifications) >= count, timeout=timeout
            )
        if not ok:
            raise TimeoutError(
                f"{timeout}秒以内にNotifyが{count}件届かなかった"
                f"（実測: {len(self._notifications)}件）"
            )

    @property
    def notifications(self) -> List[Tuple]:
        """記録した `Notify` 呼び出しの `msg.body` タプルのリスト（コピー）。

        各要素は8要素のタプル
        `(app_name, replaces_id, app_icon, summary, body, actions, hints,
        expire_timeout)`。
        """
        return list(self._notifications)

    def stop(self) -> None:
        self._stop_event.set()
        self._thread.join(timeout=5.0)
        try:
            Proxy(message_bus, self._conn, timeout=3).ReleaseName(
                "org.freedesktop.Notifications"
            )
        except Exception:
            pass
        self._conn.close()


@pytest.fixture()
def fake_notification_daemon(isolated_env):
    """`org.freedesktop.Notifications` を隔離バスで名乗る偽デーモンを起動する。

    **fcitx5を起動する前に名前を奪取しておく必要がある**
    （`SekkaEngine` のコンストラクタは初回アクティベート時に走り、そこで
    通知が出るため、遅くとも `FocusIn` より前に居る必要がある）。このフィクスチャを
    テスト関数の引数リストで `sekka_session_factory` の呼び出しより前に置けば、
    フィクスチャの解決順序により先に立ち上がる。
    """
    daemon = FakeNotificationDaemon(isolated_env["DBUS_SESSION_BUS_ADDRESS"])
    try:
        yield daemon
    finally:
        daemon.stop()


@pytest.mark.e2e
@pytest.mark.slow
def test_マスター辞書が見つからないとき通知が飛ぶ(
    fake_notification_daemon, sekka_session_factory, tmp_path: Path
):
    """存在しないマスター辞書パスで初回アクティベートすると `Notify` が飛び、
    かつそのあとの変換・確定がブロックされないことを確認する
    （`e2e/test_dict_error_e2e.py` の確認関数と同じ粒度）。
    """
    missing_path = tmp_path / "does-not-exist.db"
    assert not missing_path.exists()

    session = sekka_session_factory(
        dict_path=missing_path, enable_addons=_ENABLE_ADDONS
    )

    fake_notification_daemon.wait_for_notify(timeout=10)
    notifications = fake_notification_daemon.notifications
    assert notifications, "Notifyが1件も記録されていない"

    app_name, _replaces_id, app_icon, _summary, body = notifications[0][:5]
    assert app_name == "sekka", f"app_nameがsekkaでない（実測: {app_name}）"
    assert app_icon == "dialog-error", (
        f"app_iconがdialog-errorでない（実測: {app_icon}）"
    )
    assert str(missing_path) in body, f"通知本文に辞書パスが含まれない: {body}"
    assert "not found" in body, f"通知本文に失敗種別が含まれない: {body}"

    conn, addr, queue = session.conn, session.addr, session.queue
    assert all(send_text(conn, addr, _ROMAJI)), (
        f"{_ROMAJI} の全キーが handled=True であるべき（辞書障害でも入力はブロックされない）"
    )
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True

    step = drain_all(conn, queue, settle=0.1)
    assert step["UpdateFormattedPreedit"][-1].body[0] == [(_HIRAGANA, 0)], (
        "Ctrl-J直後のプリエディットがひらがなになっていない"
    )
    assert "CommitString" not in step, "Ctrl-J直後にCommitStringが出てはいけない（D-47）"
    queue.clear()

    assert process_key(conn, addr, KEYSYM["d"]) is True
    step2 = drain_all(conn, queue, settle=0.1)
    assert step2["CommitString"][-1].body == (_HIRAGANA,), (
        "CommitStringの中身がひらがなになっていない"
    )
    assert session.proc.poll() is None, "fcitx5プロセスがテスト終了時点で生きているべき"


@pytest.mark.e2e
@pytest.mark.slow
def test_書き込み可能なマスター辞書パスを拒否したとき通知が飛ぶ(
    fake_notification_daemon, sekka_session_factory, sekka_dict_tool: Path, tmp_path: Path
):
    """書き込み可能なマスター辞書パスを設定すると `Notify` が飛び、かつ
    その辞書は従来どおりロードされないこと（D-105の「振る舞いを一切変えない」
    の回帰）を確認する。
    """
    dict_path = tmp_path / "writable-dict.db"
    subprocess.run(
        [
            str(sekka_dict_tool),
            "convert",
            str(_MINI_DICT_SKK),
            "--output",
            str(dict_path),
        ],
        check=True,
    )
    dict_path.chmod(0o644)  # 実行ユーザーから書き込み可能にする

    session = sekka_session_factory(dict_path=dict_path, enable_addons=_ENABLE_ADDONS)

    fake_notification_daemon.wait_for_notify(timeout=10)
    notifications = fake_notification_daemon.notifications
    assert notifications, "Notifyが1件も記録されていない"

    body = notifications[0][4]
    assert "writable" in body, f"通知本文に拒否理由が含まれない: {body}"
    assert str(dict_path) in body, f"通知本文に辞書パスが含まれない: {body}"

    # 辞書がロードされていないことを確認する（D-105の核心: 見せ方だけが
    # 変わり、拒否の振る舞いは一切変わらない）。
    conn, addr, queue = session.conn, session.addr, session.queue
    assert all(send_text(conn, addr, _ROMAJI))
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step1 = drain_all(conn, queue, settle=0.1)
    assert step1["UpdateFormattedPreedit"][-1].body[0] == [(_HIRAGANA, 0)], (
        "書き込み可能パスの辞書がロードされてしまっている（拒否されていない）"
    )
    queue.clear()

    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step2 = drain_all(conn, queue, settle=0.1)
    candidates, _cursor = candidates_from_client_side_ui(
        step2["UpdateClientSideUI"][-1]
    )
    assert _KANJI not in candidates, (
        f"拒否されたはずの辞書の語が候補列に現れた（実測: {candidates}）"
    )


@pytest.mark.e2e
@pytest.mark.slow
def test_通知の文面にユーザーが打った読みや語が含まれない(
    fake_notification_daemon, sekka_session_factory, tmp_path: Path
):
    """通知の `summary` と `body` のいずれにも、ユーザーが実際に打った
    ローマ字・読み・語が含まれないことを確認する（`sekka.cpp:262-264` /
    `199-201` の既存規律を通知にも適用した結果）。
    """
    missing_path = tmp_path / "does-not-exist.db"
    session = sekka_session_factory(
        dict_path=missing_path, enable_addons=_ENABLE_ADDONS
    )

    fake_notification_daemon.wait_for_notify(timeout=10)

    conn, addr, queue = session.conn, session.addr, session.queue
    assert all(send_text(conn, addr, _ROMAJI))
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()
    assert process_key(conn, addr, KEYSYM["d"]) is True
    drain_all(conn, queue, settle=0.1)

    notifications = fake_notification_daemon.notifications
    assert notifications, "Notifyが1件も記録されていない"

    leaked_strings = (_ROMAJI, _HIRAGANA, _KANJI)
    for notification in notifications:
        summary, body = notification[3], notification[4]
        for leaked in leaked_strings:
            assert leaked not in summary, (
                f"通知summaryにユーザーの入力履歴が含まれている（{leaked!r}）: {summary!r}"
            )
            assert leaked not in body, (
                f"通知bodyにユーザーの入力履歴が含まれている（{leaked!r}）: {body!r}"
            )


@pytest.mark.e2e
@pytest.mark.slow
def test_通知デーモンが居なくても入力は止まらない(
    sekka_session_factory, tmp_path: Path
):
    """`org.freedesktop.Notifications` の持ち主が誰も居ない隔離バスで、
    notifications を `enable_addons` に含めたまま辞書ロードが失敗しても、
    変換・確定がブロックされないことを確認する（D-105/D-35/D-102の
    「通知の失敗が入力を止めてはならない」の回帰）。

    このテストだけ `fake_notification_daemon` フィクスチャを使わない。
    """
    missing_path = tmp_path / "does-not-exist.db"
    session = sekka_session_factory(
        dict_path=missing_path, enable_addons=_ENABLE_ADDONS
    )

    conn, addr, queue = session.conn, session.addr, session.queue
    assert all(send_text(conn, addr, _ROMAJI)), (
        "通知デーモン不在でも入力はブロックされないべき"
    )
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step = drain_all(conn, queue, settle=0.1)
    assert step["UpdateFormattedPreedit"][-1].body[0] == [(_HIRAGANA, 0)]
    queue.clear()

    assert process_key(conn, addr, KEYSYM["d"]) is True
    step2 = drain_all(conn, queue, settle=0.1)
    assert step2["CommitString"][-1].body == (_HIRAGANA,), (
        "通知デーモン不在でもCommitStringが届くべき"
    )

    assert session.proc.poll() is None, "fcitx5プロセスがテスト終了時点で生きているべき"
    if session.log_path is not None and session.log_path.exists():
        log_text = session.log_path.read_text(encoding="utf-8", errors="replace")
        assert "Segmentation fault" not in log_text
        assert "terminate called" not in log_text


@pytest.mark.e2e
@pytest.mark.slow
def test_修正を挟んだ後の同一失敗の再発が通知される(
    fake_notification_daemon, sekka_session_factory, mini_dict_db, tmp_path: Path
):
    """05-REVIEW WR-02の回帰。`notifyDictionaryError()`は直前と同一の
    (パス, 本文)の組を重複抑制するが、`lastNotifiedDictError_`がロード成功で
    クリアされない実装だと、いったん有効な辞書パスへ直して（成功）から同じ
    壊れたパスへ戻した（同一の失敗が再発した）ときに、2回目のNotifyが
    黙って抑制されてしまう。本テストはその再発が通知されることを確認する。
    """
    missing_path = tmp_path / "does-not-exist.db"
    assert not missing_path.exists()

    session = sekka_session_factory(
        dict_path=missing_path, enable_addons=_ENABLE_ADDONS
    )
    conn = session.conn

    fake_notification_daemon.wait_for_notify(timeout=10)
    assert len(fake_notification_daemon.notifications) == 1, (
        "初回失敗でNotifyがちょうど1件届いているはず"
        f"（実測: {len(fake_notification_daemon.notifications)}件）"
    )

    # 修正: 有効な辞書パスへ差し替える（openDictionaries()の成功パス）。
    set_config(
        conn, SEKKA_ADDON_URI, {"DictionaryPath": ("s", str(mini_dict_db))}
    )

    # 再発: 同じ壊れたパス・同じ失敗種別へ戻す
    # （notifyDictionaryError()に渡る(パス, 本文)の組は初回と完全に一致する）。
    set_config(
        conn, SEKKA_ADDON_URI, {"DictionaryPath": ("s", str(missing_path))}
    )

    fake_notification_daemon.wait_for_notify_count(2, timeout=10)
    notifications = fake_notification_daemon.notifications
    assert len(notifications) == 2, (
        "修正を挟んだ後に同一の失敗が再発したのにNotifyが2件目届いていない"
        f"（実測: {len(notifications)}件）"
    )
    assert str(missing_path) in notifications[-1][4], (
        f"2件目のNotify本文に辞書パスが含まれない: {notifications[-1][4]}"
    )

    assert session.proc.poll() is None, "fcitx5プロセスがテスト終了時点で生きているべき"


@pytest.mark.e2e
@pytest.mark.slow
def test_無関係な設定変更を挟んでも同一失敗は再通知されない(
    fake_notification_daemon, sekka_session_factory, tmp_path: Path
):
    """05-REVIEW CR-01の回帰。

    上の`test_修正を挟んだ後の同一失敗の再発が通知される`は「マスター辞書を
    直してから同じ失敗へ戻す」経路しか検証しないため、`lastNotifiedDictError_`
    をマスター辞書・ユーザー辞書で共有し、どちらか一方の成功でも無条件に
    クリアする実装（05-REVIEW WR-02のiteration 1）を区別できない
    （このテストのフィクスチャは既定パス・新規$HOMEのユーザー辞書が
    `openDictionaries()`のたびに必ず成功するため）。

    本テストは`DictionaryPath`には一切触れず、無関係な設定
    （`TriggerKey`）だけを2回変更する。`SekkaEngine::setConfig()`は
    どの項目が変わったかを問わず常に`reloadConfig()` ->
    `reloadDictionaries()` -> `openDictionaries()`を通すため、この間も
    マスター辞書は同じ`missing_path`・同じ失敗種別で失敗し続け、ユーザー
    辞書は既定パスで毎回成功し続ける。マスター辞書の失敗は一度も変化して
    いないので、Notifyは初回の1件のまま増えてはならない。

    共有キー実装（iteration 1）ではユーザー辞書側の成功がマスター辞書側の
    重複抑制キーを毎回消してしまい、無関係な`TriggerKey`変更のたびに
    同一のマスター辞書失敗が再通知される（このテストは、その実装に対して
    失敗することを実際に確認済み — 05-REVIEW-FIX.mdの記録を参照）。
    ドメインごとに独立した抑制キー（05-REVIEW CR-01の修正）を持つ実装
    でのみ本テストは通る。
    """
    missing_path = tmp_path / "does-not-exist.db"
    assert not missing_path.exists()

    session = sekka_session_factory(
        dict_path=missing_path, enable_addons=_ENABLE_ADDONS
    )
    conn = session.conn

    fake_notification_daemon.wait_for_notify(timeout=10)
    assert len(fake_notification_daemon.notifications) == 1, (
        "初回失敗でNotifyがちょうど1件届いているはず"
        f"（実測: {len(fake_notification_daemon.notifications)}件）"
    )

    # DictionaryPathには一切触れず、無関係な設定（TriggerKey）だけを
    # 2回変更する。setConfig()はどの項目が変わったかを問わず常に
    # reloadDictionaries()を通すため、マスター辞書は同じmissing_pathで
    # 毎回同じ失敗を繰り返し、ユーザー辞書は既定パス（新規$HOME）で
    # 毎回成功する。
    set_config(
        conn,
        SEKKA_ADDON_URI,
        {"TriggerKey": ("a{sv}", {"0": ("s", "Control+space")})},
    )
    set_config(
        conn,
        SEKKA_ADDON_URI,
        {"TriggerKey": ("a{sv}", {"0": ("s", "Control+j")})},
    )

    # GetConfigの往復で、直前の2回のSetConfig（とその中で同期的に走る
    # reloadDictionaries()、および通知が飛ぶならそのD-Bus呼び出しの発行）
    # がfcitx5の単一イベントループ上で完全に処理済みであることを保証する
    # （固定スリープによるポーリングに頼らない同期点）。偽デーモン側の
    # 受信スレッドは`receive(timeout=0.2)`でポーリングしているため、
    # 発行済みのメッセージを受信・記録するまでの猶予として短いsleepを
    # 追加する。
    get_config(conn, SEKKA_ADDON_URI)
    time.sleep(0.3)

    notifications = fake_notification_daemon.notifications
    assert len(notifications) == 1, (
        "DictionaryPathを変えていない（マスター辞書の失敗は変化していない）のに、"
        "無関係なTriggerKey変更を挟んだだけでNotifyが再送されている"
        f"（実測: {len(notifications)}件）"
    )

    assert session.proc.poll() is None, "fcitx5プロセスがテスト終了時点で生きているべき"
