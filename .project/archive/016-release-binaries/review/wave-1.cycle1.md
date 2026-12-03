# Review — wave 1, cycle 1

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 3

検査の方式: immutable patch（sidecar はレビュー基点 2aba5a1967d8b5eb8f06257e369ee869d5493d34 の結合チェックアウト。判定は記録済みの commit を `git show`・`git diff` で直接読んだ）。同一性: T001 の landing f7c42c1 の親は base ed78eaf と一致、T002 の landing 5e7ecb0 の親は base 2a2c408 と一致。T003 の landing 176af8b の親は 714b8a1 で base c1fd4b0 と異なるが、T003 の files（`libsekka/packaging/*`・`fcitx5-sekka/packaging/*`・`.github/ci/packages.sh`）は c1fd4b0..714b8a1 で一度も変わらず（`git diff --stat` 空）両方に存在しないので、base に `714b8a1..176af8b` の patch を当てた結果の blob は landing の blob と同じ。176af8b..2aba5a1 で `.project/` の外の変更は無く（`git diff --stat` 空）、レビュー基点の製品の blob は各 landing と同じ。Verify の証拠は各 task の Log の orchestrator Verify と `.git/gsd-path/dispatch/gsd-path-M016/<task>/manual-*/verify.json`（読むだけ。再実行していない）。

## T001 — 公開 libsekka のツリーに flake を足し、fenix の 1.100.1 と cargo-c で libsekka のパッケージを出す: pass

- ✅ T001/AC1 — orchestrator Verify（isolate gsd-path-task/T001、2回目）pass, exit 0（verify.json `manual-2026-12-03T145205+0000` の exit_code 0、base ed78eaf）。Verify は `git ls-files --error-unmatch libsekka/flake.nix libsekka/flake.lock`、`nix build ./libsekka --no-link --print-out-paths`、`test -e lib/libsekka.so.0.11`、`readelf -d` の `Library soname: [libsekka.so.0.11]`、`pkg-config --modversion sekka` = 0.11.0、`include/sekka/sekka.h`、`test -x bin/sekka-dict-tool`、`test ! -e lib64` を `set -euo pipefail` で全部通している。f7c42c1 に `libsekka/flake.nix`・`libsekka/flake.lock` が追跡されている。
- ✅ T001/AC2 — E1: `libsekka/flake.nix` は `cargoToml = lib.importTOML ./Cargo.toml;` と `version = cargoToml.package.version;` で版を読み、`git grep -c '0\.11\.0'` は 0 件（Verify 冒頭の `! grep -qF '0.11.0' libsekka/flake.nix` も通過）。SONAME は AC1 の readelf で確認済み。
- ✅ T001/AC3 — `libsekka/flake.nix` の `channel = "1.100.1";` はモノレポ根の `rust-toolchain.toml` の `channel = "1.100.1"` と同じ。Verify の記録で `tools/tests/test_libsekka_flake.py .....`（5件）を含む tools/tests 65 passed。テストは channel 一致・版の非重複と importTOML/cargoLock・`../` 不在・inputs・flake.lock の nixpkgs `original.ref = nixos-26.11` を検査（flake.lock の `nodes.nixpkgs.original` は `{"owner":"NixOS","ref":"nixos-26.11",...}` を直接確認）。
- ✅ T001/AC4 — 修理後の Verify が `git ls-files -z -- libsekka | tar ... | tar -x -C "$T"` で取り出したサブツリーに対して `nix build "path:$T/libsekka" --no-link` を通している（exit 0）。landing commit の libsekka は index と同じ内容なので `git archive HEAD libsekka` と同じツリー。`flake.nix` に `../` は無い。
- ✅ T001/AC5 — `libsekka/flake.nix` に `doCheck`・`checkFlags`・`dontCheck` が無く、既定の checkPhase（cargoCheckHook）は有効。`nix build` の成功がその checkPhase の成功を含み、Log に 625 passed・0 failed・1 ignored（既存の `#[ignore]`）。N5: テスト・期待値の変更なし（T001 の diff は files の3つと task ファイルだけ）。`git diff e186de3 2aba5a1 -- libsekka/src libsekka/Cargo.toml libsekka/Cargo.lock` は空。
- ✅ T001/IF1 — inputs `nixpkgs.url = "github:NixOS/nixpkgs/nixos-26.11"` と `fenix`（`inputs.nixpkgs.follows = "nixpkgs"`）、出力 `packages.x86_64-linux.default = libsekka`、`--libdir=lib` を明示（`libsekka/flake.nix`）。出力の中身は AC1 の Verify で確認。`libsekka/flake.lock` はコミット済み。
- ✅ 範囲 — f7c42c1 の変更は `libsekka/flake.nix`・`libsekka/flake.lock`・`tools/tests/test_libsekka_flake.py`（files）と task ファイル（`status`・`agent`・`base` と Log の追記だけ。契約本文の変更なし）。

