# Archive — 007-registration-cursor-after-convert

Milestone: registration-cursor-after-convert
Shipped: 2026-11-28
Final verdict: all criteria met; project verify passed
Waves: 1  Tasks: 1 done / 1 total  Review cycles used: 1
Carried forward: none

## Success criteria at ship

| Criterion | Verdict | Evidence |
|-----------|---------|----------|
| 単語登録のポップアップ（隔離した fcitx5 の入力パネル）で、ローマ字の打ちかけ・変換の表示・候補ウインドウのどれかがあるときに ←/→/Home/End（テンキーを含む）・Delete を押すと、まず、そのときポップアップの中で次の字を打った場合と同じものが、同じ扱い（学習を含む）でカーソルの位置に確定し、カーソルはその後ろに移る。続けて、そのキーが何も表示していないときと同じ動きをする（← と → は1文字、Home と End は単語の先頭と末尾、Delete はカーソルの後ろの1文字を消す）。候補ウインドウでは、そのとき選んでいる候補が確定する。例（フル辞書、学習の無い隔離プロファイル）: 読みの登録中に `Go` Ctrl-J（「語」）← `Nihon` Ctrl-J Enter と打つと、← で「語」が確定してカーソルが「語」の手前に動き、「日本」がそこに入って、「日本語」が登録される。これを隔離した fcitx5 の E2E で、ポップアップの文字列とカーソルの位置として確かめる。 | met | .project/review/wave-1.cycle1.md — SC1; evidence: ポップアップの文字列とカーソルの位置は、隔離した fcitx5 の `UpdateClientSideUI` の panel（body[0] = 単語、body[1] = カーソル）で観測している。例の打鍵列はフル辞書で skip なしに通過した（`e2e/test_registration_cursor.py:358`、receipt の 23 passed、`fulldict_db` は REQUIRE_FULLDICT=1 で skip せず fail する `conftest.py:357-362`）。学習: `registration_cursor_keys_commit_first_and_learn_like_the_next_character`（候補ウインドウで選んだ「席」が ← で確定し、user_dict の先頭になる）。E1（criterion SC1）: 2文字の打ちかけ `Ka` を確定した後の ← は 3→2（語の手前の1までは戻らない）、1文字の「石」「席」「語」の後は語の手前、Home は 0（E2E の期待値表 `:276-287` と単体テスト）。E2（criterion SC1）: 末尾での Right/End/Delete は確定のほか変えない（`registration_cursor_keys_commit_first_at_the_end_and_idle`、E2E の Right・End の行）。E3（criterion SC1）: 確定した字がカーソル位置に入ってから動く（変換の表示の → で `+Ka#石` の7、Home で `石+Ka#` の0、`capi.rs:626-640` の呼び出し順）。E4（criterion SC1）: 入れ子では内側の段だけが確定・移動し、外側のプロンプト「せき 登録 」と外側の単語は内側の Enter まで変わらない（`registration_cursor_keys_commit_first_in_the_innermost_step_only`）。E5（criterion SC1）: 何も表示していないときは M004 のまま（同じ単体テストの後半、E2E `:173`・`:229` は未変更で通過）。N1（criterion SC1）: 登録外のキーの扱いは `dispatch_input`／`route_key` を変えておらず、`test_登録していないときのカーソルキーは今までどおりアプリに渡る`（`:587`）と `test_key_operations.py`・`test_alt_passthrough.py` の期待値も未変更で通過。N2（criterion SC1）: 手順1〜3（Enter・Esc・Ctrl-G・BackSpace）のコードも、BackSpace・Enter・Esc・Ctrl-G・Ctrl-R のテストも未変更。N3（judgment）: `git diff --stat f1a7854 HEAD -- fcitx5-sekka/src libsekka/include libsekka/cbindgen.toml` は空で、変更した関数はどれも FFI でない内部関数。N5（judgment）: 期待値を変えたのは「打ちかけ・変換中のカーソルキーは何もしない」を固定していた箇所だけで（E2E の旧 `test_登録中の打ちかけや変換中はカーソルキーが何もせず何も確定しない`、`test_word_registration.py` の Right の行、capi の打ちかけ中のループ、`keys_forwarded_outside_registration_do_nothing_during_registration` の Right/Home/End/Delete の4行）、どれも新しい挙動を確かめる上のテストに置き換わっている。xfail・skip は増えていない。Tab・F1・Ctrl-B・Ctrl-M・Alt などのほかの D-177 の行は残っている。 |
| README 4本（`libsekka/README.md`・`libsekka/README.en.md`・`fcitx5-sekka/README.md`・`fcitx5-sekka/README.en.md`）の単語登録の段落が、打ちかけ・変換の表示・選び直しの間のカーソルキーは「先に確定してから動く（Delete は後ろを消す）」と書き、「何もしない（何も確定しない）」の記述が無い。日本語版と英語版がそろっている。 | met | .project/review/wave-1.cycle1.md — SC2; evidence: 4本の段落を全文で読んだ（T001/AC2 の行の箇所）。どれも打ちかけ・変換の表示（変換中）・選び直しの間のカーソルキーを「次の字と同じものをまずカーソルの位置に確定してから動く、Delete は後ろの1文字を消す」と書き、「何もしない（何も確定しない）」の記述は無い。N6（judgment）: 実装（`capi.rs:622-641`: 確定はカーソル位置へ入り、カーソルはその後ろへ移ってから動く。候補ウインドウでは選んでいる候補）と一致する。fcitx5-sekka の例「語」→ ← →「日本」=「日本語」は E2E `:358` で観測した挙動と同じ。日英とも同じ文の構造と同じ例で、内容はそろっている。 |
| project Verify（`tools/tests`・cargo build/cinstall/test・`cargo clippy --all-targets -- -D warnings`・`cargo fmt --check`・cmake・ctest・`e2e/` の pytest）が、レビュー対象 HEAD ですべて通る。 | met | .project/review/wave-1.cycle1.md — SC3 |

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
- tasks/T001-cursor-keys-commit-first.md

## Notes

- none
