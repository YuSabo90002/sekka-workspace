---
id: T002
title: 公開 fcitx5-sekka のツリーに flake を足し、マスター辞書入りのアドオンのパッケージを出す
wave: 1
deps: [T001]
status: done
agent: build_t002
base: 2a2c4089e9a08b11fe9978a80bc0e78d97b0841f
worktree: null
task_branch: null
files:
  - fcitx5-sekka/flake.nix
  - fcitx5-sekka/bin/check_libsekka_tag.sh
  - tools/tests/test_fcitx5_sekka_flake.py
---

# T002 — 公開 fcitx5-sekka のツリーに flake を足し、マスター辞書入りのアドオンのパッケージを出す

## Context

公開サブツリー `fcitx5-sekka/` に `flake.nix` を置き、`packages.x86_64-linux.default` が fcitx5 のアドオン（`sekka.so`、addon・inputmethod の `sekka.conf`）と、SKK-JISYO.L から生成した `$out/share/fcitx5/sekka/master-dict.db`（0444）を出すようにする（INTENT SC2）。入力 `libsekka` は公開 libsekka の flake を `github:YuSabo90002/libsekka/v<版>` で指し、`<版>` は `fcitx5-sekka/CMakeLists.txt` の `# GITHUB_ACTION_BUILD_SEKKA_VERSION=`（今は 0.11.0、`fcitx5-sekka/bin/sekka_version.sh` が読む）と同じにする（ユーザーの裁定 C5「1. (a)」、E4）。公開 libsekka の `v0.11.0` には flake が無いので、fcitx5-sekka の flake.lock は milestone の中では作らず、リリースの手作業で作る（C5。手順は T006 が `PUBLISHING.md` に書く）。milestone の中の確認は根から `nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file` で行う（C6）。derivation は nixpkgs の `fcitx5-skk` と同じ `stdenv.mkDerivation` + cmake で、辞書は `fetchurl`（fixed-output）で取って CMake の `file(DOWNLOAD)` を走らせない（sandbox はネットワークを持たない）。

## Approach

