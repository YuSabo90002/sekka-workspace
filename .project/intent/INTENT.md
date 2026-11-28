# Intent — fcitx5-sekka M005

Lane: quick   <!-- task は接頭辞・接尾辞の入力と混入の修正（libsekka・E2E の縦の一枚）と README の日英の2件で、1つの wave に収まる。RESEARCH・NEEDS-USER の未決は無く、wave をまたぐ危険も無い。 -->

Review panel: off

Finding skeptics: off

Surfaces: Sekka の入力（fcitx5 の入力パネルとアプリへの確定）, README（libsekka・fcitx5-sekka の日英）

## Summary

M005 は、SKK と同じ `>` の書き方で接頭辞・接尾辞を入力できるようにする milestone。`>` はローマ字のバッファにためて、Ctrl-J のときだけ解釈する。`chou>` Ctrl-J で辞書の `ちょう>`（超）を、変換した語の直後の `>teki` Ctrl-J で `>てき`（的）を引く。Ctrl-J を押さなければ、今と同じ文字のまま確定する。あわせて、接頭辞・接尾辞の項目があいまい検索（SymSpell）を通って普通の候補に混ざり、`>` 付きの読みで学習される既存の不具合を止める。README（日英）に打ち方と、M004 で足した登録中のカーソルキーを書く。

## Problem

- `>` はローマ字の文字ではないので、D-158 で確定の後ろにそのまま付けて出される（`>` だけなら素通し）。固定しているフル辞書（SKK-JISYO.L）の接頭辞 436 件・接尾辞 756 件（うち送りあり 332 件）に、今の操作では届かない（evidence-codebase.md）。
- SymSpell はすべての読みを索引に入れる（D-94）ので、`あの>` から `>` を落とした `あの` が編集距離 1 で当たり、接頭辞・接尾辞の読みにしか無い語が普通の候補（tier 1、スコア 1.0）に出る。実測: `ano`→彼の、`dura`→面、`muke`→向け、`gumi`→組み、`nami`→並み、`ara`→現、`me`→牝、`shoku`→続。選ぶと `("あの>", "彼の")` のように `>` 付きの読みで学習される（evidence-codebase.md）。このうち `>` を含む読みにしか無い語は 向け・組み・並み・続、それに `me` の 〉＞》≫ で、彼の・牝 などは `>` の無い見出し（`かの`・`めす`・`ひん` など）にもあり、普通のあいまい検索でも当たる（C2）。
- 接頭辞の読み（`ちょう>` → `chou>`）はローマ字の索引にも入り、Jaro-Winkler の候補にもなりうる。
- 憲章 原則 III は独自キーの文書化を求めるが、M004 の登録中のカーソルキー（←/→/Home/End・テンキー・Delete）は README に無い（DOCS-AUDIT #1）。

## Users

開発者本人（yuta、単独）と、公開ミラーの fcitx5-sekka の利用者。日本語話者で、SKK の辞書の接頭辞・接尾辞（超〜、〜的 など）を使いたい人。

## Success criteria

1. 接頭辞: Sekka を有効にした入力（隔離した fcitx5 の E2E）で、`chou>` を打って Ctrl-J を押すと、読み `ちょう>` の候補（第1候補「超」）が表示される。続けて次の語のローマ字を打つと「超」が確定する（学習は `ちょう>` の読みで記録される）。Ctrl-J をくり返すと `ちょう>` の候補を順に替える（E6）。`n` の直後の `>`（`kan>`）は「かん>」として引く（E2）。バッファが `>` だけのときの Ctrl-J は読み `>` を引く（E1）。接頭辞を変換した直後の BackSpace は、普通の語と同じく D-160 のとおり元のローマ字 `chou>` に戻して最後の1文字を消し、`chou` になる（E8）。真ん中に `>` がある読み（`chou>kousoku`）は、バッファ全体を1つの読み（`ちょう>こうそく`）として引き、辞書に無ければ知らない語と同じく D-05 の生成候補（ひらがな・カタカナ・ローマ字のまま）を出す。`>` を含む読みにはあいまい検索（SymSpell・Jaro-Winkler）をかけない。
2. 接尾辞: 変換した語が表示されているとき（`Nihon` Ctrl-J で「日本」）に `>` を打つと、その語が確定して学習され（E4）、`>` がバッファにたまる。続けて `teki` を打って Ctrl-J を押すと、読み `>てき` の候補（第1候補「的」）が表示される。何も無いところで打った `>` も、アプリに渡さずバッファにためる（E3）。
3. Ctrl-J を押さないとき: `>` を含む入力は、今と同じ文字のまま確定する（例: `a>b` に続けて空白を打つと `a>b ` が確定する、`>` に続けて空白を打つと `> ` が確定する）。区切りの `/`（D-220）と、ほかの記号の扱い（D-158）は変わらない。全角の「＞」は印として扱わない（E5）。
4. 普通の変換に混ざらない: `>` を含まない読みの変換では、接頭辞・接尾辞の読み（`>` を含むキー）にしか無い語が、あいまい検索（SymSpell・Jaro-Winkler）の候補を含めて出ない。普通の変換で選んだ語が、`>` を含む読みで学習されない。
5. README: libsekka と fcitx5-sekka の README（日英）に、接頭辞・接尾辞の打ち方（`chou>` Ctrl-J、変換した語の直後の `>teki` Ctrl-J、Ctrl-J を押さなければそのまま確定すること）と、単語登録の中のカーソルキー（←/→/Home/End、テンキーを含む、Delete）が書いてある。
6. project Verify（`tools/tests`・cargo test・`cargo clippy --all-targets -- -D warnings`・`cargo fmt --check`・ctest・`e2e/` の pytest）が、レビュー対象 HEAD ですべて通る。

