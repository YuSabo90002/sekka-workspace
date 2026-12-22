---
id: T002
title: e2e-ibus のハーネスに ForwardKeyEvent の記録・設定ファイルの口・偽の通知のサーバー・マスター辞書を置かない口・準備の口・エンジンの再起動を足し、SandS の歩く骨組みと FocusIn の読み直しの E2E を通す
wave: 1
deps: [T001]
status: done
agent: build_T002
base: a4ab9443e6691001b25029a88a755888fd79dce7
worktree: null
task_branch: null
files:
  - e2e-ibus/conftest.py
  - e2e-ibus/ibus_helpers.py
  - e2e-ibus/fake_notifications.py
  - e2e-ibus/test_isolation_invariants.py
  - e2e-ibus/test_sands_sticky.py
  - e2e-ibus/test_config.py
---

# T002 — e2e-ibus のハーネスに ForwardKeyEvent の記録・設定ファイルの口・偽の通知のサーバー・マスター辞書を置かない口・準備の口・エンジンの再起動を足し、SandS の歩く骨組みと FocusIn の読み直しの E2E を通す

## Context

今の e2e-ibus のハーネス（`e2e-ibus/conftest.py` の `start_isolated_ibus`、`e2e-ibus/ibus_helpers.py` の `IBusSession`）は、テストごとに自前の dbus-daemon と ibus-daemon を立て、隔離した `XDG_CONFIG_HOME`・`XDG_DATA_HOME`・セッションバス（`DBUS_SESSION_BUS_ADDRESS`）をエンジンに渡すが、`ForwardKeyEvent` と通知を記録せず、設定ファイルを置く口もマスター辞書を置かない口も無い（evidence-codebase.md）。SYNTHESIS の決定「E2E での ForwardKeyEvent と通知の観測」: (1) `_move_signals` に InputContext の `ForwardKeyEvent (uuu)` を足し、`("forward", keyval, keycode, state)` として既存の `events` に入れる（今のエンジンは SandS を on にしたときしか出さないので既存の判定は変わらず、CommitText との順も同じ列で見られる）。ハーネスは `EffectivePostProcessKeyEvent` を設定しない。(2) fcitx5 版の `FakeNotificationDaemon`（`e2e/test_dict_error_notification.py`）を e2e-ibus に写し（import しない）、テストの自前のバスで `org.freedesktop.Notifications` を取る。dbus-daemon を立てた後・`SetGlobalEngine` の前に立てる（後に立てると起動直後の Notify を取り逃す）。「応える」形と「名前を取って黙る」形を持つ。(3) マスター辞書を置かない・壊したものを置く口。(4) 設定は各テストの隔離した `$XDG_CONFIG_HOME/ibus-sekka/config.json` に書くだけ（`_ALLOWED_ENV` は変えない）。「セッションバスが無い」は作らない（`DBUS_SESSION_BUS_ADDRESS` を外すと実のバスに落ちうる）。SYNTHESIS For the planner の歩く骨組み: 設定ファイルの `SandS: true` を読んで context に当て、Space の単打で ForwardKeyEvent が押しと離しの1回ずつ出て離しに TRUE で答えることを、ハーネスの forward の記録で確かめる1本。wave-1 blocker (2)（ForwardKeyEvent が InputContext のシグナルとして返答より前に届き記録できる）と (4)（FocusIn が付け直しのたびに来て、設定の読み直しが次のフォーカスで効く、confidence medium）をこの task の E2E で確かめる。T001 が設定ファイルの形と ForwardKeyEvent の形を定める（Interface contract）。E7 の辞書の場所（エンジンの再起動から効く）を T006 が確かめられるよう、エンジンを再起動する補助もここで作る。

## Approach

