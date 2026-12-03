# Evidence — similar

Dimension: similar
Questions assigned: Debian 系・Red Hat 系への配り方（GitHub Release に .deb・.rpm を添付、Copr・PPA・OBS のリポジトリ、ディストリを問わない tarball）を、fcitx5 のアドオンの ABI と保守の手間に照らして比べると、どれが実際的か。; Nix で cargo-c のライブラリ（cdylib・pkg-config・cbindgen のヘッダ）と fcitx5 のアドオンをパッケージにする定石（nixpkgs の rustPlatform・cargo-c、fcitx5 のアドオンの置き方と `fcitx5-with-addons`）と、SKK-JISYO.L の fixed-output の取得。

調べた日: 2026-12-03。GitHub は `gh api`・`gh release`（読み取りのみ）、AUR は RPC v5、Copr は API v3、ほかは WebFetch。

## Finding: Sekka と同じ2リポジトリ構成の fcitx5-cskk は、flake なし・Release に Ubuntu 向け .deb を1つだけ添付し、CI は libcskk の Release の .deb を取ってくる

- **Claim**: `naokiri/cskk`（Rust の libcskk）は `release: published` で `cargo cbuild` → `cargo deb` を走らせ、`softprops/action-gh-release@v1` で `libcskk_<ver>_amd64.deb` を1つ添付する（v4.0.0 の添付はこれだけ）。`naokiri/fcitx5-cskk` は `CMakeLists.txt` のコメント `# GITHUB_ACTION_BUILD_CSKK_VERSION=3.2.1` を `bin/cskk_version.sh` で読み、ubuntu-24.04 の CI と release.yml で `https://github.com/naokiri/cskk/releases/download/v<ver>/libcskk_<ver>_amd64.deb` を `wget` して `apt-get install` してからビルドし、`cpack -G DEB` の `fcitx5-cskk_<ver>_amd64.deb` を Release に添付する。両リポジトリの根に `flake.nix` は無い。
- **Source**: `gh api repos/naokiri/cskk/contents/.github/workflows/deployment_artifact.yaml`、`gh api repos/naokiri/fcitx5-cskk/contents/.github/workflows/release.yml`・`build_pass_ubuntu.yml`・`bin/cskk_version.sh`・`CMakeLists.txt:27`、`gh release view v4.0.0 -R naokiri/cskk`、`gh release view v1.2.0 -R naokiri/fcitx5-cskk`、`gh api repos/<r>/contents`（根の一覧）
- **Confidence**: high
- **Why it matters here**: Sekka の `GITHUB_ACTION_BUILD_SEKKA_VERSION`（`fcitx5-sekka/CMakeLists.txt:28`）はこの手本の写しで、手本は「下のライブラリの Release 成果物を上のアドオンの CI が取る」形で2リポジトリを繋いでいる。flake の入力をタグで固定する SC2・E4 と同じ向きの依存。

## Finding: fcitx5-cskk・libcskk の手作りの .deb は版の食い違いを起こしている（保守の手間の実例）

- **Claim**: libcskk の `cskk/Cargo.toml` の `[package.metadata.deb]` の assets は `usr/local/lib/cskk/libcskk.so.3.3.0` を固定で書いており、crate は 4.0.0（Release v4.0.0、2026-09-19）。fcitx5-cskk の CI が取る libcskk は 3.2.1 のまま。fcitx5-cskk の最後の Release は v1.2.0（2023-02-04）で、master はその後も更新されている（pushed_at 2026-09-04）。.deb は `/usr/local` に入れ、`/etc/ld.so.conf.d/libcskk.conf` で解決する。
- **Source**: `gh api repos/naokiri/cskk/contents/cskk/Cargo.toml`、`gh api repos/naokiri/fcitx5-cskk/contents/CMakeLists.txt`、`gh release list -R naokiri/fcitx5-cskk`・`-R naokiri/cskk`、`gh api repos/naokiri/fcitx5-cskk --jq .pushed_at`
- **Confidence**: high
- **Why it matters here**: ディストリを問わない1つの .deb を手で書いた資産一覧で作ると、版上げのたびに名前・SONAME を直す手間が生じ、実際に漏れている。Sekka で .deb を作るなら版を `Cargo.toml`・`CMakeLists.txt` から取る（E1 と同じ考え）必要がある。

