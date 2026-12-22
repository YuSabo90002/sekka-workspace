# Evidence — stack

<!-- Written by one researcher role. Consumed by the decider. -->

Dimension: stack
Questions assigned: 設定の置き場所と形式（設定ファイルか GSettings か、パス、書式）と、次のフォーカスでの読み直しの仕方（ROADMAP の問い）; エラーの通知の手段（`org.freedesktop.Notifications` をエンジンからどう送るか、セッションバスへの接続、サーバーが無いときの時間切れ）（ROADMAP の問い）

## Finding: serde と serde_json はすでに ibus-sekka の依存の木にあり、直の依存に足しても新しい crate は入らない

- **Claim**: `ibus-sekka/Cargo.lock` には `serde` 1.0.230 と `serde_json` 1.0.157 がすでにあり、`sekka`（libsekka）が両方に、`zbus`・`zvariant`・`zbus_names` が `serde` に依存している。`ibus-sekka/Cargo.toml` の `[dependencies]` に `serde_json = "1"`（と要るなら `serde`）を足しても、lock の変化は `ibus-sekka` の項の依存の並びだけで、取ってくる crate は増えない。
- **Source**: `ibus-sekka/Cargo.lock`（`tomllib` で依存の辺を列挙: `sekka -> serde`, `sekka -> serde_json`, `zbus -> serde`）; `libsekka/Cargo.toml:24-25`; `ibus-sekka/Cargo.toml`
- **Confidence**: high
- **Why it matters here**: CI は `cargo --locked` なので lock の更新が要るが、JSON を選べば依存の足跡はゼロに近く、Nix の `cargoLock`（vendor のハッシュ）も実質変わらない。SC2 の設定ファイルの書式として移行の手間が最も小さい。

## Finding: TOML を選ぶと `toml` crate と `serde_spanned`・`toml_writer` などが新しく入る

- **Claim**: `toml` 1.2.3 の依存は必須の `toml_datetime`・`serde_spanned` と、既定の機能（`std`・`serde`・`parse`・`display`）で入る `serde_core`・`toml_parser`・`winnow`・`toml_writer`（任意で `indexmap`・`foldhash`）。ibus-sekka の lock にはいま `toml_datetime`・`toml_parser`・`toml_edit`・`winnow` があるが、これは `proc-macro-crate`（zbus の macro 側）経由で、`toml` 本体・`serde_spanned`・`toml_writer` は無い。
- **Source**: https://docs.rs/crate/toml/latest/source/Cargo.toml.orig ; `ibus-sekka/Cargo.lock`（`proc-macro-crate -> toml_edit`）
- **Confidence**: high
- **Why it matters here**: TOML は手で書く設定として読みやすいが、新しい crate が2〜3個入り、lock と Nix の vendor が変わる。小さいが JSON より移行の手間が大きく、Windows 版（JSON）とも書式がそろわない。

## Finding: Windows 版に、8項目を JSON で読み libsekka の `sekka_key_from_string` で確かめる実装がすでにある

- **Claim**: `windows-sekka/config/src/lib.rs` は8項目（`DictionaryPath`・`UserDictionaryPath`・`TriggerKey`・`SandS`・`StickyShiftKey`・`HintKey`・`SelectionKeys`・`CandidateLayout`、既定値は fcitx5 版と同じ）を `serde_json::from_slice` で `Value::Object` として読み、項目ごとに型と値を確かめ（`read_item`）、受け付けない項目だけ既定値に戻して `notice()` を作る。キーは `sekka_key_from_string` で読み、sticky・ヒント・選択キーは捨てる用の libsekka の文脈で試す。`serde` の derive は書き出し（`to_json`）にだけ使う。crate は `%APPDATA%` 前提で、別の公開サブツリーにある。
- **Source**: `windows-sekka/config/src/lib.rs:1-140`（`Settings`・`Item`・`Default`）と `load`・`read_item`・`parse_key`・`selection_keys_valid`（同ファイル 200〜420 行付近）; `windows-sekka/Cargo.toml:14-15`; `fcitx5-sekka/src/sekkaconfig.h:32-99`
- **Confidence**: high
- **Why it matters here**: SC2 の「名前と既定値は fcitx5 版・Windows 版と同じ」と E6（受け付けない値はその項目だけ既定値、知らせを出す）をそのまま満たす形の手本。ibus-sekka は `sekka-config` に依存できない（ミラーの境界・`APPDATA`）ので、同じ形を ibus-sekka の中に写すことになる（`unsafe` は `sekka_ffi.rs` に置く、憲章 I）。

