---
id: T004
title: 単語登録の表示（プリエディット＝組み立て中の語と区切りの下線・カーソル、候補の上の1行＝読みとプロンプト）をエンジンに足し、fcitx5 版と同じ期待の登録の E2E を足す
wave: 2
deps: [T002, T003]
status: done
agent: build_T004
base: 53b7765be81d133550d86151e7097a2ef77b786c
worktree: null
task_branch: null
files:
  - ibus-sekka/src/engine.rs
  - ibus-sekka/src/sekka_ffi.rs
  - ibus-sekka/src/ibus_text.rs
  - e2e-ibus/test_word_registration.py
  - e2e-ibus/test_registration_cursor.py
---

# T004 — 単語登録の表示（プリエディット＝組み立て中の語と区切りの下線・カーソル、候補の上の1行＝読みとプロンプト）をエンジンに足し、fcitx5 版と同じ期待の登録の E2E を足す

## Context

M030 までのエンジンは Ctrl-R を libsekka に渡すので登録は始まるが、登録の読み・プロンプト・区切りを読まず、表示しない（`ibus-sekka/src/engine.rs:252-271`、手順書の「Ctrl-R は M031 まで使わない」、evidence-codebase.md）。INTENT Constraints「登録の表示」: プリエディット＝組み立て中の語（今打っている区切りに下線、カーソル付き）、候補の上の1行＝「読み 登録 」。fcitx5 版がアプリにプリエディットが無いときに使う並びと同じ。SYNTHESIS の決定「登録中の表示の作り方」: プリエディット＝`sekka_context_get_preedit`、cursor_pos＝`get_preedit_cursor_pos` を今の `cursor_chars` で文字数に直した値、下線＝`[segment_start, cursor)`（`get_registration_segment_start` のバイトのオフセットを同じ関数で直す）だけに `underline_attribute`（type 1・SINGLE）、segment_start が -1 か cursor より後か区間が空なら下線なし、語のほかの部分には属性なし（fcitx5 の `wordText` と同じ）、mode は CLEAR のまま（フォーカスの移動で何も出さずに終わる、E4）。補助の文字＝`get_registration_reading` + `" "` + `get_registration_prompt`（fcitx5 の `fcitx5-sekka/src/sekka.cpp:395-427` の no-client-preedit の組み立て。libsekka のプロンプトはトップの段で「登録 」、入れ子で内側の段の読みを含む「せき 登録 」、`libsekka/src/capi.rs:1639-1648, 2246-2249`）を属性なしで。候補表は登録中も今の `current_page` のまま同時に送る。入れ子のときに `get_registration_reading` がどの段の読みを返し、全体が INTENT E3 の期待どおりになるかは未検証（SYNTHESIS Still unknown、medium）で、この task で fcitx5 版の `e2e/test_word_registration.py`・`e2e/test_registration_cursor.py` の期待と突き合わせ、E3 と食い違えば E3 を正として組み立てを合わせる。T003 が補助の文字の優先を定め、(1) の段を空で置いている。T002 がハーネスを定める。

## Approach

