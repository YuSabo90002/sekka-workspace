# Evidence — codebase

Repo root: /home/yuta/Documents/sekka-fcitx5
Scanned: 2026-11-28
Checks run:
- サイドカー（HEAD 893f7422a9407e473013c2c0951682e7292ef1e8）で `nix develop --command rustc --version` → `rustc 1.96.0-nightly (03749d625 2026-03-14)`。`cargo clippy --version` → `clippy 0.1.96 (03749d6254 2026-03-14)`、`rustfmt --version` → `rustfmt 1.9.0-nightly`
- サイドカーで `nix develop --command bash -c 'cd libsekka && cargo clippy --all-targets -- -D warnings'`（CARGO_TARGET_DIR はサイドカー内の一時ディレクトリ）→ 警告ゼロで終了コード 0
- `podman run docker.io/library/rust:latest`（rustc 1.100.0 (0ef1bc386 2026-11-09)、`rustup component add clippy` で clippy 0.1.100）に libsekka を読み取り専用でマウントし、コンテナ内にコピーして `cargo clippy --all-targets -- -D warnings` → `error: this \`if\` guard returns a bool literal and is followed by another --> src/capi.rs:525:5` の1件で終了コード 101
- 同じコンテナで `cargo clippy --all-targets -- -D warnings -A clippy::needless_bool` → `Finished`、終了コード 0（lib・tests・benches・examples の全ターゲットで、ほかの lint の違反は無い）
- 同じコンテナで `rustup component add rustfmt` の後 `cargo fmt --check` → 終了コード 0
- `gh run view 46145293251`（PR #8）→ `libsekka (Rust)` の Clippy で失敗、`fcitx5-sekka (C++)` は needs により未実行（0s）、e2e・commitlint・tools tests は成功
- `gh run view --job 140979915680 --log` → dtolnay/rust-toolchain@stable（SHA 39008827e6b4319a349e9a42dfc90579dd25f1ca）が `rustc 1.100.1 (20ddd0171 2026-11-25)` に更新（ランナーの既存は 1.100.0）
- `gh run view 46146327422`（master への push、893f742）→ 同じく `libsekka (Rust)` の Clippy で失敗
- `gh run view --job 140979915899 --log`（e2e）→ Arch の pacman が `rust-1:1.100.0-1` を入れている
- `gh run list -R YuSabo90002/libsekka`・`-R YuSabo90002/fcitx5-sekka` → 直近3件はすべて success（最後は 0.7.1 の release、2026-11-28T08:51Z）
- `gh api repos/YuSabo90002/libsekka/tags` → v0.7.1, v0.7.0, v0.6.0, v0.5.0（v0.7.2 は無い）。fcitx5-sekka も v0.7.1 が最新
- `git log --oneline mirror/libsekka..HEAD -- libsekka`・`mirror/fcitx5-sekka..HEAD -- fcitx5-sekka` → どちらも 0c05aea・4e799ac・ef5ec33 の3本が未公開

## Map

