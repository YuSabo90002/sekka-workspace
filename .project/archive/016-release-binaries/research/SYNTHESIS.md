# Synthesis

<!-- Written by the decider role. The planner treats Decisions as settled. -->

## Settled

- 対象のシステム — x86_64-linux だけ。aarch64-linux ほかは扱わない（INTENT Scope out、C3「3. (a)」）
- flake の置き場所 — 公開2サブツリー（`libsekka/`・`fcitx5-sekka/`）にそれぞれ `flake.nix`・`flake.lock`。fcitx5-sekka の入力 `libsekka` は `github:YuSabo90002/libsekka` をタグで指す（INTENT SC1・SC2、C2「1. (a)」）
- モノレポの `flake.nix` — 開発環境（devShell）として残し、公開しない（INTENT Constraints）
- 版 — 0.11.0 のまま。`libsekka/src/`・`fcitx5-sekka/src/`・C ABI は変えない。flake の版は `Cargo.toml` から読み、二重に書かない（INTENT SC8・E1）
- 辞書の版 — `fcitx5-sekka/cmake/FetchSkkJisyo.cmake` と同じ固定コミット `14a1df7ec8f84410f5fb006978cf00878768150a`・SHA256 `c791f578…`（INTENT Constraints・SC2）
- 辞書のモード — `master-dict.db` は 0444。CMake の install は既に `OWNER_READ GROUP_READ WORLD_READ`、Nix store も 0444 に正規化する（INTENT E3、`fcitx5-sekka/CMakeLists.txt`、evidence-pitfalls.md § Nix store のファイルは 0444/0555・mtime 1 秒に正規化される）
- fcitx5 の下限 — Fcitx5Core 5.1.13 以上（`fcitx5-sekka/CMakeLists.txt:17`、INTENT Constraints）
- Cachix — 公開キャッシュ名 `sekka`、`cachix/cachix-action`、`authToken` は secret `CACHIX_AUTH_TOKEN`（INTENT SC4、C3「2. (a)」）
- Cachix のアカウント・キャッシュ作成と secret 登録 — 作者の手作業で milestone の外（INTENT Scope out）
- Release の起点 — 公開リポジトリへの `v*` タグの push で公開側の CI が作る（INTENT SC5、C2「5. (a)」）
- 最初の実際のリリース — 版上げ・`v0.12.0` の push・Release の作成は ship と merge の後の手作業。milestone の中で公開リモートへ push・タグ・`gh release create` をしない（INTENT Scope out、N2）
- NixOS — モジュールは作らず、`i18n.inputMethod.fcitx5.addons` の設定例だけ（INTENT Scope out、C3「4. (a)」）
- nixpkgs 本体への登録 — しない（INTENT Scope out）
- issue #2「Windows版」 — 開いたまま触らない（INTENT Scope out、C2「6. (a)」）
- 既存の公開 CI — `ci.yml` の ubuntu-latest・archlinux コンテナのジョブは残す（INTENT SC8）
- E2E の安全 — `e2e/conftest.py` の隔離ハーネスだけ、`dbus-run-session` なし、`~/.config/fcitx5` に書かない（INTENT Constraints・N4、CLAUDE.md）
- 言語 — 公開サブツリー内のコメント・workflow のコメント・`README.en.md` は英語、`README.md` は日本語で日英同じ内容。`e2e/`・文書・モノレポのコミットは日本語（INTENT Constraints・E10、憲章）
- integration — pull-request（INTENT Constraints）
- 憲章 IV の 5ms・1ms — accept-drift を保つ（INTENT Scope out、DOCS-AUDIT User rulings #9・#10）

## Decisions

### Rust の toolchain の固定

- **Decision**: 公開 libsekka の flake は fenix を入力にし、`fenix.packages.x86_64-linux.toolchainOf { channel = "1.100.1"; sha256 = …; }` で作った toolchain を `pkgs.makeRustPlatform { cargo = toolchain; rustc = toolchain; }` に渡して `buildRustPackage` を呼ぶ。toolchain の指定は `libsekka/` の中で閉じる（モノレポ根の `rust-toolchain.toml` を `../` で読まない）。版の二重管理は、`libsekka/flake.nix` の channel とモノレポ根の `rust-toolchain.toml` の `channel` が一致することを `tools/tests` で検査して抑える。`fenix.inputs.nixpkgs.follows = "nixpkgs"`。
- **Runner-up**: nixpkgs の `rustPlatform`（rustc 1.100.0）。入力が1つ減り cache.nixos.org の rustc がそのまま使えるが、INTENT Constraints の「Rust の版は `rust-toolchain.toml`（1.100.1）」と公開 CI の `dtolnay/rust-toolchain` 1.100.1 からずれるので負けた。
- **Evidence**: evidence-stack.md § nixpkgs の rustc は 1.100.0 で、rust-toolchain.toml の 1.100.1 と一致しない。fenix は fromToolchainFile と makeRustPlatform で正確に合わせられる; evidence-pitfalls.md § 公開 libsekka の flake はモノレポ根の `rust-toolchain.toml` を参照できない
- **Confidence**: medium

