"""リアルタイムガイド（M030、SC2・E5・E6）: 隔離した ibus-daemon を通った補助の文字（aux）を読む。

期待は fcitx5 版の E2E（`e2e/test_realtime_guide.py`）から、SC2 に当たるものを同じ期待で写した。
ガイドに窓は無く、ローマ字を打てば Ctrl-J を押す前から、Ctrl-J で出る第1候補を `[` `]` で包んだ文が
aux に出る。子音を打ちかけている間は直前のガイドを保ち、打たずに約 0.4 秒たつと、いま Ctrl-J を
押したら出るもの（英字のままなら何も出さない）に、エンジンの時計が打鍵なしで切り替える。
単語登録（Ctrl-R）に入るテストは写さない（M031）。

E5: 子音で止まってから打鍵なしで切り替わるまでの経過は、t0 を打鍵の送信の前に取り、
`0.35 ≤ 経過 ≤ 1.0` 秒で判定する。各回の経過を `[GUIDE-E5] elapsed=<秒>` の1行で標準出力に出す
（`-rA` で CI のログに残る）。

E6: 子音 `th` で止まると、時計は辞書の `θ` を `[θ]` で出す（E5 のテストで確かめる）。その時計が
鳴る前に確定・取消・reset・次の打鍵・フォーカスの喪失があったときは、操作の後 1 秒を超えて待っても
`[θ]` が届かない（古い settled のガイドで上書きしない）ことで判定する。フォーカスの喪失は
FocusOut → FocusIn の後で待って判定する（FocusOut の直後だけを見ると、大域のエンジンでは
fake context に捨てられて必ず通るため）。daemon が FocusOut で自分で送る空の Update は
エンジン由来と区別しない。

各テストの終わりに、エンジンを含む daemon のログに、打ったローマ字とガイドの文が無いこと（N1）も
確かめる。
"""

import re
import time
from typing import List, Optional

import pytest
from jeepney import DBusAddress, new_method_call

from ibus_helpers import (
    CONTROL_MASK,
    KEYVAL_BACKSPACE,
    KEYVAL_ESCAPE,
    KEYVAL_RETURN,
    RELEASE_MASK,
    IBusSession,
    keycode_of,
)

pytestmark = pytest.mark.e2e_ibus

# リアルタイムガイドの E2E 専用の辞書（fcitx5 版の `guide_dict_db` と同じ見出し）。
# `th` は子音を打ちかけて止まったときに、いま Ctrl-J を押したら出るもの（θ）が出ることを見る。
_DICT_SKK = """;; リアルタイムガイド E2E 専用。
にほんご /日本語/
えいご /英語/
th /θ/
"""

#: E5 の判定の幅（秒）。t0 は打鍵の送信の前。上限を黙って広げない。
E5_MIN = 0.35
E5_MAX = 1.0
#: 時計が鳴るのを待つ上限（秒、t0 から）。E5_MAX より長くして、遅れて来たときに経過を出せるようにする。
_TIMER_WAIT = 2.0
#: E6 の「届かないこと」を見る長さ（秒）。操作の後 1 秒を超えて待つ。
E6_WAIT = 1.2
#: E6 の操作を、時計が鳴るより前に送れたことの確かめ（秒、t0 から）。
_E6_OP_DEADLINE = 0.3

#: 子音 `th` で止まったときに時計が出すガイド。
_SETTLED_TH = "[θ]"

# ログに出てはならない中身（打ったローマ字と、ガイド・確定の語）。
_SECRETS = ["Nihongo", "nihongo", "Eigo", "日本語", "英語", "にほんご", "θ"]

_ENGINE_BUS_NAME = "org.freedesktop.IBus.Sekka"
_ENGINE_ROOT = "/org/freedesktop/IBus/Engine"


