"""FR-006（fcitx5標準APIを通じてUI表示する）の自動で固められる範囲を固める。

D-117のとおり、既存E2Eは`--enable=sekka,keyboard,dbus,dbusfrontend --disable=all`
（classicuiを積まない）で起動するため、候補ウィンドウの見た目・テーマ追従は
headlessでは観測できない。**このファイルが固めるのは「プリエディット・候補列・
確定がfcitx5標準の`InputContext1`シグナル（`UpdateFormattedPreedit` /
`UpdateClientSideUI` / `CommitString`）だけで届いていること」までである。**
テーマ追従・見た目・候補のマウスクリック確定の操作感は、実Waylandの目視UAT
（05-06）の担当であり、ここでは検証しない。

すべてのテストに`@pytest.mark.e2e`と`@pytest.mark.slow`を付け、
`mini_dict_db` + `sekka_session_factory`を1テスト1回だけ使う。DBusとの通信は
`e2e/dbus_helpers.py`の既存ヘルパーだけを使い、新しい待受方式は自作しない
（RESEARCH.mdのフェーズ固有ノートが定める「D-Busと話す唯一の経路」）。
"""

from __future__ import annotations

import pytest

from dbus_helpers import (
    CONTROL,
    KEYSYM,
    candidates_from_client_side_ui,
    drain_all,
    process_key,
    send_text,
)


@pytest.mark.e2e
@pytest.mark.slow
def test_プリエディットと候補列が標準シグナルだけで届く(mini_dict_db, sekka_session_factory):
    """変換→選び直し→確定表示状態への復帰→確定、という一連を通して、
    届いたシグナルのmember集合がfcitx5標準の4種の部分集合であることを
    assertする。Sekka固有の通知経路が無いことの、外から観測できる形での
    主張である（FR-006）。
    """
    session = sekka_session_factory(dict_path=mini_dict_db)
    conn, addr, queue = session.conn, session.addr, session.queue

    assert all(send_text(conn, addr, "Nihongo")), "Nihongoの全キーがhandled=Trueであるはず"
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True

    step1 = drain_all(conn, queue, settle=0.1)
    assert step1["UpdateFormattedPreedit"][-1].body[0] == [("日本語", 0)], (
        f"トリガー直後のプリエディットが日本語になっていない（実測: {step1['UpdateFormattedPreedit'][-1].body[0]}）"
    )

    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step2 = drain_all(conn, queue, settle=0.1)
    candidates, cursor = candidates_from_client_side_ui(step2["UpdateClientSideUI"][-1])
    assert len(candidates) >= 2, f"選び直し中の候補が2件未満（実測: {candidates}）"
    assert cursor == 0, f"選び直し入場直後のカーソルが0でない（実測: {cursor}）"

    assert process_key(conn, addr, KEYSYM["Return"]) is True
    step3 = drain_all(conn, queue, settle=0.1)
    assert "CommitString" not in step3, "確定表示状態に戻っただけでCommitStringが出てはいけない（D-47）"

    assert process_key(conn, addr, KEYSYM["d"]) is True
    step4 = drain_all(conn, queue, settle=0.1)
    assert step4["CommitString"][-1].body == ("日本語",), (
        f"確定でCommitStringの中身が日本語になっていない（実測: {step4.get('CommitString')}）"
    )

    # FR-006の核心: 一連で観測されたシグナルmemberの集合がfcitx5標準の
    # 範囲に収まっている（Sekkaが独自の通知経路を作っていない）。
    all_signals = drain_all(conn, queue, settle=0.1)
    observed_members = set(all_signals.keys())
    allowed_members = {
        "UpdateFormattedPreedit",
        "UpdateClientSideUI",
        "CommitString",
        "ForwardKey",
    }
    assert observed_members <= allowed_members, (
        f"標準シグナル以外のmemberが混じっている（実測: {observed_members - allowed_members}）"
    )