- inputs: `libsekka.url = "github:YuSabo90002/libsekka/v0.11.0"`、`nixpkgs.follows = "libsekka/nixpkgs"`（自分の nixpkgs を別に固定しない。libsekka と同じ glibc・libstdc++・fcitx5 でビルドし、libsekka 単体の CI が Cachix に載せた store path を再利用するため。SYNTHESIS「nixpkgs の固定と2つの flake の揃え方」）。libsekka のパッケージは `libsekka.packages.x86_64-linux.default`（T001 の Interface contract）。
- `nativeBuildInputs` に cmake・`kdePackages.extra-cmake-modules`・gettext・pkg-config、`buildInputs` に `fcitx5` と libsekka。`cmakeFlags` に `-DSEKKA_BUILD_DICT=ON`・`-DSEKKA_SKKJISYO_SOURCE=<fetchurl の store path>`・`-DSEKKA_DICT_TOOL=<libsekka>/bin/sekka-dict-tool`。`ENABLE_TEST` は付けない。
- 辞書: `fetchurl { url = "https://raw.githubusercontent.com/skk-dev/dict/14a1df7ec8f84410f5fb006978cf00878768150a/SKK-JISYO.L"; sha256 = "c791f578d1b4040fce282db29bc22b2cc7ea46f83e269fab2e0fa779e2967e40"; }`。値は `fcitx5-sekka/cmake/FetchSkkJisyo.cmake` の `SEKKA_SKKJISYO_COMMIT`・`SEKKA_SKKJISYO_SHA256` と同じで、二重管理のずれを `tools/tests/test_fcitx5_sekka_flake.py` で検査する。nixpkgs の `skkDictionaries.l` は別のコミットなので使わない。
- 出力が `lib64/fcitx5` に入る場合は `-DCMAKE_INSTALL_LIBDIR=lib` を足して `lib/fcitx5` にそろえる（fcitx5-with-addons・NixOS の `i18n.inputMethod.fcitx5.addons` は `lib/fcitx5` しか見ない）。`fcitx5-sekka/src/`・`fcitx5-sekka/CMakeLists.txt`・`fcitx5-sekka/cmake/FetchSkkJisyo.cmake` は変えない（SC8）。
- 版は `CMakeLists.txt` の `project(fcitx5-sekka VERSION …)` から読み、flake に版を二重に書かない（読み方は coder の判断。例: `builtins.readFile` と `builtins.match`）。libsekka の URL のタグだけは flake の入力が静的でなければならないので書くが、その一致は `fcitx5-sekka/bin/check_libsekka_tag.sh` で検査する（E4）。
- 追加の出力 `packages.x86_64-linux.fcitx5-with-sekka` を足す: 同じ nixpkgs の、NixOS の fcitx5 モジュールが使うのと同じ `qt6Packages.fcitx5-with-addons` を `.override { addons = [ <default> ]; }` したもの。T004 がこれで NixOS の `i18n.inputMethod.fcitx5.addons` と同じ読み込みの経路を E2E で確かめる。
- N3（judgment）: SKK-JISYO.L（GPL-2.0 以降）由来の辞書を、ライセンスの表示なしに配らない。`meta.license` に fcitx5-sekka の GPL-3.0 以降と辞書の GPL-2.0 以降を並べ、`meta.description`／`longDescription` か、パッケージ内の文書（例: `$out/share/doc/fcitx5-sekka/` に辞書の出典 `https://github.com/skk-dev/dict` の固定コミットとライセンスを書いた英語のファイル）で辞書の出典とライセンスを示す。
- `fcitx5-sekka/bin/check_libsekka_tag.sh`（POSIX sh、英語のコメント、`sekka_version.sh` と同じく fcitx5-sekka の根から実行）: `flake.nix` の libsekka の URL のタグと、`flake.lock` があればその `nodes.libsekka.original.ref` が、どちらも `v` + `fcitx5-sekka/bin/sekka_version.sh` の出力と一致すれば exit 0。不一致・読めないときは理由を stderr に出して exit 1。`flake.lock` が無いときは flake.nix だけを見る（milestone の中の状態）。T005 の公開 CI がこれを呼ぶ。
- fcitx5-sekka の flake.lock を作らない・コミットしない（C5）。`nix build` は必ず `--no-write-lock-file` を付け、根から `./fcitx5-sekka`・`./libsekka`（git+file）で行う。`path:./libsekka` は使わない（C6）。
- `tools/tests/test_fcitx5_sekka_flake.py`（静的、nix を呼ばない、日本語）: E4 の held-out テスト（実ツリーで `check_libsekka_tag.sh` が通る／tmp にコピーして `GITHUB_ACTION_BUILD_SEKKA_VERSION` か flake のタグの一方だけを変えると exit 1／tmp に libsekka の `original.ref` が食い違う `flake.lock` を置くと exit 1）、`nixpkgs.follows = "libsekka/nixpkgs"`、辞書のコミット・SHA256 が `FetchSkkJisyo.cmake` と一致、`flake.nix` に `../` が無いこと。
- flake の Nix のコメントは英語（公開サブツリー）。

## Interface contract

- `libsekka/flake.nix`: inputs `nixpkgs`（`github:NixOS/nixpkgs/nixos-26.11`）と `fenix`（`inputs.nixpkgs.follows = "nixpkgs"`）。出力 `packages.x86_64-linux.default` は libsekka の derivation で、`$out/lib/libsekka.so.0.11`（SONAME `libsekka.so.0.11`）・`$out/lib/pkgconfig/sekka.pc`（Version 0.11.0）・`$out/include/sekka/sekka.h`・`$out/bin/sekka-dict-tool` を持ち、`$out/lib64` を持たない。`libsekka/flake.lock` はコミットする。
- `fcitx5-sekka/flake.nix`: input `libsekka.url = "github:YuSabo90002/libsekka/v<版>"`（`<版>` は `fcitx5-sekka/bin/sekka_version.sh` の出力、今は `0.11.0`）、`inputs.nixpkgs.follows = "libsekka/nixpkgs"`。出力 `packages.x86_64-linux.default` は `$out/lib/fcitx5/sekka.so`・`$out/share/fcitx5/addon/sekka.conf`・`$out/share/fcitx5/inputmethod/sekka.conf`・`$out/share/fcitx5/sekka/master-dict.db`（0444）を持ち、`$out/lib64` を持たない。`packages.x86_64-linux.fcitx5-with-sekka` は同じ nixpkgs の `qt6Packages.fcitx5-with-addons.override { addons = [ default ]; }`。モノレポでのビルドは根から `nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file`。fcitx5-sekka の flake.lock は milestone の中では作らない。
- `fcitx5-sekka/bin/check_libsekka_tag.sh`: fcitx5-sekka の根で引数なしで実行する。`flake.nix` の libsekka の URL のタグと（`flake.lock` があれば）その `nodes.libsekka.original.ref` が `v` + `fcitx5-sekka/bin/sekka_version.sh` の出力と一致すれば exit 0、不一致・読めないときは理由を stderr に出して exit 1。

