# Plan — fcitx5-sekka M020（fcitx5-sekka-0-12-1）

<!-- Quick lane: orchestrator が直接書いた（planner なし）。Executed by /gsd-path-build. -->

Project verify: `nix build ./libsekka --no-link && nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link && T="$(mktemp -d)" && git archive HEAD libsekka fcitx5-sekka | tar -x -C "$T" && nix build "path:$T/libsekka" --no-link && nix build "path:$T/fcitx5-sekka" --override-input libsekka "path:$T/libsekka" --no-write-lock-file --no-link && rm -rf "$T" && nix develop --command rustc --version | grep -qF 'rustc 1.100.1' && nix develop --command bash -c 'export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-final)'`
<!-- M019 と同じ（SYNTHESIS Settled、INTENT SC4）。worktree の根から一般ユーザーで実行する。E2E は e2e/conftest.py の隔離ハーネスだけを通る。deb/rpm のコンテナのビルドは入れない（INTENT Constraints）。lock のとおりの nix build は T001 の Verify が確かめる（INTENT SC2）。 -->

## Config

- max_review_cycles: 3
- wave_budget: none
- review_panel: off
- finding_skeptics: off

## Wave 1 — fcitx5-sekka 0.12.1

Goal: fcitx5-sekka の版を 0.12.1（下限 `sekka>=0.12.1`、`flake.nix` のタグ `v0.12.1`、metainfo に 0.12.1 の行）にし、`flake.lock` を公開 libsekka `v0.12.1` で作り直して、merge の後に fcitx5-sekka `v0.12.1` として公開できる状態にする（T001、DOCS-AUDIT #42〜#44 の fix-code）。コードは変えない。
Review depth: full

## Intent coverage

| Criterion | Task | Acceptance |
|-----------|------|------------|
| SC1 | T001 | AC1 |
| SC2 | T001 | AC2 |
| SC3 | T001 | AC3 |
| SC4 | T001 | AC4 |

## Held-out checks

| Edge | Task | Test |
|------|------|------|

## Dependency notes

- None
