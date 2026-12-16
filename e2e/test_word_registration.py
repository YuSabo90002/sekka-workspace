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

import subprocess

import pytest
from jeepney import new_method_call

from conftest import _terminate_process, convert_skk_dictionary
from dbus_helpers import (
    CAP_CLIENT_SIDE_INPUT_PANEL,
    CAPS_FOR_E2E,
    CONTROL,
    KEYSYM,
    candidates_from_client_side_ui,
    drain_all,
    process_key,
    send_text,
)

#: `CapabilityFlag::ClientUnfocusCommit`（capabilityflags.h、bit 5）。実
#: Wayland 環境（waylandimserver.cpp / waylandimserverv2.cpp）ではこの
#: ビットが必須capabilityとして常に立ち、fcitx5コア自身の「フォーカスアウト
#: 時にclientPreeditをサーバー側でCommitStringする」既定動作（instance.cpp
#: の InputContextFocusOut・EventWatcherPhase::ReservedFirst ハンドラ、
#: `SekkaState::reset` より前に走る）を無効化する。このビットを立てずに
#: FocusOutを送ると、D-170の登録中client preedit（読み）がSekka自身の
#: reset(false)より前にfcitx5コアによって確定されてしまい、実Wayland環境
#: では起こらない挙動をE2Eが誤って再現してしまう。`dbus_helpers.py` の
#: `CAPS_FOR_E2E` は変えず、FocusOutを送るテストだけでこのビットを追加で
#: 立てる。
_CAP_CLIENT_UNFOCUS_COMMIT = 1 << 5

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


def _メソッドを呼ぶ(session, method_name):
    """`InputContext1` の引数無しメソッド（`FocusOut` / `FocusIn` / `Reset`）を
    呼び、drain_all した結果を返してキューをクリアする（`e2e/conftest.py` の
    `_attach_sekka_session` が `FocusIn` を呼ぶのと同じ形。D-180 / D-181、
    10-04が最初にFocusOut/Resetを呼ぶ）。"""
    session.conn.send_and_get_reply(new_method_call(session.addr, method_name, "", ()))
    step = drain_all(session.conn, session.queue, settle=0.1)
    session.queue.clear()
    return step


def _石火を登録する(session) -> None:
    """打鍵列: `S e k k a C-j C-r S e k i C-j K a C-j Enter`（10-01の
    トレーサーと同じ16打鍵）。せき → 石 を経て、せっか → 石火 を登録し、
    アプリへ「石火」を確定する。

    Enter の前までのどのステップにも CommitString も ForwardKey も出ない
    （D-167 / REG-02）ことを assert する。最後の Enter で `_コミット列` が
    `[("石火",)]` になり、ForwardKey は出ない（登録の確定、REG-03）。
    """
    step = _文字列を打つ(session, "Sekka")
    assert _コミット列(step) == []
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    assert _コミット列(step) == []

    handled, step = _打つ(session, KEYSYM["r"], state=CONTROL)
    assert handled
    assert _コミット列(step) == [], f"C-rでCommitStringが出てはいけない: {_コミット列(step)}"
    assert "ForwardKey" not in step, "C-rでForwardKeyが出てはいけない"

    step = _文字列を打つ(session, "Seki")
    assert _コミット列(step) == []
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    assert _コミット列(step) == []
    assert "ForwardKey" not in step

    step = _文字列を打つ(session, "Ka")
    assert (
        _コミット列(step) == []
    ), f"内側の確定がアプリへ出てはいけない: {_コミット列(step)}"
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    assert _コミット列(step) == []
    assert "ForwardKey" not in step

    handled, step = _打つ(session, KEYSYM["Return"])
    assert handled
    assert _コミット列(step) == [("石火",)], f"実測: {_コミット列(step)}"
    assert "ForwardKey" not in step, "登録の確定でForwardKeyが出てはいけない"


def _ダンプする(tool_path, user_dict_path) -> list:
    """`sekka-dict-tool dump <user_dict_path>` を実行し、標準出力の各行を
    タブ区切り3列（読み・語・最後に選んだ通し番号。D-190。v1.3 までは選んだ
    回数）に分解して `list[tuple[str, str, int]]` として返す（`e2e/test_learning_persistence.py::_ダンプする` と同じ形。
    import はしない）。

    **呼び出し前提:** fcitx5 がこの `user_dict_path` を開いていない
    （終了済み）こと。sled の単一プロセス排他ロック（非ブロッキング）が
    常時効いており、fcitx5 が同じファイルを開いている間に呼ぶと必ず
    ロック競合で失敗する。呼び出し側は `_terminate_process` で fcitx5 を
    完全終了させたあとに呼ぶこと。
    """
    result = subprocess.run(
        [str(tool_path), "dump", str(user_dict_path)],
        capture_output=True,
        text=True,
        check=True,
    )
    rows = []
    for line in result.stdout.splitlines():
        reading, word, last_selected = line.split("\t")
        rows.append((reading, word, int(last_selected)))
    return rows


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


@pytest.mark.e2e
@pytest.mark.parametrize(
    "keysym, state",
    [(KEYSYM["Escape"], 0), (KEYSYM["g"], CONTROL)],
    ids=["Esc", "Ctrl-G"],
)
def test_取消で確定表示中の候補へ戻り何も確定も登録もしない(
    sekka_session_factory, registration_dict_db, keysym, state
):
    """打鍵列: `S e k k a C-j C-r S e k i C-j` のあとキー（Esc / Ctrl-G）で
    取消し、C-r を押す直前の確定表示（赤化）へ正確に戻る（REG-04 / D-174 /
    D-179）。取消では何も確定も登録もせず、続けて打つ Enter は D-162 どおり
    外側の確定表示をふつうに確定させる。
    """
    session = sekka_session_factory(dict_path=registration_dict_db)

    step = _文字列を打つ(session, "Sekka")
    assert _コミット列(step) == []
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    client_preedit = _client_preedit(step)
    assert client_preedit is not None
    assert _テキスト(client_preedit) == "赤化", f"実測: {client_preedit}"

    handled, step = _打つ(session, KEYSYM["r"], state=CONTROL)
    assert handled
    assert _コミット列(step) == []

    step = _文字列を打つ(session, "Seki")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    panel = _panel(step)
    assert panel is not None
    panel_preedit, _auxup, _candidates = panel
    assert panel_preedit == "石", f"実測: {panel_preedit}"

    # 取消: 何も確定・登録されず、C-r 前の確定表示（赤化）へ正確に戻る。
    handled, step = _打つ(session, keysym, state=state)
    assert handled
    assert (
        _コミット列(step) == []
    ), f"取消でCommitStringが出てはいけない: {_コミット列(step)}"
    assert "ForwardKey" not in step, "取消でForwardKeyが出てはいけない"
    client_preedit = _client_preedit(step)
    assert client_preedit is not None
    assert _テキスト(client_preedit) == "赤化", f"実測: {client_preedit}"
    assert all(
        flag != 8 for _text, flag in client_preedit
    ), f"取消後は下線（登録中の書式）が立たないはず: {client_preedit}"
    panel = _panel(step)
    assert panel is not None
    _panel_preedit, panel_auxup, _candidates = panel
    assert panel_auxup == "", f"実測: {panel_auxup}"

    # D-162: 外側の確定表示はふつうに続けられる。
    handled, step = _打つ(session, KEYSYM["Return"])
    assert handled
    assert _コミット列(step) == [("赤化",)], f"実測: {_コミット列(step)}"
    assert "ForwardKey" in step, "外側の確定表示のEnterはD-162どおりForwardKeyが出るはず"

    # 何も登録されていない: せっかの第1候補は依然として赤化。
    step = _文字列を打つ(session, "Sekka")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    panel = _panel(step)
    assert panel is not None
    _preedit, _auxup, candidates = panel
    assert candidates, "候補列が空です"
    assert candidates[0] == "赤化", f"実測の候補列: {candidates}"


