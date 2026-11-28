# Review — wave 1, cycle 1

Reviewed HEAD: f0897848569514785136a511f33c6bd92b19d797
Review scope: final

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 2

Inspection mode: Reconstructed product。sidecar（`verify/wave-1-cycle-1`、HEAD = f0897848569514785136a511f33c6bd92b19d797、clean）で、各 task の landing を `git show --format=fuller --stat --patch` で読んだ。T002 landing b5318b0a14a6d0c8afec2f6218e930a735a3c02a の親は 1d3455d635591aae05e86009d7df83da961e8680（task の `base` と一致）、T001 landing ccd32a29cec2c44b03e0e0b22d1512ad44a4f65b の親は fc8b8bf4555513acafa8efff8fcb794a3dd60f04（task の `base` と一致）。T002 の landing は T001 の base の祖先（`git merge-base --is-ancestor` 成功）で、b5318b0..fc8b8bf の間に製品パスの変更は無い。ccd32a2..f089784 の差分は `.project/build/verify-ledger.jsonl` の1行だけなので、T001 の isolated Verify の製品はレビュー対象 HEAD の製品と同一。task Verify・Project verify は再実行していない（記録済みの isolated Verify の出力を証拠とする）。

## T001 — 接頭辞・接尾辞を `>` で入力できるようにし、その項目が普通の変換に混ざる不具合を止め、README の例を直す: pass

