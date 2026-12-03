# Evidence — pitfalls

<!-- Written by one researcher role. Consumed by the decider. -->

Dimension: pitfalls
Questions assigned: GitHub Actions で Cachix への push と `v*` タグでの Release の作成を、再実行で重複しない形で書く方法（`cachix/cachix-action`・`cachix/install-nix-action`、Release の作成の action か `gh`）。; flake のパッケージを E2E の隔離ハーネスで使う方法（今の `e2e/conftest.py` は `.sekka-prefix` を前提にしている）。

## Finding: 隔離ハーネスはアドオンとライブラリの探索先を `.sekka-prefix` に固定し、テストからは上書きできない

- **Claim**: `isolated_env` は `XDG_DATA_DIRS=.sekka-prefix/share:<fcitx5>/share`、`FCITX_ADDON_DIRS=.sekka-prefix/lib64/fcitx5:<fcitx5>/lib/fcitx5`、`LD_LIBRARY_PATH=.sekka-prefix/lib` を必ず設定する（`e2e/conftest.py:862-864`）。`fcitx5_launcher` の `env_overrides` で変えられるのは `_OVERRIDABLE_ENV_VARS = ("XDG_DATA_DIRS", "XDG_DATA_HOME")` だけで、`FCITX_ADDON_DIRS`・`LD_LIBRARY_PATH` を渡すと起動前に AssertionError になる（`:71-76`、`:952-958`）。さらに `fcitx5_launcher` は `sekka_addon_fresh` に無条件に依存し、`.sekka-prefix/lib64/fcitx5/sekka.so` が無いか古いと失敗する（`:876`、`:681-720`）。
- **Source**: /home/yuta/Documents/sekka-fcitx5/e2e/conftest.py（:40、:71-76、:681-720、:833-873、:876-1010 を読んだ）
- **Confidence**: high
- **Why it matters here**: SC3 の「SC2 で build したパッケージだけを使う」は、今のフィクスチャのままでは満たせない。許可リストを広げるか、`.sekka-prefix` に依存しない別のフィクスチャ（鮮度検査を store path 用に置き換えたもの）が要る。既存の 364 件が使う既定値は変えずに足す必要がある（SC8）。

## Finding: `LD_LIBRARY_PATH` は DT_RUNPATH より先に探されるので、`.sekka-prefix/lib` の libsekka がパッケージの libsekka を隠す

- **Claim**: 動的リンカは DT_RPATH（DT_RUNPATH が無いときだけ）→ `LD_LIBRARY_PATH` → DT_RUNPATH の順に探す。Nix のツールチェーンでリンクした `sekka.so` は RUNPATH を持つ（dev shell でビルドした `.sekka-prefix/lib64/fcitx5/sekka.so` の `readelf -d` は `RUNPATH` に `.sekka-prefix/lib` と `/nix/store/...-glibc-2.42-51/lib` などを持ち、`NEEDED libsekka.so.0.11`）。したがって隔離ハーネスが `LD_LIBRARY_PATH=.sekka-prefix/lib` を渡したまま store の `sekka.so` を読み込むと、store の libsekka ではなく `.sekka-prefix/lib/libsekka.so.0.11` が使われる。
- **Source**: https://man7.org/linux/man-pages/man8/ld.so.8.html（探索順）; `readelf -d /home/yuta/Documents/sekka-fcitx5/.sekka-prefix/lib64/fcitx5/sekka.so`（ローカルで実行、読み取りのみ）; e2e/conftest.py:864
- **Confidence**: high
- **Why it matters here**: E5（`.sekka-prefix` が混ざらない）の最も気づきにくい破り方。SONAME が同じなので症状が出ず、テストは緑のまま別の libsekka を検証してしまう。flake の E2E では `LD_LIBRARY_PATH` から `.sekka-prefix` を外す必要がある。

## Finding: Nix で build したアドオンは `lib64` ではなく `lib/fcitx5` に入る

