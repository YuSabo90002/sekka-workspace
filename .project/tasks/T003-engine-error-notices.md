---
id: T003
title: 失敗の知らせ（セッションバスへのデスクトップの通知と候補の上の1行）をエンジンに足し、マスター辞書・ユーザー辞書（ほかのプロセスが握っているとき）・設定の誤りの知らせを E2E で縛る
wave: 1
deps: [T001, T002]
status: done
agent: build_T003
base: 2b5e9073c3ef0a2ff04b55c194063caf7b9af17f
worktree: null
task_branch: null
files:
  - ibus-sekka/Cargo.toml
  - ibus-sekka/Cargo.lock
  - ibus-sekka/src/notify.rs
  - ibus-sekka/src/engine.rs
  - ibus-sekka/src/factory.rs
  - ibus-sekka/src/main.rs
  - ibus-sekka/src/sekka_ffi.rs
  - e2e-ibus/test_dict_error_notification.py
---

# T003 — 失敗の知らせ（セッションバスへのデスクトップの通知と候補の上の1行）をエンジンに足し、マスター辞書・ユーザー辞書（ほかのプロセスが握っているとき）・設定の誤りの知らせを E2E で縛る

## Context

今の ibus-sekka は辞書を開けなくても標準エラーに出すだけで、ibus-daemon が `--verbose` なしではそれを捨てるので誰にも見えない（INTENT Problem、憲章 III のサイレント障害の禁止、evidence-codebase.md「dictionary failure is silent」）。SYNTHESIS の決定: (a)「通知の送り方」— IBus のバスとは別に、zbus 5 の `connection::Builder::session()`（受け継いだ `DBUS_SESSION_BUS_ADDRESS`）でセッションバスへの2つ目の接続を最初に通知が要るときに1回だけ作り、以後は clone して使う（今の zbus の機能 `async-io` のまま、新しい crate なし）。送りは既存の `Arc` で包んだ `Executor` に spawn したタスクで行い `CatchPanic` で包む。DBus のメソッド（`spawn = false` の ProcessKeyEvent・FocusIn・CreateEngine）の中でも、`main` の IBus 接続・名前の取得の前でも通知を await しない。`Notify` は `message::Builder` に `Flags::NoReplyExpected` を付けて `Connection::send` で送り返事を待たない（`NoAutoStart` は付けない）。接続の確立そのものも `async_io::Timer` との race で数秒（例 5 秒）で打ち切り、失敗したらその知らせの通知はあきらめて1行の知らせだけにする。(b)「知らせの「1回」の状態の置き場所と、送る時点」— プロセスで1つ、種類ごとに最後に知らせた中身の鍵、条件が消えたら鍵を消す（fcitx5 の `lastNotified*` の形、`fcitx5-sekka/src/sekka.h:397-489`）。辞書の失敗は `main` で IBus につなぐ前に `DictOpen` で分かるので、その結果を状態に入れ、`serve` で factory の名前を取った後に通知のタスクを spawn する。(c)「候補の上の1行の知らせの出し方と、補助の文字の優先」— 優先は 登録中 > Ctrl-X > 未表示の知らせ > ガイド、知らせは次の押しで出しプリエディットが空に戻るまで残す、知らせが出ている間はガイドの時計を出さない、文は短い日本語の1行で複数は「 / 」でつなぎパスは入れない。(d)「E10 の再現」（confidence low、wave-1 blocker (1)）— pytest のプロセスが隔離した `XDG_DATA_HOME` の下のユーザー辞書（`$XDG_DATA_HOME/fcitx5/sekka/user-dict.db`）の sled の `db` ファイルに `fcntl.flock(LOCK_EX)` を持った状態でエンジンを起こす。sled が先に置いた空の `db` で失敗の道だけを通るかは未検証なので、まず確かめ、通らなければ1回目の隔離したセッションでエンジンに実の sled の DB を作らせて止め、その `db` を flock してから2回目を起こす形に替える（libsekka は最大1秒待って失敗し、その後は開き直さない、evidence-pitfalls.md）。T001 が設定の共有の入れ物（`SharedConfig`・`ConfigProblem`）を、T002 がハーネス（`notifications`・`master_dict=None`・`prepare`・`FakeNotificationDaemon`）を定める。手本: fcitx5 版の `fcitx5-sekka/src/sekka.cpp`（`notifyDictionaryErrors`）と `e2e/test_dict_error_notification.py` の期待。

