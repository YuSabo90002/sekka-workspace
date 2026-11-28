# Archive — 004-registration-cursor

Milestone: registration-cursor
Shipped: 2026-11-28
Final verdict: all criteria met; project verify passed
Waves: 1  Tasks: 2 done / 2 total  Review cycles used: 1
Carried forward: none

## Success criteria at ship

| Criterion | Verdict | Evidence |
|-----------|---------|----------|
| 単語登録のポップアップ（隔離した fcitx5 の入力パネル）で、← と → はカーソルを1文字ずつ動かし、Home と End は単語の先頭と末尾に動かす。打ったかなと変換の結果、変換されずに入る印字可能文字はカーソルの位置に入り、カーソルはその後ろに移る。BackSpace はカーソルの前の1文字を、Delete はカーソルの後ろの1文字を消す。ポップアップのカーソルは、カーソルの位置（打ちかけのローマ字や変換候補があるときはその後ろ）に表示される。先頭での ← と BackSpace、末尾での → と Delete、単語が空のときのこれらのキー、Home・End のくり返しは何も変えない。登録していないときの ←/→/Home/End/Delete の扱い（アプリに渡す）は変わらない。これらを、隔離した fcitx5 の E2E で、ポップアップの文字列とカーソルの位置として確かめる。 | met | .project/review/wave-1.cycle1.md — SC1; evidence: T001/AC1・AC4 の証拠のとおり。E1（criterion SC1）・E2（criterion SC1）・E6（criterion SC1）は `test_登録中の単語の端と空の単語ではカーソルキーが何も変えない` で、E3（held-out）は `e2e/test_registration_cursor.py` の `test_E3_多バイト文字を混ぜた単語でカーソルのバイト位置と文字列が崩れない` が記録された Verify 出力で passed（13件中、skip/xfail なし）。N1（criterion SC1）は `test_登録していないときのカーソルキーは今までどおりアプリに渡る` の5件で、確定表示中の Left/Right/Home/End/Delete が `赤化` を確定して ForwardKey され、既存の `e2e/test_word_registration.py`・`registration_test.cpp`・`context.rs`/`capi.rs` の既存テストは期待値の変更なしで通る（差分は追加だけ）。 |
| 登録中に、ローマ字の打ちかけ、または変換の表示・候補の選択中のときは、←/→/Home/End/Delete は何もしない。単語・打ちかけ・候補・カーソルのどれも変わらず、何も確定しない。 | met | .project/review/wave-1.cycle1.md — SC2; evidence: T001/AC2 の証拠のとおり。N2（criterion SC2）: 打ちかけ・確定表示・候補の選択中のどの状態でも CommitString は出ず、候補 `石,席` と選択位置1は変わらず、Esc で候補ウィンドウだけが閉じて登録が続く（`test_登録中の打ちかけや変換中はカーソルキーが何もせず何も確定しない`）。`move_registration_cursor`・`delete_registration_draft_forward` は `inner_is_idle` が偽なら inner に触れず false を返す（`context.rs`）。非ブロッキングの観察: `C-j` の直後（確定表示）も「変換の表示」に当たるので、別のキーで確定するまで ← などは効かない。SC2 の文言と D3 (a) どおり。 |
| Enter で、カーソルの位置に入れた文字を含めて、ポップアップに見えている単語どおりに登録される（登録した語が、その読みの第1候補になる）。Esc・Ctrl-G で登録をやめると、今までどおり登録前の表示に戻る。登録の中でさらに登録したとき（入れ子）は、段ごとに自分のカーソルを持ち、内側で登録を終えた語は外側の段のカーソルの位置に入って、外側のカーソルはその語の後ろに移る。 | met | .project/review/wave-1.cycle1.md — SC3; evidence: T001/AC3 の証拠のとおり。E4（criterion SC3）は `test_再帰登録で内側の語が外側の段のカーソルの位置に入る` と単体テスト `nested_registration_inserts_the_inner_word_at_the_outer_cursor`、E5（criterion SC3）は `test_カーソルの位置に入れた語が見えているとおりに登録され第1候補になる` で確かめられ、記録出力で passed。judgment N3: 既存の C ABI 関数の型と意味は変わっていない。`capi.rs` に `extern "C" fn` の追加・変更は無く、`fcitx5-sekka/src/sekka.h` は無変更、`sekka_context_get_preedit_cursor_pos` は型 `c_int` のまま「`sekka_context_get_preedit` が返す文字列の中のカーソルのバイト位置」という意味を保ち、登録中の値が末尾から表示のカーソルに変わっただけ（末尾で入力する限り旧来と同じ値）。cbindgen のヘッダーはリポジトリに無く生成物で、元の関数集合が同じなので差分は出ない。 |
| project Verify（`tools/tests`・cargo test・`cargo clippy --all-targets -- -D warnings`・`cargo fmt --check`・ctest・`e2e/` の pytest）が、レビュー対象 HEAD ですべて通る。 | met | .project/review/wave-1.cycle1.md — SC4 |

## Contents

- build/evidence.json
- build/verify-ledger.jsonl
- intent/INTENT.md
- plan/PLAN.md
- research/DOCS-AUDIT.md
- research/SYNTHESIS.md
- research/evidence-codebase.md
- review/FINAL.md
- review/final-gap-1.md
- review/wave-1.cycle1.md
- tasks/T001-registration-cursor.md
- tasks/T002-docs-fix.md

## Notes

- none