## Finding: キーの文字列は fcitx5 の書き方（`Control+j`・`semicolon`）のまま libsekka が読める

- **Claim**: libsekka の `sekka_key_from_string` は fcitx5 の `Key` の文字列（`Control+j` など）を keysym と修飾に変える C ABI で、Windows 版の `parse_key` はこれを呼び、空文字は (0, 0)、読めないものは `None` を返す。ibus-sekka はまだこれを包んでいない。
- **Source**: `windows-sekka/config/src/lib.rs`（`parse_key`: `capi::sekka_key_from_string(text.as_ptr(), &mut keysym, &mut modifiers)`）; `libsekka/src/capi.rs:1653`（evidence-codebase の C ABI の一覧）; `.project/research/evidence-codebase.md` の「libsekka already has every C ABI function M031 needs」
- **Confidence**: high
- **Why it matters here**: 設定ファイルの書式がどれでも、キーの値は fcitx5 と同じ文字列にすれば判断は libsekka に残る（N2・CHARTER の veto）。新しい C ABI は要らない。

## Finding: 置き場所は `$XDG_CONFIG_HOME/ibus-sekka/` が XDG の規則に沿い、隔離したハーネスでそのまま試せる

- **Claim**: XDG Base Directory 仕様では `$XDG_CONFIG_HOME` が利用者の設定の基準で、未設定か空なら `$HOME/.config`、相対パスは無効として無視する。e2e-ibus のハーネスはテストごとに `XDG_CONFIG_HOME` を `root/home/.config` に向け、エンジンはこの環境を受け継ぐ。ibus-sekka は `bus.rs` ですでに同じ規則（`XDG_CONFIG_HOME`、無ければ `HOME/.config`）を純関数で実装している。
- **Source**: https://specifications.freedesktop.org/basedir/latest/ ; `e2e-ibus/conftest.py:60,79-81,213-222`; `ibus-sekka/src/bus.rs:121-130`
- **Confidence**: high
- **Why it matters here**: たとえば `$XDG_CONFIG_HOME/ibus-sekka/config.json` なら、テストは自分の `XDG_CONFIG_HOME` の下にファイルを書くだけでよく、`_ALLOWED_ENV` に新しい変数を足さずに済む（足すと隔離の不変条件のテストも変わる）。`~/.config/ibus`・`~/.config/fcitx5`・dconf に触れない（N3）。マスター辞書の `ibus-sekka/` と同じ名前でそろう。

## Finding: GSettings は Rust からは `gio`（C の GLib に結びつく）を要し、スキーマの無い環境ではエラーになり、NixOS ではスキーマが大域に入らない

- **Claim**: `g_settings_new` は「スキーマが無いのはエラー」で、スキーマは `glib-compile-schemas` で作る2進の形。NixOS ではスキーマを大域に置かず、各パッケージが `wrapGAppsHook` で `XDG_DATA_DIRS` に自分のスキーマのパスを足して包む必要がある。Rust の `gio` 0.22.11 は `gio-sys`・`glib` に依存する（C の GIO への束縛）。ハーネスは `GSETTINGS_BACKEND=memory` で、外のプロセスから値を書き込んでエンジンに読ませることができない。
- **Source**: https://docs.gtk.org/gio/ctor.Settings.new.html ; https://docs.gtk.org/gio/class.Settings.html ; https://ryantm.github.io/nixpkgs/languages-frameworks/gnome ; https://discourse.nixos.org/t/custom-gsettings-schema-being-ignored-in-xdg-data-dirs/3449 ; https://docs.rs/crate/gio/latest/source/Cargo.toml.orig ; `e2e-ibus/conftest.py:222`
- **Confidence**: medium
- **Why it matters here**: ROADMAP のリスク（GSettings と Nix の相性）を裏づける。加えて GLib の C の束縛を持ち込むのは憲章 I の「libibus・GObject・C の殻を使うための unsafe の例外は認めない」の趣旨とぶつかりやすく、依存の木も大きく変わり、E2E で値を差し込めない。移行の手間が3案で最も大きい。（`gio` が自前の `unsafe` を ibus-sekka に要求するかは確かめていないので medium。）