### nixpkgs の固定と2つの flake の揃え方

- **Decision**: libsekka の flake は `nixpkgs` を `github:NixOS/nixpkgs/nixos-26.11` で持つ（fcitx5 5.1.23 で 5.1.13 を満たす）。fcitx5-sekka の flake は自分の nixpkgs を別に固定せず `inputs.nixpkgs.follows = "libsekka/nixpkgs"` とし、libsekka と fcitx5-sekka を同じ nixpkgs（同じ glibc・libstdc++・fcitx5）でビルドする。こうすると fcitx5-sekka が使う libsekka の store path は libsekka 単体の CI が Cachix に載せたものと同じになる。
- **Runner-up**: fcitx5-sekka が自分の nixpkgs を持ち `libsekka.inputs.nixpkgs.follows = "nixpkgs"` で揃える形。fcitx5-sekka の nixpkgs を単独で上げられるが、libsekka の store path が libsekka 単体の flake.lock と変わり、libsekka の CI が載せたキャッシュが効かず Rust のビルドが二重になるので負けた。揃えない形（各自の nixpkgs）は、別の nixpkgs の glibc・libstdc++ を1つのプロセスに混ぜうる（推論、RUNPATH が store の glibc を指すことから）ので採らない。
- **Evidence**: evidence-stack.md § fcitx5-sekka の flake は `github:YuSabo90002/libsekka/v0.11.0` でタグを固定でき、`follows` で nixpkgs を揃えられる; evidence-stack.md § fcitx5 のアドオンは nixpkgs で普通の stdenv.mkDerivation + cmake で、別の prefix に入れれば $out/lib/fcitx5・$out/share/fcitx5 に自動で入る; evidence-pitfalls.md § Nix で build したバイナリは RUNPATH が /nix/store を指すので、そのまま .deb・.rpm・tarball の成果物にはならない; evidence-similar.md § Sekka と同じ「別リポジトリの flake を入力にし、Cachix に載せる」形の fcitx5 アドオンの実例がある
- **Confidence**: medium

### libsekka の derivation の形

- **Decision**: nixpkgs の `rav1e` と同じ形。`buildRustPackage` に `nativeBuildInputs = [ cargo-c ]`、`cargoLock.lockFile = ./Cargo.lock`（`cargoHash` を持たない）、`version = (lib.importTOML ./Cargo.toml).package.version`、`postBuild` で `cargo cbuild --release --frozen --prefix=$out --libdir=lib --target …`、`postInstall` で同じ引数の `cargo cinstall`。既定の installPhase を残して `bin/sekka-dict-tool` も同じ `$out` に入れる。出力は `packages.x86_64-linux.default`（SC1 の `lib/libsekka.so.0.11`・`lib/pkgconfig/sekka.pc`・ヘッダ・`bin/sekka-dict-tool`）。`--libdir=lib` はモノレポの手順と同じく明示する。
- **Runner-up**: `libdovi` 型（buildPhase・installPhase を cbuild/cinstall で丸ごと置き換える）や `rustls-ffi` 型（`stdenv.mkDerivation` + `fetchCargoVendor`）。どちらも `bin/sekka-dict-tool` を別に入れる手間が要るので負けた。
- **Evidence**: evidence-stack.md § nixpkgs の cargo-c ライブラリは「buildRustPackage + postBuild の cargo cbuild + postInstall の cargo cinstall」が定石で、bin も lib も出る; evidence-stack.md § libsekka の Cargo.lock があるので cargoLock.lockFile で依存のハッシュを書かずに済む; evidence-pitfalls.md § Rust の依存は `cargoLock.lockFile` なら hash の更新が要らない（git 依存は無い）; evidence-similar.md § nixpkgs の cargo-c ライブラリの定石は `rustPlatform.buildRustPackage` に `cargo-c` を足し、`cargo cbuild`・`cargo cinstall --prefix=$out` を呼ぶ
- **Confidence**: high

### fcitx5-sekka の derivation と辞書の取得

