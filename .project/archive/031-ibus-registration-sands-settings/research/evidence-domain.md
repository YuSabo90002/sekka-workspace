# Evidence — domain

<!-- Written by one researcher role. Consumed by the decider. -->

Dimension: domain
Questions assigned: エラーの通知の手段（`org.freedesktop.Notifications` をエンジンからどう送るか、セッションバスへの接続、サーバーが無いときの時間切れ）（ROADMAP の問い）; `ForwardKeyEvent` の引数（keyval・keycode・state）と、ibus-daemon・クライアントでの届き方。隔離したハーネスでそれを観測する方法; 登録中の表示（語のプリエディットの区切りの下線とカーソル、候補の上の1行）を IBusText の属性でどう作るか。登録中の候補表

## Finding: Notify の形は `susssasa{sv}i` で、宛先は session bus の `org.freedesktop.Notifications` の `/org/freedesktop/Notifications`

- **Claim**: 仕様の Notify は `UINT32 Notify(STRING app_name, UINT32 replaces_id, STRING app_icon, STRING summary, STRING body, as actions, a{sv} hints, INT32 expire_timeout)` で、サーバーは session bus の名前 `org.freedesktop.Notifications` を取り、オブジェクト `/org/freedesktop/Notifications` に同名のインターフェースを実装する。`replaces_id` が 0 なら新しい通知で、戻り値は 0 より大きい ID。0 以外なら、その ID の通知をちらつかずに置き換え、同じ ID を返す。`expire_timeout` はミリ秒で、-1 はサーバーの設定に任せ、0 は消えない。`app_name`・`app_icon`・`body` は空でもよく、`actions` と `hints` も空でよい。summary は UTF-8 で、40 文字ほどまでが目安。
- **Source**: https://specifications.freedesktop.org/notification-spec/latest/protocol.html （9.1.2 Notify）、https://specifications.freedesktop.org/notification-spec/latest/basic-design.html （2 Basic Design）
- **Confidence**: high
- **Why it matters here**: SC3 の「`org.freedesktop.Notifications` の通知が1回送られる」の送り方そのもの。E2E の偽のサーバー（`e2e/test_dict_error_notification.py` を写す）は、この名前・パス・引数の形で Notify を受けて記録すればよい。同じ知らせを状態が変わるまで1回にする（E8）には、送るのを1回にする側の作りで足り、`replaces_id` は要らない（使うなら前の戻り値を持っておく）。

## Finding: クライアントは通知のサーバーがあると思ってはならない（仕様の明文）

- **Claim**: 仕様の Basic Design は、サーバーはバスによって自動で起動されてもよいが必須ではなく、「notification server clients must not assume that it is available」と書く。ヒントは両側とも支えなくてよく、知らないヒントは無視する。
- **Source**: https://specifications.freedesktop.org/notification-spec/latest/basic-design.html 、https://specifications.freedesktop.org/notification-spec/latest/hints.html
- **Confidence**: high
- **Why it matters here**: E9（サーバーが無い・応えないときも打鍵を止めず、候補の上の1行の知らせは出る）と、INTENT の「通知の代わり」の裁定を仕様が裏付ける。Notify の呼び出しは打鍵の処理と切り離し（待たない、または短い時間切れ）、失敗を無視して進める作りが要る。時間切れの値は仕様に無い（stack・pitfalls の範囲）。

## Finding: urgency は hints の `"urgency"`（BYTE、0 Low・1 Normal・2 Critical）で、Critical は自動では消えない

- **Claim**: 緊急度は hints の `"urgency"` に BYTE で入れ、0 が Low、1 が Normal、2 が Critical。Critical は自動で消えず利用者が閉じるまで残るべきとされる。ほかの標準のヒントに `"desktop-entry"`（STRING、.desktop の名前の前半）・`"transient"`（BOOLEAN）・`"category"` がある。hints の値は必ず variant に包む。
- **Source**: https://specifications.freedesktop.org/notification-spec/latest/urgency-levels.html 、https://specifications.freedesktop.org/notification-spec/latest/hints.html
- **Confidence**: high
- **Why it matters here**: 辞書を開けない知らせ（SC3）は Normal（1）か Critical（2）のどちらかを decide で選ぶ。Critical にすると消えずに残り、E8 の「1回だけ」が画面に残り続ける形になる。値を入れるなら zbus では `Value::U8` で、偽のサーバーの検査もバイトとして比べる。