@pytest.mark.e2e
def test_候補ウインドウ中から入った登録を取り消すと同じ候補を選んだウインドウへ戻る(
    sekka_session_factory, registration_dict_db
):
    """打鍵列: `S e k i C-j C-j C-r K a Esc`。候補ウインドウ中（2回目
    以降の C-j）から入った登録を Esc で取り消すと、同じ候補を選んだ
    ウインドウへ正確に戻る（D-167 / D-179）。M013: 選び直し中に1つずつ動く
    キーが無くなった（C-n は次のページの先頭）ので、ウインドウを開いた直後の
    先頭の候補（石）を選んだまま入る。
    """
    session = sekka_session_factory(dict_path=registration_dict_db)

    step = _文字列を打つ(session, "Seki")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    sig = step["UpdateClientSideUI"][-1]
    candidates_before, cursor_before = candidates_from_client_side_ui(sig)
    assert candidates_before, "候補列が空です"
    assert candidates_before[0] == "石", f"実測: {candidates_before}"
    assert cursor_before == 0, f"実測: cursor={cursor_before}"

    # Preedit capability があるため、選び直し中の候補の表示は panel の preedit
    # ではなく client preedit に出る（sekka.cpp::updatePreedit の capability 分岐。
    # 登録中の updateRegistrationPanel は無条件で両方に出すので、この節は他の
    # テストの panel_preedit チェックとは事情が異なる）。
    client_preedit = _client_preedit(step)
    assert client_preedit is not None
    assert _テキスト(client_preedit) == "石", f"実測: {client_preedit}"

    handled, step = _打つ(session, KEYSYM["r"], state=CONTROL)
    assert handled
    assert _コミット列(step) == []
    assert "ForwardKey" not in step
    client_preedit = _client_preedit(step)
    assert client_preedit is not None
    assert _テキスト(client_preedit) == "せき", f"実測: {client_preedit}"
    assert all(flag == 8 for _text, flag in client_preedit)
    panel = _panel(step)
    assert panel is not None
    _preedit, panel_auxup, panel_candidates = panel
    assert panel_auxup == "登録 ", f"実測: {panel_auxup}"
    assert panel_candidates == [], f"実測: {panel_candidates}"

    step = _文字列を打つ(session, "Ka")
    assert _コミット列(step) == [], f"内側の確定がアプリへ出てはいけない: {_コミット列(step)}"

    # 取消: 同じ候補ウインドウ（先頭が石、カーソルが石のまま）へ戻る。
    handled, step = _打つ(session, KEYSYM["Escape"])
    assert handled
    assert (
        _コミット列(step) == []
    ), f"取消でCommitStringが出てはいけない: {_コミット列(step)}"
    assert "ForwardKey" not in step
    sig = step["UpdateClientSideUI"][-1]
    candidates_after, cursor_after = candidates_from_client_side_ui(sig)
    assert candidates_after == candidates_before, f"実測: {candidates_after}"
    assert cursor_after == 0, f"実測: cursor={cursor_after}"
    client_preedit = _client_preedit(step)
    assert client_preedit is not None
    assert _テキスト(client_preedit) == "石", f"実測: {client_preedit}"


@pytest.mark.e2e
def test_登録中の候補ウインドウのEscはウインドウだけを閉じる(
    sekka_session_factory, registration_dict_db
):
    """打鍵列: `S e k k a C-j C-r S e k i C-j C-j Esc Esc`。内側の候補
    ウインドウ中の Esc は D-09 どおりウインドウを閉じるだけで登録モードに
    留まり（D-174）、2回目の Esc で登録そのものを取り消す。
    """
    session = sekka_session_factory(dict_path=registration_dict_db)

    step = _文字列を打つ(session, "Sekka")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    handled, step = _打つ(session, KEYSYM["r"], state=CONTROL)
    assert handled

    step = _文字列を打つ(session, "Seki")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    panel = _panel(step)
    assert panel is not None
    _preedit, panel_auxup, panel_candidates = panel
    assert panel_candidates, "候補列が空です"
    assert panel_candidates[0] == "石", f"実測: {panel_candidates}"
    assert "席" in panel_candidates, f"実測: {panel_candidates}"
    assert panel_auxup == "登録 ", f"実測: {panel_auxup}"

    # 1回目のEsc: 内側の候補ウインドウを閉じるだけ。登録モードに留まる。
    handled, step = _打つ(session, KEYSYM["Escape"])
    assert handled
    assert (
        _コミット列(step) == []
    ), f"ウインドウを閉じるだけでCommitStringが出てはいけない: {_コミット列(step)}"
    assert "ForwardKey" not in step
    panel = _panel(step)
    assert panel is not None
    panel_preedit, panel_auxup, panel_candidates = panel
    assert panel_candidates == [], f"実測: {panel_candidates}"
    assert panel_auxup == "登録 ", f"実測: {panel_auxup}"
    assert panel_preedit == "石", f"実測: {panel_preedit}"

    # 2回目のEsc: 登録そのものを取り消し、C-r前の確定表示へ戻る。
    handled, step = _打つ(session, KEYSYM["Escape"])
    assert handled
    assert _コミット列(step) == []
    assert "ForwardKey" not in step
    client_preedit = _client_preedit(step)
    assert client_preedit is not None
    assert _テキスト(client_preedit) == "赤化", f"実測: {client_preedit}"
    panel = _panel(step)
    assert panel is not None
    _preedit, panel_auxup, _candidates = panel
    assert panel_auxup == "", f"実測: {panel_auxup}"


@pytest.mark.e2e
def test_単語欄が空のEnterは何もしない(sekka_session_factory, registration_dict_db):
    """打鍵列: `S e k k a C-j C-r Enter Esc`。単語欄も内側の状態も空の
    ままの Enter は消費されるだけで、登録も確定も転送もせず登録モードに
    留まる（REG-05）。
    """
    session = sekka_session_factory(dict_path=registration_dict_db)

    step = _文字列を打つ(session, "Sekka")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    handled, step = _打つ(session, KEYSYM["r"], state=CONTROL)
    assert handled

    handled, step = _打つ(session, KEYSYM["Return"])
    assert handled
    assert (
        _コミット列(step) == []
    ), f"空のEnterでCommitStringが出てはいけない: {_コミット列(step)}"
    assert "ForwardKey" not in step, "空のEnterでForwardKeyが出てはいけない"
    panel = _panel(step)
    assert panel is not None
    _preedit, panel_auxup, _candidates = panel
    assert panel_auxup == "登録 ", f"実測: {panel_auxup}"
    client_preedit = _client_preedit(step)
    if client_preedit is not None:
        assert _テキスト(client_preedit) == "せっか", f"実測: {client_preedit}"

    handled, step = _打つ(session, KEYSYM["Escape"])
    assert handled
    client_preedit = _client_preedit(step)
    assert client_preedit is not None
    assert _テキスト(client_preedit) == "赤化", f"実測: {client_preedit}"


