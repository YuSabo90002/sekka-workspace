"""fcitx5 の DBus インタフェース（InputMethod1 / InputContext1）を叩くための
低レベルヘルパー。02-04 以降の後続プランのテストは、このモジュールと
conftest.py のフィクスチャだけを import すればよいように、必要な API を
ここで出し切る（02-CONTEXT.md Claude's Discretion）。

シグナルの型シグネチャは fcitx5 本体
`src/frontend/dbusfrontend/dbusfrontend.cpp`（02-RESEARCH.md Sources 節が
参照する `/tmp/dbusfrontend.cpp`）をこのセッションで直接読んで確認したもの。
"""

from __future__ import annotations

import time
from typing import Dict, List, Optional, Tuple

from jeepney import DBusAddress, HeaderFields, MatchRule, new_method_call
from jeepney.wrappers import unwrap_msg

# --- DBus アドレス -----------------------------------------------------

#: InputMethod1（CreateInputContext）のアドレス。
#: dbusfrontend.cpp: `"/org/freedesktop/portal/inputmethod"` に
#: `org.fcitx.Fcitx.InputMethod1` インタフェースで公開される。
IM_ADDR = DBusAddress(
    "/org/freedesktop/portal/inputmethod",
    bus_name="org.fcitx.Fcitx5",
    interface="org.fcitx.Fcitx.InputMethod1",
)


def ic_addr(ic_path: str) -> DBusAddress:
    """CreateInputContext が返した ic_path から InputContext1 のアドレスを作る。"""
    return DBusAddress(
        ic_path, bus_name="org.fcitx.Fcitx5", interface="org.fcitx.Fcitx.InputContext1"
    )


#: `org.fcitx.Fcitx.Controller1`（`/controller`）のアドレス。
#: 05-RESEARCH.md Code Examples「Introspectで確認したControllerのメソッド一覧」の
#: 実測どおり。configtoolはこのインタフェースの薄いDBusクライアントに過ぎない
#: （D-106、実機確認済み）。
CONTROLLER_ADDR = DBusAddress(
    "/controller",
    bus_name="org.fcitx.Fcitx5",
    interface="org.fcitx.Fcitx.Controller1",
)

#: Sekkaアドオン設定のURI（`GetConfig`/`SetConfig`が受け取る）。
SEKKA_ADDON_URI = "fcitx://config/addon/sekka"

#: Sekka入力メソッド設定のURI。`sekka.conf.in`に`Configurable=True`が無い間は
#: `org.freedesktop.DBus.Error.InvalidArgs: Configuration does not exist.`
#: を返す（05-RESEARCH.md Common Pitfalls Pitfall 2）。
#:
#: **05-02での訂正:** プレフィックスは`fcitx://config/im/`ではなく
#: `fcitx://config/inputmethod/`が正しい（`libdbus.so`の文字列テーブルを
#: このセッションで直接確認: `fcitx://config/inputmethod/` / `fcitx://config/addon/` /
#: `fcitx://config/global`の3種のみが認識される）。誤ったプレフィックスは
#: どのカテゴリにも一致せず、`Configurable=True`の有無に関わらず常に
#: `Configuration does not exist.`を返す（05-01ではこのURIがエラーを返すこと
#: しか確認しておらず、正しいプレフィックスへ訂正して初めて誤りが顕在化した）。
SEKKA_IM_URI = "fcitx://config/inputmethod/sekka"


# --- Capability ---------------------------------------------------------

#: `CapabilityFlag::Preedit`（capabilityflags.h、bit 1）。
#: このビットが立っていないと `UpdateFormattedPreedit` シグナルが一切飛ばない
#: （02-RESEARCH.md Pitfall 1。fcitx5-sekka/src/sekka.cpp の
#: `SekkaState::updatePreedit()` の capability 分岐）。
CAP_PREEDIT = 1 << 1

#: `CapabilityFlag::ClientSideInputPanel`（bit 39）。
#: 候補ウィンドウ（`UpdateClientSideUI`）の可視性制御用で、`Preedit` とは独立。
CAP_CLIENT_SIDE_INPUT_PANEL = 1 << 39

