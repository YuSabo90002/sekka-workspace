# Evidence — codebase

<!-- Written by the codebase mapper during /gsd-path-inspect. Read by define
     (brownfield mode), researchers (fifth standard dimension), the planner
     (conventions are binding), and reviewers. -->

Repo root: /home/yuta/Documents/sekka-fcitx5
Scanned: 2026-11-28（Audited HEAD `75a8edcdaae1a0c7db65744a75938d6c3b6cea92`、M007 の取り込み merge）
Checks run: sidecar（`verify/inspect-codebase`、同 HEAD・clean）で `nix develop .. --command cargo test --lib`（`libsekka/` で実行）→ 487 passed / 0 failed / 1 ignored。cmake・ctest・`e2e/` の pytest は走らせていない（静的に読んだだけ）。本家の挙動は、このセッションの scratchpad にある `sekka.el`（`Copyright (C) 2010-2024 Kiyoka Nishiyama`、43962 バイト。リポジトリには取り込まれていない）を読んだだけで、出どころの版は確かめていない。

## Map

- **Stack**: libsekka は Rust（`libsekka/Cargo.toml:3` `version = "0.7.1"`、`edition = "2021"`）。C ABI は cbindgen と cargo-c で出す。fcitx5-sekka は C++20（`fcitx5-sekka/CMakeLists.txt:1-5`、`cmake_minimum_required(VERSION 3.13)`、`project(fcitx5-sekka VERSION 0.7.1 ...)`）で、`pkg_check_modules(SEKKA ... sekka>=0.7.1)`（`:29`）。E2E は pytest（`e2e/`）。開発環境は Nix flake（`flake.nix`）。CI は `.github/workflows/ci.yml` の1本。
- **Entry points**: fcitx5 のキーは `SekkaState::keyEvent`（`fcitx5-sekka/src/sekka.cpp:77`）に入る。TriggerKey（既定 `Control+j`、`sekkaconfig.h:50-52`）に合うと `sekka_context_trigger`（`capi.rs:1670`）、それ以外は `sekka_context_process_key_event`（`capi.rs:810`）を呼ぶ（`sekka.cpp:145-156`）。consumed のときだけ `filterAndAccept`→確定文字列とプリエディットを出し、`sekka_context_take_forward_key` が 1 なら `forwardKey(event.rawKey())` する（`sekka.cpp:158-185`）。C++ 側に候補選択のキー処理は無く、キーの意味はすべて libsekka が決める。
- **Architecture**: 状態は `SekkaContext`（`context.rs:310`）が持つ。`ConversionState` は Input / Converting（外から見えない）/ Selecting（`context.rs:61-70`）。「確定表示」（第1候補をプリエディットに置いて未送信のもの）は独立した状態ではなく、`state == Input` かつ `last_commit.is_some()` で表す（`context.rs:276-300`、`has_staged_candidate` `:762`）。キーの振り分けは `process_key_event` → 登録中なら `handle_registration_key`（`capi.rs:573`）、そうでなければ `route_key`（`capi.rs:427`）。`route_key` は Selecting なら `handle_selecting_key`（`capi.rs:128-210`）、外れたら `confirm()` してから `dispatch_input`（`capi.rs:313`）にもう一度通す。
- **Conventions**: 公開サブツリー内のコメントは英語、決定 ID（D-NN、M00N）をコメントと docstring に書く。Ctrl＋英字は `ctrl_letter` で大小両方の keysym を受ける（`capi.rs:31`）。FFI は `catch_unwind`。Rust のテスト名は英語の snake_case の文、E2E のテスト名は日本語（`test_選び直しモードで…`）で、docstring に「打鍵列」を書く。コミットは `T###:`／`build:`／`plan:`／`ship:`／`integrate:` と Conventional Commits（git log）。表とその鏡は、総当たりの一致テストで同じ内容に保つ（`selecting_table_predicate_agrees_with_handle_selecting_key`、`capi.rs:5802`）。
- **Maturity**: 本番の品質で動いている。lib のユニットテスト 487（今回の実行）。E2E は 40 ファイル（`e2e/test_*.py`）。GoogleTest は 10 ファイル（`fcitx5-sekka/test/`）。大きいのは `context.rs` 7133 行と `capi.rs` 6261 行で、大半がテスト。
- **Recent activity**: GSD Path の milestone が1日に何本も出荷されている（M004〜M007、どれも 2026-11-28）。M007（`0c05aea`）は登録ポップアップのカーソルキーを先に確定させるもので、`capi.rs` に +309 行。公開ミラーの tag `mirror/libsekka`・`mirror/fcitx5-sekka` は `f1a7854`（M006 の merge、0.7.1）にあり、`pub/libsekka` の最新は `chore(libsekka): release 0.7.1`。`f1a7854..HEAD` で公開サブツリーに触れるのは `0c05aea`（M007）だけ。

