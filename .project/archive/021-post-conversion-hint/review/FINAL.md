# Final Review — fcitx5-sekka M021（post-conversion-hint）

Reviewed HEAD: 8546bd0c5a37cc818d3ccecb625c0afe74d74339
Overall verdict: pass

## Success criteria

<!-- 証拠: project Verify は ship の prepare-final が 8546bd0 で走らせた記録（.project/build/verify-ledger.jsonl の最後の行、commit 8546bd0、exit_code 0、result pass。tools/tests 153 passed、ctest 120/120、e2e 398 passed、うち test_hint_after_conversion.py 32件）と final-gap-1.md（pass）を引用し、再実行していない。8741a1a（wave 1 のレビュー対象）から 8546bd0 までの製品差分は fcitx5-sekka/README.md と README.en.md だけ（verify sidecar で `git diff --stat 8741a1a HEAD -- . ':!.project'` を確認）。walkthrough の打鍵は e2e/conftest.py の隔離ハーネス（sekka_session_factory、自前の dbus-daemon）を通る test_hint_after_conversion.py が DBus の ProcessKeyEvent で送り、その結果を 8546bd0 の記録で確認した。 -->

### SC1 — 第1候補の表示からのヒント（キー入力）: `HintKey` が `;`（既定）で sticky shift が無効のとき、隔離した fcitx5 でフル辞書を使い、`Kandou` Ctrl-J（プリエディット 感動）→ `;` でプリエディットが `Kandou;` になり何も確定しない → `aida` で `Kandou;aida` → Ctrl-J で第1候補「間道」、もう一度 Ctrl-J で開く候補ウィンドウの候補（並びとページを含む）は `Kandou;aida` + Ctrl-J + Ctrl-J と同じ。`Wa` Ctrl-J `;heiwa` Ctrl-J の第1候補は「和」。ヒントのローマ字の大文字と小文字は区別しない（`Kandou` Ctrl-J `;Aida` Ctrl-J も「間道」）。`/` で区切った後の本体（`Linux/Nihongo` Ctrl-J → Linux が確定して 日本語 を表示）で `;` を押すと、残っていた `/Nihongo` に `;` を足した入力に戻る（`Linux` は確定済みのまま）。

- **Verdict**: met
- **Surface**: キー入力（fcitx5 の入力欄のプリエディット・候補ウィンドウ・ガイド）
- **Check**: Walkthrough 1 を隔離 fcitx5（フル辞書、`SEKKA_E2E_REQUIRE_FULLDICT=1`）に DBus の ProcessKeyEvent で行った: `Kandou` Ctrl-J → `;` → `aida` → Ctrl-J → Ctrl-J、`Wa` Ctrl-J `;heiwa` Ctrl-J、`Kandou` Ctrl-J `;Aida` Ctrl-J、`Linux/Nihongo` Ctrl-J `;`（`e2e/test_hint_after_conversion.py` の `test_SC1_Kandouを変換した後の…`・`test_SC1_Waを変換した後の…`・`test_E1_…`・`test_E2_…`。8546bd0 の project Verify の `(cd e2e && pytest …)` の記録）
- **Observed**: 8546bd0 の記録で `test_hint_after_conversion.py ................................` 32件すべて通過、全体 `398 passed`。テストが見た表示: 感動 → `;` でプリエディット `Kandou;`・CommitString 無し・ForwardKey 無し（N1）→ `Kandou;aida` → 第1候補 間道 → 候補ウィンドウの並びと全ページが `Kandou;aida` Ctrl-J Ctrl-J と同じ。`Wa` の後は 和、`;Aida` でも 間道（E1）、`Linux` は確定済みで `;` の後 `/Nihongo;`（E2）。8741a1a 以降の製品差分は README だけなので wave 1 の観測（wave-1.cycle1.md SC1）と同じ動作。
- **Reference**: .project/build/verify-ledger.jsonl（commit 8546bd0c5a37cc818d3ccecb625c0afe74d74339）、.project/review/final-gap-1.md、e2e/test_hint_after_conversion.py:286-378
- **Finding**: none
- **Fix direction**: none

### SC2 — 選び直しからのヒント（キー入力）: `Kandou` Ctrl-J Ctrl-J（候補ウィンドウが開いている）→ `;` で候補ウィンドウが閉じ、プリエディットが `Kandou;` になり何も確定しない → 続けて打つ `aida` はラベル（既定 `a s d f j k l`）として働かずローマ字になり `Kandou;aida` → Ctrl-J で第1候補「間道」（候補ウィンドウは閉じている）。ページを移った後（Ctrl-N）や2つ目以降の候補を選んでいるときの `;` も同じ。Ctrl-J の直後に Ctrl-U・Ctrl-I・Ctrl-K で表示を替えた後の `;` も、元のローマ字 `Kandou;` に戻る。

