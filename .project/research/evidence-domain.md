# Evidence — domain

<!-- Written by one researcher role. Consumed by the decider. -->

Dimension: domain
Questions assigned: fcitx5 の auxUp に当たるもの（リアルタイムのガイド、M025 の単語登録の読みとプロンプト）を TSF でどこに出すか（候補ウィンドウと同じ自前のポップアップか、composition の中で表示属性を分けるか、両方か）。CorvusSKK・Mozc・SampleIME の扱いと、UILess のアプリでの扱いを比べて決める。

## Finding: UIELEMENTENABLED の TIP は候補ウィンドウに限らず「どの UI も」ITfUIElementMgr を通して出さなければならない

- **Claim**: `GUID_TFCAT_TIPCAP_UIELEMENTENABLED` に登録した TIP は、画面に見える UI を出す前に必ず `ITfUIElementMgr::BeginUIElement` を呼び、アプリが表示の可否を決められるようにしなければならない（"must use ITfUIElementMgr to show any UI"）。システムが定義済みの UI 要素は `ITfCandidateListUIElement` と `ITfReadingInformationUIElement` の2つだけで、それ以外の独自の UI は `ITfUIElement` だけを実装した物として届け出てよい（"A text service may implement only the ITfUIElement interface to a UI object that does not have to be drawn by the application but the show status can be controlled by the application"）。
- **Source**: https://learn.microsoft.com/en-us/windows/win32/tsf/uiless-mode-overview ; https://learn.microsoft.com/en-us/windows/win32/api/msctf/nn-msctf-itfuielement
- **Confidence**: high
- **Why it matters here**: ガイドを自前のポップアップに出すなら、候補ウィンドウと同じく UIElement として届け出る必要がある（SYNTHESIS の決定で M024 はカテゴリ集合に UIELEMENTENABLED を含める）。届け出ずに描くと N4 と同じ「UILess のアプリの上に重ねて描く」違反になる。

## Finding: pbShow が FALSE のとき TIP は描かず、アプリは知らない種類の UI 要素に FALSE を返してよい

- **Claim**: `ITfUIElementMgr::BeginUIElement` の pbShow が FALSE で返ると、アプリが自分で描き、TIP はその UI 要素の自前の UI を出さない。アプリ側の `ITfUIElementSink::BeginUIElement` の説明では、アプリは QI で扱えるか（`IID_ITfCandidateListUIElement` など）を見て、知らない・扱えない要素には常に FALSE を返してよく、その場合 TIP は余分な UI を何も出さない（"This is a good way for some full screen applications"）。FALSE で返った後は TIP が `UpdateUIElement` を呼び続け、終わりに `EndUIElement` を呼ぶ。
- **Source**: https://learn.microsoft.com/en-us/windows/win32/api/msctf/nf-msctf-itfuielementmgr-beginuielement ; https://learn.microsoft.com/en-us/windows/win32/api/msctf/nf-msctf-itfuielementsink-beginuielement ; https://learn.microsoft.com/en-us/windows/win32/tsf/uiless-mode-overview
- **Confidence**: high
- **Why it matters here**: UILess のアプリ（全画面のゲームなど）では、ポップアップに出したガイドやプロンプトはアプリが描かない限り見えない。プレーンな `ITfUIElement` や独自の型ではアプリが中身を取れないので、見えなくなるのが仕様どおりの結果。これは N4（pbShow FALSE なら描かない）と両立し、SC4 の確認先（メモ帳・Edge）は UILess でないので SC4 には響かない。

## Finding: 中身をアプリに渡せる定義済みの型は ITfReadingInformationUIElement と ITfToolTipUIElement で、後者は Mozc がモードの indicator に使っている

