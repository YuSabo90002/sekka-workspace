"""隔離した ibus-daemon に jeepney でつなぎ、InputContext に打鍵を送るクライアント。

ハーネス（conftest.py）が起こした ibus-daemon の IBus のバス（ibus-daemon 自身の DBus の
サーバ。自前の dbus-daemon とは別）につなぐ。PyGObject は使わない。

jeepney の `send_and_get_reply` は、返答を待つ間に届いたシグナルをフィルタに入れるだけで、
フィルタが無ければ捨てる。そこで接続の直後、どの呼び出しよりも先にシグナルのフィルタを張り、
返答を受け取るたびにフィルタの中身を `events` に移してから返答を足す。こうすると、返答より
前に届いたシグナルは必ずその返答より前に `events` に並ぶ。

候補表（`UpdateLookupTable` など）と補助の文字（`UpdateAuxiliaryText` など）は、`events` と別の
`ui_events` に届いた順に入れる。`--panel=disable` の ibus-daemon は、クライアントが
`SetCapabilities` で `AUXILIARY_TEXT`・`LOOKUP_TABLE` のビットを申告したときだけそれらを DBus の
シグナルとしてクライアントへ送り、ビットが無ければ黙って捨てる。そこで `start()` は4つのビットを
送り、ビットが欠けていれば失敗にする（「出ないこと」の確かめが偽の合格にならないように）。
"""

from __future__ import annotations

import dataclasses
import pathlib
import time
from typing import Callable, List, Optional, Tuple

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
FORWARD_MASK = 1 << 25
RELEASE_MASK = 1 << 30

KEYVAL_RETURN = 0xFF0D
KEYVAL_BACKSPACE = 0xFF08
KEYVAL_ESCAPE = 0xFF1B
KEYVAL_SPACE = 0x20
KEYVAL_SEMICOLON = 0x3B
KEYVAL_SLASH = 0x2F

# InputContext の能力（ibustypes.h の IBusCapabilite）。
CAP_PREEDIT_TEXT = 1 << 0
CAP_AUXILIARY_TEXT = 1 << 1
CAP_LOOKUP_TABLE = 1 << 2
CAP_FOCUS = 1 << 3

#: `start()` が `SetCapabilities` で送る能力。
SESSION_CAPABILITIES = CAP_PREEDIT_TEXT | CAP_AUXILIARY_TEXT | CAP_LOOKUP_TABLE | CAP_FOCUS

IBUS_SERVICE = "org.freedesktop.IBus"
IBUS_PATH = "/org/freedesktop/IBus"
IBUS_INTERFACE = "org.freedesktop.IBus"
IC_INTERFACE = "org.freedesktop.IBus.InputContext"

# 英字・Return・BackSpace・Escape・space・`;`・`/` の evdev の keycode（X の keycode から 8 を引いた値。GTK の IM
# モジュールが IBus に渡すのと同じ）。
_LETTER_KEYCODES = {
    "q": 16, "w": 17, "e": 18, "r": 19, "t": 20, "y": 21, "u": 22, "i": 23, "o": 24, "p": 25,
    "a": 30, "s": 31, "d": 32, "f": 33, "g": 34, "h": 35, "j": 36, "k": 37, "l": 38,
    "z": 44, "x": 45, "c": 46, "v": 47, "b": 48, "n": 49, "m": 50,
}
_SPECIAL_KEYCODES = {
    KEYVAL_RETURN: 28,
    KEYVAL_BACKSPACE: 14,
    KEYVAL_ESCAPE: 1,
    KEYVAL_SPACE: 57,
    KEYVAL_SEMICOLON: 39,
    KEYVAL_SLASH: 53,
}
#: `type_text` が打てる英字以外の文字。
_TYPABLE_SYMBOLS = (";", "/")

# 呼び出しの返答を待つ上限（秒）。SetGlobalEngine はエンジンの起動を含むので長めにする。
_CALL_TIMEOUT = 10.0
_ENGINE_TIMEOUT = 30.0


def keycode_of(keyval: int) -> int:
    """英字（大小）・Return・BackSpace・Escape・space・`;`・`/` の keyval に対応する evdev の keycode を返す。"""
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


@dataclasses.dataclass(frozen=True)
class LookupTable:
    """`UpdateLookupTable` で届いた IBusLookupTable の中身。

    ラベルは IBusText の本文そのまま（`"a. "` の末尾の空白を削らない）。
    """

    page_size: int
    cursor_pos: int
    cursor_visible: bool
    round: bool
    orientation: int
    candidates: Tuple[str, ...]
    labels: Tuple[str, ...]


