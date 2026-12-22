# Evidence — codebase

<!-- Written by the codebase mapper during /gsd-path-inspect. Read by define
     (brownfield mode), researchers (fifth standard dimension), the planner
     (conventions are binding), and reviewers. -->

Repo root: /home/yuta/Documents/sekka-fcitx5
Scanned: 2026-12-22 (Audited HEAD d3b9f69faff0ac332d507f93cbd9749750553024, sidecar `verify/inspect-codebase`)
Checks run: `python -B -m pytest -q -p no:cacheprovider tools/tests`（`nix shell` の python3 + pytest + pyyaml、sidecar で）→ 448 passed, 3 skipped（3.90s）。`git status --short --ignored` → 何も残らない。cargo・nix build・パッケージのビルドは sidecar に target/ などを残すため走らせていない（静的に確認）。

## Map

- **Stack**: Rust 1.100.1（ルート `rust-toolchain.toml`、clippy・rustfmt・rust-src、Windows の2 target）。`ibus-sekka/Cargo.toml`: crate `ibus-sekka` 0.1.0、edition 2021、`publish = false`、bin `ibus-engine-sekka`、依存は `sekka`（git `YuSabo90002/libsekka` tag `v0.19.0`）・`zbus 5`（async-io）・`async-io 2`・`async-executor 1`・`serde_json 1`・`futures-lite 2`。libsekka 0.19.0、fcitx5-sekka 0.19.0（`fcitx5-sekka/CMakeLists.txt:2`）、windows-sekka 0.6.0。Nix は nixpkgs-unstable + fenix（ルート `flake.nix`）。パッケージは nFPM 2.49.0 + rustup 1.29.3 + cargo-c 0.10.28（`libsekka/packaging/build-packages.sh:34-39`）。
- **Entry points**: `ibus-sekka/src/main.rs:160` の `main`（`--ibus` が無ければ exit 2）。component の雛形 `ibus-sekka/data/sekka.xml.in`（`@ENGINE_EXEC@ --ibus`）。公開3サブツリーの公開 CI は各サブツリー内の `.github/workflows/`（`libsekka`・`fcitx5-sekka` は `ci.yml`・`nix.yml`・`release.yml`、`windows-sekka` は `ci.yml`・`release.yml`）。モノレポのルート CI は `.github/workflows/ci.yml`（ジョブ libsekka・fcitx5-sekka・commitlint・tools-tests・e2e・nix・master-dict・libsekka-windows・windows-sekka・windows-sekka-tsf・ibus-sekka・e2e-ibus）。公開の道具は `tools/mirror.sh`・`tools/bump_version.py`・`PUBLISHING.md`。
- **Architecture**: ibus-sekka は zbus で IBus のバスに直接つなぎ、`/org/freedesktop/IBus/Factory` を出して名前 `org.freedesktop.IBus.Sekka` を取り、接続が閉じるまで待つ（`main.rs:136-158`）。辞書は起動時に1回だけ開き（マスターは `$XDG_DATA_HOME`→`$XDG_DATA_DIRS`（既定 `/usr/local/share:/usr/share`）→ビルド時の `IBUS_SEKKA_DATADIR` の順に `ibus-sekka/master-dict.db` を探す、`dict_path.rs:73-87`）、ユーザー辞書は fcitx5-sekka と共有の `$XDG_DATA_HOME/fcitx5/sekka/user-dict.db`（`dict_path.rs:17`）。設定は `$XDG_CONFIG_HOME/ibus-sekka/config.json`（`config.rs:62-72`）。変換の判断は libsekka の C ABI だけ（`sekka_ffi.rs`）。公開はモノレポを canonical にし、`tools/mirror.sh` がサブツリーに触れたコミットを1つずつ `pub/<prefix>` に再生して公開リモートの `master` に押す。
- **Conventions**: 公開サブツリーのコメント・ワークフローのコメントは英語、`tools/`・`e2e*`・文書・コミットは日本語（Conventional Commits と GSD Path の件名、`tools/commitlint.py`）。公開サブツリーの文書は `README.md`/`README.en.md` と `docs/X.md`/`docs/X.en.md` の日英の組で、`tools/tests/test_docs_pairs.py` が見出しの列・表の行数・コードブロック数・切り替えリンク・相対リンクを静的に検査する（`SUBTREES = ["libsekka", "fcitx5-sekka", "windows-sekka"]`、`JA_ONLY = {"windows-sekka/docs/manual-check.md"}`）。公開まわりの各変更には `tools/tests/test_*.py` の静的検査を足す慣習（`test_public_workflows.py`・`test_windows_publish.py`・`test_fcitx5_sekka_flake.py`・`test_package_deps.py`・`test_readme_install.py` など）。リリースは `v*` タグの push で `release.yml` が check-version → Ubuntu 26.04・Fedora 44・45 のコンテナでパッケージ → `softprops/action-gh-release@v3` で `.deb`・`.rpm`・`SHA256SUMS`、本文は `.github/release-notes.md`。SKK-JISYO.L は commit `14a1df7e…`・SHA256 `c791f578…` で固定し、各所の一致を検査で縛る。マスター辞書は 0444 で配る。
- **Maturity**: ibus-sekka は M029〜M031 で機能（変換・候補・ページ・ガイド・単語登録・SandS・設定・失敗の知らせ）が揃い、ルート CI の `ibus-sekka`（fmt・clippy・[patch] の確認・build・test）と `e2e-ibus`（archlinux コンテナ、xdist）で走る。配布は無い: `ibus-sekka/` には README・`.github/`・`packaging/`・`flake.nix`・`.gitignore`・アイコンが無く、手確認用の `nix/ibus-sekka-dev.nix`（ルート flake の `packages.ibus-sekka-dev`）だけがある。`tools/` に ibus-sekka の項は1つも無い（`mirror.sh` の case、`bump_version.py` の枝、`test_docs_pairs.py` の SUBTREES）。tools/tests は全通過。
- **Recent activity**: 直近 40 コミットは M030（候補・編集）と M031（単語登録・SandS・設定・失敗の知らせ）の T### と build/ship。2026-12-01 以降のファイル変更は windows-sekka 374・fcitx5-sekka 142・libsekka 120・tools 61・ibus-sekka 48・e2e-ibus 35・.github 31。HEAD は M031 の取り込み（PR #66）。

