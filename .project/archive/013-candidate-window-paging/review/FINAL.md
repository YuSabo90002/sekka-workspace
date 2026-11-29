# Final Review — reused full wave

Reviewed HEAD: fd9f79a594c8ca8975133245892cc83f5c1e333a
Overall verdict: pass
Source review: .project/review/wave-1.cycle1.md
Source commit: c5a13e85907b65ec7ca443adb4fa0e385d0f6374

## Success criteria

### SC1 — Enter: 選び直し中（候補ウィンドウの表示中）の Enter・Ctrl-M は、選んでいる候補を確定し（学習は今の確定と同じ）、Enter をアプリに渡す（改行が入る）。`Kanji` Ctrl-J Ctrl-J Enter は第1候補の確定と改行になる。第1候補の表示中の Enter（確定と改行）、ローマ字の入力中の Enter、単語登録中の Enter（登録を終える）は今と同じ。

- **Verdict**: met
- **Check**: Surface contract の Walkthrough 3 を `e2e/test_candidate_paging.py` の `test_SC1_…`（Enter・Ctrl-M）・`test_SC1_ローマ字の入力中の…`・`test_SC1_E6_…`・`test_E5_…` が隔離 fcitx5（`e2e/conftest.py`）に DBus の `ProcessKeyEvent` で打鍵して行う（T002 isolated Verify の `cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-final`、記録出力を再利用）
- **Observed**: 候補ウィンドウ（1ページ目・先頭の「漢字」を選択）→ Enter で CommitString「漢字」と ForwardKey が第1候補の表示中と同じ順・同じ中身で届き、ウィンドウは閉じる。Ctrl-M も同じ。続く Ctrl-J は何も開かない。E2E 358 passed + 1 xfailed（xfail は既存の `test_fuzzy_search.py`）。
- **Reference**: .project/review/wave-1.cycle1.md — SC1; evidence: T002 の isolated Verify の E2E（`e2e/test_candidate_paging.py`）: `Kanji` Ctrl-J Ctrl-J Enter と Ctrl-M で、確定（CommitString「漢字」）→ 転送（ForwardKey）の順と中身が第1候補の表示中の同じキーと一致し、候補ウィンドウが閉じてプリエディットは空（N8: 改行だけを送って候補を捨てない）。ローマ字の入力中の Enter は `Kanji` を確定して転送（今と同じ）、単語登録の候補ウィンドウの Enter は選んでいる候補を単語に入れて登録を終え転送なし（今と同じ）。E5: ラベル・Enter で確定した後の Ctrl-J は選び直しを始めず、二度確定しない。学習は今の確定と同じ `finalize_staged` を通り、capi テスト `enter_in_the_candidate_window_commits_and_forwards_like_the_first_candidate` が2ページ目の先頭を Enter で確定した語が次の変換の先頭になることを確かめた。既存 E2E `test_key_operations.py` の `test_選び直しモードの確定キーが候補を確定してキーを転送する`（Enter・Ctrl-M）、`test_candidate_ui.py`、`test_staged_kana_switch.py`、`test_uppercase_rescue.py` も新しい動きで pass。登録の中の Ctrl-M と転送するキーの読みは T001・T002 の Warnings。
- **Finding**: none
- **Fix direction**: none
- **Surface**: キー入力（fcitx5 の候補ウィンドウ・プリエディット・アプリに確定する文字列）

### SC2 — 選ぶキー: 設定「候補を選ぶキー」（`SelectionKeys`）で中段（`a s d f j k l`、既定）と数字（`1 2 3 4 5 6 7 8 9 0`）を選べる。候補ウィンドウの各候補にそのキーのラベルが付き、修飾の無いそのキー（小文字の英字・数字）を押すと、表示中のページのその位置の候補を確定する（改行は入らない、学習は今の確定と同じ）。候補の無い位置のラベルのキーは消費して何もしない。候補ウィンドウの外（ローマ字の入力中・第1候補の表示中）と、ラベルに使っていないキー（中段のときの数字やほかの英字、数字のときの英字、大文字）の動きは今と同じ（選んでいる候補を確定して次のローマ字にする、など）。