- **Decision**: nixpkgs の `fcitx5-skk` と同じ `stdenv.mkDerivation`。`nativeBuildInputs` に cmake・`kdePackages.extra-cmake-modules`・gettext・pkg-config、`buildInputs` に `fcitx5` と libsekka のパッケージ。辞書は `fetchurl { url = "https://raw.githubusercontent.com/skk-dev/dict/14a1df7ec8f84410f5fb006978cf00878768150a/SKK-JISYO.L"; sha256 = "c791f578…"; }`（fixed-output）で取り、`cmakeFlags` に `-DSEKKA_BUILD_DICT=ON`・`-DSEKKA_SKKJISYO_SOURCE=` その store path・`-DSEKKA_DICT_TOOL=` libsekka の `bin/sekka-dict-tool` を渡して CMake の `file(DOWNLOAD)` を走らせない。`ENABLE_TEST` は付けない。出力は `$out/lib/fcitx5/sekka.so`・`$out/share/fcitx5/{addon,inputmethod}/sekka.conf`・`$out/share/fcitx5/sekka/master-dict.db`。`lib64` に入った場合は `-DCMAKE_INSTALL_LIBDIR=lib` を足して `lib/fcitx5` に揃える（fcitx5-with-addons は `lib/fcitx5` しか見ない）。辞書の出典と GPL-2.0 以降のライセンスを `meta.license` とパッケージ内の文書で示す（N3）。`fcitx5-sekka/src/` と CMakeLists は変えない見込み。
- **Runner-up**: nixpkgs の `skkDictionaries.l` を使う形。辞書のコミットが `0a164e6…` で INTENT の固定と違い、nixpkgs の更新で動くので負けた。
- **Evidence**: evidence-stack.md § nixpkgs の SKK 辞書は fetchFromGitHub で skk-dev/dict を別のコミットで固定している。今の固定（14a1df7…・c791f578…）を守るなら fetchurl で同じ URL を取る; evidence-stack.md § fcitx5 のアドオンは nixpkgs で普通の stdenv.mkDerivation + cmake で、別の prefix に入れれば $out/lib/fcitx5・$out/share/fcitx5 に自動で入る; evidence-pitfalls.md § sandbox はネットワークを持たないので、CMake の `file(DOWNLOAD)` による辞書取得はパッケージのビルドでは失敗する; evidence-pitfalls.md § Nix で build したアドオンは `lib64` ではなく `lib/fcitx5` に入る; evidence-similar.md § nixpkgs の SKK 辞書と fcitx5-skk は、skk-dev/dict を固定 rev・hash の fixed-output で取り、cmake に store のパスを渡す
- **Confidence**: high

### fcitx5-sekka の flake.lock の libsekka と公開の順序（E4・SC2）

- **Decision**: ユーザーの裁定「1. (a)」（2026-12-03、INTENT C5）により推奨の直し方 (1)〜(3) を採る。証拠: 公開 libsekka の `v0.11.0` に `flake.nix` が無いので、fcitx5-sekka の flake の入力をどのタグで指しても、milestone の中では `flake.lock` に libsekka の公開タグを固定できない（`nix flake lock` が評価できない。`--override-input` で書いた lock はローカルのパスを記録してしまう）。推奨の直し方: (1) `fcitx5-sekka/flake.nix` の入力は `github:YuSabo90002/libsekka/v` + `GITHUB_ACTION_BUILD_SEKKA_VERSION`（今は `v0.11.0`）と書き、両者の一致を `tools/tests` と公開 fcitx5-sekka の CI で検査する（E4 はこの形で満たす）。(2) `fcitx5-sekka/flake.lock` の libsekka のエントリは、リリースの手作業で「版上げ → libsekka を公開しタグを push → モノレポで `fcitx5-sekka/` の `nix flake lock` → コミット → fcitx5-sekka を公開」の順で作る。この段を `PUBLISHING.md` に足す。(3) milestone の中の確認は `--override-input` と `--no-write-lock-file` だけで行い、`fcitx5-sekka/flake.lock` はリリースの手順で初めて作る（SC2 の「flake.lock があり」は fcitx5-sekka については公開時に満たすと Correction に書く）。代替: (b) milestone の中で override 付きで lock を作ってコミットし、リリース時に作り直す（ローカルのパスが公開ミラーに出る危険があり推奨しない）。(c) 入力をタグでなくコミットで固定する（SC2 の「タグで固定」に反する）。
- **Runner-up**: 代替 (b)。lock の形は SC2 の文言どおりになるが、`git+file:` のローカルパスが公開ツリーに入りうるので負けた。
- **Evidence**: evidence-pitfalls.md § 公開 libsekka の `v0.11.0` には flake.nix が無いので、fcitx5-sekka の flake.lock はこの milestone の中では公開タグに固定できない; evidence-stack.md § fcitx5-sekka の flake は `github:YuSabo90002/libsekka/v0.11.0` でタグを固定でき、`follows` で nixpkgs を揃えられる; evidence-similar.md § Sekka と同じ2リポジトリ構成の fcitx5-cskk は、flake なし・Release に Ubuntu 向け .deb を1つだけ添付し、CI は libcskk の Release の .deb を取ってくる
- **Confidence**: medium

### モノレポでの flake の確かめ方（SC2 の `path:./libsekka`）

