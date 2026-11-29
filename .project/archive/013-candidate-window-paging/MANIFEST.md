# Archive — 013-candidate-window-paging

Milestone: candidate-window-paging
Shipped: 2026-11-29
Final verdict: all criteria met; project verify passed
Waves: 1  Tasks: 2 done / 2 total  Review cycles used: 1
Carried forward: none

## Success criteria at ship

| Criterion | Verdict | Evidence |
|-----------|---------|----------|
| Enter: 選び直し中（候補ウィンドウの表示中）の Enter・Ctrl-M は、選んでいる候補を確定し（学習は今の確定と同じ）、Enter をアプリに渡す（改行が入る）。`Kanji` Ctrl-J Ctrl-J Enter は第1候補の確定と改行になる。第1候補の表示中の Enter（確定と改行）、ローマ字の入力中の Enter、単語登録中の Enter（登録を終える）は今と同じ。 | met | .project/review/wave-1.cycle1.md — SC1; evidence: T002 の isolated Verify の E2E（`e2e/test_candidate_paging.py`）: `Kanji` Ctrl-J Ctrl-J Enter と Ctrl-M で、確定（CommitString「漢字」）→ 転送（ForwardKey）の順と中身が第1候補の表示中の同じキーと一致し、候補ウィンドウが閉じてプリエディットは空（N8: 改行だけを送って候補を捨てない）。ローマ字の入力中の Enter は `Kanji` を確定して転送（今と同じ）、単語登録の候補ウィンドウの Enter は選んでいる候補を単語に入れて登録を終え転送なし（今と同じ）。E5: ラベル・Enter で確定した後の Ctrl-J は選び直しを始めず、二度確定しない。学習は今の確定と同じ `finalize_staged` を通り、capi テスト `enter_in_the_candidate_window_commits_and_forwards_like_the_first_candidate` が2ページ目の先頭を Enter で確定した語が次の変換の先頭になることを確かめた。既存 E2E `test_key_operations.py` の `test_選び直しモードの確定キーが候補を確定してキーを転送する`（Enter・Ctrl-M）、`test_candidate_ui.py`、`test_staged_kana_switch.py`、`test_uppercase_rescue.py` も新しい動きで pass。登録の中の Ctrl-M と転送するキーの読みは T001・T002 の Warnings。 |
| 選ぶキー: 設定「候補を選ぶキー」（`SelectionKeys`）で中段（`a s d f j k l`、既定）と数字（`1 2 3 4 5 6 7 8 9 0`）を選べる。候補ウィンドウの各候補にそのキーのラベルが付き、修飾の無いそのキー（小文字の英字・数字）を押すと、表示中のページのその位置の候補を確定する（改行は入らない、学習は今の確定と同じ）。候補の無い位置のラベルのキーは消費して何もしない。候補ウィンドウの外（ローマ字の入力中・第1候補の表示中）と、ラベルに使っていないキー（中段のときの数字やほかの英字、数字のときの英字、大文字）の動きは今と同じ（選んでいる候補を確定して次のローマ字にする、など）。 | met | .project/review/wave-1.cycle1.md — SC2; evidence: T002 の isolated Verify の E2E: 既定でラベル `a. `〜`l. `・1ページ7件、`d` でそのページの3番目を確定し ForwardKey なし、2ページ目の `a` はそのページの先頭（E6 も含めて表示中のページの位置）。E2: `chou>` の6件のページで `l` は何も確定・転送せず、まだ候補ウィンドウのまま `a` で先頭が確定。E3: Shift+`A`（大文字）、E4: 中段のときの `g`・`1`、数字のときの `a` は、第1候補の表示中に同じキーを押したときと同じく選んでいる候補を確定して次の入力になる（SandS・sticky shift は `sekka_context_process_key_event` の `keys.press` が先に大文字の keysym に書き換えてから `route_key` に渡すので同じ経路）。数字の設定で `1. `〜`0. `・10件・`3` で3番目。E6: 単語登録の候補ウィンドウにも中段のラベルが付き、`d` で3番目が単語に入りアプリへは何も出ない。N1（criterion SC2）: `test_N1_…` で候補ウィンドウの外の `a`・`1`・Ctrl-N・Ctrl-P・Enter が今と同じ（ほかの既存 E2E も変わらず pass）。N2（judgment）: どの候補を確定するかは libsekka の `select_by_label`（`page_start() + position`）が決め、`handle_selecting_key` がラベルのキーを判定する。fcitx5-sekka はラベルの文字列を付け、`(index / 件数) * 件数` で libsekka の選ぶ位置のページを写すだけで、候補の並べ替え・絞り込みはしない（`sekkacandidatelist.cpp` の `loadCandidates` は libsekka の候補をその順で読む）。UI のページボタン（`next`・`prev`・`setPage`）は `sekka_context_select_candidate` で libsekka の選ぶ位置を新しいページの先頭へ移してから再描画し、ラベルのキーの対象は libsekka が持つ位置のまま食い違わない（`SelectionKeysTest.UiPageMoveMovesLibsekkaSelection`）。 |
| ページ送り: 1ページの件数は選ぶキーの数（中段 7、数字 10）。候補ウィンドウを開いたときは1ページ目の先頭を選ぶ。変換キー（`TriggerKey`、既定 Ctrl-J）と Ctrl-N は次のページへ、Ctrl-P は前のページへ移り、移った先のページの先頭を選ぶ。最後のページの次は最初のページ、最初のページの前は最後のページ。1ページしかないときは同じページの先頭を選ぶ。Esc・Ctrl-G（選び直しを始める前の候補に戻る）、BackSpace、Ctrl-A・Ctrl-U・Ctrl-I・Ctrl-K・Ctrl-L・Ctrl-E、Ctrl-R、Space、`q` の動きは今と同じ。ヒントで絞り込んだ候補（M012）は絞り込んだ候補をページに分ける。 | met | .project/review/wave-1.cycle1.md — SC3; evidence: T002 の isolated Verify の E2E: `Kanji` の候補ウィンドウ（3ページ以上、最後のページ以外は7件）で、開いたときは1ページ目の先頭、Ctrl-J → 2ページ目、Ctrl-N → 3ページ目、Ctrl-P → 2ページ目、Ctrl-P → 1ページ目の各先頭（カーソル0・ラベル・プリエディットがページの先頭）、1ページ目の Ctrl-P は最後のページ、最後のページの Ctrl-J は1ページ目（E1 の端）。`chou>` の1ページだけでは Ctrl-J・Ctrl-N・Ctrl-P とも同じページの先頭（E1）。変換キー（`TriggerKey`）は `test_config_trigger_key.py` の Ctrl-Space と `test_staged_kana_switch.py` の Space（`TriggerKey=space` で次のページの先頭へ）で、ページ送りとして扱われ何も確定しない。N9（criterion SC3）: どのページ移動も CommitString・ForwardKey を出さない。E7: 2ページ移った後の Esc・Ctrl-G は選び直しを始める前の候補（第1候補）に戻り何も確定しない。E8: `Kou;ku` の絞り込んだ候補が7件ずつのページに分かれ、全候補が く の字を持ち、2ページ目でラベル `s` がその2番目を確定（capi テスト `hint_narrowed_candidates_are_split_into_pages` も ok）。BackSpace・Ctrl-A/U/I/K/L/E・Ctrl-R・Space・`q` は `handle_selecting_key` の該当行が不変で、既存 E2E（`test_backspace_after_conversion.py`・`test_staged_kana_switch.py` の `q`・Space・Ctrl-K、`test_word_registration.py` の Ctrl-R、`test_uppercase_rescue.py` の Ctrl-L）が pass。 |
| 並び: 設定「候補の並び」（`CandidateLayout`）で縦（既定、今と同じ）と横を選べ、候補ウィンドウがその並びで出る（fcitx5 の標準の候補リストの `layoutHint`）。`SelectionKeys` と `CandidateLayout` は fcitx5 を再起動せずに、次に開く候補ウィンドウから効く。 | met | .project/review/wave-1.cycle1.md — SC4; evidence: T002 の isolated Verify の E2E: `GetConfig` の value と desc に `SelectionKeys`（既定 `asdfjkl`）と `CandidateLayout`（既定 `Vertical`）がある。既定の候補ウィンドウは `UpdateClientSideUI` の layoutHint が 1（Vertical）。候補ウィンドウを開いている間に `SetConfig` で `CandidateLayout=Horizontal`・`SelectionKeys=1234567890` にすると、再起動せずに次に開いた候補ウィンドウが layoutHint 2（Horizontal）・`1. `〜`0. ` の10件、戻すと 1・7件（E9）。設定は `FCITX_CONFIGURATION` の `Option<SelectionKeysChoice>` と `OptionWithAnnotation<CandidateLayoutChoice, …I18NAnnotation>`（`sekkaconfig.h`）で、`attachCandidateList` が候補リストを作るたびに設定を読み直す。N3（judgment）: 並びは fcitx5 の標準の `CandidateList::layoutHint()` が `layout_` を返すだけ、ラベルは標準の `label()` が `a. ` の形の `Text` を返すだけで、`SekkaCandidateList` は `CandidateList`・`CursorMovableCandidateList`・`PageableCandidateList` を実装したまま独自の描画は無い（`sekkacandidatelist.cpp`・`.h` の差分）。fcitx5 全体の縦の設定には任せていない（スコープ外の拒否どおり）。 |
| README: `fcitx5-sekka/README.md` と `fcitx5-sekka/README.en.md` の選び直しのキーの表と本文が SC1〜SC3 の動きに合い（数字キーの番号選択が無いという記述、Ctrl-J で次候補・Ctrl-N/Ctrl-P で1つずつという記述を直す）、設定の表に `SelectionKeys`・`CandidateLayout` の行がある。日英は同じ内容。 | met | .project/review/wave-1.cycle1.md — SC5; evidence: `fcitx5-sekka/README.md` と `fcitx5-sekka/README.en.md`（landing `ee74b57` の差分と sidecar の本文を読んだ）: 選び直し中の Ctrl-J の意味が「次のページへ進む」、表にラベルのキー（表示中のページのその位置を確定・改行なし）、Ctrl-J・Ctrl-N（次のページの先頭、最後の次は最初）、Ctrl-P（前のページの先頭、最初の前は最後）、Enter・Ctrl-M（確定して Enter（Ctrl-M）をアプリへ・改行が入る）。本文に既定の中段7件・数字10件、ラベルでないキー・大文字は表に無いキー、候補の無い位置は何もしない、1ページだけのとき、ページ移動は確定しない、移動後の Esc・Ctrl-G、確定した語は選び直せない、候補ウィンドウの外は変わらない、登録の中でもラベル・Enter は登録を終える、ヒントの候補もページに分ける、並びは `CandidateLayout`。「数字キーによる番号選択は本家に無いため実装していない」「次候補」「前候補」「Ctrl-J をくり返すと…順に替える」は消え（`grep` で残りは本家の Space の説明だけ）、設定の表に `SelectionKeys`・`CandidateLayout` の行がある。日英は同じ段落・同じ表の行で同じ内容。N7（judgment）: 前のページ専用の別キー・両方のキーの同時使用など実装に無い動きは書かれておらず、書かれた動きはどれも SC1〜SC4 の E2E（`test_candidate_paging.py`）か既存テストで確かめた動きだけ。 |
| 版: libsekka は `libsekka/Cargo.toml` の `[package]` が `version = "0.10.0"`、`libsekka/Cargo.lock` の `name = "sekka"` の項が `version = "0.10.0"`（lock の変化は `sekka` の版の1行だけ）。cinstall の後 `pkg-config --modversion sekka` が `0.10.0`、`$SEKKA_PREFIX/lib/libsekka.so.0.10.0` の SONAME が `libsekka.so.0.10`。fcitx5-sekka は `project(fcitx5-sekka VERSION 0.10.0 LANGUAGES CXX)`・`# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.10.0`（行の形は変えない）・`pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.10.0)`、metainfo の `<releases>` の先頭に `<release version="0.10.0" date="<land した日>"/>` が1行増え、既存の `<release>` 行は1文字も変わらない。install した `sekka.so` の `NEEDED` に `libsekka.so.0.10` があり、`libsekka.so.0.9` は無い。 | met | .project/review/wave-1.cycle1.md — SC6 |
| project Verify（M012 と同じコマンド）がレビュー対象 HEAD ですべて通る。既存のテストの期待値を変えてよいのは、置き換えた動き（選び直し中の変換キー・Ctrl-N・Ctrl-P の1つずつの移動、選び直し中の Enter・Ctrl-M が決めて閉じるだけであること、ラベルの無い1ページ10件の候補ウィンドウ）を確かめている所と、`e2e/test_config_trigger_key.py` の設定キーの期待の集合に `SelectionKeys`・`CandidateLayout` を足す所だけ。 | met | .project/review/wave-1.cycle1.md — SC7 |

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
- tasks/T001-candidate-paging-core.md
- tasks/T002-candidate-paging-frontend.md

## Notes

- none
