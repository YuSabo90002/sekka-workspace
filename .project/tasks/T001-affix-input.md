---
id: T001
title: 接頭辞・接尾辞を `>` で入力できるようにし、その項目が普通の変換に混ざる不具合を止め、README の例を直す
wave: 1
deps: [T002]
status: pending
agent: null
base: null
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

固定しているフル辞書（SKK-JISYO.L）には接頭辞 436 件（`ちょう> /超/`）と接尾辞 756 件（`>てき /的/`、うち送りあり 332 件）があり、辞書ツールは `>` を含む読みをそのまま保存して完全一致で引ける。今の `>` は `is_romaji_char`（`libsekka/src/capi.rs:72-88`）に無く、D-158 で確定の後ろに付けて出され（`capi.rs:350-356`、`context.rs:553-561`）、確定するものが無ければアプリへ素通しになる。一方、SymSpell はすべてのキーを索引に入れる（`dict_format.rs:284-286`、ユーザー辞書は `user_dict.rs:203-214`）ので、`あの>` の削除変形 `あの` が `lookup_dictionary` の経路3（`context.rs:1874-1890`）で当たり、`ano`→彼の、`muke`→向け、`me`→牝、`gumi`→組み などが tier 1 に出て、選ぶと `("あの>", "彼の")` で学習される（`candidate.rs:195`）。ローマ字の索引は末尾が英字の見出しだけを除くので（`dict_format.rs:241-249`、`roman_index.rs:130-145`）、接頭辞（`chou>`）は Jaro-Winkler の対象にもなる。いちばん近い前例は区切りの `/`（D-219〜D-222、`context.rs:520-532`・`:1429-1462`、`capi.rs:334-337`）。ユーザーの裁定 M1〜M9・E1〜E8・N1〜N5（INTENT）がこの task の契約で、SKK の `>` の流儀にそろえる（本家 Sekka には仕組みが無い）。INTENT の Corrections C1（ユーザーの裁定「Q1: (a)」）で、例の打鍵は `chou>` に直った（Sekka のローマ字表では `cho` は「ちょ」で、辞書の `ちょう>` に届かない）。T002（着地済み、`b5318b0`）が README 4本に書いた例は `cho>` のままなので、この task が `chou>` に直す（SC5）。

## Approach

