# Evidence — codebase

Repo root: /home/yuta/Documents/sekka-fcitx5
Scanned: 2026-12-19（Audited HEAD 01c61ac02b12f07c6db24cb75b5799e27c591f58、検証用サイドカーで実施）
Checks run:
- `nix develop --command bash -c 'cd libsekka && cargo test --all'`（サイドカー内）→ 7 つのテストバイナリすべて `ok`、合計 753 passed・0 failed・1 ignored（696 + 21 + 18 + 14 + 3 + 1 + 0）。dev shell の表示: rustc 1.100.1、cmake 4.1.2、fcitx5 5.1.16
- `nix eval --raw --inputs-from . nixpkgs#ibus.version` → `1.5.33`
- `nix eval --raw --inputs-from . nixpkgs#python3Packages.pytest-xdist.version` → `3.8.0`
- `command -v ibus-daemon ibus cmake cargo pkg-config`（dev shell の外）→ いずれも無し。`python3 -c "import xdist"` → ModuleNotFoundError。`import gi` → ModuleNotFoundError
- `git grep -n -i "ibus\|xdist" -- ':!.project' ':!.planning' ':!specs'` → 0 件
- fcitx5-sekka の GoogleTest・e2e・windows-sekka のテストは走らせていない（理由は Blocked areas）

## Map

- **Stack**: Rust 1.100.1（`rust-toolchain.toml`、Windows の2ターゲット付き）、libsekka は crate 名 `sekka` 0.19.0・edition 2021・`crate-type = ["cdylib", "staticlib", "rlib"]`、依存は sled 0.34・memmap2 0.9・strsim・serde_json・encoding_rs（`libsekka/Cargo.toml`）。C ABI は cbindgen（`libsekka/cbindgen.toml`）と cargo-c の `cargo cinstall`、pkg-config 名は `sekka`。fcitx5-sekka は C++20・CMake 3.13+・Fcitx5Core >= 5.1.13・`-Wall -Wextra -Werror`・版 0.19.0（`fcitx5-sekka/CMakeLists.txt`）。windows-sekka は Cargo workspace 8 crate・版 0.6.0・`windows = "=0.62.2"`（`windows-sekka/Cargo.toml`）。E2E は Python 3 + pytest + jeepney（DBus）。開発環境は Nix flake の dev shell（`flake.nix`、fenix で toolchain、`buildInputs = [ fcitx5 ]`）。dev shell に ibus・pytest-xdist・PyGObject は入っていない。
- **Entry points**: libsekka の C ABI は `libsekka/src/capi.rs` の `extern "C"` 関数 57 個（`sekka_context_new` 〜 `sekka_context_set_release_forward_as_text`）と辞書ツール `libsekka/bin/sekka-dict-tool.rs`。fcitx5-sekka は fcitx5 の MODULE `sekka.so`（`fcitx5-sekka/src/CMakeLists.txt`、`FCITX_ADDON_FACTORY_V2`）で、キーの入口は `SekkaEngine::keyEvent` → `SekkaState::keyEvent`（`fcitx5-sekka/src/sekka.cpp:78`, `:500`）。windows-sekka は辞書サーバ exe（`server/`）・TIP の DLL（`tip/`）・設定 exe（`settings/`）・テスト用ホスト（`tsf-testhost/`）。
- **Architecture**: 判断はすべて libsekka にあり、フロントエンドは写すだけの層。fcitx5-sekka は libsekka を pkg-config（`pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.19.0)`）で見つけて共有ライブラリとしてリンクし、キーを (keysym, modifiers, is_release) に直して `sekka_context_handle_key` に渡し、戻りに応じて `sekka_context_poll_output`（確定）・`sekka_context_take_forward_key`（転送）・`sekka_context_get_preedit`/`_cursor_pos`（プリエディット）を読む（`fcitx5-sekka/src/sekka.cpp:78-178`）。windows-sekka は libsekka を rlib で静的にリンクし、公開 libsekka のタグ `v0.19.0` への git 依存を、ルートの `.cargo/config.toml` の `[patch."https://github.com/YuSabo90002/libsekka"]` で手元の `libsekka/` に差し替える。辞書サーバだけが libsekka を持ち、TIP とは名前付きパイプ（`windows-sekka/protocol`、`PROTOCOL_VERSION = 8`）でつながる。
- **Conventions**: 公開サブツリー内のコメントは英語、それ以外（e2e のテストとコメント・文書・コミット）は日本語。各ソースに SPDX ヘッダ（`GPL-3.0-or-later`）。FFI 関数は NULL を見てから `catch_unwind` で包み、パニックは 0／既定値で返す（`capi.rs:2723-2738` ほか）。修飾のビットは Shift 0x1・Ctrl 0x4・Alt 0x8・Super 0x40、keysym は X11（`capi.rs` の doc、`key_options.rs:29`）。unsafe は `capi.rs` と `immutable_dict.rs` の mmap だけ（`dict_format.rs` は「unsafe を持たない」旨のコメントで語が出るのみ）。コミット件名は Conventional Commits か GSD Path の `T###:`・`plan:`・`ship:` など（`tools/commitlint.py`、直近 200 件の非マージの件名は `build` 110・`plan` 12・`feat` 10・`T###` 多数）。E2E は `e2e/conftest.py` の隔離ハーネスだけを通す。
- **Maturity**: libsekka は単体テストが厚い（753 件緑、`capi.rs` は 13,143 行でその多くがテスト）。fcitx5-sekka は GoogleTest 14 ファイル（`fcitx5-sekka/test/`）と e2e の test_*.py 48 ファイル。windows-sekka は M023〜M028 と後続 PR で出荷済み（ルート CI に Windows のジョブ3つ）。ルート CI（`.github/workflows/ci.yml`、468 行）は libsekka・fcitx5-sekka（Arch コンテナ）・commitlint・tools-tests・e2e（Arch コンテナ、`.github/ci/e2e.sh`）・nix・master-dict・libsekka-windows・windows-sekka・windows-sekka-tsf の 10 ジョブ。IBus に関するコード・設定・CI・依存はリポジトリのどこにも無い（git grep 0 件）。
- **Recent activity**: HEAD は 2026-12-19 の `roadmap: IBus 版を M029〜M032 として program に足す`（PR #60）。2026-11-19 以降の非マージのコミットが触れたパスの延べ数は `.project` 1473・`windows-sekka` 370・`fcitx5-sekka` 190・`libsekka` 163・`tools` 57・`e2e` 57・`.github` 32。直近の機能は Ctrl-X の辞書の項目の削除（PR #55）、リアルタイムガイドを常に出す（PR #57）、版上げ libsekka/fcitx5 0.19.0・windows 0.6.0（PR #58）と flake.lock（PR #59）。

