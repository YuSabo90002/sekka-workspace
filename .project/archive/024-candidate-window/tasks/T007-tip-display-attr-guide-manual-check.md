---
id: T007
title: TIP に表示属性（入力中と変換対象）とリアルタイムのガイド（同じポップアップ・窓のタイマー・ITfToolTipUIElement）を足し、手順書に M024 の確認の表を書く（DOCS-AUDIT #6・#7・#8）
wave: 2
deps: [T004]
status: done
agent: build_T007
base: 50056ca7a022d3fea8a9f60332ffcbf1501d48fc
worktree: null
task_branch: null
files:
  - windows-sekka/Cargo.toml
  - windows-sekka/Cargo.lock
  - windows-sekka/tip/Cargo.toml
  - windows-sekka/tip/src/lib.rs
  - windows-sekka/tip/src/client.rs
  - windows-sekka/tip/src/dll.rs
  - windows-sekka/tip/src/register.rs
  - windows-sekka/tip/src/tsf/mod.rs
  - windows-sekka/tip/src/tsf/edit.rs
  - windows-sekka/tip/src/tsf/popup.rs
  - windows-sekka/tip/src/tsf/display_attr.rs
  - windows-sekka/tip/src/tsf/guide_ui.rs
  - windows-sekka/tip/tests/client.rs
  - windows-sekka/docs/manual-check.md
---

# T007 — TIP に表示属性（入力中と変換対象）とリアルタイムのガイド（同じポップアップ・窓のタイマー・ITfToolTipUIElement）を足し、手順書に M024 の確認の表を書く（DOCS-AUDIT #6・#7・#8）

## Context

M023 の TIP は composition の文字に表示属性を付けず、ガイドも出さない（evidence-codebase.md § TIP には表示属性・UIElement・候補ウィンドウの土台が無く）。INTENT SC4 は「入力中と変換対象でプリエディットの見た目（表示属性）が違い、Ctrl-J の後にリアルタイムのガイドが出て、時間（libsekka の残り時間）で消える」を求める。milestone SYNTHESIS の決定: 表示属性は `ITfDisplayAttributeProvider` と `GUID_PROP_ATTRIBUTE`（入力中 = `TF_ATTR_INPUT`、変換対象 = `TF_ATTR_TARGET_CONVERTED`、プリエディットの全体に1つ）で、状態は T002 の `sekka_context_get_preedit_state` をサーバが運ぶ `Output.state`（T003）・TIP の `Edit.state`（T004）から取る。ガイドは候補ウィンドウと同じポップアップのクラス（T004 の `windows-sekka/tip/src/tsf/popup.rs` の `Content::Text`）に出し、サーバが送る `remaining_ms` で TIP がポップアップの HWND に `SetTimer` をかけ、時間が来たら隠すだけにする（Correction C2「タイマーでポップアップを隠すだけで、非同期の edit session は要らない」）。フォーカスの移動・composition の終わりでも隠す（E8: どの文脈も書き換えない）。UILess のアプリにはガイドを `ITfToolTipUIElement` として `BeginUIElement`・`UpdateUIElement`・`EndUIElement` で届け、pbShow が FALSE なら描かない。libsekka はガイドと候補を同時に出さないので、同じポップアップに入れ替えて出す（作者の問い「ポップアップと候補選択のポップアップって干渉しない?」への答え、T003 の `guide_and_candidates_` が守る）。あわせて、手順書（`windows-sekka/docs/manual-check.md`）に M024 の確認の表（surface の walkthrough）を足し、DOCS-AUDIT の #6・#7・#8（取りやめた旧 program の番号 M002・M005・M006）を直す（作者の裁定「fix-doc」、2026-12-09）。

## Approach