## Finding: tools/ のどこにも ibus-sekka の枝が無い

- **Claim**: `tools/mirror.sh` の prefix の case は `libsekka`・`fcitx5-sekka`・`windows-sekka` だけで、それ以外は `unknown prefix` で exit 1。`tools/bump_version.py` の subparser も3つだけ。`git remote -v` に `ibus-sekka-public` は無く、`pub/ibus-sekka` ブランチ・`mirror/ibus-sekka` タグも無い。
- **Source**: `tools/mirror.sh:53-58`、`tools/bump_version.py:339-345`、`grep -n ibus tools/bump_version.py tools/mirror.sh tools/tests/test_mirror.py tools/tests/test_bump_version.py tools/tests/test_docs_pairs.py` → 0 件、`git remote -v`・`git branch -a | grep pub/`・`git tag -l 'mirror/*'`
- **Confidence**: high
- **Why it matters here**: mirror.sh は既存の `pub/<prefix>`（グラフト点）と `mirror/<prefix>` タグを前提にする（`mirror.sh:65-66`）。初回は PUBLISHING.md の「windows-sekka の初回公開」と同じ `git commit-tree HEAD:ibus-sekka` の手順（人の操作）が要り、2回目以降のために case と remote 名 `ibus-sekka-public` を足す。

## Finding: libsekka の版上げが ibus-sekka/Cargo.lock を更新しない

- **Claim**: `bump_libsekka` は `libsekka/Cargo.lock` と `windows-sekka/Cargo.lock` の `sekka` の版だけを書き換える。`ibus-sekka/Cargo.lock:655-656` にも同じ path の `sekka` 0.19.0 の項があり、ルート CI の ibus-sekka ジョブは `--locked` でビルドする。
- **Source**: `tools/bump_version.py:46-48,178-188`、`ibus-sekka/Cargo.lock:655`、`.github/workflows/ci.yml`（ibus-sekka ジョブの `cargo clippy --locked`・`cargo build --release --locked`）
- **Confidence**: high（コードから。実際に版上げして落ちることは試していない）
- **Why it matters here**: 次の libsekka の版上げで ibus-sekka の `--locked` が落ちる可能性が高い。ibus-sekka の枝を足すときに、libsekka の枝にも ibus-sekka の lock と `Cargo.toml` の `tag = "v<版>"`（windows-sekka の `--libsekka` と同じ扱い）を入れるかを決める必要がある。

## Finding: ibus-sekka の版は Cargo.toml と component XML の2か所に重複

