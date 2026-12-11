---
id: T002
title: パイプのプロトコルを版 3 にして単語登録の状態・読み・プロンプト・組み立て中の語とカーソルを運び、単語登録・2つのクライアント（1つは AppContainer の中）の間の登録と学習の共有・起こし直した後の永続の打鍵列をサーバの統合テストに足す
wave: 1
deps: []
status: done
agent: build_T002
base: 2dad6d100cce6e37986592528485de999037bab7
worktree: null
task_branch: null
files:
  - windows-sekka/protocol/src/lib.rs
  - windows-sekka/server/src/session.rs
  - windows-sekka/server/tests/common/mod.rs
  - windows-sekka/server/tests/registration.rs
  - windows-sekka/server/tests/candidates.rs
  - windows-sekka/server/tests/sessions.rs
  - windows-sekka/server/tests/appcontainer.rs
  - windows-sekka/testsupport/src/main.rs
---

# T002 — パイプのプロトコルを版 3 にして単語登録を運び、単語登録・共有・永続の打鍵列をサーバの統合テストに足す

## Context

libsekka 0.14.0 には単語登録の C ABI が既にある: `sekka_context_is_registering`・`sekka_context_get_registration_reading`（いちばん外側の段の読み、アプリの入力位置に出すもの）・`sekka_context_get_registration_prompt`（入れ子の段の読みを並べ `登録 ` を付けたもの）、登録中は `sekka_context_get_preedit` が組み立て中の語、`sekka_context_get_preedit_cursor_pos` がその語の中のカーソル（UTF-8 のバイト位置）、`sekka_context_get_preedit_state` がいちばん内側の段の状態を返す（`libsekka/src/capi.rs:1923-1990`・`2515-2536`、fcitx5-sekka の `updateRegistrationPanel`、`fcitx5-sekka/src/sekka.cpp:344-410`）。ところが今のプロトコル版 2 の `Output` には登録の情報が無く、サーバは登録中も `preedit` に組み立て中の語を入れるだけなので、TIP は composition に読みでなく語を書き、読みとプロンプトはどこにも出ない（evidence-codebase.md § 単語登録はプロトコルにもサーバにも TIP にも通っていない）。SYNTHESIS「プロトコル」で、版を 3 に上げ、版の不一致は `Response::Error`（TIP は M023 の知らせに落とす）と決めた。サーバは利用者ごとに1つで、1本の owner スレッドが全接続の context と1つのユーザー辞書（sled）を持つので、登録と学習の共有はこの構成で成り立つ（SYNTHESIS「プロセス構成」）。永続は sled の背景の書き出し（約 500ms）と Shutdown の保存に任せ、打鍵の列に同期の保存を積まない（SYNTHESIS「永続」、LESSONS 024）。単語登録・共有・永続のサーバのテストは今は無い（evidence-codebase.md § windows-sekka には単語登録・共有・永続のテストが無い）。

## Approach

