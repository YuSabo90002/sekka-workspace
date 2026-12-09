---
id: T004
title: TIP に自前の候補ウィンドウ（owned window・GDI・GetTextExt の近くに置く純粋関数・EVENT_OBJECT_IME_*・ITfCandidateListUIElement）とクリックでの確定を足し、プロトコル版 2 の表示のスナップショットを写す
wave: 2
deps: [T003]
status: done
agent: build_T004
base: 90b0177f66777ba9f368e0b926e8f34849aaf51a
worktree: null
task_branch: null
files:
  - windows-sekka/Cargo.toml
  - windows-sekka/Cargo.lock
  - windows-sekka/tip/Cargo.toml
  - windows-sekka/tip/src/lib.rs
  - windows-sekka/tip/src/client.rs
  - windows-sekka/tip/src/placement.rs
  - windows-sekka/tip/src/register.rs
  - windows-sekka/tip/src/tsf/mod.rs
  - windows-sekka/tip/src/tsf/edit.rs
  - windows-sekka/tip/src/tsf/notice.rs
  - windows-sekka/tip/src/tsf/popup.rs
  - windows-sekka/tip/src/tsf/candidate_ui.rs
  - windows-sekka/tip/tests/client.rs
---

# T004 — TIP に自前の候補ウィンドウ（owned window・GDI・GetTextExt の近くに置く純粋関数・EVENT_OBJECT_IME_*・ITfCandidateListUIElement）とクリックでの確定を足し、プロトコル版 2 の表示のスナップショットを写す

## Context

M023 の TIP（`windows-sekka/tip`）は `OnTestKeyDown` で `TestKey`、`OnKeyDown` で `ProcessKey` を送り、返った commit・preedit・cursor を同期の edit session で composition に書くだけで、候補ウィンドウ・UIElement・`GetTextExt` の土台が無い（evidence-codebase.md § TIP には表示属性・UIElement・候補ウィンドウの土台が無く）。program SYNTHESIS「候補ウィンドウの描き方」と milestone SYNTHESIS の決定で、候補ウィンドウは TIP のプロセスの中の自前の Win32 ポップアップ（owned window、`ITfContextView::GetWnd` 失敗なら `GetFocus` を owner、`WS_EX_TOOLWINDOW | WS_EX_TOPMOST | WS_EX_NOACTIVATE`、GDI、DPI 非宣言）にし、表示・非表示・移動で `EVENT_OBJECT_IME_SHOW`／`HIDE`／`CHANGE` を出し、`ITfCandidateListUIElement`（＋Behavior）を `BeginUIElement` で届け出て pbShow が FALSE なら描かない。位置はキー処理の同期 edit session の中で composition の範囲の `GetTextExt` から取り、矩形の下、入らなければ上に出し、`MonitorFromRect` の作業領域に収める。`GetTextExt` が失敗（`TS_E_NOLAYOUT`・`TF_E_NOLOCK`）か `{0,0,0,0}` なら、M023 の `windows-sekka/tip/src/tsf/notice.rs` と同じ順（`GetGUIThreadInfo` のキャレット → 所有ウィンドウの左上 → マウスの位置）で基準を取る（milestone SYNTHESIS「候補ウィンドウ・ガイドの置き場所の決め方」）。並べる内容はサーバが libsekka の関数で組み立てたプロトコル版 2 の `CandidatePage`（T003）で、TIP は並びを変えずに描く。候補のクリックは `Request::Click` で確定する。ポップアップはガイド（T007）と同じ1つのクラスで、「候補の一覧」と「1行の文字列」の2つの中身を持てる形にする（milestone SYNTHESIS「M025 の単語登録の読みとプロンプトの置き場所」。libsekka はガイドと候補を同時に出さないので、2枚を重ねることはしない）。

## Approach

