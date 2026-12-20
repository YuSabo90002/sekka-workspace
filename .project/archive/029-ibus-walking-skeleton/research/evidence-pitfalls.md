# Evidence — pitfalls

<!-- Written by one researcher role. Consumed by the decider. -->

Dimension: pitfalls
Questions assigned: 隔離した ibus-daemon にエンジンを登録して打鍵し、プリエディットと確定を読み取れるか。テストごとの隔離で

実験の場所: `/tmp/gsd-m029-research/pitfalls/`（ドライバ `scripts/driver.py`、クライアント `scripts/client.py`（jeepney）、試験用エンジン `scripts/test_engine.py`（PyGObject の `IBus.Engine`）、component `components/testeng.xml`、出力 `out-1.txt`・`out-8.txt`・`out-longpath.txt`・`out-sigkill.txt`）。ツールは `nix build --impure --expr '... buildEnv { paths=[ ibus dbus (python3.withPackages [jeepney pygobject3]) gobject-introspection glib.bin coreutils ]; }' -o env`（nixpkgs の ibus 1.5.34）。ibus のソースは `nix build nixpkgs#ibus.src`（`/nix/store/hggs3am09d00c1369ffr4dglr9y75j93-source`、1.5.34）を読んだ。実デスクトップのセッションバス・`~/.config/ibus`・dconf には一切つないでいない（`~/.config/ibus/bus` は `ls -la` で前後を比べただけ）。

## Finding: 完全に隔離した ibus-daemon でエンジンを登録し、打鍵からプリエディットと確定を読み取れた

- **Claim**: 自前の dbus-daemon（servicedir なし、`unix:abstract=` の一意名）と、`env` を空から組んだ ibus-daemon（`HOME`・`XDG_CONFIG_HOME`・`XDG_CACHE_HOME`・`XDG_DATA_HOME`・`XDG_RUNTIME_DIR` を実験用ディレクトリ、`DBUS_SESSION_BUS_ADDRESS` は自前のバス、`GSETTINGS_BACKEND=memory`、`IBUS_COMPONENT_PATH` は実験用ディレクトリ、`DISPLAY`・`WAYLAND_DISPLAY` なし、引数 `--verbose --panel=disable --emoji-extension=disable --config=disable --cache=none`、`--replace` なし）に jeepney でつなぎ、`CreateInputContext` → `SetCapabilities(9)` → `FocusIn` → `SetGlobalEngine("testeng")` → `ProcessKeyEvent` で `k`・`a` を打つと `UpdatePreeditText` の本文が `k`（cursor 1）→ `ka`（cursor 2）になり、Return で `CommitText` の `ka` を受け取った（`out-1.txt`、`out-8.txt`）。
- **Source**: 実験 `/tmp/gsd-m029-research/pitfalls/scripts/driver.py` と `out-8.txt`（例: `signal UpdatePreeditText (('(sa{sv}sv)', ('IBusText', {}, 'ka', ...)), 2, True)`、`signal CommitText (... 'ka' ...)`）
- **Confidence**: high
- **Why it matters here**: SC1・SC2・SC5 の E2E は技術的に成り立つ。隔離のやり方（Risks の1つ目）を作り直す必要はない。ただし CI の版（Arch 1.5.35、dev shell 1.5.33）では未実行。

## Finding: エンジンの登録先は `IBUS_COMPONENT_PATH` で差し替えられ、既定の component のディレクトリは読まれない

- **Claim**: `ibus_registry_load` は環境変数 `IBUS_COMPONENT_PATH`（`:` 区切り）があるとそのディレクトリだけを読み、`IBUS_DATA_DIR/component` は足さない。実験では実験用ディレクトリの `testeng.xml` だけが登録され、`<exec>` のエンジンが ibus-daemon から起動された（`engine: up`）。
- **Source**: ibus 1.5.34 `src/ibusregistry.c` 262〜283 行（`envstr = g_getenv ("IBUS_COMPONENT_PATH"); if (envstr) {...} else { dirname = g_build_filename (IBUS_DATA_DIR, "component", NULL); ...}`）、`out-1.txt`
- **Confidence**: high
- **Why it matters here**: E2E は `.sekka-prefix` などに置いた ibus-sekka の component XML だけを登録でき、システムの ibus-anthy などが混ざらない。component XML の `<exec>` は絶対パスで書く必要がある（daemon の `PATH` に頼らない）。

