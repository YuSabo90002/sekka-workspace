# Evidence — domain

<!-- Written by one researcher role. Consumed by the decider. -->

Dimension: domain
Questions assigned: TSF のテキストサービスの最小構成（composition・キーの受け取り・言語バーなど）と、参考になる既存の実装（CorvusSKK・PIME・MS のサンプルなど）。; 候補ウィンドウをどう描くか（Win32 の自前描画か、TSF の UI の仕組みか）。; Windows の仮想キーを libsekka の keysym に読み替える方法と、fcitx5-sekka から libsekka へ移す判断の範囲。; ユーザー辞書（sled、単一プロセスの排他ロック）を、各アプリのプロセスに読み込まれる TIP から、32 ビットとストアアプリを含めてどう共有するか（プロセス構成・プロセス間通信・AppContainer からの接続の許可）。; 32 ビットのアプリ、ストアアプリ（低い整合性レベル）で IME が動くための条件（32 ビット DLL・DLL の ACL など）と、基準 3 で確かめるアプリの選定。

<!-- 2026-12-08 調査。前回（2026-12-03、M014 時点）の evidence-domain.md は手がかりとしてだけ使い、以下の各 Finding は今回開き直した一次資料・ソース・HEAD 95da0ed で確かめた。前回との違いは各 Finding の Why it matters と Dead ends に書いた。 -->

## Finding: Windows 11 の IME は TSF のテキストサービス（アプリのプロセスに読み込まれる DLL）でなければならず、読み込まれた先の app container の制限をそのまま受ける

- **Claim**: Microsoft の IME 要件（updated_at 2026-10-02）は「IME は TSF で実装する。IMM32 で実装した IME はシステムが阻止する」「アプリの起動時に TSF は利用者が選んだ IME の DLL を読み込み、読み込まれた IME はアプリと同じ app container の制限を受ける」とし、Windows アプリかデスクトップアプリかで振る舞いを変えるなら `ITfThreadMgrEx::GetActiveFlags` の `TF_TMF_IMMERSIVEMODE` を見よ、とする。
- **Source**: https://learn.microsoft.com/en-us/windows/apps/develop/input/input-method-editor-requirements （"IME must be compatible with Windows apps" 節）
- **Confidence**: high
- **Why it matters here**: windows-sekka は TSF の DLL 一択で、libsekka もメモ帳・Edge・32 ビットのアプリ・ストアアプリそれぞれのプロセスの中で動く。辞書の読み書きと共有（問い4・5）の難しさは全部ここから来る。前回の結論と同じ。

## Finding: TSF のテキストサービスの最小構成は MS の SampleIME が1つの C++ サンプルで示し、CorvusSKK も同じ部品・同じカテゴリを持つ

- **Claim**: SampleIME の `CSampleIME` は `ITfTextInputProcessorEx`・`ITfThreadMgrEventSink`・`ITfTextEditSink`・`ITfKeyEventSink`・`ITfCompositionSink`・`ITfDisplayAttributeProvider`・`ITfActiveLanguageProfileNotifySink`・`ITfThreadFocusSink`・`ITfFunctionProvider`・`ITfFnGetPreferredTouchKeyboardLayout` を継承し、ファイルに KeyEventSink.cpp・StartComposition.cpp・EndComposition.cpp・DisplayAttributeProvider.cpp・LanguageBar.cpp・CandidateWindow.cpp・CandidateListUIPresenter.cpp・Register.cpp・Server.cpp を持つ。`Register.cpp` は GUID_TFCAT_TIP_KEYBOARD・DISPLAYATTRIBUTEPROVIDER・TIPCAP_UIELEMENTENABLED・TIPCAP_SECUREMODE・TIPCAP_COMLESS・TIPCAP_INPUTMODECOMPARTMENT・TIPCAP_IMMERSIVESUPPORT・TIPCAP_SYSTRAYSUPPORT の8つを登録する。CorvusSKK の `imcrvtip/Register.cpp` も同じ8つ（IMMERSIVESUPPORT と SYSTRAYSUPPORT は別配列）を登録し、`ITfInputProcessorProfileMgr::RegisterProfile` を呼ぶ。IME 要件は登録に `RegisterProfile` を使いレジストリへ直接書かないこと、すぐ使えるようにするなら `InstallLayoutOrTip` を `LangID:{CLSID}{Profile GUID}` 形式で呼ぶことを求める。
- **Source**: https://github.com/microsoft/Windows-classic-samples/tree/main/Samples/IME/cpp/SampleIME （`gh api` のファイル一覧）、https://raw.githubusercontent.com/microsoft/Windows-classic-samples/main/Samples/IME/cpp/SampleIME/SampleIME.h （継承リスト）、https://raw.githubusercontent.com/microsoft/Windows-classic-samples/main/Samples/IME/cpp/SampleIME/Register.cpp （18-25行）、https://raw.githubusercontent.com/nathancorvussolis/corvusskk/master/imcrvtip/Register.cpp （16-27・41行）、https://learn.microsoft.com/en-us/windows/apps/develop/input/input-method-editor-requirements （"IME installation" 節）
- **Confidence**: high
- **Why it matters here**: 問い1の部品表。fcitx5-sekka の `SekkaEngine`/`SekkaState`（キー → libsekka → プリエディット・確定・候補）に対応する TSF 側の部品がこの一覧になる。日本語なので LANGID は 0x0411。

## Finding: composition は StartComposition/EndComposition で扱い、文書の変更は edit session の中だけ。同期の edit session はキー処理の中でだけ確実に取れる