- 判断は OS 非依存の層に置き Linux で単体テストし、TSF の層は写すだけ（M023 の作り、`windows-sekka/tip/src/lib.rs` の doc）:
  - `windows-sekka/tip/src/placement.rs`（新、全 OS）: Interface contract の `Rect` と `popup_position`。基準の矩形の下に出し、作業領域の下端を越えるなら上に出し、右端・左端・上端も作業領域に収める。単体テストは名前の頭 `e2_`（画面の右端・下端・上下どちらにも入らない高さ・複数モニタの境目（作業領域の左上が負の座標）、E2）。
  - `windows-sekka/tip/src/client.rs`: Interface contract の `Edit.state`・`View`・`KeyAction.view`・`Client::click`。`View` は毎回サーバの応答のスナップショットをそのまま入れ（候補のページ・ガイドを並べ替えない・絞らない・作らない）、サーバに届かないとき（`fall_back`）と `reset` の後は既定（何も出さない）。`Edit` はプリエディット・カーソル・状態のどれかが変わったか確定があるときに出す（今の `apply` の規則に状態を足す）。`Client::click` は `Request::Click` を1つ送り、応答を `process_key` と同じ形の `KeyAction`（`eaten: false`）にする。時間の予算は1キーと同じ `KEY_BUDGET`。版の違う `Hello`（`Response::Error`）はいまの `ensure_connected` のとおり「つながらない」知らせになる。
- TSF の層（Windows だけ）:
  - `windows-sekka/tip/src/tsf/popup.rs`（新）: ポップアップの窓（1つのクラス、thread_local の HWND、owned window、`WS_EX_TOOLWINDOW | WS_EX_TOPMOST | WS_EX_NOACTIVATE`、`WM_MOUSEACTIVATE` に `MA_NOACTIVATE`、GDI で描く、DPI awareness の API を呼ばない）。中身は Interface contract の `Content`（候補の一覧は縦に、各行に libsekka のラベルと候補、選択位置を強調、現在ページ／総ページ。1行の文字列はそのまま1行）。表示で `EVENT_OBJECT_IME_SHOW`、中身の変更・移動で `EVENT_OBJECT_IME_CHANGE`、非表示で `EVENT_OBJECT_IME_HIDE` を `NotifyWinEvent` で出す。候補の行のクリック（`WM_LBUTTONUP` など）は、その行の絶対 index（`first_index + position`）を TextService に渡す（クリックでアプリのウィンドウを非アクティブにしない、N3・SC5）。`windows-sekka/tip/src/tsf/notice.rs` の作り（窓の作り方・キャレットからの位置）は流用してよく、基準の取り方の共通の関数を `notice.rs` から括り出してよい（知らせの見た目と動きは変えない）。
  - `windows-sekka/tip/src/tsf/candidate_ui.rs`（新）: `ITfCandidateListUIElement` と `ITfCandidateListUIElementBehavior` の COM オブジェクト。`GetCount`・`GetString`・`GetSelection`・`GetPageIndex`・`GetCurrentPage` などは今の `CandidatePage` をそのまま答える（ページは1つの `CandidatePage` を1ページとして答えてよい）。候補ウィンドウを開くとき `ITfUIElementMgr::BeginUIElement`、中身が変わったら `UpdateUIElement`、閉じるとき `EndUIElement`。pbShow が FALSE なら自前の窓を作らず描かない。`ITfThreadMgrEx::GetActiveFlags` の `TF_TMF_UIELEMENTENABLEDONLY` は補助に見てよい。Behavior の `SetSelection`・`Finalize`・`Abort` は既存の要求（`Click`、または Esc のキーと同じ `ProcessKey`）に写すか `E_NOTIMPL` を返し、TIP に新しい判断を置かない。
  - N4（judgment、SC1）: Must not「UILess のアプリ（`ITfCandidateListUIElement` で pbShow が FALSE）の上に自前の候補ウィンドウを重ねて描く」。Detail「pbShow が FALSE なら自前のウィンドウを描かないことを最終レビューがコードで確かめる（UILess のアプリが手元に無いため）」。
  - `windows-sekka/tip/src/tsf/edit.rs`: キー処理の同期 edit session（`Op::Write`）の中で、書いた後の composition の範囲に `ITfContextView::GetTextExt` を呼んで基準の矩形を取り、TextService に返す（失敗・`{0,0,0,0}` は上の代わりの順）。クリックの確定（キー処理の外）は `TF_ES_ASYNCDONTCARE | TF_ES_READWRITE` の edit session で書く（Settled「edit session の使い分け」）。
  - `windows-sekka/tip/src/tsf/mod.rs`: `process_key` と `click` の後に `KeyAction.view.candidates` をポップアップと UIElement に写す（`Some` なら開く・更新、`None` なら閉じる）。フォーカスが移った（`OnSetFocus` で別の文書・`OnKillThreadFocus`）・composition が終わった（`OnCompositionTerminated`・`finish_composition`）・`Deactivate` のときは候補ウィンドウを閉じて UIElement を終える（どの文脈も書き換えない）。`View.guide` の表示は T007（この task では無視してよいが、`View` から落とさない）。
  - program SYNTHESIS Pitfalls (l): `RefCell` の借用を TSF の呼び返し（`BeginUIElement`・`RequestEditSession`・`NotifyWinEvent`・窓の手続き）をまたいで保たない（`windows-sekka/tip/src/tsf/mod.rs` の6〜9行目の doc の規則）。
  - `windows-sekka/tip/src/register.rs`: カテゴリ `GUID_TFCAT_TIPCAP_UIELEMENTENABLED` の登録と削除を足す。既存の3つ（`GUID_TFCAT_TIP_KEYBOARD`・`TIPCAP_IMMERSIVESUPPORT`・`TIPCAP_SYSTRAYSUPPORT`）は変えない。
  - `unsafe` は COM・Win32 の呼び出しの境界だけで各ブロックに `// SAFETY:`、COM のメソッドはパニックを捕まえて HRESULT にする（M023 の `guard`、憲章 原則 I）。
