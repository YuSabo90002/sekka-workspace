---
phase: 13-romaji
fixed_at: 2026-10-03T00:00:00Z
review_path: .planning/phases/13-romaji/13-REVIEW.md
iteration: 1
findings_in_scope: 1
fixed: 1
skipped: 0
status: all_fixed
---

# Phase 13: コードレビュー修正報告

**Fixed at:** 2026-10-03
**Source review:** .planning/phases/13-romaji/13-REVIEW.md
**Iteration:** 1

**Summary:**
- Findings in scope: 1（Critical 0 / Warning 1。Info 3 件は対象外）
- Fixed: 1
- Skipped: 0

## Fixed Issues

### WR-01: E2E の字形定数がリテラルで書かれ、ファイル冒頭の取り決めと食い違う

**Files modified:** `e2e/test_romaji_rules.py`
**Commit:** 891a955
**Applied fix:** `_VAIORIN_HIRAGANA`・`_VAIORIN_KATAKANA`・`_UNCOMPOSED_KATAKANA_VU` の3定数を、見た目で区別できない文字だけ
`\u` エスケープに書き直し、元のリテラルは行末コメントに残した。

- `_VAIORIN_HIRAGANA = "う゛ぁいおりん"`
- `_VAIORIN_KATAKANA = "ヴァイオリン"`
- `_UNCOMPOSED_KATAKANA_VU = "ウ゛"`

レビューの修正案どおりだが、`ァイオリン`・`いおりん` のように曖昧さの無い部分はリテラルのまま残した。
修正の前後で3定数のコードポイント列を `ast` で取り出して比べ、完全に一致することを確かめた
（HIRAGANA は U+3046 U+309B U+3041 U+3044 U+304A U+308A U+3093、KATAKANA は U+30F4 U+30A1 U+30A4 U+30AA U+30EA U+30F3、
UNCOMPOSED は U+30A6 U+309B）。つまり定数の値は変わらず、書き方だけが NFKC/NFD に耐えるようになった。
テスト本体・docstring・他のファイルには触れていない。

## 検証

検証は、worktree（`.claude/worktrees/` 配下）で修正とコミットを行い、fast-forward で `gsd/phase-13-romaji` に取り込んだあと、
**メインのチェックアウト（HEAD 891a955）**でビルドと E2E を実行した。worktree には `.sekka-prefix` や `fcitx5-sekka/build` が無いため、
ビルドとテストの実行はメインのチェックアウトに限った。実行は隔離ハーネス（`SEKKA_PREFIX=.sekka-prefix`）で、
`dbus-run-session` は使わず、実デスクトップの fcitx5 にも触れていない。

- `python3 -c "import ast; ast.parse(...)"`: 構文エラーなし
- `cargo build` / `cargo cinstall --release` / `cmake --build` / `cmake --install`: 成功
- `(cd e2e && pytest -v test_romaji_rules.py)`: 4 件すべて通過

---

_Fixed: 2026-10-03_
_Fixer: Claude (gsd-code-fixer)_
_Iteration: 1_
