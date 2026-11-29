---
id: T002
title: fcitx5-sekka に設定 SelectionKeys・CandidateLayout を足して候補ウィンドウにラベル・ページ・並びを出し、E2E と README で確かめ、版を 0.10.0 にする
wave: 1
deps: [T001]
status: done
agent: build_T002
base: b6dc31a7f3e75815070c6b284cf6fe6d3dcf941f
worktree: null
task_branch: null
files:
  - fcitx5-sekka/src/sekkaconfig.h
  - fcitx5-sekka/src/sekka.h
  - fcitx5-sekka/src/sekka.cpp
  - fcitx5-sekka/src/sekkacandidatelist.h
  - fcitx5-sekka/src/sekkacandidatelist.cpp
  - fcitx5-sekka/test/CMakeLists.txt
  - fcitx5-sekka/test/selection_keys_test.cpp
  - fcitx5-sekka/test/candidate_list_test.cpp
  - fcitx5-sekka/test/registration_test.cpp
  - fcitx5-sekka/test/basic_test.cpp
  - fcitx5-sekka/test/guide_test.cpp
  - fcitx5-sekka/test/hint_key_test.cpp
  - fcitx5-sekka/README.md
  - fcitx5-sekka/README.en.md
  - fcitx5-sekka/CMakeLists.txt
  - fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in
  - e2e/test_candidate_paging.py
  - e2e/dbus_helpers.py
  - e2e/test_config_trigger_key.py
  - e2e/test_key_operations.py
  - e2e/test_affix_input.py
  - e2e/test_hint_narrowing.py
  - e2e/test_word_registration.py
  - e2e/test_staged_kana_switch.py
  - e2e/test_fuzzy_search.py
  - e2e/test_backspace_after_conversion.py
  - e2e/test_alt_passthrough.py
  - e2e/test_candidate_ui.py
  - e2e/test_candidate_ranking.py
  - e2e/test_mru_learning.py
  - e2e/test_learning_persistence.py
  - e2e/test_registration_cursor.py
  - e2e/test_edge_cases.py
  - e2e/test_uppercase_rescue.py
---

# T002 — fcitx5-sekka に設定 SelectionKeys・CandidateLayout を足して候補ウィンドウにラベル・ページ・並びを出し、E2E と README で確かめ、版を 0.10.0 にする

## Context

M013 は候補ウィンドウ（選び直し）を SKK に近い操作にする（`.project/intent/INTENT.md`）。T001 が libsekka に選び直し中の Enter の確定と転送・ページ送り・ラベルのキーでの確定と C ABI 関数 `sekka_context_set_selection_keys` を入れ、libsekka の版を 0.10.0 にする。T002 は fcitx5-sekka の設定（`fcitx5-sekka/src/sekkaconfig.h` の `FCITX_CONFIGURATION`、今は DictionaryPath・UserDictionaryPath・TriggerKey・SandS・StickyShiftKey・HintKey）に `SelectionKeys` と `CandidateLayout` を足す。候補ウィンドウは `fcitx5-sekka/src/sekkacandidatelist.cpp` の `SekkaCandidateList`（今は `pageSize_ = 10` の固定、`layoutHint` は `Vertical` 固定、ラベルは空）で、`sekka.cpp` の `SekkaState::attachCandidateList` が作る。設定を libsekka に渡す既存の形は `SekkaEngine::applyKeyOptions`（M010・M012）。E2E は `sekka_session_factory` と `SetConfig`（`e2e/test_sands_sticky.py`・`e2e/test_hint_narrowing.py` と同じ形）、フル辞書は `e2e/conftest.py` の `fulldict_db`。版の書き換えは M012 の T002 と同じ所。

## Approach

