# Synthesis

<!-- Written by the decider role. The planner treats Decisions as settled.
     Program scope（windows-sekka）。入力: .project/CHARTER.md（INTENT の代わり）、
     .project/research/RESEARCH.md と evidence-{domain,stack,pitfalls,similar,capability-map,codebase}.md、
     DOCS-AUDIT.md、.specify/memory/constitution.md 6.1.0、.project/LESSONS.md。
     roadmapper も読む前提で、milestone の切り分けに効く依存を For the planner に書いた。 -->

## Settled

<!-- Choices closed by an intent constraint or the existing codebase.
     One line each, citing the settling source. No invented runner-ups. -->
- 置き場所と公開 — モノレポの第3のサブツリー `windows-sekka/`、公開ミラー `windows-sekka` を `tools/mirror.sh` の subtree の流れに載せる（CHARTER Constraints「置き場所」）
- 憲章の改訂の時期 — program の最初の milestone で、`windows-sekka/` の最初のコミットより前に PR で行い、メンテナ全員一致の承認を要する（CHARTER Full scope「憲章の改訂」・Constraints「憲章」、憲章 6.1.0「ガバナンス」）
- 統合 — 各 milestone は `gsd-path/M###` から `master` への PR（CHARTER Constraints「統合」、STATE.md `integration_default: pull-request`）
- 確認する環境 — 作者の Windows 11 / x64 の仮想環境で手で確かめる。Office は無い（CHARTER Constraints「確認する環境」）
- 対象のアーキテクチャ — x64 の Windows 11。ARM64 は範囲外（CHARTER Vision・Constraints「確認する環境」、evidence-similar.md § 32 ビット・ARM64 の扱いは「各アーキテクチャの TIP DLL を作り、サーバは 64 ビット1つ」か「全部を各アーキテクチャで作る」かに分かれる）
- 開発環境 — 手元は Linux（NixOS、Nix flake の dev shell）だけ。Windows のビルドとテストは GitHub Actions の Windows ランナーと仮想環境で行う（CHARTER Constraints「確認する環境」）
- 期限 — なし（CHARTER Constraints「期限」）
- Linux 版を壊さない — fcitx5-sekka の挙動と E2E、Linux の既存 CI ジョブ（fmt・clippy・test・GoogleTest・E2E・commitlint）は緑のまま（CHARTER vetoes 1・Constraints「既存のゲート」）
- C ABI は足すだけ — 既存の `sekka_*` 33 関数の形と意味は変えない。新しい判断は新しい関数で足す（CHARTER vetoes 2、evidence-capability-map.md § C ABI の関数は HEAD でも 33 個で、M014 から一つも増減していない）
- 変換を Windows 側に複製しない — 要る判断は libsekka へ移して Linux と Windows で共有する（CHARTER vetoes 3）
- 32 ビットとストアアプリ — 学習・単語登録を含めて通常のアプリと同じに動くことを完了の条件にする（CHARTER Constraints・Corrections 2026-12-08「4. (b)」、Program success criteria 3）
- 言語 — 公開サブツリー内のコードコメントと `README.en.md` は英語、それ以外の文書・モノレポのコミットは日本語、README は日英同じ内容（CHARTER Constraints「言語」、憲章「基本方針」）
- 版と公開 — 版上げは機能の milestone の最後の task で `tools/bump_version.py` を使い、版上げだけの milestone は作らない。libsekka の公開と SONAME の運用は守る（CHARTER Constraints「版と公開」、`CLAUDE.md`）
- 文書の裁定 — DOCS-AUDIT #1・#3・#4 は fix-doc（`planned: no`）、#2（憲章 IV の 5ms・1ms）は accept-drift。#1・#3 は憲章の改訂と同じ PR で扱う（CHARTER Constraints「文書と実装の食い違いの裁定」、DOCS-AUDIT.md User rulings）
- 遅延の上限 — 憲章 IV のエンドツーエンド 100ms 以下を Windows 版にも当てはめる（CHARTER Constraints「性能」）
- IME の方式 — Windows 11 の IME は TSF のテキストサービス（アプリのプロセスに読み込まれる COM の in-proc DLL）でなければならない。IMM32 は阻止される（evidence-domain.md § Windows 11 の IME は TSF のテキストサービス（アプリのプロセスに読み込まれる DLL）でなければならず）
- 登録の作法 — `ITfInputProcessorProfileMgr::RegisterProfile` とカテゴリの登録で行い、レジストリを直接書かない。すぐ使えるようにするには `InstallLayoutOrTip`（evidence-stack.md § Microsoft は IME の登録を `RegisterProfile` で行い、レジストリを直接書かないよう求める）
- キーの表現 — libsekka が受けるのは X11 の keysym と修飾ビット Shift 0x1・Ctrl 0x4・Alt 0x8・Super 0x40。値を解釈するのは印字可能 ASCII 0x20〜0x7E と特殊キー約 20 個だけ（evidence-capability-map.md § libsekka が値を解釈する keysym は「印字可能 ASCII 0x20〜0x7E」と特殊キー約 20 個だけ）
- 既に libsekka にある判断 — SandS・sticky shift・ヒント（M021 を含む）・選択キー・選び直し・文字種の切り替え・取消・単語登録の状態機械・ガイドの時間・キーを離したことの解釈は libsekka 済み。Windows 側は OnKeyUp を渡し、残り時間でタイマーを張るだけ（evidence-capability-map.md § ガイドの時間・SandS・sticky・キーを離したことの判断は既に libsekka にあり）
- 辞書のパス — libsekka 本体に OS 依存のパス・XDG は無く、パスはフロントエンドが UTF-8 で渡す。`%APPDATA%` などの既定は Windows 側が決める（evidence-capability-map.md § libsekka 本体には OS 依存のパス・XDG・`#[cfg]` が無く）
- ツールチェーン — Rust は `rust-toolchain.toml` の 1.100.1 固定のまま（evidence-codebase.md § Map「Stack」、evidence-stack.md § `windows-latest` は VS 2026・Rust 1.100.1・Inno Setup 6.7.1・WiX 3.14 を載せた Windows Server 2025 の像）
- ライセンス — windows-sekka は libsekka（GPL-3.0-or-later）を静的にリンクする部分を含むので GPL-3.0-or-later（evidence-stack.md § Rust だけで書いた実働の TSF IME（windows-chewing-tsf）が今も活発で、TIP は cdylib＋エンジンのクレート直結）
- Review panel — off（CHARTER「Review panel: off」）

## Decisions

<!-- One block per genuinely open choice the evidence resolved. -->
### 実装言語と libsekka の結び方（windows crate の版と Send/Sync）

- **Decision**: windows-sekka は Rust で書く。TSF の COM クラスは `windows`／`windows-core` crate の `#[implement]` で実装し、版は 0.62 系に固定して `Cargo.lock` をコミットする（0.101 への上げは後の独立した task）。libsekka は rlib として下の「プロセス構成」で決める辞書サーバの exe に静的にリンクし、別の `sekka.dll`（cargo-c）は使わない。サーバから呼ぶ入口は `sekka::capi::sekka_*`（C ABI の関数、足したものを含む）に限り、Linux と同じ判断・同じ `catch_unwind` を通す。Send/Sync の論点は次で閉じる: libsekka の状態（`SekkaContextFfi`、Send/Sync の無い `Dictionary`）はサーバの中の1本の所有スレッドだけが持ち、パイプの入出力スレッドとはメッセージで受け渡すので、libsekka に Send/Sync を足さず `unsafe impl Send/Sync` も書かない。TIP の COM オブジェクトは libsekka を持たないので、0.62 の `#[implement]` では TIP の状態を `RefCell`／`Cell` で持ち、TSF の呼び返し（同期の edit session）をまたいで借用を保たない。
- **Runner-up**: (1) windows 0.101.0（最新）。COM 実装に `'static + Send + Sync` を要求するため、TIP の状態を `Mutex` で包むか `unsafe impl` で主張することになり、TSF の同期 edit session の再入でロックを保ったまま呼び返される危険を新たに抱える。実働の前例（windows-chewing-tsf）は 0.62.2 に留まっているので、最初は前例の版に揃えた。(2) C++（素の COM か ATL）で書き libsekka を staticlib で結ぶ。CorvusSKK という成熟した前例はあるが、Windows 専用の CMake/MSBuild のビルド系と、`fcitx5-sekka/src/sekka.h` に続く手書きの C ABI 宣言の三重管理が増え、Linux の Nix からの型検査もできない。(3) PIME に載せる。Python/Node.js の層が増え「薄い層」にならない。
- **Evidence**: evidence-stack.md § Rust だけで書いた実働の TSF IME（windows-chewing-tsf）が今も活発で、TIP は cdylib＋エンジンのクレート直結; evidence-stack.md § windows crate の最新は 0.101.0 で、COM 実装に `'static + Send + Sync` を要求する; evidence-stack.md § libsekka は crates.io に無く rlib を出しているので、(A) は path か git の依存で結ぶ; evidence-stack.md § TIP が別の DLL（`sekka.dll`）に依存すると、アプリのフォルダ・System32・PATH などしか探されない; evidence-stack.md § PIME は C++ の TSF DLL＋Python/Node.js のバックエンドで、層が増える; evidence-similar.md § Rust の TSF 実装は windows crate の `#[implement]` が定型で、エンジンが Rust ならクレートを直接リンクしている; evidence-codebase.md § 辞書の Dictionary trait は Send/Sync を要求しない; evidence-codebase.md § C++ 側の C ABI 宣言は手書きで、cbindgen 生成ヘッダは使われていない; evidence-pitfalls.md § libsekka の C ABI は全関数がパニックを捕まえているが、SEH 例外・別の std の混在・背景スレッドはホストのアプリごと落としうる
- **Confidence**: medium — 0.62 系が Rust 1.100.1 と windows-latest で通ることは wave 1 で確かめる