## Finding: fcitx5 版の設定ファイルを読む案は、INTENT の N3 と「自前のファイル」に反する

- **Claim**: INTENT の N3 は「IBus 版の設定は自前のファイルで、E2E は隔離した `XDG_CONFIG_HOME` の下だけを使う。fcitx5 版の設定ファイルを書き換えない」とし、設定の読み書きが `~/.config/fcitx5` に触れることを禁じている。fcitx5 の `conf/sekka.conf` を読む案はこの範囲の外になる。
- **Source**: `.project/intent/INTENT.md`（Prohibitions の N3）
- **Confidence**: high
- **Why it matters here**: 3つ目の候補として比べるが、intent の制約で落ちる。比べる対象は実質「JSON ファイル」「TOML ファイル」「GSettings」。

## Finding: FocusIn ごとに小さな設定ファイルを読み直す費用はマイクロ秒の桁

- **Claim**: 8項目の JSON（約200バイト）について、手元の Python（解釈系の上乗せ込み）で `stat`（mtime_ns と size）は1回あたり約0.9µs、ファイル全体の読み込みは約4.2µs だった。Rust ならこれより小さい。いまの `SekkaEngine::focus_in` は空の同期メソッドで、`spawn = false` の interface の中で呼ばれる。
- **Source**: 手元で実行した計測（`python3 -I` で一時ディレクトリの JSON を1万回 `os.stat`・`read`、結果 `stat 0.9us read 4.2us`）; `ibus-sekka/src/engine.rs:581-632`
- **Confidence**: medium
- **Why it matters here**: 憲章 IV のローカル処理1ms以下に十分収まるので、「変わっていれば読み直す」は (a) 前回の中身のバイト列と比べる（mtime の粒度や同じ秒の書き換えに左右されない）でも (b) `(mtime, len)` を見て変わったときだけ読む、でもよい。中身の比較が最も単純で取りこぼしが無い。読み直した値は、そのエンジンの文脈に libsekka の set_* で当て直す（E7: 打っている途中は変えない＝FocusIn の時点で当てる）。計測は Python で、Rust の実測ではない。

## Finding: zbus 5 はセッションバスへの2つ目の接続を `Connection::session()` か `connection::Builder::session()` で作れ、`method_timeout` で呼び出しに時間切れを付けられる

- **Claim**: zbus 5.19.0 に `Connection::session()`（async）と `connection::Builder::session()` があり、Builder の `method_timeout(Duration)` で、相手が時間内に答えないとき呼び出しが TimedOut の I/O エラーで返る。`Connection` は `Clone`（安価）・`Send`・`Sync` で、既定では内部の executor のスレッドが接続を動かす（`internal_executor`）。`Connection::session()` は `DBUS_SESSION_BUS_ADDRESS` の接続先に使う。
- **Source**: https://docs.rs/zbus/5.19.0/zbus/connection/struct.Builder.html ; https://docs.rs/zbus/5.19.0/zbus/connection/struct.Connection.html ; `ibus-sekka/Cargo.toml`（`zbus = { version = "5", default-features = false, features = ["async-io"] }`）
- **Confidence**: high
- **Why it matters here**: IBus のバス（`bus.rs` で見つけた番地）とは別に、通知だけのためにセッションバスへつなぐ形が、今の機能の組み合わせ（`async-io` のみ）のまま作れる。新しい crate も zbus の機能も要らない。`method_timeout` を短く（例: 数秒）しておけば、応えないサーバーで待ち続けない（E9）。

