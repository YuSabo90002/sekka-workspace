# Evidence — similar

<!-- Written by one researcher role. Consumed by the decider. -->

Dimension: similar
Questions assigned: 実装の言語と IBus へのつなぎ方（Rust で libsekka を rlib でリンクし (a) libibus を FFI で呼ぶ（前例 akaza）か; 隔離した ibus-daemon にエンジンを登録して打鍵し、プリエディットと確定を読み取れるか。テストごとの隔離で

調べた版: akaza `afb4a33`（2026-12-19）、librush `ea8b149`（2026-07-19）、ibus/ibus `1ec2d00`（2026-12-11）、imekit・ibus-anthy・ibus-hangul・mozc・ibus-typing-booster・ibus-bamboo・team-mirae/bada-linux・hunglinhpt/TextVN は 2026-12-19 時点の既定ブランチ。作業は `/tmp/gsd-m029-research/similar/` への clone と `gh api` の読み取りだけで、ibus のコマンドは一つも走らせていない。

## Finding: akaza は GObject のサブクラスを C の shim（wrapper.c）で作り、Rust 側は生ポインタの FFI で libibus を呼ぶ

- **Claim**: ibus-akaza は `IBusEngine` のサブクラスを C の `wrapper.c`（143 行、`G_DEFINE_TYPE(IBusAkazaEngine, …, IBUS_TYPE_ENGINE)`）に書き、`process_key_event`・`focus_in` などを C のグローバルな関数ポインタ（`global_key_event_cb` と単一の `global_context`）経由で Rust に渡す。`build.rs` は `cc` と `pkg-config ibus-1.0` で shim をビルドし、`-Wno-incompatible-pointer-types` などの警告を抑えている。Rust 側（`ibus-sys` は手書き・bindgen の `extern "C"`、`IBusEngine` は `[u64; 11]` の不透明型）には `unsafe` が 59 か所あり、`catch_unwind` は一つも無い。
- **Source**: https://github.com/akaza-im/akaza `ibus-akaza/wrapper.c`、`ibus-akaza/build.rs`、`ibus-akaza/src/main.rs`、`ibus-sys/src/engine.rs`（clone して `grep -rn unsafe ibus-akaza/src ibus-sys/src | wc -l` = 59、`grep -rn catch_unwind` = 0）
- **Confidence**: high
- **Why it matters here**: (a) の libibus FFI の前例は「C の shim + Rust の生ポインタ」で、GObject のサブクラス化を Rust だけで書いてはいない。憲章原則 I の「`unsafe` は FFI 境界だけ・各ブロックに `// SAFETY:`」と、パニックをホストに漏らさない規定（windows-sekka の TIP と同型）を ibus-sekka に当てるなら、akaza より `unsafe` の面を狭め、コールバックごとに `catch_unwind` を足す必要がある。C の shim を持つと `-Werror` の C のコードが一つ増える

## Finding: akaza のキー処理は離しを捨て、修飾をマスクし、keyval の範囲で文字を判定する

- **Claim**: akaza の `AkazaContext::process_key_event` は `modifiers & IBUS_RELEASE_MASK != 0` なら即 `false`（アプリへ素通し）、キー表の照合では CONTROL・SHIFT・META・HYPER・MOD1〜5 だけを残したマスクで比べ、かな入力では Ctrl・Mod1 付きを素通しし、`'!'..='~'` の keyval だけを文字として扱う。
- **Source**: https://github.com/akaza-im/akaza `ibus-akaza/src/context.rs` 202〜290 行、`ibus-akaza/src/keymap.rs` 40〜60 行
- **Confidence**: high
- **Why it matters here**: Edge E4（離しで2度変換しない）と SC5（使わない Ctrl 付きを素通し）の前例。ただしこの判断はエンジン側（IBus 側）に書かれており、Sekka では CHARTER の veto（判断は libsekka）に合わせて libsekka 側に置く対象になる（Q3、domain の担当）

## Finding: akaza の E2E は `#[ignore]`・直列・`pkill ibus-daemon`・`--replace`・xdotool で、結果を確かめず CI のゲートにも入っていない