### プロセス構成とユーザー辞書の共有（Microsoft の指針との食い違いを含む）

- **Decision**: TIP の DLL（各アプリのプロセスに入る薄いクライアント）と、ログオンユーザーの権限（Medium の整合性）で利用者ごとに1つだけ動く辞書サーバの exe（仮称 `sekka-server.exe`、64 ビット）に分ける。サーバが libsekka を抱え、マスター辞書の mmap とユーザー辞書（sled、`%APPDATA%\Sekka\user-dict.db`）を1プロセスだけで開き、TIP の文脈ごとに libsekka の context を1つ持つ。TIP はキー（VK・ToUnicodeEx の文字・修飾の状態・離したか）をパイプで送り、サーバは libsekka の結果（プリエディット・カーソル・確定文字列・候補のページとラベル・ガイド・転送の扱い）を1つの応答で返す。TIP は結果を TSF に写すだけで、判断を持たない。パイプは `\\.\pipe\` 直下の利用者ごとの名前（利用者 SID を含む）で、SDDL は DACL に AC（ALL APPLICATION PACKAGES）・SY・BA・利用者 SID への許可、SACL に Low の必須ラベル（CorvusSKK・Mozc・PIME・chewing と同じ形。BU を許す azooKey の形は採らない）。TIP のパイプ呼び出しには時間切れを付け、サーバにつながらない・応答が来ないときはキーを食べずに素通しし、利用者に分かる形で知らせる（憲章 III のサイレント障害の禁止）。Microsoft の IME 要件の「AppContainer 間の共有は web サービス」「規則の回避は malware 扱いされうる」との食い違いは、web サービスが憲章 IV の「すべての処理はローカルで完結する」と CHARTER の基準 3 に反するため採れず、明示的な ACL 付与（要件自身が辞書について認める手段）と5つの現役実装の慣行に従う側を選ぶ。この判断は Still unknown に残し、仮想環境で阻止されないことを確かめる。
- **Runner-up**: DLL だけの構成（windows-chewing-tsf・akaza-ime の形）で TIP ごとに libsekka とユーザー辞書を持つ。落ちた理由: sled の排他ロックで2つ目のプロセスではユーザー辞書が開けず（Windows ではロック待ちも効かない）、Low/AppContainer からは `%APPDATA%` に書けず、パッケージ化されたアプリでは新しいファイルがパッケージごとに振り替えられて黙って別の辞書になり、sled の背景スレッドが DLL の解放やアプリの終了で他人のアプリを落としうる。保存方式を「各プロセスが複製を持ち rename で書き戻す」に替えても学習は最後に書いた側が勝ち、基準 3 の共有を満たさない。mozc のようにサーバを Low で動かす案は、データが LocalLow に限られ既存の Linux と同じユーザー辞書の置き場所（`%APPDATA%`）と合わないので落ちた。
- **Evidence**: evidence-pitfalls.md § TIP の DLL ごとにユーザー辞書を開くと、2つ目以降のアプリのプロセスでは学習と単語登録が黙って効かなくなる; evidence-pitfalls.md § ストアアプリ（AppContainer）の中の IME は %APPDATA% のユーザー辞書を既定では読み書きできず、MS はプロセス間の共有に「web service」を勧め、回避は malware 扱いと書く; evidence-pitfalls.md § CorvusSKK はユーザー辞書を辞書管理プロセスに持たせ、AppContainer と Low 整合性から接続できる名前付きパイプと、DLL・設定ファイルへの ACL で動かしている; evidence-pitfalls.md § sled は利用者のプロセスに背景スレッドを立てるので、TIP の DLL の中で開くと DLL の解放とプロセス終了で壊れうる; evidence-domain.md § CorvusSKK・Mozc・PIME の3つが、ユーザー権限の別プロセスが「AC に許可・Low ラベル付き」の名前付きパイプを持ち、TIP がそこへ接続する同じ構成を取る; evidence-domain.md § Microsoft は app container の中の IME に「辞書は Program Files か ACL」「プロセス間の共有は web サービス」を求め; evidence-domain.md § パッケージ化されたデスクトップアプリの中では、%APPDATA% への新しいファイルと HKCU への書き込みがパッケージごとの場所へ振り替えられうる; evidence-domain.md § AppContainer は低い整合性レベルで動き、DACL はユーザーと AppContainer の両方の許可の積になる; evidence-similar.md § CorvusSKK は「各プロセスの TIP DLL＋ログオン時に起動する1つの辞書管理プロセス」で; evidence-similar.md § AppContainer（ストアアプリ・Edge）からの接続は、パイプの DACL に ALL APPLICATION PACKAGES（AC）と低い整合性ラベルを付けるのが各実装の共通形; evidence-similar.md § Microsoft の IME 要件は AppContainer 間のデータ共有に「web サービス」を勧め; evidence-similar.md § mozc は TIP を4種（32・64・ARM64・ARM64X）作り、変換サーバと候補ウィンドウの描画プロセスを別にし; evidence-similar.md § windows-chewing-tsf は「Rust の DLL だけ」に戻し
- **Confidence**: medium — AppContainer の TIP からパイプにつながることは wave 1 で確かめる

### 辞書サーバの起動

- **Decision**: インストーラがサーバを `HKLM\...\CurrentVersion\Run` に登録してログオン時に利用者の権限で起こす（CorvusSKK・mozc の broker・PIME の形）。TIP はサーバが居ないとき（利用者ごとの名前の mutex で判定）に限り、TIP が AppContainer でも Low でもない（トークンの整合性と `TokenIsAppContainer` で判定）場合だけ、DLL と同じフォルダの exe を `CreateProcessW` で起こす。AppContainer・Low の TIP は起こさず、上の素通しと通知に落ちる。インストール直後は、インストーラが最後にサーバを起動する。
- **Runner-up**: TIP が常にサーバを起こす（CorvusSKK の `_StartManager` の形だけに頼る）。AppContainer の TIP から起こした子はコンテナを受け継いで `%APPDATA%` に書けない恐れがあり、一次資料で否定できないので落ちた。ログオン時の起動だけに頼る案は、サーバが落ちた後に再ログオンまで直らないので、Medium の TIP からの起こし直しを足した。
- **Evidence**: evidence-similar.md § CorvusSKK は「各プロセスの TIP DLL＋ログオン時に起動する1つの辞書管理プロセス」で; evidence-similar.md § mozc は TIP を4種（32・64・ARM64・ARM64X）作り、変換サーバと候補ウィンドウの描画プロセスを別にし; evidence-domain.md § CorvusSKK の TIP は辞書管理プロセスが居なければ自分で CreateProcessW する作りで、app container の中から起こすとどうなるかは文書で確かめられなかった; evidence-pitfalls.md § CorvusSKK はユーザー辞書を辞書管理プロセスに持たせ; evidence-domain.md § AppContainer で動いているかは Task Manager の「分離」列か TokenIsAppContainer で確かめられる
- **Confidence**: low — AppContainer から起こした子のトークンは wave 1 で確かめる

### TSF の最小構成と参照実装

- **Decision**: 最初の一本道は `ITfTextInputProcessorEx`・前面の `ITfKeyEventSink`（Test 段と本番段、KeyUp も）・`ITfCompositionSink`・`ITfThreadMgrEventSink`／`ITfThreadFocusSink` と edit session（キー処理の中は `TF_ES_SYNC`、ガイドのタイマーなどキー処理の外は `TF_ES_ASYNCDONTCARE`）だけで作る。表示属性（入力中と変換対象の少なくとも2種、`GUID_PROP_ATTRIBUTE`）、`ITfCandidateListUIElement`、カテゴリ8つの登録（`GUID_TFCAT_TIPCAP_IMMERSIVESUPPORT`・`UIELEMENTENABLED`・`SECUREMODE` などを含む、SampleIME と CorvusSKK と同じ集合）は後の milestone で足す。LANGID は 0x0411。モードレスなので `GUID_LBI_INPUTMODE` のモードアイコンは出さない。参照は CorvusSKK（MIT、日本語、パイプと ACL）・SampleIME（MIT、部品の全体）・mozc（BSD、Test 段と部品の分け方）をコードの取り込み元とし、windows-chewing-tsf（GPL-3.0）と akaza-ime（MIT）は Rust での書き方の参考にする。取り込むときは出典とライセンスの告知を残す。アプリが composition を打ち切った（`OnCompositionTerminated`）ときは、fcitx5-sekka の `reset` と同じく libsekka の `sekka_context_finalize_for_reset` 相当を呼ぶ。
- **Runner-up**: SampleIME の全部品を最初から写す。言語バー・Compartment・検索統合など Sekka に要らない部品まで抱え、2016 年以降更新が無いので落ちた。
- **Evidence**: evidence-domain.md § TSF のテキストサービスの最小構成は MS の SampleIME が1つの C++ サンプルで示し、CorvusSKK も同じ部品・同じカテゴリを持つ; evidence-domain.md § composition は StartComposition/EndComposition で扱い、文書の変更は edit session の中だけ; evidence-domain.md § プリエディットの見た目は表示属性（GUID_PROP_ATTRIBUTE）で出し、描くのはアプリ; evidence-domain.md § 言語バーは無く、Windows 8 以降は入力インジケータに IME のブランドアイコンとモードアイコン1つが出る; evidence-similar.md § TSF の最小構成は ITfTextInputProcessorEx・ITfKeyEventSink・ITfCompositionSink と編集セッションで、表示属性・言語バーなどは足し物; evidence-similar.md § 取り込みに使えるライセンスは MIT（CorvusSKK・SampleIME・akaza-ime・azooKey-Windows）と BSD（mozc）で
- **Confidence**: high

### 候補ウィンドウの描き方

- **Decision**: TIP のプロセスの中で、自前の Win32 のポップアップ（`WS_EX_TOOLWINDOW | WS_EX_TOPMOST | WS_EX_NOACTIVATE`、`ITfContextView::GetWnd`（失敗なら `GetFocus`）を owner にした owned window）を GDI（`ExtTextOutW`／`DrawTextW`）で描く。DPI awareness は宣言せずアプリのプロセスに合わせ、表示・非表示・移動で `EVENT_OBJECT_IME_SHOW`／`HIDE`／`CHANGE` を出す。`ITfCandidateListUIElement`（＋Behavior）を実装して `BeginUIElement` で届け出、pbShow が FALSE なら描かずにアプリへ渡す。並べる内容（ページの候補・ラベル・総ページ・現在ページ）はサーバが libsekka の足した関数で組み立てて返し、TIP は並びを変えずに描く（憲章 III の「結果を改変しない」）。ナレーター向けの UIA は program の範囲外（決定「候補ウィンドウのアクセシビリティ（UIA）」）。
- **Runner-up**: mozc のように別プロセス（renderer）で描く。windows-chewing-tsf が「UI layering privilege issues」で撤回した経験があり、プロセスが1つ増えるので落ちた。Direct2D／DirectWrite で描く案は、GDI で足りる表示に対して依存と初期化が増えるので後回し（必要になれば差し替えられる）。
- **Evidence**: evidence-domain.md § 候補ウィンドウは「自前の Win32 ウィンドウ＋ITfCandidateListUIElement」が標準の形で、UILess のアプリでは描かずにアプリへ渡す; evidence-domain.md § 候補ウィンドウには owned window・DPI 非宣言・タッチキーボード回避・light dismiss・UIA の決まりがある; evidence-similar.md § 候補ウィンドウは全実装が自前の Win32 ポップアップで描き、多くは ITfCandidateListUIElement も実装する; evidence-similar.md § windows-chewing-tsf は「Rust の DLL だけ」に戻し、別プロセスの UI を撤回
- **Confidence**: high

### キーの読み替え（VK から keysym へ）

- **Decision**: OS の状態を集めるのは TIP、写像の判断は libsekka に置く。TIP は `OnTestKeyDown`／`OnKeyDown`／`OnKeyUp` の wParam（VK）・lParam（スキャンコード・拡張キー）と `GetKeyboardState` を読み、`ToUnicodeEx` を wFlags の bit 2（キーボードの状態を変えない）を立てて2回呼ぶ（修飾そのままの文字と、Ctrl・Alt を落としたキー状態での文字）。VK_PACKET はその文字を使う。これらと修飾の状態（VK_SHIFT・CONTROL・MENU・LWIN／RWIN）をパイプで送り、サーバが libsekka に足した純粋な関数（C ABI に追加、OS の API は呼ばない）で (keysym, modifiers) に写す。規則は fcitx5-sekka と同じ結果になるよう: 印字可能文字は文字の値、非印字は VK からの固定表（BackSpace 0xFF08・Tab・Return 0xFF0D・Escape 0xFF1B・Left/Up/Right/Down・Home・End・PageUp/Down・Delete 0xFFFF・修飾キー単独・F キー）、Ctrl／Super 付きの英字は VK 0x41〜0x5A の大文字、Alt だけのときは Ctrl・Alt を落とした文字、修飾は 0x1／0x4／0x8／0x40。VK の数値をそのまま keysym として渡すことはしない。表は libsekka の単体テストで固め、Linux の CI でも走る。
- **Runner-up**: 写像を丸ごと Windows 側（TIP）に置く（capability-map の傾き）。OS の API に依存する部分は確かに TIP にしか置けないが、表と規則（どの keysym を渡すか）は OS の API を要さず、CHARTER が「libsekka の Windows 対応」に「Windows のキーを libsekka の keysym に読み替える方法」を入れていること、Linux の CI で単体テストが走ること、TIP を判断の無い層に保てることから、規則の部分は libsekka に置いた。
- **Evidence**: evidence-capability-map.md § VK の数値をそのまま keysym として渡すと壊れる。VK 0x21〜0x2E は X11 の印字可能文字の値と重なる; evidence-capability-map.md § 印字可能文字は `ToUnicodeEx` で配列に追従して得られ、Windows 10 1607 以降は wFlags bit 2 でキーボードの状態を変えずに呼べる; evidence-capability-map.md § fcitx5-sekka は「Shift は rawKey から、Alt だけのときは rawKey の keysym、それ以外は normalize 後の keysym」を渡す; evidence-domain.md § 仮想キーは配列に依存しない「目的」で、印字できる文字は ToUnicodeEx で得る; evidence-domain.md § libsekka が受ける keysym は「印字できる ASCII＝Unicode と同値」と「0xFFxx の小さな集合」で、VK からの表で写せる; evidence-domain.md § Ctrl 付きの英字キーは配列表の Ctrl 列に文字が無く、英字は VK（0x41-0x5A）から得るのが確実（推定）
- **Confidence**: low — Ctrl・Alt 付きのキーが前面のキーシンクに届くか、AppContainer の中で ToUnicodeEx が同じに動くかは wave 1 で確かめる

### libsekka へ移す判断の範囲と C ABI の足し方

- **Decision**: 既存の33関数は変えず、次を新しい関数として足す。(B1〜B3) 変換キーの集合を (keysym, modifiers) の組で受ける設定関数と、変換キーの判定・SandS の Space の先回し・`space_is_trigger` の算出を含む別名のキーの入口。fcitx5 の `normalize()` と同じ畳み方（Shift だけの英字は Shift を落とす、他の修飾付きの小文字は大文字、Shift＋記号は Shift を落とす、修飾キー自身が変換キーのときの特例）は libsekka に書く。(B4) sticky・ヒントのキーを (keysym, modifiers) で受ける設定関数（修飾付きは無効にする判断を libsekka に）。(B5・B6) 候補のページの先頭・件数・総ページ・現在ページ・i 番目のラベル・UI からの次ページ／前ページを返す関数（選択キーの文字列は libsekka に渡したものだけを使い、フロントエンドで二重に持たない）。(Windows で要る分) 下の「OnTestKeyDown」の問い合わせ関数、「キーを送り返せない」ための転送を文字の確定に替える設定、上の「キーの読み替え」の写像関数、キーの文字列（`Control+j` の書き方）を (keysym, modifiers) に読む関数。fcitx5-sekka は判断を移す milestone で新しい入口とページ・ラベルの関数へ乗り換え、`sekka.cpp`・`sekkacandidatelist.cpp` から重複した判断を消す。守りの基準は既存の E2E を変えずに通すこと（変えてよいテストは打鍵の箇所から探して task の files に並べる）。手書きの宣言（`fcitx5-sekka/src/sekka.h`）は同じ task で足す。プリエディットのカーソルの UTF-8 から UTF-16 への換算は判断でないので Windows 側（TIP）で行う。
- **Runner-up**: fcitx5-sekka は乗り換えず、Windows だけが新しい関数を使う。判断が fcitx5-sekka と libsekka の二か所に残り、CHARTER の「Linux と Windows で共有する」に反するので落ちた。既存の `sekka_context_process_key_event` に変換キーの判定を足す案は、関数の意味を変えて veto 2 と `e2e/test_config_trigger_key.py` に触れるので落ちた。
- **Evidence**: evidence-capability-map.md § fcitx5-sekka にあって Windows でも要る判断は、HEAD でも「変換キーの判定・SandS の Space の先回し・space_is_trigger・sticky/ヒントのキーの落とし方・候補のページとラベルの組み立て」で; evidence-capability-map.md § 変換キーを libsekka で判定するには、fcitx5 の `normalize()` 相当の大小・Shift の畳み方を libsekka が自分で定める必要がある; evidence-capability-map.md § TSF にあって fcitx5 に無い「処理せずに食うかだけ答える」問いと「キーの送り直し」に、HEAD の C ABI は応えられない; evidence-capability-map.md § プリエディットのカーソルは UTF-8 のバイト位置で返り、Windows 側で UTF-16 への読み替えが要る; evidence-codebase.md § Windows でも要るキー判断の一部が fcitx5-sekka 側にある; evidence-codebase.md § C++ 側の C ABI 宣言は手書きで、cbindgen 生成ヘッダは使われていない
- **Confidence**: high

### OnTestKeyDown への答え方

- **Decision**: libsekka に副作用の無い問い合わせ関数を足す（Mozc の `TestSendKey`・CorvusSKK の `_IsKeyEaten` の型）。答えは3値: 触らない／食べる／確定してから素通し。Test 段（`OnTestKeyDown`／`OnTestKeyUp`）はこれを呼び、「食べる」と「確定してから素通し」で pfEaten=TRUE を返す。本番段は既存の処理（足した入口）を呼び、確定文字列を edit session で書いた後、libsekka が転送を求めたキーは pfEaten=FALSE で返してアプリに処理させる。`capi.rs` の単体テストで、同じ状態に対して問い合わせの答えと本番の結果が一致することを、打鍵表の全キーと全状態で縛る。内部の純粋な述語（`would_forward_outside_registration`・`is_selecting_table_key`）を土台にし、D-12 の flush の前後で答えが変わらないことも縛る。
- **Runner-up**: Test 段で広めに TRUE を返し、本番段で libsekka の結果を返す。Test TRUE・本番 FALSE の扱いは TSF を自分で回すアプリの例でしか確かめられず（medium）、レガシーのアプリでキーが消える恐れがあるので主案にしなかった。Test 段で実処理して結果を取っておく案は、Test 段だけが呼ばれて本番段が来ない場合に状態がずれるので落ちた。
- **Evidence**: evidence-domain.md § 既存の IME は Test 段で「状態を変えない判定」を使う。libsekka の C ABI には副作用の無い判定関数が無い; evidence-domain.md § TSF のキーは前面キーシンクに Test 段と本番段の2回届き、本番段で pfEaten=FALSE ならアプリがそのキーを処理するのが文書化された流れ; evidence-capability-map.md § TSF にあって fcitx5 に無い「処理せずに食うかだけ答える」問いと「キーの送り直し」に、HEAD の C ABI は応えられない
- **Confidence**: medium — 本番段の pfEaten=FALSE がメモ帳・Edge・Notepad++ でアプリに届くことは wave 1 で確かめる

### キーを送り返せないことへの対応（SandS の Space など）

- **Decision**: その場の転送（確定して素通し）は本番段の pfEaten=FALSE で返す。後から起きる転送（SandS の Space を単独で離した時点の Space など、一度食べたキー）は、libsekka に足す設定（既定は off、fcitx5-sekka は使わない）を Windows で on にし、libsekka が転送の代わりに文字として確定キューに出す（sticky の `type_sticky_key` と同じ考え方）。TIP はそれを通常の確定として書く。SendInput の注入は使わない。
- **Runner-up**: Mozc の `VKBackBasedDeleter` のように SendInput で Space を注入し、自分に戻ったキーを状態機械で見分ける。UIPI で同じか低い整合性のアプリにしか届かず、阻まれても気づけない（管理者で動くアプリで黙って失う）うえ、戻ってきたキーを見分ける状態を TIP に持たせることになるので落ちた。テキストでない場所（Edge のページのスクロールなど）での Space タップが効かない差は受け入れる。
- **Evidence**: evidence-domain.md § 一度食べたキーを後からアプリへ渡す API は TSF に無く、Mozc は SendInput で注入して自分に戻るキーを状態機械で見分けている; evidence-capability-map.md § TSF にあって fcitx5 に無い「処理せずに食うかだけ答える」問いと「キーの送り直し」に、HEAD の C ABI は応えられない; evidence-domain.md § TSF のキーは前面キーシンクに Test 段と本番段の2回届き
- **Confidence**: medium — SandS・sticky の milestone の最初に、メモ帳と Edge で Space タップの結果が Linux と同じかを確かめる

### 32 ビットのアプリとストアアプリへの対応（基準 3 で確かめるアプリ）

- **Decision**: 32 ビット: TIP だけを `i686-pc-windows-msvc` でもビルドし、同じ CLSID・同じファイル名で Program Files (x86) に置いて別に登録する。libsekka とサーバは 64 ビットだけで、32 ビットの TIP も同じサーバにパイプでつなぐ（libsekka の i686 ビルドは要らない）。ストアアプリ: `GUID_TFCAT_TIPCAP_IMMERSIVESUPPORT` を登録し、TIP の DLL・マスター辞書は Program Files の下に置いて ACL を足さずに読ませる。TIP はファイルもレジストリも書かず読まない（設定も辞書もサーバ側）ので、パッケージごとの振り替えに当たらない。LPAC のアプリは対象外とする。基準 3 で確かめるアプリ: 32 ビットは Notepad++ 8.9.9.1 の 32-bit x86 版（タスクマネージャのプラットフォーム列で 32 ビットを記録）。ストアアプリは事前インストールの UWP のうち、仮想環境で Process Explorer の Integrity 列が AppContainer で、文字を自由に打てるものを1つ選ぶ（候補の順: 付箋〔Sticky Notes〕、フィードバック Hub の検索欄、Microsoft Store の検索欄）。Store 版のメモ帳と Edge は AppContainer でない見込みなので基準 3 の代わりにしない。CI では自前のテスト用ホストを `CreateAppContainerProfile` で AppContainer の中に起こして補う。
- **Runner-up**: libsekka ごと 32 ビットでもビルドし、32 ビットの TIP を自立させる（DLL だけの構成の帰結）。上の「プロセス構成」で落ちた構成で、加えて i686 の整列の注記と sled・memmap2 の 32 ビットでの未検証を抱えるので落ちた。SysWOW64 のメモ帳を 32 ビットの確認に使う案は、起動しても Store 版に置き換わる報告があるので落ちた。
- **Evidence**: evidence-pitfalls.md § 32 ビットのアプリには、同じファイル名・同じ CLSID の 32 ビット版 DLL を Program Files (x86) に置いて別に登録する必要があり、無いと黙って失敗する; evidence-pitfalls.md § 基準 3 の 32 ビットのアプリとして SysWOW64 のメモ帳は使えず、Notepad++ の 32 ビット版が公式に配られている; evidence-pitfalls.md § 基準 3 のストアアプリ（AppContainer）は、電卓は AppContainer だが文字入力の場が乏しく、Store 版のメモ帳と Edge は AppContainer ではない見込み; evidence-pitfalls.md § 自前のテスト用ホストを AppContainer の中で起動でき、ストアアプリの条件を CI でも試せる; evidence-pitfalls.md § AppContainer からの接続を許すには ALL APPLICATION PACKAGES を DACL に入れる。LPAC はそれでも足りない; evidence-domain.md § 32 ビットのアプリで使うには同じ CLSID・同じファイル名の 32 ビット DLL を別に登録する; evidence-domain.md § Edge（Chromium）では TSF はブラウザプロセスの UI スレッドで扱われ; evidence-similar.md § 32 ビット・ARM64 の扱いは「各アーキテクチャの TIP DLL を作り、サーバは 64 ビット1つ」か「全部を各アーキテクチャで作る」かに分かれる; evidence-stack.md § Rust の Windows ターゲット — x64 MSVC は Tier 1（host あり）、i686 MSVC は Tier 1（host なし、4 バイト整列の注記）、gnullvm は Tier 2
- **Confidence**: low — ストアアプリの具体名と、それが AppContainer で非 LPAC であることは 32 ビット・ストアアプリを扱う milestone の wave 1 で仮想環境で確かめて記録する

### libsekka への依存の張り方（モノレポと公開ミラー）

- **Decision**: `windows-sekka/` の Cargo.toml は `sekka` を公開 `YuSabo90002/libsekka` の版タグへの git 依存で書き、モノレポではサブツリーの外であるルートの `.cargo/config.toml` の `[patch."https://github.com/YuSabo90002/libsekka"]` で `libsekka/` の path に差し替える。公開ミラー `windows-sekka` は単独で公開タグの libsekka でビルドでき、モノレポでは常に手元の libsekka でビルドされる。公開の順は libsekka の版上げと公開が先、windows-sekka が後（fcitx5-sekka と同じ）。
- **Runner-up**: libsekka を crates.io に出して版で依存する。公開の経路（crates.io の名前・権限・版の運用）が1つ増え、モノレポでの path 差し替えは結局要るので落ちた。
- **Evidence**: evidence-stack.md § Cargo の `[patch]` は `.cargo/config.toml` にも書け、モノレポの根に置けば公開ミラーには出ない; evidence-stack.md § libsekka は crates.io に無く rlib を出しているので、(A) は path か git の依存で結ぶ; evidence-capability-map.md § 版上げ・リリースの仕組みは 2 つのサブツリーと Linux のパッケージに作り込まれており
- **Confidence**: medium — config の `[patch]` が効くことと、ミラーした木の単独ビルドは windows-sekka を最初に作る milestone の wave 1 で確かめる

### ビルドの場所と Windows の CI

- **Decision**: 正のビルドとテストは GitHub Actions の `windows-latest` で MSVC ターゲット（`x86_64-pc-windows-msvc`、32 ビットの TIP は `i686-pc-windows-msvc`、ともに Tier 1）で行い、`rust-toolchain.toml` の targets に両者を足す。ルート CI に Windows のジョブを足す: (1) libsekka を `windows-latest` で fmt・clippy・`build --release`・`test`（既存の libsekka ジョブの写し、x64）、(2) windows-sekka を fmt・clippy・build（x64 のサーバ・TIP・設定 exe、x86 の TIP）・test。既存の ubuntu／archlinux のジョブには触れない。手元の Linux では Windows の rust-std で `cargo check`／`clippy --target x86_64-pc-windows-msvc` を試せる範囲で使うが、合否は CI が正。インストーラも `windows-latest` で作る。
- **Runner-up**: windows-chewing-tsf のように Nix（`*-pc-windows-gnullvm`）で Linux からクロスビルドし、インストーラだけ Windows で作る。手元で DLL まで作れる利点はあるが、テストは Linux では走らず、gnullvm は Tier 2、Nix の式が増え、インストーラのためにどのみち Windows のジョブが要るので落ちた。
- **Evidence**: evidence-stack.md § Rust の Windows ターゲット — x64 MSVC は Tier 1（host あり）、i686 MSVC は Tier 1（host なし、4 バイト整列の注記）、gnullvm は Tier 2; evidence-stack.md § `windows-latest` は VS 2026・Rust 1.100.1・Inno Setup 6.7.1・WiX 3.14 を載せた Windows Server 2025 の像; evidence-stack.md § Linux（Nix）から gnullvm で TIP をクロスビルドし、MSI だけ windows-latest で作る前例がある; evidence-codebase.md § ビルド・CI・配布・公開の仕組みはすべて Linux 前提
- **Confidence**: high

### ユーザー辞書のロック待ちの Windows 対応

- **Decision**: libsekka の Windows 対応の最初の task で `is_lock_contention` を直す。Linux の条件（`could not acquire lock on` で始まり `WouldBlock` を含む）はそのまま残し、`#[cfg(windows)]` で ERROR_LOCK_VIOLATION（OS エラー 33）の Debug 表現（`Os { code: 33,`）も競合と見る。既存の回帰テスト（`open_waits_for_a_lock_that_another_handle_releases_soon`・`open_gives_up_after_the_wait_limit_when_the_lock_is_kept`・`is_lock_contention_recognises_only_a_held_lock`）は OS で分けずに Windows の CI で緑にする。`sekka-dict-tool.rs` のテスト用 `open_raw` も同じ判定を使う。サーバ構成では辞書を開くのはサーバだけだが、設定の保存時の開き直しやサーバの再起動・`sekka-dict-tool` との競合でこの待ちが効く。
- **Runner-up**: Windows ではテストを `cfg` で外す。機能が Windows で黙って効かないまま残るので落ちた（憲章 II の回帰テストの趣旨にも反する）。
- **Evidence**: evidence-pitfalls.md § libsekka のロック待ちの判定は Windows では効かず、既存の2つの回帰テストは Windows の CI で落ちる; evidence-capability-map.md § M019 で入ったユーザー辞書のロック待ちは、Windows では効かず、その単体テストは Windows の `cargo test` で落ちる見込み; evidence-domain.md § sled の Windows でのロック失敗は ERROR_LOCK_VIOLATION になり
- **Confidence**: medium — Debug 表現の字面は Windows の CI で確かめる（実行の記録はまだ無い）

