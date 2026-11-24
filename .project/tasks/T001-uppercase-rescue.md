---
id: T001
title: 先頭2文字が大文字の入力（KAnji）を SKK と同じ規則で救い、単体テストと隔離 E2E で固定する
wave: 1
deps: []
status: done
agent: build_T001
base: c6f0b1f1c8872219c05e6ca0ae5291c2ba13dcdf
worktree: null
task_branch: null
files:
  - libsekka/src/conversion.rs
  - libsekka/tests/uppercase_rescue.rs
  - e2e/conftest.py
  - e2e/fixtures/uppercase-rescue-dict.skk
  - e2e/test_uppercase_rescue.py
---

# T001 — 先頭2文字が大文字の入力（KAnji）を SKK と同じ規則で救い、単体テストと隔離 E2E で固定する

## Context

`Kanji` のつもりで `KAnji` と打つと、今の `analyze_input`（`libsekka/src/conversion.rs:60-96`）は `find_second_uppercase`（:178）が返す位置1を `okuri_position` にして `OkuriMarker` とし、語幹 `k`・送り `anji` で辞書を引くので漢字が出ない。SYNTHESIS の決定「SC1 の判定方式」: 先頭が大文字の入力について、2文字目以降の大文字を左から順に見る。それより前の部分（小文字にしたもの）を `crate::romaji::RomajiConverter::new()` に1文字ずつ `feed` し、`flush` は呼ばずに、それまでに出力が1つも出ていなければ、その大文字は小文字として扱って次へ進む。出力が1つ以上出たあとに現れた最初の大文字を `okuri_position` にする。最後まで無ければ `okuri_position = None`・`mode = KanjiConvert`。結果は `KAnji`→None、`SHIneru`→None、`KYOu`→None、`NAka`→None（単独 `n` は `feed` では `[]`）、`KAnJi`→位置3、`KANJI`→位置2、`AU`→位置1、`OkonaU`→位置5、`KKa`→None。User ruling D1「D1: (a)」: `feed` が返した出力は、かなでも素通しの文字でも1つと数えるので、`XnAka`・`K1Anji`・`KSHIneru` は救わず現行どおり送りありになる。本番で `analyze_input` を呼ぶのは `context.rs:1413` の `build_candidate_list_for` だけで、Ctrl-J・リアルタイムガイド（`guide_text_at`、:1065）・`/` 区切り（`/` は :1302-1305 と :1060-1061 で落とされる）がすべてここを通るので、この一箇所の変更で SC1・SC3 が同時に満たされる。`raw_input` は書き換えず `okuri_position` と `mode` だけを選び直すので、半角英字・全角英字の候補（`context.rs:1433-1434`、原文 `romaji` から作る）は `KAnji` のまま（SC4・N1）、辞書と学習の鍵は小文字の語幹 `kanji` になり `Kanji` と同じ（E6、`context.rs:1414-1430,1643-1658`）。E2E は SYNTHESIS の決定「SC1〜SC4 の E2E の置き場所と辞書」に従い、新しいファイル `e2e/test_uppercase_rescue.py`（日本語）と専用ミニ辞書で行う。あわせて、以後の Verify が使う `SEKKA_E2E_REQUIRE_FULLDICT` を conftest に入れる（SYNTHESIS「フル辞書が見つからないときの skip を、検証では不合格にする」）。

## Approach

