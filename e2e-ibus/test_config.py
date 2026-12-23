"""IBus 版の設定ファイル（M031）の隔離した IBus の E2E。

いまは骨組みだけ:
- FocusIn の読み直し（E7 の土台、wave 1 の blocker (4)）: 設定ファイルを書いた直後は変換キーが
  変わらず、`focus_out`・`focus_in` の後から書いた変換キー（Ctrl+Space）が効き、Ctrl-J では
  変換しないこと。
- エンジンの再起動（`IsolatedIBus.restart_engine()`）: エンジンのプロセスが変わり、変換できること。
- 偽の通知のサーバー（wave 1 の blocker (3) のハーネスの側）: 応える・黙る・持ち主なしのどれで
  起こしても Sekka が選ばれ、打鍵がすぐ処理されること。

設定の8項目（SC2）:
- キーの6項目（`TriggerKey`・`SandS`・`StickyShiftKey`・`HintKey`・`SelectionKeys`・
  `CandidateLayout`）は、書いたとおりに効くこと（起動の前に書くか、書いた後の `focus_out`・`focus_in`）。
  `SelectionKeys` は `UpdateLookupTable` の page_size とラベル、`CandidateLayout` は orientation で見る。
- 辞書の場所2つ（`DictionaryPath`・`UserDictionaryPath`）は、書いた場所の辞書を使い、既定の場所を
  使わないこと。
- E5: 設定ファイルが無い・0 バイト・空白だけのとき、8項目すべて既定値で、知らせが出ないこと。
- E6: 受け付けない値の項目だけ既定値に戻り、ほかの項目は書いたとおり効き、知らせ（通知1つと
  次の押しの候補の上の1行）が出ること。JSON として読めないときは8項目すべて既定値で同じ知らせ。
- E7: 打っている途中に書き換えても次のフォーカスまで変わらないこと、辞書の場所2つはフォーカスの
  出入りでは変わらず、エンジンの再起動（`restart_engine()`）から変わること。

fcitx5 版の手本は `e2e/test_config_trigger_key.py`・`e2e/test_config_dictionary_path.py`・
`e2e/test_selection_keys_symbols.py`・`e2e/test_hint_narrowing.py`。fcitx5 版の `SetConfig` は、
キーの設定では `write_config` と `focus_out`・`focus_in` に、辞書の場所では `write_config` と
`restart_engine()` に写した。

辞書はテストの中で作る小さな辞書（`dict_from_skk`）。かんじ の候補は9つ（既定の1ページ7件を超える）、
かんどう・あいだ はヒント（`Kandou;aida` → 間道）を見るため、てすと は別の辞書にだけある語。
エンジンは SIGTERM・SIGINT でユーザー辞書を保存して終わる（M032 T002）。再起動をまたいで中身が残ることは
`e2e-ibus/test_sigterm_save.py` が確かめるので、ここではユーザー辞書は作られた場所で見る。

設定ファイルは隔離した `$XDG_CONFIG_HOME/ibus-sekka/config.json` にだけ書き、隔離した
`$XDG_CONFIG_HOME/fcitx5` が作られないことも確かめる（N3）。
"""

from __future__ import annotations

import pathlib
import time
from typing import Dict, List, Optional

import pytest

from conftest import config_file, write_config
from ibus_helpers import (
    _CALL_TIMEOUT,
    CONTROL_MASK,
    KEYVAL_RETURN,
    KEYVAL_SEMICOLON,
    KEYVAL_SPACE,
    RELEASE_MASK,
    SHIFT_MASK,
    IBusSession,
    LookupTable,
    keycode_of,
)

pytestmark = pytest.mark.e2e_ibus

KANJI_PREEDIT = ("preedit", "漢字", 2, True)


def _preedits(session):
    return [e for e in session.events if e[0] == "preedit"]


def _ctrl_j(session) -> bool:
    pressed, _released = session.tap(ord("j"), keycode_of(ord("j")), CONTROL_MASK)
    return pressed


def _ctrl_space(session) -> bool:
    pressed, _released = session.tap(KEYVAL_SPACE, keycode_of(KEYVAL_SPACE), CONTROL_MASK)
    return pressed


def _clear_input(session) -> None:
    """プリエディットを捨てて、次の確かめを空の状態から始める。"""
    session.reset()
    session.clear_events()