### インストーラ

- **Decision**: Inno Setup で 64 ビットのインストーラ1つを作る（`ArchitecturesInstallIn64BitMode`）。x64 の TIP・サーバ・設定 exe・マスター辞書・`DICTIONARY` の告知を Program Files\Sekka に、x86 の TIP を Program Files (x86)\Sekka に置く（`%WINDIR%\IME` には置かない）。登録は TIP の `DllRegisterServer`（中で `RegisterProfile` とカテゴリの登録）を 64 ビットと 32 ビットの regsvr32 で呼び、利用者の入力方式への追加は `InstallLayoutOrTip` を利用者の権限で呼ぶ。サーバは HKLM の Run に登録し、インストールの最後に起動する。削除はサーバを止め、`DllUnregisterServer` と入力方式からの削除を呼び、使用中で消せないファイルは再起動時の削除にして再起動を求める。Inno Setup の版は CI で固定して記録する。
- **Runner-up**: WiX の MSI（windows-chewing-tsf の形）。Windows 標準のアンインストール・アップグレードに乗る利点はあるが、v7 は全コマンドで EULA の受け入れを強制し年収 1 万ドル超の組織にスポンサーを求め（公開ミラーを組む第三者に条件が及ぶ）、ランナーには v3 しか無い。Inno Setup はライセンス本文が無条件で、ランナーに入っており、日本語 IME（CorvusSKK）の前例がある。MSIX は TIP を配る公式の道・前例が無いので外した。
- **Evidence**: evidence-stack.md § WiX v7 は EULA の受け入れを全コマンドで強制し、年収 1 万ドル超の組織にスポンサーを求める。Inno Setup は無料で、商用利用者への購入は「要請」; evidence-stack.md § chewing は WiX の MSI で、x64 と x86 の DLL を両方入れ、登録 exe を deferred の CustomAction で呼ぶ; evidence-stack.md § MSIX で TSF の TIP を配る公式の道は見つからない; evidence-stack.md § Microsoft は IME の登録を `RegisterProfile` で行い、レジストリを直接書かないよう求める; evidence-similar.md § インストーラは Inno Setup・NSIS・WiX に分かれ、登録は regsvr32 か専用の登録 exe; evidence-pitfalls.md § 使用中の IME の DLL とマスター辞書はその場で上書きできず、更新・削除は再起動前提になりやすい; evidence-pitfalls.md § 32 ビットのアプリには、同じファイル名・同じ CLSID の 32 ビット版 DLL を Program Files (x86) に置いて別に登録する必要があり
- **Confidence**: medium

