---
id: T006
title: IBus 版の設定ファイルの8項目・既定値・誤り・効く時期を、fcitx5 版の設定の E2E と同じ期待で e2e-ibus に足す
wave: 2
deps: [T002, T003]
status: done
agent: build_T006
base: 53b7765be81d133550d86151e7097a2ef77b786c
worktree: null
task_branch: null
files:
  - e2e-ibus/test_config.py
---

# T006 — IBus 版の設定ファイルの8項目・既定値・誤り・効く時期を、fcitx5 版の設定の E2E と同じ期待で e2e-ibus に足す

## Context

INTENT SC2: 隔離した ibus-daemon の E2E で、IBus 版の設定ファイルに書いた fcitx5 版と同じ8項目（`DictionaryPath`・`UserDictionaryPath`・`TriggerKey`・`SandS`・`StickyShiftKey`・`HintKey`・`SelectionKeys`・`CandidateLayout`、名前と既定値は fcitx5 版・Windows 版と同じ）が効く: 変えた変換キーで変換でき、キーの設定は次にフォーカスしたときから、辞書の場所2つはエンジンの再起動から効く。設定ファイルが無ければ既定値で動く。T001 が設定ファイルの形と効く時期と候補表の値（page_size・orientation）を定め、T002 がハーネス（`config`・`write_config`・`restart_engine`・`notifications`）と FocusIn の読み直しの骨組み（このファイルの最初のテスト）を作り、T003 が設定の誤りの知らせ（`Sekka: 設定に誤りがあります`）を定めた（Interface contract）。fcitx5 版の手本: `e2e/test_config_trigger_key.py`・`e2e/test_config_dictionary_path.py`・`e2e/test_selection_keys_symbols.py`・`e2e/test_hint_narrowing.py`（ヒントキー）。fcitx5 版の `SetConfig` は、IBus では `write_config` と `focus_out`・`focus_in`（キーの設定）、`restart_engine`（辞書の場所）に写す。

## Approach

- `e2e-ibus/test_config.py` を広げる（T002 の骨組みは残す）。テストの名前と docstring は日本語。
- 8項目のそれぞれが効くこと: `TriggerKey`（`["Control+space"]` で変換し Ctrl-J では変換しない、2件で両方、空の配列の扱いは T001 の規則（Windows 版の `load` と同じ）のとおり）、`SandS`・`StickyShiftKey`（T005 と重ならない最小の1件ずつ: 効く・効かない）、`HintKey`（別のキーでヒントが効き `;` は今の動き）、`SelectionKeys`（例 `"hjkl;"` で `UpdateLookupTable` の page_size が 5・ラベルが libsekka の文、ラベルのキーで確定）、`CandidateLayout`（`"Horizontal"` で orientation 0、既定は 1）、`DictionaryPath`（別のマスター辞書のパスで、そこにだけある語が変換できる）、`UserDictionaryPath`（別の場所で登録・学習がそこに残る、既定の `$XDG_DATA_HOME/fcitx5/sekka/user-dict.db` には作られない）。
- INTENT の E5・E6・E7 を、名前が `test_M031_E5_`・`test_M031_E6_`・`test_M031_E7_` で始まる明示のテストにする（下の Acceptance criteria）。E6 の知らせの確かめは `notifications="reply"` で、通知の summary `Sekka: 設定に誤りがあります` と、次の押しの aux の `設定に誤りがあります` を見る。
- 書き方は `config` の口（dict・str・bytes）で、空のファイル・空白だけ・BOM 付き・JSON でない・知らない項目・型の誤りを作る。実の `~/.config` に触れない。
- エンジンの不具合を見つけたら、このファイルだけで回避せず、NEEDS-ORCHESTRATOR で止まる（ibus-sekka のファイルはこの task の files に無い。fix の task になる）。fcitx5 版の E2E と e2e/ のファイルは変えない。
- 設定の場所（INTENT N3、judgment: 「IBus 版の設定は自前のファイルで、E2E は隔離した `XDG_CONFIG_HOME` の下だけを使う。fcitx5 版の設定ファイルを書き換えない」）: 書くのは隔離した `$XDG_CONFIG_HOME/ibus-sekka/config.json` だけで、隔離した `$XDG_CONFIG_HOME/fcitx5` が作られないことも確かめる。
- 並列（`-n auto`）で緑。コミットしない。試しのファイルを作業ツリーに残さない（LESSONS 030）。