@pytest.mark.e2e
def test_送り仮名つきの入力では語幹を登録し同じ子音の活用で第1候補になる(
    sekka_session_factory, registration_dict_db
):
    """打鍵列: `K a K u C-j C-r I s h i C-j k u C-j Enter`、続けて
    `K a K i C-j Enter`。送り仮名つきの入力でも C-r で登録に入り、入力位置の
    読みは語幹と送り仮名を `*` でつないだ「か*く」になる（#5）。組み立てた
    単語「石く」の終わりの送り仮名「く」を除いた「石」が見出し「かk」に入り、
    アプリへは語幹と打った送り仮名の「石く」が1回だけ確定する。同じ子音の
    `KaKi` は「石き」が第1候補になる。
    """
    session = sekka_session_factory(dict_path=registration_dict_db)

    step = _文字列を打つ(session, "KaKu")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled

    handled, step = _打つ(session, KEYSYM["r"], state=CONTROL)
    assert handled
    assert _コミット列(step) == [], f"C-rでCommitStringが出てはいけない: {_コミット列(step)}"
    assert "ForwardKey" not in step
    panel = _panel(step)
    assert panel is not None
    _preedit, panel_auxup, _candidates = panel
    assert panel_auxup == "登録 ", f"実測: {panel_auxup}"
    client_preedit = _client_preedit(step)
    assert client_preedit is not None
    assert _テキスト(client_preedit) == "か*く", f"実測: {client_preedit}"

    step = _文字列を打つ(session, "Ishi")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    step = _文字列を打つ(session, "ku")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    assert _コミット列(step) == [], f"内側の確定がアプリへ出てはいけない: {_コミット列(step)}"

    handled, step = _打つ(session, KEYSYM["Return"])
    assert handled
    assert _コミット列(step) == [("石く",)], f"実測: {_コミット列(step)}"
    assert "ForwardKey" not in step

    step = _文字列を打つ(session, "KaKi")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    client_preedit = _client_preedit(step)
    assert client_preedit is not None
    assert _テキスト(client_preedit) == "石き", f"実測: {client_preedit}"
    handled, step = _打つ(session, KEYSYM["Return"])
    assert handled
    assert _コミット列(step) == [("石き",)], f"実測: {_コミット列(step)}"


@pytest.mark.e2e
def test_未変換のローマ字のままEnterするとローマ字のまま登録される(
    sekka_session_factory, registration_dict_db
):
    """打鍵列: `R i n a k k u s u C-j C-r L i n u x Enter`、続けて
    `R i n a k k u s u C-j`。未変換のローマ字が残ったままの Enter は
    ローマ字のまま単語に入れて登録する（D-176）。登録した語はその読みの
    次回の変換で第1候補になる（REG-07）。
    """
    session = sekka_session_factory(dict_path=registration_dict_db)

    step = _文字列を打つ(session, "Rinakkusu")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    client_preedit = _client_preedit(step)
    assert client_preedit is not None
    assert _テキスト(client_preedit) == "りなっくす", f"実測: {client_preedit}"

    handled, step = _打つ(session, KEYSYM["r"], state=CONTROL)
    assert handled

    step = _文字列を打つ(session, "Linux")
    assert _コミット列(step) == []
    panel = _panel(step)
    assert panel is not None
    panel_preedit, _auxup, _candidates = panel
    assert panel_preedit == "Linux", f"実測: {panel_preedit}"

    handled, step = _打つ(session, KEYSYM["Return"])
    assert handled
    assert _コミット列(step) == [("Linux",)], f"実測: {_コミット列(step)}"
    assert "ForwardKey" not in step, "登録の確定でForwardKeyが出てはいけない"

    step = _文字列を打つ(session, "Rinakkusu")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    client_preedit = _client_preedit(step)
    assert client_preedit is not None
    assert (
        _テキスト(client_preedit) == "Linux"
    ), f"実測: {client_preedit}（REG-07: 登録した語が第1候補のはず）"


@pytest.mark.e2e
def test_登録中の候補ウインドウで選んだ候補をEnterでそのまま登録する(
    sekka_session_factory, registration_dict_db
):
    """打鍵列: `S e k k a C-j C-r S e k i C-j C-j Enter`、続けて
    `S e k k a C-j`。内側の候補ウインドウで選んでいる候補（ウインドウを開いた
    直後の先頭の石。M013 で1つずつ動くキーが無くなったため）で Enter すると、
    その候補で決定してそのまま登録する（D-172 / REG-02）。
    """
    session = sekka_session_factory(dict_path=registration_dict_db)

    step = _文字列を打つ(session, "Sekka")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    handled, step = _打つ(session, KEYSYM["r"], state=CONTROL)
    assert handled

    step = _文字列を打つ(session, "Seki")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled

    panel = _panel(step)
    assert panel is not None
    panel_preedit, _auxup, _candidates = panel
    assert panel_preedit == "石", f"実測: {panel_preedit}"

    handled, step = _打つ(session, KEYSYM["Return"])
    assert handled
    assert _コミット列(step) == [("石",)], f"実測: {_コミット列(step)}"
    assert "ForwardKey" not in step

    step = _文字列を打つ(session, "Sekka")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    client_preedit = _client_preedit(step)
    assert client_preedit is not None
    assert _テキスト(client_preedit) == "石", f"実測: {client_preedit}"


@pytest.mark.e2e
def test_入力位置のプリエディットに対応しないアプリでは読みと単語をまとめてポップアップに出す(
    sekka_session_factory, registration_dict_db
):
    """Preedit capability を外したセッションで打鍵列: `S e k k a C-j C-r
    S e k i C-j Esc`。client preedit に対応しないアプリでは、読みと単語を
    まとめてポップアップの auxUp に出す（D-170、Claude's Discretion の
    並べ方）。
    """
    session = sekka_session_factory(dict_path=registration_dict_db)

    # Preedit のビットだけを外す（ClientSideInputPanel はそのまま）。
    session.conn.send_and_get_reply(
        new_method_call(
            session.addr, "SetCapability", "t", (CAP_CLIENT_SIDE_INPUT_PANEL,)
        )
    )
    session.queue.clear()

    step = _文字列を打つ(session, "Sekka")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled

    handled, step = _打つ(session, KEYSYM["r"], state=CONTROL)
    assert handled
    panel = _panel(step)
    assert panel is not None
    panel_preedit, panel_auxup, _candidates = panel
    assert panel_auxup == "せっか 登録 ", f"実測: {panel_auxup}"
    assert panel_preedit == "", f"実測: {panel_preedit}"
    formatted_signals = step.get("UpdateFormattedPreedit")
    if formatted_signals:
        assert (
            _テキスト(formatted_signals[-1].body[0]) == ""
        ), f"実測: {formatted_signals[-1].body[0]}"

    step = _文字列を打つ(session, "Seki")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    panel = _panel(step)
    assert panel is not None
    panel_preedit, panel_auxup, _candidates = panel
    assert panel_preedit == "石", f"実測: {panel_preedit}"
    assert panel_auxup == "せっか 登録 ", f"実測: {panel_auxup}"

    handled, step = _打つ(session, KEYSYM["Escape"])
    assert handled
    panel = _panel(step)
    assert panel is not None
    _preedit, panel_auxup, _candidates = panel
    assert panel_auxup == "", f"実測: {panel_auxup}"