- **Stack**: Rust（libsekka、`libsekka/Cargo.toml` の version 0.7.2・edition 2021、`rust-version` は無し、`libsekka/clippy.toml` は `msrv = "1.70.0"`）、C++（fcitx5-sekka、`fcitx5-sekka/CMakeLists.txt:2` が VERSION 0.7.2）、Python の pytest（e2e/）。開発環境は Nix flake（`flake.nix` は nixpkgs-unstable と fenix、`fenixPkgs.latest.*` = nightly）。`flake.lock` の固定は fenix 3dd9d31（2026-03-15）・nixpkgs e80236013（2026-03-14）。
- **Entry points**: ルート CI `.github/workflows/ci.yml`（jobs: libsekka・fcitx5-sekka・commitlint・tools-tests・e2e）。e2e の手順は `.github/ci/e2e.sh`。公開ミラーはそれぞれ `libsekka/.github/workflows/ci.yml`（jobs: rust・capi）と `fcitx5-sekka/.github/workflows/ci.yml`（job: build）を持つ。
- **Architecture**: Rust の取り込み方が CI のジョブごとに3種類ある。(1) dtolnay/rust-toolchain@stable（ルートの libsekka ジョブ、公開 libsekka の rust・capi ジョブ。どれも `stable` で版を固定しない）、(2) archlinux:latest コンテナの `pacman -Syu ... rust cargo-c`（ルートの fcitx5-sekka ジョブ、`.github/ci/e2e.sh:46-47`、公開 fcitx5-sekka の build ジョブ。Arch のローリング版）、(3) 手元の Nix flake（fenix nightly、flake.lock で 2026-03-14 に固定）。clippy・fmt を走らせるのは (1) だけで、(2) は build・test・cinstall だけ。
- **Conventions**: コミットは Conventional Commits と GSD Path の件名（`tools/commitlint.py`）。公開サブツリー内のコメントは英語。CI の YAML のコメントも英語。clippy は `-D warnings`。`#[allow]` は `libsekka/src/context.rs:820`・`:2097` の2か所で、どちらも理由のコメント付き。
- **Maturity**: 手元の toolchain では clippy・fmt が通る。rust 1.100 の clippy では `needless_bool` の1件だけが落ちる（ほかの全ターゲットは通る）。master（893f742）の CI は現在赤。
- **Recent activity**: 直近は M005〜M008 の milestone（各 `plan:`・`build:`・`T###:`・`ship:`・`integrate:`）。M008 は ef5ec33（T001、Ctrl-J 後の Ctrl-U/I/K）と 4e799ac（T002、版を 0.7.2 に）。

## Finding: rust 1.100 の clippy が落とすのは capi.rs:525 の1件だけ

- **Claim**: `cargo clippy --all-targets -- -D warnings` を rust 1.100.0 の clippy で走らせると、違反は `libsekka/src/capi.rs:525-528`（`if keysym == 0xFF08 || is_printable_ascii(keysym) { return false; } true`）の `clippy::needless_bool` だけで、これを `-A` で外すと全ターゲットが通る。
- **Source**: podman の rust:latest（1.100.0）コンテナでの2回の clippy 実行（Checks run 参照）、`libsekka/src/capi.rs:515-529`
- **Confidence**: high（1.100.0 で確認。CI は 1.100.1 だが、CI のログも同じ1件だけを出している）
- **Why it matters here**: lib が1件でコンパイルを止めるため、CI のログだけでは tests・benches の違反の有無が分からない。修正はこの1か所で足りる。

## Finding: 該当行は M008 の T001 で入った

- **Claim**: capi.rs:520-529 の現在の形（Ctrl 分岐の `staged_key` と末尾の `if … { return false; } true`）は ef5ec33（M008 の T001）で書かれた。M007 の CI（46132999388、rust 1.100.0 の時期）は成功している。
- **Source**: `git log -L520,529:libsekka/src/capi.rs`、`gh run list`
- **Confidence**: high
- **Why it matters here**: 回帰の原因は toolchain の差（手元は nightly 1.96 相当、CI は stable 1.100）で、新しい lint の導入というより、新しく書いた形を古い clippy が見逃したもの。

## Finding: 手元の toolchain は「stable」ではなく 2026-03-14 の nightly

- **Claim**: `flake.nix:18-24` は `fenixPkgs.latest.{cargo,rustc,rust-src,clippy,rustfmt}` を combine しており（コメントも「fenix nightly」）、flake.lock の固定で `rustc 1.96.0-nightly (03749d625 2026-03-14)` になる。CI の stable 1.100.1 より4つ前の版系列で、しかも nightly。
- **Source**: `flake.nix:18-24,31`、`flake.lock`（fenix lastModified 2026-03-15）、`nix develop --command rustc --version`
- **Confidence**: high
- **Why it matters here**: 「CI を手元に合わせる」をそのまま取ると、CI を nightly-2026-03-14 に固定することになる。逆に CI 側の stable 版に手元を合わせるなら flake.nix を `fenixPkgs.stable`・`fromToolchainFile` などに変える必要がある。どちらの向きかで変更するファイルが変わる。

