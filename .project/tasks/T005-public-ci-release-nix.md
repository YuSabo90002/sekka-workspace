---
id: T005
title: 公開 ibus-sekka の ci・release・nix の workflow と release-notes を書き、版の照合・パッケージ・新しいコンテナでの入れた確かめ・SHA256SUMS・Cachix の形を検査で縛る
wave: 2
deps: [T003, T004]
status: done
agent: build_T005
base: faac103f8ffac0402c4de66ebe67801f19c71ebb
worktree: null
task_branch: null
files:
  - ibus-sekka/.github/workflows/ci.yml
  - ibus-sekka/.github/workflows/release.yml
  - ibus-sekka/.github/workflows/nix.yml
  - ibus-sekka/.github/release-notes.md
  - tools/tests/test_ibus_public_workflows.py
---

# T005 — 公開 ibus-sekka の ci・release・nix の workflow と release-notes を書き、版の照合・パッケージ・新しいコンテナでの入れた確かめ・SHA256SUMS・Cachix の形を検査で縛る

## Context

INTENT SC2: 公開 `ibus-sekka` のリリースのページ（タグ `v0.1.0`）に、公開の CI で作った deb（Ubuntu 26.04）・rpm（Fedora 44・45）と `SHA256SUMS` があり、公開の CI（`master` への push とタグの push で動く）は、モノレポの `[patch]` なしで公開 libsekka のタグへの git 依存だけで fmt・clippy・build・test とパッケージの作成を通して緑。SYNTHESIS Settled「パッケージ」「Nix」: fcitx5-sekka の `release.yml`（check-version → コンテナで nFPM → `SHA256SUMS` と `softprops/action-gh-release@v3`、同じタグの `concurrency`）と `nix.yml`（`cachix/cachix-action@v17`、キャッシュ `sekka`、PR では push しない、secret `CACHIX_AUTH_TOKEN`）に倣い、windows-sekka の `ci.yml`（`cargo update --workspace` の後に `--locked`、`sekka` の source が公開タグであることの確かめ）に倣う。SC3 の rpm の確かめ（Fedora のコンテナで入れて置き場所と component の `exec`・`icon` を確かめる）は release の中で、T003 の `ibus-sekka/packaging/check-installed.sh` を新しいコンテナで呼ぶ段で行う。この task の workflow はモノレポでは走らない（公開リポジトリでだけ動く）ので、形を `tools/tests/` の静的な検査で縛り、実際の緑は初回公開の後に T008 が gh で見る。

## Approach

