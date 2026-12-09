---
id: T003
title: パイプのプロトコルを版 2 にして候補のページ・ガイド・プリエディットの状態・候補のクリックを運び、サーバがヒントのキー `;` を接続ごとに渡し、選び直し・文字種・ヒント・ページの打鍵列をサーバの統合テストに足す
wave: 2
deps: [T002]
status: done
agent: build_T003
base: 8cd034ff7b53b6eb22692db46bfa18faac8efe45
worktree: null
task_branch: null
files:
  - windows-sekka/protocol/src/lib.rs
  - windows-sekka/server/src/session.rs
  - windows-sekka/server/src/owner.rs
  - windows-sekka/server/tests/common/mod.rs
  - windows-sekka/server/tests/sessions.rs
  - windows-sekka/server/tests/candidates.rs
  - windows-sekka/Cargo.lock
---

# T003 — パイプのプロトコルを版 2 にして候補のページ・ガイド・プリエディットの状態・候補のクリックを運び、サーバがヒントのキー `;` を接続ごとに渡し、選び直し・文字種・ヒント・ページの打鍵列をサーバの統合テストに足す

## Context

Windows 版は、各アプリの中の薄い TIP と利用者ごとの辞書サーバ（`sekka-server.exe`、libsekka を rlib でリンクし `sekka::capi::sekka_*` だけを呼ぶ）を名前付きパイプ（JSON、1要求1応答）でつなぐ（M023）。今のプロトコル版 1 の `Output` は `eaten`・`forward`・`commit`・`preedit`・`cursor` だけで、候補・ページ・ラベル・ガイド・状態を運べず、`Request` に候補のクリックが無い（evidence-codebase.md § パイプのプロトコルは commit・preedit・cursor しか運ばず）。milestone SYNTHESIS「パイプのプロトコル版 2 の形」で、1要求1応答のまま `Output` に表示の全体のスナップショット（候補のページ・ガイドと残り時間・プリエディットの状態）を足し、`Request` に候補のクリック（絶対 index）を足すと決めた。サーバは版 1 の `Hello` に `Response::Error` を返し、TIP はそれを M023 の「つながらない」知らせとして見せる（E14、Settled「プロトコルの版」）。また、今のサーバはヒントのキーを設定していないので `;` で絞り込めない（evidence-codebase.md § Windows のサーバはヒントのキーを設定しておらず）。M026 の設定までは、サーバの定数 `;` を接続ごとに libsekka に渡す（Q2「サーバの定数」）。サーバの統合テストは今 KEYSTROKE_TABLE の5行と接続の分離だけなので、選び直し・文字種・ヒント・ページの打鍵列を足し、Windows の CI（`windows-sekka` ジョブ）で実のパイプでも回す（SC7）。手順書（T007）の期待値はこのテストで確かめた値から書く（LESSONS 023）。

## Approach