## Finding: 新しめの fcitx5 アドオンは、ディストリの版ごとに別々の .deb・.rpm を Release に添付している

- **Claim**: `LotusInputMethod/fcitx5-lotus`（v7.0.3、2026-12-01）は `build-and-release.yml` で `debian:12/13/testing/unstable`・`ubuntu:22.04/24.04/25.10/26.04/26.10` の各コンテナで .deb（`jtdor/build-deb-action`）、`fedora:43/44/45/rawhide`・openSUSE Tumbleweed の各コンテナで .rpm を作り、`_noble.deb`・`.44.rpm` のように版名を付けて `softprops/action-gh-release@v3` で添付する。さらに reprepro・createrepo で署名付きの APT・RPM リポジトリを作り Cloudflare Pages に置く（GPG 鍵は secret）。`fcitx5-vinput/fcitx5-vinput`（v2.4.2）も `debian12`・`ubuntu24.04` の .deb、`fc43` の .rpm、汎用 .rpm、Arch の `.pkg.tar.zst`、flatpak、`linux_x86_64` の tarball を添付している。
- **Source**: `gh api repos/LotusInputMethod/fcitx5-lotus/contents/.github/workflows/build-and-release.yml`、`gh release view v7.0.3 -R LotusInputMethod/fcitx5-lotus --json assets`、`gh release view v2.4.2 -R fcitx5-vinput/fcitx5-vinput --json assets`、`gh api repos/fcitx5-vinput/fcitx5-vinput/contents/packaging`（arch・debian・fedora・flatpak・opensuse）
- **Confidence**: high
- **Why it matters here**: fcitx5 のアドオンを Debian 系・Red Hat 系に配る実例の主流は「各ディストリの版のコンテナでビルドして版名付きで添付」で、1本のバイナリを全ディストリに配る例ではない。SC5・SC6 の成果物の形とジョブの行列の大きさの比較材料。

## Finding: Copr はディストリの版ごとの chroot で作り直す形で、fcitx5 アドオンでも非公式に使われている

- **Claim**: Copr の `cocoa/hazkey`（「Unofficial rpm package for fcitx5-hazkey」）は 0.2.1-2 を `fedora-42/43/44-x86_64` の chroot でビルドしている（2026-02-11 に成功1回、rawhide を含む2回は失敗）。`fcitx5-cskk`・`fcitx5-skk` の名前の Copr プロジェクトは見つからない。ほかに fcitx5 の IME（`oogasawa/fcitx5-slm-ime`・`nguyenphi/ngosen` など）が Copr を使っている。
- **Source**: `https://copr.fedorainfracloud.org/api_3/project/search?query=fcitx5-hazkey`（ほか `fcitx5-cskk`・`fcitx5-skk`・`fcitx5`）、`https://copr.fedorainfracloud.org/api_3/project?ownername=cocoa&projectname=hazkey`、`https://copr.fedorainfracloud.org/api_3/build/list?ownername=cocoa&projectname=hazkey&limit=3`
- **Confidence**: high
- **Why it matters here**: Copr は Fedora の各版の fcitx5 に対してビルドし直すので ABI の心配が少ない代わりに、spec の保守と Copr のアカウント・ビルドの失敗の対応が要る（実例でも rawhide で落ちている）。Release 添付の .rpm と比べる材料。

## Finding: fcitx5 の PPA は第三者がディストリより新しい fcitx5 本体ごと配っている

- **Claim**: Launchpad の `ppa:ikuya-fruitsbasket/fcitx5` は fcitx5 5.1.25-1ubuntu1~ppa1 と fcitx5-qt・fcitx5-gtk・fcitx5-configtool・mozc 3.35 などを Noble（24.04）ほかに配り、直近1か月に24回更新している。
- **Source**: https://launchpad.net/~ikuya-fruitsbasket/+archive/ubuntu/fcitx5
- **Confidence**: medium
- **Why it matters here**: Ubuntu 24.04 の標準の fcitx5 は 5.1.2 で Sekka の 5.1.13 に足りない（INTENT）が、この PPA を入れた利用者なら足りる。ただし第三者の PPA に依存する案内になり、Sekka 自身が PPA を持つ実例は今回の調べた範囲（fcitx5-cskk・hazkey・lotus・vinput）に無い。

