---
id: T006
title: 公開2リポジトリの README 日英にインストールの節を足し、PUBLISHING.md にリリースの手順を足す
wave: 3
deps: [T001, T002, T003, T005]
status: done
agent: build_t006
base: 2a46b5b327ea28a1f07c708fa58bfdf49f30a6af
worktree: null
task_branch: null
files:
  - libsekka/README.md
  - libsekka/README.en.md
  - fcitx5-sekka/README.md
  - fcitx5-sekka/README.en.md
  - PUBLISHING.md
  - tools/tests/test_readme_install.py
---

# T006 — 公開2リポジトリの README 日英にインストールの節を足し、PUBLISHING.md にリリースの手順を足す

## Context

利用者に見える入口は公開リポジトリの README のインストールの節である（INTENT SC7）。今の README は「依存」「ビルド」（`cargo cinstall` と cmake）だけで、Nix・NixOS・Cachix・GitHub Release の成果物の説明が無い。SYNTHESIS「Nix の利用者への Cachix の案内」: flake に `nixConfig.extra-substituters` は書かず、README で `cachix use sekka` と、NixOS の `nix.settings.substituters`・`nix.settings.trusted-public-keys` の例を示し、「その公開鍵で署名されたものを入れることになる」と一言添える。`trusted-users`・`accept-flake-config` は勧めない（N6）。NixOS の設定例は `i18n.inputMethod.fcitx5.addons = [ sekka.packages.x86_64-linux.default ];`。`inputs.nixpkgs.follows` で利用者の nixpkgs に揃えるとキャッシュが効かず手元でビルドが走ることを書く。Debian 系・Red Hat 系は裁定 (A)（Ubuntu 26.04 LTS の .deb、Fedora 44・45 の .rpm）で、対応しない版は理由とともに書く（N8）。また、公開 libsekka の `v0.11.0` には flake が無いので、fcitx5-sekka の flake.lock はリリースの手作業（libsekka を公開しタグを push → モノレポで `nix flake lock` → コミット → fcitx5-sekka を公開）で作る。この段を `PUBLISHING.md` に足す（INTENT C5、ユーザーの裁定「1. (a)」）。

## Approach