## Interface contract

<!-- 設定ファイル（T001 が定める。T002・T005・T006・T007 が使う） -->

- 置き場所: `$XDG_CONFIG_HOME/ibus-sekka/config.json`（`XDG_CONFIG_HOME` が未設定・空・相対なら `$HOME/.config/ibus-sekka/config.json`）。ibus-sekka は読むだけで書かない。
- 形: UTF-8 の JSON のオブジェクト（先頭の BOM は捨てる）。項目と型と既定値: `"DictionaryPath"`: 文字列（`""`＝今の探し方）、`"UserDictionaryPath"`: 文字列（`""`＝今の `$XDG_DATA_HOME/fcitx5/sekka/user-dict.db`）、`"TriggerKey"`: 文字列の配列（`["Control+j"]`）、`"SandS"`: 真偽（`false`）、`"StickyShiftKey"`: 文字列（`""`＝なし）、`"HintKey"`: 文字列（`"semicolon"`）、`"SelectionKeys"`: 文字列（`"asdfjkl"`）、`"CandidateLayout"`: `"Vertical"` か `"Horizontal"`（`"Vertical"`）。`DictionaryPath`・`UserDictionaryPath` に書いたパスにファイルが無いときは「見つからない」と同じ扱い（マスター辞書なら `DictOpen::NoPath` の知らせ）。キーの文字列は fcitx5 の書き方（`Control+j`・`semicolon`・`Control+space`）で、libsekka の `sekka_key_from_string` が読む。無い項目は既定値、知らない項目の名前は無視する。
- ファイルが無い（NotFound）・0 バイト・空白だけ: 8項目すべて既定値、問題なし。JSON として読めない・オブジェクトでない・NotFound 以外の読み込みの失敗: 8項目すべて既定値、問題は Unreadable。項目の型の誤り・libsekka が受け付けない値: その項目だけ既定値、問題は Rejected にその項目の名前（上の項目の順）。受け付けの規則はほかは `windows-sekka/config/src/lib.rs` の `load` と同じ。
- 効く時期: キーの6項目（`TriggerKey`・`SandS`・`StickyShiftKey`・`HintKey`・`SelectionKeys`・`CandidateLayout`）は、`CreateEngine` と各エンジンの `FocusIn` でファイルのバイト列が前回と違うときに読み直して当てる。`ProcessKeyEvent` の間は変わらない。辞書の場所2つはプロセスの起動のときの1回だけ（エンジンの再起動まで前の辞書のまま）。

<!-- 候補表の値の変更（T001 が定める。T006 が使う） -->

- `UpdateLookupTable` の page_size は当てた `SelectionKeys` の文字数（既定 7）、orientation は `CandidateLayout` が `Vertical` なら 1、`Horizontal` なら 0。ほかの値と送り方は M030 のまま（ラベルは `sekka_context_get_page_label` の文そのまま）。

<!-- e2e-ibus のハーネスの API（T002 が定める。T003・T004・T005・T006 が使う） -->

