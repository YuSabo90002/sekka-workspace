# Evidence — pitfalls

<!-- Written by one researcher role. Consumed by the decider. -->

Dimension: pitfalls
Questions assigned: エラーの通知の手段（`org.freedesktop.Notifications` をエンジンからどう送るか、セッションバスへの接続、サーバーが無いときの時間切れ）（ROADMAP の問い）; `ForwardKeyEvent` の引数（keyval・keycode・state）と、ibus-daemon・クライアントでの届き方。隔離したハーネスでそれを観測する方法

## Finding: 通知のサーバーが無いバスでは、dbus-daemon はすぐにエラーを返し、待たない

- **Claim**: 宛先の名前に持ち主が無いとき、dbus-daemon は (a) auto-start 有り（既定）で `.service` が無ければ `org.freedesktop.DBus.Error.ServiceUnknown`（"was not provided by any .service files"）を、(b) `NO_AUTO_START` の印付きなら `NameHasNoOwner` を、どちらもその場で返す。servicedir の無い e2e-ibus の自前のバスでは必ずこの即時のエラーの道になる。
- **Source**: https://gitlab.freedesktop.org/dbus/dbus/-/raw/main/bus/dispatch.c（425〜475行の `bus_dispatch` 内 `service == NULL && dbus_message_get_auto_start` の分岐）、https://gitlab.freedesktop.org/dbus/dbus/-/raw/main/bus/activation.c（1712行）、https://dbus.freedesktop.org/doc/dbus-specification.html（NO_AUTO_START）
- **Confidence**: high
- **Why it matters here**: E9（サーバーが無い）の「通知の送りで待たない」は、隔離したハーネスでは即時のエラーしか起こらないので、それだけで E9 を確かめた気になると下の「応えないサーバー」の道（時間切れ）を見逃す。

## Finding: 起動できるサーバー（.service）があるときの待ちは既定25秒、返答の時間切れは既定で無い

- **Claim**: dbus-daemon の設定の既定値は `activation_timeout`（`service_start_timeout`）が 25000ms、`reply_timeout` が -1（never）。実デスクトップに通知のデーモンの `.service` があって起動が遅い・固まると、呼び出し側は最大25秒（それ以上はクライアント側の時間切れ次第）待たされる。
- **Source**: https://gitlab.freedesktop.org/dbus/dbus/-/raw/main/bus/config-parser.c（507行 `activation_timeout = 25000`、551行 `reply_timeout = -1; /* never */`）、https://dbus.freedesktop.org/doc/dbus-daemon.1.html（servicedir と auto-activation）
- **Confidence**: high
- **Why it matters here**: SC3・E9 の「通知のサーバーが応えないときも打鍵を止めない」は、隔離したバスでは再現できない道（servicedir は憲章で禁止）なので、作りとして「待たない」ことを保証する必要がある。

## Finding: zbus 5.19 は method_timeout の既定が無く、応えない相手への呼び出しは永久に待つ

- **Claim**: ibus-sekka の `Cargo.lock` の zbus は 5.19.0。`connection::Builder` の既定は `method_timeout: None` で、`Connection::call_method` は `method_timeout` が無ければ返答を時間切れなしで待つ（`timeout(method, tout)` は設定時だけ）。`NoReplyExpected` の印（`Proxy::call_noreply`）なら返答を待たずに戻る。
- **Source**: `~/.cargo/registry/src/*/zbus-5.19.0/src/connection/builder.rs`（478〜488行 `method_timeout` の doc、653〜660行の既定値）、`zbus-5.19.0/src/connection/mod.rs`（260〜275行）、`zbus-5.19.0/src/proxy/mod.rs`（898行 `call_noreply`）、`ibus-sekka/Cargo.lock`（zbus 5.19.0）
- **Confidence**: high
- **Why it matters here**: Notify を `call_method` で await すると、名前を持っているが返事をしないサーバー（固まったデーモン、ハーネスの「黙る偽サーバー」）で永久に止まる。`call_noreply`、または `method_timeout` と別タスクへの切り離しのどちらかが要る。

## Finding: エンジンのメソッドは1本ずつ処理され、ibus-daemon は ProcessKeyEvent の返答を既定25秒・エンジンの起動を15秒待つ

