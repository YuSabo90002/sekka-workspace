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
import re
import shutil
import time
from pathlib import Path
from typing import Dict

import pytest

from conftest import OMIT_LINE, REPO_ROOT, SEKKA_PREFIX, _terminate_process, convert_skk_dictionary
from dbus_helpers import (
    CONTROL,
    KEYSYM,
    SEKKA_ADDON_URI,
    drain_all,
    get_config,
    process_key,
    send_text,
    set_config,
)
from test_config_dictionary_path import _enter_selecting_mode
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


_LEARNING_DICT_SKK = REPO_ROOT / "e2e" / "fixtures" / "learning-dict.skk"

# v1.0 の利用者の `sekka.conf` に実際に書かれている文字列そのもの（履歴上の
# 事実）なので、テストが持つ。製品側の比較対象 `kLegacyDefaultDictionaryPath`
# が黙ってずれたときに気づけるよう、`_legacy_default_from_header()` と
# 突き合わせる（D-133 / D-79。CONTEXT.md Claude's Discretion の選択）。
_V1_0_DEFAULT_DICTIONARY_PATH = "/usr/share/fcitx5/sekka/master-dict.db"


def _legacy_default_from_header() -> str:
    """`fcitx5-sekka/src/sekkaconfig.h` の `kLegacyDefaultDictionaryPath` を
    正規表現で読み、テスト側の `_V1_0_DEFAULT_DICTIONARY_PATH` と突き合わせる
    ための実測値を返す（`conftest.py` の `_expected_skkjisyo_sha256` と同じ
    体裁。D-79: 期待値をテスト側に直書きするだけで終わらせず、製品側の定数と
    突き合わせる）。取り出せなければ `pytest.fail` する。
    """
    header_path = REPO_ROOT / "fcitx5-sekka" / "src" / "sekkaconfig.h"
    text = header_path.read_text(encoding="utf-8")
    match = re.search(r'kLegacyDefaultDictionaryPath\s*=\s*"([^"]+)"', text)
    if not match:
        pytest.fail(
            f"{header_path} から kLegacyDefaultDictionaryPath を取り出せませんでした"
        )
    return match.group(1)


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


@pytest.mark.e2e
@pytest.mark.slow
def test_旧既定値のDictionaryPathは探索に読み替えられGetConfigは空を返しconfは書き戻されない(
    package_prefix, sekka_session_factory, isolated_env
):
    """D-133 / PATH-05 / D-122: `sekka.conf` に v1.0 の旧既定値
    `DictionaryPath=/usr/share/fcitx5/sekka/master-dict.db` を書いて起動すると、
    次の3点が成り立つことを確かめる。(1) 探索で prefix の辞書が読まれ、
    `Nihongo` が `日本語` に変換・確定される。(2) `GetConfig` の
    `DictionaryPath` が `("s", "")` を返す。(3) `sekka.conf` のバイト列が、
    起動直後・変換と `GetConfig` のあと・fcitx5 を SIGTERM で終了させたあとの
    どの時点でも同一で、旧既定値の行が残っている（書き戻されない）。

    このテストでは `set_config` を一度も呼ばない（呼ぶと製品が正当に
    `sekka.conf` を保存するので「書き戻されない」を観測できなくなる）。
    """
    prefix = package_prefix(_MINI_DICT_SKK)
    prefix_dict = _prefix_master_dict(prefix)

    legacy = _V1_0_DEFAULT_DICTIONARY_PATH
    assert _legacy_default_from_header() == legacy, (
        "sekkaconfig.h の kLegacyDefaultDictionaryPath がテスト側の"
        f"_V1_0_DEFAULT_DICTIONARY_PATH（{legacy!r}）とずれている"
    )
    assert not _user_side_master_dict(isolated_env).exists(), (
        "前提が崩れている: ユーザー側（XDG_DATA_HOME）に辞書が既にある"
    )

    session = sekka_session_factory(dict_path=legacy, env_overrides=_search_env(prefix))

    conf_path = _sekka_conf_path(isolated_env)
    before = conf_path.read_bytes()
    conf_lines = before.decode("utf-8").splitlines()
    matching_lines = [line for line in conf_lines if line == f"DictionaryPath={legacy}"]
    assert len(matching_lines) == 1, (
        f"sekka.confに旧既定値の行がちょうど1行書かれているはず（実測: {conf_lines}）"
    )

    _wait_for_log_line(session.log_path, f"loaded the master dictionary: {prefix_dict}")

    conn, addr, queue = session.conn, session.addr, session.queue
    assert all(send_text(conn, addr, "Nihongo")), (
        "Nihongo の全キーが handled=True であるべき"
    )
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step = drain_all(conn, queue, settle=0.1)
    assert step["UpdateFormattedPreedit"][-1].body[0] == [("日本語", 0)], (
        "旧既定値が探索に読み替えられていない（ひらがなのまま）"
        f"（実測: {step['UpdateFormattedPreedit'][-1].body[0]}）"
    )
    queue.clear()

    assert process_key(conn, addr, KEYSYM["d"]) is True
    step2 = drain_all(conn, queue, settle=0.1)
    assert step2["CommitString"][-1].body == ("日本語",), (
        "CommitStringの中身が日本語になっていない"
        f"（実測: {step2['CommitString'][-1].body}）"
    )

    value, _desc = get_config(conn, SEKKA_ADDON_URI)
    assert value[1]["DictionaryPath"] == ("s", ""), (
        "GetConfigのDictionaryPathが空文字列を返していない"
        f"（実測: {value[1]['DictionaryPath']}）"
    )

    assert conf_path.read_bytes() == before, (
        "変換とGetConfigのあとにsekka.confが書き換わっている（D-122違反）"
    )

    _terminate_process(session.proc, name="fcitx5-legacy-default", log_path=session.log_path)
    assert conf_path.read_bytes() == before, (
        "fcitx5終了後にsekka.confが書き換わっている（D-122違反）"
    )


