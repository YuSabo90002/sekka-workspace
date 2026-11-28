# Review — wave 1, cycle 1

Reviewed HEAD: 238425743fe3d007e261fc1504b1be3a180464ce
Review scope: final

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 2

Inspection mode: reconstructed product（brief の verify sidecar `wave-1-cycle-1` は HEAD `2384257`。T002 の landing `f61fb3e` の親 = 記録 base `68c4114`。T001 の landing `87df59c` の親は `f61fb3e` だが、`87df59c^..87df59c` の差分は T001 の `files` 5件と自 task ファイルだけで、T002 の files と互いに素なので、記録 base `68c4114` に T001 の patch だけを当てたものと同じ product になる。`87df59c..2384257` は `.project/build/verify-ledger.jsonl` の1行だけ）。task Verify・project Verify は再実行していない。証拠は各 task Log の orchestrator Verify と `.git/gsd-path/dispatch/gsd-path-M004/T00N/manual-*/verify.json`（どちらも exit_code 0、base `68c4114`、cwd は `task/T00N` の isolate）。ledger には T002 の行だけがあり、T001 は log-only（verify.json と Log の記録で受け入れた）。

## T001 — 単語登録のポップアップでカーソルを動かせるようにし、入力・変換・削除をカーソルの位置で行う: pass

- ✅ T001/AC1 — `libsekka/src/context.rs` の `RegistrationSession.cursor`（`char` 単位、`begin_registration` で 0）、`insert_at_cursor`（`push_registration_draft`・`absorb_registration_output`・`finish_registration` の挿入はすべてここを通る）、`pop_registration_draft`（カーソルの前を消す、先頭では false）、`delete_registration_draft_forward`（後ろを消す、末尾では false）、`move_registration_cursor`（Left/Right/Home/End、動かなければ false）。`libsekka/src/capi.rs` の `handle_registration_key` 手順4が修飾なしの 0xFF51/0xFF53/0xFF50/0xFF57/0xFFFF（とテンキーの同じキー）を `would_forward_outside_registration` の前で扱い、何も forward しない。`fcitx5-sekka/src/sekka.cpp:375-407` の2経路が `setCursor(wordCursor)`（`sekka_context_get_preedit_cursor_pos` の値、範囲外は末尾）。E2E `e2e/test_registration_cursor.py` の `test_登録中の矢印とHomeEndでカーソルが動き入力と削除はカーソルの位置で行う`（← → Home End、打ちかけ「Seki火」でカーソル4、候補「石火」でカーソル3、`+` が「石+火」の4に入る、末尾 BackSpace・途中 BackSpace・先頭/途中 Delete）、`test_登録中の単語の端と空の単語ではカーソルキーが何も変えない`（E1・E2・E6）、`test_登録していないときのカーソルキーは今までどおりアプリに渡る`（N1、5キーで `赤化` の CommitString と ForwardKey）。orchestrator Verify（verify.json stdout）: `test_registration_cursor.py .............`（13件）、対象2ファイル 37 passed、E2E 全体 257 passed 1 xfailed。`e2e/test_word_registration.py` は無変更（`git diff 68c4114 87df59c -- e2e/test_word_registration.py` が空）。
- ✅ T001/AC2 — `RegistrationSession::inner_is_idle`（Input 状態・ローマ字バッファ空・preedit 空・`last_commit` なし・候補なし）が偽のとき `move_registration_cursor`・`delete_registration_draft_forward` は何もせず false を返し、`confirm` も `flush` も呼ばない。E2E `test_登録中の打ちかけや変換中はカーソルキーが何もせず何も確定しない` が、打ちかけ（`+Seki#` カーソル5）・変換の表示（`+石#` カーソル4）・候補の選択中（`+席#`、候補 `石,席`、選択位置1）で5キーを押しても単語・カーソル・候補・選択位置が変わらず CommitString/ForwardKey が出ないことを確かめる。単体テスト `context::tests::registration_cursor_does_nothing_while_the_inner_step_is_busy` と `capi::tests::registration_cursor_keys_move_insert_and_report_byte_positions`（`にKa+` で5キーが不変）が Verify 出力で ok。
- ✅ T001/AC3 — E2E `test_カーソルの位置に入れた語が見えているとおりに登録され第1候補になる`（「火」の前に「石」を入れ、Enter の CommitString が `("石火",)`、続く `Sekka C-j` の client preedit が `石火`＝E5）、`test_カーソルを動かしたあとの取り消しは登録前の表示に戻る[Esc]`・`[Ctrl-G]`（何も出さず client preedit `赤化`、auxUp 空）、`test_再帰登録で内側の語が外側の段のカーソルの位置に入る`（内側の段は単語空・カーソル0、内側 Enter 後 `石火` でカーソル3、外側 Enter で `石火` だけ確定＝E4）。単体テスト `nested_registration_inserts_the_inner_word_at_the_outer_cursor`（ユーザー辞書の `せっか` の先頭が `石火`）が ok。
- ✅ T001/AC4 — E3 held-out `test_E3_多バイト文字を混ぜた単語でカーソルのバイト位置と文字列が崩れない` は 日本語・かな・＃・😀（4バイト）を混ぜ、Left で 18→15、Delete・BackSpace 後 15/12、Home 0、Right 3/6、途中に 😀 の候補を入れてカーソル10、End 20、末尾の 😀 の前 16、BackSpace 13、末尾 Delete 13、Enter で `日本😀語` を確定、と各キーのあとの文字列とバイト位置を assert する。Verify 出力で13件すべて passed、Verify 先頭の grep で skip/xfail 無し。`capi::tests::registration_cursor_keys_move_insert_and_report_byte_positions`（`にほん+` で 10→9→0→3…）、`context::tests::registration_cursor_moves_by_code_point_over_multibyte_text`（`日本語＃😀` で 16→12→9…）、GoogleTest `SekkaRegistrationTest.LeftMovesTheCursorIntoTheMiddleOfTheWord`（`にほん+` で 10→6、`#` 挿入で `にほ#ん+` の7）が ok / Passed。
- ✅ T001/AC5 — `capi.rs` の差分に `extern "C" fn` の追加・変更は無い（`git diff 68c4114 87df59c -- libsekka/src/capi.rs | grep -E '^[+-].*extern "C" fn'` が空）。`fcitx5-sekka/src/sekka.h` は無変更（最後の変更は `3b26a42`）。`sekka_context_get_preedit_cursor_pos` の型は `(*mut SekkaContextFfi) -> c_int` のまま、意味は doc のとおり「`sekka_context_get_preedit` が返す文字列の中のカーソルのバイト位置」で、登録中は `registration_cursor_byte_pos`、登録外は今までどおり `get_preedit().len()`。
- ✅ T001/AC6 — orchestrator Verify（isolate `gsd-path-task/T001`、base `68c4114`、exit_code 0、regressions `[]`）が project Verify の連鎖をすべて含む: tools/tests 60 passed、cargo test 466 passed 1 ignored（ほか 21・14・3・18・1 passed）、clippy `-D warnings`・`cargo fmt --check` 通過、ctest `100% tests passed, 0 tests failed out of 86`、E2E 全体 257 passed 1 xfailed。

