---
id: T005
title: SandS と sticky shift の行を、fcitx5 版の e2e/test_sands_sticky.py と同じ期待で e2e-ibus に足す（単打の送り返し・離しの順・sticky のキー）
wave: 2
deps: [T002]
status: done
agent: build_T005
base: 53b7765be81d133550d86151e7097a2ef77b786c
worktree: null
task_branch: null
files:
  - e2e-ibus/test_sands_sticky.py
---

# T005 — SandS と sticky shift の行を、fcitx5 版の e2e/test_sands_sticky.py と同じ期待で e2e-ibus に足す（単打の送り返し・離しの順・sticky のキー）

## Context

INTENT SC1 の SandS・sticky shift の行（`fcitx5-sekka/docs/usage.md` の SandS・sticky shift）を、fcitx5 版の E2E（`e2e/test_sands_sticky.py`）と同じ結果で確かめる。fcitx5 版の「Space の単打で Space が1つ」は、IBus では `ForwardKeyEvent` の押しと離しの1回ずつ（INTENT Constraints「SandS の単打」、SYNTHESIS Settled）。T001 が設定ファイルの `SandS`・`StickyShiftKey` を当て、SandS の Space の単打を `ForwardKeyEvent` で送り返す（Interface contract）。T002 がハーネス（`("forward", …)` の記録、`config` の口、`write_config`）と歩く骨組み（このファイルの最初のテスト）を作った。fcitx5 版で設定を `SetConfig` で変える行は、IBus では `write_config` と `focus_out`・`focus_in`（次のフォーカスから効く）に写す。決定「FORWARD・HANDLED の付いたキーを素通しにする判断の置き場所」: 入ってくるキーの FORWARD のビットで絞る処理は無いので、このテストは送り返したキーをもう一度エンジンに入れない（クライアントが戻さないことは手確認で見る）。

## Approach

- `e2e-ibus/test_sands_sticky.py` を広げる（T002 の歩く骨組みは残す）。fcitx5 版の `e2e/test_sands_sticky.py` の各テスト（`test_SC1_`〜`test_SC5_`・`test_E1_`〜`test_E15_`）を読み、IBus に写るものを同じ期待で足す: SandS で Space を押している間の `k` が大文字になり漢字に変換して確定できる、Space の単独の押し離しで forward が押し1・離し1（オートリピートの押しが重なっても増えない）、sticky のキーを `semicolon` にすると `;kanji` が漢字になり `;;` で `;` が1つ入る、既定では Space の長押しと `;` が今と同じ、Space を押している間の英字以外は Shift なしで処理し離しても Space を出さない、押しが重なる打鍵の結果、候補表を開いている間の SandS、変換キーが Space で SandS も on のとき、Space を押している間のフォーカスアウトと reset、押しを見ていない Space の離しは素通し、修飾キーと一緒の Space は対象外、`;` の後の数字・記号・BackSpace・文字にならないキー、`;` の後のフォーカスアウト、sticky と SandS の両方、など。IBus に写らない行（fcitx5 の設定 UI そのものの行など）は写さず、写さなかった行と理由を task の Log に書く。
- forward の確かめ方は Interface contract「SandS の送り返し」のとおり（keyval 0x20、keycode は送った Space の 57、state の FORWARD と RELEASE のビット、離しの返答 TRUE、commit との順は同じ `events` の列で）。
- INTENT の E1・E2 の行を、名前が `test_M031_E1_`・`test_M031_E2_` で始まる明示のテストにする（fcitx5 版の `test_E1_` などの番号は fcitx5 版の仕様の番号で、INTENT の edge の番号と違う。写した fcitx5 版の行は fcitx5 版の名前の番号を残してよい）。
- エンジンの不具合を見つけたら、このファイルだけで回避せず、NEEDS-ORCHESTRATOR で止まる（ibus-sekka のファイルはこの task の files に無い。fix の task になる）。fcitx5 版の E2E と e2e/ のファイルは変えない。
- 判断の場所（INTENT N2、judgment: 「判断は libsekka（CHARTER の veto、憲章の責務分離）。ibus-sekka は libsekka の C ABI を呼んで結果を写すだけ」）: テストは libsekka の結果が fcitx5 版と同じに IBus に写ることを見る。
- E2E の安全（INTENT N3、judgment: 「IBus 版の設定は自前のファイルで、E2E は隔離した `XDG_CONFIG_HOME` の下だけを使う。fcitx5 版の設定ファイルを書き換えない」）: 設定は `config`・`write_config` の口だけで書く。
- テストの名前と docstring は日本語。並列（`-n auto`）で緑。コミットしない。試しのファイルを作業ツリーに残さない（LESSONS 030）。

