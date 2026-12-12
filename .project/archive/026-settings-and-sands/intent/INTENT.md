# Intent — settings-and-sands

<!-- Written by /gsd-path-define milestone mode (brownfield) from
     .project/ROADMAP.md M026 — settings-and-sands. Program: windows-sekka
     (.project/CHARTER.md). Bound branch gsd-path/M026. -->

Lane: milestone   <!-- ROADMAP.md の承認済みの M026 から導いた。entry の Open questions は None なので、research・decide を経ずに plan に進む。 -->

Review panel: off   <!-- CHARTER.md の Review panel: off を写した。 -->

Finding skeptics: off

Surfaces: 設定のダイアログ, Win11 仮想環境のメモ帳, Win11 仮想環境の Edge

## Summary

Windows 版に設定ファイル `%APPDATA%\Sekka\config.json` と設定のダイアログ（Rust の別の exe）を足し、
fcitx5-sekka と同じ8項目（DictionaryPath・UserDictionaryPath・TriggerKey・SandS・StickyShiftKey・
HintKey・SelectionKeys・CandidateLayout）を編集して保存すると、辞書サーバが読み直して次の打鍵から
効くようにする。SandS と sticky shift をメモ帳と Edge で Linux 版と同じ結果で使えるようにし、そのために
libsekka の C ABI にキーの文字列（`Control+j`）を読む関数と、SandS の Space の単独タップのような離しの
時点の転送を文字の確定に替える設定（既定は off、fcitx5-sekka は使わない）を足す。program
「windows-sekka」の4番目の milestone（ROADMAP.md M026）で、インストーラは M027、公開と README は M028。

## Problem

M025 までの Windows 版は設定を持たない。辞書サーバは設定ファイルを読まず、変換キー・SandS・sticky・
選択キーは libsekka の新しい context の既定（Ctrl+j・off・off・`asdfjkl`）のまま、ヒントのキーは
`session.rs` の定数 `;` を当てるだけで、候補ウィンドウは縦並びだけ。利用者は変換キーを変えられず、
CHARTER の program の成功基準 2（SandS・sticky shift を含む操作表が Linux と同じ）と 4（設定のダイアログで
変えた変換キーがすぐ効く）を満たせない。さらに SandS を on にしても、Space の単独タップは libsekka が
離しの時点で「Space を届けて」と返すだけで、TSF ではキーの押しを後から送り返せないため空白が入らない。

## Users

作者（唯一のメンテナ、日本語話者、Linux と Rust と C++ に通じる）。この milestone の Windows の成果を使うのは
作者が Windows 11 / x64 の仮想環境（WinBoat、UAC が切れている）で手で確かめるときだけで、一般の利用者に
配るのは M027（インストーラ）と M028（公開）から。Linux の利用者には何も変わらない。

## Success criteria

1. 設定のダイアログで変換キーを Ctrl-J から別のキー（例: Ctrl-O）に変えて保存すると、メモ帳を開き直さずに次の打鍵から `Kanji` + 新しいキー → 漢字 になり、Ctrl-J では変換されない。辞書のパスを変えて保存したときも次の打鍵から新しい辞書で変換し、開けないパスのときは前の辞書のまま変換を続けて利用者に知らせる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残す。
2. 設定のダイアログで SandS を ON にすると、メモ帳と Edge で、スペースを押したまま `k` → スペースを離す → `anji` + Ctrl-J → 漢字、スペースだけを押して離す → 空白が1つ入る（押しっぱなしのリピートでも1つ）、が fcitx5-sekka の README の SandS の節と同じ結果になる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残す。
3. 設定のダイアログで sticky shift のキーを設定すると、メモ帳と Edge で、そのキー → `kanji` + Ctrl-J → 漢字、そのキーを2回 → そのキーの文字が1つ入る、が fcitx5-sekka の README の sticky shift の節と同じ結果になる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残す。
4. 設定のダイアログで選択キーを数字に、候補の配置を横に変えると、次の候補ウィンドウから1ページ10件・数字のラベル・横並びになり、横並びでも候補をクリックで選べる。ヒントのキーを空にするとヒントの絞り込みが効かなくなる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残す。
5. 設定ファイルが無い状態では fcitx5-sekka と同じ既定値で動き、ダイアログで保存すると `%APPDATA%\Sekka\config.json` ができる。ダイアログは不正な値を保存しない。手で書いた不正な値（読めないキーの文字列・範囲外の選択肢・壊れた JSON）は、その項目（壊れた JSON は全項目）が既定値に戻され、接続中の TIP が次の打鍵で入力位置の近くのポップアップに日本語の1行で1回知らせる（同じ知らせは直すまで繰り返さない）。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残す。
6. `capi.rs` の単体テストがキーの文字列の読み取りと、離しの時点の転送を文字の確定に替える設定を確かめ、Windows の CI のジョブ（設定の読み込み・読み直し・不正な値・SandS・sticky shift の打鍵列を含むサーバの統合テスト）と Linux の既存の CI のジョブ（fcitx5-sekka の GoogleTest と E2E を含む）が緑のまま。