- 表示属性:
  - `windows-sekka/tip/src/tsf/display_attr.rs`（新）: `ITfDisplayAttributeProvider`（`EnumDisplayAttributeInfo`・`GetDisplayAttributeInfo`）と、2つの `ITfDisplayAttributeInfo`（入力中・変換対象、それぞれ固定の GUID、`TF_DISPLAYATTRIBUTE` の `bAttr` が `TF_ATTR_INPUT`・`TF_ATTR_TARGET_CONVERTED`、下線の種類を変えて見分けられるようにする。色は `TF_CT_NONE` でアプリの既定に任せてよい）。`ITfCategoryMgr::RegisterGUID` で GUID を `TfGuidAtom` に変える。
  - `TextService` が `ITfDisplayAttributeProvider` も実装する（`windows-sekka/tip/src/tsf/mod.rs` の `#[implement(...)]`）か、`dll.rs` のクラスファクトリから同じ CLSID で取れるようにする。`register.rs` でカテゴリ `GUID_TFCAT_DISPLAYATTRIBUTEPROVIDER` を登録・削除する（既存のカテゴリと T004 の `UIELEMENTENABLED` は変えない）。
  - `windows-sekka/tip/src/tsf/edit.rs` の同期 edit session（`Op::Write`）で、書いた後の composition の範囲全体に `ITfContext::GetProperty(&GUID_PROP_ATTRIBUTE)` の `SetValue` で `Edit.state` に応じたアトム（`Input` → 入力中、`Converted` → 変換対象、`Empty` は属性を付けない）を付ける。確定・composition の終わりでは属性を外す（または範囲ごと消える）。状態は TIP が推し量らず `Edit.state` だけで決める（判断は libsekka）。
- ガイド:
  - `client.rs`: `View.guide` は T004 のとおりサーバの `Guide` をそのまま持つ。TIP が文字列を作り直さない。
  - `windows-sekka/tip/src/tsf/popup.rs`: 中身が `Content::Text` のときに、`remaining_ms` を受け取ってポップアップの HWND に `SetTimer`（同じ id で張り直し）、`WM_TIMER` で `KillTimer` して隠すだけ（どの文脈にも書かない、edit session を開かない）。候補を出すときと `hide` では `KillTimer` する。
  - `windows-sekka/tip/src/tsf/guide_ui.rs`（新）: `ITfToolTipUIElement`（`GetString` が今のガイドの文字列）の COM オブジェクト。ガイドを出すとき `BeginUIElement`、変わったら `UpdateUIElement`、消すとき（時間切れ・次の応答で `None`・候補に入れ替わる・フォーカスの移動・composition の終わり）`EndUIElement`。pbShow が FALSE なら自前の窓に描かない。
  - `windows-sekka/tip/src/tsf/mod.rs`: キー処理・クリックの後の `KeyAction.view` を写す: `candidates` が `Some` なら候補（T004 の処理）、`guide` が `Some` ならガイド、両方 `None` なら隠す（2つを同時に出さない。万一両方 `Some` なら候補を優先し、ガイドを出さない）。フォーカスの移動（`OnSetFocus`・`OnKillThreadFocus`）・composition の終わり・`Deactivate` でガイドも隠し UIElement を終える。E8: タイマーが来たときもフォーカスが移った後も、ポップアップを隠すだけで、どのアプリの文字も書き換えない。
  - program SYNTHESIS Pitfalls (l): `RefCell` の借用を TSF の呼び返し・窓の手続き（`WM_TIMER`）をまたいで保たない。
