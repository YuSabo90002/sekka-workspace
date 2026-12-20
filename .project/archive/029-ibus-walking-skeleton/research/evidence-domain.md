# Evidence — domain

<!-- Written by one researcher role. Consumed by the decider. -->

Dimension: domain
Questions assigned: IBus の keyval・state を libsekka のキーに直す処理の置き場所（libsekka に関数を足すか）

取得した一次資料（すべて `/tmp/gsd-m029-research/domain/src/` に保存して読んだ）:
ibus 1.5.33 のタグの `src/ibustypes.h`・`src/ibusengine.h`・`src/ibusengine.c`・`src/ibusinputcontext.h`・
`src/ibusinputcontext.c`・`bus/inputcontext.c`・`client/gtk2/ibusimcontext.c`（`https://raw.githubusercontent.com/ibus/ibus/1.5.33/...`）、
fcitx5 master の `src/lib/fcitx-utils/key.cpp`・`src/lib/fcitx-utils/keysym.h`・`src/frontend/ibusfrontend/ibusfrontend.cpp`、
GTK4 main の `gdk/gdkenums.h`・GTK 3.24 の `gdk/gdktypes.h`、libxkbcommon master の `include/xkbcommon/xkbcommon.h`。

## Finding: IBus の state のビットは fcitx5 の KeyState と同じ配置で、違いは離しのビットだけ

- **Claim**: `IBusModifierType` は SHIFT 1<<0・LOCK 1<<1・CONTROL 1<<2・MOD1 1<<3・MOD2 1<<4・MOD3 1<<5・MOD4 1<<6・MOD5 1<<7・HANDLED 1<<24・FORWARD(=IGNORED) 1<<25・SUPER 1<<26・HYPER 1<<27・META 1<<28・RELEASE 1<<30 で、fcitx5 の `KeyState`（Shift 1<<0・CapsLock 1<<1・Ctrl 1<<2・Alt 1<<3・NumLock 1<<4・Hyper(Mod3) 1<<5・Super(Mod4) 1<<6・Super2 1<<26「Gtk virtual Super」・Hyper2 1<<27・Meta 1<<28）と同じビット配置である。fcitx5 自身の IBus フロントエンドは IBus の `(keyval, keycode, state)` を `Key(keyval, KeyStates(state & ~releaseMask), keycode + 8)` と `isRelease = state & releaseMask` にそのまま直している。
- **Source**: ibus `src/ibustypes.h`（`typedef enum { IBUS_SHIFT_MASK = 1 << 0, ... IBUS_RELEASE_MASK = 1 << 30, IBUS_MODIFIER_MASK = 0x5f001fff } IBusModifierType;`）、fcitx5 `src/lib/fcitx-utils/keysym.h:22-59`、fcitx5 `src/frontend/ibusfrontend/ibusfrontend.cpp` の `processKeyEvent`（`KeyEvent event(ic, Key(static_cast<KeySym>(keyval), KeyStates(state & (~releaseMask)), keycode + 8), state & releaseMask, 0);`）
- **Confidence**: high
- **Why it matters here**: IBus の keyval・state を fcitx5 の `rawKey()` と同じものとして扱えるので、fcitx5-sekka が `rawKey()`/`normalize()` から作っている (keysym, 修飾, 離し) を、IBus の値から同じ規則で作れる（E3 の「fcitx5 版の `normalize()` 後と同じ」を満たす足場）。

## Finding: keyval は xkb で Shift と CapsLock を当てた後の値で、Ctrl は keyval を変えない