- `e2e-ibus/ibus_helpers.py`: `_move_signals` に `ForwardKeyEvent` を足し、`events` の docstring に `("forward", keyval, keycode, state)` を書く。既存の事象の形と `clear_events` は変えない。
- `e2e-ibus/fake_notifications.py`（新しい）: `e2e/test_dict_error_notification.py` の `FakeNotificationDaemon` を写して作り直す（jeepney、別スレッドで受ける形など。e2e/ からは import しない）。Interface contract の形にする。Notify の引数をすべて記録し、`reply=False` の形では名前を取って Notify に返答しない。
- `e2e-ibus/conftest.py`: `start_isolated_ibus` に Interface contract の引数（`master_dict=None`・`config`・`notifications`・`prepare`）を足し、`IsolatedIBus` に `notifications` と `restart_engine()` を、モジュールに `config_file`・`write_config` と fixture `ibus_env_factory` を足す。順は dbus-daemon → 隔離のディレクトリ → マスター辞書（None なら置かない）→ 設定ファイル → 偽の通知のサーバー → `prepare(env)` → 門番（`assert_ibus_isolation`、`_ALLOWED_ENV`）→ ibus-daemon。止める順は session → ibus-daemon → 偽の通知のサーバー → dbus-daemon。既存の fixture（`ibus_sekka_factory`・`isolated_ibus`・`ibus_sekka`・`isolated_ibus_factory`）の形と意味は変えない。`_ALLOWED_ENV`・`build_daemon_env`・`build_daemon_argv` は変えない（N3、INTENT Constraints「E2E の安全」）。
- `restart_engine()`: エンジンのプロセス（`engine_pids()`）を SIGTERM で止めて終わるのを待ち（ユーザー辞書の保存を待つ）、ibus-daemon に新しいエンジンを起こさせて Sekka を選び直し、events を空にして返す。ibus-daemon が同じ名前の `SetGlobalEngine` で起こし直さないなら、別の正しい手段（例: 大域のエンジンを外してから選び直す）を探し、どれも無いなら NEEDS-ORCHESTRATOR で止まる（T006 の E7 の辞書の場所の確かめ方が変わるため）。`ibus-daemon --replace`・`dbus-run-session` は使わない。
- `e2e-ibus/test_isolation_invariants.py`: 新しい口（`config`・`notifications`・`prepare`）を使っても環境の変数の集合が `_ALLOWED_ENV` の中のままで、設定ファイルが隔離した `XDG_CONFIG_HOME` の下にだけ書かれることを足す（N3）。既存のテストは緑のまま。
- 歩く骨組み `e2e-ibus/test_sands_sticky.py`（新しい、T005 が広げる）: `config={"SandS": True}` で起こし、Space（keyval 0x20、keycode 57）の押しの返答が TRUE、離しの返答が TRUE で、`events` にちょうど2つの forward（押し: keyval 0x20・keycode 57・state に FORWARD（1<<25）あり RELEASE なし、離し: FORWARD と RELEASE あり）が、その離しの `("reply", True)` より前に記録され、commit が無いことを確かめる。設定ファイルなし（既定）では Space の押しが素通し（FALSE）で forward が出ないことも確かめる。テストの名前と docstring は日本語（`e2e/test_sands_sticky.py` の形）。
- FocusIn の読み直しの骨組み `e2e-ibus/test_config.py`（新しい、T006 が広げる）: 設定ファイルなしで起こし、`write_config(env, {"TriggerKey": ["Control+space"]})` で書いてから `focus_out`・`focus_in` すると、`Kanji` + Ctrl+Space で第1候補の表示になり Ctrl-J では変換しないこと、書いた直後でフォーカスを動かす前は Ctrl-J のまま変わらないこと、を確かめる（blocker (4)）。あわせて `restart_engine()` の後にエンジンの pid が変わり、`Kanji` + Ctrl-J が変換できることを確かめる。FocusIn が付け直しのたびに来ず次のフォーカスで効かないなら、黙って CreateEngine だけに落とさず NEEDS-ORCHESTRATOR で止まる（INTENT の「次のフォーカスから」の裁定を問い直すため）。
- 偽の通知のサーバーの起動の確かめ（blocker (3) のハーネスの側）: `notifications="reply"` と `"silent"` で起こしても Sekka が選ばれ、`Kanji` + Ctrl-J がすぐ（返答の待ち時間が既定の `_CALL_TIMEOUT` より十分短く）処理されることを `test_config.py` か `test_isolation_invariants.py` で確かめる。Notify の記録そのものは T003 の E2E が確かめる。
- E2E の安全（INTENT N3、judgment: 「IBus 版の設定は自前のファイルで、E2E は隔離した `XDG_CONFIG_HOME` の下だけを使う。fcitx5 版の設定ファイルを書き換えない」）: 実の `~/.config/ibus`・`~/.config/fcitx5`・dconf・動いている ibus-daemon に触れない。`e2e/conftest.py` と e2e/ のファイルは変えない（INTENT Scope: out）。
- 並列（`pytest-xdist`）のまま。新しいテストも自前のバスとデーモンで、テストの間でファイルを共有しない。
- コミットしない。試しのファイルを作業ツリーに残さない（LESSONS 030）。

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

- SC5

## Acceptance criteria

1. `e2e-ibus/test_sands_sticky.py` の歩く骨組みが、`config={"SandS": True}` の隔離した IBus で Space の単打の離しに TRUE で答え、`events` にちょうど2つの forward（keyval 0x20・keycode 57、押しは FORWARD あり RELEASE なし、離しは FORWARD と RELEASE あり）がその離しの返答より前にあり commit が無いこと、既定（ファイルなし）では Space の押しが FALSE で forward が無いことを確かめて緑。
2. `e2e-ibus/test_config.py` が、設定ファイルを書いた直後は変換キーが変わらず、`focus_out`・`focus_in` の後に Ctrl+Space で変換でき Ctrl-J では変換しないこと、`restart_engine()` の後にエンジンの pid が変わり変換できることを確かめて緑。
3. `notifications="reply"`・`"silent"`・None のどれで起こしても Sekka が選ばれて打鍵がすぐ処理されることを確かめるテストが緑。`fake_notifications.py` は e2e/ を import しない。
4. 新しい口を使っても空から組んだ環境の変数が `_ALLOWED_ENV` の中のままで、設定ファイルは隔離した `XDG_CONFIG_HOME` の下だけに書かれることを `test_isolation_invariants.py` が確かめて緑（N3）。`_ALLOWED_ENV`・`build_daemon_env`・`build_daemon_argv` と `e2e/` に変更が無い。
5. SC5: `(cd e2e-ibus && python3 -m pytest -n auto)` の全件（M029・M030 の既存のテストと新しいテスト）が緑。ルート CI の緑は Dependency notes の「CI の証拠」の run（T003 の land の後の `wip/m031-ci`）で確かめる。

