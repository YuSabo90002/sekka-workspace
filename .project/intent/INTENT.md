# Intent — fcitx5-sekka M021

Lane: quick   <!-- 1 wave・最大2 task に収まる見込み: libsekka の状態機械とキーの振り分け（libsekka/src、単体テストと capi のテスト）と、e2e・README 日英。操作の決め方は論点1〜4で裁定済みで、RESEARCH・NEEDS-USER の未決は無い。版は上げない。 -->

Review panel: off

Finding skeptics: off

Surfaces: キー入力（fcitx5 の入力欄のプリエディット・候補ウィンドウ・ガイド）

## Summary

ヒントによる候補の絞り込み（M012、0.9.0〜）は、変換する前にヒントを打ったとき（`Kandou;aida` + Ctrl-J → 間道）だけ働く。SKK（ddskk の skk-hint）は変換した後（▼）にもヒントを受け付ける（fcitx5-sekka issue #4）。M021 は、Ctrl-J の後の2つの状態（第1候補を置いた状態・選び直しの状態）でヒントのキーを押すと、表示中の語を確定せずに元のローマ字へ戻してヒントのキーを足すようにする（案A）。そこから先は今の「変換前のヒント」の仕組みのまま動き、`Kandou` Ctrl-J `;aida` Ctrl-J で間道になる。ヒントを打っている途中の Esc・Ctrl-G は `;` を押す前の表示に戻り（2-ii）、BackSpace は1文字ずつ消す（2-a）。版は上げず、公開は後の版上げの milestone で行う（論点4 (a)）。

## Problem

- 変換して第1候補（感動）を見てから「間道のほうだった」と気づいたとき、今は `;` を押すと感動が確定し、`;` からは次の入力になる（fcitx5-sekka issue #4 の「いまの動き」）。絞り込むには感動を消して `Kandou;aida` から打ち直すしかない。
- 選び直し（候補ウィンドウ）で候補を見ている最中も同じで、`;` は表に無いキーとして選んでいる候補を確定してから入る。
- ddskk では▼の `;` `aida` SPC で▼間道になる（`skk-hint.el` の `skk-hint-inhibit-kakutei`）。本家 Sekka（kiyoka/sekka）にはヒントの機能が無い。

## Users

開発者本人（単独）と、公開 fcitx5-sekka・libsekka の利用者（ヒントのキー `HintKey` を使う人）。

## Success criteria

