# Review — wave 1, cycle 1

Reviewed HEAD: 45d8a8455b1879b615bdd4c29dbd52932da36f58
Review scope: final

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 1

Inspection mode: reconstructed product（sidecar は review base 45d8a84 のクリーンなチェックアウト。T001 の base ad2e751 = `0c05aea^` を確認、isolated diff は `git show 0c05aea`。45d8a84 は `.project/build/verify-ledger.jsonl` の1行だけで製品は 0c05aea と同一）。Verify の証拠は T001 Log の `orchestrator Verify` と receipt `/home/yuta/Documents/sekka-fcitx5/.git/gsd-path/dispatch/gsd-path-M007/T001/manual-2026-11-28T094744+0000/verify.json`（base ad2e751、exit_code 0）。コマンドは再実行していない。

## T001 — 登録ポップアップで打ちかけ・変換の表示・候補ウインドウがあるときのカーソルキーを、確定してから動くようにする: pass

- ✅ T001/AC1 — 実装: `libsekka/src/capi.rs:622-641` の手順4が、カーソルキー（テンキー含む、`registration_cursor_key` `capi.rs:503-512`）でまず `route_key(ctx.active_mut(), …, false)` を呼び、`absorb_registration_output()` でカーソル位置に入れてから `move_registration_cursor`／`delete_registration_draft_forward` を呼ぶ。新しい確定の道は作っていない: Selecting では `handle_selecting_key` が表に無いキーで false → `confirm()` → `dispatch_input`（`capi.rs:427-452`）、Input では D-12 の `flush_last_commit`（`capi.rs:343`）か `commit_raw_romaji`（`capi.rs:401`）。`affix_marker=false` は手順6（次の字を打ったとき、`capi.rs:658-664`）と同じなので `>` の扱いも次の字と一致する。forward 要求は捨てる（REG-02）。E2E: `e2e/test_registration_cursor.py:296` `test_登録中の打ちかけや変換中のカーソルキーは先に確定してから動く`（10キー×打ちかけ `Ka`・変換の表示「石」・候補の選択中「席」、Enter で見えている単語どおりに確定、ForwardKey なし）、`:358` フル辞書の `Go` C-j ← `Nihon` C-j Enter（← の後「語」・カーソル0、「日本語」・カーソル6、Enter で `[("日本語",)]`、続く `Sekka` C-j の第1候補が「日本語」）。単体: `capi.rs` の `registration_cursor_keys_commit_first_*` 6本（3状態×10キー、末尾と空、学習、入れ子）。N1・N2 の既存の期待値: 登録外は `test_登録していないときのカーソルキーは今までどおりアプリに渡る`（`:587`、未変更）、BackSpace・Enter・Esc・Ctrl-G のテストは未変更。receipt: `test_registration_cursor.py` 23 passed（`-rs` で SKIP 行なし、SEKKA_E2E_REQUIRE_FULLDICT=1）、E2E 全体 279 passed, 1 xfailed（既存の `test_fuzzy_search.py` の strict xfail）。
- ✅ T001/AC2 — 4本の README の単語登録の段落を差分で確認（`libsekka/README.md:42-46`、`libsekka/README.en.md:48-54`、`fcitx5-sekka/README.md:76-82`、`fcitx5-sekka/README.en.md:90-98`）。4つの禁止句は無い（改行を除いた全文の検索で、残る「何もしない」は送り仮名付きの Ctrl-R の別の文だけ）。日英とも「次の字を打ったときと同じもの（選び直しの間は選んでいる候補）をまずカーソルの位置に確定し、それから動く（Delete は後ろの1文字を消す）」、fcitx5-sekka は日英とも「語」→←→「日本」→「日本語」の例。内容はそろっている。
- ✅ T001/AC3 — receipt exit_code 0、base ad2e751 に T001 の差分を当てた sidecar で実行。中身: tools/tests 60 passed、cargo test lib 487 passed・1 ignored ほか全 ok、clippy・fmt 通過（エラー行なし）、ctest「100% tests passed, 0 tests failed out of 86」、E2E 全体「279 passed, 1 xfailed」。task Verify は Project verify の各段をすべて含む。
- ✅ 変更範囲 — 0c05aea の変更パスは task の files 8本と task ファイルだけ。task ファイルの差分は `status`・`agent`・`base` と Log の追記だけで、契約本文は変えていない。`e2e/test_word_registration.py` の変更は `(0xFF53, 0),  # Right` の1行の削除と docstring だけで、ad2e751 の修理が許した範囲（カーソルキーの行と docstring）に収まる。Tab・Ctrl-B・Alt-a の期待値は残っている。