- **Verdict**: met
- **Surface**: キー入力（fcitx5 の入力欄のプリエディット・候補ウィンドウ・ガイド）
- **Check**: Walkthrough 2 を隔離 fcitx5 に DBus で行った: `Kandou` Ctrl-J Ctrl-J（開いた直後）・Ctrl-N の後・Ctrl-K で替えて開いた後の `;` `a` `i` `d` `a` Ctrl-J、Ctrl-J 直後の Ctrl-U・Ctrl-I・Ctrl-K の後の `;aida` Ctrl-J（`test_SC2_選び直しからのセミコロンで…`・`test_E3_Ctrl_J直後にCtrl_UIKで替えた後の…`、8546bd0 の project Verify の e2e の記録）
- **Observed**: 8546bd0 の記録で通過。`;` で候補ウィンドウが閉じ、プリエディット `Kandou;`、CommitString・ForwardKey 無し（N2）。`a` `i` `d` `a` はラベルとして働かず1字ずつ `Kandou;a`…`Kandou;aida`（E4）。Ctrl-J で 間道、ウィンドウは閉じたまま。Ctrl-N の後・2つ目以降・Ctrl-U/I/K の後も `Kandou;` に戻る（E3）。
- **Reference**: .project/build/verify-ledger.jsonl（commit 8546bd0）、e2e/test_hint_after_conversion.py:379-433
- **Finding**: none
- **Fix direction**: none

### SC3 — 取消（キー入力）: 第1候補の表示から `;` `ai` まで打った（プリエディット `Kandou;ai`）ところで Esc を押すと、プリエディットが `;` を押す前の 感動 に戻り、何も確定せず、Esc はアプリへ渡らない。Ctrl-G も同じ。選び直しから `;` を押していたときは、選び直しを始める前の第1候補（感動）の表示に戻る（選び直し中の Esc と同じ）。Ctrl-U・Ctrl-I・Ctrl-K で替えていたときは替えた表示（カンドウなど）に戻る。戻った後の Esc は、今の第1候補の表示の Esc と同じに働く。BackSpace は1文字ずつ消し（`Kandou;ai` → `Kandou;a` → `Kandou;` → `Kandou`）、`;` を消した後は `;` を押す前の表示を覚えておらず、Esc は今のローマ字入力と同じく `Kandou` を文字のまま確定して Esc をアプリへ渡す。

- **Verdict**: met
- **Surface**: キー入力（fcitx5 の入力欄のプリエディット・候補ウィンドウ・ガイド）
- **Check**: Walkthrough 3 を隔離 fcitx5 に DBus で行った: 第1候補の表示から・選び直しから・Ctrl-K の後から `;ai` → Esc または Ctrl-G → Esc、`Kandou` Ctrl-J `;ai` → BackSpace ×3 → Esc（`test_SC3_ヒントを打っている途中のEscとCtrl_Gは…` 6件・`test_E6_BackSpaceは1文字ずつ消し…`、8546bd0 の project Verify の e2e の記録）
- **Observed**: 8546bd0 の記録で通過。Esc・Ctrl-G は消費され、感動（第1候補の表示から・選び直しから）・カンドウ（Ctrl-K の後）に戻り、CommitString 無し・ForwardKey 無し（N3）。戻った後の Esc は第1候補の表示の Esc と同じで、取消は重ならない（E5）。BackSpace は `Kandou;a` → `Kandou;` → `Kandou`、続く Esc で `Kandou` が文字のまま確定し Esc が1つ渡る（E6）。
- **Reference**: .project/build/verify-ledger.jsonl（commit 8546bd0）、e2e/test_hint_after_conversion.py:434-495
- **Finding**: none
- **Fix direction**: none

### SC4 — 0件と働く範囲（キー入力）: `Kandou` Ctrl-J の後の `;heiwa`（重なる字が無い）・`;xyzq`（見出しが無い）・`;`（ヒントが空）・`;aid`（打ちかけ）・`;ai;da`（区切りがもう1つ）+ Ctrl-J は、どれも `Kandou` + Ctrl-J と同じ候補になる。ヒントを付けられない本体（先頭が小文字の `kandou`、送り仮名ありの `OkonaU`、接尾辞の `>teki`）を Ctrl-J で変換した後の `;` `aida` Ctrl-J は、レビュー対象の base（`5b3afa7`）と同じ出力（CommitString とプリエディット）になる。`StickyShiftKey` を `HintKey` と同じキーにしたときも、base と同じ出力になる（sticky shift が優先）。

