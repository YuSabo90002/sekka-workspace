# Review — wave 1, cycle 1

Reviewed HEAD: 8741a1a727db4fbe862d16a7ab6983a61596116d
Review scope: final

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 2

Inspection mode: reconstructed product（verify sidecar `gsd-path-verify/wave-1-cycle-1` を 8741a1a で clean に確認。T001 の landing 0052a4a の親 = 記録 base 8b6a502、T002 の landing 8741a1a の親 = 記録 base 647b871 を `git rev-parse` で確認）。Verify の証拠は各 task の Log の orchestrator Verify と、その全出力を持つ `.project/build/verify-ledger.jsonl`（commit 0052a4a・8741a1a の2行、どちらも exit_code 0・result pass）。task Verify と project Verify は再実行していない。

## T001 — libsekka で、Ctrl-J の後のヒントのキーを元のローマ字に戻す振る舞いと取消を作り、C ABI のテストで固める: pass

- ✅ T001/AC1 — ledger（commit 0052a4a）の `cargo test --offline --lib hint_after_conversion_` が `test result: ok. 13 passed; 0 failed`（13本: staged_candidate・any_hint_body/case・held_slash・reselection・kind_switch・esc_and_ctrl_g・backspace・keeps_nothing（0件5つ）・bodies_that_take_no_hint_and_sticky_shift・focus・learns_and_registers_only_the_body_reading・shows_the_romaji_and_the_narrowed_guide・innermost_registration_step）。`grep -c 'fn hint_after_conversion_'` ≥ 8 は Verify の条件。戻す処理を外すと落ちることは差分から確認: `hint_after_conversion_from_the_staged_candidate_narrows_like_a_hint_before_it` は `;` の後に `output == ""`・`preedit == "Kandou;"` を見ており、`capi.rs` の `dispatch_input` に足した `begin_hint_after_conversion` 分岐（D-12 flush の前）が無ければ flush で 感動 が確定して落ちる。
- ✅ T001/AC2 — Verify の `git diff --quiet 5b3afa7 -- libsekka/Cargo.toml libsekka/Cargo.lock fcitx5-sekka` を含む連鎖が exit 0。ledger に全体の `cargo test` の `test result: ok. 586 passed; 0 failed; 1 ignored`（ignored の1本は base 5b3afa7 から有る `user_dict.rs:1555` の計時用 `#[ignore]`）、clippy `-D warnings`・`fmt --check` も同じ連鎖で通過。5b3afa7..8741a1a の libsekka の削除行4行はどれもテストの期待値ではない（doc コメントの言い換え2行、`handle_registration_key` の条件と `finalize_for_reset` の `None =>` 分岐の書き換え）。書き換えた既存テストは無く、Log に「なし」と記録。

Warnings (non-blocking):
- `capi.rs` の `hint_after_conversion_from_the_reselection_closes_the_window` は `for moves in [vec![], Ctrl-N, vec![]]` で、1つ目と3つ目が同じ（どちらも `select_candidate(ctx, 1)`）。コメントの「From the head of the window」の場合は単体テストでは走っていない。e2e の `test_SC2_...[開いた直後]` が同じ状態を通しているので基準は満たす。

Contract violations (blocking):
- none（変更は `files` の3ファイルと task ファイルの frontmatter `status`・`agent`・`base` と Log の追記だけ）

## T002 — 変換した後のヒントを隔離 fcitx5 の e2e で確かめ、README 日英に書く: pass