def test_設定を書いた後は次のフォーカスから変換キーが変わる(ibus_env_factory, master_dict_db):
    iso = ibus_env_factory(master_dict_db)
    session = iso.session

    write_config(iso.env, {"TriggerKey": ["Control+space"]})

    # 書いた直後、フォーカスを動かす前は Ctrl-J のまま。
    session.type_text("Kanji")
    assert _ctrl_j(session) is True
    assert _preedits(session)[-1] == KANJI_PREEDIT, f"書いた直後に Ctrl-J が効かない: {session.events}"
    _clear_input(session)

    # フォーカスを外して戻すと、Ctrl+Space で変換し、Ctrl-J では変換しない。
    session.focus_out()
    session.focus_in()
    session.clear_events()

    session.type_text("Kanji")
    _ctrl_j(session)
    assert KANJI_PREEDIT not in _preedits(session), f"読み直しの後も Ctrl-J で変換した: {session.events}"
    assert ("commit", "漢字") not in session.events
    _clear_input(session)

    session.type_text("Kanji")
    assert _ctrl_space(session) is True
    assert _preedits(session)[-1] == KANJI_PREEDIT, f"読み直しの後に Ctrl+Space で変換しない: {session.events}"


def test_エンジンを再起動するとプロセスが変わり変換できる(ibus_env_factory, master_dict_db):
    iso = ibus_env_factory(master_dict_db)
    before = iso.engine_pids()
    assert len(before) == 1

    iso.restart_engine()

    after = iso.engine_pids()
    assert len(after) == 1 and after != before, f"エンジンの pid が変わらない: 前 {before}、後 {after}"
    session = iso.session
    assert session.events == [] and session.ui_events == []
    assert session.global_engine_name() == "sekka"
    session.type_text("Kanji")
    assert _ctrl_j(session) is True
    assert _preedits(session)[-1] == KANJI_PREEDIT, f"再起動の後に変換できない: {session.events}"


@pytest.mark.parametrize("notifications", ["reply", "silent", None])
def test_通知のサーバーの形によらずSekkaが選ばれ打鍵がすぐ処理される(ibus_env_factory, master_dict_db, notifications):
    iso = ibus_env_factory(master_dict_db, notifications=notifications)
    if notifications is None:
        assert iso.notifications is None
    else:
        assert iso.notifications is not None and iso.notifications.reply is (notifications == "reply")
    session = iso.session
    assert session.global_engine_name() == "sekka"

    started = time.monotonic()
    assert all(session.type_text("Kanji"))
    assert _ctrl_j(session) is True
    elapsed = time.monotonic() - started

    assert _preedits(session)[-1] == KANJI_PREEDIT, f"変換できない: {session.events}"
    # 12 回の呼び出し（5文字と Ctrl-J の押しと離し）が、呼び出し1回の待ちの上限より十分短く終わる。
    assert elapsed < _CALL_TIMEOUT / 4, f"打鍵の処理が遅い（通知の待ちで止まっている疑い）: {elapsed:.2f} 秒"


# --- 8項目（SC2・E5・E6・E7） ----------------------------------------------------

#: このファイルの主な辞書。かんじ の候補は9つ（既定の1ページ7件を超える）、かんどう・あいだ はヒントを見る。
MAIN_DICT_SKK = """;; IBus 版の設定の E2E（e2e-ibus/test_config.py）の辞書。
かんじ /漢字/幹事/監事/感じ/寛治/莞爾/完爾/冠辞/漢時/
かんどう /感動/勘当/間道/
あいだ /間/
"""

#: `DictionaryPath` で指す別のマスター辞書。てすと はこの辞書にだけある。
OTHER_DICT_SKK = """;; IBus 版の設定の E2E（e2e-ibus/test_config.py）の、DictionaryPath で指す別の辞書。
てすと /手簀斗/
"""

#: 既定の選択キーのラベル（IBusText の本文そのまま）。
DEFAULT_LABELS = ("a. ", "s. ", "d. ", "f. ", "j. ", "k. ", "l. ")
#: IBus の向き（IBusOrientation）。
ORIENTATION_HORIZONTAL = 0
ORIENTATION_VERTICAL = 1

CONFIG_INVALID = "Sekka: 設定に誤りがあります"
USER_CANNOT_OPEN = "Sekka: ユーザー辞書を開けません"
#: 知らせの1行の頭（どの種類の知らせもこれで始まる）。
NOTICE_PREFIX = "Sekka: "

