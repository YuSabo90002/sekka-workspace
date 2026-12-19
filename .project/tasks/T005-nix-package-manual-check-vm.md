---
id: T005
title: 手元の木から ibus-sekka の Nix の package と GNOME・IBus の NixOS の仮想環境を作り、手確認の手順書と記録欄を書く
wave: 1
deps: [T003]
status: done
agent: build_T005
base: 6cd255e51d825d28c12a3515ae23afa4414d1306
worktree: null
task_branch: null
files:
  - flake.nix
  - nix/ibus-sekka-dev.nix
  - nix/ibus-sekka-manual-check-vm.nix
  - ibus-sekka/docs/manual-check.md
  - tools/tests/test_ibus_manual_check.py
---

# T005 — 手元の木から ibus-sekka の Nix の package と GNOME・IBus の NixOS の仮想環境を作り、手確認の手順書と記録欄を書く

## Context

成功基準4（IBus が既定のデスクトップで手で入れると入力ソースの一覧に Sekka が出て、テキストエディタで `Kanji` + Ctrl-J → 漢字、Enter で確定）は、GNOME と IBus を有効にした NixOS の仮想環境（`nixos-rebuild build-vm` の形、qemu は Nix が用意し dev shell に入れない、イメージはリポジトリの外）で作者が手で確かめ、手確認の手順書の記録欄に書いた結果を証拠にする（INTENT Constraints「手確認の環境」・Edge coverage E9、Corrections C1 の2と3）。仮想環境に入れるのは、手元の木から `rustPlatform.buildRustPackage` で作る ibus-sekka の package（`[patch]` で手元の libsekka を使う、`meta.isIbusEngine = true`）で、`i18n.inputMethod.ibus.engines` に渡す（SYNTHESIS 決定「手確認の NixOS の仮想環境に入れる Nix の組み方」、confidence low: `[patch]` 込みの Cargo の木が Nix の vendoring で通るかは未確認）。設定をリポジトリに入れるかは plan が決める: ルートの開発用の flake（公開サブツリーの外）に `packages.x86_64-linux.ibus-sekka-dev` と `nixosConfigurations.ibus-sekka-manual-check` を足し、式は最上位の `nix/` に置く。公開の ibus-sekka の flake・deb・rpm は M032 で、この package はモノレポの手確認専用（INTENT Scope: out「deb・rpm・Nix flake」に触れない）。この task は2つの surface（入力ソースの一覧・テキストエディタ）を出す。

## Approach

