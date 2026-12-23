# ibus-sekka 手確認の手順書（NixOS の仮想環境）

IBus 版 Sekka（エンジン `ibus-engine-sekka` と component の `sekka.xml`）を、GNOME と IBus を有効にした
NixOS の仮想環境で手で確かめる手順と、その記録欄。入力ソースの一覧に Sekka が出ることと、GNOME の
「テキストエディター」での変換・確定・素通しは自動テストでは確かめられないので、この手順書の表の各行を
作者が手で確かめ、末尾の記録欄に結果を書く。

M029 で最初の版を書いた（エンジンの最も細い一本道: 入力ソースの一覧、`Kanji` + Ctrl-J → 漢字、Enter で確定、
Sekka が使わないキーの素通し）。M030 で候補ウィンドウ・ラベル・ページ送り・リアルタイムガイド・Ctrl-X の
確認のプロンプトの行（確認の表の `M030-` の行）と M030 の記録欄を足した。M031 で単語登録・設定ファイルの変換キー・
SandS・マスター辞書を外したときのデスクトップの通知の行（確認の表の `M031-` の行）と M031 の記録欄を足した。
**M031 から Ctrl-R（単語登録）を打つ**（M030 までは登録のプロンプトを IBus に出さなかったので打たなかった。
`M030-ED-5` はその時点の行として残す）。M032 で、公開リポジトリのリリースの deb を Ubuntu 26.04 の仮想環境に入れて
全行を打ち直す節（`## M032 の確かめ（Ubuntu 26.04 とリリースの deb）`、準備と外す手順もその節にある）と M032 の
記録欄を足した。

手順はすべて仮想環境の中で行う。ホスト（作者の実デスクトップ）でするのは、仮想環境を `nix build` で作る・
起動する・止めた後にディスクのイメージと out-link を消すことだけで、ホストの入力メソッドの設定（IBus・
fcitx5 の設定のディレクトリ、GNOME の設定のデータベース）には何も書かない。仮想環境の中の変更はすべて
ディスクのイメージ（`NIX_DISK_IMAGE`、リポジトリの外）に入り、イメージを消せば元に戻る。M031 の行で書く
IBus 版の設定ファイルも、仮想環境の中の `~/.config/ibus-sekka/config.json` だけで、イメージを消せば消える。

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
  `nix/ibus-sekka-manual-check-vm.nix`）。GNOME と GDM、IBus（`i18n.inputMethod.ibus.engines` に公開 flake の
  パッケージ `ibus-sekka`）、ホスト名 `sekka-ibus`、メモリ 4096 MB。
- エンジンの package は公開 flake（`ibus-sekka/flake.nix`）の `packages.x86_64-linux.default`（`ibus-sekka-0.1.0`）。
  ルートの flake は入力 `ibus-sekka`（`path:./ibus-sekka`）でこれを取り、NixOS の利用者と同じ形で engines に足す。
  手元の `ibus-sekka/` と公開 libsekka のタグ（flake の入力）から作り、`libexec/ibus-engine-sekka`・
  `share/ibus/component/sekka.xml`・`share/ibus-sekka/master-dict.db`（SKK-JISYO.L から作ったマスター辞書）・
  `share/ibus-sekka/icons/ibus-sekka.svg` を持つ。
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
  ビルド時の `IBUS_SEKKA_DATADIR` の側なら `/nix/store/...-ibus-sekka-0.1.0/share/ibus-sekka/master-dict.db`、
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

M029 の記録（作者の 2026-12-20 の打ち直し、新しいディスクのイメージ。2026-12-19 の確認では記録していない）:

- 入力ソースの一覧: US
- 動いている入力メソッドのフレームワーク: `pgrep -a ibus-daemon` → `/nix/store/83xqwqrhkb2vbnlq2hm5mqz15d08aznp-ibus-with-plugins-1.5.33/bin/ibus-daemon --cache=refresh --panel disable`、`pgrep -a fcitx`・`pgrep -a fcitx5` → なし

M030 の確認では、M030 の記録欄の「入れる前の入力ソース」「入れる前のフレームワーク」に書く。M031 の確認では、
M031 の記録欄の「入れる前の入力ソース」「入れる前のフレームワーク」に書く。

## 確認の表

**学習の注**: Sekka は確定した語を学習し、ユーザー辞書（仮想環境の中の `~/.local/share/fcitx5/sekka/user-dict.db`）に
書く。表の期待は空のユーザー辞書の固定の語でなく「その時の第1候補」の相対の書き方にしてある。新しい
ディスクのイメージの最初の起動では、`Kanji` + Ctrl-J の第1候補は 漢字 になる（このマスター辞書で
libsekka を一度呼んで確かめた）。同じイメージで何度も打ち直すと、前の確定の学習で第1候補が変わりうる。
最初からやり直すときは、外す手順でイメージを消してから準備 2 に戻る。M030 の行も同じで、`Kanji` を何度も
確定すると第1候補が変わる（例えば `M030-ED-2` で1ページ目の7番目の候補を確定すると、その後の `Kanji` では
その候補が第1候補になりうる）。M030 の行の期待はどれも「その時の第1候補」「その時の1ページ目」を基準に読む。

**画面のキーボードの注**: GNOME の画面のキーボード（OSK）が出ていると、候補のポップアップ（候補ウィンドウと
その上の1行）が隠れて見えない。M030 の行を打つ前に、画面のキーボードが出ていたら閉じる。

**M030 の表示の注**: 候補のポップアップは GNOME Shell が描く。Sekka は libsekka の今のページの候補とラベルだけを
縦の向きで送り、リアルタイムガイドと Ctrl-X のプロンプトは候補の上の1行（IBus の補助の文字）に送る。今のページ
だけを送るので、ポップアップにページ送りの矢印は出ない（ページ送りは候補とラベルが入れ替わることで確かめる）。
GNOME Shell の版によって見え方（ラベルの後の空白・上の1行の位置など）が期待と違ったら、その行の備考に書く。