- 置き場所はモノレポの `ibus-sekka/.github/`（公開リポジトリでは根の `.github/`）。コメントは英語。`permissions: contents: read` を既定にし、Release を作るジョブだけ `contents: write`。
- `ci.yml`（`name: CI`）: `push`（`branches: [master]`、`tags: ["v*"]`）と `pull_request`（`branches: [master]`）。ubuntu-latest、`dtolnay/rust-toolchain@master` で 1.100.1（clippy・rustfmt）。最初に `cargo update --workspace`、続けて `cargo metadata --locked` で `sekka` の source が `git+https://github.com/YuSabo90002/libsekka?tag=v` で始まることの確かめ（windows-sekka と同じ）、その後に `cargo fmt --check`・`cargo clippy --all-targets --locked -- -D warnings`・`cargo build --release --locked`・`cargo test --locked`。
- `release.yml`（`name: Release`）: `push` の `tags: ["v*"]` だけ。ジョブの順は `check-version` → `packages`（matrix `ubuntu:26.04`・`fedora:44`・`fedora:45` のコンテナで `bash packaging/build-packages.sh dist`、artifact を上げる）→ `install-check`（同じ matrix の新しいコンテナで artifact を取り `bash packaging/check-installed.sh <パッケージ>`）→ `release`（`needs` に packages と install-check、`if: startsWith(github.ref, 'refs/tags/v')`、`concurrency: { group: release-${{ github.ref }}, cancel-in-progress: false }`、`sha256sum -- *.deb *.rpm > SHA256SUMS`、`softprops/action-gh-release@v3` で name `ibus-sekka ${{ github.ref_name }}`・`body_path: .github/release-notes.md`・files は deb・rpm・`SHA256SUMS`・`fail_on_unmatched_files: true`）。`check-version` はタグと `Cargo.toml` の `[package]` の `version` と `ibus-sekka/data/sekka.xml.in` の `<version>` を照らし、1つでも違えばビルドの前に `::error::` を出して落ちる（E3。タグを作り直す以外に直せないことをコメントに書く、fcitx5-sekka と同じ）。check-version で `sh bin/check_libsekka_tag.sh` も走らせる。
- `nix.yml`（`name: Nix`）: `push`（`branches: [master]`、`tags: ["v*"]`）と `pull_request`。`sh bin/check_libsekka_tag.sh` をビルドの前に、`cachix/install-nix-action@v32`、`cachix/cachix-action@v17`（`name: sekka`、`authToken: ${{ secrets.CACHIX_AUTH_TOKEN }}`、`skipPush: ${{ github.event_name == 'pull_request' }}`）、`nix build .#default --print-build-logs`、出力の中身の確かめ（T004 の Interface contract の置き場所、`<exec>`、辞書の 0444）。token は `authToken` の1か所だけに出し、`env` や `run` に出さない（fcitx5-sekka の検査と同じ規則）。
- `ibus-sekka/.github/release-notes.md`（英語。fcitx5-sekka の release-notes と同じ役目）: 添付の4つ（deb・rpm 2つ・`SHA256SUMS`）と対応するリリース（Ubuntu 26.04、Fedora 44・45）、`sha256sum -c` での確かめ、入れ方の概要と README への案内、ライセンス（GPL-3.0-or-later と辞書の GPL-2.0-or-later、`/usr/share/doc/ibus-sekka/DICTIONARY`）。
- `tools/tests/test_ibus_public_workflows.py`（静的、PyYAML、ルート CI の tools-tests で走る。`tools/tests/test_public_workflows.py` と `test_windows_public_workflows.py` の書き方に倣う。T004 が触る `test_public_workflows.py` は変えない）: E3（release のジョブの順と `needs`、check-version が packages より前でほかに依らない、check-version の run を一時の木で `TAG=v0.1.0` と `TAG=v0.1.1` で実際に走らせて前は 0・後は 0 以外になり、`ibus-sekka/data/sekka.xml.in` の `<version>` だけを変えた木でも 0 以外になる）、E4（`softprops/action-gh-release@v3`・`fail_on_unmatched_files: true`・同じタグの `concurrency` で `cancel-in-progress: false`・Release を作るジョブだけ `contents: write`）、E5（ci と release の各 cargo の段の前に `cargo update --workspace` がある〔release は `ibus-sekka/packaging/build-packages.sh` の中〕、`--locked` が付く、モノレポの `.cargo/config.toml` や `[patch]` を参照しない）、SC2 の残り（ci のトリガーが master の push・タグの push・master への PR、matrix のイメージがちょうど3つ、install-check が新しいコンテナで `check-installed.sh` を呼び release の `needs` に入る、添付の glob、nix.yml の Cachix・`skipPush`・token の出る場所・`check_libsekka_tag.sh` がビルドの前）。
- workflow はモノレポで走らせない。コミットしない。試しのファイルを作業ツリーに残さない（LESSONS 030）。

## Interface contract

<!-- C2: パッケージ・component・アイコン・辞書の告知（T003 が定める。T004・T005・T006・T007・T008 が使う） -->

