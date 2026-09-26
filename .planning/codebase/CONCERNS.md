---
last_mapped_commit: 6c714f3eea0aecbf9957ffceb2987dabdd43867b
last_mapped_at: 2026-09-19
---
# Codebase Concerns

**Analysis Date:** 2026-09-19

## Architectural Concerns

**確定済み文字列の取り返しに依存した選び直し設計（D-08）:**

- Issue: 選び直し（確定直後の再 Ctrl-J）が「アプリへ commitString 済みの文字列を取り返して消す」ことを前提にしている。fcitx5 移植ではその文字列は別プロセスのプロトコル境界の向こう側にあり、取り返す確実な手段が存在しない。本家 Sekka は Emacs バッファ内で動くため同じ操作がローカルかつ原子的に成立していたが、移植は**意味論だけを持ち込み、それを成立させていた基盤（バッファ）を持ち込まなかった**。
- Files: `fcitx5-sekka/src/sekka.cpp`（`applyPendingDelete()` / `SekkaState::reset()`）、`.planning/phases/01.1-original-sekka-operation-model/01.1-CONTEXT.md`（D-08）
- Impact: 実機 UAT 2026-09-20 で出た 4 gap のうち 2 件がここに帰着した。
  - `G-01.1-2`: SurroundingText 非対応アプリで BackSpace 転送が破綻し確定語が消えない
  - `G-01.1-4`: フォーカス遷移中の遅延コミットが**他アプリへ着弾**する。原因の半分は fcitx5 上流（`WaylandIMInputContextV2::commitStringDelegate` が `ic` 引数を破棄し seat 共有オブジェクトへ書く）にあり、Sekka 側だけでは閉じられない
- 本フェーズ内の不整合: D-02 と D-06 はまさに SurroundingText 依存を理由に本家方式を意図的に退けているのに、D-08 は削除の段でそれを再導入している
- Fix approach: 対症療法ではなく選び直しの設計をやり直す。`/gsd-discuss-phase` で別フェーズとして扱う。候補: (1) Ctrl-J の「確定」をアプリへの commitString ではなくプリエディット上の見た目に留める遅延コミット案、(2) SurroundingText 対応アプリでのみ選び直しを提供する正直な機能縮退
- 関連: `.planning/debug/g-01.1-2-backspace-fallback.md`、`.planning/debug/g-01.1-4-focus-commit-wrong-ic.md`

## Unimplemented/Stub APIs

**Dictionary Persistence — 解消済み（Phase 4 / D-102）:**

- Issue: `sekka_context_save_dictionaries()` at `libsekka/src/capi.rs` was a no-op stub that always returned 0 without actually saving user dictionary changes to disk.
- Files: `libsekka/src/dictionary/mod.rs`（`Dictionary::save()`の既定実装）、`libsekka/src/dictionary/user_dict.rs`（`UserDict::save()`へのトレイト委譲）、`libsekka/src/context.rs`（`SekkaContext::save_dictionaries()`）、`libsekka/src/capi.rs`（`sekka_context_save_dictionaries` / `sekka_dictionary_save`）、`fcitx5-sekka/src/sekka.cpp`（`SekkaEngine::save()`）
- Fix approach（完了）: `SekkaContext::save_dictionaries()` を実装し、`sekka_context_save_dictionaries` と `sekka_dictionary_save` が実際の成否（0=成功/非0=エラー）を返すようになった。C++側は `SekkaEngine::save()`（`fcitx::AddonInstance::save()` のoverride）から呼び、非0を `FCITX_WARN` に出す（読み・語・候補列は出さない）。ただしsledの既定フラッシュ（下記「User Dictionary Persistence Relies on sled's Default Flush Behavior」参照）は本実装の前から効いていたため、この実装が新たに足したのは耐久性そのものではなく、明示的なタイミング制御と保存失敗の可観測化である。

**Configuration APIs — 解消済み（Phase 5 / D-104 / D-108 / D-110 / D-112）:**