- プロトコル（`windows-sekka/protocol/src/lib.rs`）は Interface contract の形にする。符号化は今のまま serde_json。`frame_` の往復の単体テストに新しい項目（候補のページ・ガイド・状態・`Click`）を足す。
- サーバ（`windows-sekka/server/src/session.rs`）:
  - `Output` を詰めるたびに、libsekka の関数の結果だけからスナップショットを作る: `sekka_context_get_preedit_state` → `state`、候補ウィンドウが開いていれば（`sekka_context_get_page_start` ≥ 0）ページの候補（`sekka_context_get_candidates` の `offset = page_start`・`max_count = page_candidate_count`）・各位置のラベル（`sekka_context_get_page_label`）・選択位置（`sekka_context_get_candidate_index - page_start`）・現在ページ・総ページ・`first_index = page_start` → `candidates`、`sekka_context_get_guide` が空でなければその文字列と `sekka_context_guide_remaining_ms` → `guide`。サーバは並べ替え・絞り込み・計算をしない（判断は libsekka、`session.rs:5-9` の doc）。
  - N1（judgment、SC1）: Must not「候補ウィンドウが候補を並べ替える・絞り込む・省く（libsekka の結果を改変する）」。Detail「TIP とサーバが候補・ページ・ラベルを libsekka の関数の結果のまま写し、並べ替え・絞り込みのコードが無いことを最終レビューがコードで確かめる（憲章 III、CHARTER veto 3）」。
  - N2（judgment、SC4）: Must not「候補・ガイド・プリエディットの文字列をファイル・ログ・ネットワークに出す」。Detail「TIP とサーバに打鍵や文字列を書き出すログ・ファイル出力・ネットワーク接続が無いこと（パイプとユーザー辞書の学習の書き込みだけ）を最終レビューが確かめる（M023 の N1 を引き継ぐ）」。
  - `Request::Click { index }` は `sekka_context_select_candidate(index)` と `sekka_context_confirm_candidate` を呼び、確定した文字列と後のスナップショットを `Response::Output`（`eaten: false`・`forward: false`）で返す（fcitx5-sekka の `SekkaCandidateList::selectAt`、`sekkacandidatelist.cpp:97-118` と同じ2つの呼び出し）。
  - `Session::new` で接続ごとにヒントのキー `;`（keysym `0x3B`、修飾無し）を `sekka_context_set_hint_key_with_modifiers` で渡す。定数は `session.rs` に1か所（doc に「M026 の設定まで」）。N7（judgment、SC3）: Must not「ヒントのキー `;` の既定を libsekka のコンテキストの既定に入れて Linux 版の挙動を変える」。Detail「libsekka の新しいコンテキストの既定（ヒント無効）が変わっていないことを最終レビューが確かめる（Q2 の裁定）」。libsekka は触らない。
  - 版の違う `Hello` は今と同じく `Response::Error`（版 2 だけを受け付ける）。
  - `unsafe` は `sekka::capi` の呼び出しの境界だけで、各ブロックの直前に `// SAFETY:`（憲章 原則 I）。本番のコードが呼ぶ libsekka は `sekka::capi` だけ。
  - `owner.rs` の単体テストが版や `Output` の形に依っていれば合わせる。
