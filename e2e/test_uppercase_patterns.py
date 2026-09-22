"""大文字規則4パターンのE2Eテストと、選び直しモードの群順序の性質テスト。

02-CONTEXT.md D-47の期待表どおり、合否判定は「アプリに実際に届いた文字列」＝
`CommitString`シグナルの中身で行う。遅延コミットではCtrl-J直後は
`UpdateFormattedPreedit`止まりで`CommitString`はまだ出ないため、続く1キー
（`d`）でコミットを発火させてから判定する。あわせてD-48（確定表示状態では
候補ウィンドウが出ない）とD-49（選び直しモードの群順序の性質）も固定する。

D-49のとおり、群順序テストは「第1候補が期待の語」「群順が崩れていない」まで
に留める。並びの規則そのものは`libsekka`の`cargo test`ゴールデンテストが
既に固定しているため、ここで全件をゴールデン固定すると辞書を差し替えるたびに
書き直しになる。
"""

import pytest

from dbus_helpers import (
    CONTROL,
    KEYSYM,
    assert_no_signal,
    candidates_from_client_side_ui,
    drain_all,
    drain_until,
    process_key,
    send_text,
)

# D-47の期待表（02-CONTEXT.md L89-98）:
# (入力ローマ字, Ctrl-J後のプリエディット, 続く1キーで届くCommitString, 規則名)
UPPERCASE_PATTERNS = [
    pytest.param("nihongo", "にほんご", "にほんご", id="全小文字_ひらがな"),
    pytest.param("Nihongo", "日本語", "日本語", id="先頭大文字_漢字"),
    pytest.param("kanJi", "感じ", "感じ", id="途中大文字_送り仮名付き"),
    pytest.param("OkonaU", "行う", "行う", id="末尾大文字_送り仮名付き"),
]


@pytest.mark.e2e
@pytest.mark.parametrize("romaji, expected_preedit, expected_commit", UPPERCASE_PATTERNS)
def test_大文字規則4パターンが遅延コミットで正しく確定する(
    sekka_session, romaji, expected_preedit, expected_commit
):
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    # Arrange/Act 1: ローマ字はプリエディットに溜める（D-02）。
    results = send_text(conn, addr, romaji)
    assert all(results), f"{romaji} の全キーが handled=True であるべき"

    # Act 2: Ctrl-Jで確定表示状態に入る。第1候補をpreeditに置くだけで
    # commitStringは呼ばない（D-47、遅延コミット）。
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True

    # Assert 1: Ctrl-J後のUpdateFormattedPreeditが期待の変換結果と一致する（D-47）。
    step2 = drain_all(conn, queue, settle=0.1)
    assert step2["UpdateFormattedPreedit"][-1].body[0] == [(expected_preedit, 0)], (
        f"{romaji}: Ctrl-J後のプリエディットが期待値と不一致"
    )

    # Assert 2: この時点でCommitStringは届かない（D-47の核心。遅延コミット）。
    assert_no_signal(conn, queue, "CommitString")

    # Assert 3: 確定表示状態では候補ウィンドウが出ない（D-48条件1）。
    candidates, _cursor = candidates_from_client_side_ui(step2["UpdateClientSideUI"][-1])
    assert candidates == [], f"{romaji}: 確定表示状態で候補が出ている: {candidates}"
    queue.clear()

    # Act 3: 次のキー（d）で初めてCommitStringが発火する（D-47の核心）。
    assert process_key(conn, addr, KEYSYM["d"]) is True

    # Assert 4: 合否はアプリに実際に届いた文字列（CommitString）で判定する
    # （D-47。preeditだけで判定すると`flush_last_commit`の抜けを見逃す）。
    step3 = drain_all(conn, queue, settle=0.1)
    assert step3["CommitString"][-1].body == (expected_commit,), (
        f"{romaji}: CommitStringの中身が期待値と不一致"
    )

    # Assert 5: DeleteSurroundingTextは1件も届かない（01.2 D-18で撤去済み。
    # 届いたら退行）。
    assert "DeleteSurroundingText" not in step3, (
        f"{romaji}: DeleteSurroundingTextが届いた（01.2 D-18への退行）"
    )


def _assert_group_order_intact(candidates: list, group_representatives: list) -> None:
    """`group_representatives`のうち候補列に実在する語の出現indexが昇順であることを
    確認する（D-49: 存在する群だけを抜き出し、その並びが崩れていないかを見る）。
    """
    present_indices = [
        candidates.index(word) for word in group_representatives if word in candidates
    ]
    assert present_indices == sorted(present_indices), (
        f"群順序が崩れている: candidates={candidates}, "
        f"期待する出現順={group_representatives}"
    )


@pytest.mark.e2e
def test_大文字ありの選び直しモードで候補の群順序が崩れていない(sekka_session):
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    # Arrange: Nihongoを確定表示状態まで進める（D-47）。
    assert all(send_text(conn, addr, "Nihongo"))
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    # Act: 確定表示状態から再Ctrl-Jで選び直しモードへ入る（D-06/D-09/D-49）。
    # begin_reselectは選択インデックスを進めない（本家sekka-rK-transと同じ、
    # libsekka/src/context.rs `begin_reselect`）ので、第1候補が選択されたまま
    # 候補一覧が届く。
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    sig = drain_until(conn, queue, "UpdateClientSideUI")
    candidates, _cursor = candidates_from_client_side_ui(sig)

    # Assert 1: 第1候補は期待の語（日本語）である（D-49）。
    assert candidates[0] == "日本語"

    # Assert 2: 群順序（漢字→ひらがな→カタカナ→全角英字→半角英字）が崩れていない
    # （libsekka/src/candidate.rs group_rankのKanjiConvert系の並び）。全件の
    # ゴールデン固定はしない（D-49）。
    _assert_group_order_intact(
        candidates,
        ["日本語", "にほんご", "ニホンゴ", "Ｎｉｈｏｎｇｏ", "Nihongo"],
    )


@pytest.mark.e2e
def test_全小文字の選び直しモードで候補の群順序が崩れていない(sekka_session):
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    # Arrange: nihongoを確定表示状態まで進める（D-47）。
    assert all(send_text(conn, addr, "nihongo"))
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    # Act: 確定表示状態から再Ctrl-Jで選び直しモードへ入る（D-06/D-09/D-49）。
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    sig = drain_until(conn, queue, "UpdateClientSideUI")
    candidates, _cursor = candidates_from_client_side_ui(sig)

    # Assert 1: 第1候補は期待の語（にほんご）である（D-49）。
    assert candidates[0] == "にほんご"

    # Assert 2: 群順序（ひらがな→カタカナ→英字→漢字）が崩れていない
    # （libsekka/src/candidate.rs group_rankのHiraganaOnly系の並び）。
    _assert_group_order_intact(
        candidates,
        ["にほんご", "ニホンゴ", "ｎｉｈｏｎｇｏ", "nihongo", "日本語"],
    )