- **Verdict**: met
- **Surface**: キー入力（fcitx5 の入力欄のプリエディット・候補ウィンドウ・ガイド）
- **Check**: Walkthrough 4 を隔離 fcitx5 に DBus で行った: `Kandou` Ctrl-J の後の `;heiwa`・`;xyzq`・`;`・`;aid`・`;ai;da` + Ctrl-J、`kandou`・`OkonaU`・`Nihon` Ctrl-J `>teki` の後の `;aida` Ctrl-J（HintKey `;` と空で1キーずつ比較）、`StickyShiftKey` を `;` にしたとき（`test_SC4_*` 3本、8546bd0 の project Verify の e2e の記録）
- **Observed**: 8546bd0 の記録で通過。0件の5つは第1候補 感動、候補の全体が `Kandou` Ctrl-J と同じ（E7・E8）。付けられない本体3つと sticky と同じキーのときは HintKey 空（base の経路）と同じ出力で、`;` で表示中の語が確定する（N4）。base と同じ経路になることは wave-1.cycle1.md の差分の確認（新しい経路は `hint_key == ch` かつ `takes_hint_after_conversion` のときだけ）があり、8741a1a 以降の libsekka の差分は無い。
- **Reference**: .project/build/verify-ledger.jsonl（commit 8546bd0）、e2e/test_hint_after_conversion.py:496-557
- **Finding**: none
- **Fix direction**: none

### SC5 — 表示・学習・フォーカス（キー入力）: `;` の後に打っている途中のプリエディットは打ったとおりのローマ字（`Kandou;aida`）。Ctrl-J から30秒の間に打っているときのガイドには絞り込んだ第1候補が `[間道]` の形で出る。絞り込んだ候補を確定したときの学習と、選び直し中の Ctrl-R の単語登録の読みは本体の読み（かんどう）だけを使い、ヒントの読みやつながった読みはユーザー辞書に入らない。`Kandou;ai` まで打ったところで、同じアプリの中で入力メソッドを切り替えたときや明示的なリセット（D-15）では `;` を押す前の表示（感動）が確定し、`Kandou;ai` は出ない。別のアプリへ移りうる本当のフォーカスの移動（D-14）では、第1候補の表示のときと同じく何も確定しない（C1）。

- **Verdict**: met
- **Surface**: キー入力（fcitx5 の入力欄のプリエディット・候補ウィンドウ・ガイド）
- **Check**: Walkthrough 5 を隔離 fcitx5 に DBus で行った: `Kandou` Ctrl-J `;aida` のプリエディットとガイド、確定の前後の `Aida`・`Kandouaida`・`Kandou` の第1候補、選び直しの Ctrl-R、`Kandou;ai` での DBus `Reset`（第1候補の表示から・選び直しから）と FocusOut → FocusIn（`test_SC5_*` 3本・`test_E9_*` 2本、8546bd0 の project Verify の e2e の記録）。入力メソッドの切替は verify sidecar で `fcitx5-sekka/src/sekka.cpp` を読み、`deactivate`（:498-510）が `state->reset(commitPendingOnDeactivate(...))` を通り、D-15 のとき `reset(true)` → `sekka_context_finalize_for_reset`（:217-241）と明示的なリセットと同じ経路であることを確認した。
- **Observed**: 8546bd0 の記録で通過。プリエディット `Kandou;aida`、aux `[間道]`、確定無し。確定の後 Aida・Kandouaida の第1候補は変わらず Kandou だけが 間道 に学習、Ctrl-R の読みは `かんどう`（N5）。Reset で CommitString `["感動"]`・`Kandou;ai` は出ない、FocusOut で CommitString・ForwardKey 無し（E9、C1 どおり）。
- **Reference**: .project/build/verify-ledger.jsonl（commit 8546bd0）、e2e/test_hint_after_conversion.py:558-644、fcitx5-sekka/src/sekka.cpp:217-241,498-510
- **Finding**: none
- **Fix direction**: none

### SC6 — README: `fcitx5-sekka/README.md` と `fcitx5-sekka/README.en.md` の「ヒントによる候補の絞り込み」に、変換した後のヒント（第1候補の表示・選び直しの両方、`Kandou` Ctrl-J `;aida` Ctrl-J → 間道 の例）、取消（Esc・Ctrl-G・BackSpace の戻り先）、働く範囲とフォーカスが移ったときの扱いが書かれ、選び直し中のキーの説明（「表に無いキーは確定してから入る」）と食い違わない。日英は同じ内容。