- ✅ T002/AC1 — ledger（commit 8741a1a、sidecar task-t002-verify、exit 0）の pytest `collected 110 items`・`110 passed in 258.36s`、うち `test_hint_after_conversion.py` 32件すべて通過。Walkthrough 1 は `test_SC1_Kandouを変換した後のセミコロンとaidaで間道になり候補は変換前のヒントと同じ`・`test_SC1_Waを…和になる`・`test_E1_…大文字と小文字を区別しない`・`test_E2_スラッシュで区切った本体は…` が見る（N1: `;` の後の CommitString 無し）。
- ✅ T002/AC2 — 同じ ledger の通過。`test_SC2_選び直しからのセミコロンで…`（開いた直後・Ctrl-N の後・Ctrl-K で替えて開いた）と `test_E3_Ctrl_J直後にCtrl_UIKで替えた後の…`（u・i・k）が、`;` で CommitString・ForwardKey 無し・`Kandou;`・ウィンドウが閉じ、`a` `i` `d` `a` が1字ずつローマ字になること（E4）を見る。
- ✅ T002/AC3 — 同じ ledger の通過。`test_SC3_ヒントを打っている途中のEscとCtrl_Gは…`（3つの戻り先 × Esc・Ctrl-G = 6件）と `test_E6_BackSpaceは1文字ずつ消し…` が戻り先・CommitString 無し・ForwardKey 無し・戻った後の Esc（E5）・BackSpace の後の Esc で `Kandou` が確定し Esc が1つ渡ること（E6）を見る（N3）。
- ✅ T002/AC4 — 同じ ledger の通過。`test_SC4_変換した後の絞り込みが0件のときはKandouと同じ候補`（5件、E7・E8）、`test_SC4_ヒントを付けられない本体を…`（kandou・OkonaU・Nihon `>teki`）、`test_SC4_StickyShiftKeyがセミコロンのときは…`。base と同じ出力は HintKey を空にした同じ HEAD との1キーずつの比較で見ている。base との同等は差分でも確認: 新しい経路は `begin_hint_after_conversion`（`hint_key == ch` かつ `hint::takes_hint_after_conversion` が真のときだけ）と `cancel_hint`（`hint_return` が Some のときだけ）で、sticky と同じキーのとき `hint_key` は効かない（`capi.rs:820-824`）ので、これらの本体と sticky 設定では base の経路のまま（N4）。
- ✅ T002/AC5 — 同じ ledger の通過。`test_SC5_打っている途中は打ったとおりでガイドは絞り込んだ第1候補`（`Kandou;aida`・aux `[間道]`）、`test_SC5_…学習しない`（Aida・Kandouaida の第1候補が変わらず、Kandou は 間道 に学習）、`test_SC5_…Ctrl_Rの単語登録の読みは本体の読み`（`かんどう`）、`test_E9_…リセットはセミコロンを押す前の表示を確定する`（2件、CommitString `["感動"]`）、`test_E9_…別のアプリへフォーカスが移ると何も出さない`（FocusOut で CommitString 無し）。
- ✅ T002/AC6 — 両 README の差分を読んだ: 選び直しの「表に無いキー」にヒントのキーの例外、「ヒントによる候補の絞り込み」に表の行 `Kandou` Ctrl-J `;aida` Ctrl-J → 間道 と3項目（変換した後のヒント・取消・働く範囲とフォーカス）を日英で同じ順・同じ内容で追加。`e2e/test_key_operations.py` の変更は `CHAR_KEYS` から `pytest.param(";", id="記号セミコロン")` を外し（見出しコメント 13→12）、`;` 専用のテストを足しただけで、ほかの12キーの期待値は変わらない（N6・N7）。

Warnings (non-blocking):
- README.en.md の取消の括弧書き「(感動 from the first candidate, 感動, the first candidate before reselection started, from reselection, …)」は読みにくいが、日本語版と同じ内容で食い違いは無い。

Contract violations (blocking):
- none（変更は `files` の4ファイルと task ファイルの frontmatter と Log の追記だけ。`e2e/test_hint_narrowing.py`・`e2e/conftest.py` は Verify の `git diff --quiet 5b3afa7` で不変）

## Intent coverage

