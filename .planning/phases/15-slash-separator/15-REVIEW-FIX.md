---
phase: 15-slash-separator
fixed_at: 2026-10-11T00:00:00Z
review_path: .planning/phases/15-slash-separator/15-REVIEW.md
iteration: 1
findings_in_scope: 2
fixed: 2
skipped: 0
status: all_fixed
---

# Phase 15: コードレビュー修正報告

**Fixed at:** 2026-10-11
**Source review:** .planning/phases/15-slash-separator/15-REVIEW.md
**Iteration:** 1

**Summary:**
- 対象の指摘（Critical + Warning）: 2
- 修正済み: 2
- スキップ: 0

Info（IN-01〜IN-04）は fix_scope が critical_warning のため対象外とし、触れていない。

## Fixed Issues

### WR-01: E2E の「打鍵数」検証が自明な式になっている

**Files modified:** `e2e/test_slash_separator.py`
**Commit:** 3ad66a1
**Applied fix:** `_文字列を打って数える` を足した。`send_text` が返した結果のうち True だった数を実測して返す。`_文字列を打つ` はこれを呼ぶ薄いラッパーにした。`handled_count` を使う6本のテストで、文字列長の定数加算（`+= 5`・`+= 7`・`= 19` など）をこの実測に置き換えた。単キーの加算は `+= 1` から `+= int(handled)` にした。各テストの期待値（14・11・20・14・6・17）は一切変えていない。実測値は期待値と一致した（E2E 18本が通った）。

行頭の `/` を数えるテスト（D-224 の5行目）は `handled is False` を直接 assert していて定数加算ではないため、変更していない。

### WR-02: Ctrl-J の「候補が空」の枝で、保留の `/` が黙って消える

**Files modified:** `libsekka/src/context.rs`
**Commit:** ac0d4a6
**Applied fix:** `convert_and_stage` で、保留の `/` を `raw_romaji` へ戻す処理（`insert(0, '/')`）を `candidates.is_empty()` の分岐の前に出した。これで空の枝でも `committed_output` に `/` が含まれる。`reading` と候補の生成は `/` を外した状態のまま変えていない。この枝は D-05 により公開 API からは到達しないため、テストは足していない。コメントで意図（SLASH-05）を残した。論理の修正なので、念のため人の目での確認を推奨する（fixed: requires human verification）。

## 検証

- 検証はメインのチェックアウト（`/home/yuta/Documents/sekka-fcitx5`）で行った。隔離 worktree は作っていない。ビルド成果物（`.sekka-prefix`、`target`、`fcitx5-sekka/build`）がメインにしか無く、worktree では3層ゲートを再現できないため。
- `workflow.build_command` でビルド・インストールが成功した。
- `cargo fmt --check` と `cargo clippy --all-targets -- -D warnings` が通った。
- `cargo test` が全て通った（441 + 21 + 3 + 18）。
- `pytest test_slash_separator.py` が18本通った（WR-01 の後と WR-02 の後の両方）。
- `ctest` と `e2e` 全体は実行していない（指示の範囲外）。

---

_Fixed: 2026-10-11_
_Fixer: Claude (gsd-code-fixer)_
_Iteration: 1_
