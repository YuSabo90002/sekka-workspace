"""SIGTERM でユーザー辞書を保存する（M032 の SC5・E10・N5）: 隔離した ibus-daemon でエンジンを止めて起動し直す。

語を登録した直後（ほかの打鍵なし）に `IsolatedIBus.restart_engine()` でエンジンへ SIGTERM を送り、終わるのを
待って新しいエンジンで Sekka を選び直す。同じ読みを変換すると、登録した語が第1候補になる。エンジンが
SIGTERM を扱わなければ、ユーザー辞書は保存されずに終わり、第1候補はマスター辞書の語のまま（このテストは落ちる）。

比べる値は登録した語そのもの（「石火」）で、登録の前の第1候補がマスター辞書の「赤化」であることも先に確かめる。
ログ（エンジンを含む daemon のログ）には SIGTERM を受けた種類だけが出て、打鍵・読み・語は出ない（N5）。
"""

from __future__ import annotations

from typing import Optional

import pytest

from ibus_helpers import CONTROL_MASK, KEYVAL_RETURN, IBusSession, keycode_of

pytestmark = pytest.mark.e2e_ibus

# 登録の E2E（`test_word_registration.py`）と同じ見出し。せっか の第1候補はマスター辞書では「赤化」。
_SIGTERM_DICT_SKK = """;; M032 の SIGTERM の E2E 専用。
せっか /赤化/
せき /石/席/
か /火/
"""

# ログに出てはならない中身（打ったローマ字、読み・語・プロンプト）。
_SECRETS = ["Seki", "せっか", "せき", "赤化", "石火", "登録"]


def _打つ(session: IBusSession, keyval: int, state: int = 0, keycode: Optional[int] = None) -> bool:
    """記録を空にしてから1キーの押しと離しを送り、押しの返答を返す。"""
    session.clear_events()
    pressed, _released = session.tap(keyval, keycode if keycode is not None else keycode_of(keyval), state)
    return pressed


def _ctrl(session: IBusSession, letter: str) -> bool:
    """Ctrl と英小文字1つを打つ。"""
    return _打つ(session, ord(letter), CONTROL_MASK)


def _文字列を打つ(session: IBusSession, text: str) -> None:
    """記録を空にしてから英字を1文字ずつ打つ。どの押しも食べられる。"""
    session.clear_events()
    replies = session.type_text(text)
    assert all(replies), f"{text} の打鍵がすべて食べられていない: {replies}"


def _語(session: IBusSession) -> str:
    """最後に届いたプリエディットの文。"""
    preedits = [e for e in session.events if e[0] == "preedit"]
    assert preedits, f"プリエディットが届いていない: {session.events}"
    return preedits[-1][1]


def _確定(session: IBusSession) -> list:
    return [e[1] for e in session.events if e[0] == "commit"]


def _第1候補(session: IBusSession, romaji: str) -> str:
    """`romaji` を打って Ctrl-J を押し、第1候補（プリエディット）を返す。"""
    _文字列を打つ(session, romaji)
    assert _ctrl(session, "j")
    return _語(session)


@pytest.mark.parametrize("repeat_sigterm", [False, True], ids=["1回", "終わるまで送り続ける"])
def test_語を登録した直後にSIGTERMで再起動しても登録した語が第1候補になる(ibus_env_factory, dict_from_skk, repeat_sigterm):
    """打鍵列: `S e k k a C-j C-r S e k i C-j K a C-j Enter`、すぐに SIGTERM で再起動、`S e k k a C-j`。

    保存している間に次の SIGTERM が来ても、保存は途中で切れない。
    """
    iso = ibus_env_factory(dict_from_skk("sigterm", _SIGTERM_DICT_SKK))
    s = iso.session

    # 登録の前の第1候補はマスター辞書の語。
    assert _第1候補(s, "Sekka") == "赤化"
    assert _ctrl(s, "r")
    _文字列を打つ(s, "Seki")
    assert _ctrl(s, "j")
    _文字列を打つ(s, "Ka")
    assert _ctrl(s, "j")
    assert _語(s) == "石火"
    assert _打つ(s, KEYVAL_RETURN) is True
    assert _確定(s) == ["石火"]

    # 登録の直後、ほかの打鍵なしに SIGTERM で止めて起動し直す（終わらなければ restart_engine が失敗にする）。
    before = iso.engine_pids()
    iso.restart_engine(repeat_sigterm=repeat_sigterm)
    after = iso.engine_pids()
    assert len(after) == 1 and set(after).isdisjoint(before), f"エンジンが入れ替わっていない: 前 {before}、後 {after}"

    # 新しいエンジンは保存されたユーザー辞書を読み、登録した語が第1候補になる。
    assert _第1候補(iso.session, "Sekka") == "石火"

    log = iso.session.daemon_log.read_text(encoding="utf-8", errors="replace")
    # この行は保存が終わった後に出る。
    assert "received SIGTERM; exiting" in log, "エンジンが SIGTERM を受けて保存を終えたことがログに無い"
    assert "failed to save the user dictionary" not in log
    leaked = [x for x in _SECRETS if x in log]
    assert leaked == [], f"ログに入力の中身が出ている: {leaked}"
