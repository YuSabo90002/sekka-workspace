# Roadmap — windows-sekka

<!-- Written and owned by /gsd-path-roadmap. Rolling-wave: milestone-granularity
     scope for EVERY milestone; waves and tasks are planned only for the active
     milestone. Never edit a shipped entry except its Status, Archive, and
     Integrated fields; never edit an abandoned entry at all. Lives at
     .project/ top
     level and persists across milestones; it never archives.

     入力: .project/CHARTER.md（Full scope: in の13項目・vetoes 3つ・Constraints・Program success criteria 1〜6）、
     .project/SYNTHESIS.md（Settled・19の決定・For the planner・User rulings・Still unknown）、
     .project/research/ の RESEARCH.md と evidence-{domain,stack,pitfalls,similar,capability-map,codebase}.md・DOCS-AUDIT.md、
     .project/LESSONS.md、憲章 6.1.0、CLAUDE.md。
     milestone の番号（M023〜M028）はリポジトリの通し番号で、ブランチ gsd-path/M### の番号と同じ
     （2026-12-09、M023 の ship で M001〜M006 から振り直した。ship の記録の道具が一致を求めるため）。

     CHARTER Full scope: in の割り当て:
       (1) 憲章の改訂 → M023（windows-sekka/ の最初のコミットより前）
       (2) libsekka の Windows 対応 → M023（Windows の CI・is_lock_contention・%APPDATA% の既定・キーの読み替えの関数）、
           M027（マスター辞書の共有モード）
       (3) 判断の libsekka への移設 → M023（変換キーの判定込みの入口・Test 段の問い合わせ・キーの写像）、
           M024（sticky・ヒントのキーの関数、ページとラベルの関数、fcitx5-sekka の乗り換え）、
           M026（キーの文字列の読み取り・転送を文字の確定に替える設定）
       (4) 変換と確定 → M023
       (5) 候補ウィンドウ → M024
       (6) 選び直し・文字種の切り替え・取消 → M024
       (7) 単語登録 → M025
       (8) SandS と sticky shift → M023（キーの離しの受け渡し）、M026（機能）
       (9) ヒントによる絞り込み → M024（既定の `;`、変換した後のヒントを含む）、M026（キーの設定）
       (10) マスター辞書 → M027（M023〜M026 は Linux で生成したものを手で置く）
       (11) 設定 → M026
       (12) インストーラ → M027
       (13) 公開 → M028
     SYNTHESIS の決定の割り当て:
       実装言語と libsekka の結び方・プロセス構成・辞書サーバの起動（TIP からの起こし）・TSF の最小構成・キーの読み替え・
       OnTestKeyDown への答え方・ビルドの場所と Windows の CI（x64）・ユーザー辞書のロック待ち・憲章改訂の中身・
       libsekka への依存の張り方（[patch]）・自動テストの方法（(1)〜(3) と (4) の spike） → M023
       libsekka へ移す判断の範囲 → M023・M024・M026、候補ウィンドウの描き方・UIA → M024
       32 ビットのアプリとストアアプリへの対応 → M025（M023 でパイプの SDDL と AppContainer のテスト用クライアント）
       キーを送り返せないことへの対応・設定ファイルと設定のダイアログ → M026
       インストーラ・辞書サーバの起動（HKLM の Run）・マスター辞書の生成と同梱・メモリと起動時間の測り方 → M027
       公開ミラー・版上げ・リリースの広げ方・署名・libsekka への依存の張り方（ミラーの単独ビルド） → M028
     Program success criteria: 1 → M027、2 → M023〜M026 で機能ごと・M027 で入れた版の通し、3 → M025・M027 で入れた版の通し、
     4 → M026、5 → M028、6 → M023 で立ち上げ、各 milestone で緑を保つ。
     DOCS-AUDIT の裁定 #1・#3・#4（fix-doc） → M023。#2 は accept-drift で扱わない。

     2026-12-19 の CHARTER の Corrections（「人間が閉じていないことにする」「program を続ける」）で
     IBus 版を足した。M029〜M032 はその割り当てで、program の SYNTHESIS.md には IBus 版の決定が無いので、
     未決事項は各 milestone の Open questions に置き、milestone の research と decide で決める。
       IBus 版 (14) 憲章の改訂 → M029
       IBus 版 (15) IBus のエンジン → M029（登録・変換と確定）、M030（候補・選び直し・文字種・取消・ヒント・
           リアルタイムガイド・Ctrl-X）、M031（単語登録・SandS・sticky shift）
       IBus 版 (16) 設定とエラーの通知 → M031
       IBus 版 (17) E2E → M029 で立ち上げ（並列・CI のゲート）、各 milestone で機能ごとに足す
       IBus 版 (18) 配布と公開 → M032
     Program success criteria: 7 → M029〜M031 で機能ごと・M032 で入れた版の通し、8 → M029 で立ち上げ、
     各 milestone で緑を保つ、9 → M032。 -->

## Milestones

### M023 — tsf-walking-skeleton

Goal: 憲章を 6.2.0 に改訂したうえで、Rust の x64 の TIP と辞書サーバを仮想環境のメモ帳と Edge に通し、`Kanji` + Ctrl-J → 漢字 の変換と確定ができる最も細い一本道を作り、program の危険な前提（Windows での libsekka、2段のキー、素通し、パイプと AppContainer、TSF のテスト用ホスト）を実物で確かめる。
Depends on: []
Surfaces: Win11 仮想環境のメモ帳, Win11 仮想環境の Edge, Windows の入力方式の一覧
Status: shipped
Archive: .project/archive/023-tsf-walking-skeleton
Integrated: c7bb533020cae5bea93c90f9da203b9482d66161

