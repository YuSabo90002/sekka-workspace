# 公開リポジトリへのミラー手順

このリポジトリ（`sekka-workspace`）が開発の canonical である。公開しているのは
4つのサブディレクトリだけで、どれも**ミラー**であり、直接コミットしない（モノレポ自体も
2026-12-12 から public だが、公開の単位はこのミラーである）。公開履歴のメッセージは、2026-12-14 から
モノレポの日本語のメッセージをそのまま使う（それより前の公開履歴は英語）。

| サブツリー | 公開リポジトリ | 可視性 |
|---|---|---|
| `libsekka/` | `YuSabo90002/libsekka` | public |
| `fcitx5-sekka/` | `YuSabo90002/fcitx5-sekka` | public |
| `windows-sekka/` | `YuSabo90002/windows-sekka` | public |
| `ibus-sekka/` | `YuSabo90002/ibus-sekka` | public |
| `e2e/`、`.project/`、`.planning/`、`flake.nix` | 公開しない | — |

## なぜミラーなのか

開発の流れ（GSD Path）は、パイプラインの状態と成果物を `.project/` に置き、コードと一緒に
モノレポへコミットする（plan・build の区切りや ship は `.project/` だけのコミットを作る）。
`.project/` を公開から外すには、モノレポを canonical に保ち、公開サブツリーだけをミラーする
必要がある。`.project/` は公開ミラーに出ない。移行前の GSD Core の `.planning/` も、凍結した
履歴としてモノレポにだけ残し、公開しない。公開履歴は日本語のコミットを持ち込まないよう、
英語の initial commit（squash）から始めている。

## 初回公開（済み）

`git commit-tree HEAD:<prefix>` で親なしの英語 initial commit を作り、それを公開リポジトリの
ルートにした。ローカルブランチ `pub/libsekka`、`pub/fcitx5-sekka` は公開リポジトリの現在の
先頭を指す（2回目以降の公開で進む）。ルート commit はその履歴の親の無い commit として確かめる。

windows-sekka も 2026-12-12 に下の「windows-sekka の初回公開」の手順で公開した（M028）。モノレポの
`8b9b231` の `git commit-tree HEAD:windows-sekka` で作った英語の initial commit
（`Initial commit: windows-sekka 0.1.0`、`cb94d8e`）を公開リポジトリ `YuSabo90002/windows-sekka` の
`master` のルートにし、タグ `v0.1.0` を同じ commit に付けた。ローカルブランチ `pub/windows-sekka` は
公開リポジトリの現在の先頭を指し、タグ `mirror/windows-sekka` はモノレポ側の公開した commit を指す。

ibus-sekka も 2026-12-23 に下の「ibus-sekka の初回公開」の手順で公開した（M032）。モノレポの
`08c1da4` の `git commit-tree HEAD:ibus-sekka` で作った親なしの commit
（`初回の公開: ibus-sekka 0.1.0`、`0fc52ef`）を公開リポジトリ `YuSabo90002/ibus-sekka` の
`master` のルートにし、タグ `v0.1.0` を同じ commit に付けた。ローカルブランチ `pub/ibus-sekka` は
公開リポジトリの現在の先頭を指し、タグ `mirror/ibus-sekka` はモノレポ側の公開した commit を指す。

```sh
git rev-list --max-parents=0 pub/libsekka   # 公開リポジトリのルート commit
git rev-parse pub/libsekka                  # 公開リポジトリの現在の先頭
git rev-parse mirror/libsekka               # 現在の先頭に対応するモノレポ側の commit（タグ）

git rev-list --max-parents=0 pub/windows-sekka   # 公開 windows-sekka のルート commit（cb94d8e）
git rev-parse pub/windows-sekka                  # 公開 windows-sekka の現在の先頭
git rev-parse mirror/windows-sekka               # 現在の先頭に対応するモノレポ側の commit（タグ。初回は 8b9b231）

git rev-list --max-parents=0 pub/ibus-sekka   # 公開 ibus-sekka のルート commit（0fc52ef）
git rev-parse pub/ibus-sekka                  # 公開 ibus-sekka の現在の先頭
git rev-parse mirror/ibus-sekka               # 現在の先頭に対応するモノレポ側の commit（タグ。初回は 08c1da4）
```

## windows-sekka の初回公開

windows-sekka は libsekka・fcitx5-sekka と同じ形のミラーとして出す（M028）。公開の履歴に
モノレポの日本語のメッセージや `windows-sekka/` の外のファイル（`.project/`・`tools/`・ルートの
`.cargo/config.toml` など）を出さないよう、木はサブツリーだけ（`HEAD:windows-sekka`）の親なしの
commit に英語のメッセージを付けて始める。`git subtree split --onto` は使わない（下の「公開の順序と
タグ」の注意のとおり、日本語のコミットがまるごと出る）。

