# Intent — tsf-walking-skeleton

<!-- Written by /gsd-path-define milestone mode (brownfield) from
     .project/ROADMAP.md M001 — tsf-walking-skeleton. Program: windows-sekka
     (.project/CHARTER.md). Bound branch gsd-path/M023. -->

Lane: milestone   <!-- ROADMAP.md の承認済みの M001 から導いた。entry の Open questions は None なので、research・decide は走らず plan に進む。 -->

Review panel: off   <!-- CHARTER.md の Review panel: off を写した。 -->

Finding skeptics: off

Surfaces: Win11 仮想環境のメモ帳, Win11 仮想環境の Edge, Windows の入力方式の一覧

## Summary

憲章を 6.2.0 に改訂したうえで、Rust の x64 の TIP と辞書サーバを仮想環境のメモ帳と Edge に通し、
`Kanji` + Ctrl-J → 漢字 の変換と確定ができる最も細い一本道を作り、program の危険な前提
（Windows での libsekka、2段のキー、素通し、パイプと AppContainer、TSF のテスト用ホスト）を実物で
確かめる。program「windows-sekka」の最初の milestone（ROADMAP.md M001）で、候補ウィンドウ・単語登録・
設定・インストーラ・公開は後の milestone に回す。

## Problem

Sekka は Linux（fcitx5）でしか使えない。公開リポジトリ `YuSabo90002/fcitx5-sekka` の issue #2
「Windows版」が出発点。Windows 版の構成（Rust の TIP＋利用者ごとの辞書サーバ＋名前付きパイプ）は
program の SYNTHESIS で決めたが、Test 段と本番段のキーの扱い、AppContainer からのパイプ接続、
libsekka の Windows でのテストなど、文書だけでは確かめられない前提が残っている。これらが崩れると
後の全 milestone に響くので、最初に実物で通す。

## Users

作者（唯一のメンテナ、日本語話者、Linux と Rust と C++ に通じる）。この milestone の成果を使うのは
作者が Windows 11 / x64 の仮想環境で手で確かめるときだけで、一般の利用者に配るのは M005（インストーラ）
と M006（公開）から。

## Success criteria

1. 改訂した憲章 6.2.0 が milestone の PR に入り、windows-sekka の列を持つ品質ゲートの表と自前の候補ウィンドウの条件付きの許可を含み、DOCS-AUDIT #1・#3・#4 が直っている。PR の履歴で憲章のコミットが `windows-sekka/` に触れる最初のコミットより前にあり、改訂へのメンテナ全員の承認が PR に記録されている（メンテナは作者ひとりなので、作者が PR のコメントに承認を書く）。DOCS-AUDIT の User rulings の #1・#3・#4 の Planned が埋まる。
2. Windows 11 / x64 の仮想環境で、手順書どおり `regsvr32` で TIP を登録すると、Windows の入力方式の一覧（設定と Win+Space）の日本語の下に Sekka が出て選べ、`regsvr32 /u` で削除すると一覧から消える。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。
3. 仮想環境のメモ帳で Sekka を選び、`kanji` + Ctrl-J → かんじ、`Kanji` + Ctrl-J → 漢字、`kanJi` + Ctrl-J → 感じ、`KAnji` + Ctrl-J → 漢字 がプリエディットに出て、続けて Enter を押すとその語が確定し、その後に改行が1つ入る。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。
4. 仮想環境の Edge のアドレスバーとページの中のテキスト欄で、成功基準 3 と同じ打鍵が同じ結果になる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。
5. メモ帳と Edge で、プリエディットがある状態で libsekka が確定して転送に回すキー（例: Tab）を押すと、プリエディットが確定してからそのキーがアプリに届く。プリエディットが無いときの Ctrl 付きのキー（例: Ctrl-S）と Alt だけのキー（例: Alt-F）は Sekka を使わないときと同じようにアプリに届く。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。
6. 辞書サーバを止めた状態でメモ帳に打つと、英字がそのまま入ってメモ帳が固まらず、サーバにつながらないことが改訂した憲章の方針どおりの形で利用者に見える。メモ帳から打ち始めるとサーバが起こされ、変換できるようになる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。
7. `capi.rs` の単体テストが、問い合わせ関数と本番の結果の一致と、キーの写像の表を確かめ、Linux と Windows の `cargo test` で緑。
8. ルート CI に libsekka の Windows のジョブと windows-sekka の Windows のジョブ（打鍵表を流すサーバの統合テストと、AppContainer の中のクライアントからの接続を含む）が加わって緑で、windows-sekka が `[patch]` で手元の libsekka を使ってビルドされている。
9. Linux の既存の CI のジョブ（cargo fmt・clippy・test、fcitx5-sekka のビルドと GoogleTest、E2E、commitlint）が緑のままで、`e2e/` と fcitx5-sekka のテストの期待値を書き換えていない。
10. この milestone の最初に確かめた前提の結果（Windows での libsekka のテスト、メモ帳と Edge での読み込み、パイプと AppContainer、AppContainer から起こした子のトークン、素通しと順序、Ctrl・Alt のキー、TSF のテスト用ホストの安定性とゲートに入れたか、Defender・SmartScreen の反応）が milestone の記録（手順書・PR）に残り、決定を作り直したものはその理由が残っている。

