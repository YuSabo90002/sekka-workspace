"""flake のパッケージだけを読み込む隔離 fcitx5 の E2E（M016 T004、SC3・E5）。

T001・T002 の flake（`libsekka/flake.nix`・`fcitx5-sekka/flake.nix`）でテストの中で
ビルドしたパッケージと、同じ nixpkgs の fcitx5 だけで隔離 fcitx5 を起動し、

    キー      InputContext1 のシグナル
    K a n j i UpdateFormattedPreedit("Kanji")
    Ctrl-J    UpdateFormattedPreedit("漢字")   ← CommitString は出ない
    Enter     CommitString("漢字")

になること、採用したマスター辞書がパッケージの `share/fcitx5/sekka/master-dict.db`
（realpath で同じ）であることを確かめる。起動前の環境に `.sekka-prefix` と実 HOME の
`~/.local/share` が無く、`LD_LIBRARY_PATH` が無いこと（E5）は `nix_package_launcher`
が起動前に検査する（`e2e/conftest.py` の `assert_nix_package_env`）。

Nix が無い環境（ルート CI の archlinux の `e2e` ジョブ）では `-m "not nixpkg"` で除く。
Nix が無い・ビルドに失敗した・root で走らせたときは skip でなく失敗になる（N5）。
"""

import os
import re
import time
from pathlib import Path

import pytest

from dbus_helpers import CONTROL, KEYSYM, assert_no_signal, drain_all, process_key, send_text

pytestmark = [pytest.mark.e2e, pytest.mark.nixpkg]

_LOADED_RE = re.compile(r"loaded the master dictionary: (\S.*)$")


def _採用した辞書(log_path: Path, timeout: float = 10.0) -> Path:
    """fcitx5 のログの `loaded the master dictionary: <path>`（`sekka.cpp` の
    `FCITX_INFO`）が現れるまで待ち、`<path>` を返す。現れなければ失敗にする。
    """
    deadline = time.monotonic() + timeout
    text = ""
    while time.monotonic() < deadline:
        if log_path.exists():
            text = log_path.read_text(encoding="utf-8", errors="replace")
            found = [m.group(1).strip() for m in map(_LOADED_RE.search, text.splitlines()) if m]
            if found:
                assert len(found) == 1, f"マスター辞書を2回以上読み込んだ: {found}"
                return Path(found[0])
        time.sleep(0.05)
    tail = "\n".join(text.splitlines()[-40:])
    pytest.fail(f"fcitx5 のログに 'loaded the master dictionary' が現れなかった。ログ末尾40行:\n{tail}")


def _漢字を変換して確定する(session) -> None:
    """`Kanji` + Ctrl-J → プリエディットが 漢字 → Enter で 漢字 が確定する。"""
    conn, addr, queue = session.conn, session.addr, session.queue

    assert all(send_text(conn, addr, "Kanji")), "Kanji の全キーが handled=True であるべき"
    step = drain_all(conn, queue, settle=0.1)
    assert step["UpdateFormattedPreedit"][-1].body[0] == [("Kanji", 0)]
    queue.clear()

    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step = drain_all(conn, queue, settle=0.1)
    assert step["UpdateFormattedPreedit"][-1].body[0] == [("漢字", 0)], (
        f"Ctrl-J の後のプリエディットが「漢字」でない: {step['UpdateFormattedPreedit'][-1].body[0]}"
    )
    assert "CommitString" not in step, "Ctrl-J で確定してはいけない（遅延コミット）"
    assert_no_signal(conn, queue, "CommitString")
    queue.clear()

    assert process_key(conn, addr, KEYSYM["Return"]) is True
    step = drain_all(conn, queue, settle=0.1)
    commits = [m.body for m in step.get("CommitString", [])]
    assert commits == [("漢字",)], f"Enter で「漢字」が1回だけ確定していない: {commits}"


def test_flakeのパッケージだけの隔離fcitx5でKanjiを漢字に変換して確定しパッケージの辞書を使う(
    nix_packages, nix_package_launcher
):
    session = nix_package_launcher(via="package")

    adopted = _採用した辞書(session.log_path)
    print(f"[nixpkg] 採用した辞書: {adopted} -> {os.path.realpath(adopted)}")
    assert os.path.realpath(adopted) == os.path.realpath(nix_packages.master_dict), (
        f"採用した辞書がパッケージの master-dict.db でない: {adopted}"
        f"（期待 {nix_packages.master_dict}）"
    )

    _漢字を変換して確定する(session)


def test_fcitx5_with_sekkaのwrapperだけで起動してもKanjiを漢字に変換して確定しパッケージの辞書を使う(
    nix_packages, nix_package_launcher
):
    # wrapper の中身の fcitx5 が、パッケージと同じ nixpkgs の fcitx5 であること。
    wrapped = nix_packages.fcitx5_with_sekka / "bin" / ".fcitx5-wrapped"
    assert os.path.realpath(wrapped) == os.path.realpath(nix_packages.fcitx5 / "bin" / "fcitx5"), (
        f"wrapper の fcitx5 がパッケージと同じ nixpkgs の fcitx5 でない: {os.path.realpath(wrapped)}"
    )

    session = nix_package_launcher(via="wrapper")

    adopted = _採用した辞書(session.log_path)
    print(f"[nixpkg] 採用した辞書: {adopted} -> {os.path.realpath(adopted)}")
    assert os.path.realpath(adopted) == os.path.realpath(nix_packages.master_dict), (
        f"採用した辞書がパッケージの master-dict.db でない: {adopted}"
        f"（期待 {nix_packages.master_dict}）"
    )

    _漢字を変換して確定する(session)
