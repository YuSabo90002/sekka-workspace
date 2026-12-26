"""辞書の項目の削除（#9、Ctrl-X、M030 の SC1・E4）: 隔離した ibus-daemon を通った補助の文字（aux）と候補表を読む。

期待は fcitx5 版の E2E（`e2e/test_purge_candidate.py`）と `libsekka/docs/usage.md` の「消す」「辞書から消す」の
節から書いた。fcitx5 の観測点との対応: auxUp → `aux_state()`（fcitx5 の空の auxUp は、IBus では隠れた aux で
None）、候補 → `lookup_state()`、client preedit → `events` の `preedit`、CommitString → `commit`、
ForwardKey → `ProcessKeyEvent` の返答が偽（アプリへ渡す）。

打鍵列:
- `K a n j i C-j C-x Return`: 第1候補の表示中の Ctrl-X は、その候補（漢字）を消すかを aux で聞き、
  Return で消す。次の候補（感じ）が第1候補になり、アプリへは何も出ない。aux には「消した」が残る。
- 続けて `C-j`（選び直し）: 候補表に 漢字 は無い。
- `C-x s`: 2番目のラベルの候補（幹事）を消すかを聞く。`Escape` でやめると、候補表はそのままで 幹事 も残る。
- 同じセッションでもう一度 `Kanji` + Ctrl-J: 消した 漢字 は第1候補に戻らない。

fcitx5 版の「fcitx5 を止めて起こし直しても戻らない」は写さない（e2e-ibus のハーネスはテストごとに HOME を
作り直し、同じ HOME での起こし直しを持たない）。消した語が同じセッションの候補から消えることを確かめる。

E4（held-out）: 送り仮名付きの 感じ（辞書の `かんj /感/`）の Ctrl-X のプロンプトの文全体が、fcitx5 版と同じ
`削除 感じ（かん*）を辞書から消す？（Enter: 消す／Esc: やめる）` と1文字も違わない（libsekka の UTF-8 を
そのまま IBusText にする）。

各テストの終わりに、エンジンを含む daemon のログに打鍵・候補・プロンプト・確定の文が無いこと（N1）と、
プロンプトとガイドが `commit` に入らないこと（N5）を確かめる。
"""

from __future__ import annotations

from typing import List, Optional

import pytest

from ibus_helpers import (
    CONTROL_MASK,
    KEYVAL_ESCAPE,
    KEYVAL_RETURN,
    IBusSession,
    LookupTable,
)

pytestmark = pytest.mark.e2e_ibus

# fcitx5 版の `purge_dict_db` と同じ見出し。
_PURGE_DICT_SKK = """;; #9 の削除 E2E 専用。
かんじ /漢字/感じ/幹事/
"""

# E4 の送り仮名付きの見出し（libsekka の単体テストと同じ `かんj /感/`）。
_OKURI_DICT_SKK = """;; #9 の削除 E2E 専用（送り仮名付き）。
かんj /感/
"""

_消すかを聞く = "を辞書から消す？（Enter: 消す／Esc: やめる）"
_キーを聞く = "削除 消す候補のキーを押す（Esc: やめる）"
#: E4 の期待の文（fcitx5 版の Ctrl-X の文の形）。
_送り仮名の問い = "削除 感じ（かん*）を辞書から消す？（Enter: 消す／Esc: やめる）"

# ログに出てはならない中身（打ったローマ字、候補・プロンプト・確定の文）。
_SECRETS = ["Kanji", "kanJi", "漢字", "感じ", "幹事", "かんじ", "辞書から消", "消す候補"]


class _観測:
    """1つの操作（1つ以上の打鍵）の後に見えているもの。"""

    def __init__(self, s: IBusSession, ev0: int, handled: List[bool]) -> None:
        events = s.events[ev0:]
        self.handled = handled
        self.commits = [e[1] for e in events if e[0] == "commit"]
        preedits = [e for e in events if e[0] == "preedit"]
        self.preedit: Optional[str] = preedits[-1][1] if preedits else None
        self.lookup: Optional[LookupTable] = s.lookup_state()
        self.aux: Optional[str] = s.aux_state()


def _aux_arrived(s: IBusSession, ui0: int) -> bool:
    return s.wait_until(lambda x: any(e[0] == "aux" for e in x.ui_events[ui0:]))


