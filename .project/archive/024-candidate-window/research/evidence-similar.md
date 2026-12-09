# Evidence — similar

<!-- Written by one researcher role. Consumed by the decider. -->

Dimension: similar
Questions assigned: fcitx5 の auxUp に当たるもの（リアルタイムのガイド、M025 の単語登録の読みとプロンプト）を TSF でどこに出すか（候補ウィンドウと同じ自前のポップアップか、composition の中で表示属性を分けるか、両方か）。CorvusSKK・Mozc・SampleIME の扱いと、UILess のアプリでの扱いを比べて決める。

<!-- 手元の読み取り専用の clone（/tmp/claude-1000/s/222339128926/scratchpad/repos/）の版:
     corvusskk bb164cc（2026-12-01）、mozc 26a0f5e（2026-12-01）、windows-chewing-tsf 692d7aa（2026-12-06）、
     PIME cb496f0（2026-11-29）、azooKey-Windows 65835aa（2026-03-18）。
     SampleIME は gh api で microsoft/Windows-classic-samples の main の
     Samples/IME/cpp/SampleIME/ を読んだ（2026-12-09）。 -->

## Finding: 比べる基準 — fcitx5-sekka は今、ガイドを auxUp だけに出し、単語登録は「読み＝文書の中、プロンプト＝auxUp、登録中の語＝パネルのプリエディット」に分けている

- **Claim**: `SekkaState::updatePreedit()` はリアルタイムのガイド（`sekka_context_get_guide` の `[日本語]` の形）を client preedit と切り離して `inputPanel().setAuxUp` だけに出し（`fcitx5-sekka/src/sekka.cpp:287-297`、Preedit の capability で分けない）、消すのは fcitx5 のイベントループのタイマーで `sekka_context_guide_remaining_ms` を問い直して再描画するだけ（`sekka.cpp:334-379`）。`updateRegistrationPanel()` は、Preedit の capability があれば読みを client preedit（下線、文書の中）、プロンプトを auxUp、登録中の語とカーソルをパネル側の preedit（ポップアップの中）に出し（`sekka.cpp:418-431`）、capability が無ければ読みを auxUp のプロンプトの前にまとめる（`sekka.cpp:432-445`）。ガイドの文字列自体は libsekka が組み立て、窓の外・確定表示・選び直し・単語登録の間は空を返す（`libsekka/src/capi.rs:1979-2003` の doc）。
- **Source**: /home/yuta/Documents/sekka-fcitx5/fcitx5-sekka/src/sekka.cpp:287-297, 334-379, 382-451; /home/yuta/Documents/sekka-fcitx5/libsekka/src/capi.rs:1979-2030
- **Confidence**: high
- **Why it matters here**: Linux 版では「ガイド＝文書の外の補助表示」「登録の読み＝文書の中」「登録のプロンプトと語＝文書の外」と既に分かれており、Windows で同じ見え方（SC4、M025 の流用）を写すときの対応表になる。ガイドと登録が同時に出ないことも libsekka が保証している。

## Finding: CorvusSKK の単語登録は「両方」— 読みは composition（表示属性付き）に残し、`[登録] 読み：語|` は候補ウィンドウ（同じ自前のポップアップ）に描く

- **Claim**: CorvusSKK は候補が尽きると、`_SetText` で文書の composition に `▼よみ` を書いたまま（表示属性付き）`_ShowCandidateList(ec, pContext, wm_register)` で候補ウィンドウを登録モードで開き（`imcrvtip/KeyHandlerComposition.cpp:108-120`）、候補ウィンドウが `_MakeRegWordString()` で `[登録] よみ：入力中の語|` を組み立てて自前の窓に描く（`imcrvtip/CandidatePaint.cpp:270-297`、`CandidatePaint.cpp:322-330`、`CandidateWindow.cpp:745-763`）。候補一覧の途中からの登録も同じ窓の中で切り替える（`CandidateWindow.cpp:543-565` の `_NextConvPage`）。登録中の語の入力は文書ではなく候補ウィンドウ側の文字列（`pContext == nullptr` の「辞書登録用」の経路、`KeyHandlerComposition.cpp:108-113, 167-170`）に入る。
- **Source**: /tmp/claude-1000/s/222339128926/scratchpad/repos/corvusskk/imcrvtip/KeyHandlerComposition.cpp:108-120,167-170; CandidatePaint.cpp:270-330; CandidateWindow.cpp:543-565,745-763
- **Confidence**: high
- **Why it matters here**: M025 の単語登録の表示は、fcitx5-sekka の分け方（読み＝文書、プロンプトと語＝ポップアップ）とちょうど同じ形が CorvusSKK で実証済み。M024 でガイドの置き場所を候補ウィンドウと同じポップアップに決めれば、M025 はその窓に「プロンプト＋語」の表示を足すだけで流用できる。