@pytest.mark.e2e
def test_再帰登録で石を登録してから石火を登録する(
    sekka_session_factory, registration_dict_db
):
    """打鍵列: `S e k k a C-j C-r S e k i C-j C-r I s h i C-j Enter K a C-j
    Enter`。登録中にもう一度 C-r を押すと段数の制限なく登録モードへ入り
    （D-171）、内側の段の Enter はアプリへ何も出さず外側の単語欄へ足すだけで、
    外側の Enter だけがアプリへ「石火」を確定する。続けて `Sekka C-j` を
    打つと「石火」が第1候補になる（REG-07）。
    """
    session = sekka_session_factory(dict_path=registration_dict_db)

    step = _文字列を打つ(session, "Sekka")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    handled, step = _打つ(session, KEYSYM["r"], state=CONTROL)
    assert handled

    step = _文字列を打つ(session, "Seki")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled

    # 2段目のC-r: どのステップにもCommitString/ForwardKeyが出ない。
    handled, step = _打つ(session, KEYSYM["r"], state=CONTROL)
    assert handled
    assert _コミット列(step) == [], f"実測: {_コミット列(step)}"
    assert "ForwardKey" not in step
    client_preedit = _client_preedit(step)
    if client_preedit is not None:
        assert _テキスト(client_preedit) == "せっか", f"実測: {client_preedit}"
    panel = _panel(step)
    assert panel is not None
    panel_preedit, panel_auxup, _candidates = panel
    assert panel_auxup == "せき 登録 ", f"実測: {panel_auxup}"
    assert panel_preedit == "", f"実測: {panel_preedit}"

    step = _文字列を打つ(session, "Ishi")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    panel = _panel(step)
    assert panel is not None
    panel_preedit, panel_auxup, _candidates = panel
    assert panel_preedit == "石", f"実測: {panel_preedit}"
    assert panel_auxup == "せき 登録 ", f"実測: {panel_auxup}"

    # 内側のEnter: 「石」を登録するが、CommitString/ForwardKeyは出ない。
    # 外側の段が残り、auxUpが「登録 」に戻る。
    handled, step = _打つ(session, KEYSYM["Return"])
    assert handled
    assert (
        _コミット列(step) == []
    ), f"内側のEnterでCommitStringが出てはいけない: {_コミット列(step)}"
    assert "ForwardKey" not in step, "内側のEnterでForwardKeyが出てはいけない"
    panel = _panel(step)
    assert panel is not None
    panel_preedit, panel_auxup, _candidates = panel
    assert panel_auxup == "登録 ", f"実測: {panel_auxup}"
    assert panel_preedit == "石", f"実測: {panel_preedit}"

    step = _文字列を打つ(session, "Ka")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    panel = _panel(step)
    assert panel is not None
    panel_preedit, _auxup, _candidates = panel
    assert panel_preedit == "石火", f"実測: {panel_preedit}"

    # 外側のEnter: 「石火」だけが確定する。
    handled, step = _打つ(session, KEYSYM["Return"])
    assert handled
    assert _コミット列(step) == [("石火",)], f"実測: {_コミット列(step)}"
    assert "ForwardKey" not in step, "登録の確定でForwardKeyが出てはいけない"

    step = _文字列を打つ(session, "Sekka")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    client_preedit = _client_preedit(step)
    assert client_preedit is not None
    assert _テキスト(client_preedit) == "石火", f"実測: {client_preedit}"


@pytest.mark.e2e
def test_再帰登録の内側の取消は外側のCtrlR直前の状態へ戻る(
    sekka_session_factory, registration_dict_db
):
    """打鍵列: `S e k k a C-j C-r S e k i C-j C-r I s h i Esc Esc`。内側の
    段の Esc はその段だけを取り消し、一つ外側の段の C-r を押す直前の状態
    （Seki は CaseBased 入力なので辞書候補の「石」が表示されている）へ
    正確に戻る（D-171 / D-179）。2回目の Esc でさらに外側（Sekka の
    C-r直前、赤化）へ戻る。
    """
    session = sekka_session_factory(dict_path=registration_dict_db)

    step = _文字列を打つ(session, "Sekka")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    handled, step = _打つ(session, KEYSYM["r"], state=CONTROL)
    assert handled

    step = _文字列を打つ(session, "Seki")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    panel = _panel(step)
    assert panel is not None
    panel_preedit, _auxup, _candidates = panel
    assert panel_preedit == "石", f"実測: {panel_preedit}"

    handled, step = _打つ(session, KEYSYM["r"], state=CONTROL)
    assert handled

    step = _文字列を打つ(session, "Ishi")
    assert _コミット列(step) == []

    # 1回目のEsc: 内側の段（Ishi）だけを取り消し、一つ外側のC-r直前の
    # 状態（Seki、CaseBasedの候補「石」）へ戻る。
    handled, step = _打つ(session, KEYSYM["Escape"])
    assert handled
    assert (
        _コミット列(step) == []
    ), f"取消でCommitStringが出てはいけない: {_コミット列(step)}"
    assert "ForwardKey" not in step, "取消でForwardKeyが出てはいけない"
    panel = _panel(step)
    assert panel is not None
    panel_preedit, panel_auxup, _candidates = panel
    assert panel_auxup == "登録 ", f"実測: {panel_auxup}"
    assert panel_preedit == "石", f"実測: {panel_preedit}"

    # 2回目のEsc: さらに外側（Sekka のC-r直前、赤化）へ戻る。
    handled, step = _打つ(session, KEYSYM["Escape"])
    assert handled
    assert _コミット列(step) == []
    assert "ForwardKey" not in step
    client_preedit = _client_preedit(step)
    assert client_preedit is not None
    assert _テキスト(client_preedit) == "赤化", f"実測: {client_preedit}"
    panel = _panel(step)
    assert panel is not None
    _preedit, panel_auxup, _candidates = panel
    assert panel_auxup == "", f"実測: {panel_auxup}"


#: fcitx5 の `TextFormatFlag::Underline`（textformatflags.h、1 << 3）。
#: UpdateClientSideUI の入力パネルのプリエディットには、このビットがそのまま
#: 載る（実測）。
_UNDERLINE = 1 << 3

#: ← のキーシム（keysymdef.h の XK_Left）。
_KEY_LEFT = 0xFF51


def _下線つきの区切り(segments) -> list:
    """`a(si)` を `(テキスト, 下線があるか)` の列にする。"""
    return [(text, bool(flag & _UNDERLINE)) for text, flag in segments]


def _パネルの単語(step):
    """UpdateClientSideUI の最後の署名の入力パネルの単語（body[0]）を
    `_下線つきの区切り` の形で返す。無ければ None。"""
    signals = step.get("UpdateClientSideUI")
    if not signals:
        return None
    return _下線つきの区切り(signals[-1].body[0])