- **Claim**: `ibus-akaza/tests/e2e/test_harness.rs` は `pkill -f ibus-daemon` の後 `ibus-daemon --xim --daemonize --replace` を起動し、`ibus engine akaza` で切り替え、Xvfb 上の xterm に xdotool で打鍵する。全テストが `#[ignore]` と `#[serial]` で、変換結果の検証は「将来実装」の TODO。CI（`.github/workflows/ci-simple.yml`）は `cargo test --bins --tests` を `--ignored` なしで走らせるので E2E は実行されない。統合テスト（`tests/integration`）はコマンド表やモードの対応を調べるだけで、`mock_engine()` は null を返す。
- **Source**: https://github.com/akaza-im/akaza `ibus-akaza/tests/e2e/test_harness.rs`、`ibus-akaza/tests/e2e/basic_input_test.rs`、`ibus-akaza/tests/integration/key_processing_test.rs`、`.github/workflows/ci-simple.yml`、`ibus-akaza/docker-test-entrypoint.sh`
- **Confidence**: high
- **Why it matters here**: Q2 の前例としては使えない。`pkill`・`--replace` を実デスクトップの近くで走らせれば動いている ibus-daemon を落とすので、Prohibition N1 に真っ向から触れる。「akaza に E2E がある」ことを隔離 E2E の前例として数えてはならない

## Finding: librush は zbus 5 で `#![deny(unsafe_code)]` の純 Rust の IBus エンジンだが、エンジンは1つ・テストは直列化の単体テストだけ

- **Claim**: librush 0.2.3 は zbus `^5.18` で `IBUS_ADDRESS` →`IBUS_ADDRESS_FILE`→`$XDG_CONFIG_HOME/ibus/bus/<machine-id>-<host>-<display>` の順に ibus の私設バスのアドレスを求め（`ibusshare.c` の移植）、`/org/freedesktop/IBus/Factory` に `org.freedesktop.IBus.Factory.CreateEngine` を出し、`org.freedesktop.IBus.Engine` の各メソッドと `CommitText`・`UpdatePreeditText`・`UpdateLookupTable` のシグナルを `#[interface]` で実装する。IBusText は `("IBusText", a{sv}, s, v(IBusAttrList))` の GVariant を手で組む。`lib.rs`・`bin.rs` は `#![deny(unsafe_code)]`。`IBus::new` の doc は "only support 1 engine now"。テストは `ibus_serde.rs`・`lookup_table.rs` の直列化の単体テストだけで、CI（`ci.yml`）は ubuntu-latest で `cargo fmt/build/test/doc` のみ、ibus-daemon は立てない。
- **Source**: https://github.com/fm-elpac/librush `Cargo.toml`、`src/ibus/addr.rs`、`src/ibus/factory.rs`、`src/ibus/engine.rs`、`src/ibus/ibus_serde.rs`、`src/ibus/bus.rs`、`.github/workflows/ci.yml`
- **Confidence**: high
- **Why it matters here**: (b) の前例は `unsafe` を 0 にでき、憲章原則 I の `unsafe` の規定がほぼ不要になる。反面、IBusText・属性（下線）・IBusLookupTable の直列化を自前で持ち、IBus の版の変化を自分で追う（INTENT の Risks に一致）。M029 はプリエディットと確定だけなので直列化の面は IBusText（と下線の IBusAttrList）に限られる。librush 自体は星 7・作者1人で、依存として取り込むより設計の参照に向く

## Finding: imekit の IBus 対応は打鍵を処理しないスタブで、前例にならない

- **Claim**: imekit の `src/ibus.rs` は `org.freedesktop.IBus.Engine` を zbus で出すが `process_key_event` は常に `false` を返し、接続先は ibus の私設バスではなくセッションバス（`Connection::session()` に `org.freedesktop.IBus` があるかを `NameHasOwner` で見る）である。CI は `cargo check/fmt/clippy` だけ。
- **Source**: https://github.com/SergioRibera/imekit `src/ibus.rs` 109〜300 行、`.github/workflows/ci.yml`
- **Confidence**: high
- **Why it matters here**: Q1 の (b) の前例は librush（と下の goibus）に限られ、imekit は数えない

## Finding: ibus-bamboo（Go）は libibus を使わず godbus で ibus の私設バスに直接つなぐ