## Edge coverage

<!-- 裁定: 「1. 推奨どおり」（2026-12-08）。 -->

| Edge | Criterion | Category | Disposition | Detail |
|------|-----------|----------|-------------|--------|
| E1 | SC1 | ordering | criterion SC1 | 憲章のコミットが `windows-sekka/` に触れる最初のコミットより前（SC1 に明記） |
| E2 | SC2 | idempotency | held-out | `regsvr32` を2回続けても一覧の Sekka は1つ、登録していない状態の `regsvr32 /u` は失敗のダイアログを出しても一覧と他の IME を変えない。手順書の手確認の行で確かめる |
| E3 | SC3 | encoding | held-out | プリエディットのカーソルは UTF-8 のバイト位置から UTF-16 の位置に換算し、サロゲート対（例: `𠮟`）の後ろのカーソルは2単位進む。TIP の換算関数の単体テストで縛る |
| E4 | SC3 | empty | held-out | プリエディットが無いときの Ctrl-J・Enter は Linux 版と同じ結果（libsekka の返す扱いのまま）。サーバの統合テストの打鍵表に入れる |
| E5 | SC4 | ordering | criterion SC3 | 確定した語が先に入り、その後に Enter がアプリに届く（SC3 の「確定し、その後に改行が1つ」を Edge にも当てる。アドレスバーでは確定の後に移動が起きる） |
| E6 | SC5 | ordering | criterion SC5 | プリエディットの確定がそのキーより先にアプリに入る（SC5 に明記） |
| E7 | SC5 | concurrency | held-out | `aiu` に続けて間を置かずに Tab を押しても、`aiu` が確定してから Tab が入り、順序が入れ替わらない（Tab が aiu より前に入らない。Ctrl-J を押さないので libsekka はローマ字のまま確定する。C4）。手順書の手確認の行で確かめる |
| E8 | SC6 | boundary | held-out | TIP のパイプの応答待ちは1打鍵 100ms（憲章 IV のエンドツーエンドの上限）で打ち切り、そのキーは食べずに素通しする。わざと遅いテスト用サーバで 100ms を超えたときの素通しを統合テストで縛る |
| E9 | SC6 | concurrency | held-out | 変換の途中（プリエディットがある状態）でサーバが落ちたら、TIP はいまのプリエディットの文字をそのまま確定して composition を閉じ、以後のキーを素通しにして知らせる（打った文字を失わない）。統合テスト（サーバを途中で止める）で縛る |
| E10 | SC6 | concurrency | held-out | 2つのアプリが同時にサーバを起こしても動くサーバは利用者ごとに1つで、遅れたほうは終わり、両方の TIP がつながる。サーバの統合テストで縛る |
| E11 | SC6 | boundary | held-out | サーバを起こすのは、AppContainer でなく整合性が Medium 以上の TIP（昇格したアプリの High も含む。C3）。AppContainer・Low の TIP と、整合性を読めないときは起こさない（そこから起こしたサーバは AppContainer・Low の中で動き、ユーザー辞書を書けないため。T003 の spike で子のトークンを確認）。昇格したアプリから起こしたサーバは管理者の権限で動くが、利用者は同じなのでユーザー辞書は同じ場所に保存される。ふだんのサーバの起動はログオン時（M005 の HKLM の Run）で、TIP からの起動は落ちたときの予備。TIP の起動判定の単体テストで縛る |
| E12 | SC7 | boundary | criterion SC7 | 写像の表に VK 0x21〜0x2E（PageUp〜Delete）が記号に化けないことを含める（ROADMAP の範囲に明記。SC7 の「キーの写像の表」に含む） |
| E13 | SC7 | ordering | criterion SC7 | 問い合わせと本番の一致は打鍵表の全キーと全状態、D-12 の flush の前後で確かめる（ROADMAP の範囲に明記） |
| E14 | SC8 | concurrency | held-out | 2つのクライアントが同時につないで交互に打っても、プリエディットはクライアント（TIP の文脈）ごとに別で混ざらない。サーバの統合テストで縛る |
| E15 | SC9 | none | dismissed | 既存の CI が緑であることと期待値を書き換えないことの確認で、扱うデータの形が無い |
| E16 | SC10 | none | dismissed | 記録が残っているかの確認で、扱うデータの形が無い |