## Edge coverage

| Edge | Criterion | Category | Disposition | Detail |
|------|-----------|----------|-------------|--------|
| E1 | SC1 | empty | criterion SC1 | バッファが `>` だけのときの Ctrl-J は読み `>` を引く（辞書の「〉」など） |
| E2 | SC1 | adjacency | criterion SC1 | `kan>` の `n` は記号の前と同じく「ん」になり、「かん>」として引く |
| E3 | SC2 | empty | criterion SC2 | 何も無いところで打った `>` もアプリに渡さずバッファにためる。続けて空白などを打てば `>` がそのまま確定し、見える結果は今と同じ（SC3） |
| E4 | SC2 | ordering | criterion SC2 | 接尾辞の `>` を打った時点で、表示中の語を確定して学習する（D-12 と同じ） |
| E5 | SC3 | encoding | criterion SC3 | 全角の「＞」は印として扱わない |
| E6 | SC1 | idempotency | criterion SC1 | Ctrl-J のくり返しは接頭辞・接尾辞の候補を順に替える |
| E7 | SC4 | boundary | held-out | 名前を付けた隠しテストで固定する: フル辞書（SKK-JISYO.L 由来）で `muke`・`gumi`・`me` を変換したとき、`>` を含む読みにしか無い語（向け・組み・〉＞》≫）が候補に出ないこと。`ano` の 彼の・`me` の 牝 は `>` の無い見出し（`かの`・`めす`）から普通の候補として出てよいが、選んで確定したときの学習の読みは `>` を含まない（`かの`・`めす`）こと。普通の変換をした後のユーザー辞書に `>` を含む読みが1つも入っていないこと（C2） |
| E8 | SC1 | adjacency | criterion SC1 | 接頭辞を変換した直後の BackSpace は、D-160 と同じく元のローマ字 `chou>` に戻して最後の1文字を消し、`chou` になる（C2） |
| E9 | SC5 | none | dismissed | 文書の記述の有無だけで、境界になる値が無い |
| E10 | SC6 | none | dismissed | コマンドの合否だけで、境界になる値が無い |

## Prohibitions

| Prohibition | Criterion | Must not | Disposition | Detail |
|-------------|-----------|----------|-------------|--------|
| N1 | SC3 | Ctrl-J を押さないときに、確定する文字を今と変えること | criterion SC3 | |
| N2 | SC3 | 区切りの `/`（D-220）や、ほかの記号の扱い（D-158）を変えること | criterion SC3 | 既存の `slash_separator` の単体テストと E2E の期待値が変わらないこと |
| N3 | SC1 | 既存の C ABI 関数の型や意味を変えること | judgment | 公開する libsekka の利用者を壊さない。`fcitx5-sekka/src/sekka.h` の宣言が変わらないこと |
| N4 | SC6 | `dbus-run-session` を使うこと、`~/.config/fcitx5` に書き込むこと | judgment | E2E が `e2e/conftest.py` の隔離ハーネスだけを通っているか |
| N5 | SC4 | ユーザー辞書にすでに入っている記録（`>` 付きの読みの学習を含む）を消したり書き換えたりすること | judgment | 混入を止める修正が、候補の生成と学習の記録の側だけで行われ、既存のユーザー辞書のファイルを移行・削除しないこと。既存の `>` 付きの記録は `>` を使った変換でだけ使われる |
| N6 | SC2 | none | dismissed | 接尾辞の前の語の確定と学習は既存の D-12 の経路で、人に直接影響する価値の問題を新しく生まない（確定のし忘れは SC2・E4 が持つ） |
| N7 | SC5 | none | dismissed | 文書の追記だけで、人に直接影響する価値の問題が無い |

## Scope: in

- `>` をローマ字のバッファにためる（何も無いところ・ローマ字の後ろ・変換した語の直後）。Ctrl-J で `>` を含む読みを、そのまま辞書で引く（完全一致と D-05 の生成候補だけ）。
- 接頭辞・接尾辞の読みが、`>` を含まない普通の変換（SymSpell・Jaro-Winkler を含む）の候補と学習に混ざる不具合の修正。
- 単体テスト（Rust）、隔離 fcitx5 の E2E、E7 の隠しテスト。
- README（libsekka・fcitx5-sekka の日英）への接頭辞・接尾辞の打ち方と、登録中のカーソルキーの記述（DOCS-AUDIT #1 の fix-doc）。

## Scope: out (vetoes)