def _lookup_table(variant) -> LookupTable:
    """IBusLookupTable の variant `(sa{sv}uubbiavav)` を読み解く。

    候補とラベルの各要素は IBusText の variant。
    """
    _signature, value = variant
    return LookupTable(
        page_size=int(value[2]),
        cursor_pos=int(value[3]),
        cursor_visible=bool(value[4]),
        round=bool(value[5]),
        orientation=int(value[6]),
        candidates=tuple(_ibus_text(c) for c in value[7]),
        labels=tuple(_ibus_text(label) for label in value[8]),
    )


def check_capabilities(capabilities: int) -> None:
    """候補表と補助の文字のビットが無ければ `IBusError` を上げる。

    ビットが無いと ibus-daemon は `UpdateLookupTable`・`UpdateAuxiliaryText` を黙って捨てるので、
    「候補表が出ないこと」の確かめが偽の合格になる。
    """
    missing = [
        name
        for name, bit in (("AUXILIARY_TEXT", CAP_AUXILIARY_TEXT), ("LOOKUP_TABLE", CAP_LOOKUP_TABLE))
        if not capabilities & bit
    ]
    if missing:
        raise IBusError(f"InputContext の能力に {', '.join(missing)} が無い: {capabilities:#x}")


def _engine_name(variant) -> str:
    """IBusEngineDesc の variant から name（3番目の要素）を取り出す。"""
    _signature, value = variant
    return value[2]


class IBusError(RuntimeError):
    """IBus の呼び出しがエラーの返答を返した。"""


