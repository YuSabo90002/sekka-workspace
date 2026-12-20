# Evidence — stack

<!-- Written by one researcher role. Consumed by the decider. -->

Dimension: stack
Questions assigned: 実装の言語と IBus へのつなぎ方（Rust で libsekka を rlib でリンクし (a) libibus を FFI で呼ぶ（前例 akaza）か; 手確認の NixOS の仮想環境に、手元の ibus-sekka を入れる最小の Nix の組み方

調べた版: akaza `afb4a3336ff3c1698a42c2452292b9f0310edaf9`（2026-12-19）、librush `ea8b149f5a54f26ded0435356bda4333f3b756cd`（0.2.3、2026-07-19）、ibus `1ec2d001bcb65e64dd8b60593cd79313a49cbd93`（1.5.35 の後、2026-12-11）、ibus-engine 0.3.1・imekit 0.2.3（crates.io の tarball）、nixpkgs はリポジトリの flake.lock の `e80236013dc8b77aa49ca90e7a12d86f5d8d64c9`（lib 26.05.20260314、ibus 1.5.33）。実験はすべて `/tmp/gsd-m029-research/stack/` で行い、実デスクトップの IBus・fcitx5・dconf・セッションバスには触れていない。

## Finding: akaza の (a) は Rust から GObject のサブクラスを作らず、C の薄い殻（wrapper.c）を cc でビルドして Rust へコールバックする

- **Claim**: akaza の ibus-akaza は `wrapper.c` で `G_DEFINE_TYPE(IBusAkazaEngine, ibus_akaza_engine, IBUS_TYPE_ENGINE)` と `class_init`（`process_key_event`・`candidate_clicked`・`focus_in`・`property_activate` の差し替え）を C で書き、`ibus_init`・`ibus_bus_new`・`ibus_factory_new`・`ibus_factory_add_engine`・`ibus_bus_request_name` も C 側で呼ぶ。Rust 側は `ibus_akaza_set_callback` でグローバルの `void*` 文脈と `extern "C"` の関数ポインタを渡すだけ。`build.rs` は `cc::Build` で `wrapper.c` をコンパイルし、`pkg-config ibus-1.0 --cflags/--libs` を使い、`-Wno-incompatible-pointer-types` などの警告抑制を「temporary code」として付けている。
- **Source**: https://github.com/akaza-im/akaza の `ibus-akaza/wrapper.c`・`ibus-akaza/wrapper.h`・`ibus-akaza/build.rs`・`ibus-akaza/src/main.rs`（commit afb4a33、`/tmp/gsd-m029-research/stack/akaza` に clone して確認）
- **Confidence**: high
- **Why it matters here**: (a) を採ると、Rust だけでなく C の殻（`-Wall -Wextra -Werror` の扱い・clang-format の対象になるか）と、`cc`・pkg-config `ibus-1.0` のビルド依存が ibus-sekka に入る。GObject のサブクラスを純 Rust で書く前例は見つからなかった。

## Finding: akaza の (a) は `unsafe` が広く、型の大きさを手で固定し、コールバックでパニックを捕捉していない

- **Claim**: `ibus-sys/src` と `ibus-akaza/src` で `unsafe` を含む行は 59 行（`grep -rn unsafe | wc -l`）。`ibus-sys` は `bindgen.sh` で `ibus.h` から一部を手で切り出したもので、`pub type IBusText = [u64; 9usize];` のように不透明型の大きさを固定している（`ibus-sys/src/text.rs`）。`ibus-akaza` と `ibus-sys` に `catch_unwind` は 0 件で、`main.rs` の `unsafe extern "C" fn process_key_event` などは文脈のポインタを `&mut *(context as *mut AkazaContext)` で戻すだけ。`#[allow(clippy::not_unsafe_ptr_arg_deref)]` を多用している（`context.rs`）。ライセンスは MIT。
- **Source**: https://github.com/akaza-im/akaza の `ibus-sys/bindgen.sh`・`ibus-sys/src/text.rs`・`ibus-sys/src/lookup_table.rs`（`unsafe` 12 行）・`ibus-akaza/src/main.rs`（9 行）・`ibus-akaza/src/context.rs`（8 行）
- **Confidence**: high
- **Why it matters here**: 憲章は `unsafe` を FFI 境界に限り各ブロックに `// SAFETY:` を求め、FFI でのパニックを禁じる（windows-sekka は COM のメソッドでパニックを捕捉して HRESULT にする）。akaza の形をそのまま写すと、`// SAFETY:`・`catch_unwind`・`[u64; 9]` のような版依存の大きさを解消する手当てが要る（Risks の「GObject のサブクラスを Rust から作る unsafe が広がる」に当たる）。