**ユーザー辞書の注**: ユーザー辞書は fcitx5 版と同じ場所を共有する。fcitx5 と IBus を同時に動かすと、後から
開いた方はユーザー辞書を開けず学習しない。M031 から IBus 版は、そのときデスクトップの通知と候補の上の1行に
「Sekka: ユーザー辞書を開けません」を出す（M030 まではログに警告が出るだけで、画面には知らせが出なかった）。
この仮想環境は IBus だけなので、この衝突は起きない。

**M031 の注**: `M031-` の6行は `M030-` の行の後に、テキストエディターの新しい文書で上から続けて打つ。

- 学習: `M031-RG-1` で登録した語は、その後の `Sekka` + 変換キーの第1候補になる。期待はどれも「その時の第1候補」を
  基準に読む（新しいイメージで `M029`・`M030` の行の後に打つと、`Sekka` + Ctrl-J の第1候補は 石化、`Ishi`・`Ka` の
  第1候補は 石・蚊。このマスター辞書で libsekka を呼んで確かめた）。
- 英字の打ち方: 設定ファイルの JSON と端末のコマンドは、Super+Space で入力ソースを英語（US）に切り替えてから
  打ち、打ち終えたら Super+Space で Sekka に戻す（Sekka のまま JSON を打つと大文字や `"` が変換の打鍵になる）。
  仮想環境にはホストのクリップボードが届かないので、どれも手で打つ。
- 設定の効く時期: 設定ファイルのキーの設定（変換キー・SandS など）は、保存しただけでは今フォーカスのある窓には
  効かず、次にフォーカスしたとき（ほかの窓へ切り替えて戻ったとき）から効く。辞書の場所（`DictionaryPath`）は
  `ibus restart` の後に効く。設定の8項目と既定値は [使い方と設定](usage.md) にある。
- 変換キー: `M031-CF-1` で設定ファイルを書いた後は、変換キーが Ctrl+Space になり（Ctrl-J は変換しない）、
  SandS が ON になる。`M031-SS-1` からの行は Ctrl+Space で変換する。
- 往復の見分け方: SandS の Space の単打は、エンジンが Space をアプリへ送り返して空白にする。送り返した Space が
  またエンジンに戻ると、空白が2つ以上入る・空白が入り続けて止まらない・打鍵が止まる、のどれかになる（往復）。
  そうなったら、その行は「否」にして備考に見えたことを書く。
- 知らせ: `M031-NT-1` の知らせ（通知と候補の上の1行）は、状態が変わるまで1回だけ出る。マスター辞書が無くても、
  学習した語（`Kanji` の 漢字 など）はユーザー辞書から変換できるので、マスター辞書が無いことの判定には
  学習していない `Nihongo` を使う。

上から順に打つ。合否と備考は作者が書く（合否は「合」か「否」）。M029 の7行（E9-1〜SC5-3）の合否は作者の
2026-12-19 の記録（パッチの前）を写したもの。パッチの後の SC4-2 の打ち直し（2026-12-20、合）は記録欄に書いた。
`M030-` の7行は M029 の行の後に、テキストエディターの新しい文書で上から続けて打ち（SC5-3 で全体を選んだ文書の上では打たない）、合否と備考は M030 の確認で作者が書く。
`M031-` の6行は M030 の行の後に続けて打ち、合否と備考は M031 の確認で作者が書く（下の「作者の返答の形」で
PR のコメントに返し、記録欄と表に写す）。

