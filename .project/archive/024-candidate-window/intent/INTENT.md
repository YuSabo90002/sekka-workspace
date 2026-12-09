# Intent — candidate-window

<!-- Written by /gsd-path-define milestone mode (brownfield) from
     .project/ROADMAP.md M024 — candidate-window. Program: windows-sekka
     (.project/CHARTER.md). Bound branch gsd-path/M024. -->

Lane: milestone   <!-- ROADMAP.md の承認済みの M024 から導いた。entry の Open questions に RESEARCH が1つあるので、research・decide を経て plan に進む。 -->

Review panel: off   <!-- CHARTER.md の Review panel: off を写した。 -->

Finding skeptics: off

Surfaces: Win11 仮想環境のメモ帳, Win11 仮想環境の Edge

## Summary

libsekka にページとラベルの組み立てと sticky・ヒントのキーの判断（とプリエディットの状態の問い合わせ）を移し、
fcitx5-sekka をそれと M023 の変換キーの判定込みの入口に乗り換えたうえで、Windows に表示属性と自前の候補
ウィンドウとリアルタイムのガイドを足す。選び直し・文字種の切り替え・取消・ヒントの絞り込みが、仮想環境の
メモ帳と Edge で Linux 版（fcitx5-sekka の README）と同じ結果になる。program「windows-sekka」の2番目の
milestone（ROADMAP.md M024）で、単語登録の表示・設定・インストーラ・公開は後の milestone に回す。

## Problem

M023 で Windows でも `Kanji` + Ctrl-J → 漢字 の第1候補の変換と確定はできるが、候補ウィンドウが無いので
第2候補以降を選べず、選び直し・ヒントの絞り込みが使えない。プリエディットの見た目（下線）も無く、入力中と
変換対象の区別がつかない（M023 の手確認で作者が指摘）。また fcitx5-sekka には変換キーの判定・ページと
ラベルの組み立てなどの判断が残り、libsekka を唯一の判断の場にする program の方針（SYNTHESIS B1〜B6）と
食い違っている。Windows で同じ判断を複製しないために、先に libsekka へ移す。

## Users

作者（唯一のメンテナ、日本語話者、Linux と Rust と C++ に通じる）。この milestone の Windows の成果を使うのは
作者が Windows 11 / x64 の仮想環境（WinBoat、UAC が切れている）で手で確かめるときだけで、一般の利用者に
配るのは M027（インストーラ）と M028（公開）から。fcitx5-sekka の乗り換えは Linux の既存の利用者にも届くが、
挙動は変えない。

## Success criteria