公開側の CI（`ci.yml`）と release（`release.yml`）は公開 libsekka のタグ（4つの `Cargo.toml` の
`tag = "v<版>"`）でビルドするので、そのタグの公開 libsekka を先に出しておく。secret は要らない
（release は `GITHUB_TOKEN` で Release を作る）。

1. 作者が GitHub に空の public リポジトリ `YuSabo90002/windows-sekka` を作る。README・LICENSE・
   .gitignore を足さない（足すと最初の push が既存の履歴とぶつかる）。
2. モノレポの根で公開リモートを足す。fetch するときは `--no-tags` を付ける。

   ```sh
   git remote add windows-sekka-public https://github.com/YuSabo90002/windows-sekka.git
   ```

3. `git commit-tree HEAD:windows-sekka` で親なしの英語の initial commit を作る。メッセージは
   `-m` か `-F <ファイル>` で英語で渡す（モノレポのコミットのメッセージを流用しない）。

   ```sh
   root=$(git commit-tree HEAD:windows-sekka -m "Initial commit: windows-sekka <版>")
   git log --format='%h %an %aI %s' "$root"    # 英語のメッセージ、親なしを確かめる
   git ls-tree --name-only "$root"             # windows-sekka/ の中身だけ（.project/ などが無い）
   ```

4. その commit を `pub/windows-sekka` にする。

   ```sh
   git branch pub/windows-sekka "$root"
   ```

5. 公開リポジトリの `master` に押す。

   ```sh
   git push windows-sekka-public pub/windows-sekka:refs/heads/master
   ```

6. 公開した位置をモノレポのタグ `mirror/windows-sekka` に記録する（`tools/mirror.sh` が次回の
   差分の起点に使う）。

   ```sh
   git tag mirror/windows-sekka HEAD
   ```

7. 公開側の `CI` の workflow が `master` の push で緑になるのを待つ
   （例: `gh run list --repo YuSabo90002/windows-sekka --branch master`）。
8. 緑になったら版のタグを押す。`<版>` は `windows-sekka/Cargo.toml` の `[workspace.package]` の
   `version`。タグの push で `Release` の workflow が動き、Release を作る。

   ```sh
   git push windows-sekka-public pub/windows-sekka:refs/tags/v<版>
   ```

**ローカルタグとの名前の重なり**: モノレポにはローカルタグ `v0.1.0` など古い版のタグがあり、
windows-sekka の版（例 `0.1.0`）と名前が重なる。windows-sekka のタグはローカルに作らず、必ず
refspec `pub/windows-sekka:refs/tags/v<版>` で直接押す。`git push windows-sekka-public v<版>` や
`--tags` は使わない（モノレポの古い `v0.1.0` が公開リポジトリに出る）。

**ガードと `mirror/*` タグ**: `tools/mirror.sh --push` と上の 6 は、モノレポの HEAD を
`mirror/<name>` にする。HEAD が出荷していない milestone のコミット（`.project/STATE.md` が
shipped でない）だと、GSD Path の pre-push のガードは origin への `mirror/<name>` の push を止める
（タグは許可された ref に入らない）。公開リモートへの push は、公開のコミットが STATE を持たないので
ガードに止められない。milestone の途中で bound branch から出したとき（M028 の windows-sekka の
初回公開）は、origin へタグを押さず、PR を `master` に取り込んだ後に `master` で
`tools/mirror.sh windows-sekka --push` を打ち直してから
`git push -f origin mirror/windows-sekka` する（再生するものが無ければ `nothing new to replay` と
出て、`mirror/windows-sekka` が `master` の HEAD に進む）。

## ibus-sekka の初回公開

ibus-sekka（IBus 版のエンジン）は windows-sekka と同じ形のミラーとして出す（M032）。公開の履歴に
`ibus-sekka/` の外のファイル（`.project/`・`tools/`・ルートの `.cargo/config.toml`・`nix/` など）を
出さないよう、木はサブツリーだけ（`HEAD:ibus-sekka`）の親なしの commit から始める。
`git subtree split --onto` は使わない（下の「公開の順序とタグ」の注意のとおり、モノレポの履歴が
まるごと出る）。初回の commit のメッセージは、2026-12-14 からの方針どおり日本語でよい。

公開側の CI（`ci.yml`）・release（`release.yml`）・nix（`nix.yml`）は公開 libsekka のタグ
（`ibus-sekka/Cargo.toml` の `tag = "v<版>"` と `ibus-sekka/flake.nix` の入力 `libsekka` のタグ、
M032 では `v0.19.1`）でビルドするので、そのタグの公開 libsekka を先に出しておく。

以下の 1〜8 は作者が手で行う（GSD Path の milestone の中の agent は行わない）。

1. 作者が GitHub に空の public リポジトリ `YuSabo90002/ibus-sekka` を作る。README・LICENSE・
   .gitignore を足さない（足すと最初の push が既存の履歴とぶつかる）。
