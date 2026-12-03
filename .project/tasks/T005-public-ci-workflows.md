---
id: T005
title: 公開2リポジトリに Cachix へ push する nix.yml と v タグで Release を作る release.yml を足す
wave: 3
deps: [T002, T003, T004]
status: pending
agent: null
base: null
worktree: null
task_branch: null
files:
  - libsekka/.github/workflows/nix.yml
  - fcitx5-sekka/.github/workflows/nix.yml
  - libsekka/.github/workflows/release.yml
  - fcitx5-sekka/.github/workflows/release.yml
  - libsekka/.github/release-notes.md
  - fcitx5-sekka/.github/release-notes.md
  - .github/workflows/ci.yml
  - flake.nix
  - tools/tests/test_public_workflows.py
---

# T005 — 公開2リポジトリに Cachix へ push する nix.yml と v タグで Release を作る release.yml を足す

## Context

公開サブツリーの `.github/workflows/` はミラーされて公開リポジトリで走り、モノレポのルート CI はそれを走らせない。公開側の CI は ship・merge・公開と、作者の手作業（Cachix のキャッシュ `sekka` の作成と secret `CACHIX_AUTH_TOKEN` の登録）の後にしか本番で動かないので、milestone の中では workflow の静的な検査（`tools/tests` で YAML を読む、actionlint）までが証拠になる（SYNTHESIS「公開 CI の workflow の検証方法」）。SYNTHESIS の決定: (Cachix) 新しい nix.yml（`libsekka/.github/workflows/nix.yml`・`fcitx5-sekka/.github/workflows/nix.yml`）を足し、既存の `ci.yml` の `on` は変えない。`on.push.branches: [master]`・`on.push.tags: ['v*']`・`on.pull_request`、ubuntu-latest で `actions/checkout@v4` → `cachix/install-nix-action@v32` → `cachix/cachix-action@v17`（`name: sekka`、`authToken: ${{ secrets.CACHIX_AUTH_TOKEN }}`、`skipPush: ${{ github.event_name == 'pull_request' }}`）→ `nix build .#default`、workflow の既定は `permissions: contents: read`。(Release) 新しい release.yml（`libsekka/.github/workflows/release.yml`・`fcitx5-sekka/.github/workflows/release.yml`）は `on.push.tags: ['v*']` だけ。最初のジョブでタグ名と版（libsekka は `Cargo.toml`、fcitx5-sekka は `CMakeLists.txt` の `project` の版）の一致を確かめ、成果物のジョブ（T003 のスクリプトを `ubuntu:26.04`・`fedora:44`・`fedora:45` の行列で呼ぶ）の後に Release を作るジョブを1つだけ置き、そこにだけ `permissions: contents: write`・`concurrency: { group: release-${{ github.ref }}, cancel-in-progress: false }`・`if: startsWith(github.ref, 'refs/tags/v')` を付け、`softprops/action-gh-release@v3`（既存の Release を更新し、`overwrite_files` 既定 true で同名の添付を置き換える）に `files` と `fail_on_unmatched_files: true` を渡す。SC6 の範囲は裁定 (A)（Ubuntu 26.04 LTS の .deb、Fedora 44・45 の .rpm）で空ではない。

## Approach