- プロトコル（`windows-sekka/protocol/src/lib.rs`）は Interface contract の形にする。`PROTOCOL_VERSION` の doc に版 3 で足したものを書く。`frame_` の往復の単体テストに `registration` が `Some` の `Output` を足す。
- サーバ（`windows-sekka/server/src/session.rs`）: `Output` を詰めるたびに、`sekka_context_is_registering` が 1 なら `sekka_context_get_registration_reading`・`sekka_context_get_registration_prompt`・`sekka_context_get_preedit`・`sekka_context_get_preedit_cursor_pos` の結果だけから `Registration` を作り、0 なら `None`。`preedit`・`cursor`・`state`・`candidates`・`guide` は今のまま libsekka の結果（登録中は語・語の中のカーソル・いちばん内側の段の状態・いちばん内側の段の候補のページ）を写す。サーバは判断・並べ替え・文言の組み立てをしない（`session.rs` 冒頭の doc）。
  - N1（judgment、SC1）: Must not「登録中の候補ウィンドウが候補を並べ替える・絞り込む・省く（libsekka の結果を改変する）」。Detail「TIP とサーバが登録の段の候補・ページ・ラベル・読み・プロンプト・語を libsekka の関数の結果のまま写し、並べ替え・絞り込み・独自の文言のコードが無いことを最終レビューがコードで確かめる（憲章 III、CHARTER veto 3）」。
  - N2（judgment、SC2）: Must not「登録した語・読み・打鍵をファイル・ログ・ネットワークに出す」。Detail「TIP とサーバに、ユーザー辞書（sled）への書き込みとパイプ以外の出力（ログ・ファイル・ネットワーク）が無いことを最終レビューが確かめる（M023・M024 の N2 を引き継ぐ）」。テスト用のプローブ（testsupport）も `[PROBE]` の行に読み・語そのものを出さない（今の「never the text itself」のまま）。
  - N5（judgment、SC6）: Must not「libsekka の単語登録の状態機械とユーザー辞書の保存方式を変えて、Linux 版の挙動を変える」。Detail「`libsekka/src` の差分に登録の状態機械とユーザー辞書の保存方式の変更が無いことを最終レビューが確かめる（ROADMAP の Scope: out、CHARTER veto 1）」。libsekka/ は触らない（project Verify の `git diff --quiet 1b25f33 -- libsekka` が縛る）。libsekka の結果が Linux 版と違って見えたら、libsekka を直さず NEEDS-ORCHESTRATOR で止める。
  - 版の違う `Hello` は今と同じく `Response::Error`（版 3 だけを受け付ける）。
  - 登録の確定・取消・`Reset` で `sekka_dictionary_save` を呼ばない。owner スレッドの1本の列に同期の保存や辞書を開く待ちを積まない（LESSONS 024: KEY_BUDGET を超えて次の接続の最初の打鍵が落ちた）。保存は今のとおり sled の背景の書き出しと `Command::Shutdown` の後だけ。`owner.rs` は変えない。
  - フォーカスの移動は今の `Request::Reset`（`sekka_context_finalize_for_reset` → `sekka_context_reset`）のまま。登録中の `finalize_for_reset` はいちばん外側の読みだけを `commit` に出し何も登録しない（`libsekka/src/context.rs:1206-1219`）ので、TIP がその `commit` を捨てれば何も登録・確定されない（T003）。新しい `Request` は足さない。
  - `unsafe` は `sekka::capi` の呼び出しの境界だけで、各ブロックの直前に `// SAFETY:`（憲章 原則 I）。返った文字列は今の `take_string` で解く。