| id | 手順 | 期待 | 合否 | 備考 |
|---|---|---|---|---|
| E9-1 | 入れた直後の最初の起動（準備 2 で新しいイメージから起動し、入れる前の設定を記録した後）で、「設定 → キーボード → 入力ソース → ＋（Add Input Source）→ 日本語（Japanese）」を開く | 「日本語」の下に Sekka が出る（見つからなければ検索欄に `Sekka` と打っても出る） | 合 |  |
| SC4-1 | E9-1 の Sekka を選んで追加し、Super+Space で入力ソースを Sekka に切り替える | トップバーの入力ソースの表示が Sekka に変わる（トップバーのメニューでも Sekka を選べる）。この後に準備 5 でマスター辞書のパスを控える | 合 |  |
| SC4-2 | GNOME の「テキストエディター」（Text Editor）を開き、新しい文書で `Kanji`（K は Shift 付き）と打ってから Ctrl-J | プリエディット（下線付きの未確定の文字）に その時の第1候補 が出る。新しいイメージの最初の打鍵なら 漢字 | 否 | 変換は出るが下線なし（パッチの前）。パッチの後の打ち直しは記録欄 |
| SC4-3 | SC4-2 の続きで Enter | 漢字（SC4-2 で出ていた第1候補）が文書に確定し、その後に改行が1つ入る（確定の文字が改行より先。改行は1つだけ） | 合 |  |
| SC5-1 | SC4-3 の続き（プリエディットが無い）で、何も打たずに Enter | 改行がもう1つ入る（Sekka を使わないときと同じ） | 合 |  |
| SC5-2 | 続けて、何も打たずに BackSpace | 直前の1文字（SC5-1 で入れた改行）が消える（Sekka を使わないときと同じ） | 合 |  |
| SC5-3 | 続けて Ctrl-A | 文書の全体が選ばれる（Sekka を使わないときと同じ） | 合 |  |
| M030-CW-1 | テキストエディターで新しい文書を開き、`Kanji` と打ってから Ctrl-J、もう一度 Ctrl-J | 候補ウィンドウ（候補のポップアップ）が開き、候補が縦に並ぶ。出るのは今のページ（1ページ目）の候補だけ（7件まで）で、上から `a. ` `s. ` `d. ` `f. ` `j. ` `k. ` `l. ` のラベルが付き、先頭の候補（その時の第1候補）が選ばれている。ページ送りの矢印は出ない。プリエディットは選んでいる候補 | 合 |  |
| M030-CW-2 | 続けて Ctrl-N、次に Ctrl-P、最後に Esc | E7: Ctrl-N で候補とラベルが次のページのものに入れ替わる（ラベルは再び `a. ` から、そのページの先頭の候補が選ばれる。矢印は出ない）。Ctrl-P で1ページ目の候補に戻る。Esc で候補ウィンドウが消え、プリエディットは選び直しを始める前のその時の第1候補に戻る（文書には何も入らない） | 合 |  |
| M030-ED-1 | 続けて Enter（その時の第1候補を確定、改行が1つ入る）。次に `Kanji` と打ってから Ctrl-J、もう一度 Ctrl-J、最初のラベルのキー `a` | E8: Enter で その時の第1候補 と改行が1つ入る。`a` で1ページ目の最初の候補（その時の第1候補）が文書に確定し、候補ウィンドウが消える。`a` の後に改行は入らない | 合 |  |
| M030-ED-2 | 続けて Enter（改行を1つ入れる）。次に `Kanji` と打ってから Ctrl-J、もう一度 Ctrl-J、最後のラベルのキー `l` | E8: `l` を押す前の1ページ目の7番目（ラベル `l. `）の候補が文書に確定し、候補ウィンドウが消える。改行は入らない | 合 |  |
| M030-ED-3 | 続けて Enter（改行を1つ入れる）。次に `Nihongo` を1文字ずつ打つ。続けて `h` を打って手を止める。最後に Ctrl-G | 打っている間、プリエディットは打ったローマ字のままで、候補の上の1行（候補が無いのでその1行だけのポップアップ）にその時の第1候補を `[` と `]` で囲んだガイドが出る（新しいイメージなら `Nihongo` の後は `[日本語]`）。`h` の直後は前のガイドのままで、止めてから約 0.4 秒後に、そのまま Ctrl-J を押したら出るものに切り替わる。Ctrl-G でローマ字とガイドが消える。文書にガイドは入らない | 合 |  |
| M030-ED-4 | 続けて `Kanji` と打ってから Ctrl-J、Ctrl-X。次に Esc。最後に Enter | Ctrl-X で候補の上の1行に「削除 その時の第1候補（かんじ）を辞書から消す？（Enter: 消す／Esc: やめる）」が出る。Esc でやめるとその1行が消えてプリエディットはその時の第1候補の表示のまま、文書には何も入らない。最後の Enter でその時の第1候補と改行が1つ入る。問いが出ている間に Enter（消す）は打たない（後の確認で第1候補が変わるため） | 合 |  |
| M030-ED-5 | Ctrl-R（単語登録）は打たない | （M030 の時点の行。M031 で単語登録の行 `M031-RG-1`・`M031-RG-2` を足した）Ctrl-R は M031 まで使わない（登録のプロンプトを IBus にまだ出さない）。打たずに確認を終えたことを合否に書く | 合 | Ctrl-R は打たずに確認を終えた |
| M031-RG-1 | テキストエディターで新しい文書を開く（設定ファイルはまだ無く、変換キーは既定の Ctrl-J）。`Sekka` と打って Ctrl-J、Ctrl-R。次に `Ishi` と打って Ctrl-J、`Ka` と打って Ctrl-J。続けて Enter。最後に `Sekka` と打って Ctrl-J、Enter | SC4: Ctrl-J でプリエディットがその時の第1候補（新しいイメージなら 石化）になる。Ctrl-R で候補の上の1行に「読み 登録 」の形の `せっか 登録 ` が出て、プリエディットは空になる（文書には何も入らない）。`Ishi` Ctrl-J・`Ka` Ctrl-J で、プリエディットに組み立て中の語（区切りごとのその時の第1候補をつないだもの。新しいイメージなら 石 の後に 石蚊）が出て、今打っている区切りだけに下線が付き（`Ka` を打っている間は Ka だけ、Ctrl-J の後は 蚊 だけ。語の全体には付かない）、カーソルは語の末尾にある。その間、候補の上の1行は `せっか 登録 ` のまま。Enter で組み立てた語が文書に確定し（改行は入らない）、候補の上の1行が消える。最後の `Sekka` Ctrl-J で、登録した語がその時の第1候補になり、Enter でその語と改行が1つ入る | 合 |  |
| M031-RG-2 | 続けて `Sekka` と打って Ctrl-J、Ctrl-R、`Ishi` と打って Ctrl-J、`Ka` と打ってから Esc。次に Ctrl-R、`Ishi` と打ってから Ctrl-G。最後に Enter | SC4: Esc で登録をやめ、候補の上の1行の `せっか 登録 ` と組み立てかけの語が消え、プリエディットは Ctrl-R の前の表示（その時の第1候補。`M031-RG-1` の後なら RG-1 で登録した語）に戻る。文書には何も入らない。Ctrl-R の後の Ctrl-G でも同じ表示に戻り、文書には何も入らない。最後の Enter でその時の第1候補と改行が1つ入る | 合 |  |
| M031-CF-1 | Super+Space で英語（US）に切り替え、端末で `mkdir -p ~/.config/ibus-sekka` と `gnome-text-editor ~/.config/ibus-sekka/config.json` を打つ。開いた文書（テキストエディターの新しいタブ）に `{"TriggerKey": ["Control+space"], "SandS": true}` と書いて Ctrl-S で保存し、そのタブを閉じる。Super+Space で Sekka に戻し、ほかの窓（端末）へ切り替えてから、テキストエディターの M031 の文書に戻る。`Kanji` と打って Ctrl+Space、Enter。次に `Kanji` と打って Ctrl-J | SC2: 設定ファイル（`$HOME/.config/ibus-sekka/config.json`）は、保存しただけでは今フォーカスのある窓に効かず、次のフォーカス（ほかの窓へ切り替えて戻った後）から効く。`Kanji` + Ctrl+Space でプリエディットがその時の第1候補（漢字）に変わり、Enter でその語と改行が1つ入る。`Kanji` + Ctrl-J では変換せず、打った `Kanji` がそのまま文書に確定する（Ctrl-J はテキストエディターへ渡る）。知らせ（通知と候補の上の1行）は出ない | 合 |  |
| M031-SS-1 | 続けて Enter（改行を1つ入れる）。次に Space を押したまま `k` を打ち、Space を離す。続けて `anji` と打って Ctrl+Space、Enter | SC4: Space を押したままの `k` が大文字の `K` としてプリエディットに出て、Space を離しても空白は入らない。`anji` の後のプリエディットは `Kanji` で、Ctrl+Space でその時の第1候補（漢字）に変わり、Enter でその語と改行が1つ入る | 合 |  |
| M031-SS-2 | 続けて Space を押して離す（ほかのキーを挟まない単打）を2回。次に `abc` と打って Space を単打。続けて `def` と打って Enter | SC4: 単打のたびに空白がちょうど1つ入り（2回で2つ）、止まらずに続けて打てる。`abc` の後の単打で `abc` と空白1つが入り、続けて `def` を打てる。Enter で `def` と改行が1つ入り、その行は空白2つ・`abc`・空白1つ・`def` になる。空白が2つ以上入る単打・空白が入り続けて止まらない（往復）・打鍵が止まるのは否 | 合 |  |
| M031-NT-1 | Super+Space で英語（US）に切り替え、端末で `gnome-text-editor ~/.config/ibus-sekka/config.json` を打ち、中身を `{"TriggerKey": ["Control+space"], "SandS": true, "DictionaryPath": "/nonexistent/master-dict.db"}` に書き換えて保存し、そのタブを閉じる。端末で `ibus restart` を打つ。Super+Space で Sekka に戻し、テキストエディターの M031 の文書で `Kanji` と打って Ctrl-G。次に `Nihongo` と打って手を止め、Ctrl-G。ほかの窓（端末）へ切り替えて戻り、もう一度 `Kanji` と打って Ctrl-G。最後に英語に切り替えて設定ファイルから `"DictionaryPath": "/nonexistent/master-dict.db"` を消して（中身を `M031-CF-1` の JSON に戻して）保存し、`ibus restart`、Sekka に戻して `Nihongo` と打って Ctrl+Space、Enter | SC3: `ibus restart` の後、エンジンが起動すると（テキストエディターに戻って最初に打ったころ）GNOME の通知に「Sekka: マスター辞書が見つかりません」が1回出る。最初の打鍵で候補の上の1行に `Sekka: マスター辞書が見つかりません` が出て、打鍵は止まらずプリエディットに `Kanji` が出る（その1行は Ctrl-G でプリエディットが空になると消える）。`Nihongo` のガイドは `[にほんご]` で、`[日本語]` にならない（マスター辞書が無い）。ほかの窓へ切り替えて戻り続けて打っても、通知も候補の上の1行の知らせも繰り返さない。通知にも1行にも打った文字は入らない。元に戻して `ibus restart` した後は通知が出ず、`Nihongo` + Ctrl+Space がその時の第1候補（日本語）になり、Enter でその語と改行が1つ入る | 合 |  |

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

