# Review — wave 1, cycle 1

Reviewed HEAD: 968bf6ce73256605d1ea1d40a43601a7c136450a
Review scope: final

Wave verdict: pass
Cycle: 1
Depth: full
Lens:
Tasks reviewed: 2

Inspection mode: reconstructed product（sidecar `verify/wave-1-cycle-1` は 968bf6c。T002 の landing 4e799ac の親 = 03526d9 = T002 base、T001 の landing ef5ec33 の親 = 0615f6d = T001 base を `git rev-parse` で確認。ef5ec33..968bf6c の差分は `.project/build/verify-ledger.jsonl` の1行だけで、製品のツリーは ef5ec33 と同一）。

## T001 — Ctrl-J の直後の Ctrl-U・Ctrl-I・Ctrl-K で直接切り替え、選び直しのスペースと q を外し、README にキーを一覧で書く: pass

- ✅ T001/AC1 — 受領 `/home/yuta/Documents/sekka-fcitx5/.git/gsd-path/dispatch/gsd-path-M008/T001/manual-2026-11-28T115309+0000/verify.json`（exit 0、base 0615f6d + T001 の差分）の `test_staged_kana_switch.py` 単独実行が `16 passed`（SKIPPED 0、`SEKKA_E2E_REQUIRE_FULLDICT=1` の下）。該当テスト: `e2e/test_staged_kana_switch.py:138`（`Kanji` C-j C-u → かんじ、C-k → カンジ、ウインドウ候補0件、CommitString・ForwardKey なし、Space で `("カンジ ",)`）、`:160`（Ctrl-I）、`:182`（E3）、`:207`（E1: 選び直しのカーソルが「カンジ」）、`:231`（E2: BackSpace で `Kanj`）、`:251`（E4: `123` で変化なし、Enter で `１２３`）、`:272`（N1: C-a/C-l/C-e は `漢字` を確定して ForwardKey）。実装は `libsekka/src/capi.rs:340-352`（D-12 のフラッシュより前で `restage_hiragana`/`restage_katakana`）と `libsekka/src/context.rs:1452-1500`（`restage_first_of` は `last_commit.index`・`text`・preedit だけを替える）。
- ✅ T001/AC2 — `handle_selecting_key`（`libsekka/src/capi.rs:133-208`）から `0x20` の次候補と `q` の取消を外し、写しの `is_selecting_table_key`（`:220-241`）も `matches!(keysym, 0xFF08 | 0xFF0D | 0xFF8D | 0xFF1B)` に。一致テスト `selecting_table_predicate_agrees_with_handle_selecting_key`（`:5829`）は無変更で cargo test lib `500 passed` に含まれる。E2E `:307`（Space → `("漢字 ",)`、ForwardKey なし）、`:328`（`q` → 選んでいる候補の確定、preedit `q`）、`:357`（N2: Ctrl-J/N/P・Esc・Ctrl-G・Ctrl-K・Enter）、`:407`（E5: TriggerKey=space で Space が変換・選び直し・次候補）。既存の `test_key_operations.py`（34 passed）は Space・q の param 行の削除だけ。
- ✅ T001/AC3 — `fcitx5-sekka/README.md:35-58`・`README.en.md:38-65` の「本家に準拠する」の一文をキーの表（Ctrl-J・Ctrl-N、Ctrl-P、Enter・Ctrl-M、Esc・Ctrl-G、BackSpace、Ctrl-A/U/I/K/L/E、Ctrl-R）に置き換え、Space・`q` の新しい扱いと Ctrl-J の直後の Ctrl-U・Ctrl-I・Ctrl-K を日英で記述。`grep` で両 README に「本家に準拠する」/`follow upstream` は無し。libsekka README の「本家に準拠」（`libsekka/README.md:24`・`:140`）は候補検索とコード移植の記述で、キーの説明ではない。
- ✅ T001/AC4 — 受領 `/home/yuta/Documents/sekka-fcitx5/.git/gsd-path/dispatch/gsd-path-M008/T001/manual-2026-11-28T115309+0000/verify.json` は exit 0、`regressions: []`。tools/tests `60 passed`、cargo test lib `500 passed; 1 ignored`・realtime_guide `14 passed` ほか全通過、clippy・fmt を含む連鎖が通過、ctest `100% tests passed, 0 tests failed out of 86`、E2E 全体 `293 passed, 1 xfailed`。
- ✅ T001/AC5 — E2E `e2e/test_staged_kana_switch.py:474`（登録中の内側で C-u → かんじ・C-k → カンジ、候補0件、アプリへ何も出ず、`+` で単語 `カンジ+`、Enter で `("カンジ",)`）、`:520`（E9: 入れ子で内側だけ ニホンゴ、Esc で外側は `漢字`・`登録 `）、`:561`（N9: 内側が空・打ちかけの C-u/C-i/C-k は消費して何も変えない）。`would_forward_outside_registration`（`libsekka/src/capi.rs:516-523`）は Ctrl-R と同じ形の例外を U/I/K に足しただけ。既存の `test_word_registration.py`（24 passed）・`test_registration_cursor.py`（23 passed）は無変更で通過。
- ✅ Interface contract: None — C ABI の関数の追加・変更なし（差分に `extern`/`no_mangle`/`pub fn` の変更行なし、`fcitx5-sekka/src` 無変更）。