## Finding: `--cache=auto`（既定）はシステムのキャッシュを先に読み、`IBUS_COMPONENT_PATH` を無視しうる。`--cache=none` が要る

- **Claim**: `bus_ibus_impl_registry_init` は `g_cache` が `auto` のとき、まず `IBUS_CACHE_DIR/bus/registry`（`$(localstatedir)/cache/ibus`、例 `/var/cache/ibus/bus/registry`）を読み、その観測パスが変わっていなければそのまま使う。`none` だけが「registry を読むだけでキャッシュを読み書きしない」。`refresh` は `XDG_CACHE_HOME` にキャッシュを書く。
- **Source**: ibus 1.5.34 `bus/ibusimpl.c` 2281〜2310 行、`src/ibusregistry.c` 290〜310 行（`ibus_registry_load_cache`）、`src/Makefile.am` 49 行（`-DIBUS_CACHE_DIR=\""$(localstatedir)/cache/ibus"\"`）
- **Confidence**: medium
- **Why it matters here**: 管理者が `ibus write-cache --system` を走らせた環境（手確認の環境や CI のイメージ）で、隔離のはずの E2E がシステムのエンジン一覧を使い Sekka が見つからない、という不定な失敗になりうる。ハーネスは `--cache=none` を固定で渡すべき。システムキャッシュが実在する環境での実験はしていない（ソースからの推論）。

## Finding: アドレスファイルは `$XDG_CONFIG_HOME/ibus/bus/<machine-id>-unix-0`、エンジンはこのファイルで daemon を探す

- **Claim**: `ibus_get_socket_path` は `IBUS_ADDRESS_FILE` があればそれを使い、無ければ `g_get_user_config_dir()/ibus/bus/<machine-id>-<host>-<display>` を作る。`DISPLAY`・`WAYLAND_DISPLAY` が無いと `<host>-<display>` は `unix-0`。ibus-daemon は自分のソケットのアドレスと PID をこのファイルに書く。daemon は component を `g_spawn_async (NULL, argv, NULL, ...)`（envp NULL＝daemon の環境をそのまま継ぐ）で起動し、`IBUS_ADDRESS` を足さないので、エンジンはこのファイル（または継いだ `IBUS_ADDRESS`）で daemon を見つける。実験では `run1/home/.config/ibus/bus/faabca9025de4d5ba486a4793bdb6747-unix-0` に書かれた。
- **Source**: ibus 1.5.34 `src/ibusshare.c` 128〜200 行（`ibus_get_socket_path`）・236〜270 行（`ibus_get_address`、`IBUS_ADDRESS` 優先）・`ibus_write_address`、`bus/component.c` 372 行、`out-1.txt` の `home tree`
- **Confidence**: high
- **Why it matters here**: テストごとに `XDG_CONFIG_HOME` を分ければアドレスファイルは衝突しない（machine-id はホストで共通だが無害）。エンジン（ibus-sekka）の起動環境は daemon の環境そのものなので、隔離 HOME の外を指す変数がエンジンに漏れない作りはハーネス側の `env` だけで決まる。

## Finding: 起動時の「既にいる ibus-daemon」検査が、環境が漏れると実デスクトップの fcitx5 に当たる

- **Claim**: ibus-daemon は起動時に `ibus_get_address()`（`IBUS_ADDRESS` → アドレスファイル）でつながる daemon がいれば `current session already has an ibus-daemon.` で終了する（`--replace` のときだけ相手に `Exit` を送る）。この開発機の実 `~/.config/ibus/bus/faabca9025de4d5ba486a4793bdb6747-unix-0` の `IBUS_DAEMON_PID` は 2313 で、そのプロセスは `.fcitx5-wrapped`（fcitx5 の ibusfrontend が IBus を装って書いたもの）だった。
- **Source**: ibus 1.5.34 `bus/main.c` 250〜266 行、fcitx5 のソース（`nix build nixpkgs#fcitx5.src`）`src/frontend/ibusfrontend/ibusfrontend.cpp` 1087 行（`config.setValueByPath("IBUS_DAEMON_PID", ...)`）、`ps -o pid,comm -p 2313` の結果
- **Confidence**: high
- **Why it matters here**: N1（実デスクトップに触れない）の具体的な事故の形。`HOME`/`XDG_CONFIG_HOME` や `IBUS_ADDRESS` が実環境のまま渡ると、テストの daemon は即終了するか、`--replace` を付けていれば実の fcitx5 に `Exit` を送る。ハーネスは `os.environ.copy()` からの引き算でなく、`IBUS_ADDRESS`・`IBUS_ADDRESS_FILE` も含めて消すか、空から組むべき（既存の `assert_isolation_invariants` に IBus 用の変数を足した門番が要る）。