1. 仮想環境のメモ帳で `Kanji` + Ctrl-J + Ctrl-J を打つと、プリエディットの近くに候補ウィンドウが出て、既定の選択キー `a` `s` `d` `f` `j` `k` `l` のラベルが付いた1ページ7件の候補が縦に並び、1ページ目の先頭を選んでいる。ラベルのキーを押すとそのページのその位置の候補が確定し、改行は入らない。候補をマウスでクリックしてもその候補が確定する。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。
2. メモ帳と Edge で、候補ウィンドウの表示中に Ctrl-J・Ctrl-N（最後の次は最初）・Ctrl-P（最初の前は最後）・Enter（確定して改行）・Esc と Ctrl-G（選び直しを始める前の候補に戻る）・BackSpace（候補ウィンドウを閉じてローマ字の最後の1文字を消す）・Ctrl-A・Ctrl-U・Ctrl-I・Ctrl-K・Ctrl-L・Ctrl-E（漢字・ひらがな・カタカナ・カタカナ・半角英字・全角英字の候補）が、fcitx5-sekka の README の選び直しの操作表と同じ結果になる。第1候補の表示中の `Kanji` Ctrl-J Ctrl-K → カンジ も同じになる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。
3. メモ帳と Edge で、`Kandou;aida` + Ctrl-J → 間道 と、`Kandou` Ctrl-J の後に `;aida` + Ctrl-J → 間道、その途中の Esc で 感動 に戻ることが、fcitx5-sekka の README と同じ結果になる（Windows のヒントのキーは、M026 の設定までサーバの定数 `;` を接続ごとに libsekka に渡す）。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。
4. メモ帳と Edge で、入力中のプリエディットと変換対象のプリエディットの見た目（表示属性）が違い、リアルタイムのガイドが出て時間で消える。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。
5. Edge で候補ウィンドウがフォーカスを奪わず、候補を選ぶ間（ラベルのキー・Ctrl-N・Ctrl-P・クリック）も入力欄のフォーカスが保たれる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。
6. fcitx5-sekka が新しい入口とページ・ラベル・sticky とヒントのキーの関数に乗り換えた後で、`fcitx5-sekka/src/` に次の判断が残っていない: 変換キーの集合との比較（変換キーの判定）、`space_is_trigger`、SandS の Space の先回し、sticky・ヒントのキーの修飾付きを 0 に落とす判断、候補のページの先頭・件数の計算とラベルの組み立て（最終レビューがこの5つを `fcitx5-sekka/src/` で探し、該当する処理が libsekka の関数の呼び出ししか無いことを確かめる）。そのうえで `e2e/` の既存のテストが期待値を変えずに全部通り、Linux の既存の CI のジョブが緑のまま。
7. `capi.rs` の単体テストが足したページ・ラベル・キー・プリエディットの状態の関数を確かめ、Windows の CI のジョブ（候補のページ・ラベル・選び直し・文字種・ヒントの打鍵列を含むサーバの統合テスト）が緑。
8. libsekka と fcitx5-sekka の版が上がり、fcitx5-sekka の libsekka の要求版がそれに合い、`windows-sekka/Cargo.lock` の sekka の版も同じ版に合って Windows の CI が `--locked` で通る（`tools/bump_version.py` がこれを書き換える。windows-sekka の git 依存のタグ `v0.13.0` は M028 の公開まで据え置く）。libsekka の日英の README に C ABI の節があり、この milestone で足した関数と M023 で足した4関数（`sekka_context_set_trigger_keys`・`sekka_context_handle_key`・`sekka_context_query_key`・`sekka_keysym_from_windows_key`）が同じ内容で書かれている。

## Edge coverage

<!-- 裁定: 「承認（E1〜E15・N1〜N9 は推奨どおり）」（2026-12-09）。 -->