- **Decision**: ユーザーの裁定「2. (a)」（2026-12-03、INTENT C6）により、SC2 のコマンドを `nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file` に直す。証拠: `path:./libsekka` は Git を通らずディレクトリを丸ごと store にコピーし、無視されている `libsekka/target`（11GB）まで入る。推奨の直し方: SC2 のコマンドを `nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file`（Git リポジトリ内の相対パスは `git+file` 扱いで追跡ファイルだけ）に直す。あわせて、公開ミラーで壊れないこと（サブツリーの外を参照しない）を、`git archive` などで `libsekka/`・`fcitx5-sekka/` だけを取り出したツリーで `nix build` する検査で確かめる（この検査は Correction なしで plan に入れてよい）。代替: (b) 文言どおり `path:./libsekka` を使い、11GB のコピーを受け入れる（遅くディスクを食うが動く）。(c) 検証の前に `cargo clean` してから `path:` を使う（開発中のビルドを毎回消す）。
- **Runner-up**: 代替 (b)。SC2 の文言を変えずに済むが、Project verify のたびに 11GB を store に入れるので負けた。
- **Evidence**: evidence-pitfalls.md § `--override-input libsekka path:./libsekka` は無視ファイルを含むディレクトリ全体（ここでは 11GB の `target/`）を store にコピーする; evidence-pitfalls.md § 公開 libsekka の flake はモノレポ根の `rust-toolchain.toml` を参照できない
- **Confidence**: high

### flake のパッケージを使う E2E

- **Decision**: 既存の `fcitx5_launcher`・`isolated_env` の既定値（364 件が使う `.sekka-prefix` 経路）は変えず、パッケージ用の別のフィクスチャを `e2e/conftest.py` に足す。そのフィクスチャは (1) テストの中で `nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link --print-out-paths` を走らせて store path を得る（鮮度は mtime でなく store path の同一性で担保し、`sekka_addon_fresh` を使わない）、(2) 起動する fcitx5 本体もパッケージと同じ nixpkgs のもの（flake の出力か `--inputs-from` で得る）にし、dev shell の fcitx5 5.1.16 は使わない、(3) `FCITX_ADDON_DIRS` をパッケージの `lib/fcitx5` と その fcitx5 の `lib/fcitx5`、`XDG_DATA_DIRS` をパッケージの `share` と その fcitx5 の `share` だけにし、`LD_LIBRARY_PATH` に `.sekka-prefix/lib` を入れない、(4) 設定の `DictionaryPath` 行を `OMIT_LINE` で省いて探索に任せ、fcitx5 のログで採用した辞書のパスが store の `share/fcitx5/sekka/master-dict.db` であることを確かめる、(5) 一般ユーザーで走らせる（root なら fail させる）、(6) `assert_isolation_invariants` はそのまま通す。テストは `Kanji` + Ctrl-J → 漢字 → Enter で確定（SC3）。`nix` が無い・ビルドに失敗したときは skip でなく失敗にする（N5）。
- **Runner-up**: Project verify が先に `nix build` して store path を環境変数で渡す形。テスト単体で再現できず、変数が無いときに skip へ逃げやすい（N5・E5 の破り方）ので負けた。dev shell の fcitx5 で読み込む形は、新しい fcitx5 でビルドしたアドオンを古い本体で読む ABI の保証が無いので負けた。
- **Evidence**: evidence-pitfalls.md § 隔離ハーネスはアドオンとライブラリの探索先を `.sekka-prefix` に固定し、テストからは上書きできない; evidence-pitfalls.md § `LD_LIBRARY_PATH` は DT_RUNPATH より先に探されるので、`.sekka-prefix/lib` の libsekka がパッケージの libsekka を隠す; evidence-pitfalls.md § Nix store のファイルは 0444/0555・mtime 1 秒に正規化される — 辞書の 0444 は自動で満たされるが、mtime による鮮度検査は必ず落ちる; evidence-pitfalls.md § root で動く E2E は store の辞書を「書き込み可能」として拒否しうる; evidence-pitfalls.md § パッケージの辞書が使われたことを示すには、`DictionaryPath` 行を省き、`XDG_DATA_DIRS` を store の `share` に絞る必要がある; evidence-domain.md § fcitx5 のアドオンの互換は SONAME `libFcitx5Core.so.7` で、CMake の版判定は AnyNewerVersion。古い本体で新しい本体向けにビルドしたアドオンが動く保証は無い; evidence-codebase.md § Checks run（dev shell の fcitx5 5.1.16）
- **Confidence**: medium

### Cachix へ push する CI の書き方

