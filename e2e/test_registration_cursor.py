"""単語登録のポップアップのカーソル（M004、SC1〜SC3・E1〜E6・N1。M007 で打ちかけ・
変換中のカーソルキーを「先に確定してから動く」に変えた）の隔離DBus E2E。

観測点:
- UpdateClientSideUI（ポップアップ = panel）。body[0] が preedit（組み立て中の
  単語）、body[1] が preedit のカーソル（UTF-8 のバイト位置）、body[2] が
  auxUp、body[4] が候補。
- UpdateFormattedPreedit（アプリの入力位置 = client preedit）。
- CommitString / ForwardKey（アプリへ何が出たか）。

補助関数は `e2e/test_word_registration.py` と同じ形のものをこのファイルの中に
書いた（既存のファイルは変えない）。
"""

import pytest

from conftest import convert_skk_dictionary
from dbus_helpers import (
    CONTROL,
    KEYSYM,
    candidates_from_client_side_ui,
    drain_all,
    process_key,
    send_text,
)

KEY_LEFT = 0xFF51
KEY_RIGHT = 0xFF53
KEY_HOME = 0xFF50
KEY_END = 0xFF57
KEY_DELETE = 0xFFFF
KEY_KP_LEFT = 0xFF96
KEY_KP_RIGHT = 0xFF98
KEY_KP_HOME = 0xFF95
KEY_KP_END = 0xFF9C
KEY_KP_DELETE = 0xFF9F

#: 登録中にカーソルを動かす・消すキー（修飾なし）。
_カーソルキー = [
    (KEY_LEFT, "Left"),
    (KEY_RIGHT, "Right"),
    (KEY_HOME, "Home"),
    (KEY_END, "End"),
    (KEY_DELETE, "Delete"),
]

# M004 の登録カーソル E2E 専用。石火・石の例に、E3 の多バイト文字（漢字・
# かな・全角記号・絵文字）の語を足した。
_CURSOR_DICT_SKK = """;; M004 の登録カーソル E2E 専用。
せっか /赤化/
せき /石/席/
か /火/
いし /石/
にほんご /日本語/
かな /かな/
きごう /＃/
えがお /😀/
"""


@pytest.fixture(scope="module")
def cursor_dict_db(sekka_dict_tool, tmp_path_factory):
    """`_CURSOR_DICT_SKK` を変換した辞書DBのパスを返す。"""
    out_dir = tmp_path_factory.mktemp("registration-cursor-dict")
    src = out_dir / "registration-cursor-dict.skk"
    src.write_text(_CURSOR_DICT_SKK, encoding="utf-8")
    return convert_skk_dictionary(
        sekka_dict_tool, src, out_dir / "registration-cursor-dict.db"
    )


def _コミット列(step) -> list:
    """drain_all の結果から CommitString のボディ列だけを取り出す。"""
    return [sig.body for sig in step.get("CommitString", [])]


def _テキスト(segments) -> str:
    """`a(si)` のテキスト部分を連結する。"""
    return "".join(text for text, _flag in segments)


def _client_preedit(step):
    """UpdateFormattedPreedit があれば最後の body[0]、無ければ None を返す。"""
    signals = step.get("UpdateFormattedPreedit")
    if not signals:
        return None
    return signals[-1].body[0]


def _panel(step):
    """UpdateClientSideUI の最後の署名から
    `(単語の文字列, カーソルのバイト位置, auxUp の文字列, 候補列, 選択位置)` を返す。
    署名が無ければ None を返す。"""
    signals = step.get("UpdateClientSideUI")
    if not signals:
        return None
    sig = signals[-1]
    body = sig.body
    candidates, selected = candidates_from_client_side_ui(sig)
    return (_テキスト(body[0]), body[1], _テキスト(body[2]), candidates, selected)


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


def _何も出ない(step, what):
    """CommitString も ForwardKey も出ていないことを確かめる。"""
    assert _コミット列(step) == [], f"{what}: CommitStringが出てはいけない: {_コミット列(step)}"
    assert "ForwardKey" not in step, f"{what}: ForwardKeyが出てはいけない"