- 変更してよい製品コードは `libsekka/src/conversion.rs` の `analyze_input`／`find_second_uppercase` の周辺だけ。`romaji.rs`・`context.rs`・`capi.rs`・`fcitx5-sekka/src` は変えない（SYNTHESIS Settled「救済を入れる場所」）。
- 判定には `RomajiConverter::new()` と `feed`（`romaji.rs:61-69`、`pub`）を `flush` せずに使う。`romaji_to_kana`（`flush` で単独 `n` を「ん」にする、`romaji.rs:74-87,254-266`）と `is_strictly_convertible`（`romaji.rs:179-247`）は使わない（INTENT Risks「単独 `n`・促音・`n'`」、evidence-domain.md）。1回の走査で済む形にする（各文字を feed する前に「出力済みか」を見る）。
- 先頭が小文字の `(false, Some(pos))`（`KanjiWithOkuri`）の分岐は変えない（E4・Scope: out）。全部小文字・先頭だけ大文字の分岐も変えない。
- 新しい enum の値・状態・設定項目は足さない。救済後の `mode` は既存の `KanjiConvert` か `OkuriMarker` のどちらか。
- N2（judgment）— Must not: 設定のオン／オフやモードを増やすこと（モードレス優先）。Detail: 救済に設定項目・トグル・新しい状態が足されていないか。`sekka.conf` の設定定義と `SekkaConfig` に差分が無いか。→ `fcitx5-sekka/src/sekkaconfig.h`・`sekka.conf` は files に無く、触らない。
- N3（judgment）— Must not: 期待値を緩めたり xfail・skip を足したりしてテストを通すこと。Detail: 既存テストの期待値・マーカーの差分を見て、弱める変更が無いか。→ 既存の `conversion.rs` のテスト（`test_okuri_marker` など）、`e2e/test_uppercase_patterns.py`、`libsekka/tests/fixtures/mini-dict.skk` の期待値・マーカーを変えない。既存のテストで期待値が変わるものは evidence-domain の grep では見つかっていない。もし赤になったら、期待値ではなく実装を疑い、それでも変える必要があるなら NEEDS-ORCHESTRATOR で止める。
- N11（judgment）— Must not: 検証で `dbus-run-session` を使う、または `~/.config/fcitx5` に書き込むこと。Detail: E2E が `e2e/conftest.py` の隔離（自前 dbus-daemon、専用 HOME/XDG）を通り、実デスクトップの fcitx5 設定に触れていないか。→ E2E は `sekka_session_factory`／`fcitx5_launcher` 経由でだけ起動する。conftest の隔離部分（`_DBUS_CONF_TEMPLATE`・`isolated_env`・`assert_isolation_invariants`）は変えない。
- 単体テスト（E2〜E5 と SC1 の4例、D1 の例）は `conversion.rs` の `#[cfg(test)] mod tests` に、Held-out checks の名前で足す。E6 は crate の外から学習を通して見る統合テスト `libsekka/tests/uppercase_rescue.rs` に置く（C ABI〈`sekka_user_dict_new`・選び直し・確定〉か crate の公開 API のどちらで書いてもよい。辞書は `dict_format::write_dict` で一時ディレクトリに書く。`libsekka/tests/realtime_guide.rs` の `Session` が参考になる）。`libsekka/` の中のコメントとテスト名は英語（SYNTHESIS Settled「コメント言語」）。
- E2E の辞書は `e2e/fixtures/uppercase-rescue-dict.skk`（SKK 形式、UTF-8、先頭に日本語のコメント）。収める見出しは少なくとも `かんじ /漢字/`、`かんj /感/`、`しねる /…/`、`きょう /今日/`、`なか /中/`、`あu /合/`、`おこなu /行/`。fixture は `e2e/conftest.py` に、既存の `learning_dict_db`（:383-410）と同じ形（`sekka-dict-tool convert`、session scope）で足す。既存の `mini-dict.skk`・`learning-dict.skk`・`ranking-dict.skk` は変えない（D-149 と同じ理由）。
- `e2e/test_uppercase_rescue.py` は日本語（テスト名・コメント・docstring）。既存の `e2e/test_uppercase_patterns.py`（遅延コミット、続く1キーで CommitString を見る）、`e2e/test_realtime_guide.py`（`_aux`、素通しの Ctrl-J で窓を開ける）、`e2e/test_slash_separator.py` の書き方に合わせる。SC1 と SC3 は「`KAnji` の結果が `Kanji` の結果と同じ」と「期待の語（漢字など）である」の両方を assert し、変更前のコードで赤になるようにする（救済前の `KAnji` があいまい検索で偶然同じ語を出すと、変更前でも緑になりうる。計画の段階では実行して確かめていない）。
- `SEKKA_E2E_REQUIRE_FULLDICT`: `fulldict_db`（:481-524）の `pytest.skip` を、この変数が `1` のときは `pytest.fail` にする。同じ理由で SKK-JISYO.L が無いと skip する `cmake_master_dict`（:527-）にも同じ分岐を入れる。変数が無いときの挙動は変えない（D-81）。判定を強める変更なので N3 には当たらない。
- Verify の前置きは SYNTHESIS「task の Verify の範囲」どおり。cinstall を抜かさない（鮮度チェック `sekka_addon_fresh` は libsekka.so を見ない、evidence-pitfalls.md）。`--basetemp=/tmp/sekka-e2e-T001` は worktree の下にしない。guard が `$(...)`・`bash <file>`・`find -exec`・`xargs` を拒むので使わない。前置きが guard か sidecar に拒まれたら、自分で形を変えずに NEEDS-ORCHESTRATOR で止める（wave 1 の検証対象そのもの）。
- 手元で E2E を走らせるときも、受け継いだ `SEKKA_PREFIX` が主作業ツリーの `.sekka-prefix` を指していることに注意し、自分の worktree の `$PWD/.sekka-prefix` に決め直してから cinstall する。