### 署名

- **Decision**: 最初の公開リリースは未署名で出し、README（日英）に SmartScreen の警告と回避の手順を書く。公開の後に SignPath Foundation の無料の OSS 署名を申し込み、通れば CI で署名する（ユーザーの裁定「1. (a)」、2026-12-08）。有償のコード署名証明書を買う案と、署名しない案は採らない。
- **Runner-up**: Microsoft の Artifact Signing（旧 Trusted Signing）。日本の個人は対象外（組織なら対象）なので、作者が組織として申し込まない限り使えず、選択肢から外した。
- **Evidence**: evidence-pitfalls.md § IME は署名が求められ、未署名だと SmartScreen の警告が出る。日本の個人は MS の Artifact Signing を使えず、無料の SignPath Foundation には「既に公開済み」の条件がある; evidence-stack.md § Microsoft は IME の登録を `RegisterProfile` で行い（現行の要件ページに署名の要件の記述が無い）; evidence-stack.md § Linux（Nix）から gnullvm で TIP をクロスビルドし、MSI だけ windows-latest で作る前例がある（chewing は SignPath で CI 署名）; evidence-pitfalls.md § Chromium（Edge）は Microsoft・Google の署名の無いモジュールを第三者とみなすが、登録済みの IME は今のところ読み込みを許している
- **Confidence**: medium — 未署名でも警告を越えれば入れられる（基準 1）ことは仮想環境で確かめる