## Finding: fcitx5 公式のアドオン（skk・rime・mozc）は GitHub Release を使わず、ディストリ・nixpkgs・Flathub に任せている

- **Claim**: `fcitx/fcitx5-skk`・`fcitx/fcitx5-rime`・`fcitx/mozc` は `gh release list` が空。rime は `https://download.fcitx-im.org/fcitx5/fcitx5-rime/fcitx5-rime-<ver>.tar.zst` のソース tarball で配り、nixpkgs はそれを `fetchurl` する。fcitx の Install ページはディストリのパッケージと Flathub を案内し、「Flatpak can not provide the im module you need on your host」と書く。OBS・PPA・Copr には触れていない。
- **Source**: `gh release list -R fcitx/fcitx5-skk`・`-R fcitx/fcitx5-rime`・`-R fcitx/mozc`、`gh api repos/NixOS/nixpkgs/contents/pkgs/by-name/fc/fcitx5-rime/package.nix`、https://fcitx-im.org/wiki/Install_Fcitx_5
- **Confidence**: high
- **Why it matters here**: 公式のアドオンはディストリに取り込まれることで ABI の問題を避けている。Sekka はディストリに無いので、同じ手は使えない（nixpkgs 本体への登録は Scope out）。

## Finding: fcitx5 のコアライブラリの SOVERSION は 7 で固定

- **Claim**: fcitx5 5.1.25 の `src/lib/fcitx/CMakeLists.txt` は `ecm_setup_version(... SOVERSION 7)` で `libFcitx5Core.so.7` を作る。
- **Source**: `gh api repos/fcitx/fcitx5/contents/src/lib/fcitx/CMakeLists.txt`（行 71-80）、`gh api repos/fcitx/fcitx5/contents/CMakeLists.txt`（`project(fcitx VERSION 5.1.25)`）
- **Confidence**: medium
- **Why it matters here**: SONAME は 5.1 系で変わらないので、5.1.13 以降の環境でビルドした sekka.so は SONAME の上では他の 5.1.x でも読める。ただし 5.1.13 で足されたシンボルが古い fcitx5 に無いことと、glibc・libstdc++ の版の差は SONAME では守られない（推論。各ディストリでビルドする実例が主流であることと合う）。

## Finding: Hazkey は .deb・tarball を Release に添付し、AUR と非公式の Copr・Nix が周りにある

- **Claim**: `7ka-Hiira/fcitx5-hazkey` の Release 0.2.1（2026-02-08）の添付は `fcitx5-hazkey-0.2.1-x86_64.tar.gz` と `fcitx5-hazkey_0.2.1-1_amd64.deb`。`build.yml` はタグの push で ubuntu-22.04・24.04（x86_64・aarch64）ごとに DESTDIR に install して `./usr` を tar.gz にし、`actions/upload-artifact` に上げる（Release への添付はこの workflow には無い）。インストールの案内は「.debパッケージの配布のみ」で対応するディストリの版を書いていない。AUR に `fcitx5-hazkey`・`fcitx5-hazkey-bin`（0.2.1-2）、Copr に第三者の `cocoa/hazkey`、Nix は第三者の `aster-void/nix-hazkey` flake。
- **Source**: `gh release view 0.2.1 -R 7ka-Hiira/fcitx5-hazkey`、`gh api repos/7ka-Hiira/fcitx5-hazkey/contents/.github/workflows/build.yml`、https://hazkey.hiira.dev/docs/install/ubuntu、`https://aur.archlinux.org/rpc/v5/search/fcitx5?by=name`
- **Confidence**: high
- **Why it matters here**: 「ディストリを問わない tarball」は Ubuntu の版ごとに別々に作られており、実質はディストリ別。対応版を書かない配り方は INTENT の N8（対応しない版を対応済みのように見せない）に照らすと避ける材料になる。

