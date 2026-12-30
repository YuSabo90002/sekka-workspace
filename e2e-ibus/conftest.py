"""IBus 版の E2E の隔離ハーネス。

テストごとに、短い一意の一時ディレクトリ・servicedir の無い自前の dbus-daemon・空から組んだ
環境の ibus-daemon を起こし、その上にエンジン Sekka（ibus-sekka の ibus-engine-sekka）を
登録して、jeepney の InputContext（`ibus_helpers.IBusSession`）を渡す。テスト同士は何も
共有しないので、pytest-xdist で並列に走らせられる。

安全（実デスクトップの IBus・fcitx5・dconf に触れない）:
- `dbus-run-session` は使わない。自前の dbus-daemon は servicedir を書かないので、DBus の
  サービス自動起動（ポータルなど）が起こらない。
- ibus-daemon の環境は `os.environ` からの引き算でなく空から組む。実の HOME・
  `IBUS_ADDRESS`・`DISPLAY`・`WAYLAND_DISPLAY`・セッションバスは入らない。
- 起動の前に必ず門番 `assert_ibus_isolation` を通す。`--replace` は付けない（付けると、
  環境が漏れたときに実デスクトップの fcitx5（IBus を装っている）に Exit を送る）。
- 後始末では ibus-daemon のプロセスグループごと止める（エンジンはその中にいる）。
- 設定ファイル（`config_file`）は隔離した `XDG_CONFIG_HOME` の下にだけ書く。偽の通知のサーバー
  （`fake_notifications.FakeNotificationDaemon`）はテストの自前のバスにだけ立てる。
  `DBUS_SESSION_BUS_ADDRESS` は外さない（外すとエンジンが実のセッションバスに落ちうる）。

既存の `e2e/` のモジュールは import しない（dbus-daemon の policy は写してある）。
"""

from __future__ import annotations

import contextlib
import dataclasses
import hashlib
import json
import os
import pathlib
import re
import shutil
import signal
import subprocess
import tempfile
import time
import uuid
from typing import Callable, Dict, Iterator, List, Mapping, Optional, Sequence, Union

import pytest

from fake_notifications import FakeNotificationDaemon
from ibus_helpers import IBusSession

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
ENGINE_EXEC = REPO_ROOT / "ibus-sekka" / "target" / "release" / "ibus-engine-sekka"
DICT_TOOL = REPO_ROOT / "libsekka" / "target" / "release" / "sekka-dict-tool"
COMPONENT_TEMPLATE = REPO_ROOT / "ibus-sekka" / "data" / "sekka.xml.in"
ENGINE_ICON = REPO_ROOT / "ibus-sekka" / "data" / "icons" / "ibus-sekka.svg"
# 打鍵表の変換の5行に要る見出し（かんじ・かんj・おこなu）がある小さな辞書。読むだけ。
DICT_SOURCE = REPO_ROOT / "e2e" / "fixtures" / "uppercase-rescue-dict.skk"
# フル辞書（SKK-JISYO.L）の pin（commit と SHA256）を持つ唯一の場所。読むだけ。
SKKJISYO_PIN = REPO_ROOT / "fcitx5-sekka" / "cmake" / "FetchSkkJisyo.cmake"

ENGINE_BUILD = "(cd ibus-sekka && cargo build --release --locked)"
DICT_TOOL_BUILD = "(cd libsekka && cargo build --release --bin sekka-dict-tool)"

#: 隔離の一時ディレクトリの接頭辞（`/tmp` の直下。ソケットのパスを短く保つ）。
ROOT_PREFIX = "sekka-ibus-"
#: 自前の dbus-daemon のバス名の接頭辞（隔離バスの指紋）。
BUS_PREFIX = "sekka-ibus-e2e-"