- package（`nix/ibus-sekka-dev.nix`、`flake.nix` から呼ぶ）: ソースはリポジトリの根から `lib.fileset` などで `libsekka/` のビルドに要るもの（`Cargo.toml`・`Cargo.lock`・`src/`、マニフェストが宣言する bin・bench・example のファイル）・`ibus-sekka/`・ルートの `.cargo/config.toml` に絞る。`cargoRoot`・`buildAndTestSubdir` を `ibus-sekka` にし、`cargoLock.lockFile` は `ibus-sekka/Cargo.lock`。Rust は dev shell と同じ fenix の toolchain（`rust-toolchain.toml` の 1.100.1）で `makeRustPlatform` するか nixpkgs の rustPlatform かを coder が選ぶ（通る方）。ビルドの環境変数 `IBUS_SEKKA_DATADIR` を `$out/share` にする（Interface contract の辞書の探し方の最後）。
- `[patch]` が vendoring で通らないとき: まず derivation の `postPatch` で `ibus-sekka/Cargo.toml` の `sekka` の依存を `path = "../libsekka"` に書き換える形を試し、それも駄目なら SYNTHESIS の runner-up（dev shell で `cargo build` した実行ファイルを包む impure の derivation）に切り替える。どれにしたかと理由を task の Log に書く。
- package の中身: `$out/libexec/ibus-engine-sekka`、`$out/share/ibus/component/sekka.xml`（T003 の雛形の `@ENGINE_EXEC@` を `$out/libexec/ibus-engine-sekka` に置き換えたもの）、`$out/share/ibus-sekka/master-dict.db`（ビルド時に SKK-JISYO.L から `sekka-dict-tool convert` で作る。SKK-JISYO.L は `fcitx5-sekka/flake.nix` と同じ `fetchurl` で、commit と SHA256 は `fcitx5-sekka/cmake/FetchSkkJisyo.cmake` の `SEKKA_SKKJISYO_COMMIT`・`SEKKA_SKKJISYO_SHA256` と同じ値。`sekka-dict-tool` は手元の `libsekka/` から作る）、辞書の出典とライセンス（GPL-2.0-or-later）の注記（`fcitx5-sekka/flake.nix` の `DICTIONARY` と同じ趣旨）。`meta.isIbusEngine = true`、`meta.license` は GPL-3.0-or-later と辞書の GPL-2.0-or-later。
- 仮想環境（`nix/ibus-sekka-manual-check-vm.nix`、`flake.nix` の `nixosConfigurations.ibus-sekka-manual-check` を `nixpkgs.lib.nixosSystem` で作る）: `services.displayManager.gdm.enable`・`services.desktopManager.gnome.enable`（IBus が既定で有効になる）、`i18n.inputMethod` を IBus にして `ibus.engines = [ ibus-sekka-dev ]`、`networking.hostName = "sekka-ibus"`（起動のスクリプトが `bin/run-sekka-ibus-vm` になる）、一般ユーザー（パスワードは仮想環境の中だけのもので、手順書に書く）、`virtualisation.vmVariant.virtualisation.memorySize = 4096`、GNOME の「テキストエディター」があること。qemu は既定の `hostPkgs.qemu_kvm` に任せ、dev shell には足さない。ディスクは起動のときの `NIX_DISK_IMAGE` でリポジトリの外を指す（手順書に書く）。
- 最初に確かめること（SYNTHESIS Still unknown）: 仮想環境で ibus-daemon が起こしたエンジンが、`XDG_DATA_DIRS`（`/run/current-system/sw/share` など）とビルド時の `IBUS_SEKKA_DATADIR` のどちらでマスター辞書を見つけるか。手順書の準備に、確かめ方（エンジンのログの「採用したマスター辞書のパス」の行など）を書く。
- `flake.nix`: T003 が足した devShell は変えず、`packages.x86_64-linux.ibus-sekka-dev` と `nixosConfigurations.ibus-sekka-manual-check` を足すだけ。新しい input は足さない（`flake.lock` を変えない）。
- 手順書（`ibus-sekka/docs/manual-check.md`、日本語だけの文書。`windows-sekka/docs/manual-check.md` の形に倣う）: 「準備」（リポジトリの根での `nix build .#nixosConfigurations.ibus-sekka-manual-check.config.system.build.vm --out-link` でリポジトリの外の out-link を作る、`NIX_DISK_IMAGE` をリポジトリの外にして `run-sekka-ibus-vm` で起動、ログインのユーザー、マスター辞書が見つかったことの確かめ方）、「入れる前の設定」（仮想環境の入力ソースの一覧と、使っている入力メソッドのフレームワークを記録する欄）、「確認の表」（id・手順・期待・合否・備考の5列。行は PLAN.md の Surface contract の Walkthrough の E9-1・SC4-1・SC4-2・SC4-3・SC5-1・SC5-2・SC5-3。残りの打鍵表の行 `kanji`・`kanJi`・`OkonaU`・`KAnji` + Ctrl-J を足してもよい）、「外す手順」（入力ソースから Sekka を外す、仮想環境を止める、ディスクのイメージと out-link を消す。作者の実デスクトップの設定には何も入らないことを書く）、「記録欄」（M029 の記録: 日付・確かめたコミット・`flake.lock` の nixpkgs の rev・仮想環境の ibus と GNOME の版・各行の合否は表に書く・PR のコメントの URL・気づいたこと）。期待は空のユーザー辞書の固定の語でなく「その時の第1候補（漢字）」の相対の書き方にし、学習の注を表の前に置く（LESSONS 024）。期待を書く前に、作った `master-dict.db` で `Kanji` + Ctrl-J の第1候補が 漢字 であることを確かめる（LESSONS 023。例: T004 のハーネスにこの辞書を置いて打つ、または `sekka-dict-tool` で引く）。注として「fcitx5 と IBus を同時に動かすと後から開いた方はユーザー辞書を開けず学習しない。知らせは M031」（SYNTHESIS User rulings R1）、「記録は手順書の記録欄と milestone の PR のコメントの両方に載せる」（LESSONS 023・024）を書く。
- 判断の禁止 N4（INTENT Prohibitions、criterion SC4）: Must not「手で入れる手順が、作者の実デスクトップの入力メソッドの設定を書き換えたまま戻せなくなる」。Detail「手確認の手順書は、入れる前の設定（入力ソース・使っているフレームワーク）を記録し、外す手順を含む」。手順は仮想環境の中だけで行い、ホストの `~/.config/ibus`・`~/.config/fcitx5`・dconf に触れる手順を書かない（N1・CHARTER veto）。
- 検査（`tools/tests/test_ibus_manual_check.py`、ルート CI の tools-tests が拾う。pytest と pyyaml だけで走る）: 手順書に「準備」「入れる前の設定」「確認の表」「外す手順」「記録欄」の節があること、確認の表に E9-1・SC4-1・SC4-2・SC4-3・SC5-1・SC5-2・SC5-3 の行が5列（合否と備考の列）であること、`NIX_DISK_IMAGE` と `nixosConfigurations.ibus-sekka-manual-check` と `run-sekka-ibus-vm` があること、記録欄に日付・コミット・ibus の版・GNOME の版・PR のコメントの欄があること、R1 の注（M031）があること、`nix/ibus-sekka-dev.nix`（または flake.nix）の SKK-JISYO.L の commit と SHA256 が `fcitx5-sekka/cmake/FetchSkkJisyo.cmake` と同じこと、`flake.nix` が2つの出力の名前を持つこと。記録欄の書き方は、この検査の抜き出しの規則に当たらない形にする（LESSONS 028）。
- `tools/tests/test_docs_pairs.py` の `SUBTREES` は変えない（ibus-sekka の日英の組の検査と `JA_ONLY` への手順書の追加は公開の M032）。