- N1（judgment、SC1）: Must not「候補ウィンドウが候補を並べ替える・絞り込む・省く（libsekka の結果を改変する）」。Detail「TIP とサーバが候補・ページ・ラベルを libsekka の関数の結果のまま写し、並べ替え・絞り込みのコードが無いことを最終レビューがコードで確かめる（憲章 III、CHARTER veto 3）」。
- N2（judgment、SC4）: Must not「候補・ガイド・プリエディットの文字列をファイル・ログ・ネットワークに出す」。Detail「TIP とサーバに打鍵や文字列を書き出すログ・ファイル出力・ネットワーク接続が無いこと（パイプとユーザー辞書の学習の書き込みだけ）を最終レビューが確かめる（M023 の N1 を引き継ぐ）」。TIP はファイルもレジストリも書かない（`regsvr32` の登録を除く）。
- N3（criterion SC5）: owned window・`WS_EX_NOACTIVATE`・クリックで活性化しない扱いをレビューがコードで見る。
- テスト（`windows-sekka/tip/tests/client.rs`、プロセス内のサーバで全 OS）: 名前の頭 `view_`（`Kanji` Ctrl-J Ctrl-J の `KeyAction.view.candidates` がサーバのページをそのまま持ち、`Edit.state` が `Converted`、ラベルのキーで確定し `view` が閉じる）、`click_`（`Client::click` で2件目が確定し `edit.commit` に入る）、`e14_version_error_`（版 1 しか話さない偽のサーバ（`Hello` に `Response::Error` を返す `Transport`）につなぐと、キーは素通しされ `SERVER_DOWN_NOTICE` が1回だけ出る）。M023 の既存のテスト（`e4_`・`e8_`・`e9_`・`e10_` など）は期待を変えずに通す。
- 手確認の手順書（`windows-sekka/docs/manual-check.md`）はこの task では変えない（T007 が M024 の確認の表を書く）。
- `windows-sekka/Cargo.toml`・`windows-sekka/tip/Cargo.toml` の windows crate の features は要る分だけ足す（`Win32_UI_Accessibility` など）。版（`=0.62.2`）は変えない。

## Interface contract