@pytest.fixture()
def guide_session(dict_from_skk, ibus_sekka_factory) -> IBusSession:
    """`_DICT_SKK` の辞書でエンジン Sekka を選んだ IBusSession。"""
    return ibus_sekka_factory(dict_from_skk("realtime-guide", _DICT_SKK))


# --- 補助 ----------------------------------------------------------------------


def _aux_texts(s: IBusSession, start: int) -> List[str]:
    """`ui_events[start:]` の UpdateAuxiliaryText の本文を、届いた順に返す。"""
    return [e[1] for e in s.ui_events[start:] if e[0] == "aux"]


def _aux_arrived(s: IBusSession, start: int, timeout: float = 3.0) -> bool:
    """`start` より後に UpdateAuxiliaryText が1つ以上届くまで待つ。"""
    return s.wait_until(lambda x: len(_aux_texts(x, start)) > 0, timeout=timeout)


def _押す(s: IBusSession, keyval: int, state: int = 0):
    """表示を送るキーを1つ打ち、`(押しの返答, 今見えている aux)` を返す。"""
    start = len(s.ui_events)
    handled = s.key(keyval, state)
    assert _aux_arrived(s, start), f"UpdateAuxiliaryText が届かない: {s.ui_events[start:]}"
    return handled, s.aux_state()


def _打つ(s: IBusSession, text: str) -> Optional[str]:
    """英字の列を打ち（全部 handled）、最後の打鍵の後に今見えている aux を返す。"""
    aux = None
    for ch in text:
        handled, aux = _押す(s, ord(ch))
        assert handled is True, f"{text} の {ch!r} が処理されなかった"
    return aux


def _commits(s: IBusSession) -> List[str]:
    return [e[1] for e in s.events if e[0] == "commit"]


def _子音を押して止まる(s: IBusSession, ch: str):
    """t0 を取ってから子音 `ch` の押しを送り、その表示が届いたら離しを送る。

    `(t0, 押しの直後に見えている aux, 時計の表示を数え始める ui_events の位置)` を返す。
    """
    keyval = ord(ch)
    start = len(s.ui_events)
    t0 = time.monotonic()
    assert s.process_key(keyval, keycode_of(keyval), 0) is True
    assert _aux_arrived(s, start), f"{ch!r} の表示が届かない: {s.ui_events[start:]}"
    after_press = s.aux_state()
    s.process_key(keyval, keycode_of(keyval), RELEASE_MASK)
    return t0, after_press, len(s.ui_events)


def _打鍵なしで変わるまで待つ(s: IBusSession, t0: float, start: int):
    """打鍵なしで UpdateAuxiliaryText が届くまで待ち、`(t0 からの秒, その本文と見え方)` を返す。

    `_TIMER_WAIT` 秒（t0 から）までに届かなければ `(None, None)`。
    """
    remaining = max(0.0, t0 + _TIMER_WAIT - time.monotonic())
    if not _aux_arrived(s, start, timeout=remaining):
        return None, None
    elapsed = time.monotonic() - t0
    return elapsed, s.aux_state()


def _ログに中身が無い(s: IBusSession) -> None:
    """N1: エンジンを含む daemon のログに、打鍵・ガイド・確定の中身が無い。"""
    log = s.daemon_log.read_text(encoding="utf-8", errors="replace")
    leaked = [secret for secret in _SECRETS if secret in log]
    assert leaked == [], f"ログに打鍵かガイドの中身が出ている: {leaked}"
    assert "panic" not in log, f"エンジンがパニックを捕捉した:\n{log}"


def _θが届かない(s: IBusSession, start: int, what: str) -> None:
    """E6: `start` より後の aux に `[θ]` が無く、今見えている aux も `[θ]` でない。"""
    texts = _aux_texts(s, start)
    assert _SETTLED_TH not in texts, f"{what}の後に古い settled のガイドが届いた: {texts}"
    assert s.aux_state() != _SETTLED_TH, f"{what}の後に古いガイドが見えている: {s.ui_events[start:]}"