- 4つの README の、既存の「依存」の節の前（`## 依存`／`## Dependencies`、libsekka は `## ビルド`／`## Building` の前）に「インストール」の節（`## インストール`／`## Installation`）を足す。既存の節の文面は変えない（追記だけ。ただし fcitx5-sekka の README には辞書のライセンスの記述が無いので、`## ライセンス`／`## License` に辞書データ（SKK-JISYO.L、GPL-2.0 以降）の一文を足す: N3）。
- 書く内容（fcitx5-sekka を主に、libsekka は libsekka 単体の分）: Nix flake での入れ方（`nix profile install github:YuSabo90002/fcitx5-sekka`、新しい Nix では `nix profile add` でもよいこと、`nix build github:YuSabo90002/fcitx5-sekka`、libsekka は `github:YuSabo90002/libsekka`）、x86_64-linux だけであること、NixOS の flake の設定例（`inputs.sekka.url = "github:YuSabo90002/fcitx5-sekka";` と `i18n.inputMethod.fcitx5.addons = [ sekka.packages.x86_64-linux.default ];`）、Cachix（`cachix use sekka`、または NixOS の `nix.settings.substituters = [ "https://sekka.cachix.org" ];` と `nix.settings.trusted-public-keys`。公開鍵の値はキャッシュの作成後に `https://sekka.cachix.org` に表示されるものを使うよう書き、README に鍵の値を推測で書かない）、キャッシュが効く条件（`inputs.sekka.inputs.nixpkgs.follows` で nixpkgs を差し替えるとキャッシュが効かず手元で Rust と辞書のビルドが走る）、Debian 系・Red Hat 系（GitHub Release から自分の版のパッケージを取り、`sudo apt install ./libsekka_….deb ./fcitx5-sekka_….deb`・`sudo dnf install ./libsekka-….rpm ./fcitx5-sekka-….rpm`、`sha256sum -c --ignore-missing SHA256SUMS`）、GitHub Release の成果物の説明（版ごとのパッケージのファイル名の形と `SHA256SUMS`、更新は自動では届かないこと）、対応しない版と理由（Debian 13・12 と Ubuntu 24.04・22.04 は fcitx5 が 5.1.13 に届かない、RHEL・EPEL 8〜10 は fcitx5 のパッケージが無い）、ほかの新しい fcitx5 を持つディストリはソースからのビルド（既存の「ビルド」の節）を指す。ファイル名は T003・T005 の Interface contract のとおり。
- N6（judgment）: 利用者に `trusted-users` への追加や `accept-flake-config` を、影響の説明なしに勧めない（勧めない方針。触れるなら「実質 root を渡す」ことを添える）。Cachix を信頼することの意味（その公開鍵で署名されたものを入れることになる）を一言添える。
- N8（judgment）: 対応しないディストリの版を対応済みであるかのように書かない。対応する版は Ubuntu 26.04 LTS・Fedora 44・Fedora 45 だけ。
- N3（judgment）: パッケージ・Release の成果物が SKK-JISYO.L 由来の辞書を含み、その出典（skk-dev/dict）とライセンス（GPL-2.0 以降）を README が示す。
- E10: 日英は同じ内容（手順・コマンド・対象の版・ファイル名が同じ）。`README.md` は日本語、`README.en.md` は英語（公開サブツリーの英語版 README は同じ内容に保つ: 憲章）。
- `PUBLISHING.md`（日本語）の「公開の順序とタグ」に、(a) 最初のリリースの前の作者の手作業（Cachix の公開キャッシュ `sekka` の作成、公開2リポジトリへの secret `CACHIX_AUTH_TOKEN` の登録）、(b) 手順 2（libsekka のタグの push）と 3（fcitx5-sekka の公開）の間に「libsekka の公開タグの nix.yml・release.yml が通ったことを確かめ、モノレポの根で `nix flake lock ./fcitx5-sekka`（入力 `libsekka` は `github:YuSabo90002/libsekka/v<版>`）を実行して fcitx5-sekka の flake.lock をコミットし、`fcitx5-sekka/bin/check_libsekka_tag.sh` が通ることを確かめてから fcitx5-sekka を公開する」段、(c) `v*` のタグの push で公開側の CI が GitHub Release を作り成果物を添付すること、同じタグの再実行は既存の Release を更新するだけであること、workflow の誤りは同じタグの再実行では直らず新しい版のタグが要ること、を足す。既存の手順の文面は変えない（追記だけ）。版上げで `GITHUB_ACTION_BUILD_SEKKA_VERSION` を上げるときは `fcitx5-sekka/flake.nix` の libsekka のタグも同じ版に上げることを注意に足す。
- `tools/tests/test_readme_install.py`（静的、日本語）: 4つの README にインストールの節があり、日英の各組でその節のコードブロック（コマンド）の集合が同じであること、両言語に `cachix use sekka`・`i18n.inputMethod.fcitx5.addons`・`nix profile install`・`SHA256SUMS`・`26.04`・`44`・`45` があること、対応しない版（`24.04` など）が「対応しない」側の記述にだけ現れること（判定の仕方は coder の判断）、`trusted-users`・`accept-flake-config` を勧める記述が無いこと、`PUBLISHING.md` に `nix flake lock` と `CACHIX_AUTH_TOKEN` の段があること。
- 公開リポジトリへの push・タグ・Release の作成・`tools/mirror.sh --push` はしない（N2）。

## Interface contract