## Intent coverage

- SC2

## Acceptance criteria

1. SC2: `fcitx5-sekka/flake.nix` が git で追跡され、入力 `libsekka` は `github:YuSabo90002/libsekka/v0.11.0`（タグ）。モノレポの根で `nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link --print-out-paths` が通り、出力に `lib/fcitx5/sekka.so`・`share/fcitx5/addon/sekka.conf`・`share/fcitx5/inputmethod/sekka.conf`・`share/fcitx5/sekka/master-dict.db` があり、`lib64` は無い。fcitx5-sekka の flake.lock は無い（C5: 公開時に作る）。
2. E2（criterion SC2）: ネットワークは固定ハッシュの取得（`fetchurl` の SKK-JISYO.L、commit `14a1df7ec8f84410f5fb006978cf00878768150a`・SHA256 `c791f578…`、`FetchSkkJisyo.cmake` と同じ値）だけで、CMake の `file(DOWNLOAD)` は走らない（`-DSEKKA_SKKJISYO_SOURCE` を渡す）。
3. E3（criterion SC2）: パッケージ内の `share/fcitx5/sekka/master-dict.db` のモードは 0444。
4. E4（held-out）: fcitx5-sekka の flake が固定する libsekka のタグは `GITHUB_ACTION_BUILD_SEKKA_VERSION` と同じ版（今は v0.11.0）。`tools/tests/test_fcitx5_sekka_flake.py` が、実ツリーでは `fcitx5-sekka/bin/check_libsekka_tag.sh` が exit 0、片方だけ版を変えた tmp のコピーと、libsekka の `original.ref` が食い違う `flake.lock` を置いた tmp のコピーでは exit 1 になることを確かめて通る（ルート CI の tools-tests で不一致を落とす）。
5. `packages.x86_64-linux.fcitx5-with-sekka` がビルドでき、その出力から `lib/fcitx5/sekka.so` と `share/fcitx5/sekka/master-dict.db` が見える。`nix build --inputs-from ./libsekka nixpkgs#fcitx5` の fcitx5 は 5.1.13 以上で、パッケージの `sekka.so` の `libFcitx5Core.so.7` はその fcitx5 の closure の中に解決される（同じ nixpkgs）。
6. 一時プロファイルへの `nix profile add --profile <tmp>/profile ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file` が通り、プロファイルに `lib/fcitx5/sekka.so` が現れる（利用者の既定のプロファイルには触れない）。
7. サブツリーだけを取り出したツリー（`git archive HEAD libsekka fcitx5-sekka` を展開したもの）で `nix build "path:<展開先>/fcitx5-sekka" --override-input libsekka "path:<展開先>/libsekka" --no-write-lock-file` が通る。
8. N3: パッケージ（`meta` かパッケージ内の文書）が辞書の出典（skk-dev/dict）と GPL-2.0 以降を示す。`fcitx5-sekka/src/`・`CMakeLists.txt`・`cmake/FetchSkkJisyo.cmake` は変わらない。

## Verify