@pytest.mark.e2e
@pytest.mark.slow
def test_SetConfigでDictionaryPathを空にすると再起動なしで探索した辞書へ切り替わる(
    mini_dict_db, package_prefix, sekka_session_factory, isolated_env
):
    """D-134 / PATH-07: 明示パス（辞書 A = ミニ辞書）で起動した fcitx5 に
    `SetConfig` で `DictionaryPath` を空文字列にすると、再起動なしで探索結果
    （辞書 B = prefix の学習用辞書）へ切り替わることを確かめる。辞書 A と B は
    それぞれにしか無い語（`Kanji` → `漢字` の有無）で区別する。
    """
    prefix = package_prefix(_LEARNING_DICT_SKK)
    prefix_dict = _prefix_master_dict(prefix)
    assert not _user_side_master_dict(isolated_env).exists(), (
        "前提が崩れている: ユーザー側（XDG_DATA_HOME）に辞書が既にある"
    )

    session = sekka_session_factory(dict_path=mini_dict_db, env_overrides=_search_env(prefix))
    conn, addr, queue = session.conn, session.addr, session.queue

    _wait_for_log_line(session.log_path, f"loaded the master dictionary: {mini_dict_db}")

    candidates_before, _cursor = _enter_selecting_mode(conn, addr, queue, "Kanji")
    assert "漢字" not in candidates_before, (
        "差し替え前のミニ辞書（辞書A）に漢字が無いはずなのに候補に現れている"
        f"（実測: {candidates_before}）"
    )

    assert process_key(conn, addr, KEYSYM["g"], state=CONTROL) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    set_config(conn, SEKKA_ADDON_URI, {"DictionaryPath": ("s", "")})
    queue.clear()

    _wait_for_log_line(session.log_path, f"loaded the master dictionary: {prefix_dict}")

    candidates_after, _cursor2 = _enter_selecting_mode(conn, addr, queue, "Kanji")
    assert "漢字" in candidates_after, (
        "切り替え後の探索した辞書（辞書B）に漢字があるはずなのに候補に現れていない"
        f"（実測: {candidates_after}）"
    )

    value, _desc = get_config(conn, SEKKA_ADDON_URI)
    assert value[1]["DictionaryPath"] == ("s", ""), (
        "GetConfigのDictionaryPathが空文字列を返していない"
        f"（実測: {value[1]['DictionaryPath']}）"
    )
    assert session.proc.poll() is None, (
        "fcitx5プロセスが再起動せず生きているべき（辞書切り替えは再起動を要しない）"
    )