## Approach

- 新しい `ibus-sekka/src/notify.rs`: 知らせの状態（プロセスで1つ、`Arc` と `Mutex`）、種類と文、鍵の比較、通知の送り（2つ目の接続の遅延の作成と時間切れ、`NoReplyExpected` の `Notify` の組み立て、`CatchPanic` で包んだ spawn）を置く。鍵の判定と文の組み立ては純粋な関数にして単体テストで縛る（同じ鍵で2回目は送らない、設定の問題が消えたら鍵を消す、再発で送る、文の連結の順、打鍵の中身が入らない）。`Notify` の引数の形（`susssasa{sv}i`・urgency の BYTE 1・expire -1）も単体テストで縛る。
- `main.rs`: `open_dictionaries` の `DictOpen` の結果（種類・NoPath／Failed）を知らせの状態に入れる（今のログはそのまま。ログに入力の中身は無い）。`serve` で factory の名前を取った後に、辞書の知らせの通知のタスクを spawn する。IBus 接続の前に通知を await しない。起動の設定の読み込みの問題も状態に入れる。
- `factory.rs`・`engine.rs`: 知らせの状態を factory から各エンジンへ渡す。`CreateEngine`・`FocusIn` の `SharedConfig::refresh` の後に `ConfigProblem` から設定の鍵を更新し、変わったら通知のタスクを spawn する（await しない）。`current_aux` を Interface contract「補助の文字の優先」の形にし、(1) の段は空のまま置く（T004 が埋める）。ガイドの時計（M030 の `GuideClock`・`fire`・`guide_step`）が知らせを上書きしないよう、時計を出す条件に知らせを加える。知らせを見せた印とプリエディットが空に戻ったときの扱いはプロセスの状態に持つ（エンジンの選び直しで繰り返さない、E8）。`ProcessKeyEvent` の食べる・素通しの答えは知らせで変えない。
- `sekka_ffi.rs`: `DictOpen` に知らせに要る区別が足りなければ足す（既存の包みの形は変えない、`unsafe` は増やさない見込み）。`Cargo.toml`・`Cargo.lock` は、`futures-lite` など lock の木にすでにある crate を直に使うときだけ足す（新しい crate を lock に増やさない）。
- E2E `e2e-ibus/test_dict_error_notification.py`（新しい、テストの名前と docstring は日本語、`ibus_env_factory` を使う。INTENT の E8・E9・E10 は名前が `test_M031_E8_`・`test_M031_E9_`・`test_M031_E10_` で始まる明示のテストにする）:
  - マスター辞書が無い（`master_dict=None`、`notifications="reply"`）: 通知がちょうど1つ（app_name `Sekka`、summary `Sekka: マスター辞書が見つかりません`、urgency 1、expire -1）、最初の英字の押しの返答が TRUE でプリエディットにその字が出て（素通しにならない）、aux に `Sekka: マスター辞書が見つかりません` が出る。壊れたファイルをマスター辞書に置くと `マスター辞書を開けません`。
  - E8: 続けて打つ・確定する・`focus_out`/`focus_in` を繰り返す・2つ目の InputContext か大域のエンジンの選び直しでエンジンのオブジェクトを作り直しても、通知の数は1のままで、プリエディットが空に戻った後の打鍵で aux に同じ知らせが再び出ない。設定の誤り（`write_config` で `"SelectionKeys": "!!"` など）→ `focus_in` で設定の通知が1回 → 直して `focus_in` で通知なし → 再び誤って `focus_in` でもう1回、を確かめる（fcitx5 の `test_修正を挟んだ後の同一失敗の再発が通知される` と `test_無関係な設定変更を挟んでも同一失敗は再通知されない` の形）。
  - E9: `notifications="silent"`（名前を取って黙る）と None（誰も名前を持たない）で、マスター辞書が無い状態で起こし、各 `ProcessKeyEvent` の返答が速く（例えば 1 秒未満、測った値を assert の文に出す）来て、aux の知らせが出る。
  - E10: Context (d) の形でユーザー辞書をほかのプロセスが握った状態でエンジンを起こし、通知 `Sekka: ユーザー辞書を開けません` が1回と aux の知らせが出て、`fulldict_db` か `dict_from_skk` のマスター辞書で `Kanji` + Ctrl-J が変換でき（マスター辞書での変換が続く）、握られたユーザー辞書のファイルが書き換えられない（登録・学習が残らない）ことを確かめる。flock が失敗の道を通らなかったら替えの形に切り替え、どちらを使ったかと理由を task の Log に書く。
  - N4: 上の通知の summary・body と aux の知らせに、テストで打った文字・プリエディットの文・辞書の語が入らない。
