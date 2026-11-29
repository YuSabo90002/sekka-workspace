# Review — wave 1, cycle 1

Repo root: /home/yuta/Documents/sekka-fcitx5
Reviewed HEAD: 890f1f5c585c176cbdacc152ff7e7e1e8e5eb32b
Review scope: final

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 2

## T001 — libsekka にヒントによる候補の絞り込みと、ヒントのキーを渡す C ABI を入れ、版を 0.9.0 にする: pass

検査の形: reconstructed product（sidecar はレビュー base `890f1f5` で、T001 の product ファイルは landing `cfc1c18` の blob と同じ）。landing `cfc1c18` の親は task の `base` `87977f7` と一致。Verify の証拠は orchestrator の isolated Verify（`/home/yuta/Documents/sekka-fcitx5/.git/gsd-path/dispatch/gsd-path-M012/T001/attempt-1/verify.json`、ledger `result: pass`、exit 0）。

- ✅ T001/AC1 — `libsekka/src/capi.rs` に `pub unsafe extern "C" fn sekka_context_set_hint_key(ctx: *mut SekkaContextFfi, hint_keysym: u32) -> c_int`、NULL で 0、本体は `catch_unwind(...).unwrap_or(0)`。`sekka_context_set_key_options` は引数・返り値が同じで、`apply_hint_key()` の呼び出しが加わっただけ。既存テストの削除・変更は無い。
- ✅ T001/AC2 — capi テスト `a_hint_narrows_the_body_candidates_in_their_order`（間道・元の順・`Kandou;Aida` 同じ・`Wa;heiwa` → 和）と `a_hint_that_keeps_nothing_leaves_the_body_candidates`（`Kandou;heiwa`・`Kandou;kanji`・`Kandou;nainai`・`Kandou;`・`Kandou;aid`・`Kandou;ai;da` が `Kandou` と同じ）。辞書は AC2 の形（かんじ を足しただけ）。isolated Verify で ok。
- ✅ T001/AC3 — `inputs_outside_the_hint_scope_convert_as_with_hints_off`（5入力がヒント OFF と同じ）、`a_hint_key_equal_to_the_sticky_key_leaves_it_to_sticky_shift`（呼ぶ順の両方で `;kanji` = `Kanji`、`Kandou;aida` は絞らない）、`set_hint_key_accepts_and_rejects_values`（`a`・`A`・`1`・Space・`-`・`/`・`>`・0x7F・0x20AC で 0、`hint_key()` が None）。
- ✅ T001/AC4 — `the_guide_shows_the_narrowed_first_candidate`（`[間道]`）、`learning_and_registration_use_only_the_body_reading`（学習・Ctrl-R の登録は「かんどう」、`あいだ`・`かんどうあいだ` は空）、`kind_switches_backspace_and_the_window_keys_with_a_hint`（Ctrl-U「かんどう」・Ctrl-K/Ctrl-I「カンドウ」・Ctrl-L `Kandou;aida`・BackSpace `Kandou;aid`）、`a_hint_key_outside_the_romaji_characters_is_buffered_only_after_a_body`（`+` で絞り込み、`kandou` の後の `+` は `kandou+` を確定）。
- ✅ T001/AC5 — `Cargo.toml` と `Cargo.lock` の差分はそれぞれ版の1行だけ（`git show cfc1c18 -- libsekka/Cargo.lock` が1行の `-`/`+`）。
- ✅ T001/AC6 — isolated Verify が `cargo test --offline`（lib 557 passed・1 ignored は既存）・clippy `-D warnings`・`cargo fmt --check`・`git diff --quiet -- libsekka/Cargo.lock` を exit 0 で通した。既存テストの期待値の変更は無い（N4 の確認と同じ）。
- ✅ T001/IF1, T001/IF2, T001/IF3 — Rust のシグネチャは IF2 と同じ。C の宣言（IF3）は T002 の `fcitx5-sekka/src/sekka.h` に `int sekka_context_set_hint_key(SekkaContextFfi *ctx, uint32_t hint_keysym);` として入り、ctest がリンクして通った。
- ✅ T001/IF4 — `key_options.rs` の `is_valid_hint_keysym` は `is_valid_sticky_keysym`（0x21〜0x7E かつ英数字でない）から 0x2D・0x2F・0x3E を除く。
- ✅ T001/IF5 — `valid = hint_keysym == 0 || is_valid_hint_keysym(..)`、受け付けないとき `hint_keysym = 0` にして 0 を返す、NULL・パニックで 0（`capi.rs` の `sekka_context_set_hint_key`）。
- ✅ T001/IF6 — `sekka_context_new` は `hint_keysym: 0`。`set_hint_key_changes_nothing_else`（プリエディット `k;` と sticky の保留が残る）。
- ✅ T001/IF7 — `apply_hint_key` は `key != self.keys.options().sticky_keysym` のときだけ効かせ、`set_hint_key`・`set_key_options` の両方で呼ぶ（呼ぶ順に関わらない）。

