"""隔離 dbus-daemon の起動から fcitx5 の起動・teardown までを面倒みる
pytest fixture 群（D-45: shell スクリプトを呼ばず Python で直書きする）。

T-02-01（critical）: 隔離のつもりで起動した fcitx5 が実デスクトップの
セッションバス・$HOME に接続してしまうと、ユーザーの常用 IME 設定を
書き換える実害が過去にある（.planning/PROJECT.md §Context /
.planning/STATE.md §Blockers）。このモジュールの
`assert_isolation_invariants()` は、fcitx5 を実際に起動する**前**に
D-46 の3条件を検査する門番であり、`isolated_fcitx5` フィクスチャは
これを必ず通過させてから fcitx5 を起動する。
D-46 が名指しで使用禁止とする起動ラッパー（下記 isolated_bus フィクスチャの
コメント参照）は使わない。DBus のサービス自動起動により実デスクトップの
fcitx5 が起動した実績があるため。
"""

from __future__ import annotations

import contextlib
import dataclasses
import hashlib
import json
import os
import pwd
import re
import shutil
import subprocess
import time
import uuid
from pathlib import Path
from typing import Dict, List, Optional, Union

import pytest
from jeepney import MatchRule
from jeepney.bus_messages import message_bus
from jeepney.io.blocking import Proxy, open_dbus_connection
from jeepney.wrappers import new_method_call

from dbus_helpers import CAPS_FOR_E2E, create_input_context, ic_addr, match_rule_for

REPO_ROOT = Path(__file__).resolve().parents[1]
SEKKA_PREFIX = REPO_ROOT / ".sekka-prefix"

#: D-46 が隔離を要求する環境変数（HOME を除く。HOME 自身がこれらの基準点）。
_ISOLATED_XDG_VARS = (
    "XDG_CONFIG_HOME",
    "XDG_DATA_HOME",
    "XDG_CACHE_HOME",
    "XDG_STATE_HOME",
    "XDG_RUNTIME_DIR",
)


class _OmitLine:
    """`sekka.conf` にそのキーの行を書かない（新規インストール相当の『未指定』）
    ことを表すセンチネル（Phase 7: D-130）。

    `None` は `fcitx5_launcher` の `user_dict_path` で既に『隔離 HOME 配下の
    従来パスを明示的に書く』という意味を持っているので、行の省略には別の値が
    要る（既存呼び出しの意味を変えない）。07-RESEARCH.md の Pattern 1 は
    `None` で省略する案だったが、`user_dict_path=None` の既定フォールバックと
    衝突するため、このセンチネルに置き換えた。
    """

    def __repr__(self) -> str:  # pragma: no cover - repr only
        return "OMIT_LINE"


#: `sekka.conf` にそのキーの行を書かないことを表す（Phase 7: D-130）。
OMIT_LINE = _OmitLine()

# Phase 7: `env_overrides` で上書きしてよい変数はこの2つだけ（D-129 の
# `XDG_DATA_DIRS` の絞り込み、D-136 の `XDG_DATA_HOME` の付け替え）。それ以外
# （バスアドレス、`HOME`、他の `XDG_*`、表示系、`FCITX_ADDON_DIRS`、
# `LD_LIBRARY_PATH`）は `isolated_env` が作った値のまま使う。`XDG_DATA_HOME`
# の上書きも、上書き後の環境で `assert_isolation_invariants` を通すので隔離
# HOME の外は指せない。
_OVERRIDABLE_ENV_VARS = ("XDG_DATA_DIRS", "XDG_DATA_HOME")

#: 実デスクトップに接続してしまうと事故る変数（D-43/D-46）。値が空文字であっても
#: 「unset」の代替にはならない（host_safety_constraints）。キー自体が存在しないこと。
_DISPLAY_VARS = ("WAYLAND_DISPLAY", "DISPLAY")

_DBUS_CONF_TEMPLATE = """<!DOCTYPE busconfig PUBLIC "-//freedesktop//DTD D-BUS Bus Configuration 1.0//EN"
 "http://www.freedesktop.org/standards/dbus/1.0/busconfig.dtd">
<busconfig>
  <type>session</type>
  <keep_umask/>
  <listen>unix:abstract={bus_name}</listen>
  <!-- WR-04: unix:abstract= の抽象ソケットはファイルシステムの
       パーミッションビットによる保護を受けないため、一意なバス名の
       推測困難性だけに頼らず、eavesdrop/own="*" をこのプロセスを
       起動した uid に限定する。<policy context="default"> を持たない
       ため、他 uid からの接続はどの権限も持たない（暗黙deny）。 -->
  <policy user="{uid}">
    <allow send_destination="*" eavesdrop="true"/>
    <allow eavesdrop="true"/>
    <allow own="*"/>
  </policy>
</busconfig>
"""
# NOTE: <servicedir> は一切書かない。servicedir が無ければ DBus の
# サービス自動起動（activation）は発生せず、dbus-run-session 禁止の理由
# （実デスクトップの HOME/WAYLAND_DISPLAY を引き継いだ別 fcitx5 の起動）を
# 構造的に回避できる。


def assert_isolation_invariants(env: Dict[str, str]) -> None:
    """D-46 の3条件を検査する。1つでも崩れたら AssertionError を送出する。

    `isolated_fcitx5` フィクスチャが fcitx5 を実際に起動する**前**に必ず
    呼ぶ（T-02-01 の緩和策）。02-05 以降のテストからも import できるよう、
    このモジュールのトップレベル関数として公開する。

    HOME を隔離の基準点とし、他の5つの XDG_* 変数が HOME 配下を指しているかで
    (2) を判定する。HOME 自身が壊されていれば、他の変数が HOME 配下から
    外れて見えるため、その場合もこのチェックで検出できる。
    """
    # D-46(1): DBUS_SESSION_BUS_ADDRESS が自分の起こした隔離バスを指している。
    # isolated_bus フィクスチャは常に "sekka-e2e-" プレフィックスでバス名を
    # 一意化する（Pattern 1）ため、これを隔離バスの指紋として使う。
    bus_address = env.get("DBUS_SESSION_BUS_ADDRESS", "")
    assert "sekka-e2e-" in bus_address, (
        "D-46(1)違反: DBUS_SESSION_BUS_ADDRESS が隔離バスを指していない: "
        f"{bus_address!r}"
    )

    # D-46(2): HOME / XDG_* の6変数がすべて隔離先を指している。
    home = env.get("HOME")
    assert home, "D-46(2)違反: HOME が設定されていない"
    home_path = Path(home)
    for name in _ISOLATED_XDG_VARS:
        value = env.get(name)
        assert value, f"D-46(2)違反: {name} が設定されていない"
        value_path = Path(value)
        assert value_path == home_path or value_path.is_relative_to(home_path), (
            f"D-46(2)違反: {name} が隔離先（HOME={home}）配下を指していない: {value!r}"
        )

    # D-46(3): WAYLAND_DISPLAY と DISPLAY が unset（キー自体が存在しない）。
    for name in _DISPLAY_VARS:
        assert name not in env, f"D-46(3)違反: {name} が unset になっていない: {env[name]!r}"


def _load_build_command() -> str:
    """.planning/config.json の workflow.build_command を読む（sekka_addon_fresh
    がメッセージとして提示するため）。"""
    config_path = REPO_ROOT / ".planning" / "config.json"
    try:
        config = json.loads(config_path.read_text(encoding="utf-8"))
        return str(config["workflow"]["build_command"])
    except Exception:  # noqa: BLE001 - メッセージ表示専用のフォールバック
        return "(.planning/config.json の workflow.build_command を直接確認してください)"


def _terminate_process(proc: subprocess.Popen, *, name: str, log_path: Path, timeout: float = 5.0) -> None:
    """Pitfall 5: terminate() → wait(timeout) → kill() → wait() の順で、
    プロセスの完全終了を待ってから戻る。SIGTERM 直後に一時ディレクトリを
    手放すと、書き戻し中のファイルディスクリプタと競合しうるため。

    標準出力はファイルへ直接リダイレクトしているため閉じる対象が無い
    （呼び出し元は `isolated_bus` の `stdout=address_fh` と
    `fcitx5_launcher` の `stdout=log_fh` のみで、いずれも `subprocess.PIPE`
    を使わない。03-REVIEW.md IN-01）。
    """
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
            try:
                print(f"[{name}] forced kill after terminate timeout. log: {log_path}")
            except Exception:  # noqa: BLE001
                pass


