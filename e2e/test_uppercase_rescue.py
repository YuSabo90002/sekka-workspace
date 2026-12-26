"""先頭2文字が大文字の入力（`KAnji`）の救済（M001 SC1〜SC4）の隔離DBus E2E。

`Kanji` のつもりで Shift を押しすぎた `KAnji` を、SKK と同じ規則（語幹から完成した
かながまだ1文字も無いときの大文字は送り仮名の開始にしない）で `Kanji` と同じ変換に
する。観測点は隔離DBus上の Sekka 側の出力で、UpdateFormattedPreedit（Ctrl-J 後の
第1候補）、CommitString（アプリに実際に届いた文字列）、UpdateClientSideUI の
body[2]（auxUp のリアルタイムガイド）の3つ。実機の fcitx5 には触れない
（`sekka_session_factory` が隔離HOME・隔離DBusで起動する）。

辞書は専用のミニ辞書 `e2e/fixtures/uppercase-rescue-dict.skk`（`conftest.py` の
`uppercase_rescue_dict_db`）。どの見出しも候補は1つなので、同じセッションで先に
確定した語の学習が後の第1候補を動かさない。

比べ方: 救済の対象の入力と、その2つ目の大文字を小文字にした入力を、1つのセッション
で続けて打つ。遅延コミットなので、Ctrl-J 後の第1候補は preedit に置かれ、続く1キー
（次の語の1文字目、最後は `d`）で CommitString として届く。SC1 は「同じであること」
と「期待の語であること」の両方を assert する（救済前の `KAnji` があいまい検索で
偶然同じ語を出しても、変更前のコードで緑にならないようにするため）。
"""

import pytest

from dbus_helpers import (
    CONTROL,
    KEYSYM,
    drain_all,
    process_key,
    send_text,
)

# dbus_helpers.KEYSYM に無いキーシンボル。X11 keysym は印字可能ASCII域で
# code point と一致する（`test_slash_separator.py` と同じ前提）。
KEY_SLASH = 0x2F


def _コミット列(step) -> list:
    """drain_all の結果から CommitString の中身（文字列）の列だけを取り出す。"""
    return [sig.body[0] for sig in step.get("CommitString", [])]


def _テキスト(segments) -> str:
    """`a(si)` のテキスト部分を連結する。"""
    return "".join(text for text, _flag in segments)


def _preedit(step):
    """UpdateFormattedPreedit があれば最後のテキスト、無ければ None を返す。"""
    signals = step.get("UpdateFormattedPreedit")
    if not signals:
        return None
    return _テキスト(signals[-1].body[0])


def _aux(step):
    """UpdateClientSideUI があれば最後の署名の auxUp（body[2]）のテキスト、
    無ければ None を返す。"""
    signals = step.get("UpdateClientSideUI")
    if not signals:
        return None
    return _テキスト(signals[-1].body[2])


def _打つ(session, keysym, state=0):
    """1キーを打って drain_all した結果を返し、キューをクリアする。"""
    handled = process_key(session.conn, session.addr, keysym, state=state)
    step = drain_all(session.conn, session.queue, settle=0.1)
    session.queue.clear()
    return handled, step


def _文字列を打つ(session, text):
    """文字列を1文字ずつ打つ。すべて handled=True であることを確認し、
    drain_all した結果を返してキューをクリアする。"""
    results = send_text(session.conn, session.addr, text)
    assert all(results), f"{text} の打鍵がすべて処理されませんでした: {results}"
    step = drain_all(session.conn, session.queue, settle=0.1)
    session.queue.clear()
    return step


def _続けて変換する(session, words):
    """`words` を1語ずつ「打つ → Ctrl-J」で変換し、語ごとに
    `(Ctrl-J 後の preedit, 続く1キーで届いた CommitString)` を返す。

    次の語の1文字目が前の語の第1候補を確定させる（遅延コミット）。最後の語は `d` で
    確定させる。
    """
    previews = []
    commits = []
    for word in words:
        step = _文字列を打つ(session, word)
        commits.extend(_コミット列(step))
        handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
        assert handled is True, f"{word}: Ctrl-J が消費されていない"
        assert _コミット列(step) == [], f"{word}: Ctrl-J で確定してはいけない"
        previews.append(_preedit(step))
    handled, step = _打つ(session, KEYSYM["d"])
    assert handled is True
    commits.extend(_コミット列(step))
    assert len(commits) == len(words), f"確定の数が語の数と合わない: {commits}"
    return list(zip(previews, commits))