- **Verdict**: met
- **Check**: Surface contract の Walkthrough 1・2・4 を `e2e/test_candidate_paging.py` の `test_SC2_…`（3件）・`test_E2_…`・`test_E3_E4_…`（3件）・`test_SC1_E6_…`・`test_N1_…` が行う（T002 isolated Verify の記録出力を再利用）
- **Observed**: `Kanji` の候補ウィンドウに `a s d f j k l` のラベルで7件、`d` で3番目が CommitString で届き改行なし。候補の無い位置の `l` は何も起きない（エラーなし）。`A`・`g`・`1` は今と同じ確定と次の入力。候補ウィンドウの外の `a`・`1`・Ctrl-N・Ctrl-P・Enter は今と同じ。
- **Reference**: .project/review/wave-1.cycle1.md — SC2; evidence: T002 の isolated Verify の E2E: 既定でラベル `a. `〜`l. `・1ページ7件、`d` でそのページの3番目を確定し ForwardKey なし、2ページ目の `a` はそのページの先頭（E6 も含めて表示中のページの位置）。E2: `chou>` の6件のページで `l` は何も確定・転送せず、まだ候補ウィンドウのまま `a` で先頭が確定。E3: Shift+`A`（大文字）、E4: 中段のときの `g`・`1`、数字のときの `a` は、第1候補の表示中に同じキーを押したときと同じく選んでいる候補を確定して次の入力になる（SandS・sticky shift は `sekka_context_process_key_event` の `keys.press` が先に大文字の keysym に書き換えてから `route_key` に渡すので同じ経路）。数字の設定で `1. `〜`0. `・10件・`3` で3番目。E6: 単語登録の候補ウィンドウにも中段のラベルが付き、`d` で3番目が単語に入りアプリへは何も出ない。N1（criterion SC2）: `test_N1_…` で候補ウィンドウの外の `a`・`1`・Ctrl-N・Ctrl-P・Enter が今と同じ（ほかの既存 E2E も変わらず pass）。N2（judgment）: どの候補を確定するかは libsekka の `select_by_label`（`page_start() + position`）が決め、`handle_selecting_key` がラベルのキーを判定する。fcitx5-sekka はラベルの文字列を付け、`(index / 件数) * 件数` で libsekka の選ぶ位置のページを写すだけで、候補の並べ替え・絞り込みはしない（`sekkacandidatelist.cpp` の `loadCandidates` は libsekka の候補をその順で読む）。UI のページボタン（`next`・`prev`・`setPage`）は `sekka_context_select_candidate` で libsekka の選ぶ位置を新しいページの先頭へ移してから再描画し、ラベルのキーの対象は libsekka が持つ位置のまま食い違わない（`SelectionKeysTest.UiPageMoveMovesLibsekkaSelection`）。
- **Finding**: none
- **Fix direction**: none
- **Surface**: キー入力（fcitx5 の候補ウィンドウ・プリエディット・アプリに確定する文字列）

### SC3 — ページ送り: 1ページの件数は選ぶキーの数（中段 7、数字 10）。候補ウィンドウを開いたときは1ページ目の先頭を選ぶ。変換キー（`TriggerKey`、既定 Ctrl-J）と Ctrl-N は次のページへ、Ctrl-P は前のページへ移り、移った先のページの先頭を選ぶ。最後のページの次は最初のページ、最初のページの前は最後のページ。1ページしかないときは同じページの先頭を選ぶ。Esc・Ctrl-G（選び直しを始める前の候補に戻る）、BackSpace、Ctrl-A・Ctrl-U・Ctrl-I・Ctrl-K・Ctrl-L・Ctrl-E、Ctrl-R、Space、`q` の動きは今と同じ。ヒントで絞り込んだ候補（M012）は絞り込んだ候補をページに分ける。