def _read_line_from_file_with_timeout(path: Path, timeout: float) -> str:
    """`path` に書き込まれる最初の1行（改行まで）が現れるまでポーリングする。

    WR-03: 以前は `dbus-daemon --print-address` の出力を `subprocess.PIPE`
    越しに読んでいたが、アドレス行を読み終えた後は誰も stdout を消費し続けず、
    OS のパイプバッファを超える書き込みが発生した場合に書き込み側がブロック
    する unread PIPE デッドロックの構造的リスクがあった（バックグラウンド
    スレッドで読み捨てる案は、スレッドが握る生の fd 番号がプロセス終了後に
    別のプロセスへ再利用され、無関係な後続テストの dbus-daemon の出力を横取り
    する競合を実際に引き起こしたため採用しない）。
    通常ファイルへの書き込みには OS パイプバッファのような上限が無く、
    書き込み側がブロックすることは無いため、この方式ならデッドロックが
    構造的に起こり得ない。レギュラーファイルの読み出しはノンブロッキングに
    振る舞う（データが無ければ0バイト読めるだけ）ため、固定 sleep ではなく
    タイムアウト付きポーリングで待つ。
    """
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if path.exists():
            content = path.read_bytes()
            if b"\n" in content:
                return content.split(b"\n", 1)[0].decode("utf-8", errors="replace").strip()
        time.sleep(0.01)
    # タイムアウト: それまでに書かれた分だけでも返す（呼び出し側が空文字列を
    # 失敗として扱う）。
    if path.exists():
        return path.read_bytes().decode("utf-8", errors="replace").strip()
    return ""


def _write_profile(config_dir: Path) -> None:
    """Pattern 2: sekka単体グループのプロファイルを書く。`keyboard-us` を
    アイテムに含めない（Pitfall 2: プロファイルが無いと sekka アドオンが
    ロードすらされず ProcessKeyEvent が常に false を返す）。

    あわせて fcitx5 の大域設定 `fcitx5/config` に、入力メソッド名の表示を
    切る設定（`[Behavior]` の `ShowInputMethodInformation=False`）だけを書く
    （M003 T001。理由は下のコメント）。
    """
    fcitx5_dir = config_dir / "fcitx5"
    fcitx5_dir.mkdir(parents=True, exist_ok=True)
    (fcitx5_dir / "profile").write_text(
        "[Groups/0]\n"
        "Name=Default\n"
        "Default Layout=us\n"
        "DefaultIM=sekka\n"
        "\n"
        "[Groups/0/Items/0]\n"
        "Name=sekka\n"
        "Layout=\n"
        "\n"
        "[GroupOrder]\n"
        "0=Default\n",
        encoding="utf-8",
    )
    # M003 T001: fcitx5 本体の入力メソッド名の表示（auxUp に Label の '✦' を1秒）を
    # 切る。fcitx5 5.1.16 は起動時のグループの読み込みから30ms 後のタイマーで、
    # フォーカスのある IC にこの表示を出す（instance.cpp の InputMethodGroupChanged
    # の watcher と showInputMethodInformation。既定は globalconfig.cpp の
    # ShowInputMethodInformation=True）。CPU が混むとテストの FocusIn より後に届き、
    # 打鍵の後の最後の UpdateClientSideUI の auxUp が '✦' になって、auxUp が空で
    # あることを確かめる assert（test_realtime_guide.py）が落ちる。Sekka ありの起動と
    # sekka を外した基準の起動の両方がこの関数を通るので、条件は両者でそろう。
    # 書き先は隔離 HOME の下の XDG_CONFIG_HOME だけ。[Behavior] のほかのキーは書かない。
    (fcitx5_dir / "config").write_text(
        "[Behavior]\n"
        "ShowInputMethodInformation=False\n",
        encoding="utf-8",
    )


def _write_sekka_conf(
    config_dir: Path,
    *,
    dict_db: Union[Path, str, _OmitLine],
    user_dict_db: Union[Path, str, _OmitLine],
) -> None:
    """sekka.conf を書く（D-52: DictionaryPath はミニ辞書、UserDictionaryPath は
    隔離HOME配下の空パス。D-53: テストごとに新しいユーザー辞書）。

    **05-01での訂正:** `TriggerKey`（`fcitx::Option<fcitx::KeyList>`）は
    `TriggerKey=Control+j`という素の`key=value`行では**読めない**（fcitx5の
    iniパーサはリスト型オプションを`[TriggerKey]`セクション＋`0=`から始まる
    連番キーとして書く必要がある。実機の`SetConfig`→`safeSaveAsIni`が書いた
    ファイルを実測して確認した）。この関数は`SekkaEngine`に`getConfig()`/
    `setConfig()`が無かった間（`TriggerKey`の値を誰も読んでいなかった間）は
    誤った形式のままでも実害が無かったが、05-01が`SekkaState::keyEvent`に
    `key.checkKeyList(engine_->config().triggerKey.value())`を配線したことで、
    誤った形式は`readAsIni`後に空のKeyListとなり、Ctrl-Jがトリガーとして
    一切機能しなくなる（`checkKeyList`が空コンテナに対して常に偽を返すため）
    という形で顕在化した。この訂正は本プランのスコープに含まれる
    （`SekkaState::keyEvent`の新設分岐を実際に検証するための前提条件）。

    **05-01 Task 2での訂正:** あいまい検索閾値の設定項目はD-112により設定面
    から削除された（`SekkaConfig`に`Option<int>`が無くなった）ため書き出さ
    ない。あいまい検索の実際の閾値は`FuzzySearchConfig::default()`の0.94固定
    （`libsekka/src/fuzzy.rs`）。

    **Phase 7 での追加:** `dict_db` / `user_dict_db` は `OMIT_LINE` を渡せる
    （D-130）。`OMIT_LINE` のときはそのキーの行を一切書かない（新規インストール
    相当の『未指定』を表す。製品側の探索経路 `resolveMasterDictionaryCandidates`
    に空文字列を渡すのと同じ効果になる）。両方が `Path` の既存呼び出しでは、
    出力は変更前と1バイトも変わらない。`Path` 以外（`str`）も受け付けるのは、
    D-133 の v1.0 旧既定値のようにファイルとして存在しない文字列をそのまま
    書けるようにするため（07-02 が使う）。
    """
    lines: List[str] = []
    if not isinstance(dict_db, _OmitLine):
        lines.append(f"DictionaryPath={dict_db}\n")
    if not isinstance(user_dict_db, _OmitLine):
        Path(user_dict_db).parent.mkdir(parents=True, exist_ok=True)
        lines.append(f"UserDictionaryPath={user_dict_db}\n")
    conf_dir = config_dir / "fcitx5" / "conf"
    conf_dir.mkdir(parents=True, exist_ok=True)
    (conf_dir / "sekka.conf").write_text(
        "".join(lines) + "\n[TriggerKey]\n0=Control+j\n",
        encoding="utf-8",
    )


def _wait_for_fcitx5_name(bus_address: str, timeout: float = 10.0, poll_interval: float = 0.05) -> None:
    """org.fcitx.Fcitx5 が名前解決できるまでポーリングする（固定 sleep にしない。
    Don't Hand-Roll: DBus 名の出現そのものが起動完了の一次情報）。

    `poll_interval`（既定 0.05秒 = 既存の挙動を変えない）はこのポーリングの
    粒度そのものであり、**起動時間計測の解像度の下限**になる（D-118①）。
    既定の 50ms 粒度では実際の起動（6〜9ms程度）が1ポーリング間隔に
    張り付いて差が計測できない（plan-phase実測、N=7: 既定粒度では両群とも
    50.7〜50.8msに丸められ差-0.1ms、1ms粒度では6.8〜6.9msで差-0.1msが
    見える）。計測用途では `poll_interval=0.001` を渡すこと。
    """
    conn = open_dbus_connection(bus=bus_address)
    try:
        proxy = Proxy(message_bus, conn)
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            (has_owner,) = proxy.NameHasOwner("org.fcitx.Fcitx5")
            if has_owner:
                return
            time.sleep(poll_interval)
        raise TimeoutError("org.fcitx.Fcitx5 did not appear on the isolated bus in time")
    finally:
        conn.close()


def _expected_skkjisyo_sha256() -> str:
    """`fcitx5-sekka/cmake/FetchSkkJisyo.cmake` の `SEKKA_SKKJISYO_SHA256` から
    期待ハッシュを読む（D-79: 期待値をテスト側へ直書きしない。CMake側で固定
    コミットを更新したときにE2Eが黙って古い版を使う状態を構造的に防ぐ）。
    """
    cmake_path = REPO_ROOT / "fcitx5-sekka" / "cmake" / "FetchSkkJisyo.cmake"
    text = cmake_path.read_text(encoding="utf-8")
    match = re.search(r'set\(SEKKA_SKKJISYO_SHA256\s+"([0-9a-fA-F]{64})"', text)
    if not match:
        pytest.fail(
            f"{cmake_path} から SEKKA_SKKJISYO_SHA256 を取り出せませんでした"
        )
    return match.group(1).lower()


def _skkjisyo_candidates() -> List[Path]:
    """SKK-JISYO.L の探索候補を順に返す（D-79）。

    探索順: (a) 環境変数 SEKKA_SKKJISYO_SOURCE、(b) nix store 内の全候補
    （複数版が同居しうるため glob の全件）、(c) CMake が取得済みのローカルコピー。
    `/nix/store` が存在しない環境でも例外にせず空リストとして扱う。
    """
    candidates: List[Path] = []
    env_source = os.environ.get("SEKKA_SKKJISYO_SOURCE")
    if env_source:
        candidates.append(Path(env_source))
    nix_store = Path("/nix/store")
    if nix_store.is_dir():
        candidates.extend(sorted(nix_store.glob("*-skk-jisyo-l-*/share/skk/SKK-JISYO.L")))
    candidates.append(REPO_ROOT / "fcitx5-sekka" / "build" / "SKK-JISYO.L")
    return candidates