- crate `sekka-protocol`（T003 が定義し、T004・T007 の TIP が使う。版 1 からの変更点だけを示し、他は M023 のまま）:
  ```rust
  pub const PROTOCOL_VERSION: u32 = 2;

  pub enum Request {
      Hello { version: u32 },
      TestKey(KeyInput),
      ProcessKey(KeyInput),
      Reset,
      /// Commit the candidate at absolute `index` (CandidatePage::first_index + position)
      Click { index: u32 },
  }

  /// libsekka's preedit state: Empty = 0, Input = 1, Converted = 2
  #[derive(Debug, Clone, Copy, Default, PartialEq, Eq, Serialize, Deserialize)]
  pub enum PreeditState { #[default] Empty, Input, Converted }

  /// The shown page of the candidate window, exactly as libsekka built it
  #[derive(Debug, Clone, Default, PartialEq, Eq, Serialize, Deserialize)]
  pub struct CandidatePage {
      pub candidates: Vec<String>, // the candidates of the page, in libsekka's order
      pub labels: Vec<String>,     // same length as candidates, libsekka's labels as given ("a. ")
      pub selected: u32,           // position of libsekka's selected candidate on this page
      pub page: u32,               // current page, from 0
      pub page_count: u32,         // number of pages
      pub first_index: u32,        // absolute index of candidates[0]
  }

  /// The real-time guide and how long it stays
  #[derive(Debug, Clone, Default, PartialEq, Eq, Serialize, Deserialize)]
  pub struct Guide { pub text: String, pub remaining_ms: u32 }

  #[derive(Debug, Clone, Default, PartialEq, Eq, Serialize, Deserialize)]
  pub struct Output {
      pub eaten: bool,
      pub forward: bool,
      pub commit: String,
      pub preedit: String,
      pub cursor: u32,                       // UTF-8 byte offset in preedit
      pub state: PreeditState,               // new in version 2
      pub candidates: Option<CandidatePage>, // new in version 2; None when no candidate window
      pub guide: Option<Guide>,              // new in version 2; None when no guide
  }
  ```
  意味: `Output` は毎回、その要求の後の表示の全体（差分ではない）。`candidates` と `guide` が同時に `Some` になることは無い（libsekka は選び直し中にガイドを出さない）。`Request::Click` の応答は `Response::Output`（`eaten: false`・`forward: false`、確定した文字列が `commit`）。`TestKey` の応答は今のまま `Response::Verdict`。サーバは版 2 以外の `Hello` に `Response::Error` を返す。`Response`・`Verdict`・`KeyInput`・`Transport`・`CallError`・`Endpoint`・`PipeClient` は M023 のまま。
- TIP の中の形（T004 が定義し、T007 が使う）:
  ```rust
  // windows-sekka/tip/src/client.rs
  pub struct Edit {
      pub commit: String,
      pub preedit: String,
      pub cursor: u32,                         // UTF-16 code units, as now
      pub state: sekka_protocol::PreeditState, // new: libsekka's state of `preedit`
  }
  #[derive(Debug, Clone, Default, PartialEq, Eq)]
  pub struct View {
      pub candidates: Option<sekka_protocol::CandidatePage>, // the server's page, unchanged
      pub guide: Option<sekka_protocol::Guide>,              // the server's guide, unchanged
  }
  pub struct KeyAction { pub eaten: bool, pub edit: Option<Edit>, pub view: View }
  impl<C: Connector> Client<C> { pub fn click(&mut self, index: u32) -> KeyAction; }

  // windows-sekka/tip/src/placement.rs (any platform)
  #[derive(Debug, Clone, Copy, PartialEq, Eq)]
  pub struct Rect { pub left: i32, pub top: i32, pub right: i32, pub bottom: i32 }
  /// Top-left corner of a popup of `width` x `height` near `anchor`, kept inside `work_area`
  pub fn popup_position(anchor: Rect, width: i32, height: i32, work_area: Rect) -> (i32, i32);

  // windows-sekka/tip/src/tsf/popup.rs (Windows)
  pub(crate) enum Content { Candidates(sekka_protocol::CandidatePage), Text(String) }
  pub(crate) fn show(content: &Content, anchor: crate::placement::Rect, owner: HWND);
  pub(crate) fn hide();
  ```
  意味: `KeyAction.view` は要求の後に出しておく表示の全体で、既定（両方 `None`）は「何も出さない」。`Edit` はプリエディット・カーソル・状態のどれかが変わったか確定があるときだけ `Some`。`popup::show` は同じ窓の中身を入れ替えて表示・移動し（`EVENT_OBJECT_IME_SHOW` または `CHANGE`）、`hide` は隠す（`EVENT_OBJECT_IME_HIDE`）。T007 は `Content::Text` でガイドを出し、窓のタイマーと UIElement の届け出を足す。

## Intent coverage

- SC1
- SC5

## Acceptance criteria

