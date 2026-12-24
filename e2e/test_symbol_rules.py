"""記号の規則（SKK（ddskk）の z の規則とかなモードの鉤括弧 `[`・`]`、SKKFEP の丸数字 c1〜c0）の
隔離 DBus E2E。

規則の網羅は libsekka の単体テスト（romaji.rs・context.rs・capi.rs）が担う。ここでは
規則が隔離した fcitx5 の打鍵経路（C ABI を含む）の端まで届くことを、少数の入力で
確かめる。記号の規則はローマ字と同じく、かなの語の中でも、続けて打っても働く。

- 記号だけの入力なら、Ctrl-J で記号が第1候補になり、次のキーで確定する。
- かなや送り仮名に続く記号は、一緒に変換される（`soudesuz.z.` → そうです……）。
- `(` `)` `{` `}` `*` はプリエディットに入り、半角のまま変換される。`/` は常に区切り。
- 入れなかった `z;`・`zL` は ゛・⇒ にならない。

fixture は `sekka_session` だけを使い、E2E 用の隔離環境は conftest.py のものに任せる。
"""

from __future__ import annotations

import pytest

from dbus_helpers import (
    CONTROL,
    KEYSYM,
    candidates_from_client_side_ui,
    drain_all,
    drain_until,
    process_key,
    send_text,
)


def _コミット列(step) -> list:
    """drain_all の結果から CommitString のボディ列だけを取り出す。"""
    return [sig.body for sig in step.get("CommitString", [])]


def _変換してプリエディットを返す(conn, addr, queue, romaji: str) -> str:
    """ローマ字を送って Ctrl-J を押し、確定表示状態のプリエディット（第1候補）を返す。

    Ctrl-J は第1候補をプリエディットに置くだけで、CommitString は出さない（D-47）。
    """
    assert all(send_text(conn, addr, romaji)), f"{romaji} の全キーが handled=True であるべき"
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step = drain_all(conn, queue, settle=0.1)
    assert "CommitString" not in step, f"{romaji}: Ctrl-J 直後に CommitString が出てはいけない"
    segments = step["UpdateFormattedPreedit"][-1].body[0]
    queue.clear()
    return "".join(text for text, _fmt in segments)


def _選び直しの候補列(conn, addr, queue) -> list:
    """確定表示状態から再 Ctrl-J で選び直しに入り、候補列を返す。"""
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    sig = drain_until(conn, queue, "UpdateClientSideUI")
    candidates, _cursor = candidates_from_client_side_ui(sig)
    queue.clear()
    return candidates


@pytest.mark.e2e
@pytest.mark.parametrize(
    ("romaji", "symbol"),
    [
        ("z.", "…"),
        ("z,", "・"),
        (".", "。"),
        (",", "、"),
        ("...", "…"),
        ("(", "("),
        ("z-", "〜"),  # 〜（WAVE DASH）
        ("zk", "↑"),
        ("z(", "（"),
        ("c1", "①"),
        ("c0", "⑩"),
        ("[", "「"),
        ("]", "」"),
    ],
)
def test_規則ちょうど1つの入力はCtrl_Jで記号が第1候補になり次のキーで確定する(
    sekka_session, romaji, symbol
):
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    first = _変換してプリエディットを返す(conn, addr, queue, romaji)
    assert first == symbol, f"{romaji} + Ctrl-J の第1候補: 実測 {first!r}、期待 {symbol!r}"

    # Enter は確定表示の語を確定して、Enter 自体はアプリへ転送する（D-12/D-03）。
    assert process_key(conn, addr, KEYSYM["Return"]) is True
    step = drain_all(conn, queue, settle=0.1)
    assert _コミット列(step) == [(symbol,)], f"{romaji}: 確定した文字列 {_コミット列(step)}"


@pytest.mark.e2e
def test_記号の候補のあとに英字の候補が並ぶ(sekka_session):
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    assert _変換してプリエディットを返す(conn, addr, queue, "z.") == "…"
    candidates = _選び直しの候補列(conn, addr, queue)
    assert candidates[0] == "…", f"候補列: {candidates}"
    assert "ｚ．" in candidates[1:], f"全角英字の候補が後ろに無い: {candidates}"
    assert "z." in candidates[1:], f"半角英字の候補が後ろに無い: {candidates}"


@pytest.mark.e2e
@pytest.mark.parametrize(
    ("romaji", "expected"),
    [
        ("sorez.", "それ…"),
        ("soudesuz.z.", "そうです……"),
        ("[ka]", "「か」"),
        ("soudesu(warai)", "そうです(わらい)"),
        ("soudesuz(waraiz)", "そうです（わらい）"),
    ],
)
def test_かなの中の記号は一緒に変換される(sekka_session, romaji, expected):
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    first = _変換してプリエディットを返す(conn, addr, queue, romaji)
    assert first == expected, f"{romaji} + Ctrl-J の第1候補: 実測 {first!r}"


@pytest.mark.e2e
@pytest.mark.parametrize("romaji", ["xz."])
def test_規則にならない入力は記号にならない(sekka_session, romaji):
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    first = _変換してプリエディットを返す(conn, addr, queue, romaji)
    assert "…" not in first, f"{romaji} の第1候補が … になった: {first!r}"
    candidates = _選び直しの候補列(conn, addr, queue)
    assert all("…" not in c for c in candidates), f"{romaji} の候補に … がある: {candidates}"