Scope: in
- 憲章の改訂（MINOR、6.2.0）: SYNTHESIS「憲章改訂の中身」の (1)〜(8)。第3のサブツリー `windows-sekka/` と責務分離、原則 I（`unsafe` は COM・Win32 の FFI 境界に限り `// SAFETY:` を付ける、TIP の COM のメソッドはパニックを HRESULT に変える、libsekka の `#[cfg(windows)]` は安全な std の API に限る）、原則 II（Windows の単体テスト・サーバの統合テスト・手確認の手順書）、原則 III（自前で描く候補ウィンドウの条件付きの許可と、Windows でのエラーの伝え方の方針）、原則 IV（Windows の指標と 45MB・200ms・100ms）、FFI 境界規約（足すだけ）、品質ゲートの表の windows-sekka の列と libsekka の Windows の行。DOCS-AUDIT #1・#3 を同じ改訂で、#4 と `CLAUDE.md` の構成表への `windows-sekka/` の追加も同じ milestone で直す。`windows-sekka/` に触れる最初のコミットより前に landing させる
- libsekka の Windows 対応: ルート CI に libsekka の `windows-latest` のジョブ（fmt・clippy・`build --release`・`test`）を足し、`is_lock_contention` を ERROR_LOCK_VIOLATION も競合と見るよう直して既存のロック待ちの回帰テストを Windows でも緑にする。`rust-toolchain.toml` の版 1.100.1 は変えず、Windows のターゲットを足す
- libsekka の C ABI に足す関数（既存の33関数の形と意味は変えない）: 変換キーの集合を (keysym, modifiers) で受ける設定関数と、変換キーの判定・SandS の Space の先回し・`space_is_trigger` を含む新しい入口、状態を変えずに「触らない・食べる・確定してから素通し」を答える問い合わせ関数（押下と離し）、VK・文字・修飾の状態から (keysym, modifiers) への写像の純粋な関数。`capi.rs` の単体テストで、問い合わせと本番の結果の一致（打鍵表の全キーと全状態、D-12 の flush の前後）と、写像の表（VK 0x21〜0x2E が記号に化けないことを含む）を縛る。fcitx5-sekka はまだ乗り換えない
- `windows-sekka/` の新設（Rust、windows crate 0.62 系に固定、`Cargo.lock` をコミット、GPL-3.0-or-later）: x64 の辞書サーバ（libsekka を rlib で静的にリンクし `sekka::capi::sekka_*` だけを呼ぶ、libsekka の状態は1本の所有スレッドだけが持つ、利用者ごとの名前と SDDL（AC・SY・BA・利用者 SID、Low の必須ラベル）の名前付きパイプ、ユーザー辞書の既定は `%APPDATA%\Sekka\user-dict.db`）と x64 の TIP（libsekka をリンクしない薄いクライアント、ファイルもレジストリも読み書きしない）
- TIP の最小構成: `ITfTextInputProcessorEx`・スレッドとフォーカスのシンク・前面のキーシンク（Test 段は問い合わせ関数、本番段は新しい入口、KeyUp も渡す）・`ITfCompositionSink`・同期の edit session、composition の開始・更新・確定、プリエディットのカーソルの UTF-8 から UTF-16 への換算、`OnCompositionTerminated` での reset 相当の呼び出し。確定してから素通しするキーは、確定を書いた後に pfEaten=FALSE で返す
- キーの状態を集める: `GetKeyboardState` と、キーボードの状態を変えないフラグ付きの `ToUnicodeEx` を2回（修飾そのままと、Ctrl・Alt を落としたもの）、VK_PACKET の文字。写像の判断はサーバ経由で libsekka の関数に任せる
- 辞書サーバの起動のうち TIP の側: サーバが居ないとき、TIP が AppContainer でも Low でもなければ同じフォルダの exe を起こす。AppContainer・Low の TIP は起こさない。サーバにつながらない・応答が時間内に来ないときはキーを食べずに素通しし、改訂した憲章の方針で利用者に知らせる
- 登録: `DllRegisterServer`・`DllUnregisterServer` から `RegisterProfile`（LANGID 0x0411、モードのアイコンは出さない）とカテゴリ。この milestone では手順書どおり `regsvr32` で手で登録し、マスター辞書は Linux で生成した `master-dict.db` を手で置く
- windows-sekka の CI: ルート CI に `windows-latest` のジョブ（fmt・clippy・x64 のサーバと TIP の build・単体テスト・サーバの統合テスト）。統合テストは実のサーバにパイプで fcitx5-sekka の README の打鍵表を流し、同じクライアントを AppContainer の中に起こしても接続できることを確かめる。`windows-sekka/Cargo.toml` は公開 libsekka の版タグへの git 依存とし、ルートの `.cargo/config.toml` の `[patch]` で `libsekka/` に差し替えてビルドされることを CI で確かめる
- この milestone の最初に実物で確かめる前提（結果は milestone の記録に残し、崩れたら該当の決定を作り直す）: libsekka（sled 0.34・memmap2）の `windows-latest` でのテスト、メモ帳と Edge への TIP の読み込みと composition、メモ帳・Edge・AppContainer のテスト用ホストの TIP から Medium のサーバへのパイプの接続と、AppContainer の TIP が起こした子のトークン、Test 段 TRUE・本番段 pfEaten=FALSE のキーがアプリに届くことと確定の後の順序、Ctrl 付き・Alt だけのキーが前面のキーシンクに届くこと、`ITfKeystrokeMgr::KeyDown` で流す TSF のテスト用ホストがホスト型ランナーで安定するか（安定しなければゲートに入れず記録だけ）、Defender・SmartScreen の反応
- 仮想環境での手確認の手順書（打鍵と期待結果の表、登録と削除、辞書を手で置く暫定の手順）を `windows-sekka/` に置き、この milestone の walkthrough とする

Scope: out
- 表示属性・候補ウィンドウ・ページとラベルの関数・sticky とヒントのキーの関数・fcitx5-sekka の新しい入口への乗り換え（M024）
- 単語登録の表示・x86 の TIP・ストアアプリでの手確認（M025）
- 設定ファイル・設定のダイアログ・SandS と sticky shift の機能・転送を文字の確定に替える設定（M026）
- インストーラ・HKLM の Run への登録・マスター辞書の Windows 版の生成と同梱・共有モードでの辞書の保護・メモリと起動時間と遅延の測定（M027）
- 公開ミラー・リリース・署名・libsekka の公開と版上げ・ミラーした木の単独ビルド（M028）
- ARM64・ナレーター向けの UIA（SYNTHESIS で範囲外）
- 変換の判断を windows-sekka に書くこと（CHARTER veto 3）、既存の C ABI の関数の形を変えること（CHARTER veto 2）、Linux 版の挙動と E2E を変えること（CHARTER veto 1）