- 入る先（deb・rpm 共通、Nix では `/usr` を `$out` に読み替える）: 実行ファイル `/usr/libexec/ibus-engine-sekka`、component `/usr/share/ibus/component/sekka.xml`、マスター辞書 `/usr/share/ibus-sekka/master-dict.db`（0444）、アイコン `/usr/share/ibus-sekka/icons/ibus-sekka.svg`、`/usr/share/doc/ibus-sekka/LICENSE`、`/usr/share/doc/ibus-sekka/DICTIONARY`。依存は `ibus` だけ。
- component の雛形 `ibus-sekka/data/sekka.xml.in`: `<exec>@ENGINE_EXEC@ --ibus</exec>`、`<engine>` の中の `<icon>@ENGINE_ICON@</icon>`、`<version>X.Y.Z</version>`（Cargo.toml の版）、`<homepage>https://github.com/YuSabo90002/ibus-sekka</homepage>`。作る側は `@ENGINE_EXEC@` を実行ファイルの絶対パス、`@ENGINE_ICON@` をアイコンの絶対パスに置き換える。アイコンの元は `ibus-sekka/data/icons/ibus-sekka.svg`、辞書の告知の元は `ibus-sekka/DICTIONARY`。
- SKK-JISYO.L の固定: `ibus-sekka/packaging/build-packages.sh` の行 `SKKJISYO_COMMIT="<40桁の16進>"` と `SKKJISYO_SHA256="<64桁の16進>"`（`fcitx5-sekka/cmake/FetchSkkJisyo.cmake` と同じ値）。
- `bash packaging/build-packages.sh <out-dir>`: ibus-sekka の根から、`ubuntu:26.04`・`fedora:44`・`fedora:45` の使い捨てのコンテナの中で root として走り、`<out-dir>` にちょうど1つ `ibus-sekka_<版>-1.ubuntu26.04_amd64.deb`（中の release は `1~ubuntu26.04`）か `ibus-sekka-<版>-1.fc<NN>.x86_64.rpm` を書く。`<版>` は Cargo.toml の `[package]` の `version`。
- `bash packaging/check-installed.sh <package-file>`: ibus-sekka の根から、同じイメージの新しいコンテナの中で root として走り、入れて確かめ、すべて合えば 0。
- `bash tools/ibus_packages.sh`: モノレポの根で、`SEKKA_CONTAINER_ENGINE`（docker か podman）で上の2つを3つのイメージで回す。

<!-- C3: 公開 flake とルートの NixOS の構成（T004 が定める。T005・T006・T007 が使う） -->

- `ibus-sekka/flake.nix`: 入力 `libsekka.url = "github:YuSabo90002/libsekka/v0.19.1";`・`nixpkgs.follows = "libsekka/nixpkgs";`。出力は `packages.x86_64-linux.default` と `packages.x86_64-linux.ibus-sekka`（同じ derivation、pname `ibus-sekka`、版は Cargo.toml、ストアのパスの名前は `ibus-sekka-<版>`）だけ。中身は `$out/libexec/ibus-engine-sekka`・`$out/share/ibus/component/sekka.xml`（`<exec>`・`<icon>` は `$out` の絶対パス）・`$out/share/ibus-sekka/master-dict.db`（0444）・`$out/share/ibus-sekka/icons/ibus-sekka.svg`・`$out/share/doc/ibus-sekka/LICENSE`・`$out/share/doc/ibus-sekka/DICTIONARY`、`meta.isIbusEngine = true`。`ibus-sekka/flake.lock` はコミットする。
- `ibus-sekka/bin/check_libsekka_tag.sh`: ibus-sekka の根から `sh bin/check_libsekka_tag.sh`。Cargo.toml の依存のタグ・flake.nix の入力のタグ・flake.lock の `nodes.libsekka.original.ref` が同じなら 0。
- NixOS の利用者の書き方: flake の入力 `ibus-sekka.url = "github:YuSabo90002/ibus-sekka";` と `i18n.inputMethod = { enable = true; type = "ibus"; ibus.engines = [ inputs.ibus-sekka.packages.x86_64-linux.default ]; };`。ビルドせずに入れるときの Cachix は `https://sekka.cachix.org`（公開鍵の値は書かず、Cachix のページの鍵を写すよう案内する、fcitx5-sekka と同じ）。
- ルートの flake: 入力 `ibus-sekka.url = "path:./ibus-sekka";`、`nixosConfigurations.ibus-sekka-manual-check`（手確認の仮想環境）と `nixosConfigurations.ibus-sekka-engines-check`（CI 用、`boot.isContainer = true`）の engines はその入力の `packages.x86_64-linux.default`。サブツリーだけの木は `--override-input ibus-sekka "path:$tree/ibus-sekka"` で差す。