- N2（judgment、SC4）: Must not「候補・ガイド・プリエディットの文字列をファイル・ログ・ネットワークに出す」。Detail「TIP とサーバに打鍵や文字列を書き出すログ・ファイル出力・ネットワーク接続が無いこと（パイプとユーザー辞書の学習の書き込みだけ）を最終レビューが確かめる（M023 の N1 を引き継ぐ）」。
- N4（judgment、SC1）: Must not「UILess のアプリ（`ITfCandidateListUIElement` で pbShow が FALSE）の上に自前の候補ウィンドウを重ねて描く」。Detail「pbShow が FALSE なら自前のウィンドウを描かないことを最終レビューがコードで確かめる（UILess のアプリが手元に無いため）」。ガイドの `ITfToolTipUIElement` でも同じにする。
- `unsafe` は COM・Win32 の境界だけで各ブロックに `// SAFETY:`、COM のメソッドはパニックを捕まえて HRESULT にする（憲章 原則 I）。DPI awareness を宣言しない。
- テスト（`windows-sekka/tip/tests/client.rs`、プロセス内のサーバ）: 名前の頭 `guide_`（`Kanji` Ctrl-J の後に `nihongo` を打つと `KeyAction.view.guide` がサーバのガイドの文字列と 0 より大きい `remaining_ms` を持ち、`candidates` は `None`。続く Ctrl-J Ctrl-J で `guide` が `None` になり `candidates` が `Some`）、`state_`（`kanji` の入力中の `Edit.state` が `Input`、Ctrl-J の後が `Converted`、Enter の確定の後が `Empty`）。
- 手順書（`windows-sekka/docs/manual-check.md`）:
  - 冒頭（:9）の「表示属性（下線）・候補ウィンドウ・ガイドはまだ無い（M002）」を、M024 で足したことに合わせて書き直す（DOCS-AUDIT #6）。:34 の「M005 の範囲」を M027 に（#7）、:69 の「M006」を M028 に（#8）直す。
  - 準備に「TIP とサーバは同じ CI の run の artifact から両方入れ替える」（プロトコル版 2 と版 1 は話せない、Q5）を書く（文に「同じ artifact」の語を入れる）。
  - 確認の表に M024 の節（`## M024 の確認の表` など）を足し、行の id を `M024-` で始める（M023 の行と混ぜない）: `M024-SC1-1`（メモ帳の候補ウィンドウ・位置・ラベル `a. `〜`l. `・1ページ7件・先頭の選択・ラベルのキーで確定）、`M024-SC1-2`（クリックで確定）、`M024-SC2-1` 以下（メモ帳と Edge での Ctrl-J・Ctrl-N・Ctrl-P・Enter・Esc・Ctrl-G・BackSpace・Ctrl-A・Ctrl-U・Ctrl-I・Ctrl-K・Ctrl-L・Ctrl-E、第1候補の表示中の Ctrl-K → カンジ）、`M024-SC3-1` 以下（`Kandou;aida` + Ctrl-J → 間道、変換後のヒント、Esc で 感動）、`M024-SC4-1`（表示属性）、`M024-SC4-2`（ガイドが出て時間で消える）、`M024-SC5-1`（Edge でフォーカスを奪わない）、`M024-E8`（ガイドの表示中のアプリの切り替え・どの文字も書き換わらない）、`M024-E9`（ガイドの表示中の打鍵で置き換わる・残り時間で消える）、`M024-E14`（TIP とサーバの版を違えたときに英字が入り知らせが出る）。期待値は T003 のサーバの統合テスト（`windows-sekka/server/tests/candidates.rs`）で確かめた値と fcitx5-sekka の README から写す（LESSONS 023）。
  - 記録欄に M024 の記録（日付・Windows のビルド番号・CI の run の URL・各行の合否）の欄を足す。M023 の行と記録は消さない。
- Windows の CI での TIP のビルドの緑と作者の手確認の記録が SC1〜SC5 の証拠（PLAN「証拠の出どころ」）。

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
- SC2
- SC3
- SC4
- SC5

## Acceptance criteria

