"""D-46 の隔離不変条件（`assert_isolation_invariants`）が実際に門番として
発火することを検証する。

「fixture に assert を書いた」だけでは、その assert が実際に発火するかは
わからない。実デスクトップの fcitx5 設定を実際に書き換えてしまった事故
（.planning/PROJECT.md §Context「検証環境の制約（重要）」、
.planning/STATE.md §Blockers/Concerns）が起点であり、ここではその門番を
故意に条件を崩して確かめる。fcitx5 は一切起動しない（起動しないこと自体が
D-46 の要求。T-02-01 の緩和策の独立検証）。
"""

import pytest

from conftest import assert_isolation_invariants


def test_正常なisolated_envはassert_isolation_invariantsを素通りする(isolated_env):
    # 陽性対照: 正常な isolated_env が誤って失敗しないことも合わせて確認する。
    assert_isolation_invariants(isolated_env)


def test_実デスクトップのセッションバスへ差し替えると失敗する(isolated_env):
    # D-46条件(1): DBUS_SESSION_BUS_ADDRESS は fixture 自身が起こしたバスを
    # 指していなければならない。dbus-run-session 禁止の理由そのもの
    # （サービス自動起動で実デスクトップのバスへ接続した実績がある）。
    broken = dict(isolated_env)
    broken["DBUS_SESSION_BUS_ADDRESS"] = "unix:path=/run/user/1000/bus"
    with pytest.raises(AssertionError):
        assert_isolation_invariants(broken)


@pytest.mark.parametrize(
    "var_name",
    [
        "HOME",
        "XDG_CONFIG_HOME",
        "XDG_DATA_HOME",
        "XDG_CACHE_HOME",
        "XDG_STATE_HOME",
        "XDG_RUNTIME_DIR",
    ],
)
def test_HOMEとXDG系のいずれかが隔離先の外だと失敗する(isolated_env, var_name):
    # D-46条件(2): HOME / XDG_CONFIG_HOME / XDG_DATA_HOME / XDG_CACHE_HOME /
    # XDG_STATE_HOME / XDG_RUNTIME_DIR の6変数すべてが隔離先を指していなければ
    # ならない。差し替え漏れがあると、ユーザーの実 ~/.config/fcitx5/conf を
    # 書き換えうる。6変数すべてを独立にparametrizeし、どれ1つが崩れても
    # 失敗することを示す。
    broken = dict(isolated_env)
    broken[var_name] = "/home/someone"
    with pytest.raises(AssertionError):
        assert_isolation_invariants(broken)


@pytest.mark.parametrize("var_name", ["WAYLAND_DISPLAY", "DISPLAY"])
def test_WAYLANDまたはXのディスプレイ変数が残っていると失敗する(isolated_env, var_name):
    # D-46条件(3): WAYLAND_DISPLAY と DISPLAY は unset（キー自体が存在しない）
    # でなければならない。残っていると実コンポジタへ接続してしまう
    # D-43の前提を破る。
    broken = dict(isolated_env)
    broken[var_name] = "wayland-1" if var_name == "WAYLAND_DISPLAY" else ":0"
    with pytest.raises(AssertionError):
        assert_isolation_invariants(broken)
