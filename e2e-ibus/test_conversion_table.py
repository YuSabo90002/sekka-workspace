"""SC1・E1・N2: `libsekka/docs/usage.md` の打鍵表の行と `KAnji`（Shift の押しすぎ）と、第1候補の表示中の Enter での確定。

期待は fcitx5 版の E2E（`e2e/test_uppercase_patterns.py`・`e2e/test_uppercase_rescue.py`）と
同じ辞書の素材（`e2e/fixtures/uppercase-rescue-dict.skk`）での結果に合わせる。
"""

import pytest

from ibus_helpers import CONTROL_MASK, KEYVAL_RETURN, RELEASE_MASK, keycode_of

pytestmark = pytest.mark.e2e_ibus

# 打鍵表の変換の5行（打つローマ字、Ctrl-J の後のプリエディット）。
CONVERSION_TABLE = [
    ("kanji", "かんじ"),
    ("Kanji", "漢字"),
    ("kanJi", "感じ"),
    ("OkonaU", "行う"),
    ("KAnji", "漢字"),
]

# ログに出てはならない中身（打ったローマ字と、変換・確定した語）。
_SECRETS = ["kanji", "Kanji", "kanJi", "OkonaU", "KAnji", "かんじ", "漢字", "感じ", "行う"]


def _press_ctrl_j(session):
    return session.tap(ord("j"), keycode_of(ord("j")), CONTROL_MASK)


def _last_preedit(events):
    preedits = [e for e in events if e[0] == "preedit"]
    assert preedits, f"プリエディットが届いていない: {events}"
    return preedits[-1]


def _assert_log_has_no_content(session):
    """N2: エンジンを含む daemon のログに、打鍵・プリエディット・確定の中身が無い。"""
    log = session.daemon_log.read_text(encoding="utf-8", errors="replace")
    leaked = [s for s in _SECRETS if s in log]
    assert leaked == [], f"ログに打鍵か変換の中身が出ている: {leaked}"


@pytest.mark.parametrize(("romaji", "expected"), CONVERSION_TABLE)
def test_打鍵表の各行がCtrlJでfcitx5版と同じプリエディットになる(ibus_sekka, romaji, expected):
    replies = ibus_sekka.type_text(romaji)
    assert replies == [True] * len(romaji)

    ibus_sekka.clear_events()
    pressed, released = _press_ctrl_j(ibus_sekka)
    assert pressed is True
    assert released is False
    text, _cursor, visible = _last_preedit(ibus_sekka.events)[1:]
    assert (text, visible) == (expected, True)
    assert [e for e in ibus_sekka.events if e[0] == "commit"] == []

    _assert_log_has_no_content(ibus_sekka)


def test_第1候補の表示中のEnterは確定を返答Falseより先に届けてEnterをアプリへ渡す(ibus_sekka):
    ibus_sekka.type_text("Kanji")
    _press_ctrl_j(ibus_sekka)
    assert _last_preedit(ibus_sekka.events)[1] == "漢字"

    ibus_sekka.clear_events()
    pressed = ibus_sekka.process_key(KEYVAL_RETURN, keycode_of(KEYVAL_RETURN), 0)
    # 返答 False: Enter 自体はアプリへ渡る（fcitx5 版と同じく改行が入る）。
    assert pressed is False
    events = ibus_sekka.events
    assert [e for e in events if e[0] == "commit"] == [("commit", "漢字")], events
    # E1: 確定の文字が改行（アプリへ渡る Enter）より先に届く。
    assert events.index(("commit", "漢字")) < events.index(("reply", False)), events
    text, _cursor, visible = _last_preedit(events)[1:]
    assert (text, visible) == ("", False)

    ibus_sekka.clear_events()
    released = ibus_sekka.process_key(KEYVAL_RETURN, keycode_of(KEYVAL_RETURN), RELEASE_MASK)
    assert released is False
    assert [e for e in ibus_sekka.events if e[0] == "commit"] == []

    _assert_log_has_no_content(ibus_sekka)