| Edge | Criterion | Category | Disposition | Detail |
|------|-----------|----------|-------------|--------|
| E1 | SC1 | boundary | held-out | 候補が7件に満たないページ（最後のページ・候補が1〜6件の語）は、ある候補の数だけラベルを付けて並べ、空いた位置のラベルのキーは Linux 版（libsekka のページ・ラベルの関数）と同じ扱い。`capi.rs` の単体テスト（候補 0・1・7・8・14・15 件、最後のページ）とサーバの統合テストの打鍵列で縛る |
| E2 | SC1 | adjacency | held-out | 候補ウィンドウはプリエディットの近く（`GetTextExt` の矩形の下、入らなければ上）に出し、モニタの作業領域からはみ出さないよう収める。置き場所を決める純粋な関数の単体テスト（画面の右端・下端・複数モニタの境目）で縛る |
| E3 | SC1 | encoding | dismissed | 候補の文字列はサーバが UTF-8 で送り、TIP は UTF-16 に変えて GDI に渡すだけで、長さ・位置の計算に文字数を使わない（幅は GDI が測る）。サロゲート対の換算は M023 の E3 の換算関数で縛り済み |
| E4 | SC2 | ordering | criterion SC2 | Ctrl-N の最後の次は最初、Ctrl-P の最初の前は最後（SC2 に明記） |
| E5 | SC2 | empty | held-out | 候補が1件だけの語で Ctrl-N・Ctrl-P・Ctrl-J を押しても Linux 版と同じ結果（libsekka のまま）。サーバの統合テストの打鍵列で縛る |
| E6 | SC2 | idempotency | held-out | 選び直しを始める前の候補に戻った後の Esc・Ctrl-G をもう一度押したときも Linux 版と同じ結果（libsekka のまま）。サーバの統合テストの打鍵列で縛る |
| E7 | SC3 | empty | held-out | どの候補にも合わないヒント（例: `Kandou;zzzz` + Ctrl-J）は fcitx5-sekka の README と同じ結果（libsekka のまま）。サーバの統合テストの打鍵列で縛る |
| E8 | SC4 | concurrency | held-out | ガイドを消すタイマーが鳴ったとき、composition が既に終わっている・フォーカスが別の文脈に移っている場合は、どの文脈も書き換えず何もしない（別のアプリやフィールドの文字を消さない）。手順書の手確認の行（ガイドの表示中に別のアプリへ切り替える）で確かめる |
| E9 | SC4 | boundary | held-out | ガイドは libsekka の `sekka_context_guide_remaining_ms` が 0 になった時点で消え、その前に打鍵があれば新しいガイド（または無し）に置き換わる。サーバの統合テスト（残り時間の受け渡し）と手順書の手確認の行で確かめる |
| E10 | SC5 | concurrency | criterion SC5 | 候補のクリックの間もフォーカスが入力欄に残る（SC5 に明記） |
| E11 | SC6 | none | dismissed | 判断が残っていないことと既存のテストの期待値を変えないことの確認で、探す範囲（`fcitx5-sekka/src/` の5つの判断）は SC6 に書いた |
| E12 | SC7 | boundary | held-out | sticky・ヒントのキーを修飾付き（例: Ctrl+`;`）で渡すと無効（0）になり、修飾無しなら受け付ける（B4）。`capi.rs` の単体テストで縛る |
| E13 | SC7 | boundary | held-out | UI からの次ページ・前ページは最後のページの次・最初のページの前で Linux 版（fcitx5-sekka の今の動き）と同じ結果になる。`capi.rs` の単体テストで縛る |
| E14 | SC7 | concurrency | held-out | パイプのプロトコルを版 2 に上げても、サーバは版 1 のクライアントにエラーの応答を返し、TIP は版の違いを M023 の知らせ（つながらない）として利用者に見せる（黙って失敗しない）。サーバの統合テストで縛る。手確認では TIP とサーバを同じ artifact から入れ替える（Q5 の裁定） |
| E15 | SC8 | none | dismissed | 版の文字列と文書の確認で、扱うデータの形が無い |

## Prohibitions

<!-- 裁定: 「承認（E1〜E15・N1〜N9 は推奨どおり）」（2026-12-09）。 -->

| Prohibition | Criterion | Must not | Disposition | Detail |
|-------------|-----------|----------|-------------|--------|
| N1 | SC1 | 候補ウィンドウが候補を並べ替える・絞り込む・省く（libsekka の結果を改変する） | judgment | TIP とサーバが候補・ページ・ラベルを libsekka の関数の結果のまま写し、並べ替え・絞り込みのコードが無いことを最終レビューがコードで確かめる（憲章 III、CHARTER veto 3） |
| N2 | SC4 | 候補・ガイド・プリエディットの文字列をファイル・ログ・ネットワークに出す | judgment | TIP とサーバに打鍵や文字列を書き出すログ・ファイル出力・ネットワーク接続が無いこと（パイプとユーザー辞書の学習の書き込みだけ）を最終レビューが確かめる（M023 の N1 を引き継ぐ） |
| N3 | SC5 | 候補ウィンドウがアプリからフォーカスを奪う・前面のウィンドウになる | criterion SC5 | SC5 で縛る。加えて owned window・`WS_EX_NOACTIVATE`・クリックで活性化しない扱いをレビューがコードで見る |
| N4 | SC1 | UILess のアプリ（`ITfCandidateListUIElement` で pbShow が FALSE）の上に自前の候補ウィンドウを重ねて描く | judgment | pbShow が FALSE なら自前のウィンドウを描かないことを最終レビューがコードで確かめる（UILess のアプリが手元に無いため） |
| N5 | SC6 | 乗り換えのために `e2e/` や fcitx5-sekka の既存のテストの期待値を書き換えて緑にする | criterion SC6 | SC6 の「期待値を変えずに」で縛る（CHARTER veto 1） |
| N6 | SC7 | libsekka の C ABI の既存の関数の形と意味を変える | judgment | 既存の関数の名前・引数・戻り値と意味が変わっていないことを最終レビューが `capi.rs` の差分で確かめる（CHARTER veto 2、憲章の FFI 境界規約） |
| N8 | SC2 | Esc・Ctrl-G・BackSpace で、利用者が打った読みやローマ字を黙って失う（Linux 版より多く消す） | criterion SC2 | SC2 の「README の選び直しの操作表と同じ結果」で縛る（BackSpace は最後の1文字だけ） |
| N9 | SC8 | 公開していない版のタグを windows-sekka の依存に書く・公開ミラーに勝手に push する | judgment | windows-sekka の git 依存のタグが `v0.13.0` のままで、milestone のコミットに公開ミラーへの push が無いことを最終レビューが確かめる（Q3 の裁定、ROADMAP の Scope: out） |
| N7 | SC3 | ヒントのキー `;` の既定を libsekka のコンテキストの既定に入れて Linux 版の挙動を変える | judgment | libsekka の新しいコンテキストの既定（ヒント無効）が変わっていないことを最終レビューが確かめる（Q2 の裁定） |