#: 隔離先の下を指さなければならない変数。
_ISOLATED_DIR_VARS = (
    "HOME",
    "XDG_CONFIG_HOME",
    "XDG_CACHE_HOME",
    "XDG_DATA_HOME",
    "XDG_RUNTIME_DIR",
    "IBUS_ADDRESS_FILE",
    "IBUS_COMPONENT_PATH",
)
#: あってはならない変数（キーが無いこと。空文字でも不可）。
_FORBIDDEN_VARS = ("IBUS_ADDRESS", "DISPLAY", "WAYLAND_DISPLAY")
#: 起動の引数に必ず要るもの。
_REQUIRED_ARGS = (
    "--panel=disable",
    "--emoji-extension=disable",
    "--config=disable",
    "--cache=none",
)
#: 起動の引数にあってはならないもの。
_FORBIDDEN_ARGS = ("--replace", "-r", "--xim", "-x", "--single", "-s")
#: 空から組む環境に入れてよい変数（これ以外は入れない）。
_ALLOWED_ENV = frozenset(
    _ISOLATED_DIR_VARS
    + ("PATH", "XDG_DATA_DIRS", "DBUS_SESSION_BUS_ADDRESS", "GSETTINGS_BACKEND", "LANG", "LC_ALL")
)

# 既存の e2e/conftest.py の _DBUS_CONF_TEMPLATE と同じ policy（写したもの）。eavesdrop の
# allow を減らすと、dbus-daemon が ibus-daemon 宛ての返答を落とす（evidence-pitfalls.md）。
_DBUS_CONF_TEMPLATE = """<!DOCTYPE busconfig PUBLIC "-//freedesktop//DTD D-BUS Bus Configuration 1.0//EN"
 "http://www.freedesktop.org/standards/dbus/1.0/busconfig.dtd">
<busconfig>
  <type>session</type>
  <keep_umask/>
  <listen>unix:abstract={bus_name}</listen>
  <policy user="{uid}">
    <allow send_destination="*" eavesdrop="true"/>
    <allow eavesdrop="true"/>
    <allow own="*"/>
  </policy>
</busconfig>
"""
# NOTE: <servicedir> は書かない（サービス自動起動を構造的に起こさない）。


def _is_under(path: str, root: pathlib.Path) -> bool:
    p = pathlib.Path(path)
    return p.is_absolute() and (p == root or p.is_relative_to(root))


def assert_ibus_isolation(env: Dict[str, str], argv: Sequence[str], root: pathlib.Path) -> None:
    """ibus-daemon の環境 `env` と引数 `argv` が隔離の不変条件を満たすか検査する門番。

    1つでも崩れたら AssertionError を送出する。`root` はそのテストの隔離の一時ディレクトリ。
    起動の前に必ず呼ぶ。起動した ibus-daemon とエンジンの `/proc/PID/environ`・
    `/proc/PID/cmdline` にも同じ検査をかける。
    """
    root = pathlib.Path(root)
    assert root.is_absolute() and root.name.startswith(ROOT_PREFIX), (
        f"隔離先が隔離の一時ディレクトリでない: {root}"
    )

    # (1) DBUS_SESSION_BUS_ADDRESS は自前の dbus-daemon を指す。
    bus = env.get("DBUS_SESSION_BUS_ADDRESS", "")
    assert bus.startswith(f"unix:abstract={BUS_PREFIX}"), (
        f"DBUS_SESSION_BUS_ADDRESS が自前のバスを指していない: {bus!r}"
    )

    # (2) HOME・XDG・IBus のアドレスファイル・component のディレクトリは隔離先の下。
    for name in _ISOLATED_DIR_VARS:
        value = env.get(name)
        assert value, f"{name} が設定されていない"
        for part in value.split(":") if name == "IBUS_COMPONENT_PATH" else [value]:
            assert _is_under(part, root), f"{name} が隔離先（{root}）の下を指していない: {value!r}"
    # XDG_DATA_DIRS は隔離先の下だけ。読むだけの Nix store（ibus-daemon のラッパーが前に
    # 足す）は許す。
    data_dirs = env.get("XDG_DATA_DIRS")
    assert data_dirs, "XDG_DATA_DIRS が設定されていない"
    parts = [d for d in data_dirs.split(":") if d]
    assert any(_is_under(d, root) for d in parts), f"XDG_DATA_DIRS に隔離先が無い: {data_dirs!r}"
    for d in parts:
        assert _is_under(d, root) or d.startswith("/nix/store/"), (
            f"XDG_DATA_DIRS が隔離先の外を指している: {d!r}"
        )

    # (3) IBUS_ADDRESS・DISPLAY・WAYLAND_DISPLAY は無い（キー自体が無いこと）。
    for name in _FORBIDDEN_VARS:
        assert name not in env, f"{name} が環境に残っている: {env[name]!r}"

    # (4) 起動の引数。
    args = list(argv[1:])
    for arg in _FORBIDDEN_ARGS:
        assert arg not in args, f"ibus-daemon の引数に {arg} がある: {args}"
    for arg in _REQUIRED_ARGS:
        assert arg in args, f"ibus-daemon の引数に {arg} が無い: {args}"
    addresses = [a for a in args if a.startswith("--address=")]
    assert len(addresses) == 1, f"ibus-daemon の引数の --address が1つでない: {args}"
    address = addresses[0].removeprefix("--address=")
    assert address.startswith("unix:tmpdir=") and _is_under(address.removeprefix("unix:tmpdir="), root), (
        f"ibus-daemon のソケットが隔離先の下でない: {address!r}"
    )


