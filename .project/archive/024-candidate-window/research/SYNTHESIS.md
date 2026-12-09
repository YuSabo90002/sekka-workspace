# Synthesis

<!-- Written by the decider role for milestone M024 (candidate-window). The planner treats Decisions as settled.
     Program-level decisions live in .project/SYNTHESIS.md and are cited under Settled, never rewritten. -->

## Settled

- Lane と進み方 — Lane: milestone。RESEARCH の問いは1つ（ガイドの置き場所）で、stack・pitfalls は skip（INTENT.md「Lane」、research/RESEARCH.md「Dispatch」）
- C ABI の既存関数 — 形と意味を変えず、足すだけ（INTENT Scope: out・N6、CHARTER veto 2、憲章「FFI境界規約」）
- 判断の置き場所 — ページの先頭・件数・総ページ・現在ページ・i 番目のラベル・UI からの次／前ページ（B5・B6）、sticky・ヒントのキーの (keysym, modifiers) 設定と修飾付きを 0 に落とす判断（B4）は libsekka の新しい関数に移す。選択キーの文字列は libsekka に渡したものだけを使う（program SYNTHESIS「libsekka へ移す判断の範囲と C ABI の足し方」、INTENT Scope: in）
- プリエディットの状態の問い合わせ関数を libsekka に足す — Q1「足す」（INTENT「Define rulings」、evidence-codebase.md § 表示属性の「入力中」と「変換対象」を分ける状態を C ABI から読む関数が無い）
- fcitx5-sekka の乗り換え — M023 の `sekka_context_set_trigger_keys`・`sekka_context_handle_key` と上の関数へ乗り換え、変換キーの判定・SandS の Space の先回し・`space_is_trigger`・sticky とヒントのキーの落とし方・ページとラベルの組み立てを `fcitx5-sekka/src/` から消す。手書きの宣言（`sekka.h`）を同じ task で足す。守りは既存の E2E を期待値を変えずに通すこと（INTENT SC6・N5、program SYNTHESIS 同上）
- 候補ウィンドウの描き方 — TIP のプロセス内の自前の Win32 ポップアップ（owned window、`ITfContextView::GetWnd` 失敗なら `GetFocus` を owner、`WS_EX_TOOLWINDOW | WS_EX_TOPMOST | WS_EX_NOACTIVATE`、GDI、DPI 非宣言）、`EVENT_OBJECT_IME_SHOW`／`HIDE`／`CHANGE`、`ITfCandidateListUIElement`（＋Behavior）を `BeginUIElement` で届け出て pbShow が FALSE なら描かない（program SYNTHESIS「候補ウィンドウの描き方」、INTENT Scope: in・N4）
- 候補の改変禁止 — TIP とサーバは libsekka の候補・ページ・ラベルをそのまま写し、並べ替え・絞り込みをしない（憲章 III、CHARTER veto 3、INTENT N1）
- 表示属性 — `GUID_PROP_ATTRIBUTE` に入力中と変換対象の少なくとも2種。`ITfDisplayAttributeProvider` とカテゴリ `GUID_TFCAT_DISPLAYATTRIBUTEPROVIDER`・`GUID_TFCAT_TIPCAP_UIELEMENTENABLED` の登録を足す（INTENT Scope: in、program SYNTHESIS「TSF の最小構成と参照実装」、evidence-codebase.md § TIP には表示属性・UIElement・候補ウィンドウの土台が無く）
- edit session の使い分け — キー処理の中は `TF_ES_SYNC`、キー処理の外で文書を触るときは `TF_ES_ASYNCDONTCARE`（program SYNTHESIS「TSF の最小構成と参照実装」、evidence-domain.md § 表示属性を付けるにも composition の文字を書き換えるにも read/write の edit session が要り）
- Windows のヒントのキー — M026 まではサーバの定数 `;` を接続ごとに libsekka に渡す。libsekka の新しいコンテキストの既定（ヒント無効）は変えない（Q2、INTENT SC3・N7）
- プロトコルの版 — `PROTOCOL_VERSION` を 2 に上げ、サーバは版 1 の `Hello` に `Response::Error` を返し、TIP はそれを M023 の「つながらない」知らせとして見せる（INTENT Scope: in・E14、evidence-codebase.md § パイプのプロトコルは commit・preedit・cursor しか運ばず）
- 手確認での入れ替え — TIP とサーバは同じ artifact から入れ替える旨を手順書の準備に書くだけ（Q5、INTENT E14）
- 版上げ — milestone の最後の task で `tools/bump_version.py` を使い、libsekka・fcitx5-sekka の版と要求版、`windows-sekka/Cargo.lock` の sekka の版を合わせる（`bump_version.py` にその処理を足す）。windows-sekka の git 依存のタグ `v0.13.0` は据え置く（Q3、INTENT SC8・N9、evidence-codebase.md § 版上げのコマンドは windows-sekka の Cargo.lock を書き換えず）
- libsekka の README — 日英に C ABI の節を新設し、M024 で足す関数と M023 の4関数を同じ内容で書く（Q4、INTENT SC8）
- 範囲外 — 単語登録の表示（M025）、選択キー・配置・ヒント／sticky のキーの設定（M026）、Direct2D／DirectWrite、UIA、公開ミラーへの push とタグの書き換え（M028）、x86・ストアアプリ（M025）、インストーラ・計測（M027）（INTENT Scope: out）
- 自動テストの層 — libsekka の `capi.rs` 単体テスト、windows-sekka の Linux で走る単体テスト（置き場所の純粋関数など）、`windows-latest` でのサーバの統合テスト（打鍵列）をゲートにし、TSF のテスト用ホストは記録だけ（program SYNTHESIS「自動テストの方法」、INTENT Constraints「前提 A7」）
- サーバは判断をしない — サーバは libsekka の C ABI を呼んで結果を詰めるだけ（`windows-sekka/server/src/session.rs:5-9` の doc、憲章「責務分離」）
- Linux 版の見た目 — fcitx5-sekka のプリエディットは書式なし1区間のままで、表示属性の区別は Windows だけに足す（INTENT SC6 の「挙動を変えない」、evidence-codebase.md § 表示属性の「入力中」と「変換対象」を分ける状態を C ABI から読む関数が無い）
- Review panel・Finding skeptics — off（INTENT.md）