- ✅ T001/AC1 — 記録された isolated Verify（receipt `.git/gsd-path/dispatch/gsd-path-M005/519c17583342347805278e54ce9e36be5bcc55b7/T001/manual-2026-11-28T072640+0000/verify.json`、exit_code 0、location `sidecar gsd-path-verify/task-t001-verify`、base fc8b8bf）の stdout に `test_affix_input.py ............` と `12 passed in 12.86s`（フル辞書、`SEKKA_E2E_REQUIRE_FULLDICT=1`）。該当テスト: `e2e/test_affix_input.py:168`（`chou>` で preedit `chou>`・CommitString/ForwardKey 無し → Ctrl-J で「超」、候補列が `超・長・ちょう>・チョウ>・ｃｈｏｕ＞・chou>` の完全一致＋生成候補だけ、`k` で「超」確定、dump が `(ちょう>, 超)` だけ）、`:214`（E6、3回目の Ctrl-J で「長」）、`:232`（E2、`kan>` → 間、候補に `かん>`・`カン>`）、`:248`（E1、`>` → 〉）、`:264`（E8、BackSpace で preedit `chou`、確定なし）、`:288`（`chou>kousoku` は生成候補4件だけ）。実装: `libsekka/src/context.rs` の `build_candidate_list_for` 先頭で `>` を含むバッファを `build_affix_candidates` に回し、`lookup_dictionary_exact` と D-05 の生成候補4つだけを返す（SymSpell・Jaro-Winkler を呼ばない、M9）。
- ✅ T001/AC2 — `e2e/test_affix_input.py:312`（`Nihon` Ctrl-J → 日本、`>` で CommitString `日本`・ForwardKey 無し・preedit `>`、`teki` Ctrl-J → 的、dump が `(にほん, 日本)`・`(>てき, 的)`）と `:354`（E3、何も無いところの `>` は handled・CommitString/ForwardKey 無し、空白で `> `）。12 passed（上の receipt）。実装: `libsekka/src/capi.rs` の `dispatch_input` で `>` の判定は D-12 の単一フラッシュ（`flush_last_commit`）と `/` の分岐の後、BackSpace の判定より後（E4）。
- ✅ T001/AC3 — `e2e/test_affix_input.py:380`（`a>b`＋空白 → `a>b `、`chou>`＋空白 → `chou> `）、`:403`（N2: `Linux/Nihongo` の `/` 区切りと D-158 の `a<`）、`:430`（E5: 全角 ＞ は `a` を確定してキーを転送）。単体テスト `capi.rs` の `the_marker_with_modifiers_and_the_full_width_marker_keep_their_paths`・`the_slash_separator_still_holds_after_a_marked_buffer`。既存の単体テスト・E2E の期待値の変更は diff に無い（capi.rs・context.rs の diff はテストの追加のみ、既存テストの行の削除・変更なし）。receipt で cargo test lib `481 passed; 0 failed`、E2E 全体 `269 passed, 1 xfailed`（xfail は既存の `test_fuzzy_search.py::test_脱落_Henkaでは変換が上位5件に含まれる`）。
- ✅ T001/AC4 — held-out E7 のテスト `e2e/test_affix_input.py:452` `test_E7_接辞の読みにしか無い語は普通の変換に出ず学習の読みにマークが入らない` が、`muke`・`gumi`・`me` の候補を Ctrl-N で全件集めて 向け・組み・〉＞》≫ が無いこと、`ano` の 彼の・`me` の 牝 を選んで確定した後の dump に `>` を含む読みが無く `(かの, 彼の)`・`(めす, 牝)` の2行だけであることを確かめ、receipt の 12 passed に含まれる。skip/xfail の印は無く（T001 Verify の `! grep -nE 'pytest\.mark\.(skip|xfail)…'` を通過）、`fulldict_db` は `SEKKA_E2E_REQUIRE_FULLDICT=1` で `pytest.fail`（`e2e/conftest.py:360-364`）。漏れの除去は `context.rs` の `lookup_dictionary` で、SymSpell の経路2・3・4 とローマ字索引のバケットの4か所に `is_affix_key` を足しただけ。`self.dictionaries` を区別せずに回るループなのでマスターとユーザー辞書の両方に効く（単体テスト `prefix_and_suffix_keys_never_leak_into_an_ordinary_conversion_of_the_master_dictionary`・`marked_records_in_the_user_dictionary_are_kept_and_used_only_by_marked_conversions`）。`dict_format.rs`・`user_dict.rs`・`symspell.rs`・`roman_index.rs` は wave の diff に無く、辞書形式・索引は不変。既存の `あの>` の記録は消えず `ano>` の変換でだけ使われる（同テスト、N5）。D-89 の候補の変化（向け・組み・並み・続・〉＞》≫ などが消え、`Ano` の第1候補が 亜→嗚呼）は T001 の Log に記録され、C2 で受け入れ済み。
- ✅ T001/AC5 — `git diff --quiet 1d3455d…f089784 -- fcitx5-sekka/src/sekka.h` が差分なし。`capi.rs` の変更は `extern "C"` 関数のシグネチャに触れず、私的な `dispatch_input`・`route_key` に引数 `affix_marker` を足しただけ（`sekka_context_process_key_event` からは `true`、`handle_registration_key` からは `false`）。
- ✅ T001/AC6 — T001 の README の diff は4本とも2行ずつ（`cho>` → `chou>`、`` `nihon` `` → `` `Nihon` ``）だけ。HEAD で4本とも `chou>`・`` `Nihon` `` を含み、`cho>`・`` `nihon` `` は無い（HEAD の4本を grep して0件）。日英の内容は Intent coverage SC5 のとおりそろっている。
- ✅ T001/AC7 — T001 Verify は Project verify の連鎖（tools/tests → cargo build/cinstall/test/clippy -D warnings/fmt --check → cmake/build/install → ctest → E2E 全体）を `&&` で含み、receipt は exit_code 0: `60 passed`（tools/tests）、`test result: ok. 481 passed`（lib）、`100% tests passed, 0 tests failed out of 86`（ctest）、`269 passed, 1 xfailed`（E2E）。

Warnings (non-blocking):
- T001 の orchestrator Verify の Log の output tail は cargo の Checking 行だけで要約が無い。要約は receipt の stdout にあり、それを証拠として使った。