def _engine_nodes(s: IBusSession) -> List[str]:
    """エンジンのプロセスに `/org/freedesktop/IBus/Engine` の下のノードを聞く（答えればプロセスは生きている）。"""
    addr = DBusAddress(_ENGINE_ROOT, bus_name=_ENGINE_BUS_NAME, interface="org.freedesktop.DBus.Introspectable")
    # IBusSession の接続をそのまま使う（同じ隔離した IBus のバスの上で、エンジンに直に聞く）。
    reply = s._conn.send_and_get_reply(new_method_call(addr, "Introspect"), timeout=5.0)
    return re.findall(r'<node name="([^"]+)"', reply.body[0])


# --- SC2: Ctrl-J を押す前から出る・第1候補と選び直しの間は出ない -----------------------


def test_CtrlJを押す前からauxに日本語のガイドが出る(guide_session):
    """打鍵列: `N i h o n g o` `Ctrl-J` `E i g o`。

    `Nihongo` で aux は `[日本語]`。Ctrl-J（第1候補の表示中）で aux は消える。続けて `Eigo` と打つと
    「日本語」が1回確定して、aux は `[英語]`。
    """
    s = guide_session
    assert _打つ(s, "Nihongo") == "[日本語]"

    handled, aux = _押す(s, ord("j"), CONTROL_MASK)
    assert handled is True
    assert aux is None, f"第1候補の表示中に aux が出ている: {aux!r}"
    preedits = [e for e in s.events if e[0] == "preedit"]
    assert preedits[-1][1] == "日本語", preedits[-1]

    s.clear_events()
    assert _打つ(s, "Eigo") == "[英語]"
    assert _commits(s) == ["日本語"]
    _ログに中身が無い(s)


def test_全小文字ではひらがなのガイドが出る(guide_session):
    """打鍵列: `n i h o n g o`。全小文字の入力はひらがなが第1候補なので `[にほんご]`。"""
    s = guide_session
    assert _打つ(s, "nihongo") == "[にほんご]"
    _ログに中身が無い(s)


def test_第1候補の表示中と選び直し中はガイドが出ない(guide_session):
    """打鍵列: `N i h o n g o` `Ctrl-J` `Ctrl-J` `Enter` `E i g o`。"""
    s = guide_session
    assert _打つ(s, "Nihongo") == "[日本語]"

    handled, aux = _押す(s, ord("j"), CONTROL_MASK)
    assert handled is True
    assert aux is None, f"第1候補の表示中に出ている: {aux!r}"

    handled, aux = _押す(s, ord("j"), CONTROL_MASK)
    assert handled is True
    assert s.lookup_state() is not None, f"選び直しの候補表が出ていない: {s.ui_events}"
    assert aux is None, f"選び直し中に出ている: {aux!r}"

    # Enter は選んだ候補を確定する（キーをアプリへ渡すかは ibus-sekka の既存の振る舞いのまま）。
    s.clear_events()
    _押す(s, KEYVAL_RETURN)
    assert _commits(s) == ["日本語"]

    assert _打つ(s, "Eigo") == "[英語]"
    _ログに中身が無い(s)


# --- SC2: 子音の打ちかけでは直前のガイドを保つ ------------------------------------------


def test_子音を打ちかけている間は直前のガイドを保つ(guide_session):
    """打鍵列: `n i h o n g o` `BackSpace` `o`。

    子音を打ちかけた打鍵（`h`・`g`）では直前のガイドが残る: `[ん]` `[に]` `[に]` `[にほ]` `[にほん]`
    `[にほん]` `[にほんご]`。BackSpace で `nihong` に戻ると `[にほん]`、`o` で `[にほんご]` に戻る。
    """
    s = guide_session
    expected = ["[ん]", "[に]", "[に]", "[にほ]", "[にほん]", "[にほん]", "[にほんご]"]
    actual = []
    for ch in "nihongo":
        handled, aux = _押す(s, ord(ch))
        assert handled is True
        actual.append(aux)
    assert actual == expected

    handled, aux = _押す(s, KEYVAL_BACKSPACE)
    assert handled is True
    assert aux == "[にほん]", f"BackSpace の後の aux: {aux!r}"

    handled, aux = _押す(s, ord("o"))
    assert handled is True
    assert aux == "[にほんご]"
    _ログに中身が無い(s)


