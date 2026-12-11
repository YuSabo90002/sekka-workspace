# 公開リポジトリへのミラー手順

このリポジトリ（`sekka-workspace`、private）が開発の canonical である。公開しているのは
2つのサブディレクトリだけで、どちらも**ミラー**であり、直接コミットしない。

| サブツリー | 公開リポジトリ | 可視性 |
|---|---|---|
| `libsekka/` | `YuSabo90002/libsekka` | public |
| `fcitx5-sekka/` | `YuSabo90002/fcitx5-sekka` | public |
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

```sh
git rev-list --max-parents=0 pub/libsekka   # 公開リポジトリのルート commit
git rev-parse pub/libsekka                  # 公開リポジトリの現在の先頭
git rev-parse mirror/libsekka               # 現在の先頭に対応するモノレポ側の commit（タグ）
```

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
`master` は保護されておらず、private のままでは rulesets も使えないので、必須チェックで
強制できない。この手順を守ることだけが CI を通してから merge する仕組みである。

## 2回目以降

`tools/mirror.sh <name> [--messages <dir>] [--push]`（引数の順は問わない）を使う。

スクリプトは `mirror/<name>..HEAD` のうち当該サブツリーを触ったコミットを1本ずつ
`pub/<name>` の上に再生する。author 名・メール・author date は元のコミットのまま写す。

### メッセージ: モノレポは日本語、公開は英語

モノレポのコミットメッセージは日本語（GSD Path の `T###: …` など）で、公開履歴には英語の
メッセージを出す。公開用の英語メッセージは `--messages <dir>` で渡す。

- `<dir>/<モノレポのコミットの完全な SHA>.txt` があるコミットは、そのファイルの内容を
  メッセージにして再生する（仮名を引用した英語メッセージでもよい）。
- ファイルが無いコミットは元のメッセージで再生する。ただし元のメッセージ（件名か本文）に
  ASCII 以外の文字が1つでもあれば、またはファイルが空（空白だけ）なら、1本目を再生する前に
  該当するコミットの SHA をすべて表示して 0 以外で終わる。`pub/<name>` もタグも変わらない。

手順:

```sh
# 1. 再生されるコミットを確かめる
git log --format='%H %s' --reverse mirror/libsekka..HEAD -- libsekka

# 2. SHA ごとに英語メッセージを書く（ディレクトリはリポジトリの外でよい）
mkdir -p /tmp/sekka-msgs
$EDITOR /tmp/sekka-msgs/<完全な SHA>.txt

# 3. --push なしで pub/libsekka へ載せ、公開される履歴を確かめる
./tools/mirror.sh libsekka --messages /tmp/sekka-msgs
git log --format='%h %an %aI %s' pub/libsekka

# 4. push して mirror/libsekka を進める
./tools/mirror.sh libsekka --messages /tmp/sekka-msgs --push
```

`--push` なしの実行は何度くり返してもよい。2回目以降は `pub/<name>` の tree と一致する
ところから再開するので、同じコミットを重ねて積まない（再生するものが無ければ
`nothing new to replay` と出る）。`--push` を付けたときだけ公開リポジトリへ push し、
`mirror/<name>` タグを進める。

### 版の運用

libsekka と fcitx5-sekka（将来の Windows 版も）は、それぞれ自分の版を持つ。番号をそろえる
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

版上げは `tools/bump_version.py` で行う（モノレポの根で打つ。`tools/` は公開しない）。

```sh
# libsekka の版を上げる（Cargo.toml・Cargo.lock と windows-sekka/Cargo.lock の sekka の版。マイナー以上が変わるときは SONAME の箇所も）
python3 tools/bump_version.py libsekka 0.14.0
# fcitx5-sekka の自分の版と、依存する libsekka の版を上げる（どちらか片方だけでもよい）
python3 tools/bump_version.py fcitx5-sekka 0.14.0 --libsekka 0.14.0
```

- 書き換えた・消したファイルを1行に1つ出して終了コード 0 で終わる。版が `X.Y.Z` の形でない・
  今と同じかより古いときは、何も書き換えずに理由を出して 0 以外で終わる。コミット・push・
  タグはしないので、出力と差分を確かめてからコミットする。
- fcitx5-sekka の自分の版を指定すると、metainfo の `<releases>` の直後に新しい `<release>` 行を
  足す（日付は `--date YYYY-MM-DD`、無ければ今日）。
- `--libsekka` で依存を上げると `fcitx5-sekka/flake.lock` を消す。公開までモノレポに lock は
  無いが、モノレポの CI は fcitx5-sekka の flake を `--override-input libsekka ./libsekka` で
  ビルドするので困らない。lock は下の手順 2 と 3 の間で作り直し、PR で `master` に入れる。