## Finding: IBus のエンジンの API に通知の手段は無い。1.5.33 の `SendMessage` は ibus-ui-gtk3 のパネルにしか届かず、GNOME Shell は扱わない

- **Claim**: IBus 1.5.33 で Engine に `SendMessage(v message)` シグナル（`IBusMessage`、Stability: Unstable）が足され、ibus-daemon の engineproxy・inputcontext を経てパネルに届く。ibus 本体のパネル `ui/gtk3/panel.vala` は `send_message_received` で MessageDialog を出すが、GNOME Shell の `js/misc/inputMethod.js`・`js/ui/ibusCandidatePopup.js`・`js/misc/ibusManager.js` にはメッセージを扱うコードが無い。最新の ibus のタグは 1.5.35、nixpkgs の ibus は 1.5.34。
- **Source**: https://github.com/ibus/ibus/blob/main/src/ibusengine.c （`<signal name='SendMessage'>`、Since 1.5.33）、https://github.com/ibus/ibus/blob/main/src/ibusmessage.h 、https://github.com/ibus/ibus/blob/main/bus/engineproxy.c （`send-message`）、https://github.com/ibus/ibus/blob/main/ui/gtk3/panel.vala （`set_message_general`）、https://gitlab.gnome.org/GNOME/gnome-shell/-/raw/main/js/ui/ibusCandidatePopup.js 、`git ls-remote --tags https://github.com/ibus/ibus`、`nix eval nixpkgs#ibus.version`
- **Confidence**: high
- **Why it matters here**: SC4 の手確認は GNOME の仮想環境なので、`SendMessage` では知らせが見えない。SC3・SC6 の「通知の手段」は IBus の外の `org.freedesktop.Notifications`（session bus）で、IBus の中の代わりは候補の上の1行（`UpdateAuxiliaryText`）とする INTENT の裁定が、IBus の側から見ても唯一の確かな道であることを示す。

## Finding: ibus-daemon はエンジンを自分の環境のまま起こし、verbose でなければ標準出力・標準エラーを /dev/null に捨てる

- **Claim**: `bus/component.c` はエンジンを `g_spawn_async(NULL, argv, NULL /* envp */, flags, …)` で起こすので、エンジンは ibus-daemon の環境（`DBUS_SESSION_BUS_ADDRESS` を含む）を受け継ぐ。`verbose` でないときは `G_SPAWN_STDOUT_TO_DEV_NULL | G_SPAWN_STDERR_TO_DEV_NULL` を付ける。
- **Source**: https://github.com/ibus/ibus/blob/main/bus/component.c （369〜375 行付近）
- **Confidence**: high
- **Why it matters here**: 今の `eprintln!` の知らせが誰にも見えない理由（INTENT の Problem）の一次の根拠。エンジンは受け継いだ `DBUS_SESSION_BUS_ADDRESS` で session bus に2つ目の接続を開けば通知を送れる。隔離したハーネスでは、ibus-daemon に渡す自前の dbus-daemon のアドレスがそのままエンジンの session bus になるので、偽の通知のサーバーをそのバスに置けば観測できる（E9 のサーバー無しは、何も置かないだけで作れる）。

## Finding: `ForwardKeyEvent` は Engine のシグナル `(uuu)`＝keyval・keycode・state で、離しは state の `IBUS_RELEASE_MASK`（1<<30）

- **Claim**: `org.freedesktop.IBus.Engine` の `ForwardKeyEvent` は引数 `keyval u`・`keycode u`・`state u` のシグナルで、`ibus_engine_forward_key_event` は `g_variant_new("(uuu)", keyval, keycode, state)` をそのまま出す。押しと離しの区別は state のビットで、`IBUS_RELEASE_MASK = 1 << 30`。ほかに `IBUS_SHIFT_MASK = 1<<0`、`IBUS_FORWARD_MASK = 1<<25`（`IBUS_IGNORED_MASK` は同じ値）、`IBUS_HANDLED_MASK = 1<<24`。keycode は ProcessKeyEvent で受けたものと同じ系（X の keycode から 8 を引いた evdev の番号）で、クライアントは 8 を足して使う。
- **Source**: https://github.com/ibus/ibus/blob/main/src/ibusengine.c （299〜303 行の XML、2121〜2131 行）、https://github.com/ibus/ibus/blob/main/src/ibustypes.h （70〜97 行）、https://github.com/ibus/ibus/blob/main/client/gtk2/ibusimcontext.c （`_create_gdk_event` の `hardware_keycode = keycode + 8`）
- **Confidence**: high
- **Why it matters here**: SC1・E1 の「Space の押しと離しがちょうど1回ずつ送られる」は、`ForwardKeyEvent(0x20 /* space */, keycode, 0)` と `ForwardKeyEvent(0x20, keycode, IBUS_RELEASE_MASK)` の2つのシグナルになる。keycode は SandS の Space の離しで受けた keycode（evdev の Space は 57）を使うのが筋で、0 を渡すと下の GNOME Shell の経路で 8 になってしまう。E2E は state の 1<<30 の有無で押しと離しを数えればよい。