- `>`（keysym `0x3E`、修飾なし。Shift は keysym に反映済み）を、ローマ字のバッファにためる文字として扱う。何も無いところ（E3、アプリに渡さない）・ローマ字の後ろ・変換した語の表示中のどこで打ってもためる。表示中の語は D-12 の1回のフラッシュで確定・学習してからためる（E4）。判定は D-12 のフラッシュの後、BackSpace の判定より後に置く。`/` の経路（D-220）と、ほかの記号の D-158 の経路は変えない（N2）。登録中（`handle_registration_key`）の `>` の扱いは変えない（`push_registration_draft` のまま、Ctrl-R での登録は範囲外）。全角の「＞」は対象にしない（E5）。
- バッファの `>` は、ローマ字からかなへの変換でそのまま残す。`n` の直後の `>` は、今の記号の前と同じく `n` を「ん」にする（`kan>` → 「かん>」、E2）。Ctrl-J を押さずに確定するとき（次の記号・空白・確定の経路）は、今と同じ文字（打ったローマ字と `>`）がそのまま確定する（SC3・N1）。今のバッファの「そのまま確定」の経路の出力が、`>` がためられた後も今の D-158 の出力と同じ文字列になることを単体テストで確かめる。
- Ctrl-J: 読みに `>` を含むときは、バッファ全体（かなと `>`）をそのまま1つの読みとして引く（`chou>` → `ちょう>`、`>teki` → `>てき`、`>` → `>`（E1）、`chou>kousoku` → `ちょう>こうそく`）。完全一致の辞書引き（マスター・ユーザー辞書）と D-05 の生成候補（ひらがな・カタカナ・ローマ字のまま）だけを出し、SymSpell・Jaro-Winkler はかけない（M9）。候補のくり返し（E6）・BackSpace での `chou>` への戻し（E8、D-160）・学習（`ちょう>` の読み）は、普通の変換と同じ仕組みを使う。接頭辞と後ろの語を1回でつなぐことはしない（Scope: out）。
- 混入の修正（SC4・E7）: `>` を含まない読みの変換では、`>` を含むキーから来た候補を、SymSpell（経路3）・Jaro-Winkler（ローマ字の索引）・ほかのどの経路でも採らない。辞書ファイルの形式と索引の作り方は変えず、検索の側で除く（既存の `master-dict.db` とユーザー辞書をそのまま使えること、N5）。マスター辞書とユーザー辞書の両方の経路をそろえる（片方だけ直すと漏れが残る）。既存のユーザー辞書の `>` 付きの記録は消さない・書き換えない（N5）。結果として、普通の変換で選んだ語が `>` を含む読みで学習されることは無くなる。候補リストの変化は D-89 の運用（`libsekka/examples/inspect-candidates.rs` の冒頭のコメント）に従って Log に記録する。
- 単体テスト（Rust、`context.rs`・`capi.rs` などの `#[cfg(test)]`）: `>` のため方（空・ローマ字の後ろ・表示中の語の後ろ）、Ctrl-J の引き方、生成候補、BackSpace、Ctrl-J を押さないときの確定の文字列、混入の修正（`>` を含むキーにしか無い語が普通の変換に出ないこと、学習のキー）。C ABI の既存の関数の型は変えない（N3、`fcitx5-sekka/src/sekka.h` は files に無い。新しい関数が要るなら blocked で返す）。
- E2E: 新しいファイル `e2e/test_affix_input.py` に、隔離 fcitx5（`e2e/conftest.py` の `sekka_session_factory` と、フル辞書のフィクスチャ `fulldict_db` 系）で SC1〜SC4・E1〜E8・N1・N2 を確かめるテストを置く。E7 の held-out テストは名前を付けて同じファイルに置き、フル辞書で `ano`・`muke`・`me`・`gumi` を変換したとき、接頭辞・接尾辞の読みにしか無い語（彼の・向け・牝・組み）が候補に出ないことと、普通の変換で選んだ語が `>` を含む読みで学習されないこと（ユーザー辞書のダンプ、既存の `e2e/test_word_registration.py` の `_ダンプする` の方法を参考に）を確かめる。フル辞書が無いときに黙って skip しない（`SEKKA_E2E_REQUIRE_FULLDICT=1` の下で通る）。テスト名・コメントは日本語。
- README（SC5、C1）: T002 が書いた4本の README（`libsekka/README.md`・`libsekka/README.en.md`・`fcitx5-sekka/README.md`・`fcitx5-sekka/README.en.md`）の接頭辞の例 `cho>` を `chou>` に直す（「ちょう>」になる打ち方）。ほかの記述（接尾辞・Ctrl-J を押さないとき・登録中のカーソルキー・できないこと）は、実装の結果と食い違うときだけ直す。日英をそろえる。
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