### 自動テストの方法

- **Decision**: CI のゲートは4層。(1) libsekka の `cargo test` を Linux と `windows-latest` の両方で（足す C ABI 関数の単体テストは `capi.rs`、Test 段の問い合わせと本番の一致、キーの写像の表を含む）。(2) windows-sekka の単体テスト（パイプのメッセージの符号化、TIP の UTF-16 の換算、候補ウィンドウの並べ方）。(3) サーバの統合テスト: `windows-latest` で実のサーバを起こし、テストのクライアントがパイプで fcitx5-sekka の README の打鍵表と操作表を流して、プリエディット・確定・候補・ページ・ラベルが Linux の E2E と同じになることを確かめる（TSF を通さないので安定する）。ACL の確認として、同じクライアントを AppContainer の中で起こして接続できることも確かめる。(4) TSF を通すテスト: 自前のテスト用ホスト（`ITextStoreACP` を持つ小さな Win32 アプリ）が `ActivateProfile(TF_IPPMF_FORPROCESS)` で TIP を有効にし、`ITfKeystrokeMgr::KeyDown` で打鍵を流して composition と確定文字列を確かめる。(4) は wave 1 の spike で `windows-latest` での安定を確かめ、安定したときだけゲートに入れる（憲章 II の不安定なテストの禁止）。安定しなければ記録だけにして、仮想環境の手確認の手順書（メモ帳・Edge・Notepad++・ストアアプリ、基準 2・3）で補う。手確認の手順書は各 milestone の walkthrough として置く。
- **Runner-up**: メモ帳・Edge に SendInput で打つ E2E を CI で回す。前面のウィンドウと解除されたデスクトップが要り、ランナーの初回設定の画面が前面を奪う報告もあって不安定になりやすく、調べた既存の IME にも前例が無いので落ちた。
- **Evidence**: evidence-pitfalls.md § GitHub のホスト型 windows-latest のランナーは対話デスクトップを持ち、TSF のキー入力は SendInput を使わずテスト用ホストから流し込める; evidence-pitfalls.md § 自前のテスト用ホストを AppContainer の中で起動でき、ストアアプリの条件を CI でも試せる; evidence-stack.md § TSF を通すテストは、自前のテストホストが `ITfKeystrokeMgr::KeyDown` でキーを渡せば前面ウィンドウに頼らずに組める見込み; evidence-similar.md § CI と自動テストは、どの実装も TSF を通した E2E を持たず、エンジンや部品の単体テストにとどまる; evidence-codebase.md § 統合テスト（e2e）は fcitx5＋DBus 専用で、Windows では流用できない
- **Confidence**: medium — (3) は high、(4) は low で wave 1 の spike に回す