- **Claim**: `ITfReadingInformationUIElement` は「キャレットの近くに出す reading information の UI」で `GetString`・`GetContext`・`GetUpdatedFlags`（`TF_RIUIE_STRING` など）を持ち、UILess の概要では「composition の文字列として文書に入れられない段階の、読み・音・打鍵の情報を出す小さな窓」（中国語の入力向け）と説明される。`ITfToolTipUIElement` は `GetString` だけを持つ tooltip で、全画面のアプリは自分で描く・隠す・TIP に出させるのいずれも選べるが、他の UI を隠したときに TIP が tooltip を正しく出せる保証は無い。Mozc の TIP はモードの indicator（キャレット近くの一時的な窓）を `ITfToolTipUIElement` を実装する `TipIndicatorImpl` で、候補ウィンドウと suggest の窓を `ITfCandidateListUIElement`（＋Behavior）を実装する `TipCandidateListImpl` で届け出ている。
- **Source**: https://learn.microsoft.com/en-us/windows/win32/api/msctf/nn-msctf-itfreadinginformationuielement ; https://learn.microsoft.com/en-us/windows/win32/api/msctf/nf-msctf-itfreadinginformationuielement-getupdatedflags ; https://learn.microsoft.com/en-us/windows/win32/api/msctf/nn-msctf-itftooltipuielement ; https://raw.githubusercontent.com/google/mozc/master/src/win32/tip/tip_ui_element_manager.h ; https://raw.githubusercontent.com/google/mozc/master/src/win32/tip/tip_ui_element_conventional.cc
- **Confidence**: medium
- **Why it matters here**: ガイド（`[日本語]` の1行）と M025 のプロンプトは「文字列1つ・キャレットの近く・一時的」で、tooltip か reading information の形に収まる。どちらで届け出ても UILess のアプリが文字列を取って自分で描ける道が残る。reading information は文書上「中国語の読み」向けと書かれているので、ガイドに使うのは意図からずれる（confidence を medium にした理由）。tooltip は Mozc という現役の日本語 IME の先例がある。

## Finding: ITfTransitoryExtensionUIElement は TSF マネージャが実装する物で、TIP がガイドに使う型ではない

- **Claim**: `ITfTransitoryExtensionUIElement` は「transitory extension の UI を提供する TSF マネージャが実装する」インターフェースで、UILess のアプリが元の UI を出すか自分で描くかを決めるのに使う。メソッドは `GetDocumentMgr` だけ。
- **Source**: https://learn.microsoft.com/en-us/windows/win32/api/msctf/nn-msctf-itftransitoryextensionuielement
- **Confidence**: high
- **Why it matters here**: 「transitory」という名前からガイド向けに見えるが、TIP が実装して BeginUIElement に渡す型ではないので、置き場所の候補から外れる。

## Finding: composition の文字列は文書の文字列で、composition が外から打ち切られても TSF は文字を消さない

- **Claim**: composition は「入力がまだ変わりうる状態」を示す一時的な入力状態で、文字は text store に入れられる（`InsertTextAtSelection` → `StartComposition` → `SetText`）。アプリが `TerminateComposition` で打ち切ると、TSF は `OnCompositionTerminated` を呼び `GUID_PROP_COMPOSING` を消すだけで、文字を消すかどうかは TIP 次第（"There is no required action ... The TSF text service can use this notification to revert partially composed text into readable text or erase the composition entirely"）。
- **Source**: https://learn.microsoft.com/en-us/windows/win32/tsf/compositions ; https://learn.microsoft.com/en-us/windows/win32/api/msctf/nf-msctf-itfcontextownercompositionservices-terminatecomposition ; https://learn.microsoft.com/en-us/windows/win32/api/msctf/nf-msctf-itfcompositionsink-oncompositionterminated
- **Confidence**: high
- **Why it matters here**: ガイド `[日本語]` を composition の中に入れると、それは利用者が打った文字ではないのに文書の文字になる。フォーカスの移動やアプリによる打ち切りの瞬間に TIP が消し損ねると、ガイドの文字がアプリに残る（E8 の「別のアプリやフィールドの文字を消さない／残さない」と逆向きの事故）。アプリは composition の文字を検索・スペルチェック・UIA の値として見うるので、N2 の趣旨（ガイドの文字列を外に出さない）にも近づく。M023 の `OnCompositionTerminated` → `finalize_for_reset` の経路は利用者の入力を確定させる前提なので、ガイドが混ざるとそのまま確定されうる。