## Finding: 実デスクトップの fcitx5 は IBus の名前を持ち、見つけた ibus-daemon を落とす処理を持つ

- **Claim**: fcitx5 の ibusfrontend はセッションバスで `org.freedesktop.IBus` と `org.freedesktop.portal.IBus` を要求し、取れないときは `replaceIBus` でアドレスファイルから見つけた ibus-daemon に `ibus exit` を走らせ、終わらなければ `/proc/<pid>/cmdline` に `ibus-daemon` を含むプロセスへ `SIGKILL` を送る。
- **Source**: fcitx5 `src/frontend/ibusfrontend/ibusfrontend.cpp` 73〜74 行、887〜912 行、944〜1035 行
- **Confidence**: high
- **Why it matters here**: テストの ibus-daemon が実のセッションバスにつながると、実 fcitx5 と名前を取り合い、どちらかが他方を落とす。自前の dbus-daemon は「ポータルの起動を防ぐ」だけでなく、この取り合いを構造的に避けるために必須。

## Finding: ibus-daemon はセッションバスで名前を取り、ポータルに Ping する。servicedir の無い自前バスでは無害に失敗する

- **Claim**: `bus_server_init` は `g_bus_own_name (G_BUS_TYPE_SESSION, "org.freedesktop.IBus", ...)` をし、取れたら `org.freedesktop.portal.IBus` に `org.freedesktop.DBus.Peer.Ping` を送る。自前バス（servicedir なし）では `portal is not running: ... The name org.freedesktop.portal.IBus was not provided by any .service files` と出て処理は続いた。セッションバスにつながらないアドレス（`unix:abstract=gsd-m029-nonexistent-bus`）でも daemon は動き続け、アドレスファイルを書いた。
- **Source**: ibus 1.5.34 `bus/server.c` 160〜202 行・335〜340 行、`out-1.txt` の `ibus.log`、`out-longpath.txt`
- **Confidence**: high
- **Why it matters here**: 実セッションバスに servicedir があると、この Ping が `ibus-portal` の D-Bus 起動を引き起こしうる（fcitx5 の E2E で `dbus-run-session` を禁じた理由と同じ型）。自前バスは servicedir なしで足り、ポータルの失敗はログに1行出るだけなので、テストはこの行を失敗扱いしてはいけない。

## Finding: 既定の起動では dconf の設定プロセスと GTK の絵文字拡張が起動される。`--config=disable` と `--emoji-extension=disable` が要る

- **Claim**: `--config` の既定 `default` は `org.freedesktop.IBus.Config` の component（ibus-dconf）を起動し、起動できなければ daemon が終了する。`--emoji-extension` の既定 `default` は絵文字拡張（GTK）を起動する。`--panel` の既定も panel を起動する。`--xim` は既定で無効。`--single` は config と panel を止めるが絵文字拡張は止めない。
- **Source**: ibus 1.5.34 `bus/main.c` 75〜90 行（GOptionEntry）、283〜320 行（`if (!single) { ... config ... panel ...}`、`emoji_extension`）
- **Confidence**: high
- **Why it matters here**: ibus-dconf は dconf（ユーザーの `~/.config/dconf/user`）に書きうるので N1 に触れる。`--panel=disable --emoji-extension=disable --config=disable` を固定し、念のため `GSETTINGS_BACKEND=memory` も渡す。実験ではこの組で `HOME` の下に `.config/ibus/bus/…` と `.cache/ibus/dbus-…` しか作られなかった。

## Finding: ibus-daemon のソケットは既定で `XDG_CACHE_HOME/ibus` の下の実ファイルで、長いパスは黙って 108 バイトに切られる

