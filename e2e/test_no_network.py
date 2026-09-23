"""FR-010（libsekkaは変換処理をすべてローカルで完結し、外部サーバーへの
ネットワーク通信を行わない）を、静的監査と動的確認の二段で確認するE2E
（D-88、SC4）。

**D-88の4項:**
1. 動的確認は隔離fcitx5を `strace -f -e trace=socket,connect` の**配下で
   起動する**。`-p` によるアタッチは起動直後の通信を取りこぼすため使わない。
2. 合否はインターネットドメイン（`AF_INET` / `AF_INET6`）の `socket(2)` が
   一切現れないことで判定する。`AF_UNIX` はDBusとWaylandが常用するため
   合否判定から除外する（第1引数を見ずに `socket(` の存在だけで判定すると
   全件陽性になり、テストが何も言わなくなる）。
3. 静的監査は `cargo tree` でlibsekkaの依存グラフに通信クレートが無いことを
   確認する。
4. **対象外:** ビルド時のSKK-JISYO.L取得。FR-010が禁じているのは*変換中*の
   通信であり、ビルドマシン上の一度きりの取得ではない。切り分けの理由は
   `fcitx5-sekka/cmake/FetchSkkJisyo.cmake` 冒頭のコメントに既に書かれている。
   本ファイルはこの取得を違反として扱わず、対象外である旨をここに記すのみで
   assertは置かない。
"""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path
from typing import List, Set

import pytest

from dbus_helpers import (
    CONTROL,
    KEYSYM,
    drain_all,
    process_key,
    send_text,
)

REPO_ROOT = Path(__file__).resolve().parents[1]

#: 静的監査で検出する禁止クレート（代表であり網羅ではない。D-88 / Flagged
#: assumptions: リストに無い通信クレートが将来追加された場合、静的監査は
#: それを見逃す。動的確認（strace）が最後の砦である）。
_FORBIDDEN_CRATES: Set[str] = {
    # HTTPクライアント系
    "reqwest",
    "hyper",
    "ureq",
    "isahc",
    "curl",
    "attohttpc",
    "surf",
    # 非同期ネットワークランタイム系（本プロジェクトはtokioを直接にも間接にも
    # 使っていないため、素の"tokio"をリストに入れてよい。入っていたら
    # net featureの確認が必要になる、という意味で正しい警告になる）
    "tokio",
    "tokio-util",
    "async-std",
    "mio",
    "socket2",
    # TLS系
    "native-tls",
    "rustls",
    "openssl",
}

#: `cargo tree` の枝記号（罫線・パイプ・空白）を先頭から取り除く。
_TREE_PREFIX_RE = re.compile(r"^[\s│├└─]+")

#: strace `-f -o <file>` が各行に付けるPIDプレフィックス。実機観測
#: （strace 7.2、`-o` でファイル出力する構成）では `[pid NNNN] ` ではなく
#: 裸の `NNNN ` 形式だったため、両形式を許容する（Rule 1: CONTEXT.mdの
#: Claude's Discretionが仮定していた `[pid NNNN] ` 形式は本環境の実際の
#: 出力と食い違っていた）。
_PID_PREFIX_RE = re.compile(r"^(?:\[pid\s+\d+\]|\d+)\s+")

#: `socket(` 行の第1引数（アドレスファミリのトークン）を取り出す。
_SOCKET_ARG_RE = re.compile(r"^socket\(\s*([A-Za-z0-9_]+)")

#: `connect(` 行のうちインターネットドメインを示す `sa_family=` を検出する。
#: `AF_INET6?` の `?` により `AF_INET` と `AF_INET6` の両方に一致し、末尾の
#: `\b` により `AF_INET` が `AF_INET6` の部分文字列として誤って単独一致する
#: ことはない（strace出力では常に非単語文字が続くため境界は必ず成立する）。
_CONNECT_FAMILY_RE = re.compile(r"sa_family=(AF_INET6?)\b")

_INTERNET_FAMILIES = ("AF_INET", "AF_INET6")


def _dependency_names_from_cargo_tree(output: str) -> Set[str]:
    """`cargo tree --edges normal` の各行から、先頭の枝記号を除いた最初の
    トークン（依存クレート名。バージョンは含まない）の集合を作る。

    判定を「行頭の依存名としての一致」にする理由: 部分文字列一致にすると
    `serde_json` が `serde` を含むといった偽陽性を招く。
    """
    names: Set[str] = set()
    for line in output.splitlines():
        stripped = _TREE_PREFIX_RE.sub("", line)
        if not stripped:
            continue
        token = stripped.split()[0]
        names.add(token)
    return names


def test_libsekkaの依存にネットワーク通信クレートが無い():
    """静的監査。fcitx5を起動しないため数秒で終わる（`e2e` マーカーの対象外）。"""
    result = subprocess.run(
        ["cargo", "tree", "--edges", "normal"],
        cwd=REPO_ROOT / "libsekka",
        check=True,
        capture_output=True,
        text=True,
    )

    dependency_names = _dependency_names_from_cargo_tree(result.stdout)

    # パースが壊れて空集合になったまま静かに緑になることを防ぐ下限assert。
    assert len(dependency_names) >= 6, (
        "cargo tree の出力を解析できていません（依存クレート数が想定を下回る）: "
        f"{sorted(dependency_names)}\n{result.stdout}"
    )
    print(f"[静的監査] 走査した依存クレート総数: {len(dependency_names)}")

    detected = dependency_names & _FORBIDDEN_CRATES
    if detected:
        offending_lines = [
            line
            for line in result.stdout.splitlines()
            if any(
                _TREE_PREFIX_RE.sub("", line).split()[:1] == [name]
                for name in detected
            )
        ]
        pytest.fail(
            "libsekkaの依存グラフに通信クレートが検出されました: "
            f"{sorted(detected)}\n該当行:\n" + "\n".join(offending_lines)
        )


