---
last_mapped_commit: 6c714f3eea0aecbf9957ffceb2987dabdd43867b
last_mapped_at: 2026-09-19
---
# External Integrations

**Analysis Date:** 2026-09-19

## APIs & External Services

**None detected.**

This project does not integrate with third-party APIs or cloud services. It is a self-contained input method engine that operates entirely offline.

## Data Storage

**Databases:**

- Embedded sled (in-process)
  - No network connectivity
  - ACID-compliant key-value store
  - Files stored in user's local dictionary path
  - Client: Custom Rust bindings (`libsekka/src/dictionary/`)

**File Storage:**

- Local filesystem only
  - Dictionary files: User-provided or bundled
  - Location configured via `sekka.conf` configuration files
  - Path: `FCITX_INSTALL_PKGDATADIR/sekka/dictionary_list`
  - User dictionaries: In-process memory + persistent sled storage

**Caching:**

- In-memory only (within Sekka context session)
- No persistent cache mechanism
- Candidate list cached during input session

## Authentication & Identity

**Auth Provider:**

- None - Self-contained system
- No user accounts or identity management
- No authentication required for operation

## Monitoring & Observability

**Error Tracking:**

- None detected
- No external error reporting service

**Logs:**

- Console output only
- fcitx5 framework handles application logging
- No structured logging library detected

## CI/CD & Deployment

**Hosting:**

- None - Desktop/local application
- Distributed as part of fcitx5 ecosystem

**CI Pipeline:**

- Not detected in this repository
- GitHub Actions workflows: none present (`.github/` directory empty)

## Environment Configuration

**Required env vars:**

- `SEKKA_PREFIX` - Installation prefix for libsekka shared library
  - Set by `flake.nix` shellHook: `$(git-root)/.sekka-prefix`
  - Used by CMake build to locate libsekka via pkg-config
- `PKG_CONFIG_PATH` - Extended for locating sekka.pc
  - Automatically configured in dev shell

**Optional env vars:**

- `ENABLE_TEST` - CMake option (ON/OFF) to build tests (not env var, CMake argument)

**Secrets location:**

- No secrets management
- `.env` files: Not used
- `.envrc`: Minimal (only `use flake`)

## File Paths & Configuration

**Primary Configuration Files:**

- `fcitx5-sekka/src/sekka.conf.in` - Input method configuration template
- `fcitx5-sekka/src/sekka-addon.conf.in.in` - Addon metadata template
- `fcitx5-sekka/data/dictionary_list.in` - Dictionary list manifest

**Runtime Configuration:**

- Installed to fcitx5 config directories via CMake install rules
- Loaded by fcitx5 framework at startup

## Webhooks & Callbacks

**Incoming:**

- None

**Outgoing:**

- None

## Inter-Module Communication

**libsekka ↔ fcitx5-sekka:**

- C FFI (Foreign Function Interface) via `libsekka/src/capi.rs`
- Header auto-generated: `sekka.h` (via cbindgen)
- All communication through C ABI for maximum compatibility

**fcitx5-sekka ↔ fcitx5 Framework:**

- Inherited virtual methods: `fcitx::InputMethodEngine`
- Event handlers: key events, context management
- Output via: `InputBuffer`, candidate display lists

## Dictionary System

**Dictionary Format:**

- Not specified in build config
- Managed by `libsekka/src/dictionary/` module
- Types: File-based dictionary + User dictionary (in sled)
- C API: `sekka_file_dict_new()`, `sekka_user_dict_new()` for loading

**Dictionary Loading:**

- Path: Configured via installation manifest
- Encoding: Specified at load time (C API parameter)
- Multiple dictionaries: Supported via `sekka_context_set_dictionaries()`

## Dependencies & Network

**Internet Access:**

- None required
- All operations offline and local

**Package Dependencies:**

- crates.io (Rust packages): Fetched at build time
- nixpkgs (system packages): Fetched at dev shell setup
- No runtime package dependencies after installation

---

*Integration audit: 2026-09-19*