- **Claim**: `SekkaEngine` と `SekkaFactory` は `#[interface(..., spawn = false)]` で呼び出しを届いた順に1つずつ処理する。ibus-daemon はエンジンへの `ProcessKeyEvent` を timeout `-1`（GDBus の既定＝25秒）で呼び、エンジンの起動（CreateEngine まで）は `g_gdbus_timeout = 15000`ms で待つ。
- **Source**: `ibus-sekka/src/engine.rs`（`#[interface(name = "org.freedesktop.IBus.Engine", spawn = false)]` とその上の注記）、`ibus-sekka/src/factory.rs`、https://raw.githubusercontent.com/ibus/ibus/main/bus/engineproxy.c（1169〜1176行 `g_dbus_proxy_call (... "ProcessKeyEvent" ..., -1, ...)`）、https://raw.githubusercontent.com/ibus/ibus/main/bus/global.c（33行）、https://raw.githubusercontent.com/ibus/ibus/main/bus/main.c（86行 `--timeout` の既定 15000）
- **Confidence**: high
- **Why it matters here**: `process_key_event`・`focus_in`（設定の読み直しと設定の誤りの通知を入れる場所）の中で Notify を await すると、その間の打鍵がすべて止まり、最悪 25 秒後にアプリへ素通しになる。起動時（`main` の IBus 接続の前）に同期でセッションバスへつなぐ・送ると、エンジンの登録が 15 秒の窓を食う。通知はエンジンのメソッドの外（`Executor` に spawn したタスクか noreply）で送る。

## Finding: zbus のセッションバスの探し方は DBUS_SESSION_BUS_ADDRESS → XDG_RUNTIME_DIR/bus → /run/user/UID/bus の順

- **Claim**: zbus 5.19 の `Address::session()` は `DBUS_SESSION_BUS_ADDRESS` が無ければ `unix:path=$XDG_RUNTIME_DIR/bus`、`XDG_RUNTIME_DIR` も無ければ `/run/user/<euid>/bus` を使う。e2e-ibus のハーネスは両方を隔離先に向けて ibus-daemon に渡しており、エンジンはそれを受け継ぐ。
- **Source**: `zbus-5.19.0/src/address/mod.rs`（64〜87行）、`e2e-ibus/conftest.py`（`build_daemon_env` の `DBUS_SESSION_BUS_ADDRESS`・`XDG_RUNTIME_DIR`、`_ALLOWED_ENV`、`assert_ibus_isolation` の (1)）
- **Confidence**: high
- **Why it matters here**: 今の門番では両方が必ずあるので安全だが、テストで「セッションバスが無い」を作ろうとして `DBUS_SESSION_BUS_ADDRESS` を外すと、`XDG_RUNTIME_DIR` が隔離先なら無害、両方外すと実の `/run/user/UID/bus`（実デスクトップのバス）につながり CHARTER の veto に触れる。「バスが無い」は隔離先の存在しないソケットを指す形で作る。

## Finding: 辞書の失敗は IBus に接続する前に分かり、今は誰にも見えない標準エラーにだけ出る

- **Claim**: `main.rs` は `bus::find_address` の後、IBus のバスにつなぐ前に `open_dictionaries` で辞書を開き、失敗を `eprintln!` で出すだけ。ibus-daemon は `--verbose` なしではエンジンの標準エラーを捨てる（LESSONS 029）。エンジンのプロセスは ibus-daemon がエンジンを選んだ時（ハーネスでは `session.start()` の `SetGlobalEngine`）に起こされる。
- **Source**: `ibus-sekka/src/main.rs`（`main` の `open_dictionaries(&DictEnv::from_process())` が `serve` より前）、`.project/LESSONS.md`（029-ibus-walking-skeleton の2つ目）、`e2e-ibus/ibus_helpers.py`（`start()` の `SetGlobalEngine`）
- **Confidence**: high
- **Why it matters here**: 失敗の状態（`DictOpen`）を通知の送り手と最初の打鍵の補助の文字の両方へ渡す経路が要る。偽の通知のサーバーは `SetGlobalEngine` より前に名前を取っていないと、起動直後の Notify を取り逃す（e2e の `fake_notification_daemon` も「起動の前に名前を奪取」を注記している）。今の `start_isolated_ibus(master_dict)` は dbus-daemon を起こしてすぐ ibus-daemon と `session.start()` まで進むので、その間に偽サーバーを差し込む口と、マスター辞書を置かない・壊す口が要る。