- `IBusSession.events` の新しい要素 `("forward", keyval: int, keycode: int, state: int)`（InputContext の `ForwardKeyEvent` を届いた順に、ほかの `events` の要素と同じ列に入れる）。
- `start_isolated_ibus(master_dict: Optional[pathlib.Path], *, config: Union[None, dict, str, bytes] = None, notifications: Optional[str] = None, prepare: Optional[Callable[[Dict[str, str]], None]] = None)`（context manager、`IsolatedIBus` を渡す）: `master_dict` が None ならマスター辞書を置かない（エンジンの探し方では見つからない）。`config` は None なら書かない、dict なら `json.dumps(config, ensure_ascii=False)` を、str なら UTF-8 でそのまま、bytes ならそのまま `config_file(env)` に、ibus-daemon を起こす前に書く。`notifications` は None なら誰も `org.freedesktop.Notifications` を持たない、`"reply"` なら応える偽サーバー、`"silent"` なら名前を取って返答しない偽サーバーを、自前のバス（`bus_address`）に ibus-daemon より前に立てる。`prepare(env)` は設定ファイルと偽サーバーの後、門番と ibus-daemon の前に呼ぶ。
- `IsolatedIBus.notifications: Optional[FakeNotificationDaemon]`、`IsolatedIBus.restart_engine() -> None`（エンジンのプロセスを SIGTERM で止めて終わるのを待ち、新しいエンジンで Sekka を選び直し、`session.events`・`ui_events`・`preedit_attrs` を空にして返る。同じ `env`・同じ XDG のディレクトリのまま）。
- `config_file(env: Dict[str, str]) -> pathlib.Path`（`$XDG_CONFIG_HOME/ibus-sekka/config.json`）、`write_config(env: Dict[str, str], config: Union[dict, str, bytes]) -> None`（`start_isolated_ibus` の `config` と同じ書き方、親のディレクトリを作る）。
- fixture `ibus_env_factory` → `start(master_dict: Optional[pathlib.Path], **kwargs) -> IsolatedIBus`（kwargs は `start_isolated_ibus` と同じ。返る `session` の `events`・`ui_events` は空。テストの終わりに止める。1つのテストで何度も呼べる）。
- `e2e-ibus/fake_notifications.py` の `class FakeNotificationDaemon`: `__init__(self, bus_address: str, *, reply: bool = True)`、`start() -> None`（名前を取るまで待つ）、`stop() -> None`、`notifications: List[Notification]`（届いた順）、`wait_for_count(n: int, timeout: float) -> bool`。`Notification` は `app_name: str`・`replaces_id: int`・`app_icon: str`・`summary: str`・`body: str`・`actions: List[str]`・`hints: Dict[str, Any]`（`"urgency"` は int）・`expire_timeout: int` を持つ。

<!-- 知らせの文と送り方（T003 が定める。T006・T007 が使う） -->

- 知らせの種類と文（日本語の固定の文。打鍵・辞書の中身を入れない）: マスター辞書が見つからない（`DictOpen::NoPath`）＝`マスター辞書が見つかりません`、マスター辞書を開けない（`DictOpen::Failed`）＝`マスター辞書を開けません`、ユーザー辞書を開けない（`DictOpen::Failed`、ほかのプロセスが握っているときを含む）＝`ユーザー辞書を開けません`、設定の問題（`ConfigProblem::Unreadable` か `Rejected`）＝`設定に誤りがあります`。
- デスクトップの通知: 種類ごとに1つ、セッションバスの `org.freedesktop.Notifications` の `Notify(susssasa{sv}i)` を返事を待たずに送る。app_name `"Sekka"`、replaces_id 0、app_icon `""`、summary `"Sekka: " + 文`、body は種類と対処の日本語（辞書はパスを含めてよい、設定は Rejected の項目の名前を `、` でつなぐ。打鍵・辞書の中身・設定の値は入れない）、actions 空、hints `{"urgency": BYTE 1}`、expire_timeout -1。
- 候補の上の1行（補助の文字）の知らせ: `"Sekka: "` に、まだ1行に見せていない今の知らせの文を種類の順（マスター・ユーザー・設定）に `" / "` でつないだもの（例 `Sekka: マスター辞書が見つかりません / 設定に誤りがあります`）。属性なし。
- 「1回」: 知らせの状態はプロセスで1つ（エンジンのオブジェクトに持たない）。種類ごとに最後に知らせた中身の鍵を持ち、同じ鍵なら通知も1行も繰り返さない。設定の問題が消えたら鍵を消し、再び問題になれば（別の中身でも同じ中身でも）もう一度知らせる。辞書の知らせの状態はエンジンの再起動まで変わらない。
- 時点: 辞書の知らせは `main` が IBus に名乗った後に通知を送り、設定の知らせは起動の読み込みと `CreateEngine`・`FocusIn` の読み直しで鍵が変わったときに送る。1行の知らせは、次の押しの `ProcessKeyEvent` の書き出しで出し、そのプリエディットが空に戻るまで（確定・取消・reset・フォーカスの移動で表示が空になるまで）残し、その後は出さない。キーの食べる・素通しの答えは知らせで変えない。