- **Claim**: 版 0.1.0 が `ibus-sekka/Cargo.toml:3` と `ibus-sekka/data/sekka.xml.in:10` の `<version>` に別々に書かれている。XML の `<homepage>` は `https://github.com/YuSabo90002/sekka-workspace`（`sekka.xml.in:13`）で、公開ミラーの URL ではない。`<textdomain>ibus-sekka</textdomain>` はあるが翻訳ファイルは無い。`<icon>` 要素は無い。
- **Source**: `ibus-sekka/Cargo.toml:3`、`ibus-sekka/data/sekka.xml.in:6-27`
- **Confidence**: high
- **Why it matters here**: bump_version の ibus-sekka の枝は両方を書き換える（または XML をビルド時に Cargo の版から作る）必要がある。release の check-version もどちらを正とするかを決める。初版の版番号（0.1.0 のままか）は ROADMAP で define に委ねられている。

## Finding: ibus-sekka/Cargo.lock の sekka は path の項で、ミラーの木と公開 flake ではそのまま使えない

- **Claim**: `ibus-sekka/Cargo.lock` の `sekka` の項には `source` が無い（ルート `.cargo/config.toml` の `[patch."https://github.com/YuSabo90002/libsekka"] sekka = { path = "libsekka" }` で手元に差し替えた結果）。ルート CI はこの差し替えを `cargo metadata` で確かめている。windows-sekka は同じ状況を、公開側 workflow で `cargo update --workspace` の後に `--locked` でビルドして解いている（PUBLISHING.md「版の運用」、`windows-sekka/.github/workflows/release.yml:95-96`）。`nix/ibus-sekka-dev.nix` はこの path の項に頼ってモノレポの木から作る（同ファイル 3-6 行のコメント、`cargoLock.lockFile = root + "/ibus-sekka/Cargo.lock"`）。
- **Source**: `.cargo/config.toml`、`ibus-sekka/Cargo.lock:655-660`（source 行なし）、`.github/workflows/ci.yml` ibus-sekka ジョブの「Check that [patch] uses the local libsekka」、`nix/ibus-sekka-dev.nix:1-6,99-101`
- **Confidence**: high（事実）／medium（公開 flake での帰結）
- **Why it matters here**: 公開 ibus-sekka の `flake.nix` は `rustPlatform.buildRustPackage` の `cargoLock` に git 依存の `outputHashes` か、libsekka の flake 入力を path で差し込む仕組みが要る。dev.nix をそのまま公開用に流用できない。公開側の deb・rpm のビルドも windows-sekka と同じ `cargo update --workspace` の扱いが要る。

## Finding: ルート CI の nix ジョブは ibus-sekka の Nix を何も作らない

- **Claim**: ルート CI の nix ジョブは libsekka と fcitx5-sekka の flake を、モノレポの木とサブツリーだけの木（`git archive HEAD libsekka fcitx5-sekka`）の両方で作るが、`ibus-sekka-dev` も ibus-sekka の flake も作らない。`.github/ci/packages.sh`（deb・rpm のコンテナ検査）はルート CI から呼ばれず手で走らせるもので、libsekka と fcitx5-sekka だけを扱う（images は `ubuntu:26.04 fedora:44 fedora:45`）。
- **Source**: `.github/workflows/ci.yml:122-148`、`grep -rn 'packages.sh\|ibus-sekka-dev' .github tools e2e-ibus` → `bump_version.py:53`（SONAME の対象として）と `test_ibus_manual_check.py` だけ、`.github/ci/packages.sh:1-34`
- **Confidence**: high
- **Why it matters here**: SC5（ルート CI 緑）を保ちつつ公開 flake をモノレポで検証する場所は、fcitx5-sekka と同じく nix ジョブの「サブツリーだけの木」のステップを延ばす形が前例になる。packages.sh に ibus-sekka を足すかは計画の判断。

## Finding: fcitx5-sekka の配布の型（倣う対象）

- **Claim**: fcitx5-sekka は `release.yml`（check-version で `CMakeLists.txt` の版とタグを照合 → matrix `ubuntu:26.04`・`fedora:44`・`fedora:45` のコンテナで `packaging/build-packages.sh` → release ジョブで `SHA256SUMS` と `softprops/action-gh-release@v3`、`concurrency` で同じタグを直列化）、`nix.yml`（`cachix/cachix-action@v17`、キャッシュ `sekka`、PR では push しない、`CACHIX_AUTH_TOKEN`）、`packaging/nfpm.yaml`（deb と rpm で `overrides` を分け、マスター辞書を 0444、`LICENSE`・`LICENSE.dictionary` を `/usr/share/doc/<pkg>/`、license `GPL-3.0-or-later AND GPL-2.0-or-later`）、`flake.nix`（SKK-JISYO.L を fixed-output fetch、DICTIONARY の notice、`packages.default` と `fcitx5-with-sekka`）。libsekka のパッケージは build-packages.sh の中で rustup を SHA256 で固定して入れる。
- **Source**: `fcitx5-sekka/.github/workflows/release.yml:1-100`、`fcitx5-sekka/.github/workflows/nix.yml:1-50`、`fcitx5-sekka/packaging/nfpm.yaml:1-88`、`fcitx5-sekka/flake.nix:1-118`、`libsekka/packaging/build-packages.sh:8-39,104-113`
- **Confidence**: high
- **Why it matters here**: ibus-sekka は libsekka を rlib で静的にリンクする（`Cargo.toml:15`）ので、fcitx5-sekka と違い deb・rpm に `libsekka` パッケージへの依存は要らない。一方マスター辞書を作る `sekka-dict-tool` はビルド時に libsekka のタグから作る必要がある（windows-sekka の release の master-dict ジョブが前例、`windows-sekka/.github/workflows/release.yml:31-77`）。