Success criteria
1. 改訂した憲章 6.2.0 が milestone の PR に入り、windows-sekka の列を持つ品質ゲートの表と自前の候補ウィンドウの条件付きの許可を含み、DOCS-AUDIT #1・#3・#4 が直っている。PR の履歴で憲章のコミットが `windows-sekka/` に触れる最初のコミットより前にあり、改訂へのメンテナ全員の承認が PR に記録されている。DOCS-AUDIT の User rulings の #1・#3・#4 の Planned が埋まる。
2. Windows 11 / x64 の仮想環境で、手順書どおり `regsvr32` で TIP を登録すると、Windows の入力方式の一覧（設定と Win+Space）の日本語の下に Sekka が出て選べ、`regsvr32 /u` で削除すると一覧から消える。
3. 仮想環境のメモ帳で Sekka を選び、`kanji` + Ctrl-J → かんじ、`Kanji` + Ctrl-J → 漢字、`kanJi` + Ctrl-J → 感じ、`KAnji` + Ctrl-J → 漢字 がプリエディットに出て、続けて Enter を押すとその語が確定し、その後に改行が1つ入る。
4. 仮想環境の Edge のアドレスバーとページの中のテキスト欄で、成功基準 3 と同じ打鍵が同じ結果になる。
5. メモ帳と Edge で、プリエディットがある状態で libsekka が確定して転送に回すキー（例: Tab）を押すと、プリエディットが確定してからそのキーがアプリに届く。プリエディットが無いときの Ctrl 付きのキー（例: Ctrl-S）と Alt だけのキー（例: Alt-F）は Sekka を使わないときと同じようにアプリに届く。
6. 辞書サーバを止めた状態でメモ帳に打つと、英字がそのまま入ってメモ帳が固まらず、サーバにつながらないことが改訂した憲章の方針どおりの形で利用者に見える。メモ帳から打ち始めるとサーバが起こされ、変換できるようになる。
7. `capi.rs` の単体テストが、問い合わせ関数と本番の結果の一致と、キーの写像の表を確かめ、Linux と Windows の `cargo test` で緑。
8. ルート CI に libsekka の Windows のジョブと windows-sekka の Windows のジョブ（打鍵表を流すサーバの統合テストと、AppContainer の中のクライアントからの接続を含む）が加わって緑で、windows-sekka が `[patch]` で手元の libsekka を使ってビルドされている。
9. Linux の既存の CI のジョブ（cargo fmt・clippy・test、fcitx5-sekka のビルドと GoogleTest、E2E、commitlint）が緑のままで、`e2e/` と fcitx5-sekka のテストの期待値を書き換えていない。
10. この milestone の最初に確かめた前提の結果（Windows での libsekka のテスト、メモ帳と Edge での読み込み、パイプと AppContainer、AppContainer から起こした子のトークン、素通しと順序、Ctrl・Alt のキー、TSF のテスト用ホストの安定性とゲートに入れたか、Defender・SmartScreen の反応）が milestone の記録（手順書・PR）に残り、決定を作り直したものはその理由が残っている。

Risks
- Test 段 TRUE・本番段 FALSE と確定の後の素通しの順序は文書に無く（SYNTHESIS confidence medium）、届かなければキーの扱いの決定から作り直しになる
- メモ帳（MSIX）・Edge の TIP からパイプがつながらない、または Microsoft の app container の規則の回避として阻止されると、プロセス構成の決定が崩れ、後の全 milestone に響く
- sled 0.34・memmap2 が `windows-latest` で通らなければ libsekka の Windows 対応が膨らむ
- windows crate 0.62 系が Rust 1.100.1 と `windows-latest` で通らない恐れ（SYNTHESIS confidence medium）
- 憲章の改訂はメンテナ全員一致の承認を要し、承認が遅れると `windows-sekka/` のコミットを始められない
- Windows でのエラーの伝え方に一次資料が無く、方針が手確認で使えないと分かれば憲章の該当の文を直し直すことになる
- 新しい入口の大小・Shift の畳み方が fcitx5 の `normalize()` と違うと、M024 の fcitx5-sekka の乗り換えで E2E が変わる
- 範囲が広い（憲章・libsekka・サーバ・TIP・CI）。spike で前提が崩れたら範囲を保ったまま計画を組み直す

Open questions
- None

### M024 — candidate-window

Goal: libsekka にページとラベルの組み立てと sticky・ヒントのキーの判断を移して fcitx5-sekka をそれと変換キーの判定込みの入口に乗り換えたうえで、Windows に表示属性と自前の候補ウィンドウとガイドを足し、選び直し・文字種の切り替え・取消・ヒントの絞り込みがメモ帳と Edge で Linux 版と同じ結果になる。
Depends on: [M023]
Surfaces: Win11 仮想環境のメモ帳, Win11 仮想環境の Edge
Status: shipped
Archive: .project/archive/024-candidate-window
Integrated: 1b25f3307bc63c315d7e5a6c95a96df44382f93e

Scope: in
- libsekka の C ABI に足す関数: 候補のページの先頭・件数・総ページ・現在ページ・i 番目のラベル、UI からの次ページ・前ページ（B5・B6、選択キーの文字列は libsekka に渡したものだけを使う）、sticky・ヒントのキーを (keysym, modifiers) で受ける設定関数（B4、修飾付きを無効にする判断を含む）。`capi.rs` の単体テストを付ける。既存の関数の形と意味は変えない
- fcitx5-sekka を M023 の変換キーの判定込みの入口と上の関数に乗り換え、fcitx5-sekka の重複した判断（変換キーの判定・SandS の Space の先回し・`space_is_trigger`・sticky とヒントのキーの落とし方・ページとラベルの組み立て）を消す。fcitx5-sekka の手書きの C ABI の宣言を乗り換えと同時に足し、GoogleTest を足す。書き換えてよいテストは、置き換える動きを打鍵する箇所から探して plan で決める（LESSONS 010・013）
- fcitx5-sekka が新しい関数を使うので、milestone の終わりに `tools/bump_version.py` で libsekka と fcitx5-sekka の版を上げ、fcitx5-sekka の libsekka の要求版を合わせる
- TIP の表示属性（`GUID_PROP_ATTRIBUTE`、入力中と変換対象の少なくとも2種）
- 候補ウィンドウ: TIP のプロセスの中の自前の Win32 のポップアップ（owned window、`WS_EX_TOOLWINDOW`・`WS_EX_TOPMOST`・`WS_EX_NOACTIVATE`、GDI、DPI awareness は宣言しない）、`EVENT_OBJECT_IME_SHOW`・`HIDE`・`CHANGE`、`ITfCandidateListUIElement`（＋Behavior）の届け出と pbShow が FALSE なら描かないこと。ページ・ラベル・並びはサーバが libsekka の関数で組み立てたものをそのまま写す。候補のクリックでの確定
- リアルタイムのガイド: libsekka の `sekka_context_get_guide`・`sekka_context_guide_remaining_ms` の結果を、下の Open question で決める置き場所に出し、残り時間のタイマーと非同期の edit session で消す
- 選び直し・文字種の切り替え（Ctrl-A・Ctrl-U・Ctrl-I・Ctrl-K・Ctrl-L・Ctrl-E）・取消（Esc・Ctrl-G）・BackSpace・Ctrl-N・Ctrl-P・Enter・Ctrl-M のキーがサーバへ届き、表示が写ること
- ヒントによる候補の絞り込み（既定のヒントのキー `;`、変換した後のヒントとその取消を含む、fcitx5-sekka の README の「ヒントによる候補の絞り込み」のとおり）
- サーバの統合テストに候補のページ・ラベル・選び直し・文字種・ヒントの打鍵列を足す。手確認の手順書に候補ウィンドウとヒントを足す
- 足した C ABI の関数を libsekka の日英の README に同じ内容で書く

Scope: out
- 単語登録の表示（M025。この milestone で決めるガイドの置き場所を流用する）
- 選択キー・候補の配置・ヒントのキー・sticky のキーを設定で変えること（M026）
- Direct2D・DirectWrite での描画（SYNTHESIS で GDI に決定）、ナレーター向けの UIA（SYNTHESIS で範囲外）
- 候補の並び替えや絞り込みを windows-sekka か fcitx5-sekka で行うこと（憲章 III、CHARTER veto 3）
- 上げた版の公開ミラーへの push（`PUBLISHING.md` の手順で人が行う。この program の成功基準に入れない）

