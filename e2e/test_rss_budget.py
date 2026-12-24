"""憲章 原則 IV の RSS 上限を、隔離 fcitx5 の実測で裏づける記録専用テスト（SC6）。

指標は「Sekka 有りと無しの、隔離 fcitx5 の VmRSS の差」。Sekka を有効にした
fcitx5 の VmRSS には fcitx5 本体・keyboard・dbus 系アドオンの分も入るので、
同じ隔離条件で Sekka だけを外した fcitx5（`enable_addons=("keyboard","dbus",
"dbusfrontend")`）を基準にし、その差を Sekka の増分とみなす（SYNTHESIS の
決定「RSS の計測方法」、User ruling D2 (b)）。

測る時点は次のとおり。
- Sekka 無し: FocusIn の後。
- Sekka＋フル辞書: FocusIn の後、最初の Ctrl-J の後、20語×3周の変換の後。
  最後の時点を「フル辞書の定常状態」とし、差はこの時点の VmRSS から取る。

各時点で `/proc/<pid>/status` の VmRSS・VmHWM・RssAnon・RssFile と、
`/proc/<pid>/smaps` の mapping ごとの Rss（libsekka.so・sekka.so・辞書）を
`[RSS]` で始まる行に出す。Private_Dirty は使わない。生成した直後の辞書
ファイルはページキャッシュ上で dirty のままなので、mmap した分が
Private_Dirty に見えてしまう（evidence-stack.md）。辞書の分は読み取り専用の
file-backed mapping なので、メモリが足りなくなれば OS が回収できる。

合否には含めない（`record_only`）。上限の値は利用者の裁定で憲章に書くもので、
テストの assert にはしない。assert するのは計測が成り立ったこと（pid が
読めた、各時点の値が出た）だけ。

隔離: fcitx5 は `e2e/conftest.py` の `sekka_session_factory` が起動したものだけを
測る（自前 dbus-daemon、専用 HOME/XDG）。実デスクトップの fcitx5 の pid は探さず、
`dbus-run-session` も使わず、`~/.config/fcitx5` にも書かない（N11）。

`sekka_session_factory` は1テストにつき1回しか呼べないので、Sekka 無しの値を
先のテストで測ってモジュール内に残し、後のテストで差を出す。pytest は定義順に
走らせるので、このファイルを単独で走らせれば両方がそろう。
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from dbus_helpers import KEYSYM, drain_all, measure_ctrl_j_latency, process_key, send_text

#: 時間・メモリを測るので、ほかのテストと並列に走らせない（pytest.ini の serial）。
pytestmark = pytest.mark.serial

#: 変換させる20語。読みの長さ・送り仮名の有無・あいまい検索の当たり方が
#: ばらけるように選ぶ（辞書の広い範囲のページに触れさせるため）。
WORDS = [
    "Nihongo", "Kanji", "Nihogno", "Konnitiha", "OkonaU",
    "Henkan", "Tokyo", "Gakkou", "Sensei", "Denwa",
    "Shinbun", "Kaisha", "Benkyou", "Ryokou", "Atarashii",
    "Utsukushii", "Kyou", "Ashita", "Kinou", "Jikan",
]

#: 定常状態とみなすまでの周回数（20語×3周）。
STEADY_ROUNDS = 3

#: Sekka を外した基準の fcitx5 で有効にするアドオン。
BASELINE_ADDONS = ("keyboard", "dbus", "dbusfrontend")

STATUS_KEYS = ("VmRSS", "VmHWM", "RssAnon", "RssFile")

#: Sekka 無しで測った値（kB）。後のテストが差を出すのに使う。
_baseline: dict[str, int] = {}


def _read_status(pid: int) -> dict[str, int]:
    """`/proc/<pid>/status` から STATUS_KEYS の値（kB）を読む。"""
    text = Path(f"/proc/{pid}/status").read_text(encoding="utf-8")
    values: dict[str, int] = {}
    for key in STATUS_KEYS:
        match = re.search(rf"^{key}:\s+(\d+)\s+kB", text, re.MULTILINE)
        assert match is not None, f"/proc/{pid}/status に {key} が無い"
        values[key] = int(match.group(1))
    return values


def _read_mappings(pid: int, dict_path: Path | None) -> dict[str, int]:
    """`/proc/<pid>/smaps` の Rss（kB）を libsekka.so・sekka.so・辞書・その他に
    振り分けて合計する。"""
    totals = {"libsekka.so": 0, "sekka.so": 0, "辞書": 0, "その他": 0}
    dict_str = str(dict_path) if dict_path is not None else None
    current = ""
    for line in Path(f"/proc/{pid}/smaps").read_text(encoding="utf-8").splitlines():
        if re.match(r"^[0-9a-f]+-[0-9a-f]+ ", line):
            parts = line.split(maxsplit=5)
            current = parts[5].strip() if len(parts) == 6 else ""
            continue
        if not line.startswith("Rss:"):
            continue
        rss = int(line.split()[1])
        name = Path(current).name if current.startswith("/") else ""
        if name.startswith("libsekka.so"):
            totals["libsekka.so"] += rss
        elif current.endswith("/fcitx5/sekka.so"):
            totals["sekka.so"] += rss
        elif dict_str is not None and current == dict_str:
            totals["辞書"] += rss
        else:
            totals["その他"] += rss
    return totals


def _report(label: str, pid: int, dict_path: Path | None) -> dict[str, int]:
    """時点 `label` の値を `[RSS]` の行に出し、status の値を返す。"""
    status = _read_status(pid)
    mappings = _read_mappings(pid, dict_path)
    status_text = " ".join(f"{k}={v}kB" for k, v in status.items())
    mapping_text = " ".join(f"{k}={v}kB" for k, v in mappings.items())
    print(f"\n[RSS] {label} {status_text}")
    print(f"[RSS] {label} 内訳 {mapping_text}")
    return status


def _convert(session, word: str) -> None:
    """`word` を打って Ctrl-J で変換し、次の打鍵で確定してから消す。"""
    conn, addr, queue = session.conn, session.addr, session.queue
    assert all(send_text(conn, addr, word)), f"{word} の入力が失敗した"
    drain_all(conn, queue, settle=0.05)
    queue.clear()
    measure_ctrl_j_latency(conn, addr, queue)
    drain_all(conn, queue, settle=0.05)
    queue.clear()
    # 次の文字で確定させ、その1文字を BackSpace で消して空の状態へ戻す。
    process_key(conn, addr, KEYSYM["d"])
    drain_all(conn, queue, settle=0.05)
    queue.clear()
    process_key(conn, addr, KEYSYM["BackSpace"])
    drain_all(conn, queue, settle=0.05)
    queue.clear()


@pytest.mark.e2e
@pytest.mark.record_only
def test_Sekka無しの隔離fcitx5のRSSを測る(sekka_session_factory, mini_dict_db):
    # dict_path は必須引数なので渡すが、sekka を有効にしないので読まれない。
    session = sekka_session_factory(dict_path=mini_dict_db, enable_addons=BASELINE_ADDONS)
    assert session.proc is not None and session.proc.pid > 0, "fcitx5 の pid が読めない"
    drain_all(session.conn, session.queue, settle=0.5)

    status = _report("Sekka無し/FocusIn後", session.proc.pid, None)
    _baseline.update(status)


@pytest.mark.e2e
@pytest.mark.fulldict
@pytest.mark.record_only
def test_Sekkaとフル辞書の隔離fcitx5のRSSとSekka無しとの差を測る(
    sekka_session_factory, fulldict_db
):
    session = sekka_session_factory(dict_path=fulldict_db)
    assert session.proc is not None and session.proc.pid > 0, "fcitx5 の pid が読めない"
    pid = session.proc.pid
    drain_all(session.conn, session.queue, settle=0.5)

    _report("Sekka+フル辞書/FocusIn後", pid, fulldict_db)

    _convert(session, WORDS[0])
    _report("Sekka+フル辞書/最初のCtrl-J後", pid, fulldict_db)

    for _ in range(STEADY_ROUNDS):
        for word in WORDS:
            _convert(session, word)
    steady = _report(
        f"Sekka+フル辞書/{len(WORDS)}語x{STEADY_ROUNDS}周後（定常）", pid, fulldict_db
    )

    assert "VmRSS" in _baseline, (
        "Sekka 無しの値が無い。このファイルを単独で（定義順に）走らせること"
    )
    diff_kb = steady["VmRSS"] - _baseline["VmRSS"]
    print(
        f"[RSS] 差（定常のVmRSS − Sekka無しのVmRSS）= {steady['VmRSS']}kB − "
        f"{_baseline['VmRSS']}kB = {diff_kb}kB（{diff_kb / 1000:.1f}MB）"
    )
