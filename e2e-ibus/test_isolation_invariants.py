"""隔離の不変条件（N1・E7）: 門番が漏れを拒むこと、起こしたプロセスが不変条件を満たすこと、
並列のテストが何も共有しないこと。あわせて、セッションの能力が候補表と補助の文字を受け取る
形であること（M030）と、フル辞書（SKK-JISYO.L）の探し方（M030）を確かめる。

門番の陰性の検査は ibus-daemon を起こさない（起こさないこと自体が門番の役目）。
"""

import hashlib
import os
import pathlib
import tempfile

import pytest

from conftest import (
    BUS_PREFIX,
    ROOT_PREFIX,
    _read_proc_cmdline,
    _read_proc_environ,
    SKKJISYO_PIN,
    assert_ibus_isolation,
    build_daemon_argv,
    build_daemon_env,
    expected_skkjisyo_sha256,
    find_skkjisyo,
    processes_in_group,
    skkjisyo_candidates,
)
from ibus_helpers import (
    CAP_AUXILIARY_TEXT,
    CAP_FOCUS,
    CAP_LOOKUP_TABLE,
    CAP_PREEDIT_TEXT,
    CONTROL_MASK,
    KEYVAL_RETURN,
    IBusError,
    check_capabilities,
    keycode_of,
)


@pytest.fixture()
def gate_root():
    """門番の検査用の隔離の一時ディレクトリ（中身は作らない）。"""
    root = pathlib.Path(tempfile.mkdtemp(dir="/tmp", prefix=ROOT_PREFIX))
    yield root
    root.rmdir()


@pytest.fixture()
def good(gate_root):
    env = build_daemon_env(gate_root, f"unix:abstract={BUS_PREFIX}gate,guid=0")
    argv = build_daemon_argv("ibus-daemon", gate_root)
    return gate_root, env, argv


def test_正しい環境と引数は門番を通る(good):
    root, env, argv = good
    assert_ibus_isolation(env, argv, root)


@pytest.mark.parametrize("name", ["IBUS_ADDRESS", "DISPLAY", "WAYLAND_DISPLAY"])
@pytest.mark.parametrize("value", ["unix:path=/tmp/leak", ""])
def test_IBUS_ADDRESSや表示の変数が漏れると拒む(good, name, value):
    root, env, argv = good
    env = dict(env, **{name: value})
    with pytest.raises(AssertionError):
        assert_ibus_isolation(env, argv, root)


@pytest.mark.parametrize(
    "name",
    [
        "HOME",
        "XDG_CONFIG_HOME",
        "XDG_CACHE_HOME",
        "XDG_DATA_HOME",
        "XDG_DATA_DIRS",
        "XDG_RUNTIME_DIR",
        "IBUS_ADDRESS_FILE",
        "IBUS_COMPONENT_PATH",
    ],
)
def test_隔離先の外を指すHOMEやXDGを拒む(good, name):
    root, env, argv = good
    env = dict(env, **{name: "/home/someone/.config"})
    with pytest.raises(AssertionError):
        assert_ibus_isolation(env, argv, root)


@pytest.mark.parametrize("name", ["HOME", "XDG_CONFIG_HOME", "IBUS_ADDRESS_FILE"])
def test_隔離先の変数が欠けると拒む(good, name):
    root, env, argv = good
    env = dict(env)
    del env[name]
    with pytest.raises(AssertionError):
        assert_ibus_isolation(env, argv, root)


@pytest.mark.parametrize(
    "bus",
    ["unix:path=/run/user/1000/bus", "unix:abstract=other-bus,guid=0", ""],
)
def test_自前でないバスを拒む(good, bus):
    root, env, argv = good
    env = dict(env, DBUS_SESSION_BUS_ADDRESS=bus)
    with pytest.raises(AssertionError):
        assert_ibus_isolation(env, argv, root)


@pytest.mark.parametrize("extra", ["--replace", "-r", "--xim", "--single"])
def test_危険な引数を拒む(good, extra):
    root, env, argv = good
    with pytest.raises(AssertionError):
        assert_ibus_isolation(env, argv + [extra], root)