Warnings (non-blocking):
- `libsekka/src/capi.rs:5033` の docコメントが存在しないテスト `q_in_the_inner_window_confirms_and_starts_new_romaji` を参照している。登録の内側のウインドウでの `q` は、`escape_q_and_ctrl_g_in_the_inner_window_only_close_the_window` の `q` 行を外しただけで、登録中に特化した置き換えテストは無い（選び直しの `q` の新しい挙動は `q_in_selection_mode_confirms_the_selected_candidate_and_starts_new_romaji` と E2E `:328` が固定。task Approach は「その行だけを外す」を許している）。参照を直すかテストを足すのが望ましい。
- files の外の `e2e/test_alt_passthrough.py:185` の docstring が「Space・n・q・j は Alt なしなら D-09 の表（次候補・閉じる・次候補など）に当たる」と古い Space・`q` の扱いを書いたまま（期待値は Alt 付きの経路で変わらず、E2E 全体は通過）。
- SC1 の E2E の「ウインドウを開かない」確認（`_ウインドウは閉じている`、`:104-108`）は UpdateClientSideUI が来たときだけ候補0件を確かめる。単体テスト（`ctrl_u_i_k_in_the_commit_display_state_switch_the_staged_candidate`）が `sekka_context_get_candidate_count == 0` を毎キー確かめているので criterion は満たす。

Contract violations (blocking):
- none（ef5ec33 の変更パスは files の9つ（libsekka/src/capi.rs・context.rs・tests/realtime_guide.rs、e2e/test_staged_kana_switch.py・test_key_operations.py・test_realtime_guide.py、fcitx5-sekka/README.md・README.en.md）と task file のみ。task file の差分は status・agent・base と Log の追記だけ。0615f6d の files 修理は orchestrator の Log 付きの計画修理）

## T002 — 両サブツリーの版を 0.7.2 にそろえる: pass

- ✅ T002/AC1 — 受領 `/home/yuta/Documents/sekka-fcitx5/.git/gsd-path/dispatch/gsd-path-M008/T002/manual-2026-11-28T112107+0000/verify.json`（exit 0、`cargo build --offline --locked` 通過）。差分 4e799ac は `libsekka/Cargo.toml` の `version = "0.7.2"`、`libsekka/Cargo.lock` の sekka の `version = "0.7.2"`、`fcitx5-sekka/CMakeLists.txt:2` の `project(fcitx5-sekka VERSION 0.7.2 LANGUAGES CXX)`、`:28` の `# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.7.2`、metainfo の `<releases>` 直後に `<release version="0.7.2" date="2026-11-28"/>` の追加（既存行は残る）だけ。`git grep '0\.7\.1' -- libsekka fcitx5-sekka` は metainfo:18 の release 行と CMakeLists.txt:29 の `sekka>=0.7.1` だけ。
- ✅ Interface contract: None — 版の文字列以外の変更なし。

Warnings (non-blocking):
- none

Contract violations (blocking):
- none（変更パスは files の4つと task file。task file の差分は status・agent・base と Log の追記だけ）

## Intent coverage

