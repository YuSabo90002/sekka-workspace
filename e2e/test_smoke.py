"""E2E ハーネスのトレーサ: `Nihongo` + Ctrl-J + `d` の1本だけを末端まで通す。

この1本が通れば、隔離・辞書・プロファイル・capability・シグナル捕捉の
すべてが噛み合っていることが証明される（02-03-PLAN.md Objective）。
シグナル列の期待値は 02-CONTEXT.md D-47 の期待表そのもの:

    キー           libsekka の状態          InputContext1 のシグナル
    N i h o n g o  ローマ字入力中            UpdateFormattedPreedit("Nihongo")
    Ctrl-J         確定表示状態              UpdateFormattedPreedit("日本語")   ← CommitStringは出ない
    d              コミット → 新ローマ字入力  CommitString("日本語") + UpdateFormattedPreedit("d")
"""

import pytest

from dbus_helpers import (
    CONTROL,
    KEYSYM,
    assert_no_signal,
    candidates_from_client_side_ui,
    drain_all,
    process_key,
    send_text,
)


@pytest.mark.e2e
def test_先頭大文字の日本語入力が遅延コミットでCommitStringに届く(sekka_session):
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    # Act 1: ローマ字はプリエディットに溜める（D-02）。先頭大文字は漢字変換
    # 対象（SC-002パターン1）。
    results = send_text(conn, addr, "Nihongo")
    assert all(results), "Nihongo の全キーが handled=True であるべき"

    # Assert 1: プリエディットの最終状態が Nihongo であること（D-47）。
    step1 = drain_all(conn, queue, settle=0.1)
    assert step1["UpdateFormattedPreedit"][-1].body[0] == [("Nihongo", 0)]
    queue.clear()

    # Act 2: Ctrl-J で確定表示状態に入る。第1候補を preedit に置くだけで
    # commitString は呼ばない（D-47、遅延コミット）。
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True

    # Assert 2: UpdateFormattedPreedit が「日本語」になる（D-47の核心その1）。
    step2 = drain_all(conn, queue, settle=0.1)
    assert step2["UpdateFormattedPreedit"][-1].body[0] == [("日本語", 0)]

    # Assert 2b: Ctrl-J 直後に CommitString はまだ出ない（D-47の核心その2。
    # 遅延コミット）。
    assert_no_signal(conn, queue, "CommitString")

    # Assert 3: 確定表示状態では候補ウィンドウが出ない（D-48条件1）。
    candidates, _cursor = candidates_from_client_side_ui(step2["UpdateClientSideUI"][-1])
    assert candidates == []
    queue.clear()

    # Act 3: 次のキー（d）で初めて CommitString が発火する（D-47の核心その3）。
    assert process_key(conn, addr, KEYSYM["d"]) is True

    # Assert 4: 合否はアプリに実際に届いた文字列（CommitString）で判定する
    # （D-47。preeditだけで判定すると flush_last_commit の抜けを見逃す）。
    step3 = drain_all(conn, queue, settle=0.1)
    assert step3["CommitString"][-1].body == ("日本語",)

    # Assert 4b: 文字キーは転送されず、新しいローマ字入力の1文字目として
    # dがpreeditに残る（D-12/01.3の分類）。
    assert step3["UpdateFormattedPreedit"][-1].body[0] == [("d", 0)]

    # Assert 5: DeleteSurroundingText は1件も届かない（01.2 D-18で撤去済み。
    # 届いたら退行）。
    assert "DeleteSurroundingText" not in step3
