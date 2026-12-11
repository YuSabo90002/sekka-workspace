---
id: T003
title: TIP が単語登録中に composition へ読みを書き（語が空でも終えない）、自前のポップアップにプロンプト・組み立て中の語とカーソル・候補を出して UI 要素を届け出、登録中のフォーカスの移動では TIP が終える composition の読みを消す
wave: 2
deps: [T002]
status: done
agent: build_T003
base: be4de1137783976a13627488ffc19691e3add26b
worktree: null
task_branch: null
files:
  - windows-sekka/tip/src/lib.rs
  - windows-sekka/tip/src/client.rs
  - windows-sekka/tip/src/cursor.rs
  - windows-sekka/tip/src/tsf/mod.rs
  - windows-sekka/tip/src/tsf/edit.rs
  - windows-sekka/tip/src/tsf/popup.rs
  - windows-sekka/tip/src/tsf/candidate_ui.rs
  - windows-sekka/tip/src/tsf/guide_ui.rs
  - windows-sekka/tip/src/tsf/registration_ui.rs
  - windows-sekka/tip/tests/client.rs
---

# T003 — TIP の単語登録中の表示とフォーカスの移動

## Context

T002 でサーバはプロトコル版 3 の `Output.registration`（読み・プロンプト・組み立て中の語とそのカーソル）を返す。今の TIP は登録の情報を知らず、`preedit`（登録中は組み立て中の語）を composition に書くので、Ctrl-R の直後（語が空）は `edit.rs` の「preedit が空なら composition のテキストを消して `EndComposition`」で composition が終わり、ポップアップの置き場所も失う（evidence-codebase.md § Ctrl-R 直後に TIP は composition を終わらせる、`windows-sekka/tip/src/tsf/edit.rs:107-117`）。ポップアップの内容は候補か1行のテキストのどちらか一方（`windows-sekka/tip/src/tsf/popup.rs:68-73`、`mod.rs` の `present`）。INTENT 問い 1 (a): 読みは composition、プロンプトと組み立て中の語と（あれば）候補は1つの自前のポップアップに行を足して出す（M024 の候補ウィンドウの描き方: owned window・GDI・DPI を宣言しない・`EVENT_OBJECT_IME_*`・`ITfCandidateListUIElement`、憲章 III の Windows）。問い 2 (a): 登録中にフォーカスが移ると、登録を取り消し、TIP が終える composition の読みを消してから終える（fcitx5 の D-180「何も出さずに終わる」に TSF でできる範囲で合わせる。アプリが自分で composition を終えた `OnCompositionTerminated` では消せないので残ってよい）。今のフォーカスの移動は `finish_composition` が composition を `Op::End`（テキストを残す）で終えてから `Request::Reset` を送り、サーバの commit を捨てる（`windows-sekka/tip/src/tsf/mod.rs` の `finish_composition`・`ITfThreadMgrEventSink::OnSetFocus`・`ITfKeyEventSink::OnSetFocus`、`client.rs` の `reset`）。

## Approach

- `client.rs`（全 OS で走る判断の層）:
  - `Output.registration` が `Some` のとき、`Edit` の `preedit` は `registration.reading`（composition に書く文字列）、`cursor` はその末尾（UTF-16）、`state` は `PreeditState::Input`（読みは入力中の表示属性で出す。fcitx5 の client preedit の下線と同じ扱い）にする。語が空でも読みは空でないので composition を終えない（E1）。`None` のときは今のまま（`preedit`・`cursor`・`state` をそのまま写す）。どの文字列をどこに出すかの写しだけで、変換の判断はしない。
  - `View` に登録のポップアップの内容を足す（例: `registration: Option<…>` に `prompt`・`word`・語の中のカーソルを UTF-16 に換えたもの）。候補のページ（いちばん内側の段の `candidates`）は今の `View.candidates` のまま並べて渡す。組み立て中の語のカーソルは libsekka のバイト位置で届くので、`cursor::utf8_to_utf16(word, cursor)` で UTF-16 の位置に換える（E4）。
  - 登録中かどうかを TSF の層が問えるようにする（例: `Client::is_registering()`）。`Client::reset` は今のとおりサーバの `commit` を書かない（登録中の `Reset` はいちばん外側の読みを `commit` に出すが、それを捨てるので何も確定されない。何も登録されないのは libsekka の `finalize_for_reset`、T002 の `reset_` のテスト）。
  - サーバに届かないときの `fall_back` は、登録中なら composition の読みをそのまま確定してよいか、消すべきかを決めて doc に書く（推奨: 今と同じく見えている文字列＝読みを確定して打ったものを失わない、M023 の SC6 の「打ったものを失わない」に合わせる）。