- Issue: `sekka_context_set_trigger_key()` と `sekka_context_set_fuzzy_threshold()` は実装の無い空のno-opスタブだった（履歴。C++フロントエンドは実行時にトリガーキーもあいまい検索閾値も設定できず、ハードコードされた既定値に頼るしかなかった）。
- Files: `libsekka/src/capi.rs`（旧2本のスタブは削除済み。代わりに`sekka_context_trigger()`が公開されている）、`fcitx5-sekka/src/sekka.h` / `sekka.cpp`（`getConfig()` / `setConfig()`と`SekkaState::keyEvent`のトリガー判定）、`fcitx5-sekka/src/sekkaconfig.h`、`fcitx5-sekka/src/sekka.conf.in`
- Fix approach（完了）: 設定は`getConfig()` / `setConfig()`のoverrideでfcitx5の設定フレームワークに乗り、`setConfig()`は既存`reloadConfig()`へ合流する（D-104）。トリガーキーの合致判定はC++側の`Key::checkKeyList`で行い、引数なしの`sekka_context_trigger()`を呼ぶ（D-108 / D-110）。あいまい検索閾値は本家が`defconst`であることに揃えて設定項目から外し0.94固定にした（D-112）。**残っている限界**: 入力メソッド別設定は作っていない（D-104の判断）。

**User Dictionary File Permissions Depend on umask:**

- Issue: `user-dict.db` に明示的な `chmod` / `set_permissions` の呼び出しがコード上どこにも無く、パーミッションは umask 依存である。
- Files: `libsekka/src/dictionary/user_dict.rs`
- Impact: umask が緩い環境では同一マシンの他ユーザーが入力履歴を読める可能性がある。
- Fix approach: Phase 01.4 以前から変わらない既存状態であり、ROADMAP Phase 4 の成功基準にも記載が無いため Phase 4 では変更していない（`04-RESEARCH.md` Open Questions #3、`04-01-PLAN.md` の FA-02）。対応は別途判断する。

## Resource Management Issues

**Dictionary Reset on Reconfiguration:**

- Issue: `sekka_context_set_dictionaries()` at `libsekka/src/capi.rs:453` unconditionally calls `ctx.reset()`, clearing preedit and conversion state
- Files: `libsekka/src/capi.rs:431-456`, `libsekka/src/context.rs:115-123`
- Impact: If fcitx5 frontend changes dictionaries mid-input (e.g., switching IME profiles), user's in-progress input is silently discarded without notification
- Fix approach: Either queue the dictionary change until next reset, or return a state to caller indicating whether state was cleared
- 補足（Phase 5 / 05-02）: 辞書パスの差し替え直前に変換していた語が失われずコミットされることをE2E（`e2e/test_config_dictionary_path.py#test_辞書パスの差し替え直前に変換していた語は失われずコミットされる`）で確認済み。ただしこれは差し替え直前の1語がコミットされる経路の検証であり、上記のImpact（差し替え中に非空の未確定状態が無条件でリセットされる設計そのもの）を解消するものではない

**Database Resource Lifecycle:**

- Issue: `sled::Db` instances in `FileDict` and `UserDict` are not explicitly closed. Rely on implicit drop during Arc cleanup
- Files: `libsekka/src/dictionary/file_dict.rs:31`, `libsekka/src/dictionary/user_dict.rs:18`
- Impact: Database connections remain open until garbage collection. Multiple contexts opening same dictionary path may cause lock contention or resource exhaustion.
- Fix approach: Add explicit `close()` method to Dictionary trait and ensure all databases are flushed/closed in context cleanup

**User Dictionary Persistence Relies on sled's Default Flush Behavior:**

