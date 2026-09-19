---
last_mapped_commit: 6c714f3eea0aecbf9957ffceb2987dabdd43867b
last_mapped_at: 2026-09-19
---
# Testing Patterns

**Analysis Date:** 2026-09-19

## Test Framework

**Runner:**

- Framework: Rust built-in test framework (`#[test]` attribute)
- Assertion library: Built-in `assert!`, `assert_eq!`, `assert_ne!` macros
- Performance testing: Criterion version 0.5 with HTML reports enabled

**Run Commands:**

```bash
cargo test                    # Run all unit tests
cargo test --lib             # Run library tests only
cargo test --test '*'        # Run integration tests only
cargo test -- --nocapture    # Show println! output
cargo bench                   # Run Criterion benchmarks
cargo bench -- --verbose     # Verbose benchmark output
cargo clippy                  # Run linter
cargo fmt -- --check         # Check formatting
```

**Config Files:**

- `libsekka/Cargo.toml`: Test dependencies under `[dev-dependencies]`
- `libsekka/rustfmt.toml`: Code formatting configuration
- `libsekka/clippy.toml`: Linter configuration (MSRV 1.70.0)
- Benchmark config: `[[bench]]` section in `Cargo.toml` with `harness = false` (uses Criterion)

## Test File Organization

**Location:**

- Co-located inline tests (preferred pattern)
- Test modules placed at end of each source file
- Within `#[cfg(test)] mod tests { }` blocks
- Example structure from `libsekka/src/romaji.rs`:

```rust
#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_basic_vowels() { ... }
}
```

**Naming:**

- Test functions: descriptive names using `test_*` or Japanese `テスト*`
- Examples: `test_basic_vowels`, `test_shi_chi_tsu`, `エントリのシリアライズとデシリアライズ`, `nullポインタの解放は安全`
- Not restricted to snake_case; Japanese function names allowed in tests

**Directory Structure:**

```
libsekka/
├── src/
│   ├── lib.rs
│   ├── candidate.rs           # Contains #[cfg(test)] mod tests { }
│   ├── romaji.rs              # Contains #[cfg(test)] mod tests { }
│   ├── conversion.rs           # Contains #[cfg(test)] mod tests { }
│   ├── context.rs              # Contains #[cfg(test)] mod tests { }
│   ├── capi.rs                 # Contains #[cfg(test)] mod tests { }
│   ├── fuzzy.rs                # Contains #[cfg(test)] mod tests { }
│   └── dictionary/
│       ├── mod.rs              # Contains #[cfg(test)] mod tests { }
│       ├── file_dict.rs        # Contains #[cfg(test)] mod tests { }
│       └── user_dict.rs        # Contains #[cfg(test)] mod tests { }
├── benches/
│   └── conversion_bench.rs     # Criterion benchmark (currently stub)
└── bin/
    └── sekka-dict-tool.rs      # Binary (no tests in main bin)
```

## Test Structure

**Suite Organization:**

```rust
#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_basic_case() {
        // Arrange
        let input = "test";
        
        // Act
        let result = function_under_test(input);
        
        // Assert
        assert_eq!(result, expected);
    }

    #[test]
    fn test_edge_case() {
        // Test edge cases explicitly
        assert_eq!(function_under_test(""), default_output);
    }

    #[test]
    #[should_panic]
    fn test_panic_condition() {
        panic_function();  // Explicitly test panic scenarios
    }
}
```

**Patterns:**

### Setup Pattern:

Test utilities are placed within the `#[cfg(test)]` block as helper functions. Example from `libsekka/src/dictionary/file_dict.rs`:

```rust
#[cfg(test)]
mod tests {
    use super::*;
    use std::path::PathBuf;

    /// テスト用の一時sledデータベースを作成し、指定されたエントリを書き込む
    fn create_test_db(dir: &std::path::Path, entries: &[(&str, Vec<DictEntry>)]) -> PathBuf {
        let db_path = dir.join("test_dict");
        let db = sled::open(&db_path).expect("テスト用DBの作成に失敗");
        for (reading, dict_entries) in entries {
            let json = serde_json::to_string(dict_entries).expect("シリアライズに失敗");
            db.insert(reading.as_bytes(), json.as_bytes())
                .expect("テストデータの挿入に失敗");
        }
        db.flush().expect("フラッシュに失敗");
        drop(db);
        db_path
    }
}
```

Another setup pattern from `libsekka/src/dictionary/user_dict.rs`:

```rust
fn テスト用辞書を作成() -> (UserDict, tempfile::TempDir) {
    let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
    let dict_path = tmp.path().join("test_user_dict");
    let dict = UserDict::open(&dict_path).expect("ユーザー辞書のオープンに失敗");
    (dict, tmp)
}
```