## Finding: fcitx5-sekka のキーの写像は fcitx5 固有の正規化に依存している

- **Claim**: fcitx5-sekka は Shift だけを `event.rawKey()` から、Ctrl・Alt・Super を正規化した `event.key()` から取り、Alt だけ（Ctrl・Super なし）のときは keysym も `rawKey().sym()` に替える。ほかは `key.sym()`（fcitx5 の `normalize()` 後、Ctrl 付きの英字は大文字に畳まれる）を渡す。libsekka 側はこの keysym の読み方を前提にしている（`sekka_context_handle_key` の doc に「for Alt without Ctrl or Super, the character with Shift applied」）。
- **Source**: `fcitx5-sekka/src/sekka.cpp:89-121`、`libsekka/src/capi.rs:2705-2708`
- **Confidence**: high
- **Why it matters here**: IBus の `process_key_event(keyval, keycode, state)` は正規化されていない keyval を渡すので、ibus-sekka は fcitx5 の `normalize()` と同じ形（Ctrl 付きの英字の大小・Shift の扱い）に自分で直すか、libsekka に新しい写像の関数を足す必要がある（Windows では `sekka_keysym_from_windows_key` を足した前例）。写像は憲章で「判断は libsekka」なので、IBus 側に書くと veto（変換の処理を IBus 側に複製しない）に触れうる。

## Finding: 修飾のビットは X11 と一部しか一致しない（Super・Release）

- **Claim**: libsekka の修飾ビットは Shift 0x1・Ctrl 0x4・Alt 0x8・Super 0x40 で、離しは別引数 `is_release`。IBus の `IBusModifierType` は Shift・Control・Mod1 が同じ値だが、Super は `IBUS_SUPER_MASK`（1<<26）と `IBUS_MOD4_MASK`（1<<6 = 0x40）の2通りがあり、離しは `IBUS_RELEASE_MASK`（1<<30）で state に入る。
- **Source**: `libsekka/src/capi.rs:2709-2710`、`libsekka/src/key_options.rs:29`。IBus 側の値は ibus の公開ヘッダ `ibustypes.h` の定義による（このリポジトリには無く、手元で確かめていない。信頼度を下げる理由）
- **Confidence**: medium
- **Why it matters here**: state をそのまま libsekka に渡すと Super・Release の扱いがずれる。M029 の範囲（変換と確定）でも Ctrl-J の判定と、Ctrl 付きのキーの素通しに効く。