# --- SC2・E5: 子音で止まると打鍵なしで切り替わる ------------------------------------------


def test_子音で止まると打鍵なしで英字のままのガイドが消える(guide_session):
    """打鍵列: `n i h o n g o h`（打鍵なしで待つ）。

    `h` の直後は `[にほんご]` が残る。打たずに待つと、いま Ctrl-J を押したら出るもの（英字のまま）に
    なるので、時計が aux を消す。経過は `0.35 ≤ 経過 ≤ 1.0` 秒（E5）。
    """
    s = guide_session
    assert _打つ(s, "nihongo") == "[にほんご]"

    t0, after_press, start = _子音を押して止まる(s, "h")
    assert after_press == "[にほんご]", f"h の直後に直前のガイドが残っていない: {after_press!r}"

    elapsed, aux = _打鍵なしで変わるまで待つ(s, t0, start)
    if elapsed is not None:
        print(f"[GUIDE-E5] elapsed={elapsed:.3f}")
    assert elapsed is not None, f"止まっても切り替わらない: {s.ui_events[start:]}"
    assert aux is None, f"止まっても消えていない: {aux!r}"
    assert E5_MIN <= elapsed <= E5_MAX, f"E5: 経過 {elapsed:.3f} 秒"
    # 時計は aux だけを送る（N3）: プリエディット・確定・候補表は打鍵なしでは届かない。
    assert [e[0] for e in s.ui_events[start:]] == ["aux"], s.ui_events[start:]
    _ログに中身が無い(s)


def test_子音で止まると打鍵なしでCtrlJの結果が出る(guide_session):
    """打鍵列: `t h`（打鍵なしで待つ）。

    `th` は子音だけなので、打っている間は何も出ない。打たずに待つと、いま Ctrl-J を押したら出るもの
    （辞書の `th` の `θ`）が `[θ]` で出る。経過は `0.35 ≤ 経過 ≤ 1.0` 秒（E5）。
    """
    s = guide_session
    assert _打つ(s, "t") is None

    s.clear_events()
    t0, after_press, start = _子音を押して止まる(s, "h")
    assert after_press is None, f"th を打った直後に出ている: {after_press!r}"

    elapsed, aux = _打鍵なしで変わるまで待つ(s, t0, start)
    if elapsed is not None:
        print(f"[GUIDE-E5] elapsed={elapsed:.3f}")
    assert elapsed is not None, f"止まっても切り替わらない: {s.ui_events[start:]}"
    assert aux == _SETTLED_TH, f"止まっても Ctrl-J の結果が出ない: {aux!r}"
    assert E5_MIN <= elapsed <= E5_MAX, f"E5: 経過 {elapsed:.3f} 秒"
    # 時計は aux だけを送る（N3）。
    s.wait_for(0.3)
    assert [e[0] for e in s.ui_events[start:]] == ["aux"], s.ui_events[start:]
    assert [e for e in s.events if e[0] in ("commit", "preedit")] == [
        ("preedit", "th", 2, True)
    ], s.events
    _ログに中身が無い(s)


# --- SC2: 止める操作でガイドが消え、その後に打てばまた出る ---------------------------------