- `cursor.rs`: `utf8_to_utf16` の単体テストに、組み立て中の語のカーソルの例を `e4_` で始まる名前で足す（かな・漢字の語の中、サロゲート対を含む語〔例: 𠮷〕の前後と途中のバイト位置、語の末尾、空の語）。関数の形と M023 の `e3_` のテストは変えない。
- `windows-sekka/tip/src/tsf/edit.rs`・`windows-sekka/tip/src/tsf/mod.rs`（Windows だけ）:
  - 登録中も composition は読みのまま保ち、Enter での登録の確定（`commit` に語）で読みの composition が語の確定に置き換わり、Esc・Ctrl-G の取消で Ctrl-R を押す直前の `preedit` に戻る（今の `Op::Write` の道をそのまま使えるはず）。
  - フォーカスの移動（`ITfThreadMgrEventSink::OnSetFocus`、`ITfKeyEventSink::OnSetFocus(FALSE)`）で、`Client` が登録中なら、composition のテキストを消してから `EndComposition` し（今の `Op::Write` の「preedit が空」の道と同じ）、それから `Client::reset`。登録中でなければ今のまま（`Op::End` でテキストを残す、M023・M024 の挙動を変えない）。`OnCompositionTerminated`（アプリが終えた）は今のまま。
  - `present` は、登録のポップアップの内容があるときはそれを出し（候補があれば同じポップアップの下に並べる）、ガイドは出さない（fcitx5 も登録中はガイドを出さない、`fcitx5-sekka/src/sekka.cpp` の `updatePreedit`）。登録が終われば今の「候補 → ガイド → 何も無し」の順に戻る。
- `windows-sekka/tip/src/tsf/popup.rs`: `Content` に登録の形（プロンプトの行・語とカーソルの行・任意の候補のページ）を足し、プロンプトの行と語の行と候補の行が見分けられる描き方にする（例: プロンプトは灰色、語の行はカーソルの位置に縦線、候補は今の候補の行と同じ）。候補の行のクリックは今のとおり絶対 index でクリックの手当てに渡す（`Request::Click`、登録中はいちばん内側の段の候補が語に入る）。M024 の候補ウィンドウ（`Content::Candidates`）とガイド（`Content::Text`）の描き方・タイマー・クリックは変えない。
- UI 要素（`windows-sekka/tip/src/tsf/candidate_ui.rs`・`windows-sekka/tip/src/tsf/guide_ui.rs`、必要なら新しい `windows-sekka/tip/src/tsf/registration_ui.rs`）: 登録のポップアップを出している間も UI 要素を `BeginUIElement`・`UpdateUIElement`・`EndUIElement` で届け出て、`EVENT_OBJECT_IME_SHOW`・`_CHANGE`・`_HIDE` を出す（憲章 III の Windows）。候補があるときは今の `ITfCandidateListUIElement`（文字列は libsekka の候補のまま）、無いときはガイドと同じ `ITfToolTipUIElement`（文字列はプロンプトと語）など、どの要素で届けるかは coder が決めて doc に書く。アプリが UI 要素を自分で描くとき（`Show(FALSE)`）にポップアップを描かない扱いは M024 と同じにする。
- `lib.rs` の crate の doc に、登録中の表示（composition に読み、ポップアップにプロンプト・語・候補）を足す。
- N1（judgment、SC1）: Must not「登録中の候補ウィンドウが候補を並べ替える・絞り込む・省く（libsekka の結果を改変する）」。Detail「TIP とサーバが登録の段の候補・ページ・ラベル・読み・プロンプト・語を libsekka の関数の結果のまま写し、並べ替え・絞り込み・独自の文言のコードが無いことを最終レビューがコードで確かめる（憲章 III、CHARTER veto 3）」。TIP はプロンプトに文言を足さない（`登録 ` は libsekka のプロンプトに入っている）。
- N2（judgment、SC2）: Must not「登録した語・読み・打鍵をファイル・ログ・ネットワークに出す」。Detail「TIP とサーバに、ユーザー辞書（sled）への書き込みとパイプ以外の出力（ログ・ファイル・ネットワーク）が無いことを最終レビューが確かめる」。
- N4（judgment、SC2）: Must not「ストアアプリの中の TIP がファイルやレジストリを読み書きする」。Detail「TIP に辞書・設定のファイルとレジストリの読み書きが無い（全部サーバ側）ことを最終レビューがコードで確かめる。x86 の TIP が `%ProgramW6432%` の環境変数を読むのは除く」。
- TIP の COM のメソッドは今の `guard(|| ...)` でパニックを HRESULT に変える（憲章 原則 I）。`unsafe` は COM・Win32 の FFI 境界だけで、直前に `// SAFETY:`。edit session の外で document を書かない（タイマー・UI 要素の呼び返しから edit session を開かない、M024 のまま）。
- テスト（`windows-sekka/tip/tests/client.rs`、全 OS でプロセス内の実のサーバに対して `Client` を TSF と同じ順で動かす。Windows では実のパイプの版も今の形で）: テスト用のマスター辞書に、T002 の `registration.rs` と同じ打ち方で登録に入れる読みを足す（既存の見出しと並びは変えない）。
  - `e1_`: 変換して Ctrl-R の直後、`Edit` の `preedit` が読み（空でない）で composition を終えない形、`View` の登録の内容がプロンプトと空の語・カーソル 0。
  - `registration_`: 語を打つと `View` の語とカーソル（UTF-16）が変わり、`Edit` の `preedit` は読みのまま、Enter で語が `commit` に入って `View` の登録の内容が消え、同じ読みの Ctrl-J でその語が出る。Esc で Ctrl-R を押す直前の `preedit` に戻る。
  - `registration_reset_`: 登録中に `Client::reset` をすると、文書に何も書かれず（`Document` に確定が増えない）、その後同じ読みを変換しても組み立てていた語が出ない。
  - 既存の `view_`・`state_`・`guide_`・`click_`・`e14_version_error_passes_keys_and_tells_once` などのテストは期待を変えずに通す。