## Interface contract

<!-- 設定ファイル（T001 が定める。T002・T005・T006・T007 が使う） -->

- 置き場所: `$XDG_CONFIG_HOME/ibus-sekka/config.json`（`XDG_CONFIG_HOME` が未設定・空・相対なら `$HOME/.config/ibus-sekka/config.json`）。ibus-sekka は読むだけで書かない。
- 形: UTF-8 の JSON のオブジェクト（先頭の BOM は捨てる）。項目と型と既定値: `"DictionaryPath"`: 文字列（`""`＝今の探し方）、`"UserDictionaryPath"`: 文字列（`""`＝今の `$XDG_DATA_HOME/fcitx5/sekka/user-dict.db`）、`"TriggerKey"`: 文字列の配列（`["Control+j"]`）、`"SandS"`: 真偽（`false`）、`"StickyShiftKey"`: 文字列（`""`＝なし）、`"HintKey"`: 文字列（`"semicolon"`）、`"SelectionKeys"`: 文字列（`"asdfjkl"`）、`"CandidateLayout"`: `"Vertical"` か `"Horizontal"`（`"Vertical"`）。`DictionaryPath`・`UserDictionaryPath` に書いたパスにファイルが無いときは「見つからない」と同じ扱い（マスター辞書なら `DictOpen::NoPath` の知らせ）。キーの文字列は fcitx5 の書き方（`Control+j`・`semicolon`・`Control+space`）で、libsekka の `sekka_key_from_string` が読む。無い項目は既定値、知らない項目の名前は無視する。
- ファイルが無い（NotFound）・0 バイト・空白だけ: 8項目すべて既定値、問題なし。JSON として読めない・オブジェクトでない・NotFound 以外の読み込みの失敗: 8項目すべて既定値、問題は Unreadable。項目の型の誤り・libsekka が受け付けない値: その項目だけ既定値、問題は Rejected にその項目の名前（上の項目の順）。受け付けの規則はほかは `windows-sekka/config/src/lib.rs` の `load` と同じ。
- 効く時期: キーの6項目（`TriggerKey`・`SandS`・`StickyShiftKey`・`HintKey`・`SelectionKeys`・`CandidateLayout`）は、`CreateEngine` と各エンジンの `FocusIn` でファイルのバイト列が前回と違うときに読み直して当てる。`ProcessKeyEvent` の間は変わらない。辞書の場所2つはプロセスの起動のときの1回だけ（エンジンの再起動まで前の辞書のまま）。

<!-- SandS の送り返し（T001 が定める。T002・T005 が使う） -->

- 離しの `ProcessKeyEvent(keyval, keycode, state | 1<<30)` で、libsekka がキーを食べて転送を求めたとき（`sekka_context_handle_key` が真、かつ `sekka_context_take_forward_key` が真）: `CommitText`（0 個以上）→ `UpdatePreeditText` → `UpdateLookupTable` → `UpdateAuxiliaryText` の後に、Engine のシグナル `ForwardKeyEvent(u keyval=0x20, u keycode=<その離しの keycode>, u state=1<<25)` と `ForwardKeyEvent(0x20, <同じ keycode>, (1<<25)|(1<<30))` をこの順に1回ずつ送り、その離しの返答は TRUE。押しで転送を求められたときは今のまま FALSE（ForwardKeyEvent は送らない）。

<!-- e2e-ibus のハーネスの API（T002 が定める。T003・T004・T005・T006 が使う） -->