M031 の行で書いた設定ファイル（仮想環境の中の `~/.config/ibus-sekka/config.json`）もディスクのイメージにあり、
3 でイメージを消せば消える。ホストには設定ファイルを書かない。

仮想環境の中の変更（入力ソース・ユーザー辞書・ログ）はすべてディスクのイメージにあり、イメージを消せば
残らない。作者の実デスクトップの入力メソッドの設定には、作る・起動する・消すのどの手順も何も書かないので、
ホストで戻すものは無い（ホストの入力メソッドを直接入力に切り替えていたら、元の入力に切り替え直すだけ）。
仮想環境の閉包は Nix のストアに残るが、out-link を消した後の `nix store gc` で消せる（消さなくてよい）。

## M032 の確かめ（Ubuntu 26.04 とリリースの deb）

M032 で、公開リポジトリ `YuSabo90002/ibus-sekka` のリリースのページから取った deb を、IBus が既定の
デスクトップ（Ubuntu 26.04 の GNOME）の仮想環境に入れて、上の「確認の表」の全行（M029〜M031）を打ち直す。
上の「準備」（NixOS の仮想環境）の代わりにこの節の準備を使い、外す手順もこの節のものを使う。

作者の実デスクトップに deb を入れない。実デスクトップの入力メソッドの設定も変えない。ホストでするのは、
リポジトリの外の `~/.cache/sekka-ubuntu-vm/` に ISO とディスクのイメージと共有フォルダを置く・仮想環境を
起動する・止めた後にそのディレクトリを消すことだけで、ホストの入力メソッドの設定（IBus・fcitx5 の設定の
ディレクトリ、GNOME の設定のデータベース）には何も書かない。deb を入れるのも、確認の表を打つのも、
仮想環境の中だけで行う。

### Ubuntu 26.04 の仮想環境を用意する（ホスト）

ホストで KVM が使えること（`/dev/kvm` がある）を確かめる。QEMU は `nix shell nixpkgs#qemu_kvm` でその場だけ
使い、ホストに QEMU や virt-manager を常に入れることは求めない。

1. 作業の場所をリポジトリの外に作り、Ubuntu の公式のリリースのページ（`https://releases.ubuntu.com/`）の
   26.04 のディレクトリから desktop の ISO と、そのリリースの `SHA256SUMS` を取る。ISO のファイル名は
   ページに出ているもの（`ubuntu-26.04*-desktop-amd64.iso` の形）を写す。

   ```sh
   VM="$HOME/.cache/sekka-ubuntu-vm"
   mkdir -p "$VM/shared"
   cd "$VM"
   curl -fLO https://releases.ubuntu.com/26.04/SHA256SUMS
   curl -fLO https://releases.ubuntu.com/26.04/<ISO のファイル名>
   sha256sum -c --ignore-missing SHA256SUMS
   ```

   `sha256sum -c` が ISO の行に `OK` を出すことを見る（出なければ取り直す。先へ進まない）。