- **Verdict**: met
- **Check**: `git diff 5b3afa7 8546bd0 -- fcitx5-sekka/README.md fcitx5-sekka/README.en.md` を verify sidecar（8546bd0、clean）で読み、日英を段落ごとに突き合わせた（T003 で wave 1 の後に変わったため、レビュー対象 HEAD で読み直した）。
- **Observed**: 日英とも同じ4か所に足している: (1) 選び直しの「表に無いキーは確定してから入る」の直後に、ヒントのキーはヒントを付けられる本体のときの例外で、確定せずウィンドウを閉じて元のローマ字に足すという段落（ja README.md:59-61、en README.en.md:65-68）。(2) 節の冒頭に「変換した後（第1候補の表示中・選び直し中）も絞り込める」の1文。(3) 表の行 `Kandou` Ctrl-J `;aida` Ctrl-J → 間道（`Kandou;aida` + Ctrl-J と同じ候補）。(4) 箇条3つ: 変換した後のヒント（第1候補の表示・選び直し、ページ移動・2つ目以降・Ctrl-U/I/K の後、ラベルとして働かない、`/` の本体）、取消（Esc・Ctrl-G は `;` を押す前の表示へ: 感動・選び直し前の 感動・カンドウ、何も確定せず Esc は渡らない、BackSpace は1文字ずつで `;` を消すと戻り先を捨て Esc で `Kandou` を確定して渡す）、働く範囲とフォーカス（`kandou`・`OkonaU`・`>teki`・sticky と同じキーは今までどおり、切替・リセットで 感動 を確定、別のアプリへのフォーカス移動では何も確定しない）。既存の行は base と同じに戻っている（T003）。N6（judgment）: 日英の追加は同じ位置・同じ項目・同じ例と戻り先で、内容は同じと判断した。英語版の取消の括弧書き（"感動 from the first candidate, 感動, the first candidate before reselection started, from reselection, …"）は読みにくいが、日本語版と同じ3つの戻り先を述べており、内容の食い違いではない。
- **Reference**: fcitx5-sekka/README.md:59-61,169,175,199-219、fcitx5-sekka/README.en.md:65-68,200-201,207,238-266、.project/review/wave-2.cycle1.md
- **Finding**: none
- **Fix direction**: none

### SC7 — 版は変わらない（libsekka・fcitx5-sekka とも 0.12.1、SONAME `libsekka.so.0.12`）。既存のテストの期待値は変えない。唯一の例外は、Ctrl-J の後のヒントのキー（第1候補の表示・選び直しでの `;`）が表示中の語を確定するという今の動きを固定しているテストで、plan がその箇所を打鍵する箇所から探して task の files に並べたものだけを、この milestone の動きに書き換えてよい。project Verify（M020 と同じコマンド: flake のビルド・tools/tests・cargo build/cinstall/test・clippy・fmt・cmake・ctest・`e2e/` の pytest）がレビュー対象 HEAD ですべて通る。

- **Verdict**: met
- **Check**: verify sidecar（8546bd0）で `grep -nE '^version' libsekka/Cargo.toml`、`grep -n VERSION fcitx5-sekka/CMakeLists.txt`、`git diff --stat 5b3afa7 HEAD -- . ':!.project'`、`git diff 5b3afa7 HEAD -- e2e/test_key_operations.py`、`git diff 5b3afa7 HEAD | grep -E '^\+.*(xfail|mark\.skip|#\[ignore\]|dbus-run-session|\.config/fcitx5)'`、`grep -cE 'dbus-run-session|\.config/fcitx5' e2e/test_hint_after_conversion.py`、`git branch -r --contains 0052a4a`、`git tag --contains 0052a4a`。project Verify は再実行せず ledger と final-gap-1.md を引用。
- **Observed**: `version = "0.12.1"`、`project(fcitx5-sekka VERSION 0.12.1 LANGUAGES CXX)`。製品差分は7ファイル（libsekka/src の capi.rs・context.rs・hint.rs、e2e の test_hint_after_conversion.py（新規）・test_key_operations.py、README 日英）で、Cargo.toml・Cargo.lock・CMakeLists.txt・*.nix の変更は無い（SONAME は版から作られ不変）。既存テストの変更は `e2e/test_key_operations.py` の `CHAR_KEYS` から `;` を外し、`;` 専用のテストを足しただけで、これは INTENT・PLAN・T002 の files が例外として挙げた箇所。N7（judgment）: 製品差分に xfail・skip・`#[ignore]`・`dbus-run-session`・`.config/fcitx5` の追加は無い（grep の一致は .project の文書だけ）。新しい e2e は `sekka_session_factory`（`e2e/conftest.py` の隔離ハーネス）だけを使い、該当文字列は0件。`git branch -r --contains 0052a4a` と `git tag --contains 0052a4a` は空で、M021 のコミットの push・タグは無い。task の Log にも公開・push・タグの記録は無い（wave-1.cycle1.md、wave-2.cycle1.md）。project Verify は 8546bd0 で exit_code 0・result pass（tools/tests 153 passed、cargo test・clippy・fmt 通過、ctest 120/120、e2e 398 passed）。
- **Reference**: libsekka/Cargo.toml:3、fcitx5-sekka/CMakeLists.txt:2、.project/build/verify-ledger.jsonl（commit 8546bd0c5a37cc818d3ccecb625c0afe74d74339）、.project/review/final-gap-1.md
- **Finding**: none
- **Fix direction**: none
