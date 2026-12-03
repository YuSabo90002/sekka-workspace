# Evidence — stack

<!-- Written by one researcher role. Consumed by the decider. -->

Dimension: stack
Questions assigned: Nix で cargo-c のライブラリ（cdylib・pkg-config・cbindgen のヘッダ）と fcitx5 のアドオンをパッケージにする定石（nixpkgs の rustPlatform・cargo-c、fcitx5 のアドオンの置き方と `fcitx5-with-addons`）と、SKK-JISYO.L の fixed-output の取得。; GitHub Actions で Cachix への push と `v*` タグでの Release の作成を、再実行で重複しない形で書く方法（`cachix/cachix-action`・`cachix/install-nix-action`、Release の作成の action か `gh`）。

## Finding: nixpkgs の cargo-c ライブラリは「buildRustPackage + postBuild の cargo cbuild + postInstall の cargo cinstall」が定石で、bin も lib も出る

- **Claim**: nixpkgs の `rav1e`（ライブラリと CLI の両方を出す crate）は `rustPlatform.buildRustPackage` に `nativeBuildInputs = [ cargo-c ]` を足し、`postBuild` で `${buildPackages.rust.envVars.setEnv} cargo cbuild --release --frozen --prefix=${placeholder "out"} --target ${stdenv.hostPlatform.rust.rustcTarget}`、`postInstall` で同じ引数の `cargo cinstall` を走らせる。cargo-c の setup hook は使っていない。既定の installPhase（`[[bin]]` を `$out/bin` に入れる）を残すので、`bin/sekka-dict-tool` と `lib/libsekka.so*`・`lib/pkgconfig/sekka.pc`・`include/` が1つの `$out` にそろう形になる。一方 `libdovi` は buildRustPackage の buildPhase・installPhase を cbuild/cinstall で丸ごと置き換え、`rustls-ffi` は `stdenv.mkDerivation` + `rustPlatform.fetchCargoVendor` + `rustPlatform.cargoSetupHook` + cargo-c で書く（どちらも bin は出ない）。nixpkgs で `cargo cinstall` を使うのはほかに yara-x・librice・libimagequant・hdr10plus・upki・yffi・libsecretspec。
- **Source**: https://raw.githubusercontent.com/NixOS/nixpkgs/master/pkgs/by-name/ra/rav1e/package.nix ; `gh api repos/NixOS/nixpkgs/contents/pkgs/by-name/li/libdovi/package.nix`・`.../ru/rustls-ffi/package.nix`（2026-12-03 に master を開いた）; `gh api search/code?q="cargo cinstall"+repo:NixOS/nixpkgs`
- **Confidence**: high
- **Why it matters here**: SC1 は `bin/sekka-dict-tool` とライブラリ・pc・ヘッダを1つの出力に要る。rav1e 型ならそのまま満たせ、libdovi 型では bin を別に入れる手間が要る。

## Finding: libsekka の Cargo.lock があるので cargoLock.lockFile で依存のハッシュを書かずに済む

- **Claim**: `libdovi` は `cargoLock.lockFile = ./Cargo.lock;` で依存を固定している（git 依存が無い crate ではこれだけで vendor できる）。libsekka には `libsekka/Cargo.lock` があり、依存は crates.io の sled 0.34・strsim・serde・serde_json・memmap2・encoding_rs だけ（`libsekka/Cargo.toml`）。版は `Cargo.toml` の `version = "0.11.0"` を `(lib.importTOML ./Cargo.toml).package.version` で読めば flake に二重に書かずに済む（E1）。
- **Source**: `gh api repos/NixOS/nixpkgs/contents/pkgs/by-name/li/libdovi/package.nix`; /home/yuta/Documents/sekka-fcitx5/libsekka/Cargo.toml; `ls /home/yuta/Documents/sekka-fcitx5/libsekka`（Cargo.lock あり）。importTOML は nixpkgs lib の関数だが、本調査では定義の頁を開いていない
- **Confidence**: medium
- **Why it matters here**: `cargoHash` を持たない形にでき、依存を変えたとき flake のハッシュ更新が要らない（SC1・E1）。