Success criteria
1. 仮想環境のメモ帳で `Kanji` + Ctrl-J + Ctrl-J を打つと、プリエディットの近くに候補ウィンドウが出て、既定の選択キー `a` `s` `d` `f` `j` `k` `l` のラベルが付いた1ページ7件の候補が縦に並び、1ページ目の先頭を選んでいる。ラベルのキーを押すとそのページのその位置の候補が確定し、改行は入らない。
2. メモ帳と Edge で、候補ウィンドウの表示中に Ctrl-J・Ctrl-N（最後の次は最初）・Ctrl-P（最初の前は最後）・Enter（確定して改行）・Esc と Ctrl-G（選び直しを始める前の候補に戻る）・BackSpace（候補ウィンドウを閉じてローマ字の最後の1文字を消す）・Ctrl-A・Ctrl-U・Ctrl-I・Ctrl-K・Ctrl-L・Ctrl-E（漢字・ひらがな・カタカナ・カタカナ・半角英字・全角英字の候補）が、fcitx5-sekka の README の選び直しの操作表と同じ結果になる。第1候補の表示中の `Kanji` Ctrl-J Ctrl-K → カンジ も同じになる。
3. メモ帳と Edge で、`Kandou;aida` + Ctrl-J → 間道 と、`Kandou` Ctrl-J の後に `;aida` + Ctrl-J → 間道、その途中の Esc で 感動 に戻ることが、fcitx5-sekka の README と同じ結果になる。
4. メモ帳と Edge で、入力中のプリエディットと変換対象のプリエディットの見た目が違い、リアルタイムのガイドが出て時間で消える。
5. Edge で候補ウィンドウがフォーカスを奪わず、候補を選ぶ間も入力欄のフォーカスが保たれる。
6. fcitx5-sekka が新しい入口とページ・ラベル・sticky とヒントのキーの関数に乗り換えた後で、fcitx5-sekka に変換キーの判定とページの組み立てが残っておらず、`e2e/` の既存のテストが期待値を変えずに全部通り、Linux の既存の CI のジョブが緑のまま。
7. `capi.rs` の単体テストが足したページ・ラベル・キーの関数を確かめ、Windows の CI のジョブ（候補ページ・ヒントの打鍵列を含むサーバの統合テスト）が緑。
8. libsekka と fcitx5-sekka の版が上がり、fcitx5-sekka の libsekka の要求版がそれに合い、libsekka の日英の README に足した関数が同じ内容で書かれている。

Risks
- fcitx5-sekka の乗り換えで判定やページの結果が少しでも変わると E2E が落ちる。ずれは libsekka 側で fcitx5 と同じ結果に合わせる必要がある（LESSONS 010・013）
- 候補ウィンドウの位置（`ITfContextView::GetTextExt`）が Edge とメモ帳で違う値を返し、離れた場所に出うる
- UILess のアプリが手元に無く、`ITfCandidateListUIElement` の経路を手確認で確かめにくい
- ガイドの置き場所によっては表示属性や候補ウィンドウの形が増え、M025 の単語登録の表示にも響く

Open questions
- [RESEARCH] fcitx5 の auxUp に当たるもの（リアルタイムのガイド、M025 の単語登録の読みとプロンプト）を TSF でどこに出すか（候補ウィンドウと同じ自前のポップアップか、composition の中で表示属性を分けるか、両方か）。CorvusSKK・Mozc・SampleIME の扱いと、UILess のアプリでの扱いを比べて決める。

### M025 — word-registration-everywhere

Goal: Ctrl-R の単語登録を Windows で使えるようにし、x86 の TIP とストアアプリでの動作を整えて、メモ帳・Edge・32 ビットのアプリ・ストアアプリの間で登録した語と学習が1つのユーザー辞書で共有されることを確かめる。
Depends on: [M024]
Surfaces: Win11 仮想環境のメモ帳, Win11 仮想環境の Edge, Notepad++ の 32 ビット版, AppContainer のストアアプリ
Status: shipped
Archive: .project/archive/025-word-registration-everywhere
Integrated: 06c39c3e0ca17d9d744107247870c05b4a1c1427

Scope: in
- 単語登録の3つの表示（読み・プロンプト・組み立て中の語）を、M024 で決めた置き場所と表示属性で出す。登録中の入れ子の打鍵、登録の確定と取消が libsekka の状態機械どおりに動くこと
- サーバが1つのユーザー辞書を持ち、複数のアプリの文脈で登録と学習を共有すること、サーバを起こし直した後も残ること
- x86 の TIP（`i686-pc-windows-msvc`、同じ CLSID・同じファイル名）を CI でビルドし、Program Files (x86) の下に置いて 32 ビットの regsvr32 で登録する手順を手順書に書く。libsekka とサーバは 64 ビットだけで、x86 の TIP も同じサーバにつなぐ
- ストアアプリ: TIP の DLL を Program Files の下に置き、`GUID_TFCAT_TIPCAP_IMMERSIVESUPPORT` を含むカテゴリ（SampleIME・CorvusSKK と同じ集合）を登録する。LPAC のアプリは対象外
- この milestone の最初に、仮想環境で基準 3 のストアアプリを選んで記録する（Process Explorer の Integrity 列が AppContainer で、文字を自由に打てるもの。候補の順は付箋、フィードバック Hub の検索欄、Microsoft Store の検索欄）。Notepad++ 8.9.9.1 の 32-bit x86 版がタスクマネージャで 32 ビットと出ることも記録する。Test 段 TRUE・本番段 FALSE のキーが Notepad++ でも届くことを確かめ直す
- サーバの統合テストに単語登録と、2つのクライアント（1つは AppContainer の中）の間での登録と学習の共有の打鍵列を足す。手確認の手順書に単語登録と 32 ビット・ストアアプリの確認を足す

Scope: out
- 単語登録の状態機械とユーザー辞書の保存方式の変更（libsekka 済み。変えると Linux のユーザー辞書に響き CHARTER veto 1 に触れる）
- ユーザー辞書の置き場所を設定で変えること（M026）
- インストーラでの x86 の TIP の配置と登録（M027。この milestone は手順書の手での登録）
- LPAC のアプリ・ARM64（SYNTHESIS で範囲外）

Success criteria
1. 仮想環境のメモ帳で、辞書に無い読みを Ctrl-J で変換して Ctrl-R を押すと、読み・プロンプト・組み立て中の語が見分けられる形で出て、語を打って確定すると登録が終わり、同じ読みの Ctrl-J でその語が出る。登録の途中の Esc・Ctrl-G で登録が取り消されて元の表示に戻る。結果は fcitx5-sekka の README の単語登録の手順と同じ。
2. メモ帳で登録した語と学習した候補の順が、続けて Edge・Notepad++ の 32 ビット版・選んだストアアプリで同じ読みの Ctrl-J に出る。逆に、ストアアプリと Notepad++ の 32 ビット版で登録した語がメモ帳に出る。
3. Notepad++ の 32 ビット版と選んだストアアプリで、M023 の成功基準 3 の打鍵表がメモ帳と同じ結果になる。
4. 辞書サーバを止めて起こし直した後（またはサインインし直した後）も、登録した語と学習した候補の順が残っている。
5. 選んだストアアプリの名前と、それが AppContainer で LPAC でないこと、Notepad++ が 32 ビットで動いていることが手順書と milestone の記録に残っている。
6. Windows の CI のジョブ（x86 の TIP のビルドと、単語登録と共有の打鍵列を含むサーバの統合テスト）と Linux の既存の CI のジョブが緑のまま。