@pytest.mark.parametrize(
    "missing",
    ["--cache=none", "--config=disable", "--panel=disable", "--emoji-extension=disable"],
)
def test_必要な引数が欠けると拒む(good, missing):
    root, env, argv = good
    with pytest.raises(AssertionError):
        assert_ibus_isolation(env, [a for a in argv if a != missing], root)


def test_cacheがnoneでないと拒む(good):
    root, env, argv = good
    argv = [a if a != "--cache=none" else "--cache=auto" for a in argv]
    with pytest.raises(AssertionError):
        assert_ibus_isolation(env, argv, root)


def test_ソケットが隔離先の外だと拒む(good):
    root, env, argv = good
    argv = [a if not a.startswith("--address=") else "--address=unix:tmpdir=/tmp" for a in argv]
    with pytest.raises(AssertionError):
        assert_ibus_isolation(env, argv, root)


def test_隔離の一時ディレクトリでない隔離先を拒む(good):
    _root, env, argv = good
    with pytest.raises(AssertionError):
        assert_ibus_isolation(env, argv, pathlib.Path("/tmp"))


@pytest.mark.e2e_ibus
def test_起こしたibus_daemonとエンジンの環境と引数が不変条件を満たす(isolated_ibus):
    root = isolated_ibus.root
    daemon_pid = isolated_ibus.daemon.pid
    daemon_argv = _read_proc_cmdline(daemon_pid)
    daemon_env = _read_proc_environ(daemon_pid)
    assert_ibus_isolation(daemon_env, daemon_argv, root)

    engines = isolated_ibus.engine_pids()
    assert len(engines) == 1, f"エンジンが1つでない: {engines}"
    engine_env = _read_proc_environ(engines[0])
    # エンジンは ibus-daemon の環境をそのまま継ぐ。引数はエンジンのものではないので、
    # 門番には ibus-daemon の引数を渡して環境だけを見る。
    assert_ibus_isolation(engine_env, daemon_argv, root)
    assert _read_proc_cmdline(engines[0])[1:] == ["--ibus"]
    # エンジンは ibus-daemon のプロセスグループに入っている（後始末で一緒に止まる）。
    assert os.getpgid(engines[0]) == daemon_pid


@pytest.mark.e2e_ibus
def test_同時に起こした2つの隔離は何も共有せず互いに干渉しない(isolated_ibus, isolated_ibus_factory):
    # E7: テストごとに自前の dbus-daemon と ibus-daemon。2つを同時に動かして比べる。
    first = isolated_ibus
    second = isolated_ibus_factory()

    assert first.root != second.root
    assert first.bus_address != second.bus_address
    assert first.ibus_address != second.ibus_address
    assert first.address_file != second.address_file
    assert first.address_file.is_relative_to(first.root)
    assert second.address_file.is_relative_to(second.root)
    assert first.daemon.pid != second.daemon.pid
    assert set(first.engine_pids()).isdisjoint(second.engine_pids())

    # 交互に打っても、それぞれのプリエディットは自分の打鍵だけを映す。
    a, b = first.session, second.session
    a.type_text("Kan")
    b.type_text("ka")
    a.type_text("ji")
    assert [e for e in b.events if e[0] == "preedit"][-1][1] != [e for e in a.events if e[0] == "preedit"][-1][1]
    a.tap(ord("j"), keycode_of(ord("j")), CONTROL_MASK)
    assert [e for e in a.events if e[0] == "preedit"][-1] == ("preedit", "漢字", 2, True)
    b.clear_events()
    b.tap(KEYVAL_RETURN, keycode_of(KEYVAL_RETURN))
    assert ("commit", "漢字") not in b.events


@pytest.mark.e2e_ibus
def test_後始末でプロセスグループごと止まり一時ディレクトリが消える(master_dict_db):
    from conftest import start_isolated_ibus

    with start_isolated_ibus(master_dict_db) as iso:
        pgid = iso.daemon.pid
        dbus_pgid = iso.dbus.pid
        root = iso.root
        assert iso.engine_pids()
    assert processes_in_group(pgid) == []
    assert processes_in_group(dbus_pgid) == []
    assert not root.exists()


# --- 能力（M030）: 候補表と補助の文字のビットが無いと「出ないこと」が偽の合格になる ---------


def test_能力の値はIBusの定義どおり():
    assert (CAP_PREEDIT_TEXT, CAP_AUXILIARY_TEXT, CAP_LOOKUP_TABLE, CAP_FOCUS) == (1, 2, 4, 8)