## Finding: 保守されている gir 生成の Rust の IBus バインディング（エンジンのサブクラス化ができるもの）は見つからない

- **Claim**: crates.io の検索で IBus のエンジン向けの crate は `librush` 0.2.3（2026-07-19、zbus）、`ibus-engine` 0.3.1（2026-11-10、README に「Based on code from fm-elpac/librush」、逆依存 1）、`ibus` 0.2.0（2022-01-16、README によればクライアント側中心）、`ibus-dl` 0.1.0（2021-12-21、実行時ロード）、`imekit` 0.2.3（MIT OR Apache-2.0、自前のエンジン名で文字を流し込む道具で、変換エンジンの枠組みではない）。gtk-rs の gir で生成した IBus の crate は検索で出なかった。一方、nixpkgs の `ibus.dev` 1.5.33 は `share/gir-1.0/IBus-1.0.gir` を持つので、自前で gir 生成することはできる。
- **Source**: https://crates.io/api/v1/crates?q=ibus（検索結果）、https://crates.io/api/v1/crates/ibus-engine/0.3.1/download の README・Cargo.toml、https://crates.io/api/v1/crates/imekit/0.2.3/download の `src/ibus.rs`、`nix build --inputs-from . nixpkgs#ibus.dev` の出力（`/nix/store/6fmyidmsyp2y7c4m8y6x8mp1mznkl4pg-ibus-1.5.33-dev/share/gir-1.0/IBus-1.0.gir`）、WebSearch「IBus-1.0.gir rust gir generated bindings」
- **Confidence**: medium
- **Why it matters here**: (a) の第3の形（gir で glib-rs のサブクラス）は前例が無く、gir の生成・保守を自前で負う。「無い」の判定は crates.io の検索と Web 検索の範囲に限る。

## Finding: (b) librush は zbus 5 で IBus の Factory と Engine を自前で実装し、IBusText は属性なしで直列化する

- **Claim**: librush の `src/ibus/` は 1671 行で、`#[interface(name = "org.freedesktop.IBus.Factory")]` の `CreateEngine`（`/org/freedesktop/IBus/Factory`）、`#[interface(name = "org.freedesktop.IBus.Engine")]` の各メソッドとシグナル（`CommitText`・`UpdatePreeditText`・`UpdateLookupTable` など）、`ibus_serde.rs` の `make_ibus_text`（`(sa{sv}sv)`、中の IBusAttrList は空の `(sa{sv}av)`）、`IBusModifierState` のビット（`IBUS_RELEASE_MASK` は bit 30）を手で書いている。名前の取得は zbus の `request_name`。`unsafe` を含む行は全体で 2 行。ライセンスは `LGPL-2.1-or-later OR GPL-3.0-or-later`、依存は zbus 5.18・tokio・bitbybit など。
- **Source**: https://github.com/fm-elpac/librush の `Cargo.toml`・`src/ibus/factory.rs`・`src/ibus/engine.rs`・`src/ibus/ibus_serde.rs`・`src/ibus/init.rs`（commit ea8b149、clone して確認）
- **Confidence**: high
- **Why it matters here**: (b) なら `unsafe` は libsekka を呼ぶ側だけになりうるが、IBusText・IBusAttrList・IBusLookupTable の直列化とインタフェースの定義を ibus-sekka が持つことになる。librush の `make_ibus_text` は属性を付けられないので、プリエディットの下線などを出すには IBusAttribute の直列化を足す必要がある（次の Finding）。