#: 通知が届くのを待つ上限（秒）。
_NOTIFY_WAIT = 5.0
#: 「通知が来ないこと」を見る長さ（秒）。
_QUIET = 0.5

#: `:`（Shift と `;` のキー。GTK と同じ keyval・keycode・state）。
_COLON = (0x3A, keycode_of(KEYVAL_SEMICOLON), SHIFT_MASK)


@pytest.fixture()
def main_dict(dict_from_skk) -> pathlib.Path:
    return dict_from_skk("config-main", MAIN_DICT_SKK)


@pytest.fixture()
def other_dict(dict_from_skk) -> pathlib.Path:
    return dict_from_skk("config-other", OTHER_DICT_SKK)


def _default_user_dict(env: Dict[str, str]) -> pathlib.Path:
    """既定のユーザー辞書（fcitx5 版と同じ `$XDG_DATA_HOME/fcitx5/sekka/user-dict.db`）。"""
    return pathlib.Path(env["XDG_DATA_HOME"]) / "fcitx5" / "sekka" / "user-dict.db"


def _custom_user_dict(env: Dict[str, str]) -> pathlib.Path:
    """`UserDictionaryPath` に書く場所（隔離した HOME の下）。"""
    return pathlib.Path(env["HOME"]) / "sekka-config-e2e" / "my-user-dict.db"


def _refocus(session: IBusSession) -> None:
    """入力を捨ててフォーカスを外して戻す（キーの設定の読み直しの時点）。"""
    session.reset()
    session.focus_out()
    session.focus_in()
    session.clear_events()


def _convert(session: IBusSession, text: str, trigger: str = "ctrl-j") -> Optional[str]:
    """`text` を打って変換キーを押し、最後のプリエディットの本文を返す。後で入力を捨てる。

    `trigger` は `"ctrl-j"` か `"ctrl-space"`。
    """
    session.clear_events()
    for ch in text:
        if ch == ":":
            session.tap(*_COLON)
        else:
            session.type_text(ch)
    if trigger == "ctrl-j":
        _ctrl_j(session)
    else:
        _ctrl_space(session)
    preedits = _preedits(session)
    result = preedits[-1][1] if preedits else None
    _clear_input(session)
    return result


def _open_table(session: IBusSession, text: str = "Kanji") -> LookupTable:
    """`text` Ctrl-J Ctrl-J で候補表を開き、見えている候補表を返す（入力は残す）。"""
    session.clear_events()
    session.type_text(text)
    assert _ctrl_j(session) is True
    assert _ctrl_j(session) is True
    assert session.wait_until(lambda s: s.lookup_state() is not None), f"候補表が開かない: {session.ui_events}"
    return session.lookup_state()


def _space_press_handled(session: IBusSession) -> bool:
    """空のプリエディットで Space を押して離し、押しの返答を返す。"""
    session.clear_events()
    pressed = session.process_key(KEYVAL_SPACE, keycode_of(KEYVAL_SPACE), 0)
    session.process_key(KEYVAL_SPACE, keycode_of(KEYVAL_SPACE), RELEASE_MASK)
    _clear_input(session)
    return pressed


def _semicolon_then_k(session: IBusSession) -> Optional[str]:
    """空のプリエディットで `;` `k` を打ち、最後のプリエディットの本文を返す。後で入力を捨てる。"""
    session.clear_events()
    session.type_text(";k")
    preedits = _preedits(session)
    result = preedits[-1][1] if preedits else None
    _clear_input(session)
    return result


def _aux_texts(session: IBusSession) -> List[str]:
    return [e[1] for e in session.ui_events if e[0] == "aux" and e[2]]


def _assert_no_notice(iso) -> None:
    """通知が来ず、候補の上の1行に知らせが出ない。"""
    time.sleep(_QUIET)
    assert iso.notifications.notifications == [], f"知らせの通知が来た: {iso.notifications.notifications}"
    session = iso.session
    session.clear_events()
    session.type_text("a")
    notices = [t for t in _aux_texts(session) if t.startswith(NOTICE_PREFIX)]
    assert notices == [], f"候補の上の1行に知らせが出た: {session.ui_events}"
    _clear_input(session)