## Finding: ibus-daemon は Engine の `ForwardKeyEvent` を InputContext の同名のシグナルとしてクライアントへ出す。同期の取り込み（PostProcessKeyEvent）を有効にしたクライアントには、シグナルでなく後で読むキューに入れる

- **Claim**: `bus/engineproxy.c` は Engine の `ForwardKeyEvent` を `forward-key-event` の GLib シグナルにし、`bus/inputcontext.c` の `_engine_forward_key_event_cb` が `bus_input_context_make_post_process_key_event` を試し、偽なら InputContext（`org.freedesktop.IBus.InputContext`）の `ForwardKeyEvent (uuu)` シグナルを出す。クライアントが `EffectivePostProcessKeyEvent` を真にしていて ProcessKeyEvent の処理中なら、`'f'` の項目（`"keyval,keycode,state"` の文字列）としてキューに積まれ、クライアントは `PostProcessKeyEvent` プロパティ `(a(yv))` で後から読む。
- **Source**: https://github.com/ibus/ibus/blob/main/bus/engineproxy.c （634〜646 行）、https://github.com/ibus/ibus/blob/main/bus/inputcontext.c （326〜330 行の XML、1085 行、1624〜1660 行、1840〜1900 行、2634〜2657 行）
- **Confidence**: high
- **Why it matters here**: 隔離したハーネスの観測の方法（E1・E2）。今のハーネス（`e2e-ibus/ibus_helpers.py`）は InputContext の側から ProcessKeyEvent を呼び、シグナルを `MatchRule(type="signal")` で集めていて、`EffectivePostProcessKeyEvent` は設定していないので、`ForwardKeyEvent` は InputContext のシグナルとして届く。`_move_signals` にこのシグナルの記録を足せば数えられる。ハーネスが同期の取り込みを有効にすると観測の形が変わるので、有効にしないこと。

## Finding: クライアントの側（libibus・GTK・Qt・GNOME Shell）は届いた `ForwardKeyEvent` をキーのイベントとしてアプリに渡し、IBus へは戻さない

- **Claim**: libibus の `IBusInputContext` は InputContext の `ForwardKeyEvent` を受けると state に `IBUS_FORWARD_MASK` を足して `forward-key-event` を出し、コメントのとおり process_key_event はこのビットの付いたキーを再び IBus に送らない。GTK の im module は GTK3 では `gdk_event_put` で GdkEventKey を作り（離しは `IBUS_RELEASE_MASK` で `GDK_KEY_RELEASE`）、GTK4 では `gtk_im_context_filter_key` に押し・離しと keycode+8 を渡す。keycode が 0 のときは keymap から引き直す。`filter_keypress` は `IBUS_IGNORED_MASK` の付いたキーを IBus に送らずアプリへ渡す。GTK4 の im module は既定で同期の取り込み（`_use_sync_mode = 1`）だが、取り込んだ `'f'` も同じ `forward-key-event` になる。Qt の `QIBusPlatformInputContext::forwardKeyEvent` は `IBUS_RELEASE_MASK` で KeyPress と KeyRelease を分け、keycode に 8 を足して QKeyEvent を作る。GNOME Shell（Wayland と X11 のセッションでの IBus の経路）の `_onForwardKeyEvent` は `RELEASE_MASK` で押しと離しを分け、`this.forward_key(keyval, keycode + 8, state & MODIFIER_MASK, time, press)` で Clutter の入力メソッドに渡す。
- **Source**: https://github.com/ibus/ibus/blob/main/src/ibusinputcontext.c （793〜809 行）、https://github.com/ibus/ibus/blob/main/client/gtk2/ibusimcontext.c （1232〜1244 行、2096〜2148 行、126・132 行、2358 行）、https://raw.githubusercontent.com/qt/qtbase/dev/src/plugins/platforminputcontexts/ibus/qibusplatforminputcontext.cpp （342〜372 行）、https://gitlab.gnome.org/GNOME/gnome-shell/-/raw/main/js/misc/inputMethod.js （91 行、252〜260 行）
- **Confidence**: high
- **Why it matters here**: INTENT の SandS の裁定「キーとして送り返す」が、主なクライアントのどれでも本物のキーとしてアプリに届くことの根拠（SC1・SC4）。GNOME Shell は keycode に無条件に 8 を足すので、keycode に 0 を入れてはならない（受けた Space の keycode を使う）。各アプリでの実際の挙動（端末で空白になるか）は手確認（E11）で確かめる範囲で、ソースからは経路までしか言えない。