- 知らせの中身（INTENT N4、judgment: 「知らせの文は失敗の種類と対処だけ。同じ知らせは状態が変わるまで1回（E8）」）: 打鍵・辞書の中身を入れない、打鍵のたびに出さない。
- ログ（INTENT N1、judgment: 「ibus-sekka のログ（`eprintln!` など）に入力の中身が入らない（憲章 I、fcitx5 版の FCITX_DEBUG と同じ方針）。レビューはログの出力の箇所を読む」）: 通知の送りの失敗のログは種類と zbus のエラーの種類だけ。
- 判断を持たない（INTENT N2、judgment: 「判断は libsekka（CHARTER の veto、憲章の責務分離）。ibus-sekka は libsekka の C ABI を呼んで結果を写すだけ」）: 知らせは辞書を開いた結果と設定の読み込みの結果を写すだけで、キーの判断を足さない。
- E2E の安全（INTENT N3、judgment: 「IBus 版の設定は自前のファイルで、E2E は隔離した `XDG_CONFIG_HOME` の下だけを使う。fcitx5 版の設定ファイルを書き換えない」）: flock するのは隔離した `XDG_DATA_HOME` の下のファイルだけ。servicedir や `DBUS_SESSION_BUS_ADDRESS` を外す形は使わない。
- IBus 内の `SendMessage` は使わない（SYNTHESIS Settled）。表示は IBus の標準のシグナルだけ（憲章 III の IBus の節）。コードコメントは英語。`unsafe` は `sekka_ffi.rs` の libsekka の呼び出しだけ。パニックは捕捉する（憲章 I）。
- コミットしない。試しのファイルを作業ツリーに残さない（LESSONS 030）。

## Interface contract

<!-- 設定の共有の入れ物（T001 が定める。T003 が使う） -->

- `ibus-sekka/src/config.rs` の `pub struct SharedConfig`（`Clone`、中は `Arc<Mutex<…>>`）: `pub fn load(path: Option<PathBuf>) -> SharedConfig`（1回読む）、`pub fn refresh(&self)`（丸ごと読み、バイト列が前回と違えば解析して世代を上げる）、`pub fn snapshot(&self) -> ConfigSnapshot`。
- `pub struct ConfigSnapshot { pub generation: u64, pub settings: Settings, pub problem: ConfigProblem }`、`#[derive(Clone, Debug, PartialEq, Eq)] pub enum ConfigProblem { None, Unreadable, Rejected(Vec<&'static str>) }`（`Rejected` の名前は Interface contract「設定ファイル」の項目の順）。`Settings` は8項目を持つ（フィールドの名前と型はコーダーが決める）。
- `main` が `SharedConfig` を1つ作り、`SekkaFactory::new` に渡し、factory が各エンジンへ clone して渡す。エンジンの `FocusIn` は `refresh` の後に `snapshot` を取り、世代が当てた世代と違えば当て直す（T003 はこの `refresh` の後に設定の誤りの知らせの更新を足す）。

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

<!-- 補助の文字の優先（T003 が定める。T004 が (1) を埋める） -->

- `UpdateAuxiliaryText` の中身は上から最初に当たるもの: (1) 登録中（`sekka_context_is_registering` が真）は登録の読みとプロンプト（T004 が埋める。T003 では空の段）、(2) `sekka_context_get_purge_prompt` が空でなければそれ、(3) まだ見せていない知らせの1行（Interface contract「知らせの文と送り方」）、(4) リアルタイムガイド。(1)(2) が出ている間、知らせは見せずに保留する。ガイドの時計は (1)〜(3) のどれかが出ている間は aux を書き換えない。visible は中身が空でないこと。送り方（`CommitText` → `UpdatePreeditText` → `UpdateLookupTable` → `UpdateAuxiliaryText`、`Show*`/`Hide*` を使わない）は M030 のまま。

## Intent coverage

- SC3

## Acceptance criteria