def _assert_config_notice(iso, rejected: Optional[str]) -> None:
    """設定の誤りの通知がちょうど1つ届き、次の押しで候補の上の1行に知らせが出る。

    `rejected` が None でなければ、通知の本文にその項目の名前がある。
    """
    assert iso.notifications.wait_for_count(1, _NOTIFY_WAIT), "設定の誤りの通知が届かない"
    time.sleep(_QUIET)
    got = iso.notifications.notifications
    assert len(got) == 1, f"通知が1つでない: {got}"
    assert got[0].summary == CONFIG_INVALID, got[0]
    if rejected is not None:
        assert rejected in got[0].body, f"本文に {rejected} が無い: {got[0].body!r}"
    session = iso.session
    session.clear_events()
    assert session.type_text("a") == [True], f"最初の押しが素通しになった: {session.events}"
    assert session.aux_state() == CONFIG_INVALID, f"候補の上の1行に知らせが出ない: {session.ui_events}"
    _clear_input(session)


def _assert_no_fcitx5_config(env: Dict[str, str]) -> None:
    """N3: 隔離した `$XDG_CONFIG_HOME/fcitx5` が作られていない。"""
    fcitx5 = pathlib.Path(env["XDG_CONFIG_HOME"]) / "fcitx5"
    assert not fcitx5.exists(), f"fcitx5 の設定のディレクトリが作られた: {fcitx5}"


# --- SC2: キーの6項目 -----------------------------------------------------------


@pytest.mark.parametrize(
    "keys, converts, not_converts",
    [
        (["Control+space"], ["ctrl-space"], ["ctrl-j"]),
        (["Control+j", "Control+space"], ["ctrl-j", "ctrl-space"], []),
        (["Control+space", "Control+j"], ["ctrl-j", "ctrl-space"], []),
    ],
    ids=["Control+space", "2件", "2件の逆順"],
)
def test_SC2_TriggerKeyに書いた変換キーで変換し書いていないCtrlJでは変換しない(
    ibus_env_factory, main_dict, keys, converts, not_converts
):
    iso = ibus_env_factory(main_dict, config={"TriggerKey": keys}, notifications="reply")
    session = iso.session
    for trigger in converts:
        assert _convert(session, "Kanji", trigger) == "漢字", f"{keys} の {trigger} で変換しない: {session.events}"
    for trigger in not_converts:
        session.clear_events()
        session.type_text("Kanji")
        _ctrl_j(session)
        assert KANJI_PREEDIT not in _preedits(session), f"{keys} なのに {trigger} で変換した: {session.events}"
        assert ("commit", "漢字") not in session.events
        _clear_input(session)
    _assert_no_notice(iso)
    _assert_no_fcitx5_config(iso.env)


def test_SC2_TriggerKeyの空の配列は受け付けずCtrlJのままで設定の誤りを知らせる(ibus_env_factory, main_dict):
    """T001 の規則（Windows 版の `load` と同じ）: 変換キーは1〜16件。空の配列はその項目だけ既定値。"""
    iso = ibus_env_factory(main_dict, config={"TriggerKey": []}, notifications="reply")
    _assert_config_notice(iso, "TriggerKey")
    assert _convert(iso.session, "Kanji") == "漢字", f"Ctrl-J で変換しない: {iso.session.events}"


def test_SC2_HintKeyを別のキーにするとそのキーで絞り込みセミコロンでは絞り込まない(ibus_env_factory, main_dict):
    iso = ibus_env_factory(main_dict, notifications="reply")
    session = iso.session
    # 既定（;）では絞り込む。
    assert _convert(session, "Kandou;aida") == "間道"
    off_colon = _convert(session, "Kandou:aida")
    assert off_colon != "間道"

    write_config(iso.env, {"HintKey": "colon"})
    _refocus(session)
    assert _convert(session, "Kandou:aida") == "間道", "HintKey を colon にしても : で絞り込まない"
    assert _convert(session, "Kandou;aida") != "間道", "HintKey が colon なのに ; で絞り込んだ"

    write_config(iso.env, {"HintKey": "semicolon"})
    _refocus(session)
    assert _convert(session, "Kandou;aida") == "間道", "HintKey を ; に戻しても効かない"
    assert _convert(session, "Kandou:aida") == off_colon
    _assert_no_notice(iso)