Warnings (non-blocking):
- AC4 は文言上 `git archive HEAD` を指すが、記録された Verify は plan-defect 修理後の index からの取り出し（`git ls-files`）。landing commit の内容と同一なので criterion は満たす。

Contract violations (blocking):
- なし

## T002 — 公開 fcitx5-sekka のツリーに flake を足し、マスター辞書入りのアドオンのパッケージを出す: pass

- ✅ T002/AC1 — orchestrator Verify（isolate gsd-path-task/T002）pass, exit 0（verify.json `manual-2026-12-03T145643+0000`、base 2a2c408）。Verify は `git ls-files --error-unmatch fcitx5-sekka/flake.nix`、`nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link --print-out-paths`、`lib/fcitx5/sekka.so`・`share/fcitx5/addon/sekka.conf`・`share/fcitx5/inputmethod/sekka.conf` の存在、`test ! -e lib64`、Verify の前後で `fcitx5-sekka/flake.lock` が無いことを確かめる。`fcitx5-sekka/flake.nix:7` は `libsekka.url = "github:YuSabo90002/libsekka/v0.11.0";`。レビュー基点の `git ls-tree` にも `fcitx5-sekka/flake.lock` は無い。
- ✅ T002/AC2 — E2: `fcitx5-sekka/flake.nix` は `pkgs.fetchurl { url = ".../skk-dev/dict/${skkJisyoCommit}/SKK-JISYO.L"; sha256 = "c791f578d1b4040fce282db29bc22b2cc7ea46f83e269fab2e0fa779e2967e40"; }`（commit `14a1df7ec8f84410f5fb006978cf00878768150a`）で取り、`cmakeFlags` に `-DSEKKA_SKKJISYO_SOURCE=${skkJisyoL}` を渡すので `FetchSkkJisyo.cmake` の `file(DOWNLOAD)` の分岐に入らない（`FetchSkkJisyo.cmake:39` の `if(SEKKA_SKKJISYO_SOURCE)`）。sandbox の中でビルドが通ったことが Verify の成功で示される。値の一致は `test_dictionary_pin_matches_fetch_skk_jisyo` が検査（記録で pass）。
- ✅ T002/AC3 — E3: Verify の `test "$(stat -L -c %a "$out/share/fcitx5/sekka/master-dict.db")" = 444` が通過。Log に `-r--r--r--`。
- ✅ T002/AC4 — E4（held-out）: Verify の記録で `tools/tests/test_fcitx5_sekka_flake.py .......`（7 passed）。テストは実ツリーで `check_libsekka_tag.sh` が exit 0（`test_e4_check_passes_on_real_tree`）、CMakeLists.txt の版だけ変えた tmp で exit 1（`test_e4_check_fails_when_only_cmake_version_changes`）、flake のタグだけ変えた tmp で exit 1（`test_e4_check_fails_when_only_flake_tag_changes`）、`original.ref` が食い違う flake.lock で exit 1・一致で exit 0（`test_e4_check_reads_flake_lock`）を確かめる。Verify 本体の `(cd fcitx5-sekka && sh bin/check_libsekka_tag.sh)` も通過。
- ✅ T002/AC5 — Verify が `nix build ./fcitx5-sekka#fcitx5-with-sekka ...` の出力に `lib/fcitx5/sekka.so`・`share/fcitx5/sekka/master-dict.db` があること、`nix build --inputs-from ./libsekka nixpkgs#fcitx5` の版が `sort -V` で 5.1.13 以上であること、`ldd sekka.so` の `libFcitx5Core.so.7` の store path が `nix path-info -r "$fx"` の closure にあることを確かめて通過。Log に fcitx5-5.1.23。
- ✅ T002/AC6 — Verify の `nix profile add --profile "$P/profile" ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file` と `test -e "$P/profile/lib/fcitx5/sekka.so"`（`P=$(mktemp -d)`）が通過。既定のプロファイルには触れていない。
- ✅ T002/AC7 — Verify が `git ls-files -z -- libsekka fcitx5-sekka` で取り出したツリーに `nix build "path:$T/fcitx5-sekka" --override-input libsekka "path:$T/libsekka" --no-write-lock-file --no-link` を通した（verify.json の stderr に `path:/tmp/.../fcitx5-sekka` の lock を書かない警告が出て exit 0）。`flake.nix` に `../` は無い。
- ✅ T002/AC8 — N3: `meta.license = [ gpl3Plus gpl2Plus ]`、`meta.longDescription` に skk-dev/dict の URL・固定コミット・GPL-2.0-or-later、`postInstall` で `$out/share/doc/fcitx5-sekka/DICTIONARY`（出典・コミット・URL・GPL-2.0-or-later）を 0444 で入れる。`git diff e186de3 2aba5a1 -- fcitx5-sekka/src fcitx5-sekka/CMakeLists.txt fcitx5-sekka/cmake` は空（Verify の `git diff --quiet e186de3 -- ...` も通過）。
- ✅ T002/IF1 — libsekka の契約: T001 の出力（`packages.x86_64-linux.default`、`bin/sekka-dict-tool`）を `libsekka.packages.${system}.default` と `-DSEKKA_DICT_TOOL=${libsekkaPkg}/bin/sekka-dict-tool` で消費。入力名 `nixpkgs` を `follows = "libsekka/nixpkgs"` で使う。
- ✅ T002/IF2 — `fcitx5-sekka/flake.nix`: `libsekka.url = "github:YuSabo90002/libsekka/v0.11.0"`（`sekka_version.sh` の出力と一致、check_libsekka_tag.sh が通過）、`nixpkgs.follows = "libsekka/nixpkgs"`、`packages.x86_64-linux.{default,fcitx5-sekka,fcitx5-with-sekka}`、`fcitx5-with-sekka = pkgs.qt6Packages.fcitx5-with-addons.override { addons = [ fcitx5-sekka ]; }`。出力の中身は AC1・AC3・AC5 の Verify で確認。flake.lock は作られていない。
- ✅ T002/IF3 — `fcitx5-sekka/bin/check_libsekka_tag.sh`（mode 100755、POSIX sh、英語のコメント）: 引数なし、`flake.nix` のタグと（あれば）`flake.lock` の `nodes.<root.inputs.libsekka>.original.ref` を `v` + `sh bin/sekka_version.sh` と比べ、不一致・読めないときは `fail()` で stderr に理由を出し exit 1。挙動は AC4 の held-out テストで確認。
- ✅ 範囲 — 5e7ecb0 の変更は `fcitx5-sekka/flake.nix`・`fcitx5-sekka/bin/check_libsekka_tag.sh`・`tools/tests/test_fcitx5_sekka_flake.py`（files）と task ファイル（`status`・`agent`・`base` と Log の追記だけ）。