## Finding: `Notify` は `NoReplyExpected` の旗を付けて `Connection::send` で送れば、返事を待たずに済む

- **Claim**: `org.freedesktop.Notifications.Notify` の引数は `(s app_name, u replaces_id, s app_icon, s summary, s body, as actions, a{sv} hints, i expire_timeout)` で返り値は `u`。zbus 5 の `message::Flags` に `NoReplyExpected`（返事を求めない）と `NoAutoStart`（宛先のサービスを起動させない）があり、`message::Builder::with_flags`・`destination`・`interface`・`build(&body)` でメッセージを組み、`Connection::send(&msg)` で送る（送るだけで返事を待たない）。返事を要る形にするなら `call_method` と `method_timeout`、または `#[proxy(default_service = "org.freedesktop.Notifications", default_path = "/org/freedesktop/Notifications")]` の代理。
- **Source**: https://specifications.freedesktop.org/notification/latest/protocol.html ; https://docs.rs/zbus/5.19.0/zbus/message/enum.Flags.html ; https://docs.rs/zbus/5.19.0/zbus/message/struct.Builder.html ; https://docs.rs/zbus/5.19.0/zbus/connection/struct.Connection.html ; https://docs.rs/zbus/5.19.0/zbus/attr.proxy.html
- **Confidence**: high
- **Why it matters here**: E9（サーバーが無い・応えないときも打鍵を止めない）を最も単純に満たす。通知の id（`replaces_id` に使う）は失うが、M031 は「状態が変わるまで1回」で置き換えは要らない。返事を待つ形にしても、送りを既存の `async_executor` に spawn すれば打鍵の処理は待たない。`NoAutoStart` を付けるかは、実デスクトップで通知のサーバーを D-Bus の起動で立てる環境（起動を許す方が届く）との兼ね合いで決める。

## Finding: 送りは既存の `Arc<Executor>` に spawn でき、接続は遅延で1回だけ作って使い回せる

- **Claim**: `main.rs` は `async_io::block_on(executor.run(serve(...)))` で1つの `async_executor::Executor` を回し、`GuideClock` はすでにその executor に `spawn` して `CatchPanic` で包んだタスクを走らせている。辞書は `main` で IBus のバスにつなぐ前に1回だけ開き、結果は `DictOpen::{Opened, NoPath, Failed(code)}` で分かる。
- **Source**: `ibus-sekka/src/main.rs:40-75,107-120`; `ibus-sekka/src/engine.rs:441-476`; `ibus-sekka/src/sekka_ffi.rs`（`DictOpen`）
- **Confidence**: high
- **Why it matters here**: 通知の送り手は「最初に要るときに `Connection::session()` を作り（失敗したら覚えておき、通知はあきらめて候補の上の1行だけにする）、以後は clone して使う」タスクを executor に spawn する形で、新しいスレッドも crate も要らない。辞書の失敗は `serve` の前に分かっているので、接続ができてから1回送ればよい（エンジンごとでなくプロセスで1回、設定の誤りは状態が変わったときに1回、E8）。パニックは GuideClock と同じく `CatchPanic` で包む（憲章 I）。

## Finding: 隔離したハーネスでは通知のサーバーがいなければ送りはすぐ失敗し、偽のサーバーを同じバスに立てれば観測できる

- **Claim**: ハーネスの dbus-daemon は servicedir なしで立てるので、`org.freedesktop.Notifications` を誰も持っていないときは D-Bus の起動が起きず、呼び出しはサービスが無いというエラーですぐ返る（`NoReplyExpected` の送りなら何も返らない）。エンジンの `DBUS_SESSION_BUS_ADDRESS` はテストの自前のバスを指すので、fcitx5 版の `e2e/test_dict_error_notification.py` の jeepney の偽のサーバーを e2e-ibus に写して同じバスで名前を取れば `Notify` を記録できる。
- **Source**: `e2e-ibus/conftest.py:119-122,208-240`; `.project/research/evidence-codebase.md`（harness の finding、`FakeNotificationDaemon`）
- **Confidence**: medium
- **Why it matters here**: SC3・E8・E9 を E2E で縛れる。サービスが無いときに即座にエラーになる点は dbus-daemon の一般の振る舞いからの推論で、この milestone では実行して確かめていない（pitfalls の次元で確かめる対象）。

