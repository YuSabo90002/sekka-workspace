"""fcitx5 本体の入力メソッド名の表示（auxUp に Label の `'石'`）を、隔離プロファイルが
止めていることの回帰テスト（M003 T001）。

原因: fcitx5 5.1.16 は入力メソッドのグループが変わると、30ms 後のタイマーで、
フォーカスのある IC すべてに入力メソッド名の表示を1秒出す（instance.cpp の
`InputMethodGroupChanged` の watcher と `showInputMethodInformation`）。既定は
`ShowInputMethodInformation=True`（globalconfig.cpp）。起動時のグループの読み込みも
このきっかけになり、CPU が混むとテストの FocusIn より後に届いて、打鍵の後の最後の
`UpdateClientSideUI` の auxUp が `'石'` になる。`test_realtime_guide.py` の
`_aux(step) == ""` が「実測 '石'」で落ちたのはこれによる。

`e2e/conftest.py` の `_write_profile` が隔離 `XDG_CONFIG_HOME/fcitx5/config` に
`[Behavior]` の `ShowInputMethodInformation=False` を書くことで止める。このファイルは、
負荷に頼らずグループの変更を Controller1 で起こして表示が出ないことと、
Sekka あり・なしの両方の起動で fcitx5 がその設定を読んでいることを確かめる。
"""

from pathlib import Path

import pytest
from jeepney import new_method_call

from dbus_helpers import CONTROLLER_ADDR, drain_all, get_config

#: Sekka を外した基準の起動（`test_rss_budget.py` の `BASELINE_ADDONS` と同じ組）。
_BASELINE_ADDONS = ("keyboard", "dbus", "dbusfrontend")
_SEKKA_ADDONS = ("sekka", "keyboard", "dbus", "dbusfrontend")

#: fcitx5 の大域設定の URI（`Controller1.GetConfig` が受け取る）。
_GLOBAL_CONFIG_URI = "fcitx://config/global"


def _auxup_の列(step) -> list:
    """drain_all の結果のすべての UpdateClientSideUI について、auxUp（body[2]）の
    テキストを連結した文字列の列を返す。最後の1つだけでなく途中の表示も見る。"""
    return [
        "".join(text for text, _flag in sig.body[2])
        for sig in step.get("UpdateClientSideUI", [])
    ]


@pytest.mark.e2e
def test_入力メソッドのグループが変わってもauxUpに入力メソッド名が出ない(
    sekka_session_factory, mini_dict_db
):
    """Controller1 の SetInputMethodGroupInfo で、隔離プロファイルと同じ中身の
    グループを書き戻す。fcitx5 は現在のグループの変更として扱い、表示の設定が
    有効なら30ms 後に auxUp へ Label（`'石'`）を出し、1秒後に消す。設定で止めて
    あれば、どの UpdateClientSideUI の auxUp も空のまま。"""
    session = sekka_session_factory(dict_path=mini_dict_db)
    drain_all(session.conn, session.queue)
    session.queue.clear()

    session.conn.send_and_get_reply(
        new_method_call(
            CONTROLLER_ADDR,
            "SetInputMethodGroupInfo",
            "ssa(ss)",
            ("Default", "us", [("sekka", "")]),
        )
    )
    # 表示は30ms 後に出て1秒で消える。1.5秒静かになるまで受け取る。
    step = drain_all(session.conn, session.queue, settle=1.5, hard_timeout=5.0)

    auxups = _auxup_の列(step)
    assert all(text == "" for text in auxups), (
        f"グループの変更の後に auxUp へ fcitx5 の入力メソッド名の表示が出た: 実測 {auxups!r}"
    )


@pytest.mark.e2e
@pytest.mark.parametrize(
    "enable_addons",
    [_SEKKA_ADDONS, _BASELINE_ADDONS],
    ids=["Sekkaあり", "Sekkaなしの基準"],
)
def test_隔離プロファイルの起動でfcitx5が入力メソッド名の表示を切っている(
    sekka_session_factory, mini_dict_db, isolated_env, enable_addons
):
    """Sekka ありの起動と、Sekka を外した基準の起動（RSS・起動時間の比較相手）の
    両方で、隔離 `XDG_CONFIG_HOME/fcitx5/config` に設定があり、起動した fcitx5 が
    それを読んで `ShowInputMethodInformation` を False にしている。"""
    session = sekka_session_factory(dict_path=mini_dict_db, enable_addons=enable_addons)

    config_text = (
        Path(isolated_env["XDG_CONFIG_HOME"]) / "fcitx5" / "config"
    ).read_text(encoding="utf-8")
    assert "[Behavior]" in config_text and "ShowInputMethodInformation=False" in config_text, (
        f"隔離プロファイルの fcitx5/config に設定が無い: {config_text!r}"
    )

    (_sig, value), _desc = get_config(session.conn, _GLOBAL_CONFIG_URI)
    behavior_sig, behavior = value["Behavior"]
    assert behavior_sig == "a{sv}"
    assert behavior["ShowInputMethodInformation"] == ("s", "False"), (
        "起動した fcitx5 の ShowInputMethodInformation が False でない: "
        f"実測 {behavior.get('ShowInputMethodInformation')!r}"
    )