@pytest.mark.e2e
def test_別の語を変換した後に打った規則は入力の全体として変換される(sekka_session):
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    _変換してプリエディットを返す(conn, addr, queue, "kore")
    # `z` で前の語が確定し、新しい入力は `z.` だけになる。
    assert all(send_text(conn, addr, "z."))
    step = drain_all(conn, queue, settle=0.1)
    assert _コミット列(step) == [("これ",)], f"z で確定した文字列: {_コミット列(step)}"
    queue.clear()
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step = drain_all(conn, queue, settle=0.1)
    first = "".join(text for text, _fmt in step["UpdateFormattedPreedit"][-1].body[0])
    assert first == "…", f"kore Ctrl-J z. Ctrl-J の第1候補: 実測 {first!r}"


@pytest.mark.e2e
def test_鉤括弧で語をくくる(sekka_session):
    """打鍵列: `[ C-j k o r e C-j ] C-j Enter`。

    `[` の Ctrl-J で「、`]` の Ctrl-J で」が第1候補になり、それぞれ次のキーで確定する。
    確定は「・これ・」の順に届く。
    """
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    assert _変換してプリエディットを返す(conn, addr, queue, "[") == "「"
    assert all(send_text(conn, addr, "kore"))
    step = drain_all(conn, queue, settle=0.1)
    assert _コミット列(step) == [("「",)], f"k で確定した文字列: {_コミット列(step)}"
    queue.clear()
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()
    # `]` で「これ」が確定し、新しい入力は `]` だけになる。
    assert all(send_text(conn, addr, "]"))
    step = drain_all(conn, queue, settle=0.1)
    assert _コミット列(step) == [("これ",)], f"] で確定した文字列: {_コミット列(step)}"
    queue.clear()
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step = drain_all(conn, queue, settle=0.1)
    first = "".join(text for text, _fmt in step["UpdateFormattedPreedit"][-1].body[0])
    assert first == "」", f"] Ctrl-J の第1候補: 実測 {first!r}"
    queue.clear()
    assert process_key(conn, addr, KEYSYM["Return"]) is True
    step = drain_all(conn, queue, settle=0.1)
    assert _コミット列(step) == [("」",)], f"Enter で確定した文字列: {_コミット列(step)}"


@pytest.mark.e2e
def test_区切りの後のzに続く丸括弧も規則になる(sekka_session):
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    # `ka/` で ka がそのまま確定し `/` が残る（D-220）。その後ろの `z(` は規則になる。
    assert all(send_text(conn, addr, "ka/z("))
    step = drain_all(conn, queue, settle=0.1)
    assert _コミット列(step) == [("ka",)], f"区切りで確定した文字列: {_コミット列(step)}"
    queue.clear()
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step = drain_all(conn, queue, settle=0.1)
    first = "".join(text for text, _fmt in step["UpdateFormattedPreedit"][-1].body[0])
    assert first == "（", f"ka/z( + Ctrl-J の第1候補: 実測 {first!r}"


@pytest.mark.e2e
def test_半角の丸括弧は区切りで漢字の語から分けられる(sekka_session):
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    # `/` で `(` が打ったまま確定し、後ろの語だけが変換される（D-220）。
    assert all(send_text(conn, addr, "(/"))
    step = drain_all(conn, queue, settle=0.1)
    assert _コミット列(step) == [("(",)], f"区切りで確定した文字列: {_コミット列(step)}"
    queue.clear()
    first = _変換してプリエディットを返す(conn, addr, queue, "Nihongo")
    assert first == "日本語", f"(/Nihongo + Ctrl-J: 実測 {first!r}"


@pytest.mark.e2e
def test_丸括弧を含む英字はCtrl_Jを押さなければ打ったまま出る(sekka_session):
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    assert all(send_text(conn, addr, "foo(bar)"))
    assert "CommitString" not in drain_all(conn, queue, settle=0.1)
    queue.clear()
    assert process_key(conn, addr, KEYSYM["Return"]) is True
    step = drain_all(conn, queue, settle=0.1)
    assert _コミット列(step) == [("foo(bar)",)], f"確定した文字列: {_コミット列(step)}"


@pytest.mark.e2e
def test_zの後のスラッシュも区切りになる(sekka_session):
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    assert all(send_text(conn, addr, "jazz/"))
    step = drain_all(conn, queue, settle=0.1)
    assert _コミット列(step) == [("jazz",)], f"区切りで確定した文字列: {_コミット列(step)}"
    queue.clear()
    first = _変換してプリエディットを返す(conn, addr, queue, "Nihongo")
    assert first == "日本語", f"jazz/Nihongo + Ctrl-J: 実測 {first!r}"


@pytest.mark.e2e
@pytest.mark.parametrize(("romaji", "excluded"), [("z;", "゛"), ("zL", "⇒")])
def test_入れなかった規則は記号にならない(sekka_session, romaji, excluded):
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    first = _変換してプリエディットを返す(conn, addr, queue, romaji)
    assert excluded not in first, f"{romaji} が {excluded} に変換された: {first!r}"
    candidates = _選び直しの候補列(conn, addr, queue)
    assert all(excluded not in c for c in candidates), (
        f"{romaji} の候補に {excluded} がある: {candidates}"
    )