- **Claim**: Fcitx5UtilsConfig.cmake は、`CMAKE_INSTALL_PREFIX` が fcitx5 自身の prefix と違うとき `FCITX_INSTALL_ADDONDIR` を `${CMAKE_INSTALL_FULL_LIBDIR}/fcitx5`（GNUInstallDirs）にする。fcitx5-sekka はこの変数に `sekka.so` を install する（`fcitx5-sekka/src/CMakeLists.txt:26-27`）。dev shell では `lib64` になっている（`.sekka-prefix/lib64/fcitx5/sekka.so`）が、`$out` に入れるパッケージでは LIBDIR の値（nixpkgs の cmake の既定）に従う。隔離ハーネスは `lib64` をハードコードしている（`e2e/conftest.py:686`、`:863`）。fcitx5-with-addons は `$out/lib/fcitx5` だけを `FCITX_ADDON_DIRS` に足す。
- **Source**: /nix/store/d17c4m029sddinzj9768k6ghdqdxlkss-fcitx5-5.1.16/lib/cmake/Fcitx5Utils/Fcitx5UtilsConfig.cmake:30-68（ローカルで読んだ）; https://raw.githubusercontent.com/NixOS/nixpkgs/nixos-unstable/pkgs/tools/inputmethods/fcitx5/with-addons.nix（`--prefix FCITX_ADDON_DIRS : "$out/lib/fcitx5"`）。nixpkgs の cmake フックが LIBDIR を `lib` にすることは一次資料を開いていない
- **Confidence**: medium
- **Why it matters here**: パッケージが `lib64/fcitx5` に入ると fcitx5-with-addons（NixOS の `i18n.inputMethod.fcitx5.addons`）から見えない。flake の check か E2E で `$out/lib/fcitx5/sekka.so` の存在を確かめるべき。E2E 側も `lib64` 固定を流用できない。

## Finding: Nix store のファイルは 0444/0555・mtime 1 秒に正規化される — 辞書の 0444 は自動で満たされるが、mtime による鮮度検査は必ず落ちる

- **Claim**: Nix は store に入れたファイルのモードを 0444（実行可能なら 0555）にし、mtime を `mtimeStore = 1`（エポックから1秒）にする。`master-dict.db` の 0444（E3）は store に入れるだけで成り立つ。一方 `sekka_addon_fresh` は `sekka.so` の mtime をソースの mtime と比べる（`e2e/conftest.py:695-720`）ので、store の `sekka.so` を渡すと常に「古い」と判定される。
- **Source**: https://raw.githubusercontent.com/NixOS/nix/master/src/libstore/posix-fs-canonicalise.cc（`static constexpr time_t mtimeStore = 1;`、0444/0555 の計算）; https://nix.dev/manual/nix/2.35/command-ref/nix-store/dump（"all files in the Nix store have 444 or 555 permission"。同ページは timestamp を 0 と書いており、ソースの 1 と食い違う。ソースを正とした）
- **Confidence**: high
- **Why it matters here**: flake の E2E の鮮度は mtime ではなく「その場で `nix build` した store path を使う」ことで担保する必要がある。パッケージ側で辞書のモードを明示しなくても SC2 の 0444 は成り立つが、CI の check で `stat` して確かめると E3 の証拠になる。

## Finding: root で動く E2E は store の辞書を「書き込み可能」として拒否しうる

- **Claim**: アドオンは探索で見つけた候補に `access(W_OK) == 0` なら開かずに `WritableRefused` にする（`fcitx5-sekka/src/sekkadictpath.cpp` の `walkDictionaryCandidates`）。root では `access(W_OK)` がモードに関係なく成功する（公開 CI の既存コメントが root では 0444 のテスト辞書まで拒否されると明記し、ctest を `runuser -u tester` で回している）。NixOS 以外のマルチユーザー Nix（GitHub runner の install-nix-action を含む）では `/nix/store` は root が書ける。
- **Source**: /home/yuta/Documents/sekka-fcitx5/fcitx5-sekka/src/sekkadictpath.cpp（`walkDictionaryCandidates`）; /home/yuta/Documents/sekka-fcitx5/fcitx5-sekka/.github/workflows/ci.yml（Test ステップのコメント）; /nix/store が root 書き込み可という点は一次資料を開いていない
- **Confidence**: medium
- **Why it matters here**: 公開 CI で flake の E2E（または辞書を読む check）を archlinux コンテナの root で走らせると、パッケージの辞書が使われず「辞書が見つからない」になる。flake の E2E は一般ユーザーで走らせる。

## Finding: パッケージの辞書が使われたことを示すには、`DictionaryPath` 行を省き、`XDG_DATA_DIRS` を store の `share` に絞る必要がある

