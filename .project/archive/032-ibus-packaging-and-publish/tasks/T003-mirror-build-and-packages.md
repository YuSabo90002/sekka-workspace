---
id: T003
title: ミラーの木を公開 libsekka v0.19.1 で単独にビルドし、deb（Ubuntu 26.04）・rpm（Fedora 44・45）を nFPM で作って新しいコンテナに入れて確かめる（アイコンと component の公開 URL を含む）
wave: 1
deps: [T001]
status: done
agent: build_T003
base: 3f3d3ba935cb8c75ae9ccad5e86c38d9efa7908c
worktree: null
task_branch: null
files:
  - ibus-sekka/packaging/nfpm.yaml
  - ibus-sekka/packaging/build-packages.sh
  - ibus-sekka/packaging/check-installed.sh
  - ibus-sekka/DICTIONARY
  - ibus-sekka/data/sekka.xml.in
  - ibus-sekka/data/icons/ibus-sekka.svg
  - ibus-sekka/.gitignore
  - ibus-sekka/rust-toolchain.toml
  - e2e-ibus/conftest.py
  - tools/ibus_packages.sh
  - tools/tests/test_ibus_packaging.py
  - tools/tests/test_icon.py
---

# T003 — ミラーの木を公開 libsekka v0.19.1 で単独にビルドし、deb（Ubuntu 26.04）・rpm（Fedora 44・45）を nFPM で作って新しいコンテナに入れて確かめる（アイコンと component の公開 URL を含む）

## Context

歩く骨組みの中心: 公開ミラーの木（`ibus-sekka/` の中身だけ。ルートの `.cargo/config.toml` の `[patch]` は無い）が、`cargo update --workspace` で lock を解き直した後に `--locked` で fmt・clippy・build・test を通り（SYNTHESIS wave-1 blocker (1)、E5。windows-sekka と同じ扱い、LESSONS 028）、fcitx5-sekka の型（`fcitx5-sekka/packaging/build-packages.sh`・`nfpm.yaml`、rustup と nFPM を SHA256 で固定、`ubuntu:26.04`・`fedora:44`・`fedora:45` のコンテナ）に倣って deb と rpm を作り、新しいコンテナに入れると実行ファイル・component・マスター辞書・アイコンが置かれ、ibus が component を読む（blocker (3)、E7・E8、SC3 の rpm の確かめの中身）。INTENT の裁定: 実行ファイルは両方 `/usr/libexec/ibus-engine-sekka`（計画の前に ubuntu:26.04 で ibus-anthy 1.5.18-2 が `/usr/libexec/ibus-engine-anthy`・`/usr/share/ibus/component/anthy.xml` を持つことを確かめた、PLAN.md「決めたこと」）、マスター辞書は ibus-sekka 自身のパッケージ（`/usr/share/ibus-sekka/master-dict.db`、0444、公開 libsekka のタグの `sekka-dict-tool` で作る）、アイコンは fcitx5-sekka と同じ絵の SVG を置いて component の `<icon>` に絶対パス、component の `<homepage>` は公開 URL。ibus-sekka は libsekka を rlib で静的にリンクするので、libsekka・fcitx5-sekka のパッケージには依存しない。この task は T001（依存のタグ `v0.19.1`）の land と H1（公開 libsekka v0.19.1）の後に走る。

## Approach