def _read_proc_environ(pid: int) -> Dict[str, str]:
    raw = pathlib.Path(f"/proc/{pid}/environ").read_bytes()
    env = {}
    for item in raw.split(b"\0"):
        if b"=" in item:
            key, value = item.split(b"=", 1)
            env[key.decode()] = value.decode(errors="replace")
    return env


def _read_proc_cmdline(pid: int) -> List[str]:
    raw = pathlib.Path(f"/proc/{pid}/cmdline").read_bytes()
    return [a.decode(errors="replace") for a in raw.split(b"\0") if a]


def _is_alive(pid: int) -> bool:
    """`pid` が動いている（ゾンビでない）か。"""
    try:
        stat = pathlib.Path(f"/proc/{pid}/stat").read_text()
    except (FileNotFoundError, ProcessLookupError):
        return False
    state = stat.rsplit(")", 1)[1].split()[0]
    return state not in ("Z", "X")


def processes_in_group(pgid: int) -> List[int]:
    """プロセスグループ `pgid` に入っている、動いているプロセスの pid の一覧。"""
    pids = []
    for entry in pathlib.Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        pid = int(entry.name)
        try:
            if os.getpgid(pid) == pgid and _is_alive(pid):
                pids.append(pid)
        except (ProcessLookupError, PermissionError):
            continue
    return pids


def _log_tail(path: pathlib.Path, lines: int = 40) -> str:
    try:
        text = path.read_text(errors="replace")
    except FileNotFoundError:
        return "(ログが無い)"
    return "\n".join(text.splitlines()[-lines:])


def build_daemon_env(root: pathlib.Path, bus_address: str) -> Dict[str, str]:
    """ibus-daemon の環境を空から組む（`os.environ` からは PATH だけを取る）。"""
    return {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "HOME": str(root / "home"),
        "XDG_CONFIG_HOME": str(root / "home" / ".config"),
        "XDG_CACHE_HOME": str(root / "home" / ".cache"),
        "XDG_DATA_HOME": str(root / "home" / ".local" / "share"),
        "XDG_DATA_DIRS": str(root / "share"),
        "XDG_RUNTIME_DIR": str(root / "run"),
        "DBUS_SESSION_BUS_ADDRESS": bus_address,
        # コンテナに machine-id が無いことがあるので、アドレスファイルの名前は計算しない。
        "IBUS_ADDRESS_FILE": str(root / "ibus-address"),
        "IBUS_COMPONENT_PATH": str(root / "component"),
        "GSETTINGS_BACKEND": "memory",
        "LANG": "C.UTF-8",
    }


def build_daemon_argv(ibus_daemon: str, root: pathlib.Path) -> List[str]:
    return [
        ibus_daemon,
        "--panel=disable",
        "--emoji-extension=disable",
        "--config=disable",
        "--cache=none",
        f"--address=unix:tmpdir={root / 's'}",
        "--verbose",
    ]


#: IBus 版の設定ファイルの、`XDG_CONFIG_HOME` からの相対の場所。
CONFIG_RELATIVE = pathlib.Path("ibus-sekka") / "config.json"

#: `start_isolated_ibus` の `config`・`write_config` が受け付ける形。
ConfigValue = Union[dict, str, bytes]

#: `start_isolated_ibus` の `notifications` の値と、偽の通知のサーバーが返答するか。
_NOTIFICATION_MODES = {"reply": True, "silent": False}