## Finding: Ctrl-U・Ctrl-I・Ctrl-K・Ctrl-A・Ctrl-L・Ctrl-E が直接切替になるのは候補ウインドウの中（Selecting）だけ

- **Claim**: 直接切替は `handle_selecting_key` の中だけにある（`capi.rs:166-185`）。この関数は `route_key` が `state == Selecting` のときにしか呼ばない（`capi.rs:434`）。各関数は `select_first_of` で、`state != Selecting` なら何もせず false を返す（`context.rs:1415-1450`）。成功しても state は Selecting のまま。`candidate_index` を、その種別の最初の候補に移し、プリエディットを書き換えるだけ（`update_preedit_from_candidate`、`context.rs:2037`）。その種別の候補が無ければ選択は変えないが、キーは consumed=1 になる（`capi.rs:3041` のテスト）。学習はこの時点では起きない。学習は `confirm` で `last_commit` に入れた後、次のキーの `flush_last_commit` で記録する（`context.rs:703-726`）。ひらがな・カタカナ・全角英字・半角英字のフォールバック候補は `learn_pair: None`（`candidate.rs:214-263`）なので、学習されない。辞書由来の候補はカタカナ語でも種別が `Kanji` になる（`context.rs:4133` のテスト）ので、Ctrl-I・Ctrl-K が移る先はフォールバックのカタカナ。
- **Source**: `libsekka/src/capi.rs:128-210`、`libsekka/src/context.rs:1415-1450`・`703-726`・`4133-4146`・`4211-4220`、`libsekka/src/candidate.rs:195・214-263`
- **Confidence**: high
- **Why it matters here**: 「Ctrl-J 直後に直接切替」を足すと、確定表示（Input＋last_commit）の新しい遷移になる。今の `select_*` は Selecting でしか動かないので、`LastCommit.index` と `text` を書き換えて確定表示に留まる案と、Selecting に入って移す（ウインドウが開く）案のどちらでも、新しいコードが要る。

## Finding: 今日の各状態でのキーの扱い（観察した事実）

- **Claim**: 次の表のとおり。根拠はコードと、それを固定しているテスト。

| キー | 空（何も無い） | ローマ字の打ちかけ | 確定表示（Ctrl-J 直後） | 選び直し（Selecting） |
|---|---|---|---|---|
| Ctrl-U/I/K/A/L/E | 未消費でアプリへ（`dispatch_input` の末尾 `return 0`） | ローマ字をそのまま確定し、キーも転送（`commit_raw_romaji`、D-03） | D-12 の flush で語を確定（学習あり）し、キーも転送 | 直接切替。Selecting のまま、転送しない |
| Space（修飾なし） | 未消費 | ローマ字＋" " を1回で確定し、転送しない（D-158） | 語＋" " を1回で確定し、転送しない（D-158） | 次候補へ（`capi.rs:195-198`） |
| `q` | ローマ字の1文字目になる | ローマ字に足す | flush してから新しいローマ字の1文字目になる | 取消（`capi.rs:203`）。大文字 `Q` は「その他のキー」 |

  確定表示の Ctrl-R だけは flush より前に判定して登録に入る（`capi.rs:323-326`）。BackSpace も flush より前で、元のローマ字に戻る（D-160）。