### 設定ファイルと設定のダイアログ（すぐ効くこと）

- **Decision**: 設定は `%APPDATA%\Sekka\config.json`（ユーザー辞書と同じフォルダ、UTF-8 の JSON、serde_json）に置く。項目は fcitx5-sekka の8つ（DictionaryPath・UserDictionaryPath・TriggerKey の集合・SandS・StickyShiftKey・HintKey・SelectionKeys・候補の配置）。キーは fcitx5 と同じ文字列の書き方（`Control+j` など）で書き、libsekka に足す読み取り関数で (keysym, modifiers) にする。設定を読むのはサーバだけで、TIP は設定を読まない（候補の配置などはサーバの応答で受け取る）。設定のダイアログは別の exe（Rust、`embed-resource` で `.rc` のダイアログリソースを埋め、`windows` crate の `DialogBoxParamW`）で、OK／適用で一時ファイル＋置き換えで保存し、パイプでサーバに「読み直し」を送る。サーバは全 context に既存の設定関数（`sekka_context_set_key_options` など）と足した関数で再適用する（fcitx5-sekka の `reloadConfig` と同じ型）。これで変換キーの変更が次の打鍵から効く（基準 4）。ダイアログの入口はスタートメニューのショートカット。キーの欄は「キーを押して設定」の捕捉を自前で作る。
- **Runner-up**: HKCU のレジストリ（windows-chewing-tsf の形）。パッケージ化されたアプリの中で書くと私的な写しができる問題があり、ユーザー辞書と別の場所に分かれるので落ちた。TOML は人が書きやすいが新しい依存になり、IME の文脈で JSON に勝る一次情報が無いので、既存の serde_json を使う JSON にした。CorvusSKK の「IME の OFF→ON で反映」は基準 4 の「すぐに効く」に足りないので落ちた。Tauri／WebView2 の GUI は8項目に対して依存が重いので落ちた。
- **Evidence**: evidence-stack.md § 設定の前例 — CorvusSKK は %APPDATA% の XML＋別 exe の Win32 ダイアログで IME の OFF→ON で反映、chewing は HKCU のレジストリ＋別 exe で; evidence-stack.md § 設定の項目は fcitx5-sekka で 8 つで、Win32 のダイアログリソースで足りる規模; evidence-stack.md § 設定ファイルの形式を IME の文脈で比べた一次情報は無い。libsekka の既存依存は serde/serde_json; evidence-domain.md § パッケージ化されたデスクトップアプリの中では、%APPDATA% への新しいファイルと HKCU への書き込みがパッケージごとの場所へ振り替えられうる; evidence-capability-map.md § 変換キーを libsekka で判定するには、fcitx5 の `normalize()` 相当の大小・Shift の畳み方を libsekka が自分で定める必要がある; evidence-capability-map.md § CHARTER の Full scope の 13 項目について、HEAD で既にある物と作る物
- **Confidence**: medium

### マスター辞書の生成・同梱・書き込み防止

- **Decision**: 生成は Linux で行う。windows-sekka のリリース CI に ubuntu のジョブを置き、公開 libsekka の版タグの `sekka-dict-tool` で、固定コミットと SHA256 の SKK-JISYO.L から `master-dict.db` を作り、成果物として Windows のジョブに渡してインストーラに同梱する（GPL-2.0-or-later の派生物としての `DICTIONARY` の告知も同梱）。固定値は `fcitx5-sekka/cmake/FetchSkkJisyo.cmake` が正で、windows-sekka には写しを置き、一致を `tools/tests/` の検査で縛る（`test_fetch_skkjisyo.py` に相当）。置き場所は Program Files\Sekka（一般ユーザーが書けない ACL で守り、AppContainer からも読める）。加えて libsekka の `ImmutableFileDict::open` で `#[cfg(windows)]` のときだけ共有モードから `FILE_SHARE_WRITE`・`FILE_SHARE_DELETE` を外して開く（std の安全な `OpenOptionsExt::share_mode`、`unsafe` も C ABI の変更も無い）。Linux の「書き込めたら拒否」は Windows に写さない。`sekka-dict-tool` の `#[cfg(unix)]`（0444 とそのテスト）は Linux の配布経路の守りとしてそのまま残す。
- **Runner-up**: Windows のランナーで `sekka-dict-tool` をビルドして生成する。Windows での rename・remove の振る舞いと生成物のバイト列の一致が未確認で、`#[cfg(unix)]` の守りも効かないので落ちた。Windows で `set_readonly(true)` を付ける案は、属性だけで利用者が外せ保護にならないので落ちた。
- **Evidence**: evidence-capability-map.md § マスター辞書のファイル形式はリトルエンディアン固定で、Linux で生成した `master-dict.db` をそのまま Windows に同梱できる見込み; evidence-capability-map.md § マスター辞書の書き込み防止は Linux では「0444＋書き込める辞書を拒否」で、Windows ではどちらも働かない; evidence-codebase.md § マスター辞書の安全策が Unix のパーミッションに依存している; evidence-stack.md § Microsoft は IME の登録を `RegisterProfile` で行い、レジストリを直接書かないよう求める。辞書は Program Files か Windows 配下なら app container から読める; evidence-domain.md § Microsoft は app container の中の IME に「辞書は Program Files か ACL」
- **Confidence**: medium — マップ中の辞書への書き込み・置き換えが共有モードで拒まれることは、辞書を扱う milestone で Windows の CI のテストで確かめる

### メモリと起動時間の測り方と上限

- **Decision**: 測り方: メモリは (1) サーバのプロセスの `GetProcessMemoryInfo` の `WorkingSetSize` と `PrivateUsage`（Sekka の本体、Linux の fcitx5 の増分に当たる）、(2) 自前のテスト用ホストで Sekka 有り／無しの `WorkingSetSize` と `PrivateUsage` の差（アプリ1つあたりの TIP の増分）を、フル辞書の定常状態（20語×3周の変換の後）で測り、Linux の `e2e/test_rss_budget.py` と同じく記録専用の行に出す。起動時間は、サーバが動いている前提でテスト用ホストの `ITfTextInputProcessor::Activate` から入力できる状態まで（パイプの接続を含む）と、サーバの起動から辞書を開き終わるまでを分けて `QueryPerformanceCounter` で測る。遅延は Ctrl-J の `KeyDown` から composition の更新までを 23 回測り、先頭 3 回を捨てて中央値と最大値が 100ms 未満かで判定する（Linux の `test_latency.py` と同じ）。合否は絶対値の代わりに Sekka 有り無しの差で取る（D-119 と同じ）。上限は Linux と同じ数値を対応する指標に当てる: サーバの Working Set とテスト用ホスト1つの TIP の増分の和が 45MB 以下、TIP の Activate から入力できるまで（サーバ起動済み）200ms 以下、遅延 100ms 未満。初回の実測の後に Linux と同じく5MB刻みで見直す（ユーザーの裁定「2. (a)」、2026-12-08）。
- **Runner-up**: Private Bytes だけで測る。辞書の mmap が Working Set に入り Private に入らないので、Linux の VmRSS（file-backed を含む）と対応しなくなるので落ちた。
- **Evidence**: evidence-pitfalls.md § Windows のメモリは Working Set と Private Bytes を分けて測り、辞書の mmap はプロセスごとの Working Set に数えられるが物理ページは共有される; evidence-pitfalls.md § Windows の起動時間は「各アプリで TIP が有効になるまで」になり、Linux の E2E の差分方式がそのまま参考になる; evidence-codebase.md § 統合テスト（e2e）は fcitx5＋DBus 専用で、Windows では流用できない
- **Confidence**: low — 測る仕組みは最初の一本道の後の milestone で作り、初回の実測で数値を見直す

### 憲章改訂の中身