- **Claim**: IBus のクライアント（GTK の IM モジュール）は GDK のキーイベントの `keyval` と修飾の state をそのまま `ProcessKeyEvent` に渡し（離しには `IBUS_RELEASE_MASK` を足す）、keycode は X の keycode から 8 を引いた値を渡す。xkbcommon は「Control の変換は文字列にだけ当て、keysym は変えない」「CapsLock が消費されていなければ keysym を大文字にする」と定める。したがって Ctrl+j は keyval `j`(0x6A)+CONTROL、Ctrl+Shift+j は `J`(0x4A)+SHIFT|CONTROL、CapsLock 中の Ctrl+j は `J`+LOCK|CONTROL、`Kanji` の `K` は `K`+SHIFT で届く。IBus 自身の文書も「shift-"s" は key symbol "S"」と書く。
- **Source**: ibus `client/gtk2/ibusimcontext.c` の `_process_key_event`（`state = event->state; if (event->type == GDK_KEY_RELEASE) state |= IBUS_RELEASE_MASK; keyval = event->keyval;`）と `_process_key_event_sync`/`_async`（`keycode - 8`）、ibus `src/ibusinputcontext.h` の `ibus_input_context_process_key_event_async` の doc、libxkbcommon `include/xkbcommon/xkbcommon.h:1224-1238`（Capitalization transformation / Control transformation）
- **Confidence**: high
- **Why it matters here**: IBus の keyval は fcitx5 の `rawKey().sym()` に当たり、正規化されていない。fcitx5-sekka は Ctrl・Super 付きのキーで `normalize()` 後の大文字の keysym を渡しているので（`fcitx5-sekka/src/sekka.cpp:89-121`）、同じ値を渡すには IBus 側で大文字化（と ISO_Left_Tab→Tab）が要る（E3）。E2E で `ProcessKeyEvent` を直接打つときも、この GTK と同じ keyval・state を合成しないと実機と違う入力を試すことになる。

## Finding: GTK4 のクライアントの Super は 1<<26 だけで届き、libsekka の修飾のマスクはこれを落とす

- **Claim**: GTK4 の `GdkModifierType` には MOD2〜MOD5 が無く、Super は `GDK_SUPER_MASK = 1 << 26` だけで表す。GTK3 は「Meta・Super・Hyper が Mod2〜Mod5 のどれに割り当てられているかを見て、`GDK_SUPER_MASK` などを state に立てる」（MOD4 1<<6 と SUPER 1<<26 の両方になりうる）。ibus の GTK モジュールはこの state をそのまま送る。fcitx5 の `Key::normalize()` は `Super2`（1<<26）を `Super`（1<<6）に畳むが、libsekka の `MOD_MASK` は Shift 0x1・Ctrl 0x4・Alt 0x8・Super 0x40 だけで、`normalize_key` も 1<<26 を捨てる。
- **Source**: GTK main `gdk/gdkenums.h:148-162`、GTK 3.24 `gdk/gdktypes.h:212-266`、fcitx5 `src/lib/fcitx-utils/key.cpp:493-534`（`if (key.states_.test(KeyState::Super2)) { ... key.states_ |= KeyState::Super; }`）、`libsekka/src/key_map.rs:20-30,96-115`
- **Confidence**: high
- **Why it matters here**: IBus の state を下位ビットだけ切り出して libsekka に渡すと、GTK4 のアプリでの Super+英字が修飾なしの英字として libsekka に入り、プリエディットに文字が入る（SC5・N5「使わないキーを黙って食べない」に触れる）。写像のどこかで 1<<26 → 0x40 の畳み込みが要る。

## Finding: libsekka の normalize_key は fcitx5 の normalize と細部が違う

- **Claim**: fcitx5 の `Key::normalize()` は state を Ctrl・Alt・Shift・Super・Mod3(Hyper 1<<5)・Super2 に絞り、Super2 を Super に畳み、Shift だけ＋小文字の英字は小文字のまま Shift を落とす。Shift＋記号などで Shift を落とす対象から space・Return・Tab を除く。libsekka の `normalize_key` は Shift・Ctrl・Alt・Super だけを残し（Hyper・Super2 は落ちる）、Shift だけ＋小文字の英字は大文字にして Shift を落とし、`is_character_keysym`（ASCII `!`-`~`・Latin-1・Unicode keysym・KP の `*`-`9`）のときだけ Shift を落とす。
- **Source**: fcitx5 `src/lib/fcitx-utils/key.cpp:493-534`、`libsekka/src/key_map.rs:83-115`
- **Confidence**: high
- **Why it matters here**: libsekka の `normalize_key` は変換キーの比較のために作ったもので（doc「for comparing conversion trigger keys」）、IBus のキーの写像にそのまま使うと Super2 の扱いなどで fcitx5 版とずれる。写像を libsekka に足すなら、fcitx5-sekka の実際の読み方（Shift は raw、Ctrl・Alt・Super は normalize 後、Alt だけのときは raw の keysym）を規則として持つ別の関数が要る。

## Finding: libsekka は修飾をほぼビット検査で読むが、SandS の判定は `modifiers == 0` で、生の state を渡すと崩れる