## Finding: IBusAttribute は `(sa{sv}uuuu)`（型・値・開始・終了）で直列化される

- **Claim**: ibus の `ibus_attribute_serialize` は親の IBusSerializable（型名の文字列と `a{sv}`）に続けて `u` を4つ（`attr->type`・`attr->value`・`attr->start_index`・`attr->end_index`）足す。IBusText は型名・`a{sv}`・本文の `s`・IBusAttrList の `v` の順（`ibustext.c:85-98`）。
- **Source**: https://github.com/ibus/ibus の `src/ibusattribute.c:56-67`、`src/ibustext.c:85-98`、`src/ibusserializable.c:147-161,269-277`（commit 1ec2d00）
- **Confidence**: high
- **Why it matters here**: (b) でプリエディットに下線を付けるなら、この形を ibus-sekka で手書きする。E2 のカーソルの位置も、ここの位置と同じく文字（コードポイント）単位で渡す前提になる（`start_index`・`end_index` の単位は domain の領分）。

## Finding: エンジンは IBUS_ADDRESS → IBUS_ADDRESS_FILE → `$XDG_CONFIG_HOME/ibus/bus/<machine-id>-<host>-<display>` の順でバスを探し、librush の写しは DISPLAY が無いと失敗する

- **Claim**: libibus の `ibus_get_address` は環境変数 `IBUS_ADDRESS` を最優先し、無ければ `ibus_get_socket_path` のファイルの `IBUS_ADDRESS=` 行を読む。`ibus_get_socket_path` は `IBUS_ADDRESS_FILE` を優先し、無ければ `WAYLAND_DISPLAY`・`DISPLAY` から名前を作り、どちらも無いときは表示番号 `"0"`・ホスト `"unix"` にする。librush の `get_ibus_addr` は同じ順だが、`WAYLAND_DISPLAY` が無いと `env::var("DISPLAY")?` でエラーを返す。ibus-daemon はエンジンの `exec` を `g_spawn_async(NULL, argv, NULL, ...)`（envp が NULL、つまり daemon の環境を継ぐ）で起動し、`bus/` の C のソースに `IBUS_ADDRESS` を設定する箇所は無い（`bus/server.c:333` で `ibus_write_address` によりファイルに書く）。ibus-daemon には `--address` の引数がある。
- **Source**: https://github.com/ibus/ibus の `src/ibusshare.c:130-190,228-258`・`bus/component.c:340-378`・`bus/server.c:333`・`bus/main.c:75-89`、https://github.com/fm-elpac/librush の `src/ibus/addr.rs`
- **Confidence**: high
- **Why it matters here**: E2E は `DISPLAY`・`WAYLAND_DISPLAY` を外すので、(b) で librush の写しを使うと、ハーネスが ibus-daemon に `IBUS_ADDRESS` か `IBUS_ADDRESS_FILE` を渡して継がせる必要がある。(a)(c) は libibus が `unix-0` に落とすので、専用の `XDG_CONFIG_HOME` の下のファイルを読む。どちらも専用の HOME・XDG の中で完結する（N1）。

## Finding: IBus の Engine の DBus インタフェースは版ごとに足されており、直接話す実装は手で追う必要がある

- **Claim**: ibus の `ibusengine.c` の introspection XML には `FocusInId`・`FocusOutId`・`SetSurroundingText`・`PanelExtensionReceived`・`PanelExtensionRegisterKeys`・シグナル `SendMessage`（注釈 `org.gtk.GDBus.Since` = `1.5.33`、`Stability: Unstable`）・プロパティ `ContentType`・`FocusId`・`ActiveSurroundingText` がある。daemon 側（`bus/engineproxy.c:810-822`）はエンジンごとに `FocusId` の有無を問い合わせて `has_focus_id` を決める。libibus を使うエンジンはこれらを IBusEngine の既定の実装として自動で得る。IBus の DBus を安定した公開の API として保証する文書は見つからなかった。
- **Source**: https://github.com/ibus/ibus の `src/ibusengine.c`（introspection XML、305-316 行の `SendMessage`）、`bus/engineproxy.c:790-830`
- **Confidence**: medium
- **Why it matters here**: Risks の「IBus の DBus を直接話す場合、直列化が版で変わる」に当たる。nixpkgs の ibus は 1.5.33、上流は 1.5.35 で、CI のコンテナ（Arch など）の版とずれうる。(b) なら版の差を E2E で拾う前提になる。