- 置き場所（INTENT Constraints）: パッケージの定義と、コンテナの中で走るスクリプトは公開サブツリーの `ibus-sekka/packaging/`（コメントは英語）、手元からコンテナを回す道具は `tools/ibus_packages.sh`（公開しない、コメントは日本語でよい）。`.github/ci/` には足さない。
- `ibus-sekka/packaging/build-packages.sh <out-dir>`: ibus-sekka の根から、使い捨てのコンテナの中で root として走る（それ以外では何も入れずに止まる、fcitx5-sekka と同じ守り）。対応は ubuntu 26.04・fedora 44・fedora 45 だけ。Rust 1.100.1 を rustup（版と SHA256 を固定、fcitx5-sekka と同じ値）で入れ、`RUSTUP_TOOLCHAIN` を明示する。`cargo update --workspace` の後に `cargo build --release --locked`（モノレポの path の `sekka` の項に頼らない、E5）。`sekka-dict-tool` は `Cargo.toml` の依存の行から読んだタグの公開 libsekka から作る（例 `cargo install --git https://github.com/YuSabo90002/libsekka --tag <タグ> --bin sekka-dict-tool --locked --root <作業場所>`）。SKK-JISYO.L はこのスクリプトの `SKKJISYO_COMMIT="<40桁>"`・`SKKJISYO_SHA256="<64桁>"` の2行（`fcitx5-sekka/cmake/FetchSkkJisyo.cmake` と同じ値）で取って確かめる。component は `ibus-sekka/data/sekka.xml.in` の `@ENGINE_EXEC@` を `/usr/libexec/ibus-engine-sekka`、`@ENGINE_ICON@` を `/usr/share/ibus-sekka/icons/ibus-sekka.svg` に置き換えて作る。nFPM（版と SHA256 を固定）で `<out-dir>` にちょうど1つのファイル（Interface contract のファイル名、deb の名前にチルダを入れない）を書き、段に置いたファイルとパッケージの中身が一致することを確かめる（fcitx5-sekka の (7) と同じ）。ソースの木には書かない（ビルドは作業場所へ）。
- `ibus-sekka/packaging/nfpm.yaml`: name `ibus-sekka`、license `GPL-3.0-or-later AND GPL-2.0-or-later`、homepage は公開 URL、description に辞書の出どころとライセンスの告知の場所。中身は Interface contract の置き場所（マスター辞書は `mode: 0444`）。依存は deb・rpm とも `ibus` だけ（libsekka・fcitx5-sekka に依存しない、E7）。
- `ibus-sekka/packaging/check-installed.sh <package-file>`: 同じイメージの新しいコンテナの中で root として、パッケージ管理（`apt-get install -y ./x.deb` か `dnf install -y ./x.rpm`）で入れ、(a) Interface contract の置き場所のファイルがすべて在り、実行ファイルが実行でき（`ibus-engine-sekka --help` が 0）、マスター辞書が 0444、(b) `/usr/share/ibus/component/sekka.xml` の `<exec>` が `/usr/libexec/ibus-engine-sekka --ibus`、`<icon>` が在るファイルの絶対パス、`<homepage>` が公開 URL、`<version>` が Cargo.toml の版、(c) ibus が component を読む（`ibus write-cache` の後の `ibus read-cache` などに engine `sekka` と icon のパスが出る。daemon を起こさずに読めない場合は NEEDS-ORCHESTRATOR で止まり、読み方を諮る）を確かめ、どれかが違えば 0 以外で終わる。公開 release の install-check のジョブ（T005）もこれを呼ぶ。
- `tools/ibus_packages.sh`（モノレポの根で、ホストから）: コンテナのエンジンは `SEKKA_CONTAINER_ENGINE`（既定は docker、無ければ podman）。この host の rootless podman では ubuntu:26.04 の `apt-get update` が落ちることを計画で確かめた（PLAN.md「決めたこと」）。ミラーの木（`git ls-files -co --exclude-standard ibus-sekka` で取った `ibus-sekka/` の中身だけ、ルートの `.cargo/` は無い）をリポジトリの外の一時の場所に作り、3つのイメージで新しいコンテナごとに `build-packages.sh` を走らせ、できた各パッケージを同じイメージの別の新しいコンテナで `check-installed.sh` に通す。パッケージはリポジトリの外の一時の場所に書き、最後に一覧を出す。どれかが落ちれば 0 以外。
- `ibus-sekka/data/sekka.xml.in`: `<homepage>` を `https://github.com/YuSabo90002/ibus-sekka` に替え、`<engine>` に `<icon>@ENGINE_ICON@</icon>` を足す。`<exec>@ENGINE_EXEC@ --ibus</exec>` と `<version>0.1.0</version>` の行の形は変えない（T001 の `bump_version.py` が読む）。モノレポの URL を残さない（E8）。
- `e2e-ibus/conftest.py`: component を作るところ（今は `@ENGINE_EXEC@` だけを置き換える）で `@ENGINE_ICON@` もリポジトリの `ibus-sekka/data/icons/ibus-sekka.svg` の絶対パスに置き換える。ほかのハーネスの振る舞いは変えない（CLAUDE.md「E2E の安全」）。
- `ibus-sekka/data/icons/ibus-sekka.svg`: `fcitx5-sekka/data/icons/fcitx-sekka.svg` の1バイトも違わない写し（fcitx5-sekka は変えない）。`tools/tests/test_icon.py` に、この3つ目の写しが同じであることと、component・nfpm.yaml がそれを指すことを足す。
- `ibus-sekka/DICTIONARY`: 辞書の出どころとライセンスの告知（`nix/ibus-sekka-dev.nix` の `dictionaryNotice` と同じ内容で、"development build" の語を外し、commit を書く）。公開リポジトリの根に出る（N2）。パッケージは `/usr/share/doc/ibus-sekka/DICTIONARY` に、`ibus-sekka/LICENSE` は `/usr/share/doc/ibus-sekka/LICENSE` に入れる。
- `ibus-sekka/rust-toolchain.toml`: channel `1.100.1`、components `clippy`・`rustfmt`（ルートの `rust-toolchain.toml` と同じ版。Windows の target は入れない）。`ibus-sekka/.gitignore`: `/target` と `/result`。
- `tools/tests/test_ibus_packaging.py`（静的、ネットワークも docker も使わない。ルート CI の tools-tests で走る）: E7（nfpm.yaml の deb と rpm の中身の置き場所・0444・`/usr/share/doc/ibus-sekka/` の LICENSE と DICTIONARY・依存が `ibus` だけで libsekka・fcitx5-sekka を含まない、build-packages.sh の対応イメージ・ファイル名・`cargo update --workspace` が `--locked` の段より前・SKK-JISYO.L の固定が FetchSkkJisyo.cmake と同じ）と E8（`ibus-sekka/data/sekka.xml.in` の `<version>` が Cargo.toml の版、`<homepage>` が公開 URL、`sekka-workspace` の URL が無い、`<icon>@ENGINE_ICON@</icon>`）を縛る。
- 公開サブツリーのコメントは英語。コミットしない。試しのファイルを作業ツリーに残さない（LESSONS 030）。コンテナとパッケージの生成物はリポジトリの外に置き、終わったら消す。