- **Claim**: libsekka のキーの処理は修飾を `(modifiers & MOD_CTRL) != 0` などのビット検査で読む箇所が多いが、`handle_key_event` の SandS の分岐は `modifiers == 0` で比べる（`capi.rs:2605`）。IBus の state には NumLock（MOD2 1<<4、多くの環境で常に立つ）・LOCK 1<<1・RELEASE 1<<30・ボタンのビットが入りうるので、4つのビットに絞らずに渡すと SandS の Space の判定が効かなくなる。変換キーの比較は `normalize_key` で MOD_MASK に絞るので影響を受けない。
- **Source**: `libsekka/src/capi.rs:2593-2612`（`handle_key_event`）、`capi.rs:172,291,430-432,606,1366,1381,1421`、`libsekka/src/key_options.rs:253-256`、ibus `src/ibustypes.h`
- **Confidence**: high
- **Why it matters here**: M029 は SandS を範囲外とするが（M031）、写像の関数が修飾を Shift・Ctrl・Alt・Super の4ビットに絞ることを最初から決めておかないと、M031 で SandS が IBus だけ動かない形で壊れる。Windows の写像も「The modifiers are written back with only the four bits above」と絞っている。

## Finding: フロントエンド固有のキーを libsekka の keysym に直す純粋な関数を libsekka に足した前例と、憲章の責務分離

- **Claim**: Windows 版では、仮想キー・スキャンコード・文字・修飾を (keysym, 修飾) に直す規則を libsekka の純粋な Rust 関数 `key_map::keysym_from_windows_key` と C ABI `sekka_keysym_from_windows_key`（OS の API を呼ばず、出力ポインタに書いて 1/0 を返す）として足し、windows-sekka の辞書サーバと設定 exe がこれを呼ぶ。憲章の責務分離の表は「判断（キーの写像の規則・変換キーの判定・Test 段の問い合わせを含む）」を libsekka の担当とし、FFI 規約は「既存の関数の形を変えず、新しい判断は新しい関数として足すだけ」とする。CHARTER の veto は「変換の処理を IBus 側に複製すること」を禁じる。
- **Source**: `libsekka/src/key_map.rs:5-18,203-262`、`libsekka/src/capi.rs:2776-2836`、`windows-sekka/server/src/session.rs:416`、`windows-sekka/settings/src/capture.rs:12,123`、`.specify/memory/constitution.md`（責務分離の表・FFI境界規約）、`.project/CHARTER.md:50`
- **Confidence**: high
- **Why it matters here**: Q3 の判断材料の中心。キーの写像の規則は憲章の文言上 libsekka の担当に入り、`sekka_keysym_from_ibus_key` のような純粋な関数を足す形は既存の前例（Windows）と FFI 規約（足すだけ）に合う。IBus 側に書く場合は、憲章の「キーの写像の規則は libsekka」との整合を decide で説明する必要がある。

## Finding: Rust の ibus-sekka は rlib の `sekka::key_map` を直接呼べるが、Windows 版は C ABI だけを呼ぶと決めている

- **Claim**: libsekka の `lib.rs` は `pub mod key_map;` を公開しているので、rlib でリンクする Rust のクレートは `sekka::key_map::keysym_from_windows_key` のような Rust 関数を `unsafe` なしで呼べる。一方、windows-sekka は辞書サーバが `sekka::capi` の `sekka_*` だけを呼ぶ形を取り（憲章原則 I「libsekka の C ABI（`sekka::capi` の `sekka_*`。辞書サーバはこれだけを呼ぶ）」）、写像も C ABI 経由で呼んでいる。
- **Source**: `libsekka/src/lib.rs:10-22`、`windows-sekka/server/src/session.rs:416`、`.specify/memory/constitution.md` 原則 I（windows-sekka の `unsafe`）
- **Confidence**: medium
- **Why it matters here**: 写像を libsekka に置く場合でも、Rust の公開関数として置くか C ABI まで足すかは、ibus-sekka の言語（Q1）と「C ABI だけを呼ぶ」規約を IBus にも当てるかで変わる。C の ibus-sekka なら C ABI が必須、Rust なら C ABI は fcitx5-sekka の GoogleTest・`capi.rs` の単体テストと同じ三層の検証を得るための選択になる。推論を含むので medium。

## Finding: IBus のプリエディットのカーソルは文字（コードポイント）単位で、libsekka はバイト単位を返す