## Prohibitions

<!-- 裁定: 「1. 推奨どおり」（2026-12-08）。 -->

| Prohibition | Criterion | Must not | Disposition | Detail |
|-------------|-----------|----------|-------------|--------|
| N1 | SC3 | 打った文字・プリエディット・確定した文字をファイル・ログ・ネットワークに出す（IME はパスワード欄の打鍵も見る） | judgment | TIP とサーバのコードに打鍵や文字列を書き出すログ・ファイル出力・ネットワーク接続が無いこと（パイプとユーザー辞書の学習の書き込みだけ）を最終レビューが確かめる |
| N2 | SC8 | パイプが他の利用者のセッションや無関係のプロセスにも開く形になる | judgment | パイプの SDDL が AC・SY・BA・利用者 SID と Low のラベルだけで、BU・WD（Everyone）・AU を含まないことを最終レビューがコードで確かめる |
| N3 | SC6 | サーバにつながらないことを黙って隠す（素通しだけで知らせない） | criterion SC6 | SC6 の「利用者に見える」で縛る（憲章 III のサイレント障害の禁止） |
| N4 | SC1 | 承認を経ずに憲章を変えたことにする | criterion SC1 | SC1 の「改訂へのメンテナ全員の承認が PR に記録」で縛る |
| N5 | SC2 | 登録が既定の入力方式を Sekka に勝手に切り替える・Microsoft IME など他の入力方式を消す | judgment | `DllRegisterServer` が `RegisterProfile` とカテゴリの登録だけで、既定の入力方式や他のプロファイルに触れないことを最終レビューがコードと手確認の記録で確かめる |
| N6 | SC4 | Edge の InPrivate の窓で打った語をユーザー辞書に学習する | dismissed | この milestone では扱わない。Linux 版も私用の窓を区別しておらず、program の範囲（CHARTER Full scope）に無い。要るなら program の範囲の変更として別に裁定する |
| N7 | SC5 | アプリのショートカット（Ctrl 付き・Alt だけのキー）を Sekka が横取りする | criterion SC5 | SC5 の「Sekka を使わないときと同じようにアプリに届く」で縛る |
| N8 | SC7 | 問い合わせ関数がユーザー辞書や状態を書き換える（Test 段で学習が進む） | criterion SC7 | SC7 の「問い合わせ関数と本番の結果の一致」と、状態を変えない問い合わせ（ROADMAP の範囲）で縛る |
| N9 | SC9 | 既存のテストの期待値を書き換えて緑にする | criterion SC9 | SC9 に明記 |
| N10 | SC10 | 崩れた前提を記録せずに黙って決定を変える | criterion SC10 | SC10 の「決定を作り直したものはその理由が残っている」で縛る |

## Scope: in