### SC1 — 第1候補の表示からのヒント（キー入力）: `HintKey` が `;`（既定）で sticky shift が無効のとき、隔離した fcitx5 でフル辞書を使い、`Kandou` Ctrl-J（プリエディット 感動）→ `;` でプリエディットが `Kandou;` になり何も確定しない → `aida` で `Kandou;aida` → Ctrl-J で第1候補「間道」、もう一度 Ctrl-J で開く候補ウィンドウの候補（並びとページを含む）は `Kandou;aida` + Ctrl-J + Ctrl-J と同じ。`Wa` Ctrl-J `;heiwa` Ctrl-J の第1候補は「和」。ヒントのローマ字の大文字と小文字は区別しない（`Kandou` Ctrl-J `;Aida` Ctrl-J も「間道」）。`/` で区切った後の本体（`Linux/Nihongo` Ctrl-J → Linux が確定して 日本語 を表示）で `;` を押すと、残っていた `/Nihongo` に `;` を足した入力に戻る（`Linux` は確定済みのまま）。: pass
- ✅ SC1 の打鍵は T002/AC1 のテストが通過（110 passed）。N1 は `;` の後の CommitString・ForwardKey が無いことで、E1 は `test_E1_…`、E2 は `test_E2_…`（`Linux` だけ確定、`;` で `/Nihongo;`）で確認。
- **Surface**: キー入力（fcitx5 の入力欄のプリエディット・候補ウィンドウ・ガイド）
- **Check**: Walkthrough 1: `Kandou` Ctrl-J → `;` → `aida` → Ctrl-J → Ctrl-J → Enter、`Wa` Ctrl-J `;heiwa` Ctrl-J、`Kandou` Ctrl-J `;Aida` Ctrl-J、`Linux/Nihongo` Ctrl-J `;` Esc `;` Ctrl-J Enter（`test_SC1_*`・`test_E1_*`・`test_E2_*`）。隔離 fcitx5（`e2e/conftest.py` のハーネス、フル辞書、`SEKKA_E2E_REQUIRE_FULLDICT=1`）に DBus の ProcessKeyEvent で打鍵を送る `pytest -p no:cacheprovider test_hint_after_conversion.py test_key_operations.py test_hint_narrowing.py test_sands_sticky.py`（T002 の orchestrator Verify、sidecar task-t002-verify、ledger commit 8741a1a、レビュー対象 HEAD と同じ）
- **Observed**: 感動 → `;` でプリエディット `Kandou;`・CommitString 無し・ForwardKey 無し・ウィンドウ閉 → `Kandou;aida` → 第1候補 間道 → 候補ウィンドウの1ページ目と全ページが `Kandou;aida` Ctrl-J Ctrl-J と同じ → Enter で `["間道"]` だけ確定。和、`;Aida` で 間道（候補も同じ）、`Linux` は確定済みで `;` の後 `/Nihongo;`。すべて pass。

### SC2 — 選び直しからのヒント（キー入力）: `Kandou` Ctrl-J Ctrl-J（候補ウィンドウが開いている）→ `;` で候補ウィンドウが閉じ、プリエディットが `Kandou;` になり何も確定しない → 続けて打つ `aida` はラベル（既定 `a s d f j k l`）として働かずローマ字になり `Kandou;aida` → Ctrl-J で第1候補「間道」（候補ウィンドウは閉じている）。ページを移った後（Ctrl-N）や2つ目以降の候補を選んでいるときの `;` も同じ。Ctrl-J の直後に Ctrl-U・Ctrl-I・Ctrl-K で表示を替えた後の `;` も、元のローマ字 `Kandou;` に戻る。: pass
- ✅ SC2 の打鍵は T002/AC2 のテストが通過。N2（選んでいた候補が確定しない）・E3（Ctrl-N の後・2つ目以降・Ctrl-U/I/K の後）・E4（`a` `d` がラベルとして働かない）を確認。
- **Surface**: キー入力（fcitx5 の入力欄のプリエディット・候補ウィンドウ・ガイド）
- **Check**: Walkthrough 2: `Kandou` Ctrl-J Ctrl-J（開いた直後）・Ctrl-N の後・Ctrl-K で替えて開いた後に `;` `a` `i` `d` `a` Ctrl-J、`Kandou` Ctrl-J の後 Ctrl-U/Ctrl-I/Ctrl-K → `;aida` Ctrl-J（`test_SC2_*`・`test_E3_*`）。隔離 fcitx5（`e2e/conftest.py` のハーネス、フル辞書、`SEKKA_E2E_REQUIRE_FULLDICT=1`）に DBus の ProcessKeyEvent で打鍵を送る `pytest -p no:cacheprovider test_hint_after_conversion.py test_key_operations.py test_hint_narrowing.py test_sands_sticky.py`（T002 の orchestrator Verify、sidecar task-t002-verify、ledger commit 8741a1a、レビュー対象 HEAD と同じ）
- **Observed**: `;` で CommitString・ForwardKey 無し、プリエディット `Kandou;`、候補ウィンドウが閉じる。`a` `i` `d` `a` は1字ずつ `Kandou;a`…`Kandou;aida`（確定無し）。Ctrl-J で 間道、ウィンドウは閉じたまま。Ctrl-U/I/K で かんどう・カンドウ を表示した後も `Kandou;` に戻り 間道、確定無し。すべて pass。