@pytest.mark.e2e
@pytest.mark.slow
def test_XDG_DATA_HOMEに0444で置いた辞書がprefixの辞書より優先される(
    package_prefix, sekka_dict_tool, sekka_session_factory, isolated_env
):
    """D-135(a) / PATH-03: `$XDG_DATA_HOME/fcitx5/sekka/master-dict.db` に
    0444 で置いた辞書（ユーザー側、学習用辞書）が、prefix の辞書（ミニ辞書）
    より優先して読まれることを確かめる。ユーザー側とprefix側は、それぞれに
    しか無い語（ユーザー側: `Kanji` → `漢字`、prefix側: `OkonaU` → `行う`）で
    区別する。
    """
    prefix = package_prefix(_MINI_DICT_SKK)
    prefix_dict = _prefix_master_dict(prefix)

    user_master = _user_side_master_dict(isolated_env)
    convert_skk_dictionary(sekka_dict_tool, _LEARNING_DICT_SKK, user_master)

    session = sekka_session_factory(dict_path=OMIT_LINE, env_overrides=_search_env(prefix))
    conn, addr, queue = session.conn, session.addr, session.queue

    _wait_for_log_line(session.log_path, f"loaded the master dictionary: {user_master}")
    log_text = session.log_path.read_text(encoding="utf-8", errors="replace")
    assert f"loaded the master dictionary: {prefix_dict}" not in log_text, (
        "prefix側の辞書まで採用されている（採用は1件だけのはず）"
        f"（ログ全文の末尾: {log_text[-2000:]}）"
    )

    assert all(send_text(conn, addr, "OkonaU")), "OkonaU の全キーが handled=True であるべき"
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step = drain_all(conn, queue, settle=0.1)
    assert step["UpdateFormattedPreedit"][-1].body[0] != [("行う", 0)], (
        "prefix側にしか無い語が変換されてしまっている"
        f"（実測: {step['UpdateFormattedPreedit'][-1].body[0]}）"
    )
    assert process_key(conn, addr, KEYSYM["Escape"], state=0) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    candidates, _cursor = _enter_selecting_mode(conn, addr, queue, "Kanji")
    assert "漢字" in candidates, (
        f"ユーザー側にしか無い語が候補に出ていない（実測: {candidates}）"
    )


@pytest.mark.e2e
@pytest.mark.slow
def test_XDG_DATA_HOMEの辞書が書き込み可能なら拒否通知が出てprefixの辞書で変換できる(
    fake_notification_daemon, package_prefix, sekka_dict_tool, sekka_session_factory, isolated_env
):
    """D-135(b) / CR-01 / D-124 / D-125: `$XDG_DATA_HOME` に置いたユーザー側
    辞書が書き込み可能（0644）だと、CR-01（`walkDictionaryCandidates` の
    `access(W_OK)` 判定）により拒否通知が届き、その候補は飛ばされて prefix の
    辞書（ミニ辞書）で変換できることを確かめる。書き込み可能な辞書が読まれる
    ことを期待する assert は書かない（CR-01 は緩めない）。
    """
    prefix = package_prefix(_MINI_DICT_SKK)
    prefix_dict = _prefix_master_dict(prefix)

    user_master = _user_side_master_dict(isolated_env)
    convert_skk_dictionary(sekka_dict_tool, _LEARNING_DICT_SKK, user_master)
    user_master.chmod(0o644)
    assert user_master.stat().st_mode & 0o200, (
        "ユーザー側辞書が書き込み可能になっていない（テスト前提が崩れている）"
    )

    session = sekka_session_factory(
        dict_path=OMIT_LINE, env_overrides=_search_env(prefix), enable_addons=_ENABLE_ADDONS
    )
    conn, addr, queue = session.conn, session.addr, session.queue

    fake_notification_daemon.wait_for_notify(timeout=10)
    notifications = fake_notification_daemon.notifications
    refused_notices = [
        n
        for n in notifications
        if "refused to load the master dictionary for safety because its path is writable"
        in n[4]
        and str(user_master) in n[4]
    ]
    assert refused_notices, (
        "書き込み可能なユーザー側辞書の拒否通知が届いていない"
        f"（全通知: {notifications}）"
    )
    not_found_notices = [
        n
        for n in notifications
        if n[4].startswith("master dictionary not found in the search locations: ")
    ]
    assert not not_found_notices, (
        "prefix側で採用できたはずなのに「見つからない」要約通知が付いている"
        f"（実測: {not_found_notices}）"
    )

    _wait_for_log_line(session.log_path, f"loaded the master dictionary: {prefix_dict}")

    assert all(send_text(conn, addr, "OkonaU")), "OkonaU の全キーが handled=True であるべき"
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step = drain_all(conn, queue, settle=0.1)
    assert step["UpdateFormattedPreedit"][-1].body[0] == [("行う", 0)], (
        "prefix側の辞書が読まれていない（拒否したはずのユーザー側が採用されている？）"
        f"（実測: {step['UpdateFormattedPreedit'][-1].body[0]}）"
    )
    assert process_key(conn, addr, KEYSYM["Escape"], state=0) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    candidates, _cursor = _enter_selecting_mode(conn, addr, queue, "Kanji")
    assert "漢字" not in candidates, (
        f"拒否されたはずのユーザー側の語が候補に出てしまっている（実測: {candidates}）"
    )
