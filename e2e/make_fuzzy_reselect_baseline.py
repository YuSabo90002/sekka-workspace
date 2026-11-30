"""`e2e/fixtures/fuzzy-reselect-baseline.json`（選び直しの候補の多重集合の基準線）を作る道具。

M014 は libsekka のあいまい一致の段（tier1）の中の並べ方だけを変え、候補を1つも
消さない（INTENT SC3）。`e2e/test_fuzzy_reselect_order.py` はそれを、候補ウィンドウから
集めた候補の表示文字列の多重集合が、並べ方を変える前の libsekka（HEAD `950fadf`）の
ものと等しいことで確かめる。その比べる相手を、この道具で JSON にしておく。

基準線は並べ方を変える前の libsekka で採る。作業ツリーの libsekka（並べ方を変えた後）から
作ると、自分と比べることになって確かめる意味が無くなる。

使い方（リポジトリの根で、`nix develop` の中で）:

    git archive 950fadf libsekka | tar -x -C <作業用のディレクトリ>
    (cd <作業用のディレクトリ>/libsekka && \
        cargo build --release --example inspect-candidates --bin sekka-dict-tool)
    <target>/release/sekka-dict-tool convert <SKK-JISYO.L> --output <辞書>
    <target>/release/examples/inspect-candidates <辞書> \
        Henka Jika Shinbu Setsume Benkyo > <出力>
    python3 e2e/make_fuzzy_reselect_baseline.py <出力> \
        --source-commit <基準線を採った libsekka のコミットの完全な SHA> \
        --dict-sha256 <SKK-JISYO.L の SHA256> \
        --output e2e/fixtures/fuzzy-reselect-baseline.json

`<SKK-JISYO.L>` は `e2e/conftest.py` の `_find_skkjisyo` と同じく、SHA256 が
`fcitx5-sekka/cmake/FetchSkkJisyo.cmake` の `SEKKA_SKKJISYO_SHA256` に一致するものを使う。

読む形（`libsekka/examples/inspect-candidates.rs` の出力）: 入力ごとに
`=== input: <ローマ字> ===` の見出し、`commit display: …`・`candidates: <件数>` の行、
続けて `rank\\ttier\\tscore\\tlast_selected\\tdisplay` の行が候補の数だけ並ぶ。

書く形: UTF-8 の JSON オブジェクト。`source_commit`（コミットの完全な SHA）、
`procedure`（採った手順。辞書の SHA256 を含む）、`candidates`（ローマ字の入力をキー、
その入力の候補の表示文字列をソートしたリストを値とする。重複は残す）。

ファイル名が `test_` で始まらないので pytest には集められない。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List

_見出し = re.compile(r"^=== input: (\S+) ===$")
_件数 = re.compile(r"^candidates: (\d+)$")


def 出力を読む(text: str) -> Dict[str, List[str]]:
    """`inspect-candidates` の出力から、入力ごとの候補の表示文字列を（出た順に）返す。

    `candidates:` の行の件数と、読めた候補の行の数が合わなければ止める。
    """
    result: Dict[str, List[str]] = {}
    expected: Dict[str, int] = {}
    current = None
    for line in text.splitlines():
        m = _見出し.match(line)
        if m:
            current = m.group(1)
            if current in result:
                raise ValueError(f"入力 {current} の見出しが2回ある")
            result[current] = []
            continue
        if current is None:
            continue
        m = _件数.match(line)
        if m:
            expected[current] = int(m.group(1))
            continue
        fields = line.split("\t")
        if len(fields) == 5 and fields[0].isdigit():
            rank = int(fields[0])
            if rank != len(result[current]):
                raise ValueError(f"入力 {current} の rank が飛んでいる: {line!r}")
            result[current].append(fields[4])
    for romaji, displays in result.items():
        if expected.get(romaji) != len(displays):
            raise ValueError(
                f"入力 {romaji} の件数が合わない: candidates 行={expected.get(romaji)} 読めた行={len(displays)}"
            )
    return result


def 手順の文(source_commit: str, dict_sha256: str) -> str:
    """JSON の `procedure` に書く、基準線を採った手順の説明（日本語）。"""
    return (
        f"libsekka のコミット {source_commit} を git archive で取り出し、"
        "nix develop の中で cargo build --release --example inspect-candidates --bin sekka-dict-tool でビルドした。"
        f"SHA256 が {dict_sha256} の SKK-JISYO.L（e2e/conftest.py の _find_skkjisyo と同じ照合）を"
        "そのビルドの sekka-dict-tool convert で辞書にし、"
        "inspect-candidates <辞書> Henka Jika Shinbu Setsume Benkyo の出力"
        "（2回目の Ctrl-J で開く選び直しの候補の全列）を e2e/make_fuzzy_reselect_baseline.py で読み、"
        "入力ごとに候補の表示文字列をソートした（重複は残す）。"
    )


def main(argv: List[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("inspect_output", type=Path, help="inspect-candidates の出力のファイル")
    parser.add_argument("--source-commit", required=True, help="基準線を採った libsekka のコミットの完全な SHA")
    parser.add_argument("--dict-sha256", required=True, help="辞書の元にした SKK-JISYO.L の SHA256")
    parser.add_argument("--output", required=True, type=Path, help="書き出す JSON のパス")
    args = parser.parse_args(argv)

    if not re.fullmatch(r"[0-9a-f]{40}", args.source_commit):
        parser.error("--source-commit はコミットの完全な SHA（16進40桁）で渡す")
    if not re.fullmatch(r"[0-9a-f]{64}", args.dict_sha256):
        parser.error("--dict-sha256 は16進64桁で渡す")

    parsed = 出力を読む(args.inspect_output.read_text(encoding="utf-8"))
    data = {
        "source_commit": args.source_commit,
        "procedure": 手順の文(args.source_commit, args.dict_sha256),
        "candidates": {romaji: sorted(displays) for romaji, displays in parsed.items()},
    }
    args.output.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for romaji, displays in parsed.items():
        print(f"{romaji}: {len(displays)} 件")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