1. SC3: `e2e-ibus/test_dict_error_notification.py` が、マスター辞書が無い・壊れているとき、偽の通知のサーバーに Interface contract の形の通知（summary `Sekka: マスター辞書が見つかりません`／`Sekka: マスター辞書を開けません`）がちょうど1つ届き、最初の英字の押しが TRUE でプリエディットにその字が出て（黙って素通しにならない）、aux に同じ知らせの1行が出ることを確かめて緑。
2. SC3・E8（held-out、裁定は「同じ失敗の知らせ（通知と候補の上の1行）は状態が変わるまで1回だけで、打鍵やフォーカスのたびに繰り返さない。E2E のテストで縛る」）: 同じファイルが、打鍵・確定・フォーカスの出入り・エンジンのオブジェクトの作り直しを挟んでも通知が1つのままで、プリエディットが空に戻った後に aux の知らせが再び出ないこと、設定の誤りが直ると知らせが止み、再び誤るともう1回知らせることを確かめて緑。
3. SC3・E9（held-out、裁定は「セッションバスに通知のサーバーが無い・応えないときも、エンジンは打鍵を止めず（通知の送りで待たない）、候補の上の1行の知らせは出る。E2E のテストで縛る」）: 同じファイルが、`notifications="silent"` と None のそれぞれで、各打鍵の返答が速く来て（測った時間を出す）aux の知らせが出ることを確かめて緑。
4. SC3・E10（held-out、裁定は「ユーザー辞書をほかのプロセス（fcitx5 版を同時に動かしたとき）が開いていて開けないとき、知らせが出て、変換はマスター辞書で続く（学習・登録はしない）。E2E のテストで縛る」）: 同じファイルが、ユーザー辞書を握った状態で起こしたエンジンについて、通知 `Sekka: ユーザー辞書を開けません` が1つと aux の知らせが出て、マスター辞書での変換が続き、握られたユーザー辞書のファイルが書き換えられないことを確かめて緑。使った再現の形（flock か替えの形）と理由が task の Log にある。
5. `ibus-sekka` の単体テストが、鍵の判定（同じ鍵は送らない・消えたら消す・再発で送る）、1行の文の連結、`Notify` の引数の形（`susssasa{sv}i`、urgency の BYTE 1、expire -1、app_name `Sekka`）を確かめて緑。DBus のメソッドと `main` の IBus 接続の前に通知を await するコードが無い（送りは spawn、`NoReplyExpected`）。通知と aux の文に打鍵・辞書の中身が入らない（N4）。ログに入力の中身が無い（N1）。
6. `ibus-sekka` の fmt・clippy（`-D warnings`）・`cargo test --locked`・`cargo build --release --locked` が緑で、`(cd e2e-ibus && python3 -m pytest -n auto)` の全件（M029・M030・T002 のテストを含む）が緑。`libsekka/src` と `e2e/` に変更が無い。

## Verify

```bash
nix develop --command bash -c 'set -e
(cd ibus-sekka && cargo fmt --check && cargo clippy --locked --all-targets -- -D warnings && cargo test --locked && cargo build --release --locked)
(cd libsekka && cargo build --release --bin sekka-dict-tool)
grep -q "org.freedesktop.Notifications" ibus-sekka/src/notify.rs
grep -q "NoReplyExpected" ibus-sekka/src/notify.rs
grep -qF "マスター辞書が見つかりません" ibus-sekka/src/notify.rs
grep -qF "ユーザー辞書を開けません" ibus-sekka/src/notify.rs
grep -qF "設定に誤りがあります" ibus-sekka/src/notify.rs
grep -q "def test_M031_E8_" e2e-ibus/test_dict_error_notification.py
grep -q "def test_M031_E9_" e2e-ibus/test_dict_error_notification.py
grep -q "def test_M031_E10_" e2e-ibus/test_dict_error_notification.py
git diff --quiet f495727ba6cb8c947ed31b0c5448623a5ed7b9c9 -- libsekka/src e2e
cd e2e-ibus && python3 -m pytest -p no:cacheprovider -n auto -rA test_dict_error_notification.py && python3 -m pytest -p no:cacheprovider -n auto'
```

Heavy: yes

## Log

