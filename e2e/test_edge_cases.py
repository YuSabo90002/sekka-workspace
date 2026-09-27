"""辞書に一致がない語・未変換ローマ字・記号のみバッファ・空バッファの
Ctrl-Jという4種のエッジケースを固定するE2Eテスト（ROADMAP Phase 2 改訂後SC4）。

いずれも `libsekka/tests/fixtures/mini-dict.skk` に **無い** 読みを使う必要がある
（ミニ辞書に語が追加されると意味を失うテスト）。本ファイルでは
`wakarimasen` / `わかりません` を使う。この読みがミニ辞書に無いことは
`sekka_addon_fresh` 実行時点のミニ辞書内容に対して前提としており、
`git grep` の negative assertion（このファイルではなく、
`.planning/phases/02-core-conversion-flow/02-06-PLAN.md` のTask検証コマンド
（`grep -qF 'わかりません' e2e/test_edge_cases.py && ! grep -qF ... mini-dict.skk`）
で機械的に確認する）。ミニ辞書に後から `wakarimasen` / `わかりません` が
追加された場合は、このファイル全体の読みを別の未収録語に差し替えること。
"""

import pytest

from dbus_helpers import (
    CONTROL,
    KEYSYM,
    drain_all,
    process_key,
    send_text,
)

# ミニ辞書に存在しない読み（前提。モジュールdocstring参照）。
_UNKNOWN_ROMAJI_LOWER = "wakarimasen"
_UNKNOWN_ROMAJI_UPPER = "Wakarimasen"
_UNKNOWN_HIRAGANA = "わかりません"


# --- A. 辞書に一致がない語（2本） -------------------------------------------


@pytest.mark.e2e
def test_辞書にない全小文字語はひらがなが第1候補になる(sekka_session):
    """全小文字（HiraganaOnlyモード）は`group_rank`でひらがなが常に先頭
    （libsekka/src/candidate.rs）。辞書に一致が無くても変わらない。
    """
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    assert all(send_text(conn, addr, _UNKNOWN_ROMAJI_LOWER)), (
        f"{_UNKNOWN_ROMAJI_LOWER} の全キーが handled=True であるべき"
    )
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step = drain_all(conn, queue, settle=0.1)
    assert step["UpdateFormattedPreedit"][-1].body[0] == [(_UNKNOWN_HIRAGANA, 0)], (
        "Ctrl-J直後のプリエディットがひらがなになっていない"
    )
    assert "CommitString" not in step, "Ctrl-J直後にCommitStringが出てはいけない（D-47）"
    queue.clear()

    # 続く1キー（d）でコミットが発火する（D-47、遅延コミット）。
    assert process_key(conn, addr, KEYSYM["d"]) is True
    step2 = drain_all(conn, queue, settle=0.1)
    assert step2["CommitString"][-1].body == (_UNKNOWN_HIRAGANA,), (
        "CommitStringの中身がひらがなになっていない"
    )


@pytest.mark.e2e
def test_辞書にない大文字あり語も漢字候補が無いためひらがなが第1候補になる(sekka_session):
    """大文字あり（KanjiConvertモード）は`group_rank`が漢字を先頭に置くが、
    辞書に一致が無く漢字群が空なら次の群（ひらがな）が第1候補になる
    （libsekka/src/candidate.rs group_rankの性質）。
    """
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    assert all(send_text(conn, addr, _UNKNOWN_ROMAJI_UPPER)), (
        f"{_UNKNOWN_ROMAJI_UPPER} の全キーが handled=True であるべき"
    )
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step = drain_all(conn, queue, settle=0.1)
    assert step["UpdateFormattedPreedit"][-1].body[0] == [(_UNKNOWN_HIRAGANA, 0)], (
        "漢字候補が存在しないのにプリエディットがひらがなになっていない"
    )
    assert "CommitString" not in step, "Ctrl-J直後にCommitStringが出てはいけない（D-47）"
    queue.clear()

    assert process_key(conn, addr, KEYSYM["d"]) is True
    step2 = drain_all(conn, queue, settle=0.1)
    assert step2["CommitString"][-1].body == (_UNKNOWN_HIRAGANA,), (
        "CommitStringの中身がひらがなになっていない"
    )