## Finding: CorvusSKK は UILess では登録の文字列を ITfCandidateListUIElement の「1件の候補」としてアプリに渡し、自前の窓を作らない

- **Claim**: CorvusSKK は `ITfThreadMgrEx::GetActiveFlags` の `TF_TMF_UIELEMENTENABLEDONLY` で UILess を知り（`imcrvtip/KeyHandler.cpp:628-649`）、UILess で `BeginUIElement` の pbShow が FALSE なら所有ウィンドウを渡さずに候補ウィンドウを HWND 無しで作る（`CandidateList.cpp:312-329`、`_CanShowUIElement` は `CandidateWindow.cpp:333-347`）。HWND が無い登録・削除モードでは `_ulsingle = TRUE` にして（`CandidateWindow.cpp:68-74`）、`GetCount` は 1、`GetSelection` は 0、`GetString` は `disptext`（`[登録] よみ：語|`）を返し（`CandidateUIElement.cpp:279-330`）、更新は `UpdateUIElement` で知らせる（`CandidateWindow.cpp:745-760`）。描くとき（pbShow が TRUE）だけ `SetWindowPos` と `EVENT_OBJECT_IME_SHOW` を出す（`CandidateWindow.cpp:245-299`）。
- **Source**: /tmp/claude-1000/s/222339128926/scratchpad/repos/corvusskk/imcrvtip/KeyHandler.cpp:628-649,724-745; CandidateList.cpp:312-329; CandidateWindow.cpp:68-74,245-299,333-347,745-760; CandidateUIElement.cpp:279-330
- **Confidence**: high
- **Why it matters here**: N4（pbShow が FALSE なら描かない）を守りつつ、ポップアップに出す補助の文字列を UILess のアプリにも届ける具体的なやり方がある（候補リストの UIElement に1件の文字列として載せる）。ガイドや M025 のプロンプトをポップアップに置く案の UILess の扱いの先例になる。

## Finding: CorvusSKK の入力モードの表示（時間で消える小窓）は別の自前のポップアップで、Win32 のタイマーで自分を消し、文書は書き換えない。UILess では出さない

- **Claim**: CorvusSKK の「入力モードを表示する」はキャレットの近くに既定 3000ms 出る（`README.md:424`）。`CInputModeWindow` は `WS_EX_TOOLWINDOW | WS_EX_TOPMOST | WS_EX_NOACTIVATE` の窓で（`imcrvtip/InputModeWindow.cpp:278`）、作るときに `SetTimer` し、`WM_TIMER` で `_EndInputModeWindow()` を呼んで自分を消す（`InputModeWindow.cpp:371-388`）。位置を読むためだけに `TF_ES_ASYNCDONTCARE | TF_ES_READ` の edit session を頼み（`InputModeWindow.cpp:624`）、消すときは edit session を使わない。表示の条件は `!_IsComposing() && (!_UILessMode || _CanShowUIElement())`（`LanguageBar.cpp:683`）で、UILess のアプリで UIElement が FALSE を返すなら出さない。`_CanShowUIElement` は中身の無いダミーの `ITfUIElement` を Begin／End して pbShow を確かめる（`KeyHandler.cpp:653-745`）。
- **Source**: /tmp/claude-1000/s/222339128926/scratchpad/repos/corvusskk/README.md:424; imcrvtip/InputModeWindow.cpp:278,371-388,624; LanguageBar.cpp:683; KeyHandler.cpp:653-745
- **Confidence**: high
- **Why it matters here**: 時間で消える補助表示をポップアップに置くと、消すのは窓のタイマーだけで済み、文書（composition）に触れない。E8（タイマーが鳴ったとき別の文脈を書き換えない）の危険が構造的に無くなる。UILess での「描かない」判定の手本にもなる。

## Finding: CorvusSKK は「注釈」「候補の番号」「動的補完」を composition の中に専用の表示属性で出す選択肢も持つ（確定時には外す）

