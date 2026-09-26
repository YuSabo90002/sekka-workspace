"""TEST-01（D-129〜D-135）のE2E。Phase 6 で StandardPaths 化した辞書の探索が、
実 fcitx5 で実際に機能することを初めて確かめる。

全テストがパッケージ相当の一時 prefix（`package_prefix`）と `XDG_DATA_DIRS` の
絞り込みを共有する。既存 E2E（`e2e/test_config_dictionary_path.py` 等）は
`DictionaryPath` を常に明示値で書くため、Phase 6 の探索経路と既定パスの経路は
実 fcitx5 ではまだ一度も通っていない（06-01〜06-04 SUMMARY の申し送り）。この
ファイルはその穴を埋める。

製品側（`fcitx5-sekka/src` / `libsekka/src`）の不一致でテストが赤になった場合、
アプリ側のコードを直してテストを通してはならない。テストを skip / xfail /
record_only にして緑に見せてもならない。止めて gap として報告する。
"""

from __future__ import annotations

import os
import shutil
import time
from pathlib import Path
from typing import Dict

import pytest

from conftest import OMIT_LINE, REPO_ROOT, SEKKA_PREFIX
from dbus_helpers import CONTROL, KEYSYM, drain_all, process_key, send_text
from test_dict_error_notification import FakeNotificationDaemon, _ENABLE_ADDONS

_MINI_DICT_SKK = REPO_ROOT / "libsekka" / "tests" / "fixtures" / "mini-dict.skk"


def _process_environ(pid: int) -> Dict[str, str]:
    """`/proc/<pid>/environ` を読み、プロセスが実際に持っている環境変数の辞書を
    返す。ハーネスが `env_overrides` として渡した値ではなく、起動したプロセスが
    実際に受け取った環境を見るため（07-RESEARCH.md Pitfall 1の実測）。
    """
    raw = Path(f"/proc/{pid}/environ").read_bytes()
    env: Dict[str, str] = {}
    for chunk in raw.split(b"\0"):
        if not chunk:
            continue
        name, _, value = chunk.partition(b"=")
        env[name.decode("utf-8", errors="surrogateescape")] = value.decode(
            "utf-8", errors="surrogateescape"
        )
    return env


def _wait_for_log_line(log_path: Path, needle: str, timeout: float = 10.0) -> None:
    """`log_path` のテキストに `needle` が現れるまで待つ。現れなければ
    `pytest.fail` する（メッセージに `needle` とログ末尾40行を含める）。
    """
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if log_path.exists():
            text = log_path.read_text(encoding="utf-8", errors="replace")
            if needle in text:
                return
        time.sleep(0.05)
    text = log_path.read_text(encoding="utf-8", errors="replace") if log_path.exists() else ""
    tail = "\n".join(text.splitlines()[-40:])
    pytest.fail(f"fcitx5ログに {needle!r} が現れなかった。ログ末尾40行:\n{tail}")


def _fcitx5_builtin_pkgdatadir() -> Path:
    """fcitx5本体の組み込みpkgdatadir（`<prefix>/share/fcitx5`）を返す。
    `isolated_env` のfcitx5 prefixの導き方と同じ（`:642`）。
    """
    fcitx5_bin = shutil.which("fcitx5")
    if fcitx5_bin is None:
        pytest.fail("fcitx5 が PATH に見つからない")
    return Path(os.path.realpath(fcitx5_bin)).resolve().parents[1] / "share" / "fcitx5"


def _user_side_master_dict(env: Dict[str, str]) -> Path:
    return Path(env["XDG_DATA_HOME"]) / "fcitx5" / "sekka" / "master-dict.db"


def _prefix_master_dict(prefix: Path) -> Path:
    return prefix / "share" / "fcitx5" / "sekka" / "master-dict.db"


def _sekka_conf_path(env: Dict[str, str]) -> Path:
    return Path(env["XDG_CONFIG_HOME"]) / "fcitx5" / "conf" / "sekka.conf"


def _search_env(prefix: Path) -> Dict[str, str]:
    return {"XDG_DATA_DIRS": str(prefix / "share")}