## Finding: (c) C（GObject）の型は ibus-tmpl の main.c・engine.c で、libsekka は fcitx5-sekka と同じく pkg-config で共有ライブラリとしてリンクする形になる

- **Claim**: ibus/ibus-tmpl（C、GPL-2.0、最後の push 2022-07-19）の `src/main.c` は `ibus_init` → `ibus_bus_new` → `ibus_factory_new` → `ibus_factory_add_engine(factory, "enchant", IBUS_TYPE_ENCHANT_ENGINE)` → `--ibus` のときは `ibus_bus_request_name`、そうでなければ `ibus_component_new`・`ibus_bus_register_component` → `ibus_main` の流れで、`src/engine.c` は 321 行。akaza の `wrapper.c` も同じ流れ。ueno/ibus-skk は Vala（`src/engine.vala`）。
- **Source**: https://github.com/ibus/ibus-tmpl の `src/main.c`・`src/engine.c`（gh api で取得）、https://github.com/ueno/ibus-skk の `src/`、`.project/research/evidence-codebase.md` の Architecture（fcitx5-sekka は `pkg_check_modules(SEKKA ... sekka>=0.19.0)`）
- **Confidence**: high
- **Why it matters here**: (c) は libsekka の既存の C ABI（`sekka_context_handle_key` など）と pkg-config の流れ・`bump_version.py` の fcitx5-sekka 型の扱いをそのまま使える。代わりに C のメモリ管理と、Rust の単体テストではない C のテストの枠組み（原則 II）を ibus-sekka 用に足す。

## Finding: Rust の案は既存の `.cargo/config.toml` の `[patch]` に乗れ、(a)(c) はビルド時に libibus 1.5.33 の pkg-config を要する

- **Claim**: リポジトリ直下の `.cargo/config.toml` は `[patch."https://github.com/YuSabo90002/libsekka"] sekka = { path = "libsekka" }` で、コメントに「Cargo settings for the whole sekka-workspace checkout」とある。nixpkgs の ibus 1.5.33 は `lib/libibus-1.0.so.5`（`libibus-1.0.so.5.0.533`）と `lib/pkgconfig/ibus-1.0.pc` を持つ。現在の dev shell の `buildInputs` は fcitx5 だけで ibus は無い。
- **Source**: `/home/yuta/Documents/sekka-fcitx5/.cargo/config.toml`、`nix build --inputs-from /home/yuta/Documents/sekka-fcitx5 nixpkgs#ibus.dev nixpkgs#ibus.out` の出力の `lib/` と `lib/pkgconfig/`、`.project/research/evidence-codebase.md`（dev shell に ibus が無い）
- **Confidence**: high
- **Why it matters here**: 移行の費用の比較: Rust の (b) は Cargo の依存（zbus・非同期ランタイム）だけで足り、(a) は加えて `cc`・pkg-config `ibus-1.0`・C の殻、(c) は CMake か meson と pkg-config `sekka`・`ibus-1.0`。どの案も dev shell に ibus を足す変更は要る（E2E の ibus-daemon のため）。

## Finding: ライセンス: libibus は LGPL-2.1-or-later、librush・ibus-engine は LGPL-2.1-or-later OR GPL-3.0-or-later、akaza は MIT