- 接頭辞と後ろの語を1回の変換でつなぐこと（`chou>kousoku` Ctrl-J → 超高速）— 「M1-M7: 全部 recommended」で M2 (b) を選んでいない。
- 送りありの接尾辞（`>わすr` など 332 件）— M4。
- Ctrl-R での接頭辞・接尾辞の登録、D-169 の変更 — M5。
- 接頭辞・接尾辞の入力中のリアルタイムのガイドの特別な表示 — M6。
- `>` を含む読みのあいまい検索 — M9。
- 印を `>` 以外にすること — M1。
- 既存のユーザー辞書の記録の移行・削除 — N5。
- 公開ミラーへの push、公開タグ、GitHub Release。
- `.planning/`・`specs/` の書き換え（凍結した履歴）。

## Constraints

- 検証の安全: 「`dbus-run-session`は…**使用禁止**」、「ユーザーの実デスクトップfcitx5設定を書き換えない」、D-156「`~/.config/fcitx5` には一切書き込まない」。E2E は `e2e/conftest.py` の隔離ハーネスだけで行う。
- 言語: 文書・モノレポのコミット・`e2e/`・`tools/tests` は日本語。公開サブツリー（`libsekka/`・`fcitx5-sekka/`）内のコメントは英語。README.en は英語。
- integration は pull-request。PR は merge commit か rebase merge で取り込む。
- FFI 境界規約（憲章）。モードレス優先（設定のトグルやモードを足さない）。
- 本家 Sekka（`emacs/sekka.el`）には接頭辞・接尾辞の仕組みが無い。手本は SKK の `>` の流儀。

## Current state (brownfield only)

- **What exists**: 0.7.0 に M004（登録のカーソル、`c8bcb83`）を足した状態。Rust の libsekka（状態機械・ローマ字・候補・辞書・SymSpell・Jaro-Winkler・C ABI）と薄い C++ の fcitx5 アドオン、隔離 fcitx5 の pytest E2E。cargo test は lib 466、ctest 86/86、`tools/tests` 60、E2E 257 passed + 1 xfailed。辞書ツールは `>` を含む読みをそのまま保存し、完全一致で引ける。区切りの `/`（D-220）は、ローマ字があるときに前を確定して `/` をバッファの頭に置き、Ctrl-J でその1つを外して変換する。学習は候補の来た辞書の読み（`learn_pair.0`）で記録する。
- **Must not break**: Ctrl-J を押さないときの確定（N1）、`/` の区切りとほかの記号（N2）、既存の C ABI（N3）、既存のユーザー辞書の記録（N5）、既存テストの期待値。
- **Doc-vs-code rulings**: DOCS-AUDIT の User rulings 表のとおり。#1 は fix-doc（README に登録中のカーソルキーを書く）、#2・#3 は accept-drift。原文: 「M1-M7: 全部 recommended   R1-R3: 全部 recommended」。
- **Ground truth**: `.project/research/evidence-codebase.md`, `.project/research/DOCS-AUDIT.md`

## Risks

- 混入を止める修正（候補の生成側で `>` を含むキーを除く）が、SymSpell の索引・ユーザー辞書の索引の作り方に及び、辞書の作り直しが要るかもしれない（既存の辞書ファイルとの互換を壊さないこと）。
- `>` をバッファにためることで、D-158 の「記号は確定の後ろに付ける」の経路と、`/` の経路の順番が絡む。
- E7 の隠しテストはフル辞書を使うので、`SEKKA_E2E_REQUIRE_FULLDICT=1` の下で skip しないこと。

## Open questions

- なし

## Corrections
- C1 2026-11-28: 「Q1: (a)」— 成功基準と例の打鍵 `cho>` は書き誤りで、Sekka のローマ字表では `cho` は「ちょ」になり辞書の `ちょう>` に届かない（M9 で `>` を含む読みはあいまい検索をしない）。例を `chou>`（`chou>kousoku`、BackSpace の戻り先 `chou>`）に直す。M1〜M9 の挙動の決め方は変えない。
- C2 2026-11-28: 「Q2: (a)」— 例の3か所を辞書と今の挙動に合わせて直す。(1) E7: 彼の・牝 は `>` の無い見出し（`かの`・`めす`・`ひん`）にもあり、混入を直しても普通のあいまい検索で正しく当たるので、例を `>` を含む読みにしか無い語（向け・組み・`me` の 〉＞》≫）に替え、彼の・牝 を選んだときの学習の読みが `かの`・`めす` であることと、ユーザー辞書に `>` を含む読みが入らないことを確かめる。(2) SC2: 小文字で始めた `nihon` はひらがなの「にほん」が先に出るので、例を `Nihon` Ctrl-J に直す（README の例も同じ）。(3) E8: BackSpace は D-160 のとおり元のローマ字に戻して最後の1文字を消すので、結果は `chou`（C1 の「BackSpace の戻り先 `chou>`」はこれで置き換える）。混入の修正で `Ano` の第1候補が 亜→嗚呼 に変わる（`あ> /亜/` が混ざっていたため）のは SC4 の結果として受け入れる。M1〜M9 の挙動の決め方は変えない。