## Finding: Sekka と同じ「別リポジトリの flake を入力にし、Cachix に載せる」形の fcitx5 アドオンの実例がある

- **Claim**: `fcitx5-vinput/fcitx5-vinput` の `flake.nix` は入力 `sherpa-onnx.url = "github:fcitx5-vinput/sherpa-onnx-flake"`（`inputs.nixpkgs.follows = "nixpkgs"`、`flake.lock` は rev 固定）を持ち、`nixConfig.extra-substituters = [ "https://fcitx5-vinput.cachix.org" ]` と `extra-trusted-public-keys` を書く。`nix-cache.yml` は `push: tags: ['v*']` と `workflow_dispatch` だけで、`cachix/install-nix-action@v31` → `cachix/cachix-action@v17`（`name: fcitx5-vinput`、`authToken: ${{ secrets.CACHIX_AUTH_TOKEN }}`）→ `nix build .#… --no-link` で push する（コメント: 「Do not rebuild on every main push」）。依存の flake は別 workflow（`sync-sherpa-onnx.yml`）が毎日上流を調べて PR で上げる。README の Nix の節は `inputs.fcitx5-vinput.url` と `nixConfig` の substituters・鍵を示す。
- **Source**: `gh api repos/fcitx5-vinput/fcitx5-vinput/contents/flake.nix`・`flake.lock`・`.github/workflows/nix-cache.yml`・`.github/workflows/sync-sherpa-onnx.yml`・`README.md`（86-106 行）、`gh api repos/fcitx5-vinput/sherpa-onnx-flake/contents/flake.nix`
- **Confidence**: high
- **Why it matters here**: SC2（fcitx5-sekka の flake が libsekka の flake を入力にする）・SC4（Cachix に push、secret `CACHIX_AUTH_TOKEN`）・SC7（README の Cachix の書き方）の直接の手本。ただし vinput は入力を `follows` で揃えており、INTENT の Risks のとおりその場合は利用者側の nixpkgs と一致しないとキャッシュが外れる。また vinput は依存側を rev（タグでない）で固定している点が E4（タグで固定）と違う。

## Finding: fcitx5 アドオンの flake は nixpkgs の `fcitx5` を入れて cmake でビルドし、NixOS は `i18n.inputMethod.fcitx5.addons` に渡す

- **Claim**: `marixdev/vnkey` の flake は Rust のエンジンを `rustPlatform.buildRustPackage`（`cargoLock.lockFile`）で作り、アドオンは `stdenv.mkDerivation` に `buildInputs = [ fcitx5 ]`、`cmakeFlags` に `-DFCITX_INSTALL_ADDONDIR=${placeholder "out"}/lib/fcitx5`・`-DFCITX_INSTALL_PKGDATADIR=${placeholder "out"}/share/fcitx5` を渡す。`aster-void/nix-hazkey` の README は `i18n.inputMethod = { enable = true; type = "fcitx5"; fcitx5.addons = [ inputs.nix-hazkey.packages.${system}.fcitx5-hazkey ]; }` を示す。nixpkgs の `with-addons.nix`（`fcitx5-with-addons`）は `symlinkJoin` で `addons` を束ね、`fcitx5` を `--prefix FCITX_ADDON_DIRS : "$out/lib/fcitx5"`・`--suffix XDG_DATA_DIRS : "$out/share"` で包む。
- **Source**: `gh api repos/marixdev/vnkey/contents/flake.nix`、`gh api repos/aster-void/nix-hazkey/contents/README.md`（52-85 行）・`flake.nix`、`gh api repos/NixOS/nixpkgs/contents/pkgs/tools/inputmethods/fcitx5/with-addons.nix`
- **Confidence**: high
- **Why it matters here**: fcitx5-sekka のパッケージは `$out/lib/fcitx5/sekka.so` と `$out/share/fcitx5/{addon,inputmethod}/sekka.conf`・`$out/share/fcitx5/sekka/master-dict.db` に置けば `fcitx5-with-addons` の `FCITX_ADDON_DIRS`・`XDG_DATA_DIRS` で見つかる。SC2・SC3（隔離ハーネスで同じ2変数を SC2 の結果に向ける）・SC7 の設定例に直結。

