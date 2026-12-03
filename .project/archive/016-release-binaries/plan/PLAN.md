# Plan — fcitx5-sekka M016（リリースのバイナリ公開: Nix flake・Cachix・GitHub Release・deb/rpm）

<!-- Written by the planner role. Executed wave-by-wave by /gsd-path-build. -->

Project verify: `nix build ./libsekka --no-link && nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link && T="$(mktemp -d)" && git archive HEAD libsekka fcitx5-sekka | tar -x -C "$T" && nix build "path:$T/libsekka" --no-link && nix build "path:$T/fcitx5-sekka" --override-input libsekka "path:$T/libsekka" --no-write-lock-file --no-link && rm -rf "$T" && nix develop --command rustc --version | grep -qF 'rustc 1.100.1' && nix develop --command bash -c 'export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-final)'`
<!-- M015 の Project verify（.project/archive/015-version-0-11-0/plan/PLAN.md）の前に、この milestone の flake のビルド（モノレポの git+file と、git archive で取り出したサブツリーだけのツリーの path:）を足したもの（INTENT Constraints）。E2E 全体に flake のパッケージの E2E（e2e/test_nix_package.py、マーカー nixpkg）が入る。worktree の根から一般ユーザーで実行する。E2E は e2e/conftest.py の隔離ハーネスだけを通る。deb/rpm のコンテナのビルド（.github/ci/packages.sh）は T003 の Verify の記録を証拠にし、ここには入れない。 -->

## Config

- max_review_cycles: 3
- wave_budget: none
- review_panel: off
- finding_skeptics: off

## Wave 1 — risk burn-down

Goal: 計画を崩しうる前提を燃やす（SYNTHESIS For the planner の Wave-1 blockers）。(1) fenix の `toolchainOf` 1.100.1 + `makeRustPlatform` + cargo-c で公開 libsekka の flake が通り、`lib/`（`lib64` でない）に `libsekka.so.0.11`・`sekka.pc`（0.11.0）・ヘッダ・`bin/sekka-dict-tool` を出し、`buildRustPackage` の checkPhase（cargo test）が sandbox で通る（T001）。(2) 公開 fcitx5-sekka の flake が `--override-input libsekka ./libsekka --no-write-lock-file` で通り、`lib/fcitx5/sekka.so`・2つの `sekka.conf`・0444 の `master-dict.db` を出す（T002）。(3) `fcitx5-sekka/flake.lock` を作らずに評価でき、`nixpkgs.follows = "libsekka/nixpkgs"` で同じ nixpkgs になる（T002）。(4) 同じ nixpkgs の fcitx5（5.1.13 以上）が得られ、パッケージの `sekka.so` がその fcitx5 に結び付き、`fcitx5-with-addons` の wrapper にも載る（T002。隔離ハーネスでの起動そのものは wave 2 の T004 が最初に確かめる）。(5) `ubuntu:26.04`・`fedora:44`・`fedora:45` のコンテナで rustup 1.100.1 と nFPM で libsekka・fcitx5-sekka の .deb・.rpm を作れる（T003）。失敗したら: (1) は nixpkgs の rustPlatform（1.100.0）に切り替える判断をユーザーに仰ぐ、(2)(4) は derivation か E2E の取り方を変える、(5) は SC6 の範囲（裁定 (A)）を見直す。
Review depth: full

## Wave 2 — walking skeleton

Goal: SC1 → SC2 → SC3 を端から端まで通す。T001・T002 の flake でビルドしたパッケージと同じ nixpkgs の fcitx5 だけで隔離 fcitx5 を起動し、`Kanji` + Ctrl-J で 漢字、Enter で確定し、採用した辞書がパッケージの `master-dict.db` であることを E2E で示す。NixOS の経路（`fcitx5-with-addons` の wrapper）でも同じことを示す。既存の 364 件と M015 の Project verify が変わらず通る（SC8、T004）。
Review depth: full

## Wave 3 — 公開側の CI と利用者向けの文書