1. 第1候補の表示からのヒント（キー入力）: `HintKey` が `;`（既定）で sticky shift が無効のとき、隔離した fcitx5 でフル辞書を使い、`Kandou` Ctrl-J（プリエディット 感動）→ `;` でプリエディットが `Kandou;` になり何も確定しない → `aida` で `Kandou;aida` → Ctrl-J で第1候補「間道」、もう一度 Ctrl-J で開く候補ウィンドウの候補（並びとページを含む）は `Kandou;aida` + Ctrl-J + Ctrl-J と同じ。`Wa` Ctrl-J `;heiwa` Ctrl-J の第1候補は「和」。ヒントのローマ字の大文字と小文字は区別しない（`Kandou` Ctrl-J `;Aida` Ctrl-J も「間道」）。`/` で区切った後の本体（`Linux/Nihongo` Ctrl-J → Linux が確定して 日本語 を表示）で `;` を押すと、残っていた `/Nihongo` に `;` を足した入力に戻る（`Linux` は確定済みのまま）。
2. 選び直しからのヒント（キー入力）: `Kandou` Ctrl-J Ctrl-J（候補ウィンドウが開いている）→ `;` で候補ウィンドウが閉じ、プリエディットが `Kandou;` になり何も確定しない → 続けて打つ `aida` はラベル（既定 `a s d f j k l`）として働かずローマ字になり `Kandou;aida` → Ctrl-J で第1候補「間道」（候補ウィンドウは閉じている）。ページを移った後（Ctrl-N）や2つ目以降の候補を選んでいるときの `;` も同じ。Ctrl-J の直後に Ctrl-U・Ctrl-I・Ctrl-K で表示を替えた後の `;` も、元のローマ字 `Kandou;` に戻る。
3. 取消（キー入力）: 第1候補の表示から `;` `ai` まで打った（プリエディット `Kandou;ai`）ところで Esc を押すと、プリエディットが `;` を押す前の 感動 に戻り、何も確定せず、Esc はアプリへ渡らない。Ctrl-G も同じ。選び直しから `;` を押していたときは、選び直しを始める前の第1候補（感動）の表示に戻る（選び直し中の Esc と同じ）。Ctrl-U・Ctrl-I・Ctrl-K で替えていたときは替えた表示（カンドウなど）に戻る。戻った後の Esc は、今の第1候補の表示の Esc と同じに働く。BackSpace は1文字ずつ消し（`Kandou;ai` → `Kandou;a` → `Kandou;` → `Kandou`）、`;` を消した後は `;` を押す前の表示を覚えておらず、Esc は今のローマ字入力と同じく `Kandou` を文字のまま確定して Esc をアプリへ渡す。
4. 0件と働く範囲（キー入力）: `Kandou` Ctrl-J の後の `;heiwa`（重なる字が無い）・`;xyzq`（見出しが無い）・`;`（ヒントが空）・`;aid`（打ちかけ）・`;ai;da`（区切りがもう1つ）+ Ctrl-J は、どれも `Kandou` + Ctrl-J と同じ候補になる。ヒントを付けられない本体（先頭が小文字の `kandou`、送り仮名ありの `OkonaU`、接尾辞の `>teki`）を Ctrl-J で変換した後の `;` `aida` Ctrl-J は、レビュー対象の base（`5b3afa7`）と同じ出力（CommitString とプリエディット）になる。`StickyShiftKey` を `HintKey` と同じキーにしたときも、base と同じ出力になる（sticky shift が優先）。
5. 表示・学習・フォーカス（キー入力）: `;` の後に打っている途中のプリエディットは打ったとおりのローマ字（`Kandou;aida`）。Ctrl-J から30秒の間に打っているときのガイドには絞り込んだ第1候補が `[間道]` の形で出る。絞り込んだ候補を確定したときの学習と、選び直し中の Ctrl-R の単語登録の読みは本体の読み（かんどう）だけを使い、ヒントの読みやつながった読みはユーザー辞書に入らない。`Kandou;ai` まで打ったところで、同じアプリの中で入力メソッドを切り替えたときや明示的なリセット（D-15）では `;` を押す前の表示（感動）が確定し、`Kandou;ai` は出ない。別のアプリへ移りうる本当のフォーカスの移動（D-14）では、第1候補の表示のときと同じく何も確定しない（C1）。
6. README: `fcitx5-sekka/README.md` と `fcitx5-sekka/README.en.md` の「ヒントによる候補の絞り込み」に、変換した後のヒント（第1候補の表示・選び直しの両方、`Kandou` Ctrl-J `;aida` Ctrl-J → 間道 の例）、取消（Esc・Ctrl-G・BackSpace の戻り先）、働く範囲とフォーカスが移ったときの扱いが書かれ、選び直し中のキーの説明（「表に無いキーは確定してから入る」）と食い違わない。日英は同じ内容。
7. 版は変わらない（libsekka・fcitx5-sekka とも 0.12.1、SONAME `libsekka.so.0.12`）。既存のテストの期待値は変えない。唯一の例外は、Ctrl-J の後のヒントのキー（第1候補の表示・選び直しでの `;`）が表示中の語を確定するという今の動きを固定しているテストで、plan がその箇所を打鍵する箇所から探して task の files に並べたものだけを、この milestone の動きに書き換えてよい。project Verify（M020 と同じコマンド: flake のビルド・tools/tests・cargo build/cinstall/test・clippy・fmt・cmake・ctest・`e2e/` の pytest）がレビュー対象 HEAD ですべて通る。

## Edge coverage

| Edge | Criterion | Category | Disposition | Detail |
|------|-----------|----------|-------------|--------|
| E1 | SC1 | encoding | criterion SC1 | ヒントのローマ字の大文字・小文字は区別しない（`;Aida` = `;aida`）。変換前のヒントと同じ |
| E2 | SC1 | adjacency | criterion SC1 | `/` で区切った本体は、確定済みの前半を戻さず、残っていた `/Nihongo` に `;` を足す |
| E3 | SC2 | adjacency | criterion SC2 | ページを移った後・2つ目以降を選んでいるとき・Ctrl-U/I/K で替えた後の `;` も元のローマ字に戻る |
| E4 | SC2 | boundary | criterion SC2 | `;` の後の英字はラベルとして働かない（ウィンドウが閉じてローマ字になる） |
| E5 | SC3 | idempotency | criterion SC3 | 取消で戻った後の Esc は、今の第1候補の表示の Esc と同じ（2回目で取消が重ならない） |
| E6 | SC3 | boundary | criterion SC3 | BackSpace で `;` を消した時点で、戻り先の表示を捨てる。以後の Esc は今のローマ字入力と同じ |
| E7 | SC4 | empty | criterion SC4 | ヒントが空（`;` の直後に Ctrl-J）は本体だけの候補 |
| E8 | SC4 | adjacency | criterion SC4 | ヒントにもう1つ区切り（`;ai;da`）・打ちかけ（`;aid`）は本体だけの候補 |
| E9 | SC5 | concurrency | criterion SC5 | ヒントを打っている途中の入力メソッドの切替・明示的なリセット（D-15）は `;` を押す前の表示を確定し、本当のフォーカスの移動（D-14）は何も確定しない（C1） |
| E10 | SC6 | none | dismissed | 文書の内容の基準で、データの形が無い |
| E11 | SC7 | none | dismissed | 版の文字列とコマンドの合否だけで、境界になる値が無い |