- 規則は INTENT.md の SC1〜SC7 と Edge coverage の Detail が正。fcitx5-sekka は libsekka の候補と選ぶ位置をそのまま写し、どの候補を選ぶかを決めない（N2、憲章 III）。
- 設定: `SelectionKeys` は2つの値の列挙（中段＝`asdfjkl`、既定／数字＝`1234567890`。値の名前・表示名は既存の項目に合わせてよい）、`CandidateLayout` は2つの値の列挙（縦、既定／横）。`applyKeyOptions` と同じ所（新しい入力コンテキスト・設定の再読み込み）で `sekka_context_set_selection_keys` に選んだ文字列を渡す。再起動なしで、次に開く候補ウィンドウから効く（SC4・E9）。
- 候補ウィンドウ: `SekkaCandidateList` の1ページの件数を選ぶキーの文字数にし、ページの先頭は `(sekka_context_get_candidate_index / 件数) * 件数`、各候補のラベルは選ぶキーの文字（例 `a.`・`1.` のような fcitx5 の標準のラベル表示）、`layoutHint` は設定の並び。fcitx5 の標準の `CandidateList` のまま描き、独自に描かない（N3）。fcitx5 側のページ移動（`next`・`prev`）とクリックの確定の経路は、libsekka の選ぶ位置と食い違わないようにする。
- `fcitx5-sekka/src/sekka.h` に T001 の Interface contract のとおりの C の宣言を足す。GoogleTest `fcitx5-sekka/test/selection_keys_test.cpp` で C ABI の返り値と、ページ・ラベル・Enter の動きを確かめ、`fcitx5-sekka/test/CMakeLists.txt` に足す。
- E2E `e2e/test_candidate_paging.py`（日本語のテスト名・コメント）: 隔離 fcitx5 で SC1〜SC4 と E1〜E9 を確かめる。Enter（SC1）は、候補ウィンドウを開いた後の Enter で `CommitString` の確定と `ForwardKey` の Enter が届くことを、第1候補の表示中の Enter と同じ形で見る。ラベルとページ（SC2・SC3）は、候補ウィンドウの候補が7件ずつ・ラベル付きで出ること（`UpdateClientSideUI` などの既存の観測の口）、Ctrl-J・Ctrl-N で次、Ctrl-P で前のページ、`d` で3番目の確定、数字の設定で10件ずつ・`3` で3番目の確定を見る。並び（SC4）は `CandidateLayout` を横にしたときに候補リストの layout が横になることを、観測できる口で見る（観測できない場合は GoogleTest の `layoutHint` で確かめ、その旨を Log に書く）。
- 既存のテスト（files に挙げた `e2e/test_*.py`・GoogleTest）で、置き換えた動き（選び直し中の変換キー・Ctrl-N・Ctrl-P の1つずつの移動、選び直し中の Enter・Ctrl-M が決めて閉じるだけ、ラベルの無い1ページ10件）を確かめている所だけ、期待値を新しい動きに直す。打鍵の列を新しい操作（ラベルのキー・ページ送り）に置き換えて同じ候補を選ぶのはよい。それ以外の期待値は変えない（SC7・N4）。`e2e/test_config_trigger_key.py` は設定キーの期待の集合に `SelectionKeys`・`CandidateLayout` を足す。変えたテストの名前を Log に書く。files に無いテストを変える必要が出たら、`NEEDS-ORCHESTRATOR:` で止める。
- README: `fcitx5-sekka/README.md` の選び直しのキーの表と本文（「Ctrl-J・Ctrl-N 次候補」「Ctrl-P 前候補」「Enter・Ctrl-M 選んでいる候補に決めて候補ウィンドウを閉じる」「数字キーによる番号選択は本家に無いため実装していない（候補に番号ラベルも出さない）」、接辞やヒントの節の「Ctrl-J をくり返すと…順に替える」など）を SC1〜SC3 の動きに直し、設定の表に `SelectionKeys`・`CandidateLayout` の行を足す。`README.en.md` に同じ内容を英語で書く（N7: 実装に無い動きを書かない）。
- 版: `fcitx5-sekka/CMakeLists.txt` の `project(fcitx5-sekka VERSION 0.10.0 LANGUAGES CXX)`・`# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.10.0`（行の形は変えない）・`pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.10.0)`。metainfo は `<releases>` の直後に `<release version="0.10.0" date="<YYYY-MM-DD>"/>` を1行足す（日付はこの task を land する日）。既存の `<release>` 行は1文字も変えない。リンクの仕方（`PkgConfig::SEKKA`）は変えない。
- 公開サブツリー内のコメントは英語。N5（judgment）: E2E は `e2e/conftest.py` の隔離ハーネスだけで行い、`dbus-run-session` を使わず、`~/.config/fcitx5` に書き込まず、実デスクトップの fcitx5 に触れない。N6（judgment）: 公開リポジトリへの push・タグ、`mirror/*` の push、`tools/mirror.sh --push` をしない。
- Verify の `readelf` の出力は `LC_ALL=C` で読む。

## Interface contract