- テスト:
  - `windows-sekka/server/tests/common/mod.rs` のテスト用のマスター辞書に、8件以上（ページ送りが見えるよう 15 件程度）の候補を持つ読み、候補が1件だけの読み、`かんどう`（感動・間道 など、先頭は 感動）と `あいだ`（間 など）を足す（SYNTHESIS Pitfalls (i)）。既存の見出し（かんじ・かんj・おこなu）とその候補の並びは変えない（KEYSTROKE_TABLE が使う）。Ctrl-N・Ctrl-P・Esc・Ctrl-G・BackSpace・Ctrl-A・Ctrl-U・Ctrl-I・Ctrl-K・Ctrl-L・Ctrl-E・`;`・クリックの打鍵を作る小道具を足す（Windows が報告する形: Ctrl 付きの英字は `ToUnicodeEx` が制御文字を返す。`ctrl_j` の形にそろえる）。
  - `windows-sekka/server/tests/sessions.rs` は、`Output` の新しい項目に合わせて既存のテストの比べ方を直すだけで、期待（打鍵表のプリエディット・確定・`forward`）は変えない。
  - 新しい `windows-sekka/server/tests/candidates.rs` に、sessions.rs と同じくプロセス内の接続（全 OS）と `#[cfg(windows)]` の実のパイプの両方で回すテストを置く（名前の頭で Verify が探す）。期待値は fcitx5-sekka の README の選び直しの操作表・「ヒントによる候補の絞り込み」の節と、同じ打鍵の E2E（`e2e/test_key_operations.py`・`test_candidate_paging.py`・`test_staged_kana_switch.py`・`test_hint_narrowing.py`・`test_hint_after_conversion.py`・`test_realtime_guide.py`）から写す:
    - `page_labels_`: `Kanji` + Ctrl-J + Ctrl-J で `candidates` が開き、ラベル `a. `〜`l. `・1ページ目・先頭の選択・`first_index` 0。ラベルのキー（例 `s`）でそのページのその位置の候補が確定し `forward: false`（改行は入らない）。15件程度の読みで Ctrl-N を重ねると2ページ目以降と最後のページ（7件に満たない分だけラベル）が返る（E1 のサーバの分）。
    - `reselect_`: 候補ウィンドウの表示中の Ctrl-J・Ctrl-N（最後の次は最初）・Ctrl-P（最初の前は最後）・Enter（確定して `forward: true`）・Esc と Ctrl-G（選び直しを始める前の候補に戻る）・BackSpace（候補ウィンドウを閉じてローマ字の最後の1文字を消す）・Ctrl-A・Ctrl-U・Ctrl-I・Ctrl-K・Ctrl-L・Ctrl-E（漢字・ひらがな・カタカナ・カタカナ・半角英字・全角英字）と、第1候補の表示中の `Kanji` Ctrl-J Ctrl-K → カンジ（SC2）。
    - `hint_`: `Kandou;aida` + Ctrl-J → 間道、`Kandou` Ctrl-J の後に `;aida` + Ctrl-J → 間道、その途中の Esc で 感動 に戻る（SC3）。
    - `e5_`: 候補が1件だけの語で Ctrl-N・Ctrl-P・Ctrl-J を押しても Linux 版と同じ結果（libsekka のまま）。
    - `e6_`: 選び直しを始める前の候補に戻った後の Esc・Ctrl-G をもう一度押したときも Linux 版と同じ結果。
    - `e7_`: どの候補にも合わないヒント（`Kandou;zzzz` + Ctrl-J）は fcitx5-sekka の README と同じ結果。
    - `e9_`: Ctrl-J の直後の `guide` の `remaining_ms` が 0 より大きく 30000 以下で、次の打鍵の応答で新しいガイド（または `None`）に置き換わる（残り時間の受け渡し）。
    - `guide_and_candidates_`: どの打鍵の応答でも `guide` と `candidates` が同時に `Some` にならない（SYNTHESIS For the planner の最後の項、作者の問い「ポップアップと候補選択のポップアップって干渉しない?」への答えを守る）。
    - `click_`: `Click { index }` でページの2件目（と2ページ目の候補）を確定すると、その候補が `commit` に入り候補ウィンドウが閉じる。
    - `e14_version_`: 版 1 の `Hello` に `Response::Error` が返り、その接続では版 2 の `Hello` で話し直せる（または接続を作り直せる）ことの、サーバの側の確かめ。
- TIP（`windows-sekka/tip`）・tsf-testhost・testsupport は触らない。プロトコルの型を足すだけで、それらは版の定数と `Output` の項目名で使っているのでそのまま通る見込み。通らなければ NEEDS-ORCHESTRATOR で止める。
- `windows-sekka/Cargo.lock` は依存を足したときだけ変わる（足さなくてよい）。ルート CI（`.github/workflows/ci.yml`）は変えない（新しいテストファイルは `cargo test --workspace --locked` が拾う）。

## Interface contract