## Interface contract

<!-- C2: パッケージ・component・アイコン・辞書の告知（T003 が定める。T004・T005・T006・T007・T008 が使う） -->

- 入る先（deb・rpm 共通、Nix では `/usr` を `$out` に読み替える）: 実行ファイル `/usr/libexec/ibus-engine-sekka`、component `/usr/share/ibus/component/sekka.xml`、マスター辞書 `/usr/share/ibus-sekka/master-dict.db`（0444）、アイコン `/usr/share/ibus-sekka/icons/ibus-sekka.svg`、`/usr/share/doc/ibus-sekka/LICENSE`、`/usr/share/doc/ibus-sekka/DICTIONARY`。依存は `ibus` だけ。
- component の雛形 `ibus-sekka/data/sekka.xml.in`: `<exec>@ENGINE_EXEC@ --ibus</exec>`、`<engine>` の中の `<icon>@ENGINE_ICON@</icon>`、`<version>X.Y.Z</version>`（Cargo.toml の版）、`<homepage>https://github.com/YuSabo90002/ibus-sekka</homepage>`。作る側は `@ENGINE_EXEC@` を実行ファイルの絶対パス、`@ENGINE_ICON@` をアイコンの絶対パスに置き換える。アイコンの元は `ibus-sekka/data/icons/ibus-sekka.svg`、辞書の告知の元は `ibus-sekka/DICTIONARY`。
- SKK-JISYO.L の固定: `ibus-sekka/packaging/build-packages.sh` の行 `SKKJISYO_COMMIT="<40桁の16進>"` と `SKKJISYO_SHA256="<64桁の16進>"`（`fcitx5-sekka/cmake/FetchSkkJisyo.cmake` と同じ値）。
- `bash packaging/build-packages.sh <out-dir>`: ibus-sekka の根から、`ubuntu:26.04`・`fedora:44`・`fedora:45` の使い捨てのコンテナの中で root として走り、`<out-dir>` にちょうど1つ `ibus-sekka_<版>-1.ubuntu26.04_amd64.deb`（中の release は `1~ubuntu26.04`）か `ibus-sekka-<版>-1.fc<NN>.x86_64.rpm` を書く。`<版>` は Cargo.toml の `[package]` の `version`。
- `bash packaging/check-installed.sh <package-file>`: ibus-sekka の根から、同じイメージの新しいコンテナの中で root として走り、入れて確かめ、すべて合えば 0。
- `bash tools/ibus_packages.sh`: モノレポの根で、`SEKKA_CONTAINER_ENGINE`（docker か podman）で上の2つを3つのイメージで回す。

## Intent coverage

- SC3

## Acceptance criteria