@pytest.mark.parametrize(
    "capabilities",
    [
        CAP_PREEDIT_TEXT | CAP_FOCUS,
        CAP_PREEDIT_TEXT | CAP_LOOKUP_TABLE | CAP_FOCUS,
        CAP_PREEDIT_TEXT | CAP_AUXILIARY_TEXT | CAP_FOCUS,
    ],
)
def test_候補表か補助の文字のビットが欠けた能力は拒む(capabilities):
    with pytest.raises(IBusError):
        check_capabilities(capabilities)


@pytest.mark.e2e_ibus
def test_セッションの能力はプリエディットと補助の文字と候補表とフォーカス(ibus_sekka):
    assert ibus_sekka.capabilities == CAP_PREEDIT_TEXT | CAP_AUXILIARY_TEXT | CAP_LOOKUP_TABLE | CAP_FOCUS


# --- フル辞書の探し方（M030）: 実際の辞書は作らない ------------------------------------------


def _skk(path: pathlib.Path, body: bytes) -> pathlib.Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(body)
    return path


def test_期待のSHA256はFetchSkkJisyo_cmakeから読む():
    expected = expected_skkjisyo_sha256()
    assert len(expected) == 64 and expected in SKKJISYO_PIN.read_text(encoding="utf-8")


def test_候補は環境変数とnix_storeとCMakeのbuildの順(tmp_path):
    store = tmp_path / "store"
    b = _skk(store / "bbb-skk-jisyo-l-2/share/skk/SKK-JISYO.L", b"b")
    a = _skk(store / "aaa-skk-jisyo-l-1/share/skk/SKK-JISYO.L", b"a")
    _skk(store / "ccc-skk-jisyo-m-1/share/skk/SKK-JISYO.L", b"m")
    repo = tmp_path / "repo"
    env_source = tmp_path / "env" / "SKK-JISYO.L"
    candidates = skkjisyo_candidates({"SEKKA_SKKJISYO_SOURCE": str(env_source)}, store, repo)
    assert candidates == [env_source, a, b, repo / "fcitx5-sekka" / "build" / "SKK-JISYO.L"]
    # 環境変数が無く nix store も無いときは CMake の build だけ。
    assert skkjisyo_candidates({}, tmp_path / "no-store", repo) == [repo / "fcitx5-sekka" / "build" / "SKK-JISYO.L"]


def test_SHA256の合わない候補は飛ばして次の合う候補を使う(tmp_path):
    good = b"good"
    expected = hashlib.sha256(good).hexdigest()
    wrong = _skk(tmp_path / "1" / "SKK-JISYO.L", b"wrong")
    missing = tmp_path / "2" / "SKK-JISYO.L"
    right = _skk(tmp_path / "3" / "SKK-JISYO.L", good)
    also_right = _skk(tmp_path / "4" / "SKK-JISYO.L", good)
    assert find_skkjisyo([wrong, missing, right, also_right], expected) == right


def test_合う候補が無ければskipでなく失敗にする(tmp_path, monkeypatch):
    # SEKKA_E2E_REQUIRE_FULLDICT の有無に関わらず失敗にする。
    monkeypatch.delenv("SEKKA_E2E_REQUIRE_FULLDICT", raising=False)
    expected = hashlib.sha256(b"good").hexdigest()
    wrong = _skk(tmp_path / "SKK-JISYO.L", b"wrong")
    for candidates in ([wrong, tmp_path / "missing"], []):
        try:
            find_skkjisyo(candidates, expected)
        except pytest.skip.Exception:
            pytest.fail("フル辞書が無いときに skip になった")
        except pytest.fail.Exception as exc:
            assert "SKK-JISYO.L" in str(exc)
        else:
            pytest.fail("合う候補が無いのに find_skkjisyo が戻った")


# --- M031 の新しい口（config・notifications・prepare）でも隔離は崩れない（N3） -------------------