- **Claim**: 既定の `--address` は `unix:tmpdir=$XDG_CACHE_HOME/ibus`（Linux）で、実験では `unix:path=<XDG_CACHE_HOME>/ibus/dbus-XXXXXXXX` になった。`XDG_CACHE_HOME` を長くした実験（予定のパス長 152）では、daemon はエラーを出さずに `IBUS_ADDRESS=unix:path=/tmp/gsd-m029-research/pitfalls/longpath/xxx…x`（ちょうど 108 文字、`.cache/ibus` の外）を書いた。`--address=unix:tmpdir=/tmp/gsd-m029-research/pitfalls/s` を渡すと `unix:path=/tmp/gsd-m029-research/pitfalls/s/dbus-g6IRx930` になった。
- **Source**: ibus 1.5.34 `configure.ac` 890〜914 行（`*linux*) IBUS_SOCKET_DIR='unix:tmpdir=$XDG_CACHE_HOME/ibus'`）、`bus/server.c` 205〜315 行、`bus/global.c` 29 行、`out-longpath.txt`
- **Confidence**: high
- **Why it matters here**: pytest の `tmp_path`（`/tmp/pytest-of-<user>/pytest-N/popen-gwK/<長いテスト名>0/...`）を `XDG_CACHE_HOME` にすると、ソケットが切られた共通の接頭辞のパスに作られ、xdist の並列で衝突しうる（E7・SC2）。ハーネスは短い一意のディレクトリ（例 `tempfile.mkdtemp(dir="/tmp", prefix="sekka-ibus-")`）を `--address=unix:tmpdir=...` か `unix:path=...` で渡すべき。

## Finding: InputContext の `SetEngine` は使えない。`org.freedesktop.IBus.SetGlobalEngine` を FocusIn の後に呼ぶ

- **Claim**: `use_global_engine` は常に TRUE に初期化され、IC の `SetEngine` は `Cannot set engines when use-global-engine is enabled.` で失敗した。`org.freedesktop.IBus.SetGlobalEngine("testeng")` は成功し、その後の打鍵はエンジンに届いた。IC の `SetEngine` はフォーカスの無い IC も拒む。
- **Source**: ibus 1.5.34 `bus/ibusimpl.c` 661 行（`ibus->use_global_engine = TRUE;`）、`bus/inputcontext.c` の `_ic_set_engine`、`out-1.txt`（`IC.SetEngine failed: ...`、`SetGlobalEngine ok`）
- **Confidence**: high
- **Why it matters here**: E2E で「エンジン Sekka を選ぶ」（SC1）は `SetGlobalEngine("sekka")` で行う。手順は CreateInputContext → SetCapabilities（`PREEDIT_TEXT`=1 と `FOCUS`=8）→ FocusIn → SetGlobalEngine。

## Finding: jeepney の `send_and_get_reply` は待っている間に届いたシグナルを捨てる。フィルタを先に張る必要がある

- **Claim**: 最初の実験ではキーが `handled=True` なのに `UpdatePreeditText`・`CommitText` を1つも受け取れなかった。`conn.filter(MatchRule(type="signal"), bufsize=1000)` を張ってから `ProcessKeyEvent` を送ると、すべてのシグナルを受け取れた。IBus の IC のシグナルは送り先がクライアントの一意名のユニキャストで、`AddMatch` は要らなかった。本文は `IBusText` の variant `(sa{sv}sv)`（文字列は3番目）、`UpdatePreeditText` は `(v text, u cursor_pos, b visible)`。
- **Source**: `out-1.txt` の1回目（`signal RequireSurroundingText ()` のみ）と2回目以降の比較、`scripts/client.py`、ibus 1.5.34 `bus/inputcontext.c` の introspection XML
- **Confidence**: high
- **Why it matters here**: 既存の `e2e/dbus_helpers.py` の書き方をそのまま流用すると、プリエディットを読めず「エンジンが動かない」と誤診しうる。cursor_pos は文字数で来る（E2 のバイト→文字の検査はこの値で行う）。

## Finding: 確定とプリエディットのシグナルは `ProcessKeyEvent` の返答より先に届く

- **Claim**: プリエディット `ka` があるときに Return を送り、試験用エンジンが `commit_text` → `update_preedit_text("")` → `return False` とした場合、接続上の順番は `signal CommitText`（`ka`）→ `signal UpdatePreeditText`（空）→ `method_return (False,)` だった。8並列のすべてで同じ順だった。
- **Source**: `out-8.txt` の `Return with preedit, raw wire order:` の行
- **Confidence**: high
- **Why it matters here**: E1（確定の文字が改行より先）と SC1 の「Enter はアプリへ渡る」は、E2E では「`CommitText` を受けた後に返答 `False`（未処理）が来る」で確かめられる。IBus には fcitx5 の forward のような別経路が無く、アプリへ渡すことは返答の `False` で表す（エンジンが `forward_key_event` を使えば `ForwardKeyEvent` シグナルになる）。