def _キーを打って単語とカーソルを確かめる(session, keysym, word, cursor, what, state=0):
    """1キーを打ち、アプリへ何も出ず、ポップアップの単語とカーソルの
    バイト位置が期待どおりであることを確かめる。panel を返す。"""
    handled, step = _打つ(session, keysym, state=state)
    assert handled, what
    _何も出ない(step, what)
    panel = _panel(step)
    assert panel is not None, f"{what}: UpdateClientSideUI が届いていない"
    assert panel[0] == word, f"{what}: 単語の実測: {panel[0]!r}"
    assert panel[1] == cursor, f"{what}: カーソルの実測: {panel[1]} (単語 {panel[0]!r})"
    return panel


def _登録を始める(session) -> None:
    """`S e k k a C-j C-r` で読み「せっか」の登録を始める。ポップアップの
    単語は空で、カーソルは0。"""
    _文字列を打つ(session, "Sekka")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    handled, step = _打つ(session, KEYSYM["r"], state=CONTROL)
    assert handled
    _何も出ない(step, "C-r")
    panel = _panel(step)
    assert panel is not None
    assert panel[0] == "", f"実測: {panel[0]!r}"
    assert panel[2] == "登録 ", f"実測: {panel[2]!r}"


def _変換して単語に入れる(session, romaji, word, cursor) -> None:
    """`romaji C-j` で変換し、続けて `+ BackSpace` を打つ。`+` が変換の
    結果を単語のカーソルの位置へ確定させ（その後ろに `+` が入る）、
    BackSpace がその `+` を消すので、内側が空になり、変換の結果だけが
    カーソルの位置に残る。そのあとの単語とカーソルを確かめる。"""
    _文字列を打つ(session, romaji)
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    _何も出ない(step, f"{romaji} C-j")
    handled, step = _打つ(session, ord("+"))
    assert handled
    _何も出ない(step, f"{romaji} C-j +")
    _キーを打って単語とカーソルを確かめる(
        session, KEYSYM["BackSpace"], word, cursor, f"{romaji} C-j + BackSpace"
    )


@pytest.mark.e2e
def test_登録中の矢印とHomeEndでカーソルが動き入力と削除はカーソルの位置で行う(
    sekka_session_factory, cursor_dict_db
):
    """SC1: 打鍵列 `S e k k a C-j C-r K a C-j + BS Left Home S e k i C-j + End
    BS Left Left Delete Right Right`。← と → は1文字ずつ、Home と End は先頭と
    末尾へカーソルを動かす。打ったローマ字と変換の結果、印字可能文字は
    カーソルの位置に入り、カーソルはその後ろに移る。BackSpace はカーソルの
    前、Delete はカーソルの後ろの1文字を消す。どのキーもアプリへは何も出さない。
    """
    session = sekka_session_factory(dict_path=cursor_dict_db)
    _登録を始める(session)

    _変換して単語に入れる(session, "Ka", "火", 3)
    _キーを打って単語とカーソルを確かめる(session, KEY_LEFT, "火", 0, "Left")
    _キーを打って単語とカーソルを確かめる(session, KEY_RIGHT, "火", 3, "Right")
    _キーを打って単語とカーソルを確かめる(session, KEY_HOME, "火", 0, "Home")

    # 打ちかけのローマ字はカーソルの位置に出て、表示のカーソルはその後ろ。
    step = _文字列を打つ(session, "Seki")
    _何も出ない(step, "Seki")
    panel = _panel(step)
    assert panel is not None
    assert panel[0] == "Seki火", f"実測: {panel[0]!r}"
    assert panel[1] == 4, f"実測: {panel[1]}"

    # 変換の候補もカーソルの位置に出る。
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    _何も出ない(step, "Seki C-j")
    panel = _panel(step)
    assert panel is not None
    assert panel[0] == "石火", f"実測: {panel[0]!r}"
    assert panel[1] == 3, f"実測: {panel[1]}"

    # 印字可能文字は変換の結果を確定させ、その後ろ（カーソルの位置）に入る。
    _キーを打って単語とカーソルを確かめる(session, ord("+"), "石+火", 4, "+")
    _キーを打って単語とカーソルを確かめる(session, KEY_END, "石+火", 7, "End")
    _キーを打って単語とカーソルを確かめる(
        session, KEYSYM["BackSpace"], "石+", 4, "末尾のBackSpace"
    )
    _キーを打って単語とカーソルを確かめる(session, KEY_LEFT, "石+", 3, "Left")
    _キーを打って単語とカーソルを確かめる(session, KEY_LEFT, "石+", 0, "Left")
    _キーを打って単語とカーソルを確かめる(session, KEY_DELETE, "+", 0, "先頭のDelete")
    _キーを打って単語とカーソルを確かめる(session, KEY_RIGHT, "+", 1, "Right")

    # 途中の BackSpace はカーソルの前の1文字を消す。
    _キーを打って単語とカーソルを確かめる(session, KEY_HOME, "+", 0, "Home")
    _キーを打って単語とカーソルを確かめる(session, ord("#"), "#+", 1, "#")
    _キーを打って単語とカーソルを確かめる(session, ord("#"), "##+", 2, "#")
    _キーを打って単語とカーソルを確かめる(
        session, KEYSYM["BackSpace"], "#+", 1, "途中のBackSpace"
    )
    _キーを打って単語とカーソルを確かめる(session, KEY_DELETE, "#", 1, "途中のDelete")