## Finding: nixpkgs の rustc は 1.100.0 で、rust-toolchain.toml の 1.100.1 と一致しない。fenix は fromToolchainFile と makeRustPlatform で正確に合わせられる

- **Claim**: nixpkgs の `pkgs/development/compilers/rust/1_100.nix` は nixpkgs-unstable で `rustcVersion = "1.100.0"`（nixos-26.11 も 1_100.nix・1_99.nix を持つ）。モノレポの `rust-toolchain.toml` は `channel = "1.100.1"` で、devShell は fenix の `fromToolchainFile`（sha256 固定）で入れている。fenix の README は `(pkgs.makeRustPlatform { cargo = toolchain; rustc = toolchain; }).buildRustPackage { … }` の例と `fromToolchainFile { file = ./rust-toolchain.toml; sha256 = …; }` を示し、両者の組み合わせは「動くはずだが確かめよ」としている。fenix には x86_64-linux の Cachix の公開キャッシュ（`cachix use fenix`）がある。
- **Source**: `gh api "repos/NixOS/nixpkgs/contents/pkgs/development/compilers/rust/1_100.nix?ref=nixpkgs-unstable"`（L53 `rustcVersion = "1.100.0"`）; https://raw.githubusercontent.com/nix-community/fenix/main/README.md ; /home/yuta/Documents/sekka-fcitx5/flake.nix・rust-toolchain.toml
- **Confidence**: high
- **Why it matters here**: 公開 flake の rustc を nixpkgs のものにすると 1.100.0 でビルドされ、CI の `dtolnay/rust-toolchain` 1.100.1 とずれる（害は小さいが版の一致は崩れる）。fenix で固定すれば一致するが、入力が1つ増え、利用者が fenix の toolchain を取りに行く（Cachix `sekka` に libsekka を載せれば利用者は toolchain を取らずに済む）。

## Finding: fcitx5 のアドオンは nixpkgs で普通の stdenv.mkDerivation + cmake で、別の prefix に入れれば $out/lib/fcitx5・$out/share/fcitx5 に自動で入る

- **Claim**: nixpkgs の `fcitx5-skk`（5.1.11）は `stdenv.mkDerivation`、`nativeBuildInputs` に cmake・`kdePackages.extra-cmake-modules`・gettext・pkg-config、`buildInputs` に `fcitx5`・`libskk`、`cmakeFlags` に `-DSKK_PATH=${skkDictionaries.l}/share/skk`。fcitx5 本体の `Fcitx5UtilsConfig.cmake.in` は `CMAKE_INSTALL_PREFIX` が fcitx5 の prefix と違うとき `FCITX_INSTALL_USE_FCITX_SYS_PATHS` を Off にし、`FCITX_INSTALL_PKGDATADIR` を `${CMAKE_INSTALL_FULL_DATADIR}/fcitx5` などの自分の prefix 下にする。nixpkgs の fcitx5 derivation（nixos-26.11 で 5.1.23、nixos-26.05 で 5.1.19）はこれに手を入れるパッチを持たない。したがって fcitx5-sekka の今の CMake（`FCITX_INSTALL_ADDONDIR`・`FCITX_INSTALL_PKGDATADIR` への install）は Nix の `$out` にそのまま入る。
- **Source**: https://raw.githubusercontent.com/NixOS/nixpkgs/master/pkgs/by-name/fc/fcitx5-skk/package.nix ; `gh api repos/fcitx/fcitx5/contents/src/lib/fcitx-utils/Fcitx5UtilsConfig.cmake.in`; `gh api "repos/NixOS/nixpkgs/contents/pkgs/by-name/fc/fcitx5/package.nix?ref=nixos-26.11"`（`version = "5.1.23"`、ディレクトリは package.nix と update.py だけ）; /home/yuta/Documents/sekka-fcitx5/fcitx5-sekka/src/CMakeLists.txt
- **Confidence**: high
- **Why it matters here**: SC2 の derivation は fcitx5-skk と同じ形で書け、CMakeLists の変更は要らない見込み。nixpkgs の fcitx5 は 5.1.13 を十分に超えるので `find_package(Fcitx5Core 5.1.13)` は通る（SC2）。