def test_SC2_SelectionKeysの文字数がpage_sizeでラベルはその文字でラベルのキーで確定する(ibus_env_factory, main_dict):
    iso = ibus_env_factory(main_dict, config={"SelectionKeys": "hjkl;"}, notifications="reply")
    session = iso.session
    page = _open_table(session)
    assert page.page_size == 5, f"page_size が 5 でない: {page}"
    assert page.labels == ("h. ", "j. ", "k. ", "l. ", ";. "), f"ラベル: {page}"
    assert len(page.candidates) == 5 and page.candidates[0] == "漢字", f"候補: {page}"
    assert page.orientation == ORIENTATION_VERTICAL

    session.clear_events()
    pressed, _released = session.tap(ord("k"), keycode_of(ord("k")), 0)
    assert pressed is True
    assert [e[1] for e in session.events if e[0] == "commit"] == [page.candidates[2]], f"k の確定: {session.events}"
    _clear_input(session)

    # 記号のラベル（;）も、そのページの位置の候補を確定する。
    page = _open_table(session)
    session.clear_events()
    pressed, _released = session.tap(KEYVAL_SEMICOLON, keycode_of(KEYVAL_SEMICOLON), 0)
    assert pressed is True
    assert [e[1] for e in session.events if e[0] == "commit"] == [page.candidates[4]], f"; の確定: {session.events}"
    _assert_no_notice(iso)


@pytest.mark.parametrize(
    "layout, orientation",
    [("Horizontal", ORIENTATION_HORIZONTAL), ("Vertical", ORIENTATION_VERTICAL)],
)
def test_SC2_CandidateLayoutで候補表のorientationが変わる(ibus_env_factory, main_dict, layout, orientation):
    iso = ibus_env_factory(main_dict, config={"CandidateLayout": layout}, notifications="reply")
    page = _open_table(iso.session)
    assert page.orientation == orientation, f"{layout} の orientation: {page}"
    assert page.page_size == 7 and page.labels == DEFAULT_LABELS, f"ほかの値が変わった: {page}"
    _clear_input(iso.session)
    _assert_no_notice(iso)


def test_SC2_SandSは書くと次のフォーカスからSpaceの押しを食べ外すと素通しに戻る(ibus_env_factory, main_dict):
    iso = ibus_env_factory(main_dict, notifications="reply")
    session = iso.session
    assert _space_press_handled(session) is False, "既定で Space を食べた"

    write_config(iso.env, {"SandS": True})
    _refocus(session)
    assert _space_press_handled(session) is True, "SandS: true で Space を食べない"

    write_config(iso.env, {"SandS": False})
    _refocus(session)
    assert _space_press_handled(session) is False, "SandS: false に戻しても Space を食べる"
    _assert_no_notice(iso)


def test_SC2_StickyShiftKeyをセミコロンにすると次の英字が大文字になり空に戻すと効かない(ibus_env_factory, main_dict):
    iso = ibus_env_factory(main_dict, notifications="reply")
    session = iso.session
    assert "K" not in (_semicolon_then_k(session) or ""), "既定で sticky が効いた"

    write_config(iso.env, {"StickyShiftKey": "semicolon"})
    _refocus(session)
    assert _semicolon_then_k(session) == "K", "StickyShiftKey: semicolon で ; k が K にならない"
    session.clear_events()
    session.type_text(";kanji")
    assert _ctrl_j(session) is True
    assert _preedits(session)[-1] == KANJI_PREEDIT, f"; kanji が 漢字 にならない: {session.events}"
    _clear_input(session)

    write_config(iso.env, {"StickyShiftKey": ""})
    _refocus(session)
    assert "K" not in (_semicolon_then_k(session) or ""), "StickyShiftKey を空に戻しても sticky が効く"
    _assert_no_notice(iso)


# --- SC2: 辞書の場所2つ ---------------------------------------------------------


def test_SC2_DictionaryPathに書いた辞書で変換し既定の場所の辞書は使わない(ibus_env_factory, main_dict, other_dict):
    # 既定の探し方で見つかる場所に main_dict を置き、設定は other_dict を指す。
    iso = ibus_env_factory(main_dict, config={"DictionaryPath": str(other_dict)}, notifications="reply")
    session = iso.session
    assert _convert(session, "Tesuto") == "手簀斗", f"DictionaryPath の辞書で変換しない: {session.events}"
    assert _convert(session, "Kanji") != "漢字", "既定の場所の辞書で変換した"
    _assert_no_notice(iso)