- `libsekka/flake.nix`: inputs `nixpkgs`（`github:NixOS/nixpkgs/nixos-26.11`）と `fenix`（`inputs.nixpkgs.follows = "nixpkgs"`）。出力 `packages.x86_64-linux.default` は libsekka の derivation で、`$out/lib/libsekka.so.0.11`（SONAME `libsekka.so.0.11`）・`$out/lib/pkgconfig/sekka.pc`（Version 0.11.0）・`$out/include/sekka/sekka.h`・`$out/bin/sekka-dict-tool` を持ち、`$out/lib64` を持たない。`libsekka/flake.lock` はコミットする。
- `fcitx5-sekka/flake.nix`: input `libsekka.url = "github:YuSabo90002/libsekka/v<版>"`（`<版>` は `fcitx5-sekka/bin/sekka_version.sh` の出力、今は `0.11.0`）、`inputs.nixpkgs.follows = "libsekka/nixpkgs"`。出力 `packages.x86_64-linux.default` は `$out/lib/fcitx5/sekka.so`・`$out/share/fcitx5/addon/sekka.conf`・`$out/share/fcitx5/inputmethod/sekka.conf`・`$out/share/fcitx5/sekka/master-dict.db`（0444）を持ち、`$out/lib64` を持たない。`packages.x86_64-linux.fcitx5-with-sekka` は同じ nixpkgs の `qt6Packages.fcitx5-with-addons.override { addons = [ default ]; }`。モノレポでのビルドは根から `nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file`。fcitx5-sekka の flake.lock は milestone の中では作らない。
- `fcitx5-sekka/bin/check_libsekka_tag.sh`: fcitx5-sekka の根で引数なしで実行する。`flake.nix` の libsekka の URL のタグと（`flake.lock` があれば）その `nodes.libsekka.original.ref` が `v` + `fcitx5-sekka/bin/sekka_version.sh` の出力と一致すれば exit 0、不一致・読めないときは理由を stderr に出して exit 1。
- `libsekka/packaging/build-packages.sh <out-dir>`: libsekka の根から、対象ディストリのコンテナの中で root として実行する。`/etc/os-release` で `ubuntu` 26.04 → .deb、`fedora` 44・45 → .rpm を判定し、それ以外は exit 1。`<out-dir>` に `libsekka_<版>-1~ubuntu26.04_amd64.deb` か `libsekka-<版>-1.fc<NN>.x86_64.rpm`（`<NN>` は 44 か 45）を1つ書く。`<版>` は `Cargo.toml` の `[package] version`。
- `fcitx5-sekka/packaging/build-packages.sh <libsekka-src-dir> <out-dir>`: fcitx5-sekka の根から、同じ条件で実行する。`<libsekka-src-dir>` の libsekka をコンテナ内でビルドして使い、`<out-dir>` に `fcitx5-sekka_<版>-1~ubuntu26.04_amd64.deb` か `fcitx5-sekka-<版>-1.fc<NN>.x86_64.rpm` を1つ書く。`<版>` は `CMakeLists.txt` の `project(fcitx5-sekka VERSION …)`。依存は deb で `libsekka (>= <sekka_version.sh の版>)`・`libfcitx5core7`、rpm で `libsekka >= <同>`・`libFcitx5Core.so.7()(64bit)`。辞書の出典とライセンスは `/usr/share/doc/fcitx5-sekka/LICENSE.dictionary`。
- 対象のコンテナイメージはちょうど `ubuntu:26.04`・`fedora:44`・`fedora:45`。
- 公開 CI と Release: 公開2サブツリーの `libsekka/.github/workflows/nix.yml`・`fcitx5-sekka/.github/workflows/nix.yml`（master・`v*` の push と pull_request で `nix build .#default`、Cachix の公開キャッシュ `sekka`（`https://sekka.cachix.org`）へ push、PR では push しない）と `libsekka/.github/workflows/release.yml`・`fcitx5-sekka/.github/workflows/release.yml`（`v*` のタグの push だけで動く）。Release の添付は、そのリポジトリの3つのイメージ分のパッケージ（上のファイル名）と `SHA256SUMS`（`sha256sum` の出力形式、添付する全パッケージ分）。Release の本文は `libsekka/.github/release-notes.md`・`fcitx5-sekka/.github/release-notes.md`（英語）で、対応する版は Ubuntu 26.04 LTS（.deb）と Fedora 44・45（.rpm）だけ、対応しない版は Debian 13・12、Ubuntu 24.04・22.04、RHEL・EPEL 8〜10 を理由とともに書く。

## Intent coverage

- SC7

## Acceptance criteria

1. SC7: 4つの README（`libsekka/README.md`・`libsekka/README.en.md`・`fcitx5-sekka/README.md`・`fcitx5-sekka/README.en.md`）のインストールの節に、Nix flake での入れ方（`nix profile install`・`nix build`）、NixOS で `i18n.inputMethod.fcitx5.addons` に入れる設定例（fcitx5-sekka）、Cachix の使い方（`cachix use sekka`、または `substituters` と `trusted-public-keys`）、Debian 系・Red Hat 系の入れ方（Ubuntu 26.04 LTS の .deb、Fedora 44・45 の .rpm）と対応しない版の理由、GitHub Release の成果物（パッケージと `SHA256SUMS`）の説明がある。
2. E10（criterion SC7）: 日英は同じ内容で、`tools/tests/test_readme_install.py` が各組のインストールの節のコマンドの集合と対象の版の一致を確かめて通る。
3. N6: README は `trusted-users`・`accept-flake-config` を勧めず、Cachix を信頼することの意味を一言添える。キャッシュが効く条件（nixpkgs を follows で差し替えると効かない）を書く。
4. N8: README が対応する版を Ubuntu 26.04 LTS・Fedora 44・45 だけに限り、Debian 13・12、Ubuntu 24.04・22.04、RHEL・EPEL を対応しない理由とともに書く。N3: fcitx5-sekka の README が辞書データ（SKK-JISYO.L、skk-dev/dict）の GPL-2.0 以降を示す。
5. `PUBLISHING.md` に、Cachix の準備（キャッシュ `sekka`・secret `CACHIX_AUTH_TOKEN`）、libsekka のタグの後に `nix flake lock ./fcitx5-sekka` で fcitx5-sekka の flake.lock を作ってコミットしてから fcitx5-sekka を公開する段、`v*` のタグで Release が作られることと再実行の扱いがある。既存の手順の文面は変わらない。