Warnings (non-blocking):
- task Log の orchestrator Verify の output tail は stderr（cargo の出力）の末尾だけで、テスト件数は evidence の `verify.json` の stdout で確かめた。

Contract violations (blocking):
- なし。変更したパスは `files` の7つと task ファイルだけで、task ファイルの変更は `status`・`agent`・`base` と Log の追記だけ。

## T002 — fcitx5-sekka に設定 HintKey を足して libsekka に渡し、E2E と README でヒントの絞り込みを確かめ、版を 0.9.0 にする: pass

検査の形: reconstructed product（sidecar はレビュー base `890f1f5`、T002 の product ファイルは landing `61c05d6` の blob と同じ）。landing `61c05d6` の親は task の `base` `f85eab1` と一致。Verify の証拠は orchestrator の isolated Verify（`/home/yuta/Documents/sekka-fcitx5/.git/gsd-path/dispatch/gsd-path-M012/T002/attempt-1/verify.json`、ledger `result: pass`、exit 0、stdout に全層の結果）。

- ✅ T002/AC1 — SC1 の項の E2E（`test_SC1_…` 2件・`test_E4_…`・`test_E3_…`・`test_E10_…`）が pass。
- ✅ T002/AC2 — `test_SC2_…` の4件（`Kandou;heiwa`・`Kandou;xyz`・`Kandou;`・`Kandou;aid`）が pass。
- ✅ T002/AC3 — `test_SC3_…` が5入力を `HintKey` 空のときと比べて pass。
- ✅ T002/AC4 — SC4 の項の E2E 6件が pass（プリエディット・ガイド `[間道]`・学習・Ctrl-U/Ctrl-K・Ctrl-L・BackSpace、加えて Ctrl-I と Ctrl-R）。
- ✅ T002/AC5 — `test_SC5_…`・`test_E12_…`（`a`・`1`・`minus`・`slash`・`greater`、空は SC5・SC3 のテスト）・`test_E13_…`・`test_E14_…` が pass。GoogleTest `fcitx5-sekka/test/hint_key_test.cpp` の `HintKeyNullTest`・`HintKeyTest` 9件が ctest で Passed（返り値の確認は `ReturnValueReportsAcceptedHintKey`・`RejectedHintKeyTurnsHintsOff`）。E14 の判断は SC5 の項。
- ✅ T002/AC6 — SC6 の項のとおり両 README に同じ内容の節と設定の表の `HintKey` 行。
- ✅ T002/AC7 — SC7 の項のとおり CMakeLists の3か所・metainfo の1行、isolated Verify の pkg-config・SONAME・`NEEDED` の確認が exit 0。
- ✅ T002/AC8 — SC8 の項のとおり project Verify と同じ鎖が exit 0。`e2e/test_config_trigger_key.py` の差分は `"HintKey",` の1行追加だけ。
- ✅ T002/IF1, T002/IF2, T002/IF3 — `fcitx5-sekka/src/sekka.h` の宣言は IF3 の C のシグネチャと同じ。T001 の Rust 定義（IF2）とリンクし ctest 110/110 が通った。
- ✅ T002/IF4, T002/IF5 — `sekka.cpp` の `applyKeyOptions` は修飾なしなら `hintKey.sym()`、それ以外は 0 を渡し、受け付けの判断を libsekka に任せる。返り値の扱いは GoogleTest `ReturnValueReportsAcceptedHintKey`・`RejectedHintKeyTurnsHintsOff`・`HintKeyNullTest.NullContextReturnsZero` で確かめた。
- ✅ T002/IF6 — GoogleTest `NewContextHasHintsOff` が Passed。
- ✅ T002/IF7 — GoogleTest `StickyShiftKeepsTheSameKeyWhicheverIsSetLast`（呼ぶ順の両方）が Passed、E2E `test_E13_…` が pass。

