---
id: T001
title: 接頭辞・接尾辞を `>` で入力できるようにし、その項目が普通の変換に混ざる不具合を止め、README の例を直す
wave: 1
deps: [T002]
status: done
agent: build_T001
base: fc8b8bf4555513acafa8efff8fcb794a3dd60f04
worktree: null
task_branch: null
files:
  - libsekka/src/capi.rs
  - libsekka/src/context.rs
  - libsekka/src/candidate.rs
  - libsekka/src/symspell.rs
  - libsekka/src/roman_index.rs
  - libsekka/src/fuzzy.rs
  - libsekka/src/dictionary/dict_format.rs
  - libsekka/src/dictionary/user_dict.rs
  - e2e/test_affix_input.py
  - libsekka/README.md
  - libsekka/README.en.md
  - fcitx5-sekka/README.md
  - fcitx5-sekka/README.en.md
---

# T001 — 接頭辞・接尾辞を `>` で入力できるようにし、その項目が普通の変換に混ざる不具合を止め、README の例を直す

## Context

固定しているフル辞書（SKK-JISYO.L）には接頭辞 436 件（`ちょう> /超/`）と接尾辞 756 件（`>てき /的/`、うち送りあり 332 件）があり、辞書ツールは `>` を含む読みをそのまま保存して完全一致で引ける。今の `>` は `is_romaji_char`（`libsekka/src/capi.rs:72-88`）に無く、D-158 で確定の後ろに付けて出され（`capi.rs:350-356`、`context.rs:553-561`）、確定するものが無ければアプリへ素通しになる。一方、SymSpell はすべてのキーを索引に入れる（`dict_format.rs:284-286`、ユーザー辞書は `user_dict.rs:203-214`）ので、`あの>` の削除変形 `あの` が `lookup_dictionary` の経路3（`context.rs:1874-1890`）で当たり、`ano`→彼の、`muke`→向け、`me`→牝、`gumi`→組み などが tier 1 に出て、選ぶと `("あの>", "彼の")` で学習される（`candidate.rs:195`）。このうち 彼の・牝 は `>` の無い見出し（`かの`・`めす`・`ひん`）にもあり、混入を直しても普通のあいまい検索で正しく出る。`>` を含む読みにしか無い語は 向け・組み・並み・続・`me` の 〉＞》≫ など（INTENT C2）。ローマ字の索引は末尾が英字の見出しだけを除くので（`dict_format.rs:241-249`、`roman_index.rs:130-145`）、接頭辞（`chou>`）は Jaro-Winkler の対象にもなる。いちばん近い前例は区切りの `/`（D-219〜D-222、`context.rs:520-532`・`:1429-1462`、`capi.rs:334-337`）。ユーザーの裁定 M1〜M9・E1〜E8・N1〜N5（INTENT）がこの task の契約で、SKK の `>` の流儀にそろえる（本家 Sekka には仕組みが無い）。INTENT の Corrections C1（ユーザーの裁定「Q1: (a)」）で、例の打鍵は `chou>` に直った（Sekka のローマ字表では `cho` は「ちょ」で、辞書の `ちょう>` に届かない）。T002（着地済み、`b5318b0`）が README 4本に書いた例は `cho>` のままなので、この task が `chou>` に直す（SC5）。INTENT の Corrections C2（ユーザーの裁定「Q2: (a)」）で、E7 の例（`>` を含む読みにしか無い語に替え、彼の・牝 は学習の読みを確かめる）、SC2 の打鍵（`nihon` → `Nihon`。小文字で始めると「にほん」が先に出る）、E8 の BackSpace の結果（D-160 のとおり `chou`）が直った。T002 の README の接尾辞の例 `nihon` も、この task が `Nihon` に直す。

前回の dispatch（C2 の前）の作業中の差分（libsekka/src/capi.rs・libsekka/src/context.rs、`>` のため方・Ctrl-J の引き方・`lookup_dictionary` の `is_affix_key` による混入の修正・単体テスト15本）が `/tmp/claude-1000/-home-yuta-Documents-sekka-fcitx5/e0534791-dd14-4caa-b0eb-3a1aba6c0a53/scratchpad/T001-libsekka-wip.patch`（sha256 509cc75f…）にある。C2 は挙動の決め方を変えていないので、これを base に当てて（`git apply`）から続けてよい。当てたものも、この task の契約どおりかを確かめ直す（例: E8 の単体テストの期待が `chou` になっているか）。

## Approach

