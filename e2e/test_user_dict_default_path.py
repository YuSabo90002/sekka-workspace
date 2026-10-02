"""TEST-02（D-136）のE2E。Phase 6 で `StandardPaths::userDirectory(PkgData)` に
揃えたユーザー辞書の既定パス（USER-01）が、実 fcitx5 で実際に機能し、学習が
SIGTERM 再起動をまたいで残ることを確かめる。

既存 E2E（`e2e/test_learning_persistence.py` 等）は `UserDictionaryPath` を常に
明示値で書くため、Phase 6 で `defaultUserDictionaryPath()` に置き換えた既定パスの
経路は実 fcitx5 ではまだ一度も通っていない（06-04 SUMMARY の申し送り）。この
ファイルはその穴を埋める。マスター辞書は明示パス（`learning_dict_db`）にし、
テストの主題をユーザー辞書1つに絞る（07-CONTEXT.md Claude's Discretion）。

製品側（`fcitx5-sekka/src` / `libsekka/src`）の不一致でテストが赤になった場合、
アプリ側のコードを直してテストを通してはならない。テストを skip / xfail /
record_only にして緑に見せてもならない。止めて gap として報告する。

## USER-02（`XDG_DATA_HOME` 未設定）をこのファイルで E2E にしない理由（D-137 [informational]）

- 隔離不変条件 D-46(2) は `XDG_DATA_HOME` が隔離 HOME 配下に設定されていることを
  要求する。そのため `XDG_DATA_HOME` を外した起動は `assert_isolation_invariants`
  が起動前に拒否し、隔離したまま未設定の状態を作れない。
- 未設定のとき v1.0 と同じパス（`$HOME/.local/share/fcitx5/sekka/user-dict.db`）に
  なることは、GTest の `SekkaUserDictPathTest.MatchesV1PathWhenXdgDataHomeIsUnset`
  （ローカルの `StandardPaths`）と
  `SekkaUserDictPathTest.GlobalInstanceMatchesV1PathWhenXdgDataHomeIsUnset`
  （`StandardPaths::global()` を1プロセスで使う）が担保する。
- このファイルの E2E は `XDG_DATA_HOME` が設定されている側（USER-01）を実 fcitx5
  で確かめる。
"""

from __future__ import annotations

from pathlib import Path

import pytest

from conftest import OMIT_LINE, _terminate_process
from test_dictionary_search import _process_environ
from test_learning_persistence import (
    _KANJI_ROMAJI,
    _KANJI_WORD,
    _ダンプする,
    _学習を1回記録する,
    _第1候補を読む,
)