- **Decision**: 公開2サブツリーに新しい workflow `.github/workflows/nix.yml` を足し、既存の `ci.yml` の `on` は変えない。`on.push.branches: [master]`・`on.push.tags: ['v*']`・`on.pull_request`。ジョブは ubuntu-latest（一般ユーザー）で `actions/checkout`（既存 `ci.yml` と同じ v4）→ `cachix/install-nix-action@v32` → `cachix/cachix-action@v17`（`name: sekka`、`authToken: ${{ secrets.CACHIX_AUTH_TOKEN }}`、`skipPush: ${{ github.event_name == 'pull_request' }}`）→ `nix build .#default`（fcitx5-sekka は入力の libsekka を公開 flake から取る）。workflow の既定は `permissions: contents: read`。token には `authToken` 以外で触れない（N1）。fcitx5-sekka の同じ workflow に、`flake.nix` の libsekka のタグと `CMakeLists.txt` の `GITHUB_ACTION_BUILD_SEKKA_VERSION` の一致を確かめるステップを置く（E4）。
- **Runner-up**: 既存 `ci.yml` の `on` に `tags` を足して同じファイルにジョブを足す形。archlinux のジョブまでタグで走り、SC8 の「既存ジョブを残す」に触れる差分になるので負けた。
- **Evidence**: evidence-stack.md § cachix/cachix-action の現行は v17、cachix/install-nix-action は v32。install-nix-action は flakes を既定で有効にする; evidence-stack.md § cachix-action は authToken が空文字なら push を止めて失敗しない。cachix push は既にある path を上げ直さない; evidence-stack.md § 既存の公開 CI は `push: branches` だけなので、`v*` タグでは走らない。タグのジョブは `on.push.tags` を足すか別の workflow にする; evidence-pitfalls.md § cachix-action は token が無ければ pull だけになり、既にキャッシュにあるパスは再 push しない; evidence-pitfalls.md § install-nix-action は runner のユーザーを trusted-users に入れ、GitHub からの取得に `GITHUB_TOKEN` を使う; evidence-similar.md § Sekka と同じ「別リポジトリの flake を入力にし、Cachix に載せる」形の fcitx5 アドオンの実例がある
- **Confidence**: high

### GitHub Release を作る CI の書き方

- **Decision**: 公開2サブツリーに新しい workflow `.github/workflows/release.yml` を足す。`on.push.tags: ['v*']` だけ（E8）。最初のジョブでタグ名と版（libsekka は `Cargo.toml`、fcitx5-sekka は `CMakeLists.txt` の `project` の版）の一致を確かめて不一致なら落とす。成果物を作るジョブ（下の配り方の決定に従う行列）の後に、Release を作るジョブを1つだけ置き、そこにだけ `permissions: contents: write`、`concurrency: { group: release-${{ github.ref }}, cancel-in-progress: false }`、`if: startsWith(github.ref, 'refs/tags/v')` を付ける。Release は `softprops/action-gh-release@v3`（既存の Release を更新し、`overwrite_files` 既定 true で同名の添付を置き換える）に `files` と `fail_on_unmatched_files: true` を渡す（E7）。workflow の既定は `contents: read`。
- **Runner-up**: `gh` で `gh release view` の後に `gh release create --verify-tag`、添付は `gh release upload --clobber`。外部の action が要らないが、既存 Release があるときの `gh release create` の挙動が文書に無く、冪等性を shell で書いて検証する手間が増えるので負けた。
- **Evidence**: evidence-stack.md § softprops/action-gh-release@v3 は既存の Release を更新し、同名の添付を既定で上書きする; evidence-stack.md § `gh` で書くなら「無ければ create、添付は `gh release upload --clobber`」の2段になる; evidence-pitfalls.md § `gh release create` は既存の Release に対する挙動を文書化しておらず、冪等にするには存在確認と `upload --clobber` を組み合わせる必要がある。softprops は既存を更新する; evidence-pitfalls.md § 公開2リポジトリの GITHUB_TOKEN の既定は read なので、Release のジョブには `permissions: contents: write` が要る; evidence-pitfalls.md § 再実行は元の SHA・ref・起動者の権限で走り、30 日を過ぎると再実行できない。GITHUB_TOKEN が起こしたイベントは新しい workflow を起こさない; evidence-pitfalls.md § 公開側の既存 CI はブランチの push だけで動き、タグの push では動かない
- **Confidence**: high

### Debian 系・Red Hat 系への配り方

- **Decision**: SC6 の範囲（裁定 (A): Ubuntu 26.04 LTS・Fedora 44・Fedora 45）が空でなければ、その各ディストリの版の公式コンテナ（例: `ubuntu:26.04`・`fedora:44`）の中で、そのディストリの fcitx5 の開発パッケージと rustup の Rust 1.100.1 でビルドし、版名を付けた .deb・.rpm を Release に添付する。apt・dnf のリポジトリ（Copr・PPA・OBS・自前の署名付きリポジトリ）は M016 では作らない。ディストリを問わない1つのバイナリ（tarball・汎用 .deb）は作らない。Nix のビルド結果は流用しない。
- **Runner-up**: Copr（Fedora・openSUSE を1つの spec から署名付きリポジトリで配り、更新も届く）。ABI の面では確かだが、Copr のアカウントと設定が作者の手作業になり、タグ名 `v0.12.0` が Copr の webhook の期待する形と合わず、Debian 系は別の手段が要るので負けた。PPA は署名・vendoring・版ごとの upload で最も重く、tarball は ABI・glibc の保証が弱く N8 に反しやすいので採らない。
- **Evidence**: evidence-domain.md § fcitx5 のアドオンの互換は SONAME `libFcitx5Core.so.7` で、CMake の版判定は AnyNewerVersion。古い本体で新しい本体向けにビルドしたアドオンが動く保証は無い; evidence-domain.md § GitHub Release に .deb・.rpm を添付する方式は、依存を手で書き、署名は任意。更新は届かない; evidence-domain.md § Copr は Fedora・EPEL・openSUSE（Tumbleweed・Leap 16.0）の chroot を1つの SRPM からビルドし、リポジトリは署名される。GitHub のタグの webhook で再ビルドできる; evidence-domain.md § Launchpad PPA は署名したソースパッケージだけを受け付け、ビルド中はネットワークが無い。Rust の依存は vendoring が要る; evidence-domain.md § ディストリを問わない tarball は fcitx5 の ABI を保証できない; evidence-domain.md § ディストリの Rust は 1.100.1 より古い（Ubuntu 26.04 は 1.93、Debian trixie は 1.85、Fedora 44/45 は 1.100.1）; evidence-similar.md § 新しめの fcitx5 アドオンは、ディストリの版ごとに別々の .deb・.rpm を Release に添付している; evidence-similar.md § Hazkey は .deb・tarball を Release に添付し、AUR と非公式の Copr・Nix が周りにある; evidence-pitfalls.md § Nix で build したバイナリは RUNPATH が /nix/store を指すので、そのまま .deb・.rpm・tarball の成果物にはならない
- **Confidence**: medium