#: D-47/D-48 の観測点を両方とも受け取るために必須の2ビット
#: （549755813890 = (1<<1) | (1<<39)）。片方だけだと観測点が丸ごと死ぬ
#: （Pitfall 1）。
CAPS_FOR_E2E = CAP_PREEDIT | CAP_CLIENT_SIDE_INPUT_PANEL

# --- キーシンボル ---------------------------------------------------------

#: Shift 修飾キーの state ビット（M010: SandS の対象外になる Shift+Space の検証に使う）。
SHIFT = 1 << 0

#: Ctrl 修飾キーの state ビット。実測で Ctrl-J が state=4 で正しく
#: 変換トリガーとして機能することを確認済み（02-RESEARCH.md Code Examples）。
CONTROL = 1 << 2

#: X11 keysym は Latin-1 の印字可能文字について codepoint と一致するため、
#: ASCII 英数字・記号は ord() で引ける。01.3 で文字キーになった記号
#: （`.` `,` `@` `:` `!` `[` `]` `?` `;` `'` `-`）も後続プランが使うぶんを含めておく。
KEYSYM: Dict[str, int] = {
    c: ord(c)
    for c in (
        "abcdefghijklmnopqrstuvwxyz"
        "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        "0123456789"
        ".,@:![]?;'-"
    )
}
KEYSYM["Return"] = 0xFF0D
KEYSYM["BackSpace"] = 0xFF08
KEYSYM["Escape"] = 0xFF1B
KEYSYM["space"] = 0x0020


# --- InputMethod1 / InputContext1 呼び出し -------------------------------


def create_input_context(conn, program_name: str) -> str:
    """InputMethod1.CreateInputContext を呼び、生成された ic_path を返す。"""
    reply = conn.send_and_get_reply(
        new_method_call(IM_ADDR, "CreateInputContext", "a(ss)", ([("program", program_name)],)),
        timeout=5,
    )
    ic_path, _uuid_bytes = unwrap_msg(reply)
    return ic_path


def process_key(
    conn,
    addr: DBusAddress,
    keyval: int,
    state: int = 0,
    is_release: bool = False,
) -> bool:
    """InputContext1.ProcessKeyEvent を送り、`handled` の真偽値を返す。

    シグネチャ "uuubu"（keyval, keycode, state, isRelease, time）。
    """
    reply = conn.send_and_get_reply(
        new_method_call(addr, "ProcessKeyEvent", "uuubu", (keyval, 0, state, is_release, 0)),
        timeout=5,
    )
    return unwrap_msg(reply)[0]


def release_key(conn, addr: DBusAddress, keyval: int, state: int = 0) -> bool:
    """キーの離しを送り、`handled` の真偽値を返す（M010: SandS の Space の離し）。"""
    return process_key(conn, addr, keyval, state=state, is_release=True)


def send_text(conn, addr: DBusAddress, text: str) -> List[bool]:
    """文字列の各文字を process_key で順に送る。各キーの handled 真偽値のリストを返す。"""
    return [process_key(conn, addr, KEYSYM.get(ch, ord(ch))) for ch in text]


# --- Controller1 呼び出し -------------------------------------------------
#
# 05-RESEARCH.md Common Pitfalls Pitfall 1: `RawConfig` のD-Bus表現は型ごとの
# 箱ではなく「文字列＋型タグ」。`Boolean`も`Integer`も`("s", "True")` /
# `("s", "5")`として届く。`KeyList`は`("a{sv}", {"0": ("s", "Control+space")})`の
# ネスト辞書で、キーは文字列化したインデックス、値は`Key::toString()`相当の
# 文字列。以下のヘルパーはワイヤ形状をそのまま受け渡しし、型変換をしない。


def get_config(conn, uri: str, timeout: float = 5.0) -> Tuple[object, object]:
    """`Controller1.GetConfig(uri)` を呼び `(value, desc)` のタプルを返す。

    `value` は `("a{sv}", {...})`、`desc` は
    `[(グループ名, [(名前, TypeString, 説明, 既定値, 制約dict), ...])]` の形
    （実測、05-RESEARCH.md Code Examples）。
    """
    reply = conn.send_and_get_reply(
        new_method_call(CONTROLLER_ADDR, "GetConfig", "s", (uri,)),
        timeout=timeout,
    )
    value, desc = unwrap_msg(reply)
    return value, desc