- `sekka_ffi.rs`: `sekka_context_is_registering`・`sekka_context_get_registration_reading`・`sekka_context_get_registration_prompt`・`sekka_context_get_registration_segment_start`（必要なら `sekka_context_get_preedit_cursor_pos` の既存の包み）を包む。意味は `libsekka/src/capi.rs`（2229〜2290・3377〜3440 行付近）の doc。`unsafe` はこのファイルの libsekka の呼び出しだけで `// SAFETY:` を付ける。
- `engine.rs`・`ibus_text.rs`: Interface contract「登録中の表示」を純粋な関数（今の `current_view`・`current_preedit`・`current_aux` を広げる形など）で組み立て、T003 の優先の (1) を埋める。`ibus_text.rs` の下線は区間 `[start, end)` を受ける形にし（今の `preedit_ibus_text` の全体の下線は登録していないときのまま、M030 の下線の E2E を壊さない）、単体テストで登録中の区間の下線・下線なし・カーソルを縛る。ガイドの時計は登録中に aux を書き換えない（T003 の契約、SYNTHESIS Pitfalls「ガイドの時計が知らせや登録のプロンプトを上書きする」）。
- E2E（テストの名前と docstring は日本語。INTENT の E3・E4 は名前が `test_M031_E3_`・`test_M031_E4_` で始まる明示のテストにする。辞書は `dict_from_skk` で fcitx5 版の E2E と同じ語を入れたものか `fulldict_db`。期待の値は fcitx5 版の E2E から写し、fcitx5 版の E2E とファイルは変えない）:
  - `e2e-ibus/test_word_registration.py`: fcitx5 版の `e2e/test_word_registration.py` の行のうち、IBus の表示に写るもの — 登録して確定し次の変換で第1候補になる（`test_石火を登録してアプリへ確定し次の変換で第1候補になる`）、取消で前の状態に戻り何も確定も登録もしない（Esc・Ctrl-G）、単語欄が空の Enter は何もしない、送り仮名付きの登録（`ShiraBeru`・`kanJi`、読みが `*` 付きで fcitx5 版と同じ）、入れ子の登録（`test_再帰登録で石を登録してから石火を登録する`・`test_再帰登録の内側の取消は外側のCtrlR直前の状態へ戻る`）、登録中の下線（`test_登録中の単語は打っている途中と変換中の部分だけに下線が付く`）、登録中のフォーカスの移動は何も確定せず登録もしない、登録中の aux が「読み 登録 」（入れ子では libsekka のプロンプトのとおり）。
  - `e2e-ibus/test_registration_cursor.py`: fcitx5 版の `e2e/test_registration_cursor.py` の、登録中のカーソル（矢印・Home・End、カーソルの位置への入力と削除、多バイト文字でカーソルが崩れない、登録していないときのカーソルキーは今までどおりアプリに渡る）の行で、cursor_pos（文字単位）と下線の区間を確かめる。
  - fcitx5 版の E2E にしか無い表示（クライアントのプリエディットとパネルの2つ）の差は、IBus では「プリエディット＝語、aux＝読み＋プロンプト」に写した値で比べる（INTENT SC1 の「登録中の表示は…」）。
- 判断を持たない（INTENT N2、judgment: 「判断は libsekka（CHARTER の veto、憲章の責務分離）。ibus-sekka は libsekka の C ABI を呼んで結果を写すだけ」）: 登録の始まり・段・確定・取消・区切りは libsekka の返り値だけで決める。
- ログ（INTENT N1、judgment: 「ibus-sekka のログ（`eprintln!` など）に入力の中身が入らない（憲章 I、fcitx5 版の FCITX_DEBUG と同じ方針）。レビューはログの出力の箇所を読む」）: 登録の読み・語・プロンプトをログに出さない。
- E2E の安全（INTENT N3、judgment: 「IBus 版の設定は自前のファイルで、E2E は隔離した `XDG_CONFIG_HOME` の下だけを使う。fcitx5 版の設定ファイルを書き換えない」）: ユーザー辞書は隔離した `XDG_DATA_HOME` の下だけ。
- この task は T001・T003 のファイル（`engine.rs`・`sekka_ffi.rs`）に触れるので、land では T001・T003 の Verify も通す。M029・M030 の E2E（下線・カーソル・候補・ガイド・Ctrl-X）と T003 の知らせの E2E は緑のまま。
- 入れ子の補助の文字の突き合わせの結果（どの段の読みが返り、どう組み立てたか）を task の Log に書く。
- コードコメントは英語。コミットしない。試しのファイルを作業ツリーに残さない（LESSONS 030）。

## Interface contract

<!-- e2e-ibus のハーネスの API（T002 が定める。T003・T004・T005・T006 が使う） -->