@pytest.mark.e2e
def test_登録中の単語は打っている途中と変換中の部分だけに下線が付く(
    sekka_session_factory, registration_dict_db
):
    """打鍵列: `S e k k a C-j C-r S e k i C-j B i C-j Left Left K a`。
    入力パネルの単語のうち、いちばん内側の段が打っている途中か変換中の部分
    だけに下線が付き、組み立て済みの部分には付かない（#7）。
    """
    session = sekka_session_factory(dict_path=registration_dict_db)

    _文字列を打つ(session, "Sekka")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    handled, step = _打つ(session, KEYSYM["r"], state=CONTROL)
    assert handled

    step = _文字列を打つ(session, "Seki")
    assert _パネルの単語(step) == [("Seki", True)], f"実測: {_パネルの単語(step)}"

    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    assert _パネルの単語(step) == [("石", True)], f"実測: {_パネルの単語(step)}"

    step = _文字列を打つ(session, "Bi")
    assert _パネルの単語(step) == [
        ("石", False),
        ("Bi", True),
    ], f"実測: {_パネルの単語(step)}"

    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    assert _パネルの単語(step) == [
        ("石", False),
        ("火", True),
    ], f"実測: {_パネルの単語(step)}"

    # ← で「火」を単語に入れてからカーソルが動き、打っている途中の部分は無い。
    handled, step = _打つ(session, _KEY_LEFT)
    assert handled
    handled, step = _打つ(session, _KEY_LEFT)
    assert handled
    assert _パネルの単語(step) == [("石火", False)], f"実測: {_パネルの単語(step)}"

    step = _文字列を打つ(session, "Ka")
    assert _パネルの単語(step) == [
        ("Ka", True),
        ("石火", False),
    ], f"実測: {_パネルの単語(step)}"


@pytest.mark.e2e
def test_登録中のBackSpaceは内側が空なら単語欄の末尾を消す(
    sekka_session_factory, registration_dict_db
):
    """打鍵列: `S e k k a C-j C-r S e k i C-j K a C-j BackSpace BackSpace
    BackSpace BackSpace`。登録中の BackSpace はまず内側の段（元のローマ字
    に戻す・ローマ字バッファを1文字削る）へ効き、内側が空になったら単語欄
    の末尾を1文字消し、単語欄も空なら消費して何もしない（D-175）。
    """
    session = sekka_session_factory(dict_path=registration_dict_db)

    step = _文字列を打つ(session, "Sekka")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    handled, step = _打つ(session, KEYSYM["r"], state=CONTROL)
    assert handled

    step = _文字列を打つ(session, "Seki")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled

    step = _文字列を打つ(session, "Ka")
    assert (
        _コミット列(step) == []
    ), f"内側の確定がアプリへ出てはいけない: {_コミット列(step)}"
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    panel = _panel(step)
    assert panel is not None
    panel_preedit, _auxup, _candidates = panel
    assert panel_preedit == "石火", f"実測: {panel_preedit}"

    for expected in ["石K", "石", ""]:
        handled, step = _打つ(session, KEYSYM["BackSpace"])
        assert handled
        assert (
            _コミット列(step) == []
        ), f"expected={expected}: 登録中のBackSpaceでCommitStringが出てはいけない: {_コミット列(step)}"
        assert (
            "ForwardKey" not in step
        ), f"expected={expected}: 登録中のBackSpaceでForwardKeyが出てはいけない"
        panel = _panel(step)
        assert panel is not None
        panel_preedit, _auxup, _candidates = panel
        assert panel_preedit == expected, f"実測: {panel_preedit}"

    # 単語欄も内側も空のもう1回のBackSpace: 消費するだけで何も変えない。
    handled, step = _打つ(session, KEYSYM["BackSpace"])
    assert handled
    assert _コミット列(step) == []
    assert "ForwardKey" not in step
    panel = _panel(step)
    assert panel is not None
    panel_preedit, panel_auxup, _candidates = panel
    assert panel_preedit == "", f"実測: {panel_preedit}"
    assert panel_auxup == "登録 ", f"実測: {panel_auxup}"
    client_preedit = _client_preedit(step)
    if client_preedit is not None:
        assert _テキスト(client_preedit) == "せっか", f"実測: {client_preedit}"


@pytest.mark.e2e
def test_登録中にアプリへ送られるはずのキーは何もしない(
    sekka_session_factory, registration_dict_db
):
    """打鍵列: `S e k k a C-j C-r S e k i C-j Tab Ctrl-B Alt-a C-j`。
    登録の外ならアプリへ送るはずのキー（Tab・D-09の表に無い
    Ctrl＋英字・Alt付きのキー）は、登録中は消費して何もしない。単語欄も
    内側の状態も変えず、内側の確定も起こさない（D-177）。カーソルキー
    （←/→/Home/End/Delete）は先に確定してから動くので、ここでは扱わない
    （M007、`test_registration_cursor.py`）。
    """
    session = sekka_session_factory(dict_path=registration_dict_db)

    step = _文字列を打つ(session, "Sekka")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    handled, step = _打つ(session, KEYSYM["r"], state=CONTROL)
    assert handled

    step = _文字列を打つ(session, "Seki")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    panel = _panel(step)
    assert panel is not None
    panel_preedit, _auxup, _candidates = panel
    assert panel_preedit == "石", f"実測: {panel_preedit}"

    for keysym, state in [
        (0xFF09, 0),  # Tab
        (KEYSYM["b"], CONTROL),  # Ctrl-B, D-09の表に無い
        (KEYSYM["a"], 1 << 3),  # Alt-a
    ]:
        handled, step = _打つ(session, keysym, state=state)
        assert handled, f"keysym={keysym:#x} state={state:#x}"
        assert _コミット列(step) == [], (
            f"keysym={keysym:#x} state={state:#x}: CommitStringが出てはいけない: "
            f"{_コミット列(step)}"
        )
        assert (
            "ForwardKey" not in step
        ), f"keysym={keysym:#x} state={state:#x}: ForwardKeyが出てはいけない"
        panel = _panel(step)
        assert panel is not None
        panel_preedit, _auxup, _candidates = panel
        assert (
            panel_preedit == "石"
        ), f"keysym={keysym:#x} state={state:#x} 実測: {panel_preedit}"

    # 内側の確定が起きていなければ、続けて C-j で選び直しに入れる（候補列の
    # 先頭が「石」= 内側がまだ「石」を確定表示している証拠）。
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    panel = _panel(step)
    assert panel is not None
    _preedit, _auxup, candidates = panel
    assert candidates, "候補列が空です"
    assert candidates[0] == "石", f"実測: {candidates}"


