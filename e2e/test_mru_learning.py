"""MRU 学習（Phase 12、LEARN-01〜06、D-190〜D-201）の隔離 DBus E2E。

観測点は2つ:
- `_第1候補を読む` で読む次の変換の第1候補。
- fcitx5 を終了してからの `sekka-dict-tool dump` の3列目（最後に選んだ通し番号）。

通し番号は辞書全体で共有されるので、値の絶対値ではなく大小で比べる（D-201）。
`_第1候補を読む` のあとは選び直しの状態のままなので、同じセッションで続けて
打たない（余計な学習を足さない）。

fcitx5 は `sekka_restart_session_factory` 経由でだけ起動し、ユーザー辞書は
`isolated_home` の下に置く（実デスクトップの fcitx5 や実ユーザー辞書には触れない）。
"""

from __future__ import annotations

import pytest

from conftest import _terminate_process, convert_skk_dictionary
from test_learning_persistence import _ダンプする, _学習を1回記録する, _第1候補を読む

# Phase 12 の MRU E2E 専用。LEARN-01 の例（赤化・石火）に合わせた。
# 既存の E2E 用辞書は使わず、中身も変えない。
_MRU_DICT_SKK = """;; Phase 12 の MRU E2E 専用。LEARN-01 の例（赤化・石火）に合わせた。既存の E2E 用辞書は使わず、中身も変えない
せっか /赤化/石火/
"""


@pytest.fixture(scope="module")
def mru_dict_db(sekka_dict_tool, tmp_path_factory):
    """`_MRU_DICT_SKK` を変換した辞書DBのパスを返す。"""
    out_dir = tmp_path_factory.mktemp("mru-dict")
    src = out_dir / "mru-dict.skk"
    src.write_text(_MRU_DICT_SKK, encoding="utf-8")
    return convert_skk_dictionary(sekka_dict_tool, src, out_dir / "mru-dict.db")


@pytest.mark.e2e
@pytest.mark.ダンプ
def test_回数ではなく最後に選んだ語が第1候補になる(
    sekka_restart_session_factory, sekka_dict_tool, mru_dict_db, isolated_home
):
    """LEARN-01 / D-190 / D-191: 回数ではなく最後に選んだ語が第1候補になる。

    打鍵列:
    - `Sekka C-j C-j Return Escape` で 赤化 を5回（第1候補のまま確定する）
    - `Sekka C-j C-j C-j Return Escape` で 石火 を1回
    - `Sekka C-j` で第1候補を読む

    回数（5 対 1）で並べていると 赤化 が第1候補のままになる。MRU なら 石火 が
    第1候補になり、fcitx5 終了後の dump で 石火 の通し番号が 赤化 より大きい。
    """
    user_dict_path = isolated_home / ".local" / "share" / "sekka" / "user-dict-mru-learn01.db"

    session = sekka_restart_session_factory(
        dict_path=mru_dict_db,
        user_dict_path=user_dict_path,
        log_name="fcitx5-mru-learn01.log",
    )

    for _ in range(5):
        _学習を1回記録する(session.conn, session.addr, session.queue, "Sekka", "赤化")
    _学習を1回記録する(session.conn, session.addr, session.queue, "Sekka", "石火")

    first_candidate, candidates = _第1候補を読む(
        session.conn, session.addr, session.queue, "Sekka"
    )
    assert first_candidate == "石火", (
        f"最後に選んだ 石火 が第1候補になるはず（回数 5 対 1 で並べていると 赤化 に"
        f"なる）: first_candidate={first_candidate!r} 候補列={candidates}"
    )
    assert "赤化" in candidates and candidates.index("石火") < candidates.index("赤化"), (
        f"候補列の中で 石火 が 赤化 より前にあるはず: {candidates}"
    )

    _terminate_process(session.proc, name="fcitx5-mru-learn01", log_path=session.log_path)

    rows = _ダンプする(sekka_dict_tool, user_dict_path)
    print(f"[LEARN-01ダンプ] {rows}")

    せっか行 = [(word, value) for reading, word, value in rows if reading == "せっか"]
    assert sorted(word for word, _value in せっか行) == ["石火", "赤化"], (
        f"読み せっか の行がちょうど 赤化 と 石火 の2行になるはず（D-40）。ダンプ全行:\n{rows}"
    )
    値 = dict(せっか行)
    assert 値["石火"] > 値["赤化"] >= 1, (
        f"石火 の通し番号が 赤化 より大きく、赤化 は 1 以上のはず。ダンプ全行:\n{rows}"
    )