Warnings (non-blocking):
- task Log の `orchestrator Verify` の output tail は cargo の Checking 行（stderr 側）だけで、合否の要約が出ていない。判断は receipt の stdout 全文で行った。
- 入れ子（E4）の新しい挙動は `capi.rs` の単体テスト `registration_cursor_keys_commit_first_in_the_innermost_step_only` で確かめていて、E2E では扱っていない。SC1 が E2E に求めているのは例の打鍵列で、そちらは E2E で確かめられているので、阻むものではない。

Contract violations (blocking):
- none

## Intent coverage

### SC1 — 単語登録のポップアップ（隔離した fcitx5 の入力パネル）で、ローマ字の打ちかけ・変換の表示・候補ウインドウのどれかがあるときに ←/→/Home/End（テンキーを含む）・Delete を押すと、まず、そのときポップアップの中で次の字を打った場合と同じものが、同じ扱い（学習を含む）でカーソルの位置に確定し、カーソルはその後ろに移る。続けて、そのキーが何も表示していないときと同じ動きをする（← と → は1文字、Home と End は単語の先頭と末尾、Delete はカーソルの後ろの1文字を消す）。候補ウインドウでは、そのとき選んでいる候補が確定する。例（フル辞書、学習の無い隔離プロファイル）: 読みの登録中に `Go` Ctrl-J（「語」）← `Nihon` Ctrl-J Enter と打つと、← で「語」が確定してカーソルが「語」の手前に動き、「日本」がそこに入って、「日本語」が登録される。これを隔離した fcitx5 の E2E で、ポップアップの文字列とカーソルの位置として確かめる。: pass
- ✅ ポップアップの文字列とカーソルの位置は、隔離した fcitx5 の `UpdateClientSideUI` の panel（body[0] = 単語、body[1] = カーソル）で観測している。例の打鍵列はフル辞書で skip なしに通過した（`e2e/test_registration_cursor.py:358`、receipt の 23 passed、`fulldict_db` は REQUIRE_FULLDICT=1 で skip せず fail する `conftest.py:357-362`）。学習: `registration_cursor_keys_commit_first_and_learn_like_the_next_character`（候補ウインドウで選んだ「席」が ← で確定し、user_dict の先頭になる）。E1（criterion SC1）: 2文字の打ちかけ `Ka` を確定した後の ← は 3→2（語の手前の1までは戻らない）、1文字の「石」「席」「語」の後は語の手前、Home は 0（E2E の期待値表 `:276-287` と単体テスト）。E2（criterion SC1）: 末尾での Right/End/Delete は確定のほか変えない（`registration_cursor_keys_commit_first_at_the_end_and_idle`、E2E の Right・End の行）。E3（criterion SC1）: 確定した字がカーソル位置に入ってから動く（変換の表示の → で `+Ka#石` の7、Home で `石+Ka#` の0、`capi.rs:626-640` の呼び出し順）。E4（criterion SC1）: 入れ子では内側の段だけが確定・移動し、外側のプロンプト「せき 登録 」と外側の単語は内側の Enter まで変わらない（`registration_cursor_keys_commit_first_in_the_innermost_step_only`）。E5（criterion SC1）: 何も表示していないときは M004 のまま（同じ単体テストの後半、E2E `:173`・`:229` は未変更で通過）。N1（criterion SC1）: 登録外のキーの扱いは `dispatch_input`／`route_key` を変えておらず、`test_登録していないときのカーソルキーは今までどおりアプリに渡る`（`:587`）と `test_key_operations.py`・`test_alt_passthrough.py` の期待値も未変更で通過。N2（criterion SC1）: 手順1〜3（Enter・Esc・Ctrl-G・BackSpace）のコードも、BackSpace・Enter・Esc・Ctrl-G・Ctrl-R のテストも未変更。N3（judgment）: `git diff --stat f1a7854 HEAD -- fcitx5-sekka/src libsekka/include libsekka/cbindgen.toml` は空で、変更した関数はどれも FFI でない内部関数。N5（judgment）: 期待値を変えたのは「打ちかけ・変換中のカーソルキーは何もしない」を固定していた箇所だけで（E2E の旧 `test_登録中の打ちかけや変換中はカーソルキーが何もせず何も確定しない`、`test_word_registration.py` の Right の行、capi の打ちかけ中のループ、`keys_forwarded_outside_registration_do_nothing_during_registration` の Right/Home/End/Delete の4行）、どれも新しい挙動を確かめる上のテストに置き換わっている。xfail・skip は増えていない。Tab・F1・Ctrl-B・Ctrl-M・Alt などのほかの D-177 の行は残っている。
- **Surface**: 単語登録のポップアップ（fcitx5 の入力パネル）
- **Check**: PLAN の Walkthrough 1〜3 を E2E の記録で確かめた: 1 = `e2e/test_registration_cursor.py::test_フル辞書で語を変換してから左で手前に戻り日本を入れると日本語が登録される`、2 = `test_登録中の打ちかけや変換中のカーソルキーは先に確定してから動く`（10キー × 3状態）と `test_登録中の単語の端と空の単語ではカーソルキーが何も変えない`、3 = E2E 全体（`(cd e2e && pytest -p no:cacheprovider …)`）。どれも receipt `verify.json` の記録を使い、再実行はしていない
- **Observed**: 1: `Go` C-j で panel「語」・カーソル3、← で「語」・0、`Nihon` C-j で「日本語」・6、Enter で `CommitString` が「日本語」、ForwardKey なし、次の `Sekka` C-j の第1候補が「日本語」。2: 打ちかけ・変換の表示・候補の選択中（「席」）のどれでも、キーごとの期待値表どおりの単語とバイト位置になり、候補のウインドウは閉じ、登録は続き、Enter で見えている単語どおりに確定する。末尾の →・End・Delete は確定のほか変えない。3: 279 passed, 1 xfailed（既存）で、登録外のカーソルキーと BackSpace・Enter・Esc・Ctrl-G の既存の期待値は通過した。empty の状態は M004 のとおり（`:229`）。loading・error は該当なし