Warnings (non-blocking):
- AC7 は文言上 `git archive HEAD` を指すが、記録された Verify は index からの取り出し。landing commit と同一内容なので criterion は満たす。

Contract violations (blocking):
- なし

## T003 — Ubuntu 26.04 と Fedora 44・45 のコンテナで libsekka と fcitx5-sekka の deb・rpm を作るスクリプトを足す: pass

- ✅ T003/AC1 — orchestrator Verify（isolate gsd-path-task/T003）pass, exit 0（verify.json `manual-2026-12-03T153101+0000`、base c1fd4b0）。stdout に `packages.sh: ok: ubuntu:26.04`・`ok: fedora:44`・`ok: fedora:45` と、新しいコンテナでの `check ok: [ 0.11.0 = 0.11.0 ]`（pkg-config）、`check ok: sekka-dict-tool convert ...`、`check ok: grep -q libsekka.so.0.11 => /`、`check ok: every library of sekka.so resolves`、`check ok: [ 444 = 444 ]`、`check ok: test -s /usr/share/doc/fcitx5-sekka/LICENSE.dictionary` が各イメージで出る。最後の一覧は `ubuntu-26.04/libsekka_0.11.0-1~ubuntu26.04_amd64.deb`・`ubuntu-26.04/fcitx5-sekka_0.11.0-1~ubuntu26.04_amd64.deb`・`fedora-44/libsekka-0.11.0-1.fc44.x86_64.rpm`・`fedora-44/fcitx5-sekka-0.11.0-1.fc44.x86_64.rpm`・`fedora-45/libsekka-0.11.0-1.fc45.x86_64.rpm`・`fedora-45/fcitx5-sekka-0.11.0-1.fc45.x86_64.rpm` の6つで、Interface contract の名前と一致。
- ✅ T003/AC2 — 記録の stdout 冒頭に `packages.sh: ok: libsekka refuses to run on the host (build-packages.sh: must run as root inside a disposable container)`、同じく fcitx5-sekka、`packages.sh: ok: both scripts refuse an unsupported release`（os-release を Ubuntu 24.04 に差し替え）。両スクリプトは root・`/.dockerenv`・`/run/.containerenv`・`GITHUB_ACTIONS=true` の判定と `/etc/os-release` の `case` を、パッケージを入れる段（1）より前に置いている。
- ✅ T003/AC3 — 版は `Cargo.toml` の `[package] version`（awk）、`CMakeLists.txt` の `project(fcitx5-sekka VERSION …)`（sed）、`sh bin/sekka_version.sh` から読み、nFPM には `${SEKKA_VERSION}`・`${SEKKA_LIB_VERSION}` で渡す。`git grep '0\.11\.0' 176af8b -- libsekka/packaging fcitx5-sekka/packaging .github/ci/packages.sh` は 0 件（Verify 冒頭の `! grep -qF '0.11.0' ...` も通過）。
- ✅ T003/AC4 — N3: `fcitx5-sekka/packaging/LICENSE.dictionary` に `https://github.com/skk-dev/dict`、Commit `14a1df7ec8f84410f5fb006978cf00878768150a`、SHA256、GPL-2.0-or-later、SKK-JISYO.L の著作権表示と GPL v2 の全文（64行目〜）。`fcitx5-sekka/packaging/nfpm.yaml` の `license: GPL-3.0-or-later AND GPL-2.0-or-later` と description の出典の一文。パッケージ内の `/usr/share/doc/fcitx5-sekka/LICENSE.dictionary` は AC1 の検査で確認。
- ✅ T003/AC5 — `git diff e186de3 2aba5a1 -- libsekka/src fcitx5-sekka/src fcitx5-sekka/CMakeLists.txt libsekka/.github/workflows/ci.yml fcitx5-sekka/.github/workflows/ci.yml` は空（Verify の `git diff --quiet e186de3 -- ...` も通過）。
- ✅ T003/IF1 — `libsekka/packaging/build-packages.sh <out-dir>`: 引数1つ、libsekka の根（`Cargo.toml`・`packaging/nfpm.yaml`）を確かめ、`ubuntu:26.04` → deb（libdir `/usr/lib/x86_64-linux-gnu`、release `1~ubuntu26.04`）、`fedora:44|45` → rpm（`/usr/lib64`、`1.fc<NN>`）、それ以外は exit 1。書くのは `libsekka_${version}-${release}_amd64.deb` か `libsekka-${version}-${release}.x86_64.rpm` の1つで、無ければ exit 1。
- ✅ T003/IF2 — `fcitx5-sekka/packaging/build-packages.sh <libsekka-src-dir> <out-dir>`: 引数2つ、`<libsekka-src-dir>` の libsekka をコンテナの `/usr` に cinstall してビルドに使い、パッケージには同梱しない。名前は `fcitx5-sekka_<版>-1~ubuntu26.04_amd64.deb`／`fcitx5-sekka-<版>-1.fc<NN>.x86_64.rpm`。nfpm.yaml の依存は deb で `libsekka (>= ${SEKKA_LIB_VERSION})`・`libfcitx5core7`、rpm で `libsekka >= ${SEKKA_LIB_VERSION}`・`libFcitx5Core.so.7()(64bit)`。`LICENSE.dictionary` を `/usr/share/doc/fcitx5-sekka/` に入れる。
- ✅ T003/IF3 — `.github/ci/packages.sh` の `images=(ubuntu:26.04 fedora:44 fedora:45)` でちょうど3つ。各スクリプトの `case` も同じ3つだけを受け付ける。
- ✅ 範囲 — 714b8a1..176af8b の変更は files の6つと task ファイル（`status`・`agent`・`base` と Log の追記だけ）。Log が報告した追跡外の `fcitx5-sekka/packaging/build-packages.sh.bak` はコミットに無く、レビュー基点の `git ls-tree` にも無い。N2: T003 の diff に `git push`・`git tag`・`gh release`・`mirror.sh` は無い。