- `libsekka/src/capi.rs` に足す（既存の関数は不変。T003 のサーバが `sekka::capi::*` として、T005 の fcitx5-sekka が `fcitx5-sekka/src/sekka.h` の手書きの宣言で呼び、T006 が README に書く）:
  ```rust
  /// Values of `sekka_context_get_preedit_state`.
  pub const SEKKA_PREEDIT_EMPTY: c_int = 0;
  pub const SEKKA_PREEDIT_INPUT: c_int = 1;
  pub const SEKKA_PREEDIT_CONVERTED: c_int = 2;

  pub unsafe extern "C" fn sekka_context_get_preedit_state(ctx: *mut SekkaContextFfi) -> c_int;
  pub unsafe extern "C" fn sekka_context_get_page_start(ctx: *mut SekkaContextFfi) -> c_int;
  pub unsafe extern "C" fn sekka_context_get_page_candidate_count(ctx: *mut SekkaContextFfi) -> c_int;
  pub unsafe extern "C" fn sekka_context_get_page_count(ctx: *mut SekkaContextFfi) -> c_int;
  pub unsafe extern "C" fn sekka_context_get_current_page(ctx: *mut SekkaContextFfi) -> c_int;
  pub unsafe extern "C" fn sekka_context_get_page_label(ctx: *mut SekkaContextFfi, position: c_int) -> *mut c_char;
  pub unsafe extern "C" fn sekka_context_next_page(ctx: *mut SekkaContextFfi) -> c_int;
  pub unsafe extern "C" fn sekka_context_prev_page(ctx: *mut SekkaContextFfi) -> c_int;
  pub unsafe extern "C" fn sekka_context_select_page(ctx: *mut SekkaContextFfi, page: c_int) -> c_int;
  pub unsafe extern "C" fn sekka_context_set_sands(ctx: *mut SekkaContextFfi, enabled: c_int) -> c_int;
  pub unsafe extern "C" fn sekka_context_set_sticky_key(ctx: *mut SekkaContextFfi, keysym: u32, modifiers: u32) -> c_int;
  pub unsafe extern "C" fn sekka_context_set_hint_key_with_modifiers(ctx: *mut SekkaContextFfi, keysym: u32, modifiers: u32) -> c_int;
  ```
  C の宣言（cbindgen のヘッダと `fcitx5-sekka/src/sekka.h` に同じ形で出る）: `int sekka_context_get_preedit_state(SekkaContextFfi *ctx);`・`int sekka_context_get_page_start(SekkaContextFfi *ctx);`・`int sekka_context_get_page_candidate_count(SekkaContextFfi *ctx);`・`int sekka_context_get_page_count(SekkaContextFfi *ctx);`・`int sekka_context_get_current_page(SekkaContextFfi *ctx);`・`char *sekka_context_get_page_label(SekkaContextFfi *ctx, int position);`・`int sekka_context_next_page(SekkaContextFfi *ctx);`・`int sekka_context_prev_page(SekkaContextFfi *ctx);`・`int sekka_context_select_page(SekkaContextFfi *ctx, int page);`・`int sekka_context_set_sands(SekkaContextFfi *ctx, int enabled);`・`int sekka_context_set_sticky_key(SekkaContextFfi *ctx, uint32_t keysym, uint32_t modifiers);`・`int sekka_context_set_hint_key_with_modifiers(SekkaContextFfi *ctx, uint32_t keysym, uint32_t modifiers);`
