"""隔離した ibus-daemon に jeepney でつなぎ、InputContext に打鍵を送るクライアント。

ハーネス（conftest.py）が起こした ibus-daemon の IBus のバス（ibus-daemon 自身の DBus の
サーバ。自前の dbus-daemon とは別）につなぐ。PyGObject は使わない。

jeepney の `send_and_get_reply` は、返答を待つ間に届いたシグナルをフィルタに入れるだけで、
フィルタが無ければ捨てる。そこで接続の直後、どの呼び出しよりも先にシグナルのフィルタを張り、
返答を受け取るたびにフィルタの中身を `events` に移してから返答を足す。こうすると、返答より
前に届いたシグナルは必ずその返答より前に `events` に並ぶ。
"""

from __future__ import annotations

import pathlib
import time
from typing import List, Optional, Tuple

from jeepney import DBusAddress, MatchRule, MessageType, new_method_call
from jeepney.io.blocking import DBusConnection, open_dbus_connection
from jeepney.low_level import HeaderFields

# IBus の修飾のビット（ibustypes.h の IBusModifierType）。
SHIFT_MASK = 1 << 0
LOCK_MASK = 1 << 1
CONTROL_MASK = 1 << 2
MOD1_MASK = 1 << 3
MOD2_MASK = 1 << 4
MOD4_MASK = 1 << 6
SUPER_MASK = 1 << 26
RELEASE_MASK = 1 << 30

KEYVAL_RETURN = 0xFF0D
KEYVAL_BACKSPACE = 0xFF08

# InputContext の能力（ibustypes.h の IBusCapabilite）。
CAP_PREEDIT_TEXT = 1 << 0
CAP_FOCUS = 1 << 3

IBUS_SERVICE = "org.freedesktop.IBus"
IBUS_PATH = "/org/freedesktop/IBus"
IBUS_INTERFACE = "org.freedesktop.IBus"
IC_INTERFACE = "org.freedesktop.IBus.InputContext"

# 英字・Return・BackSpace の evdev の keycode（X の keycode から 8 を引いた値。GTK の IM
# モジュールが IBus に渡すのと同じ）。
_LETTER_KEYCODES = {
    "q": 16, "w": 17, "e": 18, "r": 19, "t": 20, "y": 21, "u": 22, "i": 23, "o": 24, "p": 25,
    "a": 30, "s": 31, "d": 32, "f": 33, "g": 34, "h": 35, "j": 36, "k": 37, "l": 38,
    "z": 44, "x": 45, "c": 46, "v": 47, "b": 48, "n": 49, "m": 50,
}
_SPECIAL_KEYCODES = {KEYVAL_RETURN: 28, KEYVAL_BACKSPACE: 14}

# 呼び出しの返答を待つ上限（秒）。SetGlobalEngine はエンジンの起動を含むので長めにする。
_CALL_TIMEOUT = 10.0
_ENGINE_TIMEOUT = 30.0


def keycode_of(keyval: int) -> int:
    """英字（大小）・Return・BackSpace の keyval に対応する evdev の keycode を返す。"""
    if keyval in _SPECIAL_KEYCODES:
        return _SPECIAL_KEYCODES[keyval]
    if 0 <= keyval < 0x80 and chr(keyval).isascii() and chr(keyval).isalpha():
        return _LETTER_KEYCODES[chr(keyval).lower()]
    raise ValueError(f"keycode_of が知らない keyval: {keyval:#x}")


def _ibus_text(variant) -> str:
    """IBusText の variant `(sa{sv}sv)` から本文を取り出す。"""
    _signature, value = variant
    return value[2]


def _ibus_text_attrs(variant) -> List[Tuple[int, int, int, int]]:
    """IBusText の variant `(sa{sv}sv)` から属性の列 `[(type, value, start_index, end_index), ...]` を取り出す。

    IBusText の4番目が IBusAttrList の variant `(sa{sv}av)`、その3番目が IBusAttribute の variant
    の配列で、各 IBusAttribute `(sa{sv}uuuu)` の3〜6番目が type・value・start・end。
    """
    _signature, value = variant
    _list_signature, attr_list = value[3]
    attrs = []
    for _attr_signature, attr in attr_list[2]:
        attrs.append((int(attr[2]), int(attr[3]), int(attr[4]), int(attr[5])))
    return attrs


def _engine_name(variant) -> str:
    """IBusEngineDesc の variant から name（3番目の要素）を取り出す。"""
    _signature, value = variant
    return value[2]


class IBusError(RuntimeError):
    """IBus の呼び出しがエラーの返答を返した。"""