### Release に添付するもの

- **Decision**: 範囲が空でないとき、libsekka の Release には対象の版ごとの libsekka のパッケージ（`lib/libsekka.so.0.11`・`sekka.pc`・ヘッダ・`sekka-dict-tool`）、fcitx5-sekka の Release には対象の版ごとの fcitx5-sekka のパッケージ（`sekka.so`・2つの `sekka.conf`・`master-dict.db`、libsekka のパッケージに依存）を添付し、どちらにも `SHA256SUMS` を添付する。fcitx5-sekka のパッケージのジョブは、`GITHUB_ACTION_BUILD_SEKKA_VERSION` のタグの libsekka を同じコンテナでソースからビルドして使う（libsekka の Release の添付を取りに行かない）。パッケージは nFPM で作り、名前・版は `Cargo.toml`・`CMakeLists.txt` から取る（手書きの資産一覧や版を持たない）。依存は deb で `libfcitx5core7`、rpm で `libFcitx5Core.so.7()(64bit)` と libsekka のパッケージ。辞書のパッケージには SKK-JISYO.L の出典と GPL-2.0 以降のライセンス文書を入れる（N3）。範囲が空なら Release は作るが添付は `SHA256SUMS` も含めて無しにし、本文で README の手でビルドする手順を指す（E9）。Nix の store path は添付しない。
- **Runner-up**: fcitx5-sekka のパッケージに libsekka を同梱する1パッケージ形。利用者のダウンロードは1つで済むが、libsekka のパッケージと同じ `libsekka.so.0.11` を持ち衝突し、2リポジトリの責務分離（憲章）を崩すので負けた。パッケージを CPack で作る形は fcitx5-sekka では依存の自動検出が使えるが、libsekka 側に別の道具が要り2系統になるので負けた。
- **Evidence**: evidence-similar.md § Sekka と同じ2リポジトリ構成の fcitx5-cskk は、flake なし・Release に Ubuntu 向け .deb を1つだけ添付し、CI は libcskk の Release の .deb を取ってくる; evidence-similar.md § fcitx5-cskk・libcskk の手作りの .deb は版の食い違いを起こしている（保守の手間の実例）; evidence-domain.md § GitHub Release に .deb・.rpm を添付する方式は、依存を手で書き、署名は任意。更新は届かない; evidence-domain.md § ディストリ自身は fcitx5 のアドオンを SONAME の自動依存だけで縛り、本体の更新に合わせてアドオンをまとめて出し直す
- **Confidence**: medium

### Debian 系・Red Hat 系の範囲（SC6）

