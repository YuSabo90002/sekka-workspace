# Plan — fcitx5-sekka M018（release-prep-0-12-0）

<!-- Quick lane: orchestrator が直接書いた（planner なし）。Executed by /gsd-path-build. -->

Project verify: `nix build ./libsekka --no-link && nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link && T="$(mktemp -d)" && git archive HEAD libsekka fcitx5-sekka | tar -x -C "$T" && nix build "path:$T/libsekka" --no-link && nix build "path:$T/fcitx5-sekka" --override-input libsekka "path:$T/libsekka" --no-write-lock-file --no-link && rm -rf "$T" && nix develop --command rustc --version | grep -qF 'rustc 1.100.1' && nix develop --command bash -c 'export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-final)'`
<!-- M017 と同じ（SYNTHESIS Settled、INTENT SC6）。worktree の根から一般ユーザーで実行する。E2E は e2e/conftest.py の隔離ハーネスだけを通る。deb/rpm のコンテナのビルド（.github/ci/packages.sh）は T002 の Verify の記録を証拠にし、ここには入れない（INTENT Constraints）。 -->

## Config

- max_review_cycles: 3
- wave_budget: none
- review_panel: off
- finding_skeptics: off

## Wave 1 — ユーザー辞書のロック待ちと、配布の準備

Goal: libsekka がユーザー辞書を開くとき、sled のロックが外れるのを上限 1 秒で待つようにし、閉じた直後に開き直すテストが断続的に落ちないようにする（T001、DOCS-AUDIT #40）。.deb のファイル名から `~` を外して文書・テストを合わせ、公開 libsekka v0.12.0 で `fcitx5-sekka/flake.lock` を作る（T002、DOCS-AUDIT #31〜#36）。版・C ABI・変換の挙動は変えない。
Review depth: full

## Intent coverage

| Criterion | Task | Acceptance |
|-----------|------|------------|
| SC1 | T001 | AC1 |
| SC2 | T001 | AC2 |
| SC3 | T002 | AC1 |
| SC4 | T002 | AC2 |
| SC5 | T002 | AC3 |
| SC6 | T001 | AC3 |

## Held-out checks

| Edge | Task | Test |
|------|------|------|

## Dependency notes

- None