## Finding: `UpdatePreeditText` は `(vubu)`＝IBusText・cursor_pos・visible・mode で、cursor_pos と属性の範囲は文字（コードポイント）単位

- **Claim**: Engine の `UpdatePreeditText` は `text v`・`cursor_pos u`・`visible b`・`mode u` で、mode は `IBUS_ENGINE_PREEDIT_CLEAR = 0`・`IBUS_ENGINE_PREEDIT_COMMIT = 1`（フォーカスを失ったときに消すか確定するか）。GTK の im module は cursor_pos をそのまま `gtk_im_context_get_preedit_string` のカーソル（文字の位置）に使い、属性の start・end は `g_utf8_offset_to_pointer` で文字の位置からバイトに直す。`UpdateAuxiliaryText` は `text v`・`visible b`。
- **Source**: https://github.com/ibus/ibus/blob/main/src/ibusengine.c （279〜288 行）、https://github.com/ibus/ibus/blob/main/src/ibustypes.h （132〜140 行）、https://github.com/ibus/ibus/blob/main/client/gtk2/ibusimcontext.c （2196〜2231 行）
- **Confidence**: high
- **Why it matters here**: 登録中のプリエディット（組み立て中の語、カーソル付き、SC1）は、今の `Preedit::from_sekka`・`cursor_chars`（libsekka のバイトのオフセットを文字数に直す）がそのまま使える。区切りの下線の範囲も、libsekka の `get_registration_segment_start`（バイトのはず、要確認）を同じ関数で文字数に直してから属性の start に入れる。フォーカスの移動で何も出さずに終わる（E4）は mode を CLEAR（0）のままにすることに対応する。

## Finding: IBusAttribute は `(sa{sv}uuuu)`＝type・value・start・end。下線は type 1（UNDERLINE）と value 1（SINGLE）、前景・背景の色は type 2・3、1.5.33 から type 4（HINT）

- **Claim**: `IBusAttrType` は `UNDERLINE = 1`・`FOREGROUND = 2`・`BACKGROUND = 3`・`HINT = 4`（Since 1.5.33）。`IBusAttrUnderline` は `NONE 0`・`SINGLE 1`・`DOUBLE 2`・`LOW 3`・`ERROR 4`。`IBusAttrPreedit`（HINT の値、Since 1.5.29）は `DEFAULT 0`・`WHOLE 1`・`SELECTION 2`・`PREDICTION 3`・`PREFIX 4`・`SUFFIX 5`・`ERROR_SPELLING 6`・`ERROR_COMPOSE 7`。ヘッダーの説明では WHOLE は「打った文字列全体に下線（日本語など）」、SELECTION は「全体の中で今変えている区切り（Hangul、日本語）」。シリアライズは type・value・start_index・end_index の4つの u。1.5.33 で `ibus_attr_underline_new` などは非推奨になり `ibus_attr_hint_new` に置き換えるよう案内されているが、型 1〜3 は引き続き受け付ける。
- **Source**: https://github.com/ibus/ibus/blob/main/src/ibusattribute.h （64〜153 行、254〜316 行）、https://github.com/ibus/ibus/blob/main/src/ibusattribute.c （`ibus_attribute_serialize` の 64〜67 行）
- **Confidence**: high
- **Why it matters here**: 登録中の「今打っている区切りに下線」（SC1）は、今の `ibus_text.rs::underline_attribute(start, end)` を区切りの範囲で呼べば作れる（新しい型は要らない）。HINT（type 4）で `SELECTION` を送る形もあるが、ibus 1.5.33 より前の ibus では受け付けない型で、nixpkgs は 1.5.34 なので使えはするものの、下線（type 1）のほうが古い ibus にも通る。