- **Claim**: 設定の辞書パスが空でなければ探索せずそのパスだけを使う（`resolveMasterDictionaryCandidates`、README「辞書の探索」）。`fcitx5_launcher` は `dict_path` が必須で、`OMIT_LINE` を渡すと行を書かない（`e2e/conftest.py:46-66`、`:938-967`）。探索は `$XDG_DATA_HOME/fcitx5/` → `$XDG_DATA_DIRS` の各 `fcitx5/` → fcitx5 自身の pkgdatadir の順。既定の `XDG_DATA_DIRS` は `.sekka-prefix/share` を先頭に持つ（`:862`）。今の `.sekka-prefix/share/fcitx5/` には `addon`・`inputmethod` だけで `sekka/master-dict.db` は無い（ローカルの `ls`）が、それは偶然であって保証ではない。`package_prefix` フィクスチャ（Phase 7, D-129）は `OMIT_LINE` と `env_overrides={"XDG_DATA_DIRS": ...}` で同じ形をすでに使っている（`:722-765`）。
- **Source**: /home/yuta/Documents/sekka-fcitx5/fcitx5-sekka/src/sekkadictpath.cpp; /home/yuta/Documents/sekka-fcitx5/fcitx5-sekka/README.md:237-259; /home/yuta/Documents/sekka-fcitx5/e2e/conftest.py
- **Confidence**: high
- **Why it matters here**: SC3 の「辞書は SC2 のパッケージに入っているものが使われ、手で置いた辞書や `.sekka-prefix` の辞書は使われない」をテストで固定する手段。fcitx5 のログの採用した候補のパス（store path）を見れば直接の証拠になる。

## Finding: fcitx5-with-addons と NixOS の `i18n.inputMethod.fcitx5.addons` は、パッケージの `lib/fcitx5` と `share` を wrapper の環境変数で見せる

- **Claim**: `fcitx5-with-addons` は addons を `symlinkJoin` で `$out` にまとめ、`fcitx5` を `--prefix FCITX_ADDON_DIRS : "$out/lib/fcitx5"` と `--suffix XDG_DATA_DIRS : "$out/share"` で wrap する（addon の `extraLdLibraries` は `LD_LIBRARY_PATH` に suffix）。NixOS の fcitx5 モジュールは `pkgs.qt6Packages.fcitx5-with-addons.override { inherit (cfg) addons; }` を使い、`XDG_DATA_DIRS` 自体は設定しない。したがって `share/fcitx5/sekka/master-dict.db` は wrapper の `XDG_DATA_DIRS` 経由で探索に載る（README の「`XDG_DATA_DIRS` に載っていれば設定は要らない」と合う）。`--suffix` なので、利用者側の `XDG_DATA_DIRS` に別の `fcitx5/sekka/master-dict.db` があればそちらが先に勝つ。
- **Source**: https://raw.githubusercontent.com/NixOS/nixpkgs/nixos-unstable/pkgs/tools/inputmethods/fcitx5/with-addons.nix; https://raw.githubusercontent.com/NixOS/nixpkgs/nixos-unstable/nixos/modules/i18n/input-method/fcitx5.nix
- **Confidence**: high
- **Why it matters here**: パッケージのレイアウトは `$out/lib/fcitx5/sekka.so`・`$out/share/fcitx5/{addon,inputmethod}/sekka.conf`・`$out/share/fcitx5/sekka/master-dict.db` で足りる。E2E で wrapper を使う案は、隔離ハーネスの `.sekka-prefix` の値の後ろ・前に付くので、ハーネスの値から `.sekka-prefix` を外さないと E5 を満たさない。

## Finding: `--override-input libsekka path:./libsekka` は無視ファイルを含むディレクトリ全体（ここでは 11GB の `target/`）を store にコピーする

- **Claim**: Git リポジトリ内のパス参照は `git+file:` として扱われ、Git に追加されたファイルだけが取り込まれる。`path:` 型は Git を通らずディレクトリを丸ごとコピーし、`.gitignore` の対象（Rust の `target/`）も入る。このリポジトリの `libsekka/target` は `du -sh` で 11G。
- **Source**: https://nix.dev/manual/nix/2.28/command-ref/new-cli/nix3-flake.html（"files are fetched directly from the local `path` as long as they have been added to the Git repository"）; https://discourse.nixos.org/t/slow-nix-eval-for-unit-tests-after-adding-a-rust-program/71574（"the whole src, including directories in `.gitignore` is copied into Nix store"、"`target` directory ... several GiB"）; `du -sh /home/yuta/Documents/sekka-fcitx5/libsekka/target`（ローカル）
- **Confidence**: high
- **Why it matters here**: SC2 の文言どおりの `path:./libsekka` は、開発機（と Project verify）で 11GB を store に入れる。`--override-input libsekka ./libsekka`（git+file 扱い）や `git+file:.?dir=libsekka` なら追跡ファイルだけになる。逆に git+file では、まだ `git add` していない `flake.nix` は見えない（task の Verify がコミット前の作業ツリーで走るときの罠）。

