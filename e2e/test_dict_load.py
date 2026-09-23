"""SC1: フル辞書（SKK-JISYO.L由来、175,789キー）が隔離fcitx5にロードされ、
実機で変換に使われることを検証するE2E（03-01-PLAN.md Task 1/2）。

この1本目（`test_フル辞書がロードされ日本語へ変換される`）が通れば、SKK-JISYO.L
の探索・ハッシュ照合・辞書生成・0444の権限不変条件・隔離環境・fcitx5のロード・
Ctrl-Jの変換がすべて噛み合っていることが証明される。フル辞書の出どころは
`sekka-dict-tool` を直接叩いたfixture（`fulldict_db`）である（D-78）。
"""

import pytest

from dbus_helpers import (
    CONTROL,
    KEYSYM,
    drain_all,
    process_key,
    send_text,
)


@pytest.mark.e2e
@pytest.mark.fulldict
@pytest.mark.slow
def test_フル辞書がロードされ日本語へ変換される(sekka_session_factory, fulldict_db):
    session = sekka_session_factory(dict_path=fulldict_db)
    conn = session.conn
    addr = session.addr
    queue = session.queue

    assert all(send_text(conn, addr, "Nihongo")), (
        "Nihongo の全キーが handled=True であるべき"
    )
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True

    step = drain_all(conn, queue, settle=0.1)
    assert step["UpdateFormattedPreedit"][-1].body[0] == [("日本語", 0)], (
        "フル辞書ロード後のCtrl-Jでプリエディットが「日本語」になっていない"
    )
    # D-47: 遅延コミットはフル辞書でも変わらない。Ctrl-J直後にCommitStringは出ない。
    assert "CommitString" not in step, "Ctrl-J直後にCommitStringが出てはいけない（D-47）"