Risks
- 付箋などの候補がどれも AppContainer でないか LPAC で、基準 3 のストアアプリが見つからない（SYNTHESIS confidence low）
- 32 ビットのレガシーのアプリ（IMM32 互換の層）で Test 段と本番段の扱いが違い、キーが消える
- ストアアプリの中で TIP がパイプにつながっても、Microsoft の規則の回避として将来阻止されうる（accept risk、SYNTHESIS Still unknown）
- 単語登録の3つの表示が置き場所の決定に合わず、M024 の決定を見直すことになる

Open questions
- None

### M026 — settings-and-sands

Goal: `%APPDATA%\Sekka\config.json` の設定ファイルと設定のダイアログ（fcitx5-sekka の8項目）を足して変更を次の打鍵からすぐ効かせ、SandS と sticky shift をメモ帳と Edge で Linux 版と同じに使えるようにする。
Depends on: [M024]
Surfaces: 設定のダイアログ, Win11 仮想環境のメモ帳, Win11 仮想環境の Edge
Status: shipped
Archive: .project/archive/026-settings-and-sands
Integrated: ed6ed2c1a6d3a88ae0b8926588b98b47ea1404c7

Scope: in
- libsekka の C ABI に足す関数: キーの文字列（fcitx5 と同じ `Control+j` の書き方）を (keysym, modifiers) に読む関数と、後から起きる転送（SandS の Space を単独で離した時点の Space など）を文字の確定に替える設定（既定は off、fcitx5-sekka は使わない）。`capi.rs` の単体テストを付ける
- 設定ファイル `%APPDATA%\Sekka\config.json`（UTF-8 の JSON、serde_json）。8項目（DictionaryPath・UserDictionaryPath・TriggerKey の集合・SandS・StickyShiftKey・HintKey・SelectionKeys・候補の配置）、既定値は fcitx5-sekka と同じ。読むのはサーバだけで、TIP は候補の配置などをサーバの応答で受け取る
- サーバの読み直し: 設定の保存をパイプで知らせると、サーバが全 context に既存の設定関数と足した関数で当て直す（fcitx5-sekka の `reloadConfig` と同じ型）。不正な値は既定値に戻して利用者に知らせる
- 設定のダイアログ: Rust の別の exe（`embed-resource` の `.rc` のダイアログリソースと `DialogBoxParamW`）で8項目を編集し、一時ファイルと置き換えで保存する。キーの欄は「キーを押して設定」の捕捉を自前で作る
- SandS と sticky shift: Windows で転送を文字の確定に替える設定を on にし、SendInput の注入は使わない。この milestone の最初に、メモ帳と Edge で Space の単独タップの結果が Linux と同じかを確かめる
- サーバの統合テストに設定の読み込み・読み直し・SandS・sticky shift の打鍵列を足す。手確認の手順書に設定のダイアログと SandS・sticky shift を足す
- 設定ファイルの書き方と8項目を windows-sekka の文書に書く

Scope: out
- スタートメニューのショートカットとインストーラからの導入（M027。この milestone では exe を直接起こす）
- HKCU のレジストリや TOML での設定（SYNTHESIS で落とした案）、fcitx5-sekka の8項目より項目を増やすこと
- テキストでない場所（Edge のページのスクロールなど）での Space タップ（SYNTHESIS「キーを送り返せないことへの対応」で受け入れた差）

Success criteria
1. 設定のダイアログで変換キーを Ctrl-J から別のキー（例: Ctrl-O）に変えて保存すると、メモ帳を開き直さずに次の打鍵から `Kanji` + 新しいキー → 漢字 になり、Ctrl-J では変換されない。
2. 設定のダイアログで SandS を ON にすると、メモ帳と Edge で、スペースを押したまま `k` → スペースを離す → `anji` + Ctrl-J → 漢字、スペースだけを押して離す → 空白が1つ入る（押しっぱなしのリピートでも1つ）、が fcitx5-sekka の README の SandS の節と同じ結果になる。
3. 設定のダイアログで sticky shift のキーを設定すると、メモ帳と Edge で、そのキー → `kanji` + Ctrl-J → 漢字、そのキーを2回 → そのキーの文字が1つ入る、が fcitx5-sekka の README の sticky shift の節と同じ結果になる。
4. 設定のダイアログで選択キーを数字に、候補の配置を横に変えると、次の候補ウィンドウから1ページ10件・数字のラベル・横並びになる。ヒントのキーを空にするとヒントの絞り込みが効かなくなる。
5. 設定ファイルが無い状態では fcitx5-sekka と同じ既定値で動き、ダイアログで保存すると `%APPDATA%\Sekka\config.json` ができる。手で書いた不正な値は既定値に戻され、利用者に知らされる。
6. `capi.rs` の単体テストがキーの文字列の読み取りと転送を文字の確定に替える設定を確かめ、Windows の CI のジョブ（設定・SandS・sticky shift の打鍵列を含むサーバの統合テスト）と Linux の既存の CI のジョブが緑のまま。

Risks
- Space の単独タップを文字の確定で出す方式がメモ帳か Edge で Linux と違う結果になると、キーの送り返しの決定を作り直すことになる（SYNTHESIS confidence medium）
- 変換キーにアプリのショートカットと競合するキーを選ばれたときの扱い（憲章 III の「グローバルデフォルトと競合しない」の Windows での意味）
- キーの文字列の読み取りが fcitx5 の書き方と少しでも違うと、Linux と Windows で同じ設定が別のキーになる

Open questions
- None

### M027 — installer-and-dictionary

Goal: Inno Setup の setup.exe で、x64 と x86 の TIP・辞書サーバ・設定のダイアログ・生成したマスター辞書を入れて登録し、削除もでき、入れた版でメモ帳・Edge・32 ビットのアプリ・ストアアプリの全操作と性能の上限を確かめられる。
Depends on: [M025, M026]
Surfaces: setup.exe のインストーラ, Windows のインストールされているアプリの一覧, スタートメニューの設定のショートカット, Win11 仮想環境のメモ帳, Win11 仮想環境の Edge, Notepad++ の 32 ビット版, AppContainer のストアアプリ
Status: shipped
Archive: .project/archive/027-installer-and-dictionary
Integrated: 79c54f981b7b944c39fd604ec3f123fdf7a649ba

