---
id: T001
title: 単語登録のポップアップでカーソルを動かせるようにし、入力・変換・削除をカーソルの位置で行う
wave: 1
deps: []
status: done
agent: build_T001
base: 68c411403f7e2825f89031da2fe96fb973c3b908
worktree: null
task_branch: null
files:
  - libsekka/src/context.rs
  - libsekka/src/capi.rs
  - fcitx5-sekka/src/sekka.cpp
  - fcitx5-sekka/test/registration_test.cpp
  - e2e/test_registration_cursor.py
---

# T001 — 単語登録のポップアップでカーソルを動かせるようにし、入力・変換・削除をカーソルの位置で行う

## Context

単語登録（Ctrl-R）の中で組み立てる単語は `RegistrationSession.draft`（`libsekka/src/context.rs:348-362`）で、カーソルを持たない末尾追加だけの `String` になっている。内側の段の確定は `absorb_registration_output`（`context.rs:905-912`）が `draft` の末尾に足し、BackSpace は `pop_registration_draft`（`:929-937`）が末尾を消し、変換されない印字可能文字は `push_registration_draft`（`:953-961`）が末尾に足す。登録中のキーは `handle_registration_key`（`libsekka/src/capi.rs:509-562`）が振り分け、普段ならアプリに渡すキー（←/→/Home/End/Delete）は手順4の `would_forward_outside_registration`（`capi.rs:449-465`）で何もせず捨てる。表示は `SekkaState::updateRegistrationPanel`（`fcitx5-sekka/src/sekka.cpp:346-406`）で、`wordText.setCursor(word.size())` がカーソルを末尾に固定している（client preedit 対応の経路 `:375-387` と非対応の経路 `:388-400` の両方）。`sekka_context_get_preedit_cursor_pos`（`capi.rs:812-833`）は登録中は単語のバイト長を返し、fcitx5-sekka はまだ呼んでいない。INTENT SC1〜SC3 と E1〜E6・N1〜N4、ユーザーの裁定 D1 (a)（←/→・Home/End）、D2 (a)（Delete を入れる）、D3 (a)（打ちかけ・変換中は何もしない）がこの task の契約になる。本家 Sekka は登録に Emacs のミニバッファ（`emacs/sekka.el:686` の `read-string`）を使い、カーソルを自由に動かせる（判断材料）。

## Approach

- `RegistrationSession` に、その段の単語（`draft`）の中のカーソル位置を持たせる。単位は Unicode のコードポイント（`char`）で、0〜`draft.chars().count()`（INTENT E3）。登録を始めたとき（`begin_registration`）は 0。段ごとに別のカーソルを持つ（入れ子、SC3）。
- 挿入はすべてカーソルの位置で行い、カーソルは入れた文字列の後ろに移す: 内側の段の確定（`absorb_registration_output`。入れ子で内側の登録を終えた語が外側に上がる経路を含む、E4）と、変換されない印字可能文字（`push_registration_draft`）。BackSpace（内側の段が使わなかったとき、`pop_registration_draft`）はカーソルの前の1文字を消し、先頭では何もしない（E1）。
- 新しいキーは `handle_registration_key` の、手順4（`would_forward_outside_registration` で捨てる）より前で扱う: 修飾なしの ←（`0xFF51`）・→（`0xFF53`）・Home（`0xFF50`）・End（`0xFF57`）・Delete（`0xFFFF`）。テンキーの同じキー（`KP_Left` など）を足すかは、既存の Enter と `KP_Enter` の扱いにそろえて coder が決め、足したら Log に書く。いちばん内側の段（`active()`）が打ちかけ（ローマ字のバッファや preedit が空でない）・変換の表示・候補の選択中のときは、何もせずに受け取る（SC2・N2。確定も候補の変更もしない）。内側の段が空のときだけ、いちばん内側の段のカーソルを動かす・消す。先頭での ←、末尾での → と Delete、空の単語での操作、Home・End のくり返しは何も変えない（E1・E2・E6）。Emacs 風の Ctrl-B/F/A/E は足さない（INTENT Scope: out）。
- 登録していないときの ←/→/Home/End/Delete の扱い（`route_key` が今までどおりアプリに渡す）は変えない（N1）。登録中は今までどおり何もアプリに渡さない（REG-02）。
- 表示用の単語 `registration_word()`（`context.rs:999-1005`）は、いちばん内側の段の `draft` のカーソルの前・内側の段の preedit（打ちかけのローマ字か変換候補）・カーソルの後ろ、の順につなぐ。表示のカーソルは、カーソルの前の部分と内側の preedit の後ろ（SC1）。
- C ABI: 既存の `sekka_context_get_preedit_cursor_pos` の型は変えない（N3）。その一般の意味「`sekka_context_get_preedit` が返す文字列の中のカーソルのバイト位置」に合わせ、登録中は上の表示のカーソルの UTF-8 のバイト位置を返すようにし、doc コメントの登録中の説明（今は「単語のバイト長」）を直す。新しい関数は要らない。足す場合は `sekka_` 接頭辞・`catch_unwind`・NULL 安全にし、`fcitx5-sekka/src/sekka.h` の宣言も要るので、この task の files の外になる → blocked で返す。`capi.rs` の C ABI の単体テストに、登録中のカーソルのバイト位置（多バイト文字を含む）を足す（憲章 II）。
- fcitx5-sekka: `updateRegistrationPanel` の2つの経路で、`setCursor(word.size())` を `sekka_context_get_preedit_cursor_pos` の値に置き換える（バイト位置のまま渡す。範囲外なら末尾に丸める）。client preedit 側（読み）には今までどおり `setCursor` を呼ばない（D-170）。`fcitx5-sekka/test/registration_test.cpp` に、← の後のカーソルのバイト位置が単語の途中になることを確かめる GoogleTest を足す。コメントは英語（公開サブツリー）。
- E2E: 新しいファイル `e2e/test_registration_cursor.py` に、隔離 fcitx5（`e2e/conftest.py` の `sekka_session_factory`）で SC1〜SC3・E1〜E6・N1 を確かめるテストを置く。既存の `e2e/test_word_registration.py` の補助（`_panel`・`_打つ`・`_文字列を打つ`・`registration_dict_db` の作り方）を参考にし、必要なら同じものを新しいファイルの中に書く（既存のファイルは変えない）。ポップアップの文字列は `UpdateClientSideUI` の body[0]、カーソルは body[1]（preedit のカーソル、バイト）で読む。E3 の held-out テストは名前を付けて同じファイルに置き、漢字・かな・全角記号・絵文字（例: 「日本語」「かな」「＃」「😀」）を混ぜた単語で、移動・挿入・BackSpace・Delete の後のカーソルのバイト位置と文字列が崩れないことを確かめる。辞書は、テストの中で読みと語を足した小さな SKK 辞書を `convert_skk_dictionary` で作る。テスト名・コメントは日本語。
- 検証の安全（N4）: E2E は `e2e/conftest.py` の隔離ハーネスだけを通す。`dbus-run-session` を使わない、`~/.config/fcitx5` に書かない。
- 既存のテストの期待値（`test_word_registration.py`・`registration_test.cpp`・`context.rs` と `capi.rs` の既存の登録のテスト）は変えない。末尾で入力する限り、今までと同じ結果になる。

