---
id: T003
title: Ubuntu 26.04 と Fedora 44・45 のコンテナで libsekka と fcitx5-sekka の deb・rpm を作るスクリプトを足す
wave: 1
deps: []
status: pending
agent: null
base: null
worktree: null
task_branch: null
files:
  - libsekka/packaging/build-packages.sh
  - libsekka/packaging/nfpm.yaml
  - fcitx5-sekka/packaging/build-packages.sh
  - fcitx5-sekka/packaging/nfpm.yaml
  - fcitx5-sekka/packaging/LICENSE.dictionary
  - .github/ci/packages.sh
---

# T003 — Ubuntu 26.04 と Fedora 44・45 のコンテナで libsekka と fcitx5-sekka の deb・rpm を作るスクリプトを足す

## Context

SC6 の範囲はユーザーの裁定「3. (A)」（INTENT C7）で、Ubuntu 26.04 LTS の .deb と Fedora 44・45 の .rpm に決まった。SYNTHESIS の決定: 各ディストリの版の公式コンテナ（`ubuntu:26.04`・`fedora:44`・`fedora:45`）の中で、そのディストリの fcitx5 の開発パッケージと rustup の Rust 1.100.1 でビルドし、nFPM で版名を付けた .deb・.rpm を作る（ディストリの Rust は Ubuntu 26.04 が 1.93 で足りない）。Nix のビルド結果は RUNPATH が `/nix/store` を指すので流用しない。fcitx5 のアドオンは SONAME `libFcitx5Core.so.7` で縛られ、古い本体で新しい本体向けにビルドしたアドオンが動く保証は無いので、版ごとにその版の fcitx5 でビルドする。名前・版は `Cargo.toml`・`CMakeLists.txt` から取り、手書きの版を持たない（fcitx5-cskk の手作りの .deb が版の食い違いを起こした実例）。この task はコンテナでパッケージを作れることを wave 1 で確かめ（SYNTHESIS For the planner の Wave-1 blocker (5)）、T005 の Release の workflow がこのスクリプトを行列で呼ぶ。

## Approach

- スクリプトは公開サブツリーの中に置き（公開側の CI が呼ぶ）、英語のコメントで書く。`.github/ci/e2e.sh` と同じく、パッケージを入れたりユーザーを足したりするので、root で使い捨てのコンテナの中（`/.dockerenv`・`/run/.containerenv` があるか `GITHUB_ACTIONS=true`）でなければ止める。
- ディストリは `/etc/os-release` で判定し、`ubuntu` 26.04 → .deb、`fedora` 44・45 → .rpm、それ以外は理由を出して exit 1。対象外の版を黙って作らない（N8）。
- Rust は rustup で 1.100.1（minimal profile）。cargo-c と nFPM は版を固定し、取得物を SHA256 で検証する（取り方は coder の判断。cargo-c の `cargo install --locked` かリリースのバイナリ）。
- libsekka: ディストリの libdir（Ubuntu は `/usr/lib/x86_64-linux-gnu`、Fedora は `/usr/lib64`）へ `cargo cinstall --release --prefix=/usr --libdir=<その libdir>` を staging（`--destdir`）に入れ、`sekka-dict-tool` も `/usr/bin` に入れる。`/usr/lib` に入れると Fedora の ld.so の既定の探索先から外れる。パッケージ名 `libsekka`、中身は `libsekka.so.0.11*`・`sekka.pc`・`$prefix/include/sekka/sekka.h`・`sekka-dict-tool`・LICENSE。
- fcitx5-sekka: `<libsekka-src-dir>` の libsekka をコンテナ内でビルドして `/usr` に入れ（ビルド用。パッケージには含めない）、`cmake -DCMAKE_INSTALL_PREFIX=/usr -DSEKKA_BUILD_DICT=ON` でアドオンと辞書を作って staging に install する（fcitx5 の sys paths に従い、Ubuntu は `/usr/lib/x86_64-linux-gnu/fcitx5`、Fedora は `/usr/lib64/fcitx5` に入る）。辞書は CMake の `FetchSkkJisyo.cmake` が固定コミット・SHA256 で取る（コンテナの中なのでネットワーク可）。`ENABLE_TEST` は付けない（root の `access(W_OK)` の問題を避ける）。`master-dict.db` はパッケージの中でも 0444。
- 依存: deb は `libsekka (>= <版>)`・`libfcitx5core7`、rpm は `libsekka >= <版>`・`libFcitx5Core.so.7()(64bit)`。`<版>` は `fcitx5-sekka/bin/sekka_version.sh` の出力。libsekka を fcitx5-sekka のパッケージに同梱しない（同じ `libsekka.so.0.11` を持ち衝突する）。
- N3（judgment）: SKK-JISYO.L（GPL-2.0 以降）由来の辞書をライセンスの表示なしに配らない。`fcitx5-sekka/packaging/LICENSE.dictionary`（英語。出典 `https://github.com/skk-dev/dict`、固定コミット `14a1df7ec8f84410f5fb006978cf00878768150a`、GPL-2.0 以降）を fcitx5-sekka のパッケージの `/usr/share/doc/fcitx5-sekka/` に入れ、パッケージの license 欄に GPL-3.0 以降と GPL-2.0 以降を並べる。
- `.github/ci/packages.sh`（モノレポだけ、英語のコメント）: 最初に、ホスト（コンテナの外）で2つの `build-packages.sh` を呼ぶと何も入れずに 0 以外で終わることを確かめる。続いてホストの podman（無ければ docker）で、3つのイメージそれぞれについて (1) libsekka と fcitx5-sekka のパッケージを作り（fcitx5-sekka の `<libsekka-src-dir>` にはモノレポの `libsekka/` を渡す）、(2) 新しい同じイメージのコンテナに両方を入れて、`pkg-config --modversion sekka` が `0.11.0`、`sekka-dict-tool` が動く、addon dir の `sekka.so` の `libsekka.so.0.11` が解決される（`ldd` に `not found` が無い）、`master-dict.db` が 0444、`/usr/share/doc/fcitx5-sekka/LICENSE.dictionary` がある、を確かめる。出力はリポジトリの外の一時ディレクトリに置き、ファイル名の一覧を最後に出す。どれか1つでも失敗すれば 0 以外で終わる。
- `libsekka/src/`・`fcitx5-sekka/src/`・`CMakeLists.txt`・既存の `.github/workflows/ci.yml`（公開2つ）は変えない（SC8）。公開リポジトリへの push・タグ・Release の作成はしない（N2）。