## Edge coverage

<!-- 裁定: 「承認（問い1〜7・#1〜#6・E1〜E16・N1〜N8 はすべて推奨どおり）」（2026-12-11）。 -->

| Edge | Criterion | Category | Disposition | Detail |
|------|-----------|----------|-------------|--------|
| E1 | SC1 | empty | held-out | 変換キーの集合が空（全部消した、または全部読めない）は不正として既定（Ctrl+j）に戻し、SC5 の知らせを出す（libsekka の `sekka_context_set_trigger_keys` が 0 を返す既存の扱いのまま）。サーバの統合テストで縛る |
| E2 | SC1 | adjacency | held-out | 変換キーの集合に2つ以上のキーを入れると、どれでも変換できる（fcitx5 の KeyList と同じ）。変換キー・ヒントのキー・sticky のキー・選択キーが重なったときの優先は libsekka のまま（sticky がヒントより優先、README）。サーバの統合テストの打鍵列で縛る |
| E3 | SC1 | concurrency | held-out | 打鍵の途中（プリエディットがある・Space を押している・sticky の待ち）に保存したとき、プリエディットは残り、押している Space と sticky の待ちは捨てられる（既存の設定関数の doc のまま、fcitx5-sekka の `reloadConfig` と同じ）。サーバの統合テストで縛る |
| E4 | SC1 | concurrency | held-out | 辞書のパスを変えて保存したとき、新しいパスで開けなければ前の辞書のまま続け、SC5 と同じ経路で1回知らせる（SC1 に明記）。辞書の開き直しの間に来た打鍵の扱いと上限 100ms との関係は plan で決め、サーバの統合テストで縛る |
| E5 | SC2 | idempotency | criterion SC2 | Space の押しっぱなしのリピートでも空白は1つ（SC2 に明記） |
| E6 | SC2 | ordering | held-out | Space を押したまま英字以外のキー（Enter・数字・記号）を押したとき、Space の単独タップの判定（間に他のキーが入れば空白を出さない）、プリエディットがあるときの Space のタップは、Linux と同じ（libsekka のまま）。文字の確定に替えるのは離しの時点の転送だけで、押しの時点の転送（sticky の後の未消費のキー・Tab・Enter など）は従来どおり素通し。`capi.rs` の単体テストとサーバの統合テストの打鍵列で縛る |
| E7 | SC2 | concurrency | held-out | CUAS の文脈（Notepad++ の 32 ビット版）での Space のタップは、手順書に記録だけの行として足す（合否は M027 の通しの確認で問う）。文字の確定は composition の確定として書かれ、M025 の案B のキーの返却には乗らない |
| E8 | SC3 | adjacency | held-out | sticky のキーの直後の BackSpace は sticky の取り消しだけ、sticky のキーをヒントのキーと同じにしたときは sticky が優先（README の sticky shift の節のまま、libsekka）。サーバの統合テストの打鍵列で縛る |
| E9 | SC3 | encoding | held-out | キーの文字列の読み取りは fcitx5 の書き方に合わせる: 修飾は `Control`・`Alt`・`Shift`・`Super` を `+` でつなぎ、キー名は xkb の名前（`a`〜`z`・`0`〜`9`・`semicolon`・`space`・`Return`・`F1` など）。受ける名前の範囲は、TIP が Windows の仮想キーから keysym に読み替えられるキー（`keysym_from_windows_key` の表）全部。読めない文字列は不正（SC5）。`Control+j`・`semicolon`・`Shift+space`・大小の違う名前の例を `capi.rs` の単体テストで縛る |
| E10 | SC4 | boundary | criterion SC4 | 数字の選択キーで1ページ10件（SC4 に明記）。最後のページが10件未満のときのラベルとページ送りは libsekka のまま |
| E11 | SC4 | boundary | held-out | 横並びのクリックの当たり判定は x 座標で候補を引き、候補と候補の間・ページの表示の上では何も選ばない。ポップアップのヒットテストの単体テストで縛る |
| E12 | SC4 | empty | criterion SC4 | ヒントのキーが空ならヒントの絞り込みは効かない（SC4 に明記）。空は不正ではない |
| E13 | SC5 | empty | held-out | 設定ファイルが無い・0 バイト・JSON として壊れている: 無いときは既定値で知らせない。0 バイトと壊れた JSON は全項目を既定値にして知らせる。項目が欠けているときはその項目だけ既定値で知らせない。サーバの設定の読み込みの単体テストで縛る |
| E14 | SC5 | encoding | held-out | UTF-8 の BOM 付きのファイルも読める。辞書のパスに日本語や空白を含んでもそのまま使う。知らない項目名は無視する（知らせない）。サーバの設定の読み込みの単体テストで縛る |
| E15 | SC5 | concurrency | held-out | ダイアログは同じフォルダの一時ファイルに書いてから置き換えるので、サーバが読むのは前か後の完全な内容だけ。ダイアログを2つ開いて保存したときは後の保存が勝つ。保存の知らせがサーバに届かなかった（サーバが居ない）ときは、次にサーバが起きたときに読む。サーバの設定の読み込みの単体テストで縛る |
| E16 | SC6 | concurrency | held-out | プロトコルの版を上げたとき（3→4）、サーバは前の版のクライアントにエラーの応答を返し、TIP は版の違いを M023 の知らせ（つながらない）として見せる（黙って失敗しない）。サーバの統合テストで縛り、手順書に TIP（x64・x86）とサーバを入れ替える順を書く |

