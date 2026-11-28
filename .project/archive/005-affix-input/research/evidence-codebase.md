# Evidence — codebase

Repo root: /home/yuta/Documents/sekka-fcitx5
Scanned: 2026-11-28（Audited HEAD c8bcb83d5931cbe0e0d35570ccf06b6ab3a1593b、検証用サイドカーで実施）
Checks run:
- `(cd libsekka && CARGO_TARGET_DIR=<scratchpad>/target cargo test --offline)` → lib 466 passed / 1 ignored、sekka-dict-tool 21、realtime_guide 14、romaji_debt 3、slash_separator 18、uppercase_rescue 1、すべて pass（失敗 0）。
- `cargo build --release --offline --bin sekka-dict-tool --example inspect-candidates`（target は scratchpad）→ 成功。
- `sekka-dict-tool convert <SKK-JISYO.L> --output <scratchpad>/out/master.db` → エラー行 0、見出し 175,789、候補 240,299、romaji index 133,292 行。入力は `/nix/store/4f2hd789…-skk-jisyo-l-0-unstable-2026-04-11/share/skk/SKK-JISYO.L`。`fcitx5-sekka/cmake/FetchSkkJisyo.cmake:32` の `SEKKA_SKKJISYO_SHA256`（c791f578…）と sha256 が一致することを確かめた。
- `inspect-candidates <master.db> ano dura muke gumi nami ara me shoku chou` → 接頭辞・接尾辞だけにある語が tier 1 の候補に出る（下の Finding 2）。
- SKK-JISYO.L（上と同じファイル）を `iconv -f euc-jp` し、`>` を含む見出しを awk で数えた（Finding 1）。
- C++ のビルド・ctest・E2E は走らせていない（`>` の扱いは Rust 側で閉じており、静的に読んで足りた）。

## Map

- **Stack**: Rust の crate `sekka` 0.7.0（edition 2021、`libsekka/Cargo.toml`。依存は sled 0.34・strsim 0.11・serde/serde_json・memmap2 0.9・encoding_rs 0.8。cdylib/staticlib/rlib、cargo-c の capi メタデータあり）。手元の rustc は 1.96.0-nightly。C++20 の fcitx5 アドオン（`fcitx5-sekka/CMakeLists.txt:4,17`。Fcitx5Core 5.1.13 以上、Fcitx5ModuleNotifications、`pkg_check_modules(SEKKA … sekka>=0.1)`）。E2E は pytest（`e2e/` に39ファイル）。開発環境は Nix flake。
- **Entry points**: fcitx5 が `SekkaEngine::keyEvent` → `SekkaState::keyEvent` を呼ぶ（`fcitx5-sekka/src/sekka.cpp:478,77`）→ C ABI `sekka_context_process_key_event` → `route_key`/`dispatch_input`（`libsekka/src/capi.rs:403,298`）→ `SekkaContext`（`libsekka/src/context.rs`）。辞書は `sekka-dict-tool convert`（`libsekka/bin/sekka-dict-tool.rs`）で SKK-JISYO を不変の mmap 形式に変える。
- **Architecture**: libsekka が状態機械（Input / Converting / Selecting、確定表示 = `last_commit`）、ローマ字かな変換（`romaji.rs`）、入力形の分類（`conversion.rs:160 classify_input_shape`）、候補組み立て（`context.rs:1563 build_candidate_list_for`）を持つ。辞書引きは4段（`context.rs:1796 lookup_dictionary`）: 完全一致（tier 0）→ SymSpell 編集距離1（tier 1、かな空間）→ ローマ字空間の Jaro-Winkler（tier 2、閾値 0.94）。ユーザー辞書（sled、`dictionary/user_dict.rs`）は学習（`record_selection`）と単語登録の書き先で、メモリ上に romaji/SymSpell の索引を持つ。fcitx5-sekka は preedit・候補ウィンドウ・通知・設定に写すだけ。
- **Conventions**: 決定は `D-NNN` の番号でコードコメントから引く（例 D-158・D-220）。公開サブツリーのコメントは英語、e2e のテスト名・コメントは日本語。Rust のテストは `#[cfg(test)]` と `libsekka/tests/*.rs`、C++ は GoogleTest（`fcitx5-sekka/test/`）、E2E は `e2e/conftest.py` の隔離ハーネス経由。コミットは Conventional Commits と GSD Path の件名（`T###:`・`plan:`・`build:`・`ship:`）。CI（`.github/workflows/ci.yml`）のジョブは libsekka・fcitx5-sekka・commitlint・tools-tests・e2e。
- **Maturity**: Rust のテストはすべて通る（上記）。v0.7.0 を公開済み。単語登録（Ctrl-R、入れ子あり）、登録中のカーソル移動（M004）、`/` 区切り（D-219〜D-222）、リアルタイムガイド、大文字の救済、記号・数字の分岐、学習の永続化がある。接頭辞・接尾辞（`>`）を扱うコードはどこにもない（Finding 3）。
- **Recent activity**: 直近の4つの milestone（M001〜M004、PR #1〜#4）は二重大文字と後始末、0.7.0 の準備、CI と安定化、登録中のカーソルだった。2026-11 のコミットの大半は `.project/` の変更。製品コードの変更は `libsekka/src` の4ファイル（M004 の T001 が `context.rs`・`capi.rs` など）。