- **Verdict**: met
- **Check**: Surface contract の Walkthrough 1 を `e2e/test_candidate_paging.py` の `test_SC3_…`・`test_E1_…`・`test_E7_…`（2件）・`test_E8_…` が行う（T002 isolated Verify の記録出力を再利用）
- **Observed**: Ctrl-J・Ctrl-N で次のページ、Ctrl-P で前のページの先頭へ移り、最後の次は最初・最初の前は最後に戻る。どの移動でも確定・転送は無い。Esc・Ctrl-G でページを移る前の第1候補に戻る。
- **Reference**: .project/review/wave-1.cycle1.md — SC3; evidence: T002 の isolated Verify の E2E: `Kanji` の候補ウィンドウ（3ページ以上、最後のページ以外は7件）で、開いたときは1ページ目の先頭、Ctrl-J → 2ページ目、Ctrl-N → 3ページ目、Ctrl-P → 2ページ目、Ctrl-P → 1ページ目の各先頭（カーソル0・ラベル・プリエディットがページの先頭）、1ページ目の Ctrl-P は最後のページ、最後のページの Ctrl-J は1ページ目（E1 の端）。`chou>` の1ページだけでは Ctrl-J・Ctrl-N・Ctrl-P とも同じページの先頭（E1）。変換キー（`TriggerKey`）は `test_config_trigger_key.py` の Ctrl-Space と `test_staged_kana_switch.py` の Space（`TriggerKey=space` で次のページの先頭へ）で、ページ送りとして扱われ何も確定しない。N9（criterion SC3）: どのページ移動も CommitString・ForwardKey を出さない。E7: 2ページ移った後の Esc・Ctrl-G は選び直しを始める前の候補（第1候補）に戻り何も確定しない。E8: `Kou;ku` の絞り込んだ候補が7件ずつのページに分かれ、全候補が く の字を持ち、2ページ目でラベル `s` がその2番目を確定（capi テスト `hint_narrowed_candidates_are_split_into_pages` も ok）。BackSpace・Ctrl-A/U/I/K/L/E・Ctrl-R・Space・`q` は `handle_selecting_key` の該当行が不変で、既存 E2E（`test_backspace_after_conversion.py`・`test_staged_kana_switch.py` の `q`・Space・Ctrl-K、`test_word_registration.py` の Ctrl-R、`test_uppercase_rescue.py` の Ctrl-L）が pass。
- **Finding**: none
- **Fix direction**: none
- **Surface**: キー入力（fcitx5 の候補ウィンドウ・プリエディット・アプリに確定する文字列）

### SC4 — 並び: 設定「候補の並び」（`CandidateLayout`）で縦（既定、今と同じ）と横を選べ、候補ウィンドウがその並びで出る（fcitx5 の標準の候補リストの `layoutHint`）。`SelectionKeys` と `CandidateLayout` は fcitx5 を再起動せずに、次に開く候補ウィンドウから効く。

- **Verdict**: met
- **Check**: Surface contract の Walkthrough 1〜3 を `e2e/test_candidate_paging.py` の `test_SC4_GetConfigに2つの項目があり既定は中段と縦`・`test_SC4_E9_…`・`test_SC2_数字の設定では…`（`3` で3番目）が `org.fcitx.Fcitx.Controller1` の `GetConfig`・`SetConfig`（`fcitx://config/addon/sekka`）で行う（T002 isolated Verify の記録出力を再利用）
- **Observed**: desc に2つの項目があり既定は `asdfjkl`・`Vertical`。`SelectionKeys` を数字にすると次の候補ウィンドウが `1 … 9 0` のラベルで10件になり `3` で3番目が確定、`CandidateLayout` を横にすると次の候補ウィンドウの layoutHint が Horizontal。再起動は無い。
- **Reference**: .project/review/wave-1.cycle1.md — SC4; evidence: T002 の isolated Verify の E2E: `GetConfig` の value と desc に `SelectionKeys`（既定 `asdfjkl`）と `CandidateLayout`（既定 `Vertical`）がある。既定の候補ウィンドウは `UpdateClientSideUI` の layoutHint が 1（Vertical）。候補ウィンドウを開いている間に `SetConfig` で `CandidateLayout=Horizontal`・`SelectionKeys=1234567890` にすると、再起動せずに次に開いた候補ウィンドウが layoutHint 2（Horizontal）・`1. `〜`0. ` の10件、戻すと 1・7件（E9）。設定は `FCITX_CONFIGURATION` の `Option<SelectionKeysChoice>` と `OptionWithAnnotation<CandidateLayoutChoice, …I18NAnnotation>`（`sekkaconfig.h`）で、`attachCandidateList` が候補リストを作るたびに設定を読み直す。N3（judgment）: 並びは fcitx5 の標準の `CandidateList::layoutHint()` が `layout_` を返すだけ、ラベルは標準の `label()` が `a. ` の形の `Text` を返すだけで、`SekkaCandidateList` は `CandidateList`・`CursorMovableCandidateList`・`PageableCandidateList` を実装したまま独自の描画は無い（`sekkacandidatelist.cpp`・`.h` の差分）。fcitx5 全体の縦の設定には任せていない（スコープ外の拒否どおり）。
- **Finding**: none
- **Fix direction**: none
- **Surface**: fcitx5 の設定画面（`SelectionKeys`・`CandidateLayout`）

### SC5 — README: `fcitx5-sekka/README.md` と `fcitx5-sekka/README.en.md` の選び直しのキーの表と本文が SC1〜SC3 の動きに合い（数字キーの番号選択が無いという記述、Ctrl-J で次候補・Ctrl-N/Ctrl-P で1つずつという記述を直す）、設定の表に `SelectionKeys`・`CandidateLayout` の行がある。日英は同じ内容。