Contract violations (blocking):
- なし。T001 の landing の変更パスは files の内の `libsekka/src/capi.rs`・`libsekka/src/context.rs`・`e2e/test_affix_input.py`・README 4本と、task ファイル（`status`・`agent`・`base` の orchestrator 所有フィールドと Log の追記だけ）。

## T002 — README の日英に接頭辞・接尾辞の打ち方と単語登録中のカーソルキーを書く: pass

- ✅ T002/AC1 — isolated landing b5318b0（親 1d3455d = task base）の diff で、4本の README に接頭辞（当時の例 `cho>` を打って Ctrl-J）・接尾辞（変換した語の直後の `>teki` を打って Ctrl-J）・Ctrl-J を押さなければ `>` を含む入力がそのまま確定すること（`a>b` + 空白 → a>b）と、単語登録の段落の ←/→/Home/End（テンキーを含む）・Delete の説明が日英同じ内容で入っている。記録された isolated Verify（receipt `.git/gsd-path/dispatch/gsd-path-M005/T002/manual-2026-11-28T044654+0000/verify.json`、exit_code 0、location `isolate gsd-path-task/T002`、Log「orchestrator Verify (isolate gsd-path-task/T002): pass, exit 0」）。例の打鍵 `cho>`・`nihon` は C1・C2 で `chou>`・`Nihon` に替わり、その修正は PLAN の Dependency notes どおり T001（AC6）が受け持った。

Warnings (non-blocking):
- T002 の Verify は `cho>` を grep しており、C1 の後の HEAD の README（`chou>`）では通らない。PLAN の Dependency notes が「C1 により古くなっている」と明記し、置き換えの確認は T001 の Verify（`grep -qF 'chou>'` 4本）が持つ。

Contract violations (blocking):
- なし。変更パスは files の README 4本と task ファイル（`status`・`agent`・`base` と Log の追記だけ）。

## Intent coverage

### SC1 — 接頭辞: Sekka を有効にした入力（隔離した fcitx5 の E2E）で、`chou>` を打って Ctrl-J を押すと、読み `ちょう>` の候補（第1候補「超」）が表示される。続けて次の語のローマ字を打つと「超」が確定する（学習は `ちょう>` の読みで記録される）。Ctrl-J をくり返すと `ちょう>` の候補を順に替える（E6）。`n` の直後の `>`（`kan>`）は「かん>」として引く（E2）。バッファが `>` だけのときの Ctrl-J は読み `>` を引く（E1）。接頭辞を変換した直後の BackSpace は、普通の語と同じく D-160 のとおり元のローマ字 `chou>` に戻して最後の1文字を消し、`chou` になる（E8）。真ん中に `>` がある読み（`chou>kousoku`）は、バッファ全体を1つの読み（`ちょう>こうそく`）として引き、辞書に無ければ知らない語と同じく D-05 の生成候補（ひらがな・カタカナ・ローマ字のまま）を出す。`>` を含む読みにはあいまい検索（SymSpell・Jaro-Winkler）をかけない。: pass
- ✅ `e2e/test_affix_input.py:168`・`:214`・`:232`・`:248`・`:264`・`:288` が receipt で passed（12 passed）。E1（`>` Ctrl-J → 〉、`:248`）・E2（`kan>` → 読み かん>、`:232`）・E6（Ctrl-J のくり返しで 超 → 長、`:214`）・E8（BackSpace で `chou`、`:264`、C2 のとおり）を確認。学習の読み `ちょう>` は `:207` の dump で確認。`>` を含む読みにあいまい検索をかけないことは `:193`・`:301` の候補列の完全一致（完全一致＋生成候補だけ）と `context.rs` の `build_affix_candidates` で確認。N3（judgment）: `fcitx5-sekka/src/sekka.h` は wave の範囲で不変、`extern "C"` 関数の型・意味の変更なし（`capi.rs` の diff）。
- **Surface**: Sekka の入力（fcitx5 の入力パネルとアプリへの確定）
- **Check**: Surface contract Walkthrough 1。隔離 fcitx5（`e2e/conftest.py` の `sekka_session_factory`、フル辞書）で `chou>` Ctrl-J・Ctrl-J のくり返し・`k`・BackSpace、`kan>`・`>`・`chou>kousoku` の Ctrl-J を打ち、preedit（`UpdateFormattedPreedit`）・候補（`UpdateClientSideUI`）・`CommitString` を観測する（`e2e/test_affix_input.py` の該当6本、記録済みの T001 Verify の実行）。
- **Observed**: `chou>` で preedit `chou>`（確定・転送なし）→ Ctrl-J で「超」、候補列 `超・長・ちょう>・チョウ>・ｃｈｏｕ＞・chou>`、3回目の Ctrl-J で「長」、`k` で CommitString「超」・preedit `k`、dump `(ちょう>, 超)`。`kan>` → 間（候補に かん>・カン>）。`>` → 〉（先頭 〉・＞）。変換直後の BackSpace で preedit `chou`、確定なし。`chou>kousoku` → 生成候補4件だけ。すべて passed。