1. SC3・E7（held-out、裁定は「deb と rpm の中身: 実行ファイルは両方 `/usr/libexec/ibus-engine-sekka`、component は `/usr/share/ibus/component/sekka.xml` で `<exec>` と `<icon>` が入る先の絶対パス、マスター辞書は `/usr/share/ibus-sekka/master-dict.db`（0444）、`LICENSE` と辞書の告知は `/usr/share/doc/ibus-sekka/`。fcitx5-sekka と libsekka のパッケージには依存しない。`tools/tests/` のパッケージの定義の検査と、公開 CI のコンテナでの入れた確かめで縛る」）: `tools/tests/test_ibus_packaging.py` が nfpm.yaml と build-packages.sh の形を確かめて緑で、`SEKKA_CONTAINER_ENGINE=docker bash tools/ibus_packages.sh` が ubuntu:26.04 の deb と fedora:44・fedora:45 の rpm を作り、それぞれ新しいコンテナに入れて、置き場所・0444・`<exec>`・`<icon>` の在るパス・ibus が component を読むことを確かめて 0 で終わる。
2. SC3・E8（held-out、裁定は「component の `<version>` と `<homepage>`（公開 `ibus-sekka` の URL）は Cargo の版と公開の URL に一致し、モノレポの URL は残らない。`tools/tests/` の component の検査で縛る」）: `tools/tests/test_ibus_packaging.py` が `ibus-sekka/data/sekka.xml.in` の `<version>` が Cargo.toml の版、`<homepage>` が `https://github.com/YuSabo90002/ibus-sekka`、`sekka-workspace` の URL が無いことを確かめて緑。`tools/tests/test_icon.py` が `ibus-sekka/data/icons/ibus-sekka.svg` が fcitx5-sekka の SVG と同じことを確かめて緑。
3. SC3: ミラーの木（`ibus-sekka/` の中身だけ）で `cargo update --workspace` の後、Cargo.lock の `sekka` の source が `git+https://github.com/YuSabo90002/libsekka?tag=v0.19.1` で、`--locked` の fmt・clippy・test が通る。隔離した ibus-daemon の歩く骨組みの E2E（`e2e-ibus/test_walking_skeleton.py`）が新しい component の雛形で緑。

## Verify

```bash
nix develop --command bash -c 'set -e
python3 -m pytest -p no:cacheprovider tools/tests/test_ibus_packaging.py tools/tests/test_icon.py
M="$(mktemp -d)"
git ls-files -co --exclude-standard ibus-sekka | tar -cf - -T - | tar -x -C "$M"
test ! -e "$M/.cargo"
(cd "$M/ibus-sekka" && cargo update --workspace && grep -qF "git+https://github.com/YuSabo90002/libsekka?tag=v0.19.1" Cargo.lock && cargo fmt --check && cargo clippy --locked --all-targets -- -D warnings && cargo test --locked)
rm -rf "$M"
(cd libsekka && cargo build --release --bin sekka-dict-tool)
(cd ibus-sekka && cargo build --release --locked)
(cd e2e-ibus && python3 -m pytest -p no:cacheprovider -n auto test_walking_skeleton.py)
python3 -m pytest -p no:cacheprovider tools/tests' && SEKKA_CONTAINER_ENGINE=docker bash tools/ibus_packages.sh
```

Heavy: yes

## Log