- **Verdict**: met
- **Check**: Surface contract の Walkthrough 1 として、`git diff b6dc31a ee74b57 -- fcitx5-sekka/README.md fcitx5-sekka/README.en.md` と sidecar の両 README を開いて読み比べ、`grep -nE '次候補|前候補|順に替|番号|決めて'`（日）・`grep -niE 'next candidate|previous candidate|numeric|settle|cycles'`（英）で古い記述の残りを探した
- **Observed**: 両方に同じ内容の選び直しのキーの表（ラベルのキー・ページ送り・Enter の確定と改行）と本文があり、番号選択が無いという記述は消え、設定の表に2行と「次に開く候補ウィンドウから効く」の文がある。
- **Reference**: .project/review/wave-1.cycle1.md — SC5; evidence: `fcitx5-sekka/README.md` と `fcitx5-sekka/README.en.md`（landing `ee74b57` の差分と sidecar の本文を読んだ）: 選び直し中の Ctrl-J の意味が「次のページへ進む」、表にラベルのキー（表示中のページのその位置を確定・改行なし）、Ctrl-J・Ctrl-N（次のページの先頭、最後の次は最初）、Ctrl-P（前のページの先頭、最初の前は最後）、Enter・Ctrl-M（確定して Enter（Ctrl-M）をアプリへ・改行が入る）。本文に既定の中段7件・数字10件、ラベルでないキー・大文字は表に無いキー、候補の無い位置は何もしない、1ページだけのとき、ページ移動は確定しない、移動後の Esc・Ctrl-G、確定した語は選び直せない、候補ウィンドウの外は変わらない、登録の中でもラベル・Enter は登録を終える、ヒントの候補もページに分ける、並びは `CandidateLayout`。「数字キーによる番号選択は本家に無いため実装していない」「次候補」「前候補」「Ctrl-J をくり返すと…順に替える」は消え（`grep` で残りは本家の Space の説明だけ）、設定の表に `SelectionKeys`・`CandidateLayout` の行がある。日英は同じ段落・同じ表の行で同じ内容。N7（judgment）: 前のページ専用の別キー・両方のキーの同時使用など実装に無い動きは書かれておらず、書かれた動きはどれも SC1〜SC4 の E2E（`test_candidate_paging.py`）か既存テストで確かめた動きだけ。
- **Finding**: none
- **Fix direction**: none
- **Surface**: README（日本語・英語）

### SC6 — 版: libsekka は `libsekka/Cargo.toml` の `[package]` が `version = "0.10.0"`、`libsekka/Cargo.lock` の `name = "sekka"` の項が `version = "0.10.0"`（lock の変化は `sekka` の版の1行だけ）。cinstall の後 `pkg-config --modversion sekka` が `0.10.0`、`$SEKKA_PREFIX/lib/libsekka.so.0.10.0` の SONAME が `libsekka.so.0.10`。fcitx5-sekka は `project(fcitx5-sekka VERSION 0.10.0 LANGUAGES CXX)`・`# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.10.0`（行の形は変えない）・`pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.10.0)`、metainfo の `<releases>` の先頭に `<release version="0.10.0" date="<land した日>"/>` が1行増え、既存の `<release>` 行は1文字も変わらない。install した `sekka.so` の `NEEDED` に `libsekka.so.0.10` があり、`libsekka.so.0.9` は無い。

- **Verdict**: met
- **Check**: none
- **Observed**: T001 landing `5fa5132` の差分: `libsekka/Cargo.toml` `version = "0.9.0"` → `"0.10.0"`、`libsekka/Cargo.lock` は `name = "sekka"` の項の `version` の1行だけ。T002 landing `ee74b57` の差分: `project(fcitx5-sekka VERSION 0.10.0 LANGUAGES CXX)`・`# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.10.0`・`pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.10.0)`（行の形は不変）、metainfo は `<releases>` の直後に `<release version="0.10.0" date="2026-11-29"/>` の1行追加だけで既存の `<release>` 行は不変（land した日はコミット日 2026-11-29 +0900 と一致）。T002 の isolated Verify（exit 0）が `test "$(pkg-config --modversion sekka)" = 0.10.0`、`LC_ALL=C readelf -d libsekka.so.0.10.0` の `Library soname: [libsekka.so.0.10]`、install した `sekka.so` の `Shared library: [libsekka.so.0.10]` と `libsekka.so.0.9` の不在を確かめた（E10: 版はちょうど `0.10.0`、SONAME はちょうど `libsekka.so.0.10`、下限は `>=0.10.0`）。N6（judgment）: 両 task の Log・Verify のコマンド・STATE の log に `--push`・公開リモートへの push・`mirror/*` の push は無く、primary に `*0.10*` のタグも `refs/remotes/origin/mirror/*` も無い。
- **Reference**: .project/review/wave-1.cycle1.md — SC6
- **Finding**: none
- **Fix direction**: none

