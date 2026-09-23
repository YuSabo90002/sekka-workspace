"""SC1: フル辞書（SKK-JISYO.L由来、175,789キー）が隔離fcitx5にロードされ、
実機で変換に使われることを検証するE2E（03-01-PLAN.md Task 1/2）。

この1本目（`test_フル辞書がロードされ日本語へ変換される`）が通れば、SKK-JISYO.L
の探索・ハッシュ照合・辞書生成・0444の権限不変条件・隔離環境・fcitx5のロード・
Ctrl-Jの変換がすべて噛み合っていることが証明される。フル辞書の出どころは
`sekka-dict-tool` を直接叩いたfixture（`fulldict_db`）である（D-78）。

2本目（`test_CMakeが生成したマスター辞書がロードされ変換に使われる`）は
`-DSEKKA_BUILD_DICT=ON` を明示した **CMakeビルドが生成した** master-dict.db
（`cmake_master_dict` fixture、`e2e/conftest.py`）を使う（D-78）。このテストが
落ちて1本目が通っているなら、原因は変換ではなくCMake統合側にある。
"""

import subprocess
from pathlib import Path

import pytest

from dbus_helpers import (
    CONTROL,
    KEYSYM,
    drain_all,
    process_key,
    send_text,
)


def _read_cmake_install_prefix(build_dir: Path) -> Path:
    """`cmake_master_dict` の構成時に渡した `CMAKE_INSTALL_PREFIX` を
    `CMakeCache.txt` から読み戻す（fixtureはmaster-dict.dbのパスだけを返すため、
    installの検証はテスト関数側でこの経路から辿る）。
    """
    cache_path = build_dir / "CMakeCache.txt"
    cache_text = cache_path.read_text(encoding="utf-8")
    for line in cache_text.splitlines():
        if line.startswith("CMAKE_INSTALL_PREFIX:PATH="):
            return Path(line.split("=", 1)[1])
    pytest.fail(f"{cache_path} に CMAKE_INSTALL_PREFIX が見つかりません")


@pytest.mark.e2e
@pytest.mark.fulldict
@pytest.mark.slow
def test_フル辞書がロードされ日本語へ変換される(sekka_session_factory, fulldict_db):
    session = sekka_session_factory(dict_path=fulldict_db)
    conn = session.conn
    addr = session.addr
    queue = session.queue

    assert all(send_text(conn, addr, "Nihongo")), (
        "Nihongo の全キーが handled=True であるべき"
    )
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True

    step = drain_all(conn, queue, settle=0.1)
    assert step["UpdateFormattedPreedit"][-1].body[0] == [("日本語", 0)], (
        "フル辞書ロード後のCtrl-Jでプリエディットが「日本語」になっていない"
    )
    # D-47: 遅延コミットはフル辞書でも変わらない。Ctrl-J直後にCommitStringは出ない。
    assert "CommitString" not in step, "Ctrl-J直後にCommitStringが出てはいけない（D-47）"


@pytest.mark.e2e
@pytest.mark.fulldict
@pytest.mark.slow
def test_CMakeが生成したマスター辞書がロードされ変換に使われる(
    sekka_session_factory, cmake_master_dict
):
    """D-78: SC1の検証だけはCMake生成物を使う。このテストが落ちて
    `test_フル辞書がロードされ日本語へ変換される` が通っているなら、原因は
    変換ではなくCMake統合側にある。
    """
    generated = cmake_master_dict
    build_dir = generated.parent

    session = sekka_session_factory(dict_path=generated)
    conn = session.conn
    addr = session.addr
    queue = session.queue

    assert all(send_text(conn, addr, "Nihongo")), (
        "Nihongo の全キーが handled=True であるべき"
    )
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True

    step = drain_all(conn, queue, settle=0.1)
    assert step["UpdateFormattedPreedit"][-1].body[0] == [("日本語", 0)], (
        "CMake生成物ロード後のCtrl-Jでプリエディットが「日本語」になっていない"
    )
    assert "CommitString" not in step, "Ctrl-J直後にCommitStringが出てはいけない（D-47）"

    # install側の権限不変条件（FR-015の「同梱」側）も同じテストで固める。
    # CMakeLists.txt の PERMISSIONS OWNER_READ GROUP_READ WORLD_READ が
    # 効いていることの直接確認であり、これが崩れると配布先でaccess(W_OK)
    # ガードに弾かれる（CR-01）。fixtureではなくテスト関数側に置き、失敗した
    # ときに「ロードは通るがinstallの権限が違う」と切り分けられるようにする。
    install_prefix = _read_cmake_install_prefix(build_dir)
    install_result = subprocess.run(
        ["cmake", "--install", str(build_dir)], capture_output=True, text=True
    )
    assert install_result.returncode == 0, (
        "cmake --install が失敗しました:\n"
        f"stdout:\n{install_result.stdout}\nstderr:\n{install_result.stderr}"
    )

    installed_candidates = list(install_prefix.rglob("master-dict.db"))
    assert len(installed_candidates) == 1, (
        f"install後のmaster-dict.dbが1件に定まりません: {installed_candidates}"
    )
    installed_mode = installed_candidates[0].stat().st_mode
    assert installed_mode & 0o222 == 0, (
        "cmake --install 後のmaster-dict.dbに書き込みビットが立っています"
        f"（CMakeLists.txtのPERMISSIONS指定が効いていない）: {oct(installed_mode)}"
    )