- 憲章の改訂（MINOR、6.2.0）: SYNTHESIS「憲章改訂の中身」の (1)〜(8)。第3のサブツリー `windows-sekka/` と責務分離、原則 I（`unsafe` は COM・Win32 の FFI 境界に限り `// SAFETY:` を付ける、TIP の COM のメソッドはパニックを HRESULT に変える、libsekka の `#[cfg(windows)]` は安全な std の API に限る）、原則 II（Windows の単体テスト・サーバの統合テスト・手確認の手順書）、原則 III（自前で描く候補ウィンドウの条件付きの許可と、Windows でのエラーの伝え方の方針）、原則 IV（Windows の指標と 45MB・200ms・100ms）、FFI 境界規約（足すだけ）、品質ゲートの表の windows-sekka の列と libsekka の Windows の行。DOCS-AUDIT #1・#3 を同じ改訂で、#4 と `CLAUDE.md` の構成表への `windows-sekka/` の追加も同じ milestone で直す。`windows-sekka/` に触れる最初のコミットより前に landing させる
- libsekka の Windows 対応: ルート CI に libsekka の `windows-latest` のジョブ（fmt・clippy・`build --release`・`test`）を足し、`is_lock_contention` を ERROR_LOCK_VIOLATION も競合と見るよう直して既存のロック待ちの回帰テストを Windows でも緑にする。`rust-toolchain.toml` の版 1.100.1 は変えず、Windows のターゲットを足す
- libsekka の C ABI に足す関数（既存の33関数の形と意味は変えない）: 変換キーの集合を (keysym, modifiers) で受ける設定関数と、変換キーの判定・SandS の Space の先回し・`space_is_trigger` を含む新しい入口、状態を変えずに「触らない・食べる・確定してから素通し」を答える問い合わせ関数（押下と離し）、VK・文字・修飾の状態から (keysym, modifiers) への写像の純粋な関数。`capi.rs` の単体テストで、問い合わせと本番の結果の一致（打鍵表の全キーと全状態、D-12 の flush の前後）と、写像の表（VK 0x21〜0x2E が記号に化けないことを含む）を縛る。fcitx5-sekka はまだ乗り換えない
- `windows-sekka/` の新設（Rust、windows crate 0.62 系に固定、`Cargo.lock` をコミット、GPL-3.0-or-later）: x64 の辞書サーバ（libsekka を rlib で静的にリンクし `sekka::capi::sekka_*` だけを呼ぶ、libsekka の状態は1本の所有スレッドだけが持つ、利用者ごとの名前と SDDL（AC・SY・BA・利用者 SID、Low の必須ラベル）の名前付きパイプ、ユーザー辞書の既定は `%APPDATA%\Sekka\user-dict.db`）と x64 の TIP（libsekka をリンクしない薄いクライアント、ファイルもレジストリも読み書きしない）
- TIP の最小構成: `ITfTextInputProcessorEx`・スレッドとフォーカスのシンク・前面のキーシンク（Test 段は問い合わせ関数、本番段は新しい入口、KeyUp も渡す）・`ITfCompositionSink`・同期の edit session、composition の開始・更新・確定、プリエディットのカーソルの UTF-8 から UTF-16 への換算、`OnCompositionTerminated` での reset 相当の呼び出し。確定してから素通しするキーは、確定を書いた後に pfEaten=FALSE で返す
- キーの状態を集める: `GetKeyboardState` と、キーボードの状態を変えないフラグ付きの `ToUnicodeEx` を2回（修飾そのままと、Ctrl・Alt を落としたもの）、VK_PACKET の文字。写像の判断はサーバ経由で libsekka の関数に任せる
- 辞書サーバの起動のうち TIP の側: サーバが居ないとき、TIP が AppContainer でも Low でもなければ同じフォルダの exe を起こす。AppContainer・Low の TIP は起こさない（E11・C3 により、管理者として実行した High の TIP も起こす。C1 の「Medium の TIP だけ」は C3 で改めた）。サーバにつながらない・応答が時間内に来ないときはキーを食べずに素通しし、改訂した憲章の方針で利用者に知らせる
- 登録: `DllRegisterServer`・`DllUnregisterServer` から `RegisterProfile`（LANGID 0x0411、モードのアイコンは出さない）とカテゴリ。この milestone では手順書どおり `regsvr32` で手で登録し、マスター辞書は Linux で生成した `master-dict.db` を手で置く
- windows-sekka の CI: ルート CI に `windows-latest` のジョブ（fmt・clippy・x64 のサーバと TIP の build・単体テスト・サーバの統合テスト）。統合テストは実のサーバにパイプで fcitx5-sekka の README の打鍵表を流し、同じクライアントを AppContainer の中に起こしても接続できることを確かめる。`windows-sekka/Cargo.toml` は公開 libsekka の版タグへの git 依存とし、ルートの `.cargo/config.toml` の `[patch]` で `libsekka/` に差し替えてビルドされることを CI で確かめる
- この milestone の最初に実物で確かめる前提（結果は milestone の記録に残し、崩れたら該当の決定を作り直す）: libsekka（sled 0.34・memmap2）の `windows-latest` でのテスト、メモ帳と Edge への TIP の読み込みと composition、メモ帳・Edge・AppContainer のテスト用ホストの TIP から Medium のサーバへのパイプの接続と、AppContainer の TIP が起こした子のトークン、Test 段 TRUE・本番段 pfEaten=FALSE のキーがアプリに届くことと確定の後の順序、Ctrl 付き・Alt だけのキーが前面のキーシンクに届くこと、`ITfKeystrokeMgr::KeyDown` で流す TSF のテスト用ホストがホスト型ランナーで安定するか（安定しなければゲートに入れず記録だけ）、Defender・SmartScreen の反応
- 仮想環境での手確認の手順書（打鍵と期待結果の表、登録と削除、辞書を手で置く暫定の手順）を `windows-sekka/` に置き、この milestone の walkthrough とする