## Finding: `fcitx5-with-addons` は symlinkJoin で addons を合わせ、FCITX_ADDON_DIRS と XDG_DATA_DIRS を通す。NixOS の `i18n.inputMethod.fcitx5.addons` はそこへ渡る

- **Claim**: nixpkgs の `pkgs/tools/inputmethods/fcitx5/with-addons.nix` は fcitx5・fcitx5-qt・fcitx5-gtk と `addons` を `symlinkJoin` し、`fcitx5` のラッパーで `--prefix FCITX_ADDON_DIRS : "$out/lib/fcitx5"`、`XDG_DATA_DIRS` に `$out/share` を足す（addon は `extraLdLibraries` で `LD_LIBRARY_PATH` も足せる）。NixOS の module は `i18n.inputMethod.fcitx5.addons`（`listOf package`、既定 `[ ]`、例 `with pkgs; [ fcitx5-rime ]`）を `pkgs.qt6Packages.fcitx5-with-addons.override { inherit (cfg) addons; }` に渡す。
- **Source**: https://raw.githubusercontent.com/NixOS/nixpkgs/master/pkgs/tools/inputmethods/fcitx5/with-addons.nix ; https://raw.githubusercontent.com/NixOS/nixpkgs/master/nixos/modules/i18n/input-method/fcitx5.nix
- **Confidence**: high
- **Why it matters here**: パッケージが `$out/lib/fcitx5/sekka.so`・`$out/share/fcitx5/{addon,inputmethod}/sekka.conf`・`$out/share/fcitx5/sekka/master-dict.db` の形なら、SC7 の設定例は `i18n.inputMethod.fcitx5.addons = [ sekka.packages.x86_64-linux.default ];` で足り、辞書は `XDG_DATA_DIRS` 経由で `fcitx::StandardPaths` が見つける。sekka.so が libsekka.so を見つけるのは RUNPATH（Nix の cmake の既定）に頼る。

## Finding: nixpkgs の SKK 辞書は fetchFromGitHub で skk-dev/dict を別のコミットで固定している。今の固定（14a1df7…・c791f578…）を守るなら fetchurl で同じ URL を取る

- **Claim**: nixpkgs の `skkDictionaries.l`（`pkgs/tools/inputmethods/skk/skk-dicts/default.nix`）は `fetchFromGitHub { owner = "skk-dev"; repo = "dict"; rev = "0a164e6b990c5eb5b59eb7d8789f08865dc2f644"; … }`（`version = "0-unstable-2026-04-11"`、`license = gpl2Plus`）から `$out/share/skk/SKK-JISYO.L` を作る。これは `FetchSkkJisyo.cmake` の固定コミット `14a1df7ec8f84410f5fb006978cf00878768150a` と違い、nixpkgs の更新で動く。今の固定を守るには `fetchurl { url = "https://raw.githubusercontent.com/skk-dev/dict/14a1df7ec8f84410f5fb006978cf00878768150a/SKK-JISYO.L"; sha256 = "c791f578d1b4040fce282db29bc22b2cc7ea46f83e269fab2e0fa779e2967e40"; }`（fixed-output、sandbox でもネットワーク可）を取り、CMake には既存の `-DSEKKA_BUILD_DICT=ON -DSEKKA_SKKJISYO_SOURCE=<store path> -DSEKKA_DICT_TOOL=${libsekka}/bin/sekka-dict-tool` を渡せば CMake の `file(DOWNLOAD)` は走らない。
- **Source**: `gh api repos/NixOS/nixpkgs/contents/pkgs/tools/inputmethods/skk/skk-dicts/default.nix`（2026-12-03 master）; /home/yuta/Documents/sekka-fcitx5/fcitx5-sekka/cmake/FetchSkkJisyo.cmake（`SEKKA_SKKJISYO_SOURCE` で download を飛ばす分岐）・fcitx5-sekka/CMakeLists.txt（`SEKKA_DICT_TOOL`、install は `PERMISSIONS OWNER_READ GROUP_READ WORLD_READ` = 0444）
- **Confidence**: high
- **Why it matters here**: SC2・E2（ネットワークは固定ハッシュの取得だけ）・E3（0444）を CMake の変更なしで満たせる。`skkDictionaries.l` を使うと版が INTENT の固定と食い違う。