- テスト:
  - `windows-sekka/server/tests/common/mod.rs` に、Ctrl-R・←・→・Home・End・Delete（Windows が報告する形。Ctrl 付きの英字は今の `ctrl()` の形）の小道具と、単語登録に使う読みを足す。テスト用のマスター辞書に「辞書に無い読み」がある前提にしない: どの打鍵で登録に入れるか（libsekka の `begin_registration` は直前の確定・置いた候補の読みが登録できるときだけ入る、`libsekka/src/context.rs:1019-1040`）は libsekka を一度呼んで確かめてから決め、その打鍵列を手順書（T004）が写す（LESSONS 023）。既存の見出し（かんじ・かんj・おこなu・こう・ねこ・かんどう・あいだ）とその候補の並びは変えない（ほかのテストが使う）。
  - 新しい `windows-sekka/server/tests/registration.rs` に、`candidates.rs` と同じくプロセス内の接続（全 OS）と `#[cfg(windows)]` の実のパイプの両方で回すテストを置く（名前の頭で Verify が探す）。期待値は fcitx5-sekka の README の単語登録の節（`fcitx5-sekka/README.md:108-126`）と、同じ打鍵の E2E（`e2e/test_word_registration.py`・`e2e/test_registration_cursor.py`・`e2e/test_candidate_paging.py` の単語登録の打鍵列）から写す。
    - `registration_`: 変換して Ctrl-R で `registration` が `Some`（読み・プロンプト・空の語）、語を打つと `word`・`cursor` が変わり、Enter で `registration` が `None` になって語が `commit` に出て、同じ読みの Ctrl-J でその語が第1候補に出る。登録中の Esc・Ctrl-G で Ctrl-R を押す直前の表示（その時の第1候補の `preedit`）に戻る。登録中の候補ウィンドウ（語を変換して Ctrl-J Ctrl-J）のラベルのキーで選んだ候補が語に入る（README の「単語を組み立てる段の候補ウィンドウでもラベルのキーが使え」）。← → Home End Delete BackSpace が語の中で効く。
    - `e1_`: Ctrl-R の直後（語が空）の `Output` が、`registration` に空でない `reading`・`prompt` と空の `word`・`cursor` 0 を持つ（TIP が composition を終えずに読みを保つための材料）。
    - `e2_`: 組み立てている途中の Ctrl-R（入れ子）で、`registration` がいちばん内側の段のプロンプト・語を出し（`reading` はいちばん外側の読みのまま）、Enter・Esc で1段ずつ外へ戻る（libsekka のまま）。
    - `e3_`: 語が空のままの Enter と、送り仮名付きの変換（`OkonaU` + Ctrl-J）での Ctrl-R（何もしない: `registration` が `None` のまま）が Linux 版と同じ結果（libsekka のまま）。
    - `e6_`: 2つの接続の片方で登録した語と学習した候補の順（2番目の候補を確定）が、もう片方の同じ読みの変換に出る（学習で第1候補が変わることを含む）。
    - `e10_`: プロセス内のサーバで登録と学習をした後、`Server::shutdown` で正しく止め、同じ `ServerConfig`（同じユーザー辞書）で `Server::start` し直すと、登録した語と学習した順が残っている。
    - `focus_reset_`（任意の名前でよいが Verify は `reset_` を含む名前を探す）: 登録中の `Request::Reset` の後、その接続で同じ読みを変換しても組み立てていた語が出ない（何も登録されない）。
  - `windows-sekka/server/tests/candidates.rs` の `e14_version_one_is_refused`（`assert_eq!(PROTOCOL_VERSION, 2)` と版 1 の `Hello`）を、版 3 のサーバが前の版（2）の `Hello` に `Response::Error` を返し、同じ接続で版 3 で話し直せることを確かめる `e14_` に直す。ほかの candidates.rs のテストの期待は変えない（`Output` の比べ方が `registration` で崩れるなら `..Output::default()` で合わせるだけ）。`sessions.rs` も同じく期待を変えない。
  - AppContainer の共有（E6 の AppContainer の分、Windows の CI でだけ走る）: `windows-sekka/testsupport/src/main.rs` のプローブに打鍵列を渡せる形（例: `--pipe <name> --register <keys>`・`--expect-first <keys>` のような引数。形は coder が決める）を足し、`windows-sekka/server/tests/appcontainer.rs` に、(a) AppContainer の外の接続で登録・学習した語を AppContainer の中のプローブが同じ読みの変換で第1候補として見る、(b) プローブが AppContainer の中で登録した語を外の接続が見る、のテストを足す。プローブは結果を `[PROBE] ... ok` の行で出し、読み・語そのものは出さない（N2）。既存の `appcontainer_client_reaches_the_server` と `--pipe <name>`・`--idle` の動きは変えない。
- TIP（`windows-sekka/tip`）・tsf-testhost は触らない。プロトコルに `Output` の項目を足すだけで、それらは版の定数と項目名で使っているのでそのまま通る見込み（`windows-sekka/tip/tests/client.rs` の `e14_version_error_passes_keys_and_tells_once` は「版 1 だけを話すサーバ」の偽物なので版 3 でもそのまま意味を保つ）。通らなければ NEEDS-ORCHESTRATOR で止める。
- `windows-sekka/Cargo.lock`・`Cargo.toml`・ルート CI（`.github/workflows/ci.yml`）は変えない（新しいテストファイルは `cargo test --workspace --locked` が拾い、プローブは `cargo build --workspace` で作られる）。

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
- SC2
- SC4
- SC6

## Acceptance criteria