def _押す(s: IBusSession, keyval: int, state: int = 0, *, view: bool = True) -> _観測:
    """1キーを押して離す。`view` が真なら表示（最後に送る aux）が届くまで待ち、偽なら 0.3 秒受け取る。"""
    ev0, ui0 = len(s.events), len(s.ui_events)
    handled = s.key(keyval, state)
    if view:
        assert _aux_arrived(s, ui0), f"表示が届かない: {s.ui_events[ui0:]}"
    else:
        s.wait_for(0.3)
    return _観測(s, ev0, [handled])


def _打つ(s: IBusSession, text: str) -> _観測:
    """英字の列を1文字ずつ打ち（全部 handled）、全体の観測を返す。"""
    ev0 = len(s.events)
    handled = []
    for ch in text:
        obs = _押す(s, ord(ch))
        handled += obs.handled
    assert handled == [True] * len(text), f"{text} の打鍵が処理されなかった: {handled}"
    return _観測(s, ev0, handled)


def _ctrl(s: IBusSession, letter: str, *, view: bool = True) -> _観測:
    return _押す(s, ord(letter), CONTROL_MASK, view=view)


def _何も出ない(obs: _観測, what: str) -> None:
    """確定もキーの素通しも無い。"""
    assert obs.commits == [], f"{what}: 確定してはいけない: {obs.commits}"
    assert obs.handled == [True], f"{what}: キーをアプリへ渡してはいけない"


def _ログに中身が無くプロンプトを確定しない(s: IBusSession) -> None:
    """N1: daemon のログに中身が無い。N5: プロンプトとガイドの文が commit に入らない。"""
    log = s.daemon_log.read_text(encoding="utf-8", errors="replace")
    leaked = [x for x in _SECRETS if x in log]
    assert leaked == [], f"ログに打鍵か候補かプロンプトの中身が出ている: {leaked}"
    commits = [e[1] for e in s.events if e[0] == "commit"]
    for text in commits:
        assert "削除 " not in text, f"プロンプトが確定した: {commits}"
    assert s.leaked_guides() == [], f"ガイドが確定した: {s.leaked_guides()}"


@pytest.fixture()
def purge_session(dict_from_skk, ibus_sekka_factory) -> IBusSession:
    return ibus_sekka_factory(dict_from_skk("purge", _PURGE_DICT_SKK))


def test_CtrlXで第1候補と候補表の語を消し同じセッションの候補に戻らない(purge_session):
    """#9: 第1候補の表示中は Ctrl-X で聞いて Return で消し、候補表では Ctrl-X とラベルのキーで聞いて
    Escape でやめる。プロンプトが出ている間は、ガイドでなくプロンプトが aux に出る。"""
    s = purge_session
    obs = _打つ(s, "Kanji")
    # 打っている間はガイドが aux に出る（プロンプトが無いとき）。
    assert obs.aux == "漢字", f"前提: 打っている途中のガイド: {obs.aux!r}"
    obs = _ctrl(s, "j")
    assert obs.handled == [True]
    assert obs.preedit == "漢字", f"実測: {obs.preedit!r}"

    obs = _ctrl(s, "x")
    _何も出ない(obs, "C-x")
    assert obs.aux == "削除 漢字（かんじ）" + _消すかを聞く, f"実測: {obs.aux!r}"
    assert obs.lookup is None, f"第1候補の表示中に候補表が出た: {obs.lookup}"

    obs = _押す(s, KEYVAL_RETURN)
    _何も出ない(obs, "Return")
    assert obs.preedit == "感じ", f"実測: {obs.preedit!r}"
    assert obs.aux == "削除 漢字（かんじ）を辞書から消した", f"実測: {obs.aux!r}"

    obs = _ctrl(s, "j")
    _何も出ない(obs, "選び直しの C-j")
    assert obs.lookup is not None, "選び直しの候補表が出ない"
    candidates = obs.lookup.candidates
    assert candidates[:2] == ("感じ", "幹事"), f"実測: {candidates}"
    assert "漢字" not in candidates, f"実測: {candidates}"
    assert obs.aux is None, f"次のキーで「消した」は消える。実測: {obs.aux!r}"

    obs = _ctrl(s, "x")
    _何も出ない(obs, "候補表の C-x")
    assert obs.aux == _キーを聞く, f"実測: {obs.aux!r}"
    assert obs.lookup is not None and obs.lookup.candidates == candidates, "C-x の後も候補表はそのまま"

    obs = _押す(s, ord("s"))
    _何も出ない(obs, "C-x s")
    assert obs.aux == "削除 幹事（かんじ）" + _消すかを聞く, f"実測: {obs.aux!r}"

    obs = _押す(s, KEYVAL_ESCAPE)
    _何も出ない(obs, "Escape")
    assert obs.aux is None, f"実測: {obs.aux!r}"
    assert obs.lookup is not None and obs.lookup.candidates == candidates, "Escape でやめると候補表はそのまま"

    # 候補表の Return は選んでいる候補を確定して改行を渡す（いつもどおり）。
    obs = _押す(s, KEYVAL_RETURN)
    assert obs.commits == ["感じ"], f"実測: {obs.commits}"
    assert obs.handled == [False], "Return はアプリへ渡す"
    assert obs.lookup is None

    # 同じセッションでもう一度変換しても 漢字 は戻らず、幹事 は残っている。
    _打つ(s, "Kanji")
    obs = _ctrl(s, "j")
    assert obs.preedit == "感じ", f"実測: {obs.preedit!r}"
    obs = _ctrl(s, "j")
    assert obs.lookup is not None
    assert "漢字" not in obs.lookup.candidates and "幹事" in obs.lookup.candidates, obs.lookup

    _ログに中身が無くプロンプトを確定しない(s)