- 2026-12-22 — created by planner
- 2026-12-22 — coder: 実装した。`ibus-sekka/packaging/{nfpm.yaml,build-packages.sh,check-installed.sh}`、`ibus-sekka/{DICTIONARY,.gitignore,rust-toolchain.toml}`、`ibus-sekka/data/icons/ibus-sekka.svg`（fcitx5 の SVG と同じバイト列）、`ibus-sekka/data/sekka.xml.in`（`<homepage>` を公開 URL、`<icon>@ENGINE_ICON@</icon>`）、`e2e-ibus/conftest.py`（`@ENGINE_ICON@` の置き換え）、`tools/ibus_packages.sh`、`tools/tests/test_ibus_packaging.py`、`tools/tests/test_icon.py`。build-packages.sh の nFPM の展開は rootless のコンテナでも通るよう `tar --no-same-owner` にした。component の置き換えは要素の中だけ（コメントの説明文は残す）。
- 2026-12-22 — coder: dispatch_driver verify は exit 100（証拠ではない）。`nix develop` の段は全部緑: test_ibus_packaging.py・test_icon.py 23 passed、ミラーの木で `cargo update --workspace` 後に lock の `sekka` が `git+https://github.com/YuSabo90002/libsekka?tag=v0.19.1`、fmt・clippy `--locked`・test 86 passed、test_walking_skeleton.py 2 passed、tools/tests 474 passed。落ちたのは `SEKKA_CONTAINER_ENGINE=docker bash tools/ibus_packages.sh` の ubuntu:26.04 の `apt-get update`（`E: setgroups 65534 failed` … `E: Method http has died unexpectedly!`）。この host の `docker` は Podman 6.2.1 の shim（`docker version` が「Client: Podman Engine」、`rootless: true`、`/var/run/docker.sock` も `/etc/subuid` も無く、uid_map は `0 1000 1` の1行だけ）で、PLAN.md「決めたこと」の「docker（root の daemon）」は今の host には当てはまらない。別に手で試したこと: fedora:44 の build-packages.sh は rootless でも 0 で終わり `ibus-sekka-0.1.0-1.fc44.x86_64.rpm` を書いた（段とパッケージの中身の一致の確かめを含む）。その rpm の `dnf install` は ibus の依存（polkit・cups-filesystem・geoclue2）の展開で `cpio: chown failed` になり transaction が落ちた。`rpm -i --nodeps` で入れて dnf の段だけ飛ばした check-installed.sh は 0（depends は `ibus`、`--help` は 0、辞書は 0444、exec・icon・homepage・version が合い、daemon なしの `ibus write-cache`・`ibus read-cache` に engine `sekka` と icon のパスが出た）。試しのコンテナの生成物は消した。
- NEEDS-ORCHESTRATOR: Verify の最後の `SEKKA_CONTAINER_ENGINE=docker bash tools/ibus_packages.sh` は、この host の `docker` が `/etc/subuid` の無い rootless podman なので（apt が利用者を切り替えられず、dnf も ibus の依存の chown で落ちる）この環境では通せない。どうするか — readings: (1) root の docker の daemon か `/etc/subuid`・`/etc/subgid` を設けた podman を host に用意して Verify を再実行する（host の設定の変更で、作者の操作が要る）、(2) コンテナの段の証拠を公開 release の install-check のジョブ（T005、GitHub Actions の root の docker）に移すよう Verify を改める（計画の変更）。
- 2026-12-22 — orchestrator Verify (sidecar gsd-path-verify/task-t003-verify): fail, exit 100; output tail:
  ```
     Compiling zbus_names v4.3.5
     Compiling zbus_macros v5.19.0
     Compiling zbus v5.19.0
     Compiling ibus-sekka v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t003-verify/ibus-sekka)
      Finished `release` profile [optimized] target(s) in 10.36s
  E: setgroups 65534 failed - setgroups (1: Operation not permitted)
  E: setegid 65534 failed - setegid (22: Invalid argument)
  E: seteuid 42 failed - seteuid (22: Invalid argument)
  E: setgroups 0 failed - setgroups (1: Operation not permitted)
  rm: cannot remove '/var/cache/apt/archives/partial/*.deb': Permission denied
  W: chown to _apt:root of directory /var/lib/apt/lists/partial failed - SetupAPTPartialDirectory (22: Invalid argument)
  W: chown to _apt:root of directory /var/lib/apt/lists/auxfiles failed - SetupAPTPartialDirectory (22: Invalid argument)
  E: setgroups 65534 failed - setgroups (1: Operation not permitted)
  E: setegid 65534 failed - setegid (22: Invalid argument)
  E: seteuid 42 failed - seteuid (22: Invalid argument)
  E: setgroups 0 failed - setgroups (1: Operation not permitted)
  E: Method gave invalid 400 URI Failure message: Failed to setgroups - setgroups (1: Operation not permitted)
  E: Method gave invalid 400 URI Failure message: Failed to setgroups - setgroups (1: Operation not permitted)
  E: Method http has died unexpectedly!
  E: Sub-process http returned an error code (112)
  ```