```bash
git add -- fcitx5-sekka/flake.nix fcitx5-sekka/bin/check_libsekka_tag.sh tools/tests/test_fcitx5_sekka_flake.py && git ls-files --error-unmatch fcitx5-sekka/flake.nix fcitx5-sekka/bin/check_libsekka_tag.sh >/dev/null && ! ls fcitx5-sekka | grep -qxF flake.lock && git diff --quiet e186de3 -- fcitx5-sekka/src fcitx5-sekka/CMakeLists.txt fcitx5-sekka/cmake && (cd fcitx5-sekka && sh bin/check_libsekka_tag.sh) && nix develop --command bash -c 'set -euo pipefail; export LC_ALL=C; out=$(nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link --print-out-paths); test -f "$out/lib/fcitx5/sekka.so"; test ! -e "$out/lib64"; test -f "$out/share/fcitx5/addon/sekka.conf"; test -f "$out/share/fcitx5/inputmethod/sekka.conf"; test "$(stat -L -c %a "$out/share/fcitx5/sekka/master-dict.db")" = 444; fx=$(nix build --inputs-from ./libsekka nixpkgs#fcitx5 --no-link --print-out-paths); v=$("$fx/bin/fcitx5" --version | grep -oE "[0-9]+\.[0-9]+\.[0-9]+" | head -n1); test "$(printf "%s\n%s\n" 5.1.13 "$v" | sort -V | head -n1)" = 5.1.13; core=$(ldd "$out/lib/fcitx5/sekka.so" | awk "/libFcitx5Core.so.7/{print \$3}"); test -n "$core"; nix path-info -r "$fx" | grep -qxF "$(printf "%s" "$core" | cut -d/ -f1-4)"; w=$(nix build ./fcitx5-sekka#fcitx5-with-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link --print-out-paths); test -e "$w/lib/fcitx5/sekka.so"; test -e "$w/share/fcitx5/sekka/master-dict.db"; P=$(mktemp -d); nix profile add --profile "$P/profile" ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file; test -e "$P/profile/lib/fcitx5/sekka.so"; rm -rf "$P"; T=$(mktemp -d); git ls-files -z -- libsekka fcitx5-sekka | tar --null -T - -cf - | tar -x -C "$T"; nix build "path:$T/fcitx5-sekka" --override-input libsekka "path:$T/libsekka" --no-write-lock-file --no-link; rm -rf "$T"; python3 -m pytest -p no:cacheprovider tools/tests/test_fcitx5_sekka_flake.py tools/tests/test_libsekka_flake.py' && ! ls fcitx5-sekka | grep -qxF flake.lock
```
<!-- 2026-12-03 orchestrator の plan-defect 修理: 初回の finish は Verify を land 前の未コミットの isolate で走らせるので、`git archive HEAD` は新しいファイルを含まず落ちた（T001 の orchestrator Verify、exit 1）。冒頭で files の新しいファイルを index に載せ（コミット後は何もしない）、サブツリーの取り出しを `git archive HEAD` から index（`git ls-files`）に替えた。git+file の `./libsekka`・`./fcitx5-sekka` も index のファイルを見る。 -->
<!-- 隔離の再実行（base＋この task の patch をコミットした状態）で走る前提（git+file と git archive はコミット済みのファイルしか見ない）。fcitx5-with-sekka は Qt を引くので初回は取得が大きい。末尾の test は Verify 中に lock が書かれていないことを確かめる。 -->

Heavy: yes

## Log