- **Decision**: ユーザーの裁定「3. (A)」（2026-12-03、INTENT C7）により (A) Ubuntu 26.04 LTS の .deb と Fedora 44・45 の .rpm（行列3つ）を Release に添付する。以下は裁定の前に示した証拠と選択肢。証拠で決まる部分: サポート中で fcitx5 5.1.13 以上を持つのは Ubuntu 26.04 LTS（5.1.19、2031-05 まで）・26.10（5.1.22、2027-07 まで）、Fedora 44・45（5.1.24）、openSUSE Leap 16.0（5.1.13 ちょうど）・Tumbleweed（5.1.23）、Debian testing・sid（ローリング）。Debian 13・12、Ubuntu 24.04・22.04、RHEL 8・9・10（EPEL に fcitx5 が無い）は対象外。選択肢: (A, 推奨) Ubuntu 26.04 LTS の .deb と Fedora 44・45 の .rpm（行列3つ）— 理由: 寿命の長い LTS と Red Hat 系の主な配布を押さえ、版の入れ替わりの手間が最小（Fedora は約半年ごとに行列の1行を差し替える）。(B) A に Ubuntu 26.10・openSUSE Leap 16.0・Tumbleweed・Debian testing を足す広い行列（fcitx5-lotus の形。ローリングは版の差に追い続ける手間）。(C) 空 — 成果物は作らず README に対応しない理由と手でビルドする手順だけ（保守ゼロ、SC6 の空の分岐）。(D) A の .deb に加え Red Hat 系は Copr のリポジトリ（更新が届くが作者のアカウント準備が要る）。どれを選んでも、対象外の版は README と Release に理由付きで書く（N8）。
- **Runner-up**: (C) 空。保守の手間はゼロだが、C1「Redhat系、Debian系への対応は議論する」と SC6 の意図（配れる版には配る）から一段弱いので推奨の次に置く。
- **Evidence**: evidence-domain.md § Debian の安定版（13 trixie・12 bookworm）はどれも 5.1.13 に届かない。届くのは testing（14 forky）と sid だけ; evidence-domain.md § Ubuntu で 5.1.13 以上は 26.04 LTS（5.1.19）・26.10（5.1.22）と開発版だけ。24.04 LTS は 5.1.7; evidence-domain.md § Fedora はサポート中の 44・45 がともに 5.1.24（5.1.25 が testing 待ち）。43 は 2026-12-01 で EOL; evidence-domain.md § RHEL・EPEL（8・9・10）には fcitx5 のビルド済みパッケージが無い; evidence-domain.md § openSUSE は Leap 16.0 が 5.1.13 ちょうど、Tumbleweed が 5.1.23。Leap 15.6 は 5.1.1 で 2026-04 に EOL; evidence-similar.md § 新しめの fcitx5 アドオンは、ディストリの版ごとに別々の .deb・.rpm を Release に添付している
- **Confidence**: medium

### Nix の利用者への Cachix の案内

- **Decision**: flake に `nixConfig.extra-substituters` は書かない。README（日英）は `cachix use sekka`（nix.conf に書く）と、NixOS の `nix.settings.substituters`・`nix.settings.trusted-public-keys` の例を示し、「その公開鍵で署名されたものを入れることになる」と一言添える。`trusted-users` や `accept-flake-config` は勧めない（N6）。NixOS の設定例は `i18n.inputMethod.fcitx5.addons = [ sekka.packages.x86_64-linux.default ];`。`inputs.nixpkgs.follows` で利用者の nixpkgs に揃えるとキャッシュが効かず手元でビルドが走ることを書く。
- **Runner-up**: fcitx5-vinput のように `nixConfig` に substituter と鍵を書く形。一般ユーザーには確認が出るか無視され（`accept-flake-config` 既定 false）、受け入れを勧めると N6 に触れるので負けた。
- **Evidence**: evidence-pitfalls.md § `trusted-users` への追加は実質 root を渡すことで、`accept-flake-config` の既定は false; evidence-pitfalls.md § Cachix の結果が使われるのは、利用者の評価した derivation が CI と同じとき（nixpkgs を `follows` で差し替えると外れる）; evidence-pitfalls.md § fcitx5-with-addons と NixOS の `i18n.inputMethod.fcitx5.addons` は、パッケージの `lib/fcitx5` と `share` を wrapper の環境変数で見せる; evidence-similar.md § Sekka と同じ「別リポジトリの flake を入力にし、Cachix に載せる」形の fcitx5 アドオンの実例がある; evidence-similar.md § fcitx5 アドオンの flake は nixpkgs の `fcitx5` を入れて cmake でビルドし、NixOS は `i18n.inputMethod.fcitx5.addons` に渡す
- **Confidence**: medium

### 公開 CI の workflow の検証方法

- **Decision**: 公開側の workflow は milestone の中で動かせないので、`tools/tests` に Python で YAML を読む静的検査を足す: `on` の条件（`nix.yml` は master・`v*`・pull_request、`release.yml` は `v*` のタグだけ）、`permissions`（既定 read、Release のジョブだけ `contents: write`）、`concurrency`、`skipPush` の式、`secrets.CACHIX_AUTH_TOKEN` が `authToken` 以外に現れないこと、既存 `ci.yml` のジョブが残っていること、E4 の一致。actionlint が dev shell で使えるなら併用してよい。
- **Runner-up**: 公開リポジトリで試しに走らせる形。N2（milestone の中で公開リモートへ push しない）に反するので負けた。
- **Evidence**: evidence-pitfalls.md § 公開サブツリー内の `.github/workflows` はミラーでそのまま公開側に出て、モノレポのルート CI では走らない; evidence-pitfalls.md § 再実行は元の SHA・ref・起動者の権限で走り、30 日を過ぎると再実行できない。GITHUB_TOKEN が起こしたイベントは新しい workflow を起こさない
- **Confidence**: high

## For the planner

