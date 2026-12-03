# Review — wave 3, cycle 1

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 3

検査の方式: immutable patch。sidecar は結合したチェックアウト（HEAD `cac956733d137ea63b8e95e1942920edbf7c1341`）で、記録した landing を `git show`/`git diff` で直接見た。同一性の証明:
- T007: landing `02e126f` の親 = 記録した base `cc0d463`。
- T005: landing `a4fa5f9` の親は `02e126f`（T007）で base `cc0d463` と違うが、`git diff cc0d463 02e126f -- libsekka/.github fcitx5-sekka/.github .github/workflows/ci.yml flake.nix tools/tests/test_public_workflows.py` が空（T007 と files が重ならない）なので、base に T005 のパッチを当てた結果の blob は landing の blob と同じ。
- T006: landing `cfbce84` の親 = 記録した base `2a46b5b`。
- 判定に使った sidecar のファイル: `git diff <landing> cac9567 -- <各 task の files>` がすべて空（landing の後に変更なし。landing 後のコミットは `.project/build/verify-ledger.jsonl` だけ）。
Verify は再実行していない。証拠は各 task の Log の orchestrator Verify と `.git/gsd-path/dispatch/gsd-path-M016/764f25746280aca0f2d9a1c12ba4764a3a950e1f/<task>/manual-*/verify.json`（3つとも `exit_code` 0、`regressions` 空）。

## T005 — 公開2リポジトリに Cachix へ push する nix.yml と v タグで Release を作る release.yml を足す: pass