## Interface contract

- `e2e/conftest.py` の `fulldict_db` fixture（と `cmake_master_dict` fixture）: 環境変数 `SEKKA_E2E_REQUIRE_FULLDICT` が `1` のとき、SHA256 の一致する SKK-JISYO.L が見つからなければ `pytest.skip` ではなく `pytest.fail` する。未設定（または `1` 以外）のときは現行どおり `pytest.skip`（D-81）。fixture の名前・scope・戻り値（生成した辞書の `Path`）は変えない。

## Intent coverage

- SC1
- SC2
- SC3
- SC4

## Acceptance criteria

1. `analyze_input` が SYNTHESIS の判定方式を実装している。単体テストで、`KAnji`・`SHIneru`・`KYOu`・`NAka` の `mode`・`okuri_position` が、それぞれ `Kanji`・`Shineru`・`Kyou`・`Naka` を `analyze_input` に通したものと等しい（`KanjiConvert`・`None`）。`raw_input` は入力のまま（`KAnji` は `"KAnji"`）。
2. E2（held-out）: 単独の `n` の語幹（`NAka`）は、今のローマ字変換では「ん」になるが、SKK と同じく未確定の子音として扱い `Naka`（中）と同じ結果にする。`uppercase_rescue_treats_a_lone_n_stem_as_a_pending_consonant` が `analyze_input("NAka")` と `analyze_input("Naka")` の `mode`・`okuri_position` が等しいことを固定する。
3. E3（held-out）: 大文字が続く `KAnJi` は、条件に当たった最初の1文字だけを小文字にしてから判定し直し、`KanJi`（感じ）と同じ結果にする。`uppercase_rescue_rechecks_after_lowering_the_first_hit` が `KAnJi` → `OkuriMarker`・位置3（`KanJi` と同じ）を固定する。「判定し直す」にはこの規則自体が含まれる（`SHIneru`・`KYOu` が救われる理由、SYNTHESIS）。
4. E4（held-out）: 先頭が小文字の `kAnji` は規則の対象外で、現行の結果のまま（SKK の ▽ に当たる始まり方ではない）。`uppercase_rescue_leaves_a_lowercase_head_unchanged` が `kAnji` → `KanjiWithOkuri`・位置1 を固定する。
5. E5（held-out）: 全部大文字の `KANJI` は特別扱いせず、規則どおり `KaNJI` として判定する（SKK と同じ）。`uppercase_rescue_reads_all_caps_as_second_letter_lowered` が `KANJI` と `KaNJI` の `mode`・`okuri_position`（`OkuriMarker`・位置2）が等しいことを固定する。
6. E6（held-out）: `KAnji` で選んだ語は、読みが同じなので `Kanji` で変換したときにも学習どおり先頭に出る。`libsekka/tests/uppercase_rescue.rs` の `rescued_input_shares_learning_with_the_lowered_input` が、同じ読みに候補が2つ以上ある辞書とユーザー辞書で、`KAnji` の変換で第1候補でない語を選んで確定したあと、`Kanji` の変換の第1候補がその語になることを固定する。
7. D1（User ruling「D1: (a)」）と境界 E1 の単体テスト: `XnAka`・`K1Anji`・`KSHIneru` は救わず、現行どおり位置1の `OkuriMarker`。`KKa` は救って `None`。`AU`→位置1、`OkonaU`→位置5、`KaNji`→位置2 は変わらない。既存の `conversion.rs` の単体テストは期待値を変えずに通る。
8. SC1: `e2e/test_uppercase_rescue.py` の隔離 fcitx5 の E2E で、`KAnji`・`SHIneru`・`KYOu`・`NAka` を Ctrl-J で変換したときの第1候補（プリエディットと、続く1キーの CommitString）が、それぞれ `Kanji`・`Shineru`・`Kyou`・`Naka` を Ctrl-J で変換したときの第1候補と一致し、かつ期待の語（`KAnji` は 漢字、`KYOu` は 今日、`NAka` は 中、`SHIneru` は辞書に入れた語）である。`KAnJi` の第1候補が `KanJi` の第1候補（感じ）と一致する。
9. SC2: 同じ E2E で `AU`→合う、`OkonaU`→行う、`KanJi`→感じ が第1候補として保たれる。`cargo test --offline`（既存 508 本＋新しいテスト、1 ignored）、ctest（85/85）、`e2e/test_uppercase_patterns.py` が期待値を変えずに通る。
10. SC3: 同じ E2E で、素通しの Ctrl-J（バッファが空）から30秒以内に `KAnji` を打つと auxUp に `Kanji` を打ったときと同じ `[…]`（`[漢字]`）が出る。`Linux/KAnji` を Ctrl-J で変換したときの確定結果が、`Linux/Kanji` のときと同じ（`Linux漢字`）である。
11. SC4: 同じ E2E で、`KAnji` を Ctrl-J のあと Ctrl-J で選び直しに入り Ctrl-L（半角英字）で確定すると CommitString が `KAnji`、`KAnji` を Ctrl-G でローマ字のまま確定すると CommitString が `KAnji` である。
12. `e2e/conftest.py` が Interface contract の `SEKKA_E2E_REQUIRE_FULLDICT` を実装し、変数が無いときの挙動は変わらない。conftest の隔離の部分（dbus-daemon の設定、`isolated_env`、`assert_isolation_invariants`）に差分が無い。
13. 変更前のコード（`conversion.rs` を変える前）で、E2〜E5 の単体テストと SC1 の E2E が赤になったことを、実行したコマンドと失敗の要旨とともに Log に記録している。
14. `romaji.rs`・`context.rs`・`capi.rs`・`fcitx5-sekka/`・`sekka.conf` に差分が無い。`libsekka/` の追加コメント・テスト名は英語、`e2e/` の追加は日本語。

