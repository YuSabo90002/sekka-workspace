---
id: T002
title: .deb のファイル名から ~ を外して文書・テストを合わせ、公開 libsekka v0.12.0 で fcitx5-sekka/flake.lock を作る
wave: 1
deps: []
status: done
agent: build_t002
base: 476d10e2abd9ea803b294f8fd8713ec8869a844d
worktree: null
task_branch: null
files:
  - libsekka/packaging/build-packages.sh
  - fcitx5-sekka/packaging/build-packages.sh
  - .github/ci/packages.sh
  - libsekka/README.md
  - libsekka/README.en.md
  - fcitx5-sekka/README.md
  - fcitx5-sekka/README.en.md
  - libsekka/.github/release-notes.md
  - fcitx5-sekka/.github/release-notes.md
  - tools/tests/test_readme_install.py
  - fcitx5-sekka/flake.lock
---

# T002 — .deb のファイル名から ~ を外して文書・テストを合わせ、公開 libsekka v0.12.0 で fcitx5-sekka/flake.lock を作る

## Context

公開 libsekka の v0.12.0 の Release で、GitHub が添付のファイル名の `~` を `.` に替えたので、.deb は `libsekka_0.12.0-1.ubuntu26.04_amd64.deb` として公開され、`SHA256SUMS`・README・release-notes の `libsekka_0.12.0-1~ubuntu26.04_amd64.deb` と合わなかった（公開中の v0.12.0 は orchestrator が手で `SHA256SUMS` と本文を直した。DOCS-AUDIT #31〜#36）。ユーザーの裁定「2. (a)」: パッケージの中の版（`<版>-1~ubuntu26.04`、dpkg の版の順序のため）はそのままにし、ファイル名だけを `…-1.ubuntu26.04_amd64.deb` にして、文書・テストを合わせる。

`~` の出どころ（evidence-codebase.md）:

- `libsekka/packaging/build-packages.sh:59` `release="1~ubuntu${VERSION_ID}"`、`:142` `nfpm package --config "$src_dir/packaging/nfpm.yaml" --packager "$format" --target "$out_dir/"`（`--target` がディレクトリなので nFPM が `<name>_<version>-<release>_<arch>.deb` の既定の名前を作る）、`:146` `package="$out_dir/libsekka_${version}-${release}_amd64.deb"`、`:14` のコメント `#   libsekka_<version>-1~ubuntu26.04_amd64.deb   on Ubuntu 26.04`。
- `fcitx5-sekka/packaging/build-packages.sh:73`・`:194`・`:198`・`:21` が同じ形。
- `.github/ci/packages.sh:164-165` `lib_pkg="libsekka_${lib_version}-1~ubuntu26.04_amd64.deb"`・`addon_pkg="fcitx5-sekka_${addon_version}-1~ubuntu26.04_amd64.deb"`（コンテナで作ったパッケージを確かめる）。`:133` は `/out/libsekka_*.deb` の glob。
- `release.yml`（両サブツリー）は `dist/*.deb` の glob で、`SHA256SUMS` は `sha256sum -- *.deb *.rpm` で作るので、ファイル名が変われば一致する（変えない）。
- 文書: `libsekka/README.md:119,134`・`libsekka/README.en.md:132,147`・`fcitx5-sekka/README.md:282,299`・`fcitx5-sekka/README.en.md:324,342`・`libsekka/.github/release-notes.md:9,16`・`fcitx5-sekka/.github/release-notes.md:9,16`。テスト: `tools/tests/test_readme_install.py:154`（`sudo apt install ./libsekka_<>-1~ubuntu26.04_amd64.deb ./fcitx5-sekka_<>-1~ubuntu26.04_amd64.deb`）。
- 変えない: `libsekka/packaging/nfpm.yaml:10`・`fcitx5-sekka/packaging/nfpm.yaml:11` の `SEKKA_RELEASE` の説明（`"1~ubuntu26.04"` はパッケージの release の値で事実、E6）。