### SC1 — Ctrl-J で第1候補を置いた直後（確定表示、候補ウインドウは閉じている）に、Ctrl-U を押すとその読みのひらがなの候補に、Ctrl-I か Ctrl-K を押すとカタカナの候補に、候補ウインドウを開かずに表示が替わる。何も確定せず、アプリには何も渡らない。表示が替わった後は、今の確定表示と同じく、次のキーで替わった語が確定する（生成したひらがな・カタカナは今と同じく学習しない）。例（フル辞書、学習の無い隔離プロファイル）: `Kanji` Ctrl-J で「漢字」、続けて Ctrl-U で「かんじ」、Ctrl-K で「カンジ」になり、続けてスペースを打つと「カンジ 」が確定する。これらを隔離した fcitx5 の E2E で確かめる。: pass
- ✅ T001/AC1 の証拠（受領 `/home/yuta/Documents/sekka-fcitx5/.git/gsd-path/dispatch/gsd-path-M008/T001/manual-2026-11-28T115309+0000/verify.json` の `test_staged_kana_switch.py` 16 passed、`:138`・`:160`・`:182`・`:207`・`:231`・`:251`・`:272`）。E1（`:207`、選び直しのカーソルが「カンジ」）・E2（`:231`、`Kanj`）・E3（`:182`）・E4（`:251`）・N1（`:272`、C-a/C-l/C-e は確定して ForwardKey。既存の `test_key_operations.py` 等の Ctrl+英字の期待値は無変更）を確認。N3（judgment）: `restage_first_of`（`libsekka/src/context.rs:1469-1486`）は何も出力・記録せず、`staged_kana_switch_commits_nothing_and_records_no_learning`（`context.rs` テスト）で切り替え時の `poll_output` が None、カンジの確定後もユーザー辞書の「かんじ」が空、対照の辞書候補は学習される — 選び直しで同じ候補を選んだときと同じ（生成候補は `learn_pair` なし）。N4（judgment）: `extern`/`no_mangle` の変更なし、`fcitx5-sekka/src/sekka.h` 無変更、cbindgen の入力の公開関数も無変更。
- **Surface**: Sekka の入力（fcitx5 の入力パネルとアプリへの確定）
- **Check**: `PLAN Surface contract Walkthrough 1-2 を e2e/test_staged_kana_switch.py:138,160,182,207,231,251,272 として隔離 fcitx5 で実行（受領 verify.json の 16 passed を再利用）`
- **Observed**: success — `Kanji` C-j で preedit「漢字」、C-u で「かんじ」、C-k で「カンジ」、どちらも CommitString・ForwardKey なし、候補0件、Space で「カンジ 」が1回で確定。切り替え後の C-j は「カンジ」を選んだ選び直し、BackSpace は `Kanj`、C-a・C-e・C-l は「漢字」を確定して ForwardKey。error — `123` C-j の後の C-u/C-i/C-k は消費されて表示「１２３」のまま。empty — 何も無いときの Ctrl-U/I/K は D-03 のまま（単体 `ctrl_u_i_k_outside_the_commit_display_state_keep_d03`）。loading — 該当なし。

### SC2 — 選び直しの間（候補ウインドウが開いている）、スペースと `q` は特別なキーでなくなる。スペースを押すと、選んでいる候補が確定し、その後ろに空白が付いて確定する。`q` を押すと、選んでいる候補が確定し、`q` は次の入力のローマ字になる。例: `Kanji` Ctrl-J Ctrl-J（ウインドウが開き「漢字」を選んでいる）の後にスペースで「漢字 」が確定する。次の候補へは Ctrl-J・Ctrl-N、取り消しは Esc・Ctrl-G で今までどおりできる。これを隔離した fcitx5 の E2E で確かめる。: pass
- ✅ T001/AC2 の証拠（E2E `:307` Space → `("漢字 ",)`、`:328` `q` → 選んでいる候補の確定と preedit `q`、`:357` N2、`:407` E5、一致テスト `capi.rs:5829` 通過）。N2: 選び直しの他のキーの分岐は差分で無変更（`capi.rs:153-205`）、既存 E2E は Space・q の param 行の削除だけで他の期待値は無変更、E2E 全体 293 passed。
- **Surface**: Sekka の入力（fcitx5 の入力パネルとアプリへの確定）
- **Check**: `PLAN Surface contract Walkthrough 3 を e2e/test_staged_kana_switch.py:307,328,357,407 として隔離 fcitx5 で実行（受領 verify.json の 16 passed を再利用）`
- **Observed**: success — `Kanji` C-j C-j（「漢字」を選択）Space で「漢字 」が1回で確定し ForwardKey なし、ウインドウ閉。C-n の後の `q` で2番目の候補が確定し preedit `q`。C-j・C-n・C-p で選択位置が進退、Esc・C-g で「漢字」に戻る、選び直しの C-k で「カンジ」、Enter は確定しない。TriggerKey=space では Space が変換・選び直し・次候補のまま（E5）。