- 版上げは機能の milestone の最後の task で行う。版上げだけの milestone は作らない。

### 公開の順序とタグ

`fcitx5-sekka` の公開 CI は公開 `libsekka` の `v<版>` タグでビルドするので、libsekka を先に出す。

最初のリリースの前に、作者が手で次を済ませておく（GSD Path の milestone の中では行わない）。
公開側の `nix.yml` と README はこれを前提にしている。

- Cachix に公開キャッシュ `sekka`（<https://sekka.cachix.org>）を作る。README は公開鍵の値を
  書かず、このページに出る鍵を写すよう案内している。
- キャッシュ `sekka` へ push できる auth token を Cachix で作り、公開2リポジトリ
  （`YuSabo90002/libsekka`・`YuSabo90002/fcitx5-sekka`）の Actions の secret
  `CACHIX_AUTH_TOKEN` に登録する（例: `gh secret set CACHIX_AUTH_TOKEN --repo YuSabo90002/libsekka`
  を打ち、token は標準入力で渡す）。token の値はリポジトリ・コミット・ログに書かない。
  secret が無くても `nix.yml` は失敗せず、Cachix へ push しないだけになる。

1. libsekka を `--messages` 付きで `--push` する。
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
   3. このコミットも公開される fcitx5-sekka の履歴に入るので、3 の `--messages` にその英語の
      メッセージを用意する。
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
      変わるので、`--messages` のファイル名は `master` に入った後の SHA で用意する。

   lock を作り直すのは、fcitx5-sekka の依存（`GITHUB_ACTION_BUILD_SEKKA_VERSION`）を上げて
   出すときだけである。依存を上げていなければ `master` に lock が残っているので、この段は要らない。
   libsekka のパッチ版だけを出すとき（「版の運用」）は、この段も手順 3・4 も要らない。

3. fcitx5-sekka を `--messages` 付きで `--push` する。
4. 公開 fcitx5-sekka に同じく `v<版>` を付ける
   （例: `git push fcitx5-sekka-public pub/fcitx5-sekka:refs/tags/v0.7.0`）。
5. モノレポの `mirror/*` タグを origin へ更新する
   （`git push -f origin mirror/libsekka mirror/fcitx5-sekka`）。

`v*` のタグの push（2 と 4）で、そのリポジトリの公開 CI が動く。

- `nix.yml` がタグのツリーを `nix build` し、結果を Cachix の `sekka` へ push する
  （`master` への push でも動く）。
- `release.yml` がタグの版を `Cargo.toml`（libsekka）・`CMakeLists.txt`（fcitx5-sekka、
  `bin/check_libsekka_tag.sh` も）と照らし、一致すれば Ubuntu 26.04・Fedora 44・Fedora 45 の
  コンテナでパッケージを作り、そのタグの GitHub Release を作って .deb・.rpm と `SHA256SUMS` を
  添付する。本文は各サブツリーの `.github/release-notes.md`。Release を手で作らない。
- 同じタグで workflow を再実行しても、既存の Release を更新し同じ名前の添付を置き換えるだけで、
  Release も添付も重複しない。
- 再実行はタグの付いた同じコミットの workflow で走るので、workflow や版の誤りは同じタグの
  再実行では直らない。直したコミットを公開し、新しい版のタグを付ける（公開したタグを付け替えない）。

公開リモート（`libsekka-public`・`fcitx5-sekka-public`）を fetch するときは `--no-tags` を付ける（既定のタグの自動追従が、取り込んだ公開コミットを指す版タグ（例: `v0.7.0`）をローカルに作り直すため）。

**`git subtree split --onto` は使えない。** `--onto` を付けてもフィルタ済みの履歴全体を
作り直し、既存の英語 initial commit を無視するため、公開リポジトリにモノレポの日本語コミットが
まるごと現れる（2026-09-26 に実測）。だから commit 単位の再生を自前で行っている。

`mirror/<name>` タグは「モノレポのどこまでを公開したか」の記録で、次回の差分確認
（`git log mirror/libsekka..HEAD -- libsekka`）にも使う。

## 注意

- 公開リポジトリへ直接コミットしない。外部からの PR は cherry-pick でモノレポへ取り込み、
  そのうえで押し直す。
- 公開に出るメッセージは英語にする。モノレポのコミットは日本語のままでよく、英語の
  メッセージは `--messages` で渡す（指定の無い日本語のコミットは `tools/mirror.sh` が止める）。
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