- `IBusSession.events` の新しい要素 `("forward", keyval: int, keycode: int, state: int)`（InputContext の `ForwardKeyEvent` を届いた順に、ほかの `events` の要素と同じ列に入れる）。
- `start_isolated_ibus(master_dict: Optional[pathlib.Path], *, config: Union[None, dict, str, bytes] = None, notifications: Optional[str] = None, prepare: Optional[Callable[[Dict[str, str]], None]] = None)`（context manager、`IsolatedIBus` を渡す）: `master_dict` が None ならマスター辞書を置かない（エンジンの探し方では見つからない）。`config` は None なら書かない、dict なら `json.dumps(config, ensure_ascii=False)` を、str なら UTF-8 でそのまま、bytes ならそのまま `config_file(env)` に、ibus-daemon を起こす前に書く。`notifications` は None なら誰も `org.freedesktop.Notifications` を持たない、`"reply"` なら応える偽サーバー、`"silent"` なら名前を取って返答しない偽サーバーを、自前のバス（`bus_address`）に ibus-daemon より前に立てる。`prepare(env)` は設定ファイルと偽サーバーの後、門番と ibus-daemon の前に呼ぶ。
- `IsolatedIBus.notifications: Optional[FakeNotificationDaemon]`、`IsolatedIBus.restart_engine() -> None`（エンジンのプロセスを SIGTERM で止めて終わるのを待ち、新しいエンジンで Sekka を選び直し、`session.events`・`ui_events`・`preedit_attrs` を空にして返る。同じ `env`・同じ XDG のディレクトリのまま）。
- `config_file(env: Dict[str, str]) -> pathlib.Path`（`$XDG_CONFIG_HOME/ibus-sekka/config.json`）、`write_config(env: Dict[str, str], config: Union[dict, str, bytes]) -> None`（`start_isolated_ibus` の `config` と同じ書き方、親のディレクトリを作る）。
- fixture `ibus_env_factory` → `start(master_dict: Optional[pathlib.Path], **kwargs) -> IsolatedIBus`（kwargs は `start_isolated_ibus` と同じ。返る `session` の `events`・`ui_events` は空。テストの終わりに止める。1つのテストで何度も呼べる）。
- `e2e-ibus/fake_notifications.py` の `class FakeNotificationDaemon`: `__init__(self, bus_address: str, *, reply: bool = True)`、`start() -> None`（名前を取るまで待つ）、`stop() -> None`、`notifications: List[Notification]`（届いた順）、`wait_for_count(n: int, timeout: float) -> bool`。`Notification` は `app_name: str`・`replaces_id: int`・`app_icon: str`・`summary: str`・`body: str`・`actions: List[str]`・`hints: Dict[str, Any]`（`"urgency"` は int）・`expire_timeout: int` を持つ。

<!-- 補助の文字の優先（T003 が定める。T004 が (1) を埋める） -->

- `UpdateAuxiliaryText` の中身は上から最初に当たるもの: (1) 登録中（`sekka_context_is_registering` が真）は登録の読みとプロンプト（T004 が埋める。T003 では空の段）、(2) `sekka_context_get_purge_prompt` が空でなければそれ、(3) まだ見せていない知らせの1行（Interface contract「知らせの文と送り方」）、(4) リアルタイムガイド。(1)(2) が出ている間、知らせは見せずに保留する。ガイドの時計は (1)〜(3) のどれかが出ている間は aux を書き換えない。visible は中身が空でないこと。送り方（`CommitText` → `UpdatePreeditText` → `UpdateLookupTable` → `UpdateAuxiliaryText`、`Show*`/`Hide*` を使わない）は M030 のまま。

<!-- 登録中の表示（T004 が定める。T007 が手順書の期待に写す） -->

- 登録中（`sekka_context_is_registering` が真）の `UpdatePreeditText`: 文＝`sekka_context_get_preedit`（組み立て中の語）、cursor_pos＝`sekka_context_get_preedit_cursor_pos` を文字数に直した値、属性＝`[segment_start, cursor)` だけに下線（type 1・SINGLE）。segment_start は `sekka_context_get_registration_segment_start` のバイトのオフセットを文字数に直した値で、-1・cursor より後・空の区間なら下線なし。語のほかの部分には属性を付けない。mode は CLEAR（0）。
- 登録中の `UpdateAuxiliaryText`（補助の文字の優先の (1)）: `sekka_context_get_registration_reading` + `" "` + `sekka_context_get_registration_prompt` を属性なしで（トップの段は「読み 登録 」の形、例 `せっか 登録 `。入れ子は INTENT E3 の期待（libsekka のプロンプトのとおり、例 `せき 登録 `）に合う組み立て）。
- 登録中の `UpdateLookupTable` は今の `current_page` のまま同時に送る。登録をやめた後（Enter・Esc・Ctrl-G・フォーカスの移動）は、その後の libsekka の状態から組み立てる（フォーカスの移動では何も確定せず、空のビューを送る）。

## Intent coverage

- SC1

## Acceptance criteria