- 2026-12-20 — created by planner
- 2026-12-20 — build_T003（coder）: 実装。新しい `ibus-sekka/src/notify.rs` に、知らせの種類と固定の文（`マスター辞書が見つかりません`・`マスター辞書を開けません`・`ユーザー辞書を開けません`・`設定に誤りがあります`）、純粋な `NoticeBoard`（種類ごとに最後に知らせた中身を持ち、同じなら送らない・`None` で消す・再発で送る、1行は `Sekka: ` に種類の順で ` / ` でつなぐ、次の押しで出しプリエディットが空に戻ると終わる、(1)(2) が出ている間は保留）、プロセスで1つの `Notices`（`Arc<Mutex>`、factory から各エンジンへ clone）、セッションバスへの2つ目の接続（`connection::Builder::session()`、最初に要るときに1回、`async_io::Timer` と `futures_lite::future::or` で 5 秒で打ち切り、失敗したら以後送らない）、`Notify(susssasa{sv}i)` を `Flags::NoReplyExpected` で `Connection::send`（`NoAutoStart` なし、返事を待たない）を置いた。送りはすべて executor に spawn した `CatchPanic` のタスク（`engine.rs` の `CatchPanic` を `pub(crate)` にした）。`main.rs` は executor と `Notices` を先に作り、`open_dictionaries` の `DictOpen` と起動の設定の問題を状態に入れ、`serve` で名前を取った後に spawn で送る（IBus 接続の前に何も await しない）。`factory.rs` の `CreateEngine` と `engine.rs` の `FocusIn`（`reload_settings`）は `refresh` の後に `Notices::update_config` で設定の鍵を更新し、変われば spawn で送る。`current_aux` を (1) 登録（空の段、T004 が埋める）> (2) Ctrl-X > (3) 知らせ > (4) ガイド にし（`AuxText::compose`）、`guide_step` に `held`（知らせを見せている）を足して時計を出さず、`fire` も知らせを見せている間は書かない。`ProcessKeyEvent` の答えは知らせで変えない（単体テスト `notices_never_change_whether_a_key_is_handled`）。`sekka_ffi.rs` は変更なし（`DictOpen` で足りた）。`Cargo.toml` に `futures-lite = "2"`（lock にすでにある 2.7.0、`Cargo.lock` は ibus-sekka の依存の1行だけ増えた）。ログは種類と zbus のエラーの種類だけ。
- 2026-12-20 — build_T003（coder）: E10 の再現の形は flock（SYNTHESIS (d) の第1の形）。試し（/tmp の外の作業ツリーには何も置かず /tmp で）で、`prepare` で `$XDG_DATA_HOME/fcitx5/sekka/user-dict.db/db` を空で作って `fcntl.flock(LOCK_EX)` を持ったまま起こすと、エンジンのログが `cannot open the user dictionary ... (code 5)` になり、失敗の道（libsekka の1秒の待ちの後の失敗）を通った。理由: sled 0.34.7 の `Config::open` は `open_file` の中で `try_lock_exclusive` を取り、中身を読む前にロックで失敗する。ただし sled はロックの前に `conf`（無ければ）と `blobs/` を作るので、テストは「エンジンが起きた後」の user-dict.db の下のファイルの（大きさ・mtime_ns・SHA256）を控え、変換・確定を2回した後に同じであることと `db` が 0 バイトのままであることで「書き換えられない」を確かめる。替えの形（2回起こす）は使っていない。
- 2026-12-20 — build_T003（coder）: E8 のエンジンのオブジェクトの作り直しは `reselect_engine()`（大域のエンジンの選び直し）で、Introspect で `/org/freedesktop/IBus/Engine` の子の番号が変わることをテストの中で確かめてから縛る（2つ目の InputContext の FocusIn ではオブジェクトは作り直されなかった）。
- 2026-12-20 — build_T003（coder）: Verify（`dispatch_driver.py verify --task-id T003`）pass: fmt・clippy・`cargo test --locked` 80 件・release build・grep・`git diff --quiet` 緑、`test_dict_error_notification.py` 7 件 passed、e2e-ibus 全体 242 件 passed（E9 の各 ProcessKeyEvent は 0.1〜0.7ms）。
- 2026-12-20 — orchestrator Verify (sidecar gsd-path-verify/task-t003-verify): pass, exit 0; output tail:
  ```
     Compiling log v0.4.29
     Compiling memchr v2.8.0
     Compiling multiversion_no_op v1.0.0
     Compiling itoa v1.0.17
     Compiling simdutf8 v0.1.5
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
     Compiling sekka v0.19.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t003-verify/libsekka)
      Finished `release` profile [optimized] target(s) in 4.16s
  ```