## Finding: libsekka はすでに「状態を変えない問い合わせ」と単一の入口を持つ

- **Claim**: キーの判断の入口は `sekka_context_handle_key`（lone modifier・離し・SandS・変換キー・その他の振り分けを libsekka 内で行う）で、副作用なしに結果を答える `sekka_context_query_key`（PASS 0・EAT 1・COMMIT_AND_FORWARD 2）もある。fcitx5-sekka は `handle_key` だけを使う。
- **Source**: `libsekka/src/capi.rs:2680-2775`、`fcitx5-sekka/src/sekka.cpp:128-129`（`grep sekka_ src/sekka.cpp` で使う関数は 28 種）
- **Confidence**: high
- **Why it matters here**: IBus の `process_key_event` は bool（食べたか）を返すだけで、fcitx5 と同じく「処理してから結果を返す」形なので、fcitx5-sekka と同じ `handle_key` 中心の呼び方がそのまま当てはまる見込み。C ABI に新しい関数を足さずに M029 の変換と確定を作れる可能性が高い（推論）。

## Finding: 転送（forward）の写し方はフロントエンドごとに違う

- **Claim**: fcitx5-sekka は「確定してから素通し」のキーを `ic_.forwardKey(event.rawKey(), false)` で送り直し、SandS の Space の離しでは Space の押下と離しを合成して送る。キーそのものは `filterAndAccept()` で食べる。
- **Source**: `fcitx5-sekka/src/sekka.cpp:135-170`
- **Confidence**: high
- **Why it matters here**: IBus では同じことを `ibus_engine_forward_key_event` で行うか、`process_key_event` で FALSE を返して素通しにするかを決める必要がある。Windows 版は「確定を書いた後に pfEaten=FALSE」を採った（ROADMAP M023）。M029 の成功基準の「Enter などで確定」に直結する。

## Finding: 辞書のパスの解決は fcitx5 の StandardPaths に結び付いている

- **Claim**: マスター辞書は fcitx5 の `StandardPathsType::PkgData` の `sekka/master-dict.db`、ユーザー辞書の既定も fcitx5 の PkgData の利用者ディレクトリから決まる。この解決は C++ 側（`sekkadictpath.cpp`）にあり libsekka には無い。ユーザー辞書は sled で、開くと排他のファイルロックを取る（待ちは上限付き）。
- **Source**: `fcitx5-sekka/src/sekkadictpath.cpp:5,35,50,158-176`、`libsekka/src/dictionary/user_dict.rs:165-180`
- **Confidence**: high
- **Why it matters here**: ibus-sekka は辞書の置き場所（マスター辞書の探し方、ユーザー辞書の既定）を自分で決める必要がある。fcitx5 版と同じユーザー辞書を指すと、両方が同時に動くときに sled のロックで片方が開けない。M029 はマスター辞書が要る（`Kanji` → 漢字）ので、E2E と手確認で辞書をどこに置くかが計画の前提になる。

## Finding: E2E ハーネスは fcitx5 専用で、xdist を前提にしていない

- **Claim**: `e2e/conftest.py`（1,491 行）は隔離 dbus-daemon（`<servicedir>` なし、abstract ソケット名 `sekka-e2e-<pid>-<uuid8>`、uid 限定の policy）を function スコープで起こし、`assert_isolation_invariants`（バス名・HOME/XDG 6 変数・DISPLAY/WAYLAND_DISPLAY の不在）を通してから fcitx5 を起動する。fcitx5 固有の部分（`fcitx5` の PATH 解決、`FCITX_ADDON_DIRS`、`.sekka-prefix/lib64/fcitx5/sekka.so`、プロファイルと `sekka.conf` の書き込み、`org.fcitx.Fcitx5` の名乗り待ち）が同じファイルに混ざっている。辞書のフィクスチャは session スコープで `tmp_path_factory` を使う。`pytest-xdist` は dev shell にも Arch の CI の依存（`.github/ci/e2e.sh:47-49`）にも無い。
- **Source**: `e2e/conftest.py:80-142,785-880`、`e2e/dbus_helpers.py:21-40`、`e2e/pytest.ini`、`flake.nix` の `python3.withPackages`、`.github/ci/e2e.sh`
- **Confidence**: high
- **Why it matters here**: IBus の E2E は隔離の部分（dbus-daemon・不変条件）を再利用でき、バス名に pid と uuid が入るので xdist の worker 間でも衝突しにくい。ただし session スコープの辞書生成は worker ごとに走る。fcitx5 の E2E の並列化は program の外（CHARTER）なので、既存の `e2e/` をどう分ける（別ディレクトリ・別 conftest・共通部分の切り出し）かは計画の決めごと。既存の fcitx5 の E2E を変えると veto 1 に触れうる。