`fcitx5-sekka/flake.lock`（ユーザーの裁定「4. (a)」）: `fcitx5-sekka/flake.nix:7` の入力 `libsekka.url = "github:YuSabo90002/libsekka/v0.12.0";`。公開 libsekka の `v0.12.0` は `e6c8133798c71025a2e0ff1ea0a75669593b1a2d` で `flake.nix` を持つ。手順は `PUBLISHING.md:94-112`（`nix flake lock ./fcitx5-sekka` → `cd fcitx5-sekka && ./bin/check_libsekka_tag.sh`）。`check_libsekka_tag.sh` は lock があれば `nodes.libsekka.original.ref` も確かめる。inspect は下書きの作業ツリーで lock と確認が通ることを確かめた（DOCS-AUDIT.md）。`nixpkgs.follows = "libsekka/nixpkgs"` なので、lock の nixpkgs は公開 libsekka v0.12.0 の lock に従う。

## Approach

- 両 `build-packages.sh`: `release` の値はそのまま（N4）。.deb のときだけ、出力のファイル名を `<name>_<version>-1.ubuntu${VERSION_ID}_amd64.deb` と決め、nFPM の `--target` にそのファイルのパスを渡す（.rpm は今のままディレクトリでよい。名前に `~` が無い）。`package=` の期待するパスとコメントも同じ名前にする。コメントは英語。
- `.github/ci/packages.sh`: `:164-165` の期待する名前を `…-1.ubuntu26.04_amd64.deb` にし、コメントがあれば合わせる。インストールした後の確認に、.deb のパッケージの版（`dpkg-query -W -f='${Version}' libsekka`・`fcitx5-sekka`）がちょうど `<版>-1~ubuntu26.04` であることの確認を足す（SC3: 中の版は変わらない）。最後に一覧を出すところで、`~` を含むファイル名が無いことを確かめる。
- README 4つと release-notes 2つの .deb のファイル名（表と `sudo apt install` の例）だけを `…-1.ubuntu26.04_amd64.deb` に替える。ほかの文字・行は変えない。日英で同じ名前にする（N8）。
- `tools/tests/test_readme_install.py` の期待を同じ名前にする。`-1~ubuntu26.04_amd64.deb` が README・release-notes に残らないことの確認を足してよい。
- `nix flake lock ./fcitx5-sekka` で `fcitx5-sekka/flake.lock` を作る（手で書かない）。`(cd fcitx5-sekka && ./bin/check_libsekka_tag.sh)` が 0 で終わることを確かめる。`libsekka/flake.lock` は変えない。ガードの都合でスクリプトは `./bin/...` で呼ぶ。
- 公開リポジトリへの push・タグ、`gh release` の操作、origin の `mirror/*` の push はしない。Cachix のトークンの値をどこにも書かない（N6）。
- E2E は走らせない（このタスクの Verify に無い）。走らせる場合も `e2e/conftest.py` の隔離ハーネスだけで行う（N7）。

## Interface contract

- None

## Intent coverage

- SC3
- SC4
- SC5

## Acceptance criteria

1. SC3: 両 `build-packages.sh` が作る .deb のファイル名は `libsekka_<版>-1.ubuntu26.04_amd64.deb`・`fcitx5-sekka_<版>-1.ubuntu26.04_amd64.deb` で、`release="1~ubuntu${VERSION_ID}"` はそのまま。`bash .github/ci/packages.sh` が通り、作ったパッケージの一覧に `~` を含む名前が無く、インストールした .deb の版がちょうど `0.12.0-1~ubuntu26.04` で、.rpm は今と同じ名前（E5、N4）。
2. SC4: README 4つ・release-notes 2つの .deb のファイル名が `…-1.ubuntu26.04_amd64.deb` になり、これらに `-1~ubuntu26.04_amd64.deb` が残らない。`tools/tests/test_readme_install.py` の期待も同じ名前で、`tools/tests` が通る。`nfpm.yaml` の `SEKKA_RELEASE` の説明は変わらない（E6、N8）。
3. SC5: `fcitx5-sekka/flake.lock` の `nodes.libsekka.original.ref` が `v0.12.0`、`nodes.libsekka.locked.rev` が `e6c8133798c71025a2e0ff1ea0a75669593b1a2d`。`fcitx5-sekka` の根で `./bin/check_libsekka_tag.sh` が 0。`nix build ./fcitx5-sekka --no-link`（`--override-input` なし）が成功する。`libsekka/flake.lock` は変わらない（E7）。

## Verify