Warnings (non-blocking):
- E14（SC5「打っている途中で変えたときは、Ctrl-J を押したときの設定を使う」）は、fcitx5 の `SetConfig` が既存の `reloadConfig` → `reloadDictionaries` で打っている途中のローマ字を確定するため、fcitx5 の上の E2E では「前の設定で変換しない・次の Ctrl-J は新しい設定」までしか見られず、バッファを残したままの場合は GoogleTest `TheKeyInEffectAtTheTriggerDecides` と capi テストが確かめている。満たしている読みとして pass にしたが、criterion の文言は「libsekka の C ABI で、または fcitx5 では設定の反映が打ちかけを確定する」の形に締めるとよい。
- task Log の orchestrator Verify の output tail は stderr の末尾だけで、E2E・ctest の件数は evidence の `verify.json` の stdout で確かめた。

Contract violations (blocking):
- なし。変更したパスは `files` の11個と task ファイルだけで、task ファイルの変更は `status`・`agent`・`base` と Log の追記だけ。

## Intent coverage

### SC1 — キー入力: `HintKey` が `;`（既定）で sticky shift が無効のとき、隔離した fcitx5 でフル辞書を使い、`Kandou;aida` + Ctrl-J の第1候補は「間道」、`Wa;heiwa` + Ctrl-J の第1候補は「和」になる。選び直しで出る候補は、本体の読み（`Kandou` → かんどう）の候補のうち、ヒントの読み（`aida` → あいだ）の、読みがぴったり一致する見出しの候補（マスター辞書とユーザー辞書。あいまい検索は使わない）のどれかに含まれる字（かなを含むすべての字）を1文字でも持つものだけで、並びは `Kandou` + Ctrl-J の候補の順のまま、新しい候補は加わらない。区切りは最初の `HintKey` で分け、ヒントのローマ字は大文字と小文字を区別しない（`Kandou;Aida` は `Kandou;aida` と同じ）。選び直しの中の Ctrl-J・Ctrl-N・Ctrl-P は絞り込んだ候補の中で動き、Esc・Ctrl-G は絞り込んだ第1候補に戻る。: pass
- ✅ T002 の isolated Verify（`/home/yuta/Documents/sekka-fcitx5/.git/gsd-path/dispatch/gsd-path-M012/T002/attempt-1/verify.json`、exit 0）の E2E `test_hint_narrowing.py ........................`（24件 pass）。`test_SC1_Kandou_aidaの第1候補は間道で候補はKandouの候補をあいだの字で絞ったもの` は第1候補「間道」、候補の全体（Ctrl-N でページを送って集める）が `Kandou` + Ctrl-J の候補を SKK-JISYO.L の「あいだ」の行の全字で絞った列と一致（順のまま・新しい候補なし、E5・E7）、確定「間道」。`test_SC1_Wa_heiwaの第1候補は和で…` は「和」。`test_E4_…`（`Kandou;Aida` = `Kandou;aida`）、`test_E3_…`（`Kandou;ai;da` は最初の区切りで分け、見出しが無いので本体の候補）、`test_E10_…`（選び直しの Ctrl-J・Ctrl-N・Ctrl-P が絞った候補の中で動き、Esc・Ctrl-G が「和」に戻る）。libsekka 側は `libsekka/src/context.rs` の `build_conversion`（本体だけで候補、ヒントは小文字にして `lookup_dictionary_exact` の全辞書ぴったり一致、`hint::narrow` で元の順に残す）と capi テスト `a_hint_narrows_the_body_candidates_in_their_order`（T001 isolated Verify で ok）。
- ✅ N2（judgment）: `fcitx5-sekka/src/sekka.cpp` の差分は `applyKeyOptions` で `sekka_context_set_hint_key` に keysym を渡す7行だけで、候補リストの構築・表示（`sekkacandidatelist.cpp` 等）には差分が無い（`git show 61c05d6 --stat`）。絞り込みは `libsekka/src/hint.rs` と `context.rs` の中だけにあり、fcitx5-sekka は libsekka の候補をそのまま写している。
- **Surface**: キー入力（fcitx5 の入力欄のプリエディット・候補ウィンドウ・ガイド）
- **Check**: Surface contract の Walkthrough 1 を `e2e/test_hint_narrowing.py` の SC1・E3・E4・E10 のテストが隔離 fcitx5（`e2e/conftest.py`）に DBus の `ProcessKeyEvent` で打鍵して行う（T002 isolated Verify の `cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-final`、記録出力を再利用）
- **Observed**: プリエディット→ Ctrl-J で第1候補「間道」→ もう一度 Ctrl-J で候補ウィンドウの全候補が「あいだ」の字を含み `Kandou` の順の部分列→ Enter で「間道」を確定。`Wa;heiwa` + Ctrl-J は「和」。E2E 337 passed + 1 xfailed（xfail は既存の `test_fuzzy_search.py`）。