- **Claim**: テキストサービスは `ITfContextComposition::StartComposition` で composition を作り、返る `ITfComposition` を持って変更・`EndComposition` に使う。`ITfCompositionSink` は任意で、composition を作るなら表示属性も提供すべきとされる。`ITfContext::RequestEditSession` の `TF_ES_SYNC` は「キー処理のような文書化された場面」でだけ使うべきで、ほかでは `TF_E_SYNCHRONOUS` で失敗しうる。`TF_ES_ASYNCDONTCARE` は同期・非同期をマネージャに任せる。同期の読み書き要求は `ITfTextEditSink::OnEndEdit`・`ITfTextLayoutSink::OnLayoutChange`・`ITfStatusSink::OnStatusChange` の処理中は失敗する。アプリは `ITfContextOwnerCompositionServices::TerminateComposition` で composition を打ち切れる。
- **Source**: https://learn.microsoft.com/en-us/windows/win32/tsf/compositions 、https://learn.microsoft.com/en-us/windows/win32/api/msctf/nf-msctf-itfcontext-requesteditsession （dwFlags 表と Remarks）
- **Confidence**: high
- **Why it matters here**: fcitx5-sekka が `updatePreedit`/`commitString` で即座に写していたもの（`sekka_context_get_preedit`・`poll_output`）は、TSF ではキーシンクの中の同期 edit session での range の書き換えになる。ガイドのタイマー（`sekka_context_guide_remaining_ms`）のようにキー処理の外で描き直す経路は非同期 edit session になり、順序の扱いが要る。アプリ側の打ち切り（`ITfCompositionSink::OnCompositionTerminated`）は fcitx5 の `reset` に当たる入口。

## Finding: プリエディットの見た目は表示属性（GUID_PROP_ATTRIBUTE）で出し、描くのはアプリ

- **Claim**: 表示属性を出すには `ITfCategoryMgr::RegisterCategory` で GUID_TFCAT_DISPLAYATTRIBUTEPROVIDER に登録し、`ITfDisplayAttributeProvider`・`IEnumTfDisplayAttributeInfo`・属性ごとの `ITfDisplayAttributeInfo` を実装し、読み書きの edit session の中で `ITfContext::GetProperty(GUID_PROP_ATTRIBUTE)` に `ITfCategoryMgr::RegisterGUID` で得た TfGuidAtom（VT_I4）を `ITfProperty::SetValue` で範囲へ付ける。属性は `TF_DISPLAYATTRIBUTE`（文字色・背景色・下線の種類・色・太さ）。
- **Source**: https://learn.microsoft.com/en-us/windows/win32/tsf/providing-display-attributes
- **Confidence**: high
- **Why it matters here**: Sekka のプリエディット（入力中・選び直し中・単語登録の段）を見分けるには少なくとも「入力中」「変換対象」の2種の属性が要る。見た目はアプリ依存になる。

## Finding: TSF のキーは前面キーシンクに Test 段と本番段の2回届き、本番段で pfEaten=FALSE ならアプリがそのキーを処理するのが文書化された流れ

- **Claim**: 前面（fForeground=TRUE）のキーシンクは全キーを受ける。`OnTestKeyDown` の pfEaten は「処理するであろうか」（would be handled）を返す。`ITfKeystrokeMgr::KeyDown` の文書の例では、アプリは `TestKeyDown` が S_OK かつ eaten、続く `KeyDown` も S_OK かつ eaten のときだけキーを捨て、それ以外は自分で処理する。`KeyDown` の pfEaten は「FALSE ならイベントはアプリへ渡されるべき」とされ、管理器が処理しなければテキストサービスの `OnKeyDown` を呼ぶ。
- **Source**: https://learn.microsoft.com/en-us/windows/win32/api/msctf/nf-msctf-itfkeystrokemgr-advisekeyeventsink （Remarks）、https://learn.microsoft.com/en-us/windows/win32/api/msctf/nf-msctf-itfkeyeventsink-ontestkeydown 、https://learn.microsoft.com/en-us/windows/win32/api/msctf/nf-msctf-itfkeystrokemgr-keydown （Remarks のコード例）
- **Confidence**: medium
- **Why it matters here**: 前回は「Test 段 TRUE・本番段 FALSE の挙動は文書に無い」として Dead end にしたが、今回 `ITfKeystrokeMgr::KeyDown` の例で「本番段 FALSE ならアプリが処理する」流れを確認できた（ただしこれは TSF を自分で回すアプリの例で、レガシーアプリでの挙動は実機確認が要るので medium）。Test 段で広めに TRUE を返し、本番段で libsekka の consumed を返す設計が成り立つ根拠になる。

## Finding: 既存の IME は Test 段で「状態を変えない判定」を使う。libsekka の C ABI には副作用の無い判定関数が無い

- **Claim**: CorvusSKK は `OnTestKeyDown`・`OnKeyDown` の両方で同じ判定関数 `_IsKeyEaten` を呼び、`OnKeyDown` で食べたときだけ `_InvokeKeyHandler` で実処理する（`OnKeyUp` も `_IsKeyEaten` を返すだけ）。Mozc は Test 段（`OnTestKey` → `KeyEventHandler::ImeProcessKey`）でサーバーに `TestSendKeyWithContext`（試しの問い合わせ）を送り、得た出力を `last_output` に取っておき、本番段（`SendKeyWithContext`）と使い分ける。HEAD 95da0ed の `libsekka/src/capi.rs` の `extern "C" fn` は 33 個で、`sekka_context_process_key_event(ctx, keysym, modifiers, is_release)` は状態を変えたうえで consumed を返し、状態を変えない問い合わせの関数は無い。
- **Source**: https://raw.githubusercontent.com/nathancorvussolis/corvusskk/master/imcrvtip/KeyEventSink.cpp （12・136-206行）、https://raw.githubusercontent.com/google/mozc/master/src/win32/tip/tip_keyevent_handler.cc （`OnTestKey` 156-275行、473-499行）、https://raw.githubusercontent.com/google/mozc/master/src/win32/base/keyevent_handler.cc （838行 `TestSendKeyWithContext`、928行 `SendKeyWithContext`）、リポジトリ `libsekka/src/capi.rs:1119-1124`（`grep -c 'extern "C" fn'` = 33）
- **Confidence**: high
- **Why it matters here**: 問い3の「libsekka へ移す判断」の具体的な候補。選択肢は (a) 状態を変えない `would_consume` 相当を C ABI に足す（Mozc 型）、(b) Test 段は広めに TRUE、本番段で libsekka の結果を返す（前 Finding の流れに頼る）、(c) Test 段で実処理して結果を取っておく。前回は Mozc の `SEND_KEY_TO_APPLICATION` を Test 段の判断の例として挙げたが、今回読み直すとそれは VK_BACK 注入（deleter）専用の分岐で、Test 段の一般の判断は `TestSendKey` だった（訂正）。