1. SC1・SC6（サーバの単語登録と統合テストの分）: `windows-sekka/server/tests/registration.rs` の単語登録の打鍵列のテスト（`registration_`・`e1_`・`e2_`・`e3_`・`e6_`・`e10_`・`reset_` を含む名前）が、Linux ではプロセス内の接続で通り、`#[cfg(windows)]` の実のパイプの版も持つ（`e10_` はプロセス内だけでよい）。`windows-sekka/server/tests/appcontainer.rs` が AppContainer の中のプローブとの登録と学習の共有を確かめるテストを持つ（Windows の CI の `windows-sekka` ジョブの `cargo test --workspace --locked` で走り、緑はその run が証拠）。`PROTOCOL_VERSION` が 3 で、プロトコルが Interface contract の形。サーバの `Registration` は libsekka の4つの関数の結果だけから作る（N1）。E1（held-out、サーバの分）: Ctrl-R の直後（組み立て中の語が空）の `Output` が空でない読み・プロンプトと空の語・カーソル 0 を持つことを `e1_` が確かめる（TIP の側は T003）。E2（held-out）: 組み立てている途中の Ctrl-R（入れ子の登録）は、いちばん内側の段の読み・プロンプト・語を出し、確定・取消で1段ずつ外へ戻る（libsekka のまま）ことを `e2_` が確かめる。E3（held-out）: 語が空のまま Enter を押したときと、送り仮名付きの変換で Ctrl-R を押したとき（何もしない）は Linux 版と同じ結果（libsekka のまま）であることを `e3_` が確かめる。E14（held-out）: プロトコルの版を上げたとき（2→3）、サーバは前の版のクライアントにエラーの応答を返すことを `candidates.rs` の `e14_` が確かめる（TIP が版の違いを M023 の知らせとして見せる側は既存の `tip/tests/client.rs::e14_version_error_passes_keys_and_tells_once`）。
2. SC2（サーバの分）: E6（held-out）: 2つの接続（1つは AppContainer の中のクライアント）の片方で登録・学習した語が、もう片方の同じ読みの変換に出ることを、`registration.rs` の `e6_`（プロセス内と実のパイプの2接続）と `appcontainer.rs` の AppContainer のプローブとのテスト（両方向）が確かめる。プローブと本番のコードは読み・語・打鍵をファイル・ログ・ネットワークに出さない（N2）。
3. SC4（サーバの分）: E10（held-out）: サーバの統合テストで、登録・学習の後にサーバを正しく止めて（Shutdown）起こし直すと、登録した語と学習した順が残っていることを `e10_` が確かめる。`session.rs` は `sekka_dictionary_save` を呼ばず、`owner.rs` は変えない（打鍵の列に同期の保存を積まない、LESSONS 024）。
4. 既存の `sessions.rs` の打鍵表・接続の分離・Reset・写せないキーのテストと、`candidates.rs` の `e14_` 以外のテストが期待を変えずに通る。windows-sekka の `cargo fmt --all --check`・ホストと `x86_64-pc-windows-msvc` の `cargo clippy --workspace --all-targets -- -D warnings`・`cargo test --workspace` が緑。libsekka/ は変えない（N5）。

## Verify

```bash
set -e; export LC_ALL=C; grep -qF 'pub const PROTOCOL_VERSION: u32 = 3;' windows-sekka/protocol/src/lib.rs && grep -qF 'pub struct Registration' windows-sekka/protocol/src/lib.rs && grep -qE 'pub registration: Option<Registration>' windows-sekka/protocol/src/lib.rs && for f in sekka_context_is_registering sekka_context_get_registration_reading sekka_context_get_registration_prompt; do grep -qF "$f" windows-sekka/server/src/session.rs || { echo "session.rs does not call $f"; exit 1; }; done && ! grep -nF 'sekka_dictionary_save' windows-sekka/server/src/session.rs && test -z "$(grep -rnE 'sekka::(context|dictionary|key_options|key_map|candidate|romaji|conversion|hint|fuzzy|kana_romaji|roman_index|symspell|registration)' windows-sekka/server/src)" && test -z "$(grep -nE 'println!|eprintln!|print!|dbg!|std::fs|TcpStream|TcpListener|UdpSocket' windows-sekka/server/src/session.rs windows-sekka/protocol/src/lib.rs)" && ! grep -nF 'assert_eq!(PROTOCOL_VERSION, 2)' windows-sekka/server/tests/candidates.rs && grep -qF 'cfg(windows)' windows-sekka/server/tests/registration.rs && grep -qE 'fn [a-z0-9_]*(shar|regist)[a-z0-9_]*\(' windows-sekka/server/tests/appcontainer.rs && git diff --quiet 1b25f3307bc63c315d7e5a6c95a96df44382f93e -- libsekka && nix develop --command bash -c 'set -euo pipefail; export CARGO_NET_OFFLINE=true; cd windows-sekka; cargo fmt --all --check; cargo clippy --offline --locked --workspace --all-targets -- -D warnings; cargo clippy --offline --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings; cargo test --offline --locked --workspace; R="$(cargo test --offline --locked -p sekka-server --test registration -- --list 2>/dev/null)"; for p in registration_ e1_ e2_ e3_ e6_ e10_; do printf "%s\n" "$R" | grep -qE "(^|::)${p}[A-Za-z0-9_]*: test$" || { echo "missing registration test $p"; exit 1; }; done; printf "%s\n" "$R" | grep -qE "reset[A-Za-z0-9_]*: test$" || { echo "missing registration reset test"; exit 1; }; C="$(cargo test --offline --locked -p sekka-server --test candidates -- --list 2>/dev/null)"; printf "%s\n" "$C" | grep -qE "(^|::)e14_[A-Za-z0-9_]*: test$" || { echo "missing e14_ in candidates.rs"; exit 1; }; L="$(cargo test --offline --locked --workspace -- --list 2>/dev/null)"; for p in keystroke_table_ e14_connections_ page_labels_ reselect_ hint_ frame_; do printf "%s\n" "$L" | grep -qE "(^|::)${p}[A-Za-z0-9_]*: test$" || { echo "existing test $p lost"; exit 1; }; done'
```
<!-- 実のパイプの版と appcontainer.rs（#[cfg(windows)]）は Windows の CI でだけ走り、手元ではホストのテストと windows のターゲットの clippy でコンパイルを確かめる。後の T003 が TIP を変えても落ちないよう、TIP の中身は見ない（LESSONS 022）。 -->