1. SC1（surface）: 手順書の行 `M024-SC1-1`・`M024-SC1-2` が、Windows 11 の仮想環境のメモ帳で `Kanji` + Ctrl-J + Ctrl-J のときにプリエディットの近くに候補ウィンドウが出て、`a. `〜`l. ` のラベルの付いた候補が1ページ7件で縦に並び先頭を選んでいること、ラベルのキーとクリックで確定することを確かめる手順と期待を持つ。証拠は作者の記録（日付・Windows のビルド番号・各行の合否）と Windows の CI の run。
2. SC2（surface）: 手順書の行 `M024-SC2-*` が、メモ帳と Edge での候補ウィンドウの表示中の Ctrl-J・Ctrl-N・Ctrl-P・Enter・Esc・Ctrl-G・BackSpace・Ctrl-A・Ctrl-U・Ctrl-I・Ctrl-K・Ctrl-L・Ctrl-E と第1候補の表示中の Ctrl-K の期待を、T003 のサーバの統合テストで確かめた値（fcitx5-sekka の README の選び直しの操作表と同じ）で持つ。
3. SC3（surface）: 手順書の行 `M024-SC3-*` が、メモ帳と Edge での `Kandou;aida` + Ctrl-J → 間道、`Kandou` Ctrl-J の後の `;aida` + Ctrl-J → 間道、その途中の Esc で 感動 を持つ。
4. SC4: 表示属性 — `ITfDisplayAttributeProvider` と `GUID_PROP_ATTRIBUTE` で、入力中（`TF_ATTR_INPUT`）と変換対象（`TF_ATTR_TARGET_CONVERTED`、第1候補の表示中・選び直し中）にプリエディットの全体へ違う属性を付け、`GUID_TFCAT_DISPLAYATTRIBUTEPROVIDER` を登録する。ガイド — 候補ウィンドウと同じポップアップに出し、`remaining_ms` で `SetTimer`、時間が来たら `KillTimer` して隠し、`ITfToolTipUIElement` で届け出る。`tip/tests/client.rs` の `guide_`・`state_` が通る。E8（held-out）: ガイドを消すタイマーが来たとき・ガイドの表示中にフォーカスが別の文書へ移ったとき、ガイドを消すだけでどの文脈も書き換えない（手確認の行 `M024-E8` と、タイマーが composition を書かずポップアップを隠すだけであることのレビュー）。E9（held-out）: ガイドの表示中に打鍵が続いたときは、残り時間が 0 になった時点でガイドが消える（サーバの統合テストで残り時間の受け渡しを確かめ（T003 の `e9_`）、消えるのを手確認の行 `M024-E9` で見る）。
5. SC5（surface）: 手順書の行 `M024-SC5-1` が、Edge のテキスト欄で候補を選ぶ間（ラベルのキー・Ctrl-N・Ctrl-P・クリック）入力欄のフォーカスが保たれ、候補ウィンドウが前面に出ないことを確かめる手順と期待を持つ。
6. 手順書（DOCS-AUDIT #6・#7・#8）: `M002`・`M005`・`M006` が無く、:34 相当の辞書の行が M027、:69 相当の署名の行が M028 を書き、冒頭の「まだ無い」の文が M024 で足したことに合っている。準備に「同じ artifact」から TIP とサーバの両方を入れ替える旨がある。M024 の記録欄がある。M023 の行と記録は残る。
7. TIP に文字列を出力・ファイルに書く処理が無い（N2）。pbShow が FALSE なら候補もガイドも描かない（N4）。`windows-sekka` で `cargo fmt --all --check`・ホストと `x86_64-pc-windows-msvc` の `cargo clippy --workspace --all-targets -- -D warnings`・`cargo test --workspace` が緑。

## Verify

```bash
set -e
export LC_ALL=C && for s in ITfDisplayAttributeProvider_Impl ITfDisplayAttributeInfo_Impl GUID_PROP_ATTRIBUTE TF_ATTR_INPUT TF_ATTR_TARGET_CONVERTED ITfToolTipUIElement_Impl SetTimer KillTimer WM_TIMER; do grep -rqF "$s" windows-sekka/tip/src/tsf || { echo "missing $s in tip/src/tsf"; exit 1; }; done && grep -qF 'GUID_TFCAT_DISPLAYATTRIBUTEPROVIDER' windows-sekka/tip/src/register.rs && test -z "$(grep -rnE 'println!|eprintln!|print!|dbg!|std::fs|OutputDebugString|SetProcessDPIAware|SetProcessDpiAwareness|SetThreadDpiAwarenessContext' windows-sekka/tip/src)" && for p in guide_ state_; do grep -qE "fn ${p}" windows-sekka/tip/tests/client.rs || { echo "missing $p in tip/tests/client.rs"; exit 1; }; done && for id in M024-SC1-1 M024-SC1-2 M024-SC2-1 M024-SC3-1 M024-SC4-1 M024-SC4-2 M024-SC5-1 M024-E8 M024-E9 M024-E14; do grep -qE "^\| *${id} *\|" windows-sekka/docs/manual-check.md || { echo "manual-check.md lacks row $id"; exit 1; }; done && grep -qF '同じ artifact' windows-sekka/docs/manual-check.md && ! grep -nE 'M00[256]' windows-sekka/docs/manual-check.md && grep -qF 'M027' windows-sekka/docs/manual-check.md && grep -qF 'M028' windows-sekka/docs/manual-check.md && grep -qE '^\| *SC3-1 *\|' windows-sekka/docs/manual-check.md && nix develop --command bash -c 'set -euo pipefail; export CARGO_NET_OFFLINE=true; cd windows-sekka; cargo fmt --all --check; cargo clippy --offline --locked --workspace --all-targets -- -D warnings; cargo clippy --offline --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings; cargo test --offline --locked --workspace; L="$(cargo test --offline --locked --workspace -- --list 2>/dev/null)"; for p in guide_ state_ view_ click_ e2_ page_labels_; do printf "%s\n" "$L" | grep -qE "(^|::)${p}[A-Za-z0-9_]*: test$" || { echo "missing test $p"; exit 1; }; done'
```
<!-- E8・E9 は手確認の行（windows-sekka/docs/manual-check.md の M024-E8・M024-E9）があることを見る（M023 の E2・E7 と同じ扱い）。合否の証拠は作者の記録。手順書の M023 の行（SC3-1 など）が残ることも見る。 -->

