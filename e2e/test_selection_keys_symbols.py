"""選択キーを文字列で設定し、記号も使えることの隔離 DBus E2E。

設定 `SelectionKeys` は文字列（既定 `asdfjkl`）。英小文字・数字・記号（大文字とスペース以外）を
1〜10文字、重ねずに書く。並びがラベルの順で、文字数が1ページの件数。libsekka が受け付けない値の
ときは既定の `asdfjkl` を使い、fcitx5 の通知で知らせる（同じ値では繰り返さない）。

設定は `Controller1.SetConfig` で変える（`e2e/test_candidate_paging.py` と同じ方法）。観測点は
UpdateFormattedPreedit・UpdateClientSideUI・CommitString・ForwardKey と、隔離バスに置いた偽の
通知デーモン（`e2e/test_dict_error_notification.py` の `FakeNotificationDaemon`）が受けた `Notify`
だけである。ラベルと件数を見るテストはフル辞書（`fulldict_db`）の `Kanji` を使い、フル辞書が
無いときは skip する。
"""

from __future__ import annotations

import pytest

from dbus_helpers import (
    KEYSYM,
    SEKKA_ADDON_URI,
    get_config,
)
from test_candidate_paging import (
    _ページを読む,
    _キー,
    _session,
    _確定列,
    _設定,
    _転送列,
    _開く,
)
from test_dict_error_notification import (  # noqa: F401（フィクスチャとして使う）
    _ENABLE_ADDONS,
    fake_notification_daemon,
)

SEMICOLON = ord(";")
HOME_ROW = "asdfjkl"


@pytest.mark.e2e
@pytest.mark.fulldict
def test_記号を足した選択キーでは1ページ8件で記号のラベルが付き記号のキーで8番目を確定する(
    fulldict_db, sekka_session_factory
):
    """打鍵列: SelectionKeys=`asdfjkl;` で `Kanji` Ctrl-J Ctrl-J `;`。"""
    s = _session(sekka_session_factory, fulldict_db)
    _設定(s, SelectionKeys="asdfjkl;")
    value, _desc = get_config(s.conn, SEKKA_ADDON_URI)
    assert value[1]["SelectionKeys"] == ("s", "asdfjkl;"), f"実測: {value[1].get('SelectionKeys')}"

    _staged, page = _開く(s, "Kanji")
    assert page.labels == [f"{k}. " for k in "asdfjkl;"], f"ラベル: {page}"
    assert len(page.candidates) == 8 and page.has_next, f"1ページ8件でない: {page}"
    step = _キー(s, SEMICOLON)
    assert _確定列(step) == [page.candidates[7]], f"; の確定: {_確定列(step)}"
    assert _転送列(step) == [], "選択キーの ; が転送された"
    assert _ページを読む(step) is None, "確定の後も候補ウィンドウが開いている"


@pytest.mark.e2e
@pytest.mark.fulldict
def test_Dvorakの中段を選択キーにするとそのラベルと件数になる(fulldict_db, sekka_session_factory):
    s = _session(sekka_session_factory, fulldict_db)
    _設定(s, SelectionKeys="aoeuhtns")
    _staged, page = _開く(s, "Kanji")
    assert page.labels == [f"{k}. " for k in "aoeuhtns"], f"ラベル: {page}"
    assert len(page.candidates) == 8, f"1ページ8件でない: {page}"
    step = _キー(s, KEYSYM["u"])
    assert _確定列(step) == [page.candidates[3]], f"u の確定: {_確定列(step)}"
    assert _転送列(step) == []


@pytest.mark.e2e
@pytest.mark.fulldict
def test_sticky_shiftと同じ記号の選択キーは候補ウィンドウの中では選択で外ではsticky_shift(
    fulldict_db, sekka_session_factory
):
    """StickyShiftKey=`semicolon`・SelectionKeys=`asdfjkl;`。ウィンドウの中の `;` は8番目を
    確定し、外の `;` `k` は今と同じく `K` になる。"""
    s = _session(sekka_session_factory, fulldict_db)
    _設定(s, SelectionKeys="asdfjkl;", StickyShiftKey="semicolon")
    _staged, page = _開く(s, "Kanji")
    step = _キー(s, SEMICOLON)
    assert _確定列(step) == [page.candidates[7]], f"; の確定: {_確定列(step)}"
    assert _転送列(step) == []

    _キー(s, SEMICOLON)
    step = _キー(s, KEYSYM["k"])
    assert _確定列(step) == []
    preedit = step.get("UpdateFormattedPreedit")
    assert preedit and "".join(t for t, _f in preedit[-1].body[0]) == "K", (
        f"ウィンドウの外の ; k が K にならない: {preedit and preedit[-1].body[0]}"
    )


@pytest.mark.e2e
@pytest.mark.fulldict
@pytest.mark.parametrize("keys", ["ASDF", "as df", "asda", "abcdefghijk", ""])
def test_正しくない選択キーでは既定のasdfjklになる(fulldict_db, sekka_session_factory, keys):
    s = _session(sekka_session_factory, fulldict_db)
    _設定(s, SelectionKeys="1234567890")
    _設定(s, SelectionKeys=keys)
    _staged, page = _開く(s, "Kanji")
    assert page.labels == [f"{k}. " for k in HOME_ROW], f"{keys!r} のときのラベル: {page}"
    assert len(page.candidates) == 7, f"{keys!r} のとき1ページ7件でない: {page}"


@pytest.mark.e2e
@pytest.mark.slow
def test_正しくない選択キーは通知で知らせ同じ値では繰り返さない(
    fake_notification_daemon, sekka_session_factory, mini_dict_db
):
    s = sekka_session_factory(dict_path=mini_dict_db, enable_addons=_ENABLE_ADDONS)
    _設定(s, SelectionKeys="ASDF")
    fake_notification_daemon.wait_for_notify(timeout=10)
    notifications = fake_notification_daemon.notifications
    assert len(notifications) == 1, f"通知の数: {notifications}"
    app_name, _replaces_id, _icon, summary, body = notifications[0][:5]
    assert app_name == "sekka"
    assert "selection keys" in summary, f"通知の題: {summary}"
    assert body.endswith("ASDF") and "asdfjkl" in body, f"通知の本文: {body}"

    # 同じ値をもう一度設定しても通知は増えない。
    _設定(s, SelectionKeys="ASDF")
    with pytest.raises(TimeoutError):
        fake_notification_daemon.wait_for_notify_count(2, timeout=1.5)

    # 正しい値を挟むと、同じ正しくない値でもまた知らせる。
    _設定(s, SelectionKeys="asdfjkl;")
    _設定(s, SelectionKeys="ASDF")
    fake_notification_daemon.wait_for_notify_count(2, timeout=10)
    assert len(fake_notification_daemon.notifications) == 2