## Scope: in

- libsekka の C ABI に足す関数（既存の関数の形と意味は変えない）: 候補のページの先頭・件数・総ページ・現在ページ・i 番目のラベル、UI からの次ページ・前ページ（B5・B6、選択キーの文字列は libsekka に渡したものだけを使う）、sticky・ヒントのキーを (keysym, modifiers) で受ける設定関数（B4、修飾付きを無効にする判断を含む）、プリエディットが入力中か変換対象（第1候補の表示中・選び直し中）かを答える状態の問い合わせ関数（Q1）。`capi.rs` の単体テストを付ける
- fcitx5-sekka を M023 の変換キーの判定込みの入口と上の関数に乗り換え、fcitx5-sekka の重複した判断（変換キーの判定・SandS の Space の先回し・`space_is_trigger`・sticky とヒントのキーの落とし方・ページとラベルの組み立て）を消す。fcitx5-sekka の手書きの C ABI の宣言を乗り換えと同時に足し、GoogleTest を足す。書き換えてよいテストは、置き換える動きを打鍵する箇所から探して plan で決める（LESSONS 010・013）
- パイプのプロトコルを版 2 にし、候補（ページの候補・ラベル・現在の位置・総ページ）・ガイドとその残り時間・プリエディットの状態・候補のクリックを運ぶ。サーバは版 1 のクライアントにエラーの応答を返す（E14）
- Windows のヒントのキー: M026 の設定まで、サーバの定数 `;` を接続ごとに `sekka_context_set_hint_key`（または足す (keysym, modifiers) の設定関数）で渡す。libsekka の新しいコンテキストの既定は変えない（Q2）
- TIP の表示属性（`GUID_PROP_ATTRIBUTE`、入力中と変換対象の少なくとも2種。どちらかはサーバ経由で libsekka の状態の問い合わせに任せる）
- 候補ウィンドウ: TIP のプロセスの中の自前の Win32 のポップアップ（owned window、`WS_EX_TOOLWINDOW`・`WS_EX_TOPMOST`・`WS_EX_NOACTIVATE`、GDI、DPI awareness は宣言しない）、`EVENT_OBJECT_IME_SHOW`・`HIDE`・`CHANGE`、`ITfCandidateListUIElement`（＋Behavior）の届け出と pbShow が FALSE なら描かないこと。ページ・ラベル・並びはサーバが libsekka の関数で組み立てたものをそのまま写す。候補のクリックでの確定
- リアルタイムのガイド: libsekka の `sekka_context_get_guide`・`sekka_context_guide_remaining_ms` の結果を、research で決める置き場所に出し、残り時間のタイマーと非同期の edit session で消す（E8・E9）（C2 により、ガイドは自前のポップアップに出し、窓のタイマーで隠すだけにする。非同期の edit session は使わない）
- 選び直し・文字種の切り替え（Ctrl-A・Ctrl-U・Ctrl-I・Ctrl-K・Ctrl-L・Ctrl-E）・取消（Esc・Ctrl-G）・BackSpace・Ctrl-N・Ctrl-P・Enter・Ctrl-M のキーがサーバへ届き、表示が写ること
- ヒントによる候補の絞り込み（既定のヒントのキー `;`、変換した後のヒントとその取消を含む、fcitx5-sekka の README の「ヒントによる候補の絞り込み」のとおり）
- サーバの統合テストに候補のページ・ラベル・選び直し・文字種・ヒントの打鍵列を足す。手確認の手順書に候補ウィンドウ・表示属性・ガイド・ヒントの行と、準備に「TIP とサーバは同じ artifact から入れ替える」を足す（Q5）
- 版上げ: milestone の終わりに `tools/bump_version.py` で libsekka と fcitx5-sekka の版を上げ、fcitx5-sekka の libsekka の要求版を合わせる。`tools/bump_version.py` に `windows-sekka/Cargo.lock` の sekka の版を合わせる処理を足す。windows-sekka の git 依存のタグ `v0.13.0` は M028 の公開まで据え置く（Q3）
- libsekka の日英の README に C ABI の節を作り、この milestone で足した関数と M023 で足した4関数を同じ内容で書く（Q4）