### Teardown Pattern:

- Implicit: Helper functions return owned types that drop automatically
- Example: `TempDir` from `tempfile` crate automatically cleans up directory when dropped
- Manual teardown: Call `drop()` explicitly when needed - Example: `drop(db);`

### Assertion Pattern:

```rust
#[test]
fn test_candidate_sort_by_frequency() {
    let mut candidates = vec![
        Candidate { frequency: 0, score: 1.0, kind: CandidateKind::Kanji, /* ... */ },
        Candidate { frequency: 5, score: 0.9, kind: CandidateKind::Kanji, /* ... */ },
    ];
    
    sort_candidates(&mut candidates);
    
    assert_eq!(candidates[0].frequency, 5);  // Highest frequency first
    assert_eq!(candidates[1].frequency, 0);  // Lowest frequency last
}
```

## Mocking

**Framework:** Manual mocking via trait objects (no external mocking library)

**Patterns:**

### Trait-based Mocking:

The codebase uses trait objects for dependency injection. Example from `libsekka/src/context.rs`:

```rust
pub struct SekkaContext {
    dictionaries: Vec<Arc<dyn Dictionary>>,
}

impl SekkaContext {
    pub fn set_dictionaries(&mut self, dicts: Vec<Arc<dyn Dictionary>>) {
        self.dictionaries = dicts;
    }
}
```

In tests, implement the `Dictionary` trait with test data:

```rust
#[cfg(test)]
mod tests {
    struct MockDictionary {
        entries: HashMap<String, Vec<DictEntry>>,
    }
    
    impl Dictionary for MockDictionary {
        fn lookup(&self, reading: &str) -> Result<Vec<DictEntry>, DictError> {
            Ok(self.entries.get(reading).cloned().unwrap_or_default())
        }
        // ... other trait methods
    }
}
```

### Null Pointer Safety Testing:

FFI tests validate null handling explicitly. From `libsekka/src/capi.rs`:

```rust
#[test]
fn nullポインタの解放は安全() {
    unsafe {
        sekka_context_free(ptr::null_mut());
        sekka_free_string(ptr::null_mut());
        sekka_free_dictionary(ptr::null_mut());
    }
}

#[test]
fn nullコンテキストへの操作は安全() {
    unsafe {
        sekka_context_reset(ptr::null_mut());
        assert_eq!(sekka_context_process_key_event(ptr::null_mut(), 0, 0, 0), 0);
        assert!(sekka_context_get_preedit(ptr::null_mut()).is_null());
    }
}
```

**What to Mock:**

- External dependencies (dictionaries, file I/O)
- Services that are expensive or have side effects
- FFI boundaries

**What NOT to Mock:**

- Internal state machines (test real state transitions in `SekkaContext`)
- String manipulation functions (test actual behavior)
- Sorting/comparison logic (test real behavior with actual data)

## Fixtures and Factories

**Test Data:**

From `libsekka/src/dictionary/user_dict.rs`:

```rust
fn テスト用辞書を作成() -> (UserDict, tempfile::TempDir) {
    let tmp = tempfile::tempdir().expect("一時ディレクトリの作成に失敗");
    let dict_path = tmp.path().join("test_user_dict");
    let dict = UserDict::open(&dict_path).expect("ユーザー辞書のオープンに失敗");
    (dict, tmp)
}
```

From `libsekka/src/dictionary/file_dict.rs`:

```rust
fn create_test_db(
    dir: &std::path::Path,
    entries: &[(&str, Vec<DictEntry>)],
) -> PathBuf {
    let db_path = dir.join("test_dict");
    let db = sled::open(&db_path).expect("テスト用DBの作成に失敗");
    // Populate database with test data
    db_path
}
```

**Location:**

- Fixtures defined inline within `#[cfg(test)] mod tests { }`
- Factories (helper functions) placed before test functions in same module
- External test data: `tempfile` crate used for temporary directories

**Pattern - Builder for Test Data:**
From `libsekka/src/dictionary/mod.rs`:

```rust
#[test]
fn エントリのシリアライズとデシリアライズ() {
    let entry = DictEntry {
        word: "漢字".to_string(),
        annotation: Some("常用漢字".to_string()),
        frequency: 42,
    };
    
    let json = serde_json::to_string(&entry).expect("シリアライズに失敗");
    let restored: DictEntry = serde_json::from_str(&json).expect("デシリアライズに失敗");
    
    assert_eq!(entry, restored);
}
```

## Coverage