2. Cachix の `sekka` へ push できる auth token を、公開リポジトリの Actions の secret
   `CACHIX_AUTH_TOKEN` に登録する。token は標準入力で渡し、値をリポジトリ・コミット・ログに
   書かない。secret が無くても `nix.yml` は失敗せず、Cachix へ push しないだけになる。

   ```sh
   gh secret set CACHIX_AUTH_TOKEN --repo YuSabo90002/ibus-sekka
   ```

3. モノレポの根で公開リモートを足す。fetch するときは `--no-tags` を付ける。

   ```sh
   git remote add ibus-sekka-public https://github.com/YuSabo90002/ibus-sekka.git
   git fetch --no-tags ibus-sekka-public
   ```

4. `git commit-tree HEAD:ibus-sekka` で親なしの初回の commit を作り、木が `ibus-sekka/` の中身
   だけであることを確かめる。

   ```sh
   root=$(git commit-tree HEAD:ibus-sekka -m "初回の公開: ibus-sekka <版>")
   git log --format='%h %an %aI %s' "$root"    # 親なしを確かめる
   git ls-tree --name-only "$root"             # ibus-sekka/ の中身だけ（.project/・tools/・nix/ などが無い）
   ```

5. その commit を `pub/ibus-sekka` にし、公開リポジトリの `master` に押す。

   ```sh
   git branch pub/ibus-sekka "$root"
   git push ibus-sekka-public pub/ibus-sekka:refs/heads/master
   ```

6. 公開した位置をモノレポのタグ `mirror/ibus-sekka` に記録する（`tools/mirror.sh` が次回の
   差分の起点に使う）。

   ```sh
   git tag mirror/ibus-sekka HEAD
   ```

7. 公開側の `CI` と `Nix` の workflow が `master` の push で緑になるのを待つ
   （例: `gh run list --repo YuSabo90002/ibus-sekka --branch master`）。
8. 緑になったら版のタグを押す。`<版>` は `ibus-sekka/Cargo.toml` の `[package]` の `version`
   （`ibus-sekka/data/sekka.xml.in` の `<version>` と同じ、初版は `0.1.0`）。タグの push で
   `Release` の workflow が動き、Release `ibus-sekka v<版>` を作る。

   ```sh
   git push ibus-sekka-public pub/ibus-sekka:refs/tags/v<版>
   ```

**ローカルタグとの名前の重なり**: モノレポにはローカルタグ `v0.1.0` など古い版のタグがあり、
ibus-sekka の版（初版 `0.1.0`）と名前が重なる。ibus-sekka のタグはローカルに作らず、必ず
refspec `pub/ibus-sekka:refs/tags/v<版>` で直接押す。`git push ibus-sekka-public v<版>` や
`--tags` は使わない（モノレポの古い `v0.1.0` が公開リポジトリに出る）。

**ガードと `mirror/*` タグ**: windows-sekka の初回公開と同じく、bound branch（`gsd-path/M032`）から
出したときは origin へ `mirror/ibus-sekka`（と、同じ milestone で出した `mirror/libsekka`）を押さない。
PR を `master` に取り込んだ後に `master` で `tools/mirror.sh ibus-sekka --push` を打ち直してから
`git push -f origin mirror/ibus-sekka` する（再生するものが無ければ `nothing new to replay` と
出て、`mirror/ibus-sekka` が `master` の HEAD に進む）。

## PR の取り込み（merge）

公開は `master` に取り込んだ後に行う。GSD Path の ship は `gsd-path/M###` から `master` への
PR を作り（またはすでにある PR を使い）、人が merge するまで待つ。merge は次の順で手で行う。

1. PR の checks の完了を待つ。`gh pr checks <PR> --watch` などで、すべての checks が終わり、
   すべて成功したことを確かめてから merge する。
2. checks がまだ1つも出ていない（CI の実行がまだ作られていない）ときも待つ。checks が無いことを
   通過とみなさない。PR #18 は CI の実行が作られる約9分前、この状態で merge された。
   checks が出てから 1. に戻る。
3. 取り込みは merge commit か rebase merge で行う（GSD Path の pull-request モードの条件）。
   squash merge はしない。

例外は、PR に文書化されたメンテナの明示的な承認があるときだけである（憲章「開発ワークフロー」）。
`master` にはブランチ保護も rulesets も設定していない（モノレポは 2026-12-12 まで private で、
どちらも使えなかった）ので、必須チェックで強制していない。この手順を守ることだけが CI を通してから merge する仕組みである。

## 2回目以降

`tools/mirror.sh <name> [--messages <dir>] [--push]`（引数の順は問わない）を使う。
`<name>` は `libsekka`・`fcitx5-sekka`・`windows-sekka`・`ibus-sekka` のどれか（公開リモートはそれぞれ
`libsekka-public`・`fcitx5-sekka-public`・`windows-sekka-public`・`ibus-sekka-public`）。windows-sekka も
`tools/mirror.sh windows-sekka --push`、ibus-sekka も `tools/mirror.sh ibus-sekka --push` で出す。