- **Claim**: ibus-bamboo が vendor している goibus の `NewBus()` は `GetAddress()` で得た ibus のアドレスに `dbus.Dial`→`Auth`→`Hello` し、`org.freedesktop.IBus.RegisterComponent` を呼ぶ。IBusText・IBusAttribute・IBusAttrList は Go の構造体（`Name`・`Attachments`・…）として D-Bus の variant に直列化する。
- **Source**: https://github.com/BambooEngine/ibus-bamboo `vendor/github.com/BambooEngine/goibus/bus.go`、`vendor/github.com/BambooEngine/goibus/text.go`
- **Confidence**: medium
- **Why it matters here**: (b) の「libibus なしで DBus を直接話す」形が、配布されている実用のエンジンでも長く使われている前例（ibus-bamboo の利用規模はこの調査では数えていないので medium）。直列化の形は librush と同じで、二つの独立した実装が一致している

## Finding: ibus-anthy・ibus-hangul のエンジンのテストは GTK の入力欄とデスクトップ（Xvfb か gnome-session）を要し、CI ではビルド確認しか回していない

- **Claim**: ibus-anthy の `tests/anthytest.py` はテストのプロセス内で `IBus.Factory` と `IBus.Component` を登録し、`set_global_engine_async('testanthy')` の後 GTK の `Gtk.Entry` の `preedit-changed`・テキストで結果を見る。`make check`・meson の test は `test-build.sh`（ビルド確認）だけで、anthytest は installed-tests として `test-console.sh`（Xvfb `:99` と gnome-session）や `ibus-desktop-testing-runner` で回す。CI（`.github/workflows/main.yml`）はコンテナ（fedora・ubuntu）で `make distcheck`／`meson dist`。ibus-hangul の `tests/ibus-hangul.c` も `ibus_bus_register_component`＋`ibus_bus_set_global_engine_async`＋`gtk_main()` の形で、`tests/runtest` は `ibus-daemon --xim --panel disable --config disable &` を起動する。
- **Source**: https://github.com/ibus/ibus-anthy `tests/anthytest.py`、`tests/Makefile.am`、`tests/meson.build`、`tests/test-console.sh`、`.github/workflows/main.yml`；https://github.com/libhangul/ibus-hangul `tests/ibus-hangul.c`、`tests/runtest`
- **Confidence**: high
- **Why it matters here**: 既存の主要エンジンは「実の ibus-daemon で打鍵して確定を読む」テストを CI のゲートに載せていない。SC2 の「並列の IBus の E2E を CI のゲートに」は既存エンジンより一段強い要求で、GTK を介さず InputContext を直接叩く形（下の bada-linux）を取らないとデスクトップが要る

## Finding: mozc・ibus-typing-booster はデーモン無しの単体テスト（キー変換の表・モックのエンジン）で IBus 層を確かめる

- **Claim**: mozc の `src/unix/ibus/` は `key_translator_test.cc`（`IBUS_space`→`KeyEvent::SPACE` などの表）・`key_event_handler_test.cc`・`mozc_engine_test.cc` を bazel の `bazelisk test ...`（ubuntu-26.04）で回し、ibus-daemon は立てない。ibus-typing-booster の `tests/test_itb.py` は `mock.patch.object` で `IBus.Engine` などを `tests/mock_engine.py` の `MockEngine`（`mock_preedit_text`・`mock_committed_text` を記録する）に差し替える。デーモンと GTK を使うのは `test_0_gtk.py` だけ。
- **Source**: https://github.com/google/mozc `src/unix/ibus/key_translator_test.cc`、`src/unix/ibus/mozc_engine_test.cc`、`.github/workflows/linux.yaml`；https://github.com/mike-fabian/ibus-typing-booster `tests/mock_engine.py`、`tests/test_itb.py`
- **Confidence**: high
- **Why it matters here**: 原則 II の「IBus 版の単体テスト」の形の前例。キーの写像を純関数として単体テストする（mozc の key_translator）形は、E2/E3/E4 の held-out のテストの置き場の参考になる（どこに関数を置くかは Q3）

## Finding: ibus 本体のテスト（runtest）はテストごとの一時ディレクトリで ibus-daemon を立て、IBUS_ADDRESS_FILE・IBUS_COMPONENT_PATH・GSETTINGS_SCHEMA_DIR を差し替える