## Verify

```bash
for f in libsekka/README.md libsekka/README.en.md fcitx5-sekka/README.md fcitx5-sekka/README.en.md; do grep -qF 'nix profile install' "$f" && grep -qF 'cachix use sekka' "$f" && grep -qF 'SHA256SUMS' "$f" && grep -qF '26.04' "$f" || exit 1; done && grep -qF 'i18n.inputMethod.fcitx5.addons' fcitx5-sekka/README.md && grep -qF 'i18n.inputMethod.fcitx5.addons' fcitx5-sekka/README.en.md && grep -qF 'nix flake lock' PUBLISHING.md && grep -qF 'CACHIX_AUTH_TOKEN' PUBLISHING.md && ! grep -qF 'accept-flake-config = true' libsekka/README.md libsekka/README.en.md fcitx5-sekka/README.md fcitx5-sekka/README.en.md && nix develop --command python3 -m pytest -p no:cacheprovider tools/tests/test_readme_install.py tools/tests
```

Heavy: no

## Log

- 2026-12-03 — created by planner
- 2026-12-04 — build_t006: 4つの README に `## インストール`／`## Installation` を足した（fcitx5-sekka は「依存」の前、libsekka は「ビルド」の前）。小節は Nix・NixOS（`nix profile install`／`nix profile add`・`nix build`・`fcitx5-with-sekka`・NixOS の flake の設定例 `i18n.inputMethod.fcitx5.addons = [ sekka.packages.x86_64-linux.default ];`、libsekka は fcitx5-sekka を指す）、Cachix（`cachix use sekka`・`nix.settings.substituters`/`trusted-public-keys`、鍵の値は書かず https://sekka.cachix.org のページを写すよう案内、署名の意味、`trusted-users`・`accept-flake-config` は「勧めない」と理由、follows で nixpkgs を差し替えるとキャッシュが効かない）、Debian 系・Red Hat 系（T003・T005 のファイル名の表、`SHA256SUMS` と `sha256sum -c --ignore-missing`、apt/dnf の入れ方、未署名・自動更新なし）、パッケージの無い版（Debian 13・12、Ubuntu 24.04・22.04、RHEL 8〜10・EPEL、x86_64 以外と理由、ほかはソースからビルド）。日英はコードブロックを同一にした（`<版>`/`<version>` だけ違う）。fcitx5-sekka のライセンスの節に辞書（SKK-JISYO.L、skk-dev/dict、GPL-2.0 以降、DICTIONARY・LICENSE.dictionary）の一文を足した（N3）。PUBLISHING.md の「公開の順序とタグ」に、作者の手作業（キャッシュ `sekka` の作成・secret `CACHIX_AUTH_TOKEN` の登録）、手順 2 と 3 の間の段（公開 libsekka の nix.yml・release.yml の確認 → `nix flake lock ./fcitx5-sekka` → `bin/check_libsekka_tag.sh` → コミット → `--messages`）、`v*` タグでの Release の作られ方・再実行で重複しないこと・誤りは新しい版のタグで直すことを、注意に `GITHUB_ACTION_BUILD_SEKKA_VERSION` と flake.nix のタグをそろえることを追記した（既存の行は不変、番号も変えていない）。`tools/tests/test_readme_install.py`（34件）を足し `git add` した。
- 2026-12-04 — build_t006: Verify を根でそのまま実行 → pass（grep 群すべて真、pytest 147 passed）。公開リモートへの push・タグ・Release・Cachix への push・mirror.sh --push はしていない。
- 2026-12-03 — orchestrator Verify (sidecar gsd-path-verify/task-t006-verify): pass, exit 0; output tail:
  ```
  ビルド手順:
    cd libsekka && cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib
    cd fcitx5-sekka && cmake -S . -B build -DENABLE_TEST=ON && cmake --build build
  ============================= test session starts ==============================
  platform linux -- Python 3.13.12, pytest-9.0.2, pluggy-1.6.0
  rootdir: /home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t006-verify
  collected 147 items
  
  tools/tests/test_commitlint.py ......................................... [ 27%]
  ...                                                                      [ 29%]
  tools/tests/test_fcitx5_sekka_flake.py .......                           [ 34%]
  tools/tests/test_fetch_skkjisyo.py ...                                   [ 36%]
  tools/tests/test_libsekka_flake.py .....                                 [ 40%]
  tools/tests/test_mirror.py ................                              [ 51%]
  tools/tests/test_public_workflows.py ................................... [ 74%]
  ...                                                                      [ 76%]
  tools/tests/test_readme_install.py ..................................    [100%]
  
  ============================= 147 passed in 1.06s ==============================
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t006-verify' is dirty
  ```
