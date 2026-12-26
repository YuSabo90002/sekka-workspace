"""README のデモの文を libsekka に1打鍵ずつ打ち、画面の記録（trace.json）を取る。

使い方（リポジトリの根から。辞書は SKK-JISYO.L から作った master-dict.db）:

    (cd libsekka && cargo build --release)
    python3 tools/readme_demo/record.py libsekka/target/release/libsekka.so <master-dict.db>

ユーザー辞書は使わないので、学習の無い状態の第1候補が記録される。
"""

import ctypes as C
import json
import sys
from pathlib import Path

WORDS = ["Neko", "ga", "PC/no", "Ue", "de", "neTeru."]
P = C.c_void_p


def main() -> None:
    lib = C.CDLL(str(Path(sys.argv[1]).resolve()))

    def fn(name, restype, *argtypes):
        func = getattr(lib, name)
        func.restype, func.argtypes = restype, argtypes
        return func

    free = fn("sekka_free_string", None, P)
    process = fn("sekka_context_process_key_event", C.c_int, P, C.c_uint32, C.c_uint32, C.c_int)
    trigger = fn("sekka_context_trigger", C.c_int, P)
    getters = {
        "pre": fn("sekka_context_get_preedit", P, P),
        "live": fn("sekka_context_get_live_guide_text", P, P),
        "settled": fn("sekka_context_get_settled_guide_text", P, P),
    }
    poll = fn("sekka_context_poll_output", P, P)

    def take(pointer) -> str:
        if not pointer:
            return ""
        value = C.string_at(pointer).decode()
        free(pointer)
        return value

    dictionary = fn("sekka_file_dict_new", P, C.c_char_p, C.c_char_p)(sys.argv[2].encode(), b"UTF-8")
    if not dictionary:
        sys.exit(f"辞書を開けない: {sys.argv[2]}")
    ctx = fn("sekka_context_new", P)()
    fn("sekka_context_set_dictionaries", None, P, C.POINTER(P), C.c_int)(ctx, (P * 1)(dictionary), 1)

    commit, trace = "", []
    for word in WORDS:
        for index, key in enumerate([*word, "Ctrl-J"]):
            if key == "Ctrl-J":
                trigger(ctx)
                commit += take(poll(ctx))
            else:
                consumed = process(ctx, ord(key), 0, 0)
                commit += take(poll(ctx)) + ("" if consumed else key)
            state = {name: take(get(ctx)) for name, get in getters.items()}
            trace.append({"key": key, "first": index == 0, "commit": commit, **state})
    lines = ",\n".join("  " + json.dumps(step, ensure_ascii=False) for step in trace)
    Path(__file__).with_name("trace.json").write_text(f"[\n{lines}\n]\n", encoding="utf-8")


main()
