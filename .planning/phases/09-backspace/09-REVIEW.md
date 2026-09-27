---
phase: 09-backspace
reviewed: 2026-09-27T00:00:00Z
depth: standard
files_reviewed: 8
files_reviewed_list:
  - e2e/test_backspace_after_conversion.py
  - e2e/test_edge_cases.py
  - e2e/test_key_operations.py
  - e2e/test_printable_key_commit.py
  - fcitx5-sekka/src/sekka.cpp
  - fcitx5-sekka/test/basic_test.cpp
  - libsekka/src/capi.rs
  - libsekka/src/context.rs
findings:
  critical: 0
  warning: 1
  info: 2
  total: 3
status: issues_found
---

# Phase 09: Code Review Report

**Reviewed:** 2026-09-27T00:00:00Z
**Depth:** standard
**Files Reviewed:** 8
**Status:** issues_found

## Summary

対象は D-158（印字可能キーをローマ字/確定語に連結して単一の `CommitString` にする）と D-160/D-161（変換後・選び直し中の BackSpace を「元のローマ字に戻して末尾1文字を削る」に統一する）、および D-166（`sekka.cpp` のコメント訂正）。実装本体は `libsekka/src/context.rs`（`LastCommit::raw_romaji` の追加、`backspace()` の全面書き換え、新規 `commit_with_trailing_char()`、`confirm()` での `raw_romaji` 引き継ぎ）と `libsekka/src/capi.rs`（`is_printable_ascii()` の追加、`dispatch_input()` での BackSpace 判定を D-12 フラッシュ点より前に移動、`handle_selecting_key()` への BackSpace エントリ追加）。`fcitx5-sekka/src/sekka.cpp` はコメントのみの変更で、ロジックの変更はない。

`dispatch_input`/`commit_with_trailing_char`/`commit_raw_romaji`/`flush_last_commit` の呼び出し連鎖を、D-12 の「1キーイベントにつき1回のフラッシュ」という不変条件と「`last_commit` が `Some` なら `romaji_buffer` は空」という不変条件の両方について、印字可能キー・確定表示状態・選び直し中・選び直し確定後・記号のみ・数字のみなど分岐条件ごとに手でトレースしたが、二重学習・二重コミット・プリエディットの取り違えは見つからなかった。`cargo test --lib`（`libsekka`）も346件全て成功しており、新規テスト（`commit_with_trailing_char_appends_to_whatever_this_key_event_committed` や `backspace_after_confirming_a_reselected_word_reverts_to_the_same_raw_romaji` など）が主張する仕様と実装は矛盾していない。致命的なロジック不具合は見つからなかった。

一方で、選び直し中の BackSpace ハンドラが `backspace()` の戻り値を無視して常に `true` を返している点（不変条件が破れた場合の防御が `debug_assert!` のみでリリースビルドには効かない）、および今回新規追加された2つの E2E ファイル間でヘルパー関数が丸ごと重複している点を検出した。いずれも即座に誤動作を起こすものではないが、保守性・堅牢性のリスクとして記録する。

## Warnings

### WR-01: 選び直し中の BackSpace ハンドラが `backspace()` の戻り値を無視し、リリースビルドでは不変条件の破れを検出できない

**File:** `libsekka/src/capi.rs:123-134`
**Issue:** `handle_selecting_key` の BackSpace 分岐は次のようになっている。

```rust
if !ctrl && keysym == 0xFF08 {
    let consumed = ctx.ctx.backspace();
    debug_assert!(
        consumed,
        "BackSpace during reselection must always be consumed (last_commit is Some)"
    );
    return true;
}
```

コメントは「`last_commit` は Selecting の間は常に `Some`（`begin_reselect` は `last_commit` が `Some` のときしか入らない）ので、`backspace()` は常に `true` を返すはず」という不変条件に依拠しているが、その不変条件を実際に守っているのは `debug_assert!` だけであり、これは `cargo build --release`（リリースビルド）ではコンパイルから除外される。しかも `return true` は `consumed` の値を全く参照せず、`backspace()` が仮に `false` を返しても関数は無条件に「消費した」と報告する。