def config_file(env: Dict[str, str]) -> pathlib.Path:
    """隔離した環境 `env` での IBus 版の設定ファイル（`$XDG_CONFIG_HOME/ibus-sekka/config.json`）。"""
    return pathlib.Path(env["XDG_CONFIG_HOME"]) / CONFIG_RELATIVE


def _config_bytes(config: ConfigValue) -> bytes:
    if isinstance(config, dict):
        return json.dumps(config, ensure_ascii=False).encode("utf-8")
    if isinstance(config, str):
        return config.encode("utf-8")
    if isinstance(config, bytes):
        return config
    raise TypeError(f"設定は dict・str・bytes のどれか: {type(config).__name__}")


def write_config(env: Dict[str, str], config: ConfigValue) -> None:
    """設定ファイルを書く（親のディレクトリを作る）。

    dict は `json.dumps(config, ensure_ascii=False)` を UTF-8 で、str は UTF-8 でそのまま、
    bytes はそのまま書く。書く先は隔離した `XDG_CONFIG_HOME` の下でなければならない。
    """
    path = config_file(env)
    root = pathlib.Path(env["XDG_CONFIG_HOME"])
    assert root.is_absolute() and pathlib.Path(env["HOME"]) in root.parents, (
        f"XDG_CONFIG_HOME が隔離した HOME の下でない: {root}"
    )
    assert pathlib.Path(env["HOME"]).name == "home" and pathlib.Path(env["HOME"]).parent.name.startswith(ROOT_PREFIX), (
        f"HOME が隔離の一時ディレクトリの下でない: {env['HOME']}"
    )
    data = _config_bytes(config)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


@dataclasses.dataclass
class IsolatedIBus:
    """1つのテストの隔離した IBus の一式。"""

    root: pathlib.Path
    bus_address: str
    env: Dict[str, str]
    argv: List[str]
    daemon: subprocess.Popen
    dbus: subprocess.Popen
    ibus_address: str
    session: IBusSession
    #: `notifications` を渡したときの偽の通知のサーバー（渡さなければ None）。
    notifications: Optional[FakeNotificationDaemon] = None

    @property
    def address_file(self) -> pathlib.Path:
        return pathlib.Path(self.env["IBUS_ADDRESS_FILE"])

    def engine_pids(self) -> List[int]:
        """ibus-daemon のプロセスグループの中の ibus-engine-sekka の pid の一覧。"""
        pids = []
        for pid in processes_in_group(self.daemon.pid):
            try:
                cmdline = _read_proc_cmdline(pid)
            except FileNotFoundError:
                continue
            if cmdline and os.path.basename(cmdline[0]) == "ibus-engine-sekka":
                pids.append(pid)
        return pids

    def restart_engine(self, timeout: float = 10.0, repeat_sigterm: bool = False) -> None:
        """エンジンのプロセスを SIGTERM で止めて終わるのを待ち、新しいエンジンで Sekka を選び直す。

        同じ `env`・同じ XDG のディレクトリのまま。戻った時点で `session.events`・
        `ui_events`・`preedit_attrs` は空。`ibus-daemon --replace` は使わない。
        `repeat_sigterm` のときは、終わるまで SIGTERM を間を置かずに送り続ける。
        """
        old = self.engine_pids()
        assert old, "止めるエンジンのプロセスが無い"
        for pid in old:
            with contextlib.suppress(ProcessLookupError):
                os.kill(pid, signal.SIGTERM)
        deadline = time.monotonic() + timeout
        while any(_is_alive(pid) for pid in old):
            if time.monotonic() >= deadline:
                pytest.fail(f"エンジンが SIGTERM の後 {timeout} 秒で終わらなかった: {old}", pytrace=False)
            if repeat_sigterm:
                for pid in old:
                    with contextlib.suppress(ProcessLookupError):
                        os.kill(pid, signal.SIGTERM)
            else:
                time.sleep(0.02)
        # ibus-daemon がエンジンの終わりに気づいて InputContext からエンジンを外すまで待つ
        # （外れる前に同じ名前を選ぶと、ibus-daemon は今のエンジンを有効にするだけで起こし直さない）。
        self.session.wait_for(0.3)
        self.session.reselect_engine()
        new = self.engine_pids()
        assert new and set(new).isdisjoint(old), f"新しいエンジンのプロセスが起きていない: 前 {old}、後 {new}"