- C ABI 関数 `sekka_context_set_selection_keys`（Rust 側の定義は T001 の `libsekka/src/capi.rs`、C の宣言は T002 の `fcitx5-sekka/src/sekka.h`）:
  - Rust: `pub unsafe extern "C" fn sekka_context_set_selection_keys(ctx: *mut SekkaContextFfi, keys: *const c_char) -> c_int`
  - C: `int sekka_context_set_selection_keys(SekkaContextFfi *ctx, const char *keys);`
  - `keys`: NUL 終端の ASCII 文字列。1〜10 文字で、どの文字も小文字の英字（a-z）か数字（0-9）で、重複が無いものだけを受け付ける。文字の並びがラベルの並び（1ページの件数は文字数）。
  - 返り値: 反映したら 1。`ctx` か `keys` が NULL、受け付けない値、パニックのときは 0 で、それまでの選ぶキーをそのまま保つ。
  - `sekka_context_new` の直後は `asdfjkl` と同じ。ほかの状態（ローマ字バッファ・候補・選ぶ位置）は変えない。
- `sekka_context_get_candidate_index`・`sekka_context_get_candidate_count`（シグネチャは変えない）: 選び直し中の選ぶ位置は常にいずれかのページの先頭か、ラベル・クリックで選んだ位置。フロントエンドは `(index / 選ぶキーの文字数) * 選ぶキーの文字数` をページの先頭として写す。
- 選び直し中の Enter・KP_Enter・Ctrl-M の `sekka_context_process_key_event` は 1 を返し、確定した語を `sekka_context_poll_output` に出し、`sekka_context_take_forward_key` が 1 を返す（第1候補の表示中の Enter と同じ）。

## Intent coverage

- SC1
- SC2
- SC3
- SC4
- SC5
- SC6
- SC7

## Acceptance criteria

1. SC1: `e2e/test_candidate_paging.py` が、候補ウィンドウを開いた後の Enter・Ctrl-M で選んでいる候補の確定と Enter（Ctrl-M）の転送が届き、第1候補の表示中の Enter と同じ形であること（N8）、単語登録中の Enter が今と同じく登録を終えること、ラベルや Enter で確定した後の Ctrl-J で選び直しが始まらないこと（E5）を確かめる。
2. SC2: 同じファイルが、既定（中段）で候補にラベル `a s d f j k l` が付き1ページ7件、`d` でそのページの3番目が確定し改行が入らないこと、候補の無い位置のラベルが何もしないこと（E2）、`A`・`g`・`1` が今と同じこと（E3・E4）、数字の設定で1ページ10件・`3` で3番目が確定すること、単語登録の中でもラベルが使えること（E6）、候補ウィンドウの外の `a`・`1`・Ctrl-N・Ctrl-P・Enter が今と同じこと（N1）を確かめる。
3. SC3: 同じファイルが、Ctrl-J・Ctrl-N で次のページの先頭、Ctrl-P で前のページの先頭、端で反対の端、1ページだけなら同じ先頭（E1）、ページを移った後の Esc・Ctrl-G が始める前の候補に戻ること（E7）、ページを移っても何も確定・転送されないこと（N9）、ヒントで絞り込んだ候補がページに分かれること（E8）を確かめる。
4. SC4: `CandidateLayout` を横にすると候補リストの layout が横になり、既定は縦であること、`SelectionKeys`・`CandidateLayout` を `SetConfig` で変えると再起動なしで次に開く候補ウィンドウから効くこと（E9）を確かめる。`GetConfig` の desc に2つの項目が出て既定が中段・縦であることを確かめる。
5. SC5: `fcitx5-sekka/README.md` と `fcitx5-sekka/README.en.md` が SC1〜SC4 の動きを同じ内容で書き、設定の表に2つの行がある。
6. SC6: CMakeLists の3か所が 0.10.0、metainfo の先頭が `<release version="0.10.0" date="YYYY-MM-DD"/>` で既存の行は不変。cinstall の後 `pkg-config --modversion sekka` が `0.10.0`、`libsekka.so.0.10.0` の SONAME が `libsekka.so.0.10`、install した `sekka.so` の `NEEDED` に `libsekka.so.0.10` があり `libsekka.so.0.9` が無い（E10）。
7. SC7: project Verify がすべて通る。既存のテストの変更は置き換えた動きと設定キーの集合の追加だけで、変えたテストの名前が Log にある。

## Verify