### SC2 — 接尾辞: 変換した語が表示されているとき（`Nihon` Ctrl-J で「日本」）に `>` を打つと、その語が確定して学習され（E4）、`>` がバッファにたまる。続けて `teki` を打って Ctrl-J を押すと、読み `>てき` の候補（第1候補「的」）が表示される。何も無いところで打った `>` も、アプリに渡さずバッファにためる（E3）。: pass
- ✅ `e2e/test_affix_input.py:312`・`:354` が receipt で passed。E4（`>` の時点で「日本」が CommitString に出て、dump に `(にほん, 日本)`、D-12 の単一フラッシュの後に `>` をためる `capi.rs` `dispatch_input`）・E3（何も無いところの `>` は handled、ForwardKey・CommitString 無し、preedit `>`）を確認。例の打鍵は C2 の `Nihon`。N6 は dismissed。
- **Surface**: Sekka の入力（fcitx5 の入力パネルとアプリへの確定）
- **Check**: Surface contract Walkthrough 2。隔離 fcitx5 で `Nihon` Ctrl-J、`>`、`teki` Ctrl-J、空白を打ち、終了後に `sekka-dict-tool dump` でユーザー辞書を見る。別のセッションで何も無いところに `>`、空白を打つ（`e2e/test_affix_input.py:312`・`:354`、記録済みの T001 Verify の実行）。
- **Observed**: `Nihon` Ctrl-J で「日本」、`>` で CommitString「日本」・ForwardKey 無し・preedit `>`、`teki` で preedit `>teki`、Ctrl-J で「的」、空白で「的 」。dump は `(にほん, 日本)`・`(>てき, 的)`。何も無いところの `>` は消費されて preedit `>`、空白で `> `。すべて passed。

### SC3 — Ctrl-J を押さないとき: `>` を含む入力は、今と同じ文字のまま確定する（例: `a>b` に続けて空白を打つと `a>b ` が確定する、`>` に続けて空白を打つと `> ` が確定する）。区切りの `/`（D-220）と、ほかの記号の扱い（D-158）は変わらない。全角の「＞」は印として扱わない（E5）。: pass
- ✅ `e2e/test_affix_input.py:354`・`:380`・`:403`・`:430` が receipt で passed。N1（criterion SC3）: `a>b ` と `> `・`chou> ` が打った文字のまま確定。N2（criterion SC3）: `Linux/Nihongo` の `/` 区切り（`Linux` 確定、preedit `/`、Ctrl-J で 日本語）と D-158 の `a<` が従来どおり、既存の `slash_separator` の単体テストと E2E の期待値は diff で不変、E2E 全体 269 passed。E5: 全角 ＞（keysym `0x100FF1E`）は `a` を確定してキーを転送し、ためない。
- **Surface**: Sekka の入力（fcitx5 の入力パネルとアプリへの確定）
- **Check**: Surface contract Walkthrough 3。隔離 fcitx5 で Ctrl-J を押さずに `a>b`＋空白、`>`＋空白、`chou>`＋空白、`Linux/Nihongo` Ctrl-J＋空白、`a<`、`a`＋全角 ＞ を打ち、`CommitString`・`ForwardKey`・preedit を観測する（記録済みの T001 Verify の実行）。
- **Observed**: CommitString が `a>b `・`> `・`chou> `・`Linux` と `日本語 `・`a<`。全角 ＞ では CommitString `a` と ForwardKey、preedit は空。すべて passed。

