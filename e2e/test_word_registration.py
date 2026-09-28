"""単語登録（Phase 10、REG-01〜10）の隔離DBus E2E（トレーサー）。

観測点は2つ:
- UpdateFormattedPreedit（アプリの入力位置 = client preedit）。D-170 では
  いちばん外側の段の読みだけが括弧なしで出て、全セグメントの書式に
  TextFormatFlag::Underline（8）が立つ。
- UpdateClientSideUI（ポップアップ = panel）。body[0] が preedit（組み立て中の
  単語）、body[2] が auxUp（`登録 ` のラベルと内側の段の読み）、body[4] が候補。

classicui（fcitx5本体の描画）の見た目そのものは 10-06 の UAT が受け持つ。
このファイルが固定するのは隔離DBus上のSekka側の出力（何を CommitString した
か、ForwardKey を出したか、preedit/panel がどう変わったか）だけである。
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

# Phase 10 の登録 E2E 専用。D-167/D-171 の打鍵列の例（石火・石）に合わせた。
# 既存の E2E 用辞書（mini / learning / ranking）は使わず、中身も変えない。
_REGISTRATION_DICT_SKK = """;; Phase 10 の登録 E2E 専用。D-167/D-171 の打鍵列の例（石火・石）に合わせた。
せっか /赤化/
せき /石/席/
か /火/
いし /石/
"""


@pytest.fixture(scope="module")
def registration_dict_db(sekka_dict_tool, tmp_path_factory):
    """`_REGISTRATION_DICT_SKK` を変換した辞書DBのパスを返す。"""
    out_dir = tmp_path_factory.mktemp("registration-dict")
    src = out_dir / "registration-dict.skk"
    src.write_text(_REGISTRATION_DICT_SKK, encoding="utf-8")
    return convert_skk_dictionary(sekka_dict_tool, src, out_dir / "registration-dict.db")


def _コミット列(step) -> list:
    """drain_all の結果から CommitString のボディ列だけを取り出す。"""
    return [sig.body for sig in step.get("CommitString", [])]


def _テキスト(segments) -> str:
    """`a(si)` のテキスト部分を連結する。"""
    return "".join(text for text, _flag in segments)


def _client_preedit(step):
    """UpdateFormattedPreedit があれば最後の body[0]（`a(si)` のセグメント列）、
    無ければ None を返す。"""
    signals = step.get("UpdateFormattedPreedit")
    if not signals:
        return None
    return signals[-1].body[0]


def _panel(step):
    """UpdateClientSideUI があれば最後の署名から
    `(_テキスト(body[0]), _テキスト(body[2]), candidates_from_client_side_ui(sig)[0])`
    を返し、無ければ None を返す。"""
    signals = step.get("UpdateClientSideUI")
    if not signals:
        return None
    sig = signals[-1]
    body = sig.body
    candidates, _selected = candidates_from_client_side_ui(sig)
    return (_テキスト(body[0]), _テキスト(body[2]), candidates)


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


@pytest.mark.e2e
def test_石火を登録してアプリへ確定し次の変換で第1候補になる(
    sekka_session_factory, registration_dict_db
):
    """打鍵列: `S e k k a C-j C-r S e k i C-j K a C-j Enter`、続けて
    `S e k k a C-j C-j` を省略せずに打つ（CONTEXT Specific Ideas の16打鍵＋確認）。

    Enter の前までは CommitString も ForwardKey も出ない（D-167/REG-02）。
    Enter で「石火」だけが1回だけ確定し（REG-03）、以後の変換で「石火」が
    第1候補になる（REG-07）。
    """
    session = sekka_session_factory(dict_path=registration_dict_db)

    # (1) Sekka + C-j: client preedit が「赤化」。
    step = _文字列を打つ(session, "Sekka")
    assert _コミット列(step) == []
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    assert _コミット列(step) == []
    client_preedit = _client_preedit(step)
    assert client_preedit is not None
    assert _テキスト(client_preedit) == "赤化", f"実測: {client_preedit}"

    # (2) C-r: CommitStringもForwardKeyも出ない。client preeditが「せっか」に
    # なり、全セグメントの書式に8（Underline）が立つ。panelはauxUpが
    # 「登録 」、preeditが「」、候補列が空。
    handled, step = _打つ(session, KEYSYM["r"], state=CONTROL)
    assert handled
    assert _コミット列(step) == [], f"C-rでCommitStringが出てはいけない: {_コミット列(step)}"
    assert "ForwardKey" not in step, "C-rでForwardKeyが出てはいけない"
    client_preedit = _client_preedit(step)
    assert client_preedit is not None
    assert _テキスト(client_preedit) == "せっか", f"実測: {client_preedit}"
    assert all(flag == 8 for _text, flag in client_preedit), (
        f"登録中のclient preeditの全セグメントに下線（8）が立つはず: {client_preedit}"
    )
    panel = _panel(step)
    assert panel is not None
    panel_preedit, panel_auxup, panel_candidates = panel
    assert panel_auxup == "登録 ", f"実測: {panel_auxup}"
    assert panel_preedit == "", f"実測: {panel_preedit}"
    assert panel_candidates == [], f"実測: {panel_candidates}"

    # (3) Seki + C-j: どのステップにもCommitString/ForwardKeyが無い。C-j後の
    # panel の preedit が「石」、auxUpが「登録 」のまま。client preedit が
    # 届いていればテキストは「せっか」のまま。
    step = _文字列を打つ(session, "Seki")
    assert _コミット列(step) == []
    assert "ForwardKey" not in step
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    assert _コミット列(step) == []
    assert "ForwardKey" not in step
    panel = _panel(step)
    assert panel is not None
    panel_preedit, panel_auxup, _candidates = panel
    assert panel_preedit == "石", f"実測: {panel_preedit}"
    assert panel_auxup == "登録 ", f"実測: {panel_auxup}"
    client_preedit = _client_preedit(step)
    if client_preedit is not None:
        assert _テキスト(client_preedit) == "せっか", f"実測: {client_preedit}"

    # (4) Ka: CommitStringが無い（「石」はアプリではなく単語欄へ入る、REG-02）。
    # panelのpreeditが「石Ka」。
    step = _文字列を打つ(session, "Ka")
    assert _コミット列(step) == [], f"内側の確定がアプリへ出てはいけない: {_コミット列(step)}"
    assert "ForwardKey" not in step
    panel = _panel(step)
    assert panel is not None
    panel_preedit, _auxup, _candidates = panel
    assert panel_preedit == "石Ka", f"実測: {panel_preedit}"

    # (5) C-j: panelのpreeditが「石火」。
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    assert _コミット列(step) == []
    assert "ForwardKey" not in step
    panel = _panel(step)
    assert panel is not None
    panel_preedit, _auxup, _candidates = panel
    assert panel_preedit == "石火", f"実測: {panel_preedit}"

    # (6) Enter: _コミット列が [("石火",)]、ForwardKeyが無い、client preedit
    # が届いていればテキストが「」。
    handled, step = _打つ(session, KEYSYM["Return"])
    assert handled
    assert _コミット列(step) == [("石火",)], f"実測: {_コミット列(step)}"
    assert "ForwardKey" not in step, "登録の確定でForwardKeyが出てはいけない"
    client_preedit = _client_preedit(step)
    if client_preedit is not None:
        assert _テキスト(client_preedit) == "", f"実測: {client_preedit}"

    # (7) Sekka + C-j: client preeditのテキストが「石火」（REG-07）。
    step = _文字列を打つ(session, "Sekka")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    client_preedit = _client_preedit(step)
    assert client_preedit is not None
    assert _テキスト(client_preedit) == "石火", f"実測: {client_preedit}"

    # (8) C-j: 候補列の先頭が「石火」で、「赤化」も含む。
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    panel = _panel(step)
    assert panel is not None
    _preedit, _auxup, candidates = panel
    assert candidates, "候補列が空です"
    assert candidates[0] == "石火", f"実測の候補列: {candidates}"
    assert "赤化" in candidates, f"実測の候補列: {candidates}"