## Prohibitions

| Prohibition | Criterion | Must not | Disposition | Detail |
|-------------|-----------|----------|-------------|--------|
| N1 | SC1 | 第1候補の表示でヒントのキーを押したときに、表示中の語が黙って確定・送信されること | criterion SC1 | |
| N2 | SC2 | 選び直し中のヒントのキーで、選んでいた候補が黙って確定されること | criterion SC2 | |
| N3 | SC3 | ヒントを打っている途中の Esc・Ctrl-G で、ローマ字（`Kandou;ai`）が文字のまま確定されること | criterion SC3 | |
| N4 | SC4 | ヒントを付けられない本体や sticky shift を優先する設定で、今の動きが変わること | criterion SC4 | |
| N5 | SC5 | ヒントの読みやつながった読みがユーザー辞書に学習・登録されること | criterion SC5 | |
| N6 | SC6 | README 日英の内容を食い違わせること | judgment | 両 README の「ヒントによる候補の絞り込み」と選び直しのキーの表が同じ内容か |
| N7 | SC7 | 既存のテストを例外の範囲を超えて書き換える・無効化する（xfail・skip・削除）こと、milestone の中で公開・push・タグを付けること、`dbus-run-session` を使う・`~/.config/fcitx5` に書き込むこと | judgment | 差分のテストの変更が plan の列挙した箇所だけか。task の記録に公開・push・タグが無いか。E2E が `e2e/conftest.py` の隔離ハーネスだけを通っているか |

裁定: 目標は「(a)」（2026-12-06、issue #4）。論点1「案A」（Ctrl-J の後の両方の状態で、ヒントのキーを押すと元のローマ字に戻してヒントのキーを足す）。論点2「2-ii, 2-a」（Esc・Ctrl-G は `;` を押す前の表示に戻る、BackSpace は1文字ずつ）。論点3「全部おすすめ」（3-1 0件は本体だけの候補、3-2 ヒントを付けられない本体は今と同じ、3-3 表示はローマ字、3-4 学習は本体の読み、3-5 sticky shift 優先は今と同じ、3-6 フォーカスが移ると `;` を押す前の表示を確定。C1 で D-14/D-15 にそろえた）。論点4「(a)」（版を上げない）。いずれも 2026-12-06。端と禁止事項・承認は「端と禁止事項: 全部おすすめ approve」（2026-12-06）。

## Scope: in

- libsekka（`libsekka/src/` の状態機械 `context.rs`・キーの振り分け `capi.rs` など）: Ctrl-J の後のヒントのキー、取消、フォーカス、学習（SC1〜SC5）と単体テスト・C ABI のテスト。
- `e2e/`: SC1〜SC5 を隔離 fcitx5 で確かめるテストと、例外として書き換えてよい既存テスト（SC7）。
- `fcitx5-sekka/README.md`・`fcitx5-sekka/README.en.md`（SC6）。
- fcitx5-sekka のコードは、キーの振り分けが libsekka の中で済まない場合だけ変える（plan が判断する）。

## Scope: out (vetoes)

- 版上げと公開（libsekka・fcitx5-sekka とも 0.12.1 のまま）— 論点4「(a)」。公開は後の版上げの milestone（libsekka → 公開 → fcitx5-sekka の順）。
- 送り仮名のあるヒント（0.9.0 の見送りのまま）。
- 「ヒントを打っている間」の一時的な状態（候補ウィンドウを開いたままラベルを止める案C）— 論点1で退けた。
- `;` の後にふつうのローマ字入力と違うキーの意味を足すこと（Esc・Ctrl-G の戻り先とフォーカスの扱いを除く）。
- issue #2「Windows版」。
- 憲章 IV の 5ms・1ms を測る計測 — 「#9 accept-drift, #10 accept-drift」（M011 の裁定を保つ）。
- 変換・確定・登録・SandS・sticky shift・変換前のヒント・候補ウィンドウのページ送りとラベル・M014 の並べ方・M018 のロック待ち・M016 の flake・パッケージ・CI を壊すこと。

## Constraints