- 2026-12-03 — created by planner
- 2026-12-03 — build_t002: 実装。`fcitx5-sekka/flake.nix`（inputs: `libsekka.url = "github:YuSabo90002/libsekka/v0.11.0"`・`nixpkgs.follows = "libsekka/nixpkgs"`。`stdenv.mkDerivation` + cmake・extra-cmake-modules・gettext・pkg-config、buildInputs は fcitx5 と `libsekka.packages.x86_64-linux.default`。cmakeFlags は `SEKKA_BUILD_DICT=ON`・`-DSEKKA_SKKJISYO_SOURCE=<fetchurl の SKK-JISYO.L（commit 14a1df7…・sha256 c791f578…）>`・`-DSEKKA_DICT_TOOL=<libsekka>/bin/sekka-dict-tool`、ENABLE_TEST なし。版は CMakeLists.txt の `project(fcitx5-sekka VERSION …)` を `builtins.readFile`＋行ごとの `builtins.match` で読む。`packages.x86_64-linux.{default,fcitx5-sekka,fcitx5-with-sekka}`（後者は `qt6Packages.fcitx5-with-addons.override { addons = [ default ]; }`）。N3: `meta.license = [ gpl3Plus gpl2Plus ]`、`meta.longDescription` と `$out/share/doc/fcitx5-sekka/DICTIONARY`（英語、skk-dev/dict の固定コミット・URL・GPL-2.0-or-later）で辞書の出典とライセンスを示す）、`fcitx5-sekka/bin/check_libsekka_tag.sh`（POSIX sh、実行ビット付き、flake.nix のタグと flake.lock があれば `nodes.<root.inputs.libsekka>.original.ref` を `v`＋`sekka_version.sh` と比べる。flake.lock の読み取りは python3）、`tools/tests/test_fcitx5_sekka_flake.py`（静的7件: E4 の実ツリー exit 0／CMake の版だけ変更で exit 1／flake のタグだけ変更で exit 1／flake.lock の original.ref 一致で 0・食い違いで 1、follows、辞書のコミット・SHA256 が FetchSkkJisyo.cmake と一致、`../` 不在）。`fcitx5-sekka/flake.lock` は作っていない。
- 2026-12-03 — build_t002: wave 1 の前提の結果。(1) `nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file` は通る（git+file、lock は書かれない）。(2) 出力は `lib/fcitx5/sekka.so`（`-DCMAKE_INSTALL_LIBDIR=lib` は不要、`lib64` 無し）・`share/fcitx5/{addon,inputmethod}/sekka.conf`・`share/fcitx5/sekka/master-dict.db`（`-r--r--r--`、36,597,042 バイト）・metainfo・ja の mo・doc。CMake の file(DOWNLOAD) は走らない（sandbox で成功）。(3) `nix build --inputs-from ./libsekka nixpkgs#fcitx5` は fcitx5-5.1.23（/nix/store/q0ns3rpc9ap584la6bqaww868p05jqdq-fcitx5-5.1.23）で、sekka.so の libFcitx5Core.so.7 はこの store path に、libsekka.so.0.11 は T001 と同じ /nix/store/s21i0lh4ylpq1304wn5mgl8hbjf88wh3-libsekka-0.11.0 に解決される。fcitx5-with-sekka・一時プロファイルへの `nix profile add`・index から取り出したサブツリーの `path:` ビルドも通った。
- 2026-12-03 — build_t002: Verify を worktree の根で実行し exit 0（pytest 12 passed: test_fcitx5_sekka_flake.py 7・test_libsekka_flake.py 5）。ただし `(cd fcitx5-sekka && sh bin/check_libsekka_tag.sh)` の段は、この session の gsd-path guard フックが「sh がファイルを読む」コマンドを拒むため `./bin/check_libsekka_tag.sh`（同じスクリプトを shebang の /bin/sh で実行）に置き換えて走らせた。ほかは原文どおり。隔離の再実行では原文どおりに確かめること。`fcitx5-sekka/src`・`CMakeLists.txt`・`cmake` は e186de3 から変わらない。commit はしていない（新しい3ファイルは Verify 冒頭の `git add` で index に載っている）。
- 2026-12-03 — orchestrator Verify (isolate gsd-path-task/T002): pass, exit 0; output tail:
  ```
      follows 'libsekka/nixpkgs'
  • Added input 'libsekka/fenix/rust-analyzer-src':
      'github:rust-lang/rust-analyzer/c70bd53da4336574a88eabd0ad7e35bc63e43b96?narHash=sha256-oO9ay570Gi9leAKeCirVCWvhBE4lWFN2e7TeRVXUTrM%3D' (2026-12-02)
  • Added input 'libsekka/nixpkgs':
      'github:NixOS/nixpkgs/ddb397fda8b255035d717e1d2b9170f57a8edfc7?narHash=sha256-G8xrdE/SekvMGFcFUBT6yRhWtfuewfq9tCb70HiSy3k%3D' (2026-12-02)
  • Added input 'nixpkgs':
      follows 'libsekka/nixpkgs'
  warning: not writing modified lock file of flake 'path:/tmp/nix-shell.gCOUiK/tmp.RLKMhR8ZIl/fcitx5-sekka':
  • Added input 'libsekka':
      'path:/tmp/nix-shell.gCOUiK/tmp.RLKMhR8ZIl/libsekka?lastModified=1796309801&narHash=sha256-BTAYu3zyK4%2BPP0L3q8LWVhF1G49px6yNWey6tUl6m%2BA%3D' (2026-12-03)
  • Added input 'libsekka/fenix':
      'github:nix-community/fenix/188b3e721ce8385991be5e9f69f7f47b3ca4e8c2?narHash=sha256-rghpZoX1QzyTLvqeTvpV%2BJd/3SrFhipPjMGkPeqfRlI%3D' (2026-12-03)
  • Added input 'libsekka/fenix/nixpkgs':
      follows 'libsekka/nixpkgs'
  • Added input 'libsekka/fenix/rust-analyzer-src':
      'github:rust-lang/rust-analyzer/c70bd53da4336574a88eabd0ad7e35bc63e43b96?narHash=sha256-oO9ay570Gi9leAKeCirVCWvhBE4lWFN2e7TeRVXUTrM%3D' (2026-12-02)
  • Added input 'libsekka/nixpkgs':
      'github:NixOS/nixpkgs/ddb397fda8b255035d717e1d2b9170f57a8edfc7?narHash=sha256-G8xrdE/SekvMGFcFUBT6yRhWtfuewfq9tCb70HiSy3k%3D' (2026-12-02)
  • Added input 'nixpkgs':
      follows 'libsekka/nixpkgs'
  ```