- `>`（keysym `0x3E`、修飾なし。Shift は keysym に反映済み）を、ローマ字のバッファにためる文字として扱う。何も無いところ（E3、アプリに渡さない）・ローマ字の後ろ・変換した語の表示中のどこで打ってもためる。表示中の語は D-12 の1回のフラッシュで確定・学習してからためる（E4）。判定は D-12 のフラッシュの後、BackSpace の判定より後に置く。`/` の経路（D-220）と、ほかの記号の D-158 の経路は変えない（N2）。登録中（`handle_registration_key`）の `>` の扱いは変えない（`push_registration_draft` のまま、Ctrl-R での登録は範囲外）。全角の「＞」は対象にしない（E5）。
- バッファの `>` は、ローマ字からかなへの変換でそのまま残す。`n` の直後の `>` は、今の記号の前と同じく `n` を「ん」にする（`kan>` → 「かん>」、E2）。Ctrl-J を押さずに確定するとき（次の記号・空白・確定の経路）は、今と同じ文字（打ったローマ字と `>`）がそのまま確定する（SC3・N1）。今のバッファの「そのまま確定」の経路の出力が、`>` がためられた後も今の D-158 の出力と同じ文字列になることを単体テストで確かめる。
- Ctrl-J: 読みに `>` を含むときは、バッファ全体（かなと `>`）をそのまま1つの読みとして引く（`chou>` → `ちょう>`、`>teki` → `>てき`、`>` → `>`（E1）、`chou>kousoku` → `ちょう>こうそく`）。完全一致の辞書引き（マスター・ユーザー辞書）と D-05 の生成候補（ひらがな・カタカナ・ローマ字のまま）だけを出し、SymSpell・Jaro-Winkler はかけない（M9）。候補のくり返し（E6）・BackSpace（E8、D-160 のとおり元のローマ字 `chou>` に戻して最後の1文字を消し、`chou` になる）・学習（`ちょう>` の読み）は、普通の変換と同じ仕組みを使う。接頭辞と後ろの語を1回でつなぐことはしない（Scope: out）。
- 混入の修正（SC4・E7）: `>` を含まない読みの変換では、`>` を含むキーから来た候補を、SymSpell（経路3）・Jaro-Winkler（ローマ字の索引）・ほかのどの経路でも採らない。辞書ファイルの形式と索引の作り方は変えず、検索の側で除く（既存の `master-dict.db` とユーザー辞書をそのまま使えること、N5）。マスター辞書とユーザー辞書の両方の経路をそろえる（片方だけ直すと漏れが残る）。既存のユーザー辞書の `>` 付きの記録は消さない・書き換えない（N5）。結果として、普通の変換で選んだ語が `>` を含む読みで学習されることは無くなる。候補リストの変化は D-89 の運用（`libsekka/examples/inspect-candidates.rs` の冒頭のコメント）に従って Log に記録する。
- 単体テスト（Rust、`context.rs`・`capi.rs` などの `#[cfg(test)]`）: `>` のため方（空・ローマ字の後ろ・表示中の語の後ろ）、Ctrl-J の引き方、生成候補、BackSpace、Ctrl-J を押さないときの確定の文字列、混入の修正（`>` を含むキーにしか無い語が普通の変換に出ないこと、学習のキー）。C ABI の既存の関数の型は変えない（N3、`fcitx5-sekka/src/sekka.h` は files に無い。新しい関数が要るなら blocked で返す）。
- E2E: 新しいファイル `e2e/test_affix_input.py` に、隔離 fcitx5（`e2e/conftest.py` の `sekka_session_factory` と、フル辞書のフィクスチャ `fulldict_db` 系）で SC1〜SC4・E1〜E8・N1・N2 を確かめるテストを置く。E7 の held-out テストは名前を付けて同じファイルに置き（C2）、フル辞書で `muke`・`gumi`・`me` を変換したとき、`>` を含む読みにしか無い語（向け・組み・〉＞》≫）が候補に出ないこと、`ano` の 彼の・`me` の 牝 を選んで確定したときの学習の読みが `かの`・`めす`（`>` を含まない）であること、普通の変換をした後のユーザー辞書に `>` を含む読みが1つも無いこと（ユーザー辞書のダンプ、既存の `e2e/test_word_registration.py` の `_ダンプする` の方法を参考に）を確かめる。フル辞書が無いときに黙って skip しない（`SEKKA_E2E_REQUIRE_FULLDICT=1` の下で通る）。テスト名・コメントは日本語。
- README（SC5、C1・C2）: T002 が書いた4本の README（`libsekka/README.md`・`libsekka/README.en.md`・`fcitx5-sekka/README.md`・`fcitx5-sekka/README.en.md`）の接頭辞の例 `cho>` を `chou>` に直し（「ちょう>」になる打ち方）、接尾辞の例の `nihon` を `Nihon` に直す（C2）。ほかの記述（接尾辞・Ctrl-J を押さないとき・登録中のカーソルキー・できないこと）は、実装の結果と食い違うときだけ直す。日英をそろえる。
- 検証の安全（N4）: E2E は `e2e/conftest.py` の隔離ハーネスだけを通す。`dbus-run-session` を使わない、`~/.config/fcitx5` に書かない。
- 既存のテストの期待値は変えない。ただし混入の修正で候補の並びが変わる既存のテストがあれば、変更の理由（SC4）を Log に書き、テストの意図（その入力で出るべき語）を弱めない。コメントは英語（公開サブツリー）。