## Finding: ユーザー辞書のロックは sled の flock で、libsekka は最大1秒待って失敗し、その後は開き直さない

- **Claim**: sled 0.34.7 は `<user-dict.db>/db` に fs2 の `flock(LOCK_EX | LOCK_NB)` を取る。libsekka の `open_sled_waiting_for_lock` はロックの競合だけを最大1秒（5ms から倍々、上限50ms）試し直してから失敗を返す。ibus-sekka は辞書をプロセスで1回だけ開き、開き直す道が無い。
- **Source**: `libsekka/src/dictionary/user_dict.rs`（165〜205行）、`~/.cargo/registry/src/*/sled-0.34.7/src/config.rs`（578〜600行 `try_lock_exclusive`）、`fs2-0.4.3/src/unix.rs`（38〜39行）、`ibus-sekka/src/sekka_ffi.rs`（`Dictionaries` の doc「opened once per process」）
- **Confidence**: high
- **Why it matters here**: E10（fcitx5 版と同時に動かしてユーザー辞書を開けない）では、エンジンの起動が1秒遅れるだけで知らせとマスター辞書での変換は続けられる。「状態が変わるまで1回」の「状態」はエンジンの再起動まで変わらない。ハーネスでは別プロセス（pytest 自身）が同じパスの `db` に `fcntl.flock(LOCK_EX)` を持てばロックの競合を作れる見込み（sled が空の `db` ファイルを先に置かれても失敗の道だけを通るかは未検証、medium 相当の注意）。

## Finding: 大域のエンジンでは1つのエンジンのオブジェクトがコンテキストの間を移り、付くたびに FocusIn が来る

- **Claim**: ibus-daemon は `use_global_engine` のとき、フォーカスの移動で前のコンテキストからエンジンを外して新しいコンテキストに付け直し、`bus_input_context_set_engine` はコンテキストにフォーカスがあれば `focus_in` と `enable` をエンジンに送る。ファクトリーは `CreateEngine` のたびに新しいオブジェクトを作る（`Destroy` の後にエンジンを選び直すと別のオブジェクトになる）。
- **Source**: https://raw.githubusercontent.com/ibus/ibus/main/bus/ibusimpl.c（917〜933行 "dettach engine from the focused context"）、https://raw.githubusercontent.com/ibus/ibus/main/bus/inputcontext.c（3099〜3103行）、`ibus-sekka/src/factory.rs`（`create_engine` の doc「each call gets a new object」）
- **Confidence**: medium
- **Why it matters here**: 「次のフォーカスで設定を読み直す」は `FocusIn` で足りる（エンジンが付いた直後にも来る）。一方、知らせの「1回だけ」をエンジンのオブジェクトに持たせると、エンジンを選び直したときにもう一度出る。プロセスの失敗の状態と「見せたか」の印をどこに置くか（プロセスで1つか、エンジンごとか）を decide で決める必要がある（E8）。

## Finding: ibus-daemon は ForwardKeyEvent をフォーカスや能力で絞らずにクライアントへ送るが、同期モードのクライアントには返答の後の取り出しに回す

- **Claim**: `_engine_forward_key_event_cb` は `(uuu)` の keyval・keycode・state をそのまま、宛先をクライアントの一意の名前にした `ForwardKeyEvent` のシグナルで送る（`IBUS_CAP_*` や `has_focus` を見ない）。ただしクライアントが `EffectivePostProcessKeyEvent` を真にしていて `ProcessKeyEvent` の処理中なら、シグナルを出さずに `PostProcessKeyEvent` のプロパティの列（最大 `MAX_SYNC_DATA` 30件）に積み、クライアントが返答の後に取り出す。GTK の IM モジュールは同期モードでこのプロパティを使う。
- **Source**: https://raw.githubusercontent.com/ibus/ibus/main/bus/inputcontext.c（34行 `MAX_SYNC_DATA 30`、1077〜1100行 `_ic_process_key_event`、1614〜1660行 `_ic_get_post_process_key_event`、1762〜1767行、1840〜1900行 `bus_input_context_make_post_process_key_event`、2636〜2656行 `_engine_forward_key_event_cb`）、https://raw.githubusercontent.com/ibus/ibus/main/client/gtk2/ibusimcontext.c（2359行 `ibus_input_context_set_post_process_key_event (context, TRUE)`、905〜935行の同期・非同期の説明）
- **Confidence**: high
- **Why it matters here**: jeepney のハーネスはそのプロパティを設定しないので、`ForwardKeyEvent` はふつうのシグナルとして `ProcessKeyEvent` の返答より前に届き、今の「接続直後に張ったシグナルのフィルタ」でそのまま拾える。`_move_signals` に `ForwardKeyEvent` の分岐（`("forward", keyval, keycode, state)` を `events` に足す）を足せば、確定・プリエディットとの順も同じ記録で見られる。同期モードの GTK の道はハーネスでは通らないので手確認が受け持つ。