- ✅ T005/AC1 — `libsekka/.github/workflows/nix.yml:5-9`・`fcitx5-sekka/.github/workflows/nix.yml:6-10` の `on` は `push.branches: [master]`・`push.tags: ["v*"]`・`pull_request`。`cachix/cachix-action@v17` に `name: sekka`・`authToken: ${{ secrets.CACHIX_AUTH_TOKEN }}`・`skipPush: ${{ github.event_name == 'pull_request' }}`（libsekka 28-32、fcitx5-sekka 34-38）の後に `nix build .#default`。E6: 再 push は cachix の既定（コメント 25-27）、PR では skipPush が真。`tools/tests/test_public_workflows.py` の `test_nix_triggers`・`test_nix_cachix_push` を含む 110 件が隔離 Verify で passed（verify.json、exit 0）。
- ✅ T005/AC2 — 2つの `release.yml` の `on` は `push.tags: ["v*"]` だけ（libsekka 5-7、fcitx5-sekka 92-94。branches・pull_request・workflow_dispatch なし: E8）。最初のジョブ `check-version` がタグと `Cargo.toml`／`CMakeLists.txt` の版を比べる（fcitx5-sekka は `check_libsekka_tag.sh` も）。`contents: write`・`concurrency`（`release-${{ github.ref }}`、`cancel-in-progress: false`）・`if: startsWith(github.ref, 'refs/tags/v')` は `release` ジョブだけ（workflow 既定は `contents: read`）。`softprops/action-gh-release@v3` で作成か更新（E7: 既存 Release の更新と overwrite_files 既定 true、concurrency で直列化）。`test_release_triggers_only_on_v_tags`・`test_release_permissions`・`test_release_job_order_and_guards` が passed。
- ✅ T005/AC3 — `packages` ジョブの行列 `image: ["ubuntu:26.04", "fedora:44", "fedora:45"]`（ちょうど3つ: C7）で `bash packaging/build-packages.sh dist`（libsekka）・`bash packaging/build-packages.sh libsekka-src dist`（fcitx5-sekka、`YuSabo90002/libsekka` の `v$(sh bin/sekka_version.sh)` を checkout）を呼び、`release` ジョブで `sha256sum -- *.deb *.rpm > SHA256SUMS` を作って `dist/*.deb`・`dist/*.rpm`・`dist/SHA256SUMS` を `fail_on_unmatched_files: true` で添付。E9: 範囲は C7 で空でなく空の分岐は無い。N8: 2つの `release-notes.md` は対応を Ubuntu 26.04 LTS・Fedora 44・45 に限り、Debian 13・12、Ubuntu 24.04・22.04（fcitx5 が 5.1.13 未満）、RHEL 8〜10・EPEL（fcitx5 が無い）、x86_64 以外を理由とともに「Releases without a package」に書く。N3: `fcitx5-sekka/.github/release-notes.md:39-43` が SKK-JISYO.L（skk-dev/dict）・GPL-2.0-or-later・`LICENSE.dictionary` を示す。
- ✅ T005/AC4 — N1: `grep -rn CACHIX_AUTH_TOKEN libsekka fcitx5-sekka .github flake.nix`（README を除く）の一致は `libsekka/.github/workflows/nix.yml:31` と `fcitx5-sekka/.github/workflows/nix.yml:37`の `authToken:` の2つだけ。token を `env`・`run`・`echo` に渡すステップは無い。Verify の「secrets の出現数 = authToken 行の数」の段が exit 0 の連鎖の中で通った。token の値はどのファイルにも無い。
- ✅ T005/AC5 — Verify の `actionlint -shellcheck= -pyflakes=`（ルート `ci.yml` と4つの新しい workflow）と `git diff --quiet e186de3 -- libsekka/.github/workflows/ci.yml fcitx5-sekka/.github/workflows/ci.yml flake.lock` が `&&` 連鎖の中で exit 0。私の確認でも `git diff --stat e186de3 cac9567 --` の3ファイルは空（SC8）。
- ✅ T005/AC6 — ルート `.github/workflows/ci.yml` に `nix` ジョブ（ubuntu-latest、`cachix/install-nix-action@v32`、Cachix なし、`nix build ./libsekka`、`nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file`、`git archive HEAD libsekka fcitx5-sekka` の展開ツリーの `path:` ビルド、`nix develop --command bash -c 'cd e2e && python3 -m pytest -p no:cacheprovider -m nixpkg'`）を追加し、`tools-tests` の pip に `pyyaml`。`flake.nix` の `python3.withPackages` に `pyyaml` だけを足した。Verify の `nix develop --command python3 -c 'import yaml'` と `tools/tests` 110 passed。
- ✅ T005/IF1 — `check_libsekka_tag.sh` は fcitx5-sekka の根で引数なしの `sh bin/check_libsekka_tag.sh` として `nix.yml:25`（`nix build` より前）と `release.yml` の `check-version` で呼ばれる。Verify の最後の段 `(cd fcitx5-sekka && sh bin/check_libsekka_tag.sh)` が exit 0。
- ✅ T005/IF2 — libsekka の `release.yml` は libsekka の根（checkout の作業ディレクトリ）でコンテナ（既定で root）の中から `bash packaging/build-packages.sh dist` を引数1つで呼ぶ。
- ✅ T005/IF3 — fcitx5-sekka の `release.yml` は fcitx5-sekka の根から `bash packaging/build-packages.sh libsekka-src dist`（`<libsekka-src-dir> <out-dir>`）を呼ぶ。
- ✅ T005/IF4 — 行列のイメージはちょうど `ubuntu:26.04`・`fedora:44`・`fedora:45`（`test_release_matrix_images` passed）。
- ✅ T005/IF5 — `nixpkg` の E2E はルート `ci.yml` の `nix` ジョブで一般ユーザー（runner）としてリポジトリの根から契約どおりのコマンドで走る。既存の `e2e` ジョブの手順は変えていない（diff は pip の1行と新しいジョブだけ）。
- ✅ T005/IF6 — 公開 CI と Release の形（nix.yml の trigger・`sekka` キャッシュ・PR で push しない、release.yml の `v*` だけ、3イメージ分のパッケージと `SHA256SUMS`、`body_path: .github/release-notes.md` の英語の本文と対応範囲）は上の AC1〜AC3 の行のとおり契約と一致する。

Warnings (non-blocking):
- 公開側の workflow の本番の動作（コンテナ内の checkout・build-packages.sh の実行、Cachix への push、Release の作成）は milestone の中では動かせず、PLAN の Surface contract の walkthrough 5 で ship・merge・公開の後の手作業と明記されている。静的な検査（tools/tests・actionlint）と T003 の記録までが証拠。

Contract violations (blocking):
- none（変更は files の9つと自分の task file の frontmatter（`status`・`agent`・`base`）と Log の追記だけ。`libsekka/src`・`fcitx5-sekka/src`・公開2つの `ci.yml`・`flake.lock` は不変）

## T006 — 公開2リポジトリの README 日英にインストールの節を足し、PUBLISHING.md にリリースの手順を足す: pass