## Decisions

### リアルタイムのガイドの置き場所（fcitx5 の auxUp に当たるもの）

- **Decision**: ガイド（`sekka_context_get_guide` の `[日本語]`）は composition に入れず、候補ウィンドウと同じ作りの自前のポップアップ（owned window・`WS_EX_TOOLWINDOW | WS_EX_TOPMOST | WS_EX_NOACTIVATE`・GDI・DPI 非宣言・`EVENT_OBJECT_IME_SHOW`／`HIDE`／`CHANGE`）に出す。composition には利用者の入力だけを置く。位置はキー処理の同期 edit session の中で composition の範囲の `GetTextExt` から取る（下の「置き場所の決め方」と同じ純粋関数）。ガイドと候補ウィンドウは libsekka が同時に出さない（選び直し中はガイドが空）ので、窓は1つのクラスを共有してよく、同時に2枚出して重ねることはしない。
- **Runner-up**: composition の中にガイドを足し、別の表示属性を付ける（CorvusSKK の注釈・動的補完の形）。落ちた理由: composition の文字は文書の文字で、打ち切りやフォーカス移動の瞬間に消し損ねるとアプリに残り、M023 の `OnCompositionTerminated` → `finalize_for_reset` で確定されうる。ガイドに当たる `TF_DA_ATTR_INFO` の区分が無く見分けの保証が無い。時間で消すたびにタイマーから非同期の edit session で文書を書き換えることになり E8 の危険がそのまま乗る。「両方」案は同じ危険を抱えたうえで実装が倍になる。
- **Evidence**: evidence-domain.md § composition の文字列は文書の文字列で、composition が外から打ち切られても TSF は文字を消さない; evidence-domain.md § TF_DA_ATTR_INFO には入力中・変換対象の区別はあるが、ガイドや注釈に当たる区分が無く、描き方はアプリに任される; evidence-domain.md § 表示属性を付けるにも composition の文字を書き換えるにも read/write の edit session が要り、キー処理の外では非同期になる; evidence-domain.md § Microsoft の IME 要件は IME の窓を owned window にし、表示・非表示・移動で EVENT_OBJECT_IME_* を出し、窓同士を重ねないことを求める; evidence-similar.md § Mozc は打鍵中の候補（サジェスト）・用例（infolist）・モード表示をすべて文書の外の窓に出し、UIElement の種類を分けて届け出る; evidence-similar.md § CorvusSKK の入力モードの表示（時間で消える小窓）は別の自前のポップアップで、Win32 のタイマーで自分を消し、文書は書き換えない。UILess では出さない; evidence-similar.md § windows-chewing-tsf（Rust）と PIME は、時間で消える知らせを自前のポップアップに出し、窓のタイマーで消す; evidence-similar.md § 比べる基準 — fcitx5-sekka は今、ガイドを auxUp だけに出し
- **Confidence**: high