def test_write_configは隔離したXDG_CONFIG_HOMEの下に3つの形で書く(good):
    from conftest import config_file, write_config

    root, env, _argv = good
    try:
        path = config_file(env)
        assert path == pathlib.Path(env["XDG_CONFIG_HOME"]) / "ibus-sekka" / "config.json"
        assert path.is_relative_to(root)
        write_config(env, {"SelectionKeys": "あいう", "SandS": True})
        assert path.read_bytes() == '{"SelectionKeys": "あいう", "SandS": true}'.encode("utf-8")
        write_config(env, "{\"HintKey\": \"slash\"}")
        assert path.read_bytes() == b'{"HintKey": "slash"}'
        write_config(env, b"\xef\xbb\xbf{}")
        assert path.read_bytes() == b"\xef\xbb\xbf{}"
    finally:
        import shutil

        shutil.rmtree(root / "home", ignore_errors=True)


def test_write_configは隔離先の外のXDG_CONFIG_HOMEを拒む(good):
    from conftest import write_config

    _root, env, _argv = good
    env = dict(env, XDG_CONFIG_HOME="/home/someone/.config")
    with pytest.raises(AssertionError):
        write_config(env, {})


@pytest.mark.e2e_ibus
@pytest.mark.parametrize("notifications", ["reply", "silent"])
def test_新しい口を使っても環境は許した変数だけで設定は隔離先の下だけに書かれる(ibus_env_factory, master_dict_db, notifications):
    from conftest import _ALLOWED_ENV, config_file

    real_config = pathlib.Path.home() / ".config" / "ibus-sekka" / "config.json"
    real_before = real_config.stat() if real_config.exists() else None
    seen = {}

    def prepare(env):
        seen.update(env)
        # 準備の時点で、設定ファイルはもう書かれている。
        assert config_file(env).read_bytes() == b'{"SandS": true}'

    iso = ibus_env_factory(master_dict_db, config={"SandS": True}, notifications=notifications, prepare=prepare)

    assert seen == iso.env, "prepare に渡した環境が ibus-daemon の環境と違う"
    assert set(iso.env) <= _ALLOWED_ENV, f"余分な変数: {sorted(set(iso.env) - _ALLOWED_ENV)}"
    for pid in [iso.daemon.pid] + iso.engine_pids():
        environ = _read_proc_environ(pid)
        assert_ibus_isolation(environ, _read_proc_cmdline(iso.daemon.pid), iso.root)
        assert environ["XDG_CONFIG_HOME"] == iso.env["XDG_CONFIG_HOME"]
    path = config_file(iso.env)
    assert path.is_relative_to(pathlib.Path(iso.env["XDG_CONFIG_HOME"])) and path.is_relative_to(iso.root)
    # 隔離した XDG_CONFIG_HOME の下にあるのは、書いた設定ファイルだけ。
    written = sorted(p.relative_to(iso.env["XDG_CONFIG_HOME"]) for p in pathlib.Path(iso.env["XDG_CONFIG_HOME"]).rglob("*") if p.is_file())
    assert written == [pathlib.Path("ibus-sekka") / "config.json"], written
    # 偽の通知のサーバーは自前のバスの上にいる。
    assert iso.notifications is not None and iso.notifications.bus_address == iso.bus_address
    assert iso.bus_address.startswith(f"unix:abstract={BUS_PREFIX}")
    # 実の HOME の設定ファイルには触れていない（読むだけで比べる）。
    real_after = real_config.stat() if real_config.exists() else None
    assert real_before == real_after


@pytest.mark.e2e_ibus
def test_マスター辞書をNoneにすると置かない(ibus_env_factory):
    iso = ibus_env_factory(None)
    assert not (pathlib.Path(iso.env["XDG_DATA_DIRS"]) / "ibus-sekka").exists()
    assert not list(iso.root.rglob("master-dict.db"))
    assert iso.session.global_engine_name() == "sekka"


@pytest.mark.e2e_ibus
def test_偽の通知のサーバーは止める順でdbus_daemonより先に止まる(master_dict_db):
    from conftest import start_isolated_ibus

    with start_isolated_ibus(master_dict_db, notifications="reply") as iso:
        fake = iso.notifications
        assert fake is not None and fake._thread is not None and fake._thread.is_alive()
        root = iso.root
    assert fake._thread is None and fake._conn is None
    assert not root.exists()


def test_notificationsの知らない値は拒む(master_dict_db):
    from conftest import start_isolated_ibus

    with pytest.raises(ValueError):
        with start_isolated_ibus(master_dict_db, notifications="loud"):
            pass