## Finding: TF_DA_ATTR_INFO には入力中・変換対象の区別はあるが、ガイドや注釈に当たる区分が無く、描き方はアプリに任される

- **Claim**: `TF_DA_ATTR_INFO` の値は `TF_ATTR_INPUT`（未変換の入力）・`TF_ATTR_TARGET_CONVERTED`（選択中の変換済み）・`TF_ATTR_CONVERTED`・`TF_ATTR_TARGET_NOTCONVERTED`・`TF_ATTR_INPUT_ERROR`・`TF_ATTR_FIXEDCONVERTED` と、システム予約の `TF_ATTR_OTHER` だけ。表示属性は色・下線などの希望で、アプリは描くときに属性を取って使う「べき」（should）とされ、描くのはアプリ。
- **Source**: https://learn.microsoft.com/en-us/windows/win32/api/msctf/ne-msctf-tf_da_attr_info ; https://learn.microsoft.com/en-us/windows/win32/api/msctf/ns-msctf-tf_displayattribute ; https://learn.microsoft.com/en-us/windows/win32/tsf/using-display-attributes
- **Confidence**: high
- **Why it matters here**: SC4 の「入力中と変換対象で見た目が違う」は `TF_ATTR_INPUT` と `TF_ATTR_TARGET_CONVERTED` の2種で素直に表せる。一方ガイドを composition の中で「別の属性」にしても、意味の上で合う区分が無く（`TF_ATTR_OTHER` は予約）、見た目もアプリ次第なので、利用者が入力とガイドを見分けられる保証が無い。

## Finding: 表示属性を付けるにも composition の文字を書き換えるにも read/write の edit session が要り、キー処理の外では非同期になる

- **Claim**: 表示属性の値は read/write の edit session の中でしか変えられない（`ITfProperty::SetValue` に書き込みの cookie）。`RequestEditSession` の `TF_ES_SYNC` は「キー処理など文書化された場面だけ」で、それ以外では `TF_E_SYNCHRONOUS` で失敗しうる。`TF_ES_ASYNCDONTCARE` は同期か非同期かを TSF が決め、非同期なら `TF_S_ASYNC` が返る。文脈が文書のスタックから外れていれば `TF_E_DISCONNECTED`、他の TIP がロック中なら `TF_E_LOCKED`。保留中の非同期の session は受けた順に処理され、同期の session が先に処理される。
- **Source**: https://learn.microsoft.com/en-us/windows/win32/tsf/providing-display-attributes ; https://learn.microsoft.com/en-us/windows/win32/api/msctf/nf-msctf-itfcontext-requesteditsession
- **Confidence**: high
- **Why it matters here**: ガイドを composition の中に置くと、時間切れでガイドを消すたびにタイマーから非同期の edit session で文書を書き換えることになり、その間に次のキーの同期 session が割り込む順序（同期が先）や、文脈が外れた `TF_E_DISCONNECTED` を扱わなければならない（E8・E9、SYNTHESIS の Pitfalls (l)）。ポップアップに置けばタイマーは窓を隠すだけで、文書を書き換える edit session は要らない（evidence-codebase の「composition の中に出すなら非同期の edit session が要り、ポップアップに出すなら要らない」を一次資料で裏付ける）。

## Finding: Microsoft の IME 要件は IME の窓を owned window にし、表示・非表示・移動で EVENT_OBJECT_IME_* を出し、窓同士を重ねないことを求める

- **Claim**: 候補 UI の窓は `ITfContextView::GetWnd`（失敗か NULL なら `GetFocus`）を owner にした owned window にする。light dismiss に参加するため、表示で `EVENT_OBJECT_IME_SHOW`、非表示で `EVENT_OBJECT_IME_HIDE`、移動・大きさの変化で `EVENT_OBJECT_IME_CHANGE` を `NotifyWinEvent` で出す。「Don't use sticky windows」の節は、IME の窓は要るときだけ出し、常時表示にせず、IME の窓同士を重ねないこと（"IME windows shouldn't overlap each other"）、UI scaling に従うことを求める。DPI awareness は宣言しない。タッチキーボードの下に候補 UI やその他の UI を描かない。
- **Source**: https://learn.microsoft.com/en-us/windows/apps/develop/input/input-method-editor-requirements
- **Confidence**: high
- **Why it matters here**: ガイドを自前のポップアップに出すなら、候補ウィンドウと同じ作り（M023 の `notice.rs` と同じ owned window・NOACTIVATE）と同じイベントの義務を負う。時間で消える（SC4）のは「要るときだけ出す」に合う。候補ウィンドウとガイドの窓が同時に出て重ならないようにする必要があるが、libsekka のガイドは選び直し中・登録中に空文字列を返す（`libsekka/src/capi.rs` の `sekka_context_get_guide` の doc）ので、両者は同時に出ない作りにできる。

