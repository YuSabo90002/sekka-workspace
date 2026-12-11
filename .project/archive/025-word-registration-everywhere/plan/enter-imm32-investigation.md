# M025 調査: Notepad++（IMM32/CUAS）で「確定して素通し」の Enter が消え、Tab は届く

調査日: 2026-12-10。読み取りだけの調査で、リポジトリには何も書いていない。

## 観測の整理

- TIP の流れ（コードで確認）:
  - `OnTestKeyDown`: `Client::test_key` が `Verdict::Eat | Verdict::CommitThenForward` のとき TRUE を返す（windows-sekka/tip/src/client.rs:215-231、tsf/mod.rs:463-475）。
  - `OnKeyDown`: `process_key` が確定を `TF_ES_SYNC | TF_ES_READWRITE` の edit session で書く。composition の range に `SetText` してから `EndComposition` する（tsf/edit.rs `write`）。そのうえで `eaten && !forward` を返すので、転送するキーは pfEaten=FALSE になる（client.rs:240-258、tsf/mod.rs:477-498）。
  - libsekka の判定: 段に置いた候補（`Kanji` Ctrl-J の後）で Enter を押すと `SEKKA_KEY_COMMIT_AND_FORWARD` になる（libsekka/src/capi.rs:9871、単体テスト）。Tab も同じく「転送するキー」に属する（`would_forward_outside_registration` の非印字キー、capi.rs:590-608）。**TIP の中では Enter と Tab は同じ道を通る。** 差は TIP の外（CUAS かアプリ）にある。
- Notepad++ の側（一次資料のソースを読んだ）:
  - Notepad++ は `SCI_SETIMEINTERACTION` を呼ばない。Scintilla は既定の windowed のままで、確定文字列は `WM_IME_COMPOSITION`（GCS_RESULTSTR）を受けて `AddWString` で入る（ScintillaWin.cxx `HandleCompositionWindowed`）。
  - Enter と Tab はどちらも `WM_KEYDOWN` で `KeyDownWithModifiers` が処理する（`VK_RETURN`→`SCI_NEWLINE`、`VK_TAB`→`SCI_TAB`）。`WM_KEYDOWN` の wParam が `VK_PROCESSKEY`（0xE5）だと、どのコマンドにも当たらず `DefWindowProc` に回る（ScintillaWin.cxx `KeyMessage`）。
  - Notepad++ はサブクラスで、制御文字（`wParam <= 31`、`'\t'` と `'\r'` を含む）の `WM_CHAR` を捨てる。設定 `npcNoInputC0` は既定で yes（ScintillaEditView.cpp の `WM_CHAR`、Parameters.h `_npcNoInputC0 = true`）。したがって **Tab が入ったのなら、`WM_KEYDOWN(VK_TAB)` が Scintilla に届いたはず**（既定設定のとき）。Enter は `WM_KEYDOWN(VK_RETURN)` が届いていないか、届いたあとで別の処理に取られている。
  - Notepad++ のメッセージループは `TranslateAccelerator` → `TranslateMessage` → `DispatchMessage` の順（winmain.cpp）。`VK_PROCESSKEY` への置き換えはメッセージを取り出すとき（ImmProcessKey）に起きるので、アクセラレータより前になる（ReactOS ntuser/msgqueue.c の `Msg->wParam = VK_PROCESSKEY`）。

## 原因の仮説（確度つき）

### H1（確度 中）: CUAS では、Test 段で TRUE を返したキーは VK_PROCESSKEY に置き換わり、本番段の pfEaten=FALSE では元のキーに戻らない

- 機構:
  - IMM32 の `ImmProcessKey` は、IME（CUAS では msctfime.ime の `ImeProcessKey`。中で TIP の `OnTestKeyDown` を呼ぶ）が TRUE を返すと `IPHK_PROCESSBYIME` を立てる。カーネルはそれを見て `WM_KEYDOWN` の wParam を `VK_PROCESSKEY` に書き換える。
  - その後の `TranslateMessage` → `ImmTranslateMessage` → `ImeToAsciiEx`（本番段）では、IME が生成したメッセージだけを post する。元の VK の `WM_KEYDOWN` を作り直す仕組みは IMM32 の側には無い。
  - 根拠: ReactOS の imm32 keymsg.c の `ImmProcessKey`／`ImmTranslateMessage`、user32 message.c の `TranslateMessage`、Wine の imm.c の `ImmTranslateMessage`。いずれも再実装で、Windows 本体の挙動を直接示すものではない。