## Finding: 公開 libsekka の `v0.11.0` には flake.nix が無いので、fcitx5-sekka の flake.lock はこの milestone の中では公開タグに固定できない

- **Claim**: `gh api repos/YuSabo90002/libsekka/contents/flake.nix?ref=v0.11.0` は 404。`v0.11.0` のツリーは `.github .gitignore Cargo.lock Cargo.toml LICENSE README.en.md README.md benches bin cbindgen.toml clippy.toml examples rustfmt.toml src tests`。fcitx5-sekka の flake の入力 `github:YuSabo90002/libsekka/<tag>` は、flake.nix を含む libsekka のタグ（次の版）が公開されるまで評価も lock もできない。`fcitx5-sekka/CMakeLists.txt` の `GITHUB_ACTION_BUILD_SEKKA_VERSION` は 0.11.0（E4 の基準）。
- **Source**: `gh api`（読み取りのみ、ローカルで実行）; /home/yuta/Documents/sekka-fcitx5/fcitx5-sekka/bin/sekka_version.sh; /home/yuta/Documents/sekka-fcitx5/PUBLISHING.md（公開の順序 1〜5）
- **Confidence**: high
- **Why it matters here**: E4（flake のタグ = `GITHUB_ACTION_BUILD_SEKKA_VERSION`）を今の 0.11.0 で満たすと、公開 fcitx5-sekka の `nix build` は壊れる。flake.lock の libsekka のエントリは「libsekka を公開しタグを付けた後、fcitx5-sekka を公開する前」にモノレポで `nix flake lock --update-input libsekka` してコミットする手順が要り、PUBLISHING.md の順序 2 と 3 の間に1段増える。milestone の中のローカル検証は `--override-input` しかない（INTENT の Risks と一致）。

## Finding: 公開 libsekka の flake はモノレポ根の `rust-toolchain.toml` を参照できない

- **Claim**: `rust-toolchain.toml`（`channel = "1.100.1"`）はモノレポの根にあり、`libsekka/` 内には無い。モノレポの `flake.nix` は fenix の `fromToolchainFile { file = ./rust-toolchain.toml; sha256 = ...; }` で読む。公開ミラーはサブツリーだけを出すので、libsekka の flake が `../rust-toolchain.toml` を読むとモノレポでは通り公開側で壊れる。nixpkgs の `buildRustPackage` は nixpkgs の rustc を使い、ツールチェーンファイルについては文書に記述が無い（版を指定するには fenix・rust-overlay を `makeRustPlatform` に渡す）。`Cargo.toml` に `rust-version` は無い。
- **Source**: /home/yuta/Documents/sekka-fcitx5/flake.nix; /home/yuta/Documents/sekka-fcitx5/rust-toolchain.toml; `ls libsekka`; https://raw.githubusercontent.com/NixOS/nixpkgs/master/doc/languages-frameworks/rust.section.md
- **Confidence**: high
- **Why it matters here**: SC1 の flake は自分のサブツリー内のものだけで閉じる必要がある（必要なら toolchain の指定を libsekka 内に複製する）。公開 CI でしか分からない壊れ方なので、モノレポ内で `libsekka/` だけを取り出したツリー（例: `git archive HEAD:libsekka`）で `nix build` する検査が有効。

## Finding: Rust の依存は `cargoLock.lockFile` なら hash の更新が要らない（git 依存は無い）

- **Claim**: `buildRustPackage` の `cargoHash` は全 crate のソースに対する fixed-output の hash で、`Cargo.lock` を変えるたびに更新が要る。`cargoLock.lockFile` を使えば hash なしで `Cargo.lock` から vendoring でき、git 由来の依存があるときだけ `outputHashes` が要る。`libsekka/Cargo.lock` は 120 パッケージで `source = "git` の行は無い。
- **Source**: https://raw.githubusercontent.com/NixOS/nixpkgs/master/doc/languages-frameworks/rust.section.md; `grep 'source = "git' libsekka/Cargo.lock`（0件）
- **Confidence**: high
- **Why it matters here**: 版上げ（`Cargo.lock` の1行）ごとに flake の hash を直し忘れて公開 CI が落ちる罠を避けられる。cargo-c の扱いはこの文書に記述が無い（stack の範囲）。

## Finding: sandbox はネットワークを持たないので、CMake の `file(DOWNLOAD)` による辞書取得はパッケージのビルドでは失敗する

