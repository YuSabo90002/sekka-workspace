# Intent — fcitx5-sekka M004

Lane: quick   <!-- task はカーソル対応（libsekka・fcitx5-sekka・E2E の縦の一枚）と文書の直し（fix-doc）の2件で、1つの wave に収まる。RESEARCH・NEEDS-USER の未決は無く、wave をまたぐ危険も無い。 -->

Review panel: off

Finding skeptics: off

Surfaces: 単語登録のポップアップ（fcitx5 の入力パネル）

## Summary

M004 は、単語登録のポップアップの中でカーソルを動かせるようにする milestone。今は登録中の単語が末尾に足すだけの文字列で、←/→/Home/End は何もせずに捨てられ、ポップアップのカーソルは末尾に固定されている。本家 Sekka は登録に Emacs のミニバッファ（`read-string`）を使うので、カーソルを自由に動かせる。M004 では ←/→ と Home/End でカーソルを動かし、入力・変換の結果をカーソルの位置に入れ、BackSpace と Delete でカーソルの前後を消せるようにする。あわせて、inspect の文書監査で fix-doc と裁定した文書の食い違い（憲章・PUBLISHING.md・公開 README の版表記）を直す。

## Problem

- 登録中の単語（`RegistrationSession.draft`）はカーソルを持たない一本の文字列で、入力・変換の結果は末尾に付き、BackSpace は末尾の1文字を消すだけ（`libsekka/src/context.rs:900-1008`）。
- `handle_registration_key` は、普段ならアプリに渡すキー（←/→/Home/End など）を手順4で何もせずに受け取る（`libsekka/src/capi.rs:546-551`）。
- ポップアップは `wordText.setCursor(word.size())` でカーソルを末尾に固定している（`fcitx5-sekka/src/sekka.cpp:386`・`:397`）。
- このため、途中の字を打ち間違えると BackSpace でそこまで消して打ち直すしかない。例: 「日本語」のつもりで「日語」と打つと、←が効かず `hon` C-j は末尾に付いて「日語本」になる。

## Users

開発者本人（yuta、単独）と、公開ミラーの fcitx5-sekka の利用者。日本語話者で、単語登録（Ctrl-R）を使う人。

## Success criteria

1. 単語登録のポップアップ（隔離した fcitx5 の入力パネル）で、← と → はカーソルを1文字ずつ動かし、Home と End は単語の先頭と末尾に動かす。打ったかなと変換の結果、変換されずに入る印字可能文字はカーソルの位置に入り、カーソルはその後ろに移る。BackSpace はカーソルの前の1文字を、Delete はカーソルの後ろの1文字を消す。ポップアップのカーソルは、カーソルの位置（打ちかけのローマ字や変換候補があるときはその後ろ）に表示される。先頭での ← と BackSpace、末尾での → と Delete、単語が空のときのこれらのキー、Home・End のくり返しは何も変えない。登録していないときの ←/→/Home/End/Delete の扱い（アプリに渡す）は変わらない。これらを、隔離した fcitx5 の E2E で、ポップアップの文字列とカーソルの位置として確かめる。
2. 登録中に、ローマ字の打ちかけ、または変換の表示・候補の選択中のときは、←/→/Home/End/Delete は何もしない。単語・打ちかけ・候補・カーソルのどれも変わらず、何も確定しない。
3. Enter で、カーソルの位置に入れた文字を含めて、ポップアップに見えている単語どおりに登録される（登録した語が、その読みの第1候補になる）。Esc・Ctrl-G で登録をやめると、今までどおり登録前の表示に戻る。登録の中でさらに登録したとき（入れ子）は、段ごとに自分のカーソルを持ち、内側で登録を終えた語は外側の段のカーソルの位置に入って、外側のカーソルはその語の後ろに移る。
4. project Verify（`tools/tests`・cargo test・`cargo clippy --all-targets -- -D warnings`・`cargo fmt --check`・ctest・`e2e/` の pytest）が、レビュー対象 HEAD ですべて通る。

## Edge coverage

| Edge | Criterion | Category | Disposition | Detail |
|------|-----------|----------|-------------|--------|
| E1 | SC1 | boundary | criterion SC1 | 先頭での ← と BackSpace、末尾での → と Delete は何も変えない |
| E2 | SC1 | empty | criterion SC1 | 単語が空のときの ←/→/Home/End/Delete は何も変えない |
| E3 | SC1 | encoding | held-out | カーソルは1文字（Unicode のコードポイント）単位で動く（「日本語」なら位置は 0〜3）。fcitx5 の `Text::setCursor` にはその位置までの UTF-8 のバイト数に直して渡す。漢字・かな・全角記号・絵文字（例: 「日本語」「かな」「＃」「😀」を混ぜた単語）で、移動・挿入・削除・表示のカーソルが崩れないことを、名前を付けた隠しテストで固定する |
| E4 | SC3 | adjacency | criterion SC3 | 入れ子で内側の登録を終えた語は、外側の段のカーソルの位置に入り、外側のカーソルはその語の後ろに移る |
| E5 | SC3 | ordering | criterion SC3 | 途中に入れてから Enter すると、見えている単語のとおりに登録される |
| E6 | SC1 | idempotency | criterion SC1 | Home・End をくり返しても、2回目以降は何も変えない |
| E7 | SC2 | none | dismissed | SC2 は状態ごとの挙動を述べるだけで、境界・空・文字の単位になる値を持たない（それらは SC1 の E1〜E3 が持つ） |
| E8 | SC4 | none | dismissed | コマンドの合否だけで、境界になる値が無い |