def test_SC2_UserDictionaryPathに書いた場所にユーザー辞書を作り既定の場所には作らない(ibus_env_factory, main_dict):
    def write_user_dict_path(env: Dict[str, str]) -> None:
        write_config(env, {"UserDictionaryPath": str(_custom_user_dict(env))})

    iso = ibus_env_factory(main_dict, notifications="reply", prepare=write_user_dict_path)
    session = iso.session
    custom = _custom_user_dict(iso.env)
    assert (custom / "db").is_file(), f"書いた場所にユーザー辞書が無い: {sorted(p.name for p in custom.parent.glob('*'))}"
    assert not _default_user_dict(iso.env).exists(), "既定の場所にユーザー辞書を作った"
    # 開けたので、変換・確定でき、ユーザー辞書の知らせは出ない。
    assert _convert(session, "Kanji") == "漢字"
    session.type_text("Kanji")
    _ctrl_j(session)
    session.tap(KEYVAL_RETURN, keycode_of(KEYVAL_RETURN), 0)
    assert ("commit", "漢字") in session.events, f"確定しない: {session.events}"
    _clear_input(session)
    assert USER_CANNOT_OPEN not in [n.summary for n in iso.notifications.notifications]
    _assert_no_notice(iso)
    assert not _default_user_dict(iso.env).exists(), "確定の後に既定の場所にユーザー辞書を作った"


# --- E5: 設定ファイルが無い・空 -------------------------------------------------------


@pytest.mark.parametrize("content", [None, b"", b"  \n\t \r\n"], ids=["無い", "0バイト", "空白だけ"])
def test_M031_E5_設定ファイルが無い空のときは8項目すべて既定値で知らせは出ない(ibus_env_factory, main_dict, content):
    iso = ibus_env_factory(main_dict, config=content, notifications="reply")
    session = iso.session
    path = config_file(iso.env)
    assert path.exists() is (content is not None)

    # TriggerKey: Ctrl-J で変換し、Ctrl+Space では変換しない。
    assert _convert(session, "Kanji") == "漢字", f"Ctrl-J で変換しない: {session.events}"
    assert _convert(session, "Kanji", "ctrl-space") != "漢字", "既定で Ctrl+Space が変換した"
    # HintKey: ; で絞り込む。
    assert _convert(session, "Kandou;aida") == "間道", "既定の ; で絞り込まない"
    # SelectionKeys・CandidateLayout: 1ページ7件、ラベル a. 〜 l.、縦。
    page = _open_table(session)
    assert page.page_size == 7 and page.labels == DEFAULT_LABELS, f"既定の選択キーでない: {page}"
    assert page.orientation == ORIENTATION_VERTICAL, f"既定の向きでない: {page}"
    _clear_input(session)
    # SandS: 既定は off（Space の押しは素通し）。StickyShiftKey: 既定はなし。
    assert _space_press_handled(session) is False, "既定で SandS が効いた"
    assert "K" not in (_semicolon_then_k(session) or ""), "既定で sticky が効いた"
    # DictionaryPath・UserDictionaryPath: 既定の探し方の辞書と既定の場所のユーザー辞書。
    assert (_default_user_dict(iso.env) / "db").is_file(), "既定の場所にユーザー辞書が無い"

    _assert_no_notice(iso)
    # ibus-sekka は設定ファイルを書かない。
    assert path.exists() is (content is not None)
    if content is not None:
        assert path.read_bytes() == content
    _assert_no_fcitx5_config(iso.env)


@pytest.mark.parametrize(
    "content",
    [
        b"\xef\xbb\xbf" + '{"TriggerKey": ["Control+space"]}'.encode(),
        {"TriggerKey": ["Control+space"], "UnknownItem": 42, "FuzzyThreshold": "x"},
    ],
    ids=["BOM付き", "知らない項目"],
)
def test_SC2_BOM付きと知らない項目の名前は誤りにならず書いた項目が効く(ibus_env_factory, main_dict, content):
    iso = ibus_env_factory(main_dict, config=content, notifications="reply")
    assert _convert(iso.session, "Kanji", "ctrl-space") == "漢字", f"Ctrl+Space で変換しない: {iso.session.events}"
    _assert_no_notice(iso)