1. SC1: 隔離 fcitx5 の E2E（`e2e/test_affix_input.py`、フル辞書）で、`chou>` Ctrl-J の第1候補が「超」（読み `ちょう>` の候補）になり、続けて次の語のローマ字を打つと「超」が確定する。Ctrl-J のくり返しで `ちょう>` の候補が替わる（E6）。`kan>` は「かん>」として引く（E2）。`>` だけの Ctrl-J は読み `>` を引く（E1）。変換直後の BackSpace で `chou>` に戻る（E8）。`chou>kousoku` はバッファ全体を1つの読みとして引き、辞書に無ければ D-05 の生成候補を出す。`>` を含む読みにあいまい検索をかけない。
2. SC2: `nihon` Ctrl-J で「日本」が表示中に `>` を打つと「日本」が確定して学習され（E4）、続く `teki` Ctrl-J の第1候補が「的」（読み `>てき`）になる。何も無いところの `>` はアプリに渡らずバッファにたまる（E3）。
3. SC3: Ctrl-J を押さないとき、`a>b` に続けて空白を打つと `a>b ` が、`>` に続けて空白を打つと `> ` が確定する（今と同じ、N1）。`/` の区切り（D-220）と、ほかの記号（D-158）の既存の単体テストと E2E の期待値は変わらない（N2）。全角の「＞」は印として扱わない（E5）。
4. SC4・E7 held-out: `e2e/test_affix_input.py` の名前を付けたテストが、フル辞書で `ano`・`muke`・`me`・`gumi` を変換したとき、接頭辞・接尾辞の読み（`>` を含むキー）にしか無い語（彼の・向け・牝・組み）が SymSpell・Jaro-Winkler を含めて候補に出ないことと、普通の変換で選んだ語が `>` を含む読みで学習されないことを確かめ、passed になる。マスター辞書とユーザー辞書の両方の経路で除かれる。既存の辞書ファイルの形式は変わらず、既存のユーザー辞書の記録は消えない（N5）。
5. N3: 既存の C ABI 関数の型は変わらない（`fcitx5-sekka/src/sekka.h` は変わらない）。
6. SC5（C1）: 4本の README の接頭辞の例が `chou>`（変換キーで「超」）になり、`cho>` を接頭辞の例として書いていない。日本語版と英語版がそろっている。
7. SC6: project Verify（PLAN.md の Project verify）が、この task の base と差分の上で exit 0 で通る。

## Verify

```bash
test -f e2e/test_affix_input.py && grep -qF 'chou>' libsekka/README.md && grep -qF 'chou>' libsekka/README.en.md && grep -qF 'chou>' fcitx5-sekka/README.md && grep -qF 'chou>' fcitx5-sekka/README.en.md && ! grep -nE 'pytest\.mark\.(skip|xfail)|pytest\.(skip|xfail)\(' e2e/test_affix_input.py && export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider -rs --basetemp=/tmp/sekka-e2e-T001-affix test_affix_input.py) && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-T001-full)
```

Heavy: yes

## Log

- 2026-11-28 — created by orchestrator (quick lane)
- 2026-11-28 — coder（build_T001）preflight で停止。製品コードは未変更。根拠: Sekka のローマ字表では `cho` は「ちょ」（`libsekka/src/romaji.rs:418` の `rule!("cho", "ちょ")`、単体テスト `romaji.rs:845` の `assert_eq!(convert("cho"), "ちょ")`）なので、`cho>` をそのまま読みにすると `ちょ>` になる。固定の SKK-JISYO.L（/nix/store/0z0b15x7…-skk-jisyo-l-0-unstable-2026-04-11）に `ちょ>` の見出しは無く、あるのは `ちょう> /超/長;…/`。SC1・AC1・Approach は「`cho>` → `ちょう>`（超）」と「`>` を含む読みは完全一致だけ、SymSpell・Jaro-Winkler をかけない（M9）」を同時に求めており、この2つは両立しない（`cho>kousoku` → `ちょう>こうそく` も同じ）。
- NEEDS-ORCHESTRATOR: SC1・AC1 の `cho>` は、`chou>`（ローマ字表どおり「ちょう>」になる打ち方）の書き誤りとして、E2E・単体テストを `chou>`・`chou>kousoku`（BackSpace の戻り先は `chou>`）で書いてよいか — readings: (a) 書き誤り: 打鍵を `chou>` に読み替え、完全一致だけ（M9）のまま実装する（推奨。M9・ローマ字表・辞書のどれとも矛盾しない）; (b) 文字どおり: `cho>` で 超 を出すため、`>` を含む読みの完全一致に長音「う」の補い（`ちょ>` → `ちょう>`）などの新しい規則を足す（M9 の「あいまい検索をかけない」との関係と、規則の範囲をユーザーに確かめる必要がある）
- Orchestrator answer: (a) 書き誤り。例を `chou>` に直す。ユーザーの裁定「Q1: (a)」（2026-11-28）。成功基準の文が変わるので、build recovery で define の Corrections（C1）を経て計画を直す。
- 2026-11-28 — orchestrator（build-repair、C1）: 例を `chou>` に直し、README の例の修正（SC5）を足し、files に README 4本と deps [T002]（files の重なり）を足した。