- 実測の前例:
  - TextVN（Rust の TSF の TIP）が classic Notepad で実測している。原文: "CUAS turns a key the TIP accepted in the test phase into VK_PROCESSKEY ... returning FALSE from OnKeyDown afterwards does not give it back, so Enter and Tab were lost"。対策は同じプロセスのフォーカス窓への `PostMessageW(WM_KEYDOWN)` による再送（後述の案 B）。
  - fusion-windows は Notepad-- で、Test=TRUE・本番 FALSE の Enter の改行が消えた。対策は「転送しかしない Enter を Test 段で取らない」。
- 説明できないこと: **Tab が Notepad++ に届くこと**。H1 だけなら Tab も消えるはず（TextVN は Notepad で Tab も消えたと書いている）。考えられる説明は次のどちらか。
  - CUAS が本番段で食べなかったキーを再生成するが、VK_RETURN だけは IMM32 の「Enter で確定」の慣習に合わせて落とす。一次資料は見つからない。
  - Tab の分は H2 のような別の要因による。
  - どちらかを決めるには、下の確かめ方 0 のメッセージの記録が要る。

### H2（確度 低〜中、安く否定できる）: Notepad++ の自動補完の一覧が Enter を取っている

- Notepad++ の既定の単語補完（1 文字目から）は、確定文字列の挿入（SCN_CHARADDED）で一覧を開くことがある。同じ文書に以前の試行の「漢字…」が残っていると起きやすい。
- 一覧が開いているときに Enter を押すと、改行ではなく補完の確定になる。
- ただし Tab も補完の確定に使われるので、「Tab は入った」という観測とは合いにくい。確度は低めに置く。

### H3（確度 低）: Enter の `WM_KEYDOWN` が確定より先に届き、確定の処理がそれを打ち消す

- windowed のモードでは、改行が先に入れば「改行＋漢字」になるはずで、観測（改行なし）とは合わない。
- inline のモードでの `TentativeUndo` による打ち消しも、Notepad++ は windowed なので当たらない。ほぼ否定できる。

**結論**: 機構の本命は H1（Test 段で取ったキーは、CUAS では本番段の FALSE で戻らない）。Tab が届く理由は未確定。直し方（特に再送の案）は Tab の二重入力を起こしうるので、**先にメッセージの記録で、Enter と Tab がそれぞれ何として届くかを確かめるべき**。

## 直し方の案（順位つき）

### 0（最初にやること、コードの変更なし）: 実機で切り分ける

- WinBoat の Notepad++ 32-bit で、Scintilla の窓の `WM_KEYDOWN`／`WM_KEYUP`／`WM_CHAR`／`WM_IME_*` を記録する。Enter と Tab それぞれで、元の VK の `WM_KEYDOWN` が来るか、`VK_PROCESSKEY` だけか、順序はどうかを見る。
  - 道具は Spy++（VS の C++ ワークロードに付属）。Spy++ を使えないときは、メッセージを記録するだけの小さな IMM32 アプリ（TSF を使わず CUAS で動く）を CI の成果物として作る。
- 同時に次を試す。
  - 新しい空のタブで試す。
  - 自動補完を切って試す（H2 の否定）。
  - `aiu` Enter（候補でなくローマ字の確定）で試す。
  - Shift+Enter で試す。
  - Notepad++ の `npcNoInputC0` を切ったときに Tab と Enter の挙動が変わるかを見る（`WM_CHAR` 経由かどうかの判定）。
- CI では確かめられない。CUAS のキー経路は、ハードウェア入力が `ImmProcessKey` を通る必要がある。windows-latest で SendInput を使った GUI のテストが安定して動くかは未確認。

### A（第一候補、0 で H1 が確かめられた場合）: 転送するキーを、CUAS の文脈に限って Test 段で取らない。確定は Test 段で書く

- やり方:
  - `OnTestKeyDown` で `ITfContext::GetStatus` の `dwStaticFlags & TF_SS_TRANSITORY` を見る。
  - さらに CUAS の文書かを確かめる。Mozc が使う、文書化されていない compartment `{A94C5FD2-C471-4031-9546-709C17300CB9}` の値の 0x01 ビットで見分ける（Mozc tip_transitory_extension.cc）。
  - 判定が `CommitThenForward` のときだけ、Test 段で本番の処理（`ProcessKey`）を呼び、確定を同期の edit session で書いてから FALSE を返す。キーは置き換えられずにアプリへ届く。