def _skip_or_fail_without_fulldict(message: str) -> None:
    """フル辞書が見つからないときに skip する（D-81）。ただし環境変数
    `SEKKA_E2E_REQUIRE_FULLDICT` が `1` のときは、判定が黙って抜けないように
    `pytest.fail` にする（検証の Verify が付ける。未設定や `1` 以外なら skip のまま）。
    """
    if os.environ.get("SEKKA_E2E_REQUIRE_FULLDICT") == "1":
        pytest.fail(
            "SEKKA_E2E_REQUIRE_FULLDICT=1 なのにフル辞書が見つからない: " + message,
            pytrace=False,
        )
    pytest.skip(message)


def _find_skkjisyo() -> Optional[Path]:
    """候補を順に見て、存在しSHA256が一致する最初のものを返す（D-79）。

    一致しない候補は使わずに次へ進む。全滅なら None を返す。
    """
    expected = _expected_skkjisyo_sha256()
    for candidate in _skkjisyo_candidates():
        if not candidate.is_file():
            continue
        digest = hashlib.sha256(candidate.read_bytes()).hexdigest()
        if digest == expected:
            return candidate
    return None


# --- フィクスチャ ---------------------------------------------------------


@pytest.fixture(autouse=True)
def _serial_は並列で走らせない(request) -> None:
    """`serial` のテスト（時間・メモリの計測）が pytest-xdist の worker で走ったら失敗にする。

    ほかのテストと同時に測った値で合否を出さないため。黙って skip にはしない
    （計測が抜けたまま緑になるのを防ぐ）。
    """
    if request.node.get_closest_marker("serial") and os.environ.get("PYTEST_XDIST_WORKER"):
        pytest.fail(
            "計測のテスト（serial）は並列に走らせない。次の2つに分けて走らせる:\n"
            '  pytest -n auto --dist worksteal -m "not serial"\n'
            "  pytest -m serial",
            pytrace=False,
        )


@pytest.fixture(scope="session")
def mini_dict_db(tmp_path_factory) -> Path:
    """D-52 のミニ辞書を毎回 sled DB に変換する。`sekka-dict-tool` のビルドは
    冪等（cargo が差分なしなら再ビルドしない）なので、セッションごとに1回
    実行する（stale build で古い辞書を引く事故を防ぐ。02-VALIDATION.md Wave 0）。
    """
    subprocess.run(
        ["cargo", "build", "--release", "--bin", "sekka-dict-tool"],
        cwd=REPO_ROOT / "libsekka",
        check=True,
    )
    tool = REPO_ROOT / "libsekka" / "target" / "release" / "sekka-dict-tool"
    out_dir = tmp_path_factory.mktemp("mini-dict")
    db_path = out_dir / "mini-dict.db"
    subprocess.run(
        [
            str(tool),
            "convert",
            str(REPO_ROOT / "libsekka" / "tests" / "fixtures" / "mini-dict.skk"),
            "--output",
            str(db_path),
        ],
        check=True,
    )
    return db_path


@pytest.fixture(scope="session")
def learning_dict_db(tmp_path_factory) -> Path:
    """学習検証専用のミニ辞書（04-01: D-98ベースライン実測・再起動E2E）を
    毎回 sled DB に変換する。`mini_dict_db`（`:288-312`）と同じパターン。

    `mini-dict.skk` とは分ける（`かんじ` に候補を2つ持たせて「学習で第1候補が
    入れ替わる」を観測できるようにするため。`mini-dict.skk` の全エントリは
    単一候補であり、既存E2Eの候補列の前提を動かさないよう変更しない）。
    """
    subprocess.run(
        ["cargo", "build", "--release", "--bin", "sekka-dict-tool"],
        cwd=REPO_ROOT / "libsekka",
        check=True,
    )
    tool = REPO_ROOT / "libsekka" / "target" / "release" / "sekka-dict-tool"
    out_dir = tmp_path_factory.mktemp("learning-dict")
    db_path = out_dir / "learning-dict.db"
    subprocess.run(
        [
            str(tool),
            "convert",
            str(REPO_ROOT / "e2e" / "fixtures" / "learning-dict.skk"),
            "--output",
            str(db_path),
        ],
        check=True,
    )
    return db_path


@pytest.fixture(scope="session")
def ranking_dict_db(tmp_path_factory) -> Path:
    """候補順位 E2E 専用のミニ辞書（Phase 8: RANK-01/RANK-02、D-149）を
    毎回 sled DB に変換する。`learning_dict_db`（`:382-409`）と同じ型。

    `mini-dict.skk` と `learning-dict.skk` とは分ける（D-149。既存 E2E の
    前提を動かさないため、D-89 止まる条件①）。
    """
    subprocess.run(
        ["cargo", "build", "--release", "--bin", "sekka-dict-tool"],
        cwd=REPO_ROOT / "libsekka",
        check=True,
    )
    tool = REPO_ROOT / "libsekka" / "target" / "release" / "sekka-dict-tool"
    out_dir = tmp_path_factory.mktemp("ranking-dict")
    db_path = out_dir / "ranking-dict.db"
    subprocess.run(
        [
            str(tool),
            "convert",
            str(REPO_ROOT / "e2e" / "fixtures" / "ranking-dict.skk"),
            "--output",
            str(db_path),
        ],
        check=True,
    )
    return db_path


@pytest.fixture(scope="session")
def uppercase_rescue_dict_db(tmp_path_factory) -> Path:
    """先頭2文字が大文字の入力（KAnji）の救済 E2E 専用のミニ辞書を毎回 sled DB に
    変換する。`learning_dict_db` と同じ型。

    `mini-dict.skk`・`learning-dict.skk`・`ranking-dict.skk` とは分ける（既存 E2E の
    前提を動かさないため。D-149 と同じ理由）。
    """
    subprocess.run(
        ["cargo", "build", "--release", "--bin", "sekka-dict-tool"],
        cwd=REPO_ROOT / "libsekka",
        check=True,
    )
    tool = REPO_ROOT / "libsekka" / "target" / "release" / "sekka-dict-tool"
    out_dir = tmp_path_factory.mktemp("uppercase-rescue-dict")
    db_path = out_dir / "uppercase-rescue-dict.db"
    subprocess.run(
        [
            str(tool),
            "convert",
            str(REPO_ROOT / "e2e" / "fixtures" / "uppercase-rescue-dict.skk"),
            "--output",
            str(db_path),
        ],
        check=True,
    )
    return db_path


@pytest.fixture(scope="session")
def sekka_dict_tool() -> Path:
    """`sekka-dict-tool` をビルドし、そのバイナリパスを返す（04-03: D-101の
    `dump` サブコマンド検証用）。

    `mini_dict_db`（`:288-312`）・`learning_dict_db`（`:315-342`）と同じビルド
    部分（`cargo build --release --bin sekka-dict-tool`、冪等）をそのまま流用
    するが、このフィクスチャは辞書の変換は行わず、ビルド済みバイナリの
    `Path` だけを返す（辞書を変換する既存の2フィクスチャは変更しない）。
    """
    subprocess.run(
        ["cargo", "build", "--release", "--bin", "sekka-dict-tool"],
        cwd=REPO_ROOT / "libsekka",
        check=True,
    )
    return REPO_ROOT / "libsekka" / "target" / "release" / "sekka-dict-tool"


def convert_skk_dictionary(tool: Path, source: Path, output: Path) -> Path:
    """`sekka-dict-tool convert` で SKK 辞書を sled DB へ変換する（Phase 7）。

    07-RESEARCH.md A1（生成される辞書は書き込みビットが無い＝0444相当）を
    テスト側でも固める。`fulldict_db`（本ファイル）の CR-01 確認と同じ
    体裁で `assert` する。`mini_dict_db` / `learning_dict_db` / `fulldict_db` /
    `cmake_master_dict` は変更しない（このヘルパーはそれらと独立に、
    `package_prefix` から呼ばれる）。
    """
    output.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [str(tool), "convert", str(source), "--output", str(output)],
        check=True,
    )
    mode = output.stat().st_mode
    assert mode & 0o222 == 0, (
        f"生成された辞書に書き込みビットが立っています（CR-01違反）: {oct(mode)}"
    )
    return output