def test_バッファがあるときのCtrlGは確定と素通しを変えずガイドを消す(guide_session):
    """打鍵列: `N i h o n g o` `Ctrl-G` `E i g o`。

    バッファがあるときの Ctrl-G は従来どおり「Nihongo」を確定してキーをアプリへ渡し、ガイドも消える。
    続けて打つとまた出る。
    """
    s = guide_session
    assert _打つ(s, "Nihongo") == "[日本語]"

    s.clear_events()
    handled, aux = _押す(s, ord("g"), CONTROL_MASK)
    assert handled is False, "Ctrl-G のキーがアプリへ渡っていない"
    assert _commits(s) == ["Nihongo"]
    assert aux is None, f"Ctrl-G の後も aux が残っている: {aux!r}"

    assert _打つ(s, "Eigo") == "[英語]"
    _ログに中身が無い(s)


def test_選び直しをCtrlGで取り消した後も打てばガイドが出る(guide_session):
    """打鍵列: `N i h o n g o` `Ctrl-J` `Ctrl-J` `Ctrl-G` `E i g o`。

    選び直し中の Ctrl-G は取り消すだけ（確定もキーの素通しもしない）。続けて打つと前の変換結果が
    確定して、aux は打ったもののガイドになる。
    """
    s = guide_session
    _打つ(s, "Nihongo")
    assert _押す(s, ord("j"), CONTROL_MASK)[0] is True
    assert _押す(s, ord("j"), CONTROL_MASK)[0] is True
    assert s.lookup_state() is not None, f"選び直しの候補表が出ていない: {s.ui_events}"

    s.clear_events()
    handled, _aux = _押す(s, ord("g"), CONTROL_MASK)
    assert handled is True
    assert _commits(s) == [], "取消なのに確定が出ている"

    assert _打つ(s, "Eigo") == "[英語]"
    assert _commits(s) == ["日本語"]
    _ログに中身が無い(s)


def test_何も無いときのCtrlJとCtrlGは素通しのまま(guide_session):
    """打鍵列: `Ctrl-J` `Ctrl-G` `N i h o n g o`。何も無いときは素通しで、続けて打てばガイドが出る。"""
    s = guide_session
    assert s.key(ord("j"), CONTROL_MASK) is False
    assert s.key(ord("g"), CONTROL_MASK) is False
    assert _commits(s) == []
    assert _打つ(s, "Nihongo") == "[日本語]"
    _ログに中身が無い(s)


def test_フォーカス喪失でガイドが消え戻ってから打てば出る(guide_session):
    """打鍵列: `N i h o n g o` `FocusOut` `FocusIn` `E i g o`。FocusOut は何も確定しない。"""
    s = guide_session
    assert _打つ(s, "Nihongo") == "[日本語]"

    s.clear_events()
    s.focus_out()
    assert _commits(s) == [], "FocusOut で確定が出ている"
    assert s.aux_state() is None, f"FocusOut の後にガイドが残っている: {s.ui_events}"
    s.focus_in()

    assert _打つ(s, "Eigo") == "[英語]"
    _ログに中身が無い(s)


def test_明示のresetでガイドが消えその後も打てば出る(guide_session):
    """打鍵列: `N i h o n g o` `Reset` `E i g o`。"""
    s = guide_session
    assert _打つ(s, "Nihongo") == "[日本語]"

    s.reset()
    assert s.aux_state() is None, f"Reset の後にガイドが残っている: {s.ui_events}"

    assert _打つ(s, "Eigo") == "[英語]"
    _ログに中身が無い(s)


# --- E6: 時計が鳴る前の操作の後に、古い settled のガイドを送らない -----------------------------


def _確定_Enter(s: IBusSession) -> None:
    s.key(KEYVAL_RETURN)


def _取消_Esc(s: IBusSession) -> None:
    s.key(KEYVAL_ESCAPE)


def _取消_CtrlG(s: IBusSession) -> None:
    s.key(ord("g"), CONTROL_MASK)


def _次の打鍵(s: IBusSession) -> None:
    s.key(ord("a"))


def _reset(s: IBusSession) -> None:
    s.reset()