## Finding: 配布での置き場所は dev.nix の形だけが決まっている

- **Claim**: dev.nix の出力は `libexec/ibus-engine-sekka`、`share/ibus/component/sekka.xml`（exec を絶対パスに置き換え）、`share/ibus-sekka/master-dict.db`（0444）、`share/doc/ibus-sekka/{DICTIONARY,LICENSE}`。エンジンは `/usr/share/ibus-sekka/master-dict.db` を `XDG_DATA_DIRS` の既定で見つけられる（`dict_path.rs:23,73-87`）。ビルド時の `IBUS_SEKKA_DATADIR` は最後の候補で、Nix では `$out/share` を入れる（`ibus-sekka-dev.nix:104`）。`meta.isIbusEngine = true`。手確認の VM は `i18n.inputMethod.ibus.engines = [ ibusSekkaDev ]`（`nix/ibus-sekka-manual-check-vm.nix:17-20`）で入れている。
- **Source**: `nix/ibus-sekka-dev.nix:8-13,103-126,144`、`ibus-sekka/src/dict_path.rs:5-26,73-87`、`nix/ibus-sekka-manual-check-vm.nix:17-20`
- **Confidence**: high（Nix の形）／low（deb・rpm での libexec のパス）
- **Why it matters here**: deb・rpm での実行ファイルの場所（`/usr/libexec/ibus-engine-sekka` か Debian 系の `/usr/lib/ibus/` か）は未決で、component の `<exec>` をパッケージごとに置き換える必要がある。component のディレクトリ `/usr/share/ibus/component/` は両方で同じと推定（未確認、ROADMAP の Risk と一致）。SC4 は `i18n.inputMethod.ibus.engines` で入ることで、dev.nix と VM の組がその形をすでに通している。

## Finding: マスター辞書が fcitx5-sekka と別の場所で重複する

- **Claim**: fcitx5-sekka は `/usr/share/fcitx5/sekka/master-dict.db`、ibus-sekka は `share/ibus-sekka/master-dict.db` を探す（`MASTER_DICT_RELATIVE`）。ユーザー辞書だけは `fcitx5/sekka/user-dict.db` を共有する。
- **Source**: `fcitx5-sekka/packaging/nfpm.yaml:49-52`、`ibus-sekka/src/dict_path.rs:17,20`
- **Confidence**: high
- **Why it matters here**: 両方のパッケージを入れると同じ SKK-JISYO.L 由来の辞書（約 33MB、憲章 IV の内訳）が2つ入る。ibus-sekka のパッケージは fcitx5-sekka に依存しない形が自然だが、置き場所の共有の要否は define で確かめる価値がある。

## Finding: ibus-sekka/docs/usage.md の fcitx5 版への相対リンクは検査で縛られている

- **Claim**: `ibus-sekka/docs/usage.md:5,97` が `../../fcitx5-sekka/docs/usage.md` にリンクし、`tools/tests/test_ibus_usage.py:99-100` がこの文字列と、そのファイルが手元に在ることを assert している。公開ミラーの木ではこのリンクは切れる。`ibus-sekka/docs/` は `usage.md`・`manual-check.md` の日本語だけで、`.en.md` は無い。
- **Source**: `ibus-sekka/docs/usage.md:5,97`、`tools/tests/test_ibus_usage.py:99-100`、`ls ibus-sekka/docs`
- **Confidence**: high
- **Why it matters here**: リンクを公開 URL（`https://github.com/YuSabo90002/fcitx5-sekka/blob/master/docs/usage.md`、test_docs_pairs の MIRROR_RE が手元で確かめる形）に替えるなら test_ibus_usage.py も変える必要がある。ibus-sekka を `test_docs_pairs.py` の SUBTREES に足すと `usage.en.md` が要り、`manual-check.md` は `JA_ONLY` に足す（windows-sekka と同じ）。