スクリプトは `mirror/<name>..HEAD` のうち当該サブツリーを触ったコミットを1本ずつ
`pub/<name>` の上に再生する。author 名・メール・author date は元のコミットのまま写す。

### メッセージ: モノレポのメッセージをそのまま出す

2026-12-14 から、公開履歴にはモノレポのコミットメッセージ（日本語、末尾の `Co-Authored-By` などの
行も含む）をそのまま出す。それより前の公開履歴は英語のメッセージで出していて、書き換えない。

- メッセージを差し替えたいコミット（ほかのサブツリーのことしか書いていないなど）だけ、
  `--messages <dir>` の `<dir>/<モノレポのコミットの完全な SHA>.txt` に差し替えのメッセージを書く。
  そのファイルがあるコミットは、その内容をメッセージにして再生する。
- ファイルが無いコミットは元のメッセージで再生する。
- ファイルが空（空白だけ）なら、1本目を再生する前に該当するコミットの SHA をすべて表示して
  0 以外で終わる。`pub/<name>` もタグも変わらない。

手順:

```sh
# 1. 再生されるコミットを確かめる
git log --format='%H %s' --reverse mirror/libsekka..HEAD -- libsekka

# 2. --push なしで pub/libsekka へ載せる
./tools/mirror.sh libsekka

# 3. 公開される履歴を確かめる
git log --format='%h %an %aI %s' pub/libsekka

# 4. push して mirror/libsekka を進める
./tools/mirror.sh libsekka --push
```

差し替えるときは、2・4 に `--messages /tmp/sekka-msgs` を足し、そのディレクトリに SHA ごとの
ファイルを置く（ディレクトリはリポジトリの外でよい）。

`--push` なしの実行は何度くり返してもよい。2回目以降は `pub/<name>` の tree と一致する
ところから再開するので、同じコミットを重ねて積まない（再生するものが無ければ
`nothing new to replay` と出る）。`--push` を付けたときだけ公開リポジトリへ push し、
`mirror/<name>` タグを進める。

### 版の運用

libsekka と fcitx5-sekka と windows-sekka と ibus-sekka は、それぞれ自分の版を持つ。番号をそろえる
必要は無い。

- fcitx5-sekka は libsekka に `fcitx5-sekka/CMakeLists.txt` の
  `# GITHUB_ACTION_BUILD_SEKKA_VERSION=<版>` で依存する。この版が CMake の
  `pkg_check_modules` の下限（`sekka>=<版>`）、`fcitx5-sekka/flake.nix` の入力 `libsekka` の
  タグ（`v<版>`）、.deb・.rpm の依存の下限になる。.deb・.rpm の依存の上限は SONAME が変わる
  次の版の手前で、`fcitx5-sekka/packaging/build-packages.sh` が `bin/sekka_version.sh --upper-bound`
  で計算する（メジャーが 0 なら次のマイナー版、1 以上なら次のメジャー版。`0.13.0` なら deb は
  `libsekka (>= 0.13.0)`・`libsekka (<< 0.14)`、rpm は `libsekka >= 0.13.0`・`libsekka < 0.14`）。
  範囲の外の libsekka との組み合わせは apt・dnf が入れない。
- libsekka のマイナー版を上げると SONAME が変わる（例 `libsekka.so.0.13` → `libsekka.so.0.14`）。
  そのときは fcitx5-sekka の依存（`GITHUB_ACTION_BUILD_SEKKA_VERSION`）も上げ、fcitx5-sekka も
  新しい版で出す（両方を出す）。
- パッチ版だけの上げ（例 `0.13.0` → `0.13.1`）では SONAME が変わらないので、libsekka だけを
  出してよい。.deb・.rpm の利用者は libsekka だけを入れ替えればよい。Nix の利用者に新しい
  libsekka が届くのは、fcitx5-sekka の依存を上げて出したとき（`flake.nix` のタグと `flake.lock`
  が新しい libsekka を指したとき）である。
- windows-sekka は libsekka に、4つの `Cargo.toml`（`config`・`server`・`settings`・`tip`）の git 依存のタグ（`sekka = { git = "https://github.com/YuSabo90002/libsekka", tag = "v<版>" }`）
  で依存する。モノレポではルートの `.cargo/config.toml` の `[patch]` がこの依存を手元の
  `libsekka/` に差し替えるので、公開する前にタグを上げてよい。ただし公開 libsekka にそのタグが
  無い間は公開 windows-sekka の CI が落ちるので、libsekka を先に出す。SONAME の規則は無い
  （libsekka を rlib でリンクする）。