### SC2 — 絞り込みの結果が0件のとき（ヒントの候補はあるが重なる字が無い、ヒントの読みの見出しが辞書に無い、ヒントが空、ヒントのローマ字が打ちかけ、ヒントにもう1つ区切りがある、のどれでも）、`Kandou;…` + Ctrl-J の候補は `Kandou` + Ctrl-J の候補と同じになる（`Kandou;` + Ctrl-J、`Kandou;aid` + Ctrl-J、`Kandou;ai;da` + Ctrl-J を含む）。: pass
- ✅ T002 の isolated Verify の E2E `test_SC2_絞り込みが0件のときは英字の候補も含めてKandouと同じ候補`（`Kandou;heiwa` E8・`Kandou;xyz` E9・`Kandou;` E1・`Kandou;aid` E6 の4件 pass）がプリエディット・第1候補・候補の全体（英字の候補 `Kandou` を含む）・確定の文字列を `Kandou` + Ctrl-J と比べて一致。`Kandou;ai;da` は `test_E3_…` で同じ。capi テスト `a_hint_that_keeps_nothing_leaves_the_body_candidates`（6入力、英字込みで `Kandou` と完全一致・最後の候補が `Kandou`）も ok。ユーザー裁定「案2」（T001 Log、SC2 を文字どおりに読む）どおり、`context.rs` の `build_conversion` は0件のとき `body_candidates`（英字は本体のつづり）をそのまま返す。N7（criterion SC2）: 打った読みを捨てず本体の候補を出す。
- **Surface**: キー入力（fcitx5 の入力欄のプリエディット・候補ウィンドウ・ガイド）
- **Check**: Surface contract の Walkthrough 2 を `e2e/test_hint_narrowing.py` の `test_SC2_…`（parametrize 4件）と `test_E3_…` が行う（T002 isolated Verify の記録出力を再利用）
- **Observed**: 0件の4入力と `Kandou;ai;da` のどれも、候補の列・第1候補・確定が `Kandou` + Ctrl-J と同じで、エラーや空の候補は無い。