Scope: in
- マスター辞書の生成: ubuntu のジョブで libsekka の `sekka-dict-tool` により、固定コミットと SHA256 の SKK-JISYO.L から `master-dict.db` を作り、Windows のジョブに渡す。固定値は `fcitx5-sekka/cmake/FetchSkkJisyo.cmake` が正で、windows-sekka には写しを置き、一致を `tools/tests/` の検査で縛る。GPL-2.0-or-later の派生物としての `DICTIONARY` の告知を同梱する
- libsekka の `ImmutableFileDict::open` で `#[cfg(windows)]` のときだけ共有モードから `FILE_SHARE_WRITE`・`FILE_SHARE_DELETE` を外す（std の安全な API、`unsafe` も C ABI の変更も無い）。マップ中の辞書への書き込み・置き換えが拒まれることを Windows の CI のテストで確かめる。`sekka-dict-tool` の `#[cfg(unix)]` は残す
- Inno Setup の 64 ビットのインストーラ1つを `windows-latest` で作る（版を CI で固定して記録）: x64 の TIP・サーバ・設定 exe・マスター辞書・`DICTIONARY` を Program Files\Sekka に、x86 の TIP を Program Files (x86)\Sekka に置く。64 ビットと 32 ビットの regsvr32 で `DllRegisterServer`、利用者の入力方式への追加は `InstallLayoutOrTip`、サーバは HKLM の Run に登録してインストールの最後に起こす。スタートメニューに設定のダイアログの入口を置く
- 削除と更新: サーバを止め、`DllUnregisterServer` と入力方式からの削除を呼び、使用中で消せないファイルは再起動時の削除にして再起動を求める。`%APPDATA%\Sekka` の利用者のデータは残す
- 性能の記録（記録専用の行）: フル辞書の定常状態（20語×3周の変換の後）のサーバの `WorkingSetSize`・`PrivateUsage` とテスト用ホストの Sekka 有り無しの差、サーバ起動済みでの TIP の Activate から入力できるまでの時間、Ctrl-J の `KeyDown` から composition の更新までの遅延（23 回、先頭 3 回を捨てた中央値と最大値）。上限は 45MB・200ms・100ms で、初回の実測の後に5MB刻みで見直す
- 入れた版での通しの手確認: 手順書の全項目（M023〜M026 の打鍵表と操作表）を、setup.exe で入れた環境のメモ帳・Edge・Notepad++ の 32 ビット版・ストアアプリで確かめる。手順書には再起動を含める

Scope: out
- 署名（M028。この milestone の setup.exe と DLL は未署名）
- 公開 `windows-sekka` のリリースのジョブ（M028。この milestone はモノレポの CI で setup.exe を作る）
- WiX の MSI・MSIX（SYNTHESIS で落とした案）、ARM64
- Windows で `sekka-dict-tool` をビルドして辞書を生成すること（SYNTHESIS で落とした案）

Success criteria
1. 仮想環境で setup.exe を実行すると、管理者の確認の後に Sekka が入り、案内どおりにした後で入力方式の一覧に Sekka が出て、メモ帳で `Kanji` + Ctrl-J → 漢字 になる。辞書を手で置く手順も手でサーバを起こす手順も要らず、サインインし直してもサーバが起きている。
2. Windows のインストールされているアプリの一覧から Sekka を削除すると、入力方式の一覧から消え、Program Files と Program Files (x86) の下の Sekka のファイルが（再起動を案内された場合は再起動の後に）無くなり、`%APPDATA%\Sekka` の利用者のデータは残る。
3. メモ帳を開いたまま setup.exe で同じ版を入れ直すと失敗せずに終わり（使用中の DLL は再起動時の置き換えと案内され）、再起動の後も変換できて、登録した語が残っている。
4. setup.exe で入れた環境で、手順書の全項目（変換の打鍵表・候補ウィンドウの操作表・選び直し・文字種の切り替え・取消・ヒント・単語登録・SandS・sticky shift）がメモ帳と Edge で fcitx5-sekka の README と同じ結果になり、スタートメニューから開いた設定のダイアログで変えた変換キーが次の打鍵から効く。
5. setup.exe で入れた環境で、Notepad++ の 32 ビット版とストアアプリで M025 の成功基準 2・3 が同じ結果になる。
6. 性能の記録の行が CI に出て、サーバの Working Set とテスト用ホスト1つの TIP の増分の和が 45MB 以下、TIP の Activate から入力できるまでが 200ms 以下、遅延の中央値と最大値が 100ms 未満。
7. Windows の CI のテストで、マップ中のマスター辞書への書き込みと置き換えが拒まれ、Linux で生成した `master-dict.db` が Windows で読めることが確かめられている。windows-sekka の固定値の写しと `FetchSkkJisyo.cmake` の一致を縛る検査が `tools/tests/` にあって緑。
8. Windows の CI のジョブ（x86 の TIP のビルドと setup.exe の作成を含む）と Linux の既存の CI のジョブが緑のまま。

Risks
- 未署名の setup.exe と DLL は SmartScreen の警告が出て、Smart App Control が有効な環境では止められうる（M028 の署名まで accept risk）
- マップ中の辞書の置き換えが Windows で想定と違う形で拒まれ、更新の手順を作り直すことになる
- 初回の実測が上限を超えると、憲章 IV の Windows の数値の見直し（改訂の PR）が要る
- HKLM の Run と `InstallLayoutOrTip` の組み合わせで、インストール直後とサインインし直した後の振る舞いが違いうる

Open questions
- None

### M028 — publish-windows-sekka

Goal: libsekka の版上げと公開の後に公開ミラー `windows-sekka` を立ち上げ、公開タグの libsekka だけで単独にビルドでき、日英の README と setup.exe を載せたリリースを出す。
Depends on: [M027]
Surfaces: 公開リポジトリ windows-sekka の GitHub ページ, windows-sekka のリリースのページ
Status: shipped
Archive: .project/archive/028-publish-windows-sekka
Integrated: fccefd599dcc698f8ab2d78710a2c05e7ad8373f

Scope: in
- `tools/mirror.sh` の case に windows-sekka を足し、`PUBLISHING.md` の表・公開の順序・`mirror/*` タグに windows-sekka を足す。初回公開（公開リポジトリの作成、`git remote add`、英語の initial commit、`pub/windows-sekka`・`mirror/windows-sekka`）は人の操作として手順に書き、walkthrough に置く。手順を書く前に既存の公開の経路を一度通す（LESSONS 016）
- `tools/bump_version.py` に `windows-sekka [版] [--libsekka 版]` の枝を足し、自分の版（`windows-sekka/Cargo.toml`）と git 依存の libsekka のタグを書き換える（SONAME の規則は流用しない）。`tools/tests/test_mirror.py` に windows-sekka の検査を足し、release の形と README のインストール節の検査を Linux の `SUBTREES` とは別に足す
- `windows-sekka/.github/workflows/` の ci（公開タグの libsekka への git 依存だけで fmt・clippy・build・test）と release（`v*` タグで、タグと `Cargo.toml` の版の一致 → ubuntu で公開 libsekka の版タグの `sekka-dict-tool` による辞書の生成 → `windows-latest` で x64・x86 のビルドと setup.exe → `softprops/action-gh-release@v3` でインストーラと `SHA256SUMS` を載せる）
- `windows-sekka/README.md` と `windows-sekka/README.en.md`（同じ内容）: 入れ方・消し方・打鍵表と操作表・設定の8項目・ライセンス（GPL-3.0-or-later、辞書の告知）・未署名であることと SmartScreen の警告の回避の手順・Smart App Control の注意
- 版: milestone の終わりに libsekka と windows-sekka の版を `tools/bump_version.py` で上げる。windows-sekka の初版の版番号はこの milestone の define で作者に確かめる。公開の順は libsekka の版上げと公開が先、windows-sekka が後
- 署名: 最初の公開リリースは未署名で出す。公開の後に SignPath Foundation の無料の OSS 署名を申し込む（人の操作）。通った後の CI での署名はこの program の成功基準に入れない