Goal: 公開2リポジトリに Cachix へ push する `nix.yml` と、`v*` のタグで deb/rpm を作って GitHub Release に添付する `release.yml` を足し（T005）、その上で README 日英のインストールの節と `PUBLISHING.md` のリリースの手順を書く（T006、T005 の成果物の名前と Release の本文に合わせる）。公開側の CI は milestone の中では動かせないので、証拠は静的な検査（`tools/tests`・actionlint）とローカルのビルド。本番の確認は ship・merge・公開の後の手作業。あわせて、T003 が見つけた既存の不具合（`fcitx5-sekka/cmake/FetchSkkJisyo.cmake` の `SEKKA_SKKJISYO_SHA256` の `set()` に `CACHE STRING` が無く、`-DSEKKA_BUILD_DICT=ON` の辞書の取得が必ずハッシュ不一致で落ちる）を回帰テスト付きで直す（T007、build recovery、ユーザーの裁定「2. (a)」）。
Review depth: full

## Surface contract

### Nix の CLI（公開 flake の `nix build`・`nix profile install`） — T002

Criteria: SC2
Entry: モノレポの根で `nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --print-out-paths` と `nix profile add --profile <一時ディレクトリ>/profile ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file`（公開後の利用者の入口は `nix profile install github:YuSabo90002/fcitx5-sekka` と `nix build github:YuSabo90002/fcitx5-sekka`）
States: empty — ビルド前は store path が無く、一時プロファイルは空。loading — Nix が fenix の toolchain・crate・SKK-JISYO.L の取得と、Rust・C++ のビルド、辞書の生成（数分）の進行を出す。error — 0 以外で終わり Nix のエラーを出す（ハッシュの不一致、評価の失敗。`--override-input` なしでは公開 libsekka の `v0.11.0` に flake が無いので評価に失敗する: C5）。success — store path を1行出し、その下に `lib/fcitx5/sekka.so`・`share/fcitx5/addon/sekka.conf`・`share/fcitx5/inputmethod/sekka.conf`・0444 の `share/fcitx5/sekka/master-dict.db` があり、一時プロファイルに `lib/fcitx5/sekka.so` が現れる。
Walkthrough:
1. モノレポの根で `nix build ./libsekka --no-link --print-out-paths` を打ち、出力の `lib/libsekka.so.0.11`・`lib/pkgconfig/sekka.pc`・`include/sekka/sekka.h`・`bin/sekka-dict-tool` を `ls` で見る（SC1、T001 の Verify の記録）。
2. `nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link --print-out-paths` を打ち、出力の `lib/fcitx5/sekka.so`・2つの `sekka.conf`・`share/fcitx5/sekka/master-dict.db` を見て、`stat -L -c %a` が 444 であることと `lib64` が無いことを確かめる。
3. `P=$(mktemp -d)` として `nix profile add --profile "$P/profile" ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file` を打ち、`ls "$P/profile/lib/fcitx5/sekka.so"` で入ったことを見る（既定のプロファイルには触れない）。
4. `git status --short fcitx5-sekka` で `flake.lock` が作られていないことを見る。
5. 公開後の `nix profile install github:YuSabo90002/fcitx5-sekka` は、リリースの手作業（libsekka のタグ → `fcitx5-sekka/flake.lock` → fcitx5-sekka の公開）の後に作者が確かめる（ship 後の手作業）。

### NixOS の設定（`i18n.inputMethod.fcitx5.addons`） — T004