@pytest.mark.e2e
@pytest.mark.slow
def test_XDG_DATA_DIRSの一時prefixにだけある辞書で変換できる(
    package_prefix, sekka_session_factory, isolated_env
):
    """D-129 / D-131: `DictionaryPath` を書かず（`OMIT_LINE`）、`XDG_DATA_DIRS`
    をパッケージ相当の一時 prefix だけに向けた隔離 fcitx5 が、その prefix の
    ミニ辞書で `Nihongo` を `日本語` に変換・確定できることを確かめる。合否は
    「ミニ辞書の語が変換できること」である。
    """
    prefix = package_prefix(_MINI_DICT_SKK)
    prefix_dict = _prefix_master_dict(prefix)
    assert prefix_dict.is_file(), f"prefixの辞書が生成されていない: {prefix_dict}"

    # 前提（D-131）: ユーザー側・組み込み側のどちらにも辞書が無い。
    assert not _user_side_master_dict(isolated_env).exists(), (
        "前提が崩れている: ユーザー側（XDG_DATA_HOME）に辞書が既にある"
    )
    builtin_dict = _fcitx5_builtin_pkgdatadir() / "sekka" / "master-dict.db"
    assert not builtin_dict.exists(), (
        f"前提が崩れている: fcitx5組み込み先に辞書が既にある: {builtin_dict}"
    )

    session = sekka_session_factory(
        dict_path=OMIT_LINE, env_overrides=_search_env(prefix)
    )

    # 前提（D-131）: fcitx5プロセスの実環境のXDG_DATA_DIRSがprefixの1件だけ。
    actual_env = _process_environ(session.proc.pid)
    assert actual_env.get("XDG_DATA_DIRS") == str(prefix / "share"), (
        "fcitx5プロセスの実環境のXDG_DATA_DIRSがprefix1件だけになっていない"
        f"（実測: {actual_env.get('XDG_DATA_DIRS')!r}）"
    )
    assert str(SEKKA_PREFIX / "share") not in actual_env.get("XDG_DATA_DIRS", "").split(":"), (
        ".sekka-prefix/share がXDG_DATA_DIRSに混入している"
        f"（実測: {actual_env.get('XDG_DATA_DIRS')!r}）"
    )
    # 前提（D-130）: sekka.confにDictionaryPath=の行が無い（行の省略が効いている）。
    conf_lines = _sekka_conf_path(isolated_env).read_text(encoding="utf-8").splitlines()
    assert not any(line.startswith("DictionaryPath=") for line in conf_lines), (
        f"sekka.confにDictionaryPath=の行が書かれてしまっている（D-130違反）: {conf_lines}"
    )

    _wait_for_log_line(session.log_path, f"loaded the master dictionary: {prefix_dict}")

    conn, addr, queue = session.conn, session.addr, session.queue
    assert all(send_text(conn, addr, "Nihongo")), (
        "Nihongo の全キーが handled=True であるべき"
    )
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step = drain_all(conn, queue, settle=0.1)
    assert step["UpdateFormattedPreedit"][-1].body[0] == [("日本語", 0)], (
        "Ctrl-J後のプリエディットが日本語になっていない"
        f"（実測: {step['UpdateFormattedPreedit'][-1].body[0]}）"
    )
    queue.clear()

    assert process_key(conn, addr, KEYSYM["d"]) is True
    step2 = drain_all(conn, queue, settle=0.1)
    assert step2["CommitString"][-1].body == ("日本語",), (
        "CommitStringの中身が日本語になっていない"
        f"（実測: {step2['CommitString'][-1].body}）"
    )
    assert session.proc.poll() is None, "fcitx5プロセスがテスト終了時点で生きているべき"


@pytest.fixture()
def fake_notification_daemon(isolated_env):
    """`org.freedesktop.Notifications` を隔離バスで名乗る偽デーモンを起動する
    （`test_dict_error_notification.py` の同名フィクスチャと同じ形。クラス
    `FakeNotificationDaemon` は import して流用し、フィクスチャ関数自体は
    このファイルに置く — フィクスチャ関数をモジュールをまたいで import すると
    依存が暗黙になるため）。

    **fcitx5を起動する前に名前を奪取しておく必要がある**（`SekkaEngine` の
    コンストラクタは初回アクティベート時に走り、そこで通知が出るため）。
    テスト関数の引数リストで `sekka_session_factory` より前に置けば、
    フィクスチャの解決順序により先に立ち上がる。
    """
    daemon = FakeNotificationDaemon(isolated_env["DBUS_SESSION_BUS_ADDRESS"])
    try:
        yield daemon
    finally:
        daemon.stop()