- **Claim**: Linux の sandbox は private な network namespace で走り、ネットワークに出られるのは fixed-output derivation だけ。`FetchSkkJisyo.cmake` は `SEKKA_SKKJISYO_SOURCE` が空だと configure 時に `file(DOWNLOAD ... EXPECTED_HASH SHA256=c791f578…)` する。`SEKKA_SKKJISYO_SOURCE` を与えればダウンロードを丸ごと飛ばす。辞書生成には `SEKKA_DICT_TOOL`（libsekka の `sekka-dict-tool`）も要る（`fcitx5-sekka/CMakeLists.txt:57-110`）。
- **Source**: https://nix.dev/manual/nix/2.28/command-ref/conf-file.html（sandbox の項: "private PID, mount, network ..."、fixed-output は "do not run in private network namespace"）; /home/yuta/Documents/sekka-fcitx5/fcitx5-sekka/cmake/FetchSkkJisyo.cmake
- **Confidence**: high
- **Why it matters here**: E2 の実装形が決まる: `fetchurl { url = ".../14a1df7e.../SKK-JISYO.L"; sha256 = "c791f578…"; }` を `-DSEKKA_SKKJISYO_SOURCE=` に渡し、`-DSEKKA_BUILD_DICT=ON -DSEKKA_DICT_TOOL=${libsekka}/bin/sekka-dict-tool`。固定値は FetchSkkJisyo.cmake と二重管理になる。

## Finding: Nix で build したバイナリは RUNPATH が /nix/store を指すので、そのまま .deb・.rpm・tarball の成果物にはならない

- **Claim**: Nix のツールチェーンでリンクした `sekka.so` の RUNPATH には `/nix/store/...-glibc-2.42-51/lib`・`...-gcc-15.2.0-lib/lib`・fcitx5 の store path が並ぶ（ローカルの `readelf -d`）。Nix の無いシステムではこれらのパスが存在しない。
- **Source**: `readelf -d /home/yuta/Documents/sekka-fcitx5/.sekka-prefix/lib64/fcitx5/sekka.so`（ローカル）
- **Confidence**: high
- **Why it matters here**: SC5・SC6 で Release に添付する Debian 系・Red Hat 系向けの成果物は、Nix の結果を流用できず、各ディストリの環境（コンテナなど）で別に build する必要がある。

## Finding: 公開側の既存 CI はブランチの push だけで動き、タグの push では動かない

- **Claim**: 公開2リポジトリの `ci.yml` は `on: push: branches: [master, main]` と `pull_request` だけ。workflow 構文では、`push` に `branches` だけを書くとタグの push では動かない（逆も同じ）。`v*` で動かすには `tags: ['v*']` を足す。3つより多いタグを一度に push するとイベント自体が作られない。
- **Source**: /home/yuta/Documents/sekka-fcitx5/libsekka/.github/workflows/ci.yml・/home/yuta/Documents/sekka-fcitx5/fcitx5-sekka/.github/workflows/ci.yml; https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax（"won't run for events affecting the undefined Git ref"）; https://docs.github.com/en/actions/writing-workflows/choosing-when-your-workflow-runs/events-that-trigger-workflows（"Events will not be created for tags when more than three tags are pushed at once."）
- **Confidence**: high
- **Why it matters here**: E8（`v*` 以外では Release を作らない）は `tags: ['v*']` のフィルタと、ジョブの `if: startsWith(github.ref, 'refs/tags/v')` で満たせる。既存ジョブの `branches` 指定を壊さずに足す必要がある（SC8）。PUBLISHING.md の手順は refspec でタグを1つずつ押すので3つ制限には当たらない。

## Finding: 公開2リポジトリの GITHUB_TOKEN の既定は read なので、Release のジョブには `permissions: contents: write` が要る

- **Claim**: `gh api repos/YuSabo90002/{libsekka,fcitx5-sekka}/actions/permissions/workflow` はともに `"default_workflow_permissions":"read"`。個人アカウントの新しいリポジトリは 2023-02 以降 read-only が既定。workflow に `permissions` キーを書くと、書かなかった権限はすべて none になる（metadata は read のまま）。
- **Source**: `gh api`（読み取りのみ）; https://github.blog/changelog/2023-02-02-github-actions-updating-the-default-github_token-permissions-to-read-only/（検索結果の要約で確認、ページ本体は開いていない）; https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax（"the unspecified ones are set to none"）
- **Confidence**: high
- **Why it matters here**: `contents: write` を Release のジョブだけに付ければ、ほかのジョブ（ビルド・テスト・fork の PR）は read のままにでき、最小権限になる。付け忘れると公開後の最初のタグで初めて 403 で落ちる（milestone 内では静的検査しかできない）。