Criteria: SC3
Entry: NixOS の `i18n.inputMethod.fcitx5.addons = [ sekka.packages.x86_64-linux.default ];` と同じ読み込みの経路（`qt6Packages.fcitx5-with-addons.override { addons = [ … ]; }`）を、flake の出力 `packages.x86_64-linux.fcitx5-with-sekka` と、パッケージだけを読み込む隔離 fcitx5 の E2E（`e2e/test_nix_package.py`）で開く
States: empty — Sekka を選ぶ前はプリエディットが空。loading — fcitx5 が起動して `org.fcitx.Fcitx5` を名乗るまで（数秒）と、辞書の mmap。error — Sekka が読み込まれない・辞書が見つからないときは fcitx5 のログに理由が出て、`loaded the master dictionary:` の行が無く、テストは skip でなく fail になる。success — `Kanji` の後の Ctrl-J でプリエディットが 漢字 になり、Enter で 漢字 が確定し、ログの `loaded the master dictionary:` のパスの realpath がパッケージの `share/fcitx5/sekka/master-dict.db` である。
Walkthrough:
1. モノレポの根で `nix develop --command bash -c 'cd e2e && python3 -m pytest -p no:cacheprovider -rA -m nixpkg test_nix_package.py'` を一般ユーザーで打ち、2件以上が PASSED、SKIPPED・XFAIL が 0 であることを見る。
2. テストが出す fcitx5 のログで、`loaded the master dictionary:` の行のパスが `/nix/store/…/share/fcitx5/sekka/master-dict.db` で、`.sekka-prefix` を含まないことを見る。
3. `nix build ./fcitx5-sekka#fcitx5-with-sekka --override-input libsekka ./libsekka --no-write-lock-file --print-out-paths` の出力の `bin/fcitx5`（wrapper）が `FCITX_ADDON_DIRS` と `XDG_DATA_DIRS` に自分の `lib/fcitx5`・`share` を足していること、`lib/fcitx5/sekka.so` と `share/fcitx5/sekka/master-dict.db` が見えることを確かめる。
4. 実機の NixOS で `nixos-rebuild switch` して入力することは、公開後に作者が確かめる（ship 後の手作業）。

### Cachix のバイナリキャッシュ（`cachix use sekka`） — T005

Criteria: SC4
Entry: 公開2リポジトリの `.github/workflows/nix.yml`（milestone の中ではモノレポの `libsekka/.github/workflows/nix.yml`・`fcitx5-sekka/.github/workflows/nix.yml`）。公開後の利用者の入口は `cachix use sekka`
States: empty — キャッシュ `sekka` の作成と secret `CACHIX_AUTH_TOKEN` の登録の前は、cachix-action は push せず pull だけになる（token が空なら push を止めて失敗しない）。loading — `master`・`v*` の push で `nix build .#default` が走り、post-build hook が build した path を push する。error — `nix build` か、fcitx5-sekka の `check_libsekka_tag.sh`（E4）が 0 以外で終わるとジョブが赤になる。success — ジョブが緑で、build した path が `https://sekka.cachix.org` に載り、`cachix use sekka` した利用者の `nix build github:YuSabo90002/fcitx5-sekka` がビルドせずに取得で終わる。pull_request では push しない。
Walkthrough:
1. `nix develop --command python3 -m pytest -p no:cacheprovider tools/tests/test_public_workflows.py` を打ち、nix.yml の `on`（master・`v*`・pull_request）、`name: sekka`、`authToken: ${{ secrets.CACHIX_AUTH_TOKEN }}`、`skipPush` の式、既定の `permissions: contents: read`、fcitx5-sekka の `check_libsekka_tag.sh` の位置の検査が通ることを見る。
2. `nix shell --inputs-from . nixpkgs#actionlint --command actionlint -shellcheck= -pyflakes= libsekka/.github/workflows/nix.yml fcitx5-sekka/.github/workflows/nix.yml` が警告なく通ることを見る。
3. `grep -rn 'CACHIX_AUTH_TOKEN' libsekka/.github fcitx5-sekka/.github` で、token が `authToken:` の値としてだけ現れることを目で見る（N1）。
4. CI と同じビルドを手元で `nix build ./libsekka --no-link` として通ることを見る。
5. 本番の確認（キャッシュ `sekka` の作成、secret の登録、公開の後の Actions の push のログ、`cachix use sekka` 後の取得）は ship・merge・公開の後に作者が手作業で行う。

### 公開リポジトリの GitHub Release のページ — T005

