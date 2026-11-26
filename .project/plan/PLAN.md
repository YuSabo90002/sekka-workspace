# Plan — fcitx5-sekka M002（release-0-7-0-prep）

<!-- Written by the planner role. Executed wave-by-wave by /gsd-path-build. -->

Project verify: `export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-final)`

## Config

- max_review_cycles: 3
- wave_budget: none
- review_panel: off
- finding_skeptics: off

## Wave 1 — 0.7.0 リリースの準備

Goal: 公開用の英語メッセージを渡せる mirror.sh、Path の件名を通す commitlint、裁定どおりの文書をそろえ、その上で版を 0.7.0 にして project Verify を通す。mirror.sh のテストが一時リポジトリで回らなければ、テストの置き方を見直す。
Review depth: full

## Surface contract

### tools/mirror.sh（開発者が打つ公開ミラー用コマンド） — T001

Criteria: SC1
Entry: リポジトリの根で `tools/mirror.sh <prefix> [--messages <dir>] [--push]` を打つ。`tools/tests/test_mirror.py` が一時リポジトリ（`libsekka/` サブツリー、`pub/libsekka` ブランチ、`mirror/libsekka` タグ、bare の `libsekka-public` remote）に対して同じコマンドを subprocess で実行する。
States: empty — 再生するコミットが無いとき「nothing new to replay」を出して 0 で終わり、`pub/<prefix>` は変わらない。loading — 該当なし（同期的に終わる）。error — 指定の無い非 ASCII メッセージか空のメッセージファイルがあると、該当 SHA を出して 0 以外で終わり、`pub/<prefix>` は変わらない。success — 指定ファイルのメッセージ（無ければ元の ASCII メッセージ）で再生し、author 名・メール・日時は元のまま。`--push` のときだけ remote の master が進む。
Walkthrough:
1. T001 の Verify の記録された出力で、`tools/tests/test_mirror.py` の全テストが passed で skip が無いことを見る。
2. `test_mirror.py` を読み、E1（非 ASCII で停止）、E2（空ファイルで停止）、E3（停止時に `pub/<prefix>` 不変）、E4（ASCII は元のまま）、E5（2回目は再生なし）、`--push` なしで remote が動かないこと、author 情報が保たれることを assert していることを確かめる。
3. `tools/mirror.sh` の usage 行と PUBLISHING.md の手順が同じ引数の形を書いていることを読んで確かめる。

## Intent coverage

| Criterion | Task | Acceptance |
|-----------|------|------------|
| SC1 | T001 | AC1 |
| SC2 | T001 | AC2 |
| SC3 | T002 | AC1 |
| SC4 | T001 | AC3 |
| SC5 | T002 | AC2 |

## Held-out checks

| Edge | Task | Test |
|------|------|------|
| E1 | T001 | tools/tests/test_mirror.py |
| E2 | T001 | tools/tests/test_mirror.py |
| E4 | T001 | tools/tests/test_mirror.py |
| E5 | T001 | tools/tests/test_mirror.py |
| E6 | T001 | tools/tests/test_commitlint.py |

## Dependency notes

- T002 → T001: T002 の Verify は SC5 の project Verify を含み、その中の `python3 -m pytest -p no:cacheprovider tools/tests` は T001 が足す `tools/tests/` が着地していないと失敗する（Interface contract の `tools/tests/`）。レビューでは T002 の base が T001 の landing を含むことで確かめられる。