Heavy: yes

## Log

- 2026-12-09 — created by planner
- 2026-12-09 — build_T007: 表示属性は `tsf/display_attr.rs`（新）に `ITfDisplayAttributeProvider`（TextService が実装）・2つの `ITfDisplayAttributeInfo`（入力中 = `TF_ATTR_INPUT` 点線、変換対象 = `TF_ATTR_TARGET_CONVERTED` 太い実線、色は `TF_CT_NONE`）・`IEnumTfDisplayAttributeInfo` を置き、ActivateEx で `ITfCategoryMgr::RegisterGUID` のアトムを取る。`tsf/edit.rs` の `Op::Write` が書いたプリエディットの範囲全体に `GUID_PROP_ATTRIBUTE` を `Edit.state` だけで付け（Empty は付けない）、確定・`Op::End` では外す。`register.rs` に `GUID_TFCAT_DISPLAYATTRIBUTEPROVIDER` を足した。ガイドは `tsf/guide_ui.rs`（新、`ITfToolTipUIElement`、Begin/Update/EndUIElement、pbShow FALSE なら描かない）と `tsf/popup.rs` の `hide_after`（HWND に `SetTimer`、`WM_TIMER` で `KillTimer` して隠し期限切れのハンドラを呼ぶだけ。候補を出すときと `hide` で `KillTimer`）。`tsf/mod.rs` は view を候補 > ガイド > 何も無し の順に写し、フォーカスの移動・composition の終わり・Deactivate でガイドも閉じる。タイマーは edit session を開かず文書を書かない（E8）。`Content::Text` の `#[allow(dead_code)]` を外した。`tip/Cargo.toml` に windows の feature `Win32_System_Ole`・`Win32_System_Variant`（`ITfProperty::SetValue` に要る。Cargo.lock は変わらない）。テスト `state_follows_input_conversion_and_commit_in_process`・`guide_is_the_servers_and_gives_way_to_the_candidates_in_process` を `tip/tests/client.rs` に足した。手順書に準備の「同じ artifact」、`## M024 の確認の表`（M024-SC1-1〜M024-E14）、M024 の記録欄を足し、M002・M005・M006 を直した（M023 の行と記録は残す）。Verify（dispatch_driver verify）: pass（ホストと x86_64-pc-windows-msvc の clippy・fmt・test 緑）。Windows での実行は CI が正。
- 2026-12-09 — orchestrator Verify (sidecar gsd-path-verify/task-t007-verify): pass, exit 0; output tail:
  ```
     Compiling serde v1.0.229
     Compiling serde_json v1.0.157
     Compiling sekka-protocol v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t007-verify/windows-sekka/protocol)
     Compiling sekka-tip v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t007-verify/windows-sekka/tip)
     Compiling sekka v0.13.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t007-verify/libsekka)
     Compiling sekka-server v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t007-verify/windows-sekka/server)
      Finished `test` profile [unoptimized + debuginfo] target(s) in 2.51s
       Running unittests src/lib.rs (target/debug/build/sekka-protocol/e8f16109216e55ed/out/sekka_protocol-e8f16109216e55ed)
       Running unittests src/lib.rs (target/debug/build/sekka-server/1685174b5f2beec3/out/sekka_server-1685174b5f2beec3)
       Running unittests src/main.rs (target/debug/build/sekka-server/53a9aa1414172834/out/sekka_server-53a9aa1414172834)
       Running tests/appcontainer.rs (target/debug/build/sekka-server/9aabf68d3342d2f2/out/appcontainer-9aabf68d3342d2f2)
       Running tests/candidates.rs (target/debug/build/sekka-server/e44f50da0c9ac9fe/out/candidates-e44f50da0c9ac9fe)
       Running tests/sessions.rs (target/debug/build/sekka-server/44ba6c5df11dfa04/out/sessions-44ba6c5df11dfa04)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/7659f05cca78f405/out/sekka_tip-7659f05cca78f405)
       Running tests/client.rs (target/debug/build/sekka-tip/1b1dd32aa0a9e2b6/out/client-1b1dd32aa0a9e2b6)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_tip
  ```