## Verify

```bash
nix develop --command bash -c 'set -e
(cd ibus-sekka && cargo build --release --locked)
(cd libsekka && cargo build --release --bin sekka-dict-tool)
grep -q "\"forward\"" e2e-ibus/ibus_helpers.py
grep -q "class FakeNotificationDaemon" e2e-ibus/fake_notifications.py
grep -q "def restart_engine" e2e-ibus/conftest.py
grep -q "def ibus_env_factory" e2e-ibus/conftest.py
if grep -q "from e2e\|import dbus_helpers" e2e-ibus/fake_notifications.py; then exit 1; fi
git diff --quiet f495727ba6cb8c947ed31b0c5448623a5ed7b9c9 -- e2e libsekka/src
cd e2e-ibus && python3 -m pytest -p no:cacheprovider -n auto test_sands_sticky.py test_config.py test_isolation_invariants.py && python3 -m pytest -p no:cacheprovider -n auto'
```

Heavy: yes

## Log

- 2026-12-20 — created by planner
- 2026-12-20 — build_T002（実装）: `ibus_helpers.py`: `_move_signals` に InputContext の `ForwardKeyEvent` を足し `("forward", keyval, keycode, state)` として `events` に入れる（docstring も）。`FORWARD_MASK`（1<<25）と、エンジンを選び直す `IBusSession.reselect_engine()` を足した（既存の事象の形・`clear_events` は変えない）。`fake_notifications.py`（新）: e2e/ の `FakeNotificationDaemon` を写して作り直し（e2e/ は import しない）、`__init__(bus_address, *, reply=True)`・`start()`（DO_NOT_QUEUE で名前を取るまで待つ）・`stop()`・`notifications: List[Notification]`・`wait_for_count`。黙る形はどのメソッドにも返答せず Notify は記録する。`conftest.py`: `start_isolated_ibus(master_dict: Optional, *, config, notifications, prepare)`（順は dbus-daemon → 隔離のディレクトリ → マスター辞書（None なら置かない）→ 設定ファイル → 偽の通知のサーバー → prepare → 門番 → ibus-daemon、止める順は session → ibus-daemon → 偽サーバー → dbus-daemon）、`IsolatedIBus.notifications`・`restart_engine()`、`config_file`・`write_config`（隔離した HOME の下でなければ AssertionError）、fixture `ibus_env_factory`。`_ALLOWED_ENV`・`build_daemon_env`・`build_daemon_argv`・既存の fixture は変えていない。新しいテスト: `test_sands_sticky.py`（歩く骨組み2本）、`test_config.py`（FocusIn の読み直し・再起動・通知のサーバーの3形）、`test_isolation_invariants.py` に N3 の6本。
- 2026-12-20 — build_T002（blocker の確かめ）: (2) ForwardKeyEvent は InputContext のシグナルとして離しの返答より前に届き、押し（0x20, 57, FORWARD）・離し（0x20, 57, FORWARD|RELEASE）の2つだけが記録された。(4) 設定を書いた直後は Ctrl-J のまま、`focus_out`・`focus_in` の後は Ctrl+Space で変換し Ctrl-J では変換しない（FocusIn が付け直しで届き読み直しが効く）。`restart_engine()` は SIGTERM → 終わるのを待つ → 0.3 秒受け取り → 同じ名前の `SetGlobalEngine` で新しいエンジンが起き（pid が変わる）、変換できた。NEEDS-ORCHESTRATOR の条件は起きなかった。注記: 今のエンジンは SIGTERM を捕まえないので、SIGTERM ではユーザー辞書の close（保存）を通らずに終わる（ibus-sekka は本 task の files の外。T006 が E7 で保存を当てにするなら要注意）。
- 2026-12-20 — build_T002（Verify）: `dispatch_driver.py verify --task-id T002` は pass（exit 0。新しい3ファイル 58 passed、e2e-ibus 全件 235 passed）。新しい3ファイルを5回続けて走らせて5回とも 58 passed。実の `~/.config/ibus-sekka` は作られていない。
- 2026-12-20 — orchestrator Verify (sidecar gsd-path-verify/task-t002-verify): pass, exit 0; output tail:
  ```
     Compiling simdutf8 v0.1.5
     Compiling itoa v1.0.17
     Compiling core_detect v1.0.0
     Compiling log v0.4.29
     Compiling memchr v2.8.0
     Compiling strsim v0.11.1
     Compiling fxhash v0.2.1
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
     Compiling sekka v0.19.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t002-verify/libsekka)
      Finished `release` profile [optimized] target(s) in 4.18s
  ```