@pytest.mark.e2e
def test_登録中の記号キーは内側が空でも単語欄の末尾に足す(
    sekka_session_factory, registration_dict_db
):
    """打鍵列: `S e k k a C-j C-r S e k i C-j + + Enter`。記号・スペースなど
    印字できるがローマ字にならないキーは、今の確定に連結して単語欄に入り、
    内側が空のときも単語欄の末尾に足す（D-177 / D-158、`C++` の2つ目の
    `+` の例）。
    """
    session = sekka_session_factory(dict_path=registration_dict_db)

    step = _文字列を打つ(session, "Sekka")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    handled, step = _打つ(session, KEYSYM["r"], state=CONTROL)
    assert handled

    step = _文字列を打つ(session, "Seki")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled

    for expected in ["石+", "石++"]:
        handled, step = _打つ(session, 0x2B)
        assert handled
        assert _コミット列(step) == [], (
            f"expected={expected}: CommitStringが出てはいけない: "
            f"{_コミット列(step)}"
        )
        assert "ForwardKey" not in step, f"expected={expected}"
        panel = _panel(step)
        assert panel is not None
        panel_preedit, _auxup, _candidates = panel
        assert panel_preedit == expected, f"実測: {panel_preedit}"

    handled, step = _打つ(session, KEYSYM["Return"])
    assert handled
    assert _コミット列(step) == [("石++",)], f"実測: {_コミット列(step)}"
    assert "ForwardKey" not in step


@pytest.mark.e2e
def test_登録中の候補ウインドウのCtrlMは単語に入れるだけで登録しない(
    sekka_session_factory, registration_dict_db
):
    """打鍵列: `S e k k a C-j C-r S e k i C-j C-j C-m Esc`。登録中の
    候補ウインドウの Ctrl-M は選んでいる候補（先頭の石）を単語に入れるだけで、
    登録しない（C-m を登録中だけ特別扱いする緩和策は入れない、D-173）。M013:
    選び直し中の Ctrl-M は確定と転送になったが、登録中は確定先が単語で、転送は
    捨てる。1つずつ動くキーが無くなったので、先頭の候補を選んだまま押す。
    """
    session = sekka_session_factory(dict_path=registration_dict_db)

    step = _文字列を打つ(session, "Sekka")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    handled, step = _打つ(session, KEYSYM["r"], state=CONTROL)
    assert handled

    step = _文字列を打つ(session, "Seki")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled

    panel = _panel(step)
    assert panel is not None
    panel_preedit, _auxup, _candidates = panel
    assert panel_preedit == "石", f"実測: {panel_preedit}"

    handled, step = _打つ(session, KEYSYM["m"], state=CONTROL)
    assert handled
    assert (
        _コミット列(step) == []
    ), f"C-mでCommitStringが出てはいけない: {_コミット列(step)}"
    assert "ForwardKey" not in step, "C-mでForwardKeyが出てはいけない"
    panel = _panel(step)
    assert panel is not None
    panel_preedit, panel_auxup, panel_candidates = panel
    assert panel_candidates == [], f"実測: {panel_candidates}"
    assert panel_preedit == "石", f"実測: {panel_preedit}"
    assert panel_auxup == "登録 ", f"実測: {panel_auxup}"

    # 取消: 登録していないことを確認する。
    handled, step = _打つ(session, KEYSYM["Escape"])
    assert handled
    client_preedit = _client_preedit(step)
    assert client_preedit is not None
    assert _テキスト(client_preedit) == "赤化", f"実測: {client_preedit}"


@pytest.mark.e2e
def test_登録中のフォーカス喪失は何も確定せず登録もしない(
    sekka_session_factory, registration_dict_db
):
    """打鍵列: `S e k k a C-j C-r S e k i C-j K a`（panel の preedit が
    「石Ka」になったところ）で FocusOut を送ると、CommitString も
    ForwardKey も出ず、全段（入れ子を含む）と C-r 前の候補（赤化）を
    捨てる（D-180 / REG-10）。フォーカス先は別のアプリでありうるため、
    ここで確定すると組み立て途中の文字列が漏れる（G-01.1-4 の経路）。
    FocusIn で戻ったあと、ふつうの変換も登録もそのまま使える。

    実 Wayland 環境が常に立てる `ClientUnfocusCommit`
    （`_CAP_CLIENT_UNFOCUS_COMMIT`）をここで追加で立てる - このビットが
    無いと fcitx5 コア自身が Sekka の `reset()` より前に client preedit を
    サーバー側で commit してしまい（instance.cpp の FocusOut ハンドラ）、
    実環境では起こらない挙動を E2E が誤って再現してしまう。
    """
    session = sekka_session_factory(dict_path=registration_dict_db)
    session.conn.send_and_get_reply(
        new_method_call(
            session.addr,
            "SetCapability",
            "t",
            (CAPS_FOR_E2E | _CAP_CLIENT_UNFOCUS_COMMIT,),
        )
    )

    step = _文字列を打つ(session, "Sekka")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    handled, step = _打つ(session, KEYSYM["r"], state=CONTROL)
    assert handled

    step = _文字列を打つ(session, "Seki")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled

    step = _文字列を打つ(session, "Ka")
    panel = _panel(step)
    assert panel is not None
    panel_preedit, _auxup, _candidates = panel
    assert panel_preedit == "石Ka", f"実測: {panel_preedit}"

    # FocusOut: 何も確定・登録されない。
    step = _メソッドを呼ぶ(session, "FocusOut")
    assert (
        _コミット列(step) == []
    ), f"FocusOutでCommitStringが出てはいけない: {_コミット列(step)}"
    assert "ForwardKey" not in step, "FocusOutでForwardKeyが出てはいけない"

    # FocusIn: 戻ったあと、ふつうの変換がそのまま使える（何も登録されていない）。
    _メソッドを呼ぶ(session, "FocusIn")

    step = _文字列を打つ(session, "Sekka")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    client_preedit = _client_preedit(step)
    assert client_preedit is not None
    assert _テキスト(client_preedit) == "赤化", f"実測: {client_preedit}"

    # C-r: 登録もそのまま使える（フォーカス喪失後も壊れていない）。
    handled, step = _打つ(session, KEYSYM["r"], state=CONTROL)
    assert handled
    panel = _panel(step)
    assert panel is not None
    _preedit, panel_auxup, _candidates = panel
    assert panel_auxup == "登録 ", f"実測: {panel_auxup}"

    handled, step = _打つ(session, KEYSYM["Escape"])
    assert handled


@pytest.mark.e2e
def test_登録中の明示リセットは入力位置の読みだけを確定する(
    sekka_session_factory, registration_dict_db
):
    """打鍵列: `S e k k a C-j C-r S e k i C-j K a`（panel の preedit が
    「石Ka」になったところ）で Reset を送ると、アプリの入力位置に見えて
    いる、いちばん外側の段の読み「せっか」だけが1回だけ確定し、組み立て
    途中の単語（石Ka）も C-r 前の候補（赤化）も確定しない（D-181 /
    REG-10）。続けて `Sekka C-j` を打つと client preedit が「赤化」の
    まま（何も登録されていない）。
    """
    session = sekka_session_factory(dict_path=registration_dict_db)

    step = _文字列を打つ(session, "Sekka")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    handled, step = _打つ(session, KEYSYM["r"], state=CONTROL)
    assert handled

    step = _文字列を打つ(session, "Seki")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled

    step = _文字列を打つ(session, "Ka")
    panel = _panel(step)
    assert panel is not None
    panel_preedit, _auxup, _candidates = panel
    assert panel_preedit == "石Ka", f"実測: {panel_preedit}"

    step = _メソッドを呼ぶ(session, "Reset")
    assert _コミット列(step) == [("せっか",)], f"実測: {_コミット列(step)}"
    assert "ForwardKey" not in step, "明示リセットでForwardKeyが出てはいけない"
    client_preedit = _client_preedit(step)
    if client_preedit is not None:
        assert _テキスト(client_preedit) == "", f"実測: {client_preedit}"
    panel = _panel(step)
    if panel is not None:
        _preedit, panel_auxup, _candidates = panel
        assert panel_auxup == "", f"実測: {panel_auxup}"

    step = _文字列を打つ(session, "Sekka")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    client_preedit = _client_preedit(step)
    assert client_preedit is not None
    assert _テキスト(client_preedit) == "赤化", f"実測: {client_preedit}"