## Interface contract

- エンジンの成果物（T003 が作り、T004 と T005 が使う）:
  - crate: `ibus-sekka/Cargo.toml` の package `ibus-sekka`、実行ファイル `ibus-engine-sekka`。`ibus-sekka/` で `cargo build --release --locked` すると `ibus-sekka/target/release/ibus-engine-sekka` ができる。`sekka` への依存は `{ git = "https://github.com/YuSabo90002/libsekka", tag = "v0.19.0" }` で、モノレポではルートの `.cargo/config.toml` の `[patch]` で `libsekka/` になる
  - 起動: `ibus-engine-sekka --ibus`。IBus のバスを、環境変数 `IBUS_ADDRESS` → `IBUS_ADDRESS_FILE` が指すファイルの `IBUS_ADDRESS=` の行 → `$XDG_CONFIG_HOME/ibus/bus/` の下の machine-id とホストと表示番号の名前のファイル（`XDG_CONFIG_HOME` が無ければ `$HOME/.config`、`DISPLAY`・`WAYLAND_DISPLAY` が無ければ `unix-0`）の `IBUS_ADDRESS=` の行、の順で探してつなぎ、名前 `org.freedesktop.IBus.Sekka` を取り、`/org/freedesktop/IBus/Factory` に `org.freedesktop.IBus.Factory.CreateEngine` を出す。エンジンの名前は `sekka`。バスとの接続が切れたら終わる
  - component の雛形: `ibus-sekka/data/sekka.xml.in`。根の要素が `component` で、その `name` が `org.freedesktop.IBus.Sekka`、`exec` の要素は1行で中身がちょうど `@ENGINE_EXEC@ --ibus`、`engines` の下に `engine` が1つで、その `name` が `sekka`・`language` が `ja`・`layout` が `default`・`longname` が `Sekka`。使う側は文字列 `@ENGINE_EXEC@` を実行ファイルの絶対パスに置き換え、`sekka.xml` という名前で component のディレクトリに置く
  - 辞書: ユーザー辞書は `$XDG_DATA_HOME/fcitx5/sekka/user-dict.db`（`XDG_DATA_HOME` が無いか空なら `$HOME/.local/share`）。マスター辞書は相対パス（ディレクトリ `ibus-sekka` の下のファイル `master-dict.db`）を、`$XDG_DATA_HOME`、`$XDG_DATA_DIRS` の各要素（無いか空なら `/usr/local/share:/usr/share`）、ビルド時の環境変数 `IBUS_SEKKA_DATADIR`（`option_env!`、ビルドのときに与えられたときだけ）の順に探し、最初に見つかったものを開く。開けなければ無しで続ける
  - ログ: 標準エラーだけに出し、打鍵・プリエディット・確定の中身を含めない（パス・件数・失敗の種類は出してよい）

## Intent coverage

- SC4
- SC5

## Acceptance criteria