Criteria: SC5, SC6
Entry: 公開2リポジトリの `.github/workflows/release.yml`（milestone の中ではモノレポの `libsekka/.github/workflows/release.yml`・`fcitx5-sekka/.github/workflows/release.yml`）と、行列が呼ぶ `packaging/build-packages.sh`（T003）。公開後の入口は公開リポジトリの Releases のページ
States: empty — `v*` のタグの push の前は Release が無い（今の公開2リポジトリと同じ）。`v*` 以外のタグ・ブランチ・PR では workflow が動かない。loading — タグと版の検査 → 3つのコンテナのパッケージのビルド → Release のジョブ。error — タグと版が食い違う・パッケージのビルドが落ちる・添付の glob が空振りする（`fail_on_unmatched_files: true`）とジョブが赤になり Release を作らない。success — タグの Release があり、`ubuntu:26.04`・`fedora:44`・`fedora:45` 分のパッケージと `SHA256SUMS` が添付され、本文（`.github/release-notes.md`）に対応する版と対応しない版の理由がある。同じタグの再実行は既存の Release を更新し、添付を重複させない。
Walkthrough:
1. `nix develop --command python3 -m pytest -p no:cacheprovider tools/tests/test_public_workflows.py` を打ち、release.yml の `on`（`v*` のタグだけ）、タグと版の検査のジョブ、行列のイメージがちょうど3つ、Release のジョブだけの `contents: write`・`concurrency`・`if`、`softprops/action-gh-release@v3` の `fail_on_unmatched_files: true`、`SHA256SUMS` の検査が通ることを見る。
2. `nix shell --inputs-from . nixpkgs#actionlint --command actionlint -shellcheck= -pyflakes= libsekka/.github/workflows/release.yml fcitx5-sekka/.github/workflows/release.yml` が警告なく通ることを見る。
3. T003 の Verify の記録（`bash .github/ci/packages.sh` の出力）で、3つのイメージ分の `libsekka_…`・`fcitx5-sekka_…` の .deb・.rpm の6つのファイル名と、新しいコンテナに入れた検査が通ったことを見る（手元で podman があれば同じコマンドを打って再現できる）。
4. `libsekka/.github/release-notes.md`・`fcitx5-sekka/.github/release-notes.md` を読み、対応する版が Ubuntu 26.04 LTS と Fedora 44・45 だけで、対応しない版が理由とともに書かれ、辞書のライセンスが示されていることを見る（N3・N8）。
5. 本番の確認（版上げと `v0.12.0` の push、Releases のページの添付と本文）は ship・merge の後の最初のリリースで作者が手作業で行う（INTENT Scope out「1. (a)」）。

### 公開リポジトリの README のインストールの節 — T006

Criteria: SC7
Entry: `libsekka/README.md`・`libsekka/README.en.md`・`fcitx5-sekka/README.md`・`fcitx5-sekka/README.en.md` のインストールの節（公開後は公開2リポジトリのトップページ）
States: empty — 今はインストールの節が無く、「ビルド」の節（`cargo cinstall` と cmake）だけがある。loading — 該当なし（静的な文書）。error — 日英で手順・コマンド・対象の版が食い違うか、対応しない版を対応済みに書くと `tools/tests/test_readme_install.py` が落ちる。success — Nix flake（`nix profile install`・`nix build`）、NixOS の `i18n.inputMethod.fcitx5.addons` の例、Cachix（`cachix use sekka`、または `substituters`・`trusted-public-keys` と信頼の意味の一言）、Ubuntu 26.04 LTS の .deb と Fedora 44・45 の .rpm の入れ方と `SHA256SUMS`、対応しない版の理由、Release の成果物の説明が日英で同じ内容で並ぶ。
Walkthrough:
1. `fcitx5-sekka/README.md` と `fcitx5-sekka/README.en.md` のインストールの節を並べて読み、コマンド（`nix profile install github:YuSabo90002/fcitx5-sekka`、NixOS の設定例、`cachix use sekka`、`sudo apt install ./…deb`、`sudo dnf install ./…rpm`、`sha256sum -c --ignore-missing SHA256SUMS`）と対象の版が同じであることを見る。libsekka の2つも同じように見る。
2. `trusted-users`・`accept-flake-config` を勧めていないこと、Cachix を信頼する意味の一言、nixpkgs を follows で差し替えるとキャッシュが効かないことの一言があることを見る（N6）。
3. Debian 13・12、Ubuntu 24.04・22.04、RHEL・EPEL が対応しない理由とともに書かれていることを見る（N8）。
4. `nix develop --command python3 -m pytest -p no:cacheprovider tools/tests/test_readme_install.py` が通ることを見る。
5. `PUBLISHING.md` の公開の順序に、Cachix の準備と `nix flake lock ./fcitx5-sekka` の段が足されていることを読む。