## Finding: `gh release create` は既存の Release に対する挙動を文書化しておらず、冪等にするには存在確認と `upload --clobber` を組み合わせる必要がある。softprops は既存を更新する

- **Claim**: `gh release create` のマニュアルは同じタグの Release が既にあるときの挙動を書いていない（`--verify-tag` はタグが無いとき中止するだけ）。`gh release upload --clobber` は「同名の既存の添付を削除して再アップロード」する。`softprops/action-gh-release` は既存の Release があればそれを更新し（"the existing release will be updated with the release assets"）、`overwrite_files` の既定は true。ただし asset API の置き換えは不可分でなく、競合する書き手は「asset が無い」状態を残しうるので、同じ `concurrency` グループ（`cancel-in-progress: false`）で直列化するよう README が勧めている。
- **Source**: https://cli.github.com/manual/gh_release_create; https://cli.github.com/manual/gh_release_upload; https://raw.githubusercontent.com/softprops/action-gh-release/master/README.md
- **Confidence**: high
- **Why it matters here**: E7（同じタグの再実行で作り直さず、同名の添付を重複させない）は、`gh` なら `gh release view "$TAG" || gh release create "$TAG" --verify-tag ...` の後に `gh release upload "$TAG" --clobber`、action なら softprops の既定で満たせる。どちらでも Release を作るジョブは1つにまとめ、`concurrency: release-${{ github.ref }}` で直列化するのが安全。

## Finding: 再実行は元の SHA・ref・起動者の権限で走り、30 日を過ぎると再実行できない。GITHUB_TOKEN が起こしたイベントは新しい workflow を起こさない

- **Claim**: 再実行は元のイベントの `GITHUB_SHA`・`GITHUB_REF` を使い、権限は最初に起動した actor のもの。再実行できるのは最初の実行から 30 日以内、最大 50 回。`GITHUB_TOKEN` によるイベントは `workflow_dispatch`・`repository_dispatch` を除いて workflow の実行を作らない。fork からの `pull_request` では secret は runner に渡らず、`GITHUB_TOKEN` は read-only。
- **Source**: https://docs.github.com/en/actions/managing-workflow-runs-and-deployments/managing-workflow-runs/re-running-workflows-and-jobs; https://docs.github.com/en/actions/writing-workflows/choosing-when-your-workflow-runs/events-that-trigger-workflows
- **Confidence**: high
- **Why it matters here**: workflow の誤りは同じタグの再実行では直らない（タグの commit の workflow が使われる）ので、直すには版を上げた新しいタグが要る。Release のジョブが作った Release で別の workflow（`on: release`）を起こす設計は動かない。fork の PR では `secrets.CACHIX_AUTH_TOKEN` が空になる（E6）。

## Finding: cachix-action は token が無ければ pull だけになり、既にキャッシュにあるパスは再 push しない

- **Claim**: cachix-action の README: push には `authToken` が要る。"Forked pull requests cannot access secrets, so they can only read from public caches."。`skipPush` で push を止められる。既定のデーモンモードは build したパスを post-build hook で非同期に push し、substitute したパスは push しない。`cachix push` は closure を辿り、キャッシュ（と upstream）に無いパスだけを上げる。既存のエントリは置き換えない。README は fork から merge した悪意あるコードが token を漏らしうること、書き込み権限のあるユーザーは secret を読めることも警告している。
- **Source**: https://raw.githubusercontent.com/cachix/cachix-action/master/README.md; https://docs.cachix.org/pushing; https://docs.cachix.org/faq（"No. The existing entry first needs to be deleted."）
- **Confidence**: high
- **Why it matters here**: E6 の「同じ store path を再び push しても成功する」は cachix の既定の挙動で満たせる。「fork の PR では push のステップを動かさない」は、push のジョブを `on: push`（master・`v*`）に限るか、`skipPush: ${{ github.event_name == 'pull_request' }}` で明示する。N1 の観点では、`authToken: ${{ secrets.CACHIX_AUTH_TOKEN }}` 以外で token に触れないこと。

## Finding: install-nix-action は runner のユーザーを trusted-users に入れ、GitHub からの取得に `GITHUB_TOKEN` を使う