- **Decision**: 憲章を MINOR で改訂する（6.2.0、新しいサブツリーと原則の拡張）。(1) 基本方針・プロジェクト構成・責務分離に第3のサブツリー `windows-sekka/`（Rust の TIP・辞書サーバ・設定 exe・インストーラ、公開ミラーあり）を足し、TSF の実装・候補ウィンドウの描画・Windows の OS の状態を集めること・Windows の設定は windows-sekka、判断（キーの写像の規則を含む）は libsekka と書く。`README.en.md` の例外を windows-sekka にも当てる。(2) 原則 I: Rust の規則を windows-sekka にも当てる。`unsafe` は windows-sekka の COM・Win32 の FFI 境界に限って許し、各ブロックに `// SAFETY:` を付ける。TIP の COM のメソッドはパニックを捕まえて失敗の HRESULT に変え、ホストのアプリを落とさない。libsekka の `#[cfg(windows)]` は安全な std の API に限る。(3) 原則 II: windows-sekka の単体テスト、サーバの統合テスト（パイプで打鍵表を流す）を Windows の統合テストとし、TSF を通すテストは安定したときだけゲートに入れる。メモ帳・Edge・32 ビット・ストアアプリは仮想環境の手確認の手順書で確かめる。(4) 原則 III: Windows には fcitx5 のテーマ機構が無いので、自前で描く候補ウィンドウを Microsoft の IME 要件（owned window・`ITfCandidateListUIElement`・DPI 非宣言・`EVENT_OBJECT_IME_*`）に従うことを条件に許す。Windows の設定は設定ファイルとダイアログで行う。エラーの伝え方の Windows 版を定める（Still unknown の結果で埋める）。(5) 原則 IV: 上の「メモリと起動時間の測り方と上限」の Windows の指標と、裁定「2. (a)」の数値（45MB・200ms・100ms）。(6) FFI 境界規約: 既存の関数の形を変えず足すだけ、を明文にする。(7) 品質ゲートの表に windows-sekka の列（fmt・clippy・`windows-latest` での build と test・サーバの統合テスト）と、libsekka の Windows の行を足す。(8) DOCS-AUDIT #1（`tools/` の説明に `bump_version.py`）と #3（ブランチ保護が無い間は CI を手順で守る旨）を同じ PR で直す。#4（`CLAUDE.md` の `tools/` 行）と `CLAUDE.md` の構成表への `windows-sekka/` の追加も同じ milestone で行う。
- **Runner-up**: windows-sekka 用に別の憲章を置く。最上位の文書が2つになり、libsekka の C ABI の規約や veto との食い違いを裁けなくなるので落ちた。
- **Evidence**: evidence-domain.md § 候補ウィンドウは「自前の Win32 ウィンドウ＋ITfCandidateListUIElement」が標準の形で; evidence-similar.md § 候補ウィンドウは全実装が自前の Win32 ポップアップで描き; evidence-pitfalls.md § libsekka の C ABI は全関数がパニックを捕まえているが、SEH 例外・別の std の混在・背景スレッドはホストのアプリごと落としうる; evidence-capability-map.md § CHARTER の Full scope の 13 項目について、HEAD で既にある物と作る物; evidence-codebase.md § 統合テスト（e2e）は fcitx5＋DBus 専用で、Windows では流用できない; evidence-codebase.md § ビルド・CI・配布・公開の仕組みはすべて Linux 前提
- **Confidence**: high

### 公開ミラー・版上げ・リリースの広げ方

- **Decision**: (1) `tools/mirror.sh` の case に `windows-sekka) remote=windows-sekka-public ;;` を1行足す。(2) `PUBLISHING.md` の表・公開の順序・`mirror/*` タグの push に windows-sekka を足し、初回公開（公開リポジトリの作成、`git remote add`、`git commit-tree HEAD:windows-sekka` の英語の initial commit、`pub/windows-sekka`・`mirror/windows-sekka`）は人の操作として手順に書く。(3) `tools/bump_version.py` に `windows-sekka [版] [--libsekka 版]` の枝を足し、自分の版（`windows-sekka/Cargo.toml`）と git 依存の libsekka のタグを書き換える。SONAME の規則は流用しない。(4) `tools/tests/test_public_workflows.py`・`test_readme_install.py` の `SUBTREES` は Linux の2つのままにし、windows-sekka 用の検査（`release.yml` の形、README のインストール節）を別に足す。`tools/tests/test_mirror.py` に windows-sekka の prefix の検査を足す。(5) `windows-sekka/.github/workflows/` に ci と release を置く。release は `v*` タグで check-version（タグと `Cargo.toml` の版の一致）→ ubuntu で辞書の生成 → `windows-latest` で x64／x86 のビルドとインストーラ → `softprops/action-gh-release@v3` で Release（インストーラと `SHA256SUMS`）。(6) ルート CI の Windows ジョブはモノレポの `[patch]` でビルドし、公開タグでの単独ビルドは公開側の ci が受け持つ。日英の README は windows-sekka/ に置き、`README.en.md` を同じ内容に保つ。
- **Runner-up**: windows-sekka を既存の `SUBTREES` に入れて同じ検査を通す。既存の検査は Cachix・nfpm の3イメージなど Linux 専用の形を見るので、合わない検査を外す分岐が既存のテストに入って Linux の守りを弱めるので落ちた。
- **Evidence**: evidence-capability-map.md § 公開ミラーに第3のサブツリーを足すには、`mirror.sh` の case に1行と、2つのサブツリーを列挙しているテスト・文書の更新が要る; evidence-capability-map.md § 版上げ・リリースの仕組みは 2 つのサブツリーと Linux のパッケージに作り込まれており、windows-sekka には新しい枝と新しいリリースの workflow が要る; evidence-capability-map.md § Windows の cargo-c の出力は `sekka.dll`（版を名前に含まない）で、`bump_version.py` の SONAME の書き換えは Windows には当たらない; evidence-stack.md § 公開ミラーとリリースの仕組みは 2 サブツリーに固定されており、3 つ目には決まった箇所の書き足しで広がる; evidence-capability-map.md § マスター辞書のファイル形式はリトルエンディアン固定で
- **Confidence**: high

### 候補ウィンドウのアクセシビリティ（UIA）

- **Decision**: Microsoft の要件のうち owned window・`EVENT_OBJECT_IME_SHOW`／`HIDE`／`CHANGE` は候補ウィンドウの受け入れ条件に入れ（範囲の変更なし）、ナレーター向けの UIA（`UIA_AutomationIdPropertyId` を `IME_Candidate_Window`、開閉と選択のイベント）は program の範囲外として記録する（ユーザーの裁定「3. (a)」、2026-12-08）。
- **Runner-up**: 何も届け出ない。`EVENT_OBJECT_IME_*` は Microsoft の要件で、候補ウィンドウの task の小さな追加で済むので落ちた。
- **Evidence**: evidence-domain.md § 候補ウィンドウには owned window・DPI 非宣言・タッチキーボード回避・light dismiss・UIA の決まりがある; evidence-similar.md § 候補ウィンドウは全実装が自前の Win32 ポップアップで描き、多くは ITfCandidateListUIElement も実装する
- **Confidence**: medium

## For the planner