- **Claim**: ibus の `COPYING` は GNU LGPL 2.1、`src/ibusengine.c` の SPDX は `LGPL-2.1-or-later`。librush と ibus-engine の Cargo.toml は `LGPL-2.1-or-later OR GPL-3.0-or-later`。akaza の ibus-sys・ibus-akaza は MIT、ibus-tmpl・ibus-skk は GPL-2.0（GitHub の判定）。本プロジェクトのソースは `GPL-3.0-or-later`。
- **Source**: https://github.com/ibus/ibus の `COPYING`・`src/ibusengine.c` の先頭、librush の `Cargo.toml`、ibus-engine 0.3.1 の `Cargo.toml`、akaza の `ibus-sys/Cargo.toml`・`ibus-akaza/Cargo.toml`、`gh api repos/ibus/ibus-tmpl`・`repos/ueno/ibus-skk` の license、`.project/research/evidence-codebase.md` の Conventions（SPDX `GPL-3.0-or-later`）
- **Confidence**: high
- **Why it matters here**: どの案も GPL-3.0-or-later の ibus-sekka から使える組み合わせに見える（LGPL-2.1-or-later を動的リンクする・「or later」で GPL-3.0 を選べる、は推論で、FSF の互換表は開いていない）。librush・ibus-engine のコードを写すなら、GPL-3.0-or-later を選んで帰属を残す。ibus-tmpl の GPL-2.0（only か or-later かは未確認）からコードを写すのは避けたほうがよい根拠になる。

## Finding: ibus-daemon は IBUS_COMPONENT_PATH で component の XML の置き場所を変えられる

- **Claim**: `ibusregistry.c` は環境変数 `IBUS_COMPONENT_PATH`（`G_SEARCHPATH_SEPARATOR` 区切り）があればそれを使い、無ければ `IBUS_DATA_DIR/component` を使う。nixpkgs の `ibus-with-plugins` は ibus-daemon を `--set IBUS_COMPONENT_PATH "$out/share/ibus/component/"` と `--add-flags "--cache=refresh"` で包む。
- **Source**: https://github.com/ibus/ibus の `src/ibusregistry.c:262-272`、nixpkgs（flake.lock の e802360）の `pkgs/tools/inputmethods/ibus/wrapper.nix`
- **Confidence**: high
- **Why it matters here**: E2E は ibus をインストールせずにビルドした ibus-sekka の component の XML を指せる。Nix の VM では component の XML が `share/ibus/component/` にあることが必須になる（Q4）。

## Finding: NixOS の `i18n.inputMethod.ibus.engines` は `meta.isIbusEngine = true` の package だけを受け、buildEnv で `share` と `libexec` を合わせる

- **Claim**: nixpkgs の `nixos/modules/i18n/input-method/ibus.nix` の `ibusEngine` 型は `lib.types.package.check x && meta.isIbusEngine` で、`ibus-with-plugins.override { plugins = cfg.engines; }` を作る。`wrapper.nix` は `buildEnv` で `/bin`・`/etc`・`/lib`・`/libexec`・`/share` を合わせ、ibus-daemon を `IBUS_COMPONENT_PATH=$out/share/ibus/component/` で包み、systemd のユーザーサービス（`org.freedesktop.IBus.session.GNOME.service` を含む）の `bin` を書き換える。`meta.isIbusEngine` を外したダミーの package では評価が「is not of type `ibus-engine`」で失敗した。既存の例（ibus-hangul・ibus-bamboo・mozc）はどれも `meta.isIbusEngine = true`。
- **Source**: nixpkgs e802360 の `nixos/modules/i18n/input-method/ibus.nix`・`pkgs/tools/inputmethods/ibus/wrapper.nix`・`pkgs/tools/inputmethods/ibus-engines/ibus-hangul/default.nix`・`pkgs/by-name/mo/mozc/package.nix`、`/tmp/gsd-m029-research/stack/vm/vm-nometa.nix` の評価のエラー
- **Confidence**: high
- **Why it matters here**: 手元の ibus-sekka の Nix の package は、`$out/share/ibus/component/sekka.xml`（`exec` は自分のストアの絶対パス、例 `$out/libexec/ibus-engine-sekka --ibus`）と `meta.isIbusEngine = true` があれば最小で足りる。