- `IBusSession.events` の新しい要素 `("forward", keyval: int, keycode: int, state: int)`（InputContext の `ForwardKeyEvent` を届いた順に、ほかの `events` の要素と同じ列に入れる）。
- `start_isolated_ibus(master_dict: Optional[pathlib.Path], *, config: Union[None, dict, str, bytes] = None, notifications: Optional[str] = None, prepare: Optional[Callable[[Dict[str, str]], None]] = None)`（context manager、`IsolatedIBus` を渡す）: `master_dict` が None ならマスター辞書を置かない（エンジンの探し方では見つからない）。`config` は None なら書かない、dict なら `json.dumps(config, ensure_ascii=False)` を、str なら UTF-8 でそのまま、bytes ならそのまま `config_file(env)` に、ibus-daemon を起こす前に書く。`notifications` は None なら誰も `org.freedesktop.Notifications` を持たない、`"reply"` なら応える偽サーバー、`"silent"` なら名前を取って返答しない偽サーバーを、自前のバス（`bus_address`）に ibus-daemon より前に立てる。`prepare(env)` は設定ファイルと偽サーバーの後、門番と ibus-daemon の前に呼ぶ。
- `IsolatedIBus.notifications: Optional[FakeNotificationDaemon]`、`IsolatedIBus.restart_engine() -> None`（エンジンのプロセスを SIGTERM で止めて終わるのを待ち、新しいエンジンで Sekka を選び直し、`session.events`・`ui_events`・`preedit_attrs` を空にして返る。同じ `env`・同じ XDG のディレクトリのまま）。
- `config_file(env: Dict[str, str]) -> pathlib.Path`（`$XDG_CONFIG_HOME/ibus-sekka/config.json`）、`write_config(env: Dict[str, str], config: Union[dict, str, bytes]) -> None`（`start_isolated_ibus` の `config` と同じ書き方、親のディレクトリを作る）。
- fixture `ibus_env_factory` → `start(master_dict: Optional[pathlib.Path], **kwargs) -> IsolatedIBus`（kwargs は `start_isolated_ibus` と同じ。返る `session` の `events`・`ui_events` は空。テストの終わりに止める。1つのテストで何度も呼べる）。
- `e2e-ibus/fake_notifications.py` の `class FakeNotificationDaemon`: `__init__(self, bus_address: str, *, reply: bool = True)`、`start() -> None`（名前を取るまで待つ）、`stop() -> None`、`notifications: List[Notification]`（届いた順）、`wait_for_count(n: int, timeout: float) -> bool`。`Notification` は `app_name: str`・`replaces_id: int`・`app_icon: str`・`summary: str`・`body: str`・`actions: List[str]`・`hints: Dict[str, Any]`（`"urgency"` は int）・`expire_timeout: int` を持つ。

## Intent coverage

- SC1

## Acceptance criteria

1. SC1: `e2e-ibus/test_sands_sticky.py` が、SandS で Space を押している間の英字が大文字になり（Shift の効いた文字）、漢字に変換して確定できること（確定の文が fcitx5 版の E2E と同じ）を確かめて緑。
2. SC1・E1（held-out、裁定は「SandS の Space を単打（ほかのキーを挟まずに押して離す）すると、`ForwardKeyEvent` で Space の押しと離しがちょうど1回ずつ送られ、確定の文は無い。Space を押したまま英字を打つと大文字になり、離しても Space は送られない。fcitx5 版の `e2e/test_sands_sticky.py` と同じ期待を E2E のテストで縛る」）: 同じファイルが、Space の単打で forward がちょうど押し1・離し1（keyval 0x20・keycode 57・FORWARD のビット、離しに RELEASE）で commit が無く、Space を押したまま英字を打って離したときは forward が0で大文字になることを確かめて緑。
3. SC1・E2（held-out、裁定は「キーの離しの順が押しの順と違う（Space より先に英字を離す・英字より先に Space を離す）ときの結果が fcitx5 版の E2E と同じ。E2E のテストで縛る」）: 同じファイルが、Space と英字の離しの順の2通りで、確定の文・プリエディット・forward の数が fcitx5 版の `test_E2_押しが重なる打鍵は英字の押しの時点でSpaceが押されているかで決まる` と同じ結果であることを確かめて緑。sticky shift の行（`StickyShiftKey: "semicolon"` で `;kanji` が漢字、`;;` で `;` が1つ）も緑。
4. `(cd e2e-ibus && python3 -m pytest -n auto)` の全件が緑。`ibus-sekka/`・`e2e/` に変更が無い。写さなかった fcitx5 版の行と理由が task の Log にある。

## Verify

```bash
nix develop --command bash -c 'set -e
(cd ibus-sekka && cargo build --release --locked)
(cd libsekka && cargo build --release --bin sekka-dict-tool)
grep -q "def test_M031_E1_" e2e-ibus/test_sands_sticky.py
grep -q "def test_M031_E2_" e2e-ibus/test_sands_sticky.py
git diff --quiet f495727ba6cb8c947ed31b0c5448623a5ed7b9c9 -- e2e libsekka/src
cd e2e-ibus && python3 -m pytest -p no:cacheprovider -n auto test_sands_sticky.py && python3 -m pytest -p no:cacheprovider -n auto'
```

Heavy: yes

## Log