@pytest.mark.e2e
def test_登録中の単語の端と空の単語ではカーソルキーが何も変えない(
    sekka_session_factory, cursor_dict_db
):
    """E1・E2・E6: 空の単語での ←/→/Home/End/Delete/BackSpace、末尾での →・
    Delete・End のくり返し、先頭での ←・BackSpace・Home のくり返しは、単語も
    カーソルも変えず、アプリへ何も出さない。"""
    session = sekka_session_factory(dict_path=cursor_dict_db)
    _登録を始める(session)

    # E2: 空の単語。
    for keysym, name in _カーソルキー + [(KEYSYM["BackSpace"], "BackSpace")]:
        _キーを打って単語とカーソルを確かめる(session, keysym, "", 0, f"空の単語で{name}")

    _変換して単語に入れる(session, "Seki", "石", 3)
    _キーを打って単語とカーソルを確かめる(session, ord("+"), "石+", 4, "+")

    # E1・E6: 末尾。
    for keysym, name in [
        (KEY_RIGHT, "末尾のRight"),
        (KEY_DELETE, "末尾のDelete"),
        (KEY_END, "末尾のEnd"),
        (KEY_END, "End のくり返し"),
    ]:
        _キーを打って単語とカーソルを確かめる(session, keysym, "石+", 4, name)

    _キーを打って単語とカーソルを確かめる(session, KEY_HOME, "石+", 0, "Home")

    # E1・E6: 先頭。
    for keysym, name in [
        (KEY_HOME, "Home のくり返し"),
        (KEY_LEFT, "先頭のLeft"),
        (KEYSYM["BackSpace"], "先頭のBackSpace"),
    ]:
        _キーを打って単語とカーソルを確かめる(session, keysym, "石+", 0, name)

    # 読み（アプリの入力位置）も変わっていない。
    handled, step = _打つ(session, KEY_LEFT)
    assert handled
    client_preedit = _client_preedit(step)
    if client_preedit is not None:
        assert _テキスト(client_preedit) == "せっか", f"実測: {client_preedit}"