def _require_executable(path: pathlib.Path, build: str) -> None:
    if not path.is_file() or not os.access(path, os.X_OK):
        pytest.fail(f"{path} が無い。リポジトリの根で先に `{build}` を走らせる。", pytrace=False)


def _stop_group(proc: subprocess.Popen, timeout: float = 5.0) -> None:
    """`proc` のプロセスグループごと止め、`proc` を回収する。"""
    pgid = proc.pid
    with contextlib.suppress(ProcessLookupError):
        os.killpg(pgid, signal.SIGTERM)
    try:
        proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        with contextlib.suppress(ProcessLookupError):
            os.killpg(pgid, signal.SIGKILL)
        proc.wait()
    # グループに残ったもの（エンジン）が自分で終わるのを待ち、残れば SIGKILL する。
    deadline = time.monotonic() + timeout
    while processes_in_group(pgid) and time.monotonic() < deadline:
        time.sleep(0.05)
    if processes_in_group(pgid):
        with contextlib.suppress(ProcessLookupError):
            os.killpg(pgid, signal.SIGKILL)


def _wait_for_address(path: pathlib.Path, daemon: subprocess.Popen, timeout: float = 15.0) -> str:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if daemon.poll() is not None:
            return ""
        with contextlib.suppress(FileNotFoundError):
            for line in path.read_text(errors="replace").splitlines():
                if line.startswith("IBUS_ADDRESS=") and line.split("=", 1)[1].strip():
                    return line.split("=", 1)[1].strip()
        time.sleep(0.02)
    return ""