- **Source**: `capi.rs:313-410`（`dispatch_input`）、`capi.rs:427-447`（`route_key`）、`capi.rs:128-210`。テスト: `a_non_character_key_in_the_commit_display_state_commits_and_forwards`（`capi.rs:3435`、Ctrl-A を確定表示で押すと「か」を確定し forward=1、を固定している）、`other_ctrl_keys_are_non_character_keys`（`:2657`、打ちかけ＋Ctrl-S）、`the_next_candidate_key_in_selection_mode`（`:3066`、Space を含む）、`the_cancel_key_in_selection_mode`（`:3139`、`q` を含む）、`an_uppercase_q_in_selection_mode_is_an_other_key`（`:3171`）、`a_space_in_the_commit_display_state_is_appended_to_the_word_and_not_forwarded`（`:3479`）
- **Confidence**: high
- **Why it matters here**: 目標1を入れると `a_non_character_key_in_the_commit_display_state_commits_and_forwards` の Ctrl-A の行が反対の期待になる（Ctrl-A を切替の対象にする場合）。Ctrl-K・Ctrl-A・Ctrl-E は、今は「語を確定し、続けてアプリの行末削除・行頭・行末へ」という1打鍵の操作になっている（Emacs・readline の割り当て）。それをやめることになる。

## Finding: 単語登録中は、確定表示の Ctrl-U などを「何もしない」が鏡の述語で決まっている

- **Claim**: 登録中は `handle_registration_key` の5番目の分岐で `would_forward_outside_registration` が true のキーを消費し、内側の状態を何も変えない（D-177、`capi.rs:651`）。この述語は、修飾キーが Ctrl なら `!(Ctrl-R && has_staged_candidate)` を返す（`capi.rs:481-500`）。そのため、内側が確定表示のときの Ctrl-U/I/K/A/L/E は今「何もしない」になる。内側が Selecting なら `is_selecting_table_key`（`capi.rs:219-241`、`handle_selecting_key` の表の写し）が true なので false を返し、`route_key` に通って直接切替が効く。Space も表に入っているので、内側の候補ウインドウの Space は次候補になる。
- **Source**: `libsekka/src/capi.rs:219-241`・`481-500`・`573-773`。固定するテスト: `selecting_table_predicate_agrees_with_handle_selecting_key`（`capi.rs:5802`。0x20..=0x7E と Ctrl/Alt/Super の組み合わせを総当たりする）、`keys_forwarded_outside_registration_do_nothing_during_registration`（`capi.rs:5642`、Ctrl-B・Ctrl-M など）、E2E `test_登録中にアプリへ送られるはずのキーは何もしない`（`e2e/test_word_registration.py:930`、Ctrl-B と Tab と Alt-a）
- **Confidence**: high
- **Why it matters here**: 目標1・2はどちらも、ここを3か所そろえて直す必要がある。Space を外すなら `handle_selecting_key` と `is_selecting_table_key` の両方から外す。外さないと一致テストが落ちる。確定表示の直接切替を足すなら、`would_forward_outside_registration` に Ctrl-R と同じ例外を足す。足さないと、登録中の確定表示では効かない。

## Finding: Space を外すと選び直し中の Space は「確定＋空白」になる。TriggerKey を Space にした人には影響しない

- **Claim**: `handle_selecting_key` が false を返すと、`route_key` は `confirm()`（選んでいる候補を確定表示に置く）→ `dispatch_input` の流れになる。そこで flush（確定と学習）→ `is_printable_ascii(0x20)` → `commit_with_trailing_char(' ')` と進み、「候補＋空白」を1回の CommitString で出し、転送しない（`capi.rs:434-446`、`context.rs:579-588`）。同じ経路を記号 `(` で固定しているのが E2E の `test_選び直し中の記号キーは選択中の候補を確定して連結し転送しない`（`e2e/test_printable_key_commit.py:106`）。一方 C++ 側は TriggerKey を先に判定する（`sekka.cpp:151`、D-111）。TriggerKey を `space` にした場合の Space は `sekka_context_trigger` に行き、Selecting では `process_key('\0', true)` → `next_candidate` になる（`context.rs:478-483`）。この経路は今回の変更と関係しない。
- **Source**: `libsekka/src/capi.rs:426-447`、`libsekka/src/context.rs:477-490・579-588`、`fcitx5-sekka/src/sekka.cpp:121-156`
- **Confidence**: high
- **Why it matters here**: 目標2の後の Space の挙動は既存の D-158 の経路で決まり、新しいコードは要らない見込み（表から外すだけ）。固定しているテストは書き換えが要る。Rust の `the_next_candidate_key_in_selection_mode`（`capi.rs:3066-3090`、`(0x20, 0)` の行）、E2E の `NEXT_CANDIDATE_KEYS` の `pytest.param("space", 0, id="Space")`（`e2e/test_key_operations.py:85-89`、`test_選び直しモードで次候補キーが選択位置を1つ進める` `:92`）。Alt-Space の挙動はもともと「確定＋空白」（`capi.rs:3324`）で、変わらない。