### SC4 — 普通の変換に混ざらない: `>` を含まない読みの変換では、接頭辞・接尾辞の読み（`>` を含むキー）にしか無い語が、あいまい検索（SymSpell・Jaro-Winkler）の候補を含めて出ない。普通の変換で選んだ語が、`>` を含む読みで学習されない。: pass
- ✅ held-out E7 の名前付きテスト `e2e/test_affix_input.py:452` `test_E7_接辞の読みにしか無い語は普通の変換に出ず学習の読みにマークが入らない` が receipt の 12 passed に含まれ（skip 不可: `SEKKA_E2E_REQUIRE_FULLDICT=1` で `conftest.py:360` が fail にする）、`muke`・`gumi`・`me` の全候補（Ctrl-N で全件、SymSpell・Jaro-Winkler の候補を含む）に 向け・組み・〉＞》≫ が無く、`ano` の 彼の・`me` の 牝 を選んだ後の dump に `>` を含む読みが無く `(かの, 彼の)`・`(めす, 牝)` だけ（C2）。コード: `context.rs` の `lookup_dictionary` で SymSpell の経路2・3・4とローマ字索引のバケットから `is_affix_key` のキーを除き、マスター・ユーザー辞書の区別なく効く。N5（judgment）: 辞書ファイル形式・索引のコード（`dict_format.rs`・`user_dict.rs`・`symspell.rs`・`roman_index.rs`）は wave の diff に無く、既存の `>` 付きの記録は単体テスト `marked_records_in_the_user_dictionary_are_kept_and_used_only_by_marked_conversions` で消えずに `ano>` の変換でだけ使われる。`Ano` の第1候補の 亜→嗚呼 は C2 で受け入れ済み（T001 Log の D-89 の記録）。
- **Surface**: Sekka の入力（fcitx5 の入力パネルとアプリへの確定）
- **Check**: Surface contract Walkthrough 4。隔離 fcitx5（フル辞書、ユーザー辞書付き）で `muke`・`gumi`・`me` を Ctrl-J・Ctrl-J で選び直しに入れ、Ctrl-N で候補を全件歩いて集めてから BackSpace で捨てる。続けて `ano` の 彼の、`me` の 牝 を選んで確定し、終了後に `sekka-dict-tool dump` でユーザー辞書を見る（`e2e/test_affix_input.py:452`、記録済みの T001 Verify の実行）。
- **Observed**: 3語とも候補列に 向け・組み・〉・＞・》・≫ が無い（T001 Log の実測で `muke` 233件・`gumi` 264件・`me` 1922件）。「彼の 」「牝 」が確定し、dump は `(かの, 彼の)`・`(めす, 牝)` の2行で `>` を含む読みは0件。passed。