- 意味（n = `sekka_context_get_candidate_count`、k = 選択キーの文字数（既定 `asdfjkl` で 7）、i = `sekka_context_get_candidate_index`。どれも `active()`（単語登録中は一番内側の段）に従う。「候補ウィンドウが開いている」は n > 0）:
  - `sekka_context_get_page_start`: 開いていれば i ≥ 0 のとき `(i / k) * k`、i < 0 のとき 0。閉じている・NULL・パニックは -1。
  - `sekka_context_get_page_candidate_count`: 開いていれば `min(k, n - page_start)`。閉じている・NULL・パニックは 0。
  - `sekka_context_get_page_count`: 開いていれば `(n + k - 1) / k`。閉じている・NULL・パニックは 0。
  - `sekka_context_get_current_page`: 開いていれば `page_start / k`（0 始まり）。閉じている・NULL・パニックは -1。
  - `sekka_context_get_page_label(ctx, position)`: 0 ≤ position < page_candidate_count のとき、選択キーの position 番目の1文字の後に `". "` を付けた文字列（既定で position 0 は `"a. "`、6 は `"l. "`）。`sekka_free_string` で解く。範囲外・閉じている・NULL・パニックは NULL。
  - `sekka_context_next_page`: 開いていて `page_start + k < n` のとき、候補 `page_start + k` を `sekka_context_select_candidate` と同じ道で選んで 1。`sekka_context_prev_page`: 開いていて `page_start > 0` のとき、候補 `page_start - k` を選んで 1。`sekka_context_select_page(ctx, page)`: 開いていて `0 ≤ page * k < n` のとき、候補 `page * k` を選んで 1。どれも何も確定せず、それ以外（最後のページの次・最初のページの前・範囲外・閉じている・NULL・パニック）は何も変えずに 0。
  - `sekka_context_get_preedit_state`: `sekka_context_get_preedit` が空なら `SEKKA_PREEDIT_EMPTY`。第1候補をプリエディットに置いている（`has_staged_candidate()`）か選び直し中（n > 0）なら `SEKKA_PREEDIT_CONVERTED`。それ以外は `SEKKA_PREEDIT_INPUT`。単語登録中の値は doc に書く。NULL・パニックは `SEKKA_PREEDIT_EMPTY`。
  - `sekka_context_set_sands(ctx, enabled)`: SandS だけを `enabled != 0` にする。sticky のキー・ヒントのキー・`space_is_trigger` は変えない。押されたままの Space と保留の sticky のキーを捨てる。適用したら 1、NULL・パニックは 0。新しい context は SandS 無効（既存のまま）。
  - `sekka_context_set_sticky_key(ctx, keysym, modifiers)`: `modifiers != 0` なら受け付けず sticky を無効にして 0。`keysym == 0` なら無効にして 1。それ以外は `sekka_context_set_key_options` の `sticky_keysym` と同じ受け付け方で、受け付けたら 1、受け付けなければ無効にして 0。SandS と `space_is_trigger` は変えない。押されたままの Space と保留の sticky のキーを捨てる。ヒントのキーと同じキーなら sticky が勝つ（既存の `apply_hint_key`）。NULL・パニックは 0。
  - `sekka_context_set_hint_key_with_modifiers(ctx, keysym, modifiers)`: `modifiers != 0` なら受け付けずヒントを無効にして 0。それ以外は `sekka_context_set_hint_key(ctx, keysym)` と同じ（戻り値も）。NULL・パニックは 0。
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

## Intent coverage

- SC2
- SC3
- SC7

## Acceptance criteria