### ガイドを時間で消す仕組み

- **Decision**: サーバは各応答にガイドの文字列と `sekka_context_guide_remaining_ms` の値を入れて返す。TIP はガイドを出すときにポップアップの HWND に `SetTimer` を張り（M023 の `tsf/notice.rs` と同じ WM_TIMER の形）、残り時間が過ぎたら窓を隠し `EVENT_OBJECT_IME_HIDE` を出すだけにする。文書は書き換えないので、ガイドを消すための edit session は張らない。次の打鍵の応答が来たら、その応答のガイド（空なら隠す）と残り時間でタイマーを張り直す。フォーカスが移った・composition が終わったときは同じ窓を隠してタイマーを止める（E8: どの文脈も書き換えない）。libsekka は残り時間を切り上げて返し、パイプの往復の分だけ TIP のタイマーは遅れて鳴るので、期限より前に消えることはない。
- **Runner-up**: タイマーが鳴ったらサーバへ新しい要求（ガイドの取り直し）を送り、返ったガイドと残り時間で描き直す（fcitx5-sekka の `syncGuideTimer` の形）。落ちた理由: 鳴るのが期限の後と保証されているので取り直しても常に空が返るだけで、アプリの UI スレッドのタイマーからパイプの同期の往復（予算 100ms）と要求の種類を1つ増やす。
- **Evidence**: evidence-similar.md § windows-chewing-tsf（Rust）と PIME は、時間で消える知らせを自前のポップアップに出し、窓のタイマーで消す（PIME はサーバが文字列と表示時間を応答で返す）; evidence-similar.md § CorvusSKK の入力モードの表示（時間で消える小窓）は別の自前のポップアップで、Win32 のタイマーで自分を消し、文書は書き換えない; evidence-codebase.md § TIP のキーの経路は完全に同期で、TIP にはタイマーも非同期の edit session の発行元も無い; evidence-domain.md § 表示属性を付けるにも composition の文字を書き換えるにも read/write の edit session が要り、キー処理の外では非同期になる; `libsekka/src/capi.rs` の `sekka_context_guide_remaining_ms` の doc（切り上げ、D-229）
- **Confidence**: high

### UILess のアプリでのガイドの扱い