- **Claim**: CorvusSKK は設定により、変換中の候補の後ろに注釈（`;注釈`）と `(n/m)` を composition の文字列に足し（`imcrvtip/KeyHandlerComposition.cpp:44-60`、確定 `fixed` のときは足さない）、カーソルより後ろの範囲に専用の表示属性 `ConvAnnot` を付ける（`KeyHandlerComposition.cpp:482-489`、属性の表は `Globals.cpp:150-180`）。動的補完（打鍵中にユーザー辞書から補った見出し語と第1候補を見せる、リアルタイムのガイドに近い機能）も、単一表示のときは composition の中に「送り」の表示属性で書き（`KeyHandlerConversion.cpp:637-661`、`README.md:394-397`）、複数表示のときは候補ウィンドウ（`wm_complement`）に出す（`KeyHandlerConversion.cpp:672-689`）。つまり同じ種類の補助表示に、文書の中と候補ウィンドウの両方の出し方を設定で持つ。
- **Source**: /tmp/claude-1000/s/222339128926/scratchpad/repos/corvusskk/imcrvtip/KeyHandlerComposition.cpp:44-60,482-489; KeyHandlerConversion.cpp:620-700; Globals.cpp:150-180; README.md:394-397,416
- **Confidence**: high
- **Why it matters here**: 「composition の中で表示属性を分ける」案にも実例がある。ただし文書の文字列を変えるので、確定時に外す処理と、カーソル位置の調整（`KeyHandlerComposition.cpp:386-392`）が要る。Sekka のガイドは時間で消える（E9）ので、文書の中に置くとタイマーから非同期の edit session で composition を書き直す経路が要り、E8 の文脈取り違えの危険がそのまま乗る。CorvusSKK の inline の補助表示は打鍵のたび（同期の edit session）に書き直すだけで、時間では消えない点が Sekka と違う。

## Finding: Mozc は打鍵中の候補（サジェスト）・用例（infolist）・モード表示をすべて文書の外の窓に出し、UIElement の種類を分けて届け出る

- **Claim**: Mozc の TIP は、打鍵中のサジェストを「Unobservable Suggest Window」、変換・予測を「Candidate Window」として `ITfCandidateListUIElementBehavior` で、入力モードの表示を `ITfToolTipUIElement`（`GetString` が「あ」「A」などを返す）として、それぞれ `BeginUIElement` で届け出る（`src/win32/tip/tip_ui_element_manager.cc:115-285`、`tip_ui_element_conventional.cc:57-59,156-200`、`tip_ui_element_delegate.cc:442-470`）。描画は別プロセスのレンダラーで、サジェストと候補は各 UIElement の `IsShown`（BeginUIElement の pbShow を保存したもの）が FALSE なら描かない（`tip_ui_handler_conventional.cc:96-137`、`src/renderer/win32/window_manager.cc:190-212`）。用例の infolist は候補ウィンドウの横の付属窓で、候補ウィンドウが出ているときだけ遅延して出し、独自の UIElement を持たない（`window_manager.cc:311-346`）。モード表示の窓は自前のタイマーで 2500ms 後にフェードして消える（`src/renderer/win32/indicator_window.cc:83-89,160-225`）。
- **Source**: /tmp/claude-1000/s/222339128926/scratchpad/repos/mozc/src/win32/tip/tip_ui_element_manager.cc:115-285; tip_ui_element_conventional.cc:57-59,156-200; tip_ui_element_delegate.cc:142-240,442-470; tip_ui_handler_conventional.cc:96-137,330-372; src/renderer/win32/window_manager.cc:125-212,311-346; src/renderer/win32/indicator_window.cc:83-89
- **Confidence**: high
- **Why it matters here**: Sekka のガイド（打鍵中に Ctrl-J で何になるかを見せる）は Mozc のサジェストに最も近く、Mozc はそれを composition の中ではなく候補ウィンドウと同じ描画系に出している。TSF には `ITfToolTipUIElement` という「1つの文字列の補助表示」の UIElement 型があり、Mozc が使っている（ガイドを候補リストとは別の UIElement として届け出る選択肢）。

## Finding: Mozc のモード表示の窓は、その ToolTip の UIElement の pbShow を描画の判定に使っていない（UILess での扱いが候補ウィンドウと揃っていない）