## Verify

```bash
export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" && grep -qF 'SEKKA_E2E_REQUIRE_FULLDICT' e2e/conftest.py && grep -qF 'uppercase-rescue-dict.skk' e2e/conftest.py && grep -qF 'fn uppercase_rescue_treats_a_lone_n_stem_as_a_pending_consonant' libsekka/src/conversion.rs && grep -qF 'fn uppercase_rescue_rechecks_after_lowering_the_first_hit' libsekka/src/conversion.rs && grep -qF 'fn uppercase_rescue_leaves_a_lowercase_head_unchanged' libsekka/src/conversion.rs && grep -qF 'fn uppercase_rescue_reads_all_caps_as_second_letter_lowered' libsekka/src/conversion.rs && grep -qF 'fn rescued_input_shares_learning_with_the_lowered_input' libsekka/tests/uppercase_rescue.rs && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-T001 test_uppercase_rescue.py test_uppercase_patterns.py)
```

Heavy: yes

## Log

- 2026-11-25 — created by planner
- 2026-11-25 — build_T001（coder）実装:
  - `libsekka/src/conversion.rs`: `find_okuri_start_after_uppercase_head` を追加し、`analyze_input` は先頭が大文字のときだけこれを使う（先頭が小文字のときは従来の `find_second_uppercase` のまま）。`RomajiConverter::new()` に1文字ずつ `feed`（`flush` なし）し、2文字目以降の大文字は「それまでに `feed` の出力が1つでもあるか」を見てから判定する1回の走査。`raw_input` は書き換えない。新しい enum 値・設定は無し。単体テスト7本を追加（Held-out 名の4本＋SC1の4例／D1／E1・SC2 の境界）。既存テストの期待値は変更なし。
  - `libsekka/tests/uppercase_rescue.rs`: C ABI で E6（`rescued_input_shares_learning_with_the_lowered_input`）。辞書 `かんじ /漢字/幹事/` とユーザー辞書、`KAnji` で 幹事 を選んで確定 → `Kanji` の第1候補が 幹事。
  - `e2e/fixtures/uppercase-rescue-dict.skk`（候補はすべて1つ）、`e2e/conftest.py` に `uppercase_rescue_dict_db`（session scope、`learning_dict_db` と同じ形）と `_skip_or_fail_without_fulldict`（`SEKKA_E2E_REQUIRE_FULLDICT=1` で `pytest.fail`、それ以外は従来どおり `pytest.skip`）。`fulldict_db`・`cmake_master_dict` の2か所の `pytest.skip` だけを置き換えた。隔離部分（dbus 設定・`isolated_env`・`assert_isolation_invariants`）は無変更。
  - `e2e/test_uppercase_rescue.py`: SC1（5例、パラメータ化）・SC2・SC3（ガイド、`/` 区切り）・SC4 の E2E 9本。
  - 注記（AC7 の文言）: AC7 は `XnAka`・`K1Anji`・`KSHIneru` を「現行どおり位置1」と書くが、変更前でも `XnAka`・`K1Anji` は位置2。SYNTHESIS の判定方式どおりに実装した結果は3つとも `OkuriMarker`・位置2（`KSHIneru` は `S` を救ったあと `ks` の `feed` が `k` を素通しで出すので `H` が送りの開始。変更前は位置1）。いずれも送りありのままで救済（KanjiConvert 化）はしていない（D1: (a)）。テストは位置2を固定した。