## Finding: GetTextExt は読み取りの edit cookie を要し、見えないときは {0,0,0,0}、レイアウトが無いときは TS_E_NOLAYOUT を返す

- **Claim**: `ITfContextView::GetTextExt(ec, pRange, prc, pfClipped)` は読み取り可能な edit cookie を要し、範囲の外接矩形を画面座標で返す。文書の窓が最小化されているか範囲が見えないと S_OK で `{0,0,0,0}` を返し、レイアウトが未計算なら `TS_E_NOLAYOUT`、cookie が無効なら `TF_E_NOLOCK`。範囲の一部が見えないと pfClipped が TRUE。
- **Source**: https://learn.microsoft.com/en-us/windows/win32/api/msctf/nf-msctf-itfcontextview-gettextext
- **Confidence**: high
- **Why it matters here**: ガイドのポップアップの位置も候補ウィンドウと同じく composition の範囲から取れる。位置は edit session の中でしか取れないので、キー処理の同期 session の中で矩形を取って窓を出す形にすれば、ガイドを出す時点で追加の session は要らない（消すときは窓を隠すだけ）。`{0,0,0,0}`・`TS_E_NOLAYOUT` のときの代わりの位置（M023 の notice のキャレット → 所有ウィンドウの順）が要り、E2 の置き場所の純粋関数の入力になる。

## Finding: TIP は UILess のスレッドかどうかを GetActiveFlags で知れる

- **Claim**: `ITfThreadMgrEx::GetActiveFlags` は `TF_TMF_UIELEMENTENABLEDONLY`（UIElement だけに対応する TIP で動いている）・`TF_TMF_IMMERSIVEMODE`（Windows 8 以降、ストアアプリ）・`TF_TMF_SECUREMODE` などを返す。UILess の概要は、`ActivateEx` の時点で UILess のスレッドだと分かるので余分な独自 UI を省ける、と書く。
- **Source**: https://learn.microsoft.com/en-us/windows/win32/api/msctf/nf-msctf-itfthreadmgrex-getactiveflags ; https://learn.microsoft.com/en-us/windows/win32/tsf/uiless-mode-overview
- **Confidence**: high
- **Why it matters here**: UILess のアプリが手元に無い（INTENT の Risks）ので、pbShow の値に加えてこのフラグを見る作りにすれば、ガイドの窓を出さない判断をコードで示せる（N4 の最終レビューで確かめやすい）。

## Finding: UILess の候補リストはスクロールでなくページ送りで動くべきとされる

- **Claim**: UILess で候補を描くアプリは `TF_CLUIE_STRING` が変わったときにページあたりの件数を計算するので、選択が次のページに移るときに TIP の候補リストはスクロールでなくページ送りで動くべき（"TIP's candidate list should behave the paging rather than scrolling"）。選択が無ければ `GetSelection` は S_FALSE を返す。
- **Source**: https://learn.microsoft.com/en-us/windows/win32/tsf/uiless-mode-overview
- **Confidence**: high
- **Why it matters here**: libsekka のページ・ラベルの関数（Scope: in、E1・E13）が返す「ページ単位」の構造をそのまま `ITfCandidateListUIElement` の `GetPageIndex`・`GetCurrentPage` に写せば Microsoft の推奨に合う。ガイドの問いの副産物だが SC1 と N1 に直接つながる。

## Finding: fcitx5-sekka ではガイドとプロンプトは auxUp に、登録の読みは下線付きの client preedit に出しており、文書に入る文字と入らない文字を分けている