### SC2 — README 4本（`libsekka/README.md`・`libsekka/README.en.md`・`fcitx5-sekka/README.md`・`fcitx5-sekka/README.en.md`）の単語登録の段落が、打ちかけ・変換の表示・選び直しの間のカーソルキーは「先に確定してから動く（Delete は後ろを消す）」と書き、「何もしない（何も確定しない）」の記述が無い。日本語版と英語版がそろっている。: pass
- ✅ 4本の段落を全文で読んだ（T001/AC2 の行の箇所）。どれも打ちかけ・変換の表示（変換中）・選び直しの間のカーソルキーを「次の字と同じものをまずカーソルの位置に確定してから動く、Delete は後ろの1文字を消す」と書き、「何もしない（何も確定しない）」の記述は無い。N6（judgment）: 実装（`capi.rs:622-641`: 確定はカーソル位置へ入り、カーソルはその後ろへ移ってから動く。候補ウインドウでは選んでいる候補）と一致する。fcitx5-sekka の例「語」→ ← →「日本」=「日本語」は E2E `:358` で観測した挙動と同じ。日英とも同じ文の構造と同じ例で、内容はそろっている。
- **Surface**: README（libsekka・fcitx5-sekka の日英）
- **Check**: `git -C <SIDECAR> show 0c05aea -- '*README*'` と、4本の README の改行を除いた全文での「何もしない」「do nothing」「何も確定しない」「nothing is committed」の検索（python）。PLAN Walkthrough 1 のとおり単語登録の段落を読んだ
- **Observed**: libsekka/README.md・README.en.md は「ローマ字の打ちかけや変換中」／"While romaji is half-typed or a conversion is in progress" に続けて、まず確定してから動く（選び直しの間は選んでいる候補、Delete は後ろを消す）と書く。fcitx5-sekka/README.md・README.en.md は同じ内容に「語」→「日本語」の例を加え、登録外は今までどおりアプリへ渡ると書く。禁止句の検索で残ったのは fcitx5-sekka/README.md の「送り仮名付きの変換では Ctrl-R は何もしない」（別の機能の文）だけ。success の状態を確かめた。empty・loading・error は該当なし

### SC3 — project Verify（`tools/tests`・cargo build/cinstall/test・`cargo clippy --all-targets -- -D warnings`・`cargo fmt --check`・cmake・ctest・`e2e/` の pytest）が、レビュー対象 HEAD ですべて通る。: pass
- ✅ receipt（exit_code 0、base ad2e751 + T001 の差分 = 製品として 45d8a84 と同じ。45d8a84 は `.project/` の ledger の1行だけ）: tools/tests 60 passed、cargo build/cinstall、cargo test（lib 487 passed、ほかの test バイナリもすべて ok）、clippy `-D warnings`・`cargo fmt --check` 通過、cmake・ビルド・install、ctest 86/86、E2E 全体 279 passed + 1 xfailed（M006 と同じ既存の strict xfail）。N4（judgment）: `e2e/conftest.py` は変えておらず、追加した E2E は `sekka_session_factory`（隔離ハーネス）だけを通る。`dbus-run-session` は e2e の中でコメントと不変条件のテストにしか出てこず、`~/.config/fcitx5` への書き込みは無い。N5（judgment）: SC1 の項のとおり、xfail・skip の追加も期待値の緩めも無い。

## Fixed since last cycle

- none（cycle 1）

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye: task Log の orchestrator Verify の tail が cargo の stderr だけで合否が見えない（receipt の stdout で確かめた）。E4 は単体テストだけで確かめていて E2E には無い（SC1 が E2E に求める範囲の外）