- ✅ T006/AC1 — 4つの README に `## インストール`／`## Installation`（fcitx5-sekka は「依存」の前、libsekka は「ビルド」の前）。`nix profile install github:YuSabo90002/…`・`nix build github:YuSabo90002/…`、fcitx5-sekka に NixOS の flake の設定例 `i18n.inputMethod.fcitx5.addons = [ sekka.packages.x86_64-linux.default ];`（libsekka は fcitx5-sekka の例を指す）、`cachix use sekka` と `nix.settings.substituters`・`nix.settings.trusted-public-keys`（鍵の値は推測で書かず https://sekka.cachix.org を写す案内）、Ubuntu 26.04 LTS の .deb と Fedora 44・45 の .rpm の表・`sudo apt install ./…deb`・`sudo dnf install ./…rpm`、対応しない版の理由、Release の成果物（パッケージのファイル名の形と `SHA256SUMS`、自動では更新が届かないこと）がある。Verify の grep 群が真。
- ✅ T006/AC2 — E10: 日英の組を並べて読み、節の構成・コードブロック（`<版>`／`<version>` の置き換えだけ違う）・対象の版・ファイル名・対応しない版の一覧が同じ。`tools/tests/test_readme_install.py`（34件）を含む 147 件が隔離 Verify で passed（verify.json、exit 0）。
- ✅ T006/AC3 — N6: 両 README の Cachix の節が「その公開鍵で署名されたビルド結果を…そのまま入れることを意味する。この鍵を信頼できるときだけ足す」と添え、`trusted-users`・`accept-flake-config` は「勧めない」とし、理由（実質 root を渡す、確かめずに受け入れる）と「この flake は `nixConfig` を持たないので要らない」を書く。`inputs.sekka.inputs.nixpkgs.follows`（libsekka は `inputs.libsekka.inputs.nixpkgs.follows`）で差し替えるとキャッシュが効かないことを書く。
- ✅ T006/AC4 — N8: 対応する版は Ubuntu 26.04 LTS・Fedora 44・Fedora 45 だけで、「パッケージの無い版」／「Releases without a package」に Debian 13・12、Ubuntu 24.04・22.04、RHEL 8・9・10（EPEL を含む）、x86_64 以外を理由とともに並べる。Arch・openSUSE Tumbleweed・Debian testing は「ソースからビルド」として対応済みに見せない。N3: `fcitx5-sekka/README.md`・`README.en.md` の「ライセンス」／「License」に SKK-JISYO.L（https://github.com/skk-dev/dict）・GPL-2.0 以降・`DICTIONARY`／`LICENSE.dictionary` の一文を追記。
- ✅ T006/AC5 — `PUBLISHING.md` の「公開の順序とタグ」に、最初のリリースの前の作者の手作業（キャッシュ `sekka` の作成、公開2リポジトリへの secret `CACHIX_AUTH_TOKEN` の登録、値を書かない）、手順 2 と 3 の間の段（公開 libsekka のタグの nix.yml・release.yml の確認 → `nix flake lock ./fcitx5-sekka` → `sh bin/check_libsekka_tag.sh` → コミット → `--messages`。C5 の lock を作る段）、`v*` のタグで Release が作られること・同じタグの再実行は既存の Release を更新するだけ・誤りは新しい版のタグで直すこと、注意に `GITHUB_ACTION_BUILD_SEKKA_VERSION` と `flake.nix` のタグをそろえることを追記。diff は追加だけで既存の行・番号は不変。
- ✅ T006/IF1 — libsekka README の Nix の節が出力を `lib/libsekka.so.0.11`・`lib/pkgconfig/sekka.pc`・`include/sekka/sekka.h`・`bin/sekka-dict-tool` と書き、契約と一致。
- ✅ T006/IF2 — fcitx5-sekka README が `packages.x86_64-linux.default`（`lib/fcitx5/sekka.so`・`share/fcitx5/` の `sekka.conf`・`master-dict.db`）と `packages.x86_64-linux.fcitx5-with-sekka` を契約どおりに書き、NixOS の例の nixpkgs は `nixos-26.11`。
- ✅ T006/IF3 — `PUBLISHING.md` が `check_libsekka_tag.sh` を fcitx5-sekka の根で引数なしで呼び、一致の意味（`flake.nix` のタグと `nodes.libsekka.original.ref` が `v` + `sekka_version.sh`）を契約どおりに書く。
- ✅ T006/IF4 — README の libsekka のファイル名 `libsekka_<版>-1~ubuntu26.04_amd64.deb`・`libsekka-<版>-1.fc44/45.x86_64.rpm` が契約と一致。
- ✅ T006/IF5 — README の fcitx5-sekka のファイル名と libsekka への依存・`/usr/share/doc/fcitx5-sekka/LICENSE.dictionary` が契約と一致。
- ✅ T006/IF6 — README の対象は Ubuntu 26.04・Fedora 44・Fedora 45 の3つ（C7）。
- ✅ T006/IF7 — README の Cachix（`https://sekka.cachix.org`、master と `v*`）と Release（`v*` のタグ、パッケージと `SHA256SUMS`）の説明が T005 の workflow と release-notes.md と一致。