- 利点:
  - libsekka の C ABI は変えない。判断は libsekka のまま。
  - 確定した後の状態では、Enter の問い合わせは `SEKKA_KEY_PASS` になる（capi.rs:9880 前後のテスト「Nothing left: Enter passes」）。Test 段が 2 度呼ばれても、2 度目は何もしない。
  - SendInput も PostMessage も使わない。
- 危険:
  - (1) 順序。確定の結果のメッセージを CUAS が post で出すと、キーのほうが先に処理され「改行＋漢字」になる。TextVN は、Test 段でキーを通した版で "\nchào" を実測している。
  - (2) `TF_ES_SYNC` は「キー処理などの文書化された場面」でだけ通る（MS Learn RequestEditSession）。Test 段で同期の書き込みが通るかは未確認。
  - (3) SYNTHESIS「OnTestKeyDown への答え方」の Runner-up の文は、Test 段で実処理する案を「Test 段だけが呼ばれて本番段が来ない場合に状態がずれる」として落としている。CUAS ではこのずれが「確定が早まるだけ」で、意図した結果と同じになる。そう論じて決定を改める必要がある（define の Corrections か discuss の記録）。
- 確かめ方:
  - CI: `TF_SS_TRANSITORY` の判定と分岐を純粋関数にして単体テストする。サーバのパイプのテストで、「Test 段で処理した後の Test／本番が PASS になる」ことを打鍵表に足す。
  - 手確認: Notepad++ で `kanji` Ctrl-J Enter の改行と順序、Tab が二重にならないことを確かめる。メモ帳（Win11）・Edge・付箋は変わらないこと（TRANSITORY でない文脈は従来の道）を確かめる。

### B（第二候補、A で順序が崩れる場合）: CUAS の文脈に限り、本番段でキーを食べ、確定の後に元のキーを同じスレッドのフォーカス窓へ PostMessage で返す

- やり方: TextVN の replay.rs の型。
  - 本番段で pfEaten=TRUE にする。
  - `GetFocus()` の窓に `WM_KEYDOWN`／`WM_KEYUP` を post する。lParam のビット 30 は 0 にする。
  - TIP のメッセージ専用窓を数回経由させ、CUAS が queue に入れた確定の結果の後に届くようにする。
- 利点:
  - TextVN が classic Notepad の実測で採った方式。
  - post したメッセージはハードウェア入力ではないので `ImmProcessKey` を通らない。そのため TIP に「戻ってきたキーの見分け」の状態が要らない見込み。
  - 同じプロセスの窓なので UIPI に当たらず、SYNTHESIS が SendInput を落とした理由（UIPI で黙って失う、見分けの状態機械）の大半は当たらない。
- 危険:
  - **Tab のように既に届いているキーを二重にする**（0 の結果が要る理由）。
  - メッセージ専用窓とタイマーが TIP に増える。
  - `GetKeyState` と post したキーのずれ（修飾キーを離した後）。
  - アクセラレータとダイアログの経路（`TranslateAccelerator` は post したキーにも効く）。
  - SYNTHESIS「キーを送り返せないことへの対応」の決定（注入しない）を改める必要がある。
- 確かめ方:
  - CI: post するメッセージの組み立て（lParam のビット、対象の VK）を単体テストする。
  - 手確認: Notepad++ で Enter と Tab を確かめ、Ctrl+Enter など修飾つきや、続けて速く打ったときの順序も見る。

### C（参考、勧めない）: Windows でだけ libsekka の設定を足し、Enter を転送の代わりに改行の文字として確定キューに出す（SandS の決定と同じ型）

- 危険:
  - Notepad++ の EOL の設定（CRLF）と合わない LF が入る。
  - 自動インデントや Scintilla の `SCI_NEWLINE` の処理を通らない。
  - チャット欄の「Enter で送信」が効かない。
- C ABI は足すだけで済むが、挙動の差が大きい。

### D（最後の手段）: 既知の制限として手順書に書く

- 「CUAS のアプリでは、変換を確定する Enter で改行しない（もう一度 Enter）」と書く。
- 多くの日本語 IME の慣習（Enter は確定だけ）と同じなので、実害は小さい。
- ただし Sekka の振る舞いが Linux と食い違うので、M025 の成功基準の判断が要る（NEEDS-USER）。

憲章との関係:

- A と B は TIP の中の「libsekka の判定を TSF に写す」層の変更で、変換ロジックを持たない。ファイル・レジストリ・ログには触れない。
- `unsafe` は COM と Win32 の FFI 境界（`GetStatus`、`PostMessageW` など）だけで、`// SAFETY:` を付ける必要がある。
- C ABI は A・B では変えない。