判断を求められた点（非ブロッキングの観察）:
- `romaji C-j` の直後は確定表示（staged candidate）になるので、←/→/Home/End/Delete は別のキーで確定するまで何もしない（E2E は `+ BackSpace` で内側を空にしている）。SC2 が「変換の表示」中は何もしないと明記し、ユーザーの裁定 D3 (a) と一致する。挙動として正しいが、使い勝手としては「変換した直後に ← が効かない」と感じうる点を記録しておく。
- テンキーの KP_Left/KP_Right/KP_Home/KP_End/KP_Delete も扱う（Approach が coder に任せた範囲で、Log に記載あり）。Shift 付きはカーソルキーとして扱い、Ctrl/Alt/Super 付きは今までどおり手順5で何もしない（`modified_cursor_keys_during_registration_change_nothing`）。

Warnings (non-blocking):
- `context.rs` の `push_registration_draft` の doc に「but always appending since there is no per-key commit to attach to here」、`capi.rs` 手順6のコメントに「a printable-ASCII miss appends to the word」が残り、カーソル位置への挿入になった今の挙動と言い回しが合わない（英語コメントのみ、挙動・テストへの影響なし）。
- 言語規定: `libsekka/`・`fcitx5-sekka/` 内の追加コメントは英語、`e2e/test_registration_cursor.py` のテスト名・docstring・コメントは日本語で、規定どおり。

Contract violations (blocking):
- none。変更パスは `files` の5件と自 task ファイル（`status`・`agent`・`base` と Log の追記のみ）。E2E は `sekka_session_factory`（`e2e/conftest.py` の隔離ハーネス）だけを使い、`dbus-run-session`・`.config/fcitx5` の文字列はファイルに無い。

