# Final Review — reused full wave

Reviewed HEAD: 3847017e7d79c2d70a67232b42cce447dd2c60af
Overall verdict: pass
Source review: .project/review/wave-1.cycle1.md
Source commit: 238425743fe3d007e261fc1504b1be3a180464ce

## Success criteria

### SC1 — 単語登録のポップアップ（隔離した fcitx5 の入力パネル）で、← と → はカーソルを1文字ずつ動かし、Home と End は単語の先頭と末尾に動かす。打ったかなと変換の結果、変換されずに入る印字可能文字はカーソルの位置に入り、カーソルはその後ろに移る。BackSpace はカーソルの前の1文字を、Delete はカーソルの後ろの1文字を消す。ポップアップのカーソルは、カーソルの位置（打ちかけのローマ字や変換候補があるときはその後ろ）に表示される。先頭での ← と BackSpace、末尾での → と Delete、単語が空のときのこれらのキー、Home・End のくり返しは何も変えない。登録していないときの ←/→/Home/End/Delete の扱い（アプリに渡す）は変わらない。これらを、隔離した fcitx5 の E2E で、ポップアップの文字列とカーソルの位置として確かめる。

- **Verdict**: met
- **Check**: Surface contract Walkthrough 1・2・3・5 を、隔離 fcitx5 の `UpdateClientSideUI` の body[0]（単語）と body[1]（カーソルのバイト位置）で行う `e2e/test_registration_cursor.py` の記録出力で確かめた（orchestrator Verify の verify.json: `test_registration_cursor.py .............`、257 passed 1 xfailed）。walkthrough の「日語→日本語」は同じ形の「火→Home→Seki C-j→石火」と E3 の「日本語…」で行われている。テストの assert をファイルで読み、各状態の期待値を確認した。
- **Observed**: empty — C-r 直後は単語 `""`・auxUp `登録 `、空の単語で ←/→/Home/End/Delete/BackSpace は単語 `""`・カーソル0のまま、何も出ない。loading — 該当なし（キーごとに同期して描き直す）。error — 打ちかけ・変換中のキーは SC2 を参照。success — `火` で ← が0、→ が3、Home が0、打ちかけ `Seki火` のカーソル4、候補 `石火` のカーソル3、`+` で `石+火` の4、End で7、末尾 BackSpace で `石+` の4、先頭 Delete で `+` の0。多バイト語でもバイト位置（18・15・12・0・3・6・10・20・16・13）と文字列が期待どおり。登録外では5キーとも ForwardKey が届く。
- **Reference**: .project/review/wave-1.cycle1.md — SC1; evidence: T001/AC1・AC4 の証拠のとおり。E1（criterion SC1）・E2（criterion SC1）・E6（criterion SC1）は `test_登録中の単語の端と空の単語ではカーソルキーが何も変えない` で、E3（held-out）は `e2e/test_registration_cursor.py` の `test_E3_多バイト文字を混ぜた単語でカーソルのバイト位置と文字列が崩れない` が記録された Verify 出力で passed（13件中、skip/xfail なし）。N1（criterion SC1）は `test_登録していないときのカーソルキーは今までどおりアプリに渡る` の5件で、確定表示中の Left/Right/Home/End/Delete が `赤化` を確定して ForwardKey され、既存の `e2e/test_word_registration.py`・`registration_test.cpp`・`context.rs`/`capi.rs` の既存テストは期待値の変更なしで通る（差分は追加だけ）。
- **Finding**: none
- **Fix direction**: none
- **Surface**: 単語登録のポップアップ（fcitx5 の入力パネル）

### SC2 — 登録中に、ローマ字の打ちかけ、または変換の表示・候補の選択中のときは、←/→/Home/End/Delete は何もしない。単語・打ちかけ・候補・カーソルのどれも変わらず、何も確定しない。

- **Verdict**: met
- **Check**: Surface contract Walkthrough 2（打ちかけの間に ← を押しても何も変わらない）と States の error を、`test_登録中の打ちかけや変換中はカーソルキーが何もせず何も確定しない` の記録出力（passed）と assert の読みで確かめた。
- **Observed**: 単語 `+#` のカーソル1で `Seki` を打つと `+Seki#`・カーソル5、5キーとも不変。`C-j` 後 `+石#`・カーソル4、5キーとも不変。`C-j C-j` で候補 `石,席`・選択1・`+席#`・カーソル4、5キーとも単語・カーソル・候補・選択位置が不変。どの段階でも CommitString・ForwardKey なし。Esc 後も auxUp は `登録 `。
- **Reference**: .project/review/wave-1.cycle1.md — SC2; evidence: T001/AC2 の証拠のとおり。N2（criterion SC2）: 打ちかけ・確定表示・候補の選択中のどの状態でも CommitString は出ず、候補 `石,席` と選択位置1は変わらず、Esc で候補ウィンドウだけが閉じて登録が続く（`test_登録中の打ちかけや変換中はカーソルキーが何もせず何も確定しない`）。`move_registration_cursor`・`delete_registration_draft_forward` は `inner_is_idle` が偽なら inner に触れず false を返す（`context.rs`）。非ブロッキングの観察: `C-j` の直後（確定表示）も「変換の表示」に当たるので、別のキーで確定するまで ← などは効かない。SC2 の文言と D3 (a) どおり。
- **Finding**: none
- **Fix direction**: none
- **Surface**: 単語登録のポップアップ（fcitx5 の入力パネル）