#: 打ちかけ・変換の表示・候補の選択中に押すカーソルキー（テンキーを含む）と、
#: `test_登録中の打ちかけや変換中のカーソルキーは先に確定してから動く` での期待値。
#: 各行は (keysym, 名前, [(打ちかけの後の単語, カーソル), (変換の表示の後の単語, カーソル),
#: (候補の選択中の後の単語, カーソル)])。カーソルは UTF-8 のバイト位置。
#: M013: 選び直し中に1つずつ動くキーが無くなった（Ctrl-J はページ送り）ので、候補の
#: 選択中は候補ウィンドウを開いた直後に選んでいる第1候補「石」で確かめる。
_確定してから動く期待値 = [
    (KEY_LEFT, "Left", [("+Ka#", 2), ("+K石a#", 2), ("+K石石a#", 2)]),
    (KEY_KP_LEFT, "KP_Left", [("+Ka#", 2), ("+K石a#", 2), ("+K石石a#", 2)]),
    (KEY_RIGHT, "Right", [("+Ka#", 4), ("+Ka#石", 7), ("+Ka#石石", 10)]),
    (KEY_KP_RIGHT, "KP_Right", [("+Ka#", 4), ("+Ka#石", 7), ("+Ka#石石", 10)]),
    (KEY_HOME, "Home", [("+Ka#", 0), ("石+Ka#", 0), ("石石+Ka#", 0)]),
    (KEY_KP_HOME, "KP_Home", [("+Ka#", 0), ("石+Ka#", 0), ("石石+Ka#", 0)]),
    (KEY_END, "End", [("+Ka#", 4), ("+Ka#石", 7), ("+Ka#石石", 10)]),
    (KEY_KP_END, "KP_End", [("+Ka#", 4), ("+Ka#石", 7), ("+Ka#石石", 10)]),
    (KEY_DELETE, "Delete", [("+Ka", 3), ("+Ka石", 6), ("+Ka石石", 9)]),
    (KEY_KP_DELETE, "KP_Delete", [("+Ka", 3), ("+Ka石", 6), ("+Ka石石", 9)]),
]


@pytest.mark.e2e
@pytest.mark.parametrize(
    "keysym, name, expected",
    _確定してから動く期待値,
    ids=[name for _k, name, _e in _確定してから動く期待値],
)
def test_登録中の打ちかけや変換中のカーソルキーは先に確定してから動く(
    sekka_session_factory, cursor_dict_db, keysym, name, expected
):
    """SC1・E1〜E3・N2（M007）: 単語 `+#` の途中（カーソル1）で、ローマ字の
    打ちかけ（`K a`）・変換の表示（`S e k i C-j` の「石」）・候補の選択中
    （`S e k i C-j C-j` で開いた候補ウィンドウで選んでいる「石」）のそれぞれで ←/→/Home/End/Delete
    （テンキーを含む）を押す。どの状態でも、まず次の字を打ったときと同じもの
    （打ちかけはそのままのローマ字、変換の表示はその候補、候補の選択中は
    選んでいる候補）がカーソルの位置に確定してカーソルはその後ろに移り、
    続けてそのキーが何も表示していないときと同じ動きをする（← は確定した語の
    後ろから1文字だけ戻る、末尾の →・End・Delete は確定のほか何も変えない）。
    アプリへは何も出ず、最後の Enter で見えている単語どおりに確定する。"""
    session = sekka_session_factory(dict_path=cursor_dict_db)
    _登録を始める(session)

    _キーを打って単語とカーソルを確かめる(session, ord("+"), "+", 1, "+")
    _キーを打って単語とカーソルを確かめる(session, ord("#"), "+#", 2, "#")
    _キーを打って単語とカーソルを確かめる(session, KEY_LEFT, "+#", 1, "Left")

    # ローマ字の打ちかけ。
    step = _文字列を打つ(session, "Ka")
    _何も出ない(step, "Ka")
    panel = _panel(step)
    assert panel is not None
    assert panel[0] == "+Ka#", f"実測: {panel[0]!r}"
    word, cursor = expected[0]
    _キーを打って単語とカーソルを確かめる(session, keysym, word, cursor, f"打ちかけ中の{name}")

    # 変換の表示（確定表示）。
    _文字列を打つ(session, "Seki")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    _何も出ない(step, "Seki C-j")
    word, cursor = expected[1]
    _キーを打って単語とカーソルを確かめる(
        session, keysym, word, cursor, f"変換の表示中の{name}"
    )

    # 候補の選択中。候補ウィンドウを開いて第1候補「石」を選んだまま押す。
    _文字列を打つ(session, "Seki")
    for _ in range(2):
        handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
        assert handled
    panel = _panel(step)
    assert panel is not None
    assert panel[3][:2] == ["石", "席"], f"実測: {panel[3]}"
    assert panel[4] == 0, f"実測: {panel[4]}"
    word, cursor = expected[2]
    panel = _キーを打って単語とカーソルを確かめる(
        session, keysym, word, cursor, f"候補の選択中の{name}"
    )
    assert panel[3] == [], f"{name}: 候補のウィンドウは閉じているはず: {panel[3]}"

    # 登録は続いていて、Enter で見えている単語どおりに確定する。
    assert panel[2] == "登録 ", f"登録は続いているはず: {panel[2]!r}"
    handled, step = _打つ(session, KEYSYM["Return"])
    assert handled
    assert _コミット列(step) == [(word,)], f"実測: {_コミット列(step)}"
    assert "ForwardKey" not in step