2. ディスクのイメージを作る（同じ `~/.cache/sekka-ubuntu-vm/` の中）:

   ```sh
   nix shell nixpkgs#qemu_kvm --command qemu-img create -f qcow2 "$HOME/.cache/sekka-ubuntu-vm/ubuntu-26.04.qcow2" 40G
   ```

3. ISO から起動して Ubuntu を入れる（KVM、メモリ 4096 MB）。入れるときの言語とキーボードは英語（US）の
   ままでよく、ユーザーは仮想環境の中だけのもの（例 `sekka`）にする。共有フォルダ（次の小節）もこの起動から
   付けておく:

   ```sh
   VM="$HOME/.cache/sekka-ubuntu-vm"
   nix shell nixpkgs#qemu_kvm --command qemu-system-x86_64 -enable-kvm -cpu host -smp 2 -m 4096 \
     -drive file="$VM/ubuntu-26.04.qcow2",if=virtio \
     -cdrom "$VM/<ISO のファイル名>" -boot once=d \
     -nic user,model=virtio-net-pci -vga virtio -display gtk \
     -virtfs local,path="$VM/shared",mount_tag=sekka-shared,security_model=none
   ```

4. 入れ終えて再起動した後は、同じコマンドから `-cdrom` と `-boot` の行の中身を除いて起動する:

   ```sh
   VM="$HOME/.cache/sekka-ubuntu-vm"
   nix shell nixpkgs#qemu_kvm --command qemu-system-x86_64 -enable-kvm -cpu host -smp 2 -m 4096 \
     -drive file="$VM/ubuntu-26.04.qcow2",if=virtio \
     -nic user,model=virtio-net-pci -vga virtio -display gtk \
     -virtfs local,path="$VM/shared",mount_tag=sekka-shared,security_model=none
   ```

- 仮想環境の中で打つ間は、ホストの入力メソッドを直接入力（英字）にしておく（設定は変えず、切り替えるだけ）。
- Super+Space などをホストのデスクトップが先に取るときは、QEMU の窓をクリックしてキーボードを掴ませる。
- 仮想環境の中の変更（入れた deb・入力ソース・ユーザー辞書・設定ファイル）はすべてディスクのイメージにあり、
  外す手順でイメージを消せば残らない。

### ホストとの受け渡し（共有フォルダ）

仮想環境にはホストのクリップボードが届かない。手で打つ長いコマンド・設定ファイルの JSON・下の「作者の返答の形」の
枠は、ホストの `~/.cache/sekka-ubuntu-vm/shared`（リポジトリの外）にメモのファイルで置き、仮想環境の中で
開いてコピーする。起動のコマンドの `-virtfs`（QEMU の 9p）で渡したものを、仮想環境の「端末」で見る:

```sh
sudo mkdir -p /mnt/shared
sudo mount -t 9p -o trans=virtio sekka-shared /mnt/shared
ls /mnt/shared
```

仮想環境で埋めた返答の枠も、ここに保存してホストへ持ち出す。リポジトリにも、ホストの入力メソッドの設定にも
何も書かない（共有フォルダは外す手順で消す）。

### 入れる前の設定（M032）

入れた Ubuntu に初めてログインした直後、deb を入れる前に次を記録する（外す手順の後にこの状態へ戻す）。

- 入力ソースの一覧: 「設定（Settings）→ キーボード（Keyboard）→ 入力ソース（Input Sources）」に並ぶもの。
- 動いている入力メソッドのフレームワーク: 「端末」で次を打ち、動いているものを控える（ibus-daemon だけが出るはず）:

  ```sh
  pgrep -a ibus-daemon
  pgrep -a fcitx5
  ```

- 版: 次を打ち、出た値を記録欄に書く。

  ```sh
  grep PRETTY_NAME /etc/os-release
  ibus version
  gnome-shell --version
  ```

### リリースの deb を入れる（仮想環境）

1. 仮想環境の中のブラウザ（Firefox）でリリースのページ
   `https://github.com/YuSabo90002/ibus-sekka/releases/tag/v0.1.0` を開き、
   `ibus-sekka_0.1.0-1.ubuntu26.04_amd64.deb` と `SHA256SUMS` を同じディレクトリ（例 `~/Downloads`）に取る。
2. 取った deb が `SHA256SUMS` と一致することを確かめる。出た1行（`ibus-sekka_0.1.0-1.ubuntu26.04_amd64.deb: OK`
   の形）をそのまま記録欄に書く（64桁のハッシュの値は書かない）:

   ```sh
   cd ~/Downloads
   sha256sum -c --ignore-missing SHA256SUMS
   ```

3. 入れて、ログアウトしてログインし直す（IBus に新しい component を読ませる）:

   ```sh
   sudo apt install ./ibus-sekka_0.1.0-1.ubuntu26.04_amd64.deb
   ```

4. マスター辞書の確かめ（下の `M032-SC4-1` の後、エンジンが起動してから）。行の末尾のパスが
   `/usr/share/ibus-sekka/master-dict.db` なら見つかっている。そのパスを記録欄に書く:

   ```sh
   grep -i dic /proc/$(pgrep -f engine-sekka)/maps
   ```

### 確認の表（M032）

**学習の注**: 上の「確認の表」の学習の注と同じく、期待は「その時の第1候補」の相対の書き方で読む。新しい
ディスクのイメージに deb を入れた最初の打鍵では、`Kanji` + Ctrl-J の第1候補は 漢字 になる。同じイメージで
何度も打ち直すと、前の確定の学習で第1候補が変わりうる。最初からやり直すときは、外す手順でイメージを消して
用意からやり直す。ユーザー辞書は仮想環境の中の `~/.local/share/fcitx5/sekka/user-dict.db` で、この仮想環境は
IBus だけなので fcitx5 との衝突は起きない。