### SC7 — project Verify（M012 と同じコマンド）がレビュー対象 HEAD ですべて通る。既存のテストの期待値を変えてよいのは、置き換えた動き（選び直し中の変換キー・Ctrl-N・Ctrl-P の1つずつの移動、選び直し中の Enter・Ctrl-M が決めて閉じるだけであること、ラベルの無い1ページ10件の候補ウィンドウ）を確かめている所と、`e2e/test_config_trigger_key.py` の設定キーの期待の集合に `SelectionKeys`・`CandidateLayout` を足す所だけ。

- **Verdict**: met
- **Check**: none
- **Observed**: T002 の isolated Verify（`verify.json` exit 0、base `b6dc31a` + T002 の patch = `ee74b57` の product、`c5a13e8` と product の木は同じ）が project Verify と同じ鎖（`rustc 1.100.1` の確認、tools/tests 60 passed、cargo build・cinstall・cargo test・clippy・fmt、cmake・build・install・ctest 120/120、E2E 358 passed + 1 xfailed）を exit 0 で通した。xfail は既存の `test_fuzzy_search.py::test_脱落_…`（strict、M013 で不変）。N4（judgment）: 変えた既存テストの期待値はどれも置き換えた動きか設定キーの集合の追加だけ。(1) `test_config_trigger_key.py` の集合に `"SelectionKeys"`・`"CandidateLayout"` の2行。(2) 1つずつの移動を確かめていた所（`test_key_operations.py` の A 節2本、`test_config_trigger_key.py` の2本、`test_staged_kana_switch.py` の3本、`test_affix_input.py` の E6、`test_hint_narrowing.py` の E10、capi・context の移動のテスト、`basic_test.cpp` の `CtrlJRightAfterStagingEntersReselect`）は、ページの先頭・1ページだけなら同じ先頭・確定しない、に直し、何も確定しないことの assert を足して強めた。(3) Enter/Ctrl-M の決めて閉じるだけを確かめていた所（`test_key_operations.py` の確定キー、`test_candidate_ui.py`、`test_uppercase_rescue.py`、`test_backspace_after_conversion.py`、`test_word_registration.py` の Ctrl-M、capi の `the_confirm_key_in_selection_mode`・`ctrl_m_in_the_inner_window_commits_into_the_word`・`measures_how_learning_changes_the_keystroke_count`（学習の前後で打鍵数が減ることは 11 → 10 で保つ）・`finalize_for_reset_…`（置いた候補を Ctrl-K で作るように替え同じ期待値）、`basic_test.cpp`）は、その場で確定と転送に直した。(4) ラベルの無い1ページ10件を確かめていた所（`test_candidate_ui.py` のラベル、`candidate_list_test.cpp` の `LabelsAreTheSelectionKeys`、`test_fuzzy_search.py` の rank262 のページ、`test_hint_narrowing.py` の `_全候補_から`）。(5) 下準備に1つずつの移動・決めて閉じるだけを使っていた所は、同じ候補をラベル・ページ送り・クリックで選ぶ打鍵列に替え、確かめる性質（学習・登録・Alt の連結・カーソルキーの先確定・取消で戻る）の期待値は保った。`k`・`d` が既定のラベルになったので「ほかの英字」の例を `g` にしたのは E4 の読みどおり。2番目の候補から先頭の候補で確かめる形になった E2E は T002 の Warnings のとおり単体テストが同じ性質を保つ。xfail・skip・`#[allow]`・`#[ignore]`・`DISABLED_`・`GTEST_SKIP` の追加は無い（差分を grep）。N5（judgment）: 新しい E2E `test_candidate_paging.py` と書き換えた E2E は `sekka_session_factory`・`sekka_session`（`e2e/conftest.py` の隔離ハーネス）だけで fcitx5 に接続し、`dbus-run-session`・`~/.config/fcitx5` の文字列は差分に無く、`e2e/conftest.py`・`e2e/dbus_helpers.py` は不変。E2E は project Verify の `--basetemp=/tmp/sekka-e2e-final` の下で動いた。
- **Reference**: .project/review/wave-1.cycle1.md — SC7
- **Finding**: none
- **Fix direction**: none