## Assigned questions — answers

- 設定の置き場所と形式（設定ファイルか GSettings か、パス、書式）と、次のフォーカスでの読み直しの仕方（ROADMAP の問い） → 比べた3案: (1) `$XDG_CONFIG_HOME/ibus-sekka/config.json`（serde_json、Windows 版の `sekka-config` の読み方を写す）— serde・serde_json はすでに lock にあり新しい crate ゼロ、Windows 版と書式・名前・既定値がそろい、キーは `sekka_key_from_string` で fcitx5 と同じ文字列（`Control+j`）、ハーネスは `XDG_CONFIG_HOME` の下に書くだけ、Nix の変更は無し。(2) 同じ場所の TOML（`toml` crate）— 手で書きやすいが `toml`・`serde_spanned`・`toml_writer` が新しく入り、Windows 版と書式が違う。(3) GSettings — `gio`（C の GLib 束縛）が要り、スキーマが無いとエラー、NixOS では `wrapGAppsHook` で包む必要があり、ハーネスは memory backend で値を差し込めない。fcitx5 の `sekka.conf` を読む案は INTENT の N3 で落ちる。移行の手間は (1) が最小。読み直しは FocusIn で、前回読んだ中身のバイト列と比べる（または `(mtime, len)` を見る）。小さなファイルの `stat`・読み込みはマイクロ秒の桁（手元の計測で約0.9µs・4.2µs）なので毎回でよく、変わったときだけ解析して libsekka の set_* で当て直す。辞書の場所2つは起動時にだけ使う（E7）。出典は上の各 finding。
- エラーの通知の手段（`org.freedesktop.Notifications` をエンジンからどう送るか、セッションバスへの接続、サーバーが無いときの時間切れ）（ROADMAP の問い） → stack の分: zbus 5 の `Connection::session()`（`DBUS_SESSION_BUS_ADDRESS`）で IBus のバスとは別の2つ目の接続を、最初に要るときに1回だけ作って clone で使い回す。今の zbus の機能（`async-io` のみ）で足り、新しい crate は要らない。送りは既存の `Arc<Executor>` に spawn し（`GuideClock` と同じく `CatchPanic` で包む）、打鍵の処理では待たない。返事を待たない形は `message::Builder` に `Flags::NoReplyExpected` を付けて `Connection::send`、返事を待つ形は `Builder::method_timeout(Duration)` を付けて `call_method`（時間切れで TimedOut）。通知の引数は仕様の `(susssasa{sv}i)`。接続に失敗したら覚えておき、通知はあきらめて候補の上の1行で知らせる（E9）。出典: docs.rs の zbus 5.19.0（Builder・Connection・Flags・message::Builder）、freedesktop の Notifications 仕様。

## Dead ends

- NixOS wiki の GNOME の頁（https://wiki.nixos.org/wiki/GNOME） — GSettings のスキーマと `wrapGAppsHook` の話が無く、nixpkgs の manual の GNOME の節と Discourse に当たり直した。
- `https://docs.rs/zbus/5.19.0/zbus/proxy/attr.proxy.html` — 404。正しい場所は `zbus/attr.proxy.html`。proxy に代理ごとの時間切れの設定は見つからず、時間切れは接続の `method_timeout` だけ。
- `gio` crate が ibus-sekka 側に `unsafe` を要るかどうか — Cargo.toml.orig だけでは分からず、確かめていない（GSettings 案は他の理由で手間が大きいので深追いしない）。
- Rust での FocusIn の読み直しの実測 — `cargo` は Nix の dev shell の外に無く、Python での計測に留めた。
