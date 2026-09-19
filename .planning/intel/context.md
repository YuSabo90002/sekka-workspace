# Context (from DOCs)

Both DOC-classified documents in this ingest batch come from `specs/001-fcitx5-sekka-impl/`. Note (per classifier): both live under a `specs/` path — a SPEC-path heuristic — but were classified as DOC because their content signals (prose-heavy, procedural/checklist structure) dominated the path heuristic.

## 前提条件（ビルド環境）
- source: specs/001-fcitx5-sekka-impl/quickstart.md
- Linux（X11またはWayland）、fcitx5がインストール済み、Rust toolchain（cargo, rustc）、cargo-c（`cargo install cargo-c`）、cbindgen（`cargo install cbindgen`）、CMake 3.13以上、C++20対応コンパイラ（GCC 10+またはClang 10+）、pkg-config、SKK-JISYO.L（辞書ソース）。

## ビルド手順
- source: specs/001-fcitx5-sekka-impl/quickstart.md
- 1. libsekkaのビルドとインストール: `cd libsekka/`、`cargo run --bin sekka-dict-tool -- convert /usr/share/skk/SKK-JISYO.L --output /tmp/sekka-dict.db`（辞書生成）、`cargo cbuild --release`、`sudo cargo cinstall --release --prefix=/usr`（pkg-configファイルも生成）。開発時はシステムに入れず `.sekka-prefix/` にインストール。`nix develop`（direnv）の shellHook が `SEKKA_PREFIX` と `PKG_CONFIG_PATH` を設定。`cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib`。
- 2. fcitx5-sekkaのビルドとインストール: `cd fcitx5-sekka/`、`mkdir build && cd build`、`cmake .. -DCMAKE_INSTALL_PREFIX=/usr -DENABLE_TEST=ON`、`cmake --build .`、`ctest --test-dir .`、`sudo cmake --install .`。
- 3. 辞書の配置: `sudo mkdir -p /usr/share/fcitx5/sekka/`、`sudo cp /tmp/sekka-dict.db /usr/share/fcitx5/sekka/master-dict.db`。
- 4. fcitx5で有効化: `fcitx5 -r`（再起動）、`fcitx5-configtool`（設定画面で「Sekka」を入力メソッドに追加）。

## 使い方
- source: specs/001-fcitx5-sekka-impl/quickstart.md
- テキストエディタ等のアプリケーションを開く→fcitx5でSekka入力メソッドに切り替える→ローマ字を入力する（例: "Nihongo"）→Ctrl-Jを押して変換を実行する→候補が表示されたらSpace/nで次候補、x/pで前候補→Enterで確定、Escでキャンセル。
- 大文字による変換制御の例: `nihongo`+Ctrl-J→にほんご（全小文字→ひらがな）、`Nihongo`+Ctrl-J→日本語（先頭大文字→漢字変換）、`kanJi`+Ctrl-J→感じ（途中大文字→送り仮名付き）、`OkonaU`+Ctrl-J→行う（送り仮名マーカー）。

## テスト実行
- source: specs/001-fcitx5-sekka-impl/quickstart.md
- libsekkaのRustテスト: `cd libsekka/`、`cargo test`。fcitx5-sekkaのC++テスト: `cd fcitx5-sekka/build/`、`ctest`。

## トラブルシューティング
- source: specs/001-fcitx5-sekka-impl/quickstart.md
- 辞書が見つからない: `/usr/share/fcitx5/sekka/`にマスター辞書が存在するか確認する。
- pkg-config検出失敗: `pkg-config --libs sekka`が正しく出力されるか確認する。`PKG_CONFIG_PATH`の設定が必要な場合がある。
- fcitx5に表示されない: `fcitx5 -r`で再起動し、`/usr/share/fcitx5/addon/sekka.conf`の存在を確認する。

## 仕様書品質チェックリスト結果
- source: specs/001-fcitx5-sekka-impl/checklists/requirements.md
- 目的: 仕様書（spec.md）の完全性と品質を計画フェーズ前に検証する。最終更新: 2026-03-03（clarify後再検証）。
- コンテンツ品質: [x] 実装詳細が含まれていない、[x] ユーザー価値とビジネスニーズに焦点、[x] 非技術的な関係者にも理解可能、[x] すべての必須セクションが完成。
- 要件の完全性: [x] [NEEDS CLARIFICATION]マーカーが残っていない、[x] 要件がテスト可能で曖昧さがない、[x] 成功基準が測定可能、[x] 成功基準が技術非依存、[x] すべての受け入れシナリオが定義、[x] エッジケースが特定、[x] スコープが明確、[x] 依存関係と前提事項が特定。
- 機能の準備状況: [x] すべての機能要件に明確な受け入れ基準、[x] ユーザーシナリオが主要フローをカバー、[x] 成功基準で定義された測定可能な成果を機能が満たす、[x] 仕様に実装詳細が漏れていない。
- 備考: すべての項目が通過。clarifyセッションで5件の明確化を実施済み。仕様書は `/speckit.plan` に進む準備完了。