## Finding: 直接切替と Space・q を固定しているテストの一覧

- **Claim**:
  - Rust（`capi.rs`）: `ctrl_l_and_ctrl_e_switch_to_alphabet_candidates_during_reselection`（:2974）、`ctrl_i_ctrl_k_and_ctrl_u_switch_to_kana_candidates_during_reselection`（:3004）、`without_kanji_candidates_ctrl_a_is_consumed_and_changes_nothing`（:3041）、`the_next_candidate_key_in_selection_mode`（:3066、Space）、`the_cancel_key_in_selection_mode`（:3139、`q`）、`an_uppercase_q_in_selection_mode_is_an_other_key`（:3171）、`alt_printable_keys_in_selection_mode_confirm_the_selected_candidate_and_are_appended`（:3324、Alt-Space・Alt-q）、`a_non_character_key_in_the_commit_display_state_commits_and_forwards`（:3435、Ctrl-A を確定表示で押す）、`selecting_table_predicate_agrees_with_handle_selecting_key`（:5802）、`escape_q_and_ctrl_g_in_the_inner_window_only_close_the_window`（:5004）。
  - Rust（`context.rs`）: `a_direct_switch_moves_to_the_first_candidate_of_each_kind`（:4151）、`select_kanji_moves_to_the_trailing_kanji_candidate_in_all_lowercase`（:4184）、`direct_switch_changes_nothing_when_the_kind_is_absent`（:4199）、`direct_switch_does_nothing_in_the_input_state`（:4211。ただし空の Input だけで、確定表示は試していない）。
  - E2E: `e2e/test_key_operations.py`（`DIRECT_SWITCH_CASES` の6キー :221-252、`NEXT_CANDIDATE_KEYS` の Space :85-112、`CANCEL_KEYS` の `q` :180-218、`NON_CHAR_KEYS` は Enter・Esc・Tab・Right で Ctrl＋英字は含まない :309-345）。選び直しに入ってから Ctrl-K・Ctrl-L を押すもの: `e2e/test_romaji_rules.py:97・147`、`e2e/test_uppercase_rescue.py:245`。
  - GoogleTest（`fcitx5-sekka/test/`）には直接切替・Space・`q` のテストは見当たらない（grep で該当なし）。
- **Source**: 上の各行。`grep -rn "state=CONTROL" e2e/*.py` と `grep -n "b'[uikale]' as u32, 0x4" libsekka/src/capi.rs` の結果
- **Confidence**: high（一覧は grep によるもので、漏れが無いとまでは言えない）
- **Why it matters here**: 確定表示の Ctrl-U などについて、E2E で固定しているものは無い（「確定表示の Ctrl＋英字は確定して転送」の E2E は無く、Rust の Ctrl-A の1行だけ）。新しい挙動の E2E は新しく書くことになる。

## Finding: README は「選び直し中のキー割り当ては本家に準拠する」と書くが、Space・q・Ctrl-N/P は列挙していない

- **Claim**: `fcitx5-sekka/README.md:35-38` の列挙は「Ctrl-A 漢字 / Ctrl-U ひらがな / Ctrl-I・Ctrl-K カタカナ / Ctrl-L 半角英字 / Ctrl-E 全角英字、Enter 確定、Esc 取消」まで。Space・`q`・Ctrl-N・Ctrl-P・Ctrl-G・Ctrl-M は書いていない。Ctrl-J の3つの意味は `:28-33` に書いてある。`README.en.md:38-42` も同じ内容。`:40-41` には「確定はトリガー以外の次のキーまで遅延する」とある。libsekka の README（日英）には選び直しのキーの記述が無い（grep で該当なし）。D-09 の元の表（`.planning/milestones/v1.0-phases/01.1-original-sekka-operation-model/01.1-CONTEXT.md:44-56`、凍結した履歴）には「次の候補 | Ctrl-J / Ctrl-N / Space」と「取消 | Ctrl-G / q / Esc」が載っている。
- **Source**: `fcitx5-sekka/README.md:28-41`、`fcitx5-sekka/README.en.md:32-46`、`.planning/.../01.1-CONTEXT.md:44-56`
- **Confidence**: high
- **Why it matters here**: Space を外し、確定表示でも直接切替が効くようにすると、「本家に準拠する」という文と「確定はトリガー以外の次のキーまで」という文がどちらも正しくなくなる。README の日英を同じ内容で直す必要がある（憲章の MUST）。