@pytest.mark.e2e
@pytest.mark.ダンプ
def test_XDG_DATA_HOMEの既定パスにユーザー辞書が作られ学習がSIGTERM再起動後も保持される(
    sekka_restart_session_factory, sekka_dict_tool, learning_dict_db, isolated_home: Path, isolated_env
):
    """USER-01/TEST-02/D-136: `XDG_DATA_HOME` を隔離 HOME 配下の別名ディレクトリへ
    向け、`UserDictionaryPath` の行を書かずに起動すると、ユーザー辞書が
    `<alt>/fcitx5/sekka/user-dict.db` に作られる（既定の
    `<isolated_home>/.local/share/fcitx5/sekka/user-dict.db` にも、ハーネスの
    従来のフォールバック `<isolated_home>/.local/share/sekka/user-dict.db` にも
    作られない）。`Kanji` → `幹事` を3回学習して SIGTERM で終了させ、同じ設定で
    再起動すると `Kanji` の第1候補が `幹事` のまま。ダンプにも
    （かんじ, 幹事）の行が1行残る（値は最後に選んだ通し番号で1以上）。
    """
    alt = isolated_home / "xdg-data-home-alt"
    alt.mkdir()
    assert alt.is_relative_to(isolated_home)
    assert alt != Path(isolated_env["XDG_DATA_HOME"])

    overrides = {"XDG_DATA_HOME": str(alt)}
    expected = alt / "fcitx5" / "sekka" / "user-dict.db"
    default_path = isolated_home / ".local" / "share" / "fcitx5" / "sekka" / "user-dict.db"
    harness_fallback = isolated_home / ".local" / "share" / "sekka" / "user-dict.db"
    assert not expected.exists()
    assert not default_path.exists()
    assert not harness_fallback.exists()

    session1 = sekka_restart_session_factory(
        dict_path=learning_dict_db,
        user_dict_path=OMIT_LINE,
        env_overrides=overrides,
        log_name="fcitx5-xdg-user-dict-1.log",
    )

    actual_env1 = _process_environ(session1.proc.pid)
    assert actual_env1["XDG_DATA_HOME"] == str(alt), (
        f"1回目の起動プロセスのXDG_DATA_HOMEが別名ディレクトリでない: {actual_env1.get('XDG_DATA_HOME')!r}"
    )
    sekka_conf_path = Path(isolated_env["XDG_CONFIG_HOME"]) / "fcitx5" / "conf" / "sekka.conf"
    conf_lines = sekka_conf_path.read_text(encoding="utf-8").splitlines()
    assert not any(line.startswith("UserDictionaryPath=") for line in conf_lines), (
        f"sekka.confにUserDictionaryPathの行がある（行を省略していない）: {conf_lines}"
    )

    for _ in range(3):
        _学習を1回記録する(session1.conn, session1.addr, session1.queue, _KANJI_ROMAJI, _KANJI_WORD)

    _terminate_process(session1.proc, name="fcitx5-xdg-user-dict-1", log_path=session1.log_path)

    existing_user_dicts = list(isolated_home.rglob("user-dict.db"))
    assert expected.exists(), (
        f"別名ディレクトリにユーザー辞書が作られていない: {expected}。"
        f"isolated_home配下のuser-dict.db一覧: {existing_user_dicts}"
    )
    assert not default_path.exists(), (
        f"既定パスにユーザー辞書が作られている（別名ディレクトリへ向けたのに）: {default_path}。"
        f"isolated_home配下のuser-dict.db一覧: {existing_user_dicts}"
    )
    assert not harness_fallback.exists(), (
        f"ハーネスの従来フォールバックにユーザー辞書が作られている: {harness_fallback}。"
        f"isolated_home配下のuser-dict.db一覧: {existing_user_dicts}"
    )

    rows = _ダンプする(sekka_dict_tool, expected)
    kanji_rows = [row for row in rows if row[:2] == ("かんじ", "幹事")]
    assert len(kanji_rows) == 1 and kanji_rows[0][2] >= 1, (
        f"（かんじ, 幹事）の行がちょうど1行で値が1以上のはず。ダンプ全行:\n{rows}"
    )

    session2 = sekka_restart_session_factory(
        dict_path=learning_dict_db,
        user_dict_path=OMIT_LINE,
        env_overrides=overrides,
        log_name="fcitx5-xdg-user-dict-2.log",
    )
    actual_env2 = _process_environ(session2.proc.pid)
    assert actual_env2["XDG_DATA_HOME"] == str(alt), (
        f"2回目の起動プロセスのXDG_DATA_HOMEが別名ディレクトリでない: {actual_env2.get('XDG_DATA_HOME')!r}"
    )

    first_candidate, candidates = _第1候補を読む(session2.conn, session2.addr, session2.queue, _KANJI_ROMAJI)
    候補列表示 = ",".join(candidates[:6])
    assert first_candidate == _KANJI_WORD, (
        f"再起動後の第1候補が学習済みの{_KANJI_WORD}ではない: first_candidate="
        f"{first_candidate!r} 候補列={候補列表示}"
    )

    assert not default_path.exists(), "2回目の起動でも既定の場所にはユーザー辞書が作られないべき"