- 2026-12-20 — created by planner
- 2026-12-21 — build_T005: `e2e-ibus/test_sands_sticky.py` を広げた（T002 の歩く骨組み2本はそのまま）。INTENT の edge は `test_M031_E1_`（Space の単打で forward が押し1・離し1（keyval 0x20・keycode 57・FORWARD、離しに RELEASE）で確定なし、オートリピートの押しが重なっても同じ、Space を押したままの k は K で forward 0）と `test_M031_E2_`（Space が先に離れる・英字が先に離れるの2通りで、どちらも fcitx5 版 test_E2_ と同じ `aB`・確定0・forward 0）。fcitx5 版の test_SC1_〜SC5_・test_E1_〜E15_ を fcitx5 版の番号のまま写した（22本＋骨組み2本＝24本）。写し方: fcitx5 版の Space の ForwardKey → 離しの後の ForwardKeyEvent の押し・離しの1回ずつ。Enter・Escape など押しで転送を求めるキーの ForwardKey → その押しの返答 FALSE（ForwardKeyEvent は出ない。既存の `test_conversion_table.py` の Enter と同じ）。`SetConfig` → `write_config` と `focus_out`・`focus_in`。fcitx5 版の Return の押しの返答 True は IBus では FALSE（確定の後に Enter 自体がアプリへ渡る）。
- 2026-12-21 — build_T005: 写さなかった行と理由: (1) test_SC5_ の前半（`GetConfig` の設定の型 `Boolean`・`Key` と既定値の文字列）: fcitx5 の設定フレームワークの記述そのもので IBus に無い。既定が OFF・空であることと、ファイルを変えると次のフォーカスから効き戻すと効かなくなることは写した（設定の8項目・既定値は T006 の範囲）。(2) `ClientUnfocusCommit` の能力を立てる準備（E5・E12）: fcitx5 本体がフォーカスアウトで client preedit を確定してしまうのを止めるための fcitx5 だけの準備。IBus のエンジンはフォーカスアウトで何も確定しないので要らない。(3) test_E15_ は写したが、IBus では設定がフォーカスの出入りでしか効かず、フォーカスアウト自体が押している状態と sticky を捨てるので、「設定の反映が捨てる」ことを単独では切り分けられない（結果は fcitx5 版と同じ）。
- 2026-12-21 — build_T005: `-n auto test_sands_sticky.py` を3回続けて 24 passed。エンジンの不具合は見つからず、ibus-sekka・e2e に変更なし。
- 2026-12-21 — build_T005: dispatch_driver verify --task-id T005 は pass（test_sands_sticky.py 24 passed、e2e-ibus 全体 264 passed、-n auto）。
- 2026-12-20 — orchestrator Verify (sidecar gsd-path-verify/task-t005-verify): pass, exit 0; output tail:
  ```
     Compiling memchr v2.8.0
     Compiling log v0.4.29
     Compiling multiversion_no_op v1.0.0
     Compiling simdutf8 v0.1.5
     Compiling core_detect v1.0.0
     Compiling fxhash v0.2.1
     Compiling strsim v0.11.1
     Compiling crossbeam-epoch v0.9.18
     Compiling encoding_rs v0.8.41
     Compiling syn v3.0.6
     Compiling syn v2.0.117
     Compiling fs2 v0.4.3
     Compiling memmap2 v0.9.11
     Compiling parking_lot v0.11.2
     Compiling sled v0.34.7
     Compiling serde_derive v1.0.228
     Compiling multiversion-macros v0.9.0
     Compiling multiversion v0.9.0
     Compiling sekka v0.19.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t005-verify/libsekka)
      Finished `release` profile [optimized] target(s) in 6.03s
  ```
- 2026-12-20 — orchestrator regression Verify of T002 (sidecar gsd-path-verify/task-t005-verify): pass, exit 0; output tail:
  ```
  ........................................................................ [ 90%]
  ........                                                                 [100%]
  ============================== 80 passed in 3.81s ==============================
  ============================= test session starts ==============================
  platform linux -- Python 3.13.12, pytest-9.0.2, pluggy-1.6.0
  rootdir: /home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t005-verify/e2e-ibus
  configfile: pytest.ini
  testpaths: .
  plugins: xdist-3.8.0
  created: 16/16 workers
  16 workers [264 items]
  
  ........................................................................ [ 27%]
  ........................................................................ [ 54%]
  ........................................................................ [ 81%]
  ................................................                         [100%]
  ============================= 264 passed in 11.70s =============================
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t005-verify' is dirty
      Finished `release` profile [optimized] target(s) in 0.02s
      Finished `release` profile [optimized] target(s) in 0.02s
  ```