1. SC7（Windows の CI の分）: `windows-sekka/server/tests/candidates.rs` の候補のページ・ラベル・選び直し・文字種・ヒントの打鍵列のテスト（`page_labels_`・`reselect_`・`hint_`・`e5_`・`e6_`・`e7_`・`e9_`・`guide_and_candidates_`・`click_`・`e14_version_`）が、Linux ではプロセス内の接続で通り、`#[cfg(windows)]` の実のパイプの版も持つ（Windows の CI の `windows-sekka` ジョブの `cargo test --workspace --locked` で走り、緑はその run が証拠）。E14（held-out）: パイプのプロトコルを版 2 に上げても、サーバは版 1 のクライアントにエラーの応答を返すことを `e14_version_` が確かめる（TIP が版の違いを M023 の知らせとして見せる側は T004）。`PROTOCOL_VERSION` が 2 で、プロトコルが Interface contract の形。
2. SC2（サーバの分）: `reselect_` が、候補ウィンドウの表示中の Ctrl-J・Ctrl-N（最後の次は最初）・Ctrl-P（最初の前は最後）・Enter（確定して `forward: true`）・Esc と Ctrl-G（選び直しを始める前の候補に戻る）・BackSpace（候補ウィンドウを閉じてローマ字の最後の1文字を消す）・Ctrl-A・Ctrl-U・Ctrl-I・Ctrl-K・Ctrl-L・Ctrl-E と、第1候補の表示中の `Kanji` Ctrl-J Ctrl-K → カンジ が fcitx5-sekka の README の選び直しの操作表と同じ結果になることを確かめる。E5（held-out）: 候補が1件だけの語で Ctrl-N・Ctrl-P・Ctrl-J を押しても Linux 版と同じ結果（libsekka のまま）であることを `e5_` が確かめる。E6（held-out）: 選び直しを始める前の候補に戻った後の Esc・Ctrl-G をもう一度押したときも Linux 版と同じ結果（libsekka のまま）であることを `e6_` が確かめる。
3. SC3（サーバの分）: サーバが接続ごとにヒントのキー `;` を libsekka に渡し、`hint_` が `Kandou;aida` + Ctrl-J → 間道、`Kandou` Ctrl-J の後の `;aida` + Ctrl-J → 間道、その途中の Esc で 感動 に戻ることを確かめる。E7（held-out）: どの候補にも合わないヒント（例: `Kandou;zzzz` + Ctrl-J）は fcitx5-sekka の README と同じ結果（libsekka のまま）であることを `e7_` が確かめる。libsekka の新しいコンテキストの既定（ヒント無効）は変わらない（N7）。
4. `page_labels_` が `Kanji` + Ctrl-J + Ctrl-J のラベル `a. `〜`l. `・先頭の選択・ラベルのキーでの確定（`forward: false`）と、最後のページのラベルの数を確かめる。`e9_` がガイドの残り時間の受け渡しを、`guide_and_candidates_` がガイドと候補のページが同時に入らないことを、`click_` がクリックでの確定を確かめる。
5. 既存の `sessions.rs` の打鍵表・接続の分離・Reset・写せないキーのテストが期待を変えずに通る。`windows-sekka` で `cargo fmt --all --check`・ホストと `x86_64-pc-windows-msvc` の `cargo clippy --workspace --all-targets -- -D warnings`・`cargo test --workspace` が緑。本番のサーバのコードは libsekka を `sekka::capi` 経由でだけ呼び、`session.rs` とプロトコルに文字列を出力する処理が無い（N2）。

## Verify

```bash
set -e
export LC_ALL=C && grep -qF 'pub const PROTOCOL_VERSION: u32 = 2;' windows-sekka/protocol/src/lib.rs && for p in page_labels_ reselect_ hint_ e5_ e6_ e7_ e9_ guide_and_candidates_ click_ e14_version_; do grep -qE "fn ${p}" windows-sekka/server/tests/candidates.rs || { echo "missing $p in candidates.rs"; exit 1; }; done && test -z "$(grep -rnE 'sekka::(context|dictionary|key_options|key_map|candidate|romaji|conversion|hint|fuzzy|kana_romaji|roman_index|symspell)' windows-sekka/server/src)" && test -z "$(grep -nE 'println!|eprintln!|print!|dbg!|std::fs|TcpStream|TcpListener|UdpSocket' windows-sekka/server/src/session.rs windows-sekka/protocol/src/lib.rs)" && grep -qF 'sekka_context_set_hint_key_with_modifiers' windows-sekka/server/src/session.rs && grep -qF 'sekka_context_get_page_label' windows-sekka/server/src/session.rs && grep -qF 'sekka_context_get_preedit_state' windows-sekka/server/src/session.rs && nix develop --command bash -c 'set -euo pipefail; export CARGO_NET_OFFLINE=true; cd windows-sekka; cargo fmt --all --check; cargo clippy --offline --locked --workspace --all-targets -- -D warnings; cargo clippy --offline --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings; cargo test --offline --locked --workspace; L="$(cargo test --offline --locked --workspace -- --list 2>/dev/null)"; for p in page_labels_ reselect_ hint_ e5_ e6_ e7_ e9_ guide_and_candidates_ click_ e14_version_ keystroke_table_ e14_connections_ frame_; do printf "%s\n" "$L" | grep -qE "(^|::)${p}[A-Za-z0-9_]*: test$" || { echo "missing test $p"; exit 1; }; done'
```
<!-- 実のパイプの版（#[cfg(windows)]）は Windows の CI でだけ走り、手元ではホストのテストと windows のターゲットの clippy でコンパイルを確かめる。後の T004・T007 が TIP を足しても落ちないよう、TIP の中身は見ない（LESSONS 022）。 -->