## Finding: rust-toolchain.toml は無く、版の宣言はどこにも無い

- **Claim**: リポジトリ（.git・.project を除く）に `rust-toolchain` / `rust-toolchain.toml` は無い。`libsekka/Cargo.toml` に `rust-version` は無く、`libsekka/clippy.toml` に `msrv = "1.70.0"` だけがある。
- **Source**: `find . -name 'rust-toolchain*'`（該当なし）、`grep -n '^(version|edition|rust-version)' libsekka/Cargo.toml`、`libsekka/clippy.toml`
- **Confidence**: high
- **Why it matters here**: dtolnay/rust-toolchain は `toolchain:` 入力か `@<版>` で固定でき、rust-toolchain.toml を置けば rustup（CI）と fenix の `fromToolchainFile`（手元）の両方が同じファイルを読める。ただし rust-toolchain.toml を libsekka/ に置くと公開ミラーにも出る。ルートに置くと公開 libsekka の CI には効かない。

## Finding: Arch コンテナの rust は固定できないが clippy を走らせない

- **Claim**: ルートの fcitx5-sekka ジョブ（`.github/workflows/ci.yml:40-41`）、e2e（`.github/ci/e2e.sh:46-47`）、公開 fcitx5-sekka の build（`fcitx5-sekka/.github/workflows/ci.yml:20-21`）は `pacman -Syu ... rust` で Arch のその日の rust（今日は 1.100.0）を入れ、`cargo cinstall --release`・`cargo build` だけをする。clippy・fmt は走らせない。
- **Source**: 上記の各行、e2e のジョブログ（`rust-1:1.100.0-1`）
- **Confidence**: high
- **Why it matters here**: lint の差で落ちるのは dtolnay の3ジョブだけ。Arch 側の版は pacman では固定できず（archlinux:latest と `-Syu`）、固定するなら rustup を入れるなど方式が変わる。新しい rustc の非互換で build が落ちる余地は残る。

## Finding: 公開ミラーの CI も dtolnay@stable で、次の公開で同じ失敗が出る

- **Claim**: 公開 libsekka の `rust` ジョブは `libsekka/.github/workflows/ci.yml:15-21` で dtolnay/rust-toolchain@stable と `cargo clippy --all-targets -- -D warnings` を走らせる（`capi` ジョブも @stable）。M008 の ef5ec33 は未公開なので公開側はまだ緑（最後は 0.7.1、success）。修正せずに 0.7.2 を公開すれば、公開 libsekka の CI も同じ1件で落ちる。
- **Source**: `libsekka/.github/workflows/ci.yml`、`gh run list -R YuSabo90002/libsekka`、`git log mirror/libsekka..HEAD -- libsekka`
- **Confidence**: high
- **Why it matters here**: ルートの CI だけを固定しても、公開 libsekka の CI は最新 stable のまま。公開側の YAML も libsekka/ サブツリー内のファイルなので、同じ milestone で変えれば次のミラーで出る。

## Finding: 公開 fcitx5-sekka の CI は libsekka の v0.7.2 タグに依存する

- **Claim**: `fcitx5-sekka/.github/workflows/ci.yml:25-34` は `bin/sekka_version.sh` で `fcitx5-sekka/CMakeLists.txt:28` の `GITHUB_ACTION_BUILD_SEKKA_VERSION=0.7.2` を読み、公開 libsekka の `v0.7.2` を checkout する。公開 libsekka のタグは現在 v0.7.1 まで。
- **Source**: 上記の各行、`gh api repos/YuSabo90002/libsekka/tags`、`PUBLISHING.md` の「公開の順序とタグ」
- **Confidence**: high
- **Why it matters here**: 0.7.2 の公開は libsekka（タグ v0.7.2）→ fcitx5-sekka の順でないと、公開 fcitx5-sekka の CI が checkout で落ちる。PUBLISHING.md にこの順序が書かれている。