## Prohibitions

<!-- 裁定: 「承認（問い1〜7・#1〜#6・E1〜E16・N1〜N8 はすべて推奨どおり）」（2026-12-11）。 -->

| Prohibition | Criterion | Must not | Disposition | Detail |
|-------------|-----------|----------|-------------|--------|
| N1 | SC4 | 横並びの候補ウィンドウが候補を並べ替える・絞り込む・省く（libsekka の結果を改変する） | judgment | TIP が横並びでも libsekka の候補・ページ・ラベルをそのまま写し、並べ替え・絞り込みのコードが無いことを最終レビューがコードで確かめる（憲章 III、CHARTER veto 3） |
| N2 | SC5 | 設定の値・不正な値の知らせ・打鍵をファイル・ログ・ネットワークに出す | judgment | ダイアログ・サーバ・TIP に、`config.json` の保存とパイプとポップアップ以外の出力（ログ・別のファイル・ネットワーク）が無いことを最終レビューがコードで確かめる（憲章 III の Windows の知らせの規定、M023〜M025 の N2 を引き継ぐ） |
| N3 | SC5 | 不正な値を黙って既定値に戻す・黙って無視する | criterion SC5 | SC5 の「接続中の TIP が次の打鍵で…1回知らせる」で縛る（サイレント障害の禁止、憲章 III） |
| N4 | SC2 | SendInput などでキーを注入する | judgment | windows-sekka に `SendInput`・`keybd_event` の呼び出しが無いことを最終レビューが確かめる（ROADMAP の Scope: in「SendInput の注入は使わない」） |
| N5 | SC5 | TIP（ストアアプリの中を含む）が設定ファイルやレジストリを読み書きする | judgment | 設定ファイルを読むのはサーバだけで、TIP は候補の配置などをサーバの応答で受け取ることを最終レビューがコードで確かめる（ROADMAP、M025 の N4 を引き継ぐ） |
| N7 | SC1 | OS が先に取るキー（Win キーとの組み合わせ・Alt+Tab・Ctrl+Alt+Del など）を変換キーとして黙って保存し、効かない変換キーにする | judgment | ダイアログのキーの捕捉が、OS が先に取るキーを受け付けないか、受け付けたときに効かないことを表示することを最終レビューがコードと手順書で確かめる |
| N8 | SC3 | sticky のキーにしたキーの文字を打てなくする | criterion SC3 | SC3 の「そのキーを2回 → そのキーの文字が1つ入る」で縛る |
| N6 | SC6 | libsekka に足す設定やキーの読み取りで fcitx5-sekka の挙動を変える | judgment | 足す設定の既定は off で fcitx5-sekka は呼ばず、`fcitx5-sekka/` に差分が無い（あれば挙動を変えないこと）を最終レビューが確かめる（CHARTER veto 1・2） |