- **Decision**: ガイドのポップアップは出す前に `ITfToolTipUIElement`（`GetString` がガイドの文字列を返す）として `ITfUIElementMgr::BeginUIElement` で届け出、文字列が変わったら `UpdateUIElement`、消すときに `EndUIElement` を呼ぶ。pbShow が FALSE なら窓を作らず描かない（N4 をガイドにも当てる）。UILess のアプリは文字列を取って自分で描くか、何もしないかを選べる。候補ウィンドウと同じく、描くかどうかの判定は pbShow を正とし、`ITfThreadMgrEx::GetActiveFlags` の `TF_TMF_UIELEMENTENABLEDONLY` を補助に見てよい（planner の裁量）。
- **Runner-up**: 中身の無いプレーンな `ITfUIElement` として届け出る（windows-chewing-tsf・CorvusSKK のモード表示の形）。pbShow に従う点は同じだが、アプリが文字列を取れないので UILess では必ず見えなくなる。ToolTip なら同じ費用で文字列を渡せるので落ちた。届け出ない案（azooKey・PIME）は UILess の上に描いて N4 と食い違うので論外。
- **Evidence**: evidence-domain.md § UIELEMENTENABLED の TIP は候補ウィンドウに限らず「どの UI も」ITfUIElementMgr を通して出さなければならない; evidence-domain.md § pbShow が FALSE のとき TIP は描かず、アプリは知らない種類の UI 要素に FALSE を返してよい; evidence-domain.md § 中身をアプリに渡せる定義済みの型は ITfReadingInformationUIElement と ITfToolTipUIElement で、後者は Mozc がモードの indicator に使っている; evidence-domain.md § TIP は UILess のスレッドかどうかを GetActiveFlags で知れる; evidence-similar.md § Mozc のモード表示の窓は、その ToolTip の UIElement の pbShow を描画の判定に使っていない; evidence-similar.md § azooKey-Windows はモード表示を別プロセスの窓に出し、TSF の UIElement を一切届け出ない
- **Confidence**: medium — UILess のアプリが手元に無く、ToolTip の UIElement をアプリがどう扱うかの実例も無い。コードで pbShow FALSE なら描かないことを最終レビューが確かめる（N4）

### M025 の単語登録の読みとプロンプトの置き場所（この milestone で決めて M025 が流用する）

- **Decision**: 登録の読みは利用者の入力なので composition に置き、入力中の表示属性を付ける。プロンプトと組み立て中の語はガイドと同じポップアップのクラスに出す（fcitx5-sekka の「読み＝client preedit、プロンプトと語＝auxUp／パネル」と同じ分け方）。UILess での登録の表示の具体（CorvusSKK のように候補リストの UIElement の1件として渡すか、ToolTip か）は M025 が決める。M024 はポップアップを「候補の一覧」と「1行の文字列（ガイド）」の2つの中身を持てる形にしておくだけで、登録の表示は作らない。
- **Runner-up**: 読みもプロンプトもポップアップに出し composition を空にする。読みは利用者が打った文字で、Linux 版と見え方が変わり、CorvusSKK・fcitx5-sekka の実証済みの分け方から外れるので落ちた。プロンプトを composition に入れる案は上のガイドと同じ理由で落ちた。
- **Evidence**: evidence-similar.md § CorvusSKK の単語登録は「両方」— 読みは composition（表示属性付き）に残し、`[登録] 読み：語|` は候補ウィンドウ（同じ自前のポップアップ）に描く; evidence-similar.md § CorvusSKK は UILess では登録の文字列を ITfCandidateListUIElement の「1件の候補」としてアプリに渡し、自前の窓を作らない; evidence-domain.md § fcitx5-sekka ではガイドとプロンプトは auxUp に、登録の読みは下線付きの client preedit に出しており、文書に入る文字と入らない文字を分けている
- **Confidence**: medium — M025 で実際に作るまで確かめられない。M024 の範囲で作るのはポップアップの2種の中身までで、登録の表示は作らない（INTENT Scope: out）

### プリエディットの状態の問い合わせ関数の形