## Finding: 一度食べたキーを後からアプリへ渡す API は TSF に無く、Mozc は SendInput で注入して自分に戻るキーを状態機械で見分けている

- **Claim**: `ITfKeystrokeMgr` のメソッドは AdviseKeyEventSink・KeyDown/KeyUp・TestKeyDown/TestKeyUp・PreserveKey・SimulatePreservedKey などで、`KeyDown` は「キーストローク管理器（＝テキストサービス）へ渡す」ものでアプリへ送り直すものではない。Mozc の `VKBackBasedDeleter` は `SendInput` で VK_BACK の押下・離しを注入し、`WAIT_VK_BACK_TESTDOWN` などの状態で Test/本番のどの段に戻ってきたかを見分ける。`SendInput` は UIPI を受け、同じか低い整合性レベルのアプリにしか注入できず、UIPI で阻まれても戻り値・GetLastError で分からない。fcitx5-sekka は `sekka_context_take_forward_key` が立つと `ic_.forwardKey(...)` で同じキー（SandS の単独 Space は離した時点で Space の押下と離し）を送る。
- **Source**: https://learn.microsoft.com/en-us/windows/win32/api/msctf/nn-msctf-itfkeystrokemgr 、https://learn.microsoft.com/en-us/windows/win32/api/msctf/nf-msctf-itfkeystrokemgr-keydown 、https://raw.githubusercontent.com/google/mozc/master/src/win32/base/deleter.h （47-56・60-115行）、https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-sendinput （Return value・Remarks）、リポジトリ `fcitx5-sekka/src/sekka.cpp:198-209`
- **Confidence**: medium
- **Why it matters here**: libsekka の forward_key（「このキーはアプリへ」）は TSF では、その場なら本番段で pfEaten=FALSE、後からなら（SandS の Space を離した時点）文字としてコミットするか SendInput で注入するかになる。注入は自分のキーシンクへ戻ってくるので二重処理を防ぐ仕組みが要る。どちらにするかは Windows 側の設計判断。

## Finding: 仮想キーは配列に依存しない「目的」で、印字できる文字は ToUnicodeEx で得る。OEM キーは配列で変わる

- **Claim**: VK の表では 'A'-'Z' が 0x41-0x5A、'0'-'9' が 0x30-0x39、VK_OEM_1・2・3・4〜8・102 は「キーボードで変わりうる」と明記される。IME 用に VK_CONVERT 0x1C・VK_NONCONVERT 0x1D・VK_PROCESSKEY 0xE5・VK_PACKET 0xE7 がある。`ToUnicodeEx` はキー状態のうち CapsLock のトグルだけを見、負の戻り値はデッドキー、変換の際にカーネルのキーボードバッファの状態を変えるが、wFlags の bit 2 で状態を変えない（Windows 10 1607 以降）。SendInput の Unicode 入力（タッチキーボードなど）は wParam が VK_PACKET で届き、IME 要件は `GetKeyboardState` → `ToUnicode(VK_PACKET, ...)` で文字を取り出す手順を示す。Mozc も VK_PACKET のときだけ `ToUnicode` を呼ぶ。
- **Source**: https://learn.microsoft.com/en-us/windows/win32/inputdev/virtual-key-codes 、https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-tounicodeex 、https://learn.microsoft.com/en-us/windows/apps/develop/input/input-method-editor-requirements （"Touch-optimized layout" 節）、https://raw.githubusercontent.com/google/mozc/master/src/win32/tip/tip_keyevent_handler.cc （74-104行）
- **Confidence**: high
- **Why it matters here**: 日本語 106/109 配列と US 配列で `;` `:` `@` などの VK_OEM_* が違っても、文字で写せば差を吸収できる。キーシンクの中で `ToUnicodeEx` を呼ぶならデッドキー状態を乱さないよう bit 2 を立てる選択肢がある。タッチキーボードのページ送り（U+F003/U+F004）も VK_PACKET で届く。

## Finding: libsekka が受ける keysym は「印字できる ASCII＝Unicode と同値」と「0xFFxx の小さな集合」で、VK からの表で写せる

- **Claim**: X11 の keysymdef.h では Latin-1 の keysym は Unicode U+0020..U+00FF と同じ値（`XK_space 0x0020`・`XK_a 0x0061`・`XK_backslash 0x005c`・`XK_yen 0x00a5`）で、`XK_BackSpace 0xff08`・`XK_Tab 0xff09`・`XK_Return 0xff0d`・`XK_Escape 0xff1b`・`XK_Left 0xff51`・`XK_KP_Enter 0xff8d`・`XK_Shift_L 0xffe1`・`XK_Control_L 0xffe3`・`XK_Alt_L 0xffe9`・`XK_Super_L 0xffeb`・`XK_Delete 0xffff`、日本語キーの `XK_Muhenkan 0xff22`・`XK_Henkan_Mode 0xff23`・`XK_Zenkaku_Hankaku 0xff2a` を持つ。libsekka の修飾ビットは `MOD_CTRL 0x4`・`MOD_ALT 0x8`・`MOD_SUPER 0x40`（Shift は 0x1）で fcitx5 の KeyState と同値。
- **Source**: https://gitlab.freedesktop.org/xorg/proto/xorgproto/-/raw/master/include/X11/keysymdef.h （71・200-209・224-249・285・394-405・623-730行）、リポジトリ `libsekka/src/capi.rs:40-44`
- **Confidence**: high
- **Why it matters here**: 写像は「印字できる文字は ToUnicodeEx の結果をそのまま keysym」「非印字は VK → keysym の固定表（BackSpace・Tab・Return・Escape・矢印・Home/End・Delete・テンキー・修飾キー、変換／無変換を使うならそれも）」「修飾は GetKeyboardState の VK_SHIFT/CONTROL/MENU/LWIN・RWIN をビットに」で組める。この表を libsekka に置けば（C ABI に関数を足す形）Windows 側に判断を複製しない。前回と同じ結論を今回の keysymdef.h で確かめ直した。

## Finding: Ctrl 付きの英字キーは配列表の Ctrl 列に文字が無く、英字は VK（0x41-0x5A）から得るのが確実（推定）