### SC3 — 絞り込みは、先頭が大文字で送り仮名の無い変換で、本体の読みにかなが1文字以上あるときだけ働く。先頭が小文字（`kandou;aida` + Ctrl-J）、送り仮名あり（`OkonaU;aida`・`kanJi;aida` + Ctrl-J）、数字で始まる（`12;34` + Ctrl-J）、本体の読みにかなが無い（`K;aida` + Ctrl-J）入力の結果（プリエディット・第1候補・候補・確定する文字列）は、`HintKey` を空にしたときの結果と同じである（`;` はこれまでどおりの文字）。: pass
- ✅ T002 の isolated Verify の E2E `test_SC3_絞り込みが働かない入力はHintKeyを空にしたときと同じ` が `kandou;aida`・`OkonaU;aida`・`kanJi;aida`・`12;34`・`K;aida` の (プリエディット, 第1候補, 候補の全体, 確定) を、同じセッションで `SetConfig` で `HintKey` を空にした後の結果と比べて一致（E2）。capi テスト `inputs_outside_the_hint_scope_convert_as_with_hints_off`（ヒント OFF の context と比較）と `a_hint_key_outside_the_romaji_characters_is_buffered_only_after_a_body`（`+` は対象の本体の後だけバッファに入り、`kandou`・`OkonaU`・`12`・`K` の後は今どおり `…+` を確定）も ok。`hint::is_hint_body` が `CaseBased`・送り仮名なし・かなありで判定。N1（criterion SC3）: 対象外の入力は `build_candidate_list_for(romaji)` にそのまま渡る（`context.rs` `build_conversion` の早期 return）。
- **Surface**: キー入力（fcitx5 の入力欄のプリエディット・候補ウィンドウ・ガイド）
- **Check**: Surface contract の Walkthrough 3 を `e2e/test_hint_narrowing.py` の `test_SC3_…` が行う（T002 isolated Verify の記録出力を再利用）
- **Observed**: 5入力すべてで `HintKey` 既定のときと空のときの結果が同じ（`;` は今までどおりの文字）。

### SC4 — 表示と読み: 打っている途中のプリエディットには打ったとおり `Kandou;aida` が出る。Ctrl-J を押した後30秒のガイドには絞り込んだ後の第1候補が `[間道]` の形で出る。絞り込んだ候補を確定したときの学習、選び直し中の Ctrl-R の単語登録の読み、Ctrl-J 直後の Ctrl-U・Ctrl-I・Ctrl-K の切り替えは本体の読み「かんどう」だけを使い、ヒントの読み（「あいだ」）や、つながった読み（「かんどうあいだ」）はユーザー辞書に入らない。選び直し中の Ctrl-L（半角英字）は `Kandou;aida` を出し、選び直し中の BackSpace は候補ウィンドウを閉じてローマ字 `Kandou;aid` に戻す（今の規則どおり最後の1文字を消す）。: pass
- ✅ T002 の isolated Verify の E2E: `test_SC4_打っている途中は打ったとおりでガイドは絞り込んだ第1候補`（プリエディット `Kandou;aida`、Ctrl-J の後に打つとガイド auxUp が `[間道]`）、`test_SC4_絞り込んだ候補を確定してもヒントの読みとつながった読みは学習しない`（確定後も `Aida`・`Kandouaida` の第1候補は不変、`Kandou` の第1候補が「間道」に学習、N3）、`test_SC4_Ctrl_J直後のCtrl_UとCtrl_Kは本体の読み`（「かんどう」「カンドウ」、Ctrl-I も「カンドウ」）、`test_SC4_選び直し中のCtrl_Rの単語登録の読みは本体の読み`（登録の読み「かんどう」）、`test_SC4_選び直し中のCtrl_Lは打ったとおりの英字`（`Kandou;aida`）、`test_E11_選び直し中のBackSpaceはローマ字の最後の1文字を消す`（`Kandou;aid`、確定なし）。capi テスト `learning_and_registration_use_only_the_body_reading` はユーザー辞書の `あいだ`・`かんどうあいだ` が空であることを直接確かめる（N3）。`the_guide_shows_the_narrowed_first_candidate`・`kind_switches_backspace_and_the_window_keys_with_a_hint` も ok。
- **Surface**: キー入力（fcitx5 の入力欄のプリエディット・候補ウィンドウ・ガイド）
- **Check**: Surface contract の Walkthrough 4 を `e2e/test_hint_narrowing.py` の SC4・E11 のテスト6件が行う（T002 isolated Verify の記録出力を再利用）
- **Observed**: ガイド `[間道]`、Ctrl-U「かんどう」・Ctrl-K/Ctrl-I「カンドウ」、Ctrl-L `Kandou;aida`、BackSpace でローマ字 `Kandou;aid`、Ctrl-R の読み「かんどう」、ヒントの読み・つながった読みの候補順は確定後も不変。