## Finding: エンジンは SIGTERM を捕まえず、ユーザー辞書は終了時にだけ保存する

- **Claim**: `main.rs` にシグナルの扱いは無い（`grep -rn -i 'sigterm\|signal' ibus-sekka/src` はシグナルは D-Bus の signal だけ）。ユーザー辞書の保存は bus の接続が閉じた後の `Dictionaries::close`（`sekka_dictionary_save`）だけ。
- **Source**: `ibus-sekka/src/main.rs:194-211`、`ibus-sekka/src/sekka_ffi.rs:477-498`
- **Confidence**: high（コード）／low（ibus-daemon・ログアウトで実際に SIGTERM が来るかは未確認）
- **Why it matters here**: パッケージで入れた実デスクトップ（SC3）で、ログアウトや `ibus restart` の終わらせ方次第で登録・学習が失われる可能性がある。M032 で直すか持ち越すかは define の判断（ROADMAP の scope に明記なし）。

## Finding: 公開サブツリーとしての土台がほぼ無い

- **Claim**: `ibus-sekka/` にあるのは `Cargo.toml`・`Cargo.lock`・`LICENSE`（fcitx5-sekka/LICENSE と同一の GPLv3）・`rustfmt.toml`・`data/sekka.xml.in`・`docs/{usage,manual-check}.md`・`src/` だけ。README・`.github/`（workflows・release-notes）・`packaging/`・`flake.nix`・`.gitignore`・`rust-toolchain.toml`・アイコンが無い。Rust の版はモノレポ根の `rust-toolchain.toml`（1.100.1、Windows の target を含む）にだけあり、サブツリー単体には無い。Cargo.toml に `repository`・`homepage`・`readme` が無い。
- **Source**: `ls -a ibus-sekka`、`cmp ibus-sekka/LICENSE fcitx5-sekka/LICENSE` → same、`ls */rust-toolchain.toml` → 無し
- **Confidence**: high
- **Why it matters here**: ミラーに出る木はサブツリーだけなので、公開 CI の toolchain の固定（ルート CI は `dtolnay/rust-toolchain@master` で 1.100.1）、`target/` を無視する `.gitignore`、README の日英は ibus-sekka の中に足す必要がある。

## Apparent intent

- IBus 版を、fcitx5-sekka・windows-sekka と同じ「モノレポを canonical にした公開ミラー + タグで動く公開 CI の Release + Cachix の Nix」の型に載せ、4つ目の公開サブツリーにしようとしている — PUBLISHING.md の windows-sekka の初回公開の節、憲章の「公開ミラーは M032 で立ち上げる予定」、ROADMAP M032 の Scope。
- dev.nix の出力の形（libexec・component・share/ibus-sekka）をそのまま公開の配置にするつもりと見える — dev.nix のコメント「公開の flake・deb・rpm は M032」（`flake.nix:35`、`nix/ibus-sekka-dev.nix:1`）。（推測）

## Open questions for define

- ibus-sekka の初版の版番号（今の `Cargo.toml` と component XML は 0.1.0）。
- deb・rpm で `ibus-engine-sekka` をどこに置くか（`/usr/libexec` で両方そろえるか、Debian 系の慣習に合わせるか）。
- マスター辞書を ibus-sekka 自身のパッケージに入れて fcitx5-sekka と重複させてよいか。
- SIGTERM を捕まえてユーザー辞書を保存する修正を M032 に入れるか、持ち越すか。
- `docs/usage.md` の fcitx5 版への参照を、公開 URL へのリンクにするか、IBus 版の文書に内容を写すか。`manual-check.md` は windows-sekka と同じく日本語だけ（`JA_ONLY`）でよいか。
- libsekka の版上げで `ibus-sekka/Cargo.lock`・`Cargo.toml` のタグも書き換えるよう `bump_version.py` の libsekka の枝を広げるか。
- 公開 ibus-sekka で Cachix の `sekka` に push するか（secret `CACHIX_AUTH_TOKEN` の登録は人の操作）。
- component にアイコン（`<icon>`）を付けるか。

## Blocked areas

- cargo build/test・nix build・コンテナでの deb/rpm のビルド — sidecar に生成物（target/・result）を残さない指示のため走らせていない。ルート CI の ibus-sekka・e2e-ibus・nix ジョブの直近の結果は確かめていない。
- Ubuntu 26.04・Fedora 44/45 の IBus の component・libexec の実際の置き場所 — 外部の配布物の確認が要り、静的に確かめられない。
- 公開リポジトリ `YuSabo90002/ibus-sekka` の有無 — ネットワークで確かめていない（ローカルに remote は無い）。
