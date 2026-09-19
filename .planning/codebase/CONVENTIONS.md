---
last_mapped_commit: 6c714f3eea0aecbf9957ffceb2987dabdd43867b
last_mapped_at: 2026-09-19
---
# Coding Conventions

**Analysis Date:** 2026-09-19

## Naming Patterns

**Files:**

- Module files: `snake_case.rs` - Example: `romaji.rs`, `file_dict.rs`, `user_dict.rs`
- Binary files: `snake_case.rs` in `bin/` directory - Example: `sekka-dict-tool.rs`
- Test modules: Inline within source files in `#[cfg(test)] mod tests {}`

**Functions:**

- All public and private functions: `snake_case` - Examples: `jaro_winkler_similarity()`, `fuzzy_search()`, `analyze_input()`, `process_key()`, `record_selection()`
- Builder/fluent methods: `with_*` pattern for chainable setters - Examples: `with_annotation()`, `with_frequency()` in `DictEntry`

**Variables:**

- Local bindings and parameters: `snake_case` - Examples: `romaji_buffer`, `preedit`, `candidate_index`, `threshold`, `max_index`
- Loop variables: `snake_case` - Example: `for (i, rule) in rules.iter().enumerate()`
- Buffer/collection names: Descriptive with semantic suffix - Examples: `matches`, `results`, `candidates`, `entries`

**Types:**

- Structs: `PascalCase` - Examples: `RomajiConverter`, `SekkaContext`, `Candidate`, `DictEntry`, `FileDict`, `UserDict`, `FuzzySearchConfig`, `FuzzyMatch`
- Enums: `PascalCase` - Examples: `ConversionMode`, `CandidateKind`, `DictionaryMode`, `DictError`, `ConversionState`
- Enum variants: `PascalCase` - Examples: `CandidateKind::Kanji`, `ConversionMode::HiraganaOnly`, `DictError::NotFound`
- Type aliases: `PascalCase` (if defined)

## Code Style

**Formatting:**

- Tool: `rustfmt` via `rustfmt.toml` in `libsekka/`
- Max line width: 100 characters
- Tab spaces: 4
- Use field init shorthand: enabled (`use_field_init_shorthand = true`)
- Use try shorthand: enabled (`use_try_shorthand = true`)
- Edition: 2021

**Linting:**

- Tool: Clippy
- Minimum Rust version: 1.70.0 (from `clippy.toml`)
- Run via: `cargo clippy` (implicit in build checks)

**Blank Lines:**

- Between module declarations and items: one blank line
- Between function/impl block definitions: one blank line
- Within functions: sparingly, grouping related statements

## Import Organization

**Order:**

1. Standard library imports (`std::*`)
2. External crate imports (`serde::`, `sled::`, `strsim::`, `criterion::`)
3. Internal module imports (`crate::*`)
4. Conditional compilation blocks (`#[cfg(...)]`)

**Examples from codebase:**

From `libsekka/src/context.rs`:

```rust
use crate::candidate::{
    build_candidates, hiragana_candidate, katakana_candidate, sort_candidates, Candidate,
};
use crate::conversion::{analyze_input, split_okuri, ConversionMode};
use std::sync::Arc;

use crate::dictionary::Dictionary;
use crate::fuzzy::{fuzzy_search, FuzzySearchConfig};
use crate::romaji::RomajiConverter;
```

From `libsekka/src/dictionary/file_dict.rs`:

```rust
use std::path::{Path, PathBuf};

use crate::dictionary::{DictEntry, DictError, Dictionary, DictionaryMode};
```

**Path Aliases:**

- No aliases defined in current codebase; use `crate::` prefix for all internal paths

## Error Handling

**Pattern - Custom Error Types:**

- Define enum with all possible error variants - Example from `libsekka/src/dictionary/mod.rs`:

```rust
#[derive(Debug)]
pub enum DictError {
    NotFound(PathBuf),
    IoError(std::io::Error),
    BackendError(sled::Error),
    SerializationError(String),
    ReadOnlyViolation,
}
```

**Pattern - Error Trait Implementations:**

1. Implement `std::fmt::Display`:

```rust
impl fmt::Display for DictError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            DictError::NotFound(path) => write!(f, "辞書が見つかりません: {}", path.display()),
            // ... other variants
        }
    }
}
```

2. Implement `std::error::Error` with optional source:

```rust
impl std::error::Error for DictError {
    fn source(&self) -> Option<&(dyn std::error::Error + 'static)> {
        match self {
            DictError::IoError(e) => Some(e),
            DictError::BackendError(e) => Some(e),
            _ => None,
        }
    }
}
```

