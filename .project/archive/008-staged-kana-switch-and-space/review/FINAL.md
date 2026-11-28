# Final Review — reused full wave

Reviewed HEAD: 8ab5012a9f0f19f6deb264069f607478e02f7d09
Overall verdict: pass
Source review: .project/review/wave-1.cycle1.md
Source commit: 968bf6ce73256605d1ea1d40a43601a7c136450a

## Success criteria

### SC1 — Ctrl-J で第1候補を置いた直後（確定表示、候補ウインドウは閉じている）に、Ctrl-U を押すとその読みのひらがなの候補に、Ctrl-I か Ctrl-K を押すとカタカナの候補に、候補ウインドウを開かずに表示が替わる。何も確定せず、アプリには何も渡らない。表示が替わった後は、今の確定表示と同じく、次のキーで替わった語が確定する（生成したひらがな・カタカナは今と同じく学習しない）。例（フル辞書、学習の無い隔離プロファイル）: `Kanji` Ctrl-J で「漢字」、続けて Ctrl-U で「かんじ」、Ctrl-K で「カンジ」になり、続けてスペースを打つと「カンジ 」が確定する。これらを隔離した fcitx5 の E2E で確かめる。

- **Verdict**: met
- **Check**: `PLAN Surface contract Walkthrough 1-2 を e2e/test_staged_kana_switch.py:138,160,182,207,231,251,272 として隔離 fcitx5 で実行（受領 verify.json の 16 passed を再利用）`
- **Observed**: success — `Kanji` C-j で preedit「漢字」、C-u で「かんじ」、C-k で「カンジ」、どちらも CommitString・ForwardKey なし、候補0件、Space で「カンジ 」が1回で確定。切り替え後の C-j は「カンジ」を選んだ選び直し、BackSpace は `Kanj`、C-a・C-e・C-l は「漢字」を確定して ForwardKey。error — `123` C-j の後の C-u/C-i/C-k は消費されて表示「１２３」のまま。empty — 何も無いときの Ctrl-U/I/K は D-03 のまま（単体 `ctrl_u_i_k_outside_the_commit_display_state_keep_d03`）。loading — 該当なし。
- **Reference**: .project/review/wave-1.cycle1.md — SC1; evidence: T001/AC1 の証拠（受領 `/home/yuta/Documents/sekka-fcitx5/.git/gsd-path/dispatch/gsd-path-M008/T001/manual-2026-11-28T115309+0000/verify.json` の `test_staged_kana_switch.py` 16 passed、`:138`・`:160`・`:182`・`:207`・`:231`・`:251`・`:272`）。E1（`:207`、選び直しのカーソルが「カンジ」）・E2（`:231`、`Kanj`）・E3（`:182`）・E4（`:251`）・N1（`:272`、C-a/C-l/C-e は確定して ForwardKey。既存の `test_key_operations.py` 等の Ctrl+英字の期待値は無変更）を確認。N3（judgment）: `restage_first_of`（`libsekka/src/context.rs:1469-1486`）は何も出力・記録せず、`staged_kana_switch_commits_nothing_and_records_no_learning`（`context.rs` テスト）で切り替え時の `poll_output` が None、カンジの確定後もユーザー辞書の「かんじ」が空、対照の辞書候補は学習される — 選び直しで同じ候補を選んだときと同じ（生成候補は `learn_pair` なし）。N4（judgment）: `extern`/`no_mangle` の変更なし、`fcitx5-sekka/src/sekka.h` 無変更、cbindgen の入力の公開関数も無変更。
- **Finding**: none
- **Fix direction**: none
- **Surface**: Sekka の入力（fcitx5 の入力パネルとアプリへの確定）

### SC2 — 選び直しの間（候補ウインドウが開いている）、スペースと `q` は特別なキーでなくなる。スペースを押すと、選んでいる候補が確定し、その後ろに空白が付いて確定する。`q` を押すと、選んでいる候補が確定し、`q` は次の入力のローマ字になる。例: `Kanji` Ctrl-J Ctrl-J（ウインドウが開き「漢字」を選んでいる）の後にスペースで「漢字 」が確定する。次の候補へは Ctrl-J・Ctrl-N、取り消しは Esc・Ctrl-G で今までどおりできる。これを隔離した fcitx5 の E2E で確かめる。