## Finding: GNOME を有効にすると IBus は既定で有効になり、最小の VM の設定は評価が通る（qemu は自動で入る）

- **Claim**: `services/desktop-managers/gnome.nix` の core-os-services は `i18n.inputMethod.enable = mkDefault true; i18n.inputMethod.type = mkDefault "ibus";` を設定する。`/tmp/gsd-m029-research/stack/vm/vm.nix`（`nixos/lib/eval-config.nix` に gdm・gnome・`i18n.inputMethod.ibus.engines = [ ダミー ]`・一般ユーザー・`virtualisation.vmVariant.virtualisation.memorySize = 4096` を渡す）は `config.system.build.vm.drvPath` が `nixos-vm.drv` に約 8 秒で評価され、`i18n.inputMethod.package` は `ibus-with-plugins-1.5.33` で、その入力にダミーのエンジンが入る。qemu は `virtualisation.qemu.package` の既定（`hostPkgs.qemu_kvm`、評価では `qemu-host-cpu-only-10.2.1`）で自動で入る。ビルド（閉包の取得）はしていない。
- **Source**: nixpkgs e802360 の `nixos/modules/services/desktop-managers/gnome.nix:323-326`・`nixos/modules/virtualisation/qemu-vm.nix:715-730`、`/tmp/gsd-m029-research/stack/vm/vm.nix` と `nix eval --impure --expr` の結果
- **Confidence**: high
- **Why it matters here**: 制約「qemu は Nix が用意し、dev shell には入れない」を満たす。nixpkgs の 26.05 系では `services.desktopManager.gnome.enable`・`services.displayManager.gdm.enable` の名前で、古い `services.xserver.desktopManager.gnome` の名前ではない。GNOME の閉包は大きく、初回のビルドは数 GB の取得になる見込み（未計測）。

## Finding: VM のディスクはカレントディレクトリの qcow2 で、ストアはホストから共有する

- **Claim**: `qemu-vm.nix` の `virtualisation.diskImage` の既定は `"./${config.system.name}.qcow2"`（起動時に無ければ作る）で、実行スクリプトは `NIX_DISK_IMAGE` 環境変数で上書きできる。`useNixStoreImage` の既定は false、`mountHostNixStore` の既定は `!useNixStoreImage && !useBootLoader` で、ホストの `/nix/store` を共有して起動する。
- **Source**: nixpkgs e802360 の `nixos/modules/virtualisation/qemu-vm.nix:129,420-435,824-850`
- **Confidence**: high
- **Why it matters here**: 制約「仮想環境のイメージはリポジトリの外に置く」は、VM を起動するカレントディレクトリをリポジトリの外にするか `NIX_DISK_IMAGE` を指定する手順で満たせる。手順書（N4）にこの点と、qcow2 を消せば状態が戻ることを書ける。

## Finding: 手元の木から VM を作る形は、flake の `nixosConfigurations.<name>.config.system.build.vm` か、非 flake の eval-config の式で、ルートの flake には今 nixosConfigurations が無い

- **Claim**: ルートの `flake.nix` の outputs は `devShells.x86_64-linux.default` だけ。`fcitx5-sekka/flake.nix` は公開 libsekka のタグ（`github:YuSabo90002/libsekka/v0.19.0`）を入力にして package を作り、辞書（SKK-JISYO.L 由来の `master-dict.db`）をビルド時に fetchurl で作る。`build-vm.nix` の `virtualisation.vmVariant` が `nixos-rebuild build-vm` の作る VM の設定で、`system.build.vm` から得られる。flake を使うと Git に追跡されていないファイルは評価に入らない（dirty の警告が出る）。
- **Source**: `/home/yuta/Documents/sekka-fcitx5/flake.nix`・`/home/yuta/Documents/sekka-fcitx5/fcitx5-sekka/flake.nix`、nixpkgs e802360 の `nixos/modules/virtualisation/build-vm.nix:22-58`、`nix eval --inputs-from` 実行時の「Git tree ... is dirty」の警告
- **Confidence**: medium
- **Why it matters here**: VM の設定をリポジトリに入れるか（制約で plan が決める）で、ルートの flake に `nixosConfigurations`・`packages` を足すか、リポジトリ外の式から `path:` で参照するかが分かれる。手元の ibus-sekka を入れるには、手元の libsekka（`[patch]`）と辞書の生成も含めた Nix の package が要り、fcitx5-sekka の flake の形（公開タグ依存）はそのままは使えない（推論）。