- **Claim**: install-nix-action は flakes・nix-command を既定で有効にし、Linux のマルチユーザーでは sandbox が既定で有効。`set_as_trusted_user` の既定は true で、現在のユーザーを `trusted-users` に足す。`github_access_token` の既定は `$GITHUB_TOKEN` で、GitHub の rate limit を避けるために使われる。
- **Source**: https://raw.githubusercontent.com/cachix/install-nix-action/master/README.md
- **Confidence**: high
- **Why it matters here**: CI では cachix-action の substituter を足すのに追加の設定が要らない。fcitx5-sekka の flake が入力 `github:YuSabo90002/libsekka` を取得するときの rate limit も既定の token で避けられる。ただし CI の trusted ユーザーという前提を README の利用者向け手順に持ち込んではいけない（次の Finding）。

## Finding: `trusted-users` への追加は実質 root を渡すことで、`accept-flake-config` の既定は false

- **Claim**: Nix のマニュアル: "Adding a user to trusted-users is essentially equivalent to giving that user root access to the system."。trusted でないユーザーは `trusted-substituters` に載った URL しか substituter として渡せない。`accept-flake-config`（flake の `nixConfig` を確認なしで受け入れる）の既定は false。
- **Source**: https://nix.dev/manual/nix/2.28/command-ref/conf-file.html
- **Confidence**: high
- **Why it matters here**: N6 の根拠。flake に `nixConfig.extra-substituters` を書いても、一般ユーザーには確認が出るか無視される。README は、`cachix use sekka`（root で nix.conf に書く）か、NixOS の `nix.settings.substituters`・`trusted-public-keys` を案内し、`trusted-users` を勧めるならその意味を書く必要がある。

## Finding: Cachix の結果が使われるのは、利用者の評価した derivation が CI と同じとき（nixpkgs を `follows` で差し替えると外れる）

- **Claim**: overlay や `follows` で nixpkgs を差し替えると下の package set が変わり、「flake と同じ nixpkgs の revision を使わない限りバイナリキャッシュは効かない」。Cachix の FAQ は、期待したエントリの hash が違わないかを確かめ、`nix-diff` で derivation を比べるよう勧めている。
- **Source**: https://discourse.flox.dev/t/cache-not-working/854（ysndr の回答、Flox の例だが仕組みは同じ）; https://docs.cachix.org/faq
- **Confidence**: medium
- **Why it matters here**: INTENT の Risks と同じ。NixOS の設定例で `inputs.sekka.inputs.nixpkgs.follows = "nixpkgs"` を勧めると Cachix が効かず手元で Rust と辞書の build が走る。README はどちらを選ぶか（キャッシュを効かせるなら follows しない）を一言書く必要がある。

## Finding: 公開サブツリー内の `.github/workflows` はミラーでそのまま公開側に出て、モノレポのルート CI では走らない

- **Claim**: `tools/mirror.sh` はサブツリーを触ったモノレポのコミットを commit 単位で `pub/<name>` に再生し、`--push` で `pub/<name>:refs/heads/master` を push する。公開 libsekka の `v0.11.0` のツリーに `.github` がある（`gh api .../contents?ref=v0.11.0`）。モノレポのルート `.github/workflows/ci.yml` は libsekka・fcitx5-sekka のビルドを自前で持ち、サブツリーの workflow を呼ばない。
- **Source**: /home/yuta/Documents/sekka-fcitx5/tools/mirror.sh; /home/yuta/Documents/sekka-fcitx5/PUBLISHING.md; /home/yuta/Documents/sekka-fcitx5/.github/workflows/ci.yml; `gh api`（読み取りのみ）
- **Confidence**: high
- **Why it matters here**: SC4・SC5 の workflow は milestone の中では動かせない。YAML の構文・`on` の条件・`permissions`・secret の参照を静的に検査する（例: actionlint、または Python で YAML を読んでキーを確かめる tools/tests）しか証拠にならない。公開の順序（libsekka 先、タグ、fcitx5-sekka）で、libsekka のタグ push の workflow が先に Cachix に libsekka を載せる。

## Assigned questions — answers