## Interface contract

- None

## Intent coverage

- SC1
- SC2
- SC3
- SC4
- SC5
- SC6

## Acceptance criteria

1. SC1: 隔離 fcitx5 の E2E（`e2e/test_affix_input.py`、フル辞書）で、`chou>` Ctrl-J の第1候補が「超」（読み `ちょう>` の候補）になり、続けて次の語のローマ字を打つと「超」が確定する。Ctrl-J のくり返しで `ちょう>` の候補が替わる（E6）。`kan>` は「かん>」として引く（E2）。`>` だけの Ctrl-J は読み `>` を引く（E1）。変換直後の BackSpace で、D-160 のとおり `chou` になる（元のローマ字 `chou>` に戻して最後の1文字を消す、E8・C2）。`chou>kousoku` はバッファ全体を1つの読みとして引き、辞書に無ければ D-05 の生成候補を出す。`>` を含む読みにあいまい検索をかけない。
2. SC2: `Nihon` Ctrl-J で「日本」が表示中に `>` を打つと「日本」が確定して学習され（E4）、続く `teki` Ctrl-J の第1候補が「的」（読み `>てき`）になる。何も無いところの `>` はアプリに渡らずバッファにたまる（E3）。
3. SC3: Ctrl-J を押さないとき、`a>b` に続けて空白を打つと `a>b ` が、`>` に続けて空白を打つと `> ` が確定する（今と同じ、N1）。`/` の区切り（D-220）と、ほかの記号（D-158）の既存の単体テストと E2E の期待値は変わらない（N2）。全角の「＞」は印として扱わない（E5）。
4. SC4・E7 held-out（C2）: `e2e/test_affix_input.py` の名前を付けたテストが、フル辞書で `muke`・`gumi`・`me` を変換したとき、`>` を含む読みにしか無い語（向け・組み・〉＞》≫）が SymSpell・Jaro-Winkler を含めて候補に出ないこと、`ano` の 彼の・`me` の 牝 を選んで確定したときの学習の読みが `かの`・`めす` であること、普通の変換をした後のユーザー辞書に `>` を含む読みが無いことを確かめ、passed になる。マスター辞書とユーザー辞書の両方の経路で除かれる。既存の辞書ファイルの形式は変わらず、既存のユーザー辞書の記録は消えない（N5）。
5. N3: 既存の C ABI 関数の型は変わらない（`fcitx5-sekka/src/sekka.h` は変わらない）。
6. SC5（C1・C2）: 4本の README の接頭辞の例が `chou>`（変換キーで「超」）になり、`cho>` を接頭辞の例として書いていない。接尾辞の例が `Nihon`（変換キーで「日本」）の後の `>teki` になり、`nihon` を例として書いていない。日本語版と英語版がそろっている。
7. SC6: project Verify（PLAN.md の Project verify）が、この task の base と差分の上で exit 0 で通る。

## Verify

```bash
test -f e2e/test_affix_input.py && grep -qF 'chou>' libsekka/README.md && grep -qF 'chou>' libsekka/README.en.md && grep -qF 'chou>' fcitx5-sekka/README.md && grep -qF 'chou>' fcitx5-sekka/README.en.md && grep -qF '`Nihon`' libsekka/README.md && grep -qF '`Nihon`' libsekka/README.en.md && grep -qF '`Nihon`' fcitx5-sekka/README.md && grep -qF '`Nihon`' fcitx5-sekka/README.en.md && ! grep -nF '`nihon`' libsekka/README.md libsekka/README.en.md fcitx5-sekka/README.md fcitx5-sekka/README.en.md && ! grep -nE 'pytest\.mark\.(skip|xfail)|pytest\.(skip|xfail)\(' e2e/test_affix_input.py && export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider -rs --basetemp=/tmp/sekka-e2e-T001-affix test_affix_input.py) && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-T001-full)
```