- **Decision**: libsekka に `c_int` を返す関数を1つ足す（名前は `sekka_context_` 接頭辞で planner が決める）。0 = プリエディットが空、1 = 入力中（ローマ字・かなを打っている）、2 = 変換対象（第1候補の表示中、または選び直し中）。NULL・パニックは 0。判定は Rust 側の `ConversionState` と `has_staged_candidate()`（`last_commit`）から libsekka の中で行い、サーバはこの値をそのままプロトコルに載せ、TIP は 1 → `TF_ATTR_INPUT`、2 → `TF_ATTR_TARGET_CONVERTED` の表示属性に写すだけにする。プリエディット全体に1つの属性を付ける（区間の分割はしない）。
- **Runner-up**: サーバか TIP が既存の `sekka_context_get_candidate_count` などから状態を推し量る。第1候補の表示中（候補ウィンドウ無し）を外から判別できず、サーバに判断を置くことになり責務分離に反するので落ちた。区間ごとの属性を返す関数は、入力中と変換対象が1つのプリエディットに混ざる場面が現状の libsekka で確かめられておらず、TF の2種で SC4 を満たせるので過剰として落ちた。
- **Evidence**: evidence-codebase.md § 表示属性の「入力中」と「変換対象」を分ける状態を C ABI から読む関数が無い; evidence-domain.md § TF_DA_ATTR_INFO には入力中・変換対象の区別はあるが、ガイドや注釈に当たる区分が無く、描き方はアプリに任される; evidence-similar.md § SampleIME には補助表示（ガイド・ツールチップ）が無く、表示属性は「入力中」「変換済み」の2種
- **Confidence**: medium — 第1候補の表示中にプリエディットへローマ字を打ち足した直後など、状態の境目は wave 1 の `capi.rs` の単体テストで確かめる

### パイプのプロトコル版 2 の形

- **Decision**: 1要求1応答のまま、`Output` に「表示の全体のスナップショット」を足す: 候補のページ（無ければ省略。ページの候補の文字列・各ラベル・ページ内の選択位置・現在ページ・総ページ・ページ先頭の絶対 index）、ガイド（文字列と残り時間 ms。空なら省略）、プリエディットの状態（上の関数の値）。TIP は差分を持たず、毎回の応答をそのまま描く。`Request` に候補のクリック（サーバが返したページ先頭とページ内の位置から得た絶対 index を送り、サーバは `sekka_context_select_candidate` と `sekka_context_confirm_candidate` を呼んで、確定を `Output` で返す）を足す。UI からのページ送りの要求は SC に無いので足さない（Ctrl-N・Ctrl-P はキーとして届く）。これらの値はすべてサーバが libsekka の関数の結果から詰め、サーバも TIP も計算しない。
- **Runner-up**: 差分（候補の追加・選択の移動など）を送るイベント型のプロトコル。TIP に状態を持たせることになり、M023 の「1要求1応答、TIP は写すだけ」と食い違い、取りこぼしの不整合が起きうるので落ちた。
- **Evidence**: evidence-codebase.md § パイプのプロトコルは commit・preedit・cursor しか運ばず、候補・ページ・ラベル・ガイド・状態の項目が無い; evidence-similar.md § windows-chewing-tsf（Rust）と PIME は、時間で消える知らせを自前のポップアップに出し、窓のタイマーで消す（PIME の応答の JSON に `showMessage {message, duration}`）; evidence-domain.md § UILess の候補リストはスクロールでなくページ送りで動くべきとされる; `fcitx5-sekka/src/sekkacandidatelist.cpp:22-26,103-110`（クリックは絶対 index で select する）
- **Confidence**: high

### 候補ウィンドウ・ガイドの置き場所の決め方と GetTextExt が使えないときの代わり