- `windows-sekka/Cargo.lock` はモノレポの `sekka` の項（path の項）のまま1つだけ持つ。公開側の
  `ci.yml` と `release.yml` は、まず `cargo update --workspace` で workspace の crate（`sekka` の項は
  公開のタグに解き直される）だけを解き直し、ほかの依存は lock の版のまま `--locked` でビルドする。
  `cargo update -p sekka` はミラーの木では使えない。
- ibus-sekka は libsekka に、`ibus-sekka/Cargo.toml` の git 依存のタグ
  （`sekka = { git = "https://github.com/YuSabo90002/libsekka", tag = "v<版>" }`）と、
  `ibus-sekka/flake.nix` の入力 `libsekka` のタグ（`github:YuSabo90002/libsekka/v<版>`）で依存する。
  windows-sekka と同じく rlib でリンクするので SONAME の規則は無く、モノレポではルートの
  `.cargo/config.toml` の `[patch]` が手元の `libsekka/` に差し替える。公開 libsekka にそのタグが
  無い間は公開 ibus-sekka の CI が落ちるので、libsekka を先に出す。
- `ibus-sekka/Cargo.lock` はモノレポの `sekka` の項（path の項）のまま1つだけ持つ。公開側の
  `ci.yml` と `release.yml` は `cargo update --workspace` の後に `--locked` でビルドする
  （windows-sekka と同じ）。
- ibus-sekka の `--libsekka` だけは、その版の libsekka を公開した後に打つ。ルートの `flake.nix` が
  `ibus-sekka` の flake を入力に取るので、まだ無いタグを書くと、モノレポの dev shell とルート CI の Nix の
  ジョブが動かなくなる（ルート CI が ibus-sekka の flake を作るときの libsekka は、手元の `libsekka/`）。版上げの PR では自分の版だけを上げ、依存は fcitx5-sekka の `flake.lock` と同じ PR で上げる。
- `--libsekka` で ibus-sekka の依存を上げると `ibus-sekka/flake.lock` が消える。libsekka の公開の後に、
  fcitx5-sekka の「公開の順序とタグ」の手順 2 と同じ形で、普通のブランチで
  `nix flake lock ./ibus-sekka` と `(cd ibus-sekka && sh bin/check_libsekka_tag.sh)` で作り直し、
  ルートの `flake.lock` も `nix flake lock` で合わせ、PR で `master` に入れてから ibus-sekka を出す。

版上げは `tools/bump_version.py` で行う（モノレポの根で打つ。`tools/` は公開しない）。

```sh
# libsekka の版を上げる（Cargo.toml・Cargo.lock と windows-sekka/Cargo.lock・ibus-sekka/Cargo.lock の sekka の版。マイナー以上が変わるときは SONAME の箇所も）
python3 tools/bump_version.py libsekka 0.14.0
# fcitx5-sekka の自分の版と、依存する libsekka の版を上げる（どちらか片方だけでもよい）
python3 tools/bump_version.py fcitx5-sekka 0.14.0 --libsekka 0.14.0
# windows-sekka の自分の版と、依存する公開 libsekka のタグを上げる（どちらか片方だけでもよい）
python3 tools/bump_version.py windows-sekka 0.2.0 --libsekka 0.14.0
# ibus-sekka の自分の版を上げる
python3 tools/bump_version.py ibus-sekka 0.2.0
# ibus-sekka が依存する公開 libsekka のタグを上げる（その版の libsekka を公開した後に）
python3 tools/bump_version.py ibus-sekka --libsekka 0.14.0
```

- 書き換えた・消したファイルを1行に1つ出して終了コード 0 で終わる。版が `X.Y.Z` の形でない・
  今と同じかより古いときは、何も書き換えずに理由を出して 0 以外で終わる。コミット・push・
  タグはしないので、出力と差分を確かめてからコミットする。
- fcitx5-sekka の自分の版を指定すると、metainfo の `<releases>` の直後に新しい `<release>` 行を
  足す（日付は `--date YYYY-MM-DD`、無ければ今日）。
- `--libsekka` で依存を上げると `fcitx5-sekka/flake.lock` を消す。公開までモノレポに lock は
  無いが、モノレポの CI は fcitx5-sekka の flake を `--override-input libsekka ./libsekka` で
  ビルドするので困らない。lock は下の手順 2 と 3 の間で作り直し、PR で `master` に入れる。
- windows-sekka の自分の版を指定すると、`windows-sekka/Cargo.toml` の `[workspace.package]` の
  `version` と、`windows-sekka/Cargo.lock` の workspace の crate の版を書き換える。`--libsekka` は
  4つの `Cargo.toml` の `tag = "v<版>"` を書き換える（4つのタグがそろっていなければ止まる）。
- ibus-sekka の自分の版を指定すると、`ibus-sekka/Cargo.toml` の `[package]` の `version`・
  `ibus-sekka/data/sekka.xml.in` の `<version>`・`ibus-sekka/Cargo.lock` の `ibus-sekka` の版を
  書き換える。`--libsekka` は `ibus-sekka/Cargo.toml` の `tag = "v<版>"` と `ibus-sekka/flake.nix` の
  入力 `libsekka` のタグを書き換え、`ibus-sekka/flake.lock` を消す。
