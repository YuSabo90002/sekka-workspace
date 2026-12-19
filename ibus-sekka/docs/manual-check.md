# ibus-sekka 手確認の手順書（NixOS の仮想環境）

IBus 版 Sekka（エンジン `ibus-engine-sekka` と component の `sekka.xml`）を、GNOME と IBus を有効にした
NixOS の仮想環境で手で確かめる手順と、その記録欄。入力ソースの一覧に Sekka が出ることと、GNOME の
「テキストエディター」での変換・確定・素通しは自動テストでは確かめられないので、この手順書の表の各行を
作者が手で確かめ、末尾の記録欄に結果を書く。

M029 で最初の版を書いた（エンジンの最も細い一本道: 入力ソースの一覧、`Kanji` + Ctrl-J → 漢字、Enter で確定、
Sekka が使わないキーの素通し）。候補ウィンドウなどは M030、単語登録・設定・エラーの知らせは M031 で足す。

手順はすべて仮想環境の中で行う。ホスト（作者の実デスクトップ）でするのは、仮想環境を `nix build` で作る・
起動する・止めた後にディスクのイメージと out-link を消すことだけで、ホストの入力メソッドの設定（IBus・
fcitx5 の設定のディレクトリ、GNOME の設定のデータベース）には何も書かない。仮想環境の中の変更はすべて
ディスクのイメージ（`NIX_DISK_IMAGE`、リポジトリの外）に入り、イメージを消せば元に戻る。

**記録は2か所に載せる**: この手順書の記録欄と、milestone の PR のコメント（同じ表を貼る）の両方に書く。
最終レビューは PR のコメントの記録を証拠に引くので、final に入る前に揃えておく。

## 準備

### 1. 仮想環境を作る（ホスト）

ホストで KVM が使えること（`/dev/kvm` がある）を確かめる。qemu は Nix が仮想環境の起動のスクリプトに
入れるので、dev shell にもホストにも入れなくてよい。

リポジトリの根で、仮想環境を作る。out-link はリポジトリの外（例は `/tmp/sekka-ibus-vm`）に置く:

```sh
nix build .#nixosConfigurations.ibus-sekka-manual-check.config.system.build.vm --out-link /tmp/sekka-ibus-vm
```

- 設定はルートの `flake.nix` の `nixosConfigurations.ibus-sekka-manual-check`（式は
  `nix/ibus-sekka-manual-check-vm.nix`）。GNOME と GDM、IBus（`i18n.inputMethod.ibus.engines` に手元の木から
  作った `ibus-sekka-dev`）、ホスト名 `sekka-ibus`、メモリ 4096 MB。
- エンジンの package は `packages.x86_64-linux.ibus-sekka-dev`（式は `nix/ibus-sekka-dev.nix`）。
  手元の `libsekka/` と `ibus-sekka/` から作り、`libexec/ibus-engine-sekka`・`share/ibus/component/sekka.xml`・
  `share/ibus-sekka/master-dict.db`（SKK-JISYO.L から作ったマスター辞書）を持つ。
- 初回は GNOME の閉包（数 GB）を取るので時間がかかる。

確かめるコミットを控える（記録欄に書く）:

```sh
git rev-parse HEAD
```

### 2. 起動する（ホスト）

ディスクのイメージをリポジトリの外に置いて起動する（イメージは無ければ起動のときに作られる）:

```sh
mkdir -p "$HOME/.cache/sekka-ibus-vm"
NIX_DISK_IMAGE="$HOME/.cache/sekka-ibus-vm/sekka-ibus.qcow2" /tmp/sekka-ibus-vm/bin/run-sekka-ibus-vm
```

- `NIX_DISK_IMAGE` を付けないと、カレントディレクトリ（リポジトリの根で打つとリポジトリの中）に
  `sekka-ibus.qcow2` ができる。必ず付ける。
- QEMU の窓に仮想環境の画面が出る。仮想環境の中で打つ間は、ホストの入力メソッドを直接入力（英字）にして
  おく（ホストの入力メソッドが QEMU の窓への打鍵を横取りしないように。設定は変えず、切り替えるだけ）。
- Super+Space などをホストのデスクトップが先に取るときは、QEMU の窓をクリックしてキーボードを掴ませる。

### 3. ログインする（仮想環境）

- GDM でユーザー `sekka`、パスワード `sekka` でログインする（仮想環境の中だけのユーザーとパスワード）。
- 仮想環境の表示の言語は既定の英語。下の手順は日本語の名前に英語の名前を括弧で添える。
- 初回のログインで GNOME の案内（ようこそ・ツアー）が出たら、入力ソースを足さずに閉じる。