## Finding: SKK-JISYO.L に `>` 付きの見出しが約1,190あり、変換で入力に使う辞書へ全部入っている

- **Claim**: ピン留めした SKK-JISYO.L には、末尾が `>` の接頭辞の見出しが 436（例 `ちょう> /超/長…/`・`お> /御/牡/`・`ご>`・`あの> /彼の/`）、先頭が `>` の接尾辞の見出しが 756 ある。接尾辞のうち 332 は送りあり（末尾が ASCII 英字。例 `>わすr /忘/`・`>わたs`・`>ようn /様/`）で、424 は送りなし（例 `>てき /的/`・`>さん /産/山/酸/`）。両端が `>` のものは `>>`（≫）の1つ。ほかに `>` だけの見出し `> /〉/＞/→/⇒/》/` もある。`parse_skk_line` は最初の空白の前をそのまま見出しにするので（`libsekka/bin/sekka-dict-tool.rs:151-152`）、これらは `>` を含んだまま master 辞書のキー表に入る。
- **Source**: SKK-JISYO.L を `iconv -f euc-jp -t utf-8 | grep -v '^;' | awk '{k=$1} k ~ />/ {…}'` で数えた結果（prefix 436、suffix 756、suffix-okuri 332、both 1）。`sekka-dict-tool.rs:136-193,300-318`。
- **Confidence**: high
- **Why it matters here**: brief にある「接頭辞 ~431・接尾辞 ~422」は、このピン留め版の数と違う（接尾辞の送りなし 424 は近い）。辞書を作り直さなくても、`>` 付きの見出しは master 辞書の中にもう引ける形である。`Dictionary::lookup("ちょう>")` は今でも完全一致で引ける（キー表のバイト順二分探索、`dict_format.rs:737-756`）。

## Finding: 接頭辞・接尾辞の候補が、ふつうの変換の SymSpell 段（tier 1）に今も混ざっている

- **Claim**: `write_dict` は SymSpell の索引からどのキーも除かない（`libsekka/src/dictionary/dict_format.rs:284-286` に "prefix/suffix keys … all go in" とある）。`delete_variants` は1文字ずつ落とす（`symspell.rs:25-37`）ので、`あの>` から `>` を落とした変形は `あの` になる。`lookup_dictionary` の経路3（`context.rs:1874-1890`）では、入力のかな `あの` がそのまま `あの>` のバケットに当たり、`levenshtein("あの","あの>") = 1` なので採られる。接尾辞の `>てき` も同じで、`てき` から届く。実測では `ano` → 彼の（277番目、tier 1）、`dura` → 面（55番目、`>づら` 由来）、`muke` → 向け、`gumi` → 組み、`nami` → 並み、`ara` → 現、`me` → 牝（1689番目）、`shoku` → 続。どれも接頭辞・接尾辞の見出しにしかない語で、tier 1・score 1.0 で候補に出る。送りなしの接頭辞・接尾辞は `>` を除いた読みから距離1なので、すべて同じ形で届くはずだ（推論。全件は測っていない）。
- **Source**: `inspect-candidates <master.db> ano dura muke gumi nami ara me shoku`（列は index・tier・score・last_selected）。`context.rs:1796-1963`。`SYMSPELL_TIER_SCORE = 1.0`（`context.rs:33`）。
- **Confidence**: high（列挙した8入力は実測。全件に届くというのは推論で medium）
- **Why it matters here**: 「`>` のキーは今は眠っている」と考えると誤る。M005 で接頭辞・接尾辞を正式に扱うなら、ふつうの変換から外すのか、残すのかを決めないといけない。外せば今の候補リストが変わる（D-89 の候補の変化を記録する運用、`examples/inspect-candidates.rs` の冒頭のコメント）。ここで選んだ候補は `learn_pair = ("あの>", "彼の")` で学習される（`candidate.rs:195`、`context.rs:677-697`）ので、ユーザー辞書にはもう `>` 付きの読みが書かれうる。

