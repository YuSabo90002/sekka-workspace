---
phase: 12-mru
fixed_at: 2026-10-03T00:00:00Z
review_path: .planning/phases/12-mru/12-REVIEW.md
iteration: 1
findings_in_scope: 2
fixed: 2
skipped: 0
status: all_fixed
---

# Phase 12: コードレビュー修正報告

**Fixed at:** 2026-10-03
**Source review:** .planning/phases/12-mru/12-REVIEW.md
**Iteration:** 1

**Summary:**
- Findings in scope: 2（Critical 0 / Warning 2。Info 5 件は対象外）
- Fixed: 2
- Skipped: 0

## Fixed Issues

### WR-01: `open` の全件走査が sled の読み取りエラーを黙って捨てる

**Files modified:** `libsekka/src/dictionary/user_dict.rs`
**Commit:** d67c82b
**Applied fix:** `db.iter().flatten()` を `for item in db.iter()` に替え、`item.map_err(DictError::BackendError)?` で
sled の `Err` を `open` から返すようにした。「UTF-8 でないキー」「JSON でない値」を `continue` で飛ばす挙動は
そのまま。`open_with` の doc コメントも「読み取りエラーは飛ばさず BackendError で返す」に合わせて直した。
`migrate == false`（`dump`）も同じ走査を通るので、読めない行を黙って欠かさず失敗する。
**テスト:** 追加していない。sled の走査エラーを決定的に起こす手段（I/O 障害や内部ページの破損の注入）が
単体テストの範囲にないため。既存の「壊れた値は飛ばす」系のテスト（`opening_skips_an_unparseable_value_...`、
`open_leaves_an_unparseable_value_untouched_...`）が緑のままであることで、意図して飛ばす 2 ケースが
変わっていないことを確認した。

### WR-02: `open_with(path, false)` が書き込み可能な `UserDict` を返す

**Files modified:** `libsekka/src/dictionary/user_dict.rs`
**Commit:** a4f0bb6
**Applied fix:** `UserDict` に内部フラグ `read_only`（`!migrate`）を足した。型は変えず、公開 API・C ABI・C++ には触れていない。
- `record_selection` は `read_only` のとき、採番も書き込みもせず `DictError::ReadOnlyViolation` を返す。
- `mode()` は `DictionaryMode::ReadOnly` を返す（`Dictionary` トレイトの契約と整合させるための追加）。
- `save` は `read_only` のとき `Ok(())` で何もしない。レビューは `save` も拒否する案だったが、トレイトの
  `Dictionary::save` が「読み取り専用では何もせず成功」を既存の規約にしており、書き込み済みの内容が無い
  ハンドルの flush を失敗扱いにする利点が無いため、その規約に揃えた。書き込み自体は `record_selection` で塞がっている。
- テスト `a_non_migrating_handle_refuses_to_record_and_leaves_legacy_rows_intact` を追加。既存の行への記録・
  新しい読みへの記録がどちらも `ReadOnlyViolation` になること、`save` が成功すること、`mode` が `ReadOnly` であること、
  生のスナップショットがバイト単位で変わらないこと、続く `open` で v1.3 の順序のまま移行できて `mode` が `ReadWrite`
  であることを確かめる。
- 既存テストの種データ作成ヘルパー（`write_v13_dictionary` ほか 3 か所）は `open_with(.., false)` の
  ハンドルに `save()` を呼んでいたため、`old.db.flush()` に置き換えた（意図は同じで、非移行ハンドルから
  直接 sled に書き込む種データ用）。

D-190..D-204 の設計は変えていない。移行は `open` の 1 回の `Batch`、`open_for_dump` は移行も書き込みもしない、
`dump` は非破壊のまま。

## 検証

検証は、worktree（`.claude/worktrees/` 配下）で `cargo test --offline` を回して各コミットを確認したあと、
fast-forward で `gsd/phase-12-mru` に取り込み、**メインのチェックアウト（HEAD a4f0bb6）**でビルドとゲート全体を実行した。

- `(cd libsekka && cargo test)`: lib 423 件通過（1 件は計測用 `#[ignore]`）、`sekka-dict-tool` 21 件通過
- `ctest --test-dir fcitx5-sekka/build`: 76 件すべて通過
- `(cd e2e && pytest)`: 192 件通過、1 件 xfail（既知の `test_fuzzy_search.py` の strict xfail）
- `cargo fmt --check`: 差分なし

---

_Fixed: 2026-10-03_
_Fixer: Claude (gsd-code-fixer)_
_Iteration: 1_