`M032-PK-1`・`M032-PK-2`・`M032-IC-1` の後、`M032-` に続く id の行は上の「確認の表」の同じ id の行と同じ手順・
同じ期待で、上の表と同じ順に打つ（M029・M030・M031 の文書の分け方も上の表のとおり）。Ubuntu で違うところ
（マスター辞書のパス、テキストエディター・端末の名前、`ibus restart` の打ち方）だけを書き換えてある。
合否と備考は作者が書く（合否は「合」か「否」）。下の「作者の返答の形」で PR のコメントに返し、この表と記録欄に写す。

| id | 手順 | 期待 | 合否 | 備考 |
|---|---|---|---|---|
| M032-PK-1 | 「リリースの deb を入れる（仮想環境）」の 1・2 のとおり、リリースのページから deb と `SHA256SUMS` を取り、`sha256sum -c --ignore-missing SHA256SUMS` を打つ | deb の行に `OK` が出る（`FAILED` や行が無いのは否） | 合 |  |
| M032-PK-2 | 「リリースの deb を入れる（仮想環境）」の 3 のとおり `sudo apt install` で入れる。続けて `ls -l /usr/libexec/ibus-engine-sekka /usr/share/ibus/component/sekka.xml /usr/share/ibus-sekka/master-dict.db /usr/share/ibus-sekka/icons/ibus-sekka.svg /usr/share/doc/ibus-sekka/LICENSE /usr/share/doc/ibus-sekka/DICTIONARY` と `grep -e '<exec>' -e '<icon>' /usr/share/ibus/component/sekka.xml` を打つ | apt が誤りなく入れ終える（パッケージの依存は `ibus` だけ）。6つのファイルがすべてあり、`master-dict.db` は `-r--r--r--`。component の `<exec>` は `/usr/libexec/ibus-engine-sekka --ibus`、`<icon>` は `/usr/share/ibus-sekka/icons/ibus-sekka.svg` | 合 |  |
| M032-IC-1 | ログインし直した後、「設定 → キーボード → 入力ソース → ＋（Add Input Source）→ 日本語（Japanese）」を開き、Sekka を選んで追加する | 「日本語」の下に Sekka が出て（見つからなければ検索欄に `Sekka` と打っても出る）、追加でき、入力ソースの一覧に Sekka が並ぶ。GNOME 50 の一覧は「日本語」の段を出さず1つのリストに `Japanese (sekka)` と出ることがあり、アイコンの表示は確かめの対象にしない（`YuSabo90002/sekka-workspace#68`） | 合 | 日本語の段は出ず、1つのリストから Japanese (sekka) を選んで追加できた。アイコンは設定にも ibus-setup にも出ない（#68、SC3 を改める裁定 2026-12-24） |
| M032-E9-1 | `M032-IC-1` で開いた「日本語」の一覧で、`E9-1` と同じことを見る | `E9-1` と同じ（「日本語」の下に Sekka が出る） | 合 | 日本語の段は出ず、1つのリストに Japanese (sekka) が出た |
| M032-SC4-1 | `SC4-1` と同じ（`M032-IC-1` で足した Sekka に Super+Space で切り替える）。続けて「リリースの deb を入れる（仮想環境）」の 4 のとおりマスター辞書のパスを見る | `SC4-1` と同じ。マスター辞書のパスは `/usr/share/ibus-sekka/master-dict.db`（準備 5 の Nix のストアのパスの代わり） | 合 |  |
| M032-SC4-2 | `SC4-2` と同じ（Ubuntu の「テキストエディター」（Text Editor）の新しい文書で） | `SC4-2` と同じ（プリエディットに その時の第1候補。新しいイメージの最初の打鍵なら 漢字） | 合 |  |
| M032-SC4-3 | `SC4-3` と同じ | `SC4-3` と同じ | 合 |  |
| M032-SC5-1 | `SC5-1` と同じ | `SC5-1` と同じ | 合 |  |
| M032-SC5-2 | `SC5-2` と同じ | `SC5-2` と同じ | 合 |  |
| M032-SC5-3 | `SC5-3` と同じ | `SC5-3` と同じ | 合 |  |
| M032-M030-CW-1 | `M030-CW-1` と同じ | `M030-CW-1` と同じ | 合 |  |
| M032-M030-CW-2 | `M030-CW-2` と同じ | `M030-CW-2` と同じ | 合 |  |
| M032-M030-ED-1 | `M030-ED-1` と同じ | `M030-ED-1` と同じ | 合 |  |
| M032-M030-ED-2 | `M030-ED-2` と同じ | `M030-ED-2` と同じ | 合 |  |
| M032-M030-ED-3 | `M030-ED-3` と同じ | `M030-ED-3` と同じ | 合 |  |
| M032-M030-ED-4 | `M030-ED-4` と同じ | `M030-ED-4` と同じ | 合 |  |
| M032-M030-ED-5 | `M030-ED-5` の行は M030 の時点の行なので、Ctrl-R は `M032-M031-RG-1` から打つ。この行では何もしない | （M030 の時点の行の相当）何もせずに次の行へ進んだことを合否に書く | 合 |  |
| M032-M031-RG-1 | `M031-RG-1` と同じ | `M031-RG-1` と同じ | 合 |  |
| M032-M031-RG-2 | `M031-RG-2` と同じ | `M031-RG-2` と同じ | 合 |  |
| M032-M031-CF-1 | `M031-CF-1` と同じ（端末は Ubuntu の「端末」。設定ファイルは仮想環境の中の `~/.config/ibus-sekka/config.json` だけ） | `M031-CF-1` と同じ | 合 |  |
| M032-M031-SS-1 | `M031-SS-1` と同じ | `M031-SS-1` と同じ | 合 |  |
| M032-M031-SS-2 | `M031-SS-2` と同じ | `M031-SS-2` と同じ | 合 |  |
| M032-M031-NT-1 | `M031-NT-1` と同じ（設定ファイルは仮想環境の中の `~/.config/ibus-sekka/config.json` だけ。`ibus restart` は Ubuntu の「端末」で、Super+Space で英語（US）に切り替えてから打つ） | `M031-NT-1` と同じ（「Sekka: マスター辞書が見つかりません」の通知が1回、元に戻して `ibus restart` した後は通知が出ない） | 合 |  |