```bash
export LC_ALL=C && grep -qF 'release="1~ubuntu${VERSION_ID}"' libsekka/packaging/build-packages.sh && grep -qF 'release="1~ubuntu${VERSION_ID}"' fcitx5-sekka/packaging/build-packages.sh && grep -qF '1~ubuntu26.04' libsekka/packaging/nfpm.yaml && grep -qF '1~ubuntu26.04' fcitx5-sekka/packaging/nfpm.yaml && ! grep -qF -- '-1~ubuntu26.04_amd64.deb' libsekka/README.md libsekka/README.en.md fcitx5-sekka/README.md fcitx5-sekka/README.en.md libsekka/.github/release-notes.md fcitx5-sekka/.github/release-notes.md tools/tests/test_readme_install.py .github/ci/packages.sh && grep -qF -- 'libsekka_<版>-1.ubuntu26.04_amd64.deb' libsekka/README.md && grep -qF -- 'libsekka_<version>-1.ubuntu26.04_amd64.deb' libsekka/README.en.md && grep -qF -- 'fcitx5-sekka_<版>-1.ubuntu26.04_amd64.deb' fcitx5-sekka/README.md && grep -qF -- 'fcitx5-sekka_<version>-1.ubuntu26.04_amd64.deb' fcitx5-sekka/README.en.md && grep -qF -- 'libsekka_<version>-1.ubuntu26.04_amd64.deb' libsekka/.github/release-notes.md && grep -qF -- 'fcitx5-sekka_<version>-1.ubuntu26.04_amd64.deb' fcitx5-sekka/.github/release-notes.md && python3 -c 'import json,sys; n=json.load(open("fcitx5-sekka/flake.lock"))["nodes"]["libsekka"]; sys.exit(0 if n["original"]["ref"]=="v0.12.0" and n["locked"]["rev"]=="e6c8133798c71025a2e0ff1ea0a75669593b1a2d" else 1)' && (cd fcitx5-sekka && ./bin/check_libsekka_tag.sh) && git diff --quiet HEAD -- libsekka/flake.lock && nix build ./fcitx5-sekka --no-link && nix develop --command python3 -m pytest -p no:cacheprovider tools/tests && { out="$(bash .github/ci/packages.sh 2>&1)"; rc=$?; printf '%s\n' "$out" | tail -n 30; test "$rc" = 0; } && printf '%s\n' "$out" | grep -qF 'libsekka_0.12.0-1.ubuntu26.04_amd64.deb' && printf '%s\n' "$out" | grep -qF 'fcitx5-sekka_0.12.0-1.ubuntu26.04_amd64.deb' && printf '%s\n' "$out" | grep -qF 'libsekka-0.12.0-1.fc44.x86_64.rpm' && ! printf '%s\n' "$out" | grep -E '\.deb$' | grep -qF '~'
```
<!-- packages.sh は podman（無ければ docker）で ubuntu:26.04・fedora:44・fedora:45 のコンテナを使い、パッケージの中の版（0.12.0-1~ubuntu26.04）の確認はこのタスクが packages.sh に足す（AC1）。最後に一覧を出すので、その出力で名前を確かめる。nix build ./fcitx5-sekka は lock のとおり公開 libsekka v0.12.0 を GitHub から取る。git diff は libsekka/flake.lock がこのタスクで変わらないこと（隔離の再実行では HEAD が patch を含む）。 -->

Heavy: yes

## Log