## Scope: out (vetoes)

- Linux 版（fcitx5-sekka）の挙動と E2E を壊すこと — 「2. 3つとも残す」（2026-12-08、CHARTER veto 1）
- libsekka の C ABI の既存の関数の形を変えること（足すことだけを許す） — 「2. 3つとも残す」（2026-12-08、CHARTER veto 2）
- 変換の処理を Windows 側に複製すること（要る判断は libsekka へ移す）。候補の並び替えや絞り込みを windows-sekka か fcitx5-sekka で行うこと — 「2. 3つとも残す」（2026-12-08、CHARTER veto 3、憲章 III）
- 単語登録の表示（M025。この milestone で決めるガイドの置き場所を流用する）
- 選択キー・候補の配置・ヒントのキー・sticky のキーを設定で変えること（M026）
- Direct2D・DirectWrite での描画（SYNTHESIS で GDI に決定）、ナレーター向けの UIA（SYNTHESIS で範囲外）
- 上げた版の公開ミラーへの push と windows-sekka の git 依存のタグの書き換え（`PUBLISHING.md` の手順で人が行う・M028。この program の成功基準に入れない）
- x86 の TIP・ストアアプリでの手確認（M025）、インストーラ・HKLM の Run・マスター辞書の同梱・計測（M027）、公開ミラー・署名（M028）

## Constraints

- CHARTER.md の Constraints をすべて引き継ぐ（置き場所 `windows-sekka/`、憲章の改訂は PR でメンテナ全員一致、確認は作者の Windows 11 / x64 の仮想環境で手で・Office 無し、期限なし、言語の規則、統合は `gsd-path/M024` から `master` への PR、版上げは機能の milestone の最後の task、Linux の既存のゲートは緑のまま、DOCS-AUDIT の裁定、性能 100ms）。
- program の SYNTHESIS.md の決定に従う（B1〜B6 の判断の libsekka への移設、GDI の自前の候補ウィンドウ、プロセス構成、`[patch]`、自動テストの方法など）。
- この開発環境は Linux（NixOS）だけで、Windows のビルドとテストの合否は GitHub Actions の `windows-latest` が正。gsd-path/M024 の push はガードが止めるので、Windows の CI は M023 と同じく使い捨てのブランチと draft PR で回す（LESSONS 023）。仮想環境での確認は作者の手による。作者の仮想環境は UAC が切れていて、アプリは High で動く。
- TSF のテスト用ホストは M023 で崩れた（前提 A7）。ゲートに入れず記録だけのまま。

## Current state (brownfield only)