class IBusSession:
    """1つの隔離した ibus-daemon と、その上の1つの InputContext。

    `events` は届いた順の記録で、要素は `("commit", text)`・
    `("preedit", text, cursor_pos, visible)`・`("reply", handled)` のどれか。

    `preedit_attrs` は `preedit` の事象ごとに、そのプリエディットの属性の列
    `[(type, value, start_index, end_index), ...]` を届いた順に足した記録（`events` の
    `preedit` の要素と同じ数・同じ順）。`clear_events()` で `events` と一緒に空にする。
    """

    def __init__(self, ibus_address: str, *, daemon_log: pathlib.Path) -> None:
        self.ibus_address = ibus_address
        self.daemon_log = daemon_log
        self.events: List[tuple] = []
        self.preedit_attrs: List[List[Tuple[int, int, int, int]]] = []
        self._conn: DBusConnection = open_dbus_connection(bus=ibus_address)
        # どの呼び出しよりも先にシグナルのフィルタを張る（モジュールの説明を参照）。
        self._filter = self._conn.filter(MatchRule(type="signal"), bufsize=10000)
        self._queue = self._filter.__enter__()
        self._ibus = DBusAddress(IBUS_PATH, bus_name=IBUS_SERVICE, interface=IBUS_INTERFACE)
        self._ic: Optional[DBusAddress] = None
        self.ic_path: Optional[str] = None

    # --- 準備 -------------------------------------------------------------

    def start(self) -> None:
        """InputContext を作り、能力を設定してフォーカスを与え、エンジン Sekka を選ぶ。

        戻った時点で `events` は空。
        """
        (self.ic_path,) = self._call(self._ibus, "CreateInputContext", "s", ("sekka-e2e-ibus",))
        self._ic = DBusAddress(self.ic_path, bus_name=IBUS_SERVICE, interface=IC_INTERFACE)
        self._call(self._ic, "SetCapabilities", "u", (CAP_PREEDIT_TEXT | CAP_FOCUS,))
        self._call(self._ic, "FocusIn")
        # InputContext の SetEngine は use-global-engine で必ず拒まれるので、大域のエンジンを選ぶ。
        # 返答はエンジンの起動（component の exec と CreateEngine）を待ってから来る。
        self._call(self._ibus, "SetGlobalEngine", "s", ("sekka",), timeout=_ENGINE_TIMEOUT)
        name = self.global_engine_name()
        if name != "sekka":
            raise IBusError(f"大域のエンジンが sekka になっていない: {name!r}")
        self._drain_quiet()
        self.clear_events()

    def global_engine_name(self) -> str:
        """`org.freedesktop.IBus.GetGlobalEngine` のエンジンの名前を返す。"""
        (desc,) = self._call(self._ibus, "GetGlobalEngine")
        return _engine_name(desc)

    # --- 打鍵 -------------------------------------------------------------

    def process_key(self, keyval: int, keycode: int, state: int) -> bool:
        """`ProcessKeyEvent` を1つ送り、返答を `("reply", 返答)` として `events` に足して返す。"""
        (handled,) = self._call(self._ic_addr(), "ProcessKeyEvent", "uuu", (keyval, keycode, state))
        handled = bool(handled)
        self.events.append(("reply", handled))
        return handled

    def tap(self, keyval: int, keycode: int, state: int = 0) -> Tuple[bool, bool]:
        """押しと離しを続けて送り、2つの返答を返す。"""
        pressed = self.process_key(keyval, keycode, state)
        released = self.process_key(keyval, keycode, state | RELEASE_MASK)
        return pressed, released

    def type_text(self, text: str) -> List[bool]:
        """ASCII の英字を GTK と同じ keyval・state で1文字ずつ打ち、押しの返答の列を返す。"""
        replies = []
        for ch in text:
            if not (ch.isascii() and ch.isalpha()):
                raise ValueError(f"type_text は ASCII の英字だけを打つ: {ch!r}")
            state = SHIFT_MASK if ch.isupper() else 0
            pressed, _released = self.tap(ord(ch), keycode_of(ord(ch)), state)
            replies.append(pressed)
        return replies

    # --- フォーカスとリセット ------------------------------------------------

    def clear_events(self) -> None:
        self._move_signals()
        self.events.clear()
        self.preedit_attrs.clear()

    def focus_out(self) -> None:
        self._call(self._ic_addr(), "FocusOut")
        self._drain_quiet()

    def focus_in(self) -> None:
        self._call(self._ic_addr(), "FocusIn")
        self._drain_quiet()

    def reset(self) -> None:
        self._call(self._ic_addr(), "Reset")
        self._drain_quiet()

    def close(self) -> None:
        try:
            self._filter.__exit__(None, None, None)
        finally:
            self._conn.close()

    # --- 内部 -------------------------------------------------------------

    def _ic_addr(self) -> DBusAddress:
        if self._ic is None:
            raise IBusError("InputContext がまだ無い（start の前）")
        return self._ic

    def _call(self, addr: DBusAddress, method: str, signature: Optional[str] = None,
              body: tuple = (), *, timeout: float = _CALL_TIMEOUT) -> tuple:
        reply = self._conn.send_and_get_reply(
            new_method_call(addr, method, signature, body), timeout=timeout
        )
        # 返答より前に届いたシグナルを、返答より先に events に移す。
        self._move_signals()
        if reply.header.message_type == MessageType.error:
            raise IBusError(f"{method}: {reply.header.fields.get(HeaderFields.error_name)} {reply.body}")
        return reply.body

    def _drain_quiet(self, quiet: float = 0.2, limit: float = 3.0) -> None:
        """`quiet` 秒のあいだ何も届かなくなるまで（上限 `limit` 秒）受け取り、シグナルを移す。

        FocusOut・FocusIn・Reset は ibus-daemon がエンジンへ返答を待たずに渡すので、エンジンの
        シグナルは InputContext の返答より後に届きうる。
        """
        deadline = time.monotonic() + limit
        while time.monotonic() < deadline:
            try:
                self._conn.recv_messages(timeout=quiet)
            except TimeoutError:
                break
        self._move_signals()

    def _move_signals(self) -> None:
        while self._queue:
            msg = self._queue.popleft()
            fields = msg.header.fields
            if fields.get(HeaderFields.interface) != IC_INTERFACE:
                continue
            if self.ic_path is not None and fields.get(HeaderFields.path) != self.ic_path:
                continue
            member = fields.get(HeaderFields.member)
            if member == "CommitText":
                self.events.append(("commit", _ibus_text(msg.body[0])))
            elif member in ("UpdatePreeditText", "UpdatePreeditTextWithMode"):
                text, cursor_pos, visible = msg.body[0], msg.body[1], msg.body[2]
                self.events.append(("preedit", _ibus_text(text), int(cursor_pos), bool(visible)))
                self.preedit_attrs.append(_ibus_text_attrs(text))