# --- SC1: 子音だけの語幹の後の大文字は小文字とみなす ------------------------

SC1_CASES = [
    pytest.param("KAnji", "Kanji", "漢字", id="KAnji_Kanji_漢字"),
    pytest.param("SHIneru", "Shineru", "死ねる", id="SHIneru_Shineru_死ねる"),
    pytest.param("KYOu", "Kyou", "今日", id="KYOu_Kyou_今日"),
    pytest.param("NAka", "Naka", "中", id="NAka_Naka_中"),
    # E3: 条件に当たった最初の1文字（A）だけを直し、J の時点では判定し直して送り仮名。
    pytest.param("KAnJi", "KanJi", "感じ", id="KAnJi_KanJi_感じ"),
]


@pytest.mark.e2e
@pytest.mark.parametrize("typed, intended, expected", SC1_CASES)
def test_先頭2文字が大文字の入力は2文字目を小文字にした入力と同じ第1候補になる(
    sekka_session_factory, uppercase_rescue_dict_db, typed, intended, expected
):
    """打鍵列: `<typed>` `Ctrl-J` `<intended>` `Ctrl-J` `d`（SC1 / E2 / E3）。"""
    session = sekka_session_factory(dict_path=uppercase_rescue_dict_db)

    (typed_preedit, typed_commit), (intended_preedit, intended_commit) = _続けて変換する(
        session, [typed, intended]
    )

    assert intended_preedit == expected, (
        f"前提が崩れている: {intended} の第1候補が {expected} でない: 実測 {intended_preedit!r}"
    )
    assert typed_preedit == intended_preedit, (
        f"{typed} の第1候補（preedit）が {intended} と違う: "
        f"{typed_preedit!r} != {intended_preedit!r}"
    )
    assert typed_commit == intended_commit == expected, (
        f"{typed} の確定（CommitString）が {intended} と違うか、{expected} でない: "
        f"{typed_commit!r} / {intended_commit!r}"
    )


# --- SC2: 語幹にかながあれば従来どおり送りあり ------------------------------


@pytest.mark.e2e
def test_語幹にかながある入力の送りあり変換は変わらない(
    sekka_session_factory, uppercase_rescue_dict_db
):
    """打鍵列: `A U` `Ctrl-J` `O k o n a U` `Ctrl-J` `K a n J i` `Ctrl-J` `d`（SC2 / E1）。"""
    session = sekka_session_factory(dict_path=uppercase_rescue_dict_db)

    results = _続けて変換する(session, ["AU", "OkonaU", "KanJi"])

    assert results == [("合う", "合う"), ("行う", "行う"), ("感じ", "感じ")], (
        f"送りありの第1候補が変わった: 実測 {results}"
    )


# --- 促音: 重ねた子音のどちらを大文字にするかで「っ」の入る側が決まる --------


@pytest.mark.e2e
def test_重ねた子音の大文字の位置で促音が語幹か送り仮名かに分かれる(
    sekka_session_factory, uppercase_rescue_dict_db
):
    """打鍵列: `N e s S u r u` `Ctrl-J` `N e S s u r u` `Ctrl-J` `K a T t a` `Ctrl-J` `d`。

    SKK と同じく、2つ目が大文字なら「っ」は語幹（`ねっs`）、1つ目なら送り仮名（`ねs`）。
    """
    session = sekka_session_factory(dict_path=uppercase_rescue_dict_db)

    results = _続けて変換する(session, ["NesSuru", "NeSsuru", "KaTta"])

    assert results == [
        ("熱する", "熱する"),
        ("寝っする", "寝っする"),
        ("買った", "買った"),
    ], f"促音の入る側が違う: 実測 {results}"


# --- SC3: リアルタイムガイドと `/` 区切りでも同じに効く ---------------------