- **Verdict**: met
- **Check**: `PLAN Surface contract Walkthrough 3 を e2e/test_staged_kana_switch.py:307,328,357,407 として隔離 fcitx5 で実行（受領 verify.json の 16 passed を再利用）`
- **Observed**: success — `Kanji` C-j C-j（「漢字」を選択）Space で「漢字 」が1回で確定し ForwardKey なし、ウインドウ閉。C-n の後の `q` で2番目の候補が確定し preedit `q`。C-j・C-n・C-p で選択位置が進退、Esc・C-g で「漢字」に戻る、選び直しの C-k で「カンジ」、Enter は確定しない。TriggerKey=space では Space が変換・選び直し・次候補のまま（E5）。
- **Reference**: .project/review/wave-1.cycle1.md — SC2; evidence: T001/AC2 の証拠（E2E `:307` Space → `("漢字 ",)`、`:328` `q` → 選んでいる候補の確定と preedit `q`、`:357` N2、`:407` E5、一致テスト `capi.rs:5829` 通過）。N2: 選び直しの他のキーの分岐は差分で無変更（`capi.rs:153-205`）、既存 E2E は Space・q の param 行の削除だけで他の期待値は無変更、E2E 全体 293 passed。
- **Finding**: none
- **Fix direction**: none
- **Surface**: Sekka の入力（fcitx5 の入力パネルとアプリへの確定）

### SC3 — README 4本（`libsekka/README.md`・`libsekka/README.en.md`・`fcitx5-sekka/README.md`・`fcitx5-sekka/README.en.md`）のうち、選び直しと確定表示のキーを説明している箇所が、選び直しの間のキーを一覧で書き（Ctrl-J・Ctrl-N 次候補、Ctrl-P 前候補、Enter・Ctrl-M 確定、Esc・Ctrl-G 取消、BackSpace、Ctrl-A・Ctrl-U・Ctrl-I・Ctrl-K・Ctrl-L・Ctrl-E、Ctrl-R）、Ctrl-J の直後の Ctrl-U・Ctrl-I・Ctrl-K を書き、スペースと `q` が選んだ候補を確定してから入ることを書いている。「本家に準拠する」の記述は無い。日本語版と英語版がそろっている。

- **Verdict**: met
- **Check**: `git show ef5ec33 -- fcitx5-sekka/README.md fcitx5-sekka/README.en.md と grep -n '本家に準拠\|follow upstream' libsekka/README*.md fcitx5-sekka/README*.md で4本を読む`
- **Observed**: success — fcitx5-sekka の日英にキーの表（7行）、Space・`q` の段落、Ctrl-J の直後の Ctrl-U・Ctrl-I・Ctrl-K の段落、登録中の一文があり、「本家に準拠する」/`follow upstream`（キー割り当て）は無い。libsekka の日英にはキーの説明の箇所が無い（「本家に準拠」は候補検索・移植の記述のみ）。
- **Reference**: .project/review/wave-1.cycle1.md — SC3; evidence: T001/AC3 の証拠。N6（judgment）: README の表は `handle_selecting_key`（`capi.rs:133-208`）の分岐と一致（Ctrl-J/N → next、Ctrl-P → prev、Enter/KP_Enter/Ctrl-M → confirm、Esc/Ctrl-G → cancel（`context.rs:1379-1386` で選び直し前の `last.text` に戻る）、BackSpace → D-161、Ctrl-A/U/I/K/L/E → select_*、Ctrl-R → begin_registration）。Space・`q` は表に無く「その他のキー」の経路。確定表示の Ctrl-U/I/K の記述は `dispatch_input`（`capi.rs:340-352`）と一致し、ほかの Ctrl+英字は確定して渡すと書いている。日本語版と英語版は段落・表の行・例（`Kanji` Ctrl-J Ctrl-J Space → 「漢字 」、`Kanji` Ctrl-J Ctrl-K → カンジ）・登録中の一文まで対応。libsekka の2本には選び直し・確定表示のキーの説明が無く（キーに触れるのは登録のカーソルの段落 `libsekka/README.md:45`・`README.en.md:53` だけ）、変更不要。
- **Finding**: none
- **Fix direction**: none
- **Surface**: README（libsekka・fcitx5-sekka の日英）

### SC4 — 版の5か所が 0.7.2 にそろう: `libsekka/Cargo.toml`、`libsekka/Cargo.lock` の sekka の項目、`fcitx5-sekka/CMakeLists.txt` の `project(fcitx5-sekka VERSION 0.7.2 ...)` と `# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.7.2`、metainfo の `<releases>` の先頭に足した `<release version="0.7.2" date="…"/>`（日付は版を上げるコミットの日付、既存の行は残す）。`pkg_check_modules` の下限は `sekka>=0.7.1` のまま。

- **Verdict**: met
- **Check**: none
- **Observed**: T002/AC1 の証拠（受領 `/home/yuta/Documents/sekka-fcitx5/.git/gsd-path/dispatch/gsd-path-M008/T002/manual-2026-11-28T112107+0000/verify.json` exit 0、差分 4e799ac）。metainfo の日付 2026-11-28 は版上げのコミット 4e799ac の AuthorDate（2026-11-28 20:21 +0900）と一致。N7（judgment）: 差分は版の文字列4行・Cargo.lock の sekka の版1行・metainfo の release 1行の追加だけで、`pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.7.1)` は無変更。
- **Reference**: .project/review/wave-1.cycle1.md — SC4
- **Finding**: none
- **Fix direction**: none