## Finding: nixpkgs の cargo-c ライブラリの定石は `rustPlatform.buildRustPackage` に `cargo-c` を足し、`cargo cbuild`・`cargo cinstall --prefix=$out` を呼ぶ

- **Claim**: nixpkgs の `libdovi` は `nativeBuildInputs = [ cargo-c ]` で buildPhase・installPhase を `${buildPackages.rust.envVars.setEnv} cargo cbuild/cinstall -j $NIX_BUILD_CORES --release --frozen --prefix=${placeholder "out"} --target ${stdenv.hostPlatform.rust.rustcTarget}` に置き換える。`rav1e` は buildRustPackage の通常の bin のビルド・install を残したまま `postBuild` に `cargo cbuild`、`postInstall` に `cargo cinstall` を足す（bin とライブラリの両方を出す）。ほかに `libimagequant`・`rustls-ffi`・`hdr10plus`・`librsvg` などが cargo-c を使う。
- **Source**: `gh api repos/NixOS/nixpkgs/contents/pkgs/by-name/li/libdovi/package.nix`、`gh api repos/NixOS/nixpkgs/contents/pkgs/by-name/ra/rav1e/package.nix`、`gh search code "cargo-c" --repo NixOS/nixpkgs --filename package.nix`
- **Confidence**: high
- **Why it matters here**: SC1 は `lib/libsekka.so.0.11`・`sekka.pc`・ヘッダと `bin/sekka-dict-tool` の両方を要るので、rav1e の形（通常の bin の install ＋ postInstall の `cargo cinstall`）がそのまま当てはまる。`--libdir=lib` の要否は stack 側で確かめる。

## Finding: nixpkgs の SKK 辞書と fcitx5-skk は、skk-dev/dict を固定 rev・hash の fixed-output で取り、cmake に store のパスを渡す

- **Claim**: nixpkgs の `skkDictionaries`（`pkgs/tools/inputmethods/skk/skk-dicts/default.nix`）は `fetchFromGitHub { owner = "skk-dev"; repo = "dict"; rev = "0a164e6b990c5eb5b59eb7d8789f08865dc2f644"; sha256 = "sha256-xKMt…"; }` で取り `$out/share/skk/SKK-JISYO.L` に置く。`fcitx5-skk` は `cmakeFlags = [ "-DSKK_PATH=${skkDictionaries.l}/share/skk" ]`、`fcitx5-rime` は `-DRIME_DATA_DIR=${placeholder "out"}/share/rime-data` と postInstall でデータを自分の `$out` に入れる。Sekka の `FetchSkkJisyo.cmake` が固定するのは別のコミットと SHA256 `c791f578…`（ファイル単体の sha256、`raw.githubusercontent.com/skk-dev/dict/<commit>/SKK-JISYO.L`）。
- **Source**: `gh api repos/NixOS/nixpkgs/contents/pkgs/tools/inputmethods/skk/skk-dicts/default.nix`、`gh api repos/NixOS/nixpkgs/contents/pkgs/by-name/fc/fcitx5-skk/package.nix`・`fcitx5-rime/package.nix`、`/home/yuta/Documents/sekka-fcitx5/fcitx5-sekka/cmake/FetchSkkJisyo.cmake:32-52`
- **Confidence**: high
- **Why it matters here**: SC2 は「今の `FetchSkkJisyo.cmake` と同じ固定コミット・SHA256」を要るので、nixpkgs の `skkDictionaries.l`（rev が違う）は使えず、同じ URL を `fetchurl { url = …/<commit>/SKK-JISYO.L; sha256 = "c791f578…"; }`（hex の sha256 をそのまま、または SRI に直して）で取るのが条件に合う。rime と同じく辞書を自分の `$out/share` に入れる形が前例。

## Finding: Sekka 相当の手本（fcitx5-cskk・libcskk）は nixpkgs にも無く、Nix の配布は第三者に任されている