class IBusSession:
    """1つの隔離した ibus-daemon と、その上の1つの InputContext。

    `events` は届いた順の記録で、要素は `("commit", text)`・
    `("preedit", text, cursor_pos, visible)`・`("reply", handled)`・
    `("forward", keyval, keycode, state)` のどれか。`forward` は InputContext の
    `ForwardKeyEvent`（エンジンがアプリへ送り返したキー）で、ほかの要素と同じ列に届いた順に入る。

    `ui_events` は候補表と補助の文字の、届いた順の別の記録で、要素は
    `("lookup", LookupTable, visible)`・`("lookup-show",)`・`("lookup-hide",)`・
    `("aux", text, visible)`・`("aux-show",)`・`("aux-hide",)` のどれか。

    `preedit_attrs` は `preedit` の事象ごとに、そのプリエディットの属性の列
    `[(type, value, start_index, end_index), ...]` を届いた順に足した記録（`events` の
    `preedit` の要素と同じ数・同じ順）。`clear_events()` で `events`・`ui_events` と一緒に空にする。
    """

    def __init__(self, ibus_address: str, *, daemon_log: pathlib.Path) -> None:
        self.ibus_address = ibus_address
        self.daemon_log = daemon_log
        self.events: List[tuple] = []
        self.preedit_attrs: List[List[Tuple[int, int, int, int]]] = []
        self.ui_events: List[tuple] = []
        #: 確定ごとの `(確定の文, その直前に見えていた aux, その直前のプリエディット)`。
        self.commit_views: List[tuple] = []
        #: `SetCapabilities` で送った値（`start()` の後に入る）。
        self.capabilities: int = 0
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

        能力は `SESSION_CAPABILITIES`（プリエディット・補助の文字・候補表・フォーカス）。
        戻った時点で `events`・`ui_events` は空。
        """
        (self.ic_path,) = self._call(self._ibus, "CreateInputContext", "s", ("sekka-e2e-ibus",))
        self._ic = DBusAddress(self.ic_path, bus_name=IBUS_SERVICE, interface=IC_INTERFACE)
        self.capabilities = SESSION_CAPABILITIES
        check_capabilities(self.capabilities)
        self._call(self._ic, "SetCapabilities", "u", (self.capabilities,))
        self._call(self._ic, "FocusIn")
        # InputContext の SetEngine は use-global-engine で必ず拒まれるので、大域のエンジンを選ぶ。
        # 返答はエンジンの起動（component の exec と CreateEngine）を待ってから来る。
        self._call(self._ibus, "SetGlobalEngine", "s", ("sekka",), timeout=_ENGINE_TIMEOUT)
        name = self.global_engine_name()
        if name != "sekka":
            raise IBusError(f"大域のエンジンが sekka になっていない: {name!r}")
        self._drain_quiet()
        self.clear_events()

    def reselect_engine(self) -> None:
        """大域のエンジンにもう一度 Sekka を選ぶ（エンジンのプロセスが終わった後に新しく起こさせる）。

        戻った時点で `events`・`ui_events`・`preedit_attrs` は空。
        """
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

    def key(self, keyval: int, state: int = 0) -> bool:
        """`keycode_of(keyval)` で押しと離しを送り、押しの返答を返す。"""
        pressed, _released = self.tap(keyval, keycode_of(keyval), state)
        return pressed

    def type_text(self, text: str) -> List[bool]:
        """ASCII の英字と `;`・`/` を GTK と同じ keyval・state で1文字ずつ打ち、押しの返答の列を返す。

        英大文字は Shift を付ける。
        """
        replies = []
        for ch in text:
            if not ((ch.isascii() and ch.isalpha()) or ch in _TYPABLE_SYMBOLS):
                raise ValueError(f"type_text は ASCII の英字と ; / だけを打つ: {ch!r}")
            state = SHIFT_MASK if ch.isupper() else 0
            pressed, _released = self.tap(ord(ch), keycode_of(ord(ch)), state)
            replies.append(pressed)
        return replies

    # --- 候補表と補助の文字 ----------------------------------------------------

    def lookup_state(self) -> Optional[LookupTable]:
        """`ui_events` の最後の `lookup` とその後の show/hide から組み立てた、今見えている候補表。

        隠れている・一度も来ていなければ None。ibus-daemon が FocusOut などで自分から送る空の
        Update も、エンジン由来のものと同じに扱う。
        """
        table: Optional[LookupTable] = None
        visible = False
        for event in self.ui_events:
            if event[0] == "lookup":
                table, visible = event[1], event[2]
            elif event[0] == "lookup-show":
                visible = True
            elif event[0] == "lookup-hide":
                visible = False
        return table if visible else None

    def aux_state(self) -> Optional[str]:
        """`ui_events` の最後の `aux` とその後の show/hide から組み立てた、今見えている補助の文字。

        隠れている・一度も来ていなければ None。
        """
        text: Optional[str] = None
        visible = False
        for event in self.ui_events:
            if event[0] == "aux":
                text, visible = event[1], event[2]
            elif event[0] == "aux-show":
                visible = True
            elif event[0] == "aux-hide":
                visible = False
        return text if visible else None

    # --- 待つ -------------------------------------------------------------

    def wait_until(self, predicate: Callable[["IBusSession"], bool], timeout: float = 3.0) -> bool:
        """締切まで受け取り続けて記録に移し、`predicate(self)` が真になった時点で True を返す。

        締切までに真にならなければ False。静けさでは抜けない（時計の表示を取り違えない）。
        """
        deadline = time.monotonic() + timeout
        while True:
            self._move_signals()
            if predicate(self):
                return True
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return False
            try:
                self._conn.recv_messages(timeout=remaining)
            except TimeoutError:
                pass

    def wait_for(self, seconds: float) -> None:
        """ちょうど `seconds` 秒のあいだ受け取り続けて記録に移す（「届かないこと」の判定用）。"""
        deadline = time.monotonic() + seconds
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            try:
                self._conn.recv_messages(timeout=remaining)
            except TimeoutError:
                pass
        self._move_signals()

    # --- フォーカスとリセット ------------------------------------------------

    def leaked_guides(self) -> List[tuple]:
        """aux に出ていたガイドの文がそのまま確定したもの（`commit_views` の要素）。

        ガイドは確定の候補と同じ文なので、文だけでは見分けられない。ガイドが出ている間の
        プリエディットは打ったローマ字なので、直前の aux と同じで、直前のプリエディットとは違う文の
        確定を、ガイドが混ざったものとみなす。
        """
        return [v for v in self.commit_views if v[0] == v[1] and v[0] != v[2]]

    def clear_events(self) -> None:
        self._move_signals()
        self.events.clear()
        self.preedit_attrs.clear()
        self.ui_events.clear()
        self.commit_views.clear()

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
                text = _ibus_text(msg.body[0])
                preedits = [e[1] for e in self.events if e[0] == "preedit"]
                self.commit_views.append((text, self.aux_state(), preedits[-1] if preedits else None))
                self.events.append(("commit", text))
            elif member in ("UpdatePreeditText", "UpdatePreeditTextWithMode"):
                text, cursor_pos, visible = msg.body[0], msg.body[1], msg.body[2]
                self.events.append(("preedit", _ibus_text(text), int(cursor_pos), bool(visible)))
                self.preedit_attrs.append(_ibus_text_attrs(text))
            elif member == "ForwardKeyEvent":
                keyval, keycode, state = msg.body
                self.events.append(("forward", int(keyval), int(keycode), int(state)))
            elif member == "UpdateLookupTable":
                self.ui_events.append(("lookup", _lookup_table(msg.body[0]), bool(msg.body[1])))
            elif member == "ShowLookupTable":
                self.ui_events.append(("lookup-show",))
            elif member == "HideLookupTable":
                self.ui_events.append(("lookup-hide",))
            elif member == "UpdateAuxiliaryText":
                self.ui_events.append(("aux", _ibus_text(msg.body[0]), bool(msg.body[1])))
            elif member == "ShowAuxiliaryText":
                self.ui_events.append(("aux-show",))
            elif member == "HideAuxiliaryText":
                self.ui_events.append(("aux-hide",))
