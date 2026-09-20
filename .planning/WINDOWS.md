---
schema_version: 1
open_count: 0
waived_count: 0
fixed_count: 1
total_count: 1
last_updated: 2026-09-20T08:33:09.283Z
---

# Broken Windows Ledger

> Cross-phase defect register. With `workflow.windows_enforce` enabled, `/gsd-ship` blocks while `open_count > 0`.
> Waive with `gsd-tools windows waive <id> "<reason>"` (reason required).
> Mark fixed with `gsd-tools windows fixed <id>`.

| id | phase | kind | file | line | description | status | reason | recorded_at | resolved_at |
|----|-------|------|------|------|-------------|--------|--------|-------------|-------------|
| 1 | 01.2 | todo | .sekka-prefix/include/sekka/sekka.h (cbindgen.toml) |  | cbindgen.toml の [fn] prefix="sekka_" 設定が誤りで、自動生成ヘッダの全関数宣言に不正な識別子 'sekka_' が戻り値型の前に挿入され、生CでコンパイルできないSekkaContextFfi *sekka_context_new(void) が壊れる。fcitx5-sekka/src/sekka.h が手書きで正しい宣言を持つため今まで踏まれていない。cbindgen.toml側の修正は01.2-04のfiles_modified外のため対応せず記録のみ。 | fixed |  | 2026-09-20T07:44:59.133Z | 2026-09-20T08:33:09.283Z |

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
  }
]
````