- **What exists**: libsekka（crate `sekka` 0.13.0、C ABI に M023 の4関数を加えた、単体と統合で 664 通過）、fcitx5-sekka（C++ の薄い層だが変換キーの判定・SandS の Space の先回し・`space_is_trigger`・sticky とヒントのキーの落とし方・ページとラベルの組み立て（`SekkaCandidateList`）が残る）、windows-sekka（M023 の x64 の TIP と辞書サーバ、名前付きパイプのプロトコル版 1 は commit・preedit・cursor だけ、表示属性・UIElement・候補ウィンドウの土台は無く、TIP のキーの経路は全部同期でタイマーも非同期の edit session も無い、サーバはヒントのキーを設定していないので `;` で絞り込めない）。`tools/bump_version.py` は `windows-sekka/Cargo.lock` を書き換えず、windows-sekka の CI は `--locked`。libsekka の README に C ABI の節が無い。
- **Must not break**: Linux 版（fcitx5-sekka）の挙動と E2E、C ABI の既存の関数の形（CHARTER vetoes 1・2）、M023 で確かめた Windows の挙動（変換と確定・素通しと順序・サーバの起動と知らせ）。
- **Doc-vs-code rulings**: 「#1 fix-doc、#2 fix-doc、#3 fix-doc（6.2.1）、#4 fix-doc（6.2.1）、#5 accept-drift、#6 fix-doc、#7 fix-doc、#8 fix-doc」（2026-12-09）— #1 CLAUDE.md の windows-sekka「公開ミラーあり」（fix-doc）、#2 CLAUDE.md の英語のコメントの対象に windows-sekka を足す（fix-doc）、#3 憲章の構成図の「公開ミラーあり」（fix-doc、憲章 PATCH 6.2.1）、#4 憲章の「計測は M005」を M027 に（fix-doc、憲章 PATCH 6.2.1）、#5 libsekka の README の辞書の大きさ（accept-drift）、#6〜#8 手順書の旧番号 M002・M005・M006 を M024・M027・M028 に（fix-doc）。fix-doc は DOCS-AUDIT の User rulings に `planned: no` で載り、plan で取り込むかを決める。
- **Define rulings on the mapper's open questions**: 「Q1 足す、Q2 サーバの定数、Q3 Cargo.lock を合わせタグは据え置き、Q4 4関数も入れる、Q5 手順書だけ」（2026-12-09）— Scope: in と SC3・SC8・E14 に反映した。
- **Ground truth**: `.project/research/evidence-codebase.md`, `.project/research/DOCS-AUDIT.md`

## Risks

- fcitx5-sekka の乗り換えで判定やページの結果が少しでも変わると E2E が落ちる。ずれは libsekka 側で fcitx5 と同じ結果に合わせる必要がある（LESSONS 010・013）
- 候補ウィンドウの位置（`ITfContextView::GetTextExt`）が Edge とメモ帳で違う値を返し、離れた場所に出うる
- UILess のアプリが手元に無く、`ITfCandidateListUIElement` の経路を手確認で確かめにくい
- ガイドの置き場所によっては表示属性や候補ウィンドウの形が増え、M025 の単語登録の表示にも響く
- TIP にタイマーと非同期の edit session を初めて入れる。消すときの文脈の取り違え（E8）や、M023 の同期のキーの経路との競合が起きうる
- 範囲が広い（libsekka・fcitx5-sekka・プロトコル・TIP・サーバ・CI・版上げ）

## Open questions

- [RESEARCH] fcitx5 の auxUp に当たるもの（リアルタイムのガイド、M025 の単語登録の読みとプロンプト）を TSF でどこに出すか（候補ウィンドウと同じ自前のポップアップか、composition の中で表示属性を分けるか、両方か）。CorvusSKK・Mozc・SampleIME の扱いと、UILess のアプリでの扱いを比べて決める。

## Corrections

- C1 2026-12-09: 「承認（E1〜E15・N1〜N9 は推奨どおり）」— Edge coverage E1〜E15 と Prohibitions N1〜N9 を推奨の裁定のとおり確定し、INTENT を承認。
- C2 2026-12-09: 「1（ガイドはポップアップのタイマーで隠す。非同期の edit session は使わない）」— decide でガイドを composition でなく候補ウィンドウと同じ作りの自前のポップアップに出すと決めたため、Scope: in の「残り時間のタイマーと非同期の edit session で消す」を、窓のタイマーで隠すだけ（文書は書き換えず、消すための非同期の edit session は張らない）に改める。E8・E9 はそのまま。