## Finding: e2e の conftest は凍結した `.planning/config.json` を読む

- **Claim**: `_load_build_command()` は `.planning/config.json` の `workflow.build_command` を読み、`sekka_addon_fresh` の失敗メッセージに出す（読めなければ代わりの文言）。
- **Source**: `e2e/conftest.py:144-152`、`.planning/config.json:4`
- **Confidence**: high
- **Why it matters here**: `.planning/` は「書き換えない凍結した履歴」（CLAUDE.md）。IBus 版のハーネスでこれを真似ると、凍結した履歴への依存が増える。

## Finding: IBus の依存はまだどこにも無い

- **Claim**: dev shell・Arch の CI の pacman の一覧・Python のパッケージのどこにも ibus・PyGObject・pytest-xdist が無い。この環境の PATH にも `ibus-daemon` が無い（デスクトップの IM は fcitx5、`/run/current-system/sw/bin/fcitx5`）。flake の nixpkgs には ibus 1.5.33 と pytest-xdist 3.8.0 がある。
- **Source**: `flake.nix`、`.github/ci/e2e.sh:47-49`、上の Checks run の `command -v`・`nix eval`・`git grep`
- **Confidence**: high
- **Why it matters here**: M029 は dev shell と CI の依存の追加から始まる。手元で ibus-daemon を動かす確認は dev shell に ibus を足してからになる。実デスクトップは IBus を使っていないので、隔離の誤りが実デスクトップの IBus を起こす危険は小さいが、`~/.config/ibus`・dconf に書かない不変条件は別に必要。

## Finding: CI は Ubuntu ではなく Arch のコンテナで fcitx5 を動かしている

- **Claim**: fcitx5-sekka と e2e のジョブは `container: archlinux:latest` で、理由は Ubuntu 24.04 の fcitx5 5.1.2 が古いため。e2e の手順はすべて `.github/ci/e2e.sh` にあり、root のコンテナで依存を入れ、`.sekka-prefix` に libsekka と fcitx5-sekka を入れ、一般ユーザー `tester` で pytest を走らせる（root だと `access(W_OK)` が常に真で 0444 の辞書を拒むため）。SKK-JISYO.L はコミットと SHA256 を固定してキャッシュする。
- **Source**: `.github/workflows/ci.yml:31-70,103-120`、`.github/ci/e2e.sh`
- **Confidence**: high
- **Why it matters here**: IBus の E2E のジョブも同じ形（Arch のコンテナ＋スクリプト1本＋一般ユーザー）に乗せられる。フル辞書の準備（SKK-JISYO.L の取得と変換）を共有するか別に持つかで CI の時間が変わる。

## Finding: libsekka の消費のしかたは2通りあり、版の固定の場所が散らばっている

- **Claim**: fcitx5-sekka は共有ライブラリ（`cargo cinstall` → pkg-config `sekka>=0.19.0`、CMakeLists の `GITHUB_ACTION_BUILD_SEKKA_VERSION` 行を `bin/sekka_version.sh` が読む、deb/rpm は `libsekka (>= X) (<< 次の SONAME)` に依存して同梱しない）。windows-sekka は rlib の git 依存（4 crate がタグ `v0.19.0` を指す）を `.cargo/config.toml` の `[patch]` で手元に差し替える。`tools/bump_version.py` はサブコマンド `libsekka`・`fcitx5-sekka`・`windows-sekka` の3つで、それぞれの固定の場所を書き換える。
- **Source**: `fcitx5-sekka/CMakeLists.txt:20-24`、`fcitx5-sekka/packaging/nfpm.yaml:1-40`、`windows-sekka/{config,server,settings,tip}/Cargo.toml`、`.cargo/config.toml`、`tools/bump_version.py:207-360`
- **Confidence**: high
- **Why it matters here**: ibus-sekka をどちらの形で libsekka に乗せるか（Rust なら rlib＋`[patch]`、C なら pkg-config）で、版上げスクリプト・パッケージの依存・ミラーした木の単独ビルドの扱いが決まる。`.cargo/config.toml` の `[patch]` はリポジトリ全体に効くので、Rust の ibus-sekka も追加の設定なしに手元の libsekka を使える（推論）。

## Finding: 公開ミラーとツールのテストはサブツリーを3つに固定している