1. SC1: `e2e-ibus/test_word_registration.py` が、Ctrl-R で語を組み立てて Enter すると語が確定し、同じ読みの次の変換で登録した語が第1候補になること、送り仮名付きの登録（`ShiraBeru`・`kanJi`）の読みが `*` 付きで fcitx5 版の E2E と同じ結果になること、登録中の aux が「読み 登録 」であることを確かめて緑。
2. SC1・E3（held-out、裁定は「入れ子の登録（登録中にまた Ctrl-R）で、候補の上の1行が libsekka のプロンプト（例 `せき 登録 `）のとおりになり、内側の Enter・Esc で外側の段に戻る。送り仮名付きの登録（`ShiraBeru`・`kanJi`）の読みが `*` 付きで fcitx5 版と同じ。E2E のテストで縛る」）: 同じファイルが、入れ子の登録の aux が libsekka のプロンプトのとおりで、内側の Enter・Esc で外側の段に戻ることと、送り仮名付きの読みを確かめて緑。
3. SC1・E4（held-out、裁定は「語を組み立てずに Enter、または Esc・Ctrl-G・フォーカスの移動で登録をやめると、何も登録されず、プリエディットと候補の上の1行が登録の前の状態に戻る（フォーカスの移動では何も出さずに終わる）。E2E のテストで縛る」）: 同じファイルが、空の Enter・Esc・Ctrl-G・`focus_out` のそれぞれで何も登録されず（次の変換の第1候補が変わらない）、プリエディットと aux が登録の前に戻り、`focus_out` では commit が無いことを確かめて緑。
4. 登録中のプリエディットの下線が今打っている区切り `[segment_start, cursor)` だけにあり（語のほかの部分には無い）、cursor_pos が文字単位であることを `e2e-ibus/test_word_registration.py` と `e2e-ibus/test_registration_cursor.py` が確かめ、カーソルキー・多バイト文字の行が fcitx5 版の E2E と同じ結果で緑。`ibus-sekka` の単体テストが登録中の下線の区間・下線なしの場合・aux の組み立てを確かめて緑。
5. 追加した `unsafe` は `sekka_ffi.rs` の libsekka の呼び出しだけで `// SAFETY:` がある。ログに登録の読み・語・プロンプトが入らない（N1）。`ibus-sekka` の fmt・clippy・`cargo test --locked`・release の build が緑で、`(cd e2e-ibus && python3 -m pytest -n auto)` の全件が緑。`libsekka/src` と `e2e/` に変更が無い。入れ子の補助の文字の突き合わせの結果が task の Log にある。

## Verify

```bash
nix develop --command bash -c 'set -e
(cd ibus-sekka && cargo fmt --check && cargo clippy --locked --all-targets -- -D warnings && cargo test --locked && cargo build --release --locked)
(cd libsekka && cargo build --release --bin sekka-dict-tool)
grep -q "sekka_context_is_registering" ibus-sekka/src/sekka_ffi.rs
grep -q "sekka_context_get_registration_prompt" ibus-sekka/src/sekka_ffi.rs
grep -q "sekka_context_get_registration_segment_start" ibus-sekka/src/sekka_ffi.rs
grep -q "def test_M031_E3_" e2e-ibus/test_word_registration.py
grep -q "def test_M031_E4_" e2e-ibus/test_word_registration.py
git diff --quiet f495727ba6cb8c947ed31b0c5448623a5ed7b9c9 -- libsekka/src e2e
cd e2e-ibus && python3 -m pytest -p no:cacheprovider -n auto test_word_registration.py test_registration_cursor.py && python3 -m pytest -p no:cacheprovider -n auto'
```

Heavy: yes

## Log

