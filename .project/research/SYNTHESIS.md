# Synthesis

<!-- Quick lane（INTENT.md「Lane: quick」）: research と decide は飛ばした。INTENT.md と
     evidence-codebase.md・DOCS-AUDIT.md が既に決めていることだけを Settled として写す。新しい決定は置かない。 -->

## Settled

- 操作 — Ctrl-J の後の第1候補の表示・選び直しの両方で、ヒントを付けられる本体ならヒントのキーで元のローマ字（`/` の保持を含む）に戻してヒントのキーを足す。そこから先は変換前のヒント（M012）の仕組みのまま（INTENT SC1・SC2、論点1「案A」）
- 取消 — ヒントを打っている途中の Esc・Ctrl-G は `;` を押す前の表示（選び直しからなら選び直しを始める前の第1候補、Ctrl-U/I/K で替えていたら替えた表示）に戻り何も確定しない。BackSpace は1文字ずつで、`;` を消したら戻り先を捨てる（INTENT SC3、論点2「2-ii, 2-a」）
- 細部 — 0件は本体だけの候補、ヒントを付けられない本体と sticky shift 優先は今と同じ、表示はローマ字、学習は本体の読み、フォーカスが移ると `;` を押す前の表示を確定（INTENT SC4・SC5、論点3「全部おすすめ」）
- 場所 — ヒントのキーの受け付けは `Context::accepts_hint_key`（`libsekka/src/context.rs:539`）、絞り込みは Ctrl-J の時点のローマ字から（`context.rs:1823-1870`）、キーの振り分けは `libsekka/src/capi.rs`（`;` は `is_romaji_char` の経路、D-12 の flush の後）、選び直しの取消は `Context::cancel`（`context.rs:1551`）、フォーカスは `finalize_for_reset`（`context.rs:1054`）。fcitx5-sekka はキーをすべて `sekka_context_process_key_event` に渡すので、コードの変更は要らない見込み（evidence-codebase.md、`fcitx5-sekka/src/sekka.cpp:170`）
- 既存テストの例外 — `e2e/test_key_operations.py` の `CHAR_KEYS` の `;`（`Nihongo` Ctrl-J の後の `;` が日本語を確定することを固定）。libsekka の `capi.rs`・`context.rs` の単体テストで同じ動きを固定しているものは T001 が探して書き換える（INTENT SC7、LESSONS 013）
- 版・公開 — 版は上げない（0.12.1）。公開は後の版上げの milestone（INTENT Scope: out、論点4「(a)」）
- 検証の安全・言語・project Verify — M020 と同じ。task の Verify は固定の base SHA と比べる（INTENT Constraints）

## Decisions

- None

## For the planner

- **Wave-1 blockers**: なし（quick lane、未決なし）
- **Walking skeleton**: 1つの wave に2つの task。T001 が libsekka の振る舞いと単体テスト・C ABI のテスト（`libsekka/src/context.rs`・`libsekka/src/capi.rs`・`libsekka/src/hint.rs`）。T002 が隔離 fcitx5 の e2e（`e2e/test_hint_after_conversion.py`、`e2e/test_key_operations.py` の例外）と README 日英。T002 は T001 の振る舞いを cinstall して確かめるので T001 に依存する（ファイルは重ならない）。
- **Pitfalls → tasks**: `;` は `is_romaji_char` なので、第1候補の表示での D-12 の flush の前で、ヒントを付けられる本体のときだけ迂回する（T001）。`last_commit` を持つ状態から変換前のローマ字を取り戻すには、Ctrl-J の時点のローマ字を覚えておく必要がある（T001）。単語登録の入れ子の内側でも同じに働くか（T001）。フル辞書の e2e は `fulldict_db` を使う（T002）。

## User rulings

- 「(a)」（2026-12-06、M021 の目標は issue #4）
- 「論点1: 案A」「論点2: 2-ii, 2-a」「論点3: 全部おすすめ」「論点4: (a)」（2026-12-06）
- 「端と禁止事項: 全部おすすめ approve」（2026-12-06）
