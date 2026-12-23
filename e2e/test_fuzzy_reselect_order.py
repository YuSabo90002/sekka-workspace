"""末尾の1かな落ち（`Henka`＝へんかん の ん 落ち など）の選び直しの候補の並びを、
フル辞書を載せた隔離 fcitx5 の候補ウィンドウで確かめる E2E（M014、SC2・SC3・SC4）。

M014 は libsekka のあいまい一致の段（SymSpell の tier1）の中の並べ方を「末尾に1かな
足したキーを先 → ヘボン式のローマ字どうしの編集距離」の順に変えた。候補は1つも消さず、
並べ替えるだけである。ここではそれを次の3点で確かめる。

- (SC2) `Jika` の 時間、`Shinbu` の 新聞、`Setsume` の 説明、`Benkyo` の 勉強 の位置
  （0始まり）が、並べ方を変える前の HEAD `950fadf` の実測（629・340・72・34）より前に
  ある。同じ位置は不合格（E5）。`Henka` の 変換 が先頭5件にあることは
  `e2e/test_fuzzy_search.py` の `test_脱落_Henka…` が確かめるので、ここでは位置を記録だけする。
- (SC3) 5語それぞれで、候補の表示文字列の多重集合（件数を含む）が、HEAD `950fadf` の
  libsekka で採った基準線 `e2e/fixtures/fuzzy-reselect-baseline.json` と等しい
  （基準線の作り方は `e2e/make_fuzzy_reselect_baseline.py` の docstring）。基準線には、数字の
  無い入力に `#0日` のような数字の印がそのまま出る不具合も写っているので、それだけは除いて比べる。
- (SC4) 同じ入力を2回変換すると、まったく同じ並びになる。

位置は内部 API ではなく、キーを打って開いた候補ウィンドウ（`UpdateClientSideUI`）から
読む（N6）。候補ウィンドウは1ページ7件で、選び直し中の Ctrl-N は次のページの先頭に移り、
最後のページの次は最初のページに戻る（M013）。`candidates_from_client_side_ui` は表示中の
1ページしか返さず、フィルタキューは bufsize=64 なので、1ページごとに `drain_until` で
消費してから次へ進む（`e2e/test_affix_input.py` の `_候補をすべて集める` と同じ手順）。

隔離 fcitx5 は `sekka_session_factory` が自前の dbus-daemon と専用の HOME・XDG で起動する。
実デスクトップの fcitx5 には触れない。フル辞書が無いときは `fulldict_db` が skip する
（`SEKKA_E2E_REQUIRE_FULLDICT=1` の下では fail になる）。
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import List, Optional

import pytest

from dbus_helpers import (
    CONTROL,
    KEYSYM,
    candidates_from_client_side_ui,
    drain_all,
    drain_until,
    process_key,
    send_text,
)

#: HEAD `950fadf` の libsekka で採った、選び直しの候補の多重集合の基準線（SC3）。
BASELINE_PATH = Path(__file__).parent / "fixtures" / "fuzzy-reselect-baseline.json"

#: 入力ごとの (狙う語, HEAD `950fadf` での位置（0始まり）)。SC2 は位置がこれより小さいこと。
#: `Henka` は位置を記録するだけ（先頭5件の判定は test_fuzzy_search.py の test_脱落_Henka…）。
_狙う語 = {
    "Henka": ("変換", 262),
    "Jika": ("時間", 629),
    "Shinbu": ("新聞", 340),
    "Setsume": ("説明", 72),
    "Benkyo": ("勉強", 34),
}

#: SC2 の判定に含める入力。
_SC2の入力 = {"Jika", "Shinbu", "Setsume", "Benkyo"}

#: 辞書の語の中で、打った数字を入れる場所を示す印。
_数字の印 = re.compile(r"#[0-9]")

#: 1つの候補の列を集めるときに送るページの上限（無限ループの防止）。
_ページの上限 = 1000


def _基準線() -> dict:
    return json.loads(BASELINE_PATH.read_text(encoding="utf-8"))


def _押す(session, keysym, state=0):
    """1キーを打って drain_all した結果を返し、キューを空にする。"""
    handled = process_key(session.conn, session.addr, keysym, state=state)
    assert handled is True, f"keysym {keysym:#x}（state={state}）が消費されなかった"
    step = drain_all(session.conn, session.queue, settle=0.1)
    session.queue.clear()
    return step


def _ページを送る(session, keysym, state=0):
    """1キーを打ち、次の UpdateClientSideUI を待って (候補ページ, カーソル, 前のページがあるか)
    を返す。"""
    assert process_key(session.conn, session.addr, keysym, state=state) is True
    sig = drain_until(session.conn, session.queue, "UpdateClientSideUI")
    session.queue.clear()
    texts, cursor = candidates_from_client_side_ui(sig)
    return texts, cursor, sig.body[7]


def _変換して候補をすべて集める(session, romaji: str) -> List[str]:
    """`romaji` を打って Ctrl-J（確定表示）・Ctrl-J（選び直し）と押し、候補ウィンドウを
    Ctrl-N で1ページずつ送って候補の全列を返す。

    集め終わると選択は最初のページの先頭に戻っている。何も確定せず、BackSpace で
    すべて捨ててから返す（学習を足さない）。
    """
    assert all(send_text(session.conn, session.addr, romaji)), (
        f"{romaji} の全キーが handled=True であるべき"
    )
    session.queue.clear()
    step = _押す(session, KEYSYM["j"], state=CONTROL)
    assert "CommitString" not in step, f"{romaji}: Ctrl-J の直後に確定した"

    texts, cursor, _has_prev = _ページを送る(session, KEYSYM["j"], state=CONTROL)
    assert cursor == 0, f"{romaji}: 選び直しに入った直後のカーソルが0でない: {cursor}"
    collected = list(texts)
    for _ in range(_ページの上限):
        texts, cursor, has_prev = _ページを送る(session, KEYSYM["n"], state=CONTROL)
        assert cursor == 0, f"{romaji}: Ctrl-N の後にページの先頭を選んでいない: {cursor}"
        if not has_prev:
            break
        collected.extend(texts)
    else:
        pytest.fail(f"{romaji}: {_ページの上限}ページ送っても最初のページに戻らなかった")

    # 選び直しの BackSpace は元のローマ字から最後の1文字を消した形に戻す（D-161）。
    # 残りも BackSpace で消して、何も確定せずに捨てる。
    step = {}
    for _ in romaji:
        step = _押す(session, KEYSYM["BackSpace"])
        assert "CommitString" not in step, f"{romaji}: 捨てたはずが確定した"
    signals = step.get("UpdateFormattedPreedit")
    preedit: Optional[str] = (
        "".join(text for text, _flag in signals[-1].body[0]) if signals else None
    )
    assert preedit is None or preedit == "", f"{romaji}: 捨てた後の preedit が空でない: {preedit}"
    return collected


@pytest.mark.e2e
@pytest.mark.fulldict
@pytest.mark.slow
@pytest.mark.parametrize("romaji", list(_狙う語))
def test_末尾1かな落ちの選び直しは候補を消さずに狙う語を前に並べる(
    sekka_session_factory, fulldict_db, romaji
):
    """1つの入力について、候補ウィンドウの全ページを2回集めて確かめる。

    - 2回の並びがまったく同じ（SC4）。
    - 候補の表示文字列をソートした列が基準線と等しい（SC3、件数を含む）。
    - `Jika`・`Shinbu`・`Setsume`・`Benkyo` は狙う語の位置が HEAD `950fadf` の実測より
      小さい（SC2、E5: 同じ位置は不合格）。
    """
    baseline = _基準線()
    assert baseline["source_commit"].startswith("950fadf"), baseline["source_commit"]
    # 数字の印（`#0`〜`#9`）が残った候補は、数字の無いこの5語では出さない。
    expected_sorted = [c for c in baseline["candidates"][romaji] if not _数字の印.search(c)]

    session = sekka_session_factory(dict_path=fulldict_db)
    first = _変換して候補をすべて集める(session, romaji)
    second = _変換して候補をすべて集める(session, romaji)

    語, 前の位置 = _狙う語[romaji]
    assert 語 in first, f"{romaji}: 候補列に {語} が無い"
    位置 = first.index(語)
    print(
        f"[M014] {romaji}: {語} の位置 {位置}（950fadf では {前の位置}）、"
        f"候補 {len(first)} 件（基準線 {len(expected_sorted)} 件）、第1候補 {first[0]}"
    )

    assert first == second, f"{romaji}: 同じ入力を2回変換して並びが変わった（SC4）"
    assert sorted(first) == expected_sorted, (
        f"{romaji}: 候補の多重集合が基準線と違う（SC3）。"
        f"件数 {len(first)} / 基準線 {len(expected_sorted)}、"
        f"増えた {sorted(set(first) - set(expected_sorted))}、"
        f"減った {sorted(set(expected_sorted) - set(first))}"
    )
    if romaji in _SC2の入力:
        assert 位置 < 前の位置, (
            f"{romaji}: {語} の位置 {位置} が 950fadf の {前の位置} より前でない（SC2・E5）"
        )