- 2026-12-20 — created by planner
- 2026-12-21 — build_T004: 実装。`sekka_ffi.rs` に `is_registering`・`registration_reading`・`registration_prompt`・`registration_segment_start` の包みを足した（`unsafe` はこの4つの libsekka の呼び出しだけで、各ブロックに `// SAFETY:`）。`engine.rs`: `Preedit` に下線の区間 `underline: Option<(u32, u32)>` を足し、登録中は `Preedit::registering`（`[区切りの始まり, カーソル)` を `cursor_chars` で文字数に直し、-1・カーソルより後・空なら下線なし、空の語は隠れる）、`current_aux` の (1) を `読み + " " + プロンプト` で埋め、`guide_step` と時計の `fire` は登録中に aux を書き換えない。`ibus_text.rs`: `preedit_ibus_text_with_underline(text, Option<(start, end)>)` と `whole_underline` に置き換え（登録していないときは今までどおり全体に下線、M030 の下線の E2E は緑のまま）。ログに読み・語・プロンプトは出さない。
- 2026-12-21 — build_T004: 入れ子の補助の文字の突き合わせ。`get_registration_reading` はいちばん外側の段の読み（せっか）を返し、`get_registration_prompt` は内側の段の読みを外から順に並べて「登録 」を付けた文（せき 登録 ）を返す（`libsekka/src/context.rs` の `registration_reading`・`registration_prompt`）。契約の組み立て `読み + " " + プロンプト` を変えず、トップの段は「せっか 登録 」、入れ子は「せっか せき 登録 」になる（fcitx5 版でアプリにプリエディットが無いときの auxUp と同じ組み立て。libsekka のプロンプト「せき 登録 」はそのまま後ろに入る）。内側の Enter・Esc で「せっか 登録 」に戻ることを E2E と単体テストで縛った。
- 2026-12-21 — build_T004: E4 の空の Enter は、libsekka の判断どおり（fcitx5 版の `test_単語欄が空のEnterは何もしない` と同じ）何も確定・登録せず登録に留まり、続く Esc で登録の前のプリエディットと aux に戻ることを E2E で縛った（N2: エンジンは判断を持たない）。Esc・Ctrl-G は登録の前の表示に戻り、フォーカスの移動は何も確定せず空の表示で終わる。エンジンの再起動をまたいで登録が残るテストは書いていない。
- 2026-12-21 — build_T004: Verify（`dispatch_driver.py verify --task-id T004`）pass: ibus-sekka の fmt・clippy・cargo test（86件）・release の build、grep、`libsekka/src`・`e2e` に差分なし、`test_word_registration.py`・`test_registration_cursor.py` 35件、e2e-ibus 全件 277件が緑。
- 2026-12-20 — orchestrator Verify (sidecar gsd-path-verify/task-t004-verify): pass, exit 0; output tail:
  ```
     Compiling log v0.4.29
     Compiling memchr v2.8.0
     Compiling multiversion_no_op v1.0.0
     Compiling simdutf8 v0.1.5
     Compiling fxhash v0.2.1
     Compiling core_detect v1.0.0
     Compiling strsim v0.11.1
     Compiling encoding_rs v0.8.41
     Compiling crossbeam-epoch v0.9.18
     Compiling syn v3.0.6
     Compiling syn v2.0.117
     Compiling fs2 v0.4.3
     Compiling memmap2 v0.9.11
     Compiling parking_lot v0.11.2
     Compiling sled v0.34.7
     Compiling serde_derive v1.0.228
     Compiling multiversion-macros v0.9.0
     Compiling multiversion v0.9.0
     Compiling sekka v0.19.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t004-verify/libsekka)
      Finished `release` profile [optimized] target(s) in 4.24s
  ```
- 2026-12-20 — orchestrator regression Verify of T001 (sidecar gsd-path-verify/task-t004-verify): pass, exit 0; output tail:
  ```
  ============================= test session starts ==============================
  platform linux -- Python 3.13.12, pytest-9.0.2, pluggy-1.6.0
  rootdir: /home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t004-verify/e2e-ibus
  configfile: pytest.ini
  testpaths: .
  plugins: xdist-3.8.0
  created: 16/16 workers
  16 workers [277 items]
  
  ........................................................................ [ 25%]
  ........................................................................ [ 51%]
  ........................................................................ [ 77%]
  .............................................................            [100%]
  ============================= 277 passed in 10.31s =============================
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t004-verify' is dirty
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.03s
      Finished `test` profile [unoptimized + debuginfo] target(s) in 0.03s
       Running unittests src/main.rs (target/debug/build/ibus-sekka/7ebb3b6b3c5a2212/out/ibus_engine_sekka-7ebb3b6b3c5a2212)
      Finished `release` profile [optimized] target(s) in 0.02s
      Finished `release` profile [optimized] target(s) in 0.02s
  ```
- 2026-12-20 — orchestrator regression Verify of T003 (sidecar gsd-path-verify/task-t004-verify): pass, exit 0; output tail:
  ```
  ============================= test session starts ==============================
  platform linux -- Python 3.13.12, pytest-9.0.2, pluggy-1.6.0
  rootdir: /home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t004-verify/e2e-ibus
  configfile: pytest.ini
  testpaths: .
  plugins: xdist-3.8.0
  created: 16/16 workers
  16 workers [277 items]
  
  ........................................................................ [ 25%]
  ........................................................................ [ 51%]
  ........................................................................ [ 77%]
  .............................................................            [100%]
  ============================= 277 passed in 10.32s =============================
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t004-verify' is dirty
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.03s
      Finished `test` profile [unoptimized + debuginfo] target(s) in 0.03s
       Running unittests src/main.rs (target/debug/build/ibus-sekka/7ebb3b6b3c5a2212/out/ibus_engine_sekka-7ebb3b6b3c5a2212)
      Finished `release` profile [optimized] target(s) in 0.02s
      Finished `release` profile [optimized] target(s) in 0.02s
  ```