### SC5 — 設定: fcitx5 の設定画面（`fcitx5-configtool`、設定ファイルでは `HintKey`）に「ヒントのキー」が増え、既定は `;`。変えると fcitx5 を再起動せずに次の Ctrl-J から効く（打っている途中で変えたときは、Ctrl-J を押したときの設定を使う）。空、または選べないキー（英字・数字・空白・`-`・`/`・`>`、0x21〜0x7E の外）のときは絞り込みは働かず、SC3 の「`HintKey` を空にしたときの結果」と同じになる。`HintKey` が `StickyShiftKey` と同じキーのときは sticky shift を優先し、絞り込みは働かない（`;kanji` + Ctrl-J は `Kanji` + Ctrl-J と同じ「漢字」）。libsekka の C ABI にヒントのキーを渡す新しい関数（`sekka_` 接頭辞）が増え、`sekka_context_set_key_options` の引数と動きは変わらない。: pass
- ✅ T002 の isolated Verify の E2E: `test_SC5_設定にHintKeyが出て既定はセミコロンで変えると再起動なしで効く`（`GetConfig` の desc で `HintKey` の型が `Key`、value の既定が `semicolon`。`SetConfig` で `colon` にすると `Kandou:aida` が「間道」、`Kandou;aida` は空のときと同じ。`semicolon` に戻すと逆。再起動なし）、`test_E12_選べないキーのときは絞り込まずHintKeyを空にしたときと同じ`（`a`・`1`・`minus`・`slash`・`greater` の5件 pass。空は SC5・SC3 のテストで）、`test_E13_StickyShiftKeyと同じキーならstickyを優先し絞り込まない`（`;kanji` + Ctrl-J は「漢字」、`Kandou;aida` は sticky だけのときと同じ、N8）、`test_E14_打っている途中で変えたらCtrl_Jを押したときの設定を使う`。空白・0x7F・0x20AC は capi テスト `set_hint_key_accepts_and_rejects_values` が 0 を返し OFF になることを確かめる（E12）。GoogleTest `HintKeyTest.*` 9件（ctest 110/110）。C ABI は `sekka_context_set_hint_key`（`sekka_` 接頭辞、`catch_unwind`）が増え、`sekka_context_set_key_options` のシグネチャ・返り値は不変（差分は `apply_hint_key` の呼び出しを足しただけ、既存テストは期待値を変えずに ok）。
- ✅ E14: fcitx5 では設定を変える経路が `SekkaEngine::reloadConfig` → `reloadDictionaries` だけで、これは M012 以前から打っている途中のローマ字を `reset(true)` で確定する（`fcitx5-sekka/src/sekka.cpp` の `reloadDictionaries`、本 milestone で変わっていない）。そのため fcitx5 の上ではバッファを残したまま設定が変わる状態は生まれず、E2E は「前の設定で変換しない・その後の Ctrl-J は新しい設定」を確かめている。バッファを残したまま変えて Ctrl-J のときのキーが効くことは C ABI の GoogleTest `HintKeyTest.TheKeyInEffectAtTheTriggerDecides`（Passed）と capi テスト `the_hint_key_at_ctrl_j_decides` が確かめる。SC5 の「Ctrl-J を押したときの設定を使う」は libsekka で成り立ち、fcitx5 の上でも前の設定で変換することは無いので、満たしている読みとして pass にする（下の警告）。
- **Surface**: fcitx5 の設定画面（`HintKey`）
- **Check**: Surface contract の Walkthrough 1〜3 を `e2e/test_hint_narrowing.py` の SC5・E12・E13・E14 のテストが `org.fcitx.Fcitx.Controller1` の `GetConfig`・`SetConfig`（`fcitx://config/addon/sekka`）で行う（T002 isolated Verify の記録出力を再利用）
- **Observed**: desc に `HintKey`（Key、既定 `semicolon`）。`colon` に変えると再起動なしで `Kandou:aida` が「間道」、`Kandou;aida` は絞らない。`a`・`1`・`minus`・`slash`・`greater`・空は絞らない。`StickyShiftKey=semicolon` と同じなら `;kanji` + Ctrl-J は「漢字」で絞らない。