@pytest.fixture(scope="session")
def fulldict_db(tmp_path_factory) -> Path:
    """フル辞書（SKK-JISYO.L由来、175,789キー）を生成する（D-78/D-79/D-81）。

    ローカル候補をSHA256照合つきで探し（`_find_skkjisyo`）、見つからなければ
    ネットワークへは出ずに `pytest.skip` する。見つかった場合は
    `sekka-dict-tool convert` で単一ファイルの辞書を生成し、生成直後に
    書き込みビットが1つも立っていないこと（CR-01）をその場で固める。
    """
    source = _find_skkjisyo()
    if source is None:
        candidates = _skkjisyo_candidates()
        candidate_list = "\n".join(f"  - {c}" for c in candidates)
        _skip_or_fail_without_fulldict(
            "フル辞書テストをskipした: SKK-JISYO.L がどの候補にも見つからないか、"
            "SHA256が一致しませんでした。探した候補:\n"
            f"{candidate_list}\n"
            "SEKKA_SKKJISYO_SOURCE 環境変数でローカルパスを直接指定できます。"
        )

    subprocess.run(
        ["cargo", "build", "--release", "--bin", "sekka-dict-tool"],
        cwd=REPO_ROOT / "libsekka",
        check=True,
    )
    tool = REPO_ROOT / "libsekka" / "target" / "release" / "sekka-dict-tool"
    out_dir = tmp_path_factory.mktemp("full-dict")
    db_path = out_dir / "master-dict.db"

    start = time.monotonic()
    subprocess.run(
        [str(tool), "convert", str(source), "--output", str(db_path)],
        check=True,
    )
    elapsed = time.monotonic() - start

    mode = db_path.stat().st_mode
    assert mode & 0o222 == 0, (
        f"生成された辞書に書き込みビットが立っています（CR-01違反）: {oct(mode)}"
    )
    size = db_path.stat().st_size
    print(f"[fulldict_db] 生成: {elapsed:.2f}秒 / {size}バイト（source={source}）")

    return db_path


@pytest.fixture(scope="session")
def cmake_master_dict(tmp_path_factory) -> Path:
    """`-DSEKKA_BUILD_DICT=ON` を明示した新規ビルドディレクトリから生成された
    `master-dict.db` を返す（D-78、SC1）。

    `git worktree` は切らず、`tmp_path_factory.mktemp` で作った空のビルド
    ディレクトリへ構成し直す方式を採る（Claude's Discretion）。理由:
    (a) 既存のCMakeキャッシュも既存の生成済み辞書も一切再利用されないので
    「クリーン」の実質（stale な生成物で緑になることが無い）は満たされる、
    (b) 辞書の素材はSHA256照合済みのSKK-JISYO.Lであり由来が一意に特定できる、
    (c) 別ワークツリーを切ると`cargo cinstall`からやり直すことになり、SC1が
    測りたい「CMakeの辞書生成統合」以外の要因で落ちうる。
    """
    source = _find_skkjisyo()
    if source is None:
        candidates = _skkjisyo_candidates()
        candidate_list = "\n".join(f"  - {c}" for c in candidates)
        _skip_or_fail_without_fulldict(
            "フル辞書テストをskipした: SKK-JISYO.L がどの候補にも見つからないか、"
            "SHA256が一致しませんでした。探した候補:\n"
            f"{candidate_list}\n"
            "SEKKA_SKKJISYO_SOURCE 環境変数でローカルパスを直接指定できます。"
        )

    subprocess.run(
        ["cargo", "build", "--release", "--bin", "sekka-dict-tool"],
        cwd=REPO_ROOT / "libsekka",
        check=True,
    )
    dict_tool = REPO_ROOT / "libsekka" / "target" / "release" / "sekka-dict-tool"

    build_dir = tmp_path_factory.mktemp("cmake-build")
    install_prefix = tmp_path_factory.mktemp("cmake-install")

    # Phase 01.1で踏んだ罠: 周囲のPKG_CONFIG_PATHが別ワークツリーのprefixを
    # 指していることがあるため、自分の.sekka-prefixを必ず先頭に置く
    # （.planning/config.json workflow.build_commandと同じ作法）。
    env = os.environ.copy()
    sekka_pkgconfig = REPO_ROOT / ".sekka-prefix" / "lib" / "pkgconfig"
    existing_pkg_config_path = env.get("PKG_CONFIG_PATH", "")
    env["PKG_CONFIG_PATH"] = (
        f"{sekka_pkgconfig}:{existing_pkg_config_path}"
        if existing_pkg_config_path
        else str(sekka_pkgconfig)
    )

    configure_cmd = [
        "cmake",
        "-S",
        str(REPO_ROOT / "fcitx5-sekka"),
        "-B",
        str(build_dir),
        "-DSEKKA_BUILD_DICT=ON",
        f"-DSEKKA_SKKJISYO_SOURCE={source}",
        f"-DSEKKA_DICT_TOOL={dict_tool}",
        f"-DCMAKE_INSTALL_PREFIX={install_prefix}",
    ]
    configure_result = subprocess.run(
        configure_cmd, env=env, capture_output=True, text=True
    )
    if configure_result.returncode != 0:
        pytest.fail(
            "CMake構成が失敗しました（CMake統合の問題。変換の問題ではない）:\n"
            f"stdout:\n{configure_result.stdout}\n"
            f"stderr:\n{configure_result.stderr}"
        )

    # 既定ターゲット（ALL）を丸ごとビルドする。`cmake --install` はCOMPONENT
    # 指定の無いinstall()ルールを全件対象にするため、install対象の生成物
    # （sekka-module、sekka-dict、po/のja.mo、metainfo.xml）のどれか1つでも
    # 未ビルドのまま`cmake --install`を呼ぶとファイル欠落で失敗し、
    # 「CMake統合の問題」ではなく「テストのビルド範囲の狭さ」に起因する
    # 偽陽性になる（D-78が避けたい取り違えそのもの）。ターゲットを列挙すると
    # install対象が増えるたびにここが取り残されるため、列挙はしない。
    build_cmd = ["cmake", "--build", str(build_dir)]
    build_result = subprocess.run(build_cmd, env=env, capture_output=True, text=True)
    if build_result.returncode != 0:
        pytest.fail(
            "CMakeビルド（sekka-dict/sekka-moduleターゲット）が失敗しました"
            "（CMake統合の問題。変換の問題ではない）:\n"
            f"stdout:\n{build_result.stdout}\n"
            f"stderr:\n{build_result.stderr}"
        )

    generated = build_dir / "master-dict.db"
    assert generated.exists(), f"master-dict.db が生成されていません: {generated}"
    mode = generated.stat().st_mode
    assert mode & 0o222 == 0, (
        f"CMake生成物に書き込みビットが立っています（CR-01違反）: {oct(mode)}"
    )

    return generated


@pytest.fixture(scope="session")
def sekka_addon_fresh() -> Path:
    """`.sekka-prefix/lib64/fcitx5/sekka.so` が libsekka/fcitx5-sekka のソースより
    新しいかを確認する。自動で重いフルビルドは走らせず、古ければ
    `workflow.build_command` をメッセージとして提示して失敗させる。
    """
    so_path = SEKKA_PREFIX / "lib64" / "fcitx5" / "sekka.so"
    build_command = _load_build_command()

    if not so_path.exists():
        pytest.fail(
            f"ビルド成果物が見つかりません: {so_path}\n"
            f"次のコマンドでビルドしてください:\n{build_command}"
        )

    so_mtime = so_path.stat().st_mtime
    newest_mtime = so_mtime
    newest_path: Optional[Path] = None

    src_globs = (
        (REPO_ROOT / "libsekka" / "src", "**/*.rs"),
        (REPO_ROOT / "fcitx5-sekka" / "src", "**/*"),
    )
    for root, pattern in src_globs:
        for path in root.glob(pattern):
            if not path.is_file():
                continue
            mtime = path.stat().st_mtime
            if mtime > newest_mtime:
                newest_mtime = mtime
                newest_path = path

    if newest_path is not None:
        pytest.fail(
            f"ビルド成果物が古い可能性があります: {so_path}\n"
            f"{newest_path} の方が新しいです。次のコマンドで再ビルドしてください:\n"
            f"{build_command}"
        )
    return so_path


@pytest.fixture()
def package_prefix(tmp_path_factory, sekka_dict_tool):
    """パッケージ相当の一時 prefix を作る（Phase 7: D-129）。

    `.sekka-prefix/share/fcitx5/{addon,inputmethod}/sekka.conf` の2つを
    コピーし（片方でも欠けると Sekka が入力メソッドとして登録されず、
    `ProcessKeyEvent` が常に false を返す間接的な症状になる。07-RESEARCH.md
    Pitfall 6）、`skk_source` が与えられれば
    `share/fcitx5/sekka/master-dict.db` をそこへ変換して置く（`None` なら
    辞書を置かない。D-132 の「見つからない」通知テスト用）。

    `FCITX_ADDON_DIRS` と `LD_LIBRARY_PATH` はこのフィクスチャの検証対象では
    ないので `.sekka-prefix` を指したまま使う（呼び出し側が
    `env_overrides={"XDG_DATA_DIRS": str(prefix / "share")}` で絞るのは
    `XDG_DATA_DIRS` だけ）。fcitx5 は自分のインストール先の pkgdatadir を
    組み込みの探索先として常に持つので、`XDG_DATA_DIRS` を絞ってもコアの
    アドオン（keyboard 等）は読める（06-01 SUMMARY と 07-RESEARCH.md の
    プローブで実測）。`.sekka-prefix/share/sekka/` にある v1.0 以前の sled
    辞書は探索先（`share/fcitx5/sekka/`）とパスが違い、しかも
    `XDG_DATA_DIRS` から外れるので混入しない。
    """

    def _make(skk_source: Optional[Path]) -> Path:
        prefix = tmp_path_factory.mktemp("package-prefix")
        build_command = _load_build_command()
        for sub in ("addon", "inputmethod"):
            source_conf = SEKKA_PREFIX / "share" / "fcitx5" / sub / "sekka.conf"
            if not source_conf.exists():
                pytest.fail(
                    f"パッケージ相当のアドオン定義が見つかりません: {source_conf}\n"
                    f"次のコマンドでビルドしてください:\n{build_command}"
                )
            dest_conf = prefix / "share" / "fcitx5" / sub / "sekka.conf"
            dest_conf.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(source_conf, dest_conf)

        if skk_source is not None:
            convert_skk_dictionary(
                sekka_dict_tool,
                skk_source,
                prefix / "share" / "fcitx5" / "sekka" / "master-dict.db",
            )

        return prefix

    return _make