## Finding: 8つの隔離スタックを同時に走らせても干渉せず、実デスクトップの IBus のファイルも変わらなかった

- **Claim**: スレッド8本で dbus-daemon・ibus-daemon・エンジン・クライアントの組を同時に8つ立てると、8つとも `client exit=0`、各 IBus のアドレスは別々のファイルのソケット、後に残ったプロセスは0だった。実 `~/.config/ibus/bus` の `ls -la --time-style=full-iso` は実験の前後で同一だった。共有するのは `/etc/machine-id`（読むだけ）と nix store だけ。
- **Source**: `out-8.txt`（`grep -c "client exit=0"` → 8、`grep -c "leftover procs: \[\]"` → 8）、`real-ibus-before.txt` との `diff`（差なし）
- **Confidence**: high
- **Why it matters here**: SC2・E7（テストごとの自前の dbus-daemon と ibus-daemon、並列で干渉しない）は、短いソケットのディレクトリを使う限り成り立つ。pytest-xdist そのもので走らせたわけではない（プロセス内のスレッド並列）。

## Finding: エンジンは ibus-daemon のプロセスグループに入り、daemon を止めると消える。ただしエンジンが切断で終わることが前提

- **Claim**: ibus-daemon は `setpgid (0, 0)` で自分のプロセスグループを作り、エンジンはその中で起動された（pgid＝daemon の pid）。daemon を `SIGTERM` でも `SIGKILL` でも止めた1秒後にエンジンは残っていなかったが、試験用エンジンは IBus の `disconnected` で自分から終わる作りにしてある。
- **Source**: ibus 1.5.34 `bus/main.c` 241 行（`setpgid (0, 0);`）、`out-sigkill.txt`（`engine procs before kill: [' 179121  179113 ...']`、`engine procs 1s after SIGKILL of ibus-daemon: []`）
- **Confidence**: medium
- **Why it matters here**: ibus-sekka のエンジンは daemon との切断で必ず終わる作りにし、ハーネスの後始末は daemon の pid のプロセスグループごと（`os.killpg`）止めると、xdist の並列でエンジンが残って次のテストや CI を汚すことを防げる。

## Finding: ibus-daemon は実行ユーザーの名前を検査する。CI の `runuser -u tester` はそのまま通る

- **Claim**: ibus-daemon は `getpwuid(getuid())->pw_name` と `g_get_user_name()` が違うと `Please run ibus-daemon with login user!` で終わる。`env` を空から組んだ実験（`USER` なし）では通った（`g_get_user_name` は passwd から引く）。
- **Source**: ibus 1.5.34 `bus/main.c` 196 行・220〜228 行、`src/ibusshare.c`（`ibus_get_user_name` は `g_get_user_name ()`）、`out-1.txt`
- **Confidence**: medium
- **Why it matters here**: 既存の `.github/ci/e2e.sh` は `runuser -u tester -- env HOME=/home/tester ...` でテストを走らせるので、IBus の E2E を同じジョブに足しても uid の検査には当たらない見込み。`USER` を別の名前に上書きすると落ちる。

## Finding: CI の Arch コンテナで必要なものは pacman で揃い、版は dev shell とずれる

- **Claim**: Arch の extra に `ibus 1.5.35`（依存に `dconf`・`gtk3`・`gtk4`・`python-gobject` を含む）、`python-pytest-xdist 3.9.0`、`python-gobject 3.58.2` がある。リポジトリの flake の nixpkgs では `ibus 1.5.33`・`pygobject3 3.54.5`、実験に使った最新の nixpkgs は `ibus 1.5.34`。Arch の PKGBUILD は `--with-socket-dir` を渡さないので、ソケットの既定は上の `unix:tmpdir=$XDG_CACHE_HOME/ibus`。
- **Source**: `https://archlinux.org/packages/search/json/?name=ibus`・`?name=python-pytest-xdist`・`?name=python-gobject`、`https://gitlab.archlinux.org/archlinux/packaging/packages/ibus/-/raw/main/PKGBUILD`（65〜79 行の `./configure`）、`nix eval ... (builtins.getFlake ...).inputs.nixpkgs.legacyPackages.x86_64-linux.ibus.version` → `1.5.33`
- **Confidence**: high
- **Why it matters here**: 既存の `e2e` ジョブ（`ubuntu-latest` の `container: archlinux:latest`、手順は `.github/ci/e2e.sh`）に `ibus python-pytest-xdist` を pacman で足すのが最も小さい。テストの D-Bus の形（`IBusText` の直列化、`SetGlobalEngine`）が 1.5.33〜1.5.35 で同じかは、CI で一度走らせて確かめる必要がある（未実行）。

