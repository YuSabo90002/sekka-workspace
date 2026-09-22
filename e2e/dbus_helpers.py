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


def send_text(conn, addr: DBusAddress, text: str) -> List[bool]:
    """文字列の各文字を process_key で順に送る。各キーの handled 真偽値のリストを返す。"""
    return [process_key(conn, addr, KEYSYM.get(ch, ord(ch))) for ch in text]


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