- **Claim**: `tools/mirror.sh` は prefix を `libsekka`・`fcitx5-sekka`・`windows-sekka` の case で受け、それ以外は `unknown prefix` で止まる。`tools/tests/test_docs_pairs.py` は `SUBTREES = ["libsekka", "fcitx5-sekka", "windows-sekka"]` で日英の文書の組を確かめる。`tools/tests/` には公開ワークフロー・README・パッケージの依存のテストが16ファイルある。
- **Source**: `tools/mirror.sh:53-58`、`tools/tests/test_docs_pairs.py:22`、`ls tools/tests`
- **Confidence**: high
- **Why it matters here**: M029 では公開は範囲外（M032）だが、`ibus-sekka/` に README や `docs/` を置いた時点で test_docs_pairs の対象にするかどうかが問題になる。ミラーとツールへの追加は M032 に寄せられる。

## Finding: Windows 版の unsafe の扱いが憲章の改訂の前例になる

- **Claim**: 憲章は libsekka の unsafe を `capi.rs` と mmap に限り、windows-sekka の unsafe を「COM・Win32 と `sekka::capi` の FFI 境界、各ブロックに `// SAFETY:`」に限る規定を M023 で足した。IBus 版の (a) libibus を FFI で呼ぶ案は同様の例外を要し、(b) zbus で DBus を直接話す案は unsafe が `sekka::capi` 呼び出し分だけになりうる（推論。rlib なら capi を経ずに Rust の API を呼べるが、windows-sekka の辞書サーバは「`sekka_*` だけを呼ぶ」と決めた）。
- **Source**: `.specify/memory/constitution.md`（原則 I）、`.project/CHARTER.md:100`、`.project/ROADMAP.md:74`
- **Confidence**: medium
- **Why it matters here**: M029 の最初の成果物が憲章の改訂で、その中身は実装の言語とつなぎ方の決定に依存する（CHARTER の [RESEARCH]）。

## Apparent intent

- Linux の第2のフロントエンドとして、fcitx5-sekka と同じ「libsekka の判断を写すだけの薄い層」を IBus に作り、GNOME などの IBus 既定の環境に届けようとしている — based on `.project/CHARTER.md:36-41,67-69,80-82` と、fcitx5-sekka の keyEvent が判断を全部 libsekka に委ねている形（`sekka.cpp:122-129`）。
- E2E を最初から並列化し、将来は fcitx5 の E2E も同じ形にしたい — based on CHARTER の「fcitx5 の E2E の並列化はこの program の外で別に行う」（`.project/CHARTER.md:68`）。
- Windows 版で足した「フロントエンド固有の入力を libsekka の keysym に直す純粋な関数」（`sekka_keysym_from_windows_key`）の形を、IBus でも繰り返す可能性がある — based on `capi.rs:2780-2810` と CHARTER の veto（変換の処理を IBus 側に複製しない）。推論。

## Open questions for define

- ibus-sekka のマスター辞書・ユーザー辞書の既定の置き場所はどこにするか。fcitx5 版と同じユーザー辞書を共有したいか（sled の排他ロックで同時には開けない）。
- IBus の keyval・state を libsekka の (keysym, modifiers) に直す処理を、libsekka に新しい関数として足すか（憲章「判断は libsekka」）、ibus-sekka 側の写すだけの処理とみなすか。
- IBus 版の E2E を既存の `e2e/` の中に置くか、別ディレクトリ（例: `ibus-sekka` 専用）に分けるか。隔離ハーネスの共通部分を切り出すことは「fcitx5 の E2E を変える」に当たるか。
- M029 の E2E はフル辞書（SKK-JISYO.L 由来）を使うか、小さな辞書で `Kanji` → 漢字 を確かめれば足りるか（CI の時間に効く）。
- IBus が既定のデスクトップでの手確認の環境（CHARTER の [NEEDS-USER]）。この開発機のデスクトップは fcitx5 で、ibus-daemon は入っていない。

## Blocked areas

- fcitx5-sekka の GoogleTest と `e2e/` — サイドカーで `cargo cinstall`・`cmake --install` を要し、隔離 fcitx5 を起動するため、マッピングの範囲では走らせなかった（静的な読み取りのみ）。結果は unverifiable。
- windows-sekka のビルドとテスト — 合否は `windows-latest` の CI が正で、この Linux の環境では確かめられない。
- IBus の API の実際の値（`IBusModifierType`、`process_key_event` のふるまい、隔離 ibus-daemon の起動）— ibus がこの環境に無く、確かめていない。研究の段の対象。