- 公開2つの既存の `.github/workflows/ci.yml` は1文字も変えない（SC8）。新しいジョブは新しいファイルに置く。workflow のコメントは英語（公開サブツリー）。
- nix.yml: libsekka は `nix build .#default` の後、出力に `$out/lib/libsekka.so.0.11`・`$out/lib/pkgconfig/sekka.pc`・`$out/bin/sekka-dict-tool` があることを確かめる。fcitx5-sekka は `nix build` の前に `fcitx5-sekka/bin/check_libsekka_tag.sh`（T002）を走らせて不一致で落とし（E4 の CI 側）、`nix build .#default` の後に `$out/lib/fcitx5/sekka.so` と `$out/share/fcitx5/sekka/master-dict.db` のモード 0444 を確かめる。公開 fcitx5-sekka は `flake.lock` がリリースの手作業で作られるまでは評価できない（C5）が、それは `PUBLISHING.md` の順序（T006）で守る。
- N1（judgment）: Cachix の auth token をリポジトリ・ログ・flake に書かない。token は `authToken: ${{ secrets.CACHIX_AUTH_TOKEN }}` からだけ渡し、ほかのステップ・`env`・`run` で `secrets.CACHIX_AUTH_TOKEN` を参照しない。`echo` などでログに出さない。README・flake に値を書かない。
- E6: 同じ store path の再 push で落ちない（cachix の既定の挙動）、fork の PR では `skipPush` で push のステップを動かさない（secret も渡らない）。
- release.yml: `on` は `push.tags: ['v*']` だけ（ブランチ・`pull_request`・`workflow_dispatch` を持たない: E8）。ジョブの順は「タグと版の一致の検査 → 行列のパッケージ（`container: ${{ matrix.image }}`、image はちょうど `ubuntu:26.04`・`fedora:44`・`fedora:45`）→ Release」。fcitx5-sekka の行列のジョブは `actions/checkout` で `YuSabo90002/libsekka` の `v$(bin/sekka_version.sh)` を作業ディレクトリの下に取り、T003 の `packaging/build-packages.sh <libsekka-src-dir> <out-dir>` を呼ぶ（libsekka の Release の添付を取りに行かない）。成果物は `actions/upload-artifact`／`download-artifact` で Release のジョブへ渡し、Release のジョブで添付する全パッケージの `SHA256SUMS`（`sha256sum` の出力形式）を作る。Release の本文は `libsekka/.github/release-notes.md`・`fcitx5-sekka/.github/release-notes.md`（`body_path`）。
- E7: 同じタグの再実行で Release を作り直さず、同名の添付を重複させない（softprops の既存 Release の更新と `overwrite_files`、`concurrency` での直列化）。
- N2（judgment）: milestone の中で公開リポジトリへ push・タグを付けない、origin の `mirror/*` を動かさない、Release を作らない（`gh release create`・`tools/mirror.sh --push` を実行しない）。公開側の確認は ship と merge の後の手作業。Cachix のアカウント作成・secret の登録もしない。
- N8（judgment）: Release の本文（`libsekka/.github/release-notes.md`・`fcitx5-sekka/.github/release-notes.md`、英語）は、対応する版を Ubuntu 26.04 LTS（.deb）と Fedora 44・45（.rpm）だけに限り、対応しない版（Debian 13・12、Ubuntu 24.04・22.04、RHEL・EPEL 8〜10）を理由（fcitx5 が 5.1.13 に届かない、EPEL に fcitx5 が無い）とともに書き、ほかの新しい fcitx5 を持つディストリはソースからのビルド（README の手順）を指す。fcitx5-sekka の本文は辞書の出典と GPL-2.0 以降も書く（N3）。`SHA256SUMS` の使い方（`sha256sum -c --ignore-missing SHA256SUMS`）を一言添える。x86_64 だけであることを書く。
- ルート CI（`.github/workflows/ci.yml`、モノレポ）: (1) `tools-tests` ジョブの pip に `pyyaml` を足す。(2) Nix のジョブを1つ足す（ubuntu-latest、一般ユーザー、`cachix/install-nix-action@v32`、Cachix の push はしない）: 根から `nix build ./libsekka --no-link`、`nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link`、`git archive HEAD libsekka fcitx5-sekka` を展開したツリーでの同じビルド（`path:` で）、`nix develop --command bash -c 'cd e2e && python3 -m pytest -p no:cacheprovider -m nixpkg'`（T004 の契約）。既存のジョブ（`libsekka`・`fcitx5-sekka`・`commitlint`・`tools-tests`・`e2e`）の手順は pip の1点以外変えない。
- モノレポの `flake.nix` の devShell の `python3.withPackages` に `pyyaml` を足す（ほかは変えない。`flake.lock` は変えない）。
- `tools/tests/test_public_workflows.py`（PyYAML、日本語。YAML 1.1 では `on` キーが `True` に読まれる点に注意）: nix.yml の `on`（master・`v*`・pull_request）、`permissions`（既定 `contents: read`）、cachix-action の `name: sekka`・`authToken`・`skipPush` の式、`secrets.CACHIX_AUTH_TOKEN` が `authToken` 以外に現れないこと（4つの新しい workflow とルート `ci.yml` の全文で）、fcitx5-sekka の nix.yml が `check_libsekka_tag.sh` を `nix build` より前に呼ぶこと、release.yml の `on` が `push.tags: ['v*']` だけ、`contents: write` が Release のジョブにだけあり workflow の既定は read、Release のジョブの `concurrency`（`cancel-in-progress: false`）と `if`、行列のイメージがちょうど3つ、`softprops/action-gh-release@v3` の `fail_on_unmatched_files: true` と `SHA256SUMS`、タグと版の検査のジョブ、release-notes.md の範囲（対応する3版と対応しない版の名前）、公開2つの `ci.yml` が e186de3 と同じジョブ名・`on` を持つこと、ルート `ci.yml` の Nix のジョブと `tools-tests` の `pyyaml`。