- **Claim**: `fcitx5-sekka/src/sekka.cpp` の `updatePreedit` はガイド（`sekka_context_get_guide` の `[日本語]` 形式、選び直し中・登録中は空）を preedit と独立に `setAuxUp` で出し、`updateRegistrationPanel` は登録の読みを下線付きの client preedit に、プロンプトを auxUp に出している（D-170）。libsekka の doc は、ガイドは window の外・確定の表示中・選び直し中・登録中は空文字列と書く。
- **Source**: /home/yuta/Documents/sekka-fcitx5/fcitx5-sekka/src/sekka.cpp（`updatePreedit`・`updateRegistrationPanel`）; /home/yuta/Documents/sekka-fcitx5/libsekka/src/capi.rs（`sekka_context_get_guide`・`sekka_context_guide_remaining_ms` の doc）
- **Confidence**: high
- **Why it matters here**: Linux 版は「利用者の入力（登録の読みを含む）は preedit、入力でない案内（ガイド・プロンプト）は preedit の外」という分け方をしている。TSF の composition が文書の文字である（前の finding）ことと合わせると、Windows でも同じ分け方にすれば M025 の登録の表示がこの milestone の置き場所をそのまま流用できる（INTENT の Scope: out の M025 の注記）。

## Assigned questions — answers

- fcitx5 の auxUp に当たるもの（リアルタイムのガイド、M025 の単語登録の読みとプロンプト）を TSF でどこに出すか（候補ウィンドウと同じ自前のポップアップか、composition の中で表示属性を分けるか、両方か）。CorvusSKK・Mozc・SampleIME の扱いと、UILess のアプリでの扱いを比べて決める。 → 一次資料が支えるのは「ガイドと M025 のプロンプトは候補ウィンドウと同じ自前の owned window のポップアップに出し、`ITfUIElement`（中身を渡すなら Mozc の indicator と同じ `ITfToolTipUIElement`）として `BeginUIElement` で届け出て pbShow が FALSE なら描かない。composition には利用者の入力（M025 の登録の読みを含む）だけを置き、表示属性は `TF_ATTR_INPUT` と `TF_ATTR_TARGET_CONVERTED` の入力中・変換対象に使う」という分け方。根拠: composition の文字は文書の文字で打ち切り時に TSF は消さない（compositions、OnCompositionTerminated）、ガイドに当たる表示属性の区分が無く描き方はアプリ次第（TF_DA_ATTR_INFO、Using Display Attributes）、composition に置くとタイマーから非同期の edit session で書き換える必要がある（RequestEditSession）、UIELEMENTENABLED の TIP はどの UI も UIElementMgr を通す義務がありアプリは知らない要素に FALSE を返してよい（UILess mode overview、ITfUIElementSink::BeginUIElement）。UILess のアプリではガイドは見えなくなるか、tooltip／reading information として届け出ればアプリが文字列を取って描ける。Mozc はキャレット近くの一時的な indicator を `ITfToolTipUIElement` で届け出ている（tip_ui_element_conventional.cc）。CorvusSKK・SampleIME のコードでの比較は similar の担当で、この文書では Mozc の UI 要素の型だけを確かめた。最終の決定は decide が行う。

## Dead ends

- `ITfTransitoryExtensionUIElement` — 名前は一時的な UI を思わせるが、TSF マネージャが実装する型で TIP が届け出る物ではない。
- `TF_DA_ATTR_INFO` にガイド・注釈・読み仮名向けの値を探した — 該当なし。`TF_ATTR_OTHER` はシステム予約。
- `ITfToolTipUIElement::GetString` の個別ページと、UILess のアプリが tooltip を実際にどう扱うか（描く・隠す）の実例 — Microsoft の文書には「保証は無い」以上の記述が無く、アプリの実装例は見つからなかった。
- Mozc の `kCandidateWindow` の delegate が observable か（`IsObservable` の実装）— `tip_ui_element_conventional.cc` からは読み取れず、深追いしなかった（ガイドの置き場所の判断には影響しない）。