- **Claim**: `src/tests/runtest` はバスの要るテスト（ibus-bus・ibus-factory・ibus-inputcontext・ibus-engine-switch など）ごとに `tmp-<テスト名>` を作り、`IBUS_COMPONENT_PATH=$PWD/components`（`engine/simple.xml` などを sed で置く）、`IBUS_ADDRESS_FILE=$PWD/ibus-daemon.pid`、スキーマを `glib-compile-schemas` して `GSETTINGS_SCHEMA_DIR=$PWD`、`ibus-daemon --cache=none --panel=disable --emoji-extension=disable --config=default --verbose` を起動し、`sleep 3` で待ち、終わると pid を kill してディレクトリを消す。CI（`.github/workflows/main.yml`）は ubuntu-latest 上のコンテナ（fedora:44/45・ubuntu:jammy/resolute）で `-Dtests-exclude-suites=ibus:display`（ディスプレイの要るテストを外す）・`DISABLE_DAEMONIZE_IN_TESTS=1` とし、dbus-launch も Xvfb も使わない。meson の `test()` は `is_parallel: false`、autotools 側は `make -j$(nproc) distcheck`。
- **Source**: https://github.com/ibus/ibus `src/tests/runtest` 150〜280 行、`src/tests/meson.build`、`.github/workflows/main.yml` 240〜290 行
- **Confidence**: high
- **Why it matters here**: Q2 の最も権威ある前例。ディスプレイ無し・コンテナの中で、テストごとに自前のアドレスファイルとコンポーネントの置き場を持つ ibus-daemon を立てて InputContext・Factory・エンジンの切り替えを確かめる形は、ibus 本体が CI で毎回回している。ただし ibus 本体はセッションバスを用意せず、meson では並列を明示的に切っている（並列の前例にはならない）

## Finding: ibus-daemon のアドレスは IBUS_ADDRESS_FILE か `$XDG_CONFIG_HOME/ibus/bus/` のファイルに書かれ、既にそこで動くデーモンがあれば `--replace` なしでは起動を拒み、`--replace` ではそれを終わらせる

- **Claim**: `src/ibusshare.c` の `ibus_get_socket_path()` は `IBUS_ADDRESS_FILE` があればそれ、無ければ `g_get_user_config_dir()/ibus/bus/<machine-id>-<host>-<display>`（`WAYLAND_DISPLAY`・`DISPLAY` から作り、どちらも無ければ `unix-0`）を使い、`ibus_get_address()` は `IBUS_ADDRESS` を優先する。`bus/main.c` は起動時に `ibus_get_address()` で既存のデーモンにつながれば、`--replace` が無いと "current session already has an ibus-daemon." で終わり、`--replace` があると `ibus_bus_exit` で既存のデーモンを終わらせる。`bus/server.c` は自前の `GDBusServer` を立ててアドレスを書いた後、`g_bus_own_name(G_BUS_TYPE_SESSION, "org.freedesktop.IBus", …)` でセッションバスにも名前を取る。
- **Source**: https://github.com/ibus/ibus `src/ibusshare.c` 125〜320 行、`bus/main.c` 250〜268 行、`bus/server.c` 296〜340 行
- **Confidence**: high
- **Why it matters here**: N1 の安全の要点。隔離ハーネスは `XDG_CONFIG_HOME`（または `IBUS_ADDRESS_FILE`）をテストごとに分け、`DBUS_SESSION_BUS_ADDRESS` を自前の dbus-daemon に向けないと、実デスクトップのアドレスファイルを読み書きし、`--replace` を付けていれば実の ibus-daemon を落としうる。並列のときもテストごとに別の `IBUS_ADDRESS_FILE` が要る（同じ machine-id・`unix-0` で衝突するため）。前例（akaza・bada-linux・TextVN）はどれも `--replace` を付けているが、隔離が正しければ不要で、付けないほうが隔離の破れを起動失敗として検出できる

## Finding: ibus 1.5 は use-global-engine が常に真で、InputContext の SetEngine は失敗する。テストは SetGlobalEngine でエンジンを選ぶ