@pytest.fixture()
def isolated_home(tmp_path_factory) -> Path:
    """D-53: テストごとに新しい使い捨て HOME を作る。"""
    home = tmp_path_factory.mktemp("home")
    (home / ".config").mkdir()
    (home / ".local" / "share").mkdir(parents=True)
    (home / ".local" / "state").mkdir(parents=True)
    (home / ".cache").mkdir()
    runtime_dir = home / "run"
    runtime_dir.mkdir()
    runtime_dir.chmod(0o700)
    return home


@pytest.fixture()
def isolated_bus(tmp_path_factory):
    """Pattern 1: 一意な abstract ソケット名で隔離 dbus-daemon を起動する。
    D-46 が使用禁止とする起動ラッパー（下記コメント参照）は使わない
    （サービス自動起動により実デスクトップの fcitx5 が起動した実績があるため）。

    `--print-address`（DESCRIPTOR省略）はアドレスを標準出力（fd 1）へ書く。
    固定の fd 番号（例: fd 3）へ書かせる方式は、このプロセス自身（pytest）が
    低位 fd を独自の目的で予約していた場合に衝突しうる（実際に pytest の
    グローバル出力キャプチャが保存していた fd を巻き添えで破壊する事故を
    このセッションで実際に踏んだ）。標準出力を専用の一時ファイルへ直接
    リダイレクトする方式（stderr の log_fh と同じやり方）なら、このプロセス
    の fd テーブルを一切書き換えずに済み、かつ `subprocess.PIPE` 特有の
    unread PIPE デッドロック（WR-03）も構造的に起こり得ない。
    """
    iso_dir = tmp_path_factory.mktemp("dbus")
    bus_name = f"sekka-e2e-{os.getpid()}-{uuid.uuid4().hex[:8]}"
    conf_path = iso_dir / "dbus.conf"
    conf_path.write_text(
        _DBUS_CONF_TEMPLATE.format(bus_name=bus_name, uid=os.getuid()), encoding="utf-8"
    )
    log_path = iso_dir / "dbus.log"
    address_path = iso_dir / "dbus-address.txt"

    dbus_daemon_bin = shutil.which("dbus-daemon")
    if dbus_daemon_bin is None:
        pytest.fail("dbus-daemon が PATH に見つからない")

    log_fh = open(log_path, "wb")
    address_fh = open(address_path, "wb")
    proc = subprocess.Popen(
        [dbus_daemon_bin, f"--config-file={conf_path}", "--print-address", "--nofork"],
        stdout=address_fh,
        stderr=log_fh,
    )
    log_fh.close()
    address_fh.close()

    address = _read_line_from_file_with_timeout(address_path, timeout=5.0)

    if not address:
        _terminate_process(proc, name="dbus-daemon", log_path=log_path)
        pytest.fail(f"隔離dbus-daemonがバスアドレスを出力しなかった。ログ: {log_path}")

    yield address

    _terminate_process(proc, name="dbus-daemon", log_path=log_path)


@pytest.fixture()
def isolated_env(isolated_home, isolated_bus) -> Dict[str, str]:
    """D-43/D-46 に沿った隔離環境変数の辞書を作る（os.environ そのものは
    一切書き換えない）。fcitx5 本体のプレフィックスは `shutil.which("fcitx5")`
    を `os.path.realpath` で解決し、その2つ上のディレクトリから導く。
    """
    fcitx5_bin = shutil.which("fcitx5")
    if fcitx5_bin is None:
        pytest.fail("fcitx5 が PATH に見つからない")
    fcitx5_prefix = Path(os.path.realpath(fcitx5_bin)).resolve().parents[1]

    env = os.environ.copy()
    # D-43/D-46 の核心: 実デスクトップに接続してしまう変数は必ず消す
    # （空文字列への上書きではなく、キー自体を無くす）。
    for name in _DISPLAY_VARS + ("GTK_IM_MODULE", "QT_IM_MODULE", "XMODIFIERS"):
        env.pop(name, None)

    xdg_config = isolated_home / ".config"
    xdg_data = isolated_home / ".local" / "share"
    xdg_state = isolated_home / ".local" / "state"
    xdg_cache = isolated_home / ".cache"
    xdg_runtime = isolated_home / "run"

    env["HOME"] = str(isolated_home)
    env["XDG_CONFIG_HOME"] = str(xdg_config)
    env["XDG_DATA_HOME"] = str(xdg_data)
    env["XDG_CACHE_HOME"] = str(xdg_cache)
    env["XDG_STATE_HOME"] = str(xdg_state)
    env["XDG_RUNTIME_DIR"] = str(xdg_runtime)
    env["DBUS_SESSION_BUS_ADDRESS"] = isolated_bus
    env["XDG_DATA_DIRS"] = f"{SEKKA_PREFIX / 'share'}:{fcitx5_prefix / 'share'}"
    env["FCITX_ADDON_DIRS"] = f"{SEKKA_PREFIX / 'lib64' / 'fcitx5'}:{fcitx5_prefix / 'lib' / 'fcitx5'}"
    env["LD_LIBRARY_PATH"] = str(SEKKA_PREFIX / "lib")
    # 通知本文などのUI文字列は英語msgid + po/ja.po（gettext）で出す。ロケールに
    # よって本文が日本語へ切り替わるとアサーションが環境依存になるため、隔離環境の
    # ロケールをCに固定して英語msgidを観測する。
    env["LC_ALL"] = "C"
    env["LANG"] = "C"
    env.pop("LANGUAGE", None)

    return env


def _spawn_fcitx5(
    stack: contextlib.ExitStack,
    env: Dict[str, str],
    isolated_home: Path,
    *,
    dict_path: Union[Path, str, _OmitLine],
    user_dict_path: Union[Path, str, _OmitLine, None] = None,
    launch_prefix: tuple = (),
    extra_args: tuple = (),
    log_name: str = "fcitx5.log",
    enable_addons: tuple = ("sekka", "keyboard", "dbus", "dbusfrontend"),
    poll_interval: float = 0.05,
    startup_timeout: float = 10.0,
    fcitx5_bin: Optional[str] = None,
):
    """プロファイルと `sekka.conf` を書き、fcitx5 を起動して名乗りを待つ
    （M016 T004: `fcitx5_launcher` の起動処理をそのまま切り出したもの）。

    呼び出し側は、渡す `env` が `assert_isolation_invariants` を通ったことを
    先に確かめておくこと（`fcitx5_launcher` と `nix_package_launcher` の両方が
    そうしている）。`fcitx5_bin` が `None` なら従来どおり `PATH` の `fcitx5` を
    使う（`fcitx5_launcher` の経路。手順と順序は切り出す前と同じ）。
    `nix_package_launcher` は flake でビルドした fcitx5 の絶対パスを渡す。
    `--disable=all` は差し替え不可のまま固定（隔離の要）。

    戻り値は `(proc, log_path)`。起動したプロセスの終了は `stack` に登録する。
    """
    xdg_config_home = Path(env["XDG_CONFIG_HOME"])
    _write_profile(xdg_config_home)
    resolved_user_dict_path = (
        isolated_home / ".local" / "share" / "sekka" / "user-dict.db"
        if user_dict_path is None
        else user_dict_path
    )
    _write_sekka_conf(
        xdg_config_home, dict_db=dict_path, user_dict_db=resolved_user_dict_path
    )

    if fcitx5_bin is None:
        fcitx5_bin = shutil.which("fcitx5")
        if fcitx5_bin is None:
            pytest.fail("fcitx5 が PATH に見つからない")

    log_path = isolated_home / log_name
    log_fh = open(log_path, "wb")
    try:
        proc = subprocess.Popen(
            [
                *launch_prefix,
                fcitx5_bin,
                f"--enable={','.join(enable_addons)}",
                "--disable=all",
                "-D",
                *extra_args,
            ],
            env=env,
            stdout=log_fh,
            stderr=subprocess.STDOUT,
        )
    finally:
        log_fh.close()
    # 起動後のどの段階で失敗しても必ずfcitx5を終了させる（CR-01）。
    stack.callback(_terminate_process, proc, name="fcitx5", log_path=log_path)

    try:
        _wait_for_fcitx5_name(
            env["DBUS_SESSION_BUS_ADDRESS"],
            timeout=startup_timeout,
            poll_interval=poll_interval,
        )
    except TimeoutError:
        log_text = (
            log_path.read_text(encoding="utf-8", errors="replace")
            if log_path.exists()
            else ""
        )
        pytest.fail(
            "org.fcitx.Fcitx5 が制限時間内に名乗らなかった。fcitx5ログ:\n" + log_text
        )

    return proc, log_path


