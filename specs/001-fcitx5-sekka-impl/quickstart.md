# クイックスタート: fcitx5-sekka

**ブランチ**: `001-fcitx5-sekka-impl`
**作成日**: 2026-03-03

## 前提条件

- Linux（X11またはWayland）
- fcitx5がインストール済み
- Rust toolchain（cargo, rustc）
- cargo-c（`cargo install cargo-c`）
- cbindgen（`cargo install cbindgen`）
- CMake 3.13以上
- C++20対応コンパイラ（GCC 10+またはClang 10+）
- pkg-config
- SKK-JISYO.L（辞書ソース）

## ビルド手順

### 1. libsekkaのビルドとインストール

```bash
cd libsekka/

# 辞書を生成する（SKK-JISYOから変換）
cargo run --bin sekka-dict-tool -- \
    convert /usr/share/skk/SKK-JISYO.L \
    --output /tmp/sekka-dict.db

# ライブラリをビルド
cargo cbuild --release

# システムにインストール（pkg-configファイルも生成される）
sudo cargo cinstall --release --prefix=/usr
```

開発時はシステムに入れず、リポジトリ内の `.sekka-prefix/` にインストールする。
`nix develop`（direnv）の shellHook が `SEKKA_PREFIX` と `PKG_CONFIG_PATH` を設定する。

```bash
cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib
```

### 2. fcitx5-sekkaのビルドとインストール

```bash
cd fcitx5-sekka/
mkdir build && cd build

cmake .. \
    -DCMAKE_INSTALL_PREFIX=/usr \
    -DENABLE_TEST=ON

cmake --build .

# テスト実行
ctest --test-dir .

# インストール
sudo cmake --install .
```

### 3. 辞書の配置

マスター辞書は設定なしで探索される（探索順は fcitx5-sekka の README「辞書の探索」を
参照）。書き込み不可（0444）のまま置くこと。書き込み可能な辞書はロードを拒否される。

```bash
# システム全体に置く場合
sudo install -D -m 0444 /tmp/sekka-dict.db /usr/share/fcitx5/sekka/master-dict.db

# 自分のユーザーだけで使う場合（システムの辞書より優先される）
install -D -m 0444 /tmp/sekka-dict.db "${XDG_DATA_HOME:-$HOME/.local/share}/fcitx5/sekka/master-dict.db"
```

`/usr/share` を持たない環境では、`XDG_DATA_DIRS` に載っている prefix の
`share/fcitx5/sekka/` に置けば見つかる。

### 4. fcitx5で有効化

```bash
# fcitx5を再起動
fcitx5 -r

# 設定画面で「Sekka」を入力メソッドに追加
fcitx5-configtool
```

## 使い方

1. テキストエディタ等のアプリケーションを開く
2. fcitx5でSekka入力メソッドに切り替える
3. ローマ字を入力する（例: "Nihongo"）
4. **Ctrl-J** を押して変換を実行する
5. 候補が表示されたら **Space/n** で次候補、**x/p** で前候補
6. **Enter** で確定、**Esc** でキャンセル

### 大文字による変換制御

| 入力パターン | 変換結果 | 説明 |
|-------------|---------|------|
| `nihongo` + Ctrl-J | にほんご | 全小文字→ひらがな |
| `Nihongo` + Ctrl-J | 日本語 | 先頭大文字→漢字変換 |
| `kanJi` + Ctrl-J | 感じ | 途中大文字→送り仮名付き |
| `OkonaU` + Ctrl-J | 行う | 送り仮名マーカー |

## テスト実行

```bash
# libsekkaのRustテスト
cd libsekka/
cargo test

# fcitx5-sekkaのC++テスト
cd fcitx5-sekka/build/
ctest
```

## トラブルシューティング

- **辞書が見つからない**: 通知に探した場所が並ぶので、そのどこかに
  `sekka/master-dict.db`があるか確認する。設定で辞書パスを明示している
  場合は、そのパスだけが使われる
- **辞書を拒否したという通知が出る**: 辞書ファイルが実行ユーザーから
  書き込み可能になっているので、`chmod 444`で書き込み不可にする
- **pkg-config検出失敗**: `pkg-config --libs sekka`が正しく出力されるか
  確認する。`PKG_CONFIG_PATH`の設定が必要な場合がある
- **fcitx5に表示されない**: `fcitx5 -r`で再起動し、
  `/usr/share/fcitx5/addon/sekka.conf`の存在を確認する