- **Claim**: `bus/ibusimpl.c` の初期化は `ibus->use_global_engine = TRUE;` と固定し、ほかに代入は無い。`bus/inputcontext.c` の `_ic_set_engine` は `bus_ibus_impl_is_use_global_engine()` が真なら "Cannot set engines when use-global-engine is enabled." のエラーを返す。bada-linux の E2E も「input context の SetEngine は ibus-daemon 1.5 で無視される」と書き、`bus.set_global_engine(IME)` を使う。一方 TextVN の C の E2E は `ibus_input_context_set_engine` を呼んでいる（矛盾する実装として記録）。また InputContext のメソッドは、その IC を作った接続からしか受け付けない（`bus_input_context_service_authorized_method`）。
- **Source**: https://github.com/ibus/ibus `bus/ibusimpl.c` 655〜670 行、`bus/inputcontext.c` 1427〜1475・1537〜1543 行；https://github.com/team-mirae/bada-linux `tests/e2e/ibus_e2e.py`；https://github.com/hunglinhpt/TextVN `adapters/linux-ibus/tests/e2e_ibus.c`
- **Confidence**: high
- **Why it matters here**: 1つの ibus-daemon の中ではエンジンの選択が全 IC で共有されるので、テスト同士が何も共有しない（SC2・E7）には「テストごとに自前の ibus-daemon」が要る。E2E の手順は `SetGlobalEngine("sekka")`→IC の `FocusIn`→`ProcessKeyEvent` になる。調べた ibus は 2026-12 の HEAD で、nixpkgs の 1.5.33 で同じかは未確認

## Finding: bada-linux は PyGObject の IBus.InputContext で、ディスプレイ無しの新しい ibus-daemon に打鍵してプリエディットと確定を読む E2E を GitHub Actions で緑にしている

- **Claim**: team-mirae/bada-linux の `tests/e2e/ibus_e2e.py` は `IBus.Bus()` で `list_engines()` にエンジンがあるかを確かめ、`bus.create_input_context()`・`set_capabilities(PREEDIT_TEXT|FOCUS|SURROUNDING_TEXT)`・`commit-text`／`update-preedit-text`／`hide-preedit-text` のシグナルを接続し、`bus.set_global_engine()`→`ic.focus_in()`→`ic.process_key_event(keyval, keycode, state)`（押しと `RELEASE_MASK` の離しの両方）を送り、戻り値が false のキーはアプリが受けたものとしてテキストに足し、`GLib.MainContext.iteration` を回す `pump()` で待ってプリエディットと確定を比べる。エンジンは component XML から ibus-daemon が起動する。`tools/ci.sh` はテストごとに `HOME`・`XDG_RUNTIME_DIR`・`XDG_CONFIG_HOME` を作り直し、`GSETTINGS_BACKEND=memory`、`ibus-daemon --panel=disable --emoji-extension=disable --xim --replace --verbose` を `dbus-run-session` の中で起動する（Xvfb は使わない）。CI は `ubuntu-24.04` と `ubuntu-24.04-arm` で Docker（`debian:trixie`、`ibus`・`gir1.2-ibus-1.0`・`python3-gi`・`dbus`）を回し、2026-11-11 の main の run 43018422712 は success。
- **Source**: https://github.com/team-mirae/bada-linux `tests/e2e/ibus_e2e.py`、`tests/e2e/common.py`、`tools/ci.sh`、`tools/test.sh`、`tools/Dockerfile`、`.github/workflows/test.yml`；`gh run list -R team-mirae/bada-linux --limit 3`
- **Confidence**: high
- **Why it matters here**: Q2 の「打鍵してプリエディットと確定を読めるか」に yes と答える最も近い前例で、fcitx5 版の `e2e/` と同じく Python から DBus で叩く形に揃えられる。Sekka では `dbus-run-session` と `--replace` が禁止なので、そこを自前の `dbus-daemon --print-address`（fcitx5 版の `e2e/conftest.py` と同じ）とテストごとの `IBUS_ADDRESS_FILE` に置き換える必要がある。テストは1本の直列スクリプトで、並列の前例ではない。星 0 の小さなプロジェクトなので、形の参考として扱う

## Finding: TextVN は libibus の C のクライアントで、ubuntu-24.04 のランナーに直接入れた ibus-daemon に E2E を回している