## Intent coverage

| Criterion | Task | Acceptance |
|-----------|------|------------|
| SC1 | T001 | AC1 |
| SC2 | T002 | AC1 |
| SC3 | T004 | AC1 |
| SC4 | T005 | AC1 |
| SC5 | T005 | AC2 |
| SC6 | T005 | AC3 |
| SC7 | T006 | AC1 |
| SC8 | T004 | AC6 |

## Held-out checks

| Edge | Task | Test |
|------|------|------|
| E4 | T002 | tools/tests/test_fcitx5_sekka_flake.py |

## Dependency notes

- T002 ← T001: T002 の `fcitx5-sekka/flake.nix` は T001 の `libsekka/flake.nix` の入力名 `nixpkgs`（`follows = "libsekka/nixpkgs"`）と `packages.x86_64-linux.default` の `bin/sekka-dict-tool`・`sekka.pc` を使い、Verify の `--override-input libsekka ./libsekka` はコミット済みの `libsekka/flake.nix`・`libsekka/flake.lock` が無いと評価できない。レビューは T002 の flake の入力と `cmakeFlags` の `SEKKA_DICT_TOOL` で見える。
- T004 ← T001・T002: E2E は `nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file`（T002 の出力の形）と `--inputs-from ./libsekka nixpkgs#fcitx5`（T001 の入力名）と `packages.x86_64-linux.fcitx5-with-sekka`（T002）を使う。
- T005 ← T002: fcitx5-sekka の nix.yml が `bin/check_libsekka_tag.sh` を呼ぶ。T005 ← T003: release.yml の行列が `packaging/build-packages.sh` の引数とファイル名（Interface contract）を使う。T005 ← T004: ルート CI の Nix のジョブが `-m nixpkg` と `e2e/test_nix_package.py` を走らせ、archlinux の `e2e` ジョブが `.github/ci/e2e.sh` の `-m "not nixpkg"` で除いていることに依る。
- T006 ← T005: README と `PUBLISHING.md` は Release の添付（パッケージのファイル名と `SHA256SUMS`）・Release の本文の対応する版・workflow の名前に合わせて書く（同じ wave の後の層）。T006 ← T001・T002・T003: flake の出力名・パッケージのファイル名と依存・`check_libsekka_tag.sh` を README と `PUBLISHING.md` に書く。
- T003 は T001・T002 と独立（Nix を使わず、コンテナの中でソースからビルドする）なので wave 1 で並ぶ。辞書のライセンスの表示（N3）は Nix 側（T002 の `meta` とパッケージ内の文書）と deb/rpm 側（T003 の `fcitx5-sekka/packaging/LICENSE.dictionary`）で別々に持つ。
- T007 は独立（`fcitx5-sekka/cmake/FetchSkkJisyo.cmake` と自分の回帰テストだけ。T003 の `build-packages.sh` は同じファイルから固定値を正規表現で読むので、T007 の Verify がその読み方を壊さないことを確かめる。依存は張らない: T003 は land 済みで、T007 は T003 の出力を消費しない）。
- 同じ wave で files は重ならない（wave 1: T001・T002・T003、wave 3: T005・T006・T007）。T005 はルートの `.github/workflows/ci.yml` と `flake.nix`（devShell に pyyaml を足すだけ、`flake.lock` は変えない）を持ち、ほかの task はこれらを持たない。
- LESSONS: M010（設定のキーを足すときの `e2e/test_config_trigger_key.py`）と M013（置き換える操作を打鍵する箇所から files を探す）は、この milestone が設定のキーも操作も変えないので当たらない。既存の `e2e/test_*.py` は1つも files に入れず、T004 の Verify が e186de3 から変わらないことを確かめる。
- 公開リポジトリへの push・タグ・Release の作成・`tools/mirror.sh --push`・Cachix のアカウント作成と secret の登録は、どの task にも入れない（INTENT N2・C3・Scope out）。