- Issue: Before Phase 01.4, `UserDict::record_selection()` had zero callers outside its own tests in `user_dict.rs` — the recording wiring itself did not exist, which is a deeper gap than "records but never saves". Phase 01.4 wired the call from `SekkaContext::flush_last_commit`, the single commit exit point (D-34), so selections are now recorded in memory on every commit. Separately, `UserDict::open` and `FileDict::open` both call `sled::open()` with no custom `Config`, so the crate's default `flush_every_ms: Some(500)` applies (sled 0.34.7 `config.rs:238`), and `TreeInner`'s `Drop` impl synchronously flushes (with fsync) any remaining dirty pages until none are left (sled 0.34.7 `tree.rs:98-111`). This means recorded selections reach disk as a side effect even without an explicit `save()` call.
- Files: `libsekka/src/dictionary/user_dict.rs:14-29`（`sled::open`、カスタム設定なし）、`libsekka/src/context.rs`（`flush_last_commit`記録点。Phase 01.4で追加）、`libsekka/src/capi.rs`（`sekka_context_save_dictionaries` / `sekka_dictionary_save`。Phase 4で実効化。上記「Dictionary Persistence」参照）
- Impact（Phase 4の実測で解消。事実は3つ）: (i) 04-01のベースライン測定（実装ゼロの状態）——SIGTERM再起動・`fcitx5 -r`置き換えの両経路とも学習が残存した（`[D-98ベースライン] 経路=SIGTERM 再起動後の第1候補=幹事 学習残存=あり` / `[D-98ベースライン] 経路=replace 再起動後の第1候補=幹事 学習残存=あり`）。(ii) 04-04のSIGKILL記録専用測定——`[D-100 SIGKILL] 再起動後の第1候補=幹事 学習残存=あり`（合否には含めない。sledの500ms窓にたまたま収まった結果であり、D-100の線引きどおり保証はしない）。(iii) `04-RESEARCH.md`がソース読了で確定した所有権グラフ——fcitx5の`Instance::~Instance()`は`icManager_.finalize()`（全`InputContext`＝全`SekkaState`のArcクローンを先に落とす）を`addonManager_.unload()`（`SekkaEngine`の最後のArcを落とす）より先に呼ぶため、graceful終了（SIGTERM/`fcitx5 -r`）の経路ではsledのDropフラッシュが構造的に発火することが確定した。残る未確認点は無い。
- Fix approach（完了）: `SekkaEngine::save()`のoverrideで明示的なタイミング制御を入れ、`fcitx5 -r`置き換え前後・SIGTERM再起動前後の両経路を自動E2E（実際のfcitx5バイナリを隔離環境で起動する構成。04-04）で確認済み。sledの既定フラッシュ（500ms定期＋Drop時）が既に耐久性の大部分を担っており、`save()`フックが足すのは明示的なタイミング制御と保存失敗の可観測化である（「`save()`を実装したから永続化されるようになった」わけではない）。

## Performance Bottlenecks

**Inefficient Candidate Selection:**

- Issue: `sekka_context_select_candidate()` at `libsekka/src/capi.rs:521-538` loops calling `next_candidate()` or `prev_candidate()` to reach target index
- Files: `libsekka/src/capi.rs:529-534`
- Impact: Setting candidate at index N requires N operations. With 100 candidates, selecting the last candidate requires 100 calls, each updating preedit.
- Fix approach: Add direct index setter method `set_candidate_index(usize)` to `SekkaContext` instead of loop-based navigation

**Prefix Search Limited to Single First Character:**

- Issue: Fuzzy search in `convert_kanji()` uses `prefix_search()` with only the first character of stem as prefix
- Files: `libsekka/src/context.rs:291-305`
- Impact: For dense dictionaries, prefix_search retrieves all entries starting with one character (potentially thousands). This is inefficient as only close matches are filtered by fuzzy search.
- Fix approach: Use multi-character prefixes or implement trie-based prefix search optimization in dictionary layer

**No Benchmarks for Dictionary Lookups:**

- Issue: No performance benchmarks exist for dictionary operations with realistic dictionary sizes
- Files: Only `libsekka/benches/conversion_bench.rs` exists for conversion pipeline
- Impact: Unknown behavior with large dictionaries (100K+ entries). No clear performance regression detection.
- Fix approach: Add benchmarks for lookup, prefix_search, and fuzzy_search with 10K, 100K, and 1M entry dictionaries

## Error Handling Gaps

**Silent Failure on Dictionary Errors:**

- Issue: Dictionary lookup failures are caught and converted to empty results, making it impossible for frontend to distinguish "no entry found" from "database error"
- Files: `libsekka/src/context.rs:274-286` (ignores `dict.lookup()` errors)
- Impact: Network errors, disk errors, or permission issues masquerade as legitimate empty results. User gets no feedback.
- Fix approach: Propagate error information to frontend via separate error status field in context

**Unsafe Unwrap in Character Processing:**