@contextlib.contextmanager
def start_isolated_ibus(
    master_dict: Optional[pathlib.Path],
    *,
    config: Optional[ConfigValue] = None,
    notifications: Optional[str] = None,
    prepare: Optional[Callable[[Dict[str, str]], None]] = None,
) -> Iterator[IsolatedIBus]:
    """隔離した dbus-daemon と ibus-daemon を起こし、エンジン Sekka を選んだ IBusSession を渡す。

    - `master_dict`: 置くマスター辞書。None なら置かない（エンジンの探し方では見つからない）。
    - `config`: None なら設定ファイルを書かない。dict・str・bytes は `write_config` と同じ書き方で、
      ibus-daemon を起こす前に `config_file(env)` に書く。
    - `notifications`: None なら誰も `org.freedesktop.Notifications` を持たない。`"reply"` は応える、
      `"silent"` は名前を取って返答しない偽の通知のサーバーを、自前のバスに ibus-daemon より前に立てる。
    - `prepare(env)`: 設定ファイルと偽の通知のサーバーの後、門番と ibus-daemon の前に呼ぶ。

    起こす順は dbus-daemon → 隔離のディレクトリ → マスター辞書 → 設定ファイル → 偽の通知のサーバー
    → `prepare` → 門番 → ibus-daemon。止める順は session → ibus-daemon → 偽の通知のサーバー →
    dbus-daemon。
    """
    if notifications is not None and notifications not in _NOTIFICATION_MODES:
        raise ValueError(f"notifications は None・'reply'・'silent' のどれか: {notifications!r}")
    _require_executable(ENGINE_EXEC, ENGINE_BUILD)
    ibus_daemon = shutil.which("ibus-daemon")
    dbus_daemon = shutil.which("dbus-daemon")
    if ibus_daemon is None or dbus_daemon is None:
        pytest.fail("ibus-daemon と dbus-daemon が PATH に要る（dev shell の中で走らせる）", pytrace=False)

    root = pathlib.Path(tempfile.mkdtemp(dir="/tmp", prefix=ROOT_PREFIX))
    dbus_proc: Optional[subprocess.Popen] = None
    daemon_proc: Optional[subprocess.Popen] = None
    session: Optional[IBusSession] = None
    fake: Optional[FakeNotificationDaemon] = None
    daemon_log = root / "ibus-daemon.log"
    try:
        # --- 自前の dbus-daemon ---
        bus_name = f"{BUS_PREFIX}{os.getpid()}-{uuid.uuid4().hex}"
        conf = root / "dbus.conf"
        conf.write_text(_DBUS_CONF_TEMPLATE.format(bus_name=bus_name, uid=os.getuid()), encoding="utf-8")
        dbus_address_path = root / "dbus-address"
        with open(dbus_address_path, "wb") as out, open(root / "dbus.log", "wb") as err:
            dbus_proc = subprocess.Popen(
                [dbus_daemon, f"--config-file={conf}", "--print-address", "--nofork"],
                stdout=out,
                stderr=err,
                env={"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": str(root / "home"), "LANG": "C.UTF-8"},
                start_new_session=True,
            )
        bus_address = ""
        deadline = time.monotonic() + 5.0
        while time.monotonic() < deadline and not bus_address:
            content = dbus_address_path.read_bytes()
            if b"\n" in content:
                bus_address = content.split(b"\n", 1)[0].decode().strip()
            else:
                time.sleep(0.01)
        if not bus_address:
            pytest.fail(f"自前の dbus-daemon がアドレスを出さなかった:\n{_log_tail(root / 'dbus.log')}", pytrace=False)

        # --- component と辞書と HOME ---
        env = build_daemon_env(root, bus_address)
        for name in ("HOME", "XDG_CONFIG_HOME", "XDG_CACHE_HOME", "XDG_DATA_HOME", "XDG_RUNTIME_DIR", "IBUS_COMPONENT_PATH"):
            pathlib.Path(env[name]).mkdir(parents=True, exist_ok=True)
        os.chmod(env["XDG_RUNTIME_DIR"], 0o700)
        (root / "s").mkdir()
        component = (
            COMPONENT_TEMPLATE.read_text(encoding="utf-8")
            .replace("@ENGINE_EXEC@", str(ENGINE_EXEC))
            .replace("@ENGINE_ICON@", str(ENGINE_ICON))
        )
        (pathlib.Path(env["IBUS_COMPONENT_PATH"]) / "sekka.xml").write_text(component, encoding="utf-8")
        # 本番と同じ探し方（XDG_DATA_DIRS の下の ibus-sekka/master-dict.db）で見つけさせる。
        # None なら置かない。
        if master_dict is not None:
            dict_dir = pathlib.Path(env["XDG_DATA_DIRS"]) / "ibus-sekka"
            dict_dir.mkdir(parents=True)
            shutil.copy(master_dict, dict_dir / "master-dict.db")

        # --- 設定ファイル・偽の通知のサーバー・準備 ---
        if config is not None:
            write_config(env, config)
        if notifications is not None:
            fake = FakeNotificationDaemon(bus_address, reply=_NOTIFICATION_MODES[notifications])
            fake.start()
        if prepare is not None:
            prepare(env)

        # --- 門番を通してから ibus-daemon ---
        argv = build_daemon_argv(ibus_daemon, root)
        assert set(env) <= _ALLOWED_ENV, f"空から組んだ環境に余分な変数がある: {sorted(set(env) - _ALLOWED_ENV)}"
        assert_ibus_isolation(env, argv, root)
        with open(daemon_log, "wb") as log:
            daemon_proc = subprocess.Popen(
                argv,
                stdin=subprocess.DEVNULL,
                stdout=log,
                stderr=subprocess.STDOUT,
                env=env,
                cwd=root,
                start_new_session=True,
            )
        ibus_address = _wait_for_address(pathlib.Path(env["IBUS_ADDRESS_FILE"]), daemon_proc)
        if not ibus_address:
            pytest.fail(f"ibus-daemon がアドレスを書かなかった:\n{_log_tail(daemon_log)}", pytrace=False)

        # --- クライアント ---
        try:
            session = _connect(ibus_address, daemon_log)
            session.start()
        except Exception as exc:  # noqa: BLE001 - ログの末尾を付けて失敗にする
            pytest.fail(f"IBus の準備に失敗した: {exc}\n--- ibus-daemon のログの末尾 ---\n{_log_tail(daemon_log)}", pytrace=False)

        yield IsolatedIBus(
            root=root,
            bus_address=bus_address,
            env=env,
            argv=argv,
            daemon=daemon_proc,
            dbus=dbus_proc,
            ibus_address=ibus_address,
            session=session,
            notifications=fake,
        )
    finally:
        if session is not None:
            with contextlib.suppress(Exception):
                session.close()
        if daemon_proc is not None:
            _stop_group(daemon_proc)
        if fake is not None:
            with contextlib.suppress(Exception):
                fake.stop()
        if dbus_proc is not None:
            _stop_group(dbus_proc)
        shutil.rmtree(root, ignore_errors=True)