1. SC1（TIP の分）: `Kanji` + Ctrl-J + Ctrl-J の応答の `KeyAction.view.candidates` がサーバのページ（ラベル `a. `〜`l. `・1ページ7件・先頭の選択）をそのまま持ち、TSF の層がそれを縦に並べたポップアップ（owned window・GDI）に写し、ラベルのキーで確定すると閉じる。候補のクリックは `Client::click`（`Request::Click`）でその候補を確定する（`tip/tests/client.rs` の `view_`・`click_`）。E2（held-out）: 候補ウィンドウはプリエディットの近く（`GetTextExt` の矩形の下、入らなければ上）に出し、モニタの作業領域からはみ出さないよう収めることを、置き場所を決める純粋な関数 `placement::popup_position` の単体テスト `e2_`（画面の右端・下端・複数モニタの境目）が確かめる。
2. `ITfCandidateListUIElement`・`ITfCandidateListUIElementBehavior` を実装し `BeginUIElement`・`UpdateUIElement`・`EndUIElement` で届け出て、pbShow が FALSE なら自前の窓を描かない（N4、レビューがコードで見る）。表示・変更・非表示で `EVENT_OBJECT_IME_SHOW`・`CHANGE`・`HIDE` を出す。DPI awareness を宣言・変更する API を呼ばない。`GUID_TFCAT_TIPCAP_UIELEMENTENABLED` を登録・削除する。フォーカスの移動・composition の終わり・`Deactivate` で候補ウィンドウを閉じる。
3. SC5（TIP の分）: 候補ウィンドウは owned window で `WS_EX_TOOLWINDOW | WS_EX_TOPMOST | WS_EX_NOACTIVATE` を持ち、`WM_MOUSEACTIVATE` に `MA_NOACTIVATE` を返し、クリックでもアプリのウィンドウを非アクティブにしない（N3、レビューがコードで見る。Edge での確かめは T007 の手順書の行）。
4. 版 1 しか話さないサーバにつなぐと、キーは素通しされ M023 の知らせ（`SERVER_DOWN_NOTICE`）が1回だけ出る（`e14_version_error_`、E14 の TIP の側）。M023 の `tip/tests/client.rs` の既存のテストは期待を変えずに通る。
5. TIP が並べ替え・絞り込みをせず（N1）、`tip/src` に文字列を出力・ファイルに書く処理が無い（N2）。`windows-sekka` で `cargo fmt --all --check`・ホストと `x86_64-pc-windows-msvc` の `cargo clippy --workspace --all-targets -- -D warnings`・`cargo test --workspace` が緑。Windows での `sekka_tip.dll` のビルドの緑は Windows の CI の run が証拠。

## Verify

```bash
set -e
export LC_ALL=C && grep -qF 'fn e2_' windows-sekka/tip/src/placement.rs && grep -qE 'pub fn popup_position' windows-sekka/tip/src/placement.rs && grep -qE 'pub fn click' windows-sekka/tip/src/client.rs && for p in view_ click_ e14_version_error_; do grep -qE "fn ${p}" windows-sekka/tip/tests/client.rs || { echo "missing $p in tip/tests/client.rs"; exit 1; }; done && for s in WS_EX_NOACTIVATE MA_NOACTIVATE WS_EX_TOOLWINDOW WS_EX_TOPMOST EVENT_OBJECT_IME_SHOW EVENT_OBJECT_IME_HIDE EVENT_OBJECT_IME_CHANGE ITfCandidateListUIElement_Impl ITfCandidateListUIElementBehavior BeginUIElement EndUIElement GetTextExt; do grep -rqF "$s" windows-sekka/tip/src/tsf || { echo "missing $s in tip/src/tsf"; exit 1; }; done && grep -qF 'GUID_TFCAT_TIPCAP_UIELEMENTENABLED' windows-sekka/tip/src/register.rs && test -z "$(grep -rnE 'SetProcessDPIAware|SetProcessDpiAwareness|SetThreadDpiAwarenessContext|SetProcessDpiAwarenessContext' windows-sekka/tip/src)" && test -z "$(grep -rnE 'println!|eprintln!|print!|dbg!|std::fs|OutputDebugString' windows-sekka/tip/src)" && nix develop --command bash -c 'set -euo pipefail; export CARGO_NET_OFFLINE=true; cd windows-sekka; cargo fmt --all --check; cargo clippy --offline --locked --workspace --all-targets -- -D warnings; cargo clippy --offline --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings; cargo test --offline --locked --workspace; L="$(cargo test --offline --locked --workspace -- --list 2>/dev/null)"; for p in e2_ view_ click_ e14_version_error_ e4_ e8_ page_labels_; do printf "%s\n" "$L" | grep -qE "(^|::)${p}[A-Za-z0-9_]*: test$" || { echo "missing test $p"; exit 1; }; done'
```
<!-- TSF の層（Windows だけ）は Linux では windows のターゲットの clippy でコンパイルを確かめ、名前の有無を grep で見る。pbShow・NOACTIVATE の振る舞いはレビューがコードで見て、Edge・メモ帳では T007 の手順書の行で作者が確かめる。後の T007 が足すもの（表示属性・ガイド）では落ちないよう、この task の名前とテストだけを見る（LESSONS 022）。 -->