## Scope: out (vetoes)

- Linux 版（fcitx5-sekka）の挙動と E2E を壊すこと — 「2. 3つとも残す」（2026-12-08、CHARTER veto 1）
- libsekka の C ABI の既存の関数の形を変えること（足すことだけを許す） — 「2. 3つとも残す」（2026-12-08、CHARTER veto 2）
- 変換の処理を Windows 側に複製すること（要る判断は libsekka へ移す） — 「2. 3つとも残す」（2026-12-08、CHARTER veto 3）
- 表示属性・候補ウィンドウ・ページとラベルの関数・sticky とヒントのキーの関数・fcitx5-sekka の新しい入口への乗り換え（M002）
- 単語登録の表示・x86 の TIP・ストアアプリでの手確認（M003）
- 設定ファイル・設定のダイアログ・SandS と sticky shift の機能・転送を文字の確定に替える設定（M004）
- インストーラ・HKLM の Run への登録・マスター辞書の Windows 版の生成と同梱・共有モードでの辞書の保護・メモリと起動時間と遅延の測定（M005）
- 公開ミラー・リリース・署名・libsekka の公開と版上げ・ミラーした木の単独ビルド（M006）
- ARM64・ナレーター向けの UIA（SYNTHESIS で範囲外、裁定「3. (a)」）

## Constraints

- CHARTER.md の Constraints をすべて引き継ぐ（置き場所 `windows-sekka/`、憲章の改訂は PR でメンテナ全員一致、確認は作者の Windows 11 / x64 の仮想環境で手で・Office 無し、期限なし、言語の規則、統合は `gsd-path/M023` から `master` への PR、版上げは機能の milestone の最後の task、Linux の既存のゲートは緑のまま、DOCS-AUDIT の裁定、性能 100ms）。
- program の SYNTHESIS.md の決定に従う（実装言語と libsekka の結び方・プロセス構成・TSF の最小構成・キーの読み替え・OnTestKeyDown への答え方・ビルドの場所と Windows の CI・ユーザー辞書のロック待ち・憲章改訂の中身・`[patch]`・自動テストの方法）。
- この開発環境は Linux（NixOS）だけで、Windows のビルドとテストの合否は GitHub Actions の `windows-latest` が正。仮想環境での確認は作者の手による。
- 版上げ: この milestone では libsekka の公開も版上げもしない（M006 の範囲。ROADMAP の Scope: out）。

## Current state (brownfield only)