Warnings (non-blocking):
- Approach は「辞書は CMake の `FetchSkkJisyo.cmake` が固定コミット・SHA256 で取る」としていたが、既存の不具合（`FetchSkkJisyo.cmake:32` の `SEKKA_SKKJISYO_SHA256` の `set()` に `CACHE STRING` が無い）のため、`build-packages.sh` が同じファイルから固定値を sed で読み、自分で取得・検証して `-DSEKKA_SKKJISYO_SOURCE` で渡している。固定の出どころは1か所のままで、AC は満たす。不具合の修正は wave 3 の T007 に回っており、T007 が `set(SEKKA_SKKJISYO_SHA256 "<hash>"` の行頭の形を保つこと（この sed と `test_fcitx5_sekka_flake.py` の正規表現が読む）を T007 のレビューで確かめること。
- T003 の Verify は T001・T002 の land 前の base c1fd4b0 で走った。T003 は Nix を使わず files も重ならないので証拠として有効。

Contract violations (blocking):
- なし

## Intent coverage

### SC1 — 公開 libsekka のツリー（モノレポの `libsekka/`）に `flake.nix` と `flake.lock` があり、`packages.x86_64-linux.default` が libsekka を出す。モノレポの根で `nix build ./libsekka` が通り、結果に `lib/libsekka.so.0.11`（SONAME）・`lib/pkgconfig/sekka.pc`（`pkg-config --modversion sekka` が `0.11.0`）・C ヘッダ・`bin/sekka-dict-tool` がある。: pass
- ✅ T001 の orchestrator Verify（exit 0）が `nix build ./libsekka` を根から通し、`lib/libsekka.so.0.11`・SONAME `libsekka.so.0.11`・`sekka.pc` の modversion 0.11.0・`include/sekka/sekka.h`・実行可能な `bin/sekka-dict-tool` を確認。`libsekka/flake.nix`・`libsekka/flake.lock` は f7c42c1 で追跡。
- ✅ E1（criterion SC1）: 版は `lib.importTOML ./Cargo.toml` から取り、`libsekka/flake.nix` に `0.11.0` の文字列は無い（`git grep` 0 件、`test_version_is_read_from_cargo_toml` pass）。SONAME は `libsekka.so.0.11`。