<!-- C4: 公開の workflow とリリース（T005 が定める。T007・T008 が使う） -->

- 公開リポジトリの根の `.github/workflows/ci.yml`（`name: CI`、`master` の push・`v*` タグの push・`master` への pull_request、`cargo update --workspace` の後に `--locked` で fmt・clippy・build・test）、`ibus-sekka/.github/workflows/release.yml`（`name: Release`、`v*` タグの push だけ、ジョブ `check-version` → `packages` → `install-check` → `release`）、`ibus-sekka/.github/workflows/nix.yml`（`name: Nix`、`master` の push・`v*` タグの push・pull_request、Cachix `sekka` に push、PR では push しない、secret `CACHIX_AUTH_TOKEN`）。
- リリース: タグ `v<版>`（`<版>` は Cargo.toml の `[package]` の `version` と `ibus-sekka/data/sekka.xml.in` の `<version>`）、Release の名前 `ibus-sekka v<版>`、本文 `ibus-sekka/.github/release-notes.md`、添付はちょうど `ibus-sekka_<版>-1.ubuntu26.04_amd64.deb`・`ibus-sekka-<版>-1.fc44.x86_64.rpm`・`ibus-sekka-<版>-1.fc45.x86_64.rpm`・`SHA256SUMS`（`sha256sum` の出力の形）の4つ。ページは `https://github.com/YuSabo90002/ibus-sekka/releases/tag/v<版>`。同じタグの再実行は既存の Release を更新し同じ名前の添付を置き換える。

## Intent coverage

- SC2

## Acceptance criteria

1. SC2・E3（held-out、裁定は「release の版の一致: `v*` のタグの版と `ibus-sekka/Cargo.toml` の版と component（`ibus-sekka/data/sekka.xml.in`）の `<version>` が1つでも違えば、release はビルドの前に失敗する（例: タグ `v0.1.0` と版 `0.1.0` は通り、`v0.1.1` と `0.1.0` は落ちる）。`tools/tests/` の release の形の検査で、check-version の段がパッケージの段より前にあることを縛る」）: `tools/tests/test_ibus_public_workflows.py` が check-version が packages より前でほかに依らないこと、check-version の run がタグ `v0.1.0` で 0・`v0.1.1` で 0 以外・component の `<version>` だけ違う木で 0 以外になることを確かめて緑。
2. SC2・E4（held-out、裁定は「同じタグで release の workflow を再実行しても、既存の Release を更新し同じ名前の添付を置き換えるだけで重複しない（fcitx5-sekka と同じ `softprops/action-gh-release@v3`・`fail_on_unmatched_files: true`・同じタグの `concurrency`）。`tools/tests/` の release の形の検査で縛る」）: 同じ検査が `softprops/action-gh-release@v3`・`fail_on_unmatched_files: true`・`concurrency` の `group: release-${{ github.ref }}` と `cancel-in-progress: false` を確かめて緑。
3. SC2・E5（held-out、裁定は「`Cargo.lock` の扱い: 公開側の ci・release・flake は、モノレポの path の `sekka` の項をそのまま使わない。ci と release は最初に `cargo update --workspace` で lock を解き直し、その後の build・clippy・test は `--locked`（windows-sekka と同じ）。モノレポの `[patch]` と `ibus-sekka/Cargo.lock` の path の項は変えない。`tools/tests/` の公開の ci・release の形の検査で縛る」）: 同じ検査が ci の `cargo update --workspace` が各 `--locked` の段より前、release の `ibus-sekka/packaging/build-packages.sh` の `cargo update --workspace` が `--locked` のビルドより前、どちらも `.cargo/config.toml`・`[patch]` を参照しないことを確かめて緑。
4. SC2: 同じ検査が ci のトリガー、release の matrix のちょうど3つのイメージ、install-check が新しいコンテナで `ibus-sekka/packaging/check-installed.sh` を呼び release の `needs` に入ること、添付の glob と `SHA256SUMS`、nix.yml の Cachix（`sekka`、`skipPush` が PR、token は `authToken` だけ）と `check_libsekka_tag.sh` がビルドの前にあることを確かめて緑。`tools/tests` の全体が緑。