```bash
grep -qF 'sekka_context_set_selection_keys' fcitx5-sekka/src/sekka.h && grep -qF '"SelectionKeys"' fcitx5-sekka/src/sekkaconfig.h && grep -qF '"CandidateLayout"' fcitx5-sekka/src/sekkaconfig.h && grep -qF 'SelectionKeys' fcitx5-sekka/README.md && grep -qF 'SelectionKeys' fcitx5-sekka/README.en.md && grep -qF '"SelectionKeys"' e2e/test_config_trigger_key.py && test -f e2e/test_candidate_paging.py && grep -qxF 'project(fcitx5-sekka VERSION 0.10.0 LANGUAGES CXX)' fcitx5-sekka/CMakeLists.txt && grep -qxF '# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.10.0' fcitx5-sekka/CMakeLists.txt && grep -qxF 'pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.10.0)' fcitx5-sekka/CMakeLists.txt && grep -A1 -F '<releases>' fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in | grep -qE '^    <release version="0\.10\.0" date="[0-9]{4}-[0-9]{2}-[0-9]{2}"/>$' && grep -qxF '    <release version="0.9.0" date="2026-11-29"/>' fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in && grep -qxF '    <release version="0.1.0" date="2026-09-26"/>' fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in && nix develop --command rustc --version | grep -qF 'rustc 1.100.1' && nix develop --command bash -c 'export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-final) && test "$(pkg-config --modversion sekka)" = 0.10.0 && LC_ALL=C readelf -d "$SEKKA_PREFIX/lib/libsekka.so.0.10.0" | grep -qF "Library soname: [libsekka.so.0.10]" && SO="$(find "$SEKKA_PREFIX" -path "*/fcitx5/sekka.so" | head -n1)" && test -n "$SO" && LC_ALL=C readelf -d "$SO" | grep -qF "Shared library: [libsekka.so.0.10]" && ! LC_ALL=C readelf -d "$SO" | grep -qF "libsekka.so.0.9"'
```
<!-- 前半の grep は T002 の宣言・設定・README 日英・設定キーの集合・E2E のファイルと版の書き換えを確かめる。後半は project Verify と同じ順で全層を流し、版と SONAME と sekka.so の結び付きを LC_ALL=C で確かめる。 -->

Heavy: yes

## Log