- **What exists**: Rust の libsekka（crate `sekka` 0.13.0、Rust 1.100.1、sled 0.34・memmap2 0.9、cdylib/staticlib/rlib、C ABI 40 弱の関数、単体 586＋統合 37 が緑）と C++ の fcitx5-sekka（薄い層、変換キーの判定・SandS の分岐などの判断が一部残る）、隔離 fcitx5 の pytest E2E。ビルド・CI・配布はすべて Linux 前提で、Windows 向けのコード・設定・CI は無い。キー表現は X11 keysym と fcitx5 の修飾ビットに直結し、ユーザー辞書の sled は単一プロセスの排他ロック。
- **Must not break**: Linux 版（fcitx5-sekka）の挙動と E2E、C ABI の既存の関数の形（CHARTER vetoes 1・2）。
- **Doc-vs-code rulings**: 「3. #1 fix-doc, #2 accept-drift, #3 fix-doc, #4 fix-doc」（2026-12-08）— #1 憲章の `tools/` の説明（fix-doc、この milestone）、#2 憲章 IV の 5ms・1ms（accept-drift）、#3 憲章の「CI はマージ前に通過」（fix-doc、この milestone）、#4 `CLAUDE.md` の `tools/` 行（fix-doc、この milestone）。
- **Ground truth**: `.project/research/evidence-codebase.md`, `.project/research/DOCS-AUDIT.md`

## Risks

- Test 段 TRUE・本番段 FALSE と確定の後の素通しの順序は文書に無く（SYNTHESIS confidence medium）、届かなければキーの扱いの決定から作り直しになる
- メモ帳（MSIX）・Edge の TIP からパイプがつながらない、または Microsoft の app container の規則の回避として阻止されると、プロセス構成の決定が崩れ、後の全 milestone に響く
- sled 0.34・memmap2 が `windows-latest` で通らなければ libsekka の Windows 対応が膨らむ
- windows crate 0.62 系が Rust 1.100.1 と `windows-latest` で通らない恐れ（SYNTHESIS confidence medium）
- 憲章の改訂はメンテナ全員一致の承認を要し、承認が遅れると `windows-sekka/` のコミットを始められない
- Windows でのエラーの伝え方に一次資料が無く、方針が手確認で使えないと分かれば憲章の該当の文を直し直すことになる
- 新しい入口の大小・Shift の畳み方が fcitx5 の `normalize()` と違うと、M002 の fcitx5-sekka の乗り換えで E2E が変わる
- 範囲が広い（憲章・libsekka・サーバ・TIP・CI）。spike で前提が崩れたら範囲を保ったまま計画を組み直す

## Open questions

- None

## Corrections

- C1 2026-12-08: 「1. 推奨どおり」— Edge coverage E1〜E16 と Prohibitions N1〜N10 を推奨の裁定のとおり確定（E8 応答待ち 100ms、E9 サーバが落ちたらプリエディットを確定、E11 サーバを起こすのは Medium の TIP だけ、N6 InPrivate の学習は扱わない）。
- C2 2026-12-08: 「2. (a)」— 仮想環境と PR の承認という検証者の届かない証拠は基準を言い直す: SC1 は作者が PR のコメントに承認を書く、SC2〜SC6 は作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し PR にも貼る。
- C3 2026-12-09: 「(b)」の後に「1」— 最終レビューで SC6-3 が否（作者の仮想環境は UAC が切れていて普通に開いたアプリも High で動き、E11 の「Medium の TIP だけ」ではサーバが起きなかった）。いったん (b)「昇格の種類が既定なら High でも起こし、昇格した（Full）ときは起こさない」に決めたが、CorvusSKK（ログオン時に HKLM の Run でサーバを起こし、TIP からはどの整合性でも起こす）と比べたうえで、案 1「AppContainer と Low だけ起こさない。Medium と High は昇格の種類を問わず起こす」に決め直した。E11 をこのとおりに直す。
- C4 2026-12-09: 「aiu が確定してから Tab が入った（順序は正しい）。手順書の期待「あいう」は誤りで、Ctrl-J を押さない限りローマ字のまま確定するのが libsekka の動き。」— E7 の Detail の期待を「`aiu` が確定してから Tab が入る」に直す。
