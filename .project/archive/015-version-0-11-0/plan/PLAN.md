# Plan — fcitx5-sekka M015（version-0-11-0）

<!-- Quick lane: orchestrator が直接書いた（planner なし）。Executed by /gsd-path-build. -->

Project verify: `nix develop --command rustc --version | grep -qF 'rustc 1.100.1' && nix develop --command bash -c 'export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-final)'`
<!-- M014 と同じ（SYNTHESIS Settled、INTENT SC5）。worktree の根から実行する。E2E は e2e/conftest.py の隔離だけを通る。 -->

## Config

- max_review_cycles: 3
- wave_budget: none
- review_panel: off
- finding_skeptics: off

## Wave 1 — 版を 0.11.0 にそろえ、libsekka README の本家準拠の文を直す

Goal: libsekka と fcitx5-sekka の版を 0.11.0 にし、fcitx5-sekka の CI 用の版の行と libsekka の下限を 0.11.0 に上げ、metainfo に 0.11.0 の `<release>` を足し、libsekka README 日英の「挙動は本家に準拠」の1文を直す（T001、DOCS-AUDIT #15・#16）。コードと挙動は変えない。
Review depth: full

## Intent coverage

| Criterion | Task | Acceptance |
|-----------|------|------------|
| SC1 | T001 | AC1 |
| SC2 | T001 | AC2 |
| SC3 | T001 | AC3 |
| SC4 | T001 | AC4 |
| SC5 | T001 | AC5 |

## Held-out checks

| Edge | Task | Test |
|------|------|------|

## Dependency notes

- None