## T002 — 文書監査で fix-doc と裁定した憲章・PUBLISHING.md・公開 README の食い違いを直す: pass

- ✅ T002/AC1 — `git show f61fb3e -- .specify/memory/constitution.md`: `本リポジトリ（sekka-workspace）`（#1）、「開発の管理…はGSD Pathのパイプラインとして本メタリポジトリの`.project/`に一元化」と `specs/`・`.planning/` を凍結履歴と明記（#2）、構成図の根が `sekka-workspace/` で `.specify/memory/`・`.project/`・`.planning/ ・ specs/`・`e2e/`・`tools/` を含む（#3）、`README.en.md` を言語規定の例外として日本語版と同じ内容に保つ MUST を追加（#7）。
- ✅ T002/AC2 — 原則 II が「統合テストは、隔離した fcitx5 に DBus で接続する `e2e/` の pytest（`e2e/conftest.py` の隔離ハーネス）で満たす」、理由の三層に `e2e/` を追加、品質ゲート表の統合テストが「`e2e/`（隔離した fcitx5 に DBus で接続）で全通過」（#4）。原則 III が「変換キーはユーザーが設定可能でなければならない（MUST）。ほかの独自バインディング（Ctrl-R・Ctrl-G・選び直しのキー等）は文書化しなければならない（MUST）」（#5）。末尾 `**Version**: 6.1.0 | … | **Last Amended**: 2026-11-28`、同期影響レポートも 6.0.0 → 6.1.0。趣旨（三層、グローバル既定と競合しない、日本語話者）は保たれている。
- ✅ T002/AC3 — `PUBLISHING.md:23-31`: `pub/libsekka`・`pub/fcitx5-sekka` は「公開リポジトリの現在の先頭を指す（2回目以降の公開で進む）」、確かめ方が `git rev-list --max-parents=0 pub/libsekka`（#9）。sidecar で `git rev-list --max-parents=0 pub/libsekka` → `ae9257e…`（Log と一致）。`--no-tags` の行は orchestrator Verify の grep で残っていることを確認済み（差分にも触れていない）。
- ✅ T002/AC4 — sidecar で `grep -nE '\bv1\.[0-5]\b'` を公開 README 4本にかけて一致0（rc=1）。版の対応の根拠を再確認: `git log --no-walk --date=short` で v1.3=2055432 と v0.4.0=7843b89 が 2026-10-01、v1.4=7638df9 と v0.5.0=bd48c25 が 2026-10-03、v1.0=c4e4518 と v0.1.0=e20bfa6 が 2026-09-26。`git merge-base --is-ancestor v1.4 v0.5.0` → 0、`v1.4 v0.4.0` → 1。`git grep -nF 'rule!("wi"'` は公開 libsekka 0.4.0 `8c86faf` で `ゐ`、0.5.0 `8b37039` で `うぃ`。`b980abc`（公開 fcitx5-sekka 0.2.0）で `kLegacyDefaultDictionaryPath` が「v1.0 default」を旧既定値として扱う。よって v1.4→0.5.0、v1.3→0.4.0、v1.0→0.1.0 の置き換えは正しく、Log にコマンドと出力がある。日英4本は同じ置き換えでそろい、挙動の説明は変わっていない。DOCS-AUDIT User rulings の fix-doc 行 #1〜5・7・9・10・12・14・15（Planned T002）がすべて対応し、accept-drift の #6・8・11・13 には触れていない。

Warnings (non-blocking):
- 憲章の題名「sekka-fcitx5 憲章」はプロジェクト名として残した（Log に記載）。#1 の裁定は「リポジトリ名を揃える」で、本文のリポジトリ名は `sekka-workspace` になっているので範囲内。

Contract violations (blocking):
- none。変更パスは `files` の6件と自 task ファイル（`status`・`agent`・`base` と Log の追記のみ）。

## Intent coverage

