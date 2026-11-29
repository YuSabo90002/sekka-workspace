# Plan — fcitx5-sekka M013（candidate-window-paging）

<!-- Quick lane: orchestrator が直接書いた（planner なし）。Executed by /gsd-path-build. -->

Project verify: `nix develop --command rustc --version | grep -qF 'rustc 1.100.1' && nix develop --command bash -c 'export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-final)'`
<!-- M012 と同じ（SYNTHESIS Settled、INTENT SC7）。worktree の根から実行する。E2E は e2e/conftest.py の隔離だけを通る。 -->

## Config

- max_review_cycles: 3
- wave_budget: none
- review_panel: off
- finding_skeptics: off

## Wave 1 — 候補ウィンドウのページ送りとラベル

Goal: libsekka の選び直しを、Enter で確定と改行・ページ送り・ラベルのキーでの確定にし、選ぶキーを渡す C ABI と版 0.10.0 を入れ（T001）、fcitx5-sekka に設定 `SelectionKeys`・`CandidateLayout` とラベル・ページ・並びの表示と版 0.10.0 を入れて、GoogleTest・E2E・README で SC1〜SC7 を確かめる（T002）。候補ウィンドウの外のキーの動きは変えない。
Review depth: full

## Surface contract

### キー入力（fcitx5 の候補ウィンドウ・プリエディット・アプリに確定する文字列） — T002

Criteria: SC1, SC2, SC3
Entry: Sekka を有効にした入力コンテキストへのキーの押し（隔離 fcitx5 に DBus の `ProcessKeyEvent` で送る。実機ではアプリでのタイピング）、フル辞書（SKK-JISYO.L 由来）
States: ローマ字の入力中 → 第1候補の表示（Ctrl-J の後）→ 候補ウィンドウ（もう一度 Ctrl-J、1ページ目・ラベル付き）→ 次・前のページ → 確定（ラベルのキー＝改行なし、Enter＝改行あり）。候補の無い位置のラベルは何もしない（エラーは無い）
Walkthrough:
1. 候補が8件以上ある読みで Ctrl-J を2回押し、候補ウィンドウに `a s d f j k l` のラベル付きで7件出るのを見る。Ctrl-J・Ctrl-N で次のページ、Ctrl-P で前のページ、最後の次は最初へ戻るのを見る（SC2・SC3）。
2. `d` を押し、そのページの3番目が確定して改行が入らないのを見る（SC2）。
3. もう一度開いて Enter を押し、選んでいる候補が確定して Enter が転送される（改行）のを見る。Ctrl-M も同じ（SC1）。
4. 候補ウィンドウの外で `a`・`1`・Ctrl-N・Ctrl-P・Enter が今と同じことを見る（SC2）。

### fcitx5 の設定画面（`SelectionKeys`・`CandidateLayout`） — T002

Criteria: SC4
Entry: `org.fcitx.Fcitx.Controller1` の `GetConfig`・`SetConfig`（`fcitx://config/addon/sekka`、fcitx5-configtool が使うのと同じ口）
States: 既定（中段・縦）→ 変更後（再起動なしで次に開く候補ウィンドウから効く）
Walkthrough:
1. `GetConfig` の desc に `SelectionKeys`・`CandidateLayout` が出て既定が中段・縦であることを見る。
2. `SetConfig` で `SelectionKeys` を数字にし、次に開いた候補ウィンドウが `1 … 9 0` のラベルで10件ずつになり、`3` で3番目が確定するのを見る。
3. `CandidateLayout` を横にし、次に開いた候補ウィンドウの並びが横になるのを見る。

### README（日本語・英語） — T002

Criteria: SC5
Entry: `fcitx5-sekka/README.md` と `fcitx5-sekka/README.en.md`
States: 両方に同じ内容の選び直しのキーの表と設定の表の行がある
Walkthrough:
1. 両方の README を開き、選び直しのキーの表（ページ送り・ラベルのキー・Enter の確定と改行）と本文が SC1〜SC3 に合い、数字キーの番号選択が無いという記述が消え、設定の表に `SelectionKeys`・`CandidateLayout` の行があるのを見る。

## Intent coverage

| Criterion | Task | Acceptance |
|-----------|------|------------|
| SC1 | T002 | AC1 |
| SC2 | T002 | AC2 |
| SC3 | T002 | AC3 |
| SC4 | T002 | AC4 |
| SC5 | T002 | AC5 |
| SC6 | T002 | AC6 |
| SC7 | T002 | AC7 |

## Held-out checks

| Edge | Task | Test |
|------|------|------|

## Dependency notes

- T002 → T001: T002 は T001 が `libsekka/src/capi.rs` に定義する `sekka_context_set_selection_keys` を `fcitx5-sekka/src/sekka.h` で宣言して呼び、T001 の選び直しの動き（ページ送り・ラベルのキー・Enter の転送）と libsekka 0.10.0（`pkg_check_modules(... sekka>=0.10.0)`）に頼る（Interface contract）。T001 が無いと T002 の configure・リンク・E2E が通らない。
