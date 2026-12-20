# Gap Review — 1: project Verify

Reviewed HEAD: b0060bd4c871b578383a57f13ee06903ced9640f
Gap verdict: pass
Risk: project Verify
Waves checked: 1, 2, 3

## Checked evidence

- **Check**: `nix build ./libsekka --no-link && nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link && nix build .#ibus-sekka-dev --no-link && nix eval --raw .#nixosConfigurations.ibus-sekka-manual-check.config.system.build.vm.drvPath && nix develop --command rustc --version | grep -qF 'rustc 1.100.1' && nix develop --command bash -c 'set -e && export SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && command -v ibus-daemon && python3 -c "import xdist" && ls "$(rustc --print sysroot)/lib/rustlib" | grep -qx i686-pc-windows-msvc && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build && cargo build --release --bin sekka-dict-tool && cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test && cargo clippy --all-targets -- -D warnings && cargo fmt --check && cargo clippy --target x86_64-pc-windows-msvc --lib --bins --tests -- -D warnings) && cc -std=c11 -Wall -Wextra -Werror -fsyntax-only -I"$SEKKA_PREFIX/include" libsekka/tests/c/header_check.c && (cd windows-sekka && cargo fmt --all --check && cargo clippy --locked --workspace --all-targets -- -D warnings && cargo clippy --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings && cargo clippy --locked -p sekka-tip --lib --target i686-pc-windows-msvc -- -D warnings && cargo clippy --locked -p sekka-imm-probe --bins --tests --target i686-pc-windows-msvc -- -D warnings && cargo test --locked --workspace) && (cd ibus-sekka && cargo fmt --check && cargo clippy --locked --all-targets -- -D warnings && cargo build --release --locked && cargo test --locked) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-final) && (cd e2e-ibus && python3 -m pytest -p no:cacheprovider -n auto -rA)' && git diff --quiet ed0b3afb12b25ebfccf20524ea0cbdee026aba71 -- e2e .github/ci/e2e.sh fcitx5-sekka/src fcitx5-sekka/test libsekka/src libsekka/Cargo.toml libsekka/Cargo.lock windows-sekka ":(exclude)windows-sekka/docs"`
- **Observed**: Exit 0; exact stdout and stderr are in the command/commit ledger entry.
- **Reference**: .project/build/verify-ledger.jsonl — b0060bd4c871b578383a57f13ee06903ced9640f, command above

## Finding

- **Found**: Project Verify passed at the reviewed commit.
- **Fix direction**: none