- プロトコル・サーバ（`windows-sekka/protocol`・`server`）・testsupport・CI・手順書は触らない。

## Interface contract

- crate `sekka-protocol`（T002 が定義し、T003 の TIP が使う。版 2 からの変更点だけを示し、他は M024 のまま）:
  ```rust
  pub const PROTOCOL_VERSION: u32 = 3;

  /// Word registration as libsekka shows it
  #[derive(Debug, Clone, Default, PartialEq, Eq, Serialize, Deserialize)]
  pub struct Registration {
      /// sekka_context_get_registration_reading: the outermost step's reading,
      /// for the application's own composition
      pub reading: String,
      /// sekka_context_get_registration_prompt: every nested step's reading
      /// followed by "登録 ", as libsekka gives it
      pub prompt: String,
      /// sekka_context_get_preedit while registering: the word being assembled
      /// in the innermost step
      pub word: String,
      /// sekka_context_get_preedit_cursor_pos: the cursor in `word`, as a UTF-8
      /// byte offset
      pub cursor: u32,
  }

  #[derive(Debug, Clone, Default, PartialEq, Eq, Serialize, Deserialize)]
  pub struct Output {
      pub eaten: bool,
      pub forward: bool,
      pub commit: String,
      pub preedit: String,
      pub cursor: u32,
      pub state: PreeditState,
      pub candidates: Option<CandidatePage>,
      pub guide: Option<Guide>,
      /// new in version 3: Some while registering a word, None otherwise
      pub registration: Option<Registration>,
  }
  ```
  意味: `Output` は毎回、その要求の後の表示の全体（差分ではない）。`registration` が `Some` の間も `preedit`・`cursor`・`state`・`candidates`・`guide` は libsekka の関数の結果のまま（`preedit == registration.word`、`cursor == registration.cursor`、`state` はいちばん内側の段の状態、`candidates` はいちばん内側の段の候補のページ）。`Request`（`Hello`・`TestKey`・`ProcessKey`・`Reset`・`Click`）・`Response`・`Verdict`・`KeyInput`・`PreeditState`・`CandidatePage`・`Guide`・`Transport`・`CallError`・`Endpoint`・`PipeClient` は M024 のまま。登録中の `Request::Reset` は何も登録せず、いちばん外側の読みを `commit` に出す（TIP はそれを捨てる）。サーバは版 3 以外の `Hello` に `Response::Error` を返す。

## Intent coverage

- SC1

## Acceptance criteria

