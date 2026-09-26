"""Task 1 で `fcitx5_launcher` に足した `env_overrides` が隔離を破れないことを、
門番を故意に踏んで確かめるファイル（Phase 7: T-07-01）。

`test_isolation_invariants.py` と同じく「assert を書いただけでは発火するかは
分からない」ため、実際に許可外のキーや隔離 HOME の外を指す値を渡して
`AssertionError` が上がることを実際に確かめる。このファイルでは fcitx5 を
一度も起動しない。
"""

from pathlib import Path

import pytest

from conftest import OMIT_LINE


def test_env_overridesで許可外の変数を上書きしようとするとfcitx5を起動する前に失敗する(
    fcitx5_launcher, isolated_env, isolated_home
):
    with pytest.raises(AssertionError) as exc_info:
        fcitx5_launcher(
            dict_path=OMIT_LINE,
            env_overrides={"DBUS_SESSION_BUS_ADDRESS": "unix:path=/run/user/1000/bus"},
        )
    assert "DBUS_SESSION_BUS_ADDRESS" in str(exc_info.value), (
        f"例外メッセージに許可外キー名が含まれない: {exc_info.value}"
    )

    # 起動もファイル書き込みもしていないこと。
    assert not (isolated_home / "fcitx5.log").exists(), (
        "許可外キーの上書きなのにfcitx5が起動してしまっている（ログが作られた）"
    )
    assert not (
        Path(isolated_env["XDG_CONFIG_HOME"]) / "fcitx5" / "conf" / "sekka.conf"
    ).exists(), "許可外キーの上書きなのにsekka.confが書かれてしまっている"


def test_env_overridesでXDG_DATA_HOMEを隔離HOMEの外へ向けるとfcitx5を起動する前に失敗する(
    fcitx5_launcher, isolated_env, isolated_home, tmp_path
):
    outside = tmp_path / "outside-home-data"
    assert not outside.is_relative_to(isolated_home), (
        "前提が崩れている: outsideがisolated_home配下になっている"
    )

    with pytest.raises(AssertionError) as exc_info:
        fcitx5_launcher(dict_path=OMIT_LINE, env_overrides={"XDG_DATA_HOME": str(outside)})
    assert "D-46(2)" in str(exc_info.value), (
        f"例外メッセージにD-46(2)が含まれない: {exc_info.value}"
    )

    # 起動もファイル書き込みもしていないこと。
    assert not (isolated_home / "fcitx5.log").exists(), (
        "隔離HOMEの外への上書きなのにfcitx5が起動してしまっている（ログが作られた）"
    )
    assert not (
        Path(isolated_env["XDG_CONFIG_HOME"]) / "fcitx5" / "conf" / "sekka.conf"
    ).exists(), "隔離HOMEの外への上書きなのにsekka.confが書かれてしまっている"