## Scope: in

- libsekka の C ABI に足す関数（既存の関数は変えない）: キーの文字列（fcitx5 と同じ `Control+j` の書き方）を (keysym, modifiers) に読む関数（E9）と、離しの時点の転送（SandS の Space の単独タップ）を文字の確定に替える設定（既定は off、`query_key_event` の写しにも渡して Test 段と本番段の答えを揃える、fcitx5-sekka は使わない）。`capi.rs` の単体テストを付ける（問い 1 の (a)・問い 4 の (a)）
- 設定ファイル `%APPDATA%\Sekka\config.json`（UTF-8 の JSON、serde_json）。8項目（DictionaryPath・UserDictionaryPath・TriggerKey の集合・SandS・StickyShiftKey・HintKey・SelectionKeys・CandidateLayout）、既定値は fcitx5-sekka と同じ。読むのはサーバだけで、TIP は候補の配置などをサーバの応答で受け取る
- サーバの読み直し: 設定の保存をパイプで知らせると、サーバが全 context に既存の設定関数と足した関数で当て直す（fcitx5-sekka の `reloadConfig` と同じ型）。辞書のパスが変わっていれば辞書を開き直し、開けなければ前の辞書のまま続ける（問い 5 の (a)、E4）。不正な値は既定値に戻す
- 不正な値の知らせ: ダイアログは不正な値を保存しない。サーバは読み込み・読み直しで見つけた不正な値を接続中の TIP にプロトコルで送り、TIP は M023 の知らせのポップアップに1回出す（問い 2 の (a)）
- プロトコルの版を 4 に上げる（設定の読み直しの要求・候補の配置・接続中の知らせ）。手順書に TIP（x64・x86）とサーバを入れ替える順を書く（問い 3 の (a)、E16）
- 設定のダイアログ: Rust の別の exe（`embed-resource` の `.rc` のダイアログリソースと `DialogBoxParamW`）で8項目を編集し、一時ファイルと置き換えで保存して、サーバに読み直しを知らせる。キーの欄は「キーを押して設定」の捕捉を自前で作る。Linux の `cargo test --workspace` と手元の clippy が通るよう imm-probe と同じく非 Windows の分岐を持つ
- 候補ウィンドウの横並び: 描画・寸法・クリックの当たり判定を横にも作る（E11）
- SandS と sticky shift: Windows で転送を文字の確定に替える設定を on にし、SendInput の注入は使わない。この milestone の最初に、メモ帳と Edge で Space の単独タップの結果が Linux と同じかを確かめる
- サーバの統合テストに設定の読み込み・読み直し・不正な値・SandS・sticky shift の打鍵列を足す。手確認の手順書に設定のダイアログと SandS・sticky shift と横並びの行、プロトコルの入れ替えの順を足す
- 設定ファイルの書き方と8項目を `windows-sekka/docs/` の日本語の文書に書く（問い 6 の (a)。日英の README は M028）
- 文書の直し（DOCS-AUDIT の裁定）: 憲章の windows-sekka の記述を x64 と x86 の TIP に直す（#1〜#3、PATCH 改訂）、`CLAUDE.md` の構成の表を直す（#4）