## Finding: fcitx5-sekka の flake は `github:YuSabo90002/libsekka/v0.11.0` でタグを固定でき、`follows` で nixpkgs を揃えられる

- **Claim**: Nix の flake 参照は `github:<owner>/<repo>(/<rev-or-ref>)?` で、`<rev-or-ref>` にはブランチ・タグ名かコミットハッシュを書ける。入力の `follows`（例 `inputs.nixpkgs.follows = "dwarffs/nixpkgs";`）で入力どうしの nixpkgs を一つにできる。モノレポ内の確認は `--override-input libsekka path:./libsekka`（INTENT SC2）。
- **Source**: https://nix.dev/manual/nix/latest/command-ref/new-cli/nix3-flake.html
- **Confidence**: high
- **Why it matters here**: SC2（タグで固定）と E4（固定タグと `GITHUB_ACTION_BUILD_SEKKA_VERSION` の一致を CI で検査）に直結する。`libsekka.inputs.nixpkgs.follows = "nixpkgs"` にすると libsekka の store path が libsekka 単体の flake.lock のものと変わり、Cachix の再利用が効かなくなる（INTENT Risks の4つ目と同じ構図）。

## Finding: cachix/cachix-action の現行は v17、cachix/install-nix-action は v32。install-nix-action は flakes を既定で有効にする

- **Claim**: cachix-action の README の例は `cachix/cachix-action@v17`（`name` 必須、`authToken: '${{ secrets.CACHIX_AUTH_TOKEN }}'`、`skipPush` 既定 false、`pushFilter`・`pathsToPush`、`useDaemon` 既定 true で post-build hook で push）。install-nix-action の README の例は `cachix/install-nix-action@v32` と `actions/checkout@v7` で、「The experimental `flakes` and `nix-command` features are enabled」、flake 例では `github_access_token: ${{ secrets.GITHUB_TOKEN }}` を渡す。
- **Source**: https://raw.githubusercontent.com/cachix/cachix-action/master/README.md ; https://raw.githubusercontent.com/cachix/cachix-action/master/action.yml ; https://raw.githubusercontent.com/cachix/install-nix-action/master/README.md （いずれも 2026-12-03 に開いた）
- **Confidence**: high
- **Why it matters here**: SC4 の workflow の部品と版。既存の公開 CI は `actions/checkout@v4` なので、新ジョブで v7 に揃えるかは別の判断。

## Finding: cachix-action は authToken が空文字なら push を止めて失敗しない。cachix push は既にある path を上げ直さない

- **Claim**: cachix-action の `src/inputs.ts` の `getOptionalInput` は `core.getInput(name)` が `""` なら `undefined` を返し、`src/main.ts` は `authToken`・`signingKey` がどちらも undefined なら push の意図を `{ kind: "none", reason: "noCredentials" }` にして push しない（substituter の設定は続ける）。fork からの PR では secret が空文字になるので、`authToken: ${{ secrets.CACHIX_AUTH_TOKEN }}` を書いたままでも push は起きず、ジョブも落ちない。Cachix の文書は `cachix push` が closure を辿り「uploads the paths missing from the cache and its upstreams」とし、cache.nixos.org にある path も上げない。
- **Source**: https://raw.githubusercontent.com/cachix/cachix-action/master/src/inputs.ts ; https://raw.githubusercontent.com/cachix/cachix-action/master/src/main.ts ; https://docs.cachix.org/pushing
- **Confidence**: high
- **Why it matters here**: SC4・E6（同じ store path の再 push で落ちない、fork の PR で push しない）を action の既定の動きで満たせる。明示したいなら `skipPush: ${{ github.event_name == 'pull_request' }}` などを足せる（skipPush は credential の判定より先に効く）。