Warnings (non-blocking):
- none

Contract violations (blocking):
- none（変更は files の6つと自分の task file の frontmatter と Log の追記だけ）

## T007 — FetchSkkJisyo.cmake の SHA256 の set に CACHE STRING を足し、SEKKA_BUILD_DICT での辞書の取得を直す: pass

- ✅ T007/AC1 — `git show 02e126f -- fcitx5-sekka/cmake/FetchSkkJisyo.cmake` の差分は `set(SEKKA_SKKJISYO_SHA256 "c791f578d1b4040fce282db29bc22b2cc7ea46f83e269fab2e0fa779e2967e40"` の行の末尾に ` CACHE STRING` を足した1行だけ（`FetchSkkJisyo.cmake:32`）。値・説明文・EXPECTED_HASH は不変。
- ✅ T007/AC2 — `tools/tests/test_fetch_skkjisyo.py` は最小の CMakeLists.txt で `include(FetchSkkJisyo)` を configure し、`file://` の偽の取得元と `-DSEKKA_SKKJISYO_SHA256=<digest>` で returncode 0（`test_download_from_file_url_with_overridden_sha256`）、既定の期待値がちょうど `c791…7e40`（`test_default_expected_hash_is_single_sha256`）を確かめる。ネットワークは使わない。直す前のファイルでの失敗は Log に記録: 「`2 failed, 1 passed`: (1) は configure の returncode 1（ハッシュ不一致の FATAL_ERROR）、(2) は期待値が `'c791…7e40;Expected SHA256 of SKK-JISYO.L …'` で失敗」。
- ✅ T007/AC3 — `test_build_packages_regex_still_reads_pinned_values` が `build-packages.sh:160-161` の sed の正規表現で今もコミットと SHA256 を読めることを確かめ、passed。
- ✅ T007/AC4 — 隔離 Verify（verify.json、exit 0）で `grep -qE '^set\(SEKKA_SKKJISYO_SHA256 "c791…" CACHE STRING$'` と `tools/tests` 75 passed（`test_fetch_skkjisyo.py ...` の3件を含む）。
- ✅ T007/IF1 — Interface contract は None。差分は他の task とのインターフェースを持たない（T003 の sed が読む形は AC3 で不変を確認）。

Warnings (non-blocking):
- `test_fetch_skkjisyo.py` は cmake が無い環境で skip する（`pytestmark = skipif`）。記録した Verify では3件とも passed なので AC を損なわない。

Contract violations (blocking):
- none（変更は `fcitx5-sekka/cmake/FetchSkkJisyo.cmake` の1行と `tools/tests/test_fetch_skkjisyo.py` の新規と自分の task file の frontmatter・Log の追記だけ）

## Intent coverage

### SC4 — 公開2リポジトリの CI に、`master` への push と `v*` のタグの push で `nix build` を行い、結果を Cachix の公開キャッシュ `sekka` へ push するジョブがある（`cachix/cachix-action`、`authToken` は secret `CACHIX_AUTH_TOKEN`）。fork からの PR では push しない。: pass
- ✅ T005/AC1 の証拠: 2つの `nix.yml` が master・`v*` の push と pull_request で `nix build .#default` を行い、`cachix/cachix-action@v17`（`name: sekka`、`authToken: ${{ secrets.CACHIX_AUTH_TOKEN }}`）で push、PR では `skipPush` が真。E6（criterion SC4）: 同じ store path の再 push は cachix の既定で成功し、fork の PR では skipPush で push のステップを動かさない（secret も空）。N1（judgment）: secret は `authToken:` の値としてだけ現れ、ログに出すステップも値も無い（T005/AC4）。Surface「Cachix のバイナリキャッシュ」の walkthrough 1〜3 は記録した Verify（tools/tests・actionlint・secret の出現数の検査）、4 は T001 の Verify の記録で示され、5（本番の push と `cachix use sekka`）は PLAN が ship・merge・公開の後の手作業と明記している。