## Finding: 本家 sekka.el では、Space は選択モードの次候補。最初の C-j の直後に直接切替は無い

- **Claim**: scratchpad の `sekka.el` では、`sekka-select-mode-map` が 0..127 の全文字を `sekka-kakutei-and-self-insert` にしてから、`C-m` 確定、`C-g`・`q` 取消、`C-a` 漢字、`C-p`・`C-n` 前・次、`sekka-rK-trans-key`（C-j）次、`SPC` 次（`:144`）、`C-u` ひらがな、`C-i`・`C-k` カタカナ、`C-l` 半角、`C-e` 全角、`C-r` 登録、を割り当てている（`:131-152`）。最初の C-j（`sekka-rK-trans`）は第1候補を挿入し、すぐ `sekka-select-kakutei` で確定する（`:888-904`）。選択モードに入るのは、確定済みの範囲の直後でもう一度 C-j を押したとき（`sekka-history-search`、`:906-920`）。そのため本家では、最初の C-j の直後の C-u・C-k などは Sekka のキーではなく Emacs の通常の割り当て（universal-argument・kill-line など）になる。選択モードの C-j・C-n・SPC は `sekka-select-operation-inc` を呼び、4回目でポップアップメニューを開く（`:478-500`）。別に `sekka-kakutei-with-spacekey`（既定 nil、`:96-99`）を有効にすると、リアルタイムガイドの表示中に限り global の SPC が変換キーになる（`:1051-1066`）。
- **Source**: `/tmp/claude-1000/-home-yuta-Documents-sekka-fcitx5/e0534791-dd14-4caa-b0eb-3a1aba6c0a53/scratchpad/sekka.el:96-99・131-152・478-500・522-552・567-578・840-920・1051-1066`
- **Confidence**: medium（ファイルの出どころ・版は確かめていない。リポジトリ外の scratchpad にある）
- **Why it matters here**: 目標1・2はどちらも本家から離れる。本家にも「確定表示＋直接切替」に当たるものは無い。メモリの方針（v1.2 以降は本家に準拠するのではなく、よりよい方法を選ぶ）とは合うが、README の「本家に準拠」という書き方を変える必要がある。

## Finding: 版上げの対象は5ファイル・6行で、M006 と同じ形

- **Claim**: M006 の T001（`f6e2201`）の差分は次の6行: `libsekka/Cargo.toml` の `version`、`libsekka/Cargo.lock` の sekka の `version`、`fcitx5-sekka/CMakeLists.txt` の `project(... VERSION ...)`（:2）、`# GITHUB_ACTION_BUILD_SEKKA_VERSION=`（:28）、`pkg_check_modules(... sekka>=...)`（:29）、`org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in` の `<releases>` の先頭に足す release 行（今の :17 が 0.7.1）。M006 の INTENT は「版の表記5か所」（Cargo.toml・Cargo.lock・project()・GITHUB_ACTION_BUILD_SEKKA_VERSION・metainfo）と、下限（`pkg_check_modules`）を別に数えている。今の値はすべて 0.7.1（grep）。モノレポで `0.7.x` を含むのは、ほかに `PUBLISHING.md` の例（`v0.7.0`）だけ。
- **Source**: `git diff fdf817f f6e2201 -- fcitx5-sekka libsekka`、`.project/archive/006-release-0-7-1/intent/INTENT.md:17・26-27`、`grep -rn "0\.7\.[0-9]"`
- **Confidence**: high
- **Why it matters here**: 0.7.2 にするときに `pkg_check_modules` の下限も 0.7.2 に上げるかどうかは、M006 では SC2 として別に決めた事項。今回も決める必要がある。C ABI の意味を変えずに、キーの挙動だけを変える場合でも上げるか。

## Finding: 公開待ちは M007 の1コミットだけで、0.7.1 は公開済み