- **Claim**: Microsoft の US 101 配列の表（Windows Embedded CE 6.0）では英字キー（A・J など）の CTRL 列は空で、制御文字は `[`→0x1B などの記号キーにだけ割り当てられている。`ToUnicodeEx` の文書は Ctrl 付きの結果に触れていない。CorvusSKK は文字（`_GetCh`）とは別に VK から機能（`_GetSf`）を引く。fcitx5-sekka は Ctrl/Super 付きでは正規化した（大文字の）keysym、Alt だけのときは配列変換後の `rawKey().sym()` を渡す（D-185/D-186）。
- **Source**: https://learn.microsoft.com/en-us/previous-versions/windows/embedded/ee483413(v=winembedded.60) （配列表）、https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-tounicodeex 、https://raw.githubusercontent.com/nathancorvussolis/corvusskk/master/imcrvtip/KeyEventSink.cpp （38-39行 `_GetCh`・`_GetSf`）、リポジトリ `fcitx5-sekka/src/sekka.cpp:96-126`
- **Confidence**: low
- **Why it matters here**: Ctrl-J・Ctrl-G・Ctrl-U などを libsekka の `ctrl_letter` に正しく渡すには、Ctrl/Super が押されているときは VK 0x41-0x5A から英字 keysym を作る規則が要る（CE の表は古い資料で、デスクトップの ToUnicode が Ctrl+英字で何を返すかは VM で確かめる必要がある）。Alt 付きのキー（WM_SYSKEYDOWN 系）が前面キーシンクに届くかも文書で確認できなかった（Dead ends）。

## Finding: 言語バーは無く、Windows 8 以降は入力インジケータに IME のブランドアイコンとモードアイコン1つが出る

- **Claim**: IME 要件は「IME のアイコンを置く言語バーは無い。システムトレイの入力インジケータが IME のブランドアイコンと、よく使うモード切り替えのためのモードアイコン1つを出す」「互換でない IME はブランドアイコンとモードアイコンが出ず、言語の略号が出る」「モードアイコンは GUID_LBI_INPUTMODE で渡す」「アイコンは単体の .ico でなく DLL/EXE に置く」とし、互換の宣言は GUID_TFCAT_TIPCAP_IMMERSIVESUPPORT の登録とする。
- **Source**: https://learn.microsoft.com/en-us/windows/apps/develop/input/input-method-editor-requirements （"IME must be compatible with the system tray"・"IME mode icon"・"Declaring compatibility" 節）
- **Confidence**: high
- **Why it matters here**: Sekka はモードレスなのでモードアイコンは必須ではない（`modeless-concept-first`）。設定ダイアログを開く入口を GUID_LBI_INPUTMODE の項目に置くかスタートメニューに置くかの判断材料。

## Finding: 候補ウィンドウは「自前の Win32 ウィンドウ＋ITfCandidateListUIElement」が標準の形で、UILess のアプリでは描かずにアプリへ渡す

- **Claim**: UIElement に対応する TIP は GUID_TFCAT_TIPCAP_UIELEMENTENABLED に属し、UI を出す前に `ITfUIElementMgr::BeginUIElement` を呼ばねばならない。アプリが pbShow=FALSE を返したら TIP は自分の UI を出さず `UpdateUIElement` を呼び、アプリが `ITfCandidateListUIElement` から候補を読んで描く。UILess のスレッドでは `ITfTextInputProcessorEx` を実装しない TIP は有効にならない。候補一覧の UIElement は「選択が次のページへ移るときスクロールでなくページ送り」で振る舞うべきとされ、`GetSelection` は選択なしで S_FALSE を返す。SampleIME は `CandidateListUIPresenter`・`CandidateWindow`・`BaseWindow` を、CorvusSKK は `CCandidateWindow : ITfCandidateListUIElementBehavior` と `CreateWindowExW(WS_EX_TOOLWINDOW | WS_EX_TOPMOST | WS_EX_NOACTIVATE, ...)`・`_BeginUIElement`（bShow を見る）を持つ。Windows の検索欄では互換 IME は UILess に置かれ、`ITfFnSearchCandidateProvider`・`ITfIntegratableCandidateListUIElement` を実装した IME の候補を Windows が描く。
- **Source**: https://learn.microsoft.com/en-us/windows/win32/tsf/uiless-mode-overview 、https://learn.microsoft.com/en-us/windows/apps/develop/input/input-method-editor-requirements （"IME search integration" 節）、SampleIME のファイル一覧（`gh api repos/microsoft/Windows-classic-samples/contents/Samples/IME/cpp/SampleIME`）、https://raw.githubusercontent.com/nathancorvussolis/corvusskk/master/imcrvtip/CandidateWindow.h （7・21-46行）、https://raw.githubusercontent.com/nathancorvussolis/corvusskk/master/imcrvtip/CandidateWindow.cpp （19・245-247行）
- **Confidence**: high
- **Why it matters here**: 問い2の答えは二者択一ではなく「自前で描き、UIElement で包む」。TSF は TIP の候補ウィンドウを描く部品を持たない。ページ送りの決まりは libsekka のページ開始 `(index/len)*len` と相性がよい。憲章 III の「fcitx5 のテーマ機構を迂回しない」は Windows に当てはまらないので、CHARTER の「自前で描く候補ウィンドウの扱い」の憲章改訂が要る。

## Finding: 候補ウィンドウには owned window・DPI 非宣言・タッチキーボード回避・light dismiss・UIA の決まりがある

- **Claim**: 候補 UI は `ITfContextView::GetWnd`（失敗や NULL なら `GetFocus`）の窓を owner にした owned window にする。常時表示・全画面・窓の重なりは避ける。IME は DPI awareness を自分で宣言せずアプリのプロセスの DPI に合わせる。タッチキーボードの下に描かないよう InputPane の位置を見る。表示・非表示・移動で `EVENT_OBJECT_IME_SHOW`/`HIDE`/`CHANGE` を `NotifyWinEvent` で出す。ナレーター対応では候補一覧の `UIA_AutomationIdPropertyId` を "IME_Candidate_Window" にし、開閉で `UIA_MenuOpenedEventId`/`UIA_MenuClosedEventId`、選択の変化で `UIA_SelectionItem_ElementSelectedEventId` を出す。
- **Source**: https://learn.microsoft.com/en-us/windows/apps/develop/input/input-method-editor-requirements （"Owned window"・"light dismiss"・"DPI scaling"・"IME and touch keyboard"・"IME accessibility" 節）
- **Confidence**: high
- **Why it matters here**: 自前の候補ウィンドウ（ページ送り・ラベル付き）の受け入れ条件の材料。UIA まで program の範囲に入れるかは decide・define の判断。