### SC5 — 公開2リポジトリの CI に、`v*` のタグの push で GitHub Release を作り、decide で決めた成果物を添付するジョブがある。同じタグで再実行しても Release や添付が重複しない。: pass
- ✅ T005/AC2・AC3 の証拠: `release.yml` は `v*` のタグの push だけで動き、`release` ジョブが `softprops/action-gh-release@v3` で SYNTHESIS の決定どおりの成果物（各版のパッケージと `SHA256SUMS`）を添付する。E7（criterion SC5）: 既存 Release の更新・同名添付の置き換え・`concurrency`（`cancel-in-progress: false`）で重複しない。E8（criterion SC5）: `on` にブランチ・PR・ほかの trigger が無く、`if: startsWith(github.ref, 'refs/tags/v')` も付く。N2（judgment）: task の Log とコマンドに公開リモートへの push・タグ・`gh release create`・`tools/mirror.sh --push` の実行は無く、公開リモートの `master`（`4c84138`・`842cca7`、M015 の 0.11.0 リリースのコミット）に `nix.yml`・`release.yml`・`flake.nix` は無く、`mirror/*` タグは `e186de3` のまま。Surface「公開リポジトリの GitHub Release のページ」の walkthrough 1・2・4 は記録した Verify と私の読みで示され、3 は wave 2 の T003 の記録、5（最初のリリース）は INTENT Scope out「1. (a)」で手作業と明記。

### SC6 — Debian 系・Red Hat 系について、research が示した「fcitx5 5.1.13 以降を持つディストリの版」と配り方の比較から decide が範囲を決め、決めた範囲の成果物（例: .deb・.rpm、リポジトリ、tarball のどれか）を SC5 のジョブが作る。決めた範囲が空のときは、README に対応しない理由（fcitx5 の版など）と手でビルドする手順を書く。: pass
- ✅ T005/AC3 の証拠: 範囲は C7（Ubuntu 26.04 LTS の .deb、Fedora 44・45 の .rpm）で、`release.yml` の行列がちょうど `ubuntu:26.04`・`fedora:44`・`fedora:45` で T003 の `build-packages.sh` を呼び、そのパッケージを添付する。E9（criterion SC6）: 範囲は空でないので空の分岐は不要。N8（judgment）: release-notes.md と README は対応を3版に限り、Debian 13・12、Ubuntu 24.04・22.04、RHEL・EPEL、x86_64 以外を理由とともに書く。

### SC7 — 公開2リポジトリの README（日英）のインストールの節に、Nix flake での入れ方（`nix profile install`・`nix build`）、NixOS で `i18n.inputMethod.fcitx5.addons` に入れる設定例、Cachix の使い方（`cachix use sekka`、または `substituters` と `trusted-public-keys`）、SC6 で決めた Debian 系・Red Hat 系の入れ方（または対応しない理由）、GitHub Release の成果物の説明がある。日英は同じ内容。: pass
- ✅ T006/AC1〜AC4 の証拠: 4つの README のインストールの節に全項目があり（Verify の grep 群と `test_readme_install.py` 34件 passed）、日英の組を並べて読んで同じ内容。E10（criterion SC7）: 手順・コマンド・対象の版・ファイル名が日英で一致。N6（judgment）: `trusted-users`・`accept-flake-config` は理由とともに勧めず、Cachix を信頼する意味（その公開鍵で署名されたものを入れる）を一言添える。Surface「公開リポジトリの README のインストールの節」の walkthrough 1〜5 を読みと記録した Verify で確かめた。

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye: 公開側の CI（Cachix の push、コンテナ内のパッケージのビルド、Release の作成）の本番の動作は ship・merge・公開の後の手作業でしか確かめられない（PLAN の walkthrough 5 で明記済み）。