- **Claim**: nixpkgs に `fcitx5-cskk`・`libcskk`・`fcitx5-hazkey` のパッケージは無い（`pkgs/by-name` に無く、コード検索で `cskk`・`hazkey` が該当しない）。`fcitx5-skk`・`fcitx5-mozc`・`fcitx5-rime`・`fcitx5-mcbopomofo` はある。Hazkey は第三者の `aster-void/nix-hazkey`（NixOS・Home Manager のモジュールと NixOS テストの checks を持つ）。
- **Source**: `gh api repos/NixOS/nixpkgs/contents/pkgs/by-name/fc/<name>/package.nix`（各名）、`gh search code "cskk" --repo NixOS/nixpkgs`・`"hazkey"`、`gh api repos/aster-void/nix-hazkey/contents/flake.nix`
- **Confidence**: medium
- **Why it matters here**: 2リポジトリ構成の手本に flake の前例が無いので、libsekka・fcitx5-sekka 両方に flake を置く SC1・SC2 の形は vinput・vnkey など別の例から組む必要がある（GitHub のコード検索は網羅でないので confidence は medium）。

## Finding: Arch は AUR が実際の配り口で、Sekka はまだ載っていない

- **Claim**: AUR に `cskk` 4.0.0-1・`fcitx5-cskk` 1.2.0-1（2026-04-20 更新）・`fcitx5-hazkey`・`fcitx5-hazkey-bin`・`fcitx5-mcbopomofo-git`・`fcitx5-mozc-ut` などがあり、`sekka` を名に含むものは無い。
- **Source**: `https://aur.archlinux.org/rpc/v5/search/fcitx5?by=name`、`https://aur.archlinux.org/rpc/v5/search/cskk?by=name`
- **Confidence**: high
- **Why it matters here**: Arch は Scope の Debian 系・Red Hat 系に入らないが、公開側の既存 CI が archlinux コンテナでビルドしている（SC8）ので、PKGBUILD は手軽な追加の候補として decide に残せる（M016 の範囲外なら Scope out に記す）。

## Assigned questions — answers