## Finding: 送り返したキーに IBUS_FORWARD_MASK が無いと GTK はそれをもう一度エンジンへ渡し、SandS では止まらない往復になりうる

- **Claim**: GTK3 は `ForwardKeyEvent` を `gdk_event_put` で（state をそのまま）、GTK4 は `gtk_im_context_filter_key` で同じ IM のフィルタに入れ直す。`ibus_im_context_filter_keypress` は state に `IBUS_HANDLED_MASK`（`1<<24`）か `IBUS_IGNORED_MASK`（＝`IBUS_FORWARD_MASK`、`1<<25`）があるときだけ ibus-daemon へ送らずに済ませ、無ければ再び `ProcessKeyEvent` にする。libibus の `ibus_engine_forward_key_event` はこの印を付けない。libsekka の `sekka_keysym_from_ibus_key` は HANDLED・FORWARD のビットを捨ててキーを写すので、戻ってきた Space は新しい Space として扱われる。gnome-shell でも同じ形の往復（#531）が起きて、mutter が `CLUTTER_EVENT_FLAG_INPUT_METHOD` で IM のフィルタを通さない形に直した。
- **Source**: https://raw.githubusercontent.com/ibus/ibus/main/client/gtk2/ibusimcontext.c（2096〜2150行 `_ibus_context_forward_key_event_cb`、1981〜2025行 `_create_gdk_event` の `event->state = state`、1225〜1250行と 672〜676行のマスクの判定、388行 "Avoid a loop with _ibus_context_forward_key_event_cb()"）、https://raw.githubusercontent.com/ibus/ibus/main/src/ibusengine.c（2120〜2130行）、https://raw.githubusercontent.com/ibus/ibus/main/src/ibustypes.h（89〜91行）、`libsekka/src/key_map.rs`（149行の doc）・`libsekka/src/capi.rs`（2855行の doc）、https://gitlab.gnome.org/GNOME/gnome-shell/issues/531（検索結果の要約。本文は 406 で開けず）、https://gitlab.gnome.org/GNOME/mutter/-/raw/main/clutter/clutter/clutter-input-method.c（531〜560行）
- **Confidence**: high
- **Why it matters here**: SandS の単打で送り返した Space の押しが戻ってくると libsekka はまた SandS の押しとして食べ、離しが戻ると再び単打として送り返す。X11 の GTK アプリで E1 が無限の往復になりうる。送り返すキーの state に `IBUS_FORWARD_MASK` を立てること、または FORWARD・HANDLED の付いたキーを素通しにする判断（憲章の責務分離では libsekka 側。ibus-sekka で `key_from_ibus` の前に絞るなら判断の置き場所を decide で裁く）が要る。ハーネスは往復させないので、E2E では state のビットを直接確かめる形でしか縛れない。

## Finding: keycode を 0 で送り返すと XIM と Wayland のアプリにはキーが届かない

- **Claim**: ibus-x11（XIM）は `_xim_forward_key_event` で keyval を使わず `keycode == 0 ? 0 : keycode + 8` の X の keycode だけを送る。gnome-shell（Wayland）は `forward_key(keyval, keycode + 8, state & MODIFIER_MASK, time, press)` を呼び、mutter は `keycode - 8` を evdev のコードとしてイベントを作り、Wayland のクライアントへはそのハードウェアの keycode で送る。Qt の IBus のプラグインは keyval から Qt のキーと文字を作る（keycode は付けるだけ）。
- **Source**: https://raw.githubusercontent.com/ibus/ibus/main/client/x11/main.c（897〜926行）、https://gitlab.gnome.org/GNOME/gnome-shell/-/raw/main/js/misc/inputMethod.js（252〜260行 `_onForwardKeyEvent`）、https://gitlab.gnome.org/GNOME/mutter/-/raw/main/clutter/clutter/clutter-input-method.c（531〜560行）、https://gitlab.gnome.org/GNOME/mutter/-/raw/main/src/wayland/meta-wayland-keyboard.c（609〜627行 `hardware_keycode`）、https://raw.githubusercontent.com/qt/qtbase/dev/src/plugins/platforminputcontexts/ibus/qibusplatforminputcontext.cpp（342〜375行）
- **Confidence**: high
- **Why it matters here**: SC4（GNOME の仮想環境で Space の単打で空白）は Wayland の道を通るので、送り返す Space の keycode は 0 でなく、受け取った離しの keycode（evdev の 57、ハーネスの `_SPECIAL_KEYCODES` と同じ）にする必要がある。E2E では keycode の値も記録して縛れる。

