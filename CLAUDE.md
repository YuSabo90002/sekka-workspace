@.specify/memory/constitution.md

# sekka-workspace 開発ガイド

Sekka（モードレスのローマ字かな漢字変換）の開発用モノレポ。開発の流れは GSD Path に従う
（`.claude/CLAUDE.md` が `AGENTS.md`・`WORKFLOW.md` を読み込む）。

## 構成

| パス | 中身 |
|---|---|
| `libsekka/` | Rust の変換ライブラリ（状態機械・ローマ字・候補・辞書）と C ABI。公開ミラーあり |
| `fcitx5-sekka/` | C++ の fcitx5 アドオン。`libsekka` を fcitx5 の UI に写す薄い層。公開ミラーあり |
| `windows-sekka/` | Rust の Windows 版（x64 と x86 の TSF の TIP と辞書サーバ）。`libsekka` を rlib でリンクする。Windows のビルドとテストは GitHub Actions の `windows-latest`。公開ミラーあり |
| `ibus-sekka/` | Rust の IBus のエンジン。zbus で IBus の DBus を直接話し、`libsekka` を rlib でリンクする。公開ミラーあり |
| `e2e/` | 隔離した fcitx5 に DBus で接続する pytest の E2E。`pytest-xdist` で並列、時間・メモリの計測（`serial`）だけ1つずつ |
| `e2e-ibus/` | 隔離した ibus-daemon に DBus で接続する pytest の E2E。テストごとに自前の dbus-daemon と ibus-daemon、`pytest-xdist` で並列 |
| `tools/` | 公開ミラー用のスクリプト（`tools/mirror.sh`、手順は `PUBLISHING.md`）・版上げ（`bump_version.py`）・コミット件名の判定（`commitlint.py`） |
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
# （serial は時間・メモリの計測。ほかと並列に走らせず、後から1つずつ走らせる）
(cd e2e && pytest -n auto --dist worksteal -m "not serial")
(cd e2e && pytest -m serial)

# windows-sekka（手元での確かめ。合否は Windows の CI（windows-latest）が正）
(cd windows-sekka && cargo test --workspace)
(cd windows-sekka && cargo clippy --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings)

# ibus-sekka（Rust）
(cd ibus-sekka && cargo build --release --locked)
(cd ibus-sekka && cargo test --locked)
(cd ibus-sekka && cargo clippy --locked --all-targets -- -D warnings)
(cd ibus-sekka && cargo fmt --check)

# IBus の E2E（上の ibus-sekka の build と、辞書を作る sekka-dict-tool の build の後）
(cd libsekka && cargo build --release --bin sekka-dict-tool)
(cd e2e-ibus && pytest -n auto)
```

IBus の E2E のハーネスは `ibus-sekka/target/release/ibus-engine-sekka` と
`libsekka/target/release/sekka-dict-tool` を使い、無ければ skip でなく失敗にする。

全体の検証は、現在の milestone の `.project/plan/PLAN.md` の Project verify が正（上の順を
一続きにしたもの）。計画の無い期間（出荷後から次の計画まで）は、直近に出荷した milestone の
`.project/archive/<NNN>-<slug>/plan/PLAN.md` の Project verify を参照する。

版上げ（`tools/` にあり公開しない。書き換えたファイルを出すだけで、コミット・push・タグはしない）:

```sh
python3 tools/bump_version.py libsekka <X.Y.Z>
python3 tools/bump_version.py fcitx5-sekka [<X.Y.Z>] [--libsekka <X.Y.Z>] [--date YYYY-MM-DD]
python3 tools/bump_version.py windows-sekka [<X.Y.Z>] [--libsekka <X.Y.Z>]
```

版上げは機能の milestone の最後の task で行い、版上げだけの milestone は作らない。版の運用・
公開の途中で `flake.lock` を PR で入れ直す手順は `PUBLISHING.md` に書いてある。

## E2E の安全

- E2E は `e2e/conftest.py` の隔離ハーネス（自前の dbus-daemon、servicedir なし、専用の
  HOME/XDG、`DISPLAY`・`WAYLAND_DISPLAY` は unset）だけを通して行う。
- `dbus-run-session` は使わない。
- `~/.config/fcitx5` には書き込まない。実デスクトップの fcitx5 の設定に触れない。
- IBus の E2E は `e2e-ibus/conftest.py` の隔離ハーネス（テストごとに自前の dbus-daemon と
  ibus-daemon、専用の HOME/XDG、`DISPLAY`・`WAYLAND_DISPLAY` は unset）だけを通して行う。
- `ibus-daemon --replace` は使わない。`~/.config/ibus`・dconf・動いている ibus-daemon に触れない。

## 言語

- 公開サブツリー（`libsekka/`・`fcitx5-sekka/`・`windows-sekka/`・`ibus-sekka/`）内のコードコメントは英語。
- それ以外の文書・`e2e/`・モノレポのコミットメッセージは日本語。
- コミットは Conventional Commits（GSD Path が付ける `build:` などの接頭辞は英語のまま）。
  例外として、GSD Path の件名 `T###:`（`T` に数字ちょうど3桁）・`plan:`・`ship:`・`integrate:`・
  `roadmap:`・`attest:` も通る。判定は `tools/commitlint.py` の1か所にあり、ルート CI の commitlint ジョブが呼ぶ。
- 公開ミラーに出るメッセージは、2026-12-14 からモノレポの日本語のメッセージをそのまま使う。
  差し替えたいコミットだけ `tools/mirror.sh --messages <dir>` で渡す（`PUBLISHING.md`）。