現状のコード全体を追跡した限り、Selecting 状態に入るのは `begin_reselect()`（`last_commit.is_some()` を要求）経由のみで、Selecting のまま `last_commit` が `None` になる経路は存在しないため、今この不変条件が破られることはない。しかし、将来の変更（例えば `next_candidate`/`prev_candidate` や新しいキー処理が `last_commit` に触れるようになった場合）でこの不変条件が壊れても、リリースビルドでは何のエラーにもならず、BackSpace キーがフォワードもされず何もせずに「消費済み」として静かに握りつぶされる（ユーザーから見るとそのキーが何もせず消える）。デバッグビルドの `debug_assert!` はテストでも通常踏まれない実行パス（`cargo test` はデフォルトで `debug_assertions` 有効だが、この分岐に到達する既存テスト・E2E は不変条件が保たれているケースしか通らないため、パニックする側のテストは存在しない）なので、リグレッションが実際に本番へ出るまで気づけない設計になっている。
**Fix:** `consumed` が `false` だった場合の振る舞いを明示的に決め、`debug_assert!` だけに頼らないようにする。例えば：

```rust
if !ctrl && keysym == 0xFF08 {
    // last_commit is always Some while Selecting (begin_reselect never enters
    // without one), so this is expected to always be consumed. If that
    // invariant is ever violated, fall through to "other key" handling
    // (confirm + reprocess) instead of silently swallowing the key.
    return ctx.ctx.backspace();
}
```
のように `consumed` の値をそのまま返す（呼び出し元の `sekka_context_process_key_event` は `handle_selecting_key` が `false` を返した場合の「other key」処理を既に持っているため、不変条件が破れても BackSpace は素通りせず妥当なフォールバックに乗る）。

## Info

### IN-01: 今回追加した2つの E2E ファイル間でコミット列抽出ヘルパーが丸ごと重複している

**File:** `e2e/test_backspace_after_conversion.py:31-33`（`_コミット列`）、`e2e/test_printable_key_commit.py:27-29`（同名の `_コミット列`）
**Issue:** 両ファイルとも本フェーズで新規追加されたものだが、`drain_all` の結果から `CommitString` の `body` 列だけを取り出すヘルパー関数 `_コミット列` が一字一句同一の実装で別々に定義されている（`return [sig.body for sig in step.get("CommitString", [])]`）。既存の `e2e/test_key_operations.py` や `test_backspace_after_conversion.py` の `_preedit` ヘルパーのように、共有モジュール `dbus_helpers.py` に切り出せば1箇所の実装で足りる。将来 `drain_all` の戻り値の形が変わった場合、両ファイルを同時に直さない限り整合性が崩れるリスクがある。
**Fix:** `_コミット列` を `e2e/dbus_helpers.py` へ移し、両テストファイルから import する形にする。

### IN-02: `backspace()` が選び直しウインドウを閉じる3行を `cancel()` などと重複して持っている

**File:** `libsekka/src/context.rs:436-440`
**Issue:** 新しい `backspace()` の冒頭にある「選び直しウインドウを閉じる」処理（`self.state = ConversionState::Input; self.candidates.clear(); self.candidate_index = -1;`）は、`cancel()`（`context.rs:675-677`）にある全く同じ3行のコピーである。この3行パターン自体は本フェーズ以前から `reset()`/`confirm()`/`convert_and_stage()` にも存在する（`libsekka/src/context.rs` 全体で同じ3文が5箇所出現）ため既存のスタイルではあるが、`backspace()` はこのフェーズで新規に追加された6箇所目のインスタンスであり、共通ヘルパー（例: `fn close_selecting_window(&mut self)`）に切り出す機会だった。
**Fix:** 例えば次のような小さなヘルパーを追加し、`cancel()` と `backspace()` の両方から呼ぶ。

```rust
fn close_selecting_window(&mut self) {
    self.state = ConversionState::Input;
    self.candidates.clear();
    self.candidate_index = -1;
}
```

---

_Reviewed: 2026-09-27T00:00:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