### 外す手順（M032）

確かめ終えたら、入れる前の設定に戻して仮想環境を片付ける。

1. 仮想環境で「設定 → キーボード → 入力ソース」から Sekka を外す（Sekka の行のメニュー → 削除（Remove））。
   一覧が「入れる前の設定（M032）」に書いたものと同じになったことを見る。
2. 仮想環境の「端末」でパッケージを外す:

   ```sh
   sudo apt remove ibus-sekka
   ```

3. 仮想環境を止める（トップバーのメニュー → 電源 → 電源を切る、または端末で `systemctl poweroff`）。QEMU の窓が
   閉じたことを見る。
4. ホストで `~/.cache/sekka-ubuntu-vm/`（ディスクのイメージ・ISO・共有フォルダ）を消す:

   ```sh
   rm -rf "$HOME/.cache/sekka-ubuntu-vm"
   ```

作者の実デスクトップの入力メソッドの設定には、用意・起動・消すのどの手順も何も書かないので、ホストで戻すものは
無い（ホストの入力メソッドを直接入力に切り替えていたら、元の入力に切り替え直すだけ）。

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
- PR のコメントの URL: https://github.com/YuSabo90002/sekka-workspace/pull/62#issuecomment-7884548615（2026-12-20 の打ち直しの記録の表を作者が PR #62 に貼った）
- 気づいたこと: 当時の準備 5 のジャーナル（systemd のログ）では ibus-engine-sekka の行が出なかった（ibus-daemon がエンジンの標準エラーを捨てるとみられる。準備 5 を /proc の maps を見る形に直した）。仮想環境の中に fcitx5 のプロセスは無かった。SC4-2 でプリエディットに下線が無かった（エンジンが空の IBusAttrList を送っていた。パッチで下線の属性を1つ付けた）。

### パッチの後の SC4-2 の打ち直し

パッチ（プリエディットに下線の属性を付けた）が land した後に、作者が SC4-2 を打ち直して書く。同じ内容を
milestone の PR のコメントにも貼る。

- 日付: 2026-12-20
- 確かめたコミット: 8230e7a
- 合否: 合
- 備考: 下線あり。新しいディスクのイメージ、IBus 1.5.33。同じ打ち直しでほかの行（E9-1・SC4-1・SC4-3・SC5-1〜3）も合

### 外す手順を行った結果

作者が外す手順を行った後に書く（入力ソースの一覧が入れる前の設定に戻ったか、イメージと out-link を消したか）。

- 結果: 一覧が元に戻った。VM を止めた（2026-12-20 の打ち直しの後）

### M030 の記録

M030 の確認の表の行（`M030-CW-1`〜`M030-ED-5`）を、作者が全ての product の task が land した後・final review の
前に打ち、各行の合否と備考を確認の表に、環境と全体のことを下の項目に書く。同じ表（確認の表の `M030-` の行と
下の項目）を `wip/m030-ci` の draft PR（と ship で作る milestone の PR）のコメントにも貼る。準備 4 の版、入れる前の
設定、外す手順の結果もここに書く。

- 日付: 2026-12-20
- 確かめたコミット: 67eadd78e4b089f4c4baa9d04fd8fe6b6773652e（`gsd-path/M030`。product は wave 2 の最後の land 2e5f6c3 と同じ）
- `flake.lock` の nixpkgs の rev: e80236013dc8b77aa49ca90e7a12d86f5d8d64c9
- 仮想環境の ibus の版: IBus 1.5.33
- 仮想環境の GNOME（gnome-shell）の版: GNOME Shell 49.4
- マスター辞書のパス（準備 5 の /proc の maps）: `grep -i dic /proc/$(pgrep -f engine-sekka)/maps` → `/nix/store/ny9jkz502ll2gs564nmvjfyf8698mvpc-ibus-sekka-dev-0.1.0/share/ibus-sekka/master-dict.db`
- PR のコメントの URL: https://github.com/YuSabo90002/sekka-workspace/pull/63#issuecomment-7886785440
- 入れる前の入力ソース: US
- 入れる前のフレームワーク: 記録なし（2026-12-20 に作者が記録なしと確かめた）
- 外す手順を行った結果: 入力ソースの一覧が元に戻った（US だけ）。仮想環境を止めた。ディスクのイメージと out-link は確認の直後には消しておらず、作者が後で消した（2026-12-20、`$HOME/.cache/sekka-ibus-vm` と `/tmp/sekka-ibus-vm` が無いことを確かめた）
- 気づいたこと: fcitx5 版と違い、候補の総ページ数が分からない（今のページだけを送る決定どおりで、ページ送りの矢印も出ない）

### M031 の記録

M031 の確認の表の行（`M031-RG-1`〜`M031-NT-1`）を、作者が全ての product の task が land した後・final review の
前に打つ。各行の合否と備考、環境と全体のことを下の「作者の返答の形」のとおりに書き、`wip/m031-ci` の draft PR
（と ship で作る milestone の PR）のコメントに貼る。記録は手順書と PR のコメントの両方に載せる: PR のコメントの
記録を、合否と備考は確認の表に、ほかの項目は下の項目に写す。外す手順の3項と入れる前の2項は、それぞれ別の行に書く。