### SC2 — 公開 fcitx5-sekka のツリー（モノレポの `fcitx5-sekka/`）に `flake.nix` と `flake.lock` があり、入力 `libsekka` は公開 libsekka の flake（`github:YuSabo90002/libsekka`、タグで固定）。`packages.x86_64-linux.default` が fcitx5 のアドオン（`sekka.so`、addon・inputmethod の `sekka.conf`）と、SKK-JISYO.L（今の `FetchSkkJisyo.cmake` と同じ固定コミット・SHA256）から生成した `share/fcitx5/sekka/master-dict.db`（0444）を出す。モノレポの根で `nix build ./fcitx5-sekka --override-input libsekka path:./libsekka` がネットワークを固定ハッシュの取得以外に使わずに通る。: pass
- ✅ `fcitx5-sekka/flake.nix` は f7c42c1 の後の 5e7ecb0 で追跡され、`libsekka.url = "github:YuSabo90002/libsekka/v0.11.0"`（タグ）。T002 の orchestrator Verify（exit 0）が `nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file` を根から通し、`lib/fcitx5/sekka.so`・2つの `sekka.conf`・`master-dict.db`（`stat -L -c %a` = 444）を確認。
- ✅ E2（criterion SC2）: SKK-JISYO.L は `fetchurl`（fixed-output、commit `14a1df7…`・sha256 `c791f578…`、`FetchSkkJisyo.cmake:30-32` と同じ値で `test_dictionary_pin_matches_fetch_skk_jisyo` pass）で取り、`-DSEKKA_SKKJISYO_SOURCE` を渡すので CMake の `file(DOWNLOAD)` は走らない。sandbox の中のビルドが成功。
- ✅ E3（criterion SC2）: パッケージ内の `share/fcitx5/sekka/master-dict.db` は 0444（Verify の stat）。
- ✅ E4（held-out）: `tools/tests/test_fcitx5_sekka_flake.py` が T002 の Verify の記録で 7 passed（実ツリー exit 0、片方だけ版を変えた tmp で exit 1、食い違う flake.lock で exit 1）。
- ✅ N3（judgment）: パッケージの `meta.license = [ gpl3Plus gpl2Plus ]`・`meta.longDescription`・`$out/share/doc/fcitx5-sekka/DICTIONARY` が辞書の出典（skk-dev/dict、固定コミット）と GPL-2.0-or-later を示す。deb/rpm 側も T003 の `LICENSE.dictionary` と license 欄で示す。
- Excluded by C5: `fcitx5-sekka/` に `flake.lock` があること（公開 libsekka の `v0.11.0` に flake が無いので、リリースの手作業で作る。milestone の中では作らないことを Verify が確認）。
- Excluded by C6: 確かめるコマンドの `--override-input libsekka path:./libsekka` の形（`./libsekka --no-write-lock-file` に読み替え、その形で通過）。

