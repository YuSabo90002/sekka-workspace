# Archive — 005-affix-input

Milestone: affix-input
Shipped: 2026-11-28
Final verdict: all criteria met; project verify passed
Waves: 1  Tasks: 2 done / 2 total  Review cycles used: 1
Carried forward: none

## Success criteria at ship

| Criterion | Verdict | Evidence |
|-----------|---------|----------|
| 接頭辞: Sekka を有効にした入力（隔離した fcitx5 の E2E）で、`chou>` を打って Ctrl-J を押すと、読み `ちょう>` の候補（第1候補「超」）が表示される。続けて次の語のローマ字を打つと「超」が確定する（学習は `ちょう>` の読みで記録される）。Ctrl-J をくり返すと `ちょう>` の候補を順に替える（E6）。`n` の直後の `>`（`kan>`）は「かん>」として引く（E2）。バッファが `>` だけのときの Ctrl-J は読み `>` を引く（E1）。接頭辞を変換した直後の BackSpace は、普通の語と同じく D-160 のとおり元のローマ字 `chou>` に戻して最後の1文字を消し、`chou` になる（E8）。真ん中に `>` がある読み（`chou>kousoku`）は、バッファ全体を1つの読み（`ちょう>こうそく`）として引き、辞書に無ければ知らない語と同じく D-05 の生成候補（ひらがな・カタカナ・ローマ字のまま）を出す。`>` を含む読みにはあいまい検索（SymSpell・Jaro-Winkler）をかけない。 | met | .project/review/wave-1.cycle1.md — SC1; evidence: `e2e/test_affix_input.py:168`・`:214`・`:232`・`:248`・`:264`・`:288` が receipt で passed（12 passed）。E1（`>` Ctrl-J → 〉、`:248`）・E2（`kan>` → 読み かん>、`:232`）・E6（Ctrl-J のくり返しで 超 → 長、`:214`）・E8（BackSpace で `chou`、`:264`、C2 のとおり）を確認。学習の読み `ちょう>` は `:207` の dump で確認。`>` を含む読みにあいまい検索をかけないことは `:193`・`:301` の候補列の完全一致（完全一致＋生成候補だけ）と `context.rs` の `build_affix_candidates` で確認。N3（judgment）: `fcitx5-sekka/src/sekka.h` は wave の範囲で不変、`extern "C"` 関数の型・意味の変更なし（`capi.rs` の diff）。 |
| 接尾辞: 変換した語が表示されているとき（`Nihon` Ctrl-J で「日本」）に `>` を打つと、その語が確定して学習され（E4）、`>` がバッファにたまる。続けて `teki` を打って Ctrl-J を押すと、読み `>てき` の候補（第1候補「的」）が表示される。何も無いところで打った `>` も、アプリに渡さずバッファにためる（E3）。 | met | .project/review/wave-1.cycle1.md — SC2; evidence: `e2e/test_affix_input.py:312`・`:354` が receipt で passed。E4（`>` の時点で「日本」が CommitString に出て、dump に `(にほん, 日本)`、D-12 の単一フラッシュの後に `>` をためる `capi.rs` `dispatch_input`）・E3（何も無いところの `>` は handled、ForwardKey・CommitString 無し、preedit `>`）を確認。例の打鍵は C2 の `Nihon`。N6 は dismissed。 |
| Ctrl-J を押さないとき: `>` を含む入力は、今と同じ文字のまま確定する（例: `a>b` に続けて空白を打つと `a>b ` が確定する、`>` に続けて空白を打つと `> ` が確定する）。区切りの `/`（D-220）と、ほかの記号の扱い（D-158）は変わらない。全角の「＞」は印として扱わない（E5）。 | met | .project/review/wave-1.cycle1.md — SC3; evidence: `e2e/test_affix_input.py:354`・`:380`・`:403`・`:430` が receipt で passed。N1（criterion SC3）: `a>b ` と `> `・`chou> ` が打った文字のまま確定。N2（criterion SC3）: `Linux/Nihongo` の `/` 区切り（`Linux` 確定、preedit `/`、Ctrl-J で 日本語）と D-158 の `a<` が従来どおり、既存の `slash_separator` の単体テストと E2E の期待値は diff で不変、E2E 全体 269 passed。E5: 全角 ＞（keysym `0x100FF1E`）は `a` を確定してキーを転送し、ためない。 |
| 普通の変換に混ざらない: `>` を含まない読みの変換では、接頭辞・接尾辞の読み（`>` を含むキー）にしか無い語が、あいまい検索（SymSpell・Jaro-Winkler）の候補を含めて出ない。普通の変換で選んだ語が、`>` を含む読みで学習されない。 | met | .project/review/wave-1.cycle1.md — SC4; evidence: held-out E7 の名前付きテスト `e2e/test_affix_input.py:452` `test_E7_接辞の読みにしか無い語は普通の変換に出ず学習の読みにマークが入らない` が receipt の 12 passed に含まれ（skip 不可: `SEKKA_E2E_REQUIRE_FULLDICT=1` で `conftest.py:360` が fail にする）、`muke`・`gumi`・`me` の全候補（Ctrl-N で全件、SymSpell・Jaro-Winkler の候補を含む）に 向け・組み・〉＞》≫ が無く、`ano` の 彼の・`me` の 牝 を選んだ後の dump に `>` を含む読みが無く `(かの, 彼の)`・`(めす, 牝)` だけ（C2）。コード: `context.rs` の `lookup_dictionary` で SymSpell の経路2・3・4とローマ字索引のバケットから `is_affix_key` のキーを除き、マスター・ユーザー辞書の区別なく効く。N5（judgment）: 辞書ファイル形式・索引のコード（`dict_format.rs`・`user_dict.rs`・`symspell.rs`・`roman_index.rs`）は wave の diff に無く、既存の `>` 付きの記録は単体テスト `marked_records_in_the_user_dictionary_are_kept_and_used_only_by_marked_conversions` で消えずに `ano>` の変換でだけ使われる。`Ano` の第1候補の 亜→嗚呼 は C2 で受け入れ済み（T001 Log の D-89 の記録）。 |
| README: libsekka と fcitx5-sekka の README（日英）に、接頭辞・接尾辞の打ち方（`chou>` Ctrl-J、変換した語の直後の `>teki` Ctrl-J、Ctrl-J を押さなければそのまま確定すること）と、単語登録の中のカーソルキー（←/→/Home/End、テンキーを含む、Delete）が書いてある。 | met | .project/review/wave-1.cycle1.md — SC5; evidence: HEAD の4本の README を読んだ。`fcitx5-sekka/README.md:53-60`・`fcitx5-sekka/README.en.md:60-69`・`libsekka/README.md:33-40`・`libsekka/README.en.md:37-46` に、`chou>` Ctrl-J（超）、`Nihon` Ctrl-J の後の `>teki` Ctrl-J（的、日本的）、Ctrl-J（変換）を押さなければ `>` を含む入力がそのまま確定すること（`a>b` → a>b）がある。単語登録のカーソルキーは `fcitx5-sekka/README.md:76-80`・`fcitx5-sekka/README.en.md:90-95`・`libsekka/README.md:42-45`・`libsekka/README.en.md:48-52` に ←/→・Home/End（テンキーの同じキーを含む）・Delete（と BackSpace）として書かれ、DOCS-AUDIT #1 の fix-doc（R1）を満たす（憲章 原則 III の独自バインディングの文書化）。各サブツリーの README.md と README.en.md は同じ事項を同じ順で述べ（fcitx5-sekka は全角 ＞・送りあり・Ctrl-R の非対応と「登録していないときはアプリへ渡る」まで、libsekka は完全一致＋生成候補・普通の変換に出ないこと・送りありの非対応まで）、憲章の README.en.md と README.md を同じ内容に保つ規則に合う。E9・N7 は dismissed。 |
| project Verify（`tools/tests`・cargo test・`cargo clippy --all-targets -- -D warnings`・`cargo fmt --check`・ctest・`e2e/` の pytest）が、レビュー対象 HEAD ですべて通る。 | met | .project/review/wave-1.cycle1.md — SC6 |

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
- tasks/T001-affix-input.md
- tasks/T002-readme-affix.md

## Notes

- none