## Finding: 表示の形式はクライアントが選び、ibus は属性を変換する。GNOME Shell は HINT の形式を求め、下線は WHOLE、背景色は変換されずに捨てられる

- **Claim**: libibus の InputContext は既定で RGBA の形式（`IBUS_PREEDIT_FORMAT_RGBA`）で、クライアントが `set_preedit_format(HINT)` を選ぶと `ibus_attr_list_copy_format_to_hint` で属性を変える。この関数は UNDERLINE を一律に HINT の WHOLE に、FOREGROUND を色から引いた HINT に変えるが、BACKGROUND の case には break が無く、下の HINT の case に落ちて元の type（3）と値のまま残る。逆に RGBA の形式では HINT の WHOLE を SINGLE の下線に、SELECTION を前景・背景の色の対に変える。GNOME Shell の `inputMethod.js` は `set_preedit_format(IBus.PreeditFormat.HINT)` を選び、`_translatePreeditAttributes` で HINT 以外の属性を「Ignore all explicit style attributes」として捨て、HINT を `Clutter.PreeditAttribute` にして `set_preedit_text_with_attrs` に渡す。Wayland の text-input-v3 の版 2 は `preedit_hint` イベント（whole 1・selection 2 …、範囲はバイト）を持つ。
- **Source**: https://github.com/ibus/ibus/blob/main/src/ibusinputcontext.c （525 行、550〜600 行）、https://github.com/ibus/ibus/blob/main/src/ibusattrlist.c （`ibus_attr_list_copy_format_to_hint` の 433〜487 行、`_hint_to_rgba` の 280〜330 行）、https://gitlab.gnome.org/GNOME/gnome-shell/-/raw/main/js/misc/inputMethod.js （84〜85 行、121〜170 行、200〜229 行）、https://gitlab.freedesktop.org/wayland/wayland-protocols/-/raw/main/unstable/text-input/text-input-unstable-v3.xml （`preedit_hint`）
- **Confidence**: high
- **Why it matters here**: SC1・SC4 の「登録中の下線が見える」の届き方。区切りの範囲だけに下線（type 1）を付ければ、X11 の GTK・Qt では区切りだけに下線、GNOME Shell の経路では区切りの範囲だけが WHOLE（ふつう下線）になり、どちらでも区切りが見分けられる。語全体に下線を付けて区切りを背景色で示す形にすると、GNOME Shell は背景色を捨てる（変換の break 抜けで HINT にならず、HINT 以外は無視）ので、区切りが見えなくなる。全体の WHOLE と区切りの SELECTION を重ねたいなら HINT（type 4）を直接送る必要があるが、それはアプリ側（text-input-v3 版 2 の preedit_hint を描くか）次第で、手確認でしか確かめられない。

## Finding: 候補の上の1行（補助の文字）は、GNOME Shell のパネルでは属性なしの素の文字として出る

- **Claim**: GNOME Shell の `ibusCandidatePopup.js` は `update-auxiliary-text` で `this._auxText.text = text.get_text()` と文字だけを入れ、属性は読まない（属性を読むのはパネルのプリエディットで、BACKGROUND を選択範囲として使うだけ）。aux text・プリエディット・候補表を1つの箱に縦に並べる。
- **Source**: https://gitlab.gnome.org/GNOME/gnome-shell/-/raw/main/js/ui/ibusCandidatePopup.js （175〜179 行、249〜272 行、350〜354 行）
- **Confidence**: high
- **Why it matters here**: 「読み 登録 」のプロンプト（SC1・E3）と失敗の短い知らせ（SC3）は、`UpdateAuxiliaryText` の IBusText に属性を付けずに文字だけで送ればよい。そこに下線などを付けても GNOME では見えない。登録中の候補表（変換中に出る候補）は、同じ箱の aux の下に `UpdateLookupTable` で今までどおり出るので、登録中も aux と候補表を同時に送る作りでよい（fcitx5 版の auxUp と候補の並びに対応）。ibus 本体の ibus-ui-gtk3 のパネルが aux の属性を描くかは確かめていない。

## Assigned questions — answers