## Finding: 32 ビットのアプリで使うには同じ CLSID・同じファイル名の 32 ビット DLL を別に登録する。片方だけだと黙って読み込みに失敗する

- **Claim**: DLL は 32/64 ビット専用で WOW64 はこの制限を緩めない。テキストサービスの 32 ビット版と 64 ビット版は同じ CLSID で別々に COM 登録し（32 ビット側は `HKCR\Wow6432Node\CLSID` へリダイレクト）、32 ビットの DLL と関連バイナリは Program Files (x86) の下、64 ビットは Program Files の下に置き、%WINDIR%\IME には置かない。64 ビットのアプリが 32 ビットのテキストサービスを読むと警告なしに失敗する。Windows Installer を使わないなら 64 ビットのインストーラを強く推奨。64 ビット Windows では 32 ビットと 64 ビットの ctfmon.exe が同時に動き、「両方のテキストサービスが同時に使われうるので、共有物へのアクセスの調整はテキストサービスの責任」とされる。CorvusSKK の README は 64 ビット Windows で System32\IME\IMCRVSKK と SysWOW64\IME\IMCRVSKK に置く（Microsoft の推奨と食い違う）。
- **Source**: https://learn.microsoft.com/en-us/windows/win32/tsf/64-bit-platform-considerations （"Side-by-Side Installation of 64-Bit and 32-Bit Text Services"・"Installation Directory Requirements"・"Dual Ctfmon.exe" 節）、https://raw.githubusercontent.com/nathancorvussolis/corvusskk/master/README.md （28-40行）
- **Confidence**: high
- **Why it matters here**: 基準 3 の 32 ビットのアプリには libsekka を i686 でもビルドした 32 ビット DLL が要る。「共有物の調整は TIP の責任」は、32 ビットと 64 ビットのプロセスが同じユーザー辞書を同時に開くこと（問い4）を Microsoft 自身が想定していることを示す。

## Finding: Microsoft は app container の中の IME に「辞書は Program Files か ACL」「プロセス間の共有は web サービス」を求め、app container の規則を回避する IME はマルウェア扱いされうるとする

- **Claim**: IME 要件の "IME must work in app container" 節は、読み取り専用の辞書は Program Files か Windows ディレクトリに置けば app container から読める、それ以外なら ACL を明示的に変えよ、ネット更新は別のデスクトッププロセスで行え、とする。さらに「異なる app container のアプリ間で利用者の入力の好みを共有するには web サービスを使え」と書き、「app container のセキュリティ規則を回避しようとすると IME はマルウェアとして扱われ阻止されうる」と警告する。
- **Source**: https://learn.microsoft.com/en-us/windows/apps/develop/input/input-method-editor-requirements （"IME must work in app container" 節の "Dictionary Files"・"Internet Updating"・"Sharing information between processes" と Important）
- **Confidence**: high
- **Why it matters here**: 問い4の前提。マスター辞書は Program Files 下に同梱すれば読める。学習・単語登録の共有について Microsoft の文書が示す方法は web サービスで、次の Finding の名前付きパイプ方式は文書にない既存実装の慣行。名前付きパイプが「回避」に当たるかを Microsoft は明言していない（今回新たに確認した論点。前回はこの2文を拾っていなかった）。

## Finding: AppContainer は低い整合性レベルで動き、DACL はユーザーと AppContainer の両方の許可の積になる。ALL APPLICATION PACKAGES は全 AppContainer への許可で、LPAC はそれから外れる

- **Claim**: AppContainer は Low の整合性レベルで動き、資源の必須ラベルが Medium 以下で DACL が Package SID か Capability SID で許可していれば読み書きできる。許可はユーザー／グループの SID と AppContainer の SID の両方の許可の積になる。Less Privileged AppContainer（LPAC）は `PROCESS_CREATION_ALL_APPLICATION_PACKAGES_OPT_OUT` で作られ、通常の AppContainer が持つ資源（レジストリ・COM など）にも capability が要る。Mandatory Integrity Control では、ラベルの無いオブジェクトは Medium として扱われ、既定の方針 NO_WRITE_UP により Low のプロセスは DACL が許しても Medium のオブジェクトに書けない。
- **Source**: https://learn.microsoft.com/en-us/windows/win32/secauthz/implementing-an-appcontainer （"AppContainer overview"・LPAC の起動例）、https://learn.microsoft.com/en-us/windows/win32/secauthz/mandatory-integrity-control （本文と "Mandatory Policy" 節）
- **Confidence**: high
- **Why it matters here**: TIP の中の libsekka が %APPDATA% のユーザー辞書（ラベル無し＝Medium、DACL はユーザーだけ）を開くと、ストアアプリでも低い整合性のプロセスでも書けない。プロセス間通信の口（パイプ）にも「AC への許可」と「Low のラベル」の両方が要る理由がここにある。LPAC のアプリは AC 許可でも届かない。

## Finding: CorvusSKK・Mozc・PIME の3つが、ユーザー権限の別プロセスが「AC に許可・Low ラベル付き」の名前付きパイプを持ち、TIP がそこへ接続する同じ構成を取る