### SC6 — README: `fcitx5-sekka/README.md` と `fcitx5-sekka/README.en.md` に、ヒントの打ち方（`Kandou;aida` + Ctrl-J → 間道 の例）、残る候補の規則、0件のときの扱い、働く範囲（SC3）、設定の `HintKey`（既定 `;`、選べないキー）、`StickyShiftKey` と同じキーのときは sticky shift を優先することが書かれ、設定項目の表に `HintKey` の行がある。日英は同じ内容（憲章）。: pass
- ✅ `fcitx5-sekka/README.md` と `fcitx5-sekka/README.en.md`（landing `61c05d6` の差分を読んだ）に「ヒントによる候補の絞り込み」/「Narrowing the candidates with a hint」の節があり、打鍵の表（`Kandou;aida` + Ctrl-J → 間道、`Wa;heiwa` + Ctrl-J → 和）、残る候補の規則（ぴったり一致・マスターとユーザー辞書・あいまい検索なし・かなを含む全字・順のまま・大小文字を区別しない・選び直しのキー）、0件のとき（5つの場合と `Kandou` + Ctrl-J と同じ）、働く範囲（SC3 の5例）、表示と読み（SC4）、`HintKey`（既定 `semicolon`、英字・数字・空白・`-`・`/`・`>` は選べない、空・選べないキーで働かない）、`StickyShiftKey` と同じなら sticky shift を優先、が同じ順・同じ内容で書かれている。設定の表に `| ヒントのキー（`HintKey`） | `semicolon`（`;`） |` と `| Hint key (`HintKey`) | `semicolon` (`;`) |` の行がある。
- ✅ N9（judgment）: README の記述はすべて SC1〜SC5 と E2E・capi テストで確かめた動きに対応する（例の `HintKey` を `colon` にする案は `test_SC5_…` で確かめた）。送り仮名のヒント・あいまい検索のヒント・区切りキーを隠す表示は書かれていない。日英の項目の数と中身は一致。
- **Surface**: README（日本語・英語）
- **Check**: Surface contract の Walkthrough 1 として、`git show 61c05d6 -- fcitx5-sekka/README.md fcitx5-sekka/README.en.md` で両 README の追加節と設定の表を開いて読み比べた
- **Observed**: 両方に同じ内容の節（打鍵の表と5項目の箇条書き）と設定の表の `HintKey` 行があり、末尾の「再起動せずにすぐ効く」の文にヒントのキーが加わっている。