# --- E6: 受け付けない値 -------------------------------------------------------------


def test_M031_E6_キーの書き方の誤りはTriggerKeyだけ既定値に戻りほかの項目は効き知らせる(ibus_env_factory, main_dict):
    config = {"TriggerKey": ["Control+nosuchkey"], "SelectionKeys": "hjkl;", "CandidateLayout": "Horizontal"}
    iso = ibus_env_factory(main_dict, config=config, notifications="reply")
    _assert_config_notice(iso, "TriggerKey")
    session = iso.session
    assert _convert(session, "Kanji") == "漢字", f"既定の Ctrl-J で変換しない: {session.events}"
    page = _open_table(session)
    assert page.page_size == 5 and page.labels[0] == "h. ", f"SelectionKeys が効かない: {page}"
    assert page.orientation == ORIENTATION_HORIZONTAL, f"CandidateLayout が効かない: {page}"
    _clear_input(session)


@pytest.mark.parametrize("keys", ["AB", "a a", "aa"], ids=["大文字", "スペース", "重なり"])
def test_M031_E6_選択キーにできない文字はSelectionKeysだけ既定値に戻りほかの項目は効き知らせる(
    ibus_env_factory, main_dict, keys
):
    config = {"SelectionKeys": keys, "TriggerKey": ["Control+space"]}
    iso = ibus_env_factory(main_dict, config=config, notifications="reply")
    _assert_config_notice(iso, "SelectionKeys")
    session = iso.session
    assert _convert(session, "Kanji", "ctrl-space") == "漢字", f"TriggerKey が効かない: {session.events}"
    session.clear_events()
    session.type_text("Kanji")
    _ctrl_space(session)
    _ctrl_space(session)
    assert session.wait_until(lambda s: s.lookup_state() is not None), f"候補表が開かない: {session.ui_events}"
    page = session.lookup_state()
    assert page.page_size == 7 and page.labels == DEFAULT_LABELS, f"既定の選択キーに戻らない: {page}"
    _clear_input(session)


def test_M031_E6_CandidateLayoutの知らない値は縦に戻りほかの項目は効き知らせる(ibus_env_factory, main_dict):
    config = {"CandidateLayout": "Diagonal", "SelectionKeys": "hjkl;"}
    iso = ibus_env_factory(main_dict, config=config, notifications="reply")
    _assert_config_notice(iso, "CandidateLayout")
    page = _open_table(iso.session)
    assert page.orientation == ORIENTATION_VERTICAL, f"既定の縦に戻らない: {page}"
    assert page.page_size == 5 and page.labels[0] == "h. ", f"SelectionKeys が効かない: {page}"
    _clear_input(iso.session)


@pytest.mark.parametrize(
    "content",
    ['{"TriggerKey": ["Control+space"], "SelectionKeys": "hjkl;",', '["Control+space"]', b"\xff\xfe{}"],
    ids=["JSONでない", "オブジェクトでない", "UTF-8でない"],
)
def test_M031_E6_JSONとして読めない設定は8項目すべて既定値で同じ知らせ(ibus_env_factory, main_dict, content):
    iso = ibus_env_factory(main_dict, config=content, notifications="reply")
    _assert_config_notice(iso, None)
    session = iso.session
    assert _convert(session, "Kanji") == "漢字", f"既定の Ctrl-J で変換しない: {session.events}"
    assert _convert(session, "Kanji", "ctrl-space") != "漢字", "読めない設定の Ctrl+Space が効いた"
    assert _convert(session, "Kandou;aida") == "間道"
    page = _open_table(session)
    assert page.page_size == 7 and page.labels == DEFAULT_LABELS and page.orientation == ORIENTATION_VERTICAL, page
    _clear_input(session)
    assert _space_press_handled(session) is False
    assert (_default_user_dict(iso.env) / "db").is_file()


def test_M031_E6_型の誤りはその項目だけ既定値に戻り知らせる(ibus_env_factory, main_dict):
    config = {"SandS": "yes", "TriggerKey": "Control+space", "StickyShiftKey": "semicolon"}
    iso = ibus_env_factory(main_dict, config=config, notifications="reply")
    assert iso.notifications.wait_for_count(1, _NOTIFY_WAIT)
    body = iso.notifications.notifications[0].body
    assert "SandS" in body and "TriggerKey" in body and "StickyShiftKey" not in body, body
    _assert_config_notice(iso, None)
    session = iso.session
    assert _convert(session, "Kanji") == "漢字", "TriggerKey の型の誤りで既定の Ctrl-J に戻らない"
    assert _space_press_handled(session) is False, "SandS の型の誤りで既定の off に戻らない"
    assert _semicolon_then_k(session) == "K", "正しい StickyShiftKey が効かない"


