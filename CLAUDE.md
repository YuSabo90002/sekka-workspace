@.specify/memory/constitution.md

# sekka-workspace 開発ガイド

Sekka（モードレスのローマ字かな漢字変換）の開発用モノレポ。開発の流れは GSD Path に従う
（`.claude/CLAUDE.md` が `AGENTS.md`・`WORKFLOW.md` を読み込む）。

## 構成

| パス | 中身 |
|---|---|
| `libsekka/` | Rust の変換ライブラリ（状態機械・ローマ字・候補・辞書）と C ABI。公開ミラーあり |
| `fcitx5-sekka/` | C++ の fcitx5 アドオン。`libsekka` を fcitx5 の UI に写す薄い層。公開ミラーあり |
| `e2e/` | 隔離した fcitx5 に DBus で接続する pytest の E2E |
| `tools/` | 公開ミラー用のスクリプト（`tools/mirror.sh`、手順は `PUBLISHING.md`） |
| `.project/` | GSD Path のパイプラインの状態と成果物 |
| `.planning/`・`specs/` | GSD Core・spec-kit 時代の凍結した履歴（書き換えない） |

## コマンド

開発環境は Nix flake の dev shell（`nix develop`）。`SEKKA_PREFIX`（リポジトリ直下の
`.sekka-prefix`）と `PKG_CONFIG_PATH` はその shellHook が設定する。どれもリポジトリの根から
始める。

```sh
# libsekka（Rust）
(cd libsekka && cargo build)
(cd libsekka && cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib)
(cd libsekka && cargo test)
(cd libsekka && cargo clippy --all-targets -- -D warnings)
(cd libsekka && cargo fmt --check)

# fcitx5-sekka（C++、libsekka の cinstall の後）
cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX"
cmake --build fcitx5-sekka/build --parallel
cmake --install fcitx5-sekka/build
ctest --test-dir fcitx5-sekka/build --output-on-failure

# E2E（cmake --install の後）
(cd e2e && pytest)
```

全体の検証は `.project/plan/PLAN.md` の Project verify が正（上の順を一続きにしたもの）。

## E2E の安全

- E2E は `e2e/conftest.py` の隔離ハーネス（自前の dbus-daemon、servicedir なし、専用の
  HOME/XDG、`DISPLAY`・`WAYLAND_DISPLAY` は unset）だけを通して行う。
- `dbus-run-session` は使わない。
- `~/.config/fcitx5` には書き込まない。実デスクトップの fcitx5 の設定に触れない。

## 言語

- 公開サブツリー（`libsekka/`・`fcitx5-sekka/`）内のコードコメントは英語。
- それ以外の文書・`e2e/`・モノレポのコミットメッセージは日本語。
- コミットは Conventional Commits（GSD Path が付ける `build:` などの接頭辞は英語のまま）。