### SC1 — 単語登録のポップアップ（隔離した fcitx5 の入力パネル）で、← と → はカーソルを1文字ずつ動かし、Home と End は単語の先頭と末尾に動かす。打ったかなと変換の結果、変換されずに入る印字可能文字はカーソルの位置に入り、カーソルはその後ろに移る。BackSpace はカーソルの前の1文字を、Delete はカーソルの後ろの1文字を消す。ポップアップのカーソルは、カーソルの位置（打ちかけのローマ字や変換候補があるときはその後ろ）に表示される。先頭での ← と BackSpace、末尾での → と Delete、単語が空のときのこれらのキー、Home・End のくり返しは何も変えない。登録していないときの ←/→/Home/End/Delete の扱い（アプリに渡す）は変わらない。これらを、隔離した fcitx5 の E2E で、ポップアップの文字列とカーソルの位置として確かめる。: pass
- ✅ T001/AC1・AC4 の証拠のとおり。E1（criterion SC1）・E2（criterion SC1）・E6（criterion SC1）は `test_登録中の単語の端と空の単語ではカーソルキーが何も変えない` で、E3（held-out）は `e2e/test_registration_cursor.py` の `test_E3_多バイト文字を混ぜた単語でカーソルのバイト位置と文字列が崩れない` が記録された Verify 出力で passed（13件中、skip/xfail なし）。N1（criterion SC1）は `test_登録していないときのカーソルキーは今までどおりアプリに渡る` の5件で、確定表示中の Left/Right/Home/End/Delete が `赤化` を確定して ForwardKey され、既存の `e2e/test_word_registration.py`・`registration_test.cpp`・`context.rs`/`capi.rs` の既存テストは期待値の変更なしで通る（差分は追加だけ）。
- **Surface**: 単語登録のポップアップ（fcitx5 の入力パネル）
- **Check**: Surface contract Walkthrough 1・2・3・5 を、隔離 fcitx5 の `UpdateClientSideUI` の body[0]（単語）と body[1]（カーソルのバイト位置）で行う `e2e/test_registration_cursor.py` の記録出力で確かめた（orchestrator Verify の verify.json: `test_registration_cursor.py .............`、257 passed 1 xfailed）。walkthrough の「日語→日本語」は同じ形の「火→Home→Seki C-j→石火」と E3 の「日本語…」で行われている。テストの assert をファイルで読み、各状態の期待値を確認した。
- **Observed**: empty — C-r 直後は単語 `""`・auxUp `登録 `、空の単語で ←/→/Home/End/Delete/BackSpace は単語 `""`・カーソル0のまま、何も出ない。loading — 該当なし（キーごとに同期して描き直す）。error — 打ちかけ・変換中のキーは SC2 を参照。success — `火` で ← が0、→ が3、Home が0、打ちかけ `Seki火` のカーソル4、候補 `石火` のカーソル3、`+` で `石+火` の4、End で7、末尾 BackSpace で `石+` の4、先頭 Delete で `+` の0。多バイト語でもバイト位置（18・15・12・0・3・6・10・20・16・13）と文字列が期待どおり。登録外では5キーとも ForwardKey が届く。

### SC2 — 登録中に、ローマ字の打ちかけ、または変換の表示・候補の選択中のときは、←/→/Home/End/Delete は何もしない。単語・打ちかけ・候補・カーソルのどれも変わらず、何も確定しない。: pass
- ✅ T001/AC2 の証拠のとおり。N2（criterion SC2）: 打ちかけ・確定表示・候補の選択中のどの状態でも CommitString は出ず、候補 `石,席` と選択位置1は変わらず、Esc で候補ウィンドウだけが閉じて登録が続く（`test_登録中の打ちかけや変換中はカーソルキーが何もせず何も確定しない`）。`move_registration_cursor`・`delete_registration_draft_forward` は `inner_is_idle` が偽なら inner に触れず false を返す（`context.rs`）。非ブロッキングの観察: `C-j` の直後（確定表示）も「変換の表示」に当たるので、別のキーで確定するまで ← などは効かない。SC2 の文言と D3 (a) どおり。
- **Surface**: 単語登録のポップアップ（fcitx5 の入力パネル）
- **Check**: Surface contract Walkthrough 2（打ちかけの間に ← を押しても何も変わらない）と States の error を、`test_登録中の打ちかけや変換中はカーソルキーが何もせず何も確定しない` の記録出力（passed）と assert の読みで確かめた。
- **Observed**: 単語 `+#` のカーソル1で `Seki` を打つと `+Seki#`・カーソル5、5キーとも不変。`C-j` 後 `+石#`・カーソル4、5キーとも不変。`C-j C-j` で候補 `石,席`・選択1・`+席#`・カーソル4、5キーとも単語・カーソル・候補・選択位置が不変。どの段階でも CommitString・ForwardKey なし。Esc 後も auxUp は `登録 `。