- **Claim**: fcitx5 の IBus フロントエンドは、fcitx5 の `Text` のバイト単位のカーソルを `utf8::length(preeditString, 0, preedit.cursor())` で文字数に直してから `UpdatePreeditText` に渡す。ibus の GTK モジュールは受け取った `cursor_pos` をそのまま `gtk_im_context_get_preedit_string` の `cursor_pos` として返し、ibus のヘッダもサロゲート文字の `cursor_pos` を「Cursor position in characters」と書く。libsekka の `sekka_context_get_preedit_cursor_pos` は「the cursor position in bytes」を返し、fcitx5-sekka は `preeditText.setCursor(preedit.size())`（バイト）を使う。
- **Source**: fcitx5 `src/frontend/ibusfrontend/ibusfrontend.cpp:468-480`、ibus `client/gtk2/ibusimcontext.c:1510-1540,2283`、ibus `src/ibusengine.h:451`、`libsekka/src/capi.rs:1611-1635`、`fcitx5-sekka/src/sekka.cpp:236-238`
- **Confidence**: high
- **Why it matters here**: E2（`Kanji` + Ctrl-J の後のカーソルは 2、`kanj` の途中は 4）の根拠。バイトをそのまま渡すと 漢字 の後ろが 6 になり、GTK はプリエディットの外を指すカーソルを受け取る。バイト→文字の変換は表示の写しなので ibus-sekka 側の処理でも「判断」には当たらないが、どちらに置くかは決めごと。

## Finding: focus_out・reset・disable で ibus-daemon が先にプリエディットを片付け、確定するかは preedit mode で決まる

- **Claim**: ibus-daemon は FocusOut を受けると、エンジンの `focus_out` を呼ぶ前に自分でプリエディットを消し、モードが `IBUS_ENGINE_PREEDIT_COMMIT` で表示中のときだけその文字を確定する（既定は `IBUS_ENGINE_PREEDIT_CLEAR`）。Reset では、モードが COMMIT のときだけプリエディットを確定してから、エンジンの `reset` を呼ぶ（CLEAR のときはプリエディットに触れずに `reset` を呼ぶ）。エンジンを外す（disable）ときはプリエディットを消して（COMMIT なら確定）、エンジンの `focus_out` と `disable` を続けて呼ぶ。GTK のモジュールは自分の focus_out でクライアント側のプリエディットを消してから FocusOut を、reset（カーソル移動など GTK が呼ぶ）で Reset を送る。
- **Source**: ibus `bus/inputcontext.c` の `_ic_focus_out`（1303〜）・`_ic_reset`（1329〜1347）・`bus_input_context_clear_preedit_text`（1965〜2008）・`bus_input_context_focus_out`（2010〜2040）・`bus_input_context_disable`（2971〜2989）、`src/ibusengine.h:256-281`（`ibus_engine_update_preedit_text_with_mode` の doc）、`client/gtk2/ibusimcontext.c:1451-1503`
- **Confidence**: high
- **Why it matters here**: E6（本当にフォーカスが外れたら何も確定せず消す、`reset` は確定してから消す）を IBus に写す材料。CLEAR モードで出せば、`focus_out` では fcitx5-sekka の `reset(false)` と同じく libsekka の状態を捨てるだけでよく（daemon がプリエディットを消す）、`reset` では fcitx5-sekka の `reset(true)` と同じく `sekka_context_finalize_for_reset` → `ibus_engine_commit_text` → `sekka_context_reset` → 空のプリエディットの更新をエンジンが自分で行う必要がある。COMMIT モードを使うと focus_out でも daemon が確定してしまい E6 と食い違う。disable は focus_out が先に来る。

## Finding: 素通しは `process_key_event` で FALSE を返す形と `forward_key_event` の形があり、forward は IGNORED のビットが無いと IBus に戻る