### SC3 — Enter で、カーソルの位置に入れた文字を含めて、ポップアップに見えている単語どおりに登録される（登録した語が、その読みの第1候補になる）。Esc・Ctrl-G で登録をやめると、今までどおり登録前の表示に戻る。登録の中でさらに登録したとき（入れ子）は、段ごとに自分のカーソルを持ち、内側で登録を終えた語は外側の段のカーソルの位置に入って、外側のカーソルはその語の後ろに移る。

- **Verdict**: met
- **Check**: Surface contract Walkthrough 4 を、`test_カーソルの位置に入れた語が見えているとおりに登録され第1候補になる`・`test_カーソルを動かしたあとの取り消しは登録前の表示に戻る[Esc]`/`[Ctrl-G]`・`test_再帰登録で内側の語が外側の段のカーソルの位置に入る`・E3 の最後の Enter の記録出力（passed）と assert の読みで確かめた。
- **Observed**: `火` の先頭に `石` を入れて見えている `石火`（カーソル3）で Enter すると CommitString `("石火",)`、次の `Sekka C-j` の client preedit が `石火`（第1候補）。E3 では `日本😀語` が見えているとおりに確定。カーソルを動かして `+火` にしたあと Esc・Ctrl-G で何も確定せず client preedit `赤化`、auxUp 空。入れ子: 外側 `火` の先頭で `Seki C-j C-r` → auxUp `せき 登録 `、内側の単語 `""`・カーソル0、`Ishi C-j` で `石`、内側 Enter で auxUp `登録 `・単語 `石火`・カーソル3、外側 Enter で `石火` だけ確定。
- **Reference**: .project/review/wave-1.cycle1.md — SC3; evidence: T001/AC3 の証拠のとおり。E4（criterion SC3）は `test_再帰登録で内側の語が外側の段のカーソルの位置に入る` と単体テスト `nested_registration_inserts_the_inner_word_at_the_outer_cursor`、E5（criterion SC3）は `test_カーソルの位置に入れた語が見えているとおりに登録され第1候補になる` で確かめられ、記録出力で passed。judgment N3: 既存の C ABI 関数の型と意味は変わっていない。`capi.rs` に `extern "C" fn` の追加・変更は無く、`fcitx5-sekka/src/sekka.h` は無変更、`sekka_context_get_preedit_cursor_pos` は型 `c_int` のまま「`sekka_context_get_preedit` が返す文字列の中のカーソルのバイト位置」という意味を保ち、登録中の値が末尾から表示のカーソルに変わっただけ（末尾で入力する限り旧来と同じ値）。cbindgen のヘッダーはリポジトリに無く生成物で、元の関数集合が同じなので差分は出ない。
- **Finding**: none
- **Fix direction**: none
- **Surface**: 単語登録のポップアップ（fcitx5 の入力パネル）

### SC4 — project Verify（`tools/tests`・cargo test・`cargo clippy --all-targets -- -D warnings`・`cargo fmt --check`・ctest・`e2e/` の pytest）が、レビュー対象 HEAD ですべて通る。

- **Verdict**: met
- **Check**: none
- **Observed**: T001/AC6 の証拠のとおり、T001 の orchestrator Verify が PLAN.md の Project verify の連鎖をすべて含んで exit 0（tools/tests 60 passed、cargo test 466 passed 1 ignored ほか全 ok、clippy・fmt 通過、ctest 86/86、E2E 257 passed 1 xfailed）。レビュー対象 HEAD `2384257` の product は base `68c4114` に T001 の patch と T002 の patch を足したもので、T002 の変更は `.md` 6本だけ。どのテストもこれらの文書を読まない（`grep -rln 'PUBLISHING\|constitution\|README' tools/tests e2e libsekka/src libsekka/tests fcitx5-sekka/test` の一致は `tools/tests/test_mirror.py:48` のコメント1行だけ）ので、HEAD でも同じ結果になる。ship の `prepare-final` が HEAD で project Verify を記録する。judgment N4: `e2e/test_registration_cursor.py` は `sekka_session_factory`（`e2e/conftest.py`）だけで fcitx5 に接続し、`dbus-run-session`・`.config/fcitx5` の文字列を含まない。`e2e/conftest.py` は無変更。1 xfailed（`test_脱落_Henkaでは変換が上位5件に含まれる`）と 1 ignored は M003 以前からの既存。
- **Reference**: .project/review/wave-1.cycle1.md — SC4
- **Finding**: none
- **Fix direction**: none