## Finding: 送り返しの押しと離しの後、元の離しを素通しにすると離しがもう1つアプリへ届く

- **Claim**: 今の `process_key` は「食べて転送の要求あり」を `handled = !forward`（＝FALSE、元のキーをアプリへ）に写す。SandS の単打の転送の要求は離しで来るので、このままでは押しを食べたまま離しだけがアプリへ届く（codebase の既出の指摘）。fcitx5 版は離しを `filterAndAccept` で食べた上で Space の押しと離しを2つ `forwardKey` する。IBus で `ForwardKeyEvent` を2つ送るなら、元の離しは TRUE で答えて食べないと、アプリには押し1つと離し2つが届く。
- **Source**: `ibus-sekka/src/engine.rs`（`process_key`）、`fcitx5-sekka/src/sekka.cpp`（135〜170行）、`.project/research/evidence-codebase.md`（"releases already reach libsekka, but a SandS Space tap would be lost today"）
- **Confidence**: high
- **Why it matters here**: E1 の「押しと離しがちょうど1回ずつ」は、ForwardKeyEvent の数に加えて、その離しの `ProcessKeyEvent` の返答が TRUE であることまで E2E で縛らないと崩れる。押しで来る転送（Tab・Enter など、今の handled=false の道）とは写し方が違う。

## Finding: 確定と送り返したキーの順は、同期モードや X11 で入れ替わった前例がある

- **Claim**: ibus-hangul は `IBUS_ENABLE_SYNC_MODE=1` で「確定・プリエディットの更新の後に返した FALSE」によりキーが確定より先に入る（`rksk ` が `가 나`）不具合を、`return TRUE` と処理の最後での `ibus_engine_forward_key_event` に変えて直した。ibus 1.5.28 の X11 クライアントは非同期の `process_key_event` の返答の遅れでキーの順が入れ替わった（ibus/ibus #2480、1.5.28-2 で修正）。
- **Source**: https://git.almalinux.org/rpms/ibus-hangul/raw/commit/1385ab17c079172652c76a96610b4321b09534e6/ibus-hangul-fixes-order-problem.patch、https://bugs.launchpad.net/bugs/2009700、https://bugzilla.redhat.com/show_bug.cgi?id=2336515
- **Confidence**: medium
- **Why it matters here**: SandS の単打では確定が無いので順の問題は小さいが、押しで来る転送（今の handled=false の道）を ForwardKeyEvent に寄せるかどうかの判断材料になる。少なくとも SandS の転送は CommitText とビューの後、返答（TRUE）の前に送ると決めておけば、ハーネスの記録の順で縛れる。

## Finding: キーの離しが届かない不具合は古い ibus の X11・XWayland の道にあり、GTK・Qt・gnome-shell のクライアントは離しを送る

- **Claim**: GTK の IM モジュール（離しにも `IBUS_RELEASE_MASK` を付けて `ProcessKeyEvent`）、Qt のプラグイン（`ibusState |= IBUS_RELEASE_MASK`）、gnome-shell（`KEY_RELEASE` で `RELEASE_MASK`）は離しをエンジンへ渡す。ibus 1.5.28 では X11・XWayland のアプリでキーが離されたと見なされない不具合（#2480、Wine のゲームなど）があり、1.5.28-2 で直った。
- **Source**: https://raw.githubusercontent.com/ibus/ibus/main/client/gtk2/ibusimcontext.c（530〜541行）、https://raw.githubusercontent.com/qt/qtbase/dev/src/plugins/platforminputcontexts/ibus/qibusplatforminputcontext.cpp（`filterEvent` の 433〜435行）、https://gitlab.gnome.org/GNOME/gnome-shell/-/raw/main/js/misc/inputMethod.js（407〜416行）、https://bugs.archlinux.org/task/77998、https://bugs.launchpad.net/bugs/2009700
- **Confidence**: medium
- **Why it matters here**: ROADMAP のリスク「アプリによっては離しが渡らず SandS が働かない」は、今の ibus と GTK・Qt・GNOME の Wayland では起きにくく、XIM のアプリと古い ibus に寄る。手確認（SC4）は GNOME の Wayland のテキストエディタなので、この道で確かめれば足り、XIM は手順書の注記に回せる。