- 2026-11-29 — created by orchestrator (quick lane)
- 2026-11-29 — build_T002: 実装。`sekkaconfig.h` に `SelectionKeys`（列挙 `SelectionKeysChoice`、保存名がそのままキーの文字列 `asdfjkl`（既定）・`1234567890`、`selectionKeysString`）と `CandidateLayout`（`CandidateLayoutChoice` の `Vertical`（既定）・`Horizontal`、I18N 注釈つき）。`sekka.h` に `sekka_context_set_selection_keys` の宣言。`sekka.cpp` の `applyKeyOptions` で選ぶキーを libsekka に渡し、`attachCandidateList` で同じ文字列と並びを `SekkaCandidateList` に渡す（候補リストは毎回作り直すので、設定の変更は再起動なしで次の候補ウィンドウから効く）。`SekkaCandidateList` は1ページの件数＝選ぶキーの文字数、ページの先頭は `(index / 件数) * 件数`、ラベルは `a. ` の形、`layoutHint` は設定の並び。UI からのページ移動（`next`・`prev`・`setPage`）は `sekka_context_select_candidate` で libsekka の選ぶ位置を新しいページの先頭に移してからコールバックで再描画する（ラベルのキーが表示中のページから選ぶように）。版は CMakeLists の3か所を 0.10.0、metainfo の `<releases>` の直後に `<release version="0.10.0" date="2026-11-29"/>`。README 日英に SC1〜SC4 の動き（ラベル・ページ送り・Enter の確定と改行・ラベルでないキー・単語登録の中のラベル・ヒントのページ分け）と設定の表の2行。
- 2026-11-29 — build_T002: 新しいテスト。GoogleTest `fcitx5-sekka/test/selection_keys_test.cpp`（C ABI の返り値・拒否で前の値を保つ・ラベルとページの件数・libsekka の選ぶ位置のページを写す・UI のページ移動が libsekka の位置を動かす・ラベルの確定と E2/E5・Enter/Ctrl-M の確定と転送・layoutHint・設定の既定）。E2E `e2e/test_candidate_paging.py` 21 件（SC1〜SC4・E1〜E9・N1・N8・N9。並び（SC4）は `UpdateClientSideUI` の layoutHint で観測できた）。
- 2026-11-29 — build_T002: 変えた既存テスト（置き換えた動き＝選び直し中の1つずつの移動・Enter/Ctrl-M の決めて閉じるだけ・ラベルの無い1ページ10件、と設定キーの集合）。GoogleTest: `SekkaOperationTest.CtrlJRightAfterStagingEntersReselect`（選ぶキー `a` で1ページ1件にして次のページ、Enter は確定と転送）、`SekkaOperationTest.OtherKeyInReselectConfirmsAndContinues`（`k` が既定の選ぶキーになったので `g`）、`SekkaCandidateListTest.LabelsAreEmpty`→改名 `LabelsAreTheSelectionKeys`。E2E: `test_config_trigger_key.py` の `test_設定スキーマにあいまい検索閾値の項目が無い`（集合に2つ追加）・`test_トリガーキーを変えると選び直し中の次候補も新しいキーで進む`・`test_トリガーキーを空リストにするとどのキーでも変換が起きない`（1ページだけなので同じ先頭・確定しない）。`test_key_operations.py` の `test_選び直しモードで次候補キーが選択位置を1つ進める`→`test_選び直しモードで次ページキーは1ページだけなら同じページの先頭を選ぶ`、`test_選び直しモードでCtrl_Pが選択位置を1つ戻す`→`test_選び直しモードでCtrl_Pは1ページだけなら同じページの先頭を選ぶ`、`test_選び直しモードの確定キーが候補を確定表示状態へ戻す`→`test_選び直しモードの確定キーが候補を確定してキーを転送する`、`test_選び直しモードでその他のキーは選択中の候補を確定してから新しい入力になる`（`d`→`g`、Ctrl-J の前進を外す）。`test_candidate_ui.py` の `test_プリエディットと候補列が標準シグナルだけで届く`（Enter で確定と転送）、`test_候補のラベルがすべて空文字列である`→`test_候補のラベルは既定の選ぶキーである`（レイアウトの docstring も）。`test_affix_input.py` の `_候補をすべて集める`・`_候補を選んで確定する`（ページ単位・ラベルで確定、確定は「語」だけ）、`test_接頭辞_chouとCtrlJで超が出て次の語で確定しちょうの読みで学習される`（Return→ラベル `a`）、`test_接頭辞のCtrlJのくり返しはちょうの候補を順に替える`→`test_接頭辞のCtrlJのくり返しはちょうの候補ウィンドウのページを送る`。`test_alt_passthrough.py` の `test_Alt印字キーで確定した候補は学習される`（フル辞書の Kanji の2ページ目の先頭を C-n で選ぶ）、`test_登録中のAlt印字キーは何もせず登録した語の確定表示ではAltを外して連結する`（`C-n` を内側の候補ウィンドウのラベル `s` に）。`test_backspace_after_conversion.py` の `test_選び直しで確定表示にした語のBackSpaceも元のローマ字に戻る`→`test_選び直し中のBackSpaceも元のローマ字に戻る`（その状態が無くなった）。`test_candidate_ranking.py` の `_学習を1回記録して候補列を返す`・`_選び直しを確定する`（ラベルで確定）。`test_fuzzy_search.py` の `test_埋没_Henkaでは変換がSymSpellブロックの奥に存在する`（262//7 ページ送る）。`test_hint_narrowing.py` の `_全候補_から`（Ctrl-N 1回で次のページ、上限 1000 ページ）、`test_E10_…`→`test_E10_選び直しのCtrl_JとCtrl_NとCtrl_Pとラベルは絞り込んだ候補の中で働きEscとCtrl_Gは第1候補に戻る`。`test_learning_persistence.py` の `_学習を1回記録する`（ページ送り＋ラベル。`test_mru_learning.py`・`test_user_dict_default_path.py` もこれを使う）、`test_mru_learning.py` は docstring の打鍵列だけ。`test_registration_cursor.py` の `test_登録中の打ちかけや変換中のカーソルキーは先に確定してから動く`（候補の選択中は開いた直後の「石」、期待値の「席」を「石」に）。`test_staged_kana_switch.py` の `test_選び直しの間のqは選んでいる候補を確定して次のローマ字になる`・`test_選び直しのほかのキーは今までどおり動く`（ページ単位、Enter は確定と転送）・`test_変換キーをスペースにすると選び直しのスペースは今までどおり次の候補へ進む`→`…次のページへ進む`。`test_word_registration.py` の `test_候補ウインドウ中から入った登録を取り消すと同じ候補を選んだウインドウへ戻る`・`test_登録中の候補ウインドウで選んだ候補をEnterでそのまま登録する`（先頭の「石」で）、`test_登録中の候補ウインドウのCtrlMは決定だけで登録しない`→`test_登録中の候補ウインドウのCtrlMは単語に入れるだけで登録しない`。
- 2026-11-29 — build_T002: 実行結果。cinstall の後 ctest 120/120 通過。E2E 全体（`--basetemp=/tmp/sekka-e2e-m013-t002`）: 354 passed・4 failed・1 xfailed。うち3件（`test_candidate_ranking.py` の Moto、`test_hint_narrowing.py` の Wa;heiwa と E10）は直して個別に再実行し通過（25 passed）。残る1件は files に無い `e2e/test_uppercase_rescue.py::test_KAnjiの半角英字とローマ字のままの確定は打ったとおりのKAnjiになる`（253行）: 選び直し中の Ctrl-L の後の Enter が「決めて閉じるだけで、確定は次の語の1文字目」である置き換えた動きを確かめているため、M013 では Enter の時点で `KAnji` が確定して Enter が転送され、次の `KAnji` の打鍵では何も確定しない。task の Verify（project Verify）はこの1件で落ちるので、全体はまだ流していない。
- NEEDS-ORCHESTRATOR: `e2e/test_uppercase_rescue.py` を T002 の files に足して、置き換えた動き（選び直し中の Enter）に合わせて変えてよいか — readings: (a) 足してよい: 245〜251行を「Enter の観測で `_コミット列(step) == ["KAnji"]` と ForwardKey 1件」にし、続く `_文字列を打つ(session, "KAnji")` は確定が空であることを見てから Ctrl-G の節へ進める（SC7 の置き換えた動きの範囲）。(b) 足さない: 別の task か計画の修正で扱う。
- 2026-11-29 — Orchestrator answer: (a) — `e2e/test_uppercase_rescue.py` の該当テストは置き換えた動き（選び直し中の Enter が決めて閉じるだけ）を確かめているので、INTENT SC7 の例外の範囲で書き換えてよい。task の files に `e2e/test_uppercase_rescue.py` を足した（plan defect の修正、files だけ）。files は base の task ファイルで照合されるため、attempt 1 の作業ツリー（29 ファイル）は `/tmp/claude-1000/-home-yuta-Documents-sekka-fcitx5/0dc8bd3c-483a-4add-9f52-0a3aceb7f0fd/scratchpad/m013-t002-attempt1/work.tar` に退避してから primary を HEAD に戻し、この修正を checkpoint した新しい base で同じ coder に続けさせる。
- 2026-11-29 — build_T002: 再開（base b6dc31a）。attempt-1 の作業ツリーを task ファイルを除いて戻し、`e2e/test_uppercase_rescue.py` の `test_KAnjiの半角英字とローマ字のままの確定は打ったとおりのKAnjiになる` を置き換えた動きに合わせて変えた（選び直し中の Ctrl-L の後の Enter でその場で `KAnji` が確定し ForwardKey が1件届く、続く `KAnji` の打鍵では何も確定しない、Ctrl-G の節はそのまま）。
- 2026-11-29 — build_T002: task の Verify をリポジトリの根から全体で実行（10分を超えるためバックグラウンドの1ジョブで流して終了を待った）: exit 0。tools/tests 60 passed、cargo test（lib 565 passed・1 ignored、tests 21+14+3+18+1）、clippy 警告なし、fmt 通過、ctest 120/120、E2E 358 passed・1 xfailed（508s、`--basetemp=/tmp/sekka-e2e-final`）、`pkg-config --modversion sekka` = 0.10.0、SONAME `libsekka.so.0.10`、`sekka.so` の NEEDED に `libsekka.so.0.10` あり `libsekka.so.0.9` なし。
- 2026-11-29 — orchestrator Verify (sidecar gsd-path-verify/task-t002-verify): pass, exit 0; output tail:
  ```
      Checking memmap2 v0.9.11
      Checking getrandom v0.4.2
      Checking is-terminal v0.4.17
      Checking parking_lot v0.11.2
      Checking rayon v1.11.0
      Checking regex-automata v0.4.14
      Checking sled v0.34.7
      Checking criterion-plot v0.5.0
      Checking clap v4.6.0
      Checking tempfile v3.27.0
      Checking serde v1.0.228
      Checking serde_json v1.0.149
      Checking regex v1.12.3
      Checking tinytemplate v1.2.1
      Checking sekka v0.10.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t002-verify/libsekka)
      Checking half v2.7.1
      Checking ciborium-ll v0.2.2
      Checking ciborium v0.2.2
      Checking criterion v0.5.1
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 3.33s
  ```
