"""Phase 13 のローマ字規則（ROMA-01〜06、D-205〜D-212）の隔離 DBus E2E 煙テスト。

規則の網羅は libsekka の `convert()` の単体テストが担う。ここでは「規則の追加が
隔離した fcitx5 の打鍵経路（C ABI を含む）の端まで届くこと」だけを少数の入力で
確かめる。観測点は次の3つ:

- Ctrl-J 直後のプリエディット（第1候補が置かれた確定表示状態、D-47）
- 再 Ctrl-J で開いた選び直しの候補列
- Ctrl-K / Ctrl-L のあとのプリエディット

字形の取り決め（D-207）: v 行のひらがなは「う」(U+3046) に間隔つき濁点 (U+309B) を
続けた2文字で、カタカナ候補だけが1文字の「ヴ」(U+30F4) になる。この3つは見た目では
区別が付かないので、このファイルでは `\\u` エスケープで書く。

fixture は `sekka_session` だけを使い、E2E 用の隔離環境は conftest.py のものに任せる。
新しい読みがあいまい一致で当たることは期待しない（ROMA-F2）。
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

# 「う゛ぁいおりん」: う(U+3046) + 間隔つき濁点(U+309B) + ぁ(U+3041) + いおりん
_VAIORIN_HIRAGANA = "\u3046\u309b\u3041いおりん"  # う゛ぁいおりん
# 「ヴァイオリン」: 先頭は1文字の ヴ(U+30F4)
_VAIORIN_KATAKANA = "\u30f4ァイオリン"  # ヴァイオリン
# 「ウ」(U+30A6) + 間隔つき濁点(U+309B): 合成されなかったカタカナ候補の形
_UNCOMPOSED_KATAKANA_VU = "\u30a6\u309b"  # ウ゛

# ひらがなブロック（U+3041-U+309F）。「ひらがな候補が1件も無い」ことを機械的に
# 判定するために使う（test_symbol_number.py の同名の補助の書き写し）。
_HIRAGANA_RANGE = range(0x3041, 0x30A0)


def _contains_hiragana(text: str) -> bool:
    return any(ord(ch) in _HIRAGANA_RANGE for ch in text)


def _convert_and_check_committed(conn, addr, queue, romaji, expected_first_preedit):
    """ローマ字を送りCtrl-Jで確定表示状態に入る。D-47/D-48の共通不変条件
    （プリエディットが期待の第1候補、CommitString未達、候補0件）を確認して
    キューをクリアする。
    """
    assert all(send_text(conn, addr, romaji)), f"{romaji} の全キーが handled=True であるべき"
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step = drain_all(conn, queue, settle=0.1)
    assert step["UpdateFormattedPreedit"][-1].body[0] == [(expected_first_preedit, 0)], (
        f"{romaji}: Ctrl-J直後のプリエディットが期待値と不一致"
    )
    assert "CommitString" not in step, f"{romaji}: Ctrl-J直後にCommitStringが出てはいけない（D-47）"
    candidates, _cursor = candidates_from_client_side_ui(step["UpdateClientSideUI"][-1])
    assert candidates == [], f"{romaji}: 確定表示状態で候補ウィンドウが出ている: {candidates}"
    queue.clear()


def _enter_reselect(conn, addr, queue):
    """確定表示状態から再Ctrl-Jで選び直しモードへ入り、候補列とカーソルを返す
    （D-06/D-09。begin_reselectは選択位置を進めないのでcursorは常に0）。
    """
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    sig = drain_until(conn, queue, "UpdateClientSideUI")
    candidates, cursor = candidates_from_client_side_ui(sig)
    queue.clear()
    return candidates, cursor


@pytest.mark.e2e
def test_Vaiorinのカタカナ候補がヴァイオリンになる(sekka_session):
    """打鍵列 `Vaiorin C-j C-j C-k`（ROMA-02 / D-207）。

    ひらがなの第1候補は「う゛ぁいおりん」の2文字形のまま、選び直しの候補列には
    1文字の「ヴ」で始まる「ヴァイオリン」とひらがなの両方が並び、「ウ」＋濁点に
    なったカタカナ候補は1つも無い。Ctrl-K でプリエディットが「ヴァイオリン」になる。
    """
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    _convert_and_check_committed(conn, addr, queue, "Vaiorin", _VAIORIN_HIRAGANA)

    candidates, _cursor = _enter_reselect(conn, addr, queue)
    assert _VAIORIN_KATAKANA in candidates, f"ヴァイオリンが候補列に無い: {candidates}"
    assert _VAIORIN_HIRAGANA in candidates, f"ひらがな候補が候補列に無い: {candidates}"
    uncomposed = [c for c in candidates if _UNCOMPOSED_KATAKANA_VU in c]
    assert uncomposed == [], f"「ウ」＋濁点の候補が残っている: {uncomposed}"

    assert process_key(conn, addr, KEYSYM["k"], state=CONTROL) is True
    step = drain_all(conn, queue, settle=0.1)
    preedit = step["UpdateFormattedPreedit"][-1].body[0]
    assert preedit == [(_VAIORIN_KATAKANA, 0)], f"Ctrl-K後のプリエディットが不一致: {preedit}"
    assert ord(preedit[0][0][0]) == 0x30F4, "先頭は1文字の ヴ (U+30F4) であるべき"


@pytest.mark.e2e
def test_tyeがちぇに変換される(sekka_session):
    """打鍵列 `tye C-j C-j`（ROMA-01 / D-205）。

    Phase 10 の実機 UAT で「ちぇ にならない」と報告された打鍵そのもの。-ye 拗音の
    規則が足されたので、Ctrl-J 直後のプリエディットは「ちぇ」になり、選び直しの
    候補列にはカタカナの「チェ」と半角英字の `tye` が残る。
    """
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    _convert_and_check_committed(conn, addr, queue, "tye", "ちぇ")

    candidates, _cursor = _enter_reselect(conn, addr, queue)
    assert "チェ" in candidates, f"チェが候補列に無い: {candidates}"
    assert "tye" in candidates, f"半角英字 tye が候補列に無い: {candidates}"


@pytest.mark.e2e
def test_小文字のjavaがCtrlJでひらがな候補になりCtrlLで半角英字を選べる(sekka_session):
    """打鍵列 `java C-j C-j C-l`（D-212）。

    v1.3 までの `java` は Symbol で、第1候補は全角英字だった。v 行の規則の追加で
    小文字だけの入力が綴りきれるようになり、HiraganaConvertible に移って第1候補が
    ひらがなの「じゃ」＋「う゛」(U+3046 U+309B)＋「ぁ」になる。この移動は D-212 で
    受け入れたもの。Ctrl-J を押さずに打つ場合は変わらない。半角英字は候補列に残り、
    Ctrl-L で選べる。
    """
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    expected_hiragana = "じゃ\u3046\u309b\u3041"
    expected_katakana = "ジャ\u30f4ァ"

    _convert_and_check_committed(conn, addr, queue, "java", expected_hiragana)

    candidates, _cursor = _enter_reselect(conn, addr, queue)
    assert "java" in candidates, f"半角英字 java が候補列に無い: {candidates}"
    assert "ｊａｖａ" in candidates, f"全角英字 java が候補列に無い: {candidates}"
    assert expected_katakana in candidates, f"ジャヴァが候補列に無い: {candidates}"

    assert process_key(conn, addr, KEYSYM["l"], state=CONTROL) is True
    step = drain_all(conn, queue, settle=0.1)
    preedit = step["UpdateFormattedPreedit"][-1].body[0]
    assert preedit == [("java", 0)], f"Ctrl-L後のプリエディットが半角英字でない: {preedit}"


@pytest.mark.e2e
def test_vimは小文字でもSymbolのまま全角英字が第1候補(sekka_session):
    """打鍵列 `vim C-j C-j`（D-212）。

    末尾の `m` が綴りきれないので、小文字だけの入力でも Symbol のまま。第1候補は
    全角英字の `ｖｉｍ` で、記号の分岐はひらがな候補もあいまい検索も作らない（D-23）
    ので、候補列にひらがなを含むものは1つも無い。
    """
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    _convert_and_check_committed(conn, addr, queue, "vim", "ｖｉｍ")

    candidates, _cursor = _enter_reselect(conn, addr, queue)
    assert "vim" in candidates, f"半角英字 vim が候補列に無い: {candidates}"
    hiragana = [c for c in candidates if _contains_hiragana(c)]
    assert hiragana == [], f"Symbol なのにひらがなを含む候補がある: {hiragana}"