## Finding: ローマ字空間の索引では、接頭辞は索引に入り、接尾辞は事実上当たらない

- **Claim**: `kana_to_hepburn` は知らない文字をそのまま通す（`kana_romaji.rs:262-265`）ので、`ちょう>` は `chou>`、`>てき` は `>teki` になる。`is_roman_index_eligible`（`dict_format.rs:241-249`）とユーザー辞書の `MemoryRomanIndex::insert`（`roman_index.rs:130-145`）が除くのは、末尾が ASCII 英字の見出しだけだ。だから `>` で終わる接頭辞は索引に入り、`ch` などの先頭部分のバケットに並ぶ。tier 2（Jaro-Winkler、閾値 0.94）の対象になる。`>` で始まる接尾辞は `>` で始まるバケットにしか入らない。ローマ字の入力の頭が `>` になることはない（`>` は `is_romaji_char` ではない）ので、この経路では当たらない。送りありの接尾辞（`>わすr`）は末尾が英字なので、索引に入らない。
- **Source**: `kana_romaji.rs:207-267`、`dict_format.rs:241-249,301-304`、`roman_index.rs:130-145`、`fuzzy.rs:83-107`、`capi.rs:72-88`。
- **Confidence**: high（コードを読んだ結果。tier 2 に接頭辞が出る実例は分けて測っていない。多くは tier 1 で先にまとめられる、`merge_candidate`）
- **Why it matters here**: 接頭辞・接尾辞をふつうの変換から外すなら、索引は2つ（SymSpell と romaji）、辞書は2種類（master の `write_dict`、ユーザー辞書の `insert`）の両方で扱いをそろえる必要がある。片方だけ直すと漏れが残る。

## Finding: `>` キーは D-158 でそのまま確定され、接頭辞・接尾辞を扱うコードは無い

- **Claim**: `>`（keysym 0x3E）は `is_romaji_char` に無い（`capi.rs:72-88`）。`dispatch_input` で D-12 のフラッシュの後に `is_printable_ascii` の分岐に入り、`commit_with_trailing_char` が「この打鍵で確定するもの（ローマ字のバッファ、または確定表示の語）」の後ろに `>` を付けて1回で確定する（`capi.rs:350-356`、`context.rs:553-561`）。確定するものが無ければ、キーは消費されずにアプリへ行く。登録中は `push_registration_draft`（`context.rs:1073-1083`、`capi.rs:602`）で草稿にそのまま入る。`romaji.rs` に `>` を出す規則は無い。`classify_input_shape` に `>` 用の分岐も無い。`libsekka/src`・`fcitx5-sekka/src`・`e2e/` を `'>'`・`0x3E`・接頭・接尾・prefix/suffix で grep しても、接頭辞・接尾辞の機能は見つからない。`>` を直接打つ E2E や単体テストも無い（`test_printable_key_commit.py` が使うのは `+` と `(`）。
- **Source**: 上のファイル・行と grep の結果。
- **Confidence**: high
- **Why it matters here**: `>` に意味を持たせると D-158 に例外が1つ増える。`>` を文字として打つ手段（今は「ローマ字の後ろに `>` を付けて確定」と「空のときはアプリへ素通し」の2通り）を、どう残すかを決めないといけない。

## Finding: `/` 区切り（D-219〜D-222）は「記号をバッファの頭に保持する」いちばん近い前例