- **Claim**: CorvusSKK の辞書管理プロセス imcrvmgr.exe は `\\.\pipe\` 直下のパイプとミューテックスに SDDL `D:(A;;GA;;;AC)(A;;GA;;;RC)(A;;GA;;;SY)(A;;GA;;;BA)(A;;GA;;;ユーザー SID)S:(ML;;NW;;;LW)` を付け、TIP は検索のたびに `WaitNamedPipeW`・`CreateFileW(..., SECURITY_SQOS_PRESENT | SECURITY_EFFECTIVE_ONLY | SECURITY_IDENTIFICATION)` で接続し、メッセージモードで要求を送る。README は imcrvmgr.exe を「ログオンユーザー権限で動作している辞書管理プロセス」とし、ストアアプリ・Edge・Adobe Reader で使うには設定ファイル config.xml にアクセス許可（`(A;;FR;;;AC)`）が要るとする。Mozc の `WinSandbox::GetSDDL(kSharablePipe)` は AC・ユーザー SID などに GA を与え SACL に `NO_EXECUTE_UP` の Low ラベルを付け、`CreateNamedPipe` に渡す。PIME の Rust 製 PIMELauncher（`PIMELauncher/src/acl.rs`）は `D:(D;;GA;;;NU)(A;;GA;;;SY)(A;;GA;;;BA)(A;;GA;;;AC)(A;;GA;;;ユーザー SID)S:(ML;;NWNR;;;LW)` をパイプに付ける。Microsoft の named object の文書は「Win32 アプリが作ったオブジェクトは名前の修飾は要らないが、作るときにアクセスを許可しておく必要がある」とする。
- **Source**: https://raw.githubusercontent.com/nathancorvussolis/corvusskk/master/imcrvmgr/ConfigMgr.cpp （184-212行）、https://raw.githubusercontent.com/nathancorvussolis/corvusskk/master/imcrvtip/KeyHandlerDictionary.cpp （5-26行）、https://raw.githubusercontent.com/nathancorvussolis/corvusskk/master/imcrvcnf/ConfigCnf.cpp （60-73行）、https://raw.githubusercontent.com/nathancorvussolis/corvusskk/master/README.md （55-70・161行）、https://raw.githubusercontent.com/google/mozc/master/src/base/win32/win_sandbox.cc （197-237行）、https://raw.githubusercontent.com/google/mozc/master/src/ipc/win32_ipc.cc （458-484行）、https://raw.githubusercontent.com/EasyIME/PIME/master/PIMELauncher/src/acl.rs （25-110行）、https://learn.microsoft.com/en-us/windows/apps/develop/communication/sharing-named-objects （"Opening named objects" の Note）
- **Confidence**: high
- **Why it matters here**: 問い4の最有力の材料。sled の単一プロセスの排他ロックを保ったまま、64/32 ビット・ストアアプリ・低い整合性の全 TIP から1つのユーザー辞書を共有するには「ユーザー辞書（と学習）を持つ Medium のブローカープロセス＋AC 許可と Low ラベル付きの名前付きパイプ」が既存3実装の共通解。PIME はブローカー側を Rust（windows crate）で書いている。libsekka の辞書の層を「プロセス内の sled」と「パイプ越しの要求」に分けられるか（C ABI を足すだけで済むか）が設計の焦点になる。前回は CorvusSKK だけだったが、今回 Mozc と PIME でも同じ形を確認した。

## Finding: パッケージ化されたデスクトップアプリの中では、%APPDATA% への新しいファイルと HKCU への書き込みがパッケージごとの場所へ振り替えられうる

- **Claim**: 仮想化される packaged desktop app では、Windows 10 1903 以降、AppData（Local・Roaming など）の下に新しく作るファイルとフォルダはユーザー・パッケージごとの私的な場所へ書かれ（実の AppData に見えるよう合成される）、既存ファイルの変更は実の場所で許される。HKCU への書き込みはすべてパッケージごとの場所へ copy-on-write される。パッケージ化されたアプリの信頼レベルは full trust（Medium）か AppContainer の2つで、UWP は常に AppContainer。
- **Source**: https://learn.microsoft.com/en-us/windows/msix/desktop/desktop-to-uwp-behind-the-scenes （"AppData operations on Windows 10, version 1903 and later" 節・"Common file system operations" 表・"Registry" 節）、https://learn.microsoft.com/windows/msix/msix-containerization-overview （"Two trust levels"・"Virtualization scope"）
- **Confidence**: medium
- **Why it matters here**: 仮想化はプロセス単位なので、TIP がパッケージ化されたアプリ（Windows 11 のメモ帳がそうか、full trust か AppContainer かは今回一次資料で確かめられなかった）の中で sled のファイル（sled は新しいファイルを作る）や HKCU の設定を書くと、アプリごとに別の辞書・設定に分かれて「他のアプリと共有される」（基準 3）が黙って崩れうる（推論）。ブローカープロセスに書き込みを任せる構成なら避けられる。今回新たに見つけた論点。

## Finding: sled の Windows でのロック失敗は ERROR_LOCK_VIOLATION になり、libsekka の競合判定（WouldBlock を含むか）は Windows では当たらない

- **Claim**: sled 0.34.7 の `Config::try_lock` は Windows でも `fs2::FileExt::try_lock_exclusive` を呼び、失敗を `could not acquire lock on ...: {:?}` の文字列にした `io::Error` で返す。fs2 0.4.3 の Windows 実装は `LockFileEx(LOCKFILE_EXCLUSIVE_LOCK | LOCKFILE_FAIL_IMMEDIATELY)` の失敗を `Error::last_os_error()` で返し、その「ロック中」の値は `ERROR_LOCK_VIOLATION`。Rust std（1.90.0 のソース）の `decode_error_kind` は ERROR_LOCK_VIOLATION を WouldBlock に写さない（写すのは WSAEWOULDBLOCK）。libsekka の `is_lock_contention` は文字列が `could not acquire lock on` で始まり `WouldBlock` を含むことを条件にする。
- **Source**: `~/.cargo/registry/src/index.crates.io-*/sled-0.34.7/src/config.rs:579-609`、`~/.cargo/registry/src/index.crates.io-*/fs2-0.4.3/src/windows.rs:93-113`、https://raw.githubusercontent.com/rust-lang/rust/1.90.0/library/std/src/sys/pal/windows/mod.rs （67-135行 `decode_error_kind`）、リポジトリ `libsekka/src/dictionary/user_dict.rs:205-213`
- **Confidence**: medium
- **Why it matters here**: TIP ごとに sled を直接開く構成では、2つ目のプロセスが開けないうえ、1 秒の再試行（`LOCK_WAIT_LIMIT`）も働かない。固定のツールチェーン 1.100.1 の std では未確認（1.90.0 で確認）なので medium。詳細は pitfalls に委ねるが、問い4の「TIP が直接 sled を開く」案を退ける根拠の1つ。

## Finding: CorvusSKK の TIP は辞書管理プロセスが居なければ自分で CreateProcessW する作りで、app container の中から起こすとどうなるかは文書で確かめられなかった

- **Claim**: CorvusSKK の `_StartManager` は管理プロセスのミューテックスを `OpenMutexW` で探し、無ければ `StartProcess`（DLL と同じフォルダの imcrvmgr.exe を `CreateProcessW` で起動）する。MSIX の文書は「AppContainer のプロセスとその子は明示的に許可された資源にしか触れない」とする。
- **Source**: https://raw.githubusercontent.com/nathancorvussolis/corvusskk/master/imcrvtip/KeyHandlerDictionary.cpp （286-296行）、https://raw.githubusercontent.com/nathancorvussolis/corvusskk/master/common/common.cpp （335-365行）、https://learn.microsoft.com/windows/msix/msix-containerization-overview （"AppContainer (partial trust)" 節）
- **Confidence**: low
- **Why it matters here**: ブローカーをストアアプリの TIP から起こすと、ブローカー自身が AppContainer の中で動いて %APPDATA% に書けない恐れがある（推論）。ブローカーはログオン時の自動起動（インストーラが登録）か通常アプリの TIP からの起動に限る、などの決まりが要る。VM で確かめる項目。

## Finding: Edge（Chromium）では TSF はブラウザプロセスの UI スレッドで扱われ、サンドボックス化されたレンダラは TSF を持たない作り

- **Claim**: Chromium の `ui/base/ime/win/tsf_bridge.h` は TSFBridge を「TSF はスレッドに結びつくので TLS で管理し、全メソッドは UI スレッドで使う」とする。Chromium のサンドボックス設計文書は「ブローカーは常にブラウザプロセス」「レンダラは最も低い Untrusted の整合性レベルで動く」「レンダラは win32k ロックダウンで win32k.sys の呼び出しが許されない」とする。
- **Source**: https://chromium.googlesource.com/chromium/src/+/HEAD/ui/base/ime/win/tsf_bridge.h 、https://chromium.googlesource.com/chromium/src/+/HEAD/docs/design/sandbox.md
- **Confidence**: medium
- **Why it matters here**: Edge で TIP が読み込まれるのはサンドボックス外のブラウザプロセス（推論、TSF とキー入力の経路を明言した一次資料は無い）なので、Edge はストアアプリ（基準 3）の代わりにはならない。CorvusSKK の README が Edge にも config.xml の ACL を要るとしていることとは食い違いうる（古い EdgeHTML 版の記述の可能性）。前回 low だった点を Chromium のヘッダ本文を開いて medium に上げた。

## Finding: AppContainer で動いているかは Task Manager の「分離」列か TokenIsAppContainer で確かめられる

- **Claim**: Windows 11 の Task Manager には AppContainer の分離を示す任意の列（Isolation）があるとする二次資料がある。Microsoft の文書は、プロセスが AppContainer で動くかはトークン情報の TokenIsAppContainer で判定できるとする（検索結果の要約で確認、本文は未読）。
- **Source**: https://www.majorgeeks.com/content/page/how_to_monitor_appcontainer_isolation_in_task_manager.html （検索結果）、https://learn.microsoft.com/en-us/previous-versions/windows/internet-explorer/ie-developer/compatibility/dn519896(v=vs.85) （検索結果）
- **Confidence**: low
- **Why it matters here**: 基準 3 の「ストアアプリ（AppContainer）1つ」を選ぶとき、メモ帳のようなパッケージ化された full trust のアプリを誤って選ばないよう、VM で分離の状態を確かめてから決める手順が要る。候補（UWP の付箋・To Do など）が AppContainer か、文字入力欄を持つかは未確認。

## Assigned questions — answers

- TSF のテキストサービスの最小構成（composition・キーの受け取り・言語バーなど）と、参考になる既存の実装（CorvusSKK・PIME・MS のサンプルなど）。 → COM の in-proc DLL として `ITfTextInputProcessorEx`（UILess のスレッドで有効になるのに必須）・前面の `ITfKeyEventSink`（`AdviseKeyEventSink(fForeground=TRUE)`、Test 段と本番段の2回）・`ITfContextComposition::StartComposition`／`ITfComposition::EndComposition`（文書の変更は `RequestEditSession` の edit session の中、キー処理中は `TF_ES_SYNC`）・`ITfCompositionSink`（アプリ側の打ち切り）・`ITfDisplayAttributeProvider`（GUID_PROP_ATTRIBUTE）・`ITfThreadMgrEventSink`/`ITfThreadFocusSink` を実装し、`RegisterProfile`＋カテゴリ8つ（SampleIME と CorvusSKK が共に登録）＋`InstallLayoutOrTip` で登録する。言語バーは無く入力インジケータで、GUID_LBI_INPUTMODE のモードアイコンはモードレスの Sekka には必須でない。参考実装は MS SampleIME（全部入りの C++ の雛形）、CorvusSKK（SKK 系、Test/本番で同じ純粋判定 `_IsKeyEaten`、名前付きパイプの辞書管理プロセス、ACL）、Mozc（Test 段の `TestSendKey`、SendInput の注入と状態機械、`WinSandbox` の SDDL）、PIME（Rust 製ランチャーのパイプ ACL）。出典は本文の各 Finding。
- 候補ウィンドウをどう描くか（Win32 の自前描画か、TSF の UI の仕組みか）。 → TSF は TIP の候補ウィンドウを描く部品を持たないので描画は自前の Win32 の owned window（`ITfContextView::GetWnd` を owner、`WS_EX_NOACTIVATE` 等）。そのうえで GUID_TFCAT_TIPCAP_UIELEMENTENABLED を登録し `ITfCandidateListUIElement`（＋`Behavior`）を実装、`BeginUIElement` の pbShow が FALSE なら描かずにアプリへ渡すのが SampleIME と CorvusSKK の共通形。候補一覧はページ送りで振る舞う決まり、DPI 非宣言・タッチキーボード回避・`EVENT_OBJECT_IME_*`・UIA の決まりがある（https://learn.microsoft.com/en-us/windows/win32/tsf/uiless-mode-overview 、https://learn.microsoft.com/en-us/windows/apps/develop/input/input-method-editor-requirements）。憲章 III の改訂が要る。
- Windows の仮想キーを libsekka の keysym に読み替える方法と、fcitx5-sekka から libsekka へ移す判断の範囲。 → `OnKeyDown`/`OnKeyUp` の wParam（VK）と lParam に `GetKeyboardState` を合わせ、(1) 印字できるキーは `ToUnicodeEx`（1607 以降は wFlags bit 2 で状態を変えない、VK_PACKET も同じ経路）の文字をそのまま keysym（Latin-1 は X11 keysym と同値）、(2) 非印字は VK → 0xFFxx の固定表、(3) 修飾は VK_SHIFT/CONTROL/MENU/LWIN・RWIN を 0x1/0x4/0x8/0x40 に、で写せる。Ctrl/Super 付きは VK 0x41-0x5A から英字を作る規則が要る見込み（low、VM で確認）。libsekka へ移す候補として domain から見えたのは、(a) VK → keysym の表と修飾・Ctrl/Alt の規則、(b) Test 段で状態を変えずに「食べるか」を答える問い合わせ（Mozc の `TestSendKey` 型。HEAD の C ABI 33 関数に無い）、(c) forward_key を TSF でどう返すか（本番段 FALSE か、後からのコミット／SendInput 注入）、(d) fcitx5-sekka のトリガー判定（`normalize().checkKeyList`）と SandS 中の Space の振り分け（`sekka.cpp:157-171`）。全体の地図は capability-map に委ねる。
- ユーザー辞書（sled、単一プロセスの排他ロック）を、各アプリのプロセスに読み込まれる TIP から、32 ビットとストアアプリを含めてどう共有するか（プロセス構成・プロセス間通信・AppContainer からの接続の許可）。 → TIP は 64 ビット・32 ビット・AppContainer（Low）・packaged full trust の各プロセスに同時に入り、Microsoft も「32/64 の共有物の調整は TIP の責任」とする。TIP ごとに sled を直接開く案は、排他ロックで2つ目以降が開けない（しかも Windows では libsekka の競合判定・再試行が働かない）、Low/AppContainer からはラベル無しの %APPDATA% に書けない、packaged アプリでは新しいファイルと HKCU 書き込みがパッケージごとに振り替えられうる、の3点で成り立たない。既存の CorvusSKK・Mozc・PIME は共通して「ログオンユーザー（Medium）のブローカープロセスが辞書を持ち、DACL で AC とユーザーに GA、SACL に Low の必須ラベルを付けた `\\.\pipe\` 直下の名前付きパイプで TIP から要求を受ける」構成を取る（Win32 プロセスが作るパイプなので AppContainer 側は名前の修飾が要らない）。注意点: Microsoft の IME 要件は app container 間の共有に web サービスを勧め、規則の回避はマルウェア扱いされうると書く（パイプがそれに当たるかは明言なし）、LPAC のアプリは AC 許可で届かない、ブローカーを AppContainer の TIP から起こすとブローカー自身が container に入る恐れ（low）。出典は本文の各 Finding。
- 32 ビットのアプリ、ストアアプリ（低い整合性レベル）で IME が動くための条件（32 ビット DLL・DLL の ACL など）と、基準 3 で確かめるアプリの選定。 → 32 ビット: 同じ CLSID・同じファイル名の 32 ビット DLL を別に COM 登録し（Wow6432Node）、Program Files (x86) に置く。片方だけだと黙って失敗、64 ビットのインストーラ推奨（https://learn.microsoft.com/en-us/windows/win32/tsf/64-bit-platform-considerations）。ストアアプリ: TSF の TIP であること、GUID_TFCAT_TIPCAP_IMMERSIVESUPPORT の登録、DLL・マスター辞書は Program Files 下（既定で app container から読める）かそれ以外なら ALL APPLICATION PACKAGES（SDDL の AC）に読み取りの ACL、書き込みは前の答えのブローカー経由（Low は Medium に書けない）。アプリの選定: 32 ビットはビット数を Task Manager などで確認できる任意のアプリ、ストアアプリは AppContainer で動くこと（Task Manager の分離列か TokenIsAppContainer、low）を VM で確かめてから選ぶ必要がある。Windows 11 のメモ帳はパッケージ化されているが full trust か AppContainer かは一次資料で確認できず、Edge は TSF がサンドボックス外のブラウザプロセスで動く作り（medium）なので、どちらも AppContainer の確認役には使えない見込み。具体的なアプリ名は no reliable source found（VM での確認が要る）。

## Dead ends

- `ITfKeyEventSink::OnTestKeyDown`・`OnKeyUp` の各ページ — Test 段が呼ばれず本番段だけが呼ばれる条件、レガシー（TSF を自分で回さない）アプリでの pfEaten=FALSE の扱いは書かれていない。`ITfKeystrokeMgr::KeyDown` の例で TSF を回すアプリ側の流れだけ確認した。
- Alt 付きのキー（WM_SYSKEYDOWN 系）が前面キーシンクに届くか — `AdviseKeyEventSink`・`OnTestKeyDown`・`KeyDown` のページに記述が無い。
- Ctrl+英字で `ToUnicode` が返す値 — デスクトップの公式文書に記述が無く、CE 6.0 の配列表と Wine のコミット題（Ctrl 時に US 配列へ固定）しか見つからなかった。VM で確かめる項目。
- 名前付きパイプによる app container からの接続が IME 要件の「規則の回避」に当たるか — Microsoft の文書に明言なし。既存3実装が長く使っていることだけが根拠。
- Windows 11 のメモ帳の信頼レベル（full trust か AppContainer か） — 検索で一次資料が出ず、第三者の記述（Delinea のヘルプ）だけだった。VM で `Get-AppxPackage` の manifest か Task Manager で確かめる。
- LPAC のプロセスが Program Files の DLL を読めるか（ALL RESTRICTED APPLICATION PACKAGES の ACL） — 確かめられなかった。基準 3 の対象が LPAC でないことを確認すれば足りる。
- デジタル署名の要否 — 前回は Windows 8 互換クックブックの「must be digitally signed」を挙げたが、今回は開き直していない（現行の IME 要件ページ updated_at 2026-10-02 には署名の記述が無いことだけ確認）。stack・pitfalls に委ねる。
- PIME の TIP 側（C++ の libIME）の接続コード — 今回は PIMELauncher の `acl.rs` だけを読み、TIP 側の接続とブローカーの起動方法は読んでいない。