Heavy: yes

## Log

- 2026-12-10 — created by planner
- 2026-12-10 — build_T002: プロトコルを版 3 にし `Registration`・`Output.registration` を足した（Interface contract のとおり。`Response` は形を変えず、clippy の large_enum_variant を理由付きの `#[allow]` で抑えた）。session.rs は `sekka_context_is_registering` が 1 のときだけ `_get_registration_reading`・`_get_registration_prompt`・preedit・preedit の cursor から `Registration` を作る（保存は呼ばない、owner.rs は不変）。テスト辞書に e2e と同じ登録用の見出し（せっか/赤化・せき/石/席・か/火・いし/石）を足し、registration.rs（registration_・e1_・e2_・e3_・e6_・e10_・focus_reset_、プロセス内と #[cfg(windows)] の実パイプ）、candidates.rs の e14_previous_version_is_refused（版 2 と 1 を拒否し同じ接続で版 3 に）、プローブの `--keys <keys> [--expect-preedit <text>] [--expect-commit <text>]`（結果は `[PROBE]` の行で合否だけ）と appcontainer.rs の両方向の共有テストを足した。登録に入る打鍵列（テスト辞書）: `Sekka C-j C-r Seki C-j Ka C-j Enter` で せっか=石火 を登録して確定、学習は `Seki C-j C-j s`（席）。入れ子は `Sekka C-j C-r Seki C-j C-r Ishi C-j Enter Ka C-j Enter`。
- 2026-12-10 — build_T002: Verify（dispatch_driver verify）pass（exit 0）。実パイプ版と appcontainer.rs は Windows の CI でだけ走る（手元は windows ターゲットの clippy でコンパイルのみ確認）。
- 2026-12-09 — orchestrator Verify (sidecar gsd-path-verify/task-t002-verify): pass, exit 0; output tail:
  ```
     Compiling serde v1.0.229
     Compiling sekka-protocol v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t002-verify/windows-sekka/protocol)
     Compiling sekka-tip v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t002-verify/windows-sekka/tip)
     Compiling sekka v0.14.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t002-verify/libsekka)
     Compiling sekka-server v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t002-verify/windows-sekka/server)
      Finished `test` profile [unoptimized + debuginfo] target(s) in 2.51s
       Running unittests src/lib.rs (target/debug/build/sekka-protocol/e8f16109216e55ed/out/sekka_protocol-e8f16109216e55ed)
       Running unittests src/lib.rs (target/debug/build/sekka-server/14826eef22ba7820/out/sekka_server-14826eef22ba7820)
       Running unittests src/main.rs (target/debug/build/sekka-server/32e9fa6b61e0bba2/out/sekka_server-32e9fa6b61e0bba2)
       Running tests/appcontainer.rs (target/debug/build/sekka-server/5765ad6181e5a3f7/out/appcontainer-5765ad6181e5a3f7)
       Running tests/candidates.rs (target/debug/build/sekka-server/193185a8f2c54311/out/candidates-193185a8f2c54311)
       Running tests/registration.rs (target/debug/build/sekka-server/18abc22bcd804273/out/registration-18abc22bcd804273)
       Running tests/sessions.rs (target/debug/build/sekka-server/1d2b96a400300a0d/out/sessions-1d2b96a400300a0d)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/70e9d97507ab6976/out/sekka_tip-70e9d97507ab6976)
       Running tests/client.rs (target/debug/build/sekka-tip/0ddbbb88d77c6190/out/client-0ddbbb88d77c6190)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_tip
  ```