- **Claim**: バッファが空でないときに `/` を打つと `commit_and_hold_slash` が働く。今のバッファは変換せずにそのまま確定し、`/` をバッファの頭に置く。フラグは持たない（`context.rs:520-532`、`capi.rs:334-337`）。バッファが空なら D-158 に落ちる（SLASH-04）。Ctrl-J（`convert_and_stage`、`context.rs:1429-1462`）は頭の `/` をちょうど1つ外してから候補を作るので、候補・登録の読み・学習には `/` が入らない（D-221）。`/` だけなら何もしないで消費する（D-221a）。外した `/` は `raw_romaji` にだけ戻すので、BackSpace で元に戻る（D-222、`context.rs:1471-1490`）。ガイドも頭の `/` を除いて引く（`context.rs:1203`）。テストは `libsekka/tests/slash_separator.rs`（18件）と `e2e/test_slash_separator.py`。
- **Source**: 上のファイル・行。
- **Confidence**: high
- **Why it matters here**: 接尾辞を「前の語の後ろで `>` を打ち、続けて読みを打つ」形にするなら、`/` と同じ「頭に記号を保持する」方法がそのまま使える。違いもある。`/` は左側を確定して切り離すだけだが、接尾辞は左側（確定表示の語）とつなげたいのかもしれない。また `/` の判定は D-12 のフラッシュの後にあるので、確定表示の語は `/` を打った時点で確定・学習される。

## Finding: 単語登録は `>` 付きの読みを拒み、学習はユーザー辞書のその読みに書かれる

- **Claim**: `is_registrable_reading` は、空の読みと ASCII を1文字でも含む読みを拒む（`context.rs:325-327`）。`>` は ASCII なので、`ちょう>` や `>てき` の読みでは Ctrl-R が拒まれる（`begin_registration`、`context.rs:751-770`）。ただ、今は打った `>` が読みに入る経路そのものが無い。登録の読みは `last_commit.reading` で、送りなしの `CaseBased`/`HiraganaConvertible` のときだけ `full_kana` になる（`context.rs:1563-1597`）。学習の書き込み口は2つ。`flush_last_commit` → `record_selection(learn_pair.0, learn_pair.1)`（`context.rs:677-697`）と、`finish_registration` → `record_selection(reading, word)`（`context.rs:833-873`）。キーは読みの文字列そのままだ（sled のキー、`user_dict.rs:464-484`）。学習のキーになる `learn_pair.0` は、候補が出てきた辞書の見出し（`build_candidates`、`candidate.rs:178-199`）で、打った読みではない。だから tier 1 で出た 彼の を選ぶと `あの>` に記録される。`record_selection` は romaji と SymSpell の索引にもその読みを足す（`user_dict.rs:391-396`）。
- **Source**: 上のファイル・行。
- **Confidence**: high
- **Why it matters here**: 接頭辞・接尾辞を登録できるようにするなら、D-169 の「ASCII を含む読みは拒む」を緩めることになる。これは送りありの見出し（`かk`）との衝突を避けるための規則だ。学習のキーに `>` 付きの見出しが使われることは前提にしてよい。学習したものの並べ替えは読みごとなので、`あの>` と `あの` の学習は別々に扱われる。

## Finding: 送りありの変換はあいまい検索をしない。送りありの接尾辞の前例は「完全一致キー = 語幹のかな + 送りの最初の子音」

- **Claim**: 送りありのときは、完全一致のキーを `stem_kana + okuri_key_suffix(okuri_romaji)` で作り、あいまい検索はしない（D-74、`context.rs:1806-1828`）。`>わすr` のような送りありの接尾辞を引くには、同じ組み立ての頭に `>` を足せばよい（推論）。SymSpell では `>わすr` は送りなしの入力から距離2なので当たらない（Finding 2 の実測にも出ていない）。
- **Source**: `context.rs:59,1796-1828`。
- **Confidence**: medium（送りありの接尾辞の組み立ては推論）
- **Why it matters here**: 接尾辞の送りあり（332件）を範囲に入れるかで、送りの記法（大文字の規則、D-22）と接尾辞の記法を組み合わせる規則が要るかが決まる。

## Finding: 注釈は辞書に入っているが、どこにも出ていない