### 4. 版を控える（仮想環境）

GNOME の「端末」（Console）を開いて打ち、出た値を記録欄に書く:

```sh
ibus version
gnome-shell --version
```

ホストのリポジトリの根で、`flake.lock` の nixpkgs の rev も控える:

```sh
nix flake metadata --json | python3 -c 'import json, sys; print(json.load(sys.stdin)["locks"]["nodes"]["nixpkgs"]["locked"]["rev"])'
```

### 5. マスター辞書が見つかったことの確かめ方（仮想環境）

エンジンは起動したときに採用したマスター辞書のパスを標準エラーに1行出すが、ibus-daemon はエンジンの標準
エラーを捨てる（`--verbose` で起こしたときだけ残る）ので、ログでは見えない。代わりに、エンジンのプロセスが
開いているファイルを見る。エンジンは Sekka を初めて選んだときに起動するので、確認の表の SC4-1 の後に、
端末で（仮想環境にはホストのクリップボードが無いので手で打つ）:

```sh
grep -i dic /proc/$(pgrep -f engine-sekka)/maps
```

- 行の末尾のパスに `master-dict.db` があれば、マスター辞書は見つかっている。そのパスを記録欄に書く。
  ビルド時の `IBUS_SEKKA_DATADIR` の側なら `/nix/store/...-ibus-sekka-dev-0.1.0/share/ibus-sekka/master-dict.db`、
  `XDG_DATA_DIRS` の側ならそちらの `share` の下（`ibus-with-plugins` の `share` か `/run/current-system/sw/share`）。
- 何も出なければ、マスター辞書が見つかっていない（変換しても漢字にならない）。エンジンが起動していないことも
  あるので、SC4-1 の後か（Sekka に切り替えたか）を確かめる。それでも出なければ、そこで止めて記録する。

## 入れる前の設定

仮想環境を初めて起動してログインした直後、Sekka を足す前の設定を記録する（外す手順の後にこの状態へ戻す）。

- 入力ソースの一覧: 「設定（Settings）→ キーボード（Keyboard）→ 入力ソース（Input Sources）」に並ぶもの。
  既定では英語（US）だけのはず。
- 使っている入力メソッドのフレームワーク: 端末で次を打ち、動いているものを控える（ibus-daemon だけが出るはず）:

  ```sh
  pgrep -a ibus-daemon
  pgrep -a fcitx5
  ```

記録（作者が書く。2026-12-19 の確認では記録していないので、新しいイメージで打ち直すときに書く）:

- 入力ソースの一覧:
- 動いている入力メソッドのフレームワーク:

## 確認の表

**学習の注**: Sekka は確定した語を学習し、ユーザー辞書（仮想環境の中の `~/.local/share/fcitx5/sekka/user-dict.db`）に
書く。表の期待は空のユーザー辞書の固定の語でなく「その時の第1候補」の相対の書き方にしてある。新しい
ディスクのイメージの最初の起動では、`Kanji` + Ctrl-J の第1候補は 漢字 になる（このマスター辞書で
libsekka を一度呼んで確かめた）。同じイメージで何度も打ち直すと、前の確定の学習で第1候補が変わりうる。
最初からやり直すときは、外す手順でイメージを消してから準備 2 に戻る。

**ユーザー辞書の注**: ユーザー辞書は fcitx5 版と同じ場所を共有する。fcitx5 と IBus を同時に動かすと、後から
開いた方はユーザー辞書を開けず学習しない（ログに警告が出るだけで、画面には知らせが出ない）。知らせは M031 で
足す。この仮想環境は IBus だけなので、この衝突は起きない。

上から順に打つ。合否と備考は作者が書く（合否は「合」か「否」）。下の表の合否は作者の 2026-12-19 の記録
（パッチの前）を写したもの。パッチの後の SC4-2 の打ち直しは記録欄に書く。