Scope: out
- 有償のコード署名証明書・Microsoft の Artifact Signing（SYNTHESIS で落とした案）
- crates.io への libsekka の公開（SYNTHESIS で落とした案）
- fcitx5-sekka の公開ミラーとリリースの更新（通常の公開の流れで別に行う）
- windows-sekka を既存の `SUBTREES` に入れて Linux の検査を通すこと（SYNTHESIS で落とした案）

Success criteria
1. 公開リポジトリ `windows-sekka` の GitHub ページに、日本語の `README.md` と英語の `README.en.md` があり、同じ内容で入れ方・消し方・打鍵表と操作表・設定・未署名の警告の回避が書かれている。
2. 公開 `windows-sekka` のリリースのページに、公開の CI で作った setup.exe と `SHA256SUMS` があり、それを Win11 x64 の仮想環境で SmartScreen の警告を README の手順で越えて入れると、メモ帳で `Kanji` + Ctrl-J → 漢字 になる。
3. 公開 `windows-sekka` の CI が、モノレポの `[patch]` なしで公開 libsekka の版タグに依存してビルドとテストを通して緑。
4. 公開 libsekka に新しい版のタグがあり、この program で足した C ABI の関数を含む。`tools/bump_version.py` の windows-sekka の枝と `tools/tests/` の windows-sekka の検査があって緑。
5. ルート CI の Windows のジョブと Linux の既存の CI のジョブが緑のまま。

Risks
- libsekka の公開の版と windows-sekka の git 依存の版タグがずれると、公開ミラーが単独でビルドできない
- 公開リポジトリの作成・リモートの追加・SignPath への申し込みは人の操作で、待ちが milestone の完了を遅らせる
- SignPath Foundation の審査に通るか分からず、通らなければ未署名のまま配る（accept risk）
- 公開の手順の書き足しが既存の2つのサブツリーの公開の流れを壊す（Linux の検査を弱めない形で足す）

Open questions
- None

### M029 — ibus-walking-skeleton

Goal: 憲章を改訂して第4のサブツリー `ibus-sekka/` を足し、IBus のエンジンを登録して `Kanji` + Ctrl-J → 漢字 の変換と確定ができる最も細い一本道を作る。隔離した ibus-daemon の E2E を最初から並列で CI のゲートに載せ、IBus 版の危険な前提（実装の言語と IBus へのつなぎ方、隔離した ibus-daemon での打鍵）を実物で確かめる。
Depends on: [M028]
Surfaces: IBus の入力ソースの一覧, IBus が既定のデスクトップのテキストエディタ
Status: shipped
Archive: .project/archive/029-ibus-walking-skeleton
Integrated: ed0b3afb12b25ebfccf20524ea0cbdee026aba71

Scope: in
- 憲章の改訂（MINOR）: 第4のサブツリー `ibus-sekka/` と責務分離の表、原則 I（つなぎ方に応じた `unsafe` の扱い）、原則 II（IBus 版の単体テストと隔離した ibus-daemon の E2E）、原則 III（IBus での表示とエラーの伝え方）、品質ゲートの表の ibus-sekka の列。`CLAUDE.md` の構成表とコマンドに `ibus-sekka/` を足す。`ibus-sekka/` に触れる最初のコミットより前に landing させる
- `ibus-sekka/` の骨組み: エンジンの本体、component の XML、ビルド、単体テスト、ルート CI のビルドとテストのジョブ
- エンジンの登録と、変換と確定: ローマ字の打鍵がプリエディットに出て、Ctrl-J で変換し、Enter などで確定する（fcitx5-sekka の `docs/usage.md` の打鍵表の変換の行）
- E2E: 自前の dbus-daemon と隔離した ibus-daemon（専用の HOME・XDG、`DISPLAY`・`WAYLAND_DISPLAY` なし）にエンジンを登録して打鍵し、プリエディットと確定の文字を読み取る。テストごとに隔離して `pytest-xdist` で並列に走らせ、ルート CI のゲートに入れる

Scope: out
- 候補ウィンドウ・選び直し・文字種の切り替え・取消・ヒント・リアルタイムガイド・Ctrl-X（M030）
- 単語登録・SandS・sticky shift・設定・エラーの通知（M031）
- deb・rpm・Nix flake・公開ミラー・リリース（M032）
- fcitx5 版の E2E の並列化（この program の外）

Success criteria
1. 隔離した ibus-daemon の E2E で、エンジン Sekka を選んで `Kanji` + Ctrl-J を打つとプリエディットが 漢字 になり、Enter で 漢字 が確定する。打鍵表の変換の行（`kanJi` + Ctrl-J → 感じ など）が fcitx5 版と同じ結果になる。
2. IBus の E2E のジョブがルート CI で並列に走って緑で、fcitx5 版・Windows 版・libsekka の既存のジョブも緑のまま。
3. 憲章に ibus-sekka が加わり、`CLAUDE.md` の構成表とコマンドに `ibus-sekka/` がある。
4. IBus が既定のデスクトップで ibus-sekka を手で入れると、入力ソースの一覧に Sekka が出て、テキストエディタで `Kanji` + Ctrl-J → 漢字 になる。

Risks
- 隔離した ibus-daemon が実デスクトップの IBus・dconf に触れずには動かず、隔離のやり方を作り直すことになる
- libibus を FFI で呼ぶ場合、GObject のサブクラスを Rust から作る `unsafe` が広がる
- IBus の DBus を直接話す場合、IBusText・IBusLookupTable の直列化が IBus の版で変わる
- GNOME の IBus の手確認の環境が用意できず、成功基準 4 が確かめられない

Open questions
- [RESEARCH] 実装の言語と IBus へのつなぎ方（Rust で libsekka を rlib でリンクし (a) libibus を FFI で呼ぶか (b) zbus で DBus を直接話すか、C（GObject）か）
- [RESEARCH] 隔離した ibus-daemon にエンジンを登録して打鍵し、プリエディットと確定を読み取れるか。テストごとの隔離で並列に走らせられるか
- [NEEDS-USER] IBus が既定のデスクトップで手で確かめる環境