- **Decision**: キー処理の同期 edit session の中で composition の範囲に `ITfContextView::GetTextExt` を呼び、矩形の下に出し、入らなければ上に出し、`MonitorFromRect` の作業領域に収める（E2）。`GetTextExt` が失敗（`TS_E_NOLAYOUT`・`TF_E_NOLOCK`）か `{0,0,0,0}` を返したときは、M023 の `tsf/notice.rs` と同じ順（`GetGUIThreadInfo` のキャレット → 所有ウィンドウの左上 → マウスの位置）で基準の矩形を取る。基準の矩形・窓の大きさ・作業領域から位置を出す部分は OS 非依存の純粋関数にし、Linux で単体テストする（右端・下端・複数モニタの境目）。
- **Runner-up**: 代わりの経路を持たず、失敗したら出さない。候補が選べなくなりサイレント障害に近く（憲章 III）、Edge とメモ帳で `GetTextExt` の値が違う恐れ（INTENT Risks）に備えられないので落ちた。
- **Evidence**: evidence-domain.md § GetTextExt は読み取りの edit cookie を要し、見えないときは {0,0,0,0}、レイアウトが無いときは TS_E_NOLAYOUT を返す; evidence-codebase.md § TIP には表示属性・UIElement・候補ウィンドウの土台が無く、知らせのポップアップの位置は `GetTextExt` でなくキャレットから取る; evidence-similar.md § windows-chewing-tsf（Rust）と PIME は、時間で消える知らせを自前のポップアップに出し、窓のタイマーで消す（位置は選択範囲の矩形から）
- **Confidence**: medium — Edge とメモ帳で実際に返る矩形は手確認でしか分からない（SC1・SC5 の手順書の行で確かめる）

## For the planner

- **Wave-1 blockers**: (1) libsekka の新しい関数（ページ・ラベル・UI のページ送り・sticky／ヒントの (keysym, modifiers) 設定・プリエディットの状態）を `capi.rs` に足し、fcitx5-sekka の今の C++ の結果（`sekkacandidatelist.cpp`・`applyKeyOptions`）と同じ値になることを単体テストで先に固める（E1・E12・E13、境目は候補 0・1・7・8・14・15 件と最後のページ）。fcitx5-sekka の乗り換えより前に置き、ずれは libsekka 側で合わせる。(2) `set_key_options` と `set_trigger_keys` の呼ぶ順で `space_is_trigger` がどちらになるか（後勝ち、`capi.rs:2234-2236`）を乗り換えの前に確かめる（SandS＋Space）。(3) Windows の CI を回す使い捨てのブランチと draft PR と push の許可の手順を plan の前に決める（LESSONS 023）。(4) プリエディットの状態の値の境目（第1候補の表示中に打ち足した直後など）を capi のテストで確かめる。
- **Walking skeleton**: libsekka のページ・ラベル・状態の関数 → サーバがプロトコル版 2 の `Output` に候補のページ・ガイド・状態を詰める → サーバの統合テストで `Kanji` Ctrl-J Ctrl-J の打鍵列がページとラベル `asdfjkl` を返す → TIP が同期の edit session の中で `GetTextExt` を取り、GDI のポップアップに候補を写して `ITfCandidateListUIElement` を届け出る → ラベルのキーで確定。表示属性・ガイド・クリック・ヒントはこの一本道に足す。fcitx5-sekka の乗り換えは Windows の一本道と独立に並べてよい（files が重ならない）。
- **Pitfalls → tasks**: (a) LESSONS 010・013 — fcitx5-sekka の乗り換えの task の files は、置き換える動き（ページの組み立て・UI のページ送り・変換キーの判定・SandS の Space・sticky／ヒントの落とし方）を打鍵する GoogleTest（`candidate_list_test.cpp`・`selection_keys_test.cpp` など）と E2E（`test_candidate_paging.py`・`test_candidate_ui.py`・`test_sands_sticky.py`・`test_config_trigger_key.py`・`test_hint_narrowing.py` など）を grep の当たりでなく打鍵の箇所から探して並べる。E2E の期待値は書き換えない（N5）。(b) LESSONS 022 — task の Verify でファイル全体を `cmp` しない・base からの変更を自分の files に限らない（`sekka.h`・`capi.rs`・`protocol/src/lib.rs`・README・`bump_version.py` は複数の task が触る）。(c) LESSONS 023 — Windows のゲートは `windows-latest` だけなので、Windows の task の Verify と wave の確認は使い捨てのブランチの CI の run を証拠にする。commitlint が pipeline の件名を通すことも確かめる。(d) LESSONS 023 — 手順書の期待値（候補の並び・ヒントの結果・BackSpace の結果）は libsekka の C ABI かサーバの統合テストで一度確かめてから書く。最終レビューの前に作者の記録（PR のコメントの表）を揃える。(e) program SYNTHESIS の Pitfalls (l) — `RefCell` の借用を TSF の呼び返し（`BeginUIElement`・`RequestEditSession`・`NotifyWinEvent`）をまたいで保たない（候補ウィンドウ・ガイドの TIP の task）。(f) E8 — フォーカスの移動・composition の終わり・`OnCompositionTerminated` でガイドと候補の窓を隠しタイマーを止める。タイマーは文書に触れない（ガイドの TIP の task）。(g) E14 — 版 1 の `Hello` への Error と、TIP がそれを知らせとして見せることをサーバの統合テストに入れる（プロトコルの task）。(h) N1・N2 — TIP とサーバに並べ替え・絞り込み・文字列のログ出力を入れない（全 Windows の task）。(i) サーバの統合テストのテスト用辞書に 8 件以上の候補を持つ読みと `かんどう`・`あいだ` を足す（evidence-codebase.md § Windows のサーバの統合テストは KEYSTROKE_TABLE の5行と接続の分離だけ）。(j) 版上げの task は最後に置き、`windows-sekka/Cargo.lock` を `bump_version.py` で合わせて Windows の CI を `--locked` で通す（SC8）。