| id | 手順 | 期待 | 合否 | 備考 |
|---|---|---|---|---|
| E9-1 | 入れた直後の最初の起動（準備 2 で新しいイメージから起動し、入れる前の設定を記録した後）で、「設定 → キーボード → 入力ソース → ＋（Add Input Source）→ 日本語（Japanese）」を開く | 「日本語」の下に Sekka が出る（見つからなければ検索欄に `Sekka` と打っても出る） | 合 |  |
| SC4-1 | E9-1 の Sekka を選んで追加し、Super+Space で入力ソースを Sekka に切り替える | トップバーの入力ソースの表示が Sekka に変わる（トップバーのメニューでも Sekka を選べる）。この後に準備 5 でマスター辞書のパスを控える | 合 |  |
| SC4-2 | GNOME の「テキストエディター」（Text Editor）を開き、新しい文書で `Kanji`（K は Shift 付き）と打ってから Ctrl-J | プリエディット（下線付きの未確定の文字）に その時の第1候補 が出る。新しいイメージの最初の打鍵なら 漢字 | 否 | 変換は出るが下線なし（パッチの前）。パッチの後の打ち直しは記録欄 |
| SC4-3 | SC4-2 の続きで Enter | 漢字（SC4-2 で出ていた第1候補）が文書に確定し、その後に改行が1つ入る（確定の文字が改行より先。改行は1つだけ） | 合 |  |
| SC5-1 | SC4-3 の続き（プリエディットが無い）で、何も打たずに Enter | 改行がもう1つ入る（Sekka を使わないときと同じ） | 合 |  |
| SC5-2 | 続けて、何も打たずに BackSpace | 直前の1文字（SC5-1 で入れた改行）が消える（Sekka を使わないときと同じ） | 合 |  |
| SC5-3 | 続けて Ctrl-A | 文書の全体が選ばれる（Sekka を使わないときと同じ） | 合 |  |

## 外す手順

確かめ終えたら、入れる前の設定に戻して仮想環境を片付ける。

1. 仮想環境で「設定 → キーボード → 入力ソース」から Sekka を外す（Sekka の行のメニュー → 削除（Remove））。
   一覧が「入れる前の設定」に書いたものと同じになったことを見る。
2. 仮想環境を止める（トップバーのメニュー → 電源 → 電源を切る、または端末で `systemctl poweroff`）。QEMU の窓が
   閉じたことを見る。
3. ホストでディスクのイメージと out-link を消す:

   ```sh
   rm -f "$HOME/.cache/sekka-ibus-vm/sekka-ibus.qcow2"
   rmdir "$HOME/.cache/sekka-ibus-vm"
   rm -f /tmp/sekka-ibus-vm
   ```

仮想環境の中の変更（入力ソース・ユーザー辞書・ログ）はすべてディスクのイメージにあり、イメージを消せば
残らない。作者の実デスクトップの入力メソッドの設定には、作る・起動する・消すのどの手順も何も書かないので、
ホストで戻すものは無い（ホストの入力メソッドを直接入力に切り替えていたら、元の入力に切り替え直すだけ）。
仮想環境の閉包は Nix のストアに残るが、out-link を消した後の `nix store gc` で消せる（消さなくてよい）。

## 記録欄

### M029 の記録

各行の合否は上の確認の表に書く。ここには環境と全体のことを書く。同じ内容（確認の表と下の項目）を milestone の
PR のコメントにも貼る。

- 日付: 2026-12-19
- 確かめたコミット: 記録なし（final review の Reviewed HEAD は 6f09876）
- `flake.lock` の nixpkgs の rev: e80236013dc8b77aa49ca90e7a12d86f5d8d64c9
- 仮想環境の ibus の版: 1.5.33
- 仮想環境の GNOME（gnome-shell）の版: 49.4
- マスター辞書のパス（準備 5 の /proc の maps）: `/nix/store/gsbx694t7aydnzibbwv75z5bg1fzbvxd-ibus-sekka-dev-0.1.0/share/ibus-sekka/master-dict.db`（`IBUS_SEKKA_DATADIR` の側。/proc の maps で見た）
- PR のコメントの URL: 未（PR は ship の後に作る）
- 気づいたこと: 当時の準備 5 のジャーナル（systemd のログ）では ibus-engine-sekka の行が出なかった（ibus-daemon がエンジンの標準エラーを捨てるとみられる。準備 5 を /proc の maps を見る形に直した）。仮想環境の中に fcitx5 のプロセスは無かった。SC4-2 でプリエディットに下線が無かった（エンジンが空の IBusAttrList を送っていた。パッチで下線の属性を1つ付けた）。

### パッチの後の SC4-2 の打ち直し

パッチ（プリエディットに下線の属性を付けた）が land した後に、作者が SC4-2 を打ち直して書く。同じ内容を
milestone の PR のコメントにも貼る。

- 日付:
- 確かめたコミット:
- 合否:
- 備考:

### 外す手順を行った結果

作者が外す手順を行った後に書く（入力ソースの一覧が入れる前の設定に戻ったか、イメージと out-link を消したか）。

- 結果:
