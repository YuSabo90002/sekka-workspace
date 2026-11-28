# Synthesis

<!-- Quick lane（INTENT.md「Lane: quick」）: research と decide は飛ばした。INTENT.md と
     evidence-codebase.md が既に決めていることだけを Settled として写す。新しい決定は置かない。 -->

## Settled

- 確定表示での切り替え — Ctrl-J の直後（確定表示、候補ウインドウなし）の Ctrl-U はひらがな、Ctrl-I・Ctrl-K はカタカナの候補へ、ウインドウを開かずに表示を替える。何も確定せず、アプリへ渡さない。次のキーで替わった語が確定する（D-12 のまま）。目当ての種類が無ければ何も変えない（キーは使う）。切り替え後の Ctrl-J は切り替えた候補から選び直しを始め、BackSpace は D-160 のまま（INTENT SC1・E1〜E4、ユーザーの裁定「1-7: 全部 recommended」の Q1 (a)・Q2 (a)）
- 登録ポップアップ — 同じ切り替えを、いちばん内側の段の確定表示でも効かせる。`would_forward_outside_registration`（`capi.rs:481-500`）に Ctrl-R と同じ形の例外を足す（INTENT SC6・E9・N9、Corrections C1、Q3 (a)）
- 選び直しのスペースと `q` — `handle_selecting_key`（`capi.rs:195-203`）と写しの `is_selecting_table_key`（`:219-240`）の両方から外す。外した後は「表に無いキー」として、選んでいる候補を確定してから D-158（スペースは確定に連結、`q` はローマ字の始まり）に進む（INTENT SC2・E5、Q4 (a)）
- 今の切り替えの実装 — `select_first_of`（`context.rs:1415-1427`）は Selecting でなければ何もしない。`begin_reselect`（`:1557-1568`）は `last_commit.index` から始まる。生成したひらがな・カタカナは `learn_pair: None` で学習しない（evidence-codebase.md）
- 変えないもの — 確定表示の Ctrl-A・Ctrl-L・Ctrl-E とほかの Ctrl+英字、選び直しのほかのキー、C ABI、変換キーの設定（INTENT N1・N2・N4、Q2 (a)）
- 文書 — README の「選び直し中のキー割り当ては本家に準拠する」を実際のキーの一覧（日英）に置き換え、確定表示の切り替えとスペース・`q` を書く（INTENT SC3、DOCS-AUDIT #3 の fix-doc、Q5 (a)）
- 版 — 5か所を 0.7.2、`pkg_check_modules` の下限は `sekka>=0.7.1` のまま（INTENT SC4、Q6 (a)）
- 範囲外 — Ctrl-A・Ctrl-L・Ctrl-E の切り替え、ウインドウを開く形、公開ミラーへの push、SandS（INTENT Scope: out）
- 検証の安全・言語・project Verify — M007 と同じ（INTENT Constraints・N5・N8・SC5）

## Decisions

- None

## For the planner

- **Wave-1 blockers**: なし（quick lane、未決なし）
- **Walking skeleton**: 1つの wave に2つの task。T001 がキーの扱い（libsekka・単体テスト・隔離 fcitx5 の E2E・README）を縦に通す（SC1〜SC3・SC5・SC6）。T002 が版の5か所（SC4）。files は互いに素。
- **Pitfalls → tasks**: 選び直しの表と写しの片方だけを直す → T001（一致のテスト `capi.rs:5802`）。古い挙動を固定していた E2E が files の外にあって止まる（M007 の前例）→ T001 の files に、スペース・`q`・Ctrl-U/I/K を使う E2E を前もって入れる。生成候補を学習してしまう → T001（N3）。版上げでほかを変える → T002（N7）。

## User rulings

- 「1-7: 全部 recommended」（2026-11-28、define）
- 「E1-E8, N1-N8: 全部 recommended   approve」（2026-11-28、define）

## Still unknown

- なし