## Interface contract

- `fcitx5-sekka/bin/check_libsekka_tag.sh`: fcitx5-sekka の根で引数なしで実行する。`flake.nix` の libsekka の URL のタグと（`flake.lock` があれば）その `nodes.libsekka.original.ref` が `v` + `fcitx5-sekka/bin/sekka_version.sh` の出力と一致すれば exit 0、不一致・読めないときは理由を stderr に出して exit 1。
- `libsekka/packaging/build-packages.sh <out-dir>`: libsekka の根から、対象ディストリのコンテナの中で root として実行する。`/etc/os-release` で `ubuntu` 26.04 → .deb、`fedora` 44・45 → .rpm を判定し、それ以外は exit 1。`<out-dir>` に `libsekka_<版>-1~ubuntu26.04_amd64.deb` か `libsekka-<版>-1.fc<NN>.x86_64.rpm`（`<NN>` は 44 か 45）を1つ書く。`<版>` は `Cargo.toml` の `[package] version`。
- `fcitx5-sekka/packaging/build-packages.sh <libsekka-src-dir> <out-dir>`: fcitx5-sekka の根から、同じ条件で実行する。`<libsekka-src-dir>` の libsekka をコンテナ内でビルドして使い、`<out-dir>` に `fcitx5-sekka_<版>-1~ubuntu26.04_amd64.deb` か `fcitx5-sekka-<版>-1.fc<NN>.x86_64.rpm` を1つ書く。`<版>` は `CMakeLists.txt` の `project(fcitx5-sekka VERSION …)`。依存は deb で `libsekka (>= <sekka_version.sh の版>)`・`libfcitx5core7`、rpm で `libsekka >= <同>`・`libFcitx5Core.so.7()(64bit)`。辞書の出典とライセンスは `/usr/share/doc/fcitx5-sekka/LICENSE.dictionary`。
- 対象のコンテナイメージはちょうど `ubuntu:26.04`・`fedora:44`・`fedora:45`。
- flake のパッケージの E2E: テストは `e2e/test_nix_package.py`、pytest のマーカーは `nixpkg`（`e2e/pytest.ini` に登録）。ルート CI の archlinux の `e2e` ジョブ（`.github/ci/e2e.sh`）は `-m "not nixpkg"` で除き、Nix のある環境ではリポジトリの根から `nix develop --command bash -c 'cd e2e && python3 -m pytest -p no:cacheprovider -m nixpkg'` を一般ユーザーで走らせる。
- 公開 CI と Release: 公開2サブツリーの `libsekka/.github/workflows/nix.yml`・`fcitx5-sekka/.github/workflows/nix.yml`（master・`v*` の push と pull_request で `nix build .#default`、Cachix の公開キャッシュ `sekka`（`https://sekka.cachix.org`）へ push、PR では push しない）と `libsekka/.github/workflows/release.yml`・`fcitx5-sekka/.github/workflows/release.yml`（`v*` のタグの push だけで動く）。Release の添付は、そのリポジトリの3つのイメージ分のパッケージ（上のファイル名）と `SHA256SUMS`（`sha256sum` の出力形式、添付する全パッケージ分）。Release の本文は `libsekka/.github/release-notes.md`・`fcitx5-sekka/.github/release-notes.md`（英語）で、対応する版は Ubuntu 26.04 LTS（.deb）と Fedora 44・45（.rpm）だけ、対応しない版は Debian 13・12、Ubuntu 24.04・22.04、RHEL・EPEL 8〜10 を理由とともに書く。