@pytest.mark.e2e
@pytest.mark.ダンプ
def test_第1候補の語をそのまま確定しても記録される(
    sekka_restart_session_factory, sekka_dict_tool, mru_dict_db, isolated_home
):
    """LEARN-03 / D-192: すでに第1候補の語をそのまま確定しても、最後に選んだ語として
    記録される（通し番号が新しくなる）。

    打鍵列:
    - セッション1: `Sekka C-j C-j Return Escape` で辞書順の先頭の 赤化 をそのまま確定
      （学習前なので第1候補のまま）、続けて `Sekka C-j C-j C-j Return Escape` で 石火 を確定
    - セッション2（同じユーザー辞書で再起動）: `Sekka C-j C-j Return Escape` で、学習で
      先頭になった 石火 をそのまま確定

    `_第1候補を読む` は使わない（読んだあとの選び直しの状態が終了時の学習に混ざらない
    ようにするため）。fcitx5 の終了後のダンプを2回取り、番号の大小で確かめる（D-201）:
    1回目は 赤化 が 1 以上で 石火 がそれより大きい。2回目は 石火 が 1回目より大きく
    （先頭のまま確定しても新しい番号）、赤化 は変わらない。
    """
    user_dict_path = isolated_home / ".local" / "share" / "sekka" / "user-dict-mru-learn03.db"

    session1 = sekka_restart_session_factory(
        dict_path=mru_dict_db,
        user_dict_path=user_dict_path,
        log_name="fcitx5-mru-learn03-1.log",
    )
    _学習を1回記録する(session1.conn, session1.addr, session1.queue, "Sekka", "赤化")
    _学習を1回記録する(session1.conn, session1.addr, session1.queue, "Sekka", "石火")
    _terminate_process(session1.proc, name="fcitx5-mru-learn03-1", log_path=session1.log_path)

    rows1 = _ダンプする(sekka_dict_tool, user_dict_path)
    print(f"[LEARN-03ダンプ1回目] {rows1}")
    せっか1 = {word: value for reading, word, value in rows1 if reading == "せっか"}
    assert sorted(せっか1) == ["石火", "赤化"], (
        f"読み せっか の行がちょうど 赤化 と 石火 の2行になるはず。ダンプ全行:\n{rows1}"
    )
    a = せっか1["赤化"]
    b = せっか1["石火"]
    assert a >= 1, f"第1候補のまま確定した 赤化 も記録される（1 以上）はず。ダンプ全行:\n{rows1}"
    assert b > a, f"後から選んだ 石火 の番号が 赤化 より大きいはず。ダンプ全行:\n{rows1}"

    session2 = sekka_restart_session_factory(
        dict_path=mru_dict_db,
        user_dict_path=user_dict_path,
        log_name="fcitx5-mru-learn03-2.log",
    )
    assert session2.proc.poll() is None, "再起動後のfcitx5プロセスが生きているべき"
    # 石火 は学習で第1候補になっているので、Ctrl-J で進まずにそのまま確定する操作になる
    _学習を1回記録する(session2.conn, session2.addr, session2.queue, "Sekka", "石火")
    _terminate_process(session2.proc, name="fcitx5-mru-learn03-2", log_path=session2.log_path)

    rows2 = _ダンプする(sekka_dict_tool, user_dict_path)
    print(f"[LEARN-03ダンプ2回目] {rows2}")
    せっか2 = {word: value for reading, word, value in rows2 if reading == "せっか"}
    assert sorted(せっか2) == ["石火", "赤化"], (
        f"2回目のダンプでも せっか の行は 赤化 と 石火 の2行のはず。ダンプ全行:\n{rows2}"
    )
    c = せっか2["石火"]
    assert c > b, (
        f"先頭になった 石火 をそのまま確定しても新しい番号になるはず"
        f"（1回目 {b} → 2回目 {c}）。ダンプ全行:\n{rows2}"
    )
    assert せっか2["赤化"] == a, (
        f"選んでいない 赤化 の番号は変わらないはず（{a} → {せっか2['赤化']}）。ダンプ全行:\n{rows2}"
    )