@pytest.fixture()
def fcitx5_launcher(isolated_env, isolated_home, sekka_addon_fresh):
    """ヘッドレス fcitx5 の起動・待機・teardown を1箇所に集約する共通
    フィクスチャ（03-REVIEW.md WR-01 / IN-01 = SC6）。

    `isolated_fcitx5`（Phase 2）と `sekka_session_factory`（03-01）が
    ほぼ同一の起動ロジックを別々に持っていたため、`sekka_addon_fresh`
    （ビルド成果物の鮮度検査）への依存が片側にしか無い状態が起き、
    ソースより古い `sekka.so` に対して E2E が緑を返す事故
    （03-REVIEW.md CR-01）につながった。鮮度検査と D-46 の隔離不変条件の
    検査をこのフィクスチャ1箇所だけに宣言することで、どちらの入口から
    起動しても必ずこの2つを通る構造にする。

    呼び出し可能オブジェクトを yield し、`stack.close()` で最後に必ず
    起動したプロセスを終了させる。キーワード引数:
    - `dict_path`（必須）: マスター辞書のパス
    - `user_dict_path`（省略時は隔離HOME配下の既定パス）
    - `launch_prefix`（既定 `()`。strace 等を前置する起動に使う。argv の**前**に
      差し込む）
    - `extra_args`（既定 `()`。04-01: `fcitx5 -r` 等の追加専用フラグ。
      `-D` の**後ろ**に展開する。`launch_prefix` とは挿入位置が異なるため独立）
    - `log_name`（既定 `"fcitx5.log"`。04-01: 再起動E2Eで2回目の起動が1回目の
      ログを `open(..., "wb")` で切り詰めないよう、起動ごとに変える。**同じ名前で
      複数回呼ぶとログが切り詰められるので、1テスト内で複数回起動する場合は
      必ず呼び出しごとに変えること**）
    - `enable_addons`（既定 `("sekka", "keyboard", "dbus", "dbusfrontend")`。
      05-04: `--enable` に渡すアドオン名のタプル。D-118①の対照条件として
      `sekka` を外した起動を作れる（`sekka` を外すと `_write_profile` が書く
      `DefaultIM=sekka` が解決できず fcitx5 が警告を出すが、
      `org.fcitx.Fcitx5` の名乗り自体は成立する）。`--disable=all` は
      **差し替え不可のまま固定**（隔離の要。03-REVIEW.md CR-01 の再発防止）
    - `poll_interval`（既定 `0.05`。05-04: `_wait_for_fcitx5_name` へそのまま渡す。
      起動時間計測では `0.001` を渡すこと）
    - `startup_timeout`（既定 `10.0`秒）

    Phase 7 での追加:
    - `dict_path` は Path / 文字列 / `OMIT_LINE`（`sekka.conf` に行を書かない）
    - `user_dict_path` は、省略または `None` なら従来どおり隔離HOME配下の
      既定パスへフォールバックし、`OMIT_LINE` なら行を書かない
    - `env_overrides`（既定 `None`）: `_OVERRIDABLE_ENV_VARS`
      （`XDG_DATA_DIRS` / `XDG_DATA_HOME`）だけを上書きできる。それ以外の
      キーを渡すと、`sekka.conf` を書く前・fcitx5 を起動する前に
      `AssertionError` になる。上書き後の環境そのものが
      `assert_isolation_invariants` を通り、その同じ環境で fcitx5 が起動される

    戻り値は `(proc, log_path)`。

    teardown の登録は `Popen` の直後に `ExitStack.callback` で行う
    （`isolated_fcitx5` が使っていた素の try/finally ではなく、起動待ちが
    `TimeoutError` 以外の例外を投げてもプロセスが漏れない形。03-REVIEW.md
    CR-01 の修正で `isolated_fcitx5` がたどり着いた不変条件を、この形で
    満たす）。
    """
    stack = contextlib.ExitStack()

    def _launch(
        *,
        dict_path: Union[Path, str, _OmitLine],
        user_dict_path: Union[Path, str, _OmitLine, None] = None,
        env_overrides: Optional[Dict[str, str]] = None,
        launch_prefix: tuple = (),
        extra_args: tuple = (),
        log_name: str = "fcitx5.log",
        enable_addons: tuple = ("sekka", "keyboard", "dbus", "dbusfrontend"),
        poll_interval: float = 0.05,
        startup_timeout: float = 10.0,
    ):
        # Phase 7 / D-46: env_overrides のキーは許可リストに限る。ファイルを
        # 書く前・プロセスを起こす前にここで拒否する。
        if env_overrides:
            disallowed = sorted(set(env_overrides) - set(_OVERRIDABLE_ENV_VARS))
            assert not disallowed, (
                "env_overrides に許可外のキーが含まれています: "
                f"{disallowed}（許可リスト: {_OVERRIDABLE_ENV_VARS}）"
            )
        env = dict(isolated_env)
        if env_overrides:
            env.update(env_overrides)

        # T-03.1-03-01 / T-02-01: fcitx5 を起動する前に必ず隔離不変条件を
        # 検査する（上書き後の環境そのものを検査する）。
        assert_isolation_invariants(env)

        return _spawn_fcitx5(
            stack,
            env,
            isolated_home,
            dict_path=dict_path,
            user_dict_path=user_dict_path,
            launch_prefix=launch_prefix,
            extra_args=extra_args,
            log_name=log_name,
            enable_addons=enable_addons,
            poll_interval=poll_interval,
            startup_timeout=startup_timeout,
        )

    try:
        yield _launch
    finally:
        stack.close()


@pytest.fixture()
def isolated_fcitx5(fcitx5_launcher, mini_dict_db):
    """ミニ辞書を渡して共通フィクスチャ `fcitx5_launcher` を呼ぶだけの
    薄いラッパ（SC6）。D-46 の隔離不変条件の検査と T-02-01 の緩和策は
    共通側（`fcitx5_launcher`）に移った。
    """
    proc, _log_path = fcitx5_launcher(dict_path=mini_dict_db)
    yield proc


@dataclasses.dataclass
class SekkaSession:
    """1テスト分の DBus 接続ハンドル（Pattern 3）。

    `proc` / `dict_path` / `log_path` は `sekka_session_factory`（03-01）が
    strace起動やRSS計測のために使う。既定値つきなので、キーワード引数だけで
    構築している既存の `sekka_session` fixture は無変更で通る。
    """

    conn: object
    addr: object
    queue: object
    proc: Optional[subprocess.Popen] = None
    dict_path: Optional[Path] = None
    log_path: Optional[Path] = None


def _attach_sekka_session(isolated_env, stack, proc, log_path, *, dict_path):
    """DBus接続からFocusInまでを済ませ、SekkaSessionを返す（04-01:
    `sekka_session_factory` の旧セッション組み立てロジック（`:790-813`相当）を
    再利用可能な形に切り出したもの。RESEARCH.md「D-99」節）。

    `sekka_session_factory`（1テスト1起動）と `sekka_restart_session_factory`
    （04-01: 再起動を許す新設フィクスチャ）の両方から呼ばれる共通部分。
    起動ロジック自体はここでは触らず、呼び出し元が用意した `proc`/`log_path`
    （= `fcitx5_launcher` の戻り値）をそのまま使う（03-REVIEW.md CR-01の
    「起動ロジックの二重化」を再発させないため）。
    """
    bus_address = isolated_env["DBUS_SESSION_BUS_ADDRESS"]
    conn = open_dbus_connection(bus=bus_address)
    stack.callback(conn.close)

    ic_path = create_input_context(conn, "sekka-e2e-test")
    addr = ic_addr(ic_path)
    rule: MatchRule = match_rule_for(ic_path)

    queue = stack.enter_context(conn.filter(rule, bufsize=64))
    conn.send_and_get_reply(new_method_call(addr, "SetCapability", "t", (CAPS_FOR_E2E,)))
    conn.send_and_get_reply(new_method_call(addr, "FocusIn", "", ()))
    queue.clear()

    return SekkaSession(
        conn=conn,
        addr=addr,
        queue=queue,
        proc=proc,
        dict_path=dict_path,
        log_path=log_path,
    )