<!-- The shape of the build. -->
- **Wave-1 blockers**: program の最初の milestone の wave 1 で、次の前提を実物で潰す（崩れたら該当の決定を作り直す）。(1) libsekka が `windows-latest` で fmt・clippy・`build --release`・`test` を通る（sled 0.34・memmap2 の Windows での動作は未実行。`is_lock_contention` の修正を同じ task に入れる）。(2) windows 0.62 系の Rust の TIP が仮想環境のメモ帳と Edge に読み込まれ、composition を開始・更新・確定できる。(3) メモ帳・Edge・AppContainer のテスト用ホストに読み込まれた TIP から、Medium のサーバへ SDDL 付きの名前付きパイプでつながる。AppContainer の TIP が起こした子のトークン（決定「辞書サーバの起動」、low）。(4) Test 段 TRUE・本番段 pfEaten=FALSE のキーがアプリに届き、確定の後の素通しの順序が保たれる（決定「OnTestKeyDown」、medium）。(5) Ctrl 付き・Alt だけのキーが前面のキーシンクに届き、決定「キーの読み替え」の規則で fcitx5-sekka と同じ keysym になる（low）。(6) ルートの `.cargo/config.toml` の `[patch]` が効き、ミラーした木が公開タグの libsekka で単独ビルドできる（medium）。(7) TSF を通すテスト用ホスト（`ITfKeystrokeMgr::KeyDown`）が `windows-latest` で安定して動くか（low、安定しなければゲートに入れない）。各 spike の結果は task の Log に残す。
- **Walking skeleton**: 最初の milestone が通す一本道は「憲章の改訂（6.2.0、windows-sekka の規約と Windows のゲート、DOCS-AUDIT #1・#3、`CLAUDE.md` の #4 と構成表）→ ルート CI に libsekka の Windows ジョブ（`is_lock_contention` の修正）→ libsekka に変換キーの判定込みの入口・Test 段の問い合わせ・キーの写像の関数を足す（`capi.rs` の単体テストで問い合わせと本番の一致を縛る。fcitx5-sekka はまだ乗り換えない）→ `windows-sekka/` に x64 のサーバ（libsekka を rlib でリンク、パイプ1本、SDDL）と x64 の TIP（キーの状態を集める・Test／本番の2段・composition・確定）→ 手で regsvr32 で登録（インストーラはまだ無い）→ 仮想環境のメモ帳と Edge で `Kanji` + Ctrl-J → 漢字、Enter で確定」。候補ウィンドウ・表示属性・設定・インストーラ・x86・辞書の同梱は含めない（辞書は手で置く）。CI にはサーバの統合テストで同じ打鍵列を置く。憲章の改訂は `windows-sekka/` の最初のコミットより前に landing させる（同じ milestone の先頭の task）。
- **Pitfalls → tasks**: (a) sled の排他ロック・背景スレッド → ユーザー辞書を開くのはサーバだけ、TIP は libsekka をリンクしない（サーバの task）。(b) libsekka の abort・SEH・mmap の読み取り失敗がホストを落とす → libsekka はサーバに閉じ込め、TIP の COM メソッドはパニックを捕まえて HRESULT にする（TIP の task、憲章改訂の (2)）。(c) サーバが応答しないとアプリの UI スレッドが止まる → パイプ呼び出しに時間切れ、切れたら素通しして知らせる（TIP の task）。(d) 32 ビットの DLL が無いと黙って失敗 → x86 の TIP を同じ CLSID・同じファイル名で Program Files (x86) に登録（32 ビットの task とインストーラの task）。(e) AppContainer・Low → パイプの SDDL に AC と Low のラベル、パイプ名は利用者ごと、TIP は Program Files の下、IMMERSIVESUPPORT の登録、LPAC は対象外（サーバと登録の task）。(f) パッケージ化されたアプリの振り替え → TIP はファイルもレジストリも書かない（TIP の task の受け入れ条件）。(g) 使用中の DLL・辞書は置き換えられない → インストーラはサーバを止めてから置き換え、残りは再起動時の削除、基準 1 の walkthrough に再起動を含める（インストーラの task）。(h) レジストリの直書きは禁止 → `RegisterProfile` とカテゴリで登録（登録の task）。(i) `ToUnicodeEx` がデッドキーの状態を乱す → wFlags の bit 2（キーの状態を集める task）。(j) VK の数値をそのまま keysym にすると矢印・Delete が記号に化ける → 写像の表の単体テストで 0x21〜0x2E を縛る（写像の task）。(k) プリエディットのカーソルは UTF-8 のバイト位置 → TIP で UTF-16 に換算（composition の task）。(l) 同期の edit session はキー処理の中だけ → ガイドの再描画は非同期 edit session、`RefCell` の借用を TSF の呼び返しをまたいで保たない（TIP の task）。(m) 候補ウィンドウの owned window・DPI 非宣言・UILess の pbShow → 候補ウィンドウの task の受け入れ条件。(n) 変換キーの判定を移すとき、`e2e/test_config_trigger_key.py` のちょうど一致の集合とぶつかる（LESSONS 010）→ 移設の milestone の define で例外を先に書き、書き換えてよいテストは打鍵の箇所から探して files に並べる（LESSONS 013）。(o) C ABI を足すたびに `fcitx5-sekka/src/sekka.h` の手書きの宣言の同期が要る → 乗り換えの task の files に入れる。(p) `sekka-dict-tool` の `#[cfg(unix)]` のテストは Windows では走らない → Windows の CI で「読み取り専用」を主張せず、共有モードのテストを別に足す（辞書の task）。(q) windows crate は版ごとに API が変わる → 0.62 系に固定、上げは独立した task。(r) Edge と Store 版のメモ帳は AppContainer でない見込み → 基準 3 は別のアプリで確かめる（32 ビット・ストアアプリの task）。(s) 公開ミラーの手順を足すときは、通る既存の経路を plan の前に一度通す（LESSONS 016）。(t) 全体の `cmp` で Verify を書かない（LESSONS 022）。
- **Milestone の依存（roadmapper 向け）**: 憲章の改訂 → `windows-sekka/` の全コミット。libsekka の Windows ジョブ → サーバ。変換キーの判定込みの入口・問い合わせ・写像の関数 → TIP のキー処理（walking skeleton に含む）。サーバとパイプ（AppContainer からの接続を含む）→ 学習・単語登録（Ctrl-R）と基準 3。ページとラベルの関数（B5・B6）→ 候補ウィンドウ → 選び直し・ヒントの絞り込みの表示。表示属性 → 単語登録の3つの表示（読み・プロンプト・組み立て中の語）。キーの離しの受け渡しと「転送を文字の確定に替える」設定 → SandS・sticky shift。設定ファイルとサーバの読み直し → 設定のダイアログ（基準 4）。辞書の生成と同梱 → インストーラ（基準 1）→ 署名と公開。libsekka の版上げと公開 → windows-sekka の公開ミラーとリリース（基準 5、git 依存が公開タグを指すため）。fcitx5-sekka の新しい入口への乗り換えは Windows の機能と独立に、判断の移設の milestone に置ける（Linux の E2E が守り）。選び直し・文字種の切り替え・取消・ヒントの判断は libsekka 済みなので、Windows では「キーが届き、表示が写る」ことの確認が主になる。
- **人の操作が要るもの**: 憲章改訂の PR の全員一致の承認、公開リポジトリ `windows-sekka` の作成と公開リモートの追加・初回の英語 initial commit、署名の申し込み（裁定しだい）、仮想環境への Notepad++ の導入と手確認。roadmap ではこれらを milestone の成功基準の walkthrough に置き、agent の task にしない。

## User rulings

<!-- NEEDS-USER items answered at the synthesis checkpoint. Verbatim-ish. -->
- 署名の方針（決定「署名」） → 「1. (a)」（2026-12-08）: 最初は未署名で出し README に警告の回避を書き、公開後に SignPath Foundation に申し込む
- Windows のメモリと起動時間の上限の数値（決定「メモリと起動時間の測り方と上限」、憲章 IV の改訂の中身） → 「2. (a)」（2026-12-08）: Linux と同じ数値（45MB・200ms・100ms）を対応する指標に当て、初回の実測の後に5MB刻みで見直す
- 候補ウィンドウの UIA を範囲に入れるか（決定「候補ウィンドウのアクセシビリティ（UIA）」） → 「3. (a)」（2026-12-08）: `EVENT_OBJECT_IME_*` までは受け入れ条件に入れ、ナレーター向けの UIA は範囲外

## Still unknown

<!-- Carried-forward gaps. Never let a question vanish between phases. -->
- sled 0.34・memmap2 が `windows-latest` で libsekka のテストを通るか、`is_lock_contention` の Windows の字面（未実行） — wave-1 spike
- 名前付きパイプと AC の ACL が Microsoft の「app container の規則の回避」に当たるとされて阻止されないか（文書は明言せず、5つの現役実装の慣行だけが根拠） — wave-1 spike で仮想環境の Defender・SmartScreen の反応を記録、以後は accept risk
- AppContainer の TIP が起こした子プロセスがコンテナを受け継ぐか（一次資料なし） — wave-1 spike
- Test 段 TRUE・本番段 FALSE のキーがレガシーのアプリ（Notepad++ など IMM32 互換の層）で届くか — wave-1 spike（32 ビットの milestone でも再確認）
- Ctrl・Alt 付きのキーが前面のキーシンクに届くか（WM_SYSKEYDOWN 系）と、Ctrl＋英字・AppContainer の中での `ToUnicodeEx` の結果 — wave-1 spike
- ルートの `.cargo/config.toml` の `[patch]` の差し替えと、ミラーした木の単独ビルド — wave-1 spike
- TSF を通すテスト用ホストがホスト型ランナーで安定して動くか — wave-1 spike（安定しなければゲートに入れない）
- 基準 3 のストアアプリの具体名（付箋などが AppContainer で非 LPAC か）と、Store 版のメモ帳の信頼レベル — 32 ビット・ストアアプリの milestone の wave 1 で仮想環境で確かめて記録
- Windows でのエラーの伝え方（憲章 III の「標準の通知メカニズム」の Windows 版。トースト・候補ウィンドウ内の表示・入力インジケータなど、一次資料なし） — 憲章改訂の task で方針を決め、walking skeleton の milestone で確かめる
- マップ中のマスター辞書への書き込み・置き換えが共有モードで拒まれるか、Windows での `std::fs::rename` の振る舞い — 辞書を扱う milestone の Windows の CI で確かめる。それまではインストール先の ACL で守る前提を受け入れる（accept risk）
- Linux で生成した `master-dict.db` が Windows でそのまま読めるか（形式はリトルエンディアン固定、未実行） — 辞書を扱う milestone で確かめる
- 未署名の TIP の DLL が Smart App Control の有効な環境で読み込まれるか — accept risk（README に書く、SignPath の署名が通れば解消）
- windows-sekka の初版の版番号 — 公開の milestone の define で作者に確かめる（program の決定ではなく、その milestone の define の問い）
- 憲章 IV の 5ms・1ms は Windows でも測らない（DOCS-AUDIT #2 の accept-drift を保つ） — accept risk