1. `nix build .#ibus-sekka-dev` が手元の木から通り（`[patch]` のまま、または Approach の代わりの形で。どれかを Log に記録）、出力に `libexec/ibus-engine-sekka`・`share/ibus/component/sekka.xml`（`exec` が出力の `libexec/ibus-engine-sekka --ibus`、engine `sekka`）・`share/ibus-sekka/master-dict.db`（`FetchSkkJisyo.cmake` と同じ commit と SHA256 の SKK-JISYO.L から作ったもの）がある。`meta.isIbusEngine` が true。
2. `nixosConfigurations.ibus-sekka-manual-check` の `config.system.build.vm` が評価でき（drvPath が出る）、GNOME と GDM、IBus の `engines` に ibus-sekka-dev、hostName `sekka-ibus`、一般ユーザー、メモリ 4096 を持つ。devShell に qemu は入らず、`flake.lock` は変わらない。
3. SC4・E9（held-out の辺で、裁定は「入れた直後の最初の起動で、入力ソースの一覧に Sekka が出て `Kanji` + Ctrl-J → 漢字、Enter で確定になること。検証役は手で確かめる環境に届かないので、作者が手確認の手順書の記録欄に書いた結果を証拠にする。環境は GNOME と IBus を有効にした NixOS の仮想環境」）: `ibus-sekka/docs/manual-check.md` が、準備（仮想環境の作り方と起動、`NIX_DISK_IMAGE` をリポジトリの外に）と、確認の表の行 E9-1（入れた直後の最初の起動で一覧に Sekka）・SC4-1（追加して Super+Space で切り替え）・SC4-2（テキストエディタで `Kanji` + Ctrl-J → その時の第1候補の 漢字）・SC4-3（Enter で 漢字 が確定してから改行が1つ）と、M029 の記録欄（日付・コミット・nixpkgs の rev・ibus と GNOME の版・PR のコメント）を持つ。各行の合否の欄は空で、作者が埋める。
4. SC5: 同じ手順書の確認の表に、テキストエディタでプリエディットが無いときの SC5-1（Enter で改行）・SC5-2（BackSpace で1文字消える）・SC5-3（Ctrl-A で全選択）の行があり、期待が「Sekka を使わないときと同じ」になっている。
5. N4: 手順書に「入れる前の設定」（入力ソースの一覧と使っているフレームワークの記録）と「外す手順」（入力ソースを外す、仮想環境を止めてディスクのイメージと out-link を消す）があり、ホストの `~/.config/ibus`・`~/.config/fcitx5`・dconf に触れる手順が無い。R1 の注（fcitx5 と同時に動かすと後から開いた方は学習しない、知らせは M031）がある。
6. `tools/tests/test_ibus_manual_check.py` が AC3〜5 の構造と SKK-JISYO.L の固定値の一致と flake の出力の名前を確かめて緑。`tools/tests` の全体も緑。

## Verify

```bash
set -e
out="$(nix build .#ibus-sekka-dev --no-link --print-out-paths)"
test -x "$out/libexec/ibus-engine-sekka"
test -s "$out/share/ibus-sekka/master-dict.db"
python3 -c "import sys, xml.etree.ElementTree as E; out = sys.argv[1]; r = E.parse(out + \"/share/ibus/component/sekka.xml\").getroot(); assert r.findtext(\"exec\").strip() == out + \"/libexec/ibus-engine-sekka --ibus\", r.findtext(\"exec\"); assert [e.findtext(\"name\") for e in r.findall(\"engines/engine\")] == [\"sekka\"]" "$out"
test "$(nix eval --raw .#packages.x86_64-linux.ibus-sekka-dev.meta.isIbusEngine --apply 'x: if x then "yes" else "no"')" = yes
nix eval --raw .#nixosConfigurations.ibus-sekka-manual-check.config.system.build.vm.drvPath
test "$(nix eval --raw .#nixosConfigurations.ibus-sekka-manual-check.config.networking.hostName)" = sekka-ibus
git diff --quiet 01c61ac02b12f07c6db24cb75b5799e27c591f58 -- flake.lock
nix develop --command python3 -m pytest -p no:cacheprovider tools/tests/test_ibus_manual_check.py tools/tests
```

Heavy: yes

## Log