## 未解決

1. Tab が Notepad++ に届く経路（元の `WM_KEYDOWN(VK_TAB)` か、ほかの何かか）。案 B の二重入力の危険を決める。確かめ方 0 で確かめる。
2. CUAS（msctfime）が、本番段で食べなかったキーをどう扱うか、VK_RETURN を特別に扱うか。Microsoft の一次資料は見つからない。ReactOS の msctfime の `CicBridge::ProcessKey`／`ToAsciiEx` は未実装（FIXME）。
3. Test 段の中で `TF_ES_SYNC | TF_ES_READWRITE` の edit session が CUAS で通るか。案 A の前提。
4. CUAS の確定の結果のメッセージが post か send か。案 A の順序を決める。
5. Mozc の compartment GUID は文書化されておらず、将来の Windows で変わりうる。`TF_SS_TRANSITORY` だけで判定すると、transitory extension を使う TSF 対応のアプリ（EDIT・RichEdit）も含んでしまう。
6. SYNTHESIS の 2 つの決定（Test 段で実処理しない／キーを注入しない）を改めるかどうかは、利用者の判断が要る。

## 出典

- Scintilla（Notepad++ 同梱）ScintillaWin.cxx: https://github.com/notepad-plus-plus/notepad-plus-plus/blob/master/scintilla/win32/ScintillaWin.cxx
- Scintilla Editor.cxx（`KeyDownWithModifiers`）: https://github.com/notepad-plus-plus/notepad-plus-plus/blob/master/scintilla/src/Editor.cxx
- Notepad++ ScintillaEditView.cpp（`WM_CHAR` の C0 の抑止）: https://github.com/notepad-plus-plus/notepad-plus-plus/blob/master/PowerEditor/src/ScintillaComponent/ScintillaEditView.cpp
- Notepad++ Parameters.h（`_npcNoInputC0 = true`）: https://github.com/notepad-plus-plus/notepad-plus-plus/blob/master/PowerEditor/src/Parameters.h
- Notepad++ winmain.cpp（メッセージループ）: https://github.com/notepad-plus-plus/notepad-plus-plus/blob/master/PowerEditor/src/winmain.cpp
- ReactOS imm32 keymsg.c（`ImmProcessKey`／`ImmTranslateMessage`）: https://github.com/reactos/reactos/blob/master/win32ss/user/imm32/keymsg.c
- ReactOS user32 message.c（`TranslateMessage` の VK_PROCESSKEY）: https://github.com/reactos/reactos/blob/master/win32ss/user/user32/windows/message.c
- ReactOS ntuser msgqueue.c（`wParam = VK_PROCESSKEY`）: https://github.com/reactos/reactos/blob/master/win32ss/user/ntuser/msgqueue.c
- ReactOS msctfime bridge.cpp（ProcessKey／ToAsciiEx は未実装）: https://github.com/reactos/reactos/blob/master/base/ctf/msctfime/bridge.cpp
- Wine imm.c（`ImmTranslateMessage`）: https://gitlab.winehq.org/wine/wine/-/blob/master/dlls/imm32/imm.c
- TextVN PR #1・replay.rs（CUAS で Enter と Tab が消えた実測と、PostMessage での再送）: https://github.com/hunglinhpt/TextVN/pull/1 , https://github.com/hunglinhpt/TextVN/blob/HEAD/adapters/windows-tsf/src/replay.rs
- fusion-windows PR #23（Notepad-- で Test=TRUE・本番 FALSE の Enter が消えた）: https://github.com/choicky/fusion-windows/pull/23
- Mozc tip_keyevent_handler.cc（本番段で `should_be_eaten` が偽なら FALSE）: https://github.com/google/mozc/blob/master/src/win32/tip/tip_keyevent_handler.cc
- Mozc tip_transitory_extension.cc（`TF_SS_TRANSITORY` と CUAS の文書の見分け）: https://github.com/google/mozc/blob/master/src/win32/tip/tip_transitory_extension.cc
- CorvusSKK KeyEventSink.cpp・KeyHandlerControl.cpp（composition 中は Test 段も本番段も常に食べる。Enter は確定だけで、改行は渡さない）: https://github.com/nathancorvussolis/corvusskk/blob/master/imcrvtip/KeyEventSink.cpp , https://github.com/nathancorvussolis/corvusskk/blob/master/imcrvtip/KeyHandlerControl.cpp
- MS Learn RequestEditSession（`TF_ES_SYNC` は文書化された場面だけ）: https://learn.microsoft.com/en-us/windows/win32/api/msctf/nf-msctf-itfcontext-requesteditsession
- MS Learn TS_SS_* 定数: https://learn.microsoft.com/en-us/windows/win32/tsf/ts-ss--constants
- Chromium の議論（TSF モードでは OS が VK_PROCESSKEY を作らない）: https://codereview.chromium.org/109533002/