Heavy: yes

## Log

- 2026-11-28 — created by orchestrator (quick lane)
- 2026-11-28 — coder（build_T001）preflight で停止。製品コードは未変更。根拠: Sekka のローマ字表では `cho` は「ちょ」（`libsekka/src/romaji.rs:418` の `rule!("cho", "ちょ")`、単体テスト `romaji.rs:845` の `assert_eq!(convert("cho"), "ちょ")`）なので、`cho>` をそのまま読みにすると `ちょ>` になる。固定の SKK-JISYO.L（/nix/store/0z0b15x7…-skk-jisyo-l-0-unstable-2026-04-11）に `ちょ>` の見出しは無く、あるのは `ちょう> /超/長;…/`。SC1・AC1・Approach は「`cho>` → `ちょう>`（超）」と「`>` を含む読みは完全一致だけ、SymSpell・Jaro-Winkler をかけない（M9）」を同時に求めており、この2つは両立しない（`cho>kousoku` → `ちょう>こうそく` も同じ）。
- NEEDS-ORCHESTRATOR: SC1・AC1 の `cho>` は、`chou>`（ローマ字表どおり「ちょう>」になる打ち方）の書き誤りとして、E2E・単体テストを `chou>`・`chou>kousoku`（BackSpace の戻り先は `chou>`）で書いてよいか — readings: (a) 書き誤り: 打鍵を `chou>` に読み替え、完全一致だけ（M9）のまま実装する（推奨。M9・ローマ字表・辞書のどれとも矛盾しない）; (b) 文字どおり: `cho>` で 超 を出すため、`>` を含む読みの完全一致に長音「う」の補い（`ちょ>` → `ちょう>`）などの新しい規則を足す（M9 の「あいまい検索をかけない」との関係と、規則の範囲をユーザーに確かめる必要がある）
- Orchestrator answer: (a) 書き誤り。例を `chou>` に直す。ユーザーの裁定「Q1: (a)」（2026-11-28）。成功基準の文が変わるので、build recovery で define の Corrections（C1）を経て計画を直す。
- 2026-11-28 — orchestrator（build-repair、C1）: 例を `chou>` に直し、README の例の修正（SC5）を足し、files に README 4本と deps [T002]（files の重なり）を足した。
- 2026-11-28 — coder（build_T001、2回目）: libsekka の実装と単体テストまで進め、E7 の E2E を書く前に停止。E2E・README は未着手。
  - 設計: `>`（keysym 0x3E、修飾なし）は `capi.rs` の `dispatch_input` で D-12 のフラッシュと `/` の分岐の後に `process_key('>')` でバッファにためる（空・ローマ字の後ろ・表示中の語の後ろのどれでも。表示中の語はフラッシュで確定・学習済み）。登録中の内側の段では従来どおり（`route_key`/`dispatch_input` に私的な引数 `affix_marker` を足し、`handle_registration_key` からは false。C ABI の型は不変）。Ctrl-J は `context.rs` の `build_candidate_list_for` の先頭で `>` を含むバッファを `build_affix_candidates` に回す: 読み＝`romaji_to_kana(小文字化)`（`kan>`→かん>）、完全一致（全辞書）＋ D-05 の生成候補4つだけ、KanjiConvert の並びで辞書の語が先頭。SymSpell・Jaro-Winkler は呼ばない（M9）。混入の修正は `lookup_dictionary` の1か所（`is_affix_key`）で、SymSpell の経路2〜4とローマ字索引のバケットから `>` を含むキーを除く。辞書を区別しないループなのでマスターとユーザー辞書の両方に効く。辞書形式・索引・既存記録は不変（N5）。
  - 単体テスト（追加、すべて pass）: context.rs `a_prefix_reading_is_looked_up_as_one_whole_reading_with_the_dictionary_word_first`・`a_suffix_reading_and_a_lone_marker_are_looked_up_exactly`・`n_before_the_marker_becomes_n_kana_and_an_unknown_marked_reading_gets_generated_candidates`・`backspace_after_a_prefix_conversion_reverts_to_its_romaji`・`a_marked_buffer_committed_without_ctrl_j_is_the_typed_text`・`prefix_and_suffix_keys_never_leak_into_an_ordinary_conversion_of_the_master_dictionary`・`marked_records_in_the_user_dictionary_are_kept_and_used_only_by_marked_conversions`・`learning_uses_the_marked_reading_only_for_a_marked_conversion`。capi.rs `the_marker_*` 6件と `the_slash_separator_still_holds_after_a_marked_buffer`。混入の3件は `is_affix_key` を無効にすると fail することを確かめた。`cargo test` 全件 pass（lib 466→481）、clippy・fmt pass。既存テストの期待値の変更なし。
  - D-89 の実測（固定の SKK-JISYO.L、sha256 c791f578…、base b18c2b5 と作業ツリーの `inspect-candidates` を比べた）: `muke` 向け（idx185、tier1、`>むけ`）・`Muke` 向け・`gumi`/`Gumi` 組み（`>ぐみ`）・`nami` 並み・`shoku` 続・`me`/`Me` の 〉＞》≫ ディミヌエンド diminuendo デクレッシェンド decrescendo（`>`・`>>` 由来）が消えた。追加は無し。`ano`・`Ano` の 彼の（idx276、tier1）と `me` の 牝 は残る: 辞書に普通の見出し `かの /彼の/…`・`めす /雌/牝/`・`ひん /…/牝/` があり、`あの`→`かの`（置換1）・`め`→`めす`（挿入1）の正当な SymSpell の当たり。第1候補が1つ動いた: `Ano` が 亜→嗚呼。base では `あ> /亜/` が `あの` から距離1・長さの差0 で SymSpell の先頭に並んでいた（`あ /亜/` は長さの差1で後ろ）。`>` のキーを除いた結果で、ほかの測った入力（ano dura muke gumi nami ara me shoku chou Muke Me Gumi Chou nihongo Nihongo Kanji kanji Teki teki）の第1候補は不変。
  - 作業中の差分の控え: /tmp/claude-1000/-home-yuta-Documents-sekka-fcitx5/e0534791-dd14-4caa-b0eb-3a1aba6c0a53/scratchpad/T001-libsekka-wip.patch（製品の差分は libsekka/src/capi.rs・libsekka/src/context.rs のみ、作業ツリーにそのまま残している）。