## Interface contract

- None

## Intent coverage

- SC1
- SC2
- SC3
- SC4

## Acceptance criteria

1. SC1: 隔離 fcitx5 の E2E（`e2e/test_registration_cursor.py`）で、登録のポップアップの ← と → がカーソルを1文字ずつ、Home と End が先頭と末尾に動かす。打ったかな・変換の結果・変換されない印字可能文字はカーソルの位置に入り、カーソルはその後ろに移る。BackSpace はカーソルの前、Delete はカーソルの後ろの1文字を消す。`UpdateClientSideUI` の preedit の文字列とカーソル位置（バイト）がそのとおりになる。E1（先頭での ← と BackSpace、末尾での → と Delete は何も変えない）、E2（空の単語でこれらのキーは何も変えない）、E6（Home・End のくり返しは2回目以降何も変えない）を、同じファイルのテストが確かめる。N1: 登録していないときに ←/→/Home/End/Delete がアプリに渡る（ForwardKey される）ことを同じファイルのテストが確かめ、既存の E2E の期待値は変わらない。
2. SC2: 登録中に、ローマ字の打ちかけ、または変換の表示・候補の選択中に ←/→/Home/End/Delete を押すと、単語・打ちかけ・候補・カーソルのどれも変わらず、何も確定しない（N2）。E2E と `context.rs` の単体テストで確かめる。
3. SC3: Enter で、カーソルの位置に入れた文字を含めて見えている単語どおりに登録され、同じ読みの次の変換で第1候補になる（E5）。Esc・Ctrl-G での取り消しは今までどおり登録前の表示に戻る。入れ子の登録で、内側の登録を終えた語が外側の段のカーソルの位置に入り、外側のカーソルがその語の後ろに移る（E4）。E2E と `context.rs` の単体テストで確かめる。
4. E3 held-out: カーソルは Unicode のコードポイント単位で動き、fcitx5 にはその位置までの UTF-8 のバイト数で渡す。`e2e/test_registration_cursor.py` の名前を付けたテストが、漢字・かな・全角記号・絵文字を混ぜた単語で、移動・挿入・BackSpace・Delete の後の preedit の文字列とカーソルのバイト位置が崩れないことを確かめ、passed になる。`capi.rs` の C ABI の単体テストと `fcitx5-sekka/test/registration_test.cpp` も、多バイト文字の単語の途中のカーソルのバイト位置を確かめる。
5. N3: 既存の C ABI 関数の型は変わらない（`fcitx5-sekka/src/sekka.h` の宣言は変わらない）。`sekka_context_get_preedit_cursor_pos` は、登録中は表示のカーソルのバイト位置を返し、登録外の値は今までどおり。
6. SC4: project Verify（PLAN.md の Project verify）が、この task の base と差分の上で exit 0 で通る。

## Verify