# --- E7: 効く時期 -------------------------------------------------------------------


def test_M031_E7_打っている途中に書き換えても次のフォーカスまでその入力の変換キーは変わらない(ibus_env_factory, main_dict):
    iso = ibus_env_factory(main_dict, notifications="reply")
    session = iso.session

    session.type_text("Kan")
    assert _preedits(session)[-1][1] == "Kan"
    write_config(iso.env, {"TriggerKey": ["Control+space"], "SelectionKeys": "hjkl;"})
    session.type_text("ji")
    assert _ctrl_j(session) is True
    assert _preedits(session)[-1] == KANJI_PREEDIT, f"書き換えた後のその入力で Ctrl-J が効かない: {session.events}"
    # 同じフォーカスの間は、候補表も前の設定のまま。
    assert _ctrl_j(session) is True
    assert session.wait_until(lambda s: s.lookup_state() is not None)
    page = session.lookup_state()
    assert page.page_size == 7 and page.labels == DEFAULT_LABELS, f"フォーカスの前に選択キーが変わった: {page}"
    _clear_input(session)

    # reset だけでは読み直さない。
    assert _convert(session, "Kanji") == "漢字"

    # 次のフォーカスから新しい設定。
    _refocus(session)
    assert _convert(session, "Kanji", "ctrl-space") == "漢字", "次のフォーカスで Ctrl+Space が効かない"
    assert _convert(session, "Kanji") != "漢字", "次のフォーカスの後も Ctrl-J で変換した"
    session.type_text("Kanji")
    _ctrl_space(session)
    _ctrl_space(session)
    assert session.wait_until(lambda s: s.lookup_state() is not None)
    assert session.lookup_state().page_size == 5, f"次のフォーカスで選択キーが変わらない: {session.lookup_state()}"
    _clear_input(session)
    _assert_no_notice(iso)


def test_M031_E7_DictionaryPathはフォーカスの出入りでは変わらずエンジンの再起動から効く(
    ibus_env_factory, main_dict, other_dict
):
    iso = ibus_env_factory(main_dict, notifications="reply")
    session = iso.session
    assert _convert(session, "Kanji") == "漢字"

    write_config(iso.env, {"DictionaryPath": str(other_dict)})
    for _ in range(2):
        _refocus(session)
    assert _convert(session, "Kanji") == "漢字", "フォーカスの出入りで辞書が変わった"
    assert _convert(session, "Tesuto") != "手簀斗", "再起動の前に新しい辞書で変換した"

    iso.restart_engine()
    session = iso.session
    assert _convert(session, "Tesuto") == "手簀斗", f"再起動の後に新しい辞書で変換しない: {session.events}"
    # かんじ は上で確定してユーザー辞書が覚えうるので、前の辞書にだけあってまだ打っていない かんどう で見る。
    assert _convert(session, "Kandou") != "感動", "再起動の後も前の辞書で変換した"
    _assert_no_notice(iso)


def test_M031_E7_UserDictionaryPathはフォーカスの出入りでは変わらずエンジンの再起動から効く(ibus_env_factory, main_dict):
    iso = ibus_env_factory(main_dict, notifications="reply")
    session = iso.session
    default = _default_user_dict(iso.env)
    custom = _custom_user_dict(iso.env)
    assert (default / "db").is_file(), "既定の場所にユーザー辞書が無い"

    write_config(iso.env, {"UserDictionaryPath": str(custom)})
    for _ in range(2):
        _refocus(session)
    assert _convert(session, "Kanji") == "漢字"
    assert not custom.exists(), "再起動の前に新しい場所にユーザー辞書を作った"

    iso.restart_engine()
    session = iso.session
    assert (custom / "db").is_file(), "再起動の後に新しい場所にユーザー辞書が無い"
    assert _convert(session, "Kanji") == "漢字"
    _assert_no_notice(iso)
    _assert_no_fcitx5_config(iso.env)