@pytest.mark.parametrize(
    "what, op",
    [
        ("確定（Enter）", _確定_Enter),
        ("取消（Esc）", _取消_Esc),
        ("取消（Ctrl-G）", _取消_CtrlG),
        ("次の打鍵", _次の打鍵),
        ("reset", _reset),
    ],
)
def test_時計が鳴る前の操作の後に古いガイドが届かない(guide_session, what, op):
    """打鍵列: `t h`、約 0.4 秒より前に操作、その後 1 秒を超えて待つ（E6）。"""
    s = guide_session
    _打つ(s, "t")

    s.clear_events()
    t0, _after_press, start = _子音を押して止まる(s, "h")
    sent_at = time.monotonic() - t0
    op(s)
    assert sent_at < _E6_OP_DEADLINE, f"{what}を時計より前に送れなかった（{sent_at:.3f} 秒）"

    s.wait_for(E6_WAIT)
    _θが届かない(s, start, what)
    _ログに中身が無い(s)


def test_時計が鳴る前のフォーカスの喪失の後に古いガイドが届かない(guide_session):
    """打鍵列: `t h`、約 0.4 秒より前に FocusOut → FocusIn、その後 1 秒を超えて待つ（E6）。

    FocusIn の後で見る（FocusOut の直後は大域のエンジンの表示が fake context に捨てられる）。
    続けて打てばガイドが出る。
    """
    s = guide_session
    _打つ(s, "t")

    s.clear_events()
    t0, _after_press, start = _子音を押して止まる(s, "h")
    sent_at = time.monotonic() - t0
    # 静けさを待たずに続けて送る（`focus_out()`・`focus_in()` は 0.2 秒ずつ静けさを待つ）。
    s._call(s._ic_addr(), "FocusOut")
    s._call(s._ic_addr(), "FocusIn")
    in_at = time.monotonic() - t0
    assert sent_at < _E6_OP_DEADLINE and in_at < _E6_OP_DEADLINE, (
        f"FocusOut・FocusIn を時計より前に送れなかった（{sent_at:.3f}・{in_at:.3f} 秒）"
    )

    s.wait_for(E6_WAIT)
    _θが届かない(s, start, "フォーカスの喪失")
    assert _commits(s) == [], "FocusOut で確定が出ている"

    assert _打つ(s, "Eigo") == "[英語]"
    _ログに中身が無い(s)


def test_Destroyの後に時計が鳴ってもエンジンは落ちない(guide_session):
    """打鍵列: `t h`、約 0.4 秒より前にエンジンのオブジェクトを Destroy、その後 1 秒を超えて待つ。

    InputContext を壊しても大域のエンジンは残るので、エンジンのオブジェクトの
    `org.freedesktop.IBus.Service.Destroy` を同じ隔離した IBus のバスで直に呼ぶ。時計は何も送らず、
    エンジンのプロセスは答え続け、壊したオブジェクトは無くなる。
    """
    s = guide_session
    nodes = _engine_nodes(s)
    assert len(nodes) == 1, f"エンジンのオブジェクトが1つでない: {nodes}"
    engine = DBusAddress(
        f"{_ENGINE_ROOT}/{nodes[0]}", bus_name=_ENGINE_BUS_NAME, interface="org.freedesktop.IBus.Service"
    )
    _打つ(s, "t")

    s.clear_events()
    t0, _after_press, start = _子音を押して止まる(s, "h")
    sent_at = time.monotonic() - t0
    reply = s._conn.send_and_get_reply(new_method_call(engine, "Destroy"), timeout=5.0)
    assert sent_at < _E6_OP_DEADLINE, f"Destroy を時計より前に送れなかった（{sent_at:.3f} 秒）"
    assert reply.body == (), reply

    s.wait_for(E6_WAIT)
    assert _aux_texts(s, start) == [], f"Destroy の後に時計が送った: {s.ui_events[start:]}"
    assert _engine_nodes(s) == [], "Destroy したオブジェクトが残っている"
    _ログに中身が無い(s)