- 2026-11-25 — 変更前のコードで赤（AC13）:
  - `cd libsekka && cargo test --offline --lib uppercase_rescue` → 7本中6本失敗。E2 `NAka`: mode OkuriMarker != KanjiConvert、E3 `KAnJi`: Some(1) != Some(3)、E5 `KANJI`: Some(1) != Some(2)、SC1 `KAnji`: OkuriMarker != KanjiConvert（E4 は現行挙動の固定なので緑）。
  - `cargo test --offline --test uppercase_rescue` → 失敗: `KAnji` の候補に 幹事 が無い（["kあんじ","kアンジ","ＫＡｎｊｉ","KAnji"]）。
  - E2E（変更前の libsekka を worktree の `.sekka-prefix` に cinstall、fcitx5-sekka をビルド・install してから `cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-T001 test_uppercase_rescue.py`）→ 8 failed, 1 passed（SC2 だけ緑）。SC1 の失敗: `KAnji`→'kあんじ' != '漢字'、`SHIneru`→'sひねる' != '死ねる'、`KYOu`→'kよう' != '今日'、`NAka`→'んあか' != '中'、`KAnJi`→'kあんじ' != '感じ'。SC3: ガイド '[kあんじ]' != '[漢字]'、'Linuxkあんじ' != 'Linux漢字'。
- 2026-11-25 — Verify（worktree のルートで、task の Verify をそのまま実行）: EXIT=0。cargo test 516 passed・1 ignored（459+21+14+3+18+1。既存 508＋新規 8）、clippy `-D warnings` 緑、`cargo fmt --check` 緑、ctest 85/85、pytest `test_uppercase_rescue.py test_uppercase_patterns.py` 15 passed。guard は Verify の形を拒まなかった（wave-1 spike: 前置き・`$PWD`・`&&` 連結・サブシェルは受け付けられた）。`SEKKA_PREFIX`・`PKG_CONFIG_PATH` は worktree から決め直し、E2E は conftest の隔離（`sekka_session_factory`）経由だけで実行。`dbus-run-session`・`~/.config/fcitx5`・実 fcitx5 には触れていない。
- 2026-11-24 — orchestrator Verify (isolate gsd-path-task/T001): pass, exit 0; output tail:
  ```
  note: link against the following native artifacts when linking against this static library. The order and any duplication can be significant on some platforms
  
      Finished `release` profile [optimized] target(s) in 3.55s
      Building pkg-config files
      Building header file using cbindgen
    Populating uninstalled header directory
    Installing pkg-config file
    Installing header file
    Installing static library
    Installing shared library
     Compiling sekka v0.6.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/task/T001/libsekka)
      Finished `test` profile [unoptimized + debuginfo] target(s) in 0.33s
       Running unittests src/lib.rs (target/debug/deps/sekka-14763b275cfe69d2)
       Running unittests bin/sekka-dict-tool.rs (target/debug/deps/sekka_dict_tool-2aced26341ca3b29)
       Running tests/realtime_guide.rs (target/debug/deps/realtime_guide-a66110710f0efaf3)
       Running tests/romaji_debt.rs (target/debug/deps/romaji_debt-030ab5cb9f6df821)
       Running tests/slash_separator.rs (target/debug/deps/slash_separator-0ae1364b0eb6b4ba)
       Running tests/uppercase_rescue.rs (target/debug/deps/uppercase_rescue-6e1652736a612650)
     Doc-tests sekka
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.04s
  ```