### SC3 — 取消（キー入力）: 第1候補の表示から `;` `ai` まで打った（プリエディット `Kandou;ai`）ところで Esc を押すと、プリエディットが `;` を押す前の 感動 に戻り、何も確定せず、Esc はアプリへ渡らない。Ctrl-G も同じ。選び直しから `;` を押していたときは、選び直しを始める前の第1候補（感動）の表示に戻る（選び直し中の Esc と同じ）。Ctrl-U・Ctrl-I・Ctrl-K で替えていたときは替えた表示（カンドウなど）に戻る。戻った後の Esc は、今の第1候補の表示の Esc と同じに働く。BackSpace は1文字ずつ消し（`Kandou;ai` → `Kandou;a` → `Kandou;` → `Kandou`）、`;` を消した後は `;` を押す前の表示を覚えておらず、Esc は今のローマ字入力と同じく `Kandou` を文字のまま確定して Esc をアプリへ渡す。: pass
- ✅ SC3 の打鍵は T002/AC3 のテストが通過。N3（`Kandou;ai` が文字のまま確定しない）・E5・E6 を確認。
- **Surface**: キー入力（fcitx5 の入力欄のプリエディット・候補ウィンドウ・ガイド）
- **Check**: Walkthrough 3: 第1候補の表示から・選び直しの Ctrl-N の後から・Ctrl-K の後から `;ai` → Esc または Ctrl-G → Esc、`Kandou` Ctrl-J `;ai` → BackSpace ×3 → Esc（`test_SC3_*` 6件・`test_E6_*`）。隔離 fcitx5（`e2e/conftest.py` のハーネス、フル辞書、`SEKKA_E2E_REQUIRE_FULLDICT=1`）に DBus の ProcessKeyEvent で打鍵を送る `pytest -p no:cacheprovider test_hint_after_conversion.py test_key_operations.py test_hint_narrowing.py test_sands_sticky.py`（T002 の orchestrator Verify、sidecar task-t002-verify、ledger commit 8741a1a、レビュー対象 HEAD と同じ）
- **Observed**: Esc・Ctrl-G は消費され、感動（選び直しからも 感動）・カンドウ（Ctrl-K の後）に戻り、CommitString 無し・ForwardKey 無し・ウィンドウ閉。戻った後の Esc は表示中の語を確定し Esc を1つ渡す。BackSpace は `Kandou;a` → `Kandou;` → `Kandou`（確定・転送無し）、続く Esc で `["Kandou"]` が確定し Esc が1つ渡る。すべて pass。