1. SC1（TIP の分）: 登録中、TIP は composition に `registration.reading` を入力中の表示属性で書き、自前のポップアップにプロンプトの行と組み立て中の語とカーソルの行を出し、候補があれば同じポップアップの下に libsekka の候補・ラベルのまま並べ、出している間は UI 要素と `EVENT_OBJECT_IME_*` を届け出る（Windows の CI の TIP のビルドと、作者の手確認 T004・T005 が証拠）。Enter の登録の確定で読みの composition が語の確定に置き換わり、Esc・Ctrl-G で Ctrl-R を押す直前の表示に戻ることを `windows-sekka/tip/tests/client.rs` の `registration_` が確かめる。登録中のフォーカスの移動（`OnSetFocus` の2つ）では、TIP が composition の読みを消してから終え、`Client::reset` でサーバの `commit` を捨てて何も確定・登録しない（`registration_reset_` が `Client` の層を確かめる）。登録していないときのフォーカスの移動・`OnCompositionTerminated`・候補ウィンドウ・ガイドの挙動は M024 のまま。E1（held-out）: Ctrl-R の直後（組み立て中の語が空）も composition は終わらず読みを保ち、ポップアップはプロンプトと空の語（カーソル）を出すことを、実のサーバに対する TIP の edit の単体テスト `windows-sekka/tip/tests/client.rs` の `e1_` が確かめる（サーバの `Output` の分は T002 の `registration.rs::e1_`）。
2. E4（held-out）: 組み立て中の語のカーソルは libsekka のバイト位置で届き、TIP はポップアップに描くとき UTF-16 の位置に換える（サロゲート対を含む語でもカーソルが文字の間に出る）ことを、`windows-sekka/tip/src/cursor.rs` の `e4_` で始まる単体テスト（M023 の E3 の換算関数に語のカーソルの例を足したもの）が確かめ、`client.rs` が `View` の語のカーソルをその関数で換える。
3. TIP は候補・ラベル・読み・プロンプト・語を並べ替え・絞り込み・文言の追加をせずに写し（N1）、`tip/src` にログ・ファイル・ネットワークの出力と、`register.rs` 以外のレジストリの読み書きが無い（N2・N4）。windows-sekka の `cargo fmt --all --check`、ホストと `x86_64-pc-windows-msvc` の `cargo clippy --workspace --all-targets -- -D warnings`、`cargo test --workspace` が緑。

## Verify