### SC5 — project Verify（tools/tests・cargo build/cinstall/test・clippy・fmt・cmake・ctest・`e2e/` の pytest）が、レビュー対象 HEAD ですべて通る。

- **Verdict**: met
- **Check**: none
- **Observed**: T001/AC4 の受領 `/home/yuta/Documents/sekka-fcitx5/.git/gsd-path/dispatch/gsd-path-M008/T001/manual-2026-11-28T115309+0000/verify.json`（exit 0、`regressions: []`）。その Verify は PLAN の Project verify の連鎖を含む（tools/tests 60 passed、cargo build/cinstall/test（lib 500 passed）・clippy・fmt、cmake・ctest 86/86、`e2e/` の pytest 293 passed + 1 xfailed）。実行したツリーは base 0615f6d + T001 の差分 = ef5ec33 で、レビュー対象 HEAD 968bf6c とは `.project/build/verify-ledger.jsonl` しか違わない。N5（judgment）: 期待値が変わったのは、選び直しの Space（`capi.rs` の次候補ループの `(0x20, 0)`、`test_key_operations.py` の `Space` param）、`q`（`capi.rs` の取消ループの `0x71`・内側ウインドウのループの `q`、`test_key_operations.py` の `q` param、`libsekka/tests/realtime_guide.rs:378-385`・`e2e/test_realtime_guide.py:623-631` の `q` の段）だけで、新しい挙動は `space_in_selection_mode_confirms_the_selected_candidate_with_a_space`・`q_in_selection_mode_confirms_the_selected_candidate_and_starts_new_romaji`・E2E `:307`・`:328` と、realtime_guide の2本の `q` の段（「英語」確定・preedit `q`）が確かめる。新しいファイルに skip・xfail なし（xfail 1件は既存の `test_fuzzy_search.py`）。N8（judgment）: 新しい E2E は `sekka_session_factory`（`e2e/conftest.py` の隔離ハーネス）だけを使い、`dbus-run-session`・`~/.config/fcitx5` の参照なし。
- **Reference**: .project/review/wave-1.cycle1.md — SC5
- **Finding**: none
- **Fix direction**: none

### SC6 — 単語登録のポップアップ（隔離した fcitx5 の入力パネル）の中でも、SC1 と同じに動く: いちばん内側の段で Ctrl-J の後に Ctrl-U・Ctrl-I・Ctrl-K を押すと、その段の確定表示がひらがな・カタカナに替わり、候補ウインドウは開かず、単語は変わらない。次のキーで替わった語が単語のカーソルの位置に入る（M007 と同じ経路）。これを隔離した fcitx5 の E2E で、ポップアップの文字列として確かめる。

- **Verdict**: met
- **Check**: `PLAN Surface contract（単語登録のポップアップ）Walkthrough 1 を e2e/test_staged_kana_switch.py:474,520,561 として隔離 fcitx5 で実行（受領 verify.json の 16 passed を再利用）`
- **Observed**: success — `Sekka` C-j C-r の後に `Kanji` C-j でポップアップの単語「漢字」、C-u で「かんじ」、C-k で「カンジ」、auxUp は `登録 ` のまま、候補0件、アプリへ何も出ない。`+` で単語「カンジ+」、BackSpace で「カンジ」、Enter で「カンジ」が確定。入れ子では内側の「日本語」だけが「ニホンゴ」に替わり、Esc で外側の「漢字」に戻る。empty — 内側が空・打ちかけ（`Ka`）の C-u/C-i/C-k は消費して何も変えない。loading・error — 該当なし。
- **Reference**: .project/review/wave-1.cycle1.md — SC6; evidence: T001/AC5 の証拠（E2E `:474`・`:520`・`:561`、単体 `staged_switch_inside_registration_switches_the_innermost_step`（Ctrl-K/U/I の各キーでウインドウ0件・単語不変）・`staged_switch_in_nested_registration_switches_only_the_innermost_step`・`ctrl_u_i_k_inside_registration_with_nothing_staged_do_nothing`）。E9: `:520` で内側だけ「ニホンゴ」、Esc 後の外側は「漢字」・`登録 `。N9: `would_forward_outside_registration` の変更は staged のときの U/I/K の例外だけ（`capi.rs:516-523`）、既存の `test_word_registration.py`・`test_registration_cursor.py` と登録の単体テストの期待値は Esc/q のループの `q` 行（SC2 の変更）以外無変更で通過。
- **Finding**: none
- **Fix direction**: none
- **Surface**: 単語登録のポップアップ（fcitx5 の入力パネル）