## Intent coverage

- SC2

## Acceptance criteria

1. SC2: `e2e-ibus/test_config.py` が、設定ファイルの `TriggerKey` で変えた変換キーで変換でき古い Ctrl-J では変換しないこと、`HintKey`・`SelectionKeys`（page_size とラベル）・`CandidateLayout`（orientation）・`SandS`・`StickyShiftKey` が効くことを確かめて緑。
2. SC2・E5（held-out、裁定は「設定ファイルが無い・空のとき、8項目すべてが fcitx5 版と同じ既定値で動き、知らせは出ない。E2E のテストで縛る」）: 同じファイルが、ファイルが無い・0 バイト・空白だけのそれぞれで、Ctrl-J で変換・`;` がヒント・page_size 7 とラベル `a. `〜・縦・SandS off（Space の押しは素通し）・sticky なし・既定の辞書の場所で動き、`notifications="reply"` の偽サーバーに通知が来ず aux に知らせが出ないことを確かめて緑。
3. SC2・E6（held-out、裁定は「設定に受け付けない値（キーの書き方の誤り・選択キーにできない文字・知らない項目の値）があるとき、その項目だけ既定値に戻して動き続け、SC3 の知らせを出す。E2E のテストで縛る」）: 同じファイルが、キーの書き方の誤り（`TriggerKey`）・選択キーにできない文字（`SelectionKeys`）・`CandidateLayout` の知らない値のそれぞれで、その項目だけ既定値に戻り（ほかの項目は書いたとおり効く）、通知 `Sekka: 設定に誤りがあります` が1つと aux の知らせが出ること、JSON として読めないファイルで8項目すべて既定値と同じ知らせになることを確かめて緑。
4. SC2・E7（held-out、裁定は「キーの設定は、ファイルを変えた後の次のフォーカスから効き、打っている途中の入力は変わらない。辞書の場所2つは、エンジンの再起動まで前の辞書のまま。E2E のテストで縛る」）: 同じファイルが、打っている途中（プリエディットがある間）にファイルを変えても次の `focus_in` までその入力の変換キーが変わらないこと、`DictionaryPath` を変えて `focus_out`・`focus_in` しても前の辞書のままで、`restart_engine()` の後に新しい辞書になること（`UserDictionaryPath` も同じ）を確かめて緑。
5. `(cd e2e-ibus && python3 -m pytest -n auto)` の全件が緑。`ibus-sekka/`・`e2e/` にこの task の変更が無い。

## Verify

```bash
nix develop --command bash -c 'set -e
(cd ibus-sekka && cargo build --release --locked)
(cd libsekka && cargo build --release --bin sekka-dict-tool)
grep -q "def test_M031_E5_" e2e-ibus/test_config.py
grep -q "def test_M031_E6_" e2e-ibus/test_config.py
grep -q "def test_M031_E7_" e2e-ibus/test_config.py
git diff --quiet f495727ba6cb8c947ed31b0c5448623a5ed7b9c9 -- e2e libsekka/src
cd e2e-ibus && python3 -m pytest -p no:cacheprovider -n auto test_config.py && python3 -m pytest -p no:cacheprovider -n auto'
```