### SC3 — README 4本（`libsekka/README.md`・`libsekka/README.en.md`・`fcitx5-sekka/README.md`・`fcitx5-sekka/README.en.md`）のうち、選び直しと確定表示のキーを説明している箇所が、選び直しの間のキーを一覧で書き（Ctrl-J・Ctrl-N 次候補、Ctrl-P 前候補、Enter・Ctrl-M 確定、Esc・Ctrl-G 取消、BackSpace、Ctrl-A・Ctrl-U・Ctrl-I・Ctrl-K・Ctrl-L・Ctrl-E、Ctrl-R）、Ctrl-J の直後の Ctrl-U・Ctrl-I・Ctrl-K を書き、スペースと `q` が選んだ候補を確定してから入ることを書いている。「本家に準拠する」の記述は無い。日本語版と英語版がそろっている。: pass
- ✅ T001/AC3 の証拠。N6（judgment）: README の表は `handle_selecting_key`（`capi.rs:133-208`）の分岐と一致（Ctrl-J/N → next、Ctrl-P → prev、Enter/KP_Enter/Ctrl-M → confirm、Esc/Ctrl-G → cancel（`context.rs:1379-1386` で選び直し前の `last.text` に戻る）、BackSpace → D-161、Ctrl-A/U/I/K/L/E → select_*、Ctrl-R → begin_registration）。Space・`q` は表に無く「その他のキー」の経路。確定表示の Ctrl-U/I/K の記述は `dispatch_input`（`capi.rs:340-352`）と一致し、ほかの Ctrl+英字は確定して渡すと書いている。日本語版と英語版は段落・表の行・例（`Kanji` Ctrl-J Ctrl-J Space → 「漢字 」、`Kanji` Ctrl-J Ctrl-K → カンジ）・登録中の一文まで対応。libsekka の2本には選び直し・確定表示のキーの説明が無く（キーに触れるのは登録のカーソルの段落 `libsekka/README.md:45`・`README.en.md:53` だけ）、変更不要。
- **Surface**: README（libsekka・fcitx5-sekka の日英）
- **Check**: `git show ef5ec33 -- fcitx5-sekka/README.md fcitx5-sekka/README.en.md と grep -n '本家に準拠\|follow upstream' libsekka/README*.md fcitx5-sekka/README*.md で4本を読む`
- **Observed**: success — fcitx5-sekka の日英にキーの表（7行）、Space・`q` の段落、Ctrl-J の直後の Ctrl-U・Ctrl-I・Ctrl-K の段落、登録中の一文があり、「本家に準拠する」/`follow upstream`（キー割り当て）は無い。libsekka の日英にはキーの説明の箇所が無い（「本家に準拠」は候補検索・移植の記述のみ）。

### SC4 — 版の5か所が 0.7.2 にそろう: `libsekka/Cargo.toml`、`libsekka/Cargo.lock` の sekka の項目、`fcitx5-sekka/CMakeLists.txt` の `project(fcitx5-sekka VERSION 0.7.2 ...)` と `# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.7.2`、metainfo の `<releases>` の先頭に足した `<release version="0.7.2" date="…"/>`（日付は版を上げるコミットの日付、既存の行は残す）。`pkg_check_modules` の下限は `sekka>=0.7.1` のまま。: pass
- ✅ T002/AC1 の証拠（受領 `/home/yuta/Documents/sekka-fcitx5/.git/gsd-path/dispatch/gsd-path-M008/T002/manual-2026-11-28T112107+0000/verify.json` exit 0、差分 4e799ac）。metainfo の日付 2026-11-28 は版上げのコミット 4e799ac の AuthorDate（2026-11-28 20:21 +0900）と一致。N7（judgment）: 差分は版の文字列4行・Cargo.lock の sekka の版1行・metainfo の release 1行の追加だけで、`pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.7.1)` は無変更。