- **Claim**: `refs/tags/mirror/libsekka` と `refs/tags/mirror/fcitx5-sekka` はどちらも `f1a7854`（M006 の merge）。`pub/libsekka` の最新の件名は `chore(libsekka): release 0.7.1`、`pub/fcitx5-sekka` は `chore(fcitx5-sekka): release 0.7.1 and require libsekka >= 0.7.1`。`git log f1a7854..HEAD -- libsekka fcitx5-sekka` は `0c05aea`（M007）の1本だけ。ローカルの `v*` タグは v0.6.0 まで（v0.7.x はローカルに無い。PUBLISHING.md の `--no-tags` の運用と合う）。
- **Source**: `git for-each-ref`、`git log --oneline f1a7854..HEAD -- libsekka fcitx5-sekka`、`git log -1 --format=%s pub/libsekka pub/fcitx5-sekka`
- **Confidence**: high（公開リモートそのものは fetch していないので、ローカルの ref から推した）
- **Why it matters here**: メモリ（MEMORY.md）には「公開 0.7.1 は未」とあるが、ローカルの ref は 0.7.1 の公開が済んでいることを示している。0.7.2 で出すのは M007 と M008 の分になる。

## Apparent intent

- キーの扱いを本家の Emacs 版の写しから、fcitx5 の「確定表示（遅延コミット）」に合わせた独自の操作モデルへ進めている（推測）。根拠は D-158（Space などを連結して確定）、D-160（BackSpace で元のローマ字に戻る）、D-167（確定表示で Ctrl-R）と、確定表示に固有の例外が少しずつ増えていること（`dispatch_input` の flush より前の分岐）。目標1はその延長で、Ctrl-R と同じく「flush より前に判定する例外」が増える形になる。
- M007・M008 を 0.7.2 として、すぐ公開する流れ（M006 と同じ型）（推測）。根拠は M006 の INTENT の Scope: out（公開は ship 後の手作業）と、ブリーフの目標3。

## Open questions for define

- 確定表示で Ctrl-U などを押した後の状態: (a) 確定表示に留まる（ウインドウは出さず、`last_commit` の index と text を書き換える。次のキーで確定・学習。BackSpace は元のローマ字へ戻る）か、(b) Selecting に入ってその候補を選んだ状態にする（ウインドウが開く。Enter・Esc が要る）か。(a) なら Esc の取消に当たるものが無い。取り消すには BackSpace でローマ字に戻すしかないが、それでよいか。
- 対象のキー: Ctrl-U・Ctrl-I・Ctrl-K だけか、Ctrl-A・Ctrl-L・Ctrl-E も含めるか。Ctrl-A・Ctrl-E・Ctrl-K は、今は「語を確定して、アプリの行頭・行末・行末まで削除へ」という1打鍵の操作（Emacs・readline）。含めると、その操作は2打鍵（例: Enter で確定してから Ctrl-E）になる。打鍵数の比較を示してから決めるのがよい（メモリ「打鍵列を並べて示す」）。
- ローマ字の打ちかけ中（Ctrl-J の前）の Ctrl-U・Ctrl-K などは、今の「ローマ字のまま確定して転送」のままでよいか（目標1は Ctrl-J の後だけと読める）。
- 単語登録中で、内側が確定表示のとき: 新しい直接切替を効かせるか（`would_forward_outside_registration` に例外を足す）、今の「何もしない」（D-177）のままにするか。
- 確定表示で直接切替を選んだ候補を確定したときの学習: 今の規則（フォールバックのかな・英字は `learn_pair: None` で学習しない）のままでよいか。
- Space を表から外した後の Space は「選んでいる候補＋空白を確定」（D-158 の既存の経路）で合っているか。`q`（取消）は残すか。登録の候補ウインドウの中の Space も同じ扱いでよいか（表が1つなので、同時に変わる）。
- README の「選び直し中のキー割り当ては本家に準拠する」は、どう書き換えるか。Space・`q`・Ctrl-N/P を列挙に足すか。「確定はトリガー以外の次のキーまで遅延する」に例外を書き足すか。
- 0.7.2 で `pkg_check_modules` の下限も `sekka>=0.7.2` に上げるか。C ABI の関数は変わらず、キーの意味だけが変わる。0.7.1 の libsekka と組み合わせると、README と違う挙動になる。

## Blocked areas

- cmake・ctest・`e2e/` の pytest は走らせていない（時間の都合で静的に読んだ）。E2E がこの HEAD で通るかは、ここでは確かめていない。
- 本家 sekka.el はリポジトリに無く、scratchpad の写しだけを読んだ。kiyoka/sekka の上流の版との一致は確かめていない（公開リモートの fetch とネットワーク取得は行っていない）。
- 行番号は grep で確かめた（近似値は残していない）。