- 検証の安全: E2E は `e2e/conftest.py` の隔離ハーネスだけで行う。`dbus-run-session` は使わない。`~/.config/fcitx5` には書き込まない。実デスクトップの fcitx5 の設定に触れない（CLAUDE.md）。
- 言語: 文書・モノレポのコミット・`e2e/` は日本語。公開サブツリー内のコメントは英語。README 日英は同じ内容。
- 憲章: `unsafe` は `capi.rs` と `immutable_dict.rs` の mmap に限る。C ABI を変えるなら足すだけで、`sekka_` の名前と cbindgen のヘッダ。ライブラリの結果を fcitx5-sekka 側で改変しない。キーのバインドは文書化する。
- integration は pull-request。PR は checks の完了・成功を待ってから merge commit か rebase merge で取り込む（`PUBLISHING.md`「PR の取り込み（merge）」）。
- Project verify は M020 と同じコマンド（`.project/archive/020-fcitx5-sekka-0-12-1/plan/PLAN.md`）。
- task の Verify は、`dispatch_driver finish` が未コミットの isolate で走らせるので、HEAD との `git diff --quiet` を使わず固定の base SHA と比べる（M019 の教訓）。

## Current state (brownfield only)

- **What exists**: `5b3afa7`（M020 取り込み後）。libsekka・fcitx5-sekka とも 0.12.1、公開2リポジトリも 0.12.1（libsekka `0fa5c3a`、fcitx5-sekka `6d66f41`）。ヒントは `Context::accepts_hint_key`（`libsekka/src/context.rs:539-551`）が `state != Input` か `last_commit.is_some()`（第1候補を置いた状態）のとき false を返し、絞り込みは Ctrl-J の時点でローマ字バッファ全体（`Kandou;aida`）から作る（`context.rs:1823-1870`、`hint::split_hint`・`hint::narrow`）。キーの振り分けは `libsekka/src/capi.rs`（`;` はローマ字の文字として `is_romaji_char` の経路、それ以外のヒントのキーは `capi.rs:440`）。選び直しの取消は `Context::cancel`（`context.rs:1551`、Selecting のときだけ `last_commit` の表示に戻す）。ローマ字入力中の Esc は `commit_raw_romaji` で文字のまま確定して Esc を転送する（`e2e/test_edge_cases.py`）。変換前のヒントの e2e は `e2e/test_hint_narrowing.py`。project Verify は `5b3afa7` で通る（E2E 366 passed、ctest 120/120、tools/tests 153）（evidence-codebase.md・DOCS-AUDIT.md）。
- **Must not break**: 変換・確定・登録・SandS・sticky shift・変換前のヒント（M012）・候補ウィンドウのページ送りとラベル（M013）・M014 の並べ方・ユーザー辞書の開き方（M018）・C ABI・M016 の flake・パッケージ・公開 CI。
- **Doc-vs-code rulings**: #9・#10 → accept-drift（M011）。#39 → accept-drift（M018、次の公開で確かめるまで）。ほかに食い違いは無い（DOCS-AUDIT の verified 289）。
- **Ground truth**: `.project/research/evidence-codebase.md`, `.project/research/DOCS-AUDIT.md`

## Risks

- Ctrl-J の後の `;` を元のローマ字に戻すには、第1候補の表示・選び直しの状態から変換前のローマ字（`/` の保持を含む）を取り戻し、`;` を押す前の表示（Esc・Ctrl-G・フォーカスの戻り先）を覚えておく必要がある。`last_commit` と選び直しの取消・Ctrl-U/I/K の表示替え・単語登録の入れ子との関係を崩さないこと。
- `;` はローマ字の文字として振り分けられる（`is_romaji_char`）ので、第1候補の表示での今の「確定してから `;` を受け取る」経路（D-12 の flush）を、ヒントを付けられる本体のときだけ迂回する必要がある。
- 既存の e2e・単体テストに、Ctrl-J の後の `;` の今の動きを固定したものがあれば書き換えが要る（SC7 の例外）。漏れると coder が止まる（LESSONS 013）。

## Open questions

- none

## Corrections

<!-- Verbatim user corrections. Append-only, numbered from C1. -->
- C1 2026-12-06: "フォーカス: (a)" — SC5・E9 のフォーカスの扱いを既存の D-14/D-15 にそろえる。本当のフォーカスの移動（別のアプリへ移りうる）では、第1候補の表示のときと同じく何も確定しない。同じアプリの中の入力メソッドの切替・明示的なリセットでは `;` を押す前の表示（感動）を確定する。論点3の 3-6 を提示したとき、orchestrator は今のフォーカスの扱い（D-14 では何も確定しない）を取り違えて説明していた。