def _parse_strace_log(log_text: str) -> tuple[List[str], List[str], List[str]]:
    """strace ログをパースする。戻り値は
    (すべてのsocket(行, インターネットドメインのsocket(行, インターネット
    ドメインのconnect(行) の3組。

    strace `-f -o` が付けるPIDプレフィックス（`[pid NNNN] ` または裸の
    `NNNN `）を除去してから判定する。
    """
    all_socket_lines: List[str] = []
    internet_socket_lines: List[str] = []
    internet_connect_lines: List[str] = []

    for raw_line in log_text.splitlines():
        line = _PID_PREFIX_RE.sub("", raw_line).strip()
        if line.startswith("socket("):
            all_socket_lines.append(raw_line)
            match = _SOCKET_ARG_RE.match(line)
            if match and match.group(1) in _INTERNET_FAMILIES:
                internet_socket_lines.append(raw_line)
        elif line.startswith("connect("):
            if _CONNECT_FAMILY_RE.search(line):
                internet_connect_lines.append(raw_line)

    return all_socket_lines, internet_socket_lines, internet_connect_lines


@pytest.mark.e2e
@pytest.mark.fulldict
@pytest.mark.slow
def test_変換処理中にインターネットドメインのソケットが開かれない(
    sekka_session_factory, fulldict_db, tmp_path: Path
):
    """動的確認。隔離fcitx5をstrace配下から起動し、フル辞書での変換を一通り
    行ったあとのstraceログにインターネットドメインのソケット生成が無いことを
    確認する。`strace` がPATHに無い環境ではskipする（静的監査は常に走る）。
    """
    strace_bin = shutil.which("strace")
    if strace_bin is None:
        pytest.skip("strace が PATH に無いため動的確認を skip した")

    log_path = tmp_path / "strace.log"

    session = sekka_session_factory(
        dict_path=fulldict_db,
        launch_prefix=[
            strace_bin,
            "-f",
            "-e",
            "trace=socket,connect",
            "-o",
            str(log_path),
        ],
        startup_timeout=30.0,
    )
    conn, addr, queue = session.conn, session.addr, session.queue

    # フル辞書での変換を一通り行う（あいまい検索が最も重く働く経路も含める）。
    assert all(send_text(conn, addr, "Nihongo"))
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step = drain_all(conn, queue, settle=0.1)
    assert step["UpdateFormattedPreedit"][-1].body[0] == [("日本語", 0)]
    queue.clear()
    assert process_key(conn, addr, KEYSYM["d"]) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    assert all(send_text(conn, addr, "Kanji"))
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()
    assert process_key(conn, addr, KEYSYM["d"]) is True
    drain_all(conn, queue, settle=0.1)

    # strace は追跡対象の終了時にバッファを書き出すため、ログを読む前に
    # fcitx5を明示的に終了させる（fixtureのteardownはテスト本体の後に走る
    # ため、ここで待たないと取りこぼす）。`session.proc` はstrace自身の
    # プロセスであり、SIGTERM直後にはトレース対象（fcitx5）の終了処理が
    # 間に合わず10秒以内に終わらないことがあるため、terminate()→wait()→
    # kill()→wait()の順で確実に待つ（conftest.pyの_terminate_processと
    # 同じ形）。
    session.proc.terminate()
    try:
        session.proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        session.proc.kill()
        session.proc.wait()

    log_text = log_path.read_text(errors="replace")
    all_socket_lines, internet_socket_lines, internet_connect_lines = _parse_strace_log(
        log_text
    )

    # 観測が成立していることを先に確認する。DBusとWaylandが必ずUnixドメインの
    # socket(を開くため、1件も無いのは「通信していない」ではなく
    # 「観測できていない」である。
    if not all_socket_lines:
        pytest.fail(
            "strace ログに socket(2) が1件も無い。strace が追跡できていない"
            f"可能性がある。ログパス: {log_path}"
        )

    print(
        f"[動的確認] socket(行総数: {len(all_socket_lines)} / "
        f"インターネットドメイン: {len(internet_socket_lines)}"
    )

    assert not internet_socket_lines, (
        "インターネットドメインのsocket(2)が検出されました:\n"
        + "\n".join(internet_socket_lines)
    )
    assert not internet_connect_lines, (
        "インターネットドメインのconnect(2)が検出されました:\n"
        + "\n".join(internet_connect_lines)
    )


# --- D-88の4項: ビルド時のSKK-JISYO.L取得は対象外 ---------------------------
#
# FR-010が禁じているのは*変換処理中*の通信であり、ビルドマシン上で
# `-DSEKKA_BUILD_DICT=ON` を明示したときに一度だけ走るCMake構成時の取得は
# 対象外である（fcitx5-sekka/cmake/FetchSkkJisyo.cmake 冒頭コメント参照）。
# 対象外のためassertは置かない。