Heavy: yes

## Log

- 2026-12-09 — created by planner
- 2026-12-09 — build_T004: client.rs に `Edit.state`・`View`・`KeyAction.view`・`Client::click`（`Request::Click`、`eaten: false`、届かなければ `fall_back`）を足し、`apply` は状態の変化も編集にした。placement.rs（新）に `Rect`・`popup_position` と `e2_` の単体テスト（右端・下端・上下どちらにも入らない・幅超え・左と上のモニタの負の座標）。TSF の層: popup.rs（新、1クラス・thread_local の HWND・owned window・`WS_EX_TOOLWINDOW|WS_EX_TOPMOST|WS_EX_NOACTIVATE`・`WM_MOUSEACTIVATE`→`MA_NOACTIVATE`・GDI・DPI 非宣言・`EVENT_OBJECT_IME_SHOW/CHANGE/HIDE`・`Content::{Candidates,Text}`・`WM_LBUTTONUP` で `first_index+position` をクリックの処理へ）、candidate_ui.rs（新、`ITfCandidateListUIElement(+Behavior)`、`BeginUIElement`/`UpdateUIElement`/`EndUIElement`、pbShow・`Show(FALSE)` なら popup を描かない、`Finalize` は選択中の候補のクリックに写し `SetSelection`/`Abort`/`SetPageIndex` は `E_NOTIMPL`）、edit.rs（`Op::Locate` と書いた後の composition の `GetTextExt`、失敗・全0は None）、notice.rs（代わりの基準 `fallback_anchor` を括り出し、知らせの位置は同じ）、mod.rs（`process_key`・`click` の後に view を写す、クリックは `TF_ES_ASYNCDONTCARE|TF_ES_READWRITE`、フォーカス移動・`OnKillThreadFocus`・`OnCompositionTerminated`・`finish_composition`・`Deactivate` で閉じる、クリックの処理は弱参照で TextService へ）、register.rs に `GUID_TFCAT_TIPCAP_UIELEMENTENABLED`、tip/Cargo.toml に `Win32_UI_Accessibility`。テストは `view_`・`click_`・`e14_version_error_` を足し、既存の期待は変えていない。`Content::Text` は T007 まで使わないので理由付きの `#[allow(dead_code)]`。Verify（dispatch_driver verify）: pass（証拠ではない）。Windows での実行は CI が正。
- 2026-12-09 — orchestrator Verify (sidecar gsd-path-verify/task-t004-verify): pass, exit 0; output tail:
  ```
     Compiling serde v1.0.229
     Compiling serde_json v1.0.157
     Compiling sekka-protocol v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t004-verify/windows-sekka/protocol)
     Compiling sekka-tip v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t004-verify/windows-sekka/tip)
     Compiling sekka v0.13.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t004-verify/libsekka)
     Compiling sekka-server v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t004-verify/windows-sekka/server)
      Finished `test` profile [unoptimized + debuginfo] target(s) in 2.50s
       Running unittests src/lib.rs (target/debug/build/sekka-protocol/e8f16109216e55ed/out/sekka_protocol-e8f16109216e55ed)
       Running unittests src/lib.rs (target/debug/build/sekka-server/dd651953e4c79cc0/out/sekka_server-dd651953e4c79cc0)
       Running unittests src/main.rs (target/debug/build/sekka-server/9572d524f37c206c/out/sekka_server-9572d524f37c206c)
       Running tests/appcontainer.rs (target/debug/build/sekka-server/e4394c2459f8a789/out/appcontainer-e4394c2459f8a789)
       Running tests/candidates.rs (target/debug/build/sekka-server/5a6ca7ec757a1018/out/candidates-5a6ca7ec757a1018)
       Running tests/sessions.rs (target/debug/build/sekka-server/9b340e792f0650e8/out/sessions-9b340e792f0650e8)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/fd90f81e0b607883/out/sekka_tip-fd90f81e0b607883)
       Running tests/client.rs (target/debug/build/sekka-tip/79c34ec6ba9428bb/out/client-79c34ec6ba9428bb)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_tip
  ```
