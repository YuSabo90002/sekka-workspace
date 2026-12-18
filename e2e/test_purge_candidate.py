"""辞書の項目の削除（#9、Ctrl-X）の隔離DBus E2E。

打鍵列:
- `K a n j i C-j C-x Return`: 第1候補の表示中の Ctrl-X は、その候補（漢字）を消すかを
  auxUp で聞き、Return で消す。次の候補（感じ）が第1候補になり、アプリへは何も出ない。
  auxUp には「消した」が残る。
- 続けて `C-j`（選び直し）: 候補ウィンドウに 漢字 は無い。
- `C-x s`: 2番目のラベルの候補（幹事）を消すかを聞く。`Escape` でやめると、候補
  ウィンドウはそのままで 幹事 も残る。
- fcitx5 を止めて起こし直しても、消した 漢字 は候補に戻らない（ユーザー辞書の隠す印）。

観測点:
- UpdateClientSideUI（panel）。body[2] が auxUp、body[4] が候補。
- UpdateFormattedPreedit（アプリの入力位置 = client preedit）。
- CommitString / ForwardKey（アプリへ何が出たか）。
"""

from pathlib import Path

import pytest

from conftest import _terminate_process, convert_skk_dictionary
from dbus_helpers import (
    CONTROL,
    KEYSYM,
    candidates_from_client_side_ui,
    drain_all,
    process_key,
    send_text,
)

_PURGE_DICT_SKK = """;; #9 の削除 E2E 専用。
かんじ /漢字/感じ/幹事/
"""

_消すかを聞く = "を辞書から消す？（Enter: 消す／Esc: やめる）"


@pytest.fixture(scope="module")
def purge_dict_db(sekka_dict_tool, tmp_path_factory):
    """`_PURGE_DICT_SKK` を変換した辞書DBのパスを返す。"""
    out_dir = tmp_path_factory.mktemp("purge-dict")
    src = out_dir / "purge-dict.skk"
    src.write_text(_PURGE_DICT_SKK, encoding="utf-8")
    return convert_skk_dictionary(sekka_dict_tool, src, out_dir / "purge-dict.db")


def _テキスト(segments) -> str:
    """`a(si)` のテキスト部分を連結する。"""
    return "".join(text for text, _flag in segments)


def _打つ(session, keysym, state=0):
    """1キーを打って drain_all した結果を返し、キューをクリアする。"""
    handled = process_key(session.conn, session.addr, keysym, state=state)
    step = drain_all(session.conn, session.queue, settle=0.1)
    session.queue.clear()
    return handled, step


def _文字列を打つ(session, text):
    """文字列を1文字ずつ打ち、すべて handled=True であることを確かめる。"""
    results = send_text(session.conn, session.addr, text)
    assert all(results), f"{text} の打鍵がすべて処理されませんでした: {results}"
    drain_all(session.conn, session.queue, settle=0.1)
    session.queue.clear()


def _auxup(step):
    """最後の UpdateClientSideUI の auxUp の文字列。署名が無ければ None。"""
    signals = step.get("UpdateClientSideUI")
    if not signals:
        return None
    return _テキスト(signals[-1].body[2])


def _候補(step):
    """最後の UpdateClientSideUI の候補列。署名が無ければ None。"""
    signals = step.get("UpdateClientSideUI")
    if not signals:
        return None
    candidates, _selected = candidates_from_client_side_ui(signals[-1])
    return candidates


def _client_preedit(step):
    """UpdateFormattedPreedit があれば最後のテキスト、無ければ None。"""
    signals = step.get("UpdateFormattedPreedit")
    if not signals:
        return None
    return _テキスト(signals[-1].body[0])


def _何も出ない(step, what):
    """CommitString も ForwardKey も出ていないことを確かめる。"""
    assert "CommitString" not in step, f"{what}: CommitStringが出てはいけない"
    assert "ForwardKey" not in step, f"{what}: ForwardKeyが出てはいけない"


@pytest.mark.e2e
def test_CtrlXで第1候補と候補ウィンドウの語を消し起こし直しても戻らない(
    sekka_restart_session_factory, purge_dict_db, isolated_home: Path
):
    """#9: 第1候補の表示中は Ctrl-X で聞いて Return で消し、候補ウィンドウでは Ctrl-X と
    ラベルのキーで聞いて Escape でやめる。マスター辞書の語を消すと、fcitx5 を起こし
    直しても候補に戻らない。"""
    user_dict_path = isolated_home / ".local" / "share" / "sekka" / "user-dict-purge.db"
    session = sekka_restart_session_factory(
        dict_path=purge_dict_db,
        user_dict_path=user_dict_path,
        log_name="fcitx5-purge-1.log",
    )

    _文字列を打つ(session, "Kanji")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    assert _client_preedit(step) == "漢字", f"実測: {_client_preedit(step)!r}"

    handled, step = _打つ(session, KEYSYM["x"], state=CONTROL)
    assert handled, "C-x"
    _何も出ない(step, "C-x")
    assert _auxup(step) == "削除 漢字（かんじ）" + _消すかを聞く, f"実測: {_auxup(step)!r}"

    handled, step = _打つ(session, KEYSYM["Return"])
    assert handled, "Return"
    _何も出ない(step, "Return")
    assert _client_preedit(step) == "感じ", f"実測: {_client_preedit(step)!r}"
    assert _auxup(step) == "削除 漢字（かんじ）を辞書から消した", f"実測: {_auxup(step)!r}"

    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    _何も出ない(step, "選び直しの C-j")
    candidates = _候補(step)
    assert candidates is not None and candidates[:2] == ["感じ", "幹事"], f"実測: {candidates}"
    assert "漢字" not in candidates, f"実測: {candidates}"
    assert _auxup(step) == "", f"次のキーで「消した」は消える。実測: {_auxup(step)!r}"

    handled, step = _打つ(session, KEYSYM["x"], state=CONTROL)
    assert handled
    _何も出ない(step, "候補ウィンドウの C-x")
    assert _auxup(step) == "削除 消す候補のキーを押す（Esc: やめる）", f"実測: {_auxup(step)!r}"
    assert _候補(step) == candidates, "C-x の後も候補ウィンドウはそのまま"

    handled, step = _打つ(session, KEYSYM["s"])
    assert handled
    _何も出ない(step, "C-x s")
    assert _auxup(step) == "削除 幹事（かんじ）" + _消すかを聞く, f"実測: {_auxup(step)!r}"

    handled, step = _打つ(session, KEYSYM["Escape"])
    assert handled
    _何も出ない(step, "Escape")
    assert _auxup(step) == "", f"実測: {_auxup(step)!r}"
    assert _候補(step) == candidates, "Escape でやめると候補ウィンドウはそのまま"

    # 候補ウィンドウの Return は選んでいる候補を確定して改行を渡す（いつもどおり）。
    handled, step = _打つ(session, KEYSYM["Return"])
    assert handled
    commits = [sig.body[0] for sig in step.get("CommitString", [])]
    assert commits == ["感じ"], f"実測: {commits}"

    # fcitx5 を止めて起こし直しても 漢字 は戻らない。
    _terminate_process(session.proc, name="fcitx5-purge-1", log_path=session.log_path)
    session = sekka_restart_session_factory(
        dict_path=purge_dict_db,
        user_dict_path=user_dict_path,
        log_name="fcitx5-purge-2.log",
    )
    _文字列を打つ(session, "Kanji")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    assert _client_preedit(step) == "感じ", f"実測: {_client_preedit(step)!r}"