Heavy: yes

## Log

- 2026-12-20 — created by planner
- 2026-12-21 — build_T006: `e2e-ibus/test_config.py` を広げた（T002 の骨組みの3テストはそのまま）。辞書は `dict_from_skk` の小さな辞書（かんじ の候補9つ・かんどう・あいだ、別の辞書に てすと）。足したもの: TriggerKey（Control+space・2件・逆順、空の配列は Rejected で Ctrl-J のまま知らせる）、HintKey（colon で `:` が絞り込み `;` は絞り込まず、semicolon に戻す）、SelectionKeys `hjkl;`（page_size 5・ラベル `h. `〜`;. `・`k` と `;` で位置の候補を確定）、CandidateLayout（Horizontal で 0・Vertical で 1）、SandS（書いて次のフォーカスで Space を食べ、false で素通しに戻る）、StickyShiftKey（semicolon で `;k` が `K`・`;kanji` が 漢字、空に戻すと効かない）、DictionaryPath（書いた辞書の語で変換し既定の場所の辞書は使わない）、UserDictionaryPath（書いた場所に sled の `db` ができ既定の場所には作らない、知らせなし）、BOM 付き・知らない項目は誤りにならない。`test_M031_E5_`（無い・0 バイト・空白だけ×8項目の既定値・知らせなし・ファイルを書き換えない）、`test_M031_E6_`（TriggerKey のキーの書き方の誤り・SelectionKeys の大文字／スペース／重なり・CandidateLayout の知らない値はその項目だけ既定値でほかは効き、通知1つ `Sekka: 設定に誤りがあります`＋本文に項目名＋次の押しの aux、JSON でない・オブジェクトでない・UTF-8 でないは8項目既定値で同じ知らせ、型の誤りは本文にその項目だけ）、`test_M031_E7_`（打っている途中の書き換えはその入力と同じフォーカスの候補表に効かず reset でも読み直さず次のフォーカスから、DictionaryPath・UserDictionaryPath はフォーカスの出入りで変わらず `restart_engine()` から）。N3: 隔離した `$XDG_CONFIG_HOME/fcitx5` が作られないことを確かめる。再起動の後の「前の辞書でない」は、再起動の前に確定した かんじ をユーザー辞書が覚えうるので、まだ打っていない かんどう で見た（エンジンの不具合ではない）。エンジンの不具合は見つからなかった。Verify（dispatch_driver verify）: pass（test_config.py 34 passed、e2e-ibus 全体 271 passed）。
- 2026-12-20 — orchestrator Verify (sidecar gsd-path-verify/task-t006-verify): pass, exit 0; output tail:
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
     Compiling sekka v0.19.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t006-verify/libsekka)
      Finished `release` profile [optimized] target(s) in 4.20s
  ```
- 2026-12-20 — orchestrator regression Verify of T002 (sidecar gsd-path-verify/task-t006-verify): pass, exit 0; output tail:
  ```
  ........................................................................ [ 82%]
  ...............                                                          [100%]
  ============================== 87 passed in 8.40s ==============================
  ============================= test session starts ==============================
  platform linux -- Python 3.13.12, pytest-9.0.2, pluggy-1.6.0
  rootdir: /home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t006-verify/e2e-ibus
  configfile: pytest.ini
  testpaths: .
  plugins: xdist-3.8.0
  created: 16/16 workers
  16 workers [271 items]
  
  ........................................................................ [ 26%]
  ........................................................................ [ 53%]
  ........................................................................ [ 79%]
  .......................................................                  [100%]
  ============================= 271 passed in 13.28s =============================
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t006-verify' is dirty
      Finished `release` profile [optimized] target(s) in 0.05s
      Finished `release` profile [optimized] target(s) in 0.03s
  ```