## Scope: out (vetoes)

- Linux 版（fcitx5-sekka）の挙動と E2E を壊すこと — 「2. 3つとも残す」（2026-12-08、CHARTER veto 1）
- libsekka の C ABI の既存の関数の形を変えること（足すことだけを許す） — 「2. 3つとも残す」（2026-12-08、CHARTER veto 2）
- 変換の処理を Windows 側に複製すること（要る判断は libsekka へ移す）。候補の並び替えや絞り込みを windows-sekka で行うこと — 「2. 3つとも残す」（2026-12-08、CHARTER veto 3、憲章 III）
- スタートメニューのショートカットとインストーラからの導入（M027。この milestone では exe を直接起こす）
- HKCU のレジストリや TOML での設定（SYNTHESIS で落とした案）、fcitx5-sekka の8項目より項目を増やすこと
- テキストでない場所（Edge のページのスクロールなど）での Space タップ（SYNTHESIS「キーを送り返せないことへの対応」で受け入れた差）
- windows-sekka の README（日英）と公開ミラー、libsekka と windows-sekka の版上げと依存タグの更新（M028。libsekka 0.14.0 は未公開なので、足す関数はそのまま 0.14.0 に入る。問い 7 の (a)）

## Constraints

- CHARTER.md の Constraints をすべて引き継ぐ（置き場所 `windows-sekka/`、憲章の改訂は PR でメンテナ全員一致、確認は作者の Windows 11 / x64 の仮想環境で手で・Office 無し、期限なし、言語の規則、統合は `gsd-path/M026` から `master` への PR、版上げは機能の milestone の最後の task、Linux の既存のゲートは緑のまま、性能 100ms）。
- program の SYNTHESIS.md の決定に従う（設定ファイルの形式と置き場所、設定のダイアログの作り方、キーを送り返せないことへの対応、プロセス構成、GDI の自前のポップアップ、`[patch]`、自動テストの方法など）。
- この開発環境は Linux（NixOS）だけで、Windows のビルドとテストの合否は GitHub Actions の `windows-latest` が正。gsd-path/M026 の push はガードが止めるので、Windows の CI は M023〜M025 と同じく使い捨てのブランチと draft PR で回す（LESSONS 023）。wave review は Windows の CI の run が結論を出してから判定する（LESSONS 024）。
- 作者の仮想環境は UAC が切れていて、アプリは High で動く。
- 手確認の証拠（SC1〜SC5）は作者が仮想環境で行い、結果を作者の報告をもとに手順書の記録欄（md）に書く（M025 の「記録は今回の結果を元にmdファイルを編集したまえ」に倣う）。
- 憲章の改訂（#1〜#3）の承認は、M024 と同じく PR のコメントに残す。
- TSF のテスト用ホストは M023 で崩れた（前提 A7）。ゲートに入れず記録だけのまま。

## Current state (brownfield only)

