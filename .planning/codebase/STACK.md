---
last_mapped_commit: 6c714f3eea0aecbf9957ffceb2987dabdd43867b
last_mapped_at: 2026-09-19
---
# Technology Stack

**Analysis Date:** 2026-09-19

## Languages

**Primary:**

- Rust 2021 edition - Core conversion engine (`libsekka/`)
- C++ 20 standard - fcitx5 integration module (`fcitx5-sekka/`)

## Runtime

**Environment:**

- Rust native binary (no VM)
- C++ compiled shared library module for fcitx5
- Linux (x86_64-linux primary; platform-agnostic Rust code)

**Package Manager:**

- Cargo (Rust)
  - Lockfile: `libsekka/Cargo.lock` present
- CMake 3.13+ (C++)
- pkg-config for dependency resolution

## Frameworks

**Core:**

- fcitx5 5.0.0+ - Input method framework host (`fcitx5-sekka/` integrates as addon)
- fcitx5::Core C++ library - Provides InputMethodEngine, InputContextProperty, AddonFactory

**Testing:**

- Google Test (GTest) - C++ test framework (`fcitx5-sekka/test/`)
  - Tests run via `ctest` (CMake testing integration)
  - Optional: `cmake -DENABLE_TEST=ON` enables tests

**Build/Dev:**

- CMake 3.13+ - C++ build system
- cargo-c 0.9+ - Rust-to-C FFI tooling (via Nix)
- rust-cbindgen - Automatic C header generation from Rust FFI
- Nix flakes - Development environment management (`flake.nix`)

## Key Dependencies

**Rust (libsekka):**

- sled 0.34 - Embedded key-value database (dictionary storage)
  - Fast, lock-free, ACID-compliant
- strsim 0.11 - String similarity algorithms (fuzzy candidate matching)
- serde 1.x with derive feature - Serialization/deserialization framework
- serde_json 1.x - JSON handling (configuration)
- encoding_rs 0.8 - EUC-JP→UTF-8 decoding for `sekka-dict-tool`（SKK-JISYO.L入力の自動判別、Phase 02.1）
- criterion 0.5 - Benchmarking framework with HTML reports
- tempfile 3.x - Temporary file handling for tests

**C++:**

- Fcitx5::Core (via pkg-config) - Core framework library
- fcitx-utils - Input buffering utilities
- GTest (via Nix gtest package) - Google Test unit testing library

## Build Configuration

**Rust:**

- `libsekka/Cargo.toml` - Workspace root
  - Produces: `cdylib` (C dynamic lib), `staticlib` (static lib), `rlib` (Rust lib)
  - Exports C ABI via `capi.rs`
  - Includes binary: `sekka-dict-tool` (dictionary utility)
  - Benchmarks: `benches/conversion_bench.rs` (criterion-based)

**C++:**

- `fcitx5-sekka/CMakeLists.txt` - Main build configuration
  - Compiler flags: `-Wall -Wextra -Werror` (strict warnings)
  - Links against libsekka via pkg-config
  - Installs module to `FCITX_INSTALL_ADDONDIR`
  - Test executable: `sekka_test` (when `ENABLE_TEST=ON`)

**Code Quality:**

- `libsekka/rustfmt.toml` - Rust code formatting config
- `libsekka/clippy.toml` - Rust linting rules
- `fcitx5-sekka/.clang-format` - C++ code formatting
- `fcitx5-sekka/.clang-tidy` - C++ static analysis

## Development Environment

**Primary:**

- Nix flakes (`flake.nix`) - Hermetic development shell
  - Provides: Rust (via Fenix), CMake, GCC, extra-cmake-modules, pkg-config
  - Includes: gtest, nkf (character encoding tool)
  - Auto-configures: `SEKKA_PREFIX`, `PKG_CONFIG_PATH`

**Manual Setup:**

- `.envrc` - direnv configuration (loads flake environment)
- Requires: `cmake`, `gcc`, `pkg-config`, `cargo`

## Installation & Deployment

**libsekka:**

- Installed via `cargo cinstall --release --prefix="$SEKKA_PREFIX"`
- Produces: `libsekka.so` (or `.dylib`/`.dll` on other platforms)
- Header: Auto-generated from Rust via cbindgen → `sekka.h`

**fcitx5-sekka:**

- Built via CMake standard flow
- Installed to: `$FCITX_INSTALL_ADDONDIR` (fcitx5 addon directory)
- Configuration files: `sekka.conf` (addon metadata, input method config)

## Platform Requirements

**Development:**

- Linux x86_64 (primary target)
- Rust nightly (latest via Fenix)
- CMake 3.13+
- C++ compiler with C++20 support (GCC 10+)
- pkg-config
- fcitx5-devel headers

**Runtime:**

- Linux (any architecture supported by Rust + fcitx5 libraries)
- fcitx5 5.0.0+
- GNU libc

---

*Stack analysis: 2026-09-19*