def set_config(
    conn,
    uri: str,
    values: Dict[str, object],
    *,
    reload_addon: bool = False,
    timeout: float = 5.0,
) -> None:
    """`Controller1.SetConfig(uri, value)` を呼ぶ。

    シグネチャは "sv"（uri, in）と "v"（value, in）— 戻り値なし
    （05-RESEARCH.md Code Examples）。`values` は素の `{"キー": ("型タグ", 値), ...}`
    辞書で渡す（`("a{sv}", values)` として包むのはこの関数の責務）。

    `reload_addon` が真なら、続けて `reload_addon_config(conn, "sekka")` を呼ぶ
    （RESEARCH.md Open Questions #1: `SetConfig`単体で反映されるかどうかは
    実装後に実測して決める）。
    """
    conn.send_and_get_reply(
        new_method_call(
            CONTROLLER_ADDR, "SetConfig", "sv", (uri, ("a{sv}", values))
        ),
        timeout=timeout,
    )
    if reload_addon:
        reload_addon_config(conn, "sekka", timeout=timeout)


def reload_addon_config(conn, addon: str, timeout: float = 5.0) -> None:
    """`Controller1.ReloadAddonConfig(addonName)` を呼ぶ。シグネチャは "s"。"""
    conn.send_and_get_reply(
        new_method_call(CONTROLLER_ADDR, "ReloadAddonConfig", "s", (addon,)),
        timeout=timeout,
    )


def available_input_methods(conn, timeout: float = 5.0) -> List[tuple]:
    """`Controller1.AvailableInputMethods()` を呼び `a(ssssssb)` のリストを返す。

    各要素は `(uniqueName, name, nativeName, iconOrLangCode, langCode, ...,
    configurable)` 相当のタプル（05-RESEARCH.md Common Pitfalls Pitfall 3:
    最後の `bool` が `Configurable`）。
    """
    reply = conn.send_and_get_reply(
        new_method_call(CONTROLLER_ADDR, "AvailableInputMethods", "", ()),
        timeout=timeout,
    )
    (methods,) = unwrap_msg(reply)
    return methods


def get_addons_v2(conn, timeout: float = 5.0) -> List[tuple]:
    """`Controller1.GetAddonsV2()` を呼び `a(sssibbbasas)` のリストを返す。"""
    reply = conn.send_and_get_reply(
        new_method_call(CONTROLLER_ADDR, "GetAddonsV2", "", ()),
        timeout=timeout,
    )
    (addons,) = unwrap_msg(reply)
    return addons


def config_option_types(desc) -> Dict[str, str]:
    """`GetConfig` の `desc`（`a(sa(sssva{sv}))`）を潰して
    `{オプション名: TypeString}` の dict にする。

    `desc` は `[(グループ名, [(名前, TypeString, 説明, 既定値, 制約dict), ...])]`
    の形（実測）。グループをまたいで1つの dict に平坦化する。
    """
    types: Dict[str, str] = {}
    for _group_name, options in desc:
        for option in options:
            name, type_string = option[0], option[1]
            types[name] = type_string
    return types


# --- シグナル待受 ---------------------------------------------------------
#
# 02-RESEARCH.md Pitfall 4: `ProcessKeyEvent` の同期応答（send_and_get_reply の
# 戻り）を受け取った直後にフィルタキューを見ても、シグナル（特に ForwardKey）が
# まだキューに入っていないことがある。以下のヘルパーは conn を受け取り、
# `conn.recv_messages()` でタイムアウト付きの追加受信を行う。


def drain_until(conn, queue, member: str, timeout: float = 1.0):
    """指定 member のシグナルが出るまでキューを消費・受信する。

    見つかったシグナルはキューから取り除いて返す（他の未消費シグナルは
    キューに残る）。Pitfall 4 のとおり、キューが空でも即座に諦めず、
    タイムアウトまで `conn.recv_messages()` で追加受信を試みる。
    """
    deadline = time.monotonic() + timeout
    while True:
        for sig in queue:
            if sig.header.fields.get(HeaderFields.member) == member:
                queue.remove(sig)
                return sig
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        try:
            conn.recv_messages(timeout=remaining)
        except TimeoutError:
            break
    raise TimeoutError(f"signal {member} did not arrive within {timeout}s")