### SC3 — Enter で、カーソルの位置に入れた文字を含めて、ポップアップに見えている単語どおりに登録される（登録した語が、その読みの第1候補になる）。Esc・Ctrl-G で登録をやめると、今までどおり登録前の表示に戻る。登録の中でさらに登録したとき（入れ子）は、段ごとに自分のカーソルを持ち、内側で登録を終えた語は外側の段のカーソルの位置に入って、外側のカーソルはその語の後ろに移る。: pass
- ✅ T001/AC3 の証拠のとおり。E4（criterion SC3）は `test_再帰登録で内側の語が外側の段のカーソルの位置に入る` と単体テスト `nested_registration_inserts_the_inner_word_at_the_outer_cursor`、E5（criterion SC3）は `test_カーソルの位置に入れた語が見えているとおりに登録され第1候補になる` で確かめられ、記録出力で passed。judgment N3: 既存の C ABI 関数の型と意味は変わっていない。`capi.rs` に `extern "C" fn` の追加・変更は無く、`fcitx5-sekka/src/sekka.h` は無変更、`sekka_context_get_preedit_cursor_pos` は型 `c_int` のまま「`sekka_context_get_preedit` が返す文字列の中のカーソルのバイト位置」という意味を保ち、登録中の値が末尾から表示のカーソルに変わっただけ（末尾で入力する限り旧来と同じ値）。cbindgen のヘッダーはリポジトリに無く生成物で、元の関数集合が同じなので差分は出ない。
- **Surface**: 単語登録のポップアップ（fcitx5 の入力パネル）
- **Check**: Surface contract Walkthrough 4 を、`test_カーソルの位置に入れた語が見えているとおりに登録され第1候補になる`・`test_カーソルを動かしたあとの取り消しは登録前の表示に戻る[Esc]`/`[Ctrl-G]`・`test_再帰登録で内側の語が外側の段のカーソルの位置に入る`・E3 の最後の Enter の記録出力（passed）と assert の読みで確かめた。
- **Observed**: `火` の先頭に `石` を入れて見えている `石火`（カーソル3）で Enter すると CommitString `("石火",)`、次の `Sekka C-j` の client preedit が `石火`（第1候補）。E3 では `日本😀語` が見えているとおりに確定。カーソルを動かして `+火` にしたあと Esc・Ctrl-G で何も確定せず client preedit `赤化`、auxUp 空。入れ子: 外側 `火` の先頭で `Seki C-j C-r` → auxUp `せき 登録 `、内側の単語 `""`・カーソル0、`Ishi C-j` で `石`、内側 Enter で auxUp `登録 `・単語 `石火`・カーソル3、外側 Enter で `石火` だけ確定。

### SC4 — project Verify（`tools/tests`・cargo test・`cargo clippy --all-targets -- -D warnings`・`cargo fmt --check`・ctest・`e2e/` の pytest）が、レビュー対象 HEAD ですべて通る。: pass
- ✅ T001/AC6 の証拠のとおり、T001 の orchestrator Verify が PLAN.md の Project verify の連鎖をすべて含んで exit 0（tools/tests 60 passed、cargo test 466 passed 1 ignored ほか全 ok、clippy・fmt 通過、ctest 86/86、E2E 257 passed 1 xfailed）。レビュー対象 HEAD `2384257` の product は base `68c4114` に T001 の patch と T002 の patch を足したもので、T002 の変更は `.md` 6本だけ。どのテストもこれらの文書を読まない（`grep -rln 'PUBLISHING\|constitution\|README' tools/tests e2e libsekka/src libsekka/tests fcitx5-sekka/test` の一致は `tools/tests/test_mirror.py:48` のコメント1行だけ）ので、HEAD でも同じ結果になる。ship の `prepare-final` が HEAD で project Verify を記録する。judgment N4: `e2e/test_registration_cursor.py` は `sekka_session_factory`（`e2e/conftest.py`）だけで fcitx5 に接続し、`dbus-run-session`・`.config/fcitx5` の文字列を含まない。`e2e/conftest.py` は無変更。1 xfailed（`test_脱落_Henkaでは変換が上位5件に含まれる`）と 1 ignored は M003 以前からの既存。

## Fixed since last cycle

- none（cycle 1）

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye: 変換直後（確定表示）は ←/→ などが効かず、別のキーで確定するまで待つ（SC2・D3 (a) どおり、非ブロッキング）。`push_registration_draft` の doc と capi 手順6のコメントに「append」の言い回しが残る（英語コメントのみ）。