3. Implement `From<T>` for conversions:

```rust
impl From<std::io::Error> for DictError {
    fn from(e: std::io::Error) -> Self {
        DictError::IoError(e)
    }
}
```

**Pattern - Return Types:**

- Use `Result<T, CustomError>` for fallible operations
- Examples: `fn open(path: impl AsRef<Path>) -> Result<Self, DictError>`
- Use `Option<T>` for optional values without error context - Example: `pub fn poll_output(&mut self) -> Option<String>`

**Pattern - Error Messages:**

- Include Japanese and English descriptions where helpful - Example: `"辞書が見つかりません: {}"` (not found: {})
- Provide context about what failed
- Use `?` operator to propagate errors - Example: `self.db.flush()?;`

## Logging

**Framework:** Console output via `println!` or similar (no centralized logging framework detected)

**Patterns:**

- No explicit logging patterns found in source code; library is intended to be used as a component

## Comments

**When to Comment:**

- Module-level documentation: Always - Example: `//! ローマ字かな変換の状態機械`
- Function/method documentation: Always - Example: `/// 一文字を入力し、確定したかな文字列のリストを返す`
- Complex logic: When algorithm is non-obvious - Example: Jaro-Winkler implementation details
- Japanese language processing: Explain encoding/conversion rationale

**JSDoc/Documentation Style:**

- Module doc comments: `//!` with detailed description
- Item doc comments: `///` with purpose, arguments (# 引数), return (# 戻り値), errors (# エラー)
- Both English and Japanese used interchangeably
- Example from `libsekka/src/conversion.rs`:

```rust
/// 生のローマ字入力を解析し、大文字パターンから変換モードを決定する。
///
/// # 大文字パターンの規則
///
/// - 全小文字 → `HiraganaOnly`
/// - 先頭のみ大文字 → `KanjiConvert`
///
/// # 引数
///
/// * `raw_input` - 生のローマ字入力文字列
///
/// # 戻り値
///
/// 解析結果を格納した `ConversionRequest`
pub fn analyze_input(raw_input: &str) -> ConversionRequest {
```

## Function Design

**Size:** 

- Keep functions focused and reasonably sized (typical: 20-50 lines for complex logic, 5-15 for utilities)
- Example: `analyze_input()` is ~40 lines; simple getters are 1-3 lines

**Parameters:**

- Use `&str` instead of `&String` for string parameters
- Use `impl AsRef<Path>` for paths to accept both `Path` and `PathBuf`
- Use `impl Into<String>` for value conversions - Example: `pub fn new(word: impl Into<String>)`

**Return Values:**

- Return references when possible - Example: `pub fn get_preedit(&self) -> &str`
- Use owned values for complex data - Example: `pub fn analyze_input(raw_input: &str) -> ConversionRequest`
- Return `Option<T>` for optional results - Example: `fn find_second_uppercase(input: &str) -> Option<usize>`
- Return `Result<T, Error>` for fallible operations

## Module Design

**Exports:**

- Mark public items with `pub` keyword
- Keep internal details private (no `pub` visibility)
- Example module structure in `libsekka/src/dictionary/mod.rs`:

```rust
pub mod file_dict;
pub mod user_dict;

pub struct DictEntry { /* ... */ }
pub enum DictError { /* ... */ }
pub trait Dictionary { /* ... */ }
```

**Barrel Files:**

- Not extensively used; modules are explicit in `mod` declarations
- Example: `libsekka/src/lib.rs` explicitly declares all public modules

## Trait Usage

**Implementation Pattern:**

- Implement `Default` for complex types - Example: `impl Default for RomajiConverter`
- Implement `impl From<T>` for error conversions
- Use trait bounds for generic parameters - Example: `pub fn add_dictionary(&mut self, dict: Arc<dyn Dictionary>)`

**Built-in Traits:**

- `Debug`: Derive for all public types
- `Clone`: Derive when types hold clonable data
- `PartialEq`, `Eq`: Derive for comparable enums/structs

## Safety & Null Pointer Handling

**Unsafe Blocks:**

- Document unsafe operations with clear comments
- Validate FFI pointer safety - Example: `assert!(!ctx.is_null());`
- Used in `libsekka/src/capi.rs` for C ABI compatibility

**Arc<dyn Trait> Pattern:**

- Use `std::sync::Arc` for shared ownership of trait objects - Example: `Arc<dyn Dictionary>`
- Enables multiple contexts to share dictionaries safely

---

*Convention analysis: 2026-09-19*