- NEEDS-ORCHESTRATOR: E7（AC4）の held-out テストは「`ano`・`me` で 彼の・牝 が候補に出ない」を求めるが、フル辞書では 彼の は `かの`、牝 は `めす`・`ひん` という `>` の無い見出しにもあり、正しく直しても SymSpell で正当に出る（上の実測）。あわせて混入の修正で `Ano` の第1候補が 亜→嗚呼 に動く（D-89③）。E7 のテストをどう書くか — readings: (a) 推奨: E7 の意図（`>` を含むキーにしか無い語が出ない・`>` 付きの読みで学習されない）どおりに、`muke` の 向け・`gumi` の 組み・`me` の 〉＞》≫ が出ないこと、`ano` の 彼の と `me` の 牝 は出てよいが選んで確定しても学習の読みが `かの`・`めす`（`>` 無し）であること、ユーザー辞書のダンプに `>` 付きの読みが無いことを確かめる。`Ano` の第1候補の変化（亜→嗚呼）は SC4 の結果として受け入れる; (b) 文字どおり: 彼の・牝 を `ano`・`me` から消す（`>` の無い見出し かの・めす の当たりまで除くことになり、SC4 の範囲を超えて普通の変換の候補を減らす。ユーザーの裁定が要る）
- Orchestrator answer: (a)。ユーザーの裁定「Q2: (a)」（2026-11-28）。E7 の例（彼の・牝 → `>` の読みにしか無い語、学習の読みとユーザー辞書の確認を足す）・SC2 の打鍵（`nihon` → `Nihon`）・E8 の BackSpace の結果（`chou>` → `chou`、D-160）を、build recovery で define の Corrections（C2）を経て直す。`Ano` の第1候補の変化（亜→嗚呼）は SC4 の結果として受け入れる。
- 2026-11-28 — orchestrator（serial の停止、C2）: 製品の作業中の差分（libsekka/src/capi.rs・libsekka/src/context.rs）は primary を clean にするため退避した。控え: /tmp/claude-1000/-home-yuta-Documents-sekka-fcitx5/e0534791-dd14-4caa-b0eb-3a1aba6c0a53/scratchpad/T001-libsekka-wip.patch（sha256 509cc75fb404ea5af71f2048a354266aa3c8df563ac04373932fa35baf6bb7e5、base b18c2b5 に `git apply --check` が通る）と `git stash`「T001 libsekka WIP (C2 recovery)」。次の dispatch で coder はこの差分を新しい base に当ててから続ける。task は pending に戻した（serial の round なので task branch・isolate は無い）。
- 2026-11-28 — orchestrator（build-repair、C2）: E7・SC2・E8 の例を INTENT C2 に合わせて直し、README の `nihon` → `Nihon` の修正と Verify の grep を足し、前回の作業中の差分の控えを Context に書いた。
- 2026-11-28 — coder（build_T001、3回目）: 控えの差分（sha256 509cc75f…）を base fc8b8bf に `git apply` で当てて続けた。libsekka の差分は控えのまま（E8 の単体テスト `backspace_after_a_prefix_conversion_reverts_to_its_romaji` は C2 どおり `chou` を期待している）。
  - E2E: `e2e/test_affix_input.py` を新設（12本、フル辞書、`sekka_session_factory` の隔離ハーネスだけ）。SC1（`chou>` Ctrl-J → 超、候補列は 超・長・ちょう>・チョウ>・ｃｈｏｕ＞・chou> の6件だけ、`k` で 超 が確定、dump は（ちょう>, 超）だけ）・E6（3回目の Ctrl-J で 長）・E2（`kan>` → 間、候補に かん>・カン>）・E1（`>` → 〉）・E8（BackSpace で `chou`、`>` Ctrl-J で再び 超）・`chou>kousoku`（生成候補4件だけ）・SC2/E4（`Nihon` Ctrl-J → 日本、`>` で 日本 が確定、`>teki` Ctrl-J → 的、dump は（にほん, 日本）（>てき, 的））・E3（`>` は消費、ForwardKey 無し、空白で `> `）・SC3/N1（`a>b ` と `chou> `）・N2（`Linux/Nihongo` と D-158 の `a<`）・E5（全角 ＞ は `a` を確定して転送）・E7 held-out `test_E7_接辞の読みにしか無い語は普通の変換に出ず学習の読みにマークが入らない`（`muke` 233件・`gumi` 264件・`me` 1922件の全候補を Ctrl-N で歩いて 向け・組み・〉＞》≫ が無いこと、`ano` の 彼の・`me` の 牝 を選んで確定し dump が（かの, 彼の）（めす, 牝）の2行だけで `>` を含む読みが無いこと）。
  - README 4本: `cho>` → `chou>`、`` `nihon` `` → `` `Nihon` ``（日英とも同じ2か所）。ほかの記述は実装と一致していたので変えていない。
  - D-89: 前回の記録から変化なし（固定の SKK-JISYO.L で `inspect-candidates` を再測。`muke` 233・`gumi` 264・`me` 1922・`ano`/`Ano` 406 件、`Ano` の第1候補 嗚呼（C2 で受け入れ済み）、`chou>` 6・`>` 16・`kan>` 9・`chou>kousoku` 4 件、`Nihon` → 日本、`>teki` → 的）。E2E の全件の件数と一致。
  - Verify（task の Verify を repo の根で実行）: exit 0。tools/tests 60 passed、cargo test lib 481 passed（ほか全件 ok）、clippy・fmt pass、ctest 86/86、test_affix_input.py 12 passed、E2E 全体 269 passed + 1 xfailed。
- 2026-11-28 — orchestrator Verify (sidecar gsd-path-verify/task-t001-verify): pass, exit 0; output tail:
  ```
      Checking memmap2 v0.9.11
      Checking is-terminal v0.4.17
      Checking getrandom v0.4.2
      Checking rayon v1.11.0
      Checking parking_lot v0.11.2
      Checking regex-automata v0.4.14
      Checking sled v0.34.7
      Checking criterion-plot v0.5.0
      Checking clap v4.6.0
      Checking tempfile v3.27.0
      Checking serde v1.0.228
      Checking serde_json v1.0.149
      Checking regex v1.12.3
      Checking tinytemplate v1.2.1
      Checking sekka v0.7.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t001-verify/libsekka)
      Checking half v2.7.1
      Checking ciborium-ll v0.2.2
      Checking ciborium v0.2.2
      Checking criterion v0.5.1
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 3.80s
  ```