@pytest.mark.e2e
def test_再帰登録中の明示リセットもいちばん外側の読みだけを確定する(
    sekka_session_factory, registration_dict_db
):
    """打鍵列: `S e k k a C-j C-r S e k i C-j C-r I s h i` で Reset を
    送ると、入れ子の登録中でも、確定するのはいちばん外側の読み「せっか」
    だけで（10-RESEARCH.md Assumptions Log A3）、内側の段（せき）は
    辿らない（D-181）。
    """
    session = sekka_session_factory(dict_path=registration_dict_db)

    step = _文字列を打つ(session, "Sekka")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    handled, step = _打つ(session, KEYSYM["r"], state=CONTROL)
    assert handled

    step = _文字列を打つ(session, "Seki")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled

    handled, step = _打つ(session, KEYSYM["r"], state=CONTROL)
    assert handled

    step = _文字列を打つ(session, "Ishi")
    assert _コミット列(step) == []

    step = _メソッドを呼ぶ(session, "Reset")
    assert _コミット列(step) == [("せっか",)], f"実測: {_コミット列(step)}"
    assert "ForwardKey" not in step, "明示リセットでForwardKeyが出てはいけない"


@pytest.mark.e2e
@pytest.mark.ダンプ
def test_同じ読みと単語を重ねて登録しても辞書に重複ができない(
    sekka_restart_session_factory, sekka_dict_tool, registration_dict_db, isolated_home
):
    """打鍵列: 石火の登録（16打鍵、`_石火を登録する`）を同じセッションで
    2回続けて行い、fcitx5を完全終了させたあとダンプする（REG-06 / D-194）。

    登録は通常の確定と同じ記録（D-194）で、1回目も2回目も 石火 がその時点で
    最後に選んだ語として新しい番号を取る（内側の確定の 石・火 も先に番号を
    取る）。同じ（読み, 単語）を重ねて登録しても、ユーザー辞書の行はちょうど
    1行のまま（重複を作らない）。
    C-r 前に確定表示していた（せっか, 赤化）の行は無い（D-179/D-181と
    同じく、C-r 前の候補は学習しない）。
    """
    user_dict_path = isolated_home / ".local" / "share" / "sekka" / "user-dict-reg06.db"
    session = sekka_restart_session_factory(
        dict_path=registration_dict_db,
        user_dict_path=user_dict_path,
        log_name="fcitx5-reg06.log",
    )

    # 1回目の登録。
    _石火を登録する(session)

    # 2回目の登録: 同じ（せっか, 石火）の組を重ねて登録する。1回目の登録
    # 直後に石火が第1候補になっている（REG-07）ため、client preedit の
    # テキストが「石火」であることを確かめてから、同じ16打鍵をもう一度打つ。
    step = _文字列を打つ(session, "Sekka")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    client_preedit = _client_preedit(step)
    assert client_preedit is not None
    assert _テキスト(client_preedit) == "石火", f"実測: {client_preedit}"

    handled, step = _打つ(session, KEYSYM["r"], state=CONTROL)
    assert handled
    assert _コミット列(step) == []

    step = _文字列を打つ(session, "Seki")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled

    step = _文字列を打つ(session, "Ka")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled

    handled, step = _打つ(session, KEYSYM["Return"])
    assert handled
    assert _コミット列(step) == [("石火",)], f"実測: {_コミット列(step)}"
    assert "ForwardKey" not in step, "登録の確定でForwardKeyが出てはいけない"

    # fcitx5を完全終了させたあとでなければダンプは必ずロック競合で失敗する。
    _terminate_process(session.proc, name="fcitx5-reg06", log_path=session.log_path)

    rows = _ダンプする(sekka_dict_tool, user_dict_path)
    print(f"[REG-06ダンプ] {rows}")

    ishibi_rows = [row for row in rows if row[0] == "せっか" and row[1] == "石火"]
    assert len(ishibi_rows) == 1, (
        f"（せっか, 石火）の行がちょうど1行ではない。ダンプ全行:\n{rows}"
    )
    # 通し番号は辞書全体で共有されるので、値の絶対値ではなく大小で比べる
    # （D-201）。登録が最後の記録なので、石火 の値はダンプ全行の最大になる。
    ishibi_value = ishibi_rows[0][2]
    assert ishibi_value == max(row[2] for row in rows) and ishibi_value >= 2, (
        f"石火 の値がダンプ全行の最大かつ2以上ではない（登録が最後の記録のはず）: "
        f"{ishibi_rows[0]}。ダンプ全行:\n{rows}"
    )

    akka_rows = [row for row in rows if row[0] == "せっか" and row[1] == "赤化"]
    assert akka_rows == [], (
        f"C-r前の候補（せっか, 赤化）の行があってはいけない: {akka_rows}。"
        f"ダンプ全行:\n{rows}"
    )