- **Claim**: hunglinhpt/TextVN の `scripts/e2e-linux.sh` は `XDG_CONFIG_HOME` を `mktemp -d` に向け、`ibus-daemon --panel=disable --xim=false --config=default --replace --single` を起動、`sleep 2` の後エンジンのプロセスを手で起動し、C の `e2e_ibus`（`ibus_input_context_*` で focus・reset・surrounding・content type を叩く）を走らせる。全体を `dbus-run-session -- bash -c run_ibus` で包み、`.github/workflows/ci-linux.yml` の `ubuntu-24.04` ジョブ（コンテナ無し、apt で `ibus` を入れる）から呼ぶ。
- **Source**: https://github.com/hunglinhpt/TextVN `scripts/e2e-linux.sh` 25〜45・85〜88 行、`adapters/linux-ibus/tests/e2e_ibus.c`、`.github/workflows/ci-linux.yml`
- **Confidence**: medium
- **Why it matters here**: CI のランナーの選択肢として「コンテナ無しの ubuntu-24.04 に apt で ibus」も前例がある（bada-linux は Docker の Debian、ibus 本体はコンテナの fedora・ubuntu）。run の緑は確かめていないので medium

## Finding: ibus-desktop-testing-runner は root・テスト用ユーザーの作成・gnome-session を要し、Sekka の隔離の規定と両立しない

- **Claim**: `src/tests/ibus-desktop-testing-module` は既定の `SESSION_COMMAND="dbus-launch --exit-with-session gnome-session"`、`TEST_USER=itestuser` を `useradd`・`passwd -d` で作り、GDM の自動ログイン、`systemctl restart polkit`、`sudo -u … dbus-run-session` を使う。`--no-graphics` でも Xvfb とセッションを立てる。
- **Source**: https://github.com/ibus/ibus `src/tests/ibus-desktop-testing-runner.in` 30〜90 行、`src/tests/ibus-desktop-testing-module` 43〜52・240〜300・440〜550 行
- **Confidence**: high
- **Why it matters here**: ibus-anthy などの「本物の」エンジンのテストの土台だが、`dbus-run-session` の禁止と N1 に触れ、CI の並列にも向かない。Q2 の候補から外す根拠

## Finding: ibus-daemon が読むコンポーネントの置き場は IBUS_COMPONENT_PATH で丸ごと差し替えられる

- **Claim**: `src/ibusregistry.c` の `ibus_registry_load()` は `IBUS_COMPONENT_PATH`（`:` 区切り）があればそれだけを読み、無ければ `IBUS_DATA_DIR/component` を読む（ユーザーのディレクトリは `#if 0` で無効）。ibus 本体の runtest もこれでテスト用の `components/` を渡し、`--cache=none` でキャッシュを使わない。
- **Source**: https://github.com/ibus/ibus `src/ibusregistry.c` 251〜285 行、`src/tests/runtest` 165〜175 行、`bus/main.c` 77〜85 行
- **Confidence**: high
- **Why it matters here**: E2E ではビルドした ibus-sekka の component XML（`<exec>` にビルド物の絶対パス）をテストごとのディレクトリに置き、`IBUS_COMPONENT_PATH` で渡せば install 無しで登録できる（fcitx5 版の `cmake --install` 後の E2E と違い、prefix に入れなくてよい）。既定の置き場がユーザーのディレクトリを見ないことは、手確認（SC4、Q4）で nixpkgs の ibus がどこからコンポーネントを読むかにも効く

## Finding: Rust の IBus エンジン用 crate はどれも小さく、確立した選択肢は無い

- **Claim**: crates.io の検索で IBus エンジン向けは `librush` 0.2.3（7505 ダウンロード、2026-07-19 更新）、`ibus-engine` 0.3.1（78 ダウンロード、2026-11-10 作成、リポジトリ geosp/ibus-hold、"pure rust, without GObject"）、`ibus` 0.2.0（2022-01-16 が最後、ArturKovacs/ibus-rs）で、akaza の `ibus-sys` は crates.io の検索結果に出ない。
- **Source**: https://crates.io/api/v1/crates?q=ibus&per_page=15 、https://crates.io/api/v1/crates/ibus-engine 、https://crates.io/api/v1/crates/ibus
- **Confidence**: medium
- **Why it matters here**: (a)・(b) のどちらでも、既製の crate に乗るより IBus の層を ibus-sekka の中に自前で持つ前提になる（依存のダウンロード数・更新から見た判断で、crate の中身は librush 以外読んでいないので medium）

