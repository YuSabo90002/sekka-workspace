# Synthesis

<!-- Quick lane (INTENT.md「Lane: quick」): research と decide は飛ばした。ここには INTENT.md と
     evidence-codebase.md が既に決めていることだけを Settled として写す。新しい決定は置かない。 -->

## Settled

- 目標と操作 — 登録中の単語にカーソルを持たせ、←/→ で1文字ずつ、Home/End で先頭・末尾に動かす。入力・変換の結果はカーソルの位置に入り、BackSpace はカーソルの前、Delete は後ろを消す（INTENT SC1、ユーザーの裁定「D1-D4: 全部 recommended」の D1 (a)・D2 (a)）
- 打ちかけ・変換中のキー — ローマ字の打ちかけ、変換の表示・候補の選択中は ←/→/Home/End/Delete は何もしない。何も確定しない（INTENT SC2・N2、D3 (a)）
- 登録と入れ子 — Enter で見えている単語どおりに登録する。入れ子は段ごとにカーソルを持ち、内側の語は外側のカーソルの位置に入る（INTENT SC3・E4・E5）
- カーソルの単位 — Unicode のコードポイント単位。fcitx5 の `Text::setCursor` には UTF-8 のバイト数に直して渡す。漢字・かな・全角記号・絵文字で固定する隠しテストを置く（INTENT E3）
- 登録外は不変 — 登録していないときの ←/→/Home/End/Delete の扱い（アプリに渡す）と、既存の登録の挙動（Ctrl-R・Enter・Esc・Ctrl-G・入れ子・REG-02）は変えない（INTENT N1・Current state「Must not break」）
- C ABI — 既存の関数の型と意味を変えない。足すのはよい（INTENT N3、憲章「FFI境界規約」）
- 今の実装 — 単語は `RegistrationSession.draft`（末尾追加だけの `String`、`libsekka/src/context.rs:348-362`・`:900-1008`）、登録中のキーは `handle_registration_key`（`libsekka/src/capi.rs:509-562`、手順4で ←/→ などを捨てる）、表示は `SekkaState::updateRegistrationPanel`（`fcitx5-sekka/src/sekka.cpp:346-406`、カーソルは末尾に固定）。`sekka_context_get_preedit_cursor_pos`（`capi.rs:812-833`）は登録中は単語のバイト長を返し、fcitx5-sekka はまだ呼んでいない（evidence-codebase.md、コードの直読み）
- 選択中の表のキー — 候補の選択中に使うキーの表（`is_selecting_table_key`、`capi.rs:215-236`）に ←/→/Home/End/Delete は無い。SC2 の「選択中は何もしない」は既存の候補操作とぶつからない（コードの直読み）
- 文書の直し — DOCS-AUDIT の User rulings で fix-doc の queue #1〜5・7・9・10・12・14・15 を1つの task で直す。公開 README の版表記は公開の版（0.x）で書く。モノレポの `v1.0`〜`v1.5` と公開の `v0.1.0`〜`v0.6.0` の対応は git のタグの日付と祖先関係で決める（DOCS-AUDIT User rulings「R1-R7: 全部 recommended」）
- 範囲外 — Emacs 風の Ctrl-B/F/A/E、確定してから動く挙動、公開ミラーへの push・公開タグ・Release（ship の後に 0.7.1 として別に出す）、Henka・Meta/Hyper・C3/C5・ツールチェーンの固定（INTENT Scope: out）
- 検証の安全 — E2E は `e2e/conftest.py` の隔離ハーネスだけ。`dbus-run-session` を使わない、`~/.config/fcitx5` に書かない（INTENT Constraints・N4）
- 言語 — e2e/・文書・モノレポのコミットは日本語、公開サブツリー内のコメントは英語（INTENT Constraints）
- project Verify — M003 の Project verify と同じコマンド（INTENT SC4、`.project/archive/003-stability-and-ci/plan/PLAN.md`）

## Decisions

- None

## For the planner

- **Wave-1 blockers**: なし（quick lane、未決なし）
- **Walking skeleton**: 1つの wave に2つの task。T001 がカーソル対応を libsekka（`context.rs`・`capi.rs`）から fcitx5-sekka（`sekka.cpp`）と E2E まで縦に通す（SC1〜SC4、E3 の隠しテスト）。T002 が fix-doc の文書の直し（憲章・PUBLISHING.md・公開 README 4本）。files は互いに素。
- **Pitfalls → tasks**: バイト単位と文字単位の取り違えで多バイト文字の表示が崩れる → T001（E3）。入れ子で内側の結果を末尾に付けたままにする（`absorb_registration_output` が末尾追加を前提にしている）→ T001（E4）。client preedit 非対応の表示経路（`sekka.cpp:388-400`）のカーソルを直し忘れる → T001。登録外の矢印キーの扱いが変わる → T001（N1）。README の版表記を推測で書く → T002（タグの祖先関係で確かめる）。

## User rulings

- 「D1-D4: 全部 recommended   R1-R7: 全部 recommended」（2026-11-28、define）
- 「E1-E6, N1-N4: 全部 recommended」（2026-11-28、define）

## Still unknown

- なし