## Prohibitions

| Prohibition | Criterion | Must not | Disposition | Detail |
|-------------|-----------|----------|-------------|--------|
| N1 | SC1 | 登録していないときの ←/→/Home/End/Delete の扱い（アプリに渡す）を変えること | criterion SC1 | 既存の E2E と単体テストの期待値が変わらず、登録外でこれらのキーがアプリに渡ること |
| N2 | SC2 | ←/→ などを押したときに、ローマ字の打ちかけや変換候補を黙って確定すること | criterion SC2 | |
| N3 | SC3 | 既存の C ABI 関数の型や意味を変えること（新しい関数を足すのはよい） | judgment | 公開する libsekka の利用者を壊さない。cbindgen のヘッダーの差分が追加だけか、既存の関数の型と意味が変わっていないか |
| N4 | SC4 | `dbus-run-session` を使うこと、`~/.config/fcitx5` に書き込むこと | judgment | E2E が `e2e/conftest.py` の隔離ハーネスだけを通っているか |

## Scope: in

- 登録中の単語にカーソルを持たせる（libsekka の `RegistrationSession`）。←/→/Home/End での移動、カーソル位置への挿入、BackSpace・Delete、入れ子の段ごとのカーソル。
- カーソルの位置を fcitx5-sekka に渡す C ABI の追加と、ポップアップでの表示（バイト数への変換）。
- 単体テスト（Rust・`capi.rs`）、ctest、隔離 fcitx5 の E2E。
- DOCS-AUDIT で fix-doc と裁定した文書の食い違い（queue #1〜5・7・9・10・12・14・15）の修正。計画の段階で task に組み込む。

## Scope: out (vetoes)

- Emacs 風の Ctrl-B/F/A/E での移動 — 「D1-D4: 全部 recommended」で D1 (b) を選んでいない。
- 打ちかけ・変換中に ← などを押したとき、先に確定してから動く挙動 — 同じく D3 (b) を選んでいない。
- 公開ミラーへの push、公開タグ、GitHub Release — D4 (a)（ship の後に別の作業として 0.7.1 を出す）。
- Henka の xfail（SymSpell の件数上限、D-97）、Meta・Hyper（C18）、ローマ字の残り（C3・C5）、ツールチェーンの版の固定 — 今回の目標に入れていない。
- 登録していないときの ←/→/Home/End/Delete の扱いの変更（N1）。
- `.planning/`・`specs/` の書き換え（凍結した履歴）。

## Constraints

- 検証の安全: 「`dbus-run-session`は…**使用禁止**」、「ユーザーの実デスクトップfcitx5設定を書き換えない」、D-156「`~/.config/fcitx5` には一切書き込まない」。E2E は `e2e/conftest.py` の隔離ハーネスだけで行う。
- 言語: 文書・モノレポのコミット・`e2e/`・`tools/tests` は日本語。公開サブツリー（`libsekka/`・`fcitx5-sekka/`）内のコメントは英語。
- integration は pull-request。PR は merge commit か rebase merge で取り込む。
- FFI 境界規約（憲章）: 関数名は `sekka_` 接頭辞、パニックは `catch_unwind` で捕まえる、ヘッダーは cbindgen。
- 本家 Sekka は判断材料: 登録は Emacs のミニバッファ（`emacs/sekka.el:686` の `read-string`）でカーソルを自由に動かせる。v1.2 以降は準拠でなく、よりよい方法を選ぶ。

## Current state (brownfield only)

- **What exists**: 0.7.0（`0743166`、M003 出荷後）。Rust の libsekka（状態機械・ローマ字・候補・辞書・C ABI）と、その上の薄い C++ の fcitx5 アドオン、隔離 fcitx5 に DBus で接続する pytest の E2E。cargo test 517（1 ignored）、ctest 85/85、`tools/tests` 60、E2E 244 passed + 1 xfailed。ルート CI に tools-tests と e2e のジョブがあり緑。
- **Must not break**: 登録の既存の挙動（Ctrl-R での開始、Enter での登録、Esc・Ctrl-G での取り消し、入れ子、REG-02 の「登録中はアプリに何も渡さない」）、登録外のキーの扱い、既存の C ABI、既存テストの期待値。
- **Doc-vs-code rulings**: DOCS-AUDIT の User rulings 表のとおり。queue #1〜5・7・9・10・12・14・15 は fix-doc、#6・8・11・13 は accept-drift。原文: 「D1-D4: 全部 recommended   R1-R7: 全部 recommended」。
- **Ground truth**: `.project/research/evidence-codebase.md`, `.project/research/DOCS-AUDIT.md`

## Risks

- fcitx5 の `Text::setCursor` はバイト単位で、文字単位のカーソルからの換算を誤ると多バイト文字で表示が崩れる（E3）。
- 入れ子の登録で、内側の結果を外側のカーソルの位置に入れる処理（`absorb_registration_output`）が、今の末尾追加を前提にしている。
- アプリが client preedit に対応しない場合の表示経路（`sekka.cpp:388-400`）も、カーソルの表示を合わせる必要がある。

## Open questions

- なし

## Corrections