## Summary for orchestrator

- blocked findings: なし
- repeat offenders: なし
- wave 1 の前提（PLAN の Goal）: (1) T001 Log と Verify — fenix 1.100.1 + makeRustPlatform + cargo-c で通り、出力は `lib/` だけ（`lib64` 無し）、checkPhase は有効のまま 625 passed。(2) T002 Verify — `--override-input libsekka ./libsekka --no-write-lock-file` で `lib/fcitx5/sekka.so`・2つの `sekka.conf`・0444 の `master-dict.db`。(3) T002 — flake.lock なしで評価でき、`nixpkgs.follows = "libsekka/nixpkgs"`（verify.json の stderr に `follows 'libsekka/nixpkgs'`）。(4) T002 — fcitx5 5.1.23、`libFcitx5Core.so.7` がその closure に解決、`fcitx5-with-sekka` に載る。(5) T003 — 3イメージで rustup 1.100.1・cargo-c 0.10.28・nFPM 2.49.0 により6つの .deb・.rpm を作成し新しいコンテナの検査も通過。どの前提も崩れていない。
- SC8 の該当部分: `git diff e186de3 2aba5a1` の `.project/` 外の変更は wave 1 の files の12個だけ。`libsekka/src`・`fcitx5-sekka/src`・`Cargo.toml`・`Cargo.lock`・`CMakeLists.txt`・`cmake/`・`e2e/`・ルートの `flake.nix`・公開2つの `ci.yml` は変わらず、C ABI・版 0.11.0 も変わらない（SC8 の判定は T004 の所有）。
- warnings worth a human eye: T003 の既存の不具合（`FetchSkkJisyo.cmake` の CACHE 抜け）は T007 で直す予定。T007 が固定値の行の形を保つかを wave 3 で見ること。