## 追記 2026-12-11: 案A の手確認の結果と、案B への切り替え

- 2回目の手確認（CI run 48564363146 の artifact、T005 の案A）で、Notepad++ の 32 ビット版の Enter の改行が、確定した語の**前**に入った（「Enter を押すと変換後の文字が下へずれるように見える」、作者の報告）。M025-IMM-1・M025-SC3-1 は否。案A の危険 (1)（順序）がそのまま出た。
- 診断アプリ（x86、`Sekka IMM probe (x86)`）の `Kanji` + Ctrl-J、Tab の記録（作者の画面写しから書き写し）:

  ```text
  106 WM_KEYDOWN vk=0x09 VK_TAB scan=0x0F
  107 WM_IME_COMPOSITION lparam=0x1C00 GCS_RESULTREADCLAUSE|GCS_RESULTSTR|GCS_RESULTCLAUSE
  108 WM_IME_CHAR ch=U+6F22 漢
  109 WM_IME_CHAR ch=U+5B57 字
  110 WM_IME_ENDCOMPOSITION wparam=0x0 lparam=0x0
  111 WM_IME_NOTIFY wparam=0xF lparam=0x1404F7
  112 WM_IME_NOTIFY wparam=0x10E lparam=0x0
  113 WM_CHAR ch=U+0009
  114 WM_CHAR ch=U+6F22 漢
  115 WM_CHAR ch=U+5B57 字
  116 WM_KEYUP vk=0x09 VK_TAB scan=0x0F up
  ```

- 読み取り:
  - 未解決の 1: Tab は元の `WM_KEYDOWN(VK_TAB)` として届く（案A の下で。`VK_PROCESSKEY` にならない）。
  - 未解決の 3: Test 段の `TF_ES_SYNC | TF_ES_READWRITE` の書き込みは通る（確定の結果が出ている）。
  - 未解決の 4: 確定の結果（`WM_IME_COMPOSITION`・`WM_IME_CHAR`・`WM_IME_ENDCOMPOSITION`）は、キーの `WM_KEYDOWN` が窓に配られた**後**に、post を通らない send で届く（番号が続き、間に posted の `WM_CHAR` が挟まらない）。`WM_IME_CHAR` から `DefWindowProcW` が作る `WM_CHAR`（114・115）は、`TranslateMessage` が先に積んだ Tab の `WM_CHAR`（113）の後ろに並ぶ。Scintilla は Enter・Tab を `WM_KEYDOWN` で、確定を `WM_IME_COMPOSITION` で処理するので、改行・タブが語の前に入る。
  - 案B の見込み: キーを食べ、元のキーを post で同じ窓へ返せば、窓はメッセージの列から post を取り出す前に send を処理するので、確定の結果が先・キーが後に並ぶ見込み。ただし CUAS が確定の結果を send する時点と、TIP が post する時点の前後は実測が要る（TextVN はメッセージ専用窓を数回経由させて後ろに回している）。
- 利用者の裁定（2026-12-11、原文）: 「(1) 案B を実装するが、corvusSKKのIMM32用実装とか参考にならんだろうか」
- CorvusSKK（https://github.com/nathancorvussolis/corvusskk 、2026-12-11 の master を読んだ）は参考にならない:
  - `imcrvtip/` に `TF_SS_TRANSITORY`・CUAS の compartment・`PostMessage`・`SendInput`・`VK_PROCESSKEY` の扱いが無い（TIP 側。`SendInput` は辞書管理の別プロセス `imcrvmgr` の文字の検索の窓だけ）。
  - `KeyEventSink.cpp` の `_IsKeyEaten` は、composition 中のキーを Test 段・本番段とも同じ答えで食べる。`KeyHandlerControl.cpp` の `SKK_ENTER` は `_HandleCharReturn`（確定して composition を終えるだけ）で、Enter をアプリへ届けない。つまり「Enter は確定だけ」（案D と同じ型）を全ての文脈で採っており、確定の後にキーを届ける問題が起きない作りになっている。
  - Sekka は libsekka の判定（確定してから素通し）と Linux の振る舞いに合わせるので、この型は採らない（採れば案D）。