def _connect(ibus_address: str, daemon_log: pathlib.Path, timeout: float = 10.0) -> IBusSession:
    """アドレスが書かれた直後はまだ受け付けないことがあるので、つながるまで試す。"""
    deadline = time.monotonic() + timeout
    while True:
        try:
            return IBusSession(ibus_address, daemon_log=daemon_log)
        except (ConnectionError, OSError):
            if time.monotonic() >= deadline:
                raise
            time.sleep(0.05)


# --- フル辞書（SKK-JISYO.L）の探し方 -------------------------------------------
# 探す順は e2e/conftest.py の _skkjisyo_candidates と同じ（e2e/ は import しないので写す）。


def expected_skkjisyo_sha256(pin: pathlib.Path = SKKJISYO_PIN) -> str:
    """`FetchSkkJisyo.cmake` の `SEKKA_SKKJISYO_SHA256` を読む（期待値をテストに写さない）。"""
    match = re.search(r'set\(SEKKA_SKKJISYO_SHA256\s+"([0-9a-fA-F]{64})"', pin.read_text(encoding="utf-8"))
    if not match:
        pytest.fail(f"{pin} から SEKKA_SKKJISYO_SHA256 を読めない", pytrace=False)
    return match.group(1).lower()


def skkjisyo_candidates(
    env: Optional[Mapping[str, str]] = None,
    nix_store: pathlib.Path = pathlib.Path("/nix/store"),
    repo_root: pathlib.Path = REPO_ROOT,
) -> List[pathlib.Path]:
    """SKK-JISYO.L の候補を探す順に返す。

    (1) 環境変数 `SEKKA_SKKJISYO_SOURCE`、(2) nix store の `*-skk-jisyo-l-*/share/skk/SKK-JISYO.L`
    （全件、名前の順）、(3) fcitx5-sekka の CMake の build ディレクトリの SKK-JISYO.L。
    """
    env = os.environ if env is None else env
    candidates: List[pathlib.Path] = []
    source = env.get("SEKKA_SKKJISYO_SOURCE")
    if source:
        candidates.append(pathlib.Path(source))
    if nix_store.is_dir():
        candidates.extend(sorted(nix_store.glob("*-skk-jisyo-l-*/share/skk/SKK-JISYO.L")))
    candidates.append(repo_root / "fcitx5-sekka" / "build" / "SKK-JISYO.L")
    return candidates


def find_skkjisyo(candidates: Sequence[pathlib.Path], expected_sha256: str) -> pathlib.Path:
    """候補を順に見て、ファイルがあり SHA256 が合う最初のものを返す。

    合わない候補は使わずに次へ進む。全滅なら skip でなく `pytest.fail` にする。
    """
    for candidate in candidates:
        if not candidate.is_file():
            continue
        if hashlib.sha256(candidate.read_bytes()).hexdigest() == expected_sha256:
            return candidate
    listed = "\n".join(f"  - {c}" for c in candidates)
    pytest.fail(
        "SHA256 の合う SKK-JISYO.L がどの候補にも無い（期待 "
        f"{expected_sha256}）。探した候補:\n{listed}\n"
        "環境変数 SEKKA_SKKJISYO_SOURCE でパスを渡せる。",
        pytrace=False,
    )


def _convert_dict(source: pathlib.Path, out: pathlib.Path) -> pathlib.Path:
    """`sekka-dict-tool convert` でマスター辞書を作り、書き込みビットが無いこと（CR-01）を確かめる。"""
    _require_executable(DICT_TOOL, DICT_TOOL_BUILD)
    subprocess.run([str(DICT_TOOL), "convert", str(source), "--output", str(out)], check=True)
    mode = out.stat().st_mode
    assert mode & 0o222 == 0, f"生成した辞書に書き込みビットがある（CR-01）: {oct(mode)}"
    return out


# --- fixture -----------------------------------------------------------------


@pytest.fixture(scope="session")
def master_dict_db(tmp_path_factory) -> pathlib.Path:
    """`e2e/fixtures/uppercase-rescue-dict.skk` を変換したマスター辞書（xdist の worker ごとに1回）。"""
    return _convert_dict(DICT_SOURCE, tmp_path_factory.mktemp("dict") / "master-dict.db")