- **Claim**: エンジンが `process_key_event` で FALSE を返すと、GTK3 の非同期モードではクライアントが元のイベントに `IBUS_IGNORED_MASK` を付けて送り直し、アプリへ渡す（GTK4 は `gtk_im_context_filter_key` で同様）。`ibus_engine_forward_key_event(keyval, keycode, state)` は `ForwardKeyEvent` のシグナルを出し、GTK のモジュールは渡された state のままイベントを作って送り直す。GTK のモジュールの `filter_keypress` は state に `IBUS_HANDLED_MASK` があれば食べ、`IBUS_IGNORED_MASK`（= `IBUS_FORWARD_MASK`、1<<25）があれば IBus に送らない。したがって forward する state に `IBUS_FORWARD_MASK` を付けないと、送り直したキーがもう一度エンジンの `process_key_event` に来る。同期の処理中（`use_post_process_key_event`）は、daemon が CommitText・ForwardKeyEvent などをキューに積み、キーの返事の後に `PostProcessKeyEvent` で順に渡す。
- **Source**: ibus `client/gtk2/ibusimcontext.c:400-447`（`_process_key_event_done`）、`:740-750`・`:1300-1320`（HANDLED/IGNORED の判定）、`:2147-2200`（`_ibus_context_forward_key_event_cb`）、`src/ibusengine.c:2121-2131`、`bus/inputcontext.c:1614-1660,1829-1890,2623-2646`
- **Confidence**: medium
- **Why it matters here**: SC1・E1（漢字 を確定してから Enter をアプリへ）と SC5（使わないキーの素通し）の実装の選択肢。libsekka が「消費して forward を求めた」とき、(a) 確定してから FALSE を返す（Windows 版の「確定を書いた後に pfEaten=FALSE」と同じ形）か、(b) TRUE を返して `IBUS_FORWARD_MASK` 付きで forward するか。確定のシグナルがキーの返事より先にクライアントへ届く順は、同じ DBus 接続の順序と daemon のキューから推論したもので、実機の確認は Q2 の E2E に残る（medium の理由）。

## Finding: 離しも `process_key_event` に来るので、libsekka が離しを 0 で返せば変換は1回

- **Claim**: GTK のモジュールはキーの離しも `IBUS_RELEASE_MASK` を立てて `ProcessKeyEvent` に送る。libsekka の `sekka_context_handle_key` は離し（`is_release` 非0）を `process_key_event` の離しとして扱い、SandS・sticky shift が無効なら 0 を返して何も変えない（fcitx5-sekka のコメント「With SandS and sticky shift both off, libsekka returns 0 for every release and changes nothing」）。
- **Source**: ibus `client/gtk2/ibusimcontext.c` の `_process_key_event`（`state |= IBUS_RELEASE_MASK`）、`libsekka/src/capi.rs:2593-2612`、`fcitx5-sekka/src/sekka.cpp:83-86`
- **Confidence**: high
- **Why it matters here**: E4（押しと離しで変換は1回）は、写像が `IBUS_RELEASE_MASK` を `is_release` に分けて渡し、離しで 0 が返れば FALSE を返すことで満たせる。離しのビットを修飾として渡したり、離しを押しとして渡したりすると2度変換になる。

## Assigned questions — answers

- IBus の keyval・state を libsekka のキーに直す処理の置き場所（libsekka に関数を足すか） → 決定はしない（decide の担当）。材料: (1) IBus の state は fcitx5 の `KeyState` と同じビット配置で、keyval は fcitx5 の `rawKey()` に当たる未正規化の値（ibus `src/ibustypes.h`、fcitx5 `keysym.h`・`ibusfrontend.cpp`、xkbcommon）。fcitx5-sekka と同じ値を作るには、離しのビットの分離、Shift・Ctrl・Alt・Super の4ビットへの絞り込み、1<<26（GTK4 の Super）の 0x40 への畳み込み、Ctrl・Super 付きの英字の大文字化と ISO_Left_Tab→Tab、Alt だけのときの raw の keyval、という規則が要る。(2) 憲章の責務分離は「キーの写像の規則」を libsekka の担当とし、Windows で `key_map::keysym_from_windows_key` と `sekka_keysym_from_windows_key` を足した前例がある（足すだけなので FFI 規約に合う）。(3) 既存の `normalize_key` は変換キーの比較用で、Super2・Hyper・Shift＋小文字の扱いが fcitx5 の `normalize()` と違うので、写像にそのまま使えない。(4) プリエディットのカーソルのバイト→文字の変換（E2）と、focus_out/reset の確定の有無（E6）は表示の写しの層の話で、キーの写像とは別に置き場所を決められる。

## Dead ends

- ibus のリポジトリの GTK 以外のクライアント（GNOME Shell の `js/misc/inputMethod.js` や ibus の Wayland の im モジュール）が state に何を入れるかは開いていない — GTK3・GTK4 の値で論点（Super の 1<<26）は十分に出ており、GNOME Shell 側の確認は手確認（SC4）か Q2 の E2E に残る。
- 確定のシグナルと素通しのキーの順序（E1）を実物の ibus-daemon で確かめることはしていない — この環境には ibus-daemon が無く、隔離した実行は pitfalls（Q2）の担当。
- ibus の `ibus_engine_update_preedit_text` の doc は cursor_pos の単位を書いていない（「Current position of cursor」だけ）— 単位は fcitx5 の IBus フロントエンドの変換と GTK のモジュールの使い方から確かめた。