### SC5 — README: libsekka と fcitx5-sekka の README（日英）に、接頭辞・接尾辞の打ち方（`chou>` Ctrl-J、変換した語の直後の `>teki` Ctrl-J、Ctrl-J を押さなければそのまま確定すること）と、単語登録の中のカーソルキー（←/→/Home/End、テンキーを含む、Delete）が書いてある。: pass
- ✅ HEAD の4本の README を読んだ。`fcitx5-sekka/README.md:53-60`・`fcitx5-sekka/README.en.md:60-69`・`libsekka/README.md:33-40`・`libsekka/README.en.md:37-46` に、`chou>` Ctrl-J（超）、`Nihon` Ctrl-J の後の `>teki` Ctrl-J（的、日本的）、Ctrl-J（変換）を押さなければ `>` を含む入力がそのまま確定すること（`a>b` → a>b）がある。単語登録のカーソルキーは `fcitx5-sekka/README.md:76-80`・`fcitx5-sekka/README.en.md:90-95`・`libsekka/README.md:42-45`・`libsekka/README.en.md:48-52` に ←/→・Home/End（テンキーの同じキーを含む）・Delete（と BackSpace）として書かれ、DOCS-AUDIT #1 の fix-doc（R1）を満たす（憲章 原則 III の独自バインディングの文書化）。各サブツリーの README.md と README.en.md は同じ事項を同じ順で述べ（fcitx5-sekka は全角 ＞・送りあり・Ctrl-R の非対応と「登録していないときはアプリへ渡る」まで、libsekka は完全一致＋生成候補・普通の変換に出ないこと・送りありの非対応まで）、憲章の README.en.md と README.md を同じ内容に保つ規則に合う。E9・N7 は dismissed。
- **Surface**: README（libsekka・fcitx5-sekka の日英）
- **Check**: Surface contract Walkthrough 1・2。sidecar の HEAD f0897848569514785136a511f33c6bd92b19d797 で `libsekka/README.md`・`libsekka/README.en.md`・`fcitx5-sekka/README.md`・`fcitx5-sekka/README.en.md` を開いて読み、`git diff 1d3455d635591aae05e86009d7df83da961e8680 f0897848569514785136a511f33c6bd92b19d797` の README の追加部分を日英で突き合わせた。
- **Observed**: 4本とも接頭辞（`chou>` Ctrl-J → 超）・接尾辞（`Nihon` Ctrl-J → 日本、`>teki` Ctrl-J → 的）・Ctrl-J を押さなければそのまま確定、の段落と、単語登録の ←/→/Home/End（テンキー）・BackSpace・Delete の段落がある。`cho>`・`` `nihon` `` の残りは0件。日英の段落は文ごとに対応している。

### SC6 — project Verify（`tools/tests`・cargo test・`cargo clippy --all-targets -- -D warnings`・`cargo fmt --check`・ctest・`e2e/` の pytest）が、レビュー対象 HEAD ですべて通る。: pass
- ✅ T001 の isolated Verify（receipt `…/T001/manual-2026-11-28T072640+0000/verify.json`、exit_code 0）が PLAN の Project verify と同じ連鎖を含み、`tools/tests` 60 passed、cargo test lib 481 passed（ほかの test binary も ok）、`cargo clippy --offline --all-targets -- -D warnings` と `cargo fmt --check` が `&&` の連鎖で通過、ctest `100% tests passed, 0 tests failed out of 86`、E2E 全体 `269 passed, 1 xfailed`。その製品（fc8b8bf＋T001 patch = ccd32a2）はレビュー対象 HEAD f089784 の製品と同一（間の差分は `.project/build/verify-ledger.jsonl` だけ）。N4（judgment）: `e2e/test_affix_input.py` は `sekka_session_factory`（`e2e/conftest.py` の隔離ハーネス）だけで fcitx5 を起動し、`dbus-run-session`・`.config/fcitx5` の文字列は無い（grep 0件）。E10 は dismissed。

## Fixed since last cycle

- なし（cycle 1）

## Summary for orchestrator

- blocked findings: なし
- repeat offenders: なし
- warnings worth a human eye: T002 の Verify（`cho>` の grep）は C1 で古くなっており HEAD では通らない（PLAN Dependency notes に明記済み、置き換えの確認は T001 の Verify が持つ）。T001 の Log の Verify output tail に要約が無く、要約は receipt の stdout にある。