- **What exists**: libsekka 0.14.0（未公開）に SandS・sticky・変換キーの集合・ヒントのキー・選択キーの設定関数があり、SandS の auto-repeat の吸収と Space の単独タップの判定もある。ただし単独タップは離しの時点の転送（`forward_key`）で返り、TSF では空白にならない。キーの文字列を読む関数は無い。windows-sekka はプロトコル版 3、サーバは設定ファイルを読まずヒントのキー `;` だけを当て、読み直し・辞書の開き直しの入口は無い。知らせは接続時の `Hello` の notice だけ。候補ウィンドウは縦並びだけで、クリックは y 座標で引く。設定の exe・`embed-resource`・windows-sekka の README は無い。windows-sekka は公開タグ v0.13.0 に依存し、モノレポでは `[patch]` で手元の libsekka を使う。
- **Must not break**: Linux 版（fcitx5-sekka）の挙動と E2E、C ABI の既存の関数の形（CHARTER vetoes 1・2）、M023〜M025 で確かめた Windows の挙動（変換と確定・素通しと順序・サーバの起動と知らせ・候補ウィンドウ・選び直し・ヒント・単語登録・x86 の TIP・CUAS でのキーの返却、手順書の M023〜M025 の表）。
- **Doc-vs-code rulings**: 「承認（問い1〜7・#1〜#6・E1〜E16・N1〜N8 はすべて推奨どおり）」（2026-12-11）— #1〜#3 憲章の「x64 の TIP」「（後のmilestoneの）32ビット」（fix-doc、PATCH 改訂 6.2.2、承認は PR のコメント）、#4 `CLAUDE.md` の構成の表（fix-doc）、#5・#6 手順書の M023 の記録欄と前提 A1〜A9 の結果が空（accept-drift、M025 の #6 と同じく作者の記録として受け入れる）。DOCS-AUDIT の User rulings に記録した。
- **Define rulings on the mapper's open questions**: 「承認（問い1〜7・#1〜#6・E1〜E16・N1〜N8 はすべて推奨どおり）」（2026-12-11）— 問い 1 (a) 文字の確定に替えるのは離しの時点の転送だけ、問い 2 (a) ダイアログは不正値を保存せず手書きの不正値はサーバが TIP に送ってポップアップで1回知らせる、問い 3 (a) プロトコルを版 4 に上げ入れ替えの順を手順書に書く、問い 4 (a) fcitx5 の書き方で TIP が読み替えられるキー全部の名前を読み読めないものは不正、問い 5 (a) 辞書のパスも読み直しで開き直し開けなければ前の辞書のまま知らせる、問い 6 (a) 設定の文書は `windows-sekka/docs/` の日本語で README は M028、問い 7 (a) 版上げなし（0.14.0 は未公開）。Scope: in と SC1・SC4・SC5・E4・E9・E16 に反映した。
- **Ground truth**: `.project/research/evidence-codebase.md`, `.project/research/DOCS-AUDIT.md`

## Risks

- Space の単独タップを文字の確定で出す方式がメモ帳か Edge で Linux と違う結果になると、キーの送り返しの決定を作り直すことになる（SYNTHESIS confidence medium）
- 変換キーにアプリのショートカットと競合するキーを選ばれたときの扱い（憲章 III の「グローバルデフォルトと競合しない」の Windows での意味）
- キーの文字列の読み取りが fcitx5 の書き方と少しでも違うと、Linux と Windows で同じ設定が別のキーになる
- 辞書の開き直しを owner スレッドの列に積むと、その間の打鍵が上限 100ms を超えうる（LESSONS 024）
- プロトコルの版上げで、TIP とサーバを入れ替えるまで「つながりません」になる
- `embed-resource` が Linux の `cargo test --workspace`・手元の clippy の build script で通らない
- 範囲が広い（libsekka の C ABI・設定ファイル・サーバの読み直し・プロトコル・ダイアログの exe・横並び・SandS と sticky・手順書と文書）

## Open questions

- None

## Corrections

<!-- Verbatim user corrections. Append-only, numbered from C1. -->
- C1 2026-12-11: 「承認（問い1〜7・#1〜#6・E1〜E16・N1〜N8 はすべて推奨どおり）」— 問い 1〜7 を (a)、DOCS-AUDIT #1〜#4 を fix-doc・#5・#6 を accept-drift、Edge coverage E1〜E16 と Prohibitions N1〜N8 を推奨の裁定のとおり確定し、INTENT を承認。