- Debian 系・Red Hat 系への配り方（GitHub Release に .deb・.rpm を添付、Copr・PPA・OBS のリポジトリ、ディストリを問わない tarball）を、fcitx5 のアドオンの ABI と保守の手間に照らして比べると、どれが実際的か。 → 似たプロジェクトの実例では「各ディストリの版のコンテナでビルドし、版名付きの .deb・.rpm を GitHub Release に添付」が主流で（fcitx5-lotus: Debian 12/13・Ubuntu 22.04〜26.10・Fedora 43〜45・Tumbleweed、fcitx5-vinput: debian12・ubuntu24.04・fc43）、Workflow の行列を増やすだけで保守でき、版ごとに fcitx5 の ABI に合わせられる。1つの .deb を全版に配る fcitx5-cskk・libcskk は、版の書き忘れ（`libcskk.so.3.3.0` を 4.0.0 で出す、依存を 3.2.1 に固定したまま）と 2023 から Release が止まる実例があり、保守の手間が見える。Copr は Fedora の各版で作り直すので ABI の面では確かだが spec とアカウントの保守が要り（cocoa/hazkey は第三者・rawhide で失敗）、署名付き APT/RPM リポジトリ（lotus の reprepro＋Pages）は GPG 鍵の secret と置き場所の保守が要る。PPA は Sekka 側の実例が無く、第三者 PPA（ikuya-fruitsbasket）が fcitx5 本体ごと新しくしている。ディストリを問わない tarball は実際には Ubuntu の版ごとに作られている（hazkey）。fcitx5 の SOVERSION は 7 で固定だが、5.1.13 のシンボルや glibc・libstdc++ の差は SONAME で守られないので、ディストリの版ごとのビルドが安全（推論）。傾き: 対象を「fcitx5 5.1.13 以降を持つ版」に絞った、版ごとのコンテナビルドの .deb・.rpm を Release に添付するのが最も手間が少なく ABI に合う。リポジトリ（Copr・APT）は追加の保守を負う次の段。出典: 上の各 Finding（`gh api` の workflow・Release、Copr API、launchpad.net、fcitx5 の CMakeLists.txt）。
- Nix で cargo-c のライブラリ（cdylib・pkg-config・cbindgen のヘッダ）と fcitx5 のアドオンをパッケージにする定石（nixpkgs の rustPlatform・cargo-c、fcitx5 のアドオンの置き方と `fcitx5-with-addons`）と、SKK-JISYO.L の fixed-output の取得。 → ライブラリは nixpkgs の rav1e の形（`rustPlatform.buildRustPackage` に `nativeBuildInputs = [ cargo-c ]`、`postBuild` で `cargo cbuild`、`postInstall` で `cargo cinstall --release --frozen --prefix=${placeholder "out"} --target ${stdenv.hostPlatform.rust.rustcTarget}` を `buildPackages.rust.envVars.setEnv` 付きで）なら bin とライブラリ・pc・ヘッダを1つの出力に出せる（libdovi は build・install の phase ごと置き換える形）。アドオンは `stdenv.mkDerivation` に `buildInputs = [ fcitx5 … ]` と cmake で、`$out/lib/fcitx5`・`$out/share/fcitx5` に置く（vnkey は `-DFCITX_INSTALL_ADDONDIR`・`-DFCITX_INSTALL_PKGDATADIR` を渡す）。`fcitx5-with-addons` は `addons` を symlinkJoin し `FCITX_ADDON_DIRS=$out/lib/fcitx5`・`XDG_DATA_DIRS+=$out/share` で fcitx5 を包むので、NixOS では `i18n.inputMethod.fcitx5.addons = [ <pkg> ]`（nix-hazkey の README）で入る。別リポジトリの flake を入力にして Cachix で配る実例は fcitx5-vinput（`sherpa-onnx-flake` を入力、`nixConfig.extra-substituters`、タグの push で cachix-action v17）。SKK-JISYO.L は nixpkgs の `skkDictionaries` が skk-dev/dict を固定 rev の `fetchFromGitHub` で取っているが rev が Sekka と違うため、`FetchSkkJisyo.cmake` と同じ `raw.githubusercontent.com/skk-dev/dict/<commit>/SKK-JISYO.L` を `fetchurl` と同じ sha256（`c791f578…`）で取り、rime のように自分の `$out/share` に生成物を入れるのが前例に合う。出典: nixpkgs の `rav1e`・`libdovi`・`with-addons.nix`・`skk-dicts/default.nix`・`fcitx5-skk`・`fcitx5-rime`、`marixdev/vnkey`・`fcitx5-vinput`・`aster-void/nix-hazkey` の flake と README。

## Dead ends

- fcitx5-cskk・libcskk・fcitx5-skk・fcitx5-rime・fcitx/mozc・fcitx5-hazkey・fcitx5-mcbopomofo の根の `flake.nix` — どれにも無い（`gh api repos/<r>/contents`）。flake の実例は `gh search repos fcitx5`（上位100件）から根に flake.nix を持つものを拾って得た（fcitx5-lotus・fcitx5-vinput・vnkey・nix-hazkey ほか）。
- fcitx5-mcbopomofo の Release 3.1.1 — 添付が無い（ソースのみ）。README も Ubuntu でのソースビルドだけで、配り方の比較材料にならない。`distro/` は `archlinux` だけ。
- fcitx5-skk・fcitx5-rime・fcitx/mozc の GitHub Release — どれも空。
- OBS（openSUSE Build Service）での fcitx5 アドオンの配布 — `https://build.opensuse.org/project/show/M17N:fcitx5` は OBS のトップページしか返らず、`https://software.opensuse.org/package/fcitx5-skk` は 403。OBS を使う似たプロジェクトの実例は確かめられなかった（no reliable source found）。
- Copr で `fcitx5-cskk`・`fcitx5-skk` の名のプロジェクト — 該当なし。
- AUR で `sekka` — 該当なし。
- nix-hazkey・fcitx5-lotus の Cachix — flake.nix・README に cachix の記述が見つからなかった（Cachix を使う実例は fcitx5-vinput だけ確認）。