## Finding: ForwardKeyEvent を実装していない・壊れているクライアントの前例がある

- **Claim**: 古い Qt5 の IBus のプラグインは `ForwardKeyEvent` を受け取れず、ibus-typing-booster の空白が入らなかった（Red Hat 1368757、2017年に修正）。ibus-typing-booster は今も「forward_key_event を避ける」設定を持ち、その説明に「古い Qt5・Qt4・古い Wayland で要ったが、XIM では問題を起こす」とある。
- **Source**: https://bugzilla.redhat.com/show_bug.cgi?id=1368757、https://raw.githubusercontent.com/mike-fabian/ibus-typing-booster/main/po/ja.po（792〜832行の翻訳者向けの注記）
- **Confidence**: medium
- **Why it matters here**: INTENT はキーとして送り返すことに決めている（2026-12-20）。古いクライアントでは Space の単打が無くなる危険が残るので、手順書の注記か、使い方の文書の既知の制限に書く材料になる。

## Finding: 隔離したハーネスで通知を観測する形は e2e の偽サーバーを写せば足り、環境の変数を足す必要はない

- **Claim**: `e2e/test_dict_error_notification.py` の `FakeNotificationDaemon` は、jeepney でバスにつなぎ `RequestName("org.freedesktop.Notifications")` が `(1,)` であることを確かめ、別スレッドで `receive(timeout=0.2)` を回して `GetCapabilities`・`Notify`・`CloseNotification`・`Introspect` に答え、`Notify` の本文を記録して `threading.Condition` で待つ。e2e-ibus ではこれをテストの pytest のプロセスから `IsolatedIBus.bus_address`（ibus-daemon に渡した `DBUS_SESSION_BUS_ADDRESS` と同じ自前のバス）へつなげば、ibus-daemon・エンジンの環境（`_ALLOWED_ENV`）を変えずに済む。テストごとに自前の dbus-daemon なので、xdist で並列にしても名前の取り合いは起きない。
- **Source**: `e2e/test_dict_error_notification.py`（1〜140行、175〜190行の fixture の注記）、`e2e-ibus/conftest.py`（`start_isolated_ibus`、`_DBUS_CONF_TEMPLATE` の `<allow own="*"/>`、`_ALLOWED_ENV`、モジュールの doc「既存の e2e/ のモジュールは import しない」）
- **Confidence**: high
- **Why it matters here**: SC3・E8・E9 の観測の手段がそのまま使える。足すべきは (1) `SetGlobalEngine` より前に偽サーバーを立てる口、(2) E9 用に「名前は取るが返事をしない」偽サーバーの形（応えないサーバーでも打鍵の返答がすぐ来ることを確かめる。servicedir を使わずに時間切れの道を作れる唯一の手）、(3) エンジンが `call_noreply` で送るなら偽サーバーは返事を返しても害がないこと（dbus-daemon が予期しない返答を捨てる）を前提に、Notify の件数だけを数えること。

## Assigned questions — answers

