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
ルートにした。ローカルブランチ `pub/libsekka`、`pub/fcitx5-sekka` がその commit を指す。

```sh
git rev-parse pub/libsekka        # 公開リポジトリのルート commit
git rev-parse mirror/libsekka     # それに対応するモノレポ側の commit（タグ）
```

## 2回目以降

`tools/mirror.sh` を使う。押す前に中身を確認したいときは `--push` を付けずに実行する。

```sh
./tools/mirror.sh libsekka            # 差分を pub/libsekka へ載せるだけ（push しない）
git log --oneline pub/libsekka        # 公開される履歴を確認
./tools/mirror.sh libsekka --push     # push して mirror/libsekka を進める
./tools/mirror.sh fcitx5-sekka --push
```

スクリプトは `mirror/<name>..HEAD` のうち当該サブツリーを触ったコミットを1本ずつ
`pub/<name>` の上に再生する（メッセージ・author・author date はそのまま）。

**`git subtree split --onto` は使えない。** `--onto` を付けてもフィルタ済みの履歴全体を
作り直し、既存の英語 initial commit を無視するため、公開リポジトリにモノレポの日本語コミットが
まるごと現れる（2026-09-26 に実測）。だから commit 単位の再生を自前で行っている。

`mirror/<name>` タグは「モノレポのどこまでを公開したか」の記録で、次回の差分確認
（`git log mirror/libsekka..HEAD -- libsekka`）にも使う。

## 注意

- 公開リポジトリへ直接コミットしない。外部からの PR は cherry-pick でモノレポへ取り込み、
  そのうえで押し直す。
- コミットメッセージは英語で書く（公開履歴にそのまま出る）。
- `fcitx5-sekka` の CI は `YuSabo90002/libsekka` の `v<version>` タグを参照する。
  `fcitx5-sekka/CMakeLists.txt` の `# GITHUB_ACTION_BUILD_SEKKA_VERSION=` を更新したら、
  libsekka 側に同じバージョンのタグがあることを確認する。
- fcitx org への寄贈が決まったら `fcitx5-sekka` を canonical に昇格し、モノレポからその
  subtree を落とす（前例: `fcitx/fcitx5-cskk` は naokiri の個人リポジトリから transfer された）。