- Issue: `char::from_u32(c as u32 + 0x60).unwrap_or(c)` at `libsekka/src/candidate.rs:137` assumes hiragana-to-katakana conversion is safe
- Files: `libsekka/src/candidate.rs:131-143`
- Impact: While current range check (`'\u{3041}'..='\u{3093}'`) prevents overflow, it's fragile. Any future range changes require careful validation.
- Fix approach: Document the assumption explicitly or use match pattern for explicit handling

## Fragile Areas

**FFI Boundary Unsafe Code:**

- Issue: 22+ unsafe blocks in `libsekka/src/capi.rs` all rely on caller's responsibility to pass valid pointers
- Files: `libsekka/src/capi.rs:77-827` (entire module)
- Impact: Single misuse from C++ caller (use-after-free, double-free, invalid pointer) crashes entire application
- Safe modification: All FFI functions have comprehensive documentation but consider using safer wrappers (e.g., `Arc<Mutex<T>>` instead of raw pointers for shared state). Current practice of catch_unwind is good but not sufficient for memory safety.

**Double-Free Was Recently Fixed:**

- Issue: Recent commit `6c714f3` fixed dictionary double-free issue where `sekka_context_set_dictionaries` took ownership while engine also held references
- Files: Previous implementation no longer in history, but indicates fragility in ownership semantics
- Impact: Risk of similar issues if ownership rules are not clearly documented and tested
- Safe modification: Add ownership rule documentation to each FFI function describing pointer lifecycle (who owns, when freed, etc.)

**Romaji Converter State Machine:**

- Issue: `RomajiConverter` buffer state can become inconsistent if rules are modified during operation
- Files: `libsekka/src/romaji.rs:24-52`
- Impact: No immutability guarantees on rule table. If rules change, buffer parsing becomes undefined.
- Safe modification: Document that rules cannot change after first use, or make rules immutable singleton

**Test Fixture Setup with Expect:**

- Issue: Many tests use `.expect()` in setup code, causing test panics on dictionary creation failure
- Files: `libsekka/src/dictionary/file_dict.rs:92-99`, `libsekka/src/capi.rs:769-784`
- Impact: Test suite can fail cryptically on temporary directory creation errors or permissions
- Fix approach: Use `?` operator in test helpers or custom error messages

## Scaling Limits

**No Dictionary Size Validation:**

- Issue: No checks for dictionary entry count or file size limits
- Files: `libsekka/src/dictionary/file_dict.rs:29-33`, `libsekka/src/dictionary/user_dict.rs:25-29`
- Impact: Opening a 1GB dictionary file will consume that much memory
- Scaling path: Add soft/hard limits on dictionary size, implement streaming search for large dictionaries, or implement dictionary compression
- **Phase 3実測（2026-09-23、`03-04-SUMMARY.md`）:** フル辞書（21,741,302バイト、単一ファイルmmap）をロードしたfcitx5プロセスのRSSは合計28,628kB（file-backed 12,924kB / anonymous 15,704kB）で、`PROJECT.md`の「RSS 20MB以下」制約を合計値では超過する。`03-CONTEXT.md` D-87により本フェーズでは合否判定に加えず記録のみとしたが、「合計RSSとanonymous RSSのどちらを制約の対象とするか」という解釈自体が未確定のため、`.planning/todos/pending/rss-20mb-constraint-interpretation-for-full-dictionary.md`としてPhase 5（起動時間検証、SC-006）へ送った

**Candidate List Unbounded:**

- Issue: No limit on number of candidates returned from conversion. Fuzzy search appends all matching keys.
- Files: `libsekka/src/context.rs:270-342`
- Impact: Pathological input could generate thousands of candidates, causing memory spike and slow rendering
- Scaling path: Implement candidate pagination or max-candidates limit with configurable threshold
- **Phase 3実測（2026-09-23、`03-CONTEXT.md` §Ⅰ / `03-06-SUMMARY.md`）:** フル辞書（175,789キー、正準ヘボンJW閾値0.94・長さ差足切りmin/max≥0.70）での実測では、16ベクタ中最多でも`Kanji`の54件に留まった（他は5〜34件）。JW閾値と長さ差足切りがすでに強く絞り込んでいるため、通常の日本語ローマ字入力で「数千件」のシナリオは本フェーズでは再現していない。ただしこれは実測範囲内の観測であり、上限を置かない設計判断（D-60）自体は変えていない——病的な入力（極端に長いローマ字列等）までは検証していない

