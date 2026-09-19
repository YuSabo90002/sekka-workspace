---
last_mapped_commit: 6c714f3eea0aecbf9957ffceb2987dabdd43867b
last_mapped_at: 2026-09-19
---
<!-- refreshed: 2026-09-19 -->

# Architecture

**Analysis Date:** 2026-09-19

## System Overview

```text
┌─────────────────────────────────────────────────────────────┐
│                   fcitx5 Framework                          │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│                  fcitx5-sekka (C++)                         │
│  ┌──────────────┐      ┌──────────────────┐                │
│  │ SekkaEngine  │      │ SekkaState       │                │
│  │  (IME v2)    │      │ (per-context)    │                │
│  └──────────────┘      └──────────────────┘                │
│        `src/sekka.h/cpp`   `src/sekkacandidatelist.*`      │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼ (C FFI / capi)
┌─────────────────────────────────────────────────────────────┐
│                    libsekka (Rust)                          │
│  ┌────────────────────────────────────────────────────────┐ │
│  │         SekkaContext (State Machine)                   │ │
│  │  • romaji_buffer (input accumulation)                  │ │
│  │  • preedit (display string)                            │ │
│  │  • candidates (conversion results)                     │ │
│  │  • state (Input → Converting → Selecting)             │ │
│  └────────────────────────────────────────────────────────┘ │
│                       │                                      │
│     ┌─────────────────┼─────────────────┬──────────────┐    │
│     ▼                 ▼                 ▼              ▼    │
│  ┌─────────┐   ┌────────────┐  ┌──────────────┐  ┌─────┐  │
│  │RomajiCv │   │Conversion  │  │  Dictionary  │  │Fuzzy│  │
│  │ converter   │  Mode Analyzer  │  Access     │  │Search  │
│  └─────────┘   └────────────┘  └──────────────┘  └─────┘  │
│  `romaji.rs`   `conversion.rs`   `dictionary/`   `fuzzy.rs`│
│                                       │                     │
│                                  ┌────┴────┐               │
│                                  ▼         ▼               │
│                            ┌──────────┬────────┐            │
│                            │FileDict  │UserDict│            │
│                            └──────────┴────────┘            │
│                          `dictionary/*.rs`                  │
│                                                              │
│  ┌────────────────────────────────────────────────────────┐ │
│  │         Candidate (Generation & Sorting)               │ │
│  │  • CandidateKind (Kanji, Hiragana, Katakana)          │ │
│  │  • Scoring (frequency, similarity, kind priority)     │ │
│  │  `candidate.rs`                                        │ │
│  └────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
                       │
                       ▼
              ┌─────────────────┐
              │ Dictionaries    │
              │ (sled backend)  │
              └─────────────────┘
```

## Component Responsibilities

| Component | Responsibility | File |
|-----------|----------------|------|
| SekkaEngine | fcitx5 integration, instance lifecycle, dictionary management | `fcitx5-sekka/src/sekka.h/cpp` |
| SekkaState | Per-context state management, key event routing, preedit/commit updates | `fcitx5-sekka/src/sekka.h/cpp` |
| SekkaContext | Main conversion state machine, buffer management, candidate list handling | `libsekka/src/context.rs` |
| RomajiConverter | Character-by-character conversion of romanized input to hiragana | `libsekka/src/romaji.rs` |
| ConversionMode Analyzer | Uppercase pattern detection, conversion mode determination (kanji vs hiragana) | `libsekka/src/conversion.rs` |
| Dictionary | Abstract dictionary interface, file and user dictionary implementations | `libsekka/src/dictionary/mod.rs` |
| FileDict | Read-only master dictionary backed by sled | `libsekka/src/dictionary/file_dict.rs` |
| UserDict | Read-write user dictionary with frequency tracking | `libsekka/src/dictionary/user_dict.rs` |
| FuzzySearch | Jaro-Winkler similarity matching for candidate filtering | `libsekka/src/fuzzy.rs` |
| Candidate | Candidate generation from dictionary entries, sorting by frequency/similarity | `libsekka/src/candidate.rs` |
| CApi | C FFI boundary — panic catching, memory management, type safety | `libsekka/src/capi.rs` |

## Pattern Overview

**Overall:** Layered architecture with state machine at core

**Key Characteristics:**

- **Two-layer integration**: Pure Rust library exposed via C FFI to C++ fcitx5 plugin
- **State machine pattern**: SekkaContext manages complete input lifecycle through defined states
- **Dictionary abstraction**: Both file-based (master) and user-based dictionaries via trait interface
- **Immutable design** (where possible): Candidate generation and sorting use non-mutating patterns; dictionaries are Arc-wrapped for shared ownership
- **Panic isolation**: All FFI boundary crossings wrapped in `catch_unwind` to prevent Rust panics from escaping to C++

## Layers

**Presentation Layer (fcitx5-sekka):**

- Purpose: Bridge fcitx5 framework to Japanese input engine; manage UI (preedit display, candidate lists)
- Location: `fcitx5-sekka/src/`
- Contains: InputMethodEngineV2 implementation, key event handlers, preedit/candidate panel updates
- Depends on: fcitx5 Core API, libsekka C ABI
- Used by: fcitx5 framework

**Conversion Engine (SekkaContext + supporting modules):**

- Purpose: Execute the complete input-to-output pipeline: romanization, conversion mode detection, dictionary lookup, candidate ranking
- Location: `libsekka/src/context.rs` (plus romaji.rs, conversion.rs, candidate.rs)
- Contains: State machine, state transitions, pipeline orchestration
- Depends on: Dictionary, RomajiConverter, ConversionMode analyzer, Candidate sorter
- Used by: C FFI (`capi.rs`) and fcitx5-sekka

**Dictionary & Lookup Layer:**

- Purpose: Provide pluggable dictionary access (master + user) with fallback search and frequency tracking
- Location: `libsekka/src/dictionary/`
- Contains: Dictionary trait, FileDict, UserDict, entry serialization/deserialization
- Depends on: sled (key-value store), serde (serialization)
- Used by: SekkaContext, FuzzySearch

**Input Processing Layer:**

- Purpose: Convert raw input streams into normalized forms for matching
- Location: `libsekka/src/romaji.rs`, `libsekka/src/conversion.rs`
- Contains: Romanization rules, state machine for syllable completion, uppercase pattern matching
- Depends on: None (pure logic)
- Used by: SekkaContext

**Scoring & Ranking Layer:**

- Purpose: Score candidates by similarity and frequency, apply display priority rules
- Location: `libsekka/src/candidate.rs`, `libsekka/src/fuzzy.rs`
- Contains: Candidate struct, kind-based priority, Jaro-Winkler similarity, sort logic
- Depends on: strsim (similarity algorithm)
- Used by: SekkaContext

## Data Flow

### Primary Request Path (Ctrl+J Conversion)

1. **User input accumulation** (`context.rs:75-90`)
   - User presses character key → `process_key()` called
   - Character appended to `romaji_buffer` if in Input state
   - `preedit` string updated for display (mirrors buffer)

2. **Conversion trigger** (`context.rs`, conversion initiated)
   - User presses Ctrl+J → `trigger_conversion()` called
   - State moves from Input → Converting

3. **Input analysis** (`conversion.rs:47-80`)
   - Buffer content analyzed via `analyze_input()`
   - Uppercase pattern inspected to determine mode:
     - All lowercase: HiraganaOnly (no kanji conversion)
     - Initial capital: KanjiConvert (kanji + hiragana candidates)
     - Mixed capitals: OkuriMarker or KanjiWithOkuri (kanji with suffix handling)

4. **Romanization & reading** (`romaji.rs`)
   - Buffer converted to hiragana reading via RomajiConverter
   - Example: "kanji" → "かんじ"

5. **Dictionary lookup** (`dictionary/mod.rs`, context.rs)
   - Hiragana reading used as key for multi-dictionary search
   - FileDict searched first (master entries)
   - UserDict searched second (user-added and frequently-used entries)
   - Fuzzy search applied if exact match returns too few results (`fuzzy.rs`)

6. **Candidate generation** (`candidate.rs:77-100`)
   - Each dictionary entry converted to Candidate struct
   - CandidateKind determined from display string character types:
     - All kanji → Kanji
     - All hiragana → Hiragana
     - Mixed → KanjiWithOkuri
   - Similarity score (Jaro-Winkler) calculated if fuzzy search used

7. **Candidate sorting** (`candidate.rs:61-75`)
   - Multi-key sort applied:
     - Primary: User frequency (descending) — frequent choices first
     - Secondary: Similarity score (descending) — best matches first
     - Tertiary: CandidateKind priority (ascending) — Kanji > Hiragana > Katakana
   - Sorted list stored in `candidates` field

8. **State transition to Selecting**
   - State moves from Converting → Selecting
   - Candidate list ready for user selection

### Candidate Selection & Commit

1. **User selects candidate** (user presses number key or arrow)
   - `select_candidate(index)` called
   - Candidate marked as selected

2. **Confirmation** (user presses Enter)
   - `confirm_candidate()` called
   - Selected candidate word committed to output
   - UserDict frequency updated (for learned entries)
   - Output stored in `committed_output` queue

3. **Output retrieval** (`capi.rs:sekka_context_poll_output`)
   - C++ code calls `poll_output()` via FFI
   - Committed output returned to C++ layer
   - Output queue cleared

4. **Reset to Input state**
   - `romaji_buffer` cleared
   - `preedit` cleared
   - `candidates` cleared
   - State returns to Input
   - UI updated (preedit display cleared, candidate panel hidden)

### Key State Machine Transitions

```
Input
  ├─ process_key(char) → stays Input, updates preedit
  └─ process_key(char, is_ctrl_j=true) → Converting

Converting
  └─ [dictionary lookup] → Selecting

Selecting
  ├─ select_candidate(idx) → stays Selecting
  └─ confirm_candidate() → back to Input
```

**State Management:**

- Three states: Input (accepting romanized keys), Converting (performing lookup), Selecting (presenting candidates)
- Transitions are unidirectional in the happy path; cancel operations reset to Input
- Each state constrains which operations are valid (e.g., can't call `confirm_candidate()` in Input state)

## Key Abstractions

**Dictionary Trait:**

- Purpose: Define interface for key-value lookup supporting variable encoding
- Examples: `FileDict` (read-only, sled-backed), `UserDict` (read-write, persistent frequency tracking)
- Pattern: Trait object stored as Arc for shared, thread-safe access across contexts

**Candidate Struct:**

- Purpose: Represent one conversion result with metadata for ranking
- Encodes: display string (e.g., "漢字"), reading (e.g., "かんじ"), kind, similarity score, selection frequency
- Pattern: Immutable, generated from dictionary entries, sorted by multi-key comparator

**ConversionRequest Struct:**

- Purpose: Capture the result of input analysis before dictionary lookup
- Encodes: raw input, normalized reading, detected conversion mode, okuri (suffix) split position
- Pattern: Produced once per conversion cycle, immutable input to dictionary search

**ConversionMode Enum:**

- Purpose: Classify input based on uppercase pattern to select kanji conversion strategy
- Variants: HiraganaOnly, KanjiConvert, OkuriMarker, KanjiWithOkuri
- Pattern: Determined by `analyze_input()`, guides candidate filtering and display logic

## Entry Points

**SekkaEngine::keyEvent():**

- Location: `fcitx5-sekka/src/sekka.cpp:keyEvent()`
- Triggers: fcitx5 framework sends key press event to input method
- Responsibilities:
  1. Map fcitx5 KeyEvent to libsekka key parameters (keysym, modifiers)
  2. Call `sekka_context_process_key_event()` via FFI
  3. Update preedit display (`updatePreedit()`)
  4. Check for committed output and commit to application (`checkAndCommit()`)

**SekkaContext::process_key():**

- Location: `libsekka/src/context.rs:75`
- Triggers: C FFI call from fcitx5-sekka
- Responsibilities:
  1. Detect Ctrl+J (conversion trigger) vs. regular character input
  2. Append character to romaji buffer (Input state only)
  3. Update preedit for display
  4. Return consumed flag to fcitx5

**SekkaContext::trigger_conversion():**

- Location: `libsekka/src/context.rs`
- Triggers: `process_key(_, is_ctrl_j=true)`
- Responsibilities:
  1. Analyze input with `analyze_input()`
  2. Search dictionaries (FileDict → UserDict)
  3. Apply fuzzy search if results sparse
  4. Generate candidates via `build_candidates()`
  5. Sort with `sort_candidates()`
  6. Transition state to Selecting
  7. Return consumed flag

## Architectural Constraints

- **FFI boundary discipline**: All Rust panics caught at `capi.rs` layer; C++ never sees Rust panic
- **Single-threaded per-context**: Each context (SekkaState/SekkaContext pair) is used by fcitx5 in a single-threaded manner; no internal locking required
- **No global state**: Dictionaries wrapped in Arc for sharing, but no module-level mutable statics
- **Dictionary immutability during lookup**: Dictionary trait is `&self` (not `&mut self`) for lookups; write operations (frequency updates) are internal-only via RefCell or similar if needed
- **No unbounded allocations**: Candidate lists and preedit strings sized to reasonable limits; no recursive structures
- **Romanization completion**: RomajiConverter completes syllables greedily (e.g., "n" + space → "ん"); buffer may contain partial input awaiting more characters

## Anti-Patterns

### FFI Panics Crossing Boundary

**What happens:** If an unwrapped Rust Result or panicked assertion bubbles up to a C FFI function, it causes undefined behavior in the C++ layer.

**Why it's wrong:** C++ stack unwinding and Rust exception semantics don't interoperate; fcitx5 process may crash or become unstable.

**Do this instead:** Every `pub extern "C"` function in `capi.rs` must wrap its body in `catch_unwind(|| { ... }).unwrap_or(error_code)` or similar. See `capi.rs:57-66` for correct pattern.

### Unbounded Dictionary Candidate Lists

**What happens:** If a dictionary lookup returns thousands of entries, candidate sorting and display become slow.

**Why it's wrong:** Candidate sorting is O(n log n); very large n causes UI lag. No safeguard exists to limit result set before sorting.

**Do this instead:** Add a `MAX_CANDIDATES` constant in `candidate.rs` and truncate results after sorting, or add pagination in the C++ candidate list display (`sekkacandidatelist.cpp`). Current code has no visible limit; potential for performance degradation on large user dictionaries.

### State Transitions Without Guard

**What happens:** Code calls `confirm_candidate()` while in Input state, which is a no-op because there is no selected candidate.

**Why it's wrong:** Leads to silent failures; user expects output but nothing happens.

**Do this instead:** Add explicit state guards in `SekkaContext` methods. Check state at entry: `if self.state != ConversionState::Selecting { return Err(...) }` instead of silently ignoring. See `context.rs:81-82` for a correct guard pattern on character input.

## Error Handling

**Strategy:** Fallback to hiragana output if dictionary lookup fails or returns no results

**Patterns:**

- **Dictionary errors** (`DictError`): Logged in C++ layer; conversion falls back to hiragana-only output
- **FFI NULL pointers**: Treated as no-op (e.g., `sekka_context_free(NULL)` is safe); graceful degradation
- **Fuzzy search**: If initial dictionary lookup is empty, fuzzy search with lowered threshold (`FuzzySearchConfig`) is automatically applied
- **Memory exhaustion**: Rust's allocator panic is caught at FFI boundary; returns NULL to C++, signaling failure

## Cross-Cutting Concerns

**Logging:**

- C++ layer: fcitx5 logging via `FCITX_LOG_*` macros in `sekka.cpp`
- Rust layer: No built-in logging; errors surfaced via return codes to C++
- Future: Consider adding tracing crate for Rust-side observability

**Validation:**

- Romanization input: Validated by RomajiConverter state machine (invalid sequences dropped or combined)
- Dictionary file paths: Checked at engine initialization (`SekkaEngine::openDictionaries()` in `sekka.cpp`)
- Candidate selection indices: Bounds-checked before access in `select_candidate()` (current code assumes in-range; recommend adding explicit check)

**Authentication:**

- Not applicable (no network access, local file-based dictionaries only)

---

*Architecture analysis: 2026-09-19*