### SC7 — 版: libsekka は `libsekka/Cargo.toml` の `[package]` が `version = "0.9.0"`、`libsekka/Cargo.lock` の `name = "sekka"` の項が `version = "0.9.0"`（lock の変化は `sekka` の版の1行だけ）。cinstall の後 `pkg-config --modversion sekka` が `0.9.0`、`$SEKKA_PREFIX/lib/libsekka.so.0.9.0` の SONAME が `libsekka.so.0.9`。fcitx5-sekka は `project(fcitx5-sekka VERSION 0.9.0 LANGUAGES CXX)`・`# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.9.0`（行の形は変えない）・`pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.9.0)`、metainfo の `<releases>` の先頭に `<release version="0.9.0" date="<land した日>"/>` が1行増え、既存の `<release>` 行は1文字も変わらない。install した `sekka.so` の `NEEDED` に `libsekka.so.0.9` があり、`libsekka.so.0.8` は無い。: pass
- ✅ T001 landing `cfc1c18` の差分: `libsekka/Cargo.toml` `version = "0.8.0"` → `"0.9.0"`、`libsekka/Cargo.lock` は `name = "sekka"` の項の `version` の1行だけ（`-0.8.0`/`+0.9.0`、ほかの行の変化なし）。T002 landing `61c05d6` の差分: `project(fcitx5-sekka VERSION 0.9.0 LANGUAGES CXX)`・`# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.9.0`・`pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.9.0)`（行の形は不変）、metainfo は `<releases>` の直後に `<release version="0.9.0" date="2026-11-29"/>` の1行追加だけで既存の `<release>` 行は不変（land した日はコミット日 2026-11-29 +0900 と一致）。T002 の isolated Verify（exit 0）が `test "$(pkg-config --modversion sekka)" = 0.9.0`、`LC_ALL=C readelf -d libsekka.so.0.9.0` の `Library soname: [libsekka.so.0.9]`、install した `sekka.so` の `Shared library: [libsekka.so.0.9]` と `libsekka.so.0.8` の不在を確かめた（E15）。
- ✅ N6（judgment）: T001・T002 の Log・Verify コマンドに `--push`・公開リモートへの push・`mirror/*` が無い（`git diff 87977f7 890f1f5` に `--push`・`mirror/` の追加も無い）。`git tag --points-at 890f1f5` も空で、タグは付いていない。

### SC8 — project Verify（M011 と同じコマンド: tools/tests・cargo build/cinstall/test・clippy・fmt・cmake・ctest・`e2e/` の pytest）がレビュー対象 HEAD ですべて通る。既存のテストの期待値は変えない。唯一の例外は `e2e/test_config_trigger_key.py` の設定キーの期待の集合に `HintKey` を足すこと（`.project/LESSONS.md` の M010 の教訓）。: pass
- ✅ T002 の isolated Verify（sidecar `task-t002-verify`、base `f85eab1` + T002 の patch、exit 0、`/home/yuta/Documents/sekka-fcitx5/.git/gsd-path/dispatch/gsd-path-M012/T002/attempt-1/verify.json`）は PLAN.md の project Verify と同じ鎖（rustc 1.100.1 の確認、tools/tests 60 passed、cargo build・cinstall・`cargo test`（lib 557 passed・1 ignored は既存、ほか 21/14/3/18/1 passed）・clippy `-D warnings`・fmt、cmake・build・install、ctest 110/110、E2E 337 passed + 1 xfailed）を含む。その product は `61c05d6` で、レビュー対象 HEAD `890f1f5` との差は `.project/build/verify-ledger.jsonl` の1行だけ（`git diff --stat 61c05d6 890f1f5`）なので、HEAD の product で project Verify が通った証拠として再利用する。xfail は既存の `test_fuzzy_search.py` のもの。
- ✅ N4（judgment）: `git diff 87977f7 890f1f5 -- libsekka fcitx5-sekka e2e tools` の削除行にテストの assert・テスト関数は無く、追加行に `#[allow`・`#[ignore`・`xfail`・`skip`・`DISABLED_`・`GTEST_SKIP` も無い。既存テストの期待値の変更は `e2e/test_config_trigger_key.py` の value のキー集合に `"HintKey"` を足した1行だけ（SC8 の例外）。
- ✅ N5（judgment）: E2E は `sekka_session_factory`（`e2e/conftest.py` の隔離ハーネス: 自前の dbus-daemon、専用 HOME/XDG、`DISPLAY`・`WAYLAND_DISPLAY` unset）だけを通り、`e2e/test_hint_narrowing.py` に `dbus-run-session`・`~/.config/fcitx5` の参照は無い。設定の変更は隔離 fcitx5 への `Controller1.SetConfig` だけ。

## Summary for orchestrator

- blocked findings: なし
- repeat offenders: なし
- warnings worth a human eye: E14（SC5）は fcitx5 の設定の反映が打ちかけのローマ字を確定する既存の動きのため、バッファを残したままの場合は C ABI のテスト（GoogleTest `TheKeyInEffectAtTheTriggerDecides`・capi `the_hint_key_at_ctrl_j_decides`）でだけ確かめている。task Log の Verify output tail は stderr だけなので、件数は `verify.json` の stdout で見る。