@pytest.mark.e2e
def test_リアルタイムガイドでもKAnjiはKanjiと同じ第1候補を出す(
    sekka_session_factory, uppercase_rescue_dict_db
):
    """打鍵列: `Ctrl-J`（素通し） `K A n j i` `Ctrl-J` `K a n j i`（SC3）。

    素通しの Ctrl-J で30秒の窓が開く。`KAnji` を打つと auxUp に `漢字`。Ctrl-J で
    変換した後に `Kanji` を打つと、`漢字` が1回確定して auxUp は同じ `漢字` になる。
    """
    session = sekka_session_factory(dict_path=uppercase_rescue_dict_db)

    handled, _step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is False, "バッファが空の Ctrl-J は素通しのはず"

    step = _文字列を打つ(session, "KAnji")
    typed_aux = _aux(step)

    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is True

    step = _文字列を打つ(session, "Kanji")
    intended_aux = _aux(step)

    assert intended_aux == "漢字", f"前提が崩れている: Kanji のガイドが 漢字 でない: {intended_aux!r}"
    assert typed_aux == intended_aux, (
        f"KAnji のガイドが Kanji と違う: {typed_aux!r} != {intended_aux!r}"
    )


@pytest.mark.e2e
def test_スラッシュ区切りの後でもKAnjiはKanjiと同じ確定結果になる(
    sekka_session_factory, uppercase_rescue_dict_db
):
    """打鍵列: `L i n u x / K A n j i Ctrl-J L i n u x / K a n j i Ctrl-J d`（SC3）。

    `/` の時点で「Linux」が確定し、後ろだけが変換される。`Linux/KAnji` と
    `Linux/Kanji` の確定結果がどちらも「Linux漢字」になる。
    """
    session = sekka_session_factory(dict_path=uppercase_rescue_dict_db)

    commits = []
    for word in ("KAnji", "Kanji"):
        step = _文字列を打つ(session, "Linux")
        commits.extend(_コミット列(step))
        handled, step = _打つ(session, KEY_SLASH)
        assert handled is True
        commits.extend(_コミット列(step))
        step = _文字列を打つ(session, word)
        commits.extend(_コミット列(step))
        handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
        assert handled is True
        commits.extend(_コミット列(step))
    handled, step = _打つ(session, KEYSYM["d"])
    assert handled is True
    commits.extend(_コミット列(step))

    assert len(commits) == 4, f"確定の数が想定と違う: {commits}"
    typed = "".join(commits[:2])
    intended = "".join(commits[2:])
    assert intended == "Linux漢字", f"前提が崩れている: Linux/Kanji の確定が {intended!r}"
    assert typed == intended, f"Linux/KAnji の確定が Linux/Kanji と違う: {typed!r} != {intended!r}"


# --- SC4: 打った文字そのものは書き換えない ----------------------------------


@pytest.mark.e2e
def test_KAnjiの半角英字とローマ字のままの確定は打ったとおりのKAnjiになる(
    sekka_session_factory, uppercase_rescue_dict_db
):
    """打鍵列: `K A n j i Ctrl-J Ctrl-J Ctrl-L Enter` `K A n j i Ctrl-G`（SC4 / N1）。

    選び直しで Ctrl-L（半角英字）を選んで Enter を押すと、その場で `KAnji` が届き、
    Enter がアプリへ渡る（M013）。ローマ字を打ったまま Ctrl-G で確定すると `KAnji` が届く（救済は大文字を
    小文字に書き換えない）。
    """
    session = sekka_session_factory(dict_path=uppercase_rescue_dict_db)

    _文字列を打つ(session, "KAnji")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is True
    assert _preedit(step) == "漢字", f"KAnji の第1候補が漢字でない: 実測 {_preedit(step)!r}"
    handled, _step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled is True
    handled, step = _打つ(session, KEYSYM["l"], state=CONTROL)
    assert handled is True
    assert _preedit(step) == "KAnji", f"Ctrl-L の半角英字が打った文字と違う: {_preedit(step)!r}"
    handled, step = _打つ(session, KEYSYM["Return"])
    assert handled is True

    # M013: 選び直し中の Enter は選んでいる候補をその場で確定し、Enter をアプリへ渡す。
    assert _コミット列(step) == ["KAnji"], f"半角英字の確定が KAnji でない: {_コミット列(step)}"
    assert len(step.get("ForwardKey", [])) == 1, "選び直し中の Enter が転送されていない"

    step = _文字列を打つ(session, "KAnji")
    assert _コミット列(step) == [], f"確定済みの語が次の打鍵で再び確定した: {_コミット列(step)}"

    handled, step = _打つ(session, KEYSYM["g"], state=CONTROL)
    assert handled is True
    assert _コミット列(step) == ["KAnji"], (
        f"Ctrl-G でローマ字のまま確定した結果が KAnji でない: {_コミット列(step)}"
    )