**Requirements:** No coverage target enforced; optional measurement

**View Coverage:**

- No coverage tooling configured in `Cargo.toml`
- Can use `cargo tarpaulin` or `cargo llvm-cov` if added

## Test Types

**Unit Tests:**

- Scope: Individual functions, methods, and small modules
- Approach: Inline `#[test]` functions co-located with source
- Examples:
  - `test_basic_vowels()`: Tests `RomajiConverter::feed()` with single character inputs
  - `test_sokuon()`: Tests double consonant handling (促音)
  - `test_candidate_sort_by_frequency()`: Tests `sort_candidates()` function
  - `test_hiragana_only_kanji()`: Tests `analyze_input()` mode detection

**Integration Tests:**

- Scope: Multiple modules working together (state machine tests)
- Approach: Within same source files as unit tests, testing cross-module behavior
- Examples from `libsekka/src/context.rs`:
  - Tests that verify `SekkaContext` processes key events and updates preedit
  - Tests that verify state transitions (Input → Converting → Selecting)

**FFI/Bindings Tests:**

- Scope: C ABI compatibility and safety
- Approach: Unsafe blocks in `capi.rs` test module
- Examples from `libsekka/src/capi.rs`:
  - `コンテキストの生成と解放()`: Verify context lifecycle
  - `キー入力でプリエディットが更新される()`: Verify FFI string marshalling
  - `バージョン文字列を取得できる()`: Verify version string matches `CARGO_PKG_VERSION`

**E2E Tests:**

- Framework: Not currently used in structured test suite
- Approach: Manual testing via `sekka-dict-tool` binary or fcitx5 integration
- Note: Phase 6 planned for comprehensive benchmarks (see `libsekka/benches/conversion_bench.rs`)

## Common Patterns

**Async Testing:**

- Not applicable: No async/await in current codebase

**Error Testing:**

Pattern 1 - Test error variant matching:

```rust
#[test]
fn test_dictionary_not_found() {
    let result = FileDict::open("/nonexistent/path");
    
    match result {
        Err(DictError::BackendError(_)) => {
            // Expected: sled returns error for missing directory
        }
        _ => panic!("Expected BackendError"),
    }
}
```

Pattern 2 - Test `?` operator propagation:

```rust
#[test]
fn test_serialization_error_propagates() {
    let result = function_that_uses_question_mark();
    
    assert!(result.is_err());
    // Verify error type wrapping
}
```

Pattern 3 - Test panic scenarios:

```rust
#[test]
#[should_panic]
fn test_invalid_index_panics() {
    let context = SekkaContext::new();
    let _ = context.get_candidates()[999];  // Out of bounds
}
```

**Floating-point Comparison:**
From `libsekka/src/fuzzy.rs`:

```rust
#[test]
fn test_exact_match_returns_one() {
    let score = jaro_winkler_similarity("nihongo", "nihongo");
    assert!(
        (score - 1.0).abs() < f64::EPSILON,
        "完全一致のスコアは1.0であるべき: got {}",
        score
    );
}
```

**Test Isolation:**

- Each test is independent; no shared state between tests
- Use temporary directories via `tempfile` crate for file-based tests
- Dictionaries opened separately for each test, avoiding interference

## Documentation in Tests

Tests serve as documentation. Examples:

From `libsekka/src/romaji.rs`:

```rust
#[test]
fn test_shi_chi_tsu() {
    // し・ち・つの複数表記テスト
    assert_eq!(convert("shi"), "し");
    assert_eq!(convert("si"), "し");
    assert_eq!(convert("chi"), "ち");
    assert_eq!(convert("ti"), "ち");
    assert_eq!(convert("tsu"), "つ");
    assert_eq!(convert("tu"), "つ");
}
```

Comment explains what variant relationships are being tested.

From `libsekka/src/conversion.rs`:

```rust
#[test]
/// 全小文字入力はHiraganaOnlyモードになる
fn test_hiragana_only_kanji() {
    let req = analyze_input("kanji");
    assert_eq!(req.mode, ConversionMode::HiraganaOnly);
}
```

Doc comment describes the test's purpose clearly.

## Debugging Tests

**Print Output:**

```bash
cargo test -- --nocapture       # Show println! output in tests
cargo test -- --nocapture 2>&1  # Capture both stdout and stderr
```

**Run Single Test:**

```bash
cargo test test_name             # Run test matching name pattern
cargo test test_name -- --exact  # Run exact test name
```

**Verbose Test Output:**

```bash
cargo test -- --test-threads=1 --nocapture  # Serial execution with output
```

---

*Testing analysis: 2026-09-19*
