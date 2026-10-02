"""再起動をまたいで学習（最後に選んだ語。v1.3 までは選んだ回数）が保持されるかを検証するE2E（FR-012/FR-013、
D-98/D-99/D-100/D-101）。

**D-98（保存タイミングは実測を見てから決める）:** 本ファイルのベースライン
テスト2本（`test_ベースライン_*`）は**実装前の状態**を測るためのものである。
`libsekka/` と `fcitx5-sekka/` は本プランで1行も変更していない
（`04-01-PLAN.md` の acceptance_criteria が `git diff` で機械的に固定する）。
したがってこの2本は「学習が残ったか否か」を assert しない——残っていても
残っていなくてもベースラインの実測として有効である。合否を決める SC3 の
テストは 04-04 が追加する。

**D-99（自動E2Eを本体とし、実GUI UATを1回加える）:** ここに書くのは自動E2E側
（`test_command` の3層目）。実Waylandでの目視UATは別途1回、実機で行う。

**D-100（gracefulは合否、SIGKILLは記録のみ）:** 本ファイルが扱うのは
`fcitx5 -r`（置き換え）とSIGTERM→終了待ち→再起動の2経路のみで、どちらも
graceful shutdown である。SIGKILL は別テスト（本フェーズの後続プラン）で
記録するだけで合否に含めない。

**SC2とSC3は別の主張である:** SC2（`user-dict.db`の中身に最後に選んだ通し番号が実際に
書かれているか）はファイルレベルの主張で、`sekka-dict-tool dump`（D-101。
04-03で追加）による検証を要する。SC3（再起動後も候補順に反映されるか）は
本ファイルが見る順序レベルの主張であり、両者は別の観測点である。片方だけで
もう片方を代替できない。

両テストとも `@pytest.mark.record_only`（D-87/D-100）を付ける。合否は
2つの起動プロセスがハーネスとして正しく動いたこと（学習の記録操作が
すべて成功したこと、2回目のプロセスが生きていること、再起動後の候補列が
取得できたこと）だけで判定し、`[D-98ベースライン]` の1行を実測結果として
print する。

**04-03（SC2をファイルの中身で検証する）:** `test_学習がユーザー辞書
ファイルの中身として残る` は上記ベースラインテストとは違い、`@pytest.mark.e2e`
のみで**合否に含まれる**。fcitx5を`_terminate_process`で完全終了させた**あとに**
`sekka-dict-tool dump`（D-101）で`user-dict.db`を直接開き、「読み→語→最後に選んだ通し番号」を
ファイルの中身として確認する。候補順による間接論法ではない。あわせて
D-33（送りあり`kanJi`の正しい記録形〈"かんj" → "感"〉）もダンプで直接確認する。
`test_fcitx5起動中のダンプはロック競合で失敗する`は`@pytest.mark.record_only`
（D-101の制約が診断可能な形で伝わることの確認であり、合否には含めない）。

**04-04（SC3の合否E2Eと D-98②の実装後の実測）:** `test_学習がSIGTERM再起動後も
保持される` / `test_学習がfcitx5_rによる置き換え後も保持される` の2本は
`@pytest.mark.e2e`のみで**合否に含まれる**。`SekkaEngine::save()`（D-98②:
`save()`フックのみ）が実装された状態で、再起動後の第1候補が学習済みの語の
ままであることを assert する。`test_SIGKILL後の学習の残存を記録する`は
`@pytest.mark.record_only`を付けた記録専用テストである。SIGKILLを合否に
含めると、sledの定期フラッシュ（`flush_every_ms`既定500ms）では原理的に
足りない（直近の書き込み窓は必ず消えうる）ため、実測を待たずにD-98の
①（確定ごとの同期flush）が確定してしまう。**測定結果が「消える」でも
それ自体は不合格ではない**——D-100は意図的にgracefulだけを合否線に置いて
おり、記録は次の判断材料であって不合格の根拠ではない。
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from conftest import _terminate_process
from dbus_helpers import (
    CONTROL,
    KEYSYM,
    candidates_from_client_side_ui,
    drain_all,
    drain_until,
    process_key,
    send_text,
)

_KANJI_ROMAJI = "Kanji"
_KANJI_WORD = "幹事"
_KANJI_OKURI_ROMAJI = "kanJi"
_KANJI_OKURI_WORD = "感じ"


def _学習を1回記録する(conn, addr, queue, romaji: str, 語: str) -> None:
    """指定ローマ字を入力し、候補列の中から `語` を選んで確定する（学習を
    1回記録する）。

    送信列: `send_text(romaji)` → Ctrl-J（確定表示状態）→ Ctrl-J（選び直し
    モード）→ `candidates_from_client_side_ui` で得た候補列の中から `語` の
    位置までCtrl-Jで進める（ループ上限は候補数）→ `KEYSYM["Return"]` で
    確定表示状態へ戻す → `KEYSYM["Escape"]` でコミットを発火させる。
    `Escape` は確定表示状態でコミット＋転送を行いプリエディットを空に戻す
    （`test_key_operations.py` の `NON_CHAR_KEYS` が固定している挙動）。
    """
    assert all(send_text(conn, addr, romaji)), f"{romaji} の全キーが handled=True であるべき"
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    sig = drain_until(conn, queue, "UpdateClientSideUI")
    candidates, cursor = candidates_from_client_side_ui(sig)
    queue.clear()

    assert 語 in candidates, f"{語} が候補列に無い: {candidates}"
    target_index = candidates.index(語)

    steps = 0
    while cursor != target_index and steps <= len(candidates):
        assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
        sig = drain_until(conn, queue, "UpdateClientSideUI")
        candidates, cursor = candidates_from_client_side_ui(sig)
        queue.clear()
        steps += 1
    assert cursor == target_index, (
        f"候補 {語}（index={target_index}）へ到達できなかった: cursor={cursor}, "
        f"candidates={candidates}"
    )

    assert process_key(conn, addr, KEYSYM["Return"], state=0) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    assert process_key(conn, addr, KEYSYM["Escape"], state=0) is True
    step = drain_all(conn, queue, settle=0.1)
    assert step["CommitString"][-1].body == (語,), (
        f"コミット文字列が {語} と不一致: {step.get('CommitString')}"
    )
    queue.clear()


def _第1候補を読む(conn, addr, queue, romaji: str) -> tuple[str, list[str]]:
    """指定ローマ字を変換し、第1候補文字列と候補列を読み取る。

    送信列: `send_text(romaji)` → Ctrl-J（確定表示状態。
    `UpdateFormattedPreedit` の第1候補文字列を取る）→ 再Ctrl-J（選び直し
    モード。候補列を取る）。**読み取りのあとは何もコミットしない**
    （余計な学習を足さないため）。
    """
    assert all(send_text(conn, addr, romaji)), f"{romaji} の全キーが handled=True であるべき"
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step = drain_all(conn, queue, settle=0.1)
    first_candidate = step["UpdateFormattedPreedit"][-1].body[0][0][0]
    queue.clear()

    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    sig = drain_until(conn, queue, "UpdateClientSideUI")
    candidates, _cursor = candidates_from_client_side_ui(sig)
    queue.clear()

    return first_candidate, candidates


def _ダンプする(tool_path: Path, user_dict_path: Path) -> list[tuple[str, str, int]]:
    """`sekka-dict-tool dump <user_dict_path>` を実行し、標準出力の各行を
    タブ区切り3列（読み・語・最後に選んだ通し番号。D-190。v1.3 までは選んだ回数）に
    分解して返す（D-101）。

    **呼び出し前提:** fcitx5がこの`user_dict_path`を開いていないこと。sledの
    単一プロセス排他ロック（非ブロッキング）が常時効いており、fcitx5が
    同じファイルを開いている間は必ずロック競合で失敗する
    （RESEARCH.md Pitfall 4）。呼び出し側は`_terminate_process`で
    fcitx5を完全終了させたあとに呼ぶこと。

    `check=True` なので非0終了は `CalledProcessError` としてそのまま伝播する
    （呼び出し側がロック競合を明示的に確認したい場合は`subprocess.run`を
    直接使う。`test_fcitx5起動中のダンプはロック競合で失敗する`を参照）。
    """
    result = subprocess.run(
        [str(tool_path), "dump", str(user_dict_path)],
        capture_output=True,
        text=True,
        check=True,
    )
    rows: list[tuple[str, str, int]] = []
    for line in result.stdout.splitlines():
        reading, word, last_selected = line.split("\t")
        rows.append((reading, word, int(last_selected)))
    return rows


@pytest.mark.e2e
@pytest.mark.ダンプ
def test_学習がユーザー辞書ファイルの中身として残る(
    sekka_restart_session_factory, sekka_dict_tool, learning_dict_db, isolated_home: Path
):
    """SC2をファイルの中身で検証する（D-101）。候補順による間接論法ではなく、
    fcitx5を完全終了させたあとの`user-dict.db`を`sekka-dict-tool dump`で直接
    開き、「読み→語→最後に選んだ通し番号」を確認する。あわせてD-33（送りあり`kanJi`の
    正しい記録形〈"かんj" → "感"〉）もダンプで直接確認する。

    fcitx5終了 → ダンプの順序を守らないと、sledの排他ロック（非ブロッキング）
    により必ずロック競合で失敗する（RESEARCH.md Pitfall 4 / D-101の制約）。
    """
    user_dict_path = isolated_home / ".local" / "share" / "sekka" / "user-dict-dump.db"

    session = sekka_restart_session_factory(
        dict_path=learning_dict_db,
        user_dict_path=user_dict_path,
        log_name="fcitx5-dump.log",
    )

    for _ in range(3):
        _学習を1回記録する(session.conn, session.addr, session.queue, _KANJI_ROMAJI, _KANJI_WORD)
    _学習を1回記録する(
        session.conn, session.addr, session.queue, _KANJI_OKURI_ROMAJI, _KANJI_OKURI_WORD
    )

    # fcitx5を完全終了させたあとでなければダンプは必ずロック競合で失敗する
    # （D-101の制約。RESEARCH.md Pitfall 4）。
    _terminate_process(session.proc, name="fcitx5-dump", log_path=session.log_path)

    rows = _ダンプする(sekka_dict_tool, user_dict_path)
    print(f"[D-101ダンプ] {rows}")

    # 通し番号は辞書全体で共有されるので、値の絶対値ではなく行の有無と大小で
    # 比べる（D-201）。
    kanji_rows = [row for row in rows if row[:2] == ("かんじ", "幹事")]
    okuri_rows = [row for row in rows if row[:2] == ("かんj", "感")]
    assert len(kanji_rows) == 1 and kanji_rows[0][2] >= 1, (
        f"（かんじ, 幹事）の行がちょうど1行で値が1以上のはず。ダンプ全行:\n{rows}"
    )
    assert len(okuri_rows) == 1 and okuri_rows[0][2] >= 1, (
        f"（かんj, 感）の行がちょうど1行で値が1以上のはず。ダンプ全行:\n{rows}"
    )
    assert okuri_rows[0][2] > kanji_rows[0][2], (
        f"感 は 幹事 の3回のあとに確定したので、感 の通し番号のほうが大きいはず（D-190）。"
        f"ダンプ全行:\n{rows}"
    )

    readings = {reading for reading, _word, _last_selected in rows}
    assert readings == {"かんじ", "かんj"}, (
        f"学習していない読みがダンプに混ざっている（D-40の疎オーバーレイ違反の疑い）。"
        f"ダンプ全行:\n{rows}"
    )


@pytest.mark.e2e
@pytest.mark.record_only
@pytest.mark.ダンプ
def test_fcitx5起動中のダンプはロック競合で失敗する(
    sekka_restart_session_factory, sekka_dict_tool, learning_dict_db, isolated_home: Path
):
    """fcitx5がユーザー辞書を開いている間にダンプすると、sledの単一プロセス
    排他ロック（非ブロッキング）で失敗し、標準エラーにfcitx5が使用中である
    可能性を示す補足メッセージが出ることを確認する（D-101）。

    合否（SC2/SC3）には含めない診断確認のみのテスト（`record_only`）。
    """
    user_dict_path = (
        isolated_home / ".local" / "share" / "sekka" / "user-dict-dump-locked.db"
    )

    session = sekka_restart_session_factory(
        dict_path=learning_dict_db,
        user_dict_path=user_dict_path,
        log_name="fcitx5-dump-locked.log",
    )
    _学習を1回記録する(session.conn, session.addr, session.queue, _KANJI_ROMAJI, _KANJI_WORD)

    # fcitx5を終了させずにダンプする（ロック競合を意図的に起こす）。
    result = subprocess.run(
        [str(sekka_dict_tool), "dump", str(user_dict_path)],
        capture_output=True,
        text=True,
    )

    assert result.returncode != 0, "fcitx5起動中のダンプは失敗するはず"
    assert "fcitx5" in result.stderr, (
        f"fcitx5使用中の可能性を示す補足メッセージが標準エラーに無い: {result.stderr}"
    )


@pytest.mark.e2e
@pytest.mark.record_only
def test_ベースライン_SIGTERM再起動後の学習の残存を記録する(
    sekka_restart_session_factory, learning_dict_db, isolated_home: Path
):
    user_dict_path = isolated_home / ".local" / "share" / "sekka" / "user-dict-restart.db"

    session1 = sekka_restart_session_factory(
        dict_path=learning_dict_db,
        user_dict_path=user_dict_path,
        log_name="fcitx5-1.log",
    )
    for _ in range(3):
        _学習を1回記録する(session1.conn, session1.addr, session1.queue, _KANJI_ROMAJI, _KANJI_WORD)

    _terminate_process(session1.proc, name="fcitx5-restart-1", log_path=session1.log_path)

    session2 = sekka_restart_session_factory(
        dict_path=learning_dict_db,
        user_dict_path=user_dict_path,
        log_name="fcitx5-2.log",
    )
    assert session2.proc.poll() is None, "再起動後のfcitx5プロセスが生きているべき"

    first_candidate, candidates = _第1候補を読む(
        session2.conn, session2.addr, session2.queue, _KANJI_ROMAJI
    )
    assert candidates, "再起動後の候補列が空であってはいけない"
    assert _KANJI_WORD in candidates, f"{_KANJI_WORD} が再起動後の候補列に無い: {candidates}"

    学習残存 = "あり" if first_candidate == _KANJI_WORD else "なし"
    候補列表示 = ",".join(candidates[:6])
    print(
        f"[D-98ベースライン] 経路=SIGTERM 再起動後の第1候補={first_candidate} "
        f"学習残存={学習残存} 候補列={候補列表示}"
    )


@pytest.mark.e2e
@pytest.mark.record_only
def test_ベースライン_fcitx5_rによる置き換え後の学習の残存を記録する(
    sekka_restart_session_factory, learning_dict_db, isolated_home: Path
):
    user_dict_path = isolated_home / ".local" / "share" / "sekka" / "user-dict-restart.db"

    session1 = sekka_restart_session_factory(
        dict_path=learning_dict_db,
        user_dict_path=user_dict_path,
        log_name="fcitx5-1.log",
    )
    for _ in range(3):
        _学習を1回記録する(session1.conn, session1.addr, session1.queue, _KANJI_ROMAJI, _KANJI_WORD)

    # 1回目のプロセスは明示的に終了させない。`-r` が自発的に終了させる経路を
    # 測る（RESEARCH.md「fcitx5のsave/unloadフック経路」節）。
    session2 = sekka_restart_session_factory(
        dict_path=learning_dict_db,
        user_dict_path=user_dict_path,
        extra_args=("-r",),
        log_name="fcitx5-2.log",
        wait_for_exit=session1.proc,
    )
    assert session2.proc.poll() is None, "置き換え後のfcitx5プロセスが生きているべき"

    first_candidate, candidates = _第1候補を読む(
        session2.conn, session2.addr, session2.queue, _KANJI_ROMAJI
    )
    assert candidates, "再起動後の候補列が空であってはいけない"
    assert _KANJI_WORD in candidates, f"{_KANJI_WORD} が再起動後の候補列に無い: {candidates}"

    学習残存 = "あり" if first_candidate == _KANJI_WORD else "なし"
    候補列表示 = ",".join(candidates[:6])
    print(
        f"[D-98ベースライン] 経路=replace 再起動後の第1候補={first_candidate} "
        f"学習残存={学習残存} 候補列={候補列表示}"
    )


@pytest.mark.e2e
def test_学習がSIGTERM再起動後も保持される(
    sekka_restart_session_factory, learning_dict_db, isolated_home: Path
):
    """SC3の合否E2E（SIGTERM経路）。`SekkaEngine::save()`（D-98②）実装後、
    SIGTERMで終了させて同じユーザー辞書パスで再起動したあとも、第1候補が
    学習済みの`幹事`のままであることを合否として assert する。
    """
    user_dict_path = isolated_home / ".local" / "share" / "sekka" / "user-dict-sc3-term.db"

    session1 = sekka_restart_session_factory(
        dict_path=learning_dict_db,
        user_dict_path=user_dict_path,
        log_name="fcitx5-sc3-term-1.log",
    )
    for _ in range(3):
        _学習を1回記録する(session1.conn, session1.addr, session1.queue, _KANJI_ROMAJI, _KANJI_WORD)

    _terminate_process(session1.proc, name="fcitx5-sc3-term-1", log_path=session1.log_path)

    session2 = sekka_restart_session_factory(
        dict_path=learning_dict_db,
        user_dict_path=user_dict_path,
        log_name="fcitx5-sc3-term-2.log",
    )
    assert session2.proc.poll() is None, "再起動後のfcitx5プロセスが生きているべき"

    first_candidate, candidates = _第1候補を読む(
        session2.conn, session2.addr, session2.queue, _KANJI_ROMAJI
    )
    候補列表示 = ",".join(candidates[:6])
    assert first_candidate == _KANJI_WORD, (
        f"再起動後の第1候補が学習済みの{_KANJI_WORD}ではない: first_candidate="
        f"{first_candidate!r} 候補列={候補列表示}"
    )


@pytest.mark.e2e
def test_学習がfcitx5_rによる置き換え後も保持される(
    sekka_restart_session_factory, learning_dict_db, isolated_home: Path
):
    """SC3の合否E2E（`fcitx5 -r`経路）。ROADMAP SC3が名指しする`fcitx5 -r`
    そのものの検証。1回目のプロセスは明示的に終了させず、`extra_args=("-r",)`
    かつ`wait_for_exit=session1.proc`で置き換えを起こす（旧プロセスの
    `~Instance()`完了を待ってから2回目のセッションを組み立てる。
    RESEARCH.md Pitfall 4）。
    """
    user_dict_path = isolated_home / ".local" / "share" / "sekka" / "user-dict-sc3-replace.db"

    session1 = sekka_restart_session_factory(
        dict_path=learning_dict_db,
        user_dict_path=user_dict_path,
        log_name="fcitx5-sc3-replace-1.log",
    )
    for _ in range(3):
        _学習を1回記録する(session1.conn, session1.addr, session1.queue, _KANJI_ROMAJI, _KANJI_WORD)

    # 1回目のプロセスは明示的に終了させない。`-r`が自発的に終了させる経路を
    # 測る（RESEARCH.md「fcitx5のsave/unloadフック経路」節）。
    session2 = sekka_restart_session_factory(
        dict_path=learning_dict_db,
        user_dict_path=user_dict_path,
        extra_args=("-r",),
        log_name="fcitx5-sc3-replace-2.log",
        wait_for_exit=session1.proc,
    )
    assert session2.proc.poll() is None, "置き換え後のfcitx5プロセスが生きているべき"

    first_candidate, candidates = _第1候補を読む(
        session2.conn, session2.addr, session2.queue, _KANJI_ROMAJI
    )
    候補列表示 = ",".join(candidates[:6])
    assert first_candidate == _KANJI_WORD, (
        f"再起動後の第1候補が学習済みの{_KANJI_WORD}ではない: first_candidate="
        f"{first_candidate!r} 候補列={候補列表示}"
    )


@pytest.mark.e2e
@pytest.mark.record_only
def test_SIGKILL後の学習の残存を記録する(
    sekka_restart_session_factory, learning_dict_db, isolated_home: Path
):
    """D-100: SIGKILL後の残存状況を記録するだけの記録専用テスト。合否には
    含めない（アサーションはハーネスの不変条件のみ）。sledの定期フラッシュ
    （`flush_every_ms`既定500ms）では原理的にSIGKILL直前の書き込み窓を
    保証できないため、残存の有無そのものはD-98の判断材料であって合否の
    根拠ではない。
    """
    user_dict_path = isolated_home / ".local" / "share" / "sekka" / "user-dict-sigkill.db"

    session1 = sekka_restart_session_factory(
        dict_path=learning_dict_db,
        user_dict_path=user_dict_path,
        log_name="fcitx5-sigkill-1.log",
    )
    for _ in range(3):
        _学習を1回記録する(session1.conn, session1.addr, session1.queue, _KANJI_ROMAJI, _KANJI_WORD)

    session1.proc.kill()
    session1.proc.wait(timeout=10)

    session2 = sekka_restart_session_factory(
        dict_path=learning_dict_db,
        user_dict_path=user_dict_path,
        log_name="fcitx5-sigkill-2.log",
    )
    assert session2.proc.poll() is None, "再起動後のfcitx5プロセスが生きているべき"

    first_candidate, candidates = _第1候補を読む(
        session2.conn, session2.addr, session2.queue, _KANJI_ROMAJI
    )
    assert candidates, "再起動後の候補列が空であってはいけない"

    学習残存 = "あり" if first_candidate == _KANJI_WORD else "なし"
    候補列表示 = ",".join(candidates[:6])
    print(
        f"[D-100 SIGKILL] 再起動後の第1候補={first_candidate} "
        f"学習残存={学習残存} 候補列={候補列表示}"
    )