## Finding: 未公開のサブツリーコミットは M007・M008 の3本

- **Claim**: `mirror/libsekka..HEAD` と `mirror/fcitx5-sekka..HEAD` のどちらにも 0c05aea（M007 T001）・4e799ac（M008 T002、版 0.7.2）・ef5ec33（M008 T001）の3本がある。M009 の clippy 修正はこれに4本目として加わる。メッセージは日本語なので `tools/mirror.sh --messages` で英語を渡す必要がある。
- **Source**: `git log --oneline mirror/<name>..HEAD -- <name>`、`PUBLISHING.md`
- **Confidence**: high
- **Why it matters here**: 0.7.2 の公開を M009 に入れるなら、4本分の英語メッセージと push・タグ付けが作業に入る。

## Finding: master の CI が現在赤

- **Claim**: 893f742（PR #8 のマージ）の push 時の CI（46146327422）も `libsekka (Rust)` の Clippy で失敗している。`fcitx5-sekka (C++)` は needs: libsekka のため実行されない。
- **Source**: `gh run view 46146327422`
- **Confidence**: high
- **Why it matters here**: M009 の PR がこれを直すまで、ルート CI の fcitx5-sekka ジョブ（GoogleTest）は master で走らない。

## Apparent intent

- toolchain の版を手元と CI で一致させ、「手元で通れば CI で通る」状態にしたい — ユーザーの裁定（CI の Rust toolchain を手元に合わせて固定する）と、M008 の失敗の原因が版の差であることに基づく（推測）
- M009 は小さな修正と固定、それに続く 0.7.2 の公開で閉じる milestone — 版文字列が既に 0.7.2 で未公開であることに基づく（推測）

## Open questions for define

- 固定の向き: CI を手元の nightly-2026-03-14 に合わせるか、手元（flake.nix）を stable の特定版（例: 1.100.x）に移して CI も同じ版にするか。手元は現在 nightly で、CI は stable。
- 固定の方式: dtolnay/rust-toolchain の `toolchain:` 入力（または `@1.xx`）で YAML に直書きするか、`rust-toolchain.toml` を1つ置いて CI（rustup）と flake（fenix `fromToolchainFile`）が同じファイルを読むか。置く場所（ルートか libsekka/ か）で公開ミラーに出るかが変わる。
- 公開ミラーの CI（`libsekka/.github/workflows/ci.yml` の rust・capi ジョブ）も同じ版に固定するか。
- Arch コンテナ（ルートの fcitx5-sekka・e2e、公開 fcitx5-sekka）の pacman の rust はローリングのままでよいか。clippy は走らないが、版は手元・dtolnay と一致しない。
- `clippy.toml` の `msrv = "1.70.0"` と、Cargo.toml に `rust-version` が無いことはそのままでよいか（固定する版との関係）。
- 0.7.2 の公開（libsekka → タグ v0.7.2 → fcitx5-sekka の順、未公開4本の英語メッセージ）を M009 の範囲に入れるか、M009 の出荷後に別に行うか。
- 回帰テストの形: 憲章はバグ修正に回帰テストを求める。今回は lint の修正で挙動は変わらない。CI の固定（同じ版の clippy を通すこと）自体を回帰の防止とみなすか。

## Blocked areas

- CI の clippy 1.100.1 そのものでは試していない — 手元で入手できたのは rust:latest の 1.100.0。CI ログは 1.100.1 でも同じ1件だけを報告している。
- 固定後の CI の挙動（dtolnay の `toolchain:` 入力の版指定の結果など）は実行していない — push・PR を作れないため。