- **Claim**: `DictEntry.annotation` は変換時に取り出される（`sekka-dict-tool.rs:165-176`）。しかし `Candidate` に注釈の欄は無く（`candidate.rs:178-199`）、`fcitx5-sekka/src` にも annotation を使う箇所は無い。`ちょう> /超/長;長時間,長プラ,長音階/` の注釈は使われていない。
- **Source**: grep で `annotation` が `fcitx5-sekka/src` と `candidate.rs` に0件だった。
- **Confidence**: high
- **Why it matters here**: 接頭辞・接尾辞の候補を見分けるために注釈を出す案は、今のデータの流れでは新しい機能になる。

## Apparent intent

- 推論: SKK の辞書の資産（`>` の記法）を、Sekka のモードレス操作（大文字の規則、`/` 区切り、確定表示と選び直し）に合う形で使えるようにしようとしている。根拠は brief の M005 の目標、D-219〜D-222 の `/` 区切りの作り方、ユーザーのメモ「モードレス優先」（設定のトグルはモードを1つ作る扱い）。
- 推論: 今の SymSpell 段に出ている接頭辞・接尾辞の語（彼の・面・向け など）は、意図した機能ではなく、D-94「すべてのキーを索引に入れる」の副作用に見える。根拠は `dict_format.rs:284-286` のコメントが prefix/suffix keys に触れていること。除外の議論の跡はコードに無い。

## Open questions for define

- `>` を打ったときの操作をどうするか。(a) バッファが空でないとき、`/` と同じように頭に保持して接尾辞の読みの始まりとする。(b) 読みの後ろに付けて接頭辞の印とする（`chou>` で Ctrl-J）。(c) 両方。`>` という文字そのものを打ちたいとき（今の D-158 での「前のものの後ろに付けて確定」「空ならアプリへ素通し」）は、どの打鍵で残すか。
- 接頭辞と語を1回の変換でまとめるか（`chou>` + `kousoku` → 超高速 を1回の Ctrl-J で）。それとも、接頭辞を確定表示にしてから次の語を別に変換するか。まとめるなら、候補は接頭辞の候補と語の候補の組み合わせになる。その並べ方・学習のキー・BackSpace（D-160）で戻る範囲は。
- 確定表示の語の後ろに接尾辞を続けるとき（例 `kagaku` Ctrl-J → 科学、続けて `>teki` Ctrl-J → 的）、確定表示の語はいつ確定・学習するか。今の D-12 は、Ctrl-J と BackSpace 以外のキーで必ず確定する。左の語と接尾辞を1つの単位として選び直せるようにするか。
- 送りありの接尾辞（332件、`>わすr`→忘 など。例 `>wasuRe` → 忘れ）を範囲に入れるか。入れるなら、大文字の送りの規則とどう組み合わせるか。
- 今の SymSpell 段（tier 1）に出ている接頭辞・接尾辞の語（`ano`→彼の、`dura`→面 など）を、ふつうの変換から外すか、残すか。外すなら、romaji 索引の接頭辞（`chou>`）とユーザー辞書の索引も外すか。ユーザー辞書にもう学習された `>` 付きの読みはどうするか（移行するか、そのままにするか）。
- 単語登録（Ctrl-R）を接頭辞・接尾辞の読みでも許すか（今は D-169 の ASCII 拒否で `>` 付きは拒まれる）。許すなら、登録の読みの形（`ちょう>` / `>てき`）とポップアップに出すラベルは。
- ガイド（リアルタイムガイド）に、接頭辞・接尾辞の入力中に何を出すか。
- 公開 README・操作の文書で `>` の意味をどう説明するか。D-158 の記述（`>` を含む「記号キーは確定」）との整合は。

## Blocked areas

- 本家 kiyoka/sekka の `>` の扱い — 手元に本家のソース（`sekka-jisyo.el` など）が無かった。ネットワークでの取得は brief の範囲外なので調べていない。
- `.project/archive/` — brief の除外対象。リポジトリのガードがアーカイブへのコマンドを止めたので、読んでいない。
- C++ の ctest と E2E — 走らせていない（`>` の扱いは Rust 側で静的に確かめられたため）。fcitx5 側の `>` の経路は、`sekka.cpp` がキーを libsekka に渡すところまでをコードで確かめた。
