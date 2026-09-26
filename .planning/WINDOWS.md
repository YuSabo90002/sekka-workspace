---
schema_version: 1
open_count: 2
waived_count: 0
fixed_count: 1
total_count: 3
last_updated: 2026-09-26T04:11:42.784Z
---

# Broken Windows Ledger

> Cross-phase defect register. With `workflow.windows_enforce` enabled, `/gsd-ship` blocks while `open_count > 0`.
> Waive with `gsd-tools windows waive <id> "<reason>"` (reason required).
> Mark fixed with `gsd-tools windows fixed <id>`.

| id | phase | kind | file | line | description | status | reason | recorded_at | resolved_at |
|----|-------|------|------|------|-------------|--------|--------|-------------|-------------|
| 1 | 01.2 | todo | .sekka-prefix/include/sekka/sekka.h (cbindgen.toml) |  | cbindgen.toml の [fn] prefix="sekka_" 設定が誤りで、自動生成ヘッダの全関数宣言に不正な識別子 'sekka_' が戻り値型の前に挿入され、生CでコンパイルできないSekkaContextFfi *sekka_context_new(void) が壊れる。fcitx5-sekka/src/sekka.h が手書きで正しい宣言を持つため今まで踏まれていない。cbindgen.toml側の修正は01.2-04のfiles_modified外のため対応せず記録のみ。 | fixed |  | 2026-09-20T07:44:59.133Z | 2026-09-20T08:33:09.283Z |
| 2 | 03 | deviation | e2e/test_fuzzy_search.py | 115 | 03-05 Task2で人間が④（SymSpell第2層の引き上げ）を選び、実装をPhase 3.1へ切り出した。Konnitihaはxfail(strict=True)のまま残り、Task3のacceptance_criteria（6類型すべて緑・xfailed 0件）はPhase 3.1完了まで満たせない。引き渡しtodo: .planning/todos/pending/symspell-second-layer-for-kunreisiki-fuzzy-match.md | open |  | 2026-09-23T13:18:40.615Z |  |
| 3 | 05 | stub | libsekka/src/context.rs |  | lookup_dictionaryのSymSpell経路4が単一かな文字(1モーラ)の入力を、辞書内の1文字記号見出し語(例: ","/"." )と delete_variants("")の衝突経由で誤ってあいまい一致させる。KanjiConvertモードではKanji群がHiragana群より優先されるため記号候補が第1候補になる。05-01でe2e/test_config_trigger_key.pyが"Ka"入力で発見、"Nihongo"に差し替えて回避（context.rs/symspell.rsは本フェーズの<files>外） | open |  | 2026-09-26T04:11:42.784Z |  |

````json
[
  {
    "id": 1,
    "kind": "todo",
    "phase": "01.2",
    "file": ".sekka-prefix/include/sekka/sekka.h (cbindgen.toml)",
    "line": null,
    "description": "cbindgen.toml の [fn] prefix=\"sekka_\" 設定が誤りで、自動生成ヘッダの全関数宣言に不正な識別子 'sekka_' が戻り値型の前に挿入され、生CでコンパイルできないSekkaContextFfi *sekka_context_new(void) が壊れる。fcitx5-sekka/src/sekka.h が手書きで正しい宣言を持つため今まで踏まれていない。cbindgen.toml側の修正は01.2-04のfiles_modified外のため対応せず記録のみ。",
    "status": "fixed",
    "reason": "",
    "recorded_at": "2026-09-20T07:44:59.133Z",
    "resolved_at": "2026-09-20T08:33:09.283Z",
    "milestone": null
  },
  {
    "id": 2,
    "kind": "deviation",
    "phase": "03",
    "file": "e2e/test_fuzzy_search.py",
    "line": 115,
    "description": "03-05 Task2で人間が④（SymSpell第2層の引き上げ）を選び、実装をPhase 3.1へ切り出した。Konnitihaはxfail(strict=True)のまま残り、Task3のacceptance_criteria（6類型すべて緑・xfailed 0件）はPhase 3.1完了まで満たせない。引き渡しtodo: .planning/todos/pending/symspell-second-layer-for-kunreisiki-fuzzy-match.md",
    "status": "open",
    "reason": "",
    "recorded_at": "2026-09-23T13:18:40.615Z",
    "resolved_at": null,
    "milestone": null
  },
  {
    "id": 3,
    "kind": "stub",
    "phase": "05",
    "file": "libsekka/src/context.rs",
    "line": null,
    "description": "lookup_dictionaryのSymSpell経路4が単一かな文字(1モーラ)の入力を、辞書内の1文字記号見出し語(例: \",\"/\".\" )と delete_variants(\"\")の衝突経由で誤ってあいまい一致させる。KanjiConvertモードではKanji群がHiragana群より優先されるため記号候補が第1候補になる。05-01でe2e/test_config_trigger_key.pyが\"Ka\"入力で発見、\"Nihongo\"に差し替えて回避（context.rs/symspell.rsは本フェーズの<files>外）",
    "status": "open",
    "reason": "",
    "recorded_at": "2026-09-26T04:11:42.784Z",
    "resolved_at": null,
    "milestone": null
  }
]
````