## Finding: machine-id が無いコンテナでも ibus は固定の文字列で代わりに動く

- **Claim**: `ibus_get_local_machine_id` は `/var/lib/dbus/machine-id`、次に `/etc/machine-id` を読み、どちらも無ければ警告を出して `"machine-id"` を使う。
- **Source**: ibus 1.5.34 `src/ibusshare.c` 47〜66 行
- **Confidence**: medium
- **Why it matters here**: `archlinux:latest` のコンテナに machine-id があるかは確かめていない。無くても、アドレスファイル名が `machine-id-unix-0` になるだけで、テストごとの `XDG_CONFIG_HOME` で分かれるので並列に影響しない。テストはファイル名を計算せず、`ibus/bus/` の下を glob するか `IBUS_ADDRESS_FILE` で固定すべき。

## Assigned questions — answers

- 隔離した ibus-daemon にエンジンを登録して打鍵し、プリエディットと確定を読み取れるか。テストごとの隔離で → できる（実験で確認）。自前の dbus-daemon（servicedir なし）と、空から組んだ環境（専用の HOME・XDG、`DISPLAY`・`WAYLAND_DISPLAY` なし、`GSETTINGS_BACKEND=memory`、`IBUS_COMPONENT_PATH` で private な component のディレクトリ）で ibus-daemon を `--panel=disable --emoji-extension=disable --config=disable --cache=none` で起動し、jeepney で CreateInputContext → SetCapabilities → FocusIn → `org.freedesktop.IBus.SetGlobalEngine` → ProcessKeyEvent とすると、`UpdatePreeditText`・`CommitText` を受け取れた（`out-1.txt`）。並列は、8スタックを同時に立てて全部成功・干渉なし・残りプロセスなし（`out-8.txt`）。条件は、ソケットを短い一意のディレクトリに置くこと（`--address=unix:tmpdir=<短いパス>`。長い `XDG_CACHE_HOME` だと 108 バイトに黙って切られる、`out-longpath.txt`）、jeepney でフィルタを先に張ること、IC の `SetEngine` でなく `SetGlobalEngine` を使うこと、`IBUS_ADDRESS` などを漏らさないこと。CI は既存の `e2e` ジョブ（`archlinux:latest` のコンテナ、`runuser -u tester`）に pacman の `ibus`（1.5.35）・`python-pytest-xdist`（3.9.0）・`python-gobject` を足す形が最小（Arch のパッケージ検索、PKGBUILD）。pytest-xdist 本体と CI の Arch のイメージでは未実行。

## Dead ends

- InputContext の `SetEngine` でエンジンを選ぶ — `use_global_engine` が常に TRUE なので必ず拒まれる（`bus/ibusimpl.c` 661 行、`out-1.txt`）。
- jeepney の `send_and_get_reply` の後に `conn.receive()` でシグナルを拾う — 返答を待つ間に届いたシグナルは捨てられ、何も残らない（`out-1.txt` の1回目）。
- 隔離バスの policy を `<allow send_destination="*"/><allow own="*"/>` だけに減らす — dbus-daemon が ibus-daemon 宛ての `method_return`・`NameAcquired` を `Rejected receive message` で落とした（`out-sigkill.txt` の先頭）。既存の `e2e/conftest.py` の `_DBUS_CONF_TEMPLATE` と同じ policy（eavesdrop の allow を含む）ではこの拒否は出なかった（`out-1.txt` の `dbus.log` は空）。
- Arch の ibus パッケージがシステムのレジストリキャッシュを作るかを `ibus.install` で確かめる — そのファイルは GitLab に無く（404）、PKGBUILD にも `write-cache` は無い。ibus の上流の spec にも無い。システムキャッシュの有無は環境しだいで、`--cache=none` で避けるのが確実。
- シェルスクリプトで実験を回す — このリポジトリの GSD Path のガードが `sh <file>` と変数の `env` を拒むので、Python のドライバに切り替えた（実験の中身には影響なし）。