```bash
test -f e2e/test_registration_cursor.py && ! grep -nE 'pytest\.mark\.(skip|xfail)|pytest\.(skip|xfail)\(' e2e/test_registration_cursor.py && export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-T001-cursor test_registration_cursor.py test_word_registration.py) && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-T001-full)
```

Heavy: yes

## Log

- 2026-11-28 — created by orchestrator (quick lane)
- 2026-11-28 — coder (build_T001): 実装
  - 設計: `RegistrationSession` に `cursor`（`char` 単位、0〜`draft.chars().count()`、開始時0、段ごと）を足した。挿入（`absorb_registration_output`・`finish_registration`・`push_registration_draft`）はすべて `insert_at_cursor` でカーソルの位置に入れ、カーソルを後ろへ移す。`pop_registration_draft` はカーソルの前の1文字を消す（先頭では何もしない）。新しい公開 API: `RegistrationCursorMove`（Left/Right/Home/End）、`move_registration_cursor`、`delete_registration_draft_forward`、`registration_cursor_byte_pos`。移動と Delete は、いちばん内側の段の inner が空（Input 状態・ローマ字バッファ/preedit 空・確定表示の候補なし・候補なし）のときだけ効き、それ以外は何も変えず何も確定しない（SC2/N2）。`registration_word()` は「カーソルの前 + inner の preedit + カーソルの後ろ」。
  - capi: `handle_registration_key` に手順4（カーソルキー）を BackSpace の後・`would_forward_outside_registration` の前に足した（以降を5・6に繰り下げ）。修飾（Ctrl/Alt/Super）なしの Left 0xFF51・Right 0xFF53・Home 0xFF50・End 0xFF57・Delete 0xFFFF と、Enter/KP_Enter にそろえてテンキーの KP_Left 0xFF96・KP_Right 0xFF98・KP_Home 0xFF95・KP_End 0xFF9C・KP_Delete 0xFF9F を扱う。修飾付きは今までどおり手順5で何もしない。`sekka_context_get_preedit_cursor_pos` は型を変えず、登録中は表示のカーソルのバイト位置を返す（doc を直した）。新しい C ABI 関数は無し（sekka.h 不変）。
  - fcitx5-sekka: `updateRegistrationPanel` の2経路で `setCursor` に `sekka_context_get_preedit_cursor_pos` の値（範囲外は末尾に丸める）を渡す。client preedit 側には `setCursor` を呼ばない（D-170 のまま）。
  - テスト: context.rs `registration_cursor_moves_by_code_point_over_multibyte_text`・`registration_cursor_boundaries_change_nothing`・`registration_cursor_does_nothing_while_the_inner_step_is_busy`・`nested_registration_inserts_the_inner_word_at_the_outer_cursor`。capi.rs `registration_cursor_keys_move_insert_and_report_byte_positions`・`modified_cursor_keys_during_registration_change_nothing`。GoogleTest `SekkaRegistrationTest.LeftMovesTheCursorIntoTheMiddleOfTheWord`。E2E `e2e/test_registration_cursor.py`: SC1・E1/E2/E6・SC2・SC3/E5・取り消し（Esc/Ctrl-G）・E4（入れ子）・E3 held-out `test_E3_多バイト文字を混ぜた単語でカーソルのバイト位置と文字列が崩れない`・N1（5キーの ForwardKey）の計13件。既存テストの期待値は変えていない。
  - 注: E2E で `-` はローマ字の文字（ー）として打ちかけになるため、記号は `+`・`#` を使った。
  - Verify: タスクの Verify をワークツリーでそのまま実行し EXIT=0（tools/tests 60 passed、cargo test 466 passed 1 ignored ほか全 ok、clippy・fmt ok、ctest 86/86、E2E 対象 37 passed、E2E 全体 257 passed 1 xfailed）。
- 2026-11-28 — orchestrator Verify (isolate gsd-path-task/T001): pass, exit 0; output tail:
  ```
  note: link against the following native artifacts when linking against this static library. The order and any duplication can be significant on some platforms
  
      Finished `release` profile [optimized] target(s) in 4.29s
      Building pkg-config files
      Building header file using cbindgen
    Populating uninstalled header directory
    Installing pkg-config file
    Installing header file
    Installing static library
    Installing shared library
     Compiling sekka v0.7.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/task/T001/libsekka)
      Finished `test` profile [unoptimized + debuginfo] target(s) in 0.40s
       Running unittests src/lib.rs (target/debug/deps/sekka-1112094a495a42bc)
       Running unittests bin/sekka-dict-tool.rs (target/debug/deps/sekka_dict_tool-a7973b175abf984f)
       Running tests/realtime_guide.rs (target/debug/deps/realtime_guide-8cbf450b577c2e16)
       Running tests/romaji_debt.rs (target/debug/deps/romaji_debt-27e1fb5f69bcceec)
       Running tests/slash_separator.rs (target/debug/deps/slash_separator-83c9e07b4e7cda86)
       Running tests/uppercase_rescue.rs (target/debug/deps/uppercase_rescue-1cbff91fc3c7d9c0)
     Doc-tests sekka
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.05s
  ```