- **Claim**: `FillVisibility` が見るのはサジェストと候補の `IsVisible` だけで（`tip_ui_handler_conventional.cc:96-137`）、モード表示は `use_mode_indicator && IsIndicatorVisible()` なら `command->set_visible(true)` にして描かせる（`tip_ui_handler_conventional.cc:351-362`）。ToolTip の UIElement の `Show(FALSE)` は `shown_` を変えるだけで UI の更新は `TODO` のまま（`tip_ui_element_delegate.cc:212-233`）。Mozc の TIP は `TF_TMF_UIELEMENTENABLEDONLY` も見ていない（`src/win32/tip/*.cc` に該当なし）。
- **Source**: /tmp/claude-1000/s/222339128926/scratchpad/repos/mozc/src/win32/tip/tip_ui_handler_conventional.cc:96-137,351-372; tip_ui_element_delegate.cc:212-233; `grep -rn "UIELEMENTENABLEDONLY" src/win32/tip` の結果が空
- **Confidence**: medium
- **Why it matters here**: Mozc を「補助表示も pbShow に従う」手本として引くことはできない（ToolTip の UIElement を届け出るが、FALSE でも描く経路が残る）。N4 を補助表示にも当てるなら、CorvusSKK・windows-chewing-tsf の形のほうが近い。コードを読んだ限りの判断で、実際の UILess のアプリでの挙動は確かめていない。

## Finding: SampleIME には補助表示（ガイド・ツールチップ）が無く、表示属性は「入力中」「変換済み」の2種、候補ウィンドウは pbShow が FALSE なら作っても隠したまま

- **Claim**: SampleIME のファイルにはツールチップ・メッセージの窓に当たるものが無く（`Samples/IME/cpp/SampleIME/` の一覧）、表示属性は `SampleIMEGuidDisplayAttributeInput` と `SampleIMEGuidDisplayAttributeConverted` の2つだけを登録する（`DisplayAttribute.cpp:99-105`）。`CCandidateListUIPresenter` は `BeginUIElement(this, &_isShowMode, &_uiElementId)` の結果を保ち（`CandidateListUIPresenter.cpp:1230` 付近）、窓は作ってから `Show(_isShowMode)` を呼び（同 `:784`）、FALSE なら隠したまま描かず、選択やページの変化は `_UpdateUIElement` でアプリに知らせるだけ（同 `:827,919,943,968,1138,1153`）。
- **Source**: https://github.com/microsoft/Windows-classic-samples/tree/main/Samples/IME/cpp/SampleIME （`gh api` でファイル一覧と CandidateListUIPresenter.cpp・DisplayAttribute.cpp を取得）; https://raw.githubusercontent.com/microsoft/Windows-classic-samples/main/Samples/IME/cpp/SampleIME/CandidateListUIPresenter.cpp
- **Confidence**: high
- **Why it matters here**: SampleIME は候補ウィンドウと2種の表示属性（SC4 の入力中・変換対象）の手本にはなるが、auxUp に当たる置き場所については何も示さない。問いの「SampleIME の扱い」は「無い」が答え。

## Finding: windows-chewing-tsf（Rust）と PIME は、時間で消える知らせを自前のポップアップに出し、窓のタイマーで消す。chewing はそれを ITfUIElement として届け出て pbShow に従う

- **Claim**: windows-chewing-tsf の `Notification` は `ITfUIElement` を実装し、作るときに `BeginUIElement` の結果で `Show(should_show)` を呼び、FALSE なら窓を作らず `View::Dummy` にする（`tip/src/text_service/ui_elements/notification.rs:345-366,434-444`）。窓は `WS_EX_TOOLWINDOW | WS_EX_TOPMOST | WS_EX_TRANSPARENT`（同 `:176`）で、`SetTimer` の `WM_TIMER` で自分を隠し（同 `:136-144,388-404`）、出す位置は選択範囲の矩形から取り（`chewing.rs:1155-1185`）、文書は書き換えない。PIME は辞書・変換をする別プロセスのバックエンドが応答の JSON に `showMessage {message, duration}` を入れ（`PIMETextService/PIMEClient.cpp:134-151`）、TIP が `MessageWindow` を選択範囲の下に出して `SetTimer` で消す（`PIMETextService/PIMETextService.cpp:324-376`）。PIME の知らせの窓は UIElement として届け出ず、UILess を考えていない（`PIMETextService.cpp:293` の TODO）。
- **Source**: /tmp/claude-1000/s/222339128926/scratchpad/repos/windows-chewing-tsf/tip/src/text_service/ui_elements/notification.rs:136-144,176,345-444; windows-chewing-tsf/tip/src/text_service/chewing.rs:1155-1192; PIME/PIMETextService/PIMEClient.cpp:134-151; PIME/PIMETextService/PIMETextService.cpp:293,324-376
- **Confidence**: high
- **Why it matters here**: PIME はサーバが「文字列と表示時間」を応答で返し TIP が窓とタイマーを持つ形で、Sekka のパイプ（サーバが libsekka のガイドと残り時間を返す、SYNTHESIS のプロセス構成）とそのまま対応する。chewing は同じ形を Rust（windows crate）で書き、pbShow FALSE なら描かない（N4 と同じ扱い）。どちらも消すのに edit session を使わず、E8 の危険が無い。