## Assigned questions — answers

- 実装の言語と IBus へのつなぎ方（Rust で libsekka を rlib でリンクし (a) libibus を FFI で呼ぶ（前例 akaza）か → 3案とも実在の前例がある。(a) akaza は GObject のサブクラスを C の殻（`wrapper.c`、`cc` でビルド）で作って Rust へコールバックし、`unsafe` を含む行が 59、`catch_unwind` 0、不透明型の大きさの手固定あり（憲章に合わせる手当てが要る）。(b) librush・その派生の ibus-engine は zbus で Factory・Engine を自前実装し `unsafe` 2 行だが、IBusText・IBusAttribute（`(sa{sv}uuuu)`）・LookupTable の直列化と、版で増えるインタフェース（`SendMessage` は 1.5.33 から）を自分で追い、バスの番地探しは DISPLAY なしで IBUS_ADDRESS か IBUS_ADDRESS_FILE が要る。(c) ibus-tmpl 型の C は libibus がインタフェースを持ち、libsekka は fcitx5-sekka と同じ pkg-config で乗る。保守されている gir 生成の Rust の IBus のバインディングは見つからない。ライセンスはどれも GPL-3.0-or-later と組める見込み（libibus LGPL-2.1+、librush・ibus-engine LGPL-2.1+ OR GPL-3.0+、akaza MIT）。出典は上の各 Finding。
- 手確認の NixOS の仮想環境に、手元の ibus-sekka を入れる最小の Nix の組み方 → `services.displayManager.gdm.enable`・`services.desktopManager.gnome.enable`（これだけで `i18n.inputMethod.type = "ibus"` が既定で入る）と `i18n.inputMethod.ibus.engines = [ ibus-sekka ]` と一般ユーザーを持つ NixOS の設定の `config.system.build.vm`（flake の `nixosConfigurations.<name>` か eval-config の式）を `nix build` し、`result/bin/run-<name>-vm` を起動する。ibus-sekka の package は `meta.isIbusEngine = true` と `$out/share/ibus/component/*.xml`（`exec` は自分のストアの絶対パス）を持てば足りる（ダミーで評価を確認）。qemu は `hostPkgs.qemu_kvm` が自動で入り、ストアはホストから共有、ディスクはカレントの `./<name>.qcow2`（`NIX_DISK_IMAGE` で変更）。nixos-generators は不要（アーカイブ済み）。

## Dead ends

- nix-community/nixos-generators — 2026-01 にアーカイブされ、README は NixOS 25.05 以降は `nixos-rebuild build-image` に上流化したと書く。VM の実行には `system.build.vm` で足り、イメージの生成は要らない。
- imekit の IBus の backend — エンジン名で文字を流し込む道具（`process_key_event` は常に false）で、変換エンジンの枠組みとしては使えない。
- `ibus` crate 0.2.0（ArturKovacs/ibus-rs）— 2022 年から更新が無く、クライアント側の機能が中心（crates.io の説明と検索の要約）。エンジンの前例にならない。
- ibus の `git log` で `ibustext.c` の直列化の変更履歴を追う — 浅い clone（depth 50）では古い履歴が無く、直列化の形が版で変わった・変わらないの確証は得ていない。
- GNOME の VM の実ビルド・起動 — 閉包が大きく、評価（drvPath）までに留めた。GNOME の入力ソースの一覧に Sekka が出ることは未確認。