- エラーの通知の手段（`org.freedesktop.Notifications` をエンジンからどう送るか、セッションバスへの接続、サーバーが無いときの時間切れ）（ROADMAP の問い） → エンジンは ibus-daemon から受け継いだ `DBUS_SESSION_BUS_ADDRESS`（`bus/component.c` は envp を NULL で起こす）で session bus に2つ目の接続を開き、`org.freedesktop.Notifications` の `/org/freedesktop/Notifications` に `Notify(susssasa{sv}i)` を送る（app_name、replaces_id 0、app_icon、summary、body、actions 空、hints は `"urgency"` の BYTE など、expire_timeout は -1 でサーバー任せ）。仕様は「クライアントはサーバーがあると思ってはならない」と明言するので、呼び出しは打鍵の処理から切り離し、失敗は無視して候補の上の1行の知らせで補う（E9）。IBus 自体に通知の手段は無く、1.5.33 の `SendMessage` は ibus-ui-gtk3 のパネルにしか届かず GNOME Shell は扱わない。時間切れの具体の値は仕様に無い（no reliable source found。stack・pitfalls の範囲）。
- `ForwardKeyEvent` の引数（keyval・keycode・state）と、ibus-daemon・クライアントでの届き方。隔離したハーネスでそれを観測する方法 → Engine のシグナル `ForwardKeyEvent(uuu)`。離しは state の `IBUS_RELEASE_MASK`（1<<30）、keycode は evdev の番号（クライアントが +8）。SandS の Space の単打は `(0x20, 受けた keycode, 0)` と `(0x20, 受けた keycode, 1<<30)` の2回。ibus-daemon は InputContext の同名のシグナルとしてクライアントへ出し、クライアントが `EffectivePostProcessKeyEvent` を有効にしていればキュー（`PostProcessKeyEvent`）に入れる。libibus は `IBUS_FORWARD_MASK` を足してアプリへキーとして渡し、IBus へは戻さない（GTK3 は gdk_event_put、GTK4 は filter_key、Qt は QKeyEvent、GNOME Shell は Clutter の forward_key で keycode+8）。隔離したハーネスは同期の取り込みを有効にしていないので、InputContext のシグナル `ForwardKeyEvent` を `_move_signals` で記録すれば、押しと離しを state の 1<<30 で数えられる。
- 登録中の表示（語のプリエディットの区切りの下線とカーソル、候補の上の1行）を IBusText の属性でどう作るか。登録中の候補表 → プリエディットは `UpdatePreeditText(vubu)` に組み立て中の語を入れ、cursor_pos は文字単位（今の `cursor_chars` を使う）、mode は CLEAR（0）。区切りの下線は IBusAttribute `(sa{sv}uuuu)` の type 1（UNDERLINE）・value 1（SINGLE）を区切りの範囲（文字単位）だけに付ける。GNOME Shell は HINT 形式に変えて HINT 以外を捨て、下線は WHOLE になるので区切りだけが見える。背景色で区切りを示すと GNOME では消える（`copy_format_to_hint` の BACKGROUND の break 抜け）。HINT（type 4、1.5.33〜）で SELECTION を送る形もあるが古い ibus では使えない。候補の上の1行のプロンプト「読み 登録 」は `UpdateAuxiliaryText(vb)` に属性なしで送る（GNOME は文字だけを出す）。登録中の候補表は同じパネルの aux の下に `UpdateLookupTable` で今までどおり出る。

## Dead ends

- `client/gtk3/ibusimcontext.c` — 中身は `../gtk2/ibusimcontext.c` へのシンボリックリンクで、本体は gtk2 の側（GTK3・GTK4 を `GTK_CHECK_VERSION` で分ける）。
- IBus の中の通知の手段（`SendMessage`・`IBusMessage`）— 1.5.33 からあるが Unstable で、受けるのは ibus-ui-gtk3 のパネルだけ。GNOME Shell の js に扱いが無く、SC4 の GNOME の環境では見えない。
- 通知のサーバーが無いときの時間切れの値 — 仕様にもエンジンの側の ibus のソースにも決まった値は無い。zbus の呼び出しの時間切れとして stack・pitfalls で決める。
- ibus-ui-gtk3 のパネルが aux text の属性を描くか — `panel.vala` の候補の箱の描き方までは追っていない。GNOME Shell が既定の環境（SC4）では効かないので、属性を付けない前提なら要らない。