- エラーの通知の手段（`org.freedesktop.Notifications` をエンジンからどう送るか、セッションバスへの接続、サーバーが無いときの時間切れ）（ROADMAP の問い） → 落とし穴の側から: サーバーが無いバスでは dbus-daemon が ServiceUnknown（auto-start 有り）か NameHasNoOwner（NO_AUTO_START）をすぐ返すので待ちは起きない（dbus の dispatch.c）。待ちが起きるのは、起動できる `.service` があって起動が遅いとき（既定25秒、config-parser.c）と、名前を持つサーバーが返事をしないとき（dbus-daemon の reply_timeout は既定で無し、zbus 5.19 の method_timeout も既定で無し）。エンジンの `spawn = false` のメソッドや `main` の IBus 接続の前でそれを await すると、打鍵が止まる（ibus-daemon は ProcessKeyEvent を25秒、エンジンの起動を15秒待つ）。通知はメソッドの外のタスクか `call_noreply` で送り、ハーネスでは「黙る偽サーバー」で E9 を縛る。辞書の失敗は IBus の接続の前に分かり今は捨てられる標準エラーにしか出ないので、状態を通知と最初の打鍵の補助の文字へ運ぶ経路が要る。ユーザー辞書のロック（fcitx5 版と同時）は sled の flock で、libsekka が1秒待って失敗し、再起動まで開き直さない。知らせの「1回」の状態は、大域のエンジンでもエンジンのオブジェクトが作り直されうるので、プロセスに置くかエンジンに置くかを決める必要がある。セッションバスの探し方は zbus では DBUS_SESSION_BUS_ADDRESS → XDG_RUNTIME_DIR/bus → /run/user/UID/bus で、ハーネスで「バスが無い」を作るときは実のバスへ落ちないよう隔離先の存在しないソケットを指す。
- `ForwardKeyEvent` の引数（keyval・keycode・state）と、ibus-daemon・クライアントでの届き方。隔離したハーネスでそれを観測する方法 → 落とし穴の側から: ibus-daemon は `(uuu)` をそのままクライアントへ送る（フォーカス・能力で絞らない）が、同期モードの GTK には PostProcessKeyEvent の列で返答の後に渡す（inputcontext.c）。GTK3・GTK4 は state に IBUS_FORWARD_MASK（`1<<25`）か HANDLED が無いと送り返したキーを再び ProcessKeyEvent にし、libsekka はそのビットを捨てるので、SandS の Space が往復しうる（ibusimcontext.c、key_map.rs）。XIM は keyval を使わず keycode だけ、Wayland（gnome-shell・mutter）も keycode+8 をハードウェアの keycode として使うので、keycode は 0 でなく受け取った値（Space は 57）にする（x11/main.c、inputMethod.js、clutter-input-method.c）。SandS の単打では送り返しの後に元の離しを TRUE で食べないと離しが2つ届く。離しが届かない不具合は ibus 1.5.28 の X11 の道（#2480、1.5.28-2 で修正）に限られ、GTK・Qt・gnome-shell は離しを送る。古い Qt5 は ForwardKeyEvent を受けなかった前例がある。観測は、jeepney のハーネスがプロパティ EffectivePostProcessKeyEvent を設定しないので ForwardKeyEvent が返答より前のふつうのシグナルとして届き、今のシグナルのフィルタと `_move_signals` に分岐を1つ足せば、keyval・keycode・state（RELEASE と FORWARD のビット）と CommitText との順を同じ記録で縛れる。往復・同期モード・Wayland での届き方はハーネスでは起きないので手確認が受け持つ。

## Dead ends

- gnome-shell の issue #531（forward-key-event の無限の往復）と mutter の inputMethod.js の GitLab の HTML ページ — WebFetch が 406 を返した。生のソース（`/-/raw/`）を curl で取って代わりに読んだ。issue の本文は検索結果の要約だけ。
- openSUSE の `ibus-fix-key-release.patch` — 403 で開けなかった。同じ不具合（#2480）は Launchpad と Arch の記録で確かめた。
- dbus-daemon の man ページに `service_start_timeout`・`reply_timeout` の既定値は書かれていない — config-parser.c で確かめた。
- docs.rs の zbus の Builder のページは zbus 6.8.0 で、method_timeout の既定値の記載が無い — ローカルの cargo registry の zbus 5.19.0（ibus-sekka の lock の版）のソースで確かめた。
- GNOME の仮想環境で ibus-daemon（systemd のユーザーのサービス）がどの `DBUS_SESSION_BUS_ADDRESS` を受け継ぐか — 確かな出典を見つけられなかった。zbus の XDG_RUNTIME_DIR/bus への後退があるので通常は届く見込みだが、手確認（SC4 の通知の行）で確かめる。
- 偽サーバーを使わずに「起動できる `.service` が固まる」道をハーネスで作る方法 — servicedir を書くことが憲章とハーネスの門番で禁じられているので作れない。「名前を取って黙るサーバー」で代える。