- 版上げは機能の milestone の最後の task で行う。版上げだけの milestone は作らない。

### 変更点（リリースのページに載せる）

利用者に見える変更は、各サブツリーの `CHANGELOG.md` に日本語で書く。

- 変更を入れる PR で、先頭の `## 未公開` の節に書き足す（節が無ければ作る）。libsekka の変更は、それを使う
  fcitx5-sekka・windows-sekka・ibus-sekka の `CHANGELOG.md` にも書く。打ち方が変わるものを先に書く。
- 版上げのときに `## 未公開` を `## v<版>` に書き換える。今の版の節が無いと、ルート CI の `tools/tests` が落ちる。
- `v<版>` のタグを付けると、`release.yml` が `.github/release-body.sh` で、その版の節を `.github/release-notes.md`
  （入れ方・ライセンスなど、どの版でも同じ文）の前に付けて Release の本文にする。節が無ければ、何も作らずに
  最初のジョブで止まる。

### 公開の順序とタグ

`fcitx5-sekka` の公開 CI は公開 `libsekka` の `v<版>` タグでビルドするので、libsekka を先に出す。

最初のリリースの前に、作者が手で次を済ませておく（GSD Path の milestone の中では行わない）。
公開側の `nix.yml` と `docs/install.md`（README から分けたインストールの文書）はこれを前提にしている。

- Cachix に公開キャッシュ `sekka`（<https://sekka.cachix.org>）を作る。`docs/install.md` は公開鍵の値を
  書かず、このページに出る鍵を写すよう案内している。
- キャッシュ `sekka` へ push できる auth token を Cachix で作り、公開2リポジトリ
  （`YuSabo90002/libsekka`・`YuSabo90002/fcitx5-sekka`）の Actions の secret
  `CACHIX_AUTH_TOKEN` に登録する（例: `gh secret set CACHIX_AUTH_TOKEN --repo YuSabo90002/libsekka`
  を打ち、token は標準入力で渡す）。token の値はリポジトリ・コミット・ログに書かない。
  secret が無くても `nix.yml` は失敗せず、Cachix へ push しないだけになる。
- 公開 ibus-sekka（`YuSabo90002/ibus-sekka`）にも同じ secret `CACHIX_AUTH_TOKEN` を登録する
  （「ibus-sekka の初回公開」の 2）。

1. libsekka を `--push` する。
2. 公開 libsekka に軽量タグ `v<版>` を付ける。モノレポのローカルタグと名前が重ならない
   よう、ローカルにタグを作らず refspec で直接押す
   （例: `git push libsekka-public pub/libsekka:refs/tags/v0.7.0`）。

   2 の後、3 の前に fcitx5-sekka の `flake.lock` を作る。`fcitx5-sekka/flake.nix` の入力
   `libsekka` は `github:YuSabo90002/libsekka/v<版>` で、その版の公開 libsekka に `flake.nix` が
   あってはじめて lock できる（`v0.11.0` には flake が無いので、最初の lock はこの手作業で作る）。

   1. 公開 libsekka の `v<版>` のタグで `nix.yml`（`nix build` と Cachix への push）と
      `release.yml`（GitHub Release）が通ったことを確かめる
      （例: `gh run list --repo YuSabo90002/libsekka --branch v<版>`）。
   2. モノレポの根で、最新の `master` から普通のブランチを切り、`fcitx5-sekka/flake.lock` を作り
      （版上げで `flake.nix` のタグが変わったときは作り直され、入力 `libsekka` が新しいタグを指す）、
      タグの一致を確かめてからそのブランチにコミットする。

      ```sh
      git fetch origin
      git switch -c build/flake-lock-v<版> origin/master
      nix flake lock ./fcitx5-sekka
      (cd fcitx5-sekka && sh bin/check_libsekka_tag.sh)
      git add fcitx5-sekka/flake.lock
      git commit -m "build: fcitx5-sekka の flake.lock を libsekka v<版> で作る"
      ```

      `bin/check_libsekka_tag.sh` は `flake.nix` のタグと `flake.lock` の
      `nodes.libsekka.original.ref` が `v` + `bin/sekka_version.sh` の版と一致すれば 0 で終わる。
   3. このコミットも公開される fcitx5-sekka の履歴に、そのままのメッセージで入る。
   4. このコミットを PR で `master` に入れる。`master` へ直接 push しない。ブランチを push して
      `gh pr create` で PR を出し、「PR の取り込み（merge）」の節のとおり `gh pr checks <PR> --watch`
      ですべての checks が成功したのを確かめてから、merge commit か rebase merge で取り込む
      （squash merge はしない）。

      ```sh
      git push -u origin build/flake-lock-v<版>
      gh pr create --base master --title "build: fcitx5-sekka の flake.lock を libsekka v<版> で作る" --body "公開の手順 2 と 3 の間の flake.lock"
      gh pr checks <PR> --watch
      ```

      merge したら `master` を origin の `master` に合わせ（`git switch master` の後
      `git pull --ff-only`）、その `master` で手順 3 に進む。rebase merge ではコミットの SHA が
      変わるので、`--messages` で差し替えるときのファイル名は `master` に入った後の SHA で用意する。

   lock を作り直すのは、fcitx5-sekka の依存（`GITHUB_ACTION_BUILD_SEKKA_VERSION`）を上げて
   出すときだけである。依存を上げていなければ `master` に lock が残っているので、この段は要らない。
   libsekka のパッチ版だけを出すとき（「版の運用」）は、この段も手順 3・4 も要らない。