@pytest.mark.e2e
def test_フル辞書で語を変換してから左で手前に戻り日本を入れると日本語が登録される(
    sekka_session_factory, fulldict_db
):
    """SC1 の例（M007、フル辞書・学習の無い隔離プロファイル）: 読み「せっか」の
    登録中に `G o C-j`（「語」）`Left` `N i h o n C-j`（「日本」）`Enter` と打つ。
    ← で「語」が確定してカーソルが「語」の手前（0）に動き、「日本」がそこに
    入って「日本語」が登録・確定され、次の `S e k k a C-j` で第1候補になる。
    第1候補 `Go` → 語・`Nihon` → 日本・`Sekka` → 石化 は inspect-candidates で
    確かめた。"""
    session = sekka_session_factory(dict_path=fulldict_db)
    _登録を始める(session)

    _文字列を打つ(session, "Go")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    _何も出ない(step, "Go C-j")
    panel = _panel(step)
    assert panel is not None
    assert panel[0] == "語", f"実測: {panel[0]!r}"
    assert panel[1] == 3, f"実測: {panel[1]}"

    _キーを打って単語とカーソルを確かめる(session, KEY_LEFT, "語", 0, "Left")

    _文字列を打つ(session, "Nihon")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    _何も出ない(step, "Nihon C-j")
    panel = _panel(step)
    assert panel is not None
    assert panel[0] == "日本語", f"実測: {panel[0]!r}"
    assert panel[1] == 6, f"実測: {panel[1]}"

    handled, step = _打つ(session, KEYSYM["Return"])
    assert handled
    assert _コミット列(step) == [("日本語",)], f"実測: {_コミット列(step)}"
    assert "ForwardKey" not in step

    _文字列を打つ(session, "Sekka")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    client_preedit = _client_preedit(step)
    assert client_preedit is not None
    assert _テキスト(client_preedit) == "日本語", f"実測: {client_preedit}"


@pytest.mark.e2e
def test_カーソルの位置に入れた語が見えているとおりに登録され第1候補になる(
    sekka_session_factory, cursor_dict_db
):
    """SC3・E5: 打鍵列 `S e k k a C-j C-r K a C-j + BS Home S e k i C-j + BS
    Enter`、続けて `S e k k a C-j`。「火」の前に「石」を入れて見えている
    「石火」が Enter でそのまま登録・確定され、次の変換で第1候補になる。"""
    session = sekka_session_factory(dict_path=cursor_dict_db)
    _登録を始める(session)

    _変換して単語に入れる(session, "Ka", "火", 3)
    _キーを打って単語とカーソルを確かめる(session, KEY_HOME, "火", 0, "Home")
    _変換して単語に入れる(session, "Seki", "石火", 3)

    handled, step = _打つ(session, KEYSYM["Return"])
    assert handled
    assert _コミット列(step) == [("石火",)], f"実測: {_コミット列(step)}"
    assert "ForwardKey" not in step

    _文字列を打つ(session, "Sekka")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    client_preedit = _client_preedit(step)
    assert client_preedit is not None
    assert _テキスト(client_preedit) == "石火", f"実測: {client_preedit}"