@pytest.fixture()
def sekka_session(isolated_env, isolated_fcitx5):
    """`CreateInputContext` → シグナル待受開始 → `SetCapability` → `FocusIn` →
    キュークリア、までを済ませたハンドルを yield する。

    `conn.filter` の MatchRule は type/interface/path の3点のみを指定し
    （member は指定しない = 全シグナル型を1つのキューで拾う。Pattern 3）、
    `bufsize=64` を必ず明示する（既定の1では取りこぼす。Anti-Patterns）。
    """
    bus_address = isolated_env["DBUS_SESSION_BUS_ADDRESS"]
    conn = open_dbus_connection(bus=bus_address)
    try:
        ic_path = create_input_context(conn, "sekka-e2e-test")
        addr = ic_addr(ic_path)
        rule: MatchRule = match_rule_for(ic_path)

        with conn.filter(rule, bufsize=64) as queue:
            conn.send_and_get_reply(new_method_call(addr, "SetCapability", "t", (CAPS_FOR_E2E,)))
            conn.send_and_get_reply(new_method_call(addr, "FocusIn", "", ()))
            queue.clear()
            yield SekkaSession(conn=conn, addr=addr, queue=queue)
    finally:
        conn.close()


@pytest.fixture()
def sekka_session_factory(isolated_env, fcitx5_launcher):
    """辞書パスを差し替えられる `SekkaSession` 生成ファクトリ（03-01: フル辞書
    E2E 用に新設）。

    起動・待機・teardown は共通フィクスチャ `fcitx5_launcher` に委譲する
    （SC6）。鮮度検査（`sekka_addon_fresh`）と D-46 の隔離不変条件の検査は
    共通側の1箇所にあるため、ここで直接依存する必要はない
    （03-REVIEW.md CR-01 の再発防止）。

    呼び出し可能オブジェクトを yield する。キーワード引数 `dict_path`（必須）、
    `user_dict_path`（省略時は隔離HOME配下の既定パス）、`launch_prefix`
    （既定 ()。fcitx5起動argvの前に差し込むコマンド列。03-03のstrace起動が使う）、
    `enable_addons`（既定は `fcitx5_launcher` 側と同じ4つ。05-04:
    D-118①の対照条件を作るために追加）、`startup_timeout`（既定10.0秒）は
    `fcitx5_launcher` にそのまま渡し、`SekkaSession` を返す。

    Phase 7 での追加: `dict_path` / `user_dict_path` は `OMIT_LINE` を受け付け、
    `env_overrides`（既定 `None`）を `fcitx5_launcher` へそのまま転送する
    （`XDG_DATA_DIRS` / `XDG_DATA_HOME` の局所的な上書き）。

    ここに残るのは「1テストにつき1回だけ」のガード、共通側の呼び出し、
    DBus 接続とセッション組み立てだけ。1テストにつき1回しか呼べない
    （隔離HOMEとプロファイルを共有するため）。2回目の呼び出しは
    AssertionError にする。

    DBus接続・`filter`のteardownは引き続き自前の `ExitStack` で行う。
    """
    stack = contextlib.ExitStack()
    called = False

    def _factory(
        *,
        dict_path: Union[Path, str, _OmitLine],
        user_dict_path: Union[Path, str, _OmitLine, None] = None,
        env_overrides: Optional[Dict[str, str]] = None,
        launch_prefix: tuple = (),
        enable_addons: tuple = ("sekka", "keyboard", "dbus", "dbusfrontend"),
        startup_timeout: float = 10.0,
    ) -> SekkaSession:
        nonlocal called
        assert not called, "sekka_session_factory は1テストにつき1回しか呼べません"
        called = True

        proc, log_path = fcitx5_launcher(
            dict_path=dict_path,
            user_dict_path=user_dict_path,
            env_overrides=env_overrides,
            launch_prefix=launch_prefix,
            enable_addons=enable_addons,
            startup_timeout=startup_timeout,
        )

        resolved_dict_path = dict_path if isinstance(dict_path, Path) else None
        return _attach_sekka_session(
            isolated_env, stack, proc, log_path, dict_path=resolved_dict_path
        )

    try:
        yield _factory
    finally:
        stack.close()


@pytest.fixture()
def sekka_restart_session_factory(isolated_env, fcitx5_launcher):
    """同一 `user_dict_path` で複数回 fcitx5 を起動し、その都度 `SekkaSession` を
    返すファクトリ（04-01: D-99）。`sekka_session_factory` の「1テストにつき
    1回」制限を迂回するために新設する。既存フィクスチャ自体は変更しない
    （RESEARCH.md Pitfall 3: 既存E2E多数が1テスト1起動の前提の上に書かれている
    ため）。

    起動ロジックは `fcitx5_launcher` へ委譲するだけで再実装しない
    （03-REVIEW.md CR-01の「起動ロジックの二重化」を再発させないため）。

    キーワード引数:
    - `dict_path`（必須）
    - `user_dict_path`（必須。同じパスを2回渡すことで再起動を作る）
    - `extra_args`（既定 `()`。`fcitx5 -r` テストでは `("-r",)` を渡す）
    - `launch_prefix`（既定 `()`）
    - `startup_timeout`（既定 `10.0`秒）
    - `log_name`（既定 `"fcitx5.log"`。2回目の起動では変えること。ログ切り詰め
      については `fcitx5_launcher` のdocstring参照）
    - `wait_for_exit`（既定 `None`。前回の `subprocess.Popen` を渡すと、
      `fcitx5_launcher` から戻った直後・セッション組み立て前に
      `wait_for_exit.wait(timeout=15.0)` で旧プロセスの完全終了を待つ。
      RESEARCH.md Pitfall 4: `fcitx5 -r` はD-Bus名の非同期監視で旧プロセスを
      終了させるため、`_wait_for_fcitx5_name` が新プロセスの名乗りを検出した
      時点では旧プロセスがまだ `~Instance()` を完了していない可能性がある）

    Phase 7 での追加（D-130 / D-136）:
    - `dict_path` / `user_dict_path` は `OMIT_LINE` を受け付ける（`sekka.conf`
      に該当キーの行を書かない。新規インストール相当の「未指定」）
    - `env_overrides`（既定 `None`）: `_OVERRIDABLE_ENV_VARS`（`XDG_DATA_DIRS` /
      `XDG_DATA_HOME`）だけを上書きできる。複数回起動をまたいで学習の永続化を
      見るテストでは、2回目の呼び出しにも同じ値を渡すこと（`fcitx5_launcher`
      へそのまま転送するだけで、起動ロジックはここでは複製しない）
    """
    stack = contextlib.ExitStack()

    def _factory(
        *,
        dict_path: Union[Path, str, _OmitLine],
        user_dict_path: Union[Path, str, _OmitLine],
        env_overrides: Optional[Dict[str, str]] = None,
        extra_args: tuple = (),
        launch_prefix: tuple = (),
        startup_timeout: float = 10.0,
        log_name: str = "fcitx5.log",
        wait_for_exit: Optional[subprocess.Popen] = None,
    ) -> SekkaSession:
        proc, log_path = fcitx5_launcher(
            dict_path=dict_path,
            user_dict_path=user_dict_path,
            env_overrides=env_overrides,
            launch_prefix=launch_prefix,
            extra_args=extra_args,
            log_name=log_name,
            startup_timeout=startup_timeout,
        )

        if wait_for_exit is not None:
            wait_for_exit.wait(timeout=15.0)

        resolved_dict_path = dict_path if isinstance(dict_path, Path) else None
        return _attach_sekka_session(
            isolated_env, stack, proc, log_path, dict_path=resolved_dict_path
        )

    try:
        yield _factory
    finally:
        stack.close()


# --- flake のパッケージの E2E（M016 T004） ----------------------------------
#
# 上の既定の経路（`isolated_env`・`fcitx5_launcher`・`sekka_addon_fresh`）は
# `.sekka-prefix` を使う既存の E2E のためのもので、ここでは一切変えない。
# 以下は、T001・T002 の flake でビルドしたパッケージだけを読み込む隔離 fcitx5 を
# 起動するための別の経路（SYNTHESIS「flake のパッケージを使う E2E」の (1)〜(6)）。


@dataclasses.dataclass(frozen=True)
class NixPackages:
    """テストの中で `nix build` した store path の組。

    - `sekka`: `nix build ./fcitx5-sekka --override-input libsekka ./libsekka`
      の結果（`lib/fcitx5/sekka.so`・`share/fcitx5/...`・`master-dict.db`）
    - `fcitx5`: パッケージと同じ nixpkgs の fcitx5 本体
      （`nix build --inputs-from ./libsekka nixpkgs#fcitx5`）
    - `fcitx5_with_sekka`: `packages.x86_64-linux.fcitx5-with-sekka`（NixOS の
      `i18n.inputMethod.fcitx5.addons` と同じ wrapper）
    """

    sekka: Path
    fcitx5: Path
    fcitx5_with_sekka: Path

    @property
    def master_dict(self) -> Path:
        """パッケージに入っているマスター辞書。"""
        return self.sekka / "share" / "fcitx5" / "sekka" / "master-dict.db"


