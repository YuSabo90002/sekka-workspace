"""隔離したセッションバスで `org.freedesktop.Notifications` を名乗る偽の通知のサーバー。

fcitx5 版の E2E（`e2e/test_dict_error_notification.py` の `FakeNotificationDaemon`）を写して
作り直したもの（e2e/ のモジュールは import しない）。テストの自前の dbus-daemon の上で名前を取り、
届いた `Notify` の引数をすべて記録する。

形は2つ:
- `reply=True`（応える）: `Notify` に通知の番号で答え、`GetCapabilities`・`CloseNotification`・
  `GetServerInformation`・`Introspect` にも答える。
- `reply=False`（黙る）: 名前を取るだけで、どのメソッドの呼び出しにも返答しない。`Notify` は
  記録する。送り手が返事を待つと時間切れまで止まる形（E9）を作る。

受け取りは別のスレッドで、締切付きの `receive()` を回し、メソッドの呼び出しだけを member で
見分ける（`NameAcquired` などのシグナルを取り違えない）。件数の待ちは `threading.Condition`。
"""

from __future__ import annotations

import dataclasses
import threading
from typing import Any, Dict, List, Optional

from jeepney import HeaderFields, MessageType, new_method_return
from jeepney.bus_messages import message_bus
from jeepney.io.blocking import DBusConnection, Proxy, open_dbus_connection

NOTIFICATIONS_NAME = "org.freedesktop.Notifications"

# RequestName の返り値 DBUS_REQUEST_NAME_REPLY_PRIMARY_OWNER。
_PRIMARY_OWNER = 1
# RequestName のフラグ DBUS_NAME_FLAG_DO_NOT_QUEUE（取れなければ並ばずに失敗にする）。
_DO_NOT_QUEUE = 4

_INTROSPECT_XML = (
    '<?xml version="1.0" encoding="UTF-8"?>'
    "<node>"
    '<interface name="org.freedesktop.Notifications">'
    '<method name="GetCapabilities"><arg type="as" direction="out"/></method>'
    '<method name="Notify">'
    '<arg type="s" direction="in"/><arg type="u" direction="in"/><arg type="s" direction="in"/>'
    '<arg type="s" direction="in"/><arg type="s" direction="in"/><arg type="as" direction="in"/>'
    '<arg type="a{sv}" direction="in"/><arg type="i" direction="in"/>'
    '<arg type="u" direction="out"/>'
    "</method>"
    '<method name="CloseNotification"><arg type="u" direction="in"/></method>'
    '<method name="GetServerInformation">'
    '<arg type="s" direction="out"/><arg type="s" direction="out"/>'
    '<arg type="s" direction="out"/><arg type="s" direction="out"/>'
    "</method>"
    "</interface>"
    "</node>"
)


@dataclasses.dataclass(frozen=True)
class Notification:
    """届いた `Notify(susssasa{sv}i)` の引数。

    `hints` は variant を外した値（`"urgency"` は int）。
    """

    app_name: str
    replaces_id: int
    app_icon: str
    summary: str
    body: str
    actions: List[str]
    hints: Dict[str, Any]
    expire_timeout: int


def _notification(body: tuple) -> Notification:
    app_name, replaces_id, app_icon, summary, text, actions, hints, expire_timeout = body
    unwrapped: Dict[str, Any] = {}
    for name, variant in dict(hints).items():
        _signature, value = variant
        unwrapped[name] = value
    return Notification(
        app_name=app_name,
        replaces_id=int(replaces_id),
        app_icon=app_icon,
        summary=summary,
        body=text,
        actions=list(actions),
        hints=unwrapped,
        expire_timeout=int(expire_timeout),
    )


class FakeNotificationDaemon:
    """自前のバス `bus_address` で `org.freedesktop.Notifications` を名乗る偽の通知のサーバー。"""

    def __init__(self, bus_address: str, *, reply: bool = True) -> None:
        self.bus_address = bus_address
        self.reply = reply
        self._notifications: List[Notification] = []
        self._cv = threading.Condition()
        self._stop = threading.Event()
        self._next_id = 1
        self._conn: Optional[DBusConnection] = None
        self._thread: Optional[threading.Thread] = None

    @property
    def notifications(self) -> List[Notification]:
        """届いた順の `Notify` の記録（写し）。"""
        with self._cv:
            return list(self._notifications)

    def start(self) -> None:
        """名前を取ってから受け取りのスレッドを起こす（戻った時点で名前を持っている）。"""
        conn = open_dbus_connection(bus=self.bus_address)
        try:
            result = Proxy(message_bus, conn, timeout=5).RequestName(NOTIFICATIONS_NAME, _DO_NOT_QUEUE)
        except Exception:
            conn.close()
            raise
        if result != (_PRIMARY_OWNER,):
            conn.close()
            raise RuntimeError(f"{NOTIFICATIONS_NAME} の名前を取れなかった（ほかに持ち主がいる）: {result}")
        self._conn = conn
        self._thread = threading.Thread(target=self._serve, name="fake-notifications", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        """受け取りのスレッドを止めて接続を閉じる（名前はバスが手放す）。"""
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=5.0)
            self._thread = None
        if self._conn is not None:
            self._conn.close()
            self._conn = None

    def wait_for_count(self, n: int, timeout: float) -> bool:
        """`Notify` が `n` 件以上届くまで待つ。締切までに届けば True、届かなければ False。"""
        with self._cv:
            return self._cv.wait_for(lambda: len(self._notifications) >= n, timeout=timeout)

    # --- 内部 -------------------------------------------------------------

    def _serve(self) -> None:
        assert self._conn is not None
        conn = self._conn
        while not self._stop.is_set():
            try:
                msg = conn.receive(timeout=0.1)
            except TimeoutError:
                continue
            except (OSError, EOFError):
                return
            if msg.header.message_type != MessageType.method_call:
                continue
            member = msg.header.fields.get(HeaderFields.member)
            if member == "Notify":
                with self._cv:
                    self._notifications.append(_notification(msg.body))
                    self._cv.notify_all()
                if self.reply:
                    conn.send_message(new_method_return(msg, "u", (self._next_id,)))
                    self._next_id += 1
                continue
            if not self.reply:
                continue
            if member == "GetCapabilities":
                conn.send_message(new_method_return(msg, "as", (["body"],)))
            elif member == "CloseNotification":
                conn.send_message(new_method_return(msg, "", ()))
            elif member == "GetServerInformation":
                conn.send_message(new_method_return(msg, "ssss", ("sekka-e2e-ibus", "sekka", "0", "1.2")))
            elif member == "Introspect":
                conn.send_message(new_method_return(msg, "s", (_INTROSPECT_XML,)))