- ガイドと候補ウィンドウが同時に出ないこと（libsekka の `guide_text_at` は入力中の状態でしかガイドを返さない）を、サーバの統合テストで「版 2 の応答にガイドと候補のページが同時に入らない」として確かめる（作者の問い「ポップアップと候補選択のポップアップって干渉しない?」2026-12-09 への答えを将来の変更から守る）。

## User rulings

- Q1 プリエディットの状態の問い合わせ関数 → 「足す」（2026-12-09、INTENT）
- Q2 Windows のヒントのキーの既定 → 「サーバの定数」（2026-12-09、INTENT）
- Q3 版上げと windows-sekka のタグ → 「Cargo.lock を合わせタグは据え置き」（2026-12-09、INTENT）
- Q4 README の C ABI の節 → 「4関数も入れる」（2026-12-09、INTENT）
- Q5 プロトコル版の混在 → 「手順書だけ」（2026-12-09、INTENT）
- Edge・Prohibitions → 「承認（E1〜E15・N1〜N9 は推奨どおり）」（2026-12-09、INTENT C1）
- INTENT の Scope: in の「残り時間のタイマーと非同期の edit session で消す」と決定（ガイドはポップアップ、窓のタイマーで隠す）の食い違い → 「1（ガイドはポップアップのタイマーで隠す。非同期の edit session は使わない）」（2026-12-09、INTENT C2）。決定「ガイドを時間で消す仕組み」はこのとおりで変更なし

## Still unknown

- Edge とメモ帳で `GetTextExt` が返す矩形と、候補ウィンドウが離れた場所に出ないか — 手確認の行で確かめる（accept risk、代わりの経路は決定済み）
- UILess のアプリでの候補リストと ToolTip の UIElement の扱い — 手元に UILess のアプリが無いので、pbShow FALSE なら描かないことを最終レビューがコードで確かめる（accept risk、N4）
- プリエディットの状態の境目（第1候補の表示中に打ち足した直後、ヒントの入力中）— wave-1 の `capi.rs` の単体テストで確かめる
- fcitx5-sekka の乗り換えで `set_key_options` と `set_trigger_keys` の後勝ちが `space_is_trigger` を変えないか — wave-1 で確かめる
- 第2候補以降の文字種（Ctrl-U など）が Windows の実機で今の経路のまま写るか（evidence-codebase.md の confidence medium の finding）— サーバの統合テストの打鍵列で先に確かめる（wave-1 か walking skeleton の task）
