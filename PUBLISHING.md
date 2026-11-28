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

### 公開の順序とタグ

`fcitx5-sekka` の公開 CI は公開 `libsekka` の `v<版>` タグでビルドするので、libsekka を先に出す。

1. libsekka を `--messages` 付きで `--push` する。
2. 公開 libsekka に軽量タグ `v<版>` を付ける。モノレポのローカルタグと名前が重ならない
   よう、ローカルにタグを作らず refspec で直接押す
   （例: `git push libsekka-public pub/libsekka:refs/tags/v0.7.0`）。
3. fcitx5-sekka を `--messages` 付きで `--push` する。
4. 公開 fcitx5-sekka に同じく `v<版>` を付ける
   （例: `git push fcitx5-sekka-public pub/fcitx5-sekka:refs/tags/v0.7.0`）。
5. モノレポの `mirror/*` タグを origin へ更新する
   （`git push -f origin mirror/libsekka mirror/fcitx5-sekka`）。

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
- fcitx org への寄贈が決まったら `fcitx5-sekka` を canonical に昇格し、モノレポからその
  subtree を落とす（前例: `fcitx/fcitx5-cskk` は naokiri の個人リポジトリから transfer された）。
