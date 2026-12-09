# Gap Review — 1: project Verify

Reviewed HEAD: df137f44f954a87ffd6cf197797442ea5481cae0
Gap verdict: pass
Risk: project Verify
Waves checked: 1, 2, 3, 4, 5, 6, 7

## Checked evidence

- **Check**: `nix build ./libsekka --no-link && nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link && T="$(mktemp -d)" && git archive HEAD libsekka fcitx5-sekka | tar -x -C "$T" && nix build "path:$T/libsekka" --no-link && nix build "path:$T/fcitx5-sekka" --override-input libsekka "path:$T/libsekka" --no-write-lock-file --no-link && rm -rf "$T" && nix develop --command rustc --version | grep -qF 'rustc 1.100.1' && nix develop --command bash -c 'export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check && cargo clippy --offline --target x86_64-pc-windows-msvc --lib --bins --tests -- -D warnings) && (cd windows-sekka && cargo fmt --all --check && cargo clippy --offline --locked --workspace --all-targets -- -D warnings && cargo clippy --offline --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings && cargo test --offline --locked --workspace) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-final)' && git diff --quiet c7bb533020cae5bea93c90f9da203b9482d66161 -- e2e`
- **Observed**: Exit 0; exact stdout and stderr are in the command/commit ledger entry.
- **Reference**: .project/build/verify-ledger.jsonl — df137f44f954a87ffd6cf197797442ea5481cae0, command above

## Finding

- **Found**: Project Verify passed at the reviewed commit.
- **Fix direction**: none