def test_辞書の語でない候補のCtrlXは消せないと出て次のキーで消える(purge_session):
    """`Kanji` Ctrl-J Ctrl-U の かんじ は辞書の語でない。"""
    s = purge_session
    _打つ(s, "Kanji")
    _ctrl(s, "j")
    obs = _ctrl(s, "u")
    assert obs.preedit == "かんじ", f"実測: {obs.preedit!r}"

    obs = _ctrl(s, "x")
    _何も出ない(obs, "C-x")
    assert obs.aux == "削除 かんじは辞書の語ではないので消せない", f"実測: {obs.aux!r}"
    assert obs.preedit in (None, "かんじ"), f"表示は変わらない: {obs.preedit!r}"

    # 次のキー（Esc は表示中の語を確定してアプリへ渡す）で知らせは消える。
    obs = _押す(s, KEYVAL_ESCAPE)
    assert obs.commits == ["かんじ"], f"実測: {obs.commits}"
    assert obs.aux is None, f"実測: {obs.aux!r}"

    _ログに中身が無くプロンプトを確定しない(s)


def test_ローマ字を打っている途中のCtrlXはこれまでどおり確定してアプリへ渡す(purge_session):
    s = purge_session
    _打つ(s, "Kanji")
    obs = _ctrl(s, "x")
    assert obs.commits == ["Kanji"], f"打ったローマ字をそのまま確定する: {obs.commits}"
    assert obs.handled == [False], "Ctrl-X はアプリへ渡す"
    assert obs.preedit in (None, ""), f"実測: {obs.preedit!r}"
    assert obs.aux is None, f"プロンプトは出ない: {obs.aux!r}"

    _ログに中身が無くプロンプトを確定しない(s)


def test_何も変換していないときのCtrlXはアプリへ渡し何も出さない(purge_session):
    s = purge_session
    obs = _ctrl(s, "x", view=False)
    assert obs.handled == [False], "Ctrl-X はアプリへ渡す"
    assert obs.commits == []
    assert obs.aux is None and obs.lookup is None

    _ログに中身が無くプロンプトを確定しない(s)


def test_E4_送り仮名付きの感じのCtrlXのプロンプトはfcitx5版と1文字も違わない(
    dict_from_skk, ibus_sekka_factory
):
    """E4: 候補・ラベル・プロンプトの文は libsekka の返す UTF-8 をそのまま IBusText にする。"""
    s = ibus_sekka_factory(dict_from_skk("purge-okuri", _OKURI_DICT_SKK))
    _打つ(s, "kanJi")
    obs = _ctrl(s, "j")
    assert obs.preedit == "感じ", f"実測: {obs.preedit!r}"

    obs = _ctrl(s, "x")
    _何も出ない(obs, "C-x")
    assert obs.aux == _送り仮名の問い, f"実測: {obs.aux!r}"
    # 全角の括弧・疑問符・斜線と、半角の `*`・`:` がそのまま（コードポイントで比べる）。
    assert [hex(ord(c)) for c in obs.aux] == [hex(ord(c)) for c in "削除 感じ（かん*）を辞書から消す？（Enter: 消す／Esc: やめる）"]
    for ch in ("\uff08", "\uff09", "\uff1f", "\uff0f", "*", ":"):
        assert ch in obs.aux, f"{ch!r} が無い: {obs.aux!r}"

    # Esc でやめると何も消さず、第1候補の表示に戻る。
    obs = _押す(s, KEYVAL_ESCAPE)
    _何も出ない(obs, "Escape")
    assert obs.aux != _送り仮名の問い

    _ログに中身が無くプロンプトを確定しない(s)