**sled Database Lock Contention:**

- Issue: Multiple contexts sharing same dictionary may cause sled lock contention
- Files: `libsekka/src/capi.rs:431-456`
- Impact: Multi-threaded fcitx5 with multiple input contexts could serialize on database access
- Scaling path: Use sled's thread-local optimizations, implement read-write lock at Rust level, or use separate database instances per context

## Missing Test Coverage

**No Integration Tests Between Modules:**

- Issue: Dictionary, context, and fuzzy search modules are tested independently but not together
- Files: Each module has `#[cfg(test)]` but no cross-module tests
- Impact: Hidden bugs in interaction flow (e.g., context using wrong dictionary mode, fuzzy scores not being used)
- Priority: High - these are the most likely failure points

**No C API Integration Tests:**

- Issue: `libsekka/c_tests/` referenced in plan but no actual C API tests visible
- Files: C test harness mentioned but not found
- Impact: C FFI boundary not validated in automated way
- Priority: High - FFI is the main risk area

**No Stress/Fuzz Tests:**

- Issue: No tests for large dictionaries, many candidates, rapid input sequences
- Files: No fuzzing harness found
- Impact: Crashes possible with unusual input patterns
- Priority: Medium - should be added before production

**Coverage for Error Paths:**

- Issue: Most error handling branches (DictError::BackendError, IO errors) not covered
- Files: Each file has tests but many use `unwrap()` in test setup
- Impact: Unknown error behavior at runtime
- Priority: Medium

## Technical Debt

**Magic Numbers in Constants:**

- Issue: Fuzzy search threshold hardcoded as 0.8 in `libsekka/src/fuzzy.rs:17` without justification
- Files: `libsekka/src/fuzzy.rs:14-18`
- Impact: Threshold not configurable from C API (see stub `sekka_context_set_fuzzy_threshold`)
- Fix approach: Extract to configurable const or context field

**Inconsistent Error Documentation:**

- Issue: Some functions document "returns NULLon error" but others return 0. Callers must guess error semantics.
- Files: `libsekka/src/capi.rs:57-66` (returns NULL), `libsekka/src/capi.rs:467-476` (returns 0)
- Impact: C++ frontend must implement error handling differently for each API
- Fix approach: Establish consistent error convention (e.g., always return non-null/non-zero or output error via out-param)

**Hardcoded Romaji Rules:**

- Issue: Romaji conversion rules are embedded in code via `build_romaji_rules()` with no way to customize
- Files: `libsekka/src/romaji.rs:150+` (function not shown but referenced)
- Impact: Cannot support alternate input methods (AZERTY, custom mappings)
- Fix approach: Load rules from configuration file or make rules pluggable

## Security Considerations

**No Input Validation on Dictionary Paths:**

- Issue: `sekka_file_dict_new()` and `sekka_user_dict_new()` accept C string paths with no validation
- Files: `libsekka/src/capi.rs:324-365`, `libsekka/src/capi.rs:366-398`
- Risk: Path traversal attacks if paths come from untrusted source (should not in IME context but defense-in-depth)
- Current mitigation: fcitx5 controls paths, assumed trusted
- Recommendations: Add path canonicalization and whitelist checks if exposing as public API

**sled Database Not Encrypted:**

- Issue: User dictionaries and master dictionaries stored unencrypted in sled
- Files: `libsekka/src/dictionary/file_dict.rs`, `libsekka/src/dictionary/user_dict.rs`
- Risk: User frequency data (which words they choose) is readable plaintext on disk
- Current mitigation: File permissions from OS (if properly set)
- Recommendations: Consider encryption at rest for user dictionaries if handling sensitive data

**No Rate Limiting on Dictionary Operations:**

- Issue: No protection against DoS via rapid dictionary lookups
- Files: No rate limiting in `context.rs` or `dictionary/` modules
- Risk: Malicious C++ code could call `sekka_context_process_key_event` in tight loop causing CPU spike
- Current mitigation: fcitx5 framework rate-limits input events
- Recommendations: Add optional timeout mechanism or operation budgets

---

*Concerns audit: 2026-09-19（Architectural Concerns は 2026-09-20 の実機 UAT で追記）*