## Finding: 既存の公開 CI は `push: branches` だけなので、`v*` タグでは走らない。タグのジョブは `on.push.tags` を足すか別の workflow にする

- **Claim**: GitHub Actions の文書は、`on.push` に `branches` だけを書くとタグの push では workflow が「won't run for events affecting the undefined Git ref」とし、`tags: ['v*']` のような glob で絞る例を示す。`permissions: contents: write` で Release を作れ、書かなかった権限は `none`、fork の PR では write が read に落ちる。`concurrency: { group: ${{ github.workflow }}-${{ github.ref }} }` で同じ ref の実行を直列にできる。今の `libsekka/.github/workflows/ci.yml`・`fcitx5-sekka/.github/workflows/ci.yml` は `push: branches: [master, main]` と `pull_request` だけ。
- **Source**: https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax ; /home/yuta/Documents/sekka-fcitx5/libsekka/.github/workflows/ci.yml・fcitx5-sekka/.github/workflows/ci.yml
- **Confidence**: high
- **Why it matters here**: SC4（master と `v*` の push）・SC5・E8（`v*` 以外のタグで Release を作らない）。既存ジョブ（SC8 で残す）の on に tags を足すと archlinux のジョブもタグで走る点を decide で考える。

## Finding: softprops/action-gh-release@v3 は既存の Release を更新し、同名の添付を既定で上書きする

- **Claim**: action-gh-release の README は例に `softprops/action-gh-release@v3` を使い、「`v2.6.2` is the final `v2` release and is no longer maintained」とする。必要な権限は `contents: write`。「If a tag already has a GitHub release, the existing release will be updated with the release assets」、`overwrite_files` は既定 true（古い添付を消してから上げるので、同時に走る publisher は衝突しうる）。`tag_name` の既定は `github.ref_name`、`files` は改行区切りの glob、`fail_on_unmatched_files` で glob の空振りを落とせる。
- **Source**: https://raw.githubusercontent.com/softprops/action-gh-release/master/README.md
- **Confidence**: high
- **Why it matters here**: SC5・E7（同じタグの再実行で Release も添付も重複しない）を1ステップで満たす。同時実行の衝突は `concurrency` で直列にすれば避けられる。

## Finding: `gh` で書くなら「無ければ create、添付は `gh release upload --clobber`」の2段になる

- **Claim**: `gh release upload` の `--clobber` は「Delete and re-upload existing assets of the same name」。`gh release create` は `--verify-tag`（リモートにタグが無ければ中止）・`--generate-notes`・`--notes-from-tag` と、位置引数での添付を持つが、同じタグの Release が既にあるときの動きは文書に書かれていない。したがって再実行で重複させないには、`gh release view "$TAG"` で有無を見てから create する（あるいは create の失敗を許して続ける）形を自分で書く必要がある。
- **Source**: https://cli.github.com/manual/gh_release_upload ; https://cli.github.com/manual/gh_release_create
- **Confidence**: medium
- **Why it matters here**: 外部の action を足さずに済む代わりに、冪等性を shell で書いて検証する手間が増える（E7）。`gh release view` の終了コードの仕様は本調査で文書を開いていない。

## Assigned questions — answers