@pytest.fixture(scope="session")
def fulldict_db(tmp_path_factory) -> pathlib.Path:
    """SKK-JISYO.L（SHA256 が pin と合うもの）を変換したマスター辞書（xdist の worker ごとに1回）。

    見つからない・SHA256 が合わないときは skip でなく失敗にする。
    """
    source = find_skkjisyo(skkjisyo_candidates(), expected_skkjisyo_sha256())
    return _convert_dict(source, tmp_path_factory.mktemp("fulldict") / "master-dict.db")


@pytest.fixture(scope="session")
def dict_from_skk(tmp_path_factory) -> Callable[[str, str], pathlib.Path]:
    """`(name, skk_text)` の SKK 形式の本文（UTF-8）を変換したマスター辞書のパスを返す関数。

    同じ名前は worker の中で1回だけ変換する。
    """
    made: Dict[str, pathlib.Path] = {}

    def make(name: str, skk_text: str) -> pathlib.Path:
        if name not in made:
            directory = tmp_path_factory.mktemp(f"dict-{name}")
            source = directory / f"{name}.skk"
            source.write_text(skk_text, encoding="utf-8")
            made[name] = _convert_dict(source, directory / "master-dict.db")
        return made[name]

    return make


@pytest.fixture()
def ibus_sekka_factory(request) -> Iterator[Callable[[pathlib.Path], IBusSession]]:
    """渡したマスター辞書で隔離した IBus の一式を起こし、エンジン Sekka を選んだ IBusSession を返す関数。

    返る IBusSession の `events`・`ui_events` は空。テストの終わりに止める。
    """
    with contextlib.ExitStack() as stack:

        def start(master_dict: pathlib.Path) -> IBusSession:
            iso = stack.enter_context(start_isolated_ibus(master_dict))
            request.node._sekka_ibus_logs = getattr(request.node, "_sekka_ibus_logs", []) + [iso.session.daemon_log]
            iso.session.clear_events()
            return iso.session

        yield start


@pytest.fixture()
def ibus_env_factory(request) -> Iterator[Callable[..., IsolatedIBus]]:
    """`start_isolated_ibus` と同じ引数で隔離した IBus の一式を起こし、`IsolatedIBus` を返す関数。

    返る `session` の `events`・`ui_events` は空。テストの終わりに止める。1つのテストで何度も呼べる。
    """
    with contextlib.ExitStack() as stack:

        def start(master_dict: Optional[pathlib.Path], **kwargs) -> IsolatedIBus:
            iso = stack.enter_context(start_isolated_ibus(master_dict, **kwargs))
            request.node._sekka_ibus_logs = getattr(request.node, "_sekka_ibus_logs", []) + [iso.session.daemon_log]
            iso.session.clear_events()
            return iso

        yield start


@pytest.fixture()
def isolated_ibus(request, master_dict_db) -> Iterator[IsolatedIBus]:
    """そのテスト専用の隔離した IBus の一式。"""
    with start_isolated_ibus(master_dict_db) as iso:
        request.node._sekka_ibus_logs = [iso.session.daemon_log]
        yield iso


@pytest.fixture()
def ibus_sekka(isolated_ibus) -> IBusSession:
    """エンジン Sekka を選び、`events` が空の IBusSession。"""
    return isolated_ibus.session


@pytest.fixture()
def isolated_ibus_factory(request, master_dict_db):
    """同じテストの中でもう1つ隔離した IBus を起こす（並列の独立の確かめ用）。"""
    with contextlib.ExitStack() as stack:

        def start() -> IsolatedIBus:
            iso = stack.enter_context(start_isolated_ibus(master_dict_db))
            request.node._sekka_ibus_logs = getattr(request.node, "_sekka_ibus_logs", []) + [iso.session.daemon_log]
            return iso

        yield start


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """テストが失敗したら、ibus-daemon（とエンジン）のログの末尾を報告に足す。"""
    outcome = yield
    report = outcome.get_result()
    if report.when == "call" and report.failed:
        for path in getattr(item, "_sekka_ibus_logs", []):
            report.sections.append((f"ibus-daemon のログの末尾 {path.name}", _log_tail(path)))