## Intent coverage

- SC4
- SC5
- SC6

## Acceptance criteria

1. SC4: `libsekka/.github/workflows/nix.yml` と `fcitx5-sekka/.github/workflows/nix.yml` が、`master` への push と `v*` のタグの push で `nix build` を行い、`cachix/cachix-action@v17` で公開キャッシュ `sekka` に push するジョブ（`authToken: ${{ secrets.CACHIX_AUTH_TOKEN }}`）を持ち、pull_request では `skipPush` が真になって push しない（E6: 同じ store path の再 push は cachix の既定で成功し、fork の PR では push のステップが動かない）。`tools/tests/test_public_workflows.py` がこれを検査して通る。
2. SC5: `libsekka/.github/workflows/release.yml` と `fcitx5-sekka/.github/workflows/release.yml` が `v*` のタグの push だけで動き（E8: ブランチ・`v*` 以外のタグ・PR では Release を作らない）、タグと版の一致を最初に検査し、Release のジョブ1つだけが `contents: write`・`concurrency`（`cancel-in-progress: false`）・`if: startsWith(github.ref, 'refs/tags/v')` を持ち、`softprops/action-gh-release@v3` で Release を作るか更新して添付する（E7: 同じタグの再実行で Release を作り直さず、同名の添付は置き換えて重複させない）。
3. SC6: release.yml の成果物のジョブが、T003 のスクリプトを `ubuntu:26.04`・`fedora:44`・`fedora:45` のちょうど3つの行列で呼び、そのパッケージと `SHA256SUMS` を添付する（E9: 範囲は裁定 (A) で空ではないので、空の分岐は取らない）。N8: `release-notes.md` は対応する版をこの3つに限り、対応しない版を理由とともに書く。
4. N1: `secrets.CACHIX_AUTH_TOKEN` は4つの新しい workflow のどこでも `authToken:` の値としてだけ現れ、ログに出すステップが無い。token の値はどのファイルにも無い。
5. actionlint（`-shellcheck= -pyflakes=`）が4つの新しい workflow とルート `ci.yml` で警告なく通る。公開2つの `ci.yml` は e186de3 から変わらない（SC8）。
6. ルート `ci.yml` に、Nix で libsekka・fcitx5-sekka の flake とサブツリーだけのツリーをビルドし、`-m nixpkg` の E2E を一般ユーザーで走らせるジョブがあり、`tools-tests` ジョブが `pyyaml` を入れる。モノレポの `nix develop` で `import yaml` ができ、`tools/tests` 全体が通る。

## Verify

```bash
git diff --quiet e186de3 -- libsekka/.github/workflows/ci.yml fcitx5-sekka/.github/workflows/ci.yml flake.lock && test "$(grep -rhoE 'secrets\.CACHIX_AUTH_TOKEN' libsekka/.github fcitx5-sekka/.github .github/workflows | wc -l)" = "$(grep -rhE '^\s*authToken:\s*\$\{\{\s*secrets\.CACHIX_AUTH_TOKEN\s*\}\}\s*$' libsekka/.github/workflows/nix.yml fcitx5-sekka/.github/workflows/nix.yml | wc -l)" && nix develop --command python3 -c 'import yaml' && test -f tools/tests/test_public_workflows.py && nix develop --command python3 -m pytest -p no:cacheprovider tools/tests && nix shell --inputs-from . nixpkgs#actionlint --command actionlint -shellcheck= -pyflakes= .github/workflows/ci.yml libsekka/.github/workflows/nix.yml libsekka/.github/workflows/release.yml fcitx5-sekka/.github/workflows/nix.yml fcitx5-sekka/.github/workflows/release.yml && (cd fcitx5-sekka && sh bin/check_libsekka_tag.sh)
```
<!-- 公開側の CI は milestone の中では動かせないので、静的な検査だけ。本番の確認（Cachix への push、Release の作成）は ship・merge・公開と作者の Cachix の準備の後の手作業。 -->

Heavy: no

## Log

- 2026-12-03 — created by planner