- 2026-12-22 — orchestrator: 失敗の原因は host の環境（このセッションの包みの中から走らせた `podman unshare` が、subuid の見えない1対1の uid 対応で pause プロセスを作り直し、利用者の端末の podman がそれを使い回した）。製品の不具合ではない。この試みは許可の付け直し（--reauthorize）ができなかった（pin した runtime の activate-task は dispatch の ledger に起動を記録しない）ので、deactivate して full retry にする。同じ差分を新しい base で取り直し、利用者の端末で `podman system migrate` の後に finish を流す。
- 2026-12-22 — orchestrator Verify (sidecar gsd-path-verify/task-t003-verify): fail, exit 1; output tail:
  ```
     Compiling memchr v2.8.0
     Compiling fxhash v0.2.1
     Compiling encoding_rs v0.8.41
     Compiling crossbeam-epoch v0.9.18
     Compiling syn v3.0.6
     Compiling syn v2.0.117
     Compiling parking_lot_core v0.8.6
     Compiling fs2 v0.4.3
     Compiling memmap2 v0.9.11
     Compiling parking_lot v0.11.2
     Compiling sled v0.34.7
     Compiling serde_derive v1.0.228
     Compiling multiversion-macros v0.9.0
     Compiling multiversion v0.9.0
     Compiling sekka v0.19.1 (/tmp/ibus-sekka-pkg.gFpcjl/cargo/git/checkouts/libsekka-dcd865d0c1e9a476/b116cbf)
      Finished `release` profile [optimized] target(s) in 5.09s
    Installing /tmp/ibus-sekka-pkg.gFpcjl/dict-tool/bin/sekka-dict-tool
     Installed package `sekka v0.19.1 (https://github.com/YuSabo90002/libsekka?tag=v0.19.1#b116cbf4)` (executable `sekka-dict-tool`)
  warning: be sure to add `/tmp/ibus-sekka-pkg.gFpcjl/dict-tool/bin` to your PATH to be able to run the installed binaries
  check-installed.sh: /usr/share/doc/ibus-sekka/LICENSE is not installed
  ```
- 2026-12-22 — orchestrator: 上の失敗は製品のスクリプトの漏れ。コンテナは動き（利用者の端末で `podman system migrate` の後）、ubuntu:26.04 の deb の作成と `apt-get install` までは通った。ubuntu のイメージは minimized で dpkg が `/usr/share/doc/*` を落とすため LICENSE が入らない。fcitx5-sekka の `.github/ci/packages.sh:133-135` と同じく、`ibus-sekka/packaging/check-installed.sh` の ubuntu の枝に `rm -f /etc/dpkg/dpkg.cfg.d/excludes`（と英語のコメント）を足した。serial なので同じ base で finish を流し直す。
- 2026-12-22 — orchestrator Verify (sidecar gsd-path-verify/task-t003-verify): pass, exit 0; output tail:
  ```
  [227/243] Installing ibus-sekka-0:0.1.0 100% | 628.5 MiB/s |  40.9 MiB |  00m00s
  [228/243] Installing ibus-setup-0:1.5.3 100% |  17.0 MiB/s | 191.6 KiB |  00m00s
  [229/243] Installing libcanberra-gtk3-0 100% |   6.9 MiB/s |  77.9 KiB |  00m00s
  [230/243] Installing libheif-ffmpeg-0:1 100% |   0.0   B/s |  32.7 KiB |  00m00s
  [231/243] Installing intel-mediasdk-0:2 100% | 874.0 MiB/s |  24.5 MiB |  00m00s
  [232/243] Installing intel-vpl-gpu-rt-0 100% | 685.5 MiB/s |  11.7 MiB |  00m00s
  [233/243] Installing libcanberra-backen 100% |   0.0   B/s |  35.8 KiB |  00m00s
  [234/243] Installing libcanberra-backen 100% |   0.0   B/s |  23.7 KiB |  00m00s
  [235/243] Installing python-unversioned 100% |  41.4 KiB/s | 424.0   B |  00m00s
  [236/243] Installing tinysparql-0:3.12. 100% | 151.7 MiB/s |   2.6 MiB |  00m00s
  [237/243] Installing libcanberra-backen 100% |   0.0   B/s |  23.7 KiB |  00m00s
  [238/243] Installing exiv2-0:0.28.9-1.f 100% | 612.5 MiB/s |  12.2 MiB |  00m00s
  [239/243] Installing urw-base35-d050000 100% |   0.0   B/s |  85.4 KiB |  00m00s
  [240/243] Installing urw-base35-standar 100% |   0.0   B/s |  66.0 KiB |  00m00s
  [241/243] Installing icu-tzdata-0:2026f 100% | 586.0 MiB/s |   1.2 MiB |  00m00s
  [242/243] Installing adwaita-mono-fonts 100% | 696.8 MiB/s |   5.6 MiB |  00m00s
  [243/243] Installing adwaita-sans-fonts 100% |   5.5 MiB/s |   1.7 MiB |  00m00s
  Warning: skipped OpenPGP checks for 1 package from repository: @commandline
  Complete!
  usage: ibus-engine-sekka --ibus  (started by ibus-daemon)
  ```
