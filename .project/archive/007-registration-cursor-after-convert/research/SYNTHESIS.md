# Synthesis

<!-- Quick lane（INTENT.md「Lane: quick」）: research と decide は飛ばした。INTENT.md と
     evidence-codebase.md が既に決めていることだけを Settled として写す。新しい決定は置かない。 -->

## Settled

- 挙動 — 登録ポップアップで、ローマ字の打ちかけ・変換の表示・候補ウインドウのどれかがあるとき、←/→/Home/End（テンキーを含む）・Delete は、ポップアップの中で次の字を打ったときと同じ確定（学習を含む、候補ウインドウでは選んでいる候補）をカーソルの位置に入れてから、何も表示していないときと同じ動きをする（INTENT SC1、ユーザーの裁定「1-4: 全部 recommended」の Q1〜Q3 (a)）
- 端 — 確定の後の ← は確定した語の後ろから1文字、末尾での →/End/Delete は確定のほか何も変えない、確定してから動く、入れ子はいちばん内側の段だけ、何も表示していないときは M004 のまま（INTENT E1〜E5）
- 今の実装 — `move_registration_cursor`・`delete_registration_draft_forward`（`libsekka/src/context.rs:1032-1080`）は `inner_is_idle()` でないとき何もしない。`handle_registration_key` の手順4（`libsekka/src/capi.rs:615-628`）が呼ぶ。手順6が次の字を `route_key` で内側の段に渡し、`absorb_registration_output` で単語のカーソルの位置に入れる（evidence-codebase.md）
- 登録の外 — 同じキーは D-03・D-12 で確定してアプリへ渡す。候補ウインドウでは表に無いキーはまず確定してから `dispatch_input` に渡す（`capi.rs:113-127`・`:242-275`）。変えない（INTENT N1）
- 変えないもの — ポップアップの中の BackSpace（D-160）・Enter・Esc・Ctrl-G・Ctrl-R、C ABI（INTENT N2・N3）
- 文書 — README 4本の単語登録の段落の「何もしない（何も確定しない）」を新しい挙動に直す（INTENT SC2・N6）
- 範囲外 — 版上げ・公開（Q4 (a)）
- 検証の安全・言語・project Verify — M006 と同じ（INTENT Constraints・N4・N5・SC3）

## Decisions

- None

## For the planner

- **Wave-1 blockers**: なし（quick lane、未決なし）
- **Walking skeleton**: 1つの wave に1つの task。T001 が libsekka のキーの扱い・単体テスト・隔離 fcitx5 の E2E・README 4本を縦に通す（SC1〜SC3）。
- **Pitfalls → tasks**: 次の字を打ったときと別の確定の道を作り、学習や `>`（M005）の扱いがずれる → T001（今の `route_key`／フラッシュの経路を使う）。入れ子で外側の段まで確定・移動する → T001（E4）。「何もしない」を固定していた E2E を消すだけで新しい挙動を確かめない → T001（N5）。

## User rulings

- 「1-4: 全部 recommended」（2026-11-28、define）
- 「E1-E7, N1-N6, R1-R2: 全部 recommended   approve」（2026-11-28、define）

## Still unknown

- なし