## Assigned questions — answers

- 実装の言語と IBus へのつなぎ方（Rust で libsekka を rlib でリンクし (a) libibus を FFI で呼ぶ（前例 akaza）か → 3つとも実例がある。(a) Rust＋libibus FFI は akaza で、GObject のサブクラスは C の shim（wrapper.c、`cc`＋`pkg-config ibus-1.0`）に任せ、Rust 側に `unsafe` 59 か所・`catch_unwind` 0（費用: C の shim と `unsafe` の面、パニック捕捉は自前で足す）。(b) Rust＋zbus は librush（`#![deny(unsafe_code)]`、Factory と Engine のインターフェースを `#[interface]` で実装、IBusText を手で直列化、エンジン1つ、デーモンのテスト無し）と Go の goibus（ibus-bamboo、godbus）で、直列化の形は両者一致（費用: IBusText・属性・LookupTable の直列化を自前で持ち IBus の版を追う、`unsafe` は 0）。C／C++＋libibus は ibus-hangul・ibus-rime・mozc・bada-linux が使う標準の形（費用: libsekka を C ABI の共有ライブラリで呼ぶ fcitx5 版と同じ構成になり、rlib にはならない）。imekit は打鍵を処理しないスタブで前例にならない。Rust の既製 crate はどれも小さい（librush・ibus-engine・ibus 0.2）。
- 隔離した ibus-daemon にエンジンを登録して打鍵し、プリエディットと確定を読み取れるか。テストごとの隔離で → 読み取れる前例がある。bada-linux は PyGObject の `IBus.InputContext` で `set_global_engine`→`focus_in`→`process_key_event` を送り、`commit-text`・`update-preedit-text` で読む E2E を、ディスプレイ無しの ibus-daemon に対して GitHub Actions（ubuntu-24.04／arm、Docker の debian:trixie）で緑にしている。ibus 本体の runtest はテストごとの一時ディレクトリで `IBUS_ADDRESS_FILE`・`IBUS_COMPONENT_PATH`・`GSETTINGS_SCHEMA_DIR` を差し替えて ibus-daemon を立て、コンテナ（fedora・ubuntu）の CI でディスプレイの要るテストを外して回す。InputContext の SetEngine は use-global-engine 固定で失敗するので SetGlobalEngine を使う。前例はいずれも `dbus-run-session` か `--replace` を使うので、Sekka では自前の dbus-daemon とテストごとの `XDG_CONFIG_HOME`／`IBUS_ADDRESS_FILE` に置き換える必要がある。並列（xdist）で複数の ibus-daemon を同時に回す前例は見つからなかった（ibus 本体の meson は `is_parallel: false`、autotools の `make -j distcheck` は各テストが別ディレクトリ）。グローバルエンジンが daemon 内で共有されるので、並列にするならテストごとに dbus-daemon と ibus-daemon を分けるのが前提になる。CI の置き場の前例: コンテナ（ibus 本体・ibus-anthy は fedora／ubuntu、bada-linux は Debian trixie）とコンテナ無しの ubuntu-24.04（TextVN）。

## Dead ends

- akaza の `tests/e2e` を隔離 E2E の前例として使う — `#[ignore]`・直列・`pkill`／`--replace`・結果の検証なしで、CI でも走らない
- imekit の IBus 対応 — `process_key_event` が常に false のスタブで、セッションバスにつなぐ
- ibus-skk（Vala、libskk）・ibus-rime（C） — リポジトリにテストのディレクトリも CI の設定も無く、テストの前例が取れない
- ibus-desktop-testing-runner — root・useradd・gnome-session・dbus-run-session が前提で、隔離の規定と両立しない
- GitHub のコード検索で「xdist で複数の ibus-daemon を並列に回す」前例 — `IBUS_ADDRESS_FILE`・`ibus-daemon --panel=disable` で探したが、並列のものは見つからなかった
- `ibus/ibus-typing-booster` — 存在しない（404）。本体は `mike-fabian/ibus-typing-booster`