- 日付: 2026-12-22
- 確かめたコミット: edd085ad5b0b105d8f0a258f568137ebae4ea602
- `flake.lock` の nixpkgs の rev: e80236013dc8b77aa49ca90e7a12d86f5d8d64c9
- 仮想環境の ibus の版: 1.5.33
- 仮想環境の GNOME（gnome-shell）の版: 49.4
- PR のコメントの URL: https://github.com/YuSabo90002/sekka-workspace/pull/65#issuecomment-7950002093
- 入れる前の入力ソース: US
- 入れる前のフレームワーク: ibus-daemon
- 外す手順: 入力ソースの一覧が元に戻ったか: 合
- 外す手順: 仮想環境を止めたか: 止めた
- 外す手順: ディスクのイメージと out-link を消したか: 消した
- 気づいたこと: なし

#### 作者の返答の形

次の枠をそのまま PR のコメントに貼り、`=` の後と `:` の後を埋める（合否は「合」か「否」）。
`PR のコメントの URL:` は貼った後に分かるので空のままでよく、記録欄に写すときに埋める。

```text
M031-RG-1: 合否= / 備考=
M031-RG-2: 合否= / 備考=
M031-CF-1: 合否= / 備考=
M031-SS-1: 合否= / 備考=
M031-SS-2: 合否= / 備考=
M031-NT-1: 合否= / 備考=
日付:
確かめたコミット:
`flake.lock` の nixpkgs の rev:
仮想環境の ibus の版:
仮想環境の GNOME（gnome-shell）の版:
PR のコメントの URL:
入れる前の入力ソース:
入れる前のフレームワーク:
外す手順: 入力ソースの一覧が元に戻ったか:
外す手順: 仮想環境を止めたか:
外す手順: ディスクのイメージと out-link を消したか:
気づいたこと:
```

### M032 の記録

「M032 の確かめ（Ubuntu 26.04 とリリースの deb）」の確認の表の行を、作者が公開リポジトリの `v0.1.0` の Release が
できた後・final review の前に Ubuntu 26.04 の仮想環境で打つ。各行の合否と備考、環境と全体のことを下の
「作者の返答の形」のとおりに書き、milestone の PR のコメントに貼る。記録は手順書と PR のコメントの両方に載せる:
PR のコメントの記録を、合否と備考は M032 の確認の表に、ほかの項目は下の項目に写す。入れる前の2項と外す手順の
4項は、それぞれ別の行に書く。deb の確かめは `sha256sum -c` が出した1行を書き、ハッシュの値は書かない。

- 日付: 2026-12-23
- Ubuntu の版（/etc/os-release の PRETTY_NAME）: Ubuntu 26.04.1 LTS
- IBus の版（ibus version）: 1.5.34-rc2
- GNOME の版（gnome-shell --version）: GNOME Shell 50.1
- リリースの URL: https://github.com/YuSabo90002/ibus-sekka/releases/tag/v0.1.0
- deb のファイル名: ibus-sekka_0.1.0-1.ubuntu26.04_amd64.deb
- deb の SHA256SUMS の確かめ（sha256sum -c の結果）: ibus-sekka_0.1.0-1.ubuntu26.04_amd64.deb: OK
- マスター辞書のパス（/proc の maps）: 記録したが残っていない
- PR のコメントの URL: https://github.com/YuSabo90002/sekka-workspace/pull/67#issuecomment-7997986780
- 入れる前の入力ソース: US
- 入れる前のフレームワーク: ibus
- 外す手順: 入力ソースの一覧が元に戻ったか: 戻った
- 外す手順: パッケージを外したか: 外した
- 外す手順: 仮想環境を止めたか: 止めた
- 外す手順: ディスクのイメージと ISO と共有フォルダを消したか: 消した
- 気づいたこと: answer.txt を写す前にディスクのイメージごと消したため、確認の後に記憶から書いた

#### 作者の返答の形

次の枠をそのまま PR のコメントに貼り、`=` の後と `:` の後を埋める（合否は「合」か「否」）。
`PR のコメントの URL:` は貼った後に分かるので空のままでよく、記録欄に写すときに埋める。

```text
M032-PK-1: 合否= / 備考=
M032-PK-2: 合否= / 備考=
M032-IC-1: 合否= / 備考=
M032-E9-1: 合否= / 備考=
M032-SC4-1: 合否= / 備考=
M032-SC4-2: 合否= / 備考=
M032-SC4-3: 合否= / 備考=
M032-SC5-1: 合否= / 備考=
M032-SC5-2: 合否= / 備考=
M032-SC5-3: 合否= / 備考=
M032-M030-CW-1: 合否= / 備考=
M032-M030-CW-2: 合否= / 備考=
M032-M030-ED-1: 合否= / 備考=
M032-M030-ED-2: 合否= / 備考=
M032-M030-ED-3: 合否= / 備考=
M032-M030-ED-4: 合否= / 備考=
M032-M030-ED-5: 合否= / 備考=
M032-M031-RG-1: 合否= / 備考=
M032-M031-RG-2: 合否= / 備考=
M032-M031-CF-1: 合否= / 備考=
M032-M031-SS-1: 合否= / 備考=
M032-M031-SS-2: 合否= / 備考=
M032-M031-NT-1: 合否= / 備考=
日付:
Ubuntu の版（/etc/os-release の PRETTY_NAME）:
IBus の版（ibus version）:
GNOME の版（gnome-shell --version）:
リリースの URL:
deb のファイル名:
deb の SHA256SUMS の確かめ（sha256sum -c の結果）:
マスター辞書のパス（/proc の maps）:
PR のコメントの URL:
入れる前の入力ソース:
入れる前のフレームワーク:
外す手順: 入力ソースの一覧が元に戻ったか:
外す手順: パッケージを外したか:
外す手順: 仮想環境を止めたか:
外す手順: ディスクのイメージと ISO と共有フォルダを消したか:
気づいたこと:
```