### SC4 — 0件と働く範囲（キー入力）: `Kandou` Ctrl-J の後の `;heiwa`（重なる字が無い）・`;xyzq`（見出しが無い）・`;`（ヒントが空）・`;aid`（打ちかけ）・`;ai;da`（区切りがもう1つ）+ Ctrl-J は、どれも `Kandou` + Ctrl-J と同じ候補になる。ヒントを付けられない本体（先頭が小文字の `kandou`、送り仮名ありの `OkonaU`、接尾辞の `>teki`）を Ctrl-J で変換した後の `;` `aida` Ctrl-J は、レビュー対象の base（`5b3afa7`）と同じ出力（CommitString とプリエディット）になる。`StickyShiftKey` を `HintKey` と同じキーにしたときも、base と同じ出力になる（sticky shift が優先）。: pass
- ✅ SC4 の打鍵は T002/AC4 のテストが通過。E7・E8・N4 を確認。base と同じ出力は、同じ HEAD で HintKey を空にした出力との1キーずつの比較と、差分（新しい経路は `hint_key == ch` かつ `takes_hint_after_conversion` のときだけ、sticky と同じキーでは `hint_key` が効かない）で確認。
- **Surface**: キー入力（fcitx5 の入力欄のプリエディット・候補ウィンドウ・ガイド）
- **Check**: Walkthrough 4: `Kandou` Ctrl-J の後の `;heiwa`・`;xyzq`・`;`・`;aid`・`;ai;da` + Ctrl-J + Ctrl-J、`kandou^;aida^`・`OkonaU^;aida^`・`Nihon^>teki^;aida^` を HintKey `;` と空で比較、StickyShiftKey `semicolon` で HintKey 空と `semicolon` を比較（`test_SC4_*`）。隔離 fcitx5（`e2e/conftest.py` のハーネス、フル辞書、`SEKKA_E2E_REQUIRE_FULLDICT=1`）に DBus の ProcessKeyEvent で打鍵を送る `pytest -p no:cacheprovider test_hint_after_conversion.py test_key_operations.py test_hint_narrowing.py test_sands_sticky.py`（T002 の orchestrator Verify、sidecar task-t002-verify、ledger commit 8741a1a、レビュー対象 HEAD と同じ）
- **Observed**: 0件の5つは打っている途中が打ったとおり、第1候補 感動、候補の全体が `Kandou` Ctrl-J と同じ、確定無し。付けられない本体3つは HintKey 空と同じ出力で、`;` で表示中の語が確定しプリエディットが `;`。sticky と同じキーでは HintKey 空と同じで 間道 にならず 感動 が確定。すべて pass。

### SC5 — 表示・学習・フォーカス（キー入力）: `;` の後に打っている途中のプリエディットは打ったとおりのローマ字（`Kandou;aida`）。Ctrl-J から30秒の間に打っているときのガイドには絞り込んだ第1候補が `[間道]` の形で出る。絞り込んだ候補を確定したときの学習と、選び直し中の Ctrl-R の単語登録の読みは本体の読み（かんどう）だけを使い、ヒントの読みやつながった読みはユーザー辞書に入らない。`Kandou;ai` まで打ったところで、同じアプリの中で入力メソッドを切り替えたときや明示的なリセット（D-15）では `;` を押す前の表示（感動）が確定し、`Kandou;ai` は出ない。別のアプリへ移りうる本当のフォーカスの移動（D-14）では、第1候補の表示のときと同じく何も確定しない（C1）。: pass
- ✅ SC5 の打鍵は T002/AC5 のテストが通過。N5（ヒントの読み・つながった読みを学習しない、Ctrl-R の読みは かんどう）・E9（C1 どおり、明示的なリセットで 感動 を確定、本当の FocusOut で何も確定しない）を確認。入力メソッドの切替は fcitx5-sekka の `deactivate` が D-15 のとき `state->reset(true)` → `sekka_context_finalize_for_reset`（`fcitx5-sekka/src/sekka.cpp:236-241`）と明示的なリセットと同じ経路で、libsekka の `finalize_for_reset` は `cancel_hint` の後 `finalize_staged`（`context.rs` の差分）。
- **Surface**: キー入力（fcitx5 の入力欄のプリエディット・候補ウィンドウ・ガイド）
- **Check**: Walkthrough 5: `Kandou` Ctrl-J `;aida` のプリエディットとガイド、`Kandou^;aida^` Enter の前後で `Aida`・`Kandouaida`・`Kandou` の第1候補、`Kandou^;aida^^` Ctrl-R、`Kandou;ai`（第1候補の表示から・選び直しから）で DBus `Reset`、`Kandou^;ai` で FocusOut → FocusIn（`test_SC5_*`・`test_E9_*`）。隔離 fcitx5（`e2e/conftest.py` のハーネス、フル辞書、`SEKKA_E2E_REQUIRE_FULLDICT=1`）に DBus の ProcessKeyEvent で打鍵を送る `pytest -p no:cacheprovider test_hint_after_conversion.py test_key_operations.py test_hint_narrowing.py test_sands_sticky.py`（T002 の orchestrator Verify、sidecar task-t002-verify、ledger commit 8741a1a、レビュー対象 HEAD と同じ）
- **Observed**: プリエディット `Kandou;aida`・aux `[間道]`・確定無し。Enter で 間道 を確定した後、Aida・Kandouaida の第1候補は変わらず Kandou が 間道 になる。Ctrl-R の読みは `かんどう`・aux `登録 `。Reset で CommitString `["感動"]`・ForwardKey 無し、後に何も残らない。FocusOut で CommitString 無し・ForwardKey 無し、その後 `a` は新しい入力。すべて pass。

### SC6 — README: `fcitx5-sekka/README.md` と `fcitx5-sekka/README.en.md` の「ヒントによる候補の絞り込み」に、変換した後のヒント（第1候補の表示・選び直しの両方、`Kandou` Ctrl-J `;aida` Ctrl-J → 間道 の例）、取消（Esc・Ctrl-G・BackSpace の戻り先）、働く範囲とフォーカスが移ったときの扱いが書かれ、選び直し中のキーの説明（「表に無いキーは確定してから入る」）と食い違わない。日英は同じ内容。: pass
- ✅ 両 README の 5b3afa7..8741a1a の差分を読んだ: 「ヒントによる候補の絞り込み」に変換した後のヒント（第1候補の表示・選び直しの両方、表の行 `Kandou` Ctrl-J `;aida` Ctrl-J → 間道）、取消（Esc・Ctrl-G は `;` を押す前の表示、BackSpace は1文字ずつで `;` を消すと戻り先を捨てる）、働く範囲（付けられない本体・sticky 優先は今と同じ）とフォーカス（切替・リセットで 感動、別のアプリへ移ると何も確定しない、C1 どおり）がある。選び直しの「表に無いキーは確定してから入る」の直後にヒントのキーの例外を足しており食い違わない。T002 の Verify の `grep -qE 'Kandou.*Ctrl-J.*;aida.*Ctrl-J'` が日英とも通過。N6（judgment）: 日英の追加は同じ位置・同じ3項目・同じ例と戻り先で、内容は同じと判断した。

### SC7 — 版は変わらない（libsekka・fcitx5-sekka とも 0.12.1、SONAME `libsekka.so.0.12`）。既存のテストの期待値は変えない。唯一の例外は、Ctrl-J の後のヒントのキー（第1候補の表示・選び直しでの `;`）が表示中の語を確定するという今の動きを固定しているテストで、plan がその箇所を打鍵する箇所から探して task の files に並べたものだけを、この milestone の動きに書き換えてよい。project Verify（M020 と同じコマンド: flake のビルド・tools/tests・cargo build/cinstall/test・clippy・fmt・cmake・ctest・`e2e/` の pytest）がレビュー対象 HEAD ですべて通る。: pass
- ✅ 版: 8741a1a で `libsekka/Cargo.toml` `version = "0.12.1"`、`fcitx5-sekka/CMakeLists.txt` `project(fcitx5-sekka VERSION 0.12.1 …)`。5b3afa7..8741a1a の製品差分は7ファイル（libsekka/src の3つ・e2e の2つ・README 2つ）で、`*.toml`・`*.lock`・`CMakeLists.txt`・`*.nix` の差分は空（SONAME は版から作られ不変）。既存テスト: 変わったのは `e2e/test_key_operations.py` の `CHAR_KEYS` の `;` だけで、これは INTENT が例外として名指し、PLAN・T002 の files と Context に列挙した箇所。libsekka の既存テストの期待値の変更は無い。N7（judgment）: 差分に `xfail`・`pytest.mark.skip`・`#[ignore]` の追加は無い（grep で0件）。5b3afa7 を含むタグは base 自身を指す `milestone/020-fcitx5-sekka-0-12-1`・`mirror/fcitx5-sekka` だけで、M021 のコミット（0052a4a 以降）を含むリモートブランチは無い（`git branch -r --contains 0052a4a` が空）、task Log にも公開・push・タグの記録は無い。新しい e2e は `sekka_session_factory`（`e2e/conftest.py` の隔離ハーネス）だけを使い、`dbus-run-session`・`.config/fcitx5` の文字列は無い。project Verify（flake のビルド〜`e2e/` の pytest）は ship の `prepare-final` が走らせるもので、このレビューでは走らせていない（その句はここでは判定しない）。

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye: T001 の単体テスト `hint_after_conversion_from_the_reselection_closes_the_window` の重複ケース（非ブロック、e2e が補う）。SC7 の project Verify の句は ship の prepare-final で判定する。