### SC5 — project Verify（tools/tests・cargo build/cinstall/test・clippy・fmt・cmake・ctest・`e2e/` の pytest）が、レビュー対象 HEAD ですべて通る。: pass
- ✅ T001/AC4 の受領 `/home/yuta/Documents/sekka-fcitx5/.git/gsd-path/dispatch/gsd-path-M008/T001/manual-2026-11-28T115309+0000/verify.json`（exit 0、`regressions: []`）。その Verify は PLAN の Project verify の連鎖を含む（tools/tests 60 passed、cargo build/cinstall/test（lib 500 passed）・clippy・fmt、cmake・ctest 86/86、`e2e/` の pytest 293 passed + 1 xfailed）。実行したツリーは base 0615f6d + T001 の差分 = ef5ec33 で、レビュー対象 HEAD 968bf6c とは `.project/build/verify-ledger.jsonl` しか違わない。N5（judgment）: 期待値が変わったのは、選び直しの Space（`capi.rs` の次候補ループの `(0x20, 0)`、`test_key_operations.py` の `Space` param）、`q`（`capi.rs` の取消ループの `0x71`・内側ウインドウのループの `q`、`test_key_operations.py` の `q` param、`libsekka/tests/realtime_guide.rs:378-385`・`e2e/test_realtime_guide.py:623-631` の `q` の段）だけで、新しい挙動は `space_in_selection_mode_confirms_the_selected_candidate_with_a_space`・`q_in_selection_mode_confirms_the_selected_candidate_and_starts_new_romaji`・E2E `:307`・`:328` と、realtime_guide の2本の `q` の段（「英語」確定・preedit `q`）が確かめる。新しいファイルに skip・xfail なし（xfail 1件は既存の `test_fuzzy_search.py`）。N8（judgment）: 新しい E2E は `sekka_session_factory`（`e2e/conftest.py` の隔離ハーネス）だけを使い、`dbus-run-session`・`~/.config/fcitx5` の参照なし。

### SC6 — 単語登録のポップアップ（隔離した fcitx5 の入力パネル）の中でも、SC1 と同じに動く: いちばん内側の段で Ctrl-J の後に Ctrl-U・Ctrl-I・Ctrl-K を押すと、その段の確定表示がひらがな・カタカナに替わり、候補ウインドウは開かず、単語は変わらない。次のキーで替わった語が単語のカーソルの位置に入る（M007 と同じ経路）。これを隔離した fcitx5 の E2E で、ポップアップの文字列として確かめる。: pass
- ✅ T001/AC5 の証拠（E2E `:474`・`:520`・`:561`、単体 `staged_switch_inside_registration_switches_the_innermost_step`（Ctrl-K/U/I の各キーでウインドウ0件・単語不変）・`staged_switch_in_nested_registration_switches_only_the_innermost_step`・`ctrl_u_i_k_inside_registration_with_nothing_staged_do_nothing`）。E9: `:520` で内側だけ「ニホンゴ」、Esc 後の外側は「漢字」・`登録 `。N9: `would_forward_outside_registration` の変更は staged のときの U/I/K の例外だけ（`capi.rs:516-523`）、既存の `test_word_registration.py`・`test_registration_cursor.py` と登録の単体テストの期待値は Esc/q のループの `q` 行（SC2 の変更）以外無変更で通過。
- **Surface**: 単語登録のポップアップ（fcitx5 の入力パネル）
- **Check**: `PLAN Surface contract（単語登録のポップアップ）Walkthrough 1 を e2e/test_staged_kana_switch.py:474,520,561 として隔離 fcitx5 で実行（受領 verify.json の 16 passed を再利用）`
- **Observed**: success — `Sekka` C-j C-r の後に `Kanji` C-j でポップアップの単語「漢字」、C-u で「かんじ」、C-k で「カンジ」、auxUp は `登録 ` のまま、候補0件、アプリへ何も出ない。`+` で単語「カンジ+」、BackSpace で「カンジ」、Enter で「カンジ」が確定。入れ子では内側の「日本語」だけが「ニホンゴ」に替わり、Esc で外側の「漢字」に戻る。empty — 内側が空・打ちかけ（`Ka`）の C-u/C-i/C-k は消費して何も変えない。loading・error — 該当なし。

## Fixed since last cycle

- none（cycle 1）

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye: `libsekka/src/capi.rs:5033` の docコメントが存在しないテスト名を参照（登録の内側ウインドウの `q` に特化した置き換えテストは無い）。files の外の `e2e/test_alt_passthrough.py:185` の docstring が古い Space・`q` の扱いを書いたまま。
