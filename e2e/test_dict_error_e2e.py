"""辞書障害時（マスター辞書が見つからない／壊れている）でも入力操作が
一切ブロックされないことを実機で確認するE2E（D-90、SC3前半、FR-009の検知側）。

**切り分け（D-90）:** 辞書ロード失敗の3種別（NotFoundPath / UnreadableFile /
CorruptHeader）の識別自体は `fcitx5-sekka/test/dict_error_test.cpp` の3ケースが
ctest で既に担保している。E2E ではこれを作り直さず、SC3 前半 —— ローマ字入力と
確定表示・確定コミットが平常どおり動く（=処理がブロックされない）—— だけを見る。
「権限で開けない」（UnreadableFile）は root 所有ファイルが必要で隔離環境では
作りにくいため、ctest 側に任せて本ファイルでは扱わない。

本ファイルが対象とするのは「見つからない」（NotFoundPath相当）と「壊れている」
（CorruptHeader相当）の2ケースのみ。

**スコープ外（D-65/D-66）:** 辞書エラーのユーザーへの提示（fcitx5の通知機構との
連携）はPhase 5の担当である。FR-009は Phase 02.1（3種別の検知）→ Phase 3（本
ファイルによる検知の実機検証）→ Phase 5（ユーザーへの提示）にまたがる三相要件
であり、本ファイルは通知の有無を一切測らない。

読みは `e2e/test_edge_cases.py` と同じ `Wakarimasen` / `わかりません` を使う。
この読みがミニ辞書に無いことが前提だが、本ファイルのテストは辞書自体を
ロードさせない（マスター辞書が無い／壊れている状態を作る）ため、その前提が
崩れても影響しない。

フル辞書を使わないため `fulldict` マーカーは付けない —— SKK-JISYO.L が
無い環境でもこの2本は動くべきである。
"""

from __future__ import annotations

from pathlib import Path

import pytest

from dbus_helpers import (
    CONTROL,
    KEYSYM,
    drain_all,
    process_key,
    send_text,
)

_ROMAJI = "Wakarimasen"
_HIRAGANA = "わかりません"


def _assert_blocks_nothing(session) -> None:
    """辞書ロードが失敗していても、ローマ字入力→Ctrl-J確定表示→続く1キーでの
    確定コミットが平常どおり動くことを確認する（SC3前半の核心）。
    """
    conn, addr, queue = session.conn, session.addr, session.queue

    assert all(send_text(conn, addr, _ROMAJI)), (
        f"{_ROMAJI} の全キーが handled=True であるべき（辞書障害でも入力はブロックされない）"
    )
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True

    step = drain_all(conn, queue, settle=0.1)
    assert step["UpdateFormattedPreedit"][-1].body[0] == [(_HIRAGANA, 0)], (
        "Ctrl-J直後のプリエディットがひらがなになっていない"
    )
    assert "CommitString" not in step, "Ctrl-J直後にCommitStringが出てはいけない（D-47）"
    queue.clear()

    # 続く1キー（d）でコミットが発火する（D-47、遅延コミット）。
    assert process_key(conn, addr, KEYSYM["d"]) is True
    step2 = drain_all(conn, queue, settle=0.1)
    assert step2["CommitString"][-1].body == (_HIRAGANA,), (
        "CommitStringの中身がひらがなになっていない"
    )

    assert session.proc.poll() is None, "fcitx5プロセスがテスト終了時点で生きているべき"


@pytest.mark.e2e
def test_マスター辞書が見つからなくても入力と確定が平常どおり動く(
    sekka_session_factory, tmp_path: Path
):
    """`DictionaryPath` が存在しないパスを指す状態（NotFoundPath相当）でも、
    fcitx5起動・ローマ字入力・確定表示・確定コミットが平常どおり動く。
    ユーザー辞書は既定（隔離HOME配下）のままにする。
    """
    missing_path = tmp_path / "does-not-exist.db"
    assert not missing_path.exists()

    session = sekka_session_factory(dict_path=missing_path)
    _assert_blocks_nothing(session)


@pytest.mark.e2e
def test_マスター辞書が壊れていても入力と確定が平常どおり動く(
    sekka_session_factory, tmp_path: Path
):
    """マジックバイトと一致しない64バイトのファイル（CorruptHeader相当）を
    `DictionaryPath` に指定しても、入力・確定が平常どおり動く。

    ファイルは0444（読み取り専用）にしてから渡す。0444にしないと
    `fcitx5-sekka/src/sekka.cpp` の `access(dictPath, W_OK)` ガード（CR-01対策）
    に先に弾かれ、「壊れている」ではなく「書き込み可能だからロード拒否」という
    別の経路を測ることになる（CR-01 / commit `c9bfcda`）。
    """
    corrupt_path = tmp_path / "corrupt.db"
    corrupt_path.write_bytes(b"\xaa" * 64)
    corrupt_path.chmod(0o444)

    session = sekka_session_factory(dict_path=corrupt_path)
    _assert_blocks_nothing(session)