### M030 — ibus-candidates-and-editing

Goal: IBus 版で、候補の選択と変換の直しに関わる操作を fcitx5 版と同じ打鍵で使えるようにする。
Depends on: [M029]
Surfaces: IBus が既定のデスクトップのテキストエディタ, IBus の候補ウィンドウ
Status: shipped
Archive: .project/archive/030-ibus-candidates-and-editing
Integrated: f495727ba6cb8c947ed31b0c5448623a5ed7b9c9

Scope: in
- 候補: `IBusLookupTable` に libsekka の候補・ページ・ラベルを写し、ページ送りとラベルのキーで選ぶ
- 選び直し（Ctrl-U・Ctrl-I・Ctrl-K の段を含む）・文字種の切り替え（Ctrl-U・Ctrl-I・Ctrl-K・Ctrl-L・Ctrl-E）・取消（Ctrl-G・Esc）
- ヒントによる候補の絞り込み（変換した後のヒントを含む）
- リアルタイムガイド（常に出す。子音の打ちかけで保ち、約 0.4 秒止まると切り替える）を IBus の表示に写す
- 辞書の項目の削除（Ctrl-X とラベルのキー、確認つき）
- E2E: 上の操作を fcitx5 版の E2E と同じ期待で足す（並列のまま）

Scope: out
- 単語登録・SandS・sticky shift・設定・エラーの通知（M031）
- 配布と公開（M032）

Success criteria
1. 隔離した ibus-daemon の E2E で、fcitx5-sekka の `docs/usage.md` の操作表のうち候補・ページ送り・ラベル・選び直し・文字種の切り替え・取消・ヒント・Ctrl-X の行が、fcitx5 版と同じ結果になる。
2. 隔離した ibus-daemon の E2E で、リアルタイムガイドが打鍵のたびに Ctrl-J で出る第1候補を示し、子音の打ちかけでは前のガイドを保ち、約 0.4 秒止まると切り替わる。
3. IBus が既定のデスクトップのテキストエディタで、候補ウィンドウにラベルとページが出て、ラベルのキーで選べる。
4. ルート CI のジョブがすべて緑のまま。

Risks
- IBus の候補ウィンドウ（パネル）がデスクトップごとに違い、ラベルやガイドの見え方が揃わない
- リアルタイムガイドの時間で切り替える表示を、IBus のエンジンから時計で起こす仕組みが要る

Open questions
- [RESEARCH] リアルタイムガイドと単語登録のプロンプトを、IBus のどの表示（auxiliary text・プリエディット・候補の上）に写すか

### M031 — ibus-registration-sands-settings

Goal: IBus 版で、単語登録・SandS・sticky shift を fcitx5 版と同じ打鍵で使えるようにし、設定とエラーの通知を用意する。
Depends on: [M030]
Surfaces: IBus が既定のデスクトップのテキストエディタ, IBus 版の設定, デスクトップの通知
Status: shipped
Archive: .project/archive/031-ibus-registration-sands-settings
Integrated: d3b9f69faff0ac332d507f93cbd9749750553024

Scope: in
- 単語登録（Ctrl-R、送り仮名付きを含む、入れ子の登録、登録中の下線）。単語の行とプロンプトの2行を IBus の表示に写す
- SandS と sticky shift: キーの離し（`IBUS_RELEASE_MASK`）を libsekka に渡す
- 設定: 変換キー・選択キーなど fcitx5-sekka の設定項目に相当するもの。置き場所と形式は research で決める
- エラーの通知: 辞書を開けないときなどに、黙って失敗せずデスクトップの通知などで知らせる（憲章 III のサイレント障害の禁止）
- E2E: 上の操作を足す（並列のまま）

Scope: out
- 配布と公開（M032）
- 設定の GUI のツール（research で要ると決まった場合は別に扱う）

Success criteria
1. 隔離した ibus-daemon の E2E で、fcitx5-sekka の `docs/usage.md` の単語登録・SandS・sticky shift の行が fcitx5 版と同じ結果になる。
2. 設定で変えた変換キーが、IBus 版で効く。
3. 辞書を開けないとき、打鍵が黙って素通しにならず、利用者に知らせが出る。
4. ルート CI のジョブがすべて緑のまま。

Risks
- アプリによっては IBus がキーの離しを渡さず、SandS が働かない
- 設定に GSettings を選ぶと、スキーマのインストールが Nix と相性が悪い

Open questions
- [RESEARCH] 設定の置き場所と形式（設定ファイルか GSettings か）と、読み直しの仕方
- [RESEARCH] エラーの通知の手段（`org.freedesktop.Notifications` など）

### M032 — ibus-packaging-and-publish

Goal: IBus 版を deb・rpm・Nix flake で配り、公開ミラー `ibus-sekka` を立ち上げて、日英の README とリリースを出す。
Depends on: [M031]
Surfaces: 公開リポジトリ ibus-sekka の GitHub ページ, ibus-sekka のリリースのページ, IBus が既定のデスクトップのテキストエディタ
Status: shipped
Archive: .project/archive/032-ibus-packaging-and-publish
Integrated: null

Scope: in
- パッケージ: deb（Ubuntu 26.04）・rpm（Fedora 44・45）・Nix flake（NixOS の `i18n.inputMethod.ibus.engines` で入れられる形）。fcitx5-sekka の流れ（`release.yml`・`nfpm`・Cachix）に倣う
- 公開: `tools/mirror.sh` と `PUBLISHING.md` に ibus-sekka を足し、`tools/bump_version.py` に ibus-sekka の枝、`tools/tests/` に検査を足す。初回公開（公開リポジトリの作成など）は人の操作として手順に書く
- 文書: `ibus-sekka/README.md` と `README.en.md`、`docs/` の日英（同じ内容）
- 版: milestone の終わりに `tools/bump_version.py` で版を上げる。ibus-sekka の初版の版番号は define で作者に確かめる
- 入れた版での通しの手確認: 手順書の全項目を、パッケージで入れた IBus が既定のデスクトップで確かめる

Scope: out
- ディストリビューションの公式リポジトリへの登録
- fcitx5-sekka・windows-sekka の公開（通常の公開の流れで別に行う）

Success criteria
1. 公開リポジトリ `ibus-sekka` の GitHub ページに、同じ内容の日本語の `README.md` と英語の `README.en.md` がある。
2. 公開 `ibus-sekka` のリリースのページに、公開の CI で作った deb・rpm と `SHA256SUMS` がある。
3. IBus が既定のデスクトップでリリースの deb か rpm を入れると、入力ソースに Sekka を足せて、手順書の全項目が fcitx5 版と同じ結果になる。
4. NixOS で ibus-sekka の flake を `i18n.inputMethod.ibus.engines` に足すと、Sekka を選べる。
5. ルート CI のジョブがすべて緑のまま。

Risks
- Ubuntu・Fedora の IBus の版の違いで、component の置き場所や表示が変わる

Open questions
- None