- 2026-12-19 — created by planner
- 2026-12-19 — build_T005: 実装。Nix の組み方は主案の `[patch]` のまま（postPatch の書き換えも impure の包みも使っていない）。`ibus-sekka/Cargo.lock` の sekka は path の項（source なし）なので `cargoLock` の vendoring は取りに行かず、ルートの `.cargo/config.toml` の `[patch]` が `/build/source/libsekka` を使って通った（ログ「Compiling sekka v0.19.0 (/build/source/libsekka)」）。Rust は dev shell と同じ fenix の toolchain を `makeRustPlatform` で使う。`nix/ibus-sekka-dev.nix`: ソースは `lib.fileset` で libsekka の Cargo.toml・Cargo.lock・src・bin・benches・examples、ibus-sekka の Cargo.toml・Cargo.lock・src・data・LICENSE、`.cargo/config.toml` に絞る。`cargoRoot`・`buildAndTestSubdir` = ibus-sekka、`env.IBUS_SEKKA_DATADIR = $out/share`、実行ファイルを `libexec/` へ移し、`sekka.xml.in` の `<exec>@ENGINE_EXEC@ --ibus</exec>` だけを置き換えて `share/ibus/component/sekka.xml` に置き、手元の libsekka から別の derivation で作った `sekka-dict-tool` で SKK-JISYO.L（FetchSkkJisyo.cmake と同じ commit・SHA256 の fetchurl）から `share/ibus-sekka/master-dict.db` を作る（175789 見出し）。`share/doc/ibus-sekka/DICTIONARY`・`LICENSE`、`meta.isIbusEngine = true`、license は gpl3Plus と gpl2Plus。`nix/ibus-sekka-manual-check-vm.nix`: GDM・GNOME・`i18n.inputMethod`（ibus、engines = [ ibus-sekka-dev ]）・hostName sekka-ibus・ユーザー sekka（isNormalUser、initialPassword sekka）・gnome-text-editor・vmVariant の memorySize 4096 と cores 2・stateVersion 26.05。`flake.nix` に `packages.x86_64-linux.ibus-sekka-dev` と `nixosConfigurations.ibus-sekka-manual-check`（specialArgs でパッケージを渡す）を足しただけで、devShell・inputs・flake.lock は変えていない。評価: vm の drvPath `/nix/store/128awlxm6wb3jl8s03vw50k3gahq37g6-nixos-vm.drv`、system.name sekka-ibus（起動のスクリプトは `bin/run-sekka-ibus-vm`）、仮想環境の ibus 1.5.33・gnome-shell 49.4。仮想環境全体はビルドも起動もしていない。LESSONS 023 の確かめ: 作った master-dict.db で `cargo run --example inspect-candidates -- <db> Kanji` を打ち、commit display と第1候補が 漢字 だった。辞書の経路（SYNTHESIS Still unknown）: NixOS の `ibus-with-plugins` のラッパーが ibus-daemon に `XDG_DATA_DIRS` の先頭 `$out/share`（engines の share を buildEnv で合わせたもの）を足すので、`XDG_DATA_DIRS` の側で見つかる見込み（推論。仮想環境では未確認）。手順書の準備 5 に `journalctl --user -b | grep 'ibus-engine-sekka:'` で「master dictionary: <パス>」の行を見る確かめ方と記録欄を書いた。手順書 `ibus-sekka/docs/manual-check.md`（準備・入れる前の設定・確認の表 E9-1/SC4-1〜3/SC5-1〜3 の5列で合否と備考は空・外す手順・記録欄、学習の注と R1 の注、記録は手順書と PR のコメントの両方）と `tools/tests/test_ibus_manual_check.py`（17件）を足した。任意の打鍵表の行（kanji など）は期待を libsekka で確かめていないので足していない。Verify（`dispatch_driver.py verify --task-id T005`）: status pass、exit 0、tools/tests 422 passed。
- 2026-12-19 — orchestrator Verify (sidecar gsd-path-verify/task-t005-verify): pass, exit 0; output tail:
  ```
  tools/tests/test_libsekka_flake.py .....                                 [ 50%]
  tools/tests/test_mirror.py ................                              [ 54%]
  tools/tests/test_package_deps.py .............                           [ 57%]
  tools/tests/test_public_workflows.py ................................... [ 65%]
  ....                                                                     [ 66%]
  tools/tests/test_readme_install.py ..................................... [ 75%]
  .....                                                                    [ 76%]
  tools/tests/test_windows_dictionary.py ........                          [ 78%]
  tools/tests/test_windows_installer.py .........................          [ 84%]
  tools/tests/test_windows_public_workflows.py .....................       [ 89%]
  tools/tests/test_windows_publish.py ....                                 [ 90%]
  tools/tests/test_windows_readme.py ..................................... [ 99%]
  ...                                                                      [100%]
  
  ============================= 422 passed in 3.57s ==============================
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t005-verify' is dirty
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t005-verify' is dirty
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t005-verify' is dirty
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t005-verify' is dirty
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t005-verify' is dirty
  ```