```bash
set -e; export LC_ALL=C; test -f windows-sekka/tip/tests/client.rs && test -f windows-sekka/tip/src/cursor.rs && grep -qF 'registration' windows-sekka/tip/src/client.rs && grep -qF 'utf8_to_utf16' windows-sekka/tip/src/client.rs && grep -rqF 'registration' windows-sekka/tip/src/tsf/popup.rs && grep -rqE 'is_registering|registering' windows-sekka/tip/src/tsf/mod.rs && test -z "$(grep -rnE 'println!|eprintln!|print!|dbg!|std::fs|OutputDebugString|TcpStream|UdpSocket|SetProcessDPIAware|SetProcessDpiAwareness|SetThreadDpiAwarenessContext' windows-sekka/tip/src)" && test -z "$(grep -rlE 'RegSetValue|RegCreateKey|RegOpenKey|RegQueryValue|RegGetValue|RegDeleteKey|RegDeleteTree' windows-sekka/tip/src | grep -v 'windows-sekka/tip/src/register.rs')" && test -z "$(grep -rnE '\.(sort|sort_by|sort_by_key|sort_unstable|retain|dedup|reverse)\(' windows-sekka/tip/src/client.rs windows-sekka/tip/src/tsf/popup.rs windows-sekka/tip/src/tsf/candidate_ui.rs)" && nix develop --command bash -c 'set -euo pipefail; export CARGO_NET_OFFLINE=true; cd windows-sekka; cargo fmt --all --check; cargo clippy --offline --locked --workspace --all-targets -- -D warnings; cargo clippy --offline --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings; cargo test --offline --locked --workspace; T="$(cargo test --offline --locked -p sekka-tip --test client -- --list 2>/dev/null)"; for p in e1_ registration_ view_ state_ guide_ click_ e14_version_; do printf "%s\n" "$T" | grep -qE "(^|::)${p}[A-Za-z0-9_]*: test$" || { echo "missing tip test $p"; exit 1; }; done; printf "%s\n" "$T" | grep -qE "registration_reset[A-Za-z0-9_]*: test$" || { echo "missing registration_reset test"; exit 1; }; U="$(cargo test --offline --locked -p sekka-tip --lib -- --list 2>/dev/null)"; n="$(printf "%s\n" "$U" | grep -cE "(^|::)e4_[A-Za-z0-9_]*: test$" || true)"; [ "$n" -ge 2 ] || { echo "expected e4_ tests in cursor.rs, got $n"; exit 1; }; printf "%s\n" "$U" | grep -qE "(^|::)e3_[A-Za-z0-9_]*: test$" || { echo "M023 e3_ tests lost"; exit 1; }'
```
<!-- TSF の層（tsf/*、Windows だけ）は x86_64-pc-windows-msvc の clippy でコンパイルを確かめ、表示の合否は作者の手確認（T004 の行、T005 の記録）。i686 の clippy は project Verify と CI が見る。 -->

Heavy: yes

## Log

- 2026-12-10 — created by planner
- 2026-12-10 — build_T003: client.rs に `RegistrationView`（prompt・word・UTF-16 の cursor、`utf8_to_utf16` で換算）と `View.registration`・`Client::is_registering` を足し、登録中は `Edit.preedit` を `registration.reading`（いちばん外側の読み）・cursor を読みの末尾・state を Input にする（語が空でも composition を終えない）。`reset` は登録の状態も消す。`fall_back` は登録中も見えている読みを確定する（M023 SC6、doc に記載）。cursor.rs に `e4_` の単体テストを3つ。tsf: popup.rs に `Content::Registration`（灰色のプロンプトの行・カーソル位置に縦線の語の行・任意の候補の行）、新しい registration_ui.rs（候補が無いときの `ITfToolTipUIElement`、GetString はプロンプト＋語をそのまま連結）、candidate_ui.rs は登録中に候補があるとき同じ `ITfCandidateListUIElement` で libsekka の候補を届け、popup にはプロンプトと語を上に描く。mod.rs の `present` は登録を最優先してガイドを閉じ、`finish_composition` は登録中なら `Op::Write(Edit::default())` で読みを消してから終える（登録中でなければ従来の `Op::End`）。guide_ui.rs は変更なし。tests/client.rs に辞書の見出し（せっか・せき・か）と `e1_`・`registration_`・`registration_reset_` の本体（プロセス内と Windows のパイプ版）を足し、既存の `View` のリテラルに `..View::default()` を足した（期待は不変）。Verify（dispatch_driver verify）: pass（exit 0、証拠ではない）。i686 の clippy（sekka-tip）も手元で緑。
- 2026-12-09 — orchestrator Verify (sidecar gsd-path-verify/task-t003-verify): pass, exit 0; output tail:
  ```
     Compiling serde_json v1.0.157
     Compiling sekka-protocol v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t003-verify/windows-sekka/protocol)
     Compiling sekka-tip v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t003-verify/windows-sekka/tip)
     Compiling sekka v0.14.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t003-verify/libsekka)
     Compiling sekka-server v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t003-verify/windows-sekka/server)
      Finished `test` profile [unoptimized + debuginfo] target(s) in 2.49s
       Running unittests src/lib.rs (target/debug/build/sekka-protocol/e8f16109216e55ed/out/sekka_protocol-e8f16109216e55ed)
       Running unittests src/lib.rs (target/debug/build/sekka-server/b93377d8359411c0/out/sekka_server-b93377d8359411c0)
       Running unittests src/main.rs (target/debug/build/sekka-server/ce21b5ea0f65d247/out/sekka_server-ce21b5ea0f65d247)
       Running tests/appcontainer.rs (target/debug/build/sekka-server/3ece1507933ebc28/out/appcontainer-3ece1507933ebc28)
       Running tests/candidates.rs (target/debug/build/sekka-server/e2dc3f051ca2e3d4/out/candidates-e2dc3f051ca2e3d4)
       Running tests/registration.rs (target/debug/build/sekka-server/24e7214df0103e79/out/registration-24e7214df0103e79)
       Running tests/sessions.rs (target/debug/build/sekka-server/c8bac56583b5d591/out/sessions-c8bac56583b5d591)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/410fa98acb1fbab4/out/sekka_tip-410fa98acb1fbab4)
       Running tests/client.rs (target/debug/build/sekka-tip/1d39c2774b5401cc/out/client-1d39c2774b5401cc)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_tip
  ```