@pytest.mark.e2e
def test_別の語を学習済みの読みでも登録した語が第1候補になる(
    sekka_session_factory, registration_dict_db
):
    """打鍵列: `Sekka C-j Enter` を2回（各回「赤化」を確定してEnterを
    転送し、最後に選んだ語として記録される）→ 石火の登録（16打鍵、
    `_石火を登録する`。石火 の登録は 赤化 の確定より後の記録なので 石火 が
    先頭、D-194）→ `Sekka C-j`（client preeditのテキストが「石火」、
    REG-07 / D-194）→ `C-j`（候補列の先頭が「石火」）→ `Esc`（選び直しの
    取消。確定表示の「石火」へ戻る）→ `sekka`（すべて小文字。先頭の `s`
    で確定表示の「石火」が確定する。ここではCommitStringをassertしない）
    → `C-j`（client preeditのテキストが「せっか」。D-07: すべて小文字は
    ひらがなが先頭）→ `C-j`（候補列の先頭4つが `["せっか", "セッカ",
    "ｓｅｋｋａ", "sekka"]`、5番目（辞書の語の群の先頭）が「石火」、
    「赤化」の位置はそれより後ろ、D-183）。
    """
    session = sekka_session_factory(dict_path=registration_dict_db)

    # 「赤化」を2回学習する（各回、確定表示中のEnterで確定してForwardKeyが
    # 転送される。D-162）。
    for _ in range(2):
        step = _文字列を打つ(session, "Sekka")
        handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
        assert handled
        handled, step = _打つ(session, KEYSYM["Return"])
        assert handled
        assert _コミット列(step) == [("赤化",)], f"実測: {_コミット列(step)}"

    _石火を登録する(session)

    # Sekka C-j: client preeditのテキストが「石火」（学習済みの読みでも
    # 登録した語が第1候補、REG-07）。
    step = _文字列を打つ(session, "Sekka")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    client_preedit = _client_preedit(step)
    assert client_preedit is not None
    assert _テキスト(client_preedit) == "石火", f"実測: {client_preedit}"

    # C-j: 候補列の先頭が「石火」。
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    panel = _panel(step)
    assert panel is not None
    _preedit, _auxup, candidates = panel
    assert candidates, "候補列が空です"
    assert candidates[0] == "石火", f"実測: {candidates}"

    # Esc: 選び直しの取消。確定表示の「石火」へ正確に戻る。
    handled, step = _打つ(session, KEYSYM["Escape"])
    assert handled
    client_preedit = _client_preedit(step)
    assert client_preedit is not None
    assert _テキスト(client_preedit) == "石火", f"実測: {client_preedit}"

    # sekka（すべて小文字）: 先頭のsで確定表示の「石火」が確定する
    # （D-158と同じ、確定表示中の文字キーは確定に続けて新しい入力になる）。
    # ここではCommitStringをassertしない。
    _文字列を打つ(session, "sekka")

    # C-j: client preeditのテキストが「せっか」（D-07: すべて小文字は
    # ひらがなが先頭）。
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    client_preedit = _client_preedit(step)
    assert client_preedit is not None
    assert _テキスト(client_preedit) == "せっか", f"実測: {client_preedit}"

    # C-j: 候補列の先頭4つがひらがな・カタカナ・全角・半角、5番目
    # （辞書の語の群の先頭）が「石火」、「赤化」はそれより後ろ（D-183）。
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    panel = _panel(step)
    assert panel is not None
    _preedit, _auxup, candidates = panel
    assert candidates[:4] == [
        "せっか",
        "セッカ",
        "ｓｅｋｋａ",
        "sekka",
    ], f"実測: {candidates}"
    assert candidates[4] == "石火", f"実測: {candidates}"
    assert "赤化" in candidates[5:], f"実測: {candidates}"


@pytest.mark.e2e
def test_登録した語がローマ字の揺れでも候補に出る(
    sekka_session_factory, registration_dict_db
):
    """打鍵列: `Rinakkusu C-j C-r Linux Enter`、続けて同じセッションのまま
    `Rinakusu C-j C-j`（REG-08）。

    りなっくす → りなくす は SymSpell の距離1。登録の直後に D-73/D-95 の
    索引へ入るので、fcitx5 を再起動しなくても打ち間違いの候補に出る。
    """
    session = sekka_session_factory(dict_path=registration_dict_db)

    step = _文字列を打つ(session, "Rinakkusu")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    client_preedit = _client_preedit(step)
    assert client_preedit is not None
    assert _テキスト(client_preedit) == "りなっくす", f"実測: {client_preedit}"

    handled, step = _打つ(session, KEYSYM["r"], state=CONTROL)
    assert handled

    step = _文字列を打つ(session, "Linux")
    assert (
        _コミット列(step) == []
    ), f"内側の確定がアプリへ出てはいけない: {_コミット列(step)}"
    panel = _panel(step)
    assert panel is not None
    panel_preedit, _auxup, _candidates = panel
    assert panel_preedit == "Linux", f"実測: {panel_preedit}"

    handled, step = _打つ(session, KEYSYM["Return"])
    assert handled
    assert _コミット列(step) == [("Linux",)], f"実測: {_コミット列(step)}"
    assert "ForwardKey" not in step, "登録の確定でForwardKeyが出てはいけない"

    # 同じセッションのまま、打ち間違い（りなくす）で変換する。
    step = _文字列を打つ(session, "Rinakusu")
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    handled, step = _打つ(session, KEYSYM["j"], state=CONTROL)
    assert handled
    panel = _panel(step)
    assert panel is not None
    _preedit, _auxup, candidates = panel
    assert "Linux" in candidates, f"実測の候補列: {candidates}"


@pytest.mark.e2e
def test_登録した語がSIGTERM再起動後も残る(
    sekka_restart_session_factory, isolated_home, registration_dict_db
):
    """打鍵列: 石火の登録（16打鍵、`_石火を登録する`）→ SIGTERM で fcitx5 を
    終了 → 同じ `user_dict_path` で再起動 → `Sekka C-j`（client preedit の
    テキストが「石火」、REG-09）。
    """
    user_dict_path = (
        isolated_home / ".local" / "share" / "sekka" / "user-dict-reg09-term.db"
    )

    session1 = sekka_restart_session_factory(
        dict_path=registration_dict_db,
        user_dict_path=user_dict_path,
        log_name="fcitx5-reg09-term-1.log",
    )
    _石火を登録する(session1)

    _terminate_process(session1.proc, name="fcitx5", log_path=session1.log_path)

    session2 = sekka_restart_session_factory(
        dict_path=registration_dict_db,
        user_dict_path=user_dict_path,
        log_name="fcitx5-reg09-term-2.log",
        wait_for_exit=session1.proc,
    )
    assert session2.proc.poll() is None, "再起動後のfcitx5プロセスが生きているべき"

    step = _文字列を打つ(session2, "Sekka")
    handled, step = _打つ(session2, KEYSYM["j"], state=CONTROL)
    assert handled
    client_preedit = _client_preedit(step)
    assert client_preedit is not None
    assert _テキスト(client_preedit) == "石火", f"実測: {client_preedit}"


@pytest.mark.e2e
def test_登録した語がSIGKILL後も残る(
    sekka_restart_session_factory, isolated_home, registration_dict_db
):
    """打鍵列: 石火の登録（16打鍵、`_石火を登録する`）→ SIGKILL で fcitx5 を
    強制終了 → 同じ `user_dict_path` で再起動 → `Sekka C-j`（client preedit
    のテキストが「石火」、REG-09 / Claude's Discretion の登録直後の明示
    save）。

    学習（`e2e/test_learning_persistence.py::test_SIGKILL後の学習の残存を
    記録する`）は確定ごとに flush しないため記録専用（record_only）だが、
    登録は成功直後に `save()`（`db.flush()`）を呼ぶ（10-01の Claude's
    Discretion）ので、SIGKILL でも決定的に残る。このテストは記録専用では
    なく合否に含める。
    """
    user_dict_path = (
        isolated_home / ".local" / "share" / "sekka" / "user-dict-reg09-kill.db"
    )

    session1 = sekka_restart_session_factory(
        dict_path=registration_dict_db,
        user_dict_path=user_dict_path,
        log_name="fcitx5-reg09-kill-1.log",
    )
    _石火を登録する(session1)

    session1.proc.kill()
    session1.proc.wait(timeout=10)

    session2 = sekka_restart_session_factory(
        dict_path=registration_dict_db,
        user_dict_path=user_dict_path,
        log_name="fcitx5-reg09-kill-2.log",
        wait_for_exit=session1.proc,
    )
    assert session2.proc.poll() is None, "再起動後のfcitx5プロセスが生きているべき"

    step = _文字列を打つ(session2, "Sekka")
    handled, step = _打つ(session2, KEYSYM["j"], state=CONTROL)
    assert handled
    client_preedit = _client_preedit(step)
    assert client_preedit is not None
    assert _テキスト(client_preedit) == "石火", f"実測: {client_preedit}"