@pytest.mark.e2e
@pytest.mark.parametrize(
    "keysym, state",
    [
        pytest.param(KEYSYM["Escape"], 0, id="Esc"),
        pytest.param(KEYSYM["g"], CONTROL, id="Ctrl-G"),
    ],
)
def test_カーソルを動かしたあとの取り消しは登録前の表示に戻る(
    sekka_session_factory, cursor_dict_db, keysym, state
):
    """SC3: カーソルを動かして途中に入れたあとでも、Esc・Ctrl-G で登録を
    やめると、今までどおり何も確定せず登録前の表示（赤化）に戻る。"""
    session = sekka_session_factory(dict_path=cursor_dict_db)
    _登録を始める(session)

    _変換して単語に入れる(session, "Ka", "火", 3)
    _キーを打って単語とカーソルを確かめる(session, KEY_LEFT, "火", 0, "Left")
    _キーを打って単語とカーソルを確かめる(session, ord("+"), "+火", 1, "+")

    handled, step = _打つ(session, keysym, state=state)
    assert handled
    _何も出ない(step, "取り消し")
    client_preedit = _client_preedit(step)
    assert client_preedit is not None
    assert _テキスト(client_preedit) == "赤化", f"実測: {client_preedit}"
    panel = _panel(step)
    assert panel is not None
    assert panel[2] == "", f"実測: {panel[2]!r}"


@pytest.mark.e2e
def test_再帰登録で内側の語が外側の段のカーソルの位置に入る(
    sekka_session_factory, cursor_dict_db
):
    """SC3・E4: 打鍵列 `S e k k a C-j C-r K a C-j + BS Home S e k i C-j C-r
    I s h i C-j Left Enter Enter`。外側の段の単語「火」の先頭にカーソルを置いて
    から入れ子の登録に入る。内側の段は自分のカーソル（0から）を持ち、内側で
    登録を終えた「石」は外側の段のカーソルの位置に入って、外側のカーソルは
    その後ろに移る。外側の Enter で「石火」だけが確定する。"""
    session = sekka_session_factory(dict_path=cursor_dict_db)
    _登録を始める(session)

    _変換して単語に入れる(session, "Ka", "火", 3)
    _キーを打って単語とカーソルを確かめる(session, KEY_HOME, "火", 0, "Home")

    _文字列を打つ(session, "Seki")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    handled, step = _打つ(session, KEYSYM["r"], state=CONTROL)
    assert handled
    _何も出ない(step, "2段目のC-r")
    panel = _panel(step)
    assert panel is not None
    assert panel[2] == "せき 登録 ", f"実測: {panel[2]!r}"
    assert panel[0] == "", f"内側の段の単語は空のはず: {panel[0]!r}"
    assert panel[1] == 0, f"実測: {panel[1]}"

    _文字列を打つ(session, "Ishi")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    panel = _panel(step)
    assert panel is not None
    assert panel[0] == "石", f"実測: {panel[0]!r}"

    # 内側の段の Enter。
    handled, step = _打つ(session, KEYSYM["Return"])
    assert handled
    _何も出ない(step, "内側のEnter")
    panel = _panel(step)
    assert panel is not None
    assert panel[2] == "登録 ", f"実測: {panel[2]!r}"
    assert panel[0] == "石火", f"実測: {panel[0]!r}"
    assert panel[1] == 3, f"外側のカーソルは「石」の後ろのはず: {panel[1]}"

    # 外側の Enter: 「石火」だけが確定する。
    handled, step = _打つ(session, KEYSYM["Return"])
    assert handled
    assert _コミット列(step) == [("石火",)], f"実測: {_コミット列(step)}"
    assert "ForwardKey" not in step