def drain_all(
    conn, queue, settle: float = 0.1, hard_timeout: float = 5.0
) -> Dict[Optional[str], list]:
    """settle 秒のあいだ追加到着を待ってから、その時点のキュー内容を member
    ごとに分類して返す。

    Pitfall 4（ForwardKey の非同期到着）を取りこぼさないよう、直近の受信から
    settle 秒静かになるまで `conn.recv_messages()` を繰り返す。キューの中身は
    消費しない（非破壊）。呼び出し側で1つの打鍵に対応する検証が済んだら、
    次の打鍵に備えて明示的に `queue.clear()` すること。

    WR-02: `settle` は受信のたびに先送りされる相対締切のため、シグナルが
    途切れず届き続けると理論上無期限にブロックし得る。`hard_timeout` は
    それとは独立の絶対上限で、これを超えたら未消費のシグナルが残っていても
    必ず打ち切る（pytest.ini にグローバルタイムアウト設定が無いため、ここで
    絶対上限を持たないとハング時にSIGKILL経由で孤児プロセス化しうる）。
    """
    start = time.monotonic()
    hard_deadline = start + hard_timeout
    deadline = min(start + settle, hard_deadline)
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        try:
            conn.recv_messages(timeout=remaining)
            deadline = min(time.monotonic() + settle, hard_deadline)
        except TimeoutError:
            break

    classified: Dict[Optional[str], list] = {}
    for sig in queue:
        member = sig.header.fields.get(HeaderFields.member)
        classified.setdefault(member, []).append(sig)
    return classified


def assert_no_signal(conn, queue, member: str, settle: float = 0.1) -> None:
    """settle 秒待って指定 member が来ていないことを主張する。

    D-47 の核心（Ctrl-J 直後に `CommitString` が出ない＝遅延コミット）の
    検証に使う。
    """
    classified = drain_all(conn, queue, settle=settle)
    assert not classified.get(member), (
        f"{member} は届かないはずなのに届いた: {classified[member]}"
    )


def candidates_from_client_side_ui(sig) -> Tuple[List[str], int]:
    """UpdateClientSideUI のボディから候補文字列のリストと選択位置を取り出す。

    ボディ型は "a(si)ia(si)a(si)a(ss)iibb"（fcitx5本体 dbusfrontend.cpp より）:
    preedit, preeditカーソル, auxUp, auxDown, candidates(label,text), 選択位置,
    layoutHint, hasPrev, hasNext の順。D-48（確定表示状態では候補0件）/
    D-49（候補列の先頭・順序）の観測点。
    """
    body = sig.body
    raw_candidates = body[4]
    cursor_index = body[5]
    texts = [text for _label, text in raw_candidates]
    return texts, cursor_index


def measure_ctrl_j_latency(conn, addr: DBusAddress, queue) -> float:
    """Ctrl-J の ProcessKeyEvent 送信から UpdateFormattedPreedit 受信までの
    経過ミリ秒を返す。

    計測区間は 02-CONTEXT.md Claude's Discretion の指定どおり
    （`CommitString` / `UpdateClientSideUI` 受信までは遅延コミットでは
    成立しないため採用しない）。02-04 が SC2 の判定に使う。
    """
    t0 = time.perf_counter()
    process_key(conn, addr, KEYSYM["j"], state=CONTROL)
    drain_until(conn, queue, "UpdateFormattedPreedit", timeout=2.0)
    return (time.perf_counter() - t0) * 1000.0


def match_rule_for(ic_path: str) -> MatchRule:
    """InputContext1 の全シグナル型を1つのキューで拾う MatchRule を作る
    （Pattern 3: member を指定しない = interface + path 一致で全シグナル型を拾う）。
    """
    return MatchRule(type="signal", interface="org.fcitx.Fcitx.InputContext1", path=ic_path)