@pytest.mark.e2e
@pytest.mark.slow
def test_候補のラベルがすべて空文字列である(mini_dict_db, sekka_session_factory):
    """D-115の外部観測。本家doc「その他 現在表示されている候補で確定・終了し、
    継続して文字入力を行えます」のとおり番号選択は本家に存在しないため、
    候補ラベルは空文字列でなければならない（存在しない操作をUIが示唆しない）。
    """
    session = sekka_session_factory(dict_path=mini_dict_db)
    conn, addr, queue = session.conn, session.addr, session.queue

    assert all(send_text(conn, addr, "Nihongo")), "Nihongoの全キーがhandled=Trueであるはず"
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step = drain_all(conn, queue, settle=0.1)
    sig = step["UpdateClientSideUI"][-1]

    # candidates_from_client_side_ui()はlabelを捨ててtextだけ返すため、
    # ラベルの検証にはボディを直接読む必要がある
    # （ボディ型 "a(si)ia(si)a(si)a(ss)iibb"、body[4]がcandidatesの(label,text)列）。
    raw_candidates = sig.body[4]
    assert len(raw_candidates) >= 2, f"候補が2件未満（実測: {raw_candidates}）"
    assert all(label == "" for label, _text in raw_candidates), (
        f"番号選択が実装されていないのに番号ラベルが残っている（実測: {raw_candidates}）"
    )


@pytest.mark.e2e
@pytest.mark.slow
def test_候補ウィンドウのレイアウトヒントがVerticalである(mini_dict_db, sekka_session_factory):
    """CandidateLayoutHint { NotSet, Vertical, Horizontal } = 0/1/2
    （5.1.16 candidatelist.h:33）。現状`layoutHint()`はVertical固定であり、
    ページング（1ページ10件固定）とレイアウトの見直しはDeferredのまま残る。
    このテストは「固定であること」を記録として固定し、将来変える判断が
    入ったときにここが落ちて気づける形にする。
    """
    session = sekka_session_factory(dict_path=mini_dict_db)
    conn, addr, queue = session.conn, session.addr, session.queue

    assert all(send_text(conn, addr, "Nihongo")), "Nihongoの全キーがhandled=Trueであるはず"
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step = drain_all(conn, queue, settle=0.1)
    sig = step["UpdateClientSideUI"][-1]

    assert sig.body[6] == 1, f"layoutHintがVertical(1)になっていない（実測: {sig.body[6]}）"


@pytest.mark.e2e
@pytest.mark.slow
def test_選び直し中の数字キーは番号選択ではなく確定して数字を入力する(
    mini_dict_db, sekka_session_factory
):
    """D-115/D-12/D-13。既存`e2e/test_key_operations.py`の
    `test_選び直しモードでその他のキーは選択中の候補を確定してから新しい入力になる`
    は「その他のキー」の例に文字キー`d`を使っているが、数字キーそのものは
    使っていない。ここでは数字キー`2`を使い、「番号ラベルを消したのは番号選択が
    存在しないからである」というD-115の前提だけを1本で固定する
    （既存テストと同じ観測を二重に書かない）。
    """
    session = sekka_session_factory(dict_path=mini_dict_db)
    conn, addr, queue = session.conn, session.addr, session.queue

    assert all(send_text(conn, addr, "Nihongo")), "Nihongoの全キーがhandled=Trueであるはず"
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step = drain_all(conn, queue, settle=0.1)
    candidates, cursor = candidates_from_client_side_ui(step["UpdateClientSideUI"][-1])
    assert len(candidates) >= 2, f"候補が2件未満（実測: {candidates}）"
    displayed_candidate = candidates[cursor]
    if len(candidates) > 1:
        assert displayed_candidate != candidates[1], (
            "テスト前提が崩れている: 選択中の候補と2番目の候補が同じ文字列"
        )
    queue.clear()

    # Act: 数字キー（D-09のキー表に無い、番号選択が存在しないキー）。
    assert process_key(conn, addr, KEYSYM["2"]) is True

    step2 = drain_all(conn, queue, settle=0.1)
    # Assert: 表示中の候補（2番目ではない）がCommitStringとして届く。これが
    # 「番号選択は実装されていない」というD-115の前提を固定する要点。
    assert step2["CommitString"][-1].body == (displayed_candidate,), (
        f"数字キーで表示中の候補ではなく別の候補が確定した（実測: {step2['CommitString'][-1].body}、"
        f"期待: {displayed_candidate}）"
    )
    if len(candidates) > 1:
        assert step2["CommitString"][-1].body != (candidates[1],), (
            f"2番目の候補が確定してしまった（番号選択が実装されている、D-115違反）: "
            f"{step2['CommitString'][-1].body}"
        )
    assert "ForwardKey" not in step2, "数字キーはForwardKeyされない（新しいローマ字入力の1文字目になる）"
    assert step2["UpdateFormattedPreedit"][-1].body[0] == [("2", 0)], (
        f"2が新しいローマ字入力の1文字目になっていない（実測: {step2['UpdateFormattedPreedit'][-1].body[0]}）"
    )