## Verify

```bash
nix develop --command bash -c 'set -e
python3 -m pytest -p no:cacheprovider tools/tests/test_ibus_public_workflows.py
for f in ibus-sekka/.github/workflows/ci.yml ibus-sekka/.github/workflows/release.yml ibus-sekka/.github/workflows/nix.yml; do python3 -c "import sys, yaml; yaml.safe_load(open(sys.argv[1], encoding=\"utf-8\"))" "$f"; done
test -s ibus-sekka/.github/release-notes.md
python3 -m pytest -p no:cacheprovider tools/tests'
```

Heavy: no

## Log

- 2026-12-22 — created by planner
- 2026-12-22 — coder: `ibus-sekka/.github/workflows/ci.yml`（`cargo update --workspace` → sekka の source が公開タグの確かめ → fmt・clippy・build・test を `--locked`）、`release.yml`（check-version〔タグ・Cargo.toml の版・component の `<version>` の照合と `check_libsekka_tag.sh`〕→ packages〔3イメージで `build-packages.sh dist`〕→ install-check〔新しいコンテナで artifact を取り `check-installed.sh`、matrix の include で各イメージの glob〕→ release〔needs: packages・install-check、`SHA256SUMS`・softprops@v3・`fail_on_unmatched_files`・同じタグの concurrency〕）、`nix.yml`（タグの検査 → install-nix → cachix `sekka`〔PR は skipPush、token は authToken だけ〕→ `nix build .#default` → 中身・`<exec>`・`<icon>`・辞書 0444 の確かめ）、`release-notes.md`（英語）、`tools/tests/test_ibus_public_workflows.py`（31件。E3 は check-version の run を一時の木で実際に走らせ v0.1.0 で 0・v0.1.1 と component の版違いで 0 以外）を書いた。dispatch_driver の verify は pass（31 passed、tools/tests 全体 522 passed）。コンテナ・workflow は走らせていない。手元の pytest で ignored の `tools/tests/__pycache__/` ができ、guard が削除を拒んだので残っている（未追跡でなく ignored）。
- 2026-12-22 — orchestrator Verify (sidecar gsd-path-verify/task-t005-verify): pass, exit 0; output tail:
  ```
  tools/tests/test_ibus_public_workflows.py .............................. [ 54%]
  .                                                                        [ 54%]
  tools/tests/test_ibus_usage.py .......                                   [ 56%]
  tools/tests/test_icon.py ..............                                  [ 58%]
  tools/tests/test_libsekka_flake.py .....                                 [ 59%]
  tools/tests/test_mirror.py .................                             [ 63%]
  tools/tests/test_package_deps.py .............                           [ 65%]
  tools/tests/test_public_workflows.py ................................... [ 72%]
  .....                                                                    [ 73%]
  tools/tests/test_readme_install.py ..................................... [ 80%]
  .....                                                                    [ 81%]
  tools/tests/test_windows_dictionary.py ........                          [ 82%]
  tools/tests/test_windows_installer.py .........................          [ 87%]
  tools/tests/test_windows_public_workflows.py .....................       [ 91%]
  tools/tests/test_windows_publish.py ....                                 [ 92%]
  tools/tests/test_windows_readme.py ..................................... [ 99%]
  ...                                                                      [100%]
  
  ============================= 522 passed in 4.09s ==============================
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t005-verify' is dirty
  ```