- **Wave-1 blockers**: (1) fenix の `toolchainOf` + `makeRustPlatform` + cargo-c で libsekka の flake が通り、出力が `lib/`（`lib64` でない）に `libsekka.so.0.11`・`sekka.pc`（`0.11.0`）・ヘッダ・`bin/sekka-dict-tool` を持つこと（fenix と makeRustPlatform の組み合わせは「動くはず」止まり、medium）。`buildRustPackage` の既定の checkPhase（`cargo test`、625 件・sled）が sandbox で通るかもここで確かめる。(2) fcitx5-sekka の flake が `--override-input libsekka ./libsekka --no-write-lock-file` で通り、`lib/fcitx5/sekka.so`・2つの `sekka.conf`・0444 の `master-dict.db` を出すこと（lib/lib64 は medium）。(3) `fcitx5-sekka/flake.lock` は milestone の中では作らず（裁定「1. (a)」）、`--override-input`・`--no-write-lock-file` で評価できること（`nixpkgs.follows = "libsekka/nixpkgs"` で lock が libsekka だけになることの確認）。(4) パッケージと同じ nixpkgs の fcitx5 本体を隔離ハーネスで起動できること（E2E の決定の (2)、medium）。(5) 範囲（裁定 (A)）について、`ubuntu:26.04` と `fedora:44` のコンテナで rustup 1.100.1 と nFPM で .deb・.rpm を作れること（ローカルの podman・docker で試せるなら試す）。
- **Walking skeleton**: `nix build ./libsekka` → `nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --print-out-paths` → その store path と同じ nixpkgs の fcitx5 で隔離ハーネスを起動し、`Kanji` + Ctrl-J で 漢字、Enter で確定する E2E 1件（SC1→SC2→SC3）。workflow・Release・README はこの上に足す。
- **Pitfalls → tasks**: `path:./libsekka` の 11GB コピー → flake の検証コマンドを書くすべての task と Project verify（`./libsekka` の git+file を使い、新しい `flake.nix` は `git add` してから評価する）; 公開ミラーでだけ壊れる参照（`../rust-toolchain.toml` など）→ libsekka・fcitx5-sekka の flake の task（サブツリーだけを取り出したツリーで `nix build` する検査）; rust toolchain の二重管理 → libsekka の flake の task（`tools/tests` で channel の一致を検査）; sandbox にネットワークが無い → fcitx5-sekka の flake の task（`SEKKA_SKKJISYO_SOURCE`・`SEKKA_DICT_TOOL` を必ず渡す）; `lib64` に入ると fcitx5-with-addons から見えない → fcitx5-sekka の flake の task（出力のパスを検査）; `LD_LIBRARY_PATH` が RUNPATH を隠す・`lib64` の固定・mtime の鮮度検査・root の `access(W_OK)` → E2E の task（決定の (1)〜(6)。既存 364 件の既定値は変えない）; `DictionaryPath` を書くと探索されない → E2E の task（`OMIT_LINE`）; v0.11.0 に flake が無い → `PUBLISHING.md` を直す task（lock を作る段）と E4 の検査の task; 既存 `ci.yml` はタグで動かない・`permissions` を書くと他は none・既定は read → workflow の task（新しい workflow に分け、Release のジョブだけ `contents: write`）; 再実行は同じ SHA で走り workflow の誤りは直らない → Release の task（最初にタグと版の一致を検査）; softprops の添付の置き換えは不可分でない → Release の task（`concurrency` で直列）; fork の PR で secret が空 → Cachix の task（`skipPush` を明示）; token の漏れ → Cachix の task と final review（N1、`authToken` 以外で参照しない）; Nix のビルド結果は RUNPATH が store を指す → .deb・.rpm の task（コンテナで別にビルド）; 手書きの資産一覧の版ずれ（cskk）→ パッケージの task（版を `Cargo.toml`・`CMakeLists.txt` から取る）; `trusted-users`・`accept-flake-config`・`follows` の扱い → README の task（N6、キャッシュが効く条件を書く）; GPL の辞書 → パッケージと README の task（N3）; 対象外の版を対応済みに見せない → README と Release 本文の task（N8）。

## User rulings

- 「1. libsekkaにflake足したら良いのか? 2. (a) 3. (A)」（2026-12-03）— 2 は SC2 の検証コマンドを `./libsekka`（git+file）と `--no-write-lock-file` に直す、3 は (A) Ubuntu 26.04 LTS の .deb と Fedora 44・45 の .rpm。1 は質問で、説明（v0.11.0 には flake が無く、M016 で足す flake が公開されるのは次の版から）の後に次の裁定。
- 「1. (a)」（2026-12-03）— `fcitx5-sekka/flake.nix` の入力は `github:YuSabo90002/libsekka/v` + `GITHUB_ACTION_BUILD_SEKKA_VERSION`、一致は検査で確かめる。`fcitx5-sekka/flake.lock` はリリースの手作業（libsekka 公開とタグ → モノレポで `nix flake lock` → コミット → fcitx5-sekka 公開）で作り、その段を `PUBLISHING.md` に足す。

## Still unknown

- なし（3つの NEEDS-USER は User rulings で解決し、INTENT の Corrections C5〜C7 に記録した）