- 2026-12-04 — created by orchestrator (quick lane)
- 2026-12-04 — build_t002（coder）: 実装した。
  - 両 `packaging/build-packages.sh`: `release="1~ubuntu${VERSION_ID}"` はそのまま。.deb のときだけ出力パスを `<name>_<版>-${release/\~/.}_amd64.deb`（= `…-1.ubuntu26.04_amd64.deb`）と先に決め、nFPM の `--target` にそのファイルを渡す。.rpm は従来どおりディレクトリを渡す。冒頭のコメント（英語）も新しい名前と理由に合わせた。
  - `.github/ci/packages.sh`: 期待する .deb 名を `…-1.ubuntu26.04_amd64.deb` に。インストール後の確認に `dpkg-query -W -f='${Version}'`（Ubuntu、`<版>-1~ubuntu26.04`）と `rpm -q --qf '%{VERSION}-%{RELEASE}'`（Fedora、`<版>-1.fc<NN>`）を libsekka・fcitx5-sekka の両方で足した（check_script に第3引数 addon_version）。最後の一覧の前に、`~` を含むパッケージのファイル名があれば fail にする確認を足した。
  - README 4つ・release-notes 2つ: .deb のファイル名（表と `sudo apt install` の例）の `-1~ubuntu26.04_amd64.deb` だけを `-1.ubuntu26.04_amd64.deb` に置き換えた（ほかの行は不変、日英で同じ名前）。`nfpm.yaml` は触れていない。
  - `tools/tests/test_readme_install.py`: apt の例の期待を新しい名前に。README 4つ・release-notes 2つに `~ubuntu26.04_amd64.deb` が無く `-1.ubuntu26.04_amd64.deb` があることを確かめるテスト `test_deb_のファイル名にチルダが無い` を足した（Verify の `! grep -qF -- '-1~ubuntu26.04_amd64.deb' … test_readme_install.py` に掛からないよう、テスト中の文字列は `-1` を付けない形にした）。
  - `fcitx5-sekka/flake.lock`: `nix flake lock ./fcitx5-sekka` で作成。`libsekka` は original.ref `v0.12.0`、locked.rev `e6c8133798c71025a2e0ff1ea0a75669593b1a2d`。`(cd fcitx5-sekka && ./bin/check_libsekka_tag.sh)` は 0。`libsekka/flake.lock` は不変。
  - Verify: 終了コード 0（`VERIFY_EXIT=0`）。tools/tests 153 passed、`nix build ./fcitx5-sekka --no-link` 成功、packages.sh は「all packages built and checked」、一覧は `ubuntu-26.04/libsekka_0.12.0-1.ubuntu26.04_amd64.deb`・`ubuntu-26.04/fcitx5-sekka_0.12.0-1.ubuntu26.04_amd64.deb`・`fedora-4{4,5}/…-1.fc4{4,5}.x86_64.rpm`（`~` を含む名前なし）。
  - 実行上の注意（2点、Verify の文面は変えていない）: (1) ガードが `bash .github/ci/packages.sh` を「ファイルからコマンドを読む」として拒むので、`./.github/ci/packages.sh` で呼んだ（実行ビットあり、同じスクリプト）。(2) この実行環境では `out` が環境変数としてエクスポート済み（`out=/home/yuta/Documents/sekka-fcitx5/outputs/out`、nix のシェルの残り）で、Verify の `out="$(…packages.sh…)"` が子プロセスの環境に入り E2BIG（`tail: Argument list too long`、126）になった。先頭に `unset out;` を付けて再実行して通った。隔離の再実行でも `out` が環境にあれば同じことが起きる。
  - 公開リモートへの push・タグ・`gh release`・`mirror/*` の操作はしていない。Cachix のトークンには触れていない。E2E は走らせていない。
- 2026-12-04 — orchestrator Verify (isolate gsd-path-task/T002): pass, exit 0; output tail:
  ```
  	libxkbcommon.so.0 => /lib64/libxkbcommon.so.0 (0x000077b7b1796000)
  	libuuid.so.1 => /lib64/libuuid.so.1 (0x000077b7b178c000)
  	libsystemd.so.0 => /lib64/libsystemd.so.0 (0x000077b7b1640000)
  	libm.so.6 => /lib64/libm.so.6 (0x000077b7b1524000)
  	/lib64/ld-linux-x86-64.so.2 (0x000077b7b2078000)
  check ok: grep -q libsekka.so.0.12 => /
  check ok: every library of sekka.so resolves
  check ok: [ 444 = 444 ]
  check ok: test -s /usr/share/doc/fcitx5-sekka/LICENSE.dictionary
  packages.sh: ok: fedora:45
  packages.sh: packages in /tmp/sekka-packages.k83siu:
  fedora-44/fcitx5-sekka-0.12.0-1.fc44.x86_64.rpm
  fedora-44/libsekka-0.12.0-1.fc44.x86_64.rpm
  fedora-45/fcitx5-sekka-0.12.0-1.fc45.x86_64.rpm
  fedora-45/libsekka-0.12.0-1.fc45.x86_64.rpm
  ubuntu-26.04/fcitx5-sekka_0.12.0-1.ubuntu26.04_amd64.deb
  ubuntu-26.04/libsekka_0.12.0-1.ubuntu26.04_amd64.deb
  packages.sh: all packages built and checked
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/task/T002' is dirty
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/task/T002' is dirty
  ```