@pytest.mark.e2e
@pytest.mark.slow
def test_探索で辞書が見つからないとき探した場所を含む通知が届き入力は止まらない(
    fake_notification_daemon, package_prefix, sekka_session_factory, isolated_env
):
    """D-132 / PATH-06: 辞書をどこにも置かないパッケージ相当の一時 prefix だけを
    `XDG_DATA_DIRS` に向けて起動すると、探索で何も採用されず、探した場所を
    含む「見つからない」通知がちょうど1件届く。トレーサー（Task 1）の陰性対照
    でもある（同じ構成から辞書だけを抜くと変換されない）。そのあとも入力は
    止まらないことを確かめる（D-131）。
    """
    prefix = package_prefix(None)
    assert not _prefix_master_dict(prefix).exists(), (
        "前提が崩れている: prefix側に辞書が既にある"
    )
    assert not _user_side_master_dict(isolated_env).exists(), (
        "前提が崩れている: ユーザー側（XDG_DATA_HOME）に辞書が既にある"
    )
    builtin_dict = _fcitx5_builtin_pkgdatadir() / "sekka" / "master-dict.db"
    assert not builtin_dict.exists(), (
        f"前提が崩れている: fcitx5組み込み先に辞書が既にある: {builtin_dict}"
    )

    session = sekka_session_factory(
        dict_path=OMIT_LINE,
        env_overrides=_search_env(prefix),
        enable_addons=_ENABLE_ADDONS,
    )

    actual_env = _process_environ(session.proc.pid)
    assert actual_env.get("XDG_DATA_DIRS") == str(prefix / "share"), (
        "fcitx5プロセスの実環境のXDG_DATA_DIRSがprefix1件だけになっていない"
        f"（実測: {actual_env.get('XDG_DATA_DIRS')!r}）"
    )

    fake_notification_daemon.wait_for_notify(timeout=10)
    notifications = fake_notification_daemon.notifications
    not_found_notices = [
        n
        for n in notifications
        if n[4].startswith("master dictionary not found in the search locations: ")
    ]
    assert len(not_found_notices) == 1, (
        "「探索で見つからない」通知がちょうど1件のはず"
        f"（実測: {len(not_found_notices)}件、全通知: {notifications}）"
    )
    body = not_found_notices[0][4]
    assert str(_user_side_master_dict(isolated_env)) in body, (
        f"通知本文にユーザー側の探索場所が含まれない: {body}"
    )
    assert str(_prefix_master_dict(prefix)) in body, (
        f"通知本文にprefix側の探索場所が含まれない: {body}"
    )
    assert not_found_notices[0][0] == "sekka", (
        f"通知のapp_nameがsekkaでない（実測: {not_found_notices[0][0]}）"
    )

    conn, addr, queue = session.conn, session.addr, session.queue
    assert all(send_text(conn, addr, "Nihongo")), (
        "辞書が見つからなくても入力はブロックされないべき"
    )
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step = drain_all(conn, queue, settle=0.1)
    assert step["UpdateFormattedPreedit"][-1].body[0] == [("にほんご", 0)], (
        "辞書が見つからないときはひらがなのままのはず"
        f"（実測: {step['UpdateFormattedPreedit'][-1].body[0]}）"
    )
    queue.clear()

    assert process_key(conn, addr, KEYSYM["d"]) is True
    step2 = drain_all(conn, queue, settle=0.1)
    assert step2["CommitString"][-1].body == ("にほんご",), (
        "CommitStringの中身がひらがなになっていない"
        f"（実測: {step2['CommitString'][-1].body}）"
    )
    assert session.proc.poll() is None, "fcitx5プロセスがテスト終了時点で生きているべき"