3. fcitx5-sekka を `--push` する。
4. 公開 fcitx5-sekka に同じく `v<版>` を付ける
   （例: `git push fcitx5-sekka-public pub/fcitx5-sekka:refs/tags/v0.7.0`）。
5. モノレポの `mirror/*` タグを origin へ更新する
   （`git push -f origin mirror/libsekka mirror/fcitx5-sekka`）。

windows-sekka は libsekka の後に出す（libsekka → fcitx5-sekka → windows-sekka の順）。fcitx5-sekka
には依存しないので、fcitx5-sekka を出さないときは 3〜5 の fcitx5-sekka の分を飛ばしてよい。初回は
「windows-sekka の初回公開」の節で出し、2回目以降は次のとおり。

6. windows-sekka を `--push` する
   （`./tools/mirror.sh windows-sekka --push`）。
7. 公開 windows-sekka の `CI` が緑になったら `v<版>` を付ける。ローカルタグ（`v0.1.0` など）と
   名前が重なるので、必ず refspec で直接押す
   （例: `git push windows-sekka-public pub/windows-sekka:refs/tags/v0.1.0`。
   `git push windows-sekka-public v<版>` や `--tags` は使わない）。
8. モノレポの `mirror/windows-sekka` タグを origin へ更新する
   （`git push -f origin mirror/windows-sekka`）。

ibus-sekka も libsekka の後に出す（fcitx5-sekka・windows-sekka には依存しない）。初回は
「ibus-sekka の初回公開」の節で出し、2回目以降は次のとおり。

9. ibus-sekka を `--push` する
   （`./tools/mirror.sh ibus-sekka --push`）。
10. 公開 ibus-sekka の `CI` が緑になったら `v<版>` を付ける。ローカルタグ（`v0.1.0` など）と
    名前が重なるので、必ず refspec で直接押す
    （例: `git push ibus-sekka-public pub/ibus-sekka:refs/tags/v0.2.0`。
    `git push ibus-sekka-public v<版>` や `--tags` は使わない）。
11. モノレポの `mirror/ibus-sekka` タグを origin へ更新する
    （`git push -f origin mirror/ibus-sekka`）。

`v*` のタグの push（2 と 4）で、そのリポジトリの公開 CI が動く。

- `nix.yml` がタグのツリーを `nix build` し、結果を Cachix の `sekka` へ push する
  （`master` への push でも動く）。
- `release.yml` がタグの版を `Cargo.toml`（libsekka）・`CMakeLists.txt`（fcitx5-sekka、
  `bin/check_libsekka_tag.sh` も）と照らし、一致すれば Ubuntu 26.04・Fedora 44・Fedora 45 の
  コンテナでパッケージを作り、そのタグの GitHub Release を作って .deb・.rpm と `SHA256SUMS` を
  添付する。本文は `CHANGELOG.md` のその版の節と `.github/release-notes.md`。Release を手で作らない。
- 同じタグで workflow を再実行しても、既存の Release を更新し同じ名前の添付を置き換えるだけで、
  Release も添付も重複しない。
- 再実行はタグの付いた同じコミットの workflow で走るので、workflow や版の誤りは同じタグの
  再実行では直らない。直したコミットを公開し、新しい版のタグを付ける（公開したタグを付け替えない）。

windows-sekka の公開側の workflow は、公開リポジトリの根の `.github/workflows/` にある2つ
（モノレポでは `windows-sekka/.github/workflows/`）で、どちらも Windows（`windows-latest`）の
ビルドは `cargo update --workspace` の後に `--locked` で行う。

- `ci.yml`（`name: CI`）は `master` の push・`v*` タグの push・`master` への pull_request で動き、
  fmt・clippy・ビルド（x64 と x86 の TIP）・テストを通す。