def _nix_build(args: List[str], what: str) -> Path:
    """リポジトリの根を cwd にして `nix build ... --print-out-paths` を走らせ、
    store path を1つ返す。

    `nix` が無い・ビルドが失敗した・出力が空のときは skip でなく失敗にする（N5）。
    時間がかかるのでタイムアウトは付けない（呼び出し側は session スコープで1回だけ）。
    作業ツリーは `path:` でなく git+file（`./libsekka`・`./fcitx5-sekka`）で読ませ、
    git が無視する `target/` を store にコピーしない。
    """
    nix_bin = shutil.which("nix")
    if nix_bin is None:
        pytest.fail(f"{what}: nix が PATH に見つからない（flake のパッケージの E2E には Nix が要る）")
    command = [nix_bin, "build", *args, "--no-link", "--print-out-paths"]
    result = subprocess.run(
        command, cwd=REPO_ROOT, capture_output=True, text=True
    )
    if result.returncode != 0:
        pytest.fail(
            f"{what}: nix build が失敗した（終了コード {result.returncode}）: {command}\n"
            f"stderr の末尾:\n" + "\n".join(result.stderr.splitlines()[-40:])
        )
    paths = [line.strip() for line in result.stdout.splitlines() if line.strip()]
    if len(paths) != 1:
        pytest.fail(
            f"{what}: nix build の --print-out-paths が store path を1つ返さなかった: {paths!r}"
        )
    out = Path(paths[0])
    if not out.is_dir() or not str(out).startswith("/nix/store/"):
        pytest.fail(f"{what}: nix build の出力が store のディレクトリでない: {out}")
    return out


@pytest.fixture(scope="session")
def nix_packages() -> NixPackages:
    """flake のパッケージと、同じ nixpkgs の fcitx5 をビルドする（session で1回）。

    鮮度は mtime でなく store path の同一性で担保する（store の mtime は常に 1 なので
    `sekka_addon_fresh` は使えない）。その場でビルドした store path だけを使う。
    root では走らせない: root では `access(W_OK)` が通り、store の辞書を「書き込み
    可能」として拒否しうる（evidence-pitfalls）。
    """
    if os.geteuid() == 0:
        pytest.fail(
            "flake のパッケージの E2E は一般ユーザーで走らせること"
            "（root では store の辞書が書き込み可能と見なされ拒否されうる）"
        )
    override = ["--override-input", "libsekka", "./libsekka", "--no-write-lock-file"]
    sekka = _nix_build(["./fcitx5-sekka", *override], "fcitx5-sekka のパッケージ")
    fcitx5 = _nix_build(
        ["--inputs-from", "./libsekka", "nixpkgs#fcitx5"], "同じ nixpkgs の fcitx5"
    )
    fcitx5_with_sekka = _nix_build(
        ["./fcitx5-sekka#fcitx5-with-sekka", *override], "fcitx5-with-sekka の wrapper"
    )
    for required in (
        sekka / "lib" / "fcitx5" / "sekka.so",
        sekka / "share" / "fcitx5" / "addon" / "sekka.conf",
        sekka / "share" / "fcitx5" / "inputmethod" / "sekka.conf",
        sekka / "share" / "fcitx5" / "sekka" / "master-dict.db",
        fcitx5 / "bin" / "fcitx5",
        fcitx5_with_sekka / "bin" / "fcitx5",
    ):
        assert required.exists(), f"パッケージに必要なファイルが無い: {required}"
    return NixPackages(sekka=sekka, fcitx5=fcitx5, fcitx5_with_sekka=fcitx5_with_sekka)


def _real_home_data_dirs() -> List[Path]:
    """実 HOME の `~/.local/share`（`os.environ` の HOME と passwd の HOME の両方）。"""
    homes = {os.environ.get("HOME", ""), pwd.getpwuid(os.getuid()).pw_dir}
    return [Path(home) / ".local" / "share" for home in homes if home]


def assert_nix_package_env(env: Dict[str, str], *, allowed: Dict[str, List[Path]]) -> None:
    """flake のパッケージの E2E の起動前の環境を検査する（E5）。

    - `assert_isolation_invariants`（D-46 の3条件）を通る
    - `LD_LIBRARY_PATH` がキーごと無い（RUNPATH より先に探され、`.sekka-prefix/lib`
      の libsekka が store の libsekka を黙って隠すため）
    - `FCITX_ADDON_DIRS`・`XDG_DATA_DIRS` は `allowed` に書いた値とちょうど同じ
      （キーを `allowed` に書かなければ、その変数は env に無いこと）。どの要素にも
      `.sekka-prefix` と実 HOME の `~/.local/share` が無い
    """
    assert_isolation_invariants(env)
    assert "LD_LIBRARY_PATH" not in env, (
        f"E5違反: LD_LIBRARY_PATH が残っている: {env['LD_LIBRARY_PATH']!r}"
    )
    real_data_dirs = _real_home_data_dirs()
    for name in ("FCITX_ADDON_DIRS", "XDG_DATA_DIRS"):
        if name not in allowed:
            assert name not in env, f"E5違反: {name} は設定しない約束なのに残っている: {env[name]!r}"
            continue
        entries = [Path(entry) for entry in env.get(name, "").split(":") if entry]
        assert entries == allowed[name], (
            f"E5違反: {name} がパッケージと同じ nixpkgs の fcitx5 のパスだけになっていない: "
            f"{env.get(name)!r}（期待 {allowed[name]!r}）"
        )
        for entry in entries:
            assert ".sekka-prefix" not in str(entry), f"E5違反: {name} に .sekka-prefix がある: {entry}"
            for data_dir in real_data_dirs:
                assert not (entry == data_dir or entry.is_relative_to(data_dir)), (
                    f"E5違反: {name} に実 HOME の ~/.local/share がある: {entry}"
                )


@pytest.fixture()
def nix_package_launcher(isolated_env, isolated_home, nix_packages):
    """flake のパッケージだけを読み込む隔離 fcitx5 を起動する（M016 T004）。

    `isolated_env`（自前の dbus-daemon・隔離 HOME/XDG・`DISPLAY` 等の unset）を
    土台にし、`.sekka-prefix` を指す3つの変数だけを差し替える。
    `fcitx5_launcher` と違って `sekka_addon_fresh` には依存しない（store の mtime は
    常に 1。鮮度は `nix_packages` がその場でビルドした store path で担保する）。

    呼び出し可能オブジェクトを yield する。キーワード引数 `via`:
    - `"package"`（既定）: 同じ nixpkgs の fcitx5 の `bin/fcitx5` を起動し、
      `FCITX_ADDON_DIRS` はパッケージの `lib/fcitx5` とその fcitx5 の `lib/fcitx5`
      だけ、`XDG_DATA_DIRS` はパッケージの `share` とその fcitx5 の `share` だけ
    - `"wrapper"`: `fcitx5-with-sekka` の wrapper の `bin/fcitx5` を起動し、
      `FCITX_ADDON_DIRS`・`XDG_DATA_DIRS` はキーごと消す（パッケージは環境変数で
      渡さず、wrapper が足す値だけで読み込ませる。NixOS の経路）
    どちらも `LD_LIBRARY_PATH` はキーごと消し、`sekka.conf` の `DictionaryPath` 行は
    `OMIT_LINE` で書かない（辞書は探索に任せる）。戻り値は `SekkaSession`。
    1テストにつき1回だけ呼べる。
    """
    stack = contextlib.ExitStack()
    called = False

    def _launch(*, via: str = "package") -> SekkaSession:
        nonlocal called
        assert not called, "nix_package_launcher は1テストにつき1回しか呼べません"
        called = True

        env = dict(isolated_env)
        env.pop("LD_LIBRARY_PATH", None)
        if via == "package":
            fcitx5_bin = nix_packages.fcitx5 / "bin" / "fcitx5"
            allowed = {
                "FCITX_ADDON_DIRS": [
                    nix_packages.sekka / "lib" / "fcitx5",
                    nix_packages.fcitx5 / "lib" / "fcitx5",
                ],
                "XDG_DATA_DIRS": [
                    nix_packages.sekka / "share",
                    nix_packages.fcitx5 / "share",
                ],
            }
            for name, entries in allowed.items():
                env[name] = ":".join(str(entry) for entry in entries)
        elif via == "wrapper":
            fcitx5_bin = nix_packages.fcitx5_with_sekka / "bin" / "fcitx5"
            allowed = {}
            env.pop("FCITX_ADDON_DIRS", None)
            env.pop("XDG_DATA_DIRS", None)
        else:
            raise ValueError(f"via は 'package' か 'wrapper': {via!r}")

        # 起動前に必ず検査する（D-46 と E5）。
        assert_nix_package_env(env, allowed=allowed)

        proc, log_path = _spawn_fcitx5(
            stack,
            env,
            isolated_home,
            dict_path=OMIT_LINE,
            fcitx5_bin=str(fcitx5_bin),
        )
        conf_text = (
            Path(env["XDG_CONFIG_HOME"]) / "fcitx5" / "conf" / "sekka.conf"
        ).read_text(encoding="utf-8")
        assert not any(
            line.startswith("DictionaryPath") for line in conf_text.splitlines()
        ), f"sekka.conf に DictionaryPath の行がある:\n{conf_text}"

        return _attach_sekka_session(isolated_env, stack, proc, log_path, dict_path=None)

    try:
        yield _launch
    finally:
        stack.close()