## Finding: azooKey-Windows はモード表示を別プロセスの窓に出し、TSF の UIElement を一切届け出ない

- **Claim**: azooKey-Windows のモード表示は別プロセスの UI（`crates/ui/src/indicator.rs:19-45`、`WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE | WS_EX_TOPMOST`）で、リポジトリの Rust のコードに `ITfUIElement`・`ITfCandidateListUIElement`・`BeginUIElement` の使用が無い（`grep -rln "CandidateListUIElement\|ITfUIElement\|BeginUIElement" azooKey-Windows` が空）。akaza-ime にも無い。
- **Source**: /tmp/claude-1000/s/222339128926/scratchpad/repos/azooKey-Windows/crates/ui/src/indicator.rs:19-45; 同リポジトリと akaza-ime への grep の結果
- **Confidence**: high
- **Why it matters here**: UIElement を届けない実装は UILess のアプリ（全画面のゲームなど）の上にも窓を描くことになり、N4 の禁止と食い違う。Rust の TSF の参考としても、補助表示と UILess については手本にならない。

## Assigned questions — answers

- fcitx5 の auxUp に当たるもの（リアルタイムのガイド、M025 の単語登録の読みとプロンプト）を TSF でどこに出すか（候補ウィンドウと同じ自前のポップアップか、composition の中で表示属性を分けるか、両方か）。CorvusSKK・Mozc・SampleIME の扱いと、UILess のアプリでの扱いを比べて決める。 → 比べた実装の多数は「文書の外の自前のポップアップ」に出す。CorvusSKK は単語登録を「両方」に分け（読み＝composition に表示属性付き、`[登録] 読み：語` ＝候補ウィンドウ、`KeyHandlerComposition.cpp:108-120`・`CandidatePaint.cpp:270-297`）、これは fcitx5-sekka の今の分け方（読み＝client preedit、プロンプト＝auxUp、`sekka.cpp:418-445`）と同じ。時間で消える補助表示（CorvusSKK のモード表示、Mozc のモード表示、chewing・PIME の知らせ）はすべてポップアップで、窓のタイマーで消し文書を書き換えない（E8 の危険が無い）。打鍵中の予測（Mozc のサジェスト）も候補ウィンドウ側。composition の中に表示属性を分けて補助を出す例は CorvusSKK の注釈・`(n/m)`・単一の動的補完だけで、打鍵ごとに書き直し確定時に外す方式で、時間では消さない。SampleIME には補助表示が無い（表示属性2種と候補ウィンドウだけ）。UILess では、CorvusSKK は pbShow FALSE なら窓を作らず、登録の文字列を候補リストの UIElement の1件として渡し、モード表示は出さない。chewing の知らせも pbShow FALSE なら描かない。Mozc は候補とサジェストは pbShow に従うが、ToolTip の UIElement で届け出るモード表示は FALSE でも描く経路が残る。azooKey・PIME の補助の窓は UILess を考えていない。決定は decide に委ねる（証拠の重みは「ガイド＝候補ウィンドウと同じ形のポップアップ、UILess では描かず UIElement で文字列を渡す、M025 の登録の読みは composition・プロンプトと語はポップアップ」の側にある）。

## Dead ends

- Mozc の infolist を「独立した補助表示」の手本として探した — infolist は候補ウィンドウの付属窓で、候補ウィンドウが出ているときだけ出て独自の UIElement を持たない（`window_manager.cc:311-346`）。ガイドのように単独で出る表示の先例にはならない。
- SampleIME にツールチップ・メッセージ窓・ガイドに当たるものを探した — ファイル一覧（`gh api repos/microsoft/Windows-classic-samples/contents/Samples/IME/cpp/SampleIME`）に該当が無い。
- azooKey-Windows・akaza-ime で UILess の扱いを探した — UIElement の実装そのものが無く、比べる材料にならない。
- libIME2（PIME の TSF 部品）で UILess の補助表示を探した — `CandidateWindow.cpp` に `ITfCandidateListUIElement` はあるが、`MessageWindow` は UIElement として届け出ていない（PIME の項と同じ）。
- 実際の UILess のアプリ（全画面のゲームなど）で各実装の挙動を確かめること — この環境（Linux）と手元に UILess のアプリが無く、コードを読むことに限った（INTENT の Risks と同じ制約）。