## Interface contract

- `libsekka/packaging/build-packages.sh <out-dir>`: libsekka の根から、対象ディストリのコンテナの中で root として実行する。`/etc/os-release` で `ubuntu` 26.04 → .deb、`fedora` 44・45 → .rpm を判定し、それ以外は exit 1。`<out-dir>` に `libsekka_<版>-1~ubuntu26.04_amd64.deb` か `libsekka-<版>-1.fc<NN>.x86_64.rpm`（`<NN>` は 44 か 45）を1つ書く。`<版>` は `Cargo.toml` の `[package] version`。
- `fcitx5-sekka/packaging/build-packages.sh <libsekka-src-dir> <out-dir>`: fcitx5-sekka の根から、同じ条件で実行する。`<libsekka-src-dir>` の libsekka をコンテナ内でビルドして使い、`<out-dir>` に `fcitx5-sekka_<版>-1~ubuntu26.04_amd64.deb` か `fcitx5-sekka-<版>-1.fc<NN>.x86_64.rpm` を1つ書く。`<版>` は `CMakeLists.txt` の `project(fcitx5-sekka VERSION …)`。依存は deb で `libsekka (>= <sekka_version.sh の版>)`・`libfcitx5core7`、rpm で `libsekka >= <同>`・`libFcitx5Core.so.7()(64bit)`。辞書の出典とライセンスは `/usr/share/doc/fcitx5-sekka/LICENSE.dictionary`。
- 対象のコンテナイメージはちょうど `ubuntu:26.04`・`fedora:44`・`fedora:45`。

## Intent coverage

- None

## Acceptance criteria

1. `bash .github/ci/packages.sh` が `ubuntu:26.04`・`fedora:44`・`fedora:45` の3つすべてで、Interface contract の名前の libsekka と fcitx5-sekka のパッケージ（計6つ）を作り、新しいコンテナに入れた検査（`pkg-config --modversion sekka` が `0.11.0`、`sekka-dict-tool` が動く、`sekka.so` の依存が `not found` なしに解決、`master-dict.db` が 0444、`LICENSE.dictionary` がある）を通って exit 0 で終わる。
2. どちらの `build-packages.sh` も、使い捨てのコンテナの外（`/.dockerenv`・`/run/.containerenv` が無く `GITHUB_ACTIONS` も無い）や対象外のディストリでは何も入れずに 0 以外で終わる。
3. パッケージ名・版は `Cargo.toml`・`CMakeLists.txt`・`fcitx5-sekka/bin/sekka_version.sh` から取り、スクリプトと nFPM の設定に `0.11.0` の文字列を書かない。
4. N3: fcitx5-sekka のパッケージが辞書の出典（skk-dev/dict の固定コミット）と GPL-2.0 以降を `LICENSE.dictionary` と license 欄で示す。
5. `libsekka/src/`・`fcitx5-sekka/src/`・`fcitx5-sekka/CMakeLists.txt`・公開2つの `.github/workflows/ci.yml` は変わらない。

## Verify

```bash
! grep -qF '0.11.0' libsekka/packaging/build-packages.sh libsekka/packaging/nfpm.yaml fcitx5-sekka/packaging/build-packages.sh fcitx5-sekka/packaging/nfpm.yaml && grep -qF 'skk-dev/dict' fcitx5-sekka/packaging/LICENSE.dictionary && grep -qiE 'GPL-2\.0|GNU General Public License.*(version 2|v2)' fcitx5-sekka/packaging/LICENSE.dictionary && git diff --quiet e186de3 -- libsekka/src fcitx5-sekka/src fcitx5-sekka/CMakeLists.txt libsekka/.github/workflows/ci.yml fcitx5-sekka/.github/workflows/ci.yml && bash .github/ci/packages.sh
```
<!-- ホストの podman（無ければ docker）で、各イメージを公式レジストリから取る。3イメージ×2パッケージをソースからビルドするので長い。ホスト（コンテナの外）で止まることは packages.sh が最初に確かめる。 -->

Heavy: yes

## Log

- 2026-12-03 — created by planner