- GitHub Actions で Cachix への push と `v*` タグでの Release の作成を、再実行で重複しない形で書く方法（`cachix/cachix-action`・`cachix/install-nix-action`、Release の作成の action か `gh`）。 → `on: push: branches: [master, main]` に `tags: ['v*']` を足す（今の公開 CI はブランチだけでタグでは動かない。workflow-syntax）。Nix のジョブは install-nix-action（flakes 既定有効、`GITHUB_TOKEN` で rate limit 回避）→ cachix-action（`name: sekka`、`authToken: ${{ secrets.CACHIX_AUTH_TOKEN }}`）→ `nix build`。cachix は既にあるパスを再 push せず既存エントリを置き換えないので、再実行しても重複しない（docs.cachix.org/pushing・faq）。fork の PR には secret が渡らず cachix-action は pull だけになるが、push のジョブを push イベントに限るか `skipPush` を PR で true にして明示する（cachix-action README、GitHub の events 文書）。Release はタグのときだけのジョブに `permissions: contents: write`（公開2リポジトリの既定は read、`gh api` で確認）と `concurrency: release-${{ github.ref }}`（cancel-in-progress: false）を付け、`gh` なら `gh release view "$TAG" || gh release create "$TAG" --verify-tag …` と `gh release upload "$TAG" … --clobber`（同名の添付を消して上げ直す）、action なら softprops/action-gh-release（既存の Release を更新、`overwrite_files` 既定 true、ただし asset の置き換えは不可分でないので直列化）。再実行は元の SHA・ref で走るので、workflow の誤りは新しいタグでしか直らない（re-running 文書）。出典は各 Finding の URL。
- flake のパッケージを E2E の隔離ハーネスで使う方法（今の `e2e/conftest.py` は `.sekka-prefix` を前提にしている）。 → 今の `fcitx5_launcher` は `sekka_addon_fresh`（`.sekka-prefix/lib64` の mtime 検査）に無条件に依存し、`FCITX_ADDON_DIRS`・`LD_LIBRARY_PATH` を `.sekka-prefix` に固定して上書きを禁じている（`e2e/conftest.py:71-76,681-720,862-864`）ので、そのままでは使えない。既存 364 件の既定値を変えずに、store path を受け取る別の経路（例: `nix build … --print-out-paths` の結果か環境変数で渡したパス）で、(1) `FCITX_ADDON_DIRS=<pkg>/lib/fcitx5:<fcitx5>/lib/fcitx5`（Nix の結果は `lib64` でなく `lib/fcitx5`。Fcitx5UtilsConfig.cmake）、(2) `LD_LIBRARY_PATH` から `.sekka-prefix/lib` を外す（LD_LIBRARY_PATH は RUNPATH より先に探される。ld.so(8)）、(3) `XDG_DATA_DIRS=<pkg>/share:<fcitx5>/share` に絞り、`dict_path=OMIT_LINE` で探索を使わせる（既存の `package_prefix` と同じ形）、(4) 鮮度は mtime でなく store path の同一性で担保する（store の mtime は常に 1。nix の posix-fs-canonicalise.cc）、(5) 一般ユーザーで走らせる（root は `access(W_OK)` が通り store の辞書を拒否しうる。sekkadictpath.cpp と公開 CI のコメント）。隔離不変条件（`assert_isolation_invariants`）はそのまま通す。fcitx5-with-addons の wrapper を使う場合は `FCITX_ADDON_DIRS` を prefix・`XDG_DATA_DIRS` を suffix で足すので、ハーネス側の値から `.sekka-prefix` を外さないと先に勝つ（with-addons.nix）。モノレポでのビルドは `path:./libsekka` だと 11GB の `target/` を store にコピーするので `./libsekka`（git+file）を使う（nix3-flake、discourse 71574）。

## Dead ends

- `gh release create` のマニュアルで、同じタグの Release が既にあるときの挙動 — 記述が無かった。エラーになるかどうかは一次資料で確かめていない（存在確認を前置する形なら依存しない）。
- GitHub の GITHUB_TOKEN 概念ページ（docs.github.com/en/actions/concepts/security/github_token）と automatic-token-authentication — 既定の権限の値を書いていなかった。リポジトリの実際の設定を `gh api .../actions/permissions/workflow` で確かめて代えた。
- nixpkgs マニュアル全体（nixos.org/manual/nixpkgs/unstable）— 大きすぎて Rust の節に届かず、`doc/languages-frameworks/rust.section.md` の raw を開いた。cargo-c の記述はそこにも無い（stack の範囲）。
- nixpkgs の cmake の setup hook が `CMAKE_INSTALL_LIBDIR=lib` を渡すことの一次資料 — 開いていない。lib/lib64 の Finding は Fcitx5UtilsConfig.cmake の分岐と with-addons の `lib/fcitx5` を根拠にし、confidence を medium にした。
- `/nix/store` が NixOS 以外のマルチユーザー Nix で root に書き込み可能であることの一次資料 — 見つけていない（root の E2E の Finding は medium）。
- `nix build` の out-link が GC root になることの記述 — nix3-build のマニュアルには無かった。E2E 中の GC の影響は調べていない。
- Cachix 公式文書で「利用者の nixpkgs が違うとキャッシュが効かない」を直接述べた箇所 — FAQ には無く、Flox の Discourse の回答（同じ仕組み）を代わりに引いた。