Heavy: yes

## Log

- 2026-12-09 — created by planner
- 2026-12-09 — build_T003: プロトコルを版 2 に（`PROTOCOL_VERSION = 2`、`Request::Click`・`PreeditState`・`CandidatePage`・`Guide`、`Output` に `state`・`candidates`・`guide`。frame_ の往復テストに足した）。`session.rs` は `Output` を詰めるたびに `sekka_context_get_preedit_state`・`get_page_start`/`get_page_candidate_count`/`get_page_count`/`get_current_page`/`get_candidate_index`・`get_candidates`（offset = page_start）・`get_page_label`・`get_guide`/`guide_remaining_ms` の結果だけからスナップショットを作る（並べ替え・絞り込み・ログ・ファイル出力なし）。`Click` は `select_candidate` + `confirm_candidate`。`Session::new` で `sekka_context_set_hint_key_with_modifiers(ctx, 0x3B, 0)`（定数 `HINT_KEYSYM` は session.rs に1か所、libsekka は触らない）。テスト辞書に こう（15件）・ねこ（1件）・かんどう・あいだ を足し（既存の見出しは不変）、Ctrl＋英字・Esc・BackSpace・`;`・クリックの小道具を足した。sessions.rs は Enter の比べ方に `..Output::default()` を足しただけ。新しい candidates.rs に page_labels_・reselect_・hint_・e5_・e6_・e7_・e9_・guide_and_candidates_・click_・e14_version_ をプロセス内と `#[cfg(windows)]` の実のパイプの両方で置いた。期待は libsekka の実の結果で README・E2E と照合（同じサーバの中で確定すると学習で順が変わるため、Esc・Ctrl-G の戻り先は Ctrl-J 直後の第1候補を記録して比べる）。owner.rs・Cargo.lock は変更なし。Verify（dispatch_driver verify、--with-regressions も）: pass（exit 0）。実のパイプの版は Windows の CI でだけ走る。
- 2026-12-09 — orchestrator Verify (sidecar gsd-path-verify/task-t003-verify): pass, exit 0; output tail:
  ```
     Compiling serde_json v1.0.157
     Compiling serde v1.0.229
     Compiling sekka-protocol v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t003-verify/windows-sekka/protocol)
     Compiling sekka-tip v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t003-verify/windows-sekka/tip)
     Compiling sekka v0.13.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t003-verify/libsekka)
     Compiling sekka-server v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t003-verify/windows-sekka/server)
      Finished `test` profile [unoptimized + debuginfo] target(s) in 2.52s
       Running unittests src/lib.rs (target/debug/build/sekka-protocol/e8f16109216e55ed/out/sekka_protocol-e8f16109216e55ed)
       Running unittests src/lib.rs (target/debug/build/sekka-server/eb4ce29fd0dae340/out/sekka_server-eb4ce29fd0dae340)
       Running unittests src/main.rs (target/debug/build/sekka-server/0aac1c9f870f5a98/out/sekka_server-0aac1c9f870f5a98)
       Running tests/appcontainer.rs (target/debug/build/sekka-server/9353dd9c515ef03e/out/appcontainer-9353dd9c515ef03e)
       Running tests/candidates.rs (target/debug/build/sekka-server/524e0f19af615db2/out/candidates-524e0f19af615db2)
       Running tests/sessions.rs (target/debug/build/sekka-server/528d72880c9d58df/out/sessions-528d72880c9d58df)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/0e60cfc9c4a0a2d9/out/sekka_tip-0e60cfc9c4a0a2d9)
       Running tests/client.rs (target/debug/build/sekka-tip/2a8c6fd8b69132d1/out/client-2a8c6fd8b69132d1)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_tip
  ```