- Nix で cargo-c のライブラリ（cdylib・pkg-config・cbindgen のヘッダ）と fcitx5 のアドオンをパッケージにする定石（nixpkgs の rustPlatform・cargo-c、fcitx5 のアドオンの置き方と `fcitx5-with-addons`）と、SKK-JISYO.L の fixed-output の取得。 → libsekka は nixpkgs の rav1e と同じ `rustPlatform.buildRustPackage` + `nativeBuildInputs = [ cargo-c ]` + `postBuild` の `cargo cbuild` + `postInstall` の `cargo cinstall --prefix=${placeholder "out"}`（既定の install で `bin/sekka-dict-tool` も入る。`cargoLock.lockFile = ./Cargo.lock`）。rustc は nixpkgs だと 1.100.0、1.100.1 に合わせるなら fenix の `fromToolchainFile` を `makeRustPlatform` に渡す。fcitx5-sekka は fcitx5-skk と同じ `stdenv.mkDerivation` + cmake・extra-cmake-modules・gettext・pkg-config、`buildInputs = [ fcitx5 libsekka ]`。fcitx5 の CMake は別 prefix のとき `$out/lib/fcitx5`・`$out/share/fcitx5` に入れるので CMakeLists の変更は要らない。利用者側は `fcitx5-with-addons`（symlinkJoin、`FCITX_ADDON_DIRS`・`XDG_DATA_DIRS`）と NixOS の `i18n.inputMethod.fcitx5.addons`。辞書は `fetchurl` で `raw.githubusercontent.com/skk-dev/dict/14a1df7…/SKK-JISYO.L`・sha256 `c791f578…` を取り、`-DSEKKA_BUILD_DICT=ON -DSEKKA_SKKJISYO_SOURCE=<store path> -DSEKKA_DICT_TOOL=${libsekka}/bin/sekka-dict-tool` で既存の CMake に渡す（nixpkgs の `skkDictionaries.l` は別コミット 0a164e6… なので固定と合わない）。出典: 上の各 Finding の nixpkgs・fcitx5・fenix・nix manual の URL。
- GitHub Actions で Cachix への push と `v*` タグでの Release の作成を、再実行で重複しない形で書く方法（`cachix/cachix-action`・`cachix/install-nix-action`、Release の作成の action か `gh`）。 → `cachix/install-nix-action@v32`（flakes 既定で有効）→ `cachix/cachix-action@v17`（`name: sekka`、`authToken: ${{ secrets.CACHIX_AUTH_TOKEN }}`）→ `nix build`。cachix-action は token が空文字（fork の PR）なら push を止めて成功し、`cachix push` は既にある path を上げ直さないので再実行で落ちない。トリガーは `on.push.branches: [master]` と `on.push.tags: ['v*']`（branches だけだとタグで走らない）。Release は `softprops/action-gh-release@v3`（既存 Release を更新、`overwrite_files` 既定 true で同名添付を置き換え、`permissions: contents: write`）が1ステップで冪等。`gh` なら `gh release view` で有無を見て `gh release create --verify-tag`、添付は `gh release upload --clobber`。同時実行は `concurrency` で直列にする。出典: cachix-action README・action.yml・src/main.ts・src/inputs.ts、install-nix-action README、docs.cachix.org/pushing、softprops/action-gh-release README、cli.github.com の gh release create/upload、docs.github.com の workflow-syntax。

## Dead ends

- `https://raw.githubusercontent.com/NixOS/nixpkgs/master/pkgs/by-name/sk/skk-dicts/package.nix` — 404。SKK 辞書は `pkgs/tools/inputmethods/skk/skk-dicts/default.nix` にあり、`gh api search/code` で見つけた。
- nixpkgs の cargo-c の setup hook — rav1e・libdovi・rustls-ffi のどれも使っておらず、cbuild/cinstall を直接呼んでいる。hook があるかは確かめていない。
- cachix-action の README・action.yml — 空の authToken の扱いを書いていない。src/main.ts・src/inputs.ts を読んで確かめた。
- `cachix push` の「既にある path を飛ばす」旨のログ文言 — Web 検索では見つからず、docs.cachix.org/pushing の「uploads the paths missing」で代えた。
- `gh release create` で既存 Release があるときの挙動 — 公式マニュアルに記述なし。
- nix manual の `nixConfig` の頁 — `extra-substituters`・`extra-trusted-public-keys` の扱いは書かれていなかった（README の Cachix 設定例の根拠は pitfalls・domain 側で要確認）。
