# Plan — fcitx5-sekka M006（release-0-7-1）

<!-- Quick lane: orchestrator が直接書いた（planner なし）。Executed by /gsd-path-build. -->

Project verify: `export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-final)`
<!-- M005 の Project verify と同じコマンド（SYNTHESIS Settled、INTENT SC3）。worktree の根から
     dev shell の中で実行する。E2E は e2e/conftest.py の隔離だけを通る。 -->

## Config

- max_review_cycles: 3
- wave_budget: none
- review_panel: off
- finding_skeptics: off

## Wave 1 — 版を 0.7.1 にそろえる

Goal: 両サブツリーの版の表記5か所を 0.7.1 にし、fcitx5-sekka が求める libsekka の下限を `sekka>=0.7.1` に上げ、project Verify を通す（T001）。公開ミラーへの push とタグは ship と merge の後の手作業で、この計画に入れない。
Review depth: full

## Intent coverage

| Criterion | Task | Acceptance |
|-----------|------|------------|
| SC1 | T001 | AC1 |
| SC2 | T001 | AC2 |
| SC3 | T001 | AC3 |

## Dependency notes

- なし（1 task）