@pytest.mark.e2e
def test_E3_多バイト文字を混ぜた単語でカーソルのバイト位置と文字列が崩れない(
    sekka_session_factory, cursor_dict_db
):
    """E3（held-out）: カーソルは Unicode のコードポイント単位で動き、
    ポップアップのカーソルにはその位置までの UTF-8 のバイト数が渡る。
    漢字（日本語）・かな（かな）・全角記号（＃）・絵文字（😀、4バイト）を
    混ぜた単語で、移動・挿入・BackSpace・Delete のあとの文字列とカーソルの
    バイト位置を確かめ、最後に Enter で見えている単語どおりに確定する。

    バイト位置: 日(0)本(3)語(6)か(9)な(12)＃(15)😀(18) 末尾(22)。
    """
    session = sekka_session_factory(dict_path=cursor_dict_db)
    _登録を始める(session)

    for romaji, kana_word in [
        ("Nihongo", "日本語"),
        ("Kana", "かな"),
        ("Kigou", "＃"),
        ("Egao", "😀"),
    ]:
        _文字列を打つ(session, romaji)
        handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
        assert handled
        _何も出ない(step, f"{romaji} C-j")
        panel = _panel(step)
        assert panel is not None
        assert panel[0].endswith(kana_word), f"{romaji}: 実測: {panel[0]!r}"
    _キーを打って単語とカーソルを確かめる(session, ord("+"), "日本語かな＃😀+", 23, "+")
    _キーを打って単語とカーソルを確かめる(
        session, KEYSYM["BackSpace"], "日本語かな＃😀", 22, "BackSpace"
    )

    for keysym, word, cursor, what in [
        (KEY_LEFT, "日本語かな＃😀", 18, "絵文字の前へLeft"),
        (KEY_LEFT, "日本語かな＃😀", 15, "全角記号の前へLeft"),
        (KEY_DELETE, "日本語かな😀", 15, "全角記号をDelete"),
        (KEYSYM["BackSpace"], "日本語か😀", 12, "かなをBackSpace"),
        (KEY_HOME, "日本語か😀", 0, "Home"),
        (KEY_RIGHT, "日本語か😀", 3, "Right"),
        (KEY_RIGHT, "日本語か😀", 6, "Right"),
    ]:
        _キーを打って単語とカーソルを確かめる(session, keysym, word, cursor, what)

    # 絵文字を途中に入れる。変換の表示中のカーソルは候補の後ろ。
    _文字列を打つ(session, "Egao")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    panel = _panel(step)
    assert panel is not None
    assert panel[0] == "日本😀語か😀", f"実測: {panel[0]!r}"
    assert panel[1] == 10, f"実測: {panel[1]}"
    _キーを打って単語とカーソルを確かめる(session, ord("+"), "日本😀+語か😀", 11, "+")
    _キーを打って単語とカーソルを確かめる(
        session, KEYSYM["BackSpace"], "日本😀語か😀", 10, "BackSpace"
    )

    for keysym, word, cursor, what in [
        (KEY_LEFT, "日本😀語か😀", 6, "絵文字の前へLeft"),
        (KEY_RIGHT, "日本😀語か😀", 10, "絵文字の後ろへRight"),
        (KEY_END, "日本😀語か😀", 20, "End"),
        (KEY_LEFT, "日本😀語か😀", 16, "末尾の絵文字の前へLeft"),
        (KEYSYM["BackSpace"], "日本😀語😀", 13, "かなをBackSpace"),
        (KEY_DELETE, "日本😀語", 13, "末尾の絵文字をDelete"),
    ]:
        _キーを打って単語とカーソルを確かめる(session, keysym, word, cursor, what)

    handled, step = _打つ(session, KEYSYM["Return"])
    assert handled
    assert _コミット列(step) == [("日本😀語",)], f"実測: {_コミット列(step)}"
    assert "ForwardKey" not in step


@pytest.mark.e2e
@pytest.mark.parametrize("keysym, name", _カーソルキー, ids=[n for _k, n in _カーソルキー])
def test_登録していないときのカーソルキーは今までどおりアプリに渡る(
    sekka_session_factory, cursor_dict_db, keysym, name
):
    """N1: 登録していないとき、確定表示中に ←/→/Home/End/Delete を押すと、
    今までどおり候補を確定してからそのキーをアプリへ渡す（ForwardKey）。"""
    session = sekka_session_factory(dict_path=cursor_dict_db)

    _文字列を打つ(session, "Sekka")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    assert _コミット列(step) == []

    handled, step = _打つ(session, keysym)
    assert handled, name
    assert _コミット列(step) == [("赤化",)], f"{name}: 実測: {_コミット列(step)}"
    assert "ForwardKey" in step, f"{name}: ForwardKeyが届いていない"
