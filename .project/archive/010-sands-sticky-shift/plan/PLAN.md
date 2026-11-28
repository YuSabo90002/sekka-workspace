# Plan — fcitx5-sekka M010（sands-sticky-shift）

<!-- Quick lane: orchestrator が直接書いた（planner なし）。Executed by /gsd-path-build. -->

Project verify: `nix develop --command rustc --version | grep -qF 'rustc 1.100.1' && nix develop --command bash -c 'export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-final)'`
<!-- M009 と同じ（SYNTHESIS Settled、INTENT SC7）。worktree の根から実行する。E2E は e2e/conftest.py の隔離だけを通る。 -->

## Config

- max_review_cycles: 3
- wave_budget: none
- review_panel: off
- finding_skeptics: off

## Wave 1 — SandS と sticky shift

Goal: libsekka に SandS と sticky shift の状態と設定の C ABI を入れ（T001）、fcitx5-sekka から離し・Shift のビット・設定を渡して、E2E と README で SC1〜SC7 を確かめる（T002）。既定は両方 OFF で、OFF のときの挙動は変えない。
Review depth: full

## Surface contract

### fcitx5 でのキー入力（アプリに確定する文字列） — T002

Criteria: SC1, SC2, SC3, SC4
Entry: Sekka を有効にした入力コンテキストへのキーの押し・離し（隔離 fcitx5 に DBus の `ProcessKeyEvent` で送る。実機ではアプリでのタイピング）
States: 空（何も打っていない）→ Space を押している・sticky の保留（プリエディットに `;`）→ ローマ字の入力中（プリエディット）→ 候補ウィンドウ（Ctrl-J の後）→ 確定（アプリに文字列が入る）。エラーは無い（受け付けない打鍵は今と同じ処理に落ちる）
Walkthrough:
1. 隔離 fcitx5 で `SandS` を true にし、`Space押す → k → Space離す → a n j i → Ctrl-J` を送って「漢字」の候補が出て確定できることを見る（SC1）。
2. Space を単独で押して離し、Space が1つ確定することを見る。Space の押しを5回送ってから離し、Space が1つだけであることを見る（SC2）。
3. `StickyShiftKey` を `semicolon` にし、`; k a n j i → Ctrl-J` で「漢字」、`; ;` で `;` が1つ確定することを見る（SC3）。
4. 既定の設定で既存の E2E を全部流し、Space の長押しと `;` が今と同じであることを見る（SC4）。

### fcitx5 の Sekka の設定（fcitx5-configtool） — T002

Criteria: SC5
Entry: `org.fcitx.Fcitx.Controller1` の `GetConfig`・`SetConfig`（`fcitx://config/addon/sekka`、fcitx5-configtool が使うのと同じ口）
States: 既定（`SandS` は false、`StickyShiftKey` は空）→ 変更後（すぐ効く）。受け付けない sticky のキー（英数字・Space）は OFF と同じ
Walkthrough:
1. `GetConfig` の desc に `SandS` と `StickyShiftKey` が出て、既定が false と空であることを見る。
2. `SetConfig` で `SandS` を true・`StickyShiftKey` を `semicolon` にし、fcitx5 を再起動せずに Walkthrough（キー入力）の1と3の結果になることを見る。
3. `StickyShiftKey` を `a` にし、`a` が今と同じ入力になる（sticky shift が効かない）ことを見る。

### fcitx5-sekka の README — T002

Criteria: SC6
Entry: `fcitx5-sekka/README.md` と `fcitx5-sekka/README.en.md`
States: 両方に同じ内容の節がある
Walkthrough:
1. 両方の README を開き、`SandS`・`StickyShiftKey`・SC1 と SC3 の打鍵の例・E1・E8・E9 の挙動・既定は OFF であることが同じ内容で書かれているのを見る。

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
| E1 | T002 | e2e/test_sands_sticky.py |
| E2 | T002 | e2e/test_sands_sticky.py |
| E3 | T002 | e2e/test_sands_sticky.py |
| E4 | T002 | e2e/test_sands_sticky.py |
| E5 | T002 | e2e/test_sands_sticky.py |
| E6 | T002 | e2e/test_sands_sticky.py |
| E7 | T002 | e2e/test_sands_sticky.py |
| E8 | T002 | e2e/test_sands_sticky.py |
| E9 | T002 | e2e/test_sands_sticky.py |
| E10 | T002 | e2e/test_sands_sticky.py |
| E11 | T002 | e2e/test_sands_sticky.py |
| E12 | T002 | e2e/test_sands_sticky.py |
| E14 | T002 | e2e/test_sands_sticky.py |
| E15 | T002 | e2e/test_sands_sticky.py |

## Dependency notes

- T002 → T001: T002 は T001 が `libsekka/src/capi.rs` に定義する `sekka_context_set_key_options` を `fcitx5-sekka/src/sekka.h` で宣言して呼び、T001 が入れる `is_release`・Shift のビットの解釈に頼る（Interface contract）。T001 が無いと T002 のリンクと E2E が通らない。