- `release.yml`（`name: Release`）は `v*` タグの push だけで動く。タグの版を `Cargo.toml` の
  `[workspace.package]` の `version` と照らし（check-version）、一致すれば Linux でマスター辞書を
  作り、Windows で setup.exe を作り、Release `windows-sekka v<版>` を作って
  `sekka-<版>-setup.exe` と `SHA256SUMS`（`sha256sum` の出力の形）の2つを添付する。本文は
  `CHANGELOG.md` のその版の節と `.github/release-notes.md`。Release を手で作らない。
- 同じタグで再実行しても、既存の Release を更新し同じ名前の添付を置き換えるだけで、重複しない。
  ページは `https://github.com/YuSabo90002/windows-sekka/releases/tag/v<版>`。

ibus-sekka の公開側の workflow は、公開リポジトリの根の `.github/workflows/` にある3つ
（モノレポでは `ibus-sekka/.github/workflows/`）である。Rust のビルドは
`cargo update --workspace` の後に `--locked` で行う。

- `ci.yml`（`name: CI`）は `master` の push・`v*` タグの push・`master` への pull_request で動き、
  fmt・clippy・ビルド・テストを通す。
- `release.yml`（`name: Release`）は `v*` タグの push だけで動く。`check-version` でタグの版を
  `Cargo.toml` の `[package]` の `version` と `data/sekka.xml.in` の `<version>` と照らし、一致すれば
  `packages`（Ubuntu 26.04・Fedora 44・Fedora 45 のコンテナで deb・rpm を作る）→ `install-check`
  （新しいコンテナで入れて確かめる）→ `release` の順に進み、Release `ibus-sekka v<版>` を作って
  `ibus-sekka_<版>-1.ubuntu26.04_amd64.deb`・`ibus-sekka-<版>-1.fc44.x86_64.rpm`・
  `ibus-sekka-<版>-1.fc45.x86_64.rpm`・`SHA256SUMS` の4つを添付する。本文は
  `CHANGELOG.md` のその版の節と `.github/release-notes.md`。Release を手で作らない。
- `nix.yml`（`name: Nix`）は `master` の push・`v*` タグの push・pull_request で動き、公開 flake の
  `packages.default` を `nix build` して Cachix の `sekka` へ push する（PR では push しない、secret
  `CACHIX_AUTH_TOKEN`）。
- 同じタグで再実行しても、既存の Release を更新し同じ名前の添付を置き換えるだけで、重複しない。
  ページは `https://github.com/YuSabo90002/ibus-sekka/releases/tag/v<版>`。

公開リモート（`libsekka-public`・`fcitx5-sekka-public`）を fetch するときは `--no-tags` を付ける（既定のタグの自動追従が、取り込んだ公開コミットを指す版タグ（例: `v0.7.0`）をローカルに作り直すため）。
`windows-sekka-public` も同じく `--no-tags` で fetch する（例: `git fetch --no-tags windows-sekka-public`）。
`ibus-sekka-public` も同じく `--no-tags` で fetch する（例: `git fetch --no-tags ibus-sekka-public`）。

**`git subtree split --onto` は使えない。** `--onto` を付けてもフィルタ済みの履歴全体を
作り直し、既存の英語 initial commit を無視するため、公開リポジトリにモノレポの日本語コミットが
まるごと現れる（2026-09-26 に実測）。だから commit 単位の再生を自前で行っている。

`mirror/<name>` タグは「モノレポのどこまでを公開したか」の記録で、次回の差分確認
（`git log mirror/libsekka..HEAD -- libsekka`）にも使う。

## 注意

- 公開リポジトリへ直接コミットしない。外部からの PR は cherry-pick でモノレポへ取り込み、
  そのうえで押し直す。
- 公開に出るメッセージは、2026-12-14 からモノレポのメッセージ（日本語）をそのまま使う。
  差し替えたいコミットだけ `--messages` で渡す。
- `fcitx5-sekka` の CI は `YuSabo90002/libsekka` の `v<version>` タグを参照する。
  `fcitx5-sekka/CMakeLists.txt` の `# GITHUB_ACTION_BUILD_SEKKA_VERSION=` を更新したら、
  libsekka 側に同じバージョンのタグがあることを確認する。
- 版上げで `GITHUB_ACTION_BUILD_SEKKA_VERSION` を上げるときは、`fcitx5-sekka/flake.nix` の
  入力 `libsekka` のタグ（`github:YuSabo90002/libsekka/v<版>`）も同じ版に上げる。一致しないと
  `fcitx5-sekka/bin/check_libsekka_tag.sh` が落ち、公開側の `nix.yml`・`release.yml` が止まる。
  `flake.lock` は「公開の順序とタグ」の 2 と 3 の間で作り直す。
  `python3 tools/bump_version.py fcitx5-sekka --libsekka <版>` は両方を同じ版に書き換え、lock を消す。
- fcitx org への寄贈が決まったら `fcitx5-sekka` を canonical に昇格し、モノレポからその
  subtree を落とす（前例: `fcitx/fcitx5-cskk` は naokiri の個人リポジトリから transfer された）。