# --- B. 未変換ローマ字の確定（1本、D-03） -----------------------------------


@pytest.mark.e2e
def test_未変換ローマ字がEscで非文字キー転送されそのまま確定する(sekka_session):
    """Ctrl-Jを押さずにEsc（非文字キー）を押すと、`commit_raw_romaji`が
    ローマ字バッファをそのまま（大文字小文字を保持して）確定出力し、Escは
    `ForwardKey`で転送される（D-03）。プリエディットは確定後に空になる。
    """
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    assert all(send_text(conn, addr, _UNKNOWN_ROMAJI_LOWER))
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    assert process_key(conn, addr, KEYSYM["Escape"]) is True

    step = drain_all(conn, queue, settle=0.1)
    assert step["CommitString"][-1].body == (_UNKNOWN_ROMAJI_LOWER,), (
        "CommitStringのボディがローマ字のまま届いていない（D-03）"
    )
    assert "ForwardKey" in step, "Escが転送されていない（D-03）"
    if "UpdateFormattedPreedit" in step:
        assert step["UpdateFormattedPreedit"][-1].body[0] == [], (
            "確定後のプリエディットが空になっていない"
        )


# --- C. 記号のみのバッファのraw確定（1本、D-27） ----------------------------


@pytest.mark.e2e
def test_記号のみのバッファがSpaceでraw確定される(sekka_session):
    """Ctrl-Jを押さずに `.` だけを打った状態でSpaceを押すと、`commit_raw_romaji`
    がローマ字バッファ（辞書引きされていない素のASCII）をそのままコミットする
    （D-27）。D-158（Phase 9）でSpaceはこのコミットに連結されて確定し、もはや
    転送されない。
    """
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    assert all(send_text(conn, addr, "."))
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    assert process_key(conn, addr, KEYSYM["space"]) is True

    step = drain_all(conn, queue, settle=0.1)
    assert step["CommitString"][-1].body == (". ",), (
        "CommitStringのボディが素のASCIIにSpaceを連結した形で届いていない（D-27/D-158）"
    )
    assert "ForwardKey" not in step, "Spaceが転送されてはいけない（D-158）"


# --- D. 空バッファでのCtrl-J（1本） -----------------------------------------


@pytest.mark.e2e
def test_空バッファでのCtrl_Jは何も起こさず後続の入力が正常に動く(sekka_session):
    """ローマ字バッファが空、かつ確定表示中の候補も無い状態でCtrl-Jを押すと、
    `process_key`はどの分岐にもマッチせず消費しない（libsekka/src/context.rs
    のprocess_keyのmatch式、`_ => false`）。CommitStringも
    UpdateFormattedPreeditの非空更新も起きず、状態機械は壊れず以降の通常の
    入力（`Nihongo` + Ctrl-J）が正常に動く。
    """
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    consumed = process_key(conn, addr, KEYSYM["j"], state=CONTROL)
    assert consumed is False, "空バッファ・確定表示候補なしでのCtrl-Jは消費されないはず"

    step = drain_all(conn, queue, settle=0.1)
    assert "CommitString" not in step, "空バッファのCtrl-JでCommitStringが出てはいけない"
    if "UpdateFormattedPreedit" in step:
        assert step["UpdateFormattedPreedit"][-1].body[0] == [], (
            "空バッファのCtrl-Jでプリエディットが非空更新されてはいけない"
        )
    queue.clear()

    # 状態機械が壊れていないことを、通常の入力で確認する。
    assert all(send_text(conn, addr, "Nihongo"))
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step2 = drain_all(conn, queue, settle=0.1)
    assert step2["UpdateFormattedPreedit"][-1].body[0] == [("日本語", 0)], (
        "空バッファのCtrl-Jの後、通常の変換が正常に動いていない"
    )
