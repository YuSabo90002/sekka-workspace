# 公開リポジトリへのミラー手順

このリポジトリ（`sekka-workspace`、private）が開発の canonical である。公開しているのは
2つのサブディレクトリだけで、どちらも**ミラー**であり、直接コミットしない。

| サブツリー | 公開リポジトリ | 可視性 |
|---|---|---|
| `libsekka/` | `YuSabo90002/libsekka` | public |
| `fcitx5-sekka/` | `YuSabo90002/fcitx5-sekka` | public |
| `e2e/`、`.planning/`、`flake.nix` | 公開しない | — |

## なぜミラーなのか

GSD はコードと `.planning/` を1コミットで進める前提なので、`.planning` を公開から外すには
モノレポを canonical に保つ必要がある。公開履歴は日本語のコミットを持ち込まないよう、
英語の initial commit（squash）から始めている。

## 初回公開（済み）

`git commit-tree HEAD:<prefix>` で親なしの英語 initial commit を作り、それを公開リポジトリの
ルートにした。ローカルブランチ `pub/libsekka`、`pub/fcitx5-sekka` がその commit を指す。

```sh
git rev-parse pub/libsekka        # 公開リポジトリのルート commit
git rev-parse mirror/libsekka     # それに対応するモノレポ側の commit（タグ）
```

## 2回目以降

モノレポ側の新しいコミットを、公開リポジトリのルートに接ぎ木して押し出す。

```sh
# libsekka の場合（fcitx5-sekka も prefix を変えるだけ）
git subtree split --prefix=libsekka \
    --onto="$(git rev-parse pub/libsekka)" \
    -b pub/libsekka-next
git push libsekka-public pub/libsekka-next:master
git branch -f pub/libsekka pub/libsekka-next   # 次回の --onto 用に進める
git tag -f mirror/libsekka HEAD                # どこまで公開したかを記録
```

`--onto` は「この commit の上に接ぎ木する」指定で、公開履歴のルートを英語の initial commit の
ままに保つ。`mirror/<name>` タグは「モノレポのどこまでを公開したか」の記録であり、
次回の差分確認（`git log mirror/libsekka..HEAD -- libsekka`）に使う。

## 注意

- 公開リポジトリへ直接コミットしない。外部からの PR は cherry-pick でモノレポへ取り込み、
  そのうえで押し直す。
- コミットメッセージは英語で書く（公開履歴にそのまま出る）。
- `fcitx5-sekka` の CI は `YuSabo90002/libsekka` の `v<version>` タグを参照する。
  `fcitx5-sekka/CMakeLists.txt` の `# GITHUB_ACTION_BUILD_SEKKA_VERSION=` を更新したら、
  libsekka 側に同じバージョンのタグがあることを確認する。
- fcitx org への寄贈が決まったら `fcitx5-sekka` を canonical に昇格し、モノレポからその
  subtree を落とす（前例: `fcitx/fcitx5-cskk` は naokiri の個人リポジトリから transfer された）。
